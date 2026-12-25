package com.warfarevehicles.client.fx;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.util.Mth;

/** One billboard of smoke, fire or spray that grows, cools and fades as its Look says. */
class Puff extends TextureSheetParticle {

    private final Look look;
    private final float scale, spin, sway, tone;
    private final SpriteSet sprites;

    /** Gained per tick; air drag turns it into a slow steady drift. */
    private static final double WIND_X = 0.0011, WIND_Z = 0.0005, EDDY = 0.0009;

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
        this.sprites = sprites;
        // no two puffs quite the same grey: a cloud keeps its folds however many are drawn over each other
        this.tone = look.sheet() == Look.Sheet.PLUME ? 0.74f + 0.26f * this.random.nextFloat() : 1f;
        this.sway = this.random.nextFloat() * Mth.TWO_PI;
        this.pickSprite(sprites);
        shade();
    }

    private void shade() {
        float t = (float) this.age / this.lifetime;
        if (look.sheet() == Look.Sheet.FIRE) this.setSpriteFromAge(sprites);         // a hot ball that tears into wisps
        // colours change early (it cools fast), it thins out late
        float c = Math.min(1f, t * 1.8f);
        this.rCol = Mth.lerp(c, look.rgb0() >> 16 & 255, look.rgb1() >> 16 & 255) / 255f * tone;
        this.gCol = Mth.lerp(c, look.rgb0() >> 8 & 255, look.rgb1() >> 8 & 255) / 255f * tone;
        this.bCol = Mth.lerp(c, look.rgb0() & 255, look.rgb1() & 255) / 255f * tone;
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
        if (look.sheet() == Look.Sheet.PLUME) {                 // the wind, and eddies that pull a trail out of its line
            double a = sway + this.age * 0.09;
            this.xd += WIND_X + EDDY * Math.sin(a);
            this.zd += WIND_Z + EDDY * Math.cos(a * 1.3);
        }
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
        return SmokeSheet.INSTANCE;
    }
}
