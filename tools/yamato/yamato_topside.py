"""
Yamato's topside as of 7 April 1945: main and secondary turrets, 12.7 cm and 25 mm AA, 13.2 mm
MGs, the superstructure (tower bridge, funnel, mainmast, aft director), radars, searchlights
and the aviation gear. Positions were measured on the 1945 line drawing (see
yamato_lines.py for the frame); drawing x -> d = (4060 - x) / 15.407, plan rows -> w =
(392 - row) * 0.951 / 15.407, profile rows -> h = (1656 - row) / 15.407.

Every builder returns bone tuples: (name, parent, pivot (metres d, h, w), mesh or None).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402
import yamato_lines as L  # noqa: E402
from yamato_parts import (Frame, prism, box, cylinder, vcyl, tub, octagon_shield, rrect, ellipse,  # noqa: E402
                          octagon, face_out)

CAMBER = 0.35


def deck_top(d, w=0.0):
    """Deck surface height at (d, w), with camber."""
    hd = L.deck_h(d)
    we = L.side_half(d, hd)
    f = min(1.0, abs(w) / we) if we > 0 else 1.0
    return hd + CAMBER * min(1.0, we / L.SIDE_MAX) * (1 - f * f)


def xd(x):
    return (4060 - x) / 15.407


def yw(row):
    return (392 - row) * 0.951 / 15.407


def rh(row):
    return (1656 - row) / 15.407


# ══ Main battery: three triple 46 cm Type 94 turrets ═══════════════════════════
# Gunhouse (local x forward, measured on turret No.1): back wall 10.7 m behind the barbette
# centre, sloped face from 6.8 m (base) to 3.9 m (roof) ahead of it, 4.3 m tall, 11.8 m wide
# at the back narrowing to 8.6 m at the face; 15 m rangefinder across the rear with its
# hoods outside the walls. Guns 3.1 m apart; trunnions 4.0 m ahead of the centre, 2.05 m
# above the gunhouse floor; barrels 21.13 m with 6 m behind the trunnions.
MAIN_TURRETS = [  # n, barbette centre d, gunhouse floor h, facing (+1 bow, -1 stern)
    (1, xd(2845), 5.65, 1), (2, xd(2495), 8.6, 1), (3, xd(1040), 7.55, -1)]
MT_GUN_Z = (3.1, 0.0, -3.1)
MT_TRUNNION_X, MT_AXIS_Y = 4.0, 2.05
MT_BARREL = (-2.0, 19.1)               # local x of breech end and muzzle (21.1 m)


def main_turret(n, pd, base_h, facing):
    bones = []
    f = Frame(pd, base_h, 0.0, -facing, 0.0)
    barb = Mesh()
    deck = deck_top(pd)
    vcyl(barb, pd, 0.0, deck - 0.4, base_h + 0.05, 6.6, n=20, caps=False)
    bones.append((f"barbette{n}", "mainBattery", (pd, deck, 0.0), barb))

    m = Mesh()
    bottom = [(-10.7, -5.9), (4.0, -5.9), (6.8, -4.3), (6.8, 4.3), (4.0, 5.9), (-10.7, 5.9)]
    top = [(-9.7, -5.6), (2.3, -5.6), (3.9, -4.1), (3.9, 4.1), (2.3, 5.6), (-9.7, 5.6)]
    f.prism(m, bottom, 0.0, 4.3, top=top)
    f.prism(m, [(-11.2, -6.1), (6.9, -6.1), (6.9, 6.1), (-11.2, 6.1)], -0.35, 0.0, caps=(True, False))   # skirt
    # 15 m rangefinder across the rear, hoods outboard of the walls
    f.tube_z(m, -7.8, 3.5, -7.6, 7.6, 0.55, n=8)
    for s in (1, -1):
        f.box(m, -8.9, -6.8, 2.7, 4.3, s * 6.3, s * 7.9)
    # periscope hoods and roof ventilators
    for z in (-3.1, 0.0, 3.1):
        f.box(m, -1.2, 0.2, 4.3, 4.85, z - 0.45, z + 0.45)
    f.box(m, -9.2, -7.0, 4.3, 4.7, -1.2, 1.2)
    pivot = f(0, 0, 0)
    bones.append((f"move_turret{n}", "mainBattery", pivot, m))

    trunnion = f(MT_TRUNNION_X, MT_AXIS_Y, 0.0)
    guns = Mesh()
    face_x = 6.8 - (6.8 - 3.9) * (MT_AXIS_Y / 4.3)
    for z in MT_GUN_Z:                      # canvas blast bags round each gun port
        f.tube(guns, face_x - 0.6, face_x + 1.5, MT_AXIS_Y, z, (1.0, 0.72), n=10)
    bones.append((f"move_turret{n}Guns", f"move_turret{n}", trunnion, guns))
    for z, tag in zip(MT_GUN_Z, "LCR"):
        tube = Mesh()
        x0, x1 = MT_TRUNNION_X + MT_BARREL[0], MT_TRUNNION_X + MT_BARREL[1] - 4.0
        f.tube(tube, x0, x0 + 9.0, MT_AXIS_Y, z, (0.66, 0.56), n=10)
        f.tube(tube, x0 + 9.0, x1 - 0.5, MT_AXIS_Y, z, (0.56, 0.42), n=10, caps=False)
        f.tube(tube, x1 - 0.5, x1, MT_AXIS_Y, z, 0.48, n=10)
        bones.append((f"turret{n}Tube{tag}", f"move_turret{n}Guns", trunnion, tube))
        bones.append((f"turret{n}Flare{tag}", f"turret{n}Tube{tag}", f(x1, MT_AXIS_Y, z), None))
    return bones


# ══ Secondary battery: two triple 15.5 cm turrets on the centreline ═════════════
SEC_TURRETS = [  # n, centre d, pedestal foot h, gunhouse floor h, facing
    (1, xd(2237), None, rh(1450), 1), (2, xd(1290), None, rh(1460), -1)]
ST_GUN_Z = (1.55, 0.0, -1.55)
ST_TRUNNION_X, ST_AXIS_Y = 1.6, 1.55


def sec_turret(n, pd, foot_h, base_h, facing):
    bones = []
    f = Frame(pd, base_h, 0.0, -facing, 0.0)
    ped = Mesh()
    foot = deck_top(pd) - 0.3 if foot_h is None else foot_h
    vcyl(ped, pd, 0.0, foot, base_h, 3.4, n=16, caps=False)
    # ring of portholes/doors is painted; a collar where the gunhouse sits
    vcyl(ped, pd, 0.0, base_h - 0.6, base_h, 3.7, n=16)
    bones.append((f"secPedestal{n}", "secondaryBattery", (pd, foot, 0.0), ped))
    m = Mesh()
    outline = [(-5.3, -3.7), (1.6, -3.7), (2.9, -2.9), (3.4, -1.5), (3.4, 1.5), (2.9, 2.9), (1.6, 3.7), (-5.3, 3.7)]
    top = [(-5.0, -3.5), (1.4, -3.5), (2.5, -2.7), (2.9, -1.4), (2.9, 1.4), (2.5, 2.7), (1.4, 3.5), (-5.0, 3.5)]
    f.prism(m, outline, 0.0, 3.1, top=top, caps=(True, True))
    f.tube_z(m, -4.3, 2.6, -4.7, 4.7, 0.35, n=6)                     # 8 m rangefinder
    for s in (1, -1):
        f.box(m, -4.9, -3.7, 2.1, 3.1, s * 4.2, s * 5.0)
    # light tripod on the roof
    apex = (-0.8, 6.0, 0.0)
    for a in ((-2.6, 3.1, 1.3), (-2.6, 3.1, -1.3), (0.6, 3.1, 0.0)):
        f.strut(m, a, apex, r=0.1, n=4)
    bones.append((f"move_sec{n}", "secondaryBattery", f(0, 0, 0), m))
    trunnion = f(ST_TRUNNION_X, ST_AXIS_Y, 0.0)
    bones.append((f"move_sec{n}Guns", f"move_sec{n}", trunnion, None))
    for z, tag in zip(ST_GUN_Z, "LCR"):
        tube = Mesh()
        x0, x1 = ST_TRUNNION_X - 2.0, ST_TRUNNION_X + 7.3
        f.tube(tube, x0, x1, ST_AXIS_Y, z, (0.3, 0.2), n=8)
        f.tube(tube, x1 - 0.3, x1, ST_AXIS_Y, z, 0.24, n=8, caps=False)
        bones.append((f"sec{n}Tube{tag}", f"move_sec{n}Guns", trunnion, tube))
        bones.append((f"sec{n}Flare{tag}", f"sec{n}Tube{tag}", f(x1, ST_AXIS_Y, z), None))
    return bones


# ══ 12.7 cm Type 89 twin mounts ═════════════════════════════════════════════════
# Port side as drawn (starboard mirrored): outer row shielded, inner row open in tubs.
AA127 = [  # (x, row) on the plan, shielded?, platform h
    ((1608, 186), True, 10.0), ((1772, 214), True, 10.0), ((1948, 208), True, 10.0),
    ((1574, 280), False, 13.0), ((1696, 268), False, 13.0), ((1854, 268), False, 13.0)]


def aa127_mounts():
    bones = []
    k = 0
    for side, tag in ((1, "P"), (-1, "S")):
        for (x, row), shielded, ph in AA127:
            k += 1
            d, w = xd(x), side * yw(row)
            name = f"aa127{tag}{AA127.index(((x, row), shielded, ph)) + 1}"
            plat = Mesh()
            tub(plat, d, w, ph, 3.3, rim_h=0.0 if shielded else 1.0, base_h=deck_top(d, w) - 0.2, n=14)
            bones.append((f"{name}Tub", "aa127", (d, ph, w), plat))
            f = Frame(d, ph, w, 0.0, side)          # facing outboard
            m = Mesh()
            if shielded:
                f.prism(m, rrect(-0.3, 0.0, 2.2, 2.3, 1.3, 2), 0.0, 2.7, top=rrect(-0.45, 0.0, 1.95, 2.05, 1.1, 2))
                f.box(m, -2.4, -1.4, 2.7, 3.0, -0.6, 0.6)              # roof sighting hood
            else:
                f.box(m, -0.7, 0.7, 0.0, 1.0, -0.7, 0.7)               # pedestal
                f.box(m, -1.6, -0.6, 0.3, 1.5, -1.8, -1.0)             # layer's and trainer's
                f.box(m, -1.6, -0.6, 0.3, 1.5, 1.0, 1.8)               # platforms
                f.box(m, -1.1, 1.2, 1.0, 1.25, -1.9, 1.9)              # carriage deck
            bones.append((f"move_{name}", "aa127", (d, ph, w), m))
            trunnion = f(0.6, 1.55, 0.0)
            g = Mesh()
            if not shielded:
                f.box(g, -1.0, 1.3, 1.25, 1.95, -0.95, 0.95)           # cradle
            for z in (0.55, -0.55):
                f.tube(g, -1.4, 4.4, 1.55, z, (0.2, 0.15), n=6)
            bones.append((f"move_{name}Guns", f"move_{name}", trunnion, g))
            for z, lt in ((0.55, "L"), (-0.55, "R")):
                bones.append((f"{name}Flare{lt}", f"move_{name}Guns", f(4.4, 1.55, z), None))
    return bones


# ══ 25 mm Type 96: 50 triple mounts and 12 singles ══════════════════════════════
# Port side as drawn; each entry: (x, row), kind, floor height (None = deck), parent bone.
# kinds: "tub" (open tub on a column), "edge" (shielded mount in a deck-edge tub),
# "octagon" (shielded mount behind an octagonal splinter wall on deck), "roof" (on a turret).
AA25 = [
    ((1602, 100), "edge", None), ((1690, 100), "edge", None), ((1778, 100), "edge", None),
    ((1864, 100), "edge", None), ((1954, 100), "edge", None),
    ((1528, 154), "tub", 10.0), ((1478, 210), "tub", 10.0), ((1448, 280), "tub", 13.0),
    ((2004, 158), "tub", 10.0), ((2040, 218), "tub", 10.0), ((2018, 272), "tub", 13.0),
    ((2068, 314), "tub", 13.0), ((1516, 316), "tub", 17.0), ((1380, 352), "tub", 17.0),
    ((1268, 240), "octagon", None), ((1358, 220), "octagon", None), ((2126, 252), "octagon", None),
    ((930, 238), "octagon", None), ((2314, 254), "octagon", None), ((2590, 212), "octagon", None),
    ((2434, 324), "roof2", None), ((1096, 326), "roof3", None),
    ((442, 168), "edge", None), ((540, 158), "edge", None), ((75, 333), "tub", None),
]
AA25_SINGLES = [62.0, 70.0, 87.0, 212.0, 220.0, 229.0]   # stations along the deck edges (approximate)


def aa25_triple(name, parent, d, h, w, facing_w, shielded):
    """Triple mount: yaw bone at the pedestal, pitch bone at the trunnions (about 50 polys)."""
    bones = []
    f = Frame(d, h, w, 0.0, facing_w)
    m = Mesh()
    f.box(m, -0.9, 0.9, 0.0, 0.22, -0.9, 0.9)                            # training base
    f.box(m, -0.3, 0.3, 0.22, 0.95, -0.3, 0.3)                           # pedestal
    f.box(m, -0.75, -0.15, 0.3, 0.75, -1.25, 1.25)                       # gunners' seats/sights
    if shielded:
        f.box(m, 0.75, 0.85, 0.22, 1.7, -1.25, 1.25)                     # blast shield
    bones.append((f"move_{name}", parent, (d, h, w), m))
    trunnion = f(0.0, 1.1, 0.0)
    g = Mesh()
    f.box(g, -0.7, 0.65, 0.9, 1.3, -0.62, 0.62)                          # cradle
    f.box(g, -0.15, 0.45, 1.3, 1.62, -0.6, 0.6)                          # magazines
    for z in (0.42, 0.0, -0.42):
        f.box(g, 0.2, 2.6, 1.07, 1.19, z - 0.065, z + 0.065)             # barrels
    bones.append((f"move_{name}Guns", f"move_{name}", trunnion, g))
    bones.append((f"{name}Flare", f"move_{name}Guns", f(2.6, 1.13, 0.0), None))
    return bones


def turret_roof_point(n, x, row):
    """A point on a main turret's roof, as drawn with the turret trained fore-and-aft."""
    for tn, pd, base_h, facing in MAIN_TURRETS:
        if tn == n:
            return xd(x), base_h + 4.3, yw(row)


