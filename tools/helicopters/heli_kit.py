#!/usr/bin/env python3
"""
What the AH-64E and the Bell 360 have in common: solids, skins with windows cut out of them, wings,
rotor blades, wheels, missiles, crew stations, and writing the Bedrock model, its texture and the
Blockbench project.

Aircraft frame (metres): d = distance aft of the nose, h = height, w = distance out to port.
1 block = 1 m. Model axes (Bedrock / SBW): +Y up, nose toward -Z.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for _d in ('rah66', 'independence', 'zumwalt', 'bbmesh'):
    sys.path.insert(0, os.path.join(HERE, '..', _d))
from build_rah66 import Mesh  # noqa: E402

PX = 16.0
ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
ORIGIN = [0.0, 0.0]                              # station and height of the model's origin (set by each build)


def P(d, h, w=0.0):
    return [round(w * PX, 4), round((h - ORIGIN[1]) * PX, 4), round((d - ORIGIN[0]) * PX, 4)]


def metric(p):
    """Model px -> the painter's frame in metres: x out to port, y height, z station."""
    return p[0] / PX, p[1] / PX + ORIGIN[1], p[2] / PX + ORIGIN[0]


# ── vectors (d, h, w) ─────────────────────────────────────────────────────────
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def lerp(a, b, t): return a + (b - a) * t
def mix(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))
def mid(pts): return tuple(sum(p[i] for p in pts) / len(pts) for i in range(3))


def norm(a):
    s = math.sqrt(dot(a, a)) or 1.0
    return mul(a, 1 / s)


def normal(q):
    """Unit normal of a polygon (Newell); its sign follows the winding."""
    n = [0.0, 0.0, 0.0]
    for a, b in zip(q, q[1:] + q[:1]):
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            n[i] += (a[j] - b[j]) * (a[k] + b[k])
    return norm(n)


def flip(pts):
    """The same points on the other side of the aircraft."""
    return [(p[0], p[1], -p[2]) for p in pts]


def interp(table, x):
    """Straight-line interpolation in rows (x, a, b, ...)."""
    if x <= table[0][0]:
        return table[0][1:]
    for a, b in zip(table, table[1:]):
        if a[0] <= x <= b[0]:
            return mix(a[1:], b[1:], (x - a[0]) / (b[0] - a[0]))
    return table[-1][1:]


