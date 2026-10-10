package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.init.ModKeyMappings;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;

/**
 * The RAH-66's Stealth Mode line, drawn where SBW draws its flare line under the crosshair
 * (the RAH-66 uses the flare key for stealth), in the same style: HUD colour while ready or
 * active, red while reloading.
 */
public final class StealthStatusLine {

    private StealthStatusLine() {}

    /** Draws the line with its left edge at x. */
    public static void draw(RAH66Entity rah66, GuiGraphics graphics, int x, int y, int color) {
        Font font = Minecraft.getInstance().font;
        graphics.drawString(font, text(rah66), x, y, color(rah66, color), false);
    }

    /** Draws the line centred on x = 0 (first-person HUD space). */
    public static void drawCentred(RAH66Entity rah66, GuiGraphics graphics, int y, int color) {
        Font font = Minecraft.getInstance().font;
        String text = text(rah66);
        graphics.drawString(font, text, -font.width(text) / 2, y, color(rah66, color), false);
    }

    private static String text(RAH66Entity rah66) {
        String dock = DockStatusLine.text(rah66);          // near a Zumwalt the key docks instead
        if (dock != null && !rah66.isStealthActive()) return dock;
        if (!rah66.isStealthActive() && rah66.stealthDamaged()) return "STEALTH OFFLINE";
        if (rah66.isStealthActive()) return "STEALTH ACTIVE " + seconds(rah66.getStealthTicks());
        if (rah66.getStealthCooldown() > 0) return "STEALTH RELOADING " + seconds(rah66.getStealthCooldown());
        return "STEALTH READY [" + ModKeyMappings.RELEASE_DECOY.getKey().getDisplayName().getString() + "]";
    }

    private static int color(RAH66Entity rah66, int hudColor) {
        if (!rah66.isStealthActive() && rah66.stealthDamaged() && DockStatusLine.text(rah66) == null) return 0xFF0000;
        if (!rah66.isStealthActive() && DockStatusLine.text(rah66) != null) return hudColor;
        return !rah66.isStealthActive() && rah66.getStealthCooldown() > 0 ? 0xFF0000 : hudColor;
    }

    private static String seconds(int ticks) {
        return ((ticks + 19) / 20) + "s";
    }
}
