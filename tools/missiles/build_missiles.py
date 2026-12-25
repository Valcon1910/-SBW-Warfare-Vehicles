#!/usr/bin/env python3
"""
Generates every missile, rocket, shell and torpedo model of the mod for SBW's Bedrock projectile
renderer (models/bedrock/projectile/<id>.geo.json + textures/bedrock/projectile/<id>.png).

Dimensions are the real weapons' (metres), at the scale of the vehicle that fires them: ship and
submarine weapons at 1:1.5 like the ships, helicopter weapons at 1:1 like the RAH-66.

  rim_162_missile    RIM-162 ESSM          3.66 m, 0.254 m motor / 0.203 m forebody, long strakes, tail control
  rim_116_missile    RIM-116 RAM           2.79 m, 0.127 m, two canards (it rolls), folding tail fins
  rim_174_missile    RIM-174 SM-6          6.55 m with its Mk 72 booster, 0.34 m, 1.57 m span
  tomahawk_missile   BGM-109 Tomahawk      5.56 m + 0.69 m booster, 0.52 m, wings 2.67 m
  cps_missile        CPS / C-HGB           10.1 m two-stage booster 0.88 m, finned cone glide body
  vl_asroc_missile   RUM-139 VL-ASROC      4.9 m, 0.36 m: booster and its Mk 54 torpedo
  mk54_torpedo       Mk 54                 2.71 m, 0.324 m
  mk48_torpedo       Mk 48 ADCAP           5.79 m, 0.533 m, pump-jet, cruciform fins
  hellfire_missile   AGM-114 Hellfire II   1.63 m, 0.178 m, 0.33 m span
  stinger_missile    AIM-92 Stinger        1.52 m, 0.070 m
  hydra_rocket       Hydra 70, M151        1.40 m, 0.070 m, wrap-around fins
  aa_shell           12.7 cm / 46 cm shell

Model frame: px (16 per block), nose toward +z, centred on mid-length. Bones the renderers switch:
"booster" (dropped at burn-out) and "wings" (folded until then); "flare" is SBW's exhaust flame.
Texture (256 x 128): the top 96 rows are the body's skin unrolled (u along the length, tail at
the left; v round it), below them one 16 x 16 cell per flat part.

Run:  python3 tools/missiles/build_missiles.py [id ...]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from build_rah66 import Mesh  # noqa: E402

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
TW, TH, WRAP, CELL = 256, 128, 96, 16
SIDES = 12
SHIP, AIR = 16 / 1.5, 16.0                       # px per metre

WHITE, GREY, LGREY, DGREY = (222, 224, 221), (150, 154, 157), (184, 187, 188), (74, 77, 81)
BLACK, STEEL, NOZZLE, ORANGE = (34, 35, 37), (120, 121, 122), (46, 43, 41), (214, 92, 38)
YELLOW, BROWN, OLIVE, GREEN = (206, 172, 52), (116, 78, 46), (84, 88, 58), (52, 66, 54)
GLASS, RADOME, RED = (58, 70, 84), (208, 206, 194), (168, 42, 36)


# designation lettering, 3 x 5 texels a letter
GLYPH = {"A": "010101111101101", "B": "110101110101110", "G": "011100101101011", "I": "111010010010111",
         "K": "101110100110101", "M": "101111111101101", "R": "110101110110101", "T": "111010010010010",
         "U": "101101101101111", "0": "111101101101111", "1": "010110010010111", "2": "111001111100111",
         "3": "111001011001111", "4": "101101111001001", "5": "111100111001111", "6": "111100111101111",
         "7": "111001010010010", "8": "111101111101111", "9": "111101111001111", "-": "000000111000000",
         " ": "000000000000000"}


class Missile:
    """One weapon: metres in, px out; ``length`` spans z = -length/2 (tail) .. +length/2 (nose) while it is built."""

    def __init__(self, length, scale, base):
        self.L, self.k = length, scale
        rng = np.random.default_rng(7)
        self.skin = np.ones((WRAP, TW, 3)) * np.array(base, float)
        self.grain = 1 + 0.05 * (rng.random((WRAP, TW, 1)) - 0.5) + \
            0.04 * (np.repeat(rng.random((1, TW, 1)), WRAP, 0) - 0.5)
        self.base = np.array(base, float)
        self.cells = np.zeros((TH - WRAP, TW, 3))
        self.names = {}
        self.bones = {}

    # ── skin painting (z in metres from the tail) ──
    def px_z(self, z):
        return int(round(z / self.L * TW))

    def band(self, z0, z1, col, v0=0.0, v1=1.0):
        a, b = self.px_z(z0), max(self.px_z(z0) + 1, self.px_z(z1))
        self.skin[int(round(v0 * WRAP)):max(int(round(v0 * WRAP)) + 1, int(round(v1 * WRAP))), a:b] = col

    def seam(self, *zs, k=0.72):
        for z in zs:
            x = min(TW - 2, self.px_z(z))
            self.skin[:, x] *= k
            self.skin[:, x + 1] = np.minimum(255, self.skin[:, x + 1] * 1.09)      # the lit lip of the joint

    def line(self, v, z0, z1, k=0.78):
        self.skin[int(v * WRAP) % WRAP, self.px_z(z0):self.px_z(z1)] *= k

    def hatch(self, z0, z1, v, height=9):
        """An access plate: one-texel outline, a screw in each corner."""
        a, b, y = self.px_z(z0), self.px_z(z1), int(v * WRAP)
        rows = [(y + i) % WRAP for i in range(height)]
        self.skin[rows, a] *= .72
        self.skin[rows, b] *= .72
        self.skin[rows[0], a:b] *= .72
        self.skin[rows[-1], a:b + 1] *= .72
        for r in (rows[2], rows[-3]):
            for x in (a + 2, b - 2):
                self.skin[r, x] *= .6

    def text(self, z, v, s, col):
        """Lettering along the body. Written nose to tail in reverse, because the engine mirrors
        models left to right: in game it reads the right way round."""
        x, y = self.px_z(z), int(v * WRAP)
        turned = v < .25 or v >= .75                 # rows climb on this flank: turn it upright
        for ch in s if turned else reversed(s):
            for i, bit in enumerate(GLYPH[ch]):
                if bit == "1":
                    r, c = (4 - i // 3, i % 3) if turned else (i // 3, 2 - i % 3)
                    self.skin[(y + r) % WRAP, min(TW - 1, x + c)] = col
            x += 4

    def bands(self, z0, z1, n, col, width=.03):
        """Hoist and handling bands: thin rings evenly spaced from z0 to z1."""
        for i in range(n):
            z = z0 + (z1 - z0) * i / max(1, n - 1)
            self.band(z, z + width, col)

    def bolts(self, z, every=6, k=0.6):
        self.skin[::every, min(TW - 1, self.px_z(z))] *= k

    def stencil(self, z0, z1, v, col, seed=1):
        """A line of lettering too small to read: broken strokes, three texels high."""
        rng = np.random.default_rng(seed)
        y = int(v * WRAP)
        for x in range(self.px_z(z0), self.px_z(z1)):
            if rng.random() < 0.6:
                self.skin[(y + rng.integers(0, 3)) % WRAP, x] = col

    def cell(self, name, col, edge=0.75):
        if name not in self.names:
            i = len(self.names)
            assert i < 32
            x, y = (i % 16) * CELL, (i // 16) * CELL
            self.names[name] = (x, y)
            c = np.ones((CELL, CELL, 3)) * np.array(col, float)
            if edge != 1.0:
                c[:, 14:] *= edge                    # leading edge
                c[:, 13] *= 1.10
                c[:, 4] *= 0.80                      # hinge / spar line and its screws
                c[2::4, 5] *= 0.78
                c[0] *= 0.86                         # tip and root fairing
                c[-2:] *= 0.88
                c[8, 5:14] *= 0.92                   # rib
            self.cells[y:y + CELL, x:x + CELL] = c
        return self.names[name]

    # ── geometry ──
    def mesh(self, bone):
        return self.bones.setdefault(bone, Mesh())

    def z(self, m):
        return (m - self.L / 2) * self.k

    def quad(self, m, pts, uvs, out):
        """A face with a UV per corner (texels), turned to look along ``out``."""
        n = Mesh._normal(pts)
        if sum(n[i] * out[i] for i in range(3)) < 0:
            pts, uvs = pts[::-1], uvs[::-1]
        keep = [i for i in range(len(pts)) if any(abs(a - b) > 1e-5 for a, b in zip(pts[i], pts[i - 1]))]
        if len(keep) < 3:
            return
        ni = len(m.normals)
        m.normals.append(Mesh._normal([pts[i] for i in keep]))
        poly = []
        for i in keep:
            u, v = uvs[i]
            m.uvs.append([round(u / TW, 6), round(1 - v / TH, 6)])
            poly.append([m._pos(pts[i]), ni, len(m.uvs) - 1])
        if len(poly) == 3:
            poly.append(poly[2])
        m.polys.append(poly)
        m.mats.append("skin")

    def lathe(self, profile, bone="root", sides=SIDES, x=0.0, y=0.0, close=(True, True), end_col=NOZZLE):
        """Body of revolution through profile = [(z, r)] in metres, tail first, wearing the skin."""
        m = self.mesh(bone)
        n = sides

        def pt(z, r, j):
            a = 2 * math.pi * (j + 0.5) / n
            return [x * self.k + r * self.k * math.cos(a), y * self.k + r * self.k * math.sin(a), self.z(z)]
        for (z0, r0), (z1, r1) in zip(profile, profile[1:]):
            u0, u1 = z0 / self.L * TW, z1 / self.L * TW
            dz = max(z1 - z0, 1e-6)
            for j in range(n):
                v0, v1 = j / n * WRAP, (j + 1) / n * WRAP
                a = 2 * math.pi * (j + 1) / n
                out = [math.cos(a), math.sin(a), -(r1 - r0) / dz]
                self.quad(m, [pt(z0, r0, j), pt(z0, r0, j + 1), pt(z1, r1, j + 1), pt(z1, r1, j)],
                          [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], out)
        for idx, sign, on in ((0, -1, close[0]), (-1, 1, close[1])):
            z, r = profile[idx]
            if on and r > 0.005:
                cx, cy = self.cell("end" if idx == 0 else "tip", end_col if idx == 0 else BLACK, 1.0)
                ring = [pt(z, r, j) for j in range(n)]
                uv = (cx + 8, WRAP + cy + 8)
                for i in range((n - 1) // 2):
                    self.quad(m, [ring[i], ring[i + 1], ring[n - 2 - i], ring[n - 1 - i]], [uv] * 4, [0, 0, sign])

    def fin(self, name, col, root, tip, r_root, r_tip, angle, t, bone="root", y=0.0, sweep_t=0.5):
        """Tapered fin: root chord (z0, z1) at radius r_root, tip chord at r_tip, thickness t at the root."""
        m = self.mesh(bone)
        cx, cy = self.cell(name, col)
        cy += WRAP
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))

        def p(z, r, s):
            return [(r * ca - s * sa) * self.k, (r * sa + s * ca + y) * self.k, self.z(z)]
        o = [(root[0], r_root, t / 2), (root[1], r_root, t / 2), (tip[1], r_tip, t / 2 * sweep_t), (tip[0], r_tip, t / 2 * sweep_t)]
        lo, hi = .3, CELL - .3
        uv = [(cx + lo, cy + hi), (cx + hi, cy + hi), (cx + hi, cy + lo), (cx + lo, cy + lo)]
        for s in (1, -1):
            self.quad(m, [p(z, r, s * h) for z, r, h in o], uv, [-s * sa, s * ca, 0])
        c = [sum(p(z, r, 0)[i] for z, r, _ in o) / 4 for i in range(3)]
        for i in (1, 2, 3):                                      # leading edge, tip, trailing edge
            a, b = o[i], o[(i + 1) % 4]
            q = [p(a[0], a[1], a[2]), p(b[0], b[1], b[2]), p(b[0], b[1], -b[2]), p(a[0], a[1], -a[2])]
            mid = [sum(v[k] for v in q) / 4 - c[k] for k in range(3)]
            self.quad(m, q, [(cx + 15.0, cy + 8)] * 4, mid)

    def cross(self, name, col, root, tip, r_root, r_tip, t, n=4, phase=0, **kw):
        for i in range(n):
            self.fin(name, col, root, tip, r_root, r_tip, phase + 360 * i / n, t, **kw)

    def box(self, name, col, x, y, z, bone="root"):
        """Box between (x0, x1), (y0, y1), (z0, z1) metres."""
        m = self.mesh(bone)
        cx, cy = self.cell(name, col)
        X, Y, Z = [a * self.k for a in x], [a * self.k for a in y], [self.z(a) for a in z]
        uv = [(cx + 1, WRAP + cy + 1), (cx + 13, WRAP + cy + 1), (cx + 13, WRAP + cy + 15), (cx + 1, WRAP + cy + 15)]
        for ax in range(3):
            for s in (0, 1):
                q = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    i = [a, b]
                    i.insert(ax, s)
                    q.append([X[i[0]], Y[i[1]], Z[i[2]]])
                out = [0, 0, 0]
                out[ax] = 1 if s else -1
                self.quad(m, q, uv, out)

    def flare(self, z, length, width):
        """Exhaust flame at the tail: crossed quads and a glow disc on SBW's flare texture
        (flame u 0..0.5, nozzle end v = 1; disc top right), seen from both sides."""
        m = self.mesh("flare")
        h, z0, z1 = width / 2 * self.k, self.z(z), self.z(z) - length * self.k
        quads = [([[a * -h, b * -h, z0], [a * h, b * h, z0], [a * h, b * h, z1], [a * -h, b * -h, z1]],
                  [(0, 1), (.5, 1), (.5, 0), (0, 0)]) for a, b in ((1, 0), (0, 1))]
        d = h * 0.8
        quads.append(([[-d, -d, z0 - .3], [d, -d, z0 - .3], [d, d, z0 - .3], [-d, d, z0 - .3]],
                      [(.5, .5), (1, .5), (1, 0), (.5, 0)]))
        for pts, uv in quads:
            for s in (1, -1):
                ni = len(m.normals)
                m.normals.append(Mesh._normal(pts[::s]))
                poly = []
                for p, (u, v) in zip(pts[::s], uv[::s]):
                    m.uvs.append([u, round(1 - v, 6)])
                    poly.append([m._pos(p), ni, len(m.uvs) - 1])
                m.polys.append(poly)
                m.mats.append("flare")

    # ── output ──
    def write(self, name):
        img = np.zeros((TH, TW, 4))
        img[:WRAP, :, :3] = self.skin * self.grain
        # handling wear: straight scuffs along the body, soot over the last of the motor
        rng = np.random.default_rng(len(name))
        for _ in range(26):
            y, x, n = rng.integers(0, WRAP), rng.integers(0, TW - 30), rng.integers(6, 28)
            img[y, x:x + n, :3] *= 1 + 0.10 * (rng.random() - .6)
        img[:WRAP, :14, :3] *= np.linspace(.62, 1, 14)[None, :, None]
        img[WRAP:, :, :3] = self.cells
        img[..., 3] = 255
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(
            os.path.join(ASSETS, 'textures', 'bedrock', 'projectile', name + '.png'))
        meshes = {}
        for b, mesh in self.bones.items():           # SBW flies a projectile's -Z end first: turn the finished model round
            meshes[b] = m = mesh.to_json()
            for k in ("positions", "normals"):
                m[k] = [[-x or 0.0, y, -z or 0.0] for x, y, z in m[k]]
        reach = max(abs(c) for b in self.bones.values() for p in b.positions for c in p)
        order = ["root"] + sorted(b for b in self.bones if b not in ("root", "flare")) + (["flare"] if "flare" in self.bones else [])
        geo = {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.{name}", "texture_width": TW, "texture_height": TH,
                            "visible_bounds_width": round(reach / 8 + 1, 1), "visible_bounds_height": round(reach / 8 + 1, 1),
                            "visible_bounds_offset": [0, 0, 0]},
            "bones": [dict({"name": b, "pivot": [0, 0, 0], "poly_mesh": meshes[b]},
                           **({"parent": "root"} if b not in ("root",) else {})) for b in order]}]}
        with open(os.path.join(ASSETS, 'models', 'bedrock', 'projectile', name + '.geo.json'), 'w') as f:
            json.dump(geo, f, separators=(',', ':'))
        print(f"{name}: {sum(len(b.polys) for b in self.bones.values())} polys, {self.L * self.k / 16:.2f} blocks, bones {order}")


def ogive(z0, z1, r, n=4, tip=0.0):
    """Tangent-ogive nose from radius r at z0 to ``tip`` at z1."""
    return [(z0 + (z1 - z0) * i / n, max(tip, r * math.cos(math.pi / 2 * (i / n) ** 1.45))) for i in range(1, n + 1)]


def dome(z0, z1, r, n=4, flat=0.0):
    return [(z0 + (z1 - z0) * math.sin(math.pi / 2 * i / n), flat + (r - flat) * math.cos(math.pi / 2 * i / n))
            for i in range(1, n + 1)]


# ── the weapons ───────────────────────────────────────────────────────────────
def essm():
    m = Missile(3.66, SHIP, LGREY)
    m.band(0, .12, NOZZLE), m.band(3.02, 3.66, RADOME), m.band(1.86, 1.94, BROWN), m.band(2.36, 2.42, YELLOW)
    m.seam(.42, 1.8, 2.0, 2.34, 2.7, 3.02), m.bolts(.44), m.bolts(2.02), m.line(.12, .5, 1.8), m.line(.62, .5, 1.8)
    m.stencil(.8, 1.3, .40, BLACK), m.stencil(2.05, 2.3, .8, BLACK, 3), m.text(1.32, .02, "RIM-162", BLACK), m.text(1.32, .44, "RIM-162", BLACK)
    m.hatch(2.46, 2.64, .2), m.hatch(2.08, 2.28, .55), m.seam(.9, 2.9, k=.85), m.bands(.14, .36, 2, GREY, .02)
    m.lathe([(0, .09), (.05, .127), (1.92, .127), (2.06, .1015), (3.02, .1015)] + ogive(3.02, 3.66, .1015))
    m.cross("strake", LGREY, (.62, 2.0), (.72, 1.9), .12, .20, .022, phase=45)
    m.cross("tail", GREY, (.06, .40), (.06, .22), .12, .34, .034, phase=45)
    m.flare(0, 2.0, .5)
    return m


def ram():
    """Rolling Airframe Missile: a Sidewinder motor and warhead behind a slim seeker - an infrared
    dome with the two radar probes beside it - steered by one pair of canards as it spins."""
    m = Missile(2.79, SHIP, WHITE)
    m.band(0, .05, NOZZLE), m.band(.62, .67, BROWN), m.band(1.86, 1.91, YELLOW), m.band(2.34, 2.66, GREY), m.band(2.66, 2.79, GLASS)
    m.seam(.30, 1.70, 1.82, 2.10, 2.34, 2.62), m.bolts(1.72), m.bolts(2.12), m.bolts(2.36), m.bolts(.32)
    m.line(.10, .35, 1.7), m.line(.60, .35, 1.7), m.stencil(.8, 1.05, .35, BLACK), m.stencil(1.92, 2.08, .8, BLACK, 3)
    m.text(1.12, .02, "RIM-116", BLACK), m.text(1.12, .44, "RIM-116", BLACK), m.hatch(2.14, 2.28, .2), m.hatch(2.14, 2.28, .7)
    m.lathe([(0, .045), (.03, .0635), (2.34, .0635), (2.62, .050), (2.66, .036)] + dome(2.66, 2.79, .036, 3))
    m.cross("tail", GREY, (.04, .24), (.04, .15), .058, .22, .018, phase=45)
    m.cross("canard", GREY, (2.40, 2.52), (2.40, 2.46), .055, .17, .014, n=2)
    for a in (90, 270):                                      # the radar homing probes either side of the dome
        m.fin("probe", DGREY, (2.55, 2.80), (2.55, 2.80), .042, .062, a, .02, sweep_t=1)
    m.flare(0, 1.7, .32)
    return m


def sm6():
    m = Missile(6.55, SHIP, WHITE)
    m.band(0, .1, NOZZLE), m.band(.1, 1.72, GREY), m.band(1.72, 1.86, DGREY), m.band(5.75, 6.55, RADOME)
    m.band(2.05, 2.13, BROWN), m.band(4.55, 4.63, YELLOW), m.band(6.42, 6.55, STEEL)
    m.seam(.1, .5, 1.3, 1.72, 1.86, 2.5, 3.9, 4.5, 5.1, 5.75), m.bolts(1.74), m.bolts(1.84), m.bolts(5.12), m.bolts(.52)
    m.line(.08, 1.9, 5.1), m.line(.58, 1.9, 5.1), m.stencil(2.7, 3.5, .40, BLACK), m.stencil(.6, 1.2, .3, BLACK, 5)
    m.text(2.7, .02, "RIM-174", BLACK), m.text(2.7, .44, "RIM-174", BLACK), m.hatch(4.7, 5.0, .2), m.hatch(5.2, 5.6, .7), m.hatch(2.2, 2.45, .5)
    m.seam(3.2, 5.45, k=.86), m.bands(.7, 1.2, 2, LGREY, .04), m.bolts(5.77)
    m.lathe([(0, .19), (.06, .267), (1.68, .267), (1.74, .235)], "booster", close=(True, True))
    m.cross("bfin", GREY, (.08, .62), (.08, .40), .25, .62, .05, phase=45, bone="booster")
    m.lathe([(1.74, .150), (1.80, .1715), (5.75, .1715)] + ogive(5.75, 6.55, .1715, 4, .012))
    m.cross("tail", LGREY, (1.86, 2.34), (1.86, 2.16), .165, .55, .035, phase=45)
    m.cross("dorsal", LGREY, (2.7, 4.5), (2.95, 4.4), .165, .31, .028, phase=45)
    m.flare(0, 4.2, 1.1)
    return m


def tomahawk():
    m = Missile(6.25, SHIP, LGREY)
    b = .69                                              # booster length
    m.band(0, .1, NOZZLE), m.band(.1, b, WHITE), m.band(b, .82, DGREY), m.band(1.95, 2.0, BLACK)
    m.band(4.6, 4.66, YELLOW), m.band(5.72, 6.25, GREY)
    m.seam(b, 1.5, 2.4, 3.3, 4.2, 5.1, 5.72), m.bolts(1.52, 3), m.bolts(5.12, 3), m.bolts(3.32, 3)
    m.line(.25, .8, 5.7, .85), m.line(.75, .8, 5.7, .85), m.band(5.0, 5.3, BLACK, .70, .80)      # DSMAC window underneath
    m.stencil(2.6, 3.2, .14, BLACK), m.stencil(4.3, 4.55, .4, RED, 4), m.stencil(3.5, 4.1, .6, BLACK, 6)
    # yellow-lettered hoist bands round the body, as on the missiles in the assembly hall
    for z in (1.62, 2.52, 3.60, 4.36):
        m.band(z, z + .05, YELLOW), m.stencil(z, z + .05, .1, BLACK, int(z * 9)), m.seam(z - .03, z + .07, k=.8)
    m.text(3.67, .02, "BGM-109", BLACK), m.text(3.67, .44, "BGM-109", BLACK)
    m.hatch(4.75, 5.05, .15), m.hatch(3.7, 4.05, .32), m.hatch(2.75, 3.15, .82), m.hatch(5.2, 5.6, .55), m.bolts(5.74), m.bolts(.71)
    m.lathe([(0, .17), (.05, .255), (.60, .255), (b, .20)], "booster")
    m.lathe([(b, .16), (.80, .19), (1.45, .26), (5.72, .26)] + dome(5.72, 6.25, .26, 4))
    for a in (90, 180, 270, 0):
        m.fin("tail", GREY, (.86, 1.34), (.82, 1.12), .19, .58, a, .04, bone="wings")
    for a in (0, 180):
        m.fin("wing", LGREY, (3.02, 3.46), (3.0, 3.30), .22, 1.335, a, .055, bone="wings", y=-.03)
    m.box("inlet", DGREY, (-.13, .13), (-.40, -.24), (2.0, 2.62), "wings")
    m.flare(0, 2.6, .8)
    return m


def nsm():
    """Naval Strike Missile: a slab-sided low-observable body with a chined nose and an infrared
    window, mid-body wings, the intake underneath and a solid booster behind."""
    m = Missile(4.0, SHIP, (142, 148, 152))
    b = .62                                              # booster length
    m.band(0, .06, NOZZLE), m.band(.06, b, WHITE), m.band(b, b + .06, DGREY), m.band(3.88, 4.0, GLASS)
    m.band(2.72, 2.76, YELLOW), m.band(.86, .89, BROWN)
    m.seam(b, 1.12, 1.62, 2.18, 2.68, 3.2, 3.62), m.bolts(1.14), m.bolts(2.20), m.bolts(3.22), m.bolts(.08)
    m.line(.25, .8, 3.5, .85), m.line(.75, .8, 3.5, .85)
    m.text(1.75, .02, "RGM-184", BLACK), m.text(1.75, .44, "RGM-184", BLACK)
    m.stencil(2.3, 2.6, .14, BLACK), m.hatch(2.8, 3.1, .15), m.hatch(1.2, 1.5, .32), m.hatch(2.3, 2.6, .82)
    m.lathe([(0, .11), (.04, .165), (b - .05, .165), (b, .14)], "booster", sides=8)
    m.lathe([(b, .12), (.72, .16), (1.15, .205), (3.0, .205), (3.45, .165), (3.8, .085), (4.0, .02)], sides=8)
    for a in (45, 135, 225, 315):
        m.fin("tail", GREY, (.72, 1.08), (.68, .90), .15, .42, a, .03, bone="wings")
    for a in (0, 180):
        m.fin("wing", (132, 138, 142), (1.75, 2.25), (1.62, 1.86), .19, .70, a, .04, bone="wings", y=.04)
    m.box("inlet", DGREY, (-.11, .11), (-.31, -.19), (1.35, 2.05), "wings")
    m.flare(0, 1.9, .55)
    return m


def alcm():
    """AGM-86B: a long slab-sided grey body with a shark-like nose, swept wings and tail that unfold,
    and the turbofan's intake popped up on top."""
    m = Missile(6.3, AIR, (112, 117, 122))
    m.band(0, .10, NOZZLE), m.band(5.55, 6.3, (92, 96, 101)), m.band(1.02, 1.06, YELLOW), m.band(4.42, 4.46, BROWN)
    m.seam(.10, .85, 1.6, 2.6, 3.6, 4.6, 5.55), m.bolts(.87), m.bolts(2.62), m.bolts(4.62)
    m.line(.25, .8, 5.5, .85), m.line(.75, .8, 5.5, .85)
    m.text(3.0, .02, "AGM-86B", BLACK), m.text(3.0, .44, "AGM-86B", BLACK)
    m.stencil(1.8, 2.3, .14, BLACK), m.hatch(3.8, 4.3, .15), m.hatch(1.2, 1.5, .32), m.hatch(4.8, 5.3, .82)
    m.lathe([(0, .16), (.12, .20), (.85, .27), (1.6, .31), (4.7, .31), (5.5, .25), (6.0, .14), (6.3, .02)], sides=8)
    for a in (0, 180):
        m.fin("wing", (100, 105, 110), (2.75, 3.35), (2.05, 2.40), .28, 1.83, a, .05, bone="wings", y=.10)
        m.fin("tail", (100, 105, 110), (.25, .75), (.15, .45), .18, .72, a, .04, bone="wings")
    m.fin("rudder", (100, 105, 110), (.25, .80), (.10, .42), .18, .80, 90, .04, bone="wings")
    m.box("inlet", DGREY, (-.13, .13), (.27, .47), (1.05, 1.75), "wings")
    m.flare(0, 2.4, .6)
    return m


