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
from paint import relief, Grid, _hash, crisp, straight, stamp, vnoise  # noqa: E402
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
# Everything but the deck: the Zumwalt's light haze grey as painted steel plating. Fine texel
# noise and a slight tone change from plate to plate, very faint plate seams, upward faces and
# the upper edges of each facet a little lighter, the waterline and the corners a little
# darker, so the facets read apart in game. Clean: no rust, dirt or painted doors.
SHIP_GREY = np.array([146, 150, 151], float)       # light haze grey, hull and deckhouse
ROOF_GREY = np.array([124, 129, 134], float)       # walkable roofs (non-skid, a touch darker)
RED_BELOW = np.array([92, 36, 33], float)          # anti-fouling below the waterline
BOOT_TOP = np.array([36, 38, 40], float)           # black boot-top band at the waterline
GLASS = np.array([24, 30, 37], float)              # bridge window glass
GLASS_SKY = np.array([84, 100, 114], float)        # sky reflected at the top of the panes
MAST_GREY = np.array([112, 118, 123], float)
PLATE_GREY = np.array([78, 83, 88], float)         # rotating radar plate
BRONZE = np.array([150, 112, 64], float)
SUN = np.array([0.42, 0.80, -0.43]) / np.linalg.norm([0.42, 0.80, -0.43])   # up, port, forward
PLATE_H, PLATE_L = 2.0, 3.0                        # plate height / length (m)


def grid_lines(field, step, offset=0.0):
    """One-texel lines where ``field`` crosses a multiple of ``step``: plate seams that stay
    straight and unbroken, since the charts lie on the world texel grid."""
    k = np.floor((field - offset) / step)
    m = np.zeros(k.shape, bool)
    m[:-1, :] |= k[:-1, :] != k[1:, :]
    m[:, :-1] |= k[:, :-1] != k[:, 1:]
    return m


def _along(g):
    """The horizontal coordinate running along a wall: station on sides, half-breadth on
    the front and aft faces."""
    return g.z if abs(g.n[0]) >= abs(g.n[2]) else g.x


def steel(g, base, plates=True, seams=0.035, facets=1.0, edges=True):
    """Painted steel: facet tone, plate-to-plate tone, texel grain, faint seams, lighter upper
    edges, darker corners."""
    P, n = g.P, np.asarray(g.n, float)
    tone = 1 - 0.03 + facets * (0.06 * float(n @ SUN) + 0.05 * max(0.0, float(n[1])))
    tone = tone + 0.012 * (vnoise(P, (13.0, 9.0, 19.0), 31) - 0.5) * 2          # broad drift
    q = np.round(P * g.D).astype(np.int64)                                       # texel grain
    tone = tone + 0.022 * (_hash(q[..., 0], q[..., 1], q[..., 2], 32) - 0.5) * 2
    wall = abs(n[1]) < 0.85
    if plates:
        u = _along(g) if wall else g.z
        v = g.y if wall else g.x
        tone = tone + 0.014 * (_hash(np.floor(u / PLATE_L).astype(np.int64),
                                     np.floor(v / PLATE_H).astype(np.int64), 0, 33) - 0.5) * 2
        seam = grid_lines(u, PLATE_L) | grid_lines(v, PLATE_H)
        tone = np.where(seam, tone * (1 - seams), tone)
    if wall and edges:
        ed = g.edge_distance()
        top, bot = float(g.y.max()), float(g.y.min())
        tone = np.where((ed < 0.14) & (g.y > top - 0.14), tone * 1.06, tone)          # upper edge
        corner = np.clip(1 - np.minimum(ed, g.y - bot) / 0.4, 0, 1) * (g.y < bot + 0.4)
        tone = tone * (1 - 0.05 * corner)                                            # corners
    return np.broadcast_to(base, P.shape) * tone[..., None]


