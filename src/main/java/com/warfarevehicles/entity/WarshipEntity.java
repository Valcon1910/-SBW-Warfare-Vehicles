package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleVecUtils;
import com.atsuishio.superbwarfare.init.ModDamageTypes;
import com.atsuishio.superbwarfare.init.ModSounds;
import com.atsuishio.superbwarfare.tools.OBB;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;
import org.joml.Vector3d;
import org.joml.Vector4d;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * A big ship built from SBW's vehicle: what the Zumwalt and the Yamato share.
 * <ul>
 *   <li>ship handling (throttle and rudder with momentum, buoyancy, sinking as a wreck) in place
 *       of SBW's boat engine;</li>
 *   <li>a hull-sized bounding box for hits and culling, with block checks kept on a small box;</li>
 *   <li>a hull that is solid like blocks (WarshipCollision), carries what rests on its decks, and
 *       takes ram damage along with whatever hits it;</li>
 *   <li>gun mounts that train and elevate toward their gunner's aim at a limited rate and fire
 *       from their own muzzles.</li>
 * </ul>
 * Local frame (blocks): origin on the waterline at mid-length, +z forward, +x port.
 */
public abstract class WarshipEntity extends VehicleEntity implements CrosshairAimed {

    /** Hull half-length / half-beam and the height range round the origin, in blocks. */
    public record Hull(double halfLength, double halfBeam, double down, double up) {
    }

    /**
     * Handling: top speeds (blocks/tick), speed gained / lost per tick, throttle and rudder travel
     * per tick, turn rate at full rudder (degrees/tick), how fast the turn rate follows the rudder,
     * the fraction of top speed below which the rudder loses authority, buoyancy, and the energy
     * used per tick at full throttle.
     */
    public record Handling(double maxAhead, double maxAstern, double accel, double coastDrag, double reverseBrake,
                           float throttleRate, float rudderRate, float maxTurn, float turnResponse,
                           double steerage, double buoyancy, int energyPerTick) {
    }

    /**
     * A gun mount. Positions are ship metres: station d aft of the stem, height h above the
     * waterline, half-breadth w (port +). The trunnion sits trunFwd ahead of the training pivot
     * along the barrels and trunUp above it; each barrel is ``length`` long from the trunnion and
     * offset sideways by one of ``barrels`` (metres, to the left of the line of fire). restYaw is
     * the direction it faces when unmanned and the centre of its arc (degrees from the bow, +
     * toward starboard); it may train yawLimit either side of that. A mount with a parent rides on
     * the parent's turntable (its pivot swings round with it). speed / gravity are its shell's
     * (blocks per tick, per tick squared) for ballistic aiming; 0 aims along the gunner's view.
     */
    public record Mount(String weapon, int seat, double d, double h, double w, double trunFwd, double trunUp,
                        double length, double[] barrels, float yawSpeed, float pitchSpeed, float restYaw,
                        float yawLimit, float minElev, float maxElev, double speed, double gravity, int parent,
                        String yawBone, @Nullable String pitchBone) {
    }

    // Mount angles (yaw relative to the hull, elevation), last tick's for render interpolation,
    // and whether each mount bears on its gunner's aim. Both sides run the same slew from state
    // the client already has, so nothing has to be synced.
    protected final float[] mountYaw, mountYawO, mountElev, mountElevO;
    protected final boolean[] mountBears;

    protected WarshipEntity(EntityType<?> type, Level level) {
        super(type, level);
        Mount[] mounts = mounts();
        mountYaw = new float[mounts.length];
        mountYawO = new float[mounts.length];
        mountElev = new float[mounts.length];
        mountElevO = new float[mounts.length];
        mountBears = new boolean[mounts.length];
        for (int i = 0; i < mounts.length; i++) mountYaw[i] = mountYawO[i] = mounts[i].restYaw();
    }

    // ── What each ship supplies ─────────────────────────────────────────────

    protected abstract Hull hull();

    protected abstract Handling handling();

    public abstract Mount[] mounts();

    /** Station (metres aft of the stem) of the model and entity origin. */
    protected abstract double midship();

    /** Metres per block of the model. */
    protected double metresPerBlock() {
        return 1.5;
    }

    /** Ship metres -> local blocks (the model's mapping). */
    public Vec3 local(double d, double h, double w) {
        double s = metresPerBlock();
        return new Vec3(w / s, (h + 0.3) / s, -(d - midship()) / s);
    }

