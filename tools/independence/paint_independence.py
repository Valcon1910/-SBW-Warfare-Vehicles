"""
Paints the USS Independence (LCS-2) texture from the UV atlas (tools/rah66/uv_atlas.py, shared
with the other vehicles).

Every texel of a painted chart is mapped back to its 3D position on the ship (metres: x =
half-breadth, port positive; y = height above the waterline; z = station d, metres aft of the
bow tip) and the finish is computed there. Lines follow the charts' own texel rows and columns
(u is level along every wall), so they stay straight in game.

The finish follows the Key West photos of 2010: bare, unpainted aluminium with the weld grid
of its plates showing through and soft weathering, a black boot-top, dark non-skid decks with
white landing marks, white roller doors with black and yellow sills.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
sys.path.insert(0, os.path.join(HERE, '..', 'zumwalt'))
from paint import Grid, _hash, relief, stamp, straight, vnoise  # noqa: E402
from uv_atlas import SOLID  # noqa: E402
from PIL import ImageDraw, ImageFont  # noqa: E402
import build_independence as b  # noqa: E402

ALU = np.array([150, 150, 145], float)           # weathered bare aluminium
ROOF = np.array([126, 128, 126], float)
NONSKID = np.array([74, 77, 80], float)          # forecastle and walkways
FLIGHT = np.array([58, 61, 65], float)
BLACK = np.array([33, 34, 36], float)            # boot-top
RED = np.array([112, 40, 34], float)             # anti-fouling
GLASS = np.array([26, 42, 44], float)            # green-tinted bridge glass
GLASS_SKY = np.array([88, 122, 120], float)
WHITE = np.array([214, 216, 212], float)
NUMBER = np.array([196, 200, 198], float)
DARK = np.array([30, 31, 33], float)
YELLOW = np.array([222, 168, 40], float)
INNER = np.array([166, 168, 164], float)
SUN = np.array([0.42, 0.80, -0.43]) / np.linalg.norm([0.42, 0.80, -0.43])
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

SOLID_RGBA = {"metal": (62, 64, 67, 255), "white": (224, 225, 220, 255), "radome": (138, 144, 146, 255),
              "rubber": (48, 50, 53, 255), "foul": (98, 38, 33, 255), "hull": (150, 150, 145, 255),
              "house": (150, 150, 145, 255), "deck": (74, 77, 80, 255), "mast": (128, 131, 131, 255),
              "fitting": (138, 140, 138, 255), "under": (33, 34, 36, 255), "roof": (126, 128, 126, 255),
              "gunmetal": (120, 124, 126, 255), "gun": (142, 148, 152, 255), "rail": (0, 0, 0, 0), "net": (0, 0, 0, 0)}


def text_bitmap(text, height_texels):
    font = ImageFont.truetype(FONT, int(height_texels * 1.38))
    l, t, r, bt = font.getbbox(text)
    img = Image.new("L", (r - l + 2, bt - t + 2), 0)
    ImageDraw.Draw(img).text((1 - l, 1 - t), text, font=font, fill=255)
    return np.asarray(img) > 127


def level(g):
    """Metres along the wall (level) from its forward or starboard end; texel-exact."""
    return g.s


def lines(g, field, step, offset=0.0):
    k = np.floor((field - offset) / step)
    m = np.zeros(k.shape, bool)
    m[:-1, :] |= k[:-1, :] != k[1:, :]
    m[:, :-1] |= k[:, :-1] != k[:, 1:]
    return m


def grain(g, seed, k=0.02):
    q = np.round(g.P * g.D).astype(np.int64)
    return 1 + k * (_hash(q[..., 0], q[..., 1], q[..., 2], seed) - 0.5) * 2


def alu(g, base=ALU, plate=(2.4, 1.2), blotch=1.0):
    """Bare plate: each welded plate its own faint tone, thin weld seams, cloudy oxide patches and
    straight water runs."""
    n = np.asarray(g.n, float)
    wall = abs(n[1]) < 0.85
    u, v = g.s, (g.y if wall else g.x)
    tone = 0.97 + 0.07 * float(n @ SUN) + 0.04 * max(0.0, float(n[1]))
    iu, iv = np.floor(u / plate[0]).astype(np.int64), np.floor(v / plate[1]).astype(np.int64)
    tone = tone + 0.035 * (_hash(iu, iv, 0, 11) - 0.5) * 2
    tone = tone + blotch * 0.07 * (vnoise(g.P, (2.6, 1.7, 3.4), 12) - 0.5) * 2
    tone = tone + blotch * 0.03 * (vnoise(g.P, (0.7, 0.5, 0.9), 13) - 0.5) * 2
    tone = np.where(lines(g, u, plate[0]) | lines(g, v, plate[1]), tone * 0.945, tone)
    if wall:
        Q = np.stack([u, g.y, np.zeros_like(u)], -1)
        tone = tone * (1 + 0.05 * (vnoise(Q, (0.28, 8.0, 1.0), 14) - 0.5) * 2)
    tone = tone * grain(g, 15)
    warm = 1 + 0.03 * (vnoise(g.P, (5.0, 4.0, 8.0), 16) - 0.5) * 2
    col = np.broadcast_to(base, g.P.shape) * tone[..., None]
    col[..., 0] *= warm
    col[..., 2] *= 2 - warm
    return col


def rect(g, u, v, u0, u1, v0, v1):
    """A rectangle snapped to whole texels along the chart axes."""
    D = g.D
    a0, a1, b0, b1 = (np.round(x * D) for x in (u0, u1, v0, v1))
    x, y = np.floor(u * D + 1e-6), np.floor(v * D + 1e-6)
    return (x >= a0) & (x < a1) & (y >= b0) & (y < b1)


def up(g):
    """Distance up a (leaning) wall's own surface, so rows are exact, with the scale of height."""
    k = max(0.2, float(np.asarray(g.chart.ev)[1]))
    return g.t, k


