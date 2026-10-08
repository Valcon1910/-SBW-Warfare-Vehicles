package com.warfarevehicles.entity;

import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.entity.vehicle.base.GeoVehicleEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

public class JetskiEntity extends GeoVehicleEntity {

    /** Badge drawn on this vehicle's container (crate) item. */
    @Override
    public ResourceLocation getVehicleItemIcon() {
        return new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    public JetskiEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public JetskiEntity(Level level, double x, double y, double z) {
        this(ModEntities.JETSKI.get(), level);
        this.setPos(x, y, z);
    }
}
