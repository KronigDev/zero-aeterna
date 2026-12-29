"""What animals have besides their skin: ears, manes, horns, wings and fins, and what people put on them."""
import math

import numpy as np

from beasts import BONE, KINDS, UNITS
from mesh import Part
from rig import frame, place, turn, unit, vec
from sculpt import spline

EXTRAS = {}        # name of the kind -> {name of the piece: function of (tools, detail)}
BONE_WHITE = (.90, .84, .70)


class Tools:
    """Places on an animal in metres; `flesh` knows its skin."""

    def __init__(self, b, flesh):
        self.b, self.flesh = b, flesh
        self.k = UNITS * b.size
        self.line = flesh.clay.line
        self.head = [self.at(t, u) for t, u in ((0, -.17), (.33, -.18), (.66, -.16), (1.0, -.15))]
        self.cache = {}

    def at(self, t, u=0.0, x=0.0):
        """A place given as shares of the head: along it, above its line, to the side."""
        return self.line(t, u, x) * (1, -1, 1)

    def on_head(self, t, x=0.0, up=0.0, forward=0.0):
        """A place on the middle of the head (0 back, 1 nose), moved to the side, upwards and forwards."""
        t *= len(self.head) - 1
        i = min(int(t), len(self.head) - 2)
        p = self.head[i] + (self.head[i + 1] - self.head[i]) * (t - i)
        return p + vec(x, -forward, up)

    def scalp(self, t, angle, sink=0.0, u=-.17):
        """On the skin of the head; the angle counts from its top, positive to the left. Gives the place and its normal."""
        a, up = math.radians(angle), vec(0, -self.line.up[0], self.line.up[1])
        way = vec(math.sin(a), 0, 0) + up * math.cos(a)
        p = self.ray(self.at(t, u), way, self.line.L * .9, outer=False)
        n = self.flesh.normal(p[None])[0]
        return p - n * sink, n

    def patch(self, near, reach, long, wide):
        """A piece of the painted skin on which something else can lie: gives a function (across 0..1, along the hair 0..1) -> place
        on the picture. What grows out of the skin takes its colour from there."""
        f = self.flesh
        key = tuple(np.round((*near, reach, long, wide), 4))
        if key in self.cache:
            return self.cache[key]
        place, flow = f.place, f.flow_at
        size = len(place)
        have = np.isfinite(place[..., 0])
        d = np.linalg.norm(np.where(have[..., None], place, 9.0) - near, axis=2)
        rows, cols = np.nonzero(d < reach)
        rng = np.random.default_rng(5)
        best, found = 1e9, None
        if len(rows):
            pick = rng.permutation(len(rows))[:260]
            for r, c in zip(rows[pick], cols[pick]):
                if not (3 <= r < size - 3 and 3 <= c < size - 3 and have[r - 2:r + 3, c - 2:c + 3].all()):
                    continue
                du, dv = (place[r, c + 2] - place[r, c - 2]) / 4, (place[r + 2, c] - place[r - 2, c]) / 4
                m = np.array(((du @ du, du @ dv), (du @ dv, dv @ dv)))
                if abs(np.linalg.det(m)) < 1e-18:
                    continue
                way = np.linalg.solve(m, np.array((du @ flow[r, c], dv @ flow[r, c])))
                way /= max(np.linalg.norm(way), 1e-9)
                across = np.array((-way[1], way[0]))
                step = math.sqrt(max(abs(np.linalg.det(m)) ** .5, 1e-12))
                for shrink in (1.0, .7, .5, .35, .2):
                    l, w = long / step * shrink, wide / step * shrink
                    q = np.array((c, r)) + np.linspace(-.5, .5, 9)[:, None, None] * l * way + np.linspace(-.5, .5, 5)[None, :, None] * w * across
                    q = np.round(q).astype(int).reshape(-1, 2)
                    if (q < 1).any() or (q >= size - 1).any() or not have[q[:, 1], q[:, 0]].all():
                        continue
                    if np.linalg.norm(place[q[:, 1], q[:, 0]] - place[r, c], axis=1).max() > 1.1 * max(long, wide) * shrink:
                        continue
                    seen = f.colours[q[:, 1], q[:, 0]].astype(float) / 255
                    worth = seen.std(axis=0).sum() * 1.5 + (1 - shrink) * .9 + d[r, c] / reach * .3
                    if worth < best:
                        best, found = worth, (np.array((c + .5, r + .5)), way * l, across * w)
                    break
        if found is None:
            found = (np.array((cols[0] + .5, rows[0] + .5)) if len(rows) else np.array((4.0, 4.0)), np.zeros(2), np.zeros(2))
        o, l, w = found
        self.cache[key] = lambda a, t: (*((o + l * (t - .5) + w * (a - .5)) / size), 254)
        return self.cache[key]

    def ray(self, start, way, reach, outer=True):
        """Where the skin is crossed on the way from `start`; the farthest place if `outer`."""
        way = unit(way)
        t = np.linspace(0, reach, 90)
        d = self.flesh.sample(start + t[:, None] * way)
        hits = np.nonzero((d[:-1] < 0) & (d[1:] >= 0))[0]
        if not len(hits):
            return start
        i = hits[-1 if outer else 0]
        s = t[i] + (t[i + 1] - t[i]) * d[i] / (d[i] - d[i + 1])
        return start + way * s

    def girth(self, y, angle, out=0.0, height=None, reach=None):
        """A place on the trunk at `y` (forward); the angle counts from the top, positive to the left."""
        h = height if height is not None else float(np.interp(y, [p[0] for p in self.b.body][::-1], [p[1] for p in self.b.body][::-1]))
        way = vec(math.sin(angle), 0, math.cos(angle))
        p = self.ray(vec(0, -y, h), way, reach or max(p[2] for p in self.b.body) * 2.0, outer=False)
        return p + self.flesh.normal(p[None])[0] * out

    def bind(self, points):
        w = self.flesh.weights(np.array(points))
        out = []
        for row in w:
            best = np.argsort(-row)[:4]
            out.append([(int(i), float(row[i])) for i in best if row[i] > .01])
        return out


def finish(s, k):
    s.points = [p * k for p in s.points]
    return s


def facing(s, rows, uv, binds, towards):
    """Rows of corners whose front looks to where `towards` points."""
    i, j = len(rows) // 2 - (len(rows) > 2), len(rows[0]) // 2 - (len(rows[0]) > 2)
    i, j = max(i, 0), max(j, 0)
    n = np.cross(rows[i][j + 1] - rows[i][j], rows[i + 1][j] - rows[i][j])
    return s.rows(rows, uv, binds, flip=bool(n @ np.asarray(towards, float) < 0))


SHAPES_OF_EARS = {  # how wide an ear is from its root to its tip
    "leaf": ((0, .46), (.18, .80), (.42, 1.0), (.68, .80), (.88, .40), (1, .04)), "point": ((0, .86), (.2, 1.0), (.45, .84), (.72, .50), (.90, .20), (1, .03)), "round": ((0, .72), (.25, .96), (.5, 1.0), (.75, .84), (.92, .48), (1, .10)),
    "long": ((0, .52), (.2, .80), (.5, 1.0), (.78, .86), (.93, .48), (1, .06)), "flap": ((0, .70), (.25, .95), (.55, 1.0), (.82, .74), (.95, .36), (1, .08))}


