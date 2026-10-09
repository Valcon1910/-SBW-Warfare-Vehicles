"""
Animation clips for the RAH-66 (Bedrock .animation.json, played by SBW's animation engine).

Rotations use the same convention as bone rotations in the model file (Blockbench's), and
are added to each bone's rest rotation.

Clip                        Played by / when
animation.cannon.idle       SBW, always (loops): keeps the muzzle flash hidden
animation.cannon.fire       SBW, on every cannon shot: barrel cluster turns one barrel, muzzle flash
animation.gun.stow          addon: forward = stow the XM301 aft and up into its fairing (Stealth Mode),
                            reverse = deploy
animation.bays.open         addon: forward = open both weapon bay doors (right door follows the
                            left by 0.15 s), reverse = close
animation.gear.retract      addon: forward = gear up, then the well doors close; reverse = doors
                            open, then gear down
animation.canopy_front.open addon: forward = open the pilot's hood, reverse = close
animation.canopy_rear.open  addon: forward = open the gunner's hood, reverse = close

The addon's clips are "state" clips: one clip per moving system, played forward to enter the
state and backward to leave it, from wherever it currently is. That way a reversal halfway
through never jumps, and a player who arrives later sees the parts already in place.
"""
import json
import os

import parts as pt

STEPS = 8          # keyframes per eased segment


def smooth(t):
    return t * t * (3 - 2 * t)


def eased(t0, t1, v0, v1, steps=STEPS):
    """Keyframes easing a vector value v0 -> v1 between times t0 and t1."""
    keys = {}
    for i in range(steps + 1):
        f = i / steps
        s = smooth(f)
        keys[f"{t0 + (t1 - t0) * f:.4f}".rstrip("0").rstrip(".") or "0"] = \
            [round(a + (b - a) * s, 3) for a, b in zip(v0, v1)]
    return keys


def channel(*segments):
    """Merges eased segments (each a dict of keyframes) into one keyframe channel."""
    keys = {}
    for seg in segments:
        keys.update(seg)
    return dict(sorted(keys.items(), key=lambda kv: float(kv[0])))


def clip(length, bones, loop="hold_on_last_frame"):
    return {"loop": loop, "animation_length": length, "bones": bones}


def build():
    z = [0, 0, 0]
    anims = {}

    # Muzzle flash hidden between shots
    anims["animation.cannon.idle"] = clip(0.2, {"flare": {"scale": 0}}, loop=True)

    # One shot: the three-barrel cluster turns 120 degrees (looks identical after each shot)
    anims["animation.cannon.fire"] = clip(0.12, {
        "move_gunBarrels": {"rotation": {"0": z, "0.1": [0, 0, -120]}},
        "flare": {"scale": {"0": [0, 0, 0], "0.008": [9, 9, 9], "0.04": [6, 6, 6], "0.07": [0, 0, 0]}},
    })

    # XM301 swings aft (yaw) into the fairing under the nose
    anims["animation.gun.stow"] = clip(1.4, {
        "move_gunStow": {"rotation": channel({"0": z}, eased(0.3, 1.3, z, [0, 180, 0])),
                         "position": channel({"0": z}, eased(1.0, 1.4, z, [0, 1.4, 0]))},
    })

    # Weapon bay doors swing up and out to horizontal, missiles underneath
    open_l = [0, 0, pt.BAY_OPEN_GEO_RZ_LEFT]
    open_r = [0, 0, -pt.BAY_OPEN_GEO_RZ_LEFT]
    anims["animation.bays.open"] = clip(0.95, {
        "move_bayDoorL": {"rotation": channel(eased(0.0, 0.8, z, open_l))},
        "move_bayDoorR": {"rotation": channel({"0": z}, eased(0.15, 0.95, z, open_r))},
    })

    # Gear: arms swing up into the wells, then the doors close behind them (rest pose = gear
    # down with doors open, so door keyframes rotate them back to the hull line)
    main_up = [pt.MAIN_GEAR_RETRACT_GEO_RX, 0, 0]
    tail_up = [pt.TAIL_GEAR_RETRACT_GEO_RX, 0, 0]
    door_l = [0, 0, -pt.GEAR_DOOR_OPEN_GEO_RZ_LEFT]
    door_r = [0, 0, pt.GEAR_DOOR_OPEN_GEO_RZ_LEFT]
    door_tl = [0, 0, -pt.TAIL_DOOR_OPEN_GEO_RZ_LEFT]
    door_tr = [0, 0, pt.TAIL_DOOR_OPEN_GEO_RZ_LEFT]
    anims["animation.gear.retract"] = clip(1.6, {
        "move_gearMainL": {"rotation": channel(eased(0.0, 1.0, z, main_up))},
        "move_gearMainR": {"rotation": channel(eased(0.0, 1.0, z, main_up))},
        "move_gearTail": {"rotation": channel(eased(0.05, 1.05, z, tail_up))},
        "move_gearDoorL": {"rotation": channel({"0": z}, eased(1.05, 1.55, z, door_l))},
        "move_gearDoorR": {"rotation": channel({"0": z}, eased(1.05, 1.55, z, door_r))},
        "move_gearDoorTL": {"rotation": channel({"0": z}, eased(1.1, 1.6, z, door_tl))},
        "move_gearDoorTR": {"rotation": channel({"0": z}, eased(1.1, 1.6, z, door_tr))},
    })

    # Canopy hoods swing up and over to the right about their right sill (see build_rah66.hood_bones)
    for name, bone in (("front", "move_canopyFront"), ("rear", "move_canopyRear")):
        anims[f"animation.canopy_{name}.open"] = clip(1.4, {
            bone: {"rotation": channel(eased(0.0, 1.4, z, [0, 0, -105]))},
        })
    return {"format_version": "1.8.0", "animations": anims}


def write(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(build(), f, indent=1)
    return path
