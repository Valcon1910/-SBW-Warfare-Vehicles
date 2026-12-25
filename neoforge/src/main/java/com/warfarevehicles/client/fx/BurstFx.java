package com.warfarevehicles.client.fx;

import com.atsuishio.superbwarfare.init.ModSounds;
import com.warfarevehicles.entity.projectile.GuidedMissileEntity.Burst;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * What a warhead adds to SBW's explosion, which brings the flash, fire, smoke, sound and shake:
 * bits of the ground, sparks off a hull or in the air, and on and under the water a white column
 * and a ring of spray running out from its foot. What goes off deep down is heard as a thud, after
 * the time sound takes.
 */
public final class BurstFx {

    private BurstFx() {
    }

    /** ``k``: size (1 = 8 blocks' blast radius); ``surface``: height of the water, for bursts in it. */
    public static void play(int kind, double x, double y, double z, float k, double surface) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null || kind < 0 || kind >= Burst.values().length) return;
        Burst burst = Burst.values()[kind];
        Vec3 p = new Vec3(x, y, z);
        switch (burst) {
            case GROUND -> earth(level, p, k);
            case KINETIC -> earth(level, p, k * 1.5f);
            case HULL, AIR -> sparks(p, k, 10);
            case WATER -> column(p.x, p.y, p.z, k, 34, 0.75);
            case UNDERWATER -> {
                double depth = surface - y;
                for (int i = 0; i < (int) (30 * k); i++) {            // the gas bubble under the surface
                    Fx.puff(Look.BUBBLES, 3f * k, p.x + Fx.gauss(1.2 * k), p.y + Fx.gauss(1.0 * k), p.z + Fx.gauss(1.2 * k),
                            Fx.gauss(0.16), Fx.between(0.02, 0.25), Fx.gauss(0.16));
                }
                double reach = Math.max(0, 1 - depth / 45);            // too deep, nothing breaks the surface
                if (reach > 0) column(x, surface, z, k * (float) (0.7 + 0.5 * reach), (int) (64 * reach), 0.8 + 0.8 * reach);
            }
        }
        if (burst == Burst.UNDERWATER) sound(p, k);
    }

    /** Burning bits off a hull or an airframe. */
    private static void sparks(Vec3 p, float k, int n) {
        for (int i = 0; i < n * k; i++) Smoke.spark(p, Fx.gauss(0.35), Fx.gauss(0.25) + 0.2, Fx.gauss(0.35));
    }

    /** Thrown bits of the block under the burst. */
    private static void earth(ClientLevel level, Vec3 p, float k) {
        BlockPos under = BlockPos.containing(p);
        BlockState state = level.getBlockState(under);
        for (int i = 0; i < 6 && state.getCollisionShape(level, under).isEmpty(); i++) {
            under = under.below();
            state = level.getBlockState(under);
        }
        if (state.isAir()) return;
        BlockParticleOption clod = new BlockParticleOption(ParticleTypes.BLOCK, state);
        for (int i = 0; i < 26 * k; i++) {
            level.addParticle(clod, true, p.x + Fx.gauss(0.5 * k), under.getY() + 1.2, p.z + Fx.gauss(0.5 * k),
                    Fx.gauss(0.25 * k), Fx.between(0.2, 0.9) * k, Fx.gauss(0.25 * k));
        }
    }

    /** A plume of water ``power`` blocks a tick strong, and the base surge running out from its foot. */
    private static void column(double x, double y, double z, float k, int n, double power) {
        for (int i = 0; i < n * k; i++) {
            double a = Fx.RANDOM.nextDouble() * Math.PI * 2, r = Math.sqrt(Fx.RANDOM.nextDouble());
            double out = r * 0.13 * k;
            Fx.puff(i % 3 == 0 ? Look.PLUME_WATER : Look.COLUMN, k, x + Math.cos(a) * r * 1.2 * k, y, z + Math.sin(a) * r * 1.2 * k,
                    Math.cos(a) * out, power * k * Fx.between(0.25, 1) * (1 - 0.45 * r), Math.sin(a) * out);
        }
        int ring = (int) (n * 0.5 * k);
        for (int i = 0; i < ring; i++) {
            double a = Math.PI * 2 * (i + Fx.RANDOM.nextDouble()) / ring, s = Fx.between(0.2, 0.42) * k;
            Fx.puff(Look.SURGE, k * 0.8f, x, y + 0.4, z, Math.cos(a) * s, 0.02, Math.sin(a) * s);
        }
    }

    /** Heard at the speed of sound (1.5 m blocks): the column comes first. */
    private static void sound(Vec3 p, float k) {
        Minecraft mc = Minecraft.getInstance();
        double d = mc.gameRenderer.getMainCamera().getPosition().distanceTo(p);
        SoundEvent event = d < 90 ? ModSounds.EXPLOSION_WATER.get() : ModSounds.EXPLOSION_FAR.get();
        float volume = 8f + 16f * k;                               // carries 16 blocks per unit
        if (d > volume * 16) return;
        SimpleSoundInstance sound = new SimpleSoundInstance(event, SoundSource.BLOCKS, volume, 0.9f + 0.2f * Fx.RANDOM.nextFloat(),
                Fx.RANDOM, p.x, p.y, p.z);
        mc.getSoundManager().playDelayed(sound, (int) (d * 1.5 / 340 * 20));
    }
}
