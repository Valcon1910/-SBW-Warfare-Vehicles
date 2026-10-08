package com.warfarevehicles.client.model;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

@SuppressWarnings("removal")
public class RAH66Model extends GeoModel<RAH66Entity> {

    @Override
    public ResourceLocation getModelResource(RAH66Entity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "geo/rah_66.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(RAH66Entity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "textures/entity/rah_66.png");
    }

    @Override
    public ResourceLocation getAnimationResource(RAH66Entity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "animations/rah_66.animation.json");
    }
}
