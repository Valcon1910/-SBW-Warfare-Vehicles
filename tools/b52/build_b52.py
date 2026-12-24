#!/usr/bin/env python3
"""
Generates the Boeing B-52H Stratofortress as a Bedrock model for SBW.

Stations were measured off two small three-view drawings (milavia.net B-52H, aerospaceweb.org
B-52D) and fitted to the published sizes: 48.5 m long, 56.4 m span, 12.4 m tall, tailplane span
15.9 m (52 ft), top of the fuselage 5.33 m (17 ft 6 in) up. Nose, flight deck windows and chin
housings off NASA photos of the B-52H 61-0025 (EC03-0258), tail off a walk-round photo of
61-0031, flap bays off take-off photos, gun turrets off photos of a B-52D's tail. The real H has one turret, the 20 mm Vulcan in
the tail; the two crewed fuselage turrets and the two automatic ones are this mod's additions,
drawn like the remote 20 mm turrets of the same years.

Scale 1:1 (1 block = 1 m). Model axes (Bedrock / SBW): +Y up, nose toward -Z, origin on the ground
at station ORIGIN. Aircraft frame (metres): d = distance aft of the nose, h = height above the
ground on its wheels, w = distance out to port. The wings are drawn drooping, as on the ground;
B52Renderer bends them up in flight.

Run:  python3 tools/b52/build_b52.py              (writes the mod assets)
      PREVIEW=1 [OPEN=1|FLY=1] python3 tools/b52/build_b52.py   (preview into out/; doors open / gear up)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for d in ('rah66', 'independence'):
    sys.path.insert(0, os.path.join(HERE, '..', d))
from build_rah66 import Mesh  # noqa: E402
import build_independence as kit  # noqa: E402  (its face / solid / box helpers, in this frame)

PX = 16.0
ORIGIN = 20.0

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
OUT_DIR = os.path.join(HERE, 'out')
PREVIEW = os.environ.get("PREVIEW") == "1"
OPEN, FLY = os.environ.get("OPEN") == "1", os.environ.get("FLY") == "1"
NAME = "b_52h"
TEX_OUT = (os.path.join(OUT_DIR, NAME + '.png') if PREVIEW
           else os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle', NAME + '.png'))


def P(d, h, w=0.0):
    """Aircraft coords (metres) -> model px."""
    return [round(w * PX, 4), round(h * PX, 4), round((d - ORIGIN) * PX, 4)]


kit.P = P
from build_independence import both, box, cap, face, flat, lerp, mirror, solid, two_sided  # noqa: E402


def skin(m, a, b, out_from, skip=()):
    """The quads between two rings of points, facing away from ``out_from`` (d, h, w)."""
    n = len(a)
    for k in range(n):
        if k not in skip:
            plate(m, [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], out_from)


def plate(m, q, out_from, tol=0.03):
    for f in (flat(q, tol) if len(q) == 4 else [q]):
        c = [sum(p[i] for p in f) / len(f) for i in range(3)]
        o = out_from(c)
        face(m, f, [c[i] - o[i] for i in range(3)])


def mid(q):
    return [sum(p[i] for p in q) / len(q) for i in range(3)]


def normal(q):
    """Unit normal of a polygon of (d, h, w) points (Newell)."""
    n = [0.0, 0.0, 0.0]
    for a, b in zip(q, q[1:] + q[:1]):
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            n[i] += (a[j] - b[j]) * (a[k] + b[k])
    s = math.sqrt(sum(c * c for c in n)) or 1.0
    return [c / s for c in n]


def inset(q, t):
    """A convex polygon with every edge moved in by ``t``."""
    out = []
    for i, p in enumerate(q):
        a, b = q[i - 1], q[(i + 1) % len(q)]
        e = []
        for o in (a, b):
            v = [o[k] - p[k] for k in range(3)]
            s = math.sqrt(sum(c * c for c in v))
            e.append([c / s for c in v])
        x = [e[0][(k + 1) % 3] * e[1][(k + 2) % 3] - e[0][(k + 2) % 3] * e[1][(k + 1) % 3] for k in range(3)]
        sn = math.sqrt(sum(c * c for c in x))
        out.append(tuple(p[k] + (e[0][k] + e[1][k]) * t / sn for k in range(3)))
    return out


def lofted(m, rings, front=True, back=True):
    solid(m, rings, caps=(front, back))


def oval(d, h, w, rh, rw, n=8):
    return [(d, h + rh * math.sin(2 * math.pi * (k + 0.5) / n), w + rw * math.cos(2 * math.pi * (k + 0.5) / n)) for k in range(n)]


def circle(d, h, w, r, n=8):
    return oval(d, h, w, r, r, n)


# ══ Fuselage ════════════════════════════════════════════════════════════════════
BELLY, TOP, HALF = 1.35, 5.33, 1.525
# station, bottom, top, half width
RINGS = [(0.0, 2.92, 3.2, 0.16), (0.1, 2.72, 3.42, 0.42), (0.42, 2.48, 3.72, 0.74), (0.95, 2.26, 3.94, 1.0), (1.7, 2.02, 4.12, 1.22),
         (2.9, 1.74, 4.9, 1.42), (4.3, 1.52, 5.15, 1.5), (6.2, BELLY, 5.31, HALF), (9.8, BELLY, TOP, HALF), (14.8, BELLY, TOP, HALF),
         (23.4, BELLY, TOP, HALF), (25.2, BELLY, TOP, HALF), (30.2, BELLY, TOP, HALF), (32.4, BELLY, TOP, HALF),
         (36.0, 1.72, TOP, 1.46), (40.0, 2.16, TOP, 1.32), (44.0, 2.64, 5.3, 1.12), (47.0, 3.0, 5.25, 0.95)]
NOSE, DECK = 1.7, 4.3                            # the stations the flight deck's own skin runs between
WELLS = ((9.8, 14.8), (25.2, 30.2))
BAY = (14.8, 23.4)
BAY_H = 3.9
# where the skin's folds run round a section: height from the belly (-1) to the spine (+1)
FOLDS = (-1.0, -0.96, -0.80, -0.5, 0.0, 0.30, 0.41, 0.70, 0.906, 1.0)
SHOULDER = 5                                     # the fold under the flight deck windows


def section(d, bot, top, hw):
    """Half a rounded slab-sided section: belly centre, up the port side, spine centre."""
    m, r = (top + bot) / 2, (top - bot) / 2
    return [(d, m + f * r, hw * max(0.0, 1 - abs(f) ** 2.6) ** (1 / 2.6)) for f in FOLDS]


def ring(*r):
    s = section(*r)
    return s + [mirror(p) for p in s[-2:0:-1]]


def ring_at(d):
    for a, b in zip(RINGS, RINGS[1:]):
        if a[0] <= d <= b[0]:
            return (d,) + tuple(lerp(x, y, (d - a[0]) / (b[0] - a[0])) for x, y in zip(a[1:], b[1:]))


def hull_w(d, h):
    """Half width of the fuselage at a station and height."""
    s = section(*ring_at(d))
    return kit.interp([(p[1], p[2]) for p in s], h)


def build_fuselage():
    m = Mesh()
    rings = [ring(*r) for r in RINGS]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        d0, d1 = a[0][0], b[0][0]
        skip = set()
        if (d0, d1) in WELLS:
            skip = {0, 1, 2, n - 1, n - 2, n - 3}
        elif (d0, d1) == BAY:
            skip = {0, 1, n - 1, n - 2}
        elif NOSE <= d0 < DECK:
            skip = set(range(SHOULDER, n - SHOULDER))
        k = -2.0 if d1 < 7 else 0.0
        skin(m, a, b, lambda c, x=(d0 + d1) / 2 - k: (x, 3.3, 0), skip)
    cap(m, rings[0], (-1, 0, 0))
    cap(m, rings[-1], (1, 0, 0))
    return m


# ── flight deck ─────────────────────────────────────────────────────────────────
# corner points of the window band, port side (station, height, half width); photos EC03-0258-12/-16/-19
SILL = [(1.86, 4.21, 0.0), (1.88, 4.21, 0.30), (2.14, 4.16, 0.93), (2.76, 4.11, 1.24), (3.42, 4.09, 1.38), (4.02, 4.09, 1.435)]
HEAD = [(2.52, 4.80, 0.0), (2.53, 4.80, 0.27), (2.72, 4.74, 0.74), (3.04, 4.71, 1.02), (3.46, 4.69, 1.15), (3.90, 4.66, 1.22)]
BROW = [(2.98, 4.98, 0.0), (2.99, 4.98, 0.28), (3.10, 4.90, 0.72)]
REAR = [(3.28, 5.05, 0.0), (3.28, 5.04, 0.30), (3.38, 4.94, 0.82)]
AFT = [(3.62, 5.09, 0.0), (3.62, 5.08, 0.32), (3.72, 4.98, 0.85)]


def deck_plates():
    """(corner points, is a window) of the skin round the flight deck."""
    a, k, b = section(*RINGS[4]), section(*RINGS[5])[SHOULDER], section(*RINGS[6])
    s, h, t, u, v = SILL, HEAD, BROW, REAR, AFT
    out = [([mirror(s[1]), s[1], h[1], mirror(h[1])], True)]
    side = [([s[1], s[2], h[2], h[1]], True), ([s[2], s[3], h[3], h[2]], True), ([s[3], s[4], h[4], h[3]], True),
            ([s[4], s[5], h[5], h[4]], True), ([h[1], h[2], t[2], t[1]], True), ([u[1], u[2], v[2], v[1]], True),
            ([a[9], a[8], s[1], s[0]], False), ([a[8], a[7], s[2], s[1]], False), ([a[7], a[6], s[2]], False),
            ([a[6], a[5], s[2]], False), ([a[5], k, s[3], s[2]], False), ([k, s[4], s[3]], False), ([k, b[5], s[5], s[4]], False),
            ([b[5], b[6], s[5]], False), ([s[5], b[6], b[7], h[5]], False),
            ([h[0], h[1], t[1], t[0]], False), ([h[2], h[3], t[2]], False), ([t[0], t[1], u[1], u[0]], False),
            ([t[1], t[2], u[2], u[1]], False), ([t[2], h[3], u[2]], False), ([h[3], h[4], u[2]], False),
            ([u[0], u[1], v[1], v[0]], False), ([u[2], h[4], h[5], v[2]], False),
            ([v[0], v[1], b[8], b[9]], False), ([v[1], v[2], b[8]], False), ([v[2], h[5], b[7], b[8]], False)]
    for q, w in side:
        out += [(q, w), ([mirror(p) for p in q], w)]
    return out


DECK_IN = (3.3, 3.6, 0.0)
FRAME, REVEAL = 0.055, 0.05


def pushed(q, n, t):
    return [tuple(p[i] + n[i] * t for i in range(3)) for p in q]


def outward(q):
    n, c = normal(q), mid(q)
    return n if sum(n[i] * (c[i] - DECK_IN[i]) for i in range(3)) > 0 else [-x for x in n]


def build_deck_skin():
    m = Mesh()
    for q, window in deck_plates():
        if not window:
            plate(m, q, lambda c: DECK_IN)
    return m


def build_deck_frames():
    """A raised frame round every pane, with the depth of the glass showing."""
    m = Mesh()
    for q, window in deck_plates():
        if not window:
            continue
        n = outward(q)
        i, k = inset(q, FRAME), len(q)
        low = pushed(i, n, -REVEAL)
        for j in range(k):
            j1 = (j + 1) % k
            plate(m, [q[j], q[j1], i[j1], i[j]], lambda c: DECK_IN)
            e = [mid(i)[x] - mid([i[j], i[j1]])[x] for x in range(3)]
            face(m, [i[j], i[j1], low[j1], low[j]], e)
    return m


def build_deck_glass():
    m = Mesh()
    for q, window in deck_plates():
        if window:
            n = outward(q)
            plate(m, pushed(inset(q, FRAME - 0.01), n, -0.03), lambda c: DECK_IN, 0.2)
    return m


FLOOR = 3.2


def build_deck_lining():
    """What the crew sees round it: the lining behind the skin, the floor and the rear bulkhead."""
    m = Mesh()
    for q, window in deck_plates():
        n = outward(q)
        if not window:
            for f in flat(q, 0.03) if len(q) == 4 else [q]:
                face(m, pushed(f, n, -0.06), [-x for x in n])
            continue
        i = inset(q, FRAME)
        for j in range(len(q)):
            j1 = (j + 1) % len(q)
            for f in flat([q[j], q[j1], i[j1], i[j]], 0.03):
                face(m, pushed(f, n, -0.06), [-x for x in n])
    w0, w1 = 0.98, 1.36
    face(m, [(1.75, FLOOR, w0), (1.75, FLOOR, -w0), (DECK, FLOOR, -w1), (DECK, FLOOR, w1)], (0, 1, 0))
    a, b = section(*RINGS[4]), section(*RINGS[6])
    k = section(*RINGS[5])[SHOULDER]
    for x, y, u, v in ((a[5], k, 1.0, 1.24), (k, b[5], 1.24, w1)):
        both(m, [(x[0], x[1], x[2] - 0.05), (y[0], y[1], y[2] - 0.05), (y[0], FLOOR, v), (x[0], FLOOR, u)], (0, 0, -1))
    wall = [(DECK - 0.02, FLOOR, w1)] + [(DECK - 0.02, p[1], p[2]) for p in b[5:]]
    cap(m, wall + [mirror(p) for p in wall[-2::-1]], (-1, 0, 0))
    return m


def build_panel():
    """The main instrument panel and the engine quadrant's top."""
    m = Mesh()
    face(m, [(2.2, 3.5, 1.0), (2.2, 3.5, -1.0), (2.34, 4.08, -1.0), (2.34, 4.08, 1.0)], (1, -0.2, 0))
    return m


