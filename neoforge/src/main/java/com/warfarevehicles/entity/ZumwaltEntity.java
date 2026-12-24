package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleVecUtils;
import com.atsuishio.superbwarfare.network.message.receive.VehicleShootClientMessage;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.atsuishio.superbwarfare.tools.MinecraftUtil;
import com.warfarevehicles.entity.projectile.Rim162MissileEntity;
import com.warfarevehicles.entity.projectile.VlsMissileEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector4d;

import java.util.UUID;

/**
 * Zumwalt-class destroyer (DDG-1000, CPS refit). Model, seats and weapons come from
 * tools/zumwalt (build_zumwalt.py / update_data.py). WarshipEntity gives it ship handling, the
 * solid hull and its four gun mounts (two 155 mm AGS, two Mk 46), FlightDeckShip the helipad and
 * the radar; this class adds:
 * <ul>
 *   <li>vertical-launch missile rules (SM-6 needs an air lock, unlocked missiles fly to the aim point);</li>
 *   <li>the automatic ESSM defence against missiles fired at the ship;</li>
 *   <li>the stern door.</li>
 * </ul>
 */
public class ZumwaltEntity extends FlightDeckShip implements Stealthy {


    // ── Layout (from tools/zumwalt/update_data.py; local frame in blocks, origin on the waterline,
    //    +z forward, +x port) ──────────────────────────────────────────────────────────────────
    public static final double HELIPAD_Z = -40.0;
    public static final double HELIPAD_Y = 5.867;

    /** Seat indices (data Seats order). */
    /** Half the hull length in blocks (bow / stern from the entity origin), for searches. */
    public static final double HALF_LENGTH = 64.0;

    public static final int SEAT_AGS1 = 1;
    public static final int SEAT_AGS2 = 2;
    public static final int SEAT_MK46_LEFT = 3;
    public static final int SEAT_MK46_RIGHT = 4;
    public static final int SEAT_SPAWNER = 5;
    public static final int SEAT_AUTOMOUNT = 6;

    /** Weapon keys in data/warfare_vehicles/sbw/vehicles/zumwalt.json. */
    public static final String WEAPON_ESSM = "Essm";
    public static final String WEAPON_SM6 = "Sm6";
    public static final String WEAPON_TOMAHAWK = "Tomahawk";
    public static final String WEAPON_CPS = "Cps";
    public static final String WEAPON_ASROC = "Asroc";
    /** The heavy PVLS modules, and how many of them (the aft row) take an anti-submarine missile. */
    public static final int HEAVY_PODS = 10, ASROC_PODS = 5;

    // ── Gun mounts ──────────────────────────────────────────────────────────
    // Ags2 traverses ±110°: further round, its barrel would swing into the deckhouse front.
    // The Mk 46 mounts on the hangar roof face aft when nobody is on them.
    private static final double[] ONE_BARREL = {0.0};
    public static final Mount[] MOUNTS = {
            new Mount("Ags1", SEAT_AGS1, 63.0, 8.5, 0.0, 1.4, 2.0, 9.6, ONE_BARREL, 2.5f, 2f, 0f, 150f, -5f, 70f, 0, 0, -1, "move_agsTurret1", "move_agsBarrel1"),
            new Mount("Ags2", SEAT_AGS2, 80.0, 8.5, 0.0, 1.4, 2.0, 9.6, ONE_BARREL, 2.5f, 2f, 0f, 110f, -5f, 70f, 0, 0, -1, "move_agsTurret2", "move_agsBarrel2"),
            new Mount("Mk46Left", SEAT_MK46_LEFT, 137.8, 15.0, 4.9, 0.9, 0.75, 3.4, ONE_BARREL, 10f, 8f, 180f, 180f, -20f, 70f, 0, 0, -1, "move_mk46L", "move_mk46BarrelL"),
            new Mount("Mk46Right", SEAT_MK46_RIGHT, 137.8, 15.0, -4.9, 0.9, 0.75, 3.4, ONE_BARREL, 10f, 8f, 180f, 180f, -20f, 70f, 0, 0, -1, "move_mk46R", "move_mk46BarrelR"),
    };


