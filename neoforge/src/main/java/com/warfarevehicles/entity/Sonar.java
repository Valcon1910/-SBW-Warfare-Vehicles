package com.warfarevehicles.entity;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/**
 * Passive sonar of the Virginia and the Zumwalt: how far off something in the water is heard. A
 * ship under way is heard far off, one lying still only close by, and the listener's own speed
 * drowns out the faint ones.
 */
public final class Sonar {

    /** Heard this far off (blocks) when silent, and this much further at 0.8 blocks a tick (a destroyer flat out). */
    private static final double QUIET_RANGE = 70, NOISE_RANGE = 430;
    /** Share of the range lost to the listener's own flow noise at full speed. */
    private static final double SELF_NOISE = 0.65;

    private Sonar() {
    }

    /** Distance (blocks) at which something lying still and silent hears ``source``. */
    public static double loudness(Entity source) {
        return QUIET_RANGE + NOISE_RANGE * Math.min(1, moved(source) / 0.8);
    }

    /** Distance (blocks) at which ``listener`` hears ``source``. */
    public static double range(Entity listener, Entity source) {
        return loudness(source) * (1 - SELF_NOISE * Math.min(1, moved(listener) / 0.65));
    }

    public static boolean hears(Entity listener, Entity source) {
        return Math.hypot(source.getX() - listener.getX(), source.getZ() - listener.getZ()) <= range(listener, source);
    }

    /** Blocks moved over the last tick. */
    public static double moved(Entity e) {
        return new Vec3(e.getX() - e.xo, 0, e.getZ() - e.zo).length();
    }
}