def pane(g, col, u0, u1, h0, h1, glass=True, frame=True):
    """Window (or dark opening) between level positions u0..u1 and heights h0..h1."""
    t, k = up(g)
    base = float(g.y.flat[0] - g.t.flat[0] * k)
    v0, v1 = (h0 - base) / k, (h1 - base) / k
    e = 1.0 / g.D
    r = rect(g, g.s, t, u0, u1, v0, v1)
    if frame:
        f = rect(g, g.s, t, u0 - e, u1 + e, v0 - e, v1 + e)
        col[f] *= 0.62
    if glass:
        fr = np.clip((t - v0) / max(1e-6, v1 - v0), 0, 1)
        col[r] = (GLASS + (GLASS_SKY - GLASS) * (fr ** 1.6)[..., None])[r]
    else:
        col[r] = DARK
    return r


def outline(g, col, u0, u1, h0, h1, k=0.68):
    t, kk = up(g)
    base = float(g.y.flat[0] - g.t.flat[0] * kk)
    e = 1.0 / g.D
    v0, v1 = (h0 - base) / kk, (h1 - base) / kk
    m = rect(g, g.s, t, u0, u1, v0, v1) & ~rect(g, g.s, t, u0 + e, u1 - e, v0 + e, v1 - e)
    col[m] *= k


# ── hull ────────────────────────────────────────────────────────────────────────
# Windows along the sides, off the 2008 profile photo (station, height): panes 0.85 x 0.6 m
SIDE_PANES = [(58.5, 8.4)] + [(d, h) for d in (63.4, 64.7, 66.0) for h in (9.7, 8.5)] + [(71.0, 9.7), (72.3, 9.7), (85.1, 9.8)] \
    + [(92.0, 9.8), (92.0, 8.6)] + [(d, h) for d in (100.6, 102.0, 103.4, 104.8) for h in (9.9, 8.7)] + [(107.0, 9.7)]
SHOULDER_PANES = [(49.7, 9.9), (50.7, 9.9)]
BOW_PANES = [(21.7, 9.3), (24.8, 9.3), (33.8, 9.9), (36.0, 9.9), (36.0, 8.9)]
ROUND = [(63.0, 6.6), (79.0, 6.2), (121.3, 5.6)]


def port_side(g):
    return 1 if g.n[0] > 0 else -1


