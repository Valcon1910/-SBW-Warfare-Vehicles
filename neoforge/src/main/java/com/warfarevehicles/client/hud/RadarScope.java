package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;

/** The look shared by the RAH-66 and Zumwalt radar scopes (only the colours and labels differ). */
final class RadarScope {

    private RadarScope() {}

    /** Scope colours: ``accent`` for rings, sweep and text; background shading centre -> edge. */
    record Style(int accent, int bgCentre, int bgEdge) {}

    static final Style GREEN = new Style(0x3CFF78, 0xE0031208, 0xC0010703);
    static final Style TEAL = new Style(0x5FE3D0, 0xE0051A22, 0xC802080E);
    static final Style BLUE = new Style(0x36C8FF, 0xE0031420, 0xC0010811);

    static int col(int rgb, int alpha, float k) {
        return RadarGfx.scaleAlpha((alpha << 24) | (rgb & 0xFFFFFF), k);
    }

    /**
     * Scope face: shaded disc, bezel, range rings, bearing ticks, crosshair and the heading mark.
     * ``rot`` turns the bearing markings (a faulty set loses its heading).
     */
    static void face(GuiGraphics g, float cx, float cy, float r, Style s, float a, float rot) {
        float px = RadarGfx.px();
        RadarGfx.disc(g, cx, cy, r, RadarGfx.scaleAlpha(s.bgCentre(), a), RadarGfx.scaleAlpha(s.bgEdge(), a));
        RadarGfx.glow(g, cx, cy, r * 0.55f, col(s.accent(), 0x18, a));                 // faint phosphor glow
        RadarGfx.ring(g, cx, cy, r / 3f, px, col(s.accent(), 0x40, a));
        RadarGfx.ring(g, cx, cy, 2 * r / 3f, px, col(s.accent(), 0x40, a));
        for (int k = 0; k < 4; k++) {                                                   // crosshair
            RadarGfx.radial(g, cx, cy, rot + 90 * k, 2f, r - 1f, px, col(s.accent(), 0x30, a));
        }
        for (int deg = 0; deg < 360; deg += 10) {                                        // bearing ticks
            boolean major = deg % 30 == 0;
            RadarGfx.radial(g, cx, cy, rot + deg, r - (major ? 3.5f : 2f), r - 0.5f, major ? 2 * px : px,
                    col(s.accent(), major ? 0xC0 : 0x60, a));
        }
        RadarGfx.ring(g, cx, cy, r, 1.6f, col(s.accent(), 0xFF, a), col(s.accent(), 0x60, a));   // bezel
        RadarGfx.ring(g, cx, cy, r + 1.4f, 1.2f, col(0x000000, 0x90, a), col(0x000000, 0x00, a)); // drop shadow
        // heading mark over the top of the bezel
        float top = cy - r - 1.2f;
        RadarGfx.triangle(g, cx - 2.6f, top - 3.2f, cx + 2.6f, top - 3.2f, cx, top + 0.6f, col(s.accent(), 0xFF, a));
    }

    /** The beam and its fading trail. */
    static void sweep(GuiGraphics g, float cx, float cy, float r, float angle, Style s, float a) {
        RadarGfx.sweep(g, cx, cy, r - 1f, angle, 70f, col(s.accent(), 0x70, a));
        RadarGfx.radial(g, cx, cy, angle, 0f, r - 1f, 1.2f * RadarGfx.px() + 0.4f, col(s.accent(), 0xE0, a));
    }

    /** Own-ship marker: a small arrowhead pointing along the heading, with a glow. */
    static void self(GuiGraphics g, float cx, float cy, Style s, float a) {
        RadarGfx.glow(g, cx, cy, 4f, col(s.accent(), 0x60, a));
        RadarGfx.triangle(g, cx, cy - 2.6f, cx + 1.9f, cy + 2f, cx - 1.9f, cy + 2f, col(0xFFFFFF, 0xFF, a));
    }

    /** A contact: SBW's symbol for its category (helicopter, plane, ship...) on a soft glow. */
    static void contact(GuiGraphics g, VehicleType type, float x, float y, float a) {
        int tint = type == VehicleType.BOAT ? 0xFFC040 : 0xFF5050;     // ships amber, aircraft red
        RadarGfx.glow(g, x, y, 5f, col(tint, 0x70, a));
        RadarGfx.logo(g, RadarGfx.badgeFor(type), x, y, 8f, 0xFFFFFF, a);
    }

    /** Label under the scope: ``title`` on the left, ``range`` on the right, small text. */
    static void labels(GuiGraphics g, float cx, float cy, float r, String title, int titleRgb, String range, Style s, float a) {
        Font font = Minecraft.getInstance().font;
        float y = cy + r + 4f;
        g.pose().pushPose();
        g.pose().translate(cx - r, y, 0);
        g.pose().scale(0.75f, 0.75f, 1f);
        g.drawString(font, title, 0, 0, col(titleRgb, 0xFF, a), true);
        g.pose().popPose();
        g.pose().pushPose();
        g.pose().translate(cx + r - font.width(range) * 0.75f, y, 0);
        g.pose().scale(0.75f, 0.75f, 1f);
        g.drawString(font, range, 0, 0, col(s.accent(), 0xA0, a), true);
        g.pose().popPose();
    }
}
