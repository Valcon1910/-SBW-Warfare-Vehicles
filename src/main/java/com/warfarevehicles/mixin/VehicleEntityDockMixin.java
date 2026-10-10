package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.ZumwaltEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * Near a Zumwalt with a free helipad, a helicopter's flare key docks it instead: the ship takes
 * the helicopter over the pad, lowers it and anchors it; pressing it again while docking cancels. The flare bit is cleared so no flares go
 * out. (The RAH-66, whose flare key is stealth, checks the same in its own processInput.)
 */
@Mixin(value = VehicleEntity.class, remap = false)
public abstract class VehicleEntityDockMixin {

    @ModifyVariable(method = "processInput", at = @At("HEAD"), argsOnly = true)
    private short warfare_vehicles$dockOnFlareKey(short keys) {
        VehicleEntity self = (VehicleEntity) (Object) this;
        if ((keys & 0x40) == 0 || self.level().isClientSide() || self instanceof RAH66Entity) return keys;
        if (!self.decoyInputDown() && ZumwaltEntity.toggleDocking(self)) {   // press: dock / cancel
            return (short) (keys & ~0x40);
        }
        return ZumwaltEntity.findDockingShip(self) != null ? (short) (keys & ~0x40) : keys;
    }
}
