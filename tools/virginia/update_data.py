#!/usr/bin/env python3
"""
Writes data/warfare_vehicles/sbw/vehicles/virginia.json (hitboxes, seats, cameras, weapons with
their launch points, terrain points) and the client file assets/.../sbw/vehicles/virginia.json
from the generator's geometry, so they stay in step with the model. Data frame: blocks, x = port,
y = up from the entity's origin (FLOAT_RAISE below the surfaced waterline), z = forward.

Weapon keys are chosen so SBW's camelToSnake() lookup of animation.<key>.fire[.<i>] lands on the
model's clips (build_virginia.animations): Tomahawk -> tomahawk, Torpedo -> torpedo. Launch
position i is VLS tube i + 1 / torpedo tube i + 1 (SBW fires position ammo - 1 first).

Run:  python3 tools/virginia/update_data.py   (after build_virginia.py)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_virginia as b  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources'))
DATA = os.path.join(ROOT, 'data', 'warfare_vehicles', 'sbw', 'vehicles', 'virginia.json')
CLIENT = os.path.join(ROOT, 'assets', 'warfare_vehicles', 'sbw', 'vehicles', 'virginia.json')
S = b.SCALE


def v(d, h, w=0.0):
    """Boat coords (metres) -> data coords (blocks)."""
    return [round(w / S, 3), round((h + b.FLOAT_RAISE) / S, 3), round(-(d - b.MID) / S, 3)]


def px_to_data(p):
    """Model px -> data blocks (the model's x is port, z aft; data z is forward)."""
    return [round(p[0] / 16.0, 3), round(p[1] / 16.0, 3), round(-p[2] / 16.0, 3)]


def obb(d0, d1, h0, h1, half_w):
    return {"Size": [round(half_w / S, 3), round((h1 - h0) / 2 / S, 3), round((d1 - d0) / 2 / S, 3)],
            "Position": v((d0 + d1) / 2, (h0 + h1) / 2)}


def hull_boxes():
    """Boxes round the body of revolution (each as wide as the hull's mean radius over its
    length), plus the sail and the propulsor."""
    cuts = [0.0, 3.0, 7.0, 12.0, 17.5, 30.0, 50.0, 80.0, 88.0, 95.0, 101.0, 106.0, b.HULL_END]
    out = []
    for d0, d1 in zip(cuts, cuts[1:]):
        r = sum(b.hull_r(d0 + (d1 - d0) * k / 8) for k in range(9)) / 9
        out.append(obb(d0, d1, b.AXIS_H - r, b.AXIS_H + r, r))
    out.append(obb(b.SAIL_LE - 0.6, b.SAIL_TE, b.hull_top(26.0) - 0.5, b.SAIL_TOP, b.SAIL_HW))
    out.append(obb(b.HULL_END, b.LENGTH, b.AXIS_H - 2.94, b.AXIS_H + 2.94, 2.94))
    return out


def seat(comment, pos, dismount, weapons=None, **extra):
    s = {"__comment": comment, "Transform": "Vehicle", "Position": pos,
         "CameraPos": {"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": v(26.0, b.SAIL_TOP + 8.0)},
         "HidePassenger": True, "BanHand": True, "IsEnclosed": True, "RotateWithVehicle": False,
         "MinYaw": -180, "MaxYaw": 180, "MinPitch": -60, "MaxPitch": 60}
    s.update(extra)
    if weapons:
        s["Weapons"] = weapons
    s["DismountInfo"] = {"Transform": "Vehicle", "Position": dismount}
    return s


def seats():
    deck = b.hull_top(40.0)
    inside = b.AXIS_H                       # the crew sit on the hull axis, out of sight
    on_deck = v(38.0, deck + 0.2, 0.0)
    return [
        seat("Helm - steers, dives (Shift) and surfaces (Space); fires the Mk 48 torpedoes", v(26.0, inside), on_deck,
             ["Torpedo"]),
        seat("Weapons officer - fires the Tomahawks from the 12 VLS tubes", v(28.0, inside), on_deck, ["Tomahawk"]),
        seat("Crew", v(45.0, inside), on_deck),
        seat("Crew", v(60.0, inside), on_deck),
    ]


SOUND_MISSILE = {"Fire1P": "superbwarfare:bomb_release", "Fire3P": "superbwarfare:bomb_release",
                 "VehicleReload3p": "superbwarfare:missile_reload", "VehicleReloadSoundTime": 8,
                 "Change": "superbwarfare:into_missile", "Locking": "superbwarfare:javelin_locking",
                 "Locked": "superbwarfare:javelin_locked"}


def weapons():
    vls = [b.cell_point(d, th, 0.0, 0.0, 0.3) for _, d, th, _ in b.vls_cells()]
    torp = [b.torpedo_muzzle(i) for i, *_ in b.torpedo_doors()]
    torp_dirs = []
    for i, side, *_ in b.torpedo_doors():
        a = math.radians(4.0)                         # tubes angle out a little from the bow
        torp_dirs.append([round(side * math.sin(a), 4), 0.0, round(math.cos(a), 4)])
    hud = v(26.0, b.SAIL_TOP + 8.0)
    return {
        "Torpedo": {
            "AmmoType": "warfare_vehicles:mk48_torpedo",
            "Icon": "warfare_vehicles:textures/gui/weapon/mk48.png",
            "DefaultFireMode": "Semi", "AvailableFireModes": "Semi",
            "Magazine": 4, "EmptyReloadTime": 400,
            "Projectile": "warfare_vehicles:mk48_torpedo",
            "Name": "weapon.warfare_vehicles.mk48_torpedo",
            # 295 kg of explosive under the keel breaks a ship's back: a salvo of four sinks a destroyer
            "Damage": 600, "ExplosionDamage": 1800, "ExplosionRadius": 9,
            "Velocity": 0.4, "RPM": 60, "ProjectileLife": 1400, "DefaultZoom": 1.4,
            "SeekWeaponInfo": {"SeekDirection": "ClientCamera", "SeekRange": 260, "SeekAngle": 30,
                               "SeekTime": 30, "OnlyLockEntity": True, "MinTargetSize": 0.9},
            "ShootPos": {"Transform": "Vehicle", "ShootPositionForHud": hud,
                         "Positions": [px_to_data(p) for p in torp], "BoundUpWithAmmoAmount": True,
                         "Directions": torp_dirs},
            "SoundInfo": dict(SOUND_MISSILE, Fire1P="superbwarfare:bomb_release", Fire3P="superbwarfare:bomb_release"),
            "Crosshair": "@Empty", "CrosshairColor": "0x00AAFF", "SoundRadius": 24,
        },
        "Tomahawk": {
            "AmmoType": "warfare_vehicles:bgm_109_tomahawk",
            "Icon": "warfare_vehicles:textures/gui/weapon/tomahawk.png",
            "DefaultFireMode": "Semi", "AvailableFireModes": "Semi",
            "Magazine": 12, "EmptyReloadTime": 900,
            "Projectile": "warfare_vehicles:tomahawk_missile",
            "Name": "weapon.warfare_vehicles.bgm_109_tomahawk",
            "Damage": 400, "ExplosionDamage": 420, "ExplosionRadius": 14,
            "Velocity": 0.3, "RPM": 300, "ProjectileLife": 1200, "DefaultZoom": 1.4,
            "SeekWeaponInfo": {"SeekDirection": "ClientCamera", "SeekRange": 400, "SeekAngle": 25,
                               "SeekTime": 30, "OnlyLockEntity": True, "MaxTargetHeight": 32,
                               "MinTargetSize": 0.9},
            "ShootPos": {"Transform": "Vehicle", "ShootPositionForHud": hud,
                         "Positions": [px_to_data(p) for p in vls], "BoundUpWithAmmoAmount": True,
                         "Directions": [[0, 1, 0]]},
            "SoundInfo": SOUND_MISSILE,
            "Crosshair": "@Empty", "CrosshairColor": "0x00AAFF", "SoundRadius": 24,
        },
    }


def terrain():
    pts = []
    for z in (-34.0, -17.0, 0.0, 17.0, 34.0):
        for x in (-2.5, 0.0, 2.5):
            pts.append([x, 0, z])
    return pts


def build():
    data = {
        "ID": "warfare_vehicles:virginia",
        "MaxHealth": 5000,
        "MaxEnergy": 16000000,
        "OBB": hull_boxes(),
        "Seats": seats(),
        "Weapons": weapons(),
        "EngineType": "Ship",
        "EngineInfo": {"Buoyancy": 0.35, "EnergyCostRate": 60, "MaxForwardSpeedRate": 0.9,
                       "MaxBackwardSpeedRate": 0.2, "Increment": 0.03, "Decrement": 0.015,
                       "SteeringSpeed": 0.1, "BodyPitchRate": 0.0, "BodyPitchRoll": 0.0},
        "RotateOffsetHeight": 1.5,
        "InertiaRotateRate": 0,
        "TerrainCompat": terrain(),
        "TerrainCompatRotateRate": 0.0,
        "Mass": 0.95,
        "UpStep": 0.0,
        "AllowFreeCam": True,
        "Type": "Boat",
        "ContainerIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "VehicleIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "HUDColor": "0x00AAFF",
        "HudType": "@Default",
        "ThirdPersonCameraPos": [0, 20.0, 60.0],
        "DamageModifiers": ["minecraft:arrow * 0.02", "minecraft:mob_attack * 0.05",
                            "minecraft:player_attack * 0.05", "#superbwarfare:projectile * 0.05",
                            "All * 0.6", "All - 20"],
        "DestroyInfo": {"ParticleType": "Large", "ExplosionDamage": 600, "ExplosionRadius": 18,
                        "CrashPassengers": True},
    }
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, 'w') as f:
        json.dump(data, f, indent=2)
    client = {"Models": [{"Model": "warfare_vehicles:models/bedrock/vehicle/virginia.geo.json",
                          "Texture": "warfare_vehicles:textures/bedrock/vehicle/virginia.png"}],
              "Animation": "warfare_vehicles:animations/bedrock/vehicle/virginia.animation.json"}
    with open(CLIENT, 'w') as f:
        json.dump(client, f, indent=2)
    print("wrote", os.path.relpath(DATA), "and", os.path.relpath(CLIENT))


if __name__ == '__main__':
    build()
