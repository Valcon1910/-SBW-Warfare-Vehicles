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


LOUVRE = np.array([62, 66, 70], float)


WIN_Y0, WIN_Y1 = 13.2, 14.7      # bridge window row (height above the deck)
WIN_PITCH, WIN_W = 1.45, 1.05    # pane spacing / width round the tower
WIN_REACH = 2.6                  # how far the row runs back along the sides


def bridge_windows(g, col, lines, s_round, above, half):
    """Separate framed bridge windows: dark glass with a sky reflection grading up the pane,
    a light frame round each, a shallow darker recess strip behind the whole row, and the row
    stepping round the corner so the last panes sit on the side walls."""
    reach = half + WIN_REACH
    row = (above > WIN_Y0 - 0.3) & (above < WIN_Y1 + 0.3) & (s_round < reach)
    col[row] *= 0.86                                     # recess strip
    k = np.floor(s_round / WIN_PITCH)
    off = s_round - k * WIN_PITCH - (WIN_PITCH - WIN_W) / 2   # position within the pane
    pane = row & (above > WIN_Y0) & (above < WIN_Y1) & (off > 0) & (off < WIN_W) & (k * WIN_PITCH + WIN_PITCH <= reach + 0.3)
    frac = np.clip((above - WIN_Y0) / (WIN_Y1 - WIN_Y0), 0, 1)
    glass = WINDOW + (np.array([78, 92, 104], float) - WINDOW) * (frac ** 1.6)[..., None]
    col[pane] = glass[pane]
    inner = pane & (off > 0.08) & (off < WIN_W - 0.08) & (above > WIN_Y0 + 0.08) & (above < WIN_Y1 - 0.08)
    col[pane & ~inner] = HAZE * 0.7                      # pane frames
    col[inner & (off > 0.12) & (off < 0.2) & (frac > 0.25) & (frac < 0.7)] *= 1.25   # glint
    lines |= straight(g, g.y, bz.DECK_H + WIN_Y1 + 0.3, s_round < reach)
    lines |= straight(g, g.y, bz.DECK_H + WIN_Y0 - 0.3, s_round < reach)
    return col, lines


def panel_box(lines, u, v, u0, v0, w, h, rim=0.12):
    """Outline of a rectangle (door, hatch) one rim wide on face coordinates u (across), v (up)."""
    box = (u > u0) & (u < u0 + w) & (v > v0) & (v < v0 + h)
    return lines | (box & ~((u > u0 + rim) & (u < u0 + w - rim) & (v > v0 + rim) & (v < v0 + h - rim)))


# plating strake heights above the deck, shared by every deckhouse wall
STRAKES = (3.0, 6.0, bz.HANGAR_H - 0.6, 12.0, 16.5)


def end_faces(g, col, lines, above, front):
    """Front and aft walls: plating seams (kept clear of the window band), weathertight doors
    at deck level, ventilation grilles, access hatches, a grime gradient up from the deck
    and, on the aft walls, a dark fire-station board."""
    x = g.x
    band = (above > WIN_Y0 - 0.6) & (above < WIN_Y1 + 0.6)
    clear = ~band if front else np.ones(x.shape, bool)   # the aft walls have no windows
    for w in np.arange(-6.0, 6.01, 2.0):                 # vertical butts, up to the roof aft
        lines |= straight(g, x, w, clear & ((above < WIN_Y0 - 0.6) | ~front))
    if front:
        for s in (1, -1):
            lines = panel_box(lines, s * x, above, 2.2, 0.2, 1.2, 2.1, 0.15)   # doors
            grille = (s * x > 4.0) & (s * x < 5.6) & (above > 7.2) & (above < 8.6)
            col[grille] = LOUVRE
            col[grille & ((above * 3.0) % 1.0 < 0.34)] *= 0.6
            lines = panel_box(lines, s * x, above, 0.6, 10.2, 1.0, 1.0)        # hatches
        plate = (np.abs(x) < 0.9) & (above > 3.6) & (above < 4.4)             # name board
        col[plate] = DARK * 1.3
    else:
        for s in (1, -1):
            lines = panel_box(lines, s * x, above, 3.0, 0.2, 1.2, 2.1, 0.15)   # doors
            grille = (s * x > 0.8) & (s * x < 2.2) & (above > 3.0) & (above < 4.2)
            col[grille] = LOUVRE
            col[grille & ((above * 3.0) % 1.0 < 0.34)] *= 0.6
        board = (x > -5.4) & (x < -4.6) & (above > 1.0) & (above < 2.0)       # fire station
        col[board] = np.array([128, 38, 34], float)
        lines = panel_box(lines, x, above, -0.6, 6.0, 1.2, 1.2)               # access hatch
    return col, lines


