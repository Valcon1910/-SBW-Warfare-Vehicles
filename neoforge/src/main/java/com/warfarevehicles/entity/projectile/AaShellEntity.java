package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.projectile.CannonShellEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Phantom;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * A time-and-proximity fused anti-aircraft shell (the Yamato's 12.7 cm rounds and the 46 cm
 * Type 3 "Sanshiki" shell): an SBW cannon shell that bursts as soon as it passes close to
 * something flying (an aircraft, a missile, a flying mob or player), or at the end of its life.
 */
public class AaShellEntity extends CannonShellEntity {

    /** Ticks after firing before the fuse arms (clear of the ship). */
    private static final int ARMING_TICKS = 6;

    public AaShellEntity(EntityType<? extends AaShellEntity> type, Level level) {
        super(type, level);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide() || this.isRemoved() || this.tickCount < ARMING_TICKS) return;
        double fuse = Math.max(2.0, this.getExplosionRadius() * 0.8);
        Vec3 from = this.position(), step = this.getDeltaMovement();
        // anything within fuse range of the path flown this tick
        AABB swept = new AABB(from, from.subtract(step)).inflate(fuse);
        Entity owner = this.getOwner();
        for (Entity e : this.level().getEntities(this, swept, e -> e.isAlive() && isAirTarget(e, owner))) {
            Vec3 c = e.getBoundingBox().getCenter();
            if (distanceToSegment(c, from.subtract(step), from) <= fuse + e.getBbWidth() / 2) {
                this.causeExplode(closestOnSegment(c, from.subtract(step), from));
                if (!this.isRemoved()) this.discard();
                return;
            }
        }
    }

    private static boolean isAirTarget(Entity e, Entity owner) {
        if (owner != null && (e == owner || e.getRootVehicle() == owner.getRootVehicle())) return false;
        if (e instanceof VehicleEntity v) {
            VehicleType t = v.getVehicleType();
            return (t == VehicleType.HELICOPTER || t == VehicleType.AIRPLANE || t == VehicleType.DRONE
                    || t == VehicleType.AIRSHIP) && !v.onGround();
        }
        if (e instanceof MissileProjectile) return !e.isInWater();       // not a torpedo
        if (e instanceof Phantom) return true;
        if (e instanceof Player p) return p.isFallFlying();
        return e instanceof LivingEntity l && l.isNoGravity() && !l.onGround() && !l.isPassenger();
    }

    private static Vec3 closestOnSegment(Vec3 p, Vec3 a, Vec3 b) {
        Vec3 ab = b.subtract(a);
        double len = ab.lengthSqr();
        double t = len < 1e-9 ? 0 : Math.max(0, Math.min(1, p.subtract(a).dot(ab) / len));
        return a.add(ab.scale(t));
    }

    private static double distanceToSegment(Vec3 p, Vec3 a, Vec3 b) {
        return p.distanceTo(closestOnSegment(p, a, b));
    }
}
