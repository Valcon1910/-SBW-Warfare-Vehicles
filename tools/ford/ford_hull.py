"""
Hull, flight deck, sponsons, hangar, elevators and underwater gear of the Ford carrier.

Plan lines come from two straight-down photos rectified onto one metre grid (seaforces.org 030 and
143). The photo axis lies 0.78 degrees off the ship's: with that taken out the stern matches the
head-on stern photo and the landing area lies at 8.9 degrees. Heights come from the starboard
profile photo (141) and the stern photo (066).
"""
from ford_mesh import *  # noqa: F401,F403

FLIGHT = 20.0                  # flight deck
WALK = 18.2                    # catwalks along the deck edge
EDGE = 17.6                    # underside of the catwalks, top of the flared hull
HANGAR_H = (6.0, 16.2)         # hangar deck and ceiling (see PLAN.md: 1.4 m lower than the real one)
HULL_W = 20.4                  # half-breadth amidships (41 m at the waterline)
CAT = 1.6                      # width of the catwalks
TRANSOM = 326.5

# deck edge from the bow aft, (d, w)
PORT = [(0.5, 11.9), (72.0, 18.3), (104.0, 41.6), (128.0, 41.6), (149.0, 36.8), (219.0, 36.8), (226.0, 40.2), (244.0, 40.2),
        (250.0, 38.2), (254.5, 38.2), (254.5, HULL_W), (281.5, HULL_W), (281.5, 38.2), (295.0, 38.2), (303.0, 33.9), (303.0, 17.8),
        (327.3, 16.2)]
STBD = [(0.5, -11.9), (72.0, -18.3), (91.0, -37.5), (133.0, -37.5), (133.0, -HULL_W), (160.0, -HULL_W), (160.0, -37.5),
        (211.0, -37.5), (211.0, -HULL_W), (237.0, -HULL_W), (237.0, -37.5), (316.0, -37.5), (316.0, -24.2), (324.3, -24.2)]
RAMP = [(331.6, 15.8), (328.6, -24.2)]                   # the round-down over the stern
RAMP_H = 19.1

# landing area centreline and the four catapults (start aft, end forward)
LANDING = ((329.0, -7.2), (88.0, 30.3))
CATS = [((104.0, -17.4), (3.0, -7.5)), ((104.0, 4.1), (3.0, 7.5)), ((196.0, 21.3), (90.0, 29.8)), ((215.0, 33.4), (109.0, 32.0))]
JBDS = [(121.0, 126.0, -25.0, -13.7), (121.5, 126.5, -1.9, 9.4), (213.5, 218.5, 13.8, 25.1), (232.8, 237.8, 26.4, 37.7)]
JBD_DEPTH = 0.55
JBD_OPEN = 50.0

# aircraft elevators: (d0, d1, side); hangar openings (d0, d1) behind them
ELEVATORS = [(133.0, 160.0, -1), (211.0, 237.0, -1), (254.5, 281.5, 1)]
ELEV_OUT = (-37.5, -37.5, 38.2)
DOOR_W, DOOR_TOP, DOOR_CUT = 12.8, 15.8, 2.0             # half length, head and cut corners of an opening: 17 blocks, for a J-16
HANGAR = dict(d0=96.0, d1=292.0, w=16.5)
DOOR_PLANE = 18.4                                         # the sliding doors run between hull and hangar wall

# arresting wires: port sheave, starboard sheave
WIRES = [((245.0, 23.1), (239.5, -10.8)), ((258.5, 21.0), (253.0, -13.2)), ((271.0, 18.8), (265.5, -15.4))]

# stern openings and platforms
FANTAIL = dict(d0=316.5, h0=9.5, h1=16.5, w0=-13.2, w1=13.5)
AFT_PORT = dict(d0=303.0, d1=TRANSOM, w0=16.8, w1=33.7, h=17.5, low=12.0)
AFT_STBD = dict(d0=316.0, d1=TRANSOM, w0=-38.6, w1=-22.6, h=17.5, low=12.0)

