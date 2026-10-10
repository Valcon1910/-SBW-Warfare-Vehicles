package com.warfarevehicles.entity;

import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleVecUtils;
import com.atsuishio.superbwarfare.network.message.receive.VehicleShootClientMessage;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.atsuishio.superbwarfare.tools.MinecraftUtil;
import com.warfarevehicles.entity.projectile.Rim162MissileEntity;
import com.warfarevehicles.entity.projectile.VlsMissileEntity;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import org.joml.Vector4d;
import com.warfarevehicles.init.ModEntities;
import com.warfarevehicles.menu.ZumwaltHeliSpawnerMenu;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.network.NetworkHooks;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

public class ZumwaltEntity extends VehicleEntity {

    /** Badge drawn on this vehicle's container (crate) item. */
    /** Kill-feed icons (SBW draws the vehicle icon there for crew kills): missile or naval gun. */
    private static final ResourceLocation KILL_MISSILE = new ResourceLocation("warfare_vehicles", "textures/gui/kill/zumwalt_missile.png");
    private static final ResourceLocation KILL_GUN = new ResourceLocation("warfare_vehicles", "textures/gui/kill/zumwalt_gun.png");
    /** Last weapon this ship fired, as seen on this client (ZumwaltClientEvents). */
    private String lastFiredWeapon = "";

    public void setLastFiredWeapon(String weapon) {
        this.lastFiredWeapon = weapon == null ? "" : weapon;
    }

    @Override
    public ResourceLocation getVehicleIcon() {
        return lastFiredWeapon.equals(WEAPON_AGS) || lastFiredWeapon.startsWith("Mk46") ? KILL_GUN : KILL_MISSILE;
    }

    @Override
    public ResourceLocation getVehicleItemIcon() {
        return new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    private static final Logger LOGGER = LoggerFactory.getLogger("ZumwaltPDS");

    /** Detection range for incoming missiles (blocks). */
    private static final double INTERCEPT_RANGE = 160.0;

    /** Flight-deck landing circle and deck height in the ship's local frame (blocks; origin on the
     *  waterline, +z forward). From tools/zumwalt/update_data.py. */
    public static final double HELIPAD_Z = -44.667;
    public static final double HELIPAD_Y = 5.867;
    public static final double DECK_Y = 5.867;
    /** Flight deck extent in the local frame (blocks): hangar face to stern, half-width. */
    private static final double FLIGHT_DECK_FWD_Z = -31.667;
    private static final double FLIGHT_DECK_AFT_Z = -63.333;
    private static final double FLIGHT_DECK_HALF_W = 7.0;

    /** How often to scan for threats (ticks). */
    private static final int SCAN_INTERVAL = 5;

    /** Position-guided fallback: a missile this close, flying within ~25° of the ship, is a threat. */
    private static final double HEADING_RANGE = 64.0;
    private static final double HEADING_THRESHOLD = 0.9;

    /** Weapon keys in data/warfare_vehicles/sbw/vehicles/zumwalt.json. */
    public static final String WEAPON_ESSM = "Essm";
    public static final String WEAPON_SM6 = "Sm6";
    public static final String WEAPON_TOMAHAWK = "Tomahawk";
    public static final String WEAPON_CPS = "Cps";
    public static final String WEAPON_AGS = "Ags";
    /** Forward AGS mount: blocks ahead of the aft (SBW turret) mount along the hull; from
     *  tools/zumwalt/build_zumwalt.py (AGS_D - AGS2_D) / SCALE. */
    private static final double AGS2_FORWARD = (76.5 - 49.8) / 1.5;

    /** Ticks the hangar door stays open after the flight deck clears. */
    private static final int HANGAR_HOLD_TICKS = 100;
    /** Door travel time on the client (ticks). */
    private static final float HANGAR_DOOR_TICKS = 50f;
    private static final float STERN_DOOR_TICKS = 60f;

    /** UUIDs of missiles already responded to, preventing duplicate shots. */
    private final Set<UUID> interceptedMissiles = new HashSet<>();

    private int scanTick = 0;

    // ── Attached-vehicle tracking (helipad) ─────────────────────────────────

    /**
     * UUID (as string) of the vehicle currently parked on the ship. Empty string = none.
     * Synced so the client can react (e.g. HUD hints, spawner-seat UI enable/disable).
     */
    private static final EntityDataAccessor<String> ATTACHED_VEHICLE_UUID =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.STRING);

