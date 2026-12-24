"""
Draws the strike ship's 128x128 crate picture (superbwarfare:textures/vehicle_icon/container/
independence_strike.png): the model from the port bow like the normal ship's, with a missile
badge in the corner so the two crates can be told apart. Run after build_independence.py.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets')
MOD = os.path.join(ASSETS, 'warfare_vehicles')
shot = os.path.join(tempfile.mkdtemp(), 'view.png')
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'preview', 'render.py'),
                os.path.join(MOD, 'models', 'bedrock', 'vehicle', 'independence_strike.geo.json'),
                os.path.join(MOD, 'textures', 'bedrock', 'vehicle', 'independence.png'), shot, '30,35', '--size', '1024x1024'], check=True)
view = np.array(Image.open(shot).convert('RGBA'))
view[np.abs(view[..., :3].astype(int) - view[2, 2, :3]).sum(-1) < 6] = 0       # the plain background
ship = Image.fromarray(view)
ship = ship.crop(ship.getbbox())
ship = ship.resize((124, round(124 * ship.height / ship.width)), Image.LANCZOS)
icon = Image.new('RGBA', (128, 128))
icon.alpha_composite(ship, (2, 30))
badge = Image.open(os.path.join(MOD, 'textures', 'item', 'rgm_184_nsm.png')).convert('RGBA')
px = badge.load()
for y in range(32):
    for x in range(32):
        if (x < 11 and y < 9) or x + y >= 53:                                     # its role badge and size letter
            px[x, y] = (0, 0, 0, 0)
icon.alpha_composite(badge.resize((64, 64), Image.NEAREST), (2, 62))
icon.save(os.path.join(ASSETS, 'superbwarfare', 'textures', 'vehicle_icon', 'container', 'independence_strike.png'))
