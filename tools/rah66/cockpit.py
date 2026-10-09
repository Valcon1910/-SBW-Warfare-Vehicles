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

# Transverse frame lines, as the station d where they cross the sill, mid and roof lines.
# From the side three-view and photos: the pilot's side window runs from the A-pillar back
# to a divider that leans aft at the top; the gunner's window ends at a near-vertical frame.
FRONT = {"sill": 1.18, "mid": 1.18, "roof": 1.18}       # canopy base on the nose deck
WS_TOP = {"sill": 2.20, "mid": 2.20, "roof": 2.20}      # windscreen top arch
DIVIDER = {"sill": 2.66, "mid": 2.74, "roof": 2.80}     # between the crew stations
REAR = {"sill": 4.30, "mid": 4.30, "roof": 4.30}        # aft end of the gunner's glazing
END = 4.62

FRAME_W = 0.05          # frame bar width (on the canopy surface)
FRAME_T = 0.035         # frame bar depth (out of the surface)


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


def line_run(line, d0, d1, side):
    """Points along a canopy line from d0 to d1, including the loft stations in between."""
    ds = [d0] + [r[0] for r in CANOPY if min(d0, d1) < r[0] < max(d0, d1)] + [d1]
    if d1 < d0:
        ds = [d0] + sorted([r[0] for r in CANOPY if d1 < r[0] < d0], reverse=True) + [d1]
    return [cpt(line, d, side) for d in ds]


def interior(d):
    """A point inside the canopy at station d (for orienting faces and bars outward)."""
    return (0.0, 1.95, d)


def facet(kind, side, b0, b1):
    """Polygon of one canopy facet between transverse lines b0 and b1.
    kind: 'L' lower side (sill->mid), 'U' upper side (mid->roof), 'C' roof (both roof edges)."""
    if kind == "L":
        return line_run("sill", b0["sill"], b1["sill"], side) + line_run("mid", b1["mid"], b0["mid"], side)
    if kind == "U":
        return line_run("mid", b0["mid"], b1["mid"], side) + line_run("roof", b1["roof"], b0["roof"], side)
    return line_run("roof", b0["roof"], b1["roof"], 1) + line_run("roof", b1["roof"], b0["roof"], -1)


def newell(pts):
    nx = ny = nz = 0.0
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return norm((nx, ny, nz))


def outward(pts):
    n = newell(pts)
    c = mul(sum_pts(pts), 1.0 / len(pts))
    if sum(n[k] * (c[k] - interior(c[2])[k]) for k in range(3)) < 0:
        n = mul(n, -1)
    return n


def sum_pts(pts):
    s = (0.0, 0.0, 0.0)
    for p in pts:
        s = add(s, p)
    return s


def bar(p, a, b, out, toward=None, w=FRAME_W, t=FRAME_T, swatch="frame"):
    """Rectangular frame bar along a->b lying on the surface with normal ``out``.
    With ``toward`` (a point on the panel side) the bar is shifted onto that panel so the
    frames of a hood and of the fixed canopy sit side by side instead of overlapping."""
    e = norm(sub(b, a))
    n = norm(sub(out, mul(e, sum(out[k] * e[k] for k in range(3)))))
    s = norm(cross(n, e))
    off = 0.0
    if toward is not None:
        mid = lerp(a, b, 0.5)
        if sum(s[k] * (toward[k] - mid[k]) for k in range(3)) < 0:
            s = mul(s, -1)
        off = w / 2
    a = sub(a, mul(e, w / 2))
    b = add(b, mul(e, w / 2))
    lo0 = add(add(a, mul(s, off - w / 2)), mul(n, -0.3 * t))
    lo1 = add(add(b, mul(s, off - w / 2)), mul(n, -0.3 * t))
    lo2 = add(add(b, mul(s, off + w / 2)), mul(n, -0.3 * t))
    lo3 = add(add(a, mul(s, off + w / 2)), mul(n, -0.3 * t))
    hi = [add(q, mul(n, t)) for q in (lo0, lo1, lo2, lo3)]
    p.hexa([lo0, lo1, lo2, lo3] + hi, swatch=swatch)


def frame_polyline(p, pts, outs, toward=None, **kw):
    for i in range(len(pts) - 1):
        bar(p, pts[i], pts[i + 1], outs[i], toward=toward, **kw)


def facet_normal(kind, side, b0, b1):
    return outward(facet(kind, side, b0, b1))


