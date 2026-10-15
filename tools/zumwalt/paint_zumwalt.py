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

DECK = np.array([90, 95, 99], float)
FLIGHT = np.array([62, 65, 68], float)          # non-skid flight deck
DARK = np.array([40, 42, 44], float)            # interiors, wells
MARK = np.array([214, 216, 210], float)         # flight deck markings
NUMBER = np.array([58, 61, 64], float)          # low-visibility hull number
# "paint" is the cell tiny slivers of painted parts fall back to; the deck has some, so it
# keeps its approved colour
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
# Everything but the deck: the Zumwalt's haze grey kept clean and seamless (a stealth ship has
# no visible plating, doors or fittings on its faces). Each flat facet gets its own tone from
# its angle to one fixed sun, so neighbouring facets read apart in game, while within a facet
# there is only a faint large-scale tone drift and some rain streaking.
SHIP_GREY = np.array([108, 114, 119], float)       # haze grey, hull and deckhouse
ROOF_GREY = np.array([102, 107, 112], float)       # walkable roofs (non-skid, a touch darker)
RED_BELOW = np.array([92, 36, 33], float)          # anti-fouling below the waterline
BOOT_TOP = np.array([36, 38, 40], float)           # black boot-top band at the waterline
GLASS = np.array([24, 30, 37], float)              # bridge window glass
GLASS_SKY = np.array([84, 100, 114], float)        # sky reflected at the top of the panes
MAST_GREY = np.array([92, 97, 102], float)
PLATE_GREY = np.array([70, 75, 80], float)         # rotating radar plate
BRONZE = np.array([150, 112, 64], float)
SUN = np.array([0.42, 0.80, -0.43]) / np.linalg.norm([0.42, 0.80, -0.43])   # up, port, forward


def stealth(g, base, drift=1.0, facets=1.0):
    """Clean haze finish: facet tone from the sun, faint drift and grain, no lines."""
    P = g.P
    n = np.asarray(g.n, float)
    tone = 1 + facets * 0.075 * float(n @ SUN) - 0.02
    tone = tone + drift * (0.018 * (vnoise(P, (11.0, 7.0, 17.0), 21) - 0.5) * 2
                           + 0.006 * (vnoise(P, 0.45, 22) - 0.5) * 2)
    return np.broadcast_to(base, P.shape) * tone[..., None]


def weather(g, col, above):
    """Faint rain streaks running down the walls, a little grime low down."""
    if abs(g.n[1]) < 0.85:
        streak = vnoise(g.P, (0.5, 7.0, 0.5), 23)
        col *= (1 - 0.025 * np.clip((streak - 0.6) / 0.4, 0, 1))[..., None]
        col *= (1 - 0.035 * np.clip(1 - above / 1.5, 0, 1))[..., None]
    return col


def hull(g):
    x, y, z = g.x, g.y, g.z
    col = weather(g, stealth(g, SHIP_GREY), y)
    col[y < 0.35] = BOOT_TOP                             # boot top just above the waterline
    for side in (1, -1):                                 # "1000" on both bow sides
        d, h = 30.0, 4.6
        w = bz.waterplane(d) - h * np.tan(bz.TUMBLEHOME)
        m = stamp(g, (side * w, h, d), (0, 0, side), (side, 0, 0), NUMBER_BITMAP)
        col[m] = NUMBER
    return col


def underwater(g):
    col = stealth(g, RED_BELOW, 0.6, 0.5)
    col[g.y > -0.6] = BOOT_TOP
    return col


RED = np.array([150, 52, 44], float)
_EDGES = np.array([bz.section(st)[-2][1] for st in bz.STATIONS])


def deck_edge_v(z):
    """Vectorised deck-edge half-width."""
    return np.interp(z, bz.STATIONS, _EDGES)


