#!/usr/bin/env python3
"""
Generates the Boeing AH-64E Apache Guardian as a Bedrock model for SBW.

Stations were measured off a scale drawing of the AH-64A/D (side, top, front, sections A to F) and
fitted to the sizes on Wikipedia: 17.73 m long with the rotors turning, main rotor 14.63 m, 3.87 m to
the top of the rotor head. The E's own parts (enlarged equipment bays along the body, Arrowhead nose
sight, Longbow radar, swept blade tips) are off photos of the D and E. Load: Wikipedia's "covering
force" fit, 8 Hellfire and 38 Hydra 70 rockets, with the 30 mm M230 under the nose.

The body is modelled level. It stands 4.9 degrees nose-up on its wheels, which is the rest angle of
the bone ``move_attitude``: turn that to zero in flight.

Run:  python3 tools/helicopters/build_ah64.py              (writes the mod assets and ah_64e.bbmodel)
      PREVIEW=1 [POSE=open|fly] python3 tools/helicopters/build_ah64.py   (preview into out/)
"""
import math

import heli_kit as k
from heli_kit import Part, Window, add, bone, flip, interp, lerp, mul, ring, skin_w
from paint_heli import BLACK, WHITE, YELLOW, Painter, Scheme, rgb

NAME = "ah_64e"
MAST_D = 4.92
k.ORIGIN[:] = [MAST_D, 0.0]
ATTITUDE = 4.87                                  # degrees nose-up on the ground
MAST_TILT = 4.5                                  # the mast leans forward
S = (1, -1)

# ══ Fuselage ══════════════════════════════════════════════════════════════════
# station: half section (height, half width) from the keel's edge to the roof's edge
BODY = [
    (0.66, [(1.08, .28), (1.30, .44), (1.66, .46), (1.86, .40), (1.92, .30)]),
    (1.06, [(1.04, .36), (1.25, .53), (1.67, .56), (1.90, .50), (1.99, .38)]),
    (1.31, [(1.02, .40), (1.22, .56), (1.67, .575), (1.90, .53), (2.07, .40)]),
    (1.55, [(1.00, .42), (1.20, .57), (1.70, .58), (2.10, .51), (2.37, .37)]),
    (2.70, [(1.00, .42), (1.20, .58), (1.86, .59), (2.42, .50), (2.81, .31)]),
    (3.82, [(1.00, .42), (1.20, .58), (2.02, .59), (2.58, .52), (3.00, .30)]),
    (4.28, [(1.00, .42), (1.20, .58), (2.05, .59), (2.66, .54), (3.02, .36)]),
    (5.70, [(1.00, .42), (1.20, .58), (2.05, .58), (2.80, .50), (3.10, .34)]),
    (7.06, [(1.00, .41), (1.20, .57), (2.05, .56), (2.62, .42), (2.88, .25)]),
    (7.90, [(1.04, .39), (1.24, .54), (2.05, .53), (2.46, .36), (2.64, .20)]),
    (9.20, [(1.14, .30), (1.36, .43), (1.96, .43), (2.18, .29), (2.27, .15)]),
    (11.2, [(1.25, .22), (1.44, .33), (1.88, .33), (2.08, .21), (2.18, .10)]),
    (12.9, [(1.32, .16), (1.47, .24), (1.82, .24), (1.98, .15), (2.08, .08)]),
    (13.68, [(1.36, .12), (1.49, .19), (1.80, .19), (1.92, .13), (1.99, .07)]),
]
W_CPG = [(1.42, 1.76), (2.02, 1.82), (2.62, 2.10), (2.62, 2.70), (1.64, 2.29), (1.42, 2.06)]      # gunner's side window
W_PLT = [(2.84, 2.08), (3.40, 2.15), (3.76, 2.62), (3.76, 2.88), (2.84, 2.76)]                    # pilot's side window
W_NOSE = [(1.345, -.345), (1.515, -.325), (1.515, .325), (1.345, .345)]
W_ROOF1 = [(1.61, -.31), (2.63, -.25), (2.63, .25), (1.61, .31)]
W_ROOF2 = [(2.78, -.25), (3.42, -.245), (3.42, .245), (2.78, .25)]


def fuselage():
    """(skin and lining, fixed glass, {crew station: (door, door glass)})"""
    skin, glass = Part("hull"), Part("glass")
    doors = {n: (Part("frame"), Part("glass")) for n in ("Gunner", "Pilot")}
    fixed = Part("frame")
    win = [Window('top', W_NOSE, fixed, glass, 0.03), Window('top', W_ROOF1, fixed, glass, 0.045), Window('top', W_ROOF2, fixed, glass, 0.045)]
    for n, poly in (("Gunner", W_CPG), ("Pilot", W_PLT)):
        win.append(Window('side', poly, fixed, glass, 0.05, 1))
        win.append(Window('side', poly, *doors[n], 0.05, -1))         # the crew climb in from starboard
    k.fuselage(skin, BODY, win, lining=skin, lined=(1.31, 3.82, 1.75))
    return skin, fixed, glass, doors


