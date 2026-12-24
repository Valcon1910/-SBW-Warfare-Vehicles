package com.warfarevehicles.client.screens;

import com.warfarevehicles.entity.FlightDeckShip;
import com.warfarevehicles.menu.ZumwaltHelipadMenu;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Inventory;

import java.util.List;

/** Helipad deployment screen: one row per helicopter crate in the ship's inventory. */
public class ZumwaltHelipadScreen extends AbstractContainerScreen<ZumwaltHelipadMenu> {

    private static final int ROW = 24;
    private static final int ROWS = 6;
    private int scroll;

    public ZumwaltHelipadScreen(ZumwaltHelipadMenu menu, Inventory inv, Component title) {
        super(menu, inv, title);
        this.imageWidth = 236;
        this.imageHeight = 42 + ROWS * ROW;
    }

    @Override
    protected void init() {
        super.init();
        rebuild();
    }

    private void rebuild() {
        this.clearWidgets();
        List<FlightDeckShip.HeliCrate> crates = menu.getCrates();
        for (int r = 0; r < ROWS && scroll + r < crates.size(); r++) {
            FlightDeckShip.HeliCrate crate = crates.get(scroll + r);
            Button b = Button.builder(Component.translatable("gui.warfare_vehicles.helipad.deploy"),
                            btn -> ModNetwork.CHANNEL.sendToServer(new ModNetwork.DeployHelicopter(menu.getShipId(), crate.slot())))
                    .bounds(leftPos + imageWidth - 70, topPos + 30 + r * ROW, 60, 20).build();
            b.active = menu.getBlocked() == null;
            this.addRenderableWidget(b);
        }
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
        g.fill(leftPos, topPos, leftPos + imageWidth, topPos + 1, 0xFF00AAFF);
        g.fill(leftPos, topPos + imageHeight - 1, leftPos + imageWidth, topPos + imageHeight, 0xFF00AAFF);
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, this.title, 8, 8, 0x00AAFF, false);
        Component status = menu.getBlocked() != null ? menu.getBlocked()
                : Component.translatable("gui.warfare_vehicles.helipad.ready");
        g.drawString(font, status, 8, 18, menu.getBlocked() != null ? 0xFF5555 : 0x55FF55, false);
        List<FlightDeckShip.HeliCrate> crates = menu.getCrates();
        if (crates.isEmpty()) {
            g.drawString(font, Component.translatable("gui.warfare_vehicles.helipad.none"), 8, 36, 0xAAAAAA, false);
        }
        for (int r = 0; r < ROWS && scroll + r < crates.size(); r++) {
            FlightDeckShip.HeliCrate crate = crates.get(scroll + r);
            int y = 32 + r * ROW;
            g.renderItem(crate.stack(), 8, y);
            Component name = EntityType.byString(crate.entityType()).map(EntityType::getDescription)
                    .orElse(Component.literal(crate.entityType()));
            g.drawString(font, name, 30, y + 4, 0xFFFFFF, false);
        }
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        this.renderBackground(g, mouseX, mouseY, partialTick);
        super.render(g, mouseX, mouseY, partialTick);
    }
}
