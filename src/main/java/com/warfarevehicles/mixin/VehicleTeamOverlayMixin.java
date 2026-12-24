package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.client.overlay.OverlayTraceHandler;
import com.atsuishio.superbwarfare.client.overlay.RenderContext;
import com.atsuishio.superbwarfare.client.overlay.VehicleTeamOverlay;
import com.warfarevehicles.entity.Stealthy;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** SBW shows the name, crew and health of a vehicle under the crosshair: not of one that can't be seen. */
@Mixin(value = VehicleTeamOverlay.class, remap = false)
public abstract class VehicleTeamOverlayMixin {

    @Inject(method = "render", at = @At("HEAD"), cancellable = true)
    private void warfare_vehicles$notWhileCloaked(RenderContext context, CallbackInfo ci) {
        if (OverlayTraceHandler.cameraEntity instanceof Stealthy s && s.isStealthActive()) ci.cancel();
    }
}
