package com.warfarevehicles.entity.projectile;

import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * AGM-86B air-launched cruise missile: falls clear of the bomber's pylon, unfolds its wings, then
 * its little turbofan carries it down to the ground or the waves and low along them to the target.
 */
public class AlcmMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.CRUISE, 0, 0, 0, 0.1, 3.2, 3.2, 0,
            4.5, 0, 0, 1400, false);
    /** Ticks it falls free before the engine lights, and how fast it is pulled down meanwhile. */
    private static final int DROP_TICKS = 14;
    private static final double DROP = 0.035;

    private int dropped;

    public AlcmMissileEntity(EntityType<? extends AlcmMissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    @Override
    protected void fly() {
        if (dropped < DROP_TICKS) {
            dropped++;
            flightTicks = 0;
            this.setDeltaMovement(this.getDeltaMovement().add(0, -DROP, 0));
            return;
        }
        super.fly();
    }

    /** The bomber's guns fire at the same marks: their shells don't set it off on the way. */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        Entity by = source.getEntity(), owner = this.getOwner();
        if (by != null && owner != null && by.getRootVehicle() == owner.getRootVehicle()) return false;
        return super.hurt(source, amount);
    }

    /** Along the way it was already going when the engine lit. */
    @Override
    protected Vec3 launchHeading() {
        return Steering.dir(this.getDeltaMovement());
    }

    @Override
    protected boolean motorLit() {
        return false;
    }

    @Override
    protected void flightEffects() {
        if (this.tickCount > DROP_TICKS) com.warfarevehicles.client.fx.WeaponFx.turbofan(this);
    }

    /** The wings swing out once it is clear of the pylon. */
    @Override
    public BakedModelInstance getModelInstance() {
        BakedModelInstance model = super.getModelInstance();
        if (model != null) show("wings", this.tickCount > DROP_TICKS / 2);
        return model;
    }

    @Override
    protected float effectScale() {
        return 1f;
    }
}
