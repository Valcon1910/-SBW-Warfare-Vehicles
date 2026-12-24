package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.mojang.blaze3d.platform.NativeImage;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.Sonar;
import com.warfarevehicles.entity.VirginiaEntity;
import com.warfarevehicles.entity.projectile.Mk48TorpedoEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.LayeredDraw;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * Passive sonar for the Virginia's crew, top left: ships, boats, submarines and torpedoes in the
 * water, by the noise they make. A ship under way is heard far off, one lying still only close by,
 * and the boat's own speed drowns out the faint ones: slow down to listen. The scope is heading up;
 * the waterfall under it shows the noise from every side (bow in the middle, stern at both ends)
 * over the last half minute, newest on top; the bar shows how far off the boat itself is heard.
 */
public final class VirginiaSonarOverlay {

    private static final float RADIUS = 40f, LEFT = 10f, TOP = 13f;
    /** Range at the edge of the scope (blocks). */
    private static final float RANGE = 400f;
    private static final int COLS = 120, ROWS = 40, TICKS_PER_ROW = 15;
    private static final float FALL_H = 27f;

    /** Something heard: compass bearing, position on the scope (+ right / down, 1 = its edge), distance, loudness 0..1. */
    record Contact(Entity entity, float bearing, float x, float y, double distance, float strength, boolean torpedo, boolean hostile) {}

    private static final RadarDrawing.ContactCache CONTACTS = new RadarDrawing.ContactCache();

    private static NativeImage fall;
    private static DynamicTexture fallTexture;
    private static final ResourceLocation FALL = ResourceLocation.fromNamespaceAndPath(WarfareVehicles.MODID, "sonar_waterfall");
    private static final Random RANDOM = new Random();
    private static long lastRow;
    private static int lastBoat = -1;

    private VirginiaSonarOverlay() {
    }

    public static final LayeredDraw.Layer SONAR = (graphics, deltaTracker) ->
            render(graphics, deltaTracker.getGameTimeDeltaPartialTick(true));

    /** Everything the boat hears right now. */
    static List<Contact> contacts(VirginiaEntity boat, float pt) {
        Minecraft mc = Minecraft.getInstance();
        double yaw = Math.toRadians(boat.getViewYRot(pt)), cos = Math.cos(yaw), sin = Math.sin(yaw);
        List<Contact> heard = new ArrayList<>();
        for (Entity e : CONTACTS.get(mc.level, () -> mc.level.getEntities(boat, boat.getBoundingBox().inflate(RANGE),
                VirginiaSonarOverlay::makesNoise))) {
            if (e.isRemoved()) continue;
            double dx = Mth.lerp(pt, e.xo, e.getX()) - boat.getX(), dz = Mth.lerp(pt, e.zo, e.getZ()) - boat.getZ();
            double d = Math.hypot(dx, dz), limit = Sonar.range(boat, e);
            if (d > RANGE || d > limit) continue;
            boolean torpedo = e instanceof Mk48TorpedoEntity;
            Entity owner = torpedo ? ((Mk48TorpedoEntity) e).getOwner() : null;
            heard.add(new Contact(e, SubConsole.bearing((float) Math.toDegrees(Math.atan2(-dx, dz))),
                    (float) -(dx * cos + dz * sin) / RANGE, (float) (dx * sin - dz * cos) / RANGE, d,
                    (float) Mth.clamp((limit - d) / (0.25 * limit) + 0.25, 0.25, 1), torpedo,
                    torpedo && (owner == null || owner.getRootVehicle() != boat)));
        }
        return heard;
    }

