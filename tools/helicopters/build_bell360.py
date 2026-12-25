#!/usr/bin/env python3
"""
Generates the Bell 360 Invictus as a Bedrock model for SBW.

Shape measured off Bell's own side render, scaled by the 40 ft (12.19 m) main rotor, with widths off
a head-on photo of the aircraft Bell built. Wikipedia, going by the 2018 mock-up, gives a "tilted and
shrouded" tail rotor; the aircraft has an open four-blade one on a canted pod, and the model follows
the photos. Also from the photos: the two unlike engine housings (supplemental power intake to port,
main engine exhaust to starboard) and the missiles carried in side bays that swing out.

The bind pose is parked: gear down, gear doors open, weapon bays shut. The body is modelled level
and stands 4 degrees nose-up on its wheels (``move_attitude``).

Run:  python3 tools/helicopters/build_bell360.py              (writes the mod assets and bell_360.bbmodel)
      PREVIEW=1 [POSE=open|fly] python3 tools/helicopters/build_bell360.py   (preview into out/)
"""
import math

import numpy as np

import heli_kit as k
from heli_kit import Part, Window, add, bone, interp, lerp, mul, oval, ring
from paint_heli import Painter, Scheme, line, rgb
from paint_independence import text_bitmap

NAME = "bell_360"
MAST_D = 5.50
k.ORIGIN[:] = [MAST_D, 0.0]
ATTITUDE = 4.0
MAST_TILT = 4.5
S = (1, -1)
MAIN_D, TAIL_D = 3.42, 10.0
TAIL_WHEEL_H = (TAIL_D - MAIN_D) * math.tan(math.radians(ATTITUDE)) + .22

# ══ Fuselage ══════════════════════════════════════════════════════════════════
BODY = [
    (0.45, [(1.05, .14), (1.16, .28), (1.42, .38), (1.55, .35), (1.66, .28), (1.73, .16)]),
    (0.86, [(1.00, .22), (1.12, .40), (1.45, .50), (1.63, .46), (1.78, .36), (1.88, .18)]),
    (1.24, [(0.97, .28), (1.09, .48), (1.48, .58), (1.72, .55), (1.89, .42), (2.02, .21)]),
    (1.62, [(0.93, .32), (1.07, .54), (1.50, .65), (1.78, .61), (2.08, .43), (2.28, .21)]),
    (2.30, [(0.86, .36), (1.02, .60), (1.50, .72), (1.85, .67), (2.36, .43), (2.62, .22)]),
    (3.16, [(0.79, .38), (0.96, .64), (1.50, .77), (1.96, .71), (2.62, .43), (2.93, .22)]),
    (4.32, [(0.72, .40), (0.92, .66), (1.50, .79), (2.10, .74), (2.84, .46), (3.16, .24)]),
    (4.92, [(0.71, .40), (0.91, .66), (1.50, .79), (2.22, .74), (3.10, .52), (3.62, .42)]),
    (6.40, [(0.71, .40), (0.91, .66), (1.50, .79), (2.25, .74), (3.12, .50), (3.66, .40)]),
    (7.68, [(0.87, .38), (1.06, .62), (1.55, .74), (2.22, .68), (2.88, .42), (3.40, .21)]),
    (8.64, [(1.10, .34), (1.27, .55), (1.68, .65), (2.22, .59), (2.76, .36), (3.20, .15)]),
    (9.70, [(1.42, .27), (1.56, .43), (1.86, .50), (2.23, .46), (2.62, .28), (2.94, .11)]),
    (10.76, [(1.72, .18), (1.82, .29), (2.00, .35), (2.24, .32), (2.48, .20), (2.67, .08)]),
    (11.90, [(1.97, .11), (2.04, .19), (2.15, .23), (2.32, .21), (2.50, .14), (2.63, .06)]),
    (12.86, [(2.21, .05), (2.25, .09), (2.33, .11), (2.42, .10), (2.53, .07), (2.60, .04)]),
]
W_QUARTER = [(1.33, 1.80), (1.84, 1.87), (1.62, 2.14), (1.36, 1.98)]
W_FRONT = [(1.95, 1.89), (2.36, 1.93), (2.89, 2.28), (3.08, 2.78), (1.73, 2.20)]
W_REAR = [(3.06, 2.33), (4.00, 2.38), (4.25, 2.62), (4.24, 2.99), (3.24, 2.84)]
W_TOP1 = [(1.29, -.165), (2.98, -.17), (2.98, .17), (1.29, .165)]
W_TOP2 = [(3.09, -.17), (4.24, -.185), (4.24, .185), (3.09, .17)]
BAY = [(4.55, .97), (6.32, .97), (6.32, 1.60), (4.55, 1.60)]
GEAR = [(2.58, 1.02), (3.40, 1.02), (3.40, 1.56), (2.58, 1.56)]
TAIL_WELL = [(8.78, -.15), (9.62, -.15), (9.62, .15), (8.78, .15)]


