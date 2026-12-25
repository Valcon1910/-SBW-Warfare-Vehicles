package com.warfarevehicles.client.fx;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.Map;
import java.util.WeakHashMap;

/** Trails and launch effects of the missiles and torpedoes, called once per client tick. */
public final class WeaponFx {

    private WeaponFx() {
    }

    private static Vec3 before(Entity e) {
        return new Vec3(e.xo, e.yo, e.zo);
    }

    /** Where each missile's trail has got to: its position is corrected by the server now and then, which would leave gaps. */
    private static final Map<Entity, Vec3> TRAILS = new WeakHashMap<>();

    private static Vec3 trailedTo(Entity e, Vec3 to) {
        Vec3 last = TRAILS.put(e, to);
        return last == null || last.distanceToSqr(to) > 900 ? before(e) : last;
    }

    /** Unit vector the entity moved along this tick (up if it stood still). */
    private static Vec3 course(Entity e) {
        Vec3 d = e.position().subtract(before(e));
        return d.lengthSqr() < 1e-6 ? new Vec3(0, 1, 0) : d.normalize();
    }

    /**
     * ``k``: size of the motor. From the nozzle back: a glow, the flame, smoke still lit by it, then the
     * white trail along the whole path flown this tick, with a faint veil round a big booster's.
     */
    public static void motorTrail(Entity e, float k, float thrust) {
        Vec3 to = e.position(), dir = course(e), v = to.subtract(before(e)), from = trailedTo(e, to);
        double tail = 1.6 * k + 0.4, len = to.distanceTo(from);
        boolean big = k > 0.5f;
        Look smoke = big ? Look.BOOSTER : Look.THIN;
        double gap = big ? 0.85 * k : 0.38;
        int n = Math.max(1, Math.min(24, (int) Math.ceil(len / gap)));
        float wide = k * (0.75f + 0.25f * thrust) * (big ? 1f : 1.9f);
        for (int i = 0; i < n; i++) {
            Vec3 p = from.lerp(to, (i + Fx.RANDOM.nextDouble()) / n).subtract(dir.scale(tail));
            double out = 0.016 + 0.014 * k;                            // it leaves the nozzle turbulent
            Fx.puff(smoke, wide, p, -dir.x * 0.14 + Fx.gauss(out), -dir.y * 0.14 + Fx.gauss(out), -dir.z * 0.14 + Fx.gauss(out));
            if (big && i % 3 == 0) Fx.puff(Look.VEIL, k, p, Fx.gauss(0.03), Fx.gauss(0.02), Fx.gauss(0.03));
        }
        for (int i = 0; i < 3; i++) {
            double back = tail + (0.5 + i * 0.9) * k;
            Fx.puff(Look.HOT, k * (0.9f + 0.25f * i) * thrust, to.subtract(dir.scale(back)), v.x * 0.35, v.y * 0.35, v.z * 0.35);
        }
        for (int i = 0; i < 4; i++) {                                  // narrows toward its tip
            Fx.puff(Look.FLAME, k * (1.1f - 0.22f * i) * thrust, to.subtract(dir.scale(tail + i * 0.42 * k)), v.x * 0.8, v.y * 0.8, v.z * 0.8);
        }
        Fx.puff(Look.NOZZLE, k * (0.8f + 0.3f * Fx.RANDOM.nextFloat()) * thrust, to.subtract(dir.scale(tail)), v.x * 0.9, v.y * 0.9, v.z * 0.9);
        if (Fx.RANDOM.nextFloat() < 0.5f * k) {
            Fx.puff(Look.SPARK, k, to.subtract(dir.scale(tail)), v.x * 0.3 + Fx.gauss(0.09), v.y * 0.3 + Fx.gauss(0.09), v.z * 0.3 + Fx.gauss(0.09));
        }
    }

