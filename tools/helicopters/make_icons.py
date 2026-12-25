"""
Draws both helicopters' 128x128 crate pictures (superbwarfare:textures/vehicle_icon/container/<id>.png),
seen from above the port bow, and their side views for the status display (vehicle_icon/<id>_icon.png,
from the kill feed's: run tools/missiles/make_kill_icons.py first).
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageOps

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets')
MOD = os.path.join(ASSETS, 'warfare_vehicles')


def crate(ident):
    shot = os.path.join(tempfile.mkdtemp(), 'view.png')
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'preview', 'render.py'),
                    os.path.join(MOD, 'models', 'bedrock', 'vehicle', ident + '.geo.json'),
                    os.path.join(MOD, 'textures', 'bedrock', 'vehicle', ident + '.png'), shot, '35,25', '--size', '1024x1024'], check=True)
    view = np.array(Image.open(shot).convert('RGBA'))
    view[np.abs(view[..., :3].astype(int) - view[2, 2, :3]).sum(-1) < 6] = 0       # the plain background
    heli = Image.fromarray(view)
    heli = heli.crop(heli.getbbox())
    heli.thumbnail((124, 124), Image.LANCZOS)
    icon = Image.new('RGBA', (128, 128))
    icon.alpha_composite(heli, ((128 - heli.width) // 2, (128 - heli.height) // 2))
    icon.save(os.path.join(ASSETS, 'superbwarfare', 'textures', 'vehicle_icon', 'container', ident + '.png'))


for ident in ('ah_64e', 'bell_360'):
    crate(ident)
    side = Image.open(os.path.join(MOD, 'textures', 'gui', 'kill', ident + '.png'))
    ImageOps.mirror(side).save(os.path.join(MOD, 'textures', 'vehicle_icon', ident + '_icon.png'))
