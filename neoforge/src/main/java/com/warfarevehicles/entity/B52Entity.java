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
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * B-52H Stratofortress, on SBW's aircraft engine (1 block = 1 m, see tools/b52).
 * <ul>
 *   <li>The pilot flies, drops the bombs and cruise missiles, and marks targets.</li>
 *   <li>Three crewed turrets (tail, upper and lower forward): laid on the gunner's crosshair, or
 *       ahead of the target their sight has locked.</li>
 *   <li>Two turrets that work by themselves: they fire at what the pilot has marked and at
 *       whatever attacks the aircraft, laid on where the target will be when the shells arrive.</li>
 * </ul>
 * The server works out where each turret must point and syncs that point in the aircraft's own
 * frame; both sides then turn the turret toward it.
 */
public class B52Entity extends VehicleEntity implements CrosshairAimed {

    public static final int SEAT_PILOT = 0, SEAT_TAIL = 1, SEAT_DORSAL = 2, SEAT_VENTRAL = 3;
    /** Indices in turrets() of the two that work by themselves. */
    public static final int AUTO_UPPER = 3, AUTO_LOWER = 4;
    public static final String WEAPON_BOMB = "Bomb", WEAPON_ALCM = "Alcm";

    /** Station (metres aft of the nose) of the model's and the entity's origin (ORIGIN in build_b52.py). */
    private static final double ORIGIN = 20.0;

    private static Vec3 local(double d, double h, double w) {
        return new Vec3(w, h, ORIGIN - d);
    }

    private static final double[] TWIN = {-0.2, 0.2}, SINGLE = {0};

    /** The turrets, in the order of the tail, dorsal and ventral seats and then the two automatic ones. */
    private static final AircraftTurret.Spec[] SPECS = {
            new AircraftTurret.Spec("tailGun", "TailGun", SEAT_TAIL, local(47.15, 3.5, 0), 2.25, SINGLE, 180, 60, -45, 45, 7, 6),
            new AircraftTurret.Spec("tDorsal", "DorsalGun", SEAT_DORSAL, local(8.4, 5.67, 0), 2.35, TWIN, 0, 180, -4, 85, 7, 6),
            new AircraftTurret.Spec("tVentral", "VentralGun", SEAT_VENTRAL, local(8.4, 1.01, 0), 2.35, TWIN, 0, 180, -85, 4, 7, 6),
            new AircraftTurret.Spec("tAutoTop", "AutoTop", -1, local(31.0, 5.67, 0), 2.35, TWIN, 180, 180, -4, 85, 9, 8),
            new AircraftTurret.Spec("tAutoBelly", "AutoBelly", -1, local(31.4, 1.01, 0), 2.35, TWIN, 180, 180, -85, 4, 9, 8),
    };

    private final AircraftTurret[] turrets = new AircraftTurret[SPECS.length];

    /** Where each turret should point (local blocks); zero sends it home. */
    @SuppressWarnings("unchecked")
    private static final EntityDataAccessor<Vector3f>[] AIM = new EntityDataAccessor[SPECS.length];
    /** Entity ids: "Marks" the pilot's marked targets, "Threats" what has attacked the aircraft. */
    private static final EntityDataAccessor<CompoundTag> TARGETS =
            SynchedEntityData.defineId(B52Entity.class, EntityDataSerializers.COMPOUND_TAG);

    static {
        for (int i = 0; i < AIM.length; i++) AIM[i] = SynchedEntityData.defineId(B52Entity.class, EntityDataSerializers.VECTOR3);
    }

    public B52Entity(EntityType<?> type, Level level) {
        super(type, level);
        for (int i = 0; i < turrets.length; i++) turrets[i] = new AircraftTurret(SPECS[i]);
    }

    public B52Entity(Level level, double x, double y, double z) {
        this(ModEntities.B52.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        for (EntityDataAccessor<Vector3f> aim : AIM) builder.define(aim, new Vector3f());
        builder.define(TARGETS, new CompoundTag());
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
            layTurrets();
        }
        for (int i = 0; i < turrets.length; i++) {
            Vector3f v = this.entityData.get(AIM[i]);
            turrets[i].tick(v.lengthSquared() < 1e-6f ? null : new Vec3(v));
        }
        tickMovingParts();
        if (this.level().isClientSide()) {
            engineSmoke();
            faceTheGuns();
        } else if (hasCrew()) for (int i = 0; i < turrets.length; i++) if (SPECS[i].seat() < 0) fireByItself(i);
    }

    private static final float RUNWAY_PITCH = -0.6f;