SEATS = (0.62, -0.62)


def build_deck_fit():
    """Glareshield, centre stand, seats, control columns."""
    m = Mesh()
    solid(m, [[(1.85, h, 1.02), (1.85, h, -1.02), (2.5, h, -1.12), (2.5, h, 1.12)] for h in (4.08, 4.13)], caps=(True, True))
    face(m, [(2.2, FLOOR, 1.0), (2.2, FLOOR, -1.0), (2.2, 3.5, -1.0), (2.2, 3.5, 1.0)], (1, 0, 0))
    solid(m, [[(2.2, FLOOR, 0.2), (2.2, FLOOR, -0.2), (3.35, FLOOR, -0.2), (3.35, FLOOR, 0.2)],
              [(2.2, 3.86, 0.2), (2.2, 3.86, -0.2), (3.35, 3.66, -0.2), (3.35, 3.66, 0.2)]], caps=(False, True))
    for w in SEATS:
        kit.beam(m, (2.72, FLOOR, w), (2.62, 3.85, w), 0.07, 0.06)
        box(m, 2.58, 2.66, 3.83, 3.90, w - 0.2, w + 0.2, bottom=True)
        for x in (-0.2, 0.2):
            box(m, 2.58, 2.68, 3.88, 4.02, w + x - 0.035, w + x + 0.035)
    return m


def build_throttles():
    m = Mesh()
    for i in range(8):
        w = -0.14 + 0.04 * i
        box(m, 2.62, 2.68, 3.78, 3.98, w - 0.012, w + 0.012)
    return m


def build_seats():
    m = Mesh()
    for w in SEATS:
        box(m, 3.1, 3.62, 3.3, 3.55, w - 0.27, w + 0.27)
        solid(m, [[(3.58 + 0.12 * i, h, w - x), (3.58 + 0.12 * i, h, w + x), (3.74 + 0.12 * i, h, w + x), (3.74 + 0.12 * i, h, w - x)]
                  for i, (h, x) in enumerate(((3.45, 0.27), (4.15, 0.24)))])
        box(m, 3.68, 3.84, 4.15, 4.42, w - 0.15, w + 0.15)
        for x in (-0.3, 0.3):
            box(m, 3.2, 3.62, 3.62, 3.68, w + x - 0.035, w + x + 0.035, bottom=True)
    return m


# ── wells and bay ───────────────────────────────────────────────────────────────
SEC = section(0, BELLY, TOP, HALF)


