"""
Hull lines of IJN Yamato as of 7 April 1945, traced from the 1:1 line drawing "Yamato1945.png"
(Wikimedia Commons, 4177 x 2026 px; plan and profile at ~15.41 px per metre).

Frame used everywhere (metres): d = distance aft of the bow's deck tip (0 .. 262.9),
h = height above the waterline (negative below; draft 10.4 m), w = half-breadth (port +).

Profile: deck tip at drawing x 4060, waterline row 1656, keel row 1816 (10.4 m draft).
Plan: centreline row 392. The drawing's deck is 40.4 m across amidships against a published
beam of 38.9 m, so half-breadths are scaled by BEAM_FIX to give 19.2 m at the side plus the
0.25 m bulge = 38.9 m.
"""
import math

LOA = 262.9
DRAFT = 10.4
PXM = 4052 / 263.0                 # drawing px per metre
X_TIP = 4060
BEAM_FIX = 0.951


def pchip(xs, ys):
    """Monotone cubic (Fritsch-Carlson) interpolator: smooth, never overshoots the table."""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = dl[0], dl[-1]
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if xs[mid] <= x:
                lo = mid
            else:
                hi = mid
        t = (x - xs[lo]) / h[lo]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[lo] + (t3 - 2 * t2 + t) * h[lo] * m[lo]
                + (-2 * t3 + 3 * t2) * ys[hi] + (t3 - t2) * h[lo] * m[hi])
    return f


def _d(x_px):
    return (X_TIP - x_px) / PXM


def _h(row):
    return (1656 - row) / PXM


def _table(pairs):
    pairs = sorted(pairs)
    return pchip([p[0] for p in pairs], [p[1] for p in pairs])


# ── Sheer: deck height at the side ────────────────────────────────────────────
# Flush deck at row 1543 from the quarterdeck step to amidships, dipping to row 1577 abreast
# turret No.1 and sweeping up to the bow (the "wave" sheer); the very stern (crane well) is
# a deck lower (row 1580), joined by a sloping step.
_SHEER_PX = [(4060, 1538), (4000, 1543), (3900, 1552), (3800, 1560), (3700, 1566), (3600, 1570),
             (3500, 1574), (3400, 1576), (3300, 1577), (2650, 1577), (2300, 1572), (2000, 1563),
             (1700, 1548), (1500, 1543), (300, 1543)]
_sheer_fwd = _table([(_d(x), _h(r)) for x, r in _SHEER_PX])
STERN_STEP = (_d(300), _d(230))        # 244.0 .. 248.6 m: sloping step down to the stern deck
STERN_DECK_H = _h(1580)                # 4.93 m


def deck_h(d):
    """Height of the deck at the side (top of the hull side) at station d."""
    if d <= STERN_STEP[0]:
        return _sheer_fwd(d)
    hi = _sheer_fwd(STERN_STEP[0])
    if d >= STERN_STEP[1]:
        return STERN_DECK_H
    t = (d - STERN_STEP[0]) / (STERN_STEP[1] - STERN_STEP[0])
    return hi + (STERN_DECK_H - hi) * t


# ── Plan: deck-edge half-breadth ──────────────────────────────────────────────
_PLAN_PX = [(10, 0), (30, 27), (60, 55), (100, 92), (150, 124), (200, 150), (250, 162),
            (300, 172), (340, 189), (380, 198), (420, 236), (460, 256), (520, 271), (600, 274), (820, 271),
            (870, 285), (900, 299), (1000, 302), (1100, 304), (1140, 311), (2300, 311), (2400, 306),
            (2500, 297), (2600, 286), (2700, 277), (2800, 268), (2900, 255), (3000, 241), (3100, 224),
            (3200, 205), (3300, 190), (3400, 170), (3500, 151), (3600, 134), (3700, 116), (3800, 99),
            (3900, 86), (3950, 80), (4000, 70), (4040, 47), (4060, 14), (4065, 0)]
_plan = _table([(_d(x), w / PXM * BEAM_FIX) for x, w in _PLAN_PX])
SIDE_MAX = 19.2                        # half-breadth of the side amidships


def deck_half(d):
    """Half-breadth of the hull at the deck edge (outside of the rounded gunwale)."""
    return max(0.0, _plan(d))


# ── Waterplane ─────────────────────────────────────────────────────────────────
STEM_WL_D = 5.78                       # stem at the waterline
_WL_FWD = _table([(STEM_WL_D, 0.0), (8, 1.0), (10, 1.8), (15, 3.3), (20, 4.7), (30, 7.3), (40, 9.8),
                  (50, 12.2), (60, 14.4), (70, 16.4), (80, 17.8), (90, 18.7), (100, 19.1),
                  (110, SIDE_MAX), (190, SIDE_MAX), (200, 18.3), (205, 17.4), (210, 16.6), (220, 15.8), (230, 14.0), (235, 12.9), (240, 11.8),
                  (245, 10.3), (250, 9.2), (255, 7.6), (259, 5.8), (261.5, 3.5), (262.6, 0.0)])


def wl_half(d):
    """Half-breadth at the waterline: the faired waterplane, never outside the deck edge forward
    (the bow flares out above it) and following the deck edge at the near-vertical stern."""
    w = _WL_FWD(d)
    if d < 110:
        w = min(w, 0.97 * deck_half(d))
    if d > 195:                         # aft the side is near vertical: never outside the deck edge
        w = min(w, deck_half(d) - 0.05)
    return max(0.0, w)


