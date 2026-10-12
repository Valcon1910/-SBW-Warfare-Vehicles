package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.JetskiEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;

/**
 * Draws the jet ski with SBW's Bedrock vehicle renderer (model and texture from
 * assets/warfare_vehicles/sbw/vehicles/jetski.json, built by tools/jetski/build_jetski.py) and
 * turns the handlebars (about the steering column) and the jet nozzle (about its base) together
 * with the rider's steering.
 */
public class JetskiRenderer extends BasicVehicleRenderer {

    public JetskiRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public float renderScale() {
        return JetskiEntity.RENDER_SCALE;
    }

    @Override
    public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance instance, PoseStack poseStack,
                                         float entityYaw, float partialTicks) {
        super.transformCustomModelPart(entity, instance, poseStack, entityYaw, partialTicks);
        if (!(entity instanceof JetskiEntity ski) || entity.isWreck()) return;
        float steer = (float) Math.toRadians(ski.getSteer(partialTicks));
        BoneState bars = instance.getBone("move_handlebars");
        if (bars != null) bars.rotation.rotationY(steer);
        BoneState nozzle = instance.getBone("move_jet_nozzle");
        if (nozzle != null) nozzle.rotation.rotationY(steer);
    }
}