def cavity(m, d0, d1, fold, h1):
    """Inside of an opening in the belly between the two ``fold`` lines, up to h1."""
    lip = SEC[fold]
    w = lip[2] - 0.02
    face(m, [(d0, h1, w), (d0, h1, -w), (d1, h1, -w), (d1, h1, w)], (0, -1, 0))
    both(m, [(d0, lip[1], w), (d1, lip[1], w), (d1, h1, w), (d0, h1, w)], (0, 0, -1))
    for d, o in ((d0 + 0.01, 1), (d1 - 0.01, -1)):
        half = [(d, p[1], p[2]) for p in SEC[1:fold + 1]] + [(d, h1, lip[2])]
        cap(m, half + [mirror(p) for p in half[::-1]], (o, 0, 0))


def build_wells():
    m = Mesh()
    for d0, d1 in WELLS:
        cavity(m, d0, d1, 3, 3.95)
    cavity(m, BAY[0], BAY[1], 2, BAY_H)
    return m


def build_racks():
    """Bomb racks in the bay, pipes and frames in the wells."""
    m = Mesh()
    for j in range(3):
        for x in (0.75, 1.75):
            d = BAY[0] + 0.55 + 2.75 * j + x
            for w in (-0.29, 0.29):
                box(m, d - 0.05, d + 0.05, 2.45, BAY_H, w - 0.03, w + 0.03)
            box(m, d - 0.06, d + 0.06, 2.5, 2.6, -0.8, 0.8, bottom=True)
    for d0, d1 in WELLS:
        for d in (d0 + 0.9, d1 - 0.9):
            box(m, d - 0.06, d + 0.06, 3.72, 3.84, -1.4, 1.4, bottom=True)
        for w in (-0.35, 0.0, 0.35):
            box(m, d0 + 0.02, d1 - 0.02, 3.8, 3.86, w - 0.03, w + 0.03, bottom=True)
    return m


def build_door(d0, d1, folds, inner):
    """Port half of a belly opening's skin, hinged at its top fold."""
    m = Mesh()
    pts = [(BELLY, 0.02)] + [(p[1], p[2]) for p in SEC[1:folds + 1]]
    c, e = (3.2, 0.2), 0.03
    for (h0, w0), (h1, w1) in zip(pts, pts[1:]):
        out = (0, (h0 + h1) / 2 - c[0], (w0 + w1) / 2 - c[1])
        q = [(d0 + e, h0, w0), (d1 - e, h0, w0), (d1 - e, h1, w1), (d0 + e, h1, w1)]
        n = normal(q)
        s = 1 if sum(a * b for a, b in zip(n, out)) > 0 else -1
        if inner:
            face(m, pushed(q, [x * s for x in n], -0.07), [-x * s for x in n])
        else:
            face(m, q, out)
    if not inner:
        for d, o in ((d0 + e, -1), (d1 - e, 1)):      # the door's thickness at its ends
            for (h0, w0), (h1, w1) in zip(pts, pts[1:]):
                face(m, [(d, h0, w0), (d, h1, w1), (d, h1 + 0.05, w1 - 0.05), (d, h0 + 0.07, max(0.02, w0 - 0.03))], (o, 0, 0))
    return m


def door_pivot(d0, d1, folds):
    return P((d0 + d1) / 2, SEC[folds][1], SEC[folds][2])


# bombs hanging in the bay: three across, three clips long, the lowest layer of the load
BOMBS = [(BAY[0] + 0.55 + 2.75 * j, 2.2, w) for j in range(3) for w in (-0.58, 0.0, 0.58)]


def bomb_ring(d, h, w, r):
    return [(d, h + r * math.sin(math.pi * k / 3), w + r * math.cos(math.pi * k / 3)) for k in range(6)]


def build_bomb(d, h, w):
    m = Mesh()
    solid(m, [bomb_ring(d + x, h, w, r) for x, r in ((0, 0.05), (0.45, 0.2), (1.3, 0.2), (1.95, 0.07))])
    for a in (45, 135):
        s, c = 0.24 * math.sin(math.radians(a)), 0.24 * math.cos(math.radians(a))
        two_sided(m, [(d + 1.6, h - s, w - c), (d + 1.6, h + s, w + c), (d + 2.15, h + s, w + c), (d + 2.15, h - s, w - c)], (0, c, -s), 0.03)
    return m


# ── small things on the skin ────────────────────────────────────────────────────
def pod(m, table, h, w, n=8, flatness=1.0):
    """A streamlined body: (station, radius[, height offset]) from nose to tail."""
    solid(m, [oval(t[0], h + (t[2] if len(t) > 2 else 0.0), w, t[1], t[1] * flatness, n) for t in table])


EVS = (3.02, 1.42, 0.72)


def build_blisters():
    """Chin sight housings, cheek and tail ECM pods, the saddle on the radome, spine fairings."""
    m = Mesh()
    for s in (1, -1):
        w = s * EVS[2]
        pod(m, ((2.45, 0.05, 0.5), (2.85, 0.27, 0.28), (3.3, 0.45, 0.06), (4.3, 0.44, 0.04), (5.5, 0.12, 0.12)), 1.5, w)
        c = s * (hull_w(2.8, 2.75) + 0.13)
        pod(m, ((2.2, 0.03), (2.42, 0.14), (2.9, 0.18), (3.35, 0.12), (3.62, 0.03)), 2.78, c, 8, 0.9)
        box(m, 2.5, 3.3, 2.7, 2.86, min(c, c - s * 0.3), max(c, c - s * 0.3), bottom=True)
        for d in (41.6, 43.5, 45.2):                 # tail ECM fairings
            c = s * (hull_w(d, 4.55) + 0.02)
            pod(m, ((d - 0.62, 0.05), (d - 0.4, 0.24), (d + 0.3, 0.26), (d + 0.62, 0.08)), 4.55, c, 8, 0.55)
        c = s * (hull_w(33.4, 3.0) + 0.02)
        pod(m, ((32.6, 0.05), (32.9, 0.3), (34.0, 0.3), (34.4, 0.08)), 3.0, c, 8, 0.5)
    solid(m, [[(0.62, 3.82, 0.0), (1.42, 4.05, 0.17), (1.68, 4.1, 0.0), (1.42, 4.05, -0.17)],
              [(1.25, 4.2, 0.0), (1.42, 4.27, 0.05), (1.52, 4.27, 0.0), (1.42, 4.27, -0.05)]], caps=(False, True))
    for d, ln, r in ((7.4, 0.0, 0), (25.2, 3.0, 0.42)):
        if ln:
            solid(m, [[(d + x * k, h, y * k) for x, y in ((0.0, 0.0), (0.7, r), (ln - 0.7, r), (ln, 0.0), (ln - 0.7, -r), (0.7, -r))]
                      for h, k in ((TOP - 0.05, 1.0),)] + [[(d + 0.5, TOP + 0.26, 0.0), (d + 0.9, TOP + 0.26, r * 0.5), (d + ln - 0.9, TOP + 0.26, r * 0.5),
                                                            (d + ln - 0.4, TOP + 0.26, 0.0), (d + ln - 0.9, TOP + 0.26, -r * 0.5), (d + 0.9, TOP + 0.26, -r * 0.5)]], caps=(False, True))
    return m


def build_evs():
    """The two steerable sights in the front of the chin housings."""
    m = Mesh()
    d, h, w = EVS
    for s in (1, -1):
        solid(m, [circle(d + x, h, s * w, r, 8) for x, r in ((0.2, 0.36), (-0.02, 0.34), (-0.18, 0.2))], caps=(False, True))
    return m


def build_evs_glass():
    m = Mesh()
    d, h, w = EVS
    for s in (1, -1):
        box(m, d - 0.24, d, h - 0.13, h + 0.13, s * w - 0.13, s * w + 0.13, bottom=True)
    return m


def blade(m, d, h, w, chord, tall, up=1, rake=0.35):
    """A blade aerial."""
    r = [[(d + (rake * tall if k else 0) + x * chord * (0.6 if k else 1), h + up * tall * k, w + y) for x, y in ((0, 0), (0.4, 0.035), (1, 0), (0.4, -0.035))] for k in (0, 1)]
    solid(m, r, caps=(False, True))


