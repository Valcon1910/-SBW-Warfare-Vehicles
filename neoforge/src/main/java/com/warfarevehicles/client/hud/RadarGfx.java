package com.warfarevehicles.client.hud;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.BufferUploader;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.MeshData;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.resources.ResourceLocation;
import org.joml.Matrix4f;

/**
 * Smooth radar-scope drawing: shapes are built from triangles at float coordinates (so circles
 * are round and lines can be thinner than a GUI pixel) instead of GUI-pixel boxes, and contacts
 * are drawn with SBW's own vehicle-category badges.
 */
final class RadarGfx {

    private RadarGfx() {}

    private static final int SEGMENTS = 96;

    /** One physical screen pixel, in GUI units: the width of the finest lines. */
    static float px() {
        return 1f / (float) Math.max(1.0, Minecraft.getInstance().getWindow().getGuiScale());
    }

    // ── vertex plumbing (MC 1.21.1) ──
    private static BufferBuilder begin(GuiGraphics g) {
        g.flush();
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
        RenderSystem.disableCull();
        RenderSystem.setShader(GameRenderer::getPositionColorShader);
        return Tesselator.getInstance().begin(VertexFormat.Mode.TRIANGLES, DefaultVertexFormat.POSITION_COLOR);
    }

    private static void v(BufferBuilder b, Matrix4f m, float x, float y, int c) {
        b.addVertex(m, x, y, 0).setColor(c);
    }

    private static void end(BufferBuilder b) {
        MeshData mesh = b.build();
        if (mesh != null) BufferUploader.drawWithShader(mesh);
        RenderSystem.enableCull();
    }
    // ──

    private static void tri(BufferBuilder b, Matrix4f m, float x0, float y0, int c0, float x1, float y1, int c1,
                            float x2, float y2, int c2) {
        v(b, m, x0, y0, c0);
        v(b, m, x1, y1, c1);
        v(b, m, x2, y2, c2);
    }

    /** Filled disc shading from ``centre`` colour to ``edge`` colour. */
    static void disc(GuiGraphics g, float cx, float cy, float r, int centre, int edge) {
        BufferBuilder b = begin(g);
        Matrix4f m = g.pose().last().pose();
        for (int i = 0; i < SEGMENTS; i++) {
            double a0 = 2 * Math.PI * i / SEGMENTS, a1 = 2 * Math.PI * (i + 1) / SEGMENTS;
            tri(b, m, cx, cy, centre, cx + (float) Math.sin(a0) * r, cy - (float) Math.cos(a0) * r, edge,
                    cx + (float) Math.sin(a1) * r, cy - (float) Math.cos(a1) * r, edge);
        }
        end(b);
    }

    /** Ring of the given width (GUI units) centred on radius ``r``; ``inner``/``outer`` shade across it. */
    static void ring(GuiGraphics g, float cx, float cy, float r, float width, int inner, int outer) {
        BufferBuilder b = begin(g);
        Matrix4f m = g.pose().last().pose();
        float r0 = r - width / 2, r1 = r + width / 2;
        for (int i = 0; i < SEGMENTS; i++) {
            double a0 = 2 * Math.PI * i / SEGMENTS, a1 = 2 * Math.PI * (i + 1) / SEGMENTS;
            float s0 = (float) Math.sin(a0), c0 = (float) -Math.cos(a0), s1 = (float) Math.sin(a1), c1 = (float) -Math.cos(a1);
            tri(b, m, cx + s0 * r0, cy + c0 * r0, inner, cx + s0 * r1, cy + c0 * r1, outer, cx + s1 * r1, cy + c1 * r1, outer);
            tri(b, m, cx + s0 * r0, cy + c0 * r0, inner, cx + s1 * r1, cy + c1 * r1, outer, cx + s1 * r0, cy + c1 * r0, inner);
        }
        end(b);
    }

    static void ring(GuiGraphics g, float cx, float cy, float r, float width, int argb) {
        ring(g, cx, cy, r, width, argb, argb);
    }

    /**
     * Radar sweep: a wedge trailing ``trailDeg`` behind the beam at ``angleDeg`` (clockwise from
     * up), bright at the beam and fading out behind it.
     */
    static void sweep(GuiGraphics g, float cx, float cy, float r, float angleDeg, float trailDeg, int argb) {
        BufferBuilder b = begin(g);
        Matrix4f m = g.pose().last().pose();
        int steps = 40;
        int clear = argb & 0x00FFFFFF;
        for (int i = 0; i < steps; i++) {
            float t0 = (float) i / steps, t1 = (float) (i + 1) / steps;
            double a0 = Math.toRadians(angleDeg - trailDeg * t0), a1 = Math.toRadians(angleDeg - trailDeg * t1);
            int c0 = scaleAlpha(argb, (1 - t0) * (1 - t0)), c1 = scaleAlpha(argb, (1 - t1) * (1 - t1));
            tri(b, m, cx, cy, scaleAlpha(argb, 0.25f * (1 - t0)),
                    cx + (float) Math.sin(a0) * r, cy - (float) Math.cos(a0) * r, c0,
                    cx + (float) Math.sin(a1) * r, cy - (float) Math.cos(a1) * r, c1);
        }
        end(b);
    }

