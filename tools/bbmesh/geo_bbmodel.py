#!/usr/bin/env python3
"""
Round-trip converter between SBW Bedrock geometry (.geo.json, incl. poly_mesh) and
Blockbench projects (.bbmodel, "Generic Model" format, which supports meshes).

Blockbench's own Bedrock format cannot import or export poly_mesh, so vehicles with
real polygon facets are edited as Generic Model projects and converted back here.

  geo -> bbmodel:  python3 tools/bbmesh/geo_bbmodel.py to-bbmodel MODEL.geo.json TEXTURE.png OUT.bbmodel
  bbmodel -> geo:  python3 tools/bbmesh/geo_bbmodel.py to-geo IN.bbmodel OUT.geo.json [--identifier geometry.x]

Coordinates follow Blockbench's Bedrock codec: X is mirrored and bone X/Y rotations
negated between the file and the editor, so pivots and rotations look the same as for
any other Bedrock model. Bones become groups, poly_mesh bones become one mesh element
each, cubes become cube elements (per-face UV). poly_mesh UVs have their origin at the
bottom-left (as SimpleBedrockModel reads them); Blockbench mesh UVs are pixels from the top-left.
"""
import base64
import json
import math
import sys
import uuid as uuidlib


def _uuid():
    return str(uuidlib.uuid4())


def _key(i):
    return f"v{i}"


# ── geo -> bbmodel ────────────────────────────────────────────────────────────

