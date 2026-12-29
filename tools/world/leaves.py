"""Builds twigs, needles, fronds, grasses, flowers and berries from real geometry and photographs them for the crowns of the trees.

    blender -b --factory-startup --python leaves.py -- <work folder> <output folder> [names | join]

The sheet has 8 x 8 cells of 512 pixels; some pictures cover several. plants_colour.png: colour, alpha is what is there.
plants_detail.png: normal, roughness, and the share that takes the tint of the model. `plants.py` knows the places from CELLS.
"""
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
F, CELL, GRID, TAU = np.float32, 512, 8, 2 * math.pi
# Name: column, row, width and height in cells.
CELLS = {n: (i % 8, i // 8, 1, 1) for i, n in enumerate((
    "oak_a", "oak_b", "beech_a", "beech_b", "maple_a", "maple_b", "birch_a", "birch_b",
    "olive_a", "olive_b", "pine_a", "pine_b", "fir_a", "fir_b", "cypress_a", "cypress_b",
    "cedar_a", "cedar_b", "acacia_a", "acacia_b", "bamboo_a", "bamboo_b", "twigs_a", "twigs_b"))}
CELLS.update({"date": (0, 3, 2, 1), "palm": (2, 3, 2, 1), "fern": (4, 3, 2, 1), "banana": (6, 3, 2, 1)})
CELLS.update({n: (i % 8, 4 + i // 8, 1, 1) for i, n in enumerate((
    "fan", "jungle_a", "jungle_b", "blossom", "berries", "berries_dark", "grapes", "apples",
    "grass", "grass_tall", "grass_dry", "grass_wispy", "grass_bloom", "poppies", "lavender", "reeds",
    "cattails", "papyrus", "wheat", "rice", "thistle", "aloe", "scrub", "ivy",
    "litter", "floor", "lilies", "daisies", "figs", "dates", "cones", "heather"))})

LEAF = [(.62, .66, .54), (.70, .72, .58), (.58, .64, .50), (.74, .74, .60)]
TWIG = [(.30, .22, .15), (.36, .27, .19), (.26, .20, .14)]
GREEN, DEEP = [(.16, .26, .07), (.22, .32, .09), (.12, .20, .06)], [(.07, .13, .04), (.10, .17, .05)]


# Geometry ----------------------------------------------------------------------------------------------------------------------

def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Scene:
    def __init__(self, seed, wide=1.0, high=1.0):
        self.rng = np.random.default_rng(seed)
        self.wide, self.high, self.parts = wide, high, []

    def add(self, points, faces, colour, share=1.0, rough=.6, soft=.4):
        n = len(points)
        self.parts.append((np.asarray(points, F), np.asarray(faces, np.int32), np.broadcast_to(np.asarray(colour, F), (n, 3)), np.stack([np.broadcast_to(np.asarray(v, F), n) for v in (rough, share, soft)], -1)))

    def tones(self, palette, n, spread=.12):
        palette, r = np.asarray(palette, F), self.rng
        a, b, t = palette[r.integers(len(palette), size=n)], palette[r.integers(len(palette), size=n)], r.random((n, 1))
        return (a * (1 - t) + b * t) * r.normal(1, spread, (n, 1)).clip(.6, 1.5)

    def leaves(self, root, way, face, length, width, shape, palette, rows=7, share=1.0, rough=.55, fold=.22, droop=.18, wave=0.0, spread=.14, veins=.10, rib=1.18, edge=1.0, soft=.35, slant=.10):
        """Many leaves at once: from `root` along `way`, their upper side towards `face`. `shape(t)` is the half width, 0..1."""
        r, n = self.rng, len(root)
        way = unit(np.asarray(way, float))
        side = unit(np.cross(np.asarray(face, float), way))
        up = np.cross(way, side)
        length, width = np.broadcast_to(length, n).astype(float), np.broadcast_to(width, n).astype(float)
        droop = droop * r.uniform(.3, 1.7, n)
        wave_at = r.random(n) * TAU
        cols = np.array((-1, -.5, 0, .5, 1.0))
        t = np.linspace(0, 1, rows)
        w = np.array([shape(x) for x in t])
        points, shade = np.empty((n, rows, 5, 3)), np.empty((rows, 5))
        for i in range(rows):
            for j, c in enumerate(cols):
                along = min(t[i] + slant * abs(c) * w[i], 1.02) if 0 < i < rows - 1 else t[i]
                lift = fold * abs(c) * w[i] * width - droop * length * along ** 2 + wave * width * abs(c) * np.sin(along * 14 + wave_at + c)
                points[:, i, j] = root + way * (length * along)[:, None] + side * (c * w[i] * width * .5)[:, None] + up * lift[:, None]
                shade[i, j] = (rib if c == 0 else 1.0) * (1 + (veins if i % 2 else -veins) * (abs(c) == .5)) * (edge if abs(c) == 1 else 1) * (.86 + .22 * t[i])
        colour = self.tones(palette, n, spread)[:, None, None, :] * shade[None, :, :, None]
        a = (np.arange(rows - 1)[:, None] * 5 + np.arange(4)).ravel()
        faces = np.concatenate([np.stack([a, a + 1, a + 6], -1), np.stack([a, a + 6, a + 5], -1)])[None] + (np.arange(n) * rows * 5)[:, None, None]
        self.add(points.reshape(-1, 3), faces.reshape(-1, 3), np.broadcast_to(colour, points.shape).reshape(-1, 3), share, rough, soft)

    def stem(self, path, r0, r1, palette=TWIG, share=0.0, sides=5, rough=.8):
        """A round stem along a path."""
        p = np.asarray(path, float)
        n = len(p)
        d = unit(np.gradient(p, axis=0))
        x = unit(np.cross(d, (.02, .03, 1.0)))
        y = np.cross(d, x)
        a = np.arange(sides) / sides * TAU
        r = np.linspace(r0, r1, n)[:, None, None]
        points = p[:, None] + (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]) * r
        i = (np.arange(n - 1)[:, None] * sides + np.arange(sides)).ravel()
        j = (np.arange(n - 1)[:, None] * sides + (np.arange(sides) + 1) % sides).ravel()
        faces = np.concatenate([np.stack([i, j, j + sides], -1), np.stack([i, j + sides, i + sides], -1)])
        self.add(points.reshape(-1, 3), faces, self.tones(palette, 1, .06)[0], share, rough, 0)

    def balls(self, centre, size, palette, share=0.0, rough=.35, long=1.0, way=None, spread=.12, eye=None):
        """Berries and other round things; `eye` colours the end that looks away from the stalk."""
        centre = np.asarray(centre, float)
        n = len(centre)
        size = np.broadcast_to(size, n).astype(float)
        rows, cols = 7, 10
        lat, lon = np.linspace(0, math.pi, rows), np.arange(cols) / cols * TAU
        ball = np.stack([np.sin(lat)[:, None] * np.cos(lon), np.sin(lat)[:, None] * np.sin(lon), np.broadcast_to(np.cos(lat)[:, None], (rows, cols)) * long], -1).reshape(-1, 3)
        way = unit(np.asarray(way if way is not None else np.tile((0.0, -1, .3), (n, 1)), float))
        x = unit(np.cross(way, (.03, .02, 1.0)))
        y = np.cross(way, x)
        points = centre[:, None] + (x[:, None] * ball[None, :, :1] + y[:, None] * ball[None, :, 1:2] + way[:, None] * ball[None, :, 2:]) * size[:, None, None]
        colour = np.repeat(self.tones(palette, n, spread)[:, None], rows * cols, 1)
        if eye is not None:
            colour[:, :cols] = eye
        i = (np.arange(rows - 1)[:, None] * cols + np.arange(cols)).ravel()
        j = (np.arange(rows - 1)[:, None] * cols + (np.arange(cols) + 1) % cols).ravel()
        faces = np.concatenate([np.stack([i, i + cols, j + cols], -1), np.stack([i, j + cols, j], -1)])[None] + (np.arange(n) * rows * cols)[:, None, None]
        self.add(points.reshape(-1, 3), faces.reshape(-1, 3), colour.reshape(-1, 3), share, rough, 0)

    def flowers(self, centre, size, petals, palette, heart, face=None, slim=.55, cup=.25, share=0.0, spread=.06):
        centre = np.asarray(centre, float)
        n, r = len(centre), self.rng
        face = unit(np.asarray(face, float) if face is not None else unit(r.normal(0, .35, (n, 3)) + (0, 0, 1)))
        x = unit(np.cross(face, unit(r.normal(size=(n, 3)))))
        y = np.cross(face, x)
        turn = r.random(n) * TAU
        size = np.broadcast_to(size, n).astype(float)
        for k in range(petals):
            a = turn + TAU * k / petals
            way = x * np.cos(a)[:, None] + y * np.sin(a)[:, None] + face * cup
            self.leaves(centre + face * .002 * k, way, face, size, size * slim * 2 * math.sin(math.pi / petals) * 1.6 + size * .12, lambda t: math.sin(math.pi * min(t * .82 + .12, 1)) ** .7, palette, 5, share, .6, .1, .05, spread=spread, veins=.03, rib=.96)
        self.balls(centre + face * (size * .10)[:, None], size * .20, [heart], share, .8, .6, face, .08)


