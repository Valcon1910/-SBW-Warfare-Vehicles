package com.warfarevehicles.client.animation;

import com.atsuishio.superbwarfare.client.animation.entity.VehicleAnimationContext;
import com.atsuishio.superbwarfare.client.animation.entity.VehicleAnimationInstance;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v1.common.animation.BedrockAnimation;
import com.maydaymemory.mae.basic.DummyPose;
import com.maydaymemory.mae.basic.Pose;
import com.maydaymemory.mae.control.runner.AnimationContext;
import com.maydaymemory.mae.control.runner.AnimationRunner;
import com.maydaymemory.mae.control.runner.PauseState;
import com.maydaymemory.mae.control.runner.PlayingState;
import net.minecraft.resources.ResourceLocation;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * SBW vehicle animation instance with "state" clips on top of SBW's own weapon animations.
 *
 * <p>A state clip describes one moving system going from its rest pose into a state (gear up,
 * bays open...). It is played forward to enter the state and backward to leave it, starting
 * from wherever it is, so reversing halfway never jumps. {@link #setState(String, boolean, boolean)}
 * with {@code instant} places it straight at either end, for vehicles that come into view
 * with a system already moved. SBW's own clips ({@code animation.<weapon>.idle/.fire}) keep
 * working as before; the state poses are blended on top of them.
 */
public class StateAnimationInstance extends VehicleAnimationInstance<VehicleEntity> {

    private final Map<String, Channel> channels = new LinkedHashMap<>();

    public StateAnimationInstance(VehicleEntity entity, ResourceLocation location) {
        super(entity, location);
    }

    private static final class Channel {
        final AnimationRunner runner;
        final AnimationContext context;
        boolean target;

        Channel(BedrockAnimation animation) {
            this.context = new AnimationContext(animation.getSpecifiedEndTimeS());
            this.runner = new AnimationRunner(animation, context);
            this.context.setState(new PauseState());
        }

        float progress() {
            long max = context.getMaxProgress();
            return max <= 0 ? (target ? 1f : 0f) : (float) context.getProgress() / max;
        }
    }

    private Channel channel(String clip) {
        return channels.computeIfAbsent(clip, name -> {
            BedrockAnimation animation = getContext().getAnimations().get(name);
            return animation == null ? null : new Channel(animation);
        });
    }

    /** Moves the system driven by {@code clip} into ({@code active}) or out of its state. */
    public void setState(String clip, boolean active, boolean instant) {
        Channel ch = channel(clip);
        if (ch == null) return;
        if (instant) {
            ch.target = active;
            ch.context.setProgress(active ? ch.context.getMaxProgress() : 0L);
            ch.context.setState(new PauseState());
            return;
        }
        if (ch.target == active) return;
        ch.target = active;
        PlayingState playing = new PlayingState(System::nanoTime, PauseState::new);
        playing.setSpeed(active ? 1f : -1f);
        ch.context.setState(playing);
    }

    /** 0 = rest pose, 1 = fully in the state. */
    public float progress(String clip) {
        Channel ch = channels.get(clip);
        return ch == null ? 0f : ch.progress();
    }

    @Override
    public void tick() {
        super.tick();
        for (Channel ch : channels.values()) {
            if (ch != null) ch.runner.tick();
        }
    }

    @Override
    public Pose getPose() {
        Pose result = super.getPose();
        for (Channel ch : channels.values()) {
            if (ch == null || ch.context.getProgress() == 0L) continue;
            Pose pose = ch.runner.evaluate();
            if (pose == DummyPose.INSTANCE) continue;
            result = result == DummyPose.INSTANCE ? pose : VehicleAnimationContext.Companion.getBLENDER().blend(result, pose);
        }
        return result;
    }
}
