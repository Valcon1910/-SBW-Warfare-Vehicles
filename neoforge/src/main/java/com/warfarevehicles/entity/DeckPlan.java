package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.tools.OBB;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import org.joml.Vector3d;

import java.util.ArrayList;
import java.util.List;

/**
 * The Gerald R. Ford's flight deck as laid out in tools/ford/ford_hull.py: parking spots,
 * elevators, catapults, wires, and the ways aircraft are moved between them.
 * Ship metres: d aft of the bow, w from the centreline (+ port); yaw in degrees from the bow, + toward starboard.
 */
public final class DeckPlan {

    public static final double FLIGHT = 20.0, HANGAR = 6.0, SCALE = 1.5;

    /** A place on deck, or a pose on the way to one. */
    public record Pose(double d, double w, float yaw) {
    }

    /** A parking spot and the largest aircraft it takes (blocks); ``elevator`` when it is one, else -1. */
    public record Spot(Pose pose, int elevator, double span, double length) {
    }

    /** The first three are filled first: they leave every elevator, catapult and the landing strip clear. */
    public static final Spot[] SPOTS = {
            new Spot(new Pose(172.9, -20.8, -90), -1, 18, 23), new Spot(new Pose(198.3, -20.8, -90), -1, 18, 23),
            new Spot(new Pose(300, -28, -90), -1, 13.5, 16.5),
            new Spot(new Pose(268, 29.3, 90), 2, 18, 23), new Spot(new Pose(224, -29, -90), 1, 18, 23), new Spot(new Pose(146.5, -29, -90), 0, 18, 23)};
    public static final int ELEVATORS = 3, CATAPULTS = 4, WIRES = 3;

    /** Each elevator's spot in SPOTS, and the elevators a spot is reached from (nearest first). */
    static final int[] ELEVATOR_SPOT = {5, 4, 3};
    static final int[][] SPOT_ELEVATORS = {{0, 1}, {1, 0}, {1, 0}, {2}, {1}, {0}};

    /** Catapult tracks: shuttle at rest aft, end of the stroke forward. */
    public static final double[][] CATS = {{104, -17.4, 3, -7.5}, {104, 4.1, 3, 7.5}, {196, 21.3, 90, 29.8}, {215, 33.4, 109, 32}};
    /** Arresting wires: port sheave, starboard sheave. */
    public static final double[][] WIRE = {{245, 23.1, 239.5, -10.8}, {258.5, 21, 253, -13.2}, {271, 18.8, 265.5, -15.4}};

    private DeckPlan() {
    }

    public static double stroke(int cat) {
        double[] c = CATS[cat];
        return Math.hypot(c[2] - c[0], c[3] - c[1]);
    }

    /** On catapult ``cat``, ``run`` metres along its stroke. */
    public static Pose onCat(int cat, double run) {
        double[] c = CATS[cat];
        double k = run / stroke(cat);
        return new Pose(c[0] + (c[2] - c[0]) * k, c[1] + (c[3] - c[1]) * k, heading(c[2] - c[0], c[3] - c[1]));
    }

    static float heading(double dd, double dw) {
        return (float) Math.toDegrees(Math.atan2(-dw, -dd));
    }

    // ── Ways across the deck ────────────────────────────────────────────────

    private static final double SPEED = 0.75, ACCEL = 0.012;       // metres per tick: 36 km/h at most

    /** A way in legs, each driven forward or pushed back, starting and ending at rest. */
    public static final class Way {
        private final List<double[]> legs = new ArrayList<>();       // d, w, yaw, distance per sample
        private final List<Integer> ends = new ArrayList<>();
        private int ticks;
        private Pose at;

        Way(Pose from) {
            at = from;
        }

        /** A smooth curve leaving along the present heading and arriving along ``to``'s. */
        Way leg(Pose to, boolean back) {
            double r = Math.hypot(to.d - at.d, to.w - at.w), k = Mth.clamp(r * 0.42, 2, 45) * (back ? -1 : 1);
            double a = Math.toRadians(at.yaw), b = Math.toRadians(to.yaw);
            double d1 = at.d - Math.cos(a) * k, w1 = at.w - Math.sin(a) * k, d2 = to.d + Math.cos(b) * k, w2 = to.w + Math.sin(b) * k;
            int n = 32;
            double[] leg = new double[(n + 1) * 4];
            double dist = 0;
            for (int i = 0; i <= n; i++) {
                double t = (double) i / n, u = 1 - t;
                double d = u * u * u * at.d + 3 * u * u * t * d1 + 3 * u * t * t * d2 + t * t * t * to.d;
                double w = u * u * u * at.w + 3 * u * u * t * w1 + 3 * u * t * t * w2 + t * t * t * to.w;
                double vd = u * u * (d1 - at.d) + 2 * u * t * (d2 - d1) + t * t * (to.d - d2);
                double vw = u * u * (w1 - at.w) + 2 * u * t * (w2 - w1) + t * t * (to.w - w2);
                if (i > 0) dist += Math.hypot(d - leg[i * 4 - 4], w - leg[i * 4 - 3]);
                leg[i * 4] = d;
                leg[i * 4 + 1] = w;
                leg[i * 4 + 2] = i == 0 ? at.yaw : i == n ? to.yaw : back ? heading(-vd, -vw) : heading(vd, vw);
                leg[i * 4 + 3] = dist;
            }
            legs.add(leg);
            ticks += duration(dist);
            ends.add(ticks);
            at = to;
            return this;
        }

