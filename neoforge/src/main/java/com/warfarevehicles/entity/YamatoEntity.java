package com.warfarevehicles.entity;

import com.warfarevehicles.init.ModEntities;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * IJN Yamato as of April 1945 (model, seats and weapons from tools/yamato). WarshipEntity gives it
 * the ship handling, the solid hull and its 69 gun mounts (YamatoMounts); this class adds:
 * <ul>
 *   <li>four crew seats whose guns lay onto the point under the gunner's crosshair: each mount
 *       trains toward it from where it stands and elevates for its own shell's trajectory;</li>
 *   <li>firing only from guns that bear: a shot goes from the next barrel (in turn) whose mount is
 *       laid on the target, inside its arcs, and not firing into the ship's own structure;</li>
 *   <li>recoil and muzzle smoke on the barrel that fired, on every client.</li>
 * </ul>
 */
public class YamatoEntity extends WarshipEntity {

    public static final int SEAT_HELM = 0;
    public static final int SEAT_SECONDARY = 1;
    public static final int SEAT_HEAVY_AA = 2;
    public static final int SEAT_LIGHT_AA = 3;
    private static final int SEATS = 4;

    /** 27 knots is 0.46 b/t at 1:1.5; game speed kept in proportion to the Zumwalt's (31 kn = 0.8). */
    private static final Handling HANDLING = new Handling(0.7, 0.2, 0.0011, 0.0008, 0.0016,
            0.008f, 0.010f, 0.25f, 0.015f, 0.35, 0.35, 120);
    /** 263 m x 38.9 m hull, keel 10.4 m down, topmast 42 m up (1.5 m per block). */
    private static final Hull HULL = new Hull(88.0, 13.5, 7.5, 30.0);

    // The gunners' aim points (world), and each seat's last shot: (sequence << 9) | (mount << 2) | barrel.
    @SuppressWarnings("unchecked")
    private static final EntityDataAccessor<Vector3f>[] AIM = new EntityDataAccessor[SEATS];
    @SuppressWarnings("unchecked")
    private static final EntityDataAccessor<Integer>[] FIRED = new EntityDataAccessor[SEATS];

    static {
        for (int i = 0; i < SEATS; i++) {
            AIM[i] = SynchedEntityData.defineId(YamatoEntity.class, EntityDataSerializers.VECTOR3);
            FIRED[i] = SynchedEntityData.defineId(YamatoEntity.class, EntityDataSerializers.INT);
        }
    }

    private int fireSequence;
    /** Next barrel (in each weapon's own order) to try first, so the guns fire in turn. */
    private final Map<String, Integer> nextBarrel = new HashMap<>();
    /** Ticks until a gunner may be told again that their guns don't bear. */

    // Client: recoil left on each barrel (ticks), for the renderer.
    private final float[][] recoil;

    public YamatoEntity(EntityType<?> type, Level level) {
        super(type, level);
        recoil = new float[YamatoMounts.MOUNTS.length][];
        for (int i = 0; i < recoil.length; i++) recoil[i] = new float[YamatoMounts.MOUNTS[i].barrels().length];
    }