def hull(g):
    n = g.n
    col = alu(g)
    if abs(n[0]) > 0.35:                                 # sides
        s = port_side(g)
        sgn = 1.0 if g.chart.eu[2] > 0 else -1.0
        off = float(g.s.flat[0] - sgn * g.z.flat[0] / max(1e-6, abs(g.chart.eu[2])))
        def pos(d):                                      # station -> level position on this chart
            return sgn * d / abs(g.chart.eu[2]) + off
        z0, z1 = float(g.z.min()), float(g.z.max())
        long_side = abs(n[2]) < 0.02
        panes = SIDE_PANES if long_side else SHOULDER_PANES if n[2] < -0.25 else BOW_PANES
        for d, h in panes:
            if not z0 + 0.6 < d < z1 - 0.6:
                continue
            if long_side and s < 0 and b.RAMP['d0'] - 1 < d < b.RAMP['d1'] + 1:
                continue
            if long_side and s > 0 and b.BOAT['d0'] - 0.8 < d < b.BOAT['d1'] + 0.8:
                continue
            pane(g, col, pos(d) - 0.42, pos(d) + 0.42, h - 0.3, h + 0.3)
        if long_side:
            for d, h in ROUND:
                r = np.hypot(g.z - d, (g.y - h) / max(0.2, g.chart.ev[1]))
                col[r < 0.34] = DARK
                col[(r >= 0.34) & (r < 0.42)] *= 0.7
            if z1 > 120:                                 # mooring station cut-out at the quarter
                r = pane(g, col, min(pos(122.6), pos(126.0)), max(pos(122.6), pos(126.0)), 8.7, 10.8, glass=False)
                bar = r & (lines(g, g.s, 0.55) | lines(g, g.t, 0.45))
                col[bar] = ALU * 0.75
            for d in (71.0, 88.0, 104.0, 118.5):          # fender marks low on the side
                m = rect(g, g.s, g.t, pos(d) - 0.1, pos(d) + 0.1, float(g.t.min()) + 0.35, float(g.t.min()) + 0.95)
                col[m] *= 0.72
            if s < 0 and z0 < b.RAMP['d0'] < z1:
                pass
        else:
            outline(g, col, pos(28.0), pos(29.0), 7.2, 9.2) if BOW_PANES is panes else None
    elif n[2] > 0.5:                                     # transom
        transom(g, col)
    dark_foot(g, col)
    return relief(g, col, lift=0.06)


def transom(g, col):
    x = g.s if g.chart.eu[0] > 0 else -g.s
    # the big centre hatch with the number and the name
    outline(g, col, -3.2, 3.2, 5.0, 10.9, 0.6)
    outline(g, col, -0.03, 0.03, 5.0, 10.9, 0.75)
    for s in (1, -1):
        for a in (5.0, 7.9):
            m = rect(g, g.s, g.t, s * a - 0.12, s * a + 0.12, float(g.t.min()) + 3.6, float(g.t.min()) + 4.9)
            col[m] *= 0.55                               # exhaust slots
        r = np.hypot(g.x - s * 11.2, g.y - 7.2)
        col[r < 0.36] = DARK
        pane(g, col, s * 10.6 - 0.8, s * 10.6 + 0.8, 9.6, 10.6, glass=False)
    c = lambda h: (0.0, h, b.transom_d(h))
    col[stamp(g, c(9.2), (-1, 0, 0), (0, 0, 1), text_bitmap("2", int(1.5 * g.D)), max_depth=0.5)] = NUMBER
    col[stamp(g, c(6.2), (-1, 0, 0), (0, 0, 1), text_bitmap("INDEPENDENCE", int(0.62 * g.D)), max_depth=0.5)] = ALU * 0.55


def dark_foot(g, col):
    """Black boot-top from just above the waterline down, red anti-fouling below."""
    if abs(g.n[1]) > 0.95 and float(g.y.max()) > 3:
        return
    f = 0.92 + 0.16 * vnoise(g.P, (0.8, 0.5, 5.0), 21)
    black = g.y < b.BOOT
    col[black] = (np.broadcast_to(BLACK, g.P.shape) * f[..., None])[black]
    red = g.y < -1.1
    col[red] = (np.broadcast_to(RED, g.P.shape) * f[..., None])[red]
    k = np.clip(1 - np.abs(g.y - 0.0) / 0.35, 0, 1) * vnoise(g.P, (0.5, 0.3, 1.6), 22) * 0.35
    col[...] = col * (1 - k[..., None]) + np.array([96, 100, 90]) * k[..., None]


