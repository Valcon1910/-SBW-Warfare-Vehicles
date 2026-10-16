package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Mk 48 ADCAP heavyweight torpedo, fired from the Virginia's bow tubes. It swims out of the tube
 * slowly, runs up to speed and homes on its locked target in gentle turns, keeping below the
 * surface (only ships and boats: other locks are ignored); it goes off on contact or when it passes under or beside the target's hull. Without a
 * lock it runs to the point the helm aimed at, or straight on. Out of the water it has no
 * propulsion and falls back in. Damage, explosion and life come from the vehicle's weapon data.
 */
@SuppressWarnings("deprecation")
public class Mk48TorpedoEntity extends MissileProjectile implements BasicGeoProjectileEntity {

    /** Cruising speed (blocks / tick: 55 knots at 1:1.5) and how fast it gets there. */
    private static final double MAX_SPEED = 0.95, ACCEL = 0.02, LAUNCH_SPEED = 0.3;
    /** Ticks it runs straight out of the tube before it steers. */
    private static final int STRAIGHT_TICKS = 12;
    /** Steering rate (degrees per tick) toward the target, sideways and in depth. */
    private static final double TURN_DEG = 3.5, DIVE_DEG = 2.0;
    /** It keeps at least this far below the surface (blocks), so it never broaches. */
    private static final double MIN_DEPTH = 1.6;
    /** It goes off when it gets this close to the target's hull (blocks). */
    private static final double PROXIMITY = 2.5;

    private int runTicks;
    private double speed;
    /** Height of the water surface over the torpedo, refreshed every few ticks. */
    private double surfaceY = Double.NaN;

    public Mk48TorpedoEntity(EntityType<? extends Mk48TorpedoEntity> type, Level level) {
        super(type, level);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            if (this.isAlive()) wake();
            return;
        }
        if (!this.isAlive()) return;
        runTicks++;
        Vec3 vel = this.getDeltaMovement();
        if (!this.isInWater()) {                                    // out of the water: it just falls
            this.setDeltaMovement(vel.x * 0.98, vel.y - 0.05, vel.z * 0.98);
            return;
        }
        if (runTicks == 1) {
            speed = LAUNCH_SPEED;                                   // swims out of the tube
            String uuid = this.getTargetUUID();
            Entity locked = uuid == null || "none".equals(uuid) ? null : EntityFindUtil.findEntity(this.level(), uuid);
            if (locked != null && !isSeaVehicle(locked)) {          // locked on something not afloat:
                this.setTargetUUID("none");                         // no homing, it runs straight on
                this.setTargetPos(null);
            }
        }
        speed = Math.min(MAX_SPEED, speed + ACCEL);
        Vec3 heading = vel.lengthSqr() < 1e-8 ? Vec3.directionFromRotation(this.getXRot(), this.getYRot()) : vel.normalize();