    public YamatoEntity(Level level, double x, double y, double z) {
        this(ModEntities.YAMATO.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        for (int i = 0; i < SEATS; i++) {
            builder.define(AIM[i], new Vector3f());
            builder.define(FIRED[i], 0);
        }
    }

    @Override
    protected Hull hull() {
        return HULL;
    }

    @Override
    protected Handling handling() {
        return HANDLING;
    }

    @Override
    public Mount[] mounts() {
        return YamatoMounts.MOUNTS;
    }

    @Override
    protected double midship() {
        return 262.9 / 2;
    }

    @Override
    public ResourceLocation getVehicleItemIcon() {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/gui/vehicle/type/water.png");
    }

    // ── Aiming ──────────────────────────────────────────────────────────────

    @Override
    public boolean wantsAim(int seat) {
        return seat >= 0 && seat < SEATS;
    }

    @Override
    public void setSeatAim(int seat, Vec3 aim) {
        if (!wantsAim(seat)) return;
        // relative to the ship, so float precision holds anywhere in the world
        this.entityData.set(AIM[seat], new Vector3f((float) (aim.x - this.getX()), (float) (aim.y - this.getY()),
                (float) (aim.z - this.getZ())));
    }

    @Nullable
    @Override
    protected Vec3 aimPoint(int seat) {
        if (!wantsAim(seat)) return null;
        Vector3f v = this.entityData.get(AIM[seat]);
        if (v.lengthSquared() < 1e-6f) return null;                // nothing sent yet: along the view
        return new Vec3(this.getX() + v.x, this.getY() + v.y, this.getZ() + v.z);
    }

    // ── Firing ──────────────────────────────────────────────────────────────

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        if (!layGun(living, weaponName)) return;
        super.vehicleShoot(living, weaponName, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (!layGun(living, weaponName)) return;
        super.vehicleShoot(living, weaponName, uuid, targetPos);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = living == null ? null : this.getGunName(this.getSeatIndex(living));
        if (!layGun(living, weaponName)) return;
        super.vehicleShoot(living, uuid, targetPos);
    }

    /**
     * No gun of this seat can fire (none bears, or every line of fire crosses the ship): SBW then
     * doesn't fire at all, so the gunner hears no shot that never leaves a barrel.
     */
    @Override
    public boolean canShoot(LivingEntity living) {
        if (!super.canShoot(living)) return false;
        String weapon = this.getGunName(this.getSeatIndex(living));
        if (weapon == null) return true;
        // SBW asks every frame / tick while the trigger is held; the answer only changes per tick
        if (weapon.equals(canShootWeapon) && this.tickCount == canShootTick) return canShootResult;
        canShootWeapon = weapon;
        canShootTick = this.tickCount;
        canShootResult = gunsBear(weapon);
        return canShootResult;
    }

    private String canShootWeapon;
    private int canShootTick = -1;
    private boolean canShootResult;

    private boolean gunsBear(String weapon) {
        boolean mounted = false;
        Mount[] mounts = mounts();
        for (int i = 0; i < mounts.length; i++) {
            if (!mounts[i].weapon().equals(weapon)) continue;
            mounted = true;
            if (!mountBears(i)) continue;
            Vec3 dir = barrelDirection(i, 1f);
            for (int b = 0; b < mounts[i].barrels().length; b++) {
                if (clearOfHull(muzzle(i, b, 1f), dir, CLEAR_LINE)) return true;
            }
        }
        return !mounted;
    }

    /** How far ahead of a muzzle the line of fire must be clear of the ship (blocks). */
    private static final double CLEAR_LINE = 40.0;

    /**
     * Picks the barrel this shot leaves from: the next one in turn whose mount bears on the target
     * and whose line of fire clears the ship. False (no shot, no ammunition used) if none does.
     */
    private boolean layGun(@Nullable LivingEntity living, @Nullable String weapon) {
        if (weapon == null) return true;
        Mount[] mounts = mounts();
        int total = 0;
        for (Mount m : mounts) if (m.weapon().equals(weapon)) total += m.barrels().length;
        if (total == 0) return true;                               // not one of the mounted guns
        int start = nextBarrel.getOrDefault(weapon, 0);
        for (int k = 0; k < total; k++) {
            int n = (start + k) % total, i = 0, b = n;
            for (; i < mounts.length; i++) {
                if (!mounts[i].weapon().equals(weapon)) continue;
                if (b < mounts[i].barrels().length) break;
                b -= mounts[i].barrels().length;
            }
            if (!mountBears(i)) continue;
            Vec3 muzzle = muzzle(i, b, 1f), dir = barrelDirection(i, 1f);
            if (!clearOfHull(muzzle, dir, CLEAR_LINE)) continue;
            nextBarrel.put(weapon, (n + 1) % total);
            setFiringBarrel(weapon, i, b);
            int seat = mounts[i].seat();
            fireSequence = (fireSequence + 1) & 0x3FFFFF;
            this.entityData.set(FIRED[seat], (fireSequence << 9) | (i << 2) | b);
            return true;
        }
        return false;
    }

    /** Point above the middle of the ship that every seat's camera orbits (blocks above the origin). */
    private static final double ORBIT_HEIGHT = 32.0;   // clear above the tower top (~26), so the crosshair isn't on it
    /** How far the camera stands off that point, along the gunner's line of sight. */
    private static final double ORBIT_DISTANCE = 100.0;

    /**
     * Every seat's camera (first person and F5) orbits a point high above the middle of the ship:
     * looking forward it stands behind and above the ship and sees most of it, looking abeam it
     * sees the whole ship broadside. The crosshair's line of sight passes through that point.
     */
    @Override
    public Vec3 getCameraPosition(float partialTicks, Player player, boolean zoom, boolean isFirstPerson) {
        if (zoom) return super.getCameraPosition(partialTicks, player, true, isFirstPerson);
        Vec3 pivot = this.getPosition(partialTicks).add(0, ORBIT_HEIGHT, 0);
        return pivot.subtract(player.getViewVector(partialTicks).scale(ORBIT_DISTANCE));
    }

    @Override
    public double aaShellSpeed(int seat) {
        if (seat != SEAT_HEAVY_AA && seat != SEAT_LIGHT_AA) return 0;
        for (Mount m : mounts()) if (m.seat() == seat) return m.speed();
        return 0;
    }

    /** The 1945 fire control is old: AA mounts wander up to this far off the target (degrees). */
    private static final float AA_ERROR_YAW = 1.6f, AA_ERROR_ELEV = 1.2f;

    @Nullable
    @Override
    protected float[] aimError(int i) {
        Mount m = mounts()[i];
        if (!m.weapon().startsWith("Aa")) return null;
        // a new error every second, the same on the server and every client (game time is synced)
        long slot = this.level().getGameTime() / 20;
        return new float[]{AA_ERROR_YAW * noise(slot, i, 1), AA_ERROR_ELEV * noise(slot, i, 2)};
    }

    private static float noise(long a, int b, int c) {
        long h = a * 0x9E3779B97F4A7C15L + b * 0xC2B2AE3D27D4EB4FL + c * 0x165667B19E3779F9L;
        h ^= h >>> 31;
        h *= 0x94D049BB133111EBL;
        h ^= h >>> 29;
        return ((h & 0xFFFF) / 32767.5f) - 1f;
    }

    @Override
    protected void serverTick() {
    }

    // ── Recoil and muzzle smoke (client) ────────────────────────────────────

    /** Ticks a fired barrel takes to run out again. */
    private static final float RECOIL_TICKS = 20f;

    // ── Kill feed icon (client) ─────────────────────────────────────────────

    private static final ResourceLocation ICON_MAIN = icon("yamato_main");
    private static final ResourceLocation ICON_SECONDARY = icon("yamato_secondary");
    private static final ResourceLocation ICON_AA = icon("yamato_aa");

    /** The weapon of the barrel this client last saw fire (the kill feed shows its gun). */
    private String lastFiredWeapon = "Main";

    private static ResourceLocation icon(String name) {
        return ResourceLocation.fromNamespaceAndPath("warfare_vehicles", "textures/gui/weapon/" + name + ".png");
    }

    /** SBW's kill feed shows a vehicle kill with this icon: the gun that last fired. */
    @Override
    public ResourceLocation getVehicleIcon() {
        if (lastFiredWeapon.startsWith("Aa")) return ICON_AA;
        return lastFiredWeapon.equals("Secondary") ? ICON_SECONDARY : ICON_MAIN;
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (!this.level().isClientSide()) return;
        for (EntityDataAccessor<Integer> fired : FIRED) {
            if (!fired.equals(key)) continue;
            int v = this.entityData.get(fired);
            if (v == 0 || this.tickCount == 0) return;           // 0: its last shot, sent as it comes into view
            int i = (v >> 2) & 0x7F, b = v & 3;
            if (i >= recoil.length || b >= recoil[i].length) return;
            recoil[i][b] = RECOIL_TICKS;
            lastFiredWeapon = mounts()[i].weapon();
            muzzleSmoke(i, b);
            return;
        }
    }

    private void muzzleSmoke(int i, int b) {
        Mount m = mounts()[i];
        Vec3 p = muzzle(i, b, 1f), dir = barrelDirection(i, 1f);
        if (tooFarForEffects(p)) return;
        boolean big = m.weapon().equals("Main") || m.weapon().equals("Secondary");
        Level level = this.level();
        if (big) {
            level.addParticle(ParticleTypes.EXPLOSION, p.x, p.y, p.z, 0, 0, 0);
            int puffs = m.weapon().equals("Main") ? 8 : 4;
            for (int k = 0; k < puffs; k++) {
                double s = 0.15 + 0.6 * this.random.nextDouble();
                level.addParticle(ParticleTypes.CAMPFIRE_COSY_SMOKE, p.x, p.y, p.z,
                        dir.x * s + (this.random.nextDouble() - 0.5) * 0.15, dir.y * s + 0.02,
                        dir.z * s + (this.random.nextDouble() - 0.5) * 0.15);
            }
        } else {
            level.addParticle(ParticleTypes.SMOKE, p.x, p.y, p.z, dir.x * 0.1, dir.y * 0.1, dir.z * 0.1);
        }
    }

    /** Funnel mouth (ship metres: station, height). */
    private static final double FUNNEL_D = 155.8, FUNNEL_H = 30.4;

    /** Smoke from the funnel while the ship is under way, thicker the faster it goes. */
    private void funnelSmoke() {
        double v = Math.sqrt(shipStep.x * shipStep.x + shipStep.z * shipStep.z);
        float f = (float) Math.min(1.0, v / handling().maxAhead());
        if (f < 0.03f || this.isWreck()) return;
        // one long-lived puff every other tick at full speed (each lasts ~15 s): a steady plume
        // without hundreds of large translucent particles to sort and draw
        if (this.random.nextFloat() > f * 0.5f) return;
        Vec3 top = toWorld(this.getTransformFromString("Vehicle", 1f), local(FUNNEL_D, FUNNEL_H, 0));
        if (tooFarForEffects(top)) return;
        double dx = (this.random.nextDouble() - 0.5) * 3.0, dz = (this.random.nextDouble() - 0.5) * 3.0;
        this.level().addAlwaysVisibleParticle(ParticleTypes.CAMPFIRE_COSY_SMOKE, true, top.x + dx, top.y, top.z + dz,
                -shipStep.x * 0.3, 0.07 + 0.05 * f, -shipStep.z * 0.3);
    }

    /** Smoke further than this from the camera (blocks) isn't spawned. */
    private static final double EFFECTS_RANGE = 256.0;

    private static boolean tooFarForEffects(Vec3 p) {
        net.minecraft.client.Camera cam = net.minecraft.client.Minecraft.getInstance().gameRenderer.getMainCamera();
        return cam.getPosition().distanceToSqr(p) > EFFECTS_RANGE * EFFECTS_RANGE;
    }

    @Override
    protected void clientTick() {
        funnelSmoke();
        for (float[] r : recoil) {
            for (int b = 0; b < r.length; b++) if (r[b] > 0) r[b] -= 1f;
        }
    }

    /** How far barrel ``b`` of mount ``i`` is run in (1 just fired, 0 run out). */
    public float getRecoil(int i, int b, float pt) {
        float r = recoil[i][b];
        if (r <= 0) return 0f;
        float t = 1f - (r - pt) / RECOIL_TICKS;                    // 0 at the shot .. 1 run out
        return t < 0.1f ? 1f : Mth.clamp(1f - (t - 0.1f) / 0.9f, 0f, 1f);
    }
}
