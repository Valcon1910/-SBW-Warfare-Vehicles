"""
Gameplay data for the Yamato, derived from the same parts the model is built from (so pivots,
trunnions and muzzles match the model exactly):

  * YamatoMounts.java (Forge and NeoForge): every gun mount for WarshipEntity: pivot, trunnion,
    barrel length and side offsets, arcs, slew rates and the shell ballistics it aims with;
  * data/warfare_vehicles/sbw/vehicles/yamato.json: hull boxes (collision, hits), seats, weapons;
  * assets/warfare_vehicles/sbw/vehicles/yamato.json: model, texture, animation.

Local frame (blocks): x = w / 1.5 (port +), y = (h + 0.3) / 1.5, z = -(d - 131.45) / 1.5 (bow +z).
Run: python3 tools/yamato/gen_gameplay.py
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import yamato_lines as L  # noqa: E402
import yamato_topside as T  # noqa: E402

S = 1.5
MID = L.LOA / 2
FLOAT_RAISE = 0.3


def loc(d, h, w=0.0):
    return [round(w / S, 3), round((h + FLOAT_RAISE) / S, 3), round(-(d - MID) / S, 3)]


# ── Seats ──────────────────────────────────────────────────────────────────────
SEAT_HELM, SEAT_SECONDARY, SEAT_HEAVY_AA, SEAT_LIGHT_AA = 0, 1, 2, 3

# ── Weapons: (seat, shell speed b/t, gravity b/t^2, yaw speed, pitch speed, elevation range, arc) ──
GUNS = {
    "Main": dict(seat=SEAT_HELM, speed=15.0, gravity=0.06, yaw=0.6, pitch=0.5, elev=(-5, 45), arc=150),
    "Secondary": dict(seat=SEAT_SECONDARY, speed=14.0, gravity=0.06, yaw=1.5, pitch=1.2, elev=(-7, 55), arc=150),
    "Aa127": dict(seat=SEAT_HEAVY_AA, speed=14.0, gravity=0.04, yaw=3.0, pitch=3.0, elev=(-8, 85), arc=110),
    "Aa25": dict(seat=SEAT_LIGHT_AA, speed=20.0, gravity=0.03, yaw=6.0, pitch=6.0, elev=(-10, 85), arc=120),
    "Mg132": dict(seat=SEAT_LIGHT_AA, speed=22.0, gravity=0.03, yaw=8.0, pitch=8.0, elev=(-10, 85), arc=120),
}


def bones_by_name():
    return {name: (parent, pivot) for name, parent, pivot, _ in T.topside_bones()}


def rest_yaw(fd, fw):
    """Direction (degrees from the bow, + toward starboard) of a facing (fd, fw) in (d, w)."""
    return math.degrees(math.atan2(-fw, -fd))


def mount_entry(B, weapon, yaw_bone, pitch_bone, flares, facing, parent=-1, arc=None, muzzle=None):
    """One mount from its bones: facing is the (d, w) unit vector it faces at rest."""
    g = GUNS[weapon]
    fd, fw = facing
    rd, rw = -fw, fd                         # Frame's z axis: right of the line of fire
    _, piv = B[yaw_bone]
    trun = B[pitch_bone][1] if pitch_bone else (piv[0], piv[1] + (muzzle[1] if muzzle else 1.0), piv[2])
    rel = (trun[0] - piv[0], trun[2] - piv[2])
    trun_fwd = rel[0] * fd + rel[1] * fw
    trun_up = trun[1] - piv[1]
    offsets, length = [], 0.0
    if flares:
        for fl in flares:
            p = B[fl][1]
            v = (p[0] - trun[0], p[2] - trun[2])
            length = v[0] * fd + v[1] * fw
            offsets.append(-(v[0] * rd + v[1] * rw))
    else:
        length, offsets = muzzle[0], [0.0]
    return dict(weapon=weapon, seat=g["seat"], d=piv[0], h=piv[1], w=piv[2], trunFwd=trun_fwd, trunUp=trun_up,
                length=length, barrels=offsets, yawSpeed=g["yaw"], pitchSpeed=g["pitch"],
                restYaw=rest_yaw(fd, fw), yawLimit=arc if arc is not None else g["arc"],
                minElev=g["elev"][0], maxElev=g["elev"][1], speed=g["speed"], gravity=g["gravity"],
                parent=parent, yawBone=yaw_bone, pitchBone=pitch_bone)


def all_mounts():
    B = bones_by_name()
    out = []
    index = {}
    for n, pd, base_h, facing in T.MAIN_TURRETS:
        index[f"move_turret{n}"] = len(out)
        out.append(mount_entry(B, "Main", f"move_turret{n}", f"move_turret{n}Guns",
                               [f"turret{n}Flare{t}" for t in "LCR"], (-facing, 0.0)))
    for n, pd, _, base_h, facing in T.SEC_TURRETS:
        out.append(mount_entry(B, "Secondary", f"move_sec{n}", f"move_sec{n}Guns",
                               [f"sec{n}Flare{t}" for t in "LCR"], (-facing, 0.0)))
    for side, tag in ((1, "P"), (-1, "S")):
        for i in range(1, len(T.AA127) + 1):
            name = f"aa127{tag}{i}"
            out.append(mount_entry(B, "Aa127", f"move_{name}", f"move_{name}Guns",
                                   [f"{name}FlareL", f"{name}FlareR"], (0.0, side)))
    k = 0
    for side in (1, -1):
        for (x, row), kind, fh in T.AA25:
            k += 1
            name = f"aa25_{k:02d}"
            parent = B[f"move_{name}"][0]
            pidx = index.get(parent, -1)
            out.append(mount_entry(B, "Aa25", f"move_{name}", f"move_{name}Guns", [f"{name}Flare"], (0.0, side),
                                   parent=pidx, arc=180 if pidx >= 0 else None))
    for side, tag in ((1, "P"), (-1, "S")):
        out.append(mount_entry(B, "Mg132", f"move_mg132{tag}", None, None, (0.0, side), muzzle=(1.9, 0.99)))
    return out


def java_mounts(mounts):
    def f(x):
        return f"{x:.3f}"
    lines = []
    for m in mounts:
        barrels = "new double[]{" + ", ".join(f(b) for b in m["barrels"]) + "}"
        pitch = f'"{m["pitchBone"]}"' if m["pitchBone"] else "null"
        lines.append(f'            new Mount("{m["weapon"]}", {m["seat"]}, {f(m["d"])}, {f(m["h"])}, {f(m["w"])}, '
                     f'{f(m["trunFwd"])}, {f(m["trunUp"])}, {f(m["length"])}, {barrels}, '
                     f'{m["yawSpeed"]}f, {m["pitchSpeed"]}f, {m["restYaw"]:.1f}f, {m["yawLimit"]:.1f}f, '
                     f'{m["minElev"]:.1f}f, {m["maxElev"]:.1f}f, {m["speed"]}, {m["gravity"]}, {m["parent"]}, '
                     f'"{m["yawBone"]}", {pitch}),')
    return "\n".join(lines)


JAVA = '''package com.warfarevehicles.entity;

import com.warfarevehicles.entity.WarshipEntity.Mount;

/**
 * The Yamato's gun mounts, generated by tools/yamato/gen_gameplay.py from the model's own parts
 * (do not edit by hand). Order: three 46 cm turrets, two 15.5 cm turrets, twelve 12.7 cm twin
 * mounts (port 1-6, starboard 1-6), fifty 25 mm triple mounts (port 01-25, starboard 26-50),
 * two 13.2 mm twin MGs. Each mount: weapon, seat, pivot (d, h, w), trunnion ahead / above,
 * barrel length, barrel side offsets, slew rates, rest yaw, arc, elevation range, shell speed and
 * gravity, parent mount, bones.
 */
public final class YamatoMounts {

    private YamatoMounts() {
    }

    public static final Mount[] MOUNTS = {
%s
    };
}
'''


# ── Hull boxes ──────────────────────────────────────────────────────────────────
def hull_obbs():
    """Boxes along the hull (shorter where the lines change fastest) from the keel to the deck."""
    cuts = [0.6, 4, 9, 15, 22, 30, 39, 49, 60, 72, 86, 100, 116, 132, 148, 164, 180, 194, 206, 216,
            225, 233, 240, 244.0, 248.6, 253, 257, 260.5, 262.6]
    out = []
    for d0, d1 in zip(cuts, cuts[1:]):
        dm = (d0 + d1) / 2
        half = (L.deck_half(d0) + L.deck_half(d1) + 2 * L.deck_half(dm)) / 4
        top = (L.deck_h(d0) + L.deck_h(d1) + 2 * L.deck_h(dm)) / 4 + 0.25
        bottom = max(L.bottom_h(dm), -L.DRAFT)
        if dm < 8:
            bottom = -3.0                            # the overhanging stem above the bulb
        out.append(box(d0, d1, bottom, top, half))
    # bulbous bow and forefoot below the overhang
    out.append(box(3.0, 9.0, -L.DRAFT, -3.0, 2.6))
    return out


def box(d0, d1, h0, h1, half_w, wc=0.0):
    a, b = loc(d0, h0, wc - half_w), loc(d1, h1, wc + half_w)
    return {"Size": [round(abs(b[i] - a[i]) / 2, 3) for i in range(3)],
            "Position": [round((a[i] + b[i]) / 2, 3) for i in range(3)]}


def topside_obbs():
    xd, deck = T.xd, T.deck_top
    out = []
    # main turrets: barbette and gunhouse (a square round the pivot: the house turns)
    for n, pd, base_h, facing in T.MAIN_TURRETS:
        out.append(box(pd - 6.6, pd + 6.6, deck(pd), base_h + 4.3, 6.6))
    for n, pd, _, base_h, facing in T.SEC_TURRETS:
        out.append(box(pd - 3.6, pd + 3.6, deck(pd), base_h + 3.1, 3.6))
    # deckhouses (three levels) and the AA shelters
    out.append(box(xd(2130), xd(1330), deck(xd(1700)), 10.0, 10.3))
    out.append(box(xd(2125), xd(1400), 10.0, 13.0, 8.0))
    out.append(box(xd(2125), xd(1430), 13.0, 17.0, 5.6))
    for side in (1, -1):
        out.append(box(xd(2219), xd(2150), deck(xd(2150)), deck(xd(2150)) + 2.4, 2.1, side * 4.2))
    # tower tiers, director
    for xf, xa, h0, h1, hw in ((2124, 1924, 17.0, 18.6, 8.9), (2103, 1924, 18.6, 26.4, 6.5),
                               (2079, 1924, 26.4, 28.0, 5.6), (2049, 1924, 28.0, 34.1, 5.0)):
        out.append(box(xd(xf), xd(xa), h0, h1, hw))
    out.append(box(xd(2023), xd(1948), 34.1, 39.3, 3.0))
    # funnel housing and trunk
    out.append(box(xd(1810), xd(1560), 17.0, 21.8, 5.6))
    out.append(box(xd(1723) - 6.0, xd(1683) + 6.0, 21.8, 30.0, 4.2))
    # aft structure
    out.append(box(xd(1470), xd(1380), 17.0, 20.0, 4.0))
    out.append(box(xd(1435) - 2.4, xd(1435) + 2.4, 20.0, 23.4, 2.4))
    return out


# ── Seats ──────────────────────────────────────────────────────────────────────
def seat(comment, pos, cam, weapons, min_pitch, max_pitch, dismount, sens=None):
    s = {"__comment": comment, "Transform": "Vehicle", "Position": pos,
         "CameraPos": {"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": cam},
         "HidePassenger": True, "IsEnclosed": True, "MinYaw": -180, "MaxYaw": 180,
         "MinPitch": min_pitch, "MaxPitch": max_pitch, "Weapons": weapons,
         "DismountInfo": {"Transform": "Vehicle", "Position": dismount}}
    if sens:
        s["Sensitivity"] = sens
    return s


def seats():
    xd, deck = T.xd, T.deck_top
    return [
        seat("Helm - steers the ship and fires the 46 cm main battery (the turrets lay onto the crosshair)",
             loc(xd(2000), 29.0), loc(xd(2010), 45.0), ["Main"], -30, 60,
             loc(xd(2260), deck(xd(2260)) + 0.1, 4.0), [0.4, 0.6, 0.8]),
        seat("Secondary gunner - the two 15.5 cm triple turrets",
             loc(xd(2237), 16.0), loc(xd(2237) + 2.0, 24.0), ["Secondary"], -30, 60,
             loc(xd(2300), deck(xd(2300)) + 0.1, 5.0), [0.5, 0.7, 0.9]),
        seat("Heavy AA gunner - the twelve 12.7 cm twin mounts",
             loc(xd(1960), 32.0), loc(xd(1940), 40.5), ["Aa127"], -30, 85,
             loc(xd(1650), deck(xd(1650)) + 0.1, 12.0)),
        seat("Light AA gunner - the fifty 25 mm triple mounts and the 13.2 mm MGs",
             loc(xd(1435), 21.0), loc(xd(1700), 38.0), ["Aa25", "Mg132"], -30, 85,
             loc(xd(1300), deck(xd(1300)) + 0.1, 12.0)),
    ]


# ── Weapons ────────────────────────────────────────────────────────────────────
ICONS = "superbwarfare:textures/overlay/vehicle/weapon/icons/"
BIG_GUN_SOUND = {"Fire1P": "superbwarfare:mk_42_fire_1p", "Fire3P": "superbwarfare:mk_42_fire_3p",
                 "Fire3PFar": "superbwarfare:mk_42_far", "Fire3PVeryFar": "superbwarfare:mk_42_veryfar",
                 "VehicleReload3p": "superbwarfare:cannon_reload", "VehicleReloadSoundTime": 30,
                 "Change": "superbwarfare:into_cannon"}
AUTOCANNON_SOUND = {"Fire1P": "superbwarfare:bradley_cannon_fire_1p", "Fire3P": "superbwarfare:bradley_cannon_fire_3p",
                    "Fire3PFar": "superbwarfare:bradley_cannon_far", "Fire3PVeryFar": "superbwarfare:bradley_cannon_veryfar",
                    "Change": "superbwarfare:into_cannon"}


def shoot_pos(seat_pos):
    # the guns fire from their own muzzles (WarshipEntity); this is only SBW's fallback
    return {"Transform": "Vehicle", "Positions": [seat_pos], "Directions": ["Passenger"]}


def weapons(seat_list):
    g = GUNS
    return {
        "Main": {
            "Icon": ICONS + "ap_shell.png", "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "superbwarfare:cannon_shell", "ShellType": "AP",
            "Magazine": 9, "EmptyReloadTime": 200, "RPM": 240, "DefaultZoom": 4,
            "Velocity": g["Main"]["speed"], "Gravity": g["Main"]["gravity"],
            "ApDurability": 300, "Damage": 1200, "ExplosionDamage": 350, "ExplosionRadius": 8,
            "RecoilTime": 0, "ShootShake": [14, 16, 80], "Spread": 0.04, "ProjectileLife": 40,
            "Crosshair": "@VehicleDynamicCross", "CrosshairZooming": "@VehicleCommonCannonZooming",
            "Name": "weapon.warfare_vehicles.type94_46cm", "SoundInfo": BIG_GUN_SOUND, "SoundRadius": 96,
            "AmmoType": ["superbwarfare:large_shell_ap", {
                "Ammo": "superbwarfare:large_shell_he",
                "Override": {"Icon": ICONS + "he_shell.png", "Projectile": "warfare_vehicles:aa_shell",
                             "ShellType": "HE", "Damage": 150, "ExplosionDamage": 220, "ExplosionRadius": 12,
                             "Name": "weapon.warfare_vehicles.type94_46cm_type3"}}],
            "ShootPos": shoot_pos(seat_list[SEAT_HELM]["Position"]),
        },
        "Secondary": {
            "Icon": ICONS + "ap_shell.png", "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "superbwarfare:cannon_shell", "ShellType": "AP",
            "Magazine": 6, "EmptyReloadTime": 100, "RPM": 300, "DefaultZoom": 4,
            "Velocity": g["Secondary"]["speed"], "Gravity": g["Secondary"]["gravity"],
            "ApDurability": 80, "Damage": 380, "ExplosionDamage": 110, "ExplosionRadius": 4,
            "RecoilTime": 0, "ShootShake": [8, 10, 60], "Spread": 0.05, "ProjectileLife": 45,
            "Crosshair": "@VehicleDynamicCross", "CrosshairZooming": "@VehicleCommonCannonZooming",
            "Name": "weapon.warfare_vehicles.type3_155mm", "SoundInfo": BIG_GUN_SOUND, "SoundRadius": 64,
            "AmmoType": ["superbwarfare:medium_shell_ap", {
                "Ammo": "superbwarfare:medium_shell_he",
                "Override": {"Icon": ICONS + "he_shell.png", "ShellType": "HE", "Damage": 160,
                             "ExplosionDamage": 160, "ExplosionRadius": 7,
                             "Name": "weapon.warfare_vehicles.type3_155mm_he"}}],
            "ShootPos": shoot_pos(seat_list[SEAT_SECONDARY]["Position"]),
        },
        "Aa127": {
            "Icon": ICONS + "he_shell.png", "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "warfare_vehicles:aa_shell", "ShellType": "HE",
            "Magazine": 24, "EmptyReloadTime": 120, "RPM": 600, "DefaultZoom": 3,
            "Velocity": g["Aa127"]["speed"], "Gravity": g["Aa127"]["gravity"],
            "Damage": 40, "ExplosionDamage": 70, "ExplosionRadius": 5,
            "RecoilTime": 0, "ShootShake": [4, 6, 40], "Spread": 0.3, "ProjectileLife": 60,
            "Crosshair": "@VehicleCommonGunDynamic", "CrosshairColor": "0x66FF00",
            "Name": "weapon.warfare_vehicles.type89_127mm", "SoundInfo": BIG_GUN_SOUND, "SoundRadius": 48,
            "AmmoType": "superbwarfare:medium_shell_aa",
            "ShootPos": shoot_pos(seat_list[SEAT_HEAVY_AA]["Position"]),
        },
        "Aa25": {
            "Icon": ICONS + "cannon_25mm_aa.png", "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "superbwarfare:small_cannon_shell", "ShellType": "AA", "RPM": 1200, "DefaultZoom": 3,
            "Velocity": g["Aa25"]["speed"], "Gravity": g["Aa25"]["gravity"],
            "Damage": 22, "ExplosionDamage": 3, "ExplosionRadius": 1.2, "ProjectileLife": 30, "Spread": 0.6,
            "HeatPerShoot": 0.6, "NaturalCooldown": 1.2, "RecoilTime": 0,
            "Crosshair": "@VehicleCommonGunDynamic", "CrosshairColor": "0x66FF00",
            "Name": "weapon.warfare_vehicles.type96_25mm", "SoundInfo": AUTOCANNON_SOUND, "SoundRadius": 32,
            "AmmoType": "superbwarfare:small_shell_aa",
            "ShootPos": shoot_pos(seat_list[SEAT_LIGHT_AA]["Position"]),
        },
        "Mg132": {
            "Icon": ICONS + "gun_12_7mm.png", "DefaultFireMode": "Auto", "AvailableFireModes": "Auto",
            "Projectile": "superbwarfare:projectile", "RPM": 450, "DefaultZoom": 2,
            "Velocity": g["Mg132"]["speed"], "Gravity": g["Mg132"]["gravity"],
            "Damage": 40, "BypassesArmor": 0.6, "Spread": 0.3, "HeatPerShoot": 3, "NaturalCooldown": 1,
            "RecoilTime": 0, "Crosshair": "@VehicleCommonGunDynamic", "CrosshairColor": "0xFFFFFF",
            "Name": "weapon.warfare_vehicles.type93_13mm",
            "SoundInfo": {"Fire1P": "superbwarfare:m_2_hb_fire_1p", "Fire3P": "superbwarfare:m_2_hb_fire_3p",
                          "Fire3PFar": "superbwarfare:m_2_hb_far", "Fire3PVeryFar": "superbwarfare:m_2_hb_veryfar",
                          "Change": "superbwarfare:into_cannon"}, "SoundRadius": 16,
            "AmmoType": "@HeavyAmmo",
            "ShootPos": shoot_pos(seat_list[SEAT_LIGHT_AA]["Position"]),
        },
    }


def vehicle_data():
    seat_list = seats()
    obbs = hull_obbs() + topside_obbs()
    half = L.LOA / 2 / S
    compat = [[x, 0, round(z, 2)] for z in (-0.7 * half, -0.35 * half, 0.0, 0.35 * half, 0.7 * half) for x in (-7.0, 0, 7.0)]
    return {
        "ID": "warfare_vehicles:yamato",
        "MaxHealth": 9000,
        "MaxEnergy": 16000000,
        "OBB": obbs,
        "Seats": seat_list,
        "Weapons": weapons(seat_list),
        "EngineType": "Ship",
        "EngineInfo": {"Buoyancy": 0.35, "EnergyCostRate": 120, "MaxForwardSpeedRate": 0.9,
                       "MaxBackwardSpeedRate": 0.2, "Increment": 0.03, "Decrement": 0.015,
                       "SteeringSpeed": 0.1, "BodyPitchRate": 0.0, "BodyPitchRoll": 0.0},
        "RotateOffsetHeight": 1.5,
        "InertiaRotateRate": 0,
        "TerrainCompat": compat,
        "TerrainCompatRotateRate": 0.0,
        "Mass": 0.95,
        "UpStep": 0.0,
        "AllowFreeCam": True,
        "Type": "Boat",
        "ContainerIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "VehicleIcon": "superbwarfare:textures/gui/vehicle/type/water.png",
        "HUDColor": "0x00AAFF",
        "HudType": "@Default",
        "ThirdPersonCameraPos": [0, 30.0, 92.0],
        "DamageModifiers": ["minecraft:arrow * 0.02", "minecraft:mob_attack * 0.05", "minecraft:player_attack * 0.05",
                            "#superbwarfare:projectile * 0.03", "@superbwarfare:cannon_shell * 1.0", "All * 0.5",
                            "All - 25"],
        "DestroyInfo": {"ParticleType": "Large", "ExplosionDamage": 800, "ExplosionRadius": 22, "CrashPassengers": True},
    }


def main():
    mounts = all_mounts()
    src = JAVA % java_mounts(mounts)
    for tree in ("src", "neoforge/src"):
        p = os.path.join(ROOT, tree, "main/java/com/warfarevehicles/entity/YamatoMounts.java")
        with open(p, "w") as fh:
            fh.write(src)
    res = os.path.join(ROOT, "src/main/resources")
    with open(os.path.join(res, "data/warfare_vehicles/sbw/vehicles/yamato.json"), "w") as fh:
        json.dump(vehicle_data(), fh, indent=2)
        fh.write("\n")
    with open(os.path.join(res, "assets/warfare_vehicles/sbw/vehicles/yamato.json"), "w") as fh:
        json.dump({"Models": [{"Model": "warfare_vehicles:models/bedrock/vehicle/yamato.geo.json",
                               "Texture": "warfare_vehicles:textures/bedrock/vehicle/yamato.png"}],
                   "Animation": "warfare_vehicles:animations/bedrock/vehicle/yamato.animation.json"}, fh, indent=2)
        fh.write("\n")
    counts = {}
    for m in mounts:
        counts[m["weapon"]] = counts.get(m["weapon"], 0) + len(m["barrels"])
    print(f"{len(mounts)} mounts, barrels per weapon {counts}, {len(vehicle_data()['OBB'])} boxes")


if __name__ == "__main__":
    main()
