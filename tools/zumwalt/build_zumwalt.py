#!/usr/bin/env python3
"""
Generates the Zumwalt-class destroyer (USS Zumwalt, DDG-1000, CPS refit) Bedrock model for
SBW, from the real dimensions, so the tumblehome hull and faceted deckhouse stay exact and
can be regenerated after tweaks.

Scale 1:1.5 (1 block = 1.5 m). Real ship: length 190 m, beam 24.6 m, draft 8.4 m.
Model axes (Bedrock / SBW convention): +Y up, bow toward -Z, origin at mid-length on the
centreline, FLOAT_RAISE below the waterline (where SBW's ship physics floats the entity).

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

SCALE = 1.5                    # metres per block
PX = 16.0 / SCALE              # model px per metre
LENGTH = 190.0
BEAM = 24.6
DRAFT = 8.4
MID = LENGTH / 2

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
OUT_DIR = os.path.join(HERE, 'out')                 # previews (OPEN=1 / OUT_NAME) go here
PREVIEW = os.environ.get("OPEN") == "1" or "OUT_NAME" in os.environ
OUT = (os.path.join(OUT_DIR, os.environ.get('OUT_NAME', 'zumwalt.geo.json')) if PREVIEW
       else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle', 'zumwalt.geo.json'))
TEX_OUT = (os.path.join(OUT_DIR, 'zumwalt.png') if PREVIEW
           else os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle', 'zumwalt.png'))
ANIM_OUT = os.path.join(ASSETS, 'animations', 'bedrock', 'vehicle', 'zumwalt.animation.json')
BBMODEL_OUT = os.path.join(HERE, 'zumwalt.bbmodel')


# SBW's ship physics floats the entity with its origin ~0.2 blocks below the water surface
# (measured in game), so the model sits this much above the origin to put the waterline on
# the water.
FLOAT_RAISE = 0.2 * SCALE          # metres


def P(d, h, w=0.0):
    """Ship coords (metres) -> model px."""
    return [round(w * PX, 4), round((h + FLOAT_RAISE) * PX, 4), round((d - MID) * PX, 4)]


# ── Hull form ─────────────────────────────────────────────────────────────────
TUMBLEHOME = math.radians(10.0)    # sides lean inward above the waterline
DECK_H = 8.5                       # freeboard at the deck edge (flat, no sheer)
STEM_DECK_D = 15.0                 # inverted bow: stem rakes aft from the WL tip to the deck here
FOREFOOT_D = 14.0                  # below water the forefoot rakes aft and reaches full draft here
STERN_LIFT_D = 120.0               # the bottom rises from here toward the transom (clears the props)
TRANSOM_DEPTH = 2.2                # transom bottom below the waterline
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
        return DRAFT + (TRANSOM_DEPTH - DRAFT) * t ** 0.7
    return DRAFT


# Below-water section shape as (fraction of depth, fraction of waterline half-breadth)
BILGE = [(0.0, 1.0), (0.30, 1.0), (0.55, 0.97), (0.72, 0.90), (0.84, 0.76), (0.93, 0.55), (1.0, FLAT_KEEL)]


def hull_bottom(d, w):
    """Depth of the hull surface below the waterline at station d, half-breadth w."""
    wl = waterplane(d)
    dep = depth(d)
    k = abs(w) / wl if wl > 0 else 1.0
    pts = list(reversed(BILGE))                       # (f, k) from the keel outwards
    if k <= pts[0][1]:
        return dep
    for (f0, k0), (f1, k1) in zip(pts, pts[1:]):
        if k0 <= k <= k1:
            t = (k - k0) / (k1 - k0) if k1 > k0 else 0.0
            return dep * (f0 + (f1 - f0) * t)
    return 0.0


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
            95.0, 110.0, 120.0, 128.0, 136.0, 145.0, 155.0, 165.0, 174.0, 182.0, LENGTH]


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
            if i == len(a) - 2 and da >= STEM_DECK_D:      # flat deck: see build_deck()
                continue
            for side in (1, -1):
                q = [a[i], a[i + 1], b[i + 1], b[i]]
                q = [[p[0] * side, p[1], p[2]] for p in q]
                m.face_from(inside, *q)
    if underwater:
        return m
    build_transom(m)
    return m


# Stern boat bay (two 11 m RHIBs launch over a stern ramp): opening in the transom
BOAT_DOOR_W = 4.0                 # half-width of the transom opening
BOAT_DOOR_H = (0.8, 6.0)          # bottom / top above the waterline
BOAT_BAY_LEN = 22.0               # bay runs forward under the flight deck


def transom_half_w(h):
    """Half-breadth of the transom outline at height h (single-valued from keel to deck)."""
    pts = section(LENGTH)
    for (h0, w0), (h1, w1) in zip(pts[1:-1], pts[2:-1]):
        lo, hi = sorted((h0, h1))
        if lo <= h <= hi and hi > lo:
            return w0 + (w1 - w0) * (h - h0) / (h1 - h0)
    return pts[1][1] if h <= pts[1][0] else pts[-2][1]


def build_transom(m):
    """Flat transom face in horizontal bands, leaving the stern boat-door opening."""
    pts = section(LENGTH)
    hs = sorted({h for h, _ in pts[1:-1]} | set(BOAT_DOOR_H))
    for h0, h1 in zip(hs, hs[1:]):
        cut = BOAT_DOOR_H[0] <= h0 and h1 <= BOAT_DOOR_H[1]
        w0, w1 = transom_half_w(h0), transom_half_w(h1)
        cols = [(-w0, -w1), (w0, w1)] if not cut else [(-w0, -w1), (-BOAT_DOOR_W, -BOAT_DOOR_W),
                                                         (BOAT_DOOR_W, BOAT_DOOR_W), (w0, w1)]
        for (la, lb), (ra, rb) in zip(cols[::2], cols[1::2]):
            m.face(P(LENGTH, h0, la), P(LENGTH, h0, ra), P(LENGTH, h1, rb), P(LENGTH, h1, lb), out=[0, 0, 1])


def build_boat_bay():
    """Boat bay interior behind the stern door (faces look into the bay)."""
    m = Mesh()
    d0 = LENGTH - BOAT_BAY_LEN
    h0, h1 = BOAT_DOOR_H
    w = BOAT_DOOR_W
    c = P(LENGTH - BOAT_BAY_LEN / 2, (h0 + h1) / 2)
    for q in ([P(d0, h0, -w), P(LENGTH, h0, -w), P(LENGTH, h0, w), P(d0, h0, w)],      # floor
              [P(d0, h1, -w), P(LENGTH, h1, -w), P(LENGTH, h1, w), P(d0, h1, w)],      # ceiling
              [P(d0, h0, w), P(LENGTH, h0, w), P(LENGTH, h1, w), P(d0, h1, w)],        # port wall
              [P(d0, h0, -w), P(LENGTH, h0, -w), P(LENGTH, h1, -w), P(d0, h1, -w)],    # starboard wall
              [P(d0, h0, -w), P(d0, h0, w), P(d0, h1, w), P(d0, h1, -w)]):             # forward bulkhead
        mid = centroid(q)
        m.face(*q, out=[c[k] - mid[k] for k in range(3)])
    return m


def build_stern_door():
    """Stern door (local to move_sternDoor): hinged on its bottom edge, folds aft into a ramp."""
    m = Mesh()
    h0, h1 = BOAT_DOOR_H
    w = BOAT_DOOR_W - 0.04
    box(m, LENGTH - 0.2, LENGTH - 0.02, h0, h1 - 0.04, -w, w)
    return m


def deck_edge(d):
    """Deck-edge half-width at station d, interpolated the same way the hull skin is."""
    for a, b in zip(STATIONS, STATIONS[1:]):
        if a <= d <= b:
            wa, wb = section(a)[-2][1], section(b)[-2][1]
            return wa + (wb - wa) * (d - a) / (b - a)
    raise ValueError(d)


def build_deck(holes, d_from, d_to):
    """Flat deck between stations d_from..d_to, with rectangular openings ``holes`` =
    (d0, d1, w0, w1) (w signed, port positive) under hatches and doors."""
    m = Mesh()
    breaks = sorted({d for d in STATIONS if d_from <= d <= d_to} | {d_from, d_to}
                    | {x for h in holes for x in h[:2] if d_from <= x <= d_to})
    for da, db in zip(breaks, breaks[1:]):
        live = [h for h in holes if h[0] <= da and db <= h[1]]
        cuts = sorted({x for h in live for x in h[2:]})
        cols = [None] + cuts + [None]                 # None = the deck edge on that side
        for wl, wr in zip(cols, cols[1:]):
            if wl is not None and wr is not None and any(h[2] <= wl and wr <= h[3] for h in live):
                continue                              # inside an opening
            def w_at(w, d, sgn):
                return w if w is not None else sgn * deck_edge(d)
            q = [P(da, DECK_H, w_at(wl, da, -1)), P(db, DECK_H, w_at(wl, db, -1)),
                 P(db, DECK_H, w_at(wr, db, 1)), P(da, DECK_H, w_at(wr, da, 1))]
            m.face(*q, out=[0, 1, 0])
    return m


def well(m, d0, d1, w0, w1, depth_m, top=None):
    """Open-topped well below a deck opening: 4 walls + floor, all facing into the opening."""
    top = DECK_H if top is None else top
    bot = top - depth_m
    c = P((d0 + d1) / 2, top, (w0 + w1) / 2)
    corners = [(d0, w0), (d1, w0), (d1, w1), (d0, w1)]
    for (da, wa), (db, wb) in zip(corners, corners[1:] + corners[:1]):
        q = [P(da, top, wa), P(db, top, wb), P(db, bot, wb), P(da, bot, wa)]
        mid = centroid(q)
        m.face(*q, out=[c[k] - mid[k] for k in range(3)])
    m.face(P(d0, bot, w0), P(d1, bot, w0), P(d1, bot, w1), P(d0, bot, w1), out=[0, 1, 0])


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
DH_BASE_W = 10.8                  # nominal half-width at the deck (the walls actually follow deck_edge)
HANGAR_H = 9.0                    # hangar roof above the deck
TOWER_H = 21.0                    # tower roof above the deck (photos: ~2.4x the freeboard)
TOWER_AFT = 128.0                 # tower meets the hangar block here (at the hangar roof)
LOWER_SLOPE = math.radians(10.0)  # deckhouse sides up to the hangar roof (same as the hull)
UPPER_SLOPE = LOWER_SLOPE         # one straight slope from the deck to the tower roof (photos)


SHOULDER_H = 2.4                 # aft corner shoulder blocks above the hangar roof
SHOULDER_D0 = 135.0              # their forward end (aft end at the hangar face)
SHOULDER_W_IN = 3.7              # their inboard side (outboard: flush with the deckhouse walls)


HANGAR_DOOR_W = 3.6              # half-width of the hangar door (7.2 m: the open leaves must fit the wall pockets)
HANGAR_DOOR_H = 6.0
HANGAR_DEPTH = 14.0               # hangar interior, forward from the door


def dh_half_w(y, d=None):
    """Deckhouse side half-width at height y above the deck. The walls stand on the deck edge
    and carry the hull's tumblehome straight on up (flush with the hull sides) to the hangar
    roof, then lean in more steeply."""
    base = DH_BASE_W if d is None else deck_edge(d)
    if y <= HANGAR_H:
        return base - y * math.tan(LOWER_SLOPE)
    return base - HANGAR_H * math.tan(LOWER_SLOPE) - (y - HANGAR_H) * math.tan(UPPER_SLOPE)


TOWER_FRONT_RAKE = 10.0          # front face: how far aft the roof edge is from the deck edge
TOWER_AFT_RAKE = 8.0             # aft face above the hangar roof rakes forward about as steeply
# corner faces (photos): one flat face each, wide at the deck and narrowing up to the roof
TOWER_CHAMFER_BOT, TOWER_CHAMFER_TOP = 6.5, 1.2   # corner face width at the deck / under the crown
CROWN_H = 2.6                    # the top of the tower turns in: one more raked wall all round below the roof
CROWN_IN = 1.5                   # how far that wall steps the roof edge in
TOWER_LIP = 0.0                  # no overhang: the faces run straight from the deck to the roof


def tower_chamfer(y):
    """Corner-face width at height y: one straight taper from the deck to the top of the main
    faces, so each corner face is a single flat face (photos)."""
    return TOWER_CHAMFER_BOT + (TOWER_CHAMFER_TOP - TOWER_CHAMFER_BOT) * max(0.0, y) / (TOWER_H - CROWN_H)


def tower_ring_m(y, aft_chamfer=True):
    """Plan of the tower at height y above the deck, in ship metres (d, h, w): a rectangle with
    corner faces, front face raked aft, aft face (above the hangar roof) raked forward."""
    d_f = DH_FRONT + TOWER_FRONT_RAKE * y / TOWER_H
    d_a = (TOWER_AFT if y <= HANGAR_H
           else TOWER_AFT - TOWER_AFT_RAKE * (y - HANGAR_H) / (TOWER_H - HANGAR_H))
    cf = tower_chamfer(y)
    ca = cf if aft_chamfer else 0.0
    wf, wa = dh_half_w(y, d_f + cf), dh_half_w(y, d_a - ca)
    h = DECK_H + y
    return [(d_f, h, wf - cf), (d_f + cf, h, wf), (d_a - ca, h, wa), (d_a, h, wa - ca),
            (d_a, h, -(wa - ca)), (d_a - ca, h, -wa), (d_f + cf, h, -wf), (d_f, h, -(wf - cf))]


def tower_ring(y, aft_chamfer=True, grow=0.0):
    return [P(*q) for q in tower_ring_m(y, aft_chamfer)]


# corner pairs of a ring: (point on the front/aft face, point on the side face)
_CORNERS = ((0, 1), (3, 2), (4, 5), (7, 6))


def crown_ring():
    """The roof edge: the main faces' top stepped in CROWN_IN on every side and raised CROWN_H.
    Each crown corner point is put on the plane of the corner face below it, so every corner
    face runs on as one flat face from the deck (aft: the hangar roof) to the roof."""
    top = tower_ring_m(TOWER_H - CROWN_H)
    low_f, low_a = tower_ring_m(0.0), tower_ring_m(HANGAR_H)
    y = DECK_H + TOWER_H
    out = [None] * 8
    for fi, si in _CORNERS:
        low = low_f if fi in (0, 7) else low_a
        a, b, c = low[fi], low[si], top[fi]
        u = [b[k] - a[k] for k in range(3)]
        v = [c[k] - a[k] for k in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        rhs = sum(n[k] * a[k] for k in range(3))
        df = CROWN_IN if fi in (0, 7) else -CROWN_IN       # front face steps aft, aft face forward
        d = top[fi][0] + df                                # face point: d fixed, solve w
        w = (rhs - n[0] * d - n[1] * y) / n[2]
        out[fi] = (d, y, w)
        ws = top[si][2] - math.copysign(CROWN_IN, top[si][2])   # side point: w fixed, solve d
        d = (rhs - n[1] * y - n[2] * ws) / n[0]
        out[si] = (d, y, ws)
    return [P(*q) for q in out]


def tower_d_front(y):
    """Station of the tower's front face at height y above the deck (upper tower incl. lip)."""
    return DH_FRONT + TOWER_FRONT_RAKE * y / TOWER_H - (TOWER_LIP if y >= HANGAR_H else 0.0)


