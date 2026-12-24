"""
Writes the B-52's vehicle data (data/warfare_vehicles/sbw/vehicles/b_52h.json) from the model's
dimensions in build_b52.py: hit boxes, seats, gear points and where the bombs and missiles hang.
Local blocks: +x port, +y up, +z forward of ORIGIN.
"""
import json
import os

import build_b52 as b

OUT = os.path.normpath(os.path.join(b.ASSETS, '..', '..', 'data', 'warfare_vehicles', 'sbw', 'vehicles', b.NAME + '.json'))
ICONS = "superbwarfare:textures/overlay/vehicle/weapon/icons/"
SOUND = "superbwarfare:"


def at(d, h, w=0.0):
    return [round(w, 3), round(h, 3), round(b.ORIGIN - d, 3)]


def box(d0, d1, h0, h1, w0, w1, part=None):
    o = {"Size": [round((w1 - w0) / 2, 3), round((h1 - h0) / 2, 3), round((d1 - d0) / 2, 3)],
         "Position": at((d0 + d1) / 2, (h0 + h1) / 2, (w0 + w1) / 2)}
    return {"Part": part, **o} if part else o


def boxes():
    out = [box(0.4, 3.0, 2.2, 4.6, -1.0, 1.0), box(3.0, 40.0, b.BELLY, b.TOP, -b.HALF, b.HALF),
           box(40.0, 47.2, 2.4, b.TOP, -1.1, 1.1),
           box(39.8, 44.0, b.TOP, 9.0, -0.25, 0.25), box(42.5, 46.0, 9.0, 12.4, -0.2, 0.2)]
    spans = (1.5, 6.0, 10.5, 15.0, 19.5, 24.0, 28.2)
    for w0, w1 in zip(spans, spans[1:]):
        w = (w0 + w1) / 2
        h, t = b.chord_h(w), max(0.25, 0.45 * b.thick(w))
        for lo, hi in ((w0, w1), (-w1, -w0)):
            out.append(box(b.le(w), b.te(w), h - t, h + t, lo, hi))
    for lo, hi in ((0.6, 7.9), (-7.9, -0.6)):
        out.append(box(41.6, 46.4, b.STAB_H - 0.2, b.STAB_H + 0.2, lo, hi))
    for i, (d, w, h) in enumerate(b.PODS):
        for s in (1, -1):
            lo, hi = sorted((s * (w - 1.75), s * (w + 1.75)))
            out.append(box(d, d + 5.3, h - 0.9, h + 0.9, lo, hi, "SubEngine" if i else "MainEngine"))
    return out


def seat(note, d, h, w, exit_at, **more):
    return {"__comment": note, "IsEnclosed": True, "BanHand": True, "Transform": "Vehicle", "Position": at(d, h, w), **more,
            "DismountInfo": {"Transform": "Vehicle", "Position": at(*exit_at)}}


def gunner(note, weapon, spot, exit_at, yaw, pitch, facing=0):
    """The turret's line of sight is the gunner's own (B52Entity), so the seat only limits it."""
    return seat(note, 6.2, 3.2, 0.0, exit_at, HidePassenger=True, RotateWithVehicle=True, **({"Orientation": facing} if facing else {}),
                MinYaw=-yaw, MaxYaw=yaw, MinPitch=pitch[0], MaxPitch=pitch[1], Sensitivity=[0.6, 0.6, 0.6],
                CameraPos={"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": at(*spot)}, Weapons=[weapon], HasThermalImaging=True)


LOCK_SOUNDS = {"Locking": SOUND + "missile_locking", "Locked": SOUND + "missile_locked"}


def gun(name, spot, rpm, velocity=19.0, damage=26, spread=0.7, heat=1.5, lock=True, sound="bradley_cannon"):
    g = {"Icon": ICONS + "cannon_20mm_aa.png", "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
         "Projectile": SOUND + "small_cannon_shell", "ShellType": "AA", "RPM": rpm, "DefaultZoom": 3, "Velocity": velocity, "Gravity": 0.03,
         "Damage": damage, "ExplosionDamage": 8, "ExplosionRadius": 2.2, "ProjectileLife": 32, "Spread": spread,
         "HeatPerShoot": heat, "NaturalCooldown": 1.2, "RecoilTime": 0, "Crosshair": "@VehicleDynamicCross", "CrosshairZooming": "@VehicleCnHpjZooming",
         "Name": "weapon.warfare_vehicles." + name,
         "SoundInfo": {"Fire1P": SOUND + sound + "_fire_1p", "Fire3P": SOUND + sound + "_fire_3p", "Fire3PFar": SOUND + sound + "_far",
                       "Fire3PVeryFar": SOUND + sound + "_veryfar", "Change": SOUND + "into_cannon", **LOCK_SOUNDS},
         "SoundRadius": 32, "AmmoType": ["superbwarfare:small_shell_aa", {"Ammo": "superbwarfare:small_shell_he", "Override": {
             "Icon": ICONS + "cannon_20mm_he.png", "ShellType": "HE", "ExplosionDamage": 14, "ExplosionRadius": 3}}],
         "ShootPos": {"Transform": "Vehicle", "Positions": [at(*spot)], "Directions": ["Passenger"]}}
    if lock:
        g["SeekWeaponInfo"] = {"SeekDirection": "ClientCamera", "SeekRange": 512, "SeekAngle": 18, "SeekTime": 12, "MinTargetSize": 0.5,
                               "OnlyLockEntity": True}
    return g


