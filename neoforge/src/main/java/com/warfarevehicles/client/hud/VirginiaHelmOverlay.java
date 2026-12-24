package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.warfarevehicles.entity.Sonar;
import com.warfarevehicles.entity.VirginiaEntity;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.LayeredDraw;
import net.minecraft.util.Mth;
import net.minecraft.world.level.material.FogType;

import java.util.List;

/**
 * The rest of the Virginia's displays, drawn under the others: a compass tape for where the camera
 * looks (with the bow and everything the sonar hears marked on it), warnings under it, the
 * periscope's frame while zoomed in, and a red glow at the edges for a torpedo or a hit.
 */
public final class VirginiaHelmOverlay {

    private static final float TAPE_W = 150f, TAPE_H = 21f, TOP = 8f;
    /** Degrees shown across the tape, and knots at one block a tick (as the handling is scaled). */
    private static final float SPAN = 110f, KNOTS = 38.5f;
    private static final String[] POINTS = {"N", "NE", "E", "SE", "S", "SW", "W", "NW"};

    /** The hull's health last frame, and when it last took a hit and how hard (0..1). */
    private static float health = -1;
    private static int hitBoat;
    private static long hitAt;
    private static float hit;

    private VirginiaHelmOverlay() {
    }

    public static final LayeredDraw.Layer HELM = (graphics, deltaTracker) ->
            render(graphics, deltaTracker.getGameTimeDeltaPartialTick(true), graphics.guiWidth(), graphics.guiHeight());

    private static void render(GuiGraphics g, float pt, int w, int h) {
        VirginiaEntity boat = SubConsole.boat();
        if (boat == null) {
            health = -1;
            return;
        }
        Camera cam = Minecraft.getInstance().gameRenderer.getMainCamera();
        List<VirginiaSonarOverlay.Contact> contacts = VirginiaSonarOverlay.contacts(boat, pt);
        VirginiaSonarOverlay.Contact torpedo = null;
        for (VirginiaSonarOverlay.Contact c : contacts) {
            if (c.hostile() && (torpedo == null || c.distance() < torpedo.distance())) torpedo = c;
        }
        if (ClientEventHandler.zoomVehicle) periscope(g, w, h, cam);
        glow(g, w, h, boat, torpedo != null);
        tape(g, w / 2f, boat, pt, SubConsole.bearing(cam.getYRot()), contacts);
        warnings(g, w / 2f, TOP + TAPE_H + 19, boat, torpedo);
    }

    private static void tape(GuiGraphics g, float cx, VirginiaEntity boat, float pt, float look, List<VirginiaSonarOverlay.Contact> contacts) {
        float x0 = cx - TAPE_W / 2, y1 = TOP + TAPE_H, k = TAPE_W / SPAN;
        SubConsole.panel(g, x0, TOP, TAPE_W, TAPE_H);
        for (int d = (int) Math.ceil((look - SPAN / 2) / 5) * 5; d <= look + SPAN / 2; d += 5) {
            float off = d - look, x = cx + off * k, a = fade(off);
            int deg = Math.floorMod(d, 360);
            boolean major = deg % 15 == 0;
            RadarGfx.line(g, x, y1 - (major ? 6 : 3.5f), x, y1 - 1, major ? 1f : 2 * RadarGfx.px(),
                    RadarGfx.scaleAlpha(major ? SubConsole.TEAL : SubConsole.DIM, a));
            if (deg % 45 == 0 && a > 0.1f) SubConsole.text(g, POINTS[deg / 45], x, TOP + 4, 0.5f, RadarGfx.scaleAlpha(SubConsole.WHITE, a));
            else if (deg % 15 == 0 && a > 0.1f) SubConsole.text(g, String.format("%03d", deg), x, TOP + 4, 0.5f, RadarGfx.scaleAlpha(SubConsole.DIM, a));
        }
        for (VirginiaSonarOverlay.Contact c : contacts) {
            float x = cx + Mth.clamp(Mth.wrapDegrees(c.bearing() - look), -SPAN / 2, SPAN / 2) * k;
            int rgb = c.hostile() ? SubConsole.RED : c.torpedo() ? SubConsole.WHITE : SubConsole.AMBER;
            int col = RadarGfx.scaleAlpha(rgb, 0.4f + 0.6f * c.strength());
            RadarGfx.line(g, x, TOP + 1, x, y1 - 1, 3f, col & 0x50FFFFFF);
            RadarGfx.triangle(g, x - 3, TOP - 3, x + 3, TOP - 3, x, TOP + 1.5f, col);
        }
        // the bow, on the lower edge; the crosshair's own bearing in the middle
        float bow = SubConsole.bearing(boat.getViewYRot(pt));
        float bx = cx + Mth.clamp(Mth.wrapDegrees(bow - look), -SPAN / 2, SPAN / 2) * k;
        RadarGfx.triangle(g, bx - 3.5f, y1 + 4, bx + 3.5f, y1 + 4, bx, y1 - 1, SubConsole.WHITE);
        RadarGfx.line(g, cx, TOP + 1, cx, y1 - 1, 2 * RadarGfx.px(), 0xB0FFFFFF);

        SubConsole.text(g, String.format("HDG %03d", Math.round(bow) % 360), x0, y1 + 6, 0, SubConsole.TEAL);
        SubConsole.text(g, String.format("%.0f KN", Sonar.moved(boat) * KNOTS), x0 + TAPE_W, y1 + 6, 1, SubConsole.TEAL);
    }

