package com.warfarevehicles.client.fx;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.tools.OBB;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3d;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.WeakHashMap;

/**
 * Smoke and fire of a badly damaged vehicle. They come out of holes in its body: spots on its
 * hitboxes, the same ones for as long as it is damaged, which move and turn with it. More of them
 * open and burn harder the less health is left; in flight they draw a trail.
 */
public final class DamageFx {

    /** A hole: on which hitbox, and where on it (-1 to 1 along its axes). */
    private record Hole(int box, double x, double y, double z) {
    }

    private static final int MOST = 7;
    /** Health (part of the maximum) below which SBW starts its warning. */
    private static final float SMOKES = 0.4f, BURNS = 0.25f;

    private static final Map<VehicleEntity, List<Hole>> HOLES = new WeakHashMap<>();
    private static final Map<VehicleEntity, Vec3[]> LAST = new WeakHashMap<>();

    private DamageFx() {
    }

    public static void tick(VehicleEntity v) {
        float health = v.getMaxHealth() <= 0 ? 1 : v.getHealth() / v.getMaxHealth();
        if (health > SMOKES) {
            HOLES.remove(v);                                      // repaired: next time it is hit elsewhere
            LAST.remove(v);
            return;
        }
        List<OBB> boxes = v.getOBBs();
        if (boxes.isEmpty()) return;
        List<Hole> holes = HOLES.computeIfAbsent(v, x -> open(boxes));
        if (holes.isEmpty()) return;
        Vec3[] last = LAST.computeIfAbsent(v, x -> new Vec3[MOST]);
        float worse = 1 - health / SMOKES;                         // 0 just smoking, 1 about to go
        int open = Math.min(holes.size(), 2 + Math.round(worse * (MOST - 2)));
        float size = (float) Math.max(0.55, Math.min(2.3, Math.sqrt(v.getBoundingBox().getSize()) / 3.2));
        for (int i = 0; i < open; i++) {
            Hole h = holes.get(i);
            if (h.box >= boxes.size()) continue;
            Vec3 p = at(boxes.get(h.box), h), from = last[i] == null || last[i].distanceToSqr(p) > 400 ? p : last[i];
            last[i] = p;
            if (v.level().getFluidState(BlockPos.containing(p)).is(FluidTags.WATER)) {
                if ((v.tickCount + i) % 4 == 0) Fx.puff(Look.BUBBLES, size, p, Fx.gauss(0.05), 0.1, Fx.gauss(0.05));
                continue;
            }
            burn(p, from, size * (i % 3 == 0 ? 1.15f : 0.8f), worse, health < BURNS && i <= open * 2 / 3, v.tickCount + i * 5);
        }
    }

    private static void burn(Vec3 p, Vec3 from, float k, float worse, boolean fire, int tick) {
        Vec3 way = p.subtract(from);
        double run = way.length();
        int n = run > 0.4 ? Math.min(5, (int) Math.ceil(run / (1.1 * k))) : tick % (worse > 0.5f ? 1 : 2) == 0 ? 1 : 0;
        for (int i = 0; i < n; i++) {
            Vec3 s = from.lerp(p, (i + Fx.RANDOM.nextDouble()) / n);
            Fx.puff(fire ? Look.BURNING : Look.SMOULDER, k * (0.7f + 0.5f * worse), s.x + Fx.gauss(0.12 * k), s.y, s.z + Fx.gauss(0.12 * k),
                    way.x * 0.15 + Fx.gauss(0.015), Fx.between(0.05, 0.12), way.z * 0.15 + Fx.gauss(0.015));
        }
        if (!fire) return;
        for (int i = 0; i < 2; i++) {
            Vec3 s = from.lerp(p, Fx.RANDOM.nextDouble());
            Fx.puff(Look.FIRE, k * (0.7f + 0.6f * worse), s.x + Fx.gauss(0.22 * k), s.y - 0.1, s.z + Fx.gauss(0.22 * k),
                    way.x * 0.75 + Fx.gauss(0.01), way.y * 0.75 + Fx.between(0.05, 0.13), way.z * 0.75 + Fx.gauss(0.01));
        }
        if (tick % 9 == 0) Fx.puff(Look.EMBERGLOW, k, p.x, p.y + 0.3 * k, p.z, way.x * 0.9, way.y * 0.9, way.z * 0.9);
        if (tick % 6 == 0) Fx.puff(Look.SPARK, 0.8f, p, way.x * 0.6 + Fx.gauss(0.08), way.y * 0.6 + Fx.between(0.15, 0.35), way.z * 0.6 + Fx.gauss(0.08));
    }

    private static Vec3 at(OBB b, Hole h) {
        Vector3d e = b.extents(), p = new Vector3d(h.x * e.x, h.y * e.y, h.z * e.z);
        b.rotation().transform(p).add(b.center);
        return new Vec3(p.x, p.y, p.z);
    }

    /** Holes in the upper half of the body, the bigger a part the likelier; engines count for more. */
    private static List<Hole> open(List<OBB> boxes) {
        double[] weight = new double[boxes.size()];
        double all = 0, high = -1e9, low = 1e9;
        for (OBB b : boxes) {
            high = Math.max(high, b.center.y);
            low = Math.min(low, b.center.y);
        }
        for (int i = 0; i < weight.length; i++) {
            OBB b = boxes.get(i);
            OBB.Part part = b.component4();
            if (part == OBB.Part.INTERACTIVE || part == OBB.Part.EMPTY || part == OBB.Part.WHEEL_LEFT || part == OBB.Part.WHEEL_RIGHT) continue;
            Vector3d e = b.extents();
            double solid = Math.min(e.x, Math.min(e.y, e.z)) / Math.max(0.01, Math.max(e.x, Math.max(e.y, e.z)));
            weight[i] = Math.cbrt(e.x * e.y * e.z) * (0.3 + solid);
            if (part == OBB.Part.MAIN_ENGINE || part == OBB.Part.SUB_ENGINE) weight[i] *= 2;
            if (b.center.y < low + 0.15 * (high - low)) weight[i] *= 0.3;             // keels and the like
            all += weight[i];
        }
        List<Hole> holes = new ArrayList<>();
        Random r = new Random();
        int[] used = new int[weight.length];
        for (int tries = 0; all > 0 && holes.size() < MOST && tries < 80; tries++) {
            double pick = r.nextDouble() * all;
            int i = 0;
            while (i < weight.length - 1 && (pick -= weight[i]) >= 0) i++;
            if (weight[i] <= 0 || used[i] > tries / 12) continue;                      // spread over the body
            used[i]++;
            // at the top of the box, near its middle line where there is skin and not only box
            double top = Math.max(0.72, 1 - 0.35 / Math.max(0.01, boxes.get(i).extents().y));
            holes.add(new Hole(i, r.nextDouble() * 0.8 - 0.4, top, r.nextDouble() * 1.4 - 0.7));
        }
        return holes;
    }
}
