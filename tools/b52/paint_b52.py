"""
Paints the B-52H texture from the UV atlas (tools/rah66/uv_atlas.py). Every texel is mapped back to
its place on the aircraft (metres: x = out to port, y = height, z = station aft of the nose), so
panel lines meet across parts.

The look is the clean, graphic one of Superb Warfare's own big aircraft: every facet a flat tone
that goes lighter toward the sky and darker toward the ground, plates in a few greys, thin dark
joints with small hatches, vents and fasteners, and a few strong accents (yellow warning outlines,
chromate-yellow flap bays, bright intake lips, dark leading edges). No noise and no gradients.
Joints run along the charts' own texel rows and columns, so they are straight.
"""
import bisect
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ('rah66', 'independence', 'zumwalt'):
    sys.path.insert(0, os.path.join(HERE, '..', d))
from paint import Grid, _hash  # noqa: E402
from paint_independence import text_bitmap  # noqa: E402
from uv_atlas import PAD, SOLID  # noqa: E402
import build_b52 as b  # noqa: E402


def rgb(*c):
    return np.array(c, float)


GREY = rgb(134, 138, 142)
GREEN = rgb(114, 122, 117)                       # the greener plates
DARK = rgb(74, 77, 80)
BLACK = rgb(27, 28, 30)
LINE = 0.66                                      # a joint
YELLOW = rgb(204, 160, 44)
RED = rgb(150, 44, 38)
CHROMATE = rgb(186, 164, 62)
WELL = rgb(190, 194, 190)

SOLID_RGBA = {"metal": (66, 69, 72, 255), "lens": (30, 52, 78, 255), "gunmetal": (44, 46, 49, 255), "strut": (196, 199, 198, 255),
              "duct": (150, 154, 157, 255), "tyre": (30, 30, 32, 255), "bomb": (80, 88, 62, 255), "yellow": (204, 160, 44, 255),
              "red": (206, 40, 34, 255), "green": (40, 178, 82, 255), "white": (204, 206, 204, 255), "frame": (58, 62, 64, 255),
              "glass": (70, 112, 136, 96), "hull": (118, 122, 126, 255), "wing": (118, 122, 126, 255), "fin": (118, 122, 126, 255),
              "stab": (118, 122, 126, 255), "nacelle": (118, 122, 126, 255), "fitting": (104, 109, 110, 255), "turret": (88, 93, 95, 255),
              "well": (170, 174, 170, 255), "tank": (118, 122, 126, 255), "missile": (150, 154, 156, 255), "radome": (62, 65, 68, 255),
              "fan": (60, 62, 66, 255), "flap": (104, 109, 110, 255), "spoiler": (92, 96, 98, 255), "flapbay": (186, 164, 62, 255),
              "panel": (40, 43, 45, 255), "lining": (84, 90, 84, 255), "seat": (60, 66, 52, 255), "trim": (52, 55, 56, 255)}


# ── texel helpers ─────────────────────────────────────────────────────────────
def light(n):
    """Flat shade of a facet by where it looks, in steps."""
    y = float(n[1])
    for lim, k in ((0.9, 1.04), (0.55, 1.06), (0.12, 1.12), (-0.12, 1.14), (-0.5, 1.02), (-0.88, 0.88)):
        if y > lim:
            return k
    return 0.78


def flat(g, c):
    return np.broadcast_to(c * light(g.n), g.P.shape).copy()


def rnd(*k):
    k = [int(round(v)) for v in k] + [0, 0, 0]
    return float(_hash(np.int64(k[0]), np.int64(k[1]), np.int64(k[2]), 7))


def inside(g):
    m = np.zeros(g.s.shape, bool)
    for poly in g.chart.polys2d:
        c = np.zeros(g.s.shape, bool)
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            if ay == by:
                continue
            c ^= ((ay > g.t) != (by > g.t)) & (g.s < (bx - ax) * (g.t - ay) / (by - ay) + ax)
        m |= c
    return m


