package com.warfarevehicles.client.hud;

import org.jetbrains.annotations.Nullable;
import net.minecraft.world.level.Level;
import net.minecraft.world.entity.Entity;
import java.util.function.Supplier;
import java.util.List;


/** Contact bookkeeping shared by the RAH-66 and Zumwalt radar HUDs (drawing: RadarScope, RadarGfx). */
public final class RadarDrawing {

    private RadarDrawing() {}

    static boolean sweepCrossed(float prev, float curr, float target) {
        if (curr >= prev) {
            return target >= prev && target <= curr;
        } else {
            return target >= prev || target <= curr;
        }
    }

    /** ``color`` with its alpha scaled by ``alpha``. */
    public static int applyAlpha(int color, float alpha) {
        int a = (int) (((color >>> 24) & 0xFF) * alpha);
        return (a << 24) | (color & 0x00FFFFFF);
    }

    /** A radar's contact list, searched once per game tick and reused by every frame drawn in it. */
    public static final class ContactCache {
        private List<Entity> contacts = List.of();
        private long tick = Long.MIN_VALUE;
        @Nullable
        private Level level;

        public List<Entity> get(Level level, Supplier<List<Entity>> search) {
            long now = level.getGameTime();
            if (now != tick || level != this.level) {
                contacts = search.get();
                tick = now;
                this.level = level;
            }
            return contacts;
        }
    }
}
