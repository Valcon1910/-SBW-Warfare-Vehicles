package com.warfarevehicles.network;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.PilotSystem;
import com.warfarevehicles.entity.CrosshairAimed;
import com.warfarevehicles.entity.FlightDeckShip;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.simple.SimpleChannel;

import java.util.function.Supplier;

/** The mod's own packets (SBW's channel carries the vehicle controls). */
public final class ModNetwork {

    private static final String VERSION = "7";
    public static final SimpleChannel CHANNEL = NetworkRegistry.newSimpleChannel(
            new ResourceLocation(WarfareVehicles.MODID, "main"), () -> VERSION, VERSION::equals, VERSION::equals);

    private ModNetwork() {
    }

    public static void register() {
        CHANNEL.messageBuilder(ToggleDoor.class, 0)
                .encoder(ToggleDoor::encode)
                .decoder(ToggleDoor::decode)
                .consumerMainThread(ToggleDoor::handle)
                .add();
        CHANNEL.messageBuilder(DeployHelicopter.class, 1)
                .encoder(DeployHelicopter::encode)
                .decoder(DeployHelicopter::decode)
                .consumerMainThread(DeployHelicopter::handle)
                .add();
        CHANNEL.messageBuilder(InteractShip.class, 2)
                .encoder(InteractShip::encode)
                .decoder(InteractShip::decode)
                .consumerMainThread(InteractShip::handle)
                .add();
        CHANNEL.messageBuilder(AimPoint.class, 3)
                .encoder(AimPoint::encode)
                .decoder(AimPoint::decode)
                .consumerMainThread(AimPoint::handle)
                .add();
        CHANNEL.messageBuilder(DockPosition.class, 4)
                .encoder(DockPosition::encode)
                .decoder(DockPosition::decode)
                .consumerMainThread(DockPosition::handle)
                .add();
        CHANNEL.messageBuilder(BurstEffect.class, 5)
                .encoder(BurstEffect::encode)
                .decoder(BurstEffect::decode)
                .consumerMainThread(BurstEffect::handle)
                .add();
        CHANNEL.messageBuilder(TogglePilotSystem.class, 6)
                .encoder(TogglePilotSystem::encode)
                .decoder(TogglePilotSystem::decode)
                .consumerMainThread(TogglePilotSystem::handle)
                .add();
        CHANNEL.messageBuilder(KillInfo.class, 7)
                .encoder(KillInfo::encode)
                .decoder(KillInfo::decode)
                .consumerMainThread(KillInfo::handle)
                .add();
        CHANNEL.messageBuilder(DeckOrder.class, 8)
                .encoder(DeckOrder::encode)
                .decoder(DeckOrder::decode)
                .consumerMainThread(DeckOrder::handle)
                .add();
    }

    /** Server -> client: the weapon behind a kill, sent just before SBW's kill message (see KillWeapon). */
    public record KillInfo(int victim, String weapon) {
        static void encode(KillInfo msg, FriendlyByteBuf buf) {
            buf.writeVarInt(msg.victim);
            buf.writeUtf(msg.weapon);
        }

        static KillInfo decode(FriendlyByteBuf buf) {
            return new KillInfo(buf.readVarInt(), buf.readUtf());
        }

        static void handle(KillInfo msg, Supplier<NetworkEvent.Context> ctx) {
            if (ctx.get().getDirection().getReceptionSide().isClient()) {
                com.warfarevehicles.client.hud.KillIcons.told(msg.victim, msg.weapon);
            }
            ctx.get().setPacketHandled(true);
        }
    }

    public static void sendKill(int victim, String weapon) {
        CHANNEL.send(net.minecraftforge.network.PacketDistributor.ALL.noArg(), new KillInfo(victim, weapon));
    }

    /** Server -> client: a warhead went off (see GuidedMissileEntity.Burst); the client plays the effect. */
    public record BurstEffect(int kind, double x, double y, double z, float scale, double surface) {
        static void encode(BurstEffect msg, FriendlyByteBuf buf) {
            buf.writeByte(msg.kind);
            buf.writeDouble(msg.x);
            buf.writeDouble(msg.y);
            buf.writeDouble(msg.z);
            buf.writeFloat(msg.scale);
            buf.writeDouble(msg.surface);
        }

        static BurstEffect decode(FriendlyByteBuf buf) {
            return new BurstEffect(buf.readByte(), buf.readDouble(), buf.readDouble(), buf.readDouble(), buf.readFloat(), buf.readDouble());
        }

        static void handle(BurstEffect msg, Supplier<NetworkEvent.Context> ctx) {
            if (ctx.get().getDirection().getReceptionSide().isClient()) {
                com.warfarevehicles.client.fx.BurstFx.play(msg.kind, msg.x, msg.y, msg.z, msg.scale, msg.surface);
            }
            ctx.get().setPacketHandled(true);
        }
    }

    /** How far off a burst is still shown (blocks). */
    private static final double BURST_RANGE = 480;

    public static void sendBurst(net.minecraft.server.level.ServerLevel level, int kind, net.minecraft.world.phys.Vec3 pos,
                                 float scale, double surface) {
        CHANNEL.send(net.minecraftforge.network.PacketDistributor.NEAR.with(() ->
                        new net.minecraftforge.network.PacketDistributor.TargetPoint(pos.x, pos.y, pos.z, BURST_RANGE, level.dimension())),
                new BurstEffect(kind, pos.x, pos.y, pos.z, scale, surface));
    }

