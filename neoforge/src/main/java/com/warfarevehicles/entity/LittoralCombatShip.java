package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.projectile.FlareDecoyEntity;
import com.atsuishio.superbwarfare.init.ModSounds;
import com.atsuishio.superbwarfare.tools.OBB;
import com.warfarevehicles.client.fx.WeaponFx;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;
import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * An Independence-class littoral combat ship, whichever mission module it carries (the subclasses
 * add the weapons: {@link IndependenceEntity}, {@link IndependenceStrikeEntity}). Models, hitboxes
 * and seats come from tools/independence. FlightDeckShip gives it the helipad, docking and radar;
 * this class adds:
 * <ul>
 *   <li>its handling, wake and waterjets;</li>
 *   <li>mounts and missiles aimed with each seat's crosshair;</li>
 *   <li>SRBOC decoys on the flare key;</li>
 *   <li>the hangar doors and the side ramp: open, the hangar and the mission bay are real rooms
 *       to walk and drive into.</li>
 * </ul>
 */
public abstract class LittoralCombatShip extends FlightDeckShip {

    /** Most seats that aim something on any of these ships (see aimingSeats). */
    private static final int MAX_AIMING = 6;

    /** Seats 0 .. n-1 aim something: the helm and the gunners. */
    protected abstract int aimingSeats();

    /** Mount ``i`` (or the number passed to onGunLaid) is a missile launcher, not a gun. */
    protected abstract boolean isMissile(int i);

    /** Muzzle blast of gun mount ``i``. */
    protected abstract float blast(int i);

    /** ``living`` may not fire ``weapon`` at this target now (and has been told why). */
    protected abstract boolean refuse(@Nullable LivingEntity living, @Nullable String weapon, @Nullable UUID uuid, @Nullable Vec3 targetPos);

    // ── Synced state ────────────────────────────────────────────────────────
    @SuppressWarnings("unchecked")
    private static final EntityDataAccessor<Vector3f>[] AIM = new EntityDataAccessor[MAX_AIMING];
    /** The last shot: (sequence << 3) | the number given to onGunLaid (0 .. 7). */
    private static final EntityDataAccessor<Integer> FIRED;
    private static final EntityDataAccessor<Boolean> HANGAR_OPEN, RAMP_DOWN;

    static {
        for (int i = 0; i < MAX_AIMING; i++) AIM[i] = SynchedEntityData.defineId(LittoralCombatShip.class, EntityDataSerializers.VECTOR3);
        FIRED = SynchedEntityData.defineId(LittoralCombatShip.class, EntityDataSerializers.INT);
        HANGAR_OPEN = SynchedEntityData.defineId(LittoralCombatShip.class, EntityDataSerializers.BOOLEAN);
        RAMP_DOWN = SynchedEntityData.defineId(LittoralCombatShip.class, EntityDataSerializers.BOOLEAN);
    }

    protected LittoralCombatShip(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        for (EntityDataAccessor<Vector3f> aim : AIM) builder.define(aim, new Vector3f());
        builder.define(FIRED, 0);
        builder.define(HANGAR_OPEN, false);
        builder.define(RAMP_DOWN, false);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("HangarOpen", this.entityData.get(HANGAR_OPEN));
        tag.putBoolean("RampDown", this.entityData.get(RAMP_DOWN));
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.entityData.set(HANGAR_OPEN, tag.getBoolean("HangarOpen"));
        this.entityData.set(RAMP_DOWN, tag.getBoolean("RampDown"));
    }

    // ── Ship ────────────────────────────────────────────────────────────────

    /**
     * 44 knots on four waterjets: the fastest warship here (the Zumwalt's 31 kn = 0.8 b/t). Light and
     * slim, it picks up speed quickly, and the steerable jets still turn it with little way on.
     */
    private static final Handling HANDLING = new Handling(1.13, 0.3, 0.0030, 0.0016, 0.0035,
            0.016f, 0.02f, 0.50f, 0.03f, 0.2, 0.35, 90);
    /** 128.4 m x 31.6 m, 4.3 m draught, mast 34 m up (1.5 m per block). */
    private static final Hull HULL = new Hull(43.5, 11.0, 3.0, 24.0);
    /** The landing circle, d = 101 m. */
    private static final Vec3 PAD = new Vec3(0, 8.0, -24.533);

    @Override
    protected Hull hull() {
        return HULL;
    }

    @Override
    protected Handling handling() {
        return HANDLING;
    }

    @Override
    protected double midship() {
        return 128.4 / 2;
    }

    @Override
    protected Vec3 pad() {
        return PAD;
    }

    @Override
    public String dockName() {
        return "INDEPENDENCE";
    }

