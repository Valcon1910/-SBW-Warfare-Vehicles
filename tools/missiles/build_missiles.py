#!/usr/bin/env python3
"""
Generates the Zumwalt's missile models for SBW's Bedrock projectile renderer
(models/bedrock/projectile/<id>.geo.json + textures/bedrock/projectile/<id>.png):

  rim_162_missile   RIM-162 ESSM       white, slender, long strakes, small tail fins
  rim_174_missile   RIM-174 SM-6       dark grey with a grey radome, strakes, finned Mk 72 booster
  tomahawk_missile  BGM-109 Tomahawk   white, rounded nose, orange pop-out wings and tail fins
  cps_missile       CPS (Dark Eagle)   two-stage booster with a black biconic glide body
  mk48_torpedo      Mk 48 ADCAP        dark grey, blunt black seeker nose, cruciform fins, pump-jet shroud

Sizes are game sizes, not to the ship's scale: the ESSM is a little smaller than SBW's Hydra
rocket and the others grow from there. Model frame: px (16 per block), nose toward +z, centred
on the body's mid-length. Every model has a "flare" bone at the tail that SBW draws with its
exhaust flare texture (flame on the left half, glow disc top right); the torpedo has none.

Run:  python3 tools/missiles/build_missiles.py
"""
import json
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
TEX = 32
CELL = 4
COLOURS = {                      # one solid cell per material
    "white": (226, 228, 224), "offwhite": (206, 208, 204), "orange": (232, 92, 34),
    "black": (30, 31, 33), "dgrey": (58, 61, 66), "mgrey": (98, 102, 107),
    "lgrey": (160, 164, 168), "radome": (196, 196, 186), "nozzle": (44, 41, 38),
}
CELLS = {name: (i % (TEX // CELL), i // (TEX // CELL)) for i, name in enumerate(COLOURS)}
SIDES = 12


class Part(Mesh):
    """Mesh whose faces carry the UV of their material's solid cell."""

    def mat(self, name):
        cx, cy = CELLS[name]
        self.uv = ((cx * CELL + CELL / 2) / TEX, (cy * CELL + CELL / 2) / TEX)
        return self


def ring(z, r, n=SIDES, phase=0.5):
    return [[r * math.cos(2 * math.pi * (i + phase) / n), r * math.sin(2 * math.pi * (i + phase) / n), z]
            for i in range(n)]


def lathe(m, profile):
    """Body of revolution along z. ``profile`` = [(z, r, material of the band from here to the
    next point)], tail first; r = 0 at either end closes it to a point, else it is capped."""
    rings = [ring(z, max(r, 1e-3)) for z, r, _ in profile]
    for i in range(len(profile) - 1):
        m.mat(profile[i][2])
        a, b = rings[i], rings[i + 1]
        zc = (profile[i][0] + profile[i + 1][0]) / 2
        for j in range(SIDES):
            k = (j + 1) % SIDES
            m.face_from([0, 0, zc], a[j], a[k], b[k], b[j])
    for idx, sign in ((0, -1), (-1, 1)):
        z, r, mat = profile[idx]
        if r > 1e-3:
            m.mat(profile[0][2] if idx == 0 else profile[-2][2])
            c = [0, 0, z]
            for j in range(SIDES):
                m.face(c, rings[idx][j], rings[idx][(j + 1) % SIDES], out=[0, 0, sign])


def fin(m, mat, root0, root1, tip0, tip1, r_root, span, angle, t, y_off=0.0):
    """Flat fin: root chord root0..root1 (z) on the body at radius r_root, tip chord tip0..tip1
    ``span`` further out, rotated ``angle`` degrees about z, ``t`` thick."""
    m.mat(mat)
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    def p(z, r, side):                  # side: -1/+1 half-thickness offset
        x, y = r, side * t / 2
        return [x * ca - y * sa, x * sa + y * ca + y_off, z]
    outline = [(root0, r_root), (root1, r_root), (tip1, r_root + span), (tip0, r_root + span)]
    lo = [p(z, r, -1) for z, r in outline]
    hi = [p(z, r, 1) for z, r in outline]
    inside = [sum(q[k] for q in lo + hi) / 8 for k in range(3)]
    m.face_from(inside, *lo)
    m.face_from(inside, *hi)
    for j in range(4):
        k = (j + 1) % 4
        m.face_from(inside, lo[j], lo[k], hi[k], hi[j])


def band(m, mat, z0, z1, r, n=SIDES):
    """A thin painted ring standing just proud of the body."""
    lathe_part = [(z0, r, mat), (z1, r, mat)]
    m.mat(mat)
    a, b = ring(z0, r, n), ring(z1, r, n)
    for j in range(n):
        k = (j + 1) % n
        m.face_from([0, 0, (z0 + z1) / 2], a[j], a[k], b[k], b[j])
    return lathe_part


def flare(z_tail, length, width):
    """Exhaust flare at the tail: two crossed flame quads trailing back from the nozzle and a
    glow disc, UV-mapped onto SBW's flare texture (flame: u 0-0.5, nozzle end at v = 1)."""
    m = Mesh()
    h = width / 2
    z1 = z_tail - length
    flame = [((0.0, 1.0), (0.5, 1.0), (0.5, 0.0), (0.0, 0.0))]
    quads = []
    for ax in ((1, 0), (0, 1)):                      # in the xz and yz planes
        a = [ax[0] * -h, ax[1] * -h]
        b = [ax[0] * h, ax[1] * h]
        quads.append(([a + [z_tail], b + [z_tail], b + [z1], a + [z1]], flame[0]))
    disc = [[-h * 0.8, -h * 0.8, z_tail - 0.3], [h * 0.8, -h * 0.8, z_tail - 0.3],
            [h * 0.8, h * 0.8, z_tail - 0.3], [-h * 0.8, h * 0.8, z_tail - 0.3]]
    quads.append((disc, ((0.5, 0.5), (1.0, 0.5), (1.0, 0.0), (0.5, 0.0))))
    for pts, uv in quads:                            # both sides of every quad
        for flip in (False, True):
            ps = list(reversed(pts)) if flip else pts
            us = list(reversed(uv)) if flip else uv
            n_idx = len(m.normals)
            m.normals.append(Mesh._normal(ps))
            poly = []
            for p, (u, v) in zip(ps, us):
                m.uvs.append([u, round(1.0 - v, 6)])
                poly.append([m._pos(p), n_idx, len(m.uvs) - 1])
            m.polys.append(poly)
    return m


# ── the four missiles ──────────────────────────────────────────────────────────
def essm():
    m = Part()
    L, R = 18.0, 0.9
    z0 = -L / 2
    lathe(m, [(z0, 0.55, "nozzle"), (z0 + 0.3, R, "white"), (L / 2 - 4.2, R, "white"),
              (L / 2 - 1.6, 0.55, "radome"), (L / 2, 0.0, "radome")])
    for a in (0, 90, 180, 270):
        fin(m, "white", -3.2, 3.6, -2.4, 3.0, R * 0.9, 0.75, a, 0.14)                 # long strakes
        fin(m, "offwhite", z0 + 0.4, z0 + 2.4, z0 + 0.4, z0 + 1.2, R * 0.9, 1.25, a, 0.16)   # tail fins
    return m, flare(z0, 9.0, 3.2)


def sm6():
    m = Part()
    L = 42.0
    z0 = -L / 2
    rb, rm = 1.7, 1.1                                 # Mk 72 booster / missile radii
    zb = z0 + 12.0                                    # booster / missile joint
    lathe(m, [(z0, 1.2, "nozzle"), (z0 + 0.5, rb, "dgrey"), (zb - 0.8, rb, "mgrey"), (zb, rb, "dgrey"),
              (zb + 0.6, rm, "dgrey"), (L / 2 - 7.0, rm, "dgrey"), (L / 2 - 5.5, rm, "mgrey"),
              (L / 2 - 2.0, 0.6, "lgrey"), (L / 2, 0.0, "lgrey")])
    for a in (45, 135, 225, 315):
        fin(m, "dgrey", z0 + 0.6, z0 + 4.2, z0 + 0.6, z0 + 2.6, rb * 0.95, 2.4, a, 0.22)   # booster fins
        fin(m, "dgrey", zb + 0.8, zb + 3.6, zb + 0.8, zb + 2.2, rm * 0.95, 1.6, a, 0.18)   # control fins
        fin(m, "dgrey", zb + 6.0, L / 2 - 8.0, zb + 7.0, L / 2 - 9.0, rm * 0.95, 0.55, a, 0.14)  # strakes
    return m, flare(z0, 16.0, 6.0)


def tomahawk():
    m = Part()
    L, R = 48.0, 2.3
    z0 = -L / 2
    nose = [(L / 2 - 4.0 + 4.0 * math.sin(math.radians(a)), R * math.cos(math.radians(a)))
            for a in (20, 40, 60, 75, 90)]
    prof = [(z0, 1.1, "nozzle"), (z0 + 0.6, 1.5, "lgrey"), (z0 + 3.0, R, "white"),
            (L / 2 - 12.0, R, "black"), (L / 2 - 11.0, R, "white"), (L / 2 - 9.5, R, "black"),
            (L / 2 - 8.5, R, "white"), (L / 2 - 4.0, R, "white")]
    prof += [(z, r, "white") for z, r in nose]
    prof[-1] = (L / 2, 0.0, "white")
    lathe(m, prof)
    # pop-out wings (orange, as on the test rounds) slightly below the body centreline
    for side in (1, -1):
        fin(m, "orange", -3.0, 0.4, -2.2, 0.2, R * 0.9, 9.5, 0 if side > 0 else 180, 0.28, y_off=-0.8)
    for a in (0, 90, 180, 270):                       # cruciform tail fins
        fin(m, "orange", z0 + 0.8, z0 + 4.0, z0 + 0.4, z0 + 2.0, 1.6, 2.6, a, 0.24)
    # engine inlet scoop under the belly
    m.mat("lgrey")
    lathe_inlet = [[-0.7, -R, -6.0], [0.7, -R, -6.0], [0.7, -R - 0.7, -3.0], [-0.7, -R - 0.7, -3.0]]
    m.face(*lathe_inlet, out=[0, -1, 0])
    m.face([-0.7, -R, -6.0], [-0.7, -R - 0.7, -3.0], [-0.7, -R, -3.0], out=[-1, 0, 0])
    m.face([0.7, -R, -6.0], [0.7, -R - 0.7, -3.0], [0.7, -R, -3.0], out=[1, 0, 0])
    m.mat("black")
    m.face([-0.7, -R, -3.0], [0.7, -R, -3.0], [0.7, -R - 0.7, -3.0], [-0.7, -R - 0.7, -3.0], out=[0, 0, 1])
    return m, flare(z0, 12.0, 4.0)


def cps():
    m = Part()
    L, R = 64.0, 2.8
    z0 = -L / 2
    zg = L / 2 - 18.0                                 # glide body base
    lathe(m, [(z0, 1.8, "nozzle"), (z0 + 0.8, R, "offwhite"), (z0 + 20.0, R, "black"), (z0 + 21.0, R, "offwhite"),
              (zg - 1.0, R, "mgrey"), (zg, R, "black"), (zg + 9.0, 1.6, "black"), (L / 2 - 0.6, 0.35, "black"),
              (L / 2, 0.0, "black")])
    for a in (45, 135, 225, 315):                     # small first-stage fins
        fin(m, "mgrey", z0 + 1.0, z0 + 4.0, z0 + 0.6, z0 + 2.0, R * 0.95, 1.4, a, 0.24)
    for a in (45, 135, 225, 315):                     # glide body flaps
        fin(m, "black", zg + 0.2, zg + 3.0, zg + 0.2, zg + 1.2, R * 0.98, 0.9, a, 0.2)
    return m, flare(z0, 20.0, 7.0)


def mk48():
    m = Part()
    L, R = 34.0, 1.7
    z0 = -L / 2
    nose = [(L / 2 - 2.2 + 2.2 * math.sin(math.radians(a)), R * (0.35 + 0.65 * math.cos(math.radians(a))))
            for a in (25, 50, 70, 90)]
    prof = [(z0, 0.35, "nozzle"), (z0 + 0.4, 0.7, "dgrey"), (z0 + 3.4, 1.25, "dgrey"), (z0 + 6.0, R, "mgrey"),
            (z0 + 6.4, R, "dgrey"), (L / 2 - 9.0, R, "mgrey"), (L / 2 - 8.6, R, "dgrey"),
            (L / 2 - 2.2, R, "black")]
    prof += [(z, r, "black") for z, r in nose]
    prof[-1] = (L / 2, 0.0, "black")
    lathe(m, prof)
    for a in (45, 135, 225, 315):                     # cruciform control fins inside the shroud
        fin(m, "dgrey", z0 + 0.8, z0 + 3.0, z0 + 0.8, z0 + 2.4, 0.8, 0.9, a, 0.16)
    # pump-jet shroud: a short duct round the tail, open at both ends
    m.mat("nozzle")
    ro, ri = 1.75, 1.6
    for zA, zB, r in ((z0 + 0.6, z0 + 2.6, ro), (z0 + 2.6, z0 + 0.6, ri)):
        a, b = ring(zA, r), ring(zB, r)
        for j in range(SIDES):
            k = (j + 1) % SIDES
            mid = [0, 0, (zA + zB) / 2]
            if r == ro:
                m.face_from(mid, a[j], a[k], b[k], b[j])
            else:                                     # inner wall faces the axis
                m.face(a[j], a[k], b[k], b[j], out=[-(a[j][0] + a[k][0]), -(a[j][1] + a[k][1]), 0])
    for z, sign in ((z0 + 0.6, -1), (z0 + 2.6, 1)):    # duct lips
        a, b = ring(z, ro), ring(z, ri)
        for j in range(SIDES):
            k = (j + 1) % SIDES
            m.face(a[j], a[k], b[k], b[j], out=[0, 0, sign])
    return m, None


MISSILES = {"rim_162_missile": essm, "rim_174_missile": sm6, "tomahawk_missile": tomahawk, "cps_missile": cps,
            "mk48_torpedo": mk48}


def build_one(name, fn):
    body, fl = fn()
    for mesh in (body, fl):
        if mesh is not None:
            mesh.mats = ["solid"] * len(mesh.polys)
    xs = [abs(p[0]) for p in body.positions] + [abs(p[1]) for p in body.positions]
    zs = [abs(p[2]) for p in body.positions]
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{name}", "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": round(2 * max(max(xs), max(zs)) / 16 + 2, 1),
                        "visible_bounds_height": round(2 * max(xs) / 16 + 2, 1),
                        "visible_bounds_offset": [0, 0, 0]},
        "bones": [{"name": "root", "pivot": [0, 0, 0], "poly_mesh": body.to_json()}]
                 + ([{"name": "flare", "pivot": [0, 0, 0], "poly_mesh": fl.to_json()}] if fl is not None else [])}]}
    out = os.path.join(ASSETS, 'models', 'bedrock', 'projectile', f'{name}.geo.json')
    with open(out, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    print(f"wrote {os.path.relpath(out)}: {len(body.polys)} polys, {max(zs) * 2 / 16:.2f} blocks long")


def build_texture():
    img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    for name, (cx, cy) in CELLS.items():
        for y in range(cy * CELL, cy * CELL + CELL):
            for x in range(cx * CELL, cx * CELL + CELL):
                img.putpixel((x, y), COLOURS[name] + (255,))
    for name in MISSILES:
        img.save(os.path.join(ASSETS, 'textures', 'bedrock', 'projectile', f'{name}.png'))


if __name__ == '__main__':
    for n, f in MISSILES.items():
        build_one(n, f)
    build_texture()
