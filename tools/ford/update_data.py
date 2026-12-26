#!/usr/bin/env python3
"""
Writes data/warfare_vehicles/sbw/vehicles/gerald_r_ford.json (hitboxes, seats, cameras, weapons)
and the client file assets/.../sbw/vehicles/gerald_r_ford.json from the model's geometry, so they
stay in step with it. Data frame: blocks, x = port, y = up from the entity's origin (FLOAT_RAISE
below the waterline), z = forward.

The LAST boxes of "OBB" have a fixed order FordEntity.getOBBs() relies on: the three aircraft
elevators (raised), the three closed hangar doors, the four raised jet blast deflectors.

Run:  python3 tools/ford/update_data.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ford_hull as h  # noqa: E402
import ford_topside as t  # noqa: E402
from ford_mesh import FLOAT_RAISE, MID, SCALE as S  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources'))
NAME = "gerald_r_ford"


def v(d, y, w=0.0):
    """Ship coords (metres) -> data coords (blocks)."""
    return [round(w / S, 3), round((y + FLOAT_RAISE) / S, 3), round(-(d - MID) / S, 3)]


def box(d0, d1, h0, h1, w0, w1):
    w0, w1 = sorted((w0, w1))
    return {"Size": [round((w1 - w0) / 2 / S, 3), round((h1 - h0) / 2 / S, 3), round((d1 - d0) / 2 / S, 3)],
            "Position": v((d0 + d1) / 2, (h0 + h1) / 2, (w0 + w1) / 2)}


def steps(*stations):
    return list(zip(stations, stations[1:]))


def static_boxes():
    F, H0, H1, W = h.FLIGHT, h.HANGAR_H[0], h.HANGAR_H[1], h.HULL_W
    g = h.HANGAR
    out = []
    # hull under the hangar deck, stepped along its lines
    for d0, d1 in steps(17, 30, 40, 50, 61, 72, 86, 100):
        c = (d0 + d1) / 2
        wide = max(h.hull_w(c, 0) * (c - 8) / 22 if c < 30 else h.hull_w(c, 1), 2.0)
        out.append(box(d0, d1, -12.0, 3.0, -h.hull_w(c, 3), h.hull_w(c, 3)))
        out.append(box(d0, d1, 3.0, H1, -wide, wide))
    out += [box(100, 250, -12.0, H0, -W, W), box(250, 285, -9.8, H0, -W, W), box(285, h.TRANSOM, -4.0, H0, -16.6, 16.6)]
    out += [box(3, 17, 11.5, H1, -5.5, 5.5)]
    # hangar walls with their openings, and the solid ends
    for side in (1, -1):
        at = [100.0]
        for c, s in sorted(h.doors()):
            if s == side:
                at += [c - h.DOOR_W, c + h.DOOR_W]
        at.append(g['d1'])
        for d0, d1 in zip(at[::2], at[1::2]):
            out.append(box(d0, d1, H0, H1, side * g['w'], side * W))
        for c, s in h.doors():
            if s == side:
                out.append(box(c - h.DOOR_W, c + h.DOOR_W, h.DOOR_TOP, H1, side * g['w'], side * W))
    f = h.FANTAIL
    out += [box(g['d1'], f['d0'], H0, H1, -W + 1.5, W - 1.5), box(f['d0'], h.TRANSOM, H0, f['h0'], -16.6, 16.6),
            box(f['d0'], h.TRANSOM, f['h0'], F - 1, f['w1'], 16.6), box(f['d0'], h.TRANSOM, f['h0'], F - 1, -16.6, f['w0'])]
    # flight deck: the whole breadth in strips, short ones where the edge runs at an angle
    bays = [(a, b, s) for a, b, s in h.ELEVATORS]
    for d0, d1 in steps(0.5, 24, 48, 72, 77, 82, 87, 91, 95, 100, 104, 133, 149, 160, 211, 219, 226, 237, 254.5, 281.5, 295, 303, 316, 324.3):
        c = (d0 + d1) / 2
        p, s = h.at(h.PORT, c), h.at(h.STBD, c)
        for a, b, side in bays:
            if a <= c <= b:
                p, s = (W, s) if side > 0 else (p, W)
        out.append(box(d0, d1, H1, F, -s, p))
        if d0 >= 91:                                            # the sponsons under the overhang
            for side, edge in ((1, p), (-1, s)):
                if edge > W + 2:
                    out.append(box(d0, min(d1, h.TRANSOM), 13.0, H1, side * (W - 0.5), side * (edge - 0.5)))
    out.append(box(324.3, 330.0, 18.4, 19.5, -24.2, 16.0))
    for side, run, _ in h.catwalks():
        for (a, wa), (b, wb) in zip(run, run[1:]):
            n = max(1, round((abs(wa - wb)) / 4))
            for k in range(n):
                d0, d1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                w = side * abs(wa + (wb - wa) * (k + 0.5) / n)
                out.append(box(d0, d1, h.EDGE, h.WALK, w - side * 1.5, w + side * h.CAT))
    for a in (h.AFT_PORT, h.AFT_STBD):
        out.append(box(a['d0'], a['d1'], a['low'] + 1, a['h'], *((16.2, a['w1']) if a is h.AFT_PORT else (a['w0'], -16.2))))
    # stages of the weapons
    out += [box(153.8, 164.0, 14.0, 16.2, 36.8, 44.6), box(58.0, 74.0, 13.6, 16.4, -25.2, -14.0), box(59.5, 64.0, 16.4, 17.0, -24.8, -19.4),
            box(54.0, 66.5, 13.6, 16.4, 14.0, 24.0), box(h.TRANSOM, 332.2, 10.2, 11.2, -21.8, -11.4), box(h.TRANSOM, 330.5, 8.7, 9.5, -0.7, 11.5)]
    # island
    b, cw = t.BASE, t.CW
    out += [box(b['d0'], b['d1'], F, b['h1'], cw - b['hw'], cw + b['hw']), box(240.4, 262.0, b['h1'], 39.8, cw - 6.6, cw + 5.0),
            box(243.0, 260.0, 39.8, 45.6, cw - 5.0, cw + 5.0), box(240.4, 252.8, 30.8, 43.8, -23.7, -16.6),
            box(250.4, 254.0, 45.6, 59.8, cw - 1.5, cw + 1.5), box(247.6, 256.6, 59.8, 63.2, cw - 4.4, cw + 4.4),
            box(272.4, 279.6, F, 25.9, -37.0, -31.6)]
    c = t.CRANE
    out.append(box(c[0] - 1.5, c[0] + 1.5, F, F + 3.6, c[1] - 4.6, c[1] + 4.4))
    return out


def moving_boxes():
    F, W = h.FLIGHT, h.HULL_W
    out = [box(a, b, F - h.ELEV_THICK, F, s * W, w) for (a, b, s), w in zip(h.ELEVATORS, h.ELEV_OUT)]
    out += [box(c - h.DOOR_W, c + h.DOOR_W, h.HANGAR_H[0], h.DOOR_TOP, s * (h.DOOR_PLANE - 0.4), s * (h.DOOR_PLANE + 0.4)) for c, s in h.doors()]
    out += [box(d0 + 0.8, d0 + 2.6, F, F + 3.8, w0, w1) for d0, _, w0, w1 in h.JBDS]
    return out


ALL_ROUND = {"HidePassenger": True, "BanHand": True, "IsEnclosed": True, "MinYaw": -180, "MaxYaw": 180}


def seat(comment, pos, camera, dismount, weapons=None, pitch=(-60, 80)):
    s = {"__comment": comment, "Transform": "Vehicle", "Position": pos,
         "CameraPos": {"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": camera}, **ALL_ROUND,
         "MinPitch": pitch[0], "MaxPitch": pitch[1]}
    if weapons:
        s["Weapons"] = weapons
    s["DismountInfo"] = {"Transform": "Vehicle", "Position": dismount}
    return s


def seats():
    beside = [v(250.0 + 4 * k, h.FLIGHT + 0.2, -14.0) for k in range(3)]        # on deck, inboard of the island
    out = [seat("Helm - steers the ship; no weapons", v(245.0, 40.6, -21.0), v(238.5, 47.0, -21.0), beside[0]),
           seat("Weapons officer - Sea Sparrow and RAM launchers (locked target in the air)", v(248.0, 37.4, -21.0),
                v(t.MAST_D, 72.0, t.CW), beside[1], ["Essm", "Ram"]),
           seat("Air boss - opens the flight deck screen: aircraft on deck and crates in the ship's inventory", v(249.0, 40.6, -19.5),
                v(246.0, 47.5, -15.0), beside[2])]
    # on foot beside each Phalanx
    feet = [v(66.0, 16.6, -22.6), v(162.5, 16.4, 41.0), v(329.0, 11.4, -13.4)]
    for i, (d, y, w, _) in enumerate(t.CIWS):
        out.append(seat(f"Phalanx {i + 1} - 20 mm, lock-on; fires by itself while the seat is empty", v(d, y, w), v(d, y + 5.4, w), feet[i], [f"Phalanx{i + 1}"], (-45, 85)))
    for side, name in ((1, "Port"), (-1, "Starboard")):
        w = 46.0 if side > 0 else -44.0
        out.append(seat(f"Deck guns, {name.lower()} - two 25 mm Mk 38 and two .50 calibre machine guns", v(175.0, h.WALK, side * 37.6), v(172.0, 28.0, w),
                        v(175.0, h.FLIGHT + 0.2, side * 32.0), ["Mk38" + name, "M2" + name], (-60, 70)))
    return out


def at(d, y, w):
    return {"Transform": "Vehicle", "Positions": [v(d, y, w)], "Directions": ["Passenger"]}


def weapons():
    def load(name):
        with open(os.path.join(ROOT, 'data', 'warfare_vehicles', 'sbw', 'vehicles', name + '.json')) as f:
            return json.load(f)["Weapons"]
    zumwalt, lcs = load('zumwalt'), load('independence')
    d, y, w, _ = t.ESSM[0]
    out = {"Essm": {**zumwalt["Essm"], "Magazine": 16, "EmptyReloadTime": 500, "Velocity": 1.5, "RPM": 120,
                    "SeekWeaponInfo": {**zumwalt["Essm"]["SeekWeaponInfo"], "SeekRange": 320, "SeekTime": 10}, "ShootPos": at(d, y + t.ESSM_TRUN, w)}}
    d, y, w, _ = t.RAM[0]
    out["Ram"] = {**lcs["SeaRam"], "Magazine": 42, "EmptyReloadTime": 700, "ShootPos": at(d, y + t.RAM_TRUN, w)}
    for i, (d, y, w, _) in enumerate(t.CIWS):
        out[f"Phalanx{i + 1}"] = {
            "AmmoType": "superbwarfare:small_shell_aa",
            "Icon": "superbwarfare:textures/overlay/vehicle/weapon/icons/cannon_30mm_ap.png",
            "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "superbwarfare:small_cannon_shell", "ShellType": "AA",
            "RPM": 1200, "Velocity": 25, "Gravity": 0.03, "Damage": 26, "ExplosionDamage": 4, "ExplosionRadius": 2,
            "Spread": 0.3, "ProjectileLife": 20, "HeatPerShoot": 0.9, "NaturalCooldown": 0.6, "RecoilTime": 0, "ShootAnimationTime": 2,
            "DefaultZoom": 3, "Name": "weapon.warfare_vehicles.phalanx_20mm",
            "Crosshair": "@VehicleDynamicCross", "CrosshairZooming": "@VehicleCnHpjZooming",
            "SeekWeaponInfo": lcs["Mk110"]["SeekWeaponInfo"],
            "SoundInfo": {"FireSoundInstances": "superbwarfare:hpj_11_fire", "Change": "superbwarfare:into_cannon",
                          "Locking": "superbwarfare:javelin_locking", "Locked": "superbwarfare:javelin_locked"},
            "SoundRadius": 40, "ShootPos": at(d, y + t.CIWS_TRUN, w)}
    for i, name in enumerate(("Port", "Starboard")):
        d, y, w, _ = t.MK38[i]
        gun = json.loads(json.dumps(zumwalt["Mk46Left"]).replace("mk46_30mm", "mk38_25mm"))
        out["Mk38" + name] = {**gun, "Damage": 60, "ShootPos": at(d, y + t.MK38_TRUN, w)}
        d, y, w, _ = t.M2[i]
        out["M2" + name] = {**lcs["M2FwdL"], "RPM": 900, "ShootPos": at(d, y + t.M2_TRUN, w)}
    return out


def main():
    fixed, moving = static_boxes(), moving_boxes()
    data = {
        "ID": "warfare_vehicles:" + NAME,
        "MaxHealth": 8000, "MaxEnergy": 20000000,
        "OBB": fixed + moving, "Seats": seats(), "Weapons": weapons(),
        "EngineType": "Ship",
        "EngineInfo": {"Buoyancy": 0.35, "EnergyCostRate": 120, "MaxForwardSpeedRate": 0.9, "MaxBackwardSpeedRate": 0.2, "Increment": 0.03,
                       "Decrement": 0.015, "SteeringSpeed": 0.1, "BodyPitchRate": 0.0, "BodyPitchRoll": 0.0},
        "RotateOffsetHeight": 1.5, "InertiaRotateRate": 0,
        "TerrainCompat": [[x, 0, z] for z in (-90.0, -45.0, 0.0, 45.0, 90.0) for x in ((-3.0, 0, 3.0) if z > 80 else (-12.0, 0, 12.0))],
        "TerrainCompatRotateRate": 0.0,
        "Mass": 0.95, "UpStep": 0.0, "AllowFreeCam": True, "Type": "Boat",
        "VehicleContainerType": "Huge",
        "ContainerIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "HasDecoy": True, "SmokeDecoy": False,
        "VehicleIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "HUDColor": "0x00AAFF", "HudType": "@Default",
        "ThirdPersonCameraPos": [0, 34.0, 110.0],
        "DamageModifiers": ["minecraft:arrow * 0.02", "minecraft:mob_attack * 0.05", "minecraft:player_attack * 0.05",
                            "#superbwarfare:projectile * 0.04", "@superbwarfare:cannon_shell * 1.1", "All * 0.6", "All - 15"],
        "DestroyInfo": {"ParticleType": "Large", "ExplosionDamage": 600, "ExplosionRadius": 18, "CrashPassengers": True},
    }
    client = {"Models": [{"Model": f"warfare_vehicles:models/bedrock/vehicle/{NAME}.geo.json",
                          "Texture": f"warfare_vehicles:textures/bedrock/vehicle/{NAME}.png"}],
              "Animation": f"warfare_vehicles:animations/bedrock/vehicle/{NAME}.animation.json"}
    for side, content in (("data", data), ("assets", client)):
        path = os.path.join(ROOT, side, 'warfare_vehicles', 'sbw', 'vehicles', NAME + '.json')
        with open(path, 'w') as f:
            json.dump(content, f, indent=2)
        print("wrote", os.path.relpath(path))
    print(len(fixed), "+", len(moving), "boxes")


if __name__ == '__main__':
    main()
