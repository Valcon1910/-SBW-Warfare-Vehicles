package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.network.message.receive.VehicleShootClientMessage;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.atsuishio.superbwarfare.tools.MinecraftUtil;
import com.warfarevehicles.entity.projectile.AirMissileEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;

import java.util.UUID;

/**
 * USS Independence (LCS-2) with its normal fit:
 * <ul>
 *   <li>the helm fires the 57 mm Mk 110, laid on its crosshair, and the SeaRAM on the hangar roof
 *       at a locked target in the air;</li>
 *   <li>the SeaRAM also works on its own at missiles coming for the ship (the launcher turns to
 *       them first);</li>
 *   <li>the four .50 calibre guns have gunners of their own.</li>
 * </ul>
 */
public class IndependenceEntity extends LittoralCombatShip {

    public static final int SEAT_M2_FIRST = 1, SEAT_SPAWNER = 5, SEAT_AUTOMOUNT = 6;

    public static final String WEAPON_SEARAM = "SeaRam";
    public static final String WEAPON_GUN = "Mk110";

    // ── Mounts (positions from build_independence.py, metres) ───────────────
    private static final double[] ONE_BARREL = {0.0};
    /** The launcher's 11 cells: metres to the left of its axis and above it. */
    private static final double[] CELL_LEFT = {-0.45, -0.15, 0.15, 0.45, -0.3, 0, 0.3, -0.45, -0.15, 0.15, 0.45};
    private static final double[] CELL_UP = {0.3, 0.3, 0.3, 0.3, 0, 0, 0, -0.3, -0.3, -0.3, -0.3};
    /** The two weapons' places in MOUNTS. */
    private static final int SEARAM = 0, GUN = 1;
    public static final Mount[] MOUNTS = {
            new Mount(WEAPON_SEARAM, SEAT_DRIVER, 77.6, 20.0, 0, 0.5, 1.35, 1.35, CELL_LEFT, 9f, 7f, 180f, 180f, -10f, 80f, 0, 0, -1, "move_searam", "move_searamLauncher"),
            new Mount(WEAPON_GUN, SEAT_DRIVER, 23.2, 11.5, 0, 0.6, 1.05, 4.6, ONE_BARREL, 2.9f, 2.2f, 0f, 150f, -10f, 77f, 18, 0.05, -1, "move_gunTurret", "move_gunBarrel"),
            m2("FwdL", 0, 56.8, 11.7, 11.2, -90f),
            m2("FwdR", 1, 56.8, 11.7, -11.2, 90f),
            m2("AftL", 2, 74.8, 18.8, 7.7, -90f),
            m2("AftR", 3, 74.8, 18.8, -7.7, 90f),
    };

    private static Mount m2(String place, int n, double d, double deck, double w, float rest) {
        return new Mount("M2" + place, SEAT_M2_FIRST + n, d, deck + 0.95, w, 0, 0.25, 1.35, ONE_BARREL, 12f, 10f,
                rest, 110f, -35f, 70f, 0, 0, -1, "move_m2" + place, "move_m2Gun" + place);
    }

    /** Entity id of the missile the SeaRAM is turning to on its own, or -1. */
    private static final EntityDataAccessor<Integer> TRACKED =
            SynchedEntityData.defineId(IndependenceEntity.class, EntityDataSerializers.INT);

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
        builder.define(TRACKED, -1);
    }

    @Override
    public Mount[] mounts() {
        return MOUNTS;
    }

    /** The helm (57 mm and SeaRAM) and the four .50s. */
    @Override
    protected int aimingSeats() {
        return 5;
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
    protected boolean isMissile(int i) {
        return i == SEARAM;
    }

    @Override
    protected float blast(int i) {
        return i == GUN ? 0.35f : 0.12f;
    }

    @Override
    protected void serverTick() {
        super.serverTick();
        if (!this.isWreck()) defend();
    }

    // ── Aiming and firing ───────────────────────────────────────────────────

    @Nullable
    @Override
    protected Vec3 aimPoint(int seat) {
        Vec3 aim = super.aimPoint(seat);
        return aim != null && selected(WEAPON_SEARAM, seat) ? overTheMast(aim) : aim;
    }

    private boolean selected(String weapon, int seat) {
        return seat == SEAT_DRIVER && weapon.equals(this.getGunName(seat));
    }

    /** The helm lays whichever of its two mounts it has selected; the other goes back to its rest. */
    @Override
    protected boolean manned(int i) {
        return MOUNTS[i].seat() != SEAT_DRIVER || selected(MOUNTS[i].weapon(), SEAT_DRIVER);
    }

    @Override
    public double aaShellSpeed(int seat) {
        return selected(WEAPON_GUN, seat) ? MOUNTS[GUN].speed() : 0;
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

    /** The RAM homes on a target's radar and heat: it is only launched at a locked target in the air. */
    @Override
    protected boolean refuse(@Nullable LivingEntity living, @Nullable String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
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
}
