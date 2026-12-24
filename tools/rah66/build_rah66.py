#!/usr/bin/env python3
"""
Generates the RAH-66 Comanche Bedrock model (SBW bedrock vehicle format) from
measured cross-sections, so the faceted stealth shape stays exact and can be
regenerated after tweaks.

Units: 1 block = 1 m = 16 model px (real size).
Model axes (Bedrock / SBW convention): +Y up, nose toward -Z, origin on the
ground directly under the main-rotor axis.

Stations come from the dimensioned Boeing-Sikorsky three-view (fuselage
13.064 m, overall 14.295 m, max width 1.94 m, fan 1.37 m, rotor 11.9 m),
measured off the drawing at 52.4 px/m relative to the static ground line, and
cross-checked against the reference photos.

Run:  python3 tools/rah66/build_rah66.py
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import parts as pt  # noqa: E402
import cockpit as ck  # noqa: E402
import uv_atlas as ua  # noqa: E402
import paint as pa  # noqa: E402
import animations as an  # noqa: E402

PX = 16.0                      # model px per metre
ROTOR_STATION = 5.40           # rotor axis, metres behind the nose tip
FUSELAGE_LENGTH = 13.064
HUB_TOP = 3.37                 # overall height (spec)

OUT = os.path.join(os.path.dirname(__file__), '..', '..',
                   'src/main/resources/assets/warfare_vehicles/models/bedrock/vehicle/rah_66.geo.json')

TEX_W = TEX_H = 1024
TEXELS_PER_M = 48            # texture density on painted surfaces (3x Minecraft's block texels)


def P(d, h, w=0.0):
    """Station coords (d m behind nose, h m above ground, w m to the side) -> model px."""
    return [round(w * PX, 4), round(h * PX, 4), round((d - ROTOR_STATION) * PX, 4)]


MAT_BY_UV = {tuple(v): k for k, v in pt.SWATCH.items()}


# ── Mesh builder ──────────────────────────────────────────────────────────────

class Mesh:
    """Collects quads/triangles for one bone's poly_mesh with flat normals."""

    def __init__(self, uv=(0.5, 0.5)):
        self.positions, self.normals, self.uvs, self.polys = [], [], [], []
        self.mats = []                     # material (swatch name) of each poly, for the UV atlas
        self._pos_index = {}
        self.uv = uv

    def _pos(self, p):
        key = tuple(round(c, 4) for c in p)
        if key not in self._pos_index:
            self._pos_index[key] = len(self.positions)
            self.positions.append(list(key))
        return self._pos_index[key]

    @staticmethod
    def _normal(pts):
        # Newell's method: robust for slightly non-planar quads.
        nx = ny = nz = 0.0
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
        n = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        return [round(nx / n, 5), round(ny / n, 5), round(nz / n, 5)]

    def face(self, *pts, flip=False, out=None):
        """
        Adds a polygon. ``out`` is a rough outward direction (or a point inside the solid,
        when given as ``inside=``-style tuple via outward_from); the winding is flipped so the
        flat normal points along it. Minecraft lights faces by these normals, so they must
        face out of the surface.
        """
        pts = list(pts)
        if flip:
            pts.reverse()
        if out is not None:
            n = self._normal(pts)
            if n[0] * out[0] + n[1] * out[1] + n[2] * out[2] < 0:
                pts.reverse()
        # drop consecutive duplicates (degenerate nose/tail tips)
        clean = []
        for p in pts:
            if not clean or any(abs(a - b) > 1e-4 for a, b in zip(p, clean[-1])):
                clean.append(p)
        if len(clean) > 1 and all(abs(a - b) < 1e-4 for a, b in zip(clean[0], clean[-1])):
            clean.pop()
        if len(clean) < 3:
            return
        if len(clean) > 4:
            for i in range(1, len(clean) - 1):
                self.face(clean[0], clean[i], clean[i + 1], out=out)
            return
        n_idx = len(self.normals)
        self.normals.append(self._normal(clean))
        u_idx = len(self.uvs)
        # Bedrock poly_mesh UVs have their origin at the bottom-left (SimpleBedrockModel bakes v = 1 - v)
        self.uvs.append([self.uv[0], round(1.0 - self.uv[1], 6)])
        poly = [[self._pos(p), n_idx, u_idx] for p in clean]
        if len(poly) == 3:
            poly.append(poly[2])          # SBW/Bedrock store triangles as degenerate quads
        self.polys.append(poly)
        self.mats.append(MAT_BY_UV.get(tuple(self.uv), "hull"))

    def face_from(self, inside, *pts):
        """Adds a face oriented away from ``inside`` (a point inside the solid)."""
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        self.face(*pts, out=[c[k] - inside[k] for k in range(3)])

    def mirrored_face(self, *pts, inside=None):
        """Adds a face and its mirror across the centre plane (x -> -x)."""
        mirror = [[-p[0], p[1], p[2]] for p in pts]
        if inside is None:
            self.face(*pts)
            self.face(*mirror, flip=True)
        else:
            self.face_from(inside, *pts)
            self.face_from([-inside[0], inside[1], inside[2]], *mirror)

    def mesh_json(self):
        return self.to_json()

    def to_json(self):
        return {"normalized_uvs": True, "positions": self.positions, "normals": self.normals,
                "uvs": self.uvs, "polys": self.polys}


