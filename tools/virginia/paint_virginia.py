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
from paint import Grid, crisp, straight, vnoise  # noqa: E402
from uv_atlas import SOLID  # noqa: E402

HULL = np.array([40, 41, 43], float)            # matte near-black anechoic coating
SAIL = np.array([46, 47, 50], float)            # the sail reads a shade lighter in the photos
HATCH = np.array([47, 48, 51], float)           # smooth steel hatches (no tiles)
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
TILE = 0.68                    # anechoic tile size along the boat (m): square with the tiles round it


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


RING = 24
TILE_TH = 2 * math.pi / (2 * RING)        # two tiles across each hull facet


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
    seams = periodic(g, u, size, keep=keep) | periodic(g, th, TILE_TH, keep=keep)
    col[seams] *= 0.72
    return col


def wall_tiles(g, base, size, seed=0):
    """Tiles on a flat wall (the sail): seams level and vertical."""
    u = g.z if abs(g.n[2]) < 0.9 else g.x
    iu, iv = np.floor(u / size), np.floor(g.y / size)
    tone = 1 + 0.05 * (hash2(iu, iv, seed) - 0.5) * 2
    col = np.broadcast_to(base, g.P.shape) * tone[..., None]
    col = col * (1 + 0.025 * (vnoise(g.P, 0.6, seed + 3) - 0.5))[..., None]
    seams = periodic(g, u, size) | periodic(g, g.y, size)
    col[seams] *= 0.72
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
        rail = band & (np.abs(u - (d - 0.32)) < 0.05)
        q = (av - v_wl) / 0.3
        rungs = band & (np.abs(u - d) < 0.32) & (np.abs(q - np.round(q)) * 0.3 < 0.05)
        col[rail | rungs] = WHITE
    return col


def safety_track(g, col):
    """Raised track down the deck centreline (one texel, lighter), forward and aft of the sail."""
    top = g.n[1] > 0.7
    on = top & (((g.z > 16.0) & (g.z < 20.5)) | ((g.z > 31.0) & (g.z < 99.0)))
    m = straight(g, g.x, 0.0, on)
    col[m] = col[m] * 1.45
    return col


def hull(g):
    col = tiles(g, HULL)
    col = side_marks(g, col)
    col = safety_track(g, col)
    return col


def sail(g):
    col = wall_tiles(g, SAIL, 0.6, seed=11) if abs(g.n[1]) < 0.9 else np.broadcast_to(SAIL, g.P.shape) * 0.95
    side = np.abs(g.n[0]) > 0.6
    # conformal high-frequency sonar panels on both sides of the sail
    h = g.y - (AXIS_H + R_HULL)
    panel = side & (g.z > 22.8) & (g.z < 28.6) & (h > 1.4) & (h < 4.3)
    col[panel] = col[panel] * 1.08
    edge = side & (straight(g, g.z, 22.8, (h > 1.4) & (h < 4.3)) | straight(g, g.z, 28.6, (h > 1.4) & (h < 4.3))
                   | straight(g, h, 1.4, (g.z > 22.8) & (g.z < 28.6)) | straight(g, h, 4.3, (g.z > 22.8) & (g.z < 28.6)))
    col[edge] *= 0.7
    roof = g.n[1] > 0.9
    col[roof] *= 0.9
    return col


def hatch(g):
    col = np.broadcast_to(HATCH, g.P.shape) * (1 + 0.03 * (vnoise(g.P, 0.4, 5) - 0.5))[..., None]
    d = g.edge_distance()
    col[d < 0.03] *= 0.8
    return col


def waa(g):
    col = np.broadcast_to(WAA, g.P.shape) * (1 + 0.02 * (vnoise(g.P, 0.5, 9) - 0.5))[..., None]
    d = g.edge_distance()
    col[d < 0.05] *= 0.75
    return col


def mast(g, bone):
    col = np.broadcast_to(MAST, g.P.shape) * (1 + 0.03 * (vnoise(g.P, 0.3, 4) - 0.5))[..., None]
    if "Photonics" in bone:
        col[g.y > SAIL_TOP + 6.4] = GREEN
    return col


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