def fuselage():
    skin, fixed, glass = Part("hull"), Part("frame"), Part("glass")
    doors = {n: (Part("frame"), Part("glass")) for n in ("Gunner", "Pilot")}
    win = [Window('top', W_TOP1, fixed, glass, .035), Window('top', W_TOP2, fixed, glass, .035), Window('side', W_QUARTER, fixed, glass, .035),
           Window('side', BAY, width=0), Window('side', GEAR, width=0), Window('bottom', TAIL_WELL, width=0)]
    for n, poly in (("Gunner", W_FRONT), ("Pilot", W_REAR)):
        win += [Window('side', poly, fixed, glass, .04, -1), Window('side', poly, *doors[n], .04, 1)]
    k.fuselage(skin, BODY, win, lining=skin, lined=(1.24, 4.32, 1.80))
    for s in S:
        k.well(skin, BODY, BAY, s, .10)
        k.well(skin, BODY, GEAR, s, .56)
    belly = lambda d: interp([(d, h[0][0]) for d, h in BODY], d)[0]                                              # noqa: E731
    rim = [(d, belly(d) + .004, w) for d, w in TAIL_WELL]
    top = [(d, 1.80, w) for d, w in TAIL_WELL]
    for i in range(4):
        j = (i + 1) % 4
        q = [rim[i], rim[j], top[j], top[i]]
        skin.face(q, k.sub(k.mid(rim + top), k.mid(q)), "well")
    skin.face(top, (0, -1, 0), "well")
    return skin, fixed, glass, doors


def nose(p):
    p.loft([[(d, h0, -a), (d, h0, a), (d, (h0 + h1) / 2, a * 1.12), (d, h1, b), (d, h1, -b), (d, (h0 + h1) / 2, -a * 1.12)]
            for d, h0, h1, a, b in ((0.0, 1.43, 1.53, .13, .08), (0.14, 1.41, 1.60, .22, .11), (0.45, 1.41, 1.73, .335, .16))], caps=(True, False))
    p.box(.44, .60, 1.05, 1.42, -.24, .24, "well")
    for s in S:                                     # air data probes
        p.rod([(.62, 1.52, s * .42), (.60, 1.50, s * .52), (.34, 1.49, s * .55)], .016, 5, "steel")
        p.tube((1.02, 1.30, s * .53), (1.02, 1.30, s * .575), .06, .045, 8, "metal")
    p.slab([(4.42, 3.18, 0), (4.62, 3.50, 0), (4.70, 3.50, 0), (4.66, 3.36, 0)], .03, "metal")
    p.slab([(2.02, .92, 0), (2.06, .72, 0), (2.17, .72, 0), (2.24, .90, 0)], .03, "metal")
    for d, h in ((7.6, .88), (10.4, 1.62)):
        p.slab([(d - .10, h + .02, 0), (d - .02, h - .18, 0), (d + .06, h - .18, 0), (d + .10, h + .04, 0)], .03, "metal")


def pylon(p):
    """The collar the rotor head turns on, and the cooling screen in front of it."""
    p.loft([oval((5.62, h, 0), a, b, 14) for h, a, b in ((3.40, .80, .44), (3.64, .80, .46), (3.75, .84, .53), (3.81, .85, .54))], caps=(False, True))
    a, b = BODY[6][1][5], BODY[7][1][5]
    q = [(4.62, lerp(a[0], b[0], .5) + .008, -.26), (4.62, lerp(a[0], b[0], .5) + .008, .26), (4.80, lerp(a[0], b[0], .8) + .008, .30), (4.80, lerp(a[0], b[0], .8) + .008, -.30)]
    p.face(q, (-1, 1, 0), "mesh")


