"""Mod artwork, in an SBW-like style (chunky chamfered block letters with deep drop shadows,
white slanted panels, cyan brackets, an orange tag, hazard stripes); none of SBW's art is used.

    python3 make_logo.py <renders dir> <out dir>

writes
  logo.png         1024x1024 icon: the Zumwalt and the RAH-66 facing off over the sea at dusk,
                   a missile climbing from the ship as the helicopter drops flares, and the title
  logo_text.png    the title alone on a transparent background
  banner.png       1920x640 description banner with all the vehicles (Zumwalt, RAH-66, jet ski)

The renders dir holds transparent renders of the mod's own models, made with the scratch
preview renderer (not in the repo):
  zumwalt.png  c:-1300,330,-1900:0,110,-250:42   2000x1300
  rah66.png    c:230,70,-330:0,32,0:40           1600x1200
  jetski.png   c:85,38,-95:0,12,0:40             1600x1200
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2                                    # everything is drawn at 2x and scaled down
ORANGE = (255, 190, 72)
GREY = (163, 163, 163)
SHADOW = (40, 44, 54)
WHITE, CYAN = (238, 238, 238), (102, 248, 255)
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"


class Canvas:
    def __init__(self, w, h, transparent=False):
        self.w, self.h = w, h
        self.img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0 if transparent else 255))
        self.rnd = random.Random(1000)

    def layer(self):
        return Image.new("RGBA", self.img.size, (0, 0, 0, 0))

    def add(self, im, xy=(0, 0), blur=0):
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur * S))
        self.img.alpha_composite(im, (int(xy[0] * S), int(xy[1] * S)))

    @property
    def draw(self):
        return ImageDraw.Draw(self.img)

    def save(self, path, rgb=True):
        out = self.img.resize((self.w, self.h), Image.LANCZOS)
        (out.convert("RGB") if rgb else out).save(path)
        print("wrote", path)


def sc(*v):
    return [int(round(x * S)) for x in v]


# ── scenery ────────────────────────────────────────────────────────────────────

def ramp(stops, yy):
    out = np.zeros(yy.shape + (3,), np.float32)
    for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
        t = np.clip((yy - y0) / (y1 - y0), 0, 1)[..., None]
        m = ((yy >= y0) & (yy <= y1))[..., None]
        out = np.where(m, np.array(c0) + (np.array(c1) - np.array(c0)) * t, out)
    return out


def dusk(c, horizon, sun, sun_r=46):
    """Dusk sky over the sea: warm glow on the horizon round the sun, a glitter path under it
    and faint wave lines."""
    W, H = c.img.size
    y = np.broadcast_to((np.arange(H)[:, None] / S), (H, W))
    x = np.broadcast_to((np.arange(W)[None, :] / S), (H, W))
    sky = ramp([(0, (18, 26, 46)), (horizon * 0.42, (44, 60, 92)), (horizon * 0.77, (128, 104, 112)),
                (horizon, (246, 168, 92))], y)
    sea = ramp([(horizon, (58, 72, 96)), (horizon + (c.h - horizon) * 0.25, (24, 40, 60)),
                (c.h, (8, 16, 26))], y)
    col = np.where((y < horizon)[..., None], sky, sea)
    d = np.hypot((x - sun[0]) / 1.6, y - sun[1])
    glow = np.exp(-(d / (sun_r * 4.6)) ** 2)[..., None]
    col = col + glow * np.array([120, 70, 20]) * np.where(y < horizon + 4, 1.0, 0.55)[..., None]
    px = np.empty((H, W, 4), np.uint8)
    px[..., :3] = np.clip(col, 0, 255)
    px[..., 3] = 255
    c.img = Image.fromarray(px, "RGBA")
    c.draw.ellipse(sc(sun[0] - sun_r, sun[1] - sun_r, sun[0] + sun_r, sun[1] + sun_r), fill=(255, 226, 160, 255))
    g_l = c.layer()
    g = ImageDraw.Draw(g_l)
    bottom = c.h - 20
    for _ in range(int(260 * c.w / 1024)):
        yy = c.rnd.uniform(horizon + 4, bottom)
        t = (yy - horizon) / (bottom - horizon)
        w = 40 + 260 * t
        x0 = sun[0] + c.rnd.gauss(0, w * 0.45)
        ln = c.rnd.uniform(6, 22) * (1 + 2 * t)
        g.line(sc(x0 - ln, yy, x0 + ln, yy), fill=(255, 196, 120, int(200 * (1 - t) ** 1.4)), width=S * (1 + int(2 * t)))
    for _ in range(int(340 * c.w / 1024)):
        yy = c.rnd.uniform(horizon + 6, bottom)
        t = (yy - horizon) / (bottom - horizon)
        x0 = c.rnd.uniform(-20, c.w + 20)
        ln = c.rnd.uniform(10, 40) * (1 + 2.5 * t)
        g.line(sc(x0, yy, x0 + ln, yy), fill=(150, 180, 210, int(40 + 30 * t)), width=S)
    c.add(g_l, blur=0.6)


def seeker_ring(c, cx, cy, r):
    l = c.layer()
    h = ImageDraw.Draw(l)
    h.ellipse(sc(cx - r, cy - r, cx + r, cy + r), outline=CYAN + (70,), width=3 * S)
    h.ellipse(sc(cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62), outline=CYAN + (45,), width=2 * S)
    for a in range(0, 360, 45):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        r0, r1 = (r - 22, r + 10) if a % 90 == 0 else (r - 10, r + 4)
        h.line(sc(cx + ca * r0, cy + sa * r0, cx + ca * r1, cy + sa * r1), fill=CYAN + (90,), width=3 * S)
    c.add(l)


def vignette(c, strength=0.55):
    W, H = c.img.size
    yy, xx = np.mgrid[0:H, 0:W]
    v = np.clip(1 - strength * 2.2 * (np.hypot(xx / W - 0.5, yy / H - 0.5) - 0.35).clip(0), 0, 1)
    arr = np.array(c.img).astype(np.float32)
    arr[..., :3] *= v[..., None]
    c.img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


# ── vehicles ───────────────────────────────────────────────────────────────────

def picture(path, width):
    pic = Image.open(path).convert("RGBA")
    pic = pic.crop(pic.getbbox())
    k = width * S / pic.width
    return pic.resize((int(pic.width * k), int(pic.height * k)), Image.LANCZOS)


def afloat(c, pic, wl, x, y, refl_len=60, refl_alpha=0.28):
    """Composite ``pic`` at (x, y) cut at its waterline ``wl`` (per-column row, 2x px), with a
    faint blurred reflection and a foam line along the cut; returns the hull's left/right x."""
    a = np.array(pic).astype(np.int32)
    rows = np.arange(a.shape[0])[:, None]
    above = a.copy()
    above[..., 3] = np.where(rows < wl[None, :], a[..., 3], 0)
    n_max = refl_len * S
    refl = np.zeros((a.shape[0] + n_max, a.shape[1], 4), np.int32)
    for col in range(a.shape[1]):
        w = min(int(wl[col]), a.shape[0])
        n = min(w, n_max)
        if n > 0:
            refl[w:w + n, col] = above[w - n:w, col][::-1]
    rr = np.arange(refl.shape[0])[:, None]
    fade = np.clip(1 - (rr - wl[None, :]) / n_max, 0, 1)
    refl[..., 3] = (refl[..., 3] * fade * refl_alpha).astype(np.int32)
    c.add(Image.fromarray(refl.astype(np.uint8), "RGBA"), (x, y), blur=2)
    foam = c.layer()
    f = ImageDraw.Draw(foam)
    cols = np.where((above[..., 3] > 0).any(axis=0))[0]
    for col in cols[::3 * S]:
        yy = wl[col] / S + y
        f.line(sc(x + col / S, yy, x + col / S + 4, yy), fill=(240, 248, 255, 150), width=2 * S)
    c.add(foam, blur=0.7)
    c.add(Image.fromarray(above.astype(np.uint8), "RGBA"), (x, y))
    return cols.min() / S + x, cols.max() / S + x


