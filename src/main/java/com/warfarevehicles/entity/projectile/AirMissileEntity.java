package com.warfarevehicles.entity.projectile;

import com.warfarevehicles.client.fx.WeaponFx;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Guided missiles fired off a rail or out of a tube along its line (the RAH-66's, and the
 * Independence's RAM): the motor burns for a moment, then the
 * missile coasts on its speed. Hellfires (off a rail, or straight up out of a
 * ship's vertical cells) climb first and come down on the weaker top of a vehicle;
 * Stingers fly a collision course and burst beside an aircraft.
 */
public class AirMissileEntity extends GuidedMissileEntity {

    /** Tuning of one type (blocks, ticks, degrees); ``loft`` = height gained per block of range. */
    public record Spec(int boostTicks, double accel, double maxSpeed, double drag, double turnDeg, double nav,
                       double proxFuse, double loft, int maxTicks, float effectScale) {

        /** Distance covered in ``ticks`` from the rail. */
        public double reach(int ticks) {
            double v = RAIL_SPEED, dist = 0;
            for (int t = 1; t <= ticks; t++) {
                v = t <= boostTicks ? Math.min(maxSpeed, v + accel) : v * (1 - drag);
                dist += v;
            }
            return dist;
        }
    }

    public static final Spec HELLFIRE = new Spec(22, 0.26, 5.5, 0.005, 6.0, 4.0, 0, 0.28, 260, 0.45f);
    public static final Spec STINGER = new Spec(18, 0.45, 7.0, 0.012, 13.0, 4.0, 1.8, 0, 160, 0.28f);

    /** RIM-116 Rolling Airframe Missile (SeaRAM): a Sidewinder motor, hard turns, bursts beside its target. */
    public static final Spec RAM = new Spec(16, 0.6, 8.0, 0.010, 18.0, 4.5, 3.0, 0, 120, 0.4f);

    /** Speed it leaves the rail with. */
    private static final double RAIL_SPEED = 1.0;
    /** Flies straight this long, clear of what launched it. */
    private static final int CLEAR_TICKS = 5;

    private final Spec spec;
    private int seenTicks;

    public AirMissileEntity(EntityType<? extends AirMissileEntity> type, Level level, Spec spec) {
        super(type, level);
        this.spec = spec;
    }

    @Override
    protected void fly() {
        Vec3 v = this.getDeltaMovement(), pos = this.position();
        Vec3 heading = Steering.dir(v);
        if (speed < 0) {
            speed = Math.min(v.length(), RAIL_SPEED);
            if (spec == HELLFIRE && parentShip() != null) heading = new Vec3(0, 1, 0);      // a ship's cells stand upright
            ignitionSound(3f, 1.1f);
        }
        speed = flightTicks <= spec.boostTicks() ? Math.min(spec.maxSpeed(), speed + spec.accel()) : speed * (1 - spec.drag());
        if (flightTicks > spec.maxTicks()) {
            detonate();
            return;
        }
        Entity target = target();
        if (flightTicks > CLEAR_TICKS) {
            Vec3 aim = target != null ? hitPoint(target) : aimedAt();
            if (target != null && spec.proxFuse() > 0 && proximityFuze(target, spec.proxFuse())) return;
            if (aim != null) {
                double range = Math.hypot(aim.x - pos.x, aim.z - pos.z);
                Vec3 over = spec.loft() > 0 && range > 24 ? aim.add(0, Math.min(45, (range - 24) * spec.loft()), 0) : aim;
                heading = Steering.proNav(pos, heading, speed, over, targetVelocity(), spec.nav(), spec.turnDeg());
            } else if (flightTicks > spec.boostTicks()) {           // nothing to steer for: it falls away
                heading = Steering.dir(heading.add(0, -0.012, 0));
            }
        }
        this.setDeltaMovement(heading.scale(speed));
    }

    @Override
    protected boolean motorLit() {
        return seenTicks <= spec.boostTicks();
    }

    @Override
    protected void flightEffects() {
        seenTicks++;
        if (motorLit()) WeaponFx.motorTrail(this, spec.effectScale(), Math.min(1f, seenTicks / 3f));
        else WeaponFx.coast(this, spec.effectScale(), false);
    }
}
