#!/usr/bin/env python3
"""
Generates USS Independence (LCS-2), the trimaran littoral combat ship, as a Bedrock model for SBW.

Side profile measured off the April 2008 launch photo on her Wikipedia page (bow tip to stern =
971 px = 128.4 m; the photo's 1.4 degree bow-up trim taken out along the boot-top line), widths
off the head-on dry-dock photo (31.6 m across the side hulls) and the Key West photos of March
2010. Published size: 128.4 m x 31.6 m, 4.27 m draft.

Scale 1:1.5 (1 block = 1.5 m), the same as the other warships.
Model axes (Bedrock / SBW convention): +Y up, bow toward -Z, origin at mid-length on the
centreline, FLOAT_RAISE below the waterline.
Ship frame (metres): d = distance aft of the bow tip, h = height above the waterline,
w = half-breadth (port positive).

Run:  python3 tools/independence/build_independence.py          (writes the mod assets)
      PREVIEW=1 python3 tools/independence/build_independence.py   (preview into out/)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402  (shared flat-shaded poly_mesh builder)

SCALE = 1.5
PX = 16.0 / SCALE
LENGTH = 128.4
MID = LENGTH / 2
FLOAT_RAISE = 0.2 * SCALE      # SBW floats the entity with its origin ~0.2 blocks under water

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
OUT_DIR = os.path.join(HERE, 'out')
PREVIEW = os.environ.get("PREVIEW") == "1"
OPEN = os.environ.get("OPEN") == "1"          # preview only: hangar doors up, side ramp down
NAMES = ("independence", "independence_strike")     # the normal ship and the land-attack one
LID_OPEN = 105.0               # swing of the missile module's lids (IndependenceRenderer)
TEX_OUT = (os.path.join(OUT_DIR, 'independence.png') if PREVIEW
           else os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle', 'independence.png'))


def P(d, h, w=0.0):
    """Ship coords (metres) -> model px."""
    return [round(w * PX, 4), round((h + FLOAT_RAISE) * PX, 4), round((d - MID) * PX, 4)]


def lerp(a, b, t):
    return a + (b - a) * t


def interp(table, d):
    for (d0, v0), (d1, v1) in zip(table, table[1:]):
        if d0 <= d <= d1:
            return lerp(v0, v1, (d - d0) / (d1 - d0)) if d1 > d0 else v1
    return table[0][1] if d < table[0][0] else table[-1][1]


def mirror(p):
    return (p[0], p[1], -p[2])


def face(m, pts, out):
    """A polygon of ship points; ``out`` = rough outward direction (d, h, w)."""
    m.face(*[P(*p) for p in pts], out=[out[2], out[1], out[0]])


def both(m, pts, out):
    """The face and its mirror image on the other side of the ship."""
    face(m, pts, out)
    face(m, [mirror(p) for p in pts], mirror(out))


def two_sided(m, pts, out, thick=0.04):
    """A thin sheet seen from both sides: its back lies ``thick`` behind the front, because the
    game draws both and two faces in one plane flicker."""
    k = thick / math.sqrt(sum(c * c for c in out))
    face(m, pts, out)
    face(m, [tuple(c - k * o for c, o in zip(p, out)) for p in pts[::-1]], [-c for c in out])


def flat(q, tol=0.02):
    """The quad, or two triangles when it is warped (its paint would not lie level otherwise)."""
    (ax, ay, az), b, c, d = q
    u, v, w = ([p[0] - ax, p[1] - ay, p[2] - az] for p in (b, c, d))
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    size = math.sqrt(sum(x * x for x in n)) or 1e9
    return [q] if abs(sum(n[i] * w[i] for i in range(3))) / size < tol else [[q[0], b, c], [q[0], c, d]]


def solid(m, rings, caps=(True, True)):
    """Loft through rings of ship points round a convex body, faces outward."""
    cen = [sum(p[i] for r in rings for p in r) / sum(len(r) for r in rings) for i in range(3)]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            face(m, q, [c[i] - cen[i] for i in range(3)])
    for ring, on in ((rings[0], caps[0]), (rings[-1], caps[1])):
        if on:
            c = [sum(p[i] for p in ring) / n for i in range(3)]
            cap(m, ring, [c[i] - cen[i] for i in range(3)])


def cap(m, pts, out):
    """A convex outline as a strip of quads."""
    n = len(pts)
    for i in range((n - 1) // 2):
        face(m, [pts[i], pts[i + 1], pts[n - 2 - i], pts[n - 1 - i]], out)


def box(m, d0, d1, h0, h1, w0, w1, bottom=False):
    solid(m, [[(d0, h, w0), (d0, h, w1), (d1, h, w1), (d1, h, w0)] for h in (h0, h1)], caps=(bottom, True))


def vprism(m, d, w, h0, h1, r0, r1=None, n=8, bottom=False, top=True):
    r1 = r0 if r1 is None else r1
    solid(m, [[(d + r * math.cos(2 * math.pi * (k + 0.5) / n), h, w + r * math.sin(2 * math.pi * (k + 0.5) / n))
               for k in range(n)] for h, r in ((h0, r0), (h1, r1))], caps=(bottom, top))


def dome(m, d, h, w, r, n=8, tall=1.0):
    """A radome: short cylinder and a rounded top."""
    rings = [[(d + r * k * math.cos(2 * math.pi * (i + 0.5) / n), h + r * z * tall, w + r * k * math.sin(2 * math.pi * (i + 0.5) / n))
              for i in range(n)] for z, k in ((0, 0.8), (0.35, 1.0), (1.0, 1.0), (1.6, 0.74), (1.95, 0.3))]
    solid(m, rings, caps=(False, True))


def beam(m, a, b, t, t1=None):
    """A square strut from a to b, ``t`` thick."""
    t1 = t if t1 is None else t1
    rings = []
    for p, k in ((a, t), (b, t1)):
        k /= 2
        rings.append([(p[0] - k, p[1], p[2] - k), (p[0] - k, p[1], p[2] + k), (p[0] + k, p[1], p[2] + k), (p[0] + k, p[1], p[2] - k)])
    if abs(b[1] - a[1]) < 0.3 * (abs(b[0] - a[0]) + abs(b[2] - a[2])):       # lying: section across its run
        rings = []
        along_w = abs(b[2] - a[2]) > abs(b[0] - a[0])
        for p, k in ((a, t), (b, t1)):
            k /= 2
            rings.append([(p[0] + (x if along_w else 0), p[1] + y, p[2] + (0 if along_w else x))
                          for x, y in ((-k, -k), (-k, k), (k, k), (k, -k))])
    solid(m, rings)


# ══ Lines ═══════════════════════════════════════════════════════════════════════
DECK_F = 11.1                  # forecastle deck
FLIGHT = 11.7                  # flight deck and side walkways
ROOF = 18.8                    # deckhouse roof
ROOF2 = 22.1                   # mast house roof
KNUCKLE_H, KNUCKLE_W = 3.8, 15.8     # widest line of the side hulls
TOP_W = 12.1                   # half-breadth at the flight deck
WET = 4.1                      # underside of the cross deck
BOOT = 0.9                     # top of the black boot-top
SIDE_D0 = 54.0                 # where the parallel sides start

DECK_EDGE = [(0.0, 7.6, 0.55), (5.0, 8.95, 1.15), (10.0, 10.05, 1.7), (16.0, 10.95, 2.3), (21.0, DECK_F, 2.75), (43.5, DECK_F, 5.0)]
CHINE = [(1.3, 6.0, 0.6), (12.0, 5.75, 2.3), (21.0, 5.45, 3.7), (43.5, WET, 7.0)]


def transom_d(h):
    return 121.75 + 0.5 * h


def side_w(h):
    """Half-breadth of the parallel sides at height h (above the knuckle)."""
    return KNUCKLE_W - (h - KNUCKLE_H) * (KNUCKLE_W - TOP_W) / (FLIGHT - KNUCKLE_H)


def edge_at(table, d):
    return (d, interp([(p[0], p[1]) for p in table], d), interp([(p[0], p[2]) for p in table], d))


# deckhouse corners (port side): base at the deck, roof edge
FRONT_B, FRONT_T = (43.5, DECK_F, 5.0), (46.3, ROOF, 3.9)
SHOULDER_B, SHOULDER_T = (53.5, FLIGHT, 10.7), (53.0, ROOF, 8.7)
AFT_B, AFT_T = (80.6, FLIGHT, 10.7), (78.6, ROOF, 8.7)
DOOR_B, DOOR_T = (83.4, FLIGHT, 8.7), (82.0, ROOF, 7.0)
FRONT_JOINT = tuple(lerp(a, b, (FLIGHT - DECK_F) / (ROOF - DECK_F)) for a, b in zip(FRONT_B, FRONT_T))

# openings
HANGAR = dict(d0=64.5, w=7.2, h0=FLIGHT + 0.02, h1=17.2)
DOOR_W = (0.35, 6.9)
BAY = dict(d0=66.0, d1=118.0, w=11.8, h0=4.9, h1=11.0)
RAMP = dict(d0=93.6, d1=102.0, h0=4.9, h1=10.6)          # starboard side ramp of the mission bay
BOAT = dict(d0=108.4, d1=117.2, h0=5.2, h1=9.6)           # port boat bay


def build_topsides():
    """The facets above the chine: bow sides, the flared shoulders that carry on up into the
    deckhouse, and the long flat sides with the ramp and boat openings."""
    m = Mesh()
    # bow facets
    ds = [0.0, 5.0, 10.0, 16.0, 21.0, 43.5]
    lo = [CHINE[0]] + [edge_at(CHINE, d) for d in (5.0, 10.0, 16.0, 21.0, 43.5)]
    hi = [edge_at(DECK_EDGE, d) for d in ds]
    for k in range(5):
        both(m, [hi[k], hi[k + 1], lo[k + 1], lo[k]], (0, 0.3, 1))
    face(m, [hi[0], mirror(hi[0]), mirror(lo[0]), lo[0]], (-1, 0, 0))                    # blunt nose
    # shoulders: chine to the walkway level, then (deckhouse) on up
    k0, k1 = CHINE[-1], (SIDE_D0, KNUCKLE_H, KNUCKLE_W)
    both(m, [FRONT_JOINT, SHOULDER_B, k1, k0], (-1, 0.3, 0.8))
    both(m, [FRONT_B, FRONT_JOINT, k0], (-0.5, 0.3, 1))
    # the end plate that closes the walkway's outboard strip
    top0 = (SIDE_D0, FLIGHT, TOP_W)
    both(m, [SHOULDER_B, top0, k1], (-1, 0, 0.2))
    # long sides
    for side, hole in ((1, BOAT), (-1, RAMP)):
        def s(d, h):
            return (d, h, side * side_w(h))
        out = (0, 0.4, side)
        d0, d1 = hole['d0'], hole['d1']
        face(m, [s(SIDE_D0, FLIGHT), s(d0, FLIGHT), s(d0, KNUCKLE_H), s(SIDE_D0, KNUCKLE_H)], out)
        face(m, [s(d0, FLIGHT), s(d1, FLIGHT), s(d1, hole['h1']), s(d0, hole['h1'])], out)
        face(m, [s(d0, hole['h0']), s(d1, hole['h0']), s(d1, KNUCKLE_H), s(d0, KNUCKLE_H)], out)
        face(m, [s(d1, FLIGHT), s(transom_d(FLIGHT), FLIGHT), s(transom_d(KNUCKLE_H), KNUCKLE_H), s(d1, KNUCKLE_H)], out)
    # transom: raked aft going up
    def t(h, w):
        return (transom_d(h), h, w)
    face(m, [t(FLIGHT, TOP_W), t(FLIGHT, -TOP_W), t(WET, -side_w(WET)), t(WET, side_w(WET))], (1, 0, 0))
    both(m, [t(WET, side_w(WET)), t(KNUCKLE_H, KNUCKLE_W), t(-2.1, 14.6), t(-2.1, 13.9)], (1, 0, 0))
    both(m, [t(WET, side_w(WET)), t(-2.1, 13.9), t(1.2, 12.6), t(WET, 10.8)], (1, 0, 0))
    face(m, [t(WET, 6.4), t(WET, -6.4), t(1.0, -5.7), t(1.0, 5.7)], (1, 0, 0))
    face(m, [t(1.0, 5.7), t(1.0, -5.7), t(-1.9, -5.3), t(-1.9, 5.3)], (1, 0, 0))
    return m


# Main hull below the chine: waterlines at five levels, half-breadths by station. The first
# column is the stem: raked back from the nose to the boot-top, then forward again into the
# bulb (dry-dock photo).
LEVELS = [None, 1.0, -1.2, -2.7, -4.27]
STEM = [CHINE[0], (4.6, 1.0, 0.08), (2.4, -1.2, 0.28), (1.4, -2.7, 0.45), (2.8, -4.27, 0.3)]
BULB = [None, None, 0.95, 1.05, 0.5]                      # half-breadth of the bulb column (d = 7)
STATIONS = [12.0, 21.0, 32.0, 43.5, 56.0, 72.0, 104.0]
HALF = {1.0: [1.35, 2.45, 3.6, 4.7, 5.5, 5.7, 5.7],
        -1.2: [1.4, 2.35, 3.4, 4.45, 5.3, 5.6, 5.6],
        -2.7: [1.25, 2.05, 3.0, 4.0, 4.9, 5.3, 5.3],
        -4.27: [0.5, 0.9, 1.6, 2.4, 3.2, 3.7, 3.7]}
UPPER = [2.3, 3.7, None, 7.0, 6.4, 6.4, 6.4]              # where the level-0 edge lies


def hull_columns():
    cols = [STEM, [None, None] + [(7.0, LEVELS[k], BULB[k]) for k in (2, 3, 4)]]
    for i, d in enumerate(STATIONS):
        top = edge_at(CHINE, d) if d <= 43.5 else (d, WET, 6.4)
        cols.append([top] + [(d, h, HALF[h][i]) for h in LEVELS[1:]])
    keel = {1.0: 1.0, -1.2: -0.6, -2.7: -1.4, -4.27: -1.9}        # the run aft rises to the waterjets
    end = [(transom_d(WET), WET, 6.4)] + [(transom_d(keel[h]), keel[h], w) for h, w in zip(LEVELS[1:], (5.7, 5.5, 5.4, 5.3))]
    cols.append(end)
    return cols


def build_underwater():
    """Main hull (chine to keel) and the two side hulls."""
    m = Mesh()
    cols = hull_columns()
    stem, bulb, first = cols[0], cols[1], cols[2]
    both(m, [stem[0], first[0], first[1], stem[1]], (-0.3, -0.3, 1))
    both(m, [stem[1], first[1], first[2], bulb[2], stem[2]], (-0.3, 0, 1))
    for k in (2, 3):
        both(m, [stem[k], bulb[k], bulb[k + 1], stem[k + 1]], (-0.3, 0, 1))
        both(m, [bulb[k], first[k], first[k + 1], bulb[k + 1]], (0, 0, 1))
    for a, b in zip(cols[2:], cols[3:]):
        for k in range(4):
            both(m, [a[k], b[k], b[k + 1], a[k + 1]], (0, -0.4 if k else -0.2, 1))
    for k in range(4):                                   # the blunt stem between its two edges
        face(m, [stem[k], mirror(stem[k]), mirror(stem[k + 1]), stem[k + 1]], (-1, 0, 0))
    bottom = [stem[4], bulb[4]] + [c[4] for c in cols[2:]]
    for a, b in zip(bottom, bottom[1:]):
        face(m, [a, b, mirror(b), mirror(a)], (0, -1, 0))
    # side hulls: a wedge bow raked from the cross deck down to the water, then a V section
    def ama(d, keel, foot):
        """knuckle, outer foot, keel, inner side, cross-deck corner"""
        t = 1.0 if d is None else 0.0
        dd = (lambda h: transom_d(h)) if t else (lambda h: d)
        return [(dd(KNUCKLE_H), KNUCKLE_H, KNUCKLE_W), (dd(keel), keel, 14.2 + foot), (dd(keel), keel, 14.2 - foot),
                (dd(1.2), max(1.2, keel), 12.6), (dd(WET), WET, 10.8)]
    rings = [[(54.0, KNUCKLE_H, KNUCKLE_W), (56.6, 1.2, 15.0), (56.6, 1.2, 14.6), (55.2, 2.6, 13.0), (54.0, WET, 10.8)],
             ama(59.2, -1.5, 0.12), ama(68.0, -2.1, 0.35), ama(None, -2.1, 0.35)]
    cen = [(d, 1.5, 13.6) for d in (54, 59.2, 68, 121)]
    for (a, ca), (b, cb) in zip(zip(rings, cen), list(zip(rings, cen))[1:]):
        for k in range(4):
            for q in flat([a[k], a[k + 1], b[k + 1], b[k]]):
                c = [sum(p[i] for p in q) / len(q) for i in range(3)]
                both(m, q, (-0.05 if ca[0] < 60 else 0, c[1] - 1.5, c[2] - 13.6))
    first = rings[0]
    both(m, [first[0], first[1], first[2]], (-1, -0.8, 0))
    both(m, [first[0], first[2], first[3]], (-1, -0.8, 0))
    both(m, [first[0], first[3], first[4]], (-1, -0.8, 0))
    return m


def build_wetdeck():
    """Underside of the cross deck between the hulls."""
    m = Mesh()
    both(m, [CHINE[-1], (SIDE_D0, KNUCKLE_H, KNUCKLE_W), (SIDE_D0, WET, 10.8), (56.0, WET, 6.4)], (0, -1, 0))
    both(m, [(SIDE_D0, WET, 10.8), (56.0, WET, 6.4), (transom_d(WET), WET, 6.4), (transom_d(WET), WET, 10.8)], (0, -1, 0))
    return m


def build_foredeck():
    m = Mesh()
    hi = [edge_at(DECK_EDGE, d) for d in (0.0, 5.0, 10.0, 16.0, 21.0, 43.5)]
    for a, b in zip(hi, hi[1:]):
        face(m, [a, b, mirror(b), mirror(a)], (0, 1, 0))
    return m


def build_flightdeck():
    m = Mesh()
    aft, lip = LENGTH, 0.45
    # outboard of the hangar, and the deck itself
    face(m, [(DOOR_B[0], FLIGHT, TOP_W), (aft, FLIGHT, TOP_W), (aft, FLIGHT, -TOP_W), (DOOR_B[0], FLIGHT, -TOP_W)], (0, 1, 0))
    return m


def build_deck_edges():
    """Walkways beside the deckhouse and the deck lip over the transom."""
    m = Mesh()
    aft, lip = LENGTH, 0.45
    both(m, [SHOULDER_B, (SIDE_D0, FLIGHT, TOP_W), (AFT_B[0], FLIGHT, TOP_W), AFT_B], (0, 1, 0))
    both(m, [AFT_B, (AFT_B[0], FLIGHT, TOP_W), (DOOR_B[0], FLIGHT, TOP_W), DOOR_B], (0, 1, 0))
    td = transom_d(FLIGHT - lip)
    face(m, [(aft, FLIGHT, TOP_W), (aft, FLIGHT, -TOP_W), (aft, FLIGHT - lip, -TOP_W), (aft, FLIGHT - lip, TOP_W)], (1, 0, 0))
    face(m, [(aft, FLIGHT - lip, TOP_W), (aft, FLIGHT - lip, -TOP_W), (td, FLIGHT - lip, -TOP_W), (td, FLIGHT - lip, TOP_W)], (0, -1, 0))
    both(m, [(td, FLIGHT, TOP_W), (aft, FLIGHT, TOP_W), (aft, FLIGHT - lip, TOP_W), (td, FLIGHT - lip, TOP_W)], (0, 0, 1))
    return m


def door_d(h):
    return lerp(DOOR_B[0], DOOR_T[0], (h - FLIGHT) / (ROOF - FLIGHT))


def door_half(h):
    return lerp(DOOR_B[2], DOOR_T[2], (h - FLIGHT) / (ROOF - FLIGHT))


def build_deckhouse():
    m = Mesh()
    face(m, [FRONT_B, FRONT_T, mirror(FRONT_T), mirror(FRONT_B)], (-1, 0.2, 0))
    both(m, [FRONT_JOINT, FRONT_T, SHOULDER_T, SHOULDER_B], (-1, 0.2, 1))
    both(m, [SHOULDER_B, SHOULDER_T, AFT_T, AFT_B], (0, 0.2, 1))
    both(m, [AFT_B, AFT_T, DOOR_T, DOOR_B], (1, 0.2, 1))
    # hangar front round its two doors
    h1 = HANGAR['h1']
    def a(h, w):
        return (door_d(h), h, w)
    face(m, [a(ROOF, door_half(ROOF)), a(ROOF, -door_half(ROOF)), a(h1, -door_half(h1)), a(h1, door_half(h1))], (1, 0, 0))
    face(m, [a(h1, DOOR_W[0]), a(h1, -DOOR_W[0]), a(FLIGHT, -DOOR_W[0]), a(FLIGHT, DOOR_W[0])], (1, 0, 0))
    both(m, [a(h1, door_half(h1)), a(h1, DOOR_W[1]), a(FLIGHT, DOOR_W[1]), a(FLIGHT, door_half(FLIGHT))], (1, 0, 0))
    return m


def build_roof():
    m = Mesh()
    face(m, [FRONT_T, SHOULDER_T, mirror(SHOULDER_T), mirror(FRONT_T)], (0, 1, 0))
    face(m, [SHOULDER_T, AFT_T, mirror(AFT_T), mirror(SHOULDER_T)], (0, 1, 0))
    face(m, [AFT_T, DOOR_T, mirror(DOOR_T), mirror(AFT_T)], (0, 1, 0))
    return m


def build_masthouse():
    """The block the mast stands on: faceted front, engine-room louvres in its sides."""
    m = Mesh()
    base = [(50.4, 2.0), (52.6, 3.8), (66.2, 3.8)]
    top = [(52.2, 1.6), (53.9, 3.1), (64.6, 3.1)]
    lo = [(d, ROOF, w) for d, w in base]
    hi = [(d, ROOF2, w) for d, w in top]
    face(m, [lo[0], hi[0], mirror(hi[0]), mirror(lo[0])], (-1, 0.2, 0))
    both(m, [lo[0], hi[0], hi[1], lo[1]], (-1, 0.2, 1))
    both(m, [lo[1], hi[1], hi[2], lo[2]], (0, 0.2, 1))
    face(m, [lo[2], hi[2], mirror(hi[2]), mirror(lo[2])], (1, 0.2, 0))
    return m


def build_masthouse_roof():
    m = Mesh()
    a, b, c = (52.2, ROOF2, 1.6), (53.9, ROOF2, 3.1), (64.6, ROOF2, 3.1)
    face(m, [a, b, mirror(b), mirror(a)], (0, 1, 0))
    face(m, [b, c, mirror(c), mirror(b)], (0, 1, 0))
    return m


MAST_D = 56.6


def build_mast():
    m = Mesh()
    for side in (1, -1):
        beam(m, (53.4, ROOF2, side * 1.7), (55.9, 29.2, side * 0.5), 0.42, 0.3)
        beam(m, (60.6, ROOF2, side * 1.7), (57.3, 29.2, side * 0.5), 0.42, 0.3)
    box(m, 55.0, 59.6, 26.0, 26.25, -1.4, 1.4, bottom=True)              # lower platform
    box(m, 55.3, 57.9, 29.1, 29.4, -0.9, 0.9, bottom=True)              # yard platform
    beam(m, (MAST_D, 29.25, -3.7), (MAST_D, 29.25, 3.7), 0.26)            # main yard
    beam(m, (55.2, 26.1, -2.2), (55.2, 26.1, 2.2), 0.2)
    vprism(m, 57.4, 0.0, 29.4, 33.0, 0.28, 0.2, n=6)                      # topmast
    beam(m, (57.4, 32.2, -1.2), (57.4, 32.2, 1.2), 0.16)
    box(m, 57.0, 57.8, 33.0, 33.25, -0.75, 0.75)
    vprism(m, 57.4, 0.0, 33.25, 33.9, 0.32, n=6)
    for side in (1, -1):                                                  # ES-3601 ESM pods and aerials on the yard
        box(m, MAST_D - 0.35, MAST_D + 0.35, 29.38, 30.0, side * 3.45 - 0.22, side * 3.45 + 0.22)
        vprism(m, MAST_D, side * 1.35, 29.38, 30.3, 0.16, n=6)
        beam(m, (57.4, 31.2, side * 0.1), (58.3, 31.2, side * 0.75), 0.14)
        vprism(m, 58.3, side * 0.75, 31.25, 31.9, 0.2, n=6)
    box(m, 53.6, 55.0, 27.6, 27.75, -0.45, 0.45, bottom=True)              # navigation radar shelf
    beam(m, (55.0, 27.65, 0.0), (55.9, 27.65, 0.0), 0.24)
    for d, w, h0, h1 in ((MAST_D, 2.7, 29.3, 33.4), (MAST_D, 2.0, 29.3, 32.8), (MAST_D, -2.7, 29.3, 33.4), (63.6, -2.6, ROOF2, 29.6)):
        beam(m, (d, h0, w), (d, h1, w), 0.12, 0.05)                       # whip antennas
    return m


NAV_D, NAV_H = 54.1, 27.75


def build_nav_radar():
    """BridgeMaster E navigation radar: the slotted bar turns on its gearbox."""
    m = Mesh()
    vprism(m, NAV_D, 0.0, NAV_H, NAV_H + 0.32, 0.22, n=6)
    box(m, NAV_D - 0.13, NAV_D + 0.13, NAV_H + 0.32, NAV_H + 0.55, -1.15, 1.15, bottom=True)
    return m


def build_domes():
    """White satcom domes on the mast."""
    m = Mesh()
    dome(m, 56.0, 29.4, 0.0, 0.7)
    dome(m, 58.6, 26.25, 0.0, 0.7)
    return m


def build_giraffe():
    """The Sea Giraffe radar's truncated cone in front of the mast."""
    m = Mesh()
    vprism(m, 55.6, 0.0, ROOF2, 25.0, 1.5, 1.05, n=10)
    return m


