package com.warfarevehicles.entity;

import net.minecraft.world.entity.player.Player;

/** A vehicle with a system its pilot switches with the system key (ModKeys.PILOT_SYSTEM). */
public interface PilotSystem {

    /** The key was pressed in the pilot's seat (server). */
    void togglePilotSystem(Player pilot);
}
