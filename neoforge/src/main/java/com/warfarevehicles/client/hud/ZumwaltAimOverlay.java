package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.mojang.blaze3d.systems.RenderSystem;
import com.atsuishio.superbwarfare.tools.VectorToolKt;
import com.warfarevehicles.entity.FordEntity;
import com.warfarevehicles.entity.IndependenceEntity;
import com.warfarevehicles.entity.IndependenceStrikeEntity;
import com.warfarevehicles.entity.VirginiaEntity;
import com.warfarevehicles.entity.WarshipEntity;
import com.warfarevehicles.entity.ZumwaltEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.client.gui.LayeredDraw;

import java.util.Set;

/**
 * Weapon sight for the helm of the Zumwalt, the Independence and the Virginia and the Ford's weapons officer, in SBW's seek-missile style: the dashed seeker circle
 * with corner brackets fixed in the middle of the screen, the range to the aim point and the
 * seeker state under it, and SBW's lock frame on a locked target. (SBW's own third-person marker
 * follows the launch direction, which for a vertical launcher is straight up.)
 */
public final class ZumwaltAimOverlay {

    private static final ResourceLocation SEEK =
            ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/overlay/vehicle/crosshair/common_seek_missile.png");
    private static final Set<String> MISSILES = Set.of(ZumwaltEntity.WEAPON_ESSM, ZumwaltEntity.WEAPON_SM6,
            ZumwaltEntity.WEAPON_TOMAHAWK, ZumwaltEntity.WEAPON_ASROC, ZumwaltEntity.WEAPON_CPS);
    private static final int SIZE = 72;           // seeker circle texture drawn at this size
    private static final int BRACKET = 22, ARM = 6;
    private static final int COLOR = 0xFFFFFFFF, LOCK_COLOR = 0xFFFF5555;
    private static final int SM6_COLOR = 0xFF66DDFF, TOMAHAWK_COLOR = 0xFFFFC040, CPS_COLOR = 0xFFFF7A3A,
            TORPEDO_COLOR = 0xFF5FE3D0;

    private ZumwaltAimOverlay() {
    }

    public static final LayeredDraw.Layer AIM = (graphics, deltaTracker) -> {
        float partialTick = deltaTracker.getGameTimeDeltaPartialTick(true);
        int screenWidth = graphics.guiWidth(), screenHeight = graphics.guiHeight();
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui) return;
        if (!(mc.player.getVehicle() instanceof WarshipEntity ship)) return;
        int seat = ship.getSeatIndex(mc.player);
        String weapon = ship.getGunName(seat);
        if (weapon == null || !(ship instanceof ZumwaltEntity ? seat == ZumwaltEntity.SEAT_DRIVER && MISSILES.contains(weapon)
                : ship instanceof VirginiaEntity
                || ship instanceof IndependenceStrikeEntity && seat == IndependenceStrikeEntity.SEAT_DRIVER || IndependenceEntity.WEAPON_SEARAM.equals(weapon)
                || ship instanceof FordEntity && seat == FordEntity.SEAT_WEAPONS)) return;

        int cx = screenWidth / 2, cy = screenHeight / 2;
        Entity target = ClientEventHandler.seekingEntityVehicle;
        boolean seeking = target != null && target.isAlive();
        boolean locked = seeking && ClientEventHandler.lockOnVehicle;
        int color = locked ? LOCK_COLOR : COLOR;

