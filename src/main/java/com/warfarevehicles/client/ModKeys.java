package com.warfarevehicles.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.FlightDeckShip;
import com.warfarevehicles.entity.PilotSystem;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.settings.KeyConflictContext;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.lwjgl.glfw.GLFW;

/** The mod's key bindings. */
public final class ModKeys {

    public static final String CATEGORY = "key.categories.warfare_vehicles";
    /** At the helm: open / close the Zumwalt's stern door or the Independence's hangar doors. */
    public static final KeyMapping STERN_DOOR = new KeyMapping("key.warfare_vehicles.stern_door",
            KeyConflictContext.IN_GAME, InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_G, CATEGORY);

    /** At the Independence's helm: lower / raise the side ramp of the mission bay. */
    public static final KeyMapping SIDE_RAMP = new KeyMapping("key.warfare_vehicles.side_ramp",
            KeyConflictContext.IN_GAME, InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_B, CATEGORY);

    /** In the pilot's seat: the B-52's target marking, the Apache's Longbow radar, the Invictus' boost. */
    public static final KeyMapping PILOT_SYSTEM = new KeyMapping("key.warfare_vehicles.mark_target",
            KeyConflictContext.IN_GAME, InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_Z, CATEGORY);

    private ModKeys() {
    }

    @Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static final class Registration {
        @SubscribeEvent
        public static void register(RegisterKeyMappingsEvent event) {
            event.register(STERN_DOOR);
            event.register(SIDE_RAMP);
            event.register(PILOT_SYSTEM);
        }
    }

    @Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
    public static final class Handler {
        private static boolean wasFirstPerson;

        /** At the helm the door keys are ours alone: other mods' actions on the same key (Curios' G) don't run. */
        private static void toggleDoor(Minecraft mc, KeyMapping key, boolean ramp) {
            if (mc.player == null || !(mc.player.getVehicle() instanceof FlightDeckShip ship)
                    || ship.getSeatIndex(mc.player) != FlightDeckShip.SEAT_DRIVER) return;
            for (KeyMapping other : mc.options.keyMappings) {
                if (other != key && other.same(key)) while (other.consumeClick()) ;
            }
            ModNetwork.CHANNEL.sendToServer(new ModNetwork.ToggleDoor(ramp));
        }

        @SubscribeEvent(priority = EventPriority.HIGHEST)
        public static void onClientTick(TickEvent.ClientTickEvent event) {
            if (event.phase != TickEvent.Phase.END) return;
            Minecraft mc = Minecraft.getInstance();
            // driver, helipad and boarding seats have no first-person view of their own; the
            // player's own choice comes back when they leave the seat
            FlightDeckShip ship = mc.player != null && mc.player.getVehicle() instanceof FlightDeckShip s ? s : null;
            int seat = ship == null ? -1 : ship.getSeatIndex(mc.player);
            boolean outside = ship != null && (seat == FlightDeckShip.SEAT_DRIVER || seat == ship.spawnerSeat() || seat == ship.autoMountSeat());
            if (outside && mc.options.getCameraType().isFirstPerson()) {
                wasFirstPerson = true;
                mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
            } else if (!outside && wasFirstPerson) {
                wasFirstPerson = false;
                mc.options.setCameraType(CameraType.FIRST_PERSON);
            }
            while (STERN_DOOR.consumeClick()) toggleDoor(mc, STERN_DOOR, false);
            while (SIDE_RAMP.consumeClick()) toggleDoor(mc, SIDE_RAMP, true);
            while (PILOT_SYSTEM.consumeClick()) {
                if (mc.player != null && mc.player.getVehicle() instanceof PilotSystem && mc.player.getVehicle().getFirstPassenger() == mc.player) {
                    ModNetwork.CHANNEL.sendToServer(new ModNetwork.TogglePilotSystem());
                }
            }
        }
    }
}