def build_radomes():
    """The two grey domes on the roof beside the mast house, on their pedestals."""
    m = Mesh()
    for side in (1, -1):
        vprism(m, 55.4, side * 5.7, ROOF, 19.6, 0.75, n=8, top=False)
        dome(m, 55.4, 19.5, side * 5.7, 1.05)
    return m


def build_fittings():
    """Decoy launchers, life-raft canisters, sensors, bitts."""
    m = Mesh()
    for d, w, tilt in SRBOC:                              # Mk 36 SRBOC: angled blocks of six tubes
        s = 1 if w > 0 else -1
        solid(m, [[(d - 0.65, ROOF, w - 0.45), (d - 0.65, ROOF, w + 0.45), (d + 0.65, ROOF, w + 0.45), (d + 0.65, ROOF, w - 0.45)],
                  [(d - 0.65, ROOF + 1.05, w - 0.45 + 0.5 * s), (d - 0.65, ROOF + 1.05 - 0.35 * (s > 0), w + 0.45 + 0.5 * s),
                   (d + 0.65, ROOF + 1.05 - 0.35 * (s > 0), w + 0.45 + 0.5 * s), (d + 0.65, ROOF + 1.05, w - 0.45 + 0.5 * s)]],
              caps=(False, True))
    for side in (1, -1):
        for d in (66.5, 68.2, 69.9):                      # life-raft canisters along the walkway
            ring = [(0.36 * math.cos(math.pi * (k + 0.5) / 4), 0.36 * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)]
            solid(m, [[(dd, FLIGHT + 0.5 + y, side * 11.55 + x) for x, y in ring] for dd in (d - 0.7, d + 0.7)])
        vprism(m, 18.6, side * 1.1, 10.95, 11.7, 0.32, 0.38, n=8)          # capstans
        box(m, DOOR_T[0] - 0.75, DOOR_T[0] - 0.25, ROOF, ROOF + 0.55, side * 3.6 - 0.45, side * 3.6 + 0.45)   # floodlights
        box(m, 52.2, 53.0, ROOF, ROOF + 0.6, side * 7.2 - 0.3, side * 7.2 + 0.3)                             # searchlights
        box(m, 6.6, 7.4, 9.2, 9.75, side * 0.9 - 0.2, side * 0.9 + 0.2)    # bitts
        box(m, 30.0, 31.0, DECK_F, DECK_F + 0.5, side * 2.6 - 0.2, side * 2.6 + 0.2)
    vprism(m, 48.6, 0.0, ROOF, ROOF + 1.3, 0.25, n=6)                       # EO/FLIR director over the bridge
    dome(m, 48.6, ROOF + 1.3, 0.0, 0.42, n=8)
    # anchor housed flat against the raked nose
    solid(m, [[(d - 0.22, h, -0.35), (d - 0.22, h, 0.35), (d + 0.3, h, 0.35), (d + 0.3, h, -0.35)]
              for d, h in ((1.22, 6.1), (0.33, 7.2))], caps=(True, True))
    return m


