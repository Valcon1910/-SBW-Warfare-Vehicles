package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.client.gui.overlay.IGuiOverlay;

import java.util.EnumSet;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

public class RadarHudOverlay {

    private static final int RADAR_RADIUS = 38;
    private static final int MARGIN = 10;
    private static final float RADAR_RANGE = 250f;
    private static final float SWEEP_SPEED = 70f;
    private static final long BLIP_FADE_MS = 5000;

    /** Vehicle types the Comanche's radar picks up. */
    private static final Set<VehicleType> DETECTED = EnumSet.of(
            VehicleType.HELICOPTER, VehicleType.AIRPLANE, VehicleType.DRONE,
            VehicleType.AIRSHIP, VehicleType.BOAT);

    private static float sweepAngle = 0f;
    private static long lastFrameNanos = System.nanoTime();
    private static final Map<Integer, Long> blipTimes = new HashMap<>();
    private static float radarAlpha = 0f;

    public static final IGuiOverlay RADAR = (gui, graphics, partialTick, screenWidth, screenHeight) -> {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) return;

        Entity vehicle = mc.player.getVehicle();
        if (!(vehicle instanceof RAH66Entity rah66)) return;

        long nowNanos = System.nanoTime();
        float deltaSec = Math.min((nowNanos - lastFrameNanos) / 1_000_000_000f, 0.1f);
        lastFrameNanos = nowNanos;

        // Fade in/out based on engine power
        float power = rah66.getEntityData().get(VehicleEntity.POWER);
        boolean powered = power > 0f;
        if (powered) {
            radarAlpha = Math.min(1f, radarAlpha + deltaSec * 3f);
        } else {
            radarAlpha = Math.max(0f, radarAlpha - deltaSec * 2f);
        }
        if (radarAlpha <= 0f) return;

        float prevSweep = sweepAngle;
        sweepAngle = (sweepAngle + SWEEP_SPEED * deltaSec) % 360f;

        int centerX = screenWidth - MARGIN - RADAR_RADIUS;
        int centerY = MARGIN + RADAR_RADIUS;

        // Background disc and rings share the same row-span geometry so the
        // outline sits exactly on the disc's edge with no gaps or overhang.
        RadarDrawing.drawDisc(graphics, centerX, centerY, RADAR_RADIUS, applyAlpha(0xAA000E00));
        RadarDrawing.drawRing(graphics, centerX, centerY, RADAR_RADIUS / 2, applyAlpha(0x3300FF55));
        RadarDrawing.drawRing(graphics, centerX, centerY, RADAR_RADIUS, applyAlpha(0xFF00FF55));

        // Crosshairs, kept inside the outer ring
        graphics.fill(centerX - RADAR_RADIUS + 1, centerY, centerX + RADAR_RADIUS, centerY + 1, applyAlpha(0x3300FF55));
        graphics.fill(centerX, centerY - RADAR_RADIUS + 1, centerX + 1, centerY + RADAR_RADIUS, applyAlpha(0x3300FF55));

        // Self dot
        graphics.fill(centerX - 1, centerY - 1, centerX + 2, centerY + 2, applyAlpha(0xFFFFFFFF));

        // Sweep trail
        int lineLength = RADAR_RADIUS - 1;
        for (int i = 24; i >= 0; i--) {
            float trailAngle = (sweepAngle - i * 2.5f + 360f) % 360f;
            int trailA = (int) (160 * (1f - (float) i / 24) * radarAlpha);
            RadarDrawing.drawRadarLine(graphics, centerX, centerY, trailAngle, lineLength, (trailA << 24) | 0x00FF44);
        }
        RadarDrawing.drawRadarLine(graphics, centerX, centerY, sweepAngle, lineLength, applyAlpha(0xCC00FF44));

        // Contacts
        double px = mc.player.getX();
        double pz = mc.player.getZ();
        double yawRad = Math.toRadians(vehicle.getYRot());
        float scale = RADAR_RADIUS / RADAR_RANGE;
        long nowMs = System.currentTimeMillis();
        // Keep the 9×7 icon fully inside the ring: max distance from centre to icon edge.
        int maxIconDist = RADAR_RADIUS - 6;

        var passengers = vehicle.getPassengers();
        var entities = mc.level.getEntities(mc.player,
                mc.player.getBoundingBox().inflate(RADAR_RANGE),
                e -> e instanceof VehicleEntity ve
                        && DETECTED.contains(ve.getVehicleType())
                        && !(e instanceof RAH66Entity other && other.isStealthActive())
                        && e != vehicle && !passengers.contains(e));

        for (Entity entity : entities) {
            double dx = entity.getX() - px;
            double dz = entity.getZ() - pz;
            if (dx * dx + dz * dz > RADAR_RANGE * RADAR_RANGE) continue;

            float radarX = (float) (dx * Math.cos(yawRad) + dz * Math.sin(yawRad));
            float radarZ = (float) (-dx * Math.sin(yawRad) + dz * Math.cos(yawRad));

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

            VehicleType type = ((VehicleEntity) entity).getVehicleType();
            int a = (int) ((1f - (float) age / BLIP_FADE_MS) * 255 * radarAlpha);
            RadarDrawing.drawIcon(graphics, RadarDrawing.iconFor(type), dotX, dotY, (a << 24) | RadarDrawing.colorFor(type));
        }

        // Labels, all below the radar so nothing crosses the ring
        int labelY = centerY + RADAR_RADIUS + 3;
        String rangeLabel = ((int) RADAR_RANGE) + "m";
        graphics.drawString(mc.font, "RADAR", centerX - RADAR_RADIUS, labelY, applyAlpha(0xFF00FF55), false);
        graphics.drawString(mc.font, rangeLabel,
                centerX + RADAR_RADIUS - mc.font.width(rangeLabel), labelY, applyAlpha(0x8800FF55), false);

        // Stealth status
        String stealth;
        int stealthColor;
        if (rah66.isStealthActive()) {
            stealth = "STEALTH " + seconds(rah66.getStealthTicks());
            stealthColor = 0xFF66CCFF;
        } else if (rah66.getStealthCooldown() > 0) {
            stealth = "STEALTH " + seconds(rah66.getStealthCooldown());
            stealthColor = 0x8800FF55;
        } else {
            stealth = "STEALTH READY";
            stealthColor = 0xFF00FF55;
        }
        graphics.drawString(mc.font, stealth, centerX - mc.font.width(stealth) / 2,
                labelY + mc.font.lineHeight + 1, applyAlpha(stealthColor), false);
    };

    private static String seconds(int ticks) {
        return ((ticks + 19) / 20) + "s";
    }

    /** Multiplies the alpha channel of an ARGB color by the current radarAlpha. */
    private static int applyAlpha(int color) {
        int a = (int) (((color >>> 24) & 0xFF) * radarAlpha);
        return (a << 24) | (color & 0x00FFFFFF);
    }

}
