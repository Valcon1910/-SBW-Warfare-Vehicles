#!/usr/bin/env python3
"""
Generates the Gerald R. Ford-class aircraft carrier as a Bedrock model for SBW.

Published size: 1,106 ft (337 m) over all, 256 ft (78 m) flight deck, 134 ft (41 m) waterline
beam, 39 ft (12 m) draught. Scale 1:1.5 (1 block = 1.5 m), the same as the other warships: 221
blocks of flight deck, 53 across.

  ford_mesh.py      ship frame and mesh helpers
  ford_hull.py      hull, flight deck, sponsons, hangar, elevators, catapults, wires, propellers
  ford_topside.py   island, mast, deck-edge fittings, weapons
  paint_ford.py     texture

Run:  python3 tools/ford/build_ford.py              (writes the mod assets and ford.bbmodel)
      PREVIEW=1 python3 tools/ford/build_ford.py     (into out/)
      PREVIEW=1 OPEN=1 ...                           (deflectors up, elevators down, doors open)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
import ford_hull as hull  # noqa: E402
import ford_topside as top  # noqa: E402
from ford_mesh import P, PX, MID, FLOAT_RAISE  # noqa: E402

ASSETS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets', 'warfare_vehicles'))
OUT_DIR = os.path.join(HERE, "out", "open") if os.environ.get("OPEN") == "1" else os.path.join(HERE, "out")
PREVIEW = os.environ.get("PREVIEW") == "1"
OPEN = os.environ.get("OPEN") == "1"
NAME = "gerald_r_ford"
TEX_OUT = os.path.join(OUT_DIR if PREVIEW else os.path.join(ASSETS, 'textures', 'bedrock', 'vehicle'), NAME + '.png')
TEX_W, TEX_H = 4096, 2048
TEXELS_PER_M = 10.0            # 15 texels per block on the flight deck, as on the Yamato
PAINTED = {"hull", "under", "deck", "ramp", "platform", "catwalk", "edge", "stern", "fantail", "bay", "hangar", "door", "elevator", "jbd", "pit",
           "island", "roof", "array", "frame", "glass", "gallery", "mast", "fitting", "rail", "net", "raft", "essm", "ram", "gun", "stage"}
FINE = {"under": 0.25, "hull": 0.6, "hangar": 0.42, "fantail": 0.6, "edge": 0.5, "catwalk": 0.5, "pit": 0.5, "stage": 0.75, "bay": 0.75, "roof": 0.75, "island": 1.8,
        "platform": 0.75, "net": 0.6, "rail": 0.7, "mast": 0.8, "fitting": 0.8, "raft": 0.7, "door": 0.7, "array": 1.3, "frame": 0.6, "essm": 2.0, "ram": 2.0, "gun": 1.3}


def bone(name, parent="root", pivot=(0, 0, 0), mesh=None, mat=None):
    b = {"name": name, "pivot": list(pivot)}
    if parent:
        b["parent"] = parent
    if mesh:
        b["_mesh"], b["_mat"] = mesh, mat
    return b


def static(name, mesh, mat):
    return bone(name, mesh=mesh, mat=mat)


def bones_list():
    h, t = hull, top
    out = [bone("root", None)]
    for name, mesh, mat in (
            ("hull", h.build_hull(), "hull"), ("bulb", h.build_bulb(), "under"), ("sponsons", h.build_sponsons(), "hull"),
            ("flightdeck", h.build_flightdeck(), "deck"), ("ramp", h.build_ramp(), "ramp"), ("deck_edges", h.build_deck_edges(), "edge"),
            ("rails", h.build_rails(), "rail"), ("nets", h.build_nets(), "net"), ("stern", h.build_stern(), "stern"), ("fantail", h.build_fantail(), "fantail"),
            ("fenders", h.build_fenders(), "rubber"), ("droplight", h.build_droplight(), "yellow"), ("platforms", h.build_platforms(), "platform"),
            ("bay_walls", h.build_bay_walls(), "bay"), ("hangar", h.build_hangar(), "hangar"), ("jbd_pits", h.build_jbd_pits(), "pit"),
            ("sheaves", h.build_sheaves(), "white"), ("shafts", h.build_shafts(), "foul"),
            ("island", t.build_island(), "island"), ("island_roofs", t.build_island_roofs(), "roof"), ("radar_frames", t.build_radar_frames(), "frame"),
            ("radar_arrays", t.build_radar_arrays(), "array"), ("bridge", t.build_bridge(), "glass"), ("galleries", t.build_galleries(), "gallery"),
            ("island_platforms", t.build_island_platforms(), "gallery"), ("mast", t.build_mast(), "mast"), ("antennas", t.build_antennas(), "metal"),
            ("domes", t.build_domes(), "radome"), ("lamps", t.build_lamps(), "metal"), ("island_rails", t.build_island_rails(), "rail"),
            ("tractors", t.build_tractors(), "tractor"), ("crane", t.build_crane(), "white"), ("wheels", t.build_wheels(), "rubber"),
            ("rafts", t.build_rafts(), "raft"), ("stages", t.build_sponson_boxes(), "stage"), ("landing_aid", t.build_landing_aid(), "fitting"),
            ("bubble", t.build_bubble(), "fitting"), ("anchors", t.build_anchors(), "yellow"), ("mount_bases", t.build_mount_bases(), "fitting")):
        out.append(static(name, mesh, mat))
    for i in range(3):
        n = str(i + 1)
        out.append(bone("move_elevator" + n, pivot=h.elevator_pivot(i), mesh=h.build_elevator(i), mat="elevator"))
        out.append(bone("move_elevatorNet" + n, "move_elevator" + n, h.elevator_pivot(i), h.build_elevator_net(i), "net"))
        for leaf, s in ((-1, "Fwd"), (1, "Aft")):
            c, side = h.doors()[i]
            out.append(bone(f"move_hangarDoor{n}{s}", pivot=P(c, h.HANGAR_H[0], side * h.DOOR_PLANE), mesh=h.build_hangar_door(i, leaf), mat="door"))
    for i in range(4):
        n = str(i + 1)
        out.append(bone("move_jbd" + n, pivot=h.jbd_pivot(i), mesh=h.build_jbd(i), mat="jbd"))
        out.append(bone("move_shuttle" + n, pivot=h.shuttle_pivot(i), mesh=h.build_shuttle(i), mat="steel"))
        out.append(bone("move_propeller" + n, pivot=P(*[h.PROPS[i][k] for k in (0, 2, 1)]), mesh=h.build_prop(i), mat="bronze"))
    for i in range(3):
        for half, s in ((0, "L"), (1, "R")):
            out.append(bone(f"move_wire{i + 1}{s}", pivot=h.wire_pivot(i, half), mesh=h.build_wire(i, half), mat="cable"))
    for i, s in enumerate("LR"):
        out.append(bone("move_rudder" + s, pivot=h.rudder_pivot(i), mesh=h.build_rudder(i), mat="foul"))
    out.append(bone("move_navRadar", pivot=P(t.MAST_D - 1.9, 51.2, t.CW + 6.6), mesh=t.build_nav_radar(), mat="metal"))
    out.append(bone("move_searchRadar", pivot=P(t.MAST_D - 2.5, 56.1, t.CW), mesh=t.build_tower_radar(), mat="metal"))

    def weapon(name, spots, trun, parts):
        """parts: (suffix, parent suffix or None, builder, material, pivot on the trunnion?)."""
        for i, (d, y, w, yaw) in enumerate(spots):
            n = str(i + 1)
            for suffix, parent, make, mat, up in parts:
                b = bone(f"move_{name}{suffix}{n}", "root" if parent is None else f"move_{name}{parent}{n}", P(d, y + (trun if up else 0), w), make(d, y, w), mat)
                if parent is None:
                    b["_rest"] = yaw
                out.append(b)
    weapon("essm", t.ESSM, t.ESSM_TRUN, (("", None, t.build_essm_mount, "gun", False), ("Launcher", "", t.build_essm_launcher, "essm", True)))
    weapon("ram", t.RAM, t.RAM_TRUN, (("", None, t.build_ram_mount, "gun", False), ("Launcher", "", t.build_ram_launcher, "ram", True)))
    weapon("ciws", t.CIWS, t.CIWS_TRUN, (("", None, t.build_ciws_mount, "gun", False), ("Gun", "", t.build_ciws_gun, "gun", True),
                                         ("Dome", "Gun", t.build_ciws_dome, "white", True), ("Barrel", "Gun", t.build_ciws_barrel, "steel", True)))
    weapon("mk38", t.MK38, t.MK38_TRUN, (("", None, t.build_mk38_mount, "gun", False), ("Gun", "", t.build_mk38_gun, "steel", True)))
    weapon("m2", t.M2, t.M2_TRUN, (("", None, t.build_m2_cradle, "gunmetal", False), ("Gun", "", t.build_m2_gun, "steel", True)))
    return out


def is_moving(name):
    return name.startswith("move_")


def merge_static(bones):
    """Every part that never moves goes into one 'static' bone: one draw, no bone transforms."""
    static_bone = {"name": "static", "parent": "root", "pivot": [0, 0, 0]}
    pos, nrm, uv, polys = [], [], [], []
    out = [bones[0], static_bone]
    for b in bones[1:]:
        if is_moving(b["name"]):
            out.append(b)
            continue
        pm = b["poly_mesh"]
        op, on, ou = len(pos), len(nrm), len(uv)
        pos += pm["positions"]
        nrm += pm["normals"]
        uv += pm["uvs"]
        polys += [[[v[0] + op, v[1] + on, v[2] + ou] for v in poly] for poly in pm["polys"]]
    static_bone["poly_mesh"] = {"normalized_uvs": True, "positions": pos, "normals": nrm, "uvs": uv, "polys": polys}
    return out


def metric(p):
    """Model px -> painter frame in metres: x = w (port +), y = h, z = d."""
    return (p[0] / PX, p[1] / PX - FLOAT_RAISE, p[2] / PX + MID)


def materials(b):
    """One material per polygon: the hull's plates below the waterline take the coarse 'under' paint."""
    m, mat = b["_mesh"], b["_mat"]
    out = []
    for poly in m.polys:
        ys = [metric(m.positions[v[0]])[1] for v in poly]
        out.append("under" if mat == "hull" and max(ys) < 0.1 else mat)
    return out


