package com.warfarevehicles.menu;

import com.warfarevehicles.entity.FlightDeckShip;
import com.warfarevehicles.init.ModMenuTypes;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;

import java.util.ArrayList;
import java.util.List;

/**
 * The air boss's flight deck screen aboard the Gerald R. Ford: aircraft crates in the ship's
 * inventory to bring up, and the aircraft on deck to board or strike below (FordEntity#deckOrder).
 * The crates are sent when the screen opens; what is on deck the client knows from the ship.
 */
public class CarrierDeckMenu extends AbstractContainerMenu {

    /** Orders: what the buttons send. */
    public static final int BRING_UP = 0, STORE = 1, BOARD = 2;

    private final int shipId;
    private final List<FlightDeckShip.HeliCrate> crates;

    public CarrierDeckMenu(int windowId, int shipId, List<FlightDeckShip.HeliCrate> crates) {
        super(ModMenuTypes.FLIGHT_DECK.get(), windowId);
        this.shipId = shipId;
        this.crates = crates;
    }

    public static void write(RegistryFriendlyByteBuf buf, int shipId, List<FlightDeckShip.HeliCrate> crates) {
        buf.writeInt(shipId);
        buf.writeVarInt(crates.size());
        for (FlightDeckShip.HeliCrate c : crates) {
            buf.writeVarInt(c.slot());
            ItemStack.OPTIONAL_STREAM_CODEC.encode(buf, c.stack());
            buf.writeUtf(c.entityType());
        }
    }

    public static CarrierDeckMenu read(int windowId, RegistryFriendlyByteBuf buf) {
        int shipId = buf.readInt(), n = buf.readVarInt();
        List<FlightDeckShip.HeliCrate> crates = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            int slot = buf.readVarInt();
            ItemStack stack = ItemStack.OPTIONAL_STREAM_CODEC.decode(buf);
            crates.add(new FlightDeckShip.HeliCrate(slot, stack, buf.readUtf()));
        }
        return new CarrierDeckMenu(windowId, shipId, crates);
    }

    public int getShipId() {
        return shipId;
    }

    public List<FlightDeckShip.HeliCrate> getCrates() {
        return crates;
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