def aa25_mounts():
    bones = []
    tubs_p = Mesh()
    k = 0
    for side, tag in ((1, "P"), (-1, "S")):
        for (x, row), kind, fh in AA25:
            k += 1
            name = f"aa25_{k:02d}"
            d, w = xd(x), side * yw(row)
            parent = "aa25"
            if kind.startswith("roof"):
                n = int(kind[-1])
                d, h, w0 = turret_roof_point(n, x, row)
                w = side * w0
                bones += aa25_triple(name, f"move_turret{n}", d, h, w, side, False)
                continue
            deck = deck_top(d, w)
            if kind == "edge":
                h = deck + 0.15
                tub(tubs_p, d, w, h, 1.85, rim_h=0.9, n=10)
                bones += aa25_triple(name, parent, d, h, w, side, True)
            elif kind == "octagon":
                h = deck + 0.05
                octagon_shield(tubs_p, d, w, h, 1.9, h=1.3)
                bones += aa25_triple(name, parent, d, h, w, side, True)
            else:
                h = deck + 0.15 if fh is None else fh
                tub(tubs_p, d, w, h, 1.85, rim_h=0.9, base_h=deck - 0.2 if fh else None, n=10)
                bones += aa25_triple(name, parent, d, h, w, side, False)
    bones.insert(0, ("aa25Tubs", "aa25", (0, 0, 0), tubs_p))
    # singles: simplified, one static group
    s = Mesh()
    for side in (1, -1):
        for d in AA25_SINGLES:
            we = L.side_half(d, L.deck_h(d)) - 1.2
            w = side * we
            h = deck_top(d, w)
            f = Frame(d, h, w, 0.0, side)
            f.box(s, -0.25, 0.25, 0.0, 1.0, -0.25, 0.25)
            f.box(s, -0.5, 0.4, 0.95, 1.2, -0.12, 0.12)
            f.box(s, 0.4, 2.3, 1.03, 1.13, -0.05, 0.05)
            f.box(s, 0.3, 0.38, 0.4, 1.5, -0.6, 0.6)
    bones.append(("aa25Singles", "aa25", (0, 0, 0), s))
    return bones


