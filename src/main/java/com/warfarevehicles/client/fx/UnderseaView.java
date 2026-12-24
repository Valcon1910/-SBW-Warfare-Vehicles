package com.warfarevehicles.client.fx;

import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.pipeline.TextureTarget;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.BufferUploader;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.client.cloak.ShaderPacks;
import com.warfarevehicles.entity.VirginiaEntity;
import net.minecraft.client.GraphicsStatus;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.level.material.FogType;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterShadersEvent;
import net.minecraftforge.client.event.RenderBlockScreenEffectEvent;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL30;

import java.io.IOException;

/**
 * What the crew of a submarine see of the sea: while their camera is under water a full-screen
 * shader (undersea) replaces the game's flat blue fog, and water runs off the lens when the camera
 * breaks the surface. With a shader pack on, the pack draws the water and only the wash is added.
 */
@Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, value = Dist.CLIENT)
public final class UnderseaView {

    /** Ticks the water takes to run off the lens. */
    private static final int WASH_TICKS = 34;
    /** How far one sees near the surface by day and in the deep (blocks). */
    private static final float REACH_SHALLOW = 170f, REACH_DEEP = 105f;

    private static ShaderInstance shader;
    private static RenderTarget canvas;
    private static boolean wasUnder;
    private static int wash;
    /** The camera's rotation this frame. */
    private static final Matrix4f VIEW = new Matrix4f();

    private UnderseaView() {
    }

    @Nullable
    private static VirginiaEntity boat() {
        Minecraft mc = Minecraft.getInstance();
        return mc.player != null && mc.player.getVehicle() instanceof VirginiaEntity v ? v : null;
    }

    private static boolean cameraUnder() {
        return Minecraft.getInstance().gameRenderer.getMainCamera().getFluidInCamera() == FogType.WATER;
    }

    /** The shader draws the water this frame (so the game's own fog has to get out of its way). */
    private static boolean drawsSea() {
        return shader != null && boat() != null && cameraUnder() && !ShaderPacks.inUse();
    }

    @SubscribeEvent
    public static void onTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        if (Minecraft.getInstance().isPaused()) return;
        if (wash > 0) wash--;
        if (boat() == null) {
            wash = 0;
            wasUnder = false;
            return;
        }
        boolean under = cameraUnder();
        if (wasUnder && !under) wash = WASH_TICKS;
        wasUnder = under;
    }

    @SubscribeEvent
    public static void onFog(ViewportEvent.RenderFog event) {
        if (!drawsSea()) return;
        event.setNearPlaneDistance(1.0e5f);
        event.setFarPlaneDistance(2.0e5f);
        event.setCanceled(true);                                 // applies the distances
    }

    /** The crew sit dry inside the hull: no water tint over their eyes. */
    @SubscribeEvent
    public static void onEyesInWater(RenderBlockScreenEffectEvent event) {
        if (event.getOverlayType() == RenderBlockScreenEffectEvent.OverlayType.WATER && boat() != null) event.setCanceled(true);
    }

    /** After the cloaked vehicles, which are part of the scene. */
    @SubscribeEvent(priority = EventPriority.LOW)
    public static void onRenderStage(RenderLevelStageEvent event) {
        // Forge's last stage comes with the projection's pose stack, not the camera's
        if (event.getStage() == RenderLevelStageEvent.Stage.AFTER_SKY) VIEW.set(event.getPoseStack().last().pose());
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_LEVEL || shader == null) return;
        VirginiaEntity boat = boat();
        if (boat == null) return;
        boolean sea = drawsSea();
        if (!sea && wash == 0) return;

        Minecraft mc = Minecraft.getInstance();
        float pt = event.getPartialTick();
        Vec3 cam = event.getCamera().getPosition();
        float over = (float) Math.max(0.1, boat.getY() + boat.getDepth() - cam.y);
        // sunlight bends towards the vertical as it enters the water
        float sun = mc.level.getSunAngle(pt), slant = (float) -Math.sin(sun) / 1.33f;
        float height = Mth.sqrt(1f - slant * slant);
        float day = Mth.clamp((mc.level.getSkyDarken(pt) - 0.2f) / 0.8f, 0f, 1f);
        float reach = Mth.lerp((float) Math.exp(-over * 0.03), REACH_DEEP, REACH_SHALLOW);

        shader.safeGetUniform("InvViewProj").set(new Matrix4f(event.getProjectionMatrix()).mul(VIEW).invert());
        shader.safeGetUniform("CamPos").set((float) Mth.positiveModulo(cam.x, 1024), (float) cam.y, (float) Mth.positiveModulo(cam.z, 1024));
        shader.safeGetUniform("SunDir").set(slant, height, 0f);
        shader.safeGetUniform("Seconds").set((mc.level.getGameTime() % 72000 + pt) / 20f);
        shader.safeGetUniform("Under").set(sea ? 1f : 0f);
        shader.safeGetUniform("Surface").set(over);
        shader.safeGetUniform("Day").set(day);
        shader.safeGetUniform("Reach").set(Math.min(reach, mc.options.getEffectiveRenderDistance() * 16f));
        shader.safeGetUniform("Wash").set(Math.max(0f, wash - pt) / WASH_TICKS);
        shader.safeGetUniform("Shafts").set(mc.options.graphicsMode().get() == GraphicsStatus.FAST ? 0f : 1f);
        draw(mc.getMainRenderTarget());
    }

    /** Runs the shader from the screen into {@link #canvas}, and copies the result back. */
    private static void draw(RenderTarget main) {
        if (canvas == null) canvas = new TextureTarget(main.width, main.height, false, Minecraft.ON_OSX);
        else if (canvas.width != main.width || canvas.height != main.height) canvas.resize(main.width, main.height, Minecraft.ON_OSX);
        canvas.bindWrite(true);
        RenderSystem.disableDepthTest();
        RenderSystem.depthMask(false);
        RenderSystem.disableBlend();
        RenderSystem.disableCull();
        RenderSystem.setShader(() -> shader);
        RenderSystem.setShaderTexture(0, main.getColorTextureId());
        RenderSystem.setShaderTexture(1, main.getDepthTextureId());
        BufferBuilder b = Tesselator.getInstance().getBuilder();
        b.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION);
        b.vertex(-1, -1, 0).endVertex();
        b.vertex(1, -1, 0).endVertex();
        b.vertex(1, 1, 0).endVertex();
        b.vertex(-1, 1, 0).endVertex();
        BufferUploader.drawWithShader(b.end());
        GlStateManager._glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, canvas.frameBufferId);
        GlStateManager._glBindFramebuffer(GL30.GL_DRAW_FRAMEBUFFER, main.frameBufferId);
        GlStateManager._glBlitFrameBuffer(0, 0, main.width, main.height, 0, 0, main.width, main.height,
                GL11.GL_COLOR_BUFFER_BIT, GL11.GL_NEAREST);
        main.bindWrite(true);
        RenderSystem.enableCull();
        RenderSystem.depthMask(true);
        RenderSystem.enableDepthTest();
    }

    @Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static final class Shaders {
        @SubscribeEvent
        public static void register(RegisterShadersEvent event) throws IOException {
            event.registerShader(new ShaderInstance(event.getResourceProvider(),
                    new ResourceLocation(WarfareVehicles.MODID, "undersea"), DefaultVertexFormat.POSITION), s -> shader = s);
        }
    }
}
