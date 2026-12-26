#!/usr/bin/env python3
"""
Draws the kill feed's silhouettes (textures/gui/kill/<weapon or vehicle>.png, 256 x 64, pointing
left: SBW mirrors them): missiles, torpedoes and vehicles from the side of their own models, bombs
and guns as drawings. A weapon's file is named after the end of its "Name" in
the vehicle data; a round of its own ("..._he") without a file shows the gun's.

Run:  python3 tools/missiles/make_kill_icons.py
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'preview'))
import render  # noqa: E402

ASSETS = os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles')
OUT = os.path.join(ASSETS, 'textures', 'gui', 'kill')
W, H, S = 256, 64, 4                                       # drawn at S times the size

MODELS = {                                                 # weapon -> projectile model
    "agm_114_hellfire": "hellfire_missile", "aim_92_stinger": "stinger_missile", "70mm_hydra_rocket": "hydra_rocket",
    "agm_86_alcm": "alcm_missile", "rim_116_ram": "rim_116_missile", "mk48_torpedo": "mk48_torpedo",
    "bgm_109_tomahawk": "tomahawk_missile", "rgm_184_nsm": "nsm_missile", "rim_162_essm": "rim_162_missile",
    "rim_174_sm6": "rim_174_missile", "rum_139_asroc": "vl_asroc_missile", "cps": "cps_missile",
}
VEHICLES = ["b_52h", "rah_66", "ah_64e", "bell_360", "yamato", "zumwalt", "virginia", "independence", "independence_strike", "gerald_r_ford", "jetski"]


def model(path, thick, nose):
    """White side view of a model with its shading, nose to the left, as large as fits; thin ones are fattened to stay readable."""
    tris, _, nrm = render.load(path, ("flare", "flame", "exhaust", "plume"))
    p = tris[:, :, [2, 1, 0]].astype(float) * (nose, 1, 1)     # z across, y up, x depth
    lo, hi = p.reshape(-1, 3).min(0), p.reshape(-1, 3).max(0)
    w, h = hi[0] - lo[0], hi[1] - lo[1]
    s = min((W - 12) / w, (H - 6) / h)
    sy = max(s, min(thick * H / h, s * 1.8)) if thick else s
    x = ((p[:, :, 0] - (lo[0] + hi[0]) / 2) * s + W / 2) * S
    y = (H / 2 - (p[:, :, 1] - (lo[1] + hi[1]) / 2) * sy) * S
    im = Image.new("LA", (W * S, H * S), (255, 0))
    d = ImageDraw.Draw(im)
    for i in np.argsort(-p[:, :, 2].mean(1)):               # far side first
        lit = 205 + 50 * max(0.0, float(nrm[i][1])) - 45 * max(0.0, -float(nrm[i][1]))
        d.polygon([(x[i][k], y[i][k]) for k in range(3)], fill=(int(lit), 255))
    return im


def drawing(paint):
    im = Image.new("LA", (W * S, H * S), (255, 0))
    d = ImageDraw.Draw(im)

    def box(x0, y0, x1, y1, tone=245):
        d.rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], fill=(tone, 255))

    def poly(pts, tone=245):
        d.polygon([(x * S, y * S) for x, y in pts], fill=(tone, 255))
    paint(box, poly)
    return im


def bomb(length, r, fins):
    def paint(box, poly):
        x0, x1, c = 128 - length / 2, 128 + length / 2, 32
        body = [(x0 + length * t, r * k) for t, k in ((0, .12), (.05, .45), (.13, .8), (.25, 1), (.5, 1), (.68, .82), (.82, .5), (1, .36))]
        poly([(x, c - q) for x, q in body] + [(x, c + q) for x, q in reversed(body)])
        box(x0 - 7, c - 2, x0 + 2, c + 2, 200)                                       # fuze
        for at in (.36, .56):
            box(x0 + length * at, c - r - 3, x0 + length * at + 6, c - r + 1, 200)    # lugs
        box(x0 + length * .25, c - r, x0 + length * .27, c + r, 170)                  # band
        for up in (-1, 1):
            poly([(x1 - length * .24, c + up * r * .5), (x1 - length * .10, c + up * fins), (x1 + 2, c + up * fins), (x1 + 2, c + up * r * .3)], 215)
        box(x1 - length * .20, c - 1.5, x1 + 2, c + 1.5, 170)
    return drawing(paint)


def turret(barrels, reach, calibre, house, sight=None, ribs=()):
    """Gun mount: ``barrels`` heights, ``reach`` = muzzle x, ``house`` = outline of the gunhouse."""
    def paint(box, poly):
        for y in barrels:
            box(reach, y - calibre / 2, 160, y + calibre / 2, 235)
            box(reach - 2, y - calibre / 2 - 1.5, reach + 8, y + calibre / 2 + 1.5, 210)
            box(reach + (150 - reach) * .55, y - calibre / 2 - 1.5, 160, y + calibre / 2 + 1.5, 220)
        poly(house)
        for x0, y0, x1, y1 in ribs:
            box(x0, y0, x1, y1, 185)
        if sight:
            box(*sight, 215)
    return drawing(paint)


def shell_belt(n, length, r):
    """Machine gun fire: a few rounds of its belt."""
    def paint(box, poly):
        for i in range(n):
            y = 32 + (i - (n - 1) / 2) * (2 * r + 3)
            x = 128 - length / 2 + (i % 2) * 6
            poly([(x, y), (x + length * .10, y - r * .55), (x + length * .24, y - r * .8), (x + length * .24, y + r * .8), (x + length * .10, y + r * .55)], 205)
            poly([(x + length * .25, y - r * .8), (x + length * .34, y - r), (x + length, y - r), (x + length, y + r), (x + length * .34, y + r), (x + length * .25, y + r * .8)])
            box(x + length * .95, y - r, x + length * .97, y + r, 170)
    return drawing(paint)


def rotary(barrel, reach, r, body):
    """Gatling gun: bundle of barrels with its clamps, then the receiver and feed."""
    def paint(box, poly):
        for y in (-r, -r / 3, r / 3, r):
            box(reach, 32 + y - barrel / 2, 165, 32 + y + barrel / 2, 240 if abs(y) < r else 215)
        for x in (reach + 8, reach + 48, 140):
            box(x, 32 - r - 3, x + 6, 32 + r + 3, 225)
        poly(body)
    return drawing(paint)


def drawings():
    ship = [(128, 22), (150, 10), (222, 10), (236, 24), (236, 56), (122, 56)]
    yield "20mm_cannon", rotary(4, 22, 7, [(160, 18), (196, 18), (206, 8), (232, 8), (232, 44), (206, 50), (160, 46)])
    yield "xm915_20mm", rotary(5, 34, 6, [(160, 20), (186, 20), (198, 12), (226, 12), (226, 50), (198, 50), (186, 44), (160, 44)])
    yield "m230_30mm", drawing(lambda box, poly: (box(10, 28, 132, 34, 235), box(10, 25, 28, 37, 215), box(74, 26, 80, 36, 200), box(120, 24, 140, 38, 215),
        poly([(138, 18), (206, 18), (222, 24), (240, 24), (240, 42), (222, 46), (138, 46)]), box(150, 46, 186, 58, 205), box(160, 10, 200, 18, 205), box(138, 32, 240, 34, 185)))
    yield "phalanx_20mm", drawing(lambda box, poly: ([box(20, 33 + y, 130, 36 + y, 240 - 12 * (y % 2)) for y in (-6, -2, 2, 6)], box(26, 25, 32, 44, 215), box(88, 24, 95, 45, 215),
        poly([(128, 22), (196, 22), (196, 48), (128, 48)]), poly([(146, 22), (146, 10), (152, 4), (160, 2), (172, 2), (180, 4), (186, 10), (186, 22)], 225),
        poly([(150, 48), (182, 48), (190, 62), (142, 62)], 210), box(146, 20, 186, 23, 175)))
    yield "mk38_25mm", drawing(lambda box, poly: (box(12, 26, 136, 31, 235), box(8, 24, 26, 33, 210), box(84, 23, 136, 34, 220), poly([(130, 16), (206, 16), (220, 24), (220, 42), (130, 42)]),
        box(150, 6, 178, 16, 215), poly([(146, 42), (200, 42), (212, 62), (134, 62)], 210), box(130, 40, 220, 42, 175)))
    yield "b52_tail_gun", rotary(5, 40, 9, [(160, 14), (190, 14), (214, 6), (240, 6), (240, 58), (214, 58), (190, 50), (160, 50)])
    yield "50_cal_gun", drawing(lambda box, poly: (box(14, 27, 60, 31, 235), box(10, 25, 20, 33, 210), box(60, 24, 130, 34, 225),
        [box(x, 24, x + 4, 34, 180) for x in range(68, 126, 12)], box(130, 20, 214, 42), box(214, 24, 240, 30, 215), box(214, 34, 240, 40, 215),
        box(150, 42, 186, 60, 205), poly([(126, 42), (146, 42), (136, 62), (108, 62)], 215)))
    yield "mk110_57mm", turret([28], 16, 6, [(116, 26), (140, 8), (214, 8), (232, 22), (232, 58), (110, 58)], ribs=[(110, 50, 232, 52), (170, 8, 172, 50)])
    yield "mk46_30mm", turret([32], 26, 5, [(122, 24), (146, 14), (220, 14), (230, 26), (230, 54), (122, 54)], (178, 4, 206, 14), [(122, 46, 230, 48), (160, 14, 162, 46)])
    yield "ags_155", turret([30], 8, 8, [(112, 32), (152, 6), (226, 6), (246, 58), (104, 58)], ribs=[(104, 50, 246, 52)])
    main = [(108, 26), (132, 12), (226, 10), (246, 20), (246, 48), (236, 50), (236, 60), (120, 60), (120, 50), (106, 48)]
    yield "type94_46cm", turret([28, 36], 6, 7, main, (196, 2, 238, 16), [(106, 47, 246, 49)])
    yield "type3_155mm", turret([26, 34], 18, 4.5, [(118, 24), (142, 12), (214, 12), (230, 24), (230, 48), (222, 50), (222, 58), (128, 58), (128, 50), (116, 46)], (176, 5, 208, 14), [(116, 46, 230, 48)])
    yield "type89_127mm", turret([20, 30], 34, 6, [(124, 14), (150, 6), (206, 6), (214, 18), (214, 44), (196, 46), (208, 60), (134, 60), (144, 46), (124, 44)], ribs=[(124, 43, 214, 45)])
    yield "type96_25mm", turret([14, 24, 34], 26, 3.5, [(140, 8), (178, 8), (190, 40), (178, 42), (196, 60), (132, 60), (150, 42), (138, 40)], (180, 18, 226, 24), [(138, 38, 190, 40)])
    yield "mk_82_bomb", bomb(168, 13, 19)
    yield "mk_84_bomb", bomb(204, 21, 29)


def save(name, im):
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    a[..., 0] = np.where(a[..., 1] > 0, np.clip(a[..., 0], 120, 255), 255)
    lum, alpha = a[..., 0], a[..., 1]
    # colour bled into clear texels would show as a fringe under SBW's blending: scale it by the cover
    rgb = lum * alpha / 255
    Image.fromarray(np.dstack([rgb, rgb, rgb, alpha]).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for weapon, geo in MODELS.items():
        save(weapon, model(os.path.join(ASSETS, 'models', 'bedrock', 'projectile', geo + '.geo.json'), 0.55, 1))
    for v in VEHICLES:
        save(v, model(os.path.join(ASSETS, 'models', 'bedrock', 'vehicle', v + '.geo.json'), 0.6, 1))
    for name, im in drawings():
        save(name, im)


if __name__ == '__main__':
    main()