# ══ 13.2 mm Type 93 twin MGs on the bridge wings ═══════════════════════════════
MG132 = (xd(2045), 22.3, 7.4)


def mg132_mounts():
    bones = []
    d, h, w0 = MG132
    for side, tag in ((1, "P"), (-1, "S")):
        w = side * w0
        f = Frame(d, h, w, 0.0, side)
        m = Mesh()
        f.box(m, -0.2, 0.2, 0.0, 0.9, -0.2, 0.2)
        f.box(m, -0.5, 0.4, 0.85, 1.15, -0.35, 0.35)
        for z in (0.18, -0.18):
            f.box(m, 0.3, 1.9, 0.95, 1.03, z - 0.04, z + 0.04)
        bones.append((f"move_mg132{tag}", "mg132", (d, h, w), m))
    return bones


# ══ Superstructure ═════════════════════════════════════════════════════════════
def deckhouse():
    """Stepped deckhouses amidships (from the plan and profile): the base block on the deck
    carrying the shielded 12.7 cm mounts, a second level for the open mounts and inner 25 mm
    tubs, and the funnel/tower base."""
    m = Mesh()
    d_fwd, d_aft = xd(2130), xd(1330)
    base = deck_top((d_fwd + d_aft) / 2) - 0.3
    prism(m, rrect((d_fwd + d_aft) / 2, 0.0, (d_aft - d_fwd) / 2, 10.3, 3.0, 2), base, 10.0)
    d2f, d2a = xd(2125), xd(1400)
    prism(m, rrect((d2f + d2a) / 2, 0.0, (d2a - d2f) / 2, 8.0, 3.0, 2), 10.0, 13.0)
    d3f, d3a = xd(2125), xd(1430)
    prism(m, rrect((d3f + d3a) / 2, 0.0, (d3a - d3f) / 2, 5.6, 2.5, 2), 13.0, 17.0)
    # AA crew shelters added on the upper deck in 1944 (forward, either side)
    for side in (1, -1):
        d0, d1 = xd(2219), xd(2150)
        box(m, d0, d1, deck_top(d1) - 0.2, deck_top(d1) + 2.4, side * 2.1, side * 6.3)
    return m