def engines(p):
    # port: a tall black intake at the head of a long tapering housing
    def sec(d, h0, h1, w, g, s=1):
        """Five points from the body, round the outside, back to it."""
        return [(d, h0 - .10, s * g), (d, h0, s * (w - .10)), (d, h0 + .18, s * w), (d, h1 - .20, s * (w - .02)), (d, h1, s * (w - .18)), (d, h1 + .08, s * (g - .22))]
    rows = [sec(6.20, 2.42, 3.14, .88, .56), sec(7.20, 2.42, 3.14, .88, .56), sec(8.40, 2.42, 2.98, .76, .48), sec(9.90, 2.40, 2.58, .46, .28)]
    p.loft(rows, "nacelle", (False, False), skip=(5,), tol=.02)
    f, c = rows[0], (6.20, 2.78, .70)
    lip = [k.mix(q, c, .16) for q in f]
    deep = [(6.62, lerp(q[1], c[1], .2), lerp(q[2], c[2], .2)) for q in lip]
    for i in range(6):
        j = (i + 1) % 6
        p.face([f[i], f[j], lip[j], lip[i]], (-1, 0, 0), "nacelle")
        for q in k.flat([lip[i], lip[j], deep[j], deep[i]]):
            p.face(q, k.sub((6.4, *c[1:]), k.mid(q)), "duct")
    p.cap(deep, (-1, 0, 0), "duct")
    # starboard: a smooth bulge over the main engine, ending in the upturned exhaust
    rows = [sec(5.45, 2.52, 2.96, .70, .62, -1), sec(6.05, 2.42, 3.14, .84, .58, -1), sec(8.10, 2.42, 3.14, .84, .52, -1), sec(8.46, 2.43, 3.10, .81, .50, -1)]
    p.loft(rows, "nacelle", (True, False), skip=(5,), tol=.02)
    low = [[(d, h0 - .10, -g), (d, h0, -(w - .10)), (d, h0 + .16, -w), (d, h1, -w + .02), (d, h1, -.20)] for d, h0, h1, w, g in ((8.46, 2.43, 2.66, .81, .50), (9.74, 2.42, 2.62, .56, .32), (10.0, 2.44, 2.60, .44, .26))]
    p.loft(low, "nacelle", (False, True), skip=(4,), tol=.02)
    a = [(8.42, 2.74, -.44), (8.42, 2.74, -.83), (8.52, 3.26, -.64), (8.52, 3.30, -.16)]
    b = [(9.78, 2.66, -.26), (9.70, 2.72, -.76), (9.52, 3.20, -.56), (9.52, 3.24, -.10)]
    for i, m in ((0, "nacelle"), (2, "nacelle")):
        j = (i + 1) % 4
        for q in k.flat([a[i], a[j], b[j], b[i]]):
            p.face(q, (0, -1, 0) if i == 0 else (0, 1, 0), m)
    p.face(a, (-1, 0, 0), "nacelle"), p.face(b, (1, 0, 0), "nacelle")
    k.inset(p, [a[1], b[1], b[2], a[2]], .10, .22, "metal", "duct", out=(0, .3, -1))
    p.box(7.50, 7.57, 2.98, 3.06, -.86, -.70, "duct")


def wings(p):
    up = [(0, 1, 0)] * 4 + [(0, .75, .66), (0, .25, .97)]
    rows = [(4.78, 6.42, 1.92, 1.90, .60, .24), (4.80, 6.40, 1.92, 1.90, 1.35, .22), (5.00, 6.22, 1.87, 1.855, 2.45, .16), (5.19, 6.06, 1.82, 1.81, 3.52, .10),
            (5.32, 6.10, 1.77, 1.765, 3.74, .08), (5.62, 6.16, 1.46, 1.46, 3.88, .035)]
    for s in S:
        rings = [k.foil_ring((a, h0, s * w), (b, h1, s * w), t, (0, u[1], s * u[2])) for (a, b, h0, h1, w, t), u in zip(rows, up)]
        p.loft(rings, "wing", (False, True))
        p.box(5.40, 5.56, 1.76, 1.81, s * 3.72, s * 3.79, "navRed" if s > 0 else "navGreen")
        p.box(4.98, 5.06, 1.72, 1.80, s * 1.05, s * 1.25, "metal")           # attachment of the swing-out launcher


