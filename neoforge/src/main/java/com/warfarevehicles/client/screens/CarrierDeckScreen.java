package com.warfarevehicles.client.screens;

import com.warfarevehicles.entity.DeckPlan;
import com.warfarevehicles.entity.FlightDeck;
import com.warfarevehicles.entity.FlightDeckShip;
import com.warfarevehicles.entity.FordEntity;
import com.warfarevehicles.menu.CarrierDeckMenu;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Inventory;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.Locale;

/** The air boss's screen: crates below on the left, the parking spots on deck on the right. */
public class CarrierDeckScreen extends AbstractContainerScreen<CarrierDeckMenu> {

    private static final int ROW = 24, ROWS = DeckPlan.SPOTS.length, HALF = 206, TOP = 34;
    private static final int LINE = 0xFF00AAFF;
    private int scroll;
    private final Button[] board = new Button[ROWS], store = new Button[ROWS];

    public CarrierDeckScreen(CarrierDeckMenu menu, Inventory inv, Component title) {
        super(menu, inv, title);
        this.imageWidth = 2 * HALF + 40;
        this.imageHeight = TOP + 8 + ROWS * ROW;
    }

    @Override
    protected void init() {
        super.init();
        rebuild();
    }

    private Button button(String key, int order, int which, int x, int y, int width) {
        return this.addRenderableWidget(Button.builder(Component.translatable("gui.warfare_vehicles.deck." + key),
                b -> ModNetwork.CHANNEL.sendToServer(new ModNetwork.DeckOrder(menu.getShipId(), order, which))).bounds(leftPos + x, topPos + y, width, 20).build());
    }

    private void rebuild() {
        this.clearWidgets();
        List<FlightDeckShip.HeliCrate> crates = menu.getCrates();
        for (int r = 0; r < ROWS && scroll + r < crates.size(); r++) {
            button("bring_up", CarrierDeckMenu.BRING_UP, crates.get(scroll + r).slot(), HALF - 62, TOP + r * ROW, 54);
        }
        for (int i = 0; i < ROWS; i++) {
            board[i] = button("board", CarrierDeckMenu.BOARD, i, imageWidth - 92, TOP + i * ROW, 40);
            store[i] = button("store", CarrierDeckMenu.STORE, i, imageWidth - 50, TOP + i * ROW, 42);
        }
        refresh();
    }

    @Nullable
    private FlightDeck.Craft on(int spot) {
        if (minecraft == null || minecraft.level == null || !(minecraft.level.getEntity(menu.getShipId()) instanceof FordEntity ship)) return null;
        for (FlightDeck.Craft c : ship.deck().crafts()) if (c.spot() == spot) return c;
        return null;
    }

    private void refresh() {
        for (int i = 0; i < ROWS; i++) {
            FlightDeck.Craft c = on(i);
            board[i].visible = store[i].visible = c != null && c.phase() == FlightDeck.Phase.PARKED;
        }
    }

    @Override
    protected void containerTick() {
        super.containerTick();
        refresh();
    }

    @Override
    public boolean mouseScrolled(double x, double y, double scrollX, double delta) {
        int max = Math.max(0, menu.getCrates().size() - ROWS);
        scroll = Math.max(0, Math.min(max, scroll - (int) Math.signum(delta)));
        rebuild();
        return true;
    }

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        g.fill(leftPos, topPos, leftPos + imageWidth, topPos + imageHeight, 0xE0101418);
        g.fill(leftPos, topPos, leftPos + imageWidth, topPos + 1, LINE);
        g.fill(leftPos, topPos + imageHeight - 1, leftPos + imageWidth, topPos + imageHeight, LINE);
        g.fill(leftPos + HALF, topPos + 8, leftPos + HALF + 1, topPos + imageHeight - 8, 0x6000AAFF);
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, this.title, 8, 8, 0x00AAFF, false);
        List<FlightDeckShip.HeliCrate> crates = menu.getCrates();
        g.drawString(font, Component.translatable("gui.warfare_vehicles.deck.below", crates.size()), 8, 20, 0xAAAAAA, false);
        g.drawString(font, Component.translatable("gui.warfare_vehicles.deck.on_deck"), HALF + 8, 20, 0xAAAAAA, false);
        if (crates.isEmpty()) g.drawString(font, Component.translatable("gui.warfare_vehicles.deck.none"), 8, TOP + 6, 0x777777, false);
        for (int r = 0; r < ROWS && scroll + r < crates.size(); r++) {
            FlightDeckShip.HeliCrate crate = crates.get(scroll + r);
            int y = TOP + 2 + r * ROW;
            g.renderItem(crate.stack(), 6, y);
            name(g, EntityType.byString(crate.entityType()).map(EntityType::getDescription).orElse(Component.literal(crate.entityType())), 26, y + 4, HALF - 92, 0xFFFFFF);
        }
        for (int i = 0; i < ROWS; i++) {
            int y = TOP + 2 + i * ROW, lift = DeckPlan.SPOTS[i].elevator();
            g.drawString(font, lift < 0 ? "P" + (i + 1) : "E" + (lift + 1), HALF + 8, y + 4, 0x00AAFF, false);
            FlightDeck.Craft c = on(i);
            if (c == null) {
                g.drawString(font, Component.translatable("gui.warfare_vehicles.deck.free"), HALF + 26, y + 4, 0x55FF55, false);
                continue;
            }
            Component what = c.entity() == null ? Component.literal("...") : c.entity().getDisplayName();
            boolean parked = c.phase() == FlightDeck.Phase.PARKED;
            name(g, what, HALF + 26, y + (parked ? 4 : 0), parked ? imageWidth - 92 - HALF - 30 : HALF, 0xFFFFFF);
            if (!parked) g.drawString(font, Component.translatable("gui.warfare_vehicles.deck." + c.phase().name().toLowerCase(Locale.ROOT)), HALF + 26, y + 10, 0xFFC040, false);
        }
    }

    private void name(GuiGraphics g, Component text, int x, int y, int width, int color) {
        g.drawString(font, font.plainSubstrByWidth(text.getString(), width), x, y, color, false);
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        this.renderBackground(g, mouseX, mouseY, partialTick);
        super.render(g, mouseX, mouseY, partialTick);
    }
}