def cps():
    m = Missile(10.1, SHIP, WHITE)
    m.band(0, .15, NOZZLE), m.band(4.55, 4.85, BLACK), m.band(6.9, 7.1, BLACK), m.band(7.1, 10.1, (52, 52, 55))
    m.band(9.3, 10.1, (38, 37, 38)), m.band(1.1, 1.2, DGREY), m.band(6.3, 6.4, YELLOW)
    m.seam(.15, 1.1, 2.3, 3.4, 4.55, 4.85, 5.8, 6.9, 7.1, 8.3, 9.3), m.bolts(4.57, 3), m.bolts(4.83, 3), m.bolts(1.12, 3)
    m.line(.0, .3, 6.9), m.line(.5, .3, 6.9), m.stencil(2.6, 3.3, .2, BLACK), m.stencil(5.0, 5.7, .7, BLACK, 8)
    m.hatch(1.4, 2.0, .15), m.hatch(5.1, 5.6, .3), m.hatch(6.45, 6.8, .6), m.hatch(3.5, 4.2, .8), m.bands(2.5, 4.3, 3, LGREY, .05)
    m.bolts(6.92), m.bolts(7.08), m.seam(7.7, 8.8, 9.6, k=.8), m.line(.25, 7.1, 9.3, .8), m.line(.75, 7.1, 9.3, .8)
    m.lathe([(0, .30), (.1, .44), (4.55, .44), (4.85, .44)], "booster", 16)
    m.lathe([(4.85, .44), (6.9, .44), (7.1, .42)], "booster", 16, close=(False, True))
    for a in (45, 135, 225, 315):
        m.fin("grid", DGREY, (.1, .75), (.1, .55), .42, .80, a, .09, bone="booster", sweep_t=.8)
    m.lathe([(7.1, .40), (8.3, .315), (9.3, .16), (9.85, .06), (10.1, .008)], "root", 16, end_col=DGREY)
    for a in (45, 135, 225, 315):
        m.fin("vane", (60, 60, 63), (7.12, 8.0), (7.12, 7.42), .36, .66, a, .05)
    m.flare(0, 7.0, 1.9)
    return m


