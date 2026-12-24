"""
Stage 4 parts for the RAH-66: canopy (frames, glass, opening hoods), cockpit tub,
two crew stations (seats, sidestick, collective, pedals, instrument panels with
multifunction displays) and the external navigation lights.

Same metric frame as parts.py: x = lateral (+ = aircraft's left), y = height above
ground, z = metres aft of the nose tip.

Crew layout follows the real aircraft (pilot front, gunner rear) and is fitted to how
SBW seats a player: the player's feet sit exactly at the seat position, the thighs
rest 0.625 m above it, the head spans +1.5..+2.0 m, and in the default riding pose the
hands end up 0.37 m ahead of and 0.87 m above the seat position, 0.37 m either side of
the centre line. The sidestick and collective grips are placed there.

Canopy glass lives in bones whose names end in "Glass"; the addon draws those in a
late translucent pass (see GlassPass.java) so the cockpit shows through them.
"""
import math

from parts import (Part, PX, ROTOR_STATION, SWATCH, add, cross, lerp, mul, norm, sub, to_px)

# ── Canopy surface ────────────────────────────────────────────────────────────
# Longitudinal lines of the faceted canopy: d, sill (h, w) on the fuselage shoulder,
# upper chine (h, w), roof edge (h, w). Same table as stage 2; the canopy shape is unchanged.
CANOPY = [
    (1.18, (1.58, 0.55), (1.64, 0.48), (1.68, 0.34)),
    (2.20, (1.76, 0.59), (2.25, 0.52), (2.48, 0.30)),
    (2.90, (1.82, 0.61), (2.32, 0.55), (2.56, 0.30)),
    (3.60, (1.86, 0.63), (2.35, 0.56), (2.58, 0.30)),
    (4.30, (1.93, 0.64), (2.36, 0.56), (2.56, 0.30)),
    (4.62, (1.97, 0.64), (2.45, 0.54), (2.64, 0.32)),
]
LINES = {"sill": 1, "mid": 2, "roof": 3}

# Transverse frame lines, as the station d where they cross the sill, mid and roof lines, from
# photos of the prototypes: the windscreen runs back to the A-pillar, whose foot kinks aft round
# a body-coloured cheek; from the top of the A-pillar a brace slants aft down to the sill, making
# the pilot's side window a kite with a small triangular pane behind it; the crew stations are
# split by a near-upright divider, and the gunner's square window ends at the pylon.
FRONT = {"sill": 1.18, "mid": 1.18, "roof": 1.18}       # canopy base on the nose deck
PILLAR = {"sill": 1.98, "mid": 1.72, "roof": 2.20}      # A-pillar: edge of the pilot's hood
BRACE = {"sill": 2.72, "mid": 2.53, "roof": 2.29}       # slanting brace in the pilot's hood
DIVIDER = {"sill": 2.92, "mid": 2.95, "roof": 3.00}     # between the crew stations
REAR = {"sill": 4.30, "mid": 4.30, "roof": 4.30}        # aft end of the gunner's glazing
END = 4.62

POST = 0.055            # width of a frame along its own hood's edge
RAIL = 0.050            # height of the sill rail and of the roof rails
FRAME_OUT = 0.012       # the frames stand this far proud of the glass ...
FRAME_IN = 0.022        # ... and reach this far inside it


def line_wh(line, d):
    """(w, h) of a canopy line at station d (piecewise linear, like the loft)."""
    k = LINES[line]
    rows = CANOPY
    if d <= rows[0][0]:
        return rows[0][k][1], rows[0][k][0]
    for a, b in zip(rows, rows[1:]):
        if a[0] <= d <= b[0]:
            t = (d - a[0]) / (b[0] - a[0])
            return a[k][1] + (b[k][1] - a[k][1]) * t, a[k][0] + (b[k][0] - a[k][0]) * t
    return rows[-1][k][1], rows[-1][k][0]


def cpt(line, d, side):
    w, h = line_wh(line, d)
    return (side * w, h, d)


def sum_pts(pts):
    s = (0.0, 0.0, 0.0)
    for p in pts:
        s = add(s, p)
    return s


def shift(b, by):
    """Boundary ``b`` moved ``by`` metres aft."""
    return {k: v + by for k, v in b.items()}


