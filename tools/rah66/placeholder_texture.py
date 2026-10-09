#!/usr/bin/env python3
"""Flat-colour placeholder texture used until the real texture (stage 5)."""
import os
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from parts import SWATCH_NAMES  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), '..', '..',
                   'src/main/resources/assets/warfare_vehicles/textures/bedrock/vehicle/rah_66.png')
COLOURS = {
    "hull": (90, 94, 82), "canopy": (40, 62, 74), "well": (28, 30, 28), "metal": (72, 74, 76),
    "rubber": (24, 24, 24), "missile": (86, 92, 62), "lens": (30, 52, 92), "rotor": (54, 56, 54),
    "seeker": (160, 160, 150), "hub": (78, 80, 78), "radar": (96, 98, 90), "light": (220, 40, 40),
    "glass": (120, 150, 165, 90), "frame": (58, 61, 54), "seat": (46, 48, 42), "interior": (52, 54, 56),
    "panel": (30, 31, 33), "screen": (40, 120, 70), "stick": (20, 20, 20), "navRed": (230, 30, 30),
    "navGreen": (30, 220, 70), "navWhite": (240, 240, 230),
}
im = Image.new('RGBA', (512, 512), COLOURS["hull"] + (255,))
d = ImageDraw.Draw(im)
for i, name in enumerate(SWATCH_NAMES):
    c = COLOURS[name]
    x, y = i % 16 * 32, i // 16 * 32
    d.rectangle([x, y, x + 31, y + 31], fill=c if len(c) == 4 else c + (255,))
im.save(OUT)
print("wrote", os.path.relpath(OUT))
