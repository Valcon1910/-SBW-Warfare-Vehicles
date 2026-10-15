package com.warfarevehicles.client.hud;

import org.jetbrains.annotations.Nullable;
import net.minecraft.world.level.Level;
import net.minecraft.world.entity.Entity;
import java.util.function.Supplier;
import java.util.List;

import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import net.minecraft.client.gui.GuiGraphics;

/** Drawing helpers shared by the RAH-66 and Zumwalt radar HUDs. */
final class RadarDrawing {

    private RadarDrawing() {}

    // 9×7 blip icons, one per detected vehicle type ('#' = lit pixel).
    static final String[] ICON_HELICOPTER = {
            "#########",
            "....#....",
            "..####...",
            ".######.#",
            ".########",
            "..####...",
            ".######..",
    };
    static final String[] ICON_AIRPLANE = {
            "....#....",
            "...###...",
            "....#....",
            "#########",
            "....#....",
            "....#....",
            "..#####..",
    };
    static final String[] ICON_DRONE = {
            "##.....##",
            "##.....##",
            "..#...#..",
            "...###...",
            "..#...#..",
            "##.....##",
            "##.....##",
    };
    static final String[] ICON_AIRSHIP = {
            "..#####..",
            ".#######.",
            "#########",
            ".#######.",
            "..#####..",
            "...#.#...",
            "...###...",
    };
    static final String[] ICON_SHIP = {
            "....#....",
            "....#....",
            "...###...",
            "..#####..",
            "#########",
            ".#######.",
            "..#####..",
    };

    static String[] iconFor(VehicleType type) {
        return switch (type) {
            case HELICOPTER -> ICON_HELICOPTER;
            case AIRPLANE -> ICON_AIRPLANE;
            case DRONE -> ICON_DRONE;
            case AIRSHIP -> ICON_AIRSHIP;
            default -> ICON_SHIP;
        };
    }

    static int colorFor(VehicleType type) {
        return switch (type) {
            case BOAT -> 0xFFAA00;   // surface contact
            case DRONE -> 0xFF66FF;
            default -> 0xFF3333;     // air contact
        };
    }

    /** Draws a 9×7 icon centred on (cx, cy). */
    static void drawIcon(GuiGraphics graphics, String[] icon, int cx, int cy, int color) {
        int left = cx - icon[0].length() / 2;
        int top = cy - icon.length / 2;
        for (int row = 0; row < icon.length; row++) {
            String line = icon[row];
            int col = 0;
            while (col < line.length()) {
                if (line.charAt(col) != '#') { col++; continue; }
                int start = col;
                while (col < line.length() && line.charAt(col) == '#') col++;
                graphics.fill(left + start, top + row, left + col, top + row + 1, color);
            }
        }
    }

    static boolean sweepCrossed(float prev, float curr, float target) {
        if (curr >= prev) {
            return target >= prev && target <= curr;
        } else {
            return target >= prev || target <= curr;
        }
    }

    static void drawRadarLine(GuiGraphics graphics, int cx, int cy, float angleDeg, int length, int color) {
        double rad = Math.toRadians(angleDeg);
        float sinA = (float) Math.sin(rad);
        float cosA = (float) Math.cos(rad);
        for (int i = 1; i <= length; i++) {
            int x = cx + Math.round(sinA * i);
            int y = cy - Math.round(cosA * i);
            graphics.fill(x, y, x + 1, y + 1, color);
        }
    }

    /**
     * Half-width of the circle's pixel span on row {@code dy}, for a circle centred on the
     * middle of pixel (cx, cy). The span covers pixels cx - w .. cx + w inclusive, so the
     * shape is symmetric on all four sides.
     */
    static int halfWidth(int radius, int dy) {
        double r = radius + 0.5;
        double sq = r * r - dy * dy;
        return sq < 0 ? -1 : (int) Math.floor(Math.sqrt(sq));
    }

    static void drawDisc(GuiGraphics graphics, int cx, int cy, int radius, int color) {
        for (int dy = -radius; dy <= radius; dy++) {
            int w = halfWidth(radius, dy);
            if (w < 0) continue;
            graphics.fill(cx - w, cy + dy, cx + w + 1, cy + dy + 1, color);
        }
    }

    /** One-pixel ring: the disc of {@code radius} minus the disc of {@code radius - 1}. */
    static void drawRing(GuiGraphics graphics, int cx, int cy, int radius, int color) {
        for (int dy = -radius; dy <= radius; dy++) {
            int outer = halfWidth(radius, dy);
            if (outer < 0) continue;
            int inner = Math.abs(dy) <= radius - 1 ? halfWidth(radius - 1, dy) : -1;
            if (inner < 0) {
                graphics.fill(cx - outer, cy + dy, cx + outer + 1, cy + dy + 1, color);
            } else {
                graphics.fill(cx - outer, cy + dy, cx - inner, cy + dy + 1, color);
                graphics.fill(cx + inner + 1, cy + dy, cx + outer + 1, cy + dy + 1, color);
            }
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
