package com.warfarevehicles.client.cloak;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.pipeline.TextureTarget;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.BufferUploader;
import com.mojang.blaze3d.vertex.ByteBufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.MeshData;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.client.glass.TriangleAsQuads;
import com.warfarevehicles.entity.StealthSystem;
import com.warfarevehicles.entity.Stealthy;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.neoforge.client.event.RegisterShadersEvent;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;
import net.neoforged.neoforge.client.event.RenderLivingEvent;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import org.joml.Matrix4f;
import org.joml.Matrix4fStack;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL30;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

/**
 * Draws a cloaked vehicle: not at all from afar, up close as a shimmer that bends and blurs what is
 * behind it. The vehicle's own renderer runs as usual but into a buffer ({@link #begin}); once the
 * whole world is on screen the shape is drawn over it with a shader that samples a copy of the
 * screen, so water, clouds and other vehicles show through it (and shader packs, which have done
 * their work by then, don't get in the way). The same shader dissolves the hull while the cloak
 * comes on or off and lets it flicker through when a damaged cloak glitches.
 */
@EventBusSubscriber(modid = WarfareVehicles.MODID, value = Dist.CLIENT)
public final class CloakRenderer {

    /** The crew see their own cloaked vehicle at least this clearly from outside. */
    private static final float CREW_HINT = 0.75f;

    private static ShaderInstance shader;
    private static RenderTarget screenCopy;

    private record Shape(MeshData mesh, Matrix4f modelView, ResourceLocation texture,
                         float fade, float glitch, float hint, float near, float far) {}

    /** Shapes to draw over this frame, and the buffers they are built in (one per cloaked vehicle, reused). */
    private static final List<Shape> SHAPES = new ArrayList<>();
    private static final List<ByteBufferBuilder> BUFFERS = new ArrayList<>();
    private static Capture capturing;

    private CloakRenderer() {
    }

    // ── Called by the vehicles' renderers ───────────────────────────────────

    /** Some of the cloak shows on ``vehicle`` this frame, so it must be drawn through {@link #begin}. */
    public static boolean applies(VehicleEntity vehicle, float partialTick) {
        StealthSystem s = ((Stealthy) vehicle).stealth();
        return s.fade(partialTick) > 0 && !vehicle.isWreck() && !crewView(vehicle);
    }

    /** True when nothing of it shows at all: too far away for the shimmer. ``near`` / ``far``: where the shimmer starts to fade / is gone. */
    public static boolean unseen(VehicleEntity vehicle, float partialTick, float far) {
        if (ShaderPacks.shadowPass()) return true;                       // it casts no shadow
        StealthSystem s = ((Stealthy) vehicle).stealth();
        if (s.fade(partialTick) < 1f || s.glitching() || aboard(vehicle)) return false;
        Vec3 eye = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
        return vehicle.getBoundingBox().inflate(far).contains(eye) == false;
    }

    /** Hand this to the vehicle's renderer in place of the real buffers, then call {@link #end}. */
    public static MultiBufferSource begin(MultiBufferSource real) {
        while (BUFFERS.size() <= SHAPES.size()) BUFFERS.add(new ByteBufferBuilder(1 << 18));
        BufferBuilder builder = new BufferBuilder(BUFFERS.get(SHAPES.size()), VertexFormat.Mode.QUADS, DefaultVertexFormat.NEW_ENTITY);
        capturing = new Capture(real, builder);
        return capturing;
    }

    public static void end(VehicleEntity vehicle, ResourceLocation texture, float partialTick, float near, float far) {
        capturing.finish();
        MeshData mesh = capturing.builder.build();
        capturing = null;
        if (mesh == null) return;
        StealthSystem s = ((Stealthy) vehicle).stealth();
        SHAPES.add(new Shape(mesh, new Matrix4f(RenderSystem.getModelViewMatrix()), texture, s.fade(partialTick),
                s.glitching() ? 0.45f + 0.55f * s.damage() : 0f, aboard(vehicle) ? CREW_HINT : 0f, near, far));
    }

    /** The vehicle's renderer is drawing into the cloak's buffer. */
    public static boolean isCapturing() {
        return capturing != null;
    }

    private static boolean aboard(Entity vehicle) {
        Minecraft mc = Minecraft.getInstance();
        return mc.player != null && mc.player.getVehicle() == vehicle;
    }

    /** Looking out from inside: the crew see their cockpit as usual. */
    private static boolean crewView(Entity vehicle) {
        return aboard(vehicle) && Minecraft.getInstance().options.getCameraType().isFirstPerson();
    }

    /** Collects the hull (the first quad and the first triangle type asked for); anything else, such as a muzzle flash, is drawn as usual. */
    private static final class Capture implements MultiBufferSource {
        private final MultiBufferSource real;
        private final BufferBuilder builder;
        private RenderType quads, triangles;
        private TriangleAsQuads open;

