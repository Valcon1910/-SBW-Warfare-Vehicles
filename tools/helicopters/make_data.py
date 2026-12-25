#!/usr/bin/env python3
"""
Writes the vehicle data of the AH-64E and the Bell 360 (data/ and assets/warfare_vehicles/sbw/vehicles)
from the stations in build_ah64.py and build_bell360.py: hit boxes, seats, guns, missiles and pods.
Local blocks: +x port, +y up, +z forward of the rotor mast; stations are d (aft of the nose), h, w.
"""
import json
import os

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'main', 'resources')
SBW = "superbwarfare:"
ICONS = SBW + "textures/overlay/vehicle/weapon/icons/"
COLOUR = "0x00FF88"

GUN_SOUNDS = {"Fire1P": SBW + "mi_28_cannon_fire_1p", "Fire3P": SBW + "bmp_2_cannon_fire_3p", "Fire3PFar": SBW + "mi_28_cannon_far",
              "Fire3PVeryFar": SBW + "mi_28_cannon_veryfar", "Change": SBW + "into_cannon"}
MODIFIERS = ["minecraft:arrow * 0.1", "minecraft:mob_attack * 0.3", "minecraft:player_attack * 0.2"]


class Heli:
    def __init__(self, mast):
        self.mast = mast

    def at(self, d, h, w=0.0):
        return [round(w, 3), round(h, 3), round(self.mast - d, 3)]

    def box(self, d0, d1, h0, h1, w0, w1, part=None):
        o = {"Size": [round((w1 - w0) / 2, 3), round((h1 - h0) / 2, 3), round((d1 - d0) / 2, 3)],
             "Position": self.at((d0 + d1) / 2, (h0 + h1) / 2, (w0 + w1) / 2)}
        return {"Part": part, **o} if part else o

    def both(self, d0, d1, h0, h1, w0, w1, part=None):
        return [self.box(d0, d1, h0, h1, w0, w1, part), self.box(d0, d1, h0, h1, -w1, -w0, part)]

    def seat(self, note, body, eye, exit_at, **more):
        cam = more.pop("CameraPos")
        return {"__comment": note, "Transform": "Vehicle", "IsEnclosed": True, "Position": self.at(*body), **more,
                "CameraPos": {"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": self.at(*eye), **cam},
                "HasThermalImaging": True, "DismountInfo": {"Transform": "Vehicle", "Position": self.at(*exit_at)}}

    def pilot(self, body, eye, exit_at, weapons, camera):
        return self.seat("Pilot - flies and has all the missiles and rockets", body, eye, exit_at, Sensitivity=[0, 0, 0], Pose="Pilot",
                         CanRotateHead=False, MinPitch=-80, MaxPitch=80, MinYaw=-80, MaxYaw=80, Weapons=weapons,
                         CameraPos={"UseAircraftCamera": True, "AircraftCameraPos": camera})

    def gunner(self, body, eye, exit_at, sight, yaw, pitch):
        return self.seat("Gunner - chin gun, laid by eye or through the nose sight", body, eye, exit_at, Sensitivity=[0.59, 0.8, 0.9],
                         MinPitch=pitch[0], MaxPitch=pitch[1], MinYaw=-yaw, MaxYaw=yaw, Weapons=["Cannon"],
                         CameraPos={"ZoomPosition": self.at(*sight), "ZoomDirection": "Barrel"})

    def turret(self, ring, trunnion):
        a, b = self.at(*ring), self.at(*trunnion)
        return {"TurretPos": a, "BarrelPos": [round(q - p, 3) for p, q in zip(a, b)]}

    def hellfire(self, places, order, eye, seconds):
        """``order``: which place each round hangs in; the last of the list goes first (AttackHelicopterRenderer hides them so)."""
        return {"AmmoType": SBW + "medium_anti_ground_missile", "Icon": ICONS + "agm_65.png", "DefaultFireMode": "Semi", "AvailableFireModes": "Semi",
                "RPM": 90, "Magazine": 8, "EmptyReloadTime": seconds * 20, "Projectile": "warfare_vehicles:hellfire_missile",
                "Name": "weapon.warfare_vehicles.agm_114_hellfire", "Damage": 700, "ExplosionDamage": 90, "ExplosionRadius": 7, "Velocity": 3, "DefaultZoom": 3,
                "SeekWeaponInfo": {"SeekDirection": "Default", "SeekRange": 384, "SeekAngle": 20, "SeekTime": 25, "MaxTargetHeight": 32,
                                   "MinTargetSize": 0.9, "OnlyLockEntity": True},
                "Crosshair": "@VehicleCommonSeekMissile", "CrosshairZooming": "@VehicleCommonSeekMissile", "CrosshairColor": COLOUR,
                "SoundInfo": {"Fire1P": SBW + "bomb_release", "Fire3P": SBW + "bomb_release", "VehicleReload3p": SBW + "bomb_reload",
                              "VehicleReloadSoundTime": 11, "Change": SBW + "into_missile", "Locking": SBW + "javelin_locking", "Locked": SBW + "javelin_locked"},
                "SoundRadius": 8, "ShootPos": {"Transform": "Vehicle", "ShootPositionForHud": self.at(*eye),
                                               "Positions": [self.at(*places[i]) for i in order], "BoundUpWithAmmoAmount": True}}


