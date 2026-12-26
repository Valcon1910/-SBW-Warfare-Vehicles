"""
Island, mast, deck-edge fittings and the weapons of the Ford carrier.

Heights and lengths off the starboard profile photo (seaforces.org 141: 7.42 px per metre at the
island), widths off the head-on photo 109 and the stern photo 066.
"""
from ford_mesh import *  # noqa: F401,F403
from ford_hull import FLIGHT, WALK, EDGE, AFT_PORT, AFT_STBD, CAT

CW = -28.0                     # the island's own centreline
BASE = dict(d0=244.0, d1=263.8, hw=5.6, h1=29.6)
MAST_D = 252.2


def tower(h, f, hw, sh, b, aw):
    """Six-sided tower section: a flat front and two aft faces 120 degrees apart, each for one radar array."""
    return [(f, h, CW + hw), (f, h, CW - hw), (sh, h, CW - hw), (b, h, CW - aw), (b, h, CW + aw), (sh, h, CW + hw)]


LOWER = [tower(29.6, 244.0, 5.6, 253.5, 264.4, 1.7), tower(30.8, 240.0, 6.7, 253.5, 264.6, 1.7), tower(36.4, 240.3, 6.6, 253.4, 263.6, 1.6), tower(39.8, 241.4, 6.0, 253.0, 262.6, 1.6)]
UPPER = [tower(39.8, 243.0, 5.4, 252.6, 262.0, 1.5), tower(45.6, 243.9, 4.8, 252.0, 259.6, 1.4)]


def build_island():
    m = Mesh()
    b = BASE
    ring = [(b['d0'], CW + b['hw']), (b['d0'], CW - b['hw']), (b['d1'], CW - b['hw']), (b['d1'], CW + b['hw'])]
    solid(m, [[(d, h, w) for d, w in ring] for h in (FLIGHT, b['h1'])], caps=(False, False))
    solid(m, LOWER, caps=(False, False))
    solid(m, UPPER, caps=(False, False))
    return m


def build_island_roofs():
    m = Mesh()
    b = BASE
    for ring in ([(b['d0'], b['h1'], CW + b['hw']), (b['d0'], b['h1'], CW - b['hw']), (b['d1'], b['h1'], CW - b['hw']), (b['d1'], b['h1'], CW + b['hw'])], LOWER[-1], UPPER[-1]):
        cap(m, ring, (0, 1, 0))
    return m


def radar_faces():
    """(quad corners low-left, low-right, top-right, top-left, outward) of the six flat arrays:
    the big S-band arrays on the lower tower, the small X-band ones on the upper."""
    out = []
    for lo, hi, half, t0, t1 in ((LOWER[1], LOWER[2], 2.75, 0.06, 0.98), (UPPER[0], UPPER[1], 1.3, 0.3, 0.86)):
        for a, b in ((0, 1), (2, 3), (4, 5)):
            c0, c1 = mix(lo[a], lo[b], 0.5), mix(hi[a], hi[b], 0.5)
            run = [q - p for p, q in zip(lo[a], lo[b])]
            n = math.hypot(run[0], run[2])
            run = [r / n for r in run]
            lean = [q - p for p, q in zip(c0, c1)]
            k = sum(x * r for x, r in zip(lean, run))
            lean = [x - k * r for x, r in zip(lean, run)]              # square to the lower edge
            pts = []
            for t, k in ((t0, -half), (t0, half), (t1, half), (t1, -half)):
                pts.append(tuple(c0[i] + lean[i] * t + run[i] * k for i in range(3)))
            normal = (run[1] * lean[2] - run[2] * lean[1], run[2] * lean[0] - run[0] * lean[2], run[0] * lean[1] - run[1] * lean[0])
            size = math.sqrt(sum(x * x for x in normal))
            away = [x / size for x in normal]
            if (c0[0] - 252.0) * away[0] + (c0[2] - CW) * away[2] < 0:
                away = [-x for x in away]
            out.append((pts, away))
    return out


