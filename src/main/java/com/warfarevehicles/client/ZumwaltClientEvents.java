package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.api.event.ClientVehicleFireEvent;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Remembers which weapon a Zumwalt fired last, so its kill-feed icon shows a missile or a gun,
 * and keeps parked aircraft on the pad of the ship as this client sees it.
 */
@Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
public final class ZumwaltClientEvents {

    private ZumwaltClientEvents() {
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null || Minecraft.getInstance().isPaused()) return;
        for (Entity e : level.entitiesForRendering()) {
            if (e instanceof ZumwaltEntity ship) ship.pinToPad();
        }
    }

    @SubscribeEvent
    public static void onVehicleFire(ClientVehicleFireEvent event) {
        if (!(event.getVehicle() instanceof ZumwaltEntity ship)) return;
        String name = event.getWeaponName();
        if (name == null) name = ship.getGunName(ship.getSeatIndex(event.getShooter()));
        ship.setLastFiredWeapon(name);
    }
}
