package com.warfarevehicles.entity.projectile;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * RIM-174 SM-6: fast, hard-turning air-defence missile with lead pursuit; it only takes air
 * targets (the ship refuses to fire it without an air lock).
 */
public class Rim174MissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(14, 15, 7.0, 0.25, 10.0, 1.0, 0.0, 4.0, 500, true);

    public Rim174MissileEntity(EntityType<? extends Rim174MissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    @Override
    protected ParticleOptions trail() {
        return ParticleTypes.LARGE_SMOKE;
    }

    @Override
    protected int trailCount() {
        return 2;
    }

    @Override
    protected float effectScale() {
        return 0.9f;
    }
}