    @Override
    public ResourceLocation getVehicleItemIcon() {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    // ── Tick ────────────────────────────────────────────────────────────────

    @Override
    public void tick() {
        hangarO = hangar;
        rampO = ramp;
        hangar = Mth.approach(hangar, this.entityData.get(HANGAR_OPEN) ? 1f : 0f, 1f / HANGAR_TICKS);
        ramp = Mth.approach(ramp, this.entityData.get(RAMP_DOWN) ? 1f : 0f, 1f / RAMP_TICKS);
        super.tick();
        if (this.level().isClientSide() && this.isInWater() && !this.isWreck()) {
            WeaponFx.shipWake(this, this.getY() + 0.35, 40, 40, 4.5);
            WeaponFx.waterjets(this, this.getY() + 0.35, 41, 3.0);
        }
    }

    @Override
    protected void serverTick() {
        super.serverTick();
        if (this.entityData.get(RAMP_DOWN) && Math.abs(speed) > RAMP_MAX_SPEED) this.entityData.set(RAMP_DOWN, false);
    }

    // ── Doors ───────────────────────────────────────────────────────────────

    private static final float HANGAR_TICKS = 80f, RAMP_TICKS = 80f;
    /** The ramp comes up by itself above this speed (blocks / tick). */
    private static final double RAMP_MAX_SPEED = 0.1;
    private float hangar, hangarO, ramp, rampO;

    @Override
    public void toggleDoor(boolean side) {
        EntityDataAccessor<Boolean> door = side ? RAMP_DOWN : HANGAR_OPEN;
        boolean open = !this.entityData.get(door);
        if (side && open && Math.abs(speed) > RAMP_MAX_SPEED) {
            if (this.getNthEntity(SEAT_DRIVER) instanceof Player p) {
                p.displayClientMessage(Component.translatable("tips.warfare_vehicles.ramp_under_way"), true);
            }
            return;
        }
        this.entityData.set(door, open);
        Vec3 at = toWorld(this.getTransformFromString("Vehicle", 1f), side ? local(97.8, 7, -15) : local(83, 14, 0));
        this.level().playSound(null, at.x, at.y, at.z, SoundEvents.PISTON_CONTRACT, SoundSource.BLOCKS, 3f, 0.5f);
    }

    /** How far the hangar doors are rolled up / the ramp is down (0 .. 1), for rendering. */
    public float getHangar(float pt) {
        return Mth.lerp(pt, hangarO, hangar);
    }

    public float getRamp(float pt) {
        return Mth.lerp(pt, rampO, ramp);
    }

    /** The last boxes in the data file, in this order: the hangar doors, the raised ramp, the lowered ramp's steps. */
    private static final int RAMP_STEPS = 8;
    private List<OBB> solidFrom, solid;
    private boolean solidHangar, solidRamp;

    /** Closed doors are solid; an open one leaves its doorway clear, and the lowered ramp is a flight of low steps. */
    @Override
    public List<OBB> getOBBs() {
        List<OBB> all = super.getOBBs();
        boolean up = hangar > 0.6f, down = ramp > 0.8f;
        if (all != solidFrom || up != solidHangar || down != solidRamp) {
            int steps = all.size() - RAMP_STEPS, doors = steps - 2;
            if (doors < 0) return all;
            List<OBB> out = new ArrayList<>(all.subList(0, doors));
            if (!up) out.add(all.get(doors));
            if (down) out.addAll(all.subList(steps, all.size()));
            else out.add(all.get(doors + 1));
            solidFrom = all;
            solidHangar = up;
            solidRamp = down;
            solid = out;
        }
        return solid;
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

    /** SBW's seeker looks along this for the helm: the crosshair, not the launcher still turning to it. */
    @Override
    public Vec3 getShootVec(@Nullable Entity entity, float pt) {
        if (entity != null && this.getSeatIndex(entity) == SEAT_DRIVER) {
            Vector3f v = this.entityData.get(AIM[SEAT_DRIVER]);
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

    /** SRBOC launchers (metres: station, half-breadth) and the decoys each salvo throws from one. */
    private static final double[][] SRBOC = {{59, 7}, {59, -7}, {61, 7}, {61, -7}};

    /** The flare key: a salvo from the four SRBOC launchers on the deckhouse roof, up and outboard. */
    @Override
    public void releaseDecoy() {
        if (!this.decoyInputDown()) return;
        this.setDecoyInputDown(false);
        if (this.getDecoyCount() <= 0) return;
        Matrix4d t = this.getTransformFromString("Vehicle", 1f);
        for (double[] tube : SRBOC) {
            for (int k = 0; k < 2; k++) {
                Vec3 from = toWorld(t, local(tube[0], 20.2, tube[1]));
                Vec3 dir = toWorld(t, local(tube[0] + (k == 0 ? -0.6 : 0.6), 21.2, tube[1] + Math.signum(tube[1]) * 1.1)).subtract(from);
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

    private static final ResourceLocation KILL_MISSILE = ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/gui/kill/zumwalt_missile.png");
    private static final ResourceLocation KILL_GUN = ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/gui/kill/zumwalt_gun.png");
    private int shots, lastMount;

    @Override
    protected void onGunLaid(int mount, int barrel) {
        shots++;
        this.entityData.set(FIRED, (shots & 0xFFFFFFF) << 3 | mount);
    }

    /** SBW's kill feed shows a vehicle kill with this icon: a missile or a gun, whichever fired last. */
    @Override
    public ResourceLocation getVehicleIcon() {
        return isMissile(lastMount) ? KILL_MISSILE : KILL_GUN;
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (!FIRED.equals(key) || !this.level().isClientSide() || this.tickCount == 0) return;
        int v = this.entityData.get(FIRED);
        if (v == 0) return;
        lastMount = v & 7;
        if (!isMissile(lastMount)) WeaponFx.gunBlast(muzzle(lastMount, 0, 1f), barrelDirection(lastMount, 1f), blast(lastMount));
    }
}
