#!/usr/bin/env python3
"""
Generates the IJN Yamato (as of 7 April 1945, Operation Ten-Go) Bedrock model for SBW from the
hull lines traced off the 1945 line drawing (yamato_lines.py) and the published dimensions.

Scale 1:1.5 (1 block = 1.5 m), the same as the Zumwalt. Real ship: 262.9 m overall,
beam 38.9 m, draft 10.4 m.
Model axes (Bedrock / SBW convention): +Y up, bow toward -Z, origin at mid-length on the
centreline, FLOAT_RAISE below the waterline (where SBW's ship physics floats the entity).
Ship frame (metres): d = distance aft of the bow's deck tip, h = height above the
waterline, w = half-breadth (port positive).

Run:  python3 tools/yamato/build_yamato.py          (writes the mod assets)
      OUT_NAME=x.geo.json python3 tools/yamato/build_yamato.py   (preview into tools/yamato/out)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402  (shared flat-shaded poly_mesh builder)
import yamato_lines as L  # noqa: E402
import yamato_topside as T  # noqa: E402

SCALE = 1.5                    # metres per block
PX = 16.0 / SCALE              # model px per metre
LENGTH = L.LOA
MID = LENGTH / 2

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
OUT_DIR = os.path.join(HERE, 'out')
PREVIEW = "OUT_NAME" in os.environ
OUT = (os.path.join(OUT_DIR, os.environ.get('OUT_NAME', 'yamato.geo.json')) if PREVIEW
       else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle', 'yamato.geo.json'))
TEX_OUT = (os.path.join(OUT_DIR, 'yamato.png') if PREVIEW
           else os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle', 'yamato.png'))
ANIM_OUT = os.path.join(ASSETS, 'animations', 'bedrock', 'vehicle', 'yamato.animation.json')
BBMODEL_OUT = os.path.join(HERE, 'yamato.bbmodel')

# SBW's ship physics floats the entity with its origin ~0.2 blocks below the water surface
# (measured in game for the Zumwalt), so the model sits this much above the origin.
FLOAT_RAISE = 0.2 * SCALE      # metres


def P(d, h, w=0.0):
    """Ship coords (metres) -> model px."""
    return [round(w * PX, 4), round((h + FLOAT_RAISE) * PX, 4), round((d - MID) * PX, 4)]


def lerp(a, b, t):
    return a + (b - a) * t


# ══ Hull ═════════════════════════════════════════════════════════════════════
# The main hull is lofted through stations (cross-sections) from D_JOIN to the stern; the
# bow ahead of D_JOIN (flared clipper stem over a bulbous forefoot) is lofted through
# waterlines so the stem follows the traced contour exactly. Both use the same heights at
# D_JOIN, so they meet without a seam.
D_JOIN = 14.0
UNDER_S = [0.0, 0.02, 0.1, 0.3, 0.6, 1.0]        # coarse below water (rarely seen)
OVER_F = [0.5, 1.0]                              # fractions of the height to the gunwale's start
GUNWALE_N = 3                                   # points around the rounded deck edge
MIN_GUNWALE = 0.8                               # straight side band sampled even without a radius


def station_heights(d):
    """Heights of the station's points, keel to deck edge; the waterline (h = 0) is one of them,
    so the hull splits cleanly into topsides and underwater meshes."""
    hb, hd = L.bottom_h(d), L.deck_h(d)
    under = [hb * (1 - s) for s in UNDER_S]
    rg = max(MIN_GUNWALE, min(L.gunwale_r(d), 0.95 * hd))
    g0 = hd - rg
    over = [g0 * f for f in OVER_F]
    arc = [g0 + rg * math.sin(math.pi / 2 * k / (GUNWALE_N - 1)) for k in range(1, GUNWALE_N)]
    return under + over + arc


def bow_taper(d, h):
    """Closes the waterlines ahead of D_JOIN onto the stem: a round nose on the bulb, a sharp
    stem above it."""
    s = d - L.stem_d(h)
    if s <= 0:
        return 0.0
    if h < -3.5:                              # bulb: elliptic nose
        lb = 2.6
        t = min(1.0, s / lb)
        return math.sqrt(1 - (1 - t) ** 2)
    le = 1.2
    return min(1.0, s / le) ** 0.6


def hull_w(d, h):
    w = L.side_half(d, h)
    if d < D_JOIN + 1e-6:
        w *= bow_taper(d, h)
    return w


def main_stations():
    ds = [D_JOIN]
    for a, b, step in ((D_JOIN, 40, 3.5), (40, 100, 8.0), (100, 190, 15.0), (190, 236, 6.0),
                       (236, 262.0, 3.0)):
        x = a
        while x + step < b - 1e-6:
            x += step
            ds.append(round(x, 3))
        ds.append(b)
    ds += [262.5, 262.75, 262.9]
    # features that need a station exactly: wood/steel deck limits, knuckle, stern deck step
    ds += [47.6, 199.6, L._d(380), L._d(440), L.STERN_STEP[0], L.STERN_STEP[1]]
    return sorted(set(round(x, 3) for x in ds))


def loft_side(m, grid, out_w, lateral=False):
    """grid[i][k] = (d, h, w) rows of points; adds quads between neighbouring rows/columns on
    the port side (out_w = +1) or starboard side (-1), facing out of the hull. Faces are
    oriented away from a point on the centreline at mid-depth (or straight sideways for the
    bow's waterlines, whose depth varies along the stem)."""
    for i in range(len(grid) - 1):
        a, b = grid[i], grid[i + 1]
        for k in range(len(a) - 1):
            pts = [a[k], a[k + 1], b[k + 1], b[k]]
            if max(p[2] for p in pts) < 1e-3:
                continue                          # all on the centreline: nothing to draw
            q = [P(p[0], p[1], out_w * p[2]) for p in pts]
            c = [sum(v[j] for v in q) / 4 for j in range(3)]
            dc = sum(p[0] for p in pts) / 4
            if lateral:
                inside = [0.0, c[1], c[2]]
            else:
                inside = P(dc, (L.bottom_h(dc) + L.deck_h(dc)) / 2, 0.0)
            m.face(*q, out=[c[j] - inside[j] for j in range(3)])


def hull_grids():
    """Point grids of the hull surface: main stations, and the bow waterlines."""
    main = []
    for d in main_stations():
        main.append([(d, h, hull_w(d, h)) for h in station_heights(d)])
    # bow: waterlines at the join station's heights, plus extra ones up to the bow's deck tip
    levels = station_heights(D_JOIN)
    hd_join = L.deck_h(D_JOIN)
    tip_h = L.deck_h(0.0)
    levels += [lerp(hd_join, tip_h, k / 5) for k in range(1, 6)]
    n = 12
    bow_cols = []
    for h in levels:
        d0 = L.stem_d(h)
        d1 = D_JOIN
        if h > hd_join + 1e-6:                  # above the join's deck: ends where the sheer is h
            lo, hi = 0.0, D_JOIN
            for _ in range(40):
                mid = (lo + hi) / 2
                if L.deck_h(mid) > h:
                    lo = mid
                else:
                    hi = mid
            d1 = max(d0, lo)
        col = []
        for i in range(n + 1):
            t = (i / n) ** 1.6
            d = d0 + (d1 - d0) * t
            col.append((d, h, hull_w(d, h) if i > 0 else 0.0))
        bow_cols.append(col)
    return main, bow_cols


def build_hull():
    """Returns (topsides, underwater) meshes, split at the waterline."""
    main, bow = hull_grids()
    top, under = Mesh(), Mesh()
    nu = len(UNDER_S)
    # main stations: rows are stations, columns are heights
    under_grid = [row[:nu] for row in main]
    top_grid = [row[nu - 1:] for row in main]
    # bow: rows are waterlines (bottom to top), columns run from the stem aft
    bow_under = bow[:nu]
    bow_top = bow[nu - 1:]
    for side in (1, -1):
        loft_side(under, under_grid, side)
        loft_side(top, top_grid, side)
        loft_side(under, bow_under, side, lateral=True)
        loft_side(top, bow_top, side, lateral=True)
    return top, under


# ── Decks ───────────────────────────────────────────────────────────────────────
DECK_CAMBER = 0.35
WOOD_FWD, WOOD_AFT = 47.6, 199.6         # hinoki-planked deck between these stations (drawing)
DECK_FRACS = [0.0, 0.45, 0.8, 1.0]


def deck_edge(d):
    """(half-breadth, height) where the deck meets the hull side's top."""
    hd = L.deck_h(d)
    return hull_w(d, hd), hd


def deck_point(d, f):
    w, hd = deck_edge(d)
    camber = DECK_CAMBER * min(1.0, w / L.SIDE_MAX) * (1 - f * f)
    return (d, hd + camber, w * f)


def build_deck(d0, d1, stations):
    m = Mesh()
    ds = [d for d in stations if d0 - 1e-6 <= d <= d1 + 1e-6]
    for i in range(len(ds) - 1):
        for k in range(len(DECK_FRACS) - 1):
            for side in (1, -1):
                pts = [deck_point(ds[i], DECK_FRACS[k]), deck_point(ds[i], DECK_FRACS[k + 1]),
                       deck_point(ds[i + 1], DECK_FRACS[k + 1]), deck_point(ds[i + 1], DECK_FRACS[k])]
                m.face(*[P(p[0], p[1], side * p[2]) for p in pts], out=[0, 1, 0])
    return m


def deck_stations():
    bow = [0.0, 0.4, 0.9, 1.6, 2.5, 3.6, 5.0, 6.6, 8.4, 10.4, 12.2]
    return sorted(set(bow + main_stations()))


# ── Underwater gear ───────────────────────────────────────────────────────────
# Measured on the drawing: hubs at row 1785 (8.4 m below the waterline); the forward pair at
# x 455 (234.0 m), the aft pair at x 285 (245.0 m). Diameter 5.0 m, three blades.
PROP_H = -8.37
PROP_R = 2.5
PROPS = [  # (name, d, w, spin sign seen from aft)
    ("1", 234.0, 9.4, -1), ("2", 245.0, 4.4, 1), ("3", 245.0, -4.4, -1), ("4", 234.0, -9.4, 1)]
SHAFT_R = 0.42
RUDDERS = {  # name: (leading edge d, trailing edge d, bottom h, thickness, stock d)
    "Main": (247.5, 256.3, -10.3, 1.1, 250.0),
    "Aux": (235.0, 240.2, -10.3, 0.8, 236.5),
}


def hull_bottom_at(d, w):
    """Height of the hull's underside at station d, half-breadth w (None if outside)."""
    wl = L.wl_half(d)
    if abs(w) >= wl:
        return None
    lo, hi = L.bottom_h(d), 0.0
    for _ in range(40):                    # side_half(d, h) grows with h below the bulge
        mid = (lo + hi) / 2
        if L.side_half(d, mid) < abs(w):
            lo = mid
        else:
            hi = mid
    return hi


def cylinder(m, a, b, r, n=8, caps=True):
    """Cylinder between metre points a and b (each (d, h, w))."""
    ax = [b[k] - a[k] for k in range(3)]
    ln = math.sqrt(sum(c * c for c in ax)) or 1.0
    ax = [c / ln for c in ax]
    ref = [0, 1, 0] if abs(ax[1]) < 0.9 else [1, 0, 0]
    u = [ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0]]
    un = math.sqrt(sum(c * c for c in u))
    u = [c / un for c in u]
    v = [ax[1] * u[2] - ax[2] * u[1], ax[2] * u[0] - ax[0] * u[2], ax[0] * u[1] - ax[1] * u[0]]

    def ring(c, rr):
        return [[c[k] + rr * (math.cos(2 * math.pi * i / n) * u[k] + math.sin(2 * math.pi * i / n) * v[k])
                 for k in range(3)] for i in range(n)]
    ra, rb = ring(a, r if not isinstance(r, tuple) else r[0]), ring(b, r if not isinstance(r, tuple) else r[1])
    for i in range(n):
        j = (i + 1) % n
        q = [ra[i], ra[j], rb[j], rb[i]]
        c = [sum(p[k] for p in q) / 4 for k in range(3)]
        mid = [(a[k] + b[k]) / 2 for k in range(3)]
        m.face(*[P(*p) for p in q], out=_px_dir(mid, c))
    if caps:
        for cen, rr, sgn in ((a, ra, -1), (b, rb, 1)):
            m.face(*[P(*p) for p in rr], out=[sgn * ax[2] * PX, sgn * ax[1] * PX, sgn * ax[0] * PX])


