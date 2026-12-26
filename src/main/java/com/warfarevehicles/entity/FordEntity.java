package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.atsuishio.superbwarfare.tools.OBB;
import com.warfarevehicles.client.fx.WeaponFx;
import com.warfarevehicles.entity.DeckPlan.Pose;
import com.warfarevehicles.init.ModEntities;
import com.warfarevehicles.menu.CarrierDeckMenu;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.network.NetworkHooks;
import net.minecraft.world.SimpleMenuProvider;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4d;
import org.joml.Vector3d;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * USS Gerald R. Ford (CVN-78). Model, hitboxes and seats come from tools/ford.
 * <ul>
 *   <li>the helm only steers, and works the hangar doors and elevators;</li>
 *   <li>the weapons officer has the two Sea Sparrow and the two RAM launchers;</li>
 *   <li>the air boss runs the flight deck (FlightDeck): aircraft come up from their crates, park,
 *       and go to a catapult by themselves when their pilot opens the throttle;</li>
 *   <li>three Phalanx, a seat each; an empty one fires by itself at missiles coming for the ship
 *       and at whoever has attacked it;</li>
 *   <li>a gunner on each side for the 25 mm and .50 calibre guns.</li>
 * </ul>
 */
public class FordEntity extends GunnedDeckShip {

    public static final int SEAT_WEAPONS = 1, SEAT_AIR_BOSS = 2, SEAT_PHALANX = 3, SEAT_PORT = 6, SEAT_STARBOARD = 7;
    public static final String WEAPON_ESSM = "Essm", WEAPON_RAM = "Ram", WEAPON_PHALANX = "Phalanx";

    // ── Mounts (positions from tools/ford/ford_topside.py, metres) ──────────
    private static final double[] ONE_BARREL = {0.0};
    private static final double[] ESSM_LEFT = {-1.72, -0.86, 0.86, 1.72, -1.72, -0.86, 0.86, 1.72}, ESSM_UP = {0.5, 0.5, 0.5, 0.5, -0.5, -0.5, -0.5, -0.5};
    private static final double[] RAM_LEFT = new double[21], RAM_UP = new double[21];

    static {
        int n = 0;
        int[] rows = {4, 4, 5, 4, 4};
        for (int r = 0; r < rows.length; r++) {
            for (int k = 0; k < rows[r]; k++) {
                RAM_LEFT[n] = (k - (rows[r] - 1) / 2.0) * 0.35;
                RAM_UP[n++] = 0.68 - 0.34 * r;
            }
        }
    }

    private static final int ESSM = 0, RAM = 2, PHALANX = 4, MK38 = 7, M2 = 11;
    private static final double SHELL_SPEED = 25, SHELL_DROP = 0.03;
    public static final Mount[] MOUNTS = {
            essm(1, 70, 16.4, -21.6, 90), essm(2, 321.4, 17.5, 28, -90),
            ram(1, 61.4, 16.4, 20.6, -90), ram(2, 321.6, 17.5, -33.4, 90),
            phalanx(1, 61.6, 17, -22.6, 90), phalanx(2, 159, 16.2, 41.6, -90), phalanx(3, 329.4, 11.2, -17.4, 180),
            mk38(1, "Port", 30.2, 18.2, 18.6), mk38(2, "Starboard", 29.2, 18.2, -18.4), mk38(3, "Port", 321.6, 16.6, 35.6), mk38(4, "Starboard", 322.6, 16.6, -40.5),
            m2(1, "Port", 66, 18.7), m2(2, "Starboard", 66, -18.7), m2(3, "Port", 298, 37.2), m2(4, "Starboard", 309, -38.4)};

    private static Mount essm(int n, double d, double h, double w, float rest) {
        return new Mount(WEAPON_ESSM, SEAT_WEAPONS, d, h, w, 0, 2.35, 2.1, ESSM_LEFT, 6f, 5f, rest, 180f, -5f, 80f, 0, 0, -1, "move_essm" + n, "move_essmLauncher" + n);
    }

