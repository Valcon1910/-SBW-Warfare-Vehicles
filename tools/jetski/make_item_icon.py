#!/usr/bin/env python3
"""
32x32 item icon for the jet ski (textures/item/jetski.png), in the 3D look of SBW's vehicle
items: a three-quarter render of the model (from the preview renderer, transparent
background) pixelated to icon size, with a reduced palette, a little extra contrast and a
dark outline round the silhouette. Also writes the 128x128 crate picture
(superbwarfare:textures/vehicle_icon/container/jetski.png).

Run:  python3 tools/jetski/make_item_icon.py RENDER.png
"""
import os
import sys

from PIL import Image, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets'))
ICON = os.path.join(RES, 'warfare_vehicles', 'textures', 'item', 'jetski.png')
CRATE = os.path.join(RES, 'superbwarfare', 'textures', 'vehicle_icon', 'container', 'jetski.png')
OUTLINE = (20, 22, 20, 255)


def square(im, pad):
    s = max(im.size) + pad
    sq = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    return sq


def main(render):
    im = Image.open(render).convert('RGBA')
    im = im.crop(im.getbbox())
    square(im, 16).resize((128, 128), Image.LANCZOS).save(CRATE)

    rgb = ImageEnhance.Contrast(ImageEnhance.Color(im.convert('RGB')).enhance(1.15)).enhance(1.2)
    im = Image.merge('RGBA', (*rgb.split(), im.split()[3]))
    small = square(im, 4).resize((30, 30), Image.BOX)
    alpha = small.split()[3].point(lambda a: 255 if a > 100 else 0)
    pal = small.convert('RGB').quantize(colors=20, method=Image.Quantize.MEDIANCUT).convert('RGB')
    small = Image.merge('RGBA', (*pal.split(), alpha))
    out = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    out.paste(small, (1, 1))
    px, src = out.load(), out.copy().load()
    for y in range(32):
        for x in range(32):
            if src[x, y][3] == 0 and any(0 <= x + a < 32 and 0 <= y + b < 32 and src[x + a, y + b][3]
                                         for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = OUTLINE
    out.save(ICON)
    print('wrote', ICON, 'and', CRATE)


if __name__ == '__main__':
    main(sys.argv[1])