    /** The tape's marks fade out towards its ends. */
    private static float fade(float off) {
        return Mth.clamp((SPAN / 2 - Math.abs(off)) / 9f, 0f, 1f);
    }

    private static void warnings(GuiGraphics g, float cx, float y, VirginiaEntity boat, VirginiaSonarOverlay.Contact torpedo) {
        if (torpedo != null) {
            y = banner(g, cx, y, String.format("TORPEDO  %03d  %d m", Math.round(torpedo.bearing()) % 360, Math.round(torpedo.distance())),
                    SubConsole.RED, SubConsole.blink(3));
        }
        if (boat.safeDepth() < VirginiaEntity.MAX_DEPTH) {
            y = banner(g, cx, y, String.format("HULL DAMAGED  MAX %.0f m", boat.safeDepth() * VirginiaDepthOverlay.M_PER_BLOCK), SubConsole.RED, false);
        }
        double under = boat.bottomClearance(8);
        if (under > 0.4 && under < 4 && boat.getDepth() > VirginiaEntity.SURFACED_DEPTH) banner(g, cx, y, "SHALLOW WATER", SubConsole.AMBER, false);
    }

    private static float banner(GuiGraphics g, float cx, float y, String s, int color, boolean lit) {
        float half = SubConsole.width(s) / 2 + 6;
        RadarGfx.line(g, cx - half, y + 6, cx + half, y + 6, 13f, lit ? color : 0xC0100404);
        RadarGfx.line(g, cx - half, y - 0.5f, cx + half, y - 0.5f, 2 * RadarGfx.px(), color);
        RadarGfx.line(g, cx - half, y + 12.5f, cx + half, y + 12.5f, 2 * RadarGfx.px(), color);
        SubConsole.text(g, s, cx, y + 2.5f, 0.5f, lit ? 0xFF200000 : color);
        return y + 17;
    }

    /** Zoomed in, the crew look through the photonics mast on the sail: a dark surround and its framing marks. */
    private static void periscope(GuiGraphics g, int w, int h, Camera cam) {
        float cx = w / 2f, cy = h / 2f, r = h * 0.47f;
        RadarGfx.ring(g, cx, cy, r + w / 2f, w, 0xFF000000, 0xFF000000);              // everything outside the lens
        RadarGfx.ring(g, cx, cy, r * 0.90f, r * 0.2f, 0x00000000, 0xE0000000);
        RadarGfx.ring(g, cx, cy, r, 2 * RadarGfx.px(), 0x805FE3D0);
        for (int d = 0; d < 360; d += 5) {
            RadarGfx.radial(g, cx, cy, d, r - (d % 30 == 0 ? 6 : 3), r - 1, 2 * RadarGfx.px(), d % 30 == 0 ? SubConsole.DIM : SubConsole.FAINT);
        }
        for (int i = -4; i <= 4; i++) {                                               // height marks for judging range
            if (i != 0) RadarGfx.line(g, cx - (i % 2 == 0 ? 4 : 2), cy + i * h * 0.045f, cx + (i % 2 == 0 ? 4 : 2), cy + i * h * 0.045f, 2 * RadarGfx.px(), SubConsole.DIM);
        }
        SubConsole.text(g, cam.getFluidInCamera() == FogType.WATER ? "MAST UNDER WATER" : "PHOTONICS MAST", cx, cy + r - 20, 0.5f, SubConsole.DIM);
    }

    /** Red at the edges of the screen: beating while a torpedo is in the water, a flash for a hit. */
    private static void glow(GuiGraphics g, int w, int h, VirginiaEntity boat, boolean torpedo) {
        long now = net.minecraft.Util.getMillis();
        float hp = boat.getHealth() / boat.getMaxHealth();
        if (health >= 0 && hitBoat == boat.getId() && health - hp > 0.004f) {
            hitAt = now;
            hit = Mth.clamp((health - hp) * 8f, 0.35f, 1f);
        }
        health = hp;
        hitBoat = boat.getId();
        float a = 0.42f * hit * Mth.clamp(1f - (now - hitAt) / 900f, 0f, 1f);
        if (torpedo) a = Math.max(a, 0.15f + 0.12f * (float) Math.sin(now * 0.0095));
        if (a < 0.01f) return;
        int c = RadarGfx.scaleAlpha(0xFFE01808, a), clear = c & 0x00FFFFFF;
        float d = h * 0.22f;
        RadarGfx.line(g, 0, h / 2f, d, h / 2f, h, c, clear);
        RadarGfx.line(g, w, h / 2f, w - d, h / 2f, h, c, clear);
        RadarGfx.line(g, w / 2f, 0, w / 2f, d, w, c, clear);
        RadarGfx.line(g, w / 2f, h, w / 2f, h - d, w, c, clear);
    }
}