# ── convex polygons in a plane ────────────────────────────────────────────────
def _side(p, a, b): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _half(poly, a, b, keep=1):
    """The part of a convex polygon to the left (keep = 1) or right of the line a-b."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        sp, sq = keep * _side(p, a, b), keep * _side(q, a, b)
        if sp >= -1e-9:
            out.append(p)
        if (sp > 1e-9 and sq < -1e-9) or (sp < -1e-9 and sq > 1e-9):
            t = sp / (sp - sq)
            out.append((lerp(p[0], q[0], t), lerp(p[1], q[1], t)))
    return out


def _area(poly): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def _ccw(poly): return list(poly) if _area(poly) > 0 else list(poly)[::-1]


def cut(poly, knife):
    """(pieces of ``poly`` outside the convex ``knife``, the piece inside it or None)."""
    outside, rest, knife = [], list(poly), _ccw(knife)
    for a, b in zip(knife, knife[1:] + knife[:1]):
        out = _half(rest, a, b, -1)
        if len(out) > 2 and abs(_area(out)) > 1e-5:
            outside.append(out)
        rest = _half(rest, a, b, 1)
        if len(rest) < 3 or abs(_area(rest)) < 1e-5:
            return [poly], None
    return outside, rest


def grown(poly, t):
    """A convex polygon with every edge moved out by ``t``."""
    poly = _ccw(poly)
    n, lines = len(poly), []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        s = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / s * t, -(b[0] - a[0]) / s * t
        lines.append(((a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)))
    out = []
    for i in range(n):
        (a, b), (c, d) = lines[i - 1], lines[i]
        r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
        k = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0])
        out.append((a[0] + r[0] * k, a[1] + r[1] * k))
    return out


# ── parts ─────────────────────────────────────────────────────────────────────
def flat(q, tol=0.012):
    """The quad, or two triangles when it is warped more than ``tol`` metres."""
    if len(q) != 4:
        return [q]
    n = normal(q[:3])
    return [q] if abs(dot(n, sub(q[3], q[0]))) < tol else [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]


class Part:
    """The mesh of one bone; every face has a material."""

    def __init__(self, mat="hull"):
        self.m, self.mat = Mesh(), mat

    def face(self, pts, out, mat=None):
        n = len(self.m.polys)
        self.m.face(*[P(*p) for p in pts], out=[out[2], out[1], out[0]])
        self.m.mats[n:] = [mat or self.mat] * (len(self.m.polys) - n)

    def quad(self, q, inside, mat=None, tol=0.012):
        """A quad facing away from the point ``inside``."""
        for f in flat(list(q), tol):
            self.face(f, sub(mid(f), inside), mat)

    def cap(self, ring, out, mat=None):
        n = len(ring)
        for i in range((n - 1) // 2):
            self.face([ring[i], ring[i + 1], ring[n - 2 - i], ring[n - 1 - i]], out, mat)

    def loft(self, rings, mat=None, caps=(True, True), skip=(), inward=False, tol=0.012):
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            c = mid(a + b)
            for k in range(n):
                if k in skip:
                    continue
                for f in flat([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], tol):
                    o = sub(mid(f), c)
                    self.face(f, mul(o, -1) if inward else o, mat)
        for ring, other, on in ((rings[0], rings[1], caps[0]), (rings[-1], rings[-2], caps[1])):
            if on:
                o = sub(mid(ring), mid(other))
                self.cap(ring, mul(o, -1) if inward else o, mat)

    def tube(self, a, b, r, r1=None, n=6, mat=None, caps=(True, True), turn=0.5, inward=False):
        self.loft([ring(a, sub(b, a), r, n, turn), ring(b, sub(b, a), r if r1 is None else r1, n, turn)], mat, caps, inward=inward)

    def rod(self, pts, r, n=5, mat=None):
        for a, b in zip(pts, pts[1:]):
            self.tube(a, b, r, n=n, mat=mat)

    def box(self, d0, d1, h0, h1, w0, w1, mat=None):
        self.loft([[(d, h0, w0), (d, h0, w1), (d, h1, w1), (d, h1, w0)] for d in (d0, d1)], mat)

    def slab(self, pts, thick, mat=None, edge=None):
        """A flat plate: outline ``pts`` given a thickness (half to either side)."""
        n = normal(pts)
        a, b = ([add(p, mul(n, s * thick / 2)) for p in pts] for s in (1, -1))
        c = mid(pts)
        self.cap(a, n, mat)
        self.cap(b, mul(n, -1), mat)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            self.face([a[i], a[j], b[j], b[i]], sub(mix(pts[i], pts[j], 0.5), c), edge or mat)

    def foil(self, sections, mat=None, caps=(True, True), up=(0, 1, 0)):
        """A wing: sections (leading edge point, trailing edge point, thickness)."""
        self.loft([foil_ring(le, te, t, up) for le, te, t in sections], mat, caps)


FOIL = ((0.0, 0.0), (0.09, 0.36), (0.36, 0.5), (1.0, 0.07), (1.0, -0.07), (0.36, -0.5), (0.09, -0.36))


def foil_ring(le, te, t, up=(0, 1, 0)):
    return [add(mix(le, te, x), mul(up, y * t)) for x, y in FOIL]


def ring(c, axis, r, n=8, turn=0.5, squash=1.0):
    """``n`` points round ``c``; ``squash`` scales the direction nearest to up."""
    a = norm(axis)
    ref = (0.0, 1.0, 0.0) if abs(a[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = norm(cross(ref, a))
    v = cross(a, u)
    return [add(c, add(mul(u, r * math.cos(2 * math.pi * (k + turn) / n)), mul(v, squash * r * math.sin(2 * math.pi * (k + turn) / n))))
            for k in range(n)]


# ── skin with windows ─────────────────────────────────────────────────────────
class Window:
    """A convex opening in the skin, drawn in the side view (d, h) or from above (d, w)."""

    def __init__(self, view, poly, frame=None, glass=None, width=0.05, side=0, depth=0.035, lined=True):
        self.view, self.poly, self.side = view, poly, side
        self.frame, self.glass, self.width, self.depth, self.lined = frame, glass, width, depth, lined

    def takes(self, n):
        if self.view == 'side':
            return abs(n[2]) > 0.25 and (not self.side or n[2] * self.side > 0)
        return abs(n[2]) <= 0.25 and (n[1] > 0.25 if self.view == 'top' else n[1] < -0.25)


def carve(skin, pts, out, windows, mat=None, lining=None, thick=0.05):
    """Adds a flat piece of skin with its windows cut out: frame, sunk glass and the edges of the
    opening go to the window's own parts. ``lining``: a part for the face the crew sees."""
    n = normal(pts)
    if dot(n, out) < 0:
        n = mul(n, -1)
    # thickness goes straight in (or down), so that the inner faces of neighbours meet too
    into = (0, 0, -math.copysign(1, n[2])) if abs(n[2]) > 0.25 else (0, -math.copysign(1, n[1]), 0)
    todo = [w for w in windows if w.takes(n)]
    views = {w.view for w in todo}

    def back(piece, part, m):
        part.face([add(p, mul(into, thick)) for p in piece], mul(n, -1), m)
    if not todo:
        skin.face(pts, out, mat)
        if lining:
            back(pts, lining, "lining")
        return
    v = views.pop()
    k = 2 if v == 'side' else 1                  # the coordinate the plane gives back
    flat2 = (lambda p: (p[0], p[1])) if k == 2 else (lambda p: (p[0], p[2]))
    o = pts[0]

    def lift(p):
        for q in pts:                            # corners stay exactly where the neighbours have them
            if math.dist(flat2(q), p) < 1e-7:
                return q
        if k == 2:
            return p[0], p[1], o[2] - (n[0] * (p[0] - o[0]) + n[1] * (p[1] - o[1])) / n[2]
        return p[0], o[1] - (n[0] * (p[0] - o[0]) + n[2] * (p[1] - o[2])) / n[1], p[1]
    skins = [[flat2(p) for p in pts]]
    for w in todo:
        left, taken = [], []
        for s in skins:
            o2, i2 = cut(s, grown(w.poly, w.width) if w.width else w.poly)
            left += o2
            if i2:
                taken.append(i2)
        skins = left
        for t in taken:
            rim, pane = cut(t, w.poly) if w.width else ([], t)
            if w.frame:
                for r in rim if pane or w.width else [t]:
                    q = [lift(p) for p in r]
                    w.frame.face(q, n, "frame")
                    if w.lined:
                        back(q, w.frame, "lining")
            if not pane:
                continue
            q = [lift(p) for p in pane]
            if w.glass:
                w.glass.face([add(p, mul(into, w.depth * 0.6)) for p in q], n, "glass")
            knife, c = _ccw(w.poly), mid(q)
            for a, b, pa, pb in zip(pane, pane[1:] + pane[:1], q, q[1:] + q[:1]):
                if any(abs(_side(a, x, y)) < 1e-6 and abs(_side(b, x, y)) < 1e-6 for x, y in zip(knife, knife[1:] + knife[:1])):
                    e = [pa, pb, add(pb, mul(into, thick)), add(pa, mul(into, thick))]
                    (w.frame or skin).face(e, sub(c, mix(pa, pb, 0.5)), "frame" if w.frame else "well")
    for s in skins:
        q = [lift(p) for p in s]
        skin.face(q, out, mat)
        if lining:
            back(q, lining, "lining")


