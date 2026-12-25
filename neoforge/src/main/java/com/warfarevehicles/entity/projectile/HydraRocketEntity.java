package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.entity.projectile.SmallRocketEntity;
import com.warfarevehicles.client.fx.WeaponFx;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * The RAH-66's 70 mm Hydra: SBW's small rocket, but it leaves the pod slowly and its motor
 * brings it up to the fired speed within a few ticks, so it is seen coming out of the pod
 * instead of first appearing many blocks ahead of it.
 */
public class HydraRocketEntity extends SmallRocketEntity {

    /** Speed (blocks/tick) the rocket leaves the tube at. */
    private static final double LAUNCH_SPEED = 1.2;
    /** Speed gained each tick under thrust (factor), until it reaches the fired speed. */
    private static final double BOOST = 1.7;

    /** How long the motor burns (ticks). */
    private static final int BURN_TICKS = 22;

    /** The speed it was fired at (its full speed); -1 until its first tick. */
    private double fullSpeed = -1;

    public HydraRocketEntity(EntityType<? extends HydraRocketEntity> type, Level level) {
        super(type, level);
    }

    @Override
    public void tick() {
        if (!this.level().isClientSide()) {
            Vec3 v = this.getDeltaMovement();
            double speed = v.length();
            if (fullSpeed < 0) {
                fullSpeed = speed;
                if (speed > LAUNCH_SPEED) this.setDeltaMovement(v.scale(LAUNCH_SPEED / speed));
            } else if (speed > 1e-6 && speed < fullSpeed) {
                this.setDeltaMovement(v.scale(Math.min(BOOST, fullSpeed / speed)));
            }
            this.hasImpulse = true;
        }
        super.tick();
        if (this.level().isClientSide() && this.isAlive()) {
            if (this.tickCount <= BURN_TICKS) WeaponFx.motorTrail(this, 0.3f, Math.min(1f, this.tickCount / 2f));
            else WeaponFx.coast(this, 0.3f, false);
        }
    }

    /** The motor's own trail (above) replaces SBW's row of puffs. */
    @Override
    public void smallTrail() {
    }
}
