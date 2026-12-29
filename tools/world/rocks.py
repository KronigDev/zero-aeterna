"""Boulders, cliffs, quarries and veins of ore for every climate, with the plants that grow between them."""
import math

import numpy as np

import trees
from kit import LAYERS, UNITS
from plant import SWAYS, TAU, UP, Plant, unit
from works import look, work

# Shapes -----------------------------------------------------------------------------------------------------------------------------

BALLS = {}


def ball(level):
    """A sphere of equal triangles: 20 · 4^level of them."""
    if level not in BALLS:
        if level == 0:
            g = (1 + 5 ** .5) / 2
            p = unit(np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float))
            f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
        else:
            p, f = ball(level - 1)
            e = np.sort(np.concatenate((f[:, (0, 1)], f[:, (1, 2)], f[:, (2, 0)])), axis=1)
            pairs, back = np.unique(e, axis=0, return_inverse=True)
            a, b, c = np.split(back.ravel() + len(p), 3)
            p = np.vstack((p, unit(p[pairs[:, 0]] + p[pairs[:, 1]])))
            f = np.concatenate([np.column_stack(t) for t in ((f[:, 0], a, c), (f[:, 1], b, a), (f[:, 2], c, b), (a, b, c))])
        BALLS[level] = p, f
    return BALLS[level]