    private static void render(GuiGraphics g, float pt) {
        VirginiaEntity boat = SubConsole.boat();
        if (boat == null) return;
        List<Contact> contacts = contacts(boat, pt);
        float cx = LEFT + RADIUS, cy = TOP + RADIUS;
        RadarScope.Style style = RadarScope.TEAL;
        RadarScope.face(g, cx, cy, RADIUS, style, 1f, 0f);
        // a listening ring spreads from the boat every two seconds
        float ping = (net.minecraft.Util.getMillis() % 2400) / 2400f;
        RadarGfx.ring(g, cx, cy, ping * (RADIUS - 1f), 1f, RadarScope.col(style.accent(), 0x50, 1 - ping));
        for (Contact c : contacts) {
            float reach = (RADIUS - 5f) / Math.max(1f, Mth.sqrt(c.x * c.x + c.y * c.y));
            float x = cx + c.x * reach, y = cy + c.y * reach;
            if (c.torpedo) {
                int rgb = (c.hostile ? SubConsole.RED : SubConsole.WHITE) & 0xFFFFFF;
                RadarGfx.glow(g, x, y, c.hostile && SubConsole.blink(3) ? 6f : 4f, RadarScope.col(rgb, 0x90, c.strength));
                RadarGfx.disc(g, x, y, 1.3f, RadarScope.col(rgb, 0xFF, 1f), RadarScope.col(rgb, 0xFF, 1f));
            } else {
                RadarScope.contact(g, VehicleType.BOAT, x, y, c.strength);
            }
        }
        RadarScope.self(g, cx, cy, style, 1f);

        float left = LEFT, right = LEFT + 2 * RADIUS, y = TOP + 2 * RADIUS + 4;
        SubConsole.text(g, "SONAR", left, y, 0, SubConsole.TEAL);
        SubConsole.text(g, (int) RANGE + " m", right, y, 1, SubConsole.DIM);
        y += 10;

        SubConsole.panel(g, left, y, right - left, FALL_H);
        waterfall(boat, contacts);
        g.blit(FALL, (int) left + 1, (int) y + 1, (int) (right - left) - 2, (int) FALL_H - 2, 0, 0, COLS, ROWS, COLS, ROWS);
        g.flush();
        RadarGfx.line(g, cx, y, cx, y + FALL_H, RadarGfx.px(), 0x605FE3D0);           // the bow
        y += FALL_H + 4;

        // how far off a listener lying still hears this boat
        double loud = Sonar.loudness(boat);
        float k = (float) Math.min(1, loud / RANGE);
        int color = loud > 250 ? SubConsole.RED : loud > 140 ? SubConsole.AMBER : SubConsole.TEAL;
        SubConsole.text(g, "NOISE", left, y, 0, SubConsole.DIM);
        SubConsole.text(g, Math.round(loud) + " m", right, y, 1, color);
        y += 10;
        RadarGfx.line(g, left, y, right, y, 2f, SubConsole.FAINT);
        RadarGfx.line(g, left, y, left + (right - left) * k, y, 2f, color);
    }

    /** Adds a line to the top of the waterfall when it is due. */
    private static void waterfall(VirginiaEntity boat, List<Contact> contacts) {
        long now = boat.level().getGameTime() / TICKS_PER_ROW;
        if (fall == null) {
            fall = new NativeImage(COLS, ROWS, false);
            fallTexture = new DynamicTexture(fall);
            Minecraft.getInstance().getTextureManager().register(FALL, fallTexture);
        }
        boolean fresh = lastBoat != boat.getId();
        if (!fresh && now == lastRow) return;
        lastBoat = boat.getId();
        lastRow = now;
        for (int row = ROWS - 1; row >= (fresh ? 0 : 1); row--) {
            for (int c = 0; c < COLS; c++) fall.setPixelRGBA(c, row, fresh ? shade(0.10f * RANDOM.nextFloat()) : fall.getPixelRGBA(c, row - 1));
        }
        float own = (float) Math.min(1, Sonar.moved(boat) / 0.65);                // its own flow noise hides the faint ones
        float bow = SubConsole.bearing(boat.getYRot());
        float[] level = new float[COLS];
        for (int c = 0; c < COLS; c++) {
            float stern = Math.abs(c - COLS / 2f) / (COLS / 2f);
            level[c] = (0.08f + 0.22f * own) * (0.4f + RANDOM.nextFloat()) + 0.35f * own * (float) Math.pow(stern, 12);
        }
        for (Contact k : contacts) {
            float at = (Mth.wrapDegrees(k.bearing - bow) + 180f) / 360f * COLS;
            float wide = k.torpedo ? 0.8f : 1.3f;
            for (int c = -5; c <= 5; c++) {
                int col = Math.floorMod(Math.round(at) + c, COLS);
                float d = (Math.round(at) + c - at) / wide;
                level[col] += (k.torpedo ? 1f : 0.35f + 0.55f * k.strength) * (float) Math.exp(-d * d);
            }
        }
        for (int c = 0; c < COLS; c++) fall.setPixelRGBA(c, 0, shade(level[c]));
        fallTexture.upload();
    }

    /** Black through teal to white (ABGR). */
    private static int shade(float v) {
        v = Mth.clamp(v, 0f, 1f);
        int r = (int) (255 * Mth.clamp(v * 2.2f - 1.2f, 0, 1)), gr = (int) (255 * Mth.clamp(v * 1.25f, 0, 1)),
                b = (int) (235 * Mth.clamp(v * 1.15f + 0.03f, 0, 1));
        return 0xF0000000 | b << 16 | gr << 8 | r;
    }

    private static boolean makesNoise(Entity e) {
        if (e instanceof Mk48TorpedoEntity) return e.isInWater();
        return e instanceof VehicleEntity v && !v.isWreck() && v.getVehicleType() == VehicleType.BOAT;
    }
}