    /** Burn-out: the last ragged smoke, and the pieces of the separation joint. */
    public static void separation(Entity e, float k) {
        Vec3 p = e.position().subtract(course(e).scale(1.6 * k));
        for (int i = 0; i < 9; i++) Fx.puff(Look.BOOSTER, k * 0.8f, p, Fx.gauss(0.10), Fx.gauss(0.10), Fx.gauss(0.10));
        for (int i = 0; i < 4; i++) Fx.streamer(Look.WHITE_STREAMER, 0.5f * k, p, Fx.gauss(0.22), Fx.gauss(0.22), Fx.gauss(0.22));
        for (int i = 0; i < 8; i++) Fx.puff(Look.SPARK, k, p, Fx.gauss(0.2), Fx.gauss(0.2), Fx.gauss(0.2));
    }

    /** A cruise missile's turbofan: only a shimmer of exhaust. */
    public static void turbofan(Entity e) {
        Vec3 to = e.position(), from = before(e), back = course(e).scale(2.0);
        int n = Math.max(1, Math.min(4, (int) Math.ceil(to.distanceTo(from) / 0.9)));
        for (int i = 0; i < n; i++) {
            Fx.puff(Look.HAZE, 1f, from.lerp(to, (i + Fx.RANDOM.nextDouble()) / n).subtract(back), Fx.gauss(0.01), Fx.gauss(0.01), Fx.gauss(0.01));
        }
    }

    /** Dark exhaust of old turbojets, left hanging behind the aircraft. ``power``: 0 to 1. */
    public static void jetSmoke(Entity e, Vec3 nozzle, float power) {
        Vec3 v = new Vec3(e.getX() - e.xo, e.getY() - e.yo, e.getZ() - e.zo).scale(0.25);
        Fx.puff(Look.SOOT, 0.5f + 0.7f * power, nozzle.subtract(v.scale(4 * Fx.RANDOM.nextDouble())), v.x + Fx.gauss(0.02), v.y + Fx.gauss(0.02), v.z + Fx.gauss(0.02));
    }

    /** Burnt out: a thread of vapour, or the glow round a body moving fast enough to burn. */
    public static void coast(Entity e, float k, boolean hypersonic) {
        Vec3 to = e.position(), from = before(e), v = to.subtract(from).scale(0.85);
        if (!hypersonic) {
            for (int i = 0; i < 2; i++) Fx.puff(Look.HAZE, 0.6f + 0.5f * k, from.lerp(to, (i + Fx.RANDOM.nextDouble()) / 2), 0, 0, 0);
            return;
        }
        Fx.puff(Look.NOZZLE, k * 1.6f, to, v.x, v.y, v.z);
        for (int i = 0; i < 3; i++) Fx.puff(Look.PLASMA, k * 0.6f, from.lerp(to, i / 3.0), v.x, v.y, v.z);
        for (int i = 0; i < 8; i++) Fx.puff(Look.THIN, k * 0.9f, from.lerp(to, (i + Fx.RANDOM.nextDouble()) / 8), Fx.gauss(0.01), Fx.gauss(0.01), Fx.gauss(0.01));
    }

    /** Hot launch: exhaust blown up out of the cell round the missile, then rolling over the deck. */
    public static void launchCloud(Level level, Vec3 cell, float k, int tick) {
        int up = tick < 5 ? 4 : 1;
        for (int i = 0; i < up; i++) {
            Fx.puff(Look.LAUNCH, k * 0.8f, cell.x + Fx.gauss(0.3 * k), cell.y + 0.4, cell.z + Fx.gauss(0.3 * k),
                    Fx.gauss(0.05), Fx.between(0.12, 0.34) * k, Fx.gauss(0.05));
        }
        for (int i = 0; i < (int) Math.ceil(3 * k); i++) {
            double a = Fx.RANDOM.nextDouble() * Math.PI * 2, s = Fx.between(0.1, 0.32) * k;
            Fx.puff(Look.LAUNCH, k, cell.x + Math.cos(a) * 0.6 * k, cell.y + 0.5, cell.z + Math.sin(a) * 0.6 * k,
                    Math.cos(a) * s, 0.02, Math.sin(a) * s);
        }
        if (tick < 3) Fx.puff(Look.FLASH, k * 0.7f, cell.x, cell.y + 0.6, cell.z, 0, 0.1, 0);
    }

