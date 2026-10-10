package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.api.event.ClientVehicleFireEvent;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Remembers which weapon a Zumwalt fired last, so its kill-feed icon shows a missile or a gun. */
@Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
public final class ZumwaltClientEvents {

    private ZumwaltClientEvents() {
    }

    @SubscribeEvent
    public static void onVehicleFire(ClientVehicleFireEvent event) {
        if (!(event.getVehicle() instanceof ZumwaltEntity ship)) return;
        String name = event.getWeaponName();
        if (name == null) name = ship.getGunName(ship.getSeatIndex(event.getShooter()));
        ship.setLastFiredWeapon(name);
    }
}