def build_nulka(d):
    """The two Nulka decoy canisters on the roof (further forward where the 30 mm mounts stand)."""
    m = Mesh()
    for side in (1, -1):
        box(m, d - 0.4, d + 0.4, ROOF, ROOF + 1.5, side * 5.6 - 0.35, side * 5.6 + 0.35)
    return m


def build_hatch():
    """Hatch coaming on the foredeck (the strike module's launchers stand there instead)."""
    m = Mesh()
    box(m, 36.2, 38.0, DECK_F, DECK_F + 0.9, -0.9, 0.9)
    return m


SRBOC = [(59.0, 7.0, 1), (59.0, -7.0, 1), (61.0, 7.0, 1), (61.0, -7.0, 1)]


def rail(m, pts, out, h=1.05):
    """A guard rail (cut-out texture) along a polyline of deck points, seen from both sides."""
    for a, b in zip(pts, pts[1:]):
        q = [a, b, (b[0], b[1] + h, b[2]), (a[0], a[1] + h, a[2])]
        two_sided(m, q, out)
        two_sided(m, [mirror(p) for p in q], mirror(out))


def build_rails():
    m = Mesh()
    e = 0.12
    rail(m, [(d, h, w - e) for d, h, w in (edge_at(DECK_EDGE, x) for x in (27.0, 43.0))], (0, 0, 1))
    rail(m, [(56.0, FLIGHT, TOP_W - e), (82.8, FLIGHT, TOP_W - e)], (0, 0, 1))
    rail(m, [(SHOULDER_T[0], ROOF, SHOULDER_T[2] - e), (AFT_T[0], ROOF, AFT_T[2] - e)], (0, 0, 1))
    rail(m, [(AFT_T[0], ROOF, AFT_T[2] - e), (DOOR_T[0] - e, ROOF, DOOR_T[2] - e)], (0.5, 0, 1))
    two_sided(m, [(DOOR_T[0] - e, ROOF, 7.0 - e), (DOOR_T[0] - e, ROOF, -7.0 + e),
                  (DOOR_T[0] - e, ROOF + 1.05, -7.0 + e), (DOOR_T[0] - e, ROOF + 1.05, 7.0 - e)], (1, 0, 0))
    return m


