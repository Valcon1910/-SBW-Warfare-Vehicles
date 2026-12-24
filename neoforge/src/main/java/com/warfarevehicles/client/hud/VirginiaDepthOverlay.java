package com.warfarevehicles.client.hud;

import com.warfarevehicles.entity.VirginiaEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.LayeredDraw;
import net.minecraft.util.Mth;

/**
 * The Virginia's depth display, on the right of the screen for everyone aboard: a slice of the sea
 * that moves past the boat, darker with depth, with the surface, the sea bottom, periscope depth,
 * the deepest a Tomahawk can be launched from and the deepest the hull stands drawn in it. The
 * ordered depth is a marker that runs ahead of the boat while the helm holds Shift (dive) or Space
 * (surface). Depths are shown in metres at the model's 1:1.5 scale; 0 is surfaced.
 */
public final class VirginiaDepthOverlay {

    private VirginiaDepthOverlay() {
    }

    public static final LayeredDraw.Layer DEPTH = (graphics, deltaTracker) ->
            render(graphics, deltaTracker.getGameTimeDeltaPartialTick(true), graphics.guiWidth(), graphics.guiHeight());

    static final double M_PER_BLOCK = 1.5;
    /** The keel's depth below the origin (metres), and how far down the bottom is looked for (blocks). */
    private static final float KEEL_M = 8.4f;
    private static final int SCAN_BLOCKS = 64;
    /** Half the slice's span (metres) and half its height (GUI units). */
    private static final float SPAN_M = 25f, HALF_H = 60f;
    private static final float W = 98f, HEADER = 27f, FOOTER = 27f, X0 = 27f, X1 = W - 5f;

