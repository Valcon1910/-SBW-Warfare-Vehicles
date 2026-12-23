package com.warfarevehicles.entity.projectile;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/**
 * Mk 54 lightweight torpedo, dropped by a VL-ASROC: slower and shorter-legged than the Mk 48 but
 * it turns tighter, and starts its circling search as soon as it is in the water.
 */
public class Mk54TorpedoEntity extends Mk48TorpedoEntity {

    private static final Run MK54 = new Run(0.55, 0.78, 6.0, 48, 700);

    public Mk54TorpedoEntity(EntityType<? extends Mk54TorpedoEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Run run() {
        return MK54;
    }
}
