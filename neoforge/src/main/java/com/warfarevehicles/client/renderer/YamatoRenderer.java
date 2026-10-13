package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.WarshipEntity;
import com.warfarevehicles.entity.YamatoEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;

/**
 * Draws the Yamato with SBW's Bedrock vehicle renderer (model, texture and animation file from
 * assets/warfare_vehicles/sbw/vehicles/yamato.json; built at its final 1:1.5 scale by
 * tools/yamato). Drives the four propellers, both rudders, all 69 gun mounts (train and elevate
 * from the entity's mount angles; each mount was modelled facing its rest direction), the recoil
 * of the 46 cm and 15.5 cm barrels, and the two directors; the floatplanes stay hidden.
 */
public class YamatoRenderer extends BasicVehicleRenderer {

    private static final float PROP_RATIO = 0.25f;
    /** Turning direction of each propeller, port outer (1) to starboard outer (4). */
    private static final float[] PROP_DIR = {-1f, 1f, -1f, 1f};
    private static final float RUDDER_GAIN = 1.6f;
    private static final float RUDDER_MAX = (float) Math.toRadians(35);
    /** Model pixels per metre (1.5 m per block). */
    private static final float PX = 16f / 1.5f;
    /** How far the barrels run in on firing (metres). */
    private static final float RECOIL_MAIN = 1.4f, RECOIL_SECONDARY = 0.8f;

    public YamatoRenderer(EntityRendererProvider.Context context) {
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
        BoneState aircraft = instance.getBone("aircraft");
        if (aircraft != null) aircraft.visible = false;
        if (entity.isWreck() || !(entity instanceof YamatoEntity ship)) return;

        float prop = PROP_RATIO * Mth.lerp(partialTicks, entity.getPropellerRotO(), entity.getPropellerRot());
        for (int i = 0; i < 4; i++) {
            BoneState bone = instance.getBone("move_propeller" + (i + 1));
            if (bone != null) bone.rotation.rotationZ(PROP_DIR[i] * prop);
        }
        float rudder = Mth.clamp(-entity.getDeltaRot() * RUDDER_GAIN, -RUDDER_MAX, RUDDER_MAX);
        for (String name : new String[]{"move_rudderMain", "move_rudderAux"}) {
            BoneState bone = instance.getBone(name);
            if (bone != null) bone.rotation.rotationY(rudder);
        }

        WarshipEntity.Mount[] mounts = ship.mounts();
        for (int i = 0; i < mounts.length; i++) {
            WarshipEntity.Mount m = mounts[i];
            float train = ship.getMountYaw(i, partialTicks) - m.restYaw();
            if (m.parent() >= 0) {                     // rides on a turret: undo the turret's own train
                train -= ship.getMountYaw(m.parent(), partialTicks) - mounts[m.parent()].restYaw();
            }
            BoneState mount = instance.getBone(m.yawBone());
            if (mount != null) mount.rotation.rotationY((float) Math.toRadians(-train));
            if (m.pitchBone() == null) continue;
            BoneState guns = instance.getBone(m.pitchBone());
            if (guns == null) continue;
            // elevation about the mount's own trunnion axis (across its rest facing)
            double r = Math.toRadians(m.restYaw());
            guns.rotation.rotationAxis((float) Math.toRadians(ship.getMountElev(i, partialTicks)),
                    (float) Math.cos(r), 0f, (float) Math.sin(r));
            recoil(instance, ship, i, m, r, partialTicks);
        }

        // the directors train with the main battery: forward with No.2 turret, aft with No.3
        trainWith(instance, "move_director", ship, 1, partialTicks);
        trainWith(instance, "move_directorAft", ship, 2, partialTicks);
    }

    private static void recoil(VehicleModelInstance instance, YamatoEntity ship, int i, WarshipEntity.Mount m,
                               double r, float pt) {
        float dist;
        String prefix;
        if (m.weapon().equals("Main")) {
            dist = RECOIL_MAIN;
            prefix = m.yawBone().substring("move_".length()) + "Tube";        // turret1Tube
        } else if (m.weapon().equals("Secondary")) {
            dist = RECOIL_SECONDARY;
            prefix = m.yawBone().substring("move_".length()) + "Tube";        // sec1Tube
        } else {
            return;
        }
        String[] tags = {"L", "C", "R"};
        for (int b = 0; b < m.barrels().length && b < tags.length; b++) {
            BoneState tube = instance.getBone(prefix + tags[b]);
            if (tube == null) continue;
            float k = ship.getRecoil(i, b, pt) * dist * PX;
            // back along the barrel (the barrels point along the rest facing in the model)
            tube.x = (float) (-Math.sin(r)) * k;
            tube.z = (float) Math.cos(r) * k;
        }
    }

    private static void trainWith(VehicleModelInstance instance, String bone, YamatoEntity ship, int mount, float pt) {
        BoneState b = instance.getBone(bone);
        if (b == null) return;
        WarshipEntity.Mount m = ship.mounts()[mount];
        b.rotation.rotationY((float) Math.toRadians(-(ship.getMountYaw(mount, pt) - m.restYaw())));
    }
}
