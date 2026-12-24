package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.tools.OBB;
import com.warfarevehicles.client.fx.WeaponFx;
import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A missile from a vertical launch cell (or a canister, see launchHeading). The booster lights in the cell and lifts it out, it tips
 * over toward its target, and flies the way its type does:
 * <ul>
 *   <li>{@link Path#INTERCEPT}: a collision course (proportional navigation) onto an aircraft or
 *       missile, coasting and losing speed once the motor has burnt out, proximity fuze;</li>
 *   <li>{@link Path#CRUISE}: drops its booster and flies low on a turbofan, following the ground
 *       or skimming the sea, then dives on the target;</li>
 *   <li>{@link Path#GLIDE}: boosted high and fast, then a steep glide down onto the target.</li>
 * </ul>
 */
public abstract class VlsMissileEntity extends GuidedMissileEntity {

    public enum Path { INTERCEPT, CRUISE, GLIDE }

    /** Flight tuning of one missile type (blocks, ticks, degrees). */
    public record Flight(
            Path path,
            double climbHeight,    // climbed before tipping over
            double tiltDeg,        // lean toward the target reached during the climb
            int boostTicks,        // motor / booster burn
            double accel,          // speed gained per tick while it burns
            double maxSpeed,       // top speed at burn-out
            double cruiseSpeed,    // held after burn-out by its own engine; 0 = coasts
            double drag,           // fraction of its speed lost per tick coasting
            double turnDeg,        // hardest turn per tick
            double nav,            // navigation constant (3 to 5; higher corrects sooner)
            double proxFuse,       // proximity fuze range (0 = contact only)
            int maxTicks,          // self-destructs after this long
            boolean airOnly) {     // drops a lock on anything standing on the ground
    }

    /** The climb ends after this long even if the height isn't reached. */
    private static final int MAX_CLIMB_TICKS = 90;
    /** The motor takes this long to come up to full thrust. */
    private static final double THRUST_RAMP = 12.0;
    /** Speed rising through the water from a submerged tube: a gas charge throws the capsule up. */
    private static final double UNDERWATER_SPEED = 0.9;
    /** Within this distance (horizontal blocks) a cruise missile leaves its low run and dives. */
    private static final double TERMINAL_RANGE = 30.0;
    private static final double TERMINAL_TURN_DEG = 14.0;

    private boolean climbDone;
    @Nullable
    private Vec3 launchPos;

    protected VlsMissileEntity(EntityType<? extends VlsMissileEntity> type, Level level) {
        super(type, level);
    }

    protected abstract Flight flight();

    /** Direction it leaves its cell in. */
    protected Vec3 launchHeading() {
        return new Vec3(0, 1, 0);
    }

    /** Height a cruise missile keeps over the ground or waves (blocks). */
    protected double cruiseAltitude() {
        return 9.0;
    }

    /** How big the launch cloud and trail are: under 1 for light missiles, over 1 for heavy ones. */
    protected abstract float effectScale();

    /** Speed after tick ``t`` of flight, from ``speed`` before it. */
    private static double nextSpeed(Flight f, int t, double speed) {
        if (t <= f.boostTicks()) return Math.min(f.maxSpeed(), speed + f.accel() * Math.min(1, t / THRUST_RAMP));
        if (f.cruiseSpeed() > 0) return Mth.approach((float) speed, (float) f.cruiseSpeed(), 0.05f);
        return speed * (1 - f.drag());
    }

    /** Distance a missile flying ``f`` from ``launchSpeed`` covers in ``ticks``. */
    public static double reach(Flight f, double launchSpeed, int ticks) {
        double speed = launchSpeed, dist = 0;
        for (int t = 1; t <= ticks; t++) {
            speed = nextSpeed(f, t, speed);
            dist += speed;
        }
        return dist;
    }

    /** Rising from a submerged tube it passes through the water; after that the sea stops it. */
    @Override
    public boolean canPassThroughFluid() {
        return !climbDone;
    }

    @Override
    protected void fly() {
        Flight f = flight();
        Vec3 pos = this.position();
        if (launchPos == null) {                                    // leaves the cell
            launchPos = pos;
            speed = Math.max(this.getDeltaMovement().length(), 0.1);
            this.setDeltaMovement(launchHeading().scale(speed));
            if (!this.isInWater()) ignitionSound(6f, 0.9f);
        }
        Vec3 heading = Steering.dir(this.getDeltaMovement());
        if (!climbDone && this.isInWater()) {                       // still under the sea: motor not lit yet
            launchPos = pos;
            flightTicks = 0;
            speed = UNDERWATER_SPEED;
            this.setDeltaMovement(0, speed, 0);
            return;
        }
        if (flightTicks == 1 && pos.y > launchPos.y) ignitionSound(6f, 0.9f);   // broke the surface
        if (flightTicks > f.maxTicks()) {
            detonate();
            return;
        }
        speed = nextSpeed(f, flightTicks, speed);
        if (f.drag() > 0 && speed < 0.8 && flightTicks > f.boostTicks()) {      // out of energy
            detonate();
            return;
        }
        Entity target = target();
        if (target != null && f.airOnly() && target.onGround()) target = null;
        Vec3 aim = target != null ? hitPoint(target) : aimedAt();

        if (!climbDone) {
            double left = aim == null ? 1e9 : aim.distanceTo(pos);
            climbDone = pos.y - launchPos.y >= f.climbHeight() || flightTicks >= MAX_CLIMB_TICKS || left < f.climbHeight();
            if (aim != null && f.tiltDeg() > 0) {                   // lean toward the target while climbing
                Vec3 flat = new Vec3(aim.x - pos.x, 0, aim.z - pos.z);
                if (flat.lengthSqr() > 1e-4) {
                    double t = Math.toRadians(f.tiltDeg());
                    heading = Steering.turnToward(heading,
                            new Vec3(0, Math.cos(t), 0).add(flat.normalize().scale(Math.sin(t))), 1.2);
                }
            }
            this.setDeltaMovement(heading.scale(speed));
            return;
        }
        if (target != null && f.proxFuse() > 0 && proximityFuze(target, f.proxFuse())) return;
        if (aim != null) {
            double dist = aim.distanceTo(pos);
            if (target == null && dist <= speed + 1.0) {            // the aimed point is reached
                this.setPos(aim);
                detonate();
                return;
            }
            boolean ownShip = target != null && target == parentShip() || crossesParent(aim);
            if (!ownShip) {
                heading = switch (f.path()) {
                    case INTERCEPT -> Steering.proNav(pos, heading, speed, aim, targetVelocity(), f.nav(), f.turnDeg());
                    case CRUISE -> cruise(f, pos, heading, aim);
                    case GLIDE -> glide(f, pos, heading, aim);
                };
            }
        }
        if (crossesParent(pos.add(heading.scale(Math.max(speed * 4, 8))))) {
            // about to fly into its own ship: pull up and off the hull at its turn rate
            heading = Steering.turnToward(heading, Steering.dir(new Vec3(heading.x * 0.3, 1.0, heading.z * 0.3)),
                    Math.max(f.turnDeg(), TERMINAL_TURN_DEG));
        }
        this.setDeltaMovement(heading.scale(speed));
    }

    /** Dive on ``aim``; close in, slows so what is left of the turn fits in the distance left. */
    private Vec3 dive(Flight f, Vec3 pos, Vec3 heading, Vec3 aim) {
        Vec3 lead = aim.add(targetVelocity().scale(aim.distanceTo(pos) / Math.max(speed, 0.1)));
        Vec3 want = Steering.dir(lead.subtract(pos));
        double off = Steering.angleDeg(heading, want), dist = lead.distanceTo(pos);
        double turn = Math.max(f.turnDeg(), TERMINAL_TURN_DEG);
        if (off > turn) speed = Math.min(speed, Math.max(0.8, 0.6 * dist * turn / off));
        return Steering.turnToward(heading, want, turn);
    }

    /** Low run: level flight a little above the highest ground ahead (lower over the sea), then the dive. */
    private Vec3 cruise(Flight f, Vec3 pos, Vec3 heading, Vec3 aim) {
        Vec3 flat = new Vec3(aim.x - pos.x, 0, aim.z - pos.z);
        double range = flat.length();
        if (range < TERMINAL_RANGE) return dive(f, pos, heading, aim);
        Vec3 along = flat.scale(1 / range);
        double top = -1e9;
        for (int ahead = 0; ahead <= 56; ahead += 8) top = Math.max(top, groundHeight(pos.add(along.scale(ahead))));
        double cruiseY = top < -1e8 ? pos.y : top + cruiseAltitude();
        double climb = Mth.clamp((cruiseY - pos.y) / 26.0, -0.30, 0.75);
        return Steering.turnToward(heading, Steering.dir(new Vec3(along.x, climb, along.z)), f.turnDeg());
    }

    /** Highest block or water at ``p``, or very low where the chunk isn't loaded. */
    private double groundHeight(Vec3 p) {
        int x = Mth.floor(p.x), z = Mth.floor(p.z);
        return this.level().hasChunk(x >> 4, z >> 4) ? this.level().getHeight(Heightmap.Types.MOTION_BLOCKING, x, z) : -1e9;
    }

    /** Lofted: steers for a point high over the target that sinks onto it as the range closes. */
    private Vec3 glide(Flight f, Vec3 pos, Vec3 heading, Vec3 aim) {
        double range = Math.hypot(aim.x - pos.x, aim.z - pos.z);
        double loft = Mth.clamp((range - 45) * 0.6, 0, 170);
        if (loft <= 0) return dive(f, pos, heading, aim);
        return Steering.turnToward(heading, Steering.dir(aim.add(0, loft, 0).subtract(pos)), f.turnDeg());
    }

    /** Flying straight at ``aim`` would run into the hull of the ship that launched it. */
    private boolean crossesParent(Vec3 aim) {
        WarshipEntity ship = parentShip();
        if (ship == null || !ship.getBoundingBox().inflate(2).intersects(new AABB(this.position(), aim))) return false;
        for (OBB obb : ship.getOBBs()) {
            if (obb.contains(this.position())) return false;                // still leaving its cell
            if (OBB.Companion.rayIntersect(obb, this.position(), aim) != null) return true;
        }
        return false;
    }

    // ── Client ──────────────────────────────────────────────────────────────

    /** Ticks out of the water (client). */
    private int seenTicks;
    @Nullable
    private Vec3 cell;

    @Override
    protected boolean motorLit() {
        return seenTicks > 0 && seenTicks <= flight().boostTicks();
    }

    @Override
    protected void flightEffects() {
        if (this.isInWater()) {
            seenTicks = 0;
            cell = null;
            WeaponFx.capsuleRising(this);
            return;
        }
        if (cell == null) cell = this.position();
        seenTicks++;
        Flight f = flight();
        float k = effectScale();
        if (seenTicks <= 14 + (int) (10 * k)) WeaponFx.launchCloud(this.level(), cell, k, seenTicks);
        if (seenTicks <= f.boostTicks()) {
            WeaponFx.motorTrail(this, k, Math.min(1f, seenTicks / 6f));
        } else if (seenTicks == f.boostTicks() + 1) {
            WeaponFx.separation(this, k);
        } else if (f.path() == Path.CRUISE) {
            WeaponFx.turbofan(this);
        } else {
            WeaponFx.coast(this, k, speedNow() > 6);
        }
    }

    private double speedNow() {
        return Math.sqrt(this.distanceToSqr(this.xo, this.yo, this.zo));
    }
}