def build_aerials():
    m = Mesh()
    for d, c, t in ((10.6, 0.6, 0.42), (13.0, 0.4, 0.28), (28.6, 0.55, 0.42), (34.2, 0.4, 0.3)):
        blade(m, d, TOP - 0.02, 0, c, t)
    for d, c, t in ((6.9, 0.5, 0.34), (24.0, 0.5, 0.36), (35.4, 0.4, 0.3)):
        blade(m, d, section(*ring_at(d))[0][1] + 0.02, 0, c, t, -1)
    for s in (1, -1):                               # pitot heads, windscreen wipers, drain masts
        w = hull_w(1.9, 3.35)
        kit.beam(m, (2.0, 3.35, s * (w - 0.05)), (1.95, 3.35, s * (w + 0.16)), 0.05, 0.05)
        kit.beam(m, (1.98, 3.35, s * (w + 0.14)), (1.5, 3.35, s * (w + 0.14)), 0.05, 0.03)
        kit.beam(m, (1.98, 4.24, s * 0.62), (2.36, 4.62, s * 0.5), 0.03, 0.03)
        blade(m, 31.0, 1.62, s * 0.95, 0.25, 0.26, -1)
    return m


def lamp(m, d, h, w, up=1, r=0.14):
    solid(m, [[(d + r * k * math.cos(math.pi * (i + 0.5) / 3), h + up * z, w + r * k * math.sin(math.pi * (i + 0.5) / 3)) for i in range(6)]
              for z, k in ((0, 1.0), (0.12, 0.85), (0.2, 0.4))], caps=(False, True))


def build_beacons():
    m = Mesh()
    lamp(m, 23.9, TOP - 0.02, 0)
    lamp(m, 24.6, BELLY + 0.02, 0, -1)
    return m


def build_tail_domes():
    """The stack of radar and ECM domes above the tail gun."""
    m = Mesh()
    for h, r, k in ((5.0, 0.27, 1.75), (4.52, 0.25, 1.85), (4.08, 0.21, 1.9)):
        solid(m, [oval(46.7, h, 0, r * 0.9, r * k * 0.95, 10), oval(47.25, h, 0, r, r * k, 10), oval(47.62, h, 0, r * 0.8, r * k * 0.82, 10),
                  oval(47.8, h, 0, r * 0.4, r * k * 0.45, 10)], caps=(False, True))
    return m


# ══ Wings ═══════════════════════════════════════════════════════════════════════
def le(w):
    return 9.87 + 0.752 * w - (0.9 * (1 - (w - 0.7) / 1.2) ** 2 if w < 1.9 else 0)


def te(w):
    return 19.5 + 0.543 * w


def chord_h(w):
    """Height of the wing's middle on the ground: it droops toward the tip."""
    return 4.63 - 0.02 * w - 0.0016 * w * w


def thick(w):
    return (te(w) - 9.87 - 0.752 * w) * lerp(0.135, 0.085, w / 28.2)


FOIL_UP = [(0.0, 0.0), (0.025, 0.23), (0.10, 0.40), (0.35, 0.52), (0.60, 0.42), (0.74, 0.29), (1.0, 0.03)]
FOIL_LO = [(0.0, 0.0), (0.025, -0.19), (0.12, -0.33), (0.40, -0.42), (0.74, -0.20), (1.0, -0.03)]


def foil(table, f):
    for (a, x), (b, y) in zip(table, table[1:]):
        if a <= f <= b:
            return lerp(x, y, (f - a) / (b - a))
    return 0.0


def wing_pt(w, f, table, off=0.0):
    c = te(w) - le(w)
    return (le(w) + f * c, chord_h(w) + foil(table, f) * thick(w) + off, w)


FLAPS = ((1.9, 9.3), (11.6, 17.3))
SPOILERS = ((5.0, 7.1), (7.2, 9.3), (11.6, 14.2), (14.3, 17.0))
SPAN = (0.7, 1.9, 9.3, 11.6, 17.3, 22.4, 27.2, 28.2)


def tip_pt(p):
    c, h = te(SPAN[-1]), chord_h(SPAN[-1])
    return (c - (c - p[0]) * 0.8, h + (p[1] - h) * 0.45, p[2])


def wing_ring(w, table):
    r = [wing_pt(w, f, table) for f, _ in table]
    return [tip_pt(p) for p in r] if w == SPAN[-1] else r


def build_wing():
    m = Mesh()

    def middle(c):
        w = c[2]
        return (le(w) + 0.4 * (te(w) - le(w)), chord_h(w), w)
    for w0, w1 in zip(SPAN, SPAN[1:]):
        for table in (FOIL_UP, FOIL_LO):
            a, b = wing_ring(w0, table), wing_ring(w1, table)
            for k in range(len(a) - 1):
                if table is FOIL_LO and (w0, w1) in FLAPS and k == len(a) - 2:
                    continue                         # the flap bay
                plate(m, [a[k], a[k + 1], b[k + 1], b[k]], middle)
    up, lo = wing_ring(SPAN[-1], FOIL_UP), wing_ring(SPAN[-1], FOIL_LO)
    cap(m, up + lo[-2:0:-1], (0, 0, 1))
    return m


def build_flap_bays():
    """The bays the flaps leave: chromate-yellow frames and ribs."""
    m = Mesh()
    for w0, w1 in FLAPS:
        a, b = ([wing_pt(w, 0.74, FOIL_LO), wing_pt(w, 0.74, FOIL_UP, -0.04), wing_pt(w, 0.985, FOIL_UP, -0.02)] for w in (w0, w1))
        face(m, [a[1], a[2], b[2], b[1]], (0, -1, 0))
        face(m, [a[0], a[1], b[1], b[0]], (1, 0, 0))
        for i in range(0, 9):
            w = lerp(w0 + 0.03, w1 - 0.03, i / 8)
            r = [wing_pt(w, 0.74, FOIL_LO), wing_pt(w, 0.74, FOIL_UP, -0.05), wing_pt(w, 0.985, FOIL_UP, -0.03)]
            two_sided(m, r, (0, 0, 1), 0.05)
    return m


def build_flap(i):
    """A thick Fowler flap that fills its bay when it is run in."""
    m = Mesh()
    rings = []
    for w in FLAPS[i]:
        a, t, b = wing_pt(w, 0.742, FOIL_LO), wing_pt(w, 0.75, FOIL_UP, -0.12), wing_pt(w, 1.0, FOIL_LO)
        k = lerp(a[1], t[1], 0.75)
        rings.append([a, (a[0] - 0.02, lerp(a[1], k, 0.6), w), (a[0] + 0.35, k, w), (b[0], b[1] + 0.03, w), b])
    solid(m, rings)
    return m


def build_flap_tracks():
    m = Mesh()
    for w in (3.2, 5.6, 8.0, 12.6, 14.6, 16.6):
        a, b = wing_pt(w, 0.60, FOIL_LO), wing_pt(w, 1.03, [(0, 0), (1.03, -0.10)])
        t = 0.10
        solid(m, [[(a[0], a[1] + 0.05, w), (a[0] + 0.7, a[1], w + t), (b[0], b[1], w), (a[0] + 0.7, a[1], w - t)],
                  [(a[0] + 0.3, a[1] - 0.2, w), (a[0] + 0.8, a[1] - 0.26, w + t * 0.6), (b[0] - 0.3, b[1] - 0.16, w), (a[0] + 0.8, a[1] - 0.26, w - t * 0.6)]])
    return m


def flap_pivot(i):
    w = sum(FLAPS[i]) / 2
    return P(*wing_pt(w, 0.74, FOIL_LO))


def build_spoiler(i):
    m = Mesh()
    w0, w1 = SPOILERS[i]
    q = [wing_pt(w0, 0.61, FOIL_UP, 0.035), wing_pt(w0, 0.735, FOIL_UP, 0.035), wing_pt(w1, 0.735, FOIL_UP, 0.035), wing_pt(w1, 0.61, FOIL_UP, 0.035)]
    for f in flat(q, 0.05):
        two_sided(m, f, (0, 1, 0), 0.05)
    return m


def spoiler_pivot(i):
    return P(*wing_pt(sum(SPOILERS[i]) / 2, 0.61, FOIL_UP))


# engine pods: span position, station of the intakes, height of the engines' axes
PODS = ((10.5, 12.5, 2.68), (18.4, 18.6, 2.38))
SPREAD = 0.86
NACELLE = ((0.0, 0.66), (0.07, 0.76), (0.55, 0.86), (1.5, 0.88), (2.75, 0.78), (2.75, 0.56), (4.3, 0.47), (5.3, 0.36))
SIDES = 10


