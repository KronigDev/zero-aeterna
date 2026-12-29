"""Building kit: masonry walls with real openings, tiled roofs, timber, pottery and plants on a trim sheet.

1 unit is 1 game unit, +Z is up, -Y is the front. Everything is collected in one Builder and becomes one mesh.
"""
import math
import random

import bpy
from mathutils import Vector

from hellenic_sheet import CLAY_PATCHES, LEAF_PATCHES, PANELS, PIXELS, SIZE, STRIPS

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
CLAY, LEAF, PLANK, PANEL = (SIZE / CLAY_PATCHES / PIXELS, SIZE / LEAF_PATCHES / PIXELS, 0.32, 512 / PIXELS)
PLAIN = 0       # occlusion chart shared by foliage; filled with one constant value instead of being baked


class Builder:
    def __init__(self, seed=1):
        self.verts, self.faces, self.uvs, self.smooth = [], [], [], []
        self.ao, self.charts, self.plane = [], 0, None
        self.props = {}
        self.rng = random.Random(seed)

    # --- basics -------------------------------------------------------------------------------------------------
    def uv(self, strip, u, v):
        """u in units, v in units above the lower edge of the strip."""
        top, h = STRIPS[strip]
        y = top + h - min(max(v * PIXELS, 4), h - 4)
        return (u * PIXELS / SIZE, 1 - y / SIZE)

    @staticmethod
    def panel_uv(name, a, b):
        return PANELS.index(name) * PANEL + 0.03 + (PANEL - 0.06) * a, 0.03 + (PANEL - 0.06) * b

    def face(self, strip, points, uvs, chart=None):
        start = len(self.verts)
        points = [Vector(p) for p in points]
        self.verts += points
        self.faces.append(tuple(range(start, start + len(points))))
        self.uvs += [self.uv(strip, *c) for c in uvs]
        self.smooth.append(False)
        if chart == PLAIN:
            self.ao.append((PLAIN, [(0, 0), (0.5, 0), (0.5, 0.5), (0, 0.5)][:len(points)]))
        elif self.plane:
            self.ao.append((self.plane[0], self._project(points)))
        else:
            right = (points[1] - points[0]).normalized()
            up = right.cross(points[2] - points[0]).cross(right).normalized()
            self.ao.append((self.new_chart(), [((q - points[0]).dot(right), (q - points[0]).dot(up)) for q in points]))

    def panel(self, name, points):
        self.face("panel", points, [self.panel_uv(name, *c) for c in ((0, 0), (1, 0), (1, 1), (0, 1))])

    def grid(self, strip, rows, uvs):
        """Smooth surface through a grid of points, seen from the side where columns run right and rows run up."""
        start, n = len(self.verts), len(rows[0])
        self.verts += [Vector(p) for row in rows for p in row]
        chart = self.plane[0] if self.plane else self.new_chart()
        width = max(math.dist(rows[r][c], rows[r][c + 1]) for r in range(len(rows)) for c in range(n - 1))
        run = [0.0]
        for r in range(1, len(rows)):
            run.append(run[-1] + max(math.dist(a, b) for a, b in zip(rows[r - 1], rows[r])))
        for r in range(len(rows) - 1):
            for c in range(n - 1):
                corners = ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
                self.faces.append(tuple(start + i * n + j for i, j in corners))
                self.uvs += [self.uv(strip, *uvs[i][j]) for i, j in corners]
                self.smooth.append(True)
                self.ao.append((chart, self._project([Vector(rows[i][j]) for i, j in corners]) if self.plane else
                                [(j * width, run[i]) for i, j in corners]))

    # Ambient occlusion layout: flat areas such as walls and roof planes share one chart, other faces get their own.
    def new_chart(self):
        self.charts += 1
        return self.charts

    def _project(self, points):
        _, origin, right, up = self.plane
        return [((p - origin).dot(right), (p - origin).dot(up)) for p in points]

    def pack_ao(self, pixels=1024, gap=2.5):
        """Shelf-pack all charts into the unit square at the largest common scale."""
        bounds = {}
        for chart, coords in self.ao:
            b = bounds.setdefault(chart, [math.inf, math.inf, -math.inf, -math.inf])
            for x, y in coords:
                b[:] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)
        order = sorted(bounds, key=lambda c: bounds[c][1] - bounds[c][3])

        def place(scale):
            x = y = shelf = 0
            spots = {}
            for c in order:
                x0, y0, x1, y1 = bounds[c]
                w, h = max(1.5, (x1 - x0) * scale) + gap, max(1.5, (y1 - y0) * scale) + gap
                if x + w > pixels:
                    x, y, shelf = 0, y + shelf, 0
                if w > pixels or y + h > pixels:
                    return None
                spots[c] = (x + gap / 2, y + gap / 2)
                x, shelf = x + w, max(shelf, h)
            return spots
        low, high = 0.0, 200.0
        for _ in range(30):
            middle = (low + high) / 2
            low, high = (middle, high) if place(middle) else (low, middle)
        spots = place(low)
        if spots is None:
            raise ValueError("too many separate parts for the ambient occlusion texture")
        self.plain_area = [v / pixels for v in (*spots[PLAIN], spots[PLAIN][0] + 0.5 * low, spots[PLAIN][1] + 0.5 * low)] if PLAIN in spots else None
        return [((spots[c][0] + (x - bounds[c][0]) * low) / pixels, (spots[c][1] + (y - bounds[c][1]) * low) / pixels)
                for c, coords in self.ao for x, y in coords]

    def box(self, strip, centre, a, b, c, ends=True):
        """Box from half axes; the texture runs along a."""
        if a.cross(b).dot(c) < 0:
            c = -c
        u0, tall = self.rng.uniform(0, 20), STRIPS[strip][1] / PIXELS
        widest = 2 * max(b.length, c.length)
        if strip == "wood":
            v0, room = (self.rng.randrange(6) * PLANK + 0.02, PLANK - 0.04) if widest <= PLANK + 0.02 else (0.0, tall)
        elif strip == "stone":      # stay inside one block of the texture, away from its joints
            row, spare = self.rng.randrange(2), max(0.0, 2.30 - 2 * max(a.length, b.length, c.length))
            u0 = self.rng.randrange(8) * 2.56 + (0 if row else -1.28) + 0.13 + self.rng.uniform(0, spare) + max(a.length, b.length, c.length)
            v0, room = (1 - row) * 0.96 + 0.10, 0.76
        else:
            v0, room = self.rng.uniform(0.04, max(0.05, tall - widest - 0.04)), tall - 0.08

        def side(p, q, r, along_q):
            for sign in (1, -1):
                pts = [(-1, -1), (1, -1), (1, 1), (-1, 1)] if sign > 0 else [(-1, 1), (1, 1), (1, -1), (-1, -1)]
                w = 2 * (p.length if along_q else q.length)
                scale = min(1.0, room / w)
                coords = [((u0 + j * q.length, v0 + (i + 1) / 2 * w * scale) if along_q else
                           (u0 + i * p.length, v0 + (j + 1) / 2 * w * scale)) for i, j in pts]
                self.face(strip, [centre + p * i + q * j + r * sign for i, j in pts], coords)
        side(a, b, c, False)
        side(c, a, b, True)
        if ends:
            side(b, c, a, False)

    def lathe(self, strip, base, profile, segments=10, panel=None):
        patch = self.rng.randrange(CLAY_PATCHES) * CLAY
        lengths = [0.0]
        for a, b in zip(profile, profile[1:]):
            lengths.append(lengths[-1] + math.dist(a, b))
        rows, uvs = [], []
        for (r, z), run in zip(profile, lengths):
            angles = [2 * math.pi * i / segments for i in range(segments + 1)]
            rows.append([base + Vector((r * math.cos(a), r * math.sin(a), z)) for a in angles])
            if panel:
                uvs.append([self.panel_uv(panel, i / segments, run / lengths[-1]) for i in range(segments + 1)])
            elif strip == "clay":
                uvs.append([(patch + 0.04 + (CLAY - 0.08) * (i % 2), 0.1 + run) for i in range(segments + 1)])      # mirrored, so without stretching
            else:
                around = 2 * math.pi * max(p[0] for p in profile)
                uvs.append([(patch + around * i / segments, 0.05 + run) for i in range(segments + 1)])
        self.grid("panel" if panel else strip, rows, uvs)

    # --- walls --------------------------------------------------------------------------------------------------
    def wall(self, origin, along, length, z0, z1, openings=(), depth=0.36):
        normal, u0 = along.cross(Z), self.rng.uniform(0, 20)

        def at(s, z, d=0.0):
            return origin + along * s + Z * z + normal * d
        cuts_s = sorted({0.0, length} | {v for o in openings for v in (o["s"], o["s"] + o["w"])})
        cuts_z = sorted({z0, z1} | {v for o in openings for v in (o["z"], o["z"] + o["h"])})
        self.plane = (self.new_chart(), origin, along, Z)
        for sa, sb in zip(cuts_s, cuts_s[1:]):
            for za, zb in zip(cuts_z, cuts_z[1:]):
                if any(o["s"] <= sa and sb <= o["s"] + o["w"] and o["z"] <= za and zb <= o["z"] + o["h"] for o in openings):
                    continue
                self.face("wall", [at(sa, za), at(sb, za), at(sb, zb), at(sa, zb)],
                          [(u0 + sa, za - z0), (u0 + sb, za - z0), (u0 + sb, zb - z0), (u0 + sa, zb - z0)])
        self.plane = None
        for o in openings:
            self._opening(o, at, along, normal, depth, u0)

    def _opening(self, o, at, along, normal, depth, u0):
        a, b, lo, hi = o["s"], o["s"] + o["w"], o["z"], o["z"] + o["h"]
        middle, height, t = (a + b) / 2, hi - lo, 0.07
        for p, q in (((a, lo), (a, hi)), ((a, hi), (b, hi)), ((b, hi), (b, lo)), ((b, lo), (a, lo))):
            run = math.dist(p, q)
            self.face("wall", [at(*q), at(*q, -depth), at(*p, -depth), at(*p)], [(u0 + run, 3), (u0 + run, 3 + depth), (u0, 3 + depth), (u0, 3)])
        for s in (a - 0.04, b + 0.04):
            self.box("wood", at(s, (lo + hi) / 2, 0.03), Z * (height / 2 + t), along * t, normal * 0.08)
        self.box("wood", at(middle, hi + 0.09, 0.07), along * ((b - a) / 2 + 0.26), Z * 0.09, normal * 0.13)
        if o.get("door"):
            self.panel("door", [at(a, lo, -depth), at(b, lo, -depth), at(b, hi, -depth), at(a, hi, -depth)])
            for k, (reach, deep) in enumerate(((0.36, 0.62), (0.20, 0.36))):
                self.box("stone", at(middle, lo - 0.24 + 0.17 * k, deep / 2), along * ((b - a) / 2 + reach), normal * deep, Z * 0.085)
            return
        self.face("dark", [at(a, lo, -depth), at(b, lo, -depth), at(b, hi, -depth), at(a, hi, -depth)], [(0, 0.1), (1, 0.1), (1, 0.25), (0, 0.25)])
        for k in (1, 2):
            self.box("wood", at(a + (b - a) * k / 3, (lo + hi) / 2, -0.14), Z * height / 2, along * 0.028, normal * 0.028, ends=False)
        for k in (0.33, 0.66):
            self.box("wood", at(middle, lo + height * k, -0.14), along * (b - a) / 2, Z * 0.028, normal * 0.024, ends=False)
        self.box("stone", at(middle, lo - 0.07, 0.11), along * ((b - a) / 2 + 0.16), normal * 0.19, Z * 0.07)
        if o.get("shutters", True):
            for s, sign in ((a - 0.04, -1), (b + 0.04, 1)):
                swing = math.radians(self.rng.uniform(8, 42))
                leaf = along * sign * math.cos(swing) + normal * math.sin(swing)
                out, half = leaf.cross(Z) * (1 if leaf.cross(Z).dot(normal) > 0 else -1), o["w"] * 0.25
                centre = at(s, (lo + hi) / 2, 0.13) + leaf * half
                self.box("wood", centre, Z * height * 0.49, leaf * half, out * 0.025)
                for k in (-0.32, 0.32):
                    self.box("wood", centre + Z * height * k + out * 0.045, leaf * half * 0.92, Z * 0.045, out * 0.022)
        if o.get("flowers"):
            self.box("wood", at(middle, lo + 0.05, 0.32), along * ((b - a) / 2 + 0.12), normal * 0.13, Z * 0.11)
            for k in range(3):
                self.bush(at(a + (b - a) * (k + 0.5) / 3, lo + 0.24, 0.34), 0.21, 26, blossom=0.45, flat=0.8)

    def volume(self, x0, x1, y0, y1, top, openings=None, socle=1.1, sides="SENW", quoins=""):
        """Masonry block on a rougher socle that continues below ground for sloped terrain."""
        frames = {"S": (Vector((x0, y0, 0)), X, x1 - x0), "E": (Vector((x1, y0, 0)), Y, y1 - y0),
                  "N": (Vector((x1, y1, 0)), -X, x1 - x0), "W": (Vector((x0, y1, 0)), -Y, y1 - y0)}
        for side in sides:
            origin, along, length = frames[side]
            holes, normal, out = (openings or {}).get(side, []), along.cross(Z), 0.12
            if any(o["z"] < socle for o in holes):
                raise ValueError("openings must start above the socle")
            self.wall(origin, along, length, socle, top, holes)
            start, u0, zb = origin - along * out + normal * out, self.rng.uniform(0, 20), socle
            self.plane = (self.new_chart(), start, along, Z)
            while zb > -5:
                za = max(-5.0, zb - 2.5)
                self.face("socle", [start + Z * za, start + along * (length + 2 * out) + Z * za,
                                    start + along * (length + 2 * out) + Z * zb, start + Z * zb],
                          [(u0, 2.53 - zb + za), (u0 + length, 2.53 - zb + za), (u0 + length, 2.53), (u0, 2.53)])
                zb = za
            self.plane = None
            s, doors = -out, [(o["s"] - 0.4, o["s"] + o["w"] + 0.4) for o in holes if o.get("door")]
            while s < length + out - 0.05:      # uneven capping stones
                w = min(self.rng.uniform(0.38, 0.95), length + out - s)
                if not any(a < s + w and s < b for a, b in doors):
                    h, d = self.rng.uniform(0.07, 0.12), self.rng.uniform(0.09, 0.17)
                    self.box("socle", origin + along * (s + w / 2) + normal * d / 2 + Z * (socle + h * 0.4), along * (w / 2 - 0.012), normal * (d / 2 + 0.05), Z * h)
                s += w
        corners = {"SW": (x0, y0, 1, 1), "SE": (x1, y0, -1, 1), "NE": (x1, y1, -1, -1), "NW": (x0, y1, 1, -1)}
        for name in quoins.split():
            x, y, dx, dy = corners[name]
            z, k = socle + 0.16, 0
            while z < top - 0.35:
                h = self.rng.uniform(0.27, 0.40)
                long, short, out = self.rng.uniform(0.32, 0.44), self.rng.uniform(0.17, 0.24), self.rng.uniform(0.03, 0.07)
                lx, ly = (long, short) if k % 2 else (short, long)
                self.box("stone", Vector((x + dx * (lx - out), y + dy * (ly - out), z + h / 2)), X * lx, Y * ly, Z * (h / 2 - 0.012))
                z, k = z + h, k + 1

    # --- roofs --------------------------------------------------------------------------------------------------
    def cover_tile(self, start, across, run, up, r0, r1, cap=False, segments=3):
        patch = self.rng.randrange(CLAY_PATCHES) * CLAY
        arc = [math.pi * (1 - i / segments) for i in range(segments + 1)]
        ring0 = [start + across * math.cos(t) * r0 + up * math.sin(t) * r0 for t in arc]
        ring1 = [start + run + across * math.cos(t) * r1 + up * math.sin(t) * r1 - up * 0.04 for t in arc]
        us, v0 = [patch + 0.05 + (CLAY - 0.1) * i / segments for i in range(segments + 1)], self.rng.uniform(0.05, 1.3)
        self.grid("clay", [ring0, ring1], [[(u, v0) for u in us], [(u, v0 + run.length) for u in us]])
        if cap:
            self.face("clay", ring0[::-1], [(patch + 0.32 - math.cos(t) * r0, 1.4 + math.sin(t) * r0) for t in arc][::-1])

    def slope(self, corner, across, up_slope, length, run, row=0.74, pitch=0.46):
        """Tiled roof plane; corner is the left end of the eave seen from outside."""
        normal, rng = across.cross(up_slope), self.rng
        self.box("wood", corner + across * length / 2 + up_slope * run / 2 - normal * 0.07, across * length / 2, up_slope * run / 2, normal * 0.06)
        rows, columns = max(1, round(run / row)), max(1, round(length / pitch))
        row, pitch = run / rows, length / columns
        self.plane = (self.new_chart(), corner, across, up_slope)
        for r in range(rows):
            for c in range(columns + 1):
                slip = up_slope * (-rng.uniform(0.10, 0.22) if r and rng.random() < 0.03 else rng.uniform(-0.025, 0.025))
                if c < columns and not (r and rng.random() < 0.006):
                    patch, v0, lift = rng.randrange(CLAY_PATCHES) * CLAY + 0.06, rng.uniform(0.05, 1.5), rng.uniform(0.05, 0.10)
                    p = corner + across * c * pitch + up_slope * r * row + slip
                    q, top, tip = p + across * pitch, up_slope * row + normal * 0.012, normal * rng.uniform(-0.015, 0.015)
                    self.face("clay", [p + normal * lift, q + normal * lift + tip, q + top, p + top],
                              [(patch, v0), (patch + pitch, v0), (patch + pitch, v0 + row), (patch, v0 + row)])
                    self.face("clay", [p, q, q + normal * lift + tip, p + normal * lift], [(patch, v0), (patch + pitch, v0), (patch + pitch, v0 + 0.1), (patch, v0 + 0.1)])
                skew = across * rng.uniform(-0.03, 0.03)
                self.cover_tile(corner + across * c * pitch + skew + up_slope * (r * row - 0.04) + slip + normal * rng.uniform(0.04, 0.065),
                                across, up_slope * (row + 0.07) - skew * 1.5, normal, 0.125, 0.10, cap=r == 0)
        self.plane = None

    def gable_roof(self, x0, x1, y0, y1, eave, rise, axis="y", over_eave=0.5, over_gable=0.45, rafters=True, gables=True):
        u, v = (Y, -X) if axis == "y" else (X, Y)
        centre = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
        half_u, half_v = ((y1 - y0) / 2, (x1 - x0) / 2) if axis == "y" else ((x1 - x0) / 2, (y1 - y0) / 2)
        length, drop = 2 * (half_u + over_gable), over_eave * rise / half_v
        for side in (1, -1):
            across = -u * side
            up_slope = (-v * side * half_v + Z * rise).normalized()
            normal, run = across.cross(up_slope), math.hypot(half_v + over_eave, rise + drop)
            corner = centre - across * length / 2 + v * side * (half_v + over_eave) + Z * (eave - drop) + normal * 0.13
            self.slope(corner, across, up_slope, length, run)
            if gables:
                for end in (0.05, length - 0.05):
                    self.box("wood", corner + across * end + up_slope * run / 2 - normal * 0.17, up_slope * run / 2, normal * 0.15, across * 0.06)
            count = int(length / 0.72) if rafters else 0
            for i in range(count):
                self.box("wood", corner + across * (i + 0.5) * length / count + up_slope * 0.33 - normal * 0.21, up_slope * 0.33, across * 0.06, normal * 0.07)
        ridge, n = centre + Z * (eave + rise + 0.17), round(length / 0.62)
        for i in range(n):
            self.cover_tile(ridge + u * (-length / 2 + i * length / n - 0.03) + v * self.rng.uniform(-0.02, 0.02), -v, u * (length / n + 0.07), Z, 0.20, 0.17, cap=True, segments=4)
        if gables:
            for end in (1, -1):
                base, u0 = centre + u * end * half_u, self.rng.uniform(0, 20)
                self.face("wall", [base - v * end * half_v + Z * eave, base + v * end * half_v + Z * eave, base + Z * (eave + rise)],
                          [(u0, 4.0), (u0 + 2 * half_v, 4.0), (u0 + half_v, 4.0 + rise)])
                self.box("wood", base + u * end * 0.06 + Z * (eave + 0.02), v * (half_v + 0.05), Z * 0.12, u * 0.10)
                n = int(2 * half_v / 0.26)
                for i in range(n):
                    self.box("stone", base + u * end * 0.06 + v * (-half_v + (i + 0.5) * 2 * half_v / n) + Z * (eave - 0.17), u * 0.09, v * 0.07, Z * 0.065)
                self.acroterion(centre + u * end * length / 2 + Z * (eave + rise + 0.24), u * end)

    def acroterion(self, base, normal, size=0.62):
        """Palmette on the gable peak."""
        across, patch = Z.cross(normal), self.rng.randrange(CLAY_PATCHES) * CLAY
        for i in range(7):
            angle, reach = math.radians(-78 + 26 * i), size * (1.0 - 0.055 * abs(i - 3) ** 1.5)
            d, e = across * math.sin(angle) + Z * math.cos(angle), across * math.cos(angle) - Z * math.sin(angle)
            for sign in (1, -1):
                points = [base, base + d * reach * 0.7 + e * 0.085 * sign + normal * 0.05 * sign, base + d * reach + normal * 0.03 * sign, base + d * reach * 0.7 - e * 0.085 * sign + normal * 0.05 * sign]
                self.face("clay", points, [(patch + 0.3, 0.4), (patch + 0.4, 0.8), (patch + 0.3, 1.0), (patch + 0.2, 0.8)])

    # --- plants -------------------------------------------------------------------------------------------------
    def leaf(self, base, direction, facing, size, kind):
        side = direction.cross(facing).normalized() * size * 0.36
        fold = facing.normalized() * size * 0.10
        u = kind * LEAF
        self.face("leaf", [base, base + direction * size * 0.45 + side + fold, base + direction * size, base + direction * size * 0.45 - side + fold],
                  [(u + LEAF / 2, 0.03), (u + LEAF - 0.02, 0.28), (u + LEAF / 2, 0.61), (u + 0.02, 0.28)], chart=PLAIN)

    def _kind(self, blossom):
        return self.rng.randrange(40, 56) if self.rng.random() < blossom else self.rng.randrange(40)

    def _random_direction(self):
        z, a = self.rng.uniform(-1, 1), self.rng.uniform(0, 2 * math.pi)
        return Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))

    def bush(self, centre, radius, count, blossom=0.2, flat=1.0, size=None):
        for _ in range(count):
            out = self._random_direction()
            out.z = abs(out.z) if self.rng.random() < 0.7 else out.z
            spot = centre + Vector((out.x, out.y, out.z * flat)) * radius * self.rng.uniform(0.55, 1.0)
            drift = (self._random_direction() + out * 0.6 - Z * 0.2).normalized()
            self.leaf(spot, (drift - out * drift.dot(out) * 0.6).normalized(), out + Z * 0.4, (size or radius * 0.75) * self.rng.uniform(0.7, 1.2), self._kind(blossom))

    def climber(self, origin, along, height, stems=4, spread=1.2, blossom=0.2, leaves=4):
        """Plant growing up a wall from origin."""
        normal = along.cross(Z)
        for _ in range(stems):
            s, z, lean = self.rng.uniform(-0.2, 0.2), 0.0, self.rng.uniform(-1, 1) * spread / height
            top = height * self.rng.uniform(0.6, 1.0)
            while z < top:
                a = origin + along * s + Z * z + normal * 0.05
                s, z = s + (lean + self.rng.uniform(-0.5, 0.5)) * 0.32, z + 0.32
                b = origin + along * s + Z * z + normal * 0.05
                if z < top * 0.6:
                    self.box("wood", (a + b) / 2, (b - a) / 2, along * 0.025, normal * 0.025, ends=False)
                for _ in range(leaves):
                    spot = b + along * self.rng.uniform(-0.34, 0.34) + Z * self.rng.uniform(-0.25, 0.25) + normal * self.rng.uniform(0.02, 0.14)
                    down = (along * self.rng.uniform(-0.9, 0.9) - Z * self.rng.uniform(0.2, 1.0) + normal * 0.25).normalized()
                    self.leaf(spot, down, normal + Z * 0.5 + along * self.rng.uniform(-0.4, 0.4), self.rng.uniform(0.20, 0.32), self._kind(blossom))

    # --- household ----------------------------------------------------------------------------------------------
    def vase(self, x, y, z=0.0, size=1.0, paint=None):
        profile = [(0.14, 0), (0.17, 0.05), (0.13, 0.12), (0.30, 0.42), (0.42, 0.80), (0.38, 1.08), (0.17, 1.28), (0.14, 1.46), (0.22, 1.54), (0.13, 1.50)]
        self.lathe("clay", Vector((x, y, z)), [(r * size, h * size) for r, h in profile], 10, panel=paint)
        turn = self.rng.uniform(0, math.pi)
        side = X * math.cos(turn) + Y * math.sin(turn)
        for sign in (1, -1):
            a, b, c = (Vector((x, y, z)) + side * sign * r * size + Z * h * size for r, h in ((0.14, 1.42), (0.38, 1.38), (0.36, 1.06)))
            for p, q in ((a, b), (b, c)):
                self.box("clay", (p + q) / 2, (q - p) / 2, side.cross(Z) * 0.035 * size, (q - p).normalized().cross(side.cross(Z)) * 0.03 * size, ends=False)

    def pot(self, x, y, z=0.0, size=1.0, blossom=0.35, count=46):
        self.lathe("clay", Vector((x, y, z)), [(r * size, h * size) for r, h in ((0.20, 0), (0.30, 0.42), (0.36, 0.44), (0.36, 0.54), (0.28, 0.50))], 8)
        self.bush(Vector((x, y, z + 0.80 * size)), 0.42 * size, count, blossom)

    def shield(self, centre, normal, radius=0.55, emblem="shield_sun"):
        across, angles = Z.cross(normal), [2 * math.pi * i / 16 for i in range(17)]
        rings = [(1.0, 0.0), (0.97, 0.07), (0.80, 0.08), (0.45, 0.17), (0.0, 0.20)]
        self.grid("panel", [[centre + (across * math.cos(a) + Z * math.sin(a)) * radius * r + normal * d for a in angles] for r, d in rings],
                  [[self.panel_uv(emblem, 0.5 + 0.5 * r * math.cos(a), 0.5 + 0.5 * r * math.sin(a)) for a in angles] for r, d in rings])

    def cloth(self, origin, along, width, drop, panel=None, folds=7):
        """Hanging textile, visible from both sides."""
        normal = along.cross(Z)
        rows = [[origin + along * width * i / folds - Z * drop * t + normal * (0.05 * math.sin(i * 2.1) * t + 0.02) for i in range(folds + 1)] for t in (1.0, 0.5, 0.0)]
        uvs = [[self.panel_uv(panel, i / folds, t) if panel else (width * i / folds, 0.02 + 0.76 * t) for i in range(folds + 1)] for t in (0.0, 0.5, 1.0)]
        self.grid("panel" if panel else "player", rows, uvs)
        self.grid("panel" if panel else "player", [[p - normal * 0.03 for p in row[::-1]] for row in rows], [row[::-1] for row in uvs])

    def awning(self, origin, along, width, depth, drop, folds=10):
        normal, rows = along.cross(Z), []
        for t in (1.0, 0.75, 0.5, 0.25, 0.0):
            sag = -0.24 * math.sin(math.pi * t)
            rows.append([origin + along * width * i / folds + normal * depth * t + Z * (-drop * t + (sag - 0.05 * (i % 2)) * (1 if 0 < t < 1 else 0.4)) for i in range(folds + 1)])
        uvs = [[(width * i / folds, 0.18 + 0.6 * r / 4) for i in range(folds + 1)] for r in range(5)]
        self.grid("player", rows, uvs)
        self.grid("player", [[p - Z * 0.02 for p in row[::-1]] for row in rows], [row[::-1] for row in uvs])
        self.cloth(rows[0][0] + Z * 0.02, along, width, 0.34, folds=folds)
        for s in (0.06, width - 0.06):
            tip = origin + along * s + normal * depth - Z * (drop + 0.05)
            foot = Vector((tip.x, tip.y, 0)) + along * self.rng.uniform(-0.05, 0.05)
            self.box("wood", (tip + foot) / 2, (tip - foot) / 2, along * 0.055, normal * 0.055)

    def band(self, strip, origin, along, length, z, height, out=0.03):
        normal, h = along.cross(Z), STRIPS[strip][1] / PIXELS
        p, u0 = origin + normal * out + Z * z, self.rng.uniform(0, 20)
        self.face(strip, [p, p + along * length, p + along * length + Z * height, p + Z * height], [(u0, 0), (u0 + length, 0), (u0 + length, h), (u0, h)])

    def firewood(self, origin, along, width, rows=5):
        normal = along.cross(Z)
        for r in range(rows):
            n = int(width / 0.21) - r % 2
            for i in range(n):
                size = self.rng.uniform(0.075, 0.105)
                centre = origin + along * (0.11 + 0.105 * (r % 2) + i * 0.21) + normal * (0.30 + self.rng.uniform(-0.05, 0.05)) + Z * (0.10 + r * 0.185)
                turn = self.rng.uniform(-0.5, 0.5)
                self.box("wood", centre, normal * 0.3, (along * math.cos(turn) + Z * math.sin(turn)) * size, (Z * math.cos(turn) - along * math.sin(turn)) * size)

    def ladder(self, foot, top, along, width=0.5):
        rail = top - foot
        for s in (-1, 1):
            self.box("wood", (foot + top) / 2 + along * s * width / 2, rail / 2, along * 0.035, rail.normalized().cross(along) * 0.045)
        n = int(rail.length / 0.42)
        for i in range(1, n):
            self.box("wood", foot + rail * i / n, along * width / 2, rail.normalized() * 0.03, rail.normalized().cross(along) * 0.03, ends=False)

    def well(self, x, y, z=0.0):
        self.lathe("socle", Vector((x, y, z)), [(0.68, 0), (0.64, 0.70), (0.72, 0.72), (0.72, 0.84), (0.46, 0.84), (0.46, 0.1)], 12)
        self.lathe("dark", Vector((x, y, z)), [(0.47, 0.35), (0.0, 0.35)], 12)
        for s in (-1, 1):
            self.box("wood", Vector((x + s * 0.62, y, z + 1.15)), Z * 1.1, X * 0.06, Y * 0.06)
        self.box("wood", Vector((x, y, z + 1.75)), X * 0.75, Y * 0.06, Z * 0.06)
        self.box("wood", Vector((x + 0.1, y, z + 1.35)), Z * 0.38, X * 0.012, Y * 0.012, ends=False)
        self.lathe("wood", Vector((x + 0.1, y, z + 0.80)), [(0.11, 0), (0.15, 0.24), (0.12, 0.22), (0.0, 0.10)], 8)

    # --- result -------------------------------------------------------------------------------------------------
    def to_objects(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.uv_layers.new(name="material").data.foreach_set("uv", [c for uv in self.uvs for c in uv])
        mesh.uv_layers.new(name="ao").data.foreach_set("uv", [c for uv in self.pack_ao() for c in uv])
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        if mesh.validate(verbose=False):
            raise ValueError("invalid geometry in " + name)
        objects = [bpy.data.objects.new(name, mesh)]
        if self.plain_area:
            objects[0]["ao_plain"] = self.plain_area
        for prop, location in self.props.items():
            empty = bpy.data.objects.new("prop-" + prop, None)
            empty.location = location
            objects.append(empty)
        for o in objects:
            bpy.context.scene.collection.objects.link(o)
        return objects
