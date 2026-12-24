package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.tools.VectorToolKt;
import com.mojang.blaze3d.systems.RenderSystem;
import com.warfarevehicles.client.ModKeys;
import com.warfarevehicles.client.TargetMarking;
import com.warfarevehicles.entity.AircraftTurret;
import com.warfarevehicles.entity.B52Entity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.minecraft.client.gui.LayeredDraw;

/**
 * What the whole B-52 crew sees of its targets: a red box round each one the pilot has marked, an
 * amber one round whatever has attacked the aircraft; for the pilot also what the mark key would
 * pick and what the tail gun is doing; for the gunner whether it bears.
 */
public final class B52TargetOverlay {

    private static final int MARK = 0xFFFF4A3C, THREAT = 0xFFFFB02E, PICK = 0xB0FFFFFF, GREEN = 0xFF66FF00, GREY = 0xFFB4B8BC;

    private B52TargetOverlay() {
    }

    public static final LayeredDraw.Layer TARGETS = (graphics, deltaTracker) ->
            render(graphics, deltaTracker.getGameTimeDeltaPartialTick(true), graphics.guiWidth(), graphics.guiHeight());

    private static void render(GuiGraphics g, float partialTick, int w, int h) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null || mc.options.hideGui || !(mc.player.getVehicle() instanceof B52Entity plane)) return;
        int seat = plane.getSeatIndex(mc.player);
        int[] marks = plane.marks(), threats = plane.threats();
        RenderSystem.enableBlend();
        for (int id : threats) if (!contains(marks, id)) box(g, mc, plane, id, THREAT, partialTick, true);
        for (int id : marks) box(g, mc, plane, id, MARK, partialTick, true);
        if (seat == B52Entity.SEAT_PILOT) pilot(g, mc, plane, marks, threats, partialTick, w, h);
        else if (seat == B52Entity.SEAT_TAIL) gunner(g, mc, plane, w, h);
        RenderSystem.disableBlend();
    }

    private static boolean contains(int[] ids, int id) {
        for (int i : ids) if (i == id) return true;
        return false;
    }

    /** Four corners round the target, with its distance under them. */
    private static void box(GuiGraphics g, Minecraft mc, B52Entity plane, int id, int colour, float pt, boolean range) {
        Entity e = mc.level.getEntity(id);
        if (e == null) return;
        Vec3 shift = e.getPosition(pt).subtract(e.position()), at = e.getBoundingBox().getCenter().add(shift);
        if (!VectorToolKt.canSee(at)) return;
        Vec3 p = VectorToolKt.worldToScreen(at);
        double far = mc.gameRenderer.getMainCamera().getPosition().distanceTo(at);
        double scale = mc.getWindow().getGuiScaledHeight() / (2 * Math.tan(Math.toRadians(mc.options.fov().get()) / 2));
        float r = (float) Math.max(7, Math.min(60, 0.6 * Math.max(e.getBbWidth(), e.getBbHeight()) / Math.max(1, far) * scale));
        float x = (float) p.x, y = (float) p.y, leg = Math.max(3, r * 0.4f);
        for (int sx = -1; sx <= 1; sx += 2) {
            for (int sy = -1; sy <= 1; sy += 2) {
                float cx = x + sx * r, cy = y + sy * r;
                RadarGfx.line(g, cx, cy, cx - sx * leg, cy, 1.2f, colour);
                RadarGfx.line(g, cx, cy, cx, cy - sy * leg, 1.2f, colour);
            }
        }
        if (!range) return;
        String text = Math.round(e.distanceTo(plane)) + "m";
        g.drawString(mc.font, text, (int) (x - mc.font.width(text) / 2f), (int) (y + r + 3), colour, false);
    }

    private static void pilot(GuiGraphics g, Minecraft mc, B52Entity plane, int[] marks, int[] threats, float pt, int w, int h) {
        Entity pick = TargetMarking.underCrosshair(mc, plane);
        if (pick != null && !contains(marks, pick.getId())) box(g, mc, plane, pick.getId(), PICK, pt, false);
        int x = w / 2 + 104, y = h / 2 - 50;                                            // clear of SBW's flight display
        g.drawString(mc.font, Component.translatable("hud.warfare_vehicles.b52.marks", marks.length, B52Entity.MAX_MARKS,
                ModKeys.MARK_TARGET.getTranslatedKeyMessage()), x, y, marks.length > 0 ? MARK : GREY, true);
        g.drawString(mc.font, Component.translatable("hud.warfare_vehicles.b52.threats", threats.length), x, y + 10,
                threats.length > 0 ? THREAT : GREY, true);
        AircraftTurret t = plane.tailGun();
        boolean manned = plane.gunner() != null, empty = !manned && plane.getAmmoCount(B52Entity.WEAPON_TAIL) <= 0;
        String state = manned ? "manned" : empty ? "empty" : !t.aiming() ? "ready" : t.laid() ? "firing" : "tracking";
        g.drawString(mc.font, Component.translatable("hud.warfare_vehicles.b52.tail").append(" ")
                        .append(Component.translatable("hud.warfare_vehicles.b52." + state)), x, y + 20,
                empty ? MARK : manned || !t.aiming() ? GREY : t.laid() ? GREEN : THREAT, true);
    }

    private static void gunner(GuiGraphics g, Minecraft mc, B52Entity plane, int w, int h) {
        String key = !plane.tailGun().laid() ? "turning" : plane.gunBears() ? null : "blocked";
        if (key == null) return;
        Component text = Component.translatable("hud.warfare_vehicles.b52." + key);
        g.drawString(mc.font, text, w / 2 - mc.font.width(text) / 2, h / 2 + 30, THREAT, false);
    }
}