def deck(g):
    """Forward main deck: plating, darker non-skid walkways along the edges, tie-down points,
    anchor gear on the foc'sle, red outlines round the launchers, training rings round the guns."""
    x, z = g.x, g.z
    col = finish(g, DECK)
    col *= (1 + 0.04 * (vnoise(g.P, 0.12, 5) - 0.5))[..., None]   # non-skid
    edge = deck_edge_v(z)
    walk = np.abs(x) > edge - 1.6
    col[walk] *= 0.9
    col[walk & ((vnoise(g.P, 0.05, 9) > 0.62))] *= 0.95             # worn non-skid
    seams = np.zeros(x.shape, bool)
    for d in np.arange(18.0, bz.DH_FRONT, 6.0):                     # plate butts
        seams |= straight(g, z, d, np.abs(x) < edge - 0.1)
    for w in (-6.4, -3.2, 3.2, 6.4):                                # plate seams
        seams |= straight(g, x, w, np.abs(x) < edge - 0.3)
    col[seams] *= 0.88
    # tie-down points on a 2.4 m grid away from the fittings
    tx = np.abs(((x + 1.2) % 2.4) - 1.2)
    tz = np.abs(((z + 1.2) % 2.4) - 1.2)
    clear = (np.abs(x) < edge - 1.8) & (z > 26)
    col[(np.hypot(tx, tz) < 0.11) & clear] *= 0.62
    rim = np.zeros(x.shape, bool)
    for d0, d1, w0, w1 in bz.deck_holes():                         # dark rim round every opening
        rim |= (z > d0 - 0.2) & (z < d1 + 0.2) & (x > w0 - 0.2) & (x < w1 + 0.2)
    col[rim] *= 0.72
    # CPS module plate
    cp = bz.CPS_PITCH + 0.3
    plate = (abs(z - bz.CPS_D) < cp) & (abs(x) < cp)
    col[plate] *= 0.94
    # PVLS block plate
    pd = (bz.PVLS_MOD + bz.PVLS_GAP) * bz.PVLS_ROWS / 2 + 0.2
    pw = (bz.PVLS_MOD + bz.PVLS_GAP) * bz.PVLS_COLS / 2 + 0.2
    col[(abs(z - bz.PVLS_D) < pd) & (abs(x) < pw)] *= 0.94
    # red safety outlines round both launchers
    for zc, hd, hw in ((bz.CPS_D, cp + 0.35, cp + 0.35), (bz.PVLS_D, pd + 0.35, pw + 0.35)):
        for v, f, keep in ((zc - hd, z, abs(x) < hw), (zc + hd, z, abs(x) < hw),
                           (hw, x, abs(z - zc) < hd), (-hw, x, abs(z - zc) < hd)):
            for k in (0, 1):
                col[straight(g, f, v + (k - 0.5) / g.D, keep)] = RED
    # gun mounts: training-arc rings on the deck
    for dc in (bz.AGS_D, bz.AGS2_D):
        r = np.hypot(z - dc, x)
        col[(r > 3.55) & (r < 3.75)] = MARK * 0.85
        col[(r > 3.1) & (r < 3.55)] *= 0.85
    # foc'sle: anchor hawse pipes, chain pipes and mooring bitts
    for side in (1, -1):
        col[np.hypot(z - 21.0, x - side * 2.2) < 0.45] = DARK
        col[np.hypot(z - 25.5, x - side * 1.4) < 0.3] = DARK
        chain = (z > 21.0) & (z < 25.5) & (np.abs(x - side * (2.2 - (z - 21.0) / 4.5 * 0.8)) < 0.12)
        col[chain] *= 0.6
        for d in (30.0, 42.0, 80.0):
            w = deck_edge_v(np.array(d)) - 0.9
            bitt = (np.abs(z - d) < 0.5) & (np.abs(x - side * w) < 0.22)
            col[bitt] = DARK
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


WIN_Y0, WIN_Y1 = 14.3, 15.6      # bridge window row (height above the deck), high on the front
WIN_PITCH, WIN_W = 1.5, 1.05     # pane spacing / width along the face


