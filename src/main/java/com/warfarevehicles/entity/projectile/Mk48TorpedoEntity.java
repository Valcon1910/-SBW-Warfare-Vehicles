package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.client.fx.WeaponFx;
import com.warfarevehicles.entity.VirginiaEntity;
import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Mk 48 ADCAP heavyweight torpedo. It swims out of the tube, runs quietly toward its target (or
 * the point the helm aimed at) and goes to attack speed when close. Without a target it circles
 * where it was sent and listens ahead: the first ship, boat or submarine it hears it attacks. It
 * keeps under the surface, passes beneath a ship's keel and goes off there; if it misses it turns
 * round and tries again until its fuel is gone, then sinks. Only things afloat are ever attacked,
 * and never the boat that fired it.
 */
public class Mk48TorpedoEntity extends GuidedMissileEntity {

    /** What differs between torpedo types (blocks, ticks, degrees). */
    protected record Run(double transit, double attack, double turnDeg, double sonarRange, int fuelTicks) {
    }

    /** 55 knots flat out at 1:1.5 is 0.95 blocks a tick; it runs in quieter. */
    private static final Run MK48 = new Run(0.72, 0.98, 4.0, 60, 1150);

    private static final double LAUNCH_SPEED = 0.3, ACCEL = 0.02;
    /** Ticks it runs straight out of the tube before it steers. */
    private static final int STRAIGHT_TICKS = 12;
    /** Change of depth angle per tick (degrees). */
    private static final double DIVE_DEG = 2.5;
    /** It keeps at least this far below the surface (blocks), so it never broaches. */
    private static final double MIN_DEPTH = 1.6;
    /** It keeps this far off the bottom (blocks). */
    private static final double FLOOR_CLEARANCE = 2.0;
    /** The warhead goes off this close to the target's hull (blocks). */
    private static final double FUZE = 2.5;
    /** It hears targets up to this far off its nose (degrees)... */
    private static final double SONAR_HALF_ANGLE = 70;
    /** ...and listens this often. */
    private static final int PING_TICKS = 10;

    protected double surfaceY = Double.NaN;
    private int fuelLeft = -1;
    private boolean searching;

    public Mk48TorpedoEntity(EntityType<? extends Mk48TorpedoEntity> type, Level level) {
        super(type, level);
    }

    protected Run run() {
        return MK48;
    }

