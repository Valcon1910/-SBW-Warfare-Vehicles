package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.client.gui.overlay.IGuiOverlay;

import java.util.HashMap;
import java.util.Map;

/**
 * Naval radar for the Zumwalt. Same visual style as the RAH-66 radar, but
 * longer range and filters for aircraft + naval vehicles (HELICOPTER,
 * AIRPLANE, DRONE, BOAT).
 */
public class ZumwaltRadarHudOverlay {

    private static final int RADAR_RADIUS = 42;
    private static final int MARGIN = 10;
    private static final float RADAR_RANGE = 500f;
    private static final float SWEEP_SPEED = 50f;
    private static final long BLIP_FADE_MS = 5000;

    private static float sweepAngle = 0f;
    private static long lastFrameNanos = System.nanoTime();
    private static final Map<Integer, Long> blipTimes = new HashMap<>();
    private static float radarAlpha = 0f;

    public static final IGuiOverlay RADAR = (gui, graphics, partialTick, screenWidth, screenHeight) -> {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) return;

        Entity vehicle = mc.player.getVehicle();
        if (!(vehicle instanceof ZumwaltEntity)) return;

        long nowNanos = System.nanoTime();
        float deltaSec = Math.min((nowNanos - lastFrameNanos) / 1_000_000_000f, 0.1f);
        lastFrameNanos = nowNanos;

        float power = ((VehicleEntity) vehicle).getEntityData().get(VehicleEntity.POWER);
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

        drawFilledCircle(graphics, centerX, centerY);
        drawCircleOutline(graphics, centerX, centerY, RADAR_RADIUS / 2, applyAlpha(0x3300AAFF));
        drawCircleOutline(graphics, centerX, centerY, RADAR_RADIUS, applyAlpha(0xFF00AAFF));

        // Crosshairs
        graphics.fill(centerX - RADAR_RADIUS + 2, centerY, centerX + RADAR_RADIUS - 2, centerY + 1, applyAlpha(0x3300AAFF));
        graphics.fill(centerX, centerY - RADAR_RADIUS + 2, centerX + 1, centerY + RADAR_RADIUS - 2, applyAlpha(0x3300AAFF));

        // Self dot
        graphics.fill(centerX - 2, centerY - 2, centerX + 2, centerY + 2, applyAlpha(0xFFFFFFFF));

        // Sweep trail
        int lineLength = RADAR_RADIUS - 2;
        for (int i = 24; i >= 0; i--) {
            float trailAngle = (sweepAngle - i * 2.5f + 360f) % 360f;
            int trailA = (int) (160 * (1f - (float) i / 24) * radarAlpha);
            drawRadarLine(graphics, centerX, centerY, trailAngle, lineLength, (trailA << 24) | 0x0088FF);
        }
        drawRadarLine(graphics, centerX, centerY, sweepAngle, lineLength, applyAlpha(0xCC0088FF));

        double px = mc.player.getX();
        double pz = mc.player.getZ();
        double yawRad = Math.toRadians(vehicle.getYRot());
        float scale = RADAR_RADIUS / RADAR_RANGE;
        long nowMs = System.currentTimeMillis();

        var passengers = vehicle.getPassengers();
        var entities = mc.level.getEntities(mc.player,
                mc.player.getBoundingBox().inflate(RADAR_RANGE),
                e -> e instanceof VehicleEntity ve
                        && (ve.getVehicleType() == VehicleType.HELICOPTER
                         || ve.getVehicleType() == VehicleType.AIRPLANE
                         || ve.getVehicleType() == VehicleType.DRONE
                         || ve.getVehicleType() == VehicleType.BOAT)
                        && !(e instanceof RAH66Entity rah && rah.isStealthActive())
                        && e != vehicle && !passengers.contains(e));