def geo_to_bbmodel(geo_path, tex_path, out_path):
    geo = json.load(open(geo_path))
    g = geo["minecraft:geometry"][0]
    tw, th = g["description"]["texture_width"], g["description"]["texture_height"]
    elements, groups, by_name, roots = [], {}, {}, []

    for b in g["bones"]:
        piv = b.get("pivot", [0, 0, 0])
        rot = b.get("rotation", [0, 0, 0])
        grp = {"name": b["name"], "origin": [-piv[0], piv[1], piv[2]], "rotation": [-rot[0], -rot[1], rot[2]],
               "color": 0, "uuid": _uuid(), "export": True, "mirror_uv": False, "isOpen": False,
               "locked": False, "visibility": True, "autouv": 0, "children": []}
        by_name[b["name"]] = grp
        groups[b["name"]] = b

        pm = b.get("poly_mesh")
        if pm:
            norm_uv = pm.get("normalized_uvs", False)
            origin = grp["origin"]
            verts, faces = {}, {}
            for i, p in enumerate(pm["positions"]):
                verts[_key(i)] = [round(-p[0] - origin[0], 5), round(p[1] - origin[1], 5), round(p[2] - origin[2], 5)]
            for fi, poly in enumerate(pm["polys"]):
                idx = []
                for vi, _ni, ui in poly:
                    if not idx or idx[-1][0] != vi:
                        idx.append((vi, ui))
                if len(idx) > 1 and idx[0][0] == idx[-1][0]:
                    idx.pop()
                idx.reverse()                     # mirroring X flips the winding
                uv = {}
                for vi, ui in idx:
                    u, v = pm["uvs"][ui]
                    # poly_mesh v runs bottom-up (Bedrock); Blockbench mesh UVs are pixels from the top
                    uv[_key(vi)] = [u * tw, (1 - v) * th] if norm_uv else [u, th - v]
                faces[f"f{fi}"] = {"uv": uv, "vertices": [_key(vi) for vi, _ in idx], "texture": 0}
            elements.append({"name": b["name"] + "_mesh", "color": 0, "origin": list(origin), "rotation": [0, 0, 0],
                             "export": True, "visibility": True, "locked": False, "render_order": "default",
                             "allow_mirror_modeling": True, "vertices": verts, "faces": faces,
                             "type": "mesh", "uuid": _uuid()})
            grp["children"].append(elements[-1]["uuid"])

        for c in b.get("cubes", []):
            o, s = c["origin"], c["size"]
            cp = c.get("pivot", [o[0] + s[0] / 2, o[1] + s[1] / 2, o[2] + s[2] / 2])
            cr = c.get("rotation", [0, 0, 0])
            frm = [-(o[0] + s[0]), o[1], o[2]]
            to = [-o[0], o[1] + s[1], o[2] + s[2]]
            faces = {}
            uvd = c.get("uv", {})
            for side in ("north", "east", "south", "west", "up", "down"):
                bb_side = {"east": "west", "west": "east"}.get(side, side)
                f = uvd.get(side) if isinstance(uvd, dict) else None
                if f:
                    u, v = f["uv"]
                    du, dv = f.get("uv_size", [0, 0])
                    faces[bb_side] = {"uv": [u, v, u + du, v + dv], "texture": 0}
                else:
                    faces[bb_side] = {"uv": [0, 0, 0, 0], "texture": None}
            elements.append({"name": b["name"] + "_cube", "box_uv": False, "rescale": False, "locked": False,
                             "from": frm, "to": to, "autouv": 0, "color": 0, "origin": [-cp[0], cp[1], cp[2]],
                             "rotation": [-cr[0], -cr[1], cr[2]], "faces": faces, "type": "cube", "uuid": _uuid()})
            grp["children"].append(elements[-1]["uuid"])

    for b in g["bones"]:
        parent = b.get("parent")
        if parent and parent in by_name:
            by_name[parent]["children"].append(by_name[b["name"]])
        else:
            roots.append(by_name[b["name"]])

    tex = {"path": "", "name": tex_path.split("/")[-1], "folder": "", "namespace": "", "id": "0",
           "width": tw, "height": th, "uv_width": tw, "uv_height": th, "particle": False,
           "render_mode": "default", "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop",
           "frame_order": "", "frame_interpolate": False, "visible": True, "internal": True, "saved": False,
           "uuid": _uuid(), "relative_path": "", "mode": "bitmap",
           "source": "data:image/png;base64," + base64.b64encode(open(tex_path, "rb").read()).decode()}
    bb = {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False},
          "name": g["description"]["identifier"].replace("geometry.", ""),
          "model_identifier": g["description"]["identifier"].replace("geometry.", ""),
          "visible_box": [g["description"].get("visible_bounds_width", 1),
                          g["description"].get("visible_bounds_height", 1),
                          g["description"].get("visible_bounds_offset", [0, 0, 0])[1]],
          "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [],
          "unhandled_root_fields": {}, "resolution": {"width": tw, "height": th},
          "elements": elements, "outliner": roots, "textures": [tex]}
    json.dump(bb, open(out_path, "w"))
    print(f"wrote {out_path}: {len(groups)} groups, {len(elements)} elements")


# ── bbmodel -> geo ────────────────────────────────────────────────────────────

def _rot_zyx(p, r, c):
    """Blockbench element rotation (degrees, editor space, applied X then Y then Z) about c."""
    x, y, z = p[0] - c[0], p[1] - c[1], p[2] - c[2]
    ax, ay, az = (math.radians(a) for a in r)
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    return [x + c[0], y + c[1], z + c[2]]


def _newell(pts):
    nx = ny = nz = 0.0
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    n = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return [round(nx / n, 5), round(ny / n, 5), round(nz / n, 5)]