def build_radar_frames():
    m = Mesh()
    for pts, n in radar_faces():
        c = [sum(p[i] for p in pts) / 4 for i in range(3)]
        lift = [tuple(c[i] + (p[i] - c[i]) * 0.94 + n[i] * 0.3 for i in range(3)) for p in pts]
        for k in range(4):
            q = [pts[k], pts[(k + 1) % 4], lift[(k + 1) % 4], lift[k]]
            e = [sum(p[i] for p in q) / 4 - c[i] for i in range(3)]
            face(m, q, [e[i] + n[i] for i in range(3)])
    return m


def build_radar_arrays():
    m = Mesh()
    for pts, n in radar_faces():
        c = [sum(p[i] for p in pts) / 4 for i in range(3)]
        face(m, [tuple(c[i] + (p[i] - c[i]) * 0.94 + n[i] * 0.3 for i in range(3)) for p in pts], n)
    return m


# the bridge tower on the port forward corner: four glazed decks behind open galleries
BRIDGE = [(241.4, -23.6), (241.4, -19.6), (243.4, -17.4), (249.6, -17.4), (251.8, -19.6), (251.8, -23.6)]
GALLERY = [(240.4, -23.7), (240.4, -19.1), (242.9, -16.3), (250.1, -16.3), (252.8, -19.1), (252.8, -23.7)]
BRIDGE_H = [30.8, 33.9, 37.0, 40.1, 43.3]


def build_bridge():
    m = Mesh()
    for k, h in enumerate(BRIDGE_H[:-1]):
        solid(m, [[(d, h + 1.2, w) for d, w in BRIDGE], [(d, BRIDGE_H[k + 1], w) for d, w in BRIDGE]], caps=(False, False), skip=() if k > 1 else (5,))
    # wing of the navigation bridge, starboard forward corner
    solid(m, [[(d, h, w) for d, w in ((240.5, -33.2), (240.5, -36.4), (242.0, -37.6), (246.0, -37.6), (247.0, -36.6), (247.0, -33.2))] for h in (36.3, 38.8)], caps=(False, False))
    return m


def build_galleries():
    m = Mesh()
    for h in BRIDGE_H[:-1]:
        solid(m, [[(d + (0.5 if d < 246 else -0.5), h - 0.5, w - (0.0 if w < -23 else 0.6)) for d, w in GALLERY], [(d, h, w) for d, w in GALLERY], [(d, h + 1.2, w) for d, w in GALLERY]], skip=() if h > 36 else (5,))
    solid(m, [[(d, h, w) for d, w in GALLERY] for h in (BRIDGE_H[-1], BRIDGE_H[-1] + 0.5)])
    for h0, h1 in ((35.0, 36.3), (38.8, 39.3)):
        solid(m, [[(d, h, w) for d, w in ((239.8, -33.2), (239.8, -36.8), (241.7, -38.3), (246.4, -38.3), (247.8, -36.9), (247.8, -33.2))] for h in (h0, h1)])
    # walkways with solid bulwarks along both sides
    for d0, d1, h, w0, w1 in ((242.0, 256.0, 31.2, -34.0, -35.9), (248.0, 254.5, 34.6, -34.0, -35.7), (252.8, 255.0, 31.2, -22.6, -20.4), (252.8, 254.8, 34.4, -22.6, -20.8)):
        solid(m, [[(d0, x, w0), (d0, x, w1), (d1 - k, x, w1), (d1 + 1.0 - k, x, w0)] for x, k in ((h, 0.8), (h + 1.5, 0.0))])
    return m