        for (Entity entity : entities) {
            double dx = entity.getX() - px;
            double dz = entity.getZ() - pz;
            if (dx * dx + dz * dz > RADAR_RANGE * RADAR_RANGE) continue;

            float radarX = (float) (dx * Math.cos(yawRad) + dz * Math.sin(yawRad));
            float radarZ = (float) (-dx * Math.sin(yawRad) + dz * Math.cos(yawRad));

            float entityAngle = (float) Math.toDegrees(Math.atan2(radarX, radarZ));
            if (entityAngle < 0) entityAngle += 360f;

            if (sweepCrossed(prevSweep, sweepAngle, entityAngle)) {
                blipTimes.put(entity.getId(), nowMs);
            }

            Long hitTime = blipTimes.get(entity.getId());
            if (hitTime == null) continue;
            long age = nowMs - hitTime;
            if (age > BLIP_FADE_MS) {
                blipTimes.remove(entity.getId());
                continue;
            }

            int dotX = centerX + (int) (radarX * scale);
            int dotY = centerY - (int) (radarZ * scale);

            double dotDist = Math.sqrt((double)(dotX - centerX) * (dotX - centerX) + (double)(dotY - centerY) * (dotY - centerY));
            if (dotDist > RADAR_RADIUS - 4) {
                double clamp = (RADAR_RADIUS - 4) / dotDist;
                dotX = centerX + (int) ((dotX - centerX) * clamp);
                dotY = centerY + (int) ((dotY - centerY) * clamp);
            }

            // Color-code by type: red for aerial, yellow for surface ships
            VehicleEntity ve = (VehicleEntity) entity;
            int rgb = (ve.getVehicleType() == VehicleType.BOAT) ? 0xFFAA00 : 0xFF2222;
            int a = (int) ((1f - (float) age / BLIP_FADE_MS) * 255 * radarAlpha);
            graphics.fill(dotX - 3, dotY - 3, dotX + 3, dotY + 3, (a << 24) | rgb);
        }

        // Labels
        int labelW = mc.font.width("NAVAL RADAR");
        graphics.drawString(mc.font, "NAVAL RADAR", centerX - labelW / 2, centerY + RADAR_RADIUS + 3, applyAlpha(0xFF00AAFF), false);
        String rangeLabel = ((int) RADAR_RANGE) + "m";
        graphics.drawString(mc.font, rangeLabel,
                centerX + RADAR_RADIUS - mc.font.width(rangeLabel),
                centerY + RADAR_RADIUS - 10, applyAlpha(0x8800AAFF), false);
    };

    private static int applyAlpha(int color) {
        int a = (int) (((color >>> 24) & 0xFF) * radarAlpha);
        return (a << 24) | (color & 0x00FFFFFF);
    }

    private static boolean sweepCrossed(float prev, float curr, float target) {
        if (curr >= prev) {
            return target >= prev && target <= curr;
        } else {
            return target >= prev || target <= curr;
        }
    }

    private static void drawRadarLine(GuiGraphics graphics, int cx, int cy, float angleDeg, int length, int color) {
        double rad = Math.toRadians(angleDeg);
        float sinA = (float) Math.sin(rad);
        float cosA = (float) Math.cos(rad);
        for (int i = 1; i <= length; i++) {
            int x = cx + Math.round(sinA * i);
            int y = cy - Math.round(cosA * i);
            graphics.fill(x, y, x + 1, y + 1, color);
        }
    }

    private static void drawFilledCircle(GuiGraphics graphics, int cx, int cy) {
        int color = applyAlpha(0xAA000A14);
        for (int y = -RADAR_RADIUS; y <= RADAR_RADIUS; y++) {
            int w = (int) Math.sqrt(RADAR_RADIUS * RADAR_RADIUS - y * y);
            graphics.fill(cx - w, cy + y, cx + w, cy + y + 1, color);
        }
    }

    private static void drawCircleOutline(GuiGraphics graphics, int cx, int cy, int radius, int color) {
        int x = radius, y = 0, err = 0;
        while (x >= y) {
            graphics.fill(cx + x, cy + y, cx + x + 1, cy + y + 1, color);
            graphics.fill(cx + y, cy + x, cx + y + 1, cy + x + 1, color);
            graphics.fill(cx - y, cy + x, cx - y + 1, cy + x + 1, color);
            graphics.fill(cx - x, cy + y, cx - x + 1, cy + y + 1, color);
            graphics.fill(cx - x, cy - y, cx - x + 1, cy - y + 1, color);
            graphics.fill(cx - y, cy - x, cx - y + 1, cy - x + 1, color);
            graphics.fill(cx + y, cy - x, cx + y + 1, cy - x + 1, color);
            graphics.fill(cx + x, cy - y, cx + x + 1, cy - y + 1, color);
            if (err <= 0) { y++; err += 2 * y + 1; }
            if (err > 0) { x--; err -= 2 * x + 1; }
        }
    }
}
