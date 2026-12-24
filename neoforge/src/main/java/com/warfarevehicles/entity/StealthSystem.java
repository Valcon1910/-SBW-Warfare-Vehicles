package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/**
 * The cloak of a {@link Stealthy} vehicle (RAH-66, Zumwalt). It works by itself while the vehicle
 * is crewed: {@value #AFTER_DAMAGE} ticks after the last hit, or {@value #AFTER_FIRING} after the last
 * shot of the RAH-66 (the Zumwalt fires without losing its cloak), the vehicle vanishes from sight, radar and seekers. Badly damaged, the cloak glitches:
 * for a moment, more and more often, the vehicle flickers into view and onto radars.
 *
 * <p>Uncloaked, the airframe's shape still fools seekers: they only find it from close by and keep
 * dropping it, and half the missiles homing on it are led astray.
 */
public final class StealthSystem {

    /** Quiet time after firing and after being hit before it (re)cloaks. */
    public static final int AFTER_FIRING = 200;       // 10 s
    public static final int AFTER_DAMAGE = 580;       // 29 s
    /** Below this fraction of its health the cloak starts to glitch. */
    private static final float GLITCH_HEALTH = 0.4f;
    /** Longest and shortest mean time between glitches (just under GLITCH_HEALTH, about to be destroyed). */
    private static final float GLITCH_RARE = 240f, GLITCH_OFTEN = 30f;

    /** Uncloaked: seekers find it within this fraction of their range ... */
    public static final double PASSIVE_TRACK_MULTIPLIER = 0.5;
    /** ... lose it for SLIP_TICKS out of every SLIP_PERIOD ... */
    private static final int SLIP_PERIOD = 60, SLIP_TICKS = 8;
    /** ... and a missile coming within DECEIVE_RANGE is led astray with this chance (tried once per missile). */
    private static final float DECEIVE_CHANCE = 0.5f;
    private static final double DECEIVE_RANGE = 120;

    /** Client: ticks the cloak takes to fade in or out. */
    private static final float FADE_TICKS = 30f;

    private static final int CLOAKED = 1, GLITCHING = 2, OFF = 4;

    private final VehicleEntity vehicle;
    private final EntityDataAccessor<Integer> stateData;      // CLOAKED | GLITCHING | OFF
    private final EntityDataAccessor<Integer> secondsData;    // until it cloaks
    private final double shakeRange;

    private int wait;                       // ticks until it may cloak
    private int glitchTicks;
    private final Set<UUID> judged = new HashSet<>();

    private float fade, fadeO;              // client: 0 = seen as usual, 1 = cloaked
    private boolean fadeKnown;

    StealthSystem(VehicleEntity vehicle, EntityDataAccessor<Integer> stateData, EntityDataAccessor<Integer> secondsData,
                  double shakeRange) {
        this.vehicle = vehicle;
        this.stateData = stateData;
        this.secondsData = secondsData;
        this.shakeRange = shakeRange;
    }

    // ── State ───────────────────────────────────────────────────────────────

    private boolean state(int bit) {
        return (vehicle.getEntityData().get(stateData) & bit) != 0;
    }

    private void setState(int bit, boolean on) {
        int now = vehicle.getEntityData().get(stateData);
        vehicle.getEntityData().set(stateData, on ? now | bit : now & ~bit);
    }

    public boolean cloaked() {
        return state(CLOAKED);
    }

    /** The damaged cloak is failing right now: seen on radar and, flickering, by eye. */
    public boolean glitching() {
        return state(GLITCHING);
    }

    /** Switched off by the crew. */
    public boolean switchedOff() {
        return state(OFF);
    }

    public int secondsToCloak() {
        return vehicle.getEntityData().get(secondsData);
    }

    /** 0 with a sound cloak, up to 1 when nearly destroyed. */
    public float damage() {
        float health = vehicle.getHealth() / Math.max(1f, vehicle.getMaxHealth());
        return Mth.clamp(1f - health / GLITCH_HEALTH, 0f, 1f);
    }

    /** Uncloaked, seekers keep losing it for a moment (the same moment on server and clients). */
    public boolean slipsLock() {
        return !cloaked() && !vehicle.isWreck()
                && Math.floorMod(vehicle.level().getGameTime() + vehicle.getId() * 17L, SLIP_PERIOD) < SLIP_TICKS;
    }

