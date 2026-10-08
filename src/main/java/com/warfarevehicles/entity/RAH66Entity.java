package com.warfarevehicles.entity;

import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.entity.vehicle.base.GeoVehicleEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

public class RAH66Entity extends GeoVehicleEntity {

    /** Badge drawn on this vehicle's container (crate) item. */
    @Override
    public ResourceLocation getVehicleItemIcon() {
        return new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/aircraft.png");
    }

    private static final EntityDataAccessor<Boolean> STEALTH =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.BOOLEAN);

    private static final int STEALTH_DURATION = 250; // ~12.5 seconds
    private int stealthTicks = 0;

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
    }

    public void activateStealth() {
        stealthTicks = STEALTH_DURATION;
        this.entityData.set(STEALTH, true);
    }

    public boolean isStealthActive() {
        return this.entityData.get(STEALTH);
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.level().isClientSide() && stealthTicks > 0) {
            stealthTicks--;
            if (stealthTicks == 0) {
                this.entityData.set(STEALTH, false);
            }
        }
    }

    @Override
    public boolean isInvisible() {
        return isStealthActive() || super.isInvisible();
    }
}