    /** A gun going off: flash, a tongue of flame and smoke thrown out along the barrel. ``k``: size of the gun. */
    public static void gunBlast(Vec3 muzzle, Vec3 dir, float k) {
        Fx.puff(Look.FLASH, k, muzzle.add(dir.scale(k)), dir.x * 0.3 * k, dir.y * 0.3 * k, dir.z * 0.3 * k);
        if (k < 0.3f) {                                          // light guns fire too fast for more
            Fx.puff(Look.THIN, 1f, muzzle, dir.x * 0.15, dir.y * 0.15, dir.z * 0.15);
            return;
        }
        for (int i = 0; i < Math.round(3 * k); i++) blastPuff(Look.FIREBALL, 0.9f * k, muzzle, dir, k, 0.2, 0.9, 0.05);
        for (int i = 0; i < Math.round(8 * k); i++) blastPuff(Look.GUN, k, muzzle, dir, k, 0.1, 1.2, 0.09);
    }

    private static void blastPuff(Look look, float scale, Vec3 muzzle, Vec3 dir, float k, double slow, double fast, double spread) {
        double s = Fx.between(slow, fast) * k, w = spread * k;
        Fx.puff(look, scale, muzzle, dir.x * s + Fx.gauss(w), dir.y * s + Fx.gauss(w), dir.z * s + Fx.gauss(w));
    }

    /** Rising to the surface from a submerged tube in its gas bubble; the sea domes up just before it breaks out. */
    public static void capsuleRising(Entity e) {
        Vec3 to = e.position(), from = before(e);
        for (int i = 0; i < 7; i++) {
            Vec3 p = from.lerp(to, Fx.RANDOM.nextDouble());
            Fx.puff(Look.BUBBLES, 1.5f, p.x + Fx.gauss(0.45), p.y - 1, p.z + Fx.gauss(0.45), Fx.gauss(0.03), 0.12, Fx.gauss(0.03));
        }
        if (e.level().getFluidState(e.blockPosition().above(2)).isEmpty()) {
            for (int i = 0; i < 14; i++) {
                double a = Fx.RANDOM.nextDouble() * Math.PI * 2, s = Fx.between(0.03, 0.2);
                Fx.puff(Look.COLUMN, 0.8f, to.x, to.y + 2, to.z, Math.cos(a) * s, Fx.between(0.2, 0.6), Math.sin(a) * s);
            }
            for (int i = 0; i < 10; i++) {
                double a = Fx.RANDOM.nextDouble() * Math.PI * 2;
                Fx.puff(Look.SURGE, 0.7f, to.x, to.y + 2, to.z, Math.cos(a) * 0.22, 0.02, Math.sin(a) * 0.22);
            }
        }
    }

