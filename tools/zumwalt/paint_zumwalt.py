"""
Paints the Zumwalt texture from the UV atlas (tools/rah66/uv_atlas.py, shared with the RAH-66).

Every texel of a painted chart is mapped back to its 3D position on the ship (metres:
x = half-breadth, port positive; y = height above the waterline; z = station d, metres aft of
the stem) and the finish is computed there, so lines and markings run on across charts.
Lines are exactly one texel wide and snapped to texel rows/columns where they run along the
chart axes (charts lay the ship's length along u), so they stay straight in game.
Which finish a chart gets is decided by its bone.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rah66'))
from paint import Grid, crisp, straight, stamp, vnoise  # noqa: E402
from uv_atlas import SOLID  # noqa: E402
import build_zumwalt as bz  # noqa: E402

HAZE = np.array([112, 118, 122], float)        # haze grey hull and deckhouse
DECK = np.array([90, 95, 99], float)
FLIGHT = np.array([62, 65, 68], float)          # non-skid flight deck
ANTIFOUL = np.array([88, 36, 33], float)
BOOT = np.array([34, 35, 37], float)            # boot-top band at the waterline
DARK = np.array([40, 42, 44], float)            # interiors, wells
ARRAY = np.array([50, 56, 64], float)           # SPY-3 array faces
MARK = np.array([214, 216, 210], float)         # flight deck markings
NUMBER = np.array([58, 61, 64], float)          # low-visibility hull number
WINDOW = np.array([26, 32, 38], float)
SOLID_RGBA = {"missile": (226, 224, 216, 255), "bronze": (152, 114, 66, 255),
              "metal": (74, 77, 80, 255), "paint": (112, 118, 122, 255)}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def finish(g, base, variation=1.0):
    """Base colour with large soft panel-to-panel variation and a fine grain."""
    P = g.P
    shade = 1 + variation * (0.035 * (vnoise(P, (3.0, 2.5, 6.0), 1) - 0.5) * 2
                             + 0.015 * (vnoise(P, 0.4, 2) - 0.5) * 2)
    shade += 0.03 * max(0.0, g.n[1] - 0.5)               # sun-faded upward faces
    return np.broadcast_to(base, P.shape) * shade[..., None]


def text_bitmap(text, height_texels):
    """Bold text rasterised to a crisp boolean bitmap ``height_texels`` tall."""
    font = ImageFont.truetype(FONT, int(height_texels * 1.38))
    l, t, r, b = font.getbbox(text)
    img = Image.new("L", (r - l + 2, b - t + 2), 0)
    ImageDraw.Draw(img).text((1 - l, 1 - t), text, font=font, fill=255)
    return np.asarray(img) > 127


NUMBER_BITMAP = text_bitmap("1000", int(round(3.6 * bz.TEXELS_PER_M)))


# ── shaders ───────────────────────────────────────────────────────────────────
def hull(g):
    x, y, z = g.x, g.y, g.z
    col = finish(g, HAZE)
    lines = np.zeros(x.shape, bool)
    for d in np.arange(19.0, 190.0, 9.5):                # plate butts
        lines |= straight(g, z, d, (y > 0.4))
    lines |= straight(g, y, 4.2, (z > 20) & (z < 186))   # plate seam
    col[lines] *= 0.9
    col[y < 0.35] = BOOT
    for side in (1, -1):                                 # "1000" on both bow sides
        d, h = 30.0, 4.6
        w = bz.waterplane(d) - h * np.tan(bz.TUMBLEHOME)
        m = stamp(g, (side * w, h, d), (0, 0, side), (side, 0, 0), NUMBER_BITMAP)
        col[m] = NUMBER
    return col


def underwater(g):
    col = finish(g, ANTIFOUL, 0.6)
    col[g.y > -0.6] = BOOT
    return col


def deck(g):
    x, z = g.x, g.z
    col = finish(g, DECK)
    col *= (1 + 0.04 * (vnoise(g.P, 0.12, 5) - 0.5))[..., None]   # non-skid
    rim = np.zeros(x.shape, bool)
    for d0, d1, w0, w1 in bz.deck_holes():               # dark rim round every opening
        ins = (z > d0 - 0.2) & (z < d1 + 0.2) & (x > w0 - 0.2) & (x < w1 + 0.2)
        rim |= ins
    col[rim] *= 0.72
    # CPS module plate: slightly darker square where the forward gun mount was
    plate = (abs(z - bz.CPS_D) < bz.CPS_PITCH + 0.3) & (abs(x) < bz.CPS_PITCH + 0.3)
    col[plate] *= 0.94
    col[straight(g, z, bz.CPS_D - bz.CPS_PITCH - 0.3, abs(x) < bz.CPS_PITCH + 0.3)] *= 0.7
    col[straight(g, z, bz.CPS_D + bz.CPS_PITCH + 0.3, abs(x) < bz.CPS_PITCH + 0.3)] *= 0.7
    col[straight(g, x, bz.CPS_PITCH + 0.3, abs(z - bz.CPS_D) < bz.CPS_PITCH + 0.3)] *= 0.7
    col[straight(g, x, -bz.CPS_PITCH - 0.3, abs(z - bz.CPS_D) < bz.CPS_PITCH + 0.3)] *= 0.7
    # PVLS block: darker plate with an outline round the 20 modules
    pd = (bz.PVLS_MOD + bz.PVLS_GAP) * bz.PVLS_ROWS / 2 + 0.2
    pw = (bz.PVLS_MOD + bz.PVLS_GAP) * bz.PVLS_COLS / 2 + 0.2
    inside = (abs(z - bz.PVLS_D) < pd) & (abs(x) < pw)
    col[inside] *= 0.94
    for v, f, keep in ((bz.PVLS_D - pd, z, abs(x) < pw), (bz.PVLS_D + pd, z, abs(x) < pw),
                       (pw, x, abs(z - bz.PVLS_D) < pd), (-pw, x, abs(z - bz.PVLS_D) < pd)):
        col[straight(g, f, v, keep)] *= 0.7
    return col


PAD_D = 162.0                                          # landing circle centre station
PAD_R0, PAD_R1 = 4.0, 4.4                              # landing circle ring radii


def thick(g, field, value, keep, texels=2):
    """A straight line ``texels`` wide (adjacent texel rows/columns). straight() spans the
    whole extent of ``keep``, so gaps in it (dashes, the circle) are cut out again here."""
    m = np.zeros(g.x.shape, bool)
    for k in range(texels):
        m |= straight(g, field, value + (k - (texels - 1) / 2) / g.D, keep)
    return m & keep


def flight_deck(g):
    x, z = g.x, g.z
    col = finish(g, FLIGHT, 0.5)
    col *= (1 + 0.05 * (vnoise(g.P, 0.1, 6) - 0.5))[..., None]
    mark = np.zeros(x.shape, bool)
    d0, d1 = bz.DH_AFT + 1.0, bz.LENGTH - 1.5
    run = (z > d0) & (z < d1)
    edge = bz.deck_edge(bz.LENGTH - 1.5) - 0.9
    for s in (1, -1):                                    # deck-edge safety lines
        mark |= thick(g, x, s * edge, run)
    r = np.hypot(z - PAD_D, x)
    clear = r > PAD_R1 + 0.6                             # lines stop short of the circle
    dash = ((z - d0) % 5.0) < 3.0
    mark |= thick(g, x, 0.0, run & dash & clear)         # dashed centreline
    mark |= (r > PAD_R0) & (r < PAD_R1)                  # landing circle: one closed ring
    mark |= thick(g, z, bz.DH_AFT + 3.0, abs(x) < 7.0)  # hangar foul line
    mark |= thick(g, z, bz.LENGTH - 1.5, abs(x) < edge)  # stern edge line
    col[mark] = MARK
    return col


def deckhouse(g):
    x, y, z, n = g.x, g.y, g.z, g.n
    col = finish(g, HAZE * 1.04)
    lines = np.zeros(x.shape, bool)
    above = y - bz.DECK_H
    if n[2] < -0.3:                                      # forward faces: bridge windows
        row = (above > 16.6) & (above < 17.5)
        win = row & (np.abs(x) < 3.6) & (((x + 3.6) % 1.5) < 0.9)
        col[win] = WINDOW
    if abs(n[0]) > 0.6:                                  # side doors at deck level
        for d0 in (96.0, 118.0, 134.0):
            box = (z > d0) & (z < d0 + 1.4) & (above > 0.2) & (above < 2.3)
            edge = box & ~((z > d0 + 0.17) & (z < d0 + 1.23) & (above > 0.37) & (above < 2.13))
            lines |= edge
    if abs(n[0]) > 0.9:                                  # level seam, flat sides only (stays straight)
        lines |= straight(g, y, bz.DECK_H + bz.HANGAR_H - 0.6)
    col[lines] *= 0.78
    return col


def arrays(g):
    """SPY-3 faces: darker, with a faint tile pattern of the radiating elements."""
    col = finish(g, ARRAY, 0.4)
    tiles = (((g.ix // 5) + (g.iy // 5)) % 2 == 0)
    col[tiles] *= 1.06
    return col


def interior(g):
    return finish(g, DARK, 0.3)


def well_group(g):
    col = finish(g, DARK, 0.3)
    floor = bz.DECK_H - bz.PVLS_DEPTH
    lid = (g.y > floor + 0.03) & (g.y < floor + 0.07)
    if g.n[1] > 0.9:
        col[lid] = np.array([86, 90, 94], float)
    return col


def hatch(g, cells):
    col = finish(g, DECK)
    if g.n[1] > 0.9:                                     # top face: outline + cell seams
        border = g.edge_distance() < 1.0 / bz.TEXELS_PER_M
        col[border] *= 0.65
        if cells:
            zc, xc = float(g.z.mean()), float(g.x.mean())
            seam = straight(g, g.z, zc) | straight(g, g.x, xc)
            col[seam] *= 0.65
    return col


def plain(g):
    return finish(g, HAZE)


def door(g):
    col = finish(g, HAZE)
    col[g.edge_distance() < 1.0 / bz.TEXELS_PER_M] *= 0.75
    return col


def shader_for(bone):
    if bone in ("hull",):
        return hull
    if bone in ("hull_underwater", "hull_sonar") or bone.startswith("move_rudder"):
        return underwater
    if bone == "hull_deck":
        return deck
    if bone == "flightDeck":
        return flight_deck
    if bone == "deckhouse":
        return deckhouse
    if bone == "deckhouse_arrays":
        return arrays
    if bone in ("hangar", "boatBay", "cps"):
        return interior
    if bone.startswith("pvls"):
        return well_group
    if bone.startswith("move_cpsHatch"):
        return lambda g: hatch(g, False)
    if bone.startswith("move_pvlsHatch"):
        return lambda g: hatch(g, False)
    if bone.startswith("move_hangarDoor") or bone == "move_sternDoor":
        return door
    return plain


def paint(atlas, out_path):
    W, H, D = atlas.W, atlas.H, atlas.D
    img = np.zeros((H, W, 4), float)
    for c in atlas.charts:
        if c.solid:
            img[c.y:c.y + SOLID, c.x:c.x + SOLID] = SOLID_RGBA.get(c.mat, (255, 0, 255, 255))
        else:
            g = Grid(c, D)
            img[c.y:c.y + c.h, c.x:c.x + c.w, :3] = shader_for(c.bone)(g)
            img[c.y:c.y + c.h, c.x:c.x + c.w, 3] = 255
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").save(out_path)