    @Override
    protected void fly() {
        Vec3 vel = this.getDeltaMovement(), pos = this.position();
        Run run = run();
        if (!this.isInWater()) {                                    // in the air it just falls
            this.setDeltaMovement(vel.x * 0.98, vel.y - 0.05, vel.z * 0.98);
            return;
        }
        if (fuelLeft < 0) {                                         // it entered the water
            fuelLeft = run.fuelTicks();
            speed = LAUNCH_SPEED;
            flightTicks = 1;
            Entity locked = target();
            if (locked != null && !attackable(locked)) {            // locked on something not afloat
                this.setTargetUUID("none");
                this.setTargetPos(null);
            }
        }
        if (fuelLeft > 0) fuelLeft--;
        if (fuelLeft == 0) {                                      // out of fuel: it stops and sinks
            speed *= 0.95;
            this.setDeltaMovement(vel.x * 0.95, Math.max(vel.y - 0.01, -0.25), vel.z * 0.95);
            return;
        }
        Vec3 heading = vel.lengthSqr() < 1e-8 ? Vec3.directionFromRotation(this.getXRot(), this.getYRot()) : vel.normalize();
        if (flightTicks % 5 == 1 || Double.isNaN(surfaceY)) surfaceY = waterSurface(pos);

        Entity target = target();
        if (target != null && !attackable(target)) target = null;
        if (target != null && proximityFuze(target, FUZE)) return;
        Vec3 aim = target != null ? underKeel(target) : aimedAt();
        if (target == null) {
            boolean arrived = aim == null || Math.hypot(aim.x - pos.x, aim.z - pos.z) < 8;
            searching |= arrived && flightTicks > 60;
            if (flightTicks > 40 && flightTicks % PING_TICKS == 0) listen(heading);
        }
        boolean attacking = target != null && aim.distanceTo(pos) < run.sonarRange();
        double full = attacking ? run.attack() : run.transit();
        speed = speed < full ? Math.min(full, speed + ACCEL) : Math.max(full, speed - ACCEL);

        if (flightTicks > STRAIGHT_TICKS) {
            double yaw = Math.atan2(heading.z, heading.x), pitch = Math.asin(Mth.clamp(heading.y, -1, 1));
            double turn = run.turnDeg(), wantY = pos.y, flat = 12;
            if (searching && target == null) {                      // circling search
                yaw += Math.toRadians(turn * 0.45);
                wantY = searchDepth(pos, aim);
            } else if (aim != null) {
                // lead a moving ship, so it doesn't end up in a stern chase
                double t = aim.distanceTo(pos) / speed;
                Vec3 meet = aim.add(targetVelocity().scale(Math.min(t, 80)));
                double want = Math.toDegrees(Math.atan2(meet.z - pos.z, meet.x - pos.x) - yaw);
                yaw += Math.toRadians(Mth.clamp(Mth.wrapDegrees(want), -turn, turn));
                wantY = aim.y;
                flat = Math.max(4, Math.hypot(meet.x - pos.x, meet.z - pos.z));
            }
            if (!Double.isNaN(surfaceY)) wantY = Math.min(wantY, surfaceY - MIN_DEPTH);
            double floor = floorBelow(pos) + FLOOR_CLEARANCE;
            if (wantY < floor) {
                wantY = floor;
                flat = 6;                                           // pull up smartly
            }
            double wantPitch = Mth.clamp(Math.atan2(wantY - pos.y, Math.min(flat, 30)), -0.7, 0.7);
            double step = Math.toRadians(pos.y < floor + 2 && wantPitch > pitch ? 3 * DIVE_DEG : DIVE_DEG);
            pitch += Mth.clamp(wantPitch - pitch, -step, step);
            heading = new Vec3(Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch), Math.sin(yaw) * Math.cos(pitch));
        }
        this.setDeltaMovement(heading.scale(speed));
    }

    /** Depth (y) to make for while it circles and listens. */
    protected double searchDepth(Vec3 pos, @org.jetbrains.annotations.Nullable Vec3 aim) {
        return aim != null ? aim.y : pos.y;
    }

    /** Highest ground under and ahead of it, as far as it needs to pull up (very low if it is far down). */
    protected double floorBelow(Vec3 pos) {
        Vec3 v = this.getDeltaMovement();
        double top = -1e9, flat = Math.max(0.1, Math.hypot(v.x, v.z));
        for (int ahead = 0; ahead <= 16; ahead += 4) {
            var p = net.minecraft.core.BlockPos.containing(pos.x + v.x / flat * ahead, pos.y + 8, pos.z + v.z / flat * ahead);
            for (int i = 0; i < 20 && p.getY() >= top; i++, p = p.below()) {
                if (!this.level().getBlockState(p).getCollisionShape(this.level(), p).isEmpty()) {
                    top = p.getY() + 1;
                    break;
                }
            }
        }
        return top;
    }

    /** Where to run at ``target``: under a ship's keel, at a submarine's hull, or a boat's middle. */
    private static Vec3 underKeel(Entity target) {
        if (target instanceof VirginiaEntity) return target.position().add(0, -2.2, 0);
        if (target instanceof WarshipEntity) return new Vec3(target.getX(), target.getBoundingBox().minY - 0.8, target.getZ());
        return target.position();
    }

    /** Ships, boats and submarines, except the one it came from. */
    private boolean attackable(Entity e) {
        if (e == parentShip() || !(e instanceof VehicleEntity v) || v.isWreck()) return false;
        return e instanceof WarshipEntity || v.getVehicleType() == VehicleType.BOAT;
    }

    /** Listens ahead and locks on to the nearest thing afloat it hears. */
    private void listen(Vec3 heading) {
        double range = run().sonarRange();
        Entity best = null;
        double least = range;
        for (VehicleEntity v : this.level().getEntitiesOfClass(VehicleEntity.class, this.getBoundingBox().inflate(range), this::attackable)) {
            if (!v.isInWater()) continue;
            double d = v instanceof WarshipEntity w ? w.distanceToHull(this.position()) : this.distanceTo(v);
            Vec3 to = Steering.dir(v.position().subtract(this.position()));
            if (d < least && (d < 12 || Steering.angleDeg(heading, to) < SONAR_HALF_ANGLE)) {
                least = d;
                best = v;
            }
        }
        if (best == null) return;
        this.setTargetUUID(best.getStringUUID());
        searching = false;
    }

    /** Spent or not yet armed, it doesn't go off on what it runs into. */
    @Override
    public void onHit(HitResult result) {
        if (fuelLeft == 0 || fuelLeft < 0 && result instanceof BlockHitResult) {
            this.discard();
            return;
        }
        super.onHit(result);
    }

    /** Flares mean nothing under water. */
    @Override
    public void distractedByDecoy() {
    }

    /** It swims through water instead of striking the surface. */
    @Override
    public boolean canPassThroughFluid() {
        return true;
    }

    @Override
    protected boolean motorLit() {
        return false;
    }

    @Override
    protected void flightEffects() {
        WeaponFx.torpedoWake(this);
    }

    @Override
    public SoundEvent getSound() {
        return SoundEvents.BUBBLE_COLUMN_WHIRLPOOL_AMBIENT;
    }

    @Override
    public float getVolume() {
        return 0.8f;
    }
}
