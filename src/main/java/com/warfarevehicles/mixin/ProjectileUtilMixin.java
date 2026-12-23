package com.warfarevehicles.mixin;

import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/**
 * A warship's bounding box spans the whole ship and is mostly air, so any crosshair or arrow ray
 * starting on deck or beside the hull would "hit" the ship at once and nothing else could be
 * looked at. Vanilla's entity ray test gets an empty box for ships; clicks and SBW's shots are
 * tested against the hull boxes themselves (WarshipPicking, SBW's OBBs).
 */
@Mixin(value = ProjectileUtil.class, remap = false)
public abstract class ProjectileUtilMixin {

    @Redirect(method = "getEntityHitResult*", require = 0,
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/Entity;getBoundingBox()Lnet/minecraft/world/phys/AABB;"))
    private static AABB warfare_vehicles$shipBox(Entity e) {
        return e instanceof WarshipEntity ? new AABB(e.position(), e.position()) : e.getBoundingBox();
    }

    /** The same in the released game, whose method names differ from the development ones. */
    @Redirect(method = {"m_37287_", "m_150175_"}, require = 0,
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/Entity;m_20191_()Lnet/minecraft/world/phys/AABB;"))
    private static AABB warfare_vehicles$srgBox(Entity e) {
        return e instanceof WarshipEntity ? new AABB(e.position(), e.position()) : e.getBoundingBox();
    }
}