def curve(a, b, bend=(0, 0, 0), n=7):
    a, b, bend = (np.asarray(v, float) for v in (a, b, bend))
    t = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * t + bend * (4 * t * (1 - t))


def along(path, t):
    """Points and directions on a path at shares t."""
    p = np.asarray(path, float)
    x = np.clip(np.asarray(t, float), 0, 1) * (len(p) - 1)
    i = np.minimum(x.astype(int), len(p) - 2)
    return p[i] + (p[i + 1] - p[i]) * (x - i)[:, None], unit(p[i + 1] - p[i])


# Shapes of leaves ----------------------------------------------------------------------------------------------------------------

def ovate(t):
    return math.sin(math.pi * min(max(t, 0), 1) ** .82) ** .85 if t > .06 else .06


def lance(t):
    return math.sin(math.pi * min(max(t, 0), 1) ** .9) ** .8 if t > .04 else .08


def lobed(t):
    return (.10 if t < .10 else (.45 + .60 * math.sin(math.pi * min(t * .95, 1)) ** .8) * (.74 + .27 * math.cos(TAU * (t * 3.6 - .10)))) * (1 if t < .93 else .62 if t < .98 else .25)


def heart(t):
    return max(0, (1 - t) ** .75 * min(1, (t + .02) * 7)) if t > .02 else .1


def needle(t):
    return 1.0 if t < .8 else .55 if t < .97 else .05


def blade(t):
    return (.7 + .3 * min(1, t * 3)) * (1 - max(0, t - .35) / .65) ** .7 if t < .995 else .02


# Pictures ------------------------------------------------------------------------------------------------------------------------

def spray(s, leaf, count=9, per=9, reach=.40, stem=.012, first=.03, open_=(35, 72), palette=TWIG, gap=.10, straight=False):
    """A twig from the lower edge with side twigs; `leaf(roots, ways, faces)` hangs leaves on it."""
    r = s.rng
    main = curve((.5, .0, 0), (.5 + (0 if straight else r.uniform(-.06, .06)), .86, .03), (r.uniform(-.05, .05), 0, .05))
    s.stem(main, stem, stem * .4, palette)
    roots, ways, faces = [], [], []
    def dress(path, m, start=.12):
        t = np.linspace(start, 1.0, m)
        p, d = along(path, t)
        for i in range(m):
            q = 1 if i % 2 else -1
            side = unit(np.cross((0, 0, 1.0), d[i]))
            a = math.radians(r.uniform(28, 68)) if i < m - 1 else math.radians(r.uniform(-12, 12))
            w = d[i] * math.cos(a) + side * q * math.sin(a) + np.array((0, 0, r.uniform(-.35, .45)))
            roots.append(p[i] + (0, 0, r.uniform(-.02, .05))), ways.append(w), faces.append(unit(np.array((r.normal(0, .38), r.normal(0, .38), 1.0))))
    dress(main, per + 6, .10)
    for i in range(count):
        t = first + (.90 - first) * (i + .5) / count
        p, d = along(main, [t])
        q = 1 if i % 2 else -1
        a = math.radians(r.uniform(*open_)) * (1 - .35 * t)
        side = unit(np.cross((0, 0, 1.0), d[0]))
        far = reach * (1.05 - .55 * abs(t - .38) / .62) * r.uniform(.86, 1.06)
        e = p[0] + (d[0] * math.cos(a) + side * q * math.sin(a)) * far + (0, 0, r.uniform(-.06, .10))
        e = np.array((min(max(e[0], gap), 1 - gap), min(e[1], 1 - gap), e[2]))
        path = curve(p[0], e, (0, r.uniform(-.02, .05), r.uniform(-.02, .05)))
        s.stem(path, stem * .6, stem * .22, palette)
        dress(path, per)
    leaf(np.array(roots), np.array(ways), np.array(faces))


def broad(s, shape, size, slim, count=9, per=9, rows=9, palette=LEAF, rough=.5, fold=.2, droop=.25, reach=.42, **more):
    r = s.rng
    spray(s, lambda p, w, f: s.leaves(p, w, f, size * r.uniform(.75, 1.15, len(p)), size * slim * r.uniform(.85, 1.1, len(p)), shape, palette, rows, 1.0, rough, fold, droop, **more), count, per, reach)


def palmate(s, p, w, f, size, lobes, palette, slim=.42, open_=118):
    """Leaves whose fingers start from one point: maple, fig."""
    r = s.rng
    tone = s.rng.normal(1, .10, len(p))[:, None].clip(.75, 1.3)
    side = unit(np.cross(f, w))
    w = unit(w - f * (w * f).sum(-1, keepdims=True))
    size = size * r.uniform(.8, 1.12, len(p))
    for k, (a, l) in enumerate(lobes):
        a = math.radians(a)
        d = w * math.cos(a) + side * math.sin(a)
        s.leaves(p + w * (size * .06)[:, None] + f * .001 * k, d, f, size * l, size * slim * (.7 + .3 * l), lambda t: (.42 + .58 * math.sin(math.pi * min(t * .9 + .05, 1))) * (.82 + .24 * math.cos(TAU * (t * 2.6 - .3))) if t < .97 else .05, palette, 8, 1.0, .5, .12, .16, spread=.05, veins=.06)


def oak(s):
    broad(s, lobed, .165, .66, 12, 10, 29, slant=.03, veins=.05)


def beech(s):
    broad(s, ovate, .135, .62, 13, 10, 9, fold=.26)


def birch(s):
    broad(s, heart, .108, .82, 13, 10, 8, fold=.18, droop=.35, reach=.42)


def maple(s):
    spray(s, lambda p, w, f: palmate(s, p, w, f, .135, ((0, 1.0), (46, .88), (-46, .88), (96, .56), (-96, .56)), LEAF, .36), 11, 7, .42)


def olive(s):
    r = s.rng
    tones = [(.60, .66, .54), (.68, .72, .62), (.86, .88, .82), (.56, .62, .50)]
    spray(s, lambda p, w, f: s.leaves(p, w, f, .130 * r.uniform(.75, 1.15, len(p)), .026 * r.uniform(.85, 1.2, len(p)), lance, tones, 6, 1.0, .45, .15, .12, spread=.10), 12, 15, .42, open_=(25, 55))


def needles(s, tips, ways, per, length, width, open_, palette, back=.10, share=1.0, droop=.12, soft=.5):
    """Bundles of needles around the ends of twigs."""
    r, n = s.rng, len(tips) * per
    p, w = np.repeat(np.asarray(tips, float), per, 0), np.repeat(unit(np.asarray(ways, float)), per, 0)
    out = unit(r.normal(size=(n, 3)) * (1, 1, .8))
    out = unit(out - w * (out * w).sum(-1, keepdims=True))
    a = np.radians(r.uniform(*open_, n))[:, None]
    d = w * np.cos(a) + out * np.sin(a)
    s.leaves(p - w * (r.random(n) * back)[:, None], d, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .3, (n, 3)), length * r.uniform(.75, 1.1, n), width, needle, palette, 4, share, .5, .1, droop, spread=.16, veins=0, rib=1.1, soft=soft)


def pine(s, count=9, long=.150):
    """Brushes of needles at the ends of thin twigs, with air between them."""
    r = s.rng
    main = curve((.5, .05, 0), (.5 + r.uniform(-.03, .03), .74, .04), (r.uniform(-.06, .06), 0, .04))
    s.stem(main, .010, .005)
    tips, ways = [main[-1]], [main[-1] - main[-2]]
    for i in range(count):
        t = .14 + .74 * i / (count - 1)
        p, d = along(main, [t])
        a = math.radians((1 if i % 2 else -1) * r.uniform(48, 70) * (1.12 - .45 * t))
        w = np.array((math.sin(a), math.cos(a), r.uniform(-.3, .6)))
        e = p[0] + w * r.uniform(.27, .35) * (1.08 - .42 * t)
        e = np.array((np.clip(e[0], .15, .85), min(e[1], .84), e[2]))
        s.stem(curve(p[0], e, (0, .02, 0)), .006, .004)
        tips.append(e), ways.append(e - p[0] + (0, .05, 0))
        if i % 3 != 2:
            tips.append(p[0] + (e - p[0]) * .40 + (0, 0, .03)), ways.append(e - p[0] + (r.normal(0, .05), .16, .06))
    palette = [(.60, .68, .56), (.70, .76, .62), (.50, .58, .48), (.78, .80, .64)]
    needles(s, tips, ways, 120, long, .0072, (8, 74), palette, .07)


