#!/usr/bin/env python3
"""
Generates the jet ski: a smooth lofted Bedrock poly_mesh model (SBW bedrock vehicle format, the
same pipeline as the RAH-66 and the Zumwalt), its painted texture atlas and a Blockbench project.

Shape after a modern sit-down personal watercraft (reference photo): a sharp V bow that
rises at the nose, flat planing bottom toward the stern, flared chines,
a big hood sweeping up to the handlebar cowl, footwells either side of
a long stepped two-up seat, a rear deck with a gear rack, and a low swim platform over the jet
pump with its steerable nozzle. Style follows Superb Warfare's vehicles: a muted military
palette (olive drab, dark grey, worn black rubber, scuffed metal) with detail painted into the
texture (panel lines, rivets, non-skid, vents, stencils) rather than modelled.

Units: blocks (1 block = 16 model px), rendered at scale 1. Stations s run from the bow tip
(0) aft; model axes: +Y up, bow toward -Z, origin on the centreline, RAISE below the hull bottom.
About 1 block wide and 3 long.

Rig:  root > hull, seat, console > move_handlebars, move_jet_nozzle
(SBW's renderer drives bones by name; the code-moved ones carry the move_ prefix.)
Locators: seat_driver / seat_passenger, nozzle_exit (on the nozzle, so it turns with it),
bow_left / bow_right, side_left / side_right, stern_wake.

Run:  python3 tools/jetski/build_jetski.py
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402  (shared flat-shaded poly_mesh builder)
import uv_atlas as ua  # noqa: E402
from paint import Grid, relief, vnoise  # noqa: E402

ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets', 'warfare_vehicles')
GEO_OUT = os.path.join(ASSETS, 'models', 'bedrock', 'vehicle', 'jetski.geo.json')
TEX_OUT = os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle', 'jetski.png')
BBMODEL_OUT = os.path.join(HERE, 'jetski.bbmodel')

PX = 16.0
L = 2.8                       # hull length (bow tip to transom), blocks
TEX = 1024
DENSITY = 80.0                # texels per block on painted surfaces
WATERLINE = 0.35              # draft: height of the waterline above the hull bottom (blocks)
# SBW's boat physics floats this entity with its origin 0.70 below the surface (measured in
# game), so the hull is raised to put its bottom WATERLINE (x RENDER_SCALE) below the water.
RENDER_SCALE = 1.5            # JetskiRenderer.renderScale(): the ski is drawn 1.5x model size
RAISE = 0.70 / RENDER_SCALE - WATERLINE


def P(s, y, x=0.0):
    """Station s (blocks aft of the bow tip), height y above the hull bottom, side x (blocks)
    -> model px."""
    return [round(x * PX, 4), round((y + RAISE) * PX, 4), round((s - L / 2) * PX, 4)]


def metric(p):
    """Model px -> painter frame (blocks): x side, y above the hull bottom, z = station."""
    return (p[0] / PX, p[1] / PX - RAISE, p[2] / PX + L / 2)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ── hull lines ───────────────────────────────────────────────────────────────

def keel(s):          # bottom of the V: rises toward the nose, flat aft (planing bottom)
    return 0.30 * (1 - min(1.0, s / 1.0)) ** 1.8


def chine_w(s):       # half-beam at the chine
    return max(0.012, 0.40 * (1 - (1 - min(1.0, s / 1.15)) ** 2.2))


def deadrise(s):      # V depth: deep forward, flat toward the stern
    return 0.04 + 0.09 * (1 - min(1.0, s / 1.9))


def deck_y(s):        # deck edge height: sheer rising to the nose
    return 0.40 + 0.12 * (1 - min(1.0, s / 0.8)) ** 2


def deck_w(s):        # half-beam at the deck edge (flared out past the chine)
    return chine_w(s) + 0.06 * min(1.0, s / 0.25)


WELL = (1.15, 2.45)           # footwells along the seat
WELL_INNER = 0.25


def well_depth(s):
    a, b = WELL
    return 0.11 * smooth((s - a) / 0.12) * smooth((b - s) / 0.12)


def hull_ring(s):
    """Closed cross-section at station s (bottom centre, right side up to the deck, across the
    deck, down the left side). Footwells sink into the deck beside the seat pedestal; where
    there is none their points fold flat into the deck."""
    k, cw, dr, yd, wd = keel(s), chine_w(s), deadrise(s), deck_y(s), deck_w(s)
    yc = k + dr
    wf, yf = cw + 0.045, yc + 0.035                  # chine flare lip
    wb = wd                                          # topsides run straight up to the deck edge
    yw = yd - well_depth(s)
    wg = wd - 0.07                                   # gunwale inner edge
    xi = min(WELL_INNER, wg - 0.01)
    right = [(cw * 0.55, k + dr * 0.45), (cw, yc), (wf, yf),
             (wd - 0.004, yf + 0.04), (wb, yd - 0.075), (wb, yd - 0.015), (wd, yd),
             (wg, yd), (wg, yw), (xi, yw), (xi, yd)]
    if s < 0.02:                                     # bow tip: everything closes to the stem
        right = [(0.004, y) for _, y in right]
    ring = [P(s, k, 0.0)] + [P(s, y, x) for x, y in right] + [P(s, yd, 0.0)] \
        + [P(s, y, -x) for x, y in reversed(right)]
    return ring


STATIONS = [0.0, 0.05, 0.12, 0.22, 0.34, 0.48, 0.64, 0.82, 1.0, 1.12, 1.2, 1.3, 1.5, 1.8, 2.1, 2.35,
            2.42, 2.5, 2.65, L]


def centroid(pts):
    n = len(pts)
    return [sum(p[k] for p in pts) / n for k in range(3)]


def loft_rings(m, rings, cap_first=True, cap_last=True):
    """Closed solid through rings of the same point count (and winding)."""
    inside = centroid([p for r in rings for p in r])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        loc = centroid(a + b)
        for j in range(n):
            k = (j + 1) % n
            m.face_from(loc, a[j], a[k], b[k], b[j])
    for ring, on in ((rings[0], cap_first), (rings[-1], cap_last)):
        if on:
            c = centroid(ring)
            for j in range(n):
                m.face_from(inside, c, ring[j], ring[(j + 1) % n])


def tag(m, mat, fn):
    """Runs fn() and marks the polys it added with a material."""
    n0 = len(m.polys)
    fn()
    for i in range(n0, len(m.polys)):
        m.mats[i] = mat


def prism(m, a, b, r, n=10, axis_up=(0, 1, 0)):
    """Closed n-sided tube from model point a to b, radius r (model px)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    d /= np.linalg.norm(d)
    up = np.array(axis_up, float)
    if abs(np.dot(up, d)) > 0.9:
        up = np.array([1.0, 0, 0])
    u = np.cross(d, up)
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    rings = []
    for c in (a, b):
        rings.append([list(c + r * (math.cos(2 * math.pi * i / n) * u + math.sin(2 * math.pi * i / n) * v))
                      for i in range(n)])
    loft_rings(m, rings)


