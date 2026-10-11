#!/usr/bin/env python3
"""
128x128 crate picture for the jet ski (superbwarfare:textures/vehicle_icon/container/jetski.png):
a three-quarter render of the model (from the preview renderer, transparent background).
The jet ski is handed out as an SBW crate, which shows this picture with the water badge.

Run:  python3 tools/jetski/make_item_icon.py RENDER.png
"""
import os
import sys

from PIL import Image, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets'))
CRATE = os.path.join(RES, 'superbwarfare', 'textures', 'vehicle_icon', 'container', 'jetski.png')


def square(im, pad):
    s = max(im.size) + pad
    sq = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    return sq


def main(render):
    im = Image.open(render).convert('RGBA')
    im = im.crop(im.getbbox())
    square(im, 16).resize((128, 128), Image.LANCZOS).save(CRATE)

    print('wrote', CRATE)


if __name__ == '__main__':
    main(sys.argv[1])
