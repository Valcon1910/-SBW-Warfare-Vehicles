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
import com.atsuishio.superbwarfare.tools.OBB;
import com.atsuishio.superbwarfare.init.ModSounds;
import com.atsuishio.superbwarfare.init.ModDamageTypes;
import net.minecraft.core.Direction;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.AABB;
import org.joml.Vector3d;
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
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;
import org.joml.Vector4d;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Zumwalt-class destroyer (DDG-1000, CPS refit). Model, seats and weapons come from
 * tools/zumwalt (build_zumwalt.py / update_data.py); this class adds what SBW doesn't do itself:
 * <ul>
 *   <li>four gun mounts (two 155 mm AGS, two Mk 46) that slew toward their gunner's aim at a
 *       limited rate, with shots leaving from the mount's own muzzle along its barrel;</li>
 *   <li>vertical-launch missile rules (SM-6 needs an air lock, unlocked missiles fly to the aim point);</li>
 *   <li>the automatic ESSM defence against missiles fired at the ship;</li>
 *   <li>the helipad: a crate menu that deploys helicopters onto the pad, anchoring, and docking
 *       of nearby helicopters (on their flare key);</li>
 *   <li>the stern door.</li>
 * </ul>
 */
public class ZumwaltEntity extends VehicleEntity {

    private static final Logger LOGGER = LoggerFactory.getLogger("ZumwaltPDS");

    // ── Layout (from tools/zumwalt/update_data.py; local frame in blocks, origin on the waterline,
    //    +z forward, +x port) ──────────────────────────────────────────────────────────────────
    public static final double HELIPAD_Z = -44.667;
    public static final double HELIPAD_Y = 5.867;
    public static final double DECK_Y = 5.867;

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

    // ── Gun mounts ──────────────────────────────────────────────────────────

    /**
     * A gun mount: yaw pivot and barrel trunnion in ship metres (station d aft of the stem, height
     * h above the waterline, half-breadth w, port +), barrel length, slew rates and limits.
     */
    // Ags2 traverses ±110°: further round, its barrel would swing into the deckhouse front.
    public record Mount(String weapon, int seat, double d, double h, double w, double trunD, double trunH,
                        double length, float yawSpeed, float pitchSpeed, float yawLimit,
                        float minElev, float maxElev, String yawBone, String pitchBone) {
    }

    public static final Mount[] MOUNTS = {
            new Mount("Ags1", SEAT_AGS1, 63.0, 8.5, 0.0, 61.6, 10.5, 9.6, 2.5f, 2f, 150f, -5f, 70f, "move_agsTurret1", "move_agsBarrel1"),
            new Mount("Ags2", SEAT_AGS2, 80.0, 8.5, 0.0, 78.6, 10.5, 9.6, 2.5f, 2f, 110f, -5f, 70f, "move_agsTurret2", "move_agsBarrel2"),
            new Mount("Mk46Left", SEAT_MK46_LEFT, 139.0, 19.9, 5.4, 138.1, 20.65, 3.4, 10f, 8f, 180f, -20f, 70f, "move_mk46L", "move_mk46BarrelL"),
            new Mount("Mk46Right", SEAT_MK46_RIGHT, 139.0, 19.9, -5.4, 138.1, 20.65, 3.4, 10f, 8f, 180f, -20f, 70f, "move_mk46R", "move_mk46BarrelR"),
    };

    /** Ship metres -> local blocks (same mapping as update_data.py). */
    private static Vec3 local(double d, double h, double w) {
        return new Vec3(w / 1.5, (h + 0.3) / 1.5, -(d - 95.0) / 1.5);
    }

    // Mount angles (yaw relative to the hull, elevation), and last tick's for render interpolation.
    // Both sides run the same slew from the gunner's rotation, which the client already knows,
    // so nothing has to be synced.
    private final float[] mountYaw = new float[MOUNTS.length], mountYawO = new float[MOUNTS.length];
    private final float[] mountElev = new float[MOUNTS.length], mountElevO = new float[MOUNTS.length];

    // ── Synced state ────────────────────────────────────────────────────────
    private static final EntityDataAccessor<String> ATTACHED_VEHICLE_UUID =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<String> DOCKING_UUID =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Boolean> STERN_OPEN =
            SynchedEntityData.defineId(ZumwaltEntity.class, EntityDataSerializers.BOOLEAN);

    private static final float STERN_DOOR_TICKS = 60f;
    private float sternDoor, sternDoorO;

