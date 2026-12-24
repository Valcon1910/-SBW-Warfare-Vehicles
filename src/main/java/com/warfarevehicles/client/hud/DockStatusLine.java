package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.init.ModKeyMappings;
import com.warfarevehicles.entity.FlightDeckShip;
import org.jetbrains.annotations.Nullable;

/** The flare line of a helicopter near a ship with a helipad: docking prompt or progress instead of flares. */
public final class DockStatusLine {

    private DockStatusLine() {
    }

    @Nullable
    public static String text(VehicleEntity heli) {
        if (!FlightDeckShip.isHelicopter(heli)) return null;
        if (FlightDeckShip.findDockingShip(heli) != null) {
            return "DOCKING... [" + ModKeyMappings.RELEASE_DECOY.getKey().getDisplayName().getString() + "] CANCEL";
        }
        FlightDeckShip ship = FlightDeckShip.findDockableShip(heli);
        if (ship != null) {
            return "DOCK WITH " + ship.dockName() + " [" + ModKeyMappings.RELEASE_DECOY.getKey().getDisplayName().getString() + "]";
        }
        return null;
    }
}
