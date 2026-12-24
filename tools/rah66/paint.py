"""
Paints the RAH-66 texture and its emissive layer from the UV atlas (uv_atlas.py).

Each texel of a painted chart is mapped back to its 3D position on the aircraft (metres,
parts.py frame: x = aircraft left, y = height, z = metres aft of the nose), and the finish
is computed there: a dark grey-green radar-absorbent coat with slight panel-to-panel
variation, one-texel panel lines, subtle rivets, engine intake and exhaust slots, exhaust soot,
the fin serial and small stencils. Lines are drawn so they are exactly one texel thick and
text is stamped onto the texel grid (charts run along the fuselage axis), so both stay crisp.
Single-colour parts use flat palette cells.

The emissive texture only lights cube faces (navigation lights, beacon):
SBW draws polygon meshes in its emissive pass with a non-glowing cutout type, so their
area is left fully transparent.
"""
import numpy as np
from PIL import Image

from uv_atlas import PAD, SOLID

# ── palette ───────────────────────────────────────────────────────────────────
RAM = np.array([70, 72, 60], float)           # olive radar-absorbent finish (prototype photos)
SOLID_RGBA = {
    "hull": (70, 72, 60, 255), "interior": (56, 60, 63, 255), "seat": (50, 55, 45, 255),
    "panel": (30, 31, 33, 255), "well": (44, 48, 44, 255), "frame": (40, 43, 40, 255),
    "glass": (118, 150, 166, 72), "metal": (76, 78, 80, 255), "rubber": (27, 27, 28, 255),
    "missile": (82, 88, 60, 255), "missileBand": (196, 164, 40, 255), "missileMotor": (112, 74, 42, 255),
    "lens": (66, 50, 96, 255), "seeker": (42, 52, 62, 255), "rotor": (50, 52, 50, 255),
    "rotorTip": (150, 150, 142, 255), "hub": (62, 64, 62, 255), "radar": (98, 102, 94, 255),
    "stick": (24, 24, 24, 255), "navRed": (200, 34, 28, 255), "navGreen": (34, 176, 64, 255),
    "navWhite": (230, 230, 220, 255), "canopy": (40, 62, 74, 255), "light": (220, 40, 40, 255),
    "screen": (12, 34, 18, 255),
}
EMISSIVE_RGBA = {"navRed": (255, 60, 40, 255), "navGreen": (60, 255, 110, 255), "navWhite": (255, 255, 235, 255)}
MARKING = np.array([24, 25, 24], float)       # low-visibility black

