package com.warfarevehicles.entity;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/** A vehicle whose gunners' clients send, each tick, what their crosshair is on. */
public interface CrosshairAimed {

    /** ``seat``'s client should send where its camera aims. */
    boolean wantsAim(int seat);

    /** Where ``seat``'s gunner aims (world). */
    void setSeatAim(int seat, Vec3 aim);

    /** The same, with the target that gunner's sight has locked, if any. */
    default void setSeatAim(int seat, Vec3 aim, @Nullable Entity locked) {
        setSeatAim(seat, aim);
    }
}
