package com.warfarevehicles.client.fx;

/**
 * How one kind of water puff looks over its life: size (blocks) and colour from start to end, how
 * solid it is, how long it lasts (ticks), how air slows it (speed kept per tick) and whether it
 * rises (+) or falls (-) by itself. Fire and smoke are SBW's own particles (Smoke).
 */
record Look(Sheet sheet, float size0, float size1, int rgb0, int rgb1, float alpha, int life, float keep,
            float rise) {

    enum Sheet { PLUME, SPRAY }

    // water
    static final Look COLUMN = new Look(Sheet.SPRAY, 1.1f, 2.9f, 0xFFFFFF, 0xE8F2F8, 0.95f, 52, 0.985f, -0.045f);
    static final Look PLUME_WATER = new Look(Sheet.PLUME, 1.2f, 2.8f, 0xFFFFFF, 0xEAF3F8, 0.9f, 46, 0.985f, -0.045f);
    static final Look SURGE = new Look(Sheet.PLUME, 1.1f, 4.0f, 0xFFFFFF, 0xE4EDF2, 0.6f, 60, 0.89f, -0.0008f);
    static final Look BUBBLES = new Look(Sheet.SPRAY, 0.35f, 0.9f, 0xDDF2FF, 0xC0E4F4, 0.55f, 34, 0.90f, 0.012f);
}
