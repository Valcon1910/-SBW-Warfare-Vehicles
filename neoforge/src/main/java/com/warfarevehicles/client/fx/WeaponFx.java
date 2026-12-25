package com.warfarevehicles.client.fx;

import com.atsuishio.superbwarfare.client.particle.CustomCloudOption;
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

    /** SBW's missile trail along the whole path flown this tick. ``k``: size of the motor. */
    public static void motorTrail(Entity e, float k, float thrust) {
        Vec3 to = e.position(), dir = course(e), from = trailedTo(e, to);
        float size = Math.max(0.25f, Math.min(1f, 0.75f * k)) * (0.6f + 0.4f * thrust);
        double gap = size < 0.33f ? 1 : size < 0.55f ? 1.5 : 2, tail = 1.6 * k + 0.4;    // as far apart as SBW's
        int n = Math.max(1, Math.min(16, (int) Math.ceil(to.distanceTo(from) / gap)));
        for (int i = 0; i < n; i++) Smoke.trail(from.lerp(to, (i + 1.0) / n).subtract(dir.scale(tail)), size);
    }

    /** Burn-out: the last ragged smoke, and the pieces of the separation joint. */
    public static void separation(Entity e, float k) {
        Vec3 p = e.position().subtract(course(e).scale(1.6 * k));
        for (int i = 0; i < 6; i++) Smoke.grey(p, 1.5f * k, 60, Fx.gauss(0.15), Fx.gauss(0.15), Fx.gauss(0.15));
        for (int i = 0; i < 6; i++) Smoke.spark(p, Fx.gauss(0.2), Fx.gauss(0.2), Fx.gauss(0.2));
    }

    /** A cruise missile's turbofan: only a wisp of exhaust. */
    public static void turbofan(Entity e) {
        wisps(e, 0.6f, 14, course(e).scale(2.0));
    }

    /** Dark exhaust of old turbojets, left hanging behind the aircraft. ``power``: 0 to 1. */
    public static void jetSmoke(Entity e, Vec3 nozzle, float power) {
        Vec3 v = new Vec3(e.getX() - e.xo, e.getY() - e.yo, e.getZ() - e.zo).scale(0.25);
        Smoke.grey(nozzle.subtract(v.scale(4 * Fx.RANDOM.nextDouble())), 1f + power, 24, v.x, v.y, v.z);
    }

    /** Burnt out: a thread of smoke, or fire round a body moving fast enough to burn. */
    public static void coast(Entity e, float k, boolean hypersonic) {
        wisps(e, 0.5f + 0.5f * k, hypersonic ? 40 : 16, Vec3.ZERO);
        if (!hypersonic) return;
        Vec3 to = e.position(), v = to.subtract(before(e)).scale(0.85);
        for (int i = 0; i < 3; i++) Fx.add(new CustomCloudOption(1f, 0.45f, 0.1f, 4, 3f * k, 0f, false, true), 1f, to.x, to.y, to.z, v.x, v.y, v.z);
    }

    private static void wisps(Entity e, float size, int life, Vec3 back) {
        Vec3 to = e.position(), from = before(e);
        int n = Math.max(1, Math.min(8, (int) Math.ceil(to.distanceTo(from) / 2)));
        for (int i = 0; i < n; i++) Smoke.grey(from.lerp(to, (i + Fx.RANDOM.nextDouble()) / n).subtract(back), size, life, 0, 0, 0);
    }

    /** Hot launch: flame and exhaust blown up out of the cell round the missile, then smoke rolling over the deck. */
    public static void launchCloud(Level level, Vec3 cell, float k, int tick) {
        if (tick < 6) {
            for (int i = 0; i < 2; i++) Smoke.muzzle(cell.add(0, 0.5, 0), new Vec3(0, 1, 0), 1f, 8, 0.7f, 0.2f * k, 0.6f * k, 0.5, 0.06);
        }
        for (int i = 0; i < (int) Math.ceil(3 * k); i++) {
            double a = Fx.RANDOM.nextDouble() * Math.PI * 2, s = Fx.between(0.3, 1.0) * k;
            Smoke.grey(new Vec3(cell.x + Math.cos(a) * 0.6 * k, cell.y + 0.5, cell.z + Math.sin(a) * 0.6 * k), 4f * k, 55,
                    Math.cos(a) * s, Fx.between(0, 0.25), Math.sin(a) * s);
        }
    }

    /** A gun going off, with SBW's cannon blast. ``k``: size of the gun (1 = 155 mm). */
    public static void gunBlast(Vec3 muzzle, Vec3 dir, float k) {
        if (k < 0.3f) {                                          // light guns fire too fast for more
            Smoke.muzzle(muzzle, dir, 1f, 5, 0.7f, 0.02f, 0.25f, 0.2, 0);
            return;
        }
        boolean big = k >= 1;
        float size = big ? 0.55f * k : 0.6f, grow = big ? 0.45f * k : 0.15f;
        for (int i = 0; i < (big ? 9 : 4); i++) Smoke.muzzle(muzzle, dir, 1f, 8, 0.7f, grow * (big ? 1.8f : 1f), size, Fx.between(0.6, 1.0) * k, 0.06 * k);
        for (int i = 0; i < (big ? 6 : 3); i++) {                // smoke, the slower the longer it stays
            float t = i / (big ? 5f : 2f);
            Smoke.muzzle(muzzle, dir, 0.4f + 0.1f * t, (int) (36 + 12 * t), 0.84f + 0.08f * t, grow * (1 - 0.8f * t), size, (0.6 - 0.5 * t) * k, 0);
        }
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
        for (int i = 0; i < 6; i++) Smoke.grey(p, 1.5f, 30, Fx.gauss(0.15), Fx.gauss(0.1), Fx.gauss(0.15));
        for (int i = 0; i < 4; i++) Smoke.spark(p, Fx.gauss(0.2), Fx.gauss(0.1), Fx.gauss(0.2));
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
