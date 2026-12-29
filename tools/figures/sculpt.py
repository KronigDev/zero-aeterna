"""Models animals in clay: tubes, balls and cuts melt into one skin that is kept as distances on a grid.

Everything is given in metres as (x to the side, y forward, z up) and is alike on both sides. A second, finer grid lies around
the head and the feet, so that eyelids, nostrils and toes come out clearly.
"""
import math

import numpy as np

V = lambda *v: np.array(v, float)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def spline(rows, steps):
    """A smooth line through all rows of numbers; the first three are a place, stations may lie near or far from each other."""
    rows = np.asarray(rows, float)
    if len(rows) < 3:
        return np.array([rows[0] + (rows[-1] - rows[0]) * i / steps for i in range(steps + 1)]) if len(rows) == 2 else rows
    long = np.maximum(np.linalg.norm(np.diff(rows[:, :3], axis=0), axis=1), 1e-6)
    slope = np.diff(rows, axis=0) / long[:, None]
    lean = np.empty_like(rows)
    lean[1:-1] = (slope[:-1] * long[1:, None] + slope[1:] * long[:-1, None]) / (long[:-1] + long[1:])[:, None]
    lean[0], lean[-1] = 1.5 * slope[0] - .5 * lean[1], 1.5 * slope[-1] - .5 * lean[-2]
    out = []
    for i in range(len(long)):
        for k in range(steps):
            t = k / steps
            a, b = rows[i], rows[i + 1]
            out.append((1 + 2 * t) * (1 - t) ** 2 * a + t * (1 - t) ** 2 * long[i] * lean[i] + t * t * (3 - 2 * t) * b + t * t * (t - 1) * long[i] * lean[i + 1])
    return np.array(out + [rows[-1]])


class Line:
    """The straight line of a head from the top of the skull to the tip of the nose; places are shares of its length."""

    def __init__(self, back, tip):
        self.a, self.c = V(*back), V(*tip)
        self.L = float(np.linalg.norm(self.c - self.a))
        self.d = (self.c - self.a) / self.L
        self.up = V(-self.d[1], self.d[0])

    def __call__(self, t, u=0.0, x=0.0):
        p = self.a + (self.d * t + self.up * u) * self.L
        return V(x * self.L, p[0], p[1])

    def of(self, y, z):
        """Shares (along, up) of places given in metres."""
        q = np.stack((y - self.a[0], z - self.a[1]), axis=-1)
        return q @ self.d / self.L, q @ self.up / self.L


