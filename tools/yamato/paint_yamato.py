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
    "red": (128, 48, 42, 255), "metal": (78, 81, 84, 255), "bronze": (176, 142, 78, 255),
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
    lines |= periodic(z, 10.5, 3.0, g) & (y > 0.3) & side            # plate butts
    for h in (2.6, 5.2):
        lines |= straight(g, y, h, (z > 8) & (z < 258) & side)        # strakes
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
    return col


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


QD_LINO = [  # red-brown linoleum strips on the aircraft deck (port; starboard mirrored): (d0, w0, d1, w1, half width)
    (205.0, 15.8, 235.5, 11.6, 0.55)]
QD_RAILS = [  # aircraft-handling rails, (d0, w0, d1, w1) port side
    (202.0, 13.7, 236.0, 9.6), (202.0, 13.0, 236.0, 9.0),
    (218.0, 0.0, 236.5, 8.2), (218.0, 0.0, 236.5, -8.2), (226.0, 13.2, 226.0, -13.2), (213.0, 13.2, 213.0, -13.2)]


def _segment_dist(x, z, a, b):
    (d0, w0), (d1, w1) = a, b
    vz, vx = d1 - d0, w1 - w0
    L = vz * vz + vx * vx or 1e-9
    t = np.clip(((z - d0) * vz + (x - w0) * vx) / L, 0, 1)
    return np.hypot(z - (d0 + t * vz), x - (w0 + t * vx))


def steel_deck(g):
    x, z = g.x, g.z
    col = finish(g, STEEL_DECK, 0.8)
    lines = periodic(z, 6.0, 0.0, g) | periodic(x, 2.0, 1.0, g)
    col[lines] *= 0.9
    if np.median(z) > 150:                       # aircraft deck
        for d0, w0, d1, w1, hw in QD_LINO:
            for s in (1, -1):
                m = _segment_dist(x, z, (d0, s * w0), (d1, s * w1)) < hw
                col[m] = LINO * (1 + 0.04 * (vnoise(g.P, 0.6, 7)[m] - 0.5))[..., None]
        for d0, w0, d1, w1 in QD_RAILS:
            for s in (1, -1):
                m = _segment_dist(x, z, (d0, s * w0), (d1, s * w1)) < 0.09
                col[m] = RAIL
    return col


def superstructure(g):
    x, y, z = g.x, g.y, g.z
    col = finish(g, KURE)
    wall = np.abs(g.n[1]) < 0.5
    col[periodic(y, 2.4, 0.4, g) & wall] *= 0.92                         # deck lines
    # bridge windows on the tower (bands measured on the profile)
    for h0, h1 in ((21.6, 22.4), (27.0, 27.6), (32.7, 33.3)):
        band = wall & (y > h0) & (y < h1) & (z > 125.5) & (z < 140.0)
        along = np.where(np.abs(g.n[0]) > 0.5, z, x)
        col[band & (np.abs(((along / 1.1) % 1) - 0.5) < 0.32)] = WINDOW
    # portholes round the deckhouses
    col[dots(g, np.where(np.abs(g.n[0]) > 0.5, z, x), y, 0.0, 2.6, 8.6, 0.16, wall & (y < 9.6))] = PORT
    col[dots(g, np.where(np.abs(g.n[0]) > 0.5, z, x), y, 1.3, 2.6, 11.6, 0.16, wall & (y > 10.2) & (y < 12.6))] = PORT
    # funnel cap grille (upward faces above the trunk)
    top = (g.n[1] > 0.6) & (y > 29.4) & (z > 145) & (z < 162)
    col[top] = DARK
    grille = top & (periodic(z, 0.9, 0.0, g) | periodic(x, 0.9, 0.0, g))
    col[grille] = (70, 72, 74)
    return col


def turret(g):
    x, y, z = g.x, g.y, g.z
    col = finish(g, KURE)
    lines = periodic(z, 3.0, 0.0, g) | periodic(y, 1.5, 0.0, g)
    col[lines & (np.abs(g.n[1]) < 0.5)] *= 0.9
    col[g.n[1] > 0.6] *= 1.03
    return col


def plain(g):
    return finish(g, KURE)


def dark_grey(g):
    return finish(g, KURE_DARK, 0.6)


SUPER = ("deckhouse", "tower", "funnel", "aftStructure", "move_director", "move_directorAft", "secPedestal",
         "barbette", "aa127", "aa25Tubs")


def shader_for(bone, mat):
    if mat == "wood":
        return wood
    if mat == "steel":
        return steel_deck
    if bone == "hull":
        return hull
    if bone.startswith("move_turret") or bone.startswith("move_sec"):
        return turret
    if bone.startswith(SUPER):
        return superstructure
    if bone.startswith(("move_catapult", "catapult", "craneAircraft", "move_crane")):
        return dark_grey
    return plain


def paint(atlas, out_path):
    W, H, D = atlas.W, atlas.H, atlas.D
    img = np.zeros((H, W, 4), float)
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (255, 0, 255, 255))
        else:
            g = Grid(c, D)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = shader_for(c.bone, c.mat)(g)
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_path)
