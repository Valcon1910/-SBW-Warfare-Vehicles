package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.event.ClientEventHandler;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Anti-aircraft laying on SBW's own lock (the CIWS SeekWeaponInfo on the weapon: hold the vehicle
 * seek key on a target until it locks). While SBW holds a lock, the guns are laid ahead of the
 * locked target, where their shells will meet it; otherwise on the crosshair point.
 */
public final class AaLock {

    private AaLock() {
    }

    /** The target the player's sight holds locked, or null. */
    @Nullable
    public static Entity target(Entity ship) {
        Entity target = ClientEventHandler.lockOnVehicle ? ClientEventHandler.lockingEntityVehicle : null;
        return target == null || !target.isAlive() || target.level() != ship.level() ? null : target;
    }

    public static Vec3 aim(Entity ship, double shellSpeed, Vec3 fallback) {
        Entity target = target(ship);
        if (target == null) return fallback;
        Vec3 p = target.getBoundingBox().getCenter();
        Vec3 v = new Vec3(target.getX() - target.xo, target.getY() - target.yo, target.getZ() - target.zo);
        Vec3 at = p;
        for (int k = 0; k < 2; k++) at = p.add(v.scale(at.distanceTo(ship.position()) / shellSpeed));
        return at;
    }
}
