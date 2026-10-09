"""
Paints the RAH-66 texture and its emissive layer from the UV atlas (uv_atlas.py).

Each texel of a painted chart is mapped back to its 3D position on the aircraft (metres,
parts.py frame: x = aircraft left, y = height, z = metres aft of the nose), and the finish
is computed there: a dark grey-green radar-absorbent coat with slight panel-to-panel
variation, panel lines (serrated on doors and access panels, as on the real low-observable
airframe), subtle rivets, worn facet edges, engine intake and exhaust slots, exhaust soot,
low-visibility markings and small stencils. Single-colour parts use flat palette cells.

The emissive texture only lights cube faces (MFD screens, navigation lights, beacon):
SBW draws polygon meshes in its emissive pass with a non-glowing cutout type, so their
area is left fully transparent.
"""
import numpy as np
from PIL import Image

from uv_atlas import PAD, SOLID

# ── palette ───────────────────────────────────────────────────────────────────
RAM = np.array([63, 67, 60], float)           # dark grey-green radar-absorbent finish
SOLID_RGBA = {
    "hull": (63, 67, 60, 255), "interior": (56, 60, 63, 255), "seat": (50, 55, 45, 255),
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


def tri(x):
    """Triangle wave in [-1, 1] with period 1."""
    return 4 * np.abs(x - np.floor(x + 0.5)) - 1


# ── geometry helpers on texel grids ───────────────────────────────────────────
class Grid:
    """Texel centres of one chart mapped to 3D: P (h, w, 3), plus the chart normal."""

    def __init__(self, chart, density):
        iy, ix = np.mgrid[0:chart.h, 0:chart.w]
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


def side_ok(g, side):
    """Point and face are on the requested side (+1 = aircraft left, -1 = right, 0 = both)."""
    if side == 0:
        return (np.abs(g.n[0]) > 0.15) & np.ones(g.x.shape, bool)
    return (g.x * side > 0.05) & (g.n[0] * side > 0.15)


def line_mask(dist, hw):
    return np.abs(dist) < hw


def rect_outline(g, d0, d1, h0, h1, side, serrated=False, amp=0.022, period=0.10):
    """Outline of an access panel given in (station, height) on a fuselage side."""
    z, y = g.z, g.y
    oz = amp * tri(z / period) if serrated else 0.0
    oy = amp * tri(y / period) if serrated else 0.0
    inside_z = (z > d0 - g.hw) & (z < d1 + g.hw)
    inside_y = (y > h0 - g.hw) & (y < h1 + g.hw)
    m = (line_mask(y - (h0 + oz), g.hw) | line_mask(y - (h1 + oz), g.hw)) & inside_z
    m |= (line_mask(z - (d0 + oy), g.hw) | line_mask(z - (d1 + oy), g.hw)) & inside_y
    return m & side_ok(g, side)


def decal(g, centre, right, up, normal, cell, bitmap, max_depth=0.3):
    """Bitmap projected along `normal` onto the surface; cell = metres per bitmap pixel."""
    rel = g.P - np.array(centre)
    a = rel @ np.array(right) / cell
    b = rel @ np.array(up) / cell
    depth = rel @ np.array(normal)
    rows, cols = bitmap.shape
    col = np.floor(a + cols / 2).astype(int)
    row = np.floor(rows / 2 - b).astype(int)
    ok = (col >= 0) & (col < cols) & (row >= 0) & (row < rows) & (np.abs(depth) < max_depth) & \
         (float(np.dot(g.n, normal)) > 0.35)
    out = np.zeros(g.x.shape, bool)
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
# Access panels: (d0, d1, h0, h1, side, serrated)
ACCESS_PANELS = [
    (0.36, 1.05, 0.74, 1.08, 0, True),      # nose avionics bays
    (3.25, 4.05, 0.74, 1.14, 0, True),      # ammunition / avionics bay
    (4.75, 6.10, 1.40, 1.78, 0, True),      # engine bay access above the weapon bays
    (7.00, 7.75, 1.36, 1.68, 0, False),
    (2.10, 2.95, 1.30, 1.62, 0, False),     # cockpit side panel under the sill
]
STENCILS = [   # (centre, side, width texels, lines, seed)
    ((0, 1.50, 3.60), LEFT, 14, 3, 1), ((0, 1.50, 3.60), RIGHT, 14, 3, 2),
    ((0, 1.62, 6.00), LEFT, 9, 2, 3), ((0, 0.90, 7.55), LEFT, 12, 2, 4), ((0, 0.90, 7.55), RIGHT, 12, 2, 5),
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
        lines |= line_mask(z - d, g.hw)
        for off in (-0.04, 0.04):
            rivets |= line_mask(z - d - off, g.hw * 0.9) & (np.mod(y + np.abs(x), 0.11) < 1.0 / 32)
    if bone == "body_fuselage":
        for d0, d1, h0, h1, side, serr in ACCESS_PANELS:
            for s in ((LEFT, RIGHT) if side == 0 else (side,)):
                lines |= rect_outline(g, d0, d1, h0, h1, s, serrated=serr)
        # longitudinal joint along the lower side and the boom
        lines |= line_mask(y - 1.02, g.hw) & (z > 0.7) & (z < 4.30) & side_ok(g, 0)
        lines |= line_mask(y - 1.05, g.hw) & (z > 6.90) & (z < 10.6) & side_ok(g, 0)
    if bone.startswith("move_bayDoor"):
        side = LEFT if bone.endswith("L") else RIGHT
        out = (n[0] * side > 0.2)
        lines |= rect_outline(g, 4.36, 6.39, 0.76, 1.22, side, serrated=True) & out
        for d in (5.04, 5.72):
            lines |= line_mask(z - d, g.hw) & out & (y > 0.76) & (y < 1.22)
    if bone.startswith("move_gearDoor") and not bone.endswith("T"):
        side = LEFT if bone.endswith("L") else RIGHT
        lines |= rect_outline(g, 2.10, 3.00, 0.76, 1.20, side, serrated=True)
    col[lines] *= 0.62
    col[rivets & ~lines] *= 1.07

    # worn facet edges: the chines and folds catch light
    edge = g.edge_distance() < 0.5 / 32
    col[edge & ~lines] *= 1.08

    if bone == "body_pylon":
        # engine intakes: slanted slots on the pylon shoulders, with grille bars
        for s in (LEFT, RIGHT):
            k = (y - 2.18) / 0.36
            inside = (k > 0) & (k < 1) & (z > 4.90 + 0.55 * k) & (z < 6.05 + 0.55 * k) & side_ok(g, s)
            col[inside] = np.array([20, 21, 20]) * (1 + 0.25 * (np.mod(y[inside], 0.06) < 1.0 / 32))[..., None]
    if bone == "body_fuselage":
        # exhaust louvres low on the tail boom
        for s in (LEFT, RIGHT):
            slot = (y > 0.80) & (y < 0.98) & (z > 7.55) & (z < 9.35) & side_ok(g, s) & \
                   (np.mod(z + (y - 0.8) * 0.5, 0.13) < 0.06)
            col[slot] = np.array([18, 18, 17])
        for s in (LEFT, RIGHT):
            m = decal(g, (s * 0.45, 1.52, 9.00), TEXT_RIGHT[s], (0, 1, 0), (s, 0, 0), 0.034,
                      text_bitmap("U.S. ARMY", FONT5x7))
            col[m] = MARKING
    if bone == "body_fin":
        for s in (LEFT, RIGHT):
            m = decal(g, (s * 0.1, 2.75, 12.15), TEXT_RIGHT[s], (0, 1, 0), (s, 0, 0), 0.034,
                      text_bitmap("94-0327", FONT3x5))
            col[m] = MARKING
    if bone == "body_shroud":
        # subdued red warning ring around the fan duct, both sides
        r = np.hypot(z - 11.53, y - 1.35)
        ring = line_mask(r - 0.80, g.hw * 1.6) & side_ok(g, 0)
        col[ring] = np.array([120, 40, 34])
    for centre, side, wpx, nlines, seed in STENCILS:
        if bone != "body_fuselage":
            continue
        c = (side * 0.8, centre[1], centre[2])
        m = decal(g, c, TEXT_RIGHT[side], (0, 1, 0), (side, 0, 0), 1.0 / 32, stencil_bitmap(wpx, nlines, seed))
        col[m] = col[m] * 0.55
    return col


def interior(g, bone):
    col = np.broadcast_to(np.array(SOLID_RGBA["interior"][:3], float), g.P.shape).copy()
    col *= (1 + 0.05 * (vnoise(g.P, 0.3, 11) - 0.5))[..., None]
    col[g.edge_distance() < 0.5 / 32] *= 0.8
    return col


def seat(g, bone):
    col = np.broadcast_to(np.array(SOLID_RGBA["seat"][:3], float), g.P.shape).copy()
    col *= (1 + 0.08 * (vnoise(g.P, 0.06, 12) - 0.5))[..., None]
    # shoulder harness straps on the seat backs
    straps = (np.abs(np.abs(g.x) - 0.11) < 0.028) & (g.n[2] < -0.5)
    col[straps] = np.array([92, 88, 66])
    col[g.edge_distance() < 0.5 / 32] *= 0.75
    return col


def panel(g, bone):
    col = np.broadcast_to(np.array(SOLID_RGBA["panel"][:3], float), g.P.shape).copy()
    # rows of switches and their labels (1-texel dots)
    key = vnoise(g.P, 1.0 / 32, 13)
    dots = (key > 0.80) & (np.mod(g.y, 0.06) < 1.0 / 32)
    col[dots] = np.array([104, 106, 104])
    col[(key > 0.96) & ~dots] = np.array([140, 116, 40])
    return col


def well(g, bone):
    col = np.broadcast_to(np.array(SOLID_RGBA["well"][:3], float), g.P.shape).copy()
    col[np.mod(g.z, 0.25) < 1.0 / 32] *= 0.7                                # frames
    return col


SHADERS = {"hull": hull, "interior": interior, "seat": seat, "panel": panel, "well": well}


# ── MFD artwork (main and emissive) ───────────────────────────────────────────
def screen_art(art, w, h):
    """Returns (symbol mask, background mask) for an MFD page."""
    sym = np.zeros((h, w), bool)
    sym[0, :] = sym[-1, :] = sym[:, 0] = sym[:, -1] = True
    if art == "flight":
        cy = h // 2 + 2
        sym[cy, 3:w - 3] = True                                  # horizon
        for k in (-8, -4, 4, 8):                                 # pitch ladder
            sym[cy + k, w // 2 - 4:w // 2 + 5] = True
        sym[cy - 1:cy + 2, w // 2] = True                        # aircraft symbol
        sym[2, 3:w - 3:3] = True                                 # heading tape
        sym[4:h - 3:3, 2] = True                                 # speed tape
        sym[4:h - 3:3, w - 3] = True                             # altitude tape
    elif art == "map":
        sym[3:h - 2:6, 1:w - 1] = True                           # grid
        sym[1:h - 1, 3:w - 2:6] = True
        for i in range(h - 6):                                   # route
            sym[h - 4 - i, 6 + i // 2] = True
        sym[h // 2 - 1:h // 2 + 2, w // 2 - 1:w // 2 + 2] = True  # own ship
    else:
        sym[2:h - 2:2, 2:w - 2] = True                           # text lines
        sym[2:h - 2:2, 2:w - 2:4] = False
    return sym


def paint(atlas, out_main, out_emissive):
    W, H, D = atlas.W, atlas.H, atlas.D
    img = np.zeros((H, W, 4), float)
    emi = np.zeros((H, W, 4), float)
    for c in atlas.charts:
        if c.solid and c.mat == "screen":
            sym = screen_art(c.art, c.w, c.h)
            tile = np.zeros((c.h, c.w, 4))
            tile[...] = SOLID_RGBA["screen"]
            tile[sym, :3] = (70, 180, 100)
            img[c.y:c.y + c.h, c.x:c.x + c.w] = tile
            etile = np.zeros((c.h, c.w, 4))
            etile[..., :3] = (0, 26, 8)
            etile[..., 3] = 255
            etile[sym, :3] = (110, 255, 140)
            emi[c.y:c.y + c.h, c.x:c.x + c.w] = etile
        elif c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (255, 0, 255, 255))
            if c.mat in EMISSIVE_RGBA:
                emi[c.y:c.y + SOLID, c.x:c.x + SOLID] = EMISSIVE_RGBA[c.mat]
        else:
            g = Grid(c, D)
            rgb = SHADERS[c.mat](g, c.bone)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = rgb
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_main)
    Image.fromarray(np.clip(emi, 0, 255).astype(np.uint8), "RGBA").save(out_emissive)
