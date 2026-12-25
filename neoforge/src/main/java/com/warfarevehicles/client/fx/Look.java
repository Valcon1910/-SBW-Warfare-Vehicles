package com.warfarevehicles.client.fx;

/**
 * How one kind of puff looks over its life: size (blocks) and colour from start to end, how solid
 * it is, how long it lasts (ticks), how air slows it (speed kept per tick), whether it rises (+)
 * or falls (-) by itself, and for how much of its life it glows.
 */
record Look(Sheet sheet, float size0, float size1, int rgb0, int rgb1, float alpha, int life, float keep,
            float rise, float glow) {

    enum Sheet { PLUME, FIRE, SPRAY, GLOW }

    // motors
    static final Look FLAME = new Look(Sheet.FIRE, 0.62f, 0.2f, 0xFFFFFF, 0xFF8A30, 1f, 4, 0.7f, 0, 1);
    /** Solid-fuel booster smoke: dense and white, billows, thins out over several seconds. */
    static final Look BOOSTER = new Look(Sheet.PLUME, 0.55f, 3.6f, 0xFFF3E4, 0xC4C6CA, 0.9f, 130, 0.90f, 0.0012f, 0.04f);
    /** Low-smoke motor: a thin grey line that is soon gone. */
    static final Look THIN = new Look(Sheet.PLUME, 0.3f, 1.7f, 0xF0F0F0, 0xBFC2C5, 0.6f, 70, 0.90f, 0.0008f, 0);
    /** The first moment of motor smoke, still lit by the flame it comes out of. */
    static final Look HOT = new Look(Sheet.PLUME, 0.45f, 1.3f, 0xFFDFA0, 0xE0A070, 0.75f, 6, 0.80f, 0, 1);
    /** Wide, faint veil round a booster's trail that hangs after the smoke has thinned. */
    static final Look VEIL = new Look(Sheet.PLUME, 1.1f, 5.6f, 0xE9EAEC, 0xD2D5D8, 0.22f, 210, 0.93f, 0.0006f, 0);
    static final Look NOZZLE = new Look(Sheet.GLOW, 2.0f, 1.2f, 0xFFD9A0, 0xFF9038, 0.6f, 3, 0.7f, 0, 1);
    static final Look HAZE = new Look(Sheet.PLUME, 0.28f, 1.1f, 0xC4C7CB, 0xA8ABAF, 0.22f, 34, 0.9f, 0, 0);
    static final Look SOOT = new Look(Sheet.PLUME, 0.9f, 3.0f, 0x4A4744, 0x77777A, 0.12f, 45, 0.90f, 0.0006f, 0);
    static final Look PLASMA = new Look(Sheet.FIRE, 0.7f, 0.2f, 0xFFE0C0, 0xFF7038, 0.7f, 7, 0.8f, 0, 1);
    /** Exhaust pouring out of a launch cell and over the deck. */
    static final Look LAUNCH = new Look(Sheet.PLUME, 0.9f, 4.2f, 0xFFEBD2, 0xB9B6B1, 0.8f, 85, 0.88f, 0.0035f, 0.06f);

    // guns
    /** Cordite smoke thrown out of a big gun: tan from the flame, then a grey-brown bank. */
    static final Look GUN = new Look(Sheet.PLUME, 0.9f, 4.4f, 0xF0C896, 0xA0978C, 0.8f, 95, 0.87f, 0.0018f, 0.05f);

    // bursts
    static final Look FLASH = new Look(Sheet.FIRE, 1.5f, 4.2f, 0xFFFFFF, 0xFFF0C8, 1f, 4, 0.5f, 0, 1);
    static final Look FIREBALL = new Look(Sheet.FIRE, 1.0f, 3.2f, 0xFFF6D8, 0xC2420E, 0.95f, 17, 0.80f, 0.006f, 1);
    static final Look SMOKE = new Look(Sheet.PLUME, 1.4f, 6.4f, 0x54392A, 0x787572, 0.8f, 190, 0.92f, 0.0030f, 0.04f);
    static final Look FLAK = new Look(Sheet.PLUME, 0.9f, 3.0f, 0x2B2A2A, 0x77777A, 0.85f, 70, 0.86f, 0.0008f, 0.04f);
    static final Look DUST = new Look(Sheet.PLUME, 1.0f, 4.6f, 0xFFFFFF, 0xFFFFFF, 0.7f, 75, 0.87f, 0.0006f, 0);
    static final Look SPARK = new Look(Sheet.FIRE, 0.16f, 0.05f, 0xFFFFFF, 0xFFA040, 1f, 20, 0.95f, -0.035f, 1);

    /** Thick smoke of a streamer: a burning fragment thrown out of a burst. */
    static final Look STREAMER = new Look(Sheet.PLUME, 0.3f, 1.5f, 0x9A7458, 0x74706C, 0.7f, 62, 0.88f, 0.0010f, 0.05f);
    static final Look WHITE_STREAMER = new Look(Sheet.PLUME, 0.28f, 1.4f, 0xFFF0DC, 0xCFD1D4, 0.75f, 66, 0.88f, -0.0004f, 0.05f);
    static final Look FRAGMENT = new Look(Sheet.FIRE, 0.34f, 0.12f, 0xFFFFFF, 0xFF8A30, 1f, 26, 0.965f, -0.032f, 1);
    static final Look BLASTGLOW = new Look(Sheet.GLOW, 5.0f, 8.0f, 0xFFE9C0, 0xFF8A3A, 0.45f, 5, 0.8f, 0, 1);

    // damage
    static final Look SMOULDER = new Look(Sheet.PLUME, 0.4f, 2.6f, 0x6C6966, 0x96959A, 0.6f, 85, 0.94f, 0.0040f, 0);
    static final Look BURNING = new Look(Sheet.PLUME, 0.55f, 3.6f, 0x2A2523, 0x5C5956, 0.85f, 120, 0.94f, 0.0045f, 0);
    static final Look FIRE = new Look(Sheet.FIRE, 0.95f, 0.45f, 0xFFF2C8, 0xE8541A, 0.95f, 13, 0.90f, 0.004f, 1);
    static final Look EMBERGLOW = new Look(Sheet.GLOW, 2.2f, 2.8f, 0xFFB860, 0xFF7A28, 0.35f, 10, 0.9f, 0, 1);

    // water
    static final Look COLUMN = new Look(Sheet.SPRAY, 1.1f, 2.9f, 0xFFFFFF, 0xE8F2F8, 0.95f, 52, 0.985f, -0.045f, 0);
    static final Look PLUME_WATER = new Look(Sheet.PLUME, 1.2f, 2.8f, 0xFFFFFF, 0xEAF3F8, 0.9f, 46, 0.985f, -0.045f, 0);
    static final Look SURGE = new Look(Sheet.PLUME, 1.1f, 4.0f, 0xFFFFFF, 0xE4EDF2, 0.6f, 60, 0.89f, -0.0008f, 0);
    static final Look BUBBLES = new Look(Sheet.SPRAY, 0.35f, 0.9f, 0xDDF2FF, 0xC0E4F4, 0.55f, 34, 0.90f, 0.012f, 0);

    Look tinted(int rgb) {
        return new Look(sheet, size0, size1, rgb, rgb, alpha, life, keep, rise, glow);
    }
}
