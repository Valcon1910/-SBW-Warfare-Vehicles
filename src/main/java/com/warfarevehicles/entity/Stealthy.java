package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/** A vehicle with a cloak (RAH-66, Zumwalt); see {@link StealthSystem}. */
public interface Stealthy {

    /** Its cloak; null only while the entity is still being constructed. */
    @Nullable
    StealthSystem stealth();

    default boolean isStealthActive() {
        StealthSystem s = stealth();
        return s != null && s.cloaked();
    }

    /** Nothing shows ``e`` on radar or locks on to it: cloaked (and not glitching), or a submerged submarine. */
    static boolean hidden(Entity e) {
        return e instanceof Stealthy s && s.isStealthActive() && !s.stealth().glitching()
                || e instanceof VirginiaEntity boat && boat.isHidden();
    }

    /** A failing cloak is giving ``e`` away right now: radars paint it at once. */
    static boolean flashing(Entity e) {
        return e instanceof Stealthy s && s.isStealthActive() && s.stealth().glitching();
    }

    /** Uncloaked, but a seeker loses it at this moment. */
    static boolean slipsLock(Entity e) {
        return e instanceof Stealthy s && s.stealth() != null && s.stealth().slipsLock();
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
            sendAway(missile, v.lengthSqr() > 1e-6 ? v.normalize() : missile.getLookAngle());
        }
    }

    /** ``missile`` forgets its target and flies on along ``heading``. */
    static void sendAway(MissileProjectile missile, Vec3 heading) {
        missile.setTargetUUID("none");
        missile.setTargetPos(missile.position().add(heading.scale(4096)));
        missile.setDeltaMovement(heading.scale(missile.getDeltaMovement().length()));
        missile.setLostTarget(true);
    }
}
