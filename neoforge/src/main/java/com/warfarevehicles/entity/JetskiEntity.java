package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.Vec3;

/**
 * Jet ski. Steering turns the handlebars and the jet nozzle together (client-side, smoothed from
 * the rider's left/right input; see JetskiRenderer), and on the water it throws spray from the
 * effect locators of the model (tools/jetski/build_jetski.py): a rooster tail from the nozzle
 * that grows with the throttle, bow splashes, side spray and a trailing wake while moving, and
 * a little foam and dripping at idle, all only while someone is riding it.
 */
public class JetskiEntity extends VehicleEntity {

    /** Largest handlebar / nozzle deflection, degrees. */
    public static final float MAX_STEER_DEG = 28f;

    // Effect locators (model px: x to the side, y up from the origin, z toward the stern),
    // same values as LOCATORS_ROOT / LOCATORS_NOZZLE in tools/jetski/build_jetski.py
    /** The model is drawn at this scale (JetskiRenderer.renderScale). */
    public static final float RENDER_SCALE = 1.5f;

    private static final double[] NOZZLE_EXIT = {0, 5.7067, 26.24};
    private static final double[] NOZZLE_PIVOT = {0, 5.7067, 23.04};
    private static final double[][] BOW = {{-4.8, 7.4667, -15.2}, {4.8, 7.4667, -15.2}};
    private static final double[][] SIDE = {{-8, 7.4667, 1.6}, {8, 7.4667, 1.6}};
    private static final double[] STERN = {0, 7.4667, 22.4};

    private float steer, steerO;          // degrees, + = turning left
    private float throttle;               // 0..1, smoothed

    /** Badge drawn on this vehicle's container (crate) item. */
    @Override
    public ResourceLocation getVehicleItemIcon() {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    public JetskiEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public JetskiEntity(Level level, double x, double y, double z) {
        this(ModEntities.JETSKI.get(), level);
        this.setPos(x, y, z);
    }

    public float getSteer(float partialTicks) {
        return Mth.lerp(partialTicks, steerO, steer);
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.level().isClientSide()) return;
        steerO = steer;
        boolean driven = this.getFirstPassenger() != null;
        float target = !driven ? 0f : (this.leftInputDown() ? MAX_STEER_DEG : 0f) - (this.rightInputDown() ? MAX_STEER_DEG : 0f);
        steer += (target - steer) * 0.3f;
        float speed = (float) this.getDeltaMovement().horizontalDistance();
        float wantThrottle = driven && this.forwardInputDown() ? 1f : Math.min(1f, speed * 1.5f);
        throttle += (wantThrottle - throttle) * 0.15f;
        if (driven) waterEffects(speed);           // nothing when it's only pushed or drifting
    }

    // ── water effects ───────────────────────────────────────────────────────

    /** Height of the water surface under the ski, or NaN when it isn't on or in water. */
    private double waterSurface() {
        BlockPos pos = BlockPos.containing(this.getX(), this.getY() + 0.3, this.getZ());
        for (int i = 0; i < 3; i++, pos = pos.below()) {
            FluidState fluid = this.level().getFluidState(pos);
            if (fluid.is(FluidTags.WATER)) return pos.getY() + fluid.getHeight(this.level(), pos);
        }
        return Double.NaN;
    }

    /** Model px (as in the .geo) -> world position, following the ski's yaw. */
    private Vec3 world(double mx, double my, double mz) {
        double yaw = Math.toRadians(this.getYRot());
        double k = RENDER_SCALE / 16.0;
        double fwd = -mz * k, side = mx * k;             // model -Z is the bow
        double sin = Math.sin(yaw), cos = Math.cos(yaw);
        // entity forward is (-sin, cos); its right-hand side is (-cos, -sin)
        return new Vec3(this.getX() - sin * fwd - cos * side, this.getY() + my * k,
                this.getZ() + cos * fwd - sin * side);
    }

