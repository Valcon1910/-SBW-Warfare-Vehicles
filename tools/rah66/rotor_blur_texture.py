#!/usr/bin/env python3
"""Generates the shared rotor-blur disc texture (greyscale, radial alpha with faint blade streaks)."""
import math, os, random
from PIL import Image
OUT = os.path.join(os.path.dirname(__file__), '..', '..',
                   'src/main/resources/assets/warfare_vehicles/textures/misc/rotor_blur.png')
N = 256
im = Image.new('RGBA', (N, N))
px = im.load()
random.seed(7)
rings = [random.uniform(0.85, 1.15) for _ in range(64)]
for y in range(N):
    for x in range(N):
        dx, dy = (x + 0.5) / N - 0.5, (y + 0.5) / N - 0.5
        r = math.hypot(dx, dy) * 2            # 0 centre .. 1 rim
        if r > 1.0:
            px[x, y] = (0, 0, 0, 0); continue
        a = math.atan2(dy, dx)
        alpha = 0.70 + 0.25 * r              # outer disc sweeps more area -> denser
        alpha *= min(1.0, (1.0 - r) / 0.04)  # soft rim
        alpha *= rings[int(r * 63)]          # concentric banding
        alpha *= 0.85 + 0.15 * math.cos(5 * a)   # five faint blade streaks
        g = int(38 + 22 * r)
        px[x, y] = (g, g + 2, g, int(max(0, min(1, alpha)) * 255))
im.save(OUT)
print("wrote", os.path.relpath(OUT))