def edge_frames(p, b, which, toward_d, sides=(1, -1), with_sill=True):
    """Transverse frame along boundary b (sill->mid->roof->roof->mid->sill), shifted toward toward_d.
    ``which`` limits it to 'L' (sill->mid), 'UC' (mid->roof->other roof) or 'all'."""
    tw = lambda q: (q[0] * 0.9, q[1], toward_d)          # noqa: E731
    nL = lambda s: outward([cpt("sill", b["sill"], s), cpt("mid", b["mid"], s), cpt("mid", b["mid"] + 0.3, s), cpt("sill", b["sill"] + 0.3, s)])  # noqa: E731,E501
    nU = lambda s: outward([cpt("mid", b["mid"], s), cpt("roof", b["roof"], s), cpt("roof", b["roof"] + 0.3, s), cpt("mid", b["mid"] + 0.3, s)])  # noqa: E731,E501
    for s in sides:
        if which in ("L", "all") and with_sill:
            a, c = cpt("sill", b["sill"], s), cpt("mid", b["mid"], s)
            bar(p, a, c, nL(s), toward=tw(lerp(a, c, 0.5)))
        if which in ("UC", "all"):
            a, c = cpt("mid", b["mid"], s), cpt("roof", b["roof"], s)
            bar(p, a, c, nU(s), toward=tw(lerp(a, c, 0.5)))
    if which in ("UC", "all"):
        a, c = cpt("roof", b["roof"], 1), cpt("roof", b["roof"], -1)
        bar(p, a, c, (0, 1, 0), toward=tw(lerp(a, c, 0.5)))


def run_frames(p, line, d0, d1, side, normal_fn, toward_fn=None):
    pts = line_run(line, d0, d1, side)
    for a, c in zip(pts, pts[1:]):
        m = lerp(a, c, 0.5)
        bar(p, a, c, normal_fn(m), toward=toward_fn(m) if toward_fn else None)


def surf_normal(kind, side):
    """Outward normal of the facet type near a point (sampled from the facet around it)."""
    def fn(m):
        d = m[2]
        d0, d1 = max(CANOPY[0][0], d - 0.2), min(CANOPY[-1][0], d + 0.2)
        b0 = {"sill": d0, "mid": d0, "roof": d0}
        b1 = {"sill": d1, "mid": d1, "roof": d1}
        return facet_normal(kind, side, b0, b1)
    return fn


def avg_normal(f1, f2):
    return lambda m: norm(add(f1(m), f2(m)))  # noqa: E731


# ── Canopy pieces ─────────────────────────────────────────────────────────────
def glass_part(Mesh, pieces):
    p = Part(Mesh, "glass")
    for kind, side, b0, b1 in pieces:
        pts = facet(kind, side, b0, b1)
        p.face(pts, out=outward(pts))
    return p.m


def windscreen_glass(Mesh):
    return glass_part(Mesh, [("U", 1, FRONT, WS_TOP), ("U", -1, FRONT, WS_TOP), ("C", 1, FRONT, WS_TOP)])


def hood_glass(Mesh, front, rear, lower_front=None):
    lf = lower_front or front
    return glass_part(Mesh, [("L", 1, lf, rear), ("L", -1, lf, rear), ("U", 1, front, rear),
                             ("U", -1, front, rear), ("C", 1, front, rear)])


def windscreen_frame(Mesh):
    """Fixed windscreen frame: base, A-pillars, facet edges and the top arch."""
    p = Part(Mesh, "frame")
    up = lambda s: surf_normal("U", s)                             # noqa: E731
    for s in (1, -1):
        # A-pillar on the mid line, carried by the windscreen (sits on the upper facet)
        run_frames(p, "mid", FRONT["mid"], WS_TOP["mid"], s, up(s),
                   toward_fn=lambda m, s=s: cpt("roof", m[2], s))
        # windscreen facet edge (roof line), centred
        run_frames(p, "roof", FRONT["roof"], WS_TOP["roof"], s, avg_normal(up(s), lambda m: (0, 1, 0)))
    # base on the nose deck and top arch
    edge_frames(p, FRONT, "UC", FRONT["roof"] + 0.5)
    edge_frames(p, WS_TOP, "UC", WS_TOP["roof"] - 0.5)
    return p.m


def hood_frame(Mesh, front, rear, lower_front=None):
    """Complete border frame of an opening hood plus its facet edges."""
    p = Part(Mesh, "frame")
    lf = lower_front or front
    mid_d = (front["roof"] + rear["roof"]) / 2
    for s in (1, -1):
        low = surf_normal("L", s)
        upn = surf_normal("U", s)
        # sill rail
        run_frames(p, "sill", lf["sill"], rear["sill"], s, low, toward_fn=lambda m, s=s: cpt("mid", m[2], s))
        # mid line: inside the hood it is a facet edge; ahead of `front` it is the A-pillar
        if lf is not front:
            run_frames(p, "mid", lf["mid"], front["mid"], s, low, toward_fn=lambda m, s=s: cpt("sill", m[2], s))
            run_frames(p, "mid", front["mid"], rear["mid"], s, avg_normal(low, upn))
        else:
            run_frames(p, "mid", front["mid"], rear["mid"], s, avg_normal(low, upn))
        run_frames(p, "roof", front["roof"], rear["roof"], s, avg_normal(upn, lambda m: (0, 1, 0)))
    if lf is not front:
        edge_frames(p, lf, "L", lf["sill"] + 0.5)
        edge_frames(p, front, "UC", front["roof"] + 0.5)
    else:
        edge_frames(p, front, "all", mid_d)
    edge_frames(p, rear, "all", mid_d)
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