def _px_dir(frm, to):
    """Direction between two metre points (d, h, w), expressed in model px axes (x, y, z)."""
    return [(to[2] - frm[2]), (to[1] - frm[1]), (to[0] - frm[0])]


def build_shafting():
    m = Mesh()
    for name, d, w, _ in PROPS:
        # forward along the shaft line until it enters the hull
        de = d - 2.0
        while de > 150:
            hb = hull_bottom_at(de, w)
            if hb is not None and hb < PROP_H - SHAFT_R:
                break
            de -= 0.5
        cylinder(m, (de + 0.5, PROP_H, w), (d - 0.9, PROP_H, w), SHAFT_R, n=8, caps=False)
        # bossing: tapered fairing where the shaft leaves the hull
        cylinder(m, (de - 1.0, PROP_H, w), (de + 6.0, PROP_H, w), (1.1, SHAFT_R + 0.05), n=8, caps=False)
        # A-bracket: two struts from just ahead of the propeller up to the hull bottom
        sd = d - 2.4
        for ang in (35, 145):
            a = math.radians(ang)
            dirw, dirh = math.cos(a) * (1 if w > 0 else -1), math.sin(a)
            top = None
            for k in range(1, 80):
                ww, hh = w + dirw * 0.15 * k, PROP_H + dirh * 0.15 * k
                hb = hull_bottom_at(sd, ww)
                if hb is not None and hh >= hb:
                    top = (sd, hh + 0.3, ww)
                    break
            if top:
                strut(m, (sd, PROP_H, w), top, 0.22, 0.9)
        cylinder(m, (sd - 0.6, PROP_H, w), (sd + 0.6, PROP_H, w), SHAFT_R + 0.18, n=8)   # bracket boss
    return m