def outward(quad, ref):
    """Quad wound so its normal points away from ``ref`` (a point inside the solid)."""
    n = Mesh._normal(quad)
    c = centroid(quad)
    if sum(n[k] * (c[k] - ref[k]) for k in range(3)) < 0:
        quad = [quad[1], quad[0], quad[3], quad[2]]
    return quad


# The tower faces are kept flush: no inset array panels or apertures (asked for a flush look).
SPY_PANELS = ()
APERTURES = ()


def build_deckhouse():
    """Tower + hangar block (static), SPY-3 array faces and apertures."""
    m = Mesh()
    arrays = Mesh()
    lower = [tower_ring(0.0, False), tower_ring(HANGAR_H, False)]
    loft_rings(m, lower, cap_top=False)
    lip0, lip1, top = tower_ring(HANGAR_H), tower_ring(HANGAR_H, grow=TOWER_LIP), tower_ring(TOWER_H - CROWN_H)
    crown = crown_ring()
    ref = centroid(top + lower[1])
    # lip: the horizontal underside of the overhang, from the lower walls out to the upper ones
    for j in (range(8) if TOWER_LIP > 0 else ()):
        k = (j + 1) % 8
        m.face(*outward([lower[1][j], lower[1][k], lip1[k], lip1[j]], [ref[0], ref[1] + 1e4, ref[2]]))
    # upper tower faces; the panelled faces are built from insets
    panels = {}
    for e, u0, u1, v0, v1 in SPY_PANELS + APERTURES:
        panels.setdefault(e, []).append((u0, u1, v0, v1))
    for j in range(8):                                   # crown: the walls turning in to the roof
        k = (j + 1) % 8
        m.face(*outward([top[j], top[k], crown[k], crown[j]], ref))
    for j in range(8):
        k = (j + 1) % 8
        quad = outward([lip1[j], lip1[k], top[k], top[j]], ref)
        if j not in panels:
            m.face(*quad)
            continue
        flipped = quad[0] is not lip1[j]
        rects = []
        for u0, u1, v0, v1 in panels[j]:
            rects.append((1 - u1, 1 - u0, v0, v1) if flipped else (u0, u1, v0, v1))
        inset_rects(m, arrays, quad, rects, depth=0.25 * PX)
    m.face_from(ref, *crown)                             # roof
    # hangar block behind the tower, sides in the same planes as the tower's lower part
    hang = []
    for y in (0.0, HANGAR_H):
        w, wa = dh_half_w(y, TOWER_AFT), dh_half_w(y, DH_AFT)
        h = DECK_H + y
        hang.append([P(TOWER_AFT, h, w), P(DH_AFT, h, wa), P(DH_AFT, h, -wa), P(TOWER_AFT, h, -w)])
    loft_rings(m, hang, skip=lambda i, j: j in (1, 3))
    # aft face toward the flight deck: closed (no hangar opening)
    w0, w9 = dh_half_w(0.0, DH_AFT), dh_half_w(HANGAR_H, DH_AFT)
    m.face_from(P(DH_AFT - 5.0, DECK_H + 4.0), P(DH_AFT, DECK_H, w0), P(DH_AFT, DECK_H, -w0),
                P(DH_AFT, DECK_H + HANGAR_H, -w9), P(DH_AFT, DECK_H + HANGAR_H, w9))
    # raked shoulder blocks on the aft corners of the hangar roof, carrying the Mk 46 mounts
    for side in (1, -1):
        rings = []
        for y, ins in ((HANGAR_H, 0.0), (HANGAR_H + SHOULDER_H, 0.7)):
            h = DECK_H + y
            wo0, wo1 = dh_half_w(y, SHOULDER_D0 + ins), dh_half_w(y, DH_AFT - 0.6 - ins)
            wi = SHOULDER_W_IN + ins
            pts = [P(SHOULDER_D0 + ins, h, side * wi), P(DH_AFT - 0.6 - ins, h, side * wi),
                   P(DH_AFT - 0.6 - ins, h, side * wo1), P(SHOULDER_D0 + ins, h, side * wo0)]
            rings.append(pts if side > 0 else pts[::-1])
        loft_rings(m, rings)
    # small raised block at the aft end of the hangar roof (photos), sides leaning in
    y0, y1 = DECK_H + HANGAR_H, DECK_H + HANGAR_H + 2.6
    loft_rings(m, [[P(DH_AFT - 11.0, y0, 3.6), P(DH_AFT - 1.5, y0, 3.6), P(DH_AFT - 1.5, y0, -3.6), P(DH_AFT - 11.0, y0, -3.6)],
                   [P(DH_AFT - 10.0, y1, 2.9), P(DH_AFT - 2.2, y1, 2.9), P(DH_AFT - 2.2, y1, -2.9), P(DH_AFT - 10.0, y1, -2.9)]])
    interior = None
    return m, arrays, interior


