package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.AttackHelicopterEntity;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.Stealthy;
import net.minecraft.util.Mth;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.Entity;
import net.minecraft.client.gui.LayeredDraw;

import java.util.EnumSet;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.Set;

/** The attack helicopters' radar scope (RadarScope, in green), which malfunctions when the airframe is badly damaged. */
public class RadarHudOverlay {

    private static final float RADAR_RADIUS = 40f;
    private static final float MARGIN = 12f;
    public static final float RADAR_RANGE = 250f;
    private static final float SWEEP_SPEED = 70f;
    private static final long BLIP_FADE_MS = 5000;

    /** Vehicle types it picks up; the Apache's Longbow adds everything on the ground. */
    private static final Set<VehicleType> DETECTED = EnumSet.of(
            VehicleType.HELICOPTER, VehicleType.AIRPLANE, VehicleType.DRONE,
            VehicleType.AIRSHIP, VehicleType.BOAT);

    /** ``e`` is something the radar of ``self`` shows. */
    public static boolean detects(VehicleEntity self, Entity e) {
        return e instanceof VehicleEntity ve && e != self && (DETECTED.contains(ve.getVehicleType())
                || self instanceof AttackHelicopterEntity heli && heli.radarSeesGround()) && !Stealthy.hidden(e);
    }

    private static float sweepAngle = 0f;
    private static long lastFrameNanos = System.nanoTime();
    private static final Map<Integer, Long> blipTimes = new HashMap<>();
    private static net.minecraft.world.level.Level blipLevel;
    private static float radarAlpha = 0f;
    private static final RadarDrawing.ContactCache CONTACTS = new RadarDrawing.ContactCache();

    // ── Damage malfunction (below FAULT_HEALTH of max health) ──
    private static final float FAULT_HEALTH = 0.2f;
    private static final Random RNG = new Random();
    private static float faultDrift = 0f;        // whole display rotated by this, wandering
    private static float faultSpin = 0f;         // its rate (deg/s), random walk
    private static float blackout = 0f;          // seconds left of a dropout

    public static final LayeredDraw.Layer RADAR = (graphics, deltaTracker) -> {
        int screenWidth = graphics.guiWidth();
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null || mc.options.hideGui) return;

        Entity vehicle = mc.player.getVehicle();
        if (!(vehicle instanceof RAH66Entity || vehicle instanceof AttackHelicopterEntity)) return;
        VehicleEntity heli = (VehicleEntity) vehicle;

        long nowNanos = System.nanoTime();
        float deltaSec = Math.min((nowNanos - lastFrameNanos) / 1_000_000_000f, 0.1f);
        lastFrameNanos = nowNanos;

        // Fade in/out based on engine power
        float power = heli.getEntityData().get(VehicleEntity.POWER);
        radarAlpha = Mth.clamp(radarAlpha + deltaSec * (power > 0f ? 3f : -2f), 0f, 1f);
        if (radarAlpha <= 0f) return;

        // malfunction: 0 when healthy, 1 near destruction
        float healthFrac = heli.getHealth() / Math.max(1f, heli.getMaxHealth());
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
        float a = radarAlpha;
        if (faulty && (blackout > 0f || RNG.nextFloat() < 0.12f * fault)) {
            a *= blackout > 0f ? 0.08f : 0.35f;               // dropouts and flicker
        }

        float prevSweep = sweepAngle;
        sweepAngle = (sweepAngle + SWEEP_SPEED * (faulty ? 0.4f + RNG.nextFloat() * 1.6f : 1f) * deltaSec) % 360f;
        if (faulty && RNG.nextFloat() < 0.8f * fault * deltaSec) {
            sweepAngle = RNG.nextFloat() * 360f;              // sweep skips to a random bearing
            prevSweep = sweepAngle;
        }

