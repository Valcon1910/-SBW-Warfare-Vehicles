package com.warfarevehicles.client.fx;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.SpriteSet;

/** A burning fragment thrown out of a burst: it falls in an arc and draws a line of smoke behind it. */
final class Streamer extends Puff {

    private final Look smoke;
    private final float size;

    Streamer(ClientLevel level, double x, double y, double z, double vx, double vy, double vz, Look smoke, float size, SpriteSet sprites) {
        super(level, x, y, z, vx, vy, vz, Look.FRAGMENT, size, sprites);
        this.smoke = smoke;
        this.size = size;
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.isAlive()) return;
        double dx = this.x - this.xo, dy = this.y - this.yo, dz = this.z - this.zo;
        int n = Math.min(3, 1 + (int) (Math.sqrt(dx * dx + dy * dy + dz * dz) / (0.6 * size)));
        float thin = 1f - 0.6f * this.age / this.lifetime;                // the smoke gives out as it burns up
        for (int i = 0; i < n; i++) {
            double t = (i + this.random.nextDouble()) / n;
            Fx.puff(smoke, size * thin, this.xo + dx * t, this.yo + dy * t, this.zo + dz * t,
                    dx * 0.06 + Fx.gauss(0.008), dy * 0.06 + Fx.gauss(0.008), dz * 0.06 + Fx.gauss(0.008));
        }
    }
}