def fir(s, droop=0.0):
    r = s.rng
    main = curve((.5, 0, 0), (.5, .93, 0), (r.uniform(-.02, .02), 0, .03))
    s.stem(main, .012, .004)
    roots, ways = [], []
    def comb(path, m, start=.05):
        t = np.linspace(start, 1, m)
        p, d = along(path, t)
        for q in (-1, 1, 0):
            side = unit(np.cross(np.tile((0, 0, 1.0), (m, 1)), d))
            a = np.radians(r.uniform(38, 66, m))[:, None]
            roots.append(p), ways.append(d * np.cos(a) + side * q * np.sin(a) + np.stack([r.normal(0, .1, m), r.normal(0, .1, m), r.uniform(.0, .5, m) + (.4 if q == 0 else 0)], -1))
    comb(main, 90)
    for i in range(22):
        t = .06 + .88 * i / 22
        p, d = along(main, [t])
        q = 1 if i % 2 else -1
        far = .45 * (1 - t) ** .65 * r.uniform(.88, 1.05) + .06
        a = math.radians(r.uniform(46, 62))
        e = p[0] + np.array((q * math.sin(a) * far, math.cos(a) * far, r.uniform(-.03, .03)))
        e[0] = np.clip(e[0], .05, .95)
        path = curve(p[0], e, (0, .02, .01))
        s.stem(path, .006, .003)
        comb(path, int(26 + 60 * far))
    p, w = np.concatenate(roots), np.concatenate(ways)
    n = len(p)
    s.leaves(p, w, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .3, (n, 3)), .040 * r.uniform(.7, 1.15, n), .0085, needle, [(.60, .68, .54), (.68, .75, .60), (.52, .60, .48), (.78, .82, .66)], 4, 1.0, .45, .1, .05, spread=.13, veins=0, soft=.5)


def cypress(s):
    """Dense scaly sprays that point upwards."""
    r = s.rng
    roots, ways = [], []
    def grow(p, d, far, level):
        e = p + d * far
        e[0] = np.clip(e[0], .04, .96)
        path = curve(p, e, (r.normal(0, .02), 0, r.normal(0, .02)), 6)
        m = int(10 + far * 90)
        q, w = along(path, np.linspace(0, 1, m))
        for side in (-1, 1):
            roots.append(q), ways.append(w + np.stack([np.full(m, side * .55), np.full(m, .1), r.uniform(-.2, .5, m)], -1))
        if level:
            k = 9 if level == 2 else 6
            for i in range(k):
                o, w1 = along(path, [.12 + .82 * i / k])
                a = math.radians((1 if i % 2 else -1) * r.uniform(18, 40))
                w2 = np.array((w1[0][0] * math.cos(a) + w1[0][1] * math.sin(a), w1[0][1] * math.cos(a) - w1[0][0] * math.sin(a), r.uniform(-.15, .25)))
                grow(o[0], unit(w2), far * r.uniform(.34, .52) * (1.1 - .4 * i / k), level - 1)
    for x, a in ((.5, 0), (.42, -14), (.58, 14), (.47, -6), (.54, 7)):
        grow(np.array((x, .0, r.uniform(-.05, .08))), unit(np.array((math.sin(math.radians(a)), math.cos(math.radians(a)), .05))), r.uniform(.72, .90), 2)
    p, w = np.concatenate(roots), np.concatenate(ways)
    keep = (p[:, 1] < .97) & (p[:, 0] > .03) & (p[:, 0] < .97)
    p, w = p[keep], w[keep]
    n = len(p)
    s.leaves(p, w, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .4, (n, 3)), .026 * r.uniform(.8, 1.2, n), .011, lance, [(.60, .66, .52), (.70, .74, .58), (.50, .58, .46)], 4, 1.0, .6, .15, .0, spread=.14, veins=0)


def cedar(s):
    """Flat pads with rosettes of short needles."""
    r = s.rng
    tips, ways = [], []
    main = curve((.5, 0, 0), (.5, .85, 0), (r.uniform(-.05, .05), 0, 0))
    s.stem(main, .016, .005)
    for i in range(14):
        p, d = along(main, [.10 + .88 * i / 14])
        q = 1 if i % 2 else -1
        t = i / 14
        far = .43 * (1 - .6 * t) * r.uniform(.8, 1.05)
        a = math.radians(r.uniform(50, 74) * (1 - .35 * t))
        e = p[0] + np.array((q * math.sin(a) * far, math.cos(a) * far, 0))
        e[0] = np.clip(e[0], .07, .93)
        path = curve(p[0], e, (0, .03, 0))
        s.stem(path, .008, .003)
        m = int(4 + far * 26)
        g, w = along(path, np.linspace(.12, 1, m))
        for k in range(m):
            for j in range(2):
                tips.append(g[k] + (r.normal(0, .018), r.normal(0, .018), .015)), ways.append((r.normal(0, .3), r.normal(0, .3) + .1, 1.0))
    needles(s, tips, ways, 26, .042, .0062, (20, 88), [(.60, .68, .60), (.70, .77, .68), (.52, .60, .52), (.80, .84, .74)], .01, droop=.02)


def feathers(s, count, far, leaflets, long, wide, palette=LEAF, stem=.008, big=.86):
    """Twigs with small feathered leaves: acacia, tamarind."""
    r = s.rng
    main = curve((.5, 0, 0), (.5, big, .02), (r.uniform(-.06, .06), 0, .04))
    s.stem(main, stem * 1.6, stem * .5)
    P, W, L = [], [], []
    for i in range(count):
        o, d = along(main, [.06 + .92 * i / count])
        for j in range(3):
            a = math.radians((1 if (i + j) % 2 else -1) * r.uniform(20, 95))
            e = o[0] + np.array((math.sin(a), math.cos(a), 0)) * far * r.uniform(.6, 1.1) + (0, 0, r.uniform(-.05, .10))
            e[:2] = np.clip(e[:2], .06, .95)
            path = curve(o[0], e, (0, .02, .02))
            s.stem(path, stem * .5, stem * .2)
            q, w = along(path, np.linspace(.15, 1, leaflets))
            side = unit(np.cross(np.tile((0, 0, 1.0), (leaflets, 1)), w))
            for k in (-1, 1):
                P.append(q), W.append(w * .45 + side * k), L.append(long * np.sin(np.linspace(.35, 2.9, leaflets)) ** .5)
    p, w, l = np.concatenate(P), np.concatenate(W), np.concatenate(L)
    n = len(p)
    s.leaves(p, w, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .3, (n, 3)), l * r.uniform(.85, 1.1, n), wide, ovate, palette, 5, 1.0, .55, .1, .1, spread=.12, veins=0)


def acacia(s):
    feathers(s, 15, .23, 15, .034, .017)


def bamboo(s):
    r = s.rng
    spray(s, lambda p, w, f: s.leaves(p, w * (1, 1, .5) - (0, .15, 0), f, .200 * r.uniform(.7, 1.15, len(p)), .030 * r.uniform(.85, 1.2, len(p)), lance, LEAF, 7, 1.0, .5, .12, .30, spread=.14), 9, 7, .36, .007, palette=[(.36, .40, .16)])


def twigs(s):
    """What is left in winter."""
    r = s.rng
    def grow(p, d, far, width, level):
        e = p + d * far
        path = curve(p, e, (r.normal(0, .03), r.normal(0, .02), r.normal(0, .03)), 7)
        path[:, 0] = np.clip(path[:, 0], .03, .97)
        s.stem(path, width, width * .45, [(.62, .58, .54), (.72, .68, .62)], 1.0, 5, .9)
        for i in range((7, 6, 5, 0)[3 - level] if level else 0):
            o, w = along(path, [.22 + .74 * i / 6])
            a = math.radians((1 if i % 2 else -1) * r.uniform(24, 58))
            w = np.array((w[0][0] * math.cos(a) + w[0][1] * math.sin(a), w[0][1] * math.cos(a) - w[0][0] * math.sin(a), r.uniform(-.3, .4)))
            grow(o[0], unit(w), far * r.uniform(.42, .62) * (1.05 - .35 * i / 6), width * .55, level - 1)
    grow(np.array((.5, 0, 0)), np.array((0, 1.0, .03)), .80, .012, 3)


