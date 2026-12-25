package com.warfarevehicles.entity.projectile;

import com.warfarevehicles.init.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;

/**
 * RUM-139 VL-ASROC: a rocket that carries a Mk 54 lightweight torpedo out to a submarine. The
 * booster tips it over and drops off; the rest arcs on to the aimed point, opens above the water
 * and lets the torpedo down on a parachute, to search for the boat by itself. Over land there is nothing to search: it just hits.
 */
public class VlAsrocMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.GLIDE, 14, 20, 40, 0.11, 3.6, 0, 0.004,
            4.0, 0, 0, 500, false);
    /** The torpedo is released this close to the aimed point (horizontal blocks)... */
    private static final double RELEASE_RANGE = 7.0;
    /** ...and no higher than this over the water. */
    private static final double RELEASE_HEIGHT = 40.0;
    /** Coming down on the target, it lets go by this height at the latest, before it hits the sea. */
    private static final double LOWEST_RELEASE = 14.0;

    public VlAsrocMissileEntity(EntityType<? extends VlAsrocMissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    @Override
    protected float effectScale() {
        return 0.85f;
    }

    /** Over the target and clear of the water: the rocket itself never goes in after a submarine. */
    @Override
    protected Vec3 hitPoint(Entity target) {
        return new Vec3(target.getX(), Math.max(target.getY(), top(target.getX(), target.getZ())) + 8, target.getZ());
    }

    private int top(double x, double z) {
        return this.level().getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z));
    }

    @Override
    protected void fly() {
        Vec3 aim = target() != null ? target().position() : aimedAt();
        if (aim != null && flightTicks > 20) {
            double range = Math.hypot(aim.x - this.getX(), aim.z - this.getZ());
            int top = top(this.getX(), this.getZ());
            double height = this.getY() - top;
            boolean over = range < RELEASE_RANGE && height < RELEASE_HEIGHT;
            boolean falling = range < 2 * RELEASE_HEIGHT && this.getDeltaMovement().y < 0 && height < LOWEST_RELEASE;
            if ((over || falling)
                    && !this.level().getFluidState(BlockPos.containing(this.getX(), top - 1, this.getZ())).isEmpty()) {
                release();
                return;
            }
        }
        super.fly();
    }

    private void release() {
        Mk54TorpedoEntity torpedo = new Mk54TorpedoEntity(ModEntities.MK54_TORPEDO.get(), this.level());
        torpedo.setPos(this.position());
        torpedo.setOwner(this.getOwner());
        torpedo.setTargetUUID(this.getTargetUUID());
        torpedo.setTargetPos(aimedAt());
        torpedo.setDamage(this.getDamage());
        torpedo.setExplosionDamage(this.getExplosionDamage());
        torpedo.setExplosionRadius(this.getExplosionRadius());
        torpedo.setLife(1200);
        torpedo.setDeltaMovement(this.getDeltaMovement().scale(0.2));      // the parachute brakes it
        com.warfarevehicles.entity.KillWeapon.inherit(this, torpedo);
        this.level().addFreshEntity(torpedo);
        this.discard();
    }
}