# ── tiny bitmap fonts (rows top to bottom) ────────────────────────────────────
FONT5x7 = {
    "U": ["X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "S": [".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "R": ["XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"],
    "M": ["X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"],
    "Y": ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".XX..", ".XX.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}
FONT3x5 = {
    "0": ["XXX", "X.X", "X.X", "X.X", "XXX"], "1": [".X.", "XX.", ".X.", ".X.", "XXX"],
    "2": ["XXX", "..X", "XXX", "X..", "XXX"], "3": ["XXX", "..X", ".XX", "..X", "XXX"],
    "4": ["X.X", "X.X", "XXX", "..X", "..X"], "5": ["XXX", "X..", "XXX", "..X", "XXX"],
    "6": ["XXX", "X..", "XXX", "X.X", "XXX"], "7": ["XXX", "..X", ".X.", ".X.", ".X."],
    "8": ["XXX", "X.X", "XXX", "X.X", "XXX"], "9": ["XXX", "X.X", "XXX", "..X", "XXX"],
    "-": ["...", "...", "XXX", "...", "..."], " ": ["...", "...", "...", "...", "..."],
}


def text_bitmap(text, font):
    rows = len(next(iter(font.values())))
    cols = []
    for i, ch in enumerate(text):
        g = font[ch]
        if i:
            cols.append([False] * rows)
        for c in range(len(g[0])):
            cols.append([g[r][c] == "X" for r in range(rows)])
    return np.array(cols, bool).T            # (rows, cols)


# ── noise ─────────────────────────────────────────────────────────────────────
def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 144665) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def vnoise(P, scale, seed=0):
    """Trilinear value noise in [0, 1]; scale is a length (x, y, z) or a scalar."""
    q = P / np.asarray(scale, float)
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * \
                    (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


# ── geometry helpers on texel grids ───────────────────────────────────────────
class Grid:
    """Texel centres of one chart mapped to 3D: P (h, w, 3), plus the chart normal."""

    def __init__(self, chart, density):
        iy, ix = np.mgrid[0:chart.h, 0:chart.w]
        self.ix, self.iy, self.D = ix, iy, density
        s = chart.smin + (ix + 0.5 - PAD) / density
        t = chart.tmin + (iy + 0.5 - PAD) / density
        self.s, self.t = s, t
        self.P = np.array(chart.p0) + s[..., None] * np.array(chart.eu) + t[..., None] * np.array(chart.ev)
        self.n = np.array(chart.n)
        self.chart = chart
        self.hw = 0.55 / density                 # half width of a 1-texel line
        self.x, self.y, self.z = self.P[..., 0], self.P[..., 1], self.P[..., 2]

    def edge_distance(self):
        """Distance (m) to the chart outline (its folds and material borders)."""
        count = {}
        for poly in self.chart.polys2d:
            for a, b in zip(poly, poly[1:] + poly[:1]):
                k = (min(a, b), max(a, b))
                count[k] = count.get(k, 0) + 1
        d = np.full(self.s.shape, 1e9)
        for (a, b), c in count.items():
            if c != 1:
                continue
            ax, ay = a
            bx, by = b
            vx, vy = bx - ax, by - ay
            L = vx * vx + vy * vy or 1e-12
            u = np.clip(((self.s - ax) * vx + (self.t - ay) * vy) / L, 0, 1)
            d = np.minimum(d, np.hypot(self.s - ax - u * vx, self.t - ay - u * vy))
        return d


def relief(g, col, width=1.0, lift=0.12, foot=0.0):
    """Makes facets read: a lighter worn texel along every fold that looks up or outward, a
    darker one along the folds underneath, and (``foot`` metres) a soft shadow at a wall's base."""
    ed = g.edge_distance() * g.D
    line = ed < width
    top = g.y > (g.y.min() + g.y.max()) / 2
    k = np.where(line, np.where(top | (g.n[1] > 0.5), 1 + lift, 1 - lift), 1.0)
    if foot > 0 and abs(g.n[1]) < 0.6:
        k = k * (1 - 0.16 * np.clip(1 - (g.y - g.y.min()) / foot, 0, 1))
    return col * k[..., None]


def side_ok(g, side):
    """Point and face are on the requested side (+1 = aircraft left, -1 = right, 0 = both)."""
    if side == 0:
        return (np.abs(g.n[0]) > 0.15) & np.ones(g.x.shape, bool)
    return (g.x * side > 0.05) & (g.n[0] * side > 0.15)


def crisp(field, value=0.0):
    """Texels a level line field == value passes through, exactly one texel thick (an
    8-connected, gap-free line: no stair-step noise or doubled pixels)."""
    gy, gx = np.gradient(field)
    thr = 0.5 * np.maximum(np.abs(gx), np.abs(gy))
    f = field - value
    return (f >= -thr) & (f < thr)


def _snap(g, field, value, keep=None):
    """Where a level line runs (almost) along a texel row or column of the chart, returns that
    row/column index ("row"/"col", k); otherwise None. Charts are planar with u along the
    fuselage, so height and station lines are straight in the texture: drawing them as one exact
    row/column keeps them free of the 1-texel step a slightly sloping level line would get."""
    m = crisp(field, value)
    if keep is not None:
        m &= keep
    if not m.any():
        return None
    rows, cols = g.iy[m], g.ix[m]
    dr, dc = rows.max() - rows.min(), cols.max() - cols.min()
    # nearly axis-aligned (slope under ~1:6): draw it as one exact row/column
    if dr <= max(2, dc / 6):
        return "row", int(round(float(np.median(rows))))
    if dc <= max(2, dr / 6):
        return "col", int(round(float(np.median(cols))))
    return None


def straight(g, field, value, keep=None):
    """crisp() snapped to one texel row/column when the line runs along the chart axes."""
    s = _snap(g, field, value, keep)
    m = crisp(field, value) if keep is None else crisp(field, value) & keep
    if s is None or not m.any():
        return m
    kind, k = s
    idx, other = (g.iy, g.ix) if kind == "row" else (g.ix, g.iy)
    lo, hi = other[m].min(), other[m].max()
    return (idx == k) & (other >= lo) & (other <= hi)


def rect_outline(g, d0, d1, h0, h1, side):
    """Outline of an access panel given in (station, height) on a fuselage side, drawn as an
    exact texel rectangle where the chart allows it."""
    z, y = g.z, g.y
    ok = side_ok(g, side)
    zin = (z > d0) & (z < d1)
    yin = (y > h0) & (y < h1)
    snaps = [_snap(g, y, h0, zin & ok), _snap(g, y, h1, zin & ok), _snap(g, z, d0, yin & ok), _snap(g, z, d1, yin & ok)]
    if all(s is not None for s in snaps):
        kinds = {s[0] for s in snaps[:2]}, {s[0] for s in snaps[2:]}
        if len(kinds[0]) == 1 and len(kinds[1]) == 1 and kinds[0] != kinds[1]:
            (hk, r0), (_, r1), (_, c0), (_, c1) = snaps
            rows, cols = (g.iy, g.ix) if hk == "row" else (g.ix, g.iy)
            r0, r1 = sorted((r0, r1))
            c0, c1 = sorted((c0, c1))
            inr = (rows >= r0) & (rows <= r1)
            inc = (cols >= c0) & (cols <= c1)
            return (((rows == r0) | (rows == r1)) & inc) | (((cols == c0) | (cols == c1)) & inr)
    m = ((crisp(y, h0) | crisp(y, h1)) & zin) | ((crisp(z, d0) | crisp(z, d1)) & yin)
    return m & ok


def stamp(g, centre, right, normal, bitmap, scale=1, max_depth=0.3):
    """Bitmap stamped straight onto the texel grid (one bitmap pixel = ``scale`` texels), centred
    on the projection of ``centre``. Works because charts are laid out with the fuselage axis
    along u and "up" along v, so text stays crisp instead of being resampled."""
    out = np.zeros(g.x.shape, bool)
    c = np.array(centre, float)
    n = g.n
    if float(np.dot(n, normal)) < 0.35:
        return out
    ch = g.chart
    rel = c - np.array(ch.p0)
    if abs(float(np.dot(rel, n))) > max_depth:
        return out
    sc, tc = float(np.dot(rel, ch.eu)), float(np.dot(rel, ch.ev))
    xc = (sc - ch.smin) * g.D + PAD
    yc = (tc - ch.tmin) * g.D + PAD
    rows, cols = bitmap.shape
    x0 = int(round(xc - cols * scale / 2))
    y0 = int(round(yc - rows * scale / 2))
    col = (g.ix - x0) // scale
    row = (g.iy - y0) // scale
    ok = (col >= 0) & (col < cols) & (row >= 0) & (row < rows)
    if float(np.dot(ch.eu, right)) < 0:
        col = cols - 1 - col
    row = rows - 1 - row                       # texel v grows upward, bitmap rows go down
    out[ok] = bitmap[row[ok], col[ok]]
    return out


def stencil_bitmap(width_px, lines, seed):
    """Unreadable small stencil text as seen at this resolution: rows of short dashes."""
    rng = np.random.default_rng(seed)
    bm = np.zeros((lines * 2 - 1, width_px), bool)
    for r in range(lines):
        x = 0
        w = width_px if r == 0 else int(width_px * rng.uniform(0.5, 1.0))
        while x < w:
            run = int(rng.integers(1, 5))
            bm[r * 2, x:min(w, x + run)] = True
            x += run + 1
    return bm


# ── surface finishes ──────────────────────────────────────────────────────────
LEFT, RIGHT = 1, -1
TEXT_RIGHT = {LEFT: (0, 0, 1), RIGHT: (0, 0, -1)}       # reads nose-to-tail seen from each side

# Station joints on the fuselage and pylon (m aft of the nose)
FUSELAGE_JOINTS = [0.70, 4.55, 6.90, 8.20, 9.40, 10.60]
PYLON_JOINTS = [4.95, 6.20]
ACCESS_PANELS = [   # (d0, d1, h0, h1, side)
    (0.50, 1.05, 0.76, 1.06, 0),      # nose avionics bays
    (3.25, 4.05, 0.74, 1.14, 0),      # ammunition / avionics bay
    (4.75, 6.10, 1.64, 1.86, 0),      # engine bay access above the weapon bays
    (7.00, 7.75, 1.36, 1.68, 0),
    (8.35, 9.25, 1.36, 1.62, 0),
    (2.10, 2.95, 1.30, 1.62, 0),      # cockpit side panel under the sill
]
STENCILS = [   # (centre, side, width texels, lines, seed)
    ((0, 1.50, 3.60), LEFT, 14, 3, 1), ((0, 1.50, 3.60), RIGHT, 14, 3, 2),
    ((0, 1.62, 6.00), LEFT, 9, 2, 3),
    ((0, 1.48, 10.20), LEFT, 10, 3, 6), ((0, 1.48, 10.20), RIGHT, 10, 3, 7),
    ((0, 0.92, 0.70), LEFT, 8, 2, 8), ((0, 0.92, 0.70), RIGHT, 8, 2, 9),
]


def hull(g, bone):
    P, x, y, z, n = g.P, g.x, g.y, g.z, g.n
    col = np.broadcast_to(RAM, P.shape).copy()
    # coating: large soft panel-to-panel variation and a fine RAM grain
    shade = 1 + 0.035 * (vnoise(P, 0.7, 1) - 0.5) * 2 + 0.025 * (vnoise(P, 0.045, 2) - 0.5) * 2
    shade += 0.04 * max(0.0, n[1] - 0.5)                                    # sun-faded upper surfaces
    grime = np.clip((0.95 - y) / 0.35, 0, 1) * (0.6 + 0.4 * vnoise(P, 0.2, 3))
    shade -= 0.10 * grime                                                   # grime low on the fuselage
    if bone in ("body_fuselage",):
        soot = np.clip((z - 7.4) / 0.6, 0, 1) * np.clip((11.2 - z) / 1.5, 0, 1) * \
            np.clip((1.20 - y) / 0.25, 0, 1) * (abs(n[0]) > 0.2)
        streak = vnoise(P * np.array([1, 1, 1]), (0.4, 0.035, 1.6), 4)
        shade -= 0.28 * soot * (0.5 + 0.5 * streak)                         # exhaust soot along the boom
    col *= shade[..., None]

    lines = np.zeros(x.shape, bool)
    rivets = np.zeros(x.shape, bool)
    joints = {"body_fuselage": FUSELAGE_JOINTS, "body_pylon": PYLON_JOINTS}.get(bone, [])
    for d in joints:
        lines |= straight(g, z, d)
        for off in (-0.04, 0.04):                       # rivet rows beside the joints, every 4 texels
            rivets |= straight(g, z, d + off) & (g.iy % 4 == 0)
    if bone == "body_fuselage":
        for d0, d1, h0, h1, side in ACCESS_PANELS:
            for s in ((LEFT, RIGHT) if side == 0 else (side,)):
                lines |= rect_outline(g, d0, d1, h0, h1, s)
        # longitudinal joints along the lower side and the boom
        lines |= straight(g, y, 1.02, (z > 0.7) & (z < 4.30) & side_ok(g, 0))
        lines |= straight(g, y, 1.05, (z > 6.90) & (z < 10.6) & side_ok(g, 0))
    if bone == "body_fuselage":
        # quarter-turn fasteners just inside each access panel, every 6 texels
        for d0, d1, h0, h1, _ in ACCESS_PANELS:
            i = 0.05
            ring = rect_outline(g, d0 + i, d1 - i, h0 + i, h1 - i, 0)
            rivets |= ring & ((g.ix + g.iy) % 6 == 0)
        # spine and belly joints beside the centreline, a walkway edge on the engine deck
        for w in (-0.34, 0.34):
            lines |= straight(g, x, w, (np.abs(n[1]) > 0.7) & (z > 6.9) & (z < 10.6))
    if bone == "body_pylon":
        for h in (2.62, 2.86):                          # cowling bands under the rotor head
            lines |= straight(g, y, h, side_ok(g, 0))
    if bone == "body_shroud":
        r = np.hypot(y - 1.33, z - 11.5)
        ring = crisp(r, 0.80) & (abs(n[0]) > 0.5)       # the duct lip and its bolts
        lines |= ring
        rivets |= crisp(r, 0.86) & (abs(n[0]) > 0.5) & ((g.ix + g.iy) % 5 == 0)
    if bone.startswith("body_") and bone not in ("body_fuselage", "body_shroud", "body_fanStators"):
        # stub surfaces and fin: a spar joint a hand's width inside the outline, with fasteners
        ed = g.edge_distance()
        inner = np.abs(ed - 0.09) * g.D < 0.5
        rivets |= inner & ((g.ix + g.iy) % 5 == 0)
    if bone.startswith("move_bayDoor"):
        # the doors' outer skin is ribbed lengthwise (photos)
        for h in np.arange(0.86, 1.62, 0.125):
            lines |= straight(g, y, h, np.full(x.shape, abs(n[0]) > 0.2))
        side = LEFT if bone.endswith("L") else RIGHT
        out = (n[0] * side > 0.2)
        for d in (5.04, 5.72):                          # door stiffener joints
            lines |= straight(g, z, d, out)
    col[lines] *= 0.62
    col[np.roll(lines, 1, axis=0) & ~lines] *= 1.10      # the lit lip beside every joint
    col[rivets & ~lines] *= 1.22

    if bone == "body_pylon":
        # engine intakes on the pylon shoulders, with grille bars
        for s in (LEFT, RIGHT):
            inside = (y > 2.20) & (y < 2.52) & (z > 4.95) & (z < 6.10) & side_ok(g, s)
            bars = inside & (g.iy % 3 == 0)
            col[inside] = np.array([20, 21, 20])
            col[bars] = np.array([34, 36, 34])
    if bone == "body_fuselage":
        # exhaust louvres low on the tail boom: vertical slats
        for s in (LEFT, RIGHT):
            slot = (y > 0.80) & (y < 0.98) & (z > 7.55) & (z < 9.35) & side_ok(g, s) & (g.ix % 5 < 2)
            col[slot] = np.array([18, 18, 17])
    if bone == "body_fin":
        for s in (LEFT, RIGHT):
            m = stamp(g, (s * 0.1, 2.98, 12.22), TEXT_RIGHT[s], (s, 0, 0), text_bitmap("025", FONT3x5), scale=2)
            col[m] = MARKING
    for centre, side, wpx, nlines, seed in STENCILS:
        if bone != "body_fuselage":
            continue
        c = (side * 0.8, centre[1], centre[2])
        m = stamp(g, c, TEXT_RIGHT[side], (side, 0, 0), stencil_bitmap(wpx, nlines, seed))
        col[m] = col[m] * 0.55
    if bone == "body_fuselage":
        for s in (LEFT, RIGHT):                         # refuelling cap and ground-power socket
            for d, h, r in ((6.55, 1.45, 0.085), (2.30, 1.02, 0.06)):
                q = np.hypot(z - d, y - h)
                ok = side_ok(g, s)
                col[(q < r) & ok] *= 0.86
                col[crisp(q, r) & ok] *= 0.6
            strip = side_ok(g, s) & (y > 1.20) & (y < 1.27) & (((z > 4.60) & (z < 4.95)) | ((z > 9.60) & (z < 10.1)))
            col[strip] = np.array([112, 118, 88])       # formation light strips, unlit
    # rain and dust: straight faint runs down the sides, dust on the upper faces
    if abs(n[1]) < 0.75:
        col *= (1 + 0.07 * (vnoise(P, (0.5, 1.1, 0.05), 71) - 0.5))[..., None]
    return relief(g, col, lift=0.14)


def rotor(g, bone):
    """Composite blades: a metal erosion strip along the leading edge, blade stations, a paler
    tracking band near the tip. The tail fan's blades just get worn edges."""
    col = np.broadcast_to(np.array(SOLID_RGBA["rotor"][:3], float), g.P.shape).copy()
    col *= (1 + 0.06 * (vnoise(g.P, 0.12, 14) - 0.5))[..., None]
    if bone != "move_blades":
        return relief(g, col, lift=0.2)
    dz = g.z - 5.40
    r, a = np.hypot(g.x, dz), np.arctan2(dz, g.x)
    step = 2 * np.pi / 5
    best = None
    for sgn in (1, -1):                                 # blade axes lie at +-72 degree steps
        off = r * np.sin(a - np.round(a / step) * step)
        best = off if best is None else best
    col[best > 0.105] = np.array([92, 94, 92])
    col[(best > 0.09) & (best <= 0.105)] *= 0.7
    for q in (1.0, 2.2, 3.4, 4.6):
        col[np.abs(r - q) * g.D < 0.55] *= 0.72
    col[(r > 5.3) & (r < 5.36)] = np.array([120, 120, 112])
    col[best < -0.13] *= 0.8                            # trailing edge tab
    return col


def interior(g, bone):
    col = np.broadcast_to(np.array(SOLID_RGBA["interior"][:3], float), g.P.shape).copy()
    col *= (1 + 0.07 * (vnoise(g.P, 0.3, 11) - 0.5) + 0.05 * (vnoise(g.P, 0.03, 14) - 0.5))[..., None]
    if g.n[1] > 0.8 and g.y.mean() < 0.8:                     # floor: ribbed mat, worn under the boots
        col *= np.where(g.iy % 4 == 0, 0.8, 1.0)[..., None]
        col *= (1 + 0.25 * np.clip(vnoise(g.P, 0.18, 15) - 0.55, 0, 1))[..., None]
    elif abs(g.n[1]) < 0.7 and g.chart.w > 40:                # walls: frames, a wiring run, fasteners
        rib = g.ix % 34 == 6
        col[g.ix % 34 == 7] *= 1.18
        col[rib] *= 0.68
        run = (g.iy == g.chart.h // 3) | (g.iy == g.chart.h // 3 + 2)
        col[run] = np.array([34, 35, 37])
        col[run & (g.ix % 17 == 0)] = np.array([128, 122, 104])      # cable clips
        col[(g.ix % 34 == 11) & (g.iy % 8 == 4)] *= 1.35
    return relief(g, col, 1.0, 0.16)


def seat(g, bone):
    col = np.broadcast_to(np.array(SOLID_RGBA["seat"][:3], float), g.P.shape).copy()
    col *= (1 + 0.10 * (vnoise(g.P, 0.06, 12) - 0.5) + 0.08 * (vnoise(g.P, 0.015, 16) - 0.5))[..., None]
    front, top = g.n[2] < -0.5, g.n[1] > 0.8
    if (front or top) and g.chart.w > 24 and g.chart.h > 24:
        seam = np.abs(np.abs(g.x) - 0.06) < 0.55 / g.D        # quilted pad
        col[seam] *= 0.72
        col[(g.iy % 10 == 0) & (np.abs(g.x) < 0.06)] *= 0.78
    if front or top:                                          # five-point harness
        straps = np.abs(np.abs(g.x) - 0.11) < 0.022
        col[straps] = np.array([104, 100, 74])
        col[np.abs(np.abs(g.x) - 0.11) < 0.55 / g.D] *= 0.8
        if top:
            z = (g.z.min() + g.z.max()) / 2
            buckle = np.hypot(g.x, g.z - z) < 0.03
            col[(np.abs(g.z - z) < 0.015)] = np.array([104, 100, 74])
            col[buckle] = np.array([148, 148, 144])
    return relief(g, col, 1.0, 0.14)


KEYS = [(74, 77, 80), (74, 77, 80), (92, 95, 97), (58, 60, 63), (112, 112, 108), (150, 118, 40), (134, 44, 36), (52, 88, 60)]


def panel(g, bone):
    """Instrument panels, consoles and switch boxes: rows of keys in blocks, each with its label
    line, left clear round the displays."""
    col = np.broadcast_to(np.array(SOLID_RGBA["panel"][:3], float), g.P.shape).copy()
    col *= (1 + 0.12 * (vnoise(g.P, 0.02, 13) - 0.5))[..., None]
    if g.chart.w < 14 or g.chart.h < 14 or g.n[2] < -0.3 or g.n[1] < -0.3:
        return relief(g, col, 1.0, 0.25)
    ix, iy = g.ix - PAD - 3, g.iy - PAD - 3
    cx, cy = ix // 5, iy // 6
    r1 = (np.sin(cx * 12.9898 + cy * 78.233 + len(g.chart.polys2d)) * 43758.5453) % 1
    r2 = (np.sin(cx * 39.346 + cy * 11.135 + 4.0) * 24634.6345) % 1
    clear = (g.edge_distance() * g.D > 3.5)
    if g.n[2] > 0.6:                                          # the instrument panels
        import cockpit as ck
        for plane in (ck.PILOT_PANEL, ck.GUNNER_PANEL):
            if abs(g.z.mean() - (plane.b[0] + plane.t[0]) / 2) > 0.12:
                continue
            v = (g.y - plane.b[1]) / plane.up[0]
            for x, v0, w, h in ck.DISPLAYS:
                clear &= (np.abs(g.x - x) > w / 2 + 0.035) | (np.abs(v - v0) > h / 2 + 0.035)
    # whole keys only
    pad = np.zeros(clear.shape, bool)
    for a in range(0, int(cx.max()) + 1):
        for b in range(0, int(cy.max()) + 1):
            cell = (cx == a) & (cy == b)
            if cell.any() and clear[cell].all():
                pad |= cell
    pad &= (r1 < 0.78) & (cx % 6 != 5)
    key = pad & (ix % 5 < 3) & (iy % 6 < 3)
    tone = np.array(KEYS, float)[np.clip((r2 * len(KEYS)).astype(int), 0, len(KEYS) - 1)]
    col[key] = tone[key]
    col[key & (iy % 6 == 2)] *= 1.3                           # lit top edge
    col[pad & (ix % 5 < 3) & (iy % 6 == 4)] = np.array([118, 122, 118])     # label
    return relief(g, col, 1.0, 0.3)


def well(g, bone):
    col = np.broadcast_to(np.array(SOLID_RGBA["well"][:3], float), g.P.shape).copy()
    col[g.ix % 12 == 0] *= 0.7                                # frames
    return col


SHADERS = {"rotor": rotor, "hull": hull, "interior": interior, "seat": seat, "panel": panel, "well": well}


def paint(atlas, out_main, out_emissive):
    W, H, D = atlas.W, atlas.H, atlas.D
    img = np.zeros((H, W, 4), float)
    emi = np.zeros((H, W, 4), float)
    for c in atlas.charts:
        if c.solid and c.mat == "screen":
            img[c.y:c.y + c.h, c.x:c.x + c.w] = (9, 13, 12, 255)      # switched off: the addon draws the pages
        elif c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (255, 0, 255, 255))
            if c.mat in EMISSIVE_RGBA:
                emi[c.y:c.y + SOLID, c.x:c.x + SOLID] = EMISSIVE_RGBA[c.mat]
        else:
            g = Grid(c, c.D)
            rgb = SHADERS[c.mat](g, c.bone)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = rgb
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_main)
    Image.fromarray(np.clip(emi, 0, 255).astype(np.uint8), "RGBA").save(out_emissive)