def under(g):
    col = alu(g, blotch=0.8)
    dark_foot(g, col)
    if abs(g.n[0]) > 0.3 and float(g.z.min()) < 3.0 and float(g.y.max()) > 4:
        s = port_side(g)                                 # the bow number, both sides, on the flare
        d, h = 7.3, 3.25
        w = float(np.median(g.x[(np.abs(g.z - d) < 0.3) & (np.abs(g.y - h) < 0.3)]))
        col[stamp(g, (w, h, d), (0, 0, s), (s, 0, 0), text_bitmap("2", int(2.5 * g.D)), max_depth=1.0)] = NUMBER
        for dd in (10.0,):                               # draft marks
            m = (np.abs(g.z - dd) < 0.12) & (np.abs(g.y / 0.4 - np.round(g.y / 0.4)) < 0.22) & (g.y < 2.2)
            col[m] = NUMBER
    if abs(g.n[1]) > 0.9:
        col *= 0.92
    return col


def wet(g):
    return alu(g, ALU * 0.72)


# ── decks ───────────────────────────────────────────────────────────────────────
def nonskid(g, base, seed=31):
    col = np.broadcast_to(base, g.P.shape) * grain(g, seed, 0.05)[..., None]
    return col * (1 + 0.10 * (vnoise(g.P, (1.6, 1.0, 2.8), seed + 1) - 0.5))[..., None]


def deck(g):
    if g.n[1] < 0.9:
        return alu(g)
    col = nonskid(g, NONSKID)
    d1 = float(g.z.max())
    if d1 < 17 and d1 > 1:                               # the sloping nose is bare plate
        col = alu(g)
    e = g.edge_distance()
    if d1 > 17:
        col[e < 0.22] = (alu(g))[e < 0.22]
    if 20 < d1 < 50:                                     # forecastle: vertical-replenishment circle and hatches
        r = np.hypot(g.z - 32.0, g.x)
        col[np.abs(r - 2.0) < 0.07] *= 1.9
        m = rect(g, g.z, g.x, 26.4, 27.9, -0.7, 0.7) & ~rect(g, g.z, g.x, 26.45, 27.85, -0.65, 0.65)
        col[m] *= 0.6
        col[lines(g, g.z, 3.0)] *= 0.93
    return col


PAD_D, PAD_R = 101.0, 3.9
MARK_W = 8.7                                             # half width between the side lines


def flight(g):
    """Laid out like the Key West photo: side lines, centreline, landing circle with its spot,
    a dashed line across and the small securing grid to port."""
    x, z = g.x, g.z
    col = nonskid(g, FLIGHT, 41)
    e = g.edge_distance()
    col[e < 0.3] = (np.broadcast_to(ALU * 0.8, g.P.shape))[e < 0.3]
    z0, z1 = b.DOOR_B[0] + 2.2, b.LENGTH - 1.3
    t = 0.10
    ins = (z > z0) & (z < z1) & (np.abs(x) < 11.0)
    tie = (np.abs((x / 1.6) - np.round(x / 1.6)) * 1.6 < 0.09) & (np.abs((z / 1.6) - np.round(z / 1.6)) * 1.6 < 0.09)
    col[tie & ins] *= 0.62
    mark = np.zeros(x.shape, bool)
    for s in (1, -1):
        mark |= (np.abs(x - s * MARK_W) < t) & (z > b.DOOR_B[0] + 0.6) & (z < z1)
        mark |= (np.abs(x - s * 5.0) < t * 0.7) & (z > z0) & (z < PAD_D - PAD_R)          # inner guide lines
    for zz in (z0, z1):
        mark |= (np.abs(z - zz) < t) & (np.abs(x) < MARK_W + t)
    mark |= (np.abs(x) < t) & (z > b.DOOR_B[0] + 0.3) & (z < z1)                            # centreline
    dash = ((x + 50.05) % 0.9) < 0.6
    mark |= (np.abs(z - (PAD_D + 4.6)) < t) & (np.abs(x) < 10.6) & dash
    r = np.hypot(z - PAD_D, x)
    mark |= np.abs(r - PAD_R) < 0.13
    mark |= r < 0.42
    # securing grid: a dark plate in a white frame
    gd, gw = 113.4, 5.4
    fr = rect(g, z, x, gd - 2.0, gd + 2.0, gw - 1.7, gw + 1.7)
    inner = rect(g, z, x, gd - 1.86, gd + 1.86, gw - 1.56, gw + 1.56)
    mark |= fr & ~inner
    col[inner] *= 0.7
    rr = np.hypot(z - gd, x - gw)
    col[rr < 0.8] = FLIGHT * 1.45
    col[mark & (vnoise(g.P, 0.35, 43) > 0.12)] = WHITE * 0.95
    # elevator hatch to starboard, flush
    hm = rect(g, z, x, 107.4, 114.0, -8.2, -3.6)
    col[hm & ~rect(g, z, x, 107.45, 113.95, -8.15, -3.65)] *= 0.6
    return col


