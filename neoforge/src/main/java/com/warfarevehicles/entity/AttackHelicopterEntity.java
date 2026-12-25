package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;

import java.util.List;

/**
 * Two-seat attack helicopter: the pilot behind has the missiles and rockets, the gunner in front
 * the chin gun and its sight. The model stands nose-up on its wheels and levels out as it lifts off;
 * the canopy doors stand open while it is parked with the engine off.
 */
public abstract class AttackHelicopterEntity extends VehicleEntity implements PilotSystem {

    public static final int SEAT_PILOT = 0, SEAT_GUNNER = 1;
    public static final String WEAPON_HELLFIRE = "Hellfire", WEAPON_GUN = "Cannon";
    public static final int HELLFIRES = 8;

    /** The chin gun is firing (its barrels turn). */
    private static final EntityDataAccessor<Boolean> GUN_FIRING =
            SynchedEntityData.defineId(AttackHelicopterEntity.class, EntityDataSerializers.BOOLEAN);

    /** Ticks it has to sit still on the ground before the engine shuts down. */
    private static final int LANDED_TICKS = 20;
    /** The engine counts as off below this power. */
    private static final float ENGINE_OFF = 0.002f;
    /** How far down the ground is looked for (blocks). */
    protected static final double PROBE = 7;
    private static final int GUN_HOLD = 5;

    private int landedTicks, gunFired;
    private double heightAboveGround;
    /** Standing on something that isn't blocks: a ship. */
    private boolean onDeck;

    /** A moving part's position (0 to 1), worked out on each side from state both have. */
    protected static final class Part {
        private float now, before;

        Part(float at) {
            now = before = at;
        }

        void toward(float target, float step) {
            before = now;
            now = Mth.approach(now, target, step);
        }

        float at(float pt) {
            return Mth.lerp(pt, before, now);
        }

        float now() {
            return now;
        }
    }

    /** Nose-up on its wheels (1) or level (0), canopy doors open, airspeed (1 = cruise). */
    private final Part stance = new Part(1), doors = new Part(0), airspeed = new Part(0);
    private float barrels, barrelsO, barrelSpeed;

    protected AttackHelicopterEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(GUN_FIRING, false);
    }

    /** How far nose-up it stands on its wheels (degrees), and where its main wheels are (z of the model). */
    protected abstract float groundAttitude();

    protected abstract double mainWheels();

    @Override
    public void tick() {
        super.tick();
        probeGround();
        shutDownWhenLanded();
        if (!this.level().isClientSide()) {
            boolean firing = this.tickCount - gunFired < GUN_HOLD && gunFired > 0;
            if (firing != this.entityData.get(GUN_FIRING)) this.entityData.set(GUN_FIRING, firing);
        }
        stance.toward(this.onGround() || heightAboveGround < 0.35 ? 1 : 0, 0.06f);
        doors.toward(!this.isWreck() && isLanded() && this.getPower() < ENGINE_OFF ? 1 : 0, 0.05f);
        airspeed.toward(this.onGround() ? 0 : (float) Mth.clamp(this.getDeltaMovement().horizontalDistance() / 0.9, 0, 1), 0.04f);
        barrelSpeed = Mth.approach(barrelSpeed, this.entityData.get(GUN_FIRING) ? 1.1f : 0f, 0.15f);
        barrelsO = barrels;
        barrels += barrelSpeed;
    }

    private void probeGround() {
        Vec3 from = this.position().add(0, 0.2, 0);
        HitResult hit = this.level().clip(new ClipContext(from, from.add(0, -PROBE, 0), ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, this));
        double overBlocks = hit.getType() == HitResult.Type.MISS ? PROBE : Math.max(0, this.getY() - hit.getLocation().y);
        onDeck = this.onGround() && overBlocks > 1.5;
        heightAboveGround = this.onGround() ? 0 : overBlocks;
    }

    /** SBW tilts vehicles to the blocks under their wheels. A ship's deck has none: stand level on it. */
    @Override
    public void terrainCompact(List<Vec3> wheels) {
        if (!onDeck) {
            super.terrainCompact(wheels);
            return;
        }
        this.setXRot(Mth.approach(this.getXRot(), 0, 1));
        this.setZRot(Mth.approach(this.getRoll(), 0, 1));
    }

    public double heightAboveGround() {
        return heightAboveGround;
    }

    /** On the ground and still for a second. */
    public boolean isLanded() {
        return landedTicks > LANDED_TICKS;
    }

    /** Landed, the engine winds down and the rotors stop; pulling the collective starts it again as usual. */
    private void shutDownWhenLanded() {
        boolean landed = this.onGround() && this.getDeltaMovement().horizontalDistance() < 0.05 && !this.forwardInputDown();
        landedTicks = landed ? landedTicks + 1 : 0;
        if (!isLanded()) return;
        this.setPower(this.getPower() * 0.99f);
        if (this.getPower() < 0.0005f) {
            this.setPower(0f);
            this.setEngineStart(false);
            this.setEngineStartOver(false);
        }
    }

    @Override
    public void afterShoot(@Nullable GunData gunData, Vec3 shootVec) {
        super.afterShoot(gunData, shootVec);
        if (gunData != null && gunData == this.getGunData(WEAPON_GUN)) gunFired = this.tickCount;
    }

    /** Seats, cameras, muzzles and hit boxes lean with the model while it stands on its wheels. */
    @Override
    public Matrix4d getVehicleTransform(float pt) {
        Matrix4d t = super.getVehicleTransform(pt);
        if (stance == null) return t;                          // SBW calls this from its own constructor
        float up = stance.at(pt) * groundAttitude();
        if (up == 0) return t;
        return t.translate(0, 0, mainWheels()).rotateX(-Math.toRadians(up)).translate(0, 0, -mainWheels());
    }

    /** Something the radar scope shows besides what every aircraft's does. */
    public boolean radarSeesGround() {
        return false;
    }

    @Nullable
    protected String weaponOf(@Nullable Entity e) {
        return e == null ? null : this.getGunName(this.getSeatIndex(e));
    }

    // ── For the renderer ────────────────────────────────────────────────────

    /** Nose-up lean of the model (degrees). */
    public float lean(float pt) {
        return stance.at(pt) * groundAttitude();
    }

    public float doors(float pt) {
        return doors.at(pt);
    }

    public float airspeed(float pt) {
        return airspeed.at(pt);
    }

    public boolean gunFiring() {
        return this.entityData.get(GUN_FIRING);
    }

    public float barrels(float pt) {
        return Mth.lerp(pt, barrelsO, barrels);
    }
}