# ── hull lines: half-breadths by station ─────────────────────────────────────────
#        d     w@17.6 w@12  w@5   w@0   bilge(h, w)      bottom(h, w)
LINES = [(30.0, 14.5, 8.6, 5.6, 4.6, (-8.0, 3.6), (-12.0, 1.2)),
         (50.0, 16.3, 13.0, 10.8, 9.8, (-8.5, 8.0), (-12.0, 3.5)),
         (72.0, 18.3, 17.2, 16.0, 15.0, (-9.0, 13.2), (-12.0, 8.5)),
         (100.0, HULL_W, HULL_W, 19.8, 19.2, (-9.5, 17.6), (-12.0, 13.0)),
         (130.0, HULL_W, HULL_W, HULL_W, HULL_W, (-9.8, 19.2), (-12.0, 15.5)),
         (245.0, HULL_W, HULL_W, HULL_W, HULL_W, (-9.8, 19.2), (-12.0, 15.5)),
         (285.0, HULL_W, HULL_W, HULL_W, 19.2, (-5.2, 16.5), (-7.6, 11.0)),
         (TRANSOM, 16.8, 16.8, 16.2, 13.6, (-0.5, 12.0), (-0.9, 9.5))]
STEM = [(0.5, EDGE, 11.9), (9.5, 12.0, 0.0), (14.5, 5.0, 0.0), (16.5, 0.0, 0.0), (17.0, -8.0, 0.0), (20.0, -12.0, 0.0)]


def column(line):
    d, a, b, c, w0, bilge, bottom = line
    return [(d, EDGE, a), (d, 12.0, b), (d, 5.0, c), (d, 0.0, w0), (d, *bilge), (d, *bottom)]


def hull_w(d, row):
    return interp([(l[0], column(l)[row][2]) for l in LINES], d)


def build_hull():
    """The hull proper. Above the 5 m line the sponsons cover it from d = 100 to 285."""
    m = Mesh()
    cols = [STEM] + [column(l) for l in LINES]
    face(m, [STEM[0], mirror(STEM[0]), STEM[1]], (-1, -0.5, 0))                      # under the bow
    for n, (a, b) in enumerate(zip(cols, cols[1:])):
        for k in range(5):
            if 100 <= a[0][0] < 285 and k < 2 or a[0][0] >= 285 and k < 1:
                continue
            q = [a[k], b[k], b[k + 1], a[k + 1]]
            if n == 0 and k == 0:
                q = [a[0], b[0], b[1], a[1]]
            for t in flat(q):
                both(m, t, (-0.2 if n == 0 else 0.0, -0.3 if k == 0 else -0.6 if k == 4 else 0, 1))
        if n:
            face(m, [a[5], b[5], mirror(b[5]), mirror(a[5])], (0, -1, 0))
        else:
            face(m, [a[5], b[5], mirror(b[5])], (0, -1, 0))
    return m


def build_bulb():
    m = Mesh()
    n = 10
    rings = []
    for d, r, h in ((7.0, 0.5, -7.6), (7.9, 1.9, -7.9), (10.5, 3.0, -8.3), (16.0, 3.5, -8.5), (26.0, 3.4, -8.6), (44.0, 2.6, -9.0)):
        rings.append([(d, h + r * 1.05 * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)])
    solid(m, rings, caps=(True, False))
    return m


# ── sponsons: what carries the flight deck outside the hull ──────────────────────────
def sponson(m, side, st, caps=(True, True)):
    """Stations (d, outer w, top h, foot of the outer wall, inner w, inner h), widths unsigned."""
    ring = [[(d, top, side * wo), (d, hv, side * wo), (d, hi, side * wi)] for d, wo, top, hv, wi, hi in st]
    for a, b in zip(ring, ring[1:]):
        if a[0][0] == b[0][0]:                                                       # a step in the outline
            continue
        for t in flat([a[0], b[0], b[1], a[1]]):
            face(m, t, (0, 0, side))
        for t in flat([a[1], b[1], b[2], a[2]]):
            face(m, t, (0, -1, side * 0.4))
    for r, on, out in ((ring[0], caps[0], -1), (ring[-1], caps[1], 1)):
        if on:
            face(m, [r[0], r[1], r[2], (r[2][0], r[0][1], r[2][2])], (out, 0, 0))
    for a, b in zip(ring, ring[1:]):                                                 # the end walls of a step
        if a[0][0] == b[0][0]:
            lo, hi = (a, b) if abs(a[0][2]) < abs(b[0][2]) else (b, a)
            way = (-1 if hi is b else 1, 0, 0)
            face(m, [lo[0], hi[0], hi[1], lo[1]], way)
            face(m, [lo[1], hi[1], lo[2]], way)


