package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.DeckPlan.Pose;
import com.warfarevehicles.entity.DeckPlan.Spot;
import com.warfarevehicles.entity.DeckPlan.Way;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * What goes on aboard the Gerald R. Ford's flight deck: aircraft parked, moved between their spots,
 * the elevators and the catapults, launched, and stopped by the arresting wires.
 * <p>
 * The server decides what each aircraft does (its phase); where it is follows from the phase and how
 * long it has run, so every client works that out itself and draws it glued to its own copy of the
 * ship. A pilot's own client moves their aircraft, as it does in flight.
 */
public final class FlightDeck {

    public enum Phase {
        PARKED, HELD, ROLL_OUT, LIFT_UP, TAXI, TO_CATAPULT, HOOKED, LAUNCH, ARREST, TO_ELEVATOR, LIFT_DOWN, ROLL_IN
    }

    /** One aircraft the deck has hold of. */
    public static final class Craft {
        final UUID id;
        private Phase phase = Phase.HELD;
        /** Parking spot it is on or going to, catapult, elevator or wire it uses; -1 for none. */
        private int spot = -1, cat = -1, elevator = -1, wire = -1;
        private Pose from = new Pose(0, 0, 0), to = from;
        private double fromH = DeckPlan.FLIGHT, speed;
        private int age, missing, settle, idle;
        @Nullable
        private Way way;
        @Nullable
        private VehicleEntity entity;
        private boolean mine;                              // (client) its start was taken from where this client has it

        Craft(UUID id) {
            this.id = id;
        }

        public Phase phase() {
            return phase;
        }

        public int spot() {
            return spot;
        }

        @Nullable
        public VehicleEntity entity() {
            return entity;
        }
    }

    /** A crate on its way up: the elevator (-1: waiting for one) goes down for it, then the aircraft rolls out onto it. */
    private record Order(int elevator, int spot, ItemStack crate) {
    }

    private static final int ROLL_TICKS = 90, CHARGE_TICKS = 22;
    private static final float LIFT_TICKS = 100, DOOR_TICKS = 50, JBD_TICKS = 18;
    /** Room (metres) the wires stop an aircraft in. */
    private static final double RUN_OUT = 54;
    /** Metres per tick the shuttle runs back at. */
    private static final double SHUTTLE_RETURN = 1.4;

    private final FordEntity ship;
    private final List<Craft> crafts = new ArrayList<>();
    private final List<Order> orders = new ArrayList<>();
    private boolean changed;
    /** Elevators and doors as the helm has set them. */
    private boolean liftsDown, doorsOpen;
    private int down, open;                                // what they are doing: a bit each
    private final float[] lift = new float[3], liftO = new float[3], door = new float[3], doorO = new float[3];
    private final float[] jbd = new float[4], jbdO = new float[4];
    private final double[] shuttle = new double[4], shuttleO = new double[4];
    /** Where each wire is pulled out to (metres d, w), and how far (0 .. 1). */
    private final double[][] hook = new double[3][2];
    private final float[] pull = new float[3], pullO = new float[3];
    /** Aircraft just launched: the bow lets them through (ticks left). */
    private final Map<UUID, Integer> leaving = new HashMap<>();
    private final Map<UUID, Vec3> approach = new HashMap<>();

    FlightDeck(FordEntity ship) {
        this.ship = ship;
    }

    // ── What others ask ─────────────────────────────────────────────────────

    public List<Craft> crafts() {
        return crafts;
    }

    @Nullable
    public Craft of(Entity e) {
        for (Craft c : crafts) if (c.id.equals(e.getUUID())) return c;
        return null;
    }

    boolean passes(Entity e) {
        return leaving.containsKey(e.getUUID()) || of(e) != null;
    }

    public float lift(int i, float pt) {
        return Mth.lerp(pt, liftO[i], lift[i]);
    }

    public float door(int i, float pt) {
        return Mth.lerp(pt, doorO[i], door[i]);
    }

    public float jbd(int i, float pt) {
        return Mth.lerp(pt, jbdO[i], jbd[i]);
    }

    public double shuttle(int i, float pt) {
        return Mth.lerp(pt, shuttleO[i], shuttle[i]);
    }

    public float pull(int i, float pt) {
        return Mth.lerp(pt, pullO[i], pull[i]);
    }

    public double[] hook(int i) {
        return hook[i];
    }

    private Level level() {
        return ship.level();
    }

    private boolean spotTaken(int spot) {
        for (Craft c : crafts) if (c.spot == spot) return true;
        for (Order o : orders) if (o.spot == spot) return true;
        return false;
    }

    private boolean elevatorTaken(int e) {
        for (Craft c : crafts) if (c.elevator == e) return true;
        for (Order o : orders) if (o.elevator == e) return true;
        return spotTaken(DeckPlan.ELEVATOR_SPOT[e]);
    }

    /** The free spot nearest ``heli``, or -1. */
    int landingSpot(VehicleEntity heli) {
        double[] size = DeckPlan.size(heli);
        int best = -1;
        double least = Double.MAX_VALUE;
        for (int i = 0; i < DeckPlan.SPOTS.length; i++) {
            if (!DeckPlan.fits(i, size) || spotTaken(i)) continue;
            int e = DeckPlan.SPOTS[i].elevator();
            if (e >= 0 && (down >> e & 1 | (lift[e] > 0 ? 1 : 0)) != 0) continue;
            double d = ship.deckToWorld(DeckPlan.SPOTS[i].pose(), DeckPlan.FLIGHT).distanceToSqr(heli.position());
            if (d < least) {
                least = d;
                best = i;
            }
        }
        return best;
    }

