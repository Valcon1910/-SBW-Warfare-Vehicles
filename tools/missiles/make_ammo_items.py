"""Generates the Zumwalt missile ammo items' item models and recipes (icons: make_item_icons.py).

Recipes follow SuperB Warfare's own missile recipes (seeker, missile engine, explosives).
Run from the repository root: python3 tools/missiles/make_ammo_items.py
"""
import json
import os

from PIL import Image

ASSETS = "src/main/resources/assets/warfare_vehicles"
DATA = "src/main/resources/data/warfare_vehicles/recipes"

# id: (body, nose, band, fins?, length (cells along the diagonal), thick)
MISSILES = {
    "rim_162_essm": ((236, 236, 232), (140, 140, 132), None, True, 11, False),
    "rim_116_ram": ((236, 236, 232), (58, 70, 84), None, True, 11, False),
    "rim_174_sm6": ((240, 240, 236), (120, 120, 116), (200, 40, 36), True, 13, True),
    "bgm_109_tomahawk": ((96, 102, 108), (70, 74, 78), (230, 200, 60), True, 13, True),
    "rgm_184_nsm": ((142, 148, 152), (58, 70, 84), (230, 200, 60), True, 12, False),
    "agm_86_alcm": ((112, 117, 122), (92, 96, 101), (230, 200, 60), True, 13, True),
    "cps_missile": ((44, 46, 50), (24, 24, 26), (210, 210, 205), False, 14, True),
    "rum_139_asroc": ((222, 224, 221), (150, 154, 157), (206, 172, 52), True, 13, True),
    "mk48_torpedo": ((88, 92, 96), (36, 38, 40), None, True, 12, True),
}

S = "superbwarfare:"
W = "warfare_vehicles:"
# Modelled on SBW's own chain (medium anti-air -> two make the large one; large anti-ground -> two
# make the extra large one), with a steel ingot or two added so they don't clash with SBW's recipes.
# (recipe file, result, pattern or ingredients, key or None for shapeless, count)
RECIPES = [
    # short-range SAM: SBW's medium anti-air layout with copper plates in place of the iron ingots
    ("rim_162_essm", "rim_162_essm", ["eae", "bcb", " d "],
     {"a": S + "seeker", "b": "#forge:plates/copper", "c": S + "high_energy_explosives",
      "d": S + "missile_engine", "e": "minecraft:iron_bars"}, 1),
    # close-in missile (SeaRAM): SBW's seeker, warhead and motor in line, two rounds from one set
    ("rim_116_ram", "rim_116_ram", ["bab", "bcb", " d "],
     {"a": S + "seeker", "b": "#forge:plates/copper", "c": S + "high_energy_explosives",
      "d": S + "missile_engine"}, 2),
    # long-range SAM: two ESSMs joined (like SBW's large AA), and split back into two
    ("rim_174_sm6", "rim_174_sm6", [W + "rim_162_essm", W + "rim_162_essm"], None, 1),
    ("rim_162_essm_from_rim_174_sm6", "rim_162_essm", [W + "rim_174_sm6"], None, 2),
    # cruise missile: SBW's large anti-ground layout with steel either side of the seeker
    ("bgm_109_tomahawk", "bgm_109_tomahawk", ["fbf", "ada", "cec"],
     {"a": "#forge:plates/copper", "b": S + "seeker", "c": S + "high_energy_explosives",
      "d": "minecraft:tnt", "e": S + "missile_engine", "f": "#forge:ingots/steel"}, 1),
    # anti-ship / land-attack missile (Independence strike module): the Tomahawk's layout with one
    # warhead in place of the TNT
    ("rgm_184_nsm", "rgm_184_nsm", [" b ", "aca", "fef"],
     {"a": "#forge:plates/copper", "b": S + "seeker", "c": S + "high_energy_explosives",
      "e": S + "missile_engine", "f": "#forge:ingots/steel"}, 1),
    # air-launched cruise missile (B-52): seeker, warhead and motor in line in a steel and copper body
    ("agm_86_alcm", "agm_86_alcm", ["fbf", "aca", " e "],
     {"a": "#forge:plates/copper", "b": S + "seeker", "c": S + "high_energy_explosives",
      "e": S + "missile_engine", "f": "#forge:ingots/steel"}, 1),
    # hypersonic strike: two Tomahawks joined (like SBW's extra large AG), and split back
    ("cps_missile", "cps_missile", [W + "bgm_109_tomahawk", W + "bgm_109_tomahawk"], None, 1),
    ("bgm_109_tomahawk_from_cps_missile", "bgm_109_tomahawk", [W + "cps_missile"], None, 2),
    # anti-submarine rocket (Zumwalt): a small torpedo (seeker, explosives) on a big booster
    ("rum_139_asroc", "rum_139_asroc", ["fbf", "ece", "fef"],
     {"b": S + "seeker", "c": S + "high_energy_explosives", "e": S + "missile_engine",
      "f": "#forge:ingots/steel"}, 1),
    # heavyweight torpedo (Virginia): seeker and warhead in a steel body, the motor at the tail
    ("mk48_torpedo", "mk48_torpedo", ["fbf", "cdc", "fef"],
     {"b": S + "seeker", "c": S + "high_energy_explosives", "d": "minecraft:tnt",
      "e": S + "missile_engine", "f": "#forge:ingots/steel"}, 1),
]