def upper_deck(p):
    """The fairing over the gearbox and rotor mast, from behind the pilot's roof window."""
    rows = [(3.50, 2.90, 2.93, .26, .20), (3.66, 2.86, 3.14, .40, .33), (4.28, 2.80, 3.19, .52, .46), (5.45, 2.80, 3.19, .52, .46), (5.75, 2.82, 3.15, .48, .40), (7.0, 2.75, 2.90, .27, .20)]
    p.loft([[(d, h0, -a), (d, h0, a), (d, h1 - .05, a), (d, h1, b), (d, h1, -b), (d, h1 - .05, -a)] for d, h0, h1, a, b in rows], caps=(False, False))
    p.tube((MAST_D, 3.18, 0), (MAST_D, 3.30, 0), .30, .26, 10, "metal")
    p.box(4.22, 4.42, 3.18, 3.25, .20, .36, "louvre")
    p.box(4.22, 4.42, 3.18, 3.25, -.36, -.20, "louvre")
    for s in S:                                     # steps and grab rails by the deck
        p.rod([(4.36, 2.72, s * .545), (4.36, 2.76, s * .62), (5.0, 2.76, s * .62), (5.0, 2.72, s * .545)], .012, 4, "metal")


def side_bays(p):
    """The E's enlarged forward equipment bays along both sides."""
    rows = [(0.86, .56, 1.28, 1.52, .47), (1.12, .72, 1.10, 1.64, .50), (1.55, .84, 1.02, 1.69, .52), (2.60, .88, 1.00, 1.72, .53),
            (4.95, .88, 1.00, 1.74, .53), (5.62, .76, 1.05, 1.70, .50)]
    for s in S:
        rings = [[(d, h0, s * w0), (d, h0, s * (w - .06)), (d, h0 + .09, s * w), (d, h1 - .15, s * w), (d, h1 - .01, s * (w - .13)), (d, h1 + .03, s * w0)]
                 for d, w, h0, h1, w0 in rows]
        p.loft(rings, "fab", skip=(5,))
        p.face([(5.624, 1.18, s * .54), (5.624, 1.18, s * .70), (5.624, 1.52, s * .70), (5.624, 1.52, s * .54)], (1, 0, 0), "louvre")
        p.box(2.62, 2.80, 1.18, 1.22, s * .88, s * .90, "metal")                       # step
        p.box(1.34, 1.42, 1.28, 1.36, s * .775, s * .80, "formation")


