package com.warfarevehicles.client.renderer.projectile;

import com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.projectile.Mk48TorpedoEntity;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;

/**
 * Draws the torpedo with SBW's Bedrock projectile renderer
 * (models/bedrock/projectile/ and textures/bedrock/projectile/). The model is built at game size
 * (tools/missiles/build_missiles.py), so no extra scale.
 */
public class Mk48TorpedoRenderer extends BasicProjectileRenderer<Mk48TorpedoEntity> {

    private static final float SCALE = 1.0f;

    public Mk48TorpedoRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public void render(Mk48TorpedoEntity entity, float yaw, float partialTick, PoseStack poseStack,
                       MultiBufferSource buffer, int packedLight) {
        MissileOrientation.faceMotion(entity);
        poseStack.pushPose();
        poseStack.scale(SCALE, SCALE, SCALE);
        super.render(entity, yaw, partialTick, poseStack, buffer, packedLight);
        poseStack.popPose();
    }
}