    private static void render(GuiGraphics g, float pt, int w, int h) {
        VirginiaEntity boat = SubConsole.boat();
        if (boat == null) return;

        double lerpY = Mth.lerp(pt, boat.yo, boat.getY());
        float depth = (float) ((boat.getDepth() + boat.getY() - lerpY) * M_PER_BLOCK);
        float order = (float) (boat.getOrderedDepth() * M_PER_BLOCK);
        float rate = (float) ((boat.getY() - boat.yo) * -20 * M_PER_BLOCK);             // m/s, + = descending
        float clearance = (float) (boat.bottomClearance(SCAN_BLOCKS) * M_PER_BLOCK);
        boolean seen = clearance < SCAN_BLOCKS * M_PER_BLOCK;
        boolean helm = boat.getSeatIndex(Minecraft.getInstance().player) == 0;

        float panelH = HEADER + 2 * HALF_H + FOOTER + (helm ? 11 : 0);
        float scale = Math.min(1f, (h - 40f) / panelH);
        g.pose().pushPose();
        g.pose().translate(w - 8 - W * scale, 8, 0);
        g.pose().scale(scale, scale, 1f);
        SubConsole.panel(g, 0, 0, W, panelH);

        float top = HEADER, cy = top + HALF_H, bot = cy + HALF_H, k = HALF_H / SPAN_M;   // GUI units per metre
        float mid = (X0 + X1) / 2;

        // the water, darker with depth, from the surface or the top of the slice down
        float surfaceY = cy - depth * k, waterTop = Mth.clamp(surfaceY, top, bot);
        int slices = 6;
        for (int i = 0; i < slices; i++) {
            float y0 = Mth.lerp((float) i / slices, waterTop, bot), y1 = Mth.lerp((i + 1f) / slices, waterTop, bot);
            RadarGfx.line(g, mid, y0, mid, y1, X1 - X0, water(depth + (y0 - cy) / k), water(depth + (y1 - cy) / k));
        }
        if (surfaceY > top && surfaceY < bot) {
            RadarGfx.line(g, mid, top, mid, surfaceY, X1 - X0, 0x109AD8FF, 0x409AD8FF);       // air
            RadarGfx.line(g, X0, surfaceY, X1, surfaceY, 1f, SubConsole.SURFACE);
        }

        // limits: periscope depth, launch depth, and what the hull stands
        mark(g, "PERI", (float) (VirginiaEntity.PERISCOPE_DEPTH * M_PER_BLOCK), depth, top, bot, SubConsole.DIM);
        mark(g, "VLS", (float) (VirginiaEntity.LAUNCH_DEPTH * M_PER_BLOCK), depth, top, bot, 0xC0FFB347);
        float safe = (float) (boat.safeDepth() * M_PER_BLOCK), safeY = cy + (safe - depth) * k;
        if (safeY < bot) {
            float y0 = Math.max(top, safeY);
            hatch(g, y0, bot, 0x60FF5040);
            if (safeY >= top) RadarGfx.line(g, X0, safeY, X1, safeY, 1f, SubConsole.RED);
        }
        if (seen) {
            float by = cy + (KEEL_M + clearance) * k;                                   // the keel is KEEL_M under the origin
            if (by < bot) {
                float y0 = Math.max(top, by);
                RadarGfx.line(g, mid, y0, mid, bot, X1 - X0, 0xF05A4630, 0xF02E2418);
                hatch(g, y0, bot, 0x40C08A50);
                if (by >= top) RadarGfx.line(g, X0, by, X1, by, 1f, 0xFFC08A50);
            }
        }

        // scale down the left side: a tick every 5 m, numbers every 10 m
        RadarGfx.line(g, X0, top, X0, bot, RadarGfx.px(), SubConsole.DIM);
        for (int m = Math.max(0, (int) Math.ceil((depth - SPAN_M) / 5f) * 5); m <= depth + SPAN_M; m += 5) {
            float y = cy + (m - depth) * k;
            boolean major = m % 10 == 0;
            RadarGfx.line(g, X0, y, X0 + (major ? 6 : 3), y, major ? 1f : 2 * RadarGfx.px(), major ? SubConsole.TEAL : SubConsole.DIM);
            if (major && Math.abs(y - cy) > 11 && y > top + 3 && y < bot - 3) SubConsole.text(g, Integer.toString(m), X0 - 3, y - 4, 1, SubConsole.DIM);
        }

        silhouette(g, mid + 3, cy, boat.getMasts(pt), boat.getViewXRot(pt));

        // ordered depth: a line with a chevron, pinned to the end with an arrow when off scale
        float oy = Mth.clamp(cy + (order - depth) * k, top, bot);
        if (Math.abs(order - depth) > 0.8f) RadarGfx.line(g, X0 + 1, oy, X1 - 6, oy, 2 * RadarGfx.px(), 0xB0FFB347);
        RadarGfx.triangle(g, X1 - 6, oy, X1, oy - 4, X1, oy + 4, SubConsole.AMBER);

        // the boat's depth at the fixed pointer
        String now = Integer.toString(Math.round(depth));
        RadarGfx.line(g, 2, cy, X0 - 1, cy, 12f, 0xF0061420);
        RadarGfx.triangle(g, X0 - 1, cy - 6, X0 - 1, cy + 6, X0 + 5, cy, 0xF0061420);
        RadarGfx.line(g, X0 - 1, cy - 6, X0 + 5, cy, 2 * RadarGfx.px(), SubConsole.WHITE);
        RadarGfx.line(g, X0 - 1, cy + 6, X0 + 5, cy, 2 * RadarGfx.px(), SubConsole.WHITE);
        g.drawString(Minecraft.getInstance().font, now, (int) X0 - 2 - Minecraft.getInstance().font.width(now), (int) cy - 4, SubConsole.WHITE, false);

        // header: what the boat is doing, the ordered depth and the rate it changes at
        String state = state(boat, depth, order, clearance);
        SubConsole.text(g, state, 5, 5, 0, state.equals("ON THE BOTTOM") ? SubConsole.RED : state.equals("SURFACED") ? SubConsole.SURFACE : SubConsole.TEAL);
        SubConsole.text(g, String.format("ORDER %.0f m", order), 5, 15, 0, SubConsole.AMBER);
        if (Math.abs(rate) >= 0.05f) {
            float ax = W - 9;                                                          // arrow the way it moves
            float d = rate > 0 ? 1 : -1;
            RadarGfx.triangle(g, ax - 3, 19 - 2.5f * d, ax + 3, 19 - 2.5f * d, ax, 19 + 2.5f * d, SubConsole.TEAL);
            SubConsole.text(g, String.format("%.1f", Math.abs(rate)), ax - 5, 15, 1, SubConsole.DIM);
        }

        // footer: water under the keel, masts, launch lamp, the helm's keys
        SubConsole.text(g, seen ? String.format("KEEL %.0f m", clearance) : "KEEL --", 5, bot + 5, 0,
                seen && clearance < 6 ? SubConsole.RED : SubConsole.DIM);
        SubConsole.text(g, boat.mastsUp() ? "MASTS UP" : "HIDDEN", 5, bot + 15, 0, boat.mastsUp() ? SubConsole.AMBER : SubConsole.TEAL);
        boolean launch = boat.getDepth() <= VirginiaEntity.LAUNCH_DEPTH;
        int lamp = launch ? SubConsole.TEAL : SubConsole.RED;
        SubConsole.text(g, "VLS", W - 5, bot + 15, 1, launch ? SubConsole.DIM : SubConsole.RED);
        float lx = W - 10 - SubConsole.width("VLS");
        RadarGfx.glow(g, lx, bot + 18.5f, 4f, lamp & 0x80FFFFFF);
        RadarGfx.disc(g, lx, bot + 18.5f, 1.6f, lamp, lamp);
        if (helm) {
            key(g, "SHIFT", 5, bot + 26, 1);
            key(g, "SPACE", W / 2 + 5, bot + 26, -1);
        }
        g.pose().popPose();
    }