    private static Mount ram(int n, double d, double h, double w, float rest) {
        return new Mount(WEAPON_RAM, SEAT_WEAPONS, d, h, w, 0, 2.1, 1.6, RAM_LEFT, 9f, 7f, rest, 180f, -10f, 80f, 0, 0, -1, "move_ram" + n, "move_ramLauncher" + n);
    }

    private static Mount phalanx(int n, double d, double h, double w, float rest) {
        return new Mount(WEAPON_PHALANX + n, SEAT_PHALANX + n - 1, d, h, w, 0, 2.15, 2.5, ONE_BARREL, 14f, 11f, rest, 180f, -25f, 85f,
                SHELL_SPEED, SHELL_DROP, -1, "move_ciws" + n, "move_ciwsGun" + n);
    }

    private static Mount mk38(int n, String side, double d, double h, double w) {
        return new Mount("Mk38" + side, w > 0 ? SEAT_PORT : SEAT_STARBOARD, d, h, w, 0, 1.65, 3.0, ONE_BARREL, 4f, 3.5f, w > 0 ? -90f : 90f, 130f, -20f, 45f,
                20, 0.05, -1, "move_mk38" + n, "move_mk38Gun" + n);
    }

    private static Mount m2(int n, String side, double d, double w) {
        return new Mount("M2" + side, w > 0 ? SEAT_PORT : SEAT_STARBOARD, d, 19.2, w, 0, 0.25, 1.35, ONE_BARREL, 12f, 10f, w > 0 ? -90f : 90f, 110f, -35f, 70f,
                0, 0, -1, "move_m2" + n, "move_m2Gun" + n);
    }

    // ── Synced state ────────────────────────────────────────────────────────
    private static final EntityDataAccessor<CompoundTag> DECK = SynchedEntityData.defineId(FordEntity.class, EntityDataSerializers.COMPOUND_TAG);
    /** What each Phalanx is after by itself: an entity id, or -1. */
    private static final EntityDataAccessor<Integer> TRACKED1 = SynchedEntityData.defineId(FordEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> TRACKED2 = SynchedEntityData.defineId(FordEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> TRACKED3 = SynchedEntityData.defineId(FordEntity.class, EntityDataSerializers.INT);

    /** Made on first use: SBW calls into this class from its own constructor. */
    private FlightDeck deck;

    public FordEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public FlightDeck deck() {
        if (deck == null) deck = new FlightDeck(this);
        return deck;
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DECK, new CompoundTag());
        this.entityData.define(TRACKED1, -1);
        this.entityData.define(TRACKED2, -1);
        this.entityData.define(TRACKED3, -1);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.put("FlightDeck", deck().write(true));
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        deck().read(tag.getCompound("FlightDeck"), true);
    }

    void syncDeck(CompoundTag tag) {
        this.entityData.set(DECK, tag);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (!DECK.equals(key) || !this.level().isClientSide()) return;
        deck().read(this.entityData.get(DECK), false);
        if (this.tickCount < 5) deck().settle();
    }

    // ── Ship ────────────────────────────────────────────────────────────────

    /** What the two A1B reactors give each tick: the ship never needs charging. */
    private static final int REACTORS = 25000;

    /** Over 30 knots on four shafts; 100,000 t take their time to get there, and to turn. */
    private static final Handling HANDLING = new Handling(0.8, 0.22, 0.0011, 0.0007, 0.0013, 0.008f, 0.012f, 0.16f, 0.015f, 0.3, 0.35, 160);
    /** 333 m x 78 m, 12 m draught, mast 70 m up (1.5 m per block). */
    private static final Hull HULL = new Hull(112, 30, 8.5, 48);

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
        return 166;
    }

    @Override
    public Mount[] mounts() {
        return MOUNTS;
    }

    @Override
    protected Vec3 pad() {
        return local(DeckPlan.SPOTS[2].pose().d(), DeckPlan.FLIGHT, DeckPlan.SPOTS[2].pose().w());
    }

    @Override
    public int spawnerSeat() {
        return SEAT_AIR_BOSS;
    }

    @Override
    public int autoMountSeat() {
        return -1;                                               // boarded from the flight deck screen, or by hand
    }

    @Override
    public String dockName() {
        return "GERALD R. FORD";
    }

