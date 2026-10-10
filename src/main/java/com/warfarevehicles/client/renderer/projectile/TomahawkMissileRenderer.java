package com.warfarevehicles.client.renderer.projectile;

import com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.projectile.TomahawkMissileEntity;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;

/**
 * Draws the missile with SBW's Bedrock projectile renderer
 * (models/bedrock/projectile/ and textures/bedrock/projectile/). The model is built at game size
 * (tools/missiles/build_missiles.py), so no extra scale.
 */
public class TomahawkMissileRenderer extends BasicProjectileRenderer<TomahawkMissileEntity> {

    private static final float SCALE = 1.0f;

    public TomahawkMissileRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public void render(TomahawkMissileEntity entity, float yaw, float partialTick, PoseStack poseStack,
                       MultiBufferSource buffer, int packedLight) {
        MissileOrientation.faceMotion(entity);
        poseStack.pushPose();
        poseStack.scale(SCALE, SCALE, SCALE);
        super.render(entity, yaw, partialTick, poseStack, buffer, packedLight);
        poseStack.popPose();
    }
}
