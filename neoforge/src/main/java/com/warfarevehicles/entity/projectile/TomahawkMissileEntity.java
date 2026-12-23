package com.warfarevehicles.entity.projectile;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * BGM-109 Tomahawk: a short booster burn, then the wings and tail unfold, the booster drops off
 * and a small turbofan takes it to the target low over the ground or the sea, all but without a
 * trail. Slow, so it can be shot down, but hard to see coming.
 */
public class TomahawkMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.CRUISE, 16, 25, 42, 0.08, 2.4, 3.2, 0,
            4.0, 0, 0, 1400, false);

    public TomahawkMissileEntity(EntityType<? extends TomahawkMissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    @Override
    protected float effectScale() {
        return 1.15f;
    }
}
