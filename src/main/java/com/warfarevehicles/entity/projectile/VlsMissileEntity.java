package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.AABB;
import com.atsuishio.superbwarfare.tools.OBB;
import com.warfarevehicles.entity.ZumwaltEntity;
import org.jetbrains.annotations.Nullable;

/**
 * A missile launched from a vertical launch cell. It eases out of the cell slowly on a cloud of
 * launch smoke, tilting gradually toward its target as it climbs, then pitches over and steers
 * at the target in smooth turns limited by {@link Flight#turnDeg}: a locked entity (with optional
 * lead), or else the position the shooter aimed at. Speed builds from the slow launch speed to
 * {@link Flight#maxSpeed}, the acceleration itself growing over the first two seconds. Missiles with a proximity fuse burst next to an entity target, which
 * lets them kill missiles and fast aircraft that a direct hit would miss.
 *
 * Damage, explosion and life come from the vehicle's weapon data, as for any SBW missile.
 */
@SuppressWarnings("deprecation")
public abstract class VlsMissileEntity extends MissileProjectile implements BasicGeoProjectileEntity {

    /** Flight tuning of one missile type. */
    public record Flight(
            double climbHeight,    // blocks climbed (tilting toward the target) before turning
            double tiltDeg,        // lean toward the target reached during the climb
            double maxSpeed,       // blocks / tick
            double accel,          // blocks / tick added each tick until maxSpeed
            double turnDeg,        // max heading change per tick (degrees): higher = harder homing
            double lead,           // fraction of the target's velocity x time-to-go aimed ahead
            double wander,         // random heading jitter per tick (degrees): sloppier guidance
            double proxFuse,       // burst distance from an entity target (0 = contact only)
            int maxTicks,          // self-destruct after this long
            boolean airOnly) {     // drops an entity lock on anything standing on the ground
    }

    private int flightTicks;
    private boolean climbDone;
    /** Within this many ticks of flight from the aim point the missile may turn this hard. */
    private static final double TERMINAL_TICKS = 6.0;
    private static final double TERMINAL_TURN_DEG = 14.0;
    @Nullable
    private Vec3 launchPos;

    protected VlsMissileEntity(EntityType<? extends VlsMissileEntity> type, Level level) {
        super(type, level);
    }

    protected abstract Flight flight();

    /** Exhaust trail particle and count per tick. */
    protected ParticleOptions trail() {
        return ParticleTypes.SMOKE;
    }

    /** How big the launch cloud and trail are: under 1 for light missiles, over 1 for heavy ones. */
    protected float effectScale() {
        return 1f;
    }

    protected int trailCount() {
        return 2;
    }

    /** Ticks over which the acceleration ramps up to its full value. */
    private static final double ACCEL_RAMP_TICKS = 40.0;

    /** Distance a missile flying ``f`` from ``launchSpeed`` covers in ``ticks``, as tick() speeds it up. */
    public static double reach(Flight f, double launchSpeed, int ticks) {
        double speed = launchSpeed, dist = 0;
        for (int t = 1; t <= ticks; t++) {
            double ramp = Math.min(1.0, t / ACCEL_RAMP_TICKS);
            speed = Math.min(f.maxSpeed(), Math.max(speed, 0.05) + f.accel() * (0.15 + 0.85 * ramp));
            dist += speed;
        }
        return dist;
    }
    /** The climb ends after this long even if the height isn't reached. */
    private static final int MAX_CLIMB_TICKS = 90;
    /** Top speed rising through the water from a submerged launch (blocks / tick). */
    private static final double UNDERWATER_SPEED = 0.9;
    /** Ticks spent rising through water (they don't count toward the climb). */
    private int climbTicksUnder;

    /**
     * Rising from a submerged tube the missile passes through the water instead of striking it,
     * and it never pushes through any water once it has pitched over toward its target.
     */
    @Override
    public boolean canPassThroughFluid() {
        return !climbDone;
    }

