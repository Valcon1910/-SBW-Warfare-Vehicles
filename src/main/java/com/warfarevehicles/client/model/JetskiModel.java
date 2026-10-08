package com.warfarevehicles.client.model;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.JetskiEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

@SuppressWarnings("removal")
public class JetskiModel extends GeoModel<JetskiEntity> {

    @Override
    public ResourceLocation getModelResource(JetskiEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "geo/jetski.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(JetskiEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "textures/entity/jetski.png");
    }

    @Override
    public ResourceLocation getAnimationResource(JetskiEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "animations/jetski.animation.json");
    }
}
