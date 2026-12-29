"""Ships and boats of all peoples: planked hulls with oars, sails, towers and crew.

The water lies at z = 0, the bow looks towards -y. Bones are only movements: `ship_teams` moves whole rows of oars at once.
"""
import functools
import math

import numpy as np

import body
import gear
import library
import moves
from engines import STRAW, add, amphora, ball, barrel, bale, boards, coil, crate, keeping, moved, nails, rope, sack, shield_at
from machines import DARK, EYE, IRON, MACHINES, PALE, ROPE, WOOD, beam, machine
from mesh import Part
from rig import HUMAN, frame, place, solve, turn, unit, vec

BONES = ("hull", "oars_r", "oars_l", "high_r", "high_l", "row", "sail", "sail_2", "flag", "rudder", "net", "wheel")
S = {n: i for i, n in enumerate(BONES)}
PITCH, LEAD, LINEN, MAT = (.17, .14, .13), (.42, .44, .47), (.93, .88, .76), (.80, .62, .36)
SHIPS = {}          # name -> what the movements have to know


class Hull:
    """The shape: `u` goes from the bow (-1) to the stern (1), `g` from the keel (0) to the rail (1)."""

    def __init__(self, long, wide, side=1.7, draft=1.0, bow=(1.2, 1.0), stern=(1.8, .8), full=(2.2, 2.6), section=.62, flat=.75, mid=0.0, blunt=(0.0, 0.0)):
        self.long, self.wide, self.side, self.draft, self.bow, self.stern, self.full, self.section, self.flat, self.mid, self.blunt = long, wide, side, draft, bow, stern, full, section, flat, mid, blunt

    def half(self, u):
        k = 0 if u < 0 else 1
        w = max(0.0, 1 - abs(u) ** self.full[k]) ** .70
        return self.wide / 2 * (self.blunt[k] + (1 - self.blunt[k]) * w)

    def rail(self, u):
        rise = self.bow[0] if u < 0 else self.stern[0]
        return self.side + rise * max(0.0, (abs(u) - .45) / .55) ** 2.2

    def keel(self, u):
        a = max(0.0, (abs(u) - .70) / .30)
        up = .72 if (u > 0) else .45
        return -self.draft + (self.rail(u) + self.draft) * up * a ** 2.4

    def point(self, u, g, out=0.0):
        x = (self.half(u) + out) * math.sin(g * math.pi / 2) ** self.section
        low, high = self.keel(u), self.rail(u)
        z = low + (high - low) * (1 - math.cos(g * math.pi / 2)) ** self.flat
        rake = self.bow[1] if u < 0 else self.stern[1]
        y = self.long / 2 * u + math.copysign(1, u) * rake * abs(u) ** 5 * (z + self.draft) / (self.side + self.draft)
        return vec(x, y, z)

    def at_height(self, u, z):
        """The share g at which the side reaches this height."""
        low, high = self.keel(u), self.rail(u)
        s = min(max((z - low) / max(high - low, 1e-3), 0.0), 1.0) ** (1 / self.flat)
        return min(math.acos(1 - s) / (math.pi / 2), 1.0)

    def inner(self, u, z, off=.10):
        p = self.point(u, self.at_height(u, z))
        return vec(max(p[0] - off, .01), p[1], z)


def spread(a, b, n):
    """Places along the ship that come closer together near the ends."""
    return [a + (b - a) * (.5 - .5 * math.cos(math.pi * i / (n - 1))) * .55 + (b - a) * i / (n - 1) * .45 for i in range(n)]


