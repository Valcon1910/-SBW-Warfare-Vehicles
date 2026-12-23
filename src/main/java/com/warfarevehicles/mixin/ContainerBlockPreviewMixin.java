package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.block.ContainerBlock;
import com.atsuishio.superbwarfare.block.entity.ContainerBlockEntity;
import com.atsuishio.superbwarfare.client.renderer.ModRenderTypes;
import com.atsuishio.superbwarfare.init.ModTags;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.warfarevehicles.entity.CrateSize;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import org.joml.Matrix4f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * SBW's crate preview (crowbar aimed at a crate) draws a square box from the vehicle's width;
 * for vehicles with a {@link CrateSize} the box drawn is that rectangle instead, green when there
 * is room to unpack and red when not, in SBW's own overlay style.
 */
@Pseudo
@Mixin(targets = "com.atsuishio.superbwarfare.client.renderer.special.ContainerBlockPreview", remap = false)
public abstract class ContainerBlockPreviewMixin {

    @org.spongepowered.asm.mixin.Unique
    private static net.minecraft.core.BlockPos warfare_vehicles$checked;
    @org.spongepowered.asm.mixin.Unique
    private static long warfare_vehicles$checkedAt;
    @org.spongepowered.asm.mixin.Unique
    private static boolean warfare_vehicles$room;

    @Inject(method = "render", at = @At("HEAD"), cancellable = true)
    private void warfare_vehicles$render(RenderLevelStageEvent event, CallbackInfo ci) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS) return;
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null || !player.getMainHandItem().is(ModTags.Items.TOOLS_CROWBAR)) return;
        Vec3 eye = player.getEyePosition();
        BlockHitResult hit = player.level().clip(new ClipContext(eye, eye.add(player.getLookAngle().scale(32)),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        if (hit.getType() == HitResult.Type.MISS) return;
        if (!(player.level().getBlockEntity(hit.getBlockPos()) instanceof ContainerBlockEntity crate)) return;
        if (crate.entityType == null) return;
        CrateSize size = CrateSize.forType(EntityType.getKey(crate.entityType).toString());
        if (size == null) return;
        ci.cancel();

        long now = player.level().getGameTime();               // tens of thousands of blocks: twice a second will do
        if (!crate.getBlockPos().equals(warfare_vehicles$checked) || Math.abs(now - warfare_vehicles$checkedAt) >= 10) {
            warfare_vehicles$checked = crate.getBlockPos();
            warfare_vehicles$checkedAt = now;
            warfare_vehicles$room = size.hasRoom(player.level(), crate.getBlockPos());
        }
        boolean room = warfare_vehicles$room;
        AABB box = size.area(player.level(), crate.getBlockPos()).inflate(0.001);
        Vec3 cam = mc.gameRenderer.getMainCamera().getPosition();
        PoseStack pose = event.getPoseStack();
        pose.pushPose();
        pose.translate(-cam.x, -cam.y, -cam.z);
        MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
        VertexConsumer vc = buffers.getBuffer(ModRenderTypes.BLOCK_OVERLAY);
        float r = room ? 0f : 1f, g = room ? 1f : 0f, a = 0.2f;
        quads(vc, pose.last().pose(), box, r, g, 0f, a);
        buffers.endBatch(ModRenderTypes.BLOCK_OVERLAY);
        pose.popPose();
    }

    private static void quads(VertexConsumer vc, Matrix4f m, AABB b, float r, float g, float bl, float a) {
        float x0 = (float) b.minX, y0 = (float) b.minY, z0 = (float) b.minZ;
        float x1 = (float) b.maxX, y1 = (float) b.maxY, z1 = (float) b.maxZ;
        float[][] f = {
                {x0, y0, z0, x1, y0, z0, x1, y0, z1, x0, y0, z1},
                {x0, y1, z0, x0, y1, z1, x1, y1, z1, x1, y1, z0},
                {x0, y0, z0, x0, y1, z0, x1, y1, z0, x1, y0, z0},
                {x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1},
                {x0, y0, z0, x0, y0, z1, x0, y1, z1, x0, y1, z0},
                {x1, y0, z0, x1, y1, z0, x1, y1, z1, x1, y0, z1}};
        for (float[] q : f) {
            for (int i = 0; i < 12; i += 3) {
                vc.vertex(m, q[i], q[i + 1], q[i + 2]).color(r, g, bl, a).endVertex();
            }
        }
    }
}