        public int ticks() {
            return ticks;
        }

        double length() {
            double sum = 0;
            for (double[] leg : legs) sum += leg[leg.length - 1];
            return sum;
        }

        public Pose at(int tick) {
            for (int i = 0; i < legs.size(); i++) {
                double[] leg = legs.get(i);
                int start = i == 0 ? 0 : ends.get(i - 1);
                if (tick >= ends.get(i) && i < legs.size() - 1) continue;
                double dist = travelled(leg[leg.length - 1], tick - start);
                int k = 0;
                while (k < leg.length / 4 - 2 && leg[k * 4 + 7] < dist) k++;
                double s0 = leg[k * 4 + 3], s1 = leg[k * 4 + 7], t = s1 - s0 < 1e-6 ? 1 : Mth.clamp((dist - s0) / (s1 - s0), 0, 1);
                return new Pose(Mth.lerp(t, leg[k * 4], leg[k * 4 + 4]), Mth.lerp(t, leg[k * 4 + 1], leg[k * 4 + 5]),
                        Mth.rotLerp((float) t, (float) leg[k * 4 + 2], (float) leg[k * 4 + 6]));
            }
            return at;
        }
    }

    private static int duration(double dist) {
        double ramp = SPEED / ACCEL;
        return (int) Math.ceil(dist < SPEED * ramp ? 2 * Math.sqrt(dist / ACCEL) : dist / SPEED + ramp);
    }

    /** How far of ``dist`` is covered after ``t`` ticks: speeding up, steady, slowing to a stop. */
    private static double travelled(double dist, int t) {
        double top = Math.min(SPEED, Math.sqrt(dist * ACCEL)), ramp = top / ACCEL, total = dist / Math.max(top, 1e-6) + ramp;
        if (t <= 0) return 0;
        if (t >= total) return dist;
        if (t < ramp) return ACCEL * t * t / 2;
        if (t > total - ramp) return dist - ACCEL * (total - t) * (total - t) / 2;
        return top * (t - ramp / 2);
    }

    /** Onto a catapult's shuttle, in line with its track. */
    static Way toCatapult(Pose from, int cat) {
        Pose hook = onCat(cat, 0);
        Way way = new Way(from);
        if (from.d < hook.d + 28) way.leg(new Pose(hook.d + 52, hook.w - 4, hook.yaw), true);     // too close: back up first
        return way.leg(hook, false);
    }

    /** Into a parking spot: nose first past it, then pushed back in, as deck crews do. */
    static Way toSpot(Pose from, Spot spot) {
        Pose to = spot.pose;
        int side = to.w < 0 ? -1 : 1;                              // the spot is on this side, nose inboard
        Way way = new Way(from);
        if (to.d - from.d > 20) {                                  // aft of here: out forward, then back along the deck
            return way.leg(new Pose(from.d - 16, side * -2, side * 12), false).leg(to, true);
        }
        Pose out = new Pose(to.d - 16, to.w - side * 34, side * 50);
        if (from.d < out.d + 14 && Math.abs(Mth.wrapDegrees(from.yaw)) < 60) {
            way.leg(new Pose(out.d + 42, out.w - side * 4, 0), true);
        }
        return way.leg(out, false).leg(to, true);
    }

    // ── What fits ───────────────────────────────────────────────────────────

    /** Wingspan (rotor) and length in blocks. */
    public static double[] size(VehicleEntity v) {
        String id = BuiltInRegistries.ENTITY_TYPE.getKey(v.getType()).toString();
        switch (id) {
            case "superbwarfare:j_16":
                return new double[]{17, 21.8};
            case "superbwarfare:a_10a":
                return new double[]{13.2, 11.8};
            case "superbwarfare:ju_87":
                return new double[]{13, 11.1};
            case "superbwarfare:ah_6", "superbwarfare:mi_28":
                return new double[]{5.3, 15.7};
            case "warfare_vehicles:b_52h":
                return new double[]{57, 49};
            case "superbwarfare:ac_130h":
                return new double[]{56, 44};
            default:
                CrateSize known = CrateSize.forType(id);
                if (known != null) return new double[]{known.width(), known.length()};
        }
        double x = v.getBbWidth() / 2, z = x, r = Math.toRadians(v.getYRot());        // another mod's: by its hit boxes
        for (OBB obb : v.getOBBs()) {
            for (Vector3d p : obb.getVertices()) {
                double dx = p.x - v.getX(), dz = p.z - v.getZ();
                x = Math.max(x, Math.abs(dx * Math.cos(r) + dz * Math.sin(r)));
                z = Math.max(z, Math.abs(dz * Math.cos(r) - dx * Math.sin(r)));
            }
        }
        return new double[]{2 * x, 2 * z};
    }

    static boolean fits(int spot, double[] size) {
        return size[0] <= SPOTS[spot].span && size[1] <= SPOTS[spot].length;
    }

    static boolean fitsAnywhere(double[] size) {
        for (int i = 0; i < SPOTS.length; i++) if (fits(i, size)) return true;
        return false;
    }

    public static boolean isAircraft(Entity e) {
        return e instanceof VehicleEntity v && !(v instanceof WarshipEntity)
                && (v.getVehicleType() == VehicleType.AIRPLANE || v.getVehicleType() == VehicleType.HELICOPTER);
    }
}