    // ── Synced and saved ────────────────────────────────────────────────────

    CompoundTag write(boolean save) {
        CompoundTag tag = new CompoundTag();
        ListTag list = new ListTag();
        for (Craft c : crafts) {
            CompoundTag t = new CompoundTag();
            t.putUUID("Id", c.id);
            t.putByte("Phase", (byte) c.phase.ordinal());
            t.putIntArray("At", new int[]{c.spot, c.cat, c.elevator, c.wire, c.age});
            t.put("From", pose(c.from));
            t.put("To", pose(c.to));
            t.putDouble("H", c.fromH);
            t.putDouble("Speed", c.speed);
            list.add(t);
        }
        tag.put("Crafts", list);
        tag.putInt("Down", down);
        tag.putInt("Open", open);
        if (save) {
            tag.putBoolean("LiftsDown", liftsDown);
            tag.putBoolean("DoorsOpen", doorsOpen);
            ListTag up = new ListTag();
            for (Order o : orders) {
                CompoundTag t = new CompoundTag();
                t.putInt("Elevator", o.elevator);
                t.putInt("Spot", o.spot);
                t.put("Crate", o.crate.saveOptional(ship.registryAccess()));
                up.add(t);
            }
            tag.put("Orders", up);
        }
        return tag;
    }

    private static CompoundTag pose(Pose p) {
        CompoundTag t = new CompoundTag();
        t.putDouble("d", p.d());
        t.putDouble("w", p.w());
        t.putFloat("y", p.yaw());
        return t;
    }

    private static Pose pose(CompoundTag t) {
        return new Pose(t.getDouble("d"), t.getDouble("w"), t.getFloat("y"));
    }

    void read(CompoundTag tag, boolean saved) {
        List<Craft> old = new ArrayList<>(crafts);
        crafts.clear();
        for (Tag e : tag.getList("Crafts", Tag.TAG_COMPOUND)) {
            CompoundTag t = (CompoundTag) e;
            Craft c = new Craft(t.getUUID("Id"));
            c.phase = Phase.values()[Mth.clamp(t.getByte("Phase"), 0, Phase.values().length - 1)];
            int[] at = t.getIntArray("At");
            if (at.length < 5) continue;
            c.spot = at[0];
            c.cat = at[1];
            c.elevator = at[2];
            c.wire = at[3];
            c.age = at[4];
            c.from = pose(t.getCompound("From"));
            c.to = pose(t.getCompound("To"));
            c.fromH = t.getDouble("H");
            c.speed = t.getDouble("Speed");
            if (!intact(c)) continue;                                 // damaged save: the deck takes it in again
            plan(c);
            for (Craft o : old) {
                if (!o.id.equals(c.id)) continue;
                c.entity = o.entity;
                if (o.phase == c.phase && o.spot == c.spot && o.cat == c.cat && o.elevator == c.elevator) {      // still at it: on as it was
                    c.age = Math.abs(o.age - c.age) > 20 ? c.age : o.age;
                    c.from = o.from;
                    c.fromH = o.fromH;
                    c.speed = o.speed;
                    c.mine = o.mine;
                    plan(c);
                }
            }
            crafts.add(c);
        }
        // a launch the server has already seen off still has to run out here
        if (!saved) for (Craft o : old) if (o.phase == Phase.LAUNCH && o.age < launchTicks(o) && ofId(o.id) == null) crafts.add(o);
        down = tag.getInt("Down");
        open = tag.getInt("Open");
        if (!saved) return;
        liftsDown = tag.getBoolean("LiftsDown");
        doorsOpen = tag.getBoolean("DoorsOpen");
        for (int i = 0; i < 3; i++) {
            lift[i] = liftO[i] = down >> i & 1;
            door[i] = doorO[i] = open >> i & 1;
        }
        orders.clear();
        for (Tag e : tag.getList("Orders", Tag.TAG_COMPOUND)) {
            CompoundTag t = (CompoundTag) e;
            orders.add(new Order(t.getInt("Elevator"), t.getInt("Spot"), ItemStack.parseOptional(ship.registryAccess(), t.getCompound("Crate"))));
        }
        changed = true;
    }

    /** On joining, elevators and doors are where they should be rather than on their way. */
    void settle() {
        for (int i = 0; i < 3; i++) {
            lift[i] = liftO[i] = down >> i & 1;
            door[i] = doorO[i] = open >> i & 1;
        }
    }

    @Nullable
    private Craft ofId(UUID id) {
        for (Craft c : crafts) if (c.id.equals(id)) return c;
        return null;
    }

    // ── Where an aircraft is ────────────────────────────────────────────────

    /** Whether ``c`` has the spot, catapult or elevator its phase works with. */
    private static boolean intact(Craft c) {
        boolean spot = c.spot >= 0 && c.spot < DeckPlan.SPOTS.length, cat = c.cat >= 0 && c.cat < DeckPlan.CATAPULTS,
                elevator = c.elevator >= 0 && c.elevator < 3;
        return c.cat < DeckPlan.CATAPULTS && c.elevator < 3 && c.wire < 3 && switch (c.phase) {
            case PARKED, TAXI -> spot;
            case ROLL_OUT, LIFT_UP -> spot && elevator;
            case TO_CATAPULT, HOOKED -> cat;
            case LAUNCH -> cat && c.speed > 0;
            case TO_ELEVATOR, LIFT_DOWN, ROLL_IN -> elevator;
            case HELD, ARREST -> true;
        };
    }