def bbmodel_to_geo(bb_path, out_path, identifier=None):
    bb = json.load(open(bb_path))
    tw, th = bb["resolution"]["width"], bb["resolution"]["height"]
    elems = {e["uuid"]: e for e in bb["elements"]}
    bones = []

    def walk(node, parent):
        o, r = node.get("origin", [0, 0, 0]), node.get("rotation", [0, 0, 0])
        bone = {"name": node["name"], "pivot": [-o[0], o[1], o[2]]}
        if parent:
            bone["parent"] = parent
        if any(r):
            bone["rotation"] = [-r[0], -r[1], r[2]]
        positions, normals, uvs, polys, pos_index, cubes = [], [], [], [], {}, []
        for child in node.get("children", []):
            if isinstance(child, dict):
                continue
            e = elems.get(child)
            if not e or not e.get("export", True):
                continue
            if e["type"] == "mesh":
                eo, er = e.get("origin", [0, 0, 0]), e.get("rotation", [0, 0, 0])
                world = {}
                for k, v in e["vertices"].items():
                    p = [v[0] + eo[0], v[1] + eo[1], v[2] + eo[2]]
                    if any(er):
                        p = _rot_zyx(p, er, eo)
                    world[k] = [-p[0], p[1], p[2]]            # editor -> file (mirror X)
                for f in e["faces"].values():
                    vk = list(reversed(f["vertices"]))       # mirroring flips the winding back
                    tris = [vk] if len(vk) <= 4 else [[vk[0], vk[i], vk[i + 1]] for i in range(1, len(vk) - 1)]
                    for t in tris:
                        pts = [world[k] for k in t]
                        ni = len(normals)
                        normals.append(_newell(pts))
                        poly = []
                        for k in t:
                            key = tuple(round(c, 4) for c in world[k])
                            if key not in pos_index:
                                pos_index[key] = len(positions)
                                positions.append(list(key))
                            uvs.append([f["uv"][k][0] / tw, 1 - f["uv"][k][1] / th])
                            poly.append([pos_index[key], ni, len(uvs) - 1])
                        if len(poly) == 3:
                            poly.append(poly[2])
                        polys.append(poly)
            elif e["type"] == "cube":
                f, t = e["from"], e["to"]
                cube = {"origin": [-t[0], f[1], f[2]], "size": [t[0] - f[0], t[1] - f[1], t[2] - f[2]]}
                er = e.get("rotation", [0, 0, 0])
                if any(er):
                    eo = e.get("origin", [0, 0, 0])
                    cube["pivot"] = [-eo[0], eo[1], eo[2]]
                    cube["rotation"] = [-er[0], -er[1], er[2]]
                uv = {}
                for side, face in e.get("faces", {}).items():
                    if face.get("texture") is None:
                        continue
                    file_side = {"east": "west", "west": "east"}.get(side, side)
                    u0, v0, u1, v1 = face["uv"]
                    uv[file_side] = {"uv": [u0, v0], "uv_size": [u1 - u0, v1 - v0]}
                cube["uv"] = uv
                cubes.append(cube)
        if polys:
            bone["poly_mesh"] = {"normalized_uvs": True, "positions": positions, "normals": normals,
                                 "uvs": uvs, "polys": polys}
        if cubes:
            bone["cubes"] = cubes
        bones.append(bone)
        for child in node.get("children", []):
            if isinstance(child, dict):
                walk(child, node["name"])

    for root in bb["outliner"]:
        if isinstance(root, dict):
            walk(root, None)
    ident = identifier or "geometry." + bb.get("model_identifier", "model")
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": ident, "texture_width": tw, "texture_height": th,
                        "visible_bounds_width": bb.get("visible_box", [16])[0],
                        "visible_bounds_height": bb.get("visible_box", [16, 6])[1],
                        "visible_bounds_offset": [0, bb.get("visible_box", [16, 6, 1.5])[2], 0]},
        "bones": bones}]}
    json.dump(geo, open(out_path, "w"), separators=(",", ":"))
    print(f"wrote {out_path}: {len(bones)} bones")


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "to-bbmodel":
        geo_to_bbmodel(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) >= 4 and sys.argv[1] == "to-geo":
        ident = sys.argv[sys.argv.index("--identifier") + 1] if "--identifier" in sys.argv else None
        bbmodel_to_geo(sys.argv[2], sys.argv[3], ident)
    else:
        print(__doc__)
        sys.exit(1)
