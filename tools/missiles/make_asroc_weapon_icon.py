"""
Draws the VL-ASROC loadout icon (textures/gui/weapon/asroc.png, 300x64): a white side silhouette,
nose left, with the name bottom right (added by label_weapon_icons.py, so run that afterwards).
"""
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets',
                                    'warfare_vehicles', 'textures', 'gui', 'weapon', 'asroc.png'))
CY, R, NOSE, TAIL = 30, 7, 24, 214
WHITE = (255, 255, 255, 255)

im = Image.new("RGBA", (300, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
top = [(NOSE + 26 * (1 - math.cos(math.radians(a))), CY - R * math.sin(math.radians(a))) for a in range(0, 91, 10)]
top += [(TAIL - 5, CY - R), (TAIL, CY - 4)]
d.polygon(top + [(x, 2 * CY - y) for x, y in reversed(top)], fill=WHITE)
for s in (-1, 1):
    d.polygon([(TAIL - 20, CY + s * R), (TAIL - 14, CY + s * (R + 9)), (TAIL - 7, CY + s * (R + 9)), (TAIL - 7, CY + s * R)], fill=WHITE)
for x in (NOSE + 27, 132, 136):                              # nose cap, booster joint
    d.line([(x, CY - R), (x, CY + R)], fill=(0, 0, 0, 0))
im.save(OUT)
print("wrote", OUT)
