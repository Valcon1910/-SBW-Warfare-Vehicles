package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.init.ModSounds;
import com.atsuishio.superbwarfare.tools.VectorToolKt;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.ModKeys;
import com.warfarevehicles.entity.AircraftTurret;
import com.warfarevehicles.entity.B52Entity;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.minecraft.client.gui.LayeredDraw;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * What the whole B-52 crew sees of its targets: a lock-on marker on each marked one, an
 * amber one round whatever has attacked the aircraft; for the pilot also what the tail gun is doing; for the gunner whether it bears.
 */
public final class B52TargetOverlay {

    private static final int MARK = 0xFFFF4A3C, THREAT = 0xFFFFB02E, GREEN = 0xFF66FF00, GREY = 0xFFB4B8BC;

    private static final ResourceLocation FRAME_LOCK = ResourceLocation.tryParse("superbwarfare:textures/overlay/frame/frame_lock.png");
    private static final ResourceLocation FRAME_TARGET = ResourceLocation.tryParse("superbwarfare:textures/overlay/frame/frame_target.png");

    /** The frame closes on a new target for this long (ticks), as SBW's lock-on does. */
    private static final float LOCKING = 15;
    /** Only the nearest marks get their distance written, and an arrow when they are out of view. */
    private static final int LABELS = 12, ARROWS = 6;
    /** Frames closer together than this (pixels) would cover each other. */
    private static final double CROWDED = 24;