    /** Seat indices (data Seats order). */
    public static final int SEAT_DRIVER = 0;
    public static final int SEAT_MK46_LEFT = 2;
    public static final int SEAT_MK46_RIGHT = 3;
    /** Seat index that opens the vehicle spawner menu when boarded. */
    public static final int SEAT_SPAWNER = 4;

    /** Seat index that auto-transfers its occupant into the attached heli. */
    public static final int SEAT_AUTOMOUNT = 5;

    private static final EntityDataAccessor<Boolean> HANGAR_OPEN =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> STERN_OPEN =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.BOOLEAN);
    private int hangarHold;
    // client-side door travel, 0 = shut .. 1 = open
    private float hangarDoor, hangarDoorO, sternDoor, sternDoorO;

    /**
     * Per-player last-known seat index. Lets us fire the "boarded" event both when
     * a player first sits AND when they change seats (SW's {@code changeSeat}).
     * -1 is used as a sentinel for "not yet resolved" — we avoid storing it so that
     * a transient tick where {@code getSeatIndex} returns -1 doesn't poison the state.
     */
    private final Map<UUID, Integer> seatedAt = new HashMap<>();

    public ZumwaltEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public ZumwaltEntity(Level level, double x, double y, double z) {
        this(ModEntities.ZUMWALT.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(ATTACHED_VEHICLE_UUID, "");
        this.entityData.define(HANGAR_OPEN, false);
        this.entityData.define(STERN_OPEN, false);
    }

    // ── Attached-vehicle accessors ──────────────────────────────────────────

    /** True iff there is currently a live vehicle attached to (riding) this ship. */
    public boolean hasAttachedVehicle() {
        return getAttachedVehicle() != null;
    }

    /** Returns the attached vehicle entity, or null if none / gone. */
    @Nullable
    public VehicleEntity getAttachedVehicle() {
        String s = this.entityData.get(ATTACHED_VEHICLE_UUID);
        if (s == null || s.isEmpty()) return null;
        if (!(this.level() instanceof ServerLevel sl)) {
            // On client we can still search the loaded-entities list by UUID, but
            // every consumer of this method runs server-side, so just return null.
            return null;
        }
        try {
            Entity e = sl.getEntity(UUID.fromString(s));
            return (e instanceof VehicleEntity ve && e.isAlive()) ? ve : null;
        } catch (IllegalArgumentException ex) {
            return null;
        }
    }

    /**
     * Register a vehicle as parked on the helipad. The vehicle is kept glued to
     * the ship each tick via {@link #tickAttachedVehicle()} (position sync, not
     * Minecraft's rider system — riding conflicts with the ship's seat layout).
     */
    public void setAttachedVehicle(@Nullable VehicleEntity v) {
        this.entityData.set(ATTACHED_VEHICLE_UUID, v == null ? "" : v.getUUID().toString());
    }

    // ── Tick ────────────────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            hangarDoorO = hangarDoor;
            sternDoorO = sternDoor;
            hangarDoor = approach(hangarDoor, this.entityData.get(HANGAR_OPEN) ? 1f : 0f, 1f / HANGAR_DOOR_TICKS);
            sternDoor = approach(sternDoor, this.entityData.get(STERN_OPEN) ? 1f : 0f, 1f / STERN_DOOR_TICKS);
            return;
        }

        if (--scanTick <= 0) {
            scanTick = SCAN_INTERVAL;
            scanAndIntercept();
        }

        tickSecondGun();
        tickAttachedVehicle();
        tickHangarDoor();
        tickSeatTransitions();
    }

    private static float approach(float v, float target, float step) {
        return v < target ? Math.min(target, v + step) : Math.max(target, v - step);
    }

    // ── Doors ───────────────────────────────────────────────────────────────

    /** Hangar door travel for rendering, 0 = shut .. 1 = open. */
    public float getHangarDoor(float partialTicks) {
        return Mth.lerp(partialTicks, hangarDoorO, hangarDoor);
    }

    /** Stern door travel for rendering, 0 = shut .. 1 = lowered. */
    public float getSternDoor(float partialTicks) {
        return Mth.lerp(partialTicks, sternDoorO, sternDoor);
    }

    /** Driver's stern door key (ModKeys / ModNetwork). */
    public void toggleSternDoor() {
        this.entityData.set(STERN_OPEN, !this.entityData.get(STERN_OPEN));
    }

    /** The hangar opens while an aircraft is spawned or parked on the pad or sits on the flight
     *  deck, and shuts a few seconds after the deck is clear again. */
    private void tickHangarDoor() {
        if (this.tickCount % 10 == 0 && (hasAttachedVehicle() || aircraftOnFlightDeck())) {
            hangarHold = HANGAR_HOLD_TICKS;
        } else if (hangarHold > 0) {
            hangarHold--;
        }
        boolean open = hangarHold > 0;
        if (this.entityData.get(HANGAR_OPEN) != open) this.entityData.set(HANGAR_OPEN, open);
    }

    /** A landed or landing aircraft: a slow vehicle low over the flight deck. */
    private boolean aircraftOnFlightDeck() {
        double yaw = Math.toRadians(this.getYRot());
        double sin = Math.sin(yaw), cos = Math.cos(yaw);
        AABB around = this.getBoundingBox().inflate(70, 20, 70);
        for (VehicleEntity v : this.level().getEntitiesOfClass(VehicleEntity.class, around, e -> e != this)) {
            if (v.getVehicle() == this || v.getDeltaMovement().lengthSqr() > 0.09) continue;
            double dx = v.getX() - this.getX(), dz = v.getZ() - this.getZ();
            double localZ = -dx * sin + dz * cos;
            double localX = dx * cos + dz * sin;
            double up = v.getY() - (this.getY() + DECK_Y);
            if (localZ < FLIGHT_DECK_FWD_Z && localZ > FLIGHT_DECK_AFT_Z && Math.abs(localX) < FLIGHT_DECK_HALF_W
                    && up > -1 && up < 4) {
                return true;
            }
        }
        return false;
    }

    // ── Weapons ─────────────────────────────────────────────────────────────

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName, null)) return;
        super.vehicleShoot(living, weaponName, aimIfNone(living, weaponName, null, targetPos));
        fireSecondGun(living, weaponName, null, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName, uuid)) return;
        super.vehicleShoot(living, weaponName, uuid, aimIfNone(living, weaponName, uuid, targetPos));
        fireSecondGun(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = living == null ? null : this.getGunName(this.getSeatIndex(living));
        if (refuse(living, weaponName, uuid)) return;
        super.vehicleShoot(living, uuid, aimIfNone(living, weaponName, uuid, targetPos));
        fireSecondGun(living, weaponName, uuid, targetPos);
    }

    /** The forward AGS mount shares the aft mount's aim and fires with it: same shot, from its
     *  own muzzle (the aft muzzle moved forward along the hull by the mount spacing). */
    private void fireSecondGun(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid,
                               @Nullable Vec3 targetPos) {
        if (!WEAPON_AGS.equals(weaponName) || !(this.level() instanceof ServerLevel) || this.isWreck()) return;
        pendingGun2 = new PendingShot(living, uuid, targetPos);   // fired next tick, after SBW's shot
    }

    private record PendingShot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
    }

    @Nullable
    private PendingShot pendingGun2;

    private void tickSecondGun() {
        PendingShot shot = pendingGun2;
        pendingGun2 = null;
        if (shot == null || !(this.level() instanceof ServerLevel sl)) return;
        var t = this.getTransformFromString("Vehicle", 1f);
        Vector4d a = VehicleVecUtils.transformPosition(t, 0, 0, 0);
        Vector4d b = VehicleVecUtils.transformPosition(t, 0, 0, AGS2_FORWARD);
        Vec3 pos = this.getShootPos(WEAPON_AGS, 1f).add(b.x - a.x, b.y - a.y, b.z - a.z);
        Vec3 dir = this.getShootVec(WEAPON_AGS, 1f);
        this.modifyGunData(WEAPON_AGS, data -> {
            int ammo = data.ammo.get();                       // the twin shell doesn't cost a round
            data.shoot(new com.atsuishio.superbwarfare.data.gun.ShootParameters(
                    this.getAmmoSupplier(), shot.living(), sl, pos, dir, data, data.get(GunProp.SPREAD), true,
                    shot.uuid(), shot.targetPos()));
            data.ammo.set(ammo);
        });
    }

    /** The SM-6 is an air-defence round: it is only launched at a locked target in the air. */
    private boolean refuse(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid) {
        if (!WEAPON_SM6.equals(weaponName)) return false;
        Entity target = uuid == null ? null : EntityFindUtil.findEntity(this.level(), uuid.toString());
        if (target != null && !target.onGround()) return false;
        if (living instanceof Player p) {
            p.displayClientMessage(Component.translatable("tips.warfare_vehicles.sm6_air_lock"), true);
        }
        return true;
    }

    /** Vertically launched missiles fired without a lock fly to the point the shooter aimed at. */
    @Nullable
    private Vec3 aimIfNone(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid,
                           @Nullable Vec3 targetPos) {
        if (living == null || uuid != null || targetPos != null) return targetPos;
        if (!(WEAPON_ESSM.equals(weaponName) || WEAPON_TOMAHAWK.equals(weaponName) || WEAPON_CPS.equals(weaponName))) {
            return null;
        }
        Vec3 eye = living.getEyePosition();
        Vec3 end = eye.add(living.getViewVector(1f).scale(1024));
        HitResult hit = this.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, living));
        return hit.getType() == HitResult.Type.MISS ? end : hit.getLocation();
    }

    // ── Attached vehicle: release on takeoff ────────────────────────────────

    /**
     * If a vehicle is parked on the ship, watch its POWER value. As soon as the
     * pilot spins the engine up (POWER > 0), unstick it so it can fly away.
     * Otherwise, keep it glued to the helipad by snapping its position each tick.
     */
    private void tickAttachedVehicle() {
        String stored = this.entityData.get(ATTACHED_VEHICLE_UUID);
        if (stored == null || stored.isEmpty()) return;

        VehicleEntity attached = getAttachedVehicle();
        if (attached == null) {
            // Stale UUID — entity gone. Clear the flag.
            this.entityData.set(ATTACHED_VEHICLE_UUID, "");
            return;
        }

        float power = attached.getEntityData().get(VehicleEntity.POWER);
        if (power > 0f) {
            // Takeoff: release. Give a small upward impulse so the heli clears the deck.
            attached.setDeltaMovement(attached.getDeltaMovement().add(0, 0.15, 0));
            this.entityData.set(ATTACHED_VEHICLE_UUID, "");
            return;
        }

        // Still parked — pin it to the landing circle on the flight deck (local [0, HELIPAD_Y, HELIPAD_Z]).
        double yawRad = Math.toRadians(this.getYRot());
        double localZ = HELIPAD_Z;
        double worldX = this.getX() - localZ * Math.sin(yawRad);
        double worldZ = this.getZ() + localZ * Math.cos(yawRad);
        attached.setPos(worldX, this.getY() + HELIPAD_Y, worldZ);
        attached.setDeltaMovement(Vec3.ZERO);
        attached.setYRot(this.getYRot());
    }

    // ── Seat transitions ────────────────────────────────────────────────────

    /**
     * Detects when a passenger lands on a seat we care about. Fires on initial
     * board AND on seat changes (SW's {@code changeSeat}).
     *
     * <p>Correct seat lookup uses SW's {@code getSeatIndex(Entity)} — the ordering
     * of {@link #getPassengers()} is boarding order, not seat order.
     */
    private void tickSeatTransitions() {
        Set<UUID> stillSeated = new HashSet<>();
        for (Entity r : this.getPassengers()) {
            stillSeated.add(r.getUUID());
            if (!(r instanceof ServerPlayer sp)) continue;

            int seatIdx = this.getSeatIndex(r);
            if (seatIdx < 0) continue; // transient state — try again next tick

            Integer prev = seatedAt.get(r.getUUID());
            if (prev == null || prev != seatIdx) {
                seatedAt.put(r.getUUID(), seatIdx);
                LOGGER.info("[ZumwaltSeat] {} boarded seat {}", sp.getGameProfile().getName(), seatIdx);
                onPlayerBoardedSeat(sp, seatIdx);
            }
        }
        // Drop anyone who dismounted so a future re-board fires the event again.
        seatedAt.keySet().retainAll(stillSeated);
    }

    private void onPlayerBoardedSeat(ServerPlayer sp, int seatIndex) {
        if (seatIndex == SEAT_SPAWNER) {
            LOGGER.info("[ZumwaltSeat] opening heli spawner menu for {}", sp.getGameProfile().getName());
            openHeliSpawnerMenu(sp);
        } else if (seatIndex == SEAT_AUTOMOUNT) {
            tryAutoMountAttachedVehicle(sp);
        }
    }

    /**
     * Opens the aircraft-only vehicle assembling menu backed by this ship's inventory.
     * The extra-data buffer carries the ship entity ID so the client factory can
     * add the same hidden inventory slots the server adds (keeping slot counts in sync).
     */
    private void openHeliSpawnerMenu(ServerPlayer sp) {
        if (hasAttachedVehicle()) {
            LOGGER.info("[ZumwaltSeat] spawner menu skipped — helipad occupied");
            sp.sendSystemMessage(Component.literal(
                    "Helipad is occupied. Wait for the aircraft to take off."));
            return;
        }

        final ZumwaltEntity self = this;
        MenuProvider provider = new MenuProvider() {
            @Override
            public Component getDisplayName() {
                return Component.translatable("menu.warfare_vehicles.heli_spawner");
            }

            @Override
            public AbstractContainerMenu createMenu(int windowId, Inventory inv, Player player) {
                LOGGER.info("[ZumwaltSeat] server-side menu factory invoked for {}", player.getGameProfile().getName());
                return ZumwaltHeliSpawnerMenu.createServer(windowId, inv, self);
            }
        };

        LOGGER.info("[ZumwaltSeat] calling NetworkHooks.openScreen for {} (shipId={})",
                sp.getGameProfile().getName(), self.getId());
        NetworkHooks.openScreen(sp, provider, (FriendlyByteBuf buf) -> buf.writeInt(self.getId()));
    }

    /**
     * Teleports the player from the auto-mount seat into the lowest-index empty
     * seat of the currently-attached vehicle. SW's seat assignment picks the
     * first available slot automatically via startRiding, so we just delegate.
     */
    private void tryAutoMountAttachedVehicle(ServerPlayer sp) {
        VehicleEntity heli = getAttachedVehicle();
        if (heli == null) {
            sp.sendSystemMessage(Component.literal("No aircraft on the helipad."));
            return;
        }
        // Dismount from the ship first, then board the heli. `force=true` so SW's
        // rider checks don't reject us for already having a vehicle.
        sp.stopRiding();
        boolean ok = sp.startRiding(heli, true);
        if (!ok) {
            sp.sendSystemMessage(Component.literal("Aircraft has no available seats."));
        }
    }

    // ── Intercept logic ─────────────────────────────────────────────────────

    private void scanAndIntercept() {
        Level level = this.level();
        List<MissileProjectile> threats = level.getEntitiesOfClass(
                MissileProjectile.class, this.getBoundingBox().inflate(INTERCEPT_RANGE), this::isThreat);
        for (MissileProjectile threat : threats) {
            if (!launchEssm(threat)) break;               // out of ESSMs (or reloading)
            interceptedMissiles.add(threat.getUUID());
            LOGGER.info("[ZumwaltPDS] ESSM launched at missile {}", threat.getId());
        }
        if (level instanceof ServerLevel serverLevel) {
            interceptedMissiles.removeIf(uuid -> {
                var entity = serverLevel.getEntity(uuid);
                return entity == null || !entity.isAlive();
            });
        }
    }

    /**
     * A missile is a threat if it is guided at this ship or one of its crew, or (for missiles
     * flown at a position) it is close and heading straight at the ship. The ship's own missiles
     * and its crew's never count.
     */
    private boolean isThreat(MissileProjectile missile) {
        if (!missile.isAlive() || interceptedMissiles.contains(missile.getUUID())) return false;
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
        Vec3 toShip = this.position().subtract(missile.position());
        if (toShip.length() > HEADING_RANGE) return false;
        return vel.normalize().dot(toShip.normalize()) > HEADING_THRESHOLD;
    }

    // ── ESSM launch (automatic defence) ─────────────────────────────────────

    /**
     * Fires one ESSM at the threat the same way the driver would: from the next loaded ESSM cell
     * (launch position ammo - 1), using up a round and opening that cell's hatch on the clients.
     */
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
