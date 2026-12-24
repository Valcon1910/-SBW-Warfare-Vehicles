package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleVecUtils;
import com.atsuishio.superbwarfare.item.container.ContainerBlockItem;
import com.atsuishio.superbwarfare.network.message.receive.VehicleShootClientMessage;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.atsuishio.superbwarfare.tools.MinecraftUtil;
import com.warfarevehicles.entity.projectile.Rim162MissileEntity;
import com.warfarevehicles.entity.projectile.VlsMissileEntity;
import com.warfarevehicles.init.ModEntities;
import com.warfarevehicles.menu.ZumwaltHelipadMenu;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.network.protocol.game.ClientboundMoveVehiclePacket;
import net.minecraft.network.protocol.game.ClientboundTeleportEntityPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector4d;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Zumwalt-class destroyer (DDG-1000, CPS refit). Model, seats and weapons come from
 * tools/zumwalt (build_zumwalt.py / update_data.py). WarshipEntity gives it ship handling, the
 * solid hull and its four gun mounts (two 155 mm AGS, two Mk 46); this class adds:
 * <ul>
 *   <li>vertical-launch missile rules (SM-6 needs an air lock, unlocked missiles fly to the aim point);</li>
 *   <li>the automatic ESSM defence against missiles fired at the ship;</li>
 *   <li>the helipad: a crate menu that deploys helicopters onto the pad, anchoring, and docking
 *       of nearby helicopters (on their flare key);</li>
 *   <li>the stern door.</li>
 * </ul>
 */
public class ZumwaltEntity extends WarshipEntity implements Stealthy {


    // ── Layout (from tools/zumwalt/update_data.py; local frame in blocks, origin on the waterline,
    //    +z forward, +x port) ──────────────────────────────────────────────────────────────────
    public static final double HELIPAD_Z = -40.0;
    public static final double HELIPAD_Y = 5.867;

    /** Seat indices (data Seats order). */
    /** Half the hull length in blocks (bow / stern from the entity origin), for searches. */
    public static final double HALF_LENGTH = 64.0;