def roof(g):
    col = nonskid(g, ROOF, 51)
    e = g.edge_distance()
    col[e < 0.35] *= 1.12
    if float(g.y.mean()) > b.ROOF + 1:                   # mast house: the turbine and diesel uptakes
        for d0, d1, w0, w1 in ((58.6, 60.4, -2.2, 2.2), (61.2, 63.8, -2.5, -0.3), (61.2, 63.8, 0.3, 2.5)):
            m = rect(g, g.z, g.x, d0, d1, w0, w1)
            col[m] = DARK
            col[m & lines(g, g.x, 0.28)] = DARK * 1.7
        return col
    for d0, d1, w0, w1 in ((68.0, 70.0, 1.5, 3.5), (68.0, 70.0, -3.5, -1.5), (72.0, 73.2, -0.6, 0.6)):
        m = rect(g, g.z, g.x, d0, d1, w0, w1)
        col[m & ~rect(g, g.z, g.x, d0 + 0.05, d1 - 0.05, w0 + 0.05, w1 - 0.05)] *= 0.65
    return col


# ── deckhouse ───────────────────────────────────────────────────────────────────
WIN = (16.75, 17.85)                                     # bridge windows


def house(g):
    n = g.n
    col = alu(g)
    lo, hi = float(g.y.min()), float(g.y.max())
    s0, s1 = float(g.chart.smin), max(v[0] for v in g.chart.st.values())
    mast_house = lo > b.ROOF - 0.1
    k = abs(float(g.chart.ev[1]))
    if mast_house:
        if abs(n[0]) > 0.8:                              # engine-room louvres
            for i in range(4):
                sgn = 1.0 if g.chart.eu[2] > 0 else -1.0
                off = float(g.s.flat[0] - sgn * g.z.flat[0] / abs(g.chart.eu[2]))
                c = sgn * (55.8 + i * 1.2) + off
                r = pane(g, col, c - 0.4, c + 0.4, 19.4, 21.5, glass=False)
                col[r & lines(g, g.t, 0.19)] = ALU * 0.5
        return relief(g, col, lift=0.08)
    if n[2] < -0.9:                                      # bridge front: six panes
        for i in range(6):
            c = (i - 2.5) * 1.22
            pane(g, col, c - 0.53, c + 0.53, *WIN)
        for i in range(4):                               # small lights and a door below
            pane(g, col, -1.2 + i * 0.4, -1.0 + i * 0.4, 13.4, 13.6, glass=False, frame=False)
        outline(g, col, 2.4, 3.4, 11.3, 13.2)
    elif n[2] < -0.25:                                   # shoulders: three panes by the corner, two aft
        near_low = float(g.s[(g.z < g.z.min() + 3)].mean()) < (s0 + s1) / 2       # which end is the bow
        def cu(q):
            # q metres from the forward window corner
            f = g.s[np.unravel_index(np.argmin(np.abs(g.z - corner_z(g)) + np.abs(g.y - 17.3) * 3), g.s.shape)]
            return f + q if near_low else f - q
        for q in (0.75, 1.97, 3.19):
            pane(g, col, cu(q) - 0.53, cu(q) + 0.53, *WIN)
        for q in (5.6, 6.8):
            pane(g, col, cu(q) - 0.53, cu(q) + 0.53, *WIN)
    elif abs(n[0]) > 0.9:                                # sides
        sgn = 1.0 if g.chart.eu[2] > 0 else -1.0
        off = float(g.s.flat[0] - sgn * g.z.flat[0] / abs(g.chart.eu[2]))
        def pos(d):
            return sgn * d / abs(g.chart.eu[2]) + off
        for d, h, w in ((54.3, 17.3, 0.45), (55.8, 17.35, 0.3), (57.0, 17.35, 0.3), (59.8, 14.95, 0.4), (61.1, 14.95, 0.4),
                        (62.4, 14.95, 0.4), (70.9, 15.0, 0.4), (72.2, 15.0, 0.4)):
            pane(g, col, pos(d) - w, pos(d) + w, h - 0.3, h + 0.3)
        for d in (58.2, 73.6):                           # watertight doors on the walkway
            outline(g, col, pos(d) - 0.45, pos(d) + 0.45, 11.95, 13.95, 0.6)
        for d, h0, h1 in ((65.0, 12.2, 18.3), (77.0, 12.2, 18.3)):       # cable runs
            m = rect(g, g.s, g.t, pos(d) - 0.05, pos(d) + 0.05, -1e4, 1e4) & (g.y > h0) & (g.y < h1)
            col[m] *= 0.78
    elif abs(n[0]) > 0.4 and n[2] > 0.3:                 # aft corners: the flight control windows
        mid = (s0 + s1) / 2
        pane(g, col, mid - 0.85, mid - 0.1, 16.7, 17.7)
        pane(g, col, mid + 0.1, mid + 0.85, 16.7, 17.7)
        pane(g, col, mid - 0.5, mid + 0.6, 14.3, 15.5, glass=False)
        outline(g, col, mid - 0.45, mid + 0.45, 11.95, 13.95, 0.6)
    elif n[2] > 0.8:                                     # hangar front: lights over the doors
        m = (np.abs(g.y - 18.1) < 0.09) & (np.abs(g.x / 0.9 - np.round(g.x / 0.9)) * 0.9 < 0.09) & (np.abs(g.x) < 6.8)
        col[m] = DARK * 1.6
    return relief(g, col, lift=0.08)