def build_island_platforms():
    """Railed platforms on the aft side for the antennas and signal lamps."""
    m = Mesh()
    for d0, d1, h, w0, w1 in ((262.0, 268.8, 28.6, -36.6, -31.0), (262.4, 267.4, 34.4, -32.6, -28.4), (263.0, 266.6, 26.0, -24.4, -20.4),
                              (260.5, 264.6, 40.2, -30.0, -26.0), (263.0, 266.4, 30.6, -24.6, -21.0)):
        solid(m, [[(d0, h - 0.9, w0 + 0.3), (d0, h - 0.9, w1 - 0.3), (d1 - 1.5, h - 0.9, w1 - 0.6), (d1 - 1.5, h - 0.9, w0 + 0.6)],
                  [(d0, h, w0), (d0, h, w1), (d1, h, w1), (d1, h, w0)]])
    # the house with the crane and antennas at the deck edge aft of the island
    solid(m, [[(272.6, FLIGHT, -36.9), (272.6, FLIGHT, -31.6), (279.4, FLIGHT, -31.6), (279.4, FLIGHT, -36.9)],
              [(273.6, 25.4, -36.9), (273.6, 25.4, -32.4), (278.6, 25.4, -32.4), (278.6, 25.4, -36.9)]], caps=(False, False))
    out = [(272.0, -31.6), (272.0, -40.0), (274.0, -42.0), (278.2, -42.0), (280.2, -40.0), (280.2, -31.6)]
    solid(m, [[(d, h, w) for d, w in out] for h in (25.4, 25.9)])
    for d in (273.8, 278.4):
        beam(m, (d, 21.0, -37.0), (d, 25.4, -41.0), 0.45)
    # upper forward platform with the small domes over the starboard wing
    return m


def build_mast():
    m = Mesh()
    d, w = MAST_D, CW
    rings = [circle(d, h, w, r, 8) for h, r in ((45.6, 1.75), (54.0, 1.45), (59.8, 1.35))]
    solid(m, rings, caps=(False, False))
    for h, r in ((47.6, 1.95), (53.4, 2.1), (55.9, 2.5), (58.2, 2.1)):                  # rings and small galleries
        vprism(m, d, w, h, h + 0.55, r, n=8, bottom=True)
    box(m, d - 3.4, d - 1.2, 55.7, 56.1, w - 1.0, w + 1.0, bottom=True)                  # aft/forward balconies
    box(m, d + 1.2, d + 3.0, 52.0, 52.4, w - 1.0, w + 1.0, bottom=True)
    # lower yard, forward of the mast, on two braces
    box(m, d - 2.6, d - 1.2, 50.6, 51.2, w - 14.0, w + 14.0, bottom=True)
    for s in (1, -1):
        beam(m, (d - 1.5, 47.0, w + s * 1.2), (d - 1.9, 50.6, w + s * 7.5), 0.45, 0.35)
    # masthead: tapered house, upper yard, ensign gaff aft
    solid(m, [[(d + x * k, h, w + y * k) for x, y in ((-4.7, 2.6), (-4.7, -2.6), (-2.0, -4.4), (2.0, -4.4), (4.4, -2.6), (4.4, 2.6), (2.0, 4.4), (-2.0, 4.4))]
              for h, k in ((59.8, 0.42), (61.3, 1.0), (63.2, 1.0))], caps=(True, True))
    box(m, d - 0.8, d + 0.6, 61.5, 62.1, w - 12.2, w - 4.3, bottom=True)
    box(m, d - 0.8, d + 0.6, 61.5, 62.1, w + 4.3, w + 12.2, bottom=True)
    box(m, d + 4.3, d + 12.2, 61.6, 62.1, w - 0.4, w + 0.4, bottom=True)
    beam(m, (d + 3.0, 60.2, w), (d + 7.5, 61.6, w), 0.35)
    # pole mast with the beacon
    vprism(m, d + 4.9, w, 62.1, 69.0, 0.42, 0.26, n=6)
    vprism(m, d + 4.9, w, 67.0, 67.4, 1.25, n=8, bottom=True)
    vprism(m, d + 4.9, w, 69.0, 70.2, 0.55, 0.85, n=8, bottom=True)
    return m


