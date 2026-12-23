"""
Paints the Virginia-class texture from the UV atlas (tools/rah66/uv_atlas.py, shared with the
RAH-66, the Zumwalt and the Yamato).

Every texel of a painted chart is mapped back to its 3D position on the boat (metres: x =
half-breadth, port positive; y = height above the surfaced waterline; z = station d, metres aft
of the bow) and the finish is computed there, so the anechoic tile grid runs straight and
unbroken across the hull's facets: tile seams follow the boat's length (constant angle round
the hull) and its frames (constant station), so every seam is a straight texel row or column.
Matte near-black hull, a slightly lighter sail, white draft marks and side markings as in the
photos; no hull number at sea.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from paint import Grid, crisp, relief, straight, vnoise  # noqa: E402
from uv_atlas import SOLID  # noqa: E402

HULL = np.array([46, 47, 49], float)            # matte near-black anechoic coating
DOME = np.array([37, 38, 41], float)            # smooth GRP sonar dome
FOUL = np.array([92, 47, 41], float)            # red-brown anti-fouling under the waterline
SAIL = np.array([50, 51, 54], float)            # the sail reads a shade lighter in the photos
HATCH = np.array([56, 57, 60], float)           # smooth steel hatches (no tiles)
WAA = np.array([52, 54, 57], float)             # flat sonar array faces
MAST = np.array([86, 89, 93], float)
WHITE = np.array([206, 206, 200], float)
GREEN = np.array([42, 150, 92], float)          # green-tipped masts (photo)

SOLID_RGBA = {
    "dark": (16, 17, 18, 255), "metal": (62, 64, 67, 255), "missile": (176, 178, 172, 255),
    "hull": (40, 41, 43, 255), "sail": (46, 47, 50, 255), "hatch": (47, 48, 51, 255),
    "mast": (86, 89, 93, 255), "waa": (52, 54, 57, 255),
}

# geometry the painter needs (set by build_virginia before painting)
AXIS_H = 0.0
R_HULL = 5.18
SAIL_TOP = 0.0
TILE = 1.0                     # anechoic tile size along the boat (m): square with the tiles round it


def hash2(a, b, seed=0):
    h = np.sin(a * 12.9898 + b * 78.233 + seed * 37.719) * 43758.5453
    return h - np.floor(h)


def periodic(g, field, period, offset=0.0, keep=None):
    """Straight one-texel lines where ``field`` crosses offset + k * period (each snapped to a
    texel row or column of its chart when it runs along the chart's axes)."""
    q = (field - offset) / period
    k = np.round(q)
    out = np.zeros(field.shape, bool)
    for kk in np.unique(k):
        out |= straight(g, field, offset + kk * period, keep)
    return out


def hull_coords(g):
    """(station along, arc length round the hull from the top) of every texel, metres."""
    th = np.arctan2(g.x, g.y - AXIS_H)
    return g.z, th * R_HULL


RING = 32
DOME_END = 6.1                 # aft edge of the bow dome
WATERLINE = -0.15              # top of the anti-fouling paint (just under the surfaced waterline)
TILE_TH = 2 * math.pi / RING              # a tile across each hull facet


def tiles(g, base, keep=None, size=TILE, seed=0):
    """The anechoic tile grid: each tile its own faint tone, darker seams. Round the hull the
    seams lie on the facet edges and centre lines (two tiles per facet, about 0.68 m wide), and
    along it every ``size`` metres, so every seam is a straight line through its facet."""
    th = np.arctan2(g.x, g.y - AXIS_H)
    u = g.z
    iu, iv = np.floor(u / size), np.floor(th / TILE_TH)
    tone = 1 + 0.05 * (hash2(iu, iv, seed) - 0.5) * 2
    tone += 0.10 * (hash2(iu, iv, seed + 7) > 0.96)              # the odd newer, glossier tile
    col = np.broadcast_to(base, g.P.shape) * tone[..., None]
    col = col * (1 + 0.025 * (vnoise(g.P, 0.6, seed + 3) - 0.5))[..., None]
    # the coating goes on in moulded sheets and comes off in patches (photos of the class): sheets
    # of 4 x 2 tiles differ a little, a few were re-laid, a few tiles have gone to the primer
    bu, bv = np.floor(iu / 4), np.floor(iv / 2)
    sheet = hash2(bu, bv, seed + 21)
    col = col * (1 + 0.10 * (sheet - 0.5))[..., None]
    col = np.where((sheet > 0.94)[..., None], col * 1.20, col)
    lost = hash2(iu, iv, seed + 33) > 0.988
    col = np.where(lost[..., None], np.array([74.0, 71, 66]) * (0.9 + 0.2 * vnoise(g.P, 0.25, 23))[..., None], col)
    seams = periodic(g, u, size, keep=keep) | periodic(g, th, TILE_TH, keep=keep)
    col[seams] *= 0.88
    col[(np.abs(u / (4 * size) - np.round(u / (4 * size))) * 4 * size * g.D < 0.5)] *= 0.84
    return col


def wall_tiles(g, base, size, seed=0):
    """Tiles on a flat wall (the sail): seams level and vertical."""
    u = g.z if abs(g.n[2]) < 0.9 else g.x
    iu, iv = np.floor(u / size), np.floor(g.y / size)
    tone = 1 + 0.05 * (hash2(iu, iv, seed) - 0.5) * 2
    col = np.broadcast_to(base, g.P.shape) * tone[..., None]
    col = col * (1 + 0.025 * (vnoise(g.P, 0.6, seed + 3) - 0.5))[..., None]
    seams = periodic(g, u, size) | periodic(g, g.y, size)
    col[seams] *= 0.86
    return col


def arc_at(y):
    """Arc length round the hull (from the top) of the hull point at height y."""
    return math.acos(max(-1.0, min(1.0, (y - AXIS_H) / R_HULL))) * R_HULL


def side_marks(g, col):
    """White markings from the photos: a row of short dashes along each side just above the
    waterline, and draft-mark ladders at bow and stern. Placed in hull coordinates (station,
    arc round the hull), so every edge is a straight texel row or column."""
    u, v = hull_coords(g)
    av = np.abs(v)
    side = np.abs(g.n[0]) > 0.2
    v0 = arc_at(0.75)
    k = np.round((u - 12.0) / 4.5)
    dash = side & (np.abs(av - v0) < 0.10) & (np.abs(u - (12.0 + k * 4.5)) < 0.30) & (u > 11) & (u < 98)
    col[dash] = WHITE
    v_wl = arc_at(0.0)
    for d in (7.4, 101.5):
        band = side & (av > arc_at(1.3)) & (av < v_wl + 3.0)
        rail = straight(g, u, d - 0.32, band)
        rungs = periodic(g, av - v_wl, 0.5, keep=band & (np.abs(u - d) < 0.32))
        col[rail | rungs] = WHITE
    return col


def deck_fittings(g, col):
    """Flush fittings along the casing: retractable cleats and bitts in pairs with their white
    corner ticks, line-handling lockers, and flood slots low on the sides."""
    u, v = hull_coords(g)
    av = np.abs(v)
    t = 1.0 / g.D
    for d in (13.0, 19.4, 33.6, 44.5, 55.5, 66.5, 79.5, 90.5):
        box = (np.abs(u - d) < 0.42) & (np.abs(av - 3.0) < 0.30)
        col[box] *= 0.62
        col[box & (np.abs(av - 3.0) < 0.08)] *= 1.7      # the cleat's bar
        tick = (np.abs(np.abs(u - d) - 0.62) < t) & (np.abs(av - 3.0) < 0.14)
        col[tick] = WHITE * 0.8
    for d in (39.5, 50.0, 61.0, 73.0, 85.0):
        b = (np.abs(u - d) < 0.8) & (np.abs(av - 1.5) < 0.42)
        rim = b & ((np.abs(u - d) > 0.8 - t) | (np.abs(av - 1.5) > 0.42 - t))
        col[rim] *= 0.66
    k = np.round(u / 1.5)
    slot = (np.abs(u - k * 1.5) < 0.36) & (np.abs(av - arc_at(-2.6)) < 0.09) & (((u > 9) & (u < 19)) | ((u > 88) & (u < 97)))
    col[slot] *= 0.45
    return col


def safety_track(g, col):
    """Raised track down the deck centreline (one texel, lighter), forward and aft of the sail."""
    top = g.n[1] > 0.7
    on = top & (((g.z > 16.0) & (g.z < 20.5)) | ((g.z > 31.0) & (g.z < 99.0)))
    m = straight(g, g.x, 0.0, on)
    col[m] = col[m] * 1.45
    return col


def finish(g, col):
    """Paint boundaries and wear shared by everything on the hull: the smooth sonar dome, red
    anti-fouling with a scummed, salt-streaked band at the waterline, and grime running aft."""
    dome = g.z < DOME_END
    if dome.any():
        smooth = np.broadcast_to(DOME, g.P.shape) * (1 + 0.03 * (vnoise(g.P, 1.5, 21) - 0.5))[..., None]
        col[dome] = smooth[dome]
        col[straight(g, g.z, DOME_END)] = DOME * 0.7
    # long soft streaks along the hull: water marks and scuffed coating
    st = vnoise(g.P, (0.7, 0.5, 9.0), 31)
    col *= (1 + 0.13 * (st - 0.5))[..., None]
    low = g.y < WATERLINE
    k = np.clip((WATERLINE - g.y) / 5.0, 0, 1)
    red = np.broadcast_to(FOUL, g.P.shape) * (0.92 - 0.14 * k + 0.22 * (vnoise(g.P, (0.9, 0.6, 5.0), 33) - 0.5))[..., None]
    seams = periodic(g, g.z, TILE, keep=low) | periodic(g, np.arctan2(g.x, g.y - AXIS_H), TILE_TH, keep=low)
    red[seams] *= 0.92
    col[low] = red[low]
    # weed and salt at the waterline
    f = np.clip(1 - np.abs(g.y - WATERLINE) / 0.45, 0, 1) * vnoise(g.P, (0.4, 0.3, 1.2), 35) * 0.45
    col[...] = col * (1 - f[..., None]) + np.array([70, 72, 62]) * f[..., None]
    return col


def rescue_rings(g, col):
    """Seats of the escape trunks: the ring a rescue vehicle mates to, worn white."""
    if g.n[1] < 0.9:
        return col
    for d in ESCAPE:
        r = np.hypot(g.z - d, g.x)
        m = crisp(r, 1.05) & (vnoise(g.P, 0.3, 41) > 0.25)
        col[m] = col[m] * 0.55 + WHITE * 0.45
    return col


ESCAPE = (35.65, 76.7)


def hull(g):
    col = finish(g, tiles(g, HULL))
    col = side_marks(g, col)
    col = deck_fittings(g, safety_track(g, col))
    return rescue_rings(g, col)


def sail(g):
    col = wall_tiles(g, SAIL, 0.6, seed=11) if abs(g.n[1]) < 0.9 else np.broadcast_to(SAIL, g.P.shape) * 0.95
    side = np.abs(g.n[0]) > 0.6
    # conformal high-frequency sonar panels on both sides of the sail
    h = g.y - (AXIS_H + R_HULL)
    panel = side & (g.z > 22.8) & (g.z < 28.6) & (h > 1.4) & (h < 4.3)
    col[panel] = col[panel] * 1.08
    col *= (1 + 0.12 * (vnoise(g.P, (0.6, 5.0, 0.6), 37) - 0.5))[..., None]      # rain and salt runs
    # access doors: the bridge trunk door low on each side aft, and the mast doors in the roof
    door = side & (g.z > 28.9) & (g.z < 29.7) & (h > 0.7) & (h < 2.3)
    col[door & ((g.z < 28.9 + 1.1 / g.D) | (g.z > 29.7 - 1.1 / g.D) | (h < 0.7 + 1.1 / g.D) | (h > 2.3 - 1.1 / g.D))] *= 0.62
    edge = side & (straight(g, g.z, 22.8, (h > 1.4) & (h < 4.3)) | straight(g, g.z, 28.6, (h > 1.4) & (h < 4.3))
                   | straight(g, h, 1.4, (g.z > 22.8) & (g.z < 28.6)) | straight(g, h, 4.3, (g.z > 22.8) & (g.z < 28.6)))
    col[edge] *= 0.7
    if g.n[1] > 0.9:
        col = col * 0.92
        rim = 1.1 / g.D
        for d0, d1, w0, w1 in ROOF_DOORS:
            inside = (g.z > d0) & (g.z < d1) & (g.x > w0) & (g.x < w1)
            line = inside & ((g.z < d0 + rim) | (g.z > d1 - rim) | (g.x < w0 + rim) | (g.x > w1 - rim))
            col[inside] *= 0.94
            col[line] *= 0.62
    elif side.any():                                     # limber holes along the foot, a hand rail
        hole = side & (np.abs(h - 0.55) < 0.10) & (np.abs(g.z - np.round(g.z / 1.2) * 1.2) < 0.22)
        col[hole] *= 0.5
        rail = side & straight(g, h, 4.55)
        col[rail] *= 1.35
    return relief(g, col, lift=0.10)


ROOF_DOORS = [(22.0, 23.3, -0.75, 0.75)] + [(d, d + 0.75, w, w + 0.75) for d in (23.6, 24.45, 25.3, 26.15, 27.0, 27.85, 28.7)
                                            for w in (-0.8, 0.05)]      # bridge clamshell, then the mast doors


def hatch(g):
    col = np.broadcast_to(HATCH, g.P.shape) * (1 + 0.03 * (vnoise(g.P, 0.4, 5) - 0.5))[..., None]
    d = g.edge_distance()
    col[d < 1.0 / g.D] *= 0.68
    col[(d >= 1.0 / g.D) & (d < 2.0 / g.D)] *= 1.12
    low = g.y < WATERLINE
    if low.any():                                   # torpedo shutters and planes under the waterline
        col[low] = (np.broadcast_to(FOUL, g.P.shape) * 0.9)[low]
    return col


def waa(g):
    col = np.broadcast_to(WAA, g.P.shape) * (1 + 0.02 * (vnoise(g.P, 0.5, 9) - 0.5))[..., None]
    # the array face: three staves wide panels behind a smooth cover
    d = g.edge_distance()
    low = g.y < WATERLINE
    col[low] = col[low] * 0.35 + FOUL * 0.55
    col[periodic(g, g.z, 3.0)] *= 0.85
    col[d < 0.05] *= 0.75
    return col


def mast(g, bone):
    col = np.broadcast_to(MAST, g.P.shape) * (1 + 0.03 * (vnoise(g.P, 0.3, 4) - 0.5))[..., None]
    if "Photonics" in bone:
        col[g.y > SAIL_TOP + 6.4] = GREEN
    band = np.abs(g.y / 0.9 - np.round(g.y / 0.9)) * 0.9 * g.D < 0.5
    col[band] *= 0.8                                     # section joints
    return relief(g, col, lift=0.1)


def shader_for(bone, mat):
    if mat == "sail":
        return sail
    if mat == "hatch":
        return hatch
    if mat == "waa":
        return waa
    if mat == "mast":
        return lambda g: mast(g, bone)
    return hull


def paint(atlas, out_path):
    W, H, D = atlas.W, atlas.H, atlas.D
    img = np.zeros((H, W, 4), float)
    img[..., :3] = HULL
    img[..., 3] = 255
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (255, 0, 255, 255))
        else:
            g = Grid(c, D)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = shader_for(c.bone, c.mat)(g)
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_path)