def inset_rects(frame_mesh, panel_mesh, quad, rects, depth):
    """Planar ``quad`` with several recessed rectangles (u0, u1, v0, v1): the face is cut into
    a grid along the rectangles' edges, cells inside a rectangle are recessed."""
    a, b, c, d = quad

    def at(u, v):
        bot = [a[k] + (b[k] - a[k]) * u for k in range(3)]
        tp = [d[k] + (c[k] - d[k]) * u for k in range(3)]
        return [bot[k] + (tp[k] - bot[k]) * v for k in range(3)]
    us = sorted({0.0, 1.0, *[r[0] for r in rects], *[r[1] for r in rects]})
    vs = sorted({0.0, 1.0, *[r[2] for r in rects], *[r[3] for r in rects]})
    out = Mesh._normal(quad)
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            um, vm = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            cell = [at(us[i], vs[j]), at(us[i + 1], vs[j]), at(us[i + 1], vs[j + 1]), at(us[i], vs[j + 1])]
            if not any(r[0] < um < r[1] and r[2] < vm < r[3] for r in rects):
                frame_mesh.face(*cell, out=out)
    for u0, u1, v0, v1 in rects:
        inset_panel(frame_mesh, panel_mesh, [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)],
                    0.0, 1.0, 0.0, 1.0, depth)


HANGAR_LEAF_SLIDE = HANGAR_DOOR_W - 0.2     # how far each leaf slides sideways to open


def build_hangar_leaf(side):
    """One leaf of the two-part hangar door (local to move_hangarDoorL/R). The leaves run in a
    track just behind the door frame and slide apart sideways into pockets in the hangar
    walls (position animation along x, +/- HANGAR_LEAF_SLIDE)."""
    m = Mesh()
    slide = HANGAR_LEAF_SLIDE * side if OPEN else 0.0
    w0, w1 = sorted((side * 0.02, side * (HANGAR_DOOR_W + 0.15)))
    box(m, DH_AFT - 0.34, DH_AFT - 0.14, DECK_H + 0.02, DECK_H + HANGAR_DOOR_H + 0.1, w0 + slide, w1 + slide)
    return m


MAST_D = 113.5                   # sensor mast on the aft part of the tower roof


def build_mast():
    """Tower-top equipment: low faceted mast base with a tall pole, yard and sensor head."""
    m = Mesh()
    y0 = DECK_H + TOWER_H
    cap = [[P(MAST_D - 3.2, y0, 2.0), P(MAST_D + 3.2, y0, 2.0), P(MAST_D + 3.2, y0, -2.0), P(MAST_D - 3.2, y0, -2.0)],
           [P(MAST_D - 2.4, y0 + 1.4, 1.3), P(MAST_D + 2.4, y0 + 1.4, 1.3), P(MAST_D + 2.4, y0 + 1.4, -1.3), P(MAST_D - 2.4, y0 + 1.4, -1.3)]]
    loft_rings(m, cap)
    prism_y(m, MAST_D, 0.0, y0 + 1.4, y0 + RADAR_PLATE_Y - 0.6, 0.22, 0.14)   # tapering pole
    box(m, MAST_D - 0.1, MAST_D + 0.1, y0 + 6.2, y0 + 6.4, -1.6, 1.6)    # yard
    for w in (-1.5, 1.5):                                               # whip antennas
        box(m, MAST_D - 0.04, MAST_D + 0.04, y0 + 6.4, y0 + 8.0, w - 0.04, w + 0.04)
    box(m, MAST_D - 0.6, MAST_D + 0.6, y0 + 7.4, y0 + 8.2, -0.45, 0.45)  # sensor head
    box(m, 101.5, 104.5, y0, y0 + 0.9, -1.5, 1.5)                       # radome plinth
    return m


