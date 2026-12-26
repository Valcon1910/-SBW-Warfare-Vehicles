package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.DeckPlan;
import com.warfarevehicles.entity.FlightDeck;
import com.warfarevehicles.entity.FordEntity;
import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the USS Gerald R. Ford with SBW's Bedrock vehicle renderer, at its final 1:1.5 scale
 * (tools/ford/build_ford.py), and drives its moving parts: screws, rudders, radars, gun mounts and
 * launchers, the elevators and hangar doors, and the catapults, deflectors and arresting wires.
 */
public class FordRenderer extends BasicVehicleRenderer {

    private static final float PX = 16f / 1.5f;                       // model units per metre
    private static final float PROP_RATIO = 0.15f, RUDDER_GAIN = 3f, RUDDER_MAX = (float) Math.toRadians(30);
    private static final float[] PROP_DIR = {1, -1, 1, -1};
    /** Swing of the raised deflectors and half-width of the hangar doors (JBD_OPEN, DOOR_W in ford_hull.py). */
    private static final float JBD_SWING = (float) Math.toRadians(50), DOOR_W = 12.8f;

    public FordRenderer(EntityRendererProvider.Context context) {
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
        if (!(entity instanceof FordEntity ship)) return;
        FlightDeck deck = ship.deck();
        for (int i = 0; i < DeckPlan.ELEVATORS; i++) {
            BoneState lift = instance.getBone("move_elevator" + (i + 1));
            if (lift != null) {
                float t = deck.lift(i, partialTicks);
                lift.y = lift.definition().bindY() - (float) (DeckPlan.FLIGHT - DeckPlan.HANGAR) * PX * t;
            }
            float open = DOOR_W * PX * deck.door(i, partialTicks);
            BoneState fwd = instance.getBone("move_hangarDoor" + (i + 1) + "Fwd"), aft = instance.getBone("move_hangarDoor" + (i + 1) + "Aft");
            if (fwd != null) fwd.z = fwd.definition().bindZ() - open;
            if (aft != null) aft.z = aft.definition().bindZ() + open;
            for (int half = 0; half < 2; half++) wire(instance, deck, i, half, partialTicks);
        }
        for (int i = 0; i < DeckPlan.CATAPULTS; i++) {
            BoneState jbd = instance.getBone("move_jbd" + (i + 1));
            if (jbd != null) jbd.rotation.rotationX(-JBD_SWING * deck.jbd(i, partialTicks));
            BoneState shuttle = instance.getBone("move_shuttle" + (i + 1));
            if (shuttle != null) {
                double[] c = DeckPlan.CATS[i];
                float k = (float) (deck.shuttle(i, partialTicks) / DeckPlan.stroke(i)) * PX;
                shuttle.x = shuttle.definition().bindX() - (float) (c[3] - c[1]) * k;
                shuttle.z = shuttle.definition().bindZ() + (float) (c[2] - c[0]) * k;
            }
        }
        if (entity.isWreck()) return;

        float prop = PROP_RATIO * Mth.lerp(partialTicks, entity.getPropellerRotO(), entity.getPropellerRot());
        for (int i = 0; i < PROP_DIR.length; i++) {
            BoneState bone = instance.getBone("move_propeller" + (i + 1));
            if (bone != null) bone.rotation.rotationZ(PROP_DIR[i] * prop);
        }
        float rudder = Mth.clamp(-entity.getDeltaRot() * RUDDER_GAIN, -RUDDER_MAX, RUDDER_MAX);
        for (String name : new String[]{"move_rudderL", "move_rudderR"}) {
            BoneState bone = instance.getBone(name);
            if (bone != null) bone.rotation.rotationY(rudder);
        }
        WarshipEntity.Mount[] mounts = ship.mounts();
        for (int i = 0; i < mounts.length; i++) {
            BoneState mount = instance.getBone(mounts[i].yawBone());
            if (mount != null) mount.rotation.rotationY((float) Math.toRadians(-ship.getMountYaw(i, partialTicks)));
            BoneState barrel = instance.getBone(mounts[i].pitchBone());
            if (barrel != null) barrel.rotation.rotationX((float) Math.toRadians(ship.getMountElev(i, partialTicks)));
        }
        for (int i = 0; i < 3; i++) {
            BoneState barrels = instance.getBone("move_ciwsBarrel" + (i + 1));
            if (barrels != null) barrels.rotation.rotationZ(ship.getBarrelSpin(i, partialTicks));
        }
        float radar = (float) Math.toRadians(ship.getRadarAngle(partialTicks));
        for (String name : new String[]{"move_navRadar", "move_searchRadar"}) {
            BoneState bone = instance.getBone(name);
            if (bone != null) bone.rotation.rotationY(name.endsWith("navRadar") ? radar : -radar * 0.5f);
        }
    }

    /** One half of an arresting wire, from its sheave to the hook that has caught it. */
    private static void wire(VehicleModelInstance instance, FlightDeck deck, int i, int half, float pt) {
        BoneState bone = instance.getBone("move_wire" + (i + 1) + (half == 0 ? "L" : "R"));
        if (bone == null) return;
        float pull = deck.pull(i, pt);
        if (pull <= 0) {
            bone.rotation.identity();
            bone.xScale = bone.zScale = 1f;
            return;
        }
        double[] w = DeckPlan.WIRE[i], hook = deck.hook(i);
        double md = (w[0] + w[2]) / 2, mw = (w[1] + w[3]) / 2, d = w[half * 2], y = w[half * 2 + 1];
        double restD = md - d, restW = mw - y, nowD = Mth.lerp(pull, md, hook[0]) - d, nowW = Mth.lerp(pull, mw, hook[1]) - y;
        bone.rotation.rotationY((float) (Math.atan2(-nowW, nowD) - Math.atan2(-restW, restD)));
        bone.xScale = bone.zScale = (float) (Math.hypot(nowD, nowW) / Math.hypot(restD, restW));
    }
}
