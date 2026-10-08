package com.warfarevehicles.client.model;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

@SuppressWarnings("removal")
public class ZumwaltModel extends GeoModel<ZumwaltEntity> {

    @Override
    public ResourceLocation getModelResource(ZumwaltEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "geo/zumwalt.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(ZumwaltEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "textures/entity/zumwalt.png");
    }

    @Override
    public ResourceLocation getAnimationResource(ZumwaltEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "animations/zumwalt.animation.json");
    }
}