def engines():
    return [(d, h, w + s * SPREAD) for w, d, h in PODS for s in (1, -1)]


def build_nacelles():
    m = Mesh()
    for d, h, w in engines():
        rings = [circle(d + x, h, w, r, SIDES) for x, r in NACELLE]
        for (x0, r0), (x1, r1), a, b in zip(NACELLE, NACELLE[1:], rings, rings[1:]):
            if x0 == x1:
                skin(m, a, b, lambda c, x=d + x0: (x - 1, c[1], c[2]))
            else:
                skin(m, a, b, lambda c, h=h, w=w: (c[0], h, w))
    return m


def pipe(m, d, h, w, x0, r0, x1, r1):
    """Inside of a round duct."""
    a, b = circle(d + x0, h, w, r0, SIDES), circle(d + x1, h, w, r1, SIDES)
    for k in range(SIDES):
        q = [a[k], a[(k + 1) % SIDES], b[(k + 1) % SIDES], b[k]]
        c = mid(q)
        face(m, q, (0, h - c[1], w - c[2]))


def build_ducts():
    m = Mesh()
    for d, h, w in engines():
        pipe(m, d, h, w, 0.0, 0.66, 0.5, 0.62)
    return m


def build_exhausts():
    m = Mesh()
    for d, h, w in engines():
        pipe(m, d, h, w, 5.3, 0.36, 4.7, 0.34)
        cap(m, circle(d + 4.7, h, w, 0.34, SIDES), (1, 0, 0))
        solid(m, [circle(d + x, h, w, r, 6) for x, r in ((4.7, 0.2), (5.45, 0.03))], caps=(False, True))
    return m


def build_fan(d, h, w):
    m = Mesh()
    cap(m, circle(d + 0.46, h, w, 0.63, SIDES), (-1, 0, 0))
    return m


def build_spinners():
    m = Mesh()
    for d, h, w in engines():
        solid(m, [circle(d + x, h, w, r, 6) for x, r in ((0.45, 0.17), (0.28, 0.13), (0.14, 0.03))], caps=(False, True))
    return m


def build_struts():
    m = Mesh()
    for w, d, h in PODS:
        top = chord_h(w)

        def r(d0, d1, hh, t):
            return [(d0, hh, w), (lerp(d0, d1, 0.12), hh, w + t * 0.7), (lerp(d0, d1, 0.4), hh, w + t), (d1, hh, w),
                    (lerp(d0, d1, 0.4), hh, w - t), (lerp(d0, d1, 0.12), hh, w - t * 0.7)]
        solid(m, [r(d + 0.7, d + 5.2, h - 0.25, 0.40), r(d + 0.9, d + 5.6, h + 0.35, 0.34), r(d + 2.0, d + 6.6, h + 0.95, 0.24),
                  r(le(w) - 0.7, le(w) + 4.0, top - 0.1, 0.2)], caps=(True, False))
        for s in (1, -1):                            # cooling scoops on the strut's shoulders
            box(m, d + 1.5, d + 2.1, h + 0.32, h + 0.5, w + s * 0.32 - 0.1, w + s * 0.32 + 0.1)
    return m


TANK = (23.6, 24.9, 6.4)


def build_tanks():
    m = Mesh()
    w, d, ln = TANK
    h = chord_h(w) - 1.0
    solid(m, [circle(d + x * ln, h, w, r, 10) for x, r in ((0, 0.04), (0.06, 0.2), (0.2, 0.4), (0.42, 0.47), (0.66, 0.42), (0.88, 0.2), (1.0, 0.04))])
    for a in (0, 90):                                # tail fins
        s, c = math.sin(math.radians(a + 45)), math.cos(math.radians(a + 45))
        two_sided(m, [(d + ln * 0.8, h - 0.5 * s, w - 0.5 * c), (d + ln * 0.8, h + 0.5 * s, w + 0.5 * c), (d + ln * 0.95, h + 0.5 * s, w + 0.5 * c), (d + ln * 0.95, h - 0.5 * s, w - 0.5 * c)], (0, c, -s), 0.04)
    solid(m, [[(le(w) + 0.1 + k * 0.3, hh, w), (le(w) + 0.7, hh, w + 0.12), (le(w) + 2.8, hh, w), (le(w) + 0.7, hh, w - 0.12)]
              for k, hh in ((1, h + 0.35), (0, chord_h(w)))], caps=(False, False))
    return m


# ── cruise missile pylons ───────────────────────────────────────────────────────
PYLON_W = 6.7
PYLON_H = 3.36
MISSILE_D = (11.0, 17.3)
MISSILE_R = 0.31
STATIONS = [(d, PYLON_H - dh, dw) for d in MISSILE_D for dh, dw in ((0.66, 0.0), (0.14, 0.58), (0.14, -0.58))]


def build_pylons():
    m = Mesh()
    top, w = chord_h(PYLON_W) - 0.35, PYLON_W

    def r(d0, d1, h, t):
        return [(d0, h, w), (d0 + 0.9, h, w + t), (d1 - 0.9, h, w + t), (d1, h, w), (d1 - 0.9, h, w - t), (d0 + 0.9, h, w - t)]
    solid(m, [r(12.2, 23.0, PYLON_H - 0.3, 0.17), r(11.9, 23.2, PYLON_H - 0.05, 0.24), r(12.2, 23.0, PYLON_H + 0.16, 0.2), r(14.7, 22.6, top, 0.13)], caps=(True, False))
    for d, h, dw in STATIONS:                        # ejector racks
        for x in (2.1, 3.9):
            box(m, d + x - 0.12, d + x + 0.12, min(h + 0.2, PYLON_H - 0.1), max(h + 0.45, PYLON_H), w + dw * 0.35 - 0.12, w + dw * 0.35 + 0.12, bottom=True)
    return m


def build_missile(d, h, w):
    """AGM-86B: a flat-bottomed body with a shark nose, wings folded under it, tail fins folded."""
    m = Mesh()
    prof = ((-0.72, -0.8), (-1.0, 0.1), (-0.6, 0.95), (0.6, 0.95), (1.0, 0.1), (0.72, -0.8))

    def r(x, k, drop=0.0):
        return [(d + x, h + (b * k - drop) * MISSILE_R, w + a * k * MISSILE_R) for a, b in prof]
    solid(m, [r(0, 0.12, 0.25), r(0.35, 0.62, 0.12), r(0.95, 1.0), r(5.3, 1.0), r(6.1, 0.55, -0.1)])
    box(m, d + 4.5, d + 5.2, h + 0.27, h + 0.42, w - 0.12, w + 0.12)
    return m


# ══ Tail ════════════════════════════════════════════════════════════════════════
FIN_H0, FIN_H1 = 5.2, 12.4
FIN_BAND = 11.55


def fin_x(h, f):
    t = (h - FIN_H0) / (FIN_H1 - FIN_H0)
    return lerp(lerp(36.7, 43.5, t), lerp(45.1, 46.3, t), f)


def fin_t(h):
    return lerp(0.46, 0.14, (h - FIN_H0) / (FIN_H1 - FIN_H0))


FIN_FS = (0.0, 0.05, 0.32, 0.875)


def fin_half(h, f):
    return fin_t(h) * (0.0 if f == 0 else 0.42 if f == 0.05 else 1.0 if f <= 0.32 else 1 - 0.92 * (f - 0.32) / 0.68)


def fin_ring(h, fs):
    up = [(fin_x(h, f), h, fin_half(h, f)) for f in fs]
    return up + [mirror(p) for p in up[::-1] if p[2] > 1e-6]


def build_fin():
    m = Mesh()
    rs = [fin_ring(h, FIN_FS) for h in (FIN_H0, FIN_BAND, FIN_H1)]
    for a, b in zip(rs, rs[1:]):
        skin(m, a, b, lambda c: (fin_x(c[1], 0.45), c[1], 0))
    cap(m, rs[-1], (0, 1, 0))
    a, b = (34.6, TOP - 0.03, 0.0), (fin_x(6.3, 0.0), 6.3, 0.0)        # fillet
    both(m, [a, (fin_x(FIN_H0, 0.0) + 0.6, FIN_H0, 0.2), (fin_x(6.3, 0.02), 6.3, 0.05), b], (-0.2, 0.1, 1))
    return m


