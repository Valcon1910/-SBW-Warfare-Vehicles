"""
Parametric parts for the Yamato builder: shapes in the ship frame (metres: d aft of the bow,
h above the waterline, w half-breadth, port positive) written into the shared Mesh builder.
All parts are flat-shaded solids; faces are oriented away from each part's centre.
"""
import math

PX = 16.0 / 1.5
FLOAT_RAISE = 0.3
MID = 262.9 / 2


def P(d, h, w=0.0):
    return [round(w * PX, 4), round((h + FLOAT_RAISE) * PX, 4), round((d - MID) * PX, 4)]


def _dir(frm, to):
    """Direction between two metre points (d, h, w), in model px axes (x, y, z)."""
    return [to[2] - frm[2], to[1] - frm[1], to[0] - frm[0]]


def face_out(m, pts, centre):
    """Adds a polygon (metre points) oriented away from ``centre``."""
    c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
    m.face(*[P(*p) for p in pts], out=_dir(centre, c))


# ── Outlines (convex polygons in the (d, w) plane) ─────────────────────────────
def rrect(dc, wc, hl, hw, r=0.0, n=2):
    """Rounded rectangle centred at (dc, wc): half-length hl along d, half-width hw along w."""
    r = min(r, hl, hw)
    if r <= 1e-6:
        return [(dc - hl, wc - hw), (dc + hl, wc - hw), (dc + hl, wc + hw), (dc - hl, wc + hw)]
    pts = []
    for cd, cw, a0 in ((dc + hl - r, wc - hw + r, -90), (dc + hl - r, wc + hw - r, 0),
                       (dc - hl + r, wc + hw - r, 90), (dc - hl + r, wc - hw + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cd + r * math.cos(a), cw + r * math.sin(a)))
    return pts


def ellipse(dc, wc, a, b, n=12, start=0.0):
    return [(dc + a * math.cos(start + 2 * math.pi * i / n), wc + b * math.sin(start + 2 * math.pi * i / n))
            for i in range(n)]


def octagon(dc, wc, r):
    return ellipse(dc, wc, r, r, 8, math.pi / 8)


def chamfer_rect(d_back, d_front, hw_back, hw_front, wc=0.0, ch=0.0):
    """Gunhouse-like plan: rectangle from d_back to d_front (d_front may be < d_back), half-width
    hw_back at the back, narrowing to hw_front at the front corners (chamfered by ``ch``)."""
    s = 1 if d_front > d_back else -1
    return [(d_back, wc - hw_back), (d_front - s * ch, wc - hw_back), (d_front, wc - hw_front),
            (d_front, wc + hw_front), (d_front - s * ch, wc + hw_back), (d_back, wc + hw_back)]


# ── Solids ────────────────────────────────────────────────────────────────────
def prism(m, bottom, h0, h1, top=None, caps=(False, True), top_h=None):
    """Extrudes a convex outline from h0 to h1; ``top`` (same vertex count) tapers it; ``top_h``
    (per-vertex heights) slopes the roof. No bottom face unless asked (most parts stand on a
    deck or roof, and an unseen face still costs a poly and texture space)."""
    top = top or bottom
    n = len(bottom)
    th = top_h or [h1] * n
    cd = sum(p[0] for p in bottom + top) / (2 * n)
    cw = sum(p[1] for p in bottom + top) / (2 * n)
    centre = (cd, (h0 + h1) / 2, cw)
    for i in range(n):
        j = (i + 1) % n
        q = [(bottom[i][0], h0, bottom[i][1]), (bottom[j][0], h0, bottom[j][1]),
             (top[j][0], th[j], top[j][1]), (top[i][0], th[i], top[i][1])]
        face_out(m, q, centre)
    if caps[0]:
        m.face(*[P(p[0], h0, p[1]) for p in bottom], out=[0, -1, 0])
    if caps[1]:
        roof = [(top[i][0], th[i], top[i][1]) for i in range(n)]
        face_out(m, roof, (cd, min(th) - 1.0, cw))


