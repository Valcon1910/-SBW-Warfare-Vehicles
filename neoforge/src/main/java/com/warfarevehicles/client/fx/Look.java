package com.warfarevehicles.client.fx;

/**
 * How one kind of puff looks over its life: size (blocks) and colour from start to end, how solid
 * it is, how long it lasts (ticks), how air slows it (speed kept per tick), whether it rises (+)
 * or falls (-) by itself, and for how much of its life it glows.
 */
record Look(Sheet sheet, float size0, float size1, int rgb0, int rgb1, float alpha, int life, float keep,
            float rise, float glow) {

    enum Sheet { PLUME, FIRE, SPRAY }

    // motors
    static final Look FLAME = new Look(Sheet.FIRE, 0.55f, 0.25f, 0xFFFFFF, 0xFF9A40, 1f, 4, 0.7f, 0, 1);
    /** Solid-fuel booster smoke: dense and white, billows, thins out over several seconds. */
    static final Look BOOSTER = new Look(Sheet.PLUME, 0.6f, 3.4f, 0xFFF3E4, 0xC9CBCE, 0.85f, 95, 0.90f, 0.0012f, 0.05f);
    /** Low-smoke motor: a thin grey line that is soon gone. */
    static final Look THIN = new Look(Sheet.PLUME, 0.3f, 1.3f, 0xE6E7E8, 0xBFC2C5, 0.45f, 42, 0.90f, 0.0008f, 0);
    static final Look HAZE = new Look(Sheet.PLUME, 0.25f, 0.8f, 0xB9BCC0, 0xA8ABAF, 0.14f, 16, 0.9f, 0, 0);
    static final Look SOOT = new Look(Sheet.PLUME, 0.9f, 3.0f, 0x4A4744, 0x77777A, 0.12f, 45, 0.90f, 0.0006f, 0);
    static final Look PLASMA = new Look(Sheet.FIRE, 0.7f, 0.2f, 0xFFE0C0, 0xFF7038, 0.7f, 7, 0.8f, 0, 1);
    /** Exhaust pouring out of a launch cell and over the deck. */
    static final Look LAUNCH = new Look(Sheet.PLUME, 0.9f, 4.2f, 0xFFEBD2, 0xB9B6B1, 0.8f, 85, 0.88f, 0.0035f, 0.06f);

    // guns
    /** Cordite smoke thrown out of a big gun: tan from the flame, then a grey-brown bank. */
    static final Look GUN = new Look(Sheet.PLUME, 0.9f, 4.4f, 0xF0C896, 0xA0978C, 0.8f, 95, 0.87f, 0.0018f, 0.05f);

    // bursts
    static final Look FLASH = new Look(Sheet.FIRE, 1.5f, 4.2f, 0xFFFFFF, 0xFFF0C8, 1f, 4, 0.5f, 0, 1);
    static final Look FIREBALL = new Look(Sheet.FIRE, 1.0f, 3.0f, 0xFFF6D8, 0xC2420E, 0.95f, 15, 0.80f, 0.006f, 1);
    static final Look SMOKE = new Look(Sheet.PLUME, 1.3f, 5.2f, 0x3A3431, 0x6E6B68, 0.85f, 130, 0.91f, 0.0032f, 0.04f);
    static final Look FLAK = new Look(Sheet.PLUME, 0.9f, 3.0f, 0x2B2A2A, 0x77777A, 0.85f, 70, 0.86f, 0.0008f, 0.04f);
    static final Look DUST = new Look(Sheet.PLUME, 1.0f, 4.6f, 0xFFFFFF, 0xFFFFFF, 0.7f, 75, 0.87f, 0.0006f, 0);
    static final Look SPARK = new Look(Sheet.FIRE, 0.16f, 0.05f, 0xFFFFFF, 0xFFA040, 1f, 20, 0.95f, -0.035f, 1);

    // water
    static final Look COLUMN = new Look(Sheet.SPRAY, 1.1f, 2.9f, 0xFFFFFF, 0xE8F2F8, 0.95f, 52, 0.985f, -0.045f, 0);
    static final Look PLUME_WATER = new Look(Sheet.PLUME, 1.2f, 2.8f, 0xFFFFFF, 0xEAF3F8, 0.9f, 46, 0.985f, -0.045f, 0);
    static final Look SURGE = new Look(Sheet.PLUME, 1.1f, 4.0f, 0xFFFFFF, 0xE4EDF2, 0.6f, 60, 0.89f, -0.0008f, 0);
    static final Look BUBBLES = new Look(Sheet.SPRAY, 0.35f, 0.9f, 0xDDF2FF, 0xC0E4F4, 0.55f, 34, 0.90f, 0.012f, 0);

    Look tinted(int rgb) {
        return new Look(sheet, size0, size1, rgb, rgb, alpha, life, keep, rise, glow);
    }
}
