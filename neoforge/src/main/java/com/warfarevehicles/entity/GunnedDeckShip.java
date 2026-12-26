package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.projectile.FlareDecoyEntity;
import com.atsuishio.superbwarfare.init.ModSounds;
import com.warfarevehicles.client.fx.WeaponFx;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;
import org.joml.Vector3f;

import java.util.UUID;

/**
 * A flight-deck ship whose mounts and missiles are aimed with each seat's crosshair: what the
 * Independence class and the Gerald R. Ford share. Also the SRBOC decoys on the flare key, and the
 * muzzle blast every client sees.
 */
public abstract class GunnedDeckShip extends FlightDeckShip {

    /** Most seats that aim something on any of these ships (see wantsAim). */
    private static final int MAX_AIMING = 8;

    /** Seats 0 .. n-1 aim something: the helm and the gunners. */
    protected abstract int aimingSeats();

    /** Mount ``i`` (or the number passed to onGunLaid) is a missile launcher, not a gun. */
    protected abstract boolean isMissile(int i);

    /** Muzzle blast of gun mount ``i``. */
    protected abstract float blast(int i);

    /** ``living`` may not fire ``weapon`` at this target now (and has been told why). */
    protected abstract boolean refuse(@Nullable LivingEntity living, @Nullable String weapon, @Nullable UUID uuid, @Nullable Vec3 targetPos);

    /** The seat with the missile sight. */
    protected int missileSeat() {
        return SEAT_DRIVER;
    }

    // ── Synced state ────────────────────────────────────────────────────────
    @SuppressWarnings("unchecked")
    private static final EntityDataAccessor<Vector3f>[] AIM = new EntityDataAccessor[MAX_AIMING];
    /** The last shot: (sequence << 5) | the number given to onGunLaid (0 .. 31). */
    private static final EntityDataAccessor<Integer> FIRED;

    static {
        for (int i = 0; i < MAX_AIMING; i++) AIM[i] = SynchedEntityData.defineId(GunnedDeckShip.class, EntityDataSerializers.VECTOR3);
        FIRED = SynchedEntityData.defineId(GunnedDeckShip.class, EntityDataSerializers.INT);
    }

    protected GunnedDeckShip(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        for (EntityDataAccessor<Vector3f> aim : AIM) builder.define(aim, new Vector3f());
        builder.define(FIRED, 0);
    }

    // ── Aiming and firing ───────────────────────────────────────────────────

    @Override
    public boolean wantsAim(int seat) {
        return seat >= 0 && seat < aimingSeats();
    }

    @Override
    public void setSeatAim(int seat, Vec3 aim) {
        if (!wantsAim(seat)) return;
        // relative to the ship, so float precision holds anywhere in the world
        this.entityData.set(AIM[seat], aim.subtract(this.position()).toVector3f());
    }

    @Nullable
    @Override
    protected Vec3 aimPoint(int seat) {
        if (!wantsAim(seat)) return null;
        Vector3f v = this.entityData.get(AIM[seat]);
        if (v.lengthSquared() < 1e-6f) return null;                // nothing sent yet: along the view
        return this.position().add(v.x, v.y, v.z);
    }

    @Override
    protected boolean laysGuns() {
        return true;
    }

    /** SBW's seeker looks along this for a missile seat: the crosshair, not the launcher still turning to it. */
    @Override
    public Vec3 getShootVec(@Nullable Entity entity, float pt) {
        int seat = entity == null ? -1 : this.getSeatIndex(entity);
        int[] laid = seat < 0 ? null : firingBarrel(this.getGunName(seat));
        if (seat == missileSeat() && (laid == null || isMissile(laid[0]))) {
            Vector3f v = this.entityData.get(AIM[seat]);
            Vec3 d = this.position().add(v.x, v.y, v.z).subtract(entity.getEyePosition(pt));
            if (v.lengthSquared() > 1e-6f && d.lengthSqr() > 1e-6) return d.normalize();
        }
        return super.getShootVec(entity, pt);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName, null, targetPos)) return;
        super.vehicleShoot(living, weaponName, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName, uuid, targetPos)) return;
        super.vehicleShoot(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, living == null ? null : this.getGunName(this.getSeatIndex(living)), uuid, targetPos)) return;
        super.vehicleShoot(living, uuid, targetPos);
    }

    // ── Decoys ──────────────────────────────────────────────────────────────

    /** The SRBOC launchers (metres: station, height, half-breadth); a salvo goes up and outboard. */
    protected abstract double[][] decoyTubes();

    /** The flare key: a salvo from every SRBOC launcher. */
    @Override
    public void releaseDecoy() {
        if (!this.decoyInputDown()) return;
        this.setDecoyInputDown(false);
        if (this.getDecoyCount() <= 0) return;
        Matrix4d t = this.getTransformFromString("Vehicle", 1f);
        for (double[] tube : decoyTubes()) {
            for (int k = 0; k < 2; k++) {
                Vec3 from = toWorld(t, local(tube[0], tube[1], tube[2]));
                Vec3 dir = toWorld(t, local(tube[0] + (k == 0 ? -0.6 : 0.6), tube[1] + 1.0, tube[2] + Math.signum(tube[2]) * 1.1)).subtract(from);
                FlareDecoyEntity flare = new FlareDecoyEntity(this.level());
                flare.setPos(from.x, from.y, from.z);
                flare.decoyShoot(this, dir, 1.1f, 6f);
                this.level().addFreshEntity(flare);
            }
        }
        this.level().playSound(null, this, ModSounds.DECOY_RELEASE.get(), this.getSoundSource(), 3f, 0.8f);
        this.setDecoyCount(this.getDecoyCount() - 1);
        if (this.getDecoyCount() == 0) this.setDecoyReloadCoolDown(this.getDecoyReloadTime());
    }

    // ── Shots as the clients see them ───────────────────────────────────────

    private int shots, lastMount;

    /** (Client) mount ``i`` has just fired. */
    protected void shotSeen(int i) {
    }

    @Override
    protected void onGunLaid(int mount, int barrel) {
        shots++;
        this.entityData.set(FIRED, (shots & 0xFFFFFFF) << 5 | mount);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (!FIRED.equals(key) || !this.level().isClientSide() || this.tickCount == 0) return;
        int v = this.entityData.get(FIRED);
        if (v == 0) return;
        lastMount = v & 31;
        shotSeen(lastMount);
        if (!isMissile(lastMount)) WeaponFx.gunBlast(muzzle(lastMount, 0, 1f), barrelDirection(lastMount, 1f), blast(lastMount));
    }
}
