package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.client.screens.VehicleAssemblingScreen;
import com.atsuishio.superbwarfare.recipe.vehicle.VehicleAssemblingRecipe;
import com.warfarevehicles.client.screens.ZumwaltHeliSpawnerScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * SW's {@code calculateMaterialCount} is final, so the heli spawner screen can't override it.
 * Lets {@link ZumwaltHeliSpawnerScreen} add ship inventory and crates to the counts afterwards.
 */
@Mixin(value = VehicleAssemblingScreen.class, remap = false)
public abstract class VehicleAssemblingScreenMixin {

    @Inject(method = "calculateMaterialCount", at = @At("TAIL"))
    private void warfare_vehicles$addShipCounts(VehicleAssemblingRecipe recipe, CallbackInfo ci) {
        if ((Object) this instanceof ZumwaltHeliSpawnerScreen screen) {
            screen.addShipAndCrateCounts(recipe);
        }
    }
}
