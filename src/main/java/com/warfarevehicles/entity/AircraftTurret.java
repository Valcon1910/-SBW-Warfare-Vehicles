package com.warfarevehicles.entity;

import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

/**
 * A gun turret on an aircraft: turns toward a point given in the aircraft's own frame at a limited
 * rate, within its stops. Server and clients run the same slew from the same synced point.
 * Local frame (blocks): +z forward, +x port, +y up. Yaw is measured from the nose, + to starboard.
 */
public final class AircraftTurret {

    /**
     * @param pivot    where its gun turns (local)
     * @param length   from the pivot to the muzzle
     * @param restYaw  where it faces unused, and the middle of its arc
     * @param yawLimit how far it trains either side of that
     */
    public record Spec(Vec3 pivot, double length, float restYaw, float yawLimit, float minElev, float maxElev,
                       float yawRate, float elevRate) {
    }

    /** Laid when within this many degrees of the wanted direction. */
    private static final float TOLERANCE = 1.5f;

    public final Spec spec;
    private float yaw, yawO, elev, elevO;
    private boolean aiming, laid;

    public AircraftTurret(Spec spec) {
        this.spec = spec;
        yaw = yawO = spec.restYaw();
    }

    /** One tick of slew toward ``aim`` (local), or home when null. */
    void tick(Vec3 aim) {
        yawO = yaw;
        elevO = elev;
        aiming = aim != null;
        float rel = 0f, wantElev = 0f;
        if (aim != null) {
            Vec3 to = aim.subtract(spec.pivot());
            rel = relYaw(to);
            wantElev = elevation(to);
        }
        float goal = Mth.clamp(rel, -spec.yawLimit(), spec.yawLimit());
        float goalElev = Mth.clamp(wantElev, spec.minElev(), spec.maxElev());
        float off = goal - Mth.wrapDegrees(yaw - spec.restYaw());
        if (spec.yawLimit() >= 180f) off = Mth.wrapDegrees(off);           // free to go round: the short way
        yaw = Mth.wrapDegrees(yaw + Mth.clamp(off, -spec.yawRate(), spec.yawRate()));
        elev += Mth.clamp(goalElev - elev, -spec.elevRate(), spec.elevRate());
        float left = Mth.wrapDegrees(rel - Mth.wrapDegrees(yaw - spec.restYaw()));
        // near the vertical, train hardly matters
        laid = aiming && Math.abs(left) * Math.cos(Math.toRadians(wantElev)) < TOLERANCE && Math.abs(wantElev - elev) < TOLERANCE;
    }

    private float relYaw(Vec3 to) {
        return Mth.wrapDegrees((float) Math.toDegrees(Math.atan2(-to.x, to.z)) - spec.restYaw());
    }

    private static float elevation(Vec3 to) {
        return (float) Math.toDegrees(Math.atan2(to.y, Math.hypot(to.x, to.z)));
    }

    /** Its stops let it point at ``aim`` (local). */
    public boolean covers(Vec3 aim) {
        Vec3 to = aim.subtract(spec.pivot());
        float e = elevation(to);
        return Math.abs(relYaw(to)) <= spec.yawLimit() && e >= spec.minElev() && e <= spec.maxElev();
    }

    /** It has something to point at. */
    public boolean aiming() {
        return aiming;
    }

    /** It points at it. */
    public boolean laid() {
        return laid;
    }

    public float yaw(float pt) {
        return yawO + Mth.wrapDegrees(yaw - yawO) * pt;
    }

    public float elev(float pt) {
        return Mth.lerp(pt, elevO, elev);
    }

    /** Line of fire (local). */
    public Vec3 direction(float pt) {
        return dir(yaw(pt), elev(pt));
    }

    /** Its muzzle (local). */
    public Vec3 muzzle(float pt) {
        return spec.pivot().add(direction(pt).scale(spec.length()));
    }

    private static Vec3 dir(float yaw, float elev) {
        double y = Math.toRadians(yaw), e = Math.toRadians(elev);
        return new Vec3(-Math.sin(y) * Math.cos(e), Math.sin(e), Math.cos(y) * Math.cos(e));
    }
}