def tail(p):
    p.foil([((a, h, 0), (b, h, 0), t) for a, b, h, t in ((11.10, 12.84, 2.44, .24), (11.52, 12.90, 2.74, .24), (12.25, 13.20, 3.47, .20), (12.88, 13.46, 4.20, .18), (13.02, 13.52, 4.36, .16))],
           "fin", (False, False), up=(0, 0, 1))
    p.foil([((11.86, 2.14, 0), (12.88, 2.26, 0), .14), ((12.34, 1.66, 0), (13.20, 1.66, 0), .08)], "fin", (False, True), up=(0, 0, 1))
    for s in S:                                     # tailplane
        p.foil([((11.18, 2.22, s * .16), (12.08, 2.20, s * .16), .13), ((11.36, 2.22, s * 1.28), (12.04, 2.20, s * 1.28), .08)], "wing", (False, False))
        p.foil([((11.36, 2.22, s * 1.28), (12.04, 2.20, s * 1.28), .08), ((11.52, 2.22, s * 1.38), (12.0, 2.20, s * 1.38), .03)], "wing", (False, True))
    p.tube((12.42, 2.36, -.13), (12.70, 2.36, -.17), .06, .05, 8, "metal", (True, False))
    c = (13.14, 4.44, 0)                            # gearbox: the pod runs aft, the rotor's shaft housing up to starboard
    p.loft([ring((d, h, w), (1, 0, 0), r, 10) for d, h, w, r in ((12.84, 4.42, 0, .11), (12.92, 4.43, 0, .20), (13.06, 4.44, 0, .25), (13.26, 4.43, .02, .245), (13.56, 4.40, .05, .17), (13.96, 4.37, .06, .075))], "fin")
    p.loft([ring(add(c, k.sub(add(TAIL_HUB, mul(AXIS, x)), TAIL_HUB)), AXIS, r, 10) for x, r in ((0, .23), (.30, .20), (.36, .15))], "fin", (False, True))
    p.tube(add(c, mul(AXIS, .34)), add(c, mul(AXIS, .52)), .07, n=6, mat="metal", caps=(False, False))
    p.tube((13.96, 4.37, .06), (14.02, 4.37, .06), .07, .05, 8, "navWhite")


CANT = 20.0
AXIS = (0.0, math.sin(math.radians(CANT)), -math.cos(math.radians(CANT)))
TAIL_HUB = add((13.14, 4.44, 0), mul(AXIS, .60))


# ══ Moving parts ══════════════════════════════════════════════════════════════
def sensor():
    yaw, ball = Part("turret"), Part("turret")
    c = (.27, 1.23)
    yaw.tube((c[0], 1.42, 0), (c[0], 1.34, 0), .15, n=10, mat="metal")
    ball.loft([ring((*c, w), (0, 0, 1), r, 10) for w, r in ((-.17, .11), (-.12, .18), (.12, .18), (.17, .11))], "turret")
    x = c[0] - .18 * math.cos(math.pi / 10) - .005
    y = .18 * math.sin(math.pi / 10) - .004
    for w0, w1, m in ((-.105, .015, "lens"), (.035, .105, "lensRed")):
        ball.face([(x, c[1] - y, w0), (x, c[1] - y, w1), (x, c[1] + y, w1), (x, c[1] + y, w0)], (-1, 0, 0), m)
    return yaw, ball, c


GUN = (1.34, .80)