def box(m, s0, s1, y0, y1, x0, x1):
    rings = []
    for s in (s0, s1):
        rings.append([P(s, y0, x0), P(s, y0, x1), P(s, y1, x1), P(s, y1, x0)])
    loft_rings(m, rings)


# ── parts ────────────────────────────────────────────────────────────────────

HOOD = (0.16, 1.18)


def hood_top(s):
    a, b = HOOD
    return deck_y(s) + (0.78 - deck_y(s)) * smooth((s - a) / (b - a - 0.14))


def build_hull():
    m = Mesh()
    rings = [hull_ring(s) for s in STATIONS]
    tag(m, "hull", lambda: loft_rings(m, rings, cap_first=False, cap_last=True))

    # hood sweeping up from the foredeck to the handlebar cowl (front storage lid)
    def hood():
        rs = []
        for s in np.linspace(HOOD[0], HOOD[1], 12):
            hb = min(deck_w(s) - 0.06, 0.06 + (s - HOOD[0]) * 1.1)
            yb, yt = deck_y(s) - 0.004, max(hood_top(s), deck_y(s) + 0.004)
            hs, ht = hb * 0.95, hb * 0.62
            rs.append([P(s, yb, hb), P(s, yb + (yt - yb) * 0.55, hs), P(s, yt, ht),
                       P(s, yt, -ht), P(s, yb + (yt - yb) * 0.55, -hs), P(s, yb, -hb)])
        loft_rings(m, rs, cap_first=False, cap_last=True)
    tag(m, "hood", hood)

    # swim platform over the jet pump, and the pump housing under it
    tag(m, "platform", lambda: box(m, L - 0.02, L + 0.17, 0.30, 0.35, -0.40, 0.40))
    tag(m, "dark", lambda: prism(m, P(2.35, 0.22), P(L + 0.04, 0.22), 0.11 * PX, n=10))
    # intake grate under the stern
    tag(m, "grate", lambda: box(m, 1.85, 2.3, -0.006, 0.002, -0.12, 0.12))
    # tow eye at the stem, fuel cap on the hood, cleats and a gear rack on the rear deck
    tag(m, "metal", lambda: box(m, 0.0, 0.05, 0.36, 0.42, -0.02, 0.02))
    tag(m, "metal", lambda: prism(m, P(0.62, hood_top(0.62) - 0.01, 0.13), P(0.62, hood_top(0.62) + 0.02, 0.13),
                                  0.045 * PX, n=8))
    for side in (1, -1):
        tag(m, "metal", lambda side=side: box(m, 2.6, 2.7, 0.40, 0.44, side * 0.33, side * 0.39))
        tag(m, "metalDark", lambda side=side: box(m, 2.52, 2.76, 0.42, 0.47, side * 0.15, side * 0.19))
    tag(m, "metalDark", lambda: box(m, 2.52, 2.76, 0.40, 0.42, -0.19, 0.19))
    return m


