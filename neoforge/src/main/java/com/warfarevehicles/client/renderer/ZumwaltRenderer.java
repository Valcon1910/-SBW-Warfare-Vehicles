package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.cloak.CloakRenderer;
import com.warfarevehicles.client.glass.GlassPass;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * Draws the Zumwalt (DDG-1000, CPS refit) with SBW's Bedrock vehicle renderer; model, texture and
 * animation file come from assets/warfare_vehicles/sbw/vehicles/zumwalt.json. The model is built
 * at its final 1:1.5 scale (tools/zumwalt/build_zumwalt.py), so no extra render scale.
 * SBW plays the hatch and recoil clips on firing; this class drives the rest: the propellers,
 * the rudders, the four gun mounts (from the entity's synced mount angles), the CPS missiles
 * still in their tubes (from the ammo count) and the stern door.
 */
public class ZumwaltRenderer extends BasicVehicleRenderer {

    /** Shown propeller turns per engine propeller-angle unit (the raw value spins far too fast). */
    private static final float PROP_RATIO = 0.25f;
    /** Rudder deflection per unit of the engine's steering rate, and its limit. */
    private static final float RUDDER_GAIN = 1.6f;
    private static final float RUDDER_MAX = (float) Math.toRadians(30);
    /** Stern door swing (degrees), as in the model's clip. */
    private static final float STERN_DOOR_DEG = 100f;
    private static final int CPS_MISSILES = 12;

    public ZumwaltRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public float renderScale() {
        return 1f;
    }

    /** Distances (blocks) at which the cloak's shimmer starts to fade and is gone. */
    private static final float SHIMMER_NEAR = 18f, SHIMMER_FAR = 60f;

    @Override
    public void render(VehicleEntity entity, float yaw, float partialTick, PoseStack poseStack, MultiBufferSource buffer, int packedLight) {
        if (!CloakRenderer.applies(entity, partialTick)) {
            super.render(entity, yaw, partialTick, poseStack, buffer, packedLight);
            return;
        }
        if (CloakRenderer.unseen(entity, partialTick, SHIMMER_FAR)) return;
        ResourceLocation texture = GlassPass.texture(entity, getCurrentModelEntry(poseStack, entity));
        super.render(entity, yaw, partialTick, poseStack, CloakRenderer.begin(buffer), packedLight);
        CloakRenderer.end(entity, texture, partialTick, SHIMMER_NEAR, SHIMMER_FAR);
    }

    /** Nothing glows through the cloak. */
    @Override
    public void renderEmissive(VehicleEntity entity, VehicleModelInstance instance, float yaw, float partialTick,
                               PoseStack poseStack, MultiBufferSource buffer, int packedLight) {
        if (!CloakRenderer.isCapturing()) super.renderEmissive(entity, instance, yaw, partialTick, poseStack, buffer, packedLight);
    }

    @Override
    public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance instance, PoseStack poseStack,
                                         float entityYaw, float partialTicks) {
        super.transformCustomModelPart(entity, instance, poseStack, entityYaw, partialTicks);
        if (entity.isWreck()) return;

        // propellers spin about the shaft axis (bone z); port and starboard turn opposite ways
        float prop = PROP_RATIO * Mth.lerp(partialTicks, entity.getPropellerRotO(), entity.getPropellerRot());
        BoneState left = instance.getBone("move_propellerL");
        if (left != null) left.rotation.rotationZ(prop);
        BoneState right = instance.getBone("move_propellerR");
        if (right != null) right.rotation.rotationZ(-prop);

        // rudders yaw about their stocks with the helm
        float rudder = Mth.clamp(-entity.getDeltaRot() * RUDDER_GAIN, -RUDDER_MAX, RUDDER_MAX);
        for (String name : new String[]{"move_rudderL", "move_rudderR"}) {
            BoneState bone = instance.getBone(name);
            if (bone != null) bone.rotation.rotationY(rudder);
        }

        if (!(entity instanceof ZumwaltEntity ship)) return;
        // CPS: SBW launches position (ammo - 1) first, so missile i is still in its tube while
        // i < ammo; spent ones reappear when the weapon is reloaded
        int cps = ship.getAmmoCount(ZumwaltEntity.WEAPON_CPS);
        for (int i = 0; i < CPS_MISSILES; i++) {
            BoneState bone = instance.getBone("move_cpsMissile" + i);
            if (bone != null) bone.visible = i < cps;
        }
        // gun mounts slew toward their gunners' aim (server-side, synced); yaw about the
        // ring, elevation about the trunnion
        for (int i = 0; i < ZumwaltEntity.MOUNTS.length; i++) {
            ZumwaltEntity.Mount m = ZumwaltEntity.MOUNTS[i];
            BoneState mount = instance.getBone(m.yawBone());
            if (mount != null) mount.rotation.rotationY((float) Math.toRadians(-ship.getMountYaw(i, partialTicks)));
            BoneState barrel = instance.getBone(m.pitchBone());
            if (barrel != null) barrel.rotation.rotationX((float) Math.toRadians(ship.getMountElev(i, partialTicks)));
        }
        // surface-search radar plate on the mast turns while the radar is on
        BoneState plate = instance.getBone("move_radarPlate");
        if (plate != null) plate.rotation.rotationY((float) Math.toRadians(ship.getRadarAngle(partialTicks)));
        // the stern door folds down into a ramp
        BoneState stern = instance.getBone("move_sternDoor");
        if (stern != null) stern.rotation.rotationX((float) Math.toRadians(STERN_DOOR_DEG) * ship.getSternDoor(partialTicks));
    }
}
