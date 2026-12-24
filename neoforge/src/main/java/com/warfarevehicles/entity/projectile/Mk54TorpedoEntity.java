package com.warfarevehicles.entity.projectile;

import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import com.warfarevehicles.client.fx.WeaponFx;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Mk 54 lightweight torpedo, dropped by a VL-ASROC. It comes down under a parachute that it sheds
 * as it enters the water, then circles down and up again listening for a boat. Slower and
 * shorter-legged than the Mk 48, but it turns tighter.
 */
public class Mk54TorpedoEntity extends Mk48TorpedoEntity {

    private static final Run MK54 = new Run(0.55, 0.78, 6.0, 48, 700);
    /** Speed it sinks at under its parachute, and what the parachute leaves of its sideways speed each tick. */
    private static final double CHUTE_FALL = 0.55, CHUTE_KEEP = 0.92;
    /** The search spirals down to this far under the surface (blocks), or to just above the bottom. */
    private static final double SEARCH_DEPTH = 125;

    private boolean climbing;

    public Mk54TorpedoEntity(EntityType<? extends Mk54TorpedoEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Run run() {
        return MK54;
    }

    @Override
    protected void fly() {
        if (this.isInWater()) {
            super.fly();
            return;
        }
        Vec3 v = this.getDeltaMovement();
        this.setDeltaMovement(v.x * CHUTE_KEEP, Mth.lerp(0.12, v.y, -CHUTE_FALL), v.z * CHUTE_KEEP);
    }

    @Override
    protected double searchDepth(Vec3 pos, @Nullable Vec3 aim) {
        if (climbing) climbing = Double.isNaN(surfaceY) || pos.y < surfaceY - 6;
        else climbing = pos.y < floorBelow(pos) + 5 || !Double.isNaN(surfaceY) && pos.y < surfaceY - SEARCH_DEPTH;
        return pos.y + (climbing ? 10 : -10);
    }

    @Override
    protected void flightEffects() {
        if (this.tickCount <= 2 && !this.isInWater()) WeaponFx.airframeOpens(this);
        super.flightEffects();
    }

    @Override
    public BakedModelInstance getModelInstance() {
        BakedModelInstance model = super.getModelInstance();
        if (model != null) show("chute", !this.isInWater());
        return model;
    }
}
