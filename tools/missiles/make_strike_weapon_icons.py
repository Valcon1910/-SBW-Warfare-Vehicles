"""
Draws the strike ship's and the B-52's missile loadout icons (textures/gui/weapon/nsm.png, hellfire.png and alcm.png,
300x64): white side silhouettes, nose left, with the name bottom right (added by
label_weapon_icons.py, so run that afterwards).
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets',
                                    'warfare_vehicles', 'textures', 'gui', 'weapon'))
CY, WHITE, CLEAR = 24, (255, 255, 255, 255), (0, 0, 0, 0)


def nsm(d):
    d.polygon([(38, CY + 1), (58, CY - 5), (84, CY - 8), (196, CY - 8), (208, CY - 5), (208, CY + 5), (196, CY + 8), (84, CY + 8), (56, CY + 5)], fill=WHITE)
    d.rectangle([(212, CY - 6), (238, CY + 6)], fill=WHITE)                                      # booster
    d.polygon([(118, CY + 8), (124, CY + 14), (156, CY + 14), (160, CY + 8)], fill=WHITE)         # intake
    d.polygon([(134, CY - 1), (154, CY + 2), (166, CY + 2), (158, CY - 1)], fill=CLEAR)           # wing root
    for s in (-1, 1):
        d.polygon([(188, CY + s * 7), (198, CY + s * 18), (207, CY + s * 18), (206, CY + s * 5)], fill=WHITE)
    for x in (62, 104, 176):
        d.line([(x, CY - 9), (x, CY + 8)], fill=CLEAR)


def hellfire(d):
    d.polygon([(52, CY - 3), (60, CY - 7), (76, CY - 9), (228, CY - 9), (228, CY + 9), (76, CY + 9), (60, CY + 7), (52, CY + 3)], fill=WHITE)
    for s in (-1, 1):
        d.polygon([(98, CY + s * 9), (106, CY + s * 14), (112, CY + s * 14), (112, CY + s * 9)], fill=WHITE)      # canards
        d.polygon([(190, CY + s * 9), (208, CY + s * 19), (225, CY + s * 19), (225, CY + s * 9)], fill=WHITE)
    for x in (76, 92, 122, 168):                         # seeker and section joints
        d.line([(x, CY - 9), (x, CY + 9)], fill=CLEAR)


def alcm(d):
    d.polygon([(30, CY + 2), (44, CY - 5), (66, CY - 9), (212, CY - 9), (238, CY - 5), (238, CY + 5), (212, CY + 9), (66, CY + 9), (44, CY + 6)], fill=WHITE)
    d.polygon([(186, CY - 9), (190, CY - 16), (214, CY - 16), (218, CY - 8)], fill=WHITE)         # intake
    d.polygon([(112, CY + 2), (150, CY + 2), (182, CY + 19), (168, CY + 19)], fill=WHITE)         # wing
    d.line([(110, CY + 1), (152, CY + 1), (166, CY + 9)], fill=CLEAR, width=2)
    d.polygon([(214, CY - 7), (236, CY - 22), (246, CY - 22), (238, CY - 4)], fill=WHITE)         # fin
    for x in (66, 98, 176, 206):
        d.line([(x, CY - 10), (x, CY + 9)], fill=CLEAR)


for name, draw in (("nsm", nsm), ("hellfire", hellfire), ("alcm", alcm)):
    im = Image.new("RGBA", (300, 64), CLEAR)
    draw(ImageDraw.Draw(im))
    body = im.crop(im.getbbox())                         # sized to end clear of the ammunition counter
    body = body.resize((158, round(body.height * 158 / body.width)), Image.LANCZOS)
    im = Image.new("RGBA", (300, 64), CLEAR)
    im.alpha_composite(body, (24, CY - body.height // 2))
    im.save(os.path.join(OUT, name + ".png"))
    print("wrote", name)
