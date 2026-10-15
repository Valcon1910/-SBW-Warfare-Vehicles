package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.Stealthy;
import net.minecraft.util.Mth;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.world.entity.Entity;
import net.minecraft.client.gui.LayeredDraw;

import java.util.EnumSet;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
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
    private static final RadarDrawing.ContactCache CONTACTS = new RadarDrawing.ContactCache();

    // ── Damage malfunction (below FAULT_HEALTH of max health) ──
    private static final float FAULT_HEALTH = 0.2f;
    private static final Random RNG = new Random();
    private static float faultDrift = 0f;        // whole display rotated by this, wandering
    private static float faultSpin = 0f;         // its rate (deg/s), random walk
    private static float blackout = 0f;          // seconds left of a dropout

    public static final LayeredDraw.Layer RADAR = (graphics, deltaTracker) -> {
        float partialTick = deltaTracker.getGameTimeDeltaPartialTick(true);
        int screenWidth = graphics.guiWidth(), screenHeight = graphics.guiHeight();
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
        radarAlpha = Mth.clamp(radarAlpha + deltaSec * (powered ? 3f : -2f), 0f, 1f);
        if (radarAlpha <= 0f) return;

        // malfunction: 0 when healthy, 1 near destruction
        float healthFrac = rah66.getHealth() / Math.max(1f, rah66.getMaxHealth());
        float fault = healthFrac < FAULT_HEALTH ? 1f - healthFrac / FAULT_HEALTH : 0f;
        boolean faulty = fault > 0f;
        if (faulty) {
            faultSpin += (RNG.nextFloat() - 0.5f) * 400f * fault * deltaSec;
            faultSpin = Math.max(-90f * fault - 20f, Math.min(90f * fault + 20f, faultSpin));
            faultDrift = (faultDrift + faultSpin * deltaSec) % 360f;
            if (blackout > 0f) {
                blackout -= deltaSec;
            } else if (RNG.nextFloat() < 0.6f * fault * deltaSec) {
                blackout = 0.2f + RNG.nextFloat() * 0.8f;     // display drops out for a moment
            }
        } else {
            faultDrift = faultSpin = blackout = 0f;
        }
        float savedAlpha = radarAlpha;
        if (faulty && (blackout > 0f || RNG.nextFloat() < 0.12f * fault)) {
            radarAlpha *= blackout > 0f ? 0.08f : 0.35f;      // dropouts and flicker
        }

        float prevSweep = sweepAngle;
        sweepAngle = (sweepAngle + SWEEP_SPEED * (faulty ? 0.4f + RNG.nextFloat() * 1.6f : 1f) * deltaSec) % 360f;
        if (faulty && RNG.nextFloat() < 0.8f * fault * deltaSec) {
            sweepAngle = RNG.nextFloat() * 360f;              // sweep skips to a random bearing
            prevSweep = sweepAngle;
        }

        int centerX = screenWidth - MARGIN - RADAR_RADIUS;
        int centerY = MARGIN + RADAR_RADIUS;
        if (faulty && RNG.nextFloat() < 0.3f * fault) {       // picture shakes
            centerX += RNG.nextInt(3) - 1;
            centerY += RNG.nextInt(3) - 1;
        }

        // Background disc and rings share the same row-span geometry so the
        // outline sits exactly on the disc's edge with no gaps or overhang.
        RadarDrawing.drawDisc(graphics, centerX, centerY, RADAR_RADIUS, RadarDrawing.applyAlpha(0xAA000E00, radarAlpha));
        RadarDrawing.drawRing(graphics, centerX, centerY, RADAR_RADIUS / 2, RadarDrawing.applyAlpha(0x3300FF55, radarAlpha));
        RadarDrawing.drawRing(graphics, centerX, centerY, RADAR_RADIUS, RadarDrawing.applyAlpha(0xFF00FF55, radarAlpha));

        // Crosshairs, kept inside the outer ring (they turn with the display when it's faulty)
        if (faulty) {
            for (int k = 0; k < 4; k++) {
                RadarDrawing.drawRadarLine(graphics, centerX, centerY, faultDrift + k * 90f, RADAR_RADIUS - 1, RadarDrawing.applyAlpha(0x3300FF55, radarAlpha));
            }
        } else {
            graphics.fill(centerX - RADAR_RADIUS + 1, centerY, centerX + RADAR_RADIUS, centerY + 1, RadarDrawing.applyAlpha(0x3300FF55, radarAlpha));
            graphics.fill(centerX, centerY - RADAR_RADIUS + 1, centerX + 1, centerY + RADAR_RADIUS, RadarDrawing.applyAlpha(0x3300FF55, radarAlpha));
        }

        // Self dot
        graphics.fill(centerX - 1, centerY - 1, centerX + 2, centerY + 2, RadarDrawing.applyAlpha(0xFFFFFFFF, radarAlpha));

        // Sweep trail
        int lineLength = RADAR_RADIUS - 1;
        for (int i = 24; i >= 0; i--) {
            float trailAngle = (sweepAngle - i * 2.5f + 360f) % 360f;
            int trailA = (int) (160 * (1f - (float) i / 24) * radarAlpha);
            RadarDrawing.drawRadarLine(graphics, centerX, centerY, trailAngle, lineLength, (trailA << 24) | 0x00FF44);
        }
        RadarDrawing.drawRadarLine(graphics, centerX, centerY, sweepAngle, lineLength, RadarDrawing.applyAlpha(0xCC00FF44, radarAlpha));

        // Contacts
        double px = mc.player.getX();
        double pz = mc.player.getZ();
        double yawRad = Math.toRadians(vehicle.getYRot() + faultDrift);   // a faulty set loses its heading
        double cos = Math.cos(yawRad), sin = Math.sin(yawRad);
        float scale = RADAR_RADIUS / RADAR_RANGE;
        long nowMs = System.currentTimeMillis();
        // Keep the 6×6 box fully inside the ring
        int maxIconDist = RADAR_RADIUS - 6;

        var passengers = vehicle.getPassengers();
        var entities = CONTACTS.get(mc.level, () -> mc.level.getEntities(mc.player,
                mc.player.getBoundingBox().inflate(RADAR_RANGE),
                e -> e instanceof VehicleEntity ve
                        && DETECTED.contains(ve.getVehicleType())
                        && !(e instanceof Stealthy st && st.isStealthActive())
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

            if (faulty && RNG.nextFloat() < 0.4f * fault) continue;          // contacts drop out
            if (faulty) {
                dotX += Math.round((RNG.nextFloat() - 0.5f) * 6f * fault);
                dotY += Math.round((RNG.nextFloat() - 0.5f) * 6f * fault);
            }
            int a = (int) ((1f - (float) age / BLIP_FADE_MS) * 255 * radarAlpha);
            drawBox(graphics, dotX, dotY, (a << 24) | boxColor(((VehicleEntity) entity).getVehicleType()));
        }

        if (faulty) {
            // static: random lit pixels over the scope
            int specks = (int) (60 * fault);
            for (int i = 0; i < specks; i++) {
                double r = Math.sqrt(RNG.nextFloat()) * (RADAR_RADIUS - 2), t = RNG.nextFloat() * Math.PI * 2;
                int x = centerX + (int) (r * Math.cos(t)), y = centerY + (int) (r * Math.sin(t));
                graphics.fill(x, y, x + 1, y + 1, RadarDrawing.applyAlpha((40 + RNG.nextInt(120)) << 24 | 0x00FF66, radarAlpha));
            }
            // horizontal tear lines
            if (RNG.nextFloat() < 0.25f * fault) {
                int y = centerY + RNG.nextInt(RADAR_RADIUS * 2 - 4) - RADAR_RADIUS + 2;
                int half = (int) Math.sqrt(Math.max(0, RADAR_RADIUS * RADAR_RADIUS - (y - centerY) * (y - centerY))) - 1;
                graphics.fill(centerX - half, y, centerX + half, y + 1, RadarDrawing.applyAlpha(0x6600FF55, radarAlpha));
            }
            // ghost contacts that aren't there
            if (RNG.nextFloat() < 1.5f * fault * deltaSec * 10f) {
                double r = Math.sqrt(RNG.nextFloat()) * (RADAR_RADIUS - 6), t = RNG.nextFloat() * Math.PI * 2;
                drawBox(graphics, centerX + (int) (r * Math.cos(t)), centerY + (int) (r * Math.sin(t)),
                        RadarDrawing.applyAlpha(0x99FF2222, radarAlpha));
            }
        }

        // Labels, all below the radar so nothing crosses the ring
        int labelY = centerY + RADAR_RADIUS + 3;
        String rangeLabel = ((int) RADAR_RANGE) + "m";
        if (faulty) {
            radarAlpha = savedAlpha;                          // the fault warning itself stays readable
            boolean blink = (System.currentTimeMillis() / 300) % 2 == 0;
            String warn = "RADAR MALFUNCTIONING";               // right-aligned: wider than the scope
            graphics.drawString(mc.font, warn, centerX + RADAR_RADIUS - mc.font.width(warn), labelY,
                    RadarDrawing.applyAlpha(blink ? 0xFFFF4040 : 0x88FF4040, radarAlpha), false);
        } else {
            graphics.drawString(mc.font, "RADAR", centerX - RADAR_RADIUS, labelY, RadarDrawing.applyAlpha(0xFF00FF55, radarAlpha), false);
        }
        graphics.drawString(mc.font, rangeLabel,
                centerX + RADAR_RADIUS - mc.font.width(rangeLabel), faulty ? labelY + 10 : labelY,
                RadarDrawing.applyAlpha(0x8800FF55, radarAlpha), false);                   // own line under the warning
    };

    /** Contact box, as on the Zumwalt's radar: red for aircraft, yellow for surface ships. */
    private static void drawBox(GuiGraphics graphics, int x, int y, int argb) {
        graphics.fill(x - 3, y - 3, x + 3, y + 3, argb);
    }

    private static int boxColor(VehicleType type) {
        return type == VehicleType.BOAT ? 0xFFAA00 : 0xFF2222;
    }

    /** Multiplies the alpha channel of an ARGB color by the current radarAlpha. */

}
