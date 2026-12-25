package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.vehicle.DefaultVehicleData;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.UUID;

/**
 * Bell 360 Invictus. Its Hellfires ride in side bays: at the trigger the doors drop, the launchers
 * swing out, the missile goes and it all shuts again. The gear folds away by itself, and with
 * everything stowed seekers and radars pick it up later. The system key brings in the supplemental
 * power unit for a dash.
 */
public class Bell360Entity extends AttackHelicopterEntity {

    private static final EntityDataAccessor<Boolean> BAY_OPEN =
            SynchedEntityData.defineId(Bell360Entity.class, EntityDataSerializers.BOOLEAN);
    /** Power unit: seconds of boost left, or minus the seconds until it is ready again. */
    private static final EntityDataAccessor<Integer> POWER_UNIT =
            SynchedEntityData.defineId(Bell360Entity.class, EntityDataSerializers.INT);

    private static final int BOOST_TICKS = 300, RECHARGE_TICKS = 900;
    /** What the boost adds to the forward speed each tick, nose down by BOOST_PITCH degrees or more. */
    private static final double BOOST = 0.03;
    private static final float BOOST_PITCH = 12;

    /** Ticks the bays stay open after the last shot. */
    private static final int BAY_HOLD = 60;
    private static final double GEAR_UP_HEIGHT = 6.0, GEAR_DOWN_HEIGHT = 4.5;
    /** How much of the usual distance seekers and radars see it from with bays and gear stowed. */
    private static final double CLEAN_TRACK = 0.6;

    private final Part gear = new Part(0), bay = new Part(0);
    private boolean gearUp, padGear;
    private int bayHold, powerTicks;

    /** The shot asked for before the launchers were out (server). */
    @Nullable
    private Shot waiting;

    private record Shot(LivingEntity pilot, @Nullable UUID target, @Nullable Vec3 at) {
    }

    private DefaultVehicleData trackedData;
    private double baseTrack = 1;

    public Bell360Entity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public Bell360Entity(Level level, double x, double y, double z) {
        this(ModEntities.BELL360.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(BAY_OPEN, false);
        builder.define(POWER_UNIT, 0);
    }

    @Override
    protected float groundAttitude() {
        return 4f;
    }

    @Override
    protected double mainWheels() {
        return 2.08;
    }

    @Override
    public void tick() {
        super.tick();
        // over a flight deck the gear stays down for as long as it is there
        padGear = FlightDeckShip.overPad(this, padGear ? 1.0 : 0.0);
        if (heightAboveGround() < GEAR_DOWN_HEIGHT || padGear) gearUp = false;
        else if (heightAboveGround() > GEAR_UP_HEIGHT) gearUp = true;
        gear.toward(gearUp && !this.isWreck() ? 1 : 0, 0.03f);
        tickBays();
        if (!this.level().isClientSide()) tickPowerUnit();
    }

    // ── Weapon bays ─────────────────────────────────────────────────────────

    private void tickBays() {
        if (!this.level().isClientSide()) {
            if (this.isWreck() || this.getNthEntity(SEAT_PILOT) == null) waiting = null;
            bayHold = waiting != null ? BAY_HOLD : reloading() ? 0 : Math.max(0, bayHold - 1);
            if (bayHold > 0 != this.entityData.get(BAY_OPEN)) this.entityData.set(BAY_OPEN, bayHold > 0);
        }
        boolean open = this.entityData.get(BAY_OPEN);
        bay.toward(open ? 1 : 0, open ? 0.1f : 0.05f);
        if (waiting != null && bay.now() >= 1) {
            Shot shot = waiting;
            waiting = null;
            if (this.canShoot(shot.pilot)) this.vehicleShoot(shot.pilot, shot.target, shot.at);
        }
    }

    private boolean reloading() {
        GunData data = this.getGunData(WEAPON_HELLFIRE);
        return data == null || data.ammo.get() <= 0 || data.reloading();
    }

    /** True for a missile that is still inside; it goes as soon as its launcher is out. */
    private boolean waitsForBay(@Nullable LivingEntity living, @Nullable String weapon, @Nullable UUID target, @Nullable Vec3 at) {
        if (living == null || !WEAPON_HELLFIRE.equals(weapon) || this.level().isClientSide()) return false;
        if (bay.now() >= 1) {
            bayHold = BAY_HOLD;
            return false;
        }
        waiting = new Shot(living, target, at);
        return true;
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (!waitsForBay(living, weaponName, null, targetPos)) super.vehicleShoot(living, weaponName, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (!waitsForBay(living, weaponName, uuid, targetPos)) super.vehicleShoot(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (!waitsForBay(living, weaponOf(living), uuid, targetPos)) super.vehicleShoot(living, uuid, targetPos);
    }

    // ── Supplemental power unit ─────────────────────────────────────────────

    /** Seconds of boost left, or minus the seconds until it is ready again; 0 when ready. */
    public int powerUnit() {
        return this.entityData.get(POWER_UNIT);
    }

    @Override
    public void togglePilotSystem(Player pilot) {
        if (this.isWreck() || powerTicks != 0) return;
        if (this.getPower() < 0.03f) {
            pilot.displayClientMessage(Component.translatable("tips.warfare_vehicles.spu_engine"), true);
            return;
        }
        powerTicks = BOOST_TICKS;
    }

    private void tickPowerUnit() {
        if (powerTicks > 0 && --powerTicks == 0) powerTicks = -RECHARGE_TICKS;
        else if (powerTicks < 0) powerTicks++;
        int seconds = powerTicks > 0 ? (powerTicks + 19) / 20 : -((-powerTicks + 19) / 20);
        if (seconds != powerUnit()) this.entityData.set(POWER_UNIT, seconds);
    }

    /** The extra power goes into speed once the nose is down. */
    @Override
    public void travel() {
        if (powerUnit() > 0 && !this.onGround() && !this.isWreck() && this.getPower() > 0.03f) {
            Vec3 look = this.getLookAngle();
            double push = BOOST * Mth.clamp(this.getXRot() / BOOST_PITCH, 0, 1);
            this.setDeltaMovement(this.getDeltaMovement().add(look.x * push, 0, look.z * push));
        }
        super.travel();
    }

    // ── Signature ───────────────────────────────────────────────────────────

    /** Bays shut and gear up. */
    public boolean isClean() {
        return gearUp && bay != null && bay.now() <= 0;
    }

    /** The computed data is a copy of this helicopter's own, so changing it here affects no other. */
    @Override
    public DefaultVehicleData computed() {
        DefaultVehicleData data = super.computed();
        if (bay == null) return data;                          // SBW calls this from its own constructor
        if (data != trackedData) {
            trackedData = data;
            baseTrack = data.trackDistanceMultiply;
        }
        data.trackDistanceMultiply = baseTrack * (isClean() ? CLEAN_TRACK : 1);
        return data;
    }

    // ── For the renderer ────────────────────────────────────────────────────

    /** Landing gear: 0 down, 1 up. */
    public float gear(float pt) {
        return gear.at(pt);
    }

    /** Weapon bays: 0 shut, 1 launchers out. */
    public float bay(float pt) {
        return bay.at(pt);
    }
}