        RenderSystem.enableBlend();
        boolean zoomed = ClientEventHandler.zoomVehicle;
        int label = zoomed && ZumwaltEntity.WEAPON_ESSM.equals(weapon) ? drawSimple(graphics, cx, cy, color) : switch (weapon) {
            case ZumwaltEntity.WEAPON_SM6 -> drawSm6(graphics, cx, cy, locked ? LOCK_COLOR : SM6_COLOR);
            case ZumwaltEntity.WEAPON_TOMAHAWK, IndependenceStrikeEntity.WEAPON_NSM -> drawTomahawk(graphics, cx, cy, locked ? LOCK_COLOR : TOMAHAWK_COLOR);
            case VirginiaEntity.WEAPON_TORPEDO, ZumwaltEntity.WEAPON_ASROC -> drawTorpedo(graphics, cx, cy, locked ? LOCK_COLOR : TORPEDO_COLOR);
            case ZumwaltEntity.WEAPON_CPS -> drawCps(graphics, cx, cy, locked ? LOCK_COLOR : CPS_COLOR);
            default -> drawEssm(graphics, cx, cy, color);
        };
        color = locked ? LOCK_COLOR : switch (weapon) {
            case ZumwaltEntity.WEAPON_SM6 -> SM6_COLOR;
            case ZumwaltEntity.WEAPON_TOMAHAWK, IndependenceStrikeEntity.WEAPON_NSM -> TOMAHAWK_COLOR;
            case VirginiaEntity.WEAPON_TORPEDO, ZumwaltEntity.WEAPON_ASROC -> TORPEDO_COLOR;
            case ZumwaltEntity.WEAPON_CPS -> CPS_COLOR;
            default -> COLOR;
        };
        String name = switch (weapon) {
            case ZumwaltEntity.WEAPON_SM6 -> "SM-6  AAW";
            case ZumwaltEntity.WEAPON_TOMAHAWK -> "TLAM  STRIKE";
            case ZumwaltEntity.WEAPON_ASROC -> "VL-ASROC  ASW";
            case VirginiaEntity.WEAPON_TORPEDO -> "MK 48  ADCAP";
            case ZumwaltEntity.WEAPON_CPS -> "CPS  HYPERSONIC";
            case IndependenceEntity.WEAPON_SEARAM -> "SEARAM  RIM-116";
            case FordEntity.WEAPON_RAM -> "RAM  RIM-116";
            case IndependenceStrikeEntity.WEAPON_NSM -> "NSM  STRIKE";
            case IndependenceStrikeEntity.WEAPON_HELLFIRE -> "HELLFIRE  AGM-114";
            default -> "ESSM  SAM";
        };
        graphics.drawString(mc.font, name, cx - mc.font.width(name) / 2, cy - label - 12, color, false);

        // aim point: the seeker's target, or what the crosshair ray hits
        Vec3 aim;
        if (seeking) {
            aim = target.getBoundingBox().getCenter();
        } else {
            aim = com.warfarevehicles.client.ZumwaltClientEvents.cameraAim(mc);
            if (aim.distanceTo(mc.gameRenderer.getMainCamera().getPosition()) > 1000) aim = null;
        }
        String range = aim == null ? "---- M" : Math.round(aim.distanceTo(mc.player.position())) + " M";
        String state = locked ? "LOCK" : seeking ? "SEEK" : "NO TARGET";
        graphics.drawString(mc.font, range, cx - mc.font.width(range) / 2, cy + label + 6, color, false);
        graphics.drawString(mc.font, state, cx - mc.font.width(state) / 2, cy + label + 16,
                locked ? LOCK_COLOR : 0xFFAAAAAA, false);
        // the cloak (flare key): the ship's own HUD has no SBW flare line to show it in
        if (ship instanceof ZumwaltEntity) {
            String stealth = StealthStatusLine.text(ship);
            graphics.drawString(mc.font, stealth, cx - mc.font.width(stealth) / 2, cy + label + 26,
                    0xFF000000 | StealthStatusLine.color(ship, color), false);
        }

        if (zoomed) zoomView(mc, graphics, ship, weapon, seeking ? target : null, color);