def hull(g):
    x, y, z = g.x, g.y, g.z
    # along the deckhouse the hull side carries straight on up into its walls: no edge shading
    # there, so the two read as one face
    joined = float(z.min()) > bz.DH_FRONT - 0.5 and float(z.max()) < bz.DH_AFT + 0.5
    col = steel(g, SHIP_GREY, edges=not joined)
    col *= (1 - 0.06 * np.clip(1 - y / 2.5, 0, 1))[..., None]          # darker toward the waterline
    col[y < 0.35] = BOOT_TOP                             # boot top just above the waterline
    for side in (1, -1):                                 # "1000" on both bow sides
        d, h = 30.0, 4.6
        w = bz.waterplane(d) - h * np.tan(bz.TUMBLEHOME)
        m = stamp(g, (side * w, h, d), (0, 0, side), (side, 0, 0), NUMBER_BITMAP)
        col[m] = NUMBER
    if g.n[2] > 0.5:                                     # her name across the stern
        m = stamp(g, (0.0, 7.35, float(z.mean())), (-1, 0, 0), (0, 0, 1), NAME_BITMAP, max_depth=2.0)
        col[m] = NUMBER * 1.25
    if abs(g.n[0]) > 0.3:
        draft_marks(g, col)
        side_openings(g, col)
        quarter_ports(g, col)
        col = runs(g, col)
        # salt and scum in a soft band above the boot top, a little stronger toward the stern
        band = np.clip(1 - np.abs(y - 0.55) / 0.5, 0, 1) * (0.5 + 0.5 * z / bz.LENGTH)
        band = band * (0.6 + 0.8 * vnoise(g.P, (1.2, 0.5, 1.2), 51))
        col = col + (np.array([150, 150, 138]) - col) * (0.22 * band * (y > 0.35))[..., None]
    return col


NAME_BITMAP = text_bitmap("ZUMWALT", int(round(1.0 * bz.TEXELS_PER_M)))


def quarter_ports(g, col):
    """Mooring ports in the stern quarters (open, dark, with a pale lip) and the small flush
    plates and vents dotted along the side (photos)."""
    t = 1.0 / g.D
    for d0, d1, h0, h1 in ((172.0, 174.6, 4.6, 6.2), (162.5, 163.7, 4.6, 6.2), (24.0, 25.2, 5.2, 6.4)):
        lip = (g.z > d0 - 2 * t) & (g.z < d1 + 2 * t) & (g.y > h0 - 2 * t) & (g.y < h1 + 2 * t)
        col[lip] = SHIP_GREY * 1.08
        col[(g.z > d0) & (g.z < d1) & (g.y > h0) & (g.y < h1)] = DARK * 0.8
    for d, h, w, hh in ((158.5, 5.2, 1.0, 1.5), (134.0, 4.9, 1.0, 1.6), (127.0, 6.1, 0.5, 0.5), (98.0, 5.4, 0.9, 1.6),
                        (86.0, 6.0, 0.5, 0.5), (74.5, 4.8, 0.9, 1.6), (54.0, 5.6, 0.6, 0.6), (44.0, 5.0, 0.9, 1.5)):
        col[outline(g, g.z, g.y, d - w / 2, d + w / 2, h - hh / 2, h + hh / 2)] *= 0.82
    # the shell's welded strakes, and overboard discharges just above the boot top
    for h in (2.05, 4.35):
        col[straight(g, g.y, h)] *= 0.95
    k = np.round(g.z / 9.5)
    col[(np.hypot(g.z - k * 9.5 - 0.7 * np.sin(k * 7), g.y - 1.25) < 0.14) & (g.z > 30)] = DARK


def draft_marks(g, col):
    """White draft marks at the bow, amidships and the stern: a tick every 0.5 m."""
    for d in (12.0, 92.0, 176.0):
        m = (np.abs(g.z - d) < 0.22) & (g.y > 0.5) & (g.y < 3.1) & (((g.y - 0.5) / 0.5) % 1 < 0.45)
        col[m] = MARK * 0.92


def outline(g, u, v, u0, u1, v0, v1):
    """One-texel outline of a rectangle."""
    inside_u, inside_v = (u > u0) & (u < u1), (v > v0) & (v < v1)
    return (straight(g, u, u0, inside_v) | straight(g, u, u1, inside_v)
            | straight(g, v, v0, inside_u) | straight(g, v, v1, inside_u))


def side_openings(g, col):
    """The gaps round the flush shell doors in the ship's side: boat and embarkation doors, the
    torpedo-countermeasure and refuelling panels. Closed they are only thin straight lines."""
    for d0, d1, h0, h1 in ((104.0, 112.0, 2.4, 6.0), (118.0, 121.0, 3.4, 6.0), (150.0, 156.0, 2.8, 6.2),
                           (66.0, 69.0, 3.8, 6.0)):
        gap = outline(g, g.z, g.y, d0, d1, h0, h1)
        col[gap] *= 0.80
        inner = (g.z > d0) & (g.z < d1) & (g.y > h0) & (g.y < h1) & ~gap
        col[inner] *= 0.985


