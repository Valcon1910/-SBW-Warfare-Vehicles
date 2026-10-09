package com.warfarevehicles.client.rotorblur;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneDefinition;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.warfarevehicles.WarfareVehicles;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.GsonHelper;
import net.minecraft.util.Mth;
import net.minecraft.util.profiling.ProfilerFiller;
import net.minecraft.world.entity.EntityType;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Rotor blur for any helicopter rendered by SBW's Bedrock vehicle renderer.
 *
 * <p>As rotor speed rises, a translucent disc fades in over each configured rotor and,
 * optionally, the blade bones are hidden. Rotors are described per vehicle by a client
 * resource {@code assets/<namespace>/rotor_blur/<entity path>.json}, so it works for SBW's
 * own helicopters and for other addons without code:
 *
 * <pre>{@code
 * { "rotors": [ { "bone": "move_propeller", "axis": "y", "radius": 95.2,
 *                 "offset": [0, 2.1, 0], "inner": 9, "hide": ["move_blades"] } ] }
 * }</pre>
 *
 * {@code radius}, {@code offset} and {@code inner} are in model pixels (Blockbench units),
 * relative to the bone's pivot; {@code axis} is the bone's spin axis ("x", "y" or "z").
 * Optional: {@code start}/{@code full} rotor speeds (0..1) where the blur begins/is complete,
 * {@code alpha} disc opacity, {@code hideAt} speed fraction above which {@code hide} bones vanish.
 */
public final class RotorBlur extends SimpleJsonResourceReloadListener {

    private static final Logger LOGGER = LoggerFactory.getLogger("RotorBlur");
    private static final ResourceLocation DISC = new ResourceLocation(WarfareVehicles.MODID, "textures/misc/rotor_blur.png");
    private static final int SEGMENTS = 48;

    public static final RotorBlur INSTANCE = new RotorBlur();

    private Map<ResourceLocation, List<Rotor>> rotors = Map.of();

    private RotorBlur() {
        super(new Gson(), "rotor_blur");
    }

    record Rotor(String bone, char axis, float radius, float inner, float ox, float oy, float oz,
                 float start, float full, float alpha, float hideAt, List<String> hide) {
    }

    @Override
    protected void apply(Map<ResourceLocation, JsonElement> files, ResourceManager manager, ProfilerFiller profiler) {
        Map<ResourceLocation, List<Rotor>> loaded = new HashMap<>();
        files.forEach((id, json) -> {
            try {
                List<Rotor> list = new ArrayList<>();
                for (JsonElement e : GsonHelper.getAsJsonArray(json.getAsJsonObject(), "rotors")) {
                    list.add(parse(e.getAsJsonObject()));
                }
                loaded.put(id, List.copyOf(list));
            } catch (Exception ex) {
                LOGGER.error("Invalid rotor blur definition {}", id, ex);
            }
        });
        rotors = loaded;
        LOGGER.info("Loaded rotor blur for {} vehicle(s)", loaded.size());
    }

    private static Rotor parse(JsonObject o) {
        float radius = GsonHelper.getAsFloat(o, "radius");
        float[] off = {0, 0, 0};
        if (o.has("offset")) {
            var arr = GsonHelper.getAsJsonArray(o, "offset");
            for (int i = 0; i < 3; i++) off[i] = arr.get(i).getAsFloat();
        }
        List<String> hide = new ArrayList<>();
        if (o.has("hide")) GsonHelper.getAsJsonArray(o, "hide").forEach(e -> hide.add(e.getAsString()));
        String axis = GsonHelper.getAsString(o, "axis", "y");
        return new Rotor(GsonHelper.getAsString(o, "bone"), axis.isEmpty() ? 'y' : axis.charAt(0), radius,
                GsonHelper.getAsFloat(o, "inner", radius * 0.1f), off[0], off[1], off[2],
                GsonHelper.getAsFloat(o, "start", 0.08f), GsonHelper.getAsFloat(o, "full", 0.30f),
                GsonHelper.getAsFloat(o, "alpha", 0.85f), GsonHelper.getAsFloat(o, "hideAt", 0.6f), List.copyOf(hide));
    }

    private List<Rotor> rotorsFor(VehicleEntity vehicle) {
        if (rotors.isEmpty()) return List.of();
        return rotors.getOrDefault(EntityType.getKey(vehicle.getType()), List.of());
    }

    private static float blur(VehicleEntity vehicle, Rotor rotor) {
        float speed = Math.abs(vehicle.getSynchedPropellerRot());
        float t = Mth.clamp((speed - rotor.start) / Math.max(0.01f, rotor.full - rotor.start), 0f, 1f);
        return t * t * (3 - 2 * t);
    }