def ship(c, path, width, x, y):
    """The Zumwalt, cut at the top of its red underwater hull, with wake and bow wave."""
    pic = picture(path, width)
    a = np.array(pic).astype(np.int32)
    red = (a[..., 3] > 0) & (a[..., 0] > 22) & (a[..., 0] > a[..., 1] * 2.2) & (a[..., 0] > a[..., 2] * 2.2)
    first = np.full(a.shape[1], np.nan)
    for col in range(a.shape[1]):          # top of the red run at the bottom of each column
        ys = np.where(red[:, col])[0]
        if len(ys) < 3:
            continue
        i = len(ys) - 1
        while i > 0 and ys[i] - ys[i - 1] <= 3 * S:
            i -= 1
        first[col] = ys[i]
    good = np.where(~np.isnan(first))[0]
    for _ in range(4):                     # a straight waterline, ignoring struts and rudders
        k, b = np.polyfit(good, first[good], 1)
        good = good[np.abs(first[good] - (k * good + b)) < 8 * S]
    wl = k * np.arange(a.shape[1]) + b + 3 * S
    x_stern, x_bow = afloat(c, pic, wl, x, y)
    ys_ = wl[int((x_stern - x) * S)] / S + y
    yb = wl[min(int((x_bow - x) * S), len(wl) - 1)] / S + y
    foam = c.layer()
    f = ImageDraw.Draw(foam)
    for _ in range(70):                    # wake fanning out astern
        t = c.rnd.random()
        xw = x_stern - t * 260
        yw = ys_ + c.rnd.uniform(-1, 1) * (6 + t * 70) * 0.35 + t * 18
        ln = c.rnd.uniform(8, 26)
        f.line(sc(xw, yw, xw + ln, yw), fill=(235, 245, 255, int(170 * (1 - t))), width=2 * S)
    for _ in range(30):                    # bow wave
        ang = math.radians(c.rnd.uniform(15, 70))
        ln = c.rnd.uniform(10, 40)
        f.line(sc(x_bow - 6, yb, x_bow - 6 - math.cos(ang) * ln, yb - math.sin(ang) * ln * 0.3),
               fill=(245, 250, 255, 190), width=2 * S)
    c.add(foam, blur=0.7)
    return pic.width / S, pic.height / S


