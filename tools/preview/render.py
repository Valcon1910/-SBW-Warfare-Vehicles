#!/usr/bin/env python3
"""
Offline preview of a generated Bedrock poly_mesh model, drawn the way SBW draws it: flat
Minecraft entity lighting, nearest-texel sampling, back faces culled (so inside-out faces and
holes show up). Views are "yaw,pitch[,zoom[,cx,cy,cz]]" (degrees; yaw 0 looks at the port side,
90 at the bow, pitch 90 from above; centre in model px); several become a sheet, one per row
cell.

Run:  python3 tools/preview/render.py model.geo.json texture.png out.png "20,15 90,0 0,90,1.5"
      [--hide bone,bone] [--size 900x500] [--cols 2] [--flip]
"""
import argparse
import json
import math

import numpy as np
from PIL import Image

LIGHTS = np.array([[0.2, 1.0, -0.7], [-0.2, 1.0, 0.7]])
LIGHTS /= np.linalg.norm(LIGHTS, axis=1)[:, None]


def rot(euler):
    # the engine mirrors x when it bakes a model and negates the x and y angles
    x, y, z = (math.radians(a * k) for a, k in zip(euler, (-1, 1, -1)))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def load(path, hide):
    geo = json.load(open(path))["minecraft:geometry"][0]
    tris, uvs, nrm = [], [], []
    by_name = {b["name"]: b for b in geo["bones"]}
    for b in geo["bones"]:
        pm = b.get("poly_mesh")
        if not pm or any(b["name"].startswith(h) for h in hide):
            continue
        pos, nn, uv = np.array(pm["positions"], float), np.array(pm["normals"], float), np.array(pm["uvs"], float)
        while b is not None:                       # its own turn, then those of the bones that carry it
            if b.get("rotation") or b.get("matrix"):
                r, pv = np.array(b["matrix"]) if b.get("matrix") else rot(b["rotation"]), np.array(b["pivot"], float)
                pos, nn = (pos - pv) @ r.T + pv + np.array(b.get("shift", (0, 0, 0))), nn @ r.T
            b = by_name.get(b.get("parent"))
        for p in pm["polys"]:
            for i in range(1, len(p) - 1):
                t = (p[0], p[i], p[i + 1])
                if len({v[0] for v in t}) < 3:
                    continue
                tris.append([pos[v[0]] for v in t])
                uvs.append([uv[v[2]] for v in t])
                nrm.append(nn[p[0][1]])
    return np.array(tris), np.array(uvs), np.array(nrm)


def draw(tris, uvs, nrm, tex, view, W, H, bg):
    v = [float(x) for x in view.split(",")]
    yaw, pitch, zoom = math.radians(v[0]), math.radians(v[1]), v[2] if len(v) > 2 else 1.0
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    c = np.array(v[3:6]) if len(v) >= 6 else (lo + hi) / 2
    f = -np.array([math.cos(yaw) * math.cos(pitch), math.sin(pitch), -math.sin(yaw) * math.cos(pitch)])
    r = np.array([-math.sin(yaw), 0, -math.cos(yaw)])
    u = np.cross(r, f)
    pts = tris - c
    allp = tris.reshape(-1, 3) - (lo + hi) / 2
    s = min(W / np.ptp(allp @ r), H / max(np.ptp(allp @ u), 1e-6)) * 0.94 * zoom
    sx, sy, sz = pts @ r * s + W / 2, H / 2 - pts @ u * s, pts @ f
    img = np.tile(np.array(bg, float), (H, W, 1))
    zb = np.full((H, W), 1e18)
    shade = np.minimum(1.0, 0.4 + 0.6 * np.clip(nrm @ LIGHTS.T, 0, None).sum(1))
    th, tw = tex.shape[:2]
    front = np.einsum("ij,j->i", np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), f) < 0
    for i in np.nonzero(front)[0]:
        x, y, z = sx[i], sy[i], sz[i]
        x0, x1 = max(0, int(x.min())), min(W - 1, int(x.max()) + 1)
        y0, y1 = max(0, int(y.min())), min(H - 1, int(y.max()) + 1)
        if x0 > x1 or y0 > y1:
            continue
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
        b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
        g = 1 - a - b
        d = a * z[0] + b * z[1] + g * z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m = (a >= -1e-6) & (b >= -1e-6) & (g >= -1e-6) & (d < sub)
        if not m.any():
            continue
        t = uvs[i]
        tu = np.clip(((a * t[0, 0] + b * t[1, 0] + g * t[2, 0])[m] * tw).astype(int), 0, tw - 1)
        tv = np.clip(((1 - (a * t[0, 1] + b * t[1, 1] + g * t[2, 1]))[m] * th).astype(int), 0, th - 1)
        px = tex[tv, tu]
        ok = px[:, 3] > 25
        yy, xx = np.nonzero(m)
        yy, xx = yy[ok] + y0, xx[ok] + x0
        zb[yy, xx] = d[m][ok]
        img[yy, xx] = px[ok, :3] * shade[i]
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("geo"), ap.add_argument("texture"), ap.add_argument("out"), ap.add_argument("views")
    ap.add_argument("--hide", default="")
    ap.add_argument("--size", default="900x500")
    ap.add_argument("--cols", type=int, default=1)
    ap.add_argument("--bg", default="150,175,200")
    ap.add_argument("--flip", action="store_true", help="mirror each view: the engine mirrors x, so this is what the game shows")
    a = ap.parse_args()
    W, H = (int(x) for x in a.size.split("x"))
    data = load(a.geo, [h for h in a.hide.split(",") if h])
    tex = np.array(Image.open(a.texture).convert("RGBA"), float)
    views = a.views.split()
    rows = -(-len(views) // a.cols)
    sheet = np.zeros((rows * H, a.cols * W, 3))
    for k, view in enumerate(views):
        r, c = divmod(k, a.cols)
        img = draw(*data, tex, view, W, H, [int(x) for x in a.bg.split(",")])
        sheet[r * H:(r + 1) * H, c * W:(c + 1) * W] = img[:, ::-1] if a.flip else img
    Image.fromarray(np.clip(sheet, 0, 255).astype(np.uint8)).save(a.out)
    print(f"{a.out}: {len(data[0])} triangles")


if __name__ == "__main__":
    main()
