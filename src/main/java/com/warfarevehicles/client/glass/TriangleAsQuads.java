package com.warfarevehicles.client.glass;

import com.mojang.blaze3d.vertex.VertexConsumer;

/**
 * Feeds triangles into a QUADS buffer as degenerate quads (each triangle's last vertex sent
 * twice). Shader packs (Iris / Oculus, e.g. BSL) mishandle translucent entity render types in
 * TRIANGLES mode and stretch them into large dark wedges, so the glass never uses one.
 */
public final class TriangleAsQuads implements VertexConsumer {

    private final VertexConsumer out;
    private int inTriangle;
    private double x, y, z;
    private int r, g, b, a, overlayU, overlayV, lightU, lightV;
    private float u, v, nx, ny, nz;

    public TriangleAsQuads(VertexConsumer out) {
        this.out = out;
    }

    @Override
    public VertexConsumer vertex(double x, double y, double z) {
        this.x = x;
        this.y = y;
        this.z = z;
        return this;
    }

    @Override
    public VertexConsumer color(int r, int g, int b, int a) {
        this.r = r;
        this.g = g;
        this.b = b;
        this.a = a;
        return this;
    }

    @Override
    public VertexConsumer uv(float u, float v) {
        this.u = u;
        this.v = v;
        return this;
    }

    @Override
    public VertexConsumer overlayCoords(int u, int v) {
        this.overlayU = u;
        this.overlayV = v;
        return this;
    }

    @Override
    public VertexConsumer uv2(int u, int v) {
        this.lightU = u;
        this.lightV = v;
        return this;
    }

    @Override
    public VertexConsumer normal(float x, float y, float z) {
        this.nx = x;
        this.ny = y;
        this.nz = z;
        return this;
    }

    @Override
    public void endVertex() {
        emit();
        if (++inTriangle == 3) {
            emit();                                       // the quad's fourth corner
            inTriangle = 0;
        }
    }

    private void emit() {
        out.vertex(x, y, z).color(r, g, b, a).uv(u, v).overlayCoords(overlayU, overlayV).uv2(lightU, lightV)
                .normal(nx, ny, nz).endVertex();
    }

    @Override
    public void defaultColor(int r, int g, int b, int a) {
    }

    @Override
    public void unsetDefaultColor() {
    }
}