def missile(c, p0, p1, p2):
    """An interceptor climbing on a smoke trail from p0, curving through p1 to its head at p2."""
    pts = [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1])
           for t in np.linspace(0, 1, 140)]
    l = c.layer()
    d = ImageDraw.Draw(l)
    for _ in range(7):                     # launch smoke billowing off the deck
        rx, ry = p0[0] + c.rnd.uniform(-34, 34), p0[1] + c.rnd.uniform(-14, 6)
        rr = c.rnd.uniform(12, 24)
        d.ellipse(sc(rx - rr, ry - rr, rx + rr, ry + rr), fill=(214, 214, 218, 150))
    for i, (x0, y0) in enumerate(pts[:-6]):
        t = i / len(pts)
        rr = 14 - 10 * t + c.rnd.uniform(-1.5, 1.5)
        d.ellipse(sc(x0 - rr, y0 - rr, x0 + rr, y0 + rr), fill=(225, 225, 228, int(80 + 90 * t)))
    c.add(l, blur=3)
    hx, hy = pts[-1]
    l = c.layer()
    ImageDraw.Draw(l).ellipse(sc(hx - 26, hy - 26, hx + 26, hy + 26), fill=(255, 170, 60, 120))
    c.add(l, blur=9)
    dx, dy = pts[-1][0] - pts[-4][0], pts[-1][1] - pts[-4][1]
    k = math.hypot(dx, dy)
    c.draw.line(sc(hx - dx / k * 4, hy - dy / k * 4, hx + dx / k * 18, hy + dy / k * 18), fill=(240, 240, 240, 255), width=5 * S)
    c.draw.ellipse(sc(hx - 7, hy - 7, hx + 7, hy + 7), fill=(255, 236, 180, 255))


def heli(c, path, width, x, y, tilt=7):
    """The RAH-66 nose-down toward its target, with a warm rim light against the sky."""
    pic = picture(path, width).rotate(tilt, resample=Image.BICUBIC, expand=True)
    rim = Image.new("RGBA", pic.size, (255, 200, 140, 0))
    rim.putalpha(pic.getchannel("A").filter(ImageFilter.MaxFilter(5)).point(lambda v: v * 0.5))
    c.add(rim, (x, y), blur=3)
    c.add(pic, (x, y))
    return pic.width / S, pic.height / S