    /**
     * Foam of a ship under way: the bow wave peeling off both sides and the churned water it leaves
     * astern. ``bow`` / ``stern``: distance (blocks) from the origin; ``half``: half its beam.
     */
    public static void shipWake(Entity ship, double surface, double bow, double stern, double half) {
        double dx = ship.getX() - ship.xo, dz = ship.getZ() - ship.zo, v = Math.hypot(dx, dz);
        if (v < 0.03) return;
        double yaw = Math.toRadians(ship.getYRot()), fx = -Math.sin(yaw), fz = Math.cos(yaw);
        boolean ahead = dx * fx + dz * fz > 0;
        float k = (float) Math.min(1, v / 0.6);
        double lead = ahead ? bow : -stern, trail = ahead ? -stern : bow, way = ahead ? -1 : 1;
        for (int side = -1; side <= 1; side += 2) {
            if (Fx.RANDOM.nextFloat() > 0.35f + 0.65f * k) continue;
            double back = Fx.RANDOM.nextDouble(), along = lead + way * back * bow * 0.5, out = side * (0.6 + half * Math.min(1, back * 1.2));
            double push = side * (0.05 + 0.10 * k);
            Fx.puff(Look.SURGE, 0.35f + 0.4f * k, ship.getX() + fx * along + fz * out, surface, ship.getZ() + fz * along - fx * out,
                    fz * push, 0.015 * k, -fx * push);
        }
        for (int i = 0; i < 1 + Math.round(2 * k); i++) {
            double out = Fx.gauss(half * 0.45), along = trail + way * Fx.RANDOM.nextDouble() * 3;
            Fx.puff(Look.SURGE, 0.45f + 0.5f * k, ship.getX() + fx * along + fz * out, surface, ship.getZ() + fz * along - fx * out,
                    Fx.gauss(0.02), 0.01, Fx.gauss(0.02));
        }
    }

    /** The churned water thrown out by a ship's waterjets, spread over ``half`` blocks each side of its stern. */
    public static void waterjets(Entity ship, double surface, double stern, double half) {
        double dx = ship.getX() - ship.xo, dz = ship.getZ() - ship.zo, v = Math.hypot(dx, dz);
        if (v < 0.03) return;
        double yaw = Math.toRadians(ship.getYRot()), fx = -Math.sin(yaw), fz = Math.cos(yaw);
        if (dx * fx + dz * fz <= 0) return;
        float k = (float) Math.min(1, v / 0.9);
        double out = (Fx.RANDOM.nextDouble() * 2 - 1) * half, s = 0.15 + 0.35 * k;
        Fx.puff(Look.SURGE, 0.4f + 0.5f * k, ship.getX() - fx * stern + fz * out, surface, ship.getZ() - fz * stern - fx * out,
                -fx * s, 0.04 + 0.08 * k, -fz * s);
    }

    /** The airframe of a VL-ASROC springs open and lets go of its torpedo. */
    public static void airframeOpens(Entity e) {
        Vec3 p = e.position();
        for (int i = 0; i < 6; i++) Fx.puff(Look.THIN, 1.4f, p, Fx.gauss(0.10), Fx.gauss(0.06), Fx.gauss(0.10));
        for (int i = 0; i < 4; i++) Fx.puff(Look.SPARK, 1f, p, Fx.gauss(0.2), Fx.gauss(0.1), Fx.gauss(0.2));
    }

    /** A swimming torpedo: a thin line of bubbles from its propulsor; a splash if it falls in. */
    public static void torpedoWake(Entity e) {
        Vec3 to = e.position(), from = before(e), dir = course(e);
        if (!e.isInWater()) {
            if (!e.level().getFluidState(e.blockPosition().below(2)).isEmpty() && to.y < from.y) {
                for (int i = 0; i < 10; i++) {
                    double a = Fx.RANDOM.nextDouble() * Math.PI * 2, s = Fx.between(0.02, 0.14);
                    Fx.puff(Look.COLUMN, 0.5f, to.x, to.y - 1.5, to.z, Math.cos(a) * s, Fx.between(0.15, 0.42), Math.sin(a) * s);
                }
            }
            return;
        }
        for (int i = 0; i < 3; i++) {
            Vec3 p = from.lerp(to, Fx.RANDOM.nextDouble()).subtract(dir.scale(1.9));
            e.level().addParticle(ParticleTypes.BUBBLE, p.x + Fx.gauss(0.08), p.y + Fx.gauss(0.08), p.z + Fx.gauss(0.08), 0, 0.02, 0);
        }
        Vec3 p = from.lerp(to, 0.5).subtract(dir.scale(1.9));
        Fx.puff(Look.BUBBLES, 0.5f, p, Fx.gauss(0.01), 0.005, Fx.gauss(0.01));
    }
}
