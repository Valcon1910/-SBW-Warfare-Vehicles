package com.warfarevehicles.client.renderer;

import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.model.ZumwaltModel;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.atsuishio.superbwarfare.client.renderer.entity.VehicleRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.cache.object.BakedGeoModel;

public class ZumwaltRenderer extends VehicleRenderer<ZumwaltEntity> {

    public ZumwaltRenderer(EntityRendererProvider.Context context) {
        super(context, new ZumwaltModel());
    }

    @Override
    public void scaleModelForRender(float widthScale, float heightScale, PoseStack poseStack,
                                    ZumwaltEntity animatable, BakedGeoModel model,
                                    boolean isReRender, float partialTick, int packedLight, int packedOverlay) {
        poseStack.scale(3.0f, 3.0f, 3.0f);
    }
}
