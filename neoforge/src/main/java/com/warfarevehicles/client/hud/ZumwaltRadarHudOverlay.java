package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.Sonar;
import com.warfarevehicles.entity.Stealthy;
import com.warfarevehicles.entity.VirginiaEntity;
import com.warfarevehicles.entity.FlightDeckShip;
import net.minecraft.util.Mth;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.Entity;
import net.minecraft.client.gui.LayeredDraw;

import java.util.EnumSet;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

/**
 * Naval radar for the Zumwalt and the Independence: the same scope as the RAH-66's (RadarScope) in blue, with a
 * longer range; picks up aircraft and ships.
 */
public class ZumwaltRadarHudOverlay {

    private static final float RADAR_RADIUS = 44f;
    private static final float MARGIN = 12f;
    private static final float RADAR_RANGE = 500f;
    private static final float SWEEP_SPEED = 140f;     // twice the RAH-66's (70)
    private static final long BLIP_FADE_MS = 5000;

    /** Vehicle types the Zumwalt's radar picks up. */
    private static final Set<VehicleType> DETECTED = EnumSet.of(
            VehicleType.HELICOPTER, VehicleType.AIRPLANE, VehicleType.DRONE,
            VehicleType.AIRSHIP, VehicleType.BOAT);

    private static float sweepAngle = 0f;
    private static long lastFrameNanos = System.nanoTime();
    private static final Map<Integer, Long> blipTimes = new HashMap<>();
    private static net.minecraft.world.level.Level blipLevel;
    private static float radarAlpha = 0f;
    private static final RadarDrawing.ContactCache CONTACTS = new RadarDrawing.ContactCache();

    public static final LayeredDraw.Layer RADAR = (graphics, deltaTracker) -> {
        int screenWidth = graphics.guiWidth();
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) return;

        Entity vehicle = mc.player.getVehicle();
        if (!(vehicle instanceof FlightDeckShip ship)) return;

        long nowNanos = System.nanoTime();
        float deltaSec = Math.min((nowNanos - lastFrameNanos) / 1_000_000_000f, 0.1f);
        lastFrameNanos = nowNanos;

        boolean powered = ship.isRadarActive();       // helm manned and power left, moving or not
        radarAlpha = Mth.clamp(radarAlpha + deltaSec * (powered ? 3f : -2f), 0f, 1f);
        if (radarAlpha <= 0f) return;
        float a = radarAlpha;

        float prevSweep = sweepAngle;
        sweepAngle = (sweepAngle + SWEEP_SPEED * deltaSec) % 360f;

        float cx = screenWidth - MARGIN - RADAR_RADIUS, cy = MARGIN + RADAR_RADIUS;
        RadarScope.Style style = RadarScope.BLUE;
        RadarScope.face(graphics, cx, cy, RADAR_RADIUS, style, a, 0f);
        RadarScope.sweep(graphics, cx, cy, RADAR_RADIUS, sweepAngle, style, a);

        double px = mc.player.getX();
        double pz = mc.player.getZ();
        double yawRad = Math.toRadians(vehicle.getYRot());
        double cos = Math.cos(yawRad), sin = Math.sin(yawRad);
        float scale = RADAR_RADIUS / RADAR_RANGE;
        long nowMs = System.currentTimeMillis();
        float maxDist = RADAR_RADIUS - 5f;                // keeps the badge inside the bezel

        if (blipLevel != mc.level) {                        // another world: its entity ids mean nothing here
            blipLevel = mc.level;
            blipTimes.clear();
        }
        var passengers = vehicle.getPassengers();
        var entities = CONTACTS.get(mc.level, () -> mc.level.getEntities(mc.player,
                mc.player.getBoundingBox().inflate(RADAR_RANGE),
                e -> e instanceof VehicleEntity ve
                        && DETECTED.contains(ve.getVehicleType())
                        && (!Stealthy.hidden(e) || e instanceof VirginiaEntity)
                        && e != vehicle && !passengers.contains(e)));

        for (Entity entity : entities) {
            double dx = entity.getX() - px;
            double dz = entity.getZ() - pz;
            if (dx * dx + dz * dz > RADAR_RANGE * RADAR_RANGE) continue;

            // a submerged submarine is only there by the hull sonar
            boolean sonar = Stealthy.hidden(entity);
            if (sonar && !(ship.hasSonar() && Sonar.hears(ship, entity))) continue;

            float radarX = (float) -(dx * cos + dz * sin);     // + = to the right of the heading
            float radarZ = (float) (-dx * sin + dz * cos);

            float entityAngle = (float) Math.toDegrees(Math.atan2(radarX, radarZ));
            if (entityAngle < 0) entityAngle += 360f;

            if (RadarDrawing.sweepCrossed(prevSweep, sweepAngle, entityAngle) || Stealthy.flashing(entity)) {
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
            if (dist > maxDist) {
                offX *= maxDist / dist;
                offY *= maxDist / dist;
            }
            float fade = 1f - (float) age / BLIP_FADE_MS;
            if (sonar) RadarGfx.glow(graphics, cx + offX, cy + offY, 8f, RadarScope.col(0x5FE3D0, 0xC0, fade * a));
            RadarScope.contact(graphics, ((VehicleEntity) entity).getVehicleType(), cx + offX, cy + offY, fade * a);
        }

        RadarScope.self(graphics, cx, cy, style, a);
        RadarScope.labels(graphics, cx, cy, RADAR_RADIUS, "NAVAL RADAR", style.accent(), (int) RADAR_RANGE + " m", style, a);
    };
}
