package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.VirginiaEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the Virginia with SBW's Bedrock vehicle renderer (model, texture and animation file from
 * assets/warfare_vehicles/sbw/vehicles/virginia.json; built at its final 1:1.5 scale by
 * tools/virginia). SBW plays the VLS hatch and torpedo shutter clips on firing; this class drives
 * the pump-jet rotor, the rudders, the stern and bow planes (with the dive or rise ordered), the
 * Tomahawks still in their tubes (from the ammo count) and the masts, which house below
 * periscope depth (the radar mast is up only on the surface).
 */
public class VirginiaRenderer extends BasicVehicleRenderer {

    private static final float ROTOR_RATIO = 0.25f;
    private static final float RUDDER_GAIN = 1.6f;
    private static final float RUDDER_MAX = (float) Math.toRadians(30);
    /** Plane angle per metre between the ordered and actual depth, and its limit. */
    private static final float PLANE_GAIN = (float) Math.toRadians(4), PLANE_MAX = (float) Math.toRadians(22);
    /** Model pixels per metre (1.5 m per block). */
    private static final float PX = 16f / 1.5f;
    private static final int VLS_TUBES = 12;
    /** Masts raised in the model (bone, raised height above the sail roof in metres). */
    private static final String[] MASTS = {"move_mastSatcom", "move_mastPhotonics1", "move_mastEw",
            "move_mastPhotonics2", "move_mastComm1"};
    private static final float[] MAST_H = {3.4f, 7.0f, 4.6f, 7.0f, 4.9f};
    /** The radar mast is modelled housed; raised height in metres. */
    private static final float RADAR_H = 4.0f;

    public VirginiaRenderer(EntityRendererProvider.Context context) {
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
        if (entity.isWreck() || !(entity instanceof VirginiaEntity boat)) return;

        BoneState rotor = instance.getBone("move_rotor");
        if (rotor != null) rotor.rotation.rotationZ(ROTOR_RATIO * Mth.lerp(partialTicks, entity.getPropellerRotO(), entity.getPropellerRot()));

        float rudder = Mth.clamp(-entity.getDeltaRot() * RUDDER_GAIN, -RUDDER_MAX, RUDDER_MAX);
        for (String name : new String[]{"move_rudderUpper", "move_rudderLower"}) {
            BoneState bone = instance.getBone(name);
            if (bone != null) bone.rotation.rotationY(rudder);
        }

        // planes: leading edges down to dive, up to rise
        float err = (float) ((boat.getOrderedDepth() - boat.getDepth()) * 1.5);
        float plane = -Mth.clamp(err * PLANE_GAIN, -PLANE_MAX, PLANE_MAX);
        for (String name : new String[]{"move_sternPlaneL", "move_sternPlaneR", "move_bowPlaneL", "move_bowPlaneR"}) {
            BoneState bone = instance.getBone(name);
            if (bone != null) bone.rotation.rotationX(plane);
        }

        // SBW launches position (ammo - 1) first: the Tomahawk in tube i + 1 is still there while i < ammo
        int ammo = boat.getAmmoCount(VirginiaEntity.WEAPON_TOMAHAWK);
        for (int i = 0; i < VLS_TUBES; i++) {
            BoneState bone = instance.getBone("move_vlsMissile" + (i + 1));
            if (bone != null) bone.visible = i < ammo;
        }

        // masts run down into the sail below periscope depth (to 0.3 m under the roof); bone
        // positions are offsets from the bone's bind position (its pivot)
        float up = boat.getMasts(partialTicks);
        for (int i = 0; i < MASTS.length; i++) {
            BoneState bone = instance.getBone(MASTS[i]);
            if (bone != null) bone.y = bone.definition().bindY() - (MAST_H[i] + 0.3f) * PX * (1f - up);
        }
        BoneState radar = instance.getBone("move_mastRadar");
        if (radar != null) radar.y = radar.definition().bindY() + (RADAR_H + 0.3f) * PX * boat.getRadarMast(partialTicks);
    }
}
