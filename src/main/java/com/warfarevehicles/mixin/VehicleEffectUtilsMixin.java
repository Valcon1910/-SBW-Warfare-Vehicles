package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleEffectUtils;
import com.warfarevehicles.client.fx.DamageFx;
import com.warfarevehicles.entity.KillWeapon;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * SBW lets the smoke and fire of a badly damaged vehicle rise round its origin, which on a long
 * ship or aircraft is a spot in the middle, often outside the hull. The mod's vehicles burn where
 * they are hit instead (DamageFx); SBW's sounds and warnings stay.
 */
@Mixin(value = VehicleEffectUtils.class, remap = false)
public abstract class VehicleEffectUtilsMixin {

    @Inject(method = "lowHealthWarning", at = @At("HEAD"))
    private static void warfare_vehicles$burn(VehicleEntity vehicle, CallbackInfo ci) {
        if (vehicle.level().isClientSide() && KillWeapon.ours(vehicle)) DamageFx.tick(vehicle);
    }

    @Redirect(method = {"lowHealthWarning", "playLowHealthParticle"}, at = @At(value = "INVOKE",
            target = "Lcom/atsuishio/superbwarfare/entity/vehicle/utils/VehicleEffectUtils;addRandomParticle(Lcom/atsuishio/superbwarfare/entity/vehicle/base/VehicleEntity;Lnet/minecraft/core/particles/ParticleOptions;Lnet/minecraft/world/phys/Vec3;FLnet/minecraft/world/level/Level;FI)V"))
    private static void warfare_vehicles$notInTheMiddle(VehicleEntity vehicle, ParticleOptions particle, Vec3 pos, float spread,
                                                        Level level, float speed, int count) {
        if (!KillWeapon.ours(vehicle)) VehicleEffectUtils.addRandomParticle(vehicle, particle, pos, spread, level, speed, count);
    }
}