def fuselage(skin, stations, windows=(), lining=None, lined=(0, 0), caps=(True, True), mat=None):
    """Lofts half sections [(h, w), ...] running from the keel's edge up to the roof's edge; the
    keel and the roof are the flat strips between the two sides."""
    rings = []
    for d, half in stations:
        side = [(d, h, w) for h, w in half]
        rings.append(side + flip(side[::-1]))
    m, n = len(stations[0][1]), len(rings[0])
    for a, b in zip(rings, rings[1:]):
        c = mid(a + b)
        d0, d1 = a[0][0], b[0][0]
        line = lining if lined[0] - 1e-6 <= d0 and d1 <= lined[1] + 1e-6 else None
        for k in range(n):
            q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
            if k > n - 2 or k == m - 1:
                parts = [q]                      # keel and roof strips are level across: never warped
            else:
                parts = flat(q, 0.004)
                if k > m - 1 and len(parts) == 2:            # split like the other side
                    parts = [[q[1], q[0], q[3]], [q[1], q[3], q[2]]]
            for f in parts:
                carve(skin, f, sub(mid(f), c), windows, mat, line if mid(f)[1] > lined_above(d0, lined) else None)
    if caps[0]:
        skin.cap(rings[0], (-1, 0, 0), mat)
    if caps[1]:
        skin.cap(rings[-1], (1, 0, 0), mat)


