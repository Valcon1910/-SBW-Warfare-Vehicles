package com.warfarevehicles.client.cockpit;

import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.warfarevehicles.client.hud.RadarDrawing;
import com.warfarevehicles.client.hud.RadarHudOverlay;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.StealthSystem;
import com.warfarevehicles.entity.Stealthy;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * The working instruments of the RAH-66's two crew stations, drawn on the panels of the model:
 * a flight page (pilot) or stores page (gunner) and a tactical radar on the two large displays,
 * engine and cloak pages on the two small ones, a strip of warning lights under the glareshield
 * and two rows of blinking panel lamps. Only drawn for a viewer close enough to read them.
 *
 * <p>Panel positions are the ones in tools/rah66/cockpit.py (PILOT_PANEL, GUNNER_PANEL, DISPLAYS).
 */
public final class CockpitDisplays {

    private static final double VIEW_DISTANCE = 9;

    /** Panel face: bottom and top edge as {station, height}, in metres from the nose tip and the ground. */
    private static final float[][] PANELS = {{1.50f, 1.35f, 1.58f, 1.83f}, {2.80f, 1.55f, 2.90f, 2.02f}};
    private static final float ROTOR_STATION = 5.40f;
    /** x (aircraft left), height up the panel, width, height: left and right MFD, left and right small display, warning strip. */
    private static final float[][] DISPLAYS = {{0.118f, 0.265f, 0.20f, 0.22f}, {-0.118f, 0.265f, 0.20f, 0.22f},
            {0.340f, 0.170f, 0.13f, 0.13f}, {-0.340f, 0.170f, 0.13f, 0.13f}, {0f, 0.442f, 0.62f, 0.034f}};
    private static final float[] LAMPS = {0f, 0.075f, 0.42f, 0.05f};
    /** The screens stand this far off the panel. */
    private static final float SCREEN_OUT = 0.0305f, PANEL_OUT = 0.001f;

    private static final int GREEN = 0x4CFF6A, DIM = 0x1F8A38, WHITE = 0xE8F4EA, AMBER = 0xFFB52E, RED = 0xFF3B30,
            CYAN = 0x55D8FF, SKY = 0x1C5FA8, EARTH = 0x6A4420, OFF = 0x26302A;

    private static final float SWEEP_SPEED = 70f / 20f;      // degrees per tick
    private static final float BLIP_TICKS = 100f;
    private static final float POWER_MAX = 0.12f;
    private static final float FAULT_HEALTH = 0.3f;

    /** Client state of one helicopter: how far its displays have started up, its radar picture and warnings. */
    private static final class State {
        private float on;
        private float lastTime = Float.NaN;
        private final RadarDrawing.ContactCache contacts = new RadarDrawing.ContactCache();
        private final RadarDrawing.ContactCache missiles = new RadarDrawing.ContactCache();
    }

    private static final Map<RAH66Entity, State> STATES = new WeakHashMap<>();

    private CockpitDisplays() {
    }