def engines(p):
    for s in S:
        c = .95
        def sec(d, w0, w1, h0, h1, r):
            return [(d, h0, s * (w0 + r)), (d, h0, s * (w1 - r)), (d, h0 + r, s * w1), (d, h1 - r, s * w1), (d, h1, s * (w1 - r)), (d, h1, s * (w0 + r)), (d, h1 - r, s * w0), (d, h0 + r, s * w0)]
        body = [sec(5.26, .66, 1.24, 2.24, 2.80, .16), sec(5.40, .57, 1.33, 2.16, 2.86, .14), sec(7.05, .57, 1.33, 2.15, 2.86, .13)]
        p.loft(body, "nacelle", (False, False), skip=())
        # intake: the front face round a dark duct, with the nose gearbox standing in it
        face, lip, deep = body[0], ring((5.20, 2.52, s * c), (1, 0, 0), .245, 8), ring((5.62, 2.52, s * c), (1, 0, 0), .20, 8)
        order = sorted(range(8), key=lambda i: math.atan2(lip[i][1] - 2.52, (lip[i][2] - s * c)))
        lip, deep = [lip[i] for i in order], [deep[i] for i in order]
        f2 = sorted(face, key=lambda q: math.atan2(q[1] - 2.52, q[2] - s * c))
        for i in range(8):
            j = (i + 1) % 8
            for q in k.flat([f2[i], f2[j], lip[j], lip[i]]):
                p.face(q, (-1, 0, 0), "nacelle")
            for q in k.flat([lip[i], lip[j], deep[j], deep[i]]):
                p.face(q, k.sub((5.4, 2.52, s * c), k.mid(q)), "duct")
        p.cap(deep, (-1, 0, 0), "duct")
        p.loft([ring((x, 2.52, s * c), (1, 0, 0), r, 8) for x, r in ((4.93, .07), (4.98, .125), (5.62, .135))], "nacelle", (True, False))
        p.box(4.98, 5.30, 2.40, 2.62, s * .54, s * .84, "nacelle")                      # drive shaft to the main gearbox
        # exhaust: a tub whose floor sweeps up to the rear; it opens upward, over dark ducts and vanes
        a = body[2]
        b = sec(7.05, .57, 1.33, 2.15, 2.86, .13)
        b = [(d + (.86 if h > 2.7 else .80 if h > 2.5 else .34 if h > 2.2 else .22), h if h > 2.2 else h + .02, w - s * (0 if abs(w) < .95 else .03)) for d, h, w in b]
        walls = [i for i in range(8) if not (a[i][1] > 2.85 and a[(i + 1) % 8][1] > 2.85)]
        for i in walls:
            j = (i + 1) % 8
            p.quad([a[i], a[j], b[j], b[i]], (7.1, 2.55, s * .95), "nacelle")
        c0 = k.mid(b)
        for i in range(8):                          # the sloping rear wall
            j = (i + 1) % 8
            p.face([b[i], b[j], c0], (1, -.4, 0), "nacelle")
        top = [(7.13, 2.862, s * .74), (7.13, 2.862, s * 1.17), (7.80, 2.862, s * 1.14), (7.80, 2.862, s * .74)]
        rim = [(7.05, 2.86, s * .70), (7.05, 2.86, s * 1.20), (7.91, 2.86, s * 1.17), (7.91, 2.86, s * .70)]
        for i in range(4):
            j = (i + 1) % 4
            p.face([rim[i], rim[j], top[j], top[i]], (0, 1, 0), "metal")
            low = [(q[0] * .8 + 7.4 * .2, 2.62, q[2]) for q in (top[i], top[j])]
            p.face([top[i], top[j], low[1], low[0]], k.sub((7.46, 2.75, s * .95), k.mid([top[i], top[j]])), "duct")
        p.cap([(q[0] * .8 + 7.4 * .2, 2.62, q[2]) for q in top], (0, 1, 0), "duct")
        for d in (7.27, 7.44, 7.61):
            p.slab([(d, 2.66, s * .75), (d, 2.66, s * 1.15), (d + .08, 2.85, s * 1.15), (d + .08, 2.85, s * .75)], .02, "steel")
        p.box(5.9, 6.5, 2.86, 2.885, s * .78, s * 1.08, "louvre")
        p.rod([(6.86, 2.86, s * 1.18), (6.90, 3.06, s * 1.22), (6.84, 3.10, s * 1.56)], .022, 5, "metal")        # air data probe
        p.box(6.72, 6.92, 3.07, 3.13, s * 1.53, s * 1.62, "metal")


def wings(p):
    for s in S:
        p.foil([((4.58, 1.90, s * .50), (5.78, 1.86, s * .50), .24), ((4.60, 1.88, s * .95), (5.76, 1.84, s * .95), .22), ((4.66, 1.82, s * 2.46), (5.68, 1.79, s * 2.46), .17)], "wing", (False, False))
        p.foil([((4.66, 1.82, s * 2.46), (5.68, 1.79, s * 2.46), .17), ((4.80, 1.81, s * 2.58), (5.60, 1.79, s * 2.58), .08)], "wing", (False, True))
        p.box(4.88, 5.06, 1.85, 1.92, s * 2.56, s * 2.64, "navRed" if s > 0 else "navGreen")
        p.box(5.12, 5.40, 1.80, 1.85, s * 2.58, s * 2.61, "formation")
        for w in (1.59, 2.30):                      # pylons
            p.loft([[(4.72, h, s * w), (4.84, h, s * (w - .055)), (5.42, h, s * (w - .055)), (5.56, h, s * w), (5.42, h, s * (w + .055)), (4.84, h, s * (w + .055))]
                    for h in (1.34, 1.80)], "wing", (True, False))