def feather(s, length, angle, wide, count, palette, rise=.0, tip=.0, profile=None, stem=.013, hang=.10, rough=.45, y=.5):
    """The frond of a palm from left to right; `profile(t)` is the length of its leaflets."""
    r = s.rng
    main = curve((.0, y, 0), (1.96, y, 0), (0, .0, .03), 24)
    s.stem(main, stem, stem * .25, [(.62, .64, .44)], .6, 6)
    t = np.linspace(.10, .995, count)
    profile = profile or (lambda t: math.sin(math.pi * min(t * .86 + .10, 1)) ** .55)
    size = np.array([profile(x) for x in t]) * length
    for q in (-1, 1):
        p, d = along(main, t + r.normal(0, .002, count))
        a = np.radians(angle * (1 - .55 * t) + r.normal(0, 4, count))[:, None]
        w = d * np.cos(a) + np.array((0, q, 0)) * np.sin(a) + np.stack([np.zeros(count), np.zeros(count), r.uniform(-.12, .25, count) + rise], -1)
        s.leaves(p + (0, 0, .004), w, np.tile((0, 0, 1.0), (count, 1)) + r.normal(0, .22, (count, 3)), size * r.uniform(.9, 1.05, count), wide, lance, palette, 7, 1.0, rough, .3, hang, spread=.10, veins=0, rib=1.12)


def date(s):
    feather(s, .46, 58, .030, 92, [(.62, .68, .58), (.70, .75, .64), (.56, .62, .52), (.78, .78, .62)], .15, hang=.03)


def palm(s):
    feather(s, .49, 66, .040, 78, [(.60, .68, .48), (.68, .76, .54), (.54, .62, .44), (.76, .78, .56)], .0, hang=.14)


def fern(s):
    r = s.rng
    main = curve((0, .5, 0), (1.94, .5, 0), (0, 0, .02), 20)
    s.stem(main, .010, .003, [(.40, .36, .20)], .4)
    P, W, L = [], [], []
    for i in range(34):
        t = .10 + .88 * i / 34
        o, d = along(main, [t])
        for q in (-1, 1):
            far = .47 * math.sin(math.pi * min(t * .80 + .22, 1)) ** .8 * r.uniform(.94, 1.04) + .012
            e = o[0] + np.array((.22 * far, q * far, r.uniform(-.02, .03)))
            m = max(4, int(far * 44))
            path = curve(o[0], e, (.02, 0, .02))
            s.stem(path, .003, .001, [(.45, .42, .24)], .5, 4)
            g, w = along(path, np.linspace(.04, 1, m))
            side = np.cross(np.tile((0, 0, 1.0), (m, 1)), w)
            for k in (-1, 1):
                P.append(g), W.append(w * .35 + side * k), L.append(.052 * (1 - np.linspace(0, .82, m)) * (far / .47) ** .3)
    p, w, l = np.concatenate(P), np.concatenate(W), np.concatenate(L)
    n = len(p)
    s.leaves(p, w, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .25, (n, 3)), l, .020, ovate, LEAF, 5, 1.0, .6, .1, .1, spread=.10, veins=0)


def banana(s):
    """One great leaf, torn by the wind."""
    r = s.rng
    main = curve((0, .5, 0), (1.96, .5, 0), (0, 0, .06), 24)
    s.stem(main, .020, .006, [(.80, .82, .56)], .7, 6)
    cuts = np.sort(np.concatenate([[.10], r.uniform(.12, .97, 30), [.985]]))
    for q in (-1, 1):
        for a, b in zip(cuts, cuts[1:]):
            n = max(2, int((b - a) * 90))
            tone = s.tones([(.64, .72, .48), (.70, .78, .52), (.60, .68, .46)], 1, .06)[0]
            t = np.linspace(a, b - .003, n)
            half = np.array([.47 * math.sin(math.pi * min(x * .90 + .06, 1)) ** .42 for x in t])
            o, d = along(main, t)
            lift = r.uniform(-.05, .05)
            rows = []
            for c in (0, .33, .66, 1.0):
                rows.append(np.stack([o[:, 0] + .13 * c * half, o[:, 1] + q * c * half * (1 - .02 * r.random()), o[:, 2] + .05 * c - .12 * c * c + lift * c], -1))
            p = np.stack(rows, 1).reshape(-1, 3)
            shade = (np.array((1.12, 1.0, .97, .90))[None] * np.where(np.arange(n) % 2, 1.05, .96)[:, None]).reshape(-1)
            i = (np.arange(n - 1)[:, None] * 4 + np.arange(3)).ravel()
            f = np.concatenate([np.stack([i, i + 1, i + 5], -1), np.stack([i, i + 5, i + 4], -1)])
            s.add(p, f if q > 0 else f[:, ::-1], tone * shade[:, None], 1.0, .35, .3)


def fan(s):
    """A leaf like an open hand; its stalk comes from below."""
    r, n = s.rng, 34
    o = np.array((.5, .40, 0))
    s.stem(curve((.5, 0, 0), o), .012, .010, [(.60, .62, .40)], .6)
    a = np.radians(np.linspace(-142, 142, n) + r.normal(0, 1.5, n))
    w = np.stack([np.sin(a), np.cos(a), np.full(n, .10)], -1)
    side = np.where(np.arange(n) % 2, 1, -1)[:, None] * .12
    far = .48 * (1 - .16 * (np.abs(a) / 2.5) ** 2) * r.uniform(.94, 1.03, n)
    s.leaves(np.tile(o, (n, 1)), w, np.tile((0, 0, 1.0), (n, 1)) + np.stack([np.cos(a), -np.sin(a), np.zeros(n)], -1) * side, far, .078, lambda t: min(1, .16 + t * 1.7) * (1 if t < .55 else max(.03, 1 - (t - .55) / .45)), [(.62, .68, .54), (.70, .75, .58), (.56, .62, .48)], 10, 1.0, .45, .35, .10, spread=.07, veins=0, rib=1.2, slant=0)


def jungle_a(s):
    """Great leaves with notches."""
    r = s.rng
    for i, (x, y, a, l) in enumerate(((.5, .0, 2, .62), (.48, .0, -42, .56), (.52, .0, 44, .56), (.46, .0, -78, .46), (.54, .0, 80, .46), (.5, .0, -20, .44), (.5, .0, 24, .42), (.49, .02, 60, .34), (.51, .02, -60, .34))):
        a = math.radians(a)
        d = np.array((math.sin(a), math.cos(a), 0))
        p0 = np.array((x, y, .02 * i))
        p1 = p0 + d * l * .55
        s.stem(curve(p0, p1, (0, .02, .05)), .009, .006, [(.55, .60, .36)], .7)
        shape = lambda t: (1 - t) ** .55 * min(1, .45 + t * 5) * (.80 + .22 * math.cos(TAU * t * 5.5)) if t < .98 else .03
        s.leaves(p1[None] - d * .03, (d + (0, 0, .12))[None], np.array(((r.normal(0, .25), r.normal(0, .25), 1.0),)), l * .78, l * .62, shape, [(.58, .68, .48), (.66, .76, .54)], 23, 1.0, .32, .16, .22, veins=.08, rib=1.25, spread=.06)


def jungle_b(s):
    """A bundle of long arching leaves."""
    r, n = s.rng, 26
    a = np.radians(np.linspace(-84, 84, n) + r.normal(0, 5, n))
    order = r.permutation(n)
    w = np.stack([np.sin(a), np.cos(a), r.uniform(-.1, .3, n)], -1)
    s.leaves(np.stack([.5 + .05 * np.sin(a), np.zeros(n) + .01, .01 * order], -1), w, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .3, (n, 3)), .80 * r.uniform(.62, 1.0, n) * (1 - .25 * (np.abs(a) / 1.5)), .085, lambda t: min(1, .3 + 2.4 * t) * (1 - t ** 2.2) ** .8 if t < .99 else .02, [(.58, .68, .46), (.66, .76, .52), (.74, .80, .58)], 12, 1.0, .35, .25, .30, spread=.09, veins=.03, rib=1.25)


def on_twigs(s, leaf, what, count=8, per=6, reach=.40):
    """Leaves and between them something else on the same twig: `what(points)`."""
    keep = {}
    def both(p, w, f):
        leaf(p, w, f)
        keep["p"], keep["w"] = p, w
    spray(s, both, count, per, reach)
    what(keep["p"], unit(keep["w"]))