    private static void plan(Craft c) {
        c.way = switch (c.phase) {
            case TAXI -> DeckPlan.toSpot(c.from, DeckPlan.SPOTS[c.spot]);
            case TO_ELEVATOR -> DeckPlan.toSpot(c.from, DeckPlan.SPOTS[DeckPlan.ELEVATOR_SPOT[c.elevator]]);
            case TO_CATAPULT -> DeckPlan.toCatapult(c.from, c.cat);
            default -> null;
        };
    }

    private void phase(Craft c, Phase phase) {
        if (c.phase != Phase.HELD || c.age > 0) {
            c.from = poseOf(c, c.age);
            c.fromH = DeckPlan.FLIGHT;
        }
        c.phase = phase;
        c.age = 0;
        c.idle = 0;
        plan(c);
        changed = true;
    }

    static int launchTicks(Craft c) {
        return CHARGE_TICKS + (int) Math.ceil(2 * DeckPlan.stroke(c.cat) / (c.speed * DeckPlan.SCALE));
    }

    private static double launchRun(Craft c, int age) {
        int t = age - CHARGE_TICKS, end = launchTicks(c) - CHARGE_TICKS;
        return t <= 0 ? 0 : DeckPlan.stroke(c.cat) * Math.min(1, (double) t * t / ((double) end * end));      // an even pull all the way
    }

    private static double runOut(Craft c) {
        return Math.hypot(c.to.d() - c.from.d(), c.to.w() - c.from.w());
    }

    private static int arrestTicks(Craft c) {
        return Mth.clamp((int) Math.ceil(2 * runOut(c) / Math.max(0.1, c.speed)), 10, 120);
    }

    private Pose poseOf(Craft c, int age) {
        age = Math.max(0, age);
        return switch (c.phase) {
            case PARKED -> DeckPlan.SPOTS[c.spot].pose();
            case HELD -> c.from;
            case TAXI, TO_ELEVATOR, TO_CATAPULT -> c.way == null ? c.from : c.way.at(age);
            case HOOKED -> DeckPlan.onCat(c.cat, 0);
            case LAUNCH -> DeckPlan.onCat(c.cat, launchRun(c, age));
            case LIFT_UP, LIFT_DOWN -> DeckPlan.SPOTS[DeckPlan.ELEVATOR_SPOT[c.elevator]].pose();
            case ROLL_OUT, ROLL_IN -> {
                Pose on = DeckPlan.SPOTS[DeckPlan.ELEVATOR_SPOT[c.elevator]].pose();
                double t = Mth.clamp((double) age / ROLL_TICKS, 0, 1), k = t * t * (3 - 2 * t);
                yield new Pose(on.d(), on.w() * (c.phase == Phase.ROLL_OUT ? k : 1 - k), on.yaw());
            }
            case ARREST -> {
                double t = Math.min(1, (double) age / arrestTicks(c)), k = t * (2 - t);
                yield new Pose(Mth.lerp(k, c.from.d(), c.to.d()), Mth.lerp(k, c.from.w(), c.to.w()), Mth.rotLerp((float) k, c.from.yaw(), c.to.yaw()));
            }
        };
    }

    private double heightOf(Craft c, int age, boolean before) {
        return switch (c.phase) {
            case ROLL_OUT, ROLL_IN -> DeckPlan.HANGAR;
            case LIFT_UP, LIFT_DOWN -> Mth.lerp(before ? liftO[c.elevator] : lift[c.elevator], DeckPlan.FLIGHT, DeckPlan.HANGAR);
            case ARREST -> Mth.lerp(Mth.clamp(age / 8.0, 0, 1), c.fromH, DeckPlan.FLIGHT);
            default -> DeckPlan.FLIGHT;
        };
    }

    // ── Tick (both sides) ───────────────────────────────────────────────────

    void tick() {
        leaving.replaceAll((k, v) -> v - 1);
        leaving.values().removeIf(v -> v <= 0);
        for (int i = 0; i < 3; i++) {
            liftO[i] = lift[i];
            doorO[i] = door[i];
            pullO[i] = pull[i];
            lift[i] = Mth.approach(lift[i], down >> i & 1, 1 / LIFT_TICKS);
            door[i] = Mth.approach(door[i], open >> i & 1, 1 / DOOR_TICKS);
            pull[i] = Mth.approach(pull[i], 0, 0.03f);
        }
        boolean[] busy = new boolean[4];
        for (int i = 0; i < 4; i++) {
            jbdO[i] = jbd[i];
            shuttleO[i] = shuttle[i];
        }
        for (Craft c : crafts) {
            c.age++;
            if (c.cat >= 0 && (c.phase == Phase.HOOKED || c.phase == Phase.LAUNCH)) busy[c.cat] = true;
            if (c.phase == Phase.LAUNCH) shuttle[c.cat] = launchRun(c, c.age);
            if (c.phase == Phase.ARREST && c.wire >= 0) {
                Pose p = poseOf(c, c.age);
                double r = Math.toRadians(p.yaw());                     // caught by the hook under its tail
                hook[c.wire][0] = p.d() + 6 * Math.cos(r);
                hook[c.wire][1] = p.w() + 6 * Math.sin(r);
                pull[c.wire] = 1;
            }
        }
        for (int i = 0; i < 4; i++) {
            jbd[i] = Mth.approach(jbd[i], busy[i] ? 1 : 0, 1 / JBD_TICKS);
            if (!launching(i)) shuttle[i] = Math.max(0, shuttle[i] - SHUTTLE_RETURN);
        }
        if (level().isClientSide()) return;
        serverTick();
    }

