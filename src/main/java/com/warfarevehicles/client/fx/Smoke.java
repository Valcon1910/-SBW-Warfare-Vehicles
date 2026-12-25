package com.warfarevehicles.client.fx;

import com.atsuishio.superbwarfare.client.particle.CannonMuzzleFlareOption;
import com.atsuishio.superbwarfare.client.particle.CustomCloudOption;
import com.atsuishio.superbwarfare.client.particle.CustomFlareOption;
import com.atsuishio.superbwarfare.init.ModParticleTypes;
import net.minecraft.world.phys.Vec3;

/** SBW's fire and smoke, with the values SBW gives them itself. */
final class Smoke {

    private Smoke() {
    }

    private static float spread() {
        return 2 * (Fx.RANDOM.nextFloat() - 0.5f);
    }

    /** SBW's missile trail: flame that turns to brown smoke. ``size``: 0.25, 0.4 and 0.75 are its small, medium and large. */
    static void trail(Vec3 p, float size) {
        boolean small = size < 0.33f;
        float r = spread(), off = 0.08f + 0.16f * size;
        Fx.add(new CustomFlareOption(0.5f, 0.43f, 0.36f, small ? 80 : 160, small ? 0.9f : 0.93f, (int) (10 + 8 * r), small ? 0.01f : 0.03f, size), 1f,
                p.x + r * off, p.y + r * off, p.z + r * off, 0, 0, 0);
    }

    /** SBW's grey shell smoke; ``life`` in ticks (it lasts up to twice that). */
    static void grey(Vec3 p, float size, int life, double vx, double vy, double vz) {
        float r = Fx.RANDOM.nextFloat();
        Fx.add(new CustomCloudOption(0.6f, 0.58f, 0.57f, (int) (life * (1 + 0.33f * r)), size * (1 + 0.33f * r), 0f, false, false), 1f, p.x, p.y, p.z, vx, vy, vz);
    }

    /** The same rising, as SBW's burning vehicles do: red flame that cools, and a shorter-lived orange one. */
    static void redFire(Vec3 p, float size, double vx, double vy, double vz) {
        float r = spread();
        Fx.add(new CustomCloudOption(1f, 0.1f, 0f, (int) (240 + 40 * r), 2.5f + 0.5f * r, -0.07f, true, true), size, p.x, p.y, p.z, vx, vy, vz);
    }

    static void orangeFire(Vec3 p, float size, double vx, double vy, double vz) {
        float r = spread();
        Fx.add(new CustomCloudOption(1f, 0.35f, 0f, (int) (80 + 40 * r), 1.5f + 0.5f * r, -0.07f, false, true), size, p.x, p.y, p.z, vx, vy, vz);
    }

    static void spark(Vec3 p, double vx, double vy, double vz) {
        Fx.add(ModParticleTypes.FIRE_STAR.get(), 1f, p.x, p.y, p.z, vx, vy, vz);
    }

    /** One puff of SBW's cannon blast: ``shade`` 1 is flame, darker is smoke; ``grow``: gained per tick. */
    static void muzzle(Vec3 p, Vec3 dir, float shade, int life, float fade, float grow, float size, double speed, double spread) {
        Fx.add(new CannonMuzzleFlareOption(shade, shade, shade, life, fade, shade > 0.9f ? 1 : 2, grow), size, p.x, p.y, p.z,
                dir.x * speed + Fx.gauss(spread), dir.y * speed + Fx.gauss(spread), dir.z * speed + Fx.gauss(spread));
    }
}
