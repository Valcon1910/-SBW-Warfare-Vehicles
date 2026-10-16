#!/usr/bin/env python3
"""
Generates the Virginia-class attack submarine (Block I, USS Virginia SSN-774) Bedrock model for
SBW. Hull lines are traced off the side-profile drawing in the references (0.120 m per drawing
pixel: 957 px = 114.9 m overall, 86 px = 10.3 m hull diameter) and checked against the
published length (114.9 m) and beam (10.36 m), a length-to-diameter ratio of 11.1.

Scale 1:1.5 (1 block = 1.5 m), the same as the Zumwalt and the Yamato.
Model axes (Bedrock / SBW convention): +Y up, bow toward -Z, origin at mid-length on the
centreline, FLOAT_RAISE below the surfaced waterline.
Boat frame (metres): d = distance aft of the bow tip, h = height above the surfaced waterline,
w = half-breadth (port positive). The hull is a body of revolution about the axis at h = AXIS_H.

Run:  python3 tools/virginia/build_virginia.py          (writes the mod assets)
      OUT_NAME=x.geo.json python3 tools/virginia/build_virginia.py   (preview into tools/virginia/out)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402  (shared flat-shaded poly_mesh builder)

SCALE = 1.5                    # metres per block
PX = 16.0 / SCALE              # model px per metre
LENGTH = 114.9
MID = LENGTH / 2

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
OUT_DIR = os.path.join(HERE, 'out')
PREVIEW = "OUT_NAME" in os.environ
OUT = (os.path.join(OUT_DIR, os.environ.get('OUT_NAME', 'virginia.geo.json')) if PREVIEW
       else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle', 'virginia.geo.json'))

# SBW's ship physics floats the entity with its origin ~0.2 blocks below the water surface.
FLOAT_RAISE = 0.2 * SCALE
# Surfaced trim (photo): the deck rides about 1.6 m above the water.
R_HULL = 5.18                  # pressure hull radius (drawing: 86 px across)
AXIS_H = 1.6 - R_HULL          # hull axis height above the surfaced waterline
RING = 24                      # sides of every hull ring


def P(d, h, w=0.0):
    """Boat coords (metres) -> model px."""
    return [round(w * PX, 4), round((h + FLOAT_RAISE) * PX, 4), round((d - MID) * PX, 4)]


def lerp(a, b, t):
    return a + (b - a) * t


def interp(table, d):
    for (d0, v0), (d1, v1) in zip(table, table[1:]):
        if d0 <= d <= d1:
            return lerp(v0, v1, (d - d0) / (d1 - d0)) if d1 > d0 else v1
    return table[0][1] if d < table[0][0] else table[-1][1]


# ══ Hull: body of revolution ═════════════════════════════════════════════════
# Radius (m) at station d (m aft of the bow tip), traced off the drawing's upper outline
# (the lower one carries the chin sonar fairing forward and the rudders aft).
HULL_R = [
    (0.0, 0.0), (0.24, 1.38), (0.96, 2.22), (1.68, 2.70), (2.40, 3.06), (3.12, 3.30),
    (3.84, 3.54), (4.56, 3.66), (6.0, 4.02), (7.45, 4.26), (8.9, 4.38), (10.3, 4.50),
    (11.8, 4.62), (13.2, 4.86), (14.65, 4.98), (16.1, 5.10), (17.5, 5.18),
    # parallel midbody
    (80.0, 5.18),
    # stern cone (traced from the lower outline between the planes and rudders)
    (83.8, 5.10), (88.6, 4.98), (93.4, 4.50), (98.2, 3.84), (99.7, 3.48), (101.6, 3.30),
    (102.6, 2.94), (104.5, 2.50), (106.9, 2.10), (107.9, 1.86), (109.3, 1.62),
]
HULL_END = 109.3               # the propulsor duct and hub take over here


def pchip(table, d):
    """Monotone cubic (Fritsch-Carlson) through the traced points: a smooth outline with no
    overshoot between them."""
    xs = [p[0] for p in table]
    ys = [p[1] for p in table]
    if d <= xs[0]:
        return ys[0]
    if d >= xs[-1]:
        return ys[-1]
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [dl[0]] + [0.0] * (n - 2) + [dl[-1]]
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    i = max(k for k in range(n - 1) if xs[k] <= d)
    t = (d - xs[i]) / h[i]
    h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


def hull_r(d):
    if d < 2.4:                                    # rounded nose: a smooth dome onto the traced lines
        return 3.06 * (max(0.0, d) / 2.4) ** 0.42
    return pchip(HULL_R[4:], d)


def hull_stations():
    tip = [0.0, 0.004, 0.015, 0.04, 0.08, 0.14, 0.22, 0.33, 0.47, 0.65, 0.88, 1.15, 1.45, 1.8, 2.2]
    bow = [2.4 + 0.5 * k for k in range(0, 31) if 2.4 + 0.5 * k < 17.5]
    mid = [17.5 + 6.0 * k for k in range(11) if 17.5 + 6.0 * k < 80.0]
    stern = [80.0 + 1.2 * k for k in range(25) if 80.0 + 1.2 * k < HULL_END]
    return tip + bow + mid + stern + [HULL_END]


def ring(d, r, n=RING, h0=AXIS_H, phase=0.0):
    return [P(d, h0 + r * math.cos(2 * math.pi * (k + phase) / n), r * math.sin(2 * math.pi * (k + phase) / n))
            for k in range(n)]


def loft(m, rings, inside):
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            m.face(*q, out=[c[i] - inside(c)[i] for i in range(3)])


def axis_point_px(p):
    """The point on the hull axis level with model point p (px): outward reference."""
    return [0.0, (AXIS_H + FLOAT_RAISE) * PX, p[2]]


def build_hull():
    m = Mesh()
    ds = hull_stations()
    rings = [ring(d, hull_r(d)) for d in ds]
    loft(m, rings, axis_point_px)
    # aft face of the hull cone (hidden inside the propulsor hub, closed for a solid look)
    end = rings[-1]
    c = P(HULL_END, AXIS_H)
    for k in range(RING):
        m.face(c, end[k], end[(k + 1) % RING], out=[0, 0, 1])
    return m


# ══ Sail ═════════════════════════════════════════════════════════════════════
SAIL_LE = 20.9                 # leading edge station (drawing x 784)
SAIL_TE = 30.7                 # trailing edge (drawing x 702)
SAIL_TOP = AXIS_H + 10.6       # drawing: 88.5 px above the axis
SAIL_HW = 1.5                  # half thickness
FILLET_H = 2.6                 # height above the deck the leading-edge fillet reaches
FILLET_FWD = 2.6               # how far forward of the leading edge it runs out at the deck


def sail_section(z):
    """Planform of the sail at height z above the deck (list of (d, w), bow first, port side
    then starboard): elliptical nose, parallel sides, tapered tail. Near the deck the nose runs
    forward into the fillet and the sides swell slightly."""
    t = max(0.0, 1.0 - z / FILLET_H)
    fil = t * t
    le = SAIL_LE - FILLET_FWD * fil
    hw = SAIL_HW + 0.35 * fil
    nose = 2.2 + FILLET_FWD * fil          # length of the rounded nose
    tail0 = SAIL_TE - 2.6                   # where the tail taper starts
    pts = []
    for k in range(7):                      # nose quarter-ellipse, tip to shoulder
        phi = math.pi / 2 * k / 6
        pts.append((le + nose * (1 - math.cos(phi)), hw * math.sin(phi)))
    pts += [(tail0, hw), (SAIL_TE - 0.4, hw * 0.45), (SAIL_TE, 0.0)]
    port = pts
    star = [(d, -w) for d, w in reversed(pts[1:-1])]
    return port + star


def hull_top(d):
    return AXIS_H + hull_r(d)


def build_sail():
    m = Mesh()
    deck = hull_top(26.0)
    zs = [-0.6, 0.0, 0.4, 0.9, 1.5, 2.2, 3.0, SAIL_TOP - deck]
    rings = []
    for z in zs:
        sec = sail_section(max(z, 0.0))
        h = deck + z
        rings.append([P(d, h, w) for d, w in sec])
    # sides
    n = len(rings[0])
    centre = P((SAIL_LE + SAIL_TE) / 2, deck + 3.0)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            m.face(*q, out=[c[0] - centre[0], 0.0, c[2] - centre[2]])
    # flat roof
    top = rings[-1]
    roof_c = P((SAIL_LE + SAIL_TE) / 2, SAIL_TOP)
    for k in range(n):
        m.face(top[k], top[(k + 1) % n], roof_c, out=[0, 1, 0])
    return m


# ══ Control surfaces ═══════════════════════════════════════════════════════════
# Fins are lofted between a root and a tip section with a symmetric NACA 00xx profile. A
# surface with a movable part is split at a straight hinge line (constant station d): the
# fixed part (stabilizer) stays in the hull, the movable part is its own bone pivoted on
# the hinge.

def naca_half(c, t):
    """Half thickness (fraction of chord) of a NACA 00xx section at chord fraction c."""
    c = min(max(c, 0.0), 1.0)
    return 5 * t * (0.2969 * math.sqrt(c) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3 - 0.1036 * c ** 4)


def foil_section(d_le, d_te, d0, d1, t, n=6):
    """(d, offset) around the part of the chord between stations d0 and d1 (top surface then
    bottom), offset = half thickness off the fin's mid plane, in metres."""
    chord = d_te - d_le
    ds = [lerp(d0, d1, k / n) for k in range(n + 1)]
    if d0 <= d_le + 1e-6:                       # round the nose: extra samples near the leading edge
        ds = [d0 + (d1 - d0) * (k / n) ** 2 for k in range(n + 1)]
    top = [(d, max(0.012, naca_half((d - d_le) / chord, t)) * chord) for d in ds]
    return top + [(d, -o) for d, o in reversed(top)]


