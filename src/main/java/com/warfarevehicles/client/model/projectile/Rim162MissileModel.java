package com.warfarevehicles.client.model.projectile;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.projectile.Rim162MissileEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

@SuppressWarnings("removal")
public class Rim162MissileModel extends GeoModel<Rim162MissileEntity> {

    @Override
    public ResourceLocation getModelResource(Rim162MissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "geo/projectile/rim_162_missile.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(Rim162MissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "textures/entity/projectile/rim_162_missile.png");
    }

    @Override
    public ResourceLocation getAnimationResource(Rim162MissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "animations/projectile/rim_162_missile.animation.json");
    }
}
