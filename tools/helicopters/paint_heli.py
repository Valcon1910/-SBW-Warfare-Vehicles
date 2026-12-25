"""
Paints the helicopters' textures from their UV atlas. Every texel is mapped back to its place on the
aircraft (x = out to port, y = height, z = station aft of the nose, metres), so joints and markings
meet across parts and run dead straight.

The look is that of the mod's other aircraft: flat tones that go lighter toward the sky, plates in
slightly different tones, thin dark joints with rows of fasteners, small hatches and stencils, and a
few accents. A ``Scheme`` holds what differs between the two helicopters.
"""
import numpy as np
from PIL import Image

from paint import Grid, _hash
from paint_independence import text_bitmap
from uv_atlas import PAD, SOLID


def rgb(*c):
    return np.array(c, float)


SOLID_RGBA = {"glass": (58, 78, 84, 108), "metal": (64, 66, 68, 255), "gunmetal": (38, 39, 42, 255), "strut": (92, 95, 96, 255), "steel": (138, 142, 144, 255),
              "frame": (46, 48, 43, 255), "lens": (24, 40, 62, 255), "lensRed": (92, 28, 34, 255), "duct": (22, 22, 23, 255), "seeker": (156, 168, 176, 255),
              "missile": (62, 66, 50, 255), "band": (206, 166, 44, 255), "rotorTip": (112, 112, 108, 255), "grip": (22, 22, 24, 255), "strap": (92, 96, 72, 255),
              "seat": (52, 57, 46, 255), "armour": (74, 78, 70, 255), "glare": (24, 25, 25, 255), "brass": (168, 132, 62, 255),
              "navRed": (214, 38, 32, 255), "navGreen": (38, 186, 84, 255), "navWhite": (226, 228, 222, 255), "formation": (168, 178, 92, 255),
              "orange": (188, 92, 34, 255)}
GLOW = {"navRed": (255, 60, 48, 255), "navGreen": (60, 255, 120, 255), "navWhite": (255, 255, 246, 255)}
YELLOW, WHITE, BLACK, RED = rgb(206, 166, 44), rgb(206, 206, 200), rgb(24, 25, 24), rgb(168, 44, 36)


class Scheme:
    def __init__(self, base, stations=(), waterlines=(), panels=(), texts=(), seams=0.70, rivets=False, belly=None, split=None, extra=None, wing=(0.3, 0.72)):
        self.base = base                        # skin colour
        self.stations = stations                # joints round the body: (station, lowest h, highest h)
        self.waterlines = waterlines            # joints along it: (height, first station, last station)
        self.panels = panels                    # hatches: (side, d0, d1, h0, h1, kind)
        self.texts = texts                      # (side, text, station of its forward end, h of its foot, height, colour)
        self.seams, self.rivets, self.belly, self.split, self.extra, self.wing = seams, rivets, belly, split, extra, wing


def light(n):
    y = float(n[1])
    for lim, k in ((0.9, 1.10), (0.5, 1.08), (0.12, 1.04), (-0.12, 1.0), (-0.5, 0.92), (-0.88, 0.84)):
        if y > lim:
            return k
    return 0.78


def tone(g, c):
    return np.broadcast_to(np.asarray(c, float) * light(g.n), g.P.shape).copy()


def rnd(*k):
    k = [int(round(v)) for v in k] + [0, 0, 0]
    return float(_hash(np.int64(k[0]), np.int64(k[1]), np.int64(k[2]), 11))


def line(field, at, D):
    """The one texel row or column that holds the coordinate ``at``."""
    return np.floor(field * D + 1e-4) == np.floor(at * D + 1e-4)


def level(g, most=0.05):
    """Whether lines of equal height run along the chart's texel rows, so that they come out straight."""
    return min(abs(g.chart.eu[1]), abs(g.chart.ev[1])) < most


def rim(g):
    """Texels just inside the chart's outline."""
    return g.edge_distance() * g.D < 1.0