class Clay:
    def __init__(self, scale=(1.0, 1.0, 1.0)):
        self.scale = V(*scale)      # to the side, along, up
        self.ops = []
        self.fine = False
        self.boxes = []
        self.eyes = []              # (centre, radius, way it looks, picture)
        self.line = None
        self.marks = []             # what the painter wants to find again: (name, places, radius) or (name, centre, radii, ways)

    # Shapes ------------------------------------------------------------------------------------------------------------

    def _add(self, distance, low, high, k, cut):
        self.ops.append((distance, np.asarray(low, float), np.asarray(high, float), k * float(np.cbrt(self.scale.prod())), cut, self.fine))

    def tube(self, stations, k=.02, cut=False, steps=4, cap=1.0, straight=None):
        """Along a line: (place, front or top radius, back or lower radius, half width[, exponent above, exponent below]).
        Going forwards the first radius points up, going downwards it points to the front. With `straight` all slices stand
        upright on that way, however the line between them bends."""
        rows = []
        for st in stations:
            p = np.asarray(st[0], float)
            if len(p) == 2:
                p = V(0, *p)
            n = st[4] if len(st) > 4 else 2.0
            rows.append((*p, *st[1:4], n, st[5] if len(st) > 5 else n))
        rows = np.array(rows)
        gone = rows[-1, :3] - rows[0, :3]
        if gone[1] < 0 and abs(gone[1]) > abs(gone[2]):         # lines along the body always run forwards, so that up stays up
            rows = rows[::-1]
        rows = spline(rows, steps)
        rows[:, 3:6] = np.maximum(rows[:, 3:6], 6e-4)
        rows[:, :3] *= self.scale
        way = np.gradient(rows[:, :3], axis=0)
        way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
        if straight is not None:
            way[:] = unit(np.asarray(straight, float) * self.scale)
        else:                       # where a thick piece bends sharply, its slices must not cross inside it
            gaps = np.maximum(np.linalg.norm(np.diff(rows[:, :3], axis=0), axis=1), 1e-6)
            thick = np.maximum(rows[:-1, 3:6].max(axis=1), rows[1:, 3:6].max(axis=1))
            whole = unit(way.sum(axis=0))
            for _ in range(200):
                if (np.linalg.norm(np.diff(way, axis=0), axis=1) * thick / gaps).max() < .80:
                    break
                near = np.vstack((way[:1], way, way[-1:]))
                way = near[:-2] * .3 + near[2:] * .3 + way * .4 + whole * .02
                way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
        # Radii follow the scale of the direction in which they point.
        lift = np.cross(V(1, 0, 0), way)
        lift /= np.maximum(np.linalg.norm(lift, axis=1), 1e-9)[:, None]
        stretch = np.sqrt((lift[:, 1] * self.scale[1]) ** 2 + (lift[:, 2] * self.scale[2]) ** 2)
        rows[:, 3] *= stretch
        rows[:, 4] *= stretch
        rows[:, 5] *= self.scale[0]
        # A frame at every station; neighbours share it, so that the skin runs on without rings.
        sides, across = [], np.abs(way[:, 0]).max() > .8        # a line across the body carries its first frame along
        for d in way:
            s = V(1, 0, 0) - d * d[0]
            if across:
                s = sides[-1] - d * (d @ sides[-1]) if sides else np.cross(d, V(0, .3, 1))
            sides.append(unit(s if np.linalg.norm(s) > 1e-6 else V(0, 1, 0)))
        sides = np.array(sides)
        frames = [(way[i], sides[i], np.cross(sides[i], way[i])) for i in range(len(rows))]
        last = len(rows) - 2
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            r = max(a[3:6].max(), b[3:6].max())
            low, high = np.minimum(a[:3], b[:3]) - r, np.maximum(a[:3], b[:3]) + r
            self._add(self._segment(a, b, frames[i], frames[i + 1], cap if i == 0 else None, cap if i == last else None), low, high, k, cut)
        self._group(len(rows) - 1)

    def _group(self, n):
        """The last n pieces belong to one shape: among themselves they only touch, then they melt with the rest."""
        parts = self.ops[-n:]
        del self.ops[-n:]
        self.ops.append(([(p[0], p[1], p[2]) for p in parts], np.min([p[1] for p in parts], axis=0), np.max([p[2] for p in parts], axis=0), *parts[0][3:]))

    @staticmethod
    def _segment(a, b, fa, fb, first, second):
        """Between two stations; without a cap it says nothing about places before or behind them."""
        plain = max(abs(a[6:8] - 2).max(), abs(b[6:8] - 2).max()) < .02
        # Plain numbers keep the grids small (float32).
        (da, sa, ua), (db, sb, ub) = ([v.tolist() for v in f] for f in (fa, fb))
        a, b = a.tolist(), b.tolist()
        ra, rb, na, nb = a[3:6], b[3:6], a[6:8], b[6:8]
        def distance(x, y, z):
            q = [x - a[0], y - a[1], z - a[2]]
            ha = q[0] * da[0] + q[1] * da[1] + q[2] * da[2]
            hb = (b[0] - x) * db[0] + (b[1] - y) * db[1] + (b[2] - z) * db[2]
            total = ha + hb
            t = np.clip(np.where(total > 1e-6, ha / np.maximum(total, 1e-6), ha > hb), 0, 1).astype(np.float32)
            q = [v - (b[i] - a[i]) * t for i, v in enumerate(q)]
            side = sum(v * (sa[i] + (sb[i] - sa[i]) * t) for i, v in enumerate(q))
            up = sum(v * (ua[i] + (ub[i] - ua[i]) * t) for i, v in enumerate(q))
            rest = np.minimum(ha, 0) + np.maximum(-hb, 0)
            r1, r2, w = (ra[i] + (rb[i] - ra[i]) * t for i in range(3))
            h = np.where(up > 0, r1, r2)
            end = np.minimum(w, h) * np.where(ha < 0, first or 1, second or 1)
            if plain:
                m = np.sqrt((side / w) ** 2 + (up / h) ** 2 + (rest / end) ** 2)
            else:
                n = np.where(up > 0, na[0] + (nb[0] - na[0]) * t, na[1] + (nb[1] - na[1]) * t)
                flat = (np.abs(side / w) ** n + np.abs(up / h) ** n) ** (1 / n)
                m = np.sqrt(flat ** 2 + (rest / end) ** 2)
            far = np.sqrt(side ** 2 + up ** 2 + rest ** 2)
            out = np.where(m > .03, far * (1 - 1 / np.maximum(m, .03)), -np.minimum(w, h))
            if first is None:
                out = np.where(ha < -3e-4, 99.0, out)
            if second is None:
                out = np.where(hb < -3e-4, 99.0, out)
            return out.astype(np.float32)
        return distance

    def mark(self, name, points, radius):
        self.marks.append((name, np.asarray(points, float) * self.scale, radius * float(np.cbrt(self.scale.prod()))))

    def ball(self, centre, radii, k=.02, tilt=0.0, spin=0.0, cut=False, mark=None):
        """An egg; `radii` to the side, forward and up; `tilt` lifts its front, `spin` turns its front outwards (degrees)."""
        c = np.asarray(centre, float) * self.scale
        r = (np.full(3, float(radii)) if np.isscalar(radii) else np.asarray(radii, float)) * self.scale
        a, b = math.radians(tilt), math.radians(spin)
        forward = V(math.sin(b) * math.cos(a), math.cos(b) * math.cos(a), math.sin(a))
        side = unit(np.cross(forward, V(0, 0, 1)))
        up = np.cross(side, forward)
        ways, radii, middle = [w.tolist() for w in (side, forward, up)], r.tolist(), c.tolist()
        def distance(x, y, z):
            qx, qy, qz = x - middle[0], y - middle[1], z - middle[2]
            p = [qx * w[0] + qy * w[1] + qz * w[2] for w in ways]
            m = np.sqrt(sum((v / q) ** 2 for v, q in zip(p, radii)))
            g = np.sqrt(sum((v / q ** 2) ** 2 for v, q in zip(p, radii)))
            return np.where(m > 1e-3, m * (m - 1) / np.maximum(g, 1e-6), -min(radii)).astype(np.float32)
        if mark:
            self.marks.append((mark, c, r, np.array((side, forward, up))))
        big = np.abs(np.stack((side * r[0], forward * r[1], up * r[2]))).sum(axis=0)
        self._add(distance, c - big, c + big, k, cut)

    def at(self, p):
        """Distances of places (rows of metres before the scale) to what has been formed so far."""
        x, y, z = (np.asarray(p, float) * self.scale).T.astype(np.float32)
        total = np.full(len(x), 9.0, np.float32)
        for distance, _, _, k, cut, _ in self.ops:
            for sign in (1, -1):        # both sides of the animal, for places near the middle
                xx = x * sign
                new = np.min([f(xx, y, z) for f, _, _ in distance], axis=0) if isinstance(distance, list) else distance(xx, y, z)
                new = -new if cut else new
                h = np.maximum(k - np.abs(total - new), 0) / k
                total = np.maximum(total, new) + h * h * k * .25 if cut else np.minimum(total, new) - h * h * k * .25
                if sign == 1 and np.abs(x).min() > .02:
                    break
        return total

    def surface(self, start, way, reach=.6, steps=160):
        """Where the skin lies on the way from a place inside."""
        start, way = np.asarray(start, float), unit(way)
        s = np.linspace(0, reach, steps)
        d = self.at(start + s[:, None] * way)
        out = np.nonzero((d[:-1] < 0) & (d[1:] >= 0))[0]
        if not len(out):
            return start
        i = out[-1]
        return start + way * (s[i] + (s[i + 1] - s[i]) * d[i] / (d[i] - d[i + 1]))

    def cut(self, centre, radii, k=.01, tilt=0.0, spin=0.0):
        self.ball(centre, radii, k, tilt, spin, True)

    def groove(self, points, radius, k=.01, steps=5):
        """`radius`: one number, or (in the middle, at both ends)."""
        n = len(points) - 1
        if isinstance(radius, tuple):       # (deepest, at the ends)
            radius = [radius[1] + (radius[0] - radius[1]) * math.sin(math.pi * i / n) for i in range(n + 1)]
        rows = radius if isinstance(radius, list) else [radius] * (n + 1)
        self.tube([(p, w, w, w) for p, w in zip(points, rows)], k, True, steps)

    def ground(self, k=.006, reach=.10):
        """Everything that stands on the ground is flat below."""
        self._add(lambda x, y, z: (z + 0 * x + 0 * y).astype(np.float32), V(-9, -9, -reach), V(9, 9, reach), k, "plane")

    # The head and other places with small parts --------------------------------------------------------------------------

    def detail(self, low, high, times=2.4):
        self.boxes.append((np.asarray(low, float) * self.scale, np.asarray(high, float) * self.scale, times))

    def eye(self, centre, radius, look, picture, lids=1.0, lid=.30, k=.35, slant=0.0, open_=.62):
        """A socket with lids; the eyeball itself becomes a piece of its own. `look`: way (to the side, forward, up)."""
        c, r = np.asarray(centre, float), float(radius)
        n = unit(look)
        # To the side of the look: the line between the corners of the eye.
        along = unit(np.cross(V(0, 0, 1), n) if abs(n[2]) < .95 else V(0, 1, 0))
        if along[1] < 0:
            along = -along
        up = unit(np.cross(n, along))
        if up[2] < 0:
            up = -up
        a = math.radians(slant)
        along, up = along * math.cos(a) - up * math.sin(a), up * math.cos(a) + along * math.sin(a)
        self.ball(c - n * r * .55, r * 1.55, k=r * .9)
        self.ball(c, r * 1.02, k=r * .22, cut=True)
        for sign, high in ((1, open_), (-1, open_ * .72)):
            arc = []
            for i in range(7):
                t = i / 6 * 2 - 1
                p = along * t * 1.14 + up * sign * high * (1 - t * t) + n * math.sqrt(max(1.18 - (t * 1.14) ** 2 * .62 - (high * (1 - t * t)) ** 2, .05))
                arc.append((c + p * r, *((r * lid * (1.0 if sign > 0 else .72) * (.75 + .25 * (1 - t * t)) * lids,) * 3)))
            self.tube(arc, k=r * .16, steps=2)
        self.eyes.append((c * self.scale, r * float(np.cbrt(self.scale.prod())), n, along, picture))