def at(line, d):
    return interp([(a[0], abs(a[1])) for a in line], d)


def build_sponsons():
    m = Mesh()
    c = CAT
    w91 = hull_w(91, 0)
    # starboard: bow flare to elevator 1, between the elevators, aft of elevator 2
    sponson(m, -1, [(72, 18.3 + c, EDGE, EDGE - 0.1, 18.3, 16.5), (91, 37.5 + c, EDGE, 14.6, w91, 8.0), (100, 37.5 + c, EDGE, 14.6, 19.8, 5.0),
                    (133, 37.5 + c, EDGE, 14.6, HULL_W, 5.0)], caps=(False, True))
    sponson(m, -1, [(160, 37.5 + c, EDGE, 14.6, HULL_W, 5.0), (211, 37.5 + c, EDGE, 14.6, HULL_W, 5.0)])
    sponson(m, -1, [(237, 37.5 + c, EDGE, 14.6, HULL_W, 5.0), (285, 37.5 + c, EDGE, 13.0, HULL_W, 5.0), (316, 37.5 + c, EDGE, 12.0, hull_w(316, 2), 6.0),
                    ], caps=(True, True))
    a = AFT_STBD
    sponson(m, -1, [(316, 38.6, a['h'], a['low'], hull_w(316, 2), 6.0), (TRANSOM, 38.6, a['h'], a['low'], 16.5, 8.0)], caps=(False, False))
    # port: the angled deck forward of elevator 3
    sponson(m, 1, [(72, 18.3, FLIGHT, EDGE - 0.1, 18.3, 16.5), (91, at(PORT, 91), FLIGHT, 16.0, w91, 9.0), (100, at(PORT, 100), FLIGHT, 15.3, 19.8, 5.0), (104, 41.6, FLIGHT, 15.0, 19.9, 5.0),
                   (128, 41.6, FLIGHT, 15.0, HULL_W, 5.0), (149, 36.8, FLIGHT, 15.0, HULL_W, 5.0), (149, 36.8 + c, EDGE, 15.0, HULL_W, 5.0),
                   (219, 36.8 + c, EDGE, 15.0, HULL_W, 5.0), (226, 40.2 + c, EDGE, 15.0, HULL_W, 5.0), (244, 40.2 + c, EDGE, 15.0, HULL_W, 5.0),
                   (250, 38.2 + c, EDGE, 15.0, HULL_W, 5.0), (254.5, 38.2 + c, EDGE, 15.0, HULL_W, 5.0)], caps=(False, True))
    sponson(m, 1, [(281.5, 38.2 + c, EDGE, 14.2, HULL_W, 5.0), (295, 38.2 + c, EDGE, 12.8, hull_w(295, 2), 5.0), (303, 33.9 + c, EDGE, 12.0, hull_w(303, 2), 5.5)])
    a = AFT_PORT
    sponson(m, 1, [(303, 33.7, a['h'], a['low'], hull_w(303, 2), 5.5), (TRANSOM, 33.7, a['h'], a['low'], 16.5, 8.0)], caps=(False, False))
    return m


# ── flight deck ─────────────────────────────────────────────────────────────────
def deck_outline():
    return PORT + STBD[::-1]


def rect(d0, d1, w0, w1):
    return [(d0, w0), (d1, w0), (d1, w1), (d0, w1)]


def build_flightdeck():
    m = Mesh()
    deck_plate(m, deck_outline(), FLIGHT, [rect(*j) for j in JBDS])
    return m


def build_ramp():
    """The white round-down at the stern and what holds it."""
    m = Mesh()
    a, b = PORT[-1], STBD[-1]
    p, s = RAMP
    top = [(a[0], FLIGHT, a[1]), (b[0], FLIGHT, b[1]), (s[0], RAMP_H, s[1]), (p[0], RAMP_H, p[1])]
    for t in flat(top):
        face(m, t, (0, 1, 0))
    return m