def box(m, d0, d1, h0, h1, w0, w1):
    prism(m, [(d0, w0), (d1, w0), (d1, w1), (d0, w1)], h0, h1, caps=(True, True))


def cylinder(m, a, b, r, n=8, caps=True):
    """Cylinder (or cone frustum for r=(ra, rb)) between metre points a and b."""
    ax = [b[k] - a[k] for k in range(3)]
    ln = math.sqrt(sum(c * c for c in ax)) or 1.0
    ax = [c / ln for c in ax]
    ref = [0, 1, 0] if abs(ax[1]) < 0.9 else [1, 0, 0]
    u = [ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0]]
    un = math.sqrt(sum(c * c for c in u))
    u = [c / un for c in u]
    v = [ax[1] * u[2] - ax[2] * u[1], ax[2] * u[0] - ax[0] * u[2], ax[0] * u[1] - ax[1] * u[0]]
    ra, rb = (r, r) if not isinstance(r, tuple) else r

    def ring(c, rr):
        return [[c[k] + rr * (math.cos(2 * math.pi * i / n) * u[k] + math.sin(2 * math.pi * i / n) * v[k])
                 for k in range(3)] for i in range(n)]
    A, B = ring(a, ra), ring(b, rb)
    mid = [(a[k] + b[k]) / 2 for k in range(3)]
    for i in range(n):
        j = (i + 1) % n
        q = [A[i], A[j], B[j], B[i]]
        if ra < 1e-6:
            q = [A[i], B[j], B[i]]
        if rb < 1e-6:
            q = [A[i], A[j], B[i]]
        face_out(m, q, mid)
    if caps:
        if ra > 1e-6:
            m.face(*[P(*p) for p in A], out=[-ax[2], -ax[1], -ax[0]])
        if rb > 1e-6:
            m.face(*[P(*p) for p in B], out=[ax[2], ax[1], ax[0]])


def vcyl(m, d, w, h0, h1, r, n=10, r_top=None, caps=True):
    cylinder(m, (d, h0, w), (d, h1, w), (r, r if r_top is None else r_top), n=n, caps=caps)