def lined_above(d, lined):
    return lined[2] if len(lined) > 2 else -9


def section(stations, d):
    """The half section at any station."""
    for (d0, a), (d1, b) in zip(stations, stations[1:]):
        if d0 <= d <= d1:
            return [mix(p, q, (d - d0) / (d1 - d0)) for p, q in zip(a, b)]
    return stations[0][1] if d < stations[0][0] else stations[-1][1]


def skin_w(stations, d, h):
    """Half width of the fuselage at a station and height."""
    s = section(stations, d)
    return interp([(p[0], p[1]) for p in s], h)[0]


def patch(part, stations, poly, side, lift=0.0, back=0.03, mat=None):
    """The piece of side skin a door covers (``poly`` in the side view), with a back to it."""
    ds = [d for d, _ in stations]
    for d0, d1 in zip(ds, ds[1:]):
        a, b = section(stations, d0), section(stations, d1)
        for i in range(len(a) - 1):
            q = [(d0, *a[i]), (d0, *a[i + 1]), (d1, *b[i + 1]), (d1, *b[i])]
            for f in flat(q, 0.004):
                n = normal(f)
                n = n if n[2] > 0 else mul(n, -1)
                if n[2] < 0.25:
                    continue
                piece = cut(_ccw([(p[0], p[1]) for p in f]), poly)[1]
                if not piece:
                    continue
                o = f[0]
                pts = [(x, y, o[2] - (n[0] * (x - o[0]) + n[1] * (y - o[1])) / n[2]) for x, y in piece]
                k = [add(p, mul(n, lift)) for p in pts]
                u = [sub(p, mul(n, back)) for p in pts]
                s = (lambda q: q) if side > 0 else flip
                m = n if side > 0 else (n[0], n[1], -n[2])
                part.face(s(k), m, mat)
                part.face(s(u), mul(m, -1), "well")
                knife = _ccw(poly)
                c = mid(s(k))
                for j in range(len(piece)):
                    a2, b2 = piece[j], piece[(j + 1) % len(piece)]
                    if any(abs(_side(a2, x, y)) < 1e-6 and abs(_side(b2, x, y)) < 1e-6 for x, y in zip(knife, knife[1:] + knife[:1])):
                        e = s([k[j], k[(j + 1) % len(piece)], u[(j + 1) % len(piece)], u[j]])
                        part.face(e, sub(mid(e), c), "well")


