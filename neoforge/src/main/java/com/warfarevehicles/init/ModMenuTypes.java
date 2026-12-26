package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.menu.CarrierDeckMenu;
import com.warfarevehicles.menu.ZumwaltHelipadMenu;
import net.minecraft.world.inventory.MenuType;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.neoforged.neoforge.registries.DeferredHolder;

public class ModMenuTypes {

    public static final DeferredRegister<MenuType<?>> MENUS =
            DeferredRegister.create(Registries.MENU, WarfareVehicles.MODID);

    /** The Zumwalt's helipad deployment menu (helicopter crates in the ship's inventory). */
    public static final DeferredHolder<MenuType<?>, MenuType<ZumwaltHelipadMenu>> HELIPAD =
            MENUS.register("helipad", () -> IMenuTypeExtension.create(
                    (windowId, inv, data) -> ZumwaltHelipadMenu.read(windowId, data)));

    /** The Gerald R. Ford's flight deck screen (aircraft crates below, aircraft on deck). */
    public static final DeferredHolder<MenuType<?>, MenuType<CarrierDeckMenu>> FLIGHT_DECK =
            MENUS.register("flight_deck", () -> IMenuTypeExtension.create(
                    (windowId, inv, data) -> CarrierDeckMenu.read(windowId, data)));
}
