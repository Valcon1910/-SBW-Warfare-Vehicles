package com.warfarevehicles.mixin;

import com.warfarevehicles.entity.WarshipCollision;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.List;

/**
 * A server that forbids flying kicks players with no block under them for four seconds. A warship's
 * deck holds them up as blocks do, so standing on one is not floating.
 */
@Mixin(ServerGamePacketListenerImpl.class)
public abstract class ServerGamePacketListenerMixin {

    @Inject(method = "noBlocksAround", at = @At("RETURN"), cancellable = true)
    private void warfareVehicles$standsOnDeck(Entity entity, CallbackInfoReturnable<Boolean> cir) {
        if (cir.getReturnValueZ() && !WarshipCollision.withHulls(entity.level(), entity,
                entity.getBoundingBox().inflate(0.0625).expandTowards(0, -0.55, 0), List.of()).isEmpty()) {
            cir.setReturnValue(false);
        }
    }
}