    /**
     * The point ``seat``'s gunner is aiming at (world), or null to aim the mounts straight along
     * the gunner's view.
     */
    @Nullable
    protected Vec3 aimPoint(int seat) {
        return null;
    }

    /** Where mount ``i`` is laid for its gunner's aim ``aim`` (a launcher may have to clear its own ship). */
    protected Vec3 mountAim(int i, Vec3 aim) {
        return aim;
    }

    /** Where the ship itself lays mount ``i`` (world, both sides), or null to leave it to its gunner. */
    @Nullable
    protected Vec3 autoAim(int i) {
        return null;
    }

    /** Where ``seat``'s gunner aims (world), sent by their client each tick when wantsAim(seat). */
    @Override
    public void setSeatAim(int seat, Vec3 aim) {
    }

    /** ``seat``'s client should send where its camera aims (see setSeatAim). */
    @Override
    public boolean wantsAim(int seat) {
        return false;
    }

    /** The player in mount ``i``'s seat is laying it (one with several weapons lays only the one selected). */
    protected boolean manned(int i) {
        return true;
    }

    /** Laying error (yaw, elevation degrees) of mount ``i`` right now, or null for none. Must be
     * the same on server and clients (derive it from synced state such as the game time). */
    @Nullable
    protected float[] aimError(int i) {
        return null;
    }

    /** Shell speed of ``seat``'s anti-aircraft guns (they lock on and lead targets), or 0 if it has none. */
    public double aaShellSpeed(int seat) {
        return 0;
    }

    /** ``seat``'s camera looks wherever its player looks, never steered by the vehicle or its guns. */
    protected boolean freeLook(int seat) {
        return false;
    }

    @Override
    @net.minecraftforge.api.distmarker.OnlyIn(net.minecraftforge.api.distmarker.Dist.CLIENT)
    public net.minecraft.world.phys.Vec2 getCameraRotation(float pt, net.minecraft.world.entity.player.Player player,
                                                         boolean zoom, boolean isFirstPerson) {
        if (freeLook(this.getSeatIndex(player))) return new net.minecraft.world.phys.Vec2(player.getViewYRot(pt), player.getViewXRot(pt));
        return super.getCameraRotation(pt, player, zoom, isFirstPerson);
    }

    /** The hull lets ``e`` pass (a helicopter being docked, for instance). */
    protected boolean hullPassable(Entity e) {
        return false;
    }

    /** ``e`` is held by the ship some other way (a parked aircraft): not carried or pushed. */
    protected boolean heldByShip(Entity e) {
        return false;
    }

    /** Runs at the end of each client tick. */
    protected void clientTick() {
    }

    /** Runs at the end of each server tick. */
    protected void serverTick() {
    }