    /** When each marked target was first seen here (client ticks). */
    private static final Map<Integer, Integer> SINCE = new HashMap<>();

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
        for (int id : threats) if (!contains(marks, id)) box(g, mc, plane, id, THREAT, partialTick);
        marks(g, mc, plane, marks, partialTick, w, h);
        if (seat == B52Entity.SEAT_PILOT) pilot(g, mc, plane, marks, threats, w, h);
        else if (seat == B52Entity.SEAT_TAIL) gunner(g, mc, plane, w, h);
        RenderSystem.disableBlend();
    }

    private static boolean contains(int[] ids, int id) {
        for (int i : ids) if (i == id) return true;
        return false;
    }

    /** Middle of an entity as it is drawn this frame. */
    private static Vec3 middle(Entity e, float pt) {
        return e.getBoundingBox().getCenter().add(e.getPosition(pt).subtract(e.position()));
    }

    private static void marks(GuiGraphics g, Minecraft mc, B52Entity plane, int[] ids, float pt, int w, int h) {
        SINCE.keySet().removeIf(id -> !contains(ids, id));
        int now = plane.tickCount;
        Vec3[] at = new Vec3[ids.length];
        List<Integer> order = new ArrayList<>();
        boolean locked = false;
        for (int i = 0; i < ids.length; i++) {
            Entity e = mc.level.getEntity(ids[i]);
            at[i] = e != null ? middle(e, pt) : plane.markAt(i);
            Integer since = SINCE.putIfAbsent(ids[i], now);
            if (at[i] == null) continue;
            order.add(i);
            // SBW's lock-on tone, once for all that lock in the same tick
            if (since != null && since >= 0 && now - since >= LOCKING) {
                SINCE.put(ids[i], -1);
                locked = true;
            }
        }
        if (locked) mc.getSoundManager().play(SimpleSoundInstance.forUI(ModSounds.MISSILE_LOCKED.get(), 1f, 0.6f));
        order.sort(Comparator.comparingDouble(i -> at[i].distanceToSqr(plane.position())));
        int arrows = 0;
        List<Vec3> frames = new ArrayList<>();                    // nearest first: where frames are already
        for (int n = 0; n < order.size(); n++) {
            int i = order.get(n), since = SINCE.getOrDefault(ids[i], now);
            float closing = since < 0 ? 0 : Math.max(0, 1 - (now + pt - since) / LOCKING);
            if (mark(g, mc, plane, at[i], closing, n < LABELS, frames, arrows < ARROWS, w, h)) arrows++;
        }
    }

    /**
     * SBW's lock-on frame with a cross in it, on the target itself: wherever the crew look and however
     * the aircraft turns or rolls it stays there. Out of view, an arrow at the edge of the screen
     * points the way to turn; true if it was. ``closing``: 1 to 0 while the frame closes on a new target.
     */
    private static boolean mark(GuiGraphics g, Minecraft mc, B52Entity plane, Vec3 at, float closing, boolean label, List<Vec3> frames, boolean arrow, int w, int h) {
        String range = Math.round(at.distanceTo(plane.position())) + "m";
        Vec3 p = VectorToolKt.worldToScreen(at);
        if (p.z > 0 && p.x > 8 && p.x < w - 8 && p.y > 8 && p.y < h - 8) {
            boolean crowded = frames.stream().anyMatch(f -> Math.abs(f.x - p.x) < CROWDED && Math.abs(f.y - p.y) < CROWDED * 1.3);
            if (!crowded) frames.add(p);
            PoseStack pose = g.pose();
            pose.pushPose();
            pose.translate(p.x, p.y, 0);
            if (crowded) {                                        // behind a nearer one: only its cross
                RadarGfx.line(g, -2.5f, -2.5f, 2.5f, 2.5f, 1.1f, MARK);
                RadarGfx.line(g, 2.5f, -2.5f, -2.5f, 2.5f, 1.1f, MARK);
                pose.popPose();
                return false;
            }
            pose.pushPose();
            pose.scale(1 + 1.5f * closing, 1 + 1.5f * closing, 1);
            g.blit(closing > 0 ? FRAME_TARGET : FRAME_LOCK, -12, -12, 0, 0, 24, 24, 24, 24);
            pose.popPose();
            if (closing <= 0) {
                RadarGfx.line(g, -4, -4, 4, 4, 1.3f, MARK);
                RadarGfx.line(g, 4, -4, -4, 4, 1.3f, MARK);
            }
            if (label) g.drawString(mc.font, range, -mc.font.width(range) / 2, 14, MARK, false);
            pose.popPose();
            return false;
        }
        if (!arrow) return false;
        Camera cam = mc.gameRenderer.getMainCamera();
        Vec3 to = at.subtract(cam.getPosition());
        double dx = -to.dot(new Vec3(cam.getLeftVector())), dy = -to.dot(new Vec3(cam.getUpVector())), d = Math.hypot(dx, dy);
        if (d < 1e-6) {                                           // straight behind
            dx = 0;
            dy = d = 1;
        }
        double ux = dx / d, uy = dy / d, r = Math.min((w / 2.0 - 34) / Math.max(1e-6, Math.abs(ux)), (h / 2.0 - 40) / Math.max(1e-6, Math.abs(uy)));
        float x = (float) (w / 2.0 + ux * r), y = (float) (h / 2.0 + uy * r), ax = (float) ux, ay = (float) uy;
        RadarGfx.triangle(g, x + ax * 9, y + ay * 9, x - ay * 5, y + ax * 5, x + ay * 5, y - ax * 5, MARK);
        g.drawString(mc.font, range, (int) (x - ax * 12 - mc.font.width(range) / 2f), (int) (y - ay * 12 - 4), MARK, false);
        return true;
    }

    /** Four corners round the target. */
    private static void box(GuiGraphics g, Minecraft mc, B52Entity plane, int id, int colour, float pt) {
        Entity e = mc.level.getEntity(id);
        if (e == null) return;
        Vec3 at = middle(e, pt), p = VectorToolKt.worldToScreen(at);
        if (p.z <= 0) return;                                     // behind the camera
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
        String text = Math.round(e.distanceTo(plane)) + "m";
        g.drawString(mc.font, text, (int) (x - mc.font.width(text) / 2f), (int) (y + r + 3), colour, false);
    }

    private static void pilot(GuiGraphics g, Minecraft mc, B52Entity plane, int[] marks, int[] threats, int w, int h) {
        int x = w / 2 + 104, y = h / 2 - 50;                                            // clear of SBW's flight display
        g.drawString(mc.font, Component.translatable(plane.marking() ? "hud.warfare_vehicles.b52.marks" : "hud.warfare_vehicles.b52.marks_off",
                ModKeys.PILOT_SYSTEM.getTranslatedKeyMessage(), marks.length), x, y, plane.marking() ? MARK : GREY, true);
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
