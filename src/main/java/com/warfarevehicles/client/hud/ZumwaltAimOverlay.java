package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.atsuishio.superbwarfare.tools.VectorToolKt;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.gui.overlay.IGuiOverlay;

import java.util.Set;

/**
 * Third-person aim for the Zumwalt's vertically launched missiles. SBW's third-person marker
 * follows the weapon's launch direction, which for a VLS is straight up; this one marks where
 * the missiles will actually go: the seeker's target, or the point under the crosshair ray that
 * the ship uses when firing without a lock (ZumwaltEntity#aimIfNone).
 */
public final class ZumwaltAimOverlay {

    private static final ResourceLocation MARK =
            new ResourceLocation("superbwarfare", "textures/overlay/vehicle/crosshair/third_camera.png");
    private static final Set<String> MISSILES = Set.of(ZumwaltEntity.WEAPON_ESSM, ZumwaltEntity.WEAPON_SM6,
            ZumwaltEntity.WEAPON_TOMAHAWK, ZumwaltEntity.WEAPON_CPS);

    private ZumwaltAimOverlay() {
    }

    public static final IGuiOverlay AIM = (gui, graphics, partialTick, screenWidth, screenHeight) -> {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui || mc.options.getCameraType() == CameraType.FIRST_PERSON) return;
        if (!(mc.player.getVehicle() instanceof ZumwaltEntity ship)) return;
        int seat = ship.getSeatIndex(mc.player);
        if (seat != ZumwaltEntity.SEAT_DRIVER || !MISSILES.contains(ship.getGunName(seat))) return;

        Entity target = ClientEventHandler.seekingEntityVehicle;
        Vec3 aim;
        if (target != null && target.isAlive()) {
            aim = target.getBoundingBox().getCenter();
        } else {
            Vec3 eye = mc.player.getEyePosition(partialTick);
            Vec3 end = eye.add(mc.player.getViewVector(partialTick).scale(1024));
            HitResult hit = mc.level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, mc.player));
            aim = hit.getType() == HitResult.Type.MISS ? end : hit.getLocation();
        }
        if (!VectorToolKt.canSee(aim)) return;
        Vec3 p = VectorToolKt.worldToScreen(aim);
        int x = (int) p.x, y = (int) p.y;
        graphics.blit(MARK, x - 12, y - 12, 0, 0, 24, 24, 24, 24);
        String text = (target != null && ClientEventHandler.lockOnVehicle ? "LOCK " : "")
                + Math.round(aim.distanceTo(mc.player.position())) + " m";
        graphics.drawString(mc.font, text, x - mc.font.width(text) / 2, y + 14,
                target != null && ClientEventHandler.lockOnVehicle ? 0xFF5555 : 0x00AAFF, false);
    };
}