def shell(s, h, tint=WOOD, bottom=PITCH, bands=(), clinker=False, planks=11, inside=True, inner_low=.35, seed=1, stripe=None, strip="wood"):
    """Planks on both sides; `bands` = {number of plank from above: (slot, tint)}."""
    bands = dict(bands)
    n = s.segments(37, 19, 9)
    k = planks if s.detail == 0 else max(5, planks // 2) if s.detail == 1 else 3
    us = spread(-1, 1, n)
    rng = np.random.default_rng(seed)
    edges = [(i / k) ** .85 for i in range(k + 1)]
    for x in (-1, 1):
        mirror = vec(x, 1, 1)
        for j in range(k):
            from_top = k - 1 - j
            shade = .86 + .22 * rng.random()
            band = bands.get(from_top if s.detail == 0 else from_top * 2 if s.detail == 1 else from_top * 3)
            out0 = .055 if clinker else .0
            low, high = [h.point(u, edges[j], out0) * mirror for u in us], [h.point(u, edges[j + 1], .0) * mirror for u in us]
            walked = np.cumsum([0] + [float(np.linalg.norm(b - a)) for a, b in zip(high, high[1:])])
            wet = high[n // 2][2] < .12
            if band and not wet:
                s.use(band[0], band[1] if len(band) > 1 else None, 0)
                kind = band[2] if len(band) > 2 else strip
            else:
                s.use("fixed", tuple(v * shade for v in (bottom if wet else tint)), 0)
                kind = strip
            s.rows([high, low], [[s.strip(kind, w + j * .37, v) for w in walked] for v in (.02, .98)], flip=x > 0)
        if inside:
            g0 = inner_low
            s.use("fixed", tuple(v * .70 for v in tint), 0)
            rows = [[h.point(u, g0 + (1 - g0) * i / 3) * mirror - vec(x * min(.12, h.half(u) * .6), 0, 0) for u in us] for i in (3, 2, 1, 0)]
            walked = np.cumsum([0] + [float(np.linalg.norm(b - a)) for a, b in zip(rows[0], rows[0][1:])])
            for a, b in zip(rows, rows[1:]):
                s.rows([a, b], [[s.strip("wood", w, v) for w in walked] for v in (.02, .98)], flip=x < 0)


def line(h, x, g, us, out=.0, up=0.0):
    return [h.point(u, g, out) * vec(x, 1, 1) + vec(0, 0, up) for u in us]


def wale(s, h, g, r=.09, slot="fixed", tint=DARK, us=(-.97, .97), out=.03, flat=1.0):
    n = s.segments(29, 15, 7)
    for x in (-1, 1):
        s.use(slot, tint, 0)
        s.sweep(line(h, x, g, np.linspace(us[0], us[1], n), out), r, "wood", s.segments(6, 4, 3), up=vec(1, 0, .01), flat=flat)


def spine(s, h, tint=DARK, r=.17, bow_top=0.0, stern_top=0.0, bow_extra=(), stern_extra=(), taper=(.8, .7)):
    """Keel with stem and sternpost; `*_extra` are points (y, z) that go on from the top."""
    s.use("fixed", tint, 0)
    n = s.segments(25, 13, 7)
    keel = [h.point(u, 0.0) - vec(0, 0, .06) for u in np.linspace(-1, 1, n)]
    bow = [h.point(-1, g) * vec(0, 1, 1) + vec(0, -.05, 0) for g in np.linspace(1, .12, s.segments(7, 5, 3))]
    stern = [h.point(1, g) * vec(0, 1, 1) + vec(0, .05, 0) for g in np.linspace(.12, 1, s.segments(7, 5, 3))]
    for i, p in enumerate(bow):
        p[2] += bow_top * (1 - i / (len(bow) - 1)) ** 2
    for i, p in enumerate(stern):
        p[2] += stern_top * (i / (len(stern) - 1)) ** 2
    ends = lambda extra, base: [base + vec(0, y, z) for y, z in extra]
    a, b = ends(reversed(bow_extra), bow[0]), ends(stern_extra, stern[-1])
    path = a + bow + keel[1:-1] + stern + b
    radii = [r * (taper[0] + (1 - taper[0]) * i / max(len(a), 1)) for i in range(len(a))] + [r] * (len(path) - len(a) - len(b)) + [r * (1 - (1 - taper[1]) * (i + 1) / max(len(b), 1)) for i in range(len(b))]
    s.sweep(path, radii, "wood", s.segments(8, 5, 4), up=vec(1, 0, 0), flat=.85)
    return path[0], path[-1]


def deck(s, h, z, u0=-.92, u1=.92, tint=PALE, hole=None, off=.10):
    """Boards along the ship; `hole` is (u0, u1, half width) of an open hold."""
    n, k = s.segments(25, 13, 7), s.segments(10, 6, 2)
    us = np.linspace(u0, u1, n)
    level = lambda u: z(u) if callable(z) else z
    for c in range(k):
        a, b = -1 + 2 * c / k, -1 + 2 * (c + 1) / k
        f = .84 + .24 * ((c * 5) % 7) / 6
        s.use("fixed", tuple(v * f for v in tint), 0)
        for i in range(n - 1):
            if hole and hole[0] < (us[i] + us[i + 1]) / 2 < hole[1] and abs(a + b) / 2 < hole[2]:
                continue
            p = [[h.inner(u, level(u), off) * vec(q, 1, 1) for u in us[i:i + 2]] for q in (a, b)]
            y = [p[0][0][1], p[0][1][1]]
            s.rows(p, [[s.strip("wood", w, v) for w in y] for v in (.02, .98)], flip=True)
    if hole:
        s.use("fixed", tuple(v * .5 for v in tint), 0)


def eye(s, h, u, z, size=.42, iris=(.12, .22, .45)):
    """Painted eyes look out for the ship."""
    if s.detail == 2:
        return
    for x in (-1, 1):
        g = h.at_height(u, z)
        c, d = h.point(u, g, .02) * vec(x, 1, 1), h.point(u + .02, g, .02) * vec(x, 1, 1)
        out = unit(np.cross(vec(0, 0, 1), d - c)) * (1 if x > 0 else 1)
        if out[0] * x < 0:
            out = -out
        m = place(frame(out, vec(0, 0, 1)), c + out * .03)
        n = s.segments(16, 9)
        almond = lambda k, a: 1.0 if k else 1.0
        for r, tint, up in ((size, (.96, .94, .88), 0), (size * .50, iris, .02), (size * .24, (.05, .05, .06), .035)):
            s.use("fixed", tint, 0)
            wide = 1.55 if tint[0] > .9 else 1.0
            s.tube(m @ place(EYE, vec(0, 0, up)), [(0, r * wide, r * .92), (.012, r * wide * .98, r * .90), (.014, .004, .004)], "skin", n, power=2.0 if wide == 1 else 1.55)
        s.use("fixed", (.08, .07, .08), 0)
        s.sweep([(m @ np.append(vec(size * 1.65 * math.cos(a), size * 1.02 * math.sin(a), .02), 1))[:3] for a in np.linspace(0, 2 * math.pi, n + 1)], .035, "skin", 4, up=out, caps=False)


# Oars and rudders -----------------------------------------------------------------------------------------------------------


def oars(s, h, about, count, u0, u1, z, length, bones=("oars_r", "oars_l"), out=0.0, tint=PALE, blade="fixed", ports=True, paddles=False):
    """A bank on each side. All oars of a bank move together, so only the height and the distance of the locks matter."""
    lock = 0.0
    n = count if s.detail < 2 else max(3, count // 2)
    for i in range(n):
        u = u0 + (u1 - u0) * i / max(n - 1, 1)
        p = h.inner(u, z, -.04) + vec(out, 0, 0)
        lock = max(lock, p[0])
        for x in (-1, 1):
            a = p * vec(x, 1, 1)
            drop = z + .32
            flat = math.sqrt(max(length ** 2 - drop ** 2, .1))
            tip = a + vec(x * flat, 0, -drop)
            d = unit(tip - a)
            s.use("fixed", tint, S[bones[0 if x < 0 else 1]])
            s.rod(a - d * .8, tip - d * .9, .042, .036, "wood", s.segments(5, 4, 3), caps=False)
            s.use(blade, (.88, .80, .62) if blade == "fixed" else None, S[bones[0 if x < 0 else 1]])
            q = tip - d * 1.05
            w = .15
            s.rows([[q + vec(0, -.03, 0), q + d * .30 + vec(0, -w, 0), tip + vec(0, -w, 0)], [q + vec(0, .03, 0), q + d * .30 + vec(0, w, 0), tip + vec(0, w, 0)]], [[s.strip("wood", k * .4, v) for k in range(3)] for v in (.1, .7)], flip=x < 0)
            s.rows([[q + vec(0, -.03, -.03), q + d * .30 + vec(0, -w, -.03), tip + vec(0, -w, -.03)], [q + vec(0, .03, -.03), q + d * .30 + vec(0, w, -.03), tip + vec(0, w, -.03)]], [[s.strip("wood", k * .4, v) for k in range(3)] for v in (.1, .7)], flip=x > 0)
            if ports and s.detail == 0:
                s.use("fixed", (.10, .08, .08), 0)
                s.tube(place(frame(vec(x, 0, .05), vec(0, 0, 1)), a + vec(x * .015, 0, .02)), [(0, .13, .12), (.02, .12, .11), (.022, .004, .004)], "leather", 8)
    about.setdefault("banks", {})[bones] = (float(lock), z)
    s.use(bone=0)


def rudders(s, h, u=.80, length=4.2, tint=WOOD, z=None):
    z = z if z is not None else h.rail(u) - .1
    s.rudder = float(h.inner(u, z, -.16)[1])
    for x in (-1, 1):
        a = h.inner(u, z, -.16) * vec(x, 1, 1) + vec(0, 0, .55)
        b = vec(a[0] * 1.10, a[1] + length * .52, -1.25)
        d = unit(b - a)
        s.use("fixed", tint, S["rudder"])
        s.rod(a - d * .25, b, .075, .06, "wood", s.segments(7, 5, 3))
        side = unit(np.cross(d, vec(1, 0, 0)))
        m = b - d * length * .36
        for flip, off in ((x < 0, .035), (x > 0, -.035)):
            s.rows([[m - side * .05 + vec(off, 0, 0), m + d * .3 - side * .26 + vec(off, 0, 0), b - side * .26 + vec(off, 0, 0)], [m + side * .05 + vec(off, 0, 0), m + d * .3 + side * .26 + vec(off, 0, 0), b + side * .26 + vec(off, 0, 0)]], [[s.strip("wood", k * .5, v) for k in range(3)] for v in (.05, .95)], flip=flip != (off < 0) if x > 0 else flip == (off < 0))
        s.use("fixed", DARK, S["rudder"])
        s.rod(a, a + vec(-x * .75, .15, .20), .04, None, "wood", 5)
        s.use("fixed", ROPE, 0)
        if s.detail < 2:
            coil(s, a + d * .55, d, .08, .22, 3, .03)
    s.use(bone=0)


# Sails ------------------------------------------------------------------------------------------------------------------------


def mast(s, h, about, u, height, wide, high, kind="square", bone="sail", cloth=("main",), stripes=None, emblem=True, foot=None, base=0.0, tint=WOOD, bulge=.16, yard=None, brails=True, rake=0.0):
    """Mast with yard, sail and ropes. `cloth` = (slot[, tint[, strip]]), `stripes` = (slot, tint, number, "h" or "v")."""
    y = h.point(u, .5)[1]
    foot = foot if foot is not None else base
    top = vec(0, y + rake * height, base + height)
    s.use("fixed", tint, 0)
    s.rod(vec(0, y, base - .6), top, .17, .10, "wood", s.segments(10, 6, 4))
    s.use("metal", None, 0)
    s.tube(place(EYE, top), [(0, .13, .13), (.10, .18, .18), (.26, .08, .08), (.45, .005, .005)], "bronze", s.segments(8, 5, 3))
    b = S[bone]
    zt = base + height * .93
    zb = zt - high
    at = lambda z: y + rake * (z - base) - .22
    n, m = (13, 9) if s.detail == 0 else (7, 5) if s.detail == 1 else (4, 3)
    deep = wide * bulge
    if kind == "square":
        shape = lambda p, q: vec((p - .5) * wide * (1 - .06 * math.sin(math.pi * q)), at(zt - q * high) - deep * (math.sin(math.pi * min(max(p, .02), .98)) ** .7) * math.sin(math.pi * (.12 + .76 * q)) ** .8 * (.55 + .6 * q), zt - q * high * (1 - .05 * math.sin(math.pi * p)))
    else:                               # stiffened by battens; one side of the mast is wider
        shape = lambda p, q: vec((p - .32) * wide * (1 - .10 * q), at(zt - q * high) - deep * .35 * math.sin(math.pi * p) * (.3 + abs(math.sin(math.pi * q * 7)) * .35), zt - q * high + (.5 - p) * -high * .16 * (1 - q))
    columns = (n - 1) if not (stripes and stripes[3] == "v") else stripes[2] * (2 if s.detail == 0 else 1)
    strips = [(i / columns, (i + 1) / columns) for i in range(columns)] if stripes and stripes[3] == "v" else None
    slot = lambda c: s.use(c[0], c[1] if len(c) > 1 else None, b)
    strip = cloth[2] if len(cloth) > 2 else "linen"
    def panel(p0, p1, q0, q1, cols, rows, colour, strip=strip):
        slot(colour)
        grid = [[shape(p0 + (p1 - p0) * j / (cols - 1), q0 + (q1 - q0) * i / (rows - 1)) for j in range(cols)] for i in range(rows)]
        s.sheet(grid, strip, None, thickness=.03)
    if stripes and stripes[3] == "v":
        for i in range(stripes[2]):
            panel(i / stripes[2], (i + 1) / stripes[2], 0, 1, 3 if s.detail == 0 else 2, m, stripes[:2] if i % 2 else cloth[:2])
    elif stripes:
        for i in range(stripes[2]):
            panel(0, 1, i / stripes[2], (i + 1) / stripes[2], n, 3 if s.detail == 0 else 2, stripes[:2] if i % 2 else cloth[:2])
    else:
        rows = 4 if s.detail < 2 else 1
        for i in range(rows):
            panel(0, 1, i / rows, (i + 1) / rows, n, max(2, m // rows + 1), cloth[:2])
    s.use("fixed", tint, b)
    if kind == "square":
        half = wide / 2 * 1.10
        s.sweep([vec(-half, at(zt) - .02, zt + .02), vec(0, at(zt) - .05, zt + .10), vec(half, at(zt) - .02, zt + .02)], [.05, .10, .05], "wood", s.segments(7, 5, 3), up=vec(0, 0, 1))
        if s.detail == 0:               # rings and brails that gather the sail
            for i in range(1, 7):
                rope(s, shape(i / 7, .0) + vec(0, -.03, 0), shape(i / 7, .33) + vec(0, -.045, 0), .018)
                rope(s, shape(i / 7, .33) + vec(0, -.045, 0), shape(i / 7, .66) + vec(0, -.045, 0), .018)
                rope(s, shape(i / 7, .66) + vec(0, -.045, 0), shape(i / 7, 1.0) + vec(0, -.03, 0), .018)
            for i in range(9):
                coil(s, vec(-wide / 2 + wide * i / 8, at(zt) - .03, zt + .04), vec(1, 0, 0), .08, .08, 1, .02)
    else:
        rows = 8 if s.detail == 0 else 5 if s.detail == 1 else 3
        for i in range(rows):
            q = i / (rows - 1)
            s.sweep([shape(0, q) + vec(-.12, -.05, 0), shape(.5, q) + vec(0, -.06, 0), shape(1, q) + vec(.12, -.05, 0)], .065 if q in (0, 1) else .04, "wood", s.segments(6, 4, 3), up=vec(0, 0, 1))
        half = wide * .5
    if emblem and kind == "square" and s.detail < 2:
        c, r = shape(.5, .46), min(wide, high) * .27
        k = s.segments(20, 12)
        for side, off in ((1, -.07), (-1, .09)):      # a round picture on both sides
            s.use("main" if cloth[0] != "main" else "second", None, b)
            rings = (0, .5, 1.0)
            grid = [[shape(.5 + r * e * math.cos(a) / wide, .46 + r * e * math.sin(a) / high) + vec(0, off, 0) for a in np.linspace(0, 2 * math.pi, k + 1)] for e in rings]
            pic = [[(.5 + .48 * e * math.cos(a) * side, .5 + .48 * e * math.sin(a)) for a in np.linspace(0, 2 * math.pi, k + 1)] for e in rings]
            s.rows(grid, pic, flip=side < 0, cell=body.EMBLEM)
    # Standing ropes and those for the sail.
    bow, stern = h.point(-.93, 1.0), h.point(.90, 1.0)
    rope(s, top - vec(0, 0, .3), vec(0, bow[1], bow[2]), .028, bone=0)
    rope(s, top - vec(0, 0, .3), vec(0, stern[1], stern[2]), .028, bone=0)
    for x in (-1, 1):
        for du in ((-.03, .05, .13) if s.detail == 0 else (.08,)):
            p = h.point(u + du, 1.0)
            rope(s, top - vec(0, 0, .5), p * vec(x, 1, 1), .025, bone=0)
        if kind == "square":
            p = h.point(min(u + .42, .9), 1.0)
            rope(s, shape(0 if x < 0 else 1, 1.0), p * vec(x, 1, 1), .025, bone=0)
    about.setdefault("sails", {})[bone] = float(at((zt + zb) / 2))
    s.use(bone=0)
    return top


def streamer(s, at, long=1.6, high=.34, slot="player"):
    n = s.segments(9, 6, 3)
    s.use(slot, None, S["flag"] if abs(at[0]) < .01 else 0)
    s.sheet([[at + vec(.10 * math.sin(j * .9), -long * j / (n - 1), -.10 * j / (n - 1) + (.5 - i) * high * (1 - .7 * j / (n - 1))) for j in range(n)] for i in range(2)], "linen", None, thickness=.012)
    s.use(bone=0)


# People on board ----------------------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def figure(pieces, clip, t, detail, legs="standing"):
    """A person as finished mesh: points in the space of the figure, and which part belongs to the upper body."""
    pose = dict(next(c for c in moves.CLIPS if c.name == clip).pose(t))
    if legs == "rowing":
        pose.update({"pel": (0, 0, -1.06), "pel_r": (0, 0, 0), "fr": (-.20, -.86, .28), "fl": (.20, -.86, .28), "fr_r": (24, 0, 0), "fl_r": (24, 0, 0), "kr": (-.2, -1, 1), "kl": (.2, -1, 1), "hr": (-.22, -.80, 1.55), "hl": (.22, -.80, 1.55), "ar": (1, 0, 0), "al": (-1, 0, 0), "pr": (0, -.3, -1), "pl": (0, -.3, -1), "spine": (6, 0, 0)})
    elif legs == "sitting":
        pose.update({"pel": (0, 0, -1.06), "pel_r": (0, 0, 0), "fr": (-.22, -.66, .20), "fl": (.22, -.66, .20), "kr": (-.2, -1, 1), "kl": (.2, -1, 1)})
    bones = solve(pose)
    m = np.array([bones[n] @ np.linalg.inv(body.REST[n]) for n in HUMAN])
    upper = {i for i, n in enumerate(HUMAN) if n.startswith(("spine", "chest", "neck", "head", "arm", "fore", "hand", "weapon", "shield"))}
    out = []
    for name in pieces:
        p = library.PIECES[name][0](detail)
        if not p.points:
            continue
        points = np.column_stack((np.array(p.points), np.ones(len(p.points))))
        b, w = np.array(p.bones), np.array(p.weights)
        p.points = [q[:3] for q in sum(np.einsum("nij,nj->ni", m[b[:, k]], points) * w[:, k:k + 1] for k in range(4))]
        p.high = [sum(wk for bk, wk in zip(bs, ws) if bk in upper) > .5 for bs, ws in zip(p.bones, p.weights)]
        out.append(p)
    return out


SAILOR = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.bare", "tunic.sleeveless", "belt", "hair.short")
BARE = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.bare", "apron", "hair.short")


def small_person(s, at, facing, pieces, legs, size, moving):
    """The same from afar: a few tubes in the right colours."""
    m, far = place(turn(z=facing) * size, at), s.detail == 2
    p = lambda *v: (m @ np.array((*v, 1.0)))[:3]
    has = lambda *words: any(q.startswith(words) for q in pieces)
    high = S[moving] if moving else 0
    drop = 1.02 if legs != "standing" else 0.0
    hips, n = 1.98 - drop, 3 if far else 5
    trousers, clothed = has("trousers"), has("tunic", "gown", "cuirass")
    s.use("second" if trousers else "skin", None, 0)
    cloth = "linen" if trousers else "skin"
    if far and not drop:
        s.rod(p(0, 0, hips), p(0, 0, 0), .26, .20, cloth, 3, caps=False)
    elif not far:
        for x in (-1, 1):
            s.rod(p(x * .17, 0, hips), p(x * .22, -.80, .15) if drop else p(x * .22, .04 * x, .05), .15, .10, cloth, 4, caps=False)
    s.use("metal" if has("cuirass") else "main" if clothed else "skin", None, high)
    strip = "bronze" if has("cuirass") else "linen" if clothed else "skin"
    s.tube(m, [(hips - (.45 if clothed and not drop else .05), .38, .30), (hips + .35, .27, .20), (hips + 1.02, .42, .24), (hips + 1.18, .12, .12)], strip, n, cap=(False, True))
    s.use("skin", None, high)
    if not far:
        for x in (-1, 1):
            hand = p(x * .22, -.80, hips + .62) if drop else p(x * .46, -.25, hips - .05)
            s.rod(p(x * .42, 0, hips + 1.0), hand, .11, .08, "skin", 4, caps=False)
    s.tube(m, [(hips + 1.18, .12, .13), (hips + 1.38, .20, .23), (hips + 1.62, .20, .24)], "skin", n)
    s.use("metal" if has("helmet") else "second" if has("hat") else "hair", None, high)
    s.tube(m, [(hips + 1.58, .23, .27), (hips + 1.80, .19, .22), (hips + 1.90, .02, .02)], "bronze" if has("helmet") else "hair", n)
    for q in pieces:
        if q.startswith("shield."):
            shield_at(s, q[7:], p(.52, -.22, hips + .35), m[:3, :3] @ vec(.75, -.65, 0), size=.95, bone=high)
        elif q.startswith("weapon.") and not far:
            s.use("fixed", DARK, high)
            s.rod(p(-.50, -.35, .1), p(-.50, -.42, 5.0), .035, .02, "wood", 3, caps=False)


def person_on(s, at, facing, pieces=SAILOR, clip="idle.civil", t=.1, legs="standing", size=1.0, moving=None):
    """`moving`: bone of the upper body, for rowers."""
    s = getattr(s, "people", None) or s
    if s.detail:
        return small_person(s, at, facing, pieces, legs, size, moving)
    m = place(turn(z=facing) * size, at)
    for p in figure(tuple(pieces), clip, t, 2 if legs == "rowing" else 1, legs):
        first = len(s.points)
        add(s, p, m, 0)
        if moving:
            for i, up in enumerate(p.high):
                if up:
                    s.bones[first + i] = [S[moving], 0, 0, 0]


def rowers(s, h, count, u0, u1, z, off=.62, two=True, pieces=BARE, every=1, back=True):
    """People on benches, looking to the stern."""
    s.seat = z + .95
    for i in range(0, count, every):
        u = u0 + (u1 - u0) * i / max(count - 1, 1)
        p = h.inner(u, z + .6)
        s.use("fixed", tuple(v * .85 for v in WOOD), 0)
        if s.detail < 2:
            beam(s, vec(-p[0], p[1] - .30, z + .86), vec(p[0], p[1] - .30, z + .86), .34, .08)
        for x in ((-1, 1) if two else (0,)):
            if s.detail == 2 and i % 2:
                continue
            person_on(s, vec(x * max(p[0] - off, .35), p[1] - .30, z), 180, pieces, "idle.civil", (.13 * i + .4 * (x > 0)) % 1, "rowing", moving="row")


# Ends of the ships ------------------------------------------------------------------------------------------------------------


def ram_of(s, h, size=1.0, z=.12, slot="metal"):
    """The three-bladed bronze beak at the waterline."""
    y = h.point(-1, .25)[1] - .15
    s.use(slot, None, 0)
    m = place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, y, z))
    s.tube(m, [(-2.6 * size, .28 * size, .34 * size), (-1.0 * size, .50 * size, .66 * size), (.4 * size, .54 * size, .64 * size), (1.3 * size, .46 * size, .54 * size), (1.9 * size, .40 * size, .48 * size)], "bronze", s.segments(12, 8, 5), power=3.0, cap=(False, True))
    for dz in (-.36, 0, .36):
        s.box(m @ place(turn(z=90) @ EYE, vec(0, dz * size, 1.2 * size)), (.13 * size, 1.30 * size, 1.15 * size), "bronze", taper=.82)
    s.box(m @ place(EYE, vec(0, 0, 1.2 * size)), (.18 * size, 1.15 * size, 1.05 * size), "bronze", taper=.85)
    if s.detail < 2:                    # the small upper ram
        s.tube(place(frame(vec(0, -1, .06), vec(0, 0, 1)), vec(0, y + .2, z + 1.15 * size)), [(0, .16, .22), (.8 * size, .15, .19), (1.15 * size, .09, .12), (1.2 * size, .01, .01)], "bronze", 8)


def aphlaston(s, foot, size=1.0, slot="main", ribs=5):
    """The fan of curved boards at the stern of Greek and Roman warships."""
    n = s.segments(9, 6, 4)
    for i in range(ribs if s.detail < 2 else 2):
        f = i / max(ribs - 1, 1)
        path = []
        for t in np.linspace(0, 1, n):
            a = math.radians(-10 + (118 + 34 * f) * t)
            r = (1.9 + .75 * f) * size
            path.append(foot + vec(0, -r * (1 - math.cos(a)) * (.75 + .15 * f) + .35 * f * size, r * math.sin(a) * (.95 + .22 * f)))
        for x in (-.13 * size, .13 * size):
            s.use(slot if i % 2 else "second", None, 0)
            s.sweep([p + vec(x * (1 + .9 * k / (n - 1)), 0, 0) for k, p in enumerate(path)], [(.15 - .09 * k / (n - 1)) * size for k in range(n)], "wood", s.segments(6, 4, 3), up=vec(1, 0, 0))
    s.use("metal", None, 0)
    if s.detail < 2:
        for x in (-1, 1):
            s.tube(place(frame(vec(x, 0, 0), vec(0, 0, 1)), foot + vec(x * .20 * size, -.25 * size, 1.05 * size)), [(0, .30 * size, .30 * size), (.03, .28 * size, .28 * size), (.05, .12 * size, .12 * size), (.08, .004, .004)], "bronze", s.segments(14, 8))


def neck_head(s, path, radii, kind, slot="second", tint=None, metal="metal"):
    """A carved neck with the head of an animal at its end; the path runs upwards, the head looks along the last piece."""
    s.use(slot, tint, 0)
    s.sweep(path, radii, "wood", s.segments(10, 7, 4), up=vec(1, 0, 0), flat=1.15)
    end, d = np.asarray(path[-1], float), unit(np.asarray(path[-1], float) - np.asarray(path[-2], float))
    r = radii[-1]
    m = place(frame(d, vec(0, 0, 1)), end)
    n = s.segments(12, 8, 5)
    if kind == "goose":
        s.tube(m, [(-.1, r, r), (.25, r * 1.5, r * 1.55), (.55, r * 1.35, r * 1.35), (.85, r * .75, r * .60), (1.30, r * .50, r * .26), (1.42, .01, .01)], "wood", n)
    elif kind == "horse":
        s.tube(m, [(-.1, r, r), (.20, r * 1.35, r * 1.6), (.55, r * 1.10, r * 1.20), (1.0, r * .78, r * .80), (1.35, r * .75, r * .72), (1.45, .01, .01)], "wood", n)
        for x in (-1, 1):
            s.sweep([end + (m[:3, :3] @ vec(x * r * .6, r * 1.2, .1)), end + (m[:3, :3] @ vec(x * r * .9, r * 2.4, .05))], [r * .4, .01], "wood", 5, up=vec(1, 0, 0))
        s.use("player", None, 0)
        s.sweep([np.asarray(p, float) + vec(0, r * 1.2, r * .4) for p in path[-4:]], [r * .3, r * .5, r * .5, r * .3], "hair", 6, up=vec(1, 0, 0))
    elif kind == "dragon":
        s.tube(m, [(-.1, r, r), (.25, r * 1.6, r * 1.6), (.60, r * 1.35, r * 1.15), (.95, r * .85, r * .60, 0, r * .25), (1.45, r * .60, r * .42, 0, r * .35), (1.55, .01, .01, 0, r * .3)], "wood", n)
        s.tube(m, [(.45, r * .9, r * .4, 0, -r * .9), (.95, r * .6, r * .28, 0, -r * 1.2), (1.30, r * .35, r * .18, 0, -r * 1.3), (1.35, .01, .01, 0, -r * 1.3)], "wood", n)
        s.use("fixed", (.92, .88, .78), 0)
        for x in (-1, 1):
            for z in (.75, .95, 1.15, 1.32):
                s.rod(end + m[:3, :3] @ vec(x * r * .55, r * .05, z), end + m[:3, :3] @ vec(x * r * .5, -r * .45, z), .035, .002, "skin", 4, caps=False)
        s.use("player", None, 0)
        for i in range(s.segments(9, 5, 3)):
            f = i / (s.segments(9, 5, 3) - 1)
            k = f * (len(path) - 1)
            a, b = np.asarray(path[int(k)], float), np.asarray(path[min(int(k) + 1, len(path) - 1)], float)
            p = a + (b - a) * (k - int(k))
            s.sweep([p + vec(0, r * .9, 0), p + vec(0, r * 2.4, r * 1.1)], [r * .45, .01], "wood", 5, up=vec(1, 0, 0))
    elif kind == "peacock":
        s.tube(m, [(-.1, r, r), (.22, r * 1.45, r * 1.5), (.50, r * 1.2, r * 1.2), (.75, r * .6, r * .5), (1.10, .01, .01)], "wood", n)
        s.use(metal, None, 0)
        for a in (-30, -10, 10, 30):
            q = m[:3, :3] @ (turn(z=a) @ vec(0, 1, 0))
            s.rod(end + d * .2 + q * r * 1.2, end + d * .1 + q * (r * 1.2 + .6), .025, None, "bronze", 4)
            ball(s, end + d * .1 + q * (r * 1.2 + .65), .07, "bronze", None, metal)
    elif kind == "lotus":
        s.use(metal, None, 0)
        for ring_, (count, spread_, long) in enumerate(((8, .85, 1.0), (6, .45, 1.15))):
            for i in range(count if s.detail < 2 else 4):
                a = 2 * math.pi * (i + .5 * ring_) / count
                e = m[:3, :3] @ vec(math.cos(a), math.sin(a), 0)
                s.sweep([end + e * r * .5, end + d * long * .45 + e * (r + spread_ * .35), end + d * long + e * (r * .8 + spread_ * .75)], [r * .5, r * .75, .01], "bronze", 5, up=e, flat=.4)
        s.use("second", None, 0)
        s.tube(m, [(-.3, r * 1.15, r * 1.15), (0, r * 1.25, r * 1.25), (.5, r * .9, r * .9), (.7, .01, .01)], "wood", n)
    elif kind == "swan":
        s.tube(m, [(-.1, r, r), (.22, r * 1.55, r * 1.55), (.55, r * 1.25, r * 1.2), (.80, r * .7, r * .55)], "wood", n)
        s.use("metal", None, 0)
        s.tube(m, [(.78, r * .72, r * .57), (1.05, r * .62, r * .32), (1.35, r * .50, r * .16), (1.42, .01, .01)], "bronze", n)
    elif kind == "spiral":
        s.use(slot, tint, 0)
        turns = s.segments(17, 10, 6)
        size = r * 4.2
        c = end + vec(0, -math.copysign(1, d[1] or 1) * 0, 0) + d * .1
        sign = 1 if d[1] >= 0 else -1
        pts = [c + vec(0, sign * (size - size * (1 - .8 * t) * math.cos(5.2 * t)), size * (1 - .8 * t) * math.sin(5.2 * t)) for t in np.linspace(0, 1, turns)]
        s.sweep(pts, [r * (1 - .55 * t) for t in np.linspace(0, 1, turns)], "wood", s.segments(8, 5, 4), up=vec(1, 0, 0))
    if kind in ("goose", "horse", "dragon", "peacock", "swan") and s.detail < 2:
        for x in (-1, 1):
            s.use("fixed", (.95, .92, .85), 0)
            c = end + m[:3, :3] @ vec(x * r * 1.18, r * .45, .42)
            ball(s, c, r * .34, tint=(.95, .92, .85))
            ball(s, c + vec(x * r * .2, -.02, 0), r * .2, tint=(.08, .08, .10))


# Things on deck -----------------------------------------------------------------------------------------------------------------


def turret(s, at, size, high, tint=WOOD, slot="second", cover="boards", roof=None):
    """A tower for archers."""
    w, l = size
    z = at[2]
    for x in (-1, 1):
        for y in (-1, 1):
            s.use("fixed", tuple(v * .8 for v in tint), 0)
            beam(s, at + vec(x * w / 2, y * l / 2, 0), at + vec(x * w / 2 * .96, y * l / 2 * .96, high + .1), .16)
    n = 5 if s.detail == 0 else 3 if s.detail == 1 else 1
    for f in range(4):
        rot = turn(z=90 * f)
        a, b = (w, l) if f % 2 == 0 else (l, w)
        boards(s, at + rot @ vec(-a / 2, -b / 2, .02), rot @ vec(a, 0, 0), vec(0, 0, high), max(2, round(high / .42)), .07, tint, seed=f)
        s.use(slot, None, 0)
        for i in range(n):
            s.box(place(rot, at + rot @ vec(-a / 2 + a * (i + .5) / n, -b / 2 - .04, high)), (a / n * .58, .10, .42), "wood")
        if s.detail < 2:
            s.use("player", None, 0)
            k = s.segments(7, 4)
            s.sheet([[at + rot @ vec(-a * .36 + a * .72 * j / (k - 1), -b / 2 - .08 - .03 * math.sin(j * 2), high * .92 - high * .55 * i / 2) for j in range(k)] for i in range(3)], "linen", None, thickness=.02)
    boards(s, at + vec(-w / 2, -l / 2, high - .45), vec(0, l, 0), vec(w, 0, 0), max(2, round(w / .4)), .06, PALE)


def cabin(s, h, u0, u1, z, high, tint=WOOD, kind="awning", slot="main", wide=.86):
    """Shelter for the captain: a rounded awning, a hut or an arched mat."""
    y0, y1 = h.point(u0, 1)[1], h.point(u1, 1)[1]
    w = min(h.inner(u0, z)[0], h.inner(u1, z)[0]) * wide if not isinstance(wide, tuple) else wide[0]
    n = s.segments(13, 8, 5)
    if kind in ("awning", "mat"):
        arch = lambda a, r=1.0: vec(w * r * math.cos(a), 0, z + high * .45 + high * .55 * r * math.sin(a))
        for y in (y0, (y0 + y1) / 2, y1):
            s.use("fixed", DARK, 0)
            s.sweep([vec(w, y, z)] + [arch(math.pi * j / n) + vec(0, y, 0) for j in range(n + 1)] + [vec(-w, y, z)], .06, "wood", s.segments(6, 4, 3), up=vec(0, 1, 0))
        s.use(*((slot,) if kind == "awning" else ("fixed", MAT)))
        rows = [[arch(math.pi * j / n, 1.05) + vec(0, y, 0) for j in range(n + 1)] for y in np.linspace(y0 - .1, y1 + .1, 5)]
        s.sheet(rows, "linen" if kind == "awning" else "wicker", None, thickness=.05)
        if kind == "awning":
            s.use("second", None, 0)
            for y in (y0 - .11, y1 + .09):
                s.sheet([[arch(math.pi * j / n, r) + vec(0, y, 0) for j in range(n + 1)] for r in (1.08, .92)], "border_meander", None, thickness=.02)
    else:
        for x in (-1, 1):
            boards(s, vec(x * w, y0 if x < 0 else y1, z), vec(0, (y1 - y0) * (1 if x < 0 else -1), 0), vec(0, 0, high * .72), max(2, round(high * .72 / .4)), .07, tint, seed=x + 3)
        for y, q in ((y0, 1), (y1, -1)):
            boards(s, vec(w * q, y, z), vec(-2 * w * q, 0, 0), vec(0, 0, high * .72), max(2, round(high * .72 / .4)), .07, tint, seed=9)
            if s.detail < 2:
                s.use("fixed", (.09, .07, .07), 0)
                s.box(place(EYE, vec(0, y - q * .07, z)), (.8, .04, high * .58), "wood")
        if kind == "hut":               # flat Egyptian roof with a cornice
            s.use("second", None, 0)
            s.box(place(EYE, vec(0, (y0 + y1) / 2, z + high * .72)), (2 * w + .3, y1 - y0 + .3, .14), "wood", bevel=.03)
            s.use("main", None, 0)
            s.box(place(EYE, vec(0, (y0 + y1) / 2, z + high * .72 + .14)), (2 * w + .05, y1 - y0 + .05, .12), "linen")
        else:                           # tiled roof with lifted corners
            hip(s, vec(0, (y0 + y1) / 2, z + high * .72), w + .5, (y1 - y0) / 2 + .5, high * .45)
    return w


def hip(s, at, w, l, high, tint=(.36, .38, .40)):
    """A Chinese roof."""
    n, m = (11, 5) if s.detail == 0 else (7, 3) if s.detail == 1 else (3, 2)
    for f in range(4):
        rot = turn(z=90 * f)
        a, b = (w, l) if f % 2 == 0 else (l, w)
        ridge = max(a - b, 0) if f % 2 == 0 else max(a - b, 0)
        def tile(u, v):
            return at + rot @ vec(u * (a + (ridge - a) * v), -(b + (max(b - a, 0) + .02 - b) * v), high * v ** 1.25 + .32 * abs(u) ** 3 * (1 - v) ** 2)
        s.use("fixed", tint, 0)
        s.sheet([[tile(-1 + 2 * j / (n - 1), 1 - i / (m - 1)) for j in range(n)] for i in range(m)], "lamellar", None, thickness=.07)
        if s.detail < 2:
            s.use("fixed", tuple(v * .85 for v in tint), 0)
            s.sweep([tile(-1, v) + vec(0, 0, .06) for v in np.linspace(0, 1, 5)], .08, "skin", 5)


def rail_shields(s, h, kind, count, u0, u1, size=.62, up=.05, out=.10, z=None):
    for i in range(count if s.detail < 2 else count // 2):
        u = u0 + (u1 - u0) * i / max((count if s.detail < 2 else count // 2) - 1, 1)
        for x in (-1, 1):
            p = (h.point(u, 1.0) if z is None else h.inner(u, z, 0)) * vec(x, 1, 1)
            y = -unit(vec(x, 0, .08))
            across = unit(np.cross(y, vec(0, 0, 1)))
            m = place(np.column_stack((across, y, np.cross(across, y))) * size, p + vec(x * out, 0, up))
            add(s, gear.shield(min(s.detail + 1, 2), kind), m @ np.linalg.inv(body.REST["shield"]), 0)


def railing(s, h, u0, u1, high=.62, lattice=False, slot="fixed", tint=WOOD, out=-.05):
    n = s.segments(21, 11, 5)
    us = np.linspace(u0, u1, n)
    for x in (-1, 1):
        s.use(slot, tint if slot == "fixed" else None, 0)
        s.sweep(line(h, x, 1.0, us, out, high), .055, "wood", s.segments(6, 4, 3), up=vec(1, 0, .01))
        if s.detail < 2:
            for u in us[::1 if s.detail == 0 else 2]:
                p = h.point(u, 1.0, out) * vec(x, 1, 1)
                s.rod(p - vec(0, 0, .1), p + vec(0, 0, high), .04, None, "wood", 4, caps=False)
            if lattice and s.detail == 0:
                for a, b in zip(us, us[1:]):
                    p, q = h.point(a, 1.0, out) * vec(x, 1, 1), h.point(b, 1.0, out) * vec(x, 1, 1)
                    s.rod(p, q + vec(0, 0, high), .025, None, "wood", 4, caps=False)
                    s.rod(p + vec(0, 0, high), q, .025, None, "wood", 4, caps=False)


def outrigger(s, h, u0, u1, z, out=.55, high=.75, slot="main", tint=None):
    """The box along the side that carries the upper oars of a trireme."""
    n = s.segments(23, 12, 6)
    us = np.linspace(u0, u1, n)
    for x in (-1, 1):
        fade = lambda u: min(1.0, min(u - u0, u1 - u) / .06 + .25)
        a = [h.inner(u, z, -.02) * vec(x, 1, 1) for u in us]
        low = [p + vec(x * out * fade(u), 0, 0) for p, u in zip(a, us)]
        high_ = [p + vec(0, 0, high) for p in low]
        walked = np.cumsum([0] + [float(np.linalg.norm(b - a_)) for a_, b in zip(low, low[1:])])
        uv = lambda v0, v1, strip: [[s.strip(strip, w, v) for w in walked] for v in (v0, v1)]
        s.use(slot, tint, 0)
        s.rows([high_, low], uv(.02, .98, "wood"), flip=x > 0)
        s.use("fixed", tuple(v * .8 for v in WOOD), 0)
        s.rows([low, a], uv(.02, .98, "wood"), flip=x > 0)
        s.rows([[h.inner(u, z + high, .1) * vec(x, 1, 1) for u in us], high_], uv(.02, .98, "wood"), flip=x > 0)
        s.use("second", None, 0)
        s.sweep([p + vec(x * .02, 0, 0) for p in high_], .06, "wood", s.segments(6, 4, 3), up=vec(1, 0, .01))
        s.sweep([p + vec(x * .02, 0, 0) for p in low], .06, "wood", s.segments(6, 4, 3), up=vec(1, 0, .01))


def catapult(s, at, kind, size=.8, facing=0.0):
    add(s, MACHINES[kind](min(s.detail + 1, 2)), place(turn(z=facing) * size, at), 0)


def anchor(s, at, x):
    if s.detail < 2:
        s.use("fixed", IRON, 0)
        s.rod(at, at + vec(0, .1, -1.3), .05, None, "iron", 5)
        s.sweep([at + vec(0, .1 + .45 * math.sin(a), -1.3 + .35 * (1 - math.cos(a))) for a in np.linspace(-1.4, 1.4, 7)], [.02, .05, .06, .07, .06, .05, .02], "iron", 5, up=vec(1, 0, 0))
        s.use("fixed", DARK, 0)
        s.rod(at + vec(x * -.02, -.45, -.12), at + vec(0, .45, -.12), .05, None, "wood", 5)


def net_and_boom(s, h, u, z, about):
    """A net that hangs from two poles over the side and can be lowered."""
    p = h.point(u, 1.0)
    s.use("fixed", WOOD, S["net"])
    a, b = vec(p[0] - .5, p[1] - 1.1, p[2] + .1), vec(p[0] - .5, p[1] + 1.1, p[2] + .1)
    c, d = vec(p[0] + 1.9, p[1] - .9, p[2] + 1.6), vec(p[0] + 1.9, p[1] + .9, p[2] + 1.6)
    s.rod(a, c, .05, .035, "wood", s.segments(6, 4, 3)), s.rod(b, d, .05, .035, "wood", s.segments(6, 4, 3))
    s.use("fixed", (.72, .66, .52), S["net"])
    n = s.segments(9, 5, 3)
    if s.detail < 2:
        grid = [[c + (d - c) * j / (n - 1) + vec(-.25 * i / (n - 1) - .3 * math.sin(math.pi * j / (n - 1)) * i / (n - 1), 0, -1.9 * i / (n - 1) - .25 * math.sin(math.pi * j / (n - 1)) * (i / (n - 1))) for j in range(n)] for i in range(n)]
        for row in grid:
            s.sweep(row, .016, "wicker", 3, caps=False)
        for j in range(n):
            s.sweep([grid[i][j] for i in range(n)], .016, "wicker", 3, caps=False)
    about["net"] = (float(p[0]), float(p[2]))
    s.use(bone=0)


def fish_basket(s, at, r=.40):
    s.use("fixed", ROPE, 0)
    s.tube(place(EYE, at), [(0, r * .8, r * .8), (.45, r, r)], "wicker", s.segments(12, 8, 5), cap=(True, False))
    for i in range(7 if s.detail == 0 else 3):
        a = 2.4 * i
        ball(s, at + vec(math.cos(a) * r * .5, math.sin(a) * r * .5, .42 + .03 * (i % 3)), .13, tint=(.62, .68, .74))


# All ships ----------------------------------------------------------------------------------------------------------------------


APART = {"longship", "warship.germanic", "towership.han"}      # so many people that they are a piece of their own


def ship(name, hull, **about):
    """The function below draws it with `h` as its hull and `k` for what the movements must know."""
    def keep(draw):
        SHIPS[name] = {"hull": hull, "name": name, **about}
        def drawn(detail):
            s = Part(detail)
            s.people = Part(detail) if name in APART else None
            draw(s, hull, SHIPS[name])
            s.use(bone=0)
            return s
        make = machine(name)(drawn)
        if name in APART:
            machine(name + ".crew")(lambda detail: drawn(detail).people)
        s = make(2)                     # so that the places of masts, oars and benches are known
        SHIPS[name].update(seat=getattr(s, "seat", None), rudder=getattr(s, "rudder", None))
        return draw
    return keep


BRIGHT = (.72, .52, .33)
NAVAL = (.60, .41, .26)


def warship(name, long, wide, banks, style, sail=True, big_ram=False, tower=None, catapults=None, deck_z=2.5, shields=None, draw_more=None, side=2.0, sail_size=(8.4, 6.6), hull_tint=NAVAL, open_=False):
    """Galleys of the Mediterranean. `style`: ends, colours and what is painted on them."""
    bow, stern, eyes = style.get("bow", "plain"), style.get("stern", "aphlaston"), style.get("eyes", True)
    hull = Hull(long, wide, side, .85, (1.1, .3), (2.6, 1.3), (2.6, 2.3), .55, .72)
    @ship(name, hull)
    def draw(s, h, k):
        shell(s, h, hull_tint, style.get("bottom", PITCH), {0: ("second",), 1: ("main",), 4: style.get("band", ("fixed", (.86, .72, .46)))}, inner_low=.42)
        wale(s, h, .66, .10)
        wale(s, h, .99, .10, "second", None)
        wale(s, h, .84, .07)
        ends = {"plain": [(-.25, .5), (-.65, 1.15), (-.60, 1.85), (-.15, 2.2)], "horse": [], "goose": [(-.4, .5), (-.8, 1.1)], "high": [(-.35, .8), (-.55, 1.8), (-.50, 2.8)], "spiral": [(-.3, .5), (-.55, 1.0)]}
        a, b = spine(s, h, DARK, .17, .2, .1, ends.get(bow, ends["plain"]), [(.35, .55), (.45, 1.2)] if stern != "aphlaston" else [(.25, .45)])
        ram_of(s, h, 1.25 if big_ram else .95)
        if bow == "horse":
            p = h.point(-1, 1) * vec(0, 1, 1)
            neck_head(s, [p + vec(0, .3, -.2), p + vec(0, -.15, .7), p + vec(0, -.35, 1.5), p + vec(0, -.65, 2.05), p + vec(0, -1.1, 2.05)], [.26, .25, .22, .20, .19], "horse", "second")
        elif bow == "goose":
            neck_head(s, [a, a + vec(0, -.1, .5), a + vec(0, -.5, .8)], [.15, .14, .13], "goose", "second")
        elif bow == "spiral":
            neck_head(s, [a, a + vec(0, -.05, .3), a + vec(0, .25, .6)], [.13, .12, .12], "spiral", "second")
        if stern == "aphlaston":
            aphlaston(s, b, style.get("fan", 1.0))
        else:
            neck_head(s, [b, b + vec(0, -.05, .7), b + vec(0, -.5, 1.25), b + vec(0, -1.05, 1.25)] if stern in ("goose", "swan") else [b, b + vec(0, .1, .6), b + vec(0, -.1, 1.2)], [.16, .14, .13, .12] if stern in ("goose", "swan") else [.16, .15, .14], stern, "second")
        if eyes:
            eye(s, h, -.84, .92, .36, style.get("iris", (.12, .22, .45)))
        for bank, (count, z, length, out) in enumerate(banks):
            oars(s, h, k, count, -.62, .60, z, length, ("high_r", "high_l") if bank == 2 or (bank == 1 and len(banks) == 2) else ("oars_r", "oars_l"), out, blade="player" if bank == len(banks) - 1 else "fixed")
        if len(banks) > 1:
            outrigger(s, h, -.68, .66, banks[-1][1] - .18, banks[-1][3], .62)
        if open_:                       # rowers sit in the open
            deck(s, h, .55, -.80, .84, PALE)
            deck(s, h, lambda u: h.rail(u) - .25, -.95, -.72), deck(s, h, lambda u: h.rail(u) - .35, .70, .93)
            rowers(s, h, banks[0][0] if s.detail == 0 else banks[0][0], -.62, .60, .45, .70, every=1)
            floor_z = .55
        else:
            deck(s, h, lambda u: max(deck_z - .35, h.rail(u) - .45) if abs(u) > .74 else deck_z - .35, -.94, .93)
            floor_z = deck_z - .35
            if shields:
                rail_shields(s, h, shields, 14, -.60, .60, .66, .30, .12)
            railing(s, h, -.70, .74, .85, slot="fixed")
        rudders(s, h, .80, 4.6)
        stern_z = h.rail(.84) - .4
        cabin(s, h, .72, .88, stern_z, 2.2, kind=style.get("cabin", "awning"), wide=.80)
        person_on(s, vec(.0, h.point(.68, 1)[1], h.rail(.68) - (.40 if not open_ else .3)), 0, SAILOR, "idle.staff", .2)
        if not open_:
            guard = style.get("marine", ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.sandals", "tunic.short", "cuirass.linothorax", "helmet.attic", "crest.low", "shield.aspis", "weapon.spear"))
            for i, u in enumerate((-.62, -.40, -.16, .14, .36, .54) if not tower else (-.30, .16, .40)):
                x = (h.inner(u, floor_z)[0] - .75) * (1 if i % 2 else -1)
                person_on(s, vec(x, h.point(u, 1)[1], floor_z), 90 * (1 if x > 0 else -1), guard, "idle.spear", .17 * i)
        if tower:
            for u in tower:
                turret(s, vec(0, h.point(u, 1)[1], floor_z), (2.7, 2.9), 3.2, tuple(v * 1.1 for v in hull_tint))
        for u, kind, size in catapults or ():
            catapult(s, vec(0, h.point(u, 1)[1], floor_z), kind, size)
        if sail:
            top = mast(s, h, k, -.02 if not style.get("mast") else style["mast"], 9.6 if not open_ else 8.6, sail_size[0], sail_size[1], cloth=style.get("cloth", ("main",)), stripes=style.get("stripes"), base=floor_z)
            streamer(s, top + vec(0, 0, .2))
        for x in (-1, 1):
            anchor(s, h.point(-.72, 1.0, .16) * vec(x, 1, 1) + vec(0, 0, .3), x)
        if s.detail < 2:
            for q in (-.25, .22):
                coil(s, vec(.5, h.point(q, 1)[1], floor_z + .12), vec(0, 0, 1), .30, .14, 2, .05)
        if draw_more:
            draw_more(s, h, k, floor_z)
    return draw


def corvus(s, h, z):
    """The boarding bridge of the Romans."""
    y = h.point(-.44, 1)[1]
    s.use("fixed", DARK, 0)
    s.rod(vec(0, y, z), vec(0, y, z + 5.4), .20, .15, "wood", s.segments(9, 6, 4))
    a, b = vec(0, y - .35, z + .45), vec(0, y - 1.6, z + 5.2)
    d = unit(b - a)
    boards(s, a + vec(-.62, 0, 0), b - a, vec(1.24, 0, 0), 4, .08, PALE)
    for x in (-1, 1):
        s.use("fixed", WOOD, 0)
        beam(s, a + vec(x * .62, -.15, 0), b + vec(x * .62, -.15, 0), .10, .34)
    s.use("fixed", IRON, 0)
    s.rod(b + vec(0, -.1, -.1), b + vec(0, -.95, -.05), .09, .01, "iron", 6)
    rope(s, vec(0, y, z + 5.2), b, .035)


HOPLITE = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.sandals", "tunic.short", "cuirass.linothorax", "helmet.corinthian", "crest.high", "shield.aspis", "weapon.spear")
LEGION = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.sandals", "tunic.short", "cuirass.mail", "helmet.montefortino", "crest.feathers", "shield.scutum", "weapon.pilum")
PERSIAN = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.shoes", "tunic.long_sleeved", "trousers.wide", "hat.tiara", "beard.persian", "shield.violin", "weapon.spear")
NUBIAN = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.bare", "apron", "hair.cornrows", "shield.hide", "weapon.spear")
STYLES = {
    "athenian": dict(bow="plain", stern="aphlaston", cloth=("main",), marine=HOPLITE), "spartan": dict(bow="plain", stern="aphlaston", cloth=("main",), marine=HOPLITE, band=("fixed", (.45, .14, .12)), iris=(.4, .1, .08)),
    "macedonian": dict(bow="spiral", stern="aphlaston", cloth=("fixed", LINEN), stripes=("main", None, 5, "v")), "ptolemaic": dict(bow="lotus_", stern="lotus", cloth=("fixed", LINEN), stripes=("main", None, 6, "h"), cabin="hut", iris=(.05, .28, .30)),
    "seleucid": dict(bow="spiral", stern="goose", cloth=("main",), band=("fixed", (.75, .55, .22))), "punic": dict(bow="horse", stern="aphlaston", cloth=("fixed", LINEN), stripes=("main", None, 7, "v"), iris=(.35, .10, .30)),
    "roman": dict(bow="goose", stern="aphlaston", cloth=("main",), marine=LEGION, band=("fixed", (.48, .15, .10)), fan=1.1), "persian": dict(bow="high", stern="spiral", cloth=("fixed", (.86, .62, .34)), stripes=("main", None, 5, "h"), marine=PERSIAN, iris=(.10, .30, .20)),
    "pirate": dict(bow="high", stern="aphlaston", cloth=("fixed", (.22, .20, .20)), stripes=("main", None, 4, "v"), band=("fixed", (.18, .16, .16)), bottom=(.12, .10, .10), iris=(.5, .08, .05)),
}
ONE, TWO = [(12, 1.15, 4.4, .02)], [(13, .85, 4.0, .02), (13, 1.75, 4.6, .50)]
THREE = [(14, .60, 3.7, .02), (14, 1.20, 4.3, .10), (14, 1.90, 4.9, .62)]
for _s in ("athenian", "spartan", "macedonian", "ptolemaic", "seleucid", "punic", "persian", "roman", "pirate"):
    warship(f"trireme.{_s}", 36, 5.0, THREE, STYLES[_s], shields="aspis" if _s not in ("persian", "roman", "pirate") else {"persian": "violin", "roman": "scutum_oval", "pirate": "round"}[_s], tower=(-.62,) if _s == "roman" else None)
for _s in ("athenian", "spartan", "macedonian", "ptolemaic", "seleucid", "punic", "persian", "roman"):
    warship(f"trireme_ram.{_s}", 36, 4.8, THREE, STYLES[_s], sail=False, big_ram=True, side=1.9)
for _s in ("athenian", "spartan", "macedonian", "punic", "persian", "roman", "ptolemaic", "pirate"):
    warship(f"scout.{_s}", 30, 3.9, ONE, STYLES[_s], open_=True, side=1.45, sail_size=(7.0, 5.4))
for _s, _engine in (("ptolemaic", "stone.egyptian"), ("seleucid", "stone.hellenic"), ("punic", "stone.punic"), ("roman", "stone.roman")):
    warship(f"quinquereme.{_s}", 41, 7.0, [(16, .95, 4.4, .02), (16, 2.05, 5.4, .62)], STYLES[_s], tower=(-.66, .58), catapults=((-.30, _engine, .62),), side=2.5, deck_z=3.0, shields="aspis" if _s != "roman" else "scutum", sail_size=(9.6, 6.6), draw_more=None if _s != "roman" else (lambda s, h, k, z: corvus(s, h, z)))


def merchant(name, hull, style, sails=None, tint=BRIGHT, cargo=True, bands=None, more=None, crew=2, clinker=False, hold=True, rudder=True, cloth=None, stripes=None, emblem=True, deck_z=None):
    @ship(name, hull)
    def draw(s, h, k):
        z = deck_z if deck_z is not None else h.side - .55
        shell(s, h, tint, style.get("bottom", PITCH), bands or {0: ("main",), 2: ("second",)}, clinker, inner_low=.5)
        wale(s, h, .99, .12, "fixed", DARK)
        wale(s, h, .72, .11)
        if s.detail == 0:
            wale(s, h, .86, .08)
        stern, bow = style.get("stern", "goose"), style.get("bow", "plain")
        ends = {"plain": [(-.10, .35)], "high": [(-.4, .9), (-.5, 2.0)], "dragon": [], "peacock": [], "none": []}
        a, b = spine(s, h, DARK, .19, .1, .1, ends.get(bow, [(-.10, .35)]), [(.35, .5), (.5, 1.1)] if stern != "none" else [(.05, .3)])
        if bow in ("horse", "peacock", "dragon", "lotus", "swan"):
            p = h.point(-1, 1) * vec(0, 1, 1)
            neck_head(s, [p + vec(0, .2, -.2), p + vec(0, -.25, .7), p + vec(0, -.40, 1.5), p + vec(0, -.75, 2.0), p + vec(0, -1.15, 2.05)], [.24, .23, .20, .18, .17], bow, "second")
        if stern in ("goose", "swan"):
            neck_head(s, [b, b + vec(0, .15, .7), b + vec(0, -.15, 1.35), b + vec(0, -.75, 1.45)], [.19, .17, .15, .14], stern, "second")
        elif stern in ("lotus", "spiral", "peacock"):
            neck_head(s, [b, b + vec(0, .1, .5), b + vec(0, -.1, 1.0)], [.17, .16, .15], stern, "second")
        if style.get("eyes"):
            eye(s, h, -.84, h.side * .62, .34, style.get("iris", (.12, .22, .45)))
        deck(s, h, lambda u: z if abs(u) < .72 else max(z, h.rail(u) - .55), -.93, .92, PALE)
        if rudder:
            rudders(s, h, .80, 4.2)
        if style.get("cabin"):
            cabin(s, h, .52, .80, max(z, h.rail(.8) - .6), 2.1, tint, style["cabin"], wide=.78)
        for u, height, wide, high, bone in sails or ():
            top = mast(s, h, k, u, height, wide, high, style.get("sail", "square"), bone, cloth or ("fixed", LINEN), stripes, emblem, base=z)
            streamer(s, top + vec(0, 0, .2), 1.3)
        if cargo:
            y = h.point(-.30, 1)[1]
            w = h.inner(-.30, z)[0] - .5
            for i in range(9 if s.detail < 2 else 4):
                amphora(s, vec(-w * .8 + (i % 5) * .46, y - .5 + .50 * (i // 5), z), 1.12, (3 * (-1) ** i, 2))
            y = h.point(.22, 1)[1]
            crate(s, vec(-.8, y, z), (1.1, 1.0, .85), 7), crate(s, vec(-.75, y + .05, z + .85), (.8, .8, .6), -12, WOOD)
            barrel(s, vec(.45, y - .3, z)), barrel(s, vec(1.0, y + .55, z), .40, 1.0)
            sack(s, vec(.45, y + .75, z), .42, .8), sack(s, vec(-.2, y + 1.1, z), .40, .75)
            bale(s, vec(.1, h.point(-.08, 1)[1] + .9, z), (1.8, .9, .6), "player", spin=4)
        for i in range(crew):
            u = (.88 if style.get("cabin") else .66, -.62, .36)[i]
            person_on(s, vec((.4, -.5, 1.0)[i], h.point(u, 1)[1], z if i else max(z, h.rail(u) - .55)), (0, 30, 200)[i], style.get("sailor", SAILOR), "idle.civil", .3 * i)
        if style.get("rail", True):
            railing(s, h, .30, .90, .70, lattice=True)
        if more:
            more(s, h, k, z)
    return draw


_round = lambda long, wide, side=2.0: Hull(long, wide, side, 1.1, (1.5, 1.0), (2.2, 1.2), (2.4, 2.4), .60, .85)
merchant("merchant.hellenic", _round(25, 7.4), dict(stern="goose", eyes=True, cabin="awning"), [(-.04, 11.0, 10.0, 7.6, "sail")], cloth=("fixed", LINEN), stripes=("main", None, 5, "h"))
merchant("merchant.roman", _round(23, 8.4, 2.3), dict(stern="goose", cabin="tiles_", eyes=False), [(.02, 11.6, 10.4, 8.0, "sail"), (-.62, 6.6, 5.0, 3.6, "sail_2")], cloth=("main",))
merchant("merchant.punic", _round(26, 6.8, 2.0), dict(bow="horse", stern="spiral", eyes=True, cabin="awning", iris=(.35, .10, .30)), [(-.02, 11.0, 9.6, 7.4, "sail")], cloth=("fixed", LINEN), stripes=("main", None, 7, "v"))
merchant("merchant.persian", _round(23, 5.6, 1.9), dict(bow="high", stern="spiral", eyes=True, cabin="awning"), [(-.02, 10.4, 8.6, 6.8, "sail")], cloth=("fixed", (.86, .62, .34)), stripes=("main", None, 5, "h"), tint=(.66, .44, .28))
merchant("merchant.iberian", _round(22, 7.8, 1.9), dict(stern="spiral", bow="horse", eyes=False, cabin="mat"), [(-.04, 10.4, 9.2, 6.8, "sail")], cloth=("fixed", (.88, .80, .64)), stripes=("main", None, 5, "v"), tint=(.62, .44, .30))
merchant("merchant.pirate", _round(25, 7.2, 2.0), dict(stern="spiral", bow="high", eyes=True, cabin="awning", bottom=(.12, .10, .10), iris=(.5, .08, .05)), [(-.04, 11.0, 10.0, 7.6, "sail")], cloth=("fixed", (.24, .21, .20)), stripes=("main", None, 5, "v"), tint=(.42, .32, .25))

_nile = lambda long, wide: Hull(long, wide, 1.35, .75, (3.4, 2.0), (4.2, 1.6), (2.0, 2.0), .60, .90)
merchant("merchant.nile", _nile(22, 6.0), dict(bow="none", stern="lotus", cabin="hut", eyes=True, rail=False, iris=(.05, .28, .30)), [(-.12, 10.4, 11.0, 5.6, "sail")], cloth=("fixed", LINEN), stripes=("main", None, 6, "h"), tint=(.78, .58, .34))


def nile_warship(s, h, k, z):
    oars(s, h, k, 11, -.58, .46, 1.05, 4.5, blade="player")
    rowers(s, h, 11, -.58, .46, z - .1, .70)
    rail_shields(s, h, "hide", 8, -.58, .46, .72, .45, .08)
    for i, u in enumerate((-.72, -.66)):
        person_on(s, vec(.6 * (-1) ** i, h.point(u, 1)[1], h.rail(u) - .5), 20 * (-1) ** i, NUBIAN, "idle.spear", .3 * i)


merchant("trireme.kushite", _nile(35, 5.8), dict(bow="lotus", stern="lotus", cabin="hut", eyes=True, rail=False, iris=(.55, .30, .06)), [(-.10, 10.2, 11.0, 5.8, "sail")], cloth=("fixed", LINEN), stripes=("main", None, 5, "v"), tint=(.78, .55, .30), cargo=False, more=nile_warship, crew=1, deck_z=.55)
merchant("bireme.ptolemaic", _nile(33, 5.6), dict(bow="high", stern="lotus", cabin="hut", eyes=True, rail=False, iris=(.05, .28, .30)), [(-.10, 10.0, 10.6, 5.8, "sail")], cloth=("main",), tint=(.76, .56, .34), cargo=False, more=nile_warship, crew=1, deck_z=.55)


# Atlantic and northern ships.
_oak = lambda long, wide, side=2.2: Hull(long, wide, side, .9, (3.0, 1.4), (3.2, 1.2), (2.4, 2.4), .50, .80)
LEATHER_SAIL = ("fixed", (.62, .40, .26), "leather")
CELT = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.shoes", "trousers.wide", "hair.long", "beard.moustache", "shield.long", "weapon.spear")
NORTHMAN = ("head.m", "neck.m", "arms.m", "feet.shoes", "tunic.short_sleeved", "trousers.wide", "hair.long", "beard.full")      # what the clothes hide is left out
CELTIC_SAILOR = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.shoes", "tunic.short_sleeved", "trousers.wide", "belt", "hair.long", "beard.full")


def celtic_war(s, h, k, z):
    oars(s, h, k, 9, -.52, .48, 1.45, 5.0, blade="player")
    rail_shields(s, h, "long", 9, -.52, .48, .74, .40, .10)
    for i, u in enumerate((-.60, -.30, .10, .40)):
        person_on(s, vec((h.inner(u, z)[0] - .8) * (-1) ** i, h.point(u, 1)[1], z), -90 * (-1) ** i, CELT, "idle.spear", .2 * i)
    turret(s, vec(0, h.point(-.74, 1)[1], h.rail(-.74) - .8), (2.0, 1.8), 1.7, NAVAL)


merchant("warship.celtic", _oak(28, 8.0), dict(bow="high", stern="spiral", sailor=CELTIC_SAILOR, rail=False), [(-.02, 10.6, 9.6, 7.0, "sail")], cloth=LEATHER_SAIL, stripes=("main", None, 5, "v"), tint=(.52, .38, .26), bands={0: ("main",)}, cargo=False, more=celtic_war, clinker=False)
merchant("merchant.celtic", _oak(22, 7.6), dict(bow="high", stern="spiral", sailor=CELTIC_SAILOR), [(-.02, 10.2, 9.0, 6.8, "sail")], cloth=LEATHER_SAIL, stripes=("main", None, 4, "h"), tint=(.52, .38, .26), bands={0: ("main",)})
merchant("warship.iberian", _oak(28, 7.6, 2.0), dict(bow="horse", stern="spiral", eyes=True, rail=False), [(-.02, 10.6, 9.4, 6.8, "sail")], cloth=("fixed", (.88, .80, .64)), stripes=("main", None, 7, "v"), tint=(.60, .42, .28), cargo=False,
         more=lambda s, h, k, z: (oars(s, h, k, 10, -.54, .50, 1.35, 4.8, blade="player"), rail_shields(s, h, "small", 12, -.54, .50, .80, .35, .10), [person_on(s, vec((h.inner(u, z)[0] - .8) * (-1) ** i, h.point(u, 1)[1], z), -90 * (-1) ** i, ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.boots", "tunic.short", "helmet.sinew", "shield.small", "weapon.javelin"), "idle.javelin", .2 * i) for i, u in enumerate((-.62, -.30, .08, .40))]))


def curragh(name, hull, sail, count, more=None):
    """Boats of hides over a frame of laths."""
    @ship(name, hull)
    def draw(s, h, k):
        shell(s, h, (.50, .35, .24), (.34, .24, .18), {0: ("main",)}, planks=6, inner_low=.2, strip="leather")
        wale(s, h, .99, .11, "fixed", PALE)
        spine(s, h, DARK, .12, .1, .1, [(-.12, .4)], [(.12, .4)])
        if s.detail == 0:
            for u in np.linspace(-.85, .85, 15):
                s.use("fixed", PALE, 0)
                s.sweep([h.point(u, g, -.10) * vec(x, 1, 1) for x, g in [(-1, 1), (-1, .7), (-1, .4), (1, .05), (1, .4), (1, .7), (1, 1)]], .04, "wood", 4, up=vec(0, 1, 0))
        deck(s, h, .10, -.72, .72, WOOD)
        oars(s, h, k, count, -.42, .36, h.side - .05, 4.0, ports=False, blade="player")
        rowers(s, h, count, -.42, .36, .06, .62, pieces=CELTIC_SAILOR)
        rudders(s, h, .72, 3.4)
        person_on(s, vec(0, h.point(.70, 1)[1], .15), 0, CELTIC_SAILOR, "idle.civil", .5)
        if sail:
            top = mast(s, h, k, -.05, sail[0], sail[1], sail[2], cloth=LEATHER_SAIL, stripes=("main", None, 3, "v"), base=.1, emblem=True)
            streamer(s, top + vec(0, 0, .2), 1.2)
        if more:
            more(s, h, k, .1)
    return draw


curragh("scout.celtic", Hull(22, 4.4, 1.35, .55, (1.8, 1.0), (1.6, .8), (2.2, 2.2), .55, .80), (7.6, 6.2, 4.8), 6)


def fishing(name, hull, style, tint=BRIGHT, sail=None, cloth=("fixed", LINEN), stripes=None, sailor=SAILOR, strip="wood", more=None, pair=2, clinker=False, bands=None):
    @ship(name, hull)
    def draw(s, h, k):
        shell(s, h, tint, style.get("bottom", PITCH), bands or {0: ("main",), 1: ("second",)}, clinker, planks=7, inner_low=.25, strip=strip)
        wale(s, h, .99, .085, "fixed", DARK)
        bow, stern = style.get("bow"), style.get("stern")
        a, b = spine(s, h, DARK, .12, .1, .1, [(-.12, .35)] if not bow else [], [(.10, .35)])
        if bow:
            p = h.point(-1, 1) * vec(0, 1, 1)
            neck_head(s, [p + vec(0, .15, -.1), p + vec(0, -.12, .4), p + vec(0, -.25, .9), p + vec(0, -.55, 1.1)], [.14, .13, .12, .11], bow, "second")
        if stern:
            neck_head(s, [b, b + vec(0, .05, .4), b + vec(0, -.15, .7)], [.11, .10, .09], stern, "second")
        if style.get("eyes"):
            eye(s, h, -.76, h.side * .55, .20)
        deck(s, h, .02, -.75, .75, WOOD)
        oars(s, h, k, 2, -.20, .20, h.side - .05, 3.0, ports=False)
        if sail:
            top = mast(s, h, k, sail[0], sail[1], sail[2], sail[3], style.get("sail", "square"), "sail", cloth, stripes, False, base=.02)
            streamer(s, top + vec(0, 0, .15), .8, .22)
        person_on(s, vec(-.1, h.point(.42, 1)[1], .06), -70, sailor, "idle.civil", .2)
        if pair > 1:
            person_on(s, vec(.0, h.point(-.18, 1)[1], .02), 180, sailor, "idle.civil", .6, "rowing", moving="row")
        net_and_boom(s, h, .18, 0, k)
        fish_basket(s, vec(-.35, h.point(.12, 1)[1], .08)), fish_basket(s, vec(.25, h.point(-.48, 1)[1], .08), .34)
        if style.get("mat"):
            cabin(s, h, .30, .62, .10, 1.9, kind="mat", wide=.92)
        if more:
            more(s, h, k)
    return draw


_boat = lambda long, wide, side=1.0: Hull(long, wide, side, .50, (.9, .6), (.9, .5), (2.2, 2.2), .58, .85)
fishing("fishing.hellenic", _boat(9.6, 3.2), dict(eyes=True, stern="goose"), sail=(-.12, 5.4, 4.4, 3.4), stripes=("main", None, 3, "h"))
fishing("fishing.persian", _boat(11.5, 3.6), dict(eyes=True, stern="spiral"), (.66, .44, .28), sail=(-.10, 5.8, 4.8, 3.6), cloth=("fixed", (.86, .62, .34)), stripes=("main", None, 3, "v"))
fishing("fishing.iberian", _boat(11.5, 4.0), dict(bow="horse"), (.62, .44, .30), sail=(-.10, 5.8, 4.8, 3.6), stripes=("main", None, 5, "v"))
fishing("fishing.maurya", Hull(15.5, 3.6, 1.0, .5, (2.2, 1.4), (2.0, 1.0), (2.0, 2.0), .58, .85), dict(bow="peacock", mat=True), (.62, .38, .24), sail=(-.24, 5.6, 5.0, 3.4), cloth=("fixed", (.92, .80, .58)), stripes=("main", None, 5, "v"), sailor=BARE)
fishing("fishing.celtic", _boat(13, 4.4, 1.15), dict(), (.50, .35, .24), sail=(-.10, 6.0, 5.0, 3.8), cloth=LEATHER_SAIL, sailor=CELTIC_SAILOR, strip="leather", bands={0: ("main",)})
fishing("fishing.germanic", Hull(12.5, 3.6, 1.0, .45, (1.6, 1.0), (1.6, .9), (2.0, 2.0), .55, .85), dict(), (.55, .40, .28), sailor=CELTIC_SAILOR, clinker=True, bands={0: ("main",)})
fishing("fishing.han", Hull(17, 3.8, .95, .40, (1.2, .8), (1.4, .6), (3.0, 3.0), .42, .85, blunt=(.35, .45)), dict(mat=True, sail="batten"), (.55, .38, .26), sail=(-.30, 6.4, 4.4, 4.4), cloth=("fixed", MAT, "wicker"), sailor=("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.bare", "tunic.long", "belt", "hat.cone_straw"))


def northern(name, hull, count, ends, sail=None, shields="hexagon", paddles=False, cloth=("fixed", (.85, .78, .62)), stripes=("main", None, 7, "v"), warriors=2, cargo=False, tint=(.56, .40, .27)):
    """Clinker-built ships with the same shape at both ends."""
    @ship(name, hull)
    def draw(s, h, k):
        shell(s, h, tint, (.30, .23, .18), {0: ("main",), 2: ("fixed", (.80, .66, .42))}, True, planks=9, inner_low=.25)
        wale(s, h, .99, .09, "fixed", DARK)
        a, b = spine(s, h, DARK, .15, .2, .2, [(-.25, .6), (-.35, 1.3)] if ends != "dragon" else [], [(.25, .6), (.35, 1.3)])
        if ends == "dragon":
            p = h.point(-1, 1) * vec(0, 1, 1)
            neck_head(s, [p + vec(0, .2, -.3), p + vec(0, -.25, .9), p + vec(0, -.35, 1.9), p + vec(0, -.70, 2.6), p + vec(0, -1.25, 2.75)], [.26, .24, .20, .19, .18], "dragon", "second")
            neck_head(s, [b, b + vec(0, -.05, .6), b + vec(0, -.4, 1.1)], [.15, .13, .12], "spiral", "second")
        elif ends == "horns":           # the doubled beaks of the boat of Hjortspring
            for q in (-1, 1):
                y, under = h.point(q, .4)[1], h.point(q * .74, 0) - vec(0, 0, .10)
                s.use("fixed", DARK, 0)
                s.sweep([under, vec(0, y - q * .6, under[2] + .12), vec(0, y + q * .8, under[2] + .55), vec(0, y + q * 1.8, under[2] + 1.45), vec(0, y + q * 2.1, under[2] + 2.35)], [.14, .14, .13, .10, .05], "wood", s.segments(7, 5, 3), up=vec(1, 0, 0))
                s.sweep([vec(0, y - q * .1, h.rail(q) - .5), vec(0, y + q * .9, h.rail(q) - .1), vec(0, y + q * 1.5, h.rail(q) + .7), vec(0, y + q * 1.6, h.rail(q) + 1.5)], [.12, .12, .09, .05], "wood", s.segments(7, 5, 3), up=vec(1, 0, 0))
        deck(s, h, .12, -.80, .80, WOOD)
        oars(s, h, k, count, -.62, .60, h.side - .06, 3.2 if paddles else 4.8, ports=False, blade="player" if paddles else "fixed")
        rowers(s, h, count, -.62, .60, .05, .66, pieces=NORTHMAN)
        rudders(s, h, .80, 3.6)
        if shields:
            rail_shields(s, h, shields, count + 1, -.66, .64, .66, .12, .10)
        for i in range(warriors):
            u = (-.78, .76)[i]
            person_on(s, vec(0, h.point(u, 1)[1], h.keel(u) + 1.0), (0, 0)[i], CELT if i == 0 else CELTIC_SAILOR, "idle.spear" if i == 0 else "idle.civil", .3)
        if cargo:
            y = h.point(.0, 1)[1]
            crate(s, vec(0, y + 1.2, .2), (1.2, 1.0, .8), 5), barrel(s, vec(-.5, y + 2.4, .2)), sack(s, vec(.5, y + 2.3, .2)), bale(s, vec(0, y - 1.4, .2), (1.6, .9, .6), "player")
        if sail:
            top = mast(s, h, k, -.03, *sail, cloth=cloth, stripes=stripes, base=.12)
            streamer(s, top + vec(0, 0, .2), 1.3)
    return draw


_north = lambda long, wide, side=1.35, rise=1.8: Hull(long, wide, side, .65, (rise, 1.3), (rise, 1.3), (2.1, 2.1), .55, .82)
northern("scout.germanic", _north(21, 3.8, 1.15, .9), 8, "horns", None, "hexagon", True)
northern("warship.germanic", _north(32, 5.0, 1.45), 11, "plain", (9.4, 8.4, 5.8), "hexagon")
northern("merchant.germanic", _north(28, 6.2, 1.7), 5, "plain", (9.6, 8.6, 6.0), None, cargo=True, stripes=("main", None, 5, "h"), warriors=2)
northern("longship", _north(52, 8.4, 1.8, 2.8), 16, "dragon", (13.5, 13.5, 9.0), "round", stripes=("main", None, 9, "v"))


# India.
_ind = lambda long, wide, side=1.9: Hull(long, wide, side, .9, (3.2, 2.0), (3.6, 1.4), (2.2, 2.2), .56, .85)
INDIAN = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.bare", "apron.long", "hat.turban", "shield.maurya", "weapon.spear")


def indian(count, soldiers):
    def more(s, h, k, z):
        oars(s, h, k, count, -.56, .46, 1.25, 4.9, blade="player")
        rail_shields(s, h, "maurya", count, -.56, .46, .70, .42, .09)
        for i in range(soldiers):
            u = -.50 + 1.0 * i / max(soldiers - 1, 1)
            person_on(s, vec((h.inner(u, z)[0] - .8) * (-1) ** i, h.point(u, 1)[1], z), -90 * (-1) ** i, INDIAN, "idle.spear", .2 * i)
    return more


_teak = (.60, .36, .22)
merchant("trireme.maurya", _ind(39, 8.4, 2.1), dict(bow="peacock", stern="lotus", cabin="hut", eyes=True, rail=False, sailor=BARE), [(-.08, 11.6, 10.6, 7.2, "sail"), (.36, 8.6, 6.6, 5.0, "sail_2")], cloth=("fixed", (.94, .84, .62)), stripes=("main", None, 7, "v"), tint=_teak, cargo=False, more=indian(13, 6), crew=1)
merchant("bireme.maurya", _ind(28, 6.6, 1.8), dict(bow="peacock", stern="spiral", cabin="awning", eyes=True, rail=False, sailor=BARE), [(-.06, 10.2, 9.0, 6.2, "sail")], cloth=("fixed", (.94, .84, .62)), stripes=("main", None, 5, "h"), tint=_teak, cargo=False, more=indian(9, 3), crew=1)
merchant("merchant.maurya", _ind(24, 7.4, 1.9), dict(bow="peacock", stern="lotus", cabin="mat", eyes=True, sailor=BARE), [(-.06, 10.8, 9.6, 6.8, "sail")], cloth=("fixed", (.94, .84, .62)), stripes=("main", None, 5, "v"), tint=_teak)


# China.
_junk = lambda long, wide, side=1.9: Hull(long, wide, side, .85, (1.5, 1.0), (2.4, .8), (3.2, 3.6), .40, .80, blunt=(.42, .62))
CHINESE = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.boots", "tunic.long_sleeved", "trousers.bound", "cuirass.lamellar", "helmet.han", "shield.han", "weapon.ge")
HAN_SAILOR = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.shoes", "tunic.long_sleeved", "belt", "hair.topknot")
_lacquer = (.50, .24, .16)


def transoms(s, h):
    """Flat ends made of cross boards."""
    for u, q in ((-1, -1), (1, 1)):
        n = s.segments(8, 5, 3)
        for i in range(n):
            g0, g1 = .12 + .88 * i / n, .12 + .88 * (i + 1) / n
            a, b = h.point(u, g0), h.point(u, g1)
            s.use("main" if i == n - 1 else "fixed", None if i == n - 1 else tuple(v * (.85 + .2 * (i % 2)) for v in _lacquer), 0)
            grid = [[vec(-b[0], b[1], b[2]), vec(b[0], b[1], b[2])], [vec(-a[0], a[1], a[2]), vec(a[0], a[1], a[2])]]
            s.sheet(grid, "wood", None, thickness=-.08 * q)


def junk(name, hull, sails, storeys=0, count=0, soldiers=0, cargo=False, cabin_=True, shields=None, engine=None):
    @ship(name, hull)
    def draw(s, h, k):
        z = h.side - .5
        shell(s, h, _lacquer, PITCH, {0: ("main",), 2: ("fixed", (.84, .66, .34))}, planks=10, inner_low=.5)
        transoms(s, h)
        wale(s, h, .99, .13, "fixed", (.22, .13, .10), (-1, 1)), wale(s, h, .74, .11, "fixed", (.22, .13, .10), (-1, 1))
        deck(s, h, lambda u: z if abs(u) < .75 else max(z, h.rail(u) - .6), -.97, .97, PALE)
        if count:
            oars(s, h, k, count, -.62, .55, 1.15, 4.7, blade="player")
        # The rudder hangs at the stern.
        y = h.point(1, .5)[1]
        s.rudder = float(y + .35)
        s.use("fixed", DARK, S["rudder"])
        s.rod(vec(0, y + .35, h.rail(1) + .7), vec(0, y + .35, -1.3), .11, None, "wood", 6)
        s.box(place(EYE, vec(0, y + .95, -1.25)), (.10, 1.2, 1.7), "wood")
        s.use(bone=0)
        level = z
        for st in range(storeys):       # castles with battlements and colourful panels
            w = h.wide * (.40 - .055 * st)
            y0, y1 = h.long * (-.36 + .07 * st), h.long * (.38 - .035 * st)
            high = 2.55
            for x in (-1, 1):
                boards(s, vec(x * w, y0 if x < 0 else y1, level), vec(0, (y1 - y0) * (1 if x < 0 else -1), 0), vec(0, 0, high), 5, .08, _lacquer, seed=st + x + 3)
            for y_, q in ((y0, 1), (y1, -1)):
                boards(s, vec(w * q, y_, level), vec(-2 * w * q, 0, 0), vec(0, 0, high), 5, .08, _lacquer, seed=st + 8)
            n = 9 if s.detail == 0 else 5 if s.detail == 1 else 2
            for i in range(n):
                y_ = y0 + (y1 - y0) * (i + .5) / n
                for x in (-1, 1):
                    s.use("fixed", (.22, .13, .10), 0)
                    beam(s, vec(x * (w + .06), y_ - (y1 - y0) / n / 2, level), vec(x * (w + .06), y_ - (y1 - y0) / n / 2, level + high), .16)
                    if s.detail < 2:
                        s.use("fixed", (.08, .07, .07), 0)
                        s.box(place(EYE, vec(x * (w + .07), y_, level + .95)), (.04, .62, .70), "wood")
                        if i % 2 == 0:
                            shield_at(s, "han", vec(x * (w + .16), y_, level + high + .28), vec(x, 0, 0), size=.62)
            level += high
            s.use("main", None, 0)
            s.box(place(EYE, vec(0, (y0 + y1) / 2, level - .10)), (2 * w + .55, y1 - y0 + .55, .20), "wood", bevel=.03)
            boards(s, vec(-w - .2, y0 - .2, level + .14), vec(0, y1 - y0 + .4, 0), vec(2 * w + .4, 0, 0), 8, .05, PALE)
            for x in (-1, 1):           # parapet
                s.use("fixed", _lacquer, 0)
                beam(s, vec(x * (w + .2), y0 - .2, level + .62), vec(x * (w + .2), y1 + .2, level + .62), .09, .12)
                for i in range(n + 1):
                    y_ = y0 - .2 + (y1 - y0 + .4) * i / n
                    beam(s, vec(x * (w + .2), y_, level), vec(x * (w + .2), y_, level + .66), .08)
        if storeys:
            hip(s, vec(0, h.long * .18, level + 2.1), h.wide * .27, h.long * .115, 1.7)
            for x in (-1, 1):
                for y_ in (.10, .26):
                    s.use("fixed", (.55, .14, .09), 0)
                    s.rod(vec(x * h.wide * .20, h.long * y_, level), vec(x * h.wide * .20, h.long * y_, level + 2.2), .12, None, "wood", 7)
            for i, (x, y_) in enumerate(((-1, -.19), (1, -.19), (-1, .29), (1, .29))):
                s.use("fixed", DARK, 0)
                p = vec(x * h.wide * .27, h.long * y_, level)
                s.rod(p, p + vec(0, 0, 4.2), .06, .04, "wood", 5)
                streamer(s, p + vec(0, 0, 3.6), 2.0, 1.1)
        elif cabin_:
            cabin(s, h, .34, .76, max(z, h.rail(.7) - .7), 2.6, _lacquer, "tiles", wide=.80)
        for i in range(soldiers):
            u = -.56 + .9 * i / max(soldiers - 1, 1)
            top = level if storeys else z
            x = (h.wide * (.40 - .055 * max(storeys - 1, 0)) - .5 if storeys else h.inner(u, z)[0] - .8) * (-1) ** i
            person_on(s, vec(x, h.long / 2 * u * (.7 if storeys else 1), top), -90 * (-1) ** i, CHINESE, "idle.spear", .2 * i)
        if engine:
            catapult(s, vec(0, h.long * -.22, level), engine, .55)
        person_on(s, vec(.3, h.point(.88, 1)[1], max(z, h.rail(.88) - .6)), 0, HAN_SAILOR, "idle.civil", .4)
        if shields and not storeys:
            rail_shields(s, h, "han", shields, -.60, .55, .66, .38, .10)
        for u, height, wide, high, bone in sails:
            top = mast(s, h, k, u, height, wide, high, "batten", bone, ("fixed", MAT, "wicker"), None, False, base=z if not storeys else z, rake=-.03)
            streamer(s, top + vec(0, 0, .2), 1.6)
        if cargo:
            y_ = h.point(-.10, 1)[1]
            for i in range(6 if s.detail < 2 else 3):
                sack(s, vec(-.9 + .85 * (i % 3), y_ - .8 + .9 * (i // 3), z), .42, .8)
            crate(s, vec(0, y_ + 1.6, z), (1.8, 1.1, .9), 3, _lacquer), bale(s, vec(0, y_ + 1.6, z + .9), (1.4, .9, .5), "player")
            barrel(s, vec(-1.1, y_ - 2.2, z), .5, 1.0), barrel(s, vec(.6, y_ - 2.1, z), .5, 1.0)
    return draw


junk("merchant.han", _junk(20, 6.4, 1.8), [(-.42, 9.6, 5.4, 6.6, "sail"), (.12, 11.4, 6.6, 8.2, "sail_2")], cargo=True)
junk("bireme.han", _junk(14.5, 5.0, 1.4), [(-.18, 8.0, 5.0, 5.6, "sail")], count=5, soldiers=2, cabin_=False, shields=6)
junk("trireme.han", _junk(30, 9.0, 1.9), [(-.76, 9.4, 5.6, 6.4, "sail")], storeys=1, count=11, soldiers=6)
junk("towership.han", _junk(42, 13.0, 2.3), [], storeys=3, count=16, soldiers=8, engine="mangonel")


# Special ones.
@ship("fireship", _oak(26, 7.2, 1.9))
def fireship(s, h, k):
    """An old ship full of pitch, straw and wood."""
    shell(s, h, (.44, .34, .26), PITCH, {0: ("main",)}, inner_low=.4)
    wale(s, h, .99, .11), wale(s, h, .72, .10)
    spine(s, h, DARK, .17, .1, .1, [(-.35, .8), (-.45, 1.6)], [(.3, .7), (.35, 1.4)])
    deck(s, h, 1.2, -.93, .92, (.52, .42, .32))
    rudders(s, h, .80, 4.2)
    oars(s, h, k, 6, -.44, .40, 1.25, 4.6)
    for i, (x, u) in enumerate(((-1.1, -.55), (1.0, -.48), (0, -.30), (-1.3, -.12), (1.2, -.05), (0, .15), (-1.1, .32), (1.1, .40), (0, .55))):
        y = h.point(u, 1)[1]
        if i % 3 == 0:
            barrel(s, vec(x, y, 1.2), .46, 1.1)
            barrel(s, vec(x + .85, y + .3, 1.2), .44, 1.05)
        elif i % 3 == 1:
            s.use("fixed", STRAW, 0)
            s.tube(place(turn(6, 5, 20 * i), vec(x, y, 1.2)), [(0, .95, .85), (.5, .90, .80), (1.0, .55, .5), (1.35, .05, .05)], "hair", s.segments(12, 8, 5), shape=lambda kk, a: 1 + (.10 * math.sin(5 * a + kk) if s.detail == 0 else 0))
        else:
            for j in range(7 if s.detail == 0 else 4):
                s.use("fixed", tuple(v * (.7 + .06 * j) for v in WOOD), 0)
                a = vec(x - .7 + .22 * (j % 4), y - .9 + .1 * j, 1.3 + .22 * (j // 4))
                s.rod(a, a + vec(.4 * math.sin(j * 2), 1.9, .25 * math.cos(j)), .11, .09, "wood", 6)
    top = mast(s, h, k, -.02, 9.8, 8.6, 6.2, cloth=("fixed", (.70, .58, .44)), stripes=("main", None, 3, "v"), emblem=False, base=1.2)
    for x in (-1, 1):                   # iron baskets with fire hang over the bow
        p = h.point(-.90, 1.0) * vec(x, 1, 1)
        s.use("fixed", IRON, 0)
        s.rod(p, p + vec(x * .4, -1.8, 1.3), .05, None, "iron", 5)
        s.tube(place(EYE, p + vec(x * .4, -1.8, .75)), [(0, .20, .20), (.35, .32, .32)], "iron", 8, cap=(True, False))


@ship("elven", Hull(26, 6.4, 1.7, .8, (2.6, 1.8), (3.0, 1.6), (2.0, 2.0), .58, .85))
def elven(s, h, k):
    """A slender white ship with the neck of a swan and wings along its sides."""
    white = (.90, .89, .86)
    shell(s, h, white, (.62, .66, .70), {0: ("metal", None, "bronze"), 2: ("main",)}, inner_low=.4)
    wale(s, h, .99, .09, "metal", None), wale(s, h, .70, .07, "metal", None)
    p = h.point(-1, 1) * vec(0, 1, 1)
    _, b = spine(s, h, white, .15, .1, .1, [], [(.4, .7), (.45, 1.6), (.15, 2.4)])
    neck_head(s, [p + vec(0, .4, -.5), p + vec(0, -.35, .5), p + vec(0, -.30, 1.6), p + vec(0, .15, 2.6), p + vec(0, .05, 3.5), p + vec(0, -.55, 3.9), p + vec(0, -1.05, 3.65)], [.46, .42, .32, .25, .22, .21, .20], "swan", "fixed", white)
    neck_head(s, [b, b + vec(0, -.1, .3), b + vec(0, -.3, .5)], [.12, .11, .10], "spiral", "metal")
    for x in (-1, 1):                   # wings
        for r in range(4 if s.detail < 2 else 2):
            n = s.segments(12, 7, 4)
            a, e = -.90 + .05 * r, -.30 + .26 * r
            grid = [[h.point(a + (e - a) * j / (n - 1), .70 + .10 * r * .5 + .30 * i / 2, .10 + .05 * r) * vec(x, 1, 1) + vec(0, 0, (.30 + .22 * r) * (i / 2) * math.sin(math.pi * min(.15 + j / (n - 1), 1))) for j in range(n)] for i in reversed(range(3))]
            s.use("fixed", tuple(v * (1 - .05 * r) for v in white), 0)
            s.sheet(grid, "feather", None, thickness=.04 * x)
    deck(s, h, 1.15, -.92, .92, (.86, .80, .68))
    oars(s, h, k, 9, -.40, .52, 1.05, 4.6, tint=white, blade="metal")
    rudders(s, h, .80, 4.0, white)
    cabin(s, h, .56, .82, 1.6, 2.2, kind="awning")
    top = mast(s, h, k, -.06, 12.0, 8.4, 8.6, cloth=("fixed", (.96, .96, .94)), stripes=None, base=1.15, tint=white, bulge=.22)
    streamer(s, top + vec(0, 0, .2), 2.6, .5)
    railing(s, h, -.1, .5, .6, lattice=True, tint=white)
    elf = ("head.f", "neck.f", "arms.f", "legs.f", "feet.boots", "gown.sleeved", "hair.long")
    person_on(s, vec(0, h.point(.50, 1)[1], 1.15), 0, elf, "idle.civil", .3), person_on(s, vec(-1.2, h.point(.05, 1)[1], 1.15), 60, elf, "idle.staff", .7)


@ship("plane", Hull(10, 2, 1, 1))
def plane(s, h, k):
    """The Mustang that has always been hidden in the original as a joke."""
    silver, n = (.78, .80, .82), s.segments(18, 12, 7)
    m = place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, 5.6, 2.0))
    s.use("fixed", silver, 0)
    s.tube(m, [(0, .05, .10, 0, .3), (.8, .20, .34, 0, .22), (3.0, .48, .70, 0, .06), (5.4, .66, .92), (7.4, .66, .90), (9.4, .60, .74), (10.6, .46, .54), (11.1, .34, .38)], "iron", n)
    s.use("fixed", (.25, .32, .36), 0)
    s.tube(place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, 2.2, 2.75)), [(0, .10, .06), (.6, .36, .40), (1.5, .42, .62), (2.4, .34, .36), (2.8, .10, .06)], "bronze", n)
    s.use("fixed", silver, 0)
    s.tube(place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, 1.4, 1.15)), [(0, .10, .10), (.8, .36, .34), (2.2, .40, .34), (2.4, .38, .30)], "iron", n, cap=(False, True))
    for x in (-1, 1):
        def wing(root, tip, y0, y1, c0, c1, z0, z1, thick):
            rows = []
            for t in np.linspace(0, 1, 4):
                y, c, z, w = y0 + (y1 - y0) * t, c0 + (c1 - c0) * t, z0 + (z1 - z0) * t, thick * (1 - .55 * t)
                rows.append([vec(x * (root + (tip - root) * t), y + c * a, z + w * b) for a, b in ((-.5, 0), (-.35, .8), (-.05, 1), (.3, .6), (.5, 0), (.3, -.4), (-.05, -.6), (-.35, -.5), (-.5, 0))])
            s.rows(rows, [[s.strip("iron", j * .5 + i, .1 + .8 * (j % 2)) for j in range(9)] for i in range(4)], flip=x > 0)
            s.cap(rows[-1][:-1], "iron", [[(0, 1.0)]] * 8, x < 0)
        s.use("fixed", silver, 0)
        wing(.4, 6.6, -1.3, -.8, 3.1, 1.5, 1.45, 1.95, .24)
        wing(.15, 2.3, 4.7, 5.0, 1.6, .9, 2.35, 2.35, .10)
        s.use("player", None, 0)
        c = vec(x * 4.3, -.95, 2.02)
        s.tube(place(EYE, c), [(0, .62, .62), (.02, .60, .60), (.022, .01, .01)], "linen", n)
    s.use("player", None, 0)
    s.sheet([[vec(0, 4.9 + .5 * i, 2.5 + 1.5 * i / 2), vec(0, 5.9 + .1 * i, 2.4 + 1.5 * i / 2)] for i in reversed(range(3))], "iron", None, thickness=.08)
    s.use("player", None, S["wheel"])
    s.tube(place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, -5.5, 2.0)), [(0, .36, .36), (.35, .30, .30), (.70, .16, .16), (.85, .01, .01)], "iron", n)
    s.use("fixed", (.12, .12, .13), S["wheel"])
    for i in range(4):
        d = turn(y=90 * i) @ vec(0, 0, 1)
        side = np.cross(d, vec(0, 1, 0))
        s.sheet([[vec(0, -5.75, 2.0) + d * r + side * w for w in (-.14, .14)] for r in (.25, 1.0, 1.7)], "iron", None, thickness=.04)