    // ── Events ──────────────────────────────────────────────────────────────

    /** It gave itself away by firing: the cloak drops at once. */
    void fired() {
        if (vehicle.level().isClientSide()) return;
        wait = Math.max(wait, AFTER_FIRING);
        uncloak();
    }

    /** It was hit (not the slow burning-out of a wreck to be, which must not keep it uncloaked). */
    void damaged() {
        if (vehicle.level().isClientSide()) return;
        wait = AFTER_DAMAGE;
        uncloak();
    }

    void toggle() {
        if (vehicle.level().isClientSide()) return;
        setState(OFF, !switchedOff());
        if (switchedOff()) uncloak();
    }

    private void uncloak() {
        glitchTicks = 0;
        setState(CLOAKED | GLITCHING, false);
    }

    /** Once a tick, on both sides. */
    void tick() {
        if (vehicle.level().isClientSide()) {
            fadeO = fade;
            float target = cloaked() ? 1f : 0f;
            fade = fadeKnown ? Mth.approach(fade, target, 1f / FADE_TICKS) : target;     // no fade when it comes into range
            fadeKnown = true;
            return;
        }
        if (wait > 0) wait--;
        int seconds = (wait + 19) / 20;
        if (seconds != secondsToCloak()) vehicle.getEntityData().set(secondsData, seconds);

        boolean on = wait == 0 && !switchedOff() && !vehicle.isWreck() && vehicle.isVehicle();
        if (!on && cloaked()) uncloak();
        if (on && !cloaked()) {
            setState(CLOAKED, true);
            Stealthy.shakeOffMissiles(vehicle, shakeRange);
        }
        if (cloaked()) {
            tickGlitch();
            if (!glitching() && vehicle.tickCount % 5 == 0) Stealthy.shakeOffMissiles(vehicle, shakeRange);
        } else if (vehicle.tickCount % 3 == 0) {
            deceiveMissiles();
        }
    }

    private void tickGlitch() {
        if (glitchTicks > 0) {
            if (--glitchTicks == 0) setState(GLITCHING, false);
            return;
        }
        float damage = damage();
        if (damage <= 0) return;
        if (vehicle.getRandom().nextFloat() < 1f / Mth.lerp(damage, GLITCH_RARE, GLITCH_OFTEN)) {
            glitchTicks = 10 + vehicle.getRandom().nextInt(10 + (int) (25 * damage));
            setState(GLITCHING, true);
        }
    }

    /** Seen by a missile's seeker, the faceted hull throws the echo beside itself: the missile chases that. */
    private void deceiveMissiles() {
        if (vehicle.isWreck()) return;
        if (judged.size() > 64) judged.clear();
        String me = vehicle.getStringUUID();
        for (MissileProjectile missile : vehicle.level().getEntitiesOfClass(MissileProjectile.class,
                vehicle.getBoundingBox().inflate(DECEIVE_RANGE), m -> me.equals(m.getTargetUUID()))) {
            if (!judged.add(missile.getUUID()) || vehicle.getRandom().nextFloat() >= DECEIVE_CHANCE) continue;
            double side = vehicle.getBoundingBox().getXsize() / 2 + 12 + vehicle.getRandom().nextInt(12);
            double angle = vehicle.getRandom().nextDouble() * Math.PI * 2;
            Vec3 ghost = vehicle.getBoundingBox().getCenter()
                    .add(Math.cos(angle) * side, vehicle.getRandom().nextInt(10), Math.sin(angle) * side);
            Stealthy.sendAway(missile, ghost.subtract(missile.position()).normalize());
        }
    }

    // ── Client ──────────────────────────────────────────────────────────────

    /** How far the vehicle has faded: 0 = seen as usual, 1 = gone. */
    public float fade(float partialTick) {
        return Mth.lerp(partialTick, fadeO, fade);
    }

    // ── Saving ──────────────────────────────────────────────────────────────

    void save(CompoundTag tag) {
        tag.putInt("CloakWait", wait);
        tag.putBoolean("CloakOff", switchedOff());
    }

    void load(CompoundTag tag) {
        wait = tag.getInt("CloakWait");
        setState(OFF, tag.getBoolean("CloakOff"));
    }
}
