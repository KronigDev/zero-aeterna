"""Building kit: walls with openings, roofs of tiles, straw and boards, columns, stairs, battlements, cloth.

Lengths are units of the game (2.2 of them are a metre), z points up and the front looks towards -y. A `Work` is a `Part` of
the figures whose surfaces are the layers of `surfaces.py`: one repeat of a layer covers 12 units, so masonry has the same
size everywhere. Everything that takes `strip` wants the name of a layer, of a frieze band, or one of the old names in ALIAS.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [os.path.join(HERE, "..", "figures"), os.path.join(HERE, "..", "modelkit")]
from mesh import PIXELS as OLD_PIXELS, Part, SLOT, STRIPS as OLD  # noqa: E402
from rig import frame, place, turn, unit, vec  # noqa: E402

UNITS = 12.0
LAYERS = ["plaster", "plaster_worn", "ashlar", "ashlar_fine", "rubble", "polygonal", "drywall", "mudbrick", "brick", "glazed", "daub", "marble", "stone",
          "wood", "planks", "bark", "shingles", "wicker", "clay", "tiles", "thatch", "reed", "earth", "turf",
          "paving", "cobble", "gravel", "mosaic", "bronze", "iron", "linen", "carpet", "leather", "rope", "grain", "soil", "water", "snow", "leaf",
          "rock", "rock_layer", "rock_lime", "rock_sharp", "ore", "frieze_a", "frieze_b", "frieze_c", "doors", "windows", "murals", "coffers", "fruit", "dark", "fur", "skin", "ceramic",
          "embers", "moss", "relief", "bamboo", "tiles_round", "logs", "timbered", "scales",
          "bark_pine", "bark_birch", "bark_smooth", "bark_palm", "bark_date", "bark_oak", "bark_dead", "ice"]
NUMBER = {n: i for i, n in enumerate(LAYERS)}
FRIEZES = {"frieze_a": ["meander", "waves", "palmettes", "egg_dart", "dentils", "triglyphs", "battle", "rosettes"],
           "frieze_b": ["glyphs", "winged_suns", "lotus", "beasts_walking", "diamonds", "zigzag", "triangles", "chevrons"],
           "frieze_c": ["leiwen", "clouds", "rail", "knots", "scrolls", "elephants", "horses", "laurel"]}
BAND = {b: (NUMBER[layer], i) for layer, names in FRIEZES.items() for i, b in enumerate(names)}
ALIAS = {"wool": "linen", "quilt": "linen", "mail": "iron", "lamellar": "scales", "hair": "fur", "hide": "leather", "feather": "linen", "skin": "skin",
         "border_stripes": "zigzag", "border_dots": "diamonds", "border_greek_key_fine": "meander", "check": "carpet", "tartan": "carpet", "stripe": "linen", "squares": "carpet", "persian": "carpet", "wave_cloth": "linen"}
LONG = {"wood", "bark", "rope", "leaf", "bamboo", "bark_pine", "bark_birch", "bark_smooth", "bark_palm", "bark_date", "bark_oak", "bark_dead"}              # fibres run along u
UPRIGHT = {"planks"}                                 # fibres run along v
SHARE = 1000                                         # mark of places whose v is a share of the surface instead of a length
X, Y, Z = vec(1, 0, 0), vec(0, 1, 0), vec(0, 0, 1)
EYE = np.eye(3)
PITCH, COURSE = 12 / 18, 1.0                         # one tile, as in the layer `tiles`


def shade_of(tint, by):
    return tuple(min(max(v * by, 0.0), 1.0) for v in tint)


def blend(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


class Work(Part):
    def __init__(self, detail=0, seed=1):
        super().__init__(detail)
        self.rng = np.random.default_rng(seed)
        self.part, self.emblem, self.sway = 0, 0, None
        self.sways = []

    # Corners and their places on the layers -----------------------------------------------------------------------------

    def chance(self, a=0.0, b=1.0):
        return float(self.rng.uniform(a, b))

    def corner(self, p, uv, bind=None, tint=None, cell=0):
        self.points.append(np.asarray(p, float))
        if len(uv) == 2:                             # a picture of the people sheet
            uv, cell = (*uv, 255), 128 + self.emblem
        else:
            if uv[2] >= SHARE:
                uv = (uv[0], uv[1] * .3 / UNITS, uv[2] - SHARE)
            cell = self.part
        self.uvs.append(uv)
        self.tints.append(tint if tint is not None else self.tint)
        self.slots.append(SLOT[self.slot])
        self.bones.append(self.sway(p) if self.sway else (0, 0, 0, 0))
        self.weights.append((1.0, 0.0, 0.0, 0.0))
        self.cells.append(cell)
        self.smooth.append(self.group)
        return len(self.points) - 1

    @staticmethod
    def strip(name, u, v):
        """For shapes that know only a share of the width: u in units, v from 0 to 1."""
        name = name if name in NUMBER or name in BAND else ALIAS.get(name, name)
        if name.startswith("border_"):
            name = ALIAS.get(name, name[7:])
        if name in BAND:
            layer, row = BAND[name]
            return (u / UNITS, (row * 128 + 2 + 124 * min(max(v, 0.0), 1.0)) / 1024, layer)
        return (u / UNITS, v, NUMBER[name] + SHARE)

    @staticmethod
    def spot(name, u, v):
        """u to the right and v downwards, both in units. Bands of friezes take v as a share."""
        if name in BAND:
            layer, row = BAND[name]
            return (u / UNITS, (row * 128 + 2 + 124 * min(max(v, 0.0), 1.0)) / 1024, layer)
        return (u / UNITS, v / UNITS, NUMBER[name if name in NUMBER else ALIAS.get(name, name)])

    def rows(self, rows, uvs, binds=None, tints=None, closed=False, flip=False, cell=0):
        if len(uvs[0][0]) == 3 and uvs[0][0][2] >= SHARE:        # find out how long the surface really is
            p = np.asarray(rows, float)
            v = np.array([[c[1] for c in row] for row in uvs])
            top = bottom = 0.0
            for axis in (0, 1):
                step = np.abs(np.diff(v, axis=axis))
                far = np.linalg.norm(np.diff(p, axis=axis), axis=2)
                top += float((step * far).sum())
                bottom += float((step * step).sum())
            k = top / bottom / UNITS if bottom > 1e-9 else .02
            uvs = [[(c[0], c[1] * k, c[2] - SHARE) for c in row] for row in uvs]
        return super().rows(rows, uvs, binds, tints, closed, flip, cell)

    def cap(self, outline, strip, binds, up, tint=None, bulge=0.0):
        points = [np.asarray(p, float) for p in outline]
        if not up:
            points = points[::-1]
        middle = sum(points) / len(points)
        n = np.zeros(3)
        for a, b in zip(points, points[1:] + points[:1]):
            n = n + np.cross(a - middle, b - middle)
        if np.linalg.norm(n) < 1e-9:
            return
        n = unit(n)
        x = unit(np.cross(Z if abs(n[2]) < .9 else Y, n))
        y = np.cross(n, x)
        name = strip if strip in NUMBER or strip in BAND else ALIAS.get(strip, strip)
        at = lambda p: self.spot(name if name in NUMBER else "stone", float((p - middle) @ x), -float((p - middle) @ y))
        if bulge:
            centre = self.corner(middle + n * bulge, at(middle), None, tint)
            ids = [self.corner(p, at(p), None, tint) for p in points]
            for a, b in zip(ids, ids[1:] + ids[:1]):
                self.face(centre, a, b)
        else:
            self.face(*[self.corner(p, at(p), None, tint) for p in points])
        self.group += 1

    # Flat surfaces ----------------------------------------------------------------------------------------------------------

    def poly(self, points, strip, u=None, tint=None, shift=None):
        """A flat piece; its corners run against the clock when seen from outside. Without `u` masonry stays level."""
        p = [np.asarray(q, float) for q in points]
        n = np.zeros(3)
        for i in range(1, len(p) - 1):
            n = n + np.cross(p[i] - p[0], p[i + 1] - p[0])
        if np.linalg.norm(n) < 1e-9:
            return
        n = unit(n)
        if u is None:
            if strip in LONG:
                edges = [b - a for a, b in zip(p, p[1:] + p[:1])]
                u = unit(max(edges, key=lambda e: float(e @ e)))
            else:
                u = unit(np.cross(Z, n)) if abs(n[2]) < .95 else X
        w = np.cross(n, u)
        o = shift if shift is not None else (self.chance(0, 12), self.chance(0, 12)) if strip in LONG else (0.0, 0.0)
        if strip in BAND:
            high = [float(q @ w) for q in p]
            lo, hi = min(high), max(high)
            ids = [self.corner(q, self.spot(strip, float(q @ u), (hi - h) / max(hi - lo, 1e-6)), None, tint) for q, h in zip(p, high)]
        else:
            ids = [self.corner(q, self.spot(strip, float(q @ u) + o[0], -float(q @ w) + o[1]), None, tint) for q in p]
        self.face(*ids)
        self.group += 1

    def quad(self, p00, p10, p11, p01, strip, nx=1, ny=1, tint=None, u=None, shift=None, tints=None):
        """Lower left, lower right, upper right, upper left as seen from outside; split for finer light."""
        a, b, c, d = (np.asarray(q, float) for q in (p00, p10, p11, p01))
        if self.detail == 2:
            nx = ny = 1
        if nx == 1 and ny == 1 and not tints:
            return self.poly([a, b, c, d], strip, u, tint, shift)
        n = unit(np.cross(b - a, d - a))
        if u is None:
            u = unit(b - a) if strip in LONG or strip in BAND else unit(np.cross(Z, n)) if abs(n[2]) < .95 else X
        w = np.cross(n, u)
        o = shift or ((self.chance(0, 12), self.chance(0, 12)) if strip in LONG else (0.0, 0.0))
        grid, uvs, colours = [], [], []
        for j in range(ny + 1):
            t = j / ny
            left, right = a + (d - a) * t, b + (c - b) * t
            row = [left + (right - left) * i / nx for i in range(nx + 1)]
            grid.append(row)
            uvs.append([self.spot(strip, float(q @ u) + o[0], 1 - t if strip in BAND else -float(q @ w) + o[1]) for q in row])
            colours.append([tints(i / nx, t) if tints else (tint or self.tint) for i in range(nx + 1)])
        self.rows(grid, uvs, None, colours)

    def picture(self, p00, p10, p11, p01, sheet, index, tint=None):
        """A cell of the layers with pictures: doors (8), windows (16), murals (8)."""
        columns, rows_ = {"doors": (4, 2), "windows": (4, 4), "murals": (2, 4)}[sheet]
        x, y = index % columns, index // columns
        inset = .006
        ids = [self.corner(p, ((x + min(max(a, inset), 1 - inset)) / columns, (y + min(max(b, inset), 1 - inset)) / rows_, NUMBER[sheet]), None, tint) for p, a, b in ((p00, 0, 1), (p10, 1, 1), (p11, 1, 0), (p01, 0, 0))]
        self.face(*ids)
        self.group += 1

    def signs(self, p00, p10, p11, p01, band="glyphs", first=None):
        """A field with one motif of a frieze band, stretched to fit."""
        layer, row = BAND[band]
        k = int(self.chance(0, 8)) if first is None else first
        ids = [self.corner(p, ((k + a) / 8, (row * 128 + 2 + 124 * b) / 1024, layer)) for p, a, b in ((p00, .04, 1), (p10, .96, 1), (p11, .96, 0), (p01, .04, 0))]
        self.face(*ids)
        self.group += 1

    # Solid pieces ----------------------------------------------------------------------------------------------------------------

    def hexa(self, bottom, top, strip, faces="TBNESW", tint=None, cap_strip=None, split=1):
        """A block between two outlines of four corners each (against the clock from above)."""
        b, t = [np.asarray(p, float) for p in bottom], [np.asarray(p, float) for p in top]
        shift = (self.chance(0, 12), self.chance(0, 12)) if strip in LONG else None
        for i, name in enumerate("SENW"):
            if name in faces:
                j = (i + 1) % 4
                self.quad(b[i], b[j], t[j], t[i], strip, split, split, tint, shift=shift)
        if "T" in faces:
            self.quad(*t, cap_strip or strip, split, split, tint, shift=shift)
        if "B" in faces:
            self.poly(b[::-1], cap_strip or strip, None, tint, shift)

    def block(self, x0, x1, y0, y1, z0, z1, strip, faces="TNESW", tint=None, taper=0.0, cap_strip=None, split=1, bevel=0.0):
        """A block along the axes; `taper` draws the upper edges in."""
        if bevel and self.detail == 0:
            b = bevel
            self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(x0 + taper, y0 + taper, z1 - b), (x1 - taper, y0 + taper, z1 - b), (x1 - taper, y1 - taper, z1 - b), (x0 + taper, y1 - taper, z1 - b)], strip, faces.replace("T", ""), tint, split=split)
            x0, x1, y0, y1 = x0 + taper, x1 - taper, y0 + taper, y1 - taper
            self.hexa([(x0, y0, z1 - b), (x1, y0, z1 - b), (x1, y1, z1 - b), (x0, y1, z1 - b)], [(x0 + b, y0 + b, z1), (x1 - b, y0 + b, z1), (x1 - b, y1 - b, z1), (x0 + b, y1 - b, z1)], strip, "TNESW", tint, cap_strip)
            return
        self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(x0 + taper, y0 + taper, z1), (x1 - taper, y0 + taper, z1), (x1 - taper, y1 - taper, z1), (x0 + taper, y1 - taper, z1)], strip, faces, tint, cap_strip, split)

    def bar(self, a, b, wide, high=None, strip="wood", up=None, tint=None, ends=True, taper=1.0):
        """A squared timber or stone from a to b; `high` is measured along `up`."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        way = b - a
        length = float(np.linalg.norm(way))
        if length < 1e-6:
            return
        d = way / length
        up = np.asarray(up, float) if up is not None else (Z if abs(d[2]) < .95 else Y)
        x = unit(np.cross(d, up))
        y = np.cross(x, d)
        w, h = wide / 2, (high or wide) / 2
        o = (self.chance(0, 12), self.chance(0, 12))
        first = [a + x * i * w + y * j * h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        last = [b + (x * i * w + y * j * h) * taper for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        along = strip not in UPRIGHT
        for i in range(4):
            j = (i + 1) % 4
            s = 2 * (w if i % 2 == 0 else h)
            place_ = lambda l, c: self.spot(strip, l + o[0], c + o[1]) if along else self.spot(strip, c + o[0], l + o[1])
            ids = [self.corner(first[i], place_(0, 0), None, tint), self.corner(last[i], place_(length, 0), None, tint), self.corner(last[j], place_(length, s), None, tint), self.corner(first[j], place_(0, s), None, tint)]
            self.face(*ids)
            self.group += 1
        if ends:
            self.poly(first, strip, None, tint, o)
            self.poly(last[::-1], strip, None, tint, o)

    def box(self, matrix, size, strip, bind=None, bevel=0.0, taper=1.0):
        """As in `Part`: around the origin of `matrix`, the z extent starting at 0."""
        m = np.asarray(matrix, float)
        o = m[:3, 3]
        ax = m[:3, :3]
        self.bar(o, o + ax[:, 2] * size[2], size[0] * float(np.linalg.norm(ax[:, 0])), size[1] * float(np.linalg.norm(ax[:, 1])), strip if strip in NUMBER else ALIAS.get(strip, strip), up=ax[:, 1], taper=taper)

    def pole(self, a, b, r0, r1=None, strip="wood", sides=None, caps=(False, True)):
        """A round post from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        r1 = r0 if r1 is None else r1
        n = sides or self.segments(8, 6, 4)
        length = float(np.linalg.norm(b - a))
        ax = frame(b - a, vec(.013, 1, .02) if abs(unit(b - a)[2]) > .9 else Z)
        around = 2 * math.pi * max(r0, r1)
        o = (self.chance(0, 12), self.chance(0, 12))
        ring = lambda c, r: [c + (ax[:, 0] * math.cos(2 * math.pi * j / n) + ax[:, 1] * math.sin(2 * math.pi * j / n)) * r for j in range(n + 1)]
        spot = (lambda l, c: self.spot(strip, l + o[0], c + o[1])) if strip in LONG else (lambda l, c: self.spot(strip, c + o[0], o[1] - l))
        low, high = ring(a, r0), ring(b, r1)
        self.rows([low, high], [[spot(l, around * j / n) for j in range(n + 1)] for l in (0, length)])
        if caps[0]:
            self.cap(low[:-1], strip, None, False)
        if caps[1]:
            self.cap(high[:-1], strip, None, True)

    def lathe(self, base, profile, strip="clay", sides=None, tint=None, up=Z, sweep=None, start=0.0, shape=None, tints=None, inside=False):
        """Turned form: (radius, height) from the bottom up around `up`."""
        n = sides or self.segments(12, 8, 6)
        base = np.asarray(base, float)
        ax = EYE if up is Z else frame(np.asarray(up, float), vec(.013, 1, .02) if abs(unit(up)[2]) > .9 else Z)
        run, walked = 0.0, [0.0]
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            run += math.hypot(r1 - r0, z1 - z0)
            walked.append(run)
        full = sweep or 2 * math.pi
        around = full * max(r for r, _ in profile)
        if sweep is None and strip not in BAND:
            around = max(1, round(around / 3)) * 3       # so that the layer closes nearly without a seam
        o = (self.chance(0, 12), self.chance(0, 12)) if strip not in ("ceramic",) else (0.0, 0.0)
        rows, uvs, colours = [], [], []
        for k, ((r, z), w) in enumerate(zip(profile, walked)):
            angles = [start + full * j / n for j in range(n + 1)]
            f = [shape(k, a) if shape else 1.0 for a in angles]
            rows.append([base + ax @ vec(r * m * math.cos(a), r * m * math.sin(a), z) for a, m in zip(angles, f)])
            if strip == "ceramic":
                uvs.append([(around * j / n / UNITS, .25 * (1 - w / max(run, 1e-6)), NUMBER[strip]) for j in range(n + 1)])
            elif strip in BAND:
                uvs.append([self.spot(strip, around * j / n, 1 - w / max(run, 1e-6)) for j in range(n + 1)])
            else:
                uvs.append([self.spot(strip, o[0] + around * j / n, o[1] - w) for j in range(n + 1)])
            colours.append([tints(k, a) if tints else (tint or self.tint) for a in angles])
        self.rows(rows, uvs, None, colours, flip=inside)

    def ball(self, centre, r, strip="stone", rough=0.0, sides=None, flat=1.0):
        n = sides or self.segments(12, 8, 5)
        k = max(3, n // 2)
        wild = {}
        def shape(row, a):
            key = (row, round(math.cos(a), 3), round(math.sin(a), 3)) if 0 < row < k else row
            if key not in wild:
                wild[key] = 1 + rough * self.chance(-1, 1)
            return wild[key]
        self.lathe(np.asarray(centre, float), [(max(r * math.sin(math.pi * i / k), .001), -r * flat * math.cos(math.pi * i / k)) for i in range(k + 1)], strip, n, shape=shape if rough else None)

    # Walls ---------------------------------------------------------------------------------------------------------------------------

    def wall(self, a, b, z0, z1, strip, openings=(), tint=None, slot=None, batter=0.0, step=2.6, back=False):
        """A wall from a to b (x, y), left to right as seen from outside. Openings: see `hole`. `batter` leans it inwards."""
        if slot or tint:
            self.use(slot or "fixed", tint)
        keep = (self.slot, self.tint)
        a, b = vec(*a[:2], 0), vec(*b[:2], 0)
        length = float(np.linalg.norm(b - a))
        d = (b - a) / length
        out = np.cross(d, Z)
        at = lambda s, z, far=0.0: a + d * s + Z * z + out * (far - batter * (z - z0) / max(z1 - z0, .01))
        holes = [o for o in openings] if self.detail < 2 else []
        solid = [o for o in openings] if self.detail == 2 else []
        cuts_s, cuts_z = {0.0, round(length, 4)}, {z0, z1}
        for o in holes:
            if self.detail == 0:
                cuts_s |= {o["s"] - o["w"] / 2, o["s"] + o["w"] / 2}
                cuts_z |= {max(o["z"], z0), min(o["z"] + o["h"], z1)}
        if self.detail < 2:
            cuts_z |= {z for z in ((z0 + .55, z0 + 1.6, z1 - .55, z1 - 1.5) if self.detail == 0 else (z0 + 1.0,)) if z0 + .2 < z < z1 - .2}
            wide = step if self.detail == 0 else step * 2.2
            n = max(1, round(length / wide))
            cuts_s |= {length * i / n for i in range(n + 1)}
            cuts_z |= {z0 + (z1 - z0) * i / max(1, round((z1 - z0) / wide)) for i in range(max(1, round((z1 - z0) / wide)))}
        def clean(cuts, fixed, near):
            out_, fixed = [], sorted(fixed)
            for c in sorted(cuts):
                if c in fixed or all(abs(c - f) > near for f in fixed) and (not out_ or c - out_[-1] > near):
                    out_.append(c)
            return sorted(set(out_))
        hard_s = {0.0, round(length, 4)} | ({v for o in holes for v in (o["s"] - o["w"] / 2, o["s"] + o["w"] / 2)} if self.detail == 0 else set())
        hard_z = {z0, z1} | ({v for o in holes for v in (max(o["z"], z0), min(o["z"] + o["h"], z1))} if self.detail == 0 else set())
        ss, zz = clean(cuts_s, hard_s, .5), clean(cuts_z, hard_z, .35)
        origin = float(a @ d)
        band = strip in BAND
        def put(s, z):
            return self.corner(at(s, z), self.spot(strip, origin + s, (z1 - z) / max(z1 - z0, .01) if band else -z))
        ids = [[put(s, z) for s in ss] for z in zz]
        for j in range(len(zz) - 1):
            for i in range(len(ss) - 1):
                ms, mz = (ss[i] + ss[i + 1]) / 2, (zz[j] + zz[j + 1]) / 2
                if self.detail == 0 and any(abs(ms - o["s"]) < o["w"] / 2 and o["z"] < mz < o["z"] + o["h"] and not o.get("blind") for o in holes):
                    continue
                self.face(ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j + 1][i])
        self.group += 1
        for o in holes + solid:
            self.slot, self.tint = keep
            self.hole(o, at, d, out, strip, origin)
        self.slot, self.tint = keep
        if back:
            self.poly([at(length, z0, -back), at(0, z0, -back), at(0, z1, -back), at(length, z1, -back)], strip)
            self.poly([at(0, z1), at(length, z1), at(length, z1, -back), at(0, z1, -back)], strip)

    def hole(self, o, at, d, out, strip, origin=0.0):
        """One opening. s, z, w, h: middle, lower edge and size; look: `doors`/`windows`/`murals`/`dark` with its number.
        frame: wood, stone or none; arch, sill, lintel, shutters, flowers, awning, curtain."""
        s0, s1, lo, hi = o["s"] - o["w"] / 2, o["s"] + o["w"] / 2, o["z"], o["z"] + o["h"]
        deep = o.get("deep", .38)
        sheet, index = o.get("look", ("windows", 1))
        wall = (self.slot, self.tint)
        wood, slot = o.get("wood", (.50, .34, .21)), o.get("slot", "fixed")
        colour = lambda: self.use(slot, None if slot != "fixed" else wood)
        if self.detail > 0 or o.get("blind"):
            colour()
            if o.get("paint"):
                self.use(*o["paint"])
            f = .035
            if sheet == "dark":
                self.poly([at(s0, lo, f), at(s1, lo, f), at(s1, hi, f), at(s0, hi, f)], "dark")
            else:
                self.picture(at(s0, lo, f), at(s1, lo, f), at(s1, hi, f), at(s0, hi, f), sheet, index)
        else:
            for p, q in (((s0, lo), (s0, hi)), ((s0, hi), (s1, hi)), ((s1, hi), (s1, lo)), ((s1, lo), (s0, lo))):
                self.poly([at(*p), at(*p, -deep), at(*q, -deep), at(*q)], strip if strip not in BAND else "stone")
            colour()
            if o.get("paint"):
                self.use(*o["paint"])
            if sheet == "dark":
                self.poly([at(s0, lo, -deep), at(s1, lo, -deep), at(s1, hi, -deep), at(s0, hi, -deep)], "dark")
            else:
                self.picture(at(s0, lo, -deep), at(s1, lo, -deep), at(s1, hi, -deep), at(s0, hi, -deep), sheet, index)
        kind = o.get("frame", "wood")
        middle, t = o["s"], o.get("thick", .13)
        if self.detail < 2 and kind != "none":
            if kind == "stone":
                self.use("fixed", o.get("stone", (.82, .77, .66)))
                layer = "stone"
            else:
                colour()
                layer = "wood"
            if self.detail == 0:
                for s in (s0 - t / 2, s1 + t / 2):
                    self.bar(at(s, lo, .02), at(s, hi, .02), t, .16, layer, up=out, ends=False)
            self.bar(at(s0 - t * 1.9, hi + t * .6, .05), at(s1 + t * 1.9, hi + t * .6, .05), .24, t * 1.25, layer, up=Z)
            if o.get("sill", sheet == "windows") and self.detail == 0:
                self.bar(at(s0 - t * 1.4, lo - t * .4, .08), at(s1 + t * 1.4, lo - t * .4, .08), .34, t * .8, layer, up=Z)
        if o.get("pediment") and self.detail < 2:
            self.use("fixed", o.get("stone", (.82, .77, .66)))
            top = hi + t * 1.3
            for side in (-1, 1):
                self.bar(at(middle + side * (o["w"] / 2 + .35), top, .10), at(middle, top + o["w"] * .30, .10), .34, .13, "stone", up=Z)
        if o.get("arch") and self.detail < 2:
            self.use("fixed", o.get("stone", (.82, .77, .66)))
            n = 9 if self.detail == 0 else 5
            r = o["w"] / 2
            pts = [at(middle + r * math.cos(math.pi * (1 - i / n)), hi + r * o["arch"] * math.sin(math.pi * (1 - i / n)), .06) for i in range(n + 1)]
            for i, (p, q) in enumerate(zip(pts, pts[1:])):
                e = unit(q - p)
                self.bar(p + e * .015, q - e * .015, .30, .34, "stone", up=np.cross(out, e), tint=shade_of(self.tint, self.chance(.88, 1.06)))
            fan = [at(middle + (r - .12) * math.cos(math.pi * i / n), hi - .03 + (r - .12) * o["arch"] * math.sin(math.pi * i / n), .045) for i in range(n + 1)]
            if o.get("fan", "dark") == "dark":
                self.use("fixed", (1, 1, 1))
            else:
                colour()
            self.poly(fan, o.get("fan", "dark"))
        if o.get("shutters") and self.detail < 2:
            colour()
            if o.get("shutter_paint"):
                self.use(*o["shutter_paint"])
            for s, side in ((s0 - .03, -1), (s1 + .03, 1)):
                swing = math.radians(self.chance(8, 40))
                leaf = d * side * math.cos(swing) + out * math.sin(swing)
                w = o["w"] / 2
                p = at(s, lo, .12)
                q = p + leaf * w
                if self.detail:
                    self.poly([p, q, q + Z * o["h"], p + Z * o["h"]][::side], "planks")
                    continue
                self.bar((p + q) / 2, (p + q) / 2 + Z * o["h"], w, .06, "planks", up=np.cross(leaf, Z))
                for k in (.18, .80):
                    c = Z * o["h"] * k + np.cross(leaf, Z) * .05 * (1 if np.cross(leaf, Z) @ out > 0 else -1)
                    self.bar(p + leaf * w * .06 + c, p + leaf * w * .94 + c, .05, .10, "wood")
        if o.get("curtain") and self.detail == 0:
            self.use(*o["curtain"]) if isinstance(o["curtain"], tuple) else self.use("player")
            self.cloth(at(s0, hi - .02, -.10), d, o["w"], o["h"] * self.chance(.55, .9), folds=6)
        if o.get("flowers") and self.detail < 2:
            colour()
            self.bar(at(s0 - .05, lo + .02, .28), at(s1 + .05, lo + .02, .28), .26, .22, "wood", up=Z)
            for k in range(3):
                self.bush(at(s0 + o["w"] * (k + .5) / 3, lo + .22, .30), .24, 24, blossom=.45, flat=.8)
        if o.get("awning"):
            reach, wide, drop = o["awning"][:3]
            self.use(*(o["awning"][3] if len(o["awning"]) > 3 else ("player",)))
            self.awning(at(middle - wide / 2, hi + .55, .06), d, wide, reach, drop)
        if o.get("steps"):
            self.use("fixed", o.get("stone", (.74, .70, .60)))
            n = o["steps"]
            for k in range(n):
                high, reach = lo * (n - k) / (n + .0) - .01, .38 * (k + 1)
                c = at(middle, 0)
                w = o["w"] / 2 + .22 + .16 * k
                self.hexa([c - d * w - Z * .4, c - d * w + out * reach - Z * .4, c + d * w + out * reach - Z * .4, c + d * w - Z * .4], [c - d * w + Z * high, c - d * w + out * reach + Z * high, c + d * w + out * reach + Z * high, c + d * w + Z * high], "stone", "TSEW" if False else "TNESW")
        self.slot, self.tint = wall

    def base(self, x0, x1, y0, y1, high, strip="rubble", out=.14, cap=True, deep=2.5, sides="SENW", cap_strip="stone"):
        """A rough lower part of a building that goes on below the ground, with a ledge of stones on top."""
        x0, x1, y0, y1 = x0 - out, x1 + out, y0 - out, y1 + out
        ends = {"S": ((x0, y0), (x1, y0)), "E": ((x1, y0), (x1, y1)), "N": ((x1, y1), (x0, y1)), "W": ((x0, y1), (x0, y0))}
        slot, tint = self.slot, self.tint
        for side in sides:
            a, b = ends[side]
            self.wall(a, b, -deep if self.detail < 2 else -1.0, high, strip, step=3.0)
            if cap and self.detail == 0:
                p, q = vec(*a, high), vec(*b, high)
                d = unit(q - p)
                n = np.cross(d, Z)
                length, s = float(np.linalg.norm(q - p)), 0.0
                while s < length - .02:
                    w = min(self.chance(.7, 1.6), length - s)
                    w = length - s if length - s - w < .4 else w
                    h, k = self.chance(.10, .16), self.chance(.02, .08)
                    self.slot, self.tint = slot, shade_of(tint, self.chance(.92, 1.10))
                    e = p + d * s - n * .2
                    self.hexa([e, e + n * (.2 + k), e + n * (.2 + k) + d * (w - .02), e + d * (w - .02)][::-1] if False else [e + n * (.2 + k), e + n * (.2 + k) + d * (w - .02), e + d * (w - .02), e], [q_ + Z * h for q_ in ([e + n * (.2 + k), e + n * (.2 + k) + d * (w - .02), e + d * (w - .02), e])], cap_strip, "TSEW")
                    s += w
            elif cap:
                p, q = vec(*a, high), vec(*b, high)
                n = np.cross(unit(q - p), Z)
                self.poly([p, q, q - n * (out + .02), p - n * (out + .02)], cap_strip)
        self.slot, self.tint = slot, tint

    def quoins(self, x, y, dx, dy, z0, z1, strip="stone", size=1.0):
        """Large stones at a corner; dx and dy point into the building."""
        if self.detail == 2:
            return
        slot, tint = self.slot, self.tint
        z, k = z0, 0
        while z < z1 - .25:
            h = min(self.chance(.42, .62) * size, z1 - z)
            long, short, out = self.chance(.75, 1.0) * size, self.chance(.40, .52) * size, self.chance(.03, .08)
            lx, ly = (long, short) if k % 2 else (short, long)
            self.slot, self.tint = slot, shade_of(tint, self.chance(.88, 1.10))
            xs, ys = sorted((x - dx * out, x + dx * lx)), sorted((y - dy * out, y + dy * ly))
            self.block(*xs, *ys, z + .015, z + h - .015, strip, "TNESW" if self.detail == 0 else "NESW", bevel=.03)
            z, k = z + h, k + 1
        self.slot, self.tint = slot, tint

    # Roofs ------------------------------------------------------------------------------------------------------------------------------

    def roof(self, p0, p1, q1, q0, kind="tiles", sag=0.0, lift=(0.0, 0.0), thick=None, under="wood", wood=(.46, .31, .19), verge=True, rafters=0.0):
        """One roof plane. p0 to p1 is the eave from left to right as seen from outside, q0 to q1 the ridge above it; both may
        meet in one point. kind: tiles, grey (China), thatch, reed, shingles, planks, clay, turf, bronze. `sag` hollows it, `lift` raises
        the two lower corners, `rafters` is how far timbers below it reach inwards."""
        p0, p1, q1, q0 = (np.asarray(p, float) for p in (p0, p1, q1, q0))
        slot, tint = self.slot, self.tint
        across = unit(p1 - p0)
        up_mid = (q0 + q1) / 2 - (p0 + p1) / 2
        up_mid = up_mid - across * (up_mid @ across)
        run = float(np.linalg.norm(up_mid))
        up = up_mid / run
        n = np.cross(across, up)
        length = float(np.linalg.norm(p1 - p0))
        left = lambda t: float((p0 + (q0 - p0) * t - p0) @ across)
        right = lambda t: float((p1 + (q1 - p1) * t - p0) @ across)
        def at(x, t, h=0.0):
            l, r = left(0), right(0)
            bend = -sag * math.sin(math.pi * min(max(t, 0), 1)) * (1.0 if t < 1 else 1.0)
            if lift[0] or lift[1]:
                k = min(max((x - l) / max(r - l, .01), 0), 1)
                bend += (lift[0] * max(0, 1 - k * 3.2) ** 2 + lift[1] * max(0, 1 - (1 - k) * 3.2) ** 2) * max(0, 1 - t * 1.6) ** 2
            return p0 + across * x + up * run * t + n * h + Z * bend
        curved = bool(sag or lift[0] or lift[1])
        if kind in ("tiles", "grey"):
            thick = .16 if thick is None else thick
            self._tiles(at, left, right, run, n, curved, kind)
        elif kind in ("thatch", "reed", "turf"):
            thick = (.62 if kind == "thatch" else .40) if thick is None else thick
            self._thatch(at, left, right, run, n, kind, thick)
        else:
            thick = .14 if thick is None else thick
            self._cover(at, left, right, run, n, kind, curved)
        # Below: the boards that carry it, and its edges.
        steps = (6 if curved else 1) if self.detail == 0 else (3 if curved else 1)
        self.use("fixed", wood)
        t0, k = 0.0, steps
        low = -thick if kind not in ("thatch", "reed", "turf") else 0.0
        for i in range(k):
            a, b = i / k, (i + 1) / k
            la, ra, lb, rb = left(a), right(a), left(b), right(b)
            if self.detail < 2:
                self.poly([at(ra, a, low), at(la, a, low), at(lb, b, low), at(rb, b, low)], "planks" if under == "wood" else under)
            if verge and low:
                self.slot, self.tint = ("fixed", wood)
                self.poly([at(la, a, low), at(la, a, .02), at(lb, b, .02), at(lb, b, low)], "wood") if abs(la) < 1e-3 and abs(lb) < 1e-3 else None
                self.poly([at(ra, a, .02), at(ra, a, low), at(rb, b, low), at(rb, b, .02)], "wood") if abs(ra - length) < 1e-3 and abs(rb - length) < 1e-3 else None
        if rafters and self.detail == 0:
            count = max(2, round(length / 1.15))
            for i in range(count):
                x = length * (i + .5) / count
                far = min(rafters / run, .98)
                while far > .05 and not left(far) < x < right(far):
                    far *= .8
                d_ = low - (.09 if low else .10)
                m = 2 if curved else 1
                for k_ in range(m):
                    self.bar(at(x, .04 / run + far * k_ / m, d_), at(x, far * (k_ + 1) / m, d_), .14, .17, "wood", up=n)
        if low and self.detail < 2:
            m = 1 if not (lift[0] or lift[1]) else 8
            for i in range(m):
                a, b = length * i / m, length * (i + 1) / m
                self.poly([at(a, 0, low), at(b, 0, low), at(b, 0, .01), at(a, 0, .01)], "wood")
        self.slot, self.tint = slot, tint

    def _tiles(self, at, left, right, run, n, curved, kind):
        """Pan tiles with cover tiles over their joints, course by course. Far away one sheet with a picture of tiles does it."""
        slot, tint = self.slot, self.tint
        if self.detail == 2 or self.detail == 1:
            steps = (4 if self.detail == 1 else 2) if curved else (2 if self.detail == 1 else 1)
            wide = max(1, round((right(0) - left(0)) / 3)) if curved else 1
            grid, uvs = [], []
            for i in range(steps + 1):
                t = i / steps
                l, r = left(t), right(t)
                xs = [l + (r - l) * j / wide for j in range(wide + 1)]
                grid.append([at(x, t, .07) for x in xs])
                uvs.append([self.spot("tiles" if kind == "tiles" else "tiles_round", x, -run * t) for x in xs])
            self.rows(grid, uvs)
            if self.detail == 1:                 # a rim gives the eave its waves
                m = max(1, int((right(0) - left(0)) / PITCH))
                if m <= 60:
                    for j in range(m + 1):
                        x = j * PITCH
                        if x <= right(0):
                            self.pole(at(x, 0, .10) - unit(at(x, .05) - at(x, 0)) * .12, at(x, min(.9 / run, .4), .10), .13, .12, "clay", 5, (True, False))
            return
        profile = [(0.0, .175), (.12, .125), (.20, .02), (.80, .02), (.88, .125)]
        rng = self.rng
        courses = max(1, round(run / COURSE))
        columns = int(math.ceil((right(0) - left(0)) / PITCH - 1e-6)) + 1
        first = math.floor(left(0) / PITCH)
        for r in range(courses):
            t0, t1 = r / courses, min((r + 1.10) / courses, 1.0)
            l0, r0, l1, r1 = left(t0), right(t0), left(t1), right(t1)
            top, back, rim, edge, colours = [], [], [], [], []
            spots_a, spots_b, spots_r = [], [], []
            v0 = rng.uniform(0, 12)
            for c in range(columns):
                x = (first + c) * PITCH
                if x > r0 + .01 and x > r1 + .01:
                    break
                slip, high = rng.uniform(-.045, .045) / run, rng.uniform(-.012, .035)
                if rng.random() < .025:
                    slip -= .16 / run
                pan, cover = (shade_of(tint, rng.uniform(.74, 1.00)), shade_of(tint, rng.uniform(.86, 1.18)))
                off = rng.uniform(0, 12)
                for k, (part, h) in enumerate(profile):
                    px = x + part * PITCH
                    xa, xb = min(max(px, l0), r0), min(max(px, l1), r1)
                    lift_ = .075 + high * (part > .1 and part < .9)
                    s = slip if .1 < part < .9 else slip * .4
                    front = at(xa, max(t0 + s, 0) if r else 0.0, h + lift_) - (0 if r else 1) * unit(at(xa, .1) - at(xa, 0)) * .10
                    top.append(front)
                    back.append(at(xb, t1, h + .005))
                    rim.append(at(xa, max(t0 + s, 0) if r else 0.0, h - .035) - (0 if r else 1) * unit(at(xa, .1) - at(xa, 0)) * .10)
                    colours.append(pan if k in (2, 3) else cover)
                    spots_a.append(self.spot("clay", off * 0 + px, v0))
                    spots_b.append(self.spot("clay", px, v0 - COURSE * 1.1))
                    spots_r.append(self.spot("clay", px, v0 + .12))
            self.rows([rim, top, back], [spots_r, spots_a, spots_b], None, [colours, colours, colours])
            if r == 0:                           # the open ends of the lowest cover tiles
                for i in range(0, len(top) - 5, 5):
                    ends = [top[i + 5 + k] for k in (-2, -1, 0, 1, 2) if i + 5 + k < len(top)]
                    if len(ends) == 5 and float(np.linalg.norm(ends[0] - ends[-1])) > .1:
                        self.tint = shade_of(tint, .72 if kind == "tiles" else .95)
                        self.poly(ends[::-1] if np.cross(ends[2] - ends[0], ends[4] - ends[0]) @ (at(0, .1) - at(0, 0)) > 0 else ends, "clay")
        self.slot, self.tint = slot, tint

    def _thatch(self, at, left, right, run, n, kind, thick):
        """Layers of straw with a thick ragged eave."""
        slot, tint = self.slot, self.tint
        rng = self.rng
        layers = max(2, round(run / 1.9)) if self.detail == 0 else (max(1, round(run / 3.6)) if self.detail == 1 else 1)
        wide = .55 if self.detail == 0 else 1.6 if self.detail == 1 else 99
        m = max(1, round((right(0) - left(0)) / wide))
        step = thick * .30 if self.detail < 2 else 0
        for r in range(layers):
            t0, t1 = r / layers, min((r + 1.12) / layers, 1.0)
            l0, r0, l1, r1 = left(t0), right(t0), left(t1), right(t1)
            top, middle, back, rim, colours = [], [], [], [], []
            drop = thick * 1.02 if r == 0 else step * 1.5
            for j in range(m + 1):
                k = j / m
                a, b = l0 + (r0 - l0) * k, l1 + (r1 - l1) * k
                edge_ = (rng.uniform(-.22, .10) if self.detail == 0 else 0) / run * (1 if r else .7)
                high = rng.uniform(-.05, .05) if self.detail == 0 else 0
                t = t0 + edge_
                rim.append(at(a, t + .10 / run, thick + step - drop))
                top.append(at(a, t, thick + step - .10 + high))
                middle.append(at(a + (b - a) * .12, t0 + (t1 - t0) * .13, thick + step + high))
                back.append(at(b, t1, thick + (.0 if t1 < 1 else step * .5)))
                colours.append(shade_of(tint, rng.uniform(.84, 1.12) if self.detail == 0 else 1))
            u = lambda x: x
            v = -t0 * run
            span = (t1 - t0) * run
            uv = lambda row, vv: [self.spot(kind, l0 + (r0 - l0) * j / m, vv) for j in range(m + 1)]
            dark = [shade_of(c, .70) for c in colours]
            self.rows([rim, top, middle, back], [uv(rim, v + drop), uv(top, v), uv(middle, v - .13 * span), uv(back, v - span)], None, [dark, colours, colours, colours])
            # Both ends of the layer.
            for j, side in ((0, 1), (m, -1)):
                pts = [rim[j], top[j], middle[j], back[j], at((l1, r1)[j > 0], t1, 0), at((l0, r0)[j > 0], t0, 0)]
                self.tint = shade_of(tint, .80)
                self.poly(pts[::side] if side > 0 else pts[::-1], kind)
            if r == 0 and self.detail == 0:      # stray stalks
                for _ in range(int((r0 - l0) * 2.2)):
                    x = rng.uniform(l0, r0)
                    c = at(x, 0, rng.uniform(.05, thick * .9))
                    d_ = unit(at(x, 0) - at(x, .1)) + Z * rng.uniform(-.7, -.1) + unit(at(1, 0) - at(0, 0)) * rng.uniform(-.4, .4)
                    side = unit(at(1, 0) - at(0, 0)) * .035
                    e = c + unit(d_) * rng.uniform(.18, .42)
                    self.tint = shade_of(tint, rng.uniform(.75, 1.2))
                    self.poly([c - side, e, c + side], kind)
        if self.detail < 2:                      # what one sees from below
            self.tint = shade_of(tint, .55)
            self.poly([at(right(0), 0, .0), at(left(0), 0, .0), at(left(.12), .12, .0), at(right(.12), .12, .0)], kind)
        self.slot, self.tint = slot, tint

    def _cover(self, at, left, right, run, n, kind, curved):
        """Boards, shingles, clay or metal."""
        slot, tint = self.slot, self.tint
        rng = self.rng
        if kind in ("shingles", "planks") and self.detail == 0:
            courses = max(1, round(run / (.86 if kind == "shingles" else 2.6)))
            wide = .42 if kind == "shingles" else .60
            for r in range(courses):
                t0, t1 = r / courses, min((r + 1.15) / courses, 1.0)
                l0, r0, l1, r1 = left(t0), right(t0), left(t1), right(t1)
                x = l0 - (rng.uniform(0, wide) if r % 2 else 0)
                while x < r0 - .03:
                    w = wide * rng.uniform(.75, 1.25)
                    a, b = max(x, l0), min(x + w - .025, r0)
                    x += w
                    if b - a < .05:
                        continue
                    s, h = rng.uniform(-.06, .05) / run * (1 if r else .5), rng.uniform(.05, .10)
                    c, d = min(max(a, l1), r1), min(max(b, l1), r1)
                    self.tint = shade_of(tint, rng.uniform(.72, 1.14))
                    o = (rng.uniform(0, 12), rng.uniform(0, 12))
                    along = unit(at(a, .5) - at(a, 0))
                    self.poly([at(a, t0 + s, h), at(b, t0 + s, h), at(d, t1, .015), at(c, t1, .015)], "wood", along, None, o)
                    self.poly([at(a, t0 + s, 0), at(b, t0 + s, 0), at(b, t0 + s, h), at(a, t0 + s, h)], "wood", None, None, o)
        else:
            steps = (5 if curved else max(1, round(run / 2.5))) if self.detail == 0 else (3 if curved else 1)
            wide = max(1, round((right(0) - left(0)) / 2.5)) if self.detail == 0 else 1
            grid, uvs = [], []
            for i in range(steps + 1):
                t = i / steps
                l, r = left(t), right(t)
                xs = [l + (r - l) * j / wide for j in range(wide + 1)]
                grid.append([at(x, t, .05) for x in xs])
                uvs.append([self.spot(kind if kind not in ("planks",) else "planks", x, -run * t) for x in xs])
            self.rows(grid, uvs)
        self.slot, self.tint = slot, tint

    def ridge(self, path, kind="tiles", r=.24, tint=None, slope=1.0):
        """Half round tiles or straw along a ridge or hip; straw lies on both planes, whose steepness is `slope`."""
        slot, old = self.slot, self.tint
        tint = tint or old
        path = [np.asarray(p, float) for p in path]
        if kind in ("thatch", "reed", "turf"):
            for a, b in zip(path, path[1:]):
                d = unit(b - a)
                x = unit(np.cross(d, Z))
                n = max(1, round(float(np.linalg.norm(b - a)) / (.8 if self.detail == 0 else 4)))
                w = r * 2.4
                rows, uvs, colours = [], [], []
                for i in range(n + 1):
                    p = a + (b - a) * i / n
                    k = self.chance(.92, 1.08) if self.detail == 0 else 1
                    rows.append([p + x * o * w * k + Z * h for o, h in ((-1.02, -w * slope - .16), (-.98, -w * slope + .05), (-.45, -w * .45 * slope + .10), (0, .06), (.45, -w * .45 * slope + .10), (.98, -w * slope + .05), (1.02, -w * slope - .16))])
                    uvs.append([self.spot(kind, float(np.linalg.norm(b - a)) * i / n, o * w * 1.3) for o in (-1.1, -1, -.45, 0, .45, 1, 1.1)])
                    colours.append([shade_of(tint, self.chance(.8, 1.05))] * 7)
                self.rows(rows, uvs, None, colours, flip=False)
                self.tint = shade_of(tint, .78)
                for p, q in ((rows[0], True), (rows[-1], False)):
                    fill = [p[0], p[3] - Z * (w * slope + .7), p[6], p[5], p[4], p[3], p[2], p[1]]
                    for i in range(2, 7):
                        tri = [fill[1], fill[i], fill[i + 1]]
                        self.poly(tri[::-1] if q else tri, kind)
                    self.poly(([fill[1], fill[7], fill[0]] if q is False else [fill[0], fill[7], fill[1]]), kind)
                if self.detail == 0:             # the rods that hold it down
                    self.use("fixed", (.45, .33, .20))
                    for i in range(1, n * 2):
                        p = a + (b - a) * i / (n * 2)
                        for o in (-1, 1):
                            c = p + x * o * w * .62 + Z * (.13 - w * .62 * slope)
                            self.bar(c - d * .20 - (x * o - Z * slope) * .10, c + d * .20 + (x * o - Z * slope) * .10, .045, .045)
                    for o in (-1, 1):
                        for f in (.42, .84):
                            self.bar(a + x * o * w * f + Z * (.12 - w * f * slope), b + x * o * w * f + Z * (.12 - w * f * slope), .05, .05)
                    self.slot, self.tint = slot, old
            self.slot, self.tint = slot, old
            return
        for a, b in zip(path, path[1:]):
            length = float(np.linalg.norm(b - a))
            d = (b - a) / length
            x = unit(np.cross(d, Z))
            y = np.cross(x, d)
            n = max(1, round(length / .72)) if self.detail == 0 else 1
            sides = 5 if self.detail == 0 else 3
            for i in range(n):
                p, q = a + d * (length * i / n - .03), a + d * (length * (i + 1) / n + .05)
                k = self.chance(-.02, .02) if n > 1 else 0
                ring = lambda c, rad: [c + x * math.cos(math.pi * j / sides) * rad + y * math.sin(math.pi * j / sides) * rad for j in range(sides + 1)]
                g, h = ring(p + x * k, r * 1.08), ring(q + x * k, r * .94)
                self.tint = shade_of(tint, self.chance(.80, 1.14))
                self.rows([g, h], [[self.spot("clay", j * .15, i * .9) for j in range(sides + 1)], [self.spot("clay", j * .15, i * .9 + .8) for j in range(sides + 1)]], flip=True)
                if self.detail == 0:
                    self.poly(g, "clay") if (np.cross(g[1] - g[0], g[2] - g[0]) @ d) < 0 else self.poly(g[::-1], "clay")
        self.slot, self.tint = slot, old

    def gable_roof(self, x0, x1, y0, y1, eave, rise, axis="y", kind="tiles", over=.6, over_gable=.5, wall="plaster", wall_tint=None, wood=(.46, .31, .19), rafters=True, gables=(True, True), sag=0.0, thick=None, holes=(None, None), ridge=True, cornice=False, slot="fixed"):
        """Two planes over a rectangle. `gables` says which ends get a wall (low end first); returns the height of the ridge."""
        roof = (self.slot, self.tint)
        ux, vx = (Y, X) if axis == "y" else (X, Y)
        half_u, half_v = ((y1 - y0) / 2, (x1 - x0) / 2) if axis == "y" else ((x1 - x0) / 2, (y1 - y0) / 2)
        c = vec((x0 + x1) / 2, (y0 + y1) / 2, 0)
        slope = rise / half_v
        lift = {"thatch": 0.0, "reed": 0.0, "turf": 0.0}.get(kind, .16)
        top = eave + rise + lift
        ends = [half_u + (over_gable if g else 0.0) for g in gables]
        for side in (1, -1):
            low = c + vx * side * (half_v + over) + Z * (eave - over * slope + lift)
            high = c + Z * top
            u = ux if np.cross(ux, high - low)[2] > 0 else -ux
            e0, e1 = (ends[0], ends[1]) if u @ ux > 0 else (ends[1], ends[0])
            self.slot, self.tint = roof
            self.roof(low - u * e0, low + u * e1, high + u * e1, high - u * e0, kind, sag, wood=wood, thick=thick, rafters=(over + .3) * math.hypot(1, slope) if rafters else 0)
        self.slot, self.tint = roof
        if ridge:
            e = .10 if lift else (thick or (.62 if kind == "thatch" else .40)) * 1.25 * math.hypot(1, slope) + .02
            self.ridge([c - ux * ends[0] + Z * (top + e), c + ux * ends[1] + Z * (top + e)], kind, .26 if lift else .34, slope=slope)
        for k, (side, on) in enumerate(((-1, gables[0]), (1, gables[1]))):
            if not on:
                continue
            p = c + ux * side * half_u
            # left to right as seen from outside
            r = np.cross(Z, ux * side)
            tri = [p - r * half_v + Z * eave, p + r * half_v + Z * eave, p + Z * (eave + rise)]
            self.use(slot, wall_tint)
            self.poly(tri, wall)
            if holes[k] and self.detail < 2:
                o = dict(holes[k])
                self.hole({**o, "s": half_v + o.get("s", 0), "blind": True}, lambda s, z, far=0.0: p - r * half_v + r * s + Z * (eave + z) + ux * side * far, r, ux * side, wall)
            if self.detail < 2:
                if cornice:
                    self.use("fixed", (.88, .82, .70) if cornice is True else cornice)
                    self.bar(p - r * (half_v + .2) + Z * eave + ux * side * .12, p + r * (half_v + .2) + Z * eave + ux * side * .12, .42, .30, "stone", up=Z)
                    for q in (-1, 1):
                        self.bar(p + r * q * (half_v + over * .8) + Z * (eave - over * .8 * slope + .02) + ux * side * .16, p + Z * (eave + rise + .02) + ux * side * .16, .42, .26, "stone", up=Z)
                else:
                    self.use("fixed", wood)
                    self.bar(p - r * (half_v + .1) + Z * (eave + .02) + ux * side * .10, p + r * (half_v + .1) + Z * (eave + .02) + ux * side * .10, .22, .24, "wood", up=Z)
                    for q in (-1, 1):
                        far = ends[k] - half_u - .06
                        self.bar(p + r * q * (half_v + over * .92) + Z * (eave - over * .92 * slope - .10 + lift) + ux * side * far, p + Z * (top - .16) + ux * side * far, .10, .28, "wood", up=Z)
        self.slot, self.tint = roof
        return top

    def hip_roof(self, x0, x1, y0, y1, eave, rise, kind="tiles", over=.7, sag=0.0, lift=0.0, wood=(.46, .31, .19), rafters=True, short=None, thick=None, crown=None):
        """Four planes. `short` is how far the ridge stays away from the short sides; `crown` cuts the top off flat at that share."""
        roof = (self.slot, self.tint)
        w, d = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rest = min(w, d) / 2 if short is None else short
        slope = rise / (min(w, d) / 2)
        base = {"thatch": 0.0, "reed": 0.0, "turf": 0.0}.get(kind, .16)
        lo, hi = eave - over * slope + base, eave + rise + base
        o = [vec(x0 - over, y0 - over, lo), vec(x1 + over, y0 - over, lo), vec(x1 + over, y1 + over, lo), vec(x0 - over, y1 + over, lo)]
        if w >= d:
            a, b = vec(x0 + rest, cy, hi), vec(x1 - rest, cy, hi)
            tops = [(a, b), (b, b), (b, a), (a, a)]
        else:
            a, b = vec(cx, y0 + rest, hi), vec(cx, y1 - rest, hi)
            tops = [(a, a), (a, b), (b, b), (b, a)]
        if crown:
            cut = lambda p, q: p + (q - p) * crown
            tops = [(cut(o[i], tops[i][0]), cut(o[(i + 1) % 4], tops[i][1])) for i in range(4)]
        for i in range(4):
            self.slot, self.tint = roof
            self.roof(o[i], o[(i + 1) % 4], tops[i][1], tops[i][0], kind, sag, (lift, lift), wood=wood, thick=thick, rafters=(over + .3) * math.hypot(1, slope) if rafters else 0)
        self.slot, self.tint = roof
        e = .10 if base else (thick or (.62 if kind == "thatch" else .40)) * 1.25 * math.hypot(1, slope) + .02
        bend = lambda p, q: [p + (q - p) * t + Z * (e - sag * math.sin(math.pi * t) + lift * max(0, 1 - t * 1.6) ** 2) for t in ([0, .12, .3, .55, .8, 1] if (sag or lift) and self.detail < 2 else [0, 1])]
        for i in range(4):
            self.ridge(bend(o[i], tops[i][0]), kind, .24 if base else .30, slope=slope * .7)
        if not crown and float(np.linalg.norm(b - a)) > .3:
            self.ridge([a + Z * e, b + Z * e], kind, .28 if base else .34, slope=slope)
        self.slot, self.tint = roof
        return hi

    def shed_roof(self, x0, x1, y0, y1, low, high, side="S", kind="tiles", over=.5, wood=(.46, .31, .19), rafters=True, thick=None):
        """One plane that falls towards `side` over a rectangle; low and high are the heights at the walls."""
        roof = (self.slot, self.tint)
        corners = {"S": ((x0, y0), (x1, y0), (x1, y1), (x0, y1)), "E": ((x1, y0), (x1, y1), (x0, y1), (x0, y0)), "N": ((x1, y1), (x0, y1), (x0, y0), (x1, y0)), "W": ((x0, y1), (x0, y0), (x1, y0), (x1, y1))}[side]
        p0, p1, q1, q0 = (vec(*c, 0) for c in corners)
        u = unit(p1 - p0)
        back = unit(q0 - p0)
        depth = float(np.linalg.norm(q0 - p0))
        slope = (high - low) / depth
        base = {"thatch": 0.0, "reed": 0.0, "turf": 0.0}.get(kind, .16)
        e = .25
        a = p0 - back * over - u * e + Z * (low - over * slope + base)
        b = p1 - back * over + u * e + Z * (low - over * slope + base)
        c, d = q1 + u * e + Z * (high + base), q0 - u * e + Z * (high + base)
        self.roof(a, b, c, d, kind, wood=wood, thick=thick, rafters=99 if rafters else 0)
        self.slot, self.tint = roof

    def cone_roof(self, centre, r, eave, rise, kind="thatch", over=.8, sides=None, thick=.55, power=1.0, top=.0, wood=(.46, .31, .19)):
        """A round roof. `power` below 1 makes it bulge, above 1 hollow; `top` leaves an opening for smoke."""
        slot, tint = self.slot, self.tint
        c = np.asarray(centre, float)
        if kind in ("tiles", "grey") and self.detail < 2:        # wedges of real tiles
            n = max(8, round(2 * math.pi * r / (1.9 if self.detail == 0 else 3.2)))
            tip = c + Z * (eave + rise)
            q, low = r + over, eave - over * rise / r
            foot = [c + vec(math.cos(2 * math.pi * j / n) * q, math.sin(2 * math.pi * j / n) * q, low) for j in range(n + 1)]
            for j in range(n):
                self.slot, self.tint = slot, tint
                self.roof(foot[j], foot[j + 1], tip, tip, kind, wood=wood)
            self.slot, self.tint = slot, tint
            return eave + rise + .15
        n = sides or self.segments(28, 14, 8)
        slope = rise / r
        out = r + over
        z = lambda q: eave - over * slope + (rise + over * slope) * (1 - q / out) ** power      # height over the distance from the middle
        rng = self.rng
        layers = max(2, round(math.hypot(out, rise) / 1.6)) if self.detail == 0 else (3 if self.detail == 1 else 1 if power == 1 else 2)
        ring = lambda q, h, wild=0.0: [c + vec(math.cos(2 * math.pi * j / n) * q, math.sin(2 * math.pi * j / n) * q, h) for j in range(n + 1)]
        smooth_ = kind not in ("thatch", "reed", "turf")
        layer = "tiles" if kind == "tiles" else kind
        for k in range(layers):
            q0, q1 = out * (1 - k / layers), max(out * (1 - (k + 1.10) / layers), top + .02)
            z0, z1 = z(q0), z(q1)
            jag = [rng.uniform(-.12, .14) if self.detail == 0 and not smooth_ else 0 for _ in range(n)]
            jag.append(jag[0])
            step = 0 if smooth_ else thick * .30
            t = .12 if smooth_ else thick
            drop = t if k == 0 else (.10 if smooth_ else step * 1.5)
            tones = [rng.uniform(.84, 1.12) if self.detail == 0 else 1 for _ in range(n)]
            tones.append(tones[0])
            angle = lambda j: 2 * math.pi * j / n
            at = lambda q, h, j, w=0.0: c + vec(math.cos(angle(j)) * (q + w), math.sin(angle(j)) * (q + w), h - w * slope)
            rim = [at(q0 - .10, z0 + t + step - drop, j, jag[j]) for j in range(n + 1)]
            up = [at(q0, z0 + t + step - (.08 if not smooth_ else 0), j, jag[j]) for j in range(n + 1)]
            mid = [at(q0 + (q1 - q0) * .15, z(q0 + (q1 - q0) * .15) + t + step, j) for j in range(n + 1)]
            end = [at(q1, z1 + t, j) for j in range(n + 1)]
            far = 2 * math.pi * out / n
            v = -k * 1.6
            span = math.hypot(q0 - q1, z1 - z0)
            uv = lambda q, h: [self.spot(layer, far * j * (.55 + .45 * q / out), h) for j in range(n + 1)]
            col = [[shade_of(tint, tones[j] * f) for j in range(n + 1)] for f in (.70, 1, 1, 1)]
            self.rows([rim, up, mid, end], [uv(q0, v + drop), uv(q0, v), uv(q0, v - .15 * span), uv(q1, v - span)], None, col)
        if self.detail < 2:                      # below
            self.tint = shade_of(tint, .5)
            self.rows([ring(out - .1, z(out) + .0), ring(r - .4, z(r - .4))], [[self.spot(layer, j * 1.0, 0) for j in range(n + 1)], [self.spot(layer, j * 1.0, 1.4) for j in range(n + 1)]], flip=True)
        if top:
            self.use("fixed", (.05, .04, .04))
            self.poly([p for p in ring(top + .03, z(top) + (thick if not smooth_ else .12) - .08)[:-1]], "dark")
        elif not smooth_:                        # a knot of straw on the tip
            self.tint = shade_of(tint, .85)
            h = z(.02) + thick
            self.lathe(c, [(.55, h - .75), (.42, h - .1), (.16, h + .10), (.22, h + .45), (.02, h + .62)], kind, self.segments(9, 6, 4))
            if self.detail == 0:
                self.use("fixed", (.55, .42, .26))
                self.lathe(c, [(.20, h + .06), (.24, h + .12), (.20, h + .18)], "rope", 8)
        self.slot, self.tint = slot, tint
        return z(0) + (thick if not smooth_ else .1)

    def vault(self, x0, x1, y0, y1, eave, rise, axis="y", kind="thatch", over=.6, over_gable=.8, thick=.35, pointed=0.0, ribs=True, wood=(.46, .31, .19), gables=True, wall="planks", wall_tint=(.62, .44, .28)):
        """A barrel roof as in ancient India; `pointed` pulls its crown up."""
        slot, tint = self.slot, self.tint
        half_u, half_v = ((y1 - y0) / 2, (x1 - x0) / 2) if axis == "y" else ((x1 - x0) / 2, (y1 - y0) / 2)
        ux, vx = (Y, X) if axis == "y" else (X, Y)
        c = vec((x0 + x1) / 2, (y0 + y1) / 2, 0)
        n = self.segments(14, 8, 5)
        def arc(grow, extra=0.0):
            pts = []
            for i in range(n + 1):
                a = math.pi * i / n
                w = (half_v + over * abs(math.cos(a)) ** 3 + grow) * math.cos(a)
                h = (rise + grow) * math.sin(a) ** .85 + pointed * max(0, 1 - abs(math.cos(a)) * 2.6) ** 1.5
                pts.append(vx * w + Z * (eave + h - (over * .35 * abs(math.cos(a)) ** 6)))
            return pts
        outer, inner = arc(thick), arc(0.0)
        run = [0.0]
        for a, b in zip(outer, outer[1:]):
            run.append(run[-1] + float(np.linalg.norm(b - a)))
        far = half_u + over_gable
        m = max(1, round(2 * far / .7)) if self.detail == 0 else (3 if self.detail == 1 else 1)
        flip = (np.cross(outer[n // 2 + 1] - outer[n // 2], ux) @ Z) < 0
        def wide(k):                             # the gable ends stand out in the middle like the bow of a ship
            return 1.0
        rows, uvs, colours = [], [], []
        for j in range(m + 1):
            u = -far + 2 * far * j / m
            jag = self.chance(-.05, .05) if self.detail == 0 and kind in ("thatch", "reed") else 0
            rows.append([c + ux * u + p + Z * jag for p in outer])
            uvs.append([self.spot(kind if kind != "tiles" else "tiles", u, r - run[-1] / 2 if r < run[-1] / 2 else run[-1] / 2 - r) for r in run])
            colours.append([shade_of(tint, self.chance(.88, 1.08) if self.detail == 0 else 1)] * (n + 1))
        self.rows(rows, uvs, None, colours, flip=flip)
        self.use("fixed", wood)
        if self.detail < 2:
            self.rows([[c + ux * u + p for p in inner] for u in (-far, far)], [[self.spot("planks", r, u) for r in run] for u in (0, 2 * far)], flip=not flip)
        for side in (-1, 1):                     # edges
            e = [c + ux * side * far + p for p in outer], [c + ux * side * far + p for p in inner]
            self.rows([e[0], e[1]], [[self.spot("wood", r, o) for r in run] for o in (0, thick)], flip=(side > 0) == flip)
            if gables:
                self.use("fixed", wall_tint)
                g = [c + ux * side * half_u + p for p in inner]
                mid = c + ux * side * half_u
                pts = [q for q in g if q[2] >= eave - .01] if n > 6 else g
                pts = [mid + vx * half_v + Z * eave] + [q for q in g[1:-1]] + [mid - vx * half_v + Z * eave]
                self.poly(pts if (np.cross(pts[1] - pts[0], pts[-1] - pts[0]) @ (ux * side)) > 0 else pts[::-1], wall)
                self.use("fixed", wood)
        if ribs and self.detail == 0:
            count = max(2, round(2 * half_u / 1.6))
            for k in range(count + 1):
                u = -half_u + 2 * half_u * k / count
                for i in (0, n):
                    p = c + ux * u + inner[i] - Z * .10
                    self.bar(p - Z * .05, p + vx * (-1 if i == 0 else 1) * 1.0 + Z * .25, .13, .20, "wood")
        self.slot, self.tint = slot, tint
        return eave + rise + thick + pointed

    # Columns and beams -------------------------------------------------------------------------------------------------------------------

    def column(self, base, high, r, order="doric", tint=(.88, .84, .74), paint=None, strip="stone", second=None):
        """A column with base and capital. Orders: doric, ionic, corinthian, tuscan, lotus, papyrus, palm, persian, bell (India), wood, minoan, plain."""
        slot, old = self.slot, self.tint
        b = np.asarray(base, float)
        self.use("fixed", tint)
        d = self.detail
        fluted = {"doric": 20, "ionic": 22, "corinthian": 22, "persian": 24}.get(order, 0) if d == 0 else 0
        n = fluted * 2 if fluted and fluted * r < 24 else (self.segments(12, 8, 5))
        shape = (lambda k, a: 1.0 - (.055 if round(a / (2 * math.pi) * n) % 2 else 0)) if fluted and n == fluted * 2 else None
        z0, z1 = 0.0, high
        shaft = [(1.0, 0), (.985, .35), (.93, .7), (.84, 1)]
        ab = lambda size, low, thick, bev=0.0: self.block(b[0] - size, b[0] + size, b[1] - size, b[1] + size, b[2] + low, b[2] + low + thick, strip, "TBNESW")
        s = self.segments(14, 8, 5)
        if order in ("ionic", "corinthian", "tuscan"):
            ab(r * 1.42, 0, r * .30)
            if d < 2:
                self.lathe(b, [(r * 1.38, r * .30), (r * 1.44, r * .44), (r * 1.34, r * .58), (r * 1.14, r * .64), (r * 1.12, r * .76), (r * 1.26, r * .84), (r * 1.22, r * .96), (r * 1.02, r * 1.02)], strip, s)
            z0 = r * 1.0 if d < 2 else r * .3
        elif order == "persian":
            self.lathe(b, [(r * 1.55, 0), (r * 1.50, r * .9), (r * 1.18, r * 1.5), (r * 1.25, r * 1.62), (r * 1.05, r * 1.75)], strip, s, shape=(lambda k, a: 1 + .04 * math.cos(a * 12)) if d == 0 else None)
            z0 = r * 1.7
        elif order in ("lotus", "papyrus", "palm"):
            self.lathe(b, [(r * 1.55, 0), (r * 1.5, r * .30), (r * 1.2, r * .36)], strip, s)
            z0 = r * .34
        elif order == "bell":
            ab(r * 1.4, 0, r * .5)
            z0 = r * .5
        elif order == "minoan":
            self.lathe(b, [(r * 1.25, 0), (r * 1.25, r * .3), (r * .9, r * .32)], strip, s)
            z0 = r * .3
        elif order == "wood":
            self.block(b[0] - r * 1.5, b[0] + r * 1.5, b[1] - r * 1.5, b[1] + r * 1.5, b[2] - .3, b[2] + r * .9, "stone", taper=.05)
            z0 = r * .9
        cap = {"doric": 1.25, "tuscan": 1.0, "ionic": 1.05, "corinthian": 2.5, "lotus": 2.6, "papyrus": 2.8, "palm": 2.8, "persian": 4.4, "bell": 3.2, "minoan": 1.1, "wood": 1.1}.get(order, 0) * r
        top = z1 - cap
        if order in ("lotus", "papyrus"):
            shaft = [(.86, 0), (1.0, .12), (.98, .5), (.84, 1)]
            shape = (lambda k, a: 1 + .05 * abs(math.cos(a * 4))) if order == "papyrus" and d == 0 else None
            n = 24 if order == "papyrus" and d == 0 else n
        elif order == "minoan":
            shaft = [(.82, 0), (1.0, 1)]
        elif order == "wood":
            shaft = [(1.0, 0), (.95, 1)]
        if d == 2:
            shaft = [shaft[0], shaft[-1]]
        if paint and order in ("doric", "tuscan", "minoan") and paint.get("shaft"):
            self.use("fixed", paint["shaft"])
        self.lathe(b, [(r * f, z0 + (top - z0) * t) for f, t in shaft], "wood" if order == "wood" else strip, n, shape=shape)
        if paint and paint.get("low") and d < 2:     # a coloured lower third
            self.use("fixed", paint["low"])
            self.lathe(b, [(r * 1.03, z0), (r * 1.02, z0 + (top - z0) * .33), (r * .98, z0 + (top - z0) * .335)], strip, s)
        self.use("fixed", (paint or {}).get("capital", tint))
        e = r * shaft[-1][0]
        if order in ("doric", "tuscan", "minoan"):
            self.lathe(b, [(e, top - r * .12), (e * 1.07, top - r * .06), (e * 1.02, top), (e * 1.05, top + cap * .10), (r * 1.22, top + cap * .48), (r * 1.26, top + cap * .56)] if d < 2 else [(e, top), (r * 1.25, top + cap * .5)], strip, s)
            ab(r * 1.34, cap * .55 + top, cap * .45)
        elif order == "ionic":
            self.lathe(b, [(e, top), (r * 1.10, top + cap * .30), (r * 1.10, top + cap * .5)], strip, s)
            if d < 2:
                for x in (-1, 1):
                    self.lathe(b + vec(x * r * 1.02, -r * 1.05, top + cap * .36), [(r * .46, 0), (r * .36, r * 1.05), (r * .46, r * 2.1)], strip, self.segments(12, 7), up=Y)
                    for y, up in ((-1.05, -Y), (1.05, Y)):
                        c = b + vec(x * r * 1.02, r * y, top + cap * .36)
                        m = self.segments(12, 7)
                        side = [c + vec(math.cos(2 * math.pi * j / m), 0, math.sin(2 * math.pi * j / m)) * r * .46 for j in range(m)]
                        self.cap(side, strip, None, y < 0, bulge=r * .06)
            self.block(b[0] - r * 1.12, b[0] + r * 1.12, b[1] - r * 1.08, b[1] + r * 1.08, b[2] + top + cap * .46, b[2] + top + cap * .74, strip, "TBNESW")
            ab(r * 1.26, top + cap * .74, cap * .26)
        elif order in ("corinthian", "palm"):
            leaves = second or ((.40, .52, .26) if order == "palm" else tint)
            self.lathe(b, [(e, top - .02), (e * 1.02, top + cap * .5), (r * 1.18, top + cap * .84)], strip, s)
            if d < 2:
                m = 8 if d == 0 else 6
                self.use("fixed", leaves)
                for row, (low, high_, bend, turn_) in enumerate(((0, .48, .55, 0), (.18, .84, .75, .5)) if order == "corinthian" else ((0, .98, .85, 0),)):
                    for j in range(m):
                        a = 2 * math.pi * (j + turn_) / m
                        o = vec(math.cos(a), math.sin(a), 0)
                        t = vec(-math.sin(a), math.cos(a), 0)
                        pts = [(e * 1.02, low, .34), (e * 1.18, low + (high_ - low) * .55, .40), (e * 1.18 + r * bend * .30, low + (high_ - low) * .92, .30), (e * 1.18 + r * bend * .56, low + (high_ - low) * .84, .10)]
                        grid = [[b + o * q + t * side * w * r + Z * (top + cap * h) - o * (abs(side) * .07 * r) for side in (-1, 0, 1)] for q, h, w in pts]
                        uvs = [[self.spot("leaf", (h - low) * cap, side * w * r) for side in (-1, 0, 1)] for q, h, w in pts]
                        self.rows(grid, uvs, flip=False)
                        self.rows([[p - o * .03 for p in row_] for row_ in grid], uvs, flip=True)
                self.use("fixed", (paint or {}).get("capital", tint))
            ab(r * 1.36, top + cap * .86, cap * .14)
        elif order == "lotus":
            m = 16 if d == 0 else s
            self.lathe(b, [(e, top), (e * 1.02, top + cap * .2), (r * 1.10, top + cap * .55), (r * 1.62, top + cap * .84), (r * 1.60, top + cap * .88), (r * .8, top + cap * .88)], strip, m, shape=(lambda k, a: 1 + (.05 * math.cos(a * 8) if k in (2, 3, 4) else 0)) if d == 0 else None)
            if d < 2:
                self.use("fixed", second or (.18, .42, .40))
                self.lathe(b, [(e * 1.03, top + cap * .16), (r * 1.13, top + cap * .54), (r * 1.50, top + cap * .74)], "lotus", s)
            self.use("fixed", tint)
            ab(r * .92, top + cap * .88, cap * .12)
        elif order == "papyrus":
            self.lathe(b, [(e, top), (e * 1.02, top + cap * .06), (r * 1.10, top + cap * .24), (r * 1.02, top + cap * .6), (r * .78, top + cap * .86)], strip, n, shape=(lambda k, a: 1 + .06 * abs(math.cos(a * 4))) if d == 0 else None)
            if d < 2:
                self.use("fixed", second or (.60, .20, .12))
                for k in range(3):
                    self.lathe(b, [(e * 1.05, top - r * (.25 + .28 * k)), (e * 1.09, top - r * (.15 + .28 * k)), (e * 1.05, top - r * (.05 + .28 * k))], strip, s)
            self.use("fixed", tint)
            ab(r * .92, top + cap * .86, cap * .14)
        elif order == "persian":
            self.lathe(b, [(e, top), (e * 1.3, top + cap * .10), (e * 1.02, top + cap * .20), (e * 1.4, top + cap * .30), (e * .95, top + cap * .42), (e * .95, top + cap * .55)], strip, s)
            self.bulls(b + Z * (top + cap * .52), r * 1.05, tint, strip)
        elif order == "bell":
            self.lathe(b, [(e, top), (e * 1.12, top + cap * .05), (r * 1.45, top + cap * .16), (r * 1.25, top + cap * .38), (r * .85, top + cap * .52), (r * 1.02, top + cap * .56), (r * .9, top + cap * .62)], strip, 24 if d == 0 else s, shape=(lambda k, a: 1 + (.045 * abs(math.cos(a * 6)) if k in (2, 3) else 0)) if d == 0 else None)
            ab(r * 1.15, top + cap * .62, cap * .14)
            ab(r * 1.45, top + cap * .76, cap * .24)
        elif order == "wood":
            self.use("fixed", tint)
            self.bar(b + vec(-r * 3.4, 0, top + cap * .5), b + vec(r * 3.4, 0, top + cap * .5), r * 1.5, cap * .9, "wood", up=Z)
        self.slot, self.tint = slot, old

    def bulls(self, at, r, tint, strip="stone", axis=X):
        """The double bull that carries the beams of Persian halls."""
        self.use("fixed", tint)
        side = np.cross(Z, axis)
        for k in (-1, 1):
            a = axis * k
            n = self.segments(9, 6, 4)
            self.sweep([at + Z * r * .5, at + a * r * 1.1 + Z * r * .62, at + a * r * 1.75 + Z * r * 1.15, at + a * r * 1.9 + Z * r * 1.75], [r * .78, r * .80, r * .55, r * .46], strip, n, up=side)
            if self.detail < 2:
                h = at + a * r * 1.9 + Z * r * 1.9
                self.sweep([h - a * r * .3 + Z * r * .1, h + a * r * .45 - Z * r * .05, h + a * r * .95 - Z * r * .35], [r * .42, r * .36, r * .24], strip, n, up=side)
                self.sweep([at + a * r * 1.6 + Z * r * .25, at + a * r * 2.05 + Z * r * .02, at + a * r * 1.75 - Z * r * .12], [r * .24, r * .20, r * .17], strip, 6, up=side)
                for q in (-1, 1):
                    self.sweep([h + side * q * r * .25 + Z * r * .3, h + side * q * r * .62 + Z * r * .55, h + side * q * r * .60 + Z * r * .95], [r * .12, r * .10, r * .03], strip, 5, up=axis)
        self.block(at[0] - r * (1.0 if axis is X else .8), at[0] + r * (1.0 if axis is X else .8), at[1] - r * (.8 if axis is X else 1.0), at[1] + r * (.8 if axis is X else 1.0), at[2] + r * 1.0, at[2] + r * 2.35, strip)

    def beam_course(self, a, b, z, depth, layers, inside=True):
        """What lies on columns from a to b (x, y), left to right from outside. layers: (height, strip, slot/tint, out)."""
        a, b = vec(*a[:2], 0), vec(*b[:2], 0)
        d = unit(b - a)
        out = np.cross(d, Z)
        for high, strip, paint, reach in layers:
            self.use(*(paint if isinstance(paint, tuple) and isinstance(paint[0], str) else ("fixed", paint)))
            p, q = a - d * reach, b + d * reach
            half = depth / 2
            f0, f1 = p + out * (half + reach), q + out * (half + reach)
            b0, b1 = p - out * (half + reach * 0), q - out * (half + reach * 0)
            n = max(1, round(float(np.linalg.norm(f1 - f0)) / 3)) if self.detail == 0 else 1
            self.quad(f0 + Z * z, f1 + Z * z, f1 + Z * (z + high), f0 + Z * (z + high), strip, n)
            plain = strip if strip not in BAND else "stone"
            if self.detail < 2:
                self.poly([f1 + Z * z, f0 + Z * z, b0 + Z * z, b1 + Z * z], plain)
                self.poly([b1 + Z * z, b0 + Z * z, b0 + Z * (z + high), b1 + Z * (z + high)], plain) if inside else None
            self.poly([f0 + Z * (z + high), f1 + Z * (z + high), b1 + Z * (z + high), b0 + Z * (z + high)], plain)
            for e0, e1 in ((b0, f0), (f1, b1)):
                self.poly([e0 + Z * z, e1 + Z * z, e1 + Z * (z + high), e0 + Z * (z + high)], plain)
            z += high
        return z

    def dentils(self, a, b, z, out=.0, size=.22, gap=.22, high=.22, deep=.18, strip="stone"):
        if self.detail:
            return
        a, b = vec(*a[:2], z), vec(*b[:2], z)
        d = unit(b - a)
        n_ = np.cross(d, Z)
        n = int(float(np.linalg.norm(b - a)) / (size + gap))
        for i in range(n):
            c = a + (b - a) * (i + .5) / n + n_ * (out + deep / 2)
            self.bar(c - d * size / 2, c + d * size / 2, deep, high, strip, up=Z)

    def steps(self, x0, x1, y0, y1, z0, z1, side="S", strip="stone", cheeks=0.0, n=None):
        """A flight of stairs that climbs away from `side`; `cheeks` are the walls beside it."""
        n = n or max(2, round((z1 - z0) / .42))
        if self.detail == 2:
            n = 2 if n < 6 else 3
        elif self.detail == 1:
            n = max(2, n // 2)
        for i in range(n):
            f0, f1 = i / n, 1.0
            z = z0 + (z1 - z0) * (i + 1) / n
            low = z0 - 1.0 if i == 0 else z0 + (z1 - z0) * i / n - .02
            if side == "S":
                q = (x0, x1, y0 + (y1 - y0) * f0, y1)
            elif side == "N":
                q = (x0, x1, y0, y1 - (y1 - y0) * f0)
            elif side == "W":
                q = (x0 + (x1 - x0) * f0, x1, y0, y1)
            else:
                q = (x0, x1 - (x1 - x0) * f0, y0, y1)
            self.block(*q, low, z, strip, tint=shade_of(self.tint, self.chance(.94, 1.05)))
        if cheeks:
            for k in (0, 1):
                if side in "SN":
                    q = ((x0 - cheeks, x0) if k == 0 else (x1, x1 + cheeks)) + (y0, y1)
                else:
                    q = (x0, x1) + ((y0 - cheeks, y0) if k == 0 else (y1, y1 + cheeks))
                self.block(*q, z0 - 1.0, z1 + .25, strip)

    def crepis(self, x0, x1, y0, y1, z0, n=3, high=.45, tread=.5, strip="ashlar_fine"):
        """Steps all around, as under Greek temples; the upper edge is the given rectangle. Returns its height."""
        for i in range(n):
            o = tread * (n - 1 - i)
            self.block(x0 - o, x1 + o, y0 - o, y1 + o, (z0 + high * i - .02) if i else z0 - 1.5, z0 + high * (i + 1), strip, cap_strip="stone", bevel=.03, split=4 if self.detail == 0 and i == n - 1 else 1)
        return z0 + high * n

    # Battlements ------------------------------------------------------------------------------------------------------------------------------

    def merlons(self, a, b, z, kind="square", wide=1.1, high=1.1, gap=.8, thick=.5, strip="ashlar", tint=None, start=True):
        """Teeth of a wall from a to b (x, y), left to right from outside; the outer faces lie on the line.
        square, capped, round, steps (Persia), swallow, point, planks."""
        if tint:
            self.use("fixed", tint)
        slot, old = self.slot, self.tint
        a, b = vec(*a[:2], z), vec(*b[:2], z)
        length = float(np.linalg.norm(b - a))
        d = (b - a) / length
        out = np.cross(d, Z)
        n = max(1, round((length + gap) / (wide + gap)))
        gap_ = (length - n * wide) / max(n - 1, 1) if n > 1 else 0
        for i in range(n):
            s = i * (wide + gap_) if n > 1 else (length - wide) / 2
            p = a + d * s
            self.slot, self.tint = slot, shade_of(old, self.chance(.93, 1.06))
            outline = {"square": [(0, 0), (1, 0), (1, 1), (0, 1)], "capped": [(0, 0), (1, 0), (1, 1), (0, 1)],
                       "round": [(0, 0), (1, 0), (1, .55), (.93, .78), (.75, .95), (.5, 1), (.25, .95), (.07, .78), (0, .55)],
                       "steps": [(0, 0), (1, 0), (1, .36), (.82, .36), (.82, .68), (.64, .68), (.64, 1), (.36, 1), (.36, .68), (.18, .68), (.18, .36), (0, .36)],
                       "swallow": [(0, 0), (1, 0), (1, 1), (.5, .62), (0, 1)], "point": [(0, 0), (1, 0), (1, .62), (.5, 1), (0, .62)]}[kind]
            if self.detail == 2 and kind == "round":
                outline = [(0, 0), (1, 0), (1, .6), (.5, 1), (0, .6)]
            front = [p + d * x * wide + Z * y * high for x, y in outline]
            back = [q - out * thick for q in front]
            if kind == "steps":                  # not convex: three bricks on top of each other
                for (x0, x1, y0, y1) in ((0, 1, 0, .36), (.18, .82, .36, .68), (.36, .64, .68, 1)):
                    f = [p + d * x * wide + Z * y * high for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
                    g = [q - out * thick for q in f]
                    self.poly(f, strip), self.poly(g[::-1], strip)
                    for k in (1, 2, 3):
                        m = (k + 1) % 4
                        self.poly([f[k], g[k], g[m], f[m]], strip)
                continue
            if kind == "swallow":
                self.poly([front[0], front[1], front[2], front[3]], strip), self.poly([front[0], front[3], front[4]], strip)
                self.poly([back[1], back[0], back[3], back[2]], strip), self.poly([back[0], back[4], back[3]], strip)
            else:
                self.poly(front, strip), self.poly(back[::-1], strip)
            for k in range(1, len(front)):
                m = (k + 1) % len(front)
                self.poly([front[k], back[k], back[m], front[m]], strip)
            if kind == "capped" and self.detail < 2:
                q = p + d * wide / 2 - out * thick / 2 + Z * (high + .06)
                self.bar(q - d * (wide / 2 + .08), q + d * (wide / 2 + .08), thick + .18, .14, "stone", up=Z)
        self.slot, self.tint = slot, old

    # Cloth ------------------------------------------------------------------------------------------------------------------------------------

    def cloth(self, origin, along, width, drop, folds=7, strip="linen", band=None, deep=.05):
        """A textile that hangs down from a rod; seen from both sides."""
        along = unit(np.asarray(along, float))
        out = np.cross(along, Z)
        k = folds if self.detail == 0 else (2 if self.detail == 1 else 1)
        rows, uvs = [], []
        phase = self.chance(0, 6)
        levels = (0, .5, 1) if self.detail == 0 else (0, 1)
        for t in levels:
            rows.append([np.asarray(origin, float) + along * width * i / k - Z * drop * t + out * (deep * math.sin(i * 2.1 + phase) * (.3 + t) + .02) for i in range(k + 1)])
            uvs.append([self.spot(strip, width * i / k, drop * t) for i in range(k + 1)])
        self.rows(rows, uvs, flip=True)
        self.rows([[p - out * .02 for p in row] for row in rows], uvs)
        if band and self.detail == 0:
            slot, tint = self.slot, self.tint
            self.use("fixed", (1, 1, 1))
            for z0, z1 in ((.86, .96),):
                row = lambda t: [np.asarray(origin, float) + along * width * i / k - Z * drop * t + out * (deep * math.sin(i * 2.1 + phase) * (.3 + t) + .035) for i in range(k + 1)]
                self.rows([row(z0), row(z1)], [[self.spot(band, width * i / k, v) for i in range(k + 1)] for v in (0, 1)], flip=True)
            self.slot, self.tint = slot, tint

    def awning(self, origin, along, width, depth, drop, folds=None, posts=True, fringe=.32, ground=0.0, stripes=None):
        """A sun sail that hangs from a wall and stands on two posts."""
        along = unit(np.asarray(along, float))
        out = np.cross(along, Z)
        slot, tint = self.slot, self.tint
        k = folds or max(4, round(width / .45))
        if self.detail:
            k = 2 if self.detail == 1 else 1
        o = np.asarray(origin, float)
        levels = (0, .25, .5, .75, 1) if self.detail == 0 else ((0, .5, 1) if self.detail == 1 else (0, 1))
        rows, uvs, colours = [], [], []
        for t in levels:
            sag = -.24 * math.sin(math.pi * t)
            rows.append([o + along * width * i / k + out * depth * t + Z * (-drop * t + (sag - (.05 * (i % 2) if self.detail == 0 else 0)) * (1 if 0 < t < 1 else .4)) for i in range(k + 1)])
            uvs.append([self.spot("linen", width * i / k, depth * t) for i in range(k + 1)])
        self.rows(rows, uvs, flip=True)
        self.rows([[p - Z * .025 for p in row] for row in rows], uvs)
        if stripes and self.detail < 2:          # light stripes sewn on
            self.use("fixed", stripes)
            for i in range(1, k, 2):
                self.rows([[row[i] + Z * .012, (row[i + 1] if i + 1 <= k else row[i]) + Z * .012] for row in rows], [[self.spot("linen", 0, depth * t), self.spot("linen", .4, depth * t)] for t in levels], flip=True)
            self.slot, self.tint = slot, tint
        if fringe:
            self.cloth(rows[-1][0] + Z * .02, along, width, fringe, folds=k, deep=.03)
        if posts:
            self.use("fixed", (.56, .40, .25))
            for s in (.08, width - .08):
                tip = o + along * s + out * depth - Z * (drop + .03)
                foot = vec(tip[0], tip[1], ground - .1) + along * self.chance(-.05, .05)
                self.pole(foot, tip, .065, .055, "wood", self.segments(6, 4, 3))
        self.slot, self.tint = slot, tint

    def flag(self, foot, high, size=(2.4, 1.5), turn_=20.0, pole=(.52, .36, .22), tip="ball", cloth="player", swallow=False, part=0, hang=False, emblem=None, stripes=None, r=.075):
        """A pole with a cloth that waves. `hang`: a banner on a cross bar instead."""
        foot = np.asarray(foot, float)
        slot, tint, old = self.slot, self.tint, self.part
        self.part = part
        self.use("fixed", pole)
        self.pole(foot - Z * .3, foot + Z * high, r, r * .75, "wood", self.segments(7, 5, 3))
        self.use("fixed", (.86, .64, .28))
        if self.detail < 2:
            if tip == "ball":
                self.ball(foot + Z * (high + r), r * 1.9, "bronze", sides=self.segments(8, 5))
            elif tip == "spear":
                self.lathe(foot + Z * high, [(r * .8, 0), (r * 1.7, r * 2.5), (.01, r * 7)], "bronze", 4)
        a = math.radians(turn_)
        d = vec(math.cos(a), math.sin(a), 0)
        w, h = size
        k = 8 if self.detail == 0 else (4 if self.detail == 1 else 2)
        base = foot + Z * (high - .12)
        phase = int(self.chance(0, 255))
        # Godot turns z of Blender to -y, so the way of the waves is given as an angle in the plane of the ground.
        across = math.atan2(-d[1], d[0]) if False else a
        way = int((((math.atan2(d[1], -d[0]) if False else a) / (2 * math.pi)) % 1) * 255)
        if hang:
            self.use("fixed", pole)
            self.bar(base - d * w * .55, base + d * w * .55, .09, .09, "wood")
            self.use(cloth if isinstance(cloth, str) else "fixed", None if isinstance(cloth, str) else cloth)
            top = base - Z * .05
            self.sway = lambda p: (1, int(min(max((top[2] - p[2]) / h, 0), 1) ** 1.2 * 90), phase, way)
            rows = [[top - d * w / 2 + d * w * i / 3 - Z * h * t for i in range(4)] for t in np.linspace(0, 1, 5)]
            uvs = [[self.spot("linen", w * i / 3, h * t) for i in range(4)] for t in np.linspace(0, 1, 5)]
            self.rows(rows, uvs, flip=True), self.rows([[p + np.cross(d, Z) * -.015 for p in row] for row in rows], uvs)
            if emblem is not None and self.detail < 2:
                self.emblem = emblem
                self.use("player")
                q = min(w, h) * .42
                for side in (1, -1):
                    c, x = top - Z * h * .48 + np.cross(d, Z) * (.02 if side > 0 else -.035), d * side
                    m = 14 if self.detail == 0 else 8
                    ids = [self.corner(c + x * math.cos(2 * math.pi * i / m) * q + Z * math.sin(2 * math.pi * i / m) * q, (.5 + .49 * math.cos(2 * math.pi * i / m), .5 - .49 * math.sin(2 * math.pi * i / m))) for i in range(m)]
                    self.face(*ids)
                    self.group += 1
        else:
            self.use(cloth if isinstance(cloth, str) else "fixed", None if isinstance(cloth, str) else cloth)
            self.sway = lambda p: (1, int(min(max(float((p - base) @ d) / w, 0), 1) * 255), phase, way)
            rows = []
            for t in (0, .5, 1):
                row = []
                for i in range(k + 1):
                    s = i / k
                    f = 1.0 if not swallow else 1.0
                    end = 1.0 - (.28 * (1 - abs(2 * t - 1)) if swallow else 0)
                    row.append(base + d * w * s * end - Z * h * (t * (1 - .12 * s) + .06 * s))
                rows.append(row)
            uvs = [[self.spot("linen", w * i / k, h * t) for i in range(k + 1)] for t in (0, .5, 1)]
            self.rows(rows, uvs, flip=True)
            self.rows([[p - np.cross(d, Z) * .015 for p in row] for row in rows], uvs)
        self.sway, self.part = None, old
        self.slot, self.tint = slot, tint

    # Plants on and around houses -------------------------------------------------------------------------------------------------------------------

    def leaf(self, base, direction, facing, size, tint):
        side = np.cross(direction, facing)
        k = float(np.linalg.norm(side))
        if k < 1e-6:
            return
        side = side / k * size * .36
        fold = unit(facing) * size * .10
        u, v = self.chance(0, 12), self.chance(0, 12)
        p = [base, base + direction * size * .45 + side + fold, base + direction * size, base + direction * size * .45 - side + fold]
        ids = [self.corner(q, self.spot("leaf", u + a * size, v + b * size), None, tint) for q, a, b in zip(p, (0, .45, 1, .45), (0, .36, 0, -.36))]
        self.face(*ids)
        self.group += 1

    GREENS = [(.36, .50, .20), (.30, .44, .18), (.44, .56, .24), (.26, .40, .20), (.50, .58, .28)]
    BLOSSOMS = [(.84, .22, .34), (.92, .54, .62), (.94, .90, .84), (.90, .70, .24), (.62, .30, .62)]

    def bush(self, centre, radius, count, blossom=.2, flat=1.0, size=None, greens=None, blossoms=None):
        """A cluster of single leaves; with the wind in them."""
        slot, tint = self.slot, self.tint
        self.use("fixed")
        greens, blossoms = greens or self.GREENS, blossoms or [self.BLOSSOMS[int(self.chance(0, len(self.BLOSSOMS)))]]
        count = max(4, int(count * (1, .30, .10)[self.detail]))
        grow = (1, 1.75, 2.8)[self.detail]
        phase = int(self.chance(0, 255))
        c = np.asarray(centre, float)
        self.sway = lambda p: (2, 60, phase, 0)
        rng = self.rng
        for _ in range(count):
            z, a = rng.uniform(-1, 1), rng.uniform(0, 2 * math.pi)
            q = math.sqrt(1 - z * z)
            out = vec(q * math.cos(a), q * math.sin(a), abs(z) if rng.random() < .7 else z)
            spot = c + out * (1, 1, flat) * radius * rng.uniform(.55, 1.0)
            z, a = rng.uniform(-1, 1), rng.uniform(0, 2 * math.pi)
            q = math.sqrt(1 - z * z)
            drift = unit(vec(q * math.cos(a), q * math.sin(a), z) + out * .6 - Z * .2)
            colour = blossoms[int(rng.integers(len(blossoms)))] if rng.random() < blossom else greens[int(rng.integers(len(greens)))]
            self.leaf(spot, unit(drift - out * (drift @ out) * .6), out + Z * .4, (size or float(np.mean(radius)) * .75) * rng.uniform(.7, 1.2) * grow, shade_of(colour, rng.uniform(.8, 1.2)))
        self.sway = None
        self.slot, self.tint = slot, tint

    def climber(self, origin, along, height, stems=4, spread=1.2, blossom=.2, leaves=4, greens=None):
        """A plant that grows up a wall."""
        slot, tint = self.slot, self.tint
        along = unit(np.asarray(along, float))
        normal = np.cross(along, Z)
        o = np.asarray(origin, float)
        colour = self.BLOSSOMS[int(self.chance(0, len(self.BLOSSOMS)))]
        greens = greens or self.GREENS
        each, grow = ((leaves, 1), (1, 2.0), (1, 2.6))[self.detail]
        for _ in range(stems if self.detail < 2 else max(1, stems // 2)):
            s, z, lean = self.chance(-.2, .2), 0.0, self.chance(-1, 1) * spread / height
            top = height * self.chance(.6, 1.0)
            while z < top:
                a = o + along * s + Z * z + normal * .05
                s, z = s + (lean + self.chance(-.5, .5)) * .36, z + (.36 if self.detail < 2 else .8)
                b = o + along * s + Z * z + normal * .05
                if z < top * .6 and self.detail == 0:
                    self.use("fixed", (.42, .32, .22))
                    self.bar(a, b, .05, .05, "wood", ends=False)
                self.use("fixed")
                for _ in range(each):
                    spot = b + along * self.chance(-.38, .38) + Z * self.chance(-.28, .28) + normal * self.chance(.02, .15)
                    down = unit(along * self.chance(-.9, .9) - Z * self.chance(.2, 1.0) + normal * .25)
                    c = colour if self.chance() < blossom else greens[int(self.chance(0, len(greens)))]
                    self.leaf(spot, down, normal + Z * .5 + along * self.chance(-.4, .4), self.chance(.24, .38) * grow, shade_of(c, self.chance(.8, 1.2)))
        self.slot, self.tint = slot, tint
