package com.warfarevehicles.network;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.PilotSystem;
import com.warfarevehicles.entity.CrosshairAimed;
import com.warfarevehicles.entity.FlightDeckShip;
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

    private static final String VERSION = "7";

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
        r.playToClient(BurstEffect.TYPE, BurstEffect.CODEC, BurstEffect::handle);
        r.playToClient(KillInfo.TYPE, KillInfo.CODEC, KillInfo::handle);
        r.playToServer(ToggleDoor.TYPE, ToggleDoor.CODEC, ToggleDoor::handle);
        r.playToServer(DeployHelicopter.TYPE, DeployHelicopter.CODEC, DeployHelicopter::handle);
        r.playToServer(DeckOrder.TYPE, DeckOrder.CODEC, DeckOrder::handle);
        r.playToServer(InteractShip.TYPE, InteractShip.CODEC, InteractShip::handle);
        r.playToServer(AimPoint.TYPE, AimPoint.CODEC, AimPoint::handle);
        r.playToServer(TogglePilotSystem.TYPE, TogglePilotSystem.CODEC, TogglePilotSystem::handle);
        r.playToServer(DockPosition.TYPE, DockPosition.CODEC, DockPosition::handle);
    }

    /** Server -> client: the weapon behind a kill, sent just before SBW's kill message (see KillWeapon). */
    public record KillInfo(int victim, String weapon) implements CustomPacketPayload {
        public static final Type<KillInfo> TYPE = payloadType("kill");
        public static final StreamCodec<FriendlyByteBuf, KillInfo> CODEC = StreamCodec.of(
                (buf, msg) -> {
                    buf.writeVarInt(msg.victim);
                    buf.writeUtf(msg.weapon);
                },
                buf -> new KillInfo(buf.readVarInt(), buf.readUtf()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(KillInfo msg, IPayloadContext ctx) {
            com.warfarevehicles.client.hud.KillIcons.told(msg.victim, msg.weapon);
        }
    }

    public static void sendKill(int victim, String weapon) {
        PacketDistributor.sendToAllPlayers(new KillInfo(victim, weapon));
    }

    /** Server -> client: a warhead went off (see GuidedMissileEntity.Burst); the client plays the effect. */
    public record BurstEffect(int kind, double x, double y, double z, float scale, double surface) implements CustomPacketPayload {
        public static final Type<BurstEffect> TYPE = payloadType("burst");
        public static final StreamCodec<FriendlyByteBuf, BurstEffect> CODEC = StreamCodec.of(
                (buf, msg) -> {
                    buf.writeByte(msg.kind);
                    buf.writeDouble(msg.x);
                    buf.writeDouble(msg.y);
                    buf.writeDouble(msg.z);
                    buf.writeFloat(msg.scale);
                    buf.writeDouble(msg.surface);
                },
                buf -> new BurstEffect(buf.readByte(), buf.readDouble(), buf.readDouble(), buf.readDouble(), buf.readFloat(), buf.readDouble()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(BurstEffect msg, IPayloadContext ctx) {
            com.warfarevehicles.client.fx.BurstFx.play(msg.kind, msg.x, msg.y, msg.z, msg.scale, msg.surface);
        }
    }

    /** How far off a burst is still shown (blocks). */
    private static final double BURST_RANGE = 480;

    public static void sendBurst(net.minecraft.server.level.ServerLevel level, int kind, net.minecraft.world.phys.Vec3 pos,
                                 float scale, double surface) {
        PacketDistributor.sendToPlayersNear(level, null, pos.x, pos.y, pos.z, BURST_RANGE,
                new BurstEffect(kind, pos.x, pos.y, pos.z, scale, surface));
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
            if (ctx.player() instanceof ServerPlayer player && player.level().getEntity(msg.shipId) instanceof FlightDeckShip ship) {
                ship.acceptDockPosition(player, new net.minecraft.world.phys.Vec3(msg.x, msg.y, msg.z), msg.hold);
            }
        }
    }

    /** Client -> server: where a gunner's crosshair (camera centre) points, and the entity their sight has locked (-1: none). */
    public record AimPoint(double x, double y, double z, int locked) implements CustomPacketPayload {
        public static final Type<AimPoint> TYPE = payloadType("aim_point");
        public static final StreamCodec<FriendlyByteBuf, AimPoint> CODEC = StreamCodec.of(
                (buf, msg) -> {
                    buf.writeDouble(msg.x);
                    buf.writeDouble(msg.y);
                    buf.writeDouble(msg.z);
                    buf.writeVarInt(msg.locked + 1);
                },
                buf -> new AimPoint(buf.readDouble(), buf.readDouble(), buf.readDouble(), buf.readVarInt() - 1));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(AimPoint msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof VehicleEntity vehicle
                    && vehicle instanceof CrosshairAimed gunner && gunner.wantsAim(vehicle.getSeatIndex(player))
                    && vehicle.position().distanceToSqr(msg.x, msg.y, msg.z) < 2048 * 2048) {
                gunner.setSeatAim(vehicle.getSeatIndex(player), new net.minecraft.world.phys.Vec3(msg.x, msg.y, msg.z),
                        msg.locked < 0 ? null : player.level().getEntity(msg.locked));
            }
        }
    }

    /** Client -> server: the pilot pressed the system key (PilotSystem). */
    public record TogglePilotSystem() implements CustomPacketPayload {
        public static final Type<TogglePilotSystem> TYPE = payloadType("toggle_pilot_system");
        public static final StreamCodec<FriendlyByteBuf, TogglePilotSystem> CODEC =
                StreamCodec.unit(new TogglePilotSystem());

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(TogglePilotSystem msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof PilotSystem system && player.getVehicle().getFirstPassenger() == player) system.togglePilotSystem(player);
        }
    }

    /** Client -> server: the helmsman pressed a door key (the hangar or stern door, or the side ramp). */
    public record ToggleDoor(boolean ramp) implements CustomPacketPayload {
        public static final Type<ToggleDoor> TYPE = payloadType("toggle_door");
        public static final StreamCodec<FriendlyByteBuf, ToggleDoor> CODEC =
                StreamCodec.of((buf, msg) -> buf.writeBoolean(msg.ramp), buf -> new ToggleDoor(buf.readBoolean()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(ToggleDoor msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof FlightDeckShip ship
                    && ship.getSeatIndex(player) == FlightDeckShip.SEAT_DRIVER) {
                ship.toggleDoor(msg.ramp);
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
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof FlightDeckShip ship
                    && ship.getId() == msg.shipId && ship.getSeatIndex(player) == ship.spawnerSeat()) {
                ship.deployFromCrate(player, msg.slot);
            }
        }
    }

    /** Client -> server: a button of the carrier's flight deck screen (CarrierDeckMenu's orders). */
    public record DeckOrder(int shipId, int order, int which) implements CustomPacketPayload {
        public static final Type<DeckOrder> TYPE = payloadType("deck_order");
        public static final StreamCodec<FriendlyByteBuf, DeckOrder> CODEC = StreamCodec.of(
                (buf, msg) -> {
                    buf.writeInt(msg.shipId);
                    buf.writeVarInt(msg.order);
                    buf.writeVarInt(msg.which);
                },
                buf -> new DeckOrder(buf.readInt(), buf.readVarInt(), buf.readVarInt()));

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }

        static void handle(DeckOrder msg, IPayloadContext ctx) {
            if (ctx.player() instanceof ServerPlayer player && player.getVehicle() instanceof com.warfarevehicles.entity.FordEntity ship
                    && ship.getId() == msg.shipId && ship.getSeatIndex(player) == ship.spawnerSeat()) {
                ship.deckOrder(player, msg.order, msg.which);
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
            if (ctx.player() instanceof ServerPlayer player && player.isAlive() && !player.isSpectator() && !player.isPassenger()
                    && player.level().getEntity(msg.shipId) instanceof com.warfarevehicles.entity.WarshipEntity ship
                    && ship.distanceToHull(player.getEyePosition()) <= MAX_GAP) {
                InteractionResult result = player.interactOn(ship, InteractionHand.MAIN_HAND);
                if (result.shouldSwing()) player.swing(InteractionHand.MAIN_HAND, true);
            }
        }
    }
}