def tail(p):
    """Fin, its fillet, the tail rotor's gearbox, and what hangs under the boom."""
    le = lambda h: interp([(1.80, 12.84), (2.20, 12.86), (2.37, 12.96), (4.47, 13.99)], h)[0]                    # noqa: E731
    te = lambda h: lerp(13.76, 14.90, (h - 1.90) / 2.57)                                                          # noqa: E731
    p.foil([((le(h), h, 0), (te(h), h, 0), t) for h, t in ((1.80, .34), (2.37, .32), (3.4, .27), (4.42, .22))], "fin", (False, True), up=(0, 0, 1))
    p.box(14.62, 14.76, 4.42, 4.50, -.03, .03, "navWhite")
    p.rod([(14.45, 4.44, 0), (14.45, 5.35, 0)], .012, 4, "metal")                       # whip antenna
    p.loft([ring((13.92, 3.82, w), (0, 0, 1), r, 8) for w, r in ((.08, .23), (.26, .19), (.52, .13))], "fin", (False, True))
    p.tube((13.92, 3.82, .50), (13.92, 3.82, .72), .075, n=6, mat="metal")
    p.foil([((12.30, 2.06, 0), (13.1, 2.03, 0), .10), ((12.86, 2.36, 0), (13.2, 2.36, 0), .08)], "fin", (False, False), up=(0, 0, 1))
    # ventral fairing with its antenna, blade antennas, chaff dispenser
    for d0, d1, h0, h1, h2, w in ((7.5, 10.2, 1.02, .90, 1.18, .21),):
        p.loft([[(d0, 1.03, -.12), (d0, 1.03, .12), (d0, 1.06, .13), (d0, 1.06, -.13)], [(d0 + .35, h1, -.17), (d0 + .35, h1, .17), (d0 + .35, 1.10, w), (d0 + .35, 1.10, -w)],
                [(8.75, .91, -.17), (8.75, .91, .17), (8.75, 1.14, w), (8.75, 1.14, -w)], [(d1, 1.18, -.08), (d1, 1.18, .08), (d1, 1.22, .10), (d1, 1.22, -.10)]])
    for d, h in ((7.22, 1.0), (9.72, 1.17), (11.6, 1.27)):
        p.slab([(d - .09, h + .02, 0), (d - .03, h - .22, 0), (d + .06, h - .22, 0), (d + .10, h + .02, 0)], .025, "fin")
    p.box(11.95, 12.30, 1.52, 1.78, .22, .34, "fab")
    p.face([(11.98, 1.55, .343), (12.27, 1.55, .343), (12.27, 1.75, .343), (11.98, 1.75, .343)], (0, 0, 1), "louvre")
    for s in S:
        for d in (4.42, 8.75):                      # missile warning sensors
            w = skin_w(BODY, d, 2.3 if d < 5 else 1.8)
            p.tube((d, 2.3 if d < 5 else 1.8, s * (w - .02)), (d, 2.3 if d < 5 else 1.8, s * (w + .06)), .07, .055, 8, "metal")
    p.slab([(8.35, 2.42, 0), (8.62, 2.78, 0), (8.72, 2.78, 0), (8.72, 2.38, 0)], .03, "fin")


def nose_fairing(p):
    """The shelf over the sight turret that carries the pilot's night sensor, and the turret's cheeks."""
    p.loft([[(d, h0, -w), (d, h0, w), (d, h1, w * .82), (d, h1, -w * .82)] for d, h0, h1, w in ((0.10, 1.78, 1.85, .20), (0.36, 1.75, 1.90, .30), (0.68, 1.66, 1.92, .37))], "turret", (True, False))
    for s in S:
        p.slab([(0.70, 1.16, s * .41), (0.28, 1.36, s * .41), (0.30, 1.52, s * .41), (0.70, 1.80, s * .39)], .05, "turret")
    p.slab([(1.02, 1.98, 0), (1.05, 2.16, 0), (1.12, 2.16, 0), (1.34, 2.05, 0)], .03, "metal")                     # wire cutter
    for s in S:
        p.rod([(1.44, 2.27, s * .05), (1.50, 2.36, s * .22)], .012, 4, "metal")                                    # wipers


def sight():
    """Arrowhead: the day and night sight drum (turns up and down) and the pilot's sensor above it."""
    yaw, drum, eye = Part("turret"), Part("turret"), Part("turret")
    c = (0.31, 1.44)
    yaw.tube((c[0], 1.70, 0), (c[0], 1.78, 0), .20, n=8, mat="metal")
    drum.tube((*c, -.10), (*c, .10), .20, n=8, mat="metal")
    for w0, w1 in ((-.39, -.08), (.08, .39)):    # night half to starboard, day half to port
        rows = [(-.27, 1.27), (-.315, 1.40), (-.30, 1.66), (-.18, 1.74), (.14, 1.74), (.22, 1.60), (.22, 1.28), (.10, 1.17), (-.16, 1.17)]
        e = .035
        def cut_in(q, t): return (c[0] + q[0] * (1 - t), c[1] + (q[1] - c[1]) * (1 - t))
        drum.loft([[(*cut_in(q, t), w) for q in rows] for w, t in ((w0, .16), (w0 + e, 0), (w1 - e, 0), (w1, .16))], "turret")
    for w0, w1, h0, h1, m in ((-.32, -.15, 1.42, 1.64, "lens"), (.15, .32, 1.54, 1.64, "lens"), (.15, .32, 1.42, 1.52, "lensRed")):
        q = [(c[0] - .315 + .015 * (h - 1.40) / .26 - .006, h, w) for h, w in ((h0, w0), (h0, w1), (h1, w1), (h1, w0))]
        drum.face(q, (-1, 0, 0), m)
        drum.face([(x + .003, h + (-.02 if h == h0 else .02), w + (-.02 if w == w0 else .02)) for x, h, w in q], (-1, 0, 0), "frame")
    e = (0.20, 1.99)
    eye.tube((e[0], 1.85, 0), (e[0], 1.91, 0), .10, n=8, mat="metal")
    eye.loft([ring((*e, w), (0, 0, 1), r, 8) for w, r in ((-.12, .07), (-.09, .105), (.09, .105), (.12, .07))], "turret")
    x = e[0] - .105 * math.cos(math.pi / 8) - .005
    eye.face([(x, 1.955, -.065), (x, 1.955, .065), (x, 2.03, .065), (x, 2.03, -.065)], (-1, 0, 0), "lens")
    return yaw, drum, eye, c, e


