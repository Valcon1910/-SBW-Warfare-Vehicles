package com.warfarevehicles.client.hud;

import com.mojang.blaze3d.systems.RenderSystem;
import com.warfarevehicles.client.ZumwaltClientEvents;
import com.warfarevehicles.entity.B52Entity;
import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;
import net.minecraft.client.gui.LayeredDraw;

/**
 * Sight HUD for the Yamato's AA gunners and the Independence's 57 mm and the B-52's turrets, laid out like SBW's CIWS (HPJ-11) artillery HUD: the
 * compass tape with the bearing under it, the elevation scale on the right and the range to
 * whatever the crosshair is on. Uses SBW's own HUD textures; the crosshair and the lock frame are
 * SBW's (from the weapon's Crosshair and SeekWeaponInfo).
 */
public final class YamatoAaOverlay {

    private static final ResourceLocation COMPASS = sbw("textures/overlay/vehicle/base/compass.png");
    private static final ResourceLocation ROLL_IND = sbw("textures/overlay/vehicle/cannon/roll_ind_white.png");
    private static final ResourceLocation PITCH = sbw("textures/overlay/vehicle/cannon/cannon_pitch.png");
    private static final ResourceLocation PITCH_IND = sbw("textures/overlay/vehicle/cannon/cannon_pitch_ind.png");

    private YamatoAaOverlay() {
    }

    private static ResourceLocation sbw(String path) {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", path);
    }

    public static final LayeredDraw.Layer AA = (graphics, deltaTracker) ->
            render(graphics, deltaTracker.getGameTimeDeltaPartialTick(true), graphics.guiWidth(), graphics.guiHeight());

    private static void render(GuiGraphics g, float partialTick, int w, int h) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui) return;
        if (!(mc.player.getVehicle() instanceof WarshipEntity ship ? ship.aaShellSpeed(ship.getSeatIndex(mc.player)) > 0
                : mc.player.getVehicle() instanceof B52Entity plane && plane.turretAt(plane.getSeatIndex(mc.player)) != null)) return;

        float yaw = net.minecraft.util.Mth.wrapDegrees(mc.player.getViewYRot(partialTick));
        float pitch = -mc.player.getViewXRot(partialTick);
        RenderSystem.enableBlend();
        g.blit(COMPASS, w / 2 - 128, 10, 128 + 1.4222223f * yaw, 0, 256, 16, 512, 16);
        g.blit(ROLL_IND, w / 2 - 4, 27, 0, 0, 8, 8, 8, 8);
        String bearing = String.format("%.1f", yaw);
        g.drawString(mc.font, bearing, w / 2 - mc.font.width(bearing) / 2, 40, -1, false);

        g.blit(PITCH, w / 2 + 166, h / 2 - 64, 0, 0, 8, 128, 8, 128);
        g.pose().pushPose();
        g.pose().translate(0, -pitch * 0.7, 0);
        g.blit(PITCH_IND, w / 2 + 158, h / 2 - 4, 0, 0, 8, 8, 8, 8);
        String elev = String.format("%.1f", pitch);
        g.drawString(mc.font, elev, w / 2 + 157 - mc.font.width(elev), h / 2 - 4, -1, false);
        g.pose().popPose();

        Vec3 eye = mc.gameRenderer.getMainCamera().getPosition();
        double range = ZumwaltClientEvents.cameraAim(mc, true).distanceTo(eye);
        String txt = range > 511 ? "---m" : String.format("%.1fm", range);
        g.drawString(mc.font, Component.translatable("tips.superbwarfare.drone.range").append(txt),
                w / 2 + 14, h / 2 - 20, -1, false);
        RenderSystem.disableBlend();
    }
}
