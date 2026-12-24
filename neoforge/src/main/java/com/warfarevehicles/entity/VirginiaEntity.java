package com.warfarevehicles.entity;

import com.warfarevehicles.init.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.UUID;

/**
 * USS Virginia (SSN-774), model and data from tools/virginia. WarshipEntity gives it the ship
 * handling and the solid hull; this class makes it a submarine:
 * <ul>
 *   <li>the helm fires the torpedoes and the weapons officer the Tomahawks; locked, they home on
 *       the target, otherwise they run to the point under the crosshair;</li>
 *   <li>the helm orders a depth: Shift dives, Space comes up. The ordered depth moves while the
 *       key is held and the boat follows it (buoyancy holds it at the ordered depth instead of
 *       the waterline), trimming bow-down as it dives and bow-up as it rises: slowly when stopped, much faster
 *       with way on;</li>
 *   <li>deeper than its masts it is hidden from radar and seekers, and a badly damaged hull no
 *       longer stands the full depth and brings it up;</li>
 *   <li>it settles on the bottom rather than diving into it, and the crew never run out of air;</li>
 *   <li>left without a crew it holds the depth it was at.</li>
 * </ul>
 * Depths are blocks of water over the entity origin (the surfaced waterline): 0 is surfaced.
 */
public class VirginiaEntity extends WarshipEntity {

    public static final String WEAPON_TOMAHAWK = "Tomahawk";
    public static final String WEAPON_TORPEDO = "Torpedo";

    /**
     * 25+ knots submerged; game speed kept in proportion to the Zumwalt's (31 kn = 0.8 b/t). On the
     * surface the round hull pushes a wall of water ahead of it: slower, and slower to answer.
     */
    private static final Handling SUBMERGED = new Handling(0.65, 0.2, 0.0014, 0.001, 0.002,
            0.012f, 0.015f, 0.45f, 0.03f, 0.35, 0.35, 60);
    private static final Handling SURFACED = new Handling(0.42, 0.15, 0.0011, 0.0016, 0.002,
            0.012f, 0.015f, 0.32f, 0.025f, 0.35, 0.35, 60);
    /** 114.9 m x 10.4 m hull (planes 15.6 m across), keel 8.8 m down, masts 14 m up (1.5 m per block). */
    private static final Hull HULL = new Hull(38.5, 5.3, 6.4, 9.6);

    /** Ordered depth change per tick while Shift / Space is held (blocks). */
    private static final float DEPTH_RATE = 0.12f;
    /** Vertical speed (blocks / tick) on the ballast tanks alone, and what the planes add at full speed. */
    private static final double BALLAST_RATE = 0.035, PLANES_RATE = 0.11;
    /** Change of vertical speed per tick: 11,000 tonnes don't start or stop sinking at once. */
    private static final float VERTICAL_ACCEL = 0.0022f;
    /** Tomahawks can be launched from no deeper than this (blocks: 45 m). */
    public static final double LAUNCH_DEPTH = 30;
    /** Below this fraction of its health the pressure hull no longer stands the full test depth. */
    private static final float SOUND_HULL = 0.6f;
    /** Deepest order (blocks): 180 m, about the test depth at this scale. */
    public static final float MAX_DEPTH = 120f;
    /** The order may run this far ahead of the boat's actual depth (blocks). */
    private static final float ORDER_LEAD = 10f;
    /** Shallowest depth that counts as submerged, and the deepest with the masts raised (blocks). */
    public static final float SURFACED_DEPTH = 0.6f, PERISCOPE_DEPTH = 7.5f;
    /** Bow-down trim (degrees) per block/tick of descent, and its limit. */
    private static final float TRIM_GAIN = 55f, TRIM_MAX = 8f;
    /** Keel and the top of the pressure hull below / above the origin (blocks). */
    private static final double KEEL = 5.6, HULL_TOP = 1.2;

    private static final EntityDataAccessor<Float> ORDERED_DEPTH =
            SynchedEntityData.defineId(VirginiaEntity.class, EntityDataSerializers.FLOAT);