def build_antennas():
    """Whips and dipoles on the yards, whip masts along the deck edge."""
    m = Mesh()
    for s in (1, -1):
        for x, h, top in ((13.4, 51.2, 53.6), (9.2, 51.2, 52.8), (4.6, 51.2, 52.9), (11.8, 62.1, 64.4)):
            d = MAST_D - 1.9 if h < 55 else MAST_D - 0.1
            beam(m, (d, h, CW + s * x), (d, top, CW + s * x), 0.22, 0.14)
            box(m, d - 0.12, d + 0.12, top - 0.9, top - 0.72, CW + s * x - 0.6, CW + s * x + 0.6, bottom=True)
    beam(m, (278.6, 25.9, -33.4), (278.6, 31.5, -33.4), 0.14, 0.08)
    # the lattice mast on the starboard shoulder and the whips on their hinged brackets
    vprism(m, 88.0, -36.3, WALK, 33.0, 0.45, 0.28, n=6)
    for h, r in ((29.5, 1.0), (32.0, 0.7)):
        box(m, 87.8, 88.2, h, h + 0.2, -36.3 - r, -36.3 + r, bottom=True)
    for d, w in ((203.0, 39.0), (250.8, 40.6)):
        beam(m, (d, WALK, w), (d, 29.0, w + 1.2), 0.24, 0.1)
    return m


def build_domes():
    """Satellite and data-link radomes, the big one at the masthead."""
    m = Mesh()
    dome(m, MAST_D, 63.2, CW, 2.35, n=10, neck=0.98)
    dome(m, 246.8, 45.6, CW + 0.6, 1.95, n=10)
    dome(m, 257.0, 45.6, CW + 1.0, 1.75, n=10)
    dome(m, 246.0, 45.6, CW - 3.2, 0.8)
    for d, h, w, r in ((243.6, 43.8, -18.6, 1.2), (247.4, 43.8, -18.4, 0.95), (241.8, 39.3, -35.9, 1.25), (245.2, 39.3, -36.2, 0.9),
                       (266.6, 28.6, -34.2, 1.45), (265.4, 34.4, -30.8, 0.95), (276.2, 25.9, -39.4, 1.45),
                       (MAST_D - 0.1, 62.1, CW + 7.6, 0.95), (MAST_D - 0.1, 62.1, CW - 7.6, 0.95),
                       (135.6, 17.9, 42.6, 1.35), (210.6, WALK, 40.4, 1.25), (203.4, WALK + 0.2, -41.6, 1.35)):
        dome(m, d, h, w, r)
    vprism(m, 275.6, -35.2, 25.9, 28.2, 1.3, n=8)
    vprism(m, MAST_D - 3.0, CW + 3.4, 56.1, 57.6, 0.5, n=8)
    return m


def build_lamps():
    """Signal lamps and dish trackers on the island's aft platforms."""
    m = Mesh()
    for d, h, w, r in ((265.2, 26.0, -22.4, 0.85), (265.0, 30.6, -22.8, 0.85), (263.4, 40.2, -28.0, 0.8)):
        vprism(m, d, w, h, h + 0.6, 0.3, n=6)
        tube(m, d - 0.5, d + 0.5, h + 1.3, w, r * 0.55, r, n=8)
    return m


def build_nav_radar():
    m = Mesh()
    d, w = MAST_D - 1.9, CW + 6.6
    vprism(m, d, w, 51.2, 51.8, 0.3, n=6)
    box(m, d - 0.22, d + 0.22, 51.8, 52.15, w - 1.9, w + 1.9, bottom=True)
    return m


def build_tower_radar():
    """The turning search radar on the mast's forward balcony."""
    m = Mesh()
    d, w = MAST_D - 2.5, CW
    vprism(m, d, w, 56.1, 56.6, 0.28, n=6)
    box(m, d - 0.35, d + 0.35, 56.6, 57.5, w - 1.1, w + 1.1, bottom=True)
    return m


