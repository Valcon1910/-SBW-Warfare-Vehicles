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
     * @param weapon   the weapon it fires (vehicle data)
     * @param seat     its gunner's seat, or -1 for one that works by itself
     * @param pivot    where its guns turn (local)
     * @param length   from the pivot to the muzzles
     * @param barrels  each barrel's offset to the left of the line of fire
     * @param restYaw  where it faces unused, and the middle of its arc
     * @param yawLimit how far it trains either side of that
     */
    public record Spec(String name, String weapon, int seat, Vec3 pivot, double length, double[] barrels,
                       float restYaw, float yawLimit, float minElev, float maxElev, float yawRate, float elevRate) {
    }

    /** Laid when within this many degrees of the wanted direction. */
    private static final float TOLERANCE = 1.5f;

    public final Spec spec;
    private float yaw, yawO, elev, elevO;
    private boolean aiming, laid;
    private int next;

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

    /** Muzzle of the barrel that fires next (local). */
    public Vec3 muzzle(float pt) {
        Vec3 left = dir(yaw(pt) - 90f, 0f);
        return spec.pivot().add(left.scale(spec.barrels()[next])).add(direction(pt).scale(spec.length()));
    }

    /** The next shot leaves from the next barrel. */
    void fired() {
        next = (next + 1) % spec.barrels().length;
    }

    private static Vec3 dir(float yaw, float elev) {
        double y = Math.toRadians(yaw), e = Math.toRadians(elev);
        return new Vec3(-Math.sin(y) * Math.cos(e), Math.sin(e), Math.cos(y) * Math.cos(e));
    }
}
