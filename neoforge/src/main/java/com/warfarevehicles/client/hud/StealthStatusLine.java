package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.init.ModKeyMappings;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.StealthSystem;
import com.warfarevehicles.entity.Stealthy;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;

/**
 * The cloak's line (RAH-66, Zumwalt), drawn where SBW draws its flare line under the crosshair
 * (their flare key switches the cloak off and on), in the same style: HUD colour while cloaked,
 * red while waiting, switched off or failing.
 */
public final class StealthStatusLine {

    private StealthStatusLine() {}

    /** Draws the line with its left edge at x. */
    public static void draw(VehicleEntity vehicle, GuiGraphics graphics, int x, int y, int color) {
        Font font = Minecraft.getInstance().font;
        graphics.drawString(font, text(vehicle), x, y, color(vehicle, color), false);
    }

    /** Draws the line centred on x = 0 (first-person HUD space). */
    public static void drawCentred(VehicleEntity vehicle, GuiGraphics graphics, int y, int color) {
        Font font = Minecraft.getInstance().font;
        String text = text(vehicle);
        graphics.drawString(font, text, -font.width(text) / 2, y, color(vehicle, color), false);
    }

    public static String text(VehicleEntity vehicle) {
        StealthSystem s = ((Stealthy) vehicle).stealth();
        String dock = DockStatusLine.text(vehicle);          // near a Zumwalt the key docks instead
        if (dock != null && !s.cloaked()) return dock;
        if (s.glitching()) return "CLOAK FAILING";
        if (s.cloaked()) return "CLOAKED";
        if (s.switchedOff()) return "CLOAK OFF [" + ModKeyMappings.RELEASE_DECOY.getKey().getDisplayName().getString() + "]";
        return s.secondsToCloak() > 0 ? "CLOAK IN " + s.secondsToCloak() + "s" : "CLOAKING";
    }

    public static int color(VehicleEntity vehicle, int hudColor) {
        StealthSystem s = ((Stealthy) vehicle).stealth();
        if (s.glitching()) return 0xFF0000;
        if (s.cloaked() || DockStatusLine.text(vehicle) != null) return hudColor;
        return s.secondsToCloak() > 0 || s.switchedOff() ? 0xFF0000 : hudColor;
    }
}
