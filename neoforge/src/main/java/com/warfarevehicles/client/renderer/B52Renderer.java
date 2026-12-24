package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.AircraftTurret;
import com.warfarevehicles.entity.B52Entity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the B-52H (tools/b52/build_b52.py) with SBW's Bedrock vehicle renderer and drives its
 * moving parts: turrets, fans, landing gear and its doors, bomb bay, flaps, spoilers, tail
 * surfaces and the wings, which droop on the ground and bend up in flight. The bombs and cruise
 * missiles still aboard are the ones that show.
 */
public class B52Renderer extends BasicVehicleRenderer {

    /** Hinge lines of the port wing's surfaces (flap_axis, spoiler_axis in build_b52.py). */
    private static final float[] FLAP_AXIS = {0.858f, 0.038f, -0.5124f}, SPOILER_AXIS = {0.8466f, 0.059f, -0.5288f};
    private static final float FLAP = rad(32), SPOILER = rad(-40), WING_BEND = rad(5.5f), BAY_DOOR = rad(80), GEAR_DOOR = rad(88);
    /** The flaps slide back and down off their tracks as they come down (model pixels). */
    private static final float FLAP_BACK = 13, FLAP_DROP = 5;
    private static final String[] SIDES = {"L", "R"};
    private static final int HANGING_BOMBS = 9, STATIONS = 6;

    public B52Renderer(EntityRendererProvider.Context context) {
        super(context);
    }

    private static float rad(float deg) {
        return (float) Math.toRadians(deg);
    }

    @Override
    public float renderScale() {
        return 1f;
    }

    @Override
    public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance instance, PoseStack poseStack,
                                         float entityYaw, float pt) {
        super.transformCustomModelPart(entity, instance, poseStack, entityYaw, pt);
        if (!(entity instanceof B52Entity plane)) return;

        float gear = plane.gear(pt);
        float legs = Mth.clamp(gear / 0.8f, 0, 1), doors = Mth.clamp((1 - gear) / 0.2f, 0, 1);
        float bay = plane.bay(pt), flaps = plane.flaps(pt), bend = plane.flex(pt);
        float fan = Mth.lerp(pt, plane.getPropellerRotO(), plane.getPropellerRot());
        for (int k = 0; k < 2; k++) {
            String tag = SIDES[k];
            int side = k == 0 ? 1 : -1;
            // the port leg of each pair folds forward and the starboard one aft, into the same well
            for (String pair : new String[]{"F", "A"}) {
                BoneState leg = instance.getBone("move_gear" + pair + tag);
                if (leg != null) {
                    leg.visible = legs < 1;
                    leg.rotation.rotationX(side * rad(90) * legs);
                }
                turn(instance, "move_gearDoor" + pair + tag, 0, 0, -side * GEAR_DOOR * doors);
            }
            BoneState outrigger = instance.getBone("move_outrigger" + tag);
            if (outrigger != null) {
                outrigger.visible = legs < 1;
                outrigger.rotation.rotationZ(side * rad(90) * legs);
            }
            turn(instance, "move_bayDoor" + tag, 0, 0, -side * BAY_DOOR * bay);
            turn(instance, "move_wing" + tag, 0, 0, -side * WING_BEND * bend);
            for (int i = 0; i < 2; i++) {
                BoneState flap = instance.getBone("move_flap" + tag + i);
                if (flap == null) continue;
                flap.rotation.rotationAxis(side * FLAP * flaps, side * FLAP_AXIS[0], FLAP_AXIS[1], FLAP_AXIS[2]);
                flap.y = flap.definition().bindY() - FLAP_DROP * flaps;
                flap.z = flap.definition().bindZ() + FLAP_BACK * flaps;
            }
            float up = plane.spoilers(side, pt);
            for (int i = 0; i < 4; i++) {
                BoneState spoiler = instance.getBone("move_spoiler" + tag + i);
                if (spoiler != null) spoiler.rotation.rotationAxis(side * SPOILER * up, side * SPOILER_AXIS[0], SPOILER_AXIS[1], SPOILER_AXIS[2]);
                turn(instance, "move_fan" + tag + i, 0, 0, fan);
            }
        }

        // the bay holds three layers of nine: the lowest that is left hangs in view
        int bombs = plane.rounds(B52Entity.WEAPON_BOMB);
        int hanging = bombs <= 0 ? 0 : (bombs - 1) % HANGING_BOMBS + 1;
        for (int i = 0; i < HANGING_BOMBS; i++) {
            BoneState bomb = instance.getBone("move_bomb" + i);
            if (bomb != null) bomb.visible = bay > 0 && i < hanging;                 // unseen behind shut doors
        }
        int missiles = plane.rounds(B52Entity.WEAPON_ALCM);
        for (int i = 0; i < STATIONS * 2; i++) {
            BoneState missile = instance.getBone("move_alcm" + SIDES[i % 2] + i / 2);
            if (missile != null) missile.visible = i < missiles;
        }
        if (entity.isWreck()) return;

        // the tail turns the aircraft: the stabiliser with its pitch rate, the rudder with its yaw rate
        turn(instance, "move_stabL", rad(Mth.clamp((plane.getXRot() - plane.xRotO) * 6, -9, 9)), 0, 0);
        turn(instance, "move_stabR", rad(Mth.clamp((plane.getXRot() - plane.xRotO) * 6, -9, 9)), 0, 0);
        turn(instance, "move_rudder", 0, rad(Mth.clamp(Mth.wrapDegrees(plane.getYRot() - plane.yRotO) * 9, -18, 18)), 0);

        Minecraft mc = Minecraft.getInstance();
        AircraftTurret mine = mc.player != null && mc.player.getVehicle() == entity && mc.options.getCameraType().isFirstPerson()
                ? plane.turretAt(plane.getSeatIndex(mc.player)) : null;
        for (AircraftTurret turret : plane.turrets()) {
            boolean aft = turret.spec.restYaw() == 180;                              // modelled facing its rest direction
            BoneState mount = instance.getBone("move_" + turret.spec.name());
            if (mount != null) {
                mount.rotation.rotationY(rad(turret.spec.restYaw() - turret.yaw(pt)));
                mount.visible = turret != mine;                                      // the sight looks out of it
            }
            turn(instance, "move_" + turret.spec.name() + "Barrel", rad(aft ? -turret.elev(pt) : turret.elev(pt)), 0, 0);
        }
    }

    private static void turn(VehicleModelInstance instance, String bone, float x, float y, float z) {
        BoneState state = instance.getBone(bone);
        if (state != null) state.rotation.rotationZYX(z, y, x);
    }
}
