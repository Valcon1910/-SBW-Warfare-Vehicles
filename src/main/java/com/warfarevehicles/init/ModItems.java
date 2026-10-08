package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.item.JetskiItem;
import com.warfarevehicles.item.ZumwaltItem;
import net.minecraft.world.item.Item;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModItems {

    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, WarfareVehicles.MODID);

    public static final RegistryObject<Item> JETSKI =
            ITEMS.register("jetski", () -> new JetskiItem(new Item.Properties().stacksTo(1)));

    public static final RegistryObject<Item> ZUMWALT =
            ITEMS.register("zumwalt", () -> new ZumwaltItem(new Item.Properties().stacksTo(1)));
}
