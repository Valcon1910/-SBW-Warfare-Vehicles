"""
Draws a vehicle's 128x128 crate picture (superbwarfare:textures/vehicle_icon/container/<name>.png)
from its model, seen from above the port bow. Run after the model's build script.

    python3 tools/b52/make_crate_icon.py [view, 35,35] [name, b_52h]
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

NAME = sys.argv[2] if len(sys.argv) > 2 else 'b_52h'
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets')
MOD = os.path.join(ASSETS, 'warfare_vehicles')
shot = os.path.join(tempfile.mkdtemp(), 'view.png')
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'preview', 'render.py'),
                os.path.join(MOD, 'models', 'bedrock', 'vehicle', NAME + '.geo.json'),
                os.path.join(MOD, 'textures', 'bedrock', 'vehicle', NAME + '.png'), shot, sys.argv[1] if len(sys.argv) > 1 else '35,35', '--size', '1024x1024'], check=True)
view = np.array(Image.open(shot).convert('RGBA'))
view[np.abs(view[..., :3].astype(int) - view[2, 2, :3]).sum(-1) < 6] = 0       # the plain background
plane = Image.fromarray(view)
plane = plane.crop(plane.getbbox())
plane.thumbnail((124, 124), Image.LANCZOS)
icon = Image.new('RGBA', (128, 128))
icon.alpha_composite(plane, ((128 - plane.width) // 2, (128 - plane.height) // 2))
icon.save(os.path.join(ASSETS, 'superbwarfare', 'textures', 'vehicle_icon', 'container', NAME + '.png'))
