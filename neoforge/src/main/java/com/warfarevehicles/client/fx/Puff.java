package com.warfarevehicles.client.fx;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.util.Mth;

/** One billboard of smoke, fire or spray that grows, cools and fades as its Look says. */
final class Puff extends TextureSheetParticle {

    private final Look look;
    private final float scale, spin;

    Puff(ClientLevel level, double x, double y, double z, double vx, double vy, double vz, Look look, float scale,
         SpriteSet sprites) {
        super(level, x, y, z);
        this.look = look;
        this.scale = scale * (0.8f + 0.4f * this.random.nextFloat());
        this.xd = vx;
        this.yd = vy;
        this.zd = vz;
        this.hasPhysics = false;
        this.gravity = 0;
        this.lifetime = Math.max(2, (int) (look.life() * (0.75f + 0.5f * this.random.nextFloat())));
        this.roll = this.oRoll = this.random.nextFloat() * Mth.TWO_PI;
        this.spin = (this.random.nextFloat() - 0.5f) * 0.03f;
        float reach = Math.max(look.size0(), look.size1()) * this.scale;
        this.setSize(reach, reach);                      // culled by its full size
        this.setPos(x, y, z);
        this.pickSprite(sprites);
        shade();
    }

    private void shade() {
        float t = (float) this.age / this.lifetime;
        // colours change early (it cools fast), it thins out late
        float c = Math.min(1f, t * 1.8f);
        this.rCol = Mth.lerp(c, look.rgb0() >> 16 & 255, look.rgb1() >> 16 & 255) / 255f;
        this.gCol = Mth.lerp(c, look.rgb0() >> 8 & 255, look.rgb1() >> 8 & 255) / 255f;
        this.bCol = Mth.lerp(c, look.rgb0() & 255, look.rgb1() & 255) / 255f;
        this.alpha = look.alpha() * (t < 0.3f ? 1f : 1f - (t - 0.3f) / 0.7f);
    }

    @Override
    public void tick() {
        this.xo = this.x;
        this.yo = this.y;
        this.zo = this.z;
        this.oRoll = this.roll;
        if (this.age++ >= this.lifetime) {
            this.remove();
            return;
        }
        this.yd += look.rise();
        this.move(this.xd, this.yd, this.zd);
        this.xd *= look.keep();
        this.yd *= look.keep();
        this.zd *= look.keep();
        this.roll += spin;
        shade();
    }

    @Override
    public float getQuadSize(float partialTick) {
        float t = Math.min(1f, (this.age + partialTick) / this.lifetime);
        return Mth.lerp(1f - (1f - t) * (1f - t), look.size0(), look.size1()) * scale;    // fast, then slower
    }

    @Override
    protected int getLightColor(float partialTick) {
        return this.age <= look.glow() * this.lifetime ? 0xF000F0 : super.getLightColor(partialTick);
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
    }
}