def build_rudder():
    m = Mesh()
    for h0, h1 in ((FIN_H0 + 0.16, FIN_BAND), (FIN_BAND, FIN_H1)):
        lofted(m, [fin_ring(h0, (0.877, 1.0)), fin_ring(h1, (0.877, 1.0))], h0 < 6, h1 > 12)
    return m


STAB_H = 3.95


def stab_ring(w):
    k = (w - 0.7) / 7.23
    d0, d1, t, h = lerp(38.4, 44.2, k), lerp(46.1, 46.75, k), lerp(0.66, 0.18, k), lerp(STAB_H, STAB_H + 0.2, k)
    up = [(0.0, 0.0), (0.05, 0.3), (0.35, 0.5), (0.72, 0.3), (1.0, 0.04)]
    return [(lerp(d0, d1, f), h + y * t, w) for f, y in up] + [(lerp(d0, d1, f), h - y * t, w) for f, y in up[:0:-1]]


def build_stab():
    m = Mesh()
    a, b, c = stab_ring(0.7), stab_ring(7.4), stab_ring(7.93)
    c = [(46.75 - (46.75 - p[0]) * 0.86, STAB_H + 0.2 + (p[1] - STAB_H - 0.2) * 0.5, p[2]) for p in c]
    for x, y in ((a, b), (b, c)):
        skin(m, x, y, lambda q: (43.5, STAB_H + 0.027 * q[2], q[2]))
    cap(m, c, (0, 0, 1))
    return m


STAB_PIVOT = (43.4, STAB_H)


# ══ Landing gear ════════════════════════════════════════════════════════════════
GEAR_D = (12.3, 27.7)
GEAR_W, GEAR_PIVOT, WHEEL_R = 1.3, 2.55, 0.71
OUTRIGGER_W = 21.9


def wheel(m, d, h, w, r, width, n=12):
    def rim(rr, x):
        return [(d + rr * math.cos(2 * math.pi * (k + 0.5) / n), h + rr * math.sin(2 * math.pi * (k + 0.5) / n), w + x) for k in range(n)]
    solid(m, [rim(r * 0.9, -width / 2), rim(r, -width * 0.3), rim(r, width * 0.3), rim(r * 0.9, width / 2)])


def build_wheels(c):
    m = Mesh()
    for s in (-1, 1):
        wheel(m, c, WHEEL_R, GEAR_W + s * 0.36, WHEEL_R, 0.42)
    return m


def build_leg(c):
    m = Mesh()
    w = GEAR_W

    def post(h0, h1, r0, r1, n=6, d=0.0, x=0.0):
        solid(m, [[(c + d + r * math.cos(2 * math.pi * k / n), h, w + x + r * math.sin(2 * math.pi * k / n)) for k in range(n)] for h, r in ((h0, r0), (h1, r1))])
    post(1.35, GEAR_PIVOT + 0.7, 0.16, 0.15)
    post(0.62, 1.4, 0.13, 0.13)
    kit.beam(m, (c, WHEEL_R, w - 0.2), (c, WHEEL_R, w + 0.2), 0.2, 0.2)
    kit.beam(m, (c + 0.1, 1.45, w), (c + 1.55, 3.2, w), 0.12, 0.12)          # drag brace
    kit.beam(m, (c, 1.9, w), (c, 3.1, w - 0.75), 0.11, 0.11)                 # side brace
    kit.beam(m, (c - 0.18, 1.5, w), (c - 0.42, 1.12, w), 0.08, 0.08)         # torque links
    kit.beam(m, (c - 0.42, 1.14, w), (c - 0.12, 0.76, w), 0.08, 0.08)
    return m


def outrigger_d():
    return le(OUTRIGGER_W) + 1.9


def build_outrigger():
    m = Mesh()
    w, d, h = OUTRIGGER_W, outrigger_d(), chord_h(OUTRIGGER_W)
    kit.beam(m, (d, h - 0.1, w), (d, 1.2, w), 0.2, 0.18)
    kit.beam(m, (d, 1.25, w), (d, 0.38, w), 0.11, 0.11)
    kit.beam(m, (d, 1.5, w), (d + 0.9, h - 0.2, w), 0.09, 0.09)
    box(m, d - 0.3, d + 0.3, 1.3, h - 0.25, w + 0.14, w + 0.18)                # its door
    return m


def build_outrigger_wheel():
    m = Mesh()
    wheel(m, outrigger_d(), 0.38, OUTRIGGER_W + 0.2, 0.38, 0.2)
    return m


# ══ Gun turrets ═════════════════════════════════════════════════════════════════
# name, pivot (d, h), up (+1 on the spine, -1 under the belly), facing (-1 forward, +1 aft), automatic
TURRETS = [("Dorsal", 8.4, TOP, 1, -1, False), ("Ventral", 8.4, BELLY, -1, -1, False),
           ("AutoTop", 31.0, TOP, 1, 1, True), ("AutoBelly", 31.4, BELLY, -1, 1, True)]
TRUN = 0.34                    # trunnion above the skin
TURRET_R = 0.72
TAIL_GUN = (47.15, 3.5)


def dome(d, h, up, steps, n=12):
    return [[(d + r * math.cos(2 * math.pi * (i + 0.5) / n), h + up * z, r * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)] for z, r in steps]


def build_turret_rings():
    m = Mesh()
    for _, d, h, up, _, _ in TURRETS:
        solid(m, dome(d, h, up, ((-0.05, TURRET_R + 0.22), (0.05, TURRET_R + 0.16), (0.05, TURRET_R + 0.02))), caps=(False, True))
    return m


def build_turret(d, h, up, facing, auto):
    m = Mesh()
    solid(m, dome(d, h, up, ((0.05, 0.72), (0.28, 0.72), (0.48, 0.58), (0.6, 0.34))), caps=(False, True))
    lo, hi = sorted((h + up * 0.2, h + up * 0.48))
    for w in (-0.2, 0.2):                            # gun ports
        a, b = sorted((d + facing * 0.45, d + facing * 0.76))
        box(m, a, b, lo, hi, w - 0.1, w + 0.1, bottom=True)
    if auto:                                         # its own tracking radar on a yoke
        c = d - facing * 0.15
        z0, z1 = sorted((h + up * 0.56, h + up * 0.72))
        box(m, c - 0.1, c + 0.1, z0, z1, -0.1, 0.1, bottom=True)
        solid(m, [[(c + facing * x, h + up * 0.88 + r * math.sin(math.pi * (k + 0.5) / 4), r * math.cos(math.pi * (k + 0.5) / 4)) for k in range(8)]
                  for x, r in ((-0.12, 0.12), (0.06, 0.26), (0.14, 0.26))])
    else:                                            # the gunner's sight head
        z0, z1 = sorted((h + up * 0.5, h + up * 0.74))
        a, b = sorted((d - facing * 0.15, d + facing * 0.2))
        box(m, a, b, z0, z1, -0.14, 0.14, bottom=True)
    return m


def build_turret_glass():
    """Sight windows of the crewed turrets."""
    out = {}
    for name, d, h, up, facing, auto in TURRETS:
        if auto:
            continue
        m = Mesh()
        a, b = sorted((d + facing * 0.19, d + facing * 0.215))
        z0, z1 = sorted((h + up * 0.54, h + up * 0.70))
        box(m, a, b, z0, z1, -0.1, 0.1, bottom=True)
        out[name] = m
    return out


def build_guns(d, h, up, facing):
    m = Mesh()
    t = h + up * TRUN
    for w in (-0.2, 0.2):
        solid(m, [circle(d + facing * x, t, w, r, 6) for x, r in ((0.5, 0.085), (1.25, 0.085), (1.25, 0.045), (2.15, 0.045), (2.15, 0.065), (2.32, 0.065))], caps=(False, True))
    return m


def build_tail_turret():
    m = Mesh()
    d, h = TAIL_GUN
    rings = [oval(d + x, h, 0, r * 0.56, r * 0.86, 12) for x, r in ((-0.2, 0.98), (0.2, 0.98), (0.55, 0.78), (0.8, 0.42))]
    solid(m, rings, caps=(False, True))
    return m


