package com.warfarevehicles.entity.projectile;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * RIM-174 SM-6: a big Mk 72 booster, then a dual-thrust motor. The longest-reaching air-defence
 * missile here: high burn-out speed, hard turns, and its own radar, so it corrects early (high
 * navigation constant). Air targets only (the ship refuses to fire it without an air lock).
 */
public class Rim174MissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.INTERCEPT, 16, 15, 34, 0.30, 7.5, 0, 0.004,
            9.0, 4.5, 4.0, 500, true);

    public Rim174MissileEntity(EntityType<? extends Rim174MissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    @Override
    protected float effectScale() {
        return 0.95f;
    }
}
