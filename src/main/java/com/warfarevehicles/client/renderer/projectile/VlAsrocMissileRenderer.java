package com.warfarevehicles.client.renderer.projectile;

import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.model.projectile.VlAsrocMissileModel;
import com.warfarevehicles.entity.projectile.VlAsrocMissileEntity;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

public class VlAsrocMissileRenderer extends GeoEntityRenderer<VlAsrocMissileEntity> {

    public VlAsrocMissileRenderer(EntityRendererProvider.Context context) {
        super(context, new VlAsrocMissileModel());
    }

    @Override
    public void preRender(PoseStack poseStack, VlAsrocMissileEntity animatable, BakedGeoModel model,
                          MultiBufferSource bufferSource, com.mojang.blaze3d.vertex.VertexConsumer buffer,
                          boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                          float red, float green, float blue, float alpha) {
        poseStack.scale(2.0f, 2.0f, 2.0f);
        super.preRender(poseStack, animatable, model, bufferSource, buffer, isReRender,
                partialTick, packedLight, packedOverlay, red, green, blue, alpha);
    }
}