def texture_and_uvs(bones):
    import uv_atlas as ua
    import paint_ford
    atlas = ua.Atlas(TEX_W, TEX_H, density=TEXELS_PER_M, metric=metric, painted=PAINTED, align=True, level_walls=True, fine=FINE)
    for b in bones:
        m = b.get("_mesh")
        if m is not None:
            m.mats = materials(b)
            atlas.add_mesh(b["name"], m)
    atlas.pack()
    paint_ford.paint(atlas, TEX_OUT)
    print(f"atlas: {len(atlas.charts)} charts, {atlas.fill:.0%} of {TEX_W}x{TEX_H} used")


def animations():
    """SBW plays animation.<weapon key in snake_case>.fire on a shot: the barrels recoil (geo +z is
    aft). Everything else (elevators, doors, deflectors, shuttles, wires) is driven by the renderer."""
    def recoil(bone_name, px, back):
        return {"animation_length": back, "bones": {bone_name: {"position": {"0": [0, 0, 0], "0.04": [0, 0, px], f"{back}": [0, 0, 0]}}}}
    def pair(a, b):
        return {**recoil(a, 2.5, 0.15), "bones": {**recoil(a, 2.5, 0.15)["bones"], **recoil(b, 2.5, 0.15)["bones"]}}
    anims = {"animation.mk38_port.fire": pair("move_mk38Gun1", "move_mk38Gun3"), "animation.mk38_starboard.fire": pair("move_mk38Gun2", "move_mk38Gun4")}
    return {"format_version": "1.8.0", "animations": anims}


