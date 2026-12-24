package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.entity.projectile.FlareDecoyEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.init.ModSounds;
import com.atsuishio.superbwarfare.network.message.receive.VehicleShootClientMessage;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.atsuishio.superbwarfare.tools.MinecraftUtil;
import com.atsuishio.superbwarfare.tools.OBB;
import com.warfarevehicles.client.fx.WeaponFx;
import com.warfarevehicles.entity.projectile.AirMissileEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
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
 * USS Independence (LCS-2), littoral combat ship. Model, hitboxes, seats and weapons come from
 * tools/independence (build_independence.py / update_data.py). FlightDeckShip gives it the
 * helipad, docking and radar; this class adds:
 * <ul>
 *   <li>the SeaRAM on the hangar roof: fired by the helm at a locked target in the air, and on its
 *       own at missiles coming for the ship (the launcher turns to them first);</li>
 *   <li>the 57 mm Mk 110 and the four .50 calibre guns, laid on their gunners' crosshairs;</li>
 *   <li>SRBOC decoys on the flare key;</li>
 *   <li>the hangar doors and the side ramp: open, the hangar and the mission bay are real rooms
 *       to walk and drive into.</li>
 * </ul>
 */
public class IndependenceEntity extends FlightDeckShip {

    public static final int SEAT_GUN = 1, SEAT_M2_FIRST = 2, SEAT_SPAWNER = 6, SEAT_AUTOMOUNT = 7;
    /** Seats that aim something: the helm (SeaRAM), the 57 mm and the four .50s. */
    private static final int AIMING_SEATS = 6;

    public static final String WEAPON_SEARAM = "SeaRam";
    public static final String WEAPON_GUN = "Mk110";

    // ── Mounts (positions from build_independence.py, metres) ───────────────
    private static final double[] ONE_BARREL = {0.0};
    /** The launcher's 11 cells: metres to the left of its axis and above it. */
    private static final double[] CELL_LEFT = {-0.45, -0.15, 0.15, 0.45, -0.3, 0, 0.3, -0.45, -0.15, 0.15, 0.45};
    private static final double[] CELL_UP = {0.3, 0.3, 0.3, 0.3, 0, 0, 0, -0.3, -0.3, -0.3, -0.3};
    /** The SeaRAM's place in MOUNTS. */
    private static final int SEARAM = 0;
    public static final Mount[] MOUNTS = {
            new Mount(WEAPON_SEARAM, SEAT_DRIVER, 77.6, 20.0, 0, 0.5, 1.35, 1.35, CELL_LEFT, 9f, 7f, 180f, 180f, -10f, 80f, 0, 0, -1, "move_searam", "move_searamLauncher"),
            new Mount(WEAPON_GUN, SEAT_GUN, 23.2, 11.5, 0, 0.6, 1.05, 4.6, ONE_BARREL, 2.9f, 2.2f, 0f, 150f, -10f, 77f, 18, 0.05, -1, "move_gunTurret", "move_gunBarrel"),
            m2("FwdL", 0, 56.8, 11.7, 11.2, -90f),
            m2("FwdR", 1, 56.8, 11.7, -11.2, 90f),
            m2("AftL", 2, 74.8, 18.8, 7.7, -90f),
            m2("AftR", 3, 74.8, 18.8, -7.7, 90f),
    };

    private static Mount m2(String place, int n, double d, double deck, double w, float rest) {
        return new Mount("M2" + place, SEAT_M2_FIRST + n, d, deck + 0.95, w, 0, 0.25, 1.35, ONE_BARREL, 12f, 10f,
                rest, 110f, -35f, 70f, 0, 0, -1, "move_m2" + place, "move_m2Gun" + place);
    }

    // ── Synced state ────────────────────────────────────────────────────────
    @SuppressWarnings("unchecked")
    private static final EntityDataAccessor<Vector3f>[] AIM = new EntityDataAccessor[AIMING_SEATS];
    /** The last shot: (sequence << 3) | mount. */
    private static final EntityDataAccessor<Integer> FIRED;
    private static final EntityDataAccessor<Boolean> HANGAR_OPEN, RAMP_DOWN;
    /** Entity id of the missile the SeaRAM is turning to on its own, or -1. */
    private static final EntityDataAccessor<Integer> TRACKED;

