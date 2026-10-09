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