    /** Straight line ``width`` GUI units wide; colour shades from ``c0`` at the start to ``c1``. */
    static void line(GuiGraphics g, float x0, float y0, float x1, float y1, float width, int c0, int c1) {
        float dx = x1 - x0, dy = y1 - y0, len = (float) Math.sqrt(dx * dx + dy * dy);
        if (len < 1e-4f) return;
        float nx = -dy / len * width / 2, ny = dx / len * width / 2;
        BufferBuilder b = begin(g);
        Matrix4f m = g.pose().last().pose();
        tri(b, m, x0 + nx, y0 + ny, c0, x1 + nx, y1 + ny, c1, x1 - nx, y1 - ny, c1);
        tri(b, m, x0 + nx, y0 + ny, c0, x1 - nx, y1 - ny, c1, x0 - nx, y0 - ny, c0);
        end(b);
    }

    static void line(GuiGraphics g, float x0, float y0, float x1, float y1, float width, int argb) {
        line(g, x0, y0, x1, y1, width, argb, argb);
    }

    /** Line from radius r0 to r1 at bearing ``deg`` (clockwise from up). */
    static void radial(GuiGraphics g, float cx, float cy, float deg, float r0, float r1, float width, int argb) {
        double a = Math.toRadians(deg);
        float s = (float) Math.sin(a), c = (float) -Math.cos(a);
        line(g, cx + s * r0, cy + c * r0, cx + s * r1, cy + c * r1, width, argb);
    }

    /** Filled triangle. */
    static void triangle(GuiGraphics g, float x0, float y0, float x1, float y1, float x2, float y2, int argb) {
        BufferBuilder b = begin(g);
        tri(b, g.pose().last().pose(), x0, y0, argb, x1, y1, argb, x2, y2, argb);
        end(b);
    }

    /** Soft round spot: bright centre fading to clear at radius ``r``. */
    static void glow(GuiGraphics g, float cx, float cy, float r, int argb) {
        disc(g, cx, cy, r, argb, argb & 0x00FFFFFF);
    }

    // ── contacts: SBW's vehicle category badges ──

    private static ResourceLocation badge(String name) {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/gui/vehicle/type/" + name + ".png");
    }

    private static final ResourceLocation BADGE_AIRCRAFT = badge("aircraft");
    private static final ResourceLocation BADGE_HELICOPTER = badge("helicopter");
    private static final ResourceLocation BADGE_AIRSHIP = badge("airship");
    private static final ResourceLocation BADGE_WATER = badge("water");
    private static final ResourceLocation BADGE_LAND = badge("land");
    private static final ResourceLocation BADGE_DEFENSE = badge("defense");

    static ResourceLocation badgeFor(VehicleType type) {
        return switch (type) {
            case HELICOPTER -> BADGE_HELICOPTER;
            case AIRPLANE, DRONE -> BADGE_AIRCRAFT;
            case AIRSHIP -> BADGE_AIRSHIP;
            case BOAT -> BADGE_WATER;
            case AA, DEFENSE, ARTILLERY -> BADGE_DEFENSE;
            default -> BADGE_LAND;
        };
    }

    /**
     * The category badge (the coloured corner banner SBW shows on vehicle items) for a contact
     * at (x, y): the banner's triangle is centred on the contact, ``size`` GUI units across.
     */
    static void badge(GuiGraphics g, ResourceLocation tex, float x, float y, float size, float alpha) {
        g.flush();
        g.pose().pushPose();
        g.pose().translate(x - size / 3f, y - size / 3f, 0);          // triangle centroid on the contact
        g.pose().scale(size / 32f, size / 32f, 1f);
        RenderSystem.enableBlend();
        RenderSystem.setShaderColor(1f, 1f, 1f, alpha);
        g.blit(tex, 0, 0, 0, 0, 32, 32, 32, 32);
        g.flush();
        RenderSystem.setShaderColor(1f, 1f, 1f, 1f);
        g.pose().popPose();
    }

    static int scaleAlpha(int argb, float k) {
        int a = Math.round(((argb >>> 24) & 0xFF) * Math.max(0f, Math.min(1f, k)));
        return (a << 24) | (argb & 0x00FFFFFF);
    }
}