def loft(mesh, sections, close_front=True, close_back=True, open_top=None, holes=()):
    """
    Lofts a list of half cross-sections (right side, ordered bottom-centre -> top-centre)
    into a closed, mirrored, flat-faceted hull. Each section is a list of [x,y,z] points;
    first point has x=0 (keel centre) and last has x=0 (top centre).
    ``open_top=(first_panel, z0, z1)`` leaves out panels ``first_panel``.. between model
    z0 and z1 (the cockpit opening under the canopy).
    ``holes`` cuts openings (wheel wells, weapon bays) into panels: each is
    ``(panel, d0, d1, t0, t1)`` with d in metres aft of the nose and t the fraction across the
    panel (panel 0 is the flat keel, t from right to left edge; panel i > 0 runs from section
    point i, t = 0, to point i + 1, t = 1, and is cut on both sides).
    """
    def axis(sec):
        ys = [p[1] for p in sec]
        return [0.0, (min(ys) + max(ys)) / 2, sum(p[2] for p in sec) / len(sec)]

    def station(p):
        return p[2] / PX + ROTOR_STATION

    def lerp3(a, b, t):
        return [a[k] + (b[k] - a[k]) * t for k in range(3)]

    def pieces(a0, a1, b0, b1, cut):
        """Splits the panel a0-a1 (station a) / b0-b1 (station b) around the cut rectangles."""
        da, db = station(a0), station(b0)
        rects = [(0.0, 1.0, 0.0, 1.0)]
        for d0, d1, t0, t1 in cut:
            u0, u1 = max(0.0, (d0 - da) / (db - da)), min(1.0, (d1 - da) / (db - da))
            if u1 <= u0:
                continue
            out = []
            for (ru0, ru1, rt0, rt1) in rects:
                if u1 <= ru0 or u0 >= ru1:
                    out.append((ru0, ru1, rt0, rt1))
                    continue
                cu0, cu1 = max(ru0, u0), min(ru1, u1)
                if cu0 > ru0: out.append((ru0, cu0, rt0, rt1))
                if cu1 < ru1: out.append((cu1, ru1, rt0, rt1))
                if t0 > rt0: out.append((cu0, cu1, rt0, min(t0, rt1)))
                if t1 < rt1: out.append((cu0, cu1, max(t1, rt0), rt1))
            rects = out
        for u0, u1, t0, t1 in rects:
            def P(u, t):
                return lerp3(lerp3(a0, a1, t), lerp3(b0, b1, t), u)
            yield P(u0, t0), P(u1, t0), P(u1, t1), P(u0, t1)

    for a, b in zip(sections, sections[1:]):
        ax, bx = axis(a), axis(b)
        inside = [0.0, (ax[1] + bx[1]) / 2, (ax[2] + bx[2]) / 2]
        for i in range(len(a) - 1):
            p0, p1, q1, q0 = a[i], a[i + 1], b[i + 1], b[i]
            if open_top and i >= open_top[0] and open_top[1] - 1e-3 <= p0[2] and q0[2] <= open_top[2] + 1e-3:
                continue
            cut = [h[1:] for h in holes if h[0] == i]
            if i == 0:          # flat keel panel spans both halves
                m1, n1 = [-p1[0], p1[1], p1[2]], [-q1[0], q1[1], q1[2]]
                for quad in pieces(p1, m1, q1, n1, cut):
                    mesh.face_from(inside, *quad)
                continue
            for quad in pieces(p0, p1, q0, q1, cut):
                mesh.mirrored_face(*quad, inside=inside)

    def cap(sec, flip):
        ring = sec[:] + [[-p[0], p[1], p[2]] for p in reversed(sec[1:-1])]
        centre = [0.0, sum(p[1] for p in ring) / len(ring), sum(p[2] for p in ring) / len(ring)]
        for i in range(len(ring)):
            mesh.face(centre, ring[i], ring[(i + 1) % len(ring)], out=[0, 0, -1 if flip else 1])
    if close_front:
        cap(sections[0], True)
    if close_back:
        cap(sections[-1], False)


