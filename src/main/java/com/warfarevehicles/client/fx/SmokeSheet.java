package com.warfarevehicles.client.fx;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureManager;

/**
 * Draws puffs blended over each other. Vanilla's translucent sheet also writes depth, so a puff that
 * has nearly faded still hides what is behind it and leaves a hole in the cloud; this one doesn't.
 */
final class SmokeSheet implements ParticleRenderType {

    static final SmokeSheet INSTANCE = new SmokeSheet();

    @Override
    public void begin(BufferBuilder builder, TextureManager textures) {
        RenderSystem.depthMask(false);
        RenderSystem.setShader(GameRenderer::getParticleShader);
        RenderSystem.setShaderTexture(0, TextureAtlas.LOCATION_PARTICLES);
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
        builder.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.PARTICLE);
    }

    @Override
    public void end(Tesselator tesselator) {
        tesselator.end();
        RenderSystem.depthMask(true);
    }

    @Override
    public String toString() {
        return "WARFARE_VEHICLES_SMOKE";
    }
}