def seat_top(s):
    return 0.62 if s < 1.93 else 0.69


def build_seat():
    m = Mesh()

    def cushion():
        rs = []
        for s in (1.24, 1.3, 1.4, 1.6, 1.88, 1.93, 1.99, 2.2, 2.38, 2.44, 2.47):
            top = seat_top(s)
            if s < 1.3:
                top -= 0.06
            if s > 2.42:
                top -= 0.05 if s < 2.46 else 0.12
            hw = 0.19 if s > 1.3 else 0.15
            base = deck_y(s) - 0.005
            rs.append([P(s, base, hw), P(s, top - 0.07, hw + 0.015), P(s, top - 0.015, hw * 0.85),
                       P(s, top, hw * 0.45), P(s, top, -hw * 0.45), P(s, top - 0.015, -hw * 0.85),
                       P(s, top - 0.07, -hw - 0.015), P(s, base, -hw)])
        loft_rings(m, rs)
    tag(m, "seat", cushion)

    # grab handle behind the seat: two posts and a bar
    def handle():
        for side in (1, -1):
            prism(m, P(2.5, 0.44, side * 0.15), P(2.5, 0.74, side * 0.15), 0.022 * PX, n=6)
        prism(m, P(2.5, 0.74, -0.17), P(2.5, 0.74, 0.17), 0.024 * PX, n=6)
    tag(m, "rubber", handle)
    return m


COLUMN = (1.29, 0.99)         # steering column top (station, height): the handlebar pivot


def build_console():
    m = Mesh()

    # cowl over the handlebars, its rear face carrying the gauges
    def cowl():
        rs = []
        for s, yb, yt, hw in ((0.98, 0.70, 0.80, 0.16), (1.08, 0.74, 0.92, 0.2), (1.18, 0.76, 0.96, 0.21),
                              (1.24, 0.77, 0.91, 0.19)):
            rs.append([P(s, yb, hw), P(s, yt - 0.03, hw), P(s, yt, hw * 0.7), P(s, yt, -hw * 0.7),
                       P(s, yt - 0.03, -hw), P(s, yb, -hw)])
        loft_rings(m, rs)
    tag(m, "cowl", cowl)
    tag(m, "metalDark", lambda: prism(m, P(1.25, 0.8), P(COLUMN[0], COLUMN[1]), 0.035 * PX, n=8))
    return m