def well(part, stations, poly, side, inner, mat="well"):
    """The recess behind an opening in the side skin: walls from its rim in to the plane w = ``inner``."""
    rim = [(d, h, side * (skin_w(stations, d, h) - 0.005)) for d, h in _ccw(poly)]
    back = [(d, h, side * inner) for d, h in _ccw(poly)]
    c = mid(rim + back)
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        q = [rim[i], rim[j], back[j], back[i]]
        for f in flat(q):
            part.face(f, sub(c, mid(f)), mat)
    part.cap(back, (0, 0, side), mat)


def inset(p, q, margin, depth, rim="metal", inside="duct", out=None):
    """An opening in a quad: a rim ``margin`` wide (share of the quad) round a recess."""
    n = normal(q)
    if dot(n, out) < 0:
        n = mul(n, -1)
    c = mid(q)
    a = [mix(v, c, margin) for v in q]
    b = [sub(mix(v, c, margin + 0.06), mul(n, depth)) for v in q]
    for i in range(4):
        j = (i + 1) % 4
        p.face([q[i], q[j], a[j], a[i]], n, rim)
        for f in flat([a[i], a[j], b[j], b[i]]):
            p.face(f, sub(mid(b), mid(f)), inside)
    p.face(b, n, inside)


def oval(c, a, b, n=12):
    """A level ring: half length ``a`` along the aircraft, half width ``b``."""
    return [(c[0] + a * math.cos(2 * math.pi * (i + .5) / n), c[1], c[2] + b * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)]


# ── running gear, rotors, weapons ─────────────────────────────────────────────
def wheel(p, d, h, w, r, width, n=12, hub=0.52):
    """Tyre and hub, turning about the lateral axis."""
    def rg(x, q): return ring((d, h, w + x), (0, 0, 1), q, n, 0.5)
    e = width / 2
    p.loft([rg(-e, r * 0.8), rg(-e * 0.62, r), rg(e * 0.62, r), rg(e, r * 0.8)], "tyre", (False, False))
    for s in (1, -1):
        a, b = rg(s * e, r * 0.8), rg(s * e * 0.9, r * hub)
        for i in range(n):
            j = (i + 1) % n
            p.face([a[i], a[j], b[j], b[i]], (0, 0, s), "tyre")
        p.cap(b, (0, 0, s), "wheel")
        p.tube((d, h, w + s * e * 0.88), (d, h, w + s * e * 1.12), r * 0.17, n=6, mat="metal", caps=(s < 0, s > 0))


def blade(p, hub, angle, stations, mat="rotor", droop=0.0, spin=1):
    """One main rotor blade: stations (r, leading edge offset, chord, thickness); it leads toward
    ``spin`` (+1 = counter-clockwise from above)."""
    a = math.radians(angle)
    out, lead = (-math.cos(a), 0.0, math.sin(a)), (math.sin(a) * spin, 0.0, math.cos(a) * spin)
    rings = []
    for r, le, chord, t in stations:
        c = add(add(hub, mul(out, r)), (0, -droop * r * r, 0))
        rings.append([add(add(c, mul(lead, le - x * chord)), (0, y * t, 0)) for x, y in ((0, 0), (0.28, 0.5), (1, 0.06), (1, -0.06), (0.28, -0.5))])
    p.loft(rings[:-1], mat, (True, False))
    p.loft(rings[-2:], "rotorTip", (False, True))