    public static final int SEAT_DRIVER = 0;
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
    private static final EntityDataAccessor<String> ATTACHED_VEHICLE_UUID =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<String> DOCKING_UUID =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.STRING);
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
    private static final double INTERCEPT_RANGE = 160.0;
    private static final int SCAN_INTERVAL = 5;
    private static final double HEADING_RANGE = 96.0;
    private final Set<UUID> interceptedMissiles = new HashSet<>();
    private int scanTick;

    // ── Docking ─────────────────────────────────────────────────────────────
    /** Search radius for ships round a helicopter (blocks). */
    public static final double DOCK_RANGE = 48.0;
    /** A helicopter can dock within this horizontal distance of the landing circle... */
    public static final double DOCK_RADIUS = 5.0;
    /** ...and at most this high above the pad (blocks). */
    public static final double DOCK_ALTITUDE = 7.0;
    private static final double DOCK_SLIDE = 0.35;   // blocks / tick across
    private static final double DOCK_SINK = 0.15;    // blocks / tick down

    // ── Kill feed ───────────────────────────────────────────────────────────
    private static final ResourceLocation KILL_MISSILE = ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/gui/kill/zumwalt_missile.png");
    private static final ResourceLocation KILL_GUN = ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/gui/kill/zumwalt_gun.png");
    private String lastFiredWeapon = "";

    private final Map<UUID, Integer> seatedAt = new HashMap<>();

    public ZumwaltEntity(EntityType<?> type, Level level) {
        super(type, level);
    }


    /** The radar runs whenever someone is at the helm and the ship has power, moving or not. */
    public boolean isRadarActive() {
        return !this.isWreck() && this.getNthEntity(SEAT_DRIVER) != null && this.getEnergy() > 0;
    }

    /** Rotating radar plate on the mast: spins up while the radar is on, coasts down when off. */
    private float radarAngle, radarAngleO, radarSpin;
    private static final float RADAR_RPM_DEG_PER_TICK = 9f;    // 27 rpm

    public float getRadarAngle(float pt) {
        return Mth.lerp(pt, radarAngleO, radarAngle);
    }

    public ZumwaltEntity(Level level, double x, double y, double z) {
        this(ModEntities.ZUMWALT.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(net.minecraft.network.syncher.SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(ATTACHED_VEHICLE_UUID, "");
        builder.define(DOCKING_UUID, "");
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
        sternDoorO = sternDoor;
        sternDoor = Mth.approach(sternDoor, this.entityData.get(STERN_OPEN) ? 1f : 0f, 1f / STERN_DOOR_TICKS);
        radarSpin = Mth.approach(radarSpin, isRadarActive() ? RADAR_RPM_DEG_PER_TICK : 0f, 0.15f);
        radarAngleO = radarAngle;
        radarAngle += radarSpin;
        if (radarAngle > 360f) {
            radarAngle -= 360f;
            radarAngleO -= 360f;
        }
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
        tickDocking();
        tickAttachedVehicle();
        tickSeatTransitions();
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


    // ── Driver camera ───────────────────────────────────────────────────────
    // Right-click (zoom) with the missiles keeps the third-person view round the ship (SBW would
    // jump to the fixed bridge camera, inside the tower); only the field of view narrows a little.

    @Override
    @net.neoforged.api.distmarker.OnlyIn(net.neoforged.api.distmarker.Dist.CLIENT)
    public net.minecraft.world.phys.Vec2 getCameraRotation(float partialTicks, Player player, boolean zoom, boolean isFirstPerson) {
        return super.getCameraRotation(partialTicks, player, zoom && !thirdPersonZoom(player, isFirstPerson), isFirstPerson);
    }

    @Override
    @net.neoforged.api.distmarker.OnlyIn(net.neoforged.api.distmarker.Dist.CLIENT)
    public Vec3 getCameraPosition(float partialTicks, Player player, boolean zoom, boolean isFirstPerson) {
        return super.getCameraPosition(partialTicks, player, zoom && !thirdPersonZoom(player, isFirstPerson), isFirstPerson);
    }

    private boolean thirdPersonZoom(Player player, boolean isFirstPerson) {
        return !isFirstPerson && this.getSeatIndex(player) == SEAT_DRIVER;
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

    public void toggleSternDoor() {
        this.entityData.set(STERN_OPEN, !this.entityData.get(STERN_OPEN));
    }

    // ── Helipad: anchoring ──────────────────────────────────────────────────

    public boolean hasAttachedVehicle() {
        return !this.entityData.get(ATTACHED_VEHICLE_UUID).isEmpty();
    }

    public boolean isDocking() {
        return !this.entityData.get(DOCKING_UUID).isEmpty();
    }

    public boolean isDocking(Entity heli) {
        return heli.getStringUUID().equals(this.entityData.get(DOCKING_UUID));
    }

    @Nullable
    public VehicleEntity getAttachedVehicle() {
        return findVehicle(this.entityData.get(ATTACHED_VEHICLE_UUID), true);
    }

    @Nullable
    private VehicleEntity findVehicle(String uuid, boolean aliveOnly) {
        if (uuid == null || uuid.isEmpty()) return null;
        UUID id;
        try {
            id = UUID.fromString(uuid);
        } catch (IllegalArgumentException ex) {
            return null;
        }
        if (this.level() instanceof ServerLevel sl) {
            return sl.getEntity(id) instanceof VehicleEntity ve && (ve.isAlive() || !aliveOnly) ? ve : null;
        }
        // client: no UUID index, but the aircraft is always close to the ship
        for (VehicleEntity ve : this.level().getEntitiesOfClass(VehicleEntity.class,
                this.getBoundingBox().inflate(DOCK_RANGE + 16), e -> e.getUUID().equals(id))) {
            return ve.isAlive() || !aliveOnly ? ve : null;
        }
        return null;
    }

    public void setAttachedVehicle(@Nullable VehicleEntity v) {
        if (v == null && !this.level().isClientSide()) {    // letting go: it falls and flies normally again
            // (destroyed ones too, so a wreck drops instead of hanging where the pad was)
            VehicleEntity old = findVehicle(this.entityData.get(ATTACHED_VEHICLE_UUID), false);
            if (old != null) old.setNoGravity(false);
        }
        this.entityData.set(ATTACHED_VEHICLE_UUID, v == null ? "" : v.getUUID().toString());
    }

    /** World position of the landing circle. */
    public Vec3 padPosition() {
        return padAt(this.getX(), this.getY(), this.getZ(), this.getYRot());
    }

    private static Vec3 padAt(double x, double y, double z, float yawDeg) {
        double yawRad = Math.toRadians(yawDeg);
        return new Vec3(x - HELIPAD_Z * Math.sin(yawRad), y + HELIPAD_Y, z + HELIPAD_Z * Math.cos(yawRad));
    }

    /** Moves up to ``max`` energy from the ship's battery into ``v``'s (as much as it can take). */
    private void chargeFromShip(VehicleEntity v, int max) {
        if (!v.hasEnergyStorage() || !this.hasEnergyStorage()) return;
        int amount = Math.min(max, Math.min(v.getMaxEnergy() - v.getEnergy(), this.getEnergy()));
        if (amount <= 0) return;
        v.setEnergy(v.getEnergy() + amount);
        this.setEnergy(this.getEnergy() - amount);
    }

    /** Where the landing circle was at the end of the previous tick (for interpolation). */
    public Vec3 padPositionO() {
        return padAt(this.xo, this.yo, this.zo, this.yRotO);
    }

    /** A parked aircraft stays pinned to the pad until its pilot spins the engine up. */
    /** Ticks after anchoring a docked helicopter while its rotors spin down (it stays glued). */
    private static final int PARK_SETTLE_TICKS = 20;
    private int parkSettle;

    /** Zumwalts within docking reach of ``heli``, from the level's warship list (no entity search). */
    private static List<ZumwaltEntity> shipsNear(Entity heli) {
        AABB reach = heli.getBoundingBox().inflate(DOCK_RANGE + 70, 60, DOCK_RANGE + 70);
        List<ZumwaltEntity> out = new ArrayList<>(1);
        for (WarshipEntity w : WarshipCollision.ships(heli.level())) {
            if (w instanceof ZumwaltEntity ship && !ship.isRemoved() && ship.getBoundingBox().intersects(reach)) out.add(ship);
        }
        return out;
    }

    /** Parked on a Zumwalt's pad, or docking and already lined up over it (both sides): gear down. */
    public static boolean isOnShip(Entity heli) {
        String id = heli.getStringUUID();
        for (ZumwaltEntity ship : shipsNear(heli)) {
            if (id.equals(ship.entityData.get(ATTACHED_VEHICLE_UUID))) return true;
            if (id.equals(ship.entityData.get(DOCKING_UUID))) {         // lined up over the pad
                Vec3 pad = ship.padPosition();
                double dx = heli.getX() - pad.x, dz = heli.getZ() - pad.z;
                if (dx * dx + dz * dz < 0.12 * 0.12) return true;
            }
        }
        return false;
    }

    /** Height (blocks) a spinning-up helicopter's own lift must raise it off the pad to be let go. */
    private static final double LIFTOFF_CLEARANCE = 0.3;

    /** Size (blocks) of the space over the pad where a helicopter's gear comes down. */
    private static final double GEAR_ZONE_HALF_WIDTH = 7.0;
    private static final double GEAR_ZONE_HEIGHT = 8.0;

    /** Within GEAR_ZONE_HALF_WIDTH (+ ``margin``) of a Zumwalt's pad centre and up to GEAR_ZONE_HEIGHT above it. */
    public static boolean overPad(Entity heli, double margin) {
        for (ZumwaltEntity ship : shipsNear(heli)) {
            Vec3 pad = ship.padPosition();
            double dy = heli.getY() - pad.y, w = GEAR_ZONE_HALF_WIDTH + margin;
            if (Math.abs(heli.getX() - pad.x) <= w && Math.abs(heli.getZ() - pad.z) <= w
                    && dy >= -1.0 - margin && dy <= GEAR_ZONE_HEIGHT + margin) return true;
        }
        return false;
    }

    /** How close (blocks) to resting on the pad a vehicle has to be for the pad to anchor it. */
    private static final double PARK_HEIGHT = 0.6;

    /**
     * A vehicle that lands or drives onto the pad and stops (engine off) is anchored there like a
     * docked helicopter, so it rides the ship instead of sliding off.
     */
    private void anchorParkedVehicle() {
        if (hasAttachedVehicle() || isDocking() || this.isWreck() || this.tickCount % 10 != 0) return;
        Vec3 pad = padPosition();
        AABB area = new AABB(pad.x - DOCK_RADIUS, pad.y - PARK_HEIGHT, pad.z - DOCK_RADIUS,
                pad.x + DOCK_RADIUS, pad.y + PARK_HEIGHT, pad.z + DOCK_RADIUS);
        for (VehicleEntity v : this.level().getEntitiesOfClass(VehicleEntity.class, area, v -> v != this
                && !(v instanceof WarshipEntity) && v.isAlive() && !v.isWreck() && v.getHealth() > 0f
                && v.getVehicle() == null && stopped(v))) {
            double dx = v.getX() - pad.x, dz = v.getZ() - pad.z;
            if (dx * dx + dz * dz > DOCK_RADIUS * DOCK_RADIUS || Math.abs(v.getY() - pad.y) > PARK_HEIGHT) continue;
            v.setPos(pad.x, pad.y, pad.z);
            v.setDeltaMovement(Vec3.ZERO);
            setAttachedVehicle(v);
            pushPose(v);
            return;
        }
    }

    /** Engine off; a ground vehicle in reverse has negative power. */
    private static boolean stopped(VehicleEntity v) {
        return Math.abs(v.getEntityData().get(VehicleEntity.POWER)) < 0.01f;
    }

    private void tickAttachedVehicle() {
        anchorParkedVehicle();
        if (!hasAttachedVehicle()) return;
        VehicleEntity attached = getAttachedVehicle();
        if (attached == null || attached.isWreck() || attached.getHealth() <= 0f || this.isWreck()) {   // gone, grabbed or destroyed
            setAttachedVehicle(null);
            return;
        }
        float power = attached.getEntityData().get(VehicleEntity.POWER);
        Vec3 pad = padPosition();
        boolean spinning = false;
        if (parkSettle > 0) {                              // just anchored: rotors spin down
            parkSettle--;
            attached.getEntityData().set(VehicleEntity.POWER, parkSettle == 0 ? 0f : power * 0.8f);
        } else if (isHelicopter(attached) ? power > 0f : !stopped(attached)) {
            if (!isHelicopter(attached)) {                 // a ground vehicle drives off
                setAttachedVehicle(null);
                return;
            }
            // rotors turning: it keeps its own weight and lift, held only sideways and from
            // below; once the lift carries it clear of the pad it is let go
            if (attached.getY() > pad.y + LIFTOFF_CLEARANCE) {
                setAttachedVehicle(null);
                return;
            }
            spinning = true;
        }
        chargeFromShip(attached, Math.max(1, attached.getMaxEnergy() / 200));   // tops up in ~10 s
        // glued: no gravity or drift of its own while parked, so its own tick can't pull it off
        // the pad between the ship's ticks
        attached.setNoGravity(!spinning);
        if (!(attached.getFirstPassenger() instanceof Player)) {   // a pilot's client pins it itself
            attached.setPos(pad.x, spinning ? Math.max(pad.y, attached.getY()) : pad.y, pad.z);
            Vec3 v = attached.getDeltaMovement();
            attached.setDeltaMovement(0, spinning ? Math.max(0, v.y) : 0, 0);
            attached.setYRot(this.getYRot());
        }
        // (clients pin it to their own copy of the pad: see pinToPad)
    }

    // ── A solid hull (WarshipEntity) ──────────────────────────────────────────

    /** A helicopter being docked passes through the hull on its way down to the pad. */
    @Override
    protected boolean hullPassable(Entity entity) {
        return entity.getStringUUID().equals(this.entityData.get(DOCKING_UUID));
    }

    /** The aircraft parked on the pad is held there by the ship, not carried or pushed. */
    @Override
    protected boolean heldByShip(Entity entity) {
        return entity.getStringUUID().equals(this.entityData.get(ATTACHED_VEHICLE_UUID));
    }


    /** Lets go of a parked or docking aircraft when the ship is destroyed or picked up. */
    @Override
    public void remove(RemovalReason reason) {
        if (!this.level().isClientSide() && reason.shouldDestroy()) {
            setAttachedVehicle(null);
            this.entityData.set(DOCKING_UUID, "");
            releaseDockGravity();
        }
        super.remove(reason);
    }

    /**
     * Puts a parked aircraft back on the pad. Clients call it after every entity has ticked: their
     * copy of the ship floats on its own and can sit a little higher or lower than the server's,
     * and the aircraft's own physics would otherwise drop it between ticks.
     */
    public void pinToPad() {
        if (!hasAttachedVehicle() || this.isWreck()) return;
        VehicleEntity attached = getAttachedVehicle();
        if (attached == null || attached.isWreck() || attached.getHealth() <= 0f) return;   // (take-off: the server lets go, then this stops)
        // the pad's previous and current positions, so the aircraft interpolates exactly as the
        // ship does between ticks and renders glued to the deck instead of snapping each tick
        Vec3 pad = padPosition(), padO = padPositionO();
        if (attached.getEntityData().get(VehicleEntity.POWER) > 0f && isHelicopter(attached)
                && attached.getY() > pad.y) {
            // rotors turning and its lift raising it: held sideways only, so it can lift off
            // (the server lets go once it is clear of the pad)
            attached.setPos(pad.x, attached.getY(), pad.z);
            attached.xo = attached.xOld = padO.x;
            attached.zo = attached.zOld = padO.z;
            attached.setYRot(this.getYRot());
            attached.yRotO = this.yRotO;
            return;
        }
        attached.setPos(pad.x, pad.y, pad.z);
        attached.setDeltaMovement(Vec3.ZERO);
        attached.setYRot(this.getYRot());
        attached.yRotO = this.yRotO;
        attached.setXRot(0f);
        attached.xRotO = 0f;
        attached.xo = padO.x;
        attached.yo = padO.y;
        attached.zo = padO.z;
        attached.xOld = padO.x;
        attached.yOld = padO.y;
        attached.zOld = padO.z;
        attached.setOnGround(true);
    }

    /**
     * Sends a server-placed aircraft's pose to the clients: its pilot's client owns a piloted
     * vehicle's position and would otherwise overwrite ours.
     */
    private void pushPose(VehicleEntity v) {
        if (!(this.level() instanceof ServerLevel sl)) return;
        sl.getChunkSource().broadcast(v, new ClientboundTeleportEntityPacket(v));
        if (v.getControllingPassenger() instanceof ServerPlayer pilot) {
            pilot.connection.send(new ClientboundMoveVehiclePacket(v));
        }
    }

    // ── Helipad: docking ────────────────────────────────────────────────────

    public static boolean isHelicopter(@Nullable Entity e) {
        return e instanceof VehicleEntity v && v.getVehicleType() == VehicleType.HELICOPTER;
    }

    /** The pad is free to take a helicopter (nothing parked, nothing docking, ship not under way). */
    public boolean canAcceptDock() {
        return !hasAttachedVehicle() && !isDocking() && !this.isWreck() && !isUnderWay();
    }

    /** Horizontal speed (blocks/tick) above which the ship counts as moving: no docking then. */
    private static final double DOCK_MAX_SHIP_SPEED = 0.03;

    /** The ship is moving across the water (bobbing doesn't count). Works on both sides. */
    public boolean isUnderWay() {
        double dx = this.getX() - this.xo, dz = this.getZ() - this.zo;
        return dx * dx + dz * dz > DOCK_MAX_SHIP_SPEED * DOCK_MAX_SHIP_SPEED;
    }

    /** A Zumwalt near this helicopter whose pad is free, or null. Works on both sides. */
    @Nullable
    public static ZumwaltEntity findDockableShip(Entity heli) {
        if (!isHelicopter(heli) || heli.getVehicle() != null) return null;
        for (ZumwaltEntity ship : shipsNear(heli)) {
            Vec3 pad = ship.padPosition();
            double dx = heli.getX() - pad.x, dz = heli.getZ() - pad.z;
            if (ship.canAcceptDock() && dx * dx + dz * dz < DOCK_RADIUS * DOCK_RADIUS
                    && heli.getY() > pad.y - 2 && heli.getY() - pad.y <= DOCK_ALTITUDE) {
                return ship;
            }
        }
        return null;
    }

    /** The ship currently docking this helicopter (client and server), or null. */
    @Nullable
    public static ZumwaltEntity findDockingShip(Entity heli) {
        for (ZumwaltEntity ship : shipsNear(heli)) {
            if (ship.isDocking(heli)) return ship;
        }
        return null;
    }

    /**
     * The helicopter's flare key (VehicleEntityDockMixin, RAH66Entity): cancels a docking in
     * progress, otherwise starts one if a ship with a free pad is near. Returns true if it did
     * either (the key is then used up).
     */
    public static boolean toggleDocking(VehicleEntity heli) {
        if (heli.level().isClientSide()) return false;
        ZumwaltEntity docking = findDockingShip(heli);
        if (docking != null) {
            docking.entityData.set(DOCKING_UUID, "");         // pilot takes back control where it is
            return true;
        }
        return tryStartDocking(heli);
    }

    /** Starts docking if a ship with a free pad is near (server side). */
    public static boolean tryStartDocking(VehicleEntity heli) {
        if (heli.level().isClientSide()) return false;
        ZumwaltEntity ship = findDockableShip(heli);
        if (ship == null) return false;
        ship.entityData.set(DOCKING_UUID, heli.getStringUUID());
        return true;
    }

    /** Slides a docking helicopter over the pad at hover height, lowers it, then anchors it. */
    private void tickDocking() {
        releaseDockGravity();
        if (!isDocking()) {
            dockTicks = 0;
            dockVel = null;
            dockHold = 0;
            dockReportedLanded = false;
            dockPathPos = null;
            return;
        }
        VehicleEntity heli = findVehicle(this.entityData.get(DOCKING_UUID), true);
        if (heli == null || hasAttachedVehicle()) {
            this.entityData.set(DOCKING_UUID, "");
            dockTicks = 0;
            return;
        }
        dockTicks++;
        // no gravity while docking (synced to every client): between position updates a client
        // would otherwise let it fall, through the deck once its pilot has got out
        heli.setNoGravity(true);
        dockGravityHeli = heli;
        // A player-flown helicopter moves on its pilot's client, which flies the docking path
        // itself (dockStepClient); the server only waits for it to arrive, and gives up if it
        // never does. Only an unmanned helicopter is flown by the server.
        boolean piloted = heli.getFirstPassenger() instanceof Player;
        if (piloted != dockPiloted) {                       // pilot got in or out (the pilot's
            dockPiloted = piloted;                          // client reports the path's state,
            dockReportedLanded = false;                     // see acceptDockPosition)
        }
        if ((piloted && dockTicks > DOCK_CLIENT_TIMEOUT) || isUnderWay()) {   // gave up, or ship moving
            this.entityData.set(DOCKING_UUID, "");
            dockTicks = 0;
            return;
        }
        // an empty helicopter's own physics (it loses lift) moves it between our ticks: undo
        // that, so it follows exactly the path the clients fly it on
        if (!piloted && dockPathPos != null && dockPathPos.distanceToSqr(heli.position()) < 4) {
            heli.setPos(dockPathPos.x, dockPathPos.y, dockPathPos.z);
        }
        boolean arrived = piloted ? dockReportedLanded : dockStep(heli);
        if (!piloted) dockPathPos = heli.position();
        if (arrived) {                                      // landed: anchor first, with the
            Vec3 pad = padPosition();                       // rotors still turning, then spin
            heli.setPos(pad.x, pad.y, pad.z);               // them down (tickAttachedVehicle)
            heli.setDeltaMovement(Vec3.ZERO);
            setAttachedVehicle(heli);
            parkSettle = PARK_SETTLE_TICKS;
            this.entityData.set(DOCKING_UUID, "");
            dockTicks = 0;
        }
        if (!piloted) pushPose(heli);
    }

    /** Where the docking path left the helicopter last tick. */
    @Nullable
    private Vec3 dockPathPos;

    /** The helicopter this docking switched gravity off for (see releaseDockGravity). */
    @Nullable
    private VehicleEntity dockGravityHeli;

    /** Gives a helicopter its gravity back once it is no longer docking (unless now parked). */
    private void releaseDockGravity() {
        VehicleEntity heli = dockGravityHeli;
        if (heli == null) return;
        String id = heli.getStringUUID();
        if (id.equals(this.entityData.get(DOCKING_UUID))) return;
        if (!id.equals(this.entityData.get(ATTACHED_VEHICLE_UUID))) heli.setNoGravity(false);
        dockGravityHeli = null;
    }

    /** Server ticks a docking has run; past DOCK_CLIENT_TIMEOUT a piloted docking is cancelled. */
    private int dockTicks;
    private static final int DOCK_CLIENT_TIMEOUT = 400;
    private boolean dockPiloted;

    /**
     * The pilot's client (every client, for an empty helicopter): after the helicopter's own
     * physics each tick (ClientTickEvent), fly it along the docking path, so it moves smoothly
     * instead of being corrected by the server.
     */
    public void dockStepClient() {
        VehicleEntity heli = isDocking() && !hasAttachedVehicle() ? findVehicle(this.entityData.get(DOCKING_UUID), true) : null;
        // also an empty helicopter (its pilot got out): the client would otherwise run its own
        // physics on it and let it drop, so it follows the same path the server flies it on
        Entity rider = heli == null ? null : heli.getFirstPassenger();
        boolean local = rider instanceof Player p && p.isLocalPlayer();
        if (heli == null || (rider instanceof Player && !local)) {
            dockPrevPos = null;
            dockVel = null;
            return;
        }
        if (dockPrevPos != null && dockPrevPos.distanceToSqr(heli.xo, heli.yo, heli.zo) > 1.5 * 1.5) {
            dockPrevPos = null;                             // moved by the server: start again from there
            dockVel = null;
        }
        double px = dockPrevPos == null ? heli.xo : dockPrevPos.x;
        double py = dockPrevPos == null ? heli.yo : dockPrevPos.y;
        double pz = dockPrevPos == null ? heli.zo : dockPrevPos.z;
        if (dockPrevPos == null) {
            Vec3 own = new Vec3(heli.getX() - px, heli.getY() - py, heli.getZ() - pz);
            dockVel = own.lengthSqr() > DOCK_MAX_STEP * DOCK_MAX_STEP ? own.normalize().scale(DOCK_MAX_STEP) : own;
        }
        heli.setPos(px, py, pz);                            // undo this tick's own physics
        dockStep(heli);
        heli.xo = heli.xOld = px;                           // interpolate from where it was drawn
        heli.yo = heli.yOld = py;
        heli.zo = heli.zOld = pz;
        dockPrevPos = heli.position();
        // the vehicle's own position updates don't always reach the server while docking, so
        // the path is sent too: the server anchors on it and carries on from it if the pilot leaves
        if (local) com.warfarevehicles.network.ModNetwork.CHANNEL.sendToServer(
                new com.warfarevehicles.network.ModNetwork.DockPosition(this.getId(), heli.getX(), heli.getY(), heli.getZ(), dockHold));
    }

    /** Server: a docking helicopter's position from its pilot's client (see dockStepClient). */
    public void acceptDockPosition(Player sender, Vec3 pos, int hold) {
        if (!isDocking() || hasAttachedVehicle() || !Double.isFinite(pos.x) || !Double.isFinite(pos.y) || !Double.isFinite(pos.z)) return;
        VehicleEntity heli = findVehicle(this.entityData.get(DOCKING_UUID), true);
        if (heli == null || heli.getFirstPassenger() != sender) return;
        Vec3 pad = padPosition();
        // only along a docking path: near the pad, and a few ticks' travel from where it was
        if (pos.distanceToSqr(pad) > (DOCK_RANGE + 8) * (DOCK_RANGE + 8) || pos.distanceToSqr(heli.position()) > 64) return;
        // its speed and gear pause too, so if the pilot gets out the server carries on exactly
        // where the client was (the client flies an empty helicopter on the same path)
        Vec3 step = dockPathPos == null ? Vec3.ZERO : pos.subtract(dockPathPos);   // between reports
        dockVel = step.lengthSqr() > DOCK_MAX_STEP * DOCK_MAX_STEP ? step.normalize().scale(DOCK_MAX_STEP) : step;
        dockHold = Mth.clamp(hold, 0, DOCK_GEAR_TICKS);
        heli.setPos(pos.x, pos.y, pos.z);
        dockPathPos = pos;
        Vec3 off = pos.subtract(pad);
        dockReportedLanded = off.horizontalDistanceSqr() < 0.03 * 0.03 && Math.abs(off.y) < 0.03;
    }

    /** The pilot's client last reported the helicopter down on the pad (anchors it). */
    private boolean dockReportedLanded;

    @Nullable
    private Vec3 dockPrevPos;

    /** Velocity along the docking path last tick (eased from the helicopter's own motion). */
    @Nullable
    private Vec3 dockVel;
    private static final double DOCK_ACCEL_SIDE = 0.025;   // blocks / tick^2
    private static final double DOCK_ACCEL_UP = 0.02;
        /** No docking step moves the helicopter further than this in a tick. */
    private static final double DOCK_MAX_STEP = 0.5;

    /** Lowest height over the pad a helicopter lines up at (it climbs to this first). */
    private static final double DOCK_MIN_HOVER = 2.0;
    /** Lined up this close over the pad's centre: the gear comes out and it may descend. */
    public static final double DOCK_ALIGNED = 0.08;
    /** Ticks it holds over the pad, lined up, while the landing gear comes out. */
    private static final int DOCK_GEAR_TICKS = 15;
    private int dockHold;

    /**
     * One tick along the docking path, in three steps: (1) across to straight above the pad's
     * centre, holding its height (climbing to DOCK_MIN_HOVER first if lower), and turning to the ship's heading; (2) hovering there while the
     * landing gear comes out; (3) straight down until the gear touches the pad. Speeds change
     * gradually from the helicopter's own momentum, so nothing jerks. True once on the pad.
     */
    private boolean dockStep(VehicleEntity heli) {
        Vec3 pad = padPosition();
        Vec3 pos = heli.position();
        Vec3 v = dockVel != null ? dockVel : heli.getDeltaMovement();
        if (v.lengthSqr() > DOCK_MAX_STEP * DOCK_MAX_STEP) v = v.normalize().scale(DOCK_MAX_STEP);
        double dx = pad.x - pos.x, dz = pad.z - pos.z;
        double flat = Math.sqrt(dx * dx + dz * dz);
        boolean aligned = flat < DOCK_ALIGNED && v.x * v.x + v.z * v.z < 0.02 * 0.02;
        double nx, nz, vy;
        if (!aligned) {
            dockHold = 0;
            // across: speed that can still stop in time, capped, reached gradually
            double want = Math.min(DOCK_SLIDE, Math.sqrt(2 * DOCK_ACCEL_SIDE * flat) * 0.9);
            double wx = flat > 1e-4 ? dx / flat * want : 0, wz = flat > 1e-4 ? dz / flat * want : 0;
            double vx = v.x + Mth.clamp(wx - v.x, -DOCK_ACCEL_SIDE, DOCK_ACCEL_SIDE);
            double vz = v.z + Mth.clamp(wz - v.z, -DOCK_ACCEL_SIDE, DOCK_ACCEL_SIDE);
            // height: held (any climb or fall eased to a stop), at least DOCK_MIN_HOVER over the pad
            double coast = v.y * Math.abs(v.y) / (2 * DOCK_ACCEL_UP);
            double hold = Mth.clamp(pos.y + coast, pad.y + DOCK_MIN_HOVER, pad.y + DOCK_ALTITUDE);
            vy = easeTo(v.y, hold - pos.y);
            nx = pos.x + vx;
            nz = pos.z + vz;
        } else {
            nx = pad.x;                                     // lined up: locked over the centre
            nz = pad.z;
            if (dockHold < DOCK_GEAR_TICKS) {               // gear coming out: hover
                dockHold++;
                vy = easeTo(v.y, 0);
            } else {                                        // down onto the pad
                vy = easeTo(v.y, pad.y - pos.y);
            }
        }
        double ny = Math.max(pad.y, pos.y + vy);
        boolean landed = aligned && dockHold >= DOCK_GEAR_TICKS && ny - pad.y < 0.02;
        if (landed) {
            ny = pad.y;
            dockVel = null;
            dockHold = 0;
        } else {
            dockVel = new Vec3(nx - pos.x, ny - pos.y, nz - pos.z);
        }
        heli.setPos(nx, ny, nz);
        heli.setDeltaMovement(Vec3.ZERO);
        heli.setYRot(Mth.approachDegrees(heli.getYRot(), this.getYRot(), 3f));
        heli.setXRot(Mth.approach(heli.getXRot(), 0f, 2f));
        return landed;
    }

    /** Vertical speed easing toward covering ``dist`` and stopping there, from speed ``vy``. */
    private static double easeTo(double vy, double dist) {
        // (never slower than 0.01 b/t until there, so it settles in a moment instead of creeping)
        double want = Math.signum(dist) * Math.min(Math.abs(dist), Math.max(0.01,
                Math.min(DOCK_SINK, Math.sqrt(2 * DOCK_ACCEL_UP * Math.abs(dist)) * 0.8)));
        return vy + Mth.clamp(want - vy, -DOCK_ACCEL_UP, DOCK_ACCEL_UP);
    }

    // ── Helipad: deployment menu ────────────────────────────────────────────

    /** A helicopter crate in the ship's inventory: slot, the crate, the entity type it holds. */
    public record HeliCrate(int slot, ItemStack stack, String entityType) {
    }

    /** Helicopter crates in the ship's inventory (server side). */
    public List<HeliCrate> helicopterCrates() {
        List<HeliCrate> out = new ArrayList<>();
        for (int i = 0; i < this.getContainerSize(); i++) {
            ItemStack stack = this.getItem(i);
            if (!(stack.getItem() instanceof ContainerBlockItem)) continue;
            CompoundTag be = CrateSize.blockEntityData(stack);
            if (be == null) continue;
            String type = be.getString("EntityType");
            if (isHelicopterType(type)) out.add(new HeliCrate(i, stack.copy(), type));
        }
        return out;
    }

    private boolean isHelicopterType(String id) {
        return EntityType.byString(id).map(t -> isHelicopter(t.create(this.level()))).orElse(false);
    }

    /** Why deploying is blocked right now, or null when the pad is clear. */
    @Nullable
    public Component deployBlockedReason() {
        if (isDocking()) return Component.translatable("gui.warfare_vehicles.helipad.docking");
        if (hasAttachedVehicle()) return Component.translatable("gui.warfare_vehicles.helipad.occupied");
        return null;
    }

    /** Unpacks the helicopter crate in ``slot`` onto the pad and anchors it. */
    public void deployFromCrate(ServerPlayer player, int slot) {
        if (deployBlockedReason() != null || slot < 0 || slot >= this.getContainerSize()) return;
        ItemStack stack = this.getItem(slot);
        if (!(stack.getItem() instanceof ContainerBlockItem)) return;
        CompoundTag be = CrateSize.blockEntityData(stack);
        if (be == null || !isHelicopterType(be.getString("EntityType"))) return;
        EntityType<?> type = EntityType.byString(be.getString("EntityType")).orElse(null);
        if (type == null) return;
        Entity heli = null;
        if (be.contains("Entity")) heli = EntityType.loadEntityRecursive(be.getCompound("Entity").copy(), this.level(), e -> e);
        if (heli == null) heli = type.create(this.level());
        if (!(heli instanceof VehicleEntity vehicle)) return;
        Vec3 pad = padPosition();
        heli.moveTo(pad.x, pad.y, pad.z, this.getYRot(), 0f);
        // a crate that isn't used up (creative) holds the same helicopter again: it needs its own id
        if (player.serverLevel().getEntity(heli.getUUID()) != null) heli.setUUID(UUID.randomUUID());
        if (!this.level().addFreshEntity(heli)) return;
        if (!player.isCreative()) {
            ItemStack left = stack.copy();
            left.shrink(1);
            this.setItem(slot, left);
        }
        setAttachedVehicle(vehicle);
        chargeFromShip(vehicle, Integer.MAX_VALUE);          // spawned fuelled from the ship's own battery
        player.closeContainer();
    }

    private void openHelipadMenu(ServerPlayer sp) {
        final ZumwaltEntity self = this;
        final List<HeliCrate> crates = helicopterCrates();
        final Component blocked = deployBlockedReason();
        MenuProvider provider = new MenuProvider() {
            @Override
            public Component getDisplayName() {
                return Component.translatable("menu.warfare_vehicles.helipad");
            }

            @Override
            public AbstractContainerMenu createMenu(int windowId, Inventory inv, Player player) {
                return new ZumwaltHelipadMenu(windowId, self.getId(), crates, blocked);
            }
        };
        sp.openMenu(provider, (net.minecraft.network.RegistryFriendlyByteBuf buf) -> ZumwaltHelipadMenu.write(buf, self.getId(), crates, blocked));
    }

    private void tryAutoMountAttachedVehicle(ServerPlayer sp) {
        VehicleEntity heli = getAttachedVehicle();
        if (heli == null) {
            sp.sendSystemMessage(Component.translatable("gui.warfare_vehicles.helipad.empty"));
            return;
        }
        sp.stopRiding();
        if (!sp.startRiding(heli, true)) {
            sp.sendSystemMessage(Component.literal("Aircraft has no available seats."));
        }
    }

    // ── Seat transitions ────────────────────────────────────────────────────

    private void tickSeatTransitions() {
        Set<UUID> stillSeated = new HashSet<>();
        for (Entity r : this.getPassengers()) {
            stillSeated.add(r.getUUID());
            if (!(r instanceof ServerPlayer sp)) continue;
            int seatIdx = this.getSeatIndex(r);
            if (seatIdx < 0) continue;
            Integer prev = seatedAt.get(r.getUUID());
            if (prev == null || prev != seatIdx) {
                seatedAt.put(r.getUUID(), seatIdx);
                if (seatIdx == SEAT_SPAWNER) openHelipadMenu(sp);
                else if (seatIdx == SEAT_AUTOMOUNT) tryAutoMountAttachedVehicle(sp);
            }
        }
        seatedAt.keySet().retainAll(stillSeated);
    }

    // ── Missile defence ─────────────────────────────────────────────────────

    private void scanAndIntercept() {
        Level level = this.level();
        List<MissileProjectile> threats = level.getEntitiesOfClass(
                MissileProjectile.class, this.getBoundingBox().inflate(INTERCEPT_RANGE), this::isThreat);
        for (MissileProjectile threat : threats) {
            if (!canIntercept(threat)) continue;
            if (!launchEssm(threat)) break;
            interceptedMissiles.add(threat.getUUID());
        }
        if (level instanceof ServerLevel serverLevel) {
            interceptedMissiles.removeIf(uuid -> {
                var entity = serverLevel.getEntity(uuid);
                return entity == null || !entity.isAlive();
            });
        }
    }

    private boolean isThreat(MissileProjectile missile) {
        if (!missile.isAlive() || interceptedMissiles.contains(missile.getUUID())) return false;
        if (missile.isInWater()) return false;                   // no missile stops a torpedo
        Entity owner = missile.getOwner();
        if (owner == this || owner != null && owner.getVehicle() == this) return false;
        if (missile instanceof VlsMissileEntity && owner == null) return false;
        String target = missile.getTargetUUID();
        if (this.getStringUUID().equals(target)) return true;
        for (Entity p : this.getPassengers()) {
            if (p.getStringUUID().equals(target)) return true;
        }
        Vec3 vel = missile.getDeltaMovement();
        if (vel.lengthSqr() < 0.01) return false;
        // its course runs into the hull (anywhere along it, not just toward the middle)
        return !clearOfHull(missile.position(), vel.normalize(), HEADING_RANGE);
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