    // ── Missile defence ─────────────────────────────────────────────────────
    private static final double INTERCEPT_RANGE = 160.0;
    private static final int SCAN_INTERVAL = 5;
    private static final double HEADING_RANGE = 64.0;
    private static final double HEADING_THRESHOLD = 0.9;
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
        for (int i = 0; i < MOUNTS.length; i++) {
            mountYaw[i] = mountYawO[i] = restYaw(MOUNTS[i]);
        }
    }

    /** Where a mount points with nobody on it: the Mk 46 mounts on the hangar roof face aft. */
    private static float restYaw(Mount m) {
        return m.weapon().startsWith("Mk46") ? 180f : 0f;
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

    // ── Tick ────────────────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();
        keepLevel();
        if (this.level().isClientSide()) {
            sternDoorO = sternDoor;
            sternDoor = approach(sternDoor, this.entityData.get(STERN_OPEN) ? 1f : 0f, 1f / STERN_DOOR_TICKS);
            tickMounts();
            ZumwaltCollision.track(this);
            // the local player (and what they drive, and empty vehicles) move on this client
            carryRiders();
            tickHullCollisions();
            radarSpin = approach(radarSpin, isRadarActive() ? RADAR_RPM_DEG_PER_TICK : 0f, 0.15f);
            radarAngleO = radarAngle;
            radarAngle += radarSpin;
            if (radarAngle > 360f) {
                radarAngle -= 360f;
                radarAngleO -= 360f;
            }
            return;
        }
        if (--scanTick <= 0) {
            scanTick = SCAN_INTERVAL;
            scanAndIntercept();
        }
        tickMounts();
        ZumwaltCollision.track(this);
        carryRiders();
        tickHullCollisions();
        tickImpacts();
        tickDocking();
        tickAttachedVehicle();
        tickSeatTransitions();
    }

    // ── Ship handling ───────────────────────────────────────────────────────

    /** Top speed ahead / astern, blocks per tick (0.8 = 58 km/h, about 31 kn). */
    private static final double MAX_AHEAD = 0.8, MAX_ASTERN = 0.25;
    /** Speed gained per tick at full throttle (0 -> top speed in ~25 s), and lost to drag. */
    private static final double ACCEL = 0.0016, COAST_DRAG = 0.0011, REVERSE_BRAKE = 0.0022;
    /** Throttle and rudder travel per tick (W/S, A/D held; both ease back when released). */
    private static final float THROTTLE_RATE = 0.012f, RUDDER_RATE = 0.015f;
    /** Turn rate at full rudder with steerage way (degrees per tick: 7 deg/s, ~115-block circle). */
    private static final float MAX_TURN = 0.35f;
    /** How fast the hull's turn rate follows the rudder (rotational inertia). */
    private static final float TURN_RESPONSE = 0.025f;
    /** Speed (fraction of top) below which the rudder loses authority. */
    private static final double STEERAGE = 0.35;
    private static final double BUOYANCY = 0.35;

    private float throttle;      // -1 astern .. 1 full ahead
    private float rudder;        // -1 port .. 1 starboard
    private double speed;        // signed speed along the heading, blocks / tick
    private float turnRate;      // degrees per tick

    /**
     * Replaces SBW's boat engine: the throttle and rudder move gradually while their keys are
     * held and ease back when released; speed follows the throttle slowly (momentum), the
     * ship only turns while it has way on, and the hull's turn rate builds and dies away.
     * Nothing stops suddenly except running into something solid.
     */
    @Override
    public void travel() {
        if (this.isWreck()) {
            sinkWreck();
            return;
        }
        boolean ahead = this.forwardInputDown(), astern = this.backInputDown();
        boolean port = this.leftInputDown(), starboard = this.rightInputDown();
        if (this.getFirstPassenger() == null || this.isWreck() || this.getEnergy() <= 0) {
            ahead = astern = port = starboard = false;
        }

        // throttle: W/S push it, released it settles back to stop
        if (ahead && !astern) throttle = Math.min(1f, throttle + THROTTLE_RATE);
        else if (astern && !ahead) throttle = Math.max(-1f, throttle - THROTTLE_RATE);
        else throttle = approach(throttle, 0f, THROTTLE_RATE * 0.5f);
        // rudder: A/D put it over, released it returns amidships
        if (starboard && !port) rudder = Math.min(1f, rudder + RUDDER_RATE);
        else if (port && !starboard) rudder = Math.max(-1f, rudder - RUDDER_RATE);
        else rudder = approach(rudder, 0f, RUDDER_RATE);

        boolean afloat = this.isInFluidType();
        double target = throttle >= 0 ? throttle * MAX_AHEAD : throttle * MAX_ASTERN;
        if (afloat) {
            // engines drive toward the throttle's speed; coming off it the ship only coasts down,
            // unless the engines are put astern against the way (still gradual)
            if (speed < target) speed = Math.min(target, speed + (speed < 0 && throttle > 0 ? REVERSE_BRAKE : ACCEL));
            else if (speed > target) speed = Math.max(target, speed - (speed > 0 && throttle < 0 ? REVERSE_BRAKE : COAST_DRAG));
        } else {
            speed *= 0.8;                                    // aground: no propulsion, hull drags
        }

        // turning: needs way on; the hull's turn rate lags the rudder
        double way = Math.min(1.0, Math.abs(speed) / (MAX_AHEAD * STEERAGE));
        float wantTurn = (float) (rudder * MAX_TURN * way * Math.signum(speed == 0 ? 1 : speed));
        turnRate += (wantTurn - turnRate) * TURN_RESPONSE;
        this.setYRot(this.getYRot() + turnRate);
        this.setBoundingBox(makeBoundingBox());

        // velocity: along the heading, with buoyancy holding the waterline
        double yaw = Math.toRadians(this.getYRot());
        Vec3 heading = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        Vec3 v = this.getDeltaMovement();
        double vy = v.y;
        if (afloat) {
            // capped and well damped, so the ship settles on its waterline instead of bobbing
            double lift = Math.min(0.12, BUOYANCY * submergedDepth());
            vy = (vy + lift) * 0.7;
        }
        this.setDeltaMovement(heading.x * speed, vy, heading.z * speed);

        // for SBW's HUD, sound, wake and our propeller / rudder animation
        this.setPower((float) (speed / MAX_AHEAD));
        this.setPropellerRot(this.getPropellerRot() + 2f * (float) (speed / MAX_AHEAD));
        this.setDeltaRot(-rudder * 0.35f);
        if (this.level() instanceof ServerLevel && throttle != 0f) {
            this.consumeEnergy((int) (80 * Math.abs(throttle)));
        }
    }

    /** Sinking speed of a wreck (blocks / tick) and the bow-down trim and list it settles into. */
    private static final double SINK_SPEED = 0.035;
    private static final float WRECK_TRIM = 7f, WRECK_LIST = 5f;

    /**
     * A destroyed ship loses buoyancy: the engines stop, the way comes off slowly, and it goes
     * down by the bow with a list until it rests on the bottom.
     */
    private void sinkWreck() {
        throttle = 0;
        rudder = 0;
        speed *= 0.985;
        turnRate *= 0.95;
        this.setYRot(this.getYRot() + turnRate);
        double yaw = Math.toRadians(this.getYRot());
        double vy = this.getDeltaMovement().y;
        vy = this.isInFluidType() ? Math.max(-SINK_SPEED, vy * 0.9 - 0.004) : vy - 0.04;
        this.setDeltaMovement(-Math.sin(yaw) * speed, vy, Math.cos(yaw) * speed);
        this.setPower(0f);
        this.setDeltaRot(0f);
    }

    /** How far the water surface is above the entity origin (0 when it isn't in water). */
    private double submergedDepth() {
        BlockPos base = this.blockPosition();
        for (int dy = 4; dy >= -2; dy--) {
            BlockPos p = base.above(dy);
            FluidState fluid = this.level().getFluidState(p);
            if (!fluid.isEmpty()) {
                return Math.max(0, p.getY() + fluid.getHeight(this.level(), p) - this.getY());
            }
        }
        return 0;
    }

    // ── Bounding box ────────────────────────────────────────────────────────
    // SBW finds vehicles for look-at info, lock-on and projectile hits by their bounding box and
    // then tests their hull boxes, so the box must cover the whole ship. Collision with blocks
    // keeps using the small entity box (vCollide below), as before.

    /** Hull half-length / half-beam and height range around the origin, in blocks. */
    private static final double BOX_HALF_LENGTH = 64.0, BOX_HALF_BEAM = 8.5, BOX_DOWN = 4.5, BOX_UP = 23.0;

    @Override
    protected AABB makeBoundingBox() {
        double yaw = Math.toRadians(this.getYRot());
        double s = Math.abs(Math.sin(yaw)), c = Math.abs(Math.cos(yaw));
        double hx = s * BOX_HALF_LENGTH + c * BOX_HALF_BEAM;
        double hz = c * BOX_HALF_LENGTH + s * BOX_HALF_BEAM;
        return new AABB(this.getX() - hx, this.getY() - BOX_DOWN, this.getZ() - hz,
                this.getX() + hx, this.getY() + BOX_UP, this.getZ() + hz);
    }

    @Override
    public void refreshBoundingBoxFromOBBs() {
        this.setBoundingBox(makeBoundingBox());
    }

    /** Block collision with the small box around the origin, not the hull-sized bounding box. */
    @Override
    public Vec3 vCollide(Vec3 movement) {
        AABB small = this.getType().getDimensions().makeBoundingBox(this.position());
        return Entity.collideBoundingBox(this, movement, small, this.level(), List.of());
    }

    /**
     * Vanilla's per-tick world checks (water state and fluid pushing, fire/lava, blocks the entity
     * stands in) scan every block inside the bounding box. With the hull-sized box that is ~60 000
     * blocks every tick, most of them ocean water whose flow is computed, which drags a real ocean
     * world down to single-digit TPS. Run those checks against the small origin box instead.
     */
    @Override
    public void baseTick() {
        AABB hull = this.getBoundingBox();
        this.setBoundingBox(this.getType().getDimensions().makeBoundingBox(this.position()));
        try {
            super.baseTick();
        } finally {
            this.setBoundingBox(hull);
        }
    }

    @Override
    protected void checkInsideBlocks() {
        AABB hull = this.getBoundingBox();
        this.setBoundingBox(this.getType().getDimensions().makeBoundingBox(this.position()));
        try {
            super.checkInsideBlocks();
        } finally {
            this.setBoundingBox(hull);
        }
    }

    /** The ship never pitches or rolls, whatever SBW's engine or terrain checks do (until it is a wreck). */
    private void keepLevel() {
        if (this.isWreck()) {                            // a sinking wreck settles bow-down, listing
            float pitch = approach(this.getXRot(), WRECK_TRIM, 0.05f);
            this.xRotO = this.getXRot();
            this.setXRot(pitch);
            this.setPrevRoll(this.getRoll());
            this.setZRot(approach(this.getRoll(), WRECK_LIST, 0.04f));
            return;
        }
        this.setXRot(0f);
        this.xRotO = 0f;
        this.setZRot(0f);
        this.setPrevRoll(0f);
    }

    /** Hitting a block stops the ship on that axis instead of bouncing it back. */
    @Override
    public void bounceHorizontal(Direction direction) {
        speed = 0;                                       // ran into something solid
        Vec3 v = this.getDeltaMovement();
        this.setDeltaMovement(direction.getAxis() == Direction.Axis.X ? 0 : v.x, v.y,
                direction.getAxis() == Direction.Axis.Z ? 0 : v.z);
    }

    @Override
    public void bounceVertical(Direction direction) {
        Vec3 v = this.getDeltaMovement();
        this.setDeltaMovement(v.x, 0, v.z);
    }

    private static float approach(float v, float target, float step) {
        return v < target ? Math.min(target, v + step) : Math.max(target, v - step);
    }

    // ── Gun mounts ──────────────────────────────────────────────────────────

    /** Each mount turns toward its gunner's aim (yaw relative to the hull, elevation) at its slew rate. */
    private void tickMounts() {
        for (int i = 0; i < MOUNTS.length; i++) {
            Mount m = MOUNTS[i];
            mountYawO[i] = mountYaw[i];
            mountElevO[i] = mountElev[i];
            Entity gunner = this.getNthEntity(m.seat());
            if (gunner == null) {                          // unmanned: back to the rest position
                mountYaw[i] = Mth.wrapDegrees(mountYaw[i] + Mth.clamp(Mth.wrapDegrees(restYaw(m) - mountYaw[i]), -m.yawSpeed(), m.yawSpeed()));
                mountElev[i] += Mth.clamp(-mountElev[i], -m.pitchSpeed(), m.pitchSpeed());
                continue;
            }
            float wantYaw = Mth.clamp(Mth.wrapDegrees(gunner.getYHeadRot() - this.getYRot()), -m.yawLimit(), m.yawLimit());
            float wantElev = Mth.clamp(-gunner.getXRot(), m.minElev(), m.maxElev());
            float yaw = mountYaw[i];
            float elev = mountElev[i];
            float dy = Mth.clamp(Mth.wrapDegrees(wantYaw - yaw), -m.yawSpeed(), m.yawSpeed());
            if (m.yawLimit() < 180f) dy = Mth.clamp(wantYaw - yaw, -m.yawSpeed(), m.yawSpeed());   // no wrap past the stops
            mountYaw[i] = Mth.wrapDegrees(yaw + dy);
            mountElev[i] = elev + Mth.clamp(wantElev - elev, -m.pitchSpeed(), m.pitchSpeed());
        }
    }

    /** Mount yaw relative to the hull (degrees, + = toward starboard) for rendering. */
    public float getMountYaw(int i, float pt) {
        return mountYawO[i] + Mth.wrapDegrees(mountYaw[i] - mountYawO[i]) * pt;
    }

    /** Mount elevation (degrees, + = up) for rendering. */
    public float getMountElev(int i, float pt) {
        return Mth.lerp(pt, mountElevO[i], mountElev[i]);
    }

    @Nullable
    private static Mount mountFor(@Nullable String weapon) {
        if (weapon == null) return null;
        for (Mount m : MOUNTS) if (m.weapon().equals(weapon)) return m;
        return null;
    }

    private int mountIndex(Mount m) {
        for (int i = 0; i < MOUNTS.length; i++) if (MOUNTS[i] == m) return i;
        return 0;
    }

    /** Barrel direction in the local frame from yaw (+ starboard) and elevation. */
    private static Vec3 localDir(float yaw, float elev) {
        double y = Math.toRadians(yaw), e = Math.toRadians(elev);
        return new Vec3(-Math.sin(y) * Math.cos(e), Math.sin(e), Math.cos(y) * Math.cos(e));
    }

    /** Muzzle in the local frame: the trunnion swung round the yaw pivot, plus the barrel. */
    private Vec3 localMuzzle(Mount m, float yaw, float elev) {
        Vec3 pivot = local(m.d(), m.h(), m.w());
        Vec3 trun = local(m.trunD(), m.trunH(), m.w()).subtract(pivot);
        double r = Math.toRadians(yaw), c = Math.cos(r), s = Math.sin(r);
        Vec3 swung = new Vec3(trun.x * c - trun.z * s, trun.y, trun.x * s + trun.z * c);
        return pivot.add(swung).add(localDir(yaw, elev).scale(m.length() / 1.5));
    }

    private Vec3 toWorld(Matrix4d t, Vec3 p) {
        Vector4d w = VehicleVecUtils.transformPosition(t, p.x, p.y, p.z);
        return new Vec3(w.x, w.y, w.z);
    }

    @Override
    public Vec3 getShootPos(String weaponName, float pt) {
        Mount m = mountFor(weaponName);
        if (m == null) return super.getShootPos(weaponName, pt);
        int i = mountIndex(m);
        return toWorld(this.getTransformFromString("Vehicle", pt),
                localMuzzle(m, mountYaw[i], mountElev[i]));
    }

    @Override
    public Vec3 getShootVec(String weaponName, float pt) {
        Mount m = mountFor(weaponName);
        if (m == null) return super.getShootVec(weaponName, pt);
        int i = mountIndex(m);
        Matrix4d t = this.getTransformFromString("Vehicle", pt);
        Vec3 a = toWorld(t, Vec3.ZERO);
        Vec3 b = toWorld(t, localDir(mountYaw[i], mountElev[i]));
        return b.subtract(a).normalize();
    }

    @Override
    public Vec3 getShootPos(Entity entity, float pt) {
        String w = this.getGunName(this.getSeatIndex(entity));
        return mountFor(w) != null ? getShootPos(w, pt) : super.getShootPos(entity, pt);
    }

    @Override
    public Vec3 getShootVec(Entity entity, float pt) {
        String w = this.getGunName(this.getSeatIndex(entity));
        if (mountFor(w) != null) return getShootVec(w, pt);
        // the PVLS cells point straight up, so SBW's seeker (which looks along the shoot vector)
        // would only lock overhead targets: the missiles seek along the driver's crosshair
        if (driverAim != null && this.getSeatIndex(entity) == SEAT_DRIVER && isPvlsMissile(w)) {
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
        return WEAPON_ESSM.equals(w) || WEAPON_SM6.equals(w) || WEAPON_TOMAHAWK.equals(w) || WEAPON_CPS.equals(w);
    }

    /** The driver's crosshair point: sent by their client every tick, and kept on that client too. */
    public void setDriverAim(Vec3 aim) {
        this.driverAim = aim;
    }

    /** Vertically launched missiles fired without a lock fly to the point the shooter aimed at. */
    @Nullable
    private Vec3 aimIfNone(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid,
                           @Nullable Vec3 targetPos) {
        if (living == null || uuid != null) return targetPos;
        if (!(WEAPON_ESSM.equals(weaponName) || WEAPON_TOMAHAWK.equals(weaponName) || WEAPON_CPS.equals(weaponName))) {
            return targetPos;
        }
        if (driverAim != null && this.getSeatIndex(living) == SEAT_DRIVER) return driverAim;
        if (targetPos != null) return targetPos;
        Vec3 eye = living.getEyePosition();
        Vec3 end = eye.add(living.getViewVector(1f).scale(1024));
        HitResult hit = this.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, living));
        return hit.getType() == HitResult.Type.MISS ? end : hit.getLocation();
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
        return findVehicle(this.entityData.get(ATTACHED_VEHICLE_UUID));
    }

    @Nullable
    private VehicleEntity findVehicle(String uuid) {
        if (uuid == null || uuid.isEmpty()) return null;
        UUID id;
        try {
            id = UUID.fromString(uuid);
        } catch (IllegalArgumentException ex) {
            return null;
        }
        if (this.level() instanceof ServerLevel sl) {
            return sl.getEntity(id) instanceof VehicleEntity ve && ve.isAlive() ? ve : null;
        }
        // client: no UUID index, but the aircraft is always close to the ship
        for (VehicleEntity ve : this.level().getEntitiesOfClass(VehicleEntity.class,
                this.getBoundingBox().inflate(DOCK_RANGE + 16), e -> e.getUUID().equals(id))) {
            return ve.isAlive() ? ve : null;
        }
        return null;
    }

    public void setAttachedVehicle(@Nullable VehicleEntity v) {
        if (v == null && !this.level().isClientSide()) {    // letting go: it falls and flies normally again
            VehicleEntity old = getAttachedVehicle();
            if (old != null) old.setNoGravity(false);
        }
        this.entityData.set(ATTACHED_VEHICLE_UUID, v == null ? "" : v.getUUID().toString());
    }

    /** World position of the landing circle. */
    public Vec3 padPosition() {
        double yawRad = Math.toRadians(this.getYRot());
        return new Vec3(this.getX() - HELIPAD_Z * Math.sin(yawRad), this.getY() + HELIPAD_Y,
                this.getZ() + HELIPAD_Z * Math.cos(yawRad));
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
        double yawRad = Math.toRadians(this.yRotO);
        return new Vec3(this.xo - HELIPAD_Z * Math.sin(yawRad), this.yo + HELIPAD_Y,
                this.zo + HELIPAD_Z * Math.cos(yawRad));
    }

    /** A parked aircraft stays pinned to the pad until its pilot spins the engine up. */
    /** Ticks after anchoring a docked helicopter while its rotors spin down (it stays glued). */
    private static final int PARK_SETTLE_TICKS = 20;
    private int parkSettle;

    /** Parked on a Zumwalt's pad, or docking and already lined up over it (both sides): gear down. */
    public static boolean isOnShip(Entity heli) {
        String id = heli.getStringUUID();
        for (ZumwaltEntity ship : heli.level().getEntitiesOfClass(ZumwaltEntity.class,
                heli.getBoundingBox().inflate(DOCK_RANGE + 70, 60, DOCK_RANGE + 70))) {
            if (id.equals(ship.entityData.get(ATTACHED_VEHICLE_UUID))) return true;
            if (id.equals(ship.entityData.get(DOCKING_UUID))) {         // lined up over the pad
                Vec3 pad = ship.padPosition();
                double dx = heli.getX() - pad.x, dz = heli.getZ() - pad.z;
                if (dx * dx + dz * dz < 0.12 * 0.12) return true;
            }
        }
        return false;
    }

    private void tickAttachedVehicle() {
        if (!hasAttachedVehicle()) return;
        VehicleEntity attached = getAttachedVehicle();
        if (attached == null || attached.isWreck() || this.isWreck()) {   // gone, grabbed or destroyed
            setAttachedVehicle(null);
            return;
        }
        float power = attached.getEntityData().get(VehicleEntity.POWER);
        if (parkSettle > 0) {                              // just anchored: rotors spin down
            parkSettle--;
            attached.getEntityData().set(VehicleEntity.POWER, parkSettle == 0 ? 0f : power * 0.8f);
        } else if (power > 0f) {                           // take-off: unanchor
            attached.setDeltaMovement(attached.getDeltaMovement().add(0, 0.15, 0));
            setAttachedVehicle(null);
            return;
        }
        chargeFromShip(attached, Math.max(1, attached.getMaxEnergy() / 200));   // tops up in ~10 s
        // glued: no gravity or drift of its own while parked, so its own tick can't pull it off
        // the pad between the ship's ticks
        attached.setNoGravity(true);
        if (!(attached.getFirstPassenger() instanceof Player)) {   // a pilot's client pins it itself
            Vec3 pad = padPosition();
            attached.setPos(pad.x, pad.y, pad.z);
            attached.setDeltaMovement(Vec3.ZERO);
            attached.setYRot(this.getYRot());
        }
        // (clients pin it to their own copy of the pad: see pinToPad)
    }

    // ── A solid hull ────────────────────────────────────────────────────────
    // The hull is solid like blocks for every entity (ZumwaltCollision): players walk on the decks,
    // and vehicles land on, rest on and crash into it. Anything resting on a deck is carried along
    // as the ship sails and turns. A vehicle that hits it hard is damaged, and the ship takes the
    // same damage. If the ship itself moves into something, that is pushed back out.

    /** Impact speed into the hull (blocks/tick) below which nothing is damaged (~22 km/h). */
    private static final double IMPACT_SAFE_SPEED = 0.3;
    /** Damage per (block/tick)^2 above the safe speed: an RAH-66 (250 hp) dies at ~1.6 b/t. */
    private static final float IMPACT_DAMAGE = 600f;
    private final Map<UUID, Integer> impactCooldown = new HashMap<>();
    /** Nearby vehicles' positions and velocities (relative to the ship) last tick: impacts. */
    private final Map<UUID, Vec3[]> impactTrack = new HashMap<>();
    /** Set while the ship takes ram damage itself (SBW's own vehicle strikes are ignored). */
    private boolean takingRamDamage;

    /**
     * SBW's own vehicle-strike damage (a vehicle bumping into the ship's boxes) is ignored: a ram
     * is judged once, in tickImpacts, and hurts both sides the same.
     */
    @Override
    public boolean hurt(net.minecraft.world.damagesource.DamageSource source, float amount) {
        if (source.is(ModDamageTypes.VEHICLE_STRIKE) && !takingRamDamage) return false;
        return super.hurt(source, amount);
    }

    /** The hull is solid for ``entity`` (not for the ship's riders, projectiles, or a helicopter docking). */
    public boolean hullBlocks(@Nullable Entity entity) {
        if (entity == null) return true;
        if (entity == this || entity.getRootVehicle() == this) return false;
        // projectiles (the ship's own missiles start inside the hull) hit it their own way
        if (entity instanceof net.minecraft.world.entity.projectile.Projectile) return false;
        return !entity.getStringUUID().equals(this.entityData.get(DOCKING_UUID));
    }

    /** This side moves ``e`` (a player's client its player and what they drive; else the server). */
    private static boolean movedHere(Entity e, boolean client) {
        Entity driver = e.getControllingPassenger();
        if (e instanceof Player p) return client && p.isLocalPlayer();
        if (driver instanceof Player p) return client && p.isLocalPlayer();
        // empty vehicles also run their own physics on clients (SBW)
        return !client || e instanceof VehicleEntity;
    }

    /** Things the ship takes along or pushes out: loose, free-moving entities near the hull. */
    private List<Entity> looseEntitiesAround(double inflate, boolean client) {
        String attached = this.entityData.get(ATTACHED_VEHICLE_UUID);
        return this.level().getEntities(this, this.getBoundingBox().inflate(inflate), e -> e.isAlive()
                && !e.isPassenger() && !e.noPhysics && hullBlocks(e) && !e.getStringUUID().equals(attached)
                && movedHere(e, client));
    }

    /** The ship's pose when riders were last carried, and how far it moved since (see carryRiders). */
    @Nullable
    private Vec3 carryFrom;
    private float carryFromYaw;
    private Vec3 shipStep = Vec3.ZERO;

    /** Moves and turns everything resting on the decks along with the ship this tick. */
    private void carryRiders() {
        // from the pose it had at this point last tick: a driven ship is moved by its driver's
        // client between server ticks, which xo (set at the start of the tick) doesn't see
        Vec3 from = carryFrom;
        float fromYaw = carryFromYaw;
        carryFrom = this.position();
        carryFromYaw = this.getYRot();
        shipStep = from == null ? Vec3.ZERO : this.position().subtract(from);
        if (from == null) return;
        double dx = shipStep.x, dy = shipStep.y, dz = shipStep.z;
        float dyaw = Mth.wrapDegrees(this.getYRot() - fromYaw);
        if (dx * dx + dy * dy + dz * dz < 1e-10 && Math.abs(dyaw) < 1e-4f) return;
        if (dx * dx + dz * dz > 16) return;                         // teleported: nothing to carry
        double r = Math.toRadians(dyaw), cos = Math.cos(r), sin = Math.sin(r);
        List<OBB> hull = this.getOBBs();
        for (Entity e : looseEntitiesAround(2.0, this.level().isClientSide())) {
            // resting on a deck where the ship was: its feet at a top face, over that box
            AABB b = e.getBoundingBox();
            AABB feet = new AABB(b.minX, b.minY - 0.2, b.minZ, b.maxX, b.minY + 0.05, b.maxZ).move(dx, dy, dz);
            boolean resting = false;
            for (OBB obb : hull) {
                if (Math.abs(b.minY + dy - ZumwaltCollision.top(obb)) < 0.2 && OBB.Companion.isColliding(obb, feet)) {
                    resting = true;
                    break;
                }
            }
            if (!resting) continue;
            double rx = e.getX() - from.x, rz = e.getZ() - from.z;                // about the ship's
            e.setPos(this.getX() + rx * cos - rz * sin, e.getY() + dy,            // centre, like its
                    this.getZ() + rz * cos + rx * sin);                            // own turn
            e.setYRot(e.getYRot() + dyaw);
            if (e instanceof LivingEntity living) {
                living.setYHeadRot(living.getYHeadRot() + dyaw);
                living.yBodyRot += dyaw;
            }
        }
    }

    /**
     * Vehicles hitting the hull. The hull stops them like a wall, so a ram shows as a vehicle that
     * was moving into the hull last tick and touches it now, having lost that speed. The damage
     * grows with the square of the impact speed, and the ship takes the same.
     */
    private void tickImpacts() {
        impactCooldown.replaceAll((k, v) -> v - 1);
        impactCooldown.values().removeIf(v -> v <= 0);
        Vec3 shipVel = shipStep;
        Map<UUID, Vec3[]> seen = new HashMap<>();
        String attached = this.entityData.get(ATTACHED_VEHICLE_UUID);
        for (VehicleEntity v : this.level().getEntitiesOfClass(VehicleEntity.class, this.getBoundingBox().inflate(6.0),
                v -> v != this && v.isAlive() && hullBlocks(v) && !v.getStringUUID().equals(attached))) {
            Vec3[] last = impactTrack.get(v.getUUID());
            Vec3 vel = last == null ? Vec3.ZERO : v.position().subtract(last[0]).subtract(shipVel);
            seen.put(v.getUUID(), new Vec3[]{v.position(), vel});
            if (last == null || impactCooldown.containsKey(v.getUUID())) continue;
            // (SBW's own collision can stop a vehicle a little short of a surface)
            AABB box = v.getBoundingBox().inflate(0.6);
            for (OBB obb : this.getOBBs()) {
                // out of the hull through the face it came in by
                Vector3d out = pushOut(obb, box, last[1]);
                if (out == null || out.lengthSquared() < 1e-12) continue;
                out.normalize();
                Vec3 n = new Vec3(out.x, out.y, out.z);
                double into = -last[1].dot(n), intoNow = -vel.dot(n);
                if (into > IMPACT_SAFE_SPEED && intoNow < into * 0.5) {
                    impactCooldown.put(v.getUUID(), 10);
                    float damage = (float) (IMPACT_DAMAGE * (into - IMPACT_SAFE_SPEED) * (into - IMPACT_SAFE_SPEED));
                    Entity driver = v.getFirstPassenger();
                    v.hurt(ModDamageTypes.causeVehicleStrikeDamage(this.level().registryAccess(), this,
                            this.getFirstPassenger() != null ? this.getFirstPassenger() : this), damage);
                    takingRamDamage = true;
                    try {
                        this.hurt(ModDamageTypes.causeVehicleStrikeDamage(this.level().registryAccess(), v,
                                driver != null ? driver : v), damage);
                    } finally {
                        takingRamDamage = false;
                    }
                    this.level().playSound(null, v, ModSounds.VEHICLE_STRIKE.get(), v.getSoundSource(), 2f, 0.8f);
                }
                break;
            }
        }
        impactTrack.clear();
        impactTrack.putAll(seen);
    }

    /**
     * The ship moving or turning into something (the hull only stops things moving into it): push
     * it back out. Each side handles what it moves (see movedHere).
     */
    private void tickHullCollisions() {
        boolean client = this.level().isClientSide();
        Vec3 shipVel = shipStep;
        for (Entity other : looseEntitiesAround(2.0, client)) {
            AABB box = other.getBoundingBox();
            Vec3 moved = new Vec3(other.getX() - other.xo, other.getY() - other.yo, other.getZ() - other.zo);
            Vec3 rel = moved.subtract(shipVel);
            Vector3d push = null;
            for (OBB obb : this.getOBBs()) {
                Vector3d p = pushOut(obb, box, rel);
                if (p != null && (push == null || p.lengthSquared() > push.lengthSquared())) push = p;
            }
            if (push == null || push.lengthSquared() < 1e-6) continue;
            double depth = push.length();
            Vec3 n = new Vec3(push.x / depth, push.y / depth, push.z / depth);       // out of the hull
            other.setPos(other.getX() + push.x, other.getY() + push.y, other.getZ() + push.z);
            Vec3 v = other.getDeltaMovement();
            double vn = v.dot(n);
            if (vn < 0) other.setDeltaMovement(v.subtract(n.scale(vn)));
            if (n.y > 0.9) other.setOnGround(true);
        }
    }

    /**
     * Push (along the box's own axes) that moves ``aabb`` out of ``obb``; null if apart. Out through
     * the face it came in by (judged from where it was ``moved`` ago), so a fast vehicle that got
     * deep in one tick is thrown back rather than out the far side; else the shallowest face.
     */
    @Nullable
    private static Vector3d pushOut(OBB obb, AABB aabb, Vec3 moved) {
        if (!OBB.Companion.isColliding(obb, aabb)) return null;
        Vector3d[] axes = {new Vector3d(), new Vector3d(), new Vector3d()};
        obb.getAxesInto(axes);
        Vector3d ext = obb.extents();
        double[] e = {ext.x, ext.y, ext.z};
        Vec3 c = aabb.getCenter();
        Vector3d d = new Vector3d(c.x - obb.center.x, c.y - obb.center.y, c.z - obb.center.z);
        double hx = aabb.getXsize() / 2, hy = aabb.getYsize() / 2, hz = aabb.getZsize() / 2;
        // resting on or dropping onto a deck or roof (only the top of this box overlapped): always
        // straight up, whatever the entry test says (a landing never goes down through the hull)
        for (int i = 0; i < 3; i++) {
            if (Math.abs(axes[i].y) < 0.95) continue;
            double top = obb.center.y + e[i] * Math.abs(axes[i].y);
            double over = top - aabb.minY;
            if (over > 0 && over < Math.min(1.5, aabb.getYsize() * 0.9) && c.y > obb.center.y) {
                return new Vector3d(0, over + 0.01, 0);
            }
        }
        Vector3d best = null;
        double bestPen = Double.MAX_VALUE;
        for (int i = 0; i < 3; i++) {
            Vector3d a = axes[i];
            double proj = d.dot(a);
            double r = Math.abs(a.x) * hx + Math.abs(a.y) * hy + Math.abs(a.z) * hz;
            double pen = e[i] + r - Math.abs(proj);
            if (pen <= 0) return null;
            double prev = proj - (moved.x * a.x + moved.y * a.y + moved.z * a.z);
            if (e[i] + r - Math.abs(prev) <= 0) {                    // entered through this face
                double sign = Math.signum(prev);
                return new Vector3d(a).mul(sign * (e[i] + r - sign * proj + 0.01));
            }
            if (pen < bestPen) {
                bestPen = pen;
                best = new Vector3d(a).mul(Math.signum(proj == 0 ? 1 : proj) * (pen + 0.01));
            }
        }
        return best;
    }

    /** Distance from a point to the nearest of the ship's hull boxes (0 inside one). */
    public double distanceToHull(Vec3 p) {
        Vector3d point = new Vector3d(p.x, p.y, p.z);
        double best = Double.MAX_VALUE;
        for (OBB obb : this.getOBBs()) {
            Vector3d near = OBB.Companion.getClosestPointOBB(new Vector3d(point), obb);
            best = Math.min(best, near.distance(point));
        }
        return best;
    }

    /** Lets go of a parked or docking aircraft when the ship is destroyed or picked up. */
    @Override
    public void remove(RemovalReason reason) {
        if (!this.level().isClientSide() && reason.shouldDestroy()) {
            setAttachedVehicle(null);
            this.entityData.set(DOCKING_UUID, "");
            releaseDockGravity();
        }
        ZumwaltCollision.untrack(this);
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
        if (attached == null || attached.isWreck()) return;   // (take-off: the server lets go, then this stops)
        // the pad's previous and current positions, so the aircraft interpolates exactly as the
        // ship does between ticks and renders glued to the deck instead of snapping each tick
        Vec3 pad = padPosition(), padO = padPositionO();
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
        for (ZumwaltEntity ship : heli.level().getEntitiesOfClass(ZumwaltEntity.class,
                heli.getBoundingBox().inflate(DOCK_RANGE + 70, 60, DOCK_RANGE + 70))) {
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
        for (ZumwaltEntity ship : heli.level().getEntitiesOfClass(ZumwaltEntity.class,
                heli.getBoundingBox().inflate(DOCK_RANGE + 70, 60, DOCK_RANGE + 70))) {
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
        VehicleEntity heli = findVehicle(this.entityData.get(DOCKING_UUID));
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
        VehicleEntity heli = isDocking() && !hasAttachedVehicle() ? findVehicle(this.entityData.get(DOCKING_UUID)) : null;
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
        VehicleEntity heli = findVehicle(this.entityData.get(DOCKING_UUID));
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
        if (!player.isCreative()) {
            ItemStack left = stack.copy();
            left.shrink(1);
            this.setItem(slot, left);
        }
        this.level().addFreshEntity(heli);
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
                LOGGER.info("[ZumwaltSeat] {} boarded seat {}", sp.getGameProfile().getName(), seatIdx);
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
            LOGGER.info("[ZumwaltPDS] ESSM launched at missile {}", threat.getId());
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
