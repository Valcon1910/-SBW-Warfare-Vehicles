package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.client.Minecraft;
import com.warfarevehicles.client.cloak.CloakRenderer;
import com.warfarevehicles.client.cockpit.CockpitDisplays;
import com.warfarevehicles.client.glass.GlassPass;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import org.joml.Quaternionf;
import com.warfarevehicles.client.animation.RAH66AnimationInstance;

/**
 * Renders the RAH-66 through SBW's Bedrock vehicle pipeline. The model, texture and
 * animation file come from {@code assets/warfare_vehicles/sbw/vehicles/rah_66.json};
 * this class only drives the parts SBW doesn't move on its own (same pattern as
 * SBW's Mi-28 renderer).
 */
public class RAH66Renderer extends BasicVehicleRenderer {

    public RAH66Renderer(EntityRendererProvider.Context context) {
        super(context);
    }

    /** Distances (blocks) at which the cloak's shimmer starts to fade and is gone. */
    private static final float SHIMMER_NEAR = 10f, SHIMMER_FAR = 36f;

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
        if (CloakRenderer.isCapturing()) return;
        super.renderEmissive(entity, instance, yaw, partialTick, poseStack, buffer, packedLight);
        if (entity instanceof RAH66Entity rah66) CockpitDisplays.render(rah66, poseStack, buffer, partialTick);
    }

    @Override
    public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance instance, PoseStack poseStack,
                                         float entityYaw, float partialTicks) {
        super.transformCustomModelPart(entity, instance, poseStack, entityYaw, partialTicks);

        // Optional fits, toggled per helicopter (NBT MastRadar / NoEfams)
        if (entity instanceof RAH66Entity rah66) {
            setVisible(instance, "move_mastRadar", rah66.hasMastRadar());
            setVisible(instance, "move_efams", rah66.hasEfams());
        }
        if (entity.isWreck()) return;

        // The gunner's camera sits at the turret under the nose: keep the gun and sensor turret
        // from filling the screen while that player looks through it in first person
        Minecraft mc = Minecraft.getInstance();
        boolean gunnerView = mc.player != null && mc.options.getCameraType().isFirstPerson()
                && mc.player.getVehicle() == entity && entity.getSeatIndex(mc.player) == 1;
        setVisible(instance, "turret", !gunnerView);
        setVisible(instance, "move_flirPitch", !gunnerView);

        // Bay Hellfires: SBW launches position (ammo - 1) first, so missile i is still on its rail
        // while i < ammo; spent ones reappear when the weapon is reloaded.
        int hellfires = entity.getAmmoCount(RAH66Entity.HELLFIRE_WEAPON);
        for (int i = 0; i < RAH66Entity.BAY_HELLFIRES; i++) {
            setVisible(instance, "move_hellfire" + i, i < hellfires);
        }
        int stingers = entity.getAmmoCount(RAH66Entity.STINGER_WEAPON);
        for (int i = 0; i < RAH66Entity.WING_STINGERS; i++) {
            setVisible(instance, "move_stinger" + i, i < stingers && entity instanceof RAH66Entity r && r.hasEfams());
        }

        // While the XM301 swings aft into its fairing it stops following the gunner's aim
        if (entity.getAnimationInstance() instanceof RAH66AnimationInstance anim) {
            float stowed = Mth.clamp(anim.gunStowed() * 3f, 0f, 1f);
            if (stowed > 0f) {
                straighten(instance.getBone("turret"), stowed);
                straighten(instance.getBone("barrel"), stowed);
            }
            moveControls(instance, anim, partialTicks);
        }

        float rotor = Mth.lerp(partialTicks, entity.getPropellerRotO(), entity.getPropellerRot());

        // Main rotor turns counter-clockwise seen from above (US convention); blades are
        // modelled with their leading edge for this direction.
        BoneState mainRotor = instance.getBone("move_propeller");
        if (mainRotor != null) mainRotor.rotation.rotateY(rotor);

        // Fan-in-fin: fan axis is lateral; the fan runs ~4.5x main-rotor speed.
        BoneState fan = instance.getBone("move_tailPropeller");
        if (fan != null) fan.rotation.rotateX(4.5f * rotor);
    }

    /** Both stations' controls are linked, as on the real aircraft. */
    private static void moveControls(VehicleModelInstance instance, RAH66AnimationInstance anim, float partialTick) {
        float roll = anim.control(0, partialTick), pitch = anim.control(1, partialTick);
        float collective = anim.control(2, partialTick), pedals = anim.control(3, partialTick);
        for (String station : STATIONS) {
            BoneState stick = instance.getBone("move_stick" + station);
            if (stick != null) stick.rotation.rotateZ(-0.22f * roll).rotateX(-0.22f * pitch);
            BoneState lever = instance.getBone("move_collective" + station);
            if (lever != null) lever.rotation.rotateX(0.30f * collective - 0.12f);
            BoneState left = instance.getBone("move_pedalL" + station), right = instance.getBone("move_pedalR" + station);
            if (left != null) left.rotation.rotateX(-0.14f * pedals);
            if (right != null) right.rotation.rotateX(0.14f * pedals);
        }
    }

    private static final String[] STATIONS = {"Pilot", "Gunner"};

    private static void straighten(BoneState bone, float amount) {
        if (bone != null) bone.rotation.slerp(new Quaternionf(), amount);
    }

    private static void setVisible(VehicleModelInstance instance, String bone, boolean visible) {
        BoneState state = instance.getBone(bone);
        if (state != null) state.visible = visible;
    }
}