def gun():
    """30 mm M230 on its hydraulic mount."""
    mount, yoke, body = Part("metal"), Part("gunmetal"), Part("gunmetal")
    mount.tube((2.62, 1.02, 0), (2.62, .95, 0), .30, .27, 10, "metal")
    for s in S:
        yoke.loft([[(d0, h, s * .10), (d1, h, s * .10), (d1, h, s * .15), (d0, h, s * .15)] for h, d0, d1 in ((.56, 2.60, 2.72), (.72, 2.52, 2.74), (.96, 2.44, 2.72))], "gunmetal")
        yoke.rod([(2.44, .95, s * .17), (2.70, .66, s * .17)], .02, 4, "steel")
    yoke.box(2.42, 2.74, .92, .96, -.17, .17, "gunmetal")
    yoke.loft([[(d, h, -.05), (d, h, .05), (d + .1, h, .05), (d + .1, h, -.05)] for d, h in ((2.78, .98), (2.90, .80), (2.76, .64))], "brass")      # ammunition chute
    body.box(2.32, 2.92, .52, .66, -.085, .085, "gunmetal")
    body.box(2.42, 2.78, .66, .72, -.06, .06, "metal")
    body.box(2.90, 3.00, .54, .63, -.06, .06, "metal")
    for s in S:
        body.rod([(2.34, .59, s * .08), (1.86, .59, s * .045)], .013, 4, "steel")
    body.tube((2.34, .59, 0), (1.86, .59, 0), .040, .034, 6, "gunmetal")
    body.tube((1.86, .59, 0), (1.40, .59, 0), .024, n=6, mat="gunmetal")
    body.tube((1.42, .59, 0), (1.26, .59, 0), .038, .034, 6, "metal")
    return mount, yoke, body


def main_gear(s):
    p = Part("strut")
    a, x = (3.08, 1.03, s * .60), (3.96, .32, s * .86)
    p.loft([ring(a, k.sub(x, a), .085, 6, squash=1.3), ring(k.mix(a, x, .9), k.sub(x, a), .055, 6, squash=1.2)], "strut")
    p.tube((3.62, 1.06, s * .72), k.mix((3.62, 1.06, s * .72), (3.84, .42, s * .84), .55), .058, n=6, mat="strut")
    p.tube(k.mix((3.62, 1.06, s * .72), (3.84, .42, s * .84), .5), (3.84, .42, s * .84), .036, n=6, mat="steel")
    p.box(3.80, 3.94, .28, .46, s * .80, s * .90, "strut")
    p.tube((3.96, .32, s * .84), (3.96, .32, s * .98), .045, n=6, mat="metal")
    k.wheel(p, 3.96, .32, s * 1.01, .32, .20)
    p.box(3.78, 3.92, .50, .53, s * .84, s * .98, "metal")                                      # step
    return p


def tail_gear():
    p = Part("strut")
    for s in S:
        p.tube((13.64, 1.82, s * .13), (14.24, 1.44, s * .04), .032, n=5, mat="strut")
        p.tube((13.64, 1.50, s * .12), (14.24, 1.40, s * .04), .032, n=5, mat="strut")
    p.tube((14.24, 1.50, 0), (14.24, 1.30, 0), .055, n=6, mat="strut")
    for s in S:
        p.slab([(14.20, 1.32, s * .075), (14.34, 1.32, s * .075), (14.43, 1.04, s * .075), (14.33, 1.04, s * .075)], .025, "strut")
    p.box(14.18, 14.34, 1.29, 1.33, -.09, .09, "strut")
    k.wheel(p, 14.38, 1.07, 0, .18, .11, 10)
    return p


def stabilator():
    p = Part("wing")
    p.tube((13.86, 2.0, -.24), (13.86, 2.0, .24), .06, n=6, mat="metal")
    for s in S:
        p.foil([((13.58, 2.0, s * .19), (14.66, 1.98, s * .19), .15), ((13.62, 2.0, s * 1.60), (14.50, 1.98, s * 1.60), .10)], "wing", (True, False))
        p.foil([((13.62, 2.0, s * 1.60), (14.50, 1.98, s * 1.60), .10), ((13.72, 2.0, s * 1.69), (14.42, 1.98, s * 1.69), .05)], "wing", (False, True))
    return p


# ══ Rotors ════════════════════════════════════════════════════════════════════
HUB_H = 3.84