def tail_blade(p, c, angle, r0, r1, chord, t, mat="rotor"):
    """One tail rotor blade in the plane square to the lateral axis."""
    a = math.radians(angle)
    out, lead = (math.cos(a), math.sin(a), 0.0), (-math.sin(a), math.cos(a), 0.0)
    def rg(r, k): return [add(add(c, mul(out, r)), add(mul(lead, (0.5 - x) * chord * k), (0, 0, y * t))) for x, y in ((0, 0), (0.3, 0.5), (1, 0), (0.3, -0.5))]
    p.tube(c, add(c, mul(out, r0 + 0.04)), 0.035, n=5, mat="metal")
    p.loft([rg(r0, 0.55), rg(r0 + 0.14, 1), rg(r1 - 0.1, 1)], mat, (True, False))
    p.loft([rg(r1 - 0.1, 1), rg(r1, 1)], "rotorTip", (False, True))


def hellfire(p, d, h, w, length=1.63, r=0.089):
    """AGM-114, nose at station ``d``: seeker, bands, body, four tail and four strake fins."""
    c = lambda x: (d + x, h, w)                                                                    # noqa: E731
    p.loft([ring(c(0.0), (1, 0, 0), 0.03, 8), ring(c(0.04), (1, 0, 0), 0.066, 8), ring(c(0.11), (1, 0, 0), r, 8)], "seeker", (True, False))
    for x0, x1, m in ((0.11, 0.2, "missile"), (0.2, 0.235, "band"), (0.235, 0.62, "missile"), (0.62, 0.65, "band"), (0.65, length, "missile")):
        p.loft([ring(c(x0), (1, 0, 0), r, 8), ring(c(x1), (1, 0, 0), r, 8)], m, (False, x1 == length))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        u = (0.0, math.sin(a), math.cos(a))
        for x0, x1, x2, s in ((length - 0.24, length - 0.13, length - 0.01, 0.165), (0.42, 0.52, 0.56, 0.12)):
            p.slab([add(c(x0), mul(u, r * 0.9)), add(c(x1), mul(u, s)), add(c(x2), mul(u, s)), add(c(x2), mul(u, r * 0.9))], 0.012, "missile")


def rocket_pod(p, d, h, w, length=1.65, r=0.205):
    """M261: nineteen 70 mm tubes."""
    c = lambda x: (d + x, h, w)                                                                    # noqa: E731
    p.loft([ring(c(0.0), (1, 0, 0), r * 0.94, 12), ring(c(0.05), (1, 0, 0), r, 12), ring(c(length), (1, 0, 0), r, 12)], "pod", (False, False))
    p.cap(ring(c(0.0), (1, 0, 0), r * 0.94, 12), (-1, 0, 0), "tubes")
    p.cap(ring(c(length), (1, 0, 0), r, 12), (1, 0, 0), "tubes")
    for x in (0.55, 1.05):
        p.box(d + x - 0.04, d + x + 0.04, h + r * 0.9, h + r + 0.06, w - 0.05, w + 0.05, "metal")


# ── crew stations ─────────────────────────────────────────────────────────────
def seat(p, d, h, floor, wide=0.24):
    """Armoured bucket seat; ``h`` = top of the cushion at station ``d``."""
    p.box(d - 0.27, d + 0.14, h - 0.09, h, -wide + 0.02, wide - 0.02, "seat")
    p.box(d - 0.2, d + 0.12, floor, h - 0.09, -0.16, 0.16, "metal")
    b = [(d + 0.13, h), (d + 0.24, h + 0.78), (d + 0.33, h + 0.78), (d + 0.23, h - 0.08)]
    p.loft([[(x, y, s) for x, y in b] for s in (-wide, wide)], "seat")
    p.box(d + 0.23, d + 0.31, h + 0.72, h + 0.97, -0.13, 0.13, "seat")
    for s in (1, -1):
        p.slab([(d - 0.18, h - 0.09, s * wide), (d - 0.12, h + 0.2, s * wide), (d + 0.15, h + 0.36, s * wide), (d + 0.22, h - 0.09, s * wide)], 0.03, "armour")
        p.slab([(d + 0.2, h + 0.2, s * wide), (d + 0.24, h + 0.76, s * wide), (d + 0.12, h + 0.7, s * (wide + 0.05)), (d + 0.08, h + 0.22, s * (wide + 0.05))], 0.03, "armour")
        x = s * 0.1                                                     # harness
        p.face([(d + 0.115, h + 0.02, x - 0.025), (d + 0.115, h + 0.02, x + 0.025), (d + 0.215, h + 0.72, x + 0.025), (d + 0.215, h + 0.72, x - 0.025)], (-1, 0.1, 0), "strap")


