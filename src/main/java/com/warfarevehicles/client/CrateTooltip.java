package com.warfarevehicles.client;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.CrateSize;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.entity.player.ItemTooltipEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.List;

/** Shows the RAH-66's rectangular crate size in the container tooltip (SBW only knows squares). */
@Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, value = Dist.CLIENT)
public final class CrateTooltip {

    private CrateTooltip() {}

    @SubscribeEvent
    public static void onTooltip(ItemTooltipEvent event) {
        CompoundTag tag = BlockItem.getBlockEntityData(event.getItemStack());
        if (tag == null) return;
        CrateSize size = CrateSize.forType(tag.getString("EntityType"));
        if (size == null) return;
        List<Component> tooltip = event.getToolTip();
        for (int i = 0; i < tooltip.size(); i++) {
            Component line = tooltip.get(i);
            if (line.getString().matches("\\d+ x \\d+ x \\d+")) {
                tooltip.set(i, Component.literal(size.label()).withStyle(line.getStyle()));
            }
        }
    }
}