def build_deck_edges():
    """Deck edge walls, catwalks with their outer plates, the bow's front plate and the stern lip."""
    m = Mesh()
    f = STBD[0]
    face(m, [(0.5, FLIGHT, 11.9), (0.5, FLIGHT, f[1]), (0.5, EDGE, f[1]), (0.5, EDGE, 11.9)], (-1, 0, 0))
    for side, pts in ((1, PORT), (-1, STBD)):
        for a, b in zip(pts, pts[1:]):
            if a[0] == b[0]:                     # ends of the elevator bays and of the aft platforms
                aft = a[0] in (281.5, 160.0, 237.0)
                face(m, [(a[0], FLIGHT, a[1]), (b[0], FLIGHT, b[1]), (b[0], EDGE, b[1]), (a[0], EDGE, a[1])], (-1 if aft else 1, 0, 0))
                continue
            if side == 1 and 72 <= a[0] < 149:   # nets there: the wall is the sponson's
                continue
            foot = EDGE if abs(a[1]) > 25 or a[0] < 90 else (HANGAR_H[1] if abs(a[1]) == HULL_W else AFT_PORT['h'])
            face(m, [(a[0], FLIGHT, a[1]), (b[0], FLIGHT, b[1]), (b[0], foot, b[1]), (a[0], foot, a[1])], (0, 0, side))
    for side, run, under in catwalks():
        out = [(d, w + side * CAT) for d, w in run]
        for (a, b), (oa, ob) in zip(zip(run, run[1:]), zip(out, out[1:])):
            face(m, [(a[0], WALK, a[1]), (b[0], WALK, b[1]), (ob[0], WALK, ob[1]), (oa[0], WALK, oa[1])], (0, 1, 0))
            face(m, [(oa[0], WALK + 0.35, oa[1]), (ob[0], WALK + 0.35, ob[1]), (ob[0], EDGE, ob[1]), (oa[0], EDGE, oa[1])], (0, 0, side))
            face(m, [(oa[0], WALK + 0.35, oa[1] - side * 0.05), (ob[0], WALK + 0.35, ob[1] - side * 0.05), (ob[0], WALK, ob[1] - side * 0.05), (oa[0], WALK, oa[1] - side * 0.05)], (0, 0, -side))
            if under:
                face(m, [(a[0], EDGE, a[1]), (b[0], EDGE, b[1]), (ob[0], EDGE, ob[1]), (oa[0], EDGE, oa[1])], (0, -1, 0))
        for (a, o), way in (((run[0], out[0]), -1), ((run[-1], out[-1]), 1)):
            e = way * 0.06                                   # clear of the sponson behind it
            face(m, [(a[0] + e, WALK + 0.35, a[1]), (o[0] + e, WALK + 0.35, o[1]), (o[0] + e, EDGE, o[1]), (a[0] + e, EDGE, a[1])], (way, 0, 0))
    # stern lip
    (pd, pw), (sd, sw) = RAMP
    a, b = PORT[-1], STBD[-1]
    face(m, [(pd, RAMP_H, pw), (sd, RAMP_H, sw), (sd, RAMP_H - 0.7, sw), (pd, RAMP_H - 0.7, pw)], (1, 0, 0))
    face(m, [(pd, RAMP_H - 0.7, pw), (sd, RAMP_H - 0.7, sw), (TRANSOM, EDGE, sw), (TRANSOM, EDGE, pw)], (0.4, -1, 0))
    face(m, [(a[0], FLIGHT, a[1]), (pd, RAMP_H, pw), (pd, RAMP_H - 0.7, pw), (TRANSOM, EDGE, pw), (a[0], EDGE, a[1])], (0, 0, 1))
    face(m, [(b[0], FLIGHT, b[1]), (sd, RAMP_H, sw), (sd, RAMP_H - 0.7, sw), (TRANSOM, EDGE, sw), (b[0], EDGE, b[1])], (0, 0, -1))
    return m


def catwalks():
    """(side, deck-edge points, underside open to view)."""
    def run(line, d0, d1):
        pts = [p for p in line if d0 < p[0] < d1]
        s = 1 if line is PORT else -1
        return [(d0, s * at(line, d0))] + pts + [(d1, s * at(line, d1))]
    aft_p = [(281.5, 38.2), (295.0, 38.2), (303.0, 33.9)]
    return [(1, run(PORT, 4.0, 72.0), True), (1, [(149.0, 36.8), (219.0, 36.8), (226.0, 40.2), (244.0, 40.2), (250.0, 38.2), (254.5, 38.2)], False), (1, aft_p, False),
            (-1, [(4.0, -at(STBD, 4.0)), (72.0, -18.3), (91.0, -37.5), (133.0, -37.5)], True),
            (-1, [(160.0, -37.5), (211.0, -37.5)], False), (-1, [(237.0, -37.5), (316.0, -37.5)], False)]