def stick(p, d, h, floor):
    """Centre cyclic."""
    p.rod([(d, floor, 0), (d + 0.05, floor + 0.2, 0), (d + 0.02, h - 0.1, 0)], 0.016, mat="metal")
    p.box(d - 0.02, d + 0.035, h - 0.11, h + 0.03, -0.022, 0.022, "grip")
    p.box(d - 0.035, d + 0.03, h + 0.03, h + 0.06, -0.035, 0.035, "grip")


def collective(p, d, h, floor, w):
    p.rod([(d + 0.3, floor + 0.1, w), (d, h - 0.02, w)], 0.018, mat="metal")
    p.box(d - 0.12, d + 0.02, h - 0.03, h + 0.03, w - 0.03, w + 0.03, "grip")


def pedals(p, d, floor):
    for s in (1, -1):
        p.slab([(d, floor + 0.05, s * 0.08), (d, floor + 0.05, s * 0.19), (d - 0.07, floor + 0.21, s * 0.19), (d - 0.07, floor + 0.21, s * 0.08)], 0.02, "metal")
        p.rod([(d - 0.02, floor + 0.12, s * 0.135), (d - 0.2, floor + 0.05, s * 0.135)], 0.012, n=4, mat="metal")


def panel(p, d, h0, h1, half, screens, lean=0.1, hood=0.22, depth=0.16):
    """Instrument panel facing aft at station ``d``, its glare shield, and screens (w0, w1, v0, v1,
    material) placed across it (v from the bottom, metres along the panel)."""
    hw = lambda h: half * (1.0 - 0.12 * (h - h0) / (h1 - h0))                                      # noqa: E731
    a = [(d, h0), (d - lean, h1), (d - lean - depth, h1), (d - depth, h0)]
    p.loft([[(x, y, s * hw(y)) for x, y in a] for s in (-1, 1)], "panel")
    p.loft([[(x, y, s) for x, y in ((d - lean + hood * 0.55, h1), (d - lean + hood * 0.5, h1 + 0.03), (d - lean - depth - 0.04, h1 + 0.05), (d - lean - depth - 0.04, h1))]
            for s in (-half * 0.98, half * 0.98)], "glare")
    up = norm((-lean, h1 - h0, 0))
    n = norm((h1 - h0, lean, 0))
    for w0, w1, v0, v1, m in screens:
        q = [add(add((d, h0, w), mul(up, v)), mul(n, 0.012)) for w, v in ((w0, v0), (w1, v0), (w1, v1), (w0, v1))]
        p.face(q, n, m)


def tub(p, stations, floors, d0, d1, half, sill):
    """Floor, side walls and bulkheads the crew sit in. ``floors``: (d, height) steps."""
    for (a, h), (b, _) in zip(floors, floors[1:]):
        p.face([(a, h, -half), (b, h, -half), (b, h, half), (a, h, half)], (0, 1, 0), "floor")
        for s in (1, -1):
            top = [(x, sill(x), s * (skin_w(stations, x, sill(x)) - 0.05)) for x in (a, b)]
            for f in flat([(a, h, s * half), (b, h, s * half), top[1], top[0]]):
                p.face(f, (0, 0.1, -s), "lining")
    for (_, h), (b, k) in zip(floors, floors[1:-1]):
        p.face([(b, h, -half), (b, h, half), (b, k, half), (b, k, -half)], (-1, 0, 0) if k > h else (1, 0, 0), "lining")
    for x, h, o in ((d0, floors[0][1], 1), (d1, floors[-2][1], -1)):
        t = sill(x)
        w = skin_w(stations, x, t) - 0.05
        p.face([(x, h, -half), (x, h, half), (x, t, w), (x, t, -w)], (o, 0, 0), "lining")


