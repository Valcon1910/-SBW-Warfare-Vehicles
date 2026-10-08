package com.warfarevehicles.client.renderer;

import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.model.JetskiModel;
import com.warfarevehicles.entity.JetskiEntity;
import com.atsuishio.superbwarfare.client.renderer.entity.VehicleRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.cache.object.BakedGeoModel;

public class JetskiRenderer extends VehicleRenderer<JetskiEntity> {

    public JetskiRenderer(EntityRendererProvider.Context context) {
        super(context, new JetskiModel());
    }

    @Override
    public void scaleModelForRender(float widthScale, float heightScale, PoseStack poseStack,
                                    JetskiEntity animatable, BakedGeoModel model,
                                    boolean isReRender, float partialTick, int packedLight, int packedOverlay) {
        poseStack.scale(2.0f, 2.0f, 2.0f);
    }
}