    // ── Tick ────────────────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();
        keepLevel();
        tickMounts();
        WarshipCollision.track(this);
        // each side moves what it controls (see movedHere): on a client, the local player, what
        // they drive, and empty vehicles
        List<Entity> loose = looseEntitiesAround(2.0, this.level().isClientSide());   // one scan for both
        carryRiders(loose);
        tickHullCollisions(loose);
        if (this.level().isClientSide()) {
            clientTick();
            return;
        }
        tickImpacts();
        serverTick();
    }

    // ── Ship handling ───────────────────────────────────────────────────────

    protected float throttle;      // -1 astern .. 1 full ahead
    protected float rudder;        // -1 port .. 1 starboard
    protected double speed;        // signed speed along the heading, blocks / tick
    protected float turnRate;      // degrees per tick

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
        Handling h = handling();
        boolean ahead = this.forwardInputDown(), astern = this.backInputDown();
        boolean port = this.leftInputDown(), starboard = this.rightInputDown();
        if (this.getFirstPassenger() == null || this.getEnergy() <= 0) {
            ahead = astern = port = starboard = false;
        }

        // throttle: W/S push it, released it settles back to stop
        if (ahead && !astern) throttle = Math.min(1f, throttle + h.throttleRate());
        else if (astern && !ahead) throttle = Math.max(-1f, throttle - h.throttleRate());
        else throttle = Mth.approach(throttle, 0f, h.throttleRate() * 0.5f);
        // rudder: A/D put it over, released it returns amidships
        if (starboard && !port) rudder = Math.min(1f, rudder + h.rudderRate());
        else if (port && !starboard) rudder = Math.max(-1f, rudder - h.rudderRate());
        else rudder = Mth.approach(rudder, 0f, h.rudderRate());

        boolean afloat = this.isInFluidType();
        double target = throttle >= 0 ? throttle * h.maxAhead() : throttle * h.maxAstern();
        if (afloat) {
            // engines drive toward the throttle's speed; coming off it the ship only coasts down,
            // unless the engines are put astern against the way (still gradual)
            if (speed < target) speed = Math.min(target, speed + (speed < 0 && throttle > 0 ? h.reverseBrake() : h.accel()));
            else if (speed > target) speed = Math.max(target, speed - (speed > 0 && throttle < 0 ? h.reverseBrake() : h.coastDrag()));
        } else {
            speed *= 0.8;                                    // aground: no propulsion, hull drags
        }

        // turning: needs way on; the hull's turn rate lags the rudder
        double way = Math.min(1.0, Math.abs(speed) / (h.maxAhead() * h.steerage()));
        float wantTurn = (float) (rudder * h.maxTurn() * way * Math.signum(speed == 0 ? 1 : speed));
        turnRate += (wantTurn - turnRate) * h.turnResponse();
        if (wantTurn == 0f && Math.abs(turnRate) < 0.002f) turnRate = 0f;      // settle, don't creep
        this.setYRot(this.getYRot() + turnRate);
        this.setBoundingBox(makeBoundingBox());

        // velocity: along the heading, with buoyancy holding the waterline
        double yaw = Math.toRadians(this.getYRot());
        Vec3 heading = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        double vy = this.getDeltaMovement().y;
        if (afloat) {
            // capped and well damped, so the ship settles on its waterline instead of bobbing
            double lift = buoyancyLift(h, submergedDepth());
            vy = (vy + lift) * 0.7;
        }
        this.setDeltaMovement(heading.x * speed, vy, heading.z * speed);

        // for SBW's HUD, sound, wake and the propeller / rudder animation
        this.setPower((float) (speed / h.maxAhead()));
        this.setPropellerRot(this.getPropellerRot() + 2f * (float) (speed / h.maxAhead()));
        this.setDeltaRot(-rudder * 0.35f);
        if (!this.level().isClientSide() && throttle != 0f) {
            this.consumeEnergy((int) (h.energyPerTick() * Math.abs(throttle)));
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

    /**
     * Vertical push from the water this tick (blocks / tick², gravity is applied separately):
     * holds the ship at its waterline. A submarine moves the level it settles at.
     */
    protected double buoyancyLift(Handling h, double submerged) {
        return Math.min(0.12, h.buoyancy() * submerged);
    }

    /** How far the water surface is above the entity origin (0 when it isn't in water). */
    public double submergedDepth() {
        BlockPos base = this.blockPosition();
        if (!this.level().getFluidState(base.above(4)).isEmpty()) {
            // deep under: follow the water column up to its surface
            BlockPos p = base.above(4);
            for (int i = 0; i < 320 && !this.level().getFluidState(p.above()).isEmpty(); i++) p = p.above();
            FluidState top = this.level().getFluidState(p);
            return Math.max(0, p.getY() + top.getHeight(this.level(), p) - this.getY());
        }
        for (int dy = 4; dy >= -2; dy--) {
            BlockPos p = base.above(dy);
            FluidState fluid = this.level().getFluidState(p);
            if (!fluid.isEmpty()) {
                return Math.max(0, p.getY() + fluid.getHeight(this.level(), p) - this.getY());
            }
        }
        return 0;
    }

    /** Bow-down pitch (degrees) the ship holds this tick: level for a surface ship. */
    protected float trim() {
        return 0f;
    }

    /** The ship never rolls, and pitches only by its trim(), whatever SBW's engine or terrain checks do (until it is a wreck). */
    private void keepLevel() {
        if (this.isWreck()) {                            // a sinking wreck settles bow-down, listing
            float pitch = Mth.approach(this.getXRot(), WRECK_TRIM, 0.05f);
            this.xRotO = this.getXRot();
            this.setXRot(pitch);
            this.setPrevRoll(this.getRoll());
            this.setZRot(Mth.approach(this.getRoll(), WRECK_LIST, 0.04f));
            return;
        }
        this.xRotO = this.getXRot();
        this.setXRot(trim());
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


    // ── Bounding box ────────────────────────────────────────────────────────
    // SBW finds vehicles for look-at info, lock-on and projectile hits by their bounding box and
    // then tests their hull boxes, and the game culls by it, so the box covers the whole ship.
    // Collision with blocks keeps using the small entity box (vCollide below).

    @Override
    protected AABB makeBoundingBox() {
        if (moving) return this.getType().getDimensions().makeBoundingBox(this.position());
        Hull hull = hull();
        double yaw = Math.toRadians(this.getYRot());
        double s = Math.abs(Math.sin(yaw)), c = Math.abs(Math.cos(yaw));
        double hx = s * hull.halfLength() + c * hull.halfBeam();
        double hz = c * hull.halfLength() + s * hull.halfBeam();
        return new AABB(this.getX() - hx, this.getY() - hull.down(), this.getZ() - hz,
                this.getX() + hx, this.getY() + hull.up(), this.getZ() + hz);
    }

    /** Set while the ship moves: its box is then the small one round the origin (see move). */
    private boolean moving;

    /**
     * Vanilla checks every block inside a moving entity's box for fire and lava each tick. With the
     * hull-sized box that is 60,000 blocks for a Zumwalt and up to 770,000 for a turned Yamato, on
     * the server and on every client in range, so the ship moves with the small box.
     */
    @Override
    public void move(net.minecraft.world.entity.MoverType type, Vec3 movement) {
        moving = true;
        this.setBoundingBox(makeBoundingBox());
        try {
            super.move(type, movement);
        } finally {
            moving = false;
            this.setBoundingBox(makeBoundingBox());
        }
    }

    @Override
    public void refreshBoundingBoxFromOBBs() {
        this.setBoundingBox(makeBoundingBox());
    }

    /** Block collision with the small box around the origin, not the hull-sized bounding box. */
    @Override
    public Vec3 vCollide(Vec3 movement) {
        return Entity.collideBoundingBox(this, movement, terrainBox(), this.level(), List.of());
    }

    /** The box that collides with blocks (grounding, running into terrain). */
    protected AABB terrainBox() {
        return this.getType().getDimensions().makeBoundingBox(this.position());
    }

    /**
     * Vanilla's per-tick world checks (water state and fluid pushing, fire/lava, blocks the entity
     * stands in) scan every block inside the bounding box. With the hull-sized box that is tens of
     * thousands of blocks every tick, most of them ocean water whose flow is computed, which drags
     * a real ocean world down to single-digit TPS. Run those checks against the small origin box.
     */
    @Override
    public void baseTick() {
        this.setBoundingBox(this.getType().getDimensions().makeBoundingBox(this.position()));
        try {
            super.baseTick();
        } finally {
            this.setBoundingBox(makeBoundingBox());      // where it is now, not where it was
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

    // ── Gun mounts ──────────────────────────────────────────────────────────

    /** Each mount turns toward its gunner's aim (yaw relative to the hull, elevation) at its slew rate. */
    private void tickMounts() {
        Mount[] mounts = mounts();
        Matrix4d inverse = null;
        for (int i = 0; i < mounts.length; i++) {
            Mount m = mounts[i];
            mountYawO[i] = mountYaw[i];
            mountElevO[i] = mountElev[i];
            Entity gunner = this.getNthEntity(m.seat());
            float yaw = mountYaw[i], elev = mountElev[i];
            float wantYaw, wantElev;
            Vec3 auto = autoAim(i);
            boolean manned = gunner != null && manned(i);
            if (!manned && auto == null) {                 // unmanned: back to the rest position
                wantYaw = m.restYaw();
                wantElev = 0f;
            } else {
                Vec3 aim = auto != null ? auto : aimPoint(m.seat());
                if (auto == null && aim != null) aim = mountAim(i, aim);
                if (aim == null) {
                    wantYaw = Mth.wrapDegrees(gunner.getYHeadRot() - this.getYRot());
                    wantElev = -gunner.getXRot();
                } else {
                    if (inverse == null) inverse = new Matrix4d(this.getTransformFromString("Vehicle", 1f)).invert();
                    Vector4d p = VehicleVecUtils.transformPosition(inverse, aim.x, aim.y, aim.z);
                    Vec3 trun = trunnionLocal(i, yaw);
                    double dx = p.x - trun.x, dy = p.y - trun.y, dz = p.z - trun.z;
                    wantYaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
                    wantElev = aimElevation(m, Math.sqrt(dx * dx + dz * dz), dy);
                    float[] err = aimError(i);
                    if (err != null) {
                        wantYaw += err[0];
                        wantElev += err[1];
                    }
                }
            }
            float rel = Mth.wrapDegrees(wantYaw - m.restYaw());
            float clampedRel = Mth.clamp(rel, -m.yawLimit(), m.yawLimit());
            float clampedElev = Mth.clamp(wantElev, m.minElev(), m.maxElev());
            float yawRel = Mth.wrapDegrees(yaw - m.restYaw());
            float dyaw = m.yawLimit() < 180f
                    ? Mth.clamp(clampedRel - yawRel, -m.yawSpeed(), m.yawSpeed())      // no wrap past the stops
                    : Mth.clamp(Mth.wrapDegrees(clampedRel - yawRel), -m.yawSpeed(), m.yawSpeed());
            mountYaw[i] = Mth.wrapDegrees(yaw + dyaw);
            mountElev[i] = elev + Mth.clamp(clampedElev - elev, -m.pitchSpeed(), m.pitchSpeed());
            // laid as close as its stops allow (a target below the guns' depression is still engaged)
            mountBears[i] = (manned || auto != null)
                    && Math.abs(Mth.wrapDegrees(clampedRel - Mth.wrapDegrees(mountYaw[i] - m.restYaw()))) < BEARING_TOLERANCE
                    && Math.abs(clampedElev - mountElev[i]) < BEARING_TOLERANCE;
        }
    }

    /** A mount is laid on its target when within this many degrees of it, in train and elevation. */
    private static final float BEARING_TOLERANCE = 1.5f;
    /** Beyond this range (blocks) the guns are laid along the line of sight (the gunner aims at the sky). */
    private static final double BALLISTIC_RANGE = 1200;

    /**
     * Barrel elevation (degrees) to hit a point ``x`` blocks away and ``y`` above the trunnion:
     * the low trajectory of a shell fired at the mount's speed, falling at its gravity; the line of
     * sight for a mount without ballistics or a point out of reach.
     */
    private static float aimElevation(Mount m, double x, double y) {
        double line = Math.toDegrees(Math.atan2(y, Math.max(x, 1e-6)));
        if (m.speed() <= 0 || m.gravity() <= 0 || x > BALLISTIC_RANGE) return (float) line;
        double v2 = m.speed() * m.speed(), g = m.gravity();
        double disc = v2 * v2 - g * (g * x * x + 2 * y * v2);
        if (disc < 0) return 45f;                        // out of reach: as far as it can throw
        return (float) Math.toDegrees(Math.atan((v2 - Math.sqrt(disc)) / (g * x)));
    }

    /** Mount yaw relative to the hull (degrees, + = toward starboard) for rendering. */
    public float getMountYaw(int i, float pt) {
        return mountYawO[i] + Mth.wrapDegrees(mountYaw[i] - mountYawO[i]) * pt;
    }

    /** Mount elevation (degrees, + = up) for rendering. */
    public float getMountElev(int i, float pt) {
        return Mth.lerp(pt, mountElevO[i], mountElev[i]);
    }

    /** The mount is laid on its gunner's aim, or as near it as its arcs and elevation allow. */
    public boolean mountBears(int i) {
        return mountBears[i];
    }

    /** Barrel direction in the local frame from yaw (+ starboard) and elevation. */
    protected static Vec3 localDir(float yaw, float elev) {
        double y = Math.toRadians(yaw), e = Math.toRadians(elev);
        return new Vec3(-Math.sin(y) * Math.cos(e), Math.sin(e), Math.cos(y) * Math.cos(e));
    }

    /** Turns a local point about the vertical through ``pivot`` by ``yaw`` (+ starboard). */
    private static Vec3 swing(Vec3 p, Vec3 pivot, float yaw) {
        double r = Math.toRadians(yaw), c = Math.cos(r), s = Math.sin(r);
        double x = p.x - pivot.x, z = p.z - pivot.z;
        return new Vec3(pivot.x + x * c - z * s, p.y, pivot.z + x * s + z * c);
    }

    /** The mount's training pivot (local), carried round by its parent's turntable. */
    protected Vec3 pivotLocal(int i) {
        Mount m = mounts()[i];
        Vec3 p = local(m.d(), m.h(), m.w());
        if (m.parent() < 0) return p;
        Mount parent = mounts()[m.parent()];
        return swing(p, local(parent.d(), parent.h(), parent.w()), mountYaw[m.parent()] - parent.restYaw());
    }

    private Vec3 trunnionLocal(int i, float yaw) {
        Mount m = mounts()[i];
        double s = metresPerBlock();
        Vec3 flat = localDir(yaw, 0f);
        return pivotLocal(i).add(flat.x * m.trunFwd() / s, m.trunUp() / s, flat.z * m.trunFwd() / s);
    }

    /** Muzzle of barrel ``b`` in the local frame: the trunnion, the barrel's side offset, and its length. */
    protected Vec3 localMuzzle(int i, int b, float yaw, float elev) {
        Mount m = mounts()[i];
        double s = metresPerBlock();
        Vec3 left = localDir(yaw - 90f, 0f);
        double off = m.barrels()[Math.min(b, m.barrels().length - 1)] / s;
        return trunnionLocal(i, yaw).add(left.scale(off)).add(localDir(yaw, elev).scale(m.length() / s));
    }

    protected Vec3 toWorld(Matrix4d t, Vec3 p) {
        Vector4d w = VehicleVecUtils.transformPosition(t, p.x, p.y, p.z);
        return new Vec3(w.x, w.y, w.z);
    }

    /** World muzzle position and barrel direction of mount ``i``, barrel ``b``. */
    public Vec3 muzzle(int i, int b, float pt) {
        return toWorld(this.getTransformFromString("Vehicle", pt), localMuzzle(i, b, getMountYaw(i, pt), getMountElev(i, pt)));
    }

    public Vec3 barrelDirection(int i, float pt) {
        Matrix4d t = this.getTransformFromString("Vehicle", pt);
        return toWorld(t, localDir(getMountYaw(i, pt), getMountElev(i, pt))).subtract(toWorld(t, Vec3.ZERO)).normalize();
    }

    /** The barrel each weapon fires next (mount, barrel); set when a shot is chosen. */
    private final Map<String, int[]> firing = new HashMap<>();

    protected void setFiringBarrel(String weapon, int mount, int barrel) {
        firing.put(weapon, new int[]{mount, barrel});
    }

    /** The barrel ``weapon`` fires from: the one chosen for its shot, else its first mount's. */
    @Nullable
    protected int[] firingBarrel(@Nullable String weapon) {
        if (weapon == null) return null;
        int[] f = firing.get(weapon);
        if (f != null) return f;
        Mount[] mounts = mounts();
        for (int i = 0; i < mounts.length; i++) if (mounts[i].weapon().equals(weapon)) return new int[]{i, 0};
        return null;
    }

    @Override
    public Vec3 getShootPos(String weaponName, float pt) {
        int[] f = firingBarrel(weaponName);
        return f == null ? super.getShootPos(weaponName, pt) : muzzle(f[0], f[1], pt);
    }

    @Override
    public Vec3 getShootVec(String weaponName, float pt) {
        int[] f = firingBarrel(weaponName);
        return f == null ? super.getShootVec(weaponName, pt) : barrelDirection(f[0], pt);
    }

    @Override
    public Vec3 getShootPos(@Nullable Entity entity, float pt) {
        String w = entity == null ? null : this.getGunName(this.getSeatIndex(entity));
        return firingBarrel(w) != null ? getShootPos(w, pt) : super.getShootPos(entity, pt);
    }

    @Override
    public Vec3 getShootVec(@Nullable Entity entity, float pt) {
        String w = entity == null ? null : this.getGunName(this.getSeatIndex(entity));
        return firingBarrel(w) != null ? getShootVec(w, pt) : super.getShootVec(entity, pt);
    }

    /** SBW's HUD predicts the impact from here along getShootVec: the barrel that fires next. */
    @Override
    public Vec3 getShootPosForHud(@Nullable Entity entity, float pt) {
        String w = entity == null ? null : this.getGunName(this.getSeatIndex(entity));
        return firingBarrel(w) != null ? getShootPos(w, pt) : super.getShootPosForHud(entity, pt);
    }

    // ── Firing ──────────────────────────────────────────────────────────────

    /** The mounted guns only fire when one of them bears on its target with a clear line past the ship. */
    protected boolean laysGuns() {
        return false;
    }

    /** Barrel ``barrel`` of mount ``mount`` was chosen for the shot being fired. */
    protected void onGunLaid(int mount, int barrel) {
    }

    /** Next barrel (in each weapon's own order) to try first, so the guns fire in turn. */
    private final Map<String, Integer> nextBarrel = new HashMap<>();

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (!layGun(living, weaponName)) return;
        super.vehicleShoot(living, weaponName, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (!layGun(living, weaponName)) return;
        super.vehicleShoot(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = living == null ? null : this.getGunName(this.getSeatIndex(living));
        if (!layGun(living, weaponName)) return;
        super.vehicleShoot(living, uuid, targetPos);
    }

    /**
     * No gun of this seat can fire (none bears, or every line of fire crosses the ship): SBW then
     * doesn't fire at all, so the gunner hears no shot that never leaves a barrel.
     */
    @Override
    public boolean canShoot(LivingEntity living) {
        if (!super.canShoot(living)) return false;
        String weapon = this.getGunName(this.getSeatIndex(living));
        if (weapon == null || !laysGuns()) return true;
        // SBW asks every frame / tick while the trigger is held; the answer only changes per tick
        if (weapon.equals(canShootWeapon) && this.tickCount == canShootTick) return canShootResult;
        canShootWeapon = weapon;
        canShootTick = this.tickCount;
        canShootResult = gunsBear(weapon);
        return canShootResult;
    }

    private String canShootWeapon;
    private int canShootTick = -1;
    private boolean canShootResult;

    private boolean gunsBear(String weapon) {
        boolean mounted = false;
        Mount[] mounts = mounts();
        for (int i = 0; i < mounts.length; i++) {
            if (!mounts[i].weapon().equals(weapon)) continue;
            mounted = true;
            if (!mountBears(i)) continue;
            Vec3 dir = barrelDirection(i, 1f);
            for (int b = 0; b < mounts[i].barrels().length; b++) {
                if (clearOfHull(muzzle(i, b, 1f), dir, CLEAR_LINE)) return true;
            }
        }
        return !mounted;
    }

    /** How far ahead of a muzzle the line of fire must be clear of the ship (blocks). */
    private static final double CLEAR_LINE = 40.0;

    /**
     * Picks the barrel this shot leaves from: the next one in turn whose mount bears on the target
     * and whose line of fire clears the ship. False (no shot, no ammunition used) if none does.
     */
    private boolean layGun(@Nullable LivingEntity living, @Nullable String weapon) {
        if (weapon == null || !laysGuns()) return true;
        Mount[] mounts = mounts();
        int total = 0;
        for (Mount m : mounts) if (m.weapon().equals(weapon)) total += m.barrels().length;
        if (total == 0) return true;                               // not one of the mounted guns
        int start = nextBarrel.getOrDefault(weapon, 0);
        for (int k = 0; k < total; k++) {
            int n = (start + k) % total, i = 0, b = n;
            for (; i < mounts.length; i++) {
                if (!mounts[i].weapon().equals(weapon)) continue;
                if (b < mounts[i].barrels().length) break;
                b -= mounts[i].barrels().length;
            }
            if (!mountBears(i)) continue;
            Vec3 muzzle = muzzle(i, b, 1f), dir = barrelDirection(i, 1f);
            if (!clearOfHull(muzzle, dir, CLEAR_LINE)) continue;
            nextBarrel.put(weapon, (n + 1) % total);
            setFiringBarrel(weapon, i, b);
            onGunLaid(i, b);
            return true;
        }
        return false;
    }

    // ── A solid hull ────────────────────────────────────────────────────────
    // The hull is solid like blocks for every entity (WarshipCollision): players walk on the
    // decks, and vehicles land on, rest on and crash into it. Anything resting on a deck is carried
    // along as the ship sails and turns. A vehicle that hits it hard is damaged, and the ship takes
    // the same damage. If the ship itself moves into something, that is pushed back out.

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

    /** The hull is solid for ``entity`` (not for the ship's riders, projectiles, or what hullPassable lets through). */
    public boolean hullBlocks(@Nullable Entity entity) {
        if (entity == null) return true;
        if (entity == this || entity.getRootVehicle() == this) return false;
        // projectiles (the ship's own shells start inside its outline) hit it their own way
        if (entity instanceof net.minecraft.world.entity.projectile.Projectile) return false;
        return !hullPassable(entity);
    }

    /** This side moves ``e`` (a player's client its player and what they drive; else the server). */
    private static boolean movedHere(Entity e, boolean client) {
        Entity driver = e.getControllingPassenger();
        if (e instanceof net.minecraft.world.entity.player.Player p) return client && p.isLocalPlayer();
        if (driver instanceof net.minecraft.world.entity.player.Player p) return client && p.isLocalPlayer();
        // empty vehicles also run their own physics on clients (SBW)
        return !client || e instanceof VehicleEntity;
    }

    /** Things the ship takes along or pushes out: loose, free-moving entities near the hull. */
    private List<Entity> looseEntitiesAround(double inflate, boolean client) {
        return this.level().getEntities(this, this.getBoundingBox().inflate(inflate), e -> e.isAlive()
                && !e.isPassenger() && !e.noPhysics && hullBlocks(e) && !heldByShip(e) && movedHere(e, client));
    }

    /** The ship's pose when riders were last carried, and how far it moved since (see carryRiders). */
    @Nullable
    private Vec3 carryFrom;
    private float carryFromYaw;
    protected Vec3 shipStep = Vec3.ZERO;

    /** SBW's own holding up of riders also gives them the ship's speed: with carryRiders they would slide ahead. */
    @Override
    public void supportEntities() {
    }

    /** Moves and turns everything resting on the decks along with the ship this tick. */
    private void carryRiders(List<Entity> loose) {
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
        for (Entity e : loose) {
            // resting on a deck where the ship was: its feet at a top face, over that box
            AABB b = e.getBoundingBox();
            AABB feet = new AABB(b.minX, b.minY - 0.2, b.minZ, b.maxX, b.minY + 0.05, b.maxZ).move(dx, dy, dz);
            boolean resting = false;
            for (OBB obb : hull) {
                if (Math.abs(b.minY + dy - WarshipCollision.top(obb)) < 0.2 && OBB.Companion.isColliding(obb, feet)) {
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
        for (VehicleEntity v : this.level().getEntitiesOfClass(VehicleEntity.class, this.getBoundingBox().inflate(6.0),
                v -> v != this && v.isAlive() && hullBlocks(v) && !heldByShip(v))) {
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
    private void tickHullCollisions(List<Entity> loose) {
        Vec3 shipVel = shipStep;
        for (Entity other : loose) {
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
        // not SBW's getClosestPointOBB: it leaves the positive side of every axis unbounded
        Vector3d[] axes = {new Vector3d(), new Vector3d(), new Vector3d()};
        double best = Double.MAX_VALUE;
        for (OBB obb : this.getOBBs()) {
            obb.getAxesInto(axes);
            Vector3d ext = obb.extents();
            Vector3d to = new Vector3d(p.x, p.y, p.z).sub(obb.center);
            double x = Math.max(0, Math.abs(to.dot(axes[0])) - ext.x);
            double y = Math.max(0, Math.abs(to.dot(axes[1])) - ext.y);
            double z = Math.max(0, Math.abs(to.dot(axes[2])) - ext.z);
            best = Math.min(best, x * x + y * y + z * z);
        }
        return Math.sqrt(best);
    }

    /**
     * The segment from ``from`` along ``dir`` for ``length`` blocks stays clear of the ship's own
     * hull boxes (a gun may not fire into its own ship).
     */
    public boolean clearOfHull(Vec3 from, Vec3 dir, double length) {
        Vector3d[] axes = {new Vector3d(), new Vector3d(), new Vector3d()};
        for (OBB obb : this.getOBBs()) {
            obb.getAxesInto(axes);
            Vector3d ext = obb.extents();
            double[] e = {ext.x, ext.y, ext.z};
            double t0 = 0, t1 = length;
            boolean hit = true;
            for (int k = 0; k < 3 && hit; k++) {
                Vector3d a = axes[k];
                double o = (from.x - obb.center.x) * a.x + (from.y - obb.center.y) * a.y + (from.z - obb.center.z) * a.z;
                double v = dir.x * a.x + dir.y * a.y + dir.z * a.z;
                if (Math.abs(v) < 1e-9) {
                    if (Math.abs(o) > e[k]) hit = false;
                    continue;
                }
                double ta = (-e[k] - o) / v, tb = (e[k] - o) / v;
                t0 = Math.max(t0, Math.min(ta, tb));
                t1 = Math.min(t1, Math.max(ta, tb));
                if (t0 > t1) hit = false;
            }
            if (hit) return false;
        }
        return true;
    }

    @Override
    public void remove(RemovalReason reason) {
        WarshipCollision.untrack(this);
        super.remove(reason);
    }
}