    /** ``pose`` is the model's own space (metres; +x = aircraft right, -z = nose). */
    public static void render(RAH66Entity heli, PoseStack pose, MultiBufferSource buffer, float partialTick) {
        if (heli.isWreck()) return;
        Vec3 eye = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
        if (heli.distanceToSqr(eye) > VIEW_DISTANCE * VIEW_DISTANCE) return;

        State state = STATES.computeIfAbsent(heli, h -> new State());
        float time = heli.tickCount + partialTick;
        float passed = Float.isNaN(state.lastTime) ? 100 : Mth.clamp(time - state.lastTime, 0, 100);
        state.lastTime = time;
        boolean powered = heli.getEnergy() > 0 && (heli.isVehicle() || heli.getPower() > 0.001f);
        state.on = Mth.clamp(state.on + passed * (powered ? 1f / 30 : -1f / 10), 0, 1);
        if (state.on <= 0) return;

        float health = heli.getHealth() / Math.max(1f, heli.getMaxHealth());
        float fault = Mth.clamp(1 - health / FAULT_HEALTH, 0, 1);
        DisplayCanvas c = new DisplayCanvas(pose, buffer);
        for (int seat = 0; seat < 2; seat++) {
            for (int d = 0; d < DISPLAYS.length; d++) {
                float[] r = DISPLAYS[d];
                pose.pushPose();
                place(pose, PANELS[seat], r, SCREEN_OUT);
                c.reset(brightness(state.on, fault, time, seat * 5 + d));
                float w = r[2] / DisplayCanvas.UNIT, h = r[3] / DisplayCanvas.UNIT;
                if (d < 4) {
                    c.rect(0, 0, w, h, 0x04100A, 1f);
                    c.layer();
                }
                switch (d) {
                    case 0 -> {
                        if (seat == 0) flight(c, heli, w, h, partialTick);
                        else stores(c, heli, w, h, time);
                    }
                    case 1 -> radar(c, heli, state, w, h, time, partialTick);
                    case 2 -> engine(c, heli, w, h, health, time);
                    case 3 -> cloak(c, heli, w, h, time);
                    default -> warnings(c, heli, state, w, h, health, time);
                }
                if (d < 4) interference(c, w, h, fault, time, seat * 5 + d);
                pose.popPose();
            }
            pose.pushPose();
            place(pose, PANELS[seat], LAMPS, PANEL_OUT);
            c.reset(state.on);
            lamps(c, LAMPS[2] / DisplayCanvas.UNIT, LAMPS[3] / DisplayCanvas.UNIT, time, seat);
            pose.popPose();
        }
    }

    /** Moves ``pose`` to the top left corner of display ``r`` on ``panel``, as its viewer sees it. */
    private static void place(PoseStack pose, float[] panel, float[] r, float out) {
        double dz = panel[2] - panel[0], dy = panel[3] - panel[1], len = Math.hypot(dz, dy);
        float tilt = (float) Math.atan2(dz, dy);
        pose.translate(0, panel[1], panel[0] - ROTOR_STATION);
        pose.mulPose(Axis.XP.rotation(tilt));                       // y now runs up the panel, z off it
        pose.translate(-r[0] - r[2] / 2, r[1] + r[3] / 2, out);
        pose.scale(DisplayCanvas.UNIT, -DisplayCanvas.UNIT, DisplayCanvas.UNIT);
    }

    private static float hash(float n) {
        float s = Mth.sin(n * 12.9898f) * 43758.547f;
        return s - Mth.floor(s);
    }

    /** Displays come on one after another; on a badly damaged aircraft they flicker. */
    private static float brightness(float on, float fault, float time, int id) {
        float b = Mth.clamp(on * 2.5f - hash(id + 1) * 1.5f, 0, 1);
        if (fault > 0 && hash(Mth.floor(time / 2) * 7 + id * 131) < 0.35f * fault) b *= 0.25f;
        return b;
    }

    private static boolean blink(float time, float period) {
        return time % period < period / 2;
    }

    // ── Pages ───────────────────────────────────────────────────────────────