class Field:
    """Distances to the skin on a grid; half of the animal is worked out, the other half is its mirror picture."""

    def __init__(self, clay, voxel, low, high, reach):
        self.v = voxel
        n = np.ceil((high - low) / voxel).astype(int) + 1
        half = int(math.ceil(max(abs(low[0]), abs(high[0])) / voxel)) + 1
        self.low = V(-(half - .5) * voxel, low[1], low[2])
        x = (np.arange(half) + .5) * voxel
        y, z = low[1] + np.arange(n[1]) * voxel, low[2] + np.arange(n[2]) * voxel
        total = np.full((half, n[1], n[2]), reach * 4, np.float32)
        def window(lo, hi, more):
            a = np.array((np.searchsorted(x, lo[0] - more), np.searchsorted(y, lo[1] - more), np.searchsorted(z, lo[2] - more)))
            b = np.array((np.searchsorted(x, hi[0] + more), np.searchsorted(y, hi[1] + more), np.searchsorted(z, hi[2] + more)))
            return a, b
        axes = lambda a, b: (x[a[0]:b[0], None, None].astype(np.float32), y[None, a[1]:b[1], None].astype(np.float32), z[None, None, a[2]:b[2]].astype(np.float32))
        for distance, lo, hi, k, cut, _ in clay.ops:
            more = max(k * 1.2, reach) if not cut else k * 1.2 + 2 * voxel
            a, b = window(lo, hi, more)
            if (b <= a).any():
                continue
            part = (slice(a[0], b[0]), slice(a[1], b[1]), slice(a[2], b[2]))
            old = total[part]
            if isinstance(distance, list):
                new = np.full(old.shape, reach * 4, np.float32)
                for f, lo1, hi1 in distance:
                    c, d = window(lo1, hi1, more)
                    c, d = np.maximum(c, a), np.minimum(d, b)
                    if (d <= c).any():
                        continue
                    own = tuple(slice(c[i] - a[i], d[i] - a[i]) for i in range(3))
                    new[own] = np.minimum(new[own], f(*axes(c, d)))
            else:
                new = np.broadcast_to(distance(*axes(a, b)), old.shape)
            k = max(k, 1e-5)
            if cut:
                new = -new
                h = np.maximum(k - np.abs(old - new), 0) / k
                total[part] = np.maximum(old, new) + h * h * k * .25
            else:
                h = np.maximum(k - np.abs(old - new), 0) / k
                total[part] = np.minimum(old, new) - h * h * k * .25
        self.values = np.concatenate((total[::-1], total), axis=0)
        self.high = self.low + (np.array(self.values.shape) - 1) * voxel

    def inside(self, p, margin=2):
        return ((p > self.low + margin * self.v) & (p < self.high - margin * self.v)).all(axis=1)

    def sample(self, p):
        q = (p - self.low) / self.v
        i = np.clip(np.floor(q).astype(np.int64), 0, np.array(self.values.shape) - 2)
        t = np.clip(q - i, 0, 1)
        shape = self.values.shape
        flat = self.values.reshape(-1)
        at = (i[:, 0] * shape[1] + i[:, 1]) * shape[2] + i[:, 2]
        out = 0.0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                    out = out + w * flat[at + (a * shape[1] + b) * shape[2] + c]
        return out