def flares(c, x, y, n=7, dx=14, dy=34):
    l = c.layer()
    d = ImageDraw.Draw(l)
    pts = [(x + i * dx + c.rnd.uniform(-6, 6), y + i * dy + i * i * 2) for i in range(n)]
    for i, (fx, fy) in enumerate(pts):
        d.line(sc(fx, fy, fx - 18 - i * 3, fy - 30), fill=(255, 240, 220, 120), width=4 * S)
        d.ellipse(sc(fx - 9, fy - 9, fx + 9, fy + 9), fill=(255, 150, 50, 150))
    c.add(l, blur=4)
    for fx, fy in pts:
        c.draw.ellipse(sc(fx - 4, fy - 4, fx + 4, fy + 4), fill=(255, 250, 230, 255))


def jetski(c, path, width, x, y):
    """The jet ski planing toward the left, its hull cut at the water, rooster tail astern."""
    pic = picture(path, width)
    w_, h_ = pic.size
    cols = np.arange(w_)
    wl = (0.80 + (0.70 - 0.80) * cols / w_) * h_          # bow (left) sits lower than the stern
    l = c.layer()
    d = ImageDraw.Draw(l)
    sx, sy = x + w_ / S * 0.97, y + h_ / S * 0.66
    for _ in range(160):                    # rooster tail thrown up and back from the stern
        t = c.rnd.random()
        px_ = sx + t * width * 1.3
        py_ = sy - math.sin(t * math.pi * 0.85) * width * 0.38 + c.rnd.gauss(0, 6 + 14 * t)
        rr = 3 + 9 * t
        d.ellipse(sc(px_ - rr, py_ - rr, px_ + rr, py_ + rr), fill=(240, 246, 255, int(200 * (1 - t) + 30)))
    for _ in range(40):                     # bow spray
        px_ = x + c.rnd.uniform(0.05, 0.4) * w_ / S
        py_ = y + wl[int((px_ - x) * S)] / S - c.rnd.uniform(0, 16)
        rr = c.rnd.uniform(2, 6)
        d.ellipse(sc(px_ - rr, py_ - rr, px_ + rr, py_ + rr), fill=(240, 246, 255, 170))
    c.add(l, blur=1.2)
    afloat(c, pic, wl, x, y, refl_len=30, refl_alpha=0.22)


# ── lettering and SBW-style trim ───────────────────────────────────────────────

# The lettering follows how SBW's logo letters are built: a big capital first letter with
# slanted strokes, then squared lowercase letters about half its height, all in one thick
# monoline stroke with slightly rounded outer corners and sharp inside corners; a thin dark drop
# shadow down-right, no outline; cyan dots along the baseline between some letters. Sizes are
# in units of the stroke width.
STROKE, GAP, SPACE = 1.0, 1.1, 0.38
X_ROWS = [1, 0.72, 1, 0.72, 1]                    # x-height rows: bar, gap, bar, gap, bar
X_H = sum(X_ROWS)                                 # 4.7
CAP = 8.6                                         # capital / ascender height
ASC_ROWS = [1, CAP - X_H - 1 - 1 - 0.85, 1, 0.85]  # ascender: top bar, rise, dot, gap
LOWER = {     # (column widths, ascender rows, x-height rows)
    "a": ([1, GAP, 1], None, ["###", "..#", "###", "#.#", "###"]),
    "r": ([1, GAP, 1], None, ["###", "#..", "#..", "#..", "#.."]),
    "e": ([1, GAP, 1], None, ["###", "#.#", "###", "#..", "###"]),
    "c": ([1, GAP, 1], None, ["###", "#..", "#..", "#..", "###"]),
    "s": ([1, GAP, 1], None, ["###", "#..", "###", "..#", "###"]),
    "f": ([0.8, 1, 1.1], [".##", ".#.", ".#.", ".#."], ["###", ".#.", ".#.", ".#.", ".#."]),
    "h": ([1, GAP, 1], ["#..", "#..", "#..", "#.."], ["###", "#.#", "#.#", "#.#", "#.#"]),
    "i": ([1], [".", ".", "#", "."], ["#", "#", "#", "#", "#"]),
    "l": ([1], ["#", "#", "#", "#"], ["#", "#", "#", "#", "#"]),
}
CAPS = {      # slanted-stroke capitals: (width, quads)
    "W": (8.4, [[(0, 0), (1.35, 0), (2.95, CAP), (1.6, CAP)],
                [(1.6, CAP), (2.95, CAP), (4.85, 2.2), (3.55, 2.2)],
                [(3.55, 2.2), (4.85, 2.2), (6.8, CAP), (5.45, CAP)],
                [(5.45, CAP), (6.8, CAP), (8.4, 0), (7.05, 0)]]),
    "V": (6.4, [[(0, 0), (1.4, 0), (3.9, CAP), (2.5, CAP)],
                [(2.5, CAP), (3.9, CAP), (6.4, 0), (5.0, 0)]]),
}