    @Override
    public ResourceLocation getVehicleItemIcon() {
        return new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    private static final ResourceLocation SILHOUETTE = new ResourceLocation("warfare_vehicles", "textures/gui/kill/gerald_r_ford.png");

    @Override
    public ResourceLocation getVehicleIcon() {
        return SILHOUETTE;
    }

    @Override
    public void toggleDoor(boolean side) {
        deck().toggle(side);
    }

    /** (Client) turning of each Phalanx's barrels, in radians and per tick: spun up by firing. */
    private final float[] spin = new float[3], spinO = new float[3], spinRate = new float[3];

    @Override
    protected void shotSeen(int i) {
        // the three fire in the same tick and only the last shot gets here: spin every one on a target
        for (int n = 0; n < 3; n++) if (i == PHALANX + n || i >= PHALANX && i < MK38 && alone(n) && this.entityData.get(tracked(n)) >= 0) spinRate[n] = 1.3f;
    }

    public float getBarrelSpin(int i, float pt) {
        return net.minecraft.util.Mth.lerp(pt, spinO[i], spin[i]);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            for (int i = 0; i < 3; i++) {
                spinO[i] = spin[i];
                spin[i] += spinRate[i];
                spinRate[i] = spinRate[i] < 0.02f ? 0 : spinRate[i] * 0.93f;
            }
            deck().tick();
            if (this.isInWater() && !this.isWreck()) WeaponFx.shipWake(this, this.getY() + 0.35, 100, 106, 12);
        }
    }

    @Override
    protected void serverTick() {
        super.serverTick();
        if (this.isWreck()) return;
        this.setEnergy(Math.min(this.getMaxEnergy(), this.getEnergy() + REACTORS));
        defend();
    }

    // ── Deck ────────────────────────────────────────────────────────────────

    private Vec3 place(double px, double py, double pz, float yawDeg, Pose p, double h) {
        Vec3 l = local(p.d(), h, p.w());
        double yaw = Math.toRadians(yawDeg), c = Math.cos(yaw), s = Math.sin(yaw);
        return new Vec3(px + l.x * c - l.z * s, py + l.y, pz + l.x * s + l.z * c);
    }

    /** World position of a place on board, ``h`` metres above the waterline. */
    public Vec3 deckToWorld(Pose p, double h) {
        return place(this.getX(), this.getY(), this.getZ(), this.getYRot(), p, h);
    }

    /** The same at the end of the previous tick. */
    Vec3 deckToWorldO(Pose p, double h) {
        return place(this.xo, this.yo, this.zo, this.yRotO, p, h);
    }

    /** Ship metres (d, w, h) of a world position. */
    Vec3 worldToDeck(Vec3 at) {
        double yaw = Math.toRadians(this.getYRot()), c = Math.cos(yaw), s = Math.sin(yaw), dx = at.x - this.getX(), dz = at.z - this.getZ();
        double m = metresPerBlock();
        return new Vec3(midship() - (dz * c - dx * s) * m, (dx * c + dz * s) * m, (at.y - this.getY()) * m - 0.3);
    }

    @Override
    protected void tickAttachedVehicle() {
        deck().tick();
    }

    @Override
    public void pinToPad() {
        deck().pin();
    }

    /** The ship holding ``e`` on its flight deck, or null (both sides). */
    @Nullable
    public static FordEntity holding(Entity e) {
        for (WarshipEntity w : WarshipCollision.ships(e.level())) {
            if (w instanceof FordEntity f && !f.isRemoved() && f.deck().of(e) != null) return f;
        }
        return null;
    }

    @Override
    protected boolean heldByShip(Entity e) {
        return deck().of(e) != null;
    }

    @Override
    protected boolean hullPassable(Entity e) {
        return super.hullPassable(e) || deck().passes(e);
    }

    /** A helicopter docks on the free spot nearest to it. */
    @Override
    protected Vec3 dockPoint(Entity heli) {
        int spot = heli instanceof VehicleEntity v ? deck().landingSpot(v) : -1;
        return spot < 0 ? new Vec3(this.getX(), this.getY() - 10000, this.getZ()) : deckToWorld(DeckPlan.SPOTS[spot].pose(), DeckPlan.FLIGHT);
    }

