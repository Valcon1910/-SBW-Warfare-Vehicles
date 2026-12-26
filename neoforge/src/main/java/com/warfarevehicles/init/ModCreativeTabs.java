package com.warfarevehicles.init;

import com.atsuishio.superbwarfare.item.container.ContainerBlockItem;
import com.warfarevehicles.WarfareVehicles;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.neoforged.neoforge.registries.DeferredHolder;

public class ModCreativeTabs {

    public static final DeferredRegister<CreativeModeTab> CREATIVE_TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, WarfareVehicles.MODID);

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> WARFARE_VEHICLES_TAB =
            CREATIVE_TABS.register("warfare_vehicles_tab", () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.warfare_vehicles"))
                    .icon(() -> {
                        Item container = BuiltInRegistries.ITEM.get(ResourceLocation.fromNamespaceAndPath("superbwarfare", "container"));
                        return container != null ? new ItemStack(container) : ItemStack.EMPTY;
                    })
                    .displayItems((params, output) -> {
                        output.accept(ContainerBlockItem.createInstance(ModEntities.JETSKI.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.RAH66.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.AH64.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.BELL360.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.ZUMWALT.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.YAMATO.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.VIRGINIA.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.INDEPENDENCE.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.INDEPENDENCE_STRIKE.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.FORD.get()));
                        output.accept(ContainerBlockItem.createInstance(ModEntities.B52.get()));
                        output.accept(ModItems.RADAR_MODULE.get());
                        output.accept(ModItems.RIM_162_ESSM.get());
                        output.accept(ModItems.RIM_116_RAM.get());
                        output.accept(ModItems.RIM_174_SM6.get());
                        output.accept(ModItems.BGM_109_TOMAHAWK.get());
                        output.accept(ModItems.RGM_184_NSM.get());
                        output.accept(ModItems.AGM_86_ALCM.get());
                        output.accept(ModItems.CPS_MISSILE.get());
                        output.accept(ModItems.RUM_139_ASROC.get());
                        output.accept(ModItems.MK48_TORPEDO.get());
                    })
                    .build());
}
