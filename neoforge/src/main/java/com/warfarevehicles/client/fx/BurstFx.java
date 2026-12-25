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
 * What a warhead adds to SBW's explosion where it goes off (that one brings the flash, the fireball,
 * the sound and the shake). On land: burning fragments that draw arcs of smoke, thrown earth, dust in
 * the colour of the ground and a tall column of dark smoke that hangs and drifts. On a hull: more
 * fragments and sparks, no earth. In the air: white streamers out of a small dark cloud. On and
 * under the water: a white column and a ring of spray running out from its foot; what goes off deep
 * down is heard as a thud, after the time sound takes.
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
            case GROUND -> {
                fire(p, k, 7, 0.16);
                streamers(p, k, 9, 0.62, Look.STREAMER, true);
                earth(level, p, k);
                smoke(p, k, 20);
                sparks(p, k, 18, 0.34);
            }
            case HULL -> {
                fire(p, k, 11, 0.18);
                streamers(p, k, 12, 0.6, Look.STREAMER, false);
                sparks(p, k, 40, 0.42);
                smoke(p, k, 22);
            }
            case KINETIC -> {
                fire(p, k * 1.15f, 12, 0.26);
                streamers(p, k * 1.2f, 18, 0.95, Look.STREAMER, true);
                earth(level, p, k * 1.3f);
                smoke(p, k * 1.3f, 26);
                sparks(p, k, 60, 0.7);
            }
            case AIR -> {
                fire(p, k * 0.8f, 5, 0.12);
                streamers(p, k, 13, 0.6, Look.WHITE_STREAMER, false);
                sparks(p, k, 36, 0.45);
                for (int i = 0; i < (int) (14 * k); i++) {
                    Fx.puff(Look.FLAK, k, p, Fx.gauss(0.15 * k), Fx.gauss(0.13 * k), Fx.gauss(0.15 * k));
                }
            }
            case WATER -> {
                fire(p, k * 0.8f, 5, 0.12);
                streamers(p, k, 6, 0.55, Look.WHITE_STREAMER, true);
                sparks(p, k, 12, 0.28);
                column(p.x, p.y, p.z, k, 34, 0.75);
                smoke(p, k * 0.8f, 10);
            }
            case UNDERWATER -> {
                double depth = surface - y;
                for (int i = 0; i < (int) (30 * k); i++) {            // the gas bubble under the surface
                    Fx.puff(Look.BUBBLES, 3f * k, p.x + Fx.gauss(1.2 * k), p.y + Fx.gauss(1.0 * k), p.z + Fx.gauss(1.2 * k),
                            Fx.gauss(0.16), Fx.between(0.02, 0.25), Fx.gauss(0.16));
                }
                Fx.puff(Look.FLASH, k * 0.8f, p, 0, 0, 0);
                double reach = Math.max(0, 1 - depth / 45);            // too deep, nothing breaks the surface
                if (reach > 0) column(x, surface, z, k * (float) (0.7 + 0.5 * reach), (int) (64 * reach), 0.8 + 0.8 * reach);
            }
        }
        if (burst == Burst.UNDERWATER) sound(p, k);
    }

    /** Flames rolling out of SBW's flash, and the light on the smoke round them. */
    private static void fire(Vec3 p, float k, int n, double speed) {
        Fx.puff(Look.BLASTGLOW, k, p.x, p.y + 0.8 * k, p.z, 0, 0.02, 0);
        for (int i = 0; i < Math.ceil(n * k); i++) {
            Fx.puff(Look.FIREBALL, k, p.x + Fx.gauss(0.6 * k), p.y + 0.4 + Fx.gauss(0.4 * k), p.z + Fx.gauss(0.6 * k),
                    Fx.gauss(speed * k), Math.abs(Fx.gauss(speed * k)) + 0.03, Fx.gauss(speed * k));
        }
    }

    /** Burning fragments, evenly round the burst; ``up``: only into the upper half, off the ground. */
    private static void streamers(Vec3 p, float k, int n, double speed, Look smoke, boolean up) {
        int count = Math.max(4, Math.min(22, Math.round(n * k)));
        double turn = Fx.RANDOM.nextDouble() * Math.PI * 2;
        for (int i = 0; i < count; i++) {
            double a = turn + i * 2.39996, h = up ? Fx.between(0.25, 0.95) : 1 - 2 * (i + 0.5) / count;
            double r = Math.sqrt(1 - h * h), s = speed * Fx.between(0.6, 1.15) * (0.6 + 0.4 * k);
            Fx.streamer(smoke, 0.65f + 0.35f * k, p.add(0, 0.3, 0), Math.cos(a) * r * s, h * s, Math.sin(a) * r * s);
        }
    }

    private static void sparks(Vec3 p, float k, int n, double speed) {
        for (int i = 0; i < n * k; i++) {
            Fx.puff(Look.SPARK, 0.8f + 0.5f * k, p, Fx.gauss(speed), Fx.gauss(speed * 0.7) + speed * 0.5, Fx.gauss(speed));
        }
    }

    /** A column that rises fast in the middle and slower at its edge, so it rolls over at the top. */
    private static void smoke(Vec3 p, float k, int n) {
        for (int i = 0; i < Math.ceil(n * k); i++) {
            double a = Fx.RANDOM.nextDouble() * Math.PI * 2, r = Math.sqrt(Fx.RANDOM.nextDouble()) * 1.3 * k;
            double up = Fx.between(0.05, 0.62) * k * (1 - 0.45 * r / (1.3 * k));
            Fx.puff(Look.SMOKE, k, p.x + Math.cos(a) * r, p.y + 0.5, p.z + Math.sin(a) * r,
                    Math.cos(a) * 0.05 * k, up, Math.sin(a) * 0.05 * k);
        }
    }

    /** Dust ring along the ground and thrown blocks, taken from what is under the burst. */
    private static void earth(ClientLevel level, Vec3 p, float k) {
        BlockPos under = BlockPos.containing(p);
        BlockState state = level.getBlockState(under);
        for (int i = 0; i < 6 && state.getCollisionShape(level, under).isEmpty(); i++) {
            under = under.below();
            state = level.getBlockState(under);
        }
        if (state.isAir()) return;
        // under turf there is soil; and dust is paler than its block
        boolean turf = state.is(net.minecraft.tags.BlockTags.DIRT) || state.is(net.minecraft.tags.BlockTags.LEAVES);
        int c = turf ? 0x7A5638 : state.getMapColor(level, under).col;
        int r = ((c >> 16 & 255) + 170) / 2, g = ((c >> 8 & 255) + 160) / 2, b = ((c & 255) + 150) / 2;
        Look dust = Look.DUST.tinted(r << 16 | g << 8 | b);
        int n = (int) (22 * k);
        for (int i = 0; i < n; i++) {
            double a = Math.PI * 2 * (i + Fx.RANDOM.nextDouble()) / n, s = Fx.between(0.28, 0.5) * k;
            Fx.puff(dust, k * 0.8f, p.x + Math.cos(a) * k, under.getY() + 1.5, p.z + Math.sin(a) * k,
                    Math.cos(a) * s, Fx.between(0.005, 0.06), Math.sin(a) * s);
        }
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
