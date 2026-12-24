package com.warfarevehicles.menu;

import com.warfarevehicles.entity.FlightDeckShip;
import com.warfarevehicles.init.ModMenuTypes;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * The Zumwalt's helipad deployment menu (seat 6): lists the helicopter crates in the ship's
 * inventory; deploying one unpacks it onto the pad (FlightDeckShip#deployFromCrate). No crafting.
 * The list is sent once when the menu opens.
 */
public class ZumwaltHelipadMenu extends AbstractContainerMenu {

    private final int shipId;
    private final List<FlightDeckShip.HeliCrate> crates;
    @Nullable
    private final Component blocked;

    public ZumwaltHelipadMenu(int windowId, int shipId, List<FlightDeckShip.HeliCrate> crates, @Nullable Component blocked) {
        super(ModMenuTypes.HELIPAD.get(), windowId);
        this.shipId = shipId;
        this.crates = crates;
        this.blocked = blocked;
    }

    public static void write(FriendlyByteBuf buf, int shipId, List<FlightDeckShip.HeliCrate> crates, @Nullable Component blocked) {
        buf.writeInt(shipId);
        buf.writeBoolean(blocked != null);
        if (blocked != null) buf.writeComponent(blocked);
        buf.writeVarInt(crates.size());
        for (FlightDeckShip.HeliCrate c : crates) {
            buf.writeVarInt(c.slot());
            buf.writeItem(c.stack());
            buf.writeUtf(c.entityType());
        }
    }

    public static ZumwaltHelipadMenu read(int windowId, FriendlyByteBuf buf) {
        int shipId = buf.readInt();
        Component blocked = buf.readBoolean() ? buf.readComponent() : null;
        int n = buf.readVarInt();
        List<FlightDeckShip.HeliCrate> crates = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            int slot = buf.readVarInt();
            ItemStack stack = buf.readItem();
            crates.add(new FlightDeckShip.HeliCrate(slot, stack, buf.readUtf()));
        }
        return new ZumwaltHelipadMenu(windowId, shipId, crates, blocked);
    }

    public int getShipId() {
        return shipId;
    }

    public List<FlightDeckShip.HeliCrate> getCrates() {
        return crates;
    }

    @Nullable
    public Component getBlocked() {
        return blocked;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }

    @Override
    public boolean stillValid(Player player) {
        return player.getVehicle() instanceof FlightDeckShip ship && ship.getId() == shipId;
    }
}