def asroc():
    """Booster (thrust-vectored nozzle, folding fins; dropped at burn-out) and the two-piece airframe
    clamped round the Mk 54, with its frangible nose cap."""
    m = Missile(4.9, SHIP, WHITE)
    j, r = 2.12, .179                                       # booster joint, body radius
    m.band(0, .14, NOZZLE), m.band(.14, .52, LGREY), m.band(.66, .74, BROWN), m.band(j - .10, j, DGREY)
    m.band(j, j + .16, STEEL), m.band(3.72, 3.80, YELLOW), m.band(4.22, 4.9, GREY), m.band(4.18, 4.22, BLACK)
    m.seam(.14, .52, 1.32, j, j + .16, 3.02, 4.2)
    for z in (.17, .49, j - .05, j + .04, j + .12, 4.24):
        m.bolts(z, 4)
    m.line(.0, j + .16, 4.18, .55), m.line(.5, j + .16, 4.18, .55)              # the airframe splits here
    for z in (2.52, 3.34, 3.98):                                                 # clamp bands and their latches
        m.band(z, z + .05, STEEL), m.seam(z - .02, z + .06, k=.8)
        m.band(z - .02, z + .07, DGREY, .97, 1.0), m.band(z - .02, z + .07, DGREY, 0, .03), m.band(z - .02, z + .07, DGREY, .47, .53)
    m.text(2.62, .06, "RUM-139", BLACK), m.text(2.62, .40, "RUM-139", BLACK), m.text(3.12, .72, "MK 54", BLACK)
    m.stencil(.85, 1.25, .30, BLACK, 2), m.stencil(1.45, 1.9, .78, RED, 3), m.stencil(3.45, 3.68, .22, BLACK, 5)
    m.hatch(1.45, 1.85, .10), m.hatch(3.08, 3.28, .30), m.hatch(3.45, 3.68, .60), m.hatch(.85, 1.2, .55)
    for v in (.12, .37, .62, .87):                                               # scored lines the nose cap breaks on
        m.line(v, 4.26, 4.86, .72)
    m.lathe([(0, .150), (.09, .105), (.14, r), (j - .10, r), (j, r * .97)], "booster")
    m.cross("tail", LGREY, (.16, .50), (.16, .36), .17, .40, .035, phase=45, bone="booster")
    for a in (0, 180):
        m.fin("conduit", DGREY, (.55, 1.98), (.62, 1.90), .175, .212, a, .07, bone="booster")          # cable tunnels
    m.lathe([(j, r * .97), (j + .16, r), (4.2, r), (4.24, r * .985)] + dome(4.24, 4.9, r * .985, 5))
    for a in (0, 180):
        m.fin("lug", STEEL, (2.42, 2.62), (2.45, 2.59), .175, .215, a, .06), m.fin("lug", STEEL, (3.88, 4.08), (3.91, 4.05), .175, .215, a, .06)
    m.flare(0, 3.0, .8)
    return m


