package com.warfarevehicles.entity;

import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.data.vehicle.DefaultVehicleData;
import com.atsuishio.superbwarfare.data.vehicle.subdata.SeatInfo;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.List;
import java.util.UUID;

public class RAH66Entity extends VehicleEntity {

    /** Badge drawn on this vehicle's container (crate) item. */
    @Override
    public ResourceLocation getVehicleItemIcon() {
        return new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/aircraft.png");
    }

    /** Weapon name in rah_66.json that toggles stealth instead of firing. */
    public static final String STEALTH_WEAPON = "StealthMode";

    private static final EntityDataAccessor<Boolean> STEALTH =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Integer> STEALTH_TICKS =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> STEALTH_COOLDOWN =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.INT);

    public static final int STEALTH_DURATION = 250; // ~12.5 seconds
    public static final int STEALTH_COOLDOWN_TICKS = 300; // 15 s, counted from activation

    /** Lock-on / radar detection range multiplier while stealthed (SW's stealth mechanic). */
    private static final double STEALTH_TRACK_MULTIPLIER = 0.05;

    /**
     * SW's VehicleEntity calls {@link #computed()} from inside defineSynchedData, before our
     * own data entries exist. Left false (no initializer) until they are defined.
     */
    private boolean stealthDataDefined;

    private DefaultVehicleData trackedData;
    private double baseTrackMultiplier = 1.0;

    public RAH66Entity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public RAH66Entity(Level level, double x, double y, double z) {
        this(ModEntities.RAH66.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(STEALTH, false);
        this.entityData.define(STEALTH_TICKS, 0);
        this.entityData.define(STEALTH_COOLDOWN, 0);
        stealthDataDefined = true;
    }

    /** Activates stealth if it is off cooldown. Server side only. */
    public boolean activateStealth() {
        if (this.level().isClientSide() || getStealthCooldown() > 0) return false;
        this.entityData.set(STEALTH_TICKS, STEALTH_DURATION);
        this.entityData.set(STEALTH_COOLDOWN, STEALTH_COOLDOWN_TICKS);
        this.entityData.set(STEALTH, true);
        return true;
    }

    public boolean isStealthActive() {
        return this.entityData.get(STEALTH);
    }

    public int getStealthTicks() {
        return this.entityData.get(STEALTH_TICKS);
    }

    public int getStealthCooldown() {
        return this.entityData.get(STEALTH_COOLDOWN);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) return;
        int ticks = getStealthTicks();
        if (ticks > 0) {
            this.entityData.set(STEALTH_TICKS, ticks - 1);
            if (ticks == 1) this.entityData.set(STEALTH, false);
        }
        int cooldown = getStealthCooldown();
        if (cooldown > 0) this.entityData.set(STEALTH_COOLDOWN, cooldown - 1);
    }

    @Override
    public boolean isInvisible() {
        return isStealthActive() || super.isInvisible();
    }

    /**
     * SW's seekers and radars shrink a vehicle's detection range by its
     * {@code TrackDistanceMultiply}; drop it while stealthed so missiles can't lock on.
     * The computed data is a per-entity copy, so changing it here only affects this helicopter.
     */
    @Override
    public DefaultVehicleData computed() {
        DefaultVehicleData data = super.computed();
        if (!stealthDataDefined) return data;
        if (data != trackedData) {
            trackedData = data;
            baseTrackMultiplier = data.trackDistanceMultiply;
        }
        data.trackDistanceMultiply = isStealthActive()
                ? baseTrackMultiplier * STEALTH_TRACK_MULTIPLIER
                : baseTrackMultiplier;
        return data;
    }

    // ── Stealth Mode weapon: activate stealth instead of firing a projectile ──

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (STEALTH_WEAPON.equals(weaponName)) {
            stealthFromWeapon(living, weaponName);
            return;
        }
        super.vehicleShoot(living, weaponName, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (STEALTH_WEAPON.equals(weaponName)) {
            stealthFromWeapon(living, weaponName);
            return;
        }
        super.vehicleShoot(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = selectedWeaponName(living);
        if (STEALTH_WEAPON.equals(weaponName)) {
            stealthFromWeapon(living, weaponName);
            return;
        }
        super.vehicleShoot(living, uuid, targetPos);
    }

    private void stealthFromWeapon(@Nullable LivingEntity living, String weaponName) {
        if (activateStealth()) {
            playShootSound3p(living, weaponName);
        }
    }

    @Nullable
    private String selectedWeaponName(@Nullable LivingEntity living) {
        int seatIndex = getSeatIndex(living);
        SeatInfo seat = getSeat(seatIndex);
        if (seat == null) return null;
        List<String> weapons = seat.weapons();
        int weaponIndex = getWeaponIndex(seatIndex);
        return weaponIndex >= 0 && weaponIndex < weapons.size() ? weapons.get(weaponIndex) : null;
    }
}