def build_island_rails():
    m = Mesh()
    e = 0.06
    g = GALLERY
    top = BRIDGE_H[-1] + 0.5
    rail(m, [(d, top, w) for d, w in g], (0, 0, 1))
    r = UPPER[-1]
    rail(m, [r[5], r[0], r[1], r[2]], (-0.3, 0, 1))
    rail(m, [r[2], r[3], r[4], r[5]], (1, 0, 0))
    for d0, d1, h, w0, w1 in ((262.0, 268.8, 28.6, -36.6, -31.0), (262.4, 267.4, 34.4, -32.6, -28.4), (263.0, 266.6, 26.0, -24.4, -20.4), (263.0, 266.4, 30.6, -24.6, -21.0)):
        rail(m, [(d0, h, w1 - e), (d1 - e, h, w1 - e), (d1 - e, h, w0 + e), (d0, h, w0 + e)], (1, 0, 0.01))
    rail(m, [(272.1, 25.9, -40.0), (274.0, 25.9, -41.9), (278.2, 25.9, -41.9), (280.1, 25.9, -40.0), (280.1, 25.9, -31.7)], (0.4, 0, -1))
    for s in (1, -1):
        rail(m, [(MAST_D - 2.55, 51.2, CW + s * 1.6), (MAST_D - 2.55, 51.2, CW + s * 13.9)], (-1, 0, 0), 0.95)
        rail(m, [(MAST_D - 0.75, 62.1, CW + s * 4.4), (MAST_D - 0.75, 62.1, CW + s * 12.1)], (-1, 0, 0), 0.95)
    return m


# ── along the deck edge ────────────────────────────────────────────────────────────
def edge_w(side, d):
    from ford_hull import PORT, STBD, at
    return at(PORT if side > 0 else STBD, d) + CAT


RAFTS = [(1, 178.0, 190.0), (1, 192.0, 201.0), (1, 212.0, 224.0), (1, 227.5, 243.0), (1, 283.0, 294.0),
         (-1, 100.0, 112.0), (-1, 118.0, 131.0), (-1, 162.0, 172.0), (-1, 178.0, 190.0), (-1, 239.0, 255.0), (-1, 282.0, 290.0), (-1, 296.0, 303.0)]


def build_rafts():
    """Life-raft canisters: one long drum per rack, the canisters painted on."""
    m = Mesh()
    for s, d0, d1 in RAFTS:
        a, b = edge_w(s, d0 + 0.01), edge_w(s, d1 - 0.01)
        for h in (17.0, 18.5):
            rings = [circle(d, h, s * (w + 0.75), 0.66, 6, 'd') for d, w in ((d0, a), (d1, b))]
            solid(m, rings)
    return m


def build_sponson_boxes():
    """The small stages that carry guns, domes and the landing aid."""
    m = Mesh()

    def stage(side, d0, d1, w_in, w_out, h, drop, foot):
        solid(m, [[(d0 + foot, h - drop, side * w_in), (d0 + foot, h - drop, side * (w_in + 0.3)), (d1 - foot, h - drop, side * (w_in + 0.3)), (d1 - foot, h - drop, side * w_in)],
                  [(d0, h - 1.0, side * w_in), (d0, h - 1.0, side * w_out), (d1, h - 1.0, side * w_out), (d1, h - 1.0, side * w_in)],
                  [(d0, h, side * w_in), (d0, h, side * w_out), (d1, h, side * w_out), (d1, h, side * w_in)]])
    stage(1, 153.8, 164.0, 36.8, 44.6, 16.2, 5.0, 2.0)                    # port CIWS
    stage(1, 133.8, 137.6, 38.0, 44.2, 17.6, 3.0, 0.4)                    # dome
    stage(-1, 201.4, 205.4, 38.0, 43.4, 18.4, 3.0, 0.4)                   # dome
    # bow stages: launcher platforms (starboard Sea Sparrow with a CIWS on the step, port RAM)
    for side, d0, d1, w0, w1, h in ((-1, 57.0, 74.0, 16.4, 25.4, 16.4), (1, 53.0, 66.5, 15.8, 24.2, 16.4)):
        solid(m, [[(d0 + 9.0, 7.4, side * (w0 - 1.6)), (d0 + 9.0, 7.4, side * (w0 - 1.2)), (d1 - 1.0, 7.4, side * (w0 - 1.2)), (d1 - 1.0, 7.4, side * (w0 - 1.6))],
                  [(d0, h - 3.0, side * (w0 - 1.6)), (d0 + 3.5, h - 3.0, side * w1), (d1, h - 3.0, side * w1), (d1, h - 3.0, side * (w0 - 1.6))],
                  [(d0, h, side * (w0 - 1.6)), (d0 + 3.5, h, side * w1), (d1, h, side * w1), (d1, h, side * (w0 - 1.6))]])
    box(m, 59.5, 64.0, 16.4, 17.0, -24.8, -19.4)
    for side, d in ((1, 30.2), (-1, 29.2)):                               # bow 25 mm tubs
        w = edge_w(side, d)
        stage(side, d - 2.0, d + 2.0, w - 0.1, w + 3.2, WALK + 0.07, 3.0, 0.8)
    for side, d, w in ((1, 321.6, 33.7), (-1, 322.6, 38.6)):              # stern 25 mm tubs
        stage(side, d - 2.0, d + 2.0, w, w + 3.2, 16.6, 3.2, 0.8)
    return m