def glyph_width(ch):
    return CAPS[ch][0] if ch in CAPS else sum(LOWER[ch][0])


def word_mask(text, u, dots=()):
    """Mask (2x) of ``text`` at ``u`` px per stroke unit, plus a mask of cyan baseline dots
    after the letters whose indices are in ``dots``."""
    widths = [glyph_width(ch) for ch in text]
    total = sum(widths) + SPACE * (len(text) - 1)
    k = u * S
    W, H = int(total * k) + 4, int((CAP + 1.6) * k) + 4
    m = Image.new("L", (W, H), 0)
    dm = Image.new("L", (W, H), 0)
    md, dd = ImageDraw.Draw(m), ImageDraw.Draw(dm)
    x0 = 0.0
    for idx, (ch, w) in enumerate(zip(text, widths)):
        if ch in CAPS:
            for quad in CAPS[ch][1]:
                md.polygon([((x0 + qx) * k, qy * k) for qx, qy in quad], fill=255)
        else:
            colw, asc, xr = LOWER[ch]
            xs = np.concatenate([[0], np.cumsum(colw)]) + x0
            def rows(pattern, heights, top):
                ys = np.concatenate([[0], np.cumsum(heights)]) + top
                for r, line in enumerate(pattern):
                    for q, v in enumerate(line):
                        if v == "#":
                            md.rectangle([xs[q] * k, ys[r] * k, xs[q + 1] * k - 1, ys[r + 1] * k - 1], fill=255)
            if asc:
                rows(asc, ASC_ROWS, 0)
            rows(xr, X_ROWS, CAP - X_H)
        if idx in dots:                                  # cyan dot / bar under the gap
            cx = x0 + w + SPACE / 2
            ln = 0.5 if idx % 2 else 1.6
            dd.rectangle([(cx - ln / 2) * k, (CAP + 0.55) * k, (cx + ln / 2) * k, (CAP + 1.25) * k], fill=255)
        x0 += w + SPACE
    # round the outer corners a little (morphological opening with a disc)
    from scipy import ndimage
    r = max(1, int(0.13 * k))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disc = xx * xx + yy * yy <= r * r
    arr = ndimage.binary_opening(np.array(m) > 127, structure=disc)
    darr = ndimage.binary_opening(np.array(dm) > 127, structure=disc)
    soft = lambda a: Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    return soft(arr), soft(darr)


def stamp(c, mask, x, y, fill, u, extra=None):
    """Flat-coloured letters over a thin dark drop shadow, down-right."""
    off = 0.3 * u * S
    sh = Image.new("RGBA", mask.size, SHADOW + (255,))
    sh.putalpha(mask)
    c.img.alpha_composite(sh, (int(x * S + off), int(y * S + off)))
    face = Image.new("RGBA", mask.size, fill + (255,))
    face.putalpha(mask)
    c.img.alpha_composite(face, (int(x * S), int(y * S)))
    if extra is not None:
        dsh = Image.new("RGBA", extra.size, SHADOW + (255,))
        dsh.putalpha(extra)
        c.img.alpha_composite(dsh, (int(x * S + off), int(y * S + off)))
        dot = Image.new("RGBA", extra.size, CYAN + (255,))
        dot.putalpha(extra)
        c.img.alpha_composite(dot, (int(x * S), int(y * S)))