def mast(p):
    p.tube((MAST_D, 3.20, 0), (MAST_D, 3.80, 0), .115, .10, 8, "metal")
    p.tube((MAST_D, 3.33, 0), (MAST_D, 3.39, 0), .30, n=10, mat="gunmetal")
    for i in range(3):
        a = math.radians(30 + 120 * i)
        p.rod([(MAST_D + .30 * math.cos(a), 3.17, .30 * math.sin(a)), (MAST_D + .27 * math.cos(a), 3.34, .27 * math.sin(a))], .025, 5, "steel")


def rotor():
    hub, blades = Part("gunmetal"), Part("rotor")
    c = (MAST_D, HUB_H, 0)
    hub.tube((MAST_D, 3.42, 0), (MAST_D, 3.47, 0), .27, n=10, mat="metal")                     # turning half of the swashplate
    hub.tube((MAST_D, HUB_H - .12, 0), (MAST_D, HUB_H + .12, 0), .21, n=8, mat="gunmetal")
    hub.tube((MAST_D, HUB_H + .12, 0), (MAST_D, HUB_H + .30, 0), .13, .09, 8, "metal")
    for i in range(4):
        a = math.radians(45 + 90 * i)
        out, sd = (-math.cos(a), 0, math.sin(a)), (math.sin(a), 0, math.cos(a))
        def at(r, x, y): return add(add(c, mul(out, r)), add(mul(sd, x), (0, y, 0)))
        for y in (.075, -.075):                    # the strap packs run between two plates
            hub.slab([at(.14, -.13, y), at(.62, -.13, y), at(.72, -.08, y), at(.72, .08, y), at(.62, .13, y), at(.14, .13, y)], .035, "metal")
        hub.loft([[at(r, -w, -h), at(r, w, -h), at(r, w, h), at(r, -w, h)] for r, w, h in ((.40, .09, .05), (.95, .12, .06), (1.15, .13, .045), (1.42, .10, .035))], "gunmetal")
        for x in (.19, -.19):                      # lead-lag dampers
            hub.tube(at(.46, x, .02), at(.98, x * .8, .02), .042, n=6, mat="metal")
        hub.rod([at(.30, .22, -.38), at(.62, .24, -.05)], .022, 5, "steel")                    # pitch link
        k.blade(blades, c, 45 + 90 * i, [(1.30, .20, .30, .07), (1.62, .20, .53, .065), (6.72, .20, .53, .055), (7.12, .10, .50, .045), (7.315, -.06, .36, .03)], droop=.0022)
    radar = Part("radome")
    radar.tube((MAST_D, HUB_H + .30, 0), (MAST_D, HUB_H + .47, 0), .15, .17, 8, "metal")
    for a in range(4):                              # receivers of the radar frequency interferometer
        x, y = math.cos(a * math.pi / 2 + .785) * .22, math.sin(a * math.pi / 2 + .785) * .22
        radar.box(MAST_D + x - .06, MAST_D + x + .06, 4.17, 4.32, y - .06, y + .06, "metal")
    radar.loft([ring((MAST_D, h, 0), (0, 1, 0), r, 16) for h, r in ((4.31, .30), (4.36, .52), (4.45, .655), (4.66, .665), (4.79, .58), (4.86, .36))], "radome")
    return hub, blades, radar


def tail_rotor():
    """Two pairs of blades on two planes, crossed at 55 degrees."""
    p = Part("rotor")
    c = (13.92, 3.82)
    p.tube((*c, .68), (*c, .98), .085, .07, 8, "gunmetal")
    for w, a in ((.78, 12), (.91, 67)):
        p.box(c[0] - .08, c[0] + .08, c[1] - .08, c[1] + .08, w - .035, w + .035, "metal")
        for t in (a, a + 180):
            k.tail_blade(p, (*c, w), t, .22, 1.395, .25, .035)
    return p


# ══ Stores ════════════════════════════════════════════════════════════════════
def launcher(s):
    """M299: four rails round a spine."""
    p = Part("strut")
    p.box(4.30, 5.40, .80, 1.20, s * 1.59 - .05, s * 1.59 + .05, "strut")
    p.box(4.62, 5.30, 1.20, 1.36, s * 1.59 - .04, s * 1.59 + .04, "metal")
    for h, x in RAILS:
        p.box(4.20, 5.46, h + .10, h + .135, s * 1.59 + x - .045, s * 1.59 + x + .045, "metal")
        p.box(4.30, 5.40, h + .105, h + .13, *sorted((s * 1.59, s * 1.59 + x)), "strut")
    return p


RAILS = [(1.03, .19), (1.03, -.19), (.69, .19), (.69, -.19)]


