#!/usr/bin/env python3
"""
Writes the model-dependent parts of data/warfare_vehicles/sbw/vehicles/zumwalt.json (hitboxes,
seats, cameras, ESSM launch cells, terrain points) from the generator's geometry, so they stay
in step with the model. Data frame: blocks, x = port, y = up from the entity's origin
(FLOAT_RAISE below the waterline), z = forward.

Run:  python3 tools/zumwalt/update_data.py   (after build_zumwalt.py)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_zumwalt as z  # noqa: E402

DATA = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'data',
                                     'warfare_vehicles', 'sbw', 'vehicles', 'zumwalt.json'))
S = z.SCALE


def v(d, h, w=0.0):
    """Ship coords (metres) -> data coords (blocks)."""
    return [round(w / S, 3), round((h + z.FLOAT_RAISE) / S, 3), round(-(d - z.MID) / S, 3)]


def box(d0, d1, h0, h1, half_w):
    return {"Size": [round(half_w / S, 3), round((h1 - h0) / 2 / S, 3), round((d1 - d0) / 2 / S, 3)],
            "Position": v((d0 + d1) / 2, (h0 + h1) / 2)}


DECK = z.DECK_H
# A seated player is ~1.4 blocks (8.4 m at 1:6) tall, so the crew sit low in the tower where the
# hull hides them; their fixed cameras are where the stations would really look out from.
BRIDGE_D, CREW_FLOOR = 100.0, DECK + 2.0             # helm stations inside the tower
CIC_D = 108.0                                        # combat information centre, behind the helm
CAM_BRIDGE = v(92.0, DECK + 17.0)                    # just outside the bridge windows
CAM_CIC = v(z.DH_FRONT + 11.5, z.DECK_H + z.TOWER_H + 2.5)  # sight on the front edge of the tower roof
# SBW plays animation.<camelToSnake(weapon key)>.fire on each shot, so "ESSM" would look for
# animation.e_s_s_m.fire; "Essm" maps to the model's animation.essm.fire.
ESSM = "Essm"
PAD_D = 162.0                                        # landing circle centre


def seats():
    def seat(comment, pos, dismount, weapons=None, camera=None, **extra):
        s = {"__comment": comment, "Transform": "Vehicle", "Position": pos}
        if camera:
            s["CameraPos"] = {"Transform": "Vehicle", "Position": camera, "UseFixedCameraPos": True}
        s.update(extra)
        if weapons:
            s["Weapons"] = weapons
        s["DismountInfo"] = {"Transform": "Vehicle", "Position": dismount}
        return s
    side_deck = z.deck_edge(BRIDGE_D) - 1.0
    return [
        seat("Driver — helm on the bridge, controls the ship", v(BRIDGE_D, CREW_FLOOR, 1.5),
             v(BRIDGE_D, DECK + 0.1, side_deck), camera=CAM_BRIDGE, IsEnclosed=True,
             MinYaw=-120, MaxYaw=120, MinPitch=-30, MaxPitch=30),
        seat("Co-Pilot — secondary helm on the bridge", v(BRIDGE_D, CREW_FLOOR, -1.5),
             v(BRIDGE_D, DECK + 0.1, -side_deck), camera=CAM_BRIDGE, IsEnclosed=True,
             MinYaw=-120, MaxYaw=120, MinPitch=-30, MaxPitch=30),
        seat("Gunner Front — ESSM from the forward PVLS (combat information centre)",
             v(CIC_D, CREW_FLOOR, 0.0), v(BRIDGE_D, DECK + 0.1, side_deck), weapons=[ESSM], camera=CAM_CIC,
             IsEnclosed=True, MinYaw=-180, MaxYaw=180, MinPitch=-30, MaxPitch=80),
        seat("Gunner Back Left — port Mk 46 station on the hangar roof",
             v(z.MK46_D - 2.0, z.MK46_ROOF, z.MK46_W - 1.6), v(146.0, DECK + 0.1, 5.0),
             MinYaw=-180, MaxYaw=180, MinPitch=-30, MaxPitch=30),
        seat("Gunner Back Right — starboard Mk 46 station on the hangar roof",
             v(z.MK46_D - 2.0, z.MK46_ROOF, -(z.MK46_W - 1.6)), v(146.0, DECK + 0.1, -5.0),
             MinYaw=-180, MaxYaw=180, MinPitch=-30, MaxPitch=30),
        seat("Vehicle Spawner — sitting here opens the aircraft assembler",
             v(146.0, DECK, 1.5), v(149.0, DECK + 0.1, 3.0)),
        seat("Auto-Mount — boarding this seat transfers you into the parked aircraft",
             v(146.0, DECK, -1.5), v(149.0, DECK + 0.1, -3.0)),
    ]


def essm_cells():
    cells = []
    for mi, _, d, w, _ in z.pvls_modules():
        if mi in z.ESSM_MODULES:
            cells += [v(cd, DECK + 0.3, cw) for cd, _, cw in z.pvls_cells(d, w)]
    return cells


def inline_lists(text):
    """Collapse short numeric lists onto one line, like the hand-written files."""
    return re.sub(r"\[\s*(-?[\d.]+(?:,\s*-?[\d.]+)*)\s*\]",
                  lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]", text)


def main():
    data = json.load(open(DATA))
    data["OBB"] = [
        box(z.STEM_DECK_D, z.LENGTH, -z.DRAFT, DECK, z.BEAM / 2 - 0.4),                  # hull
        box(0.0, z.STEM_DECK_D, -z.DRAFT * 0.8, DECK, 3.5),                             # bow
        box(z.DH_FRONT, z.TOWER_AFT, DECK, DECK + z.TOWER_H, z.DH_BASE_W - 1.0),          # tower
        box(z.TOWER_AFT, z.DH_AFT, DECK, DECK + z.HANGAR_H, z.DH_BASE_W - 0.4),           # hangar
    ]
    data["Seats"] = seats()
    sp = data["Weapons"][ESSM]["ShootPos"]
    sp["ShootPositionForHud"] = CAM_CIC
    sp["Positions"] = essm_cells()
    data["Weapons"][ESSM]["Magazine"] = len(sp["Positions"])
    data["TerrainCompat"] = [[x, 0, zz] for zz in (-13.0, -6.5, 0.0, 6.5, 13.0) for x in (-1.5, 0, 1.5)]
    data["ThirdPersonCameraPos"] = [0, 5.0, 14.0]
    with open(DATA, "w") as f:
        f.write(inline_lists(json.dumps(data, indent=2, ensure_ascii=False)) + "\n")
    print(f"updated {os.path.relpath(DATA)}: helipad (landing circle) at local {v(PAD_D, DECK)}"
          " -> ZumwaltEntity.HELIPAD_Y / HELIPAD_Z, DECK_Y")


if __name__ == "__main__":
    main()