    // ── Synced state ────────────────────────────────────────────────────────
    private static final EntityDataAccessor<Boolean> STERN_OPEN =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.BOOLEAN);

    // ── Cloak: see StealthSystem ──
    private static final EntityDataAccessor<Integer> STEALTH_STATE =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> STEALTH_SECONDS =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.INT);
    private static final double STEALTH_SHAKE_RANGE = 512;
    /** No use before the constructor is done: SBW calls into this class from its own. */
    private final StealthSystem stealth = new StealthSystem(this, STEALTH_STATE, STEALTH_SECONDS, STEALTH_SHAKE_RANGE);
    /** Detection range multiplier for seekers and radars while stealthed. */
    private static final double STEALTH_TRACK_MULTIPLIER = 0.05;
    private com.atsuishio.superbwarfare.data.vehicle.DefaultVehicleData trackedData;
    private double baseTrackMultiplier = 1.0;
    private boolean flareHeld;

    private static final float STERN_DOOR_TICKS = 60f;
    private float sternDoor, sternDoorO;

    // ── Missile defence ─────────────────────────────────────────────────────
    private static final int SCAN_INTERVAL = 5;
    private int scanTick;

    // ── Kill feed ───────────────────────────────────────────────────────────
    private static final ResourceLocation KILL_MISSILE = ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/gui/kill/zumwalt_missile.png");
    private static final ResourceLocation KILL_GUN = ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/gui/kill/zumwalt_gun.png");
    private String lastFiredWeapon = "";

    public ZumwaltEntity(EntityType<?> type, Level level) {
        super(type, level);
    }


    public ZumwaltEntity(Level level, double x, double y, double z) {
        this(ModEntities.ZUMWALT.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(net.minecraft.network.syncher.SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(STERN_OPEN, false);
        builder.define(STEALTH_STATE, 0);
        builder.define(STEALTH_SECONDS, 0);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        stealth.save(tag);
        tag.putBoolean("SternOpen", this.entityData.get(STERN_OPEN));
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        stealth.load(tag);
        this.entityData.set(STERN_OPEN, tag.getBoolean("SternOpen"));
    }

    // ── Icons ───────────────────────────────────────────────────────────────

    public void setLastFiredWeapon(String weapon) {
        this.lastFiredWeapon = weapon == null ? "" : weapon;
    }

    /** SBW draws the vehicle icon in the kill feed for crew kills: show a missile or a gun. */
    @Override
    public ResourceLocation getVehicleIcon() {
        return lastFiredWeapon.startsWith("Ags") || lastFiredWeapon.startsWith("Mk46") ? KILL_GUN : KILL_MISSILE;
    }

    @Override
    public ResourceLocation getVehicleItemIcon() {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    // ── Ship ────────────────────────────────────────────────────────────────

    /** Top speed 0.8 b/t (58 km/h, about 31 kn), 0 -> top speed in ~25 s, ~115-block turning circle. */
    private static final Handling HANDLING = new Handling(0.8, 0.25, 0.0016, 0.0011, 0.0022,
            0.012f, 0.015f, 0.35f, 0.025f, 0.35, 0.35, 80);
    private static final Hull HULL = new Hull(HALF_LENGTH, 8.5, 4.5, 23.0);

    private static final Vec3 PAD = new Vec3(0, HELIPAD_Y, HELIPAD_Z);

    @Override
    protected Vec3 pad() {
        return PAD;
    }

    @Override
    public int spawnerSeat() {
        return SEAT_SPAWNER;
    }

    @Override
    public int autoMountSeat() {
        return SEAT_AUTOMOUNT;
    }

    @Override
    public String dockName() {
        return "ZUMWALT";
    }

    @Override
    public boolean hasSonar() {
        return true;
    }

    @Override
    protected Hull hull() {
        return HULL;
    }

    @Override
    protected Handling handling() {
        return HANDLING;
    }

    @Override
    public Mount[] mounts() {
        return MOUNTS;
    }

    @Override
    protected double midship() {
        return 95.0;
    }

    // ── Tick ────────────────────────────────────────────────────────────────

    @Override
    protected void clientTick() {
        super.clientTick();
        sternDoorO = sternDoor;
        sternDoor = Mth.approach(sternDoor, this.entityData.get(STERN_OPEN) ? 1f : 0f, 1f / STERN_DOOR_TICKS);
    }

    @Override
    public StealthSystem stealth() {
        return stealth;
    }

    @Override
    public void onHurt(float amount, @Nullable net.minecraft.world.entity.Entity attacker, boolean send) {
        super.onHurt(amount, attacker, send);
        if (send && amount > 0) stealth.damaged();           // SBW's own burning-out isn't sent
    }

    @Override
    public void tick() {
        super.tick();
        stealth.tick();
        // the cloak hides the ship, not the foam it makes
        if (this.level().isClientSide() && this.isInWater() && !this.isWreck()) {
            com.warfarevehicles.client.fx.WeaponFx.shipWake(this, this.getY() + 0.35, HALF_LENGTH - 3, HALF_LENGTH - 2, 6.5);
        }
    }

    @Override
    public boolean isInvisible() {
        return isStealthActive() || super.isInvisible();
    }

    /** The driver's (seat 1) flare key switches the cloak off or back on; the ship has no flares. */
    @Override
    public void processInput(short keys) {
        boolean flare = (keys & 0x40) != 0;
        boolean pressed = flare && !flareHeld;
        flareHeld = flare;
        if (pressed) stealth.toggle();
        super.processInput((short) (keys & ~0x40));
    }

    @Override
    public void releaseDecoy() {
        // no flares: the flare key works the cloak (processInput)
    }

    /** Seekers and radars shrink their range by this vehicle's TrackDistanceMultiply (per-entity copy). */
    @Override
    public com.atsuishio.superbwarfare.data.vehicle.DefaultVehicleData computed() {
        var data = super.computed();
        if (stealth == null) return data;
        if (data != trackedData) {
            trackedData = data;
            baseTrackMultiplier = data.trackDistanceMultiply;
        }
        data.trackDistanceMultiply = isStealthActive() ? baseTrackMultiplier * STEALTH_TRACK_MULTIPLIER
                : baseTrackMultiplier * StealthSystem.PASSIVE_TRACK_MULTIPLIER;
        return data;
    }

    @Override
    protected void serverTick() {
        if (this.tickCount % 5 == 0) shareHeavyPods();
        if (--scanTick <= 0) {
            scanTick = SCAN_INTERVAL;
            scanAndIntercept();
        }
        super.serverTick();
    }

    // ── Weapons ─────────────────────────────────────────────────────────────

    @Override
    public Vec3 getShootVec(@Nullable Entity entity, float pt) {
        String w = entity == null ? null : this.getGunName(this.getSeatIndex(entity));
        // the PVLS cells point straight up, so SBW's seeker (which looks along the shoot vector)
        // would only lock overhead targets: the missiles seek along the driver's crosshair
        if (entity != null && driverAim != null && this.getSeatIndex(entity) == SEAT_DRIVER && isPvlsMissile(w)) {
            Vec3 d = driverAim.subtract(entity.getEyePosition(pt));
            if (d.lengthSqr() > 1e-6) return d.normalize();
        }
        return super.getShootVec(entity, pt);
    }


    // ── Missiles ────────────────────────────────────────────────────────────

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName, null)) return;
        super.vehicleShoot(living, weaponName, aimIfNone(living, weaponName, null, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName, uuid)) return;
        super.vehicleShoot(living, weaponName, uuid, aimIfNone(living, weaponName, uuid, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = living == null ? null : this.getGunName(this.getSeatIndex(living));
        if (refuse(living, weaponName, uuid)) return;
        super.vehicleShoot(living, uuid, aimIfNone(living, weaponName, uuid, targetPos));
    }

    /** At least SM6_MIN_ALTITUDE blocks clear of the ground or water under it. */
    private boolean isAirborne(Entity target) {
        Vec3 from = target.position();
        HitResult hit = this.level().clip(new ClipContext(from, from.add(0, -SM6_MIN_ALTITUDE, 0),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, target));
        return hit.getType() == HitResult.Type.MISS;
    }

    private static final double SM6_MIN_ALTITUDE = 3.0;

    /** The SM-6 is an air-defence round: it is only launched at a locked target in the air. */
    private boolean refuse(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid) {
        if (!WEAPON_SM6.equals(weaponName)) return false;
        Entity target = uuid == null ? null
                : this.level() instanceof ServerLevel sl ? sl.getEntity(uuid) : EntityFindUtil.findEntity(this.level(), uuid.toString());
        if (target != null && isAirborne(target)) return false;
        if (living instanceof Player p) {
            p.displayClientMessage(Component.translatable("tips.warfare_vehicles.sm6_air_lock"), true);
        }
        return true;
    }

    @Nullable
    private Vec3 driverAim;

    private static boolean isPvlsMissile(@Nullable String w) {
        return WEAPON_ESSM.equals(w) || WEAPON_SM6.equals(w) || WEAPON_TOMAHAWK.equals(w) || WEAPON_ASROC.equals(w) || WEAPON_CPS.equals(w);
    }

    /** The driver's crosshair point: sent by their client every tick, and kept on that client too. */
    public void setDriverAim(Vec3 aim) {
        this.driverAim = aim;
    }

    @Override
    public void setSeatAim(int seat, Vec3 aim) {
        if (seat == SEAT_DRIVER) setDriverAim(aim);
    }

    @Override
    public boolean wantsAim(int seat) {
        return seat == SEAT_DRIVER;
    }

    /** Vertically launched missiles fired without a lock fly to the point the shooter aimed at. */
    @Nullable
    private Vec3 aimIfNone(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid,
                           @Nullable Vec3 targetPos) {
        if (living == null || uuid != null) return targetPos;
        if (!(WEAPON_ESSM.equals(weaponName) || WEAPON_TOMAHAWK.equals(weaponName) || WEAPON_ASROC.equals(weaponName)
                || WEAPON_CPS.equals(weaponName))) {
            return targetPos;
        }
        if (driverAim != null && this.getSeatIndex(living) == SEAT_DRIVER) return driverAim;
        if (targetPos != null) return targetPos;
        Vec3 eye = living.getEyePosition();
        Vec3 end = eye.add(living.getViewVector(1f).scale(1024));
        HitResult hit = this.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, living));
        return hit.getType() == HitResult.Type.MISS ? end : hit.getLocation();
    }

    /** ``crew`` has the anti-submarine missile selected. */
    public boolean aimsAsroc(Entity crew) {
        return WEAPON_ASROC.equals(this.getGunName(this.getSeatIndex(crew)));
    }

    /** The VL-ASROC locks on to things afloat, and to a submerged submarine the ship's sonar hears. */
    public boolean asrocSeeks(Entity e) {
        if (!(e instanceof WarshipEntity) && !(e instanceof VehicleEntity v
                && v.getVehicleType() == com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType.BOAT)) return false;
        if (e instanceof VirginiaEntity sub && sub.isHidden()) return Sonar.hears(this, sub);
        return !Stealthy.hidden(e) && !Stealthy.slipsLock(e);
    }

    /**
     * The Tomahawks and VL-ASROCs share the ten heavy modules: each anti-submarine missile loaded,
     * or aboard and about to be, keeps one of the aft five for itself and Tomahawks get the rest.
     * With none aboard Tomahawks fill all ten. Tomahawks in the way go back into the ship's hold.
     */
    private void shareHeavyPods() {
        GunData asroc = this.getGunData(WEAPON_ASROC), tomahawk = this.getGunData(WEAPON_TOMAHAWK);
        if (asroc == null || tomahawk == null) return;
        int loaded = asroc.ammo.get();
        int kept = Math.min(ASROC_PODS, loaded > 0 ? loaded : asroc.countBackupAmmo(this));
        int free = HEAVY_PODS - kept, extra = tomahawk.ammo.get() - free;
        if (extra <= 0 && tomahawk.get(GunProp.MAGAZINE) == free) return;
        this.modifyGunData(WEAPON_TOMAHAWK, gun -> {
            gun.propertyOverrideString.set("{\"Magazine\":" + free + "}");
            if (extra <= 0) return;
            gun.ammo.set(free);
            if (!gun.hasInfiniteBackupAmmo(this)) gun.selectedAmmoConsumer(gun.get(GunProp.AMMO_CONSUMER)).withdraw(this, extra);
        });
    }

    // ── Stern door ──────────────────────────────────────────────────────────

    public float getSternDoor(float partialTicks) {
        return Mth.lerp(partialTicks, sternDoorO, sternDoor);
    }

    /** The driver's door key: the stern door (there is no side ramp). */
    @Override
    public void toggleDoor(boolean ramp) {
        if (ramp) return;
        this.entityData.set(STERN_OPEN, !this.entityData.get(STERN_OPEN));
    }

    // ── Missile defence ─────────────────────────────────────────────────────

    private void scanAndIntercept() {
        for (MissileProjectile threat : threats()) {
            if (!canIntercept(threat)) continue;
            if (!launchEssm(threat)) break;
            markEngaged(threat);
        }
    }

    /** Ticks lost to launch, the short climb and turning onto the target. */
    private static final int INTERCEPT_OVERHEAD = 8;
    /** Interception must happen at least this many ticks before the threat would hit. */
    private static final int INTERCEPT_MARGIN = 2;

    /**
     * Whether an interceptor ESSM launched now could meet ``threat`` before it hits: flies the
     * threat straight on at its present velocity and looks for the first tick the ESSM's reach
     * (from the ship) covers the distance to it, before it arrives. Otherwise nothing is wasted
     * on it; it is checked again next scan.
     */
    private boolean canIntercept(MissileProjectile threat) {
        GunData data = this.getGunData(WEAPON_ESSM);
        if (data == null) return false;
        double launchSpeed = data.get(GunProp.VELOCITY);
        Vec3 from = this.position().add(0, 6, 0);
        Vec3 p = threat.position(), v = threat.getDeltaMovement();
        double speed = v.length();
        double toHull = Math.max(0, this.distanceToHull(p));
        int impact = speed < 1e-3 ? Rim162MissileEntity.INTERCEPT.maxTicks() : (int) Math.ceil(toHull / speed);
        int last = Math.min(impact - INTERCEPT_MARGIN, Rim162MissileEntity.INTERCEPT.maxTicks());
        for (int t = INTERCEPT_OVERHEAD + 1; t <= last; t++) {
            Vec3 at = p.add(v.scale(t));
            double need = at.distanceTo(from) - Rim162MissileEntity.INTERCEPT.proxFuse();
            if (VlsMissileEntity.reach(Rim162MissileEntity.INTERCEPT, launchSpeed, t - INTERCEPT_OVERHEAD) >= need) return true;
        }
        return false;
    }

    /** One ESSM from the next loaded cell, the way the driver would fire it. */
    private boolean launchEssm(MissileProjectile target) {
        GunData data = this.getGunData(WEAPON_ESSM);
        if (data == null || data.reloading()) return false;
        int ammo = this.getAmmo(data);
        var cells = data.get(GunProp.SHOOT_POS).getPositions();
        if (ammo <= 0 || cells.isEmpty()) return false;
        int index = Math.min(ammo - 1, cells.size() - 1);
        Vec3 cell = cells.get(index);
        Vector4d world = VehicleVecUtils.transformPosition(this.getTransformFromString("Vehicle", 1f), cell.x, cell.y, cell.z);

        Rim162MissileEntity essm = new Rim162MissileEntity(ModEntities.RIM_162.get(), this.level());
        essm.setPos(world.x, world.y, world.z);
        essm.setOwner(this);
        essm.setTargetUuid(target.getStringUUID());
        essm.setInterceptor(true);
        essm.setDamage(data.get(GunProp.DAMAGE).floatValue());
        essm.setExplosionDamage(data.get(GunProp.EXPLOSION_DAMAGE).floatValue());
        essm.setExplosionRadius(data.get(GunProp.EXPLOSION_RADIUS).floatValue());
        essm.setDeltaMovement(new Vec3(0, data.get(GunProp.VELOCITY), 0));
        this.level().addFreshEntity(essm);

        data.ammo.set(ammo - 1);
        MinecraftUtil.sendPacketToTrackingEntity(this,
                new VehicleShootClientMessage(this.getUUID(), this.getUUID(), index, WEAPON_ESSM));
        this.level().playSound(null, world.x, world.y, world.z, SoundEvents.FIREWORK_ROCKET_LAUNCH,
                SoundSource.HOSTILE, 3.0f, 0.8f);
        return true;
    }
}