    /** Hides blade bones once the disc has mostly taken over. Called after SBW's part transforms. */
    public static void applyVisibility(VehicleEntity vehicle, VehicleModelInstance instance) {
        if (vehicle.isWreck()) return;
        for (Rotor rotor : INSTANCE.rotorsFor(vehicle)) {
            if (rotor.hide.isEmpty()) continue;
            boolean hidden = blur(vehicle, rotor) >= rotor.hideAt;
            for (String name : rotor.hide) {
                BoneState bone = instance.getBone(name);
                if (bone != null) bone.visible = !hidden;
            }
        }
    }

    /** Draws the blur discs in the vehicle's model space (pose stack as SBW leaves it before the emissive pass). */
    public static void renderDiscs(VehicleEntity vehicle, VehicleModelInstance instance, float partialTick,
                                   PoseStack poseStack, MultiBufferSource buffer, int packedLight) {
        if (vehicle.isWreck()) return;
        List<Rotor> list = INSTANCE.rotorsFor(vehicle);
        if (list.isEmpty()) return;
        float spin = Mth.lerp(partialTick, vehicle.getPropellerRotO(), vehicle.getPropellerRot());
        VertexConsumer vc = null;
        for (Rotor rotor : list) {
            float a = blur(vehicle, rotor) * rotor.alpha;
            if (a <= 0.01f) continue;
            BoneState bone = instance.getBone(rotor.bone);
            if (bone == null || !bone.visible) continue;
            if (vc == null) vc = buffer.getBuffer(RenderType.entityTranslucent(DISC));

            poseStack.pushPose();
            poseStack.mulPoseMatrix(bone.getGlobalTransform(instance));
            BoneDefinition def = bone.definition();
            poseStack.translate(def.pivotX(), def.pivotY(), def.pivotZ());
            // model pixels -> runtime units; SimpleBedrockModel mirrors X at load
            poseStack.translate(-rotor.ox / 16f, rotor.oy / 16f, rotor.oz / 16f);
            drawDisc(vc, poseStack, rotor, spin * 0.12f, a, packedLight);
            poseStack.popPose();
        }
    }

    private static void drawDisc(VertexConsumer vc, PoseStack poseStack, Rotor rotor, float turn, float alpha, int light) {
        Matrix4f pose = poseStack.last().pose();
        Matrix3f normal = poseStack.last().normal();
        float r = rotor.radius / 16f;
        float ri = rotor.inner / 16f;
        int al = (int) (Mth.clamp(alpha, 0f, 1f) * 255);
        for (int i = 0; i < SEGMENTS; i++) {
            float a0 = turn + Mth.TWO_PI * i / SEGMENTS;
            float a1 = turn + Mth.TWO_PI * (i + 1) / SEGMENTS;
            float[][] q = {point(rotor.axis, ri, a0), point(rotor.axis, r, a0), point(rotor.axis, r, a1), point(rotor.axis, ri, a1)};
            float[][] uv = {uv(ri / r, a0 - turn), uv(1f, a0 - turn), uv(1f, a1 - turn), uv(ri / r, a1 - turn)};
            float[] n = axisVector(rotor.axis);
            for (int k = 0; k < 4; k++) {
                vc.vertex(pose, q[k][0], q[k][1], q[k][2]).color(255, 255, 255, al).uv(uv[k][0], uv[k][1])
                        .overlayCoords(OverlayTexture.NO_OVERLAY).uv2(light).normal(normal, n[0], n[1], n[2]).endVertex();
            }
        }
    }

    private static float[] point(char axis, float radius, float angle) {
        float c = Mth.cos(angle) * radius, s = Mth.sin(angle) * radius;
        return switch (axis) {
            case 'x' -> new float[]{0, c, s};
            case 'z' -> new float[]{c, s, 0};
            default -> new float[]{c, 0, s};
        };
    }

    private static float[] axisVector(char axis) {
        return switch (axis) {
            case 'x' -> new float[]{1, 0, 0};
            case 'z' -> new float[]{0, 0, 1};
            default -> new float[]{0, 1, 0};
        };
    }

    /** Polar UV into the disc texture: centre (0.5, 0.5), rim at radius 0.5. */
    private static float[] uv(float radiusFraction, float angle) {
        return new float[]{0.5f + 0.5f * radiusFraction * Mth.cos(angle), 0.5f + 0.5f * radiusFraction * Mth.sin(angle)};
    }
}