def hinge(rear_bound, front_sill_d, side=-1):
    """Hood hinge on the right sill (geo -x): front and rear points."""
    return cpt("sill", front_sill_d, side), cpt("sill", rear_bound["sill"], side)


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


def sidestick(p, d, y):
    hand = (-HAND_W - 0.05, y + HAND_UP, d - HAND_FWD)
    base_h = hand[1] - 0.22
    p.box((-0.56, FLOOR_H, hand[2] - 0.16), (-0.40, base_h, hand[2] + 0.30), swatch="interior")  # right console
    p.box((-0.555, base_h, hand[2] - 0.15), (-0.405, base_h + 0.01, hand[2] + 0.29), swatch="panel")
    p.prism((hand[0], base_h, hand[2]), (hand[0], base_h + 0.05, hand[2]), 0.045, n=6, r_b=0.02, swatch="rubber")
    grip0 = (hand[0], base_h + 0.04, hand[2])
    grip1 = (hand[0], hand[1] + 0.03, hand[2] - 0.03)
    p.prism(grip0, grip1, 0.024, n=6, swatch="stick")
    p.box((hand[0] - 0.02, grip1[1] - 0.01, grip1[2] - 0.025), (hand[0] + 0.02, grip1[1] + 0.03, grip1[2] + 0.02),
          swatch="stick")


def collective(p, d, y):
    hand = (HAND_W + 0.03, y + HAND_UP, d - HAND_FWD)
    p.box((0.40, FLOOR_H, hand[2] - 0.12), (0.56, hand[1] - 0.25, hand[2] + 0.32), swatch="interior")  # left console
    pivot = (0.46, hand[1] - 0.22, hand[2] + 0.26)
    head = (hand[0], hand[1] - 0.02, hand[2])
    p.prism(pivot, head, 0.018, n=6, swatch="metal")
    p.prism(add(head, (0, 0, 0.03)), add(head, (0, 0, -0.10)), 0.03, n=6, swatch="stick")         # grip
    p.box((head[0] - 0.035, head[1] - 0.005, head[2] - 0.14), (head[0] + 0.035, head[1] + 0.045, head[2] - 0.08),
          swatch="stick")                                                                        # switch box


def pedals(p, d, y):
    foot = (0.0, y + 0.63, d - 0.74)
    for s in (1, -1):
        x = s * 0.30
        p.plate([(x - 0.05, foot[1] - 0.12, foot[2]), (x + 0.05, foot[1] - 0.12, foot[2]),
                 (x + 0.05, foot[1] + 0.10, foot[2] - 0.06), (x - 0.05, foot[1] + 0.10, foot[2] - 0.06)],
                (0, 0.26, -0.97), 0.02, swatch="metal")
        p.box((x - 0.012, FLOOR_H, foot[2] - 0.05), (x + 0.012, foot[1] - 0.10, foot[2] - 0.02), swatch="metal")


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
    """MFD bezels and screens as cubes on the panel face (cubes so the emissive pass can light them).
    screens: list of (x, v, width, height)."""
    rx = -pp.tilt                      # geo +rx leans the top toward the nose; panels lean aft
    cubes = []
    for x, v, w, h in screens:
        cubes.append(cube(pp.at(x, v, 0.012), (w + 0.05, h + 0.05, 0.024), rx, "panel"))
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


PILOT_PANEL = PanelPlane(bottom=(1.62, 1.26), top=(1.71, 1.68), half_w=0.45)
GUNNER_PANEL = PanelPlane(bottom=(2.80, 1.37), top=(2.89, 1.86), half_w=0.45)
# Two large colour MFDs side by side and a smaller display between them (per crew station)
MFDS = [(0.145, 0.22, 0.19, 0.24), (-0.145, 0.22, 0.19, 0.24), (0.0, 0.06, 0.08, 0.07)]


def build_cockpit(Mesh, shoulder_at):
    p = Part(Mesh, "interior")
    for d, y in (PILOT, GUNNER):
        seat(p, d, y)
        sidestick(p, d, y)
        collective(p, d, y)
        pedals(p, d, y)
    # pilot panel hangs below the windscreen deck, with a glareshield lip
    panel_body(p, PILOT_PANEL, 0.05)
    p.box((-0.47, 1.68, 1.64), (0.47, 1.715, 1.78), swatch="panel")
    # gunner panel is the aft face of a console box behind the pilot's seat
    panel_body(p, GUNNER_PANEL, 0.05, box_floor=2.60)
    top = GUNNER_PANEL.at(0, GUNNER_PANEL.len)
    p.box((-0.47, top[1], 2.58), (0.47, top[1] + 0.035, top[2] + 0.07), swatch="panel")
    return p.m


def build_screens():
    return panel_cubes(PILOT_PANEL, MFDS) + panel_cubes(GUNNER_PANEL, MFDS)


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
