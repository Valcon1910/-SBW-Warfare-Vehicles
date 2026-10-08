package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.vehicle.base.GeoVehicleEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

public class JetskiEntity extends GeoVehicleEntity {

    public JetskiEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public JetskiEntity(Level level, double x, double y, double z) {
        this(ModEntities.JETSKI.get(), level);
        this.setPos(x, y, z);
    }
}
