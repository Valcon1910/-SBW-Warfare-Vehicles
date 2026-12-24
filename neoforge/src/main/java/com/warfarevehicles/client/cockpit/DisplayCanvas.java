package com.warfarevehicles.client.cockpit;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import org.joml.Matrix4f;

/**
 * Draws on a display in the world as on a small screen: origin at its top left corner, x to the
 * right, y down, one unit = {@value #UNIT} m. Everything glows (full brightness) and each thing
 * drawn lies a hair in front of the one before. Colours are 0xRRGGBB with a separate alpha.
 */
final class DisplayCanvas {

    static final float UNIT = 0.002f;
    private static final float LAYER = 0.0001f / UNIT;
    private static final RenderType FILL =
            RenderType.text(ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/misc/white.png"));

    private final PoseStack pose;
    private final MultiBufferSource buffer;
    private final Font font = Minecraft.getInstance().font;
    /** Dims the whole display (starting up, failing). */
    float brightness = 1f;
    private float z;

    DisplayCanvas(PoseStack pose, MultiBufferSource buffer) {
        this.pose = pose;
        this.buffer = buffer;
    }

    /** Starts a new display: ``pose`` has been moved onto it. */
    void reset(float brightness) {
        this.brightness = brightness;
        z = 0;
    }

    private void vertex(VertexConsumer out, Matrix4f m, float x, float y, int argb) {
        out.addVertex(m, x, y, z).setColor(argb >> 16 & 255, argb >> 8 & 255, argb & 255, argb >>> 24)
                .setUv(0.5f, 0.5f).setLight(LightTexture.FULL_BRIGHT);
    }

    private int argb(int rgb, float alpha) {
        return Math.max(4, Math.round(255 * Math.min(1f, alpha * brightness))) << 24 | rgb & 0xFFFFFF;
    }

    /** Next things are drawn in front of everything so far. */
    void layer() {
        z += LAYER;
    }

    /** A quad through four corners, counter-clockwise from the top left. */
    void quad(float x0, float y0, float x1, float y1, float x2, float y2, float x3, float y3, int rgb, float alpha) {
        Matrix4f m = pose.last().pose();
        VertexConsumer out = buffer.getBuffer(FILL);
        int c = argb(rgb, alpha);
        vertex(out, m, x0, y0, c);
        vertex(out, m, x1, y1, c);
        vertex(out, m, x2, y2, c);
        vertex(out, m, x3, y3, c);
    }

    void rect(float x, float y, float w, float h, int rgb, float alpha) {
        quad(x, y, x, y + h, x + w, y + h, x + w, y, rgb, alpha);
    }

    void frame(float x, float y, float w, float h, float t, int rgb, float alpha) {
        rect(x, y, w, t, rgb, alpha);
        rect(x, y + h - t, w, t, rgb, alpha);
        rect(x, y + t, t, h - 2 * t, rgb, alpha);
        rect(x + w - t, y + t, t, h - 2 * t, rgb, alpha);
    }

    void line(float x0, float y0, float x1, float y1, float width, int rgb, float alpha) {
        float dx = x1 - x0, dy = y1 - y0, l = (float) Math.sqrt(dx * dx + dy * dy);
        if (l < 1e-4f) return;
        float nx = -dy / l * width / 2, ny = dx / l * width / 2;
        quad(x0 - nx, y0 - ny, x0 + nx, y0 + ny, x1 + nx, y1 + ny, x1 - nx, y1 - ny, rgb, alpha);
    }

    void ring(float cx, float cy, float r, float width, int rgb, float alpha) {
        int n = 36;
        for (int i = 0; i < n; i++) {
            double a = 2 * Math.PI * i / n, b = 2 * Math.PI * (i + 1) / n;
            line(cx + r * (float) Math.sin(a), cy - r * (float) Math.cos(a),
                    cx + r * (float) Math.sin(b), cy - r * (float) Math.cos(b), width, rgb, alpha);
        }
    }

    /** A slice of a disc; degrees clockwise from the top. */
    void wedge(float cx, float cy, float r, float from, float to, int rgb, float alpha) {
        double a = Math.toRadians(from), b = Math.toRadians(to);
        quad(cx, cy, cx, cy, cx + r * (float) Math.sin(b), cy - r * (float) Math.cos(b),
                cx + r * (float) Math.sin(a), cy - r * (float) Math.cos(a), rgb, alpha);
    }

    void text(String s, float x, float y, float size, int rgb, float alpha) {
        pose.pushPose();
        pose.translate(x, y, z);
        float k = size / 8f;
        pose.scale(k, k, 1);
        font.drawInBatch(s, 0, 0, argb(rgb, alpha), false, pose.last().pose(), buffer, Font.DisplayMode.NORMAL, 0,
                LightTexture.FULL_BRIGHT);
        pose.popPose();
    }

    void centred(String s, float x, float y, float size, int rgb, float alpha) {
        text(s, x - width(s, size) / 2, y, size, rgb, alpha);
    }

    void right(String s, float x, float y, float size, int rgb, float alpha) {
        text(s, x - width(s, size), y, size, rgb, alpha);
    }

    float width(String s, float size) {
        return (font.width(s) - 1) * size / 8f;
    }
}
