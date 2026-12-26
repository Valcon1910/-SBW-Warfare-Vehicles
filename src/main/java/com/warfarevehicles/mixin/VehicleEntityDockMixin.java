package com.warfarevehicles.mixin;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.FlightDeckShip;
import com.warfarevehicles.entity.FordEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * Near a ship with a free helipad, a helicopter's flare key docks it instead: the ship takes
 * the helicopter over the pad, lowers it and anchors it; pressing it again while docking cancels. The flare bit is cleared so no flares go
 * out. On the Gerald R. Ford's deck an airplane's jump key fires the catapult instead of working
 * its landing gear, until the key is let go. (The RAH-66, whose flare key is stealth, checks the same in its own processInput.)
 */
@Mixin(value = VehicleEntity.class, remap = false)
public abstract class VehicleEntityDockMixin {

    /** Flare key held last time, for our own press detection (SBW's decoy state is cleared below). */
    @Unique
    private boolean warfare_vehicles$flareHeld;

    @Unique
    private boolean warfare_vehicles$jumpHeld, warfare_vehicles$jumpTaken;

    @ModifyVariable(method = "processInput", at = @At("HEAD"), argsOnly = true)
    private short warfare_vehicles$dockOnFlareKey(short keys) {
        VehicleEntity self = (VehicleEntity) (Object) this;
        boolean jump = (keys & 0x10) != 0;
        if (jump && !warfare_vehicles$jumpHeld) {
            FordEntity carrier = FordEntity.holding(self);
            warfare_vehicles$jumpTaken = carrier != null && carrier.deck().jumpKey(self, true);
        }
        warfare_vehicles$jumpHeld = jump;
        if (jump && warfare_vehicles$jumpTaken) keys &= ~0x10;
        boolean flare = (keys & 0x40) != 0;
        boolean pressed = flare && !warfare_vehicles$flareHeld;
        warfare_vehicles$flareHeld = flare;
        if (!flare || self.level().isClientSide() || self instanceof RAH66Entity) return keys;
        if (pressed && FlightDeckShip.toggleDocking(self)) return (short) (keys & ~0x40);   // dock / cancel
        // while docking, the key never releases flares or smoke
        return FlightDeckShip.findDockingShip(self) != null ? (short) (keys & ~0x40) : keys;
    }
}