def torpedo(name, length, r, base, shroud, nose_col, bands, scale=SHIP):
    m = Missile(length, scale, base)
    f = length
    m.band(f - r * 2.2, f, nose_col), m.seam(f - r * 2.2, f * .22, f * .40, f * .58, f * .74, f * .86)
    for z, w, c in bands:
        m.band(z, z + w, c)
    m.bolts(f * .22 + .02, 3), m.bolts(f * .58 + .02, 3), m.bolts(f * .86 + .02, 3)
    m.band(f * .47, f * .50, BLACK, .46, .54), m.line(.25, f * .22, f * .85, .86)      # guidance hatch
    m.stencil(f * .60, f * .70, .28, WHITE), m.stencil(f * .26, f * .36, .7, WHITE, 5)
    m.text(f * .60, .02, name, WHITE), m.text(f * .60, .44, name, WHITE), m.hatch(f * .30, f * .36, .1), m.hatch(f * .63, f * .70, .45)
    m.hatch(f * .77, f * .83, .2), m.bolts(f * .41, 6), m.bolts(f * .75, 6), m.bands(f * .24, f * .56, 2, tuple(c * .8 for c in base), .03)
    m.lathe([(.02, r * .22), (shroud * .9, r * .5), (f * .13, r * .72), (f * .2, r), (f - r * 1.2, r)]
            + dome(f - r * 1.2, f, r, 4, r * .45), end_col=BLACK)
    # pump-jet: control fins into an open duct round the tail cone
    m.cross("fin", DGREY, (shroud * .55, f * .165), (shroud * .55, f * .13), r * .45, r * 1.06, .05, phase=45)
    duct = [(shroud * .1, r * .72), (shroud * .35, r * .84), (shroud, r * .82)]
    m.lathe(duct, close=(False, False))
    root = m.mesh("root")
    n0 = len(root.polys)
    m.lathe([(z, q * .97) for z, q in duct], close=(False, False))          # the duct's inside
    for i in range(n0, len(root.polys)):
        root.polys[i] = root.polys[i][::-1]
        ni = root.polys[i][0][1]
        root.normals[ni] = [-c for c in root.normals[ni]]
    return m