def build_rails():
    m = Mesh()
    e = 0.08
    for side, run, _ in catwalks():
        rail(m, [(d, WALK + 0.35, w + side * (CAT - e)) for d, w in run], (0, 0, side), 0.95)
    a, b = AFT_PORT, AFT_STBD
    rail(m, [(303.2, a['h'], a['w1'] - e), (TRANSOM - e, a['h'], a['w1'] - e)], (0, 0, 1))
    rail(m, [(TRANSOM - e, a['h'], a['w1'] - e), (TRANSOM - e, a['h'], a['w0'])], (1, 0, 0))
    rail(m, [(316.2, b['h'], b['w0'] + e), (TRANSOM - e, b['h'], b['w0'] + e)], (0, 0, -1))
    rail(m, [(TRANSOM - e, b['h'], b['w0'] + e), (TRANSOM - e, b['h'], -24.4)], (1, 0, 0))
    rail(m, [(330.4, 9.5, 11.4), (330.4, 9.5, -0.6)], (1, 0, 0))
    return m


def build_nets():
    """Safety nets: bow, angled deck, outer edge of every elevator, stern."""
    m = Mesh()

    def net(a, b, out, h=FLIGHT, reach=1.7):
        k = reach / math.hypot(*out)
        two_sided(m, [(a[0], h - 0.35, a[1]), (b[0], h - 0.35, b[1]), (b[0] + out[0] * k, h - 0.1, b[1] + out[1] * k),
                      (a[0] + out[0] * k, h - 0.1, a[1] + out[1] * k)], (0, 1, 0))
    net((0.5, 11.9), (0.5, -11.9), (-1, 0))
    net((73.5, 19.4), (104, 41.6), (-0.59, 0.81))
    net((104, 41.6), (128, 41.6), (0, 1))
    net((128, 41.6), (149, 36.8), (0.22, 0.97))
    net(RAMP[0], RAMP[1], (1, -0.075), RAMP_H)
    return m


# ── stern ───────────────────────────────────────────────────────────────────────
def build_stern():
    """The aft wall with the big fantail opening, the ends of both platforms and the two stages."""
    m = Mesh()
    d, f = TRANSOM, FANTAIL
    aft = (1, 0, 0)
    end = column(LINES[-1])
    rows = [(8.0, 16.5), (5.0, 16.2), (0.0, 13.6), end[4][1:], end[5][1:]]
    for (h1, w1), (h0, w0) in zip(rows, rows[1:]):
        face(m, [(d, h1, w1), (d, h1, -w1), (d, h0, -w0), (d, h0, w0)], aft)
    face(m, [(d, f['h0'], 16.5), (d, f['h0'], -16.5), (d, 8.0, -16.5), (d, 8.0, 16.5)], aft)
    face(m, [(d, f['h0'], 16.5), (d, f['h0'], f['w1']), (d, EDGE, f['w1']), (d, EDGE, 16.5)], aft)
    face(m, [(d, f['h0'], -16.5), (d, f['h0'], f['w0']), (d, EDGE, f['w0']), (d, EDGE, -16.5)], aft)
    face(m, [(d, f['h1'], f['w1']), (d, f['h1'], f['w0']), (d, EDGE, f['w0']), (d, EDGE, f['w1'])], aft)
    face(m, [(d, f['h1'], f['w1']), (d, f['h1'], 3.4), (d, 14.5, 3.4), (d, 14.5, f['w1'])], aft)      # lower port half of the opening
    for c, w in ((1.6, f['w1']), (-1.6, f['w0'])):                                                    # cut corners
        top = 14.5 if c > 0 else f['h1']
        face(m, [(d, top, w), (d, top, w - c), (d, top - 1.6, w)], aft)
    for w_out, h in ((33.7, AFT_PORT['h']), (-38.6, AFT_STBD['h'])):
        s = 1 if w_out > 0 else -1
        face(m, [(d, h, w_out), (d, h, s * 16.5), (d, 8.0, s * 16.5), (d, 12.0, w_out)], aft)
    # boat and mooring stage, and the starboard gun platform
    solid(m, [[(d, h, w0), (d, h, w1), (d1, h, w1), (d1, h, w0)] for h, d1, w0, w1 in ((5.6, d + 1.5, 0.2, 10.2), (8.7, 330.5, -0.7, 11.5), (9.5, 330.5, -0.7, 11.5))])
    solid(m, [[(d, h, w0), (d, h, w1), (d1, h, w1), (d1, h, w0)] for h, d1, w0, w1 in ((6.6, d + 0.6, -18.5, -12.4), (10.2, 332.2, -21.8, -11.4), (11.2, 332.2, -21.8, -11.4))])
    return m


