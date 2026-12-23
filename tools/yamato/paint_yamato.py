"""
Paints the Yamato texture from the UV atlas (tools/rah66/uv_atlas.py, shared with the RAH-66
and the Zumwalt).

Every texel of a painted chart is mapped back to its 3D position on the ship (metres:
x = half-breadth, port positive; y = height above the waterline; z = station d, metres aft of
the bow), and the finish is computed there, so seams and planking run on across charts.
Colours follow the 7 April 1945 line drawing: Kure arsenal grey topsides and superstructure,
pale hinoki planking amidships, grey steel forecastle and aircraft deck with the
aircraft-handling rails and red-brown linoleum strips, red-brown below the waterline (no
boot-topping band in the drawing).
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from paint import Grid, relief, straight, vnoise  # noqa: E402
from uv_atlas import SOLID  # noqa: E402

KURE = np.array([108, 112, 116], float)         # Kure arsenal grey
KURE_DARK = np.array([88, 92, 96], float)
STEEL_DECK = np.array([96, 100, 104], float)
HINOKI = np.array([192, 162, 114], float)        # oiled hinoki planking (1/10 model, Kure)
LINO = np.array([132, 74, 58], float)            # red-brown linoleum strips (aircraft deck)
RAIL = np.array([46, 48, 50], float)
DARK = np.array([36, 38, 40], float)
WINDOW = np.array([30, 36, 42], float)
PORT = np.array([44, 47, 50], float)

SOLID_RGBA = {
    "red": (128, 48, 42, 255), "metal": (66, 69, 72, 255), "bronze": (176, 142, 78, 255),
    "canvas": (176, 160, 116, 255), "gold": (214, 172, 58, 255), "dark": (34, 36, 38, 255),
    "gun": (86, 90, 94, 255), "green": (52, 78, 52, 255), "paint": (108, 112, 116, 255),
    "wood": (192, 162, 114, 255), "tub": (104, 108, 112, 255), "steel": (96, 100, 104, 255), "glass": (40, 48, 56, 255),
}


def finish(g, base, variation=1.0):
    """Base colour with soft panel-to-panel variation, fine grain and sun-faded upper faces."""
    P = g.P
    shade = 1 + variation * (0.035 * (vnoise(P, (3.0, 2.5, 6.0), 1) - 0.5) * 2
                             + 0.015 * (vnoise(P, 0.4, 2) - 0.5) * 2)
    shade += 0.03 * max(0.0, g.n[1] - 0.5)
    return np.broadcast_to(base, P.shape) * shade[..., None]


def periodic(field, period, offset, g):
    """One-texel lines where ``field`` crosses offset + k * period."""
    q = (field - offset) / period
    f = q - np.round(q)
    gy, gx = np.gradient(field)
    thr = 0.5 * np.maximum(np.abs(gx), np.abs(gy)) / period
    return np.abs(f) < np.maximum(thr, 1e-9)


def dots(g, u, v, u0, du, v0, r, keep=None):
    """Round dots (portholes) of radius r on the line v = v0, every du along u."""
    k = np.round((u - u0) / du)
    m = np.hypot(u - (u0 + k * du), v - v0) < r
    return m if keep is None else m & keep


# ── shaders ───────────────────────────────────────────────────────────────────
def hull(g):
    x, y, z = g.x, g.y, g.z
    col = finish(g, KURE)
    side = np.abs(g.n[0]) > 0.3
    lines = np.zeros(x.shape, bool)
    # plate butts and strakes: straight bands of fixed width (vertical and level on the side)
    lines |= (np.abs(((z - 3.0) / 10.5 + 0.5) % 1 - 0.5) * 10.5 < 0.05) & (y > 0.3) & side
    for h in (2.6, 5.2):
        lines |= (np.abs(y - h) < 0.05) & (z > 8) & (z < 258) & side
    col[lines] *= 0.9
    # portholes: forward and aft of the armoured citadel; square scuttles along the upper side
    keep = side & (((z > 14) & (z < 70)) | ((z > 205) & (z < 258)))
    col[dots(g, z, y, 0.0, 3.2, 3.2, 0.32, keep)] *= 1.14       # brass-rimmed scuttles
    col[dots(g, z, y, 0.0, 3.2, 3.2, 0.2, keep)] = PORT
    col[side & (np.abs(y - 3.62) < 0.05) & (np.abs(z - np.round(z / 3.2) * 3.2) < 0.25) & keep] *= 0.72   # rain eyebrows
    fittings(g, col, side)
    sq = side & (np.abs(y - 4.4) < 0.18) & (np.abs(((z - 1.5) / 6.0) - np.round((z - 1.5) / 6.0)) * 6.0 < 0.18)
    col[sq & (z > 10) & (z < 255)] = PORT
    # recessed panel aft on each side (drawn as a rounded box under the aircraft deck)
    rec = side & (z > 210.5) & (z < 243.5) & (y > 3.6) & (y < 6.6)
    col[rec] = col[rec] * 0.78
    edge = side & (((np.abs(z - 210.5) < 0.1) | (np.abs(z - 243.5) < 0.1)) & (y > 3.6) & (y < 6.6)
                   | ((np.abs(y - 3.6) < 0.1) | (np.abs(y - 6.6) < 0.1)) & (z > 210.5) & (z < 243.5))
    col[edge] *= 0.7
    # draft marks at bow and stern (white ticks above the waterline)
    for d in (11.0, 247.0):
        m = side & (np.abs(z - d) < 0.15) & (y > 0.2) & (y < 2.8) & (periodic(y, 0.6, 0.0, g) | (np.abs(((y / 0.6) % 1) - 0.25) < 0.2))
        col[m] = (205, 205, 200)
    return weathered(g, col, side)


def raised(g, col, m, k=0.17):
    """A raised strip or pipe: lit where ``m`` is, with its shadow on the texel beside it."""
    shadow = (np.roll(m, 1, axis=0) | np.roll(m, 1, axis=1)) & ~m
    col[shadow] *= 1 - k
    col[m] *= 1 + k


def fittings(g, col, side):
    """What clutters the real ship's side (1/10 model at Kure): the degaussing cable along the
    upper hull with its clips, overboard pipes down to the waterline, the upper edge of the
    armour belt, boat-boom and accommodation-ladder gear."""
    y, z = g.y, g.z
    run = (z > 16) & (z < 250) & side
    raised(g, col, run & (np.abs(y - 4.9) < 0.07))
    raised(g, col, run & (np.abs(y - 5.12) < 0.05))
    col[run & (np.abs(y - 5.0) < 0.2) & (np.abs(z - np.round(z / 2.1) * 2.1) < 0.06)] *= 0.72
    k = np.round((z - 9.0) / 13.7)
    pipe = side & (np.abs(z - 9.0 - k * 13.7) < 0.10) & (y > 0.5) & (y < 4.6) & (z > 60) & (z < 215)
    raised(g, col, pipe)
    belt = side & (z > 72) & (z < 205)
    raised(g, col, belt & (np.abs(y - 1.75) < 0.06), 0.12)
    col[belt & (y < 1.75) & (np.abs(z - np.round(z / 5.9) * 5.9) < 0.05)] *= 0.84     # armour plate butts
    for d in (100.0, 170.0):                             # boat booms stowed along the side
        raised(g, col, side & (np.abs(y - 3.75) < 0.11) & (np.abs(z - d) < 6.5), 0.2)
    for d in (84.0, 152.0, 196.0):                       # entry ports
        door = side & (np.abs(z - d) < 0.55) & (y > 2.3) & (y < 4.2)
        col[door] *= 0.9
        col[door & ((np.abs(np.abs(z - d) - 0.5) < 0.06) | (y < 2.4) | (y > 4.1))] *= 0.72


RUST = np.array([112.0, 66.0, 42.0])


def weathered(g, col, side):
    """Months at Kure and at sea: rust runs straight down from the scuppers and the hawse pipe,
    paler salt streaks between them, and a scum line above the boot top. Every streak keeps one
    width and fades toward its foot."""
    y, z = g.y, g.z
    pitch, half = 5.25, 0.14
    k = np.round((z - 2.0) / pitch)
    r = hash2(k, np.sign(g.x), 41)
    top = np.where(r > 0.5, 5.9, 4.2)
    length = 1.2 + 2.6 * hash2(k, np.sign(g.x), 42)
    run = side & (np.abs(z - (2.0 + k * pitch)) < half) & (y < top) & (y > top - length) & (z > 20) & (z < 256)
    fade = np.clip((y - (top - length)) / length, 0, 1)
    rusty = r > 0.35
    tint = np.where(rusty[..., None], RUST, np.array([146.0, 148.0, 146.0]))
    col = np.where(run[..., None], col + (tint - col) * (np.where(rusty, 0.42, 0.25) * fade)[..., None], col)
    hawse = side & (np.abs(z - 13.5) < 0.4) & (y > 1.2) & (y < 6.8)
    col = np.where(hawse[..., None], col + (RUST - col) * (0.5 * np.clip((y - 1.2) / 5.6, 0, 1))[..., None], col)
    band = np.clip(1 - np.abs(y - 0.7) / 0.6, 0, 1) * (0.5 + vnoise(g.P, (1.5, 0.5, 1.5), 43)) * side * (y > 0.3)
    return col + (np.array([126.0, 122.0, 108.0]) - col) * (0.28 * band)[..., None]


def wood(g):
    x, z = g.x, g.z
    plank = np.floor(x / 0.25)
    shade = 1 + 0.06 * (vnoise(np.stack([plank, np.zeros_like(plank), np.floor((z + plank * 1.7) / 6.0)], -1),
                                1.0, 5) - 0.5)
    col = np.broadcast_to(HINOKI, g.P.shape) * shade[..., None]
    col = col * (1 + 0.02 * (vnoise(g.P, 0.8, 6) - 0.5))[..., None]
    seams = periodic(x, 0.25, 0.0, g)
    butt = np.abs(((z + plank * 1.7) / 6.0) - np.round((z + plank * 1.7) / 6.0)) * 6.0 < 0.06
    col[seams | butt] *= 0.88              # soft: thin dark seams shimmer at a distance
    # scrubbed lanes and damp patches, caulked margin plank round every fitting
    col *= (1 - 0.10 * np.clip((vnoise(g.P, (2.2, 1.0, 7.0), 15) - 0.6) * 4, 0, 1))[..., None]
    e = g.edge_distance()
    col[e < 0.4] *= 0.90
    col[np.abs(e - 0.4) * g.D < 0.5] *= 0.74
    k = np.round(z / 4.2)
    vent = (np.abs(z - k * 4.2) < 0.10) & (np.abs(np.abs(x) - 5.0) < 0.10)
    col[vent] *= 0.5                                     # deck prisms
    return col


def plate_cells(u, v, pu, pv, stagger=0.5):
    """Plate index (iu, iv) and in-plate coordinates for plates pu x pv, alternate rows staggered."""
    iv = np.floor(v / pv)
    uu = u + stagger * pu * (iv % 2)
    iu = np.floor(uu / pu)
    return iu, iv, uu - iu * pu, v - iv * pv


def hash2(a, b, seed=0):
    """Cheap per-cell pseudo-random number in [0, 1)."""
    h = np.sin(a * 12.9898 + b * 78.233 + seed * 37.719) * 43758.5453
    return h - np.floor(h)


def plating(g, col, u, v, pu, pv, tone=0.06, seam=0.8, rivet=0.75, seed=0):
    """Riveted plating on ``col``: each plate its own tone, dark welded seams, and a row of
    rivets just inside every seam."""
    iu, iv, fu, fv = plate_cells(u, v, pu, pv)
    col *= (1 + tone * (hash2(iu, iv, seed) - 0.5) * 2)[..., None]
    t = 0.035
    seams = (fu < t) | (fu > pu - t) | (fv < t) | (fv > pv - t)
    col[seams] *= seam
    r = 0.045
    near_u = np.minimum(fu, pu - fu)
    near_v = np.minimum(fv, pv - fv)
    along_u = np.abs(((fu / 0.3) % 1) - 0.5) * 0.3
    along_v = np.abs(((fv / 0.3) % 1) - 0.5) * 0.3
    riv = ((np.abs(near_v - 0.13) < r) & (along_u < r)) | ((np.abs(near_u - 0.13) < r) & (along_v < r))
    col[riv & ~seams] *= rivet
    col[riv & ~seams] += 18
    return col


def steel_deck(g):
    """Riveted steel deck plating (forecastle and quarterdeck), worn along the walkways."""
    x, z = g.x, g.z
    col = finish(g, STEEL_DECK, 0.6)
    col = plating(g, col, z, x, 3.0, 1.5, tone=0.07, seam=0.72, seed=3)
    # anti-slip diamond pattern and wear where the crew walks
    diamonds = (np.abs(((z + x) / 0.18) % 1 - 0.5) < 0.08) | (np.abs(((z - x) / 0.18) % 1 - 0.5) < 0.08)
    col[diamonds] *= 0.95
    wear = vnoise(g.P, (2.0, 1.0, 2.0), 9)
    col *= (1 - 0.08 * np.clip((wear - 0.55) * 4, 0, 1))[..., None]
    lane = np.abs(x) < 1.6
    col[lane] *= 1.06
    e = g.edge_distance()
    col[e < 0.35] *= 0.86                                # waterway along the deck edge
    col[np.abs(e - 0.35) * g.D < 0.5] *= 0.8
    return col


def walls_and_roofs(g, col, seed):
    """Plating on walls (along the wall x height) and roofs (deck-coloured, plated)."""
    x, y, z = g.x, g.y, g.z
    wall = np.abs(g.n[1]) < 0.5
    along = np.where(np.abs(g.n[0]) > 0.5, z, x)
    out = col.copy()
    pw = plating(g, col.copy(), along, y, 2.4, 1.2, tone=0.06, seam=0.82, seed=seed)
    pr = plating(g, np.broadcast_to(STEEL_DECK, g.P.shape) * 1.0, z, x, 2.4, 1.2, tone=0.05, seam=0.8, seed=seed + 1)
    roof = g.n[1] > 0.6
    out[wall] = pw[wall]
    out[roof] = pr[roof]
    return out, wall, along


def superstructure(g, doors=False):
    x, y, z = g.x, g.y, g.z
    col = finish(g, KURE)
    col, wall, along = walls_and_roofs(g, col, 11)
    # watertight doors at each deck level (every ~9 m along the walls)
    for h0 in ():
        k = np.round((along - 2.0) / 9.0)
        door = wall & (y > h0) & (y < h0 + 1.9) & (np.abs(along - (2.0 + k * 9.0)) < 0.45)
        col[door] = col[door] * 0.7
        frame = wall & (y > h0) & (y < h0 + 2.0) & (np.abs(np.abs(along - (2.0 + k * 9.0)) - 0.5) < 0.06)
        col[frame] *= 0.6
    wall_fittings(g, col, wall, along)
    # bridge windows on the tower (bands measured on the profile)
    tower = (z > 124.5) & (z < 141.0) & (y > 17.0)
    # light frame round each window band, dark glass panes with mullions
    for h0, h1 in ((21.6, 22.4), (27.0, 27.6), (32.7, 33.3)):
        frame = wall & tower & (y > h0 - 0.12) & (y < h1 + 0.12)
        col[frame] = col[frame] * 1.12
        band = wall & tower & (y > h0) & (y < h1) & (np.abs(g.n[1]) < 0.3)
        pane = band & (np.abs(((along / 1.1) % 1) - 0.5) < 0.40)
        col[pane] = WINDOW + 18 * (y[pane, None] - h0) / (h1 - h0)
    # a dark line along the top of every tier, and paler sun-lit tier roofs
    for h1 in (18.6, 26.4, 28.0, 34.1):
        col[wall & tower & (y > h1 - 0.12) & (y < h1)] *= 0.72
    col[tower & (g.n[1] > 0.6)] *= 1.06
    # portholes round the deckhouses
    col[dots(g, np.where(np.abs(g.n[0]) > 0.5, z, x), y, 0.0, 2.6, 8.6, 0.16, wall & (y < 9.6))] = PORT
    col[dots(g, np.where(np.abs(g.n[0]) > 0.5, z, x), y, 1.3, 2.6, 11.6, 0.16, wall & (y > 10.2) & (y < 12.6))] = PORT
    # soot on the funnel's upper trunk
    funnel = (z > 143) & (z < 166) & (y > 21.0) & (np.abs(x) < 7.5)
    soot = np.clip((y - 25.0) / 5.0, 0, 1) * funnel
    col *= (1 - 0.45 * soot)[..., None]
    # funnel cap: plain black
    cap = (g.n[1] > 0.3) & (y > 27.0) & (z > 143) & (z < 166) & (np.abs(x) < 7.5)
    ring = funnel & wall & ((np.abs(y - 24.2) < 0.08) | (np.abs(y - 27.2) < 0.08))
    raised(g, col, ring)                                 # jackstays round the funnel casing
    steam = funnel & wall & (np.abs(along - np.round(along / 2.6) * 2.6) < 0.11)
    raised(g, col, steam, 0.14)                          # steam pipes up the casing
    col = relief(g, col, lift=0.13, foot=1.4)
    col[cap] = (22, 22, 24)
    return col


def wall_fittings(g, col, wall, along):
    """Lockers, ladders, cable trunks and vent grilles on the larger superstructure walls: each
    straight, laid out by a hash of its bay so no two bays match."""
    if not wall.any():
        return
    y, D = g.y, g.D
    y0, y1 = float(y.min()), float(y.max())
    width = float(along.max() - along.min())
    if y1 - y0 < 1.9 or width < 2.6:
        return
    e = g.edge_distance() > 0.3
    bay = 3.4
    k = np.floor(along / bay)
    f = along - k * bay
    r = hash2(k, np.round(y0 * 2), 51)
    h = y - y0
    ladder = wall & e & (r < 0.28) & (np.abs(f - 1.0) < 0.27)
    rung = (np.floor(h * D) % 3 == 0)
    col[ladder & (rung | (np.abs(f - 1.0) > 0.18))] *= 1.20
    col[ladder & ~rung & (np.abs(f - 1.0) <= 0.18)] *= 0.86
    door = wall & e & (r >= 0.28) & (r < 0.52) & (np.abs(f - 1.6) < 0.46) & (h > 0.35) & (h < 2.15)
    rim = door & ((np.abs(f - 1.6) > 0.36) | (h < 0.45) | (h > 2.05))
    col[door] *= 0.86
    col[rim] *= 0.76
    col[door & (np.abs(f - 1.9) < 0.06) & (np.abs(h - 1.2) < 0.12)] *= 1.6            # dog lever
    grille = wall & e & (r >= 0.52) & (r < 0.72) & (np.abs(f - 1.7) < 0.55) & (h > 0.9) & (h < 1.7)
    col[grille] *= np.where(np.floor(h * D) % 2 == 0, 0.62, 0.98)[grille][:, None]
    raised(g, col, wall & e & (r >= 0.72) & (np.abs(f - 0.8) < 0.07))                  # cable trunk


def turret(g):
    col = finish(g, KURE)
    col, wall, along = walls_and_roofs(g, col, 21)
    e = g.edge_distance()
    big = float(e.max()) > 1.2
    if g.n[1] > 0.6 and big:                             # roof: bolted armour plates, hatches
        ring = np.abs(e - 0.35) * g.D < 0.5
        col[ring & ((g.ix + g.iy) % 4 == 0)] *= 0.62
        cx, cz = float(g.x[e == e.max()].mean()), float(g.z[e == e.max()].mean())
        for dx, dz in ((-1.6, 0.0), (1.6, 0.0)):
            q = np.hypot(g.x - cx - dx, g.z - cz - dz)
            col[q < 0.5] *= 1.08
            col[np.abs(q - 0.5) * g.D < 0.6] *= 0.62
    elif wall.any() and big:                             # sides: ladder and rows of bolts
        mid = float(along[e == e.max()].mean())
        lad = np.abs(along - mid) < 0.27
        col[lad & (np.floor(g.y * g.D) % 3 == 0) & (e > 0.2)] *= 1.22
        col[(np.abs(e - 0.3) * g.D < 0.5) & ((g.ix + g.iy) % 4 == 0)] *= 0.66
    return relief(g, col, lift=0.13, foot=0.9)


GUNMETAL = np.array([66.0, 69.0, 72.0])


def barrel(g, along_axis):
    """Gun barrel: dark blued steel shaded round the bore, reinforcing hoops, a darker muzzle."""
    a = g.z if along_axis == "z" else g.x
    col = np.broadcast_to(GUNMETAL, g.P.shape).copy()
    # round shading: lit on top, darker underneath
    col *= (0.82 + 0.3 * np.clip(g.n[1], -1, 1) * 0.5 + 0.12)[..., None]
    col *= (1 + 0.03 * (vnoise(g.P, 0.5, 31) - 0.5))[..., None]
    hoops = np.abs(((a / 2.2) % 1) - 0.5) * 2.2 < 0.06
    col[hoops] *= 0.78
    return col


def plain(g):
    return relief(g, finish(g, KURE), lift=0.12, foot=0.8)


def dark_grey(g):
    return finish(g, KURE_DARK, 0.6)


SUPER = ("deckhouse", "tower", "funnel", "aftStructure", "move_director", "move_directorAft", "secPedestal",
         "barbette", "aa127", "aa25Tubs")


def shader_for(bone, mat):
    if "Tube" in bone:
        return lambda g: barrel(g, "z")
    if bone.startswith(("move_aa127", "move_aa25_")) and bone.endswith("Guns"):
        return lambda g: barrel(g, "x")
    if mat == "wood":
        return wood
    if mat == "steel":
        return steel_deck
    if bone == "hull":
        return hull
    if bone.startswith(("move_turret", "move_sec", "move_aa127", "move_aa25_")):
        return turret
    if bone.startswith(("deckhouse", "tower", "aftStructure")):
        return lambda g: superstructure(g, doors=True)
    if bone.startswith(SUPER):
        return superstructure
    return plain


def paint(atlas, out_path):
    W, H, D = atlas.W, atlas.H, atlas.D
    img = np.zeros((H, W, 4), float)
    img[..., :3] = KURE                 # fully opaque: no see-through texels at chart edges
    img[..., 3] = 255
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (255, 0, 255, 255))
        else:
            g = Grid(c, D)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = shader_for(c.bone, c.mat)(g)
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_path)