def gun():
    """20 mm three-barrel gun in the chin turret."""
    bowl, cradle, barrels = Part("turret"), Part("gunmetal"), Part("gunmetal")
    bowl.loft([oval((d, h, 0), a, b, 14) for d, h, a, b in ((1.34, 1.04, .50, .42), (1.34, .84, .50, .42), (1.36, .66, .40, .33), (1.40, .56, .22, .18))], "turret", (False, True))
    cradle.box(.76, .98, .70, .90, -.10, .10, "gunmetal")
    cradle.tube((.78, .80, 0), (.52, .80, 0), .085, .07, 8, "metal")
    cradle.box(.60, .74, .86, .90, -.04, .04, "steel")
    for i in range(3):
        a = math.radians(90 + 120 * i)
        c = lambda d: (d, .80 + .036 * math.sin(a), .036 * math.cos(a))                                          # noqa: E731, B023
        barrels.tube(c(.54), c(-.24), .019, n=5, mat="gunmetal")
    barrels.tube((.12, .80, 0), (.08, .80, 0), .066, n=8, mat="metal")
    barrels.tube((-.14, .80, 0), (-.20, .80, 0), .066, n=8, mat="metal")
    return bowl, cradle, barrels


def main_gear(s):
    p = Part("strut")
    a, b, c = (2.88, 1.28, s * .62), (3.30, .52, s * 1.02), (MAIN_D, .28, s * 1.10)
    p.loft([ring(a, k.sub(b, a), .085, 6), ring(b, k.sub(b, a), .06, 6)], "strut")
    p.tube((3.22, 1.32, s * .62), k.mix((3.22, 1.32, s * .62), b, .6), .05, n=6, mat="strut")
    p.tube(k.mix((3.22, 1.32, s * .62), b, .55), b, .032, n=6, mat="steel")
    p.loft([ring(k.mix(a, b, .94), k.sub(c, b), .065, 6), ring(c, k.sub(c, b), .055, 6)], "strut")
    p.tube((MAIN_D, .28, s * 1.08), (MAIN_D, .28, s * 1.25), .045, n=6, mat="metal")
    k.wheel(p, MAIN_D, .28, s * 1.26, .28, .19)
    return p


def tail_gear():
    p = Part("strut")
    h = TAIL_WHEEL_H
    p.tube((9.10, 1.62, 0), (9.74, h + .42, 0), .06, .05, 6, "strut")
    p.tube((9.50, 1.62, 0), (9.74, h + .42, 0), .035, n=5, mat="steel")
    p.box(9.66, 9.84, h + .36, h + .44, -.09, .09, "strut")
    for s in S:
        p.slab([(9.70, h + .38, s * .08), (9.84, h + .38, s * .08), (TAIL_D + .05, h - .03, s * .08), (TAIL_D - .05, h - .03, s * .08)], .025, "strut")
    k.wheel(p, TAIL_D, h, 0, .22, .12, 10)
    return p


def launcher(s):
    """The integrated munitions launcher, stowed: four rails on a frame, behind the bay door."""
    p = Part("metal")
    for h in (1.26, 1.54):
        p.box(4.72, 6.20, h, h + .022, s * .20, s * .62, "metal")
    for d in (4.74, 6.14):
        p.box(d, d + .05, 1.03, 1.58, s * .388, s * .428, "strut")
    for w in (.28, .535):
        for h in (1.26, 1.54):
            p.box(4.80, 6.10, h - .03, h, s * w - .03, s * w + .03, "steel")
    return p


TUBES = [(1.42, .28), (1.42, .535), (1.14, .28), (1.14, .535)]

# ══ Rotors ════════════════════════════════════════════════════════════════════
HUB_H = 4.03


