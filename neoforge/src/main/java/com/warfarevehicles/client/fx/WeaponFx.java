package com.warfarevehicles.client.fx;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Trails and launch effects of the missiles and torpedoes, called once per client tick. */
public final class WeaponFx {

    private WeaponFx() {
    }

    private static Vec3 before(Entity e) {
        return new Vec3(e.xo, e.yo, e.zo);
    }

    /** Unit vector the entity moved along this tick (up if it stood still). */
    private static Vec3 course(Entity e) {
        Vec3 d = e.position().subtract(before(e));
        return d.lengthSqr() < 1e-6 ? new Vec3(0, 1, 0) : d.normalize();
    }

    /** ``k``: size of the motor. White smoke along the whole path flown this tick, and the flame. */
    public static void motorTrail(Entity e, float k, float thrust) {
        Vec3 to = e.position(), from = before(e), dir = course(e);
        double tail = 1.6 * k + 0.4;
        double len = to.distanceTo(from);
        Look smoke = k > 0.5f ? Look.BOOSTER : Look.THIN;
        int n = Math.max(1, (int) Math.ceil(len / (k > 0.5f ? 1.1 * k : 0.8)));
        for (int i = 0; i < n; i++) {
            Vec3 p = from.lerp(to, (i + Fx.RANDOM.nextDouble()) / n).subtract(dir.scale(tail));
            Fx.puff(smoke, k * (0.75f + 0.25f * thrust), p, -dir.x * 0.12 + Fx.gauss(0.012), -dir.y * 0.12 + Fx.gauss(0.012),
                    -dir.z * 0.12 + Fx.gauss(0.012));
        }
        for (int i = 0; i < 2; i++) {
            Vec3 p = to.subtract(dir.scale(tail + i * 0.5 * k));
            Vec3 v = to.subtract(from).scale(0.6);
            Fx.puff(Look.FLAME, k * (1f - 0.3f * i) * thrust, p, v.x, v.y, v.z);
        }
    }

    /** Burn-out: the last ragged smoke, and the pieces of the separation joint. */
    public static void separation(Entity e, float k) {
        Vec3 p = e.position().subtract(course(e).scale(1.6 * k));
        for (int i = 0; i < 6; i++) Fx.puff(Look.THIN, k * 1.6f, p, Fx.gauss(0.08), Fx.gauss(0.08), Fx.gauss(0.08));
        for (int i = 0; i < 5; i++) Fx.puff(Look.SPARK, k, p, Fx.gauss(0.18), Fx.gauss(0.18), Fx.gauss(0.18));
    }

    /** A cruise missile's turbofan: only a shimmer of exhaust. */
    public static void turbofan(Entity e) {
        Vec3 p = e.position().subtract(course(e).scale(2.0));
        Fx.puff(Look.HAZE, 1f, p, Fx.gauss(0.01), Fx.gauss(0.01), Fx.gauss(0.01));
    }

    /** Burnt out: nothing, or the glow round a body moving fast enough to burn. */
    public static void coast(Entity e, float k, boolean hypersonic) {
        if (!hypersonic) return;
        Vec3 to = e.position(), from = before(e), v = to.subtract(from).scale(0.85);
        for (int i = 0; i < 3; i++) Fx.puff(Look.PLASMA, k * 0.6f, from.lerp(to, i / 3.0), v.x, v.y, v.z);
        for (int i = 0; i < 4; i++) Fx.puff(Look.THIN, k * 0.7f, from.lerp(to, Fx.RANDOM.nextDouble()), 0, 0, 0);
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