def gun(name, icon, muzzle, rpm, damage, blast, radius, velocity, heat, spread):
    return {"DefaultFireMode": "Auto", "AvailableFireModes": "Auto", "Projectile": SBW + "small_cannon_shell", "Icon": ICONS + icon, "DefaultZoom": 3,
            "RPM": rpm, "Velocity": velocity, "Damage": damage, "ExplosionDamage": blast, "ExplosionRadius": radius, "HeatPerShoot": heat, "NaturalCooldown": 1,
            "RecoilTime": 10, "RecoilForce": 0.25, "Spread": spread, "Name": "weapon.warfare_vehicles." + name, "SoundInfo": GUN_SOUNDS,
            "Crosshair": "@VehicleCommonGunDynamic", "CrosshairColor": COLOUR, "SoundRadius": 22, "AmmoType": SBW + "small_shell_he",
            "ShootPos": {"Transform": "Barrel", "Positions": [[0, 0, muzzle]], "Directions": ["Barrel"]},
            "BoundBonesYaw": ["move_flirYaw"], "BoundBonesPitch": ["move_flirPitch"]}


def data(ident, health, energy, engine, camera, contact, armour, heli, **parts):
    return {"ID": "warfare_vehicles:" + ident, "MaxHealth": health, "MaxEnergy": energy, "Type": "Helicopter", "EngineType": "Helicopter",
            "EngineInfo": {**engine, "EngineStartSound": SBW + "mi_28_engine_start", "EngineSoundVolume": 1.5}, "EngineSound": SBW + "mi_28_engine",
            "HudType": "@Helicopter", "HUDColor": COLOUR, "HasDecoy": True, "SmokeDecoy": False, "AllowFreeCam": True, "ThirdPersonCameraPos": camera,
            "PassengerRenderScale": 0.75, "UpStep": 1.1, "RotateOffsetHeight": 1.8, "Mass": 1.0, "TurretTurnSpeed": [18, 18], "TurretControllerIndex": 1,
            "TerrainCompat": contact, "TerrainCompatRotateRate": 0.18,
            "DamageModifiers": MODIFIERS + armour,
            "DestroyInfo": {"ParticleType": "Large", "ExplosionDamage": 250, "ExplosionRadius": 10, "CrashPassengers": True},
            "VehicleIcon": f"warfare_vehicles:textures/vehicle_icon/{ident}_icon.png", "ContainerIcon": SBW + "textures/gui/vehicle/type/helicopter.png", **parts}


def apache():
    a = Heli(4.92)
    rails = [(3.92, h, s * 1.59 + x) for s in (1, -1) for h in (1.03, .69) for x in (.19, -.19)]
    hud = (3.4, 2.66)
    pods = [a.at(4.0, 1.10, -2.30), a.at(4.0, 1.10, 2.30)]
    hydra = {"AmmoType": SBW + "small_rocket", "Icon": ICONS + "small_rocket.png", "DefaultZoom": 2, "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
             "Magazine": 38, "EmptyReloadTime": 200, "Projectile": "warfare_vehicles:hydra_rocket", "Spread": 0.2, "Name": "weapon.warfare_vehicles.70mm_hydra_rocket",
             "RPM": 420, "Damage": 75, "ExplosionDamage": 38, "ExplosionRadius": 5, "Gravity": 0.02, "Velocity": 15,
             "ShootPos": {"Transform": "Vehicle", "ShootPositionForHud": a.at(*hud), "ShootDirectionForHud": [0, 0.018, 1], "Positions": pods,
                          "Directions": [[0, 0.02, 1], [0, 0.02, 1]]},
             "SoundInfo": {"Fire1P": SBW + "small_rocket_fire_1p", "Fire3P": SBW + "small_rocket_fire_3p", "VehicleReload3p": SBW + "missile_reload",
                           "VehicleReloadSoundTime": 7, "Change": SBW + "into_missile"}, "Crosshair": "@Empty", "SoundRadius": 12}
    return data(
        "ah_64e", 400, 10000000, {"EnergyCostRate": 320, "Increment": 0.85, "Decrement": 0.9, "PitchSpeed": 0.8, "YawSpeed": 0.9, "RollSpeed": 0.65, "LiftSpeed": 0.95, "Speed": 1.0},
        [0, 3.2, 14], [a.at(4.0, 0, 1.0), a.at(4.0, 0, -1.0), a.at(14.3, 0)],
        ["#superbwarfare:projectile * 0.02", "superbwarfare:vehicle_strike * 6", "@superbwarfare:cannon_shell * 1.4", "@superbwarfare:small_cannon_shell * 0.7", "All * 0.7", "All - 10"], a,
        OBB=[a.box(0.1, 1.4, 1.0, 2.0, -.35, .35), a.box(1.4, 7.9, .8, 2.3, -.6, .6), a.box(1.5, 5.0, 2.3, 2.9, -.45, .45), a.box(7.9, 13.0, 1.5, 2.5, -.4, .4),
             a.box(13.0, 14.8, 1.5, 2.7, -.25, .25), a.box(13.2, 14.9, 2.7, 5.3, -.2, .9, "SubEngine"), a.box(4.5, 5.7, 3.1, 4.0, -.4, .4),
             *a.both(4.9, 7.9, 2.1, 3.15, .6, 1.62, "MainEngine"), *a.both(4.2, 5.7, .6, 2.0, .9, 2.6), a.box(13.6, 14.6, 1.9, 2.1, -1.7, 1.7)],
        **a.turret((2.62, .96), (2.66, .59)), TurretPitchRange=[-60, 11],
        Seats=[a.pilot((3.40, 1.36), hud, (3.4, .3, -1.7), ["Hydra", "Hellfire"], [-3, 3.4, -14]),
               a.gunner((2.20, 1.02), (2.12, 2.28), (2.0, .3, -1.7), (-.1, 1.44), 86, (-60, 11))],
        Weapons={"Hydra": hydra, "Hellfire": a.hellfire(rails, (1, 4, 0, 5, 3, 6, 2, 7), hud, 14),
                 "Cannon": gun("m230_30mm", "cannon_30mm.png", 1.45, 625, 48, 14, 2.6, 24, 4, 0.25)})