    @Override
    protected float dockYaw(Entity heli) {
        int spot = heli instanceof VehicleEntity v ? deck().landingSpot(v) : -1;
        return this.getYRot() + (spot < 0 ? 0 : DeckPlan.SPOTS[spot].pose().yaw());
    }

    /** What the docking brings in goes to the flight deck's own keeping. */
    @Override
    public void setAttachedVehicle(@Nullable VehicleEntity v) {
        if (v == null) {
            if (!this.level().isClientSide()) deck().releaseAll();
            return;
        }
        int spot = deck().landingSpot(v);
        if (spot >= 0) deck().take(v, DeckPlan.SPOTS[spot].pose(), spot);
    }

    int freeSlot() {
        for (int i = 0; i < this.getContainerSize(); i++) if (this.getItem(i).isEmpty()) return i;
        return -1;
    }

    /** Into the ship's inventory, or left in the hangar when that is full. */
    void stow(ItemStack crate) {
        int slot = freeSlot();
        if (slot >= 0) {
            this.setItem(slot, crate);
            return;
        }
        Vec3 at = deckToWorld(new Pose(190, 0, 0), DeckPlan.HANGAR + 1);
        this.level().addFreshEntity(new net.minecraft.world.entity.item.ItemEntity(this.level(), at.x, at.y, at.z, crate));
    }

    @Override
    protected boolean takesCrate(String type) {
        return EntityType.byString(type).map(t -> t.create(this.level())).filter(DeckPlan::isAircraft).isPresent();
    }

    @Override
    protected void openHelipadMenu(ServerPlayer player) {
        List<HeliCrate> crates = helicopterCrates();
        NetworkHooks.openScreen(player, new SimpleMenuProvider((id, inv, p) -> new CarrierDeckMenu(id, this.getId(), crates),
                Component.translatable("menu.warfare_vehicles.flight_deck")), (FriendlyByteBuf buf) -> CarrierDeckMenu.write(buf, this.getId(), crates));
    }

    /** A button of the flight deck screen. */
    public void deckOrder(ServerPlayer player, int order, int which) {
        if (this.isWreck() || which < 0) return;
        switch (order) {
            case CarrierDeckMenu.BRING_UP -> {
                if (which < this.getContainerSize()) deck().bringUp(player, which);
                openHelipadMenu(player);
            }
            case CarrierDeckMenu.STORE -> deck().strikeBelow(player, which);
            case CarrierDeckMenu.BOARD -> deck().board(player, which);
            default -> {
            }
        }
    }

    // ── Solid boxes that move ───────────────────────────────────────────────

    private List<OBB> solidFrom, solid;
    private int solidKey = -1;

    /** The last ten boxes of the data file: elevators, hangar doors, blast deflectors. */
    @Override
    public List<OBB> getOBBs() {
        List<OBB> all = super.getOBBs();
        int lifts = all.size() - 10;
        if (lifts < 0) return all;
        FlightDeck d = deck();
        int key = 0;
        for (int i = 0; i < 3; i++) key = key * 256 + Math.round(d.lift(i, 1f) * 200);
        for (int i = 0; i < 3; i++) key = key * 2 + (d.door(i, 1f) > 0.6f ? 1 : 0);
        for (int i = 0; i < 4; i++) key = key * 2 + (d.jbd(i, 1f) > 0.6f ? 1 : 0);
        if (all == solidFrom && key == solidKey) return solid;
        List<OBB> out = new ArrayList<>(all.subList(0, lifts));
        for (int i = 0; i < 3; i++) {
            OBB o = all.get(lifts + i);
            double drop = d.lift(i, 1f) * (DeckPlan.FLIGHT - DeckPlan.HANGAR) / metresPerBlock();
            out.add(drop <= 0 ? o : new OBB(new Vector3d(o.center.x, o.center.y - drop, o.center.z), o.extents(), o.rotation(), o.part));
        }
        for (int i = 0; i < 3; i++) if (d.door(i, 1f) <= 0.6f) out.add(all.get(lifts + 3 + i));
        for (int i = 0; i < 4; i++) if (d.jbd(i, 1f) > 0.6f) out.add(all.get(lifts + 6 + i));
        solidFrom = all;
        solidKey = key;
        solid = out;
        return out;
    }