def build_vulcan():
    """Six barrels in their clamps."""
    m = Mesh()
    d, h = TAIL_GUN
    solid(m, [circle(d + x, h, 0, r, 8) for x, r in ((0.7, 0.17), (1.02, 0.17), (1.02, 0.06))], caps=(False, False))
    for k in range(6):
        a = 2 * math.pi * k / 6
        solid(m, [circle(d + x, h + 0.09 * math.sin(a), 0.09 * math.cos(a), 0.034, 4) for x in (1.0, 2.2)], caps=(False, True))
    for x in (1.45, 2.05):
        solid(m, [circle(d + x + y, h, 0, 0.135, 8) for y in (0, 0.07)])
    return m


# ══ Assembly ════════════════════════════════════════════════════════════════════
bone = kit.bone
WING_HINGE = (15.0, 4.63, 1.2)


def mirrored(b, by_mesh):
    """The starboard twin of a port bone: the same faces the other way round, sharing its paint."""
    r = dict(b)
    r["name"] = twin(b["name"])
    if "parent" in b:
        r["parent"] = twin(b["parent"])
    r["pivot"] = [-b["pivot"][0]] + list(b["pivot"][1:])
    if b.get("_mesh") is not None:
        r["_mesh"] = None
        by_mesh.append((r, b))
    return r


def twin(name):
    """move_flapL0 -> move_flapR0 (names of port parts carry an L before any number)."""
    k = len(name.rstrip("0123456789"))
    return name[:k - 1] + "R" + name[k:] if name[k - 1] == "L" and name[:k] not in ("wells",) else name


def mirror_mesh(m):
    r = Mesh()
    r.positions = [[-p[0], p[1], p[2]] for p in m.positions]
    r.normals = [[-n[0], n[1], n[2]] for n in m.normals]
    r.uvs = m.uvs
    for poly in m.polys:
        tri = poly[2][0] == poly[3][0]
        q = poly[:3][::-1] if tri else poly[::-1]
        r.polys.append(q + [q[2]] if tri else q)
    return r


def bones_list():
    r = "root"
    out = [
        bone("root"),
        bone("fuselage", r, mesh=build_fuselage(), mat="hull"),
        bone("deck_skin", r, mesh=build_deck_skin(), mat="hull"),
        bone("deck_frames", r, mesh=build_deck_frames(), mat="frame"),
        bone("deck_lining", r, mesh=build_deck_lining(), mat="lining"),
        bone("deck_panel", r, mesh=build_panel(), mat="panel"),
        bone("deck_fit", r, mesh=build_deck_fit(), mat="trim"),
        bone("deck_throttles", r, mesh=build_throttles(), mat="white"),
        bone("deck_seats", r, mesh=build_seats(), mat="seat"),
        bone("move_canopyGlass", r, mesh=build_deck_glass(), mat="glass"),
        bone("wells", r, mesh=build_wells(), mat="well"),
        bone("racks", r, mesh=build_racks(), mat="strut"),
        bone("blisters", r, mesh=build_blisters(), mat="fitting"),
        bone("evs", r, mesh=build_evs(), mat="radome"),
        bone("evs_lens", r, mesh=build_evs_glass(), mat="lens"),
        bone("aerials", r, mesh=build_aerials(), mat="metal"),
        bone("beacons", r, mesh=build_beacons(), mat="red"),
        bone("tail_domes", r, mesh=build_tail_domes(), mat="radome"),
        bone("fin", r, mesh=build_fin(), mat="fin"),
        bone("turret_rings", r, mesh=build_turret_rings(), mat="turret"),
        bone("move_rudder", r, P(fin_x(8.0, 0.88), 8.0), build_rudder(), "fin"),
        bone("move_tailGun", r, P(*TAIL_GUN), build_tail_turret(), "turret"),
        bone("move_tailGunBarrel", "move_tailGun", P(*TAIL_GUN), build_vulcan(), "gunmetal"),
    ]
    lenses = build_turret_glass()
    for name, d, h, up, facing, auto in TURRETS:
        out.append(bone("move_t" + name, r, P(d, h + up * TRUN), build_turret(d, h, up, facing, auto), "turret"))
        out.append(bone("move_t" + name + "Barrel", "move_t" + name, P(d, h + up * TRUN), build_guns(d, h, up, facing), "gunmetal"))
        if name in lenses:
            out.append(bone("lens_" + name, "move_t" + name, mesh=lenses[name], mat="lens"))
    wing = "move_wingL"
    port = [
        bone("move_stabL", r, P(*STAB_PIVOT), build_stab(), "stab"),
        bone("move_bayDoorL", r, door_pivot(BAY[0], BAY[1], 2), build_door(BAY[0], BAY[1], 2, False), "hull"),
        bone("bayDoor_inL", "move_bayDoorL", mesh=build_door(BAY[0], BAY[1], 2, True), mat="well"),
        bone(wing, r, P(*WING_HINGE), build_wing(), "wing"),
        bone("flap_baysL", wing, mesh=build_flap_bays(), mat="flapbay"),
        bone("flap_tracksL", wing, mesh=build_flap_tracks(), mat="fitting"),
        bone("nacellesL", wing, mesh=build_nacelles(), mat="nacelle"),
        bone("ductsL", wing, mesh=build_ducts(), mat="duct"),
        bone("exhaustsL", wing, mesh=build_exhausts(), mat="gunmetal"),
        bone("spinnersL", wing, mesh=build_spinners(), mat="white"),
        bone("strutsL", wing, mesh=build_struts(), mat="fitting"),
        bone("tankL", wing, mesh=build_tanks(), mat="tank"),
        bone("pylonL", wing, mesh=build_pylons(), mat="fitting"),
        bone("move_outriggerL", wing, P(outrigger_d(), chord_h(OUTRIGGER_W) - 0.1, OUTRIGGER_W), build_outrigger(), "strut"),
        bone("outrigger_wheelL", "move_outriggerL", mesh=build_outrigger_wheel(), mat="tyre"),
    ]
    port += [bone(f"move_flapL{i}", wing, flap_pivot(i), build_flap(i), "flap") for i in range(len(FLAPS))]
    port += [bone(f"move_spoilerL{i}", wing, spoiler_pivot(i), build_spoiler(i), "spoiler") for i in range(len(SPOILERS))]
    port += [bone(f"move_fanL{i}", wing, P(d + 0.5, h, w), build_fan(d, h, w), "fan") for i, (d, h, w) in enumerate(engines())]
    port += [bone(f"move_alcmL{i}", wing, P(d + 3, h, PYLON_W + w), build_missile(d, h, PYLON_W + w), "missile") for i, (d, h, w) in enumerate(STATIONS)]
    for g, c, (d0, d1) in zip("FA", GEAR_D, WELLS):
        port += [bone(f"move_gear{g}L", r, P(c, GEAR_PIVOT, GEAR_W), build_leg(c), "strut"),
                 bone(f"wheels{g}L", f"move_gear{g}L", mesh=build_wheels(c), mat="tyre"),
                 bone(f"move_gearDoor{g}L", r, door_pivot(d0, d1, 3), build_door(d0, d1, 3, False), "hull"),
                 bone(f"gearDoor_in{g}L", f"move_gearDoor{g}L", mesh=build_door(d0, d1, 3, True), mat="well")]
    twins = []
    out += port + [mirrored(b, twins) for b in port]
    for tag, s, mat in (("L", 1, "red"), ("R", -1, "green")):       # navigation lights on the wing tips
        m = Mesh()
        w = 28.2
        p = wing_ring(w, FOIL_UP)[1]
        box(m, p[0] - 0.05, p[0] + 0.45, p[1] - 0.1, p[1] + 0.03, *sorted((s * (w - 0.1), s * (w + 0.09))), bottom=True)
        out.append(bone("navlight" + tag, "move_wing" + tag, mesh=m, mat=mat))
    for i, (d, h, w) in enumerate(BOMBS):
        out.append(bone(f"move_bomb{i}", r, P(d + 1, h, w), build_bomb(d, h, w), "bomb"))
        m = Mesh()
        solid(m, [bomb_ring(d + x, h, w, x * 0.2 / 0.45 * 0.83 + 0.052) for x in (0.24, 0.34)], caps=(False, False))
        out.append(bone(f"bomb_band{i}", f"move_bomb{i}", mesh=m, mat="yellow"))
    return out, twins


