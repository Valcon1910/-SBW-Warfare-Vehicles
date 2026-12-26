package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.menu.CarrierDeckMenu;
import com.warfarevehicles.menu.ZumwaltHelipadMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraftforge.common.extensions.IForgeMenuType;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModMenuTypes {

    public static final DeferredRegister<MenuType<?>> MENUS =
            DeferredRegister.create(ForgeRegistries.MENU_TYPES, WarfareVehicles.MODID);

    /** The Zumwalt's helipad deployment menu (helicopter crates in the ship's inventory). */
    public static final RegistryObject<MenuType<ZumwaltHelipadMenu>> HELIPAD =
            MENUS.register("helipad", () -> IForgeMenuType.create(
                    (windowId, inv, data) -> ZumwaltHelipadMenu.read(windowId, data)));

    /** The Gerald R. Ford's flight deck screen (aircraft crates below, aircraft on deck). */
    public static final RegistryObject<MenuType<CarrierDeckMenu>> FLIGHT_DECK =
            MENUS.register("flight_deck", () -> IForgeMenuType.create(
                    (windowId, inv, data) -> CarrierDeckMenu.read(windowId, data)));
}