# ══ Cockpit ═══════════════════════════════════════════════════════════════════
def cockpit():
    p = Part("lining")
    sill = lambda d: interp([(1.31, 1.68), (2.70, 1.88), (3.82, 2.03)], d)[0]                                     # noqa: E731
    k.tub(p, BODY, [(1.36, 1.08), (2.62, 1.34), (3.80, 1.34)], 1.36, 3.80, .47, sill)
    k.panel(p, 1.62, 1.42, 1.83, .40, [(-.33, -.09, .08, .32, "mfd3"), (.09, .33, .08, .32, "mfd2"), (-.07, .07, .10, .30, "mfd4")], hood=.18)
    p.box(1.66, 1.78, 1.50, 1.80, -.10, .10, "panel")                                                             # gunner's sight display and hand grips
    p.face([(1.782, 1.62, -.08), (1.782, 1.62, .08), (1.782, 1.78, .08), (1.782, 1.78, -.08)], (1, 0, 0), "mfd3")
    for s in S:
        p.box(1.70, 1.78, 1.50, 1.66, s * .11, s * .16, "grip")
    k.seat(p, 2.26, 1.46, 1.08)
    k.collective(p, 2.04, 1.62, 1.08, .32)
    k.pedals(p, 1.66, 1.08)
    k.panel(p, 2.92, 1.72, 2.14, .42, [(-.35, -.08, .08, .34, "mfd1"), (.08, .35, .08, .34, "mfd2"), (-.06, .06, .12, .30, "mfd4")], hood=.2, depth=.12)
    k.seat(p, 3.46, 1.80, 1.34)
    k.stick(p, 3.14, 1.98, 1.34)
    k.collective(p, 3.24, 1.96, 1.34, .32)
    k.pedals(p, 3.00, 1.34)
    for s in S:                                     # side consoles
        for d0, d1, f, h in ((1.80, 2.56, 1.08, 1.50), (2.96, 3.76, 1.34, 1.84)):
            p.loft([[(d, f, s * .34), (d, f, s * .49), (d, h, s * .49), (d, h - .03, s * .34)] for d in (d0, d1)], "panel")
    p.box(3.72, 3.80, 1.34, 2.72, -.40, .40, "lining")
    shield = Part("glass")                          # the clear blast shield between the crew
    shield.face([(2.74, 2.14, -.42), (2.74, 2.14, .42), (2.72, 2.74, .28), (2.72, 2.74, -.28)], (-1, 0, 0), "glass")
    return p, shield


# ══ Paint ═════════════════════════════════════════════════════════════════════
def details(painter, g, col, side, wall):
    """Exhaust stain on the boom behind the engines."""
    if wall and g.chart.bone == "fuselage":
        soot = (g.z > 7.95) & (g.z < 10.2) & (g.y > 1.95)
        col[soot] *= 0.93


SCHEME = Scheme(
    rgb(84, 85, 68), rivets=True, extra=details, belly=rgb(78, 79, 64),
    stations=[(1.06, 0, 9), (1.56, 0, 1.75), (2.60, 0, 1.75), (3.90, 0, 9), (4.60, 0, 2.05), (5.68, 0, 9), (6.92, 0, 2.9), (7.93, 0, 9), (9.20, 0, 9), (10.22, 0, 9), (11.23, 0, 9), (12.55, 0, 9)],
    waterlines=[(2.05, 4.28, 9.2), (1.90, 9.2, 13.4), (1.36, .9, 4.4), (2.50, 5.4, 7.1), (2.60, 3.9, 5.2)],
    panels=[(0, 6.95, 7.70, 1.30, 1.88, "hatch"), (1, 7.98, 8.48, 1.34, 1.68, "hatch"), (0, 4.46, 4.82, 2.22, 2.54, "hatch"), (-1, 3.90, 4.2, 2.2, 2.6, "line"),
            (0, 1.75, 2.42, 1.10, 1.30, "hatch"), (0, 1.70, 2.45, 1.42, 1.54, "line"), (0, 2.95, 3.55, 1.12, 1.50, "hatch"), (0, 3.70, 4.30, 1.10, 1.32, "vent"),
            (0, 6.05, 6.72, 1.42, 1.80, "line"), (1, 10.45, 10.85, 1.55, 1.75, "hatch"), (0, 9.45, 9.75, 1.62, 1.70, "light"), (0, 12.05, 12.5, 1.55, 1.75, "line"),
            (0, 5.62, 6.75, 2.30, 2.74, "line"), (0, 5.72, 5.76, 2.60, 2.72, "slot"), (0, 6.02, 6.06, 2.60, 2.72, "slot"), (0, 6.55, 6.95, 2.30, 2.42, "vent"),
            (-1, 2.58, 2.76, 1.52, 1.62, "rescue"), (0, 3.98, 4.14, 1.86, 2.0, "warn"), (0, 1.11, 1.25, 1.71, 1.83, "warn")],
    texts=[(s, "NO STEP", 7.15, 1.96, .06, BLACK) for s in S] + [(s, "DANGER", 11.36, 1.66, .07, YELLOW * .9) for s in S] + [(s, "RESCUE", 2.98, 1.40, .07, YELLOW * .9) for s in S],
)
SCHEME.fin_ribs = (2.42, 3.05, 3.55, 4.12)
SCHEME.rotor_station = MAST_D
SCHEME.pod = rgb(96, 100, 80)


