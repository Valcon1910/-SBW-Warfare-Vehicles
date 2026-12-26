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

    /** The jet ski drawn at 1.5x: about 4.6 x 1.5 blocks, 1.6 tall. */
    public static final CrateSize JETSKI = new CrateSize(3, 5, 2);
    public static final CrateSize RAH66 = new CrateSize(5, 10, 4);
    /** 190 m x 24.6 m hull, tower and mast 20 blocks above the waterline (1.5 m per block). */
    public static final CrateSize ZUMWALT = new CrateSize(17, 128, 20);
    /** 263 m x 38.9 m hull, topmast 42 m above the waterline (1.5 m per block). */
    public static final CrateSize YAMATO = new CrateSize(27, 176, 30);
    /** 114.9 m long, planes 15.6 m across, keel to raised masts 23 m (1.5 m per block). */
    public static final CrateSize VIRGINIA = new CrateSize(11, 78, 16);

    /** 128.4 m x 31.6 m, mast 34 m above the waterline (1.5 m per block). */
    public static final CrateSize INDEPENDENCE = new CrateSize(22, 86, 24);

    /** 332 m x 80 m, mast 70 m above the waterline (1.5 m per block). */
    public static final CrateSize FORD = new CrateSize(56, 224, 48);

    /** 48.5 m long, 56.4 m span, 12.4 m to the fin tip. */
    public static final CrateSize B52 = new CrateSize(57, 49, 13);

    /** Rotor blades folded into an X as it stands: 10.9 m across; 15.9 m from blade tip to tail rotor, 5.4 m to the fin tip. */
    public static final CrateSize AH64 = new CrateSize(11, 16, 6);
    /** 8.9 m across the parked blades, 14.4 m from gun to tail rotor, 5.7 m to the tip of the tail rotor. */
    public static final CrateSize BELL360 = new CrateSize(9, 15, 6);

    @Nullable
    public static CrateSize forType(String entityType) {
        return switch (entityType) {
            case "warfare_vehicles:jetski" -> JETSKI;
            case "warfare_vehicles:rah_66" -> RAH66;
            case "warfare_vehicles:ah_64e" -> AH64;
            case "warfare_vehicles:bell_360" -> BELL360;
            case "warfare_vehicles:zumwalt" -> ZUMWALT;
            case "warfare_vehicles:yamato" -> YAMATO;
            case "warfare_vehicles:virginia" -> VIRGINIA;
            case "warfare_vehicles:independence", "warfare_vehicles:independence_strike" -> INDEPENDENCE;
            case "warfare_vehicles:gerald_r_ford" -> FORD;
            case "warfare_vehicles:b_52h" -> B52;
            default -> null;
        };
    }

    /** Length x width x height. */
    public String label() {
        return length + " x " + width + " x " + height;
    }

    /** The block-aligned box the unpacked vehicle needs (the crate at its bottom centre). */
    public net.minecraft.world.phys.AABB area(Level level, BlockPos crate) {
        BlockState crateState = level.getBlockState(crate);
        Direction forward = crateState.hasProperty(ContainerBlock.FACING)
                ? crateState.getValue(ContainerBlock.FACING) : Direction.NORTH;
        Direction side = forward.getClockWise();
        int halfW = width / 2;
        int back = (length - 1) / 2, front = length - 1 - back;
        BlockPos a = crate.relative(forward, -back).relative(side, -halfW);
        BlockPos b = crate.relative(forward, front).relative(side, width - 1 - halfW).above(height - 1);
        return new net.minecraft.world.phys.AABB(a).minmax(new net.minecraft.world.phys.AABB(b));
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

    /** The block-entity data a container item carries (the vehicle inside is its "EntityType"). */
    @org.jetbrains.annotations.Nullable
    public static net.minecraft.nbt.CompoundTag blockEntityData(net.minecraft.world.item.ItemStack stack) {
        net.minecraft.world.item.component.CustomData data =
                stack.get(net.minecraft.core.component.DataComponents.BLOCK_ENTITY_DATA);
        return data == null ? null : data.copyTag();
    }
}