def tower():
    """Tower bridge: tiers measured on the profile (heights) and plan (widths)."""
    m = Mesh()
    tiers = [  # (fwd x, aft x, h0, h1, half width, corner r)
        (2124, 1924, 17.0, 18.6, 8.9, 3.0),
        (2103, 1924, 18.6, 26.4, 6.5, 2.4),
        (2079, 1924, 26.4, 28.0, 5.6, 2.2),
        (2049, 1924, 28.0, 34.1, 5.0, 2.0),
    ]
    for xf, xa, h0, h1, hw, r in tiers:
        df, da = xd(xf), xd(xa)
        prism(m, rrect((df + da) / 2, 0.0, (da - df) / 2, hw, r, 2), h0, h1)
    # bridge levels: wide platforms with splinter shielding
    for xf, xa, h, hw in ((2105, 1915, 22.1, 7.9), (2070, 1915, 29.0, 6.4), (2065, 1910, 34.1, 6.3)):
        df, da = xd(xf), xd(xa)
        prism(m, rrect((df + da) / 2, 0.0, (da - df) / 2, hw, 2.0, 2), h, h + 0.35, caps=(True, False))
        prism(m, rrect((df + da) / 2 - 0.2, 0.0, (da - df) / 2 - 0.4, hw - 0.1, 1.8, 2), h + 0.35, h + 1.25)
    # Type 22 surface-search radars (horn pairs) on the tower sides
    for side in (1, -1):
        d = xd(1975)
        box(m, d - 0.7, d + 0.7, 30.8, 32.4, side * 5.0, side * 6.4)
        for hh in (31.15, 32.05):
            cylinder(m, (d, hh, side * 6.4), (d, hh, side * 7.6), (0.25, 0.55), n=6, caps=False)
    return m