# The canopy skin is three strips of facets, each addressed by (d, v): d = station, v = 0..1
# across the strip. L: sill -> mid, U: mid -> roof edge (one each side), C: across the roof.
# Frames and panes are polygons cut out of the same strips along common edges, so they always
# meet exactly and nothing can stick out past a corner.
STRIP = {"L": ("sill", "mid"), "U": ("mid", "roof")}


def skin(kind, side, d, v):
    if kind == "C":
        return lerp(cpt("roof", d, 1), cpt("roof", d, -1), v)
    a, b = STRIP[kind]
    return lerp(cpt(a, d, side), cpt(b, d, side), v)


def facet_normal(kind, side, d):
    d = min(max(d, CANOPY[0][0] + 0.03), CANOPY[-1][0] - 0.03)
    along = sub(skin(kind, side, d + 0.02, 0.5), skin(kind, side, d - 0.02, 0.5))
    n = norm(cross(along, sub(skin(kind, side, d, 1), skin(kind, side, d, 0))))
    out = sub(skin(kind, side, d, 0.5), (0.0, cpt("sill", d, 1)[1] - 0.3, d))
    return n if sum(n[k] * out[k] for k in range(3)) > 0 else mul(n, -1)


def skin_normal(kind, side, d, v):
    """Facet normal; on a line two strips share, their average, so frames join across it."""
    if kind == "C":
        if v < 1e-6 or v > 1 - 1e-6:
            return norm(add(facet_normal("C", 1, d), facet_normal("U", 1 if v < 0.5 else -1, d)))
    elif kind == "U":
        if v < 1e-6:
            return norm(add(facet_normal("U", side, d), facet_normal("L", side, d)))
        if v > 1 - 1e-6:
            return norm(add(facet_normal("U", side, d), facet_normal("C", 1, d)))
    elif v > 1 - 1e-6:
        return norm(add(facet_normal("L", side, d), facet_normal("U", side, d)))
    return facet_normal(kind, side, d)


def _split(poly, d):
    """Convex (d, v, edge) polygon cut at station d into (front, aft); edge i runs to vertex i+1."""
    front, aft = [], []
    n = len(poly)
    for i, (pd, pv, e) in enumerate(poly):
        qd, qv, _ = poly[(i + 1) % n]
        if pd <= d + 1e-9:
            front.append((pd, pv, e))
        if pd >= d - 1e-9:
            aft.append((pd, pv, e))
        if (pd - d) * (qd - d) < -1e-15:
            t = (d - pd) / (qd - pd)
            x = (d, pv + (qv - pv) * t)
            if pd < d:
                front.append((*x, False))          # the cut itself is no edge of the frame
                aft.append((*x, e))
            else:
                aft.append((*x, False))
                front.append((*x, e))
    return front, aft


def pieces(poly):
    """``poly`` cut at the canopy's stations, where the skin bends."""
    out = []
    for d in [r[0] for r in CANOPY]:
        if min(q[0] for q in poly) < d - 1e-6 and max(q[0] for q in poly) > d + 1e-6:
            front, poly = _split(poly, d)
            out.append(front)
    return out + [poly]


def region(b0, b1, v0, v1, kind, edges=(True, True, True, True)):
    """The part of a strip between boundaries b0 and b1 and heights v0..v1, as (d, v, edge) corners.
    ``edges``: which of (b0, top, b1, bottom) are free edges that need a side wall."""
    if kind == "C":
        at = lambda b, v: b["roof"]                                            # noqa: E731
    else:
        lo, hi = STRIP[kind]
        at = lambda b, v: b[lo] + (b[hi] - b[lo]) * v                          # noqa: E731
    e0, top, e1, bottom = edges
    return [(at(b0, v0), v0, e0), (at(b0, v1), v1, top), (at(b1, v1), v1, e1), (at(b1, v0), v0, bottom)]


def frame(p, kind, side, poly):
    """A frame member: ``poly`` of the skin given thickness, body colour outside, dark inside."""
    for piece in pieces(poly):
        pts = [skin(kind, side, d, v) for d, v, _ in piece]
        ns = [skin_normal(kind, side, d, v) for d, v, _ in piece]
        hi = [add(q, mul(n, FRAME_OUT)) for q, n in zip(pts, ns)]
        lo = [add(q, mul(n, -FRAME_IN)) for q, n in zip(pts, ns)]
        out = facet_normal(kind, side, piece[0][0])
        p.face(hi, out=out, swatch="hull")
        p.face(lo, out=mul(out, -1), swatch="frame")
        c = mul(sum_pts(pts), 1.0 / len(pts))
        for i, (_, _, edge) in enumerate(piece):
            k = (i + 1) % len(piece)
            if edge:
                p.face([lo[i], lo[k], hi[k], hi[i]], out=sub(lerp(pts[i], pts[k], 0.5), c), swatch="frame")