    private void waterEffects(float speed) {
        double surface = waterSurface();
        if (Double.isNaN(surface)) return;
        Level lvl = this.level();
        double yaw = Math.toRadians(this.getYRot());
        Vec3 fwd = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        Vec3 right = new Vec3(-Math.cos(yaw), 0, -Math.sin(yaw));
        float moving = Mth.clamp(speed / 0.6f, 0f, 1f);

        // rooster tail out of the nozzle: up and back, deflected with the nozzle, grows with throttle
        if (throttle > 0.05f) {
            double a = Math.toRadians(-steer);                  // nozzle yaw about its pivot
            double ex = NOZZLE_PIVOT[0] + (NOZZLE_EXIT[2] - NOZZLE_PIVOT[2]) * Math.sin(a);
            double ez = NOZZLE_PIVOT[2] + (NOZZLE_EXIT[2] - NOZZLE_PIVOT[2]) * Math.cos(a);
            Vec3 exit = world(ex, NOZZLE_EXIT[1], ez);
            Vec3 jet = world(ex + Math.sin(a) * 16, NOZZLE_EXIT[1], ez + Math.cos(a) * 16).subtract(world(ex, NOZZLE_EXIT[1], ez)).normalize();
            int n = 1 + (int) (throttle * 5);
            for (int i = 0; i < n; i++) {
                double s = 0.25 + this.random.nextDouble() * 0.35 * throttle;
                lvl.addParticle(ParticleTypes.CLOUD, exit.x, Math.max(exit.y, surface), exit.z,
                        jet.x * s + jitter(0.04), 0.12 + 0.28 * throttle + jitter(0.04), jet.z * s + jitter(0.04));
            }
            for (int i = 0; i < 2 + (int) (throttle * 6); i++) {    // falling droplets along the arc
                double d = this.random.nextDouble() * (0.6 + 2.2 * throttle);
                double h = d * (0.9 - 0.25 * d / (0.6 + 2.2 * throttle)) * throttle;
                lvl.addParticle(ParticleTypes.SPLASH, exit.x + jet.x * d + jitter(0.15), surface + h,
                        exit.z + jet.z * d + jitter(0.15), 0, 0, 0);
            }
        }
        if (moving > 0.08f) {
            // bow splashes thrown out to both sides
            for (double[] b : BOW) {
                Vec3 p = world(b[0], b[1], b[2]);
                double out = Math.signum(b[0]);
                for (int i = 0; i < 1 + (int) (moving * 3); i++) {
                    lvl.addParticle(ParticleTypes.SPLASH, p.x + right.x * out * 0.3 + jitter(0.1), surface + 0.05,
                            p.z + right.z * out * 0.3 + jitter(0.1), 0, 0, 0);
                }
                if (this.random.nextFloat() < moving) {
                    lvl.addParticle(ParticleTypes.CLOUD, p.x, surface + 0.05, p.z,
                            right.x * out * 0.08 * moving, 0.05 * moving, right.z * out * 0.08 * moving);
                }
            }
            // side spray along the hull
            for (double[] sdp : SIDE) {
                if (this.random.nextFloat() < moving * 0.8f) {
                    Vec3 p = world(sdp[0], sdp[1], sdp[2]);
                    double out = Math.signum(sdp[0]);
                    lvl.addParticle(ParticleTypes.SPLASH, p.x + right.x * out * 0.2, surface + 0.05, p.z + right.z * out * 0.2, 0, 0, 0);
                }
            }
            // trailing wake: foam left on the water behind the stern
            Vec3 w = world(STERN[0], STERN[1], STERN[2] + 8);
            for (int i = 0; i < 1 + (int) (moving * 2); i++) {
                lvl.addParticle(ParticleTypes.BUBBLE_POP, w.x + right.x * jitter(0.5) - fwd.x * this.random.nextDouble(),
                        surface + 0.02, w.z + right.z * jitter(0.5) - fwd.z * this.random.nextDouble(), 0, 0.01, 0);
            }
        } else if (this.random.nextFloat() < 0.15f) {
            // idle: a little foam round the hull and drips off the nozzle
            double[] src = this.random.nextBoolean() ? SIDE[this.random.nextInt(2)] : NOZZLE_EXIT;
            Vec3 p = world(src[0], src[1], src[2]);
            ParticleOptions type = src == NOZZLE_EXIT ? ParticleTypes.DRIPPING_WATER : ParticleTypes.BUBBLE_POP;
            lvl.addParticle(type, p.x, src == NOZZLE_EXIT ? p.y : surface + 0.02, p.z, 0, 0, 0);
        }
    }

    private double jitter(double r) {
        return (this.random.nextDouble() - 0.5) * 2 * r;
    }
}