def pose(b):
    """OPEN preview: what the renderer will do with the moving parts."""
    n = b["name"]
    still = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    if n.startswith("move_jbd"):
        b["rotation"] = [hull.JBD_OPEN, 0, 0]
    elif n in ("move_elevator1", "move_elevator3"):
        b["matrix"], b["shift"] = still, (0, -(hull.FLIGHT - hull.HANGAR_H[0]) * PX, 0)
    elif n.startswith("move_hangarDoor"):
        b["matrix"], b["shift"] = still, (0, 0, (-1 if n.endswith("Fwd") else 1) * hull.DOOR_W * PX)


def build():
    bones = bones_list()
    if PREVIEW:
        os.makedirs(OUT_DIR, exist_ok=True)
    texture_and_uvs(bones)
    for b in bones:
        m = b.pop("_mesh", None)
        b.pop("_mat", None)
        rest = b.pop("_rest", None)
        if m is not None:
            b["poly_mesh"] = m.to_json()
        if PREVIEW and rest:
            b["rotation"] = [0, -rest, 0]
        if PREVIEW and OPEN:
            pose(b)
    bones = merge_static(bones)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry." + NAME, "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 250, "visible_bounds_height": 90, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}
    out = os.path.join(OUT_DIR if PREVIEW else os.path.join(ASSETS, 'models', 'bedrock', 'vehicle'), NAME + '.geo.json')
    with open(out, 'w') as f:
        json.dump(geo, f, separators=(',', ':'))
    polys = sum(len(b.get("poly_mesh", {}).get("polys", [])) for b in bones)
    print(f"wrote {os.path.relpath(out)}: {len(bones)} bones, {polys} polys")
    if PREVIEW:
        return
    anim = os.path.join(ASSETS, 'animations', 'bedrock', 'vehicle', NAME + '.animation.json')
    with open(anim, 'w') as f:
        json.dump(animations(), f, indent=1)
    sys.path.insert(0, os.path.join(HERE, '..', 'bbmesh'))
    import geo_bbmodel
    bb = os.path.join(HERE, NAME + '.bbmodel')
    geo_bbmodel.geo_to_bbmodel(out, TEX_OUT, bb)
    print(f"wrote {os.path.relpath(anim)} and {os.path.relpath(bb)}")


if __name__ == '__main__':
    build()