def edges(g, rows):
    """Texel rows (or columns) just inside the chart's edges that run along its grid: (index, first, last)."""
    c, out, seen = g.chart, [], {}
    for poly in c.polys2d:
        for p, q in zip(poly, poly[1:] + poly[:1]):
            k = (min(p, q), max(p, q))
            seen[k] = seen.get(k, 0) + 1
    cs, ct = float(np.mean([p[0] for poly in c.polys2d for p in poly])), float(np.mean([p[1] for poly in c.polys2d for p in poly]))
    for (p, q), k in seen.items():
        if k != 1:
            continue
        i, j = (1, 0) if rows else (0, 1)
        if abs(p[i] - q[i]) * g.D > 0.6 or abs(p[j] - q[j]) < 0.3:
            continue
        lo, mid = (c.tmin, ct) if rows else (c.smin, cs)
        v = ((p[i] + q[i]) / 2 - lo) * g.D           # the texel the edge itself runs through
        x = (int(np.floor(v + 0.05)) if mid > p[i] else int(np.ceil(v - 0.05)) - 1) + PAD
        o = c.smin if rows else c.tmin
        a, z = sorted((int(round((v[j] - o) * g.D)) + PAD) for v in (p, q))
        out.append((x, a, z, mid > p[i]))
    return out