def build_nets():
    """Safety nets round the flight deck, folded out."""
    m = Mesh()
    d0, d1 = DOOR_B[0] + 0.6, LENGTH - 0.6
    for s in (1, -1):
        two_sided(m, [(d0, FLIGHT - 0.12, s * TOP_W), (d1, FLIGHT - 0.12, s * TOP_W),
                      (d1, FLIGHT + 0.1, s * (TOP_W + 1.5)), (d0, FLIGHT + 0.1, s * (TOP_W + 1.5))], (0, 1, 0))
    two_sided(m, [(LENGTH, FLIGHT - 0.12, TOP_W - 0.6), (LENGTH, FLIGHT - 0.12, -TOP_W + 0.6),
                  (LENGTH + 1.4, FLIGHT + 0.1, -TOP_W + 0.6), (LENGTH + 1.4, FLIGHT + 0.1, TOP_W - 0.6)], (0, 1, 0))
    return m


# ══ Interiors: hangar, mission bay, boat bay ══════════════════════════════════════
def room(m, d0, d1, h0, h1, w0, w1, skip=()):
    """Inside faces of a box (a room looks inward); skip names: fore, aft, floor, roof, port, stbd."""
    f = {
        'fore': ([(d0, h0, w0), (d0, h0, w1), (d0, h1, w1), (d0, h1, w0)], (1, 0, 0)),
        'aft': ([(d1, h0, w0), (d1, h0, w1), (d1, h1, w1), (d1, h1, w0)], (-1, 0, 0)),
        'floor': ([(d0, h0, w0), (d1, h0, w0), (d1, h0, w1), (d0, h0, w1)], (0, 1, 0)),
        'roof': ([(d0, h1, w0), (d1, h1, w0), (d1, h1, w1), (d0, h1, w1)], (0, -1, 0)),
        'stbd': ([(d0, h0, w0), (d1, h0, w0), (d1, h1, w0), (d0, h1, w0)], (0, 0, 1)),
        'port': ([(d0, h0, w1), (d1, h0, w1), (d1, h1, w1), (d0, h1, w1)], (0, 0, -1)),
    }
    for k, (pts, out) in f.items():
        if k not in skip:
            face(m, pts, out)


