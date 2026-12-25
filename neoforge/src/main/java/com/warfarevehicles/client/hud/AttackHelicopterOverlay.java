package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.tools.VectorToolKt;
import com.mojang.blaze3d.systems.RenderSystem;
import com.warfarevehicles.client.ModKeys;
import com.warfarevehicles.entity.AH64Entity;
import com.warfarevehicles.entity.AttackHelicopterEntity;
import com.warfarevehicles.entity.Bell360Entity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.minecraft.client.gui.LayeredDraw;

/**
 * The Apache crew's Longbow contacts, the one the next Hellfire goes to in SBW's lock-on frame, and
 * for the pilot of either helicopter the state of what the system key switches.
 */
public final class AttackHelicopterOverlay {

    private static final int GREEN = 0xFF00FF88, AMBER = 0xFFFFB02E, RED = 0xFFFF4A3C, GREY = 0xFFB4B8BC;
    private static final ResourceLocation FRAME = ResourceLocation.tryParse("superbwarfare:textures/overlay/frame/frame_lock.png");
    /** Only the first contacts get their distance written. */
    private static final int LABELS = 8;

    private AttackHelicopterOverlay() {
    }

    public static final LayeredDraw.Layer OVERLAY = (graphics, deltaTracker) ->
            render(graphics, deltaTracker.getGameTimeDeltaPartialTick(true), graphics.guiWidth(), graphics.guiHeight());

    private static void render(GuiGraphics g, float pt, int w, int h) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null || mc.options.hideGui
                || !(mc.player.getVehicle() instanceof AttackHelicopterEntity heli)) return;
        RenderSystem.enableBlend();
        if (heli instanceof AH64Entity apache && apache.radarOn()) contacts(g, mc, apache, pt, w, h);
        if (heli.getSeatIndex(mc.player) == AttackHelicopterEntity.SEAT_PILOT) status(g, mc, heli, w / 2 + 104, h / 2 - 84);      // clear of the flight display
        RenderSystem.disableBlend();
    }

    private static void contacts(GuiGraphics g, Minecraft mc, AH64Entity heli, float pt, int w, int h) {
        int[] ids = heli.contacts();
        int next = heli.nextTarget();
        for (int i = 0; i < ids.length; i++) {
            Entity e = mc.level.getEntity(ids[i]);
            Vec3 at = e != null ? e.getBoundingBox().getCenter().add(e.getPosition(pt).subtract(e.position())) : heli.contactAt(i);
            if (at == null) continue;
            Vec3 p = VectorToolKt.worldToScreen(at);
            if (p.z <= 0 || p.x < 8 || p.x > w - 8 || p.y < 8 || p.y > h - 8) continue;
            boolean chosen = ids[i] == next;
            var pose = g.pose();
            pose.pushPose();
            pose.translate(p.x, p.y, 0);
            if (chosen) g.blit(FRAME, -12, -12, 0, 0, 24, 24, 24, 24);
            int colour = chosen ? RED : GREEN;
            RadarGfx.line(g, 0, -5, 5, 0, 1.2f, colour);
            RadarGfx.line(g, 5, 0, 0, 5, 1.2f, colour);
            RadarGfx.line(g, 0, 5, -5, 0, 1.2f, colour);
            RadarGfx.line(g, -5, 0, 0, -5, 1.2f, colour);
            if (chosen || i < LABELS) {
                String range = Math.round(at.distanceTo(heli.position())) + "m";
                g.drawString(mc.font, range, -mc.font.width(range) / 2, chosen ? 14 : 8, colour, false);
            }
            pose.popPose();
        }
    }

    private static void status(GuiGraphics g, Minecraft mc, AttackHelicopterEntity heli, int x, int y) {
        Component key = ModKeys.PILOT_SYSTEM.getTranslatedKeyMessage();
        if (heli instanceof AH64Entity apache) {
            line(g, mc, apache.radarOn() ? Component.translatable("hud.warfare_vehicles.longbow_on", key, apache.contacts().length)
                    : Component.translatable("hud.warfare_vehicles.longbow_off", key), x, y, apache.radarOn() ? GREEN : GREY);
        } else if (heli instanceof Bell360Entity bell) {
            int unit = bell.powerUnit();
            line(g, mc, unit > 0 ? Component.translatable("hud.warfare_vehicles.spu_boost", unit)
                    : unit < 0 ? Component.translatable("hud.warfare_vehicles.spu_charging", -unit)
                    : Component.translatable("hud.warfare_vehicles.spu_ready", key), x, y, unit > 0 ? AMBER : unit < 0 ? GREY : GREEN);
            line(g, mc, Component.translatable(bell.isClean() ? "hud.warfare_vehicles.clean" : "hud.warfare_vehicles.not_clean"), x, y + 10,
                    bell.isClean() ? GREEN : GREY);
        }
    }

    private static void line(GuiGraphics g, Minecraft mc, Component text, int x, int y, int colour) {
        g.drawString(mc.font, text, x, y, colour, true);
    }
}
