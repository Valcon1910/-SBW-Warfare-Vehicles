package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleVecUtils;
import com.atsuishio.superbwarfare.tools.OBB;
import com.atsuishio.superbwarfare.tools.SeekTool;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ambient.AmbientCreature;
import net.minecraft.world.entity.animal.AbstractGolem;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.WaterAnimal;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;
import org.joml.Vector3f;
import org.joml.Vector4d;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * B-52H Stratofortress, on SBW's aircraft engine (1 block = 1 m, see tools/b52).
 * <ul>
 *   <li>The pilot flies, drops the bombs and cruise missiles, and switches target marking on and off.</li>
 *   <li>The tail turret works by itself: it fires at what the pilot has marked and at whatever
 *       attacks the aircraft, laid on where the target will be when the shells arrive.</li>
 *   <li>A player in the tail seat takes it over: it is laid on their crosshair, or ahead of the
 *       target their sight has locked, and leaves the marks and attackers to them.</li>
 * </ul>
 * The server works out where the turret must point and syncs that point in the aircraft's own
 * frame; both sides then turn the turret toward it.
 */
public class B52Entity extends VehicleEntity implements CrosshairAimed {

    public static final int SEAT_PILOT = 0, SEAT_TAIL = 1;
    public static final String WEAPON_BOMB = "Bomb", WEAPON_ALCM = "Alcm", WEAPON_TAIL = "TailGun";

    /** Station (metres aft of the nose) of the model's and the entity's origin (ORIGIN in build_b52.py). */
    private static final double ORIGIN = 20.0;

    private static Vec3 local(double d, double h, double w) {
        return new Vec3(w, h, ORIGIN - d);
    }

    /** The 20 mm M61 in the tail (TAIL_GUN in build_b52.py). */
    private final AircraftTurret tailGun = new AircraftTurret(
            new AircraftTurret.Spec(local(47.3, 3.5, 0), 2.25, 180, 75, -60, 45, 9, 8));

