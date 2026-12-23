package com.warfarevehicles.entity.projectile;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * Conventional Prompt Strike: the two-stage booster throws the glide body up on a high arc and it
 * comes down on the target faster than anything else here. It has no explosive worth the name: it
 * hits with its speed.
 */
public class CpsMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.GLIDE, 26, 12, 62, 0.20, 10.0, 0, 0.0015,
            3.5, 0, 0, 700, false);

    public CpsMissileEntity(EntityType<? extends CpsMissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    @Override
    protected float effectScale() {
        return 1.9f;
    }

    @Override
    protected Burst burstAt(net.minecraft.world.phys.Vec3 pos, double surface) {
        Burst b = super.burstAt(pos, surface);
        return b == Burst.GROUND || b == Burst.HULL ? Burst.KINETIC : b;
    }
}
