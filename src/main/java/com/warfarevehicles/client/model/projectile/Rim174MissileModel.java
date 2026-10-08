package com.warfarevehicles.client.model.projectile;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.projectile.Rim174MissileEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

@SuppressWarnings("removal")
public class Rim174MissileModel extends GeoModel<Rim174MissileEntity> {

    @Override
    public ResourceLocation getModelResource(Rim174MissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "geo/projectile/rim_174_missile.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(Rim174MissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "textures/entity/projectile/rim_174_missile.png");
    }

    @Override
    public ResourceLocation getAnimationResource(Rim174MissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "animations/projectile/rim_174_missile.animation.json");
    }
}
