package com.warfarevehicles.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.settings.KeyConflictContext;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.lwjgl.glfw.GLFW;

/** The mod's key bindings. */
public final class ModKeys {

    public static final String CATEGORY = "key.categories.warfare_vehicles";
    /** Zumwalt driver: open / close the stern boat-bay door. */
    public static final KeyMapping STERN_DOOR = new KeyMapping("key.warfare_vehicles.stern_door",
            KeyConflictContext.IN_GAME, InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_G, CATEGORY);

    private ModKeys() {
    }

    @Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static final class Registration {
        @SubscribeEvent
        public static void register(RegisterKeyMappingsEvent event) {
            event.register(STERN_DOOR);
        }
    }

    @Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
    public static final class Handler {
        @SubscribeEvent
        public static void onClientTick(TickEvent.ClientTickEvent event) {
            if (event.phase != TickEvent.Phase.END) return;
            Minecraft mc = Minecraft.getInstance();
            // driver, helipad and boarding seats have no first-person view of their own
            if (mc.player != null && mc.player.getVehicle() instanceof ZumwaltEntity ship
                    && mc.options.getCameraType().isFirstPerson()) {
                int seat = ship.getSeatIndex(mc.player);
                if (seat == ZumwaltEntity.SEAT_DRIVER || seat == ZumwaltEntity.SEAT_SPAWNER
                        || seat == ZumwaltEntity.SEAT_AUTOMOUNT) {
                    mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
                }
            }
            while (STERN_DOOR.consumeClick()) {
                if (mc.player != null && mc.player.getVehicle() instanceof ZumwaltEntity ship
                        && ship.getSeatIndex(mc.player) == ZumwaltEntity.SEAT_DRIVER) {
                    ModNetwork.CHANNEL.sendToServer(new ModNetwork.ToggleSternDoor());
                }
            }
        }
    }
}
