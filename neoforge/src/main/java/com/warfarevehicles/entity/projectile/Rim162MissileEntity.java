package com.warfarevehicles.entity.projectile;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * RIM-162 Evolved SeaSparrow: short range, quick off the rail and agile. It burns out early and
 * bleeds speed in turns after that, so a target near the edge of its range can outrun it. The
 * ship's automatic defence fires it at incoming missiles with a shorter climb.
 */
public class Rim162MissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.INTERCEPT, 9, 15, 28, 0.26, 6.0, 0, 0.012,
            7.0, 3.5, 3.0, 200, true);
    /** Point-defence shot: barely climbs and burns harder. */
    public static final Flight INTERCEPT = new Flight(Path.INTERCEPT, 3, 35, 30, 0.6, 7.5, 0, 0.010,
            16.0, 4.5, 4.0, 140, true);

    /** Out of a trainable box launcher (the Ford's Mk 29): along its tube, onto its course at once. */
    private static final Flight BOX = new Flight(Path.INTERCEPT, 2.5, 0, 28, 0.26, 6.0, 0, 0.012,
            9.0, 3.5, 3.0, 200, true);

    private boolean interceptor, box;

    public Rim162MissileEntity(EntityType<? extends Rim162MissileEntity> type, Level level) {
        super(type, level);
    }

    /** Launched by the automatic defence at an incoming missile. */
    public void setInterceptor(boolean interceptor) {
        this.interceptor = interceptor;
    }

    @Override
    protected Vec3 launchHeading() {
        Vec3 along = Steering.dir(this.getDeltaMovement());
        box = along.y < 0.95;
        return box ? along : super.launchHeading();
    }

    @Override
    protected Flight flight() {
        return interceptor ? INTERCEPT : box ? BOX : FLIGHT;
    }

    @Override
    protected float effectScale() {
        return 0.6f;
    }
}