def deckhouse(g):
    """Bridge windows round the front, panel framing, side doors and hatches, exhaust grilles
    high on the aft sides of the tower, roof plating and the aft block's louvres."""
    x, y, z, n = g.x, g.y, g.z, g.n
    col = finish(g, HAZE * 1.04)
    lines = np.zeros(x.shape, bool)
    above = y - bz.DECK_H
    # bridge windows: a row of separate framed panes high on the front face that carries on
    # round the corners onto the sides; s runs round the tower from the centreline
    half = bz.dh_half_w(17.0, bz.tower_d_front(17.0)) + bz.TOWER_LIP      # front face half-width
    s_round = None
    if n[2] < -0.3:
        s_round = np.abs(x)
    elif abs(n[0]) > 0.6:
        lead = z - (bz.DH_FRONT + bz.TOWER_FRONT_RAKE * above / bz.TOWER_H - bz.TOWER_LIP)
        s_round = half + np.maximum(lead, 0) + np.where(lead < 0, 99.0, 0.0)
    if s_round is not None:
        col, lines = bridge_windows(g, col, lines, s_round, above, half)
    if abs(n[0]) > 0.6:                                  # sides
        for d0 in (96.0, 118.0, 134.0):                  # doors at deck level
            box = (z > d0) & (z < d0 + 1.4) & (above > 0.2) & (above < 2.3)
            edge = box & ~((z > d0 + 0.17) & (z < d0 + 1.23) & (above > 0.37) & (above < 2.13))
            lines |= edge
        for d0, h0 in ((104.0, 5.0), (124.0, 5.0), (138.0, 3.5)):   # access hatches
            hb = (z > d0) & (z < d0 + 1.0) & (above > h0) & (above < h0 + 1.0)
            lines |= hb & ~((z > d0 + 0.12) & (z < d0 + 0.88) & (above > h0 + 0.12) & (above < h0 + 0.88))
        grille = (z > 114.5) & (z < 120.5) & (above > 14.5) & (above < 18.5)   # exhaust grilles
        col[grille] = LOUVRE
        col[grille & ((above * 3.0) % 1.0 < 0.34)] *= 0.6
    if n[1] > 0.9:                                       # roofs (hangar roof, tower roof, aft block)
        for d in np.arange(bz.DH_FRONT, bz.DH_AFT, 3.0):
            lines |= straight(g, z, d)
        for w in (-4.5, -1.5, 1.5, 4.5):
            lines |= straight(g, x, w)
        walk = np.abs(x) < 1.1                           # non-skid walkway down the middle
        col[walk] = col[walk] * 0.82
        dots = (np.abs(((z * 2.0) % 1.0) - 0.5) < 0.06) & (np.abs(((x * 2.0) % 1.0) - 0.5) < 0.06) & ~walk
        col[dots & (above < bz.HANGAR_H + 0.5)] *= 0.7   # tie-down studs on the hangar roof
        for d0, w0 in ((132.0, 2.5), (132.0, -3.5), (124.0, 2.0)):   # roof hatches
            hb = (z > d0) & (z < d0 + 1.2) & (x > w0) & (x < w0 + 1.0)
            lines |= hb & ~((z > d0 + 0.12) & (z < d0 + 1.08) & (x > w0 + 0.12) & (x < w0 + 0.88))
    if abs(n[0]) > 0.5 and bz.HANGAR_H + 0.3 < above.mean() < bz.HANGAR_H + 2.4 and z.mean() > bz.DH_AFT - 12.0:
        lou = (above > bz.HANGAR_H + 0.7) & (above < bz.HANGAR_H + 1.9)          # aft block: louvres
        col[lou & ((above * 4.0) % 1.0 < 0.35)] *= 0.62
    if n[1] < 0.9:                                       # every wall: one set of strakes, grime
        # and streaks, all from the 3D position, so they run on across the corners unbroken
        win = (above > WIN_Y0 - 0.6) & (above < WIN_Y1 + 0.6)
        if s_round is not None:
            win &= s_round < half + WIN_REACH + 0.3
        else:
            win &= False
        for lvl in STRAKES:
            lines |= straight(g, y, bz.DECK_H + lvl, ~win)
        col *= (1 - 0.10 * np.clip(1 - above / 2.5, 0, 1))[..., None]          # deck grime
        streak = (vnoise(g.P, (0.35, 6.0, 0.35), 7) > 0.72) & (above < 8)      # rain streaks
        col[streak] *= 0.95
    if abs(n[2]) > 0.3 and abs(n[0]) < 0.5:              # front and aft faces (not the corner faces)
        col, lines = end_faces(g, col, lines, above, front=n[2] < 0)
    if abs(n[0]) > 0.9:                                  # flat sides: level seams and frames
        for d in np.arange(bz.DH_FRONT + 4.75, bz.DH_AFT, 4.75):
            lines |= straight(g, z, d)
    col[lines] *= 0.78
    return col