def bay(count):
    return {"Transform": "Vehicle", "ShootPositionForHud": at(19.1, 1.6), "ShootDirectionForHud": "Bomb",
            "Positions": [at(*b.BOMBS[i % len(b.BOMBS)]) for i in range(count)], "BoundUpWithAmmoAmount": True, "Directions": ["DeltaMovement"],
            "ViewPosition": at(4.4, 1.2), "ViewDirection": "Bomb"}


BOMB_SOUNDS = {"Fire1P": SOUND + "bomb_release", "Fire3P": SOUND + "bomb_release", "VehicleReload3p": SOUND + "bomb_reload",
               "VehicleReloadSoundTime": 11, "Change": SOUND + "into_missile"}

BOMB = {"Icon": ICONS + "mk_82.png", "DefaultZoom": 2, "DefaultFireMode": "Auto", "AvailableFireModes": "Auto", "RPM": 240,
        "Magazine": 27, "EmptyReloadTime": 600, "Projectile": SOUND + "mk_82", "Gravity": 0.06, "Spread": 1.2,
        "Name": "weapon.superbwarfare.mk_82_bomb", "ExplosionDamage": 480, "ExplosionRadius": 14, "AddShooterDeltaMovement": True, "Velocity": 0.95,
        "ShootPos": bay(27), "SoundInfo": BOMB_SOUNDS, "Crosshair": "@AirBomb", "CrosshairColor": "0x66FF00", "SoundRadius": 8,
        "AmmoType": [{"Ammo": SOUND + "medium_aerial_bomb", "ShouldUnload": True},
                     {"Ammo": SOUND + "large_aerial_bomb", "ShouldUnload": True, "Override": {
                         "Icon": ICONS + "mk_84.png", "Name": "weapon.superbwarfare.mk_84_bomb", "Projectile": SOUND + "mk_84", "RPM": 90,
                         "Magazine": 9, "ExplosionDamage": 1400, "ExplosionRadius": 28, "ShootPos": bay(9)}}]}

ALCM = {"Icon": "warfare_vehicles:textures/gui/weapon/alcm.png", "DefaultFireMode": "Semi", "AvailableFireModes": "Semi", "DefaultZoom": 1.4, "RPM": 60,
        "Magazine": 12, "EmptyReloadTime": 700, "Projectile": "warfare_vehicles:alcm_missile", "Name": "weapon.warfare_vehicles.agm_86_alcm",
        "Damage": 650, "ExplosionDamage": 480, "ExplosionRadius": 14, "AddShooterDeltaMovement": True, "Velocity": 1.0, "ProjectileLife": 1500,
        "AmmoType": "warfare_vehicles:agm_86_alcm",
        # fired from the last round down, port and starboard in turn (B52Renderer hides them in the same order)
        "ShootPos": {"Transform": "Vehicle", "ShootPositionForHud": at(19.0, 2.2), "BoundUpWithAmmoAmount": True, "Directions": ["DeltaMovement"],
                     "Positions": [at(d + 3, h, s * (b.PYLON_W + w)) for d, h, w in b.STATIONS for s in (1, -1)]},
        "SeekWeaponInfo": {"SeekDirection": "ClientCamera", "SeekRange": 512, "SeekAngle": 20, "SeekTime": 15, "MaxTargetHeight": 32,
                           "MinTargetSize": 0.9, "OnlyLockEntity": True},
        "SoundInfo": {**BOMB_SOUNDS, **LOCK_SOUNDS}, "Crosshair": "@AirCraftMissile", "CrosshairColor": "0x66FF00", "SoundRadius": 24}