def fold_lines(g, col, k=LINE, only_low=False, forward=False):
    """Darkens the texel row along a chart's folds; ``forward``: only along the one ahead of it."""
    rows = edges(g, True)
    if forward and rows:
        ahead = lambda e: float((g.z - 0.65 * np.abs(g.x))[min(max(e[0], 0), g.chart.h - 1), g.chart.w // 2])
        first = min(rows, key=ahead)
        rows = [e for e in rows if abs(e[0] - first[0]) <= 1]
    for r, a, z, low in rows:
        if 0 <= r < g.chart.h and (low or not only_low):
            col[r, max(0, a):z] *= k


def frame(g, col, u0, v0, u1, v1, k=0.6, fill=None, colour=None):
    """Outline of a texel rectangle (inclusive), optionally filled."""
    if u1 - u0 < 2 or v1 - v0 < 2:
        return
    h, w = g.s.shape
    u0, v0, u1, v1 = max(0, u0), max(0, v0), min(w - 1, u1), min(h - 1, v1)
    if fill is not None:
        col[v0:v1 + 1, u0:u1 + 1] *= fill
    for sl in ((v0, slice(u0, u1 + 1)), (v1, slice(u0, u1 + 1)), (slice(v0, v1 + 1), u0), (slice(v0, v1 + 1), u1)):
        if colour is None:
            col[sl] = col[sl] * k
        else:
            col[sl] = colour


def fits(ins, u0, v0, u1, v1):
    h, w = ins.shape
    return u0 >= 0 and v0 >= 0 and u1 < w and v1 < h and ins[v0, u0] and ins[v1, u1] and ins[v0, u1] and ins[v1, u0]


def fittings(g, col, ins, u0, v0, u1, v1, seed):
    """Something small on a plate, or nothing: a hatch, a pair of latches, a vent."""
    r = rnd(seed, 11)
    du, dv = u1 - u0, v1 - v0
    if du < 14 or dv < 10:
        return
    cu, cv = int(u0 + du * (0.25 + 0.5 * rnd(seed, 1))), int(v0 + dv * (0.35 + 0.3 * rnd(seed, 2)))
    if r < 0.30:                                  # access hatch with its latches
        a, c = int(min(du * 0.3, 5 + 7 * rnd(seed, 3))), int(min(dv * 0.32, 4 + 4 * rnd(seed, 4)))
        if fits(ins, cu - a, cv - c, cu + a, cv + c):
            frame(g, col, cu - a, cv - c, cu + a, cv + c, 0.64, fill=0.93 if rnd(seed, 5) < 0.5 else 1.06)
            for x in (cu - a + 2, cu + a - 2):
                col[cv, x] *= 0.62
    elif r < 0.40:                                # vent slots
        for i in range(-2, 3):
            if fits(ins, cu + i * 3, cv - 2, cu + i * 3 + 1, cv + 2):
                col[cv - 2:cv + 3, cu + i * 3] *= 0.42
    elif r < 0.52:                                # round filler cap
        q = np.hypot(g.ix - cu, g.iy - cv)
        if fits(ins, cu - 4, cv - 4, cu + 4, cv + 4):
            col[(q < 3.6) & (q > 2.4)] *= 0.62
            col[q < 0.8] *= 0.55
    elif r < 0.62:                                # doubler strip
        if fits(ins, u0 + 3, cv - 1, u1 - 3, cv + 1):
            col[cv - 1:cv + 2, u0 + 3:u1 - 2] *= 1.09
            col[cv + 1, u0 + 3:u1 - 2] *= 0.82


def plates(g, col, cuts, seed, lift=(0.95, 1.05), alt=GREEN, share=0.2, fit=True, k=LINE, names=None):
    """Splits a chart at texel columns into plates of slightly different tone with joints between."""
    ins = inside(g)
    rows = np.where(ins.any(1))[0]
    if not len(rows):
        return
    cuts = [0] + sorted(c for c in cuts if 0 < c < g.chart.w - 1) + [g.chart.w - 1]
    for i, (u0, u1) in enumerate(zip(cuts, cuts[1:])):
        j = names[i] if names else i
        r = rnd(seed, j, 3)
        if r < share:
            col[:, u0:u1] = alt * light(g.n)
        else:
            col[:, u0:u1] *= lift[0] + (lift[1] - lift[0]) * rnd(seed, j, 4)
    for u in cuts[1:-1]:
        col[:, u] *= k
    if fit:
        for i, (u0, u1) in enumerate(zip(cuts, cuts[1:])):
            c = ins[:, min(ins.shape[1] - 1, (u0 + u1) // 2)]
            rr = np.where(c)[0]
            if len(rr) > 8:
                fittings(g, col, ins, u0 + 1, rr[0] + 1, u1 - 1, rr[-1] - 1, seed * 31 + (names[i] if names else i))


def station(g):
    """Chart position (along u) of station z, for charts whose rows run fore and aft: u = a z + b."""
    a = 1 / float(np.asarray(g.chart.eu)[2])
    return a, float(g.s.flat[0] - a * g.z.flat[0])


def column(g, z):
    a, o = station(g)
    # the first whole texel aft of it, so a frame where two charts meet is as wide as any other
    v = (a * z + o - g.chart.smin) * g.D
    return int(np.ceil(v - 1e-3) if a > 0 else np.floor(v + 1e-3) - 1) + PAD


def facet_seed(g):
    n = np.asarray(g.n, float)
    return int(round(np.arctan2(n[1], n[0]) * 40)) + 500


# ── fuselage ──────────────────────────────────────────────────────────────────
FRAMES = [1.7, 4.3, 6.2, 8.0, 9.8, 12.3, 14.8, 17.0, 19.1, 21.2, 23.4, 25.2, 27.7, 30.2, 32.4, 34.2, 36.0, 38.0, 40.0, 42.0, 44.0, 45.5]


def height(g):
    """Where a facet sits on the section, belly -1 to spine +1."""
    _, lo, hi, _ = b.ring_at(min(46.99, max(0.01, float(g.z.mean()))))
    return (float(g.y.mean()) - (lo + hi) / 2) / ((hi - lo) / 2)


def hull(g):
    n = np.asarray(g.n, float)
    zs = g.z[inside(g)] if inside(g).any() else g.z      # without the chart's margin
    z0, z1 = float(zs.min()), float(zs.max())
    col = flat(g, GREY)
    if g.chart.bone == "deck_skin":                # one tone, so its small facets don't show as patches
        return np.broadcast_to(GREY * 1.06, g.P.shape).copy()
    if abs(np.asarray(g.chart.eu)[2]) > 0.5:
        # the frames run right round, and a plate keeps its tone where the skin changes chart inside it
        c0, c1 = sorted((column(g, z0), column(g, z1)))
        inner = [z for z in FRAMES if z0 + 0.15 < z < z1 - 0.15]
        a, _ = station(g)
        ids = sorted({bisect.bisect_right(FRAMES, z + 0.01) for z in [z0] + inner})
        band = min(range(len(b.FOLDS) - 1), key=lambda k: abs((b.FOLDS[k] + b.FOLDS[k + 1]) / 2 - height(g)))
        busy = z1 < 4.4 or (z0 < 7 < z1 and n[1] > 0.85) or (z0 > 35.9 and z1 < 40.1 and abs(n[0]) > 0.9)
        plates(g, col, [column(g, z) for z in inner], (band + 1) * 17 + (100 if n[0] >= 0 and n[1] < 0.95 else 0), share=0.08, lift=(0.96, 1.04),
               names=ids if a > 0 else ids[::-1], fit=not busy)
        for z, c in ((z0, c0 if a > 0 else c1), (z1, None)):      # a frame on the chart's own forward edge
            if c is not None and any(abs(z - q) < 0.02 for q in FRAMES):
                col[:, min(max(c if a > 0 else c - 1, 0), g.chart.w - 1)] *= LINE
        if n[1] < -0.5:                            # a darker keel aft of the wells
            col *= 0.96
        fold_lines(g, col, 0.74, True)
        if z1 - z0 > 20 and abs(n[0]) > 0.98:
            side_marks(g, col, n)
    if n[1] > 0.85 and z0 < 7 < z1:                # refuelling door with its guide lines
        w, t = np.abs(g.x), 1 / g.D
        z = (np.floor(g.z * g.D) + 0.5) / g.D
        door = (w < 0.42) & (z > 6.6) & (z < 7.5)
        col[door] = rgb(206, 208, 206)
        col[door & (w < 0.42 - t) & (z > 6.6 + t) & (z < 7.5 - t)] = GREEN * light(n)
    return col


def side_marks(g, col, n):
    """Crew hatch outline, low-visibility star, formation light strips, red turbine line."""
    ins = inside(g)

    def rows(h0, h1):
        kk = abs(float(np.asarray(g.chart.ev)[1]))
        o = float(g.y.flat[0] - g.t.flat[0] * kk)
        r = [int(round(((h - o) / kk - g.chart.tmin) * g.D)) + PAD for h in (h0, h1)]
        return min(r), max(r)
    u = sorted((column(g, 6.65), column(g, 7.55)))
    v = rows(2.55, 3.3)
    if fits(ins, u[0], v[0], u[1], v[1]):          # the side hatch, outlined for the rescue crew
        frame(g, col, u[0], v[0], u[1], v[1], fill=1.05, colour=YELLOW)
        frame(g, col, u[0] + 2, v[0] + 2, u[1] - 2, v[1] - 2, 0.62)
        c = (u[0] + u[1]) // 2
        col[v[0] + 4:v[0] + 6, c - 2:c + 3] = BLACK
    for z0, z1 in ((8.3, 9.5), (33.0, 34.0)):      # formation lights
        a = sorted((column(g, z0), column(g, z1)))
        r = rows(3.3, 3.42)
        if fits(ins, a[0], r[0], a[1], r[1]):
            col[r[0]:r[1] + 1, a[0]:a[1] + 1] = rgb(168, 178, 130)
            frame(g, col, a[0] - 1, r[0] - 1, a[1] + 1, r[1] + 1, 0.6)
    star(g, col, 36.9, 3.55, 0.5)


def star(g, col, d, h, r):
    """Low-visibility star and bars."""
    c = column(g, d)
    kk = abs(float(np.asarray(g.chart.ev)[1]))
    o = float(g.y.flat[0] - g.t.flat[0] * kk)
    cv = int(round(((h - o) / kk - g.chart.tmin) * g.D)) + PAD
    u, v = (g.ix - c) / g.D, (g.iy - cv) / g.D * (1 if np.asarray(g.chart.ev)[1] > 0 else -1)
    k = 2 * np.pi / 5
    x = np.abs((np.arctan2(u, v) + k / 2) % k - k / 2)
    q = r * 0.382
    bx, by = q * np.cos(k / 2), q * np.sin(k / 2)
    edge = -r * by / np.where(np.abs(np.cos(x) * by - np.sin(x) * (bx - r)) < 1e-6, 1e-6, -(np.cos(x) * by - np.sin(x) * (bx - r)))
    rr = np.hypot(u, v)
    m = rr < np.abs(edge)
    bar = (np.abs(v) < r * 0.26) & (np.abs(u) > r * 1.12) & (np.abs(u) < r * 2.1)
    ring = (rr < r * 1.12) & ~m
    tone = BLACK * 1.9
    col[ring | (bar & (np.abs(v) > r * 0.12)) | (bar & (np.abs(u) > r * 1.95))] = tone


# ── wings and tail ────────────────────────────────────────────────────────────
RIB = 44 / b.TEXELS_PER_M                        # a whole number of texels


def spanwise(g, axis):
    """Columns of the ribs, at the same places on every facet of a surface."""
    q = (np.abs(g.x) * axis[0] + g.y * axis[1] + g.z * axis[2]) / np.linalg.norm(axis)
    m = q[q.shape[0] // 2]                         # texel centres
    return [int(np.argmin(np.abs(m - v - 0.5 / g.D))) for v in np.arange(np.ceil(m.min() / RIB) * RIB, m.max(), RIB)]


def middle(g, frac):
    """The middle of the chordwise strip a chart lies in, whichever half of the strip it covers."""
    f = [frac(float(w), float(z)) for w, z in zip(np.abs(g.x)[inside(g)], g.z[inside(g)])]
    return (min(f) + max(f)) / 2


def stab_frac(w, d):
    k = (w - 0.7) / 7.23
    d0, d1 = b.lerp(38.4, 44.2, k), b.lerp(46.1, 46.75, k)
    return (d - d0) / (d1 - d0)


def wing(g):
    n = np.asarray(g.n, float)
    w = float(np.abs(g.x).mean())
    zc = middle(g, b.wing_frac)
    if n[1] > 0:
        base = DARK * 1.05 if zc < 0.07 else GREY * 1.02 if zc < 0.24 else GREY if zc < 0.49 else GREY * 0.97 if zc < 0.68 else GREEN
    else:
        base = DARK * 1.05 if zc < 0.08 else GREY if zc < 0.58 else GREEN
    col = flat(g, base)
    if g.chart.w < 24:
        return col
    leading = zc < 0.07
    plates(g, col, spanwise(g, (1.0, 0.0, 0.65)), int(zc * 90) + int(w) * 7 + (300 if n[1] < 0 else 0),
           lift=(0.97, 1.03), share=0.0 if leading else 0.03, fit=not leading)
    if zc > 0.02:
        fold_lines(g, col, 0.62, forward=True)
    if n[1] < 0 and 0.4 < zc:                      # soot behind the engines, in two flat steps
        for pw, _, _ in b.PODS:
            for c in (-b.SPREAD, b.SPREAD):
                q = np.abs(np.abs(g.x) - pw - c)
                col[q < 0.5] *= 0.86
                col[q < 0.26] *= 0.86
    return col


def stab(g):
    w = float(np.abs(g.x).mean())
    zc = middle(g, stab_frac)
    col = flat(g, DARK * 1.05 if zc < 0.12 else GREY if zc < 0.5 else GREY * 0.96 if zc < 0.8 else GREEN)
    if g.chart.w > 24:
        plates(g, col, spanwise(g, (1.0, 0.0, 0.45)), int(zc * 50) + 900, share=0.1, fit=zc > 0.12)
        if zc > 0.03:
            fold_lines(g, col, 0.62, forward=True)
    return col


def fin(g):
    n = np.asarray(g.n, float)
    if float(g.y.mean()) > b.FIN_BAND:             # squadron band on the tip
        col = flat(g, YELLOW)
        v = np.abs(g.y - b.FIN_BAND) * g.D
        col[v < 2.0] = BLACK
        return col
    if float(g.z.max()) < b.fin_x(6.35, 0.03) and float(g.y.max()) < 6.4:      # the fillet ahead of it
        return flat(g, GREY * 1.03)
    t = float(g.z.mean() - b.fin_x(float(g.y.mean()), 0)) / (b.fin_x(float(g.y.mean()), 1) - b.fin_x(float(g.y.mean()), 0))
    col = flat(g, DARK * 1.05 if t < 0.05 else GREY * 1.03 if t < 0.25 else GREEN if t > 0.85 else GREY)
    if g.chart.w < 10 or n[2] < -0.25 or abs(n[0]) < 0.6:
        return col
    rows = [int(np.argmin(np.abs(g.y[:, 0] - v))) for v in (6.4, 7.9, 9.3, 10.5) if g.y.min() < v < g.y.max()]
    for i, r in enumerate(sorted(rows)):
        if 1 < r < g.chart.h - 2:
            col[r] *= LINE
    for z in (38.6, 40.4, 42.2, 44.0):
        c = column(g, z)
        if 0 < c < g.chart.w:
            col[:, c] *= 0.78
    if 0.3 < t < 0.85:
        letters(g, col, n, (("LA", 43.55, 9.2, 1.0), ("60 031", 43.3, 8.3, 0.5)))
    return col


def letters(g, col, n, items):
    """Text stamped on the texel grid, level with the ground."""
    fwd = 1 if n[0] > 0 else -1
    a, _ = station(g)
    up = np.asarray(g.chart.ev)[1] > 0
    for text, d, h, size in items:
        bm = text_bitmap(text, int(round(size * g.D)))
        rows, cols = bm.shape
        cu = column(g, d)
        cv = int(np.argmin(np.abs(g.y[:, 0] - h)))
        cc = (g.ix - cu) * (1 if a > 0 else -1) * fwd + cols // 2
        rr = (cv - g.iy if up else g.iy - cv) + rows // 2
        ok = (cc >= 0) & (cc < cols) & (rr >= 0) & (rr < rows)
        m = np.zeros(ok.shape, bool)
        m[ok] = bm[rr[ok], cc[ok]]
        col[m] = BLACK * 1.15


def flap(g):
    col = flat(g, GREEN * 0.98)
    if g.chart.w > 24:
        plates(g, col, spanwise(g, (1.0, 0.0, 0.65)), 77 + facet_seed(g), share=0.0, fit=False)
        fold_lines(g, col, 0.7)
    return col


def spoiler(g):
    col = flat(g, DARK * 1.12)
    if g.chart.w > 24:
        ins = np.where(inside(g)[g.chart.h // 2])[0]
        col[:, [ins[0], ins[-1]]] *= 0.66
        fold_lines(g, col, 0.66, forward=True)
    return col


def flapbay(g):
    n = np.asarray(g.n, float)
    if abs(n[0]) > 0.7:                            # ribs with their lightening holes
        col = flat(g, CHROMATE * 1.35)
        return np.broadcast_to(CHROMATE * 1.12, g.P.shape).copy()
    col = np.broadcast_to(CHROMATE * 0.94, g.P.shape).copy()
    for u in range(2, g.chart.w, 9):
        col[:, u] *= 0.7
    for v in range(3, g.chart.h, 11):
        col[v] *= 0.6
        if v + 1 < g.chart.h:
            col[v + 1] *= 1.12
    return col


# ── engines and stores ────────────────────────────────────────────────────────
def nacelle(g):
    pod = min(b.PODS, key=lambda p: abs(abs(float(g.x.mean())) - p[0]))
    if abs(float(g.n[2])) > 0.9:                   # the fan's ring nozzle
        return flat(g, rgb(40, 41, 43))
    x0, x1 = float(g.z.min()) - pod[1], float(g.z.max()) - pod[1]
    xm = (x0 + x1) / 2
    if xm < 0.12:                                  # polished intake lip
        return flat(g, rgb(186, 190, 193))
    if xm < 0.6:
        col = flat(g, GREY * 1.02)
        fold_lines(g, col, 0.8, True)
        return col
    seed = int(pod[0]) * 13 + facet_seed(g)
    if xm < 1.2:                                   # blow-in doors round the front cowl
        col = flat(g, GREY)
        u = sorted((column(g, pod[1] + 0.72), column(g, pod[1] + 1.22)))
        frame(g, col, u[0], 5, u[1], g.chart.h - 6, 0.58, fill=0.72)
        return col
    if xm < 2.7:
        col = flat(g, GREY * 0.98)
        c = column(g, pod[1] + 1.62)
        col[:, c:c + 2] = RED                      # turbine warning line
        plates(g, col, [column(g, pod[1] + 2.2)], seed, share=0.15)
        fold_lines(g, col, 0.7, True)
        return col
    metal = rgb(118, 110, 98) if xm < 4 else rgb(84, 79, 73)
    col = flat(g, metal)
    for v, k in ((3.2, 0.72), (3.75, 0.72), (4.75, 0.75)):
        if x0 < v < x1:
            col[:, column(g, pod[1] + v)] *= k
    fold_lines(g, col, 0.84, True)
    return col


def fan(g):
    d, h, w = min(b.engines(), key=lambda p: abs(p[2] - float(g.x.mean())) + abs(p[1] - float(g.y.mean())))
    r, th = np.hypot(g.x - w, g.y - h), np.arctan2(g.y - h, g.x - w)
    k = (np.floor(th / (2 * np.pi) * 36 + r * 1.2) % 2 == 0)
    col = np.where(k[..., None], rgb(104, 108, 112), rgb(34, 36, 39))
    col[r > 0.56] = rgb(60, 63, 66)
    return col.astype(float)


def tank(g):
    x0, x1 = float(g.z.min()), float(g.z.max())
    if x1 < 25.5:
        return flat(g, DARK)
    col = flat(g, GREY)
    if abs(np.asarray(g.chart.eu)[2]) > 0.5:
        for v in (26.9, 28.6):
            if x0 < v < x1:
                col[:, column(g, v)] *= LINE
        fold_lines(g, col, 0.8, True)
    return col


def missile(g):
    d0 = min(b.MISSILE_D, key=lambda v: abs(v + 3 - float(g.z.mean())))
    x0, x1 = float(g.z.min()) - d0, float(g.z.max()) - d0
    if x1 < 1.05 and x0 < 0.5:
        return flat(g, rgb(70, 74, 78))
    col = flat(g, rgb(150, 154, 157))
    if abs(np.asarray(g.chart.eu)[2]) > 0.5 and x1 - x0 > 2 and g.n[1] > -0.95:      # the folded wings are plain
        for v in (1.6, 2.6, 4.0):
            col[:, column(g, d0 + v)] *= 0.7
        c = sorted((column(g, d0 + 1.75), column(g, d0 + 1.9)))
        col[:, c[0]:c[1] + 1] = YELLOW
        c = sorted((column(g, d0 + 4.7), column(g, d0 + 4.8)))
        col[:, c[0]:c[1] + 1] = rgb(120, 78, 48)
    return col


# ── fittings, wells, turrets ──────────────────────────────────────────────────
def fitting(g):
    """Pylons, struts and fairings: the skin's grey, with joints only along the texel grid."""
    col = flat(g, GREY * 0.97)
    if g.chart.w > 60 and abs(np.asarray(g.chart.eu)[2]) > 0.5:
        for x in range(30, g.chart.w - 12, 44):
            col[:, x] *= 0.76
        fold_lines(g, col, 0.84, True)
    return col


def radome(g):
    return flat(g, rgb(64, 67, 71))


def turret(g):
    return flat(g, rgb(92, 97, 100))


def well(g):
    n = np.asarray(g.n, float)
    k = 0.62 if n[1] < -0.6 else 0.8 if abs(n[1]) < 0.6 else 1.0
    col = np.broadcast_to(WELL * k, g.P.shape).copy()
    for u in range(4, g.chart.w, 9):
        col[:, u] *= 0.72
        if u + 1 < g.chart.w:
            col[:, u + 1] *= 1.08
    if g.chart.h > 14:
        for v in (g.chart.h // 3, 2 * g.chart.h // 3):
            col[v] *= 0.76
    return col


def tyre(g):
    if abs(g.n[0]) < 0.35:
        col = np.broadcast_to(rgb(34, 34, 36), g.P.shape).copy()
        if abs(np.asarray(g.chart.eu)[0]) > 0.5:
            col[:, ::3] *= 0.62
        else:
            col[::3] *= 0.62
        return col
    if abs(g.n[0]) < 0.95:
        return np.broadcast_to(rgb(44, 44, 46), g.P.shape).copy()
    r = np.hypot(g.y - (g.y.min() + g.y.max()) / 2, g.z - (g.z.min() + g.z.max()) / 2)
    q = r / ((g.y.max() - g.y.min()) / 2 - PAD / g.D)
    col = np.broadcast_to(rgb(40, 40, 42), g.P.shape).copy()
    col[q < 0.62] = (176, 180, 181)
    th = np.arctan2(g.y - g.y.mean(), g.z - g.z.mean())
    col[(q < 0.5) & (q > 0.28) & (np.floor(th / (2 * np.pi) * 16) % 2 == 0)] = (74, 77, 79)
    col[q < 0.16] = (70, 72, 74)
    return col


# ── flight deck ───────────────────────────────────────────────────────────────
def panel(g):
    """Two columns of green engine tapes in the middle, glowing displays and dials for each pilot."""
    col = np.broadcast_to(rgb(44, 47, 49), g.P.shape).copy()
    H, W = g.chart.h, g.chart.w
    D = g.D
    mid = W // 2

    def screen(cx, cy, w, h, seed, c=(92, 226, 96)):
        w, h = int(w * D / 2), int(h * D / 2)
        col[cy - h - 1:cy + h + 2, cx - w - 1:cx + w + 2] = (24, 25, 26)
        col[cy - h:cy + h + 1, cx - w:cx + w + 1] = (10, 34, 20)
        for i in range(-h + 1, h, 2):
            if rnd(seed, i) < 0.75:
                a = int(-w + 1 + rnd(seed, i, 1) * w)
                col[cy + i, cx + a:cx + a + 2 + int(rnd(seed, i, 2) * w)] = c

    def dial(cx, cy, r, c):
        q = np.hypot(g.ix - cx, g.iy - cy)
        col[q < r + 0.8] = (92, 96, 98)
        col[q < r - 0.2] = (14, 15, 16)
        col[(np.abs(g.ix - cx - (g.iy - cy) * 0.6) < 0.7) & (q < r - 1) & (g.iy >= cy)] = c
    for s in (-1, 1):
        cx = mid + int(s * 0.62 * D)
        screen(cx, H // 2 + 3, 0.26, 0.24, 5 + s)
        for i, x in enumerate((-0.27, 0.27)):
            for j, y in enumerate((-0.14, 0.10)):
                dial(cx + int(x * D), H // 2 + int(y * D), 3.4, (230, 226, 210) if (i + j) % 2 else (240, 150, 60))
    for i in range(8):                             # one row of dials per engine
        for j in range(4):
            dial(mid + int((-0.245 + 0.07 * i) * D), 6 + j * int((H - 10) / 4) + 1, 1.7, (226, 224, 210) if j != 1 else (120, 230, 120))
    return col


def lining(g):
    n = np.asarray(g.n, float)
    if n[1] > 0.9:
        col = np.broadcast_to(rgb(70, 73, 74), g.P.shape).copy()
        col[(g.ix % 5 == 0) | (g.iy % 5 == 0)] *= 0.86
        return col
    col = np.broadcast_to(rgb(98, 106, 98) * (0.9 if n[1] < -0.3 else 1.0), g.P.shape).copy()
    if g.chart.w > 30 and g.chart.h > 20 and abs(n[2]) > 0.9:     # rear bulkhead: racks of boxes and breakers
        for u in range(4, g.chart.w - 12, 13):
            for v in range(4, g.chart.h - 10, 10):
                c = [(60, 64, 66), (82, 74, 62), (46, 49, 51)][int(rnd(u, v) * 3)]
                col[v:v + 8, u:u + 11] = c
                for i in range(2, 10, 2):
                    col[v + 2 + int(rnd(u, v, i) * 4), u + i] = [(96, 226, 100), (240, 170, 60), (200, 202, 200), (220, 60, 48)][int(rnd(i, v, u) * 4)]
    elif g.chart.w > 24 and g.chart.h > 12 and abs(n[0]) > 0.7:   # side consoles
        for u in range(5, g.chart.w - 12, 14):
            col[3:12, u:u + 10] = (54, 58, 60)
            col[6, u + 2:u + 8:2] = (214, 212, 200)
            col[9, u + 3:u + 8:2] = (240, 160, 60)
    return col


def seat(g):
    n = np.asarray(g.n, float)
    col = np.broadcast_to(rgb(68, 76, 58) * light(n), g.P.shape).copy()
    if g.chart.w > 8 and g.chart.h > 8 and (n[1] > 0.7 or abs(n[2]) > 0.7):
        c = g.chart.w // 2
        for o in (-3, 3):
            col[:, max(0, c + o)] = (150, 140, 104)
        col[(g.iy % 6) == 0] *= 0.8
    return col


def trim(g):
    n = np.asarray(g.n, float)
    col = np.broadcast_to(rgb(56, 60, 61) * light(n), g.P.shape).copy()
    if n[1] > 0.7 and g.chart.w > 10 and 0.1 < np.ptp(g.x) < 0.7 and np.ptp(g.z) > 0.6:       # centre stand
        for v in range(3, g.chart.h - 3, 3):
            for u in range(3, g.chart.w - 3, 3):
                col[v, u] = [(214, 212, 200), (240, 160, 60), (96, 226, 100), (30, 31, 32)][int(rnd(u, v, 9) * 4)]
    return col


SHADERS = {"hull": hull, "well": well, "fitting": fitting, "fin": fin, "stab": stab, "wing": wing, "flap": flap, "spoiler": spoiler,
           "flapbay": flapbay, "nacelle": nacelle, "turret": turret, "fan": fan, "tank": tank, "missile": missile, "radome": radome,
           "tyre": tyre, "panel": panel, "lining": lining, "seat": seat, "trim": trim}


def paint(atlas, out_path):
    img = np.zeros((atlas.H, atlas.W, 4), float)
    img[..., :3] = GREY
    img[..., 3] = 255
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (118, 122, 126, 255))
            continue
        g = Grid(c, c.D)
        img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = SHADERS[c.mat](g)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_path)
