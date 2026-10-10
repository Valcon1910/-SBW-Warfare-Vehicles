package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A missile launched from a vertical launch cell. It leaves the cell straight up (the vehicle
 * fires it along the cell's axis), climbs for a moment, then pitches over and steers at its
 * target in smooth turns limited by {@link Flight#turnDeg}: a locked entity (with optional
 * lead), or else the position the shooter aimed at. Speed builds from the launch speed to
 * {@link Flight#maxSpeed}. Missiles with a proximity fuse burst next to an entity target, which
 * lets them kill missiles and fast aircraft that a direct hit would miss.
 *
 * Damage, explosion and life come from the vehicle's weapon data, as for any SBW missile.
 */
public abstract class VlsMissileEntity extends MissileProjectile implements BasicGeoProjectileEntity {

    /** Flight tuning of one missile type. */
    public record Flight(
            int climbTicks,        // ticks of straight vertical climb after leaving the cell
            double maxSpeed,       // blocks / tick
            double accel,          // blocks / tick added each tick until maxSpeed
            double turnDeg,        // max heading change per tick (degrees): higher = harder homing
            double lead,           // fraction of the target's velocity x time-to-go aimed ahead
            double wander,         // random heading jitter per tick (degrees): sloppier guidance
            double proxFuse,       // burst distance from an entity target (0 = contact only)
            int maxTicks,          // self-destruct after this long
            boolean airOnly) {     // drops an entity lock on anything standing on the ground
    }

    private int flightTicks;

    protected VlsMissileEntity(EntityType<? extends VlsMissileEntity> type, Level level) {
        super(type, level);
    }

    protected abstract Flight flight();

    /** Exhaust trail particle and count per tick. */
    protected ParticleOptions trail() {
        return ParticleTypes.SMOKE;
    }

    protected int trailCount() {
        return 2;
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide() || !this.isAlive()) return;
        Flight f = flight();
        flightTicks++;
        if (flightTicks > f.maxTicks()) {
            this.causeExplode(this.position());
            this.discard();
            return;
        }
        Vec3 vel = this.getDeltaMovement();
        if (this.level() instanceof ServerLevel sl) {
            Vec3 back = this.position().subtract(vel.scale(0.6));
            sl.sendParticles(trail(), back.x, back.y, back.z, trailCount(), 0.08, 0.08, 0.08, 0.0);
        }
        double speed = Math.min(f.maxSpeed(), Math.max(vel.length(), 0.3) + f.accel());
        if (flightTicks <= f.climbTicks()) {                        // straight out of the cell
            this.setDeltaMovement(dir(vel).scale(speed));
            return;
        }

        Entity target = targetEntity();
        if (target != null && f.airOnly() && target.onGround()) target = null;
        if (target != null && f.proxFuse() > 0 && this.distanceTo(target) < f.proxFuse()) {
            detonateAt(target);
            return;
        }
        Vec3 aim = null;
        if (target != null) {
            Vec3 tp = target.getBoundingBox().getCenter();
            double tGo = tp.distanceTo(this.position()) / Math.max(speed, 0.1);
            aim = tp.add(target.getDeltaMovement().scale(tGo * f.lead()));
        } else {
            Vec3 pos = this.getTargetPos();
            if (pos != null && pos.lengthSqr() > 1e-6) aim = pos;
        }
        Vec3 heading = dir(vel);
        if (aim != null) heading = turnToward(heading, dir(aim.subtract(this.position())), f.turnDeg());
        if (f.wander() > 0) heading = jitter(heading, f.wander());
        this.setDeltaMovement(heading.scale(speed));
    }

    @Nullable
    private Entity targetEntity() {
        String uuid = this.getTargetUUID();
        if (uuid == null || uuid.isEmpty() || "none".equals(uuid)) return null;
        Entity e = EntityFindUtil.findEntity(this.level(), uuid);
        return e != null && e.isAlive() ? e : null;
    }

    /** Proximity burst: the warhead goes off here, and a missile target is destroyed outright. */
    private void detonateAt(Entity target) {
        if (target instanceof Projectile) {
            try {
                target.hurt(this.damageSources().explosion(this, this.getOwner()), 9999f);
            } catch (Exception ignored) {
            }
            if (target.isAlive()) target.discard();
        }
        this.causeExplode(this.position());
        this.discard();
    }

    private static Vec3 dir(Vec3 v) {
        return v.lengthSqr() < 1e-8 ? new Vec3(0, 1, 0) : v.normalize();
    }

    /** Rotates unit vector ``from`` toward ``to`` by at most ``maxDeg`` degrees. */
    private static Vec3 turnToward(Vec3 from, Vec3 to, double maxDeg) {
        double cos = Math.max(-1, Math.min(1, from.dot(to)));
        double angle = Math.acos(cos);
        double max = Math.toRadians(maxDeg);
        if (angle <= max) return to;
        Vec3 axis = from.cross(to);
        if (axis.lengthSqr() < 1e-10) {                 // opposite: pick any perpendicular
            axis = Math.abs(from.y) < 0.9 ? from.cross(new Vec3(0, 1, 0)) : from.cross(new Vec3(1, 0, 0));
        }
        return rotate(from, axis.normalize(), max);
    }

    private Vec3 jitter(Vec3 v, double deg) {
        Vec3 axis = new Vec3(this.random.nextGaussian(), this.random.nextGaussian(), this.random.nextGaussian());
        axis = axis.subtract(v.scale(axis.dot(v)));
        if (axis.lengthSqr() < 1e-8) return v;
        return rotate(v, axis.normalize(), Math.toRadians(deg) * this.random.nextDouble());
    }

    /** Rodrigues rotation of v about unit axis k. */
    private static Vec3 rotate(Vec3 v, Vec3 k, double a) {
        double c = Math.cos(a), s = Math.sin(a);
        return v.scale(c).add(k.cross(v).scale(s)).add(k.scale(k.dot(v) * (1 - c))).normalize();
    }

    // ── misc ────────────────────────────────────────────────────────────────

    @Override
    protected Item getDefaultItem() {
        return Items.IRON_INGOT;
    }

    @Override
    public SoundEvent getSound() {
        return SoundEvents.FIREWORK_ROCKET_LAUNCH;
    }

    @Override
    public float getVolume() {
        return 1.5f;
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
