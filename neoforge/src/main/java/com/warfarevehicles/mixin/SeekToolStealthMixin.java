package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.tools.SeekTool;
import com.warfarevehicles.entity.Stealthy;
import com.warfarevehicles.entity.VirginiaEntity;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Every SBW seeker (vehicle missiles, guided anti-air, MANPADS, radars) picks its targets through
 * SeekTool.Builder, which runs each candidate through this filter: a cloaked
 * vehicle or a submerged submarine never passes it, so nothing can lock on to it. An uncloaked
 * stealth vehicle passes it most of the time, so locks on it keep breaking.
 */
@Mixin(value = SeekTool.Builder.class, remap = false)
public abstract class SeekToolStealthMixin {

    @org.spongepowered.asm.mixin.Shadow
    @org.spongepowered.asm.mixin.Final
    private Entity entity;

    @Inject(method = "evaluate$lambda$2", at = @At("HEAD"), cancellable = true)
    private static void warfare_vehicles$hideStealthed(SeekTool.Builder builder, Entity e,
                                                       CallbackInfoReturnable<Boolean> cir) {
        Entity seeker = ((SeekToolStealthMixin) (Object) builder).entity;
        if (seeker != null && seeker.getRootVehicle() instanceof ZumwaltEntity ship && ship.aimsAsroc(seeker)) {
            if (!ship.asrocSeeks(e)) cir.setReturnValue(false);
            return;
        }
        if (!Stealthy.hidden(e) && !Stealthy.slipsLock(e)) return;
        // a submarine's own crew find another one by sonar
        if (e instanceof VirginiaEntity && seeker != null && seeker.getRootVehicle() instanceof VirginiaEntity) return;
        cir.setReturnValue(false);
    }
}
