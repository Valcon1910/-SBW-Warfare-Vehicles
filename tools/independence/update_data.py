#!/usr/bin/env python3
"""
For both ships (normal and strike module) writes data/warfare_vehicles/sbw/vehicles/<name>.json (hitboxes, seats, cameras, weapons,
terrain points) and the client file assets/.../sbw/vehicles/<name>.json from the generator's
geometry, so they stay in step with the model. Data frame: blocks, x = port, y = up from the
entity's origin (FLOAT_RAISE below the waterline), z = forward.

The LAST boxes of "OBB" have a fixed order LittoralCombatShip.getOBBs() relies on: the closed
hangar doors, the raised side ramp, then the RAMP_STEPS steps of the lowered ramp.

Run:  python3 tools/independence/update_data.py   (after build_independence.py)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_independence as b  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources'))
S = b.SCALE
RAMP_STEPS = 8


def v(d, h, w=0.0):
    """Ship coords (metres) -> data coords (blocks)."""
    return [round(w / S, 3), round((h + b.FLOAT_RAISE) / S, 3), round(-(d - b.MID) / S, 3)]


def box(d0, d1, h0, h1, w0, w1):
    return {"Size": [round((w1 - w0) / 2 / S, 3), round((h1 - h0) / 2 / S, 3), round((d1 - d0) / 2 / S, 3)],
            "Position": v((d0 + d1) / 2, (h0 + h1) / 2, (w0 + w1) / 2)}


def sides(d0, d1, h0, h1, w0, w1):
    return [box(d0, d1, h0, h1, w0, w1), box(d0, d1, h0, h1, -w1, -w0)]


def hull_boxes(strike):
    out = [box(3.0, 21.0, -4.2, 5.6, -1.9, 1.9),                      # main hull
           box(21.0, 50.0, -4.27, 4.4, -4.2, 4.2),
           box(50.0, 122.0, -4.27, 4.0, -5.5, 5.5)]
    for d0, d1 in ((0.0, 8.0), (8.0, 16.0), (16.0, 27.0), (27.0, 43.5)):   # bow
        (_, h0, wa), (_, h1, wb) = (b.edge_at(t, (d0 + d1) / 2) for t in (b.CHINE, b.DECK_EDGE))
        out.append(box(d0, d1, h0, h1, -max(wa, wb), max(wa, wb)))
    out += [box(43.5, 49.0, 3.9, 11.4, -7.8, 7.8), box(49.0, 54.0, 3.9, b.FLIGHT, -11.4, 11.4),
            box(54.0, b.BAY['d0'], 3.9, b.FLIGHT, -13.6, 13.6)]
    out += sides(57.0, 122.0, -2.2, 3.9, 12.6, 15.6)                  # side hulls
    out.append(box(b.BAY['d0'], 122.0, 3.7, b.BAY['h0'], -15.2, 15.2))     # floor of the mission bay
    # bay walls: port whole, starboard with the ramp's doorway
    h0, h1, w0 = b.BAY['h0'], b.BAY['h1'], b.BAY['w']
    w1, r = 13.9, b.RAMP
    out += [box(b.BAY['d0'], b.BAY['d1'], h0, h1, w0, w1), box(b.BAY['d0'], r['d0'], h0, h1, -w1, -w0),
            box(r['d1'], b.BAY['d1'], h0, h1, -w1, -w0), box(b.BAY['d1'], 124.5, h0, h1, -13.6, 13.6)]
    out.append(box(b.BAY['d0'], 128.2, h1, b.FLIGHT, -b.TOP_W, b.TOP_W))    # flight deck
    for d0, d1 in b.CONTAINERS:
        out.append(box(d0, d1, h0, h0 + 2.6, 9.1, 11.6))
    # deckhouse, hangar and what stands on the roof
    g = b.HANGAR
    out += [box(44.6, 49.0, b.DECK_F, b.ROOF, -5.8, 5.8), box(49.0, 53.0, b.FLIGHT, b.ROOF, -8.4, 8.4),
            box(53.0, g['d0'], b.FLIGHT, b.ROOF, -9.8, 9.8), box(g['d0'], 82.4, g['h1'], b.ROOF, -9.0, 9.0)]
    out += sides(g['d0'], 80.0, b.FLIGHT, g['h1'], g['w'], 9.8)
    out += sides(80.0, 82.8, b.FLIGHT, g['h1'], b.DOOR_W[1], 8.6)
    out += [box(51.4, 65.4, b.ROOF, b.ROOF2, -3.6, 3.6), box(55.4, 59.2, b.ROOF2, 33.9, -0.9, 0.9)]
    if strike:
        q = b.SSMM
        out.append(box(q['d0'], q['d1'], b.DECK_F, b.DECK_F + q['h'], -q['w'], q['w']))
        out += [box(d - 1.0, d + 1.0, b.DECK_F, b.DECK_F + 2.6, -2.1, 2.1) for d, _ in b.NSM]
        out += [box(d - 1.3, d + 1.3, b.ROOF, b.ROOF + 0.55, w - 1.3, w + 1.3) for _, d, w in b.MK46]
    else:
        out.append(box(b.RAM_D - 1.0, b.RAM_D + 1.0, b.ROOF, b.RAM_BASE, -1.0, 1.0))
    # the moving ones, in the order LittoralCombatShip expects
    out.append(box(82.2, 83.2, b.FLIGHT, g['h1'], -b.DOOR_W[1], b.DOOR_W[1]))
    out.append(box(r['d0'], r['d1'], h0, h1, -w1, -w0))
    foot, run = b.RAMP_FOOT, math.sqrt(b.RAMP_LEN ** 2 - (h0 - b.RAMP_FOOT) ** 2)
    hinge = b.side_w(h0)
    slope = RAMP_STEPS - 1
    for i in range(slope):
        k0, k1 = i / slope, (i + 1) / slope
        top = h0 - (h0 - foot) * (k0 + k1) / 2
        out.append(box(r['d0'], r['d1'], top - 0.6, top, -(hinge + run * k1), -(hinge + run * k0)))
    # one more at the waterline, reaching below it, for swimmers to climb out on
    out.append(box(r['d0'], r['d1'], -3.0, -0.1, -(hinge + run + 0.8), -(hinge + run)))
    return out


ALL_ROUND = {"HidePassenger": True, "BanHand": True, "IsEnclosed": True, "MinYaw": -180, "MaxYaw": 180}
ON_PAD = (88.5, b.FLIGHT + 0.2)


def seat(comment, pos, camera, dismount, weapons=None, **extra):
    s = {"__comment": comment, "Transform": "Vehicle", "Position": pos}
    if camera:
        s["CameraPos"] = {"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": camera}
        s.update(ALL_ROUND)
    s.update(extra)
    if weapons:
        s["Weapons"] = weapons
    s["DismountInfo"] = {"Transform": "Vehicle", "Position": dismount}
    return s


BRIDGE_CAMERA = v(51.0, b.ROOF + 4.0)


def pad_seats():
    d, h = ON_PAD
    return [seat("Helipad - sitting here opens the helicopter deployment menu (crates in the ship's inventory)",
                 v(87.0, b.FLIGHT, 1.5), None, v(d, h, 3.0)),
            seat("Auto-Mount - boarding this seat transfers you into the parked aircraft",
                 v(87.0, b.FLIGHT, -1.5), None, v(d, h, -3.0))]


def strike_seats():
    out = [seat("Helm - steers the ship, fires the Naval Strike Missiles and Hellfires (land and sea targets) and the SRBOC decoys",
                v(50.0, 13.5, 1.6), BRIDGE_CAMERA, v(60.0, b.FLIGHT + 0.2, 11.0), ["Nsm", "Hellfire"], MinPitch=-60, MaxPitch=80)]
    for side, d, w in b.MK46:
        s = 1 if w > 0 else -1
        out.append(seat(f"Gunner - 30 mm Mk 46 {'port' if s > 0 else 'starboard'}", v(d, b.ROOF, w), v(d + 0.5, b.ROOF + 4.2, w),
                        v(d - 3.0, b.ROOF + 0.2, w), ["Mk46Left" if s > 0 else "Mk46Right"], MinPitch=-60, MaxPitch=60))
    return out + pad_seats()


def seats():
    out = [
        seat("Helm - steers the ship, fires the SeaRAM (needs a locked target in the air) and the SRBOC decoys",
             v(50.0, 13.5, 1.6), BRIDGE_CAMERA, v(60.0, b.FLIGHT + 0.2, 11.0), ["SeaRam"], MinPitch=-60, MaxPitch=80),
        seat("Gunner - the 57 mm Mk 110 on the forecastle", v(b.GUN_D, 7.0), v(b.GUN_D + 3.0, b.DECK_F + 6.5),
             v(30.0, b.DECK_F + 0.2, 0.0), ["Mk110"], MinPitch=-30, MaxPitch=77, Sensitivity=[0.5, 0.7, 0.9]),
    ]
    for name, d, deck, w in b.M2:
        s = 1 if w > 0 else -1
        back = 0.2 if name.startswith("Fwd") else 1.0            # the deckhouse is close behind the forward pair
        out.append(seat(f"Gunner - .50 calibre machine gun {name}", v(d, deck, w - s * back),
                        v(d, deck + 2.6, w - s * back), v(d + 2.0, deck + 0.2, w + s * (0.3 - back)), ["M2" + name], MinPitch=-60, MaxPitch=70))
    return out + pad_seats()


def weapons():
    def at(d, h, w=0.0, directions=("Passenger",)):
        return {"Transform": "Vehicle", "Positions": [v(d, h, w)], "Directions": list(directions)}
    out = {
        "SeaRam": {
            "AmmoType": "warfare_vehicles:rim_116_ram",
            "Icon": "warfare_vehicles:textures/gui/weapon/searam.png",
            "DefaultFireMode": "Semi", "AvailableFireModes": "Semi",
            "Magazine": len(b.ram_cells()), "EmptyReloadTime": 500,
            "Projectile": "warfare_vehicles:rim_116_missile",
            "Name": "weapon.warfare_vehicles.rim_116_ram",
            "Damage": 80, "ExplosionDamage": 40, "ExplosionRadius": 4,
            "Velocity": 1.5, "RPM": 120, "ProjectileLife": 120, "DefaultZoom": 1.4,
            "SeekWeaponInfo": {"SeekDirection": "ClientCamera", "SeekRange": 220, "SeekAngle": 35, "SeekTime": 6,
                               "OnlyLockEntity": True, "MinTargetHeight": 8, "MinTargetSize": 0.1},
            "ShootPos": at(b.RAM_D, b.RAM_TRUN),
            "SoundInfo": {"Fire1P": "superbwarfare:bomb_release", "Fire3P": "superbwarfare:bomb_release",
                          "VehicleReload3p": "superbwarfare:missile_reload", "VehicleReloadSoundTime": 8,
                          "Change": "superbwarfare:into_missile", "Locking": "superbwarfare:javelin_locking",
                          "Locked": "superbwarfare:javelin_locked"},
            "Crosshair": "@Empty", "CrosshairColor": "0x00AAFF", "SoundRadius": 24,
        },
        "Mk110": {
            # 220 rounds a minute, 120 of them ready in the mount; the 3P shell bursts beside its target
            "AmmoType": "superbwarfare:medium_shell_aa",
            "Icon": "superbwarfare:textures/overlay/vehicle/weapon/icons/he_shell.png",
            "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "warfare_vehicles:aa_shell", "ShellType": "HE",
            "Magazine": 60, "EmptyReloadTime": 160, "RPM": 220, "DefaultZoom": 3,
            "Velocity": 18.0, "Gravity": 0.05, "Damage": 60, "ExplosionDamage": 45, "ExplosionRadius": 4,
            "ShootAnimationTime": 4, "RecoilTime": 0, "Spread": 0.35, "ProjectileLife": 60,
            "Crosshair": "@VehicleDynamicCross", "CrosshairZooming": "@VehicleCnHpjZooming",
            "Name": "weapon.warfare_vehicles.mk110_57mm",
            "SeekWeaponInfo": {"SeekDirection": "ClientCamera", "SeekRange": 512, "SeekAngle": 20, "SeekTime": 8,
                               "MinTargetSize": 0.1, "OnlyLockEntity": True, "CalculateTrajectory": True},
            "SoundInfo": {"Fire1P": "superbwarfare:bradley_cannon_fire_1p", "Fire3P": "superbwarfare:bradley_cannon_fire_3p",
                          "Fire3PFar": "superbwarfare:bradley_cannon_far", "Fire3PVeryFar": "superbwarfare:bradley_cannon_veryfar",
                          "VehicleReload3p": "superbwarfare:cannon_reload", "VehicleReloadSoundTime": 30,
                          "Change": "superbwarfare:into_cannon", "Locking": "superbwarfare:javelin_locking",
                          "Locked": "superbwarfare:javelin_locked"},
            "SoundRadius": 40,
            "ShootPos": at(b.GUN_D - 0.6, b.DECK_F + b.GUN_TRUN),
        },
    }
    for name, d, deck, w in b.M2:
        out["M2" + name] = {
            "AmmoType": "@HeavyAmmo",
            "Icon": "superbwarfare:textures/overlay/vehicle/weapon/icons/gun_12_7mm.png",
            "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "superbwarfare:projectile",
            "RPM": 500, "Velocity": 25, "Damage": 40, "BypassesArmor": 0.6, "Spread": 0.25, "DefaultZoom": 2,
            "RecoilTime": 0, "HeatPerShoot": 4, "NaturalCooldown": 1, "ShootAnimationTime": 1,
            "Name": "weapon.superbwarfare.50_cal_gun",
            "Crosshair": "@VehicleCommonGun", "CrosshairColor": "0x66FF00",
            "SoundInfo": {"Fire1P": "superbwarfare:m_2_hb_fire_1p", "Fire3P": "superbwarfare:m_2_hb_fire_3p",
                          "Fire3PFar": "superbwarfare:m_2_hb_far", "Fire3PVeryFar": "superbwarfare:m_2_hb_veryfar",
                          "Change": "superbwarfare:into_cannon"},
            "SoundRadius": 16,
            "ShootPos": at(d, deck + b.M2_PIVOT + b.M2_TRUN, w),
        }
    return out


MISSILE_SOUNDS = {"Fire1P": "superbwarfare:bomb_release", "Fire3P": "superbwarfare:bomb_release",
                  "VehicleReload3p": "superbwarfare:missile_reload", "VehicleReloadSoundTime": 8,
                  "Change": "superbwarfare:into_missile", "Locking": "superbwarfare:javelin_locking",
                  "Locked": "superbwarfare:javelin_locked"}


def surface_missile(positions, hud, **extra):
    """A helm missile for land and sea targets: seeks along the crosshair, fired up out of its cell."""
    return {"DefaultFireMode": "Semi", "AvailableFireModes": "Semi", "DefaultZoom": 1.4,
            "ShootPos": {"Transform": "Vehicle", "ShootPositionForHud": hud, "Positions": positions,
                         "BoundUpWithAmmoAmount": True, "Directions": [[0, 1, 0]]},
            "SoundInfo": MISSILE_SOUNDS, "Crosshair": "@Empty", "CrosshairColor": "0x00AAFF", "SoundRadius": 24, **extra}


def seek(reach, angle, time):
    return {"SeekDirection": "ClientCamera", "SeekRange": reach, "SeekAngle": angle, "SeekTime": time,
            "OnlyLockEntity": True, "MaxTargetHeight": 32, "MinTargetSize": 0.9}


def strike_weapons():
    out = {
        "Nsm": surface_missile(
            [v(*b.nsm_axis(d, s, row, b.NSM_LEN / 2 + 0.3)) for d, s, row in b.nsm_tubes()], BRIDGE_CAMERA,
            AmmoType="warfare_vehicles:rgm_184_nsm", Icon="warfare_vehicles:textures/gui/weapon/nsm.png",
            Magazine=len(b.nsm_tubes()), EmptyReloadTime=700, Projectile="warfare_vehicles:nsm_missile",
            Name="weapon.warfare_vehicles.rgm_184_nsm", Damage=320, ExplosionDamage=260, ExplosionRadius=10,
            Velocity=0.6, RPM=60, ProjectileLife=1000, SeekWeaponInfo=seek(400, 25, 25)),
        "Hellfire": surface_missile(
            [v(d, b.DECK_F + b.SSMM['h'] + 0.4, w) for d, w in b.ssmm_cells()], BRIDGE_CAMERA,
            AmmoType="superbwarfare:medium_anti_ground_missile", Icon="warfare_vehicles:textures/gui/weapon/hellfire.png",
            Magazine=len(b.ssmm_cells()), EmptyReloadTime=500, Projectile="warfare_vehicles:hellfire_missile",
            Name="weapon.warfare_vehicles.agm_114_hellfire", Damage=700, ExplosionDamage=90, ExplosionRadius=7,
            Velocity=1.0, RPM=120, ProjectileLife=300, SeekWeaponInfo=seek(300, 25, 12)),
    }
    # the Zumwalt's 30 mm Mk 46 mounts, the same weapon
    with open(os.path.join(ROOT, 'data', 'warfare_vehicles', 'sbw', 'vehicles', 'zumwalt.json')) as f:
        mk46 = json.load(f)["Weapons"]["Mk46Left"]
    for side, d, w in b.MK46:
        out["Mk46Left" if w > 0 else "Mk46Right"] = {**mk46, "ShootPos": {
            "Transform": "Vehicle", "Positions": [v(d - b.MK46_AHEAD, b.ROOF + b.MK46_TRUN, w)], "Directions": ["Passenger"]}}
    return out


def build(name, strike):
    data = {
        "ID": "warfare_vehicles:" + name,
        "MaxHealth": 2200,                       # 3,100 t of aluminium: far lighter built than the destroyer
        "MaxEnergy": 6000000,
        "OBB": hull_boxes(strike),
        "Seats": strike_seats() if strike else seats(),
        "Weapons": strike_weapons() if strike else weapons(),
        "EngineType": "Ship",
        "EngineInfo": {"Buoyancy": 0.35, "EnergyCostRate": 90, "MaxForwardSpeedRate": 0.9,
                       "MaxBackwardSpeedRate": 0.2, "Increment": 0.03, "Decrement": 0.015,
                       "SteeringSpeed": 0.1, "BodyPitchRate": 0.0, "BodyPitchRoll": 0.0},
        "RotateOffsetHeight": 1.5,
        "InertiaRotateRate": 0,
        "TerrainCompat": [[x, 0, z] for z in (-36.0, -18.0, 0.0, 18.0, 36.0) for x in ((-3.0, 0, 3.0) if z > 0 else (-9.0, 0, 9.0))],
        "TerrainCompatRotateRate": 0.0,
        "Mass": 0.95,
        "UpStep": 0.0,
        "AllowFreeCam": True,
        "Type": "Boat",
        "ContainerIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "HasDecoy": True, "SmokeDecoy": False,
        "VehicleIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "HUDColor": "0x00AAFF",
        "HudType": "@Default",
        "ThirdPersonCameraPos": [0, 18.0, 46.0],
        "DamageModifiers": ["minecraft:arrow * 0.05", "minecraft:mob_attack * 0.1",
                            "minecraft:player_attack * 0.1", "#superbwarfare:projectile * 0.07",
                            "@superbwarfare:cannon_shell * 1.2", "All * 0.7", "All - 10"],
        "DestroyInfo": {"ParticleType": "Large", "ExplosionDamage": 400, "ExplosionRadius": 12,
                        "CrashPassengers": True},
    }
    # both ships share the texture
    client = {"Models": [{"Model": f"warfare_vehicles:models/bedrock/vehicle/{name}.geo.json",
                          "Texture": "warfare_vehicles:textures/bedrock/vehicle/independence.png"}],
              "Animation": f"warfare_vehicles:animations/bedrock/vehicle/{name}.animation.json"}
    for side, content in (("data", data), ("assets", client)):
        path = os.path.join(ROOT, side, 'warfare_vehicles', 'sbw', 'vehicles', name + '.json')
        with open(path, 'w') as f:
            json.dump(content, f, indent=2)
        print("wrote", os.path.relpath(path))
    print(len(data['OBB']), "boxes")


if __name__ == '__main__':
    for strike, name in enumerate(b.NAMES):
        build(name, bool(strike))
