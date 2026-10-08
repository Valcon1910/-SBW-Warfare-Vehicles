package com.warfarevehicles.client.model.projectile;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.projectile.VlAsrocMissileEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

@SuppressWarnings("removal")
public class VlAsrocMissileModel extends GeoModel<VlAsrocMissileEntity> {

    @Override
    public ResourceLocation getModelResource(VlAsrocMissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "geo/projectile/vl_asroc_missile.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(VlAsrocMissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "textures/entity/projectile/vl_asroc_missile.png");
    }

    @Override
    public ResourceLocation getAnimationResource(VlAsrocMissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "animations/projectile/vl_asroc_missile.animation.json");
    }
}
