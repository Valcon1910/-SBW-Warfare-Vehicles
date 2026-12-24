"""
32x32 item icons for the Zumwalt's missile rounds and the Virginia's torpedo in the style of SBW's missile items (drawn
from scratch here, nothing copied): the missile laid diagonally tail bottom-left to nose
top-right, shaded light on the upper side and dark below with a dark outline, dark lines at
the section joints, a coloured
nose and fins, a red "AG" / blue "AA" role badge top-left and a size letter in a black corner
triangle bottom-right.
"""
import math
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'main', 'resources', 'assets',
                                    'warfare_vehicles', 'textures', 'item'))
N = 32
OUTLINE = (34, 36, 40, 255)

FONT = {   # 3x5 pixel glyphs
    "A": ["010", "101", "111", "101", "101"], "G": ["011", "100", "101", "101", "011"],
    "M": ["101", "111", "111", "101", "101"], "L": ["100", "100", "100", "100", "111"],
    "E": ["111", "100", "110", "100", "111"], "S": ["011", "100", "010", "001", "110"],
    "H": ["101", "101", "111", "101", "101"],
}


def text(px, s, x, y, col):
    for ch in s:
        for j, row in enumerate(FONT[ch]):
            for i, c in enumerate(row):
                if c == "1":
                    px[x + i, y + j] = col
        x += 4