    private boolean launching(int cat) {
        for (Craft c : crafts) if (c.phase == Phase.LAUNCH && c.cat == cat) return true;
        return false;
    }

    // ── Clients: holding what they see ──────────────────────────────────────

    /** After every entity has ticked: puts each aircraft where the deck has it, as this client sees the ship. */
    void pin() {
        if (ship.isWreck()) return;
        for (Iterator<Craft> it = crafts.iterator(); it.hasNext(); ) {
            Craft c = it.next();
            if (c.entity == null || c.entity.isRemoved()) {
                c.entity = ship.tickCount % 5 == 0 ? ship.findVehicle(c.id.toString(), true) : null;
                if (c.entity == null) continue;
            }
            VehicleEntity v = c.entity;
            if (v.isWreck() || v.getHealth() <= 0f) continue;
            if (c.phase == Phase.ARREST && !c.mine && c.age <= 5) {     // from where it is here, at the speed it has here
                c.mine = true;
                Vec3 at = ship.worldToDeck(v.position()), step = v.position().subtract(v.xo, v.yo, v.zo);
                c.from = new Pose(at.x, at.y, Mth.wrapDegrees(v.getYRot() - ship.getYRot()));
                c.fromH = at.z;
                c.speed = Math.max(0.3, step.subtract(ship.shipStep).horizontalDistance() * DeckPlan.SCALE);
                c.age = 0;
            }
            if (c.phase == Phase.LAUNCH && c.age >= launchTicks(c)) {
                letFly(c, v);
                it.remove();
                continue;
            }
            hold(c, v, true);
        }
    }

    /** Glues ``v`` to its place; a helicopter with its rotors turning only sideways and from below. */
    private void hold(Craft c, VehicleEntity v, boolean client) {
        Pose p = poseOf(c, c.age), o = poseOf(c, c.age - 1);
        Vec3 at = ship.deckToWorld(p, heightOf(c, c.age, false));
        float yaw = ship.getYRot() + p.yaw();
        boolean rising = lifting(c, v) && v.getY() > at.y;
        v.setPos(at.x, rising ? v.getY() : at.y, at.z);
        v.setDeltaMovement(rising ? new Vec3(0, v.getDeltaMovement().y, 0) : Vec3.ZERO);
        v.setYRot(yaw);
        if (!rising) {
            v.setXRot(Mth.approach(v.getXRot(), 0f, 2f));
            v.setZRot(Mth.approach(v.getRoll(), 0f, 3f));
            v.setOnGround(true);
        }
        if (!client) return;
        Vec3 was = ship.deckToWorldO(o, heightOf(c, c.age - 1, true));
        v.xo = v.xOld = was.x;
        v.zo = v.zOld = was.z;
        if (!rising) v.yo = v.yOld = was.y;
        v.yRotO = yaw - Mth.wrapDegrees(yaw - (ship.yRotO + o.yaw()));
        Entity pilot = v.getFirstPassenger();
        float turn = Mth.wrapDegrees(yaw - v.yRotO);
        if (pilot instanceof Player player && player.isLocalPlayer() && c.phase != Phase.ARREST && Math.abs(turn) < 10) {
            player.setYRot(player.getYRot() + turn);                    // the view turns with the aircraft
            player.yRotO += turn;
        }
    }

    private static boolean lifting(Craft c, VehicleEntity v) {
        return (c.phase == Phase.PARKED || c.phase == Phase.HELD) && c.settle <= 0 && FlightDeckShip.isHelicopter(v)
                && v.getEntityData().get(VehicleEntity.POWER) > 0f;
    }

    /** Off the end of the catapult at its speed, engine at full power. */
    private void letFly(Craft c, VehicleEntity v) {
        double yaw = Math.toRadians(ship.getYRot() + DeckPlan.onCat(c.cat, 0).yaw());
        v.setDeltaMovement(new Vec3(-Math.sin(yaw) * c.speed, 0.12, Math.cos(yaw) * c.speed).add(ship.shipStep));
        v.setNoGravity(false);
        v.getEntityData().set(VehicleEntity.POWER, 1f);
        v.setOnGround(false);
        leaving.put(c.id, 60);
    }

    // ── Server ──────────────────────────────────────────────────────────────