def title(c, x1, y, u, x2=None):
    """"Warfare" (orange) over "Vehicles" (grey, with cyan baseline dots); line 1 starts at x1,
    line 2 at x2 (default: indented like SBW's second line). Returns the overall width."""
    m1, _ = word_mask("Warfare", u)
    m2, d2 = word_mask("Vehicles", u, dots=(0, 2, 3, 5))
    stamp(c, m1, x1, y, ORANGE, u)
    if x2 is None:
        x2 = x1 + 1.6 * u
    stamp(c, m2, x2, y + (CAP + 0.8) * u, GREY, u, d2)
    return max(m1.size[0], m2.size[0] + (x2 - x1) * S) / S


def panel(c, pts, fill=WHITE):
    c.draw.polygon(sc(*[v + 7 for v in pts]), fill=SHADOW + (255,))
    c.draw.polygon(sc(*pts), fill=fill + (255,))


def chevron(c, x, y, h, width=8):
    """Cyan "<" with a dot inside it, pointing left from (x, y) (its tip), ``h`` tall."""
    pts = [x + h * 0.5, y - h / 2, x, y, x + h * 0.5, y + h / 2]
    c.draw.line(sc(*[v + 4 for v in pts]), fill=SHADOW + (255,), width=width * S, joint="curve")
    c.draw.line(sc(*pts), fill=CYAN + (255,), width=width * S, joint="curve")
    r = width * 0.75
    c.draw.ellipse(sc(x + h * 0.38 - r + 4, y - r + 4, x + h * 0.38 + r + 4, y + r + 4), fill=SHADOW + (255,))
    c.draw.ellipse(sc(x + h * 0.38 - r, y - r, x + h * 0.38 + r, y + r), fill=CYAN + (255,))


def tag(c, x, y, text="SBW ADDON", size=30):
    font = ImageFont.truetype(FONT, size * S)
    tw = c.draw.textlength(text, font=font) / S
    w, h = tw + size * 1.0, size * 1.45
    c.draw.polygon(sc(x + 6 + h * 0.36, y + 6, x + 6 + w, y + 6, x + 6 + w - h * 0.36, y + 6 + h, x + 6, y + 6 + h),
                   fill=SHADOW + (255,))
    c.draw.polygon(sc(x + h * 0.36, y, x + w, y, x + w - h * 0.36, y + h, x, y + h), fill=ORANGE + (255,))
    c.draw.text(sc(x + (w - tw) / 2, y + h * 0.1), text, font=font, fill=(30, 30, 34, 255))


def hazard(c, y0, h=22):
    l = c.layer()
    d = ImageDraw.Draw(l)
    d.rectangle(sc(0, y0, c.w, y0 + h), fill=(26, 26, 30, 255))
    for x in range(-2 * h, c.w + 2 * h, 2 * h):
        d.polygon(sc(x, y0 + h, x + h, y0 + h, x + 2 * h, y0, x + h, y0), fill=ORANGE + (255,))
    c.add(l)


def dark_plate(c, pts, alpha=150):
    l = c.layer()
    ImageDraw.Draw(l).polygon(sc(*pts), fill=(6, 12, 20, alpha))
    c.add(l, blur=10)


# ── the three pieces ───────────────────────────────────────────────────────────