def blossom(s):
    r = s.rng
    def bloom(p, w):
        q = np.repeat(p, 5, 0) + r.normal(0, .032, (len(p) * 5, 3)) + (0, 0, .05)
        q[:, :2] = np.clip(q[:, :2], .05, .95)
        s.flowers(q, .030 * r.uniform(.8, 1.2, len(q)), 5, [(.90, .84, .84), (.94, .92, .92), (.86, .70, .74)], (.80, .62, .25), slim=.8, share=0)
    on_twigs(s, lambda p, w, f: s.leaves(p, w, f, .07, .035, ovate, LEAF, 6), bloom)


def with_berries(palette, size, per=2, eye=None, leaf=.105, shape=ovate, slim=.62, cluster=.03, few=.22):
    def make(s):
        r = s.rng
        def fruit(p, w):
            pick = p[r.random(len(p)) < few]
            q = np.repeat(pick, per, 0) + r.normal(0, cluster, (len(pick) * per, 3)) + (0, -.02, .07)
            q[:, :2] = np.clip(q[:, :2], .06, .94)
            s.balls(q, size * r.uniform(.8, 1.15, len(q)), palette, 0, .3, 1, eye=eye)
        on_twigs(s, lambda p, w, f: s.leaves(p, w, f, leaf * r.uniform(.8, 1.15, len(p)), leaf * slim, shape, LEAF, 9, 1, .5, .2, .2), fruit, 9, 7)
    return make


def grapes(s):
    r = s.rng
    def fruit(p, w):
        for i in r.permutation(len(p))[:9]:
            top = p[i] + (0, 0, .09)
            top[:2] = np.clip(top[:2], (.12, .26), (.88, .92))
            k = 34
            t = np.sort(r.random(k)) ** .8
            q = top + np.stack([r.normal(0, 1, k) * .036 * (1.1 - t), -.17 * t, r.uniform(0, 1, k) * .03 * (1.1 - t)], -1)
            s.balls(q, .0155 * r.uniform(.85, 1.1, k), [(.13, .05, .16), (.20, .08, .22), (.09, .05, .14)], 0, .35, spread=.2)
    on_twigs(s, lambda p, w, f: palmate(s, p, w, f, .125, ((0, 1.0), (52, .9), (-52, .9), (104, .66), (-104, .66)), LEAF, .60), fruit, 7, 5)


def apples(s):
    r = s.rng
    def fruit(p, w):
        q = p[r.permutation(len(p))[:11]] + (0, -.03, .10)
        q[:, :2] = np.clip(q[:, :2], .09, .91)
        s.balls(q, .042 * r.uniform(.85, 1.1, len(q)), [(.62, .09, .05), (.70, .22, .07), (.60, .46, .10)], 0, .3, .92, spread=.12)
    on_twigs(s, lambda p, w, f: s.leaves(p, w, f, .115 * r.uniform(.8, 1.1, len(p)), .062, ovate, LEAF, 9, 1, .5, .2, .2), fruit, 9, 8)


def figs(s):
    r = s.rng
    def fruit(p, w):
        q = p[r.permutation(len(p))[:9]] + (0, -.02, .10)
        q[:, :2] = np.clip(q[:, :2], .09, .91)
        s.balls(q, .034 * r.uniform(.85, 1.1, len(q)), [(.22, .10, .20), (.30, .16, .22), (.36, .34, .14)], 0, .5, 1.25, spread=.12)
    on_twigs(s, lambda p, w, f: palmate(s, p, w, f, .145, ((0, 1.0), (55, .88), (-55, .88), (112, .5), (-112, .5)), LEAF, .46), fruit, 7, 5)


def dates(s):
    """A hanging bunch of dates."""
    r = s.rng
    for i in range(26):
        x = r.normal(0, .13)
        path = curve((.5 + x * .15, 1.0, r.uniform(-.05, .05)), (.5 + x * 1.5, .10 + abs(x) * .9 + r.uniform(0, .25), r.uniform(-.08, .12)), (x * .7, .05, 0))
        s.stem(path, .006, .004, [(.68, .48, .16)], 0)
        q, w = along(path, np.linspace(.22, 1, 24))
        q = q + r.normal(0, .018, q.shape)
        q[:, 0] = np.clip(q[:, 0], .06, .94)
        s.balls(q, .0165 * r.uniform(.85, 1.15, len(q)), [(.46, .20, .06), (.58, .30, .08), (.34, .14, .05), (.66, .42, .12)], 0, .35, 1.5, spread=.12)


def tuft(s, n, length, width, lean, palette, spread=.34, share=1.0, droop=.35, heads=None, rough=.6, tight=.5):
    """Blades that rise from the lower edge."""
    r = s.rng
    x = .5 + np.clip(r.normal(0, 1, n) * spread * tight, -.42, .42)
    a = (x - .5) / .42 * lean + r.normal(0, lean * .35, n)
    size = length * r.uniform(.55, 1.0, n) * (1 - .30 * np.abs(x - .5) / .42)
    w = np.stack([np.sin(a), np.cos(a), r.normal(0, .16, n)], -1)
    face = np.stack([-np.sign(a) * r.uniform(.2, .9, n), np.full(n, .5), np.ones(n)], -1)
    p = np.stack([x, np.full(n, -.01), r.uniform(-.2, .2, n)], -1)
    s.leaves(p, w, face, size, width * r.uniform(.75, 1.2, n), blade, palette, 9, share, rough, .22, droop, spread=.14, veins=0, rib=1.08, soft=.6)
    if heads:
        k = r.permutation(n)[:heads[0]]
        for i in k:
            far = size[i] * r.uniform(.98, 1.14)
            path = curve(p[i], p[i] + unit(w[i]) * far + (0, 0, .05), (0, .02, 0), 8)
            path[:, 0] = np.clip(path[:, 0], .03, .97)
            path[:, 1] = np.minimum(path[:, 1], .97)
            s.stem(path, .0035, .002, palette, share, 4)
            heads[1](path[-1], unit(path[-1] - path[-2]))


def ear(s, p, d, long, wide, palette, awn=0.0, share=1.0, per=22):
    r = s.rng
    t = np.linspace(0, 1, per)
    side = unit(np.cross(d, (0, 0, 1.0)))
    q = p - d * long * (1 - t)[:, None] * 1.0
    k = np.where(np.arange(per) % 2, 1, -1)[:, None]
    w = d + side * k * .45 + np.stack([np.zeros(per), np.zeros(per), r.uniform(0, .4, per)], -1)
    s.leaves(q + side * k * wide * .15, w, np.tile((0, 0, 1.0), (per, 1)), long * .26, wide * .6, ovate, palette, 5, share, .7, .3, 0, spread=.10, veins=0)
    if awn:
        s.leaves(q, w * (.6, 1, 1), np.tile((0, 0, 1.0), (per, 1)), awn * r.uniform(.7, 1.1, per), .003, needle, palette, 4, share, .7, 0, 0, spread=.10, veins=0)


def panicle(s, p, d, long, palette, share=1.0, n=26, open_=.5, size=.012):
    """A loose head of seeds."""
    r = s.rng
    t = r.random(n)
    q = p - d * long * (1 - t)[:, None]
    e = q + np.stack([r.normal(0, open_ * long * .5, n) * (1.1 - t), r.uniform(-.1, .5, n) * long * .4, r.normal(0, .02, n)], -1)
    e[:, 0] = np.clip(e[:, 0], .02, .98)
    for a, b in zip(q, e):
        s.stem([a, (a + b) / 2, b], .0016, .0012, palette, share, 3)
    s.balls(e, size * r.uniform(.7, 1.2, n), palette, share, .8, 1.7, e - q + d * .02, .14)


GRASS = [(.62, .70, .46), (.70, .76, .50), (.56, .64, .42), (.78, .80, .56)]
DRY = [(.74, .68, .48), (.82, .76, .56), (.66, .60, .42), (.70, .70, .48)]


def grass(s):
    tuft(s, 210, .84, .022, .62, GRASS, .5, droop=.40)


def grass_tall(s):
    tuft(s, 170, .97, .020, .42, GRASS, .44, droop=.30, heads=(16, lambda p, d: ear(s, p, d, .13, .022, [(.72, .74, .52), (.80, .78, .58)], per=18)))


def grass_dry(s):
    tuft(s, 150, .84, .015, .50, DRY, .44, droop=.30, heads=(22, lambda p, d: panicle(s, p, d, .17, [(.80, .72, .52), (.88, .80, .62)])))


def grass_wispy(s):
    tuft(s, 150, .95, .009, .36, DRY + GRASS[:2], .30, droop=.22, heads=(26, lambda p, d: panicle(s, p, d, .20, [(.84, .80, .66), (.90, .86, .74)], n=20, size=.009)))