def build_handlebars():
    m = Mesh()
    s, y = COLUMN
    tag(m, "metalDark", lambda: prism(m, P(s, y - 0.01), P(s, y + 0.035), 0.03 * PX, n=8))
    tag(m, "metal", lambda: prism(m, P(s, y + 0.03, -0.30), P(s, y + 0.03, 0.30), 0.02 * PX, n=8))
    for side in (1, -1):
        tag(m, "rubber", lambda side=side: prism(m, P(s, y + 0.03, side * 0.28), P(s, y + 0.03, side * 0.42),
                                                 0.032 * PX, n=8))
    # throttle lever under the right grip
    tag(m, "metalDark", lambda: box(m, s - 0.06, s - 0.01, y - 0.01, y + 0.01, 0.30, 0.38))
    return m


NOZZLE_BASE = (L + 0.04, 0.24)


def build_nozzle():
    m = Mesh()
    s, y = NOZZLE_BASE
    tag(m, "metalDark", lambda: prism(m, P(s, y), P(s + 0.17, y), 0.085 * PX, n=10))
    tag(m, "nozzle", lambda: prism(m, P(s + 0.17, y), P(s + 0.2, y), 0.095 * PX, n=10))
    return m


LOCATORS_ROOT = {
    "seat_driver": P(1.62, 0.62),
    "seat_passenger": P(2.18, 0.69),
    "bow_left": P(0.45, WATERLINE, -0.3),
    "bow_right": P(0.45, WATERLINE, 0.3),
    "side_left": P(1.5, WATERLINE, -0.5),
    "side_right": P(1.5, WATERLINE, 0.5),
    "stern_wake": P(L, WATERLINE),
}
LOCATORS_NOZZLE = {"nozzle_exit": P(NOZZLE_BASE[0] + 0.2, NOZZLE_BASE[1])}

# ── texture ──────────────────────────────────────────────────────────────────
OLIVE = np.array([88, 96, 60], float)
OLIVE_DARK = np.array([66, 72, 46], float)
GREY = np.array([80, 83, 82], float)
GREY_DARK = np.array([56, 59, 59], float)
RUBBER = np.array([30, 30, 30], float)
VINYL = np.array([38, 40, 36], float)
METAL = np.array([128, 130, 124], float)
METAL_DARK = np.array([84, 86, 84], float)
SMOKE = np.array([34, 38, 40], float)
SOLID_RGBA = {"metal": (128, 130, 124, 255), "metalDark": (84, 86, 84, 255), "rubber": (30, 30, 30, 255),
              "dark": (52, 55, 55, 255), "nozzle": (70, 72, 70, 255),
              # small faces of painted parts that the atlas gives a flat cell instead of a chart
              "hull": (84, 92, 58, 255), "hood": (84, 92, 58, 255), "seat": (38, 40, 36, 255),
              "cowl": (34, 38, 40, 255), "platform": (56, 59, 59, 255), "grate": (24, 25, 25, 255)}
PAINTED = {"hull", "hood", "seat", "cowl", "platform", "grate"}


def vec(f):
    return np.vectorize(f)


def wear(g, col, base_k=1.0):
    """Clean finish: just a very faint tone variation so large faces don't look flat-filled."""
    return col * (0.985 + 0.03 * vnoise(g.P, 0.3, 1))[..., None]


