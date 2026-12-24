package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.item.ZumwaltItem;
import com.warfarevehicles.item.MissileItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.neoforged.neoforge.registries.DeferredHolder;

public class ModItems {

    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(Registries.ITEM, WarfareVehicles.MODID);


    public static final DeferredHolder<Item, Item> ZUMWALT =
            ITEMS.register("zumwalt", () -> new ZumwaltItem(new Item.Properties().stacksTo(1)));

    // Zumwalt missile ammunition (one item per round; the ship's weapon data names them as AmmoType)
    public static final DeferredHolder<Item, Item> RIM_162_ESSM =
            ITEMS.register("rim_162_essm", () -> new MissileItem(new Item.Properties()));
    public static final DeferredHolder<Item, Item> RIM_174_SM6 =
            ITEMS.register("rim_174_sm6", () -> new MissileItem(new Item.Properties()));
    public static final DeferredHolder<Item, Item> BGM_109_TOMAHAWK =
            ITEMS.register("bgm_109_tomahawk", () -> new MissileItem(new Item.Properties().rarity(Rarity.UNCOMMON)));
    public static final DeferredHolder<Item, Item> CPS_MISSILE =
            ITEMS.register("cps_missile", () -> new MissileItem(new Item.Properties().stacksTo(16).rarity(Rarity.RARE)));
    public static final DeferredHolder<Item, Item> RUM_139_ASROC =
            ITEMS.register("rum_139_asroc", () -> new MissileItem(new Item.Properties().stacksTo(16).rarity(Rarity.UNCOMMON)));
    // Independence SeaRAM ammunition
    public static final DeferredHolder<Item, Item> RIM_116_RAM =
            ITEMS.register("rim_116_ram", () -> new MissileItem(new Item.Properties()));
    // Independence strike module: Naval Strike Missile
    public static final DeferredHolder<Item, Item> RGM_184_NSM =
            ITEMS.register("rgm_184_nsm", () -> new MissileItem(new Item.Properties()));
    // B-52 air-launched cruise missile
    public static final DeferredHolder<Item, Item> AGM_86_ALCM =
            ITEMS.register("agm_86_alcm", () -> new MissileItem(new Item.Properties()));
    // Virginia torpedo ammunition
    public static final DeferredHolder<Item, Item> MK48_TORPEDO =
            ITEMS.register("mk48_torpedo", () -> new MissileItem(new Item.Properties().stacksTo(16).rarity(Rarity.UNCOMMON)));

    /** Crafting component: the radar suite of the RAH-66 (used in its assembling recipe). */
    public static final DeferredHolder<Item, Item> RADAR_MODULE =
            ITEMS.register("radar_module", () -> new Item(new Item.Properties().rarity(Rarity.EPIC)));
}