def fin(m, root, tip, place, t=0.12, part=(None, None), cap_root=False):
    """Fin between ``root`` and ``tip`` = (span, d_le, d_te). ``place(d, span, off)`` maps a
    fin point to boat metres (d, h, w). ``part`` = (d0, d1) keeps only that slice of the chord
    (None = the leading / trailing edge)."""
    secs = []
    for span, d_le, d_te in (root, tip):
        d0 = d_le if part[0] is None else part[0]
        d1 = d_te if part[1] is None else part[1]
        secs.append([P(*place(d, span, off)) for d, off in foil_section(d_le, d_te, d0, d1, t)])
    n = len(secs[0])
    centre = [sum(p[i] for sec in secs for p in sec) / (2 * n) for i in range(3)]
    for k in range(n):
        q = [secs[0][k], secs[0][(k + 1) % n], secs[1][(k + 1) % n], secs[1][k]]
        c = [sum(p[i] for p in q) / 4 for i in range(3)]
        m.face(*q, out=[c[i] - centre[i] for i in range(3)])
    caps = [(secs[1], 1)] + ([(secs[0], 0)] if cap_root else [])
    for sec, _ in caps:
        c = [sum(p[i] for p in sec) / n for i in range(3)]
        for k in range(n):
            m.face(sec[k], sec[(k + 1) % n], c, out=[c[i] - centre[i] for i in range(3)])