def build_fantail():
    m = Mesh()
    f, d1 = FANTAIL, TRANSOM
    d0, h0, h1, w0, w1 = f['d0'], f['h0'], f['h1'], f['w0'], f['w1']
    face(m, [(d0, h0, w0), (d0, h0, w1), (d0, h1, w1), (d0, h1, w0)], (1, 0, 0))
    face(m, [(d0, h0, w0), (d1, h0, w0), (d1, h0, w1), (d0, h0, w1)], (0, 1, 0))
    face(m, [(d0, h1, w0), (d1, h1, w0), (d1, h1, w1), (d0, h1, w1)], (0, -1, 0))
    face(m, [(d0, h0, w0), (d1, h0, w0), (d1, h1, w0), (d0, h1, w0)], (0, 0, 1))
    face(m, [(d0, h0, w1), (d1, h0, w1), (d1, h1, w1), (d0, h1, w1)], (0, 0, -1))
    return m


def build_fenders():
    """The black fenders of the stern gate and the yellow line-up light bar."""
    m = Mesh()
    for w0, top in ((3.2, 7.0), (-6.9, 8.3)):
        for k in range(4):
            box(m, TRANSOM + 1.6, TRANSOM + 2.2, 0.9, top, w0 + 1.75 * k - 0.22, w0 + 1.75 * k + 0.22, bottom=True)
        box(m, TRANSOM, TRANSOM + 1.6, top - 1.6, top - 1.0, w0 - 0.4, w0 + 5.7, bottom=True)
    return m


def build_droplight():
    m = Mesh()
    box(m, TRANSOM + 1.0, TRANSOM + 1.3, 4.0, EDGE + 0.4, -8.4, -7.9, bottom=True)
    return m


def build_platforms():
    """Decks of the aft platforms."""
    m = Mesh()
    for a, inner in ((AFT_PORT, 16.2), (AFT_STBD, -24.2)):
        w = a['w1'] if a is AFT_PORT else a['w0']
        s = 17.8 if a is AFT_PORT else -24.2
        face(m, [(a['d0'], a['h'], w), (TRANSOM, a['h'], w), (TRANSOM, a['h'], inner), (a['d0'], a['h'], s)], (0, 1, 0))
    return m


# ── hangar and elevators ────────────────────────────────────────────────────────────
def doors():
    """(centre d, side) of the hangar openings."""
    return [((a + b) / 2, s) for a, b, s in ELEVATORS]


def hole(c):
    return (c - DOOR_W, c + DOOR_W, HANGAR_H[0], DOOR_TOP, DOOR_CUT)


def build_bay_walls():
    """The hull side behind each elevator with its hangar opening, up to the flight deck."""
    m = Mesh()
    for (d0, d1, s), (c, _) in zip(ELEVATORS, doors()):
        wall(m, s * HULL_W, d0, d1, 5.0, HANGAR_H[1], s, [hole(c)])
        for d, x in ((d0, 0.3), (d1, -0.3)):                 # guide rails on the end walls
            box(m, *sorted((d, d + x)), 7.4, 18.4, *sorted((s * 24.6, s * 25.6)))
        # fender bulge along the waterline
        rings = [[(d0 - x, h, s * HULL_W), (d1 + x, h, s * HULL_W), (d1 + x - 4, h, s * (HULL_W + 1.5)), (d0 - x + 4, h, s * (HULL_W + 1.5))]
                 for h, x in ((1.8, 3.0), (4.2, 6.0))]
        solid(m, rings, caps=(True, True), skip=(0,))
    return m