RADAR_PLATE_Y = 9.6              # rotating radar plate on top of the mast pole (above the roof)


def build_radomes():
    """White radome on the tower roof."""
    m = Mesh()
    dome(m, 103.0, DECK_H + TOWER_H + 0.9, 0.0, 1.6)
    return m


def build_radar_plate():
    """Rotating surface-search radar plate on the mast top (local to move_radarPlate, which turns
    about the pole axis while the radar is on): a short pedestal and a flat, slightly tilted
    rectangular array with a back frame."""
    m = Mesh()
    y = DECK_H + TOWER_H + RADAR_PLATE_Y
    prism_y(m, MAST_D, 0.0, y - 0.6, y, 0.28, 0.22)                        # turning pedestal
    lo, hi = y + 0.05, y + 1.05
    t = 0.12                                                               # plate thickness
    face = [[P(MAST_D - t, lo, -1.4), P(MAST_D + t, lo, -1.4), P(MAST_D + t, lo, 1.4), P(MAST_D - t, lo, 1.4)],
            [P(MAST_D - t - 0.18, hi, -1.3), P(MAST_D + t - 0.18, hi, -1.3), P(MAST_D + t - 0.18, hi, 1.3), P(MAST_D - t - 0.18, hi, 1.3)]]
    loft_rings(m, face, cap_bottom=True)
    box(m, MAST_D + t, MAST_D + t + 0.18, lo + 0.2, hi - 0.25, -0.5, 0.5)  # back-end electronics box
    return m


def prism_y(m, d, w, h0, h1, r0, r1, n=8):
    """Faceted vertical cylinder / cone at (d, w) from height h0 to h1."""
    rings = []
    for h, r in ((h0, r0), (h1, r1)):
        rings.append([P(d + r * math.cos(2 * math.pi * i / n), h, w + r * math.sin(2 * math.pi * i / n))
                      for i in range(n)])
    loft_rings(m, rings, cap_top=True, cap_bottom=True)


def dome(m, d, h, w, r, n=10, stacks=4):
    """Hemispherical radome on a short skirt, centred at (d, w) with its base at height h."""
    rings = [[P(d + r * math.cos(2 * math.pi * i / n), h, w + r * math.sin(2 * math.pi * i / n)) for i in range(n)]]
    for s in range(1, stacks + 1):
        a = (math.pi / 2) * s / (stacks + 0.6)
        rr, yy = r * math.cos(a), h + 0.25 * r + r * math.sin(a)
        rings.append([P(d + rr * math.cos(2 * math.pi * i / n), yy, w + rr * math.sin(2 * math.pi * i / n)) for i in range(n)])
    rings.insert(1, [P(d + r * math.cos(2 * math.pi * i / n), h + 0.25 * r, w + r * math.sin(2 * math.pi * i / n)) for i in range(n)])
    loft_rings(m, rings, cap_top=True, cap_bottom=True)


# ── Underwater: shafts, brackets, propellers, rudders, sonar bulge ──────────
PROP_BLADES = 5                   # change here: blades are one mesh placed by bone rotation
PROP_D = 176.0                    # propeller disc station
PROP_X = 5.4                      # shaft half-spacing
PROP_DEPTH = 5.9                  # shaft axis below the waterline (horizontal shafts)
PROP_R = 2.3                      # 4.6 m diameter
HUB_R = 0.70
SHAFT_FROM = 136.0                # shafts leave the hull here
SHAFT_R = 0.32
RUDDER_D = 183.5                  # rudder stock station (quarter chord)


def prism_z(m, d0, d1, h, w, r0, r1=None, n=10):
    """Faceted cylinder/cone along the ship axis (d0 -> d1) centred at (h, w), capped."""
    r1 = r0 if r1 is None else r1
    rings = []
    for d, r in ((d0, r0), (d1, r1)):
        rings.append([P(d, h + r * math.sin(2 * math.pi * (i + 0.5) / n), w + r * math.cos(2 * math.pi * (i + 0.5) / n))
                      for i in range(n)])
    loft_rings(m, rings, cap_top=r1 > 1e-3, cap_bottom=r0 > 1e-3)


def build_shafting(side):
    """Shaft, two V-brackets and the hub fairing for one side (static, part of the hull)."""
    m = Mesh()
    w = side * PROP_X
    prism_z(m, SHAFT_FROM, PROP_D - 0.9, -PROP_DEPTH, w, SHAFT_R)
    for d in (152.0, PROP_D - 3.2):                    # intermediate and main V-brackets
        for lean in (-1, 1):
            foot_w = w + lean * 1.6 * side
            foot_h = -hull_bottom(d, foot_w)
            # each leg starts just inside the bracket boss (r 0.5) on its own side of the shaft
            dx, dy = foot_w - w, (foot_h + 0.6) + PROP_DEPTH
            k = 0.42 / math.hypot(dx, dy)
            root_w, root_h = w + dx * k, -PROP_DEPTH + dy * k
            legs = [P(d - 0.9, root_h, root_w), P(d + 0.9, root_h, root_w)]
            # thin streamlined leg: a flat quad pair from the shaft up into the hull
            a, b = legs
            c = P(d + 0.9, foot_h + 0.6, foot_w)
            dd = P(d - 0.9, foot_h + 0.6, foot_w)
            t = [0.12 * PX, 0, 0]
            q1 = [a, b, c, dd]
            q2 = [[p[0] + t[0], p[1], p[2]] for p in q1]
            # the edge on the shaft axis is buried in the shaft (and shared by both legs): no face
            loft_rings(m, [q1, q2], cap_top=True, cap_bottom=True, skip=lambda i, j: j == 0)
        prism_z(m, d - 1.0, d + 1.0, -PROP_DEPTH, w, SHAFT_R + 0.18)    # bracket boss
    return m


def build_hub():
    """Spinning hub with its tail cone (local to move_propeller*, centred on the shaft axis)."""
    m = Mesh()
    prism_z(m, PROP_D - 0.9, PROP_D + 0.7, -PROP_DEPTH, 0.0, HUB_R, n=10)
    prism_z(m, PROP_D + 0.7, PROP_D + 1.9, -PROP_DEPTH, 0.0, HUB_R, 0.05, n=10)
    return m


def build_blade(hand):
    """One blade, pointing straight up from the hub, skewed and pitched; ``hand`` = +1/-1 mirrors
    the pitch for the opposite-turning propeller. Placed around the hub by bone rotation."""
    m = Mesh()
    radii = [HUB_R * 0.9, 1.1, 1.6, 2.0, PROP_R]
    chord = [0.9, 1.25, 1.4, 1.2, 0.35]
    skew = [0.0, 0.05, 0.18, 0.35, 0.55]               # tip swept back against rotation
    pitch = [math.radians(a) for a in (52, 42, 33, 28, 24)]
    thick = [0.20, 0.14, 0.10, 0.07, 0.04]
    face, back = [], []
    for r, c, sk, ph, th in zip(radii, chord, skew, pitch, thick):
        # chord line in the (w, d) plane at height r: rotated by the pitch angle about the radius
        lead = (-hand * (c / 2) * math.cos(ph) + hand * sk, -(c / 2) * math.sin(ph))
        trail = (hand * (c / 2) * math.cos(ph) + hand * sk, (c / 2) * math.sin(ph))
        nrm = (math.sin(ph) * hand, -math.cos(ph))     # blade-face normal in (w, d)
        for side_pts, sgn in ((face, 1), (back, -1)):
            off = (nrm[0] * th / 2 * sgn, nrm[1] * th / 2 * sgn)
            side_pts.append([P(PROP_D + lead[1] + off[1], -PROP_DEPTH + r, lead[0] + off[0]),
                             P(PROP_D + trail[1] + off[1], -PROP_DEPTH + r, trail[0] + off[0])])
    inside = P(PROP_D, -PROP_DEPTH + 1.5, 0.0)
    for i in range(len(radii) - 1):
        for strip in (face, back):
            m.face_from(inside, strip[i][0], strip[i][1], strip[i + 1][1], strip[i + 1][0])
        for k in (0, 1):                              # leading / trailing edges
            m.face_from(inside, face[i][k], face[i + 1][k], back[i + 1][k], back[i][k])
    for k in (0, -1):                                 # root and tip caps
        m.face_from(inside, face[k][0], face[k][1], back[k][1], back[k][0])
    return m


