package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.world.entity.Entity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the Zumwalt (DDG-1000, CPS refit) with SBW's Bedrock vehicle renderer; model, texture and
 * animation file come from assets/warfare_vehicles/sbw/vehicles/zumwalt.json. The model is built
 * at its final 1:1.5 scale (tools/zumwalt/build_zumwalt.py), so no extra render scale.
 * SBW turns the AGS ("turret" / "barrel") and plays the hatch and recoil clips on firing; this
 * class drives the rest: the counter-rotating propellers (from the ship engine's propeller
 * angle), the rudders (from the steering), the Mk 46 mounts (from their gunners' aim), the CPS
 * missiles still in their tubes (from the ammo count) and the hangar and stern doors.
 */
public class ZumwaltRenderer extends BasicVehicleRenderer {

    /** Shown propeller turns per engine propeller-angle unit (the raw value spins far too fast). */
    private static final float PROP_RATIO = 0.25f;
    /** Rudder deflection per unit of the engine's steering rate, and its limit. */
    private static final float RUDDER_GAIN = 1.6f;
    private static final float RUDDER_MAX = (float) Math.toRadians(30);
    /** Hangar door leaf travel and stern door swing (model px / degrees), as in the model's clips. */
    private static final float HANGAR_LEAF_SLIDE_PX = 3.4f * 16f / 1.5f;
    private static final float STERN_DOOR_DEG = 100f;
    private static final int CPS_MISSILES = 12;
    private static final float MK46_MIN_PITCH = -20f, MK46_MAX_PITCH = 70f;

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

        if (!(entity instanceof ZumwaltEntity ship)) return;
        // CPS: SBW launches position (ammo - 1) first, so missile i is still in its tube while
        // i < ammo; spent ones reappear when the weapon is reloaded
        int cps = ship.getAmmoCount(ZumwaltEntity.WEAPON_CPS);
        for (int i = 0; i < CPS_MISSILES; i++) {
            BoneState bone = instance.getBone("cpsMissile" + i);
            if (bone != null) bone.visible = i < cps;
        }
        // forward AGS mount: same aim as the aft one (SBW drives "turret" / "barrel")
        float yaw = Mth.lerp(partialTicks, ship.getTurretYRotO(), ship.getTurretYRot());
        float pitch = Mth.lerp(partialTicks, ship.getTurretXRotO(), ship.getTurretXRot());
        BoneState turret2 = instance.getBone("turret2");
        if (turret2 != null) turret2.rotation.rotationY((float) Math.toRadians(yaw));
        BoneState barrel2 = instance.getBone("barrel2");
        if (barrel2 != null) barrel2.rotation.rotationX((float) Math.toRadians(
                Mth.clamp(-pitch, ship.getTurretMinPitch(), ship.getTurretMaxPitch())));
        // Mk 46 mounts follow their gunners (yaw relative to the hull, pitch clamped)
        aimMk46(ship, instance, ZumwaltEntity.SEAT_MK46_LEFT, "L", partialTicks);
        aimMk46(ship, instance, ZumwaltEntity.SEAT_MK46_RIGHT, "R", partialTicks);
        // doors: the two hangar leaves slide apart, the stern door folds down into a ramp
        float hangar = ship.getHangarDoor(partialTicks);
        BoneState leafL = instance.getBone("move_hangarDoorL");
        if (leafL != null) leafL.x -= HANGAR_LEAF_SLIDE_PX * hangar;
        BoneState leafR = instance.getBone("move_hangarDoorR");
        if (leafR != null) leafR.x += HANGAR_LEAF_SLIDE_PX * hangar;
        BoneState stern = instance.getBone("move_sternDoor");
        if (stern != null) stern.rotation.rotateX((float) Math.toRadians(STERN_DOOR_DEG) * ship.getSternDoor(partialTicks));
    }

    private static void aimMk46(ZumwaltEntity ship, VehicleModelInstance instance, int seat, String tag, float pt) {
        Entity gunner = ship.getNthEntity(seat);
        if (gunner == null) return;
        float yaw = Mth.wrapDegrees(gunner.getViewYRot(pt) - Mth.lerp(pt, ship.yRotO, ship.getYRot()));
        float pitch = Mth.clamp(gunner.getViewXRot(pt), -MK46_MAX_PITCH, -MK46_MIN_PITCH);
        BoneState mount = instance.getBone("mk46" + tag);
        if (mount != null) mount.rotation.rotateY((float) Math.toRadians(-yaw));
        BoneState barrel = instance.getBone("mk46Barrel" + tag);
        if (barrel != null) barrel.rotation.rotateX((float) Math.toRadians(-pitch));
    }
}
