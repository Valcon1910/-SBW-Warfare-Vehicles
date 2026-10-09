package com.warfarevehicles.entity.projectile;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BakedModelInstance;
import net.minecraft.resources.ResourceLocation;
import com.atsuishio.superbwarfare.entity.projectile.BasicGeoProjectileEntity;
import com.atsuishio.superbwarfare.entity.projectile.MissileProjectile;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;

/**
 * RIM-174 Standard Extended Range Active Missile (ERAM / SM-6)
 * Long-range surface-to-air missile for area air defence.
 */
public class Rim174MissileEntity extends MissileProjectile implements BasicGeoProjectileEntity {

    public Rim174MissileEntity(EntityType<? extends Rim174MissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Item getDefaultItem() {
        return Items.IRON_INGOT;
    }

    @Override
    public void onHitEntity(EntityHitResult result) {
        super.onHitEntity(result);
    }

    @Override
    public void onHitBlock(BlockHitResult result) {
        super.onHitBlock(result);
    }

    @Override
    public void tick() {
        super.tick();
    }

    @Override
    public SoundEvent getSound() {
        return SoundEvents.FIREWORK_ROCKET_LAUNCH;
    }

    @Override
    public float getVolume() {
        return 2.0f;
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