    /** Artificial horizon, heading tape, speed, altitude and climb. */
    private static void flight(DisplayCanvas c, RAH66Entity heli, float w, float h, float pt) {
        float cx = w / 2, cy = h / 2 + 4, x0 = 20, x1 = w - 20, y0 = 16, y1 = h - 10;
        float roll = (float) Math.toRadians(heli.getRoll(pt)), pitch = heli.getViewXRot(pt);
        float k = 1.1f;                                             // units per degree
        c.rect(x0, y0, x1 - x0, y1 - y0, SKY, 1f);
        c.layer();
        // ground: the part of the window below the horizon line
        float sin = Mth.sin(-roll), cos = Mth.cos(-roll);
        float hx = cx + sin * pitch * k, hy = cy - cos * pitch * k;
        float[] corners = {x0, y0, x0, y1, x1, y1, x1, y0};
        float[] poly = new float[16];
        int n = 0;
        for (int i = 0; i < 4; i++) {
            float ax = corners[2 * i], ay = corners[2 * i + 1], bx = corners[(2 * i + 2) % 8], by = corners[(2 * i + 3) % 8];
            float da = -(ax - hx) * sin + (ay - hy) * cos, db = -(bx - hx) * sin + (by - hy) * cos;
            if (da >= 0) {
                poly[n++] = ax;
                poly[n++] = ay;
            }
            if (da >= 0 != db >= 0) {
                float t = da / (da - db);
                poly[n++] = ax + (bx - ax) * t;
                poly[n++] = ay + (by - ay) * t;
            }
        }
        for (int i = 1; i + 1 < n / 2; i++) {
            c.quad(poly[0], poly[1], poly[2 * i], poly[2 * i + 1], poly[2 * i + 2], poly[2 * i + 3],
                    poly[2 * i + 2], poly[2 * i + 3], EARTH, 1f);
        }
        c.layer();
        for (int a = -90; a <= 90; a += 10) {                       // pitch ladder
            float half = a == 0 ? 40 : a % 20 == 0 ? 12 : 7, off = (a + pitch) * -k;
            float mx = cx - sin * off, my = cy + cos * off;
            float ex = cos * half, ey = sin * half;
            if (Math.min(my - Math.abs(ey), my + Math.abs(ey)) < y0 + 1 || my + Math.abs(ey) > y1 - 1
                    || mx - Math.abs(ex) < x0 || mx + Math.abs(ex) > x1) continue;
            c.line(mx - ex, my - ey, mx + ex, my + ey, 0.7f, WHITE, 0.85f);
        }
        c.layer();
        c.line(cx - 16, cy, cx - 6, cy, 1.4f, AMBER, 1f);           // the aircraft
        c.line(cx + 6, cy, cx + 16, cy, 1.4f, AMBER, 1f);
        c.rect(cx - 0.8f, cy - 0.8f, 1.6f, 1.6f, AMBER, 1f);
        // heading tape
        float heading = Mth.positiveModulo(heli.getViewYRot(pt) + 180, 360);
        for (int a = (int) (heading / 10) * 10 - 40; a <= heading + 40; a += 10) {
            float x = cx + (a - heading);
            if (x < 6 || x > w - 6) continue;
            int deg = Math.floorMod(a, 360);
            c.line(x, 10, x, a % 30 == 0 ? 13 : 12, 0.6f, GREEN, 0.9f);
            if (a % 30 == 0) c.centred(deg % 90 == 0 ? "NESW".substring(deg / 90, deg / 90 + 1) : "" + deg / 10, x, 3, 6, GREEN, 1f);
        }
        c.line(cx, 13, cx, 16, 1f, AMBER, 1f);
        Vec3 v = heli.getDeltaMovement();
        c.centred("KMH", x0 / 2, cy - 14, 5, DIM, 1f);
        c.centred("" + Math.round(v.horizontalDistance() * 72), x0 / 2, cy - 4, 7, GREEN, 1f);
        c.centred("ALT", w - x0 / 2, cy - 14, 5, DIM, 1f);
        c.centred("" + (int) Math.max(0, heli.getHeightAboveGround()), w - x0 / 2, cy - 4, 7, GREEN, 1f);
        float climb = heli.onGround() ? 0 : Mth.clamp((float) v.y * 20, -15, 15);
        c.rect(w - 4, climb > 0 ? cy + 12 - climb : cy + 12, 2, Math.max(0.6f, Math.abs(climb)), climb < -8 ? RED : GREEN, 1f);
        c.text("HDG " + String.format("%03d", (int) heading), 3, h - 8, 6, GREEN, 1f);
        c.right(heli.onGround() ? "GND" : "FLT", w - 3, h - 8, 6, GREEN, 1f);
    }