def mk48():
    return torpedo("MK 48", 5.79, .2665, GREEN, .34, BLACK, [(4.55, .10, YELLOW), (2.35, .06, BROWN)])


def mk54():
    m = torpedo("MK 54", 2.71, .162, GREY, .20, DGREY, [(2.02, .06, YELLOW), (1.52, .04, BROWN), (.62, .05, ORANGE)])
    # the parachute it comes down on, trailing behind the tail: "chute", hidden once it is in the water
    mesh, k, n = m.mesh("chute"), m.k, 8
    rings = [(-2.15, .78), (-2.62, .70), (-2.95, .40), (-3.05, .10)]
    for i in range(n):
        x, y = m.cell("gore0" if i % 2 else "gore1", ORANGE if i % 2 else WHITE, 1.0)
        uv = [(x + 2, WRAP + y + 2), (x + 13, WRAP + y + 2), (x + 13, WRAP + y + 13), (x + 2, WRAP + y + 13)]
        a0, a1 = (2 * math.pi * (i + d) / n for d in (0, 1))
        mid = (a0 + a1) / 2
        at = lambda ring, a: [ring[1] * k * math.cos(a), ring[1] * k * math.sin(a), m.z(ring[0])]
        for lo, hi in zip(rings, rings[1:]):
            for s in (1, -1):
                m.quad(mesh, [at(lo, a0), at(lo, a1), at(hi, a1), at(hi, a0)], uv, [s * math.cos(mid), s * math.sin(mid), -s * .5])
        x, y = m.cell("cord", LGREY, 1.0)
        uv = [(x + 2, WRAP + y + 2), (x + 13, WRAP + y + 2), (x + 13, WRAP + y + 13), (x + 2, WRAP + y + 13)]
        if i % 2 == 0:                                       # shroud lines
            w = .012
            t = [-w * k * math.sin(a0), w * k * math.cos(a0)]
            p, q = at((.02, .05), a0), at(rings[0], a0)
            pts = [[p[0] - t[0], p[1] - t[1], p[2]], [p[0] + t[0], p[1] + t[1], p[2]], [q[0] + t[0], q[1] + t[1], q[2]], [q[0] - t[0], q[1] - t[1], q[2]]]
            for s in (1, -1):
                m.quad(mesh, pts, uv, [s * math.cos(a0), s * math.sin(a0), s * .3])
    return m