        if (runTicks % 5 == 1 || Double.isNaN(surfaceY)) surfaceY = surface();
        Entity target = targetEntity();
        if (target != null && closeTo(target)) {                  // under or beside the hull: the
            this.performDamage(target, this.getDamage(), false);  // warhead breaks its back
            this.causeExplode(this.position());
            this.discard();
            return;
        }
        if (runTicks > STRAIGHT_TICKS) {
            Vec3 aim = target != null ? target.position() : this.getTargetPos();
            double flatYaw = Math.atan2(heading.z, heading.x);
            double pitch = Math.asin(Mth.clamp(heading.y, -1, 1));
            if (aim != null) {
                if (target == null && aim.distanceTo(this.position()) < speed + 1.0) {   // aimed point reached
                    this.causeExplode(this.position());
                    this.discard();
                    return;
                }
                double want = Math.atan2(aim.z - this.getZ(), aim.x - this.getX());
                flatYaw += Mth.clamp(Mth.wrapDegrees(Math.toDegrees(want - flatYaw)), -TURN_DEG, TURN_DEG) * Math.PI / 180;
            }
            // depth: down to the target (a ship: just under its keel line), never above MIN_DEPTH
            double wantY = aim != null ? aim.y - (target instanceof WarshipEntity ? 2.0 : 0.0) : this.getY();
            if (!Double.isNaN(surfaceY)) wantY = Math.min(wantY, surfaceY - MIN_DEPTH);
            double flat = aim != null ? Math.max(4.0, Math.hypot(aim.x - this.getX(), aim.z - this.getZ())) : 12.0;
            double wantPitch = Mth.clamp(Math.atan2(wantY - this.getY(), flat), -0.6, 0.6);
            pitch += Mth.clamp(wantPitch - pitch, -Math.toRadians(DIVE_DEG), Math.toRadians(DIVE_DEG));
            heading = new Vec3(Math.cos(flatYaw) * Math.cos(pitch), Math.sin(pitch), Math.sin(flatYaw) * Math.cos(pitch));
        }
        this.setDeltaMovement(heading.scale(speed));
    }

    /** Within proximity of the target: its hull for a warship, else its box. */
    private boolean closeTo(Entity target) {
        if (target instanceof WarshipEntity ship) return ship.distanceToHull(this.position()) < PROXIMITY;
        return target.getBoundingBox().inflate(PROXIMITY).contains(this.position());
    }

    /** Top of the water column the torpedo is in (NaN if it can't be found close above). */
    private double surface() {
        Level level = this.level();
        BlockPos p = this.blockPosition();
        for (int i = 0; i < 96; i++) {
            BlockPos up = p.above();
            if (level.getFluidState(up).isEmpty()) {
                return p.getY() + level.getFluidState(p).getHeight(level, p);
            }
            p = up;
        }
        return Double.NaN;
    }

    @Nullable
    private Entity targetEntity() {
        String uuid = this.getTargetUUID();
        if (uuid == null || uuid.isEmpty() || "none".equals(uuid)) return null;
        Entity e = EntityFindUtil.findEntity(this.level(), uuid);
        return e != null && e.isAlive() && isSeaVehicle(e) ? e : null;
    }

    /** Torpedoes only home on ships and boats: any other lock is ignored (it runs to the aim point). */
    private static boolean isSeaVehicle(Entity e) {
        return e instanceof WarshipEntity
                || e instanceof com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity v
                && v.getVehicleType() == com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType.BOAT;
    }

    /** Torpedoes ignore flares. */
    @Override
    public void distractedByDecoy() {
    }

    /** It swims through water instead of striking the surface, and water drag doesn't apply (tick() sets the speed). */
    @Override
    public boolean canPassThroughFluid() {
        return true;
    }

    @Override
    public void projectileMove(Level level) {
        Vec3 v = this.getDeltaMovement();
        this.setPos(this.getX() + v.x, this.getY() + v.y, this.getZ() + v.z);
    }

    /** The warhead goes off, and under shallow water it throws up a column of spray. */
    @Override
    public void causeExplode(Vec3 pos) {
        super.causeExplode(pos);
        if (!(this.level() instanceof ServerLevel level)) return;
        double top = Double.isNaN(surfaceY) ? surface() : surfaceY;
        if (Double.isNaN(top) || top - pos.y > 14) return;
        for (ServerPlayer player : level.players()) {
            if (player.distanceToSqr(pos) > 300 * 300) continue;
            level.sendParticles(player, ParticleTypes.CLOUD, true, pos.x, top + 2, pos.z, 120, 2.2, 3.5, 2.2, 0.15);
            level.sendParticles(player, ParticleTypes.SPLASH, true, pos.x, top + 0.5, pos.z, 400, 3.0, 2.0, 3.0, 0.6);
            level.sendParticles(player, ParticleTypes.BUBBLE_COLUMN_UP, true, pos.x, pos.y, pos.z, 200, 2.0, 2.0, 2.0, 0.4);
        }
    }

    /** Bubbles streaming from the propulsor while it runs. */
    private void wake() {
        if (!this.isInWater()) return;
        Vec3 now = this.position(), prev = new Vec3(this.xo, this.yo, this.zo);
        for (int i = 0; i < 4; i++) {
            Vec3 p = prev.lerp(now, this.random.nextDouble());
            this.level().addParticle(ParticleTypes.BUBBLE, p.x + this.random.nextGaussian() * 0.1, p.y,
                    p.z + this.random.nextGaussian() * 0.1, 0, 0.05, 0);
        }
    }

    // ── misc ────────────────────────────────────────────────────────────────

    @Override
    protected Item getDefaultItem() {
        return Items.IRON_INGOT;
    }

    @Override
    public SoundEvent getSound() {
        return SoundEvents.BUBBLE_COLUMN_WHIRLPOOL_AMBIENT;
    }

    @Override
    public float getVolume() {
        return 0.8f;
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