def shade_hull(g):
    s = g.z
    yd = vec(deck_y)(s)
    wd = vec(deck_w)(s)
    yf = vec(lambda q: keel(q) + deadrise(q) + 0.035)(s)
    col = np.broadcast_to(OLIVE, g.P.shape).copy()
    low = g.y < yd - 0.075                            # whole lower hull up to the bumper
    col[low] = GREY
    # non-skid in the footwells
    well = (g.n[1] > 0.9) & (g.y < yd - 0.03) & (s > WELL[0]) & (s < WELL[1])
    col[well] = GREY_DARK
    t = 1.0 / g.D
    # raised diamond pads on the footwell mats: staggered texel rows
    a, b = np.floor(g.z / t).astype(int), np.floor(g.x / t).astype(int)
    col[well & (a % 4 == 0) & ((b + (a // 4 % 2) * 2) % 4 < 2)] *= 1.35
    side = np.abs(g.n[0]) > 0.4
    # moulded spray rails along the straight run of the hull (level texel rows; none on the
    # curved bow, where they would step)
    for h in (0.20, 0.26):
        q = np.floor((g.y - h) * g.D)
        col[side & low & (s > 1.15) & (q == 0)] *= 0.72
        col[side & low & (s > 1.15) & (q == 1)] *= 1.18
    deck = (g.n[1] > 0.7) & ~well & ~low
    mat_area = deck & (s > 2.46) & (np.abs(g.x) < 0.36)          # traction mat on the rear deck
    col[mat_area] = GREY_DARK * 1.08
    col[mat_area & (a % 5 == 0)] *= 0.8
    e = g.edge_distance() * g.D
    col[well & (e < 1.5)] *= 0.72
    return wear(g, col)


def shade_hood(g):
    col = np.broadcast_to(OLIVE, g.P.shape).copy()
    t = 1.0 / g.D
    x, z = np.abs(g.x), g.z
    top = g.n[1] > 0.35
    # storage lid: a straight panel gap with two latches, and the darker anti-glare strip ahead of the rider
    lid = top & (z > 0.62) & (z < 1.02) & (x < 0.17)
    gap = lid & ((x > 0.17 - t) | (z < 0.62 + t) | (z > 1.02 - t))
    col[lid & (x < 0.09)] = OLIVE_DARK
    col[gap] *= 0.55
    col[top & (np.abs(x - 0.11) < 0.8 * t) & (np.abs(z - 1.0) < 1.6 * t)] = METAL_DARK
    # air intake louvres on the flanks
    vent = (np.abs(g.n[0]) > 0.5) & (z > 0.95) & (z < 1.2) & (g.y > 0.52) & (g.y < 0.66)
    slat = np.floor(g.y / t).astype(int) % 4
    col[vent] = GREY_DARK * 0.45
    col[vent & (slat == 0)] = GREY_DARK * 1.25
    col[vent & (slat == 1)] = GREY_DARK * 0.9
    return wear(g, col)


def shade_seat(g):
    col = np.broadcast_to(VINYL, g.P.shape).copy()
    e = g.edge_distance()
    t = 1.0 / g.D
    col *= (1 + 0.10 * (vnoise(g.P, 0.018, 3) - 0.5))[..., None]          # vinyl grain
    col[e < 1.4 * t] *= 1.45                         # piping
    if g.n[1] > 0.6:                                 # ribbed, stitched top panels
        rib = np.floor(g.z / t).astype(int) % 8
        inner = np.abs(g.x) < 0.115
        col[inner & (rib == 0)] *= 0.62
        col[inner & (rib == 1)] *= 1.28
        stitch = np.abs(np.abs(g.x) - 0.125) < 0.6 * t
        col[stitch & (np.floor(g.z / t).astype(int) % 3 < 2)] = np.array([92, 94, 84], float)
    col[np.abs(g.z - 1.91) < 1.2 * t] *= 1.35        # driver / passenger split
    return col


def shade_cowl(g):
    col = np.broadcast_to(SMOKE, g.P.shape).copy()
    col *= (1.0 + 0.4 * np.clip((g.y - 0.8) / 0.15, 0, 1))[..., None]   # sheen toward the top
    if g.n[2] > 0.5:                                  # rear face toward the rider: the gauges
        col[:] = np.array([28, 30, 30], float)
        for cx in (-0.07, 0.07):
            d = np.hypot(g.x - cx, g.y - 0.84)
            col[(d < 0.04) & (d > 0.026)] = np.array([150, 160, 150], float)
            col[(d < 0.026) & (np.abs(g.y - 0.84 - (g.x - cx) * 0.6) < 0.5 / g.D)] = np.array([190, 60, 40], float)
        col[(np.abs(g.x) < 0.03) & (np.abs(g.y - 0.875) < 0.012)] = np.array([90, 170, 100], float)
    return col


def shade_platform(g):
    col = np.broadcast_to(GREY_DARK, g.P.shape).copy()
    t = 1.0 / g.D
    if g.n[1] > 0.7:                                 # moulded grip pads in a plain margin
        a, b = np.floor(g.z / t).astype(int) % 6, np.floor(g.x / t).astype(int) % 6
        inner = g.edge_distance() > 2.5 * t
        col[inner & (a < 4) & (b < 4)] *= 1.28
        col[inner & ((a >= 4) | (b >= 4))] *= 0.85
    return relief(g, col, lift=0.12)


def shade_grate(g):
    bars = (g.x * g.D) % 2 < 1
    return np.where(bars[..., None], METAL_DARK * 0.8, np.array([20, 21, 21], float))


SHADERS = {"hull": shade_hull, "hood": shade_hood, "seat": shade_seat, "cowl": shade_cowl,
           "platform": shade_platform, "grate": shade_grate}


def paint(atlas):
    img = np.zeros((atlas.H, atlas.W, 4), float)
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + ua.SOLID, c.x:c.x + ua.SOLID] = SOLID_RGBA.get(c.mat, (255, 0, 255, 255))
        else:
            g = Grid(c, atlas.D)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = SHADERS[c.mat](g)
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(TEX_OUT)


# ── assembly ─────────────────────────────────────────────────────────────────

def build():
    parts = [
        ("root", None, (0, 0, 0), None, LOCATORS_ROOT),
        ("hull", "root", (0, 0, 0), build_hull(), None),
        ("seat", "root", P(1.85, 0.45), build_seat(), None),
        ("console", "root", P(1.1, 0.75), build_console(), None),
        ("move_handlebars", "console", P(*COLUMN), build_handlebars(), None),     # turns about the column
        ("move_jet_nozzle", "root", P(*NOZZLE_BASE), build_nozzle(), LOCATORS_NOZZLE),   # yaws at its base
    ]
    atlas = ua.Atlas(TEX, TEX, density=DENSITY, metric=metric, painted=PAINTED, align=True)
    for name, _, _, mesh, _ in parts:
        if mesh is not None:
            atlas.add_mesh(name, mesh)
    atlas.pack()
    paint(atlas)
    bones = []
    for name, parent, pivot, mesh, locators in parts:
        b = {"name": name, "pivot": list(pivot)}
        if parent:
            b["parent"] = parent
        if mesh is not None:
            b["poly_mesh"] = mesh.to_json()
        if locators:
            b["locators"] = locators
        bones.append(b)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.jetski", "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": 4, "visible_bounds_height": 2.5,
                        "visible_bounds_offset": [0, 0.75, 0]},
        "bones": bones}]}
    with open(GEO_OUT, "w") as f:
        json.dump(geo, f, separators=(",", ":"))
    polys = sum(len(b["poly_mesh"]["polys"]) for b in bones if "poly_mesh" in b)
    print(f"wrote {GEO_OUT}: {len(bones)} bones, {polys} polys; atlas {atlas.fill:.0%} of {TEX}x{TEX}")
    print("locators (model px):", json.dumps({**LOCATORS_ROOT, **LOCATORS_NOZZLE}))
    subprocess.run([sys.executable, os.path.join(HERE, '..', 'bbmesh', 'geo_bbmodel.py'), 'to-bbmodel',
                    GEO_OUT, TEX_OUT, BBMODEL_OUT], check=True)


if __name__ == "__main__":
    build()
