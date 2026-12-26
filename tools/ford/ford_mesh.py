"""
Geometry helpers of the Ford carrier: ship frame, lofts, boxes, domes and polygon decks with holes.

Ship frame (metres): d = distance aft of the flight deck's forward edge, h = height above the
waterline, w = distance from the centreline (port positive).
Model axes (Bedrock / SBW convention): +Y up, bow toward -Z, origin at mid-length on the
centreline, FLOAT_RAISE below the waterline.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402,F401  (shared flat-shaded poly_mesh builder)

SCALE = 1.5                    # 1 block = 1.5 m, as for the other warships
PX = 16.0 / SCALE
LENGTH = 332.0
MID = LENGTH / 2
FLOAT_RAISE = 0.2 * SCALE      # SBW floats the entity with its origin ~0.2 blocks under water


def P(d, h, w=0.0):
    return [round(w * PX, 4), round((h + FLOAT_RAISE) * PX, 4), round((d - MID) * PX, 4)]


def lerp(a, b, t):
    return a + (b - a) * t


def mix(p, q, t):
    return tuple(lerp(a, b, t) for a, b in zip(p, q))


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
    face(m, pts, out)
    face(m, [mirror(p) for p in pts], mirror(out))


def two_sided(m, pts, out, thick=0.05):
    """A thin sheet seen from both sides, its back ``thick`` behind the front."""
    k = thick / math.sqrt(sum(c * c for c in out))
    face(m, pts, out)
    face(m, [tuple(c - k * o for c, o in zip(p, out)) for p in pts[::-1]], [-c for c in out])


def flat(q, tol=0.03):
    """The quad, or two triangles when it is warped (its paint would not lie level otherwise)."""
    (ax, ay, az), b, c, d = q
    u, v, w = ([p[0] - ax, p[1] - ay, p[2] - az] for p in (b, c, d))
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    size = math.sqrt(sum(x * x for x in n)) or 1e9
    return [q] if abs(sum(n[i] * w[i] for i in range(3))) / size < tol else [[q[0], b, c], [q[0], c, d]]


def skin(m, a, b, out):
    """Quads between two rows of points."""
    for k in range(len(a) - 1):
        q = [a[k], a[k + 1], b[k + 1], b[k]]
        if q[0] == q[3]:
            face(m, q[:3], out)
        elif q[1] == q[2]:
            face(m, [q[0], q[1], q[3]], out)
        else:
            for t in flat(q):
                face(m, t, out)


def solid(m, rings, caps=(True, True), skip=()):
    """Loft through rings of ship points round a convex body, faces outward; ``skip`` = sides left out."""
    cen = [sum(p[i] for r in rings for p in r) / sum(len(r) for r in rings) for i in range(3)]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            if k in skip:
                continue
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


def box(m, d0, d1, h0, h1, w0, w1, bottom=False, top=True):
    solid(m, [[(d0, h, w0), (d0, h, w1), (d1, h, w1), (d1, h, w0)] for h in (h0, h1)], caps=(bottom, top))


def circle(d, h, w, r, n, axis='h'):
    out = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        c, s = r * math.cos(a), r * math.sin(a)
        out.append((d + c, h, w + s) if axis == 'h' else (d, h + c, w + s) if axis == 'd' else (d + c, h + s, w))
    return out


def vprism(m, d, w, h0, h1, r0, r1=None, n=8, bottom=False, top=True):
    solid(m, [circle(d, h0, w, r0, n), circle(d, h1, w, r0 if r1 is None else r1, n)], caps=(bottom, top))


def tube(m, d0, d1, h, w, r0, r1=None, n=8, caps=(True, True)):
    solid(m, [circle(d0, h, w, r0, n, 'd'), circle(d1, h, w, r0 if r1 is None else r1, n, 'd')], caps=caps)


def dome(m, d, h, w, r, n=8, neck=0.72, foot=0.8):
    """A satellite radome: tapered foot, then the round cover."""
    rings = [circle(d, h + r * z, w, r * k, n) for z, k in ((0, neck), (foot, 1.0), (foot + 0.55, 0.9), (foot + 0.95, 0.55))]
    rings.append(circle(d, h + r * (foot + 1.12), w, r * 0.16, n))
    solid(m, rings, caps=(False, True))


def beam(m, a, b, t, t1=None):
    """A square strut from a to b, ``t`` thick (each end cut square to the main direction)."""
    t1 = t if t1 is None else t1
    run = [abs(q - p) for p, q in zip(a, b)]
    ax = run.index(max(run))
    i, j = [k for k in range(3) if k != ax]
    rings = []
    for p, k in ((a, t / 2), (b, t1 / 2)):
        ring = []
        for x, y in ((-k, -k), (-k, k), (k, k), (k, -k)):
            q = list(p)
            q[i] += x
            q[j] += y
            ring.append(tuple(q))
        rings.append(ring)
    solid(m, rings)


# ── flat decks with openings ────────────────────────────────────────────────────
def _area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def triangulate(outline, holes=()):
    """Ear clipping; holes are joined to the outline by bridges. Shares every vertex between
    neighbours, so no hairline gaps open in the deck."""
    ring = list(outline) if _area(outline) > 0 else list(outline)[::-1]
    for hole in sorted(holes, key=lambda h: -max(p[0] for p in h)):
        hole = list(hole) if _area(hole) < 0 else list(hole)[::-1]
        i = max(range(len(hole)), key=lambda k: hole[k][0])
        hole = hole[i:] + hole[:i]
        q = hole[0]

        def clear(p):
            for a, b in list(zip(ring, ring[1:] + ring[:1])) + list(zip(hole, hole[1:] + hole[:1])):
                if p in (a, b) or q in (a, b):
                    continue
                if _cross(p, q, a) * _cross(p, q, b) <= 0 and _cross(a, b, p) * _cross(a, b, q) <= 0:
                    return False
            return True

        def inside(k):
            a, p, b = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
            if _cross(a, p, b) >= 0:
                return _cross(a, p, q) > 0 and _cross(p, b, q) > 0
            return _cross(a, p, q) > 0 or _cross(p, b, q) > 0
        best = min((k for k in range(len(ring)) if inside(k) and clear(ring[k])),
                   key=lambda k: (ring[k][0] - q[0]) ** 2 + (ring[k][1] - q[1]) ** 2)
        ring = ring[:best + 1] + hole + [q] + ring[best:]
    tris = []
    while len(ring) > 3:
        ears = []
        for k in range(len(ring)):
            a, p, b = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
            c = _cross(a, p, b)
            if c <= 1e-9:
                continue
            if any(x not in (a, p, b) and _cross(a, p, x) >= -1e-9 and _cross(p, b, x) >= -1e-9 and _cross(b, a, x) >= -1e-9 for x in ring):
                continue
            longest = max((a[0] - p[0]) ** 2 + (a[1] - p[1]) ** 2, (b[0] - p[0]) ** 2 + (b[1] - p[1]) ** 2, (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)
            ears.append((c / longest, k))
        if not ears:                               # only collinear leftovers
            k = min(range(len(ring)), key=lambda k: abs(_cross(ring[k - 1], ring[k], ring[(k + 1) % len(ring)])))
            ring.pop(k)
            continue
        k = max(ears)[1]
        tris.append((ring[k - 1], ring[k], ring[(k + 1) % len(ring)]))
        ring.pop(k)
    if len(ring) == 3 and abs(_cross(*ring)) > 1e-9:
        tris.append(tuple(ring))
    return tris


def deck_plate(m, outline, h, holes=(), up=True):
    for t in triangulate(outline, holes):
        face(m, [(d, h, w) for d, w in t], (0, 1 if up else -1, 0))


def wall(m, w, d0, d1, h0, h1, out, holes=()):
    """A wall in the plane w = const with (d0, d1, h0, h1, corner) openings, corners cut at 45 degrees."""
    outline = [(d0, h0), (d1, h0), (d1, h1), (d0, h1)]
    for t in triangulate(outline, [opening(*o) for o in holes]):
        face(m, [(d, h, w) for d, h in t], (0, 0, out))


def opening(d0, d1, h0, h1, c):
    """Outline of a hangar opening: square at the sill, cut corners at the top."""
    return [(d0, h0), (d1, h0), (d1, h1 - c), (d1 - c, h1), (d0 + c, h1), (d0, h1 - c)]


def rail(m, pts, out, h=1.15):
    """A guard rail (cut-out texture) along a polyline, seen from both sides."""
    for a, b in zip(pts, pts[1:]):
        two_sided(m, [a, b, (b[0], b[1] + h, b[2]), (a[0], a[1] + h, a[2])], out)