def build_rudder(side):
    """Spade rudder (local to move_rudder*, stock at its quarter chord)."""
    m = Mesh()
    w = side * PROP_X
    top_h = -min(hull_bottom(RUDDER_D - 1.0, w), hull_bottom(RUDDER_D + 3.0, w)) + 0.3   # into the hull
    bot_h = -7.2
    chord_top, chord_bot = 4.0, 3.2
    rings = []
    for h, c in ((top_h, chord_top), (bot_h, chord_bot)):
        le, te, t = RUDDER_D - 0.25 * c, RUDDER_D + 0.75 * c, 0.28
        rings.append([P(le, h, w), P(le + 0.3 * c, h, w + t), P(te, h, w), P(le + 0.3 * c, h, w - t)])
    loft_rings(m, rings, cap_top=True, cap_bottom=True)
    return m


def build_sonar_bulge():
    """Subtle bow sonar bulge: a smooth low swelling of the forefoot, fully below the waterline."""
    m = Mesh()
    rings = []
    for d, r in ((6.0, 0.0), (6.4, 0.7), (7.2, 1.05), (8.5, 1.25), (11.0, 1.3), (16.0, 1.3)):
        n = 10
        rings.append([P(d, -6.6 + r * 0.85 * math.sin(2 * math.pi * (i + 0.5) / n),
                        r * math.cos(2 * math.pi * (i + 0.5) / n)) for i in range(n)])
    loft_rings(m, rings[1:], cap_top=False, cap_bottom=False)
    tip = P(6.0, -6.6)
    inside = P(10.0, -6.6)
    for i in range(10):
        m.face_from(inside, tip, rings[1][i], rings[1][(i + 1) % 10])
    return m


# ── Weapons ───────────────────────────────────────────────────────────────────
OPEN = os.environ.get("OPEN") == "1"          # preview only: bind hatches open

# CPS: four 87-inch tubes (3 missiles each) in a 2x2 block on the foredeck.
# The 2x2 arrangement is an approximation: no source shows the tube layout.
CPS_D = 46.0                     # block centre station (foredeck order from the bow: PVLS, CPS, AGS 1, AGS 2)
CPS_PITCH = 3.4                  # tube centre spacing (fore-aft and athwartships)
CPS_HATCH = 2.8                  # square hatch over each 2.2 m tube
CPS_DEPTH = 3.6                  # visible tube depth below the deck
CPS_MISSILE_R = 0.44             # ~34.5 in missiles, three per tube
CPS_HATCH_OPEN = 110.0


def cps_tubes():
    """(index, station, half-breadth) of each tube: 0 fore-port, 1 fore-stbd, 2 aft-port, 3 aft-stbd."""
    out = []
    for i, (fd, side) in enumerate(((-1, 1), (-1, -1), (1, 1), (1, -1))):
        out.append((i, CPS_D + fd * CPS_PITCH / 2, side * CPS_PITCH / 2))
    return out


def cps_hole(d, w):
    h = CPS_HATCH / 2
    return (d - h, d + h, w - h, w + h)


def cps_missile_tops(d, w):
    """Nose-tip positions (ship coords) of the 3 missiles in a tube, packed in a triangle."""
    tops = []
    for k in range(3):
        a = math.radians(90 + 120 * k)
        tops.append((d + 0.62 * math.sin(a), DECK_H - 0.25, w + 0.62 * math.cos(a)))
    return tops


def build_cps_block():
    m = Mesh()
    for _, d, w in cps_tubes():
        well(m, *cps_hole(d, w), CPS_DEPTH)
    return m


def build_cps_hatch(d, w):
    m = Mesh()
    h = CPS_HATCH / 2 - 0.05
    box(m, d - h, d + h, DECK_H - 0.18, DECK_H, w - h, w + h)
    return m


def build_cps_missile(top):
    d, h, w = top
    m = Mesh()
    body_top = h - 0.65
    rings = []
    for y, r in ((DECK_H - CPS_DEPTH + 0.1, CPS_MISSILE_R), (body_top, CPS_MISSILE_R), (h, 0.06)):
        rings.append([P(d + r * math.sin(2 * math.pi * (i + 0.5) / 10), y, w + r * math.cos(2 * math.pi * (i + 0.5) / 10))
                      for i in range(10)])
    loft_rings(m, rings, cap_top=True, cap_bottom=False)
    return m


# PVLS: 20 Mk 57 modules packed in one block of 4 rows x 5 columns between the CPS and the
# AGS. The forward 10 modules are split into 2x2 cells (40 cells, one hatch each: 30 ESSM,
# 10 SM-6); each of the aft 10 modules holds one Tomahawk under a single module-size hatch.
# Hatches hinge on the module's outboard edge so neighbours swing apart.
PVLS_MOD = 1.9                   # module size (square)
PVLS_GAP = 0.3                   # deck strip between modules
PVLS_ROWS, PVLS_COLS = 4, 5
PVLS_CELL_ROWS = 2               # module rows split into cells (forward); the rest are Tomahawk modules
PVLS_D = 38.0                    # block centre station (foremost; the hull is just wide enough from ~34 m)
PVLS_DEPTH = 1.0
PVLS_HATCH_OPEN = 93.0
TLAM_HATCH_OPEN = 100.0
# Cell loadout (cell order: rows from forward, port to starboard); the data ShootPos lists use
# these ranges, so launch position i of a weapon is cell first + i.
PVLS_LOAD = (("essm", 0, 30), ("sm6", 30, 10))


def pvls_modules():
    """(module index, station, half-breadth) row by row from forward, port first."""
    pitch = PVLS_MOD + PVLS_GAP
    out = []
    for r in range(PVLS_ROWS):
        for c in range(PVLS_COLS):
            out.append((len(out), PVLS_D + (r - (PVLS_ROWS - 1) / 2) * pitch,
                        ((PVLS_COLS - 1) / 2 - c) * pitch))
    return out


def tlam_modules():
    """(Tomahawk index, station, half-breadth, hinge side) of the 10 single-missile modules."""
    out = []
    for mi, d, w in pvls_modules()[PVLS_CELL_ROWS * PVLS_COLS:]:
        out.append((len(out), d, w, 1 if w > 0.01 else -1))
    return out


def pvls_hole(d, w):
    h = PVLS_MOD / 2
    return (d - h, d + h, w - h, w + h)