# ── Fuselage stations ─────────────────────────────────────────────────────────
# Each row: d, (h_keel, w_keel), (h_chine, w_chine), (h_shoulder, w_shoulder), (h_top, w_top)
# h = height above ground (gear down), w = half-width.  The chine is the sharp
# outermost edge that runs nose-to-tail; the faces above it lean inward
# (tumblehome) and the faces below it lean inward to the narrow flat keel.
ATTITUDE = 0.0    # drawing is referenced to the static ground line

FUSELAGE = [
    (0.00, (0.66, 0.08), (0.96, 0.14), (1.14, 0.10), (1.22, 0.05)),   # chisel nose: narrow tip in plan
    (0.35, (0.57, 0.27), (1.03, 0.44), (1.31, 0.36), (1.41, 0.22)),
    (0.70, (0.56, 0.42), (1.09, 0.70), (1.44, 0.53), (1.54, 0.36)),
    (1.18, (0.56, 0.47), (1.15, 0.78), (1.58, 0.55), (1.66, 0.42)),
    (1.50, (0.56, 0.495), (1.181, 0.817), (1.654, 0.562), (1.722, 0.457)),   # interpolated: cockpit opening edge
    (1.90, (0.56, 0.52), (1.22, 0.86), (1.74, 0.58), (1.80, 0.50)),
    (3.00, (0.56, 0.57), (1.28, 0.95), (1.84, 0.62), (1.88, 0.56)),
    (4.20, (0.56, 0.58), (1.30, 0.97), (1.92, 0.64), (1.96, 0.58)),
    (4.55, (0.56, 0.58), (1.31, 0.97), (1.96, 0.64), (2.02, 0.56)),
    (5.40, (0.56, 0.58), (1.32, 0.97), (1.98, 0.64), (2.04, 0.54)),
    (6.30, (0.58, 0.58), (1.33, 0.97), (1.96, 0.62), (2.02, 0.50)),
    (6.90, (0.60, 0.56), (1.33, 0.94), (1.94, 0.58), (1.98, 0.44)),
    (8.20, (0.63, 0.44), (1.32, 0.73), (1.80, 0.44), (1.88, 0.30)),
    (9.40, (0.65, 0.31), (1.30, 0.52), (1.74, 0.34), (1.84, 0.20)),
    (10.15, (0.66, 0.22), (1.29, 0.36), (1.71, 0.27), (1.80, 0.14)),   # shroud leading edge
    (10.60, (0.66, 0.17), (1.28, 0.25), (1.69, 0.21), (1.77, 0.11)),   # tapered into the shroud's thickness
    (10.78, (0.67, 0.14), (1.27, 0.21), (1.66, 0.18), (1.74, 0.09)),   # boom ends just ahead of the fan duct (lip at 10.83)
]


def corr(d, h):
    return h + (d - ROTOR_STATION) * ATTITUDE


def section(row):
    d, keel, chine, shoulder, top = row
    pts = [P(d, corr(d, keel[0]), 0.0), P(d, corr(d, keel[0]), keel[1]),
           P(d, corr(d, chine[0]), chine[1]), P(d, corr(d, shoulder[0]), shoulder[1]),
           P(d, corr(d, top[0]), top[1]), P(d, corr(d, top[0]), 0.0)]
    return pts


COCKPIT_OPENING = (1.50, 4.20)   # fuselage top removed between these stations (under the canopy)


def build_fuselage():
    m = Mesh(uv=pt.SWATCH["hull"])
    z0, z1 = (P(d, 0)[2] for d in COCKPIT_OPENING)
    wells = [(p, *pt.MAIN_DOOR_Z, t0, t1) for p, t0, t1 in MAIN_DOOR_PANELS] \
        + [(p, pt.BAY_Z0, pt.BAY_Z1, t0, t1) for p, t0, t1 in BAY_PANELS] \
        + [(0, *pt.TAIL_WELL_Z, 0.25, 0.75)]
    loft(m, [section(r) for r in FUSELAGE], open_top=(3, z0, z1), holes=wells)
    return m


def keel_at(d):
    """(half width, height) of the flat keel panel at station d."""
    for a, b in zip(FUSELAGE, FUSELAGE[1:]):
        if a[0] <= d <= b[0]:
            t = (d - a[0]) / (b[0] - a[0])
            return a[1][1] + (b[1][1] - a[1][1]) * t, corr(d, a[1][0] + (b[1][0] - a[1][0]) * t)
    raise ValueError(d)


def shoulder_at(d):
    """(half width, height) of the fuselage shoulder line (= canopy sill) at station d."""
    for a, b in zip(FUSELAGE, FUSELAGE[1:]):
        if a[0] <= d <= b[0]:
            t = (d - a[0]) / (b[0] - a[0])
            return a[3][1] + (b[3][1] - a[3][1]) * t, corr(d, a[3][0] + (b[3][0] - a[3][0]) * t)
    raise ValueError(d)