def rotor():
    head, cuffs, blades = Part("fin"), Part("gunmetal"), Part("rotor")
    c = (MAST_D, HUB_H, 0)
    def rg(h, r): return ring((MAST_D, h, 0), (0, 1, 0), r, 12, 2.0)
    open_at = (11, 2, 5, 8)                         # the four windows the blade cuffs come out of
    head.loft([rg(3.86, .46), rg(3.93, .64)], "fin", (True, False))
    head.loft([rg(3.93, .64), rg(4.14, .66)], "fin", (False, False), skip=open_at)
    head.loft([rg(4.14, .66), rg(4.215, .57), rg(4.255, .32)], "fin", (False, True))
    a, b, a2, b2 = rg(3.93, .64), rg(4.14, .66), rg(3.95, .36), rg(4.12, .36)
    for i in open_at:
        j = (i + 1) % 12
        for q in ([a[i], a[j], a2[j], a2[i]], [b[i], b[j], b2[j], b2[i]], [a[i], b[i], b2[i], a2[i]], [a[j], b[j], b2[j], a2[j]]):
            m = k.mid([a[i], a[j], b[i], b[j], a2[i], a2[j], b2[i], b2[j]])
            for f in k.flat(q):
                head.face(f, k.sub(m, k.mid(f)), "duct")
        q = [a2[i], a2[j], b2[j], b2[i]]
        head.face(q, k.sub(k.mid(q), (MAST_D, 4.03, 0)), "duct")
    head.tube((MAST_D, 3.70, 0), (MAST_D, 3.88, 0), .30, n=10, mat="gunmetal")
    for i in range(4):
        t = 45 + 90 * i
        r = math.radians(t)
        out = (-math.cos(r), 0, math.sin(r))
        at = lambda x: add(c, mul(out, x))                                                                       # noqa: E731, B023
        cuffs.loft([ring(at(x), out, q, 6, 0) for x, q in ((.36, .075), (.80, .075), (.86, .095), (.98, .095), (1.10, .06))], "gunmetal")
        k.blade(blades, c, t, [(1.02, .08, .16, .09), (1.42, .22, .46, .065), (5.25, .24, .50, .05), (5.80, .15, .37, .04), (6.096, -.03, .20, .02)], droop=.0025)
    return head, cuffs, blades


def tail_rotor():
    p = Part("rotor")
    d, h, w = TAIL_HUB
    p.loft([ring((d, h, w + x), (0, 0, 1), r, 10) for x, r in ((.12, .16), (.02, .185), (-.10, .16), (-.18, .07))], "fin")
    for i in range(4):
        k.tail_blade(p, (d, h, w - .02), 45 + 90 * i, .22, 1.28, .22, .035)
    return p


# ══ Cockpit ═══════════════════════════════════════════════════════════════════
def cockpit():
    p = Part("lining")
    sill = lambda d: interp([(1.30, 1.74), (2.36, 1.88), (2.95, 2.24), (4.30, 2.30)], d)[0]                      # noqa: E731
    k.tub(p, BODY, [(1.40, 1.16), (2.98, 1.44), (4.28, 1.44)], 1.40, 4.28, .50, sill)
    k.panel(p, 2.02, 1.52, 1.93, .43, [(-.37, -.02, .08, .34, "mfd2"), (.02, .37, .08, .34, "mfd3")], hood=.2, lean=.08)
    k.seat(p, 2.70, 1.58, 1.16)
    k.pedals(p, 2.06, 1.16)
    k.panel(p, 3.20, 1.80, 2.22, .43, [(-.37, -.02, .08, .34, "mfd1"), (.02, .37, .08, .34, "mfd2")], hood=.18, lean=.06, depth=.12)
    k.seat(p, 3.88, 1.88, 1.44)
    k.pedals(p, 3.34, 1.44)
    for d, f, h in ((2.36, 1.16, 1.72), (3.54, 1.44, 2.02)):            # fly-by-wire: a stick on each side console
        for s in S:
            p.loft([[(x, f, s * .35), (x, f, s * .50), (x, h, s * .50), (x, h - .02, s * .35)] for x in (d - .26, d + .52)], "panel")
            p.tube((d, h - .02, s * .43), (d - .015, h + .06, s * .43), .022, n=5, mat="metal")
            p.box(d - .035, d + .015, h + .06, h + .18, s * .43 - .022, s * .43 + .022, "grip")
    p.box(4.20, 4.28, 1.44, 2.84, -.38, .38, "lining")
    return p


