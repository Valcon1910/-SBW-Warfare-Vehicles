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
OPEN = os.environ.get("OPEN") == "1"          # preview only: bind hatches and shutters open
OUT = (os.path.join(OUT_DIR, os.environ.get('OUT_NAME', 'virginia.geo.json')) if PREVIEW
       else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle', 'virginia.geo.json'))
TEX_OUT = (os.path.join(OUT_DIR, 'virginia.png') if PREVIEW
           else os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle', 'virginia.png'))
ANIM_OUT = os.path.join(ASSETS, 'animations', 'bedrock', 'vehicle', 'virginia.animation.json')
BBMODEL_OUT = os.path.join(HERE, 'virginia.bbmodel')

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


def loft(m, rings, inside, skip=None):
    n = len(rings[0])
    for j, (a, b) in enumerate(zip(rings, rings[1:])):
        for k in range(n):
            if skip and skip(j, k):
                continue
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
    # the VLS block takes the top of the hull between VLS_D0 and VLS_D1 (segments either side
    # of the centreline: k = 0 is 0..15 deg to port, k = RING-1 the same to starboard)
    loft(m, rings, axis_point_px,
         skip=lambda j, k: VLS_D0 - 1e-6 <= ds[j] and ds[j + 1] <= VLS_D1 + 1e-6 and k in (0, RING - 1))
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
BOW_PLANE_H = 1.6              # height of the plane off the axis (drawing: recess at x 807-835, y 130-144)
BOW_PLANE = ((4.6, 14.8, 18.1), (7.8, 15.4, 17.7))
BOW_PLANE_PIVOT_D = 16.2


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


# ══ Hull-surface helpers ═════════════════════════════════════════════════════════
# th = angle round the hull from the top (0), positive to port.

def hull_pt(d, th, off=0.0):
    r = hull_r(d) + off
    return P(d, AXIS_H + r * math.cos(th), r * math.sin(th))


def vsub(a, b):
    return [a[i] - b[i] for i in range(3)]


def vadd(a, b):
    return [a[i] + b[i] for i in range(3)]


def vmul(a, k):
    return [a[i] * k for i in range(3)]


def vcross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def vnorm(a):
    n = math.sqrt(sum(c * c for c in a)) or 1.0
    return [c / n for c in a]


def surface_frame(d, th):
    """(point, normal, along, across) of the hull surface at (d, th), in model px / unit vectors:
    along = toward the stern, across = toward increasing th."""
    p = hull_pt(d, th)
    along = vnorm(vsub(hull_pt(d + 0.05, th), p))
    across = vnorm(vsub(hull_pt(d, th + 0.01), p))
    n = vnorm(vcross(across, along))
    out = vsub(p, axis_point_px(p))
    if sum(n[i] * out[i] for i in range(3)) < 0:
        n = vmul(n, -1)
    return p, n, along, across


def patch(m, d0, d1, th_range, off, nd=6, nt=4, walls=True, ds=None):
    """A raised panel on the hull: from station d0 to d1 (or through the stations ``ds``), between
    the angles th_range(d), standing ``off`` metres proud of the skin, with side walls down to it."""
    ds = ds or [lerp(d0, d1, i / nd) for i in range(nd + 1)]
    nd = len(ds) - 1
    grid = []
    for d in ds:
        t0, t1 = th_range(d)
        grid.append([(d, lerp(t0, t1, j / nt)) for j in range(nt + 1)])
    top = [[hull_pt(d, th, off) for d, th in row] for row in grid]
    base = [[hull_pt(d, th, 0.0) for d, th in row] for row in grid]
    for a, b in zip(top, top[1:]):
        for j in range(nt):
            q = [a[j], a[j + 1], b[j + 1], b[j]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            m.face(*q, out=vsub(c, axis_point_px(c)))
    if not walls:
        return
    edge_t = [row[0] for row in top] + [top[-1][j] for j in range(1, nt + 1)] + \
             [row[-1] for row in reversed(top[:-1])] + [top[0][j] for j in range(nt - 1, 0, -1)]
    edge_b = [row[0] for row in base] + [base[-1][j] for j in range(1, nt + 1)] + \
             [row[-1] for row in reversed(base[:-1])] + [base[0][j] for j in range(nt - 1, 0, -1)]
    cen = [sum(p[i] for row in top for p in row) / ((nd + 1) * (nt + 1)) for i in range(3)]
    n = len(edge_t)
    for k in range(n):
        q = [edge_b[k], edge_b[(k + 1) % n], edge_t[(k + 1) % n], edge_t[k]]
        c = [sum(p[i] for p in q) / 4 for i in range(3)]
        m.face(*q, out=vsub(c, cen))


def disc(m, centre, n, u, v, r, h0, h1, sides=12, caps=(False, True)):
    """Short prism standing on the plane (u, v) with normal n at ``centre`` (px), radius r and
    heights h0..h1 (metres) along n."""
    ring0 = [vadd(centre, vadd(vmul(u, r * PX * math.cos(2 * math.pi * k / sides)),
                               vadd(vmul(v, r * PX * math.sin(2 * math.pi * k / sides)), vmul(n, h0 * PX))))
             for k in range(sides)]
    ring1 = [vadd(p, vmul(n, (h1 - h0) * PX)) for p in ring0]
    c0 = vadd(centre, vmul(n, h0 * PX))
    for k in range(sides):
        q = [ring0[k], ring0[(k + 1) % sides], ring1[(k + 1) % sides], ring1[k]]
        c = [sum(p[i] for p in q) / 4 for i in range(3)]
        m.face(*q, out=vsub(c, c0))
    if caps[1]:
        c1 = vadd(centre, vmul(n, h1 * PX))
        for k in range(sides):
            m.face(ring1[k], ring1[(k + 1) % sides], c1, out=n)
    if caps[0]:
        for k in range(sides):
            m.face(ring0[k], ring0[(k + 1) % sides], c0, out=vmul(n, -1))


# ══ VLS (Block I: 12 single tubes in the bow, forward of the sail) ═════════════════
# Two rows of six, one row each side of the centreline, in the top two hull segments (0..15 deg
# either side) between VLS_D0 and VLS_D1. The deck plate there has a round opening per tube;
# each tube shows its wall and the Tomahawk's nose when the hatch is open.
VLS_D0, VLS_D1 = 7.9, 15.4
VLS_CELL = (VLS_D1 - VLS_D0) / 6
VLS_TH = math.radians(15.0)
VLS_HOLE_R = 0.40              # tube mouth (21 in tube, with its seal ring)
VLS_HATCH_R = 0.46
VLS_DEPTH = 1.8
VLS_HATCH_OPEN = 105.0         # degrees a hatch swings out about its outboard hinge (preview)


def vls_cells():
    """(index, station, angle, side) of each tube; index 1..12, port row first, bow to stern."""
    out = []
    for side in (1, -1):
        for i in range(6):
            out.append((len(out) + 1, VLS_D0 + VLS_CELL * (i + 0.5), side * VLS_TH / 2, side))
    return out


def cell_point(d, th, rd, rt, off=0.0):
    """Point of a VLS cell at metric offsets (rd along, rt across) from its centre (d, th)."""
    r = hull_r(d + rd)
    return hull_pt(d + rd, th + rt / r, off)


def build_vls_block():
    """(deck plate with the tube openings, tube walls and floors)."""
    m, tubes = Mesh(), Mesh()
    sides = 16
    for _, d, th, side in vls_cells():
        r = hull_r(d)
        half_d = VLS_CELL / 2
        half_t = VLS_TH / 2 * r
        outer, inner = [], []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ca, sa = math.cos(a), math.sin(a)
            sq = max(abs(ca), abs(sa))
            outer.append(cell_point(d, th, half_d * ca / sq, half_t * sa / sq, 0.01))
            inner.append(cell_point(d, th, VLS_HOLE_R * ca, VLS_HOLE_R * sa, 0.01))
        for k in range(sides):
            q = [outer[k], outer[(k + 1) % sides], inner[(k + 1) % sides], inner[k]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            m.face(*q, out=vsub(c, axis_point_px(c)))
        # tube wall, seen from inside
        p, n, along, across = surface_frame(d, th)
        bottom = [vsub(q, vmul(n, VLS_DEPTH * PX)) for q in inner]
        for k in range(sides):
            q = [inner[k], inner[(k + 1) % sides], bottom[(k + 1) % sides], bottom[k]]
            c = [sum(pp[i] for pp in q) / 4 for i in range(3)]
            mid = vsub(p, vmul(n, VLS_DEPTH / 2 * PX))
            tubes.face(*q, out=vsub(mid, c))
        cb = vsub(p, vmul(n, VLS_DEPTH * PX))
        for k in range(sides):
            tubes.face(bottom[k], bottom[(k + 1) % sides], cb, out=n)
    return m, tubes


# Hatch detail after the Mk 41 style (reference photo): a rectangular plate with a raised inner
# panel, a heavy hinge barrel along the outboard edge carried by two bearing blocks on the deck,
# and a raised coaming with bolt studs round the whole block.
VLS_HATCH_HA = 0.57            # half length (along the boat)
VLS_HATCH_HC = 0.50            # half width (across)
VLS_HATCH_T = 0.09             # plate thickness
VLS_HATCH_LIFT = 0.05          # plate underside above the skin (clears the hull's curve)
VLS_HINGE_R = 0.11             # hinge barrel radius
VLS_HINGE_HALF = 0.36          # half length of the barrel


def obox(m, c, u, v, n, hu, hv, h0, h1, top_inset=0.0):
    """Box on the plane (u, v) with normal n at c (px): half sizes hu, hv (m), heights h0..h1 (m)
    along n; the top face may be inset (chamfered edges)."""
    def pt(a, b, h, k=0.0):
        return vadd(c, vadd(vmul(u, (a * (hu - k)) * PX), vadd(vmul(v, (b * (hv - k)) * PX), vmul(n, h * PX))))
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    bot = [pt(a, b, h0) for a, b in corners]
    top = [pt(a, b, h1, top_inset) for a, b in corners]
    cen = vadd(c, vmul(n, (h0 + h1) / 2 * PX))
    for k in range(4):
        q = [bot[k], bot[(k + 1) % 4], top[(k + 1) % 4], top[k]]
        cc = [sum(p[i] for p in q) / 4 for i in range(3)]
        m.face(*q, out=vsub(cc, cen))
    m.face(*top, out=n)
    m.face(*bot, out=vmul(n, -1))


def ocyl(m, a, b, r, n_sides=10, caps=True):
    """Cylinder between px points a and b, radius r (m)."""
    ax = vnorm(vsub(b, a))
    ref = [0, 1, 0] if abs(ax[1]) < 0.9 else [1, 0, 0]
    u = vnorm(vcross(ax, ref))
    v = vcross(ax, u)
    ra = [vadd(a, vadd(vmul(u, r * PX * math.cos(2 * math.pi * k / n_sides)),
                       vmul(v, r * PX * math.sin(2 * math.pi * k / n_sides)))) for k in range(n_sides)]
    rb = [vadd(p, vsub(b, a)) for p in ra]
    for k in range(n_sides):
        q = [ra[k], ra[(k + 1) % n_sides], rb[(k + 1) % n_sides], rb[k]]
        cc = [sum(p[i] for p in q) / 4 for i in range(3)]
        mid = vmul(vadd(a, b), 0.5)
        m.face(*q, out=vsub(cc, vadd(mid, vmul(ax, sum((cc[i] - mid[i]) * ax[i] for i in range(3))))))
    if caps:
        for ring_pts, c, o in ((ra, a, vmul(ax, -1)), (rb, b, ax)):
            for k in range(n_sides):
                m.face(ring_pts[k], ring_pts[(k + 1) % n_sides], c, out=o)


def vls_hinge_axis(d, th, side):
    """Both ends of a hatch's hinge axis (px): along the outboard edge, at the barrel's centre."""
    p, n, along, across = surface_frame(d, th)
    base = vadd(p, vadd(vmul(across, side * VLS_HATCH_HC * PX), vmul(n, (VLS_HATCH_LIFT + VLS_HATCH_T / 2) * PX)))
    return vsub(base, vmul(along, VLS_HINGE_HALF * PX)), vadd(base, vmul(along, VLS_HINGE_HALF * PX))


def vls_hinge(d, th, side):
    a, b = vls_hinge_axis(d, th, side)
    return [round(c, 4) for c in vmul(vadd(a, b), 0.5)]


def build_vls_hatch(d, th, side):
    m = Mesh()
    p, n, along, across = surface_frame(d, th)
    lift = VLS_HATCH_LIFT
    # plate, edges chamfered, with a raised stiffening panel and a lifting lug
    obox(m, p, along, across, n, VLS_HATCH_HA, VLS_HATCH_HC - 0.06, lift, lift + VLS_HATCH_T, top_inset=0.03)
    obox(m, p, along, across, n, VLS_HATCH_HA - 0.16, VLS_HATCH_HC - 0.22, lift + VLS_HATCH_T,
         lift + VLS_HATCH_T + 0.04, top_inset=0.02)
    lug = vadd(p, vmul(across, -side * (VLS_HATCH_HC - 0.14) * PX))
    obox(m, lug, along, across, n, 0.08, 0.04, lift + VLS_HATCH_T, lift + VLS_HATCH_T + 0.07)
    # hinge barrel (turns with the hatch) and its arm onto the plate
    a, b = vls_hinge_axis(d, th, side)
    ocyl(m, a, b, VLS_HINGE_R, n_sides=12)
    mid = vmul(vadd(a, b), 0.5)
    arm = vadd(mid, vmul(across, -side * 0.12 * PX))
    obox(m, arm, along, across, n, VLS_HINGE_HALF - 0.04, 0.12, -VLS_HINGE_R * 0.6, VLS_HINGE_R * 0.7)
    return m


def build_vls_fixed():
    """Bearing blocks under each hinge, the raised coaming round the block and its bolt studs."""
    m = Mesh()
    for _, d, th, side in vls_cells():
        p, n, along, across = surface_frame(d, th)
        for e in (-1, 1):
            c = vadd(p, vadd(vmul(across, side * VLS_HATCH_HC * PX), vmul(along, e * (VLS_HINGE_HALF + 0.09) * PX)))
            obox(m, c, along, across, n, 0.09, 0.15, 0.0, VLS_HATCH_LIFT + VLS_HATCH_T / 2 + VLS_HINGE_R + 0.03,
                 top_inset=0.02)
    # coaming: a low wall round the block, along the outer edges and across both ends
    for side in (1, -1):
        patch(m, VLS_D0 - 0.12, VLS_D1 + 0.12, lambda d, s=side: tuple(sorted((s * VLS_TH, s * (VLS_TH + 0.1 / hull_r(d))))),
              0.16, nd=6, nt=1)
    for d0 in (VLS_D0 - 0.12, VLS_D1):
        patch(m, d0, d0 + 0.12, lambda d: (-VLS_TH - 0.1 / hull_r(d), VLS_TH + 0.1 / hull_r(d)), 0.16, nd=1, nt=8)
    # bolt studs along the coaming
    for k in range(13):
        d = lerp(VLS_D0, VLS_D1, k / 12)
        for side in (1, -1):
            th = side * (VLS_TH + 0.05 / hull_r(d))
            pp, nn, aa, cc = surface_frame(d, th)
            disc(m, vadd(pp, vmul(nn, 0.16 * PX)), nn, aa, cc, 0.035, 0.0, 0.04, sides=6)
    return m


def build_vls_missile(d, th):
    """Top of the Tomahawk in its tube: body and rounded nose, below the hatch."""
    m = Mesh()
    p, n, along, across = surface_frame(d, th)
    disc(m, p, n, along, across, 0.27, -VLS_DEPTH + 0.1, -0.55, sides=12, caps=(False, False))
    for (h0, h1, r0, r1) in ((-0.55, -0.38, 0.27, 0.22), (-0.38, -0.27, 0.22, 0.13), (-0.27, -0.22, 0.13, 0.0)):
        ring0 = [vadd(p, vadd(vmul(along, r0 * PX * math.cos(2 * math.pi * k / 12)),
                              vadd(vmul(across, r0 * PX * math.sin(2 * math.pi * k / 12)), vmul(n, h0 * PX))))
                 for k in range(12)]
        ring1 = [vadd(p, vadd(vmul(along, r1 * PX * math.cos(2 * math.pi * k / 12)),
                              vadd(vmul(across, r1 * PX * math.sin(2 * math.pi * k / 12)), vmul(n, h1 * PX))))
                 for k in range(12)]
        c = vadd(p, vmul(n, (h0 - 0.3) * PX))
        for k in range(12):
            q = [ring0[k], ring0[(k + 1) % 12], ring1[(k + 1) % 12], ring1[k]]
            cc = [sum(pp[i] for pp in q) / 4 for i in range(3)]
            m.face(*q, out=vsub(cc, c))
    return m


# ══ Torpedo tubes: four 21 in tubes, two per side, with sliding muzzle shutters ═══════
# Drawing: two long capsules per side, the upper one from x 846 to 884 (centred 1.05 m below the
# axis), the lower from x 827 to 865 (2.6 m below), rounded at the forward end.
TORPEDO = [  # (index, d_aft, d_fwd, height off the axis, half height)
    (1, 13.4, 8.9, -1.05, 0.55), (2, 15.7, 11.2, -2.6, 0.50)]
TORPEDO_OPEN = 75.0


def torpedo_doors():
    out = []
    for side in (1, -1):
        for k, d_aft, d_fwd, h, hh in TORPEDO:
            out.append((len(out) + 1, side, d_aft, d_fwd, h, hh))
    return out


def door_th_range(d, d_fwd, h, hh, side):
    """Angles covered by a capsule at station d: full height, rounded off at the forward end."""
    r = hull_r(d)
    nose = hh * 1.6
    k = 1.0 if d - d_fwd >= nose else math.sqrt(max(0.0, 1 - ((nose - (d - d_fwd)) / nose) ** 2))
    hs = (h - hh * k, h + hh * k)
    ths = [side * math.acos(max(-1.0, min(1.0, x / r))) for x in hs]
    return (min(ths), max(ths))


def door_stations(d_fwd, d_aft, hh):
    """Stations along a shutter: close together round the rounded forward end."""
    nose = hh * 1.6
    ds = [d_fwd + nose * (1 - math.cos(math.pi / 2 * k / 6)) for k in range(7)]
    return ds + [lerp(ds[-1], d_aft, k / 4) for k in range(1, 5)]


def build_torpedo_recesses():
    m = Mesh()
    for i, side, d_aft, d_fwd, h, hh in torpedo_doors():
        patch(m, d_fwd, d_aft, lambda d, a=d_fwd, b=h, c=hh, s=side: door_th_range(d, a, b, c, s), 0.015,
              nt=3, walls=False, ds=door_stations(d_fwd, d_aft, hh))
    return m


def build_torpedo_door(i):
    m = Mesh()
    _, side, d_aft, d_fwd, h, hh = torpedo_doors()[i - 1]
    patch(m, d_fwd, d_aft, lambda d: door_th_range(d, d_fwd, h, hh, side), 0.07, nt=3,
          ds=door_stations(d_fwd, d_aft, hh))
    return m


def torpedo_hinge(i):
    """Upper edge of a shutter, at mid length (doors swing up and out)."""
    _, side, d_aft, d_fwd, h, hh = torpedo_doors()[i - 1]
    dm = (d_aft + d_fwd) / 2
    r = hull_r(dm)
    return hull_pt(dm, side * math.acos(max(-1.0, min(1.0, (h + hh) / r))), 0.07)


def torpedo_muzzle(i):
    _, side, d_aft, d_fwd, h, hh = torpedo_doors()[i - 1]
    d = d_fwd + hh * 1.6
    r = hull_r(d)
    return hull_pt(d, side * math.acos(max(-1.0, min(1.0, h / r))), 0.1)


# ══ Hull fittings ══════════════════════════════════════════════════════════════════
# Wide Aperture Array: three flat sonar panels low on each side (drawing: rounded panels at
# x 252-318, 447-522 and 658-735, from 1.1 m below the axis to near the keel).
WAA = [(26.8, 36.0), (52.3, 61.4), (76.9, 84.8)]
WAA_H = (-1.1, -4.9)
CHIN = (3.7, 8.2)              # chin sonar fairing under the bow (drawing x 890-927)
# low deck fairings (drawing: humps at x 650-672, 542-563 and 308-330); the first, just aft of
# the sail, is the lock-in/lock-out trunk
HUMPS = [(34.3, 37.0, 1.2), (47.4, 49.9, 1.0), (75.4, 78.0, 1.0)]
HATCHES = [18.2, 35.65, 48.65, 76.7, 92.0]      # deck hatch stations (on the centreline)
CLEATS = [20.0, 38.0, 56.0, 74.0, 90.0]         # retractable cleats, each side


def build_waa():
    m = Mesh()
    for d0, d1 in WAA:
        for side in (1, -1):
            def rng(d, s=side):
                r = hull_r(d)
                ths = [s * math.acos(max(-1.0, min(1.0, h / r))) for h in WAA_H]
                return (min(ths), max(ths))
            patch(m, d0, d1, rng, 0.12, nd=4, nt=5)
    return m


def build_chin():
    """Chin sonar fairing: a low blister under the bow."""
    m = Mesh()
    d0, d1 = CHIN
    rings = []
    for k in range(9):
        t = k / 8
        d = lerp(d0, d1, t)
        f = math.sin(math.pi * t) ** 0.6
        r = hull_r(d)
        # half ellipse under the keel: 0.75 m deep at most (0.45 m below the hull), 1.8 m wide
        rings.append([P(d, AXIS_H - (r - 0.3) - 0.75 * f * math.cos(a), 0.9 * f * math.sin(a))
                      for a in [math.pi * (j / 8 - 0.5) for j in range(9)]])
    for a, b in zip(rings, rings[1:]):
        for j in range(8):
            q = [a[j], a[j + 1], b[j + 1], b[j]]
            c = [sum(p[i] for p in q) / 4 for i in range(3)]
            m.face(*q, out=[c[0], -1.0, 0.0])
    return m


def build_deck_fittings():
    m = Mesh()
    for d0, d1, hw in HUMPS:
        def rng(d, a=d0, b=d1, w=hw):
            t = (d - a) / (b - a)
            k = math.sqrt(max(0.05, 1 - (2 * t - 1) ** 2))
            th = w * k / hull_r(d)
            return (-th, th)
        patch(m, d0, d1, rng, 0.22, nd=6, nt=4)
    for d in HATCHES:
        p, n, along, across = surface_frame(d, 0.0)
        lift = 0.22 if any(a <= d <= b for a, b, _ in HUMPS) else 0.0
        disc(m, vadd(p, vmul(n, lift * PX)), n, along, across, 0.48, 0.0, 0.06, sides=16)
    for d in CLEATS:
        for side in (1, -1):
            th = side * 1.7 / hull_r(d)
            p, n, along, across = surface_frame(d, th)
            disc(m, p, n, along, across, 0.18, 0.0, 0.10, sides=6)
    return m


# ══ Masts: Universal Modular Masts on the sail ═══════════════════════════════════════
# Drawing (sail top 10.6 m above the axis): a wide fairing at x 717-727 rising 3.4 m, two tall
# masts with green-tipped heads at x 730 and 744 rising 7.0 m, and two thinner ones at x 736 and
# 752 rising 4.6 and 4.9 m. Three more are housed in the sail (snorkel, radar, second comms).
MASTS = [  # (bone, d, w, raised height above the sail roof, kind, raised in the drawing)
    ("move_mastSatcom", 28.3, 0.0, 3.4, "satcom", True),
    ("move_mastPhotonics1", 27.4, 0.45, 7.0, "photonics", True),
    ("move_mastEw", 26.6, -0.45, 4.6, "ew", True),
    ("move_mastPhotonics2", 25.7, 0.45, 7.0, "photonics", True),
    ("move_mastComm1", 24.7, -0.45, 4.9, "comm", True),
    ("move_mastComm2", 23.9, 0.4, 4.4, "comm", False),
    ("move_mastRadar", 29.4, -0.4, 4.0, "radar", False),
    ("move_mastSnorkel", 29.6, 0.45, 3.6, "snorkel", False),
]


def vcyl(m, d, w, h0, h1, r, n=10, r1=None, caps=(False, True)):
    r1 = r if r1 is None else r1
    a = [P(d + r * math.cos(2 * math.pi * k / n), h0, w + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    b = [P(d + r1 * math.cos(2 * math.pi * k / n), h1, w + r1 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    c = P(d, (h0 + h1) / 2, w)
    for k in range(n):
        q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
        cc = [sum(p[i] for p in q) / 4 for i in range(3)]
        m.face(*q, out=[cc[0] - c[0], 0.0, cc[2] - c[2]])
    if caps[1]:
        for k in range(n):
            m.face(b[k], b[(k + 1) % n], P(d, h1, w), out=[0, 1, 0])
    if caps[0]:
        for k in range(n):
            m.face(a[k], a[(k + 1) % n], P(d, h0, w), out=[0, -1, 0])


def box(m, d0, d1, h0, h1, w0, w1):
    pts = [P(d, h, w) for d in (d0, d1) for h in (h0, h1) for w in (w0, w1)]
    c = P((d0 + d1) / 2, (h0 + h1) / 2, (w0 + w1) / 2)
    for idx in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        q = [pts[i] for i in idx]
        cc = [sum(p[i] for p in q) / 4 for i in range(3)]
        m.face(*q, out=vsub(cc, c))


def mast_base_h(raised, height):
    """Height of the mast's foot: raised masts stand on the roof, housed ones sit inside the sail
    with only their cap level with the roof."""
    return SAIL_TOP - 0.3 if raised else SAIL_TOP - height - 0.3


def build_mast(d, w, height, kind, raised):
    m = Mesh()
    h0 = mast_base_h(raised, height)
    top = h0 + 0.3 + height
    if kind == "photonics":       # AN/BVS-1: mast tube with a boxy sensor head and green window
        vcyl(m, d, w, h0, top - 1.1, 0.19)
        box(m, d - 0.30, d + 0.26, top - 1.1, top - 0.12, w - 0.24, w + 0.24)
        box(m, d - 0.18, d + 0.18, top - 0.12, top, w - 0.15, w + 0.15)
    elif kind == "satcom":        # high-data-rate SATCOM: a wide streamlined fairing
        sec = [(d - 0.65, 0.0), (d - 0.45, 0.22), (d + 0.2, 0.30), (d + 0.6, 0.12), (d + 0.65, 0.0),
               (d + 0.6, -0.12), (d + 0.2, -0.30), (d - 0.45, -0.22)]
        a = [P(dd, h0, w + ww) for dd, ww in sec]
        b = [P(dd, top, w + ww * 0.85) for dd, ww in sec]
        c = P(d, (h0 + top) / 2, w)
        for k in range(len(sec)):
            q = [a[k], a[(k + 1) % len(sec)], b[(k + 1) % len(sec)], b[k]]
            cc = [sum(p[i] for p in q) / 4 for i in range(3)]
            m.face(*q, out=[cc[0] - c[0], 0.0, cc[2] - c[2]])
        for k in range(len(sec)):
            m.face(b[k], b[(k + 1) % len(sec)], P(d, top + 0.1, w), out=[0, 1, 0])
    elif kind == "ew":            # AN/BLQ-10: slim mast with stacked antenna drums
        vcyl(m, d, w, h0, top - 1.4, 0.15)
        vcyl(m, d, w, top - 1.4, top - 0.9, 0.24, n=12, caps=(True, True))
        vcyl(m, d, w, top - 0.9, top - 0.5, 0.12)
        vcyl(m, d, w, top - 0.5, top, 0.2, n=12, r1=0.08, caps=(True, True))
    elif kind == "comm":          # multifunction comms mast: thin mast, whip on a cylindrical head
        vcyl(m, d, w, h0, top - 1.0, 0.13)
        vcyl(m, d, w, top - 1.0, top - 0.4, 0.17, n=10, caps=(True, True))
        vcyl(m, d, w, top - 0.4, top, 0.04, n=6)
    elif kind == "radar":         # AN/BPS-16: mast with a flat antenna box
        vcyl(m, d, w, h0, top - 0.5, 0.16)
        box(m, d - 0.55, d + 0.55, top - 0.5, top, w - 0.14, w + 0.14)
    elif kind == "snorkel":       # induction mast with a rounded intake head
        vcyl(m, d, w, h0, top - 0.7, 0.2)
        box(m, d - 0.45, d + 0.3, top - 0.7, top, w - 0.22, w + 0.22)
    return m


# ══ Texture ═════════════════════════════════════════════════════════════════════
TEX_W = TEX_H = 2048
TEXELS_PER_M = 16.0            # 24 texels per block at 1:1.5
PAINTED = {"hull", "sail", "hatch", "mast", "waa"}
MATERIALS = (  # (bone name prefix, material); first match wins
    ("sail", "sail"), ("hull_waa", "waa"), ("vls_tubes", "dark"), ("torpedoTubes", "dark"),
    ("vls_fittings", "hatch"), ("vls", "hatch"), ("move_vlsHatch", "hatch"), ("move_torpedoDoor", "hatch"),
    ("move_vlsMissile", "missile"), ("move_rotor", "metal"), ("propulsor_stators", "metal"),
    ("move_mast", "mast"), ("hull_fittings", "hatch"),
)


def material_for(name):
    for prefix, mat in MATERIALS:
        if name.startswith(prefix):
            return mat
    return "hull"


def metric(p):
    """Geo px -> painter frame in metres: x = half-breadth (port +), y = height, z = station d."""
    return (p[0] / PX, p[1] / PX - FLOAT_RAISE, p[2] / PX + MID)


def texture_and_uvs(bones):
    import uv_atlas as ua
    import paint_virginia as pv
    pv.AXIS_H, pv.R_HULL, pv.SAIL_TOP = AXIS_H, R_HULL, SAIL_TOP
    atlas = ua.Atlas(TEX_W, TEX_H, density=TEXELS_PER_M, metric=metric, painted=PAINTED,
                     align=True, level_walls=True)
    for b in bones:
        m = b.get("_mesh")
        if m is not None:
            m.mats = [material_for(b["name"])] * len(m.polys)
            atlas.add_mesh(b["name"], m)
    atlas.pack()
    os.makedirs(os.path.dirname(TEX_OUT), exist_ok=True)
    pv.paint(atlas, TEX_OUT)
    print(f"atlas: {len(atlas.charts)} charts, {atlas.fill:.0%} of {TEX_W}x{TEX_H} used")


# ══ Animations ═══════════════════════════════════════════════════════════════════
VLS_HATCH_OPEN_GAME = 105.0
TORPEDO_DOOR_OPEN = 75.0
MAST_TRAVEL = {name: (height if raised else height) for name, d, w, height, kind, raised in MASTS}


def animations():
    anims = {}
    # each VLS hatch opens about its outboard hinge (geo +rz lifts a port hatch up and out),
    # holds while the missile leaves, and closes
    for i, d, th, side in vls_cells():
        rz = side * VLS_HATCH_OPEN_GAME
        anims[f"animation.virginia.vls{i}.fire"] = {"animation_length": 3.0, "bones": {
            f"move_vlsHatch{i}": {"rotation": {"0": [0, 0, 0], "0.5": [0, 0, rz], "2.4": [0, 0, rz], "3.0": [0, 0, 0]}}}}
    for i, side, *_ in torpedo_doors():
        rz = side * TORPEDO_DOOR_OPEN
        anims[f"animation.virginia.torpedo{i}.fire"] = {"animation_length": 2.6, "bones": {
            f"move_torpedoDoor{i}": {"rotation": {"0": [0, 0, 0], "0.6": [0, 0, rz], "2.0": [0, 0, rz], "2.6": [0, 0, 0]}}}}
    # masts: raised ones lower into the sail when diving; housed ones raise (periscope depth)
    lower, raise_ = {}, {}
    for name, d, w, height, kind, raised in MASTS:
        travel = round((height + 0.3) * PX, 3)
        if raised:
            lower[name] = {"position": {"0": [0, 0, 0], "1.5": [0, -travel, 0]}}
        else:
            raise_[name] = {"position": {"0": [0, 0, 0], "1.5": [0, travel, 0]}}
    anims["animation.virginia.masts.lower"] = {"animation_length": 1.5, "hold_on_last_frame": True, "bones": lower}
    anims["animation.virginia.masts.raise_housed"] = {"animation_length": 1.5, "hold_on_last_frame": True, "bones": raise_}
    return {"format_version": "1.8.0", "animations": anims}


# ══ Assembly ═══════════════════════════════════════════════════════════════════
def is_moving(name):
    return name.startswith("move_")


def merge_static(bones):
    """Every part that never moves goes into one 'static' bone (one draw instead of dozens of bone
    transforms); its locators move with it. Moving bones hang off the root."""
    static = {"name": "static", "parent": "root", "pivot": [0, 0, 0]}
    pos, nrm, uv, polys, locs = [], [], [], [], {}
    out = [bones[0], static]
    for b in bones[1:]:
        if is_moving(b["name"]):
            b["parent"] = "root"
            out.append(b)
            continue
        locs.update(b.get("locators", {}))
        pm = b.get("poly_mesh")
        if not pm:
            continue
        op, on, ou = len(pos), len(nrm), len(uv)
        pos += pm["positions"]
        nrm += pm["normals"]
        uv += pm["uvs"]
        for poly in pm["polys"]:
            polys.append([[v[0] + op, v[1] + on, v[2] + ou] for v in poly])
    static["poly_mesh"] = {"normalized_uvs": True, "positions": pos, "normals": nrm, "uvs": uv, "polys": polys}
    if locs:
        static["locators"] = locs
    return out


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
        bone("hull_waa", "hull", mesh=build_waa()),
        bone("hull_chinSonar", "hull", mesh=build_chin()),
        bone("hull_fittings", "hull", mesh=build_deck_fittings()),
    ]
    # VLS: the block (deck plate, tubes) with a launch locator per tube; a hatch and a missile each
    plate, tubes = build_vls_block()
    vls = bone("vls", "hull", mesh=plate)
    bones.append(bone("vls_tubes", "vls", mesh=tubes))
    vls["locators"] = {f"vls{i}": cell_point(d, th, 0.0, 0.0, 0.3) for i, d, th, _ in vls_cells()}
    bones.append(vls)
    bones.append(bone("vls_fittings", "vls", mesh=build_vls_fixed()))
    for i, d, th, side in vls_cells():
        hb = bone(f"move_vlsHatch{i}", "root", pivot=vls_hinge(d, th, side), mesh=build_vls_hatch(d, th, side))
        if OPEN:
            hb["rotation"] = [0, 0, side * VLS_HATCH_OPEN]      # geo +rz swings a port hatch up and out
        bones.append(hb)
        bones.append(bone(f"move_vlsMissile{i}", "root", mesh=build_vls_missile(d, th)))
    # torpedo tubes: recesses with a launch locator per muzzle; a shutter each
    tt = bone("torpedoTubes", "hull", mesh=build_torpedo_recesses())
    tt["locators"] = {f"torpedo{i}": torpedo_muzzle(i) for i, *_ in torpedo_doors()}
    bones.append(tt)
    for i, side, *_ in torpedo_doors():
        db = bone(f"move_torpedoDoor{i}", "root", pivot=torpedo_hinge(i), mesh=build_torpedo_door(i))
        if OPEN:
            db["rotation"] = [0, 0, side * TORPEDO_OPEN]
        bones.append(db)
    # masts: each its own bone (raised / lowered by translation), pivot at its foot
    for name, d, w, height, kind, raised in MASTS:
        bones.append(bone(name, "root", pivot=P(d, mast_base_h(raised, height), w),
                          mesh=build_mast(d, w, height, kind, raised)))
    texture_and_uvs(bones)
    for b in bones:
        m = b.pop("_mesh", None)
        if m is not None:
            b["poly_mesh"] = m.to_json()
    bones = merge_static(bones)
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.virginia",
                "texture_width": TEX_W, "texture_height": TEX_H,
                "visible_bounds_width": 90, "visible_bounds_height": 30,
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
    if PREVIEW:
        return
    os.makedirs(os.path.dirname(ANIM_OUT), exist_ok=True)
    with open(ANIM_OUT, 'w') as f:
        json.dump(animations(), f, indent=1)
    print(f"wrote {os.path.relpath(ANIM_OUT)}")
    # Blockbench project (Generic Model format: the only Blockbench format with meshes)
    sys.path.insert(0, os.path.join(HERE, '..', 'bbmesh'))
    import geo_bbmodel
    geo_bbmodel.geo_to_bbmodel(OUT, TEX_OUT, BBMODEL_OUT)
    print(f"wrote {os.path.relpath(BBMODEL_OUT)}")


if __name__ == '__main__':
    build()