def corner_z(g):
    """Station of the bridge front's corner at window height."""
    f = (17.3 - b.FRONT_B[1]) / (b.FRONT_T[1] - b.FRONT_B[1])
    return b.lerp(b.FRONT_B[0], b.FRONT_T[0], f)


# ── the rest ────────────────────────────────────────────────────────────────────
def mast(g):
    return relief(g, alu(g, np.array([128.0, 131, 131]), blotch=0.4), lift=0.08)


def cone(g):
    col = alu(g, np.array([176.0, 184, 190]), plate=(9.0, 9.0), blotch=0.3)
    return col


def fitting(g):
    return relief(g, alu(g, np.array([140.0, 142, 140]), plate=(9.0, 9.0), blotch=0.5), lift=0.10)


def gun(g):
    col = alu(g, np.array([144.0, 151, 156]), plate=(9.0, 9.0), blotch=0.25)
    if g.n[2] < -0.25 and b.GUN_D - 3 < float(g.z.mean()) < b.GUN_D and abs(g.n[0]) < 0.3:        # the barrel's slot
        m = rect(g, g.x, g.t, -0.3, 0.3, float(g.t.min()) + 0.12, float(g.t.max()) - 1.2)
        col[m] = DARK
    return relief(g, col, lift=0.10)


def launcher(g):
    col = alu(g, np.array([196.0, 199, 197]), plate=(9.0, 9.0), blotch=0.25)
    if g.n[2] < -0.9:                                    # the 11 cells
        col *= 0.8
        for u, left in b.ram_cells():
            r = np.hypot(g.x - left, g.y - (b.RAM_TRUN + u))
            col[r < 0.13] = np.array([44.0, 46, 50])
            col[(r >= 0.13) & (r < 0.17)] *= 0.7
    return relief(g, col, lift=0.08)


def ssmm(g):
    """The Hellfire module: plated house, 24 cells with yellow rims in a dark well on top."""
    col = alu(g, np.array([176.0, 181, 182]), plate=(9.0, 9.0), blotch=0.25)
    if g.n[1] > 0.9 and float(g.y.mean()) > b.DECK_F + b.SSMM['h'] - 0.05:
        col = np.broadcast_to(np.array([74.0, 78, 80]), g.P.shape) * grain(g, 81, 0.03)[..., None]
        for d, w in b.ssmm_cells():
            u, v = np.abs(g.z - d), np.abs(g.x - w)
            col[(u < 0.22) & (v < 0.26)] = np.array([150.0, 154, 152])
            col[(u < 0.17) & (v < 0.21)] = np.array([198.0, 196, 184])          # the frangible cover
            col[((u < 0.03) | (v < 0.03)) & (u < 0.17) & (v < 0.21)] *= 0.72    # scored to break
        return col
    return relief(g, col, lift=0.10)