def hellfire():
    m = Missile(1.63, AIR, (58, 62, 60))
    m.band(0, .03, NOZZLE), m.band(.50, .53, BROWN), m.band(1.12, 1.15, YELLOW), m.band(1.44, 1.63, GLASS)
    m.band(1.40, 1.44, STEEL)
    m.seam(.17, .62, .98, 1.27, 1.40), m.bolts(.64), m.bolts(1.0), m.bolts(1.29), m.line(0, .2, 1.25), m.line(.5, .2, 1.25)
    m.stencil(.66, .95, .32, YELLOW), m.stencil(.24, .46, .75, WHITE, 3)
    m.text(.68, .02, "AGM-114", YELLOW), m.text(.68, .44, "AGM-114", YELLOW), m.hatch(1.02, 1.10, .1), m.hatch(1.02, 1.10, .6), m.hatch(.36, .47, .3)
    m.seam(.80, k=.86), m.bolts(.19), m.bolts(1.42)
    m.lathe([(0, .06), (.02, .089), (1.36, .089), (1.44, .080)] + dome(1.44, 1.63, .080, 3))
    m.cross("fin", (64, 68, 66), (.03, .34), (.03, .17), .085, .165, .016, phase=45)
    m.cross("canard", (64, 68, 66), (1.13, 1.25), (1.13, 1.19), .085, .13, .012, phase=45)
    m.flare(0, 1.1, .30)
    return m