BAY_PANELS = ((1, 0.19, 1.0), (2, 0.0, 0.35))   # bay door: lower side wall + a strip above the chine
MAIN_DOOR_PANELS = ((1, 0.19, 1.0),)


def section_at(d):
    """Half cross-section of the hull (model px) at station d, as the loft interpolates it."""
    for a, b in zip(FUSELAGE, FUSELAGE[1:]):
        if a[0] <= d <= b[0]:
            t = (d - a[0]) / (b[0] - a[0])
            sa, sb = section(a), section(b)
            return [[p[k] + (q[k] - p[k]) * t for k in range(3)] for p, q in zip(sa, sb)]
    raise ValueError(d)


def hull_point(d, panel, t, side=1):
    """Model px point on hull panel ``panel`` (t across it, 0 = lower edge) at station d."""
    sec = section_at(d)
    p = [sec[panel][k] + (sec[panel + 1][k] - sec[panel][k]) * t for k in range(3)]
    return [p[0] * side, p[1], p[2]]


def hull_patch(panels, d0, d1, side):
    """The piece of hull skin cut out by a door: same facets as the hull, so it closes flush."""
    m = Mesh(uv=pt.SWATCH["hull"])
    ds = [d0] + [r[0] for r in FUSELAGE if d0 < r[0] < d1] + [d1]
    for da, db in zip(ds, ds[1:]):
        for panel, t0, t1 in panels:
            quad = [hull_point(da, panel, t0, side), hull_point(db, panel, t0, side),
                    hull_point(db, panel, t1, side), hull_point(da, panel, t1, side)]
            mid = hull_point((da + db) / 2, panel, (t0 + t1) / 2, side)
            m.face(*quad, out=[mid[0], mid[1] - 20.0, 0.0])
    return m


def main_well_rim(side):
    """Corners (metres) of the main gear door's opening in the hull skin, for the well's rim."""
    panel, t0, t1 = MAIN_DOOR_PANELS[0]
    d0, d1 = pt.MAIN_DOOR_Z
    pts = [hull_point(d0, panel, t1, side), hull_point(d1, panel, t1, side),
           hull_point(d1, panel, t0, side), hull_point(d0, panel, t0, side)]
    return [(x / PX, y / PX, z / PX + pt.ROTOR_STATION) for x, y, z in pts]


def door_hinge(panels, d0, d1, side):
    """Metric hinge point on the door's top edge (bone pivot; the hinge axis runs along z)."""
    panel, _, t1 = panels[-1]
    a, b = hull_point(d0, panel, t1, side), hull_point(d1, panel, t1, side)
    return ((a[0] + b[0]) / 2 / PX, (a[1] + b[1]) / 2 / PX, d0)


def merge(*meshes):
    out = Mesh(uv=pt.SWATCH["hull"])
    for m in meshes:
        for poly, mat in zip(m.polys, m.mats):
            out.uv = pt.SWATCH[mat]
            out.face(*[m.positions[v[0]] for v in poly])
    return out


# ── Rotor pylon fairing (static part of the mast; hub/blades are stage 3) ───
def build_pylon():
    m = Mesh(uv=pt.SWATCH["hull"])
    rows = [   # rotor pylon tower rising from the deck behind the canopy
        (4.40, (1.98, 0.30), (2.10, 0.50), (2.15, 0.36)),
        (4.65, (2.00, 0.58), (2.70, 0.48), (2.90, 0.36)),
        (5.00, (2.00, 0.60), (2.80, 0.48), (2.97, 0.40)),
        (5.80, (2.00, 0.60), (2.80, 0.48), (2.97, 0.40)),
        (6.20, (1.98, 0.56), (2.62, 0.42), (2.78, 0.32)),
        (6.90, (1.96, 0.48), (2.12, 0.36), (2.22, 0.24)),
        (7.60, (1.86, 0.34), (1.96, 0.26), (2.01, 0.16)),
        (8.20, (1.84, 0.24), (1.88, 0.18), (1.90, 0.10)),
    ]
    secs = []
    for d, low, mid, top in rows:
        secs.append([P(d, corr(d, low[0]), 0.0), P(d, corr(d, low[0]), low[1]),
                     P(d, corr(d, mid[0]), mid[1]), P(d, corr(d, top[0]), top[1]),
                     P(d, corr(d, top[0]), 0.0)])
    loft(m, secs)
    return m


# ── Fan-in-fin shroud ─────────────────────────────────────────────────────────
# The shroud is a thick faired disc around the fan duct that blends forward into
# the boom and up into the fin. Its side-view outline is given as (angle, radius)
# around the duct centre: angle 0 = straight up, increasing toward the tail.
SHROUD_D = 11.53          # duct centre, metres behind nose
SHROUD_H = 1.35           # duct centre height (photo attitude; corrected below)
SHROUD_RI = 0.70          # duct radius (fan ~1.24 m)
SHROUD_HALF_T = 0.27      # half thickness at the duct lips
SHROUD_OUTLINE = [        # (deg, outer radius m), measured off the three-view
    (0, 1.00), (42, 1.22), (70, 1.36), (90, 1.49), (112, 1.20), (139, 0.96),
    (180, 0.84), (225, 1.10), (255, 1.45), (287, 1.30), (327, 1.12),
]