def underwater(g):
    col = steel(g, RED_BELOW, plates=False, facets=0.5)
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


PAD_R0, PAD_R1 = 5.0, 5.3                              # landing circle ring radii
LIGHT_RED = np.array([196, 40, 34], float)              # deck-edge lights
EDGE_STRIP = 0.9                                        # lighter deck-edge strip outside the border


def thick(g, field, value, keep, texels=3):
    """A straight line ``texels`` wide (adjacent texel rows/columns). straight() spans the
    whole extent of ``keep``, so gaps in it (dashes, the circle) are cut out again here."""
    m = np.zeros(g.x.shape, bool)
    for k in range(texels):
        m |= straight(g, field, value + (k - (texels - 1) / 2) / g.D, keep)
    return m & keep


def flight_deck(g):
    """Helipad, laid out like the real flight deck: dark non-skid inside a white border inset
    from the deck edges and across both ends, lighter strips along the deck edges with red
    edge lights, a solid centreline, the landing circle (with its centre spot) toward the
    hangar end, a dashed athwartships line through it and another a third of the way from the
    stern, and a grid of tie-down points."""
    x, z = g.x, g.z
    col = finish(g, FLIGHT, 0.5)
    col *= (1 + 0.05 * (vnoise(g.P, 0.1, 6) - 0.5))[..., None]
    q = np.round(g.P * g.D).astype(np.int64)                                      # non-skid grain
    col *= (1 + 0.035 * (_hash(q[..., 0], q[..., 1], q[..., 2], 41) - 0.5) * 2)[..., None]
    edge = deck_edge_v(z)
    strip = np.abs(x) > edge - EDGE_STRIP
    col[strip] = col[strip] * 1.5
    z0, z1 = bz.DH_AFT + 2.5, bz.LENGTH - 1.6                                     # end lines
    e = bz.deck_edge(z1) - EDGE_STRIP - 0.15                                      # side lines
    inside = (z > z0) & (z < z1) & (np.abs(x) < e)
    # tie-down points on a 1.5 m grid (under the markings)
    tx = np.abs(((x + 0.75) % 1.5) - 0.75)
    tz = np.abs(((z - z0 + 0.75) % 1.5) - 0.75)
    col[(np.hypot(tx, tz) < 0.1) & inside] *= 0.6
    mark = np.zeros(x.shape, bool)
    run = (z > z0 - 0.15) & (z < z1 + 0.15)
    for side in (1, -1):
        mark |= thick(g, x, side * e, run)
    across = np.abs(x) < e + 0.15
    mark |= thick(g, z, z0, across) | thick(g, z, z1, across)
    mark |= thick(g, x, 0.0, (z > z0) & (z < z1))                                 # centreline
    r = np.hypot(z - bz.PAD_D, x)
    mark |= (r > PAD_R0) & (r < PAD_R1)                                           # landing circle
    mark |= r < 0.35                                                              # centre spot
    for zd in (bz.PAD_D, z1 - (z1 - z0) / 3.0):                                   # dashed lines
        dash = ((x + e) % 2.0) < 1.2
        mark |= thick(g, z, zd, (np.abs(x) < e) & dash)
    col[mark] = MARK
    for side in (1, -1):                                                          # edge lights
        for zl in np.arange(z0 + 1.0, z1, 6.0):
            light = (np.abs(z - zl) < 0.18) & (np.abs(x - side * (bz.deck_edge(zl) - EDGE_STRIP / 2)) < 0.18)
            col[light] = LIGHT_RED
    return col


WIN_Y0, WIN_Y1 = 5.4, 6.3        # bridge windows: a row across the front, ~30 % up (photos)
WIN_PITCH, WIN_W = 1.5, 1.05     # pane spacing / width along the face