def vertical(sign):
    """Upper (sign 1) / lower (-1) rudder frame: span = height off the axis."""
    return lambda d, span, off: (d, AXIS_H + sign * span, off)


def horizontal(side, h=0.0):
    """Port (side 1) / starboard (-1) plane frame: span = half-breadth, at height h off the axis."""
    return lambda d, span, off: (d, AXIS_H + h + off, side * span)


# Rudders (drawing: trailing edge vertical at x 71, leading edge raked from x 101 at the hull
# to x 91 at the tip; the upper tip is 61.5 px above the axis, the lower runs off the drawing)
RUDDER_UP = ((2.0, 102.5, 106.5), (7.38, 103.7, 106.5))
RUDDER_DN = ((2.0, 102.5, 106.5), (6.2, 103.5, 106.5))
RUDDER_HINGE = 105.2
# Horizontal stern planes (edge-on in the drawing at x 77-118 on the axis) with the endplate
# fins at their tips (the drawing shows them hanging below the plane)
STERN_PLANE = ((1.6, 100.9, 105.8), (6.6, 102.0, 105.4))
STERN_HINGE = 104.0
ENDPLATE = ((0.6, 101.0, 104.6), (-3.2, 101.6, 104.0))
# Retractable bow planes, low on the hull sides forward (drawing outline at x 827-883)
BOW_PLANE_H = -1.0             # height of the plane off the axis
BOW_PLANE = ((4.2, 11.0, 14.4), (7.6, 11.6, 13.9))
BOW_PLANE_PIVOT_D = 12.6


