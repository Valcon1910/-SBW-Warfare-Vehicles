package com.warfarevehicles.entity.projectile;

import net.minecraft.world.phys.Vec3;

/** Vector maths for guided weapons: limited-rate turns and proportional navigation. */
final class Steering {

    private Steering() {
    }

    static Vec3 dir(Vec3 v) {
        return v.lengthSqr() < 1e-10 ? new Vec3(0, 1, 0) : v.normalize();
    }

    static double angleDeg(Vec3 a, Vec3 b) {
        return Math.toDegrees(Math.acos(Math.max(-1, Math.min(1, a.dot(b)))));
    }

    /** Rotates unit vector ``from`` toward ``to`` by at most ``maxDeg`` degrees. */
    static Vec3 turnToward(Vec3 from, Vec3 to, double maxDeg) {
        if (angleDeg(from, to) <= maxDeg) return to;
        Vec3 axis = from.cross(to);
        if (axis.lengthSqr() < 1e-10) {                 // opposite: pick any perpendicular
            axis = Math.abs(from.y) < 0.9 ? from.cross(new Vec3(0, 1, 0)) : from.cross(new Vec3(1, 0, 0));
        }
        return rotate(from, axis.normalize(), Math.toRadians(maxDeg));
    }

    /** Rodrigues rotation of v about unit axis k. */
    static Vec3 rotate(Vec3 v, Vec3 k, double a) {
        double c = Math.cos(a), s = Math.sin(a);
        return v.scale(c).add(k.cross(v).scale(s)).add(k.scale(k.dot(v) * (1 - c))).normalize();
    }

    /**
     * Proportional navigation: turns the heading ``n`` times as fast as the line of sight to the
     * target rotates, which flies a collision course instead of chasing the target's tail. Far off
     * the nose there is no useful course to correct, so it turns onto the lead point first.
     */
    static Vec3 proNav(Vec3 pos, Vec3 heading, double speed, Vec3 target, Vec3 targetVel, double n, double maxDeg) {
        Vec3 r = target.subtract(pos);
        double d2 = Math.max(r.lengthSqr(), 1e-6), d = Math.sqrt(d2);
        Vec3 lead = dir(r.add(targetVel.scale(d / Math.max(speed, 0.1))));
        if (heading.dot(r) < 0.7 * d) return turnToward(heading, lead, maxDeg);
        Vec3 vr = targetVel.subtract(heading.scale(speed));
        Vec3 omega = r.cross(vr).scale(1 / d2);          // line-of-sight rate (radians per tick)
        Vec3 want = dir(heading.add(omega.scale(n).cross(heading)));
        // a small pull toward the lead point takes out what is left when the sight line stands still
        want = dir(want.add(lead.scale(0.15)));
        return turnToward(heading, want, maxDeg);
    }
}