        // the frame on the tracked / locked target is SBW's own seeker indicator; drawing one
        // here too gave the target two LOCK frames
        RenderSystem.disableBlend();
    };


    // Each sight returns its half-height, so the text sits under it.

    /** ESSM: SBW's seeker circle with corner brackets and side ticks. */
    private static int drawEssm(GuiGraphics g, int cx, int cy, int color) {
        g.blit(SEEK, cx - SIZE / 2, cy - SIZE / 2, 0, 0, SIZE, SIZE, SIZE, SIZE);
        for (int sx : new int[]{-1, 1}) {
            for (int sy : new int[]{-1, 1}) {
                int x = cx + sx * BRACKET, y = cy + sy * BRACKET;
                g.fill(Math.min(x, x - sx * ARM), y, Math.max(x, x - sx * ARM) + 1, y + 1, color);
                g.fill(x, Math.min(y, y - sy * ARM), x + 1, Math.max(y, y - sy * ARM) + 1, color);
            }
        }
        g.fill(cx - BRACKET - 14, cy, cx - BRACKET - 6, cy + 1, color);
        g.fill(cx + BRACKET + 7, cy, cx + BRACKET + 15, cy + 1, color);
        return BRACKET;
    }

    /** SM-6 (air defence): a ring with eight radial ticks round a diamond pipper. */
    private static int drawSm6(GuiGraphics g, int cx, int cy, int color) {
        circle(g, cx, cy, 26, color, 1);
        for (int i = 0; i < 8; i++) {
            double a = i * Math.PI / 4;
            line(g, cx + Math.cos(a) * 26, cy + Math.sin(a) * 26, cx + Math.cos(a) * (i % 2 == 0 ? 34 : 30),
                    cy + Math.sin(a) * (i % 2 == 0 ? 34 : 30), color);
        }
        line(g, cx, cy - 6, cx + 6, cy, color);
        line(g, cx + 6, cy, cx, cy + 6, color);
        line(g, cx, cy + 6, cx - 6, cy, color);
        line(g, cx - 6, cy, cx, cy - 6, color);
        g.fill(cx, cy, cx + 1, cy + 1, color);
        return 34;
    }

    /** Tomahawk (land attack): a broken square with a gapped cross and a ground bar under it. */
    private static int drawTomahawk(GuiGraphics g, int cx, int cy, int color) {
        int h = 22, c = 8;
        for (int sx : new int[]{-1, 1}) {
            for (int sy : new int[]{-1, 1}) {
                int x = cx + sx * h, y = cy + sy * h;
                line(g, x, y, x - sx * c, y, color);
                line(g, x, y, x, y - sy * c, color);
            }
        }
        line(g, cx - 14, cy, cx - 4, cy, color);
        line(g, cx + 4, cy, cx + 14, cy, color);
        line(g, cx, cy - 14, cx, cy - 4, color);
        line(g, cx, cy + 4, cx, cy + 14, color);
        g.fill(cx, cy, cx + 1, cy + 1, color);
        line(g, cx - 10, cy + h + 4, cx + 10, cy + h + 4, color);
        line(g, cx, cy + h + 4, cx, cy + h + 8, color);
        return h + 8;
    }

    /** Torpedo: a wide bearing bar with ticks and a gapped cross. */
    private static int drawTorpedo(GuiGraphics g, int cx, int cy, int color) {
        line(g, cx - 40, cy, cx - 7, cy, color);
        line(g, cx + 7, cy, cx + 40, cy, color);
        for (int x = 10; x <= 40; x += 10) {
            int h = x % 20 == 0 ? 5 : 3;
            line(g, cx - x, cy - h, cx - x, cy, color);
            line(g, cx + x, cy - h, cx + x, cy, color);
        }
        line(g, cx, cy + 5, cx, cy + 14, color);
        circle(g, cx, cy, 4, color, 1);
        return 16;
    }

    /** CPS (hypersonic): two rings and a downward chevron, aimed by the chevron's point. */
    private static int drawCps(GuiGraphics g, int cx, int cy, int color) {
        circle(g, cx, cy, 30, color, 2);
        circle(g, cx, cy, 20, color, 1);
        line(g, cx - 10, cy - 8, cx, cy, color);
        line(g, cx, cy, cx + 10, cy - 8, color);
        line(g, cx - 38, cy, cx - 31, cy, color);
        line(g, cx + 31, cy, cx + 38, cy, color);
        line(g, cx, cy + 31, cx, cy + 38, color);
        return 38;
    }

    /** RIM-162 zoomed in: just a fine cross with a centre gap. */
    private static int drawSimple(GuiGraphics g, int cx, int cy, int color) {
        line(g, cx - 12, cy, cx - 3, cy, color);
        line(g, cx + 3, cy, cx + 12, cy, color);
        line(g, cx, cy - 12, cx, cy - 3, color);
        line(g, cx, cy + 3, cx, cy + 12, color);
        g.fill(cx, cy, cx + 1, cy + 1, color);
        return 12;
    }

    /**
     * Right-click (zoom) views: Tomahawk and CPS project a holographic blast ring (the weapon's
     * explosion radius) and a marker pillar where the missile will come down; the SM-6 marks the
     * lead point its seeker flies to on a tracked target.
     */
    private static void zoomView(Minecraft mc, GuiGraphics g, WarshipEntity ship, String weapon,
                                 @org.jetbrains.annotations.Nullable Entity target, int color) {
        if (ZumwaltEntity.WEAPON_SM6.equals(weapon)) {
            if (target == null) return;
            Vec3 tp = target.getBoundingBox().getCenter();
            double tGo = tp.distanceTo(ship.position()) / 6.0;
            Vec3 lead = tp.add(target.getDeltaMovement().scale(tGo));
            if (!VectorToolKt.canSee(lead)) return;
            Vec3 p = VectorToolKt.worldToScreen(lead);
            int x = (int) p.x, y = (int) p.y;
            line(g, x, y - 5, x + 5, y, color);
            line(g, x + 5, y, x, y + 5, color);
            line(g, x, y + 5, x - 5, y, color);
            line(g, x - 5, y, x, y - 5, color);
            g.drawString(mc.font, "LEAD", x + 8, y - 4, color, false);
            return;
        }
        if (!ZumwaltEntity.WEAPON_TOMAHAWK.equals(weapon) && !IndependenceStrikeEntity.WEAPON_NSM.equals(weapon) && !ZumwaltEntity.WEAPON_CPS.equals(weapon)) return;
        Vec3 impact = target != null ? target.position() : com.warfarevehicles.client.ZumwaltClientEvents.cameraAim(mc);
        var data = ship.getGunData(weapon);
        double r = data == null ? 10 : data.get(com.atsuishio.superbwarfare.data.gun.GunProp.EXPLOSION_RADIUS).doubleValue();
        int holo = (color & 0x00FFFFFF) | 0xB0000000, faint = (color & 0x00FFFFFF) | 0x50000000;
        long t = mc.level.getGameTime();
        ring(g, impact, r, holo, 2);
        ring(g, impact, r * (0.35 + 0.65 * ((t % 30) / 30.0)), faint, 1);   // expanding pulse
        ring(g, impact, r * 0.5, faint, 1);
        for (int i = 0; i < 4; i++) {                                     // cross on the ground
            double a = i * Math.PI / 2;
            worldLine(g, impact.add(Math.cos(a) * r * 0.15, 0.1, Math.sin(a) * r * 0.15),
                    impact.add(Math.cos(a) * r, 0.1, Math.sin(a) * r), faint);
        }
        worldLine(g, impact, impact.add(0, r * 1.5, 0), holo);              // impact pillar
        if (VectorToolKt.canSee(impact.add(0, r * 1.5, 0))) {
            Vec3 p = VectorToolKt.worldToScreen(impact.add(0, r * 1.5, 0));
            String txt = "IMPACT  R " + Math.round(r) + " M";
            g.drawString(mc.font, txt, (int) p.x - mc.font.width(txt) / 2, (int) p.y - 10, color, false);
        }
    }

    private static void ring(GuiGraphics g, Vec3 c, double r, int color, int size) {
        int n = Math.max(24, (int) (r * 6));
        for (int i = 0; i < n; i++) {
            double a = 2 * Math.PI * i / n;
            Vec3 w = c.add(Math.cos(a) * r, 0.1, Math.sin(a) * r);
            if (!VectorToolKt.canSee(w)) continue;
            Vec3 p = VectorToolKt.worldToScreen(w);
            g.fill((int) p.x, (int) p.y, (int) p.x + size, (int) p.y + size, color);
        }
    }

    private static void worldLine(GuiGraphics g, Vec3 a, Vec3 b, int color) {
        if (!VectorToolKt.canSee(a) || !VectorToolKt.canSee(b)) return;
        Vec3 p = VectorToolKt.worldToScreen(a), q = VectorToolKt.worldToScreen(b);
        line(g, p.x, p.y, q.x, q.y, color);
    }

    /** Circle of single pixels; ``dash`` > 1 leaves gaps. */
    private static void circle(GuiGraphics g, int cx, int cy, int r, int color, int dash) {
        int n = (int) (2 * Math.PI * r);
        for (int i = 0; i < n; i++) {
            if (dash > 1 && (i / 3) % dash != 0) continue;
            double a = 2 * Math.PI * i / n;
            int x = cx + (int) Math.round(Math.cos(a) * r), y = cy + (int) Math.round(Math.sin(a) * r);
            g.fill(x, y, x + 1, y + 1, color);
        }
    }

    private static void line(GuiGraphics g, double x0, double y0, double x1, double y1, int color) {
        int steps = (int) Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)));
        for (int i = 0; i <= steps; i++) {
            double t = steps == 0 ? 0 : (double) i / steps;
            int x = (int) Math.round(x0 + (x1 - x0) * t), y = (int) Math.round(y0 + (y1 - y0) * t);
            g.fill(x, y, x + 1, y + 1, color);
        }
    }
}
