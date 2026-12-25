package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.client.overlay.KillMessageOverlay;
import com.atsuishio.superbwarfare.tools.LivingKillRecord;
import com.warfarevehicles.client.hud.KillIcons;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** The kill feed shows the weapon that made the kill instead of the vehicle's one icon. */
@Mixin(value = KillMessageOverlay.class, remap = false)
public abstract class KillMessageOverlayMixin {

    @Inject(method = "getWeaponIcon", at = @At("HEAD"), cancellable = true)
    private void warfare_vehicles$weapon(LivingKillRecord record, CallbackInfoReturnable<ResourceLocation> cir) {
        ResourceLocation icon = KillIcons.of(record);
        if (icon != null) cir.setReturnValue(icon);
    }
}
