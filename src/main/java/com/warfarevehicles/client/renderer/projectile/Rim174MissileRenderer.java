package com.warfarevehicles.client.renderer.projectile;

import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.model.projectile.Rim174MissileModel;
import com.warfarevehicles.entity.projectile.Rim174MissileEntity;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

public class Rim174MissileRenderer extends GeoEntityRenderer<Rim174MissileEntity> {

    public Rim174MissileRenderer(EntityRendererProvider.Context context) {
        super(context, new Rim174MissileModel());
    }

    @Override
    public void preRender(PoseStack poseStack, Rim174MissileEntity animatable, BakedGeoModel model,
                          MultiBufferSource bufferSource, com.mojang.blaze3d.vertex.VertexConsumer buffer,
                          boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                          float red, float green, float blue, float alpha) {
        poseStack.scale(2.5f, 2.5f, 2.5f);
        super.preRender(poseStack, animatable, model, bufferSource, buffer, isReRender,
                partialTick, packedLight, packedOverlay, red, green, blue, alpha);
    }
}