class Painter:
    def __init__(self, scheme):
        self.s = scheme

    def __call__(self, atlas, out_main, out_glow):
        img = np.zeros((atlas.H, atlas.W, 4), float)
        glow = np.zeros_like(img)
        for c in atlas.charts:
            if c.solid:
                img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat) or (*self.solid(c.mat), 255)
                if c.mat in GLOW:
                    glow[c.y:c.y + SOLID, c.x:c.x + SOLID] = GLOW[c.mat]
                continue
            g = Grid(c, c.D)
            fn = getattr(self, 'm_' + c.mat.rstrip('0123456789'), None)
            if fn is None:
                raise KeyError(c.mat)
            col = np.clip(fn(g), 0, 255)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = col
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
            if c.mat.startswith("mfd"):
                glow[c.y:c.y + c.h, c.x:c.x + c.w, :3] = col
                glow[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_main)
        Image.fromarray(np.clip(glow, 0, 255).astype(np.uint8), "RGBA").save(out_glow)

    def solid(self, mat):
        """The colour of slivers too small for paint of their own."""
        flat = {"tyre": (32, 32, 34), "wheel": (70, 72, 72), "well": (96, 98, 88), "lining": (40, 42, 41), "floor": (46, 48, 47), "panel": (30, 31, 32),
                "rotor": (40, 41, 41), "tubes": (40, 42, 38), "pod": (70, 74, 60), "louvre": (30, 30, 30), "mesh": (30, 31, 31), "mfd": (10, 14, 14)}
        return flat.get(mat.rstrip('0123456789'), tuple(self.s.base * 0.98))

    # ── airframe ──────────────────────────────────────────────────────────────
    def m_hull(self, g):
        s, D = self.s, g.D
        base = s.base if s.belly is None or g.n[1] > -0.5 else s.belly
        col = tone(g, base)
        side = np.sign(float(g.x.mean())) or 1.0
        wall = abs(g.n[0]) > 0.35
        # plates: the cells between the joints, each a slightly different tone
        zi = np.zeros(g.z.shape, int)
        yi = np.zeros(g.z.shape, int)
        for z, lo, hi in s.stations:
            zi += (np.floor(g.z * D + 1e-4) >= np.floor(z * D + 1e-4)) & (g.y >= lo) & (g.y <= hi)
        for y, lo, hi in s.waterlines:
            yi += ((g.y if level(g) else g.y.mean()) >= y) & (g.z >= lo) & (g.z <= hi)
        k = _hash(zi.astype(np.int64), yi.astype(np.int64), np.int64(3 + (side > 0) * (abs(g.n[0]) > 0.3)), 5)
        col *= (0.965 + 0.07 * k)[..., None]
        if s.split is not None and wall:              # a darker band along the lower body
            col[g.y < s.split if level(g, 0.07) else np.full(g.y.shape, g.y.mean() < s.split)] *= 0.86
        for z, lo, hi in s.stations:
            m = line(g.z, z, D) & (g.y >= lo) & (g.y <= hi)
            col[m] *= s.seams
            if s.rivets:
                dots = np.floor((g.y if wall else g.x) * D + 1e-4) % 4 == 0
                for o in (-2, 2):
                    col[line(g.z, z + o / D, D) & dots & (g.y >= lo) & (g.y <= hi)] *= 0.84
        if wall:
            for y, lo, hi in s.waterlines if level(g) else ():
                span = (g.z >= lo) & (g.z <= hi)
                col[line(g.y, y, D) & span] *= s.seams
                if s.rivets:
                    dots = np.floor(g.z * D + 1e-4) % 4 == 0
                    for o in (-2, 2):
                        col[line(g.y, y + o / D, D) & dots & span] *= 0.84
            for sd, d0, d1, h0, h1, kind in s.panels:
                if not level(g) and kind in ("line", "hatch", "vent"):
                    continue
                if sd == 0 or sd == side:
                    self.panel(g, col, d0, d1, h0, h1, kind)
            for sd, text, d, h, size, colour in s.texts:
                if sd == side:
                    self.text(g, col, text, d, h, size, colour, side)
        if s.extra:
            s.extra(self, g, col, side, wall)
        return col

    def panel(self, g, col, d0, d1, h0, h1, kind):
        D = g.D
        q = lambda v: np.floor(v * D + 1e-4)                                                       # noqa: E731
        u, v, u0, u1, v0, v1 = q(g.z), q(g.y), q(d0), q(d1), q(h0), q(h1)
        box = (u >= u0) & (u <= u1) & (v >= v0) & (v <= v1)
        if not box.any():
            return
        edge = box & ((u == u0) | (u == u1) | (v == v0) | (v == v1))
        if kind == "hatch":
            col[box] *= 1.05
            col[edge] *= 0.62
            for x in (u0 + 3, u1 - 3):
                col[box & (u == x) & ((v == v0 + 2) | (v == v1 - 2))] *= 0.55
        elif kind == "line":
            col[edge] *= 0.68
        elif kind == "vent":
            col[box] *= 0.72
            col[box & (v % 3 == 0)] *= 0.35
            col[edge] *= 0.7
        elif kind == "slot":
            col[box] = BLACK
        elif kind == "light":
            col[box] = rgb(168, 178, 92)
            col[edge] *= 0.7
        elif kind == "rescue":                        # yellow outline with a black arrow
            col[edge] = YELLOW
        elif kind == "warn":                          # a pointing-down triangle
            c, n = (u0 + u1) / 2, max(1.0, v1 - v0)
            tri = box & (np.abs(u - c) <= (v - v0) / n * (u1 - u0) / 2)
            inn = tri & (np.abs(u - c) <= (v - v0) / n * (u1 - u0) / 2 - 1.3) & (v < v1)
            col[tri] = RED * 0.8
            col[inn] = self.s.base * 0.9

    def text(self, g, col, text, d, h, size, colour, side):
        """Lettering on a side wall; it reads aft on the port side and forward on the starboard one."""
        bits = text_bitmap(text, max(5, int(round(size * g.D))))
        r, c = bits.shape
        u = np.floor((g.z - d) * g.D + 1e-4).astype(int)
        if side < 0:
            u = c - 1 - u
        v = r - 1 - np.floor((g.y - h) * g.D + 1e-4).astype(int)
        ok = (u >= 0) & (u < c) & (v >= 0) & (v < r)
        m = np.zeros(ok.shape, bool)
        m[ok] = bits[v[ok], u[ok]]
        col[m] = colour

    def m_fab(self, g):                               # equipment bays along the lower body
        return self.m_hull(g)

    def m_fin(self, g):
        col = tone(g, self.s.base)
        if abs(g.n[0]) > 0.5 and level(g):
            for h in self.s.fin_ribs if hasattr(self.s, 'fin_ribs') else ():
                col[line(g.y, h, g.D)] *= self.s.seams
        return col

    def chordwise(self, g):
        """Wing skin: ribs across it, a joint along the spar and one along the flap."""
        col = tone(g, self.s.base)
        x = np.abs(g.x)
        for w in np.arange(0.5, 5.0, 0.62):
            col[line(x, w, g.D)] *= self.s.seams
            if self.s.rivets:
                dots = np.floor(g.z * g.D + 1e-4) % 4 == 0
                col[line(x, w + 2 / g.D, g.D) & dots] *= 0.85
        return col

    def m_wing(self, g):
        return self.chordwise(g)

    def m_nacelle(self, g):
        return self.m_hull(g)

    def m_radome(self, g):
        return tone(g, self.s.base * 0.88)

    def m_turret(self, g):
        return tone(g, self.s.base * 0.92)

    def m_louvre(self, g):
        col = tone(g, self.s.base * 0.8)
        f = g.z if abs(g.n[1]) > 0.5 else g.y
        col[np.floor(f * g.D + 1e-4) % 3 != 0] *= 0.35
        return col

    def m_mesh(self, g):
        col = np.broadcast_to(rgb(40, 41, 40), g.P.shape).copy()
        col[(g.ix + g.iy) % 2 == 0] *= 0.55
        col[rim(g)] = self.s.base * 0.7
        return col

    # ── running gear, rotors, weapons ─────────────────────────────────────────
    def m_rotor(self, g):
        return tone(g, rgb(47, 48, 47))

    def m_tyre(self, g):
        if abs(g.n[0]) < 0.35:
            col = np.broadcast_to(rgb(33, 33, 35), g.P.shape).copy()
            across = abs(np.asarray(g.chart.eu)[0]) > 0.5
            i = g.ix if across else g.iy
            col[i % 4 == 0] *= 0.6
            return col
        return np.broadcast_to(rgb(42, 42, 44) if abs(g.n[0]) < 0.95 else rgb(38, 38, 40), g.P.shape).copy()

    def m_wheel(self, g):
        cy, cz = (g.y.min() + g.y.max()) / 2, (g.z.min() + g.z.max()) / 2
        r = np.hypot(g.y - cy, g.z - cz) / ((g.y.max() - g.y.min()) / 2 - PAD / g.D)
        th = np.arctan2(g.y - cy, g.z - cz) / (2 * np.pi)
        col = np.broadcast_to(rgb(98, 101, 98), g.P.shape).copy()
        col[(r > 0.5) & (r < 0.8) & (np.floor(th * 16) % 2 == 0)] = (30, 31, 32)
        col[r > 0.92] = (58, 60, 59)
        return col

    def m_pod(self, g):
        col = tone(g, self.s.pod if hasattr(self.s, 'pod') else rgb(74, 78, 62))
        for f in (0.12, 0.5, 0.88):
            z = lerp1(g.z.min(), g.z.max(), f)
            col[line(g.z, z, g.D)] *= 0.72
        return col

    def m_tubes(self, g):
        """Nineteen tubes: one, a ring of six and a ring of twelve."""
        cx, cy = (g.x.min() + g.x.max()) / 2, (g.y.min() + g.y.max()) / 2
        R = (g.x.max() - g.x.min()) / 2 - PAD / g.D
        col = np.broadcast_to(rgb(70, 73, 60), g.P.shape).copy()
        spots = [(0, 0)] + [(0.40 * np.cos(a), 0.40 * np.sin(a)) for a in np.arange(6) * np.pi / 3] \
            + [(0.78 * np.cos(a), 0.78 * np.sin(a)) for a in np.arange(12) * np.pi / 6 + np.pi / 12]
        for x, y in spots:
            r = np.hypot((g.x - cx) / R - x, (g.y - cy) / R - y)
            col[r < 0.175] = (104, 107, 92)
            col[r < 0.135] = (14, 14, 14)
        return col

    # ── inside ────────────────────────────────────────────────────────────────
    def m_well(self, g):
        col = tone(g, self.s.well if hasattr(self.s, 'well') else rgb(108, 110, 98))
        f = g.z if abs(g.n[2]) < 0.6 else g.x
        col[np.floor(f * g.D + 1e-4) % int(0.28 * g.D) == 0] *= 0.6
        if abs(g.n[1]) < 0.6:
            col[np.floor(g.y * g.D + 1e-4) % int(0.3 * g.D) == 0] *= 0.75
        col[rim(g)] *= 0.72
        return col

    def m_lining(self, g):
        col = np.broadcast_to(rgb(44, 46, 45) * light(g.n), g.P.shape).copy()
        f = g.z if abs(g.n[2]) < 0.6 else g.x
        col[np.floor(f * g.D + 1e-4) % int(0.34 * g.D) == 0] *= 0.72
        col[rim(g)] *= 0.8
        return col

    def m_floor(self, g):
        col = np.broadcast_to(rgb(50, 52, 51), g.P.shape).copy()
        col[(g.ix % 4 == 0) & (g.iy % 4 == 0)] *= 0.7
        return col

    def m_panel(self, g):
        col = np.broadcast_to(rgb(36, 37, 39) * light(g.n), g.P.shape).copy()
        if abs(g.n[2]) > 0.5 or g.n[1] > 0.5:         # rows of switches and small instruments
            i, j = g.ix // 5, g.iy // 5
            k = _hash(i.astype(np.int64), j.astype(np.int64), np.int64(int(g.z.mean() * 50)), 9)
            core = (g.ix % 5 > 1) & (g.iy % 5 > 1)
            col[core & (k > 0.55)] = (62, 64, 66)
            col[(g.ix % 5 == 2) & (g.iy % 5 == 2) & (k > 0.55)] = (150, 152, 148)
            col[(g.ix % 5 == 3) & (g.iy % 5 == 3) & (k > 0.93)] = (190, 120, 40)
        col[rim(g)] *= 0.7
        return col

    def m_mfd(self, g):
        """Screen pages, drawn in the screen's own rows and columns: 1 flight, 2 map, 3 sight, 4 stores."""
        kind = int(g.chart.mat[-1])
        w, h = g.chart.w - 2 * PAD, g.chart.h - 2 * PAD
        u = (g.ix - PAD + 0.5) / w
        v = (g.iy - PAD + 0.5) / h
        if np.asarray(g.chart.ev)[1] < 0:
            v = 1 - v
        if np.asarray(g.chart.eu)[0] > 0:             # the crew look forward: port is on their left
            u = 1 - u
        col = np.zeros(g.P.shape)
        col[:] = (8, 14, 14)
        green, x, y = rgb(84, 230, 120), u - 0.5, v - 0.5
        px, py = 1.0 / w, 1.0 / h
        if kind == 1:
            hz = y > 0.12 * x - 0.02
            col[hz] = (38, 92, 150)
            col[~hz] = (104, 74, 42)
            col[np.abs(y - 0.12 * x + 0.02) < py * 0.8] = (230, 232, 226)
            for k in (-0.26, -0.13, 0.11, 0.24):
                col[(np.abs(y - k - 0.12 * x) < py * 0.6) & (np.abs(x) < 0.12)] = (214, 216, 210)
            col[(np.abs(y) < py * 0.8) & (np.abs(x) > 0.08) & (np.abs(x) < 0.2)] = (240, 200, 50)
            col[(np.abs(x) > 0.40)] = (12, 18, 20)
            col[(np.abs(x) > 0.43) & (np.floor(v / py) % 4 == 0)] = green
        elif kind == 2:
            k = np.sin(u * 9 + 1.3 * np.sin(v * 6)) + np.cos(v * 8 - u * 3)
            col[:] = (28, 58, 40)
            col[k > 0.5] = (46, 82, 50)
            col[k < -0.9] = (26, 60, 92)
            col[np.abs(np.sin(u * 5) * 0.16 + y) < py * 0.7] = (196, 186, 120)
            r = np.hypot(x, y)
            col[np.abs(r - 0.3) < px * 0.6] = green
            col[(np.abs(x) < 0.06 * (1 - (y + 0.06) / 0.12)) & (np.abs(y) < 0.06)] = (240, 240, 236)
            for a, b in ((0.7, 0.75), (0.25, 0.68), (0.76, 0.33)):
                col[np.hypot(u - a, v - b) < 0.035] = (230, 60, 48)
        elif kind == 3:
            k = _hash((g.ix // 6).astype(np.int64), (g.iy // 3).astype(np.int64), np.int64(4), 2)
            col[:] = (np.where(v > 0.55, 92, 58) + 26 * k)[..., None]
            col[(np.abs(x) < px * 0.7) & (np.abs(y) > 0.05) & (np.abs(y) < 0.28)] = (232, 236, 230)
            col[(np.abs(y) < py * 0.7) & (np.abs(x) > 0.05) & (np.abs(x) < 0.28)] = (232, 236, 230)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    q, r = x * sx, y * sy
                    col[(q > 0.24) & (q < 0.34) & (np.abs(r - 0.33) < py * 0.8)] = green
                    col[(r > 0.23) & (r < 0.33) & (np.abs(q - 0.34) < px * 0.8)] = green
        else:
            col[(np.abs(y + 0.02) < 0.035) & (np.abs(x) < 0.4)] = (52, 60, 58)
            for a in (-0.36, -0.22, 0.22, 0.36):
                col[(np.abs(x - a) < 0.045) & (y < 0.04) & (y > -0.24)] = green * 0.8
            col[(np.abs(x) < 0.05) & (np.abs(y) < 0.36)] = (92, 100, 96)
            col[(y > 0.38) & (np.floor(u / px) % 6 < 4) & (np.abs(x) < 0.42) & (y < 0.43)] = green
        edge = (g.ix <= PAD) | (g.iy <= PAD) | (g.ix >= w + PAD - 1) | (g.iy >= h + PAD - 1)
        col[edge] = (16, 17, 18)
        return col


def lerp1(a, b, t):
    return a + (b - a) * t
