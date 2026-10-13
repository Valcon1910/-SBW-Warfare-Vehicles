package com.warfarevehicles.network;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.handling.IPayloadContext;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/** The mod's own packets (SBW's channel carries the vehicle controls). */
public final class ModNetwork {

    private static final String VERSION = "1";

    /** Kept so call sites read the same as on Forge: {@code CHANNEL.sendToServer(packet)}. */
    public static final Channel CHANNEL = new Channel();

    public static final class Channel {
        public void sendToServer(CustomPacketPayload payload) {
            PacketDistributor.sendToServer(payload);
        }
    }

    private ModNetwork() {
    }

    private static <T extends CustomPacketPayload> CustomPacketPayload.Type<T> payloadType(String name) {
        return new CustomPacketPayload.Type<>(ResourceLocation.fromNamespaceAndPath(WarfareVehicles.MODID, name));
    }

    public static void register(RegisterPayloadHandlersEvent event) {
        PayloadRegistrar r = event.registrar(VERSION);
        r.playToServer(ToggleSternDoor.TYPE, ToggleSternDoor.CODEC, ToggleSternDoor::handle);
        r.playToServer(DeployHelicopter.TYPE, DeployHelicopter.CODEC, DeployHelicopter::handle);
        r.playToServer(InteractShip.TYPE, InteractShip.CODEC, InteractShip::handle);
        r.playToServer(AimPoint.TYPE, AimPoint.CODEC, AimPoint::handle);
        r.playToServer(DockPosition.TYPE, DockPosition.CODEC, DockPosition::handle);
    }

    /** Client -> server: where the pilot's client has flown a docking helicopter this tick. */
    public record DockPosition(int shipId, double x, double y, double z, int hold) implements CustomPacketPayload {
        public static final Type<DockPosition> TYPE = payloadType("dock_position");
        public static final StreamCodec<FriendlyByteBuf, DockPosition> CODEC = StreamCodec.of(
                (buf, msg) -> {
                    buf.writeInt(msg.shipId);
                    buf.writeDouble(msg.x);
                    buf.writeDouble(msg.y);
                    buf.writeDouble(msg.z);
                    buf.writeVarInt(msg.hold);
                },
                buf -> new DockPosition(buf.readInt(), buf.readDouble(), buf.readDouble(), buf.readDouble(), buf.readVarInt()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(DockPosition msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.level().getEntity(msg.shipId) instanceof ZumwaltEntity ship) {
                ship.acceptDockPosition(player, new net.minecraft.world.phys.Vec3(msg.x, msg.y, msg.z), msg.hold);
            }
        }
    }

    /** Client -> server: where a warship gunner's crosshair (camera centre) points. */
    public record AimPoint(double x, double y, double z) implements CustomPacketPayload {
        public static final Type<AimPoint> TYPE = payloadType("aim_point");
        public static final StreamCodec<FriendlyByteBuf, AimPoint> CODEC = StreamCodec.of(
                (buf, msg) -> {
                    buf.writeDouble(msg.x);
                    buf.writeDouble(msg.y);
                    buf.writeDouble(msg.z);
                },
                buf -> new AimPoint(buf.readDouble(), buf.readDouble(), buf.readDouble()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(AimPoint msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof com.warfarevehicles.entity.WarshipEntity ship
                    && ship.wantsAim(ship.getSeatIndex(player))
                    && Double.isFinite(msg.x) && Double.isFinite(msg.y) && Double.isFinite(msg.z)) {
                ship.setSeatAim(ship.getSeatIndex(player), new net.minecraft.world.phys.Vec3(msg.x, msg.y, msg.z));
            }
        }
    }

    /** Client -> server: the Zumwalt's driver pressed the stern door key. */
    public record ToggleSternDoor() implements CustomPacketPayload {
        public static final Type<ToggleSternDoor> TYPE = payloadType("toggle_stern_door");
        public static final StreamCodec<FriendlyByteBuf, ToggleSternDoor> CODEC =
                StreamCodec.of((buf, msg) -> {}, buf -> new ToggleSternDoor());

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(ToggleSternDoor msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof ZumwaltEntity ship
                    && ship.getSeatIndex(player) == ZumwaltEntity.SEAT_DRIVER) {
                ship.toggleSternDoor();
            }
        }
    }

    /** Client -> server: deploy the helicopter crate in ship inventory ``slot`` onto the pad. */
    public record DeployHelicopter(int shipId, int slot) implements CustomPacketPayload {
        public static final Type<DeployHelicopter> TYPE = payloadType("deploy_helicopter");
        public static final StreamCodec<FriendlyByteBuf, DeployHelicopter> CODEC = StreamCodec.of(
                (buf, msg) -> {
                    buf.writeInt(msg.shipId);
                    buf.writeVarInt(msg.slot);
                },
                buf -> new DeployHelicopter(buf.readInt(), buf.readVarInt()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(DeployHelicopter msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof ZumwaltEntity ship
                    && ship.getId() == msg.shipId && ship.getSeatIndex(player) == ZumwaltEntity.SEAT_SPAWNER) {
                ship.deployFromCrate(player, msg.slot);
            }
        }
    }

    /**
     * Client -> server: the player right-clicked somewhere on a warship's hull boxes (see
     * WarshipPicking); handled like a right-click on the entity: boards it, or uses the held item.
     */
    public record InteractShip(int shipId) implements CustomPacketPayload {
        /** How far outside the ship's boxes a click may come from (covers creative reach). */
        private static final double MAX_GAP = 7.0;
        public static final Type<InteractShip> TYPE = payloadType("interact_ship");
        public static final StreamCodec<FriendlyByteBuf, InteractShip> CODEC =
                StreamCodec.of((buf, msg) -> buf.writeInt(msg.shipId), buf -> new InteractShip(buf.readInt()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(InteractShip msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && !player.isPassenger()
                    && player.level().getEntity(msg.shipId) instanceof com.warfarevehicles.entity.WarshipEntity ship
                    && ship.distanceToHull(player.getEyePosition()) <= MAX_GAP) {
                InteractionResult result = ship.interact(player, InteractionHand.MAIN_HAND);
                if (result.shouldSwing()) player.swing(InteractionHand.MAIN_HAND, true);
            }
        }
    }
}
