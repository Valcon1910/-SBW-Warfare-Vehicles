package com.warfarevehicles.entity.projectile;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * RIM-162 Evolved SeaSparrow (ESSM): small and quick to launch, a little weaker than a Hydra
 * rocket. Pure pursuit with a low turn rate and some wander, so a manoeuvring target can dodge
 * it; the proximity fuse lets the ship's automatic defence kill incoming missiles with it.
 */
public class Rim162MissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(10, 12, 5.5, 0.25, 4.5, 0.0, 1.5, 3.0, 200, true);   // air targets only
    /** Point-defence shot: barely climbs, burns hard to a higher top speed and leads its target. */
    public static final Flight INTERCEPT = new Flight(3, 35, 7.5, 0.6, 12.0, 1.0, 0.0, 4.0, 140, true);

    private boolean interceptor;

    public Rim162MissileEntity(EntityType<? extends Rim162MissileEntity> type, Level level) {
        super(type, level);
    }

    /** Launched by the automatic defence at an incoming missile. */
    public void setInterceptor(boolean interceptor) {
        this.interceptor = interceptor;
    }

    @Override
    protected Flight flight() {
        return interceptor ? INTERCEPT : FLIGHT;
    }

    @Override
    protected ParticleOptions trail() {
        return ParticleTypes.SMOKE;
    }

    @Override
    protected int trailCount() {
        return 2;
    }

    @Override
    protected float effectScale() {
        return 0.55f;
    }
}