def director():
    """Main battery director (two stacked houses, measured 35.4-39.3 m) carrying the 15 m
    rangefinder across it and the Type 21 air-search mattress above its face."""
    m = Mesh()
    df, da = xd(2023), xd(1948)
    prism(m, rrect((df + da) / 2, 0.0, (da - df) / 2, 3.0, 1.2, 2), 34.8, 37.4)
    df2, da2 = xd(2011), xd(1964)
    prism(m, rrect((df2 + da2) / 2, 0.0, (da2 - df2) / 2, 2.4, 1.0, 2), 37.4, 39.3)
    d = (df + da) / 2
    cylinder(m, (d + 0.3, 36.4, -8.6), (d + 0.3, 36.4, 8.6), 0.55, n=8)
    for sd in (1, -1):
        box(m, d - 0.6, d + 1.2, 35.7, 37.1, sd * 7.6, sd * 8.9)
    # Type 21 mattress above the director's face
    box(m, df2 + 0.4, df2 + 0.8, 39.3, 39.6, -0.3, 0.3)
    box(m, df2 + 0.25, df2 + 0.4, 39.4, 41.2, -1.9, 1.9)
    for hh in (39.6, 40.4, 41.1):
        box(m, df2 + 0.2, df2 + 0.45, hh, hh + 0.12, -1.95, 1.95)
    vcyl(m, d + 0.8, 0.0, 39.3, 42.0, 0.12, n=4)                     # topmast
    return m


