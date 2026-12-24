package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.tools.EntityFindUtil;
import com.warfarevehicles.init.ModEntities;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * USS Independence with the strike module: none of the normal ship's guns or its SeaRAM, only
 * weapons for land and sea targets.
 * <ul>
 *   <li>eight Naval Strike Missiles in canisters ahead of the bridge and 24 vertically launched
 *       Hellfires on the forecastle, fired by the helm at the crosshair or at a locked target;</li>
 *   <li>two 30 mm Mk 46 mounts on the hangar roof.</li>
 * </ul>
 * Decoys are all it has against incoming missiles.
 */
public class IndependenceStrikeEntity extends LittoralCombatShip {

    public static final int SEAT_MK46_LEFT = 1, SEAT_MK46_RIGHT = 2, SEAT_SPAWNER = 3, SEAT_AUTOMOUNT = 4;

    public static final String WEAPON_NSM = "Nsm";
    public static final String WEAPON_HELLFIRE = "Hellfire";

    /** Positions from build_independence.py (metres). */
    private static final double[] ONE_BARREL = {0.0};
    public static final Mount[] MOUNTS = {
            new Mount("Mk46Left", SEAT_MK46_LEFT, 75.4, 19.35, 6.2, 0.7, 0.8, 3.3, ONE_BARREL, 10f, 8f, 0f, 180f, -20f, 70f, 0, 0, -1, "move_mk46L", "move_mk46BarrelL"),
            new Mount("Mk46Right", SEAT_MK46_RIGHT, 75.4, 19.35, -6.2, 0.7, 0.8, 3.3, ONE_BARREL, 10f, 8f, 0f, 180f, -20f, 70f, 0, 0, -1, "move_mk46R", "move_mk46BarrelR"),
    };
    /** Stands for the missile launchers among the mounts in onGunLaid. */
    private static final int MISSILE = 7;

    public IndependenceStrikeEntity(EntityType<?> type, Level level) {
        super(type, level);
    }

    public IndependenceStrikeEntity(Level level, double x, double y, double z) {
        this(ModEntities.INDEPENDENCE_STRIKE.get(), level);
        this.setPos(x, y, z);
    }

    @Override
    public Mount[] mounts() {
        return MOUNTS;
    }

    /** The helm and the two 30 mm gunners. */
    @Override
    protected int aimingSeats() {
        return 3;
    }

    @Override
    public int spawnerSeat() {
        return SEAT_SPAWNER;
    }

    @Override
    public int autoMountSeat() {
        return SEAT_AUTOMOUNT;
    }

    @Override
    protected boolean isMissile(int i) {
        return i == MISSILE;
    }

    @Override
    protected float blast(int i) {
        return 0.2f;
    }

    // ── The Hellfire module's lids ──────────────────────────────────────────

    private static final float LID_TICKS = 20f;
    private float lids, lidsO;

    /** The lids stand open while the helm has the Hellfires selected. */
    @Override
    public void tick() {
        lidsO = lids;
        boolean open = this.getNthEntity(SEAT_DRIVER) != null && WEAPON_HELLFIRE.equals(this.getGunName(SEAT_DRIVER)) && !this.isWreck();
        lids = Mth.approach(lids, open ? 1f : 0f, 1f / LID_TICKS);
        super.tick();
    }

    /** How far the lids are open (0 .. 1), for rendering. */
    public float getLids(float pt) {
        return Mth.lerp(pt, lidsO, lids);
    }

    // ── Missiles ────────────────────────────────────────────────────────────

    private static boolean isHelmMissile(@Nullable String weapon) {
        return WEAPON_NSM.equals(weapon) || WEAPON_HELLFIRE.equals(weapon);
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable Vec3 targetPos) {
        super.vehicleShoot(living, weaponName, crosshair(weaponName, null, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, String weaponName, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        super.vehicleShoot(living, weaponName, uuid, crosshair(weaponName, uuid, targetPos));
    }

    @Override
    public void vehicleShoot(@Nullable LivingEntity living, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        String weaponName = living == null ? null : this.getGunName(this.getSeatIndex(living));
        super.vehicleShoot(living, uuid, crosshair(weaponName, uuid, targetPos));
    }

    /** The NSM canisters (metres): the port and starboard launchers' stations, then per canister the
     * offset from it and the height and half-breadth of its muzzle. */
    private static final double[] NSM_STATION = {36.2, 39.9};
    private static final double[][] NSM_TUBE = {{-0.46, 13.31, 2.23}, {0.46, 13.31, 2.23}, {-0.46, 14.18, 1.92}, {0.46, 14.18, 1.92}};
    private int nsmTube;
    private boolean nsmToStarboard;

    /** Each NSM leaves from the launcher that faces its target's side. */
    @Override
    public Vec3 getShootPos(String weaponName, float pt) {
        if (!WEAPON_NSM.equals(weaponName)) return super.getShootPos(weaponName, pt);
        double[] tube = NSM_TUBE[nsmTube];
        return toWorld(this.getTransformFromString("Vehicle", pt),
                local(NSM_STATION[nsmToStarboard ? 1 : 0] + tube[0], tube[1], nsmToStarboard ? -tube[2] : tube[2]));
    }

    private void pickCanister(Vec3 target) {
        nsmTube = (nsmTube + 1) % NSM_TUBE.length;
        double yaw = Math.toRadians(this.getYRot());
        nsmToStarboard = (target.x - this.getX()) * Math.cos(yaw) + (target.z - this.getZ()) * Math.sin(yaw) < 0;
    }

    /** Fired without a lock, the missiles fly to the point under the helm's crosshair. */
    @Nullable
    private Vec3 crosshair(@Nullable String weapon, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (uuid != null || !isHelmMissile(weapon)) return targetPos;
        Vec3 aim = aimPoint(SEAT_DRIVER);
        return aim != null ? aim : targetPos;
    }

    /** The missiles are for targets on land or afloat: never at an aircraft or the open sky. */
    @Override
    protected boolean refuse(@Nullable LivingEntity living, @Nullable String weapon, @Nullable UUID uuid, @Nullable Vec3 targetPos) {
        if (!isHelmMissile(weapon)) return false;
        if (WEAPON_HELLFIRE.equals(weapon) && lids < 0.9f) return true;            // still opening
        Entity target = uuid == null ? null
                : this.level() instanceof ServerLevel sl ? sl.getEntity(uuid) : EntityFindUtil.findEntity(this.level(), uuid.toString());
        if (target != null ? target instanceof WarshipEntity || onSurface(target.position())
                : targetPos != null && (onSurface(targetPos) || onShip(targetPos))) {
            if (WEAPON_NSM.equals(weapon)) pickCanister(target != null ? target.position() : targetPos);
            onGunLaid(MISSILE, 0);
            return false;
        }
        if (living instanceof Player p) p.displayClientMessage(Component.translatable("tips.warfare_vehicles.surface_target"), true);
        return true;
    }

    /** Ground or water lies within this many blocks under a surface target. */
    private static final double SURFACE_REACH = 5;

    private boolean onSurface(Vec3 p) {
        return !this.level().getFluidState(BlockPos.containing(p)).isEmpty()
                || this.level().clip(new ClipContext(p.add(0, 0.5, 0), p.add(0, -SURFACE_REACH, 0),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, this)).getType() != HitResult.Type.MISS;
    }

    /** The crosshair rests on another ship's hull or upperworks. */
    private boolean onShip(Vec3 p) {
        for (WarshipEntity ship : WarshipCollision.ships(this.level())) {
            if (ship != this && ship.distanceToHull(p) < 3) return true;
        }
        return false;
    }
}