def strut(m, a, b, half_t, half_c):
    """Flat streamlined strut from a to b (metre points), chord along d."""
    pts = []
    for (d, h, w) in (a, b):
        pts.append([(d - half_c, h, w), (d, h, w + half_t), (d + half_c, h, w), (d, h, w - half_t)])
    for i in range(4):
        j = (i + 1) % 4
        q = [pts[0][i], pts[0][j], pts[1][j], pts[1][i]]
        c = [sum(p[k] for p in q) / 4 for k in range(3)]
        mid = [(a[k] + b[k]) / 2 for k in range(3)]
        m.face(*[P(*p) for p in q], out=_px_dir(mid, c))


def build_propeller(d, w, spin):
    """Three-bladed propeller centred on its hub; blades baked at 120 degrees."""
    m = Mesh()
    hub_l = 1.8
    cylinder(m, (d - hub_l * 0.55, PROP_H, w), (d + hub_l * 0.45, PROP_H, w), (0.62, 0.45), n=10)
    cylinder(m, (d + hub_l * 0.45, PROP_H, w), (d + hub_l * 0.45 + 0.6, PROP_H, w), (0.45, 0.08), n=10, caps=False)
    for b in range(3):
        base = 2 * math.pi * b / 3
        sections = []
        for k, rr in enumerate((0.55, 1.1, 1.7, 2.2, PROP_R)):
            chord = (1.25, 1.6, 1.7, 1.45, 0.7)[k]
            pitch = math.radians((48, 40, 33, 28, 25)[k]) * spin
            ang = base + (0.06 * k * spin)                 # slight skew
            cw, ch = math.cos(ang), math.sin(ang)          # radial direction in the (w, h) plane
            tw, th = -ch, cw                               # tangential
            lead = (d - 0.5 * chord * math.cos(pitch), PROP_H + rr * ch + 0.5 * chord * math.sin(pitch) * th,
                    w + rr * cw + 0.5 * chord * math.sin(pitch) * tw)
            trail = (d + 0.5 * chord * math.cos(pitch), PROP_H + rr * ch - 0.5 * chord * math.sin(pitch) * th,
                     w + rr * cw - 0.5 * chord * math.sin(pitch) * tw)
            sections.append((lead, trail))
        for k in range(len(sections) - 1):
            (l0, t0), (l1, t1) = sections[k], sections[k + 1]
            q = [l0, t0, t1, l1]
            m.face(*[P(*p) for p in q], out=[1, 0, 0])
            m.face(*[P(*p) for p in reversed(q)], out=[-1, 0, 0])
    return m


