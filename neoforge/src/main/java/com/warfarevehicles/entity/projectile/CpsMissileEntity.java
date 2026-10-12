package com.warfarevehicles.entity.projectile;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * Conventional Prompt Strike (Dark Eagle): cold-launched from its tube, the booster climbs and
 * pitches over, then the glide body dives on the aim point at hypersonic speed.
 */
public class CpsMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(26, 18, 10.0, 0.2, 4.0, 0.5, 0.0, 0.0, 700, false);

    public CpsMissileEntity(EntityType<? extends CpsMissileEntity> type, Level level) {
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
        return 3;
    }

    @Override
    protected float effectScale() {
        return 1.8f;
    }
}