def build_stern_fixed():
    m = Mesh()
    for root, tip, sign in ((*RUDDER_UP, 1), (*RUDDER_DN, -1)):
        fin(m, root, tip, vertical(sign), part=(None, RUDDER_HINGE))
    for side in (1, -1):
        fin(m, *STERN_PLANE, horizontal(side), part=(None, STERN_HINGE))
        tip_w = STERN_PLANE[1][0]
        (h0, le0, te0), (h1, le1, te1) = ENDPLATE
        fin(m, (h0, le0, te0), (h1, le1, te1),
            lambda d, span, off, s=side: (d, AXIS_H + span, s * tip_w + off), t=0.10, cap_root=True)
    return m


def build_rudder(sign):
    m = Mesh()
    root, tip = RUDDER_UP if sign > 0 else RUDDER_DN
    fin(m, root, tip, vertical(sign), part=(RUDDER_HINGE, None), cap_root=True)
    return m


def build_stern_plane(side):
    m = Mesh()
    fin(m, *STERN_PLANE, horizontal(side), part=(STERN_HINGE, None), cap_root=True)
    return m


def build_bow_plane(side):
    m = Mesh()
    fin(m, *BOW_PLANE, horizontal(side, BOW_PLANE_H), t=0.14)
    return m


def bow_plane_pivot(side):
    """Root hinge of a bow plane: on the hull surface at the plane's height."""
    r = hull_r(BOW_PLANE_PIVOT_D)
    w = math.sqrt(max(0.0, r * r - BOW_PLANE_H * BOW_PLANE_H))
    return P(BOW_PLANE_PIVOT_D, AXIS_H + BOW_PLANE_H, side * w)


# ══ Pump-jet propulsor ═════════════════════════════════════════════════════════
# Shrouded pump-jet: a ducted rotor between the hub and the duct, with fixed stator vanes
# aft of it. Drawing: duct x 12-46 (outer radius 2.94 m at its fullest), hub spike to x 1.
DUCT = [  # (d, r) around the duct's section: leading edge, outer surface aft, inner surface forward
    (109.8, 2.58), (110.1, 2.82), (110.6, 2.93), (111.4, 2.94), (112.3, 2.80), (113.1, 2.52), (113.6, 2.30),
    (113.6, 2.22), (113.0, 2.27), (112.2, 2.33), (111.3, 2.38), (110.5, 2.40), (110.0, 2.45),
]
HUB = [(HULL_END, hull_r(HULL_END)), (110.5, 1.50), (111.5, 1.36), (112.5, 1.16), (113.3, 0.92),
       (113.8, 0.60), (114.2, 0.40), (114.6, 0.24), (114.9, 0.0)]
ROTOR_D = (110.65, 111.35)     # axial extent of the rotor blades
ROTOR_BLADES = 7
STATOR_D = (112.15, 112.85)
STATOR_VANES = 11


def revolve(m, profile, closed, n=RING):
    rings = [ring(d, r, n) for d, r in profile]
    if closed:
        rings.append(rings[0])
    centre_d = sum(d for d, _ in profile) / len(profile)
    for a, b, (da, ra), (db, rb) in zip(rings, rings[1:], profile, profile[1:] + profile[:1]):
        for k in range(n):
            q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            # outward: away from the profile's own centre in the (d, r) plane
            ang = 2 * math.pi * (k + 0.5) / n
            rmid, dmid = (ra + rb) / 2, (da + db) / 2
            r_c = sum(r for _, r in profile) / len(profile)
            nd, nr = dmid - centre_d, rmid - r_c
            out = [math.sin(ang) * nr * PX, math.cos(ang) * nr * PX, nd * PX]
            m.face(*q, out=out)


def build_duct():
    m = Mesh()
    revolve(m, DUCT, closed=True)
    return m


def build_hub():
    m = Mesh()
    rings = [ring(d, r) for d, r in HUB]
    loft(m, rings, axis_point_px)
    return m


def hub_r(d):
    return interp(HUB, d)


def duct_inner_r(d):
    inner = sorted(DUCT[7:])
    return interp(inner, d)


