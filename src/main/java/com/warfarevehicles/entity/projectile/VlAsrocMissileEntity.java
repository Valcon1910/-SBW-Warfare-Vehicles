package com.warfarevehicles.entity.projectile;

import com.warfarevehicles.init.ModEntities;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;

/**
 * RUM-139 VL-ASROC: a rocket that carries a Mk 54 lightweight torpedo out to where a submarine was
 * seen. It isn't guided: it arcs over to the aimed point and lets go of the torpedo above the
 * water, which searches for the boat by itself. Over land there is nothing to search: it just hits.
 */
public class VlAsrocMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.GLIDE, 14, 20, 40, 0.11, 3.6, 0, 0.004,
            4.0, 0, 0, 500, false);
    /** The torpedo is released this close to the aimed point (horizontal blocks)... */
    private static final double RELEASE_RANGE = 7.0;
    /** ...and no higher than this over the water. */
    private static final double RELEASE_HEIGHT = 40.0;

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

    @Override
    protected void fly() {
        Vec3 aim = target() != null ? target().position() : aimedAt();
        if (aim != null && flightTicks > 20 && Math.hypot(aim.x - this.getX(), aim.z - this.getZ()) < RELEASE_RANGE) {
            int x = Mth.floor(this.getX()), z = Mth.floor(this.getZ());
            int top = this.level().getHeight(Heightmap.Types.MOTION_BLOCKING, x, z);
            boolean sea = !this.level().getFluidState(new net.minecraft.core.BlockPos(x, top - 1, z)).isEmpty();
            if (sea && this.getY() - top < RELEASE_HEIGHT) {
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
        torpedo.setDeltaMovement(this.getDeltaMovement().scale(0.25));     // the parachute brakes it
        this.level().addFreshEntity(torpedo);
        this.discard();
    }
}
