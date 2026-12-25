package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * AH-64E Apache. Its Longbow radar, switched with the system key, finds what is around it, puts the
 * sixteen most dangerous in order and hands Hellfires fired without a lock to them one after another.
 */
public class AH64Entity extends AttackHelicopterEntity {

    private static final EntityDataAccessor<Boolean> RADAR =
            SynchedEntityData.defineId(AH64Entity.class, EntityDataSerializers.BOOLEAN);
    /** "Ids", "Where" (three numbers each), "Next": the id the next Hellfire goes to. */
    private static final EntityDataAccessor<CompoundTag> CONTACTS =
            SynchedEntityData.defineId(AH64Entity.class, EntityDataSerializers.COMPOUND_TAG);

    private static final double RADAR_RANGE = 384, WHERE_UNIT = 8;
    private static final int MAX_CONTACTS = 16, SCAN_INTERVAL = 10;
    /** Hellfires are only given targets this far off the nose (cosine of the angle). */
    private static final double SECTOR = Math.cos(Math.toRadians(60));
    /** How fast the radar dome turns while it scans (radians a tick). */
    private static final float DOME_SPEED = 0.16f;

    /** The tick a Hellfire was last sent at each target (server). */
    private final Map<Integer, Integer> sentAt = new HashMap<>();
    private List<Integer> found = List.of();
    private float dome, domeO;

    public AH64Entity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public AH64Entity(Level level, double x, double y, double z) {
        this(ModEntities.AH64.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(RADAR, false);
        builder.define(CONTACTS, new CompoundTag());
    }

    @Override
    protected float groundAttitude() {
        return 4.87f;
    }

    @Override
    protected double mainWheels() {
        return 0.96;
    }

    @Override
    public void tick() {
        super.tick();
        domeO = dome;
        if (radarOn()) dome += DOME_SPEED;
        else if (dome != 0) {                                  // turns back to face forward
            dome = Mth.approach(dome % Mth.TWO_PI, 0, DOME_SPEED);
            if (domeO > dome + 1) domeO -= Mth.TWO_PI * (float) Math.floor(domeO / Mth.TWO_PI);
        }
        if (!this.level().isClientSide() && radarOn() && this.tickCount % SCAN_INTERVAL == 0) scan();
    }

    // ── Longbow radar ───────────────────────────────────────────────────────

    public boolean radarOn() {
        return this.entityData.get(RADAR);
    }

    @Override
    public boolean radarSeesGround() {
        return radarOn();
    }

    @Override
    public void togglePilotSystem(Player pilot) {
        if (this.isWreck()) return;
        this.entityData.set(RADAR, !radarOn());
        if (radarOn()) scan();
        else clear();
        pilot.displayClientMessage(Component.translatable(radarOn() ? "tips.warfare_vehicles.longbow_on" : "tips.warfare_vehicles.longbow_off"), true);
    }

    private void clear() {
        found = List.of();
        this.entityData.set(CONTACTS, new CompoundTag());
    }

    private void scan() {
        Entity crew = this.getFirstPassenger();
        if (crew == null || this.isWreck()) {
            this.entityData.set(RADAR, false);
            clear();
            return;
        }
        List<Entity> seen = new ArrayList<>(CrewTargets.search(this, crew, RADAR_RANGE));
        seen.sort(Comparator.<Entity, Boolean>comparing(e -> !(e instanceof VehicleEntity)).thenComparingDouble(this::distanceToSqr));
        if (seen.size() > MAX_CONTACTS) seen = seen.subList(0, MAX_CONTACTS);
        found = seen.stream().map(Entity::getId).toList();
        sentAt.keySet().retainAll(found);
        send();
    }

    private void send() {
        CompoundTag tag = new CompoundTag();
        int[] where = new int[found.size() * 3];
        for (int i = 0; i < found.size(); i++) {
            Entity e = this.level().getEntity(found.get(i));
            if (e == null) continue;
            Vec3 c = e.getBoundingBox().getCenter();
            where[i * 3] = (int) Math.round(c.x * WHERE_UNIT);
            where[i * 3 + 1] = (int) Math.round(c.y * WHERE_UNIT);
            where[i * 3 + 2] = (int) Math.round(c.z * WHERE_UNIT);
        }
        tag.putIntArray("Ids", found);
        tag.putIntArray("Where", where);
        Entity next = next();
        tag.putInt("Next", next == null ? -1 : next.getId());
        if (!tag.equals(this.entityData.get(CONTACTS))) this.entityData.set(CONTACTS, tag);
    }

    public int[] contacts() {
        return this.entityData.get(CONTACTS).getIntArray("Ids");
    }

    /** Where the ``i``-th contact was at the last sweep, for clients too far from it to know the entity itself. */
    @Nullable
    public Vec3 contactAt(int i) {
        int[] where = this.entityData.get(CONTACTS).getIntArray("Where");
        return where.length < i * 3 + 3 ? null
                : new Vec3(where[i * 3] / WHERE_UNIT, where[i * 3 + 1] / WHERE_UNIT, where[i * 3 + 2] / WHERE_UNIT);
    }

    /** Id of the contact the next unlocked Hellfire goes to, or -1. */
    public int nextTarget() {
        CompoundTag tag = this.entityData.get(CONTACTS);
        return tag.contains("Next") ? tag.getInt("Next") : -1;
    }

    /** Ahead and on the ground or at sea; each gets one before any gets a second, then in the radar's order. */
    @Nullable
    private Entity next() {
        Vec3 nose = this.getLookAngle();
        Entity best = null;
        int least = Integer.MAX_VALUE;
        for (int id : found) {
            Entity e = this.level().getEntity(id);
            if (!CrewTargets.valid(this, e) || !CrewTargets.onSurface(e)) continue;
            if (e.position().subtract(this.position()).normalize().dot(nose) < SECTOR) continue;
            int sent = sentAt.getOrDefault(id, -1);
            if (sent < least) {
                least = sent;
                best = e;
            }
        }
        return best;
    }

    @Nullable
    private UUID missileTarget(@Nullable String weapon, @Nullable UUID locked) {
        if (locked != null || this.level().isClientSide() || !WEAPON_HELLFIRE.equals(weapon) || !radarOn()) return locked;
        Entity target = next();
        if (target == null) return null;
        sentAt.put(target.getId(), this.tickCount);
        send();
        return target.getUUID();
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        super.vehicleShoot(living, weaponName, missileTarget(weaponName, uuid), targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        super.vehicleShoot(living, missileTarget(weaponOf(living), uuid), targetPos);
    }

    // ── For the renderer ────────────────────────────────────────────────────

    public float dome(float pt) {
        return Mth.lerp(pt, domeO, dome);
    }
}