def build_hangar():
    """One long hall: deck, ceiling, walls with the three openings and their reveals."""
    m = Mesh()
    d0, d1, w = HANGAR['d0'], HANGAR['d1'], HANGAR['w']
    h0, h1 = HANGAR_H
    face(m, [(d0, h0, w), (d1, h0, w), (d1, h0, -w), (d0, h0, -w)], (0, 1, 0))
    face(m, [(d0, h1, w), (d1, h1, w), (d1, h1, -w), (d0, h1, -w)], (0, -1, 0))
    face(m, [(d0, h0, w), (d0, h0, -w), (d0, h1, -w), (d0, h1, w)], (1, 0, 0))
    face(m, [(d1, h0, w), (d1, h0, -w), (d1, h1, -w), (d1, h1, w)], (-1, 0, 0))
    for s in (1, -1):
        wall(m, s * w, d0, d1, h0 - 0.3, h1, -s, [hole(c) for c, side in doors() if side == s])
    for c, s in doors():
        o = opening(*hole(c))
        mid = (c, 10.0)
        for a, b in zip(o, o[1:] + o[:1]):
            out = (mid[0] - (a[0] + b[0]) / 2, mid[1] - (a[1] + b[1]) / 2, 0)
            face(m, [(*a, s * w), (*b, s * w), (*b, s * HULL_W), (*a, s * HULL_W)], out)
    return m


def build_hangar_door(i, leaf):
    """One leaf (leaf -1 = forward, 1 = aft); slides away from the middle into the hull side."""
    c, s = doors()[i]
    m = Mesh()
    d0, d1 = sorted((c, c + leaf * DOOR_W))
    box(m, d0, d1, HANGAR_H[0] + 0.02, DOOR_TOP - 0.02, *sorted((s * (DOOR_PLANE - 0.25), s * (DOOR_PLANE + 0.25))), top=False)
    return m


ELEV_THICK = 1.3


def elevator_pivot(i):
    d0, d1, s = ELEVATORS[i]
    return P((d0 + d1) / 2, FLIGHT, (ELEV_OUT[i] + s * HULL_W) / 2)


def build_elevator(i):
    """The platform at flight deck level; the renderer lowers it by FLIGHT - HANGAR_H[0]."""
    m = Mesh()
    d0, d1, s = ELEVATORS[i]
    g = 0.08
    d0, d1, wi, wo = d0 + g, d1 - g, s * (HULL_W + 0.6), ELEV_OUT[i]
    top = [(d0, FLIGHT, wi), (d0, FLIGHT, wo), (d1, FLIGHT, wo), (d1, FLIGHT, wi)]
    low = [(d, FLIGHT - ELEV_THICK, w) for d, _, w in top]
    solid(m, [low, top], caps=(True, True))
    # the fingers that close the gap over the guide rails
    face(m, [(d0 + 1.0, FLIGHT, wi), (d1 - 1.0, FLIGHT, wi), (d1 - 1.0, FLIGHT, s * (HULL_W + g)), (d0 + 1.0, FLIGHT, s * (HULL_W + g))], (0, 1, 0))
    return m


def build_elevator_net(i):
    m = Mesh()
    d0, d1, s = ELEVATORS[i]
    w = ELEV_OUT[i]
    two_sided(m, [(d0, FLIGHT - 0.35, w), (d1, FLIGHT - 0.35, w), (d1, FLIGHT - 0.1, w + s * 1.5), (d0, FLIGHT - 0.1, w + s * 1.5)], (0, 1, 0))
    return m


# ── catapults, deflectors, wires ────────────────────────────────────────────────────
def build_jbd_pits():
    m = Mesh()
    for d0, d1, w0, w1 in JBDS:
        lo = FLIGHT - JBD_DEPTH
        face(m, [(d0, lo, w0), (d1, lo, w0), (d1, lo, w1), (d0, lo, w1)], (0, 1, 0))
        for a, b, out in (((d0, w0), (d0, w1), (1, 0, 0)), ((d1, w0), (d1, w1), (-1, 0, 0)), ((d0, w0), (d1, w0), (0, 0, 1)), ((d0, w1), (d1, w1), (0, 0, -1))):
            face(m, [(a[0], lo, a[1]), (b[0], lo, b[1]), (b[0], FLIGHT, b[1]), (a[0], FLIGHT, a[1])], out)
    return m


def jbd_pivot(i):
    d0, d1, w0, w1 = JBDS[i]
    return P(d0 + 0.1, FLIGHT, (w0 + w1) / 2)


def build_jbd(i):
    """A jet blast deflector lying flush in the deck; it swings up about its forward edge."""
    d0, d1, w0, w1 = JBDS[i]
    m = Mesh()
    g = 0.06
    box(m, d0 + g, d1 - g, FLIGHT - 0.2, FLIGHT, w0 + g, w1 - g, bottom=True)
    for k in range(4):                                       # hydraulic struts folded on its back
        w = lerp(w0 + 1.4, w1 - 1.4, k / 3)
        box(m, d0 + 0.8, d1 - 0.9, FLIGHT - 0.48, FLIGHT - 0.2, w - 0.14, w + 0.14, bottom=True, top=False)
    return m