# ── assembly ──────────────────────────────────────────────────────────────────
def bone(name, parent, pivot=None, part=None, rotation=None):
    b = {"name": name, "pivot": P(*pivot) if pivot else [0, 0, 0]}
    if parent:
        b["parent"] = parent
    if rotation:
        b["rotation"] = rotation
    if part is not None:
        b["_part"] = part
    return b


def in_plane(v, n):
    k = dot(v, n)
    u = [a - k * b for a, b in zip(v, n)]
    s = math.sqrt(dot(u, u))
    return tuple(a / s for a in u) if s > 0.3 else None


def write(name, bones, painter, density=48.0, size=(1024, 1024), fine=None, solids=(), poses=None):
    """Lays out and paints the texture, then writes the mod's assets and the Blockbench project, or
    (PREVIEW=1, with POSE=name) a model for tools/preview/render.py."""
    import uv_atlas as ua
    preview = os.environ.get("PREVIEW") == "1"
    out_dir = os.path.join(HERE, 'out')
    os.makedirs(out_dir, exist_ok=True)
    tex_dir = out_dir if preview else os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle')
    geo_dir = out_dir if preview else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle')
    mats = {m for b in bones if "_part" in b for m in b["_part"].m.mats}
    painted = mats - set(solids)
    station, up = (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)
    fore = lambda n, p: in_plane(station, n)                                                       # noqa: E731
    atlas = ua.Atlas(*size, density=density, metric=metric, painted=painted, align=True, level_walls=True, fine=fine or {},
                     along={m: fore for m in painted}, shared={"hull": (station, up), "fin": (station, up)})
    for b in bones:
        if "_part" in b:
            atlas.add_mesh(b["name"], b["_part"].m)
    atlas.pack()
    tex = os.path.join(tex_dir, name + '.png')
    painter(atlas, tex, os.path.join(tex_dir, name + '_e.png'))
    out = []
    for b in bones:
        part = b.pop("_part", None)
        if part is not None and part.m.polys:
            b["poly_mesh"] = part.m.to_json()
        out.append(b)
    if preview and poses:
        for b in out:
            for key, turn in poses.get(os.environ.get("POSE", ""), {}).items():
                if b["name"] == key:
                    r = b.get("rotation", [0, 0, 0])
                    b["rotation"] = [x + y for x, y in zip(r, turn[:3])]
                    if len(turn) > 3:
                        b["matrix"] = _matrix(b["rotation"])
                        b["shift"] = [x * PX for x in turn[3:6]]
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry." + name, "texture_width": size[0], "texture_height": size[1],
                        "visible_bounds_width": 20, "visible_bounds_height": 8, "visible_bounds_offset": [0, 2.5, 0]},
        "bones": out}]}
    path = os.path.join(geo_dir, name + '.geo.json')
    with open(path, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    polys = [(len(b["poly_mesh"]["polys"]), b["name"]) for b in out if "poly_mesh" in b]
    print(f"{name}: {len(out)} bones, {sum(n for n, _ in polys)} polys; atlas {len(atlas.charts)} charts, {atlas.fill:.0%} full")
    if preview:
        print('  largest:', ', '.join(f"{b} {n}" for n, b in sorted(polys, reverse=True)[:10]))
        return
    import geo_bbmodel
    geo_bbmodel.geo_to_bbmodel(path, tex, os.path.join(HERE, name + '.bbmodel'))


def _matrix(euler):
    x, y, z = (math.radians(a * k) for a, k in zip(euler, (-1, 1, -1)))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    def m(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return m(m([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]), [[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