def build_landing_aid():
    """The optical landing system: lens box with its arms, turned to the approach."""
    m = Mesh()
    d, w = 169.4, 40.6
    solid(m, [[(d - 1.6, 16.0, 38.0), (d - 1.6, 16.0, 44.8), (d + 1.0, 16.0, 44.8), (d + 1.0, 16.0, 38.0)],
              [(d - 1.6, 16.6, 38.0), (d - 1.6, 16.6, 44.8), (d + 1.0, 16.6, 44.8), (d + 1.0, 16.6, 38.0)]])
    box(m, d - 0.5, d + 0.3, 16.6, 20.2, w - 0.1, w + 1.3, bottom=True)
    box(m, d - 0.35, d + 0.15, 18.2, 18.7, w - 2.6, w + 3.8, bottom=True)
    return m


def build_bubble():
    """The catapult control bubble between the bow catapults, flush but for its windows."""
    m = Mesh()
    vprism(m, 92.0, -5.4, FLIGHT, FLIGHT + 0.6, 1.5, 1.1, n=8)
    return m


def build_anchors():
    m = Mesh()
    for s in (1, -1):
        solid(m, [[(17.6, 9.6, s * 3.6), (17.6, 11.4, s * 4.4), (20.6, 11.4, s * 4.9), (20.6, 9.6, s * 4.1)],
                  [(16.6, 9.2, s * 5.0), (16.6, 10.4, s * 5.6), (18.6, 10.4, s * 5.9), (18.6, 9.2, s * 5.3)]])
        beam(m, (15.6, 9.0, s * 5.0), (19.8, 10.6, s * 5.9), 0.7)
    return m


# parked where the photos show them, between the island and the house aft of it
TRACTORS = [(267.6, -20.6), (267.8, -23.4), (271.6, -21.6)]
CRANE = (270.8, -28.0)


def build_tractors():
    m = Mesh()
    for d, w in TRACTORS:
        box(m, d - 1.3, d + 1.3, FLIGHT + 0.35, FLIGHT + 0.95, w - 0.8, w + 0.8)
        box(m, d + 0.1, d + 1.2, FLIGHT + 0.95, FLIGHT + 1.25, w - 0.7, w + 0.7)
    d, w = CRANE
    box(m, d - 1.4, d + 1.5, FLIGHT + 2.0, FLIGHT + 3.6, w + 2.0, w + 4.2)             # crane cab
    return m


def build_crane():
    """The crash and salvage crane."""
    m = Mesh()
    d, w = CRANE
    box(m, d - 1.5, d + 1.5, FLIGHT + 0.8, FLIGHT + 2.0, w - 4.6, w + 4.4, bottom=True)
    for s in (1, -1):
        beam(m, (d + s * 1.0, FLIGHT + 2.0, w + 1.6), (d + s * 0.3, FLIGHT + 7.4, w - 1.6), 0.4, 0.3)
        beam(m, (d + s * 1.0, FLIGHT + 2.0, w - 4.2), (d + s * 0.3, FLIGHT + 7.4, w - 1.6), 0.35, 0.3)
    return m