def build_rudder(name):
    le, te, bot, thick, stock = RUDDERS[name]
    m = Mesh()
    rows = []
    n = 6
    for k in range(n + 1):
        d = lerp(le, te, k / n)
        top = (L.bottom_h(d) if L.bottom_h(d) > bot + 1 else bot + 4.0) + 0.6
        prof = (0.55, 0.95, 1.0, 0.85, 0.62, 0.38, 0.15)[k]
        half = 0.5 * thick * max(0.15, prof)
        r = 0.6                                           # rounded bottom corners
        b = bot + (r * (1 - math.sin(math.pi * k / n)) if k in (0, n) else 0.0)
        rows.append((d, b, top, half))
    for i in range(n):
        d0, b0, t0, h0 = rows[i]
        d1, b1, t1, h1 = rows[i + 1]
        for side in (1, -1):
            m.face(P(d0, b0, side * h0), P(d1, b1, side * h1), P(d1, t1, side * h1), P(d0, t0, side * h0),
                   out=[side, 0, 0])
        m.face(P(d0, b0, h0), P(d1, b1, h1), P(d1, b1, -h1), P(d0, b0, -h0), out=[0, -1, 0])
    d0, b0, t0, h0 = rows[0]
    m.face(P(d0, b0, h0), P(d0, t0, h0), P(d0, t0, -h0), P(d0, b0, -h0), out=[0, 0, -1])
    d1, b1, t1, h1 = rows[-1]
    m.face(P(d1, b1, h1), P(d1, t1, h1), P(d1, t1, -h1), P(d1, b1, -h1), out=[0, 0, 1])
    return m


