package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;

import java.util.UUID;

/**
 * RIM-162 Evolved SeaSparrow Missile (ESSM)
 * Surface-to-air guided missile for short/medium-range air defence.
 *
 * When fired by the Zumwalt's auto-intercept system, TARGET_UUID is set to the
 * incoming threat missile. This class overrides tick() to implement custom
 * proportional-navigation homing and a proximity fuse, because SW's built-in
 * MissileProjectile guidance only steers toward LivingEntity/vehicle targets.
 */
public class Rim162MissileEntity extends MissileProjectile implements BasicGeoProjectileEntity {

    /** Proximity fuse radius (blocks). Detonates when this close to the target. */
    private static final double PROX_FUSE_DIST = 4.0;

    /** How aggressively the ESSM turns toward its target each tick (0–1). */
    private static final double TURN_RATE = 0.35;

    /** Minimum flight speed maintained by the motor (blocks/tick). */
    private static final double MIN_SPEED = 2.5;

    /** Self-destruct after this many ticks if target is never reached (~10 s). */
    private static final int MAX_FLIGHT_TICKS = 200;

    private int flightTicks = 0;

    public Rim162MissileEntity(EntityType<? extends Rim162MissileEntity> type, Level level) {
        super(type, level);
    }

    // ── Hit handlers ────────────────────────────────────────────────────────

    @Override
    public void onHitEntity(EntityHitResult result) {
        super.onHitEntity(result);
    }

    @Override
    public void onHitBlock(BlockHitResult result) {
        super.onHitBlock(result);
    }

    // ── Tick / homing ───────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide() || !this.isAlive()) return;

        flightTicks++;
        if (flightTicks > MAX_FLIGHT_TICKS) {
            this.discard();
            return;
        }

        // ── Smoke trail ────────────────────────────────────────────────────
        if (this.level() instanceof ServerLevel sl) {
            Vec3 v = this.getDeltaMovement();
            double tx = this.getX() - v.x * 0.5;
            double ty = this.getY() - v.y * 0.5;
            double tz = this.getZ() - v.z * 0.5;
            sl.sendParticles(ParticleTypes.SMOKE, tx, ty, tz, 3, 0.05, 0.05, 0.05, 0.0);
            sl.sendParticles(ParticleTypes.FLAME, tx, ty, tz, 1, 0.02, 0.02, 0.02, 0.0);
        }

        Entity target = resolveTarget();
        if (target == null) return; // no target set, or already gone

        double dist = this.distanceTo(target);

        // ── Proximity fuse ──────────────────────────────────────────────────
        if (dist < PROX_FUSE_DIST) {
            // Visual + audio detonation (no block/entity damage from the vanilla blast)
            this.level().explode(this,
                    this.getX(), this.getY(), this.getZ(),
                    getExplosionRadius(),
                    Level.ExplosionInteraction.NONE);

            if (this.level() instanceof ServerLevel sl) {
                sl.sendParticles(ParticleTypes.EXPLOSION_EMITTER,
                        this.getX(), this.getY(), this.getZ(), 1, 0, 0, 0, 0);
                sl.sendParticles(ParticleTypes.LARGE_SMOKE,
                        this.getX(), this.getY(), this.getZ(), 30, 0.6, 0.6, 0.6, 0.05);
                sl.sendParticles(ParticleTypes.FLAME,
                        this.getX(), this.getY(), this.getZ(), 20, 0.4, 0.4, 0.4, 0.1);
            }
            this.level().playSound(null, this.getX(), this.getY(), this.getZ(),
                    SoundEvents.GENERIC_EXPLODE, SoundSource.HOSTILE, 4.0f, 1.0f);

            // Kill the threat cleanly — hurt() first so SW's missile tears down
            // its own state; fall back to discard() if the damage path is ignored.
            try {
                target.hurt(this.damageSources().explosion(this, this.getOwner()), 9999f);
            } catch (Exception ignored) { }
            if (target.isAlive()) target.discard();

            this.discard();
            return;
        }

        // ── Proportional-navigation homing ─────────────────────────────────
        // Lead the target slightly by aiming at where it will be next tick
        Vec3 targetNextPos = target.position().add(target.getDeltaMovement());
        Vec3 toTarget = targetNextPos.subtract(this.position()).normalize();

        Vec3 vel = this.getDeltaMovement();
        double speed = Math.max(vel.length(), MIN_SPEED);

        // Lerp current heading toward the target bearing, then rescale to speed
        Vec3 newVel = vel.normalize()
                .lerp(toTarget, TURN_RATE)
                .normalize()
                .scale(speed);

        this.setDeltaMovement(newVel);
    }

    /**
     * Returns the entity whose UUID is stored in TARGET_UUID, or null if the UUID
     * is empty / the entity no longer exists.
     */
    private Entity resolveTarget() {
        String uuidStr = this.getEntityData().get(TARGET_UUID);
        if (uuidStr == null || uuidStr.isEmpty()) return null;
        if (!(this.level() instanceof ServerLevel sl)) return null;
        try {
            return sl.getEntity(UUID.fromString(uuidStr));
        } catch (IllegalArgumentException ignored) {
            return null;
        }
    }

    // ── Sound ───────────────────────────────────────────────────────────────

    @Override
    public SoundEvent getSound() {
        return SoundEvents.FIREWORK_ROCKET_LAUNCH;
    }

    @Override
    public float getVolume() {
        return 1.5f;
    }

    // ── Misc ────────────────────────────────────────────────────────────────

    @Override
    protected Item getDefaultItem() {
        return Items.IRON_INGOT;
    }

    // ── SBW Bedrock projectile model: SBW's defaults (models/bedrock/projectile/<id>.geo.json) ──

    @Override
    public ResourceLocation getModel() {
        return BasicGeoProjectileEntity.DefaultImpls.getModel(this);
    }

    @Override
    public ResourceLocation getAnimation() {
        return BasicGeoProjectileEntity.DefaultImpls.getAnimation(this);
    }

    @Override
    public BakedModelInstance getModelInstance() {
        return BasicGeoProjectileEntity.DefaultImpls.getModelInstance(this);
    }

    @Override
    public BasicProjectileAnimationInstance<?> getAnimationInstance() {
        return BasicGeoProjectileEntity.DefaultImpls.getAnimationInstance(this);
    }

    @Override
    public ResourceLocation getEmissiveTexture() {
        return BasicGeoProjectileEntity.DefaultImpls.getEmissiveTexture(this);
    }

    @Override
    public int getHiddenTicks() {
        return BasicGeoProjectileEntity.DefaultImpls.getHiddenTicks(this);
    }

    @Override
    public int getFlareHiddenTicks() {
        return BasicGeoProjectileEntity.DefaultImpls.getFlareHiddenTicks(this);
    }
}