def funnel():
    """Single funnel raked ~26 deg aft, elliptical, rising from a wide base housing that carries
    the searchlight platforms (h 17-21.8); grille cap sloping down aft as drawn."""
    m = Mesh()
    hf, ha = xd(1810), xd(1560)
    prism(m, rrect((hf + ha) / 2, 0.0, (ha - hf) / 2, 5.6, 2.6, 2), 17.0, 21.8)
    # long elliptical trunk (14.6 m at the base, 12.5 m at the cap), front edge raked ~12 deg
    base_c, top_c = xd(1723), xd(1683)
    levels = [(21.0, base_c, 6.8, 4.4), (25.5, (base_c + top_c) / 2, 6.2, 4.15), (29.7, top_c, 5.6, 3.9)]
    rings = [ellipse(dc, 0.0, a, b, 16) for _, dc, a, b in levels]
    for (h0, *_), (h1, *_), r0, r1 in zip(levels, levels[1:], rings, rings[1:]):
        prism(m, r0, h0, h1, top=r1, caps=(False, False))
    # cap: a rim sloping down aft (~13 deg); the grille opening fills its after half
    rim = ellipse(top_c, 0.0, 5.8, 4.1, 16)
    slope = math.tan(math.radians(13))
    prism(m, rim, 29.4, 30.0, caps=(True, True), top_h=[30.0 + (top_c - p[0]) * slope for p in rim])
    gc = top_c + 2.3
    grille = ellipse(gc, 0.0, 3.0, 3.0, 12)
    prism(m, grille, 29.6, 30.0, top_h=[30.05 + (top_c - p[0]) * slope for p in grille])
    # searchlight platforms on the housing sides
    for side in (1, -1):
        for x in (1566, 1628, 1712, 1798):
            vcyl(m, xd(x), side * 6.6, 19.8, 20.1, 1.25, n=10)
    return m


def searchlights():
    m = Mesh()
    for side in (1, -1):
        for x in (1566, 1628, 1712, 1798):
            d, w = xd(x), side * 6.6
            f = Frame(d, 20.1, w, 0.0, side)
            f.box(m, -0.3, 0.3, 0.0, 0.7, -0.5, 0.5)
            f.tube(m, -0.6, 0.8, 1.35, 0.0, 0.8, n=10)
    return m


def aft_structure():
    """Aft director tower with its 10 m rangefinder, and the aft searchlight/AA platforms."""
    m = Mesh()
    d = xd(1435)
    vcyl(m, d, 0.0, 17.0, 22.0, 2.4, n=14)
    vcyl(m, d, 0.0, 22.0, 23.4, 2.6, n=14, r_top=2.2)
    box(m, xd(1470), xd(1380), 17.0, 20.0, -4.0, 4.0)
    return m


def aft_director():
    m = Mesh()
    d = xd(1435)
    vcyl(m, d, 0.0, 23.4, 24.6, 1.8, n=12, r_top=1.4)
    cylinder(m, (d, 24.0, -5.6), (d, 24.0, 5.6), 0.4, n=8)
    for s in (1, -1):
        box(m, d - 0.5, d + 0.5, 23.5, 24.5, s * 5.0, s * 5.9)
    return m


def mainmast():
    """Mainmast raked aft (rebuilt 1944) with the Type 13 air-search ladder antenna."""
    m = Mesh()
    foot, top = (xd(1555), 17.0, 0.0), (xd(1455), 40.3, 0.0)
    cylinder(m, foot, top, (0.5, 0.25), n=6)
    for side in (1, -1):                                   # tripod legs
        cylinder(m, (xd(1575), 17.0, side * 3.0), (xd(1495), 31.5, 0.0), 0.25, n=5, caps=False)
    # boom running aft from the masthead and its strut back to the mast (as drawn)
    boom_end = (xd(1395), 33.6, 0.0)
    cylinder(m, top, boom_end, 0.18, n=5)
    cylinder(m, boom_end, (xd(1505), 27.8, 0.0), 0.16, n=5, caps=False)
    # yard
    ty = (xd(1470), 36.0, 0.0)
    cylinder(m, (ty[0], ty[1], -4.0), (ty[0], ty[1], 4.0), 0.12, n=4)
    # Type 13 ladder antenna at the mast foot (drawn standing on the aft structure)
    d = xd(1552)
    for z in (-0.6, 0.6):
        box(m, d - 0.08, d + 0.08, 17.0, 22.8, z - 0.06, z + 0.06)
    for hh in (17.8, 19.0, 20.2, 21.4, 22.6):
        box(m, d - 0.06, d + 0.06, hh, hh + 0.08, -0.6, 0.6)
    return m