def build_skeg():
    """Centreline deadwood under the run, full keel depth back to the auxiliary rudder (drawn
    as the red area below the bilge line in the profile)."""
    m = Mesh()
    d0, d1 = 196.0, RUDDERS["Aux"][0] - 0.3
    n = 10
    rows = []
    for k in range(n + 1):
        d = lerp(d0, d1, k / n)
        top = L.bottom_h(d) + 0.4
        half = lerp(0.9, 0.45, k / n)
        rows.append((d, -L.DRAFT, top, half))
    for i in range(n):
        a, b = rows[i], rows[i + 1]
        for side in (1, -1):
            m.face(P(a[0], a[1], side * a[3]), P(b[0], b[1], side * b[3]), P(b[0], b[2], side * b[3]),
                   P(a[0], a[2], side * a[3]), out=[side, 0, 0])
        m.face(P(a[0], a[1], a[3]), P(b[0], b[1], b[3]), P(b[0], b[1], -b[3]), P(a[0], a[1], -a[3]), out=[0, -1, 0])
    a = rows[-1]
    m.face(P(a[0], a[1], a[3]), P(a[0], a[2], a[3]), P(a[0], a[2], -a[3]), P(a[0], a[1], -a[3]), out=[0, 0, 1])
    return m


# ── Ground tackle and deck fittings (measured on the plan) ────────────────────
WINDLASS = (38.3, 3.4)          # d, |w|
CAPSTAN_D = 27.3
HAWSE = (7.5, 3.95)             # deck openings of the hawse pipes
BOLLARDS = [(10.4, 1.15), (28.2, 7.6), (60.0, 15.6), (95.0, 18.2), (215.0, 16.5), (232.0, 13.6)]
ANCHORS = [(5.6, 5.3, 1), (5.6, 5.3, -1)]   # d, h of the crown, side (stbd stern anchor)