def build_hangar():
    m = Mesh()
    h0, h1, w, d0 = HANGAR['h0'], HANGAR['h1'], HANGAR['w'], HANGAR['d0']
    d1b, d1t = door_d(h0) - 0.06, door_d(h1) - 0.06
    face(m, [(d0, h0, w), (d0, h0, -w), (d0, h1, -w), (d0, h1, w)], (1, 0, 0))
    face(m, [(d0, h0, w), (d1b, h0, w), (d1b, h0, -w), (d0, h0, -w)], (0, 1, 0))
    face(m, [(d0, h1, w), (d1t, h1, w), (d1t, h1, -w), (d0, h1, -w)], (0, -1, 0))
    both(m, [(d0, h0, w), (d1b, h0, w), (d1t, h1, w), (d0, h1, w)], (0, 0, -1))
    both(m, [(d1b, h0, w), (d1b, h0, DOOR_W[1]), (d1t, h1, DOOR_W[1]), (d1t, h1, w)], (-1, 0, 0))
    face(m, [(d1b, h0, DOOR_W[0]), (d1b, h0, -DOOR_W[0]), (d1t, h1, -DOOR_W[0]), (d1t, h1, DOOR_W[0])], (-1, 0, 0))
    return m


def build_bay():
    """The mission bay under the flight deck, open to the side ramp."""
    m = Mesh()
    b, r, w = BAY, RAMP, BAY['w']
    room(m, b['d0'], b['d1'], b['h0'], b['h1'], -w, w, skip=('stbd',))
    out = (0, 0, 1)
    face(m, [(b['d0'], b['h0'], -w), (r['d0'], b['h0'], -w), (r['d0'], b['h1'], -w), (b['d0'], b['h1'], -w)], out)
    face(m, [(r['d1'], b['h0'], -w), (b['d1'], b['h0'], -w), (b['d1'], b['h1'], -w), (r['d1'], b['h1'], -w)], out)
    face(m, [(r['d0'], r['h1'], -w), (r['d1'], r['h1'], -w), (r['d1'], b['h1'], -w), (r['d0'], b['h1'], -w)], out)
    # the passage through the side
    wl, wh = -side_w(r['h0']), -side_w(r['h1'])
    face(m, [(r['d0'], r['h0'], -w), (r['d1'], r['h0'], -w), (r['d1'], r['h0'], wl), (r['d0'], r['h0'], wl)], (0, 1, 0))
    face(m, [(r['d0'], r['h1'], -w), (r['d1'], r['h1'], -w), (r['d1'], r['h1'], wh), (r['d0'], r['h1'], wh)], (0, -1, 0))
    for d, s in ((r['d0'], 1), (r['d1'], -1)):
        face(m, [(d, r['h0'], -w), (d, r['h0'], wl), (d, r['h1'], wh), (d, r['h1'], -w)], (s, 0, 0))
    return m


CONTAINERS = [(68.0, 74.1), (75.0, 81.1), (82.0, 88.1)]          # 20 ft mission modules along the port wall


def build_containers():
    m = Mesh()
    for d0, d1 in CONTAINERS:
        box(m, d0, d1, BAY['h0'] + 0.02, BAY['h0'] + 2.6, 9.1, 11.54)
    return m


def build_boatbay():
    """Recess for the RHIB, dark inside, open to the side."""
    m = Mesh()
    b, w = BOAT, BAY['w'] + 0.05
    wl, wh = side_w(b['h0']), side_w(b['h1'])
    face(m, [(b['d0'], b['h0'], w), (b['d1'], b['h0'], w), (b['d1'], b['h1'], w), (b['d0'], b['h1'], w)], (0, 0, 1))
    face(m, [(b['d0'], b['h0'], w), (b['d1'], b['h0'], w), (b['d1'], b['h0'], wl), (b['d0'], b['h0'], wl)], (0, 1, 0))
    face(m, [(b['d0'], b['h1'], w), (b['d1'], b['h1'], w), (b['d1'], b['h1'], wh), (b['d0'], b['h1'], wh)], (0, -1, 0))
    for d, s in ((b['d0'], 1), (b['d1'], -1)):
        face(m, [(d, b['h0'], w), (d, b['h0'], wl), (d, b['h1'], wh), (d, b['h1'], w)], (s, 0, 0))
    return m


def build_rhib():
    """The rigid inflatable on its cradle, and the davit over it."""
    m = Mesh()
    h, w = BOAT['h0'] + 0.35, 13.2
    solid(m, [[(109.2, h + 0.75, w - 0.2), (109.2, h + 0.75, w + 0.2), (109.4, h + 0.35, w + 0.1), (109.4, h + 0.35, w - 0.1)],
              [(110.9, h + 0.85, w - 0.95), (110.9, h + 0.85, w + 0.95), (110.9, h, w + 0.4), (110.9, h, w - 0.4)],
              [(115.8, h + 0.75, w - 1.0), (115.8, h + 0.75, w + 1.0), (115.8, h, w + 0.5), (115.8, h, w - 0.5)]])
    box(m, 113.0, 114.0, h + 0.8, h + 1.7, w - 0.35, w + 0.35)
    beam(m, (112.4, BOAT['h1'] - 0.35, 11.9), (112.4, BOAT['h1'] - 0.35, 14.1), 0.35)
    return m


# ══ Moving parts ════════════════════════════════════════════════════════════════
def build_hangar_door(side):
    """A shutter that rolls up under the lintel (the renderer scales it about its top edge)."""
    m = Mesh()
    h0, h1 = FLIGHT + 0.02, HANGAR['h1']
    q = [(door_d(h0) - 0.03, h0, side * DOOR_W[0]), (door_d(h0) - 0.03, h0, side * DOOR_W[1]),
         (door_d(h1) - 0.03, h1, side * DOOR_W[1]), (door_d(h1) - 0.03, h1, side * DOOR_W[0])]
    two_sided(m, q, (1, 0, 0), 0.12)
    return m


def hangar_door_pivot(side):
    h1 = HANGAR['h1']
    return P(door_d(h1) - 0.03, h1, side * sum(DOOR_W) / 2)


RAMP_OPEN = None                # set below


def build_ramp():
    """The side ramp, closed flush with the hull side; hinged along its lower edge."""
    m = Mesh()
    r, t = RAMP, 0.18
    def s(d, h, off):
        return (d, h, -(side_w(h) + off))
    lo, hi = r['h0'] + 0.02, r['h1'] - 0.02
    d0, d1 = r['d0'] + 0.03, r['d1'] - 0.03
    outer = [s(d0, lo, 0), s(d1, lo, 0), s(d1, hi, 0), s(d0, hi, 0)]
    inner = [s(d0, lo, -t), s(d1, lo, -t), s(d1, hi, -t), s(d0, hi, -t)]
    solid(m, [inner, outer])
    return m


def ramp_pivot():
    return P((RAMP['d0'] + RAMP['d1']) / 2, RAMP['h0'], -side_w(RAMP['h0']))


# length of the ramp and the angle it swings through: down until its foot is 0.3 m above the water
RAMP_LEN = math.hypot(RAMP['h1'] - RAMP['h0'], side_w(RAMP['h0']) - side_w(RAMP['h1']))
RAMP_LEAN = math.degrees(math.atan2(side_w(RAMP['h0']) - side_w(RAMP['h1']), RAMP['h1'] - RAMP['h0']))
RAMP_FOOT = 0.3
RAMP_DROP = math.degrees(math.asin((RAMP['h0'] - RAMP_FOOT) / RAMP_LEN))
RAMP_OPEN = 90.0 + RAMP_LEAN + RAMP_DROP

# -- 57 mm Mk 110: faceted stealth cupola on the forecastle
GUN_D, GUN_TRUN, GUN_LEN = 23.2, 1.45, 4.6


def gun_section(h, d0, d1, w0, w1):
    """An octagon-ish level slice of the cupola: narrower at the front."""
    return [(GUN_D + d0, DECK_F + h, w0), (GUN_D + d0 + 0.55, DECK_F + h, w1), (GUN_D + d1 - 0.3, DECK_F + h, w1), (GUN_D + d1, DECK_F + h, w1 - 0.35),
            (GUN_D + d1, DECK_F + h, -w1 + 0.35), (GUN_D + d1 - 0.3, DECK_F + h, -w1), (GUN_D + d0 + 0.55, DECK_F + h, -w1), (GUN_D + d0, DECK_F + h, -w0)]


def build_gun_base():
    m = Mesh()
    vprism(m, GUN_D, 0.0, DECK_F, DECK_F + 0.4, 1.55, n=12)
    return m


def build_gun_turret():
    m = Mesh()
    solid(m, [gun_section(0.4, -2.1, 1.75, 0.75, 1.3), gun_section(1.2, -2.15, 2.0, 0.7, 1.45), gun_section(2.95, 0.15, 1.75, 0.45, 0.7)],
          caps=(True, True))
    return m