def pane(p, kind, side, poly, swatch="glass"):
    for piece in pieces(poly):
        p.face([skin(kind, side, d, v) for d, v, _ in piece], out=facet_normal(kind, side, piece[0][0]), swatch=swatch)


def rail_v(kind, b0, b1):
    """RAIL as a fraction of the strip's width, taken in the middle of b0..b1."""
    key = "roof" if kind == "C" else STRIP[kind][0]
    d = (b0[key] + b1[key]) / 2
    a, b = skin(kind, 1, d, 0), skin(kind, 1, d, 1)
    return RAIL / math.dist(a, b)


def side_window(frames, glass, side, b0, b1):
    """One side window between two posts: the glass runs unbroken over the mid line, with a rail
    along the sill and one along the roof edge."""
    vl, vu = rail_v("L", b0, b1), 1 - rail_v("U", b0, b1)
    if frames:
        frame(frames, "L", side, region(b0, b1, 0, vl, "L", (False, True, False, True)))
        frame(frames, "U", side, region(b0, b1, vu, 1, "U", (False, False, False, True)))
    if glass:
        pane(glass, "L", side, region(b0, b1, vl, 1, "L"))
        pane(glass, "U", side, region(b0, b1, 0, vu, "U"))


def post(p, side, b0, b1):
    for kind in ("L", "U"):
        frame(p, kind, side, region(b0, b1, 0, 1, kind, (True, False, True, kind == "L")))


def roof(frames, glass, b0, b1):
    """Roof pane with its rails, between two arches."""
    v = rail_v("C", b0, b1)
    if frames:
        frame(frames, "C", 1, region(b0, b1, 0, v, "C", (False, True, False, False)))
        frame(frames, "C", 1, region(b0, b1, 1 - v, 1, "C", (False, False, False, True)))
    if glass:
        pane(glass, "C", 1, region(b0, b1, v, 1 - v, "C"))


def arch(p, b0, b1):
    frame(p, "C", 1, region(b0, b1, 0, 1, "C", (True, False, True, False)))


# ── Canopy pieces ─────────────────────────────────────────────────────────────
def windscreen(frames, glass):
    """The windscreen (part of the pilot's hood): a flat front pane and a quarter light either
    side, over the body-coloured cheeks."""
    base, top = shift(FRONT, POST), shift(PILLAR, -POST * 0.5)
    vu = 1 - rail_v("U", base, top)
    for s in (1, -1):
        if frames:
            frame(frames, "L", s, region(FRONT, PILLAR, 0, 1, "L", (True, True, False, True)))      # cheek
            frame(frames, "U", s, region(FRONT, base, 0, 1, "U", (True, False, True, False)))
            frame(frames, "U", s, region(top, PILLAR, 0, 1, "U", (True, False, False, False)))
            frame(frames, "U", s, region(base, top, vu, 1, "U", (False, False, False, True)))
        if glass:
            pane(glass, "U", s, region(base, top, 0, vu, "U"))
    if frames:
        arch(frames, FRONT, base)
        arch(frames, top, PILLAR)
    roof(frames, glass, base, top)


def front_hood(frames, glass):
    """The pilot's hood behind the A-pillar: kite window, brace, triangular pane, divider."""
    a0, a1 = PILLAR, shift(PILLAR, POST * 0.6)
    b0, b1 = shift(BRACE, -POST / 2), shift(BRACE, POST / 2)
    c0, c1 = shift(DIVIDER, -POST * 0.6), DIVIDER
    # the brace meets the A-pillar at the roof edge
    b0 = dict(b0, roof=max(b0["roof"], a1["roof"]))
    for s in (1, -1):
        if frames:
            post(frames, s, a0, a1)
            post(frames, s, b0, b1)
            post(frames, s, c0, c1)
        side_window(frames, glass, s, a1, b0)
        side_window(frames, glass, s, b1, c0)
    if frames:
        arch(frames, a0, a1)
        arch(frames, c0, c1)
    roof(frames, glass, a1, c0)


