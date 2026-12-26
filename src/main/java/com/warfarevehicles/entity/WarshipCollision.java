package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.tools.OBB;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3d;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Makes warships' hulls solid like blocks. Movement (vanilla's and SBW's vehicle physics alike)
 * asks the level for the collision shapes of nearby entities; the ship answers with its hull boxes
 * (see LevelEntityCollisionMixin). Collision shapes are axis-aligned and the hull turns with the
 * ship, so a turned box is cut into thin slabs across X: the decks stay perfectly flat, and the
 * sides get steps no bigger than a slab.
 */
public final class WarshipCollision {

    /** Slab width (blocks) a turned hull box is cut into. */
    private static final double SLICE = 0.25;
    private static final Map<Level, Set<WarshipEntity>> SHIPS = Collections.synchronizedMap(new WeakHashMap<>());

    private WarshipCollision() {
    }

    static void track(WarshipEntity ship) {
        SHIPS.computeIfAbsent(ship.level(), l -> ConcurrentHashMap.newKeySet()).add(ship);
    }

    /** Drops a level that is being unloaded (its ships would keep it in memory). */
    public static void forget(Object level) {
        SHIPS.remove(level);
    }

    static void untrack(WarshipEntity ship) {
        Set<WarshipEntity> ships = SHIPS.get(ship.level());
        if (ships != null) ships.remove(ship);
    }

    /** The live warships of ``level`` (each one registers itself as it ticks). */
    public static Iterable<WarshipEntity> ships(Level level) {
        Set<WarshipEntity> ships = SHIPS.get(level);
        if (ships == null) return List.of();
        ships.removeIf(WarshipEntity::isRemoved);              // unloaded with their chunk
        return ships;
    }

    /** ``shapes`` (the level's own entity collisions in ``box``) plus any warship hull in it. */
    public static List<VoxelShape> withHulls(Level level, @Nullable Entity entity, AABB box, List<VoxelShape> shapes) {
        Set<WarshipEntity> ships = SHIPS.get(level);
        if (ships == null || ships.isEmpty()) return shapes;
        List<VoxelShape> out = null;
        for (WarshipEntity ship : ships) {
            if (ship.isRemoved()) {
                ships.remove(ship);
                continue;
            }
            if (!ship.getBoundingBox().intersects(box) || !ship.hullBlocks(entity)) continue;
            if (out == null) out = new ArrayList<>(shapes);
            for (OBB obb : ship.getOBBs()) slice(obb, box, out);
        }
        return out == null ? shapes : out;
    }

    /** Height of the top face of ``obb`` (the ship never pitches or rolls). */
    static double top(OBB obb) {
        Vector3d[] axes = {new Vector3d(), new Vector3d(), new Vector3d()};
        obb.getAxesInto(axes);
        Vector3d e = obb.extents();
        return obb.center.y + Math.abs(axes[0].y) * e.x + Math.abs(axes[1].y) * e.y + Math.abs(axes[2].y) * e.z;
    }

    /** Axis-aligned slabs covering the part of ``obb`` (turned about Y only) that lies in ``box``. */
    private static void slice(OBB obb, AABB box, List<VoxelShape> out) {
        Vector3d e = obb.extents(), o = obb.center;
        double reach = e.length();                                  // nowhere near: most of them
        if (box.minX > o.x + reach || box.maxX < o.x - reach || box.minY > o.y + reach || box.maxY < o.y - reach
                || box.minZ > o.z + reach || box.maxZ < o.z - reach) return;
        Vector3d[] axes = {new Vector3d(), new Vector3d(), new Vector3d()};
        obb.getAxesInto(axes);
        double[] ext = {e.x, e.y, e.z};
        int up = 0;
        for (int i = 1; i < 3; i++) if (Math.abs(axes[i].y) > Math.abs(axes[up].y)) up = i;
        Vector3d c = obb.center;
        double y0 = c.y - ext[up], y1 = c.y + ext[up];
        if (box.maxY <= y0 || box.minY >= y1) return;
        Vector3d a = axes[(up + 1) % 3], b = axes[(up + 2) % 3];
        double ea = ext[(up + 1) % 3], eb = ext[(up + 2) % 3];
        // footprint corners, in order around the rectangle
        double[] xs = new double[4], zs = new double[4];
        int[][] signs = {{1, 1}, {1, -1}, {-1, -1}, {-1, 1}};
        double minX = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, minZ = Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
        for (int i = 0; i < 4; i++) {
            xs[i] = c.x + signs[i][0] * a.x * ea + signs[i][1] * b.x * eb;
            zs[i] = c.z + signs[i][0] * a.z * ea + signs[i][1] * b.z * eb;
            minX = Math.min(minX, xs[i]);
            maxX = Math.max(maxX, xs[i]);
            minZ = Math.min(minZ, zs[i]);
            maxZ = Math.max(maxZ, zs[i]);
        }
        if (box.maxX <= minX || box.minX >= maxX || box.maxZ <= minZ || box.minZ >= maxZ) return;
        if (Math.abs(a.x) < 1e-6 || Math.abs(a.z) < 1e-6) {         // lined up with the world axes
            out.add(Shapes.create(new AABB(minX, y0, minZ, maxX, y1, maxZ)));
            return;
        }
        int k0 = (int) Math.floor((Math.max(box.minX, minX) - minX) / SLICE);
        int k1 = (int) Math.ceil((Math.min(box.maxX, maxX) - minX) / SLICE);
        for (int k = k0; k < k1; k++) {
            double x0 = minX + k * SLICE, x1 = Math.min(maxX, x0 + SLICE);
            double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
            for (int i = 0; i < 4; i++) {
                double px = xs[i], pz = zs[i], qx = xs[(i + 1) % 4], qz = zs[(i + 1) % 4];
                if (px >= x0 && px <= x1) {                             // corner inside the slab
                    lo = Math.min(lo, pz);
                    hi = Math.max(hi, pz);
                }
                for (double x : new double[]{x0, x1}) {                 // edge crossing a slab side
                    if ((px - x) * (qx - x) < 0) {
                        double z = pz + (qz - pz) * (x - px) / (qx - px);
                        lo = Math.min(lo, z);
                        hi = Math.max(hi, z);
                    }
                }
            }
            if (lo < hi && box.maxZ > lo && box.minZ < hi) out.add(Shapes.create(new AABB(x0, y0, lo, x1, y1, hi)));
        }
    }
}
