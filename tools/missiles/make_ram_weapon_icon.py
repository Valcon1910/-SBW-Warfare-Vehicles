"""
Draws the SeaRAM loadout icon (textures/gui/weapon/searam.png, 300x64): a white side silhouette,
nose left, with the name bottom right (added by label_weapon_icons.py, so run that afterwards).
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets',
                                    'warfare_vehicles', 'textures', 'gui', 'weapon', 'searam.png'))
CY, R, NOSE, TAIL = 30, 4, 40, 214
WHITE = (255, 255, 255, 255)

im = Image.new("RGBA", (300, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
top = [(NOSE, CY - 1), (NOSE + 3, CY - 2), (NOSE + 11, CY - 2), (NOSE + 28, CY - R), (TAIL - 3, CY - R), (TAIL, CY - 3)]
d.polygon(top + [(x, 2 * CY - y) for x, y in reversed(top)], fill=WHITE)
for s in (-1, 1):
    d.polygon([(NOSE + 22, CY + s * 3), (NOSE + 28, CY + s * 11), (NOSE + 32, CY + s * 11), (NOSE + 32, CY + s * R)], fill=WHITE)   # canards
    d.polygon([(TAIL - 16, CY + s * R), (TAIL - 10, CY + s * 15), (TAIL - 3, CY + s * 15), (TAIL - 3, CY + s * R)], fill=WHITE)
for x in (NOSE + 34, 98, 108):                              # section joints
    d.line([(x, CY - R), (x, CY + R)], fill=(0, 0, 0, 0))
im.save(OUT)
print("wrote", OUT)
