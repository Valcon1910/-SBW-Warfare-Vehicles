package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/**
 * A vehicle with a Stealth Mode (RAH-66, Zumwalt): while active, seekers and radars can't find
 * it and missiles already homing on it lose it. Switched on with SBW's flare key.
 */
public interface Stealthy {

    boolean isStealthActive();

    /** Nothing shows ``e`` on radar or locks on to it: Stealth Mode is on, or it is a submerged submarine. */
    static boolean hidden(Entity e) {
        return e instanceof Stealthy s && s.isStealthActive() || e instanceof VirginiaEntity boat && boat.isHidden();
    }

    /** Ticks of stealth left while active. */
    int getStealthTicks();

    /** Ticks until it can be switched on again (counted from activation). */
    int getStealthCooldown();

    /** Too damaged to go stealthy. */
    default boolean stealthDamaged() {
        return false;
    }

    /**
     * Missiles homing on ``self`` within ``range`` blocks lose it: their target is dropped and
     * they fly on along their current heading.
     */
    static void shakeOffMissiles(Entity self, double range) {
        String me = self.getStringUUID();
        for (MissileProjectile missile : self.level().getEntitiesOfClass(MissileProjectile.class,
                self.getBoundingBox().inflate(range), m -> me.equals(m.getTargetUUID()))) {
            Vec3 v = missile.getDeltaMovement();
            Vec3 heading = v.lengthSqr() > 1e-6 ? v.normalize() : missile.getLookAngle();
            missile.setTargetUUID("none");
            missile.setTargetPos(missile.position().add(heading.scale(4096)));
            missile.setLostTarget(true);
        }
    }
}
