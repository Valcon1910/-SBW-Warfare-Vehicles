package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.B52Entity;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/** The B-52 pilot's mark key: picks the target nearest the crosshair. */
public final class TargetMarking {

    /** How far off the crosshair (degrees) a target is still picked. */
    private static final double CONE = 12;
    /** Below the crosshair an angle counts for this much of itself: the bombing radar sees the ground the nose hides. */
    private static final double BELOW = 0.25;

    private TargetMarking() {
    }

    static void mark(Minecraft mc) {
        if (mc.player == null || !(mc.player.getVehicle() instanceof B52Entity plane)
                || plane.getSeatIndex(mc.player) != B52Entity.SEAT_PILOT) return;
        Entity target = underCrosshair(mc, plane);
        if (target != null) ModNetwork.CHANNEL.sendToServer(new ModNetwork.MarkTarget(target.getId()));
    }

    /** The target nearest the middle of the screen that isn't hidden behind the ground. */
    @Nullable
    public static Entity underCrosshair(Minecraft mc, B52Entity plane) {
        Camera cam = mc.gameRenderer.getMainCamera();
        Vec3 from = cam.getPosition(), dir = new Vec3(cam.getLookVector()), up = new Vec3(cam.getUpVector());
        Entity best = null;
        double least = CONE;
        for (Entity e : mc.level.entitiesForRendering()) {
            if (!(e instanceof VehicleEntity || e instanceof LivingEntity) || !e.isAlive() || e.isSpectator()
                    || e.getRootVehicle() != e || e == plane || e.distanceTo(plane) > B52Entity.MARK_RANGE) continue;
            Vec3 to = e.getBoundingBox().getCenter().subtract(from);
            // measured to the edge of its silhouette, so a big target counts as a whole
            double size = Math.toDegrees(Math.atan2(e.getBoundingBox().getSize() / 2, to.length()));
            double ahead = to.dot(dir), high = to.dot(up);
            if (ahead <= 0) continue;
            double side = Math.toDegrees(Math.atan2(Math.sqrt(Math.max(0, to.lengthSqr() - ahead * ahead - high * high)), ahead));
            double rise = Math.toDegrees(Math.atan2(high, ahead));
            double off = Math.hypot(side, rise < 0 ? rise * BELOW : rise) - size;
            if (off >= least || hidden(mc, from, e)) continue;
            least = off;
            best = e;
        }
        return best;
    }

    private static boolean hidden(Minecraft mc, Vec3 from, Entity e) {
        HitResult hit = mc.level.clip(new ClipContext(from, e.getBoundingBox().getCenter(), ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, mc.player));
        return hit.getType() != HitResult.Type.MISS && !e.getBoundingBox().inflate(2).contains(hit.getLocation());
    }
}