        private Capture(MultiBufferSource real, BufferBuilder builder) {
            this.real = real;
            this.builder = builder;
        }

        private void finish() {
            if (open != null) open.finish();
            open = null;
        }

        @Override
        public VertexConsumer getBuffer(RenderType type) {
            finish();
            if (type.format() == DefaultVertexFormat.NEW_ENTITY) {
                if (type.mode() == VertexFormat.Mode.QUADS) {
                    if (quads == null) quads = type;
                    if (quads == type) return builder;
                } else if (type.mode() == VertexFormat.Mode.TRIANGLES) {
                    if (triangles == null) triangles = type;
                    if (triangles == type) return open = new TriangleAsQuads(builder);
                }
            }
            return type == RenderType.waterMask() ? Nothing.INSTANCE : real.getBuffer(type);
        }
    }

    // ── Drawing ─────────────────────────────────────────────────────────────

    @SubscribeEvent
    public static void onRenderStage(RenderLevelStageEvent event) {
        if (event.getStage() == RenderLevelStageEvent.Stage.AFTER_SKY) discard();      // left over from a frame cut short
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_LEVEL || SHAPES.isEmpty()) return;
        if (shader == null) {
            discard();
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        RenderSystem.enableDepthTest();
        RenderSystem.depthFunc(GL11.GL_LEQUAL);
        RenderSystem.depthMask(true);
        RenderSystem.disableBlend();
        RenderSystem.disableCull();
        mc.gameRenderer.lightTexture().turnOnLightLayer();
        for (Shape shape : SHAPES) {
            copyScreen(mc.getMainRenderTarget());
            RenderSystem.setShader(() -> shader);
            RenderSystem.setShaderTexture(0, shape.texture());
            RenderSystem.setShaderTexture(1, screenCopy.getColorTextureId());
            shader.safeGetUniform("Fade").set(shape.fade());
            shader.safeGetUniform("Glitch").set(shape.glitch());
            shader.safeGetUniform("Hint").set(shape.hint());
            shader.safeGetUniform("HintRange").set(shape.near(), shape.far());
            draw(shape);
        }
        SHAPES.clear();
        mc.gameRenderer.lightTexture().turnOffLightLayer();
        RenderSystem.enableCull();
    }

    // ── MC 1.21.1 ──
    private static void draw(Shape shape) {
        Matrix4fStack view = RenderSystem.getModelViewStack();
        view.pushMatrix();
        view.set(shape.modelView());
        RenderSystem.applyModelViewMatrix();
        BufferUploader.drawWithShader(shape.mesh());
        view.popMatrix();
        RenderSystem.applyModelViewMatrix();
    }

    private static void discard() {
        for (Shape shape : SHAPES) shape.mesh().close();
        SHAPES.clear();
    }
    // ──

    private static void copyScreen(RenderTarget main) {
        if (screenCopy == null) {
            screenCopy = new TextureTarget(main.width, main.height, false, Minecraft.ON_OSX);
            screenCopy.setFilterMode(GL11.GL_LINEAR);
        } else if (screenCopy.width != main.width || screenCopy.height != main.height) {
            screenCopy.resize(main.width, main.height, Minecraft.ON_OSX);
            screenCopy.setFilterMode(GL11.GL_LINEAR);
        }
        GlStateManager._glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, main.frameBufferId);
        GlStateManager._glBindFramebuffer(GL30.GL_DRAW_FRAMEBUFFER, screenCopy.frameBufferId);
        GlStateManager._glBlitFrameBuffer(0, 0, main.width, main.height, 0, 0, main.width, main.height,
                GL11.GL_COLOR_BUFFER_BIT, GL11.GL_NEAREST);
        main.bindWrite(false);
    }

    /** A cloaked vehicle's crew are hidden with it. */
    @SubscribeEvent
    public static void onRenderLiving(RenderLivingEvent.Pre<?, ?> event) {
        Entity vehicle = event.getEntity().getVehicle();
        if (vehicle instanceof Stealthy s && s.isStealthActive() && s.stealth().fade(event.getPartialTick()) > 0.5f
                && !crewView(vehicle)) {
            event.setCanceled(true);
        }
    }

    @EventBusSubscriber(modid = WarfareVehicles.MODID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static final class Shaders {
        @SubscribeEvent
        public static void register(RegisterShadersEvent event) throws IOException {
            event.registerShader(new ShaderInstance(event.getResourceProvider(),
                    ResourceLocation.fromNamespaceAndPath(WarfareVehicles.MODID, "cloak"), DefaultVertexFormat.NEW_ENTITY), s -> shader = s);
        }
    }
}
