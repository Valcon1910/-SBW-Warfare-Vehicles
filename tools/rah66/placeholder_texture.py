#!/usr/bin/env python3
"""Flat-colour placeholder texture used until the real texture (stage 5)."""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), '..', '..',
                   'src/main/resources/assets/warfare_vehicles/textures/bedrock/vehicle/rah_66.png')
COLOURS = {  # same order as parts.SWATCH
    "hull": (90, 94, 82), "canopy": (40, 62, 74), "well": (28, 30, 28), "metal": (72, 74, 76),
    "rubber": (24, 24, 24), "missile": (86, 92, 62), "lens": (30, 52, 92), "rotor": (54, 56, 54),
    "seeker": (160, 160, 150), "hub": (78, 80, 78), "radar": (96, 98, 90), "light": (220, 40, 40),
}
im = Image.new('RGBA', (512, 512), COLOURS["hull"] + (255,))
d = ImageDraw.Draw(im)
d.rectangle([128, 32, 255, 127], fill=COLOURS["canopy"] + (255,))     # stage-2 canopy uv (0.30, 0.10)
for i, c in enumerate(COLOURS.values()):
    d.rectangle([i * 32, 0, i * 32 + 31, 31], fill=c + (255,))
im.save(OUT)
print("wrote", os.path.relpath(OUT))