def ingredient(v):
    return {"tag": v[1:]} if v.startswith("#") else {"item": v}


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c) + (255,)


def icon(body, nose, band, fins, length, thick):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    start = (16 - length) // 2

    def put(x, y, c):
        if 0 <= x < 16 and 0 <= y < 16:
            px[x, y] = c

    for i in range(length):
        x, y = start + i, 15 - (start + i)              # tail bottom-left -> nose top-right
        if i >= length - 2:
            col = shade(nose, 1.0 if i == length - 1 else 1.15)
        elif band and i in (length - 5, length - 4):
            col = shade(band, 1.0)
        else:
            col = shade(body, 1.0)
        put(x, y, col)
        put(x + 1, y, shade(col[:3], 0.8))              # lit / shaded sides give it volume
        put(x, y - 1, shade(col[:3], 1.05))
        if thick and 1 < i < length - 2:
            put(x + 1, y - 1, shade(col[:3], 0.95))
    tail = (start, 15 - start)
    if fins:                                             # tail fins
        for dx, dy in ((-1, -1), (1, 1), (-1, 0), (0, 1)):
            put(tail[0] + dx, tail[1] + dy, shade(body, 0.65))
    put(tail[0] - 1, tail[1] + 1, (255, 150, 40, 255))   # motor glow
    return img


def main():
    os.makedirs(f"{ASSETS}/textures/item", exist_ok=True)
    os.makedirs(f"{ASSETS}/models/item", exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    for name, spec in MISSILES.items():
        # icons: tools/missiles/make_item_icons.py (32x32, SBW item style)
        with open(f"{ASSETS}/models/item/{name}.json", "w") as f:
            json.dump({"parent": "minecraft:item/generated",
                       "textures": {"layer0": f"warfare_vehicles:item/{name}"}}, f, indent=2)
            f.write("\n")
        print("wrote", name)
    for file, name, pattern, key, count in RECIPES:
        result = {"item": f"warfare_vehicles:{name}", "count": count}
        if key is None:
            recipe = {"type": "minecraft:crafting_shapeless", "category": "equipment",
                      "ingredients": [ingredient(v) for v in pattern], "result": result}
        else:
            recipe = {"type": "minecraft:crafting_shaped", "category": "equipment",
                      "key": {k: ingredient(v) for k, v in key.items()}, "pattern": pattern,
                      "result": result, "show_notification": True}
        with open(f"{DATA}/{file}.json", "w") as f:
            json.dump(recipe, f, indent=2)
            f.write("\n")
        print("wrote recipe", file)


if __name__ == "__main__":
    main()
