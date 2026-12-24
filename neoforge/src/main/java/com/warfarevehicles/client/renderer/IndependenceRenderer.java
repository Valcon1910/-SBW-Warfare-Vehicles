package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.warfarevehicles.entity.IndependenceStrikeEntity;
import com.warfarevehicles.entity.LittoralCombatShip;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the USS Independence (LCS-2), with either module, with SBW's Bedrock vehicle renderer, at its final 1:1.5 scale
 * (tools/independence/build_independence.py). SBW plays the guns' recoil; this class drives
 * the rest: the gun mounts and the SeaRAM, the lids of the Hellfire module, the navigation radar, the steering waterjets, the
 * roller doors of the hangar and the side ramp.
 */
public class IndependenceRenderer extends BasicVehicleRenderer {

    /** Jet nozzle deflection per unit of the engine's steering rate, and its limit. */
    private static final float JET_GAIN = 1.4f, JET_MAX = (float) Math.toRadians(25);
    private static final int JETS = 4;
    /** Swing of the side ramp from closed to down (RAMP_OPEN in build_independence.py). */
    private static final float RAMP_SWING = (float) Math.toRadians(162.1);

    /** Swing of the Hellfire module's lids (LID_OPEN in build_independence.py). */
    private static final float LID_SWING = (float) Math.toRadians(105);

    public IndependenceRenderer(EntityRendererProvider.Context context) {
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
        if (!(entity instanceof LittoralCombatShip ship)) return;

        // the doors roll up into their heads: the shutter shortens about its top edge
        float shut = 1f - ship.getHangar(partialTicks);
        for (String name : new String[]{"move_hangarDoorL", "move_hangarDoorR"}) {
            BoneState door = instance.getBone(name);
            if (door == null) continue;
            door.visible = shut > 0.02f;
            door.yScale = door.zScale = shut;
        }
        BoneState ramp = instance.getBone("move_sideRamp");
        if (ramp != null) ramp.rotation.rotationZ(-RAMP_SWING * ship.getRamp(partialTicks));
        if (ship instanceof IndependenceStrikeEntity strike) {
            float swing = LID_SWING * strike.getLids(partialTicks);
            BoneState left = instance.getBone("move_ssmmLidL"), right = instance.getBone("move_ssmmLidR");
            if (left != null) left.rotation.rotationZ(swing);
            if (right != null) right.rotation.rotationZ(-swing);
        }
        if (entity.isWreck()) return;

        float jet = Mth.clamp(-entity.getDeltaRot() * JET_GAIN, -JET_MAX, JET_MAX);
        for (int i = 1; i <= JETS; i++) {
            BoneState nozzle = instance.getBone("move_jet" + i);
            if (nozzle != null) nozzle.rotation.rotationY(jet);
        }
        LittoralCombatShip.Mount[] mounts = ship.mounts();
        for (int i = 0; i < mounts.length; i++) {
            BoneState mount = instance.getBone(mounts[i].yawBone());
            if (mount != null) mount.rotation.rotationY((float) Math.toRadians(-ship.getMountYaw(i, partialTicks)));
            BoneState barrel = instance.getBone(mounts[i].pitchBone());
            if (barrel != null) barrel.rotation.rotationX((float) Math.toRadians(ship.getMountElev(i, partialTicks)));
        }
        BoneState radar = instance.getBone("move_navRadar");
        if (radar != null) radar.rotation.rotationY((float) Math.toRadians(ship.getRadarAngle(partialTicks)));
    }
}