    // ── Weapons ─────────────────────────────────────────────────────────────

    @Override
    public boolean wantsAim(int seat) {
        return seat == SEAT_WEAPONS || seat >= SEAT_PHALANX && seat <= SEAT_STARBOARD;
    }

    @Override
    protected int aimingSeats() {
        return SEAT_STARBOARD + 1;
    }

    @Override
    protected int missileSeat() {
        return SEAT_WEAPONS;
    }

    @Override
    protected boolean isMissile(int i) {
        return i < PHALANX;
    }

    @Override
    protected float blast(int i) {
        return i < MK38 ? 0.1f : i < M2 ? 0.2f : 0.12f;
    }

    /** Seats with two weapons lay the ones selected; the others go back to rest. */
    @Override
    protected boolean manned(int i) {
        return MOUNTS[i].weapon().equals(this.getGunName(MOUNTS[i].seat()));
    }

    @Override
    public double aaShellSpeed(int seat) {
        return seat >= SEAT_PHALANX && seat < SEAT_PORT ? SHELL_SPEED : 0;
    }

    @Override
    protected Vec3 localMuzzle(int i, int b, float yaw, float elev) {
        Vec3 p = super.localMuzzle(i, b, yaw, elev);
        return i >= PHALANX ? p : p.add(localDir(yaw, elev + 90f).scale((i < RAM ? ESSM_UP : RAM_UP)[b] / metresPerBlock()));
    }

    /** The launchers fire over the deck and the island: raised until the way ahead is clear. */
    @Override
    protected Vec3 mountAim(int i, Vec3 aim) {
        if (!isMissile(i)) return aim;
        Matrix4d t = this.getTransformFromString("Vehicle", 1f);
        Vec3 from = toWorld(t, pivotLocal(i).add(0, 1.6, 0)), to = aim.subtract(from);
        double flat = Math.hypot(to.x, to.z), elev = Math.toDegrees(Math.atan2(to.y, flat));
        if (flat < 1e-3) return aim;
        for (double e = Math.max(elev, -5); e < 80; e += 5) {
            double r = Math.toRadians(e);
            Vec3 dir = new Vec3(to.x / flat * Math.cos(r), Math.sin(r), to.z / flat * Math.cos(r));
            if (clearOfHull(from.add(dir), dir, 42)) return from.add(dir.scale(Math.max(to.length(), 64)));
        }
        return aim;
    }

    /** Both missiles home on something in the air: they need a locked target there. */
    @Override
    protected boolean refuse(@Nullable LivingEntity living, @Nullable String weapon, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (!WEAPON_ESSM.equals(weapon) && !WEAPON_RAM.equals(weapon)) return false;
        Entity target = uuid == null ? null
                : this.level() instanceof ServerLevel sl ? sl.getEntity(uuid) : EntityFindUtil.findEntity(this.level(), uuid.toString());
        if (target != null && !target.onGround() && !target.isInWater()) return false;
        if (living instanceof Player p) p.displayClientMessage(Component.translatable("tips.warfare_vehicles.ship_air_lock"), true);
        return true;
    }

    /** SRBOC launchers on the island (metres: station, height, half-breadth). */
    private static final double[][] SRBOC = {{246, 41, -22}, {246, 41, -34}, {258, 41, -24}, {258, 41, -32}};

    @Override
    protected double[][] decoyTubes() {
        return SRBOC;
    }

    // ── The Phalanx on their own ────────────────────────────────────────────

    /** They open fire inside this distance (blocks), and turn to a target somewhat earlier. */
    private static final double FIRE_RANGE = 130, TRACK_RANGE = 200;
    /** How long an attacker stays a target after its last attack (ticks). */
    private static final int GRUDGE_TICKS = 600;
    private final Map<Integer, Integer> attackers = new HashMap<>();

