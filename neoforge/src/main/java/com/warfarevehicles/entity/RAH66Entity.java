package com.warfarevehicles.entity;

import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.data.vehicle.DefaultVehicleData;
import com.atsuishio.superbwarfare.data.vehicle.subdata.SeatInfo;
import com.atsuishio.superbwarfare.client.animation.entity.VehicleAnimationInstance;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.nbt.CompoundTag;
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
import java.util.function.Function;

public class RAH66Entity extends VehicleEntity implements Stealthy {

    /** Bay missile weapon and how many rounds the doors carry (one model per round). */
    public static final String HELLFIRE_WEAPON = "Hellfire";
    public static final int BAY_HELLFIRES = 6;
    public static final String STINGER_WEAPON = "Stinger";
    public static final int WING_STINGERS = 12;
    /** The XM301 is stowed while cloaked and has to swing out before it can fire. */
    private static final String CANNON_WEAPON = "Cannon";

    private static final EntityDataAccessor<Integer> STEALTH_STATE =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> STEALTH_SECONDS =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.INT);

    /** Optional fits: Longbow mast radar and EFAMS stub wings, fitted by default (NBT "MastRadar" / "NoEfams"). */
    private static final EntityDataAccessor<Boolean> MAST_RADAR =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> EFAMS =
            SynchedEntityData.defineId(RAH66Entity.class, EntityDataSerializers.BOOLEAN);

    /** Missiles homing on it within this many blocks lose it when it cloaks. */
    private static final double STEALTH_SHAKE_RANGE = 320;
    /** The cloak. No use before the constructor is done: SBW calls into this class from its own. */
    private final StealthSystem stealth = new StealthSystem(this, STEALTH_STATE, STEALTH_SECONDS, STEALTH_SHAKE_RANGE);
    /** Ticks the XM301 needs to swing out of its fairing after the cloak drops. */
    private static final int GUN_DEPLOY_TICKS = 24;
    private int gunDeploy;

    /** Lock-on / radar detection range multiplier while stealthed (SW's stealth mechanic). */
    private static final double STEALTH_TRACK_MULTIPLIER = 0.05;

    private DefaultVehicleData trackedData;
    private double baseTrackMultiplier = 1.0;

    /**
     * Creates the client-side animation instance (moving gun, bays, gear, canopy). Set by the
     * client setup so this common class never loads client-only classes on a server.
     */
    public static Function<VehicleEntity, VehicleAnimationInstance<VehicleEntity>> clientAnimationFactory;
    private VehicleAnimationInstance<VehicleEntity> stateAnimations;
    private boolean stateAnimationsCreated;

    @Override
    public VehicleAnimationInstance<VehicleEntity> getAnimationInstance() {
        if (level().isClientSide() && clientAnimationFactory != null) {
            if (!stateAnimationsCreated) {
                stateAnimationsCreated = true;
                stateAnimations = clientAnimationFactory.apply(this);
            }
            if (stateAnimations != null) return stateAnimations;
        }
        return super.getAnimationInstance();
    }

    public RAH66Entity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public RAH66Entity(Level level, double x, double y, double z) {
        this(ModEntities.RAH66.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(net.minecraft.network.syncher.SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(STEALTH_STATE, 0);
        builder.define(STEALTH_SECONDS, 0);
        builder.define(MAST_RADAR, false);
        builder.define(EFAMS, true);
    }

    @Override
    public StealthSystem stealth() {
        return stealth;
    }

    public boolean hasMastRadar() {
        return this.entityData.get(MAST_RADAR);
    }

    public boolean hasEfams() {
        return this.entityData.get(EFAMS);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.entityData.set(MAST_RADAR, tag.getBoolean("MastRadar"));
        this.entityData.set(EFAMS, !tag.getBoolean("NoEfams"));
        stealth.load(tag);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("MastRadar", hasMastRadar());
        tag.putBoolean("NoEfams", !hasEfams());
        stealth.save(tag);
    }

    /** Ticks the helicopter has to sit still on the ground before the engine shuts down. */
    public static final int LANDED_TICKS = 20;
    private int landedTicks;

    /** Fully landed: on the ground (gear on the surface, not just extended), still, for a second. */
    public boolean isLanded() {
        return landedTicks > LANDED_TICKS;
    }

    @Override
    public void tick() {
        super.tick();
        updateGear();
        shutDownWhenLanded();
        if (isStealthActive()) gunDeploy = GUN_DEPLOY_TICKS;
        else if (gunDeploy > 0) gunDeploy--;
        stealth.tick();
    }

    @Override
    public void onHurt(float amount, @Nullable net.minecraft.world.entity.Entity attacker, boolean send) {
        super.onHurt(amount, attacker, send);
        if (send && amount > 0) stealth.damaged();           // SBW's own burning-out isn't sent
    }

    /** Any shot drops the cloak. */
    @Override
    public void afterShoot(@Nullable com.atsuishio.superbwarfare.data.gun.GunData gunData, Vec3 shootVec) {
        super.afterShoot(gunData, shootVec);
        stealth.fired();
    }

    /**
     * Once it has landed (on the ground, still, pilot not pulling the collective) the engine
     * winds down and every rotor stops; pulling the collective starts it again as usual.
     */
    private void shutDownWhenLanded() {
        boolean landed = onGround() && getDeltaMovement().horizontalDistance() < 0.05 && !forwardInputDown();
        landedTicks = landed ? landedTicks + 1 : 0;
        if (landedTicks <= LANDED_TICKS) return;
        // spool down gradually (same rate SBW uses for an empty helicopter on the ground)
        setPower(getPower() * 0.99f);
        if (getPower() < 0.0005f) {
            setPower(0f);
            setEngineStart(false);
            setEngineStartOver(false);
        }
    }

    @Override
    public boolean isInvisible() {
        return isStealthActive() || super.isInvisible();
    }

    /**
     * SW's seekers and radars shrink a vehicle's detection range by its
     * {@code TrackDistanceMultiply}; drop it while cloaked so missiles can't lock on.
     * The computed data is a per-entity copy, so changing it here only affects this helicopter.
     */
    @Override
    public DefaultVehicleData computed() {
        DefaultVehicleData data = super.computed();
        if (stealth == null) return data;
        if (data != trackedData) {
            trackedData = data;
            baseTrackMultiplier = data.trackDistanceMultiply;
        }
        data.trackDistanceMultiply = isStealthActive()
                ? baseTrackMultiplier * STEALTH_TRACK_MULTIPLIER
                : baseTrackMultiplier * StealthSystem.PASSIVE_TRACK_MULTIPLIER;
        return data;
    }

    // ── Flare key (SBW's decoy key) switches the cloak off and on; no flares ──

    @Override
    public void processInput(short keys) {
        // the flare key never releases flares or smoke here: near a Zumwalt with a free helipad it
        // docks (or cancels docking), otherwise it switches the cloak off or back on. Edge-detected with our own
        // flag, since SBW's decoy-input state is never set for this helicopter.
        boolean flare = (keys & 0x40) != 0;
        boolean pressed = flare && !flareHeld;
        flareHeld = flare;
        if (pressed && !level().isClientSide() && !ZumwaltEntity.toggleDocking(this)
                && ZumwaltEntity.findDockingShip(this) == null) {
            stealth.toggle();
        }
        super.processInput((short) (keys & ~0x40));
    }

    private boolean flareHeld;

    @Override
    public void releaseDecoy() {
        // no flares: the decoy key works the cloak (processInput)
    }

    // ── Weapons that can't fire in the current state ──

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (gunStowed(weaponName)) return;
        super.vehicleShoot(living, weaponName, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (gunStowed(weaponName)) return;
        super.vehicleShoot(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = selectedWeaponName(living);
        if (gunStowed(weaponName)) return;
        super.vehicleShoot(living, uuid, targetPos);
    }

    /** Bay is being reloaded (or emptied and waiting for it): the doors close until it's done. */
    public boolean hellfiresReloading() {
        var data = getGunData(HELLFIRE_WEAPON);
        return getAmmoCount(HELLFIRE_WEAPON) <= 0 || data != null && data.reloading();
    }

    /** The XM301 is stowed while cloaked: pulling the trigger drops the cloak and it fires once it is out; the bay doors can't open (no Hellfire) with the gear down. */
    private boolean gunStowed(@Nullable String weaponName) {
        if (CANNON_WEAPON.equals(weaponName) && isStealthActive()) stealth.fired();
        return CANNON_WEAPON.equals(weaponName) && gunDeploy > 0
                || HELLFIRE_WEAPON.equals(weaponName) && !isGearUp();
    }

    // ── Landing gear: up above GEAR_UP_HEIGHT, down again below GEAR_DOWN_HEIGHT ──
    public static final double GEAR_UP_HEIGHT = 6.0;
    public static final double GEAR_DOWN_HEIGHT = 4.5;
    private boolean gearUp;
    private boolean padGear;
    private double heightAboveGround;

    /** Same on server and every client: derived from the helicopter's position each tick. */
    private void updateGear() {
        Vec3 from = position();
        Vec3 to = from.add(0, -(GEAR_UP_HEIGHT + 1), 0);
        var hit = level().clip(new net.minecraft.world.level.ClipContext(from, to,
                net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.ANY, this));
        heightAboveGround = hit.getType() == net.minecraft.world.phys.HitResult.Type.MISS ? GEAR_UP_HEIGHT + 1 : from.y - hit.getLocation().y;
        // over a Zumwalt's pad the gear comes down and stays down for as long as it is there
        // (it has to get a block clear of the zone before it retracts, so it can't flicker)
        padGear = ZumwaltEntity.overPad(this, padGear ? 1.0 : 0.0);
        if (heightAboveGround < GEAR_DOWN_HEIGHT || padGear) gearUp = false;
        else if (heightAboveGround > GEAR_UP_HEIGHT) gearUp = true;
    }

    public boolean isGearUp() {
        return gearUp;
    }

    public double getHeightAboveGround() {
        return heightAboveGround;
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