    /** Where the tail gun should point (local blocks); zero sends it home. */
    private static final EntityDataAccessor<Vector3f> AIM = SynchedEntityData.defineId(B52Entity.class, EntityDataSerializers.VECTOR3);
    private static final EntityDataAccessor<Boolean> BAY_OPEN =
            SynchedEntityData.defineId(B52Entity.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> MARKING =
            SynchedEntityData.defineId(B52Entity.class, EntityDataSerializers.BOOLEAN);
    /** Entity ids: "Marks" the marked targets, "Threats" what has attacked the aircraft. */
    private static final EntityDataAccessor<CompoundTag> TARGETS =
            SynchedEntityData.defineId(B52Entity.class, EntityDataSerializers.COMPOUND_TAG);

    public B52Entity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public B52Entity(Level level, double x, double y, double z) {
        this(ModEntities.B52.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(AIM, new Vector3f());
        builder.define(TARGETS, new CompoundTag());
        builder.define(BAY_OPEN, false);
        builder.define(MARKING, false);
    }

    // ── Tick ────────────────────────────────────────────────────────────────

    @Override
    public void tick() {
        super.tick();
        // its wings are set at an angle: it lifts off level, without having to be pulled off the runway
        if (this.onGround() && hasCrew() && this.getPower() > 0.5f && this.getXRot() > RUNWAY_PITCH) {
            this.setXRot(Mth.approach(this.getXRot(), RUNWAY_PITCH, 0.05f));
        }
        if (!this.level().isClientSide()) {
            tickTargets();
            layTailGun();
        }
        Vector3f aim = this.entityData.get(AIM);
        tailGun.tick(aim.lengthSquared() < 1e-6f ? null : new Vec3(aim));
        tickMovingParts();
        if (this.level().isClientSide()) {
            engineSmoke();
            faceTheGun();
        } else if (hasCrew()) fireByItself();
    }

    private static final float RUNWAY_PITCH = -0.6f;

    /** The local player's seat last tick (client). */
    private int lastSeat = -1;

    /** Taking the gunner's seat turns the player to where the gun points: aft. */
    private void faceTheGun() {
        int seat = -1;
        for (Entity e : this.getPassengers()) {
            if (!(e instanceof Player p) || !p.isLocalPlayer()) continue;
            seat = this.getSeatIndex(p);
            if (seat == lastSeat || seat != SEAT_TAIL) continue;
            p.setYRot(this.getYRot() + tailGun.spec.restYaw());
            p.yRotO = p.getYRot();
            p.setYHeadRot(p.getYRot());
            p.setXRot(0);
        }
        lastSeat = seat;
    }

    private boolean hasCrew() {
        return !this.isWreck() && !this.getPassengers().isEmpty();                // SBW's first passenger is only ever the pilot
    }

    public AircraftTurret tailGun() {
        return tailGun;
    }

    /** The player in the tail seat, who has the gun; with nobody there it works by itself. */
    @Nullable
    public Player gunner() {
        return this.getNthEntity(SEAT_TAIL) instanceof Player p ? p : null;
    }

    // ── Targets: marks and threats ──────────────────────────────────────────

    /** Reach of the marking and the smallest target it sees, as the lock-on of the aircraft's weapons (b_52h.json). */
    private static final double MARK_RANGE = 512, MARK_SIZE = 0.9;
    private static final int MARK_INTERVAL = 10;
    /** A target out of sight keeps its mark this long (ticks). */
    private static final int MARK_KEPT = 40;
    /** What has attacked the aircraft is forgotten beyond this (blocks). */
    private static final double THREAT_RANGE = 640;
    /** How long an attacker stays a target after its last attack (ticks). */
    private static final int THREAT_TICKS = 600;

    /** Marked entity ids and the tick each was last in sight (server). */
    private final Map<Integer, Integer> marks = new LinkedHashMap<>();
    /** Attackers' entity ids and the tick each is forgotten at (server). */
    private final Map<Integer, Integer> threats = new LinkedHashMap<>();
    private boolean targetsChanged;

    public int[] marks() {
        return this.entityData.get(TARGETS).getIntArray("Marks");
    }

    /** Where the ``i``-th marked target is, for crews whose client is too far from it to know the entity itself. */
    @Nullable
    public Vec3 markAt(int i) {
        int[] where = this.entityData.get(TARGETS).getIntArray("Where");
        return where.length < i * 3 + 3 ? null
                : new Vec3(where[i * 3] / WHERE_UNIT, where[i * 3 + 1] / WHERE_UNIT, where[i * 3 + 2] / WHERE_UNIT);
    }

    public int[] threats() {
        return this.entityData.get(TARGETS).getIntArray("Threats");
    }

    /** Whether every target in range is being marked. */
    public boolean marking() {
        return this.entityData.get(MARKING);
    }

    /** The mark key: for the crew, the unmanned tail gun and the cruise missiles. */
    public void toggleMarking(Player pilot) {
        this.entityData.set(MARKING, !marking());
        if (marking()) markAll();
        else marks.clear();
        targetsChanged = true;
        pilot.displayClientMessage(Component.translatable(marking() ? "tips.warfare_vehicles.marking_on" : "tips.warfare_vehicles.marking_off"), true);
    }

    /**
     * Marks everything SBW's lock-on would take, with the same search, but all round the aircraft and
     * all of it at once: in range and sight, not friendly, not in smoke, not cloaked.
     */
    private void markAll() {
        Entity crew = this.getFirstPassenger();
        if (crew == null) return;
        for (Entity e : new SeekTool.Builder(crew, true).withinRange(MARK_RANGE).baseFilter().sizeBiggerThan(MARK_SIZE).noVehicle()
                .custom((me, e) -> validTarget(e) && !bystander(e)).smokeFilter().noClip().build()) {
            if (marks.put(e.getId(), this.tickCount) == null) targetsChanged = true;
        }
    }

    /** Animals, villagers and their golems are left alone unless they are after the crew. */
    private boolean bystander(Entity e) {
        if (!(e instanceof Animal || e instanceof WaterAnimal || e instanceof AmbientCreature || e instanceof AbstractVillager
                || e instanceof AbstractGolem || e instanceof ArmorStand) || e instanceof Enemy) return false;
        return !(e instanceof Mob mob) || mob.getTarget() == null || mob.getTarget().getRootVehicle() != this;
    }

    /** Something that can be shot at: alive, not this aircraft or its crew, and not on their side. */
    private boolean validTarget(@Nullable Entity e) {
        if (e == null || e == this || !e.isAlive() || e.isSpectator() || e.getRootVehicle() == this) return false;
        if (e instanceof VehicleEntity v ? v.isWreck() : !(e instanceof LivingEntity)) return false;
        if (this.getPassengers().isEmpty()) return true;
        Entity crew = this.getPassengers().get(0);
        if (SeekTool.IS_FRIENDLY.test(crew, e)) return false;
        for (Entity rider : e.getPassengers()) if (SeekTool.IS_FRIENDLY.test(crew, rider)) return false;
        return true;
    }

    private void addThreat(@Nullable Entity attacker) {
        if (attacker == null) return;
        Entity root = attacker.getRootVehicle();
        if (!validTarget(root)) return;
        if (threats.put(root.getId(), this.tickCount + THREAT_TICKS) == null) targetsChanged = true;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (!this.level().isClientSide() && amount > 0) addThreat(source.getEntity());
        return super.hurt(source, amount);
    }

    private static final int SCAN_INTERVAL = 8;
    /** Shots passing this close (blocks) count as an attack; missiles count from further off. */
    private static final double NEAR_MISS = 26, MISSILE_WATCH = 160;

    /** How often the crew are told where the marked targets are (ticks), and how finely (parts of a block). */
    private static final int WHERE_INTERVAL = 10;
    private static final double WHERE_UNIT = 8;

    private void tickTargets() {
        if (this.tickCount % SCAN_INTERVAL == 0) {
            if (hasCrew()) watchForAttackers();
            Iterator<Map.Entry<Integer, Integer>> it = threats.entrySet().iterator();
            while (it.hasNext()) {
                Map.Entry<Integer, Integer> t = it.next();
                if (t.getValue() < this.tickCount || gone(this.level().getEntity(t.getKey()))) {
                    it.remove();
                    targetsChanged = true;
                }
            }
        }
        if (marking() && this.tickCount % MARK_INTERVAL == 0) {
            if (hasCrew()) markAll();
            else this.entityData.set(MARKING, false);
            if (marks.entrySet().removeIf(m -> !marking() || m.getValue() < this.tickCount - MARK_KEPT
                    || !validTarget(this.level().getEntity(m.getKey())))) targetsChanged = true;
        }
        if (!targetsChanged && (marks.isEmpty() || this.tickCount % WHERE_INTERVAL != 0)) return;
        targetsChanged = false;
        CompoundTag tag = new CompoundTag();
        List<Integer> ids = new ArrayList<>(marks.keySet());
        tag.putIntArray("Marks", ids);
        tag.putIntArray("Threats", new ArrayList<>(threats.keySet()));
        int[] where = new int[ids.size() * 3];
        for (int i = 0; i < ids.size(); i++) {
            Entity e = this.level().getEntity(ids.get(i));
            if (e == null) continue;
            Vec3 c = e.getBoundingBox().getCenter();
            where[i * 3] = (int) Math.round(c.x * WHERE_UNIT);
            where[i * 3 + 1] = (int) Math.round(c.y * WHERE_UNIT);
            where[i * 3 + 2] = (int) Math.round(c.z * WHERE_UNIT);
        }
        tag.putIntArray("Where", where);
        this.entityData.set(TARGETS, tag);
    }

    private boolean gone(@Nullable Entity e) {
        return !validTarget(e) || e.distanceTo(this) > THREAT_RANGE;
    }

    /** Whoever fires at the aircraft and misses, or has a missile on its way, is a threat as well. */
    private void watchForAttackers() {
        String me = this.getStringUUID();
        for (Projectile p : this.level().getEntitiesOfClass(Projectile.class, this.getBoundingBox().inflate(MISSILE_WATCH))) {
            Entity owner = p.getOwner();
            if (owner == null || owner.getRootVehicle() == this) continue;
            if (p instanceof MissileProjectile m && me.equals(m.getTargetUUID())) {
                addThreat(owner);
                continue;
            }
            Vec3 to = this.position().add(0, 3, 0).subtract(p.position()), v = p.getDeltaMovement();
            double along = v.lengthSqr() < 1e-4 ? -1 : to.dot(v) / v.lengthSqr();       // ticks to its closest point
            if (along > -2 && along < SCAN_INTERVAL + 2 && to.subtract(v.scale(along)).length() < NEAR_MISS) addThreat(owner);
        }
    }

    // ── Laying the tail gun (server) ────────────────────────────────────────

    /** What the gunner's crosshair is on, relative to the aircraft. */
    @Nullable
    private Vec3 gunnerAim;
    /** The gunner's locked target, and what the gun has picked by itself; -1 for none. */
    private int gunnerLock = -1, engaged = -1;

    /** The tail gunner and the pilot (whose cruise missiles fly to the crosshair). */
    @Override
    public boolean wantsAim(int seat) {
        return seat == SEAT_PILOT || seat == SEAT_TAIL;
    }

    @Nullable
    private Vec3 pilotAim;

    @Override
    public void setSeatAim(int seat, Vec3 aim) {
        setSeatAim(seat, aim, null);
    }

    @Override
    public void setSeatAim(int seat, Vec3 aim, @Nullable Entity locked) {
        if (this.level().isClientSide()) return;
        if (seat == SEAT_PILOT) {
            pilotAim = aim;
            return;
        }
        if (seat != SEAT_TAIL) return;
        gunnerAim = aim.subtract(this.position());
        gunnerLock = locked == null ? -1 : locked.getId();
    }

    private void layTailGun() {
        Vec3 aim;
        if (gunner() != null && !this.isWreck()) {
            engaged = -1;
            aim = gunnersAim();
        } else {
            gunnerAim = null;
            gunnerLock = -1;
            aim = ownAim();
        }
        Vector3f local = new Vector3f();
        if (aim != null) {
            Vector4d p = VehicleVecUtils.transformPosition(new Matrix4d(this.getTransformFromString("Vehicle", 1f)).invert(), aim.x, aim.y, aim.z);
            local.set((float) p.x, (float) p.y, (float) p.z);
        }
        if (local.distanceSquared(this.entityData.get(AIM)) > 1e-4f) this.entityData.set(AIM, local);
    }

    /** Beyond this the crosshair is on open sky and the guns simply point along it. */
    private static final double CROSSHAIR_RANGE = 600;

    @Nullable
    private Vec3 gunnersAim() {
        Entity locked = gunnerLock < 0 ? null : this.level().getEntity(gunnerLock);
        if (locked != null && locked.isAlive()) return intercept(locked);
        if (gunnerAim == null) return null;
        Vec3 at = this.position().add(gunnerAim);
        return gunnerAim.length() > CROSSHAIR_RANGE ? at : lead(at, Vec3.ZERO);
    }

    private Vec3 intercept(Entity target) {
        Vec3 at = target instanceof WarshipEntity ? target.position().add(0, 1.5, 0) : target.getBoundingBox().getCenter();
        Vec3 v = new Vec3(target.getX() - target.xo, target.getY() - target.yo, target.getZ() - target.zo);
        if (v.lengthSqr() < 1e-6 || v.lengthSqr() > 400) v = target.getDeltaMovement();
        return lead(at, v);
    }

    /**
     * Where to point the gun so its shells meet something now at ``at`` and moving at ``v``:
     * as far ahead as it moves while they fly, and as far above as they drop.
     */
    private Vec3 lead(Vec3 at, Vec3 v) {
        GunData data = this.getGunData(WEAPON_TAIL);
        if (data == null) return at;
        double speed = Math.max(1, data.get(GunProp.VELOCITY).doubleValue()), g = data.get(GunProp.GRAVITY).doubleValue();
        Vec3 from = world(tailGun.muzzle(1f)), aim = at;
        for (int k = 0; k < 5; k++) {
            double t = aim.distanceTo(from) / speed;
            aim = at.add(v.scale(t)).add(0, 0.5 * g * t * Math.max(0, t - 1), 0);
        }
        return aim;
    }

    private Vec3 world(Vec3 p) {
        return world(p, 1f);
    }

    private Vec3 world(Vec3 p, float pt) {
        Vector4d w = VehicleVecUtils.transformPosition(this.getTransformFromString("Vehicle", pt), p.x, p.y, p.z);
        return new Vec3(w.x, w.y, w.z);
    }

    // ── The tail gun by itself (server) ─────────────────────────────────────

    /** It opens fire inside this distance (blocks). */
    public static final double AUTO_RANGE = 220;
    private static final int PICK_INTERVAL = 5, AUTO_FIRE_INTERVAL = 2;

    @Nullable
    private Vec3 ownAim() {
        if (!hasCrew()) {
            engaged = -1;
            return null;
        }
        if (this.tickCount % PICK_INTERVAL == 0) {                                // a marked target first, then an attacker
            int marked = nearest(marks.keySet());
            engaged = marked >= 0 ? marked : nearest(threats.keySet());
        }
        Entity target = engaged < 0 ? null : this.level().getEntity(engaged);
        return target == null || !target.isAlive() ? null : intercept(target);
    }

    /** The nearest of these the gun can hit from where it sits. */
    private int nearest(Iterable<Integer> ids) {
        Matrix4d inverse = null;
        Vec3 pivot = tailGun.spec.pivot();
        int best = -1;
        double least = AUTO_RANGE;
        for (int id : ids) {
            Entity e = this.level().getEntity(id);
            if (!validTarget(e)) continue;
            double d = e.distanceTo(this) - (id == engaged ? 20 : 0);             // stays on one rather than swapping
            if (d >= least) continue;
            if (inverse == null) inverse = new Matrix4d(this.getTransformFromString("Vehicle", 1f)).invert();
            Vec3 aim = intercept(e);
            Vector4d p = VehicleVecUtils.transformPosition(inverse, aim.x, aim.y, aim.z);
            Vec3 local = new Vec3(p.x, p.y, p.z);
            Vec3 muzzle = pivot.add(local.subtract(pivot).normalize().scale(tailGun.spec.length()));
            if (!tailGun.covers(local) || !clearOfAirframe(world(muzzle), aim) || !inSight(e)) continue;
            best = id;
            least = d;
        }
        return best;
    }

    /** No ground between the gun and ``target``. */
    private boolean inSight(Entity target) {
        Vec3 to = target.getBoundingBox().getCenter();
        HitResult hit = this.level().clip(new ClipContext(world(tailGun.spec.pivot()), to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        return hit.getType() == HitResult.Type.MISS || target.getBoundingBox().inflate(2).contains(hit.getLocation());
    }

    private static final int COUNT_INTERVAL = 10;

    private void fireByItself() {
        if (gunner() != null) return;
        if (this.tickCount % COUNT_INTERVAL == 0) {                            // SBW only counts the rounds of a manned seat's weapon
            this.modifyGunData(WEAPON_TAIL, data -> data.backupAmmoCount.set(data.countBackupAmmo(this)));
        }
        if (engaged < 0 || this.tickCount % AUTO_FIRE_INTERVAL != 0 || !gunBears()) return;
        GunData data = this.getGunData(WEAPON_TAIL);
        if (data == null || !data.canShoot(this.getAmmoSupplier())) return;
        LivingEntity shooter = null;                                           // its kills are the crew's
        for (Entity e : this.getPassengers()) if (shooter == null && e instanceof LivingEntity l) shooter = l;
        this.vehicleShoot(shooter, WEAPON_TAIL, (Vec3) null);
    }

    // ── Firing ──────────────────────────────────────────────────────────────

    /** How far ahead of the muzzle the line of fire must be clear of the aircraft (blocks). */
    private static final double CLEAR_LINE = 45;

    /** The gun points where it should and the aircraft's own tail is not in the way. */
    public boolean gunBears() {
        if (!tailGun.laid()) return false;
        Vec3 from = world(tailGun.muzzle(1f)), dir = world(tailGun.muzzle(1f).add(tailGun.direction(1f))).subtract(from);
        return clearOfAirframe(from, from.add(dir.scale(CLEAR_LINE)));
    }

    private boolean clearOfAirframe(Vec3 from, Vec3 to) {
        Vec3 way = to.subtract(from);
        if (way.length() > CLEAR_LINE) to = from.add(way.normalize().scale(CLEAR_LINE));
        for (OBB obb : this.getOBBs()) if (OBB.Companion.rayIntersect(obb, from, to) != null) return false;
        return true;
    }

    @Nullable
    private String weaponOf(@Nullable Entity e) {
        return e == null ? null : this.getGunName(this.getSeatIndex(e));
    }

    /** Guns wait until they bear; nothing is dropped on the runway. Bombs wait for the bay doors in vehicleShoot. */
    @Override
    public boolean canShoot(LivingEntity living) {
        if (!super.canShoot(living)) return false;
        String weapon = weaponOf(living);
        if (WEAPON_BOMB.equals(weapon)) return !this.onGround();
        if (WEAPON_ALCM.equals(weapon)) return !this.onGround();
        return !WEAPON_TAIL.equals(weapon) || gunBears();
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (waitsForBay(living, weaponName)) return;
        super.vehicleShoot(living, weaponName, missileAim(living, weaponName, null, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (waitsForBay(living, weaponName)) return;
        UUID target = missileTarget(weaponName, uuid);
        super.vehicleShoot(living, weaponName, target, missileAim(living, weaponName, target, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = weaponOf(living);
        if (waitsForBay(living, weaponName)) return;
        UUID target = missileTarget(weaponName, uuid);
        super.vehicleShoot(living, target, missileAim(living, weaponName, target, targetPos));
    }

    /** The tick a cruise missile was last sent at each target (server). */
    private final Map<Integer, Integer> sentAt = new HashMap<>();

    /**
     * Cruise missiles without a lock are shared out among the marked targets on the ground or at sea:
     * each gets one before any gets a second, vehicles first, then the nearest.
     */
    @Nullable
    private UUID missileTarget(@Nullable String weapon, @Nullable UUID locked) {
        if (locked != null || !WEAPON_ALCM.equals(weapon) || marks.isEmpty()) return locked;
        sentAt.keySet().retainAll(marks.keySet());
        Entity best = marks.keySet().stream().map(this.level()::getEntity).filter(e -> validTarget(e) && onSurface(e))
                .min(Comparator.<Entity>comparingInt(e -> sentAt.getOrDefault(e.getId(), -1))
                        .thenComparing(e -> !(e instanceof VehicleEntity)).thenComparingDouble(this::distanceToSqr)).orElse(null);
        if (best == null) return null;
        sentAt.put(best.getId(), this.tickCount);
        return best.getUUID();
    }

    private static boolean onSurface(Entity e) {
        return e.onGround() || e.isInWater() || e instanceof WarshipEntity;
    }

    /** With no target at all they fly to what the pilot's crosshair is on. */
    @Nullable
    private Vec3 missileAim(@Nullable LivingEntity living, @Nullable String weapon, @Nullable UUID target, @Nullable Vec3 targetPos) {
        return target == null && WEAPON_ALCM.equals(weapon) && pilotAim != null ? pilotAim : targetPos;
    }

    @Override
    public Vec3 getShootPos(String weaponName, float pt) {
        if (!WEAPON_TAIL.equals(weaponName)) return super.getShootPos(weaponName, pt);
        return world(tailGun.muzzle(pt), pt);
    }

    @Override
    public Vec3 getShootVec(String weaponName, float pt) {
        if (!WEAPON_TAIL.equals(weaponName)) return super.getShootVec(weaponName, pt);
        Matrix4d t = this.getTransformFromString("Vehicle", pt);
        Vec3 d = tailGun.direction(pt);
        Vector4d a = VehicleVecUtils.transformPosition(t, 0, 0, 0), b = VehicleVecUtils.transformPosition(t, d.x, d.y, d.z);
        return new Vec3(b.x - a.x, b.y - a.y, b.z - a.z).normalize();
    }

    @Override
    public Vec3 getShootPos(@Nullable Entity entity, float pt) {
        String w = weaponOf(entity);
        return WEAPON_TAIL.equals(w) ? getShootPos(w, pt) : super.getShootPos(entity, pt);
    }

    @Override
    public Vec3 getShootVec(@Nullable Entity entity, float pt) {
        String w = weaponOf(entity);
        return WEAPON_TAIL.equals(w) ? getShootVec(w, pt) : super.getShootVec(entity, pt);
    }

    @Override
    public Vec3 getShootPosForHud(@Nullable Entity entity, float pt) {
        String w = weaponOf(entity);
        return WEAPON_TAIL.equals(w) ? getShootPos(w, pt) : super.getShootPosForHud(entity, pt);
    }

    // ── The gunner's camera (client) ────────────────────────────────────────

    /** How far the F5 camera stands off the turret, along the gunner's line of sight. */
    private static final double GUNNER_VIEW = 9;

    /**
     * In first person the gunner looks out from just behind the domes above the gun, in third
     * person from clear of the fin. Both look wherever the gunner looks.
     */
    @Override
    public Vec3 getCameraPosition(float pt, Player player, boolean zoom, boolean firstPerson) {
        if (this.getSeatIndex(player) != SEAT_TAIL) return super.getCameraPosition(pt, player, zoom, firstPerson);
        boolean out = !zoom && !firstPerson;
        Vec3 at = this.world(tailGun.spec.pivot().add(0, out ? 1.6 : 0.75, -0.95), pt);
        return out ? at.subtract(player.getViewVector(pt).scale(GUNNER_VIEW)) : at;
    }

    @Override
    public Vec2 getCameraRotation(float pt, Player player, boolean zoom, boolean firstPerson) {
        return this.getSeatIndex(player) != SEAT_TAIL ? super.getCameraRotation(pt, player, zoom, firstPerson)
                : new Vec2(player.getViewYRot(pt), player.getViewXRot(pt));
    }

    // ── Moving parts ────────────────────────────────────────────────────────
    // Worked out on each side from state both have, so nothing is synced for them.

    /** Landing gear (0 down, 1 up), bomb bay doors (0 shut, 1 open), flaps (1 down), airbrake and roll spoilers, wing flex (1 in flight). */
    private float gear, gearO, bay, bayO, flaps, flapsO, brake, brakeO, bank, bankO, flex, flexO;

    /** Ticks the bomb bay stays open after the release is let go. */
    private static final int BAY_HOLD = 60;
    private int bayHold;
    /** Who asked for a bomb before the doors were open (server). */
    @Nullable
    private LivingEntity waiting;

    /** True for a bomb the doors are still in the way of; it falls as soon as they are open. */
    private boolean waitsForBay(@Nullable LivingEntity living, @Nullable String weapon) {
        if (!WEAPON_BOMB.equals(weapon) || bay >= 1f || this.level().isClientSide()) return false;
        waiting = living;
        return true;
    }

    private void tickMovingParts() {
        gearO = gear;
        gear = this.getSynchedGearRot();
        bayO = bay;
        flapsO = flaps;
        brakeO = brake;
        bankO = bank;
        flexO = flex;
        boolean flying = !this.onGround() && !this.isWreck();
        boolean bombing = flying && this.getNthEntity(SEAT_PILOT) != null && WEAPON_BOMB.equals(this.getGunName(SEAT_PILOT));
        // the doors open when the pilot presses the release and shut again a moment after the last bomb
        if (!this.level().isClientSide()) {
            bayHold = !bombing ? 0 : this.fireInputDown() || waiting != null ? BAY_HOLD : Math.max(0, bayHold - 1);
            this.entityData.set(BAY_OPEN, bayHold > 0);
            if (!bombing) waiting = null;
        }
        boolean open = this.entityData.get(BAY_OPEN);
        bay = Mth.approach(bay, open ? 1f : 0f, open ? 0.12f : 0.05f);
        if (waiting != null && bay >= 1f) {                    // the bomb that was asked for while the doors were shut
            LivingEntity pilot = waiting;
            waiting = null;
            if (this.canShoot(pilot)) this.vehicleShoot(pilot, (UUID) null, null);
        }
        flaps = Mth.approach(flaps, this.getSynchedGearRot() < 0.5f && (flying || this.getPower() > 0.2f) ? 1f : 0f, 0.02f);
        brake = Mth.approach(brake, Mth.clamp(this.getPlaneBreak() / 60f, 0f, 1f), 0.12f);
        bank = Mth.approach(bank, flying ? Mth.clamp(this.getDeltaRot() * 0.8f, -1f, 1f) : 0f, 0.1f);
        flex = Mth.approach(flex, flying ? (float) Mth.clamp(this.getDeltaMovement().length() / 1.2, 0, 1) : 0f, 0.025f);
    }

    public float gear(float pt) {
        return Mth.lerp(pt, gearO, gear);
    }

    public float bay(float pt) {
        return Mth.lerp(pt, bayO, bay);
    }

    public float flaps(float pt) {
        return Mth.lerp(pt, flapsO, flaps);
    }

    /** How far the spoilers of the port (+1) or starboard (-1) wing are up. */
    public float spoilers(int side, float pt) {
        return Mth.clamp(Mth.lerp(pt, brakeO, brake) + Math.max(0f, side * Mth.lerp(pt, bankO, bank)), 0f, 1f);
    }

    public float flex(float pt) {
        return Mth.lerp(pt, flexO, flex);
    }

    /** Rounds of ``weapon`` still aboard. */
    public int rounds(String weapon) {
        GunData data = this.getGunData(weapon);
        return data == null ? 0 : data.ammo.get();
    }

    /** Middle of each pair of exhausts (local). */
    private static final Vec3[] EXHAUSTS = {local(18.2, 2.68, 10.5), local(24.3, 2.38, 18.4), local(18.2, 2.68, -10.5), local(24.3, 2.38, -18.4)};

    /** The TF33's dark exhaust, puffed by the inner and outer pairs of engines in turn. */
    private void engineSmoke() {
        if (this.isWreck() || this.getPower() < 0.12f) return;
        for (int i = this.tickCount % 2; i < EXHAUSTS.length; i += 2) {
            com.warfarevehicles.client.fx.WeaponFx.jetSmoke(this, world(EXHAUSTS[i]), Math.min(1f, this.getPower()));
        }
    }
}