def missile_art(c, x, y, length, angle=-50):
    """White line-art missile (body, ogive nose, fins, exhaust) pointing at ``angle`` degrees,
    tail at (x, y): drawn like the white line-art pieces in SBW's logo."""
    l = Image.new("RGBA", c.img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(l)
    L, R = length, length * 0.075
    def P(px_, py_):                 # missile frame (along, across) -> canvas
        a = math.radians(angle)
        return ((x + px_ * math.cos(a) - py_ * math.sin(a)) * S, (y + px_ * math.sin(a) + py_ * math.cos(a)) * S)
    body = [P(0, -R), P(L * 0.78, -R), P(L * 0.9, -R * 0.7), P(L, 0), P(L * 0.9, R * 0.7), P(L * 0.78, R), P(0, R)]
    fins = [[P(0, -R), P(L * 0.16, -R), P(L * 0.04, -R * 3.0), P(-L * 0.04, -R * 3.0)],
            [P(0, R), P(L * 0.16, R), P(L * 0.04, R * 3.0), P(-L * 0.04, R * 3.0)],
            [P(L * 0.52, -R), P(L * 0.62, -R), P(L * 0.56, -R * 2.0), P(L * 0.5, -R * 2.0)],
            [P(L * 0.52, R), P(L * 0.62, R), P(L * 0.56, R * 2.0), P(L * 0.5, R * 2.0)]]
    w = int(0.22 * R * S)
    for poly in fins + [body]:       # shadow, then white outline with a grey inside
        d.polygon([(px_ + 8 * S, py_ + 8 * S) for px_, py_ in poly], fill=SHADOW + (255,))
    for poly in fins + [body]:
        d.polygon(poly, fill=WHITE + (255,))
    inner = [P(L * 0.04, -R * 0.45), P(L * 0.74, -R * 0.45), P(L * 0.74, R * 0.45), P(L * 0.04, R * 0.45)]
    d.polygon(inner, fill=(60, 64, 74, 255))
    for k_ in (0.3, 0.45):           # section lines
        d.line([P(L * k_, -R * 0.45), P(L * k_, R * 0.45)], fill=WHITE + (255,), width=w)
    flame = [P(0, -R * 0.6), P(-L * 0.2, 0), P(0, R * 0.6)]
    d.polygon(flame, fill=ORANGE + (255,))
    d.polygon([P(0, -R * 0.3), P(-L * 0.1, 0), P(0, R * 0.3)], fill=(255, 236, 180, 255))
    c.img.alpha_composite(l)


def dark_background(c):
    W, H = c.img.size
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx / W - 0.5, yy / H - 0.45)
    v = (30 - 22 * np.clip(d / 0.75, 0, 1))[..., None] * np.array([1.0, 1.04, 1.18])
    px = np.empty((H, W, 4), np.uint8)
    px[..., :3] = np.clip(v, 0, 255)
    px[..., 3] = 255
    c.img = Image.fromarray(px, "RGBA")


def icon(r, out):
    """Text-only icon on a dark background, with a line-art missile and SBW-style trim."""
    c = Canvas(1024, 1024)
    dark_background(c)
    u = 29
    x1, y = 44, 300
    x2 = 1024 - 40 - 27.4 * u
    missile_art(c, 600, 290, 380, angle=-48)
    title(c, x1, y, u, x2=x2)
    panel(c, [740, 352, 1000, 352, 984, 380, 724, 380])
    panel(c, [40, 860, 220, 860, 204, 888, 24, 888])
    chevron(c, x2 - 92, 760, 96, 10)
    tag(c, 44, 120, size=34)
    hazard(c, 1002, h=22)
    c.save(out)


def text_logo(out):
    u = 36
    c = Canvas(1220, 840, transparent=True)
    title(c, 40, 50, u, x2=40 + 2.4 * u)
    panel(c, [800, 92, 1180, 92, 1160, 128, 780, 128])
    panel(c, [40, 760, 130, 760, 112, 792, 22, 792])
    chevron(c, 14, 660, 92, 10)
    tag(c, 365, 100, size=34)
    c.save(out, rgb=False)


def banner(r, out):
    c = Canvas(1920, 640)
    dusk(c, 360, (1180, 335), sun_r=40)
    seeker_ring(c, 1340, 200, 140)
    sx, sy = 700, 160
    sw, sh = ship(c, f"{r}/zumwalt.png", 690, sx, sy)
    missile(c, (sx + sw * 0.63, sy + sh * 0.51), (sx + sw * 0.7, 60), (1420, 160))
    heli(c, f"{r}/rah66.png", 420, 1450, 30)
    flares(c, 1800, 160, n=5, dx=12, dy=28)
    jetski(c, f"{r}/jetski.png", 280, 1440, 470)
    dark_plate(c, [0, 0, 700, 0, 620, 640, 0, 640], alpha=170)
    u = 17
    title(c, 50, 150, u, x2=50 + 2.4 * u)
    panel(c, [300, 92, 600, 92, 584, 116, 284, 116])
    panel(c, [380, 540, 590, 540, 574, 564, 364, 564])
    chevron(c, 10, 430, 56, 6)
    tag(c, 40, 80, size=24)
    hazard(c, 622, h=18)
    vignette(c, 0.4)
    c.save(out)


if __name__ == "__main__":
    renders, outdir = sys.argv[1], sys.argv[2]
    icon(renders, os.path.join(outdir, "logo.png"))
    text_logo(os.path.join(outdir, "logo_text.png"))
    banner(renders, os.path.join(outdir, "banner.png"))