def pvls_cells():
    """(cell index, station, half-breadth, side) for the 40 cells: rows of 10 from forward, port
    first. ``side`` (+1 port, -1 starboard) is the module edge the cell's hatch hinges on."""
    q = PVLS_MOD / 4
    mods = pvls_modules()
    out = []
    for r in range(PVLS_CELL_ROWS * 2):
        for c in range(PVLS_COLS * 2):
            _, d, w = mods[(r // 2) * PVLS_COLS + c // 2]
            dd = -q if r % 2 == 0 else q
            side = 1 if c % 2 == 0 else -1
            out.append((len(out), d + dd, w + side * q, side))
    return out


def build_pvls_block():
    m = Mesh()
    for _, d, w in pvls_modules():
        well(m, *pvls_hole(d, w), PVLS_DEPTH)
    floor = DECK_H - PVLS_DEPTH
    for _, cd, cw, _ in pvls_cells():                  # canister lids on the well floor
        box(m, cd - 0.36, cd + 0.36, floor, floor + 0.06, cw - 0.36, cw + 0.36)
    for _, d, w, _ in tlam_modules():                  # one big canister per Tomahawk module
        box(m, d - 0.8, d + 0.8, floor, floor + 0.06, w - 0.8, w + 0.8)
    return m


def build_pvls_hatch(d, w):
    m = Mesh()
    h = PVLS_MOD / 4 - 0.03
    box(m, d - h, d + h, DECK_H - 0.12, DECK_H, w - h, w + h)
    return m


def build_tlam_hatch(d, w):
    m = Mesh()
    h = PVLS_MOD / 2 - 0.04
    box(m, d - h, d + h, DECK_H - 0.14, DECK_H, w - h, w + h)
    return m


# Mk 46 30 mm guns in stealth housings on the aft corners of the hangar roof
MK46_D = 139.0
MK46_W = 5.4
MK46_ROOF = DECK_H + HANGAR_H + SHOULDER_H   # on top of the shoulder blocks


def build_mk46_housing(w):
    """Mk 46 Mod 2 gun weapon system: low turned base ring and an angular stealth gun house
    with a raked front glacis and sloped sides, the EO sight pod on its outboard cheek and
    the ammunition drum housing at the back (barrel bones point forward at yaw 0)."""
    m = Mesh()
    y0 = MK46_ROOF
    prism_y(m, MK46_D, w, y0, y0 + 0.28, 1.35, 1.3, n=12)                    # base ring
    yb = y0 + 0.28
    rings = [[P(MK46_D - 1.25, yb, w - 1.0), P(MK46_D + 1.45, yb, w - 1.0), P(MK46_D + 1.45, yb, w + 1.0), P(MK46_D - 1.25, yb, w + 1.0)],
             [P(MK46_D - 1.05, yb + 0.55, w - 0.95), P(MK46_D + 1.45, yb + 0.55, w - 0.95), P(MK46_D + 1.45, yb + 0.55, w + 0.95), P(MK46_D - 1.05, yb + 0.55, w + 0.95)],
             [P(MK46_D - 0.25, yb + 1.1, w - 0.7), P(MK46_D + 1.25, yb + 1.1, w - 0.7), P(MK46_D + 1.25, yb + 1.1, w + 0.7), P(MK46_D - 0.25, yb + 1.1, w + 0.7)]]
    loft_rings(m, rings, cap_bottom=True)
    out = 1 if w > 0 else -1                                                  # outboard cheek
    box(m, MK46_D - 0.55, MK46_D + 0.35, yb + 0.55, yb + 1.2, *sorted((w + out * 0.92, w + out * 1.32)))   # EO sight pod
    box(m, MK46_D - 0.5, MK46_D - 0.42, yb + 0.7, yb + 1.05, *sorted((w + out * 1.32, w + out * 1.36)))   # sight window frame
    box(m, MK46_D + 1.45, MK46_D + 1.75, yb + 0.1, yb + 0.75, w - 0.6, w + 0.6)                          # drum housing
    box(m, MK46_D + 0.2, MK46_D + 0.6, yb + 1.1, yb + 1.25, w - 0.25, w + 0.25)                         # roof hatch
    return m


def build_mk46_barrel(w):
    """Cradle and recoil sleeve of the 30 mm Bushmaster II (elevates about the trunnion)."""
    m = Mesh()
    y = MK46_ROOF + 0.75
    box(m, MK46_D - 1.15, MK46_D - 0.85, y - 0.32, y + 0.32, w - 0.3, w + 0.3)   # mantlet block
    prism_z(m, MK46_D - 1.15, MK46_D - 2.1, y, w, 0.2, 0.17, n=8)               # recoil sleeve
    return m


MK46_RECOIL = 0.25


def build_mk46_tube(w):
    """Barrel with its muzzle brake (recoils along the sleeve)."""
    m = Mesh()
    y = MK46_ROOF + 0.75
    prism_z(m, MK46_D - 2.1 + MK46_RECOIL + 0.05, MK46_D - 4.1, y, w, 0.09, n=8)
    prism_z(m, MK46_D - 4.1, MK46_D - 4.45, y, w, 0.14, n=8)                    # muzzle brake
    return m


# Aft 155 mm Advanced Gun System (Mount 62), still fitted: faceted stealth shield, /62 barrel
# Mount 1 ahead of mount 2, just forward of the deckhouse. Mount 2's barrel reaches 11 m ahead of
# its centre and mount 1's shield ends 5.4 m behind its own, so 17 m apart the barrel clears it at
# any bearing; the CPS block ends ahead of mount 1's muzzle.
AGS_D = 63.0                     # mount 1 centre station
AGS2_D = 80.0                    # mount 2, its shield ending just short of the deckhouse (85.5 m)
AGS_TRUNNION_DD, AGS_TRUNNION_H = -1.4, 2.0   # trunnion relative to the mount centre / above deck
AGS_TRUNNION = (AGS_D + AGS_TRUNNION_DD, AGS_TRUNNION_H)
AGS_BARREL = 9.6                 # 155 mm x 62 calibres
AGS_RECOIL = 0.9                 # metres the tube runs back on firing
# faceted stealth shield, front to back: (station offset, height, half-width at the deck, at the
# knee (60 % up) and at the roof)
AGS_SHIELD = ((-5.0, 0.5, 2.0, 1.9, 1.6), (-3.8, 2.2, 2.6, 2.5, 1.7), (-1.6, 3.2, 2.8, 2.7, 1.9),
              (3.0, 3.5, 2.8, 2.7, 2.0), (4.6, 3.3, 2.6, 2.4, 1.7), (5.4, 2.4, 2.2, 2.0, 1.4))


def build_ags_base(dc):
    """Fixed barbette ring the turret turns on."""
    m = Mesh()
    rings = []
    for y in (DECK_H, DECK_H + 0.35):
        rings.append([P(dc + 3.1 * math.cos(2 * math.pi * (i + 0.5) / 16), y, 3.1 * math.sin(2 * math.pi * (i + 0.5) / 16))
                      for i in range(16)])
    loft_rings(m, rings, cap_top=True)
    return m


def build_ags_shield(dc):
    """Turret (yaw bone): the faceted shield with its gun-port frame and a sighting box."""
    m = Mesh()
    rings = []
    for dd, hgt, wb, wk, wt in AGS_SHIELD:
        d, y0 = dc + dd, DECK_H + 0.35
        rings.append([P(d, y0, wb), P(d, y0 + 0.6 * hgt, wk), P(d, y0 + hgt, wt),
                      P(d, y0 + hgt, -wt), P(d, y0 + 0.6 * hgt, -wk), P(d, y0, -wb)])
    loft_rings(m, rings, cap_top=True, cap_bottom=True)
    td = dc + AGS_TRUNNION_DD
    th = DECK_H + AGS_TRUNNION_H
    box(m, td - 2.3, td - 1.3, th - 0.95, th + 0.95, -0.95, 0.95)           # gun-port frame
    box(m, dc + 0.4, dc + 2.0, DECK_H + 3.65, DECK_H + 4.15, 0.9, 1.7)    # gunner's sight box
    box(m, dc + 0.9, dc + 1.5, DECK_H + 4.15, DECK_H + 4.35, 1.1, 1.5)    # sight head
    box(m, dc + 3.6, dc + 4.4, DECK_H + 3.75, DECK_H + 4.0, -1.4, -0.4)   # vent housing
    return m


def build_ags_mantlet(dc):
    """Barrel (pitch bone): mantlet block and the fixed cradle round the breech."""
    m = Mesh()
    d0, y = dc + AGS_TRUNNION_DD, DECK_H + AGS_TRUNNION_H
    box(m, d0 - 1.4, d0 + 1.0, y - 0.6, y + 0.6, -0.65, 0.65)
    prism_z(m, d0 - 1.6, d0 - 1.4, y, 0.0, 0.52, n=12)                      # sleeve collar
    return m


def build_ags_tube(dc):
    """Recoiling part: thermal jacket, slim chase and the muzzle collar."""
    m = Mesh()
    d0, y = dc + AGS_TRUNNION_DD, DECK_H + AGS_TRUNNION_H
    tip = d0 - AGS_BARREL
    prism_z(m, d0 - 1.4 + AGS_RECOIL + 0.1, d0 - 4.6, y, 0.0, 0.40, n=12)   # thermal jacket
    prism_z(m, d0 - 4.6, d0 - 5.0, y, 0.0, 0.40, 0.29, n=12)
    prism_z(m, d0 - 5.0, tip + 0.6, y, 0.0, 0.27, 0.23, n=12)               # chase
    prism_z(m, tip + 0.6, tip, y, 0.0, 0.31, n=12)                          # muzzle collar
    return m


def weapon_bones():
    bones = []
    # CPS
    cps_locs = {}
    bones.append(None)                                   # placeholder for the cps bone (locators below)
    for i, d, w in cps_tubes():
        side = 1 if w > 0 else -1
        hinge = P(d, DECK_H, w + side * CPS_HATCH / 2)
        hb = bone(f"move_cpsHatch{i}", "cps", pivot=hinge, mesh=build_cps_hatch(d, w))
        if OPEN:
            hb["rotation"] = [0, 0, side * CPS_HATCH_OPEN]     # geo +rz swings a port hatch up and out
        bones.append(hb)
        for k, top in enumerate(cps_missile_tops(d, w)):
            n = i * 3 + k
            bones.append(bone(f"move_cpsMissile{n}", "cps", mesh=build_cps_missile(top)))
            cps_locs[f"cps{n}"] = P(top[0], DECK_H + 0.3, top[2])
    cps = bone("cps", "root", mesh=build_cps_block())
    cps["locators"] = cps_locs
    bones[0] = cps
    # PVLS: one block bone with a launch locator per cell / Tomahawk module, a hatch bone each
    pv = bone("pvls", "root", mesh=build_pvls_block())
    pv["locators"] = {f"pvls{ci}": P(cd, DECK_H + 0.3, cw) for ci, cd, cw, _ in pvls_cells()}
    pv["locators"].update({f"tlam{i}": P(d, DECK_H + 0.3, w) for i, d, w, _ in tlam_modules()})
    bones.append(pv)
    for ci, cd, cw, side in pvls_cells():
        hinge = P(cd, DECK_H, cw + side * PVLS_MOD / 4)
        hb = bone(f"move_pvlsHatch{ci}", "pvls", pivot=hinge, mesh=build_pvls_hatch(cd, cw))
        if OPEN:
            hb["rotation"] = [0, 0, side * PVLS_HATCH_OPEN]
        bones.append(hb)
    for i, d, w, side in tlam_modules():
        hinge = P(d, DECK_H, w + side * PVLS_MOD / 2)
        hb = bone(f"move_tlamHatch{i}", "pvls", pivot=hinge, mesh=build_tlam_hatch(d, w))
        if OPEN:
            hb["rotation"] = [0, 0, side * TLAM_HATCH_OPEN]
        bones.append(hb)
    # Mk 46 mounts: yaw bone -> pitch bone -> recoiling tube -> muzzle flash locator bone
    for side, tag in ((1, "L"), (-1, "R")):
        w = side * MK46_W
        bones.append(bone(f"move_mk46{tag}", "root", pivot=P(MK46_D, MK46_ROOF, w), mesh=build_mk46_housing(w)))
        bones.append(bone(f"move_mk46Barrel{tag}", f"move_mk46{tag}", pivot=P(MK46_D - 0.9, MK46_ROOF + 0.75, w),
                          mesh=build_mk46_barrel(w)))
        bones.append(bone(f"mk46Tube{tag}", f"move_mk46Barrel{tag}", pivot=P(MK46_D - 0.9, MK46_ROOF + 0.75, w),
                          mesh=build_mk46_tube(w)))
        bones.append(bone(f"mk46Flare{tag}", f"mk46Tube{tag}", pivot=P(MK46_D - 4.3, MK46_ROOF + 0.75, w)))
    # 155 mm AGS, two independent mounts (seats 2 and 3): the ship slews each mount toward its
    # gunner's aim; the renderer turns move_agsTurret{1,2} (yaw) and move_agsBarrel{1,2} (pitch); SBW only exposes
    # move_* bones to renderers.
    for tag, dc in (("1", AGS_D), ("2", AGS2_D)):
        d0, y = dc + AGS_TRUNNION_DD, DECK_H + AGS_TRUNNION_H
        bones.append(bone(f"agsBase{tag}", "root", mesh=build_ags_base(dc)))
        bones.append(bone(f"move_agsTurret{tag}", "root", pivot=P(dc, DECK_H, 0.0), mesh=build_ags_shield(dc)))
        bones.append(bone(f"move_agsBarrel{tag}", f"move_agsTurret{tag}", pivot=P(d0, y, 0.0), mesh=build_ags_mantlet(dc)))
        bones.append(bone(f"agsTube{tag}", f"move_agsBarrel{tag}", pivot=P(d0, y, 0.0), mesh=build_ags_tube(dc)))
        bones.append(bone(f"agsFlare{tag}", f"agsTube{tag}", pivot=P(d0 - AGS_BARREL, y, 0.0)))
    return bones


def deck_holes():
    holes = [cps_hole(d, w) for _, d, w in cps_tubes()]
    holes += [pvls_hole(d, w) for _, d, w in pvls_modules()]
    return holes


# ── Assemble ──────────────────────────────────────────────────────────────────
# ── Animations ────────────────────────────────────────────────────────────────
# Rotations are added to each bone's rest rotation; positions are in model px. Opening clips
# hold their last frame; play them forward to open and backward to close.
def _keys(t1, v, t0=0.0, steps=6):
    out = {}
    for i in range(steps + 1):
        f = i / steps
        e = f * f * (3 - 2 * f)
        out[f"{t0 + (t1 - t0) * f:.3f}".rstrip("0").rstrip(".") or "0"] = [round(x * e, 3) for x in v]
    return out


def animations():
    anims = {}
    cps = {}
    for i, _, w in cps_tubes():
        rot = [0, 0, (1 if w > 0 else -1) * CPS_HATCH_OPEN]
        anims[f"animation.cps_hatch{i}.open"] = {"loop": "hold_on_last_frame", "animation_length": 1.2,
                                                 "bones": {f"move_cpsHatch{i}": {"rotation": _keys(1.2, rot)}}}
        cps[f"move_cpsHatch{i}"] = {"rotation": _keys(1.2, rot)}
    anims["animation.cps.open"] = {"loop": "hold_on_last_frame", "animation_length": 1.2, "bones": cps}
    pv = {}
    for ci, _, _, side in pvls_cells():
        pv[f"move_pvlsHatch{ci}"] = {"rotation": _keys(0.8, [0, 0, side * PVLS_HATCH_OPEN])}
    for i, _, _, side in tlam_modules():
        pv[f"move_tlamHatch{i}"] = {"rotation": _keys(0.8, [0, 0, side * TLAM_HATCH_OPEN])}
    anims["animation.pvls.open"] = {"loop": "hold_on_last_frame", "animation_length": 0.8, "bones": pv}

    # SBW plays animation.<weapon key in snake_case>.fire.<i> for a shot from launch position i
    # (plain .fire for i = 0). Each PVLS shot pops the hatch over its own cell open while the
    # missile climbs out slowly, then shuts it.
    def hatch_clip(bone_name, angle, t_open, t_hold, t_shut):
        return {"animation_length": t_shut, "bones": {bone_name: {"rotation": {
            "0": [0, 0, 0], str(t_open): [0, 0, angle], str(t_hold): [0, 0, angle], str(t_shut): [0, 0, 0]}}}}
    cells = pvls_cells()
    for weapon, first, count in PVLS_LOAD:
        for i in range(count):
            ci, _, _, side = cells[first + i]
            anims[f"animation.{weapon}.fire" + (f".{i}" if i else "")] = hatch_clip(
                f"move_pvlsHatch{ci}", side * PVLS_HATCH_OPEN, 0.25, 2.2, 2.7)
    for i, _, _, side in tlam_modules():
        anims["animation.tomahawk.fire" + (f".{i}" if i else "")] = hatch_clip(
            f"move_tlamHatch{i}", side * TLAM_HATCH_OPEN, 0.35, 3.0, 3.6)
    # CPS: launch position i is missile i (three per tube): the tube's hatch opens for the shot
    for i, _, w in cps_tubes():
        for k in range(3):
            n = i * 3 + k
            anims["animation.cps.fire" + (f".{n}" if n else "")] = hatch_clip(
                f"move_cpsHatch{i}", (1 if w > 0 else -1) * CPS_HATCH_OPEN, 0.4, 1.8, 2.4)
    # guns: the tube runs back along the bore and returns
    def recoil(bone_name, dist_m, t_back, t_end):
        z = round(dist_m * PX, 3)
        return {"animation_length": t_end, "bones": {bone_name: {"position": {
            "0": [0, 0, 0], str(t_back): [0, 0, z], str(t_end): [0, 0, 0]}}}}
    anims["animation.ags1.fire"] = recoil("agsTube1", AGS_RECOIL, 0.06, 0.9)
    anims["animation.ags2.fire"] = recoil("agsTube2", AGS_RECOIL, 0.06, 0.9)
    anims["animation.mk46_left.fire"] = recoil("mk46TubeL", MK46_RECOIL, 0.03, 0.12)
    anims["animation.mk46_right.fire"] = recoil("mk46TubeR", MK46_RECOIL, 0.03, 0.12)
    anims["animation.stern_door.open"] = {"loop": "hold_on_last_frame", "animation_length": 3.0, "bones": {
        "move_sternDoor": {"rotation": _keys(3.0, [-100, 0, 0])}}}
    return {"format_version": "1.8.0", "animations": anims}


def offset_mesh(mesh, w):
    """Copy of a mesh built on the centreline, moved sideways by w metres."""
    out = Mesh()
    out.positions = [[round(p[0] + w * PX, 4), p[1], p[2]] for p in mesh.positions]
    out.normals = [list(n) for n in mesh.normals]
    out.uvs = [list(u) for u in mesh.uvs]
    out.polys = [[list(v) for v in poly] for poly in mesh.polys]
    out.mats = list(mesh.mats)
    return out


def bone(name, parent=None, pivot=(0, 0, 0), mesh=None):
    b = {"name": name, "pivot": list(pivot)}
    if parent:
        b["parent"] = parent
    if mesh:
        b["_mesh"] = mesh
    return b


# ── Texture ───────────────────────────────────────────────────────────────────
TEX_W = TEX_H = 2048
TEXELS_PER_M = 11.2                # ~17 texels per block at 1:1.5 (vanilla blocks have 16); fits 2048x2048
SOLID_BONES = (                    # single-colour parts share one atlas cell per material
    ("move_cpsMissile", "missile"), ("move_propeller", "bronze"), ("propeller", "bronze"),
    ("shaft", "metal"), ("move_mk46Barrel", "metal"), ("mk46Tube", "metal"), ("move_agsBarrel", "metal"),
    ("agsTube", "metal"), ("radomes", "missile"))


def material_for(bone_name):
    for prefix, mat in SOLID_BONES:
        if bone_name.startswith(prefix):
            return mat
    return "paint"


def metric(p):
    """Geo px -> painter frame in metres: x = half-breadth (port +), y = height, z = station d."""
    return (p[0] / PX, p[1] / PX - FLOAT_RAISE, p[2] / PX + MID)


def texture_and_uvs(bones):
    sys.path.insert(0, HERE)
    import uv_atlas as ua
    import paint_zumwalt as pz
    atlas = ua.Atlas(TEX_W, TEX_H, density=TEXELS_PER_M, metric=metric, painted={"paint"},
                        align=True)
    for b in bones:
        m = b.get("_mesh")
        if m is not None:
            m.mats = [material_for(b["name"])] * len(m.polys)
            atlas.add_mesh(b["name"], m)
    atlas.pack()
    os.makedirs(os.path.dirname(TEX_OUT), exist_ok=True)
    pz.paint(atlas, TEX_OUT)
    print(f"atlas: {len(atlas.charts)} charts, {atlas.fill:.0%} of {TEX_W}x{TEX_H} used")
    for b in bones:
        m = b.pop("_mesh", None)
        if m is not None:
            b["poly_mesh"] = m.to_json()


def build():
    bones = [
        bone("root"),
        bone("hull", "root", mesh=build_hull(False)),
        bone("hull_underwater", "hull", mesh=build_hull(True)),
        bone("hull_deck", "hull", mesh=build_deck(deck_holes(), STEM_DECK_D, DH_AFT)),
        bone("flightDeck", "hull", mesh=build_deck(deck_holes(), DH_AFT, LENGTH)),
        bone("boatBay", "hull", mesh=build_boat_bay()),
        dict(bone("move_sternDoor", "hull", pivot=P(LENGTH, BOAT_DOOR_H[0], 0.0), mesh=build_stern_door()),
             **({"rotation": [-100, 0, 0]} if OPEN else {})),
    ]
    deckhouse, arrays, hangar = build_deckhouse()
    bones += [
        bone("deckhouse", "root", mesh=deckhouse),
        bone("mast", "deckhouse", mesh=build_mast()),
        bone("radomes", "deckhouse", mesh=build_radomes()),
        bone("move_radarPlate", "mast", pivot=P(MAST_D, DECK_H + TOWER_H + RADAR_PLATE_Y, 0.0), mesh=build_radar_plate()),
        bone("hull_sonar", "hull_underwater", mesh=build_sonar_bulge()),
    ]
    for side, tag in ((1, "L"), (-1, "R")):
        hub_pivot = P(PROP_D, -PROP_DEPTH, side * PROP_X)
        stock = P(RUDDER_D, 0.0, side * PROP_X)
        hub = build_hub()
        hub_pos = [hub_pivot[0], 0, 0]
        bones += [
            bone(f"shaft{tag}", "hull_underwater", mesh=build_shafting(side)),
            # spins about its local Z (the shaft axis); the mesh is built centred on the axis
            dict(bone(f"move_propeller{tag}", "root", pivot=hub_pivot, mesh=offset_mesh(hub, side * PROP_X))),
        ]
        blade = build_blade(side)
        for i in range(PROP_BLADES):
            bones.append(dict(bone(f"propeller{tag}_blade{i}", f"move_propeller{tag}", pivot=hub_pivot,
                                   mesh=offset_mesh(blade, side * PROP_X)), rotation=[0, 0, 360.0 * i / PROP_BLADES]))
        bones.append(bone(f"move_rudder{tag}", "root", pivot=stock, mesh=build_rudder(side)))
    bones += weapon_bones()
    os.makedirs(OUT_DIR, exist_ok=True)
    texture_and_uvs(bones)
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.zumwalt",
                "texture_width": TEX_W, "texture_height": TEX_H,
                "visible_bounds_width": 140, "visible_bounds_height": 40,
                "visible_bounds_offset": [0, 4, 0],
            },
            "bones": bones,
        }],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    polys = sum(len(b.get("poly_mesh", {}).get("polys", [])) for b in bones)
    print(f"wrote {os.path.relpath(OUT)}: {len(bones)} bones, {polys} polys")
    if PREVIEW:
        return
    os.makedirs(os.path.dirname(ANIM_OUT), exist_ok=True)
    with open(ANIM_OUT, 'w') as f:
        json.dump(animations(), f, indent=1)
    print(f"wrote {os.path.relpath(ANIM_OUT)}")
    # Blockbench project (Generic Model format: the only Blockbench format with meshes)
    sys.path.insert(0, os.path.join(HERE, '..', 'bbmesh'))
    import geo_bbmodel
    geo_bbmodel.geo_to_bbmodel(OUT, TEX_OUT, BBMODEL_OUT)
    print(f"wrote {os.path.relpath(BBMODEL_OUT)}")


if __name__ == '__main__':
    build()
