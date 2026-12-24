package com.warfarevehicles.client.animation;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;

/**
 * Client-side triggers for the RAH-66's moving systems. Everything is derived from data every
 * client already has (seats, selected weapon, position), so all players see the same thing,
 * including players who arrive later.
 *
 * <ul>
 *   <li>{@code animation.gun.stow}: stowed (aft and up into its fairing) while cloaked.</li>
 *   <li>{@code animation.bays.open}: open while the pilot has the Hellfire (AGM) selected
 *       and the gear is up, closed again while the bay reloads.</li>
 *   <li>{@code animation.gear.retract}: up above {@value RAH66Entity#GEAR_UP_HEIGHT} m, down again below
 *       {@value RAH66Entity#GEAR_DOWN_HEIGHT} m.</li>
 *   <li>{@code animation.canopy_front.open} / {@code animation.canopy_rear.open}: both hoods stand
 *       open once the helicopter has landed (on the ground and still for a second); otherwise, on the
 *       ground, the hood over a seat opens for a moment when someone gets in or out of it.</li>
 * </ul>
 */
public class RAH66AnimationInstance extends StateAnimationInstance {

    public static final String GUN_STOW = "animation.gun.stow";
    public static final String BAYS_OPEN = "animation.bays.open";
    public static final String GEAR_RETRACT = "animation.gear.retract";
    public static final String CANOPY_FRONT = "animation.canopy_front.open";
    public static final String CANOPY_REAR = "animation.canopy_rear.open";

    private static final int CANOPY_OPEN_TICKS = 50;
    /** Landed = on the ground and still for a second: both canopies open (the engine shuts down too). */
    private static final double PARKED_HEIGHT = 0.5;
    private static final double PARKED_SPEED = 0.05;
    /** Getting in or out only opens a hood near the ground (not when switching seats in flight). */
    private static final double BOARDING_HEIGHT = 1.5;
    private static final int PILOT = 0;
    private static final int GUNNER = 1;

    private final VehicleEntity vehicle;
    private int lastTick = Integer.MIN_VALUE;
    private boolean initialised;
    private final Entity[] seated = new Entity[2];
    private final int[] canopyTimer = new int[2];
    private int stillTicks;
    /** The crew's controls: cyclic sideways and fore-aft, collective, pedals (-1..1, collective 0..1); before and now. */
    private final float[] controlsO = new float[4], controls = new float[4];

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

        updateControls();

        String weapon = pilot == null ? null : vehicle.getGunName(PILOT, vehicle.getWeaponIndex(PILOT));
        RAH66Entity rah66 = (RAH66Entity) vehicle;
        boolean gearUp = rah66.isGearUp();
        setState(BAYS_OPEN, gearUp && RAH66Entity.HELLFIRE_WEAPON.equals(weapon) && !rah66.hellfiresReloading(), instant);

        double height = rah66.getHeightAboveGround();
        setState(GEAR_RETRACT, gearUp, instant);

        boolean still = height < PARKED_HEIGHT && vehicle.getDeltaMovement().horizontalDistance() < PARKED_SPEED;
        stillTicks = still ? stillTicks + 1 : 0;
        // the hoods only open once it has really landed (not merely with the gear lowered)
        boolean parked = still && rah66.isLanded() && (instant || stillTicks > RAH66Entity.LANDED_TICKS);
        boolean onGround = height < BOARDING_HEIGHT && rah66.onGround();
        updateCanopy(PILOT, pilot, CANOPY_FRONT, parked, onGround, instant);
        updateCanopy(GUNNER, gunner, CANOPY_REAR, parked, onGround, instant);
    }

    private void updateControls() {
        System.arraycopy(controls, 0, controlsO, 0, controls.length);
        boolean flown = occupant(PILOT) != null;
        float[] target = {
                flown ? Mth.clamp(vehicle.getMouseMoveSpeedX() * 0.25f, -1f, 1f) : 0f,
                flown ? Mth.clamp(vehicle.getMouseMoveSpeedY() * 0.25f, -1f, 1f) : 0f,
                Mth.clamp(vehicle.getPower() / 0.12f, 0f, 1f),
                flown ? (vehicle.leftInputDown() ? 1f : 0f) - (vehicle.rightInputDown() ? 1f : 0f) : 0f};
        for (int i = 0; i < controls.length; i++) controls[i] += (target[i] - controls[i]) * 0.35f;
    }

    /** Position of control ``i`` (0 cyclic sideways, 1 cyclic fore-aft, 2 collective, 3 pedals). */
    public float control(int i, float partialTick) {
        return Mth.lerp(partialTick, controlsO[i], controls[i]);
    }

    private void updateCanopy(int seat, Entity occupant, String clip, boolean parked, boolean onGround, boolean instant) {
        if (!instant && onGround && occupant != seated[seat]) {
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

    /** How far the XM301 is stowed (0 = deployed, 1 = stowed). */
    public float gunStowed() {
        return progress(GUN_STOW);
    }
}
