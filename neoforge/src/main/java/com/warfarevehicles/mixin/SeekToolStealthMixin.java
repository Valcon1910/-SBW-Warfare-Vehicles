package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.tools.SeekTool;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Every SBW seeker (vehicle missiles, guided anti-air, MANPADS, radars) picks its targets through
 * SeekTool.Builder, which runs each candidate through this filter: an RAH-66 in Stealth Mode
 * never passes it, so nothing can lock on to it.
 */
@Mixin(value = SeekTool.Builder.class, remap = false)
public abstract class SeekToolStealthMixin {

    @Inject(method = "evaluate$lambda$2", at = @At("HEAD"), cancellable = true)
    private static void warfare_vehicles$hideStealthed(SeekTool.Builder builder, Entity e,
                                                       CallbackInfoReturnable<Boolean> cir) {
        if (e instanceof RAH66Entity rah && rah.isStealthActive()) cir.setReturnValue(false);
    }
}