def missile(spec):
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    px = img.load()
    t0, t1 = spec["tail"], spec["nose"]          # along the diagonal, pixels from the bottom-left corner
    ax, ay = 2.5, N - 3.5                        # axis origin (bottom-left)
    ux, uy = 1 / math.sqrt(2), -1 / math.sqrt(2) # axis direction (to the top-right)
    vx, vy = -uy, ux                             # perpendicular (towards the top-left = lit side)
    shape = {}
    for y in range(N):
        for x in range(N):
            dx, dy = x + 0.5 - ax, y + 0.5 - ay
            t = dx * ux + dy * uy
            s = dx * vx + dy * vy                # >0: upper-left (lit)
            if not t0 <= t <= t1:
                continue
            r = spec["radius"](t)
            part = None
            if abs(s) <= r:
                part = "body"
            for (f0, f1, span, kind) in spec.get("fins", ()):
                if f0 <= t <= f1 and abs(s) <= span(t):
                    part = part or kind
            if part:
                shape[(x, y)] = (part, t, s, r)
    for (x, y), (part, t, s, r) in shape.items():
        edge = any((x + a, y + b) not in shape for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            px[x, y] = OUTLINE
            continue
        if part == "body":
            base = spec["body"](t)
            k = 1.15 if s > r * 0.3 else (0.78 if s < -r * 0.3 else 1.0)
            # section joints: one crisp pixel diagonal across the body at each station
            if any(x - y == round(ax - ay + L * math.sqrt(2)) for L in spec.get("lines", ())):
                k *= 0.4
        else:
            base = spec["fin_col"]
            k = 0.9
        px[x, y] = tuple(max(0, min(255, int(c * k))) for c in base) + (255,)
    # role badge top-left
    role = spec["role"]
    bg = (190, 40, 40, 255) if role in ("AG", "AS") else (70, 120, 220, 255)
    for y in range(0, 9):
        for x in range(0, 11):
            if x in (0, 10) or y in (0, 8):
                px[x, y] = (20, 20, 22, 255)
            else:
                px[x, y] = bg
    text(px, role, 2, 2, (240, 240, 240, 255))
    # size letter bottom-right in a black corner triangle
    for y in range(N - 10, N):
        for x in range(N - 10, N):
            if x + y >= 2 * N - 11:
                px[x, y] = (12, 12, 14, 255)
    text(px, spec["size"], N - 5, N - 6, (240, 240, 240, 255))
    return img


WHITE = (226, 228, 228)


def segs(*parts):
    """Body colour by station: [(t_end, colour), ...]."""
    def f(t):
        for end, col in parts:
            if t <= end:
                return col
        return parts[-1][1]
    return f


SPECS = {
    # ESSM: slender, small tail fins, long strakes, grey nose
    "rim_162_essm": dict(role="AA", size="M", lines=(9, 16, 25, 31), tail=4, nose=37, radius=lambda t: 1.6 if t < 34 else 1.6 * (37 - t) / 3 + 0.3,
                         body=segs((33, WHITE), (40, (150, 154, 160))), fin_col=(200, 202, 204),
                         fins=[(4, 8, lambda t: 3.6 - (t - 4) * 0.4, "fin"), (14, 24, lambda t: 2.4, "fin")]),
    # RAM: the slimmest, dark infrared dome, one pair of canards near the nose, folding tail fins
    "rim_116_ram": dict(role="AA", size="S", lines=(9, 22, 30), tail=5, nose=36, radius=lambda t: 1.5 if t < 32 else 1.5 * (36 - t) / 4 + 0.3,
                        body=segs((7, (206, 172, 52)), (31, WHITE), (40, (58, 70, 84))), fin_col=(190, 192, 194),
                        fins=[(5, 9, lambda t: 4.0 - (t - 5) * 0.5, "fin"), (28, 30, lambda t: 3.6, "fin")]),
    # SM-6: longer, booster section with big fins, dark radome, red band
    "rim_174_sm6": dict(role="AA", size="L", lines=(10, 14, 21, 28, 34), tail=3, nose=39, radius=lambda t: (2.2 if t < 12 else 1.8) if t < 35 else 1.8 * (39 - t) / 4 + 0.3,
                        body=segs((11, (205, 207, 208)), (13, (170, 40, 40)), (35, WHITE), (40, (70, 74, 80))),
                        fin_col=(190, 192, 194),
                        fins=[(3, 9, lambda t: 4.6 - (t - 3) * 0.45, "fin"), (16, 22, lambda t: 3.0, "fin")]),
    # Tomahawk: thick, rounded nose, stub wings mid-body, orange tail
    "bgm_109_tomahawk": dict(role="AG", size="L", lines=(8, 14, 24, 31), tail=4, nose=37, radius=lambda t: 2.4 if t < 33 else math.sqrt(max(0.0, 2.4 ** 2 - (t - 33) ** 2 * 1.2)) + 0.4,
                             body=segs((7, (220, 120, 40)), (38, WHITE)), fin_col=(210, 120, 45),
                             fins=[(4, 7, lambda t: 3.8, "fin"), (19, 23, lambda t: 6.0 - (t - 19) * 0.5, "fin")]),
    # CPS: big hypersonic glide body, dark cone with a white booster
    "cps_missile": dict(role="AG", size="E", lines=(8, 14, 21, 28), tail=2, nose=39, radius=lambda t: 3.0 if t < 22 else 3.0 * (39 - t) / 17 + 0.4,
                        body=segs((20, WHITE), (22, (40, 42, 46)), (40, (64, 66, 72))), fin_col=(180, 182, 184),
                        fins=[(2, 6, lambda t: 4.8 - (t - 2) * 0.3, "fin")]),
    # NSM: short grey stealthy body on a white booster, swept wings, dark infrared window
    "rgm_184_nsm": dict(role="AG", size="M", lines=(10, 20, 28), tail=4, nose=37,
                        radius=lambda t: 1.7 if t < 9 else (2.4 if t < 29 else 2.4 * (37 - t) / 8 + 0.3),
                        body=segs((9, WHITE), (24, (142, 148, 152)), (26, (206, 172, 52)), (34, (142, 148, 152)), (40, (58, 70, 84))),
                        fin_col=(112, 118, 122), fins=[(9, 12, lambda t: 4.4 - (t - 9) * 0.4, "fin"), (15, 20, lambda t: 5.6 - (t - 15) * 0.6, "fin")]),
    # ALCM: long dark grey body, shark nose, long swept wings, small tail
    "agm_86_alcm": dict(role="AG", size="L", lines=(9, 17, 26, 34), tail=2, nose=40,
                        radius=lambda t: 1.5 + t * 0.1 if t < 10 else (2.5 if t < 32 else 2.5 * (40 - t) / 8 + 0.3),
                        body=segs((3, (74, 77, 81)), (12, (112, 117, 122)), (14, (206, 172, 52)), (33, (112, 117, 122)), (41, (92, 96, 101))),
                        fin_col=(98, 103, 108), fins=[(3, 6, lambda t: 4.6 - (t - 3) * 0.4, "fin"), (16, 22, lambda t: 7.6 - (t - 16) * 0.8, "fin")]),
    # VL-ASROC: white booster with small fins, dark interstage, yellow-banded torpedo section, grey nose cap
    "rum_139_asroc": dict(role="AS", size="L", lines=(9, 17, 24, 32), tail=3, nose=39,
                          radius=lambda t: 2.3 if t < 33 else 2.3 * math.sqrt(max(0.0, (39 - t) / 6)) + 0.3,
                          body=segs((16, WHITE), (18, (74, 77, 81)), (28, WHITE), (30, (206, 172, 52)), (32, WHITE), (40, (150, 154, 157))),
                          fin_col=(184, 187, 188), fins=[(3, 7, lambda t: 4.4 - (t - 3) * 0.3, "fin")]),
    # Mk 48: fat dark-grey cylinder, blunt black seeker nose, small fins inside the pump-jet shroud
    "mk48_torpedo": dict(role="AS", size="H", lines=(10, 18, 28), tail=4, nose=37,
                         radius=lambda t: (1.6 + (t - 4) * 0.4 if t < 7 else 2.8) if t < 34 else math.sqrt(max(0.0, 2.8 ** 2 - (t - 34) ** 2 * 0.9)) + 0.5,
                         body=segs((33, (88, 92, 96)), (38, (36, 38, 40))), fin_col=(60, 62, 66),
                         fins=[(4, 7, lambda t: 3.6, "fin")]),
}

if __name__ == "__main__":
    for name, spec in SPECS.items():
        path = os.path.join(OUT, name + ".png")
        missile(spec).save(path)
        print("wrote", path)
