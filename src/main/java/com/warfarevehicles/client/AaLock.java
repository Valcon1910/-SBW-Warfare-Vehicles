package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.monster.Phantom;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Lock-on for a warship's anti-aircraft gunners (this client). Putting the crosshair on something
 * flying locks it; while locked the guns are laid ahead of it (where their shells will meet it),
 * whatever the gunner looks at, until the crosshair swings well away or the target is lost.
 */
public final class AaLock {

    /** Within this angle of the crosshair a target locks; beyond the second the lock breaks. */
    private static final double LOCK_DEG = 4.0, BREAK_DEG = 30.0;
    private static final double RANGE = 450.0;

    @Nullable
    private static Entity target;

    private AaLock() {
    }

    /** Where the AA guns of ``ship`` should be laid (``fallback`` is the crosshair point). */
    public static Vec3 aim(Minecraft mc, WarshipEntity ship, double shellSpeed, Vec3 fallback) {
        Vec3 eye = mc.gameRenderer.getMainCamera().getPosition();
        Vec3 look = new Vec3(mc.gameRenderer.getMainCamera().getLookVector());
        if (target != null && (!target.isAlive() || target.isRemoved() || target.level() != ship.level()
                || target.distanceTo(ship) > RANGE * 1.2 || angle(look, center(target).subtract(eye)) > BREAK_DEG)) {
            unlock(mc);
        }
        if (target == null) {
            Entity best = null;
            double bestAngle = LOCK_DEG;
            for (Entity e : ship.level().getEntities(ship, new AABB(eye, eye).inflate(RANGE), AaLock::isAir)) {
                if (e.getRootVehicle() == ship || e == mc.player) continue;
                double a = angle(look, center(e).subtract(eye));
                if (a < bestAngle) {
                    bestAngle = a;
                    best = e;
                }
            }
            if (best != null) {
                target = best;
                mc.player.displayClientMessage(Component.translatable("tips.warfare_vehicles.aa_locked", best.getDisplayName()), true);
                mc.player.playSound(SoundEvents.NOTE_BLOCK_PLING.value(), 0.6f, 1.6f);
            }
        }
        if (target == null) return fallback;
        // lead: where it will be when a shell gets there (two passes on the flight time)
        Vec3 p = center(target);
        Vec3 v = new Vec3(target.getX() - target.xo, target.getY() - target.yo, target.getZ() - target.zo);
        Vec3 from = ship.position();
        Vec3 at = p;
        for (int k = 0; k < 2; k++) at = p.add(v.scale(at.distanceTo(from) / shellSpeed));
        return at;
    }

    public static boolean hasLock() {
        return target != null;
    }

    public static void unlock(Minecraft mc) {
        if (target != null && mc.player != null) {
            mc.player.displayClientMessage(Component.translatable("tips.warfare_vehicles.aa_lost"), true);
        }
        target = null;
    }

    private static Vec3 center(Entity e) {
        return e.getBoundingBox().getCenter();
    }

    private static double angle(Vec3 a, Vec3 b) {
        double l = a.length() * b.length();
        return l < 1e-9 ? 180 : Math.toDegrees(Math.acos(Math.max(-1, Math.min(1, a.dot(b) / l))));
    }

    static boolean isAir(Entity e) {
        if (!e.isAlive()) return false;
        if (e instanceof VehicleEntity v) {
            VehicleType t = v.getVehicleType();
            return (t == VehicleType.HELICOPTER || t == VehicleType.AIRPLANE || t == VehicleType.DRONE
                    || t == VehicleType.AIRSHIP) && !v.onGround();
        }
        if (e instanceof MissileProjectile || e instanceof Phantom) return true;
        return e instanceof Player p && p.isFallFlying();
    }
}