def blade(m, d0, d1, ang, pitch_deg, thick, r_in_fn, r_out_fn, steps=3):
    """A thin twisted blade between the hub and the duct: chord from d0 to d1 at angle ``ang``
    round the axis, set at ``pitch_deg`` to the axis."""
    dm = (d0 + d1) / 2
    secs = []
    for j in range(steps + 1):
        f = j / steps
        r = lerp(r_in_fn(dm) - 0.05, r_out_fn(dm) - 0.03, f)
        pitch = math.radians(pitch_deg + 12 * f)            # more twist toward the tip
        half = (d1 - d0) / 2 / max(0.2, math.cos(pitch))
        sec = []
        for sd, st in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            da = sd * half * math.cos(pitch) + st * thick / 2 * math.sin(pitch)
            dt = sd * half * math.sin(pitch) - st * thick / 2 * math.cos(pitch)
            a = ang + dt / r
            sec.append(P(dm + da, AXIS_H + r * math.cos(a), r * math.sin(a)))
        secs.append(sec)
    pts = [p for sec in secs for p in sec]
    bc = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    for a, b in zip(secs, secs[1:]):
        for k in range(4):
            q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            m.face(*q, out=[c[i] - bc[i] for i in range(3)])
    tip = secs[-1]
    c = [sum(p[i] for p in tip) / 4 for i in range(3)]
    m.face(*tip, out=[c[i] - bc[i] for i in range(3)])


def build_stators():
    m = Mesh()
    for k in range(STATOR_VANES):
        blade(m, *STATOR_D, 2 * math.pi * (k + 0.5) / STATOR_VANES, 8, 0.10, hub_r, duct_inner_r, steps=1)
    return m


def build_rotor():
    m = Mesh()
    for k in range(ROTOR_BLADES):
        blade(m, *ROTOR_D, 2 * math.pi * k / ROTOR_BLADES, 38, 0.09, hub_r, duct_inner_r)
    # rotor hub band (turns with the blades)
    rings = [ring(d, hub_r(d) + 0.04) for d in (ROTOR_D[0] - 0.1, ROTOR_D[1] + 0.1)]
    loft(m, rings, axis_point_px)
    return m


# ══ Assembly ═══════════════════════════════════════════════════════════════════
def bone(name, parent=None, pivot=(0, 0, 0), mesh=None):
    b = {"name": name, "pivot": list(pivot)}
    if parent:
        b["parent"] = parent
    if mesh:
        b["_mesh"] = mesh
    return b


def build():
    bones = [
        bone("root"),
        bone("hull", "root", mesh=build_hull()),
        bone("sail", "hull", mesh=build_sail()),
        bone("stern", "hull", mesh=build_stern_fixed()),
        bone("propulsor", "stern", mesh=build_duct()),
        bone("propulsor_hub", "propulsor", mesh=build_hub()),
        bone("propulsor_stators", "propulsor", mesh=build_stators()),
        bone("move_rotor", "root", pivot=P(sum(ROTOR_D) / 2, AXIS_H), mesh=build_rotor()),
        bone("move_rudderUpper", "root", pivot=P(RUDDER_HINGE, AXIS_H), mesh=build_rudder(1)),
        bone("move_rudderLower", "root", pivot=P(RUDDER_HINGE, AXIS_H), mesh=build_rudder(-1)),
        bone("move_sternPlaneL", "root", pivot=P(STERN_HINGE, AXIS_H), mesh=build_stern_plane(1)),
        bone("move_sternPlaneR", "root", pivot=P(STERN_HINGE, AXIS_H), mesh=build_stern_plane(-1)),
        bone("move_bowPlaneL", "root", pivot=bow_plane_pivot(1), mesh=build_bow_plane(1)),
        bone("move_bowPlaneR", "root", pivot=bow_plane_pivot(-1), mesh=build_bow_plane(-1)),
    ]
    for b in bones:
        m = b.pop("_mesh", None)
        if m is not None:
            b["poly_mesh"] = m.to_json()
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.virginia",
                "texture_width": 16, "texture_height": 16,
                "visible_bounds_width": 90, "visible_bounds_height": 20,
                "visible_bounds_offset": [0, 0, 0],
            },
            "bones": bones,
        }],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    polys = sum(len(b.get("poly_mesh", {}).get("polys", [])) for b in bones)
    print(f"wrote {os.path.relpath(OUT)}: {len(bones)} bones, {polys} polys")


if __name__ == '__main__':
    build()
