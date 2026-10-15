package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.util.Mth;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.Entity;
import net.minecraft.client.gui.LayeredDraw;

import java.util.EnumSet;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

/**
 * Naval radar for the Zumwalt. Same visual style as the RAH-66 radar, but
 * longer range and filters for aircraft + naval vehicles.
 */
public class ZumwaltRadarHudOverlay {

    private static final int RADAR_RADIUS = 42;
    private static final int MARGIN = 10;
    private static final float RADAR_RANGE = 500f;
    private static final float SWEEP_SPEED = 50f;
    private static final long BLIP_FADE_MS = 5000;

    /** Vehicle types the Zumwalt's radar picks up. */
    private static final Set<VehicleType> DETECTED = EnumSet.of(
            VehicleType.HELICOPTER, VehicleType.AIRPLANE, VehicleType.DRONE,
            VehicleType.AIRSHIP, VehicleType.BOAT);

    private static float sweepAngle = 0f;
    private static long lastFrameNanos = System.nanoTime();
    private static final Map<Integer, Long> blipTimes = new HashMap<>();
    private static float radarAlpha = 0f;
    private static final RadarDrawing.ContactCache CONTACTS = new RadarDrawing.ContactCache();

    public static final LayeredDraw.Layer RADAR = (graphics, deltaTracker) -> {
        float partialTick = deltaTracker.getGameTimeDeltaPartialTick(true);
        int screenWidth = graphics.guiWidth(), screenHeight = graphics.guiHeight();
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) return;

        Entity vehicle = mc.player.getVehicle();
        if (!(vehicle instanceof ZumwaltEntity ship)) return;

        long nowNanos = System.nanoTime();
        float deltaSec = Math.min((nowNanos - lastFrameNanos) / 1_000_000_000f, 0.1f);
        lastFrameNanos = nowNanos;

        boolean powered = ship.isRadarActive();       // helm manned and power left, moving or not
        radarAlpha = Mth.clamp(radarAlpha + deltaSec * (powered ? 3f : -2f), 0f, 1f);
        if (radarAlpha <= 0f) return;

        float prevSweep = sweepAngle;
        sweepAngle = (sweepAngle + SWEEP_SPEED * deltaSec) % 360f;

        int centerX = screenWidth - MARGIN - RADAR_RADIUS;
        int centerY = MARGIN + RADAR_RADIUS;

        RadarDrawing.drawDisc(graphics, centerX, centerY, RADAR_RADIUS, RadarDrawing.applyAlpha(0xAA000A14, radarAlpha));
        RadarDrawing.drawRing(graphics, centerX, centerY, RADAR_RADIUS / 2, RadarDrawing.applyAlpha(0x3300AAFF, radarAlpha));
        RadarDrawing.drawRing(graphics, centerX, centerY, RADAR_RADIUS, RadarDrawing.applyAlpha(0xFF00AAFF, radarAlpha));

        // Crosshairs, kept inside the outer ring
        graphics.fill(centerX - RADAR_RADIUS + 1, centerY, centerX + RADAR_RADIUS, centerY + 1, RadarDrawing.applyAlpha(0x3300AAFF, radarAlpha));
        graphics.fill(centerX, centerY - RADAR_RADIUS + 1, centerX + 1, centerY + RADAR_RADIUS, RadarDrawing.applyAlpha(0x3300AAFF, radarAlpha));

        // Self dot
        graphics.fill(centerX - 1, centerY - 1, centerX + 2, centerY + 2, RadarDrawing.applyAlpha(0xFFFFFFFF, radarAlpha));

        // Sweep trail
        int lineLength = RADAR_RADIUS - 1;
        for (int i = 24; i >= 0; i--) {
            float trailAngle = (sweepAngle - i * 2.5f + 360f) % 360f;
            int trailA = (int) (160 * (1f - (float) i / 24) * radarAlpha);
            RadarDrawing.drawRadarLine(graphics, centerX, centerY, trailAngle, lineLength, (trailA << 24) | 0x0088FF);
        }
        RadarDrawing.drawRadarLine(graphics, centerX, centerY, sweepAngle, lineLength, RadarDrawing.applyAlpha(0xCC0088FF, radarAlpha));

        double px = mc.player.getX();
        double pz = mc.player.getZ();
        double yawRad = Math.toRadians(vehicle.getYRot());
        double cos = Math.cos(yawRad), sin = Math.sin(yawRad);
        float scale = RADAR_RADIUS / RADAR_RANGE;
        long nowMs = System.currentTimeMillis();
        // Keep the 9×7 icon fully inside the ring: max distance from centre to icon edge.
        int maxIconDist = RADAR_RADIUS - 6;

        var passengers = vehicle.getPassengers();
        var entities = CONTACTS.get(mc.level, () -> mc.level.getEntities(mc.player,
                mc.player.getBoundingBox().inflate(RADAR_RANGE),
                e -> e instanceof VehicleEntity ve
                        && DETECTED.contains(ve.getVehicleType())
                        && !(e instanceof RAH66Entity rah && rah.isStealthActive())
                        && e != vehicle && !passengers.contains(e)));

        for (Entity entity : entities) {
            double dx = entity.getX() - px;
            double dz = entity.getZ() - pz;
            if (dx * dx + dz * dz > RADAR_RANGE * RADAR_RANGE) continue;

            float radarX = (float) (dx * cos + dz * sin);
            float radarZ = (float) (-dx * sin + dz * cos);

            float entityAngle = (float) Math.toDegrees(Math.atan2(radarX, radarZ));
            if (entityAngle < 0) entityAngle += 360f;

            if (RadarDrawing.sweepCrossed(prevSweep, sweepAngle, entityAngle)) {
                blipTimes.put(entity.getId(), nowMs);
            }

            Long hitTime = blipTimes.get(entity.getId());
            if (hitTime == null) continue;
            long age = nowMs - hitTime;
            if (age > BLIP_FADE_MS) {
                blipTimes.remove(entity.getId());
                continue;
            }

            float offX = radarX * scale;
            float offY = -radarZ * scale;
            float dist = (float) Math.sqrt(offX * offX + offY * offY);
            if (dist > maxIconDist) {
                offX *= maxIconDist / dist;
                offY *= maxIconDist / dist;
            }
            int dotX = centerX + Math.round(offX);
            int dotY = centerY + Math.round(offY);

            // plain boxes, colour-coded: red for aircraft, yellow for surface ships
            VehicleType type = ((VehicleEntity) entity).getVehicleType();
            int rgb = type == VehicleType.BOAT ? 0xFFAA00 : 0xFF2222;
            int a = (int) ((1f - (float) age / BLIP_FADE_MS) * 255 * radarAlpha);
            graphics.fill(dotX - 3, dotY - 3, dotX + 3, dotY + 3, (a << 24) | rgb);
        }

        // Labels, all below the radar so nothing crosses the ring
        int labelY = centerY + RADAR_RADIUS + 3;
        String rangeLabel = ((int) RADAR_RANGE) + "m";
        // "NAVAL RADAR" and the range don't fit side by side, so stack them.
        graphics.drawString(mc.font, "NAVAL RADAR", centerX - mc.font.width("NAVAL RADAR") / 2,
                labelY, RadarDrawing.applyAlpha(0xFF00AAFF, radarAlpha), false);
        graphics.drawString(mc.font, rangeLabel, centerX - mc.font.width(rangeLabel) / 2,
                labelY + mc.font.lineHeight + 1, RadarDrawing.applyAlpha(0x8800AAFF, radarAlpha), false);
    };

    /** Multiplies the alpha channel of an ARGB color by the current radarAlpha. */
}