def lid(g):
    col = alu(g, np.array([170.0, 176, 177]), plate=(9.0, 9.0), blotch=0.2)
    if g.n[1] > 0.9:
        edge = (g.z - b.SSMM['d0'] < 0.3) | (b.SSMM['d1'] - g.z < 0.3)
        col[edge] = np.where((((g.x + g.z) % 0.6) < 0.3)[..., None], YELLOW, DARK)[edge]
        col[np.abs(np.abs(g.x) - 0.85) < 0.05] *= 0.7
        col[np.abs((g.z - 23.6) / 0.9 - np.round((g.z - 23.6) / 0.9)) * 0.9 < 0.05] *= 0.8
    return relief(g, col, lift=0.06)


def canister(g):
    """An NSM canister: pale grey tube with hoist bands, a dark-rimmed frangible cap at the muzzle."""
    col = alu(g, np.array([186.0, 191, 190]), plate=(9.0, 9.0), blotch=0.2)
    e = math.radians(b.NSM_ELEV)
    if abs(g.n[2]) < 0.2 and abs(abs(g.n[0]) - math.cos(e)) < 0.05:             # an end
        c = g.P.reshape(-1, 3).mean(0)
        r = np.linalg.norm(g.P - c, axis=-1)
        col[r > b.NSM_R * 0.80] *= 0.55
        col[np.abs(r - b.NSM_R * 0.45) < 0.03] *= 0.75
        return col
    d = float(g.z.mean())
    s = 1 if d < 38 else -1
    along = s * g.x * math.cos(e) + (g.y - b.DECK_F - b.NSM_FOOT - 0.35) * math.sin(e)
    for t in (-1.95, -0.5, 0.5, 1.95):
        col[np.abs(along - t) < 0.07] *= 0.62
    col[np.abs(along - 1.62) < 0.06] = YELLOW
    return col


def door(g):
    """Roller shutter: white slats, black and yellow hazard sill."""
    k = np.floor(g.t / 0.28)
    col = np.broadcast_to(np.array([206.0, 210, 212]), g.P.shape) * (0.985 + 0.02 * (k % 2))[..., None]
    col[lines(g, g.t, 0.28)] *= 0.88
    col *= grain(g, 61, 0.012)[..., None]
    sill = g.y < b.FLIGHT + 0.5
    stripe = ((g.x * 1.0 + g.y) % 0.7) < 0.35
    col[sill] = np.where(stripe[..., None], YELLOW, DARK)[sill]
    return col


def ramp(g):
    if abs(g.n[0]) > 0.6 and (g.n[0] < 0):               # outside: flush plate with its frame
        return relief(g, alu(g), lift=-0.30)
    col = nonskid(g, NONSKID * 1.1, 65)
    if abs(g.n[0]) > 0.6:
        col[lines(g, g.t, 0.5)] *= 1.35                  # cleats across the ramp
    return col


def hangar(g):
    if g.n[1] > 0.9:
        col = nonskid(g, NONSKID, 71)
        for s in (0,):
            col[np.abs(g.x) < 0.09] = WHITE * 0.85
        return col
    col = np.broadcast_to(INNER, g.P.shape) * grain(g, 72)[..., None]
    if g.n[1] < -0.9:
        col = col * 0.8
        col[lines(g, g.z, 2.0)] *= 0.7
        lamp = (np.abs(np.abs(g.x) - 3.5) < 0.2) & ((g.z % 4.0) < 1.6)
        col[lamp] = np.array([240.0, 240, 226])
        return col
    col[lines(g, g.s, 2.0)] *= 0.82                      # frames
    col[g.y < b.FLIGHT + 1.2] *= 0.86
    return col


def bay(g):
    f = 0.92 + 0.08 * vnoise(g.P, (2, 2, 3), 74)
    if g.n[1] > 0.9:
        col = np.broadcast_to(np.array([96.0, 99, 102]), g.P.shape) * f[..., None]
        col[(np.abs(g.x / 1.5 - np.round(g.x / 1.5)) * 1.5 < 0.14) & (np.abs(g.z / 1.5 - np.round(g.z / 1.5)) * 1.5 < 0.14)] *= 0.6
        for lane in (-6.0, 0.0, 6.0):                    # four vehicle lanes
            col[(np.abs(g.x - lane) < 0.14) & (g.z > b.BAY['d0'] + 1) & (g.z < b.BAY['d1'] - 1)] = YELLOW * 0.9
        return col
    col = np.broadcast_to(INNER * 0.94, g.P.shape) * f[..., None]
    if g.n[1] < -0.9:
        col = col * 0.8
        col[(np.abs(np.abs(g.x) - 5.5) < 0.25) & ((g.z % 5.0) < 2.0)] = np.array([240.0, 240, 226])
        return col
    col[lines(g, g.s, 2.4)] *= 0.78
    col[g.y < b.BAY['h0'] + 1.3] *= 0.85
    return col