    /** Client -> server: where the pilot's client has flown a docking helicopter this tick. */
    public record DockPosition(int shipId, double x, double y, double z, int hold) {
        static void encode(DockPosition msg, FriendlyByteBuf buf) {
            buf.writeInt(msg.shipId);
            buf.writeDouble(msg.x);
            buf.writeDouble(msg.y);
            buf.writeDouble(msg.z);
            buf.writeVarInt(msg.hold);
        }

        static DockPosition decode(FriendlyByteBuf buf) {
            return new DockPosition(buf.readInt(), buf.readDouble(), buf.readDouble(), buf.readDouble(), buf.readVarInt());
        }

        static void handle(DockPosition msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.level().getEntity(msg.shipId) instanceof FlightDeckShip ship) {
                ship.acceptDockPosition(player, new net.minecraft.world.phys.Vec3(msg.x, msg.y, msg.z), msg.hold);
            }
            ctx.get().setPacketHandled(true);
        }
    }

    /** Client -> server: where a gunner's crosshair (camera centre) points, and the entity their sight has locked (-1: none). */
    public record AimPoint(double x, double y, double z, int locked) {
        static void encode(AimPoint msg, FriendlyByteBuf buf) {
            buf.writeDouble(msg.x);
            buf.writeDouble(msg.y);
            buf.writeDouble(msg.z);
            buf.writeVarInt(msg.locked + 1);
        }

        static AimPoint decode(FriendlyByteBuf buf) {
            return new AimPoint(buf.readDouble(), buf.readDouble(), buf.readDouble(), buf.readVarInt() - 1);
        }

        static void handle(AimPoint msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.getVehicle() instanceof VehicleEntity vehicle
                    && vehicle instanceof CrosshairAimed gunner && gunner.wantsAim(vehicle.getSeatIndex(player))
                    && vehicle.position().distanceToSqr(msg.x, msg.y, msg.z) < 2048 * 2048) {
                gunner.setSeatAim(vehicle.getSeatIndex(player), new net.minecraft.world.phys.Vec3(msg.x, msg.y, msg.z),
                        msg.locked < 0 ? null : player.level().getEntity(msg.locked));
            }
            ctx.get().setPacketHandled(true);
        }
    }

    /** Client -> server: the pilot pressed the system key (PilotSystem). */
    public record TogglePilotSystem() {
        static void encode(TogglePilotSystem msg, FriendlyByteBuf buf) {
        }

        static TogglePilotSystem decode(FriendlyByteBuf buf) {
            return new TogglePilotSystem();
        }

        static void handle(TogglePilotSystem msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.getVehicle() instanceof PilotSystem system && player.getVehicle().getFirstPassenger() == player) system.togglePilotSystem(player);
            ctx.get().setPacketHandled(true);
        }
    }

    /** Client -> server: the helmsman pressed a door key (the hangar or stern door, or the side ramp). */
    public record ToggleDoor(boolean ramp) {
        static void encode(ToggleDoor msg, FriendlyByteBuf buf) {
            buf.writeBoolean(msg.ramp);
        }

        static ToggleDoor decode(FriendlyByteBuf buf) {
            return new ToggleDoor(buf.readBoolean());
        }

        static void handle(ToggleDoor msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.getVehicle() instanceof FlightDeckShip ship
                    && ship.getSeatIndex(player) == FlightDeckShip.SEAT_DRIVER) {
                ship.toggleDoor(msg.ramp);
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
            if (player != null && player.getVehicle() instanceof FlightDeckShip ship && ship.getId() == msg.shipId
                    && ship.getSeatIndex(player) == ship.spawnerSeat()) {
                ship.deployFromCrate(player, msg.slot);
            }
            ctx.get().setPacketHandled(true);
        }
    }

    /** Client -> server: a button of the carrier's flight deck screen (CarrierDeckMenu's orders). */
    public record DeckOrder(int shipId, int order, int which) {
        static void encode(DeckOrder msg, FriendlyByteBuf buf) {
            buf.writeInt(msg.shipId);
            buf.writeVarInt(msg.order);
            buf.writeVarInt(msg.which);
        }

        static DeckOrder decode(FriendlyByteBuf buf) {
            return new DeckOrder(buf.readInt(), buf.readVarInt(), buf.readVarInt());
        }

        static void handle(DeckOrder msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.getVehicle() instanceof com.warfarevehicles.entity.FordEntity ship && ship.getId() == msg.shipId
                    && ship.getSeatIndex(player) == ship.spawnerSeat()) {
                ship.deckOrder(player, msg.order, msg.which);
            }
            ctx.get().setPacketHandled(true);
        }
    }

    /**
     * Client -> server: the player right-clicked somewhere on a warship's hull boxes (see
     * WarshipPicking); handled like a right-click on the entity: boards it, or uses the held item.
     */
    public record InteractShip(int shipId) {
        /** How far outside the ship's boxes a click may come from (covers creative reach). */
        private static final double MAX_GAP = 7.0;

        static void encode(InteractShip msg, FriendlyByteBuf buf) {
            buf.writeInt(msg.shipId);
        }

        static InteractShip decode(FriendlyByteBuf buf) {
            return new InteractShip(buf.readInt());
        }

        static void handle(InteractShip msg, Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer player = ctx.get().getSender();
            if (player != null && player.isAlive() && !player.isSpectator() && !player.isPassenger()
                    && player.level().getEntity(msg.shipId) instanceof com.warfarevehicles.entity.WarshipEntity ship
                    && ship.distanceToHull(player.getEyePosition()) <= MAX_GAP) {
                InteractionResult result = player.interactOn(ship, InteractionHand.MAIN_HAND);
                if (result.shouldSwing()) player.swing(InteractionHand.MAIN_HAND, true);
            }
            ctx.get().setPacketHandled(true);
        }
    }
}
