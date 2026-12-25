package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.data.gun.ShootParameters;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.WarfareVehicles;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.Projectile;
import org.jetbrains.annotations.Nullable;

/**
 * Which weapon of the mod's vehicles made a kill (server). SBW's kill feed asks the vehicle for one
 * icon, whatever fired; here every projectile carries the name of the weapon that launched it, so
 * the feed can show that one, however long ago it was fired and whatever has been fired since.
 */
public final class KillWeapon {

    private static final String TAG = "warfare_vehicles.weapon";

    /** The weapon being fired right now, if it is on one of the mod's vehicles. */
    @Nullable
    private static String firing;

    private KillWeapon() {
    }

    public static boolean ours(@Nullable Entity e) {
        return e instanceof VehicleEntity && WarfareVehicles.MODID.equals(BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).getNamespace());
    }

    public static void begin(ShootParameters shot) {
        firing = null;
        VehicleEntity vehicle = ours(shot.ammoSupplier) ? (VehicleEntity) shot.ammoSupplier : null;
        if (vehicle == null) return;
        String name = shot.data.get(GunProp.NAME);
        firing = name.substring(name.lastIndexOf('.') + 1);
        if (shot.shooter != null) shot.shooter.getPersistentData().putString(TAG, firing);
    }

    public static void end() {
        firing = null;
    }

    /** Everything a weapon launches while it fires is marked with its name. */
    public static void onJoin(Entity e) {
        if (firing != null && e instanceof Projectile) e.getPersistentData().putString(TAG, firing);
    }

    /** What a projectile lets go of in flight kills in its name. */
    public static void inherit(Entity from, Entity to) {
        String weapon = from.getPersistentData().getString(TAG);
        if (!weapon.isEmpty()) to.getPersistentData().putString(TAG, weapon);
    }

    /** The weapon behind a kill, or "" when it was none of the mod's (rammed, or shot by hand). */
    public static String of(DamageSource source, LivingEntity attacker) {
        Entity direct = source.getDirectEntity();
        if (direct != null) {
            String weapon = direct.getPersistentData().getString(TAG);
            if (!weapon.isEmpty() && direct != attacker) return weapon;
        }
        // a weapon that hits without a projectile, or a fragment of one: the last the gunner fired
        boolean unmarked = direct == attacker && source.getEntity() == attacker || direct instanceof Projectile;
        return unmarked && ours(attacker.getVehicle()) && ((VehicleEntity) attacker.getVehicle()).banHand(attacker)
                ? attacker.getPersistentData().getString(TAG) : "";
    }
}
