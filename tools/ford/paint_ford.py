"""
Paints the Ford carrier's texture from the UV atlas (tools/rah66/uv_atlas.py, shared with the
other vehicles).

Every texel of a painted chart is mapped back to its 3D position on the ship (metres: x = distance
to port of the centreline, y = height above the waterline, z = station d, aft of the bow edge) and
the finish is computed there, so deck markings run straight across charts.

Markings are measured off the straight-down photos (seaforces.org 030, 070 and 143), colours off
the profile and stern photos (141, 066): haze grey with rust runs, black boot-top, dark worn
non-skid with white and yellow landing lines, bare steel catapult tracks.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from paint import Grid, _hash, vnoise  # noqa: E402
from uv_atlas import SOLID  # noqa: E402
import ford_hull as H  # noqa: E402
import ford_topside as T  # noqa: E402

HAZE = np.array([143, 149, 153], float)
LIGHT = np.array([164, 169, 171], float)
NONSKID = np.array([74, 75, 76], float)
BLACK = np.array([31, 32, 34], float)
RED = np.array([118, 38, 34], float)
WHITE = np.array([222, 222, 216], float)
YELLOW = np.array([214, 158, 44], float)
ORANGE = np.array([198, 128, 62], float)
STEEL = np.array([128, 130, 130], float)
CREAM = np.array([186, 178, 156], float)
DARK = np.array([26, 28, 31], float)
RUST = np.array([124, 78, 50], float)
GLASS = np.array([30, 42, 50], float)
SUN = np.array([0.42, 0.80, -0.43]) / np.linalg.norm([0.42, 0.80, -0.43])
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

SOLID_RGBA = {"rubber": (34, 35, 37), "yellow": (206, 152, 44), "tractor": (212, 158, 40), "white": (222, 223, 219), "radome": (186, 191, 193), "foul": (106, 36, 32),
              "steel": (74, 76, 79), "metal": (118, 123, 127), "bronze": (150, 116, 62), "cable": (44, 44, 46), "gunmetal": (112, 117, 121),
              "deck": (66, 68, 71), "mast": (134, 140, 144), "pit": (48, 49, 51), "under": (112, 38, 34), "gun": (150, 156, 160), "glass": (30, 42, 50)}


# ── tools ─────────────────────────────────────────────────────────────────────────
def grain(g, seed, k=0.02):
    q = np.round(g.P * g.D).astype(np.int64)
    return 1 + k * (_hash(q[..., 0], q[..., 1], q[..., 2], seed) - 0.5) * 2


def lines(field, step, offset=0.0):
    k = np.floor((field - offset) / step)
    m = np.zeros(k.shape, bool)
    m[:-1, :] |= k[:-1, :] != k[1:, :]
    m[:, :-1] |= k[:, :-1] != k[:, 1:]
    return m


def box(a, b, a0, a1, b0, b1):
    return (a >= a0) & (a < a1) & (b >= b0) & (b < b1)


def frame(a, b, a0, a1, b0, b1, t):
    return box(a, b, a0, a1, b0, b1) & ~box(a, b, a0 + t, a1 - t, b0 + t, b1 - t)


def seg(d, w, a, b, half):
    """Texels within ``half`` of the straight line a-b, cut square at its ends; also the run along it."""
    ux, uy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    u = (d - a[0]) * ux + (w - a[1]) * uy
    v = (w - a[1]) * ux - (d - a[0]) * uy
    return (np.abs(v) < half) & (u >= 0) & (u <= n), u, v


_FONTS = {}


def text(u, v, s, height, outline=0.0):
    """Lettering in a plane: u to the right, v up from the middle of the text, in metres."""
    key = (s, outline > 0)
    if key not in _FONTS:
        px = 160
        f = ImageFont.truetype(FONT, px)
        l, t, r, b = f.getbbox(s)
        im = Image.new("L", (r - l + 4, b - t + 4), 0)
        ImageDraw.Draw(im).text((2 - l, 2 - t), s, font=f, fill=255)
        _FONTS[key] = np.asarray(im) > 127
    bmp = _FONTS[key]
    k = bmp.shape[0] / height
    row, col = np.floor((height / 2 - v) * k).astype(int), np.floor(u * k + bmp.shape[1] / 2).astype(int)
    ok = (row >= 0) & (row < bmp.shape[0]) & (col >= 0) & (col < bmp.shape[1])
    out = np.zeros(u.shape, bool)
    out[ok] = bmp[row[ok], col[ok]]
    return out


def digit78(u, v, height, t):
    """The angular block '78' of US carriers: strokes ``t`` wide, cut corners."""
    wd, gap = height * 0.46, height * 0.16
    out = np.zeros(u.shape, bool)
    y = v + height / 2
    x7 = u + gap / 2 + wd
    out |= box(x7, y, 0, wd, height - t, height)
    slope = (wd - t) / (height - t) * 0.55
    lean = x7 - (wd - t) + (height - t - y) * slope
    out |= (lean >= 0) & (lean < t * 1.05) & (y >= 0) & (y < height)
    x8 = u - gap / 2
    for y0, y1 in ((0, height / 2 + t / 2), (height / 2 - t / 2, height)):
        c = t * 0.9

        def cut(k):
            a, b = np.minimum(x8 - k, wd - k - x8), np.minimum(y - y0 - k, y1 - k - y)
            return (a >= 0) & (b >= 0) & (a + b >= max(0.0, c - k * 0.6))
        out |= cut(0) & ~cut(t)
    return out


def steel(g, base=HAZE, plate=(6.0, 3.0), rust=1.0, blotch=1.0):
    """Painted plate: a faint tone per plate, thin seams, soft weathering, rust runs down walls."""
    n = np.asarray(g.n, float)
    wall = abs(n[1]) < 0.85
    u, v = g.s, (g.y if wall else g.x)
    tone = 0.965 + 0.075 * float(n @ SUN)
    iu, iv = np.floor(u / plate[0]).astype(np.int64), np.floor(v / plate[1]).astype(np.int64)
    tone = tone + 0.018 * (_hash(iu, iv, 0, 11) - 0.5) * 2
    tone = tone + blotch * 0.05 * (vnoise(g.P, (5.0, 3.0, 7.0), 12) - 0.5) * 2
    tone = np.where(lines(u, plate[0]) | lines(v, plate[1]), tone * 0.955, tone)
    col = np.broadcast_to(base, g.P.shape) * (tone * grain(g, 15, 0.012))[..., None]
    if wall and rust > 0:
        Q = np.stack([u, g.y, np.zeros_like(u)], -1)
        run = np.clip((vnoise(Q, (0.35, 7.0, 1.0), 14) - 0.72) * 3.2, 0, 1) * np.clip((vnoise(Q, (9.0, 6.0, 1.0), 17) - 0.45) * 2.5, 0, 1)
        col = col + (RUST - col) * (run * 0.5 * rust)[..., None]
    return col


def opening(col, u, v, u0, u1, v0, v1, fill=DARK, rim=0.12):
    f = box(u, v, u0 - rim, u1 + rim, v0 - rim, v1 + rim)
    col[f] *= 0.72
    r = box(u, v, u0, u1, v0, v1)
    col[r] = fill
    return r


def door(col, u, v, u0, v0, tone=0.8, wd=0.95, ht=2.0):
    col[frame(u, v, u0, u0 + wd, v0, v0 + ht, 0.1)] *= 0.62
    col[box(u, v, u0 + 0.1, u0 + wd - 0.1, v0 + 0.1, v0 + ht - 0.1)] *= tone + 0.12


# ── hull ────────────────────────────────────────────────────────────────────────
# dark refuelling and boat recesses in the sponson sides (side, d0, d1, h0, h1)
RECESS = [(-1, 165.0, 176.5, 7.6, 10.6), (-1, 196.0, 202.5, 8.2, 11.0), (-1, 110.0, 118.0, 7.6, 10.6), (-1, 122.0, 130.0, 8.4, 11.0), (-1, 246.0, 251.0, 7.8, 9.8),
          (-1, 270.0, 274.0, 8.0, 10.4), (1, 176.0, 186.0, 7.6, 10.4), (1, 206.0, 212.0, 8.0, 10.6), (1, 232.0, 240.0, 7.8, 10.4), (1, 120.0, 126.0, 7.6, 10.0)]
WARD = [(1, 285.0 + 3.0 * k, 286.6 + 3.0 * k, 14.2, 15.6) for k in range(6)] + [(-1, 243.0 + 5.0 * k, 244.4 + 5.0 * k, 14.4, 15.4) for k in range(6)]


def hull(g):
    col = steel(g)
    y, d = g.y, g.z
    if g.n[1] < -0.3:
        col *= 0.8 if g.n[1] > -0.9 else 0.62
    side = 1 if g.x.mean() > 0 else -1
    if abs(g.n[2]) < 0.75:
        for s, d0, d1, h0, h1 in RECESS + WARD:
            if s == side:
                r = opening(col, d, y, d0, d1, h0, h1)
                if d1 - d0 > 4:                        # a lit back wall and a rail in the opening
                    col[r & (y > h0 + 1.6)] = DARK * 1.7
                    col[r & (np.abs(y - h0 - 1.0) < 0.07)] = HAZE * 0.9
                    col[r & lines(d, 1.6)] = HAZE * 0.75
        for k in range(26):                            # overboard discharges just over the boot-top
            dd = 48 + k * 10.6
            r = np.hypot(d - dd, y - 2.4)
            col[r < 0.34] *= 0.55
            col[box(d, y, dd - 0.12, dd + 0.12, 1.1, 2.2)] *= 0.86
        band = (y > 1.0) & (y < 4.6)                   # fresher paint along the waterline
        col[band] *= 1.05
        col[(np.abs(y - 4.6) < 0.06)] *= 0.88
        for dd in (27.0, 318.0):                       # draught marks
            m = (np.abs(d - dd) < 0.3) & (y > -1) & (y < 6) & (((y + 50) % 0.8) < 0.4)
            col[m] = WHITE * 0.95
    dark = y < 1.0
    col[dark] = (BLACK * grain(g, 21, 0.05)[..., None])[dark]
    scum = (y < 1.0) & (y > 0.3)
    col[scum] = col[scum] * 1.25
    low = y < -1.4
    red = RED * (1 + 0.10 * (vnoise(g.P, (4, 2, 6), 22) - 0.5) * 2)[..., None]
    col[low] = red[low]
    if g.y.max() > 14 and g.z.max() < 32 and g.n[2] < -0.1:   # bow: closed chocks and hawse pipes on the front facets
        for cw, ch in ((0.0, 15.2), (2.6, 15.9), (-2.6, 15.9)):
            r = np.hypot((g.x - cw), (y - ch) * 1.4)
            col[r < 0.75] *= 0.55
            col[r < 0.45] = DARK
    return col


def under(g):
    col = np.broadcast_to(RED, g.P.shape) * (0.95 + 0.06 * g.n[1]) * (1 + 0.10 * (vnoise(g.P, (4, 2, 6), 22) - 0.5) * 2)[..., None]
    col[g.y > -1.4] = BLACK
    return col


def edge(g):
    """Deck edge walls and catwalk plates."""
    col = steel(g, HAZE, plate=(3.0, 30.0), rust=0.7)
    d, y = g.z, g.y
    if g.n[1] < -0.8:
        return col * 0.55
    if g.n[1] > 0.8:                                   # catwalk grating
        col = np.broadcast_to(NONSKID * 1.12, g.P.shape) * grain(g, 31, 0.04)[..., None]
        col[lines(d, 0.5)] *= 0.85
        return col
    if g.n[2] < -0.9 and g.z.max() < 2:                # bow front plate with its ribs
        col[lines(g.x, 1.55, 0.2)] *= 0.72
        col[np.abs(y - 18.8) < 0.08] *= 0.7
        col[y > 19.6] = WHITE * 0.92
        return col
    inner = g.y.max() > 19 and g.y.min() < 18
    if inner:
        col[y < 18.4] *= 0.72
        col[lines(d, 2.4)] *= 0.8
        k = _hash(np.floor(d / 1.2).astype(np.int64), np.zeros(d.shape, np.int64), np.zeros(d.shape, np.int64), 5)
        col[(k > 0.72) & (y > 18.4) & (y < 19.5) & ((d % 1.2) < 0.9)] *= 0.68      # lockers and hoses
    return col


# ── flight deck ─────────────────────────────────────────────────────────────────
def nonskid(g, base=NONSKID, seed=31):
    P = g.P
    k = 1 + 0.07 * (vnoise(P, (3.0, 1.0, 9.0), seed) - 0.5) * 2 + 0.05 * (vnoise(P, (0.8, 1.0, 1.4), seed + 1) - 0.5) * 2
    k = k + 0.09 * (vnoise(P, (22.0, 1.0, 30.0), seed + 2) - 0.5) * 2
    col = np.broadcast_to(base, P.shape) * (k * grain(g, seed + 3, 0.035))[..., None]
    warm = 1 + 0.03 * (vnoise(P, (12.0, 1.0, 18.0), seed + 4) - 0.5) * 2
    col = col.copy()
    col[..., 0] *= warm
    col[..., 2] *= 2 - warm
    return col


def worn(g, seed=43, k=0.16):
    """Where paint is still there."""
    return vnoise(g.P, (0.5, 1.0, 0.5), seed) > k


def landing(d, w):
    """Run forward along the landing centreline, offset to port."""
    a, b = H.LANDING
    ux, uy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(ux, uy)
    u = ((d - a[0]) * ux + (w - a[1]) * uy) / n
    v = ((w - a[1]) * -ux + (d - a[0]) * uy) / n
    return u, v


WEAPON_LIFTS = [(126.7, 130.1, -26.4, -19.6), (168.0, 171.4, -26.4, -19.6), (200.0, 203.4, -26.4, -19.6), (96.4, 99.4, -35.2, -28.6)]
SPOTS = [(116.5, 22.0, 41.0, "3"), (146.0, 21.0, 36.5, "4"), (174.6, 20.6, 36.2, "5"), (203.6, 20.8, 36.2, "6"), (264.6, 24.0, 37.6, "8"), (54.0, 2.6, 16.4, "2"), (296.0, -36.8, -24.0, "9")]


def ring78(g, d, w):
    """The outlined hull number at the bow, read from aft."""
    u, v = -(w - 0.2), 8.4 - d
    a = digit78(u, v, 10.4, 1.35)
    e = 0.22
    core = a.copy()
    for du, dv in ((e, 0), (-e, 0), (0, e), (0, -e)):
        core &= digit78(u + du, v + dv, 10.4, 1.35)
    return a & ~core


def deck(g):
    d, w = g.z, g.x
    col = nonskid(g)
    for z in (100.0, 210.0):                           # weld seams between the big deck blocks
        col[np.abs(d - z) < 0.06] *= 0.88
    tie = ((d % 3.4) < 0.17) & ((w % 3.4) < 0.17)
    col[tie] *= 0.45
    u, v = landing(d, w)
    # rubber where the wheels touch down and run out, soot behind the deflectors
    lane = np.exp(-(v / 5.2) ** 2) * np.clip((u - 40) / 22, 0, 1) * np.clip((190 - u) / 110, 0, 1)
    streak = 0.55 + 0.9 * (vnoise(np.stack([u, 0 * u, v], -1), (38.0, 1.0, 0.5), 51) - 0.25)
    col *= (1 - np.clip(0.50 * lane * streak, 0, 0.55))[..., None]
    for d0, d1, w0, w1 in H.JBDS:
        s = np.exp(-((w - (w0 + w1) / 2) / 4.0) ** 2) * np.clip(1 - np.abs(d - (d0 - 9)) / 14, 0, 1)
        col *= (1 - 0.22 * s)[..., None]
    white = np.zeros(d.shape, bool)
    thin = np.zeros(d.shape, bool)
    yellow = np.zeros(d.shape, bool)
    orange = np.zeros(d.shape, bool)
    # landing area: double side lines tied by white blocks, white and yellow centreline
    run = (u > 3.0)
    for s in (1, -1):
        a = v * s
        white |= run & (np.abs(a - 9.5) < 0.46)
        white |= run & (np.abs(a - 12.7) < 0.24)
        block = ((u - 14.0) % 24.4) < 3.2
        white |= run & block & (a > 9.5) & (a < 12.7)
        thin |= run & (np.abs(a - 17.3) < 0.13) & ((u % 5.0) < 2.8)
    mid = run & (np.abs(v) < 0.42)
    cut = (u % 29.0) < 14.5
    yellow |= mid & cut
    white |= mid & ~cut
    white |= (u > 1.6) & (u <= 3.0) & (np.abs(v) < 12.9)
    # catapults
    for k, (a, b) in enumerate(H.CATS):
        on, cu, cv = seg(d, w, a, b, 1.75)
        n = math.hypot(b[0] - a[0], b[1] - a[1])
        near = (cu > -3) & (cu < n + 0.6)
        white &= ~(near & (np.abs(cv) < 1.05))
        yellow &= ~(near & (np.abs(cv) < 1.05))
        r = near & (np.abs(cv) < 0.95)
        col[r] = (STEEL * 0.92 * (1 + 0.10 * (vnoise(g.P, (0.6, 1, 6.0), 61 + k) - 0.5) * 2)[..., None])[r]
        col[near & (np.abs(np.abs(cv) - 0.95) < 0.09)] = CREAM * 1.02
        col[near & (np.abs(cv) > 0.95) & (np.abs(cv) < 1.7) & ((cu % 1.9) < 0.2)] = STEEL * 0.8
        col[near & (np.abs(cv) < 0.10)] = DARK
        col[near & (np.abs(np.abs(cv) - 0.5) < 0.05)] *= 0.72
        q = (cu > -7.0) & (cu < -3.0) & (np.abs(cv) < 0.5)                       # launch bar guide behind the shuttle
        col[q] = STEEL * 0.75
        thin |= (cu > -9.5) & (cu < -7.4) & (np.abs(np.abs(cv) - 1.1) < 0.1)
    # arresting gear: dark steel strips the wires run over
    for a, b in H.WIRES:
        on, cu, cv = seg(d, w, a, b, 0.35)
        col[on] *= 0.72
        for p in (a, b):
            r = np.hypot(d - p[0], w - p[1])
            col[r < 1.0] = STEEL * 0.6
    # elevator borders: double dashed orange line round each bay
    for (d0, d1, s) in H.ELEVATORS:
        dash = (((d + w) % 1.1) < 0.66)
        for t in (0.35, 1.15):
            f = box(d, w * s, d0 - t - 0.2, d1 + t + 0.2, H.HULL_W - t - 0.2, 60) & ~box(d, w * s, d0 - t, d1 + t, H.HULL_W - t, 60)
            orange |= f & dash
    # weapons elevators
    for d0, d1, w0, w1 in WEAPON_LIFTS:
        thin |= frame(d, w, d0, d1, w0, w1, 0.2) | box(d, w, (d0 + d1) / 2 - 0.09, (d0 + d1) / 2 + 0.09, w0, w1)
        col[box(d, w, d0 + 0.2, d1 - 0.2, w0 + 0.2, w1 - 0.2)] *= 0.86
        orange |= frame(d, w, d0 - 0.9, d1 + 0.9, w0 - 0.9, w1 + 0.9, 0.22) & (((d + w) % 1.1) < 0.66)
    # helicopter spots
    for dd, w0, w1, n in SPOTS:
        for s in (-0.32, 0.32):
            thin |= box(d, w, dd + s - 0.09, dd + s + 0.09, w0, w1)
        mw = (w0 + w1) / 2 + 0.8
        for x0, x1 in ((dd + 1.0, dd + 8.0), (dd + 12.4, dd + 18.4)):
            thin |= frame(d, w, x0, x1, mw - 0.28, mw + 0.28, 0.14)
        thin |= text(-(w - mw), (dd + 10.2) - d, n, 1.9)
    # bow: number, safe parking lines, front edge
    thin |= ring78(g, d, w)
    for a, b in (((16.0, 4.0), (118.0, -3.6)), ((16.0, -5.2), (118.0, -7.2))):
        on, cu, cv = seg(d, w, a, b, 0.11)
        thin |= on & ((cu % 4.4) < 2.2)
    white |= (d < 1.2)
    on, cu, cv = seg(d, w, (72.0, 18.3), (104.0, 41.6), 0.65)
    white |= on
    for line in (H.PORT[4:10], H.STBD[1:4], H.PORT[0:2], H.STBD[0:2], H.STBD[10:12]):      # thin line inside the deck edge
        for a, b in zip(line, line[1:]):
            thin |= seg(d, w, a, b, 0.34)[0]
    ok = worn(g)
    col[orange & ok] = ORANGE
    col[thin & ok] = WHITE * 0.86
    dirt = (1 - 0.30 * np.clip(lane * streak, 0, 1))[..., None]
    fade = (0.93 + 0.12 * vnoise(g.P, (2.5, 1, 2.5), 71))[..., None]
    col[white & worn(g, 44, 0.08)] = (WHITE * fade * dirt)[white & worn(g, 44, 0.08)]
    col[yellow & worn(g, 45, 0.10)] = (YELLOW * fade * dirt)[yellow & worn(g, 45, 0.10)]
    return col


def ramp(g):
    d, w = g.z, g.x
    col = np.broadcast_to(WHITE * 0.97, g.P.shape) * (0.95 + 0.07 * vnoise(g.P, (2.0, 1, 1.0), 81))[..., None]
    u, v = landing(d, w)
    col[np.abs(v) < 0.55] = YELLOW
    col[np.abs(v) > 18.5] = (nonskid(g))[np.abs(v) > 18.5]
    return col


def platform(g):
    col = nonskid(g, np.array([104, 100, 97], float), 91)
    e = g.edge_distance()
    col[e < 0.25] = HAZE * 0.85
    return col


def elevator(g):
    if g.n[1] < 0.9:
        col = steel(g, HAZE * (0.92 if g.n[1] > -0.5 else 0.6), plate=(3.0, 30.0))
        if abs(g.n[1]) < 0.5:
            col[lines(g.s, 1.8)] *= 0.75
        return col
    col = nonskid(g)
    d, w = g.z, g.x
    col[((d % 3.4) < 0.17) & ((w % 3.4) < 0.17)] *= 0.45
    e = g.edge_distance()
    side = 1 if w.mean() > 0 else -1
    m = (np.abs(w) > abs(H.ELEV_OUT[0]) - 0.7) if side < 0 else (w > H.ELEV_OUT[2] - 0.7)
    dash = (((d - w) % 1.4) < 0.7)
    col[m & (e < 0.62)] = np.where(dash[..., None], YELLOW * 0.95, DARK * 1.4)[m & (e < 0.62)]
    thin = np.zeros(d.shape, bool)
    for s in range(-1, 2):
        c = d.mean() + 0.0
        thin |= box(d, np.abs(w), c + s * 8.4 - 0.1, c + s * 8.4 + 0.1, 22.0, 36.0) & ((np.abs(w) % 2.6) < 1.5)
    if side > 0:                                       # helicopter spot 8 runs across this elevator
        for s in (-0.32, 0.32):
            thin |= box(d, w, 264.6 + s - 0.09, 264.6 + s + 0.09, 24.0, 37.4)
    col[thin & worn(g)] = WHITE * 0.85
    return col


def jbd(g):
    if g.n[1] < 0.9:
        col = np.broadcast_to(HAZE * 0.72, g.P.shape).copy()
        return col
    d, w = g.z, g.x
    base = CREAM * 0.82
    col = np.broadcast_to(base, g.P.shape) * (0.92 + 0.14 * vnoise(g.P, (1.2, 1, 1.6), 95))[..., None] * grain(g, 96, 0.03)[..., None]
    e = g.edge_distance()
    w0, w1 = w[e < 1e8].min(), w[e < 1e8].max()
    k = (w - (w.min() + w.max()) / 2) / ((11.2) / 6)
    col[np.abs(k - np.round(k)) < 0.05] *= 0.55        # six panels
    soot = np.exp(-((w - w.mean()) / 2.6) ** 2)
    col *= (1 - 0.42 * soot * (0.6 + 0.5 * vnoise(g.P, (1.0, 1, 2.4), 97)))[..., None]
    col[lines(d, 0.62)] *= 0.93
    col[e < 0.24] = YELLOW * 0.92
    return col


def pit(g):
    return np.broadcast_to(np.array([50, 51, 53], float), g.P.shape) * grain(g, 99, 0.05)[..., None]


# ── stern ─────────────────────────────────────────────────────────────────────────
def stern(g):
    col = steel(g)
    y, w = g.y, g.x
    if g.n[1] > 0.8:
        return nonskid(g, np.array([98, 97, 96], float), 101)
    if g.n[1] < -0.3:
        col *= 0.7
        if g.z.mean() > 326 and g.n[2] > 0.5 and w.mean() > 0:                    # the name on the stage's sloping front
            col[box(w, y, 0.8, 10.0, 6.5, 7.9)] *= 1.25
            col[text(-(w - 5.4), y - 7.2, "GERALD R. FORD", 0.85)] = WHITE
        return col
    if g.n[2] > 0.9:
        for k, (x0, wd) in enumerate(((12.3, 1.1), (10.8, 1.1), (9.3, 1.1), (7.8, 1.1), (5.6, 1.8))):
            opening(col, w, y, x0 - wd, x0, 14.95, 16.1, fill=DARK * 1.3)
        dark = y < 1.0
        col[dark] = BLACK
        col[y < -1.4] = RED
        for s in (1, -1):                              # chocks
            r = np.hypot((w - s * 12.0), (y - 4.6) * 1.6)
            col[r < 0.8] *= 0.6
            col[r < 0.45] = DARK
        col[np.abs(w - 14.6) < 0.09] *= 0.72           # cable trunks
        col[np.abs(w + 23.4) < 0.09] *= 0.72
    return col


def fantail(g):
    col = steel(g, HAZE * 0.62, plate=(2.4, 2.4), rust=0.4)
    if g.n[1] > 0.8:
        return nonskid(g, np.array([80, 80, 80], float), 111)
    if g.n[1] < -0.8:
        col *= 0.55
        return col
    y = g.y
    col *= (0.72 + 0.28 * np.clip((y - 9.5) / 7, 0, 1) * 0 + 0.28 * np.clip((16.5 - y) / 7, 0, 1))[..., None]
    if g.n[2] > 0.9:                                   # back wall: the engine shop's door, lockers, pipes
        w = g.x
        opening(col, w, y, -9.0, -2.4, 9.5, 14.6, fill=DARK * 1.5)
        m = box(w, y, -8.8, -2.6, 9.6, 14.4)
        col[m & lines(y, 0.5)] = DARK * 2.4
        door(col, w, y, 1.4, 9.6)
        door(col, w, y, 8.4, 9.6)
        for x in (4.2, 4.6, 5.0, 11.2):
            col[np.abs(w - x) < 0.08] *= 1.35
        col[box(w, y, 5.8, 7.6, 10.4, 12.4)] = np.array([120, 34, 30.0])
    return col


# ── hangar ──────────────────────────────────────────────────────────────────────────
def bay(g):
    """Hull side behind the elevators."""
    col = steel(g, HAZE * 0.96, rust=1.6)
    d, y = g.z, g.y
    if abs(g.n[0]) > 0.9:
        e = g.edge_distance()
        col[(e < 0.35) & (y > 5.6)] *= 0.72
        col[y < 1.0] = BLACK
        for d0, d1, s in H.ELEVATORS:
            for x in (d0 + 0.3, d1 - 0.3):             # rust at the ends of the bay
                k = np.exp(-((d - x) / 0.7) ** 2) * np.clip((9 - y) / 5, 0, 1)
                col = col + (RUST * 0.9 - col) * (0.65 * k)[..., None]
    if g.n[1] < -0.8:
        col *= 0.6
    return col


WALL_LIGHT = np.array([186, 189, 188], float)


def hangar(g):
    d, y, w = g.z, g.y, g.x
    if g.n[1] > 0.8:                                   # deck: worn grey non-skid, yellow safety lanes, tie-downs
        col = nonskid(g, np.array([104, 107, 109], float), 121)
        col[((d % 3.4) < 0.3) & ((w % 3.4) < 0.3)] *= 0.6
        lane = np.abs(np.abs(w) - 14.6) < 0.18
        col[lane] = YELLOW * 0.95
        for z in (160.0 + 10, 160.0 + 40):
            col[np.abs(d - z) < 0.5] = STEEL * 0.7
        for c, s in H.doors():
            m = (np.abs(d - c) < H.DOOR_W) & (w * s > 15.6)
            col[m & (((d + w) % 1.6) < 0.8)] = YELLOW * 0.9
            col[(np.abs(np.abs(d - c) - 8.4) < 0.1) & ((w % 2.6) < 1.5)] = WHITE * 0.85
        return col
    if g.n[1] < -0.8:                                  # ceiling: beams, pipes and light panels
        col = np.broadcast_to(WALL_LIGHT * 0.66, g.P.shape).copy()
        col[(d % 4.8) < 0.8] *= 0.74
        for x in (-11.0, -3.6, 3.6, 11.0):
            col[np.abs(w - x) < 0.35] *= 0.8
        lamp = ((d + 2.0) % 9.6 < 2.6) & (np.abs(np.abs(w) - 7.4) < 0.5)
        col[lamp] = np.array([252, 250, 236.0])
        return col
    u = g.s
    col = steel(g, WALL_LIGHT, plate=(4.8, 2.6), rust=0.15, blotch=0.5)
    col *= (0.82 + 0.18 * np.clip((16 - y) / 9, 0, 1))[..., None]
    reveal = abs(g.n[0]) < 0.5 and g.z.max() < H.HANGAR['d1'] - 1 and g.z.min() > H.HANGAR['d0'] + 1
    if reveal:
        return col * 0.8
    col[y < 7.4] = (HAZE * 0.72 * grain(g, 125, 0.02)[..., None])[y < 7.4]
    col[(u % 4.8) < 0.34] *= 0.82                      # frames
    for k, (h, t, c) in enumerate(((13.6, 0.16, np.array([150, 40, 34.0])), (14.2, 0.12, STEEL), (14.7, 0.22, STEEL * 0.8), (12.9, 0.1, YELLOW * 0.9))):
        col[np.abs(y - h) < t] = c
    if abs(g.n[2]) > 0.5:                              # end bulkheads: roller door and hatch
        opening(col, w, y, -5.0, 5.0, 6.0, 11.6, fill=HAZE * 0.6)
        m = box(w, y, -5.0, 5.0, 6.0, 11.6)
        col[m & lines(y, 0.45)] *= 0.8
        door(col, w, y, 8.0, 6.05)
    else:
        for k in range(8):
            door(col, d, y, 112.0 + k * 24.0, 6.05)
            col[box(d, y, 115.0 + k * 24.0, 116.0 + k * 24.0, 7.6, 9.2)] = np.array([156, 40, 34.0])
    return col


def doors_(g):
    col = steel(g, LIGHT * 0.9, plate=(2.8, 2.45), rust=0.4)
    if abs(g.n[0]) > 0.9:
        col[lines(g.z, 1.4)] *= 0.86
        e = g.edge_distance()
        col[e < 0.2] *= 0.7
        m = g.y < 7.2
        col[m & (((g.z + g.y) % 1.6) < 0.8)] = YELLOW * 0.85
        col[m & (((g.z + g.y) % 1.6) >= 0.8)] = DARK * 1.4
    return col


# ── island ─────────────────────────────────────────────────────────────────────────
def island(g):
    col = steel(g, HAZE * 1.02, plate=(4.0, 2.9), rust=0.7)
    d, y, w = g.z, g.y, g.x
    n = g.n
    base = g.y.max() < 29.8
    if n[1] < -0.5:
        return col * 0.6
    cw = T.CW
    if base and abs(n[1]) < 0.3:
        col[y < 20.35] *= 0.75
        if abs(n[0]) > 0.9:
            side = 1 if n[0] > 0 else -1
            c = 251.0
            u = (d - c) * side                         # to the right as seen from outside
            a = digit78(u + 1.4 * side, y - 25.6, 5.6, 0.95)
            ed = 0.14
            halo = np.zeros(a.shape, bool)
            for du, dv in ((ed, 0), (-ed, 0), (0, ed), (0, -ed)):
                halo |= digit78(u + 1.4 * side + du, y - 25.6 + dv, 5.6, 0.95)
            col[halo] *= 0.55
            col[a] = WHITE
            tx = 259.4
            uu = (d - tx) * side
            t = text(uu, y - 27.7, "BEWARE OF JET BLAST", 0.5) | text(uu, y - 26.9, "PROPELLERS AND ROTORS", 0.5)
            col[t] = YELLOW
            for x, c2 in ((246.0, None), (249.4, None), (253.2, None), (256.4, None), (260.4, None)):
                door(col, d, y, x, 20.35)
            for x, c2 in ((247.6, (176, 52, 38)), (255.0, (44, 82, 148)), (258.6, (196, 74, 40)), (262.0, (44, 82, 148))):
                col[box(d, y, x, x + 0.7, 20.5, 22.0)] = np.array(c2, float)
            for x in (255.8, 256.6, 261.0, 261.8):                       # round red signs over the doors
                r = np.hypot(d - x, y - 23.2)
                col[r < 0.33] = np.array([176, 40, 34.0])
                col[(r < 0.2) & (np.abs(y - 23.2) < 0.07)] = WHITE
            lad = np.abs(d - 254.4) < 0.42             # ladder
            col[lad & (np.abs(np.abs(d - 254.4) - 0.36) < 0.07)] *= 0.6
            col[lad & lines(y, 0.45)] *= 0.7
        else:
            for x in (cw - 3.6, cw + 1.2):
                door(col, w, y, x, 20.35)
            col[box(w, y, cw - 1.4, cw + 0.4, 23.0, 24.2)] *= 0.7
        return col
    # navigation bridge windows right across the lower tower's forward face
    if n[2] < -0.8 and g.y.min() < 37 and g.y.max() > 38 and g.y.max() < 41:
        m = box(w, y, cw - 5.9, cw + 5.9, 36.9, 38.5)
        col[m] = GLASS
        col[m & (np.abs(((w - cw) % 1.3) - 0.65) > 0.56)] = HAZE * 0.8
        col[box(w, y, cw - 6.3, cw + 6.3, 38.5, 38.7)] *= 0.6
    # vents, junction boxes and doors in the side walls
    if abs(n[0]) > 0.75:
        for k in range(5):
            x, h = 243.8 + 2.1 * k, float(np.floor(g.y.min())) + 1.6
            if k % 2 == 0:
                opening(col, d, y, x, x + 1.0, h, h + 0.8, fill=DARK * 1.4)
    if g.y.min() > 39 and abs(n[1]) < 0.4:
        col[np.abs(y - 45.0) < 0.07] *= 0.7
    return col


def roof(g):
    col = nonskid(g, np.array([112, 114, 116], float), 131)
    e = g.edge_distance()
    col[e < 0.3] = HAZE * 0.92
    for x, z in ((-27.0, 249.8), (-29.6, 254.2)):
        col[frame(g.z, g.x, z, z + 1.0, x, x + 1.0, 0.1)] *= 0.6
    return col


def glass(g):
    """The set-back walls of the bridge decks: a full strip of windows over a sill."""
    col = steel(g, HAZE * 0.9, plate=(20, 20), rust=0)
    lo, hi = float(np.min([p[1] for p in _chart_heights(g)])), float(np.max([p[1] for p in _chart_heights(g)]))
    f = (g.y - lo) / (hi - lo)
    k = (hi - lo)
    pane = (g.y > hi - 1.35) & (g.y < hi - 0.25)
    s = g.s - g.chart.smin
    W = max(v[0] for v in g.chart.st.values()) - g.chart.smin
    n = max(1, round(W / 1.15))
    x = (s / W) * n
    post = np.abs(x - np.round(x)) * W / n < 0.075
    sky = np.clip((g.y - (hi - 1.35)) / 1.1, 0, 1)[..., None]
    col[pane] = (GLASS + (np.array([92, 116, 130.0]) - GLASS) * sky ** 1.7)[pane]
    col[pane & post] = HAZE * 0.86
    col[g.y > hi - 0.12] *= 0.6
    return col


def _chart_heights(g):
    c = g.chart
    p0, eu, ev = np.array(c.p0), np.array(c.eu), np.array(c.ev)
    return [p0 + s * eu + t * ev for s, t in c.st.values()]


def gallery(g):
    if g.n[1] > 0.8:
        return nonskid(g, np.array([112, 114, 116], float), 131)
    col = steel(g, HAZE * 1.04, plate=(3.0, 20.0), rust=0.6)
    if g.n[1] < -0.3:
        return col * 0.6
    e = g.edge_distance()
    col[e < 0.10] *= 0.84
    return col


def array_(g):
    """A flat radar array: pale cover in a dark frame."""
    col = np.broadcast_to(np.array([172, 182, 190], float), g.P.shape) * (0.97 + 0.05 * vnoise(g.P, 1.5, 141))[..., None]
    e = g.edge_distance()
    col[e < 0.55] = HAZE * 1.05
    col[(e < 0.62) & (e > 0.45)] = HAZE * 0.62
    col[e < 0.1] *= 0.8
    return col


def frame_(g):
    return steel(g, HAZE * 0.98, plate=(20, 20), rust=0.4)


def mast(g):
    if g.n[1] > 0.8:
        return nonskid(g, np.array([112, 114, 116], float), 131)
    col = steel(g, HAZE * 0.98, plate=(20.0, 2.4), rust=0.9)
    if g.n[1] < -0.4:
        col *= 0.66
    return col


def fitting(g):
    col = steel(g, HAZE, plate=(20, 20), rust=0.4)
    if g.n[1] > 0.8:
        col *= 0.92
    e = g.edge_distance()
    col[e < 1.0 / g.D] *= 0.85
    if 168 < g.z.mean() < 171 and g.y.max() > 19 and g.n[2] > 0.9:               # landing aid: the lens stack
        m = np.abs(g.x - 41.2) < 0.35
        col[:] = DARK * 1.2
        col[m & (((g.y * 2.2) % 1) < 0.7)] = np.array([232, 170, 60.0])
        col[m & (g.y < 17.4) & (((g.y * 2.2) % 1) < 0.7)] = np.array([196, 40, 32.0])
    elif 168 < g.z.mean() < 171 and g.y.max() < 18.8 and g.y.min() > 18 and g.n[2] > 0.9:
        col[:] = DARK * 1.2
        col[((g.x % 0.7) < 0.42)] = np.array([64, 172, 96.0])
    return col


def raft(g):
    """White canisters side by side in their racks."""
    d, y = g.z, g.y
    col = np.broadcast_to(np.array([196, 199, 199], float), g.P.shape) * (0.90 + 0.10 * float(g.n[1]))
    col = col * grain(g, 151, 0.015)[..., None]
    k = d % 1.9
    if abs(g.n[2]) > 0.7:
        return col * 0.8
    col[k < 0.24] = HAZE * 0.45
    col[(np.abs(k - 0.75) < 0.05) | (np.abs(k - 1.4) < 0.05)] *= 0.66
    return col


def stage(g):
    if g.n[1] > 0.8:
        return platform(g)
    col = steel(g, HAZE * 1.02, plate=(3.0, 3.0), rust=0.9)
    if g.n[1] < -0.3:
        col *= 0.72
    if abs(g.n[0]) > 0.4 and g.x.mean() < 0 and 57 < g.z.mean() < 74 and g.y.max() > 14:     # the two big vent pipes
        for x in (66.0, 68.6):
            r = np.hypot(g.z - x, g.y - 14.4)
            col[r < 0.95] = RUST * 1.2
            col[r < 0.7] = DARK
    return col


# ── weapons ─────────────────────────────────────────────────────────────────────────
def gun(g):
    col = steel(g, LIGHT, plate=(20, 20), rust=0.2)
    e = g.edge_distance()
    col[e < 1.0 / g.D] *= 0.86
    return col


def _mount(g, spots):
    return min(spots, key=lambda s: (s[0] - g.z.mean()) ** 2 + (s[2] - g.x.mean()) ** 2)


def essm(g):
    """Mk 29: ribbed boxes; the cell covers fore and aft."""
    d, h, w, _ = _mount(g, T.ESSM)
    t = h + T.ESSM_TRUN
    col = steel(g, LIGHT * 1.04, plate=(50, 50), rust=0)
    e = g.edge_distance()
    if abs(g.n[2]) > 0.9:
        for y, x in T.ESSM_CELLS:
            a, b = np.abs(g.x - w - x), np.abs(g.y - t - y * 0.94)
            cell = (a < 0.37) & (b < 0.40)
            col[(a < 0.42) & (b < 0.45)] *= 0.55
            col[cell] = LIGHT * 1.06
            col[cell & ((np.abs(a - b) < 0.035))] *= 0.72
        return col
    col[np.abs(((g.z - d) % 0.98) - 0.49) < 0.05] *= 0.74
    if abs(g.n[0]) > 0.9:
        col[np.abs(g.y - t) < 0.05] *= 0.6
    else:
        for s in (1, -1):
            col[np.abs(g.x - w - s * 1.29) < 0.05] *= 0.6
    col[e < 1.0 / g.D] *= 0.85
    return col


def ram(g):
    d, h, w, _ = _mount(g, T.RAM)
    t = h + T.RAM_TRUN
    col = steel(g, LIGHT, plate=(50, 50), rust=0)
    e = g.edge_distance()
    if abs(g.n[2]) > 0.9:
        col *= 0.8
        for y, x in T.ram_cells():
            r = np.hypot(g.x - w - x, g.y - t - y)
            col[r < 0.165] = LIGHT * 1.1
            col[r < 0.125] = np.array([132, 58, 44.0]) if g.n[2] < 0 else DARK * 1.4
    else:
        col[np.abs(((g.z - d) % 0.72) - 0.36) < 0.04] *= 0.78
    col[e < 1.0 / g.D] *= 0.85
    return col


# ── cut-out sheets ────────────────────────────────────────────────────────────────────
def rail_alpha(g):
    """Stanchions and three wires; everything between is cut out."""
    c = g.chart
    t = np.floor((g.t - c.tmin) * g.D)
    top = int(round((max(v[1] for v in c.st.values()) - c.tmin) * g.D))
    wires = (t == top - 1) | (t == top * 2 // 3) | (t == top // 3)
    x = np.floor((g.s - c.smin) * g.D).astype(int)
    W = int(round((max(v[0] for v in c.st.values()) - c.smin) * g.D))
    n = max(1, int(round(W / (2.0 * g.D))))
    post = np.zeros(x.shape, bool)
    for k in range(n + 1):
        post |= x == min(W - 1, int(round(k * (W - 1) / n)))
    return (wires | post) & (t < top)


def net_alpha(g):
    c = g.chart
    x = np.floor((g.s - c.smin) * g.D).astype(int)
    y = np.floor((g.t - c.tmin) * g.D).astype(int)
    W = int(round((max(v[0] for v in c.st.values()) - c.smin) * g.D))
    T_ = int(round((max(v[1] for v in c.st.values()) - c.tmin) * g.D))
    step = int(1.9 * g.D)
    along, across, L, A = (x, y, W, T_) if W > T_ else (y, x, T_, W)
    e = g.edge_distance() * g.D
    fr = (along % step < 1) | (e < 1.6)
    return fr, fr | (x % 3 == 0) | (y % 3 == 0)


SHADERS = {"hull": hull, "under": under, "deck": deck, "ramp": ramp, "platform": platform, "edge": edge, "catwalk": edge, "stern": stern, "fantail": fantail,
           "bay": bay, "hangar": hangar, "door": doors_, "elevator": elevator, "jbd": jbd, "pit": pit, "island": island, "roof": roof, "array": array_,
           "frame": frame_, "glass": glass, "gallery": gallery, "mast": mast, "fitting": fitting, "raft": raft, "stage": stage, "essm": essm, "ram": ram, "gun": gun}
STEP = 3                       # colours are rounded to this step: invisible, and the file packs much smaller


def paint(atlas, out_path):
    W, Ht = atlas.W, atlas.H
    img = np.zeros((Ht, W, 4), np.uint8)
    img[..., :3] = HAZE
    img[..., 3] = 255
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = (*SOLID_RGBA.get(c.mat, (143, 149, 153)), 255)
            continue
        g = Grid(c, c.D)
        out = np.empty((c.h, c.w, 4), float)
        out[..., 3] = 255
        if c.mat == "rail":
            out[..., :3] = HAZE * 1.05
            out[..., 3] = np.where(rail_alpha(g), 255, 0)
        elif c.mat == "net":
            fr, a = net_alpha(g)
            out[..., :3] = np.where(fr[..., None], HAZE * 0.9, np.array([66.0, 68, 70]))
            out[..., 3] = np.where(a, 255, 0)
        else:
            out[..., :3] = np.round(SHADERS[c.mat](g) / STEP) * STEP
        img[c.y:c.y + c.h, c.x:c.x + c.w] = np.clip(out, 0, 255).astype(np.uint8)
    Image.fromarray(img, "RGBA").save(out_path, optimize=True)
