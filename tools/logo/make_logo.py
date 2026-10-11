"""Mod logo (src/main/resources/logo.png): the Zumwalt (rendered from the mod's own model with
the scratch preview renderer, path given as argv[1]) over a title in an SBW-like style: chunky
orange / grey lettering with a dark drop shadow, white slanted panels and a cyan bracket."""
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 560
ORANGE, GREY, SHADOW = (255, 190, 72), (160, 160, 160), (70, 70, 70)
WHITE, CYAN = (236, 236, 236), (102, 248, 255)
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"

img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)


def poly(pts, fill, shadow=True):
    if shadow:
        d.polygon([(x + 8, y + 8) for x, y in pts], fill=SHADOW)
    d.polygon(pts, fill=fill)


# slanted white panels behind the ship, cyan bracket on the left
poly([(330, 40), (1000, 40), (960, 120), (290, 120)], WHITE)
poly([(560, 140), (1010, 140), (990, 180), (540, 180)], WHITE)
poly([(30, 470), (130, 370), (160, 370), (70, 470)], CYAN, shadow=False)
poly([(30, 470), (70, 470), (100, 500), (60, 500)], CYAN, shadow=False)


def title(text, x, y, size, colour):
    f = ImageFont.truetype(FONT, size)
    d.text((x + 9, y + 9), text, font=f, fill=SHADOW)
    d.text((x, y), text, font=f, fill=colour, stroke_width=3, stroke_fill=colour)


# the ship, cropped to its pixels, across the top
ship = Image.open(sys.argv[1]).convert("RGBA")
ship = ship.crop(ship.getbbox())
k = 680 / ship.width
ship = ship.resize((int(ship.width * k), int(ship.height * k)), Image.LANCZOS)
shade = Image.new("RGBA", ship.size, SHADOW + (0,))
shade.putalpha(ship.getchannel("A").point(lambda a: a * 0.6))
x, y = W - ship.width - 10, 0
img.alpha_composite(shade, (x + 10, y + 10))
img.alpha_composite(ship, (x, y))
d = ImageDraw.Draw(img)
title("Warfare", 40, 270, 140, ORANGE)
title("Vehicles", 150, 405, 125, GREY)
img.save(sys.argv[2])
print("wrote", sys.argv[2])