    /** A key's name and an arrow for the way it takes the boat (1 down, -1 up). */
    private static void key(GuiGraphics g, String name, float x, float y, int way) {
        SubConsole.text(g, name, x, y, 0, 0x90FFFFFF);
        float ax = x + SubConsole.width(name) + 5, ay = y + 3.5f;
        RadarGfx.triangle(g, ax - 3, ay - 2.5f * way, ax + 3, ay - 2.5f * way, ax, ay + 2.5f * way, SubConsole.AMBER);
    }

    /** Colour of the sea at a depth (metres). */
    private static int water(float m) {
        float t = 1f - (float) Math.exp(-Math.max(0, m) * 0.022f);
        int r = (int) Mth.lerp(t, 34, 3), gr = (int) Mth.lerp(t, 128, 14), b = (int) Mth.lerp(t, 150, 30);
        return 0xB0000000 | r << 16 | gr << 8 | b;
    }

    private static void mark(GuiGraphics g, String name, float m, float depth, float top, float bot, int color) {
        float y = (top + bot) / 2 + (m - depth) * HALF_H / SPAN_M;
        if (y < top + 8 || y > bot) return;
        for (float x = X0 + 8; x < X1 - 8; x += 5) RadarGfx.line(g, x, y, x + 2.5f, y, 2 * RadarGfx.px(), color);
        if (Math.abs(y - 4 - (top + bot) / 2) > 13) SubConsole.text(g, name, X1 - 8, y - 9, 1, color);
    }

    /** 45 degree lines across the slice between two heights. */
    private static void hatch(GuiGraphics g, float y0, float y1, int color) {
        for (float s = X0 - (y1 - y0); s < X1; s += 6) {
            float t0 = Math.max(0, X0 - s), t1 = Math.min(y1 - y0, X1 - s);
            if (t1 > t0) RadarGfx.line(g, s + t0, y1 - t0, s + t1, y1 - t1, 2 * RadarGfx.px(), color);
        }
    }

    /** The boat from the side, bow to the right, with its trim and masts. */
    private static void silhouette(GuiGraphics g, float x, float y, float masts, float pitch) {
        int c = 0xFF0A1014, edge = SubConsole.TEAL;
        g.pose().pushPose();
        g.pose().translate(x, y, 0);
        g.pose().mulPose(com.mojang.math.Axis.ZP.rotationDegrees(pitch * 1.5f));
        for (int pass = 0; pass < 2; pass++) {                                     // a bright outline, then the dark hull over it
            float o = pass == 0 ? 0.7f : 0f;
            int col = pass == 0 ? edge : c;
            RadarGfx.line(g, -11 - o, 0, 15, 0, 5 + 2 * o, col);
            RadarGfx.disc(g, 15, 0, 2.5f + o, col, col);
            RadarGfx.triangle(g, -11, -2.5f - o, -11, 2.5f + o, -21 - 2 * o, 0, col);
            RadarGfx.line(g, 6 - o, -4, 11 + o, -4, 4 + 2 * o, col);                  // sail
            RadarGfx.line(g, -18 - o, 0, -15.5f + o, 0, 8 + 2 * o, col);              // rudder
        }
        if (masts > 0.02f) {
            RadarGfx.line(g, 8, -6, 8, -6 - 5 * masts, 2 * RadarGfx.px(), edge);
            RadarGfx.line(g, 9.5f, -6, 9.5f, -6 - 3.5f * masts, 2 * RadarGfx.px(), edge);
        }
        g.pose().popPose();
    }

    private static String state(VirginiaEntity boat, float depth, float order, float clearance) {
        if (clearance < 0.5f) return "ON THE BOTTOM";
        if (order > depth + 0.8f) return "DIVING";
        if (order < depth - 0.8f) return "SURFACING";
        float metres = (float) (VirginiaEntity.SURFACED_DEPTH * M_PER_BLOCK);
        if (depth < metres && order < metres) return "SURFACED";
        if (depth < VirginiaEntity.PERISCOPE_DEPTH * M_PER_BLOCK) return "PERISCOPE DEPTH";
        return "SUBMERGED";
    }
}