def invictus():
    b = Heli(5.50)
    out = .66
    bays = [(4.62, h, s * (w + out)) for s in (1, -1) for h in (1.42, 1.14) for w in (.28, .535)]
    hud = (3.72, 2.72)
    return data(
        "bell_360", 280, 8000000, {"EnergyCostRate": 260, "Increment": 0.95, "Decrement": 0.9, "PitchSpeed": 1.0, "YawSpeed": 1.05, "RollSpeed": 0.85, "LiftSpeed": 1.0, "Speed": 1.1},
        [0, 3.0, 13], [b.at(3.42, 0, 1.2), b.at(3.42, 0, -1.2), b.at(10.0, 0)],
        ["#superbwarfare:projectile * 0.03", "superbwarfare:vehicle_strike * 6", "@superbwarfare:cannon_shell * 1.5", "@superbwarfare:small_cannon_shell * 0.95", "All * 0.8", "All - 8"], b,
        OBB=[b.box(0.0, 1.4, .9, 2.0, -.4, .4), b.box(1.4, 7.2, .9, 2.4, -.72, .72), b.box(1.5, 5.2, 2.4, 3.1, -.5, .5), b.box(5.2, 10.0, 2.2, 3.3, -.8, .8, "MainEngine"),
             b.box(7.2, 12.4, 1.4, 2.6, -.4, .4), b.box(12.2, 14.0, 2.0, 4.7, -.75, .3, "SubEngine"), b.box(5.0, 6.0, 3.3, 4.1, -.4, .4),
             *b.both(4.8, 6.4, 1.45, 2.0, .75, 3.9)],
        **b.turret((1.34, 1.0), (.94, .80)), TurretPitchRange=[-55, 10],
        Seats=[b.pilot((3.80, 1.44), hud, (3.8, .3, 1.7), ["Hellfire"], [-2.8, 3.2, -13]),
               b.gunner((2.62, 1.14), (2.54, 2.42), (2.4, .3, 1.7), (0.0, 1.23), 110, (-55, 10))],
        Weapons={"Hellfire": b.hellfire(bays, (0, 4, 1, 5, 2, 6, 3, 7), hud, 14),
                 "Cannon": gun("xm915_20mm", "cannon_20mm_he.png", 1.25, 1000, 26, 6, 2, 28, 2.6, 0.2)})


def main():
    for d in (apache(), invictus()):
        ident = d["ID"].split(":")[1]
        with open(os.path.join(RES, "data", "warfare_vehicles", "sbw", "vehicles", ident + ".json"), "w") as f:
            json.dump(d, f, indent=2)
            f.write("\n")
        look = {"Models": [{"Model": f"warfare_vehicles:models/bedrock/vehicle/{ident}.geo.json", "Texture": f"warfare_vehicles:textures/bedrock/vehicle/{ident}.png",
                            "EmissiveTexture": f"warfare_vehicles:textures/bedrock/vehicle/{ident}_e.png"}]}
        with open(os.path.join(RES, "assets", "warfare_vehicles", "sbw", "vehicles", ident + ".json"), "w") as f:
            json.dump(look, f, indent=2)
            f.write("\n")


if __name__ == '__main__':
    main()