    /** The gunner's page: every weapon with its rounds, and where the gun is pointing. */
    private static void stores(DisplayCanvas c, RAH66Entity heli, float w, float h, float time) {
        c.centred("STORES", w / 2, 3, 6, CYAN, 1f);
        String[] names = {"XM301", "HYDRA", "AGM-114", "AIM-92"};
        String[] keys = {"Cannon", "Hydra", RAH66Entity.HELLFIRE_WEAPON, RAH66Entity.STINGER_WEAPON};
        String pilots = heli.getGunName(0, heli.getWeaponIndex(0));
        for (int i = 0; i < names.length; i++) {
            float y = 14 + i * 10;
            int rounds = heli.getAmmoCount(keys[i]);
            boolean chosen = i == 0 || keys[i].equals(pilots);
            int colour = rounds > 0 ? GREEN : blink(time, 16) ? RED : DIM;
            if (chosen) c.frame(3, y - 2, w - 6, 10, 0.6f, colour, 0.9f);
            c.text(names[i], 6, y, 6, colour, 1f);
            c.right(rounds > 9999 ? "∞" : "" + rounds, w - 6, y, 6, colour, 1f);
        }
        float cx = w / 2, cy = h - 27, r = 21;                      // gun bearing
        c.ring(cx, cy, r, 0.6f, DIM, 1f);
        c.line(cx, cy - r, cx, cy - r + 4, 0.8f, WHITE, 1f);
        float gun = heli.getTurretYRot();
        c.wedge(cx, cy, r - 1, gun - 6, gun + 6, GREEN, 0.35f);
        c.layer();
        double a = Math.toRadians(gun);
        c.line(cx, cy, cx + (r - 1) * (float) Math.sin(a), cy - (r - 1) * (float) Math.cos(a), 1.2f, GREEN, 1f);
        c.rect(cx - 1.5f, cy - 2.5f, 3, 5, WHITE, 1f);
        c.text("AZ", 4, h - 16, 5, DIM, 1f);
        c.text("" + Math.round(Mth.wrapDegrees(gun)), 4, h - 9, 6, GREEN, 1f);
        c.right("EL", w - 4, h - 16, 5, DIM, 1f);
        c.right("" + Math.round(-heli.getTurretXRot()), w - 4, h - 9, 6, GREEN, 1f);
    }

    /** Heading-up radar: contacts light up as the sweep passes them and fade until it comes round again. */
    private static void radar(DisplayCanvas c, RAH66Entity heli, State state, float w, float h, float time, float pt) {
        float cx = w / 2, cy = h / 2 + 2, r = 44, range = RadarHudOverlay.RADAR_RANGE;
        float sweep = time * SWEEP_SPEED % 360;
        c.ring(cx, cy, r, 0.8f, GREEN, 0.9f);
        c.ring(cx, cy, r * 2 / 3, 0.5f, DIM, 0.9f);
        c.ring(cx, cy, r / 3, 0.5f, DIM, 0.9f);
        c.line(cx - r, cy, cx + r, cy, 0.4f, DIM, 0.7f);
        c.line(cx, cy - r, cx, cy + r, 0.4f, DIM, 0.7f);
        c.layer();
        for (int i = 0; i < 10; i++) c.wedge(cx, cy, r, sweep - 5 * (i + 1), sweep - 5 * i, GREEN, 0.30f * (1 - i / 10f));
        double s = Math.toRadians(sweep);
        c.line(cx, cy, cx + r * (float) Math.sin(s), cy - r * (float) Math.cos(s), 0.8f, GREEN, 1f);
        c.layer();
        float yaw = heli.getViewYRot(pt);
        double yr = Math.toRadians(yaw), cos = Math.cos(yr), sin = Math.sin(yr);
        for (int i = 0; i < 4; i++) {                               // north, east ... round the rim
            double a = Math.toRadians(i * 90 - yaw - 180);
            c.centred("NESW".substring(i, i + 1), cx + (r + 5) * (float) Math.sin(a), cy - (r + 5) * (float) Math.cos(a) - 3, 6,
                    i == 0 ? AMBER : GREEN, 1f);
        }
        List<Entity> contacts = state.contacts.get(heli.level(), () -> heli.level().getEntities(heli,
                heli.getBoundingBox().inflate(range), e -> RadarHudOverlay.detects(heli, e)));
        int seen = 0;
        for (Entity e : contacts) {
            double dx = e.getX() - heli.getX(), dz = e.getZ() - heli.getZ();
            float x = (float) -(dx * cos + dz * sin) / range * r, y = (float) -(-dx * sin + dz * cos) / range * r;
            if (x * x + y * y > (r - 2) * (r - 2)) continue;
            seen++;
            float bearing = (float) Math.toDegrees(Math.atan2(x, -y));
            float age = Mth.positiveModulo(sweep - bearing, 360) / SWEEP_SPEED;
            float glow = Stealthy.flashing(e) ? 1f : 1 - age / BLIP_TICKS;
            if (glow <= 0) continue;
            boolean air = !e.onGround() && !e.isInWater();
            int colour = air ? RED : AMBER;
            c.quad(cx + x, cy + y - 2.4f, cx + x - 2.4f, cy + y, cx + x, cy + y + 2.4f, cx + x + 2.4f, cy + y, colour, glow);
            c.text("" + (int) Math.sqrt(dx * dx + dz * dz), cx + x + 3, cy + y - 5, 4.5f, colour, glow);
        }
        c.quad(cx, cy - 3, cx - 2.2f, cy + 2.5f, cx, cy + 1.2f, cx + 2.2f, cy + 2.5f, WHITE, 1f);
        c.text("TAC", 2, 2, 5, CYAN, 1f);
        c.right((int) range + "M", w - 2, 2, 5, DIM, 1f);
        c.text("TGT " + seen, 2, h - 7, 5, seen > 0 ? AMBER : DIM, 1f);
    }

