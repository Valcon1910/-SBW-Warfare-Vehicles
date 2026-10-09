package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the Zumwalt (DDG-1000, CPS refit) with SBW's Bedrock vehicle renderer; model, texture and
 * animation file come from assets/warfare_vehicles/sbw/vehicles/zumwalt.json. The model is built
 * at its final 1:6 scale (tools/zumwalt/build_zumwalt.py), so no extra render scale.
 * This class drives the parts SBW doesn't move on its own: the two counter-rotating
 * propellers (from the ship engine's propeller angle) and the rudders (from the steering).
 */
public class ZumwaltRenderer extends BasicVehicleRenderer {

    /** Shown propeller turns per engine propeller-angle unit (the raw value spins far too fast). */
    private static final float PROP_RATIO = 0.25f;
    /** Rudder deflection per unit of the engine's steering rate, and its limit. */
    private static final float RUDDER_GAIN = 1.6f;
    private static final float RUDDER_MAX = (float) Math.toRadians(30);

    public ZumwaltRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public float renderScale() {
        return 1f;
    }

    @Override
    public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance instance, PoseStack poseStack,
                                         float entityYaw, float partialTicks) {
        super.transformCustomModelPart(entity, instance, poseStack, entityYaw, partialTicks);
        if (entity.isWreck()) return;

        // propellers spin about the shaft axis (bone z); port and starboard turn opposite ways
        float prop = PROP_RATIO * Mth.lerp(partialTicks, entity.getPropellerRotO(), entity.getPropellerRot());
        BoneState left = instance.getBone("move_propellerL");
        if (left != null) left.rotation.rotateZ(prop);
        BoneState right = instance.getBone("move_propellerR");
        if (right != null) right.rotation.rotateZ(-prop);

        // rudders yaw about their stocks with the helm
        float rudder = Mth.clamp(-entity.getDeltaRot() * RUDDER_GAIN, -RUDDER_MAX, RUDDER_MAX);
        for (String name : new String[]{"move_rudderL", "move_rudderR"}) {
            BoneState bone = instance.getBone(name);
            if (bone != null) bone.rotation.rotateY(rudder);
        }
    }
}