# ── Keel / bottom line ────────────────────────────────────────────────────────
# flat keel at the full draft; aft of ~199 m the bottom rises into the run and the counter
_BOTTOM_PX = [(900, 1814), (800, 1808), (700, 1798), (600, 1786), (500, 1773), (450, 1766),
              (410, 1758), (370, 1749), (330, 1743), (250, 1730), (170, 1717), (130, 1711),
              (90, 1705), (50, 1699), (20, 1690), (8, 1680)]
_bottom_aft = _table([(_d(x), _h(r)) for x, r in _BOTTOM_PX] + [(_d(1000), -DRAFT)])
KEEL_START_D = 4.41                     # forefoot: the bulb's underside meets the flat keel


def bottom_h(d):
    """Height of the keel / bottom on the centreline at station d (aft run and counter)."""
    if d <= _d(1000):
        return -DRAFT
    return _bottom_aft(d)


# ── Stem contour (forward-most station at each height) ────────────────────────
_STEM = [(7.79, -0.32), (7.4, 0.13), (7.01, 0.45), (6.62, 0.97), (6.23, 1.43), (5.84, 1.95), (5.45, 2.4),
         (5.06, 2.86), (4.67, 3.38), (4.28, 3.83), (3.89, 4.28), (3.5, 4.61), (3.12, 4.93), (2.73, 5.19),
         (2.34, 5.39), (1.95, 5.52), (1.56, 5.58), (1.17, 5.71), (0.6, 5.78), (-0.8, 5.80), (-1.56, 5.78),
         (-1.95, 5.71), (-2.34, 5.58), (-2.73, 5.52), (-3.12, 5.32), (-3.5, 5.06), (-3.89, 4.8),
         (-4.28, 4.48), (-4.67, 4.22), (-5.06, 3.96), (-5.45, 3.63), (-5.84, 3.38), (-6.23, 3.12),
         (-6.62, 2.79), (-7.01, 2.53), (-7.4, 2.43), (-7.79, 2.38), (-8.18, 2.40), (-8.57, 2.53),
         (-8.96, 2.70), (-9.35, 3.05), (-9.74, 3.5), (-10.13, 4.41), (-10.4, 5.6)]
_stem = pchip([p[0] for p in reversed(_STEM)], [p[1] for p in reversed(_STEM)])


def stem_d(h):
    """Station of the stem (forward edge of the hull) at height h."""
    return max(0.0, _stem(h))


# ── Section shape parameters ──────────────────────────────────────────────────
def fullness(d):
    """Superellipse exponent of the underwater section: boxy amidships (flat bottom, tight
    bilge), round toward the ends."""
    return _table([(0, 2.0), (12, 2.2), (30, 3.0), (60, 6.0), (80, 8.0), (190, 8.0), (215, 5.0),
                   (235, 3.2), (250, 2.6), (263, 2.4)])(d)


def gunwale_r(d):
    """Radius of the rounded deck edge (drawn as the light band below the deck edge amidships;
    sharp at the ends)."""
    return _table([(0, 0.0), (46, 0.0), (60, 1.6), (91, 1.7), (140, 3.0), (190, 3.0), (210, 0.0),
                   (263, 0.0)])(d)


def bulge(d, h):
    """Anti-torpedo bulge: up to 0.25 m proud of the side, centred 2.5 m below the waterline."""
    amp = _table([(0, 0.0), (40, 0.0), (70, 0.25), (190, 0.25), (215, 0.0), (263, 0.0)])(d)
    t = (h + 2.5) / 3.5
    if abs(t) >= 1:
        return 0.0
    return amp * 0.5 * (1 + math.cos(math.pi * t))


BULB_H, BULB_HALF = -7.6, 2.8           # bulb centre height and half width
BULB_RV_LOW, BULB_RV_UP = 2.75, 5.5     # below the centre it is round; above it fairs out slowly


def bulb_half(d, h):
    """Half-breadth of the bulbous bow: round below its centre line, fairing up into the
    forefoot above it, and fading into the hull aft."""
    if h < BULB_H:
        t = (BULB_H - h) / BULB_RV_LOW
        if t >= 1:
            return 0.0
        prof = math.sqrt(1 - t * t)
    else:
        t = (h - BULB_H) / BULB_RV_UP
        if t >= 1:
            return 0.0
        prof = (1 - t * t) ** 1.5
    fade = _table([(0, 1.0), (10, 1.0), (30, 0.0), (300, 0.0)])(d)
    return BULB_HALF * prof * fade


def _smax(a, b, k=6.0):
    """Smooth maximum: blends the bulb into the hull without a crease."""
    if a <= 0:
        return b
    if b <= 0:
        return a
    return (a ** k + b ** k) ** (1 / k)


def side_half(d, h):
    """Half-breadth of the hull side at station d, height h (before the stem/stern ends)."""
    hd = deck_h(d)
    wl = wl_half(d)
    if h <= 0:
        depth = -bottom_h(d)
        u = min(1.0, max(0.0, -h / depth)) if depth > 1e-6 else 1.0
        p = fullness(d)
        w = wl * (1 - u ** p) ** (1 / p) + bulge(d, h)
    else:
        top = deck_half(d)
        t = min(1.0, h / hd) if hd > 0 else 1.0
        w = wl + (top - wl) * t ** 1.6
        rg = min(gunwale_r(d), 0.95 * hd)
        if rg > 0.05 and h > hd - rg:
            t0 = (hd - rg) / hd
            w0 = wl + (top - wl) * t0 ** 1.6
            dy = h - (hd - rg)
            w = w0 - rg + math.sqrt(max(0.0, rg * rg - dy * dy))
    return _smax(w, bulb_half(d, h))


def deck_edge_inner(d):
    """Half-breadth where the flat deck meets the rounded gunwale."""
    return side_half(d, deck_h(d))