def gun(g):
    """AGS shield: panel lines, louvres on the sides, an access hatch at the back."""
    x, y, z, n = g.x, g.y, g.z, g.n
    col = finish(g, HAZE * 1.02)
    col[g.edge_distance() < 1.0 / bz.TEXELS_PER_M] *= 0.8
    above = y - bz.DECK_H
    if abs(n[0]) > 0.5:
        for dc in (bz.AGS_D, bz.AGS2_D):
            lou = (np.abs(z - (dc + 1.5)) < 1.2) & (above > 1.2) & (above < 2.2)
            col[lou & ((above * 4.0) % 1.0 < 0.35)] *= 0.6
    if n[2] > 0.5:                                       # rear face: access door
        door = (np.abs(x) < 0.7) & (above > 0.6) & (above < 2.4)
        col[door & ~((np.abs(x) < 0.58) & (above > 0.72) & (above < 2.28))] *= 0.6
    return col


def mk46(g):
    """Mk 46 gun house: panel edges, the sight window, louvres on the drum housing."""
    x, y, z, n = g.x, g.y, g.z, g.n
    col = finish(g, HAZE * 1.0)
    col[g.edge_distance() < 1.0 / bz.TEXELS_PER_M] *= 0.75
    above = y - bz.MK46_ROOF
    if n[2] > 0.5:                                       # rear: drum housing louvres
        col[((above * 5.0) % 1.0 < 0.3) & (above > 0.45) & (above < 0.95)] *= 0.6
    if abs(n[0]) > 0.8:                                  # cheeks: sight window on the pod
        win = (np.abs(z - (bz.MK46_D - 0.3)) < 0.18) & (above > 1.0) & (above < 1.3)
        col[win] = WINDOW
    if n[1] > 0.8:                                       # roof seams
        col[(np.abs(z - bz.MK46_D) < 0.03)] *= 0.75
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
    if bone.startswith("turret"):
        return gun
    if bone in ("move_mk46L", "move_mk46R"):
        return mk46
    if bone == "deckhouse_arrays":
        return arrays
    if bone in ("hangar", "boatBay", "cps"):
        return interior
    if bone.startswith("pvls"):
        return well_group
    if bone.startswith("move_cpsHatch"):
        return lambda g: hatch(g, False)
    if bone.startswith("move_pvlsHatch") or bone.startswith("move_tlamHatch"):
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