def ears(length, width, t, angle, path, front, shape="leaf", wrap=(130, 55), inner=(.62, .48, .42), skin=None, sink=.012, thick=.05, tip=None, fringe=0):
    """A pair of them. `t`, `angle`: where on the head; `path`: (out, forward, up) in lengths of the ear; `front`: where it opens to.
    Outside it wears the coat of the animal."""
    def make(q, detail):
        s = Part(detail)
        n, m = s.segments(9, 5, 2), s.segments(8, 4, 2)
        table = SHAPES_OF_EARS[shape]
        for sign in (-1, 1):
            root, normal = q.scalp(t, angle * sign, sink)
            line = spline(np.array([root + vec(o * sign, -f, u) * length for o, f, u in path]), 8)
            walked = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))))
            walked /= walked[-1]
            coat = q.patch(root - normal * .02, q.line.L * .55, length * .9, width * 1.2) if skin is None else None
            outer, inside, uv_out, uv_in, binds = [], [], [], [], []
            for i in range(n + 1):
                f = i / n
                c = np.array([np.interp(f, walked, line[:, k]) for k in range(3)])
                ahead = np.array([np.interp(min(f + .05, 1), walked, line[:, k]) - np.interp(max(f - .05, 0), walked, line[:, k]) for k in range(3)])
                way = unit(ahead)
                look = unit(vec(front[0] * sign, -front[1], front[2]))
                look = unit(look - way * (look @ way))
                side = np.cross(way, look)
                w = width * float(np.interp(f, [a for a, _ in table], [b for _, b in table]))
                a = math.radians(wrap[0] + (wrap[1] - wrap[0]) * min(f * 1.5, 1))
                radius = w / 2 / math.sin(min(a, math.pi / 2))
                row, row2 = [], []
                for u in np.linspace(-1, 1, m + 1):
                    out = side * math.sin(u * a) - look * math.cos(u * a)
                    p = c + out * radius + look * radius * math.cos(min(a, math.pi / 2)) * 1.0
                    row.append(p)
                    row2.append(p - out * width * thick * (1 - u * u) - look * width * .004)
                outer.append(row), inside.append(row2)
                uv_out.append([coat(j / m, .02 + .96 * f) if coat else s.strip(skin, j / m * width * 2, .1 + .8 * f) for j in range(m + 1)])
                uv_in.append([s.strip("skin", j / m * width * 2, .1 + .8 * f) for j in range(m + 1)])
                share = min(f * 3, 1)
                binds.append([[(BONE["ears"], share), (BONE["head"], 1 - share)]] * (m + 1))
            look = vec(front[0] * sign, -front[1], front[2])
            s.use("main", (1, 1, 1) if coat else (.95, .92, .9))
            if tip and detail == 0:
                s.tint = (1, 1, 1)
            facing(s, outer, uv_out, binds, -look)
            s.use("fixed", inner)
            shade = [[tuple(v * (.34 + .66 * min(i / n * 1.5, 1)) * (.62 + .38 * abs(j / m * 2 - 1) ** 1.5) for v in inner) for j in range(m + 1)] for i in range(n + 1)]
            i, j = max(n // 2 - 1, 0), max(m // 2 - 1, 0)
            nn = np.cross(inside[i][j + 1] - inside[i][j], inside[i + 1][j] - inside[i][j])
            s.rows(inside, uv_in, binds, tints=shade, flip=bool(nn @ look < 0))
            if detail == 0 and fringe:              # light hair inside the opening
                for g, x in enumerate(np.linspace(-.8, .8, fringe)):
                    j = int(round((x + 1) / 2 * m))
                    a, c = np.asarray(inside[1][j]), np.asarray(inside[min(n - 1, 5 + g % 3)][m // 2]) * .55 + np.asarray(inside[min(n - 1, 5 + g % 3)][j]) * .45
                    s.use("fixed", tuple(min(v * 1.25, .97) for v in inner))
                    out_ = unit(look)
                    lock(s, [a, a + (c - a) * .5 + out_ * width * .05, c + out_ * width * .04], width * .085, np.cross(out_, unit(c - a)), [(BONE["ears"], .7), (BONE["head"], .3)], strip="hair", taper=(1.0, .8, .45, .03), u=g * .3, out=out_)
        return finish(s, q.k)
    return make


def lock(s, path, wide, across, bind, strip="hair", taper=(.8, 1.0, .9, .1), u=0.0, bulge=.25, out=None):
    """A strand of hair: a slightly arched ribbon along `path`, `across` it lies its width; seen from both sides."""
    n = len(path) - 1
    rows, uv, binds = [], [], []
    for i, p in enumerate(path):
        f = i / n
        w = wide * float(np.interp(f, np.linspace(0, 1, len(taper)), taper)) / 2
        way = unit(path[min(i + 1, n)] - path[max(i - 1, 0)])
        side = unit(across - way * (across @ way))
        up = np.cross(way, side)
        if out is not None and up @ out < 0:
            up = -up
        rows.append([p - side * w, p + up * w * bulge * 2, p + side * w])
        uv.append([s.strip(strip, u + k * wide * .5, .04 + .92 * f) for k in (0, 1, 2)])
        binds.append([bind(f) if callable(bind) else bind] * 3)
    towards = out if out is not None else np.cross(rows[0][2] - rows[0][0], path[-1] - path[0])
    facing(s, rows, uv, binds, towards)
    facing(s, [[p - np.asarray(towards) / max(np.linalg.norm(towards), 1e-9) * wide * .03 for p in r] for r in rows], uv, binds, -np.asarray(towards))


def crest_line(q, start, end, steps, lift=0.0):
    """Places along the top of the neck from the head (0) to the withers (1), with their bones."""
    b = q.b
    top = q.at(.03, -.10)
    line = [(-top[1], top[2])] + [p[:2] for p in list(reversed(b.neck))[1:]] + [(b.neck[0][0] - .16 * b.joints["body"][2], b.neck[0][1])]
    lengths = np.cumsum([0] + [math.dist(a, c) for a, c in zip(line, line[1:])])
    out = []
    for i in range(steps + 1):
        t = (start + (end - start) * i / steps) * lengths[-1]
        y, z = np.interp(t, lengths, [p[0] for p in line]), np.interp(t, lengths, [p[1] for p in line])
        k = min(max(int(np.searchsorted(lengths, t)), 1), len(line) - 1)
        a, c = line[k - 1], line[k]
        way = unit(vec(0, -(c[0] - a[0]), c[1] - a[1]))
        up = unit(np.cross(way, vec(1, 0, 0)))
        if up[2] < 0:
            up = -up
        p = q.ray(vec(0, -y, z), up, b.joints["body"][2] * .7, outer=False)
        out.append((p + up * lift, up, way))
    return out


def mane(length=.20, both=False, upright=False, start=.02, end=.95, slot="second", thick=.012, forelock=True, wave_=.012):
    """Hair on the crest of the neck, falling to one side in locks or standing up."""
    def make(q, detail):
        s = Part(detail).use(slot)
        rng = np.random.default_rng(3)
        n, m = s.segments(30, 10, 5), s.segments(4, 2, 1)
        line = crest_line(q, start, end, n)
        binds = q.bind([p for p, _, _ in line])
        size = q.b.joints["body"][2]
        for sign in ((-1, 1) if both else (-1,)):
            if upright:
                jag = 1 + rng.random(n + 1) * .30 - .15
                rows = [[p - up * .015 + vec(sign * thick * (1 - .80 * i / m), 0, 0) + (up + way * .22 * i / m) * length * i / m * (0.62 + .38 * math.sin(math.pi * min(max((j / n) * .9 + .12, 0), 1))) * (jag[j] if i == m else 1) for j, (p, up, way) in enumerate(line)] for i in range(m + 1)]
            else:
                rows = []
                for i in range(m + 1):
                    t = i / m
                    row = []
                    for j, (p, up, _) in enumerate(line):
                        strand = .86 + .16 * math.sin(j * 1.9) + .10 * math.sin(j * 4.1)
                        way = vec(sign * (.42 + .34 * t), 0, -t * 1.0)
                        c = p + up * (.020 - .012 * t) + unit(way) * length * t * (strand if t > .5 else 1)
                        c[0] += sign * (.022 + wave_ * math.sin(j * 1.3 + 3 * t))
                        if t == 0:
                            c = p + up * .024 + vec(-sign * .022, 0, -.010)
                        row.append(c)
                    rows.append(row)
            uv = [[s.strip("hair", j * .05 * size * 30 / n, .05 + .9 * i / m) for j in range(n + 1)] for i in range(m + 1)]
            s.rows(rows, uv, [binds] * (m + 1), flip=sign > 0)
            s.rows([[p + vec(-sign * .006, 0, 0) for p in r] for r in rows], uv, [binds] * (m + 1), flip=sign < 0)
            if not upright and detail < 2:          # single locks lie over it
                count = s.segments(34, 9)
                fine = crest_line(q, start, end, count - 1)
                fine_binds = q.bind([p for p, _, _ in fine])
                for j, (p, up, way) in enumerate(fine):
                    long = length * (.80 + .45 * rng.random())
                    drift = rng.normal(0, .10)
                    path = []
                    for t in np.linspace(0, 1, s.segments(6, 4)):
                        down = vec(sign * (.46 + .30 * t), 0, -t * 1.05) + way * drift * t
                        c = p + up * (.030 - .012 * t) + unit(down) * long * t
                        c[0] += sign * (.030 + .010 * math.sin(4 * t + j * 2.1)) * min(t * 4, 1)
                        path.append(c)
                    shade = .72 + .42 * rng.random()
                    s.use(slot, (shade,) * 3)
                    lock(s, path, length * (.17 if detail == 0 else .42) * (.8 + .5 * rng.random()), way, fine_binds[j], u=j * .21, out=vec(sign, 0, .35))
                s.use(slot)
        if forelock and detail < 2:
            for k, x in enumerate((-20, -9, 2, 12, 22) if detail == 0 else (-10, 10)):
                a, up = q.scalp(.035, x)
                fwd = unit(q.at(.6) - q.at(0))
                long = .17 * size / 1.13 * (1 + .25 * math.sin(k * 2.2))
                s.use(slot, (.80 + .25 * (k % 2),) * 3)
                lock(s, [a - fwd * .02 + up * .012, a + fwd * long * .3 + up * .030, a + fwd * long * .7 + up * .024 + vec(x * .0006, 0, 0), a + fwd * long * 1.1 + up * .010 + vec(x * .0010, 0, -.01)], .034 * size / 1.13, vec(1, 0, 0), [(BONE["head"], 1.0)], u=k * .3, out=up)
        return finish(s, q.k)
    return make


def tail(path, radii, slot="second", strip="hair", bones=("tail_a", "tail_b", "tail_c")):
    """Long hair of a tail: `path` as (y, z)."""
    def make(q, detail):
        s = Part(detail).use(slot)
        points = [vec(0, -y, z) for y, z in path]
        def bind(t):
            x = min(max(t, 0), 1) * (len(bones) - 1)
            i = min(int(x), len(bones) - 2)
            return [(BONE[bones[i]], 1 - (x - i)), (BONE[bones[i + 1]], x - i)]
        core = [r * (.80 if detail < 2 else 1) for r in radii]
        s.sweep(points, core, strip, s.segments(9, 6, 4), bind=bind, flat=.75, up=vec(1, 0, 0))
        if detail < 2:
            rng = np.random.default_rng(8)
            count = s.segments(16, 5)
            line = np.array(points)
            t_all = np.linspace(0, 1, len(line))
            for k in range(count):
                a = 2 * math.pi * k / count
                first, last = .10 + .25 * rng.random(), .72 + .30 * rng.random()
                way = vec(math.cos(a), math.sin(a) * .8, 0)
                rows = []
                for f in np.linspace(first, last, s.segments(6, 4)):
                    c = np.array([np.interp(f, t_all, line[:, i]) for i in range(3)])
                    r = float(np.interp(f, t_all, radii))
                    rows.append(c + way * (r * .84 + .010 * math.sin(f * 7 + k)))
                s.use(slot, (.74 + .42 * rng.random(),) * 3)
                lock(s, rows, max(radii) * (.62 if detail == 0 else 1.3), np.cross(way, vec(0, 0, 1)), lambda f, a=first, b=last: bind(a + (b - a) * f), u=k * .37, out=way)
        return finish(s, q.k)
    return make


def tuft(length=.18, wide=.030, slot="second"):
    """The brush at the end of a tail."""
    def make(q, detail):
        s = Part(detail).use(slot)
        t = q.b.tail
        a, c = vec(0, -t[-2][0], t[-2][1]), vec(0, -t[-1][0], t[-1][1])
        way = unit(c - a)
        bone = [(BONE["tail_c"], 1.0)]
        s.sweep([c - way * length * .35, c + way * length * .05, c + way * length * .45, c + way * length * .9], [t[-1][2] * .9, wide * .8, wide * .7, wide * .12], "hair", s.segments(7, 5, 3), bind=bone, up=vec(1, 0, 0))
        if detail == 0:
            side = unit(np.cross(way, vec(1, 0, 0)))
            for k in range(9):
                g = 2 * math.pi * k / 9
                out = vec(1, 0, 0) * math.cos(g) + side * math.sin(g)
                l = length * (.80 + .35 * ((k * 5) % 7) / 7)
                s.use(slot, (.75 + .35 * ((k * 3) % 5) / 5,) * 3)
                lock(s, [c - way * l * .22 + out * wide * .25, c + way * l * .20 + out * wide * .85, c + way * l * .60 + out * wide * .80, c + way * l + out * wide * .30], wide * .95, np.cross(way, out), bone, u=k * .3, out=out)
        return finish(s, q.k)
    return make


def horns(path, radii, t=.08, angle=30, strip="linen", tint=(.74, .68, .56), dark=True, bone="head", extra=(), rings=0.0, sink=.02, flat=1.0, steps=4):
    """A pair of horns: `path` gives (out, forward, up) from their root in the skin; `extra` are more branches: (index, path, radii)."""
    def make(q, detail):
        s = Part(detail)
        smooth_ = (steps, 2, 1)[detail]
        for sign in (-1, 1):
            root, normal = q.scalp(t, angle * sign, sink)
            line = spline(np.array([(*(root + vec(sign * a, -b, c)), r) for (a, b, c), r in zip(path, radii)]), smooth_) if len(path) > 2 else np.array([(*(root + vec(sign * a, -b, c)), r) for (a, b, c), r in zip(path, radii)])
            points, wide = [p[:3] for p in line], [max(p[3], .0015) for p in line]
            if rings and detail == 0:
                points = [p for a, c in zip(points, points[1:]) for p in (a, (a + c) / 2)] + points[-1:]
                wide = [v for a, c in zip(wide, wide[1:]) for v in (a * (1 + rings), (a + c) / 2 * (1 - rings))] + wide[-1:]
            n = s.segments(9, 5, 3)
            k = len(points)
            # The root is rough and grey, the tips are smooth and dark.
            cut = int(k * .66) if dark and detail == 0 else k - 1
            s.use("fixed", tint, bone=[(BONE[bone], 1.0)])
            s.sweep(points[:cut + 1], wide[:cut + 1], strip, n, flat=flat, caps=cut == k - 1)
            if cut < k - 1:
                s.use("fixed", tuple(v * .42 for v in tint))
                s.sweep(points[cut:], wide[cut:], strip, n, flat=flat)
            s.use("fixed", tint)
            for i, branch, r in extra:
                if detail < 2:
                    way = [root + vec(sign * path[i][0], -path[i][1], path[i][2]) + vec(sign * a, -b, c) for a, b, c in branch]
                    s.sweep(way, r, strip, s.segments(6, 4, 3))
        return finish(s, q.k)
    return make


def tusks(path, radii, start, bone="head", tint=BONE_WHITE, strip="linen"):
    def make(q, detail):
        s = Part(detail)
        for sign in (-1, 1):
            a = vec(sign * start[0], -start[1], start[2])
            line = spline(np.array([(*(a + vec(sign * o, -f, u)), r) for (o, f, u), r in zip(path, radii)]), (4, 2, 1)[detail])
            s.use("fixed", tint, bone=[(BONE[bone], 1.0)])
            s.sweep([p[:3] for p in line], [max(p[3], .002) for p in line], strip, s.segments(10, 6, 3))
        return finish(s, q.k)
    return make


def elephant_ears(wide, high, asian=False):
    """Large fans with a rolled upper edge, folds and a wavy rim."""
    def make(q, detail):
        s = Part(detail)
        n, m = s.segments(14, 7, 3), s.segments(12, 6, 3)
        for sign in (-1, 1):
            root = vec(sign * .235, -1.46, 2.33)
            rows = []
            for i in range(n + 1):
                v = i / n
                row = []
                for j in range(m + 1):
                    u = j / m
                    top = (.20 if not asian else .12) * math.sin(math.pi * min(u * 1.05, 1)) - .04 * u
                    if asian:
                        low = -high * (.62 + .38 * math.sin(math.pi * min(.15 + u * .62, 1))) * (1 - .52 * u ** 3)
                        out = wide * u * (1 - .38 * v ** 1.8 + .10 * math.sin(math.pi * v))
                    else:
                        low = -high * (.40 + .62 * math.sin(math.pi * min(.18 + u * .55, 1))) * (1 - .62 * u ** 2.6)
                        out = wide * u * (1 - .20 * v ** 2 + .06 * math.sin(math.pi * v))
                    z = top + (low - top) * v
                    ripple = (.030 * math.sin(v * 10 + u * 3) * u ** 2 + .016 * math.sin(u * 13 - v * 4) * u)
                    lip = .055 * (max(0, .16 - v) / .16) ** 1.5 * math.sin(math.pi * min(u + .15, 1))
                    row.append(root + vec(sign * (.02 + out * .46 + ripple + lip + .03 * math.sin(math.pi * u)), out * .86, z - lip * .6))
                rows.append(row)
            coat = q.patch(vec(sign * .60, -.20, 1.75), .55, .60, .60)
            uv = [[coat(.04 + .92 * j / m, .04 + .92 * i / n) for j in range(m + 1)] for i in range(n + 1)]
            binds = [[[(BONE["ears"], .20 + .80 * min(j / m * 1.6, 1)), (BONE["head"], .80 * (1 - min(j / m * 1.6, 1)))] for j in range(m + 1)]] * (n + 1)
            fade = lambda pale: [[tuple((np.array((.97, .96, .95)) * (1 - pale * (.25 + .75 * j / m)) + np.array((1.0, .80, .72)) * pale * (.25 + .75 * j / m)) * (.80 + .20 * min(j / m * 2.5, 1))) for j in range(m + 1)] for i in range(n + 1)]
            s.use("main")
            i, j = n // 2 - 1, m // 2 - 1
            out = vec(sign * .9, -.45, 0)
            front = [[p + unit(out) * .006 for p in r] for r in rows]
            back = [[p - unit(out) * .006 for p in r] for r in rows]
            nn = np.cross(rows[i][j + 1] - rows[i][j], rows[i + 1][j] - rows[i][j])
            f = bool(nn @ out < 0)
            s.rows(front, uv, binds, tints=fade(.35 if not asian else .60), flip=f)
            s.rows(back, uv, binds, tints=fade(.12), flip=not f)
        return finish(s, q.k)
    return make


def fin(s, outline, bone, thick=.010, strip="leather", slot="main", tint=(1, 1, 1), offset=(0, 0, 0), sign=1):
    """A thin flat shape given by its corners in order around it."""
    pts = [np.array(p, float) + offset for p in outline]
    normal = unit(np.cross(pts[1] - pts[0], pts[-1] - pts[0])) * sign
    s.use(slot, tint)
    bind = [[(BONE[bone], 1.0)] if isinstance(bone, str) else bone] * len(pts)
    front, back = [p + normal * thick / 2 for p in pts], [p - normal * thick / 2 for p in pts]
    s.cap(front if sign > 0 else front[::-1], strip, bind, True)
    s.cap(back if sign > 0 else back[::-1], strip, bind, False)
    if s.detail == 0:
        edge = front + [front[0]], back + [back[0]]
        s.rows(edge, [[s.strip(strip, i * .05, v) for i in range(len(pts) + 1)] for v in (.2, .4)], [bind + [bind[0]]] * 2, flip=sign > 0)


def fish_fins(kind):
    def make(q, detail):
        s = Part(detail)
        Y = lambda x, y, z: (x, -y, z)
        if kind == "tuna":
            fin(s, [Y(0, -.78, .0), Y(0, -.86, .10), Y(0, -.97, .20), Y(0, -.87, .0), Y(0, -.97, -.20), Y(0, -.86, -.10)], "tail_b", .012, tint=(.55, .65, .8))
            fin(s, [Y(0, .22, .135), Y(0, .10, .25), Y(0, .06, .25), Y(0, -.04, .145)], "chest", .010, tint=(.55, .65, .8))
            fin(s, [Y(0, -.14, .13), Y(0, -.26, .25), Y(0, -.29, .24), Y(0, -.26, .10)], "hips", .010, tint=(.95, .82, .3))
            fin(s, [Y(0, -.16, -.12), Y(0, -.28, -.24), Y(0, -.31, -.23), Y(0, -.28, -.09)], "hips", .010, tint=(.95, .82, .3))
            for x in (-1, 1):
                fin(s, [Y(x * .10, .34, -.01), Y(x * .19, .16, -.05), Y(x * .20, .12, -.06), Y(x * .105, .24, -.03)], "chest", .008, sign=x, tint=(.55, .65, .8))
        elif kind == "shark":
            fin(s, [Y(0, -1.50, .04), Y(0, -1.62, .22), Y(0, -1.92, .56), Y(0, -1.86, .50), Y(0, -1.70, .10), Y(0, -1.80, -.22), Y(0, -1.62, -.06)], "tail_b", .030)
            fin(s, [Y(0, .42, .24), Y(0, .12, .60), Y(0, .02, .62), Y(0, -.02, .26)], "chest", .034)
            fin(s, [Y(0, -.80, .14), Y(0, -.92, .24), Y(0, -.98, .24), Y(0, -.96, .10)], "hips", .020)
            for x in (-1, 1):
                fin(s, [Y(x * .18, .62, -.10), Y(x * .66, .22, -.26), Y(x * .70, .12, -.28), Y(x * .19, .22, -.12)], "chest", .030, sign=x)
                fin(s, [Y(x * .12, -.52, -.14), Y(x * .28, -.70, -.22), Y(x * .29, -.74, -.22), Y(x * .10, -.72, -.12)], "hips", .020, sign=x)
        else:
            for x in (-1, 1):
                fin(s, [Y(0, -5.5, .18), Y(x * .9, -5.75, .24), Y(x * 1.75, -6.35, .30), Y(x * 1.80, -6.5, .30), Y(x * .9, -6.35, .24), Y(0, -6.15, .20)], "tail_b", .10, sign=-x)
                long = 2.6 if kind == "humpback" else 1.2
                fin(s, [Y(x * .85, 1.75, -.45), Y(x * (.85 + long * .55), 1.05, -.85), Y(x * (.85 + long), .10, -1.15), Y(x * (.80 + long), -.10, -1.15), Y(x * (.85 + long * .5), .35, -.85), Y(x * .90, .75, -.50)], "chest", .10, sign=x, tint=(.95, .95, .95) if kind == "humpback" else (.8, .8, .85))
            fin(s, [Y(0, -2.2, .78), Y(0, -2.75, 1.10), Y(0, -2.95, 1.10), Y(0, -3.05, .60)], "hips", .10)
        return finish(s, q.k)
    return make


def wing(s, sign, root, elbow, hand, chord, slot="main", tip=(.18, .17, .18), layers=2, sweep=0.0):
    """A spread wing of three parts with long feathers behind."""
    bones = ("fr_upper", "fr_fore") if sign < 0 else ("fl_upper", "fl_fore")
    pts = [vec(sign * p[0], -p[1], p[2]) for p in (root, elbow, hand)]
    steps = s.segments(12, 7, 4)
    lead, binds, chords = [], [], []
    for i in range(steps + 1):
        t = i / steps * 2
        k = min(int(t), 1)
        lead.append(pts[k] + (pts[k + 1] - pts[k]) * (t - k))
        w = min(max((t - .85) / .3, 0), 1)
        binds.append([(BONE[bones[0]], 1 - w), (BONE[bones[1]], w)])
        chords.append(chord * (1 - .10 * abs(t - .7)) * (1 if t < 1.5 else 1 - .55 * (t - 1.5) / .5))
    jag = lambda i: 1 + (.07 * (i % 2) if s.detail == 0 else 0)
    rows = [lead, [p + vec(0, c * .45, .012) for p, c in zip(lead, chords)], [p + vec(sign * sweep * i / steps, c * jag(i), -.004) for i, (p, c) in enumerate(zip(lead, chords))]]
    uv = [[s.strip("feather", i * chord * .35, v) for i in range(steps + 1)] for v in (.05, .45, .95)]
    s.use(slot)
    s.rows(rows, uv, [binds] * 3, flip=sign > 0)
    s.use(slot, (.86, .86, .88))
    s.rows([[p - vec(0, 0, .010) for p in r] for r in rows], uv, [binds] * 3, flip=sign < 0)
    k = steps * 2 // 3
    s.use("fixed", tip)
    s.rows([[p + vec(0, 0, .004) for p in rows[1][k:]], [p + vec(0, 0, .004) for p in rows[2][k:]]], [[s.strip("feather", i * .05, v) for i in range(steps + 1 - k)] for v in (.4, .95)], [binds[k:]] * 2, flip=sign > 0)


def bird_wings(folded=True, chord=.10, span=.55, tip=(.18, .17, .18)):
    def make(q, detail):
        s = Part(detail)
        (x, y, z), (ex), (ey, ez) = q.b.wings
        for sign in (-1, 1):
            if folded:                               # rows of single feathers lie over each other
                bone = [(BONE["fr_upper" if sign < 0 else "fl_upper"], 1.0)]
                sheets = (("second", 6, 1.45, .62, .010, .94), ("main", 7, .82, .40, .016, .88), ("main", 6, .50, .20, .021, 1.0)) if detail < 2 else (("second", 3, 1.6, .60, .010, .9),)
                for slot, many, long, first, out, tone in sheets:
                    many = many if detail == 0 else max(3, many // 2)
                    for i in range(many):
                        f = (i + .5) / many
                        h = (.50 - f) * chord * .95              # from the upper to the lower edge
                        yy = y - chord * (first * 1.05 + .30 * abs(f - .45))
                        l = chord * long * (1.06 - .42 * f)
                        w = chord * .95 / many * 1.55
                        turn = -.10 - .30 * f
                        s.use(slot, (tone * (.90 + .18 * ((i * 3) % 4) / 3),) * 3)
                        rows, uv = [], []
                        m = s.segments(4, 2, 1)
                        for j in range(m + 1):
                            v = j / m
                            c = vec(0, -(yy - l * v), z + h + math.sin(turn) * l * v * (1 - .6 * v))
                            half = w * .5 * (.80 + .35 * v) * (1 if v < .8 else .55)
                            line = []
                            for e in (1, -1):
                                p = c + vec(0, 0, half * e)
                                p = q.ray(p, vec(sign, 0, (p[2] - z) * 6), .25, outer=False)
                                line.append(p + vec(sign * (out * chord / .085 + .0022 * (many - i) * chord / .085 + .012 * v * v), 0, 0))
                            rows.append(line)
                            uv.append([s.strip("feather", i * .09 + .03 * e, .08 + .86 * v) for e in (0, 1)])
                        s.rows(rows, uv, [[bone] * 2] * (m + 1), flip=sign < 0)
            else:
                wing(s, sign, (x, y, z), (ex + x * .2, ey + .06, ez + .02), (span, ey - .04, ez), chord, tip=tip)
        return finish(s, q.k)
    return make


def plumes_crown(q, detail):
    """The little feathers on the head of a peacock."""
    s = Part(detail)
    top = q.scalp(.22, 0, .001)[0]
    for i in range(s.segments(5, 3, 0) if detail < 2 else 0):
        a = (i - 2) * .30
        end = top + vec(math.sin(a) * .040, .012, math.cos(a) * .050)
        s.use("fixed", (.08, .20, .34), bone=[(BONE["head"], 1.0)])
        s.rod(top, end, .0012, .0012, "feather", 3)
        s.tube(place(np.eye(3), end - vec(0, 0, .003)), [(0, .001, .001), (.006, .006, .004), (.013, .001, .001)], "feather", 5)
    return finish(s, q.k)


def comb(size=1.0, wattle=True):
    def make(q, detail):
        s = Part(detail)
        root = q.scalp(.24, 0, .004)[0]
        y, z = -root[1], root[2]
        teeth = [(.030, -.004), (.026, .016), (.014, .010), (.008, .024), (-.004, .012), (-.012, .024), (-.020, .008), (-.024, -.006)]
        fin(s, [(0, -(y + a * size), z + c * size) for a, c in teeth], "head", .006, "leather", "fixed", (.82, .12, .09))
        if wattle:
            for x in (-1, 1):
                fin(s, [(x * .007, -(y + .014), z - .030), (x * .010, -(y + .018), z - .050 * size), (x * .010, -(y + .004), z - .054 * size), (x * .008, -(y), z - .032)], "head", .005, "leather", "fixed", (.80, .11, .08))
        return finish(s, q.k)
    return make


def plumes(count, length, wide, spread, rise, eyes=False, slot="second", droop=.4):
    """Long feathers of the tail."""
    def make(q, detail):
        s = Part(detail)
        t = q.b.tail[0]
        base = vec(0, -t[0], t[1])
        k = max(3, int(count * (1, .6, .4)[detail]))
        for i in range(k):
            u = (i + .5) / k * 2 - 1
            a = u * spread
            way = unit(vec(math.sin(a), math.cos(a) * math.cos(rise), math.sin(rise) * math.cos(a) * (1 - .4 * abs(u))))
            l = length * (1 - .25 * abs(u)) * (1 + .06 * math.sin(i * 5))
            side = unit(np.cross(way, vec(0, 0, 1) + .01))
            rows = []
            m = s.segments(5, 3, 2)
            for j in range(m + 1):
                f = j / m
                w = wide * (.35 + .75 * f) * (1 if f < .9 else .55) / (1, .7, .5)[detail]
                c = base + way * l * f - vec(0, 0, droop * l * f * f) + vec(0, 0, .002 * (i % 3))
                rows.append([c - side * w / 2, c + side * w / 2])
            bind = [[[(BONE["tail_a"], 1.0)]] * 2] * (m + 1)
            uv = [[s.strip("feather", i * .07, .05 + .9 * j / m), s.strip("feather", i * .07 + .06, .05 + .9 * j / m)] for j in range(m + 1)]
            s.use(slot)
            s.rows(rows, uv, bind)
            s.rows([[p - vec(0, 0, .002) for p in r] for r in rows], uv, bind, flip=True)
            if eyes and detail == 0:
                end = rows[-1][0] * .5 + rows[-1][1] * .5 - way * wide * .5
                for r, colour in ((.42, (.55, .42, .14)), (.30, (.08, .42, .48)), (.17, (.05, .08, .28))):
                    ring = [end + side * wide * r * math.cos(b) + way * wide * r * 1.25 * math.sin(b) + vec(0, 0, .004 + (.45 - r) * .012) for b in np.linspace(0, 2 * math.pi, 8)[:-1]]
                    s.use("fixed", colour)
                    s.cap(ring, "feather", [[(BONE["tail_a"], 1.0)]] * 7, False)
        return finish(s, q.k)
    return make


# On the backs of mounts --------------------------------------------------------------------------------------------------


def cloth(y0, y1, low, slot="main", strip="wool", border="border_meander", border_slot="second", out=.022, height=None, fringe=False, corner=0.0):
    """A blanket over the back between two places, hanging down to the angle `low` (from the top)."""
    def make(q, detail):
        s = Part(detail)
        n, m = s.segments(18, 10, 6), s.segments(7, 4, 3)
        rows, uv = [], []
        size = q.b.joints["body"][2]
        for i in range(m + 1):
            y = y0 + (y1 - y0) * i / m
            row = []
            for j in range(n + 1):
                u = j / n * 2 - 1
                bend = corner * abs(u) ** 3 * (i / m - .5) * 2
                a = u * low
                row.append(q.girth(y + bend, a, out + .006 * math.sin(i * 2.1 + j) * abs(u), height))
            rows.append(row)
        length = low * 2 * size * .25
        binds = [q.bind(r) for r in rows]
        s.use(slot)
        s.rows(rows, [[s.strip(strip, j / n * length * q.k * .6, .02 + .96 * i / m) for j in range(n + 1)] for i in range(m + 1)], binds)
        if detail < 2:
            s.use(border_slot)
            w = .10 * size / 1.13
            centre = vec(0, -(y0 + y1) / 2, height or q.b.joints["body"][2])
            lift = lambda p: p + unit((p - centre) * (1, 0, 1)) * .006
            for edge, other in ((rows[0], rows[1]), (rows[-1], rows[-2])):
                inner = [p + unit(o - p) * w for p, o in zip(edge, other)]
                strip_rows = [[lift(p) for p in edge], [lift(p) for p in inner]]
                b_ = q.bind(edge)
                s.rows(strip_rows, [[s.strip(border, j / n * length * q.k * .6, v) for j in range(n + 1)] for v in (1, 0)], [b_, b_], flip=edge is rows[-1])
            for j, k in ((0, 1), (n, n - 1)):
                edge = [r[j] for r in rows]
                inner = [p + unit(r[k] - p) * w for p, r in zip(edge, rows)]
                b_ = q.bind(edge)
                s.rows([[lift(p) for p in edge], [lift(p) for p in inner]], [[s.strip(border, i / m * (abs(y1 - y0)) * q.k * .6, v) for i in range(m + 1)] for v in (1, 0)], [b_, b_], flip=j == 0)
                if fringe and detail == 0:
                    s.use(border_slot)
                    s.rows([edge, [p + vec(0, 0, -.07 * size) + unit(vec(p[0], 0, 0)) * .012 for p in edge]], [[s.strip("hair", i * .1, v) for i in range(m + 1)] for v in (.1, .9)], [b_, b_], flip=j != 0)
        return finish(s, q.k)
    return make


def strap(q, s, points, wide=.018, slot="third", strip="leather", thick=.006, out=.010, closed=False):
    """A strap that follows the skin through these places."""
    pts = []
    for p in points:
        d = q.flesh.sample(np.array([p]))[0]
        pts.append(p + q.flesh.normal(np.array([p]))[0] * (out - d))
    binds = q.bind(pts)
    n = len(pts)
    left, right, left2, right2 = [], [], [], []
    for i, p in enumerate(pts):
        a, c = pts[(i - 1) % n if closed else max(i - 1, 0)], pts[(i + 1) % n if closed else min(i + 1, n - 1)]
        normal = q.flesh.normal(np.array([p]))[0]
        side = unit(np.cross(unit(c - a), normal)) * wide
        left.append(p - side), right.append(p + side)
        left2.append(p - side - normal * (out + .01)), right2.append(p + side - normal * (out + .01))
    if closed:
        for l in (left, right, left2, right2, binds):
            l.append(l[0])
    s.use(slot)
    m = len(left)
    s.rows([left2, left, right, right2], [[s.strip(strip, i * .06, v) for i in range(m)] for v in (.2, .3, .7, .8)], [binds] * 4, flip=True)


def head_ring(q, t, steps=14, tilt=0.0):
    """Places around the head at a share of its length."""
    c = q.on_head(t)
    way = unit(q.head[-1] - q.head[0])
    up = unit(np.cross(vec(1, 0, 0), way))
    if up[2] < 0:
        up = -up
    out = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        d = unit(vec(1, 0, 0) * math.cos(a) + up * math.sin(a) + way * tilt * math.sin(a))
        out.append(q.ray(c, d, .5 * q.b.joints["body"][2], outer=False))
    return out


def bridle(discs=True, reins=True, short=False):
    def make(q, detail):
        s = Part(detail)
        n = s.segments(16, 9, 6)
        k = q.b.joints["body"][2] / 1.13
        if detail < 2:
            for t in (.24, .74):
                strap(q, s, head_ring(q, t, n), .013 * k, closed=True)
            for x in (-1, 1):
                a, c = q.on_head(.24, x * .2), q.on_head(.74, x * .2)
                side = [q.ray(q.on_head(t), vec(x, 0, -.15), .4 * k, outer=False) for t in np.linspace(.24, .74, 6)]
                strap(q, s, side, .011 * k)
        if reins:
            s.use("third")
            for x in (-1, 1):
                a = q.ray(q.on_head(.84), vec(x, 0, -.25), .3 * k, outer=False) + vec(x * .015, 0, 0)
                neck = q.b.neck
                b_ = vec(x * (neck[1][3] + .06 * k), -neck[1][0], neck[1][1] - .02 * k)
                hand = vec(x * .07 * k, -(q.b.body[2][0] + .34 * k), q.b.body[2][1] + .52 * k) if not short else vec(x * .10 * k, -(q.b.body[1][0] + .02 * k), q.b.body[1][1] + .42 * k)
                s.sweep([a, (a + b_) / 2 + vec(x * .02, 0, -.07 * k), b_, hand], .008 * k, "leather", 4 if detail == 0 else 3, bind=lambda t: [(BONE["head"], max(0, 1 - t * 2.2)), (BONE["neck_a"], max(0, 1 - abs(t - .55) * 2.2)), (BONE["body"], max(0, t * 2 - 1))])
        if discs and detail == 0:
            for x in (-1, 1):
                for t in (.24, .74):
                    p = q.ray(q.on_head(t), vec(x, 0, -.15), .4 * k, outer=False)
                    s.use("metal", bone=[(BONE["head"], 1.0)])
                    m = place(frame(vec(x, 0, 0), vec(0, 0, 1)), p + vec(x * .008, 0, 0))
                    s.tube(m, [(0, .030 * k, .030 * k), (.010 * k, .026 * k, .026 * k), (.016 * k, .003, .003)], "bronze", 9)
        return finish(s, q.k)
    return make


def yoke_pad(q, detail):
    """What a horse needs in front of a chariot: a pad on the withers, a broad strap around chest and belly."""
    s = Part(detail)
    k = q.b.joints["body"][2] / 1.13
    y = q.b.body[1][0]
    strap(q, s, [q.girth(y, a, 0) for a in np.linspace(-math.pi, math.pi, s.segments(24, 13, 8) + 1)[:-1]], .036 * k, "third", closed=True)
    c = vec(0, -(q.b.body[1][0] - .02 * k), q.b.body[1][1] + .02 * k)
    strap(q, s, [q.ray(c, vec(math.sin(a), -math.cos(a), .16), 1.0 * k, outer=False) for a in np.linspace(-1.8, 1.8, s.segments(19, 11, 7))], .040 * k, "third")
    s.use("metal", bone=[(BONE["chest"], 1.0)])
    top = q.girth(y, 0, .0)
    for x in (-1, 1):
        s.sweep([q.girth(y, x * .75, .012), q.girth(y, x * .35, .03), top + vec(x * .02 * k, 0, .10 * k)], [.030 * k, .028 * k, .020 * k], "bronze", s.segments(6, 4, 3))
    s.tube(place(np.eye(3), top + vec(0, 0, .09 * k)), [(0, .035 * k, .035 * k), (.03 * k, .045 * k, .045 * k), (.07 * k, .004, .004)], "bronze", s.segments(9, 6, 4))
    return finish(s, q.k)


def collar(spikes=True):
    """A broad collar for dogs."""
    def make(q, detail):
        s = Part(detail)
        b = q.b
        i = len(b.neck) // 2
        a, c = np.array((0, -b.neck[i - 1][0], b.neck[i - 1][1])), np.array((0, -b.neck[i][0], b.neck[i][1]))
        way, m = unit(c - a), (a + c) / 2
        side, up = vec(1, 0, 0), unit(np.cross(vec(1, 0, 0), way))
        k = b.joints["body"][2] / .53
        ring_ = [q.ray(m, side * math.cos(t) + up * math.sin(t), .4 * k, outer=False) for t in np.linspace(0, 2 * math.pi, s.segments(20, 11, 7) + 1)[:-1]]
        strap(q, s, ring_, .020 * k, "third", closed=True, out=.008)
        if spikes and detail == 0:
            for p in ring_[::2]:
                n = q.flesh.normal(np.array([p]))[0]
                s.use("metal", bone=q.bind([p])[0])
                s.rod(p + n * .008, p + n * .040, .008, .001, "bronze", 5)
        return finish(s, q.k)
    return make


def coat(low=1.35):
    """A quilted coat with a border for dogs of war."""
    return cloth(.24, -.34, low, slot="third", strip="quilt", border="border_zigzag", border_slot="metal", out=.014, corner=.02)


def harness(discs=6, slot="third", tassels=False, metal_strip="bronze", breast=True, crupper=True):
    """Straps around the chest and the hips, with metal discs."""
    def make(q, detail):
        s = Part(detail)
        k = q.b.joints["body"][2] / 1.13
        body = q.b.body
        lines = []
        if breast:                  # from the saddle around the front of the chest
            c = vec(0, -(body[1][0] - .02 * k), body[1][1] + .02 * k)
            lines.append([q.ray(c, vec(math.sin(a), -math.cos(a), .10 - .16 * math.cos(a) + .10 * abs(math.sin(a))), 1.0 * k, outer=False) for a in np.linspace(-1.75, 1.75, s.segments(19, 11, 7))])
        if crupper:
            c = vec(0, -(body[-3][0] + .02 * k), body[-3][1] + .04 * k)
            lines.append([q.ray(c, vec(math.sin(a), math.cos(a), .12 + .10 * abs(math.sin(a))), 1.0 * k, outer=False) for a in np.linspace(-1.75, 1.75, s.segments(17, 10, 6))])
        for line in lines:
            strap(q, s, line, .022 * k, slot)
            if detail == 0:
                for i in np.linspace(1, len(line) - 2, discs).round().astype(int):
                    p = line[i]
                    normal = q.flesh.normal(np.array([p]))[0]
                    s.use("metal", bone=q.bind([p])[0])
                    s.tube(place(frame(normal, vec(0, 0, 1)), p + normal * .012), [(0, .036 * k, .036 * k), (.012 * k, .030 * k, .030 * k), (.020 * k, .003, .003)], metal_strip, 9)
                    if tassels:
                        s.use("player")
                        s.rod(p + normal * .016 - vec(0, 0, .02 * k), p + normal * .020 - vec(0, 0, .13 * k), .008 * k, .024 * k, "hair", 5)
        return finish(s, q.k)
    return make


def saddle(kind="horns"):
    def make(q, detail):
        s = Part(detail)
        k = q.b.joints["body"][2] / 1.13
        y = q.b.body[2][0] + .02 * k
        def seat(y_, a, out):
            return q.girth(y_, a, out)
        n, m = s.segments(10, 6, 4), s.segments(5, 3, 2)
        rows = [[seat(y + (.24 - .48 * i / m) * k, u * .95, (.045 + .040 * (2 * abs(i / m - .5)) ** 2) * k) for u in np.linspace(-1, 1, n + 1)] for i in range(m + 1)]
        s.use("third" if kind != "han" else "player")
        s.rows(rows, [[s.strip("leather", j * .12, .1 + .8 * i / m) for j in range(n + 1)] for i in range(m + 1)], [q.bind(r) for r in rows])
        bone = [(BONE["body"], 1.0)]
        if kind == "horns" and detail < 2:
            for dy, out in ((.19, .10), (-.19, .13)):
                for x in (-1, 1):
                    a = seat(y + dy * k, x * .55, .05 * k)
                    s.use("third", bone=bone)
                    s.sweep([a - vec(0, 0, .03 * k), a + vec(x * .02 * k, 0, .06 * k), a + vec(x * .00, (-dy) * .12 * k, .13 * k)], [.050 * k, .042 * k, .020 * k], "leather", s.segments(7, 5, 3))
        elif kind == "han" and detail < 2:
            for dy in (.24, -.24):
                arch = [seat(y + dy * k, a, .055 * k) + vec(0, 0, .05 * k * math.cos(a)) for a in np.linspace(-1.0, 1.0, s.segments(9, 6, 4))]
                s.use("fixed", (.35, .16, .10), bone=bone)
                s.sweep(arch, .026 * k, "wood", 5, flat=2.2, up=vec(0, 1, 0))
        # The girth.
        strap(q, s, [q.girth(y + .06 * k, a, 0) for a in np.linspace(.9, 2 * math.pi - .9, s.segments(16, 9, 6))], .026 * k)
        return finish(s, q.k)
    return make


def pelt(y0=.34, y1=-.36, low=1.25):
    """The skin of a big cat or a bear as a saddle, with paws hanging down."""
    def make(q, detail):
        s = Part(detail).use("second")
        k = q.b.joints["body"][2] / 1.13
        n, m = s.segments(20, 10, 6), s.segments(8, 4, 3)
        rows = []
        for i in range(m + 1):
            t = i / m
            ragged = 1 + .10 * math.sin(i * 2.7)
            paws = .42 * (math.exp(-((t - .12) / .10) ** 2) + math.exp(-((t - .88) / .10) ** 2))
            rows.append([q.girth((y0 + (y1 - y0) * t + .02 * math.sin(j * 1.9)) * k, u * (low * .72 * ragged + paws), .046 + .006 * math.sin(j * 3 + i)) for j, u in enumerate(np.linspace(-1, 1, n + 1))])
        s.rows(rows, [[s.strip("fur", j * .16, .02 + .96 * i / m) for j in range(n + 1)] for i in range(m + 1)], [q.bind(r) for r in rows])
        return finish(s, q.k)
    return make


def barding(strip="scales", front=True, back=False, slot="metal", low=1.9, out=.040, bib=(.42, -.62)):
    """Armour for the horse: over chest and shoulders, and over the hips for the heaviest."""
    def make(q, detail):
        s = Part(detail)
        k = q.b.joints["body"][2] / 1.13
        n, m = s.segments(20, 11, 7), s.segments(7, 4, 3)
        parts = []
        if front:
            parts.append((q.b.body[0][0] + .10 * k, q.b.body[2][0] + .20 * k))
        if back:
            parts.append((q.b.body[2][0] - .22 * k, q.b.body[-2][0] - .03 * k))
        for y0, y1 in parts:
            rows = [[q.girth(y0 + (y1 - y0) * i / m, u * low, out * k + .012 * k * abs(u)) for u in np.linspace(-1, 1, n + 1)] for i in range(m + 1)]
            s.use(slot)
            s.rows(rows, [[s.strip(strip, (y0 - y1) * i / m * q.k, 0) for j in range(n + 1)] for i in range(m + 1)] if False else [[s.strip(strip, abs(j / n - .5) * 2.6 * k, .03 + .94 * i / m) for j in range(n + 1)] for i in range(m + 1)], [q.bind(r) for r in rows])
            if detail < 2:
                s.use("player")
                for r in (0, n):
                    edge = [row[r] for row in rows]
                    down = [p + vec(0, 0, .055 * k) for p in edge]
                    lift = [p + unit(vec(p[0], 0, 0)) * .008 for p in edge]
                    s.rows([lift, [p + unit(vec(p[0], 0, 0)) * .008 for p in down]], [[s.strip("border_stripes", i * .1, v) for i in range(m + 1)] for v in (1, 0)], [q.bind(edge)] * 2, flip=r == 0)
        if front:                   # the front of the chest is closed by a bib
            c = vec(0, -(q.b.body[1][0] - .05 * k), q.b.body[1][1])
            g = [[q.ray(c, vec(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)), 1.1 * k, outer=False) for a in np.linspace(-1.5, 1.5, s.segments(12, 7, 5) + 1)] for e in np.linspace(*bib, s.segments(6, 4, 2) + 1)]
            g = [[p + q.flesh.normal(np.array([p]))[0] * (out + .008) * k for p in row] for row in g]
            s.use(slot)
            s.rows(g, [[s.strip(strip, j * .12, .03 + .94 * i / (len(g) - 1)) for j in range(len(g[0]))] for i in range(len(g))], [q.bind(r) for r in g], flip=True)
        return finish(s, q.k)
    return make


def chamfron(plume=False, slot="metal", strip="bronze"):
    """A plate for the face."""
    def make(q, detail):
        s = Part(detail)
        k = q.b.joints["body"][2] / 1.13
        n, m = s.segments(8, 5, 3), s.segments(7, 4, 3)
        way = unit(q.head[-1] - q.head[0])
        up = unit(np.cross(vec(1, 0, 0), way))
        up = -up if up[2] < 0 else up
        rows = []
        for i in range(m + 1):
            t = .10 + .80 * i / m
            c = q.on_head(t)
            half = 1.05 * (1 - .35 * i / m)
            rows.append([(lambda p, d: p + d * .012 * k)(q.ray(c, d, .4 * k, outer=False), d) for d in (unit(vec(1, 0, 0) * math.sin(u * half) + up * math.cos(u * half)) for u in np.linspace(-1, 1, n + 1))])
        s.use(slot, bone=[(BONE["head"], 1.0)])
        s.rows(rows, [[s.strip(strip, j * .05, .05 + .9 * i / m) for j in range(n + 1)] for i in range(m + 1)], flip=True)
        if plume:
            a = q.scalp(.04, 0, .01)[0]
            s.use("player", bone=[(BONE["head"], 1.0)])
            s.sweep([a, a + up * .10 * k - way * .02 * k, a + up * .20 * k - way * .10 * k, a + up * .16 * k - way * .22 * k], [.016 * k, .045 * k, .050 * k, .008 * k], "hair", s.segments(7, 5, 3))
        return finish(s, q.k)
    return make


def frontlet(asian=False):
    """The armour on the brow of an elephant: plates of bronze that follow the skull, a cloth in the colour of the player below them, bosses."""
    def make(q, detail):
        s = Part(detail)
        n, m = s.segments(12, 7, 4), s.segments(9, 5, 3)
        inside = 1.50
        def skin(x, z, out):
            p = q.ray(vec(x, -inside, z), vec(0, -1, 0), .9, outer=False)
            return p + q.flesh.normal(p[None])[0] * out
        def sheet(z0, z1, shape, out, slot, strip, u=.05):
            rows = []
            for i in range(m + 1):
                z = z0 + (z1 - z0) * i / m
                half = float(np.interp(i / m, *shape))
                rows.append([skin(half * x, z, out) for x in np.linspace(-1, 1, n + 1)])
            s.use(slot, bone=[(BONE["head"], 1.0)])
            s.rows(rows, [[s.strip(strip, j * u, .04 + .92 * i / m) for j in range(n + 1)] for i in range(m + 1)], flip=True)
            edge = [r[0] for r in rows] + rows[-1][1:] + [r[-1] for r in rows[::-1]][1:]
            return edge
        top, low = (2.66, 1.96) if asian else (2.56, 1.92)
        sheet(top, low - .10, ((0, .3, .62, 1), (.16, .30, .26, .05)), .016, "player", "wool")
        edge = sheet(top - .03, low, ((0, .3, .62, 1), (.12, .255, .215, .035)), .034, "metal", "scales" if asian else "bronze", .10)
        if detail < 2:
            s.use("metal", bone=[(BONE["head"], 1.0)])
            s.sweep(edge, [.014] * len(edge), "bronze", 4)
            for x, z, r in ((0, top - .24, .070), (.13, top - .30, .040), (-.13, top - .30, .040), (.09, top - .46, .034), (-.09, top - .46, .034), (0, top - .52, .030)):
                a = skin(x, z, .030)
                w = q.flesh.normal(a[None])[0]
                s.sweep([a, a + w * .022, a + w * .040], [r, r * .72, .004], "bronze", s.segments(9, 6, 4))
            for x in (-1, 1):                            # chains to the crown of the head
                path = [skin(x * (.12 + .10 * t), top - .03 + .20 * t * (1 - .3 * t), .014) for t in np.linspace(0, 1, 5)]
                s.use("third", bone=[(BONE["head"], 1.0)]), s.sweep(path, [.013] * 5, "leather", 4)
        return finish(s, q.k)
    return make


def tower(high=.62, wide=.44, long=.66, crenels=True):
    """The wooden tower on the back of an elephant."""
    def make(q, detail):
        s = Part(detail)
        bone = [(BONE["body"], 1.0)]
        y = .02
        top = q.girth(y, 0, .0)[2] + .09
        s.use("fixed", (.52, .36, .22), bone=bone)
        for x in (-1, 1):           # beams that lie on the padding
            s.box(place(np.eye(3), vec(x * wide * .8, -y, top - .16)), (.10, long * 2.1, .12), "wood", bevel=.02)
        s.box(place(np.eye(3), vec(0, -y, top - .05)), (wide * 2.05, long * 2.02, .05), "wood", bevel=.01)
        w = .045
        for (cx, cy), (sx, sy) in (((0, long), (wide * 2, w)), ((0, -long), (wide * 2, w)), ((wide, 0), (w, long * 2)), ((-wide, 0), (w, long * 2))):
            s.use("fixed", (.60, .43, .26), bone=bone)
            s.box(place(np.eye(3), vec(cx, -y + cy, top)), (sx, sy, high * .72), "wood", bevel=.008)
            if detail < 2:
                s.use("player", bone=bone)
                along = vec(1, 0, 0) if sy == w else vec(0, 1, 0)
                out = unit(vec(cx, cy, 0))
                half = (sx if sy == w else sy) / 2
                base = vec(cx, -y + cy, top + high * .12) + out * (w / 2 + .010)
                a, c = base - along * half, base + along * half
                r = [[a + vec(0, 0, high * .46), c + vec(0, 0, high * .46)], [a, c]]
                flip = np.cross(c - a, vec(0, 0, -1)) @ out < 0
                s.rows(r, [[s.strip("border_meander", 0, v), s.strip("border_meander", half * 5, v)] for v in (0, 1)], flip=flip)
                if crenels:
                    count = 3 if sy == w else 4
                    s.use("fixed", (.52, .36, .22), bone=bone)
                    for i in range(count):
                        p = vec(cx, -y + cy, top + high * .72) + along * ((i + .5) / count * 2 - 1) * half
                        s.box(place(np.eye(3), p), (sx / count * .62 if sy == w else w, sy / count * .62 if sy != w else w, high * .22), "wood", bevel=.006)
        if detail == 0:             # ropes around the belly
            for yy in (.34, -.30):
                strap(q, s, [q.girth(yy, a, 0) for a in np.linspace(.75, 2 * math.pi - .75, 26)], .030, "fixed", "wicker", out=.040)
            for x in (-1, 1):       # round shields at the sides
                for yy in (-.32, .30):
                    s.use("player", bone=bone)
                    m_ = place(frame(vec(x, 0, 0), vec(0, 0, 1)), vec(x * (wide + .03), -y + yy, top + high * .34))
                    s.tube(m_, [(0, .17, .17), (.03, .16, .16), (.055, .08, .08), (.06, .004, .004)], "leather", 14)
                    s.use("metal", bone=bone)
                    s.tube(m_, [(.03, .055, .055), (.075, .035, .035), (.085, .003, .003)], "bronze", 9)
        return finish(s, q.k)
    return make


def pack(goods="baskets"):
    """Load of a trader or a working animal."""
    def make(q, detail):
        s = Part(detail)
        k = q.b.joints["body"][2] / 1.13
        bone = [(BONE["body"], 1.0)]
        y = q.b.body[2][0] - .04 * k
        for x in (-1, 1):
            side = q.girth(y, x * 1.45, .02)
            c = side + vec(x * .15 * k, 0, 0)
            if goods == "baskets":
                s.use("fixed", (.74, .58, .36), bone=bone)
                s.tube(place(np.eye(3), c - vec(0, 0, .26 * k)), [(0, .13 * k, .19 * k), (.18 * k, .16 * k, .23 * k), (.40 * k, .17 * k, .24 * k)], "wicker", s.segments(12, 8, 5), cap=(True, False), inside=True)
                s.use("fixed", (.80, .30, .16), bone=bone)
                for i in range(s.segments(7, 4, 2)):
                    a = i * 2.4
                    s.tube(place(np.eye(3), c + vec(.09 * math.cos(a) * k, .14 * math.sin(a) * k, .05 * k)), [(0, .02, .02), (.045 * k, .055 * k, .055 * k), (.10 * k, .01, .01)], "leather", s.segments(7, 5, 3))
            elif goods == "jars":
                for dy in (-.17, .17):
                    s.use("fixed", (.76, .44, .28), bone=bone)
                    s.tube(place(turn(y=x * 6), c + vec(0, dy * k, -.30 * k)), [(0, .02, .02), (.10 * k, .085 * k, .085 * k), (.30 * k, .120 * k, .120 * k), (.42 * k, .07 * k, .07 * k), (.46 * k, .045 * k, .045 * k), (.54 * k, .055 * k, .055 * k)], "quilt", s.segments(10, 7, 5), cap=(True, True))
            else:
                s.use("second", bone=bone)
                s.box(place(np.eye(3), c - vec(0, 0, .22 * k)), (.26 * k, .56 * k, .36 * k), "wool", bevel=.07 * k)
                s.use("third", bone=bone)
                for dy in (-.15, .15):
                    s.box(place(np.eye(3), c + vec(0, dy * k, -.225 * k)), (.28 * k, .035 * k, .37 * k), "leather", bevel=.0)
        s.use("player", bone=bone)
        top = q.girth(y, 0, .02)
        s.tube(place(turn(x=90), top + vec(0, .30 * k, .08 * k)), [(0, .10 * k, .09 * k), (.03 * k, .13 * k, .11 * k), (.57 * k, .13 * k, .11 * k), (.60 * k, .10 * k, .09 * k)], "wool", s.segments(12, 8, 5), cap=(True, True))
        s.use("third", bone=bone)
        for a in (.30, -.30):
            strap(q, s, [q.girth(y + a * .5 * k, t, 0) for t in np.linspace(1.0, 2 * math.pi - 1.0, s.segments(16, 9, 6))], .020 * k)
        return finish(s, q.k)
    return make


HORSE_TAIL = tail([(-.870, 1.375), (-.925, 1.365), (-.975, 1.30), (-1.005, 1.18), (-1.02, 1.02), (-1.015, .84), (-1.00, .66), (-.985, .50), (-.975, .40)], [.030, .044, .056, .070, .080, .080, .066, .040, .006])
MOUNT = {
    "bridle": bridle(), "bridle.short": bridle(short=True), "yoke": yoke_pad, "cloth": cloth(.36, -.36, 1.28), "cloth.long": cloth(.34, -.62, 1.55, border="border_waves", fringe=True), "saddle": saddle(), "saddle.han": saddle("han"), "pelt": pelt(),
    "harness": harness(), "harness.rich": harness(9, tassels=True), "scales": barding("scales", True, False), "lamellar": barding("lamellar", True, True), "mail": barding("mail", True, False), "chest": barding("bronze", True, False, out=.034),
    "chamfron": chamfron(), "chamfron.plume": chamfron(True), "pack.baskets": pack("baskets"), "pack.jars": pack("jars"), "pack.bales": pack("bales"),
}
EXTRAS.update({
    "horse": {"ears": ears(.165, .078, .035, 30, [(0, 0, 0), (0.072, 0.030, .45), (0.158, 0.070, .80), (0.028, 0.100, 1.0)], (.62, .78, 0), 'leaf', inner=(.50, .40, .34)), "mane": mane(.235), "mane.short": mane(.085, both=True, upright=True, forelock=False), "tail": HORSE_TAIL, **MOUNT},
    "donkey": {"ears": ears(.270, .088, .035, 30, [(0, 0, 0), (0.117, 0.006, .45), (0.223, 0.014, .80), (0.158, 0.020, 1.0)], (.55, .83, 0), 'long', inner=(.74, .66, .58)), "mane": mane(.065, both=True, upright=True, forelock=False), "tail": tuft(.24, .035), "pack.baskets": pack("baskets"), "pack.jars": pack("jars"), "pack.bales": pack("bales"), "cloth": cloth(.28, -.26, 1.25), "bridle": bridle(False, False)},
    "zebra": {"ears": ears(.165, .088, .035, 32, [(0, 0, 0), (0.108, 0.018, .45), (0.207, 0.042, .80), (0.142, 0.060, 1.0)], (.55, .83, 0), 'round', inner=(.62, .54, .48)), "mane": mane(.090, both=True, upright=True, forelock=False), "tail": tuft(.26, .035)},
    "camel": {"ears": ears(.095, .060, .06, 42, [(0, 0, 0), (0.180, -0.090, .45), (0.320, -0.210, .80), (0.320, -0.300, 1.0)], (.75, .65, 0), 'round', inner=(.60, .48, .38)), "tail": tuft(.26, .034), "bridle": bridle(), "cloth": cloth(.40, -.52, 1.25, fringe=True, border="border_diamonds"), "harness": harness(7, tassels=True), "pack.baskets": pack("baskets"), "pack.jars": pack("jars"), "pack.bales": pack("bales")},
    "elephant_african": {"ears": elephant_ears(1.00, 1.12), "tusks": tusks([(0, 0, 0), (.012, .060, -.150), (.045, .24, -.36), (.060, .50, -.46), (.040, .76, -.40), (.0, .94, -.24)], [.056, .058, .054, .045, .030, .005], (.170, 1.83, 1.81)), "tail": tuft(.22, .035),
                         "cloth": cloth(.52, -.72, 1.35, border="border_waves", fringe=True, out=.035), "tower": tower(), "platform": tower(.36, .46, .60, False), "harness": harness(7), "chamfron": frontlet(), "scales": barding("scales", True, False, low=1.5, out=.05, bib=(-.42, -.95)), "bridle": bridle(True, False)},
    "elephant_asian": {"ears": elephant_ears(.66, .74, True), "tusks": tusks([(0, 0, 0), (.012, .060, -.150), (.035, .22, -.32), (.045, .42, -.38), (.025, .60, -.33), (-.01, .74, -.21)], [.048, .050, .046, .038, .025, .005], (.170, 1.83, 1.81)), "tail": tuft(.22, .035),
                       "cloth": cloth(.52, -.72, 1.35, border="border_lotus", fringe=True, out=.035), "tower": tower(crenels=False), "platform": tower(.36, .46, .60, False), "harness": harness(7, tassels=True), "chamfron": frontlet(True), "scales": barding("scales", True, False, low=1.5, out=.05, bib=(-.42, -.95)), "lamellar": barding("lamellar", True, True, low=1.45, out=.05, bib=(-.42, -.95)), "bridle": bridle(True, False), "baskets": pack("baskets")},
    "cow": {"ears": ears(.205, .115, .09, 72, [(0, 0, 0), (.38, -0.024, 0.050), (.74, -0.060, 0.100), (1.0, -0.060, 0.060)], (.10, .92, -.35), 'leaf', inner=(.72, .54, .48)), "horns": horns([(0, 0, 0), (.09, .01, .02), (.16, .05, .07), (.18, .09, .15), (.16, .11, .21)], [.034, .031, .025, .015, .003], .015, 52), "tail": tuft(.24, .045)},
    "bull": {"ears": ears(.215, .120, .09, 72, [(0, 0, 0), (.38, -0.024, 0.030), (.74, -0.060, 0.060), (1.0, -0.060, 0.010)], (.10, .92, -.35), 'leaf', inner=(.62, .46, .40)), "horns": horns([(0, 0, 0), (.15, .02, .01), (.27, .10, .05), (.30, .19, .15), (.27, .24, .23)], [.047, .043, .034, .020, .003], .015, 52), "tail": tuft(.26, .048)},
    "zebu": {"ears": ears(.255, .110, .09, 74, [(0, 0, 0), (.38, -0.024, -0.140), (.74, -0.060, -0.280), (1.0, -0.060, -0.500)], (.0, .95, .10), 'long', inner=(.70, .54, .48)), "horns": horns([(0, 0, 0), (.05, -.03, .10), (.10, -.06, .20), (.11, -.05, .29), (.09, -.02, .37)], [.036, .033, .025, .015, .003], .015, 42), "tail": tuft(.26, .045)},
    "sanga": {"ears": ears(.200, .105, .11, 74, [(0, 0, 0), (.38, -0.024, -0.010), (.74, -0.060, -0.020), (1.0, -0.060, -0.070)], (.10, .92, -.35), 'leaf', inner=(.68, .52, .46)), "horns": horns([(0, 0, 0), (.16, .0, .08), (.34, .03, .30), (.40, .03, .60), (.33, -.02, .92), (.22, -.06, 1.06)], [.064, .060, .050, .037, .019, .003], .015, 44), "tail": tuft(.26, .045)},
    "muskox": {"ears": ears(.120, .070, .16, 76, [(0, 0, 0), (.38, -0.024, -0.075), (.74, -0.060, -0.150), (1.0, -0.060, -0.250)], (.10, .92, -.35), 'leaf', inner=(.44, .35, .29)), "horns": horns([(-.075, .0, .012), (.02, .015, .022), (.095, .03, -.055), (.125, .06, -.20), (.155, .14, -.245), (.180, .21, -.15)], [.062, .058, .046, .033, .021, .003], .07, 40, tint=(.50, .43, .34), steps=5, flat=.7), "coat": None, "tail": tuft(.10, .05)},
    "wildebeest": {"ears": ears(.185, .072, .10, 72, [(0, 0, 0), (.38, -0.024, 0.010), (.74, -0.060, 0.020), (1.0, -0.060, -0.100)], (.10, .92, -.35), 'long', inner=(.44, .38, .34)), "horns": horns([(-.02, 0, 0), (.12, .03, -.03), (.24, .05, .00), (.28, .06, .12), (.22, .05, .24)], [.055, .044, .034, .022, .003], .02, 34, tint=(.36, .32, .29)), "mane": mane(.16, end=.85, forelock=False), "tail": tuft(.42, .05), "beard": None},
    "deer": {"ears": ears(.165, .078, .055, 48, [(0, 0, 0), (.34, -.02, .34), (.66, -.02, .62), (.86, .0, .84)], (.40, .90, 0), 'leaf', inner=(.80, .72, .62)), "antlers": horns([(0, 0, 0), (.05, -.08, .16), (.14, -.13, .33), (.17, -.08, .50), (.13, .02, .66)], [.024, .020, .018, .014, .003], .03, 30, tint=(.60, .47, .32), dark=False, strip='wood', sink=.01, extra=((0, [(.0, .0, .03), (.03, .10, .07), (.05, .17, .17)], [.016, .012, .002]), (1, [(0, 0, 0), (.04, .08, .05), (.06, .13, .14)], [.014, .010, .002]), (2, [(0, 0, 0), (.02, .10, .06), (.03, .15, .16)], [.014, .010, .002]), (3, [(0, 0, 0), (.06, -.05, .09), (.08, -.06, .18)], [.012, .009, .002]), (3, [(0, 0, 0), (.02, .06, .08), (.05, .09, .16)], [.011, .008, .002])))},
    "gazelle": {"ears": ears(.125, .050, .055, 46, [(0, 0, 0), (.30, -.04, .36), (.56, -.04, .70), (.70, .0, .94)], (.45, .88, 0), 'long', inner=(.86, .80, .70)), "horns": horns([(0, 0, 0), (.015, -.05, .10), (.040, -.10, .20), (.052, -.09, .30), (.040, -.05, .37)], [.018, .017, .014, .010, .002], .10, 24, tint=(.36, .30, .26), dark=False, rings=.10, sink=.008)},
    "goat": {"ears": ears(.145, .058, .10, 66, [(0, 0, 0), (.38, -0.008, -0.010), (.74, -0.020, -0.020), (1.0, -0.020, -0.180)], (.15, .90, -.30), 'long', inner=(.72, .56, .48)), "horns": horns([(0, 0, 0), (.025, -.05, .12), (.06, -.16, .19), (.095, -.27, .16), (.12, -.31, .07)], [.026, .025, .021, .013, .002], .06, 24, tint=(.62, .55, .44), rings=.07, sink=.01, flat=1.25, dark=False),
             "beard": None},
    "sheep": {"ears": ears(.130, .058, .15, 68, [(0, 0, 0), (.38, -0.008, -0.050), (.74, -0.020, -0.100), (1.0, -0.020, -0.240)], (.15, .90, -.30), 'leaf', inner=(.66, .50, .44)), "horns": horns([(0, 0, 0), (.05, -.06, .03), (.09, -.10, -.04), (.11, -.05, -.12), (.125, .04, -.11), (.155, .075, -.03), (.185, .05, .02)], [.034, .033, .030, .025, .018, .010, .002], .07, 36, tint=(.70, .61, .47), rings=.07, sink=.01, steps=5, dark=False)},
    "pig": {"ears": ears(.170, .150, .10, 46, [(0, 0, 0), (.16, .16, .30), (.28, .50, .44), (.34, .86, .26)], (.18, .75, -.62), 'point', wrap=(95, 38), inner=(.80, .54, .48))},
    "boar": {"ears": ears(.150, .105, .06, 42, [(0, 0, 0), (0.153, 0.018, .45), (0.272, 0.042, .80), (0.272, 0.060, 1.0)], (.60, .80, 0), 'point', wrap=(120, 50), inner=(.40, .30, .25)), "tusks": tusks([(0, 0, 0), (.020, .020, .028), (.022, .010, .085)], [.013, .011, .002], (.050, .866, .452)), "mane": mane(.075, both=True, upright=True, forelock=False, thick=.02)},
    "lioness": {"ears": ears(.105, .118, .14, 47, [(0, 0, 0), (0.152, .02, .42), (0.304, .05, .78), (0.380, .08, 1.0)], (.42, .90, 0), 'round', wrap=(105, 70), inner=(.80, .70, .56)), "tail": tuft(.11, .032)},
    "lion": {"ears": ears(.110, .122, .15, 46, [(0, 0, 0), (0.160, .02, .42), (0.320, .05, .78), (0.400, .08, 1.0)], (.42, .90, 0), 'round', wrap=(105, 70), inner=(.70, .56, .42)), "tail": tuft(.13, .038)},
    "tiger": {"ears": ears(.100, .118, .14, 47, [(0, 0, 0), (0.152, .02, .42), (0.304, .05, .78), (0.380, .08, 1.0)], (.42, .90, 0), 'round', wrap=(105, 70), inner=(.88, .84, .76))},
    "bear": {"ears": ears(.105, .125, .10, 48, [(0, 0, 0), (0.168, .02, .42), (0.336, .05, .78), (0.420, .08, 1.0)], (.35, .93, 0), 'round', wrap=(100, 75), inner=(.42, .33, .27), sink=.02)},
    "mastiff": {"ears": ears(.125, .085, .11, 58, [(0, 0, 0), (.30, .06, .06), (.46, .16, -.34), (.40, .24, -.80)], (-.55, .25, -.4), 'flap', wrap=(60, 40), inner=(.62, .44, .36)), "collar": collar(), "coat": coat()}, "wolfhound": {"ears": ears(.120, .070, .11, 52, [(0, 0, 0), (.32, .04, .16), (.54, .10, -.12), (.56, .16, -.52)], (-.45, .45, -.4), 'flap', wrap=(70, 45), inner=(.60, .48, .42)), "collar": collar(False)},
    "wolf": {"ears": ears(.096, .074, .085, 45, [(0, 0, 0), (0.080, .02, .42), (0.160, .05, .78), (0.200, .08, 1.0)], (.28, .96, 0), 'point', wrap=(115, 55), inner=(.82, .74, .64))}, "fox": {"ears": ears(.076, .056, .085, 46, [(0, 0, 0), (0.096, .02, .42), (0.192, .05, .78), (0.240, .08, 1.0)], (.28, .96, 0), 'point', wrap=(112, 52), inner=(.92, .88, .82), sink=.006)},
    "giraffe": {"ears": ears(.230, .105, .10, 66, [(0, 0, 0), (.38, -0.040, 0.170), (.74, -0.100, 0.340), (1.0, -0.100, 0.340)], (.25, .95, -.10), 'leaf', inner=(.88, .80, .68)), "horns": horns([(0, 0, 0), (.005, -.03, .10), (.008, -.05, .17), (.008, -.055, .195)], [.034, .026, .034, .012], .14, 26, strip='fur', tint=(.36, .24, .16), dark=False), "mane": mane(.085, both=True, upright=True, forelock=False, end=.98, thick=.02), "tail": tuft(.42, .045)},
    "hippo": {"ears": ears(.095, .080, .13, 42, [(0, 0, 0), (0.180, .02, .42), (0.360, .05, .78), (0.450, .08, 1.0)], (.40, .90, 0), 'round', wrap=(120, 80), inner=(.66, .42, .38))},
    "rhino": {"ears": ears(.210, .115, .05, 44, [(0, 0, 0), (0.135, 0.030, .45), (0.255, 0.070, .80), (0.190, 0.100, 1.0)], (.45, .90, 0), 'long', wrap=(150, 80), inner=(.42, .37, .34)), "horns": None},
    "walrus": {"tusks": tusks([(0, 0, 0), (.005, .04, -.16), (.0, .03, -.36), (-.01, .0, -.52)], [.030, .029, .023, .005], (.066, 1.155, .945))},
    "rabbit": {"ears": ears(.108, .036, .12, 30, [(0, 0, 0), (.10, -.14, .42), (.17, -.30, .78), (.20, -.36, 1.0)], (.55, .80, .30), 'long', wrap=(125, 70), inner=(.84, .66, .58), sink=.003)},
    "crocodile": {"ridge": None},
    "chicken": {"wings": bird_wings(True, .085), "comb": comb(), "tail": plumes(7, .13, .035, .55, .85, droop=.2), "tail.rooster": plumes(11, .27, .032, .60, 1.05, droop=.75), "tail.peacock": plumes(26, .62, .060, .42, .10, eyes=True, droop=.22), "comb.small": comb(.6), "crown": plumes_crown},
    "gull": {"wings": bird_wings(False, .125, .72), "tail": plumes(6, .13, .045, .45, .02, droop=.0, slot="main")},
    "tuna": {"fins": fish_fins("tuna")}, "shark": {"fins": fish_fins("shark")}, "whale": {"fins": fish_fins("humpback"), "fins.short": fish_fins("fin")},
})


def beard(points, radii, slot="second", bone="head"):
    def make(q, detail):
        s = Part(detail).use(slot)
        s.sweep([vec(0, -y, z) for y, z in points], radii, "hair", s.segments(6, 4, 3), bind=[(BONE[bone], 1.0)], flat=.6, up=vec(1, 0, 0))
        return finish(s, q.k)
    return make


def nose_horns(q, detail):
    """Two of them, one behind the other, broad where they grow out of the skin."""
    s = Part(detail)
    way = unit(q.at(1) - q.at(0))
    up = vec(0, -q.line.up[0], q.line.up[1])
    for t, long, r in ((.855, .56, .098), (.615, .30, .080)):
        root, _ = q.scalp(t, 0, .03)
        path = np.array([(*(root + up * long * a + way * long * b), r * w) for a, b, w in ((0, 0, 1.0), (.16, .015, .78), (.42, .03, .52), (.72, -.01, .30), (1.0, -.13, .05))])
        line = spline(path, (3, 2, 1)[detail])
        s.use("fixed", (.44, .39, .34), bone=[(BONE["head"], 1.0)])
        s.sweep([p[:3] for p in line], [p[3] for p in line], "wood", s.segments(11, 7, 4), flat=.9)
    return finish(s, q.k)


def ridge(q, detail):
    """Two rows of spikes on the back and one on the tail of a crocodile."""
    s = Part(detail).use("main", (.40, .44, .30))
    n = s.segments(26, 14, 8)
    for x in (-.075, .075):
        for i in range(n):
            y = .62 - 1.9 * i / n
            p = q.ray(vec(x * max(1 - max(0, -y - .9) * 1.2, .1), -y, float(np.interp(-y, [-.8, .9, 1.45, 1.9, 2.45], [.30, .30, .25, .18, .10]))), vec(0, 0, 1), .4, outer=False)
            s.use("main", (.40, .44, .30), bone=q.bind([p])[0])
            s.tube(place(np.eye(3), p - vec(0, 0, .012)), [(0, .018, .040), (.042, .003, .010)], "leather", 4, cap=(False, True))
    return finish(s, q.k)


def strand(s, path, wide, across, bind, out, u=0.0, taper=(.30, 1.0, .72, .04)):
    """A pointed lock that is seen from outside only."""
    n = len(path) - 1
    rows, uv = [], []
    for i, p in enumerate(path):
        f = i / n
        w = wide * float(np.interp(f, np.linspace(0, 1, len(taper)), taper)) / 2
        way = unit(path[min(i + 1, n)] - path[max(i - 1, 0)])
        side = unit(across - way * (across @ way))
        up = np.cross(way, side)
        up = up if up @ out > 0 else -up
        rows.append([p - side * w, p + up * w * .55, p + side * w])
        uv.append([s.strip("hair", u + k * wide * .5, .04 + .92 * f) for k in (0, 1, 2)])
    facing(s, rows, uv, [[bind] * 3] * (n + 1), out)


def skirt(q, detail):
    """Long hair of a musk ox, almost down to the ground: many thin locks that begin at different heights and fall over each other."""
    s = Part(detail)
    rng = np.random.default_rng(3)
    count = (118, 44, 16)[detail]
    places = [(i, rng.random(), rng.random()) for i in range(count)]
    for sign in (-1, 1):
        for i, r0, r1 in sorted(places, key=lambda e: -e[1]):           # the lower ones lie below
            y = .66 - 1.46 * ((i * .618) % 1.0)
            angle = .95 + .80 * r0 + .10 * math.sin(y * 9)
            p = q.girth(y, sign * angle, .006)
            n = q.flesh.normal(p[None])[0]
            bone = q.bind([p])[0]
            l = (.24 + .20 * r0) * (.78 + .44 * r1)
            out = unit(vec(sign, 0, 0) * .8 + n * .5)
            shade = (.62 + .34 * r0) * (.80 + .40 * rng.random())
            warm = rng.random() * .25
            s.use("main", tuple(v * shade for v in (.50 + .12 * warm, .38 + .06 * warm, .28)))
            drift = .07 * (rng.random() - .35)
            path = [p - n * .012 + vec(0, 0, .02), p + out * .030 + vec(0, drift * .3, -l * .30), p + out * .038 + vec(0, drift * .7, -l * .66), p + out * .014 + vec(0, drift, -l)]
            strand(s, path, (.042, .085, .17)[detail] * (.8 + .5 * rng.random()), vec(rng.normal(0, .25), 1, 0), bone, out, u=i * .31)
    return finish(s, q.k)


def throat_beard(q, detail):
    """Hair hanging from chin to breast; it grows out of the skin of the throat."""
    s = Part(detail)
    rng = np.random.default_rng(4)
    count = (58, 22, 8)[detail]
    for i in range(count):
        f = (i + .5) / count
        y = 1.235 - .56 * f
        x = rng.normal(0, .016)
        p = q.ray(vec(x, -y, .30), vec(0, 0, 1), 1.3, outer=False)
        l = .21 * math.sin(math.pi * (.20 + .70 * f)) * (.72 + .5 * rng.random())
        tone = .62 + .55 * rng.random()
        s.use("second", (tone,) * 3)
        bone = q.bind([p])[0]
        side = 1 if rng.random() > .5 else -1
        drift = .02 + .05 * rng.random()
        path = [p + vec(0, 0, .025), p + vec(side * .012, drift * .3, -l * .34), p + vec(side * .012, drift * .7, -l * .70), p + vec(side * .002, drift, -l)]
        for o in (1, -1):
            strand(s, path, (.030, .055, .11)[detail] * (.8 + .5 * rng.random()), vec(rng.normal(0, .35), 1, 0), bone, vec(o, 0, 0), u=i * .3)
    return finish(s, q.k)


def goatee(q, detail):
    s = Part(detail).use("second")
    a = q.at(.86, -.27)
    for k in range(s.segments(6, 3, 1)):
        x = (k - 2.5) * .006 if detail == 0 else 0
        l = .15 * (1 + .25 * math.sin(k * 2.7))
        s.use("second", (.8 + .2 * (k % 2),) * 3)
        lock(s, [a + vec(x, .02 * (k % 3 - 1), .02), a + vec(x * 1.6, .012 + .02 * (k % 3 - 1), -l * .4), a + vec(x * 1.2, .03 + .014 * (k % 3 - 1), -l)], .028 if detail == 0 else .05, vec(.35, 1, 0) if k % 2 else vec(1, .3, 0), [(BONE["jaw"], .6), (BONE["head"], .4)], u=k * .3)
    return finish(s, q.k)


EXTRAS["goat"]["beard"] = goatee
EXTRAS["wildebeest"]["beard"] = throat_beard
EXTRAS["muskox"]["coat"] = skirt
EXTRAS["rhino"]["horns"] = nose_horns
EXTRAS["crocodile"]["ridge"] = ridge
