package com.warfarevehicles.network;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.simple.SimpleChannel;

import java.util.function.Supplier;

/** The mod's own packets (SBW's channel carries the vehicle controls). */
public final class ModNetwork {

    private static final String VERSION = "1";
    public static final SimpleChannel CHANNEL = NetworkRegistry.newSimpleChannel(
            new ResourceLocation(WarfareVehicles.MODID, "main"), () -> VERSION, VERSION::equals, VERSION::equals);

    private ModNetwork() {
    }

    public static void register() {
        CHANNEL.messageBuilder(ToggleSternDoor.class, 0)
                .encoder(ToggleSternDoor::encode)
                .decoder(ToggleSternDoor::decode)
                .consumerMainThread(ToggleSternDoor::handle)
                .add();
        CHANNEL.messageBuilder(DeployHelicopter.class, 1)
                .encoder(DeployHelicopter::encode)
                .decoder(DeployHelicopter::decode)
                .consumerMainThread(DeployHelicopter::handle)
                .add();
    }

    /** Client -> server: the Zumwalt's driver pressed the stern door key. */
    public record ToggleSternDoor() {
        static void encode(ToggleSternDoor msg, FriendlyByteBuf buf) {
        }

        static ToggleSternDoor decode(FriendlyByteBuf buf) {
            return new ToggleSternDoor();
        }

        static void handle(ToggleSternDoor msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.getVehicle() instanceof ZumwaltEntity ship
                    && ship.getSeatIndex(player) == ZumwaltEntity.SEAT_DRIVER) {
                ship.toggleSternDoor();
            }
            ctx.get().setPacketHandled(true);
        }
    }

    /** Client -> server: deploy the helicopter crate in ship inventory ``slot`` onto the pad. */
    public record DeployHelicopter(int shipId, int slot) {
        static void encode(DeployHelicopter msg, FriendlyByteBuf buf) {
            buf.writeInt(msg.shipId);
            buf.writeVarInt(msg.slot);
        }

        static DeployHelicopter decode(FriendlyByteBuf buf) {
            return new DeployHelicopter(buf.readInt(), buf.readVarInt());
        }

        static void handle(DeployHelicopter msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.getVehicle() instanceof ZumwaltEntity ship && ship.getId() == msg.shipId
                    && ship.getSeatIndex(player) == ZumwaltEntity.SEAT_SPAWNER) {
                ship.deployFromCrate(player, msg.slot);
            }
            ctx.get().setPacketHandled(true);
        }
    }
}