    /** The local player's seat last tick (client). */
    private int lastSeat = -1;

    /** Taking a gunner's seat turns the player to where its guns point: aft in the tail. */
    private void faceTheGuns() {
        int seat = -1;
        for (Entity e : this.getPassengers()) {
            if (!(e instanceof Player p) || !p.isLocalPlayer()) continue;
            seat = this.getSeatIndex(p);
            int i = turretOf(seat);
            if (seat == lastSeat || i < 0) continue;
            p.setYRot(this.getYRot() + SPECS[i].restYaw());
            p.yRotO = p.getYRot();
            p.setYHeadRot(p.getYRot());
            p.setXRot(0);
        }
        lastSeat = seat;
    }

    private boolean hasCrew() {
        return !this.isWreck() && !this.getPassengers().isEmpty();                // SBW's first passenger is only ever the pilot
    }

    public AircraftTurret[] turrets() {
        return turrets;
    }

    // ── Targets: marks and threats ──────────────────────────────────────────

    public static final int MAX_MARKS = 8;
    /** A mark lasts while its target is within this distance (blocks). */
    public static final double MARK_RANGE = 640;
    /** How long an attacker stays a target after its last attack (ticks). */
    private static final int THREAT_TICKS = 600;

    /** Marked entity ids, oldest first (server). */
    private final List<Integer> marks = new ArrayList<>();
    /** Attackers' entity ids and the tick each is forgotten at (server). */
    private final Map<Integer, Integer> threats = new LinkedHashMap<>();
    private boolean targetsChanged;

    public int[] marks() {
        return this.entityData.get(TARGETS).getIntArray("Marks");
    }

    public int[] threats() {
        return this.entityData.get(TARGETS).getIntArray("Threats");
    }

