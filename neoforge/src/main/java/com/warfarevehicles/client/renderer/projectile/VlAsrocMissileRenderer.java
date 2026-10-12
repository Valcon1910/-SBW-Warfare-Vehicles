package com.warfarevehicles.client.renderer.projectile;

import com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.projectile.VlAsrocMissileEntity;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;

/**
 * Draws the missile with SBW's Bedrock projectile renderer
 * (models/bedrock/projectile/ and textures/bedrock/projectile/), scaled up as before.
 */
public class VlAsrocMissileRenderer extends BasicProjectileRenderer<VlAsrocMissileEntity> {

    private static final float SCALE = 2.0f;

    public VlAsrocMissileRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public void render(VlAsrocMissileEntity entity, float yaw, float partialTick, PoseStack poseStack,
                       MultiBufferSource buffer, int packedLight) {
        poseStack.pushPose();
        poseStack.scale(SCALE, SCALE, SCALE);
        super.render(entity, yaw, partialTick, poseStack, buffer, packedLight);
        poseStack.popPose();
    }
}
