package com.warfarevehicles.client.renderer.projectile;

import com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.world.entity.Entity;

/**
 * Draws every missile, rocket and torpedo of the mod with SBW's Bedrock projectile renderer
 * (models and textures by entity id, built to size by tools/missiles), pointing the way it flies.
 */
public class GuidedMissileRenderer<T extends Entity & BasicGeoProjectileEntity> extends BasicProjectileRenderer<T> {

    public GuidedMissileRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public void render(T entity, float yaw, float partialTick, PoseStack poseStack, MultiBufferSource buffer, int packedLight) {
        MissileOrientation.faceMotion(entity);
        super.render(entity, yaw, partialTick, poseStack, buffer, packedLight);
    }
}