    /** Engine power, energy and airframe. */
    private static void engine(DisplayCanvas c, RAH66Entity heli, float w, float h, float health, float time) {
        c.centred("ENG", w / 2, 3, 6, CYAN, 1f);
        float energy = heli.getEnergy() / (float) Math.max(1, heli.getMaxEnergy());
        float[] v = {Mth.clamp(heli.getPower() / POWER_MAX, 0, 1), energy, health};
        String[] names = {"PWR", "NRG", "HUL"};
        for (int i = 0; i < 3; i++) {
            float x = 7 + i * 19, top = 14, full = h - 30;
            int colour = i > 0 && v[i] < 0.25f ? blink(time, 12) ? RED : DIM : i > 0 && v[i] < 0.5f ? AMBER : GREEN;
            c.frame(x, top, 12, full, 0.6f, DIM, 1f);
            for (int s = 0; s < 10; s++) {
                if (v[i] * 10 > s) c.rect(x + 2, top + full - 2.5f - (s + 1) * (full - 4) / 10 + 1, 8, (full - 4) / 10 - 0.8f, colour, 1f);
            }
            c.centred(names[i], x + 6, h - 14, 5, DIM, 1f);
            c.centred("" + Math.round(v[i] * 100), x + 6, h - 7, 5, colour, 1f);
        }
    }

    /** The cloak: the aircraft's outline, drawn solid, broken or as a ghost. */
    private static void cloak(DisplayCanvas c, RAH66Entity heli, float w, float h, float time) {
        StealthSystem s = heli.stealth();
        c.centred("CLOAK", w / 2, 3, 6, CYAN, 1f);
        String label = s.glitching() ? "FAIL" : s.cloaked() ? "ACTIVE" : s.switchedOff() ? "OFF" : s.secondsToCloak() > 0
                ? s.secondsToCloak() + " S" : "READY";
        int colour = s.glitching() ? RED : s.cloaked() ? CYAN : s.switchedOff() ? DIM : AMBER;
        float cx = w / 2, cy = h / 2 + 1;
        float a = s.cloaked() ? 0.35f + 0.25f * Mth.sin(time * 0.15f) : 1f;
        float jump = s.glitching() ? (hash(Mth.floor(time)) - 0.5f) * 8 : 0;
        c.rect(cx - 2 + jump, cy - 14, 4, 18, colour, a);           // fuselage, boom, tail, wings
        c.rect(cx - 1, cy + 4, 2, 11, colour, a);
        c.rect(cx - 5 - jump, cy + 13, 10, 2, colour, a);
        c.rect(cx - 9, cy - 3, 18, 3, colour, a);
        if (s.cloaked()) {
            float r = 10 + time % 40 / 40 * 10;                     // rings running outwards
            c.ring(cx, cy, r, 0.6f, colour, 1 - (r - 10) / 10);
        } else {
            c.ring(cx, cy, 19, 0.6f, colour, 0.6f);
        }
        c.centred(label, cx, h - 9, 6, colour, s.glitching() && !blink(time, 6) ? 0.3f : 1f);
    }

