"""
Relabels the ships' missile loadout icons (textures/gui/weapon/*.png, 300x64) with each
missile's full name, bottom right like SBW's own icons. The silhouette above is kept; the old
label (the box right of LABEL_LEFT, below LABEL_TOP) is cleared first.
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets',
                                    'warfare_vehicles', 'textures', 'gui', 'weapon'))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
NAMES = {"essm": "RIM-162 ESSM", "sm6": "RIM-174 SM-6", "tomahawk": "BGM-109 TOMAHAWK",
         "cps": "CPS HYPERSONIC", "mk48": "MK 48 ADCAP", "asroc": "RUM-139 VL-ASROC",
         "searam": "RIM-116 RAM", "nsm": "RGM-184 NSM", "alcm": "AGM-86B ALCM", "hellfire": "AGM-114 HELLFIRE"}
LABEL_TOP, LABEL_LEFT = 48, 120   # old label box (the Tomahawk wing hangs below, further left)
SIZE = 14

for key, name in NAMES.items():
    path = os.path.join(DIR, key + ".png")
    im = Image.open(path).convert("RGBA")
    px = im.load()
    for y in range(LABEL_TOP, im.height):
        for x in range(LABEL_LEFT, im.width):
            px[x, y] = (0, 0, 0, 0)
    font = ImageFont.truetype(FONT, SIZE)
    d = ImageDraw.Draw(im)
    l, t, r, b = d.textbbox((0, 0), name, font=font)
    d.text((im.width - 4 - (r - l) - l, im.height - 1 - b), name, font=font, fill=(255, 255, 255, 255))
    im.save(path)
    print("labelled", path, name)
