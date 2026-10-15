"""
Stage 3 parts for the RAH-66: rotors, fan-in-fin, XM301 turret, IRAMS weapon
bays, landing gear, EFAMS stub wings, Longbow mast radar and nose FLIR.

All geometry is written in metres in the aircraft frame
    x = lateral (+ = aircraft's left), y = height above ground, z = metres aft of the nose tip
and converted to model px by ``to_px``. Moving parts live in their own bones
named ``move_*`` (SBW only keeps those, animated bones and its fixed names such
as turret/barrel/flare as separate bones; everything else is merged).

SimpleBedrockModel conventions (decompiled BedrockModelBaker): geometry X is
mirrored at load (x_runtime = -x/16) and bone rotations become
Rz(+rz) * Ry(-ry) * Rx(-rx) in that mirrored runtime space. Geo +X ends up on
the aircraft's left. Signs below are derived from that, not guessed.
"""
import math

PX = 16.0
ROTOR_STATION = 5.40


def to_px(v):
    x, y, z = v
    return [round(x * PX, 4), round(y * PX, 4), round((z - ROTOR_STATION) * PX, 4)]


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    l = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def rot_y(v, deg, c=(0, 0, 0)):
    a = math.radians(deg)
    x, y, z = sub(v, c)
    return add((x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a)), c)


def rot_x(v, deg, c=(0, 0, 0)):
    a = math.radians(deg)
    x, y, z = sub(v, c)
    return add((x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)), c)


def rot_z(v, deg, c=(0, 0, 0)):
    a = math.radians(deg)
    x, y, z = sub(v, c)
    return add((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z), c)


def mirror(v):
    return (-v[0], v[1], v[2])


# Placeholder swatches in the 512x512 texture (stage 5 replaces them with real UVs)
SWATCH_NAMES = ["hull", "canopy", "well", "metal", "rubber", "missile", "lens", "rotor", "seeker", "hub", "radar",
                "light", "glass", "frame", "seat", "interior", "panel", "screen", "stick", "navRed", "navGreen",
                "navWhite", "missileBand", "missileMotor", "rotorTip"]