def superstructure_bones():
    return [
        ("superstructure", "root", (0, 0, 0), None),
        ("deckhouse", "superstructure", (0, 0, 0), deckhouse()),
        ("tower", "superstructure", (0, 0, 0), tower()),
        ("move_director", "tower", (xd(1985), 34.8, 0.0), director()),
        ("funnel", "superstructure", (0, 0, 0), funnel()),
        ("searchlights", "funnel", (0, 0, 0), searchlights()),
        ("aftStructure", "superstructure", (0, 0, 0), aft_structure()),
        ("move_directorAft", "aftStructure", (xd(1435), 23.4, 0.0), aft_director()),
        ("mainmast", "superstructure", (0, 0, 0), mainmast()),
    ]


# ══ Aviation (quarterdeck) ══════════════════════════════════════════════════════
CRANE_D = xd(270)                     # pivot of the aircraft crane (pedestal on the centreline)
CATAPULT = (xd(375), yw(250))         # turntable centre (port; starboard mirrored)


def crane_bones():
    bones = []
    deck = deck_top(CRANE_D)
    ped = Mesh()
    vcyl(ped, CRANE_D, 0.0, deck - 0.2, deck + 2.2, (1.0), n=12, r_top=2.3)
    vcyl(ped, CRANE_D, 0.0, deck + 2.2, deck + 2.6, 2.4, n=12)
    bones.append(("craneAircraftBase", "aviation", (CRANE_D, deck, 0.0), ped))
    m = Mesh()
    hub = deck + 2.6
    box(m, xd(392), xd(338), hub, hub + 2.4, -1.3, 1.3)      # machinery house / cab
    box(m, CRANE_D - 0.9, CRANE_D + 0.9, hub, hub + 1.6, -1.0, 1.0)
    bones.append(("move_craneAircraft", "aviation", (CRANE_D, hub, 0.0), m))
    jib = Mesh()
    root, tip = (xd(405), hub + 2.0), (xd(61), rh(1516))
    for z in (-0.7, 0.7):                                   # lattice jib: two chords and lacing
        cylinder(jib, (root[0], root[1] + 0.7, z), (tip[0], tip[1] + 0.2, z * 0.5), 0.12, n=4)
        cylinder(jib, (root[0], root[1] - 0.6, z), (tip[0], tip[1] - 0.2, z * 0.5), 0.12, n=4)
    n = 10
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        a = (root[0] + (tip[0] - root[0]) * t0, root[1] + (tip[1] - root[1]) * t0)
        b = (root[0] + (tip[0] - root[0]) * t1, root[1] + (tip[1] - root[1]) * t1)
        dz = 0.7 - 0.35 * t0
        cylinder(jib, (a[0], a[1] - 0.6 + 0.4 * t0, dz), (b[0], b[1] + 0.7 - 0.5 * t1, dz), 0.06, n=3, caps=False)
        cylinder(jib, (a[0], a[1] - 0.6 + 0.4 * t0, -dz), (b[0], b[1] + 0.7 - 0.5 * t1, -dz), 0.06, n=3, caps=False)
    cylinder(jib, (tip[0], tip[1], 0.0), (tip[0], tip[1] - 2.5, 0.0), 0.04, n=3)   # hook fall
    box(jib, tip[0] - 0.2, tip[0] + 0.2, tip[1] - 2.9, tip[1] - 2.5, -0.2, 0.2)
    bones.append(("move_craneJib", "move_craneAircraft", (root[0], root[1], 0.0), jib))
    return bones