    private void serverTick() {
        if (ship.isWreck()) {
            releaseAll();
            return;
        }
        watchApproach();
        if (ship.tickCount % 10 == 0) adopt();
        for (Craft c : new ArrayList<>(crafts)) {
            VehicleEntity v = c.entity;
            if (v == null || v.isRemoved()) {
                boolean gone = v != null && v.getRemovalReason() != null && v.getRemovalReason().shouldDestroy();
                v = c.entity = gone ? null : ship.findVehicle(c.id.toString(), true);
                if (v == null) {
                    Vec3 at = ship.deckToWorld(poseOf(c, c.age), DeckPlan.FLIGHT);
                    boolean here = level() instanceof ServerLevel sl && sl.isPositionEntityTicking(BlockPos.containing(at));
                    c.age--;                                                // waits for it (its chunk may still be loading)
                    if (gone || here && ++c.missing > 100) drop(c, null);
                    continue;
                }
                c.missing = 0;
            }
            if (v.isWreck() || v.getHealth() <= 0f) drop(c, v);
            else step(c, v);
        }
        for (Order o : new ArrayList<>(orders)) carryOut(o);
        machinery();
        if (changed) {
            changed = false;
            ship.syncDeck(write(false));
        }
    }

    private void drop(Craft c, @Nullable VehicleEntity v) {
        if (v != null) v.setNoGravity(false);
        crafts.remove(c);
        changed = true;
    }

    void releaseAll() {
        for (Craft c : new ArrayList<>(crafts)) drop(c, c.entity);
        for (Order o : orders) ship.stow(o.crate);
        orders.clear();
    }

    /** What the elevators and doors do now: the deck crew's work first, else as the helm has set them. */
    private void machinery() {
        int nowDown = 0, nowOpen = 0;
        for (int i = 0; i < 3; i++) {
            boolean lower = liftsDown && !elevatorTaken(i), out = doorsOpen;
            for (Craft c : crafts) {
                if (c.elevator != i) continue;
                if (c.phase == Phase.ROLL_OUT || c.phase == Phase.LIFT_DOWN || c.phase == Phase.ROLL_IN) lower = out = true;
            }
            for (Order o : orders) if (o.elevator == i) lower = out = true;
            if (lower) nowDown |= 1 << i;
            if (out) nowOpen |= 1 << i;
        }
        if (nowDown == down && nowOpen == open) return;
        for (int i = 0; i < 3; i++) {
            if (((nowDown ^ down | nowOpen ^ open) >> i & 1) != 0) sound(DeckPlan.SPOTS[DeckPlan.ELEVATOR_SPOT[i]].pose(), SoundEvents.PISTON_EXTEND, 4f, 0.5f);
        }
        down = nowDown;
        open = nowOpen;
        changed = true;
    }

    private void sound(Pose at, SoundEvent sound, float volume, float pitch) {
        Vec3 p = ship.deckToWorld(at, DeckPlan.FLIGHT);
        level().playSound(null, p.x, p.y, p.z, sound, SoundSource.NEUTRAL, volume, pitch);
    }

    private static boolean airplane(VehicleEntity v) {
        return v.getVehicleType() == VehicleType.AIRPLANE;
    }

    @Nullable
    private static ServerPlayer pilot(VehicleEntity v) {
        return v.getFirstPassenger() instanceof ServerPlayer p ? p : null;
    }

    private static void tell(@Nullable ServerPlayer p, String key, Object... args) {
        if (p != null) p.displayClientMessage(Component.translatable("tips.warfare_vehicles.deck." + key, args), true);
    }

    private void step(Craft c, VehicleEntity v) {
        ServerPlayer pilot = pilot(v);
        float power = v.getEntityData().get(VehicleEntity.POWER);
        if (c.settle > 0) {
            c.settle--;
            power = c.settle == 0 ? 0f : power * 0.8f;
            v.getEntityData().set(VehicleEntity.POWER, power);
        }
        if (lifting(c, v) && v.getY() > ship.deckToWorld(poseOf(c, c.age), DeckPlan.FLIGHT).y + FlightDeckShip.LIFTOFF_CLEARANCE) {
            drop(c, v);                                              // a helicopter flies off from where it stands
            return;
        }
        c.idle = v.getPassengers().isEmpty() ? c.idle + 1 : 0;
        float want = -1;                                             // engine power the phase asks for
        switch (c.phase) {
            case PARKED, HELD -> {
                want = FlightDeckShip.isHelicopter(v) ? -1 : 0;
                if (pilot != null && airplane(v)) {
                    if (v.forwardInputDown()) sendToCatapult(c, pilot);
                    else if (c.age % 40 == 1) tell(pilot, "ready", Component.keybind("key.forward"));
                } else if (c.phase == Phase.HELD) {
                    if (c.idle > 40) putAway(c, v);
                } else if (c.idle > 40 && ship.tickCount % 40 == 0 && DeckPlan.SPOTS[c.spot].elevator() >= 0 && power <= 0) {
                    clearElevator(c, v);
                }
            }
            case ROLL_OUT -> {
                if (c.age >= ROLL_TICKS) phase(c, Phase.LIFT_UP);
            }
            case LIFT_UP -> {
                if (lift[c.elevator] <= 0 && c.age > 2) {
                    boolean stays = DeckPlan.SPOTS[c.spot].elevator() == c.elevator;
                    c.from = DeckPlan.SPOTS[DeckPlan.ELEVATOR_SPOT[c.elevator]].pose();
                    c.elevator = -1;
                    c.phase = Phase.HELD;
                    c.age = 0;
                    phase(c, stays ? Phase.PARKED : Phase.TAXI);
                }
            }
            case TAXI -> {
                want = 0;
                if (c.way == null || c.age >= c.way.ticks()) phase(c, Phase.PARKED);
            }
            case TO_CATAPULT -> {
                want = 0.25f;
                if (c.age % 20 == 1) tell(pilot, "taxi", c.cat + 1);
                if (c.way == null || c.age >= c.way.ticks()) {
                    phase(c, Phase.HOOKED);
                    sound(DeckPlan.onCat(c.cat, 0), SoundEvents.IRON_DOOR_CLOSE, 3f, 0.6f);
                    sound(new Pose(DeckPlan.CATS[c.cat][0] + 18, DeckPlan.CATS[c.cat][1], 0), SoundEvents.PISTON_EXTEND, 4f, 0.5f);
                }
            }
            case HOOKED -> {
                want = v.forwardInputDown() ? 1f : 0.4f;
                if (pilot == null) {
                    if (c.idle > 60) putAway(c, v);
                } else if (c.age % 20 == 1) {
                    tell(pilot, c.age > JBD_TICKS ? "hooked" : "taxi", c.age > JBD_TICKS ? Component.keybind("key.jump") : c.cat + 1);
                }
            }
            case LAUNCH -> {
                want = 1f;
                if (c.age == CHARGE_TICKS) sound(DeckPlan.onCat(c.cat, 20), SoundEvents.TRIDENT_RIPTIDE_3.value(), 6f, 0.6f);
                if (c.age >= launchTicks(c)) {
                    letFly(c, v);
                    crafts.remove(c);
                    changed = true;
                    return;
                }
            }
            case ARREST -> {
                want = 0;
                if (c.age >= arrestTicks(c) + 4) {
                    c.wire = -1;
                    phase(c, Phase.HELD);
                }
            }
            case TO_ELEVATOR -> {
                want = 0;
                if (c.way == null || c.age >= c.way.ticks()) phase(c, Phase.LIFT_DOWN);
            }
            case LIFT_DOWN -> {
                want = 0;
                if (lift[c.elevator] >= 1 && door[c.elevator] >= 1) phase(c, Phase.ROLL_IN);
            }
            case ROLL_IN -> {
                if (c.age >= ROLL_TICKS) {
                    store(c, v);
                    return;
                }
            }
        }
        if (want >= 0) v.getEntityData().set(VehicleEntity.POWER, Mth.approach(power, want, 0.03f));
        if (ship.getEnergy() > ship.getMaxEnergy() / 4) ship.chargeFromShip(v, Math.max(1, v.getMaxEnergy() / 200));
        v.setNoGravity(!lifting(c, v));
        hold(c, v, false);                                           // (a pilot's client pins its own copy too)
    }