def bridge_windows(g, col, above):
    """Separate bridge windows across the upper tier's front face and round its front corner
    facets: dark glass grading to a sky reflection at the top, a thin dark frame round each."""
    x, z = g.x, g.z
    # distance round the front from the centreline: |x| on the front face, plus the run aft on
    # the corner facets, so the row carries on round the corners with an even pitch
    s_round = np.abs(x) + np.maximum(0.0, z - bz.upper_d_front(above)) * 1.414
    k = np.floor(s_round / WIN_PITCH)
    off = s_round - k * WIN_PITCH - (WIN_PITCH - WIN_W) / 2
    pane = (above > WIN_Y0) & (above < WIN_Y1) & (off > 0) & (off < WIN_W)
    frac = np.clip((above - WIN_Y0) / (WIN_Y1 - WIN_Y0), 0, 1)
    glass = GLASS + (GLASS_SKY - GLASS) * (frac ** 1.8)[..., None]
    col[pane] = glass[pane]
    rim = 1.0 / bz.TEXELS_PER_M
    inner = pane & (off > rim) & (off < WIN_W - rim) & (above > WIN_Y0 + rim) & (above < WIN_Y1 - rim)
    col[pane & ~inner] = SHIP_GREY * 0.62
    return col


def deckhouse(g):
    """Both tiers and the hangar block: clean faceted haze grey, the bridge windows on the upper
    tier's front, slightly darker non-skid roofs."""
    n = g.n
    above = g.y - bz.DECK_H
    if n[1] > 0.9:                                       # roofs
        col = stealth(g, ROOF_GREY, 1.4)
        col *= (1 + 0.03 * (vnoise(g.P, 0.12, 24) - 0.5))[..., None]     # non-skid
        return col
    col = weather(g, stealth(g, SHIP_GREY), above)
    if n[2] < -0.3 and float(above.mean()) > bz.BAND_H:  # upper tier front face and corner facets
        col = bridge_windows(g, col, above)
    return col


def spy_arrays(g):
    """SPY-3 arrays: flush in the faces and painted over like them, only a shade darker."""
    return stealth(g, SHIP_GREY * 0.955, 0.5)


def mast(g):
    return stealth(g, MAST_GREY, 0.6)


def radar_plate(g):
    return stealth(g, PLATE_GREY, 0.4)


def gun(g):
    """AGS shields, their bases and the Mk 46 houses: the same clean faceted grey."""
    return weather(g, stealth(g, SHIP_GREY), g.y - bz.DECK_H)


def bronze(g):
    """Propeller hubs and blades: polished bronze with a soft sheen."""
    col = stealth(g, BRONZE, 0.8, 1.6)
    col *= (1 + 0.06 * (vnoise(g.P, (0.3, 0.3, 0.3), 25) - 0.5))[..., None]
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


def hatch(g):
    """Launcher hatches on the foredeck: deck-toned plates with a thin seam round the edge."""
    col = stealth(g, DECK, 0.6, 0.5)
    if g.n[1] > 0.9:
        col[g.edge_distance() < 1.0 / bz.TEXELS_PER_M] *= 0.82
    return col


def plain(g):
    return stealth(g, SHIP_GREY)


def shader_for(bone):
    if bone == "hull":
        return hull
    if bone in ("hull_underwater", "hull_sonar") or bone.startswith("move_rudder"):
        return underwater
    if bone == "hull_deck":
        return deck                                      # approved: unchanged
    if bone == "flightDeck":
        return flight_deck                               # approved: unchanged
    if bone == "deckhouse":
        return deckhouse
    if bone == "spyArrays":
        return spy_arrays
    if bone == "mast":
        return mast
    if bone == "move_radarPlate":
        return radar_plate
    if bone.startswith(("move_agsTurret", "agsBase", "move_mk46L", "move_mk46R")):
        return gun
    if bone.startswith(("move_propeller", "propeller")):
        return bronze
    if bone in ("boatBay", "cps"):
        return interior
    if bone.startswith("pvls"):
        return well_group
    if bone.startswith(("move_cpsHatch", "move_pvlsHatch", "move_tlamHatch")):
        return hatch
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