    /** The speed is set every tick in tick(), so the water's drag on projectiles doesn't apply. */
    @Override
    public void projectileMove(Level level) {
        Vec3 v = this.getDeltaMovement();
        this.setPos(this.getX() + v.x, this.getY() + v.y, this.getZ() + v.z);
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            if (this.isAlive()) clientEffects();
            return;
        }
        if (!this.isAlive()) return;
        Flight f = flight();
        flightTicks++;
        if (flightTicks > f.maxTicks()) {
            this.causeExplode(this.position());
            this.discard();
            return;
        }
        Vec3 vel = this.getDeltaMovement();
        if (launchPos == null) {                                    // leaves the cell straight up,
            launchPos = this.position();                            // whatever way it was fired
            vel = new Vec3(0, Math.max(vel.length(), 0.05), 0);
        }
        double ramp = Math.min(1.0, flightTicks / ACCEL_RAMP_TICKS);
        double speed = Math.min(f.maxSpeed(), Math.max(vel.length(), 0.05) + f.accel() * (0.15 + 0.85 * ramp));
        Vec3 aimNow = aimPoint(f, speed);
        if (this.isInWater()) {                                     // launched from a submarine: the climb
            launchPos = new Vec3(launchPos.x, this.getY(), launchPos.z);   // starts where it breaks the surface
            climbTicksUnder++;
            speed = Math.min(speed, UNDERWATER_SPEED);
        }
        if (!climbDone && !this.isInWater() && (this.getY() - launchPos.y >= f.climbHeight()
                || flightTicks - climbTicksUnder >= MAX_CLIMB_TICKS
                || aimNow != null && aimNow.distanceTo(this.position()) < f.climbHeight())) {
            climbDone = true;                                       // once over, it never climbs again
        }
        if (!climbDone) {                                             // slow climb, leaning toward the target
            Vec3 heading = dir(vel);
            Vec3 aim = aimPoint(f, speed);
            if (aim != null && f.tiltDeg() > 0) {
                Vec3 flat = new Vec3(aim.x - this.getX(), 0, aim.z - this.getZ());
                if (flat.lengthSqr() > 1e-4) {
                    double t = Math.toRadians(f.tiltDeg());
                    Vec3 lean = new Vec3(0, Math.cos(t), 0).add(flat.normalize().scale(Math.sin(t)));
                    heading = turnToward(heading, lean, 1.0);
                }
            }
            this.setDeltaMovement(heading.scale(speed));
            return;
        }