def rear_hood(frames, glass):
    """The gunner's hood: one square window a side."""
    a0, a1 = DIVIDER, shift(DIVIDER, POST * 0.6)
    c0, c1 = shift(REAR, -POST), REAR
    for s in (1, -1):
        if frames:
            post(frames, s, a0, a1)
            post(frames, s, c0, c1)
        side_window(frames, glass, s, a1, c0)
    if frames:
        arch(frames, a0, a1)
        arch(frames, c0, c1)
    roof(frames, glass, a1, c0)


def hood_mesh(Mesh, builders, glass):
    p = Part(Mesh, "glass" if glass else "frame")
    for build in builders:
        build(None if glass else p, p if glass else None)
    return p.m


def build_rear_fairing(Mesh, loft):
    """Opaque aft end of the canopy that blends into the rotor pylon; its front face is
    the bulkhead seen behind the gunner."""
    m = Mesh(uv=SWATCH["hull"])
    secs = []
    for d in (REAR["sill"], END):
        secs.append([to_px((0.0, line_wh("sill", d)[1], d)), to_px(cpt("sill", d, 1)), to_px(cpt("mid", d, 1)),
                     to_px(cpt("roof", d, 1)), to_px((0.0, line_wh("roof", d)[1], d))])
    loft(m, secs)
    return m


def hinge(front, rear, side=-1):
    """Hood hinge on the right sill (geo -x): front and rear points."""
    return cpt("sill", front["sill"], side), cpt("sill", rear["sill"], side)


# Bone helpers for a hood that turns about an arbitrary (sloped) hinge line.
def axis_rotation(a, b):
    """Geo bone rotation (rx, ry) whose local +z runs along hinge a->b.

    SimpleBedrockModel builds a bone rotation as Rz(rz)·Ry(-ry)·Rx(-rx) in its X-mirrored
    runtime space, so a parent bone with this rotation gives its child a local z axis along
    the hinge; animating the child's z rotation then swings the hood about the hinge."""
    h = norm((-(b[0] - a[0]), b[1] - a[1], b[2] - a[2]))     # runtime direction
    rx = math.degrees(math.asin(h[1]))
    ry = math.degrees(math.atan2(-h[0], h[2]))
    return rx, ry