def bones():
    skin, fixed, glass, doors = fuselage()
    for f in (upper_deck, side_bays, tail, nose_fairing):
        f(skin)
    eng, wing, m = Part("nacelle"), Part("wing"), Part("metal")
    engines(eng), wings(wing), mast(m)
    crew, shield = cockpit()
    yaw, drum, eye, sc, ec = sight()
    mount, yoke, body = gun()
    hub, blades, radar = rotor()
    for q in shield.m.polys:                        # drawn with the rest of the glass
        glass.m.face(*[shield.m.positions[v[0]] for v in q])
    glass.m.mats = ["glass"] * len(glass.m.polys)
    R = "move_attitude"
    hub_p = (MAST_D, 3.15, 0)
    out = [
        bone("root", None), bone(R, "root", (3.96, 0, 0), rotation=[-ATTITUDE, 0, 0]),
        bone("fuselage", R, part=skin), bone("canopy_frame", R, part=fixed), bone("engines", R, part=eng), bone("wings", R, part=wing), bone("cockpit", R, part=crew),
        bone("move_canopyGlass", R, part=glass),
    ]
    for n, d in (("Gunner", (1.42, 2.70)), ("Pilot", (2.84, 3.76))):
        o = (d[0], 2.62 if n == "Gunner" else 2.90, -.34)
        out += [bone(f"move_canopy{n}", R, o, doors[n][0]), bone(f"move_canopy{n}Glass", f"move_canopy{n}", o, doors[n][1])]
    out += [
        bone("propellerBase", R, hub_p, m, rotation=[MAST_TILT, 0, 0]),
        bone("move_propeller", "propellerBase", (MAST_D, HUB_H, 0), hub), bone("move_blades", "move_propeller", (MAST_D, HUB_H, 0), blades),
        bone("move_mastRadar", "propellerBase", (MAST_D, HUB_H, 0), radar),
        bone("move_tailPropeller", R, (13.92, 3.82, .84), tail_rotor()), bone("move_stabilator", R, (13.86, 2.0, 0), stabilator()),
        bone("move_flirYaw", R, (sc[0], sc[1], 0), yaw), bone("move_flirPitch", "move_flirYaw", (sc[0], sc[1], 0), drum), bone("move_pnvs", R, (ec[0], ec[1], 0), eye),
        bone("gun_mount", R, part=mount), bone("turret", R, (2.62, .96, 0), yoke), bone("barrel", "turret", (2.66, .59, 0), body), bone("flare", "barrel", (1.24, .59, 0)),
        bone("move_gearMainL", R, (3.08, 1.03, .60), main_gear(1)), bone("move_gearMainR", R, (3.08, 1.03, -.60), main_gear(-1)), bone("move_gearTail", R, (13.64, 1.66, 0), tail_gear()),
    ]
    n = 0
    for s in S:
        t = "L" if s > 0 else "R"
        out.append(bone(f"move_launcher{t}", R, (4.9, 1.34, s * 1.59), launcher(s)))
        for h, x in RAILS:
            m = Part("missile")
            k.hellfire(m, 3.92, h, s * 1.59 + x)
            out.append(bone(f"move_hellfire{n}", f"move_launcher{t}", (3.92, h, s * 1.59 + x), m))
            n += 1
        pod = Part("pod")
        k.rocket_pod(pod, 4.02, 1.10, s * 2.30)
        out.append(bone(f"move_rocketPod{t}", R, (4.9, 1.34, s * 2.30), pod))
    return out


SOLIDS = {"glass", "metal", "gunmetal", "strut", "steel", "frame", "lens", "lensRed", "duct", "seeker", "missile", "band", "rotorTip", "grip", "strap", "seat", "armour",
          "glare", "brass", "navRed", "navGreen", "navWhite", "formation", "orange"}
POSES = {"open": {"move_canopyGunner": [0, 0, 70, 0, 0, 0], "move_canopyPilot": [0, 0, 70, 0, 0, 0]}, "fly": {"move_attitude": [ATTITUDE, 0, 0]}}

if __name__ == '__main__':
    k.write(NAME, bones(), Painter(SCHEME), density=46, fine={"tubes": 1.6, "panel": 1.6, "rotor": 0.5, "lining": 0.6, "floor": 0.6, "mfd1": 2.4, "mfd2": 2.4, "mfd3": 2.4, "mfd4": 2.4, "wheel": 1.2}, solids=SOLIDS, poses=POSES)
