package com.warfarevehicles.mixin;

import com.google.common.collect.ImmutableList;
import com.warfarevehicles.entity.ZumwaltCollision;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.level.EntityGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;

import java.util.List;
import java.util.function.Predicate;

/**
 * Adds the Zumwalt's hull to the entity collision shapes every movement asks for (vanilla's and
 * SBW's vehicle physics both use this), so the ship is solid like blocks. Level doesn't override
 * EntityGetter's default, so this does: vanilla's default body, plus the hulls.
 */
@Mixin(Level.class)
public abstract class LevelEntityCollisionMixin implements EntityGetter {

    @Override
    public List<VoxelShape> getEntityCollisions(@Nullable Entity entity, AABB box) {
        List<VoxelShape> shapes;
        if (box.getSize() < 1.0E-7) {
            shapes = List.of();
        } else {
            Predicate<Entity> predicate = entity == null ? EntitySelector.CAN_BE_COLLIDED_WITH
                    : EntitySelector.NO_SPECTATORS.and(entity::canCollideWith);
            List<Entity> list = this.getEntities(entity, box.inflate(1.0E-7), predicate);
            if (list.isEmpty()) {
                shapes = List.of();
            } else {
                ImmutableList.Builder<VoxelShape> builder = ImmutableList.builderWithExpectedSize(list.size());
                for (Entity e : list) builder.add(Shapes.create(e.getBoundingBox()));
                shapes = builder.build();
            }
        }
        return ZumwaltCollision.withHulls((Level) (Object) this, entity, box, shapes);
    }
}
