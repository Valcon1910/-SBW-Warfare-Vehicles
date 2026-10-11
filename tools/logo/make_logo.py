"""Mod logo (src/main/resources/logo.png): the Zumwalt (rendered from the mod's own model with
the scratch preview renderer, path given as argv[1]) with the RAH-66 (argv[3]) flying above it, over a title in an SBW-like style: chunky
orange / grey lettering with a dark drop shadow, white slanted panels and a cyan bracket."""
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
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
poly([(200, 150), (1000, 150), (950, 250), (150, 250)], WHITE)
poly([(450, 280), (1010, 280), (985, 330), (425, 330)], WHITE)
poly([(40, 860), (160, 740), (195, 740), (85, 860)], CYAN, shadow=False)
poly([(40, 860), (85, 860), (120, 895), (75, 895)], CYAN, shadow=False)


def title(text, x, y, size, colour):
    f = ImageFont.truetype(FONT, size)
    d.text((x + 9, y + 9), text, font=f, fill=SHADOW)
    d.text((x, y), text, font=f, fill=colour, stroke_width=3, stroke_fill=colour)


# the ship, cropped to its pixels, across the top
def place(path, width, x, y):
    pic = Image.open(path).convert("RGBA")
    pic = pic.crop(pic.getbbox())
    k = width / pic.width
    pic = pic.resize((int(pic.width * k), int(pic.height * k)), Image.LANCZOS)
    shade = Image.new("RGBA", pic.size, SHADOW + (0,))
    shade.putalpha(pic.getchannel("A").point(lambda a: a * 0.6))
    img.alpha_composite(shade, (x + 10, y + 10))
    img.alpha_composite(pic, (x, y))


ship = Image.open(sys.argv[1]).convert("RGBA")
ship = ship.crop(ship.getbbox())
k = 900 / ship.width
ship = ship.resize((int(ship.width * k), int(ship.height * k)), Image.LANCZOS)
shade = Image.new("RGBA", ship.size, SHADOW + (0,))
shade.putalpha(ship.getchannel("A").point(lambda a: a * 0.6))
x, y = (W - ship.width) // 2, 170
img.alpha_composite(shade, (x + 10, y + 10))
img.alpha_composite(ship, (x, y))
place(sys.argv[3], 430, 30, 20)
d = ImageDraw.Draw(img)
title("Warfare", 60, 560, 200, ORANGE)
title("Vehicles", 130, 770, 175, GREY)

img.save(sys.argv[2])
print("wrote", sys.argv[2])
