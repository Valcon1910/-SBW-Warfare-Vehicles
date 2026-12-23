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
from paint import Grid, straight, vnoise  # noqa: E402
from uv_atlas import SOLID  # noqa: E402

KURE = np.array([108, 112, 116], float)         # Kure arsenal grey
KURE_DARK = np.array([88, 92, 96], float)
STEEL_DECK = np.array([96, 100, 104], float)
HINOKI = np.array([200, 184, 146], float)        # pale hinoki planking
LINO = np.array([132, 74, 58], float)            # red-brown linoleum strips (aircraft deck)
RAIL = np.array([46, 48, 50], float)
DARK = np.array([36, 38, 40], float)
WINDOW = np.array([30, 36, 42], float)
PORT = np.array([44, 47, 50], float)

SOLID_RGBA = {
    "red": (128, 48, 42, 255), "metal": (66, 69, 72, 255), "bronze": (176, 142, 78, 255),
    "canvas": (176, 160, 116, 255), "gold": (214, 172, 58, 255), "dark": (34, 36, 38, 255),
    "gun": (86, 90, 94, 255), "green": (52, 78, 52, 255), "paint": (108, 112, 116, 255),
    "wood": (200, 184, 146, 255), "tub": (104, 108, 112, 255), "steel": (96, 100, 104, 255), "glass": (40, 48, 56, 255),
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
    col[dots(g, z, y, 0.0, 3.2, 3.2, 0.2, keep)] = PORT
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
    col[seams | butt] *= 0.82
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
    col[(g.n[1] > 0.3) & (y > 27.0) & (z > 143) & (z < 166) & (np.abs(x) < 7.5)] = (22, 22, 24)
    return col


def turret(g):
    col = finish(g, KURE)
    col, wall, along = walls_and_roofs(g, col, 21)
    return col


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
    return finish(g, KURE)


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
