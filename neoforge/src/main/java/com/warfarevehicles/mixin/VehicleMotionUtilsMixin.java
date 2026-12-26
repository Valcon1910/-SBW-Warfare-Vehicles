package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleMotionUtils;
import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** SBW vehicles lift whatever stands on them out of their boxes: not a whole warship they touch. */
@Mixin(value = VehicleMotionUtils.class, remap = false)
public abstract class VehicleMotionUtilsMixin {

    @Inject(method = "handleEntityObbCollision", at = @At("HEAD"), cancellable = true)
    private void warfare_vehicles$leaveShips(VehicleEntity vehicle, Entity entity, CallbackInfo ci) {
        if (entity instanceof WarshipEntity) ci.cancel();
    }
}