        float cx = screenWidth - MARGIN - RADAR_RADIUS, cy = MARGIN + RADAR_RADIUS;
        if (faulty && RNG.nextFloat() < 0.3f * fault) {       // picture shakes
            cx += (RNG.nextFloat() - 0.5f) * 2f;
            cy += (RNG.nextFloat() - 0.5f) * 2f;
        }
        RadarScope.Style style = RadarScope.GREEN;
        RadarScope.face(graphics, cx, cy, RADAR_RADIUS, style, a, faultDrift);   // markings turn when faulty
        RadarScope.sweep(graphics, cx, cy, RADAR_RADIUS, sweepAngle, style, a);

        // Contacts
        double px = mc.player.getX();
        double pz = mc.player.getZ();
        double yawRad = Math.toRadians(vehicle.getYRot() + faultDrift);   // a faulty set loses its heading
        double cos = Math.cos(yawRad), sin = Math.sin(yawRad);
        float scale = RADAR_RADIUS / RADAR_RANGE;
        long nowMs = System.currentTimeMillis();
        float maxDist = RADAR_RADIUS - 5f;                // keeps the badge inside the bezel

        if (blipLevel != mc.level) {                        // another world: its entity ids mean nothing here
            blipLevel = mc.level;
            blipTimes.clear();
        }
        var entities = CONTACTS.get(mc.level, () -> mc.level.getEntities(mc.player,
                mc.player.getBoundingBox().inflate(RADAR_RANGE),
                e -> detects(heli, e)));

        for (Entity entity : entities) {
            double dx = entity.getX() - px;
            double dz = entity.getZ() - pz;
            if (dx * dx + dz * dz > RADAR_RANGE * RADAR_RANGE) continue;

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
            if (faulty && RNG.nextFloat() < 0.4f * fault) continue;          // contacts drop out
            if (faulty) {
                offX += (RNG.nextFloat() - 0.5f) * 6f * fault;
                offY += (RNG.nextFloat() - 0.5f) * 6f * fault;
            }
            float fade = 1f - (float) age / BLIP_FADE_MS;
            RadarScope.contact(graphics, ((VehicleEntity) entity).getVehicleType(), cx + offX, cy + offY, fade * a);
        }

        if (faulty) {
            float pxw = RadarGfx.px();
            // static: random specks over the scope
            int specks = (int) (60 * fault);
            for (int i = 0; i < specks; i++) {
                double r = Math.sqrt(RNG.nextFloat()) * (RADAR_RADIUS - 2), t = RNG.nextFloat() * Math.PI * 2;
                float x = cx + (float) (r * Math.cos(t)), y = cy + (float) (r * Math.sin(t));
                RadarGfx.line(graphics, x, y, x + 0.8f, y, 0.8f, RadarScope.col(style.accent(), 40 + RNG.nextInt(120), a));
            }
            // horizontal tear lines
            if (RNG.nextFloat() < 0.25f * fault) {
                float y = cy + (RNG.nextFloat() * 2 - 1) * (RADAR_RADIUS - 2);
                float half = (float) Math.sqrt(Math.max(0, RADAR_RADIUS * RADAR_RADIUS - (y - cy) * (y - cy))) - 1;
                RadarGfx.line(graphics, cx - half, y, cx + half, y, 2 * pxw, RadarScope.col(style.accent(), 0x66, a));
            }
            // ghost contacts that aren't there
            if (RNG.nextFloat() < 1.5f * fault * deltaSec * 10f) {
                double r = Math.sqrt(RNG.nextFloat()) * (RADAR_RADIUS - 6), t = RNG.nextFloat() * Math.PI * 2;
                RadarScope.contact(graphics, VehicleType.HELICOPTER, cx + (float) (r * Math.cos(t)), cy + (float) (r * Math.sin(t)), 0.6f * a);
            }
        }

        RadarScope.self(graphics, cx, cy, style, a);
        String range = (int) RADAR_RANGE + " m";
        if (faulty) {                                       // the warning itself stays readable
            boolean blink = (System.currentTimeMillis() / 300) % 2 == 0;
            RadarScope.labels(graphics, cx, cy, RADAR_RADIUS, "RADAR MALFUNCTION", blink ? 0xFF4040 : 0x993030, range, style, radarAlpha);
        } else {
            RadarScope.labels(graphics, cx, cy, RADAR_RADIUS, "RADAR", style.accent(), range, style, a);
        }
    };
}
