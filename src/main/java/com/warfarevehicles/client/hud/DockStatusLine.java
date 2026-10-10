package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.init.ModKeyMappings;
import com.warfarevehicles.entity.ZumwaltEntity;
import org.jetbrains.annotations.Nullable;

/** The flare line of a helicopter near a Zumwalt: docking prompt or progress instead of flares. */
public final class DockStatusLine {

    private DockStatusLine() {
    }

    @Nullable
    public static String text(VehicleEntity heli) {
        if (!ZumwaltEntity.isHelicopter(heli)) return null;
        if (ZumwaltEntity.findDockingShip(heli) != null) {
            return "DOCKING... [" + ModKeyMappings.RELEASE_DECOY.getKey().getDisplayName().getString() + "] CANCEL";
        }
        if (ZumwaltEntity.findDockableShip(heli) != null) {
            return "DOCK WITH ZUMWALT [" + ModKeyMappings.RELEASE_DECOY.getKey().getDisplayName().getString() + "]";
        }
        return null;
    }
}