def shroud_point(angle_deg, r, w):
    a = math.radians(angle_deg)
    d = SHROUD_D + r * math.sin(a)
    h = corr(d, SHROUD_H + r * math.cos(a))
    return P(d, h, w)


def outer_radius(angle_deg):
    pts = SHROUD_OUTLINE + [(360, SHROUD_OUTLINE[0][1])]
    for (a0, r0), (a1, r1) in zip(pts, pts[1:]):
        if a0 <= angle_deg <= a1:
            t = (angle_deg - a0) / (a1 - a0)
            return r0 + (r1 - r0) * t
    return pts[0][1]


def build_shroud():
    m = Mesh(uv=pt.SWATCH["hull"])
    n = 24
    edge_t = SHROUD_HALF_T * 0.72        # chamfered rim: flat sides, faceted edge
    for i in range(n):
        a0, a1 = 360.0 * i / n, 360.0 * (i + 1) / n
        r0, r1 = outer_radius(a0), outer_radius(a1)
        for side in (1, -1):
            # outer rim band
            am = math.radians((a0 + a1) / 2)
            radial = [0.0, math.cos(am), math.sin(am)]
            m.face(shroud_point(a0, r0, side * edge_t), shroud_point(a1, r1, side * edge_t),
                   shroud_point(a1, r1, 0), shroud_point(a0, r0, 0),
                   out=[side * 0.3, radial[1], radial[2]])
            # side face from rim to duct lip
            m.face(shroud_point(a0, SHROUD_RI, side * SHROUD_HALF_T), shroud_point(a1, SHROUD_RI, side * SHROUD_HALF_T),
                   shroud_point(a1, r1, side * edge_t), shroud_point(a0, r0, side * edge_t), out=[side, 0, 0])
        # duct wall, facing the fan axis
        am = math.radians((a0 + a1) / 2)
        m.face(shroud_point(a0, SHROUD_RI, -SHROUD_HALF_T), shroud_point(a1, SHROUD_RI, -SHROUD_HALF_T),
               shroud_point(a1, SHROUD_RI, SHROUD_HALF_T), shroud_point(a0, SHROUD_RI, SHROUD_HALF_T),
               out=[0.0, -math.cos(am), -math.sin(am)])
    return m


# ── Vertical fin and T-tail ───────────────────────────────────────────────────
def slab(m, outline, half_t, centre_w=0.0, bevel=0.6):
    """
    Thin faceted plate: outline is a list of (d, h) points (clockwise in side view).
    Edges are bevelled to a knife edge, giving the angular low-observable look.
    """
    inner = []
    cx = sum(p[0] for p in outline) / len(outline)
    cy = sum(p[1] for p in outline) / len(outline)
    for d, h in outline:
        inner.append((cx + (d - cx) * bevel, cy + (h - cy) * bevel))
    k = len(outline)
    for side in (1, -1):
        w = centre_w + side * half_t
        core = [P(d, h, w) for d, h in inner]
        centre = P(cx, cy, centre_w)
        m.face(*core, out=[side, 0, 0])
        for i in range(k):
            a, b = outline[i], outline[(i + 1) % k]
            ia, ib = inner[i], inner[(i + 1) % k]
            m.face_from(centre, P(a[0], a[1], centre_w), P(b[0], b[1], centre_w),
                        P(ib[0], ib[1], w), P(ia[0], ia[1], w))


def build_fin():
    m = Mesh(uv=pt.SWATCH["hull"])
    # photo-attitude coordinates: leading edge from the boom top to the T-tail
    fin = [(10.34, 1.73), (12.06, 3.36), (13.00, 3.38), (12.35, 2.28), (11.60, 2.02)]
    slab(m, [(d, corr(d, h)) for d, h in fin], 0.10, bevel=0.7)
    return m


