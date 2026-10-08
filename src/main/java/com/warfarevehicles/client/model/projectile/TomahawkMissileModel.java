package com.warfarevehicles.client.model.projectile;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.projectile.TomahawkMissileEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

@SuppressWarnings("removal")
public class TomahawkMissileModel extends GeoModel<TomahawkMissileEntity> {

    @Override
    public ResourceLocation getModelResource(TomahawkMissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "geo/projectile/tomahawk_missile.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(TomahawkMissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "textures/entity/projectile/tomahawk_missile.png");
    }

    @Override
    public ResourceLocation getAnimationResource(TomahawkMissileEntity entity) {
        return new ResourceLocation(WarfareVehicles.MODID, "animations/projectile/tomahawk_missile.animation.json");
    }
}
