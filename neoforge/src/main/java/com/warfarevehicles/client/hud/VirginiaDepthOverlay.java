package com.warfarevehicles.client.hud;

import com.mojang.blaze3d.systems.RenderSystem;
import com.warfarevehicles.entity.VirginiaEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.util.Mth;
import net.minecraft.client.gui.LayeredDraw;

/**
 * The Virginia's depth gauge, on the right of the screen for everyone aboard: a moving depth tape
 * with the surface and the sea bottom drawn on it, the boat's depth read out at the fixed pointer,
 * the ordered depth as a marker that runs ahead of it while the helm holds Shift (dive) or Space
 * (surface), the rate of descent, the water under the keel, and the boat's state. Depths are
 * shown in metres at the model's 1:1.5 scale; 0 is surfaced.
 */
public final class VirginiaDepthOverlay {

    private VirginiaDepthOverlay() {
    }

    public static final LayeredDraw.Layer DEPTH = (graphics, deltaTracker) ->
            render(graphics, deltaTracker.getGameTimeDeltaPartialTick(true), graphics.guiWidth(), graphics.guiHeight());

    private static final double M_PER_BLOCK = 1.5;
    /** The keel's depth below the origin (metres), and how far down the bottom is looked for (blocks). */
    private static final float KEEL_M = 8.4f;
    private static final int SCAN_BLOCKS = 64;
    /** Half the tape's span (metres) and half its height (GUI units). */
    private static final float SPAN_M = 25f, HALF_H = 70f;
    private static final int TEAL = 0xFF5FE3D0, TEAL_DIM = 0x995FE3D0, AMBER = 0xFFFFB347, RED = 0xFFFF5040,
            WHITE = 0xFFFFFFFF, PANEL = 0x88000000, SKY = 0x405FB8E3, BOTTOM = 0xAA6B4A2B, BOTTOM_LINE = 0xFFC08A50;

    /** Panel size in its own units: tape span plus two text lines above and below. */
    private static final float PANEL_W = 120f, HEADER = 26f, FOOTER = 26f;