    private float trim;
    /** Who was at the helm last tick (its input flags are cleared when that changes). */
    @Nullable
    private Entity lastHelm;

    public VirginiaEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public VirginiaEntity(Level level, double x, double y, double z) {
        this(ModEntities.VIRGINIA.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(ORDERED_DEPTH, 0f);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putFloat("OrderedDepth", getOrderedDepth());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.entityData.set(ORDERED_DEPTH, tag.getFloat("OrderedDepth"));
    }

    @Override
    protected Hull hull() {
        return HULL;
    }

    @Override
    protected Handling handling() {
        return getDepth() < SURFACED_DEPTH ? SURFACED : SUBMERGED;
    }

    @Override
    public Mount[] mounts() {
        return new Mount[0];
    }

    @Override
    protected double midship() {
        return 114.9 / 2;
    }

    @Override
    public ResourceLocation getVehicleItemIcon() {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    // ── Depth ───────────────────────────────────────────────────────────────

    /** The depth the helm has ordered (blocks of water over the origin). */
    public float getOrderedDepth() {
        return this.entityData.get(ORDERED_DEPTH);
    }

    /** The depth the boat is at now (blocks of water over the origin). */
    public double getDepth() {
        return submergedDepth();
    }

    /** The deepest the hull stands right now: the test depth, less when it is badly damaged. */
    public float safeDepth() {
        return MAX_DEPTH * Mth.clamp(this.getHealth() / (this.getMaxHealth() * SOUND_HULL), 0f, 1f);
    }

    /**
     * Fully under with the masts down: radar can't see it and nothing in the air or on a surface
     * ship can lock on to it. Only sonar finds it (another submarine, or a torpedo in the water).
     */
    public boolean isHidden() {
        return getDepth() > PERISCOPE_DEPTH;
    }

    /** Clear water under the keel (blocks), up to ``max``. */
    public double bottomClearance(int max) {
        Level level = this.level();
        double keel = this.getY() - KEEL;
        BlockPos p = BlockPos.containing(this.getX(), keel, this.getZ());
        for (int i = 0; i < max; i++, p = p.below()) {
            if (!level.getBlockState(p).getCollisionShape(level, p).isEmpty()) {
                return Math.max(0, keel - (p.getY() + 1));
            }
        }
        return max;
    }

    /** The masts are up at periscope depth or shallower. */
    public boolean mastsUp() {
        return getDepth() < PERISCOPE_DEPTH;
    }

    /**
     * Moves the ordered depth with the helm's Shift (dive) and Space (surface) keys; both sides
     * run it from the synced input flags, so the boat's own client and the server agree.
     */
    @Override
    public void travel() {
        if (!this.isWreck()) orderDepth();
        super.travel();
    }

    private void orderDepth() {
        float order = getOrderedDepth();
        double now = getDepth();
        Entity helm = this.getNthEntity(0);
        if (helm != lastHelm) {
            // SBW keeps the seat's input flags when its occupant leaves (Shift is also the
            // change-seat key): whoever takes the helm next starts with the keys released
            lastHelm = helm;
            this.setDownInputDown(false);
            this.setUpInputDown(false);
        }
        // only a player at the helm orders a depth; with nobody there the boat holds its depth
        if (helm instanceof Player) {
            boolean dive = this.downInputDown(), rise = this.upInputDown();
            if (dive && !rise && this.getEnergy() > 0) order = Math.min(order + DEPTH_RATE, (float) now + ORDER_LEAD);
            else if (rise && !dive) order -= DEPTH_RATE;
        }
        if (this.onGround() && order > now) order = (float) now;      // resting on the bottom
        order = Mth.clamp(order, 0f, safeDepth());                  // a holed hull has to come up
        if (order != getOrderedDepth()) this.entityData.set(ORDERED_DEPTH, order);
    }

    /** SBW pulls every vehicle down by this much a tick, after travel() and before the move. */
    private static final double GRAVITY = 0.06;

    /**
     * Brings the boat to the ordered depth: slowly on its ballast tanks when stopped, several
     * times faster with way on, when the planes can drive it up or down.
     */
    @Override
    protected double buoyancyLift(Handling h, double submerged) {
        double rate = BALLAST_RATE + PLANES_RATE * Math.min(1, Math.abs(speed) / SUBMERGED.maxAhead());
        double now = this.getDeltaMovement().y;
        double want = Mth.clamp((submerged - getOrderedDepth()) * 0.03, -rate, rate);
        // faster than it could ever sink by itself (dropped in, or its water loaded late): caught at once
        double drop = Math.max(0, Math.abs(now) - rate);
        double next = Mth.approach((float) now, (float) want, VERTICAL_ACCEL + (float) drop * 0.5f);
        return (next + GRAVITY) / 0.7 - now;                         // undoes the hull's damping and gravity (WarshipEntity.travel)
    }

    /** Bow-down while diving, bow-up while rising, level at a steady depth. */
    @Override
    protected float trim() {
        float want = this.isInFluidType() ? Mth.clamp((float) (this.yo - this.getY()) * TRIM_GAIN, -TRIM_MAX, TRIM_MAX) : 0f;
        trim = Mth.approach(trim, want, 0.15f);
        return trim;
    }

    /** Blocks are met by a box round the pressure hull, from the keel up: it settles on the bottom. */
    @Override
    protected AABB terrainBox() {
        return new AABB(this.getX() - 2.5, this.getY() - KEEL, this.getZ() - 2.5,
                this.getX() + 2.5, this.getY() + HULL_TOP, this.getZ() + 2.5);
    }

    // ── Weapons ─────────────────────────────────────────────────────────────

    /** Where the helm (torpedoes) and the weapons officer (Tomahawks) aim: sent by their clients. */
    private final Vec3[] seatAim = new Vec3[2];

    @Override
    public boolean wantsAim(int seat) {
        return seat == 0 || seat == 1;
    }

    @Override
    public void setSeatAim(int seat, Vec3 aim) {
        if (wantsAim(seat)) seatAim[seat] = aim;
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName)) return;
        super.vehicleShoot(living, weaponName, aimIfNone(living, null, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName)) return;
        super.vehicleShoot(living, weaponName, uuid, aimIfNone(living, uuid, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, living == null ? null : this.getGunName(this.getSeatIndex(living)))) return;
        super.vehicleShoot(living, uuid, aimIfNone(living, uuid, targetPos));
    }

