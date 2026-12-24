package com.warfarevehicles.client.glass;

import com.mojang.blaze3d.vertex.VertexConsumer;

/**
 * Feeds triangles into a QUADS buffer as degenerate quads (each triangle's last vertex sent
 * twice). Shader packs (Iris, e.g. BSL) mishandle translucent entity render types in TRIANGLES
 * mode and stretch them into large dark wedges, so the glass never uses one. A vertex is complete
 * when the next one starts, so call {@link #finish()} after the last.
 */
public final class TriangleAsQuads implements VertexConsumer {

    private final VertexConsumer out;
    private boolean pending;
    private int inTriangle;
    private float x, y, z, u, v, nx, ny, nz;
    private int r, g, b, a, overlayU, overlayV, lightU, lightV;

    public TriangleAsQuads(VertexConsumer out) {
        this.out = out;
    }

    @Override
    public VertexConsumer addVertex(float x, float y, float z) {
        finish();
        this.x = x;
        this.y = y;
        this.z = z;
        pending = true;
        return this;
    }

    @Override
    public VertexConsumer setColor(int r, int g, int b, int a) {
        this.r = r;
        this.g = g;
        this.b = b;
        this.a = a;
        return this;
    }

    @Override
    public VertexConsumer setUv(float u, float v) {
        this.u = u;
        this.v = v;
        return this;
    }

    @Override
    public VertexConsumer setUv1(int u, int v) {
        this.overlayU = u;
        this.overlayV = v;
        return this;
    }

    @Override
    public VertexConsumer setUv2(int u, int v) {
        this.lightU = u;
        this.lightV = v;
        return this;
    }

    @Override
    public VertexConsumer setNormal(float x, float y, float z) {
        this.nx = x;
        this.ny = y;
        this.nz = z;
        return this;
    }

    /** Sends the vertex being built (and the quad's fourth corner after each third). */
    public void finish() {
        if (!pending) return;
        pending = false;
        emit();
        if (++inTriangle == 3) {
            emit();
            inTriangle = 0;
        }
    }

    private void emit() {
        out.addVertex(x, y, z).setColor(r, g, b, a).setUv(u, v).setUv1(overlayU, overlayV).setUv2(lightU, lightV)
                .setNormal(nx, ny, nz);
    }
}