    /** The pilot marks ``target`` for the crew and the automatic turrets, or takes its mark off. */
    public void toggleMark(Player pilot, Entity target) {
        Entity root = target.getRootVehicle();
        Integer id = root.getId();
        if (marks.remove(id)) {
            targetsChanged = true;
            pilot.displayClientMessage(Component.translatable("tips.warfare_vehicles.mark_off", root.getDisplayName()), true);
            return;
        }
        if (!validTarget(root) || root.distanceTo(this) > MARK_RANGE) return;
        if (marks.size() >= MAX_MARKS) marks.remove(0);
        marks.add(id);
        targetsChanged = true;
        pilot.displayClientMessage(Component.translatable("tips.warfare_vehicles.mark_on", root.getDisplayName()), true);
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

    private void tickTargets() {
        if (this.tickCount % SCAN_INTERVAL == 0) {
            if (hasCrew()) watchForAttackers();
            if (marks.removeIf(id -> gone(this.level().getEntity(id)))) targetsChanged = true;
            Iterator<Map.Entry<Integer, Integer>> it = threats.entrySet().iterator();
            while (it.hasNext()) {
                Map.Entry<Integer, Integer> t = it.next();
                if (t.getValue() < this.tickCount || gone(this.level().getEntity(t.getKey()))) {
                    it.remove();
                    targetsChanged = true;
                }
            }
        }
        if (!targetsChanged) return;
        targetsChanged = false;
        CompoundTag tag = new CompoundTag();
        tag.putIntArray("Marks", marks);
        tag.putIntArray("Threats", new ArrayList<>(threats.keySet()));
        this.entityData.set(TARGETS, tag);
    }

    private boolean gone(@Nullable Entity e) {
        return !validTarget(e) || e.distanceTo(this) > MARK_RANGE;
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

    // ── Laying the turrets (server) ─────────────────────────────────────────

    /** What each gunner's crosshair is on, relative to the aircraft, and their locked target. */
    private final Vec3[] seatAim = new Vec3[SPECS.length];
    private final int[] seatLock = {-1, -1, -1, -1, -1};
    /** What each automatic turret is firing at. */
    private final int[] engaged = {-1, -1, -1, -1, -1};

    private static int turretOf(int seat) {
        for (int i = 0; i < SPECS.length; i++) if (SPECS[i].seat() == seat && seat >= 0) return i;
        return -1;
    }

    /** The turret ``seat`` mans, or null. */
    @Nullable
    public AircraftTurret turretAt(int seat) {
        int i = turretOf(seat);
        return i < 0 ? null : turrets[i];
    }

    /** The turret gunners and the pilot (whose cruise missiles fly to the crosshair). */
    @Override
    public boolean wantsAim(int seat) {
        return seat == SEAT_PILOT || turretOf(seat) >= 0;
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
        int i = turretOf(seat);
        if (i < 0) return;
        seatAim[i] = aim.subtract(this.position());
        seatLock[i] = locked == null ? -1 : locked.getId();
    }

    private void layTurrets() {
        Matrix4d inverse = null;
        for (int i = 0; i < turrets.length; i++) {
            Vec3 aim = SPECS[i].seat() >= 0 ? gunnersAim(i) : ownAim(i);
            Vector3f local = new Vector3f();
            if (aim != null) {
                if (inverse == null) inverse = new Matrix4d(this.getTransformFromString("Vehicle", 1f)).invert();
                Vector4d p = VehicleVecUtils.transformPosition(inverse, aim.x, aim.y, aim.z);
                local.set((float) p.x, (float) p.y, (float) p.z);
            }
            if (local.distanceSquared(this.entityData.get(AIM[i])) > 1e-4f) this.entityData.set(AIM[i], local);
        }
    }

    /** Beyond this the crosshair is on open sky and the guns simply point along it. */
    private static final double CROSSHAIR_RANGE = 600;

    @Nullable
    private Vec3 gunnersAim(int i) {
        Entity gunner = this.isWreck() ? null : this.getNthEntity(SPECS[i].seat());
        if (gunner == null) {
            seatAim[i] = null;
            seatLock[i] = -1;
            return null;
        }
        Entity locked = seatLock[i] < 0 ? null : this.level().getEntity(seatLock[i]);
        if (locked != null && locked.isAlive()) return intercept(i, locked);
        if (seatAim[i] == null) return null;
        Vec3 at = this.position().add(seatAim[i]);
        return seatAim[i].length() > CROSSHAIR_RANGE ? at : lead(i, at, Vec3.ZERO);
    }

    private Vec3 intercept(int i, Entity target) {
        Vec3 at = target instanceof WarshipEntity ? target.position().add(0, 1.5, 0) : target.getBoundingBox().getCenter();
        Vec3 v = new Vec3(target.getX() - target.xo, target.getY() - target.yo, target.getZ() - target.zo);
        if (v.lengthSqr() < 1e-6 || v.lengthSqr() > 400) v = target.getDeltaMovement();
        return lead(i, at, v);
    }

    /**
     * Where to point turret ``i`` so its shells meet something now at ``at`` and moving at ``v``:
     * as far ahead as it moves while they fly, and as far above as they drop.
     */
    private Vec3 lead(int i, Vec3 at, Vec3 v) {
        GunData data = this.getGunData(SPECS[i].weapon());
        if (data == null) return at;
        double speed = Math.max(1, data.get(GunProp.VELOCITY).doubleValue()), g = data.get(GunProp.GRAVITY).doubleValue();
        Vec3 from = world(turrets[i].muzzle(1f)), aim = at;
        for (int k = 0; k < 5; k++) {
            double t = aim.distanceTo(from) / speed;
            aim = at.add(v.scale(t)).add(0, 0.5 * g * t * Math.max(0, t - 1), 0);
        }
        return aim;
    }

    private Vec3 world(Vec3 p) {
        Vector4d w = VehicleVecUtils.transformPosition(this.getTransformFromString("Vehicle", 1f), p.x, p.y, p.z);
        return new Vec3(w.x, w.y, w.z);
    }

    // ── The automatic turrets (server) ──────────────────────────────────────

    /** They open fire inside this distance (blocks). */
    public static final double AUTO_RANGE = 220;
    private static final int PICK_INTERVAL = 5, AUTO_FIRE_INTERVAL = 2;

    @Nullable
    private Vec3 ownAim(int i) {
        if (!hasCrew()) {
            engaged[i] = -1;
            return null;
        }
        if ((this.tickCount + i) % PICK_INTERVAL == 0) engaged[i] = pickTarget(i);
        Entity target = engaged[i] < 0 ? null : this.level().getEntity(engaged[i]);
        return target == null || !target.isAlive() ? null : intercept(i, target);
    }

    /** The nearest marked target this turret can hit, or else the nearest attacker. */
    private int pickTarget(int i) {
        int best = nearest(i, marks);
        return best >= 0 ? best : nearest(i, threats.keySet());
    }

    private int nearest(int i, Iterable<Integer> ids) {
        Matrix4d inverse = null;
        int best = -1;
        double least = AUTO_RANGE;
        for (int id : ids) {
            Entity e = this.level().getEntity(id);
            if (!validTarget(e)) continue;
            double d = e.distanceTo(this) - (id == engaged[i] ? 20 : 0);          // stays on one rather than swapping
            if (d >= least) continue;
            if (inverse == null) inverse = new Matrix4d(this.getTransformFromString("Vehicle", 1f)).invert();
            Vec3 aim = intercept(i, e);
            Vector4d p = VehicleVecUtils.transformPosition(inverse, aim.x, aim.y, aim.z);
            Vec3 local = new Vec3(p.x, p.y, p.z);
            if (!turrets[i].covers(local) || !clearOfAirframe(world(SPECS[i].pivot().add(local.subtract(SPECS[i].pivot())
                    .normalize().scale(SPECS[i].length()))), aim) || !inSight(i, e)) continue;
            best = id;
            least = d;
        }
        return best;
    }

    /** No ground between turret ``i`` and ``target``. */
    private boolean inSight(int i, Entity target) {
        Vec3 to = target.getBoundingBox().getCenter();
        HitResult hit = this.level().clip(new ClipContext(world(SPECS[i].pivot()), to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        return hit.getType() == HitResult.Type.MISS || target.getBoundingBox().inflate(2).contains(hit.getLocation());
    }

    private static final int COUNT_INTERVAL = 10;

    private void fireByItself(int i) {
        if ((this.tickCount + i) % COUNT_INTERVAL == 0) {                      // SBW only counts the rounds of seats' weapons
            this.modifyGunData(SPECS[i].weapon(), data -> data.backupAmmoCount.set(data.countBackupAmmo(this)));
        }
        if (engaged[i] < 0 || this.tickCount % AUTO_FIRE_INTERVAL != 0 || !canFire(i)) return;
        GunData data = this.getGunData(SPECS[i].weapon());
        if (data == null || !data.canShoot(this.getAmmoSupplier())) return;
        LivingEntity shooter = null;                                           // its kills are the crew's
        for (Entity e : this.getPassengers()) if (shooter == null && e instanceof LivingEntity l) shooter = l;
        this.vehicleShoot(shooter, SPECS[i].weapon(), (Vec3) null);
    }

    // ── Firing ──────────────────────────────────────────────────────────────

    /** How far ahead of the muzzle the line of fire must be clear of the aircraft (blocks). */
    private static final double CLEAR_LINE = 45;

    /** Turret ``i`` points where it should and its own wings and tail are not in the way. */
    public boolean canFire(int i) {
        if (!turrets[i].laid()) return false;
        Vec3 from = world(turrets[i].muzzle(1f)), dir = world(turrets[i].muzzle(1f).add(turrets[i].direction(1f))).subtract(from);
        return clearOfAirframe(from, from.add(dir.scale(CLEAR_LINE)));
    }

    /** The same for the turret ``seat`` mans. */
    public boolean canFireFrom(int seat) {
        int i = turretOf(seat);
        return i >= 0 && canFire(i);
    }

    private boolean clearOfAirframe(Vec3 from, Vec3 to) {
        Vec3 way = to.subtract(from);
        if (way.length() > CLEAR_LINE) to = from.add(way.normalize().scale(CLEAR_LINE));
        for (OBB obb : this.getOBBs()) if (OBB.Companion.rayIntersect(obb, from, to) != null) return false;
        return true;
    }

    private static int turretWith(@Nullable String weapon) {
        for (int i = 0; i < SPECS.length; i++) if (SPECS[i].weapon().equals(weapon)) return i;
        return -1;
    }

    @Nullable
    private String weaponOf(@Nullable Entity e) {
        return e == null ? null : this.getGunName(this.getSeatIndex(e));
    }

    /** Guns wait until they bear, bombs until the bay is open; nothing is dropped on the runway. */
    @Override
    public boolean canShoot(LivingEntity living) {
        if (!super.canShoot(living)) return false;
        String weapon = weaponOf(living);
        if (WEAPON_BOMB.equals(weapon)) return bay >= 0.95f && !this.onGround();
        if (WEAPON_ALCM.equals(weapon)) return !this.onGround();
        int i = turretWith(weapon);
        return i < 0 || canFire(i);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        super.vehicleShoot(living, weaponName, missileAim(living, weaponName, null, targetPos));
        shot(weaponName);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        UUID target = missileTarget(weaponName, uuid);
        super.vehicleShoot(living, weaponName, target, missileAim(living, weaponName, target, targetPos));
        shot(weaponName);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = weaponOf(living);
        UUID target = missileTarget(weaponName, uuid);
        super.vehicleShoot(living, target, missileAim(living, weaponName, target, targetPos));
        shot(weaponName);
    }

    private void shot(@Nullable String weapon) {
        int i = turretWith(weapon);
        if (i >= 0) turrets[i].fired();
    }

    private int nextMark;

    /** Cruise missiles without a lock are shared out among the marked targets on the ground or at sea. */
    @Nullable
    private UUID missileTarget(@Nullable String weapon, @Nullable UUID locked) {
        if (locked != null || !WEAPON_ALCM.equals(weapon) || marks.isEmpty()) return locked;
        for (int k = 0; k < marks.size(); k++) {
            Entity e = this.level().getEntity(marks.get((nextMark + k) % marks.size()));
            if (!validTarget(e) || !onSurface(e)) continue;
            nextMark = (nextMark + k + 1) % marks.size();
            return e.getUUID();
        }
        return null;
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
        int i = turretWith(weaponName);
        if (i < 0) return super.getShootPos(weaponName, pt);
        Vec3 m = turrets[i].muzzle(pt);
        Vector4d w = VehicleVecUtils.transformPosition(this.getTransformFromString("Vehicle", pt), m.x, m.y, m.z);
        return new Vec3(w.x, w.y, w.z);
    }

    @Override
    public Vec3 getShootVec(String weaponName, float pt) {
        int i = turretWith(weaponName);
        if (i < 0) return super.getShootVec(weaponName, pt);
        Matrix4d t = this.getTransformFromString("Vehicle", pt);
        Vec3 d = turrets[i].direction(pt);
        Vector4d a = VehicleVecUtils.transformPosition(t, 0, 0, 0), b = VehicleVecUtils.transformPosition(t, d.x, d.y, d.z);
        return new Vec3(b.x - a.x, b.y - a.y, b.z - a.z).normalize();
    }

    @Override
    public Vec3 getShootPos(@Nullable Entity entity, float pt) {
        String w = weaponOf(entity);
        return turretWith(w) >= 0 ? getShootPos(w, pt) : super.getShootPos(entity, pt);
    }

    @Override
    public Vec3 getShootVec(@Nullable Entity entity, float pt) {
        String w = weaponOf(entity);
        return turretWith(w) >= 0 ? getShootVec(w, pt) : super.getShootVec(entity, pt);
    }

    @Override
    public Vec3 getShootPosForHud(@Nullable Entity entity, float pt) {
        String w = weaponOf(entity);
        return turretWith(w) >= 0 ? getShootPos(w, pt) : super.getShootPosForHud(entity, pt);
    }

    // ── Gunners' cameras (client) ───────────────────────────────────────────

    /** How far the F5 camera stands off the turret, along the gunner's line of sight. */
    private static final double GUNNER_VIEW = 9;

    /**
     * In first person a gunner looks out of the sight head just clear of the guns; in third person
     * from behind and above (or below) the turret. Both look wherever the gunner looks.
     */
    @Override
    public Vec3 getCameraPosition(float pt, Player player, boolean zoom, boolean firstPerson) {
        int i = turretOf(this.getSeatIndex(player));
        if (i < 0) return super.getCameraPosition(pt, player, zoom, firstPerson);
        double side = SPECS[i].seat() == SEAT_VENTRAL ? -1 : 1;
        boolean out = !zoom && !firstPerson;
        // the tail turret's sight sits behind the domes, its F5 view clear of the fin
        Vec3 eye = SPECS[i].pivot().add(i == 0 ? new Vec3(0, out ? 1.6 : 0.75, -1.1) : new Vec3(0, side * (out ? 2.2 : 0.62), 0));
        Vector4d w = VehicleVecUtils.transformPosition(this.getTransformFromString("Vehicle", pt), eye.x, eye.y, eye.z);
        Vec3 at = new Vec3(w.x, w.y, w.z);
        return out ? at.subtract(player.getViewVector(pt).scale(GUNNER_VIEW)) : at;
    }

    @Override
    public Vec2 getCameraRotation(float pt, Player player, boolean zoom, boolean firstPerson) {
        return turretOf(this.getSeatIndex(player)) < 0 ? super.getCameraRotation(pt, player, zoom, firstPerson)
                : new Vec2(player.getViewYRot(pt), player.getViewXRot(pt));
    }

    // ── Moving parts ────────────────────────────────────────────────────────
    // Worked out on each side from state both have, so nothing is synced for them.

    /** Landing gear (0 down, 1 up), bomb bay doors (0 shut, 1 open), flaps (1 down), airbrake and roll spoilers, wing flex (1 in flight). */
    private float gear, gearO, bay, bayO, flaps, flapsO, brake, brakeO, bank, bankO, flex, flexO;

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
        bay = Mth.approach(bay, bombing ? 1f : 0f, 0.06f);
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