def deck_h_at(d, w):
    """Deck surface height at station d, half-breadth w (with camber)."""
    we, hd = deck_edge(d)
    f = min(1.0, abs(w) / we) if we > 0 else 1.0
    return hd + DECK_CAMBER * min(1.0, we / L.SIDE_MAX) * (1 - f * f)


def box(m, d0, d1, h0, h1, w0, w1):
    c = [(d0 + d1) / 2, (h0 + h1) / 2, (w0 + w1) / 2]
    corners = {}
    for i, d in enumerate((d0, d1)):
        for j, h in enumerate((h0, h1)):
            for k, w in enumerate((w0, w1)):
                corners[(i, j, k)] = P(d, h, w)
    faces = [((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
             ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
             ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))]
    cp = P(*c)
    for f4 in faces:
        q = [corners[x] for x in f4]
        fc = [sum(v[j] for v in q) / 4 for j in range(3)]
        m.face(*q, out=[fc[j] - cp[j] for j in range(3)])


def vcyl(m, d, w, h0, h1, r, n=10, r_top=None):
    """Vertical cylinder (axis along h) at (d, w)."""
    cylinder(m, (d, h0, w), (d, h1, w), (r, r if r_top is None else r_top), n=n)


def build_fittings():
    m = Mesh()
    wd, ww = WINDLASS
    for s in (1, -1):
        w = s * ww
        h = deck_h_at(wd, w)
        vcyl(m, wd, w, h - 0.2, h + 1.0, 1.45, n=8)                     # base
        vcyl(m, wd, w, h + 1.0, h + 1.9, 1.15, n=8, r_top=1.0)          # gypsy drum
        box(m, wd + 0.8, wd + 4.6, h - 0.2, h + 0.9, w - 0.55, w + 0.55)  # drive housing aft
        # cable: deck pipe ahead of the windlass to the hawse pipe
        hd0, hw = HAWSE
        cylinder(m, (wd - 1.2, h + 0.25, w), (hd0 + 0.6, deck_h_at(hd0, s * hw) + 0.25, s * hw), 0.32, n=6)
        vcyl(m, hd0, s * hw, deck_h_at(hd0, s * hw) - 0.3, deck_h_at(hd0, s * hw) + 0.35, 0.85, n=8)  # hawse lip
    h = deck_h_at(CAPSTAN_D, 0)
    vcyl(m, CAPSTAN_D, 0.0, h - 0.2, h + 0.5, 1.3, n=8)
    vcyl(m, CAPSTAN_D, 0.0, h + 0.5, h + 1.3, 0.95, n=8, r_top=1.1)
    return m


def build_anchor(d, h, side):
    """Stockless anchor stowed against the hull side in its hawse (shank up the side)."""
    m = Mesh()
    w = side * (hull_w(d, h) + 0.3)
    box(m, d - 0.22, d + 0.22, h, h + 2.6, w - 0.18 * side, w + 0.18 * side)          # shank
    box(m, d - 1.1, d + 1.1, h - 0.35, h + 0.15, w - 0.35 * side, w + 0.35 * side)   # crown
    for s in (1, -1):                                                                   # flukes
        box(m, d + s * 0.7 - 0.25, d + s * 0.7 + 0.25, h + 0.1, h + 1.5, w - 0.3 * side, w + 0.3 * side)
    return m


def build_crest():
    """Gold Imperial chrysanthemum on the stem head (1.5 m across), facing forward."""
    m = Mesh()
    h = 6.3
    d = L.stem_d(h) - 0.05
    n = 16
    r = 0.75
    rim = [(d, h + r * math.sin(2 * math.pi * i / n), r * math.cos(2 * math.pi * i / n)) for i in range(n)]
    back = [(d + 0.25, p[1], p[2]) for p in rim]
    m.face(*[P(*p) for p in rim], out=[0, 0, -1])
    for i in range(n):
        j = (i + 1) % n
        q = [rim[i], rim[j], back[j], back[i]]
        c = [sum(p[k] for p in q) / 4 for k in range(3)]
        m.face(*[P(*p) for p in q], out=_px_dir((d + 0.12, h, 0.0), c))
    return m


