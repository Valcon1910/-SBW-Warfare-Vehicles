package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.init.ModKeyMappings;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.Stealthy;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;

/**
 * The Stealth Mode line (RAH-66, Zumwalt), drawn where SBW draws its flare line under the crosshair
 * (they use the flare key for stealth), in the same style: HUD colour while ready or
 * active, red while reloading.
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

    private static String text(VehicleEntity vehicle) {
        Stealthy rah66 = (Stealthy) vehicle;
        String dock = DockStatusLine.text(vehicle);          // near a Zumwalt the key docks instead
        if (dock != null && !rah66.isStealthActive()) return dock;
        if (!rah66.isStealthActive() && rah66.stealthDamaged()) return "STEALTH OFFLINE";
        if (rah66.isStealthActive()) return "STEALTH ACTIVE " + seconds(rah66.getStealthTicks());
        if (rah66.getStealthCooldown() > 0) return "STEALTH RELOADING " + seconds(rah66.getStealthCooldown());
        return "STEALTH READY [" + ModKeyMappings.RELEASE_DECOY.getKey().getDisplayName().getString() + "]";
    }

    private static int color(VehicleEntity vehicle, int hudColor) {
        Stealthy rah66 = (Stealthy) vehicle;
        if (!rah66.isStealthActive() && rah66.stealthDamaged() && DockStatusLine.text(vehicle) == null) return 0xFF0000;
        if (!rah66.isStealthActive() && DockStatusLine.text(vehicle) != null) return hudColor;
        return !rah66.isStealthActive() && rah66.getStealthCooldown() > 0 ? 0xFF0000 : hudColor;
    }

    private static String seconds(int ticks) {
        return ((ticks + 19) / 20) + "s";
    }
}