    private static void render(GuiGraphics g, float pt, int w, int h) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui) return;
        if (!(mc.player.getVehicle() instanceof VirginiaEntity boat)) return;
        Font font = mc.font;

        double lerpY = Mth.lerp(pt, boat.yo, boat.getY());
        float depth = (float) ((boat.getDepth() + boat.getY() - lerpY) * M_PER_BLOCK);
        float order = (float) (boat.getOrderedDepth() * M_PER_BLOCK);
        float rate = (float) ((boat.getY() - boat.yo) * -20 * M_PER_BLOCK);             // m/s, + = descending
        float clearance = (float) (boat.bottomClearance(SCAN_BLOCKS) * M_PER_BLOCK);
        boolean seen = clearance < SCAN_BLOCKS * M_PER_BLOCK;
        boolean helm = boat.getSeatIndex(mc.player) == 0;

        // the panel, scaled down to fit a small window, top right
        float panelH = HEADER + 2 * HALF_H + FOOTER + (helm ? 11 : 0);
        float scale = Math.min(1f, (h - 16f) / panelH);
        g.pose().pushPose();
        g.pose().translate(w - 6 - PANEL_W * scale, 6, 0);
        g.pose().scale(scale, scale, 1f);
        RenderSystem.enableBlend();
        g.fill(0, 0, (int) PANEL_W, (int) panelH, PANEL);

        float x = 44, top = HEADER, cy = top + HALF_H, bot = cy + HALF_H, k = HALF_H / SPAN_M;   // GUI units per metre
        float x1 = PANEL_W - 4;

        // water above the surface line, and the bottom below the keel
        float surfaceY = cy - depth * k;
        if (surfaceY > top) g.fill((int) x, (int) top, (int) x1, (int) Math.min(bot, surfaceY), SKY);
        if (seen) {
            float by = cy + (KEEL_M + clearance) * k;                                   // the keel is KEEL_M under the origin
            if (by < bot) {
                float y0 = Math.max(top, by);
                g.fill((int) x, (int) y0, (int) x1, (int) bot, BOTTOM);
                for (float s = x - (bot - y0); s < x1; s += 6) {                        // 45° hatching
                    float t0 = Math.max(0, x - s), t1 = Math.min(bot - y0, x1 - s);
                    if (t1 > t0) RadarGfx.line(g, s + t0, bot - t0, s + t1, bot - t1, RadarGfx.px(), 0x55C08A50);
                }
                if (by >= top) RadarGfx.line(g, x, by, x1, by, 1f, BOTTOM_LINE);
            }
        }
        if (surfaceY >= top && surfaceY <= bot) {
            RadarGfx.line(g, x, surfaceY, x1, surfaceY, 1f, 0xFF9AD8FF);
            g.drawString(font, "SURFACE", (int) x1 - font.width("SURFACE"), (int) surfaceY - 9, 0xFF9AD8FF, false);
        }

        // the tape: spine, a tick every 5 m, labels every 10 m
        RadarGfx.line(g, x, top, x, bot, 1f, TEAL);
        int first = (int) Math.ceil((depth - SPAN_M) / 5f) * 5;
        for (int m = Math.max(0, first); m <= depth + SPAN_M; m += 5) {
            float y = cy + (m - depth) * k;
            boolean major = m % 10 == 0;
            RadarGfx.line(g, x, y, x + (major ? 8 : 4), y, major ? 1f : RadarGfx.px() * 2, major ? TEAL : TEAL_DIM);
            if (major) g.drawString(font, Integer.toString(m), (int) x + 11, (int) y - 4, TEAL, false);
        }

        // ordered depth: a chevron on the tape (pinned to the end with an arrow when off scale)
        float oy = cy + (order - depth) * k;
        boolean off = oy < top || oy > bot;
        oy = Mth.clamp(oy, top, bot);
        RadarGfx.triangle(g, x1 - 10, oy, x1, oy - 5, x1, oy + 5, AMBER);
        RadarGfx.line(g, x + 1, oy, x1 - 10, oy, RadarGfx.px() * 2, AMBER);
        if (off) {
            float dir = oy <= top ? 1 : -1;                                             // arrow points off the tape
            RadarGfx.triangle(g, x1 - 5, oy - dir * 12, x1 - 9, oy - dir * 6, x1 - 1, oy - dir * 6, AMBER);
        }

        // the boat's depth at the fixed pointer
        RadarGfx.triangle(g, x - 1, cy, x - 8, cy - 5, x - 8, cy + 5, WHITE);
        String now = String.format("%.0f m", depth);
        g.fill(2, (int) cy - 7, (int) x - 9, (int) cy + 7, 0xCC000000);
        g.drawString(font, now, (int) x - 11 - font.width(now), (int) cy - 4, WHITE, false);

        // header: the boat's state and the ordered depth; its rate of descent
        String state = state(boat, depth, order, clearance);
        int stateColor = state.equals("ON THE BOTTOM") ? RED : state.equals("SURFACED") ? 0xFF9AD8FF : TEAL;
        g.drawString(font, state, 4, 4, stateColor, false);
        String ord = String.format("ORDER %.0f m", order);
        g.drawString(font, ord, 4, 14, AMBER, false);
        String r = Math.abs(rate) < 0.05f ? "" : String.format("%s%.1f", rate > 0 ? "\u25bc" : "\u25b2", Math.abs(rate));
        g.drawString(font, r, (int) PANEL_W - 4 - font.width(r), 14, TEAL_DIM, false);

        // footer: water under the keel, masts, the helm's keys
        String keel = seen ? String.format("UNDER KEEL %.0f m", clearance) : "UNDER KEEL --";
        g.drawString(font, keel, 4, (int) bot + 4, seen && clearance < 6 ? RED : TEAL_DIM, false);
        g.drawString(font, boat.mastsUp() ? "MASTS UP" : "HIDDEN", 4, (int) bot + 14, boat.mastsUp() ? TEAL_DIM : TEAL, false);
        if (boat.safeDepth() < VirginiaEntity.MAX_DEPTH) {
            String max = String.format("HULL DAMAGED  MAX %.0f m", boat.safeDepth() * M_PER_BLOCK);
            g.drawString(font, max, (int) PANEL_W - 4 - font.width(max), (int) panelH + 3, RED, false);
        }
        boolean canLaunch = boat.getDepth() <= VirginiaEntity.LAUNCH_DEPTH;
        String vls = canLaunch ? "VLS READY" : "VLS TOO DEEP";
        g.drawString(font, vls, (int) PANEL_W - 4 - font.width(vls), (int) bot + 14, canLaunch ? TEAL_DIM : AMBER, false);
        String keys = "SHIFT dive  SPACE up";
        if (helm) g.drawString(font, keys, (int) (PANEL_W - font.width(keys)) / 2, (int) bot + 26, 0x99FFFFFF, false);
        g.pose().popPose();
        RenderSystem.disableBlend();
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
