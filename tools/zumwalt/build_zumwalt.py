#!/usr/bin/env python3
"""
Generates the Zumwalt-class destroyer (USS Zumwalt, DDG-1000, CPS refit) Bedrock model for
SBW, from the real dimensions, so the tumblehome hull and faceted deckhouse stay exact and
can be regenerated after tweaks.

Scale 1:6 (1 block = 6 m). Real ship: length 190 m, beam 24.6 m, draft 8.4 m.
Model axes (Bedrock / SBW convention): +Y up, bow toward -Z, origin on the waterline at
mid-length on the centreline.

Ship frame used below (metres): d = distance aft of the stem's waterline point (0 .. 190),
h = height above the waterline (negative below), w = half-breadth (port positive).

Run:  python3 tools/zumwalt/build_zumwalt.py
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402  (shared flat-shaded poly_mesh builder)

SCALE = 6.0                    # metres per block
PX = 16.0 / SCALE              # model px per metre
LENGTH = 190.0
BEAM = 24.6
DRAFT = 8.4
MID = LENGTH / 2

OUT_DIR = os.path.join(HERE, 'out')
OUT = os.path.join(OUT_DIR, 'zumwalt.geo.json')


def P(d, h, w=0.0):
    """Ship coords (metres) -> model px."""
    return [round(w * PX, 4), round(h * PX, 4), round((d - MID) * PX, 4)]


# ── Hull form ─────────────────────────────────────────────────────────────────
TUMBLEHOME = math.radians(10.0)    # sides lean inward above the waterline
DECK_H = 8.5                       # freeboard at the deck edge (flat, no sheer)
STEM_DECK_D = 15.0                 # inverted bow: stem rakes aft from the WL tip to the deck here
FOREFOOT_D = 14.0                  # below water the forefoot rakes aft and reaches full draft here
STERN_LIFT_D = 150.0               # the bottom rises from here toward the transom
TRANSOM_DEPTH = 2.6                # transom bottom below the waterline
FLAT_KEEL = 0.30                   # flat bottom half-width as a fraction of the waterline half-breadth


def waterplane(d):
    """Half-breadth on the waterline: a straight-sided wedge bow (photos), faired into the
    parallel middle body, then a wide transom."""
    half = BEAM / 2
    if d <= 0:
        return 0.0
    wedge_end, fair_end = 48.0, 72.0
    slope = half / 58.0                       # wedge reaches full beam at ~58 m if it kept going
    if d <= wedge_end:
        return slope * d
    if d < fair_end:                          # fair the wedge into the parallel body
        t = (d - wedge_end) / (fair_end - wedge_end)
        w0 = slope * wedge_end
        return w0 + (half - w0) * (1 - (1 - t) ** 2)
    if d <= 150:
        return half
    t = (d - 150) / (LENGTH - 150)
    return half - 0.9 * t * t


def top(d):
    """Height of the hull top at station d: the raked stem, then the flat deck."""
    return min(DECK_H, DECK_H * d / STEM_DECK_D)


def depth(d):
    """Depth of the keel below the waterline at station d."""
    if d < FOREFOOT_D:
        return DRAFT * (d / FOREFOOT_D) ** 0.5
    if d > STERN_LIFT_D:
        t = (d - STERN_LIFT_D) / (LENGTH - STERN_LIFT_D)
        return DRAFT + (TRANSOM_DEPTH - DRAFT) * t ** 1.4
    return DRAFT


# Below-water section shape as (fraction of depth, fraction of waterline half-breadth)
BILGE = [(0.0, 1.0), (0.30, 1.0), (0.55, 0.97), (0.72, 0.90), (0.84, 0.76), (0.93, 0.55), (1.0, FLAT_KEEL)]


def section(d):
    """Half cross-section at station d, keel centre -> deck centre (list of (h, w))."""
    wl = waterplane(d)
    dep = depth(d)
    t = top(d)
    pts = [(-dep, 0.0)]
    for f, k in reversed(BILGE):
        pts.append((-dep * f, wl * k))
    deck_w = max(0.0, wl - t * math.tan(TUMBLEHOME))
    pts.append((t, deck_w))
    pts.append((t, 0.0))
    return pts


STATIONS = [0.0, 1.0, 2.5, 4.5, 7.0, 10.0, 15.0, 20.0, 26.0, 33.0, 41.0, 48.0, 54.0, 60.0, 66.0, 72.0,
            95.0, 110.0, 125.0, 140.0, 150.0, 160.0, 170.0, 178.0, 185.0, LENGTH]


def build_hull(underwater):
    """Hull skin above (underwater=False) or below the waterline; transom included above."""
    m = Mesh()
    n_wl = 1 + len(BILGE)            # index of the waterline point in each section
    secs = [[P(d, h, w) for h, w in section(d)] for d in STATIONS]
    for a, b, da, db in zip(secs, secs[1:], STATIONS, STATIONS[1:]):
        inside = P((da + db) / 2, 0.0)
        for i in range(len(a) - 1):
            if (i < n_wl - 1) != underwater:
                continue
            for side in (1, -1):
                q = [a[i], a[i + 1], b[i + 1], b[i]]
                q = [[p[0] * side, p[1], p[2]] for p in q]
                m.face_from(inside, *q)
    if underwater:
        return m
    # transom: flat stern face
    last = secs[-1]
    ring = last + [[-p[0], p[1], p[2]] for p in reversed(last[1:-1])]
    centre = P(LENGTH, (top(LENGTH) - depth(LENGTH)) / 2)
    for i in range(len(ring)):
        m.face(centre, ring[i], ring[(i + 1) % len(ring)], out=[0, 0, 1])
    return m


# ── Shared solid helpers (ship coords in metres) ─────────────────────────────
def centroid(pts):
    return [sum(p[k] for p in pts) / len(pts) for k in range(3)]


def loft_rings(m, rings, cap_top=True, cap_bottom=False, skip=None):
    """Closed solid through rings of model-px points (same count, same winding).
    ``skip(i, j)`` may return True to leave out the face between ring i/i+1, edge j/j+1."""
    inside = centroid([p for r in rings for p in r])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(n):
            if skip and skip(i, j):
                continue
            k = (j + 1) % n
            m.face_from(inside, rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j])
    for ring, on in ((rings[-1], cap_top), (rings[0], cap_bottom)):
        if on:
            c = centroid(ring)
            for j in range(n):
                m.face_from(inside, c, ring[j], ring[(j + 1) % n])


def box(m, d0, d1, h0, h1, w0, w1):
    """Axis-aligned box (ship coords)."""
    lo = [P(d0, h0, w0), P(d1, h0, w0), P(d1, h0, w1), P(d0, h0, w1)]
    hi = [P(d0, h1, w0), P(d1, h1, w0), P(d1, h1, w1), P(d0, h1, w1)]
    loft_rings(m, [lo, hi], cap_top=True, cap_bottom=True)


def inset_panel(frame_mesh, panel_mesh, quad, u0, u1, v0, v1, depth):
    """Fills planar ``quad`` (4 model-px points, corners 0-1 along u, 0-3 along v) leaving a
    recessed panel over [u0,u1] x [v0,v1]: frame strips + recess walls in ``frame_mesh``,
    the recessed face in ``panel_mesh``. The recess goes ``depth`` px into the solid."""
    a, b, c, d = quad
    def at(u, v):
        bot = [a[k] + (b[k] - a[k]) * u for k in range(3)]
        top = [d[k] + (c[k] - d[k]) * u for k in range(3)]
        return [bot[k] + (top[k] - bot[k]) * v for k in range(3)]
    n = Mesh._normal([a, b, c, d])
    out = n
    # frame: 4 strips around the opening
    for q in ([at(0, 0), at(1, 0), at(1, v0), at(0, v0)], [at(0, v1), at(1, v1), at(1, 1), at(0, 1)],
              [at(0, v0), at(u0, v0), at(u0, v1), at(0, v1)], [at(u1, v0), at(1, v0), at(1, v1), at(u1, v1)]):
        frame_mesh.face(*q, out=out)
    inner = [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]
    sunk = [[p[k] - n[k] * depth for k in range(3)] for p in inner]
    for i in range(4):
        j = (i + 1) % 4
        mid_out = centroid([inner[i], inner[j]])
        ctr = centroid(inner)
        wall_out = [ctr[k] - mid_out[k] for k in range(3)]       # walls face into the recess
        frame_mesh.face(inner[i], inner[j], sunk[j], sunk[i], out=wall_out)
    panel_mesh.face(*sunk, out=out)


# ── Deckhouse ─────────────────────────────────────────────────────────────────
DH_FRONT = 0.45 * LENGTH          # 85.5 m: deckhouse starts (approved)
DH_AFT = 0.75 * LENGTH            # 142.5 m: hangar face, flight deck behind it (approved)
DH_BASE_W = 8.6                   # half-width at the deck (leaves the deck edges free for PVLS)
HANGAR_H = 9.0                    # hangar roof above the deck
TOWER_H = 21.0                    # tower roof above the deck (photos: ~2.4x the freeboard)
TOWER_AFT = 128.0                 # tower meets the hangar block here (at the hangar roof)
LOWER_SLOPE = math.radians(10.0)  # deckhouse sides up to the hangar roof (same as the hull)
UPPER_SLOPE = math.radians(12.0)  # tower sides above it lean in more (photos)


def dh_half_w(y):
    """Deckhouse side half-width at height y above the deck."""
    if y <= HANGAR_H:
        return DH_BASE_W - y * math.tan(LOWER_SLOPE)
    return DH_BASE_W - HANGAR_H * math.tan(LOWER_SLOPE) - (y - HANGAR_H) * math.tan(UPPER_SLOPE)


def tower_ring(y, aft_chamfer=True):
    """Plan octagon of the tower at height y above the deck: raked front face, chamfered
    corners (radar facets), aft face raking forward above the hangar roof."""
    d_f = DH_FRONT + 10.0 * y / TOWER_H
    d_a = TOWER_AFT if y <= HANGAR_H else TOWER_AFT - 3.0 * (y - HANGAR_H) / (TOWER_H - HANGAR_H)
    w = dh_half_w(y)
    cf = 1.2 + 0.07 * y                                  # corner chamfers (radar facets), ~1/2 the
    ca = cf if aft_chamfer else 0.0                      # roof half-width at the top
    h = DECK_H + y
    return [P(d_f, h, w - cf), P(d_f + cf, h, w), P(d_a - ca, h, w), P(d_a, h, w - ca),
            P(d_a, h, -(w - ca)), P(d_a - ca, h, -w), P(d_f + cf, h, -w), P(d_f, h, -(w - cf))]


def build_deckhouse():
    """Tower + hangar block (static), SPY-3 array recesses, integrated mast top."""
    m = Mesh()
    arrays = Mesh()
    # below the hangar roof the tower's aft end runs into the hangar block (no aft chamfer);
    # above it the aft corners are chamfered too, leaving a small ledge on the hangar roof
    rings = [tower_ring(0.0, False), tower_ring(HANGAR_H, False), tower_ring(HANGAR_H), tower_ring(TOWER_H)]
    # the 4 upper corner facets (edges 0, 2, 4, 6 between rings 2 and 3) get array recesses
    corner_edges = (0, 2, 4, 6)
    loft_rings(m, rings, skip=lambda i, j: i == 2 and j in corner_edges)
    r1, r2 = rings[2], rings[3]
    for j in corner_edges:
        k = (j + 1) % 8
        quad = [r1[j], r1[k], r2[k], r2[j]]
        inset_panel(m, arrays, quad, 0.12, 0.88, 0.48, 0.88, depth=0.3 * PX)
    # hangar block behind the tower, sides in the same planes as the tower's lower part
    hang = []
    for y, rake in ((0.0, 0.0), (HANGAR_H, 0.6)):
        w = dh_half_w(y)
        h = DECK_H + y
        hang.append([P(TOWER_AFT, h, w), P(DH_AFT - rake, h, w), P(DH_AFT - rake, h, -w), P(TOWER_AFT, h, -w)])
    loft_rings(m, hang, skip=lambda i, j: j == 3)        # front side is inside the tower
    return m, arrays


def build_mast():
    """Integrated mast top: low faceted cap on the tower roof with a slim pole and yard."""
    m = Mesh()
    y0 = DECK_H + TOWER_H
    cap = [[P(112.0, y0, 2.4), P(121.0, y0, 2.4), P(121.0, y0, -2.4), P(112.0, y0, -2.4)],
           [P(113.0, y0 + 1.8, 1.6), P(120.0, y0 + 1.8, 1.6), P(120.0, y0 + 1.8, -1.6), P(113.0, y0 + 1.8, -1.6)]]
    loft_rings(m, cap)
    box(m, 116.3, 116.7, y0 + 1.8, y0 + 8.5, -0.2, 0.2)          # pole
    box(m, 116.4, 116.6, y0 + 6.6, y0 + 6.8, -1.8, 1.8)          # yard
    return m


# ── Assemble ──────────────────────────────────────────────────────────────────
def bone(name, parent=None, pivot=(0, 0, 0), mesh=None):
    b = {"name": name, "pivot": list(pivot)}
    if parent:
        b["parent"] = parent
    if mesh:
        b["poly_mesh"] = mesh.to_json()
    return b


def build():
    bones = [
        bone("root"),
        bone("hull", "root", mesh=build_hull(False)),
        bone("hull_underwater", "hull", mesh=build_hull(True)),
    ]
    deckhouse, arrays = build_deckhouse()
    bones += [
        bone("deckhouse", "root", mesh=deckhouse),
        bone("deckhouse_arrays", "deckhouse", mesh=arrays),
        bone("mast", "deckhouse", mesh=build_mast()),
    ]
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.zumwalt",
                "texture_width": 1024, "texture_height": 1024,
                "visible_bounds_width": 36, "visible_bounds_height": 10,
                "visible_bounds_offset": [0, 1, 0],
            },
            "bones": bones,
        }],
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    polys = sum(len(b.get("poly_mesh", {}).get("polys", [])) for b in bones)
    print(f"wrote {os.path.relpath(OUT)}: {len(bones)} bones, {polys} polys")


if __name__ == '__main__':
    build()