def build_wheels():
    m = Mesh()
    for d, w in TRACTORS:
        box(m, d - 1.0, d - 0.35, FLIGHT, FLIGHT + 0.7, w - 0.86, w + 0.86, top=False)
        box(m, d + 0.4, d + 1.05, FLIGHT, FLIGHT + 0.7, w - 0.86, w + 0.86, top=False)
    d, w = CRANE
    for x in (-3.6, 0.0, 3.2):
        box(m, d - 1.55, d + 1.55, FLIGHT, FLIGHT + 1.3, w + x - 0.65, w + x + 0.65, top=False)
    return m


# ══ Weapons ═════════════════════════════════════════════════════════════════════════
# name -> (d, deck h, w, rest yaw)  yaw 0 = bow, 90 = port, in degrees
ESSM = [(70.0, 16.4, -21.6, -90), (321.4, AFT_PORT['h'], 28.0, 90)]
RAM = [(61.4, 16.4, 20.6, 90), (321.6, AFT_STBD['h'], -33.4, -90)]
CIWS = [(61.6, 17.0, -22.6, -90), (159.0, 16.2, 41.6, 90), (329.4, 11.2, -17.4, 180)]
MK38 = [(30.2, WALK, 18.6, 90), (29.2, WALK, -18.4, -90), (321.6, 16.6, 35.6, 90), (322.6, 16.6, -40.5, -90)]
M2 = [(66.0, WALK, 18.7, 90), (66.0, WALK, -18.7, -90), (298.0, WALK, 37.2, 90), (309.0, WALK, -38.4, -90)]

ESSM_TRUN, RAM_TRUN, CIWS_TRUN, MK38_TRUN, M2_TRUN = 2.35, 2.1, 2.15, 1.65, 1.25


def build_mount_bases():
    m = Mesh()
    for d, h, w, _ in ESSM:
        vprism(m, d, w, h, h + 0.45, 1.5, n=10)
    for d, h, w, _ in RAM:
        vprism(m, d, w, h, h + 0.45, 1.25, n=10)
    for d, h, w, _ in CIWS:
        vprism(m, d, w, h, h + 0.35, 1.45, n=10)
    for d, h, w, _ in MK38:
        vprism(m, d, w, h, h + 0.5, 0.75, n=8)
    for d, h, w, _ in M2:
        vprism(m, d, w, h, h + 1.0, 0.24, 0.14, n=6)
    return m


# every weapon is modelled pointing at the bow, on its mount's spot
def build_essm_mount(d, h, w):
    m = Mesh()
    vprism(m, d, w, h + 0.45, h + 0.95, 1.25, n=10)
    box(m, d - 0.8, d + 0.8, h + 0.95, h + ESSM_TRUN + 0.5, w - 0.32, w + 0.32)
    return m


ESSM_CELLS = [(y, x) for y in (0.5, -0.5) for x in (-1.72, -0.86, 0.86, 1.72)]      # up, left of the bore


def build_essm_launcher(d, h, w):
    """Mk 29: two blocks of four box launchers on either side of the pedestal."""
    m = Mesh()
    t = h + ESSM_TRUN
    for s in (1, -1):
        box(m, d - 1.95, d + 2.0, t - 0.95, t + 0.95, *sorted((w + s * 0.42, w + s * 2.16)), bottom=True)
    return m


def build_ram_mount(d, h, w):
    m = Mesh()
    vprism(m, d, w, h + 0.45, h + 0.8, 1.05, n=10)
    for s in (1, -1):
        box(m, d - 0.6, d + 0.7, h + 0.8, h + RAM_TRUN + 0.55, *sorted((w + s * 0.98, w + s * 1.28)))
    return m


