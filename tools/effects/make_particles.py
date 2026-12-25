#!/usr/bin/env python3
"""
Draws the weapon effect sprites (textures/particle/*.png) and their particle definitions
(particles/*.json): white smoke puffs, fire in six ages, water spray and a glow, 32 x 32, tinted and
scaled in game (client/fx). Drawn as clumps of overlapping lobes, lit from above.

Run:  python3 tools/effects/make_particles.py
"""
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'main',
                                     'resources', 'assets', 'warfare_vehicles'))
N = 32


def lobes(rng, n, spread, r0, r1, squash=1.0):
    """Height field of ``n`` overlapping round lobes about the middle."""
    y, x = np.mgrid[0:N, 0:N] + 0.5
    h = np.zeros((N, N))
    for _ in range(n):
        a, d = rng.random() * 2 * np.pi, rng.random() ** 0.5 * spread
        cx, cy, r = N / 2 + np.cos(a) * d, N / 2 + np.sin(a) * d * squash, r0 + rng.random() * (r1 - r0)
        h = np.maximum(h, np.sqrt(np.clip(1 - ((x - cx) ** 2 + (y - cy) ** 2) / r ** 2, 0, None)) * r / r1)
    return h


def billows(rng, spread, r0, r1):
    """Big lobes with smaller ones riding on them: a cauliflower head of smoke."""
    big = lobes(rng, 7, spread, r0, r1)
    small = lobes(rng, 34, spread + r1 * 0.55, r0 * 0.28, r1 * 0.36)
    return np.where(big > 0.05, big + 0.30 * small, 0.55 * small * (lobes(rng, 1, 0, r1 * 1.9, r1 * 1.9) > 0))


def round_off(a):
    """Nothing reaches the sprite's edge: a cut-off puff shows as a straight line."""
    y, x = np.mgrid[0:N, 0:N] + 0.5
    r = np.hypot(x - N / 2, y - N / 2) / (N / 2)
    return a * np.clip((0.98 - r) / 0.22, 0, 1)


def save(name, rgb, alpha):
    img = np.dstack([np.broadcast_to(np.asarray(rgb, float), (N, N, 3)), alpha * 255])
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(
        os.path.join(ROOT, 'textures', 'particle', name + '.png'))


def main():
    os.makedirs(os.path.join(ROOT, 'textures', 'particle'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'particles'), exist_ok=True)
    rng = np.random.default_rng(11)
    names = {"plume": [], "fire": [], "spray": [], "glow": []}
    for i in range(8):                                          # smoke: billows lit from above, thin at the rim
        h = billows(rng, 7.0, 4.6, 8.2)
        gy, gx = np.gradient(h)
        light = np.clip(gy * 3.4 + gx * 1.0, -1, 1)
        crease = np.clip(0.55 - h, 0, 1) * 34                   # the folds between the lobes are darker
        shade = 218 + 34 * light - crease + 7 * (rng.random((N, N)) - 0.5)
        # thinner toward the rim and in the folds, so a puff frays as it fades and never ends as a disc
        a = round_off(np.clip(h * 1.12 - 0.05 - crease / 34 * 0.22, 0, 1) ** 1.35)
        a *= 1 - 0.30 * lobes(rng, 9, 11, 1.6, 4.2) * rng.random()
        save(f"plume_{i}", np.dstack([shade] * 3), np.round(a * 14) / 14)
        names["plume"].append(f"plume_{i}")
    for i in range(6):                                          # fire over its life: hot ball, then torn, then wisps
        t = i / 5
        h = lobes(rng, 9 + 3 * i, 6.0 + 4.0 * t, 5.6 - 2.6 * t, 8.6 - 3.4 * t)
        holes = lobes(rng, 5 + 7 * i, 11, 1.5, 3.4)
        h = np.clip(h - (0.25 + 1.0 * t) * holes * (0.3 + t), 0, None)
        heat = np.clip(h * (1.5 - 0.75 * t), 0, 1)[..., None]
        cold, mid, hot = np.array([214, 70, 18]), np.array([255, 158, 52]), np.array([255, 246, 214])
        col = np.where(heat < 0.5, cold + (mid - cold) * heat * 2, mid + (hot - mid) * (heat * 2 - 1))
        a = round_off(np.clip(h * (2.4 - 0.7 * t), 0, 1))
        save(f"fire_{i}", col, np.round(a * 10) / 10)
        names["fire"].append(f"fire_{i}")
    for i in range(5):                                          # spray: scattered drops in a thin mist
        h = np.clip(billows(rng, 7.5, 3.6, 7.0) * 0.8, 0, 0.72)
        drops = np.zeros((N, N))
        for _ in range(26):
            a, d = rng.random() * 2 * np.pi, 4 + rng.random() * 9.5
            x, y = int(N / 2 + np.cos(a) * d), int(N / 2 + np.sin(a) * d)
            drops[y:y + (2 if d < 9 else 1), x] = 1
        save(f"spray_{i}", [240, 247, 252], np.clip(np.maximum(round_off(np.round(h * 10) / 10), drops * 0.95), 0, 1))
        names["spray"].append(f"spray_{i}")
    y, x = np.mgrid[0:N, 0:N] + 0.5                             # glow: light on the air round a flame
    r = np.hypot(x - N / 2, y - N / 2) / (N / 2)
    save("glow_0", [255, 255, 255], np.clip(1 - r, 0, 1) ** 2.0)
    names["glow"].append("glow_0")
    for p, sprites in names.items():
        with open(os.path.join(ROOT, 'particles', p + '.json'), 'w') as f:
            json.dump({"textures": [f"warfare_vehicles:{s}" for s in sprites]}, f, indent=2)
            f.write("\n")


if __name__ == '__main__':
    main()