def tub(m, d, w, h_floor, r, rim_h=1.0, base_h=None, n=12, wall=0.25):
    """Round gun tub: an open-topped ring wall on a floor at h_floor, standing on a column down
    to ``base_h`` (if given)."""
    if base_h is not None and base_h < h_floor - 0.05:
        # column built on exactly the same ring points as the tub, so no slivers open between them
        for i in range(n):
            j = (i + 1) % n
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * j / n
            p0 = (d + r * math.cos(a0), w + r * math.sin(a0))
            p1 = (d + r * math.cos(a1), w + r * math.sin(a1))
            face_out(m, [(p0[0], base_h, p0[1]), (p1[0], base_h, p1[1]), (p1[0], h_floor, p1[1]),
                         (p0[0], h_floor, p0[1])], (d, (base_h + h_floor) / 2, w))
    # floor disc
    m.face(*[P(d + r * math.cos(2 * math.pi * i / n), h_floor, w + r * math.sin(2 * math.pi * i / n))
             for i in range(n)], out=[0, 1, 0])
    if rim_h > 0:
        outer = [(d + r * math.cos(2 * math.pi * i / n), w + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        inner = [(d + (r - wall) * math.cos(2 * math.pi * i / n), w + (r - wall) * math.sin(2 * math.pi * i / n))
                 for i in range(n)]
        h1 = h_floor + rim_h
        for i in range(n):
            j = (i + 1) % n
            face_out(m, [(outer[i][0], h_floor, outer[i][1]), (outer[j][0], h_floor, outer[j][1]),
                         (outer[j][0], h1, outer[j][1]), (outer[i][0], h1, outer[i][1])], (d, h_floor, w))
            cin = ((inner[i][0] + inner[j][0]) / 2, (inner[i][1] + inner[j][1]) / 2)
            face_out(m, [(inner[i][0], h_floor, inner[i][1]), (inner[j][0], h_floor, inner[j][1]),
                         (inner[j][0], h1, inner[j][1]), (inner[i][0], h1, inner[i][1])],
                     (2 * cin[0] - d, h_floor + rim_h / 2, 2 * cin[1] - w))      # faces the tub's centre
            face_out(m, [(outer[i][0], h1, outer[i][1]), (outer[j][0], h1, outer[j][1]),
                         (inner[j][0], h1, inner[j][1]), (inner[i][0], h1, inner[i][1])], (d, h1 - 1, w))


def octagon_shield(m, d, w, h_floor, r, h=1.4, wall=0.2):
    """Octagonal splinter shield wall (25 mm deck mounts), open on the inboard aft side."""
    pts = octagon(d, w, r)
    inner = octagon(d, w, r - wall)
    for i in range(8):
        j = (i + 1) % 8
        for ring, sgn in ((pts, 1), (inner, -1)):
            q = [(ring[i][0], h_floor, ring[i][1]), (ring[j][0], h_floor, ring[j][1]),
                 (ring[j][0], h_floor + h, ring[j][1]), (ring[i][0], h_floor + h, ring[i][1])]
            c = [sum(p[k] for p in q) / 4 for k in range(3)]
            ref = (d, c[1], w) if sgn > 0 else (2 * c[0] - d, c[1], 2 * c[2] - w)
            face_out(m, q, ref)
        face_out(m, [(pts[i][0], h_floor + h, pts[i][1]), (pts[j][0], h_floor + h, pts[j][1]),
                     (inner[j][0], h_floor + h, inner[j][1]), (inner[i][0], h_floor + h, inner[i][1])],
                 (d, h_floor, w))


# ── Frames for oriented parts ─────────────────────────────────────────────────
class Frame:
    """Local frame of a mount: origin (d, h, w), forward unit vector in the (d, w) plane.
    Local coords (x forward, y up, z left) -> ship (d, h, w)."""

    def __init__(self, d, h, w, fd, fw):
        n = math.hypot(fd, fw) or 1.0
        self.o = (d, h, w)
        self.f = (fd / n, fw / n)            # forward
        self.l = (-self.f[1], self.f[0])     # left (90 deg counter-clockwise in (d, w))

    def __call__(self, x, y, z):
        d0, h0, w0 = self.o
        return (d0 + x * self.f[0] + z * self.l[0], h0 + y, w0 + x * self.f[1] + z * self.l[1])

    def box(self, m, x0, x1, y0, y1, z0, z1):
        c = self((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        corners = {(i, j, k): self(x, y, z) for i, x in enumerate((x0, x1)) for j, y in enumerate((y0, y1))
                   for k, z in enumerate((z0, z1))}
        for f4 in (((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
                   ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
                   ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))):
            face_out(m, [corners[x] for x in f4], c)

    def tube(self, m, x0, x1, y, z, r, n=6, caps=True):
        cylinder(m, self(x0, y, z), self(x1, y, z), r, n=n, caps=caps)

    def tube_z(self, m, x, y, z0, z1, r, n=6, caps=True):
        cylinder(m, self(x, y, z0), self(x, y, z1), r, n=n, caps=caps)

    def strut(self, m, a, b, r=0.12, n=4):
        cylinder(m, self(*a), self(*b), r, n=n, caps=False)

    def prism(self, m, outline, y0, y1, top=None, top_y=None, caps=(False, True)):
        """Outline in local (x, z); extruded along local y."""
        bottom = [self(x, 0, z) for x, z in outline]
        tp = [self(x, 0, z) for x, z in (top or outline)]
        prism(m, [(p[0], p[2]) for p in bottom], self.o[1] + y0, self.o[1] + y1,
              top=[(p[0], p[2]) for p in tp],
              top_h=None if top_y is None else [self.o[1] + t for t in top_y], caps=caps)
