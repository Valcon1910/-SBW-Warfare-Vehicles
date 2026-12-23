#!/usr/bin/env python3
"""
Draws the weapon effect sprites (textures/particle/*.png) and their particle definitions
(particles/*.json): white smoke puffs, fire, and water spray, 32 x 32, tinted and scaled in game
(client/fx). Drawn as clumps of overlapping lobes, lit from above, on a 2-texel grid so
they sit with Minecraft's own pixel look.

Run:  python3 tools/effects/make_particles.py
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'main',
                                     'resources', 'assets', 'warfare_vehicles'))
N = 16                       # drawn at 16 and doubled


def lobes(rng, n, spread, r0, r1):
    y, x = np.mgrid[0:N, 0:N] + 0.5
    h = np.zeros((N, N))
    for _ in range(n):
        a, d = rng.random() * 2 * np.pi, rng.random() ** 0.5 * spread
        cx, cy, r = N / 2 + np.cos(a) * d, N / 2 + np.sin(a) * d, r0 + rng.random() * (r1 - r0)
        h = np.maximum(h, np.sqrt(np.clip(1 - ((x - cx) ** 2 + (y - cy) ** 2) / r ** 2, 0, None)) * r / r1)
    return h


def save(name, rgb, alpha):
    img = np.dstack([np.broadcast_to(np.asarray(rgb, float), (N, N, 3)), alpha * 255])
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").resize((32, 32), Image.NEAREST)
    im.save(os.path.join(ROOT, 'textures', 'particle', name + '.png'))


def main():
    os.makedirs(os.path.join(ROOT, 'textures', 'particle'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'particles'), exist_ok=True)
    rng = np.random.default_rng(11)
    names = {"plume": [], "fire": [], "spray": []}
    for i in range(6):                                          # smoke: soft-edged clumps with shaded undersides
        h = lobes(rng, 8, 4.2, 2.4, 4.6)
        gy = np.gradient(h)[0]
        shade = 226 + 26 * np.clip(gy * 2.2, -1, 1) + 10 * (rng.random((N, N)) - 0.5)
        a = np.clip(h * 1.5, 0, 1) ** 0.9
        a = np.round(a * 6) / 6
        save(f"plume_{i}", np.dstack([shade] * 3), a)
        names["plume"].append(f"plume_{i}")
    for i in range(4):                                          # fire: hot core, ragged edge
        h = lobes(rng, 9, 4.0, 2.0, 4.2)
        t = np.clip(h * 1.35, 0, 1)[..., None]
        col = np.array([255, 120, 40]) * (1 - t) + np.array([255, 244, 205]) * t
        save(f"fire_{i}", col, np.round(np.clip(h * 1.9, 0, 1) * 5) / 5)
        names["fire"].append(f"fire_{i}")
    for i in range(4):                                          # spray: scattered drops in a thin mist
        h = np.round(np.clip(lobes(rng, 9, 4.2, 2.0, 4.0) * 1.1, 0, 0.8) * 5) / 5
        drops = (rng.random((N, N)) > 0.9) * (np.hypot(*(np.mgrid[0:N, 0:N] - N / 2 + .5)) < 6.8)
        save(f"spray_{i}", [240, 247, 252], np.clip(np.maximum(h, drops * 0.95), 0, 1))
        names["spray"].append(f"spray_{i}")
    for p, sprites in names.items():
        with open(os.path.join(ROOT, 'particles', p + '.json'), 'w') as f:
            json.dump({"textures": [f"warfare_vehicles:{s}" for s in sprites]}, f, indent=2)
            f.write("\n")


if __name__ == '__main__':
    main()
