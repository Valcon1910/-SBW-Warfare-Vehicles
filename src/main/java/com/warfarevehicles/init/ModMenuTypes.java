package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.menu.ZumwaltHeliSpawnerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraftforge.common.extensions.IForgeMenuType;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModMenuTypes {

    public static final DeferredRegister<MenuType<?>> MENUS =
            DeferredRegister.create(ForgeRegistries.MENU_TYPES, WarfareVehicles.MODID);

    /**
     * Aircraft-only vehicle assembler menu backed by the Zumwalt's own inventory.
     * The client factory reads the ship entity ID from the extra data buffer so it
     * can add the same hidden slots the server added, keeping slot counts in sync.
     */
    public static final RegistryObject<MenuType<ZumwaltHeliSpawnerMenu>> HELI_SPAWNER =
            MENUS.register("heli_spawner", () -> IForgeMenuType.create(
                    (windowId, inv, data) -> {
                        int shipEntityId = data.readInt();
                        return ZumwaltHeliSpawnerMenu.createClient(windowId, inv, shipEntityId);
                    }
            ));
}
