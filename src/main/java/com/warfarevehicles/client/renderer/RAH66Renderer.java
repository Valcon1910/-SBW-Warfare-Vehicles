package com.warfarevehicles.client.renderer;

import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.model.RAH66Model;
import com.warfarevehicles.entity.RAH66Entity;
import com.atsuishio.superbwarfare.client.renderer.entity.VehicleRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.cache.object.BakedGeoModel;

public class RAH66Renderer extends VehicleRenderer<RAH66Entity> {

    public RAH66Renderer(EntityRendererProvider.Context context) {
        super(context, new RAH66Model());
    }

    @Override
    public void scaleModelForRender(float widthScale, float heightScale, PoseStack poseStack,
                                    RAH66Entity animatable, BakedGeoModel model,
                                    boolean isReRender, float partialTick, int packedLight, int packedOverlay) {
        poseStack.scale(2.0f, 2.0f, 2.0f);
    }
}
