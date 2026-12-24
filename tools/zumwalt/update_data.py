#!/usr/bin/env python3
"""
Writes the model-dependent parts of data/warfare_vehicles/sbw/vehicles/zumwalt.json (hitboxes,
seats, cameras, turret, weapons with their launch cells, terrain points) from the generator's
geometry, so they stay in step with the model. Data frame: blocks, x = port, y = up from the
entity's origin (FLOAT_RAISE below the waterline), z = forward.

Weapon keys are chosen so SBW's camelToSnake() lookup of animation.<key>.fire[.<i>] lands on the
model's clips (build_zumwalt.animations): Essm -> essm, Sm6 -> sm6, Tomahawk -> tomahawk,
Cps -> cps, Ags -> ags, Mk46Left -> mk46_left, Mk46Right -> mk46_right.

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
ICONS = "superbwarfare:textures/overlay/vehicle/weapon/icons/"
OWN = "warfare_vehicles:textures/gui/weapon/"        # missile icons with their designations
SBW_ICON = "superbwarfare:textures/overlay/vehicle/weapon/icons/"   # SBW's gun icons


def v(d, h, w=0.0):
    """Ship coords (metres) -> data coords (blocks)."""
    return [round(w / S, 3), round((h + z.FLOAT_RAISE) / S, 3), round(-(d - z.MID) / S, 3)]


def rel(dd, dh, dw=0.0):
    """Offset in metres (dd aft, dh up, dw port) -> blocks in a local data frame."""
    return [round(dw / S, 3), round(dh / S, 3), round(-dd / S, 3)]


def box(d0, d1, h0, h1, half_w):
    return {"Size": [round(half_w / S, 3), round((h1 - h0) / 2 / S, 3), round((d1 - d0) / 2 / S, 3)],
            "Position": v((d0 + d1) / 2, (h0 + h1) / 2)}


DECK = z.DECK_H
# The crew sit low inside the tower where the hull hides them; their fixed cameras are where the
# stations would really look out from.
BRIDGE_D, CREW_FLOOR = 100.0, DECK + 2.0
CAM_BRIDGE = v(92.0, DECK + 17.0)                    # just outside the bridge windows
PAD_D = z.PAD_D                                       # landing circle centre
AGS_D0, AGS_H = z.AGS_TRUNNION


def seat(comment, pos, dismount, weapons=None, camera=None, transform="Vehicle", **extra):
    s = {"__comment": comment, "Transform": transform, "Position": pos}
    if camera:
        s["CameraPos"] = camera
    s.update(extra)
    if weapons:
        s["Weapons"] = weapons
    s["DismountInfo"] = {"Transform": "Vehicle", "Position": dismount}
    return s


def seats():
    side_deck = z.deck_edge(BRIDGE_D) - 1.5
    mk46 = []
    for tag, side in (("Left", 1), ("Right", -1)):
        w = side * z.MK46_W
        mk46.append(seat(
            f"Gunner Back {tag} - {'port' if side > 0 else 'starboard'} Mk 46 30 mm mount on the hangar roof",
            v(z.MK46_D, z.MK46_ROOF - 2.2, w), v(z.DH_AFT + 4.0, DECK + 0.1, side * 6.0),
            weapons=[f"Mk46{tag}"],
            camera={"Transform": "Vehicle", "UseFixedCameraPos": True,
                    "Position": v(z.MK46_D + 3.0, z.MK46_ROOF + 2.6, w)},
            HidePassenger=True, IsEnclosed=True, MinYaw=-180, MaxYaw=180, MinPitch=-20, MaxPitch=70))
    ags = []
    for n, dc in ((1, z.AGS_D), (2, z.AGS2_D)):
        ags.append(seat(
            f"Gunner Front {n} - {'forward' if n == 1 else 'aft'} 155 mm AGS (the mount slews toward this seat's aim)",
            v(dc, DECK + 0.4), v(dc - 6.5, DECK + 0.1, 6.0), weapons=[f"Ags{n}"],
            camera={"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": v(dc + 4.0, DECK + 8.0)},
            HidePassenger=True, IsEnclosed=True, MinYaw=-180, MaxYaw=180, MinPitch=-5, MaxPitch=70,
            Sensitivity=[0.5, 0.7, 0.9]))
    return [
        seat("Driver - helm; fires the PVLS (ESSM, SM-6, Tomahawk, VL-ASROC) and the CPS",
             v(BRIDGE_D, CREW_FLOOR, 1.5), v(z.DH_FRONT - 2.0, DECK + 0.1, 6.0),
             weapons=["Essm", "Sm6", "Tomahawk", "Asroc", "Cps"],
             camera={"Transform": "Vehicle", "UseFixedCameraPos": True, "Position": CAM_BRIDGE},
             HidePassenger=True, IsEnclosed=True, MinYaw=-150, MaxYaw=150, MinPitch=-30, MaxPitch=80),
        *ags,
        *mk46,
        seat("Helipad - sitting here opens the helicopter deployment menu (crates in the ship's inventory)",
             v(146.0, DECK, 1.5), v(149.0, DECK + 0.1, 3.0)),
        seat("Auto-Mount - boarding this seat transfers you into the parked aircraft",
             v(146.0, DECK, -1.5), v(149.0, DECK + 0.1, -3.0)),
    ]


def pvls_cells(weapon):
    order = {"tomahawk": z.TLAM_ORDER, "asroc": z.ASROC_ORDER}.get(weapon)
    if order:                                         # one missile per whole module
        return [v(z.tlam_modules()[i][1], DECK + 0.3, z.tlam_modules()[i][2]) for i in order]
    first, count = next((f, c) for name, f, c in z.PVLS_LOAD if name == weapon)
    cells = z.pvls_cells()[first:first + count]
    return [v(cd, DECK + 0.3, cw) for _, cd, cw, _ in cells]


def cps_cells():
    out = []
    for _, d, w in z.cps_tubes():
        for top in z.cps_missile_tops(d, w):
            out.append(v(top[0], DECK + 0.3, top[2]))
    return out


# no delay between missile launches (back-to-back salvoes)
MISSILE_RPM = 1200
TOMAHAWK_RPM = 300     # 0.2 s between shots
CPS_RPM = 150          # 0.4 s between shots


def seek(range_, angle, time, air=True):
    """Seeker along the driver's camera (the crosshair). Air seekers (SBW's anti-air style) only
    lock targets well clear of the ground; ground seekers (SBW's anti-ground style) lock vehicles
    on or near the ground."""
    info = {"SeekDirection": "ClientCamera", "SeekRange": range_, "SeekAngle": angle, "SeekTime": time,
            "OnlyLockEntity": True}
    if air:
        info.update({"MinTargetHeight": 8, "MinTargetSize": 0.1})
    else:
        info.update({"MaxTargetHeight": 32, "MinTargetSize": 0.9})
    return info


def missile(name, ammo, icon, projectile, magazine, reload, damage, expl, radius, velocity, rpm,
            life, cells, sounds, seek_info=None, colour="0x00AAFF"):
    w = {"AmmoType": ammo, "Icon": icon, "DefaultFireMode": "Semi", "AvailableFireModes": "Semi",
         "Magazine": magazine, "EmptyReloadTime": reload, "Projectile": projectile, "Name": name,
         "Damage": damage, "ExplosionDamage": expl, "ExplosionRadius": radius, "Velocity": velocity,
         "RPM": rpm, "ProjectileLife": life, "DefaultZoom": 1.4}
    if seek_info:
        w["SeekWeaponInfo"] = seek_info
    w["ShootPos"] = {"Transform": "Vehicle", "ShootPositionForHud": CAM_BRIDGE, "Positions": cells,
                     "BoundUpWithAmmoAmount": True, "Directions": [[0, 1, 0]]}
    w["SoundInfo"] = sounds
    w["Crosshair"] = "@Empty"                        # the mod draws the missile sights itself (ZumwaltAimOverlay)
    w["CrosshairColor"] = colour
    w["SoundRadius"] = 24
    return w


MISSILE_SOUNDS = {"Fire1P": "superbwarfare:bomb_release", "Fire3P": "superbwarfare:bomb_release",
                  "VehicleReload3p": "superbwarfare:missile_reload", "VehicleReloadSoundTime": 8,
                  "Change": "superbwarfare:into_missile", "Locking": "superbwarfare:javelin_locking",
                  "Locked": "superbwarfare:javelin_locked"}


def weapons():
    out = {
        # small, quick-locking, rapid; a little weaker than a Hydra rocket; also fired by the
        # ship's automatic defence at missiles fired at it
        "Essm": missile("weapon.warfare_vehicles.rim_162_essm", "warfare_vehicles:rim_162_essm",
                        OWN + "essm.png", "warfare_vehicles:rim_162_missile", 30, 400,
                        60, 30, 4, 0.35, MISSILE_RPM, 200, pvls_cells("essm"), MISSILE_SOUNDS, seek(160, 40, 4)),
        # air targets only (the ship won't launch it without an air lock), fast, hard-hitting
        "Sm6": missile("weapon.warfare_vehicles.rim_174_sm6", "warfare_vehicles:rim_174_sm6",
                       OWN + "sm6.png", "warfare_vehicles:rim_174_missile", 10, 600,
                       520, 140, 6, 0.35, MISSILE_RPM, 400, pvls_cells("sm6"), MISSILE_SOUNDS, seek(320, 30, 14)),
        # slow off the rail and accelerating; homes on a locked ground vehicle, else flies to the aim point
        "Tomahawk": missile("weapon.warfare_vehicles.bgm_109_tomahawk", "warfare_vehicles:bgm_109_tomahawk",
                            OWN + "tomahawk.png", "warfare_vehicles:tomahawk_missile", 10, 800,
                            400, 420, 14, 0.3, TOMAHAWK_RPM, 1200, pvls_cells("tomahawk"), MISSILE_SOUNDS,
                            seek(400, 25, 30, air=False)),
        # rocket-delivered Mk 54 torpedo; shares the heavy modules with the Tomahawk
        # (ZumwaltEntity.shareHeavyPods); locks on to things afloat and submarines heard by sonar
        "Asroc": missile("weapon.warfare_vehicles.rum_139_asroc", "warfare_vehicles:rum_139_asroc",
                         OWN + "asroc.png", "warfare_vehicles:vl_asroc_missile", 5, 800,
                         300, 1100, 6, 0.3, TOMAHAWK_RPM, 900, pvls_cells("asroc"), MISSILE_SOUNDS,
                         {"SeekDirection": "ClientCamera", "SeekRange": 400, "SeekAngle": 30, "SeekTime": 30,
                          "OnlyLockEntity": True, "MinTargetSize": 0.9}, colour="0x5FE3D0"),
        # hypersonic strike: homes on a locked ground vehicle, else the aim point
        "Cps": missile("weapon.warfare_vehicles.cps", "warfare_vehicles:cps_missile",
                       OWN + "cps.png", "warfare_vehicles:cps_missile", 12, 1200,
                       900, 600, 25, 0.3, CPS_RPM, 600, cps_cells(), MISSILE_SOUNDS,
                       seek(512, 20, 30, air=False), colour="0xFF5500"),
    }
    for n, dc in ((1, z.AGS_D), (2, z.AGS2_D)):
        out[f"Ags{n}"] = {
            "Icon": SBW_ICON + "he_shell.png", "DefaultFireMode": "Semi", "AvailableFireModes": "Semi",
            "Projectile": "superbwarfare:cannon_shell", "ShellType": "HE", "Magazine": 1, "EmptyReloadTime": 50,
            "DefaultZoom": 5, "Velocity": 18, "Gravity": 0.05, "Damage": 300, "ExplosionDamage": 150,
            "ExplosionRadius": 10, "RecoilTime": 42, "RecoilForce": 1.1, "ShootShake": [12, 14, 80],
            "Spread": 0.05, "ProjectileLife": 900, "ShootAnimationTime": 30,
            "Crosshair": "@VehicleDynamicCross", "CrosshairZooming": "@VehicleCommonCannonZooming",
            "Name": "weapon.warfare_vehicles.ags_155",
            "SoundInfo": {"Fire1P": "superbwarfare:mk_42_fire_1p", "Fire3P": "superbwarfare:mk_42_fire_3p",
                          "Fire3PFar": "superbwarfare:mk_42_far", "Fire3PVeryFar": "superbwarfare:mk_42_veryfar",
                          "VehicleReload3p": "superbwarfare:cannon_reload", "VehicleReloadSoundTime": 30,
                          "Change": "superbwarfare:into_cannon"},
            "SoundRadius": 48,
            "AmmoType": ["superbwarfare:large_shell_he",
                         {"Ammo": "superbwarfare:large_shell_ap",
                          "Override": {"Icon": SBW_ICON + "ap_shell.png", "ShellType": "AP", "Damage": 450,
                                       "ExplosionDamage": 120, "ExplosionRadius": 4, "ApDurability": 100,
                                       "Name": "weapon.warfare_vehicles.ags_155_ap"}}],
            # shells leave from this mount's muzzle along its barrel (ZumwaltEntity overrides
            # getShootPos / getShootVec with the mount's slewed aim)
            "ShootPos": {"Transform": "Vehicle", "Positions": [v(dc - 1.4, DECK + 2.0)], "Directions": ["Passenger"]},
        }
    for tag, side in (("Left", 1), ("Right", -1)):
        out[f"Mk46{tag}"] = {
            "DefaultFireMode": "Auto", "AvailableFireModes": "Auto", "DefaultZoom": 3, "RPM": 200,
            "Velocity": 20, "Damage": 70, "ExplosionDamage": 10, "ExplosionRadius": 2, "HeatPerShoot": 6,
            "NaturalCooldown": 1, "RecoilTime": 20, "RecoilForce": 0.3, "ShootAnimationTime": 3, "Spread": 0.4,
            "ProjectileLife": 60, "Crosshair": "@VehicleUsApc", "CrosshairColor": "0x66FF00",
            "Name": "weapon.warfare_vehicles.mk46_30mm", "Projectile": "superbwarfare:small_cannon_shell",
            "SoundInfo": {"Fire1P": "superbwarfare:bradley_cannon_fire_1p", "Fire3P": "superbwarfare:bradley_cannon_fire_3p",
                          "Fire3PFar": "superbwarfare:bradley_cannon_far",
                          "Fire3PVeryFar": "superbwarfare:bradley_cannon_veryfar",
                          "Change": "superbwarfare:into_cannon"},
            "SoundRadius": 24, "Icon": SBW_ICON + "cannon_30mm_ap.png",
            "AmmoType": ["superbwarfare:small_shell_ap",
                         {"Ammo": "superbwarfare:small_shell_he",
                          "Override": {"Icon": SBW_ICON + "cannon_30mm_he.png", "Velocity": 16, "Damage": 20,
                                       "ExplosionDamage": 22, "ExplosionRadius": 5,
                                       "Name": "weapon.warfare_vehicles.mk46_30mm_he"}}],
            # rounds leave from the mount (the barrel drawn on it follows the gunner's aim)
            "ShootPos": {"Transform": "Vehicle", "Positions": [v(z.MK46_D, z.MK46_ROOF + 0.75, side * z.MK46_W)],
                         "Directions": ["Passenger"]},
        }
    return out


def inline_lists(text):
    """Collapse short numeric lists onto one line, like the hand-written files."""
    return re.sub(r"\[\s*(-?[\d.]+(?:,\s*-?[\d.]+)*)\s*\]",
                  lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]", text)


def main():
    data = json.load(open(DATA))
    # hit / interaction boxes over the whole ship, so right-clicking any part boards it
    # deckhouse: the tower and the hangar block, each boxed at mid-height
    ym = z.TOWER_H / 2
    tower = [
        box(z.tower_d_front(ym), z.tower_d_back(ym), DECK, DECK + z.TOWER_H, z.dh_half_w(ym)),
        box(z.TOWER_AFT, z.DH_AFT - z.HANGAR_H / 2 * z.HANGAR_AFT, DECK, DECK + z.HANGAR_H,
            z.hangar_half_w(z.HANGAR_H / 2)),
    ]
    data["OBB"] = [
        box(z.STEM_DECK_D, z.LENGTH, -z.DRAFT, DECK, z.BEAM / 2 - 0.4),                  # hull
        box(0.0, z.STEM_DECK_D, -z.DRAFT * 0.8, DECK, 3.5),                             # bow
        *tower,                                                                          # deckhouse
        box(z.MAST_D - 3.2, z.MAST_D + 3.2, DECK + z.TOWER_H, DECK + z.TOWER_H + 8.0, 1.5),               # mast
        box(z.AGS_D - 5.0, z.AGS_D + 5.4, DECK, DECK + 4.0, 2.8),                       # gun 1
        box(z.AGS2_D - 5.0, z.AGS2_D + 5.4, DECK, DECK + 4.0, 2.8),                     # gun 2
    ]
    data["Seats"] = seats()
    data["Weapons"] = weapons()
    for k in ("TurretPos", "BarrelPos", "TurretTurnSpeed", "TurretPitchRange", "TurretYawRange",
              "TurretControllerIndex"):
        data.pop(k, None)                 # the gun mounts are aimed by ZumwaltEntity, not SBW's turret
    half_l = z.LENGTH / 2 / S * 0.8
    half_w = z.BEAM / 2 / S * 0.6
    data["TerrainCompat"] = [[round(x, 2), 0, round(zz, 2)] for zz in (-half_l, -half_l / 2, 0.0, half_l / 2, half_l)
                             for x in (-half_w, 0, half_w)]
    data["ThirdPersonCameraPos"] = [0, 20.0, 56.0]
    # the hull stays level: no pitch/roll from speed or turning, no inertia lean, no climbing blocks
    data["EngineInfo"]["BodyPitchRate"] = 0.0
    data["EngineInfo"]["BodyPitchRoll"] = 0.0
    data["InertiaRotateRate"] = 0
    data["TerrainCompatRotateRate"] = 0.0
    data["UpStep"] = 0.0
    with open(DATA, "w") as f:
        f.write(inline_lists(json.dumps(data, indent=2, ensure_ascii=False)) + "\n")
    print(f"updated {os.path.relpath(DATA)}: helipad (landing circle) at local {v(PAD_D, DECK)}"
          " -> ZumwaltEntity.HELIPAD_Y / HELIPAD_Z, DECK_Y")


if __name__ == "__main__":
    main()
