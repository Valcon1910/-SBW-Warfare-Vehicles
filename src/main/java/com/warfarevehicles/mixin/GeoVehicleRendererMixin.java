package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.renderer.entity.GeoVehicleRenderer;
import com.atsuishio.superbwarfare.entity.vehicle.VehicleModelEntry;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.warfarevehicles.client.glass.GlassPass;
import com.warfarevehicles.client.lights.StrobeLights;
import com.warfarevehicles.client.rotorblur.RotorBlur;
import net.minecraft.client.renderer.MultiBufferSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Adds rotor blur, see-through glass and strobe lights to every vehicle drawn by SBW's Bedrock
 * vehicle renderer (SBW's own vehicles, this addon and other addons). Only SBW's own method names
 * are targeted, so no refmap is needed.
 */
@Mixin(value = GeoVehicleRenderer.class, remap = false)
public abstract class GeoVehicleRendererMixin {

    @Inject(method = "transformCustomModelPart", at = @At("TAIL"))
    private void warfare_vehicles$beforeMainPass(VehicleEntity entity, VehicleModelInstance instance, PoseStack poseStack,
                                                 float entityYaw, float partialTicks, CallbackInfo ci) {
        RotorBlur.applyVisibility(entity, instance);
        GlassPass.hideForMainPass(instance);
    }

    @SuppressWarnings("unchecked")
    @Inject(method = "renderEmissive", at = @At("HEAD"))
    private void warfare_vehicles$afterMainPass(VehicleEntity entity, VehicleModelInstance instance, float yaw, float partialTick,
                                                PoseStack poseStack, MultiBufferSource buffer, int packedLight, CallbackInfo ci) {
        VehicleModelEntry entry = ((GeoVehicleRenderer<VehicleEntity>) (Object) this).getCurrentModelEntry(poseStack, entity);
        GlassPass.render(entity, instance, entry, poseStack, buffer, packedLight);
        RotorBlur.renderDiscs(entity, instance, partialTick, poseStack, buffer, packedLight);
        StrobeLights.beforeEmissivePass(entity, instance, partialTick);
    }
}
