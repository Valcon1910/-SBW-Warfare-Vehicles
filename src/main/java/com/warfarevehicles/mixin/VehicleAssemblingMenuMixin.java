package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.inventory.menu.VehicleAssemblingMenu;
import com.warfarevehicles.menu.ZumwaltHeliSpawnerMenu;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * SW's {@code assembleVehicle} is final, so the heli spawner can't override it.
 * Redirect SW's {@code AssembleVehicleMessage} to {@link ZumwaltHeliSpawnerMenu#assembleOnShip}.
 */
@Mixin(value = VehicleAssemblingMenu.class, remap = false)
public abstract class VehicleAssemblingMenuMixin {

    @Inject(method = "assembleVehicle", at = @At("HEAD"), cancellable = true)
    private void warfare_vehicles$assembleOnShip(ResourceLocation id, ServerPlayer player, CallbackInfo ci) {
        if ((Object) this instanceof ZumwaltHeliSpawnerMenu menu) {
            menu.assembleOnShip(id, player);
            ci.cancel();
        }
    }
}
