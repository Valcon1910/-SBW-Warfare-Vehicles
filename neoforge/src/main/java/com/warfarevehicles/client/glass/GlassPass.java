package com.warfarevehicles.client.glass;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.data.vehicle_skin.SkinInfo;
import com.atsuishio.superbwarfare.data.vehicle_skin.VehicleSkin;
import com.atsuishio.superbwarfare.entity.vehicle.VehicleModelEntry;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.minecraft.Util;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;

import java.util.Locale;
import java.util.Map;
import java.util.WeakHashMap;
import com.warfarevehicles.entity.RAH66Entity;
import java.util.function.Function;

/**
 * See-through glass for vehicles drawn by SBW's Bedrock vehicle renderer.
 *
 * <p>SBW draws a vehicle's cubes (translucent type) before its polygon meshes (cutout), so
 * glass in the main pass would hide everything behind it that is drawn later, such as a
 * cockpit. Bones whose name ends in {@code glass} (any case) and that SBW keeps as separate
 * bones (for example {@code move_canopyGlass}) are therefore taken out of the main pass and
 * drawn afterwards, blended and without writing depth, so the cockpit and any passengers
 * show through them. Their texture's alpha sets how clear the glass is.
 */
public final class GlassPass {

    /** Layers of glass drawn over each other for the RAH-66's frosted stealth canopy. */
    private static final int FROST_LAYERS = 20;

    private static final Map<VehicleModelInstance, int[]> GLASS_BONES = new WeakHashMap<>();

    /** Bones hidden for the main pass this frame, with their own visibility before hiding. */
    private static VehicleModelInstance pendingInstance;
    private static int[] pending = new int[0];
    private static int pendingCount;

    private GlassPass() {
    }

    private static int[] glassBones(VehicleModelInstance instance) {
        return GLASS_BONES.computeIfAbsent(instance, inst -> {
            BoneState[] bones = inst.getBoneIndexes();
            return java.util.Arrays.stream(bones)
                    .filter(b -> b != null && b.name().toLowerCase(Locale.ROOT).endsWith("glass"))
                    .mapToInt(BoneState::index)
                    .toArray();
        });
    }

    /** Called after SBW's part transforms: hides glass bones from the main pass. */
    public static void hideForMainPass(VehicleModelInstance instance) {
        int[] glass = glassBones(instance);
        pendingInstance = null;
        pendingCount = 0;
        if (glass.length == 0) return;
        if (pending.length < glass.length) pending = new int[glass.length];
        for (int index : glass) {
            BoneState bone = instance.getBone(index);
            if (bone.visible) {
                bone.visible = false;
                pending[pendingCount++] = index;
            }
        }
        pendingInstance = instance;
    }

    /** Called after the main pass: draws the glass bones hidden by {@link #hideForMainPass}. */
    public static void render(VehicleEntity vehicle, VehicleModelInstance instance, VehicleModelEntry entry,
                              PoseStack poseStack, MultiBufferSource buffer, int packedLight) {
        if (pendingInstance != instance || pendingCount == 0) return;
        pendingInstance = null;
        ResourceLocation texture = texture(vehicle, entry);
        if (texture == null) return;
        RenderType quads = GlassRenderTypes.QUADS.apply(texture);
        for (int i = 0; i < pendingCount; i++) {
            int index = pending[i];
            if (!ancestorsVisible(instance, index)) continue;
            BoneState bone = instance.getBone(index);
            bone.visible = true;
            // RAH-66 in stealth: the canopy goes frosted / near-opaque (stacked tinted layers;
            // the glass alpha compounds), so the crew can't be seen through it
            // (the crew, looking out from inside in first person, still see through it)
            boolean frosted = vehicle instanceof RAH66Entity rah && rah.isStealthActive() && !viewedFromInside(vehicle);
            int layers = frosted ? FROST_LAYERS : 1;
            float tint = frosted ? 0.62f : 1f;
            for (int l = 0; l < layers; l++) {
                // quads as they are, triangles as degenerate quads in the same buffer (see TriangleAsQuads)
                instance.renderSingleBonePass(poseStack, index, buffer.getBuffer(quads), packedLight,
                        OverlayTexture.NO_OVERLAY, tint, tint, tint * 0.95f, 1f, true, false);
                TriangleAsQuads tri = new TriangleAsQuads(buffer.getBuffer(quads));
                instance.renderSingleBonePass(poseStack, index, tri, packedLight,
                        OverlayTexture.NO_OVERLAY, tint, tint, tint * 0.95f, 1f, false, false);
                tri.finish();
            }
            bone.visible = false;              // keep it out of the emissive pass
        }
    }

    private static boolean viewedFromInside(VehicleEntity vehicle) {
        net.minecraft.client.Minecraft mc = net.minecraft.client.Minecraft.getInstance();
        return mc.player != null && mc.player.getVehicle() == vehicle && mc.options.getCameraType().isFirstPerson();
    }

    private static boolean ancestorsVisible(VehicleModelInstance instance, int index) {
        for (int p = instance.getBone(index).parentIndex(); p >= 0; p = instance.getBone(p).parentIndex()) {
            if (!instance.getBone(p).visible) return false;
        }
        return true;
    }

    private static ResourceLocation texture(VehicleEntity vehicle, VehicleModelEntry entry) {
        if (entry == null) return null;
        if (!entry.isLOD()) {
            SkinInfo skin = VehicleSkin.getSkin(vehicle);
            if (skin != null) {
                ResourceLocation skinTexture = ResourceLocation.tryParse(skin.getTexture());
                if (skinTexture != null) return skinTexture;
            }
        }
        return entry.getTexture();
    }

    /** Entity-translucent states (lit, blended, double-sided) that leave the depth buffer alone. */
    private static final class GlassRenderTypes extends RenderType {
        private GlassRenderTypes() {
            super("warfare_vehicles_glass_dummy", DefaultVertexFormat.POSITION, VertexFormat.Mode.QUADS, 256,
                    false, false, () -> {}, () -> {});
        }

        private static RenderType create(String name, VertexFormat.Mode mode, ResourceLocation texture) {
            CompositeState state = CompositeState.builder()
                    .setShaderState(RENDERTYPE_ENTITY_TRANSLUCENT_SHADER)
                    .setTextureState(new TextureStateShard(texture, false, false))
                    .setTransparencyState(TRANSLUCENT_TRANSPARENCY)
                    .setCullState(NO_CULL)
                    .setLightmapState(LIGHTMAP)
                    .setOverlayState(OVERLAY)
                    .setWriteMaskState(COLOR_WRITE)
                    .createCompositeState(false);
            return RenderType.create(name, DefaultVertexFormat.NEW_ENTITY, mode, 256, true, true, state);
        }

        static final Function<ResourceLocation, RenderType> QUADS = Util.memoize(
                t -> create("warfare_vehicles:vehicle_glass_quads", VertexFormat.Mode.QUADS, t));
    }
}