def catapult_bones():
    bones = []
    d0, w0 = CATAPULT
    for side, tag in ((1, "P"), (-1, "S")):
        w = side * w0
        deck = deck_top(d0, w)
        base = Mesh()
        vcyl(base, d0, w, deck - 0.2, deck + 1.0, 1.9, n=14)
        bones.append((f"catapult{tag}Turntable", "aviation", (d0, deck, w), base))
        m = Mesh()
        h = deck + 1.0
        # Kure Type 2 Model 5: 18.2 m girder trained aft along the side when stowed
        f = Frame(d0, h, w, 1.0, 0.0)
        f.prism(m, [(-1.5, -0.9), (16.7, -0.55), (16.7, 0.55), (-1.5, 0.9)], 0.0, 1.0,
                top=[(-1.5, -0.7), (16.7, -0.4), (16.7, 0.4), (-1.5, 0.7)])
        f.box(m, -1.2, 2.5, 1.0, 1.4, -0.7, 0.7)           # launch carriage
        f.box(m, 15.8, 16.7, 1.0, 1.5, -0.5, 0.5)          # buffer head
        bones.append((f"move_catapult{tag}", "aviation", (d0, h, w), m))
    return bones


def hangar_hatch():
    m = Mesh()
    d0, d1 = xd(370), xd(235)
    deck = deck_top((d0 + d1) / 2)
    prism(m, rrect((d0 + d1) / 2, 0.0, (d1 - d0) / 2, 3.2, 1.6, 2), deck - 0.05, deck + 0.18)
    return m


def floatplane(d, h, w, heading=1.0, biplane=True):
    """Low-detail floatplane (F1M 'Pete' biplane or E13A 'Jake' monoplane), nose toward -d."""
    m = Mesh()
    f = Frame(d, h, w, -heading, 0.0)
    f.prism(m, [(-4.5, -0.45), (4.0, -0.5), (4.0, 0.5), (-4.5, 0.45)], 1.4, 2.4,
            top=[(-4.5, -0.25), (3.5, -0.45), (3.5, 0.45), (-4.5, 0.25)])           # fuselage
    f.box(m, 1.8, 3.2, 1.4, 2.8, -0.35, 0.35)                                       # cockpit
    span = 5.5 if biplane else 7.2
    f.box(m, 1.2, 3.0, 2.4, 2.55, -span, span)                                      # upper/main wing
    if biplane:
        f.box(m, 1.4, 3.0, 1.35, 1.5, -span + 0.6, span - 0.6)
    f.box(m, -4.4, -3.4, 1.5, 1.6, -1.8, 1.8)                                       # tailplane
    f.box(m, -4.4, -3.4, 1.6, 3.0, -0.05, 0.05)                                     # fin
    f.tube(m, 4.0, 4.4, 1.9, 0.0, (0.5, 0.15), n=6)                                 # spinner
    floats = (-1.5, 1.5) if not biplane else (0.0,)
    for z in floats:
        f.prism(m, [(-2.0, z - 0.3), (3.6, z - 0.4), (4.4, z), (3.6, z + 0.4), (-2.0, z + 0.3)], 0.0, 0.6)
        f.box(m, 1.5, 2.0, 0.6, 1.4, z - 0.05, z + 0.05)
    if biplane:
        for s in (1, -1):
            f.box(m, -2.5, 1.0, 0.25, 0.55, s * 2.8, s * 3.2)                         # wing-tip floats
    return m


def aviation_bones():
    bones = [("aviation", "root", (0, 0, 0), None)]
    bones += crane_bones()
    bones += catapult_bones()
    bones.append(("hangarHatch", "aviation", (0, 0, 0), hangar_hatch()))
    # floatplanes: optional group (hidden by default through animation.yamato.hide_aircraft)
    d0, w0 = CATAPULT
    bones.append(("aircraft", "aviation", (0, 0, 0), None))
    h = deck_top(d0) + 2.0
    bones.append(("aircraftF1M", "aircraft", (d0 + 6, h, w0), floatplane(d0 + 6.0, h, w0, -1.0, True)))
    bones.append(("aircraftE13A", "aircraft", (d0 + 6, h, -w0), floatplane(d0 + 6.0, h, -w0, -1.0, False)))
    return bones


def topside_bones():
    bones = [("mainBattery", "root", (0, 0, 0), None)]
    for t in MAIN_TURRETS:
        bones += main_turret(*t)
    bones.append(("secondaryBattery", "root", (0, 0, 0), None))
    for t in SEC_TURRETS:
        bones += sec_turret(*t)
    bones += superstructure_bones()
    bones.append(("aa127", "root", (0, 0, 0), None))
    bones += aa127_mounts()
    bones.append(("aa25", "root", (0, 0, 0), None))
    bones += aa25_mounts()
    bones.append(("mg132", "root", (0, 0, 0), None))
    bones += mg132_mounts()
    bones += aviation_bones()
    return bones
