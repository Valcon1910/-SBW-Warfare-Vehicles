package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.client.overlay.DecoyOverlayHelper;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.client.hud.StealthStatusLine;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.client.gui.GuiGraphics;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** The RAH-66 uses SBW's flare key for Stealth Mode: show its state instead of the flare line. */
@Mixin(value = DecoyOverlayHelper.class, remap = false)
public abstract class DecoyOverlayHelperMixin {

    @Inject(method = "renderThirdPersonDecoyInfo", at = @At("HEAD"), cancellable = true)
    private static void warfare_vehicles$thirdPerson(VehicleEntity entity, GuiGraphics graphics, int x, int y, int color, CallbackInfo ci) {
        String dock = com.warfarevehicles.client.hud.DockStatusLine.text(entity);
        if (dock != null) {
            graphics.drawString(net.minecraft.client.Minecraft.getInstance().font, dock, x, y, color, false);
            ci.cancel();
            return;
        }
        if (entity instanceof RAH66Entity rah66) {
            StealthStatusLine.draw(rah66, graphics, x, y, color);
            ci.cancel();
        }
    }

    @Inject(method = "renderFirstPersonDecoyInfo", at = @At("HEAD"), cancellable = true)
    private static void warfare_vehicles$firstPerson(VehicleEntity entity, GuiGraphics graphics, int y, int color, CallbackInfo ci) {
        String dock = com.warfarevehicles.client.hud.DockStatusLine.text(entity);
        if (dock != null) {
            var font = net.minecraft.client.Minecraft.getInstance().font;
            graphics.drawString(font, dock, -font.width(dock) / 2, y, color, false);
            ci.cancel();
            return;
        }
        if (entity instanceof RAH66Entity rah66) {
            StealthStatusLine.drawCentred(rah66, graphics, y, color);
            ci.cancel();
        }
    }
}