    // ── Orders ──────────────────────────────────────────────────────────────

    /** The free parking spot this aircraft goes to, or -1 when the deck is full. */
    private int freeSpot(VehicleEntity v) {
        double[] size = DeckPlan.size(v);
        for (int i = 0; i < DeckPlan.SPOTS.length; i++) {
            int e = DeckPlan.SPOTS[i].elevator();
            if (DeckPlan.fits(i, size) && !spotTaken(i) && (e < 0 || !elevatorTaken(e) && lift[e] <= 0 && !liftsDown)) return i;
        }
        return -1;
    }

    /** Left standing on deck: to a parking spot; when all are taken it goes into store as a crate. */
    private void putAway(Craft c, VehicleEntity v) {
        int spot = freeSpot(v);
        if (spot >= 0) {
            Phase was = c.phase;
            Pose at = poseOf(c, c.age);                              // (still needs the catapult it stands on)
            c.cat = -1;
            c.spot = spot;
            c.from = at;
            if (was == Phase.HOOKED) {
                c.phase = Phase.HELD;
                c.age = 0;
            }
            phase(c, Phase.TAXI);
        } else if (ship.freeSlot() >= 0) {
            store(c, v);
        } else {
            c.idle = -200;                                           // nowhere to put it: look again later
        }
    }

    /** An aircraft left on an elevator moves on once a better spot is free. */
    private void clearElevator(Craft c, VehicleEntity v) {
        int here = DeckPlan.SPOTS[c.spot].elevator();
        if (here > 1) return;                                        // (the port one is across the landing strip)
        double[] size = DeckPlan.size(v);
        for (int i = 0; i < DeckPlan.SPOTS.length && DeckPlan.SPOTS[i].elevator() < 0; i++) {
            if (!DeckPlan.fits(i, size) || spotTaken(i)) continue;
            Pose at = poseOf(c, c.age);
            c.spot = i;
            c.from = at;
            c.phase = Phase.HELD;
            c.age = 0;
            phase(c, Phase.TAXI);
            return;
        }
    }

    private void store(Craft c, VehicleEntity v) {
        v.ejectPassengers();
        v.setNoGravity(false);
        v.getEntityData().set(VehicleEntity.POWER, 0f);
        for (ItemStack crate : v.getRetrieveItems()) ship.stow(crate);
        crafts.remove(c);
        changed = true;
        v.discard();
    }

    /** Bow catapults share their run-up, as do the waist ones: one aircraft on each pair. */
    private boolean pairTaken(int cat) {
        for (Craft c : crafts) if (c.cat >= 0 && c.cat / 2 == cat / 2) return true;
        return shuttle[cat] > 0;
    }

