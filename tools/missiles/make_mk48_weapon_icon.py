"""
Draws the Virginia's torpedo loadout icon (textures/gui/weapon/mk48.png, 300x64) in the style of
the Zumwalt's: a white side silhouette, nose left, with the name bottom right (added by
label_weapon_icons.py, so run that afterwards).
"""
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets',
                                    'warfare_vehicles', 'textures', 'gui', 'weapon', 'mk48.png'))
W, H = 300, 64
CY, R = 30, 8                     # body axis and radius (px)
NOSE, TAIL = 34, 178              # x of the nose tip and the tail end


def outline():
    top = []
    for a in range(0, 91, 10):                                   # blunt rounded nose
        t = math.radians(a)
        top.append((NOSE + R * 0.9 * (1 - math.cos(t)), CY - R * (0.35 + 0.65 * math.sin(t))))
    top += [(TAIL - 22, CY - R), (TAIL - 6, CY - R * 0.62), (TAIL, CY - R * 0.4)]
    return top + [(x, 2 * CY - y) for x, y in reversed(top)]


im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.polygon(outline(), fill=(255, 255, 255, 255))
d.rectangle([TAIL - 14, CY - R - 2, TAIL - 3, CY + R + 2], fill=(255, 255, 255, 255))     # pump-jet shroud
for s in (-1, 1):                                                                        # fins in the shroud
    d.polygon([(TAIL - 20, CY + s * R * 0.7), (TAIL - 12, CY + s * (R + 5)), (TAIL - 8, CY + s * (R + 5)),
               (TAIL - 10, CY + s * R * 0.7)], fill=(255, 255, 255, 255))
im.save(OUT)
print("wrote", OUT)