def grass_bloom(s):
    r = s.rng
    tuft(s, 150, .72, .020, .60, GRASS, .5, droop=.38)
    kinds = (([(.88, .88, .84)], (.80, .55, .06), 9), ([(.86, .66, .08)], (.62, .36, .04), 7), ([(.40, .34, .72)], (.80, .70, .30), 5), ([(.84, .46, .56)], (.80, .70, .30), 5))
    for i in range(24):
        x, y = r.uniform(.08, .92), r.uniform(.42, .93)
        s.stem(curve((.5 + (x - .5) * .7, 0, 0), (x, y, .1), (0, .05, 0)), .0035, .0025, [(.52, .62, .32)], 1)
        tone, heart_, petals = kinds[i % 4]
        s.flowers([(x, y, .13)], .030 * r.uniform(.85, 1.25), petals, tone, heart_, slim=.6)


def poppies(s):
    r = s.rng
    tuft(s, 90, .60, .018, .55, GRASS, .5, droop=.40)
    for i in range(17):
        x, y = r.uniform(.09, .91), r.uniform(.45, .92)
        s.stem(curve((.5 + (x - .5) * .7, 0, 0), (x, y, .1), (.02, .05, 0)), .0035, .003, [(.50, .56, .34)], 1)
        s.flowers([(x, y, .13)], .052 * r.uniform(.8, 1.15), 4, [(.72, .06, .03), (.80, .12, .04)], (.05, .04, .05), slim=1.0, cup=.5)


def spikes(s, n, palette, long, wide, leaves_, stem=(.52, .58, .40), low=.5):
    r = s.rng
    tuft(s, 90, .50, .014, .70, leaves_, .4, droop=.25)
    for i in range(n):
        a = (i / (n - 1) - .5) * 1.25 + r.normal(0, .06)
        far = r.uniform(.72, .95) * (1 - .18 * abs(a))
        p, e = np.array((.5 + a * .08, 0, 0)), np.array((.5 + math.sin(a) * far * .62, math.cos(a) * far, r.uniform(-.1, .15)))
        path = curve(p, e, (0, .02, 0), 10)
        s.stem(path, .004, .003, [stem], 1)
        q, d = along(path, np.linspace(1 - long, 1, 26))
        q = np.repeat(q, 4, 0) + r.normal(0, wide, (104, 3)) * (1, .5, 1)
        s.balls(q, .0085 * r.uniform(.7, 1.2, len(q)), palette, 0, .8, 1.4, spread=.16)


def lavender(s):
    spikes(s, 19, [(.36, .24, .62), (.46, .34, .72), (.28, .18, .50)], .34, .010, [(.60, .66, .58), (.70, .74, .66)])


def heather(s):
    spikes(s, 21, [(.56, .22, .42), (.66, .34, .52), (.46, .18, .34)], .62, .012, [(.50, .54, .40), (.58, .60, .44)])


def reeds(s):
    r = s.rng
    tuft(s, 60, .98, .030, .30, GRASS + DRY[:1], .5, droop=.26, heads=(11, lambda p, d: panicle(s, p, d, .16, [(.40, .28, .16), (.52, .38, .24)], 0, 40, .35, .010)))


def cattails(s):
    tuft(s, 56, .95, .026, .24, GRASS, .46, droop=.20)
    r = s.rng
    for i in range(9):
        x = .14 + .72 * (i + .5) / 9 + r.normal(0, .02)
        top = r.uniform(.72, .95)
        s.stem(curve((.5 + (x - .5) * .75, 0, 0), (x, top, .12), (0, 0, 0)), .005, .004, [(.55, .60, .36)], 1)
        s.stem([(x, top - .17, .12), (x, top - .16, .12), (x, top - .04, .12), (x, top - .03, .12)], .017, .016, [(.24, .13, .07)], 0, 10)


def papyrus(s):
    r = s.rng
    for i in range(12):
        x = .16 + .68 * (i + .5) / 12 + r.normal(0, .03)
        top = r.uniform(.50, .82)
        e = np.array((x, top, r.uniform(-.1, .15)))
        path = curve((.5 + (x - .5) * .6, 0, 0), e, (0, .03, 0))
        s.stem(path, .008, .006, [(.60, .68, .42)], 1)
        n = 90
        a = r.uniform(-2.0, 2.0, n)
        w = np.stack([np.sin(a), np.cos(a) * .9 + .15, r.normal(0, .5, n)], -1)
        s.leaves(np.tile(e, (n, 1)), w, np.tile((0, 0, 1.0), (n, 1)), .165 * r.uniform(.8, 1.1, n), .0055, needle, [(.62, .72, .42), (.72, .80, .50)], 5, 1, .6, 0, .40, spread=.1, veins=0)


def wheat(s):
    tuft(s, 90, .74, .014, .30, DRY, .60, droop=.25)
    r = s.rng
    for i in range(44):
        x = r.uniform(.05, .95)
        a = r.normal(0, .14)
        e = np.array((np.clip(x + a * .5, .04, .96), r.uniform(.66, .93), r.uniform(-.1, .2)))
        path = curve((x, 0, 0), e, (0, .02, 0), 8)
        s.stem(path, .0035, .003, DRY, 1, 4)
        ear(s, e, unit(path[-1] - path[-2]), .125, .032, [(.84, .74, .50), (.92, .82, .58)], .10, per=22)


def rice(s):
    tuft(s, 150, .86, .016, .36, GRASS, .60, droop=.30)
    r = s.rng
    for i in range(26):
        x = r.uniform(.08, .92)
        e = np.array((x + r.normal(0, .05), r.uniform(.66, .88), .12))
        path = curve((x, 0, 0), e, (0, .06, 0), 8)
        s.stem(path, .003, .0025, GRASS, 1, 4)
        d = unit(np.array((r.choice((-1, 1)) * .8, -.6, .1)))
        q = e + d * np.linspace(0, .13, 22)[:, None] + r.normal(0, .008, (22, 3)) + np.linspace(0, 1, 22)[:, None] ** 2 * np.array((0, -.05, 0))
        s.balls(q, .0085, [(.86, .78, .46), (.80, .78, .42)], .5, .7, 1.7, np.tile(d, (22, 1)))


def thistle(s):
    r, n = s.rng, 30
    a = np.radians(np.linspace(-88, 88, n) + r.normal(0, 5, n))
    w = np.stack([np.sin(a), np.cos(a), r.uniform(-.1, .35, n)], -1)
    s.leaves(np.stack([.5 + .03 * np.sin(a), np.zeros(n), .01 * r.permutation(n)], -1), w, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .25, (n, 3)), .56 * r.uniform(.65, 1.0, n), .15, lambda t: math.sin(math.pi * min(t * .9 + .05, 1)) * (.55 + .5 * abs(math.cos(TAU * t * 3.5))) if t < .98 else .03, [(.64, .70, .62), (.74, .78, .70), (.58, .64, .56)], 17, 1, .6, .2, .15, spread=.08, rib=1.35)
    for x, y, k in ((.5, .86, 1.0), (.32, .70, .85), (.69, .72, .85), (.42, .62, .7), (.60, .58, .7)):
        s.stem(curve((.5, 0, .05), (x, y - .05, .16), (0, .05, 0)), .010, .008, [(.62, .68, .54)], 1)
        s.balls([(x, y - .04, .16)], .045 * k, [(.60, .66, .52)], 1, .7, 1.05, [(0, 1, .2)])
        m = 70
        b = r.uniform(-1.0, 1.0, m)
        s.leaves(np.tile((x, y - .02, .17), (m, 1)), np.stack([np.sin(b), np.cos(b), r.normal(0, .5, m)], -1), np.tile((0, 0, 1.0), (m, 1)), .068 * k, .006, needle, [(.44, .20, .56), (.56, .30, .66)], 4, 0, .6, 0, 0, veins=0)


def aloe(s):
    r, n = s.rng, 24
    a = np.radians(np.linspace(-86, 86, n) + r.normal(0, 4, n))
    w = np.stack([np.sin(a), np.cos(a), r.uniform(-.1, .4, n)], -1)
    s.leaves(np.stack([.5 + .06 * np.sin(a), np.zeros(n), .015 * r.permutation(n)], -1), w, np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .15, (n, 3)), .82 * r.uniform(.6, 1.0, n) * (1 - .22 * np.abs(a) / 1.5), .085, lambda t: (1 - t ** 1.6) ** .9 * min(1, .7 + t) if t < .99 else .02, [(.62, .70, .60), (.70, .77, .66), (.56, .63, .54)], 12, 1, .4, .45, -.02, spread=.07, veins=0, rib=.9, edge=1.18)


