package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.tools.LivingKillRecord;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.KillWeapon;
import net.minecraft.client.Minecraft;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import org.jetbrains.annotations.Nullable;

import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.Iterator;
import java.util.Map;

/** Icons of the kill feed for the mod's vehicles: a silhouette per weapon, or of the vehicle that ran someone over. */
public final class KillIcons {

    /** Weapon behind the latest kill of each victim (entity id), told by the server just before SBW's message. */
    private static final Map<Integer, String> LATEST = new HashMap<>();
    /** Fixed when a line of the feed is first drawn, so a later kill can't change it. */
    private static final Map<LivingKillRecord, ResourceLocation> SHOWN = new IdentityHashMap<>();
    /** No icon of ours: SBW picks. */
    private static final ResourceLocation NONE = ResourceLocation.tryParse("warfare_vehicles:none");

    private KillIcons() {
    }

    public static void told(int victim, String weapon) {
        if (LATEST.size() > 256) LATEST.clear();
        LATEST.put(victim, weapon);
    }

    @Nullable
    public static ResourceLocation of(LivingKillRecord record) {
        ResourceLocation icon = SHOWN.get(record);
        if (icon == null) {
            if (SHOWN.size() > 64) {                                   // SBW keeps a handful of lines at most
                Iterator<LivingKillRecord> it = SHOWN.keySet().iterator();
                while (it.hasNext()) if (it.next().getTick() >= 80) it.remove();
            }
            icon = find(record);
            SHOWN.put(record, icon);
        }
        return icon == NONE ? null : icon;
    }

    private static ResourceLocation find(LivingKillRecord record) {
        String weapon = LATEST.remove(record.getTarget().getId());
        if (weapon == null) return NONE;
        if (!weapon.isEmpty()) {
            ResourceLocation icon = existing(weapon);                  // "gun_he": another round of the same gun
            return icon != NONE || weapon.lastIndexOf('_') < 0 ? icon : existing(weapon.substring(0, weapon.lastIndexOf('_')));
        }
        Entity vehicle = record.getAttacker().getVehicle();
        return KillWeapon.ours(vehicle) ? existing(BuiltInRegistries.ENTITY_TYPE.getKey(vehicle.getType()).getPath()) : NONE;
    }

    private static ResourceLocation existing(String name) {
        ResourceLocation at = ResourceLocation.tryParse(WarfareVehicles.MODID + ":textures/gui/kill/" + name + ".png");
        return at != null && Minecraft.getInstance().getResourceManager().getResource(at).isPresent() ? at : NONE;
    }
}
