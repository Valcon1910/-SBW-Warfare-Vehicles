package com.warfarevehicles.client.animation;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Client-side triggers for the RAH-66's moving systems. Everything is derived from data every
 * client already has (seats, selected weapon, position), so all players see the same thing,
 * including players who arrive later.
 *
 * <ul>
 *   <li>{@code animation.gun.stow}: stowed (aft and up into its fairing) while Stealth Mode is on.</li>
 *   <li>{@code animation.bays.open}: open while the pilot has a bay weapon selected
 *       (anything but Stealth Mode).</li>
 *   <li>{@code animation.gear.retract}: up above {@value #GEAR_UP_HEIGHT} m, down again below
 *       {@value #GEAR_DOWN_HEIGHT} m.</li>
 *   <li>{@code animation.canopy_front.open} / {@code animation.canopy_rear.open}: both hoods stand
 *       open once the helicopter has landed (on the ground and still for a second); otherwise the
 *       hood over a seat opens for a moment when someone gets in or out of it.</li>
 * </ul>
 */
public class RAH66AnimationInstance extends StateAnimationInstance {

    public static final String GUN_STOW = "animation.gun.stow";
    public static final String BAYS_OPEN = "animation.bays.open";
    public static final String GEAR_RETRACT = "animation.gear.retract";
    public static final String CANOPY_FRONT = "animation.canopy_front.open";
    public static final String CANOPY_REAR = "animation.canopy_rear.open";

    static final double GEAR_UP_HEIGHT = 6.0;
    static final double GEAR_DOWN_HEIGHT = 4.5;
    private static final int CANOPY_OPEN_TICKS = 50;
    /** Landed = on the ground and still for a second: both canopies open (the engine shuts down too). */
    private static final double PARKED_HEIGHT = 0.5;
    private static final double PARKED_SPEED = 0.05;
    private static final int PILOT = 0;
    private static final int GUNNER = 1;

    private final VehicleEntity vehicle;
    private int lastTick = Integer.MIN_VALUE;
    private boolean initialised;
    private boolean gearUp;
    private final Entity[] seated = new Entity[2];
    private final int[] canopyTimer = new int[2];
    private int stillTicks;

    public RAH66AnimationInstance(VehicleEntity vehicle, ResourceLocation location) {
        super(vehicle, location);
        this.vehicle = vehicle;
    }

    @Override
    public void tick() {
        if (vehicle.tickCount != lastTick) {
            lastTick = vehicle.tickCount;
            updateStates();
        }
        super.tick();
    }

    private void updateStates() {
        boolean instant = !initialised;
        initialised = true;

        Entity pilot = occupant(PILOT);
        Entity gunner = occupant(GUNNER);

        setState(GUN_STOW, vehicle instanceof RAH66Entity rah66 && rah66.isStealthActive(), instant);

        String weapon = pilot == null ? null : vehicle.getGunName(PILOT, vehicle.getWeaponIndex(PILOT));
        setState(BAYS_OPEN, weapon != null && !RAH66Entity.STEALTH_WEAPON.equals(weapon), instant);

        double height = heightAboveGround();
        if (height < GEAR_DOWN_HEIGHT) gearUp = false;
        else if (height > GEAR_UP_HEIGHT) gearUp = true;
        setState(GEAR_RETRACT, gearUp, instant);

        boolean still = height < PARKED_HEIGHT && vehicle.getDeltaMovement().horizontalDistance() < PARKED_SPEED;
        stillTicks = still ? stillTicks + 1 : 0;
        boolean parked = still && (instant || stillTicks > RAH66Entity.LANDED_TICKS);
        updateCanopy(PILOT, pilot, CANOPY_FRONT, parked, instant);
        updateCanopy(GUNNER, gunner, CANOPY_REAR, parked, instant);
    }

    private void updateCanopy(int seat, Entity occupant, String clip, boolean parked, boolean instant) {
        if (!instant && occupant != seated[seat]) {
            canopyTimer[seat] = CANOPY_OPEN_TICKS;        // someone got in or out
        }
        seated[seat] = occupant;
        if (canopyTimer[seat] > 0) canopyTimer[seat]--;
        setState(clip, parked || canopyTimer[seat] > 0, instant);
    }

    private Entity occupant(int seat) {
        for (Entity passenger : vehicle.getPassengers()) {
            if (vehicle.getSeatIndex(passenger) == seat) return passenger;
        }
        return null;
    }

    private double heightAboveGround() {
        Vec3 from = vehicle.position();
        Vec3 to = from.add(0, -(GEAR_UP_HEIGHT + 1), 0);
        var hit = vehicle.level().clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, vehicle));
        return hit.getType() == HitResult.Type.MISS ? GEAR_UP_HEIGHT + 1 : from.y - hit.getLocation().y;
    }

    /** How far the XM301 is stowed (0 = deployed, 1 = stowed). */
    public float gunStowed() {
        return progress(GUN_STOW);
    }
}