def stinger():
    m = Missile(1.52, AIR, (92, 98, 78))
    m.band(0, .02, NOZZLE), m.band(1.44, 1.52, GLASS), m.band(.95, .97, YELLOW), m.band(.30, .32, BROWN), m.band(1.22, 1.44, DGREY)
    m.seam(.1, .62, 1.0, 1.22), m.stencil(.66, .9, .25, BLACK), m.bolts(1.02, 8), m.bolts(.64, 8), m.line(0, .1, 1.2, .85), m.line(.5, .1, 1.2, .85)
    m.lathe([(0, .028), (.01, .035), (1.38, .035), (1.44, .030)] + dome(1.44, 1.52, .030, 2), sides=8)
    m.cross("fin", DGREY, (.01, .10), (.0, .06), .032, .095, .006, phase=45)
    m.cross("canard", DGREY, (1.27, 1.32), (1.27, 1.30), .032, .075, .005, phase=45)
    m.flare(0, .7, .16)
    return m


def hydra():
    m = Missile(1.40, AIR, (72, 78, 58))
    m.band(0, .02, NOZZLE), m.band(0, 1.0, LGREY), m.band(0, .04, NOZZLE), m.band(1.05, 1.07, YELLOW), m.band(1.33, 1.40, STEEL)
    m.seam(.12, 1.0, 1.33), m.stencil(.3, .8, .25, BLACK), m.stencil(1.1, 1.25, .5, YELLOW, 2), m.bolts(1.02, 8), m.bolts(.14, 8), m.seam(.5, 1.2, k=.88)
    m.lathe([(0, .026), (.01, .033), (1.0, .033), (1.06, .035), (1.24, .034), (1.33, .022), (1.38, .014), (1.40, .008)], sides=8)
    for i in range(3):                                      # Mk 66 wrap-around fins
        m.fin("fin", STEEL, (.02, .10), (.0, .07), .030, .093, 90 + 120 * i, .006)
    m.flare(0, .75, .16)
    return m


def shell():
    m = Missile(.92, AIR, (78, 82, 74))
    m.band(.14, .19, (176, 118, 62)), m.band(.52, .56, RED), m.band(.80, .92, STEEL), m.seam(.80, .5), m.seam(.155, .165, .175, k=.8), m.stencil(.30, .46, .2, YELLOW), m.bolts(.79, 12)
    m.lathe([(0, .055), (.10, .0675), (.48, .0675)] + ogive(.48, .92, .0675, 4, .01), sides=10, end_col=DGREY)
    return m


MISSILES = {"rim_162_missile": essm, "rim_116_missile": ram, "rim_174_missile": sm6, "tomahawk_missile": tomahawk, "nsm_missile": nsm, "alcm_missile": alcm, "cps_missile": cps,
            "vl_asroc_missile": asroc, "mk54_torpedo": mk54, "mk48_torpedo": mk48, "hellfire_missile": hellfire,
            "stinger_missile": stinger, "hydra_rocket": hydra, "aa_shell": shell}

if __name__ == '__main__':
    for n in sys.argv[1:] or MISSILES:
        MISSILES[n]().write(n)
