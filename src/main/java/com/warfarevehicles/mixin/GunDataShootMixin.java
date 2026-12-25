package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.gun.ShootParameters;
import com.warfarevehicles.entity.KillWeapon;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Names the weapon while it fires, so its projectiles can be told apart in the kill feed. */
@Mixin(value = GunData.class, remap = false)
public abstract class GunDataShootMixin {

    private static final String SHOOT = "shoot(Lcom/atsuishio/superbwarfare/data/gun/ShootParameters;)V";

    @Inject(method = SHOOT, at = @At("HEAD"))
    private void warfare_vehicles$begin(ShootParameters parameters, CallbackInfo ci) {
        KillWeapon.begin(parameters);
    }

    @Inject(method = SHOOT, at = @At("RETURN"))
    private void warfare_vehicles$end(ShootParameters parameters, CallbackInfo ci) {
        KillWeapon.end();
    }
}