# ══ Texture ═════════════════════════════════════════════════════════════════════
TEX_W = TEX_H = 2048
TEXELS_PER_M = 10.0                # 15 texels per block at 1:1.5 (vanilla blocks have 16); fills 2048x2048
PAINTED = {"paint", "wood", "steel"}
MATERIALS = (  # bone-name prefix -> material (first match wins); "paint"/"wood"/"steel" get painted charts
    ("hull_underwater", "red"), ("hull_skeg", "red"), ("move_rudder", "red"),
    ("hull_deckWood", "wood"), ("hull_deckFwd", "steel"), ("hull_deckAft", "steel"),
    ("hull_crest", "gold"), ("anchor", "dark"), ("hull_fittings", "gun"), ("shafts", "metal"),
    ("move_propeller", "bronze"), ("secPedestal", "paint"), ("turret1Tube", "paint"), ("turret2Tube", "paint"), ("turret3Tube", "paint"), ("turret4Tube", "paint"), ("sec1Tube", "paint"), ("sec2Tube", "paint"), ("turret", "metal"), ("sec", "metal"),
    ("move_turret1Guns", "canvas"), ("move_turret2Guns", "canvas"), ("move_turret3Guns", "canvas"), ("move_turret4Guns", "canvas"),
    ("secPedestal", "paint"), ("aa25Tubs", "paint"),
    ("searchlights", "gun"), ("mainmast", "gun"))


def material_for(name):
    for prefix, mat in MATERIALS:
        if name.startswith(prefix):
            return mat
    if "Tube" in name:
        return "paint"                      # big barrels: painted gun-metal (see paint_yamato.barrel)
    if name.startswith(("move_aa127", "move_aa25_")) and name.endswith("Guns"):
        return "metal"                      # small AA barrels: one even gun-metal tone
    if name.startswith("aa127") and name.endswith("Tub"):
        return "paint"
    return "paint"


def metric(p):
    """Geo px -> painter frame in metres: x = half-breadth (port +), y = height, z = station d."""
    return (p[0] / PX, p[1] / PX - FLOAT_RAISE, p[2] / PX + MID)


def texture_and_uvs(bones):
    import uv_atlas as ua
    import paint_yamato as pz
    atlas = ua.Atlas(TEX_W, TEX_H, density=TEXELS_PER_M, metric=metric, painted=PAINTED,
                     align=True, level_walls=True)
    for b in bones:
        m = b.get("_mesh")
        if m is not None:
            m.mats = [material_for(b["name"])] * len(m.polys)
            atlas.add_mesh(b["name"], m)
    atlas.pack()
    os.makedirs(os.path.dirname(TEX_OUT), exist_ok=True)
    pz.paint(atlas, TEX_OUT)
    print(f"atlas: {len(atlas.charts)} charts, {atlas.fill:.0%} of {TEX_W}x{TEX_H} used")


# ══ Animations ══════════════════════════════════════════════════════════════════
def _keys(t, end):
    return {"0": [0, 0, 0], str(t): end}


