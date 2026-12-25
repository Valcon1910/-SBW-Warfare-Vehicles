"""
UV atlas for the generated RAH-66 model.

Every painted surface (hull, cockpit interior, seats, panels) gets its own area of the
texture: coplanar, edge-connected polys of one material form a chart, which is laid flat
in its own plane at a fixed texel density and shelf-packed into the texture. Paint is
then computed per texel from the chart's 3D position (paint.py), so panel lines and
markings line up across charts no matter where the charts end up in the texture.

Materials that are a single colour (missiles, blades, tyres, frames, glass...) and charts
too small to carry detail share one solid cell per material instead.

Coordinates: meshes are in geo pixels (x = aircraft left, y up, z aft of the rotor axis);
charts record their planes in metres in the parts.py frame (z = metres aft of the nose).
"""
import math

ROTOR_STATION = 5.40
PAINTED = {"hull", "interior", "seat", "panel", "well"}
PAD = 2                     # texels of padding around each chart
SOLID = 4                   # size of a solid-colour cell


def _metric(p):
    return (p[0] / 16.0, p[1] / 16.0, p[2] / 16.0 + ROTOR_STATION)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    length = math.sqrt(_dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


class Chart:
    def __init__(self, bone, mat, solid=False):
        self.bone, self.mat, self.solid = bone, mat, solid
        self.polys2d = []          # polygons in chart metres (s, t)
        self.x = self.y = 0
        self.w = self.h = SOLID

    def texel(self, s, t):
        return self.x + PAD + (s - self.smin) * self.D, self.y + PAD + (t - self.tmin) * self.D


class Atlas:
    def __init__(self, width, height, density, metric=None, painted=None, align=False, level_walls=False,
                 pins=None, fine=None, along=None, shared=None):
        """``metric`` maps a geo-px position to the painter's metre frame (x side, y up, z aft);
        ``painted`` is the set of materials that get their own painted charts; ``align`` puts
        every chart's texels on one world grid, so lines painted across coplanar charts meet
        without a 1-texel step at the chart borders."""
        self.W, self.H, self.D = width, height, density
        self.align = align
        # material -> f(normal, point) giving the in-plane direction its texel rows follow (or None)
        self.along = along or {}
        # material -> direction whose coordinate is the texel column on every chart of it, so a joint
        # that crosses several facets is one unbroken line; the rows follow the chart's forward edge
        self.shared = shared or {}
        # material -> how many times the texel density its charts get
        self.fine = fine or {}
        # walls (even leaning ones) get u exactly level, so horizontal lines stay on one texel row
        self.level_walls = level_walls
        self._metric = metric or _metric
        self.painted = painted or PAINTED
        self.charts = []
        self.solid = {}            # material -> shared solid Chart
        self._meshes = []          # (mesh, [(chart, poly index list)])
        self._cubes = []           # (bone, cube)
        self.screens = {}          # art name -> Chart for MFD screen faces
        # bone -> [(x, y, w, h)] per painted chart of that bone (in creation order): those charts
        # keep exactly these cells, the rest are packed around them (see pin_layout)
        self.pins = pins or {}

    # ── charts ────────────────────────────────────────────────────────────────
    def solid_chart(self, mat):
        if mat not in self.solid:
            c = Chart(None, mat, solid=True)
            self.solid[mat] = c
            self.charts.append(c)
        return self.solid[mat]

    def add_mesh(self, bone, mesh):
        polys = [self._unique(p) for p in mesh.polys]
        parent = list(range(len(polys)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        edges = {}
        for i, vs in enumerate(polys):
            for a, b in zip(vs, vs[1:] + vs[:1]):
                edges.setdefault((min(a, b), max(a, b)), []).append(i)
        normals = [mesh.normals[p[0][1]] for p in mesh.polys]
        for share in edges.values():
            for i in share:
                for j in share:
                    if i < j and mesh.mats[i] == mesh.mats[j] and mesh.mats[i] in self.painted \
                            and _dot(normals[i], normals[j]) > 0.9995:
                        parent[find(i)] = find(j)
        groups = {}
        for i in range(len(polys)):
            groups.setdefault(find(i), []).append(i)

        assigned = []
        for idxs in groups.values():
            mat = mesh.mats[idxs[0]]
            if mat not in self.painted:
                assigned.append((self.solid_chart(mat), idxs))
                continue
            chart = self._flatten(bone, mat, mesh, polys, idxs, normals[idxs[0]])
            if chart is None:
                assigned.append((self.solid_chart(mat), idxs))
            else:
                self.charts.append(chart)
                assigned.append((chart, idxs))
        self._meshes.append((mesh, polys, assigned))

    @staticmethod
    def _unique(poly):
        vs = []
        for pi, _, _ in poly:
            if not vs or vs[-1] != pi:
                vs.append(pi)
        if len(vs) > 1 and vs[0] == vs[-1]:
            vs.pop()
        return vs

    def _flatten(self, bone, mat, mesh, polys, idxs, normal):
        pts = {pi: self._metric(mesh.positions[pi]) for i in idxs for pi in polys[i]}
        n = _norm(tuple(normal))
        # u axis along the chart's longest edge keeps long strips thin in the texture
        best, eu = -1.0, None
        for i in idxs:
            vs = polys[i]
            for a, b in zip(vs, vs[1:] + vs[:1]):
                d = _sub(pts[b], pts[a])
                d = _sub(d, tuple(n[k] * _dot(d, n) for k in range(3)))
                length = _dot(d, d)
                if length > best:
                    best, eu = length, _norm(d)
        if best <= 0:
            return None
        # Prefer the fuselage axis (z) laid along u, so station lines and markings run along
        # texel rows/columns instead of stair-stepping across the chart.
        for axis in ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)):
            proj = _sub(axis, tuple(n[k] * _dot(axis, n) for k in range(3)))
            if _dot(proj, proj) > 0.25:
                eu = _norm(proj)
                break
        if self.level_walls and abs(n[1]) < 0.85:
            lv = _cross((0.0, 1.0, 0.0), n)
            if _dot(lv, lv) > 1e-6:
                lv = _norm(lv)
                ref = 2 if abs(lv[2]) >= abs(lv[0]) else 0
                eu = lv if lv[ref] >= 0 else (-lv[0], -lv[1], -lv[2])
        if mat in self.along:
            eu = self.along[mat](n, next(iter(pts.values()))) or eu
        ev = _norm(_cross(n, eu))
        # keep v pointing "up" (or aft for floor-like faces) so text reads the right way round
        if ev[1] < -1e-6 or (abs(ev[1]) <= 1e-6 and ev[2] < 0):
            ev = (-ev[0], -ev[1], -ev[2])
        p0 = next(iter(pts.values()))
        if self.align:                     # the plane's closest point to the origin: s, t absolute
            k = _dot(p0, n)
            p0 = (n[0] * k, n[1] * k, n[2] * k)
        snap = None
        if mat in self.shared:
            basis = self._shared_basis(self.shared[mat], pts, [polys[i] for i in idxs], n, ev)
            if basis:
                p0, eu, ev, su, tv, snap = basis
        else:
            su = tv = None
        if snap is None:
            su, tv = eu, ev
        st = {pi: (_dot(_sub(p, p0), su), _dot(_sub(p, p0), tv)) for pi, p in pts.items()}
        D = self.D * self.fine.get(mat, 1)
        ss = [v[0] for v in st.values()]
        ts = [v[1] for v in st.values()]
        smin, smax, tmin, tmax = min(ss), max(ss), min(ts), max(ts)
        if self.align:
            smin = math.floor(smin * D) / D
            tmin = math.floor(tmin * D) / D if snap is None else snap - math.ceil((snap - tmin) * D - 1e-3) / D
        if (smax - smin) * D < 2.0 or (tmax - tmin) * D < 2.0:
            return None
        c = Chart(bone, mat)
        c.p0, c.eu, c.ev, c.n = p0, eu, ev, n
        c.smin, c.tmin, c.D = smin, tmin, D
        c.st = st
        c.w = int(math.ceil((smax - smin) * D)) + 2 * PAD
        c.h = int(math.ceil((tmax - tmin) * D)) + 2 * PAD
        c.polys2d = [[st[pi] for pi in polys[i]] for i in idxs]
        return c

    @staticmethod
    def _shared_basis(axis, pts, polys, n, ev):
        """(origin, u, v) of a chart whose s is exactly ``axis`` . p and whose t grows across its forward
        (or lowest) edge; the vectors that measure s and t; and the t of that edge."""
        if len(axis) == 2:                     # columns and rows both measured along world directions
            S, T = axis
            if abs(_dot(S, n)) > 0.25 or abs(_dot(T, n)) > 0.5:
                return None
            w, u = _cross(n, S), _cross(n, T)          # in-plane, square to S and to T
            u, v = tuple(c / _dot(u, S) for c in u), tuple(c / _dot(w, T) for c in w)
            q = next(iter(pts.values()))
            return tuple(q[i] - _dot(q, S) * u[i] - _dot(q, T) * v[i] for i in range(3)), u, v, S, T, 0.0
        x = sum(p[0] for p in pts.values())
        S = _norm((axis[0] if x >= 0 else -axis[0], axis[1], axis[2]))
        k = _dot(S, n)
        Sp = _sub(S, tuple(n[i] * k for i in range(3)))
        if _dot(Sp, Sp) < 0.3:
            return None
        count = {}
        for vs in polys:
            for a, b in zip(vs, vs[1:] + vs[:1]):
                e = (min(a, b), max(a, b))
                count[e] = count.get(e, 0) + 1
        ahead = ev if axis[0] == 0 else (-S[0], 0.0, S[2] * 1.5)      # what "forward" is measured along
        best = None
        for (a, b), c in count.items():
            d = _sub(pts[b], pts[a])
            length = math.sqrt(_dot(d, d))
            if c != 1 or abs(_dot(d, S)) < 0.75 * length:
                continue
            mid = tuple((p + q) / 2 for p, q in zip(pts[a], pts[b]))
            rank = _dot(mid, ahead) - 0.02 * length
            if best is None or rank < best[0]:
                best = (rank, _norm(d), pts[a])
        if best is None:
            return None
        e = best[1]
        T = _norm(_cross(n, e))
        if _dot(T, ev) < 0:
            T = (-T[0], -T[1], -T[2])
        # in-plane vectors that change one coordinate only
        u = tuple(c / _dot(e, S) for c in e)
        w = _norm(_cross(n, Sp))
        v = tuple(c / _dot(w, T) for c in w)
        # the plane's point with s = t = 0
        q = best[2]
        s0, t0 = _dot(q, S), _dot(q, T)
        p0 = tuple(q[i] - s0 * u[i] - t0 * v[i] for i in range(3))
        return p0, u, v, S, T, t0

    # ── cubes (MFD screens, lights) ───────────────────────────────────────────
    def add_cube(self, bone, cube):
        self._cubes.append((bone, cube))

    def _cube_material(self, cube):
        from parts import SWATCH
        u, v = cube["uv"]["north"]["uv"]
        for name, (su, sv) in SWATCH.items():
            if abs(su * 512 - 0.5 - u) < 1e-3 and abs(sv * 512 - 0.5 - v) < 1e-3:
                return name
        return "panel"

    def _screen_chart(self, art):
        if art not in self.screens:
            c = Chart(None, "screen", solid=True)
            c.art = art
            c.w, c.h = 24, 24
            self.screens[art] = c
            self.charts.append(c)
        return self.screens[art]

    # ── packing ───────────────────────────────────────────────────────────────
    def pin_layout(self, bones):
        """The packed cells of the painted charts of ``bones``, for ``pins`` of a later build."""
        out = {}
        for c in self.charts:
            if not c.solid and c.bone in bones:
                out.setdefault(c.bone, []).append([c.x, c.y, c.w, c.h])
            elif c.solid and c in self.solid.values():     # shared solid cells (small slivers use them)
                out["solid:" + c.mat] = [[c.x, c.y, c.w, c.h]]
        return out

    def _pack_around_pins(self):
        """Pinned charts keep their cells; every other chart goes to the first free spot
        (top-down, left-right) of an occupancy grid, largest first."""
        import numpy as np
        g = 2                                          # grid cell, texels
        gw, gh = self.W // g, self.H // g
        occ = np.zeros((gh, gw), dtype=np.int32)
        seen = {}
        free = []
        for c in self.charts:
            key = c.bone if not c.solid else ("solid:" + c.mat if c in self.solid.values() else None)
            cells = self.pins.get(key)
            if cells is None:
                free.append(c)
                continue
            i = seen.get(key, 0)
            seen[key] = i + 1
            if i >= len(cells) or cells[i][2:] != [c.w, c.h]:
                raise RuntimeError(f"pinned charts of {key} changed shape; re-pin")
            c.x, c.y = cells[i][0], cells[i][1]
            occ[c.y // g:-(-(c.y + c.h) // g), c.x // g:-(-(c.x + c.w) // g)] = 1
        for bone, cells in self.pins.items():
            if not bone.startswith("solid:") and seen.get(bone, 0) != len(cells):
                raise RuntimeError(f"pinned charts of {bone} changed count; re-pin")
        for c in sorted(free, key=lambda c: (-c.h * c.w, -c.h)):
            cw, ch = -(-c.w // g), -(-c.h // g)
            ii = np.zeros((gh + 1, gw + 1), dtype=np.int32)
            ii[1:, 1:] = occ.cumsum(0).cumsum(1)
            area = ii[ch:, cw:] - ii[:-ch, cw:] - ii[ch:, :-cw] + ii[:-ch, :-cw]
            spots = np.argwhere(area == 0)
            if not len(spots):
                raise RuntimeError("atlas overflow: lower the texel density")
            yy, xx = spots[0]
            c.x, c.y = int(xx) * g, int(yy) * g
            occ[yy:yy + ch, xx:xx + cw] = 1

    def pack(self):
        # cube materials need their cells before packing
        cube_mats = []
        for bone, cube in self._cubes:
            mat = self._cube_material(cube)
            if mat == "screen":
                cube_mats.append(("screen", self._screen_chart("off")))
                self.solid_chart("panel")          # bezel sides
            else:
                cube_mats.append((mat, self.solid_chart(mat)))

        if self.pins:
            self._pack_around_pins()
        else:
            order = sorted(self.charts, key=lambda c: (-c.h, -c.w))
            x = y = shelf = 0
            for c in order:
                if x + c.w > self.W:
                    x, y, shelf = 0, y + shelf, 0
                c.x, c.y = x, y
                x += c.w
                shelf = max(shelf, c.h)
            used_h = y + shelf
            if used_h > self.H:                    # shelves waste too much: fill the gaps instead
                self._pack_around_pins()
        self.fill = sum(c.w * c.h for c in self.charts) / float(self.W * self.H)

        # write mesh UVs (Bedrock poly_mesh v runs bottom-up)
        for mesh, polys, assigned in self._meshes:
            uvs, uv_index = [], {}
            new_polys = [None] * len(mesh.polys)
            for chart, idxs in assigned:
                for i in idxs:
                    poly = []
                    for pi, ni, _ in mesh.polys[i]:
                        if chart.solid:
                            tx, ty = chart.x + SOLID / 2, chart.y + SOLID / 2
                        else:
                            tx, ty = chart.texel(*chart.st[pi])
                        key = (round(tx / self.W, 6), round(1 - ty / self.H, 6))
                        if key not in uv_index:
                            uv_index[key] = len(uvs)
                            uvs.append(list(key))
                        poly.append([pi, ni, uv_index[key]])
                    new_polys[i] = poly
            mesh.uvs, mesh.polys = uvs, new_polys

        # cube faces: screens get their artwork on the face toward the crew (south), else solid
        for (bone, cube), (mat, chart) in zip(self._cubes, cube_mats):
            uv = {}
            for face in ("north", "south", "east", "west", "up", "down"):
                if mat == "screen" and face == "south":
                    uv[face] = {"uv": [chart.x, chart.y], "uv_size": [chart.w, chart.h]}
                else:
                    cell = chart if mat != "screen" else self.solid_chart("panel")
                    uv[face] = {"uv": [cell.x + 1, cell.y + 1], "uv_size": [2, 2]}
            cube["uv"] = uv
