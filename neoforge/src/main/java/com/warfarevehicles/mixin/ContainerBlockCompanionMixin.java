package com.warfarevehicles.mixin;

import com.warfarevehicles.entity.CrateSize;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Rectangular free-space check before a crate unpacks (SBW checks a square from the entity size). */
@Pseudo
@Mixin(targets = "com.atsuishio.superbwarfare.block.ContainerBlock$Companion", remap = false)
public abstract class ContainerBlockCompanionMixin {

    @Inject(method = "canOpen", at = @At("HEAD"), cancellable = true)
    private void warfare_vehicles$canOpen(Level level, BlockPos pos, EntityType<?> entityType, CompoundTag tag,
                                          CallbackInfoReturnable<Boolean> cir) {
        if (entityType == null) return;
        CrateSize size = CrateSize.forType(EntityType.getKey(entityType).toString());
        if (size != null) cir.setReturnValue(size.hasRoom(level, pos));
    }
}