def animations():
    anims = {}
    # propellers: outboard pairs counter-rotate (seen from aft: port anticlockwise)
    anims["animation.yamato.propellers"] = {"loop": True, "animation_length": 1.0, "bones": {
        f"move_propeller{n}": {"rotation": {"0": [0, 0, 0], "1.0": [0, 0, spin * 360]}}
        for n, _, _, spin in [(p[0], p[1], p[2], p[3]) for p in PROPS]}}
    # main and secondary guns: each tube runs back along the bore and returns
    def recoil(prefix, dist_m, facing, t_back, t_end):
        z = round(dist_m * PX * facing, 3)
        return {"animation_length": t_end, "bones": {f"{prefix}{tag}": {"position": {
            "0": [0, 0, 0], str(t_back): [0, 0, z], str(t_end): [0, 0, 0]}} for tag in "LCR"}}
    for n, _, _, facing in T.MAIN_TURRETS:
        anims[f"animation.yamato.main{n}.fire"] = recoil(f"turret{n}Tube", 1.4, facing, 0.08, 1.6)
    for n, _, _, _, facing in T.SEC_TURRETS:
        anims[f"animation.yamato.sec{n}.fire"] = recoil(f"sec{n}Tube", 0.8, facing, 0.05, 0.9)
    # rudder sweep (test)
    anims["animation.yamato.rudders_test"] = {"loop": True, "animation_length": 4.0, "bones": {
        f"move_rudder{n}": {"rotation": {"0": [0, 0, 0], "1.0": [0, 35, 0], "3.0": [0, -35, 0], "4.0": [0, 0, 0]}}
        for n in RUDDERS}}
    return {"format_version": "1.8.0", "animations": anims}


# ══ Assembly ═══════════════════════════════════════════════════════════════════
def is_moving(name):
    """Bones the game moves (they and everything under them stay separate)."""
    return name.startswith("move_") or "Tube" in name


def merge_static(bones):
    """Every part that never moves goes into one 'static' bone (one draw instead of hundreds of
    bone transforms); moving bones are re-parented onto the root (group bones carry no motion)."""
    by_name = {b["name"]: b for b in bones}

    def moving_ancestor(b):
        p = b.get("parent")
        while p:
            if is_moving(p):
                return p
            p = by_name[p].get("parent")
        return None
    static = {"name": "static", "parent": "root", "pivot": [0, 0, 0]}
    pos, nrm, uv, polys = [], [], [], []
    out = [bones[0], static]
    for b in bones[1:]:
        anc = moving_ancestor(b)
        if is_moving(b["name"]) or anc:
            if not anc:
                b["parent"] = "root"
            out.append(b)
            continue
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
    return out



def bone(name, parent=None, pivot=(0, 0, 0), mesh=None):
    b = {"name": name, "pivot": list(pivot)}
    if parent:
        b["parent"] = parent
    if mesh:
        b["_mesh"] = mesh
    return b


def build():
    top, under = build_hull()
    dst = deck_stations()
    bones = [
        bone("root"),
        bone("hull", "root", mesh=top),
        bone("hull_underwater", "hull", mesh=under),
        bone("hull_deckWood", "hull", mesh=build_deck(WOOD_FWD, WOOD_AFT, dst)),
        bone("hull_deckFwd", "hull", mesh=build_deck(0.0, WOOD_FWD, dst)),
        bone("hull_deckAft", "hull", mesh=build_deck(WOOD_AFT, LENGTH, dst)),
        bone("shafts", "hull_underwater", mesh=build_shafting()),
        bone("hull_skeg", "hull_underwater", mesh=build_skeg()),
        bone("hull_fittings", "hull", mesh=build_fittings()),
        bone("hull_crest", "hull", mesh=build_crest()),
    ]
    for i, (d, h, side) in enumerate(ANCHORS):
        bones.append(bone(f"anchor{i + 1}", "hull_fittings", mesh=build_anchor(d, h, side)))
    for name, d, w, spin in PROPS:
        bones.append(bone(f"move_propeller{name}", "root", pivot=P(d, PROP_H, w), mesh=build_propeller(d, w, spin)))
    for name, (le, te, bot, thick, stock) in RUDDERS.items():
        bones.append(bone(f"move_rudder{name}", "root", pivot=P(stock, L.bottom_h(stock), 0.0),
                          mesh=build_rudder(name)))
    for name, parent, pv, mesh in T.topside_bones():
        if "Flare" in name:                   # muzzle markers: the game computes muzzles itself
            continue
        bones.append(bone(name, parent, P(*pv), mesh))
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
                "identifier": "geometry.yamato",
                "texture_width": TEX_W, "texture_height": TEX_H,
                "visible_bounds_width": 190, "visible_bounds_height": 60,
                "visible_bounds_offset": [0, 10, 0],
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