# ══ Paint ═════════════════════════════════════════════════════════════════════
def details(painter, g, col, side, wall):
    """The maker's shield on the pylon, and soot behind the exhaust."""
    if not wall or g.chart.bone not in ("fuselage", "engines"):
        return
    c, top, w, D = 5.00, 3.04, .205, g.D
    v = (top - g.y) / .50
    half = np.where(v < .55, w, w * np.sqrt(np.clip(1 - ((v - .55) / .45) ** 2, 0, 1)))
    d = np.abs(g.z - c)
    inn = (v >= 0) & (v <= 1) & (d <= half)
    white = np.zeros(inn.shape, bool)
    core = (v >= .05) & (v <= .93) & (d <= half - 1.2 / D)
    white |= inn & ~core
    white |= core & line(g.y, top - .16, D)
    white |= core & (v > .42) & (np.abs(np.abs(g.z - c) - np.abs(g.y - (top - .29))) < .6 / D)
    white |= core & (v > .38) & (d < .6 / D)
    col[white] = rgb(196, 197, 190)
    bits = text_bitmap("BELL", max(5, int(.10 * D)))
    painter.text(g, col, "BELL", c - bits.shape[1] / D / 2, top - .14, .10, rgb(196, 197, 190), side)
    if side < 0:
        col[(g.z > 9.75) & (g.z < 11.4) & (g.y > 2.25)] *= .92


SCHEME = Scheme(
    rgb(86, 84, 76), split=1.74, seams=.76, extra=details, belly=rgb(75, 73, 66),
    stations=[(0.62, 0, 1.74), (1.24, 0, 9), (1.95, 0, 1.74), (3.52, 0, 1.74), (4.38, 0, 9), (6.44, 0, 2.4), (6.95, 1.6, 9), (8.00, 0, 2.4), (8.64, 2.0, 9), (9.72, 0, 9), (10.76, 0, 9), (11.52, 0, 9)],
    waterlines=[(1.74, 0.6, 12.9), (2.36, 4.4, 9.7)],
    panels=[(0, 4.53, 6.34, .93, 1.62, "line"), (0, 2.56, 3.42, .99, 1.58, "line"), (0, .74, 1.02, 1.18, 1.34, "line"), (0, 2.02, 2.42, 1.10, 1.40, "line"), (0, 7.05, 7.60, 1.12, 1.62, "hatch"), (0, 8.20, 8.80, 1.40, 1.68, "line"), (0, 6.95, 7.45, 1.90, 2.22, "line"),
            (0, 8.18, 8.52, 1.86, 1.93, "light"), (0, 10.05, 10.50, 1.92, 2.16, "hatch"), (-1, 5.80, 6.70, 2.62, 3.02, "line"), (-1, 7.02, 7.40, 2.56, 2.72, "vent"), (-1, 7.50, 7.58, 2.80, 3.10, "slot"),
            (1, 7.95, 8.60, 2.56, 2.72, "vent"), (0, 5.20, 5.62, 2.44, 2.60, "vent"), (0, 3.66, 3.80, 1.90, 2.02, "warn"), (0, .58, .70, 1.50, 1.60, "slot")],
    texts=[(s, "BELL  360  INVICTUS", 1.30, 1.57, .15, rgb(196, 197, 190)) for s in S],
)
SCHEME.fin_ribs = (2.72, 3.30, 4.02)
SCHEME.rotor_station = MAST_D
SCHEME.pod = rgb(70, 70, 64)
SCHEME.well = rgb(74, 74, 70)