def scrub(s):
    """Tangled dry twigs with few small leaves."""
    r = s.rng
    P, W = [], []
    def grow(p, d, far, width, level):
        e = p + d * far
        path = curve(p, e, (r.normal(0, .04), r.normal(0, .03), r.normal(0, .04)), 6)
        path[:, 0], path[:, 1] = np.clip(path[:, 0], .03, .97), np.clip(path[:, 1], 0, .96)
        s.stem(path, width, width * .5, [(.52, .46, .38), (.62, .56, .46)], 0, 4, .9)
        q, w = along(path, r.uniform(.25, 1, 7 if level < 2 else 2))
        P.append(q), W.append(w + r.normal(0, .7, w.shape))
        for i in range(5 if level else 0):
            o, w = along(path, [.2 + .78 * i / 5])
            grow(o[0], unit(w[0] + r.normal(0, .55, 3) * (1, .8, .6) + (0, .1, 0)), far * r.uniform(.45, .7), width * .6, level - 1)
    for i in range(7):
        a = (i / 6 - .5) * 2.3
        grow(np.array((.5 + a * .05, 0, 0)), unit(np.array((math.sin(a), math.cos(a), r.uniform(-.2, .3)))), r.uniform(.42, .56), .008, 2)
    p, w = np.concatenate(P), np.concatenate(W)
    s.leaves(p, w, np.tile((0, 0, 1.0), (len(p), 1)) + r.normal(0, .4, (len(p), 3)), .040 * r.uniform(.7, 1.2, len(p)), .017, ovate, LEAF, 5, 1, .6, .2, .1)


def ivy(s):
    """Hanging vines."""
    r = s.rng
    P, W = [], []
    for i in range(15):
        x = .06 + .88 * (i + .5) / 15
        path = curve((x, 1.0, r.uniform(-.05, .05)), (x + r.normal(0, .06), r.uniform(.02, .45), r.uniform(-.05, .1)), (r.normal(0, .05), 0, 0), 9)
        path[:, 0] = np.clip(path[:, 0], .04, .96)
        s.stem(path, .005, .003)
        m = int(np.linalg.norm(path[-1] - path[0]) * 34)
        q, w = along(path, np.linspace(0, 1, m))
        P.append(q), W.append(w * .7 + np.stack([np.where(np.arange(m) % 2, 1, -1) * .8, np.zeros(m), r.uniform(0, .4, m)], -1))
    p, w = np.concatenate(P), np.concatenate(W)
    s.leaves(p, w, np.tile((0, 0, 1.0), (len(p), 1)) + r.normal(0, .35, (len(p), 3)), .070 * r.uniform(.7, 1.2, len(p)), .055, heart, LEAF, 7, 1, .45, .2, .2)


def disc(r, n, reach=.44, power=.5):
    a, d = r.random(n) * TAU, r.random(n) ** power * reach
    return np.stack([.5 + np.cos(a) * d, .5 + np.sin(a) * d], -1)


def litter(s):
    """Fallen leaves, seen from above."""
    r, n = s.rng, 330
    q, a = disc(r, n, .45, .62), r.random(n) * TAU
    s.leaves(np.column_stack((q, r.uniform(0, .05, n))), np.stack([np.cos(a), np.sin(a), r.uniform(-.1, .2, n)], -1), r.normal(0, .3, (n, 3)) + (0, 0, 1), .072 * r.uniform(.7, 1.2, n), .040, ovate, [(.72, .62, .46), (.80, .68, .48), (.62, .52, .40), (.76, .72, .52)], 7, 1, .75, .25, .1)


def forest(s):
    """Ground of a wood: leaves, moss, twigs."""
    r = s.rng
    litter(s)
    n = 420
    q, a = disc(r, n, .40, .5), r.random(n) * TAU
    s.leaves(np.column_stack((q, np.full(n, .04))), np.stack([np.cos(a), np.sin(a), r.uniform(.4, 1.6, n)], -1), np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .3, (n, 3)), .060 * r.uniform(.6, 1.2, n), .010, blade, GRASS, 6, 1, .7, .2, .4)
    for i in range(12):
        p = disc(r, 1, .36)[0]
        b = r.random() * TAU
        s.stem(curve((*p, .05), (p[0] + math.cos(b) * .13, p[1] + math.sin(b) * .13, .07), (.01, .01, .01)), .005, .003)


def lilies(s):
    """Floating leaves and flowers of water lilies, seen from above."""
    r = s.rng
    placed = []
    for _ in range(900):
        size = r.uniform(.055, .115)
        p = disc(r, 1, .49 - size, .6)[0]
        if all(math.dist(p, q) > (size + k) * .86 for q, k in placed):
            placed.append((p, size))
    for i, (p, k) in enumerate(placed):
        n, cut = 26, r.random() * TAU
        a = cut + np.linspace(.13, TAU - .13, n)
        rim = np.stack([p[0] + np.cos(a) * k, p[1] + np.sin(a) * k, np.full(n, .02 + .006 * (i % 3)) + .004 * np.sin(a * 3)], -1)
        points = np.vstack([[(*p, .012 + .006 * (i % 3))], rim * (.55, .55, 1) + (p[0] * .45, p[1] * .45, 0), rim])
        shade = np.concatenate([[1.2], np.where(np.arange(n) % 3 == 0, 1.12, .98), np.full(n, .90)])
        f = [(0, 1 + j, 2 + j) for j in range(n - 1)] + [t for j in range(n - 1) for t in ((1 + j, 1 + n + j, 2 + n + j), (1 + j, 2 + n + j, 2 + j))]
        s.add(points, f, s.tones([(.62, .72, .48), (.70, .78, .52), (.74, .70, .50)], 1, .08)[0] * shade[:, None], 1, .3, 0)
    for p, k in placed[:5]:
        for ring, (m, l, c) in enumerate(((10, .055, .35), (8, .044, .8), (6, .03, 1.5))):
            s.flowers([(*p, .05 + .01 * ring)], l, m, [(.90, .74, .80), (.94, .88, .90)], (.86, .62, .10), [(0, 0, 1.0)], .75, c)


def daisies(s):
    r = s.rng
    n = 420
    q, a = disc(r, n, .44, .55), r.random(n) * TAU
    s.leaves(np.column_stack((q, np.zeros(n))), np.stack([np.cos(a), np.sin(a), r.uniform(.3, 1.4, n)], -1), np.tile((0, 0, 1.0), (n, 1)) + r.normal(0, .3, (n, 3)), .070 * r.uniform(.6, 1.2, n), .012, blade, GRASS, 6, 1, .7, .2, .4)
    q = disc(r, 54, .42, .6)
    s.flowers(np.column_stack((q, np.full(54, .09))), .024 * r.uniform(.8, 1.2, 54), 11, [(.90, .90, .86), (.94, .94, .90)], (.82, .58, .06), slim=.75)


def cones(s):
    """Pine twig with cones."""
    pine(s, 7, .15)
    r = s.rng
    for x, y in ((.36, .42), (.62, .36), (.50, .60), (.70, .60), (.28, .62)):
        for ring in range(9):
            t = ring / 8
            m = 9
            a = np.arange(m) / m * TAU + ring * .5
            rad = .036 * math.sin(math.pi * (t * .8 + .14))
            o = np.stack([x + np.cos(a) * rad * .5, np.full(m, y - .06 + .11 * t), .14 + np.sin(a) * rad * .5], -1)
            s.leaves(o, np.stack([np.cos(a), np.full(m, .5), np.sin(a)], -1), np.tile((0, 1.0, .5), (m, 1)), rad * .9 + .004, .024, ovate, [(.34, .22, .13), (.44, .30, .18)], 4, 0, .8)


PICTURES = {
    "oak_a": oak, "oak_b": oak, "beech_a": beech, "beech_b": beech, "maple_a": maple, "maple_b": maple, "birch_a": birch, "birch_b": birch, "olive_a": olive, "olive_b": olive, "pine_a": pine, "pine_b": pine, "fir_a": fir, "fir_b": fir,
    "cypress_a": cypress, "cypress_b": cypress, "cedar_a": cedar, "cedar_b": cedar, "acacia_a": acacia, "acacia_b": acacia, "bamboo_a": bamboo, "bamboo_b": bamboo, "twigs_a": twigs, "twigs_b": twigs, "date": date, "palm": palm, "fern": fern, "banana": banana,
    "fan": fan, "jungle_a": jungle_a, "jungle_b": jungle_b, "blossom": blossom, "berries": with_berries([(.62, .04, .04), (.72, .08, .05), (.50, .03, .05)], .024, 5, (.12, .03, .02), cluster=.036), "berries_dark": with_berries([(.08, .08, .22), (.14, .10, .30), (.10, .05, .16)], .023, 6, (.20, .20, .34), .092, cluster=.036), "grapes": grapes, "apples": apples,
    "grass": grass, "grass_tall": grass_tall, "grass_dry": grass_dry, "grass_wispy": grass_wispy, "grass_bloom": grass_bloom, "poppies": poppies, "lavender": lavender, "reeds": reeds, "cattails": cattails, "papyrus": papyrus, "wheat": wheat, "rice": rice, "thistle": thistle, "aloe": aloe, "scrub": scrub, "ivy": ivy,
    "litter": litter, "floor": forest, "lilies": lilies, "daisies": daisies, "figs": figs, "dates": dates, "cones": cones, "heather": heather,
}
assert set(PICTURES) == set(CELLS)


