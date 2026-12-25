package com.warfarevehicles.client.fx;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.util.RandomSource;
import net.minecraft.world.phys.Vec3;

/** Spawns the effects, SBW's particles and our own water: seen from far off (vanilla drops particles past 32 blocks), thinned by the particle setting. */
public final class Fx {

    /** Beyond this (blocks from the camera) nothing is spawned. */
    private static final double MAX_DISTANCE = 480;
    /** Beyond this only every other puff is, a little larger. */
    private static final double FAR = 160;

    static final RandomSource RANDOM = RandomSource.create();
    private static final SpriteSet[] SPRITES = new SpriteSet[Look.Sheet.values().length];

    private Fx() {
    }

    /** The sprites of the plume (0) and spray (1) particle types, from their registration. */
    public static void sprites(int sheet, SpriteSet sprites) {
        SPRITES[sheet] = sprites;
    }

    /** Fraction of puffs to spawn, by the player's particle setting. */
    private static float density() {
        return switch (Minecraft.getInstance().options.particles().get()) {
            case ALL -> 1f;
            case DECREASED -> 0.5f;
            case MINIMAL -> 0.2f;
        };
    }

    static void puff(Look look, float scale, Vec3 p, double vx, double vy, double vz) {
        puff(look, scale, p.x, p.y, p.z, vx, vy, vz);
    }

    static void puff(Look look, float scale, double x, double y, double z, double vx, double vy, double vz) {
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = mc.level;
        SpriteSet sprites = SPRITES[look.sheet().ordinal()];
        if (level == null || sprites == null) return;
        double d2 = mc.gameRenderer.getMainCamera().getPosition().distanceToSqr(x, y, z);
        if (d2 > MAX_DISTANCE * MAX_DISTANCE) return;
        float keep = density();
        if (d2 > FAR * FAR) {
            keep *= 0.5f;
            scale *= 1.3f;
        }
        if (keep < 1f && RANDOM.nextFloat() > keep) return;
        mc.particleEngine.add(new Puff(level, x, y, z, vx, vy, vz, look, scale, sprites));
    }

    /** One of SBW's (or vanilla's) particles, ``size`` times as large as it comes. */
    static void add(ParticleOptions particle, float size, double x, double y, double z, double vx, double vy, double vz) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) return;
        double d2 = mc.gameRenderer.getMainCamera().getPosition().distanceToSqr(x, y, z);
        if (d2 > MAX_DISTANCE * MAX_DISTANCE) return;
        float keep = density() * (d2 > FAR * FAR ? 0.5f : 1f);
        if (keep < 1f && RANDOM.nextFloat() > keep) return;
        Particle p = mc.particleEngine.createParticle(particle, x, y, z, vx, vy, vz);
        if (p != null && size != 1f) p.scale(size);
    }

    static double gauss(double s) {
        return RANDOM.nextGaussian() * s;
    }

    static double between(double a, double b) {
        return a + RANDOM.nextDouble() * (b - a);
    }
}