def bridge_windows(g, col, above):
    """Separate bridge windows across the upper front face and its front corner facets, just
    above the seam: straight rectangles laid out on the facet's own texel grid (columns along
    the level u axis, rows by height), dark glass grading to a sky reflection, a thin frame."""
    pitch, width = int(round(WIN_PITCH * g.D)), int(round(WIN_W * g.D))
    s_tex = np.floor(g.s * g.D).astype(np.int64)            # world-aligned texel column
    col_in = (s_tex % pitch) < width
    row = (above > WIN_Y0) & (above < WIN_Y1)
    # whole panes only: drop the ones the facet's edges would cut
    k = s_tex // pitch
    whole = np.zeros(k.shape, bool)
    for kk in np.unique(k[row]):
        cols = (k == kk) & row & col_in
        if cols.any() and (cols.sum(axis=1).max() >= width) and (g.edge_distance()[cols].min() > 0.12):
            whole |= cols
    pane = whole
    frac = np.clip((above - WIN_Y0) / (WIN_Y1 - WIN_Y0), 0, 1)
    glass = GLASS + (GLASS_SKY - GLASS) * (frac ** 1.8)[..., None]
    col[pane] = glass[pane]
    rim = 1.0 / bz.TEXELS_PER_M
    edge = (s_tex % pitch == 0) | (s_tex % pitch == width - 1) | (above < WIN_Y0 + rim) | (above > WIN_Y1 - rim)
    col[pane & edge] = SHIP_GREY * 0.55
    return col


def deckhouse(g):
    """The deckhouse and hangar block: light haze steel plating, the bridge windows above the
    seam on the front, slightly darker non-skid roofs."""
    n = g.n
    above = g.y - bz.DECK_H
    if n[1] > 0.9:                                       # roofs
        col = steel(g, ROOF_GREY)
        col *= (1 + 0.03 * (vnoise(g.P, 0.12, 24) - 0.5))[..., None]     # non-skid
        e = g.edge_distance()
        col[e < 0.45] *= 1.10                            # bare margin round the non-skid
        col[np.abs(e - 0.45) * g.D < 0.5] *= 0.82
        return col
    col = steel(g, SHIP_GREY, edges=False)              # one plate per face, deck to roof
    front = float(g.z.mean()) < bz.upper_d_front(bz.TOWER_H) + 4.0      # not the roof blocks aft
    if n[2] < -0.3 and float(above.mean()) > bz.BAND_H and front:  # upper front face, corner facets
        col = bridge_windows(g, col, above)
    tower_details(g, col, above)
    return relief(g, runs(g, col), lift=0.07)


# Openings in the tower's composite walls, after the 2016 photos of DDG-1000 under way:
# (offset from the face's middle, height above the deck, width, height, kind)
APERTURES = {
    "front": [(-4.6, 12.0, 1.8, 2.0, "array"), (4.6, 12.0, 1.8, 2.0, "array"), (-2.6, 15.6, 0.8, 1.0, "open"),
              (2.6, 15.6, 0.8, 1.0, "open"), (0.0, 16.6, 1.6, 0.8, "array")],
    "aft": [(-1.7, 15.2, 0.7, 1.4, "open"), (0.9, 15.2, 0.7, 1.4, "open"), (3.6, 15.4, 1.6, 1.8, "array"),
            (0.2, 17.6, 1.4, 0.8, "array"), (-3.9, 13.0, 1.0, 0.5, "open")],
    "side": [(-4.4, 16.4, 1.5, 1.1, "open"), (-1.6, 13.7, 1.5, 0.8, "open"), (4.6, 11.4, 1.1, 0.8, "open"),
             (1.4, 12.2, 1.0, 2.9, "array"), (2.9, 14.6, 0.4, 1.4, "open"), (4.2, 16.7, 0.6, 0.7, "array"),
             (-6.0, 8.6, 0.9, 0.6, "open"), (6.4, 8.2, 0.6, 0.6, "array")],
}


def aperture(g, col, u, v, u0, u1, v0, v1, kind):
    """A splayed opening: bevelled frame (lit sill, shaded head) round a dark recess, or round
    an antenna face a shade darker than the wall."""
    t = 1.0 / g.D
    f = 2 * t
    outer = (u > u0 - f) & (u < u1 + f) & (v > v0 - f) & (v < v1 + f)
    inner = (u > u0) & (u < u1) & (v > v0) & (v < v1)
    if not outer.any() or g.edge_distance()[outer].min() < 0.12:
        return
    frame = outer & ~inner
    col[frame] = SHIP_GREY * 1.10
    col[frame & (v > v1)] = SHIP_GREY * 0.72
    col[frame & (u > u1) & (v <= v1)] = SHIP_GREY * 0.90
    if kind == "open":
        depth = np.clip((v - v0) / (v1 - v0), 0, 1)
        col[inner] = (np.array([52.0, 55, 58]) - 26 * depth[..., None])[inner]
    else:
        col[inner] = SHIP_GREY * 0.86
        col[inner & (grid_lines(u, 0.45) | grid_lines(v, 0.45))] *= 0.93