    private void sendToCatapult(Craft c, ServerPlayer pilot) {
        Pose at = poseOf(c, c.age);
        int best = -1;
        double least = Double.MAX_VALUE;
        for (int i = 0; i < DeckPlan.CATAPULTS; i++) {
            if (pairTaken(i)) continue;
            double way = DeckPlan.toCatapult(at, i).length() + (at.d() < DeckPlan.CATS[i][0] + 28 ? 200 : 0);
            if (way < least) {
                least = way;
                best = i;
            }
        }
        if (best < 0) {
            tell(pilot, "wait");
            return;
        }
        if (ship.getEnergy() <= LAUNCH_ENERGY) {
            tell(pilot, "no_power");
            return;
        }
        c.from = at;
        c.fromH = DeckPlan.FLIGHT;
        c.phase = Phase.TO_CATAPULT;
        c.cat = best;
        c.spot = -1;
        c.age = 0;
        plan(c);
        changed = true;
    }

    private static final int LAUNCH_ENERGY = 120000;

    /** The pilot's jump key: launches from a catapult once its deflector is up. True when the key is the deck's. */
    public boolean jumpKey(VehicleEntity v, boolean pressed) {
        Craft c = of(v);
        if (c == null || FlightDeckShip.isHelicopter(v)) return false;
        if (pressed && !level().isClientSide() && c.phase == Phase.HOOKED && c.age > JBD_TICKS) {
            c.speed = launchSpeed(v);
            phase(c, Phase.LAUNCH);
            ship.consumeEnergy(LAUNCH_ENERGY);
            sound(DeckPlan.onCat(c.cat, 0), SoundEvents.BEACON_POWER_SELECT, 5f, 0.7f);
        }
        return true;
    }

    /** End speed (blocks per tick): enough to fly on, gentle on a light aircraft. */
    private static double launchSpeed(VehicleEntity v) {
        return DeckPlan.size(v)[1] < 11.5 ? 2.0 : 2.5;
    }

    // ── The flight deck screen ──────────────────────────────────────────────

    /** Sends for the aircraft in crate slot ``slot``. */
    void bringUp(ServerPlayer player, int slot) {
        ItemStack crate = ship.getItem(slot);
        VehicleEntity sample = FlightDeckShip.fromCrate(level(), crate);
        if (sample == null || !DeckPlan.isAircraft(sample)) return;
        double[] size = DeckPlan.size(sample);
        if (!DeckPlan.fitsAnywhere(size)) {
            tell(player, "too_big");
            return;
        }
        int free = 0;
        for (int i = 0; i < DeckPlan.SPOTS.length; i++) if (DeckPlan.fits(i, size) && !spotTaken(i)) free++;
        for (Order o : orders) if (o.elevator < 0) free--;
        if (free <= 0) {
            tell(player, "full");
            return;
        }
        ItemStack one = crate.copy();
        one.setCount(1);
        orders.add(new Order(-1, -1, one));
        if (!player.isCreative()) {
            ItemStack left = crate.copy();
            left.shrink(1);
            ship.setItem(slot, left);
        }
    }

    /** Gives a waiting crate its spot and an elevator as soon as one is free; back into store if the deck has filled up. */
    private void assign(Order o) {
        VehicleEntity sample = FlightDeckShip.fromCrate(level(), o.crate);
        double[] size = sample == null ? null : DeckPlan.size(sample);
        boolean room = false;
        for (int i = 0; size != null && i < DeckPlan.SPOTS.length; i++) {
            if (!DeckPlan.fits(i, size) || spotTaken(i)) continue;
            room = true;
            for (int e : DeckPlan.SPOT_ELEVATORS[i]) {
                if (elevatorTaken(e)) continue;
                orders.set(orders.indexOf(o), new Order(e, i, o.crate));
                return;
            }
        }
        if (!room) {
            orders.remove(o);
            ship.stow(o.crate);
        }
    }

    @Nullable
    private Order firstWaiting() {
        for (Order o : orders) if (o.elevator < 0) return o;
        return null;
    }

    /** The elevator is down and its doors are open: the aircraft rolls out onto it. */
    private void carryOut(Order o) {
        if (o.elevator < 0) {
            if (ship.tickCount % 10 == 0 && o == firstWaiting()) assign(o);
            return;
        }
        if (lift[o.elevator] < 1 || door[o.elevator] < 1 || !(level() instanceof ServerLevel sl)) return;
        orders.remove(o);
        VehicleEntity v = FlightDeckShip.fromCrate(level(), o.crate);
        if (v == null) return;
        Craft c = new Craft(v.getUUID());
        if (sl.getEntity(v.getUUID()) != null) {                       // a creative crate used again: another aircraft
            v.setUUID(UUID.randomUUID());
            c = new Craft(v.getUUID());
        }
        c.phase = Phase.ROLL_OUT;
        c.elevator = o.elevator;
        c.spot = o.spot;
        c.entity = v;
        Vec3 at = ship.deckToWorld(poseOf(c, 0), DeckPlan.HANGAR);
        v.moveTo(at.x, at.y, at.z, ship.getYRot() + poseOf(c, 0).yaw(), 0f);
        v.setNoGravity(true);
        if (!sl.addFreshEntity(v)) return;
        ship.chargeFromShip(v, Math.max(0, ship.getEnergy() - ship.getMaxEnergy() / 4));
        crafts.add(c);
        changed = true;
    }