SWATCH = {name: ((i % 16 * 32 + 16) / 512.0, (i // 16 * 32 + 16) / 512.0) for i, name in enumerate(SWATCH_NAMES)}


class Part:
    """Thin wrapper over the generator's Mesh that takes metric points."""

    def __init__(self, mesh_cls, swatch="hull"):
        self.m = mesh_cls(uv=SWATCH[swatch])
        self.swatch = swatch

    def face(self, pts, inside=None, out=None, swatch=None):
        px = [to_px(p) for p in pts]
        uv = SWATCH[swatch or self.swatch]
        old = self.m.uv
        self.m.uv = uv
        if inside is not None:
            self.m.face_from(to_px(inside), *px)
        else:
            self.m.face(*px, out=out)
        self.m.uv = old

    # ── primitives ──
    def prism(self, a, b, r, n=8, swatch=None, caps=True, r_b=None, phase=0.0):
        """Faceted cylinder/cone from a to b."""
        axis = norm(sub(b, a))
        ref = (0, 1, 0) if abs(axis[1]) < 0.9 else (1, 0, 0)
        u = norm(cross(axis, ref))
        v = cross(axis, u)
        r_b = r if r_b is None else r_b
        ring_a, ring_b = [], []
        for i in range(n):
            t = 2 * math.pi * (i + phase) / n
            d = add(mul(u, math.cos(t)), mul(v, math.sin(t)))
            ring_a.append(add(a, mul(d, r)))
            ring_b.append(add(b, mul(d, r_b)))
        centre = lerp(a, b, 0.5)
        for i in range(n):
            j = (i + 1) % n
            self.face([ring_a[i], ring_a[j], ring_b[j], ring_b[i]], inside=centre, swatch=swatch)
        if caps:
            for ring, cpt, o in ((ring_a, a, mul(axis, -1)), (ring_b, b, axis)):
                for i in range(n):
                    self.face([cpt, ring[i], ring[(i + 1) % n]], out=o, swatch=swatch)

    def hexa(self, c, swatch=None):
        """Hexahedron from 8 corners: c[0..3] bottom loop, c[4..7] top loop (same order)."""
        centre = mul(add(add(add(c[0], c[1]), add(c[2], c[3])), add(add(c[4], c[5]), add(c[6], c[7]))), 1 / 8)
        faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        for f in faces:
            self.face([c[i] for i in f], inside=centre, swatch=swatch)

    def box(self, lo, hi, swatch=None):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                   (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], swatch=swatch)

    def plate(self, quad, thick_dir, t, swatch=None):
        """Plate from a 4-point outline (one face) extruded by t along thick_dir."""
        off = mul(norm(thick_dir), t)
        self.hexa(list(quad) + [add(p, off) for p in quad], swatch=swatch)


# ── Main rotor ────────────────────────────────────────────────────────────────
MAST_BASE_H = 2.95
HUB_BOTTOM_H = 3.08
HUB_TOP_H = 3.37            # overall height (spec 3.37 m)
ROTOR_R = 11.9 / 2
MAST_TILT = 5.0             # degrees forward (three-view)


def rotor_base_pivot():
    return (0.0, MAST_BASE_H, ROTOR_STATION)


def build_mast(Mesh):
    p = Part(Mesh, "metal")
    c = ROTOR_STATION
    p.prism((0, MAST_BASE_H - 0.10, c), (0, HUB_BOTTOM_H + 0.02, c), 0.17, n=10)
    # swashplate / pitch-link cover just below the hub
    p.prism((0, HUB_BOTTOM_H - 0.09, c), (0, HUB_BOTTOM_H - 0.01, c), 0.30, n=10, r_b=0.26, swatch="hub")
    return p.m


def build_hub(Mesh):
    """Low-profile faired hub: a 10-sided faceted disc with lobes toward the 5 blades."""
    p = Part(Mesh, "hub")
    c = (0.0, 0.0, ROTOR_STATION)
    n = 10
    def ring(h, r_lobe, r_gap):
        pts = []
        for i in range(n):
            a = 360.0 * i / n
            r = r_lobe if i % 2 == 0 else r_gap
            pts.append(rot_y((r, h, ROTOR_STATION), a, c))
        return pts
    rings = [ring(HUB_BOTTOM_H, 0.46, 0.36), ring(HUB_BOTTOM_H + 0.12, 0.62, 0.46),
             ring(HUB_TOP_H - 0.08, 0.52, 0.40), ring(HUB_TOP_H - 0.02, 0.26, 0.22)]
    inside = (0.0, (HUB_BOTTOM_H + HUB_TOP_H) / 2, ROTOR_STATION)
    for ra, rb in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            p.face([ra[i], ra[j], rb[j], rb[i]], inside=inside)
    top = (0.0, HUB_TOP_H, ROTOR_STATION)
    bot = (0.0, HUB_BOTTOM_H, ROTOR_STATION)
    for i in range(n):
        j = (i + 1) % n
        p.face([top, rings[-1][i], rings[-1][j]], out=(0, 1, 0))
        p.face([bot, rings[0][i], rings[0][j]], out=(0, -1, 0))
    return p.m


def blade_outline():
    """Planform of one blade along +x (metres from the rotor axis): (r, lead, trail, thick)."""
    return [
        (0.45, 0.13, 0.13, 0.09),    # flexbeam / pitch cuff root inside the hub fairing
        (1.20, 0.17, 0.16, 0.07),    # cuff fairing end
        (1.45, 0.17, 0.23, 0.05),    # blade root
        (5.25, 0.17, 0.23, 0.045),
        (5.70, 0.10, 0.25, 0.035),   # swept, tapered tip
        (ROTOR_R, 0.02, 0.24, 0.02),
    ]


def build_blades(Mesh):
    """Five blades in one bone so rotor blur can hide them together. The rotor turns
    counter-clockwise seen from above (US practice): runtime Ry(+angle). Because the
    model is X-mirrored at load, the leading edge is built on the +z side here."""
    p = Part(Mesh, "rotor")
    h = HUB_BOTTOM_H + 0.13
    c = (0.0, h, ROTOR_STATION)
    out = blade_outline()
    for k in range(5):
        az = 72.0 * k
        prev = None
        for r, lead, trail, thick in out:
            twist = 8.0 * (1 - (r - 0.45) / (ROTOR_R - 0.45))   # nose-up twist at the root
            droop = -0.04 * max(0.0, r - 5.25) / 0.7             # slight tip anhedral
            le = (r, h + droop, ROTOR_STATION + lead)
            te = (r, h + droop, ROTOR_STATION - trail)
            mid = (r, h + droop, ROTOR_STATION)
            le = rot_x(le, -twist, mid)
            te = rot_x(te, -twist, mid)
            top = add(lerp(le, te, 0.3), (0, thick / 2, 0))
            bot = add(lerp(le, te, 0.3), (0, -thick / 2, 0))
            sec = [rot_y(q, az, c) for q in (le, top, te, bot)]
            if prev:
                inside = rot_y((r, h + droop, ROTOR_STATION), az, c)
                tip = "rotorTip" if r > 5.71 else None          # light tip caps (blade tracking)
                for i in range(4):
                    j = (i + 1) % 4
                    p.face([prev[i], prev[j], sec[j], sec[i]], inside=inside, swatch=tip)
            else:
                p.face(sec, out=rot_y((-1, 0, 0), az))
            prev = sec
        p.face(prev, out=rot_y((1, 0, 0), az), swatch="rotorTip")
    return p.m


def build_mast_radar(Mesh):
    """Longbow-style mast-mounted radar dome above the hub (non-rotating, optional)."""
    p = Part(Mesh, "radar")
    c = ROTOR_STATION
    p.prism((0, HUB_TOP_H - 0.02, c), (0, HUB_TOP_H + 0.10, c), 0.07, n=8, swatch="metal")
    rings = [(HUB_TOP_H + 0.10, 0.22), (HUB_TOP_H + 0.16, 0.42), (HUB_TOP_H + 0.30, 0.46),
             (HUB_TOP_H + 0.42, 0.40), (HUB_TOP_H + 0.50, 0.20)]
    n = 12
    pts = [[(r * math.cos(2 * math.pi * i / n), y, c + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for y, r in rings]
    inside = (0, HUB_TOP_H + 0.30, c)
    for ra, rb in zip(pts, pts[1:]):
        for i in range(n):
            j = (i + 1) % n
            p.face([ra[i], ra[j], rb[j], rb[i]], inside=inside)
    for ring, y, o in ((pts[0], rings[0][0], -1), (pts[-1], rings[-1][0], 1)):
        for i in range(n):
            p.face([(0, y, c), ring[i], ring[(i + 1) % n]], out=(0, o, 0))
    return p.m


# ── Fan-in-fin ────────────────────────────────────────────────────────────────
FAN_Z = 11.53
FAN_H = 1.35
FAN_R = 0.66                 # blade tip radius (duct 0.70)
FAN_X = 0.03                 # fan plane, slightly left of the centre plane
FAN_BLADES = 8


def fan_centre():
    return (FAN_X, FAN_H, FAN_Z)


def build_fan(Mesh):
    p = Part(Mesh, "rotor")
    c = fan_centre()
    p.prism(add(c, (-0.10, 0, 0)), add(c, (0.14, 0, 0)), 0.15, n=10, swatch="hub")
    for k in range(FAN_BLADES):
        a = 360.0 * k / FAN_BLADES
        quad = []
        for r, chord in ((0.14, 0.13), (FAN_R, 0.10)):
            # chord lies mostly along x, pitched 25 deg toward the rotation direction
            half = chord / 2
            lead = (FAN_X - half * 0.9, FAN_H + r, FAN_Z - half * 0.42)
            trail = (FAN_X + half * 0.9, FAN_H + r, FAN_Z + half * 0.42)
            quad.append((rot_x(lead, a, c), rot_x(trail, a, c)))
        (l0, t0), (l1, t1) = quad
        normal = cross(sub(t0, l0), sub(l1, l0))
        p.plate([l0, t0, t1, l1], normal, 0.015)
    return p.m


def build_fan_stators(Mesh):
    """Fixed stator vanes and gearbox centre body behind the fan (static)."""
    p = Part(Mesh, "metal")
    c = fan_centre()
    p.prism(add(c, (-0.24, 0, 0)), add(c, (-0.10, 0, 0)), 0.13, n=10, r_b=0.15, swatch="hub")
    for k in range(10):
        a = 360.0 * k / 10 + 9
        x = FAN_X - 0.17
        inner = rot_x((x, FAN_H + 0.13, FAN_Z), a, c)
        outer = rot_x((x, FAN_H + 0.70, FAN_Z), a + 12, c)
        p.plate([add(inner, (-0.05, 0, 0)), add(inner, (0.05, 0, 0)),
                 add(outer, (0.05, 0, 0)), add(outer, (-0.05, 0, 0))], rot_x((0, 0, 1), a, (0, 0, 0)), 0.012)
    return p.m


# ── XM301 turret ──────────────────────────────────────────────────────────────
GUN_Z = 0.95                 # turret ring, metres aft of the nose
GUN_RING_TOP = 0.57          # flush with the keel
GUN_RING_BOTTOM = 0.36
TRUNNION_H = 0.44
MUZZLE_Z = -1.28             # muzzle ahead of the nose (overall length 14.295 m)


def turret_pivot():
    return (0.0, GUN_RING_TOP, GUN_Z)


def barrel_pivot():
    return (0.0, TRUNNION_H, GUN_Z)


def build_gun_fairing(Mesh):
    """Stow fairing under the nose: the gun swings back into this slot."""
    p = Part(Mesh, "hull")
    z0, z1 = GUN_Z + 0.20, GUN_Z + 2.35
    top, bot = 0.58, 0.40
    p.hexa([(-0.20, top, z0), (0.20, top, z0), (0.20, top, z1), (-0.20, top, z1),
            (-0.10, bot, z0 + 0.15), (0.10, bot, z0 + 0.15), (0.12, bot + 0.08, z1 - 0.2), (-0.12, bot + 0.08, z1 - 0.2)])
    # dark slot the barrel lies in
    p.box((-0.07, bot - 0.005, z0 + 0.25), (0.07, bot + 0.01, z1 - 0.35), swatch="well")
    return p.m


def build_turret_housing(Mesh):
    p = Part(Mesh, "metal")
    c = GUN_Z
    p.prism((0, GUN_RING_BOTTOM, c), (0, GUN_RING_TOP, c), 0.24, n=12, r_b=0.27, swatch="hull")
    # faceted lower fairing of the turret (see XM301 reference)
    p.hexa([(-0.22, GUN_RING_BOTTOM, c - 0.22), (0.22, GUN_RING_BOTTOM, c - 0.22), (0.18, GUN_RING_BOTTOM, c + 0.24),
            (-0.18, GUN_RING_BOTTOM, c + 0.24), (-0.16, GUN_RING_BOTTOM - 0.08, c - 0.12), (0.16, GUN_RING_BOTTOM - 0.08, c - 0.12),
            (0.12, GUN_RING_BOTTOM - 0.06, c + 0.18), (-0.12, GUN_RING_BOTTOM - 0.06, c + 0.18)], swatch="hull")
    # ammunition feed chute rising into the fuselage
    p.box((0.06, GUN_RING_TOP - 0.02, c + 0.05), (0.16, GUN_RING_TOP + 0.10, c + 0.40), swatch="metal")
    return p.m


def build_gun(Mesh):
    """Cradle, receiver and barrel shroud (pitches with the barrel)."""
    p = Part(Mesh, "metal")
    y = TRUNNION_H
    c = GUN_Z
    p.box((-0.11, y - 0.09, c - 0.30), (0.11, y + 0.08, c + 0.28))                    # receiver
    p.box((-0.13, y - 0.04, c - 0.12), (0.13, y + 0.04, c + 0.04), swatch="hull")     # trunnion yoke
    p.prism((0, y, c - 0.30), (0, y, MUZZLE_Z + 0.30), 0.072, n=8)                    # barrel shroud
    p.prism((0, y, c - 0.40), (0, y, c - 0.30), 0.09, n=8)                            # shroud collar
    return p.m


def build_gun_barrels(Mesh):
    """Three-barrel cluster + muzzle device; spun by the fire animation."""
    p = Part(Mesh, "metal")
    y = TRUNNION_H
    for k in range(3):
        a = 120.0 * k
        off = rot_z((0.032, 0, 0), a)
        p.prism(add((0, y, MUZZLE_Z + 0.36), off), add((0, y, MUZZLE_Z + 0.05), off), 0.024, n=6)
    p.prism((0, y, MUZZLE_Z + 0.10), (0, y, MUZZLE_Z), 0.085, n=8, caps=False)
    p.prism((0, y, MUZZLE_Z + 0.16), (0, y, MUZZLE_Z + 0.10), 0.075, n=8, r_b=0.085)
    return p.m


# ── Nose FLIR turret ──────────────────────────────────────────────────────────
FLIR_C = (0.0, 0.88, 0.26)


def build_flir(Mesh):
    p = Part(Mesh, "metal")
    c = FLIR_C
    rings = [(-0.20, 0.10), (-0.12, 0.25), (0.0, 0.29), (0.12, 0.25), (0.20, 0.10)]
    n = 10
    pts = [[(r * math.cos(2 * math.pi * i / n), c[1] + dy, c[2] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
           for dy, r in rings]
    for ra, rb in zip(pts, pts[1:]):
        for i in range(n):
            j = (i + 1) % n
            p.face([ra[i], ra[j], rb[j], rb[i]], inside=c)
    for ring, dy, o in ((pts[0], rings[0][0], -1), (pts[-1], rings[-1][0], 1)):
        for i in range(n):
            p.face([(0, c[1] + dy, c[2]), ring[i], ring[(i + 1) % n]], out=(0, o, 0))
    # flat sensor window facing forward
    z = c[2] - 0.285
    p.face([(-0.13, c[1] - 0.10, z), (0.13, c[1] - 0.10, z), (0.13, c[1] + 0.10, z), (-0.13, c[1] + 0.10, z)],
           out=(0, 0, -1), swatch="lens")
    return p.m


# ── IRAMS weapon bays ─────────────────────────────────────────────────────────
BAY_Z0, BAY_Z1 = 4.30, 6.45
HINGE = (0.955, 1.28)        # (lateral, height) of the door hinge on the chine
DOOR_FOOT = (0.66, 0.70)     # lower edge of the door on the lower side panel
BAY_OPEN_DEG = 80.0          # door swings up/out, tilted below the stub wings, missiles underneath
# Geo bone rotation (z, degrees) that opens the left door; right door uses the negative.
# Runtime: left door (runtime -x) opens with Rz(-BAY_OPEN_DEG); geo rz maps 1:1 to runtime rz.
BAY_OPEN_GEO_RZ_LEFT = -BAY_OPEN_DEG
GEAR_DOOR_OPEN_GEO_RZ_LEFT = -70.0
# Retracted poses (geo bone rotations, degrees): main arms swing aft/up, tail strut forward/up
MAIN_GEAR_RETRACT_GEO_RX = 72.0
TAIL_GEAR_RETRACT_GEO_RX = -122.0


def bay_frame(side):
    """Unit vectors of a door (closed): s = hinge->foot, n = inward normal (into the bay)."""
    hx, hy = HINGE
    fx, fy = DOOR_FOOT
    s = norm((fx - hx, fy - hy, 0.0))
    n = (-s[1], s[0], 0.0)            # rotate s by +90 deg in the x-y plane
    if n[0] > 0:
        n = mul(n, -1)
    if side < 0:
        s = mirror(s)
        n = mirror(n)
    return s, n


def hinge_point(side, z):
    return (side * HINGE[0], HINGE[1], z)


# Bone pivots of the doors (metres), filled in by the generator from the hull surface
BAY_PIVOT = {}
MAIN_DOOR_PIVOT = {}


def build_bay_rails(Mesh, side):
    """Stiffeners / missile rail beams on the inside of a bay door (the skin is cut from the hull)."""
    p = Part(Mesh, "metal")
    s, n = bay_frame(side)
    L = math.dist(HINGE, DOOR_FOOT)
    a0 = hinge_point(side, BAY_Z0)
    # inner stiffeners / missile rail beams
    for t in (0.20, 0.47, 0.74):
        r0 = add(add(a0, mul(s, L * t)), mul(n, 0.035))
        r1 = add(add(a0, mul(s, L * t)), (0, 0, 1.75))
        r1 = add(r1, mul(n, 0.035))
        p.plate([add(r0, mul(s, -0.025)), add(r1, mul(s, -0.025)), add(r1, mul(s, 0.025)), add(r0, mul(s, 0.025))],
                n, 0.05, swatch="metal")
    return p.m


def hellfire(p, front, axis, r=0.089, length=1.63):
    """Hellfire round (body, seeker dome, mid and tail fins) from its front point along axis."""
    axis = norm(axis)
    # body with the standard munition bands: yellow = high-explosive warhead, brown = rocket motor
    stations = [(0.12, "missile"), (0.30, "missileBand"), (0.36, "missile"), (0.95, "missileMotor"),
                (1.01, "missile"), (length, None)]
    for (z0, sw), (z1, _) in zip(stations, stations[1:]):
        p.prism(add(front, mul(axis, z0)), add(front, mul(axis, z1)), r, n=8, swatch=sw, caps=z1 == length)
    p.prism(front, add(front, mul(axis, 0.12)), 0.035, n=8, r_b=r, swatch="seeker")
    ref = (0, 1, 0) if abs(axis[1]) < 0.9 else (1, 0, 0)
    u0 = norm(cross(axis, ref))
    v0 = cross(axis, u0)
    u = norm(add(u0, v0))          # X-configured fins
    v = norm(sub(v0, u0))
    for z0, z1, span in ((0.55, 0.85, 0.12), (1.40, 1.60, 0.10)):
        for d in (u, v, mul(u, -1), mul(v, -1)):
            root0 = add(add(front, mul(axis, z0)), mul(d, r))
            root1 = add(add(front, mul(axis, z1)), mul(d, r))
            tip1 = add(root1, mul(d, span))
            tip0 = add(add(root0, mul(d, span)), mul(axis, (z1 - z0) * 0.5))
            p.plate([root0, root1, tip1, tip0], cross(d, axis), 0.008, swatch="missile")


BAY_MISSILE_T = (0.20, 0.47, 0.74)      # positions across the door, hinge (0) to foot (1)
# SBW fires Hellfire position (ammo - 1) first; order: outer pair, middle pair, inner pair,
# alternating left (+1) and right (-1). Entry i is the missile at data ShootPos index i.
HELLFIRE_ORDER = [(-1, 0), (1, 0), (-1, 1), (1, 1), (-1, 2), (1, 2)]   # (side, slot) slot 0 = inner


def bay_missile_centre(side, slot):
    s, n = bay_frame(side)
    L = math.dist(HINGE, DOOR_FOOT)
    base = add(hinge_point(side, BAY_Z0 + 0.20), mul(s, L * BAY_MISSILE_T[slot]))
    return base, add(base, mul(n, 0.21))


def build_bay_missile(Mesh, side, slot):
    """One Hellfire on its launch rail on the inner face of the door (swings out with it)."""
    p = Part(Mesh, "missile")
    s, n = bay_frame(side)
    base, centre = bay_missile_centre(side, slot)
    rail = add(base, mul(n, 0.035))
    p.plate([add(rail, mul(s, -0.02)), add(rail, mul(s, 0.02)),
             add(add(rail, mul(s, 0.02)), (0, 0, 1.4)), add(add(rail, mul(s, -0.02)), (0, 0, 1.4))],
            n, 0.10, swatch="metal")
    hellfire(p, centre, (0, 0, 1))
    return p.m


def bay_missile_open_front(side, slot):
    """Nose of a Hellfire with the door open (metres, parts frame): its launch point."""
    _, centre = bay_missile_centre(side, slot)
    hx, hy = BAY_PIVOT[side][0], BAY_PIVOT[side][1]
    ang = math.radians(BAY_OPEN_DEG) * side
    x, y = centre[0] - hx, centre[1] - hy
    return (hx + x * math.cos(ang) - y * math.sin(ang), hy + x * math.sin(ang) + y * math.cos(ang), centre[2])


def build_bay_well(Mesh, side):
    """Dark recess behind the door (visible when open)."""
    p = Part(Mesh, "well")
    s, n = bay_frame(side)
    L = math.dist(HINGE, DOOR_FOOT)
    depth = 0.46
    top = BAY_PIVOT[side]
    a0, a1 = (top[0], top[1], BAY_Z0), (top[0], top[1], BAY_Z1)
    b0, b1 = add(hinge_point(side, BAY_Z0), mul(s, L)), add(hinge_point(side, BAY_Z1), mul(s, L))
    back = [add(q, mul(n, depth)) for q in (a0, a1, b1, b0)]
    front = [a0, a1, b1, b0]
    centre = mul(add(add(back[0], back[2]), add(front[0], front[2])), 0.25)
    # inward-facing faces of an open box (normals point into the cavity)
    for i in range(4):
        j = (i + 1) % 4
        p.face([front[i], front[j], back[j], back[i]], out=sub(centre, lerp(front[i], back[j], 0.5)))
    p.face(back, out=mul(n, -1))
    return p.m


# ── EFAMS stub wings ──────────────────────────────────────────────────────────
# Mounted high on the shoulder so the weapon bay doors swing out underneath them.
EFAMS_ROOT = (0.80, 1.98)          # (half width, height) of the wing root
EFAMS_TIP_W = 2.45
EFAMS_ANHEDRAL = math.radians(6)
EFAMS_T = 0.10
STINGER_PYLON_W = 1.62             # inboard pylon: 6-round Stinger launcher
HYDRA_PYLON_W = 2.18               # outboard pylon: 19-tube Hydra pod
STINGER_FRONT = 4.62
STINGER_LEN, STINGER_R = 1.52, 0.035
HYDRA_FRONT, HYDRA_LEN, HYDRA_R = 4.70, 1.70, 0.20


def efams_under(w):
    """Height of the wing's underside at half width w."""
    return EFAMS_ROOT[1] - (w - EFAMS_ROOT[0]) * math.tan(EFAMS_ANHEDRAL) - EFAMS_T / 2


def build_efams(Mesh, side):
    p = Part(Mesh, "hull")
    root_w, root_h = EFAMS_ROOT
    tip_h = root_h - (EFAMS_TIP_W - root_w) * math.tan(EFAMS_ANHEDRAL)
    rz0, rz1 = 4.85, 5.85
    tz0, tz1 = 5.05, 5.70
    # the root runs on into the fuselage (whose shoulder is ~0.64 m out at this height), so the
    # wing meets the skin with no gap; same anhedral plane, so pylons and rounds don't move
    in_w = 0.58
    in_h = root_h + (root_w - in_w) * math.tan(EFAMS_ANHEDRAL)
    pts = [(side * in_w, in_h, rz0), (side * in_w, in_h, rz1),
           (side * EFAMS_TIP_W, tip_h, tz1), (side * EFAMS_TIP_W, tip_h, tz0)]
    p.plate([add(q, (0, -EFAMS_T / 2, 0)) for q in pts], (0, 1, 0), EFAMS_T)
    # Stinger pylon and launcher rail beam
    w = side * STINGER_PYLON_W
    y = efams_under(STINGER_PYLON_W)
    p.box((w - 0.05, y - 0.16, 4.95), (w + 0.05, y, 5.70), swatch="metal")
    p.box((w - 0.16, y - 0.22, 4.80), (w + 0.16, y - 0.16, 5.90), swatch="metal")
    # Hydra pylon and pod (tube openings at the front)
    w = side * HYDRA_PYLON_W
    y = efams_under(HYDRA_PYLON_W)
    p.box((w - 0.05, y - 0.12, 4.95), (w + 0.05, y, 5.70), swatch="metal")
    c = y - 0.12 - HYDRA_R
    p.prism((w, c, HYDRA_FRONT), (w, c, HYDRA_FRONT + HYDRA_LEN), HYDRA_R, n=12, swatch="metal")
    p.prism((w, c, HYDRA_FRONT - 0.005), (w, c, HYDRA_FRONT + 0.02), HYDRA_R * 0.82, n=12, swatch="well")
    return p.m


# Stinger rounds: 2 rows x 3 under each launcher beam. SBW fires position (ammo - 1) first;
# entries alternate left (+1) / right (-1), inner row first, so missiles go outer -> inner.
STINGER_ORDER = [(s, row, col) for row in (0, 1) for col in (-1, 0, 1) for s in (1, -1)]


def stinger_front(side, row, col):
    y = efams_under(STINGER_PYLON_W) - 0.22 - STINGER_R - 0.01 - row * (2 * STINGER_R + 0.02)
    return (side * STINGER_PYLON_W + col * (2 * STINGER_R + 0.03), y, STINGER_FRONT)


def hydra_front(side):
    y = efams_under(HYDRA_PYLON_W) - 0.12 - HYDRA_R
    return (side * HYDRA_PYLON_W, y, HYDRA_FRONT)


def build_stinger(Mesh, side, row, col):
    p = Part(Mesh, "missile")
    f = stinger_front(side, row, col)
    r = STINGER_R
    p.prism(add(f, (0, 0, 0.10)), add(f, (0, 0, STINGER_LEN)), r, n=8, swatch="missile")
    p.prism(f, add(f, (0, 0, 0.10)), 0.012, n=8, r_b=r, swatch="seeker")
    p.prism(add(f, (0, 0, 0.30)), add(f, (0, 0, 0.36)), r * 1.02, n=8, swatch="missileBand")
    for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)):
        a = add(add(f, (0, 0, STINGER_LEN - 0.14)), mul(d, r))
        b = add(add(f, (0, 0, STINGER_LEN)), mul(d, r))
        p.plate([a, b, add(b, mul(d, 0.025)), add(a, mul(d, 0.025))], cross(d, (0, 0, 1)), 0.005, swatch="missile")
    return p.m


# ── Landing gear ──────────────────────────────────────────────────────────────
MAIN_PIVOT = (0.64, 0.90, 1.95)          # trailing-arm trunnion inside the lower side panel
MAIN_AXLE = (0.72, 0.27, 2.32)           # arm end, gear down (wheel sits inboard of it)
MAIN_WHEEL_R = 0.27
TAIL_PIVOT = (0.0, 0.86, 10.22)
TAIL_AXLE = (0.0, 0.17, 10.62)
TAIL_WHEEL_R = 0.17


def wheel(p, centre, axis, r, width, hub_r):
    a = add(centre, mul(norm(axis), -width / 2))
    b = add(centre, mul(norm(axis), width / 2))
    p.prism(a, b, r, n=12, swatch="rubber")
    p.prism(add(a, mul(norm(axis), -0.005)), add(b, mul(norm(axis), 0.005)), hub_r, n=8, swatch="metal")


def build_main_gear(Mesh, side):
    p = Part(Mesh, "metal")
    piv = (side * MAIN_PIVOT[0], MAIN_PIVOT[1], MAIN_PIVOT[2])
    axle = (side * MAIN_AXLE[0], MAIN_AXLE[1], MAIN_AXLE[2])
    p.prism(piv, axle, 0.06, n=6)                                          # trailing arm
    oleo_top = (side * 0.70, 1.05, 2.35)
    p.prism(oleo_top, lerp(piv, axle, 0.65), 0.045, n=6)                  # oleo strut
    p.prism(add(oleo_top, (0, -0.02, 0)), lerp(oleo_top, lerp(piv, axle, 0.65), 0.45), 0.065, n=6)
    stub = add(axle, (-side * 0.06, 0, 0))
    p.prism(axle, stub, 0.05, n=6)
    # wheel inboard of the trailing arm so it folds into the well
    wheel(p, add(axle, (-side * 0.13, 0, 0)), (1, 0, 0), MAIN_WHEEL_R, 0.17, 0.12)
    return p.m


def build_tail_gear(Mesh):
    p = Part(Mesh, "metal")
    p.prism(TAIL_PIVOT, TAIL_AXLE, 0.05, n=6)
    fork_l = add(TAIL_AXLE, (0.07, 0, 0))
    fork_r = add(TAIL_AXLE, (-0.07, 0, 0))
    p.prism(lerp(TAIL_PIVOT, TAIL_AXLE, 0.7), fork_l, 0.025, n=6)
    p.prism(lerp(TAIL_PIVOT, TAIL_AXLE, 0.7), fork_r, 0.025, n=6)
    wheel(p, TAIL_AXLE, (1, 0, 0), TAIL_WHEEL_R, 0.10, 0.07)
    return p.m


MAIN_DOOR_Z = (2.05, 3.05)


def build_main_gear_well(Mesh, side, front=None):
    """Box behind a main gear door. ``front``: the door opening's corners (metres; top fore, top aft,
    foot aft, foot fore) so the rim sits on the hull skin; else a flat opening from HINGE."""
    p = Part(Mesh, "well")
    s, n = bay_frame(side)
    if front is None:
        L = math.dist(HINGE, DOOR_FOOT)
        a0 = (side * 0.955, 1.26, MAIN_DOOR_Z[0])
        a1 = (side * 0.955, 1.26, MAIN_DOOR_Z[1])
        front = [a0, a1, add(a1, mul(s, L)), add(a0, mul(s, L))]
    back = [add(q, mul(n, 0.40)) for q in front]
    centre = mul(add(add(back[0], back[2]), add(front[0], front[2])), 0.25)
    for i in range(4):
        j = (i + 1) % 4
        p.face([front[i], front[j], back[j], back[i]], out=sub(centre, lerp(front[i], back[j], 0.5)))
    p.face(back, out=mul(n, -1))
    return p.m


TAIL_WELL_Z = (9.20, 10.35)      # opening in the boom's keel panel (retracted wheel sits at ~9.4)
TAIL_WELL_TOP = 1.10
TAIL_DOOR_OPEN_GEO_RZ_LEFT = -90.0


def tail_well_edge(keel_at, z):
    """(half width, height) of the tail well opening at station z: half the keel panel."""
    w, h = keel_at(z)
    return w * 0.5, h


def tail_door_hinge(side, keel_at):
    w0, h0 = tail_well_edge(keel_at, TAIL_WELL_Z[0])
    w1, h1 = tail_well_edge(keel_at, TAIL_WELL_Z[1])
    return (side * (w0 + w1) / 2, (h0 + h1) / 2, TAIL_WELL_Z[0])


def build_tail_gear_door(Mesh, side, keel_at):
    """One of two doors closing the tail wheel well, hinged on the well's outer edge."""
    p = Part(Mesh, "hull")
    z0, z1 = TAIL_WELL_Z
    w0, h0 = tail_well_edge(keel_at, z0)
    w1, h1 = tail_well_edge(keel_at, z1)
    p.plate([(0.0, h0, z0), (0.0, h1, z1), (side * w1, h1, z1), (side * w0, h0, z0)], (0, 1, 0), 0.02)
    return p.m


def build_tail_gear_well(Mesh, keel_at):
    """Open-bottomed box in the boom the tail wheel retracts into."""
    p = Part(Mesh, "well")
    z0, z1 = TAIL_WELL_Z
    w0, h0 = tail_well_edge(keel_at, z0)
    w1, h1 = tail_well_edge(keel_at, z1)
    t = TAIL_WELL_TOP
    corners = {"l0": (w0, h0, z0), "l1": (w1, h1, z1), "r0": (-w0, h0, z0), "r1": (-w1, h1, z1)}
    up = lambda q: (q[0], t, q[2])          # noqa: E731
    centre = (0.0, (h0 + t) / 2, (z0 + z1) / 2)
    for a, b in (("l0", "l1"), ("l1", "r1"), ("r1", "r0"), ("r0", "l0")):
        qa, qb = corners[a], corners[b]
        p.face([qa, qb, up(qb), up(qa)], out=sub(centre, lerp(qa, up(qb), 0.5)))
    p.face([up(corners["l0"]), up(corners["l1"]), up(corners["r1"]), up(corners["r0"])], out=(0, -1, 0))
    return p.m
