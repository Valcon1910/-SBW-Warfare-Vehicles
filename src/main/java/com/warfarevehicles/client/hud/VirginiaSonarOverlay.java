package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.VirginiaEntity;
import com.warfarevehicles.entity.projectile.Mk48TorpedoEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

import java.util.List;

/**
 * Passive sonar for the Virginia's crew, top left: ships, boats, submarines and torpedoes in the
 * water, by the noise they make. A ship under way is heard far off, one lying still only close by,
 * and the boat's own speed drowns out the faint ones: slow down to listen. Heading is up.
 */
public final class VirginiaSonarOverlay {

    private static final float RADIUS = 46f, MARGIN = 12f;
    /** Range at the edge of the scope (blocks). */
    private static final float RANGE = 400f;
    /** Heard this far off when silent, and this much further at 0.8 blocks a tick (a destroyer flat out). */
    private static final double QUIET_RANGE = 70, NOISE_RANGE = 430;
    /** Share of the range lost to its own flow noise at full speed. */
    private static final double SELF_NOISE = 0.65;
    private static final int RED = 0xFF5040;

    private static final RadarDrawing.ContactCache CONTACTS = new RadarDrawing.ContactCache();

    private VirginiaSonarOverlay() {
    }

    public static final net.minecraftforge.client.gui.overlay.IGuiOverlay SONAR = (gui, graphics, partialTick, screenWidth, screenHeight) ->
            render(graphics, partialTick);

    private static void render(GuiGraphics g, float pt) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null || mc.options.hideGui) return;
        if (!(mc.player.getVehicle() instanceof VirginiaEntity boat)) return;
        float cx = MARGIN + RADIUS, cy = MARGIN + RADIUS;
        RadarScope.Style style = RadarScope.GREEN;
        RadarScope.face(g, cx, cy, RADIUS, style, 1f, 0f);

        double hearing = 1 - SELF_NOISE * Math.min(1, moved(boat) / 0.65);
        double yaw = Math.toRadians(boat.getViewYRot(pt)), cos = Math.cos(yaw), sin = Math.sin(yaw);
        List<Entity> contacts = CONTACTS.get(mc.level, () -> mc.level.getEntities(boat,
                boat.getBoundingBox().inflate(RANGE), VirginiaSonarOverlay::makesNoise));
        boolean torpedo = false;
        for (Entity e : contacts) {
            if (e.isRemoved()) continue;
            double dx = Mth.lerp(pt, e.xo, e.getX()) - boat.getX(), dz = Mth.lerp(pt, e.zo, e.getZ()) - boat.getZ();
            double d = Math.hypot(dx, dz);
            boolean fish = e instanceof Mk48TorpedoEntity;
            double heard = (QUIET_RANGE + NOISE_RANGE * Math.min(1, moved(e) / 0.8)) * hearing;
            if (d > RANGE || d > heard) continue;
            float x = (float) -(dx * cos + dz * sin) / RANGE, y = (float) (dx * sin - dz * cos) / RANGE;   // + = right, down
            float reach = (RADIUS - 5f) * Math.min(1f, 1f / Math.max(1e-3f, Mth.sqrt(x * x + y * y)));
            x *= Math.min(RADIUS, reach);
            y *= Math.min(RADIUS, reach);
            float a = (float) Mth.clamp((heard - d) / (0.25 * heard) + 0.25, 0.25, 1);          // faint near the limit
            if (fish) {
                Entity owner = ((Mk48TorpedoEntity) e).getOwner();
                if (owner == null || owner.getRootVehicle() != boat) torpedo = true;
                RadarGfx.glow(g, cx + x, cy + y, 4f, RadarScope.col(RED, 0x90, a));
                RadarGfx.disc(g, cx + x, cy + y, 1.4f, RadarScope.col(RED, 0xFF, a), RadarScope.col(RED, 0xFF, a));
            } else {
                RadarScope.contact(g, VehicleType.BOAT, cx + x, cy + y, a);
            }
        }
        RadarScope.self(g, cx, cy, style, 1f);
        RadarScope.labels(g, cx, cy, RADIUS, torpedo ? "TORPEDO IN WATER" : "PASSIVE SONAR", torpedo ? RED : style.accent(),
                (int) RANGE + " m", style, 1f);
    }

    private static boolean makesNoise(Entity e) {
        if (e instanceof Mk48TorpedoEntity) return e.isInWater();
        return e instanceof VehicleEntity v && !v.isWreck() && v.getVehicleType() == VehicleType.BOAT;
    }

    /** Blocks moved over the last tick. */
    private static double moved(Entity e) {
        return new Vec3(e.getX() - e.xo, 0, e.getZ() - e.zo).length();
    }
}