def build_t_tail():
    """Horizontal stabiliser on the fin top with canted endplate fins at its tips (photos).
    Every piece is a closed solid with real thickness, so no face is ever seen edge-on."""
    p = pt.Part(Mesh, "hull")
    h = 3.38
    span = 1.40                                   # half span (2.8 m)
    root = (12.10, 13.02, 0.10)                   # leading edge, trailing edge, thickness
    tip = (12.38, 13.06, 0.06)
    for s in (1, -1):
        def stab(w, c, up):
            return (s * w, h + up * c[2] / 2, c[0]), (s * w, h + up * c[2] / 2, c[1])
        r_le_b, r_te_b = stab(0.0, root, -1)
        t_le_b, t_te_b = stab(span, tip, -1)
        r_le_t, r_te_t = stab(0.0, root, 1)
        t_le_t, t_te_t = stab(span, tip, 1)
        p.hexa([r_le_b, t_le_b, t_te_b, r_te_b, r_le_t, t_le_t, t_te_t, r_te_t])
        # endplate: narrow, tall, swept, leaning out 10 degrees
        cant = math.radians(10)
        half_t = 0.035

        def ep(d, up, off):
            w = span + up * math.sin(cant) + off * math.cos(cant)
            return (s * w, h + up * math.cos(cant) - off * math.sin(cant), d)
        lo, hi = -0.38, 0.62
        outline = [(12.36, lo), (12.98, lo), (13.10, hi), (12.56, hi)]
        p.hexa([ep(d, u, -half_t) for d, u in outline] + [ep(d, u, half_t) for d, u in outline])
    return p.m


# ── Canopy hoods ──────────────────────────────────────────────────────────────
def hood_bones(M, name, front, rear, parts, extra_glass=None):
    """A hood that swings up and over to the right about its right sill.

    move_canopy<name>Axis only carries the bind rotation that lines its local z axis up with
    the (sloped) hinge; move_canopy<name> is the bone to animate (z rotation, negative opens)
    and move_canopy<name>Glass holds its glazing. Geometry is stored in the hinge frame."""
    a, b = ck.hinge(front, rear)
    rx, ry = ck.axis_rotation(a, b)
    pivot = pt.to_px(a)
    axis = dict(bone(f"move_canopy{name}Axis", "canopy", pivot=pivot), rotation=[round(rx, 4), round(ry, 4), 0])
    hood = bone(f"move_canopy{name}", axis["name"], pivot=pivot, mesh=ck.hood_mesh(M, parts + ([ck.windscreen] if extra_glass else []), False))
    pane = bone(f"move_canopy{name}Glass", hood["name"], pivot=pivot, mesh=ck.hood_mesh(M, parts, True))
    out = [hood, pane]
    if extra_glass is not None:             # glazing that swings with this hood (the windscreen)
        out.append(bone(extra_glass[0], hood["name"], pivot=pivot, mesh=extra_glass[1]))
    for b in out:
        b["_unrotate"] = (pivot, rx, ry)    # applied after the UV atlas (which works in model space)
    return [axis] + out


def control_bones(M):
    """Sidestick, collective and pedals of both stations; RAH66Renderer moves them."""
    out = []
    for name, (d, y) in (("Pilot", ck.PILOT), ("Gunner", ck.GUNNER)):
        for part, (pivot, mesh) in (("stick", ck.sidestick(M, d, y)), ("collective", ck.collective(M, d, y)),
                                    ("pedalL", ck.pedal(M, d, y, 1)), ("pedalR", ck.pedal(M, d, y, -1))):
            out.append(bone(f"move_{part}{name}", "cockpit", pivot=pt.to_px(pivot), mesh=mesh))
    return out


# ── Assemble ──────────────────────────────────────────────────────────────────
def bone(name, parent=None, pivot=(0, 0, 0), mesh=None, cubes=None):
    b = {"name": name, "pivot": list(pivot)}
    if parent:
        b["parent"] = parent
    if mesh:
        b["_mesh"] = mesh
    if cubes:
        b["cubes"] = cubes
    return b