def _rt_matrix(rx, ry):
    """Runtime rotation matrix Ry(-ry)·Rx(-rx) (rows)."""
    a, b = math.radians(-rx), math.radians(-ry)
    rx_m = [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]
    ry_m = [[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]
    return [[sum(ry_m[i][k] * rx_m[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def unrotate_mesh(mesh_json, pivot_px, rx, ry):
    """Stores mesh geometry in the hinge frame so that, after the parent's bind rotation,
    it ends up exactly where it was modelled."""
    m = _rt_matrix(rx, ry)
    mt = [[m[j][i] for j in range(3)] for i in range(3)]          # inverse = transpose

    def tf(v, about):
        r = [-(v[0] - about[0]), v[1] - about[1], v[2] - about[2]]  # geo -> runtime (mirror x)
        q = [sum(mt[i][k] * r[k] for k in range(3)) for i in range(3)]
        return [round(-q[0] + about[0], 4), round(q[1] + about[1], 4), round(q[2] + about[2], 4)]
    mesh_json["positions"] = [tf(v, pivot_px) for v in mesh_json["positions"]]
    mesh_json["normals"] = [[round(c, 5) for c in tf(n, [0, 0, 0])] for n in mesh_json["normals"]]
    return mesh_json


# ── Cockpit tub ───────────────────────────────────────────────────────────────
# Inner wall profile (w, h) from the floor centre up to the canopy sill. Under the main
# gear wells (2.05..3.05 m) the lower wall slants inward to clear them; elsewhere the tub
# is wide enough for the crew's arms and splayed legs.
FLOOR_H = 0.72
TUB_FRONT, TUB_REAR = 1.40, 4.20
NARROW = [(0.20, FLOOR_H), (0.50, 1.36), (0.55, 1.40)]
WIDE = [(0.40, FLOOR_H), (0.55, 0.90), (0.55, 1.40)]
TUB_STATIONS = [(TUB_FRONT, WIDE), (1.95, WIDE), (2.05, NARROW), (3.05, NARROW), (3.12, WIDE), (TUB_REAR, WIDE)]


def build_tub(Mesh, shoulder_at):
    """Open-topped cockpit tub. Faces point into the cockpit (it is seen from inside)."""
    p = Part(Mesh, "interior")
    secs = []
    for d, prof in TUB_STATIONS:
        sw, sh = shoulder_at(d)
        half = [(0.0, FLOOR_H, d)] + [(w, h, d) for w, h in prof] + [(sw - 0.02, sh, d)]
        secs.append(half)
    for a, b in zip(secs, secs[1:]):
        dm = (a[0][2] + b[0][2]) / 2
        centre = (0.0, 1.30, dm)
        for i in range(len(a) - 1):
            for s in (1, -1):
                q = [(s * v[0], v[1], v[2]) for v in (a[i], a[i + 1], b[i + 1], b[i])]
                c = mul(sum_pts(q), 0.25)
                p.face(q, out=sub(centre, c), swatch="interior")
    # front (footwell) and rear bulkheads
    for sec, inward in ((secs[0], 1), (secs[-1], -1)):
        ring = sec + [(-v[0], v[1], v[2]) for v in reversed(sec[1:])]
        top_c = (0.0, ring[len(sec) - 1][1], sec[0][2])
        ring = ring[:len(sec)] + [top_c] + ring[len(sec):]
        c = (0.0, 1.20, sec[0][2])
        for i in range(len(ring)):
            p.face([c, ring[i], ring[(i + 1) % len(ring)]], out=(0, 0, inward))
    return p.m


# ── Crew stations ─────────────────────────────────────────────────────────────
PILOT = (2.25, 0.30)      # (d of the seat position, height of the seat position) = SBW seat 0
GUNNER = (3.50, 0.40)     # SBW seat 1
THIGH = 0.615             # cushion top above the seat position
HAND_FWD, HAND_UP, HAND_W = 0.37, 0.87, 0.375


def seat(p, d, y):
    hc = y + THIGH
    p.box((-0.24, hc - 0.10, d - 0.30), (0.24, hc, d + 0.14), swatch="seat")                 # cushion
    p.box((-0.18, FLOOR_H, d - 0.24), (0.18, hc - 0.10, d + 0.10), swatch="interior")         # bucket base
    top = y + 1.52
    p.hexa([(-0.25, hc, d + 0.14), (0.25, hc, d + 0.14), (0.25, hc, d + 0.23), (-0.25, hc, d + 0.23),
            (-0.22, top, d + 0.17), (0.22, top, d + 0.17), (0.22, top, d + 0.25), (-0.22, top, d + 0.25)],
           swatch="seat")                                                                    # back
    p.box((-0.13, top - 0.05, d + 0.26), (0.13, y + 1.86, d + 0.33), swatch="seat")           # headrest
    for s in (1, -1):
        p.box((s * 0.24, hc - 0.10, d - 0.26), (s * 0.29, hc + 0.22, d + 0.20), swatch="interior")  # bucket side
        p.box((s * 0.13, FLOOR_H, d + 0.25), (s * 0.19, top - 0.02, d + 0.31), swatch="metal")      # stroking column


def console(p, d, y):
    """The side consoles the sidestick and the collective stand on, and a switch box on each wall."""
    z = d - HAND_FWD
    top = y + HAND_UP - 0.22
    p.box((-0.56, FLOOR_H, z - 0.16), (-0.40, top, z + 0.30), swatch="interior")
    p.box((-0.555, top, z - 0.15), (-0.405, top + 0.01, z + 0.29), swatch="panel")
    p.box((0.40, FLOOR_H, z - 0.12), (0.56, top - 0.03, z + 0.32), swatch="interior")
    p.box((0.405, top - 0.03, z - 0.11), (0.555, top - 0.02, z + 0.31), swatch="panel")
    for s in (1, -1):
        a, b = (0.50, 0.555) if s > 0 else (-0.555, -0.50)
        p.box((a, top + 0.22, z - 0.02), (b, top + 0.40, z + 0.34), swatch="panel")


def sidestick(Mesh, d, y):
    """(pivot, mesh) of the cyclic sidestick, moved by the addon."""
    p = Part(Mesh, "stick")
    hand = (-HAND_W - 0.05, y + HAND_UP, d - HAND_FWD)
    base_h = hand[1] - 0.21
    p.prism((hand[0], base_h, hand[2]), (hand[0], base_h + 0.05, hand[2]), 0.045, n=6, r_b=0.02, swatch="rubber")
    top = (hand[0], hand[1] + 0.03, hand[2] - 0.03)
    p.prism((hand[0], base_h + 0.04, hand[2]), top, 0.024, n=6)
    p.box((hand[0] - 0.02, top[1] - 0.01, top[2] - 0.025), (hand[0] + 0.02, top[1] + 0.03, top[2] + 0.02))
    p.box((hand[0] - 0.006, top[1] - 0.03, top[2] - 0.04), (hand[0] + 0.006, top[1], top[2] - 0.02), swatch="navRed")   # trigger
    return (hand[0], base_h, hand[2]), p.m


def collective(Mesh, d, y):
    """(pivot, mesh) of the collective lever, moved by the addon."""
    p = Part(Mesh, "stick")
    hand = (HAND_W + 0.03, y + HAND_UP, d - HAND_FWD)
    pivot = (0.46, hand[1] - 0.22, hand[2] + 0.26)
    head = (hand[0], hand[1] - 0.02, hand[2])
    p.prism(pivot, head, 0.018, n=6, swatch="metal")
    p.prism(add(head, (0, 0, 0.03)), add(head, (0, 0, -0.10)), 0.03, n=6)                      # grip
    p.box((head[0] - 0.035, head[1] - 0.005, head[2] - 0.14), (head[0] + 0.035, head[1] + 0.045, head[2] - 0.08))
    return pivot, p.m


def pedal(Mesh, d, y, side):
    """(pivot, mesh) of one pedal, moved by the addon."""
    p = Part(Mesh, "metal")
    foot = (0.0, y + 0.63, d - 0.74)
    x = side * 0.30
    p.plate([(x - 0.05, foot[1] - 0.12, foot[2]), (x + 0.05, foot[1] - 0.12, foot[2]),
             (x + 0.05, foot[1] + 0.10, foot[2] - 0.06), (x - 0.05, foot[1] + 0.10, foot[2] - 0.06)],
            (0, 0.26, -0.97), 0.02)
    p.box((x - 0.012, FLOOR_H, foot[2] - 0.05), (x + 0.012, foot[1] - 0.10, foot[2] - 0.02))
    return (x, FLOOR_H, foot[2] - 0.035), p.m


class PanelPlane:
    """An instrument panel face from a bottom edge (d, h) to a top edge (d, h), leaning aft."""

    def __init__(self, bottom, top, half_w):
        self.b, self.t, self.half_w = bottom, top, half_w
        self.len = math.hypot(top[0] - bottom[0], top[1] - bottom[1])
        self.up = ((top[1] - bottom[1]) / self.len, (top[0] - bottom[0]) / self.len)    # (dh, dd) unit
        self.normal = (0.0, -self.up[1], self.up[0])                                    # x, h, d: faces aft/up
        self.tilt = math.degrees(math.atan2(top[0] - bottom[0], top[1] - bottom[1]))

    def at(self, x, v, out=0.0):
        """Point on the face: x lateral, v metres up the face from the bottom edge, out along the normal."""
        h = self.b[1] + self.up[0] * v
        d = self.b[0] + self.up[1] * v
        # normal in (x, h, d): (0, -dd, dh)
        return (x, h - self.up[1] * out, d + self.up[0] * out)


def cube(centre, size, rx=0.0, swatch="panel"):
    """Bedrock cube (geo px) centred at a metric point, optionally rotated about x (geo rx)."""
    c = to_px(centre)
    s = [round(size[0] * PX, 4), round(size[1] * PX, 4), round(size[2] * PX, 4)]
    u, v = SWATCH[swatch]
    face = {"uv": [round(u * 512 - 0.5, 3), round(v * 512 - 0.5, 3)], "uv_size": [1, 1]}
    out = {"origin": [round(c[0] - s[0] / 2, 4), round(c[1] - s[1] / 2, 4), round(c[2] - s[2] / 2, 4)], "size": s,
           "uv": {k: dict(face) for k in ("north", "south", "east", "west", "up", "down")}}
    if rx:
        out["pivot"] = c
        out["rotation"] = [round(rx, 3), 0, 0]
    return out


def panel_cubes(pp, screens):
    """MFD bezels and screens as cubes on the panel face .
    screens: list of (x, v, width, height)."""
    rx = -pp.tilt                      # geo +rx leans the top toward the nose; panels lean aft
    cubes = []
    for x, v, w, h in screens:
        cubes.append(cube(pp.at(x, v, 0.012), (w + 0.03, h + 0.03, 0.024), rx, "panel"))
        cubes.append(cube(pp.at(x, v, 0.026), (w, h, 0.006), rx, "screen"))
    return cubes


def panel_body(p, pp, depth, box_floor=None):
    """Panel slab (or the whole console box when box_floor is given) behind the face."""
    hw = pp.half_w
    b0, t0 = pp.at(0, 0), pp.at(0, pp.len)
    back = (0.0, -pp.up[0], -pp.up[1])
    nrm = (0.0, -pp.up[1], pp.up[0])
    # face quad and a slab `depth` deep behind it (toward the nose)
    face = [(-hw, b0[1], b0[2]), (hw, b0[1], b0[2]), (hw, t0[1], t0[2]), (-hw, t0[1], t0[2])]
    back_q = [(q[0], q[1] - nrm[1] * depth, q[2] - nrm[2] * depth) for q in face]
    p.hexa(face + back_q, swatch="panel")
    if box_floor is not None:
        lo = min(q[1] for q in back_q)
        p.box((-hw, lo, box_floor), (hw, t0[1], b0[2]), swatch="interior")


PILOT_PANEL = PanelPlane(bottom=(1.50, 1.35), top=(1.58, 1.83), half_w=0.45)
GUNNER_PANEL = PanelPlane(bottom=(2.80, 1.55), top=(2.90, 2.02), half_w=0.45)
# As on the real aircraft: two large MFDs side by side, a small multi-purpose display below and
# outboard of each; plus a strip of warning lights under the glareshield. (x, v, width, height);
# the addon draws the live pages on them (CockpitDisplays.java has the same table).
DISPLAYS = [(0.118, 0.265, 0.20, 0.22), (-0.118, 0.265, 0.20, 0.22),
            (0.340, 0.170, 0.13, 0.13), (-0.340, 0.170, 0.13, 0.13), (0.0, 0.442, 0.62, 0.034)]


def build_cockpit(Mesh, shoulder_at):
    p = Part(Mesh, "interior")
    for d, y in (PILOT, GUNNER):
        seat(p, d, y)
        console(p, d, y)
    # pilot panel hangs below the windscreen deck, with a glareshield lip and a compass on it
    panel_body(p, PILOT_PANEL, 0.05)
    top = PILOT_PANEL.at(0, PILOT_PANEL.len)
    p.box((-0.39, top[1], top[2] - 0.05), (0.39, top[1] + 0.02, top[2] + 0.07), swatch="rubber")
    p.box((-0.035, top[1] + 0.02, top[2] - 0.01), (0.035, top[1] + 0.07, top[2] + 0.05), swatch="stick")
    # gunner panel is the aft face of a console box behind the pilot's seat
    panel_body(p, GUNNER_PANEL, 0.05, box_floor=2.60)
    top = GUNNER_PANEL.at(0, GUNNER_PANEL.len)
    p.box((-0.47, top[1], 2.58), (0.47, top[1] + 0.02, top[2] + 0.07), swatch="rubber")
    return p.m


def build_screens():
    return panel_cubes(PILOT_PANEL, DISPLAYS) + panel_cubes(GUNNER_PANEL, DISPLAYS)


# ── External lights (cubes, so the emissive texture makes them glow) ──────────
def nav_light_cubes():
    """Position lights on the fuselage shoulders aft of the canopy (red left, green right),
    a white tail light on the trailing edge of the fan shroud. Positions are approximate."""
    return [
        cube((0.655, 1.97, 4.78), (0.03, 0.05, 0.12), 0, "navRed"),
        cube((-0.655, 1.97, 4.78), (0.03, 0.05, 0.12), 0, "navGreen"),
        cube((0.0, 1.30, 13.00), (0.05, 0.05, 0.05), 0, "navWhite"),
    ]


def beacon_base_cubes():
    return [cube((0.0, 3.43, 12.62), (0.10, 0.03, 0.14), 0, "frame")]


def beacon_cubes():
    """Red anti-collision beacon lens on top of the T-tail. Its bone name ends in "Strobe", so
    the addon only lets the emissive texture light it during flashes."""
    return [cube((0.0, 3.47, 12.62), (0.07, 0.06, 0.10), 0, "navRed")]