DOOR = (5.5, 0.3, 3.0)
DATA = {
    "ID": "warfare_vehicles:" + b.NAME, "MaxHealth": 1200, "MaxEnergy": 48000000, "MouseSensitivity": 0.2,
    "Type": "Airplane", "EngineType": "Aircraft",
    "EngineInfo": {"EnergyCostRate": 320, "Increment": 0.7, "Decrement": 0.5, "PitchSpeed": 0.35, "YawSpeed": 0.8, "RollSpeed": 0.22, "LiftSpeed": 1.05,
                   "SpeedRate": 0.75, "ClampPitch": 40, "ClampRoll": 45, "EngineStartSound": SOUND + "a_10a_engine_start", "EngineSoundVolume": 1.4},
    "EngineSound": SOUND + "a_10a_engine", "HudType": "@Aircraft", "HUDColor": "0x66FF00", "UpStep": 1.1, "Mass": 70, "AllowFreeCam": True,
    "HasDecoy": True, "SmokeDecoy": False, "DecoyMagazineSize": 32, "DecoyReloadTime": 600, "SendHitParticles": False,
    "RotateOffsetHeight": 3.4, "ThirdPersonCameraPos": [0, 5, 20],
    "TerrainCompat": [at(d, 0, s * b.GEAR_W) for d in b.GEAR_D for s in (1, -1)],
    "VehicleIcon": SOUND + "textures/gui/vehicle/type/aircraft.png", "ContainerIcon": SOUND + "textures/gui/vehicle/type/aircraft.png",
    "VehicleContainerType": "Huge", "DestroyInfo": {"ExplosionDamage": 1200, "ExplosionRadius": 26, "CrashPassengers": True},
    "DamageModifiers": ["minecraft:arrow * 0.1", "minecraft:mob_attack * 0.3", "minecraft:player_attack * 0.2", "minecraft:lava * 1.5",
                        "minecraft:explosion * 2", "minecraft:player_explosion * 2", "#superbwarfare:projectile * 0.06",
                        "superbwarfare:vehicle_strike * 12", "@superbwarfare:cannon_shell * 1.5", "@superbwarfare:small_cannon_shell * 0.6",
                        "All * 0.6", "All - 6"],
    "OBB": boxes(),
    "Seats": [
        seat("Pilot - flies, marks targets, drops the bombs and launches the cruise missiles", 3.4, 3.35, 0.62, DOOR, CanRotateHead=False,
             Sensitivity=[0, 0, 0], Pose="Pilot", Weapons=["Bomb", "Alcm"], HasThermalImaging=True,
             CameraPos={"Transform": "Vehicle", "Position": at(3.3, 4.5, 0.62), "UseFixedCameraPos": True, "UseAircraftCamera": True,
                        "AircraftCameraPos": [0, 11, -44]}),
        gunner("Tail gunner - 20 mm M61, rear cone", "TailGun", (46.0, 4.3), (45.0, 0.3, 3.0), 60, (-45, 45), 180),
        gunner("Upper gunner - forward upper turret", "DorsalGun", (8.4, 6.3), DOOR, 180, (-85, 8)),
        gunner("Lower gunner - forward lower turret", "VentralGun", (8.4, 0.4), DOOR, 180, (-8, 85)),
        seat("Co-pilot - passenger", 3.4, 3.35, -0.62, (5.5, 0.3, -3.0), RotateWithVehicle=True,
             CameraPos={"Transform": "Vehicle", "Position": at(3.3, 4.5, -0.62), "UseFixedCameraPos": True}, MinYaw=-100, MaxYaw=100, MinPitch=-60, MaxPitch=60),
    ],
    "Weapons": {
        "Bomb": BOMB, "Alcm": ALCM,
        "TailGun": gun("b52_tail_gun", (*b.TAIL_GUN, 0), 1200, damage=24, spread=0.9, heat=1.3),
        "DorsalGun": gun("b52_upper_turret", (8.4, 5.67, 0), 900),
        "VentralGun": gun("b52_lower_turret", (8.4, 1.01, 0), 900),
        "AutoTop": gun("b52_auto_turret", (31.0, 5.67, 0), 600, damage=18, spread=1.1, heat=0.8, lock=False),
        "AutoBelly": gun("b52_auto_turret", (31.4, 1.01, 0), 600, damage=18, spread=1.1, heat=0.8, lock=False),
    },
}

if __name__ == '__main__':
    with open(OUT, 'w') as f:
        json.dump(DATA, f, indent=2)
        f.write('\n')
    print("wrote", os.path.relpath(OUT))