def ram_cells():
    """(up, left) of the 21 tubes: rows of 4, 4, 5, 4, 4."""
    out = []
    for r, n in enumerate((4, 4, 5, 4, 4)):
        out += [(0.68 - 0.34 * r, (k - (n - 1) / 2) * 0.35) for k in range(n)]
    return out


def build_ram_launcher(d, h, w):
    m = Mesh()
    t = h + RAM_TRUN
    box(m, d - 1.5, d + 1.4, t - 0.92, t + 0.92, w - 0.94, w + 0.94, bottom=True)
    return m


def build_ciws_mount(d, h, w):
    """Phalanx: barbette, yoke and the electronics box."""
    m = Mesh()
    vprism(m, d, w, h + 0.35, h + 0.95, 1.1, n=10)
    for s in (1, -1):
        box(m, d - 0.55, d + 0.75, h + 0.95, h + CIWS_TRUN + 0.7, *sorted((w + s * 0.62, w + s * 0.95)))
    box(m, d + 0.75, d + 1.5, h + 0.95, h + CIWS_TRUN + 0.45, w - 0.9, w + 0.9)
    return m


def build_ciws_gun(d, h, w):
    """What elevates: gun body with the drum below the bore."""
    m = Mesh()
    t = h + CIWS_TRUN
    box(m, d - 0.9, d + 0.7, t - 0.42, t + 0.75, w - 0.58, w + 0.58, bottom=True)
    tube(m, d - 0.75, d + 0.5, t - 0.62, w, 0.42, n=8)
    return m


def build_ciws_dome(d, h, w):
    """The white radar cover, on top of the elevating body."""
    m = Mesh()
    t = h + CIWS_TRUN + 0.75
    c = d - 0.05
    solid(m, [circle(c, t + z, w, r, 10) for z, r in ((0, 0.62), (1.35, 0.62), (1.7, 0.5), (1.9, 0.24))], caps=(False, True))
    return m


def build_ciws_barrel(d, h, w):
    m = Mesh()
    t = h + CIWS_TRUN
    tube(m, d - 2.5, d - 0.9, t, w, 0.13, 0.15, n=6)
    tube(m, d - 1.75, d - 1.6, t, w, 0.2, n=6)
    return m


def build_mk38_mount(d, h, w):
    m = Mesh()
    vprism(m, d, w, h + 0.5, h + 0.95, 0.65, n=8)
    for s in (1, -1):
        box(m, d - 0.5, d + 0.6, h + 0.95, h + MK38_TRUN + 0.45, *sorted((w + s * 0.42, w + s * 0.72)))
    box(m, d - 0.2, d + 0.5, h + MK38_TRUN + 0.45, h + MK38_TRUN + 1.15, w - 0.72, w - 0.1, bottom=True)      # sight
    return m


def build_mk38_gun(d, h, w):
    m = Mesh()
    t = h + MK38_TRUN
    box(m, d - 0.7, d + 0.8, t - 0.24, t + 0.24, w - 0.3, w + 0.3, bottom=True)
    tube(m, d - 3.0, d - 0.7, t, w, 0.075, 0.1, n=6)
    return m


def build_m2_cradle(d, h, w):
    m = Mesh()
    y = h + 1.0
    box(m, d - 0.2, d + 0.25, y, y + 0.14, w - 0.16, w + 0.16, bottom=True)
    for s in (1, -1):
        two_sided(m, [(d - 0.42, y - 0.25, w + s * 0.12), (d - 0.30, y - 0.25, w + s * 0.52), (d - 0.30, y + 0.65, w + s * 0.52), (d - 0.42, y + 0.65, w + s * 0.12)], (-1, 0, 0))
    return m


def build_m2_gun(d, h, w):
    m = Mesh()
    y = h + M2_TRUN
    box(m, d - 0.25, d + 0.55, y - 0.1, y + 0.1, w - 0.07, w + 0.07, bottom=True)
    beam(m, (d - 0.25, y, w), (d - 1.35, y, w), 0.09, 0.07)
    return m