    private static EntityDataAccessor<Integer> tracked(int n) {
        return n == 0 ? TRACKED1 : n == 1 ? TRACKED2 : TRACKED3;
    }

    private boolean alone(int n) {
        return this.getNthEntity(SEAT_PHALANX + n) == null;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        Entity by = source.getEntity();
        if (!this.level().isClientSide() && by != null && amount > 0 && CrewTargets.valid(this, by.getRootVehicle())) {
            attackers.put(by.getRootVehicle().getId(), this.tickCount + GRUDGE_TICKS);
        }
        return super.hurt(source, amount);
    }

    @Nullable
    @Override
    protected Vec3 autoAim(int i) {
        int n = i - PHALANX;
        if (n < 0 || n > 2 || !alone(n)) return null;
        int id = this.entityData.get(tracked(n));
        Entity e = id < 0 ? null : this.level().getEntity(id);
        return e == null || !e.isAlive() ? null : meet(i, e);
    }

    /** Where shells fired now from mount ``i`` meet ``e``. */
    private Vec3 meet(int i, Entity e) {
        Vec3 at = e.getBoundingBox().getCenter(), v = new Vec3(e.getX() - e.xo, e.getY() - e.yo, e.getZ() - e.zo), from = muzzle(i, 0, 1f), aim = at;
        for (int k = 0; k < 3; k++) aim = at.add(v.scale(aim.distanceTo(from) / SHELL_SPEED));
        return aim;
    }

    private void defend() {
        if (this.tickCount % 20 == 0) attackers.values().removeIf(t -> t < this.tickCount);
        boolean look = this.tickCount % 3 == 0;
        List<MissileProjectile> missiles = look && (alone(0) || alone(1) || alone(2)) ? threats() : List.of();
        for (int n = 0; n < 3; n++) {
            int id = this.entityData.get(tracked(n));
            if (!alone(n)) {
                if (id >= 0) this.entityData.set(tracked(n), -1);
                continue;
            }
            if (look) {
                int next = pick(n, missiles, id);
                if (next != id) this.entityData.set(tracked(n), id = next);
            }
            Entity target = id < 0 ? null : this.level().getEntity(id);
            if (target == null || !target.isAlive() || !mountBears(PHALANX + n)) continue;
            if (target.distanceToSqr(muzzle(PHALANX + n, 0, 1f)) > FIRE_RANGE * FIRE_RANGE) continue;
            String weapon = WEAPON_PHALANX + (n + 1);
            GunData data = this.getGunData(weapon);
            if (data == null) continue;
            if (this.tickCount % 10 == 0 || data.backupAmmoCount.get() <= 0) this.modifyGunData(weapon, d -> d.backupAmmoCount.set(d.countBackupAmmo(this)));
            if (data.canShoot(this.getAmmoSupplier())) this.vehicleShoot(null, weapon, (Vec3) null);
        }
    }

    /** Missiles first, then attackers; the nearest one this mount can fire at clear of the ship. */
    private int pick(int n, List<MissileProjectile> missiles, int now) {
        int best = nearest(n, missiles, now);
        if (best >= 0) return best;
        List<Entity> others = new ArrayList<>();
        for (int id : attackers.keySet()) {
            Entity e = this.level().getEntity(id);
            if (CrewTargets.valid(this, e)) others.add(e);
        }
        return nearest(n, others, now);
    }

    private int nearest(int n, List<? extends Entity> targets, int now) {
        Vec3 pivot = toWorld(this.getTransformFromString("Vehicle", 1f), pivotLocal(PHALANX + n).add(0, 1.45, 0));
        int best = -1;
        double least = TRACK_RANGE;
        for (Entity e : targets) {
            Vec3 to = e.getBoundingBox().getCenter().subtract(pivot);
            double dist = to.length() - (e.getId() == now ? 25 : 0);          // stays on one rather than swapping
            if (dist >= least || to.lengthSqr() < 1) continue;
            Vec3 dir = to.normalize();
            if (!clearOfHull(pivot.add(dir.scale(1.8)), dir, Math.min(40, to.length()))) continue;
            best = e.getId();
            least = dist;
        }
        return best;
    }
}
