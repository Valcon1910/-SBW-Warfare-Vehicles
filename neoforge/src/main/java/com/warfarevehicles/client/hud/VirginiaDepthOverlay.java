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
    /** Half the tape's span (metres) and half its height (GUI units). */
    private static final float SPAN_M = 25f, HALF_H = 80f;
    private static final int TEAL = 0xFF5FE3D0, TEAL_DIM = 0x995FE3D0, AMBER = 0xFFFFB347, RED = 0xFFFF5040,
            WHITE = 0xFFFFFFFF, PANEL = 0x88000000, SKY = 0x405FB8E3, BOTTOM = 0xAA6B4A2B, BOTTOM_LINE = 0xFFC08A50;

    private static void render(GuiGraphics g, float pt, int w, int h) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui) return;
        if (!(mc.player.getVehicle() instanceof VirginiaEntity boat)) return;
        Font font = mc.font;

        double lerpY = Mth.lerp(pt, boat.yo, boat.getY());
        float depth = (float) ((boat.getDepth() + boat.getY() - lerpY) * M_PER_BLOCK);
        float order = (float) (boat.getOrderedDepth() * M_PER_BLOCK);
        float rate = (float) ((boat.getY() - boat.yo) * -20 * M_PER_BLOCK);             // m/s, + = descending
        float clearance = (float) (boat.bottomClearance(48) * M_PER_BLOCK);
        boolean seen = clearance < 48 * M_PER_BLOCK;
        float k = HALF_H / SPAN_M;                                                      // GUI units per metre

        float x = w - 64, cy = h / 2f, top = cy - HALF_H, bot = cy + HALF_H;
        RenderSystem.enableBlend();
        g.fill((int) x - 50, (int) top - 26, (int) x + 54, (int) bot + 50, PANEL);

        // water above the surface line, and the bottom below the keel
        float surfaceY = cy - depth * k;
        if (surfaceY > top) g.fill((int) x - 4, (int) top, (int) x + 50, (int) Math.min(bot, surfaceY), SKY);
        if (seen) {
            float bottomM = depth + 8.8f + clearance;                                   // keel is 8.8 m down
            float by = cy + (bottomM - depth) * k;
            if (by < bot) {
                g.fill((int) x - 4, (int) Math.max(top, by), (int) x + 50, (int) bot, BOTTOM);
                float y0 = Math.max(top, by);
                for (float s = -4 - (bot - y0); s < 50; s += 6) {                       // 45° hatching
                    float t0 = Math.max(0, -4 - s), t1 = Math.min(bot - y0, 50 - s);
                    if (t1 > t0) RadarGfx.line(g, x + s + t0, bot - t0, x + s + t1, bot - t1, RadarGfx.px(), 0x55C08A50);
                }
                RadarGfx.line(g, x - 4, by, x + 50, by, 1f, BOTTOM_LINE);
            }
        }
        if (surfaceY >= top && surfaceY <= bot) {
            RadarGfx.line(g, x - 4, surfaceY, x + 50, surfaceY, 1f, 0xFF9AD8FF);
            g.drawString(font, "SURFACE", (int) x + 8, (int) surfaceY - 9, 0xFF9AD8FF, false);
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
        RadarGfx.triangle(g, x + 34, oy, x + 44, oy - 5, x + 44, oy + 5, AMBER);
        RadarGfx.line(g, x + 1, oy, x + 34, oy, RadarGfx.px() * 2, AMBER);
        if (off) {
            float dir = oy <= top ? -1 : 1;
            RadarGfx.triangle(g, x + 39, oy + dir * 12, x + 35, oy + dir * 6, x + 43, oy + dir * 6, AMBER);
        }

        // the boat's depth at the fixed pointer
        RadarGfx.triangle(g, x - 1, cy, x - 9, cy - 5, x - 9, cy + 5, WHITE);
        String now = String.format("%.0f m", depth);
        g.fill((int) x - 48, (int) cy - 7, (int) x - 10, (int) cy + 7, 0xCC000000);
        g.drawString(font, now, (int) x - 12 - font.width(now), (int) cy - 4, WHITE, false);

        // header: ordered depth and the rate
        g.drawString(font, "DEPTH", (int) x - 46, (int) top - 22, TEAL, false);
        String ord = String.format("ORDER %.0f m", order);
        g.drawString(font, ord, (int) x + 52 - font.width(ord), (int) top - 22, AMBER, false);
        String r = Math.abs(rate) < 0.05f ? "STEADY" : String.format("%s %.1f m/s", rate > 0 ? "DOWN" : "UP", Math.abs(rate));
        g.drawString(font, r, (int) x - 46, (int) top - 11, TEAL_DIM, false);

        // footer: state, water under the keel, masts, keys
        String state = state(boat, depth, order, clearance);
        int stateColor = state.equals("ON THE BOTTOM") ? RED : state.equals("SURFACED") ? 0xFF9AD8FF : TEAL;
        g.drawString(font, state, (int) x + 2 - font.width(state) / 2, (int) bot + 6, stateColor, false);
        String keel = seen ? String.format("UNDER KEEL %.0f m", clearance) : "UNDER KEEL --";
        g.drawString(font, keel, (int) x + 2 - font.width(keel) / 2, (int) bot + 17,
                seen && clearance < 6 ? RED : TEAL_DIM, false);
        String masts = boat.mastsUp() ? "MASTS RAISED" : "MASTS HOUSED";
        g.drawString(font, masts, (int) x + 2 - font.width(masts) / 2, (int) bot + 28, TEAL_DIM, false);
        if (boat.getSeatIndex(mc.player) == 0) {
            String keys = "[SHIFT] DIVE  [SPACE] UP";
            g.drawString(font, keys, (int) x + 2 - font.width(keys) / 2, (int) bot + 39, 0x88FFFFFF, false);
        }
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