def container(g):
    d = float(g.z.mean())
    i = min(range(3), key=lambda k: abs(sum(b.CONTAINERS[k]) / 2 - d))
    base = (np.array([186.0, 188, 184]), np.array([104.0, 114, 104]), np.array([186.0, 188, 184]))[i]
    col = np.broadcast_to(base, g.P.shape) * grain(g, 77)[..., None]
    if abs(g.n[1]) < 0.5:
        k = np.floor(g.s / 0.25)
        col = col * (1 - 0.10 * (k % 2))[..., None]      # corrugations
    e = g.edge_distance()
    col[e < 0.14] = base * 0.8
    return col


def recess(g):
    return alu(g, ALU * 0.5, blotch=0.5)


def gunmetal(g):
    return relief(g, alu(g, np.array([118.0, 122, 124]), plate=(9.0, 9.0), blotch=0.4), lift=0.12)


def rail_alpha(g):
    """Stanchions and three wires; everything between is cut out."""
    lo, hi = float(g.y.min()), float(g.y.max())
    t = np.floor((g.t - g.chart.tmin) * g.D)
    H = int(round((max(v[1] for v in g.chart.st.values()) - g.chart.tmin) * g.D))
    wires = (t == H - 1) | (t == H - 2) | (t == H * 2 // 3) | (t == H // 3)
    x = np.floor((g.s - g.chart.smin) * g.D).astype(int)
    W = int(round((max(v[0] for v in g.chart.st.values()) - g.chart.smin) * g.D))
    n = max(1, int(round(W / (1.6 * g.D))))
    post = np.zeros(x.shape, bool)
    for k in range(n + 1):
        c = min(W - 2, int(round(k * (W - 2) / n)))
        post |= (x == c) | (x == c + 1)
    return (wires | post) & (t < H)


def net_alpha(g):
    x = np.floor((g.s - g.chart.smin) * g.D).astype(int)
    y = np.floor((g.t - g.chart.tmin) * g.D).astype(int)
    step = int(1.6 * g.D)
    W = int(round((max(v[0] for v in g.chart.st.values()) - g.chart.smin) * g.D))
    H = int(round((max(v[1] for v in g.chart.st.values()) - g.chart.tmin) * g.D))
    along, across, L, A = (x, y, W, H) if W > H else (y, x, H, W)
    frame = (along % step < 2) | (across < 2) | (across >= A - 2) | (along >= L - 2)
    return frame, frame | (x % 4 == 0) | (y % 4 == 0)


SHADERS = {"hull": hull, "under": under, "wet": wet, "deck": deck, "flight": flight, "house": house, "roof": roof,
           "mast": mast, "cone": cone, "fitting": fitting, "gun": gun, "launcher": launcher, "door": door, "ramp": ramp,
           "hangar": hangar, "bay": bay, "container": container, "recess": recess, "ssmm": ssmm, "lid": lid, "canister": canister, "gunmetal": gunmetal}


def paint(atlas, out_path):
    W, H = atlas.W, atlas.H
    img = np.zeros((H, W, 4), float)
    img[..., :3] = ALU
    img[..., 3] = 255
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (150, 150, 145, 255))
            continue
        g = Grid(c, c.D)
        out = img[c.y:c.y + c.h, c.x:c.x + c.w]
        if c.mat == "rail":
            out[..., :3] = ALU * 1.05
            out[..., 3] = np.where(rail_alpha(g), 255, 0)
        elif c.mat == "net":
            frame, a = net_alpha(g)
            out[..., :3] = np.where(frame[..., None], ALU * 0.95, np.array([70.0, 73, 74]))
            out[..., 3] = np.where(a, 255, 0)
        else:
            out[..., :3] = SHADERS[c.mat](g)
            out[..., 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_path)
