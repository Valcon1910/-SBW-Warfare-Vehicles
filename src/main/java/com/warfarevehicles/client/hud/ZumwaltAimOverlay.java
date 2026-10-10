package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.mojang.blaze3d.systems.RenderSystem;
import com.atsuishio.superbwarfare.tools.VectorToolKt;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.gui.overlay.IGuiOverlay;

import java.util.Set;

/**
 * Missile sight for the Zumwalt's driver, in SBW's seek-missile style: the dashed seeker circle
 * with corner brackets fixed in the middle of the screen, the range to the aim point and the
 * seeker state under it, and SBW's lock frame on a locked target. (SBW's own third-person marker
 * follows the launch direction, which for a vertical launcher is straight up.)
 */
public final class ZumwaltAimOverlay {

    private static final ResourceLocation SEEK =
            new ResourceLocation("superbwarfare", "textures/overlay/vehicle/crosshair/common_seek_missile.png");
    private static final ResourceLocation LOCK_FRAME =
            new ResourceLocation("superbwarfare", "textures/overlay/frame/frame_lock.png");
    private static final ResourceLocation TARGET_FRAME =
            new ResourceLocation("superbwarfare", "textures/overlay/frame/frame_target.png");
    private static final Set<String> MISSILES = Set.of(ZumwaltEntity.WEAPON_ESSM, ZumwaltEntity.WEAPON_SM6,
            ZumwaltEntity.WEAPON_TOMAHAWK, ZumwaltEntity.WEAPON_CPS);
    private static final int SIZE = 72;           // seeker circle texture drawn at this size
    private static final int BRACKET = 22, ARM = 6;
    private static final int COLOR = 0xFFFFFFFF, LOCK_COLOR = 0xFFFF5555;

    private ZumwaltAimOverlay() {
    }

    public static final IGuiOverlay AIM = (gui, graphics, partialTick, screenWidth, screenHeight) -> {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui) return;
        if (!(mc.player.getVehicle() instanceof ZumwaltEntity ship)) return;
        int seat = ship.getSeatIndex(mc.player);
        if (seat != ZumwaltEntity.SEAT_DRIVER || !MISSILES.contains(ship.getGunName(seat))) return;

        int cx = screenWidth / 2, cy = screenHeight / 2;
        Entity target = ClientEventHandler.seekingEntityVehicle;
        boolean seeking = target != null && target.isAlive();
        boolean locked = seeking && ClientEventHandler.lockOnVehicle;
        int color = locked ? LOCK_COLOR : COLOR;

        // seeker circle (SBW texture, centre dot included) + corner brackets
        RenderSystem.enableBlend();
        graphics.blit(SEEK, cx - SIZE / 2, cy - SIZE / 2, 0, 0, SIZE, SIZE, SIZE, SIZE);
        for (int sx : new int[]{-1, 1}) {
            for (int sy : new int[]{-1, 1}) {
                int x = cx + sx * BRACKET, y = cy + sy * BRACKET;
                graphics.fill(Math.min(x, x - sx * ARM), y, Math.max(x, x - sx * ARM) + 1, y + 1, color);
                graphics.fill(x, Math.min(y, y - sy * ARM), x + 1, Math.max(y, y - sy * ARM) + 1, color);
            }
        }
        // small ticks out to the sides
        graphics.fill(cx - BRACKET - 14, cy, cx - BRACKET - 6, cy + 1, color);
        graphics.fill(cx + BRACKET + 7, cy, cx + BRACKET + 15, cy + 1, color);

        // aim point: the seeker's target, or what the crosshair ray hits
        Vec3 aim;
        if (seeking) {
            aim = target.getBoundingBox().getCenter();
        } else {
            Vec3 eye = mc.gameRenderer.getMainCamera().getPosition();
            Vec3 end = eye.add(new Vec3(mc.gameRenderer.getMainCamera().getLookVector()).scale(1024));
            HitResult hit = mc.level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, mc.player));
            aim = hit.getType() == HitResult.Type.MISS ? null : hit.getLocation();
        }
        String range = aim == null ? "---- M" : Math.round(aim.distanceTo(mc.player.position())) + " M";
        String state = locked ? "LOCK" : seeking ? "SEEK" : "NO TARGET";
        graphics.drawString(mc.font, range, cx - mc.font.width(range) / 2, cy + BRACKET + 6, color, false);
        graphics.drawString(mc.font, state, cx - mc.font.width(state) / 2, cy + BRACKET + 16,
                locked ? LOCK_COLOR : 0xFFAAAAAA, false);

        // frame on the target being tracked / locked
        if (seeking && VectorToolKt.canSee(target.getBoundingBox().getCenter())) {
            Vec3 p = VectorToolKt.worldToScreen(target.getBoundingBox().getCenter());
            int tx = (int) p.x, ty = (int) p.y;
            graphics.blit(locked ? LOCK_FRAME : TARGET_FRAME, tx - 12, ty - 12, 0, 0, 24, 24, 24, 24);
        }
        RenderSystem.disableBlend();
    };
}