def lattice(i, seed):
    """A fixed random number for every corner of a grid."""
    h = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647 + seed * 144665) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def noise(p, seed=0):
    """Smooth noise in space, from -1 to 1."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    t = p - i
    t = t * t * (3 - 2 * t)
    out = 0
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1):
                w = (t[..., 0] if x else 1 - t[..., 0]) * (t[..., 1] if y else 1 - t[..., 1]) * (t[..., 2] if z else 1 - t[..., 2])
                out = out + w * lattice(i + (x, y, z), seed)
    return out * 2 - 1


def layered(p, seed, octaves=3):
    return sum(noise(p * 2.03 ** k, seed + k * 17) * .5 ** k for k in range(octaves))


# Kinds of stone ------------------------------------------------------------------------------------------------------------------------

class Skin:
    def __init__(self, layer, tints, top=None, cover=.0, snow=0.0, ore=None, plants=None, sharp=9.0, foot=None):
        self.layer, self.tints, self.top, self.cover, self.snow, self.ore, self.plants, self.sharp = layer, tints, top, cover, snow, ore, plants, sharp
        self.foot = foot or tuple(c * .72 for c in tints[0])

    def but(self, **changes):
        s = Skin.__new__(Skin)
        s.__dict__.update(self.__dict__, **changes)
        return s


MOSS, SAND, LICHEN = (.40, .45, .26), (.80, .68, .47), (.62, .62, .46)
GREENERY = ((["grass", "grass_tall"], trees.FRESH), 1.5, .75)
FERNS = ((["fern", "grass"], trees.BEECH), 1.7, .5)
DRY_ = ((["grass_dry", "grass_wispy"], trees.GOLD), 1.5, .6)
OLIVE_ = ((["scrub", "grass_dry", "olive_a"], trees.SCRUB), 1.5, .65)
LUSH_ = ((["jungle_a", "grass_tall", "jungle_b"], trees.TROPIC), 2.0, .8)
GOLDEN, COPPER, IRON, SILVER = (.98, .74, .32), (.88, .60, .38), (.86, .46, .30), (.92, .86, .70)
SKINS = {
    "temperate": Skin("rock", [(.56, .55, .52), (.62, .60, .56), (.50, .50, .49)], MOSS, .60, ore=COPPER, plants=GREENERY),
    "granite": Skin("rock", [(.60, .58, .56), (.66, .63, .60), (.54, .53, .52)], LICHEN, .35, ore=COPPER, plants=GREENERY),
    "alpine": Skin("rock_sharp", [(.58, .585, .60), (.65, .655, .665), (.51, .515, .535)], (.52, .55, .40), .25, ore=SILVER, plants=((["heather", "grass"], trees.FIELD), 1.2, .5), sharp=16),
    "polar": Skin("rock_sharp", [(.53, .555, .59), (.60, .625, .655), (.47, .49, .53)], snow=1.0, ore=SILVER, sharp=15),
    "aegean": Skin("rock_lime", [(.78, .74, .66), (.84, .80, .72), (.72, .68, .60)], LICHEN, .25, ore=COPPER, plants=OLIVE_, sharp=11),
    "medit": Skin("rock_lime", [(.74, .69, .60), (.80, .75, .65), (.68, .63, .54)], (.64, .60, .40), .30, ore=GOLDEN, plants=OLIVE_, sharp=10),
    "greek": Skin("rock_lime", [(.70, .69, .66), (.77, .75, .72), (.63, .62, .60)], LICHEN, .25, ore=GOLDEN, plants=OLIVE_, sharp=12),
    "marble": Skin("rock_lime", [(.90, .89, .86), (.95, .94, .91), (.84, .83, .81)], ore=GOLDEN, sharp=14),
    "desert": Skin("rock_layer", [(.80, .66, .47), (.86, .72, .53), (.73, .59, .41)], SAND, .45, ore=GOLDEN, plants=DRY_, sharp=8),
    "badlands": Skin("rock_layer", [(.63, .48, .40), (.69, .54, .45), (.55, .42, .35)], (.78, .56, .40), .35, ore=GOLDEN, plants=DRY_, sharp=9),
    "sahara": Skin("rock_layer", [(.80, .57, .37), (.86, .64, .43), (.72, .50, .32)], SAND, .5, ore=GOLDEN, plants=DRY_, sharp=8),
    "nubia": Skin("rock", [(.58, .42, .35), (.64, .48, .40), (.50, .36, .30)], (.76, .56, .40), .4, ore=GOLDEN, plants=DRY_, sharp=8),
    "savanna": Skin("rock_layer", [(.66, .53, .42), (.72, .59, .47), (.58, .46, .37)], (.70, .58, .36), .4, ore=COPPER, plants=DRY_, sharp=8),
    "savanna_red": Skin("rock_layer", [(.61, .44, .37), (.67, .50, .42), (.53, .38, .32)], (.70, .50, .34), .3, ore=COPPER, plants=DRY_, sharp=8),
    "india": Skin("rock", [(.64, .47, .38), (.71, .54, .44), (.56, .41, .33)], MOSS, .3, ore=GOLDEN, plants=((["grass_tall", "scrub"], trees.FIELD), 1.5, .6), sharp=8),
    "tropic": Skin("rock", [(.45, .45, .42), (.52, .51, .47), (.39, .39, .37)], (.33, .42, .22), .75, ore=GOLDEN, plants=LUSH_, sharp=7),
    "highland": Skin("rock_sharp", [(.50, .49, .47), (.57, .55, .52), (.44, .43, .42)], LICHEN, .4, plants=((["heather", "grass"], trees.FIELD), 1.2, .6), sharp=11),
    "shore": Skin("rock", [(.50, .48, .44), (.57, .54, .49), (.42, .41, .38)], (.36, .42, .22), .3, sharp=7),
    "snow": Skin("snow", [(.93, .95, .98)], snow=1.0, sharp=4),
}
SKINS["sand"] = SKINS["desert"].but(tints=[(.86, .76, .58), (.90, .80, .63)])
SKINS["brown"] = SKINS["savanna"].but(tints=[(.52, .40, .30), (.59, .46, .35)])


class Rocks(Plant):
    traced = True                                    # its light is measured like that of buildings

    def mesh(self, p, f, skin, seed, dark=1.0, layer=None, tint=None, crease=38, snow=None, shift=0.0):
        """Stone surface: normals with edges where it is sharp, pictures from three sides, moss or sand or snow on top."""
        a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
        n = np.cross(b - a, c - a)
        area = np.linalg.norm(n, axis=1)
        f, n = f[area > 1e-6], n[area > 1e-6]
        way = unit(n)
        corner = f.ravel()                           # normal of a corner: of all faces around it that turn away only a little
        order = np.argsort(corner, kind="stable")
        starts = np.searchsorted(corner[order], np.arange(len(p) + 1))
        normals = np.zeros((len(corner), 3))
        face = np.arange(len(corner)) // 3
        most = int(np.diff(starts).max())
        first, count = starts[corner], np.diff(starts)[corner]
        least = math.cos(math.radians(crease))
        for k in range(most):
            has = k < count
            other = order[np.minimum(first + k, len(order) - 1)] // 3
            near = has & ((way[other] * way[face]).sum(1) > least)
            normals += n[other] * near[:, None]
        normals = unit(normals)
        q = p[corner]
        axis = np.repeat(np.argmax(np.abs(way) * (1, 1, 1.15 if skin.layer != "rock_layer" else .75), axis=1), 3)
        k = shift + seed * .137 % 1
        u = np.where(axis == 0, q[:, 1], q[:, 0]) / UNITS + k
        v = np.where(axis == 2, q[:, 1], -q[:, 2]) / UNITS + k * 1.7
        layer = layer or skin.layer
        # Colour: every stone its own, a little darker at the foot, covered where it is flat.
        tones = np.array(skin.tints)
        r = np.random.default_rng(seed)
        base = tones[r.integers(len(tones))] * r.uniform(.93, 1.07) if tint is None else np.array(tint)
        colour = np.tile(base, (len(q), 1)) * (1 + .10 * noise(q * .8, seed + 5))[:, None]
        if tint is None:
            low = np.clip(1 - (q[:, 2] + .2) / 1.4, 0, 1)[:, None] * .55
            colour = colour * (1 - low) + np.array(skin.foot) * low
            if skin.cover:
                w = np.clip((normals[:, 2] - .50) * 2.6 + noise(q * .55, seed + 9) * .75 - (1 - skin.cover), 0, 1)[:, None] * .85
                colour = colour * (1 - w) + np.array(skin.top) * w
        whole = np.column_stack((q.round(4), normals.round(3), u.round(5), v.round(5)))
        _, keep, index = np.unique(whole, axis=0, return_index=True, return_inverse=True)
        uv = np.column_stack((u, v, np.full(len(u), LAYERS.index(layer))))
        self.block(q[keep], normals[keep], uv[keep], index.ravel().reshape(-1, 3), np.clip(colour[keep], 0, 1), dark, bend=0, snow=skin.snow if snow is None else snow)

    def stone(self, centre, size, skin, seed, fine=0, cuts=11, turn=None, lean=0.0, sink=.18, rough=.055, square=0.0, strata=0.0, **more):
        """A boulder: a ball cut flat from some sides and roughened. `size` is its half extent, `fine` how much less important it is."""
        level = max(0, self.pick(3, 2, 1) - fine)
        if skin.layer == "rock_layer" and max(size) < 1.6:       # layers on a small stone look like the grain of a nut
            more.setdefault("layer", "rock")
            strata = 0.0
        r = np.random.default_rng(seed)
        d, f = ball(level)
        k = skin.sharp
        size = np.asarray(size, float)
        n = unit(r.normal(size=(cuts, 3)))
        h = r.uniform(.70, .98, cuts)
        if square:                                   # like a block: six sides, hardly tilted
            n = unit(np.vstack((np.vstack((np.eye(3), -np.eye(3))) + r.normal(0, .07 / square, (6, 3)), n[:max(2, cuts // 4)])))
            h = np.concatenate((r.uniform(.60, .68, 6), r.uniform(.82, .96, len(n) - 6)))
        bump = (np.maximum(d @ n.T, 0) / h) ** k
        far = (bump.sum(1) + (1 / 1.08) ** k) ** (-1 / k)
        p = d * far[:, None]
        if rough:
            p = p * (1 + rough * layered(d * 2.3 + seed % 97, seed, 3 if level > 1 else 2))[:, None]
        p = p / np.abs(p).max(0) * size
        if strata:                                   # hard and soft layers weather differently
            s = np.sin(p[:, 2] * 2.4 / max(size[2] * .28, .3) + seed) + .6 * np.sin(p[:, 2] * 5.1 / max(size[2] * .28, .3) + seed * 2)
            p[:, :2] *= (1 + strata * s * .10)[:, None]
        a = r.uniform(0, TAU) if turn is None else turn
        tilt, b = lean, r.uniform(0, TAU)
        c, s = math.cos(a), math.sin(a)
        p = p @ np.array(((c, s, 0), (-s, c, 0), (0, 0, 1)))
        if tilt:
            u = np.array((math.cos(b), math.sin(b), 0))
            c, s = math.cos(tilt), math.sin(tilt)
            p = p * c + np.cross(np.broadcast_to(u, p.shape), p) * s + u * (p @ u)[:, None] * (1 - c)
        z = -p[:, 2].min() * (1 - 2 * sink)
        self.mesh(p + np.asarray(centre, float) * (1, 1, 1) + (0, 0, z), f, skin, seed, **more)
        return p

    def pillar(self, x, y, rx, ry, high, skin, seed, furrows=.16, count=7, strata=.05, taper=.25, foot=.25, flat=.12, fine=0, lean=(0, 0), low=-1.5, **more):
        """A tall rock with furrows washed out from top to bottom."""
        sides, rings = ((44, 18), (22, 9), (9, 4))[min(2, self.detail + fine)]
        r = np.random.default_rng(seed)
        a = np.arange(sides) / sides * TAU
        t = np.linspace(0, 1, rings)
        z = low + (high - low) * t
        p = []
        for i in range(rings):
            q = np.column_stack((np.cos(a) * 1.7, np.sin(a) * 1.7, np.full(sides, z[i] * .06)))
            k = 1 - taper * t[i] + foot * max(0, 1 - t[i] * 3.2) ** 2
            k = k * (1 + furrows * (np.abs(np.sin(a * count * .5 + seed + 1.6 * noise(q + 7, seed))) - .6) * (.6 + .4 * t[i]) + .16 * noise(q * .8, seed + 3) + .07 * noise(q * (3, 3, 9), seed + 4))
            k = k * (1 + strata * (math.sin(z[i] * 1.9 + seed) + .7 * math.sin(z[i] * 4.3 + seed * 3)))
            round_ = 1 - max(0, (t[i] - (1 - flat)) / flat) ** 3 * .30
            p.append(np.column_stack((x + np.cos(a) * rx * k * round_ + lean[0] * t[i], y + np.sin(a) * ry * k * round_ + lean[1] * t[i], z[i] + .05 * high * noise(q * 1.3, seed + 6) * t[i])))
        p.append(np.array([(x + lean[0], y + lean[1], high * 1.015)]))
        p = np.vstack(p)
        i = (np.arange(rings - 1)[:, None] * sides + np.arange(sides)).ravel()
        j = (np.arange(rings - 1)[:, None] * sides + (np.arange(sides) + 1) % sides).ravel()
        top = (rings - 1) * sides
        f = np.vstack((np.column_stack((i, j, j + sides)), np.column_stack((i, j + sides, i + sides)), np.column_stack((top + np.arange(sides), top + (np.arange(sides) + 1) % sides, np.full(sides, len(p) - 1)))))
        self.mesh(p, f, skin, seed, **more)

    def green(self, skin, reach, count, inner=.55, high=1.0, y=1.0):
        """What grows at the foot of the rocks."""
        if not skin.plants or self.detail == 2:
            return
        (cells, tints), tall, share = skin.plants
        n = max(1, round(count * share * self.pick(1, .5, 0)))
        a = self.rng.random(n) * TAU
        d = reach * np.sqrt(self.rng.uniform(inner, 1.0, n))
        out = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
        b = self.rng.random(n) * math.pi
        face = np.column_stack((np.cos(b), np.sin(b), np.zeros(n)))
        keep, self.high, self.stiff = (self.high, self.stiff), tall * 1.4, 1.4
        for q in range(self.pick(2, 1, 0)):
            f = face if q == 0 else np.cross(face, UP)
            h = tall * high * self.rng.uniform(.7, 1.2, n)
            self.cards(out * d[:, None] * (1, y, 1) - UP * .06, UP + out * .15, f, h, h * 1.2, self.names(cells, n), self.shades(tints, n), (.5, 1), UP + f * .1, 1.0)
        self.high, self.stiff = keep


# What lies on the map ---------------------------------------------------------------------------------------------------------------------

def seeds(s):
    """Stones look the same in every level of detail, so they get their own numbers."""
    r = np.random.default_rng(int(s.rng.integers(1 << 30)))
    while True:
        yield int(r.integers(1 << 20))


def spread_out(r, n, rx, ry, first=0.0):
    a = np.arange(n) * 2.399963 + r.uniform(0, TAU)
    d = np.sqrt((np.arange(n) + first) / max(n - 1 + first, 1))
    return np.column_stack((np.cos(a) * d * rx, np.sin(a) * d * ry))


def nuggets(s, skin, reach, n, seed, y=1.0, high=0.0):
    """Lumps of pure metal that glitter between the stones."""
    r = np.random.default_rng(seed)
    n = s.pick(n, n // 2, n // 4)
    for i, (px, py) in enumerate(spread_out(r, n, reach, reach * y, .6)):
        k = r.uniform(.28, .55) * s.pick(1, 1.2, 1.6)
        s.stone((px, py, high), (k, k * .8, k * .7), skin, seed + i * 7, fine=2, cuts=7, layer="bronze", tint=skin.ore, sink=.2, snow=0)


def heap(s, rx, ry, high, skin, ore=False, big=3, middle=6, small=10, square=0.0, flat=.72, strata=None, main=.60, plants=14, tall=1.0, low=.30):
    """A mine: big boulders in the middle, smaller ones around them."""
    skin = SKINS[skin] if isinstance(skin, str) else skin
    more = seeds(s)
    seed = next(more)
    r = np.random.default_rng(seed)
    strata = strata if strata is not None else (.5 if skin.layer == "rock_layer" else 0)
    kind = dict(square=square, strata=strata)
    paint = lambda k: dict(layer="ore", tint=skin.ore) if ore and k else {}
    spots = spread_out(r, big, rx * (1 - main) * 1.15, ry * (1 - main) * 1.15, .15)
    for i, (x, y) in enumerate(spots):
        k = main * r.uniform(.86, 1.06) * (1 - .16 * i / max(big, 1))
        h = high * (1.0 if i == 0 else r.uniform(.52, .84) * tall)
        s.stone((x, y, 0), (rx * k, ry * k, h * .5 / (1 - .16)), skin, next(more), 0 if i < 3 else 1, 11, r.uniform(-.35, .35) if square else None, r.uniform(0, .16), .12, **kind, **paint(True))
    spots = spread_out(r, middle, rx * .80, ry * .80, middle * .9)
    for i, (x, y) in enumerate(spots):
        k = min(rx, ry) * r.uniform(.20, .34)
        s.stone((x, y, 0), (k * r.uniform(.9, 1.3), k, k * flat * r.uniform(.8, 1.25)), skin, next(more), 1, 9, lean=r.uniform(0, .4), **kind, **paint(i % 2 == 0))
    if s.detail < 2:
        for i, (x, y) in enumerate(spread_out(r, small, rx * .95, ry * .95, small * 1.6)):
            k = min(rx, ry) * r.uniform(.07, .14)
            s.stone((x, y, 0), (k * r.uniform(.9, 1.4), k, k * .8), skin, next(more), 2, 8, lean=r.uniform(0, .5), sink=.28, **kind)
    if ore:
        nuggets(s, skin, rx * .84, 12, next(more), ry / rx)
    s.green(skin, rx * 1.0, plants, .55, y=ry / rx)


def slabs(s, rx, ry, high, skin, ore=False, n=6, plants=12):
    """Plates of stone that lean on each other."""
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    way = r.uniform(0, TAU)
    for i, (x, y) in enumerate(spread_out(r, n, rx * .46, ry * .46, .1)):
        k = (.62 if i < 3 else .40) * r.uniform(.9, 1.1)
        h = high * (1 if i == 0 else r.uniform(.45, .85))
        s.stone((x, y, 0), (rx * k * .78, ry * k * .40, h * .56), skin, next(more), 0 if i < 3 else 1, 10, way + r.uniform(-.3, .3), r.uniform(.10, .30), .12, square=1.0, strata=.4, **(dict(layer="ore", tint=skin.ore) if ore else {}))
    for i, (x, y) in enumerate(spread_out(r, 9, rx * .88, ry * .88, 10)):
        k = min(rx, ry) * r.uniform(.09, .20)
        s.stone((x, y, 0), (k * 1.5, k, k * .6), skin, next(more), 2 if k < min(rx, ry) * .15 else 1, 8, lean=r.uniform(0, .3), sink=.25)
    if ore:
        nuggets(s, skin, rx * .80, 11, next(more), ry / rx)
    s.green(skin, rx, plants, .55, y=ry / rx)


def quarry(s, rx, ry, high, skin, plants=14):
    """A wall of rock with steps where blocks were broken out, and blocks that lie ready."""
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    for i, (x, y, kx, ky, h) in enumerate(((0, .34, .92, .46, 1.0), (-.44, -.06, .46, .46, .72), (.50, .02, .42, .44, .50), (.06, -.10, .44, .34, .34), (-.10, .52, .60, .36, .84))):
        s.stone((x * rx, y * ry, 0), (kx * rx * .92, ky * ry * .95, high * h * .56), skin, next(more), 0, 12, r.uniform(-.10, .10), 0, .10, .05, .8 if i else .6, .35)
    for i, (x, y) in enumerate(((-.12, -.56), (.24, -.62), (.06, -.60), (.58, -.50), (-.58, -.62), (-.40, -.52))):
        k = r.uniform(.85, 1.25)
        z = .95 if i == 2 else 0
        s.stone((x * rx, y * ry, z), (1.25 * k, .80 * k, .62 * k), skin, next(more), 1, 6, r.uniform(-.5, .5), 0, .03, .02, 2.2, 0, crease=30)
    for i in range(s.pick(16, 8, 0)):
        x, y = r.uniform(-.85, .85) * rx, r.uniform(-.9, -.2) * ry
        k = r.uniform(.18, .45)
        s.stone((x, y, 0), (k * 1.3, k, k * .7), skin, next(more), 2, 7, sink=.25)
    s.green(skin, rx * 1.02, plants, .62, y=ry / rx)


def cut(s, r_, skin, seed=0):
    """Stone that is being cut: a low bench with chisel marks, blocks, chips and wedges."""
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more) + seed)
    turn = r.uniform(-.3, .3)
    kinds = (((-.10, .34, 1.9, 1.2, 1.7), (.50, -.10, 1.1, 1.3, 1.05), (-.55, -.25, .95, 1.0, .75), (.05, -.45, 1.0, .75, .55)), ((0, .1, 1.7, 1.6, 1.35), (.58, .35, .95, .9, .85), (-.52, -.42, 1.0, .8, 1.0)), ((.15, .25, 1.5, 1.6, 2.0), (-.50, .1, 1.1, 1.4, 1.1), (.20, -.52, 1.4, .8, .7)), ((-.2, 0, 1.4, 2.0, 1.3), (.5, .2, 1.1, 1.3, .8), (.42, -.5, .9, .8, 1.15)))[seed % 4]
    for i, (x, y, kx, ky, h) in enumerate(kinds):
        s.stone((x * r_, y * r_, 0), (kx, ky, h), skin, next(more), 0 if i < 2 else 1, 6, turn + r.uniform(-.08, .08), 0, .10, .025, 2.2, 0, crease=30)
    for i in range(4):
        a = r.uniform(0, TAU)
        s.stone((math.cos(a) * r_ * .78, math.sin(a) * r_ * .78, 0), (.75, .48, .40), skin, next(more), 1, 6, r.uniform(0, TAU), 0, .05, .02, 2.4, 0, crease=30)
    for i in range(s.pick(16, 7, 0)):
        a, d = r.uniform(0, TAU), r_ * math.sqrt(r.uniform(.2, 1))
        k = r.uniform(.12, .30)
        s.stone((math.cos(a) * d, math.sin(a) * d, 0), (k * 1.4, k, k * .6), skin, next(more), 2, 7, sink=.2)
    s.green(skin, r_ * 1.05, 7, .7)


def single(s, x, y, z, skin, fine=1, square=0.0, plants=0):
    """One stone of the size x · y · z with perhaps a smaller neighbour."""
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    s.stone((0, 0, 0), (x * .5, y * .5, z * .58), skin, next(more), fine, 10, r.uniform(-.3, .3), r.uniform(0, .15), .14, square=square, strata=.4 if skin.layer == "rock_layer" else 0)
    if x > 2 and s.detail < 2:
        for i in range(3):
            a, k = r.uniform(0, TAU), min(x, y) * r.uniform(.10, .18)
            s.stone((math.cos(a) * x * .56, math.sin(a) * y * .56, 0), (k * 1.2, k, k * .8), skin, next(more), min(2, fine + 1), 8, sink=.25)
    if plants:
        s.green(skin, max(x, y) * .55, plants, .6)


def group(s, x, y, z, skin, n=3, small=5, plants=6):
    """Some boulders side by side."""
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    for i, (px, py) in enumerate(spread_out(r, n, x * .24, y * .24, .2)):
        k = r.uniform(.24, .32) if i else .36
        s.stone((px, py, 0), (x * k, y * k, z * (.58 if i == 0 else r.uniform(.28, .46))), skin, next(more), 0 if i == 0 and x > 4 else 1, 10, None, r.uniform(0, .25), .14, strata=.4 if skin.layer == "rock_layer" else 0)
    if s.detail < 2:
        for i, (px, py) in enumerate(spread_out(r, small, x * .46, y * .46, small * 1.5)):
            k = min(x, y) * r.uniform(.05, .11)
            s.stone((px, py, 0), (k * 1.3, k, k * .8), skin, next(more), 2, 8, sink=.25)
    s.green(skin, max(x, y) * .5, plants, .55)


def furrowed(s, rx, ry, high, skin, n=1, plants=6, **more_):
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    for i, (x, y) in enumerate(spread_out(r, n, rx * .42, ry * .42, .1)):
        k = 1 if n == 1 else (.68 if i == 0 else r.uniform(.40, .56))
        s.pillar(x, y, rx * k, ry * k, high * (1 if i == 0 else r.uniform(.45, .82)), skin, next(more), fine=0 if i < 2 else 1, lean=(r.uniform(-.4, .4), r.uniform(-.4, .4)), **more_)
    for i, (x, y) in enumerate(spread_out(r, 7, rx * 1.05, ry * 1.05, 9)):
        k = max(rx, ry) * r.uniform(.10, .20)
        s.stone((x, y, 0), (k * 1.2, k, k * .7), skin, next(more), 2, 8, sink=.22, strata=.4)
    s.green(skin, max(rx, ry) * 1.15, plants, .6)


def cliff(s, deep, long, high, skin, n=6, plants=10, **more_):
    """A wall of rock, long along y."""
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    for i in range(n):
        t = (i + .5) / n * 2 - 1
        k = 1 - .30 * abs(t) ** 2
        s.pillar(r.uniform(-.12, .12) * deep, t * long * .42, deep * .44 * r.uniform(.85, 1.1), long / n * .78, high * k * r.uniform(.86, 1.02), skin, next(more), fine=0, count=5, taper=.16, **more_)
    for i in range(9):
        k = deep * r.uniform(.07, .16)
        s.stone(((1 if i % 2 else -1) * deep * r.uniform(.44, .60), r.uniform(-.46, .46) * long, 0), (k, k * 1.3, k * .8), skin, next(more), 1, 8, sink=.2, strata=.4)
    s.green(skin, long * .48, plants, .3, y=1.0) if plants else None


def cubic(s, x, y, high, skin, n=3, weathered=True):
    """A pile of huge blocks as frost and sun leave them."""
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    z, k, turn = 0.0, 1.0, r.uniform(-.2, .2)
    for i in range(n):
        h = high / n * r.uniform(.92, 1.08)
        s.stone((r.uniform(-.10, .10) * x * (i > 0), r.uniform(-.10, .10) * y * (i > 0), z - .1), (x * .5 * k, y * .5 * k, h * .56), skin, next(more), 0, 10, turn + r.uniform(-.14, .14), 0, .03 if i else .08, .05 if weathered else .03, .7 if weathered else 1.6, .5)
        z += h * .97
        k *= r.uniform(.78, .95)
    for i, (px, py) in enumerate(spread_out(r, 6, x * .62, y * .62, 8)):
        q = min(x, y) * r.uniform(.09, .20)
        s.stone((px, py, 0), (q * 1.2, q, q * .9), skin, next(more), 1, 8, square=.8, sink=.15)
    s.green(skin, max(x, y) * .62, 6, .6)


def pebbles(s, reach, n, skin, size=(.10, .32)):
    skin = SKINS[skin]
    more = seeds(s)
    r = np.random.default_rng(next(more))
    for i, (x, y) in enumerate(spread_out(r, s.pick(n, n // 2, n // 4), reach, reach, .4)):
        k = r.uniform(*size) * s.pick(1, 1.2, 1.7)
        s.stone((x + r.normal(0, .3), y + r.normal(0, .3), 0), (k * 1.3, k, k * .7), skin, next(more), 2, 8, sink=.25)


# Registration --------------------------------------------------------------------------------------------------------------------------------

def rock(actor, *variants, **options):
    looks = []
    for i, (maker, arguments, more) in enumerate(variants):
        name = "rocks/" + actor.split("/")[-1] + ("_" + "abcdefghijkl"[i])
        work(name, *arguments, material="plants", cls=Rocks, rays=48, reach=5.0, **more)(maker)
        looks.append([name])
    options.setdefault("spread", .12)
    look(actor, *looks, free_turn=options.pop("free_turn", True), **options)


v = trees.v
GEO = "geology/"
ROUND, SQUARE = ((7.9, 8.1, 6.1), (8.1, 7.9, 4.8)), ((10.7, 6.5, 4.9), (10.7, 6.5, 4.7))
SMALL_ORE = ((4.3, 4.0, 4.0), (5.6, 4.3, 4.3), (6.6, 5.4, 2.9), (4.0, 6.2, 4.4), (5.2, 4.7, 4.1), (3.0, 6.4, 4.5), (6.5, 3.5, 4.6))
SMALL = ((2.8, 3.8, 2.5), (3.6, 3.4, 3.5), (3.4, 3.8, 2.6), (3.6, 4.2, 4.2), (3.5, 3.8, 3.8), (3.7, 3.5, 5.0))
SMALL_B = ((4.1, 3.9, 4.7), (3.6, 3.4, 3.5), (3.8, 3.7, 2.6), (2.9, 3.6, 2.5), (3.6, 3.3, 2.4), (3.5, 3.5, 2.9))


def small(q, skin, ore=False):
    return [v(heap, *a, skin, ore, big=2, middle=4, small=6, main=.66, plants=7) for a in q]


for name, skin in (("aegean", "aegean"), ("badlands", "badlands"), ("india", "india"), ("sahara", "sahara"), ("savanna", "savanna_red"), ("temperate", "temperate")):
    rock(GEO + f"metal_{name}_round", *[v(heap, *q, skin, True) for q in ROUND])
    rock(GEO + f"metal_{name}_square", *[v(heap, *q, skin, True, square=.8, big=4) for q in SQUARE])
    rock(GEO + f"metal_{name}_small", *small(SMALL_ORE, skin, True))
rock(GEO + "metalmine_polar_round_snow", *[v(heap, *q, "polar", True) for q in ROUND])
rock(GEO + "metalmine_polar_square_snow", *[v(heap, *q, "polar", True, square=.8, big=4) for q in SQUARE])
rock(GEO + "stonemine_polar_round_snow", *[v(heap, *q, "polar") for q in ROUND])
rock(GEO + "stonemine_polar_square_snow", *[v(heap, *q, "polar", square=.8, big=4) for q in SQUARE])
rock(GEO + "stonemine_alpine_round", *[v(heap, *q, "alpine") for q in ROUND])
for name, skin in (("alpine", "alpine"), ("desert_badlands", "badlands"), ("desert", "desert"), ("mediterranean", "medit"), ("savanna", "savanna"), ("temperate", "temperate"), ("tropic", "tropic")):
    rock(GEO + f"metalmine_{name}_slabs", v(slabs, 6.5, 8.1, 8.0, skin, True), v(slabs, 8.4, 6.6, 6.1, skin, True))
for name, skin, sizes in (("metalmine_alpine", "alpine", SMALL), ("metalmine_desert_small", "desert", SMALL_B), ("metalmine_granite_greek", "greek", SMALL), ("metalmine_mediterranean", "medit", SMALL_B), ("metalmine_granite_temperate", "temperate", SMALL), ("metalmine_tropic", "tropic", SMALL)):
    rock(GEO + name, *small(sizes, skin, True))
for name, skin, sizes in (("stonemine_aegean_small", "aegean", SMALL), ("stonemine_alpine_a", "alpine", SMALL), ("stonemine_desert_small", "desert", SMALL), ("stonemine_granite_greek", "greek", SMALL), ("stonemine_india_small", "india", SMALL), ("stonemine_mediterranean", "medit", SMALL_B), ("stonemine_savanna_small", "savanna", SMALL_B), ("stonemine_tropic", "tropic", SMALL),
                          ("stonemine_limestone", "aegean", SMALL[:3]), ("stonemine_marble_white", "marble", SMALL[:3]), ("stonemine_granite", "granite", ((3.3, 3.2, 4.0), (2.9, 3.6, 5.1), (4.9, 5.5, 3.8)))):
    rock(GEO + name, *small(sizes, skin))
for name, skin in (("aegean", "aegean"), ("desert", "desert"), ("india", "india"), ("nubia", "nubia"), ("sahara", "sahara"), ("savanna", "savanna"), ("temperate", "temperate")):
    rock(GEO + f"stone_{name}_quarried", *[v(cut, 3.8, skin, i) for i in range(4)])
for name, skin in (("aegean_large", "aegean"), ("desert_quarry", "desert"), ("india_large", "india"), ("medit_quarry", "medit"), ("temperate_quarry", "temperate"), ("tropic_quarry", "tropic"), ("desert_badlands_quarry", "badlands")):
    rock(GEO + "stonemine_" + name, v(quarry, 9.4, 9.8, 11.2, skin))
rock(GEO + "stonemine_temperate_quarry_01", v(quarry, 11.8, 6.8, 10.2, "temperate"))
rock(GEO + "stonemine_granite_large", v(heap, 6, 6.4, 11.7, "granite", big=3, main=.62, tall=.9))
for name, skin in (("stonemine_desert_badlands_large", "badlands"), ("stonemine_savanna_formations", "savanna_red")):
    rock(GEO + name, v(furrowed, 8.0, 7.4, 12.5, skin, 4), v(furrowed, 6.0, 7.3, 13.8, skin, 3), v(furrowed, 8.6, 6.4, 12.5, skin, 4))
rock(GEO + "stonemine_desert_badlands_small", v(furrowed, 2.9, 5.0, 6.7, "badlands", 3), v(furrowed, 3.3, 3.5, 7.2, "badlands", 2))

BIG = ((3.2, 5.6, 8.8), (5.9, 5.9, 8.9), (8.3, 8.9, 12.7), (9.6, 8.3, 16.1), (7.0, 4.6, 4.3), (4.8, 5.8, 7.8))
rock(GEO + "stonemine_desert", *[v(heap, *q, "desert", big=4, main=.58) for q in BIG])
rock(GEO + "stones_tropic_large", *[v(heap, *BIG[i], "tropic", big=4, main=.58) for i in (0, 1, 3, 4)])
MED, LARGE, BOULDER = ((1.2, 1.5, .8), (1.2, 1.0, 1.2), (1.4, 2.7, .9), (1.7, 1.4, .9), (1.6, 1.4, 1.0), (1.3, 1.4, 1.0)), ((2.6, 2.2, 2.4), (3.0, 3.6, 1.4), (3.3, 2.8, 1.2), (2.2, 2.8, 1.8), (3.5, 2.7, 1.3), (3.1, 4.0, 2.9)), ((7.2, 8.4, 4.2), (7.0, 7.6, 3.8), (7.5, 7.0, 5.0))
for name, skin in (("stone_desert", "desert"), ("stone_medit", "medit"), ("stone_savanna", "savanna"), ("stone_granite", "granite"), ("stone_granite_greek", "greek"), ("stone_savanna_med_red", "savanna_red"), ("stone_savanna_med_brown", "brown"), ("stone_savanna_med_sand", "sand"), ("stone_india_small", "india")):
    rock(GEO + (name if "_med_" in name or name.endswith("small") else name + "_med"), *[v(single, *q, skin) for q in MED], spread=.25)
for name, skin in (("granite_greek", "greek"), ("granite", "granite")):
    rock(GEO + f"stone_{name}_large", *[v(group, *q, skin, 2, 4, 4) for q in LARGE], spread=.2)
    rock(GEO + f"stone_{name}_boulder", *[v(group, *q, skin) for q in BOULDER])
    rock(GEO + f"stone_{name}_small", v(single, .7, .7, .5, skin), v(single, 1.3, 1.1, .5, skin), spread=.25)
rock(GEO + "stone_granite_greek_peak", v(group, 4.1, 9.7, 3.4, "greek", 4))
for name, skin in (("desert", "desert"), ("savanna", "savanna"), ("savanna_red", "savanna_red"), ("mediterranean_greek_2", "greek"), ("mediterranean_greek", "medit")):
    rock(GEO + f"stone_{name}_furrowed_cliff", v(cliff, 11.5, 25.6, 27.8, skin))
for name, skin in (("desert", "desert"), ("savanna", "savanna")):
    rock(GEO + f"stone_{name}_furrowed", v(furrowed, 2.1, 2.1, 17.4, skin), v(furrowed, 3.3, 2.6, 21.2, skin), v(furrowed, 3.4, 4.0, 24.8, skin), v(furrowed, 4.3, 4.6, 28.7, skin))
CUBES = ((6.2, 6.2, 11.3), (5.8, 5.8, 10.6), (4.4, 5.8, 10.6), (6.3, 5.3, 11.4))
for name, skin in (("savanna", "savanna"), ("desert", "desert"), ("temperate", "temperate"), ("tropic", "tropic")):
    rock(GEO + f"stone_{name}_cubic_weathered", *[v(cubic, *q, skin) for q in CUBES])
rock(GEO + "stone_savanna_cubic", *[v(cubic, *q, "savanna", 3, False) for q in ((7.7, 6.3, 15.6), (8.7, 9.2, 15.6), (7.5, 9.3, 15.7), (9.3, 8.8, 17.1))])
rock(GEO + "stone_savanna_weathered", v(cubic, 7.5, 11.9, 20.3, "savanna", 4), v(cubic, 7.0, 11.2, 12.7, "savanna", 3), v(cubic, 4.5, 6.5, 13.2, "savanna", 3))
CLIFFS = ((10, 22, 16.5), (11.6, 18.4, 16.5), (9, 22.4, 17.2), (10.2, 13.2, 20.7))
def cliff_x(s, *a, **more):
    """The same, but long along x."""
    cliff(s, *a, **more)
    for i, b in enumerate(s.blocks):
        q = list(b)
        q[0], q[1] = np.column_stack((q[0][:, 1], -q[0][:, 0], q[0][:, 2])), np.column_stack((q[1][:, 1], -q[1][:, 0], q[1][:, 2]))
        s.blocks[i] = tuple(q)
rock(GEO + "temp_cliffs_a", *[v(cliff_x, *q, "temperate", 5) for q in CLIFFS])
look("props/flora/temp_cliffs_a", *[[f"rocks/temp_cliffs_a_{c}"] for c in "abcd"], free_turn=True, spread=.12)

rock(GEO + "stone_scandiv_formation", v(cliff_x, 11.5, 25.6, 35, "highland", 6))
rock(GEO + "stone_desert_set_new_a", *[v(single, max(x, .9), max(y, .9), z, "desert", 1, .7) for x, y, z in ((3.0, 1.9, 2.7), (2.0, .7, 1.7), (1.0, .8, 1.9), (.7, .8, 2.1), (1.0, .9, 1.5), (1.4, .9, 3.6))], spread=.25)
rock(GEO + "shoreline_small", v(group, 1.6, 1.8, .9, "shore", 2, 4, 0), v(group, 2.3, 2.1, 1.0, "shore", 3, 4, 0), spread=.25)
rock(GEO + "shoreline_large", *[v(group, *q, "shore", 3, 5, 0) for q in ((3.7, 4.4, 2.1), (4.4, 4.6, 3.9), (2.9, 3.5, 1.5), (3.1, 7.6, 1.7))])
rock(GEO + "shoreline_boulder", v(group, 9.0, 7.4, 4.8, "shore", 3, 6, 0), v(group, 7.9, 7.9, 7.6, "shore", 3, 6, 0))
rock(GEO + "gray1", v(single, 1.5, 1.9, .8, "granite"), spread=.25)
rock(GEO + "gray_rock1", v(group, 3.7, 3.0, 2.2, "granite", 2))
rock(GEO + "snow1", v(single, 1.5, 1.9, .8, "polar"), spread=.25)
rock(GEO + "snow2", v(group, 3.7, 3.0, 2.2, "polar", 2))
for name, skin, q in (("highland1", "highland", (2.7, 2.0, 1.7)), ("highland2", "highland", (3.4, 2.8, 2.6)), ("highland3", "highland", (3.7, 3.0, 2.2)), ("highland_c", "highland", (4.3, 4.4, 1.6)), ("highland1_moss", "tropic", (2.7, 2.0, 1.7)), ("highland2_moss", "tropic", (3.4, 2.8, 2.6))):
    rock(GEO + name, v(group, *q, skin, 2, 4, 5))
rock(GEO + "highland_d", v(single, 1.2, 1.5, .8, "highland"), spread=.25)
rock(GEO + "highland_e", v(single, 1.7, 1.4, .9, "highland"), spread=.25)
for name, skin in (("desert", "desert"), ("medit", "medit")):
    rock(GEO + f"decal_stone_{name}_a", v(pebbles, 3.0, 26, skin), spread=.25)
    rock(GEO + f"decal_stone_{name}_b", v(pebbles, 5.0, 40, skin), spread=.25)