TILE_L, TILE_H = 1.35, 0.63          # composite panel courses on the tower (photos)


def composite(g, col, above):
    """Upper tower: the balsa-cored composite is covered in close, staggered panel courses a
    shade warmer and darker than the steel below, from the seam over the bridge windows up."""
    up = above > bz.BAND_H + 0.1
    if not up.any():
        return
    u = _along(g)
    iv = np.floor(above / TILE_H).astype(np.int64)
    uu = u + (iv % 2) * TILE_L / 2
    iu = np.floor(uu / TILE_L).astype(np.int64)
    tone = 0.94 + 0.022 * (_hash(iu, iv, 0, 61) - 0.5) + 0.02 * (_hash(iu, iv, 0, 62) > 0.93)
    tint = np.array([1.012, 1.0, 0.972])
    col[up] = (col * tone[..., None] * tint)[up]
    k = np.floor(uu / TILE_L)
    joint = np.zeros(up.shape, bool)
    joint[:, :-1] = k[:, :-1] != k[:, 1:]
    col[up & (joint | grid_lines(above, TILE_H))] *= 0.935
    col[(above > bz.BAND_H - 0.1) & (above <= bz.BAND_H + 0.1)] *= 0.62


def tower_details(g, col, above):
    composite(g, col, above)
    n = g.n
    if min(abs(n[0]), abs(n[2])) > 0.45:                  # the slanted corner facets stay plain
        return
    u = _along(g)
    mid = float(u.min() + u.max()) / 2
    if float(above.max()) > bz.TOWER_H - 1.0 and float(u.max() - u.min()) > 8:
        face = "side" if abs(n[0]) > 0.5 else ("front" if n[2] < 0 else "aft")
        for du, h, w, hh, kind in APERTURES[face]:
            aperture(g, col, u, above, mid + du - w / 2, mid + du + w / 2, h - hh / 2, h + hh / 2, kind)
    elif float(above.max()) < bz.HANGAR_H + 0.5:          # hangar block: small ports and vents
        for du, h, w, hh, kind in ((-5.4, 4.4, 0.8, 0.8, "open"), (5.4, 4.4, 1.3, 0.7, "open"), (-3.2, 4.8, 0.5, 0.5, "array")):
            aperture(g, col, u, above, mid + du - w / 2, mid + du + w / 2, h - hh / 2, h + hh / 2, kind)


def runs(g, col, k=0.035):
    """Water runs: straight faint streaks down a wall."""
    n = np.hypot(g.n[0], g.n[2]) or 1.0
    u = (g.z * g.n[0] - g.x * g.n[2]) / n                 # level across any facet: runs fall straight
    P = np.stack([u, g.y, np.zeros_like(u)], -1)
    return col * (1 + k * 2 * (vnoise(P, (0.22, 7.0, 1.0), 63) - 0.5))[..., None]


def spy_arrays(g):
    """SPY-3 arrays: flush in the faces and painted over like them, only a shade darker."""
    return steel(g, SHIP_GREY * 0.955, plates=False)


def mast(g):
    return steel(g, MAST_GREY, plates=False)


def radar_plate(g):
    return steel(g, PLATE_GREY, plates=False)


def gun(g):
    """AGS shields, their bases and the Mk 46 houses: the same painted steel, smaller plates."""
    col = steel(g, SHIP_GREY, seams=0.05)
    if abs(g.n[1]) < 0.7:                                 # access plate on each shield face
        e = g.edge_distance()
        ring = np.abs(e - 0.35) * g.D < 0.5
        col[ring] *= 0.88
        col[ring & ((g.ix + g.iy) % 4 == 0)] *= 0.8
    return relief(g, col, lift=0.09)


def bronze(g):
    """Propeller hubs and blades: polished bronze with a soft sheen."""
    col = steel(g, BRONZE, plates=False, facets=1.6)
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
    col = steel(g, DECK, plates=False, facets=0.5)
    if g.n[1] > 0.9:
        e = g.edge_distance() * bz.TEXELS_PER_M
        col[e < 1.0] *= 0.78
        col[(e >= 1.0) & (e < 2.0)] *= 1.07
    return col


def plain(g):
    return steel(g, SHIP_GREY)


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