def bones():
    skin, fixed, glass, doors = fuselage()
    for f in (nose, pylon, tail):
        f(skin)
    eng, wing = Part("nacelle"), Part("wing")
    engines(eng), wings(wing)
    yaw, ball, sc = sensor()
    bowl, cradle, barrels = gun()
    head, cuffs, blades = rotor()
    R = "move_attitude"
    out = [
        bone("root", None), bone(R, "root", (MAIN_D, 0, 0), rotation=[-ATTITUDE, 0, 0]),
        bone("fuselage", R, part=skin), bone("canopy_frame", R, part=fixed), bone("engines", R, part=eng), bone("wings", R, part=wing), bone("cockpit", R, part=cockpit()),
        bone("move_canopyGlass", R, part=glass),
    ]
    for n, o in (("Gunner", (2.4, 2.58, .36)), ("Pilot", (3.74, 2.98, .36))):
        out += [bone(f"move_canopy{n}", R, o, doors[n][0]), bone(f"move_canopy{n}Glass", f"move_canopy{n}", o, doors[n][1])]
    hub = (MAST_D, HUB_H, 0)
    out += [
        bone("propellerBase", R, (MAST_D, 3.80, 0), rotation=[MAST_TILT, 0, 0]), bone("move_propeller", "propellerBase", hub, head),
        bone("move_hubArms", "move_propeller", hub, cuffs), bone("move_blades", "move_propeller", hub, blades),
        bone("tailPropellerBase", R, TAIL_HUB, rotation=[0, 0, CANT]), bone("move_tailPropeller", "tailPropellerBase", TAIL_HUB, tail_rotor()),
        bone("move_flirYaw", R, (sc[0], sc[1], 0), yaw), bone("move_flirPitch", "move_flirYaw", (sc[0], sc[1], 0), ball),
        bone("turret", R, (GUN[0], 1.0, 0), bowl), bone("barrel", "turret", (.94, GUN[1], 0), cradle), bone("move_gunBarrels", "barrel", (.54, GUN[1], 0), barrels), bone("flare", "barrel", (-.28, GUN[1], 0)),
        bone("move_gearTail", R, (9.10, 1.62, 0), tail_gear()),
    ]
    n = 0
    for s in S:
        t = "L" if s > 0 else "R"
        door = Part("hull")
        k.patch(door, BODY, BAY, s)
        out.append(bone(f"move_bayDoor{t}", R, (5.4, .97, s * .67), door))
        out.append(bone(f"move_launcher{t}", R, (5.4, 1.60, s * .45), launcher(s)))
        for h, w in TUBES:
            m = Part("missile")
            k.hellfire(m, 4.62, h, s * w)
            out.append(bone(f"move_hellfire{n}", f"move_launcher{t}", (4.62, h, s * w), m))
            n += 1
        door = Part("hull")
        k.patch(door, BODY, GEAR, s)
        out.append(bone(f"move_gearDoor{t}", R, (2.99, 1.56, s * .745), door, rotation=[0, 0, -s * 88]))
        out.append(bone(f"move_gearMain{t}", R, (2.88, 1.28, s * .62), main_gear(s)))
        door = Part("hull")
        belly = [(8.78, 1.143), (9.62, 1.396)]
        door.slab([(belly[0][0], belly[0][1] + .012, s * .004), (belly[1][0], belly[1][1] + .012, s * .004), (belly[1][0], belly[1][1] + .012, s * .15), (belly[0][0], belly[0][1] + .012, s * .15)], .02, "hull", "well")
        out.append(bone(f"move_gearDoorTail{t}", R, (9.2, 1.27, s * .15), door, rotation=[0, 0, -s * 84]))
    return out


SOLIDS = {"glass", "metal", "gunmetal", "strut", "steel", "frame", "lens", "lensRed", "duct", "seeker", "missile", "band", "rotorTip", "grip", "strap", "seat", "armour",
          "glare", "brass", "navRed", "navGreen", "navWhite", "formation", "orange"}
POSES = {"open": {"move_bayDoorL": [0, 0, 92], "move_bayDoorR": [0, 0, -92], "move_launcherL": [0, 0, 0, .66, 0, 0], "move_launcherR": [0, 0, 0, -.66, 0, 0],
                  "move_canopyGunner": [0, 0, -65], "move_canopyPilot": [0, 0, -65]},
         "fly": {"move_attitude": [ATTITUDE, 0, 0], "move_gearDoorL": [0, 0, 88], "move_gearDoorR": [0, 0, -88], "move_gearDoorTailL": [0, 0, 84], "move_gearDoorTailR": [0, 0, -84]}}

if __name__ == '__main__':
    k.write(NAME, bones(), Painter(SCHEME), density=46, fine={"tubes": 1.6, "panel": 1.6, "rotor": 0.5, "lining": 0.6, "floor": 0.6, "well": 0.6, "mfd1": 2.4, "mfd2": 2.4, "mfd3": 2.4, "wheel": 1.2}, solids=SOLIDS, poses=POSES)