def shuttle_pivot(i):
    (d, w), _ = CATS[i]
    return P(d, FLIGHT, w)


def build_shuttle(i):
    """The launch shuttle at its aft end: a low wedge with the launch-bar hook."""
    (d, w), _ = CATS[i]
    m = Mesh()
    solid(m, [[(d - 1.1, FLIGHT, w - 0.35), (d - 1.1, FLIGHT, w + 0.35), (d + 0.9, FLIGHT, w + 0.35), (d + 0.9, FLIGHT, w - 0.35)],
              [(d - 0.5, FLIGHT + 0.28, w - 0.22), (d - 0.5, FLIGHT + 0.28, w + 0.22), (d + 0.7, FLIGHT + 0.28, w + 0.22), (d + 0.7, FLIGHT + 0.28, w - 0.22)]],
          caps=(False, True))
    return m


def build_sheaves():
    m = Mesh()
    for a, b in WIRES:
        for d, w in (a, b):
            vprism(m, d, w, FLIGHT, FLIGHT + 0.3, 0.55, 0.4, n=8)
    return m


def wire_pivot(i, half):
    d, w = WIRES[i][half]
    return P(d, FLIGHT + 0.12, w)


def build_wire(i, half):
    """Half a wire, from its sheave to the middle; the renderer swings and stretches both to the hook."""
    a = WIRES[i][half]
    mid = mix(*WIRES[i], 0.5)
    m = Mesh()
    beam(m, (a[0], FLIGHT + 0.12, a[1]), (mid[0], FLIGHT + 0.12, mid[1]), 0.13)
    return m


# ── underwater ───────────────────────────────────────────────────────────────────
PROPS = [(296.0, 12.6, -8.4), (296.0, -12.6, -8.4), (308.0, 5.2, -7.6), (308.0, -5.2, -7.6)]
PROP_R, BLADES = 3.2, 5
RUDDERS = [(317.0, 5.2), (317.0, -5.2)]


def build_shafts():
    m = Mesh()
    for d, w, h in PROPS:
        start = 262.0 if abs(w) > 8 else 280.0
        tube(m, start, d - 0.8, h, w, 0.45, n=6, caps=(True, False))
        for s in (1, -1):                                    # V bracket
            top = (d - 4.0, interp([(262, -10.0), (326, -1.0)], d) + 0.8, w + s * 2.2)
            beam(m, (d - 3.0, h, w), top, 0.45)
    return m


def build_prop(i):
    d, w, h = PROPS[i]
    hand = 1 if w > 0 else -1
    m = Mesh()
    tube(m, d - 0.9, d + 0.7, h, w, 0.75, n=8)
    tube(m, d + 0.7, d + 2.0, h, w, 0.75, 0.1, n=8, caps=(False, True))
    for b in range(BLADES):
        a = 2 * math.pi * b / BLADES
        up, side = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))

        def pt(r, x, z):
            return (d + z, h + up[0] * r + side[0] * x, w + up[1] * r + side[1] * x)
        rows = [[pt(r, -c * math.cos(p) + sk, hand * c * math.sin(p)), pt(r, c * math.cos(p) + sk, -hand * c * math.sin(p))]
                for r, c, sk, p in ((0.6, 0.75, 0.0, 0.9), (1.9, 1.15, 0.25, 0.6), (PROP_R, 0.45, 0.75, 0.45))]
        for p, q in zip(rows, rows[1:]):
            for t in flat([p[0], p[1], q[1], q[0]]):
                two_sided(m, t, (1, 0, 0), 0.1)
    return m


def rudder_pivot(i):
    return P(RUDDERS[i][0], -5.0, RUDDERS[i][1])


def build_rudder(i):
    d, w = RUDDERS[i]
    m = Mesh()
    solid(m, [[(d - c * 0.35, h, w), (d - c * 0.05, h, w + t), (d + c * 0.65, h, w), (d - c * 0.05, h, w - t)]
              for h, c, t in ((-11.0, 5.6, 0.45), (-1.3, 7.0, 0.6))], caps=(True, True))
    return m