    /** The gas charge can only push a Tomahawk up to the surface from launch depth or shallower. */
    private boolean refuse(@Nullable LivingEntity living, @Nullable String weaponName) {
        if (!WEAPON_TOMAHAWK.equals(weaponName) || getDepth() <= LAUNCH_DEPTH) return false;
        if (living instanceof Player p) {
            p.displayClientMessage(net.minecraft.network.chat.Component.translatable("tips.warfare_vehicles.too_deep_to_launch"), true);
        }
        return true;
    }

    /** Fired without a lock, a torpedo or Tomahawk runs to the point under the shooter's crosshair. */
    @Nullable
    private Vec3 aimIfNone(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (living == null || uuid != null) return targetPos;
        int seat = this.getSeatIndex(living);
        return wantsAim(seat) && seatAim[seat] != null ? seatAim[seat] : targetPos;
    }

    // ── Crew ────────────────────────────────────────────────────────────────

    @Override
    protected void serverTick() {
        boolean submerged = getDepth() > SURFACED_DEPTH;
        for (Entity e : this.getPassengers()) {
            if (!(e instanceof LivingEntity living)) continue;
            living.setAirSupply(living.getMaxAirSupply());
            if (submerged) {                                         // clear sight under water (Conduit Power)
                living.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                        net.minecraft.world.effect.MobEffects.CONDUIT_POWER, 60, 0, true, false, false));
            }
        }
    }

    /** Point above the sail that the crew's camera orbits (blocks above the origin). */
    private static final double ORBIT_HEIGHT = 9.0;
    /** How far the camera stands off that point, along the line of sight. */
    private static final double ORBIT_DISTANCE = 45.0;

    /**
     * Every seat's camera orbits a point over the sail and looks through it, as on the Yamato.
     * Submerged, it stays under the surface with the boat (seen from above, the water hides it).
     */
    @Override
    public Vec3 getCameraPosition(float partialTicks, Player player, boolean zoom, boolean isFirstPerson) {
        if (zoom) return super.getCameraPosition(partialTicks, player, true, isFirstPerson);
        Vec3 at = this.getPosition(partialTicks);
        Vec3 cam = at.add(0, ORBIT_HEIGHT, 0).subtract(player.getViewVector(partialTicks).scale(ORBIT_DISTANCE));
        double depth = getDepth();
        if (depth > CAMERA_UNDER_DEPTH) cam = new Vec3(cam.x, Math.min(cam.y, at.y + depth - 1.0), cam.z);
        // short of the sea bottom or a cliff, rather than inside it
        Vec3 pivot = at.add(0, Math.min(ORBIT_HEIGHT, Math.max(2.0, depth - 1.0)), 0), out = cam.subtract(pivot);
        var hit = this.level().clip(new net.minecraft.world.level.ClipContext(pivot, cam,
                net.minecraft.world.level.ClipContext.Block.VISUAL, net.minecraft.world.level.ClipContext.Fluid.NONE, player));
        if (hit.getType() != net.minecraft.world.phys.HitResult.Type.MISS) {
            double d = hit.getLocation().distanceTo(pivot);
            cam = pivot.add(out.normalize().scale(Math.max(d - 1.0, d * 0.5)));
        }
        return cam;
    }

    /** Deeper than this (blocks) the camera keeps below the surface. */
    private static final double CAMERA_UNDER_DEPTH = 4.0;

    // ── Client ──────────────────────────────────────────────────────────────

    /** How far the masts (and the radar mast, raised only on the surface) are run up: 0 housed .. 1 raised. */
    private float masts = 1f, mastsO = 1f, radar = 1f, radarO = 1f, bowPlanes = 0f, bowPlanesO = 0f;
    private static final float MAST_RATE = 1f / 40f;

    public float getMasts(float pt) {
        return Mth.lerp(pt, mastsO, masts);
    }

    public float getRadarMast(float pt) {
        return Mth.lerp(pt, radarO, radar);
    }

    /** How far the bow planes are run out of the hull: 0 on the surface .. 1 submerged. */
    public float getBowPlanes(float pt) {
        return Mth.lerp(pt, bowPlanesO, bowPlanes);
    }

    /** Runs the masts up or down, and vents the ballast tanks as the boat dives off the surface. */
    @Override
    protected void clientTick() {
        mastsO = masts;
        radarO = radar;
        bowPlanesO = bowPlanes;
        bowPlanes = Mth.approach(bowPlanes, getDepth() < SURFACED_DEPTH && getOrderedDepth() < SURFACED_DEPTH ? 0f : 1f, MAST_RATE);
        masts = Mth.approach(masts, mastsUp() ? 1f : 0f, MAST_RATE);
        radar = Mth.approach(radar, getDepth() < SURFACED_DEPTH && getOrderedDepth() < SURFACED_DEPTH ? 1f : 0f, MAST_RATE);
        double depth = getDepth();
        if (getOrderedDepth() > depth + 0.3 && depth < 3.0 && this.isInFluidType()) {
            Vec3 c = this.position();
            double yaw = Math.toRadians(this.getYRot());
            for (int i = 0; i < 6; i++) {
                double along = (this.random.nextDouble() - 0.5) * 60.0, side = (this.random.nextDouble() - 0.5) * 5.0;
                double x = c.x - Math.sin(yaw) * along + Math.cos(yaw) * side;
                double z = c.z + Math.cos(yaw) * along + Math.sin(yaw) * side;
                this.level().addParticle(ParticleTypes.SPLASH, true, x, c.y + depth + 0.2, z, 0, 0.3, 0);
                if (i % 2 == 0) this.level().addParticle(ParticleTypes.CLOUD, true, x, c.y + depth + 0.4, z, 0, 0.05, 0);
            }
        }
    }
}
