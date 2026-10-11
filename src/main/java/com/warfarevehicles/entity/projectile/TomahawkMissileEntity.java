package com.warfarevehicles.entity.projectile;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * BGM-109 Tomahawk: big and slow off the rail, it keeps accelerating; strong homing with lead
 * on a locked air target, otherwise it flies to the point the driver aimed at.
 */
public class TomahawkMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(18, 20, 4.5, 0.03, 7.0, 0.8, 0.0, 4.0, 1400, false);

    public TomahawkMissileEntity(EntityType<? extends TomahawkMissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    @Override
    protected ParticleOptions trail() {
        return ParticleTypes.SMOKE;
    }

    @Override
    protected int trailCount() {
        return 1;
    }

    @Override
    protected float effectScale() {
        return 1.3f;
    }
}
