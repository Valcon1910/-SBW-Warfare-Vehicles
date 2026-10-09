package com.warfarevehicles.entity;

import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.projectile.Rim162MissileEntity;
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
    @Override
    public ResourceLocation getVehicleItemIcon() {
        return new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    private static final Logger LOGGER = LoggerFactory.getLogger("ZumwaltPDS");

    /** Detection range for incoming missiles (blocks). */
    private static final double INTERCEPT_RANGE = 96.0;

    /** Flight-deck landing circle and deck height in the ship's local frame (blocks; origin on the
     *  waterline, +z forward). From tools/zumwalt/update_data.py. */
    public static final double HELIPAD_Z = -11.167;
    public static final double HELIPAD_Y = 1.617;
    public static final double DECK_Y = 1.617;

    /** How often to scan for threats (ticks). */
    private static final int SCAN_INTERVAL = 10;

    /** Probability (0–1) that an ESSM is fired at each detected threat. */
    private static final float INTERCEPT_CHANCE = 0.80f;

    /** Missile spread at VLS launch position (blocks). */
    private static final double VLS_SPREAD = 2.0;

    /**
     * Dot-product threshold for the velocity-heading fallback detector.
     * 0.5 = missile must be aimed within ~60° of the ship to count as a threat.
     */
    private static final double HEADING_THRESHOLD = 0.5;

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

    /** Seat index that opens the vehicle spawner menu when boarded. */
    public static final int SEAT_SPAWNER = 5;

    /** Seat index that auto-transfers its occupant into the attached heli. */
    public static final int SEAT_AUTOMOUNT = 6;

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
        if (this.level().isClientSide()) return;

        // Interception system temporarily disabled — re-enable by uncommenting below.
        // if (--scanTick <= 0) {
        //     scanTick = SCAN_INTERVAL;
        //     scanAndIntercept();
        // }

        tickAttachedVehicle();
        tickSeatTransitions();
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
        String myUuid = this.getUUID().toString();

        List<MissileProjectile> threats = level.getEntitiesOfClass(
                MissileProjectile.class,
                this.getBoundingBox().inflate(INTERCEPT_RANGE),
                missile -> isThreat(missile, myUuid)
        );

        LOGGER.debug("[ZumwaltPDS] scan @ {} — {} missiles in range, {} threats detected",
                this.blockPosition(), countNearbyMissiles(level), threats.size());

        for (MissileProjectile threat : threats) {
            interceptedMissiles.add(threat.getUUID());

            String targetUuid = threat.getEntityData().get(MissileProjectile.TARGET_UUID);
            Vec3 vel = threat.getDeltaMovement();
            LOGGER.info("[ZumwaltPDS] THREAT detected! missile={} TARGET_UUID='{}' myUUID='{}' vel={}",
                    threat.getId(), targetUuid, myUuid, vel);

            if (this.random.nextFloat() < INTERCEPT_CHANCE) {
                launchEssm(threat);
                LOGGER.info("[ZumwaltPDS] ESSM launched at missile {}", threat.getId());
            } else {
                LOGGER.info("[ZumwaltPDS] ESSM withheld (80% roll failed) for missile {}", threat.getId());
            }
        }

        // Purge stale entries
        if (level instanceof ServerLevel serverLevel) {
            interceptedMissiles.removeIf(uuid -> {
                var entity = serverLevel.getEntity(uuid);
                return entity == null || !entity.isAlive();
            });
        }
    }

    /**
     * A missile is a threat if it passes EITHER check:
     * <ol>
     *   <li><b>Primary</b>  – SW set TARGET_UUID to this ship's UUID (entity-guided mode).</li>
     *   <li><b>Fallback</b> – The missile is heading toward the ship (position-guided / any mode).
     *       SW sometimes stores a position target rather than an entity UUID.</li>
     * </ol>
     */
    private boolean isThreat(MissileProjectile missile, String myUuid) {
        if (!missile.isAlive()) return false;
        if (interceptedMissiles.contains(missile.getUUID())) return false;
        if (missile.getOwner() == this) return false; // never intercept our own ESSMs

        // Primary: entity-guided — TARGET_UUID matches our UUID
        String targetUuid = missile.getEntityData().get(MissileProjectile.TARGET_UUID);
        if (myUuid.equals(targetUuid)) return true;

        // Fallback: velocity is pointing toward us (position-guided missiles)
        Vec3 vel = missile.getDeltaMovement();
        if (vel.lengthSqr() < 0.01) return false; // stationary / just spawned
        Vec3 toShip = this.position().subtract(missile.position());
        double dot = vel.normalize().dot(toShip.normalize());
        return dot > HEADING_THRESHOLD;
    }

    private int countNearbyMissiles(Level level) {
        return level.getEntitiesOfClass(MissileProjectile.class,
                this.getBoundingBox().inflate(INTERCEPT_RANGE), e -> true).size();
    }

    // ── ESSM launch ─────────────────────────────────────────────────────────

    private void launchEssm(MissileProjectile target) {
        Rim162MissileEntity rim162 = new Rim162MissileEntity(ModEntities.RIM_162.get(), this.level());

        // Random VLS cell position on deck
        double spawnX = this.getX() + (this.random.nextDouble() - 0.5) * VLS_SPREAD;
        double spawnY = this.getY() + DECK_Y + 0.3;
        double spawnZ = this.getZ() + (this.random.nextDouble() - 0.5) * VLS_SPREAD;
        rim162.setPos(spawnX, spawnY, spawnZ);

        rim162.setOwner(this);
        rim162.setTargetUuid(target.getUUID().toString());

        rim162.setDamage(150f);
        rim162.setExplosionDamage(60f);
        rim162.setExplosionRadius(6f);

        // Initial launch: clear the superstructure, bias toward threat
        Vec3 toTarget = target.position().subtract(rim162.position()).normalize();
        double launchY = Math.max(0.7, toTarget.y + 0.4);
        rim162.shoot(toTarget.x * 0.4, launchY, toTarget.z * 0.4, 10.0f, 0.5f);

        this.level().addFreshEntity(rim162);
    }
}