    /** Down below again and into its crate. */
    void strikeBelow(ServerPlayer player, int spot) {
        for (Craft c : crafts) {
            if (c.spot != spot || c.phase != Phase.PARKED || c.entity == null) continue;
            if (!c.entity.getPassengers().isEmpty()) {
                tell(player, "manned");
                return;
            }
            if (ship.freeSlot() < 0) {
                tell(player, "no_room");
                return;
            }
            int on = DeckPlan.SPOTS[spot].elevator();
            for (int e : DeckPlan.SPOT_ELEVATORS[spot]) {
                if (e != on && elevatorTaken(e)) continue;
                c.from = poseOf(c, c.age);
                c.phase = e == on ? Phase.LIFT_DOWN : Phase.TO_ELEVATOR;
                c.spot = -1;
                c.elevator = e;
                c.age = 0;
                plan(c);
                changed = true;
                return;
            }
            tell(player, "no_elevator");
            return;
        }
    }

    void board(ServerPlayer player, int spot) {
        for (Craft c : crafts) {
            if (c.spot != spot || c.phase != Phase.PARKED || c.entity == null) continue;
            player.closeContainer();
            player.stopRiding();
            player.startRiding(c.entity, true);
            return;
        }
    }

    /** The helm's keys: hangar doors, or elevators with nothing on them. */
    void toggle(boolean lifts) {
        if (lifts) {
            liftsDown = !liftsDown;
            if (liftsDown) doorsOpen = true;
        } else {
            doorsOpen = !doorsOpen;
        }
    }

    // ── Coming aboard ───────────────────────────────────────────────────────

    /** How near the deck (metres) the hook takes a wire. */
    private static final double HOOK_REACH = 3.2;

    /** Airplanes coming in along the strip with their gear down catch the first wire they pass. */
    private void watchApproach() {
        Map<UUID, Vec3> seen = new HashMap<>();
        for (Player p : level().players()) {
            if (!(p.getVehicle() instanceof VehicleEntity v) || v.getFirstPassenger() != p || !DeckPlan.isAircraft(v) || !airplane(v)
                    || leaving.containsKey(v.getUUID()) || of(v) != null || v.isWreck()) continue;
            Vec3 now = ship.worldToDeck(v.position());
            if (now.x < 200 || now.x > 300 || Math.abs(now.y) > 40 || now.z < DeckPlan.FLIGHT - 1 || now.z > DeckPlan.FLIGHT + 10) continue;
            seen.put(v.getUUID(), now);
            Vec3 was = approach.get(v.getUUID());
            if (was == null || now.z > DeckPlan.FLIGHT + HOOK_REACH || v.getGearUp()) continue;
            double[] size = DeckPlan.size(v);
            if (size[0] > 20) continue;
            for (int i = 0; i < DeckPlan.WIRES; i++) {
                double[] w = DeckPlan.WIRE[i];
                if (now.y > w[1] || now.y < w[3] || pull[i] > 0) continue;
                double at = Mth.lerp((now.y - w[3]) / (w[1] - w[3]), w[2], w[0]) - 6;          // the hook trails the middle by 6 m
                if (was.x < at || now.x >= at) continue;
                double dd = now.x - was.x, dw = now.y - was.y, speed = Math.hypot(dd, dw);
                if (speed < 0.5) continue;
                Craft c = new Craft(v.getUUID());
                c.phase = Phase.ARREST;
                c.wire = i;
                c.entity = v;
                c.from = new Pose(now.x, now.y, Mth.wrapDegrees(v.getYRot() - ship.getYRot()));
                c.fromH = now.z;
                c.speed = speed;
                double w1 = Mth.clamp(now.y + dw / speed * RUN_OUT, -8, 28);
                c.to = new Pose(now.x + dd / speed * RUN_OUT, w1, DeckPlan.heading(dd, w1 - now.y == 0 ? 0 : dw));
                crafts.add(c);
                changed = true;
                sound(new Pose(now.x, now.y, 0), SoundEvents.CHAIN_BREAK, 6f, 0.5f);
                break;
            }
        }
        approach.clear();
        approach.putAll(seen);
    }

    /** Aircraft that have landed and stopped anywhere on deck are held there, so they ride the ship. */
    private void adopt() {
        double floor = ship.deckToWorld(new Pose(0, 0, 0), DeckPlan.FLIGHT).y;
        for (VehicleEntity v : level().getEntitiesOfClass(VehicleEntity.class, ship.getBoundingBox(), v -> DeckPlan.isAircraft(v) && v.isAlive()
                && !v.isWreck() && Math.abs(v.getY() - floor) < 0.6 && FlightDeckShip.stopped(v) && of(v) == null && !ship.isDocking(v))) {
            Vec3 at = ship.worldToDeck(v.position());
            Vec3 rel = v.position().subtract(v.xo, v.yo, v.zo).subtract(ship.shipStep);
            if (at.x < 4 || at.x > 324 || Math.abs(at.y) > 38 || rel.horizontalDistance() > 0.05 || !DeckPlan.fitsAnywhere(DeckPlan.size(v))) continue;
            take(v, new Pose(at.x, at.y, Mth.wrapDegrees(v.getYRot() - ship.getYRot())), -1);
        }
    }

    /** Holds ``v`` at ``at``, or parked on ``spot``. */
    void take(VehicleEntity v, Pose at, int spot) {
        Craft c = new Craft(v.getUUID());
        c.entity = v;
        c.from = at;
        c.spot = spot;
        c.phase = spot >= 0 ? Phase.PARKED : Phase.HELD;
        c.settle = FlightDeckShip.isHelicopter(v) ? 20 : 0;
        crafts.add(c);
        changed = true;
    }
}