def build_gun_barrel():
    m = Mesh()
    h = DECK_F + GUN_TRUN
    def ring(d, r, n=8):
        return [(GUN_D + d, h + r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    solid(m, [ring(-1.2, 0.26), ring(-2.5, 0.22)])
    solid(m, [ring(-2.5, 0.12), ring(-GUN_LEN, 0.085)])
    solid(m, [ring(-GUN_LEN, 0.13), ring(-GUN_LEN - 0.35, 0.13)])
    return m


# -- SeaRAM on the hangar roof: Phalanx mount, radome and an 11-cell launcher
RAM_D, RAM_BASE, RAM_TRUN = 77.6, ROOF + 1.2, ROOF + 2.55
RAM_AHEAD, RAM_LEN = 0.5, 1.35              # launcher pivot ahead of the ring; its muzzle ahead of the pivot
RAM_W, RAM_H = 0.72, 0.55                    # half width / height of the launcher box


def build_searam_base():
    m = Mesh()
    box(m, RAM_D - 1.3, RAM_D + 1.3, ROOF, RAM_BASE, -1.3, 1.3)
    return m


def build_searam_mount():
    m = Mesh()
    vprism(m, RAM_D, 0.0, RAM_BASE, RAM_BASE + 0.35, 1.0, n=10, top=True)
    for s in (1, -1):                                    # yoke arms
        box(m, RAM_D - 0.75, RAM_D + 0.55, RAM_BASE + 0.35, RAM_TRUN + 0.65, s * 0.98 - 0.16, s * 0.98 + 0.16)
    box(m, RAM_D + 0.55, RAM_D + 1.15, RAM_BASE + 0.35, RAM_TRUN + 0.85, -0.85, 0.85)       # electronics
    box(m, RAM_D - 0.3, RAM_D + 1.0, RAM_TRUN + 0.65, RAM_TRUN + 0.95, -1.14, 1.14, bottom=True)
    return m


def build_searam_dome():
    m = Mesh()
    d, r, h = RAM_D + 0.35, 0.62, RAM_TRUN + 0.95
    rings = [[(d + r * k * math.cos(2 * math.pi * (i + 0.5) / 10), h + z, r * k * math.sin(2 * math.pi * (i + 0.5) / 10)) for i in range(10)]
             for z, k in ((0, 1), (1.15, 1), (1.5, 0.78), (1.7, 0.35))]
    solid(m, rings, caps=(False, True))
    return m


def build_searam_launcher():
    m = Mesh()
    p = RAM_D - RAM_AHEAD
    box(m, p - RAM_LEN, p + 1.05, RAM_TRUN - RAM_H, RAM_TRUN + RAM_H, -RAM_W, RAM_W, bottom=True)
    return m


def ram_cells():
    """(row, column) offsets (up, left; metres) of the 11 cells in the launcher's face."""
    return [(0.30, -0.45), (0.30, -0.15), (0.30, 0.15), (0.30, 0.45), (0.0, -0.3), (0.0, 0.0), (0.0, 0.3),
            (-0.30, -0.45), (-0.30, -0.15), (-0.30, 0.15), (-0.30, 0.45)]


# -- four .50 cal M2HB on pintles: two forward on the walkways, two aft on the hangar roof
M2 = [("FwdL", 56.8, FLIGHT, 11.2), ("FwdR", 56.8, FLIGHT, -11.2), ("AftL", 74.8, ROOF, 7.7), ("AftR", 74.8, ROOF, -7.7)]
M2_PIVOT, M2_TRUN = 0.95, 0.25               # height of the pintle head over the deck, trunnion over that
M2_LEN = 1.35


def build_m2_post(d, h, w):
    m = Mesh()
    vprism(m, d, w, h, h + M2_PIVOT, 0.22, 0.12, n=6)
    return m


def build_m2_cradle(d, h, w):
    """Cradle with a small splinter shield, faces the way the gun points (bow in the model)."""
    m = Mesh()
    y = h + M2_PIVOT
    box(m, d - 0.2, d + 0.25, y, y + 0.14, w - 0.16, w + 0.16, bottom=True)
    for s in (1, -1):
        two_sided(m, [(d - 0.42, y - 0.25, w + s * 0.12), (d - 0.30, y - 0.25, w + s * 0.52), (d - 0.30, y + 0.65, w + s * 0.52), (d - 0.42, y + 0.65, w + s * 0.12)],
                  (-1, 0, 0))
    box(m, d - 0.15, d + 0.15, y + 0.05, y + 0.32, w + 0.18, w + 0.4, bottom=True)          # ammunition can
    return m


def build_m2_gun(d, h, w):
    m = Mesh()
    y = h + M2_PIVOT + M2_TRUN
    box(m, d - 0.25, d + 0.55, y - 0.1, y + 0.1, w - 0.07, w + 0.07, bottom=True)
    beam(m, (d - 0.25, y, w), (d - M2_LEN, y, w), 0.09, 0.07)
    box(m, d + 0.55, d + 0.68, y - 0.1, y + 0.06, w - 0.12, w + 0.12, bottom=True)          # spade grips
    return m


# ══ Strike module: what the land-attack ship carries instead of all the guns above ══
# -- Surface-to-Surface Missile Module: 24 vertical Hellfire cells in a deck house where the 57 mm
#    stood, under two lids that swing outboard
SSMM = dict(d0=20.9, d1=26.3, w=1.7, h=1.35)
SSMM_ROWS, SSMM_COLS = 3, 8                  # cells across and along


def ssmm_cells():
    """(station, half-breadth) of the 24 cells."""
    return [(21.85 + 0.5 * k, 0.62 * (1 - r)) for k in range(SSMM_COLS) for r in range(SSMM_ROWS)]


def build_ssmm():
    m = Mesh()
    q, h0, h1 = SSMM, DECK_F, DECK_F + SSMM['h']
    def ring(h, o):
        return [(q['d0'] - o, h, -q['w'] - o), (q['d0'] - o, h, q['w'] + o), (q['d1'] + o, h, q['w'] + o), (q['d1'] + o, h, -q['w'] - o)]
    solid(m, [ring(h0, 0.16), ring(h1, 0.0)], caps=(False, True))
    for s in (1, -1):                                    # exhaust ducts along the sides
        box(m, 22.0, 25.2, h0, h0 + 0.75, s * 1.95 - 0.22, s * 1.95 + 0.22)
    box(m, 26.4, 27.1, h0, h0 + 1.0, -0.9, 0.9)          # power and control cabinet
    return m


def ssmm_lid_pivot(s):
    return P((SSMM['d0'] + SSMM['d1']) / 2, DECK_F + SSMM['h'] + 0.03, s * SSMM['w'])


def build_ssmm_lid(s):
    m = Mesh()
    q, h = SSMM, DECK_F + SSMM['h'] + 0.03
    a, c = sorted((s * 0.01, s * q['w']))
    box(m, q['d0'] + 0.05, q['d1'] - 0.05, h, h + 0.13, a, c, bottom=True)
    return m


# -- Naval Strike Missile: two launchers of four canisters across the foredeck ahead of the
#    bridge, the forward one firing to port and the after one to starboard
NSM = [(36.2, 1), (39.9, -1)]                # station, side it fires to
NSM_ELEV, NSM_LEN, NSM_R = 20.0, 4.15, 0.41
NSM_FOOT = 1.05                              # height of the lower canisters' axis over the deck, mid-length
NSM_PITCH = 0.92                             # canister spacing


def nsm_axis(d, s, row, t):
    """Point ``t`` metres along a canister's axis from its middle (row 0 below, 1 above)."""
    e = math.radians(NSM_ELEV)
    y = DECK_F + NSM_FOOT + row * NSM_PITCH * math.cos(e)
    x = -row * NSM_PITCH * math.sin(e)
    return d, y + 0.35 + t * math.sin(e), s * (x + t * math.cos(e))


def nsm_tubes():
    """(station, side, row) of the eight canisters in the order of the missiles' launch positions."""
    return [(d + o, s, row) for o, row in ((-0.46, 0), (0.46, 0), (-0.46, 1), (0.46, 1)) for d, s in NSM]


def build_nsm_canisters():
    m = Mesh()
    e, n = math.radians(NSM_ELEV), 8
    for d, s, row in nsm_tubes():
        rings = []
        for t, r in ((-NSM_LEN / 2, NSM_R), (NSM_LEN / 2, NSM_R)):
            c = nsm_axis(d, s, row, t)
            rings.append([(c[0] + r * math.cos(a), c[1] + r * math.sin(a) * math.cos(e), c[2] - s * r * math.sin(a) * math.sin(e))
                          for a in (2 * math.pi * (k + 0.5) / n for k in range(n))])
        solid(m, rings)
    return m


def build_nsm_frames():
    """The welded cradle under each launcher, the two clamp frames round its canisters and the blast deflector."""
    m = Mesh()
    e = math.radians(NSM_ELEV)
    for d, s in NSM:
        for t in (-1.35, 1.35):
            c0, c1 = nsm_axis(d, s, 0, t), nsm_axis(d, s, 1, t)
            lo, hi, half = -NSM_R - 0.1, NSM_R + 0.1, 1.0
            def at(c, up, along):
                return (c[1] + up * math.cos(e) + along * math.sin(e), s * ((c[2] * s) - up * math.sin(e) + along * math.cos(e)))
            for u in (-1, 1):                            # uprights of the clamp frame
                rings = []
                for c, k in ((c0, lo), (c1, hi)):
                    q0, q1 = at(c, k, -0.11), at(c, k, 0.11)
                    rings.append([(d + u * 0.97 - 0.07, *q0), (d + u * 0.97 + 0.07, *q0), (d + u * 0.97 + 0.07, *q1), (d + u * 0.97 - 0.07, *q1)])
                solid(m, rings)
                y, w = at(c0, lo, 0)
                box(m, d + u * 0.97 - 0.09, d + u * 0.97 + 0.09, DECK_F, y + 0.1, w - 0.09, w + 0.09)      # leg
            for c, k in ((c0, lo), (c0, NSM_PITCH / 2), (c1, hi)):                               # cross bars
                a, b2 = at(c, k - 0.05, -0.1), at(c, k - 0.05, 0.1)
                f, g = at(c, k + 0.05, 0.1), at(c, k + 0.05, -0.1)
                solid(m, [[(dd, *a), (dd, *b2), (dd, *f), (dd, *g)] for dd in (d - half, d + half)])
        # deflector behind the breech ends, leaning back
        b0 = -NSM_LEN / 2 * math.cos(e) - 0.75
        two_sided(m, [(d - 1.05, DECK_F, s * (b0 + 0.35)), (d + 1.05, DECK_F, s * (b0 + 0.35)), (d + 1.05, DECK_F + 1.7, s * b0), (d - 1.05, DECK_F + 1.7, s * b0)], (0, 0.2, s))
    return m


# -- two Mk 46 30 mm gun modules on the hangar roof
MK46 = [("L", 75.4, 6.2), ("R", 75.4, -6.2)]
MK46_BASE, MK46_TRUN, MK46_LEN = 0.55, 1.35, 3.3     # ring height, trunnion height, muzzle ahead of the trunnion
MK46_AHEAD = 0.7                             # trunnion ahead of the turret's axis


def build_mk46_base():
    m = Mesh()
    for _, d, w in MK46:
        box(m, d - 1.6, d + 1.6, ROOF, ROOF + 0.3, w - 1.6, w + 1.6)
        vprism(m, d, w, ROOF + 0.3, ROOF + MK46_BASE, 1.15, n=10, top=False)
    return m


def build_mk46_turret(d, w):
    """Faceted gun house with a sloped face, the sight on its left side and the stowage bin behind."""
    m = Mesh()
    def sec(h, f, a, wf, wa):
        y = ROOF + h
        return [(d - f, y, w - wf), (d - f, y, w + wf), (d - f + 0.8, y, w + wa), (d + a, y, w + wa), (d + a, y, w - wa), (d - f + 0.8, y, w - wa)]
    # the same cheek angle at every level keeps the plates flat
    solid(m, [sec(MK46_BASE + 0.02, 1.5, 1.3, 0.35, 1.05), sec(1.05, 1.6, 1.5, 0.55, 1.25), sec(2.0, 0.75, 1.35, 0.25, 0.95)])
    vprism(m, d + 0.25, w + 0.5, ROOF + 2.0, ROOF + 2.6, 0.27, n=8)            # electro-optical sight
    box(m, d - 0.25, d + 0.05, ROOF + 2.0, ROOF + 2.3, w - 0.7, w - 0.3)
    box(m, d + 1.42, d + 1.85, ROOF + 0.85, ROOF + 1.6, w - 0.8, w + 0.8, bottom=True)
    return m


def build_mk46_barrel(d, w):
    m = Mesh()
    p, h = d - MK46_AHEAD, ROOF + MK46_TRUN
    def ring(dd, r, n=8):
        return [(p - dd, h + r * math.cos(2 * math.pi * (k + 0.5) / n), w + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    solid(m, [ring(0.2, 0.24), ring(1.25, 0.19)])                               # recoil sleeve
    solid(m, [ring(1.25, 0.075), ring(MK46_LEN - 0.35, 0.06)], caps=(False, False))
    solid(m, [ring(MK46_LEN - 0.35, 0.095), ring(MK46_LEN, 0.095)])             # muzzle brake
    return m


# -- four waterjets under the transom; the outer pair steers and reverses with the rest
JETS = [-4.0, -1.5, 1.5, 4.0]
JET_H = -0.7


def build_jet(w):
    m = Mesh()
    n, d = 8, transom_d(JET_H) - 0.1
    rings = [[(dd, JET_H + r * math.cos(2 * math.pi * (k + 0.5) / n), w + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
             for dd, r in ((d, 0.85), (d + 0.9, 0.8), (d + 1.9, 0.6))]
    solid(m, rings, caps=(False, True))
    return m


def build_fins():
    """Retractable stabiliser fins (dry-dock photo) and the skegs of the side hulls."""
    m = Mesh()
    for s in (1, -1):
        a = [(47.5, -3.1, s * 3.6), (50.5, -3.1, s * 3.9), (50.5, -3.4, s * 3.9), (47.5, -3.4, s * 3.6)]
        b = [(48.4, -3.9, s * 6.6), (50.4, -3.9, s * 6.6), (50.4, -4.0, s * 6.6), (48.4, -4.0, s * 6.6)]
        solid(m, [a, b], caps=(False, True))
    return m


# ══ Assembly ═══════════════════════════════════════════════════════════════════
def bone(name, parent=None, pivot=(0, 0, 0), mesh=None, mat=None):
    b = {"name": name, "pivot": list(pivot)}
    if parent:
        b["parent"] = parent
    if mesh:
        b["_mesh"], b["_mat"] = mesh, mat or name
    return b


def bones_list():
    """Every bone of both ships, and the names only the (normal, strike) one has. They share one
    texture; build() leaves the other ship's parts out of each model."""
    r = "root"
    out = [
        bone("root"),
        bone("topsides", r, mesh=build_topsides(), mat="hull"),
        bone("underwater", r, mesh=build_underwater(), mat="under"),
        bone("wetdeck", r, mesh=build_wetdeck(), mat="wet"),
        bone("foredeck", r, mesh=build_foredeck(), mat="deck"),
        bone("flightdeck", r, mesh=build_flightdeck(), mat="flight"),
        bone("deck_edges", r, mesh=build_deck_edges(), mat="deck"),
        bone("deckhouse", r, mesh=build_deckhouse(), mat="house"),
        bone("roof", r, mesh=build_roof(), mat="roof"),
        bone("masthouse", r, mesh=build_masthouse(), mat="house"),
        bone("masthouse_roof", r, mesh=build_masthouse_roof(), mat="roof"),
        bone("mast", r, mesh=build_mast(), mat="mast"),
        bone("domes", r, mesh=build_domes(), mat="white"),
        bone("giraffe", r, mesh=build_giraffe(), mat="cone"),
        bone("radomes", r, mesh=build_radomes(), mat="radome"),
        bone("fittings", r, mesh=build_fittings(), mat="fitting"),
        bone("rails", r, mesh=build_rails(), mat="rail"),
        bone("nets", r, mesh=build_nets(), mat="net"),
        bone("hangar", r, mesh=build_hangar(), mat="hangar"),
        bone("bay", r, mesh=build_bay(), mat="bay"),
        bone("containers", r, mesh=build_containers(), mat="container"),
        bone("boatbay", r, mesh=build_boatbay(), mat="recess"),
        bone("rhib", r, mesh=build_rhib(), mat="rubber"),
        bone("fins", r, mesh=build_fins(), mat="foul"),
        bone("hatch", r, mesh=build_hatch(), mat="fitting"),
        bone("nulka", r, mesh=build_nulka(74.8), mat="fitting"),
        bone("gun_base", r, mesh=build_gun_base(), mat="fitting"),
        bone("searam_base", r, mesh=build_searam_base(), mat="fitting"),
        bone("move_hangarDoorL", r, hangar_door_pivot(1), build_hangar_door(1), "door"),
        bone("move_hangarDoorR", r, hangar_door_pivot(-1), build_hangar_door(-1), "door"),
        bone("move_sideRamp", r, ramp_pivot(), build_ramp(), "ramp"),
        bone("move_navRadar", r, P(NAV_D, NAV_H), build_nav_radar(), "fitting"),
        bone("move_gunTurret", r, P(GUN_D, DECK_F + 0.4), build_gun_turret(), "gun"),
        bone("move_gunBarrel", "move_gunTurret", P(GUN_D - 0.6, DECK_F + GUN_TRUN), build_gun_barrel(), "metal"),
        bone("move_searam", r, P(RAM_D, RAM_BASE), build_searam_mount(), "gun"),
        bone("move_searamDome", "move_searam", P(RAM_D, RAM_BASE), build_searam_dome(), "white"),
        bone("move_searamLauncher", "move_searam", P(RAM_D - RAM_AHEAD, RAM_TRUN), build_searam_launcher(), "launcher"),
    ]
    at = len(out)
    for name, d, h, w in M2:
        out.append(bone("m2_post" + name, r, mesh=build_m2_post(d, h, w), mat="metal"))
        out.append(bone("move_m2" + name, r, P(d, h + M2_PIVOT, w), build_m2_cradle(d, h, w), "gunmetal"))
        out.append(bone("move_m2Gun" + name, "move_m2" + name, P(d, h + M2_PIVOT + M2_TRUN, w), build_m2_gun(d, h, w), "metal"))
    guns = {b["name"] for b in out[at:]} | {"hatch", "nulka", "gun_base", "searam_base"} | {b["name"] for b in out if b["name"].startswith(("move_gun", "move_searam"))}
    strike = [
        bone("nulka_fwd", r, mesh=build_nulka(68.0), mat="fitting"),
        bone("ssmm", r, mesh=build_ssmm(), mat="ssmm"),
        bone("nsm_canisters", r, mesh=build_nsm_canisters(), mat="canister"),
        bone("nsm_frames", r, mesh=build_nsm_frames(), mat="metal"),
        bone("mk46_base", r, mesh=build_mk46_base(), mat="fitting"),
        bone("move_ssmmLidL", r, ssmm_lid_pivot(1), build_ssmm_lid(1), "lid"),
        bone("move_ssmmLidR", r, ssmm_lid_pivot(-1), build_ssmm_lid(-1), "lid"),
    ]
    for side, d, w in MK46:
        strike.append(bone("move_mk46" + side, r, P(d, ROOF + MK46_BASE, w), build_mk46_turret(d, w), "gun"))
        strike.append(bone("move_mk46Barrel" + side, "move_mk46" + side, P(d - MK46_AHEAD, ROOF + MK46_TRUN, w), build_mk46_barrel(d, w), "gunmetal"))
    out += strike
    modules = guns, {b["name"] for b in strike}
    for i, w in enumerate(JETS):
        out.append(bone(f"move_jet{i + 1}", r, P(transom_d(JET_H), JET_H, w), build_jet(w), "metal"))
    return out, modules


def is_moving(name):
    return name.startswith("move_")


def merge_static(bones):
    """Every part that never moves goes into one 'static' bone: one draw, no bone transforms."""
    static = {"name": "static", "parent": "root", "pivot": [0, 0, 0]}
    pos, nrm, uv, polys = [], [], [], []
    out = [bones[0], static]
    for b in bones[1:]:
        if is_moving(b["name"]):
            out.append(b)
            continue
        pm = b.get("poly_mesh")
        op, on, ou = len(pos), len(nrm), len(uv)
        pos += pm["positions"]
        nrm += pm["normals"]
        uv += pm["uvs"]
        polys += [[[v[0] + op, v[1] + on, v[2] + ou] for v in poly] for poly in pm["polys"]]
    static["poly_mesh"] = {"normalized_uvs": True, "positions": pos, "normals": nrm, "uvs": uv, "polys": polys}
    return out


TEX_W = TEX_H = 2048
TEXELS_PER_M = 20.0
PAINTED = {"hull", "under", "wet", "deck", "flight", "house", "roof", "mast", "cone", "fitting", "rail", "net",
           "hangar", "bay", "container", "door", "ramp", "gun", "launcher", "gunmetal", "recess", "ssmm", "lid", "canister"}
FINE = {"canister": 0.6, "ssmm": 0.8, "under": 0.4, "wet": 0.25, "hangar": 0.5, "bay": 0.3, "container": 0.75, "recess": 0.6, "roof": 0.75, "mast": 0.5, "net": 0.6, "rail": 0.8, "fitting": 0.75}


def metric(p):
    """Model px -> painter frame in metres: x = half-breadth (port +), y = height, z = station d."""
    return (p[0] / PX, p[1] / PX - FLOAT_RAISE, p[2] / PX + MID)


def canister_axis(n, p):
    """Texel rows of an NSM canister run along its axis, so its bands are straight."""
    e = math.radians(NSM_ELEV)
    a = (math.cos(e) * (1 if p[2] < 38 else -1), math.sin(e), 0.0)
    return a if abs(sum(x * y for x, y in zip(a, n))) < 0.02 else None


def texture_and_uvs(bones):
    import uv_atlas as ua
    import paint_independence as pi
    atlas = ua.Atlas(TEX_W, TEX_H, density=TEXELS_PER_M, metric=metric, painted=PAINTED,
                     align=True, level_walls=True, fine=FINE, along={"canister": canister_axis})
    for b in bones:
        m = b.get("_mesh")
        if m is not None:
            m.mats = [b["_mat"]] * len(m.polys)
            atlas.add_mesh(b["name"], m)
    atlas.pack()
    os.makedirs(os.path.dirname(TEX_OUT), exist_ok=True)
    pi.paint(atlas, TEX_OUT)
    print(f"atlas: {len(atlas.charts)} charts, {atlas.fill:.0%} of {TEX_W}x{TEX_H} used")


def animations(strike):
    """SBW plays animation.<weapon key in snake_case>.fire on a shot: the barrels recoil
    (geo +z is aft). Everything else is driven by the renderer."""
    def recoil(bone_name, px, back):
        return {"animation_length": back, "bones": {bone_name: {"position": {"0": [0, 0, 0], "0.04": [0, 0, px], f"{back}": [0, 0, 0]}}}}
    anims = ({f"animation.mk46_{n}.fire": recoil("move_mk46Barrel" + side, 2.5, 0.15) for n, side in (("left", "L"), ("right", "R"))}
             if strike else {"animation.mk110.fire": recoil("move_gunBarrel", 4.5, 0.2)})
    return {"format_version": "1.8.0", "animations": anims}


def build():
    bones, modules = bones_list()
    texture_and_uvs(bones)
    for b in bones:
        m = b.pop("_mesh", None)
        b.pop("_mat", None)
        if m is not None:
            b["poly_mesh"] = m.to_json()
        if OPEN and b["name"] == "move_sideRamp":
            b["rotation"] = [0, 0, -RAMP_OPEN]
        if OPEN and b["name"].startswith("move_ssmmLid"):
            b["rotation"] = [0, 0, LID_OPEN * (1 if b["name"].endswith("L") else -1)]
    if OPEN:
        bones = [b for b in bones if not b["name"].startswith("move_hangarDoor")]
    for strike in (False, True):
        write(NAMES[strike], [b for b in bones if b["name"] not in modules[not strike]], strike)


def write(name, bones, strike):
    bones = merge_static(bones)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry." + name, "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 100, "visible_bounds_height": 34, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}
    out = os.path.join(OUT_DIR if PREVIEW else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle'), name + '.geo.json')
    with open(out, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    polys = sum(len(b.get("poly_mesh", {}).get("polys", [])) for b in bones)
    print(f"wrote {os.path.relpath(out)}: {len(bones)} bones, {polys} polys")
    if PREVIEW:
        return
    anim = os.path.join(ASSETS, 'animations', 'bedrock', 'vehicle', name + '.animation.json')
    os.makedirs(os.path.dirname(anim), exist_ok=True)
    with open(anim, 'w') as f:
        json.dump(animations(strike), f, indent=1)
    sys.path.insert(0, os.path.join(HERE, '..', 'bbmesh'))
    import geo_bbmodel
    bb = os.path.join(HERE, name + '.bbmodel')
    geo_bbmodel.geo_to_bbmodel(out, TEX_OUT, bb)
    print(f"wrote {os.path.relpath(anim)} and {os.path.relpath(bb)}")


if __name__ == '__main__':
    build()