    private static void warnings(DisplayCanvas c, RAH66Entity heli, State state, float w, float h, float health, float time) {
        String me = heli.getStringUUID();
        boolean missile = !state.missiles.get(heli.level(), () -> heli.level().getEntities(heli,
                heli.getBoundingBox().inflate(256), e -> e instanceof MissileProjectile m && me.equals(m.getTargetUUID()))).isEmpty();
        boolean engine = heli.getMainEngineDamaged() || heli.getSubEngineDamaged();
        boolean energy = heli.getEnergy() < heli.getMaxEnergy() * 0.15f;
        boolean low = !heli.onGround() && heli.getHeightAboveGround() < 12 && heli.getDeltaMovement().y < -0.35;
        StealthSystem s = heli.stealth();
        boolean master = missile || engine || energy || low || health < 0.4f;
        String[] names = {"MASTER", "MISSILE", "ENGINE", "PULL UP", "ENERGY", "HULL", "GEAR DN", "CLOAK"};
        boolean[] lit = {master, missile, engine, low, energy, health < 0.4f, !heli.isGearUp(), s.cloaked()};
        int[] colours = {RED, RED, AMBER, RED, AMBER, AMBER, GREEN, s.glitching() ? RED : CYAN};
        float cell = w / names.length;
        for (int i = 0; i < names.length; i++) {
            boolean steady = i >= 6 && !(i == 7 && s.glitching());
            boolean on = lit[i] && (steady || blink(time, i == 1 ? 6 : 14));
            c.rect(i * cell + 1, 1, cell - 2, h - 2, on ? colours[i] : OFF, on ? 1f : 0.9f);
        }
        c.layer();
        for (int i = 0; i < names.length; i++) {
            boolean steady = i >= 6 && !(i == 7 && s.glitching());
            boolean on = lit[i] && (steady || blink(time, i == 1 ? 6 : 14));
            c.centred(names[i], (i + 0.5f) * cell, h / 2 - 2.6f, 5.6f, on ? 0x0A0A0A : lit[i] ? colours[i] : 0x5E6C62, 1f);
        }
    }

    /** Two rows of small lamps, most of them steady, some blinking each at its own pace. */
    private static void lamps(DisplayCanvas c, float w, float h, float time, int seat) {
        int n = 14;
        for (int row = 0; row < 2; row++) {
            for (int i = 0; i < n; i++) {
                float a = hash(i * 3.7f + row * 17 + seat * 41), b = hash(i * 9.1f + row * 5 + seat * 23);
                boolean on = a < 0.35f || a < 0.8f && Mth.sin(time * (0.08f + 0.3f * b) + b * 40) > 0.1f;
                int colour = b < 0.5f ? GREEN : b < 0.75f ? AMBER : b < 0.9f ? CYAN : RED;
                c.rect((i + 0.5f) * w / n - 2, (row + 0.5f) * h / 2 - 1.5f, 4, 3, on ? colour : OFF, on ? 0.95f : 0.7f);
            }
        }
    }

    /** On a badly damaged aircraft bright bars roll over the screens. */
    private static void interference(DisplayCanvas c, float w, float h, float fault, float time, int id) {
        if (fault <= 0) return;
        c.layer();
        int step = Mth.floor(time);
        for (int i = 0; i < 4; i++) {
            if (hash(step * 3 + i * 57 + id * 11) > 0.6f * fault) continue;
            float y = hash(step + i * 19 + id * 7) * (h - 4);
            c.rect(0, y, w, 0.6f + 3 * hash(step + i * 5 + id), WHITE, 0.25f);
        }
    }
}