        Entity target = targetEntity();
        if (target != null && f.airOnly() && target.onGround()) target = null;
        if (target != null && f.proxFuse() > 0 && this.distanceTo(target) < f.proxFuse()) {
            detonateAt(target);
            return;
        }
        Vec3 aim = aimPoint(f, speed);
        Vec3 heading = dir(vel);
        if (aim != null) {
            double dist = aim.distanceTo(this.position());
            if (target == null && dist <= speed + 1.0) {           // aimed point reached: burst there
                this.setPos(aim);
                this.causeExplode(aim);
                this.discard();
                return;
            }
            // terminal phase: steer hard enough to come down on a near target instead of overshooting
            double turn = dist < speed * TERMINAL_TICKS ? Math.max(f.turnDeg(), TERMINAL_TURN_DEG) : f.turnDeg();
            Vec3 want = dir(aim.subtract(this.position()));
            if (target == parentShip() || crossesParent(aim)) want = heading;   // never into its own ship
            // close in, a fast missile can't turn tightly enough and flies past: slow it so the
            // remaining turn fits in well under the distance left
            double off = Math.toDegrees(Math.acos(Mth.clamp(heading.dot(want), -1.0, 1.0)));
            if (off > turn) speed = Math.min(speed, Math.max(0.8, 0.6 * dist * turn / off));
            heading = turnToward(heading, want, turn);
        }
        if (f.wander() > 0) heading = jitter(heading, f.wander());
        if (crossesParent(this.position().add(heading.scale(Math.max(speed * 4, 8))))) {
            // about to fly into its own ship: pull up and off the hull, at a turn rate rather than
            // in one snap (a snap straight up, then back on course, looked like a glitch)
            heading = turnToward(heading, dir(new Vec3(heading.x * 0.3, 1.0, heading.z * 0.3)),
                    Math.max(f.turnDeg(), TERMINAL_TURN_DEG));
        }
        this.setDeltaMovement(heading.scale(speed));
    }

    /** The Zumwalt this missile was launched from (its owner, or the vehicle its owner rides). */
    @Nullable
    private ZumwaltEntity parentShip() {
        Entity owner = this.getOwner();
        if (owner instanceof ZumwaltEntity ship) return ship;
        return owner != null && owner.getRootVehicle() instanceof ZumwaltEntity ship ? ship : null;
    }

    /**
     * Whether flying straight at ``aim`` would run into the hull of the ship that launched it, as
     * when the missile being chased dives into that ship: the missile then holds its course.
     */
    private boolean crossesParent(Vec3 aim) {
        ZumwaltEntity ship = parentShip();
        if (ship == null || !ship.getBoundingBox().inflate(2).intersects(new AABB(this.position(), aim))) return false;
        for (OBB obb : ship.getOBBs()) {
            if (obb.contains(this.position())) return false;                // still leaving its cell
            if (OBB.Companion.rayIntersect(obb, this.position(), aim) != null) return true;
        }
        return false;
    }

    /** Where to steer: the locked entity (led by its velocity) or the aimed position. */
    @Nullable
    private Vec3 aimPoint(Flight f, double speed) {
        Entity target = targetEntity();
        if (target != null && !(f.airOnly() && target.onGround())) {
            Vec3 tp = target.getBoundingBox().getCenter();
            double tGo = tp.distanceTo(this.position()) / Math.max(speed, 0.1);
            return tp.add(target.getDeltaMovement().scale(tGo * f.lead()));
        }
        Vec3 pos = this.getTargetPos();
        return pos != null && pos.lengthSqr() > 1e-6 ? pos : null;
    }

    @Nullable
    private Vec3 clientLaunchPos;
    private int clientTicks;

    /**
     * Launch cloud and exhaust trail, spawned on the client as long-range particles: server
     * particles only reach players within 32 blocks, and at several blocks a tick one puff per
     * tick would leave gaps, so the trail is filled in along the whole path flown this tick.
     */
    private void clientEffects() {
        Level lvl = this.level();
        Vec3 now = this.position();
        if (this.isInWater()) {                     // rising from a submarine: bubbles; the launch cloud
            Vec3 prev = new Vec3(this.xo, this.yo, this.zo);       // comes where it breaks the surface
            for (int i = 0; i < 6; i++) {
                Vec3 p = prev.lerp(now, this.random.nextDouble());
                lvl.addParticle(ParticleTypes.BUBBLE_COLUMN_UP, p.x + this.random.nextGaussian() * 0.3, p.y,
                        p.z + this.random.nextGaussian() * 0.3, 0, 0.2, 0);
            }
            clientLaunchPos = null;
            clientTicks = 0;
            return;
        }
        clientTicks++;
        if (clientLaunchPos == null) clientLaunchPos = now;
        Vec3 c = clientLaunchPos;
        float k = effectScale();
        if (clientTicks < (int) (8 + 8 * k)) {                                     // launch: cloud boiling out of the cell
            for (int i = 0; i < (int) (6 * k * k); i++) {
                double ang = this.random.nextDouble() * Math.PI * 2, r = (0.4 + this.random.nextDouble() * 1.4) * k;
                lvl.addAlwaysVisibleParticle(ParticleTypes.CLOUD, true, c.x + Math.cos(ang) * r, c.y + 0.3, c.z + Math.sin(ang) * r,
                        Math.cos(ang) * 0.12, 0.05 + this.random.nextDouble() * 0.08, Math.sin(ang) * 0.12);
            }
            for (int i = 0; i < (int) (3 * k * k); i++) {
                lvl.addAlwaysVisibleParticle(ParticleTypes.LARGE_SMOKE, true, c.x + this.random.nextGaussian() * 0.5, c.y + 0.5,
                        c.z + this.random.nextGaussian() * 0.5, 0, 0.12, 0);
            }
            if (clientTicks < 4) {
                lvl.addAlwaysVisibleParticle(ParticleTypes.FLASH, true, c.x, c.y + 0.5, c.z, 0, 0, 0);
                lvl.addAlwaysVisibleParticle(ParticleTypes.LAVA, true, c.x, c.y + 0.3, c.z, 0, 0, 0);
            }
        }
        Vec3 prev = new Vec3(this.xo, this.yo, this.zo);
        Vec3 seg = now.subtract(prev);
        double len = seg.length();
        Vec3 back = len > 1e-4 ? seg.scale(1 / len) : new Vec3(0, 1, 0);
        int steps = Math.max(1, (int) Math.ceil(len / (0.5 / k)));
        for (int i = 0; i < steps; i++) {                           // trail along the path flown this tick
            Vec3 p = prev.add(seg.scale((double) i / steps)).subtract(back.scale(0.6));
            lvl.addAlwaysVisibleParticle(ParticleTypes.CAMPFIRE_COSY_SMOKE, true, p.x, p.y, p.z,
                    this.random.nextGaussian() * 0.01, 0.01, this.random.nextGaussian() * 0.01);
            if (i % 2 == 0) {
                lvl.addAlwaysVisibleParticle(trail(), true, p.x, p.y, p.z, 0, 0, 0);
            }
            if (k > 1.1f && i % 3 == 0) {                          // heavy motors: thick billowing smoke
                lvl.addAlwaysVisibleParticle(ParticleTypes.LARGE_SMOKE, true, p.x, p.y, p.z, 0, 0.01, 0);
            }
        }
        Vec3 tail = now.subtract(back.scale(0.7));                  // motor flame
        lvl.addAlwaysVisibleParticle(ParticleTypes.FLAME, true, tail.x, tail.y, tail.z, -back.x * 0.05, -back.y * 0.05, -back.z * 0.05);
        lvl.addAlwaysVisibleParticle(ParticleTypes.SMALL_FLAME, true, tail.x, tail.y, tail.z, 0, 0, 0);
    }

    @Nullable
    private Entity targetEntity() {
        String uuid = this.getTargetUUID();
        if (uuid == null || uuid.isEmpty() || "none".equals(uuid)) return null;
        Entity e = EntityFindUtil.findEntity(this.level(), uuid);
        return e != null && e.isAlive() ? e : null;
    }

    /** Proximity burst: the warhead goes off here, and a missile target is destroyed outright. */
    private void detonateAt(Entity target) {
        if (target instanceof Projectile) {
            try {
                target.hurt(this.damageSources().explosion(this, this.getOwner()), 9999f);
            } catch (Exception ignored) {
            }
            if (target.isAlive()) target.discard();
        }
        this.causeExplode(this.position());
        this.discard();
    }

    private static Vec3 dir(Vec3 v) {
        return v.lengthSqr() < 1e-8 ? new Vec3(0, 1, 0) : v.normalize();
    }

    /** Rotates unit vector ``from`` toward ``to`` by at most ``maxDeg`` degrees. */
    private static Vec3 turnToward(Vec3 from, Vec3 to, double maxDeg) {
        double cos = Math.max(-1, Math.min(1, from.dot(to)));
        double angle = Math.acos(cos);
        double max = Math.toRadians(maxDeg);
        if (angle <= max) return to;
        Vec3 axis = from.cross(to);
        if (axis.lengthSqr() < 1e-10) {                 // opposite: pick any perpendicular
            axis = Math.abs(from.y) < 0.9 ? from.cross(new Vec3(0, 1, 0)) : from.cross(new Vec3(1, 0, 0));
        }
        return rotate(from, axis.normalize(), max);
    }

    private Vec3 jitter(Vec3 v, double deg) {
        Vec3 axis = new Vec3(this.random.nextGaussian(), this.random.nextGaussian(), this.random.nextGaussian());
        axis = axis.subtract(v.scale(axis.dot(v)));
        if (axis.lengthSqr() < 1e-8) return v;
        return rotate(v, axis.normalize(), Math.toRadians(deg) * this.random.nextDouble());
    }

    /** Rodrigues rotation of v about unit axis k. */
    private static Vec3 rotate(Vec3 v, Vec3 k, double a) {
        double c = Math.cos(a), s = Math.sin(a);
        return v.scale(c).add(k.cross(v).scale(s)).add(k.scale(k.dot(v) * (1 - c))).normalize();
    }

    // ── misc ────────────────────────────────────────────────────────────────

    @Override
    protected Item getDefaultItem() {
        return Items.IRON_INGOT;
    }

    @Override
    public SoundEvent getSound() {
        return SoundEvents.FIREWORK_ROCKET_LAUNCH;
    }

    @Override
    public float getVolume() {
        return 1.5f;
    }

    // ── SBW Bedrock projectile model: SBW's defaults (models/bedrock/projectile/<id>.geo.json) ──

    @Override
    public ResourceLocation getModel() {
        return BasicGeoProjectileEntity.DefaultImpls.getModel(this);
    }

    @Override
    public ResourceLocation getAnimation() {
        return BasicGeoProjectileEntity.DefaultImpls.getAnimation(this);
    }

    @Override
    public BakedModelInstance getModelInstance() {
        return BasicGeoProjectileEntity.DefaultImpls.getModelInstance(this);
    }

    @Override
    public BasicProjectileAnimationInstance<?> getAnimationInstance() {
        return BasicGeoProjectileEntity.DefaultImpls.getAnimationInstance(this);
    }

    @Override
    public ResourceLocation getEmissiveTexture() {
        return BasicGeoProjectileEntity.DefaultImpls.getEmissiveTexture(this);
    }

    @Override
    public int getHiddenTicks() {
        return BasicGeoProjectileEntity.DefaultImpls.getHiddenTicks(this);
    }

    @Override
    public int getFlareHiddenTicks() {
        return BasicGeoProjectileEntity.DefaultImpls.getFlareHiddenTicks(this);
    }
}