def merge(bones):
    """Every part that doesn't move on its own is folded into the moving part (or root) that carries it."""
    by = {b["name"]: b for b in bones}
    keep = [b for b in bones if b["name"] == "root" or kit.is_moving(b["name"])]

    def carrier(b):
        while b["name"] != "root" and not kit.is_moving(b["name"]):
            b = by[b["parent"]]
        return b
    for b in bones:
        c = carrier(b)
        if c is b or "poly_mesh" not in b:
            continue
        pm = c.setdefault("poly_mesh", {"normalized_uvs": True, "positions": [], "normals": [], "uvs": [], "polys": []})
        o = [len(pm[k]) for k in ("positions", "normals", "uvs")]
        for k in ("positions", "normals", "uvs"):
            pm[k] = pm[k] + b["poly_mesh"][k]
        pm["polys"] = pm["polys"] + [[[v[i] + o[i] for i in range(3)] for v in poly] for poly in b["poly_mesh"]["polys"]]
    return keep


TEX_W, TEX_H = 2048, 1024
TEXELS_PER_M = 23.0
PAINTED = {"hull", "well", "fitting", "fin", "stab", "wing", "nacelle", "turret", "fan", "tank", "missile", "radome", "tyre",
           "flap", "spoiler", "flapbay", "panel", "lining", "seat", "trim"}
FINE = {"fitting": 0.8, "well": 0.5, "fan": 1.3, "missile": 0.8, "tyre": 1.0, "tank": 0.8, "flapbay": 0.6, "panel": 2.4, "lining": 0.8, "seat": 1.2, "trim": 0.9}


def metric(p):
    """Model px -> painter frame in metres: x = out to port, y = height, z = station d."""
    return (p[0] / PX, p[1] / PX, p[2] / PX + ORIGIN)


def in_plane(v, n):
    k = sum(a * b for a, b in zip(v, n))
    u = [a - k * b for a, b in zip(v, n)]
    s = math.sqrt(sum(a * a for a in u))
    return tuple(a / s for a in u) if s > 0.3 else None


def fore_aft(n, p):
    return in_plane((0.0, 0.0, 1.0), n)


def chordline(table):
    """Texel rows follow the fold of the skin just ahead of them, so the paint along it is straight."""
    def f(n, p):
        w = abs(p[0])
        frac = (p[2] - le(w)) / (te(w) - le(w))
        k = max([x for x, _ in table if x <= frac + 0.02] or [0.0])
        return in_plane((1.0 if p[0] >= 0 else -1.0, 0.0, lerp(0.752, 0.543, k)), n)
    return f


def stabline(n, p):
    k = max(0.0, min(1.0, (abs(p[0]) - 0.7) / 7.23))
    frac = (p[2] - lerp(38.4, 44.2, k)) / (lerp(46.1, 46.75, k) - lerp(38.4, 44.2, k))
    f = max([x for x in (0.0, 0.05, 0.35, 0.72) if x <= frac + 0.02] or [0.0])
    return in_plane((1.0 if p[0] >= 0 else -1.0, 0.0, lerp(5.8, 0.65, f) / 7.23), n)


WINGLINE = chordline(sorted(set(FOIL_UP) | set(FOIL_LO)))
ALONG = {"hull": fore_aft, "wing": WINGLINE, "flap": WINGLINE, "spoiler": WINGLINE, "flapbay": WINGLINE, "stab": stabline,
         "fin": fore_aft, "nacelle": fore_aft, "tank": fore_aft, "missile": fore_aft, "fitting": fore_aft, "radome": fore_aft}


def texture_and_uvs(bones, twins):
    import uv_atlas as ua
    import paint_b52
    atlas = ua.Atlas(TEX_W, TEX_H, density=TEXELS_PER_M, metric=metric, painted=PAINTED,
                     align=True, level_walls=True, fine=FINE, along=ALONG)
    for b in bones:
        m = b.get("_mesh")
        if m is not None:
            m.mats = [b["_mat"]] * len(m.polys)
            atlas.add_mesh(b["name"], m)
    atlas.pack()
    for r, port in twins:
        r["_mesh"] = mirror_mesh(port["_mesh"])
    os.makedirs(os.path.dirname(TEX_OUT), exist_ok=True)
    paint_b52.paint(atlas, TEX_OUT)
    print(f"atlas: {len(atlas.charts)} charts, {atlas.fill:.0%} of {TEX_W}x{TEX_H} used")


def hinge_axis(a, b):
    """Unit vector (model frame) along a hinge from a to b (metres d, h, w)."""
    v = [q - p for p, q in zip(P(*a), P(*b))]
    n = math.sqrt(sum(c * c for c in v))
    return [c / n for c in v]


def flap_axis(i, side):
    a, b = (wing_pt(w, 0.74, FOIL_LO) for w in FLAPS[i])
    return hinge_axis((a[0], a[1], a[2] * side), (b[0], b[1], b[2] * side))


def spoiler_axis(i, side):
    a, b = (wing_pt(w, 0.61, FOIL_UP) for w in SPOILERS[i])
    return hinge_axis((a[0], a[1], a[2] * side), (b[0], b[1], b[2] * side))


def about(axis, deg):
    """Rotation matrix about a unit axis."""
    x, y, z = axis
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    k = 1 - c
    return [[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
            [z * x * k - y * s, z * y * k + x * s, c + z * z * k]]


def pose(bones):
    """Preview poses matching B52Renderer: OPEN = on the ground, doors open; FLY = gear up, wings bent up."""
    for b in bones:
        n = b["name"]
        tag = next((t for t in ("L", "R") if n.rstrip("0123456789").endswith(t)), "L")
        s, i = (1 if tag == "L" else -1), int(n[-1]) if n[-1].isdigit() else 0
        if n.startswith("move_gearDoor") and not FLY:
            b["matrix"] = about((0, 0, 1), 88 * s)
        if n.startswith("move_bayDoor") and OPEN:
            b["matrix"] = about((0, 0, 1), 80 * s)
        if n.startswith("move_flap") and OPEN:
            b["matrix"] = about(flap_axis(i, s), 32 * s)
            b["shift"] = [0, -5, 13]
        if n.startswith("move_spoiler") and OPEN:
            b["matrix"] = about(spoiler_axis(i, s), -40 * s)
        if FLY and n.startswith("move_wing"):
            b["matrix"] = about((0, 0, 1), 5.5 * s)
    if FLY:
        bones = [b for b in bones if not b["name"].startswith(("move_gearF", "move_gearA", "move_outrigger"))]
    return bones


def build():
    bones, twins = bones_list()
    texture_and_uvs(bones, twins)
    for b in bones:
        m = b.pop("_mesh", None)
        b.pop("_mat", None)
        if m is not None:
            b["poly_mesh"] = m.to_json()
    bones = merge(bones)
    if PREVIEW:
        bones = pose(bones)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry." + NAME, "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 64, "visible_bounds_height": 16, "visible_bounds_offset": [0, 6, 0]},
        "bones": bones}]}
    out = os.path.join(OUT_DIR if PREVIEW else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle'), NAME + '.geo.json')
    with open(out, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    print(f"wrote {os.path.relpath(out)}: {len(bones)} bones, {sum(len(b.get('poly_mesh', {}).get('polys', [])) for b in bones)} polys")
    if PREVIEW:
        return
    anim = os.path.join(ASSETS, 'animations', 'bedrock', 'vehicle', NAME + '.animation.json')

    def recoil(name, px, back):
        return {"animation_length": back, "bones": {name: {"position": {"0": [0, 0, 0], "0.04": [0, 0, px], f"{back}": [0, 0, 0]}}}}
    with open(anim, 'w') as f:
        json.dump({"format_version": "1.8.0", "animations": {
            "animation.dorsal_gun.fire": recoil("move_tDorsalBarrel", 2.0, 0.12),
            "animation.ventral_gun.fire": recoil("move_tVentralBarrel", 2.0, 0.12)}}, f, indent=1)
    sys.path.insert(0, os.path.join(HERE, '..', 'bbmesh'))
    import geo_bbmodel
    geo_bbmodel.geo_to_bbmodel(out, TEX_OUT, os.path.join(HERE, NAME + '.bbmodel'))


if __name__ == '__main__':
    os.makedirs(OUT_DIR, exist_ok=True)
    build()