def build():
    M = Mesh
    px = pt.to_px
    for side in (1, -1):
        pt.BAY_PIVOT[side] = door_hinge(BAY_PANELS, pt.BAY_Z0, pt.BAY_Z1, side)
        pt.MAIN_DOOR_PIVOT[side] = door_hinge(MAIN_DOOR_PANELS, *pt.MAIN_DOOR_Z, side)
    bay_door = {side: merge(hull_patch(BAY_PANELS, pt.BAY_Z0, pt.BAY_Z1, side), pt.build_bay_rails(M, side))
                for side in (1, -1)}
    bones = [
        bone("root"),
        bone("body", "root"),
        bone("body_fuselage", "body", mesh=build_fuselage()),
        bone("body_pylon", "body", mesh=build_pylon()),
        bone("body_shroud", "body", pivot=P(SHROUD_D, corr(SHROUD_D, SHROUD_H)), mesh=build_shroud()),
        bone("body_fin", "body", mesh=build_fin()),
        bone("body_t_tail", "body", mesh=build_t_tail()),
        bone("body_fanStators", "body", mesh=pt.build_fan_stators(M)),
        bone("body_gunFairing", "body", mesh=pt.build_gun_fairing(M)),
        bone("body_bayWellL", "body", mesh=pt.build_bay_well(M, 1)),
        bone("body_bayWellR", "body", mesh=pt.build_bay_well(M, -1)),
        bone("body_gearWellL", "body", mesh=pt.build_main_gear_well(M, 1, main_well_rim(1))),
        bone("body_gearWellR", "body", mesh=pt.build_main_gear_well(M, -1, main_well_rim(-1))),
        bone("body_gearWellT", "body", mesh=pt.build_tail_gear_well(M, keel_at)),
        # Cockpit (stage 4): tub, seats, controls, panels; MFD screens are cubes for the emissive pass
        bone("cockpit", "root", mesh=ck.build_tub(M, shoulder_at)),
        bone("cockpit_crew", "cockpit", mesh=ck.build_cockpit(M, shoulder_at)),
        bone("cockpit_screens", "cockpit", cubes=ck.build_screens()),
    ] + control_bones(M) + [

        # Canopy: aft fairing; one hood per crew station (the pilot's includes the windscreen), hinged on the
        # right sill. Bones ending in "Glass" are drawn in the addon's late translucent pass.
        bone("canopy", "root"),
        bone("canopy_fairing", "canopy", mesh=ck.build_rear_fairing(M, loft)),
    ] + hood_bones(M, "Front", ck.FRONT, ck.DIVIDER, [ck.front_hood],
                   # the windscreen glazing sits in the pilot's hood frame and swings open with it
                   # (a glass bone: drawn in the late pass)
                   extra_glass=("move_windscreenGlass", ck.hood_mesh(M, [ck.windscreen], True))) \
      + hood_bones(M, "Rear", ck.DIVIDER, ck.REAR, [ck.rear_hood]) + [

        # Main rotor: mast tilted 5 deg forward; move_propeller spins about its local Y
        dict(bone("propellerBase", "root", pivot=px(pt.rotor_base_pivot()), mesh=pt.build_mast(M)),
             rotation=[pt.MAST_TILT, 0, 0]),   # geo +rx = runtime Rx(-rx): top leans toward the nose
        bone("move_propeller", "propellerBase", pivot=px((0, pt.HUB_BOTTOM_H, pt.ROTOR_STATION)), mesh=pt.build_hub(M)),
        bone("move_blades", "move_propeller", pivot=px((0, pt.HUB_BOTTOM_H, pt.ROTOR_STATION)), mesh=pt.build_blades(M)),
        bone("move_mastRadar", "propellerBase", pivot=px((0, pt.HUB_TOP_H, pt.ROTOR_STATION)), mesh=pt.build_mast_radar(M)),

        # Fan-in-fin: spins about the lateral (x) axis
        bone("move_tailPropeller", "root", pivot=px(pt.fan_centre()), mesh=pt.build_fan(M)),

        # Nose FLIR (aimed via BoundBonesYaw/Pitch of the gunner's weapons)
        bone("move_flirYaw", "root", pivot=px(pt.FLIR_C)),
        bone("move_flirPitch", "move_flirYaw", pivot=px(pt.FLIR_C), mesh=pt.build_flir(M)),

        # XM301: stow hinge -> turret (SBW yaw) -> barrel (SBW pitch) -> spinning cluster + muzzle locator
        bone("move_gunStow", "root", pivot=px(pt.turret_pivot())),
        bone("turret", "move_gunStow", pivot=px(pt.turret_pivot()), mesh=pt.build_turret_housing(M)),
        bone("barrel", "turret", pivot=px(pt.barrel_pivot()), mesh=pt.build_gun(M)),
        bone("move_gunBarrels", "barrel", pivot=px(pt.barrel_pivot()), mesh=pt.build_gun_barrels(M)),
        bone("flare", "barrel", pivot=px((0, pt.TRUNNION_H, pt.MUZZLE_Z))),

        # IRAMS bays: doors (lower wall + strip above the chine) hinge on their top edge; missiles ride on the inside of each door
        bone("move_bayDoorL", "root", pivot=px(pt.BAY_PIVOT[1]), mesh=bay_door[1]),
        bone("move_bayDoorR", "root", pivot=px(pt.BAY_PIVOT[-1]), mesh=bay_door[-1]),
    ] + [
        bone(f"move_hellfire{i}", "move_bayDoorL" if side > 0 else "move_bayDoorR",
             pivot=px(pt.BAY_PIVOT[side]), mesh=pt.build_bay_missile(M, side, slot))
        for i, (side, slot) in enumerate(pt.HELLFIRE_ORDER)
    ] + [

        # EFAMS stub wings (optional fit)
        bone("move_efams", "root"),
        bone("move_efamsL", "move_efams", mesh=pt.build_efams(M, 1)),
        bone("move_efamsR", "move_efams", mesh=pt.build_efams(M, -1)),
    ] + [
        bone(f"move_stinger{i}", "move_efamsL" if side > 0 else "move_efamsR", mesh=pt.build_stinger(M, side, row, col))
        for i, (side, row, col) in enumerate(pt.STINGER_ORDER)
    ] + [

        # Landing gear (pivots at the trunnions) and well doors
        bone("move_gearMainL", "root", pivot=px(pt.MAIN_PIVOT), mesh=pt.build_main_gear(M, 1)),
        bone("move_gearMainR", "root", pivot=px(pt.mirror(pt.MAIN_PIVOT)), mesh=pt.build_main_gear(M, -1)),
        bone("move_gearTail", "root", pivot=px(pt.TAIL_PIVOT), mesh=pt.build_tail_gear(M)),
        # bind pose = gear down, so the well doors rest open
        dict(bone("move_gearDoorL", "root", pivot=px(pt.MAIN_DOOR_PIVOT[1]), mesh=hull_patch(MAIN_DOOR_PANELS, *pt.MAIN_DOOR_Z, 1)),
             rotation=[0, 0, pt.GEAR_DOOR_OPEN_GEO_RZ_LEFT]),
        dict(bone("move_gearDoorR", "root", pivot=px(pt.MAIN_DOOR_PIVOT[-1]), mesh=hull_patch(MAIN_DOOR_PANELS, *pt.MAIN_DOOR_Z, -1)),
             rotation=[0, 0, -pt.GEAR_DOOR_OPEN_GEO_RZ_LEFT]),
        dict(bone("move_gearDoorTL", "root", pivot=px(pt.tail_door_hinge(1, keel_at)),
                  mesh=pt.build_tail_gear_door(M, 1, keel_at)), rotation=[0, 0, pt.TAIL_DOOR_OPEN_GEO_RZ_LEFT]),
        dict(bone("move_gearDoorTR", "root", pivot=px(pt.tail_door_hinge(-1, keel_at)),
                  mesh=pt.build_tail_gear_door(M, -1, keel_at)), rotation=[0, 0, -pt.TAIL_DOOR_OPEN_GEO_RZ_LEFT]),

        # External lights (cubes: lit by the emissive texture); the beacon has its own bone to blink
        bone("navLights", "root", cubes=ck.nav_light_cubes() + ck.beacon_base_cubes()),
        bone("move_beaconStrobe", "root", cubes=ck.beacon_cubes()),
    ]

    # Texture: UV atlas over every mesh and cube, then paint from the 3D positions
    atlas = ua.Atlas(TEX_W, TEX_H, density=TEXELS_PER_M, painted=ua.PAINTED | {"rotor"},
                     fine={"panel": 2, "interior": 1.5, "seat": 1.5})
    for b in bones:
        if "_mesh" in b:
            atlas.add_mesh(b["name"], b["_mesh"])
        for c in b.get("cubes", []):
            atlas.add_cube(b["name"], c)
    atlas.pack()
    tex_dir = os.path.join(os.path.dirname(OUT), '..', '..', '..', 'textures', 'bedrock', 'vehicle')
    pa.paint(atlas, os.path.join(tex_dir, 'rah_66.png'), os.path.join(tex_dir, 'rah_66_e.png'))
    print(f"atlas: {len(atlas.charts)} charts, {atlas.fill:.0%} of {TEX_W}x{TEX_H} used")
    for b in bones:
        mesh = b.pop("_mesh", None)
        unrot = b.pop("_unrotate", None)
        if mesh:
            b["poly_mesh"] = mesh.to_json()
            if unrot:
                ck.unrotate_mesh(b["poly_mesh"], *unrot)

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.rah_66",
                "texture_width": TEX_W,
                "texture_height": TEX_H,
                "visible_bounds_width": 16,
                "visible_bounds_height": 6,
                "visible_bounds_offset": [0, 1.5, 0],
            },
            "bones": bones,
        }],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    polys = sum(len(b.get("poly_mesh", {}).get("polys", [])) for b in bones)
    print(f"wrote {os.path.relpath(OUT)}: {len(bones)} bones, {polys} polys")

    anim_path = os.path.join(os.path.dirname(OUT), '..', '..', '..', 'animations', 'bedrock', 'vehicle',
                             'rah_66.animation.json')
    an.write(os.path.normpath(anim_path))
    print(f"wrote {os.path.relpath(os.path.normpath(anim_path))}")

    # Blockbench project (Generic Model format: the only Blockbench format with meshes).
    # Edit it in Blockbench and convert back with tools/bbmesh/geo_bbmodel.py to-geo.
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'bbmesh'))
    import geo_bbmodel
    tex = os.path.join(os.path.dirname(OUT), '..', '..', '..', 'textures', 'bedrock', 'vehicle', 'rah_66.png')
    geo_bbmodel.geo_to_bbmodel(OUT, os.path.normpath(tex), os.path.join(os.path.dirname(__file__), 'rah_66.bbmodel'))


if __name__ == '__main__':
    build()
