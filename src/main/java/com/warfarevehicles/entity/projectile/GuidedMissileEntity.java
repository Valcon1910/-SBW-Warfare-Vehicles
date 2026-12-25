package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.config.server.ExplosionConfig;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.init.ModDamageTypes;
import com.atsuishio.superbwarfare.init.ModSounds;
import com.atsuishio.superbwarfare.tools.CustomExplosion;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.atsuishio.superbwarfare.tools.ParticleTool;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.warfarevehicles.entity.WarshipCollision;
import com.warfarevehicles.entity.WarshipEntity;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Explosion;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * What every guided weapon of the mod shares:
 * <ul>
 *   <li>its target (SBW's lock, or the point it was aimed at) and the target's measured velocity:
 *       a vehicle driven by a player has no useful velocity of its own on the server;</li>
 *   <li>a proximity fuze that checks the whole path flown in a tick, so a fast missile can't
 *       step over its target between two ticks;</li>
 *   <li>the warhead: SBW's blast, the same blast applied to big ships by distance to their hull
 *       (SBW measures it to the middle of the ship, 80 blocks from the bow), and the visual
 *       effect for where it went off: ground, hull, air, water surface or under water;</li>
 *   <li>which model parts show (booster until burn-out, wings after it) and the motor flame.</li>
 * </ul>
 * Damage, explosion and life come from the vehicle's weapon data, as for any SBW missile.
 */
@SuppressWarnings("deprecation")
public abstract class GuidedMissileEntity extends MissileProjectile implements BasicGeoProjectileEntity {

    /** Where a warhead went off; picks the effect on the clients. */
    public enum Burst { GROUND, HULL, AIR, WATER, UNDERWATER, KINETIC }

    /** Ticks since launch (server), counted from when it starts to fly. */
    protected int flightTicks;
    /** Speed (blocks / tick); negative until the first tick. */
    protected double speed = -1;

    @Nullable
    private Vec3 targetLast;
    private Vec3 targetVelocity = Vec3.ZERO;

    protected GuidedMissileEntity(EntityType<? extends GuidedMissileEntity> type, Level level) {
        super(type, level);
    }

    /** One tick of guided flight (server): sets the movement for the next tick. */
    protected abstract void fly();

    /** Trail and motor effects (client), once per tick. */
    protected abstract void flightEffects();

    /** The motor is burning (client): shows the flame and the booster. */
    protected abstract boolean motorLit();

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            if (this.isAlive()) flightEffects();
            return;
        }
        if (!this.isAlive()) return;
        flightTicks++;
        trackTarget();
        fly();
    }

    /** The speed is set every tick in fly(), so SBW's water drag on projectiles doesn't apply. */
    @Override
    public void projectileMove(Level level) {
        Vec3 v = this.getDeltaMovement();
        this.setPos(this.getX() + v.x, this.getY() + v.y, this.getZ() + v.z);
    }

    // ── Target ──────────────────────────────────────────────────────────────

    @Nullable
    protected Entity target() {
        String uuid = this.getTargetUUID();
        if (uuid == null || uuid.isEmpty() || "none".equals(uuid)) return null;
        Entity e = EntityFindUtil.findEntity(this.level(), uuid);
        return e != null && e.isAlive() ? e : null;
    }

    /** The locked target's velocity as seen from its positions (blocks / tick). */
    protected Vec3 targetVelocity() {
        return targetVelocity;
    }

    private void trackTarget() {
        Entity t = target();
        if (t == null) {
            targetLast = null;
            targetVelocity = Vec3.ZERO;
            return;
        }
        Vec3 now = t.position();
        if (targetLast != null) {
            Vec3 step = now.subtract(targetLast);
            if (step.lengthSqr() < 400) targetVelocity = targetVelocity.scale(0.6).add(step.scale(0.4));   // else it teleported
        }
        targetLast = now;
        // the crew hear a homing weapon coming, faster as it closes (SBW's missile warning)
        int period = (int) Math.max(0.04 * this.distanceTo(t), 2);
        if ((t instanceof VehicleEntity || t.isVehicle()) && this.tickCount % period == 0) {
            this.level().playSound(null, t.blockPosition(), ModSounds.MISSILE_WARNING.get(), SoundSource.PLAYERS, 2f, 1f);
        }
    }

    /** What to hit on ``target``: its middle, or for a warship its side just above the waterline. */
    protected Vec3 hitPoint(Entity target) {
        if (target instanceof WarshipEntity) return target.position().add(0, 1.5, 0);
        return target.getBoundingBox().getCenter();
    }

    /** The point it was aimed at, if any. */
    @Nullable
    protected Vec3 aimedAt() {
        Vec3 p = this.getTargetPos();
        return p != null && p.lengthSqr() > 1e-6 ? p : null;
    }

    // ── Fuze and warhead ────────────────────────────────────────────────────

    /**
     * Proximity fuze: goes off if the missile came within ``range`` of ``target`` anywhere along
     * the last tick's path, at the closest point. True when it did.
     */
    protected boolean proximityFuze(Entity target, double range) {
        Vec3 to = this.position(), from = new Vec3(this.xo, this.yo, this.zo);
        double size = Math.min(target.getBbWidth(), 6) / 2;
        Vec3 centre = target instanceof WarshipEntity ? null : target.getBoundingBox().getCenter();
        Vec3 best = null;
        double least = range;
        int steps = Math.max(1, (int) Math.ceil(to.distanceTo(from) / 0.75));
        for (int i = 0; i <= steps; i++) {
            Vec3 p = from.lerp(to, (double) i / steps);
            // the target moved too: meet it where it was at that moment
            double d = centre == null ? ((WarshipEntity) target).distanceToHull(p)
                    : p.distanceTo(centre.subtract(targetVelocity.scale(1 - (double) i / steps))) - size;
            if (d < least) {
                least = d;
                best = p;
            }
        }
        if (best == null) return false;
        this.setPos(best);
        if (target instanceof Projectile) {                    // a missile is torn apart
            target.hurt(this.damageSources().explosion(this, this.getOwner()), 9999f);
            if (target.isAlive()) target.discard();
        } else {                                               // fragments: the closer the worse
            this.performDamage(target, this.getDamage() * (float) (1 - 0.6 * Math.max(0, least) / range), false);
        }
        detonate();
        return true;
    }

    protected void detonate() {
        this.causeExplode(this.position());
        this.discard();
    }

    /** Which effect a burst at ``pos`` shows. */
    protected Burst burstAt(Vec3 pos, double surface) {
        if (!Double.isNaN(surface) && surface - pos.y > 1.5) return Burst.UNDERWATER;
        for (WarshipEntity ship : WarshipCollision.ships(this.level())) {
            if (ship.getBoundingBox().inflate(3).contains(pos) && ship.distanceToHull(pos) < 2.5) return Burst.HULL;
        }
        if (!Double.isNaN(surface)) return Burst.WATER;
        BlockPos p = BlockPos.containing(pos);
        for (int i = 0; i < 5; i++, p = p.below()) {
            if (this.level().getFluidState(p).is(FluidTags.WATER)) return Burst.WATER;
            if (!this.level().getBlockState(p).getCollisionShape(this.level(), p).isEmpty()) return Burst.GROUND;
        }
        return Burst.AIR;
    }

    /** Size of the burst's effect: 1 for a warhead of 8 blocks' radius. */
    protected float burstScale() {
        return (float) Math.sqrt(Math.max(1f, this.getExplosionRadius()) / 8f);
    }

    /** Top of the water over ``pos`` (NaN if it isn't in water or the surface is out of reach). */
    protected double waterSurface(Vec3 pos) {
        Level level = this.level();
        BlockPos p = BlockPos.containing(pos);
        if (!level.getFluidState(p).is(FluidTags.WATER)) return Double.NaN;
        for (int i = 0; i < 160; i++) {
            BlockPos up = p.above();
            if (!level.getFluidState(up).is(FluidTags.WATER)) return p.getY() + level.getFluidState(p).getHeight(level, p);
            p = up;
        }
        return Double.NaN;
    }

    /** Under this much water (blocks) a warhead still throws its fire out of it. */
    private static final double SHALLOW = 6;

    /** SBW's blast and explosion, the blast on big ships' hulls, and what the burst leaves behind (BurstFx). */
    @Override
    public void causeExplode(Vec3 pos) {
        if (this.getExploded()) return;
        this.setExploded(true);
        if (!(this.level() instanceof ServerLevel level)) return;
        float damage = this.getExplosionDamage(), radius = this.getExplosionRadius();
        double surface = waterSurface(pos);
        Burst burst = burstAt(pos, surface);
        DamageSource source = ModDamageTypes.causeCustomExplosionDamage(level.registryAccess(), this, this.getOwner());
        boolean breaks = ExplosionConfig.EXPLOSION_DESTROY.get() && this.hasExplosionDestroy();
        new CustomExplosion(level, this, source, damage, pos.x, pos.y, pos.z, radius,
                breaks ? Explosion.BlockInteraction.DESTROY : Explosion.BlockInteraction.KEEP).explode();
        // SBW's blast fades with the distance to a vehicle's origin over twice the radius: what a
        // ship hit far from amidships missed out on is made up here, by the distance to its hull
        for (WarshipEntity ship : WarshipCollision.ships(level)) {
            if (!ship.isAlive() || !ship.getBoundingBox().inflate(radius).contains(pos)) continue;
            double byHull = 1 - ship.distanceToHull(pos) / radius;
            double byOrigin = Math.max(0, 1 - ship.position().distanceTo(pos) / (2 * radius));
            if (byHull > byOrigin) {
                ship.invulnerableTime = 0;
                ship.hurt(source, (float) (damage * (byHull - byOrigin)));
            }
        }
        // SBW's own explosion for a blast of this size (sound, shake, fireball); from deep water only the column breaks out
        if (burst != Burst.UNDERWATER) {
            ParticleTool.spawnExplosionParticles(ParticleTool.particleTypeForRadius(burst == Burst.KINETIC ? radius * 1.5f : radius), level, pos);
        } else if (surface - pos.y < SHALLOW) {
            ParticleTool.spawnExplosionParticles(ParticleTool.particleTypeForRadius(radius), level, new Vec3(pos.x, surface, pos.z));
        }
        ModNetwork.sendBurst(level, burst.ordinal(), pos, burstScale(), Double.isNaN(surface) ? pos.y : surface);
        if (this.discardAfterExplode()) this.discard();
    }

    // ── Launch ──────────────────────────────────────────────────────────────

    /** The ship or boat this was fired from (its owner, or what its owner rides). */
    @Nullable
    protected WarshipEntity parentShip() {
        Entity owner = this.getOwner();
        if (owner instanceof WarshipEntity ship) return ship;
        return owner != null && owner.getRootVehicle() instanceof WarshipEntity ship ? ship : null;
    }

    protected void ignitionSound(float volume, float pitch) {
        this.level().playSound(null, this.blockPosition(), ModSounds.MISSILE_START.get(), SoundSource.PLAYERS, volume, pitch);
    }

    // ── misc ────────────────────────────────────────────────────────────────

    @Override
    protected Item getDefaultItem() {
        return Items.IRON_INGOT;
    }

    @Override
    public SoundEvent getSound() {
        return ModSounds.ROCKET_FLY.get();
    }

    @Override
    public float getVolume() {
        return 0.8f;
    }

    // ── SBW Bedrock projectile model (models/bedrock/projectile/<id>.geo.json) ──

    /** Kept for the missile's life: SBW asks for the model every frame and would build a new one each time. */
    @Nullable
    private BakedModelInstance model;

    @Override
    public BakedModelInstance getModelInstance() {
        if (model == null) model = BasicGeoProjectileEntity.DefaultImpls.getModelInstance(this);
        if (model != null) {
            boolean lit = motorLit();
            show("booster", lit);
            show("wings", !lit);
        }
        return model;
    }

    protected void show(String name, boolean visible) {
        BoneState bone = model.getBone(name);
        if (bone != null) bone.visible = visible;
    }

    @Override
    public int getFlareHiddenTicks() {
        return motorLit() ? 1 : Integer.MAX_VALUE;
    }

    @Override
    public ResourceLocation getModel() {
        return BasicGeoProjectileEntity.DefaultImpls.getModel(this);
    }

    @Override
    public ResourceLocation getAnimation() {
        return BasicGeoProjectileEntity.DefaultImpls.getAnimation(this);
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
}