# Photographs -----------------------------------------------------------------------------------------------------------------------

def prepare(wide, high):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            preferences.compute_device_type = backend
            preferences.get_devices()
            for device in preferences.devices:
                device.use = device.type == backend
            if any(d.use for d in preferences.devices):
                scene.cycles.device = "GPU"
                break
        except TypeError:
            continue
    scene.render.resolution_x, scene.render.resolution_y = wide * CELL, high * CELL
    scene.render.film_transparent = True
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type, camera.data.ortho_scale = "ORTHO", float(max(wide, high))
    camera.location = (wide / 2, high / 2, 5)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    return scene


def fit(name, parts):
    """Nothing may be cut off at the edge of the picture: what is too wide or too high gets smaller around its root."""
    points = np.concatenate([p[0] for p in parts.parts])
    middle, root = parts.wide / 2, parts.high if name in ("ivy", "dates", "figs") else 0.0
    if name in ("date", "palm", "fern", "banana"):
        return
    side = np.abs(points[:, 0] - middle)
    tall = np.abs(points[:, 1] - root)
    k = min(1.0, (middle - .008) / np.quantile(side, .9995), (parts.high - .008) / np.quantile(tall, .9995))
    if k < .999:
        for p in parts.parts:
            p[0][:] = (p[0] - (middle, root, 0)) * k + (middle, root, 0)
        print(f"FIT {name} {k:.2f}", flush=True)


def build(parts):
    import bpy
    offset, points, faces = 0, [], []
    for p, f, *_ in parts.parts:
        points.append(p), faces.append(f + offset)
        offset += len(p)
    points, faces = np.concatenate(points), np.concatenate(faces)
    mesh = bpy.data.meshes.new("plant")
    mesh.vertices.add(len(points)), mesh.vertices.foreach_set("co", points.ravel())
    mesh.loops.add(faces.size), mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces)), mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    mesh.attributes.new("tone", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.clip(np.concatenate([p[2] for p in parts.parts]), 0, 1).ravel())
    mesh.attributes.new("look", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate([p[3] for p in parts.parts]).ravel())
    return mesh


def material():
    import bpy
    m = bpy.data.materials.new("plant")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    new, link = t.nodes.new, t.links.new
    out, emit, white = new("ShaderNodeOutputMaterial"), new("ShaderNodeEmission"), new("ShaderNodeBsdfDiffuse")
    white.inputs[0].default_value = (1, 1, 1, 1)
    tone, look, geometry = new("ShaderNodeAttribute"), new("ShaderNodeAttribute"), new("ShaderNodeNewGeometry")
    tone.attribute_name, look.attribute_name = "tone", "look"
    # Leaves are seen from both sides: Cycles already turns the normal towards the camera.
    half = new("ShaderNodeVectorMath")
    half.operation = "MULTIPLY_ADD"
    half.inputs[1].default_value, half.inputs[2].default_value = (.5, .5, .5), (.5, .5, .5)
    link(geometry.outputs["Normal"], half.inputs[0])
    passes = {"tone": tone.outputs["Vector"], "normal": half.outputs[0], "look": look.outputs["Vector"]}
    def show(name):
        link(white.outputs[0] if name == "light" else emit.outputs[0], out.inputs[0])
        if name != "light":
            link(passes[name], emit.inputs[0])
    return m, show


def photograph(scene, path, wide, high):
    import bpy
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    pixels = np.empty(wide * high * CELL * CELL * 4, F)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    os.remove(path)
    a = pixels.reshape(high * CELL, wide * CELL, 4)[::-1].copy()
    a[..., :3] /= np.maximum(a[..., 3:], 1e-4)       # the render is multiplied with its alpha
    return a


def bleed(a, alpha, rounds=9):
    """Colours go on beyond the edge of the leaves, so that no dark rim shows up in smaller pictures."""
    w = alpha.copy()
    total, weight = a * w[..., None], w
    for i in range(rounds):
        k = 2 ** i
        shift = lambda v: sum(np.roll(np.roll(v, y, 0), x, 1) for x, y in ((k, 0), (-k, 0), (0, k), (0, -k), (0, 0)))
        t2, w2 = shift(total), shift(weight)
        fill = np.minimum(w2, 1)[..., None] * t2 / np.maximum(w2, 1e-5)[..., None]
        need = np.clip(1 - weight, 0, 1)
        total, weight = total + fill * need[..., None], weight + np.minimum(w2, 1) * need
    return total / np.maximum(weight, 1e-4)[..., None]


def main():
    import bpy
    work, target, *wanted = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(work, exist_ok=True)
    for i, name in enumerate(CELLS):
        if wanted and name not in wanted or wanted == ["join"]:
            continue
        began = time.time()
        _, _, wide, high = CELLS[name]
        scene, parts = prepare(wide, high), Scene(400 + i, wide, high)
        PICTURES[name](parts)
        fit(name, parts)
        mesh = build(parts)
        paint, show = material()
        mesh.materials.append(paint)
        scene.collection.objects.link(bpy.data.objects.new("plant", mesh))
        made = {}
        for p in ("tone", "normal", "look", "light"):
            show(p)
            scene.cycles.samples = 64 if p in ("light", "tone") else 24
            made[p] = photograph(scene, os.path.join(work, f"{name}_{p}.exr"), wide, high)
        alpha = made["tone"][..., 3]
        light = np.clip(made["light"][..., :3].mean(-1), 0, 1)
        colour = np.clip(made["tone"][..., :3], 0, 1) ** (1 / 1.0)
        rough, share = made["look"][..., 0], np.clip(made["look"][..., 1], 0, 1)
        # Everything tinted is equally bright, so that a tint means the same everywhere.
        weight = alpha * share
        colour = np.where(share[..., None] > .02, colour, np.clip(colour, 0, 1) ** (1 / 2.2))
        colour = colour * (.50 + .50 * light ** .8)[..., None]
        if weight.sum() > 50:
            mean = float((colour.mean(-1) * weight).sum() / weight.sum())
            colour = colour * (1 + share[..., None] * (.66 / mean - 1))
        normal = made["normal"][..., :3] * 2 - 1
        normal[..., 2] = np.maximum(np.abs(normal[..., 2]), .25)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        data = np.dstack([np.clip(colour, 0, 1), normal[..., :2] * .5 + .5, np.clip(rough, .05, 1), share])
        data = bleed(data, np.clip(alpha, 0, 1))
        np.savez(os.path.join(work, "leaf_" + name + ".npz"), colour=(np.dstack([data[..., :3], alpha]) * 255 + .5).clip(0, 255).astype(np.uint8), detail=(data[..., 3:] * 255 + .5).clip(0, 255).astype(np.uint8))
        print(f"LEAF {name} {len(mesh.polygons)} triangles, covers {float((alpha > .5).mean()):.2f}, {time.time() - began:.1f}s {scene.cycles.device}", flush=True)
    sys.path.insert(0, os.path.join(HERE, "..", "modelkit"))
    from hellenic_sheet import write_png
    for kind in ("colour", "detail"):
        sheet = np.zeros((GRID * CELL, GRID * CELL, 4), np.uint8)
        for name, (x, y, w, h) in CELLS.items():
            path = os.path.join(work, "leaf_" + name + ".npz")
            if os.path.exists(path):
                sheet[y * CELL:(y + h) * CELL, x * CELL:(x + w) * CELL] = np.load(path)[kind]
        write_png(os.path.join(target, f"plants_{kind}.png"), sheet.astype(F) / 255)
        if kind == "colour":
            a = sheet[::2, ::2].astype(F) / 255
            write_png(os.path.join(work, "plants_overview.png"), a[..., :3] * a[..., 3:] + (.30, .27, .22) * (1 - a[..., 3:]))
    print("SHEET plants", flush=True)


if __name__ == "__main__":
    main()
