package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.AH64Entity;
import com.warfarevehicles.entity.AttackHelicopterEntity;
import com.warfarevehicles.entity.Bell360Entity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the AH-64E and the Bell 360 (tools/helicopters) with SBW's Bedrock vehicle renderer and
 * drives their moving parts: rotors, canopy doors, the missiles still aboard, the Apache's radar
 * dome and stabilator, the Invictus' bays, launchers, gear and turning gun barrels.
 */
public class AttackHelicopterRenderer extends BasicVehicleRenderer {

    /** The missiles in the order they are fired from the back of the list, as "Positions" in the vehicle data. */
    private static final int[] APACHE_ORDER = {1, 4, 0, 5, 3, 6, 2, 7}, BELL_ORDER = {0, 4, 1, 5, 2, 6, 3, 7};
    private static final float TAIL_ROTOR = 4.5f;
    private static final float LAUNCHER_OUT = 0.66f * 16, GEAR_IN = 0.45f * 16;
    private static final String[] SIDES = {"L", "R"};

    public AttackHelicopterRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    private static float rad(float deg) {
        return (float) Math.toRadians(deg);
    }

    @Override
    public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance instance, PoseStack poseStack,
                                         float entityYaw, float pt) {
        super.transformCustomModelPart(entity, instance, poseStack, entityYaw, pt);
        if (!(entity instanceof AttackHelicopterEntity heli)) return;

        turn(instance, "move_attitude", rad(heli.lean(pt)), 0, 0);
        boolean apache = heli instanceof AH64Entity;
        int[] order = apache ? APACHE_ORDER : BELL_ORDER;
        int missiles = heli.getAmmoCount(AttackHelicopterEntity.WEAPON_HELLFIRE);
        for (int i = 0; i < order.length; i++) show(instance, "move_hellfire" + order[i], i < missiles);

        BoneState flash = instance.getBone("flare");              // SBW draws its muzzle flash there, as large as this
        if (flash != null) flash.xScale = flash.yScale = flash.zScale = heli.gunFiring() && !entity.isWreck() ? 4 + 4 * (float) Math.random() : 0;

        float open = rad(apache ? 70 : -65) * ease(heli.doors(pt));
        turn(instance, "move_canopyGunner", 0, 0, open);
        turn(instance, "move_canopyPilot", 0, 0, open);

        if (heli instanceof AH64Entity ah64) apache(instance, ah64, pt);
        else if (heli instanceof Bell360Entity bell) invictus(instance, bell, pt);
        if (entity.isWreck()) return;

        // seen from above the main rotor turns counter-clockwise
        float rotor = Mth.lerp(pt, entity.getPropellerRotO(), entity.getPropellerRot());
        turn(instance, "move_propeller", 0, rotor, 0);
        turn(instance, "move_tailPropeller", TAIL_ROTOR * rotor, 0, 0);

        // the sight's picture is not blocked by the gun and the sensor themselves
        Minecraft mc = Minecraft.getInstance();
        boolean gunner = mc.player != null && mc.options.getCameraType().isFirstPerson()
                && mc.player.getVehicle() == entity && entity.getSeatIndex(mc.player) == AttackHelicopterEntity.SEAT_GUNNER;
        show(instance, "turret", !gunner);
        show(instance, "move_flirYaw", !gunner);
    }

    private static void apache(VehicleModelInstance instance, AH64Entity heli, float pt) {
        turn(instance, "move_mastRadar", 0, heli.dome(pt), 0);
        // trailing edge well down in the hover's downwash, level at speed
        turn(instance, "move_stabilator", rad(-25 * (1 - heli.airspeed(pt)) * (1 - heli.lean(pt) / 4.87f)), 0, 0);
    }

    private static void invictus(VehicleModelInstance instance, Bell360Entity heli, float pt) {
        float bay = heli.bay(pt), door = ease(Mth.clamp(bay / 0.5f, 0, 1)), out = ease(Mth.clamp((bay - 0.4f) / 0.6f, 0, 1));
        float gear = heli.gear(pt), leg = ease(Mth.clamp(gear / 0.75f, 0, 1)), shut = ease(Mth.clamp((gear - 0.7f) / 0.3f, 0, 1));
        for (int k = 0; k < 2; k++) {
            String tag = SIDES[k];
            int side = k == 0 ? 1 : -1;
            turn(instance, "move_bayDoor" + tag, 0, 0, side * rad(92) * door);
            slide(instance, "move_launcher" + tag, side * LAUNCHER_OUT * out);
            show(instance, "move_launcher" + tag, bay > 0);                          // unseen behind shut doors
            turn(instance, "move_gearDoor" + tag, 0, 0, -side * rad(88) * (1 - shut));
            turn(instance, "move_gearDoorTail" + tag, 0, 0, -side * rad(84) * (1 - shut));
            BoneState main = instance.getBone("move_gearMain" + tag);
            if (main != null) {
                main.visible = leg < 1;
                main.rotation.rotationX(rad(-80) * leg);
            }
            slide(instance, "move_gearMain" + tag, -side * GEAR_IN * leg);
        }
        BoneState tail = instance.getBone("move_gearTail");
        if (tail != null) {
            tail.visible = leg < 1;
            tail.rotation.rotationX(rad(-50) * leg);
        }
        turn(instance, "move_gunBarrels", 0, 0, heli.barrels(pt));
    }

    private static float ease(float t) {
        return t * t * (3 - 2 * t);
    }

    private static void turn(VehicleModelInstance instance, String bone, float x, float y, float z) {
        BoneState state = instance.getBone(bone);
        if (state != null) state.rotation.rotationZYX(z, y, x);
    }

    /** Moves a part sideways by ``px`` model pixels, + to port. */
    private static void slide(VehicleModelInstance instance, String bone, float px) {
        BoneState state = instance.getBone(bone);
        if (state != null) state.x = state.definition().bindX() + px;
    }

    private static void show(VehicleModelInstance instance, String bone, boolean visible) {
        BoneState state = instance.getBone(bone);
        if (state != null) state.visible = visible;
    }
}
