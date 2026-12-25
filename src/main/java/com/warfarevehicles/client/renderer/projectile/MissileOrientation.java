package com.warfarevehicles.client.renderer.projectile;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/**
 * SBW's projectile renderer points the model along the entity's look angle (yaw / pitch), which
 * a missile never updates while it steers. Before drawing, set them from how the missile actually
 * moved this tick, so it noses over, banks into turns and climbs the way it flies.
 */
final class MissileOrientation {

    private MissileOrientation() {
    }

    static void faceMotion(Entity missile) {
        Vec3 moved = new Vec3(missile.getX() - missile.xo, missile.getY() - missile.yo, missile.getZ() - missile.zo);
        // Fresh out of the tube the server's position can pull it back for a tick: it never flies tail first.
        // (Only then: the velocity sent to clients is clipped, so it is off for fast rockets.)
        Vec3 v = missile.getDeltaMovement();
        if (moved.lengthSqr() < 1e-8 || moved.dot(v) < 0.5 * moved.length() * v.length()) moved = v;
        if (moved.lengthSqr() < 1e-8) return;
        Vec3 dir = moved.normalize();
        float yaw = (float) Math.toDegrees(Math.atan2(-dir.x, dir.z));
        float pitch = (float) Math.toDegrees(-Math.asin(Math.max(-1, Math.min(1, dir.y))));
        missile.setYRot(yaw);
        missile.setXRot(pitch);
        missile.yRotO = yaw;
        missile.xRotO = pitch;
    }
}
