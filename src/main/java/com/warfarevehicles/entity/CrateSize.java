package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.block.ContainerBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import org.jetbrains.annotations.Nullable;

/**
 * Free space a vehicle crate needs before it can unpack: {@code width} across, {@code length}
 * along the crate's facing (the way the vehicle will point) and {@code height} up, with the
 * crate itself at the bottom centre.
 */
public record CrateSize(int width, int length, int height) {

    public static final CrateSize RAH66 = new CrateSize(5, 10, 3);

    @Nullable
    public static CrateSize forType(String entityType) {
        return "warfare_vehicles:rah_66".equals(entityType) ? RAH66 : null;
    }

    public String label() {
        return width + " x " + length + " x " + height;
    }

    public boolean hasRoom(Level level, BlockPos crate) {
        BlockState crateState = level.getBlockState(crate);
        Direction forward = crateState.hasProperty(ContainerBlock.FACING)
                ? crateState.getValue(ContainerBlock.FACING) : Direction.NORTH;
        Direction side = forward.getClockWise();
        int halfW = width / 2;
        int back = (length - 1) / 2, front = length - 1 - back;
        for (int a = -back; a <= front; a++) {
            for (int s = -halfW; s <= width - 1 - halfW; s++) {
                for (int y = 0; y < height; y++) {
                    if (a == 0 && s == 0 && y == 0) continue;
                    BlockPos p = crate.relative(forward, a).relative(side, s).above(y);
                    BlockState state = level.getBlockState(p);
                    if (state.canOcclude() && !state.is(Blocks.SNOW)) return false;
                }
            }
        }
        return true;
    }
}