    static {
        for (int i = 0; i < AIMING_SEATS; i++) AIM[i] = SynchedEntityData.defineId(IndependenceEntity.class, EntityDataSerializers.VECTOR3);
        FIRED = SynchedEntityData.defineId(IndependenceEntity.class, EntityDataSerializers.INT);
        HANGAR_OPEN = SynchedEntityData.defineId(IndependenceEntity.class, EntityDataSerializers.BOOLEAN);
        RAMP_DOWN = SynchedEntityData.defineId(IndependenceEntity.class, EntityDataSerializers.BOOLEAN);
        TRACKED = SynchedEntityData.defineId(IndependenceEntity.class, EntityDataSerializers.INT);
    }

    public IndependenceEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public IndependenceEntity(Level level, double x, double y, double z) {
        this(ModEntities.INDEPENDENCE.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        for (EntityDataAccessor<Vector3f> aim : AIM) builder.define(aim, new Vector3f());
        builder.define(FIRED, 0);
        builder.define(HANGAR_OPEN, false);
        builder.define(RAMP_DOWN, false);
        builder.define(TRACKED, -1);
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
    public Mount[] mounts() {
        return MOUNTS;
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
    public int spawnerSeat() {
        return SEAT_SPAWNER;
    }

    @Override
    public int autoMountSeat() {
        return SEAT_AUTOMOUNT;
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
        if (!this.isWreck()) defend();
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
        return seat >= 0 && seat < AIMING_SEATS;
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
        Vec3 aim = this.position().add(v.x, v.y, v.z);
        return seat == SEAT_DRIVER ? overTheMast(aim) : aim;
    }

    @Override
    public double aaShellSpeed(int seat) {
        return seat == SEAT_GUN ? MOUNTS[1].speed() : 0;
    }

    @Override
    protected boolean laysGuns() {
        return true;
    }

    /** Clear way the SeaRAM needs ahead of its cells (blocks). */
    private static final double RAM_CLEAR = 30;

    /** The launcher fires over the mast and deckhouse: raises the line to ``aim`` until it clears them. */
    private Vec3 overTheMast(Vec3 aim) {
        Matrix4d t = this.getTransformFromString("Vehicle", 1f);
        Vec3 from = toWorld(t, local(77.6, 22.0, 0)), to = aim.subtract(from);
        double flat = Math.hypot(to.x, to.z), elev = Math.toDegrees(Math.atan2(to.y, flat));
        if (flat < 1e-3) return aim;
        for (double e = Math.max(elev, -10); e < 80; e += 4) {
            double r = Math.toRadians(e);
            Vec3 dir = new Vec3(to.x / flat * Math.cos(r), Math.sin(r), to.z / flat * Math.cos(r));
            if (clearOfHull(from.add(dir), dir, RAM_CLEAR)) return from.add(dir.scale(Math.max(to.length(), 64)));
        }
        return aim;
    }

    /** The launcher's cells sit above and below its axis as well as beside it. */
    @Override
    protected Vec3 localMuzzle(int i, int b, float yaw, float elev) {
        Vec3 p = super.localMuzzle(i, b, yaw, elev);
        return i == SEARAM ? p.add(localDir(yaw, elev + 90f).scale(CELL_UP[b] / metresPerBlock())) : p;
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
        if (refuse(living, weaponName, null)) return;
        super.vehicleShoot(living, weaponName, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, weaponName, uuid)) return;
        super.vehicleShoot(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (refuse(living, living == null ? null : this.getGunName(this.getSeatIndex(living)), uuid)) return;
        super.vehicleShoot(living, uuid, targetPos);
    }

    /** The RAM homes on a target's radar and heat: it is only launched at a locked target in the air. */
    private boolean refuse(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid) {
        if (!WEAPON_SEARAM.equals(weaponName)) return false;
        Entity target = uuid == null ? null
                : this.level() instanceof ServerLevel sl ? sl.getEntity(uuid) : EntityFindUtil.findEntity(this.level(), uuid.toString());
        if (target != null && !target.onGround() && !target.isInWater()) return false;
        if (living instanceof Player p) p.displayClientMessage(Component.translatable("tips.warfare_vehicles.ram_air_lock"), true);
        return true;
    }

    // ── SeaRAM on its own ───────────────────────────────────────────────────

    private static final int DEFENCE_INTERVAL = 3;
    /** Ticks between two of its own launches, and the longest it follows one missile without a shot. */
    private static final int LAUNCH_INTERVAL = 10, TRACK_TICKS = 60;
    /** Ticks for the launcher to turn round and the missile to get going, allowed for before an engagement. */
    private static final int ENGAGE_OVERHEAD = 8, ENGAGE_MARGIN = 2;
    private int launchCooldown, trackTicks;

    /** The missile it is turning to (both sides). */
    @Nullable
    private Entity tracked() {
        int id = this.entityData.get(TRACKED);
        Entity e = id < 0 ? null : this.level().getEntity(id);
        return e != null && e.isAlive() ? e : null;
    }

    @Nullable
    @Override
    protected Vec3 autoAim(int i) {
        if (i != SEARAM) return null;
        Entity e = tracked();
        if (e == null) return null;
        double lead = e.distanceTo(this) / AirMissileEntity.RAM.maxSpeed();
        return overTheMast(e.position().add((e.getX() - e.xo) * lead, (e.getY() - e.yo) * lead, (e.getZ() - e.zo) * lead));
    }

    /** Turns the launcher to the nearest missile it can still stop and fires one round at it. */
    private void defend() {
        if (launchCooldown > 0) launchCooldown--;
        Entity now = tracked();
        if (now == null || ++trackTicks > TRACK_TICKS) {
            this.entityData.set(TRACKED, -1);
            now = null;
        }
        GunData data = this.getGunData(WEAPON_SEARAM);
        if (data == null || data.reloading() || this.getAmmo(data) <= 0) return;
        if (now == null) {
            if (this.tickCount % DEFENCE_INTERVAL != 0) return;
            MissileProjectile best = null;
            for (MissileProjectile m : threats()) {
                if (canIntercept(m) && (best == null || m.distanceToSqr(this) < best.distanceToSqr(this))) best = m;
            }
            if (best == null) return;
            this.entityData.set(TRACKED, best.getId());
            trackTicks = 0;
            return;
        }
        if (launchCooldown > 0 || !mountBears(SEARAM) || !(now instanceof MissileProjectile target)) return;
        launchAt(target, data);
        markEngaged(target);
        this.entityData.set(TRACKED, -1);
        launchCooldown = LAUNCH_INTERVAL;
    }

    /** A round launched after ENGAGE_OVERHEAD ticks can still meet ``threat`` before it hits. */
    private boolean canIntercept(MissileProjectile threat) {
        Vec3 from = this.position().add(0, 14, -8), p = threat.position(), v = threat.getDeltaMovement();
        double step = v.length();
        int last = AirMissileEntity.RAM.maxTicks();
        if (step > 1e-3) last = Math.min(last, (int) Math.ceil(distanceToHull(p) / step) - ENGAGE_MARGIN);
        for (int t = ENGAGE_OVERHEAD + 1; t <= last; t++) {
            double need = p.add(v.scale(t)).distanceTo(from) - AirMissileEntity.RAM.proxFuse();
            if (AirMissileEntity.RAM.reach(t - ENGAGE_OVERHEAD) >= need) return true;
        }
        return false;
    }

    private void launchAt(MissileProjectile target, GunData data) {
        int left = this.getAmmo(data) - 1, cell = Math.min(left, CELL_LEFT.length - 1);
        Vec3 from = muzzle(SEARAM, cell, 1f), dir = barrelDirection(SEARAM, 1f);
        AirMissileEntity ram = ModEntities.RIM_116.get().create(this.level());
        if (ram == null) return;
        ram.setPos(from.x, from.y, from.z);
        ram.setOwner(this);
        ram.setTargetUuid(target.getStringUUID());
        ram.setDamage(data.get(GunProp.DAMAGE).floatValue());
        ram.setExplosionDamage(data.get(GunProp.EXPLOSION_DAMAGE).floatValue());
        ram.setExplosionRadius(data.get(GunProp.EXPLOSION_RADIUS).floatValue());
        ram.setDeltaMovement(dir.scale(data.get(GunProp.VELOCITY)));
        this.level().addFreshEntity(ram);
        data.ammo.set(left);
        onGunLaid(SEARAM, cell);
        MinecraftUtil.sendPacketToTrackingEntity(this, new VehicleShootClientMessage(this.getUUID(), this.getUUID(), cell, WEAPON_SEARAM));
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
    private int shots, lastMount = 1;

    @Override
    protected void onGunLaid(int mount, int barrel) {
        shots++;
        this.entityData.set(FIRED, (shots & 0xFFFFFFF) << 3 | mount);
    }

    /** SBW's kill feed shows a vehicle kill with this icon: a missile or a gun, whichever fired last. */
    @Override
    public ResourceLocation getVehicleIcon() {
        return lastMount == SEARAM ? KILL_MISSILE : KILL_GUN;
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (!FIRED.equals(key) || !this.level().isClientSide() || this.tickCount == 0) return;
        int v = this.entityData.get(FIRED);
        if (v == 0) return;
        lastMount = v & 7;
        if (lastMount != SEARAM) WeaponFx.gunBlast(muzzle(lastMount, 0, 1f), barrelDirection(lastMount, 1f), lastMount == 1 ? 0.35f : 0.12f);
    }
}
