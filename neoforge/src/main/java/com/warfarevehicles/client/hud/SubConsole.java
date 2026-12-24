package com.warfarevehicles.client.hud;

import com.warfarevehicles.entity.VirginiaEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import org.jetbrains.annotations.Nullable;

/** The common look of the submarine's displays: dark glass panels with thin teal edges, and small sharp text. */
final class SubConsole {

    static final int TEAL = 0xFF5FE3D0, DIM = 0xA05FE3D0, FAINT = 0x385FE3D0, AMBER = 0xFFFFB347, RED = 0xFFFF5040,
            WHITE = 0xFFF2FFFC, SURFACE = 0xFF9AD8FF;

    private SubConsole() {
    }

    /** The submarine the player is aboard, while its displays are to be drawn. */
    @Nullable
    static VirginiaEntity boat() {
        Minecraft mc = Minecraft.getInstance();
        return mc.player != null && mc.level != null && !mc.options.hideGui
                && mc.player.getVehicle() instanceof VirginiaEntity v ? v : null;
    }

    static void panel(GuiGraphics g, float x, float y, float w, float h) {
        float px = RadarGfx.px(), x1 = x + w, y1 = y + h;
        RadarGfx.line(g, x + w / 2, y, x + w / 2, y1, w, 0xB4061420, 0xC402070D);
        RadarGfx.line(g, x, y, x1, y, px, FAINT);
        RadarGfx.line(g, x, y1, x1, y1, px, FAINT);
        RadarGfx.line(g, x, y, x, y1, px, FAINT);
        RadarGfx.line(g, x1, y, x1, y1, px, FAINT);
        for (int i = 0; i < 4; i++) {                                        // brighter corners
            float cx = i % 2 == 0 ? x : x1, cy = i < 2 ? y : y1, sx = i % 2 == 0 ? 5 : -5, sy = i < 2 ? 5 : -5;
            RadarGfx.line(g, cx, cy, cx + sx, cy, 2 * px, DIM);
            RadarGfx.line(g, cx, cy, cx, cy + sy, 2 * px, DIM);
        }
    }

    /** About three quarters of the normal size, but always whole screen pixels so the letters stay even. */
    private static float small() {
        double gui = Math.max(1, Minecraft.getInstance().getWindow().getGuiScale());
        return (float) (Math.max(1, Math.round(gui * 0.75)) / gui);
    }

    static float width(String s) {
        return Minecraft.getInstance().font.width(s) * small();
    }

    /** ``align``: 0 starts at x, 0.5 is centred on it, 1 ends at it. ``y`` is the top of the letters. */
    static void text(GuiGraphics g, String s, float x, float y, float align, int argb) {
        float k = small(), px = RadarGfx.px();
        g.pose().pushPose();
        g.pose().translate(Math.round((x - width(s) * align) / px) * px, Math.round(y / px) * px, 0);
        g.pose().scale(k, k, 1f);
        g.drawString(Minecraft.getInstance().font, s, 0, 0, argb, true);
        g.pose().popPose();
    }

    /** Compass bearing (degrees, 0 north) of a Minecraft yaw. */
    static float bearing(float yaw) {
        return net.minecraft.util.Mth.positiveModulo(yaw + 180f, 360f);
    }

    /** On and off, ``hz`` times a second. */
    static boolean blink(double hz) {
        return (long) (net.minecraft.Util.getMillis() * hz / 500.0) % 2 == 0;
    }
}
