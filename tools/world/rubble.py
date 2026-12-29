"""What is left of buildings: broken walls, fallen roofs, charred beams, heaps of stone, posts of piers in the water.

Every family of peoples leaves its own ruins. The game asks for `structures/destruct_stone_5x5|clay` and so on; without a family
the Greek one is taken."""
import math
from dataclasses import dataclass

import numpy as np

import things as t
from kit import X, Y, Z, blend, shade_of, vec
from monuments import drum, hull, tilted
from works import LOOKS, look, work

CHAR = (.13, .11, .10)


@dataclass
class Ruin:
    wall: tuple = ("plaster_worn", (.90, .84, .72))   # the outside of the walls
    core: tuple = ("rubble", (.74, .68, .58))         # what shows where they are broken
    stone: tuple = ("stone", (.84, .78, .67))         # loose blocks
    dust: tuple = (.62, .55, .45)
    roof: str = "tiles"
    roof_tint: tuple = (.78, .44, .30)
    wood: tuple = (.40, .28, .18)
    round: bool = False                               # trunks instead of squared beams
    walls: float = 1.0                                # how much of the walls still stands
    blocks: float = 1.0
    paint: tuple = None                               # a painted stripe on the walls
    columns: tuple = None                             # the stone of fallen columns


FAMILIES = {
    "hele": Ruin(columns=(.90, .86, .77), paint=(.24, .42, .62)),
    "rome": Ruin(wall=("plaster_worn", (.88, .78, .64)), core=("brick", (.74, .46, .34)), stone=("brick", (.78, .50, .38)), dust=(.60, .50, .42), roof_tint=(.76, .38, .26), paint=(.60, .18, .13), columns=(.92, .90, .86)),
    "kart": Ruin(wall=("plaster_worn", (.92, .84, .68)), core=("ashlar", (.82, .70, .52)), stone=("stone", (.84, .70, .50)), dust=(.68, .56, .42), roof="clay", roof_tint=(.80, .62, .44), paint=(.66, .26, .16), columns=(.86, .74, .56)),
    "iber": Ruin(wall=("plaster_worn", (.90, .82, .68)), core=("rubble", (.76, .62, .46)), stone=("rock", (.74, .62, .48)), dust=(.62, .50, .38), roof_tint=(.74, .46, .30), blocks=1.2),
    "clay": Ruin(wall=("mudbrick", (.80, .64, .46)), core=("mudbrick", (.70, .54, .38)), stone=("mudbrick", (.76, .60, .42)), dust=(.70, .57, .42), roof="reed", roof_tint=(.72, .62, .42), wood=(.46, .34, .23), round=True, walls=1.25, paint=(.18, .40, .52)),
    "maur": Ruin(wall=("brick", (.72, .42, .30)), core=("brick", (.64, .36, .26)), stone=("brick", (.72, .42, .30)), dust=(.58, .44, .34), roof="thatch", roof_tint=(.66, .54, .34), wood=(.44, .29, .18), walls=.8),
    "celt": Ruin(wall=("daub", (.80, .68, .50)), core=("daub", (.58, .45, .31)), stone=("rock", (.60, .58, .54)), dust=(.44, .35, .26), roof="thatch", roof_tint=(.62, .52, .33), wood=(.38, .28, .19), round=True, walls=.55, blocks=.7),
    "han": Ruin(wall=("plaster_worn", (.90, .87, .80)), core=("brick", (.56, .54, .51)), stone=("brick", (.60, .58, .55)), dust=(.56, .52, .46), roof="grey", roof_tint=(.42, .42, .43), wood=(.56, .18, .12), walls=.8, paint=(.54, .16, .11)),
    "wood": Ruin(wall=("planks", (.52, .39, .27)), core=("bark", (.38, .28, .19)), stone=("rock", (.60, .57, .52)), dust=(.42, .33, .24), roof="shingles", roof_tint=(.50, .40, .30), wood=(.44, .32, .21), round=True, walls=.35, blocks=.35),
}


def turning(yaw, pitch=0.0, roll=0.0):
    a, b, c = math.radians(yaw), math.radians(pitch), math.radians(roll)
    z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    x = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    y = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    return z @ x @ y


def brick(s, at, m, size, strip):
    """A box around `at`, turned by `m`."""
    w, d, h = (v / 2 for v in size)
    o = lambda x, y, z: np.asarray(at, float) + m @ vec(x * w, y * d, z * h)
    ring = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    s.hexa([o(x, y, -1) for x, y in ring], [o(x, y, 1) for x, y in ring], strip, "TBNESW" if abs(m[2][2]) < .75 else "TNESW")


def shard(s, at, m, r, thick, face, edge, corners=6, stretch=1.0):
    """A piece broken out of a wall: its painted face looks up in its own room."""
    a = np.sort(s.rng.uniform(-.35, .35, corners) + np.arange(corners) * 2 * math.pi / corners)
    k = s.rng.uniform(.62, 1.08, corners) * r
    at = np.asarray(at, float)
    top = [at + m @ vec(math.cos(p) * q * stretch, math.sin(p) * q, thick / 2) for p, q in zip(a, k)]
    low = [at + m @ vec(math.cos(p) * q * stretch * .96, math.sin(p) * q * .96, -thick / 2) for p, q in zip(a, k)]
    s.use("fixed", face[1]), s.poly(top, face[0])
    s.use("fixed", edge[1])
    for i in range(corners):
        j = (i + 1) % corners
        s.quad(low[i], low[j], top[j], top[i], edge[0])
    if m[2][2] < .85: s.poly(low[::-1], edge[0])


class Heap:
    """The mound that everything lies on; it knows its height."""

    def __init__(self, s, w, d, high):
        self.w, self.d, self.high = w, d, high
        self.humps = [(s.chance(-.34, .34) * w, s.chance(-.34, .34) * d, s.chance(.12, .24) * min(w, d) + .8, s.chance(.5, 1.0)) for _ in range(max(3, round(w * d / 60)))]
        self.scars = [(s.chance(-.36, .36) * w, s.chance(-.36, .36) * d, s.chance(1.3, 3.2)) for _ in range(max(2, round(w * d / 110)))]
        self.wild = s.rng.uniform(0, 9, 4)

    def inside(self, x, y):
        """How far from the ragged, round edge: 0 there, 1 in the middle."""
        u, v = 2 * x / self.w, 2 * y / self.d
        a = math.atan2(v, u)
        rim = 1 + .05 * math.sin(3 * a + self.wild[0]) + .04 * math.sin(5 * a + self.wild[1]) + .03 * math.sin(9 * a + self.wild[2])
        return 1 - (abs(u) ** 5 + abs(v) ** 5) ** .2 / rim

    def __call__(self, x, y):
        edge = min(max(self.inside(x, y) * min(self.w, self.d) / 6.5, 0), 1)
        z = .16 + sum(h * math.exp(-((x - a) ** 2 + (y - b) ** 2) / (r * r)) for a, b, r, h in self.humps) * self.high * .55
        z += .13 * math.sin(x * 1.3 + self.wild[0]) * math.sin(y * 1.1 + self.wild[1]) + .07 * math.sin(x * 2.9 + self.wild[2]) * math.sin(y * 3.3 + self.wild[3])
        return max(z, .05) * edge * edge * (3 - 2 * edge)

    def soot(self, x, y):
        return min(sum(math.exp(-((x - a) ** 2 + (y - b) ** 2) / (r * r)) for a, b, r in self.scars), 1.0)

    def draw(self, s, tint, strip="earth"):
        step = (1.0, 2.2, 4.5)[s.detail]
        nx, ny = max(3, round(self.w / step)), max(3, round(self.d / step))
        grid, spots, tints = [], [], []
        for j in range(ny + 1):
            row = []
            for i in range(nx + 1):
                x, y = (i / nx - .5) * self.w, (j / ny - .5) * self.d
                rim = i in (0, nx) or j in (0, ny)
                far = 1 - self.inside(x, y)
                if far > 1 or rim:                       # everything beyond the edge moves onto it
                    x, y, rim = x / far, y / far, True
                if rim:
                    x, y = x + s.chance(-.35, .35), y + s.chance(-.35, .35)
                elif s.detail == 0:
                    x, y = x + s.chance(-.2, .2), y + s.chance(-.2, .2)
                row.append(vec(x, y, -.4 if rim else self(x, y) + s.chance(-.05, .07)))
            grid.append(row)
            spots.append([s.spot(strip, p[0], -p[1]) for p in row])
            tints.append([blend(shade_of(tint, s.chance(.80, 1.12)), CHAR, .82 * self.soot(p[0], p[1])) for p in row])
        s.use("fixed", tint), s.rows(grid, spots, None, tints)


def broken_wall(s, ruin, a, b, high, thick=.8, z=0.0):
    """A piece of wall that still stands, with a ragged top."""
    a, b = vec(*a, 0), vec(*b, 0)
    long = float(np.linalg.norm(b - a))
    way = (b - a) / long
    side = np.cross(way, Z) * thick / 2
    m = max(2, round(long / (.95, 1.7, 3.2)[s.detail]))
    # High in the middle or at one end, falling to the others
    peak = s.chance(0, 1)
    tops = [max(.25, high * (1 - .75 * abs(i / m - peak)) * s.chance(.72, 1.08)) for i in range(m + 1)]
    strip, tint = ruin.wall
    for i in range(m):
        p, q = a + way * long * i / m, a + way * long * (i + 1) / m
        h0, h1 = tops[i], tops[i + 1] if s.chance() < .55 else tops[i] * s.chance(.8, 1.0)
        dark = blend(tint, CHAR, .55 * s.chance() ** 3)
        o = [p + side, q + side, q - side, p - side]
        s.use("fixed", dark)
        up = [(*v[:2], z + h) for v, h in zip(o, (h0, h1, h1 * s.chance(.85, 1), h0 * s.chance(.85, 1)))]
        s.hexa([(*v[:2], z - .5) for v in o], up, strip, "NS")
        s.use("fixed", blend(ruin.core[1], CHAR, .4 * s.chance() ** 2))
        s.hexa([(*v[:2], z - .5) for v in o], up, ruin.core[0], "TEW")
        if ruin.paint and s.detail < 2 and min(h0, h1) > 1.25:
            s.use("fixed", blend(ruin.paint, tint, .25))
            for k in (1, -1):
                e, f = p + side * k * 1.03, q + side * k * 1.03
                e, f = (e, f) if k > 0 else (f, e)
                s.quad(vec(*e[:2], z + .65), vec(*f[:2], z + .65), vec(*f[:2], z + 1.15), vec(*e[:2], z + 1.15), "plaster_worn")
        if s.detail == 0:
            for _ in range(2):
                q_ = p + way * s.chance(0, long / m) + side * s.chance(-.8, .8)
                s.use("fixed", shade_of(ruin.stone[1], s.chance(.8, 1.12)))
                brick(s, (*q_[:2], z + min(h0, h1) + s.chance(.0, .14)), turning(s.chance(0, 180), s.chance(-14, 14), s.chance(-14, 14)), (s.chance(.4, .8), s.chance(.3, .5), s.chance(.22, .36)), ruin.stone[0])


def beam(s, ruin, a, b, r, burnt=.5):
    """A timber of the roof, black at one end."""
    tint = shade_of(ruin.wood, s.chance(.75, 1.15))
    m = 3 if s.detail == 0 else 1
    a, b = np.asarray(a, float), np.asarray(b, float)
    for i in range(m):
        p, q = a + (b - a) * i / m, a + (b - a) * (i + 1) / m
        s.use("fixed", blend(tint, CHAR, min(1, burnt * 2 * (i + .5) / m) if m > 1 else burnt))
        k = 1 - .25 * (i == m - 1) * (burnt > .3)
        if ruin.round: s.pole(p, q, r, r * k, "bark", s.segments(7, 5, 3), (i == 0, i == m - 1))
        else: s.bar(p, q, r * 1.8, r * 2.1, "wood", ends=i in (0, m - 1), taper=k)


def beams(s, ruin, heap, w, d, count, long):
    """Beams that lie on the mound or lean and stick out of it."""
    for i in range(count):
        x, y, a = s.chance(-.36, .36) * w, s.chance(-.36, .36) * d, s.chance(0, 6.28)
        r, n = s.chance(.16, .27), long * s.chance(.45, 1.1)
        way = vec(math.cos(a), math.sin(a), 0)
        base = vec(x, y, heap(x, y) + r * .5)
        if i % 3 == 0:
            lean = math.radians(s.chance(24, 64))
            beam(s, ruin, base - Z * .5, base + (way * math.cos(lean) + Z * math.sin(lean)) * n * .7, r, s.chance(.15, .85))
        else:
            e = base + way * n
            e[2] = max(heap(e[0], e[1]), heap(x, y) * .4) + r + s.chance(0, .5)
            beam(s, ruin, base, e, r, max(0, s.chance(-.35, .75)))


def roof_piece(s, ruin, x, y, z, w, d, yaw, pitch):
    """A piece of the roof that has slid down in one."""
    m = turning(yaw, pitch, s.chance(-9, 9))
    o = lambda u, v: vec(x, y, z) + m @ vec(u * w / 2, v * d / 2, 0)
    cut = s.chance(.0, .35)
    s.use("fixed", shade_of(ruin.roof_tint, s.chance(.85, 1.02)))
    s.roof(o(-1, -1), o(1, -1), o(1 - cut, 1), o(-1 + s.chance(0, .4), 1), ruin.roof, wood=blend(ruin.wood, CHAR, .4), thick=.36 if ruin.roof in ("thatch", "reed") else None)
    if s.detail == 0:
        for k in (-.6, 0, .55):
            e, f = o(k, -1.15) - Z * .22, o(k * .9, 1.2) - Z * .22
            beam(s, ruin, e, f, .11, s.chance(.1, .9))


def scatter(s, heap, count, w, d, f, far=1.14):
    """Things all over the ruin, a few of them beyond its edge."""
    for _ in range(count):
        a, q = s.chance(0, 6.28), s.chance() ** .6
        x, y = math.cos(a) * q * w / 2 * far, math.sin(a) * q * d / 2 * far
        f(x, y, heap(x, y) if abs(x) < w / 2 and abs(y) < d / 2 else 0)


def loose(s, ruin, heap, w, d, count):
    """Single stones, bricks and tiles."""
    strip, tint = ruin.stone
    def stone(x, y, z):
        s.use("fixed", shade_of(blend(tint, CHAR, .7 * heap.soot(x, y)), s.chance(.76, 1.12)))
        k = s.chance(.55, 1.15) * (1 if s.detail == 0 else 1.35)
        if strip == "rock": s.ball(vec(x, y, z + k * .2), k * .5, "rock", .20, s.segments(7, 5, 4), .72)
        else: brick(s, (x, y, z + k * .12), turning(s.chance(0, 180), s.chance(-28, 28), s.chance(-28, 28)), (k, k * s.chance(.55, .8), k * s.chance(.36, .56)), strip)
    scatter(s, heap, round(count * ruin.blocks), w, d, stone)
    if s.detail == 0 and ruin.roof in ("tiles", "grey", "shingles"):
        def tile(x, y, z):
            s.use("fixed", shade_of(ruin.roof_tint, s.chance(.70, 1.15)))
            brick(s, (x, y, z + .09), turning(s.chance(0, 180), s.chance(-32, 32), s.chance(-25, 25)), (s.chance(.38, .62), s.chance(.5, .95), .07), "clay" if ruin.roof != "shingles" else "wood")
        scatter(s, heap, round(count * 1.3), w, d, tile, 1.2)
    elif s.detail < 2 and ruin.roof in ("thatch", "reed"):
        def tuft(x, y, z):                               # wisps of straw
            for _ in range(3 if s.detail == 0 else 1):
                m = turning(s.chance(0, 360), s.chance(-20, 20), s.chance(-20, 20))
                s.use("fixed", shade_of(blend(ruin.roof_tint, CHAR, .6 * heap.soot(x, y)), s.chance(.8, 1.2)))
                brick(s, vec(x + s.chance(-.4, .4), y + s.chance(-.4, .4), z + .10), m, (s.chance(.5, .9), s.chance(1.0, 1.9), .10), "thatch")
        scatter(s, heap, round(count * .45), w, d, tuft, 1.1)


def crumbs(s, ruin, heap, w, d, count):
    """Chips of stone, plaster and tiles."""
    if s.detail: return
    tints = [ruin.stone[1], ruin.wall[1], ruin.core[1], ruin.roof_tint if ruin.roof in ("tiles", "grey") else ruin.dust, shade_of(ruin.dust, 1.2)]
    def chip(x, y, z):
        k, a = s.chance(.12, .34), s.chance(0, 6.28)
        s.use("fixed", shade_of(blend(tints[int(s.chance(0, 4.99))], CHAR, .75 * heap.soot(x, y)), s.chance(.7, 1.1)))
        low = [vec(x + math.cos(a + i * 2.09) * k * s.chance(.7, 1.3), y + math.sin(a + i * 2.09) * k * s.chance(.7, 1.3), z - .05) for i in range(3)]
        top = vec(x + s.chance(-.1, .1), y + s.chance(-.1, .1), z + k * s.chance(.5, 1.0))
        for i in range(3): s.poly([low[i], low[(i + 1) % 3], top], "stone")
    scatter(s, heap, count, w, d, chip, 1.22)


def pile(s, ruin, r, high):
    """Stones in a heap."""
    strip, tint = ruin.stone
    for _ in range(round(r * r * (6.5 if s.detail == 0 else 2.2) * min(1, .5 + .5 * ruin.blocks))):
        a, q = s.chance(0, 6.28), s.chance() ** .7
        x, y = math.cos(a) * q * r, math.sin(a) * q * r * .7
        z, k = high * (1 - q) * s.chance(.6, 1.05), s.chance(.5, 1.05) * (1 if s.detail == 0 else 1.5)
        s.use("fixed", shade_of(tint, s.chance(.70, 1.12)))
        if strip == "rock": s.ball(vec(x, y, z + k * .2), k * .5, "rock", .2, s.segments(7, 5, 4), .75)
        else: brick(s, (x, y, z + k * .14), turning(s.chance(0, 180), s.chance(-34, 34), s.chance(-34, 34)), (k, k * s.chance(.55, .8), k * s.chance(.36, .56)), strip)


def shards(s, ruin, heap, w, d, count):
    for i in range(count):
        x, y = s.chance(-.38, .38) * w, s.chance(-.38, .38) * d
        r = s.chance(.8, 1.7)
        shard(s, (x, y, heap(x, y) + .25 + (r * .3 if i % 3 == 0 else 0)), turning(s.chance(0, 360), s.chance(-52, 52) if i % 3 == 0 else s.chance(-20, 20), s.chance(-16, 16)), r, .5, ruin.wall, ruin.core, 6 if s.detail == 0 else 5, s.chance(1, 1.6))


def glow(s, heap, count=2):
    """Places that still glow below the ashes."""
    for x, y, r in heap.scars[:count]:
        z = heap(x, y)
        s.use("fixed", (.62, .60, .58)), s.lathe(vec(x, y, z - .05), [(r * .62, 0), (r * .40, .14), (.01, .20)], "gravel", s.segments(11, 7, 5), shape=lambda k, a: 1 + .16 * math.sin(3 * a + x))
        if s.detail < 2:
            with s.here(x, y, z + .10): t.embers(s, r * .24)
            for k in range(4):
                a = s.chance(0, 6.28)
                s.use("fixed", CHAR), s.bar(vec(x, y, z + .3), vec(x + math.cos(a) * r * .8, y + math.sin(a) * r * .8, z + .12), .22, .18, "wood")


def columns(s, tint, heap, w, d, count):
    """Drums of columns that have rolled away."""
    for i in range(count):
        x, y = s.chance(-.42, .42) * w, s.chance(-.42, .42) * d
        r, h = s.chance(.55, .72), s.chance(1.2, 2.4)
        if i % 4 == 3:
            with s.here(x, y, heap(x, y) - .2): drum(s, r, h, tint)
        else: tilted(s, lambda: drum(s, r, h, tint), "x", 90 + s.chance(-7, 7), (x, y, heap(x, y) + r * .8), s.chance(0, 360))


def ruin(s, family, w, d, high=1.5, stubs=None, extra=None):
    """The remains of a house of w times d."""
    k = FAMILIES[family]
    area, m = w * d, s.detail
    heap = Heap(s, w * 1.08, d * 1.08, high)
    heap.draw(s, k.dust)
    e, f = w * .43, d * .43
    # Pieces of the outer walls, more of them at the corners
    reach = lambda v: v * s.chance(.25, .62)
    corners = [((-e, -f), 1, 1), ((e, -f), -1, 1), ((e, f), -1, -1), ((-e, f), 1, -1)]
    tall = 3.3 * k.walls * min(1.25, max(.7, min(w, d) / 16))
    order = list(s.rng.permutation(4))[:stubs if stubs is not None else (3 if area > 120 else 2)]
    for _ in range((max(2, round(area / 90)), max(1, round(area / 180)), 0)[m]):    # heaps of stone where walls have come down
        a = s.chance(0, 6.28)
        x, y = math.cos(a) * w * s.chance(.26, .42), math.sin(a) * d * s.chance(.26, .42)
        with s.here(x, y, heap(x, y) - .1, s.chance(0, 360)): pile(s, k, s.chance(1.8, 3.4), s.chance(.7, 1.6))
    if k.walls > .3:
        for i in order:
            (x, y), a, b = corners[i]
            broken_wall(s, k, (x, y) if a > 0 else (x + a * reach(e), y), (x + a * reach(e), y) if a > 0 else (x, y), tall * s.chance(.6, 1.05))
            broken_wall(s, k, (x, y + b * reach(f)) if b > 0 else (x, y), (x, y) if b > 0 else (x, y + b * reach(f)), tall * s.chance(.5, .95))
        if area > 300:                                   # walls between the rooms
            broken_wall(s, k, (-e * .5, f * s.chance(-.3, .3)), (e * s.chance(.0, .4), f * s.chance(-.3, .3)), tall * .6)
    beams(s, k, heap, w, d, round((area / 24 + 3) * (1, .6, .3)[m] * (1.5 if k.round else 1)), min(7.0, min(w, d) * .4 + 1.5))
    for i in range((max(1, round(area / 150)), max(1, round(area / 200)), 1)[m]):
        x, y = s.chance(-.26, .26) * w, s.chance(-.26, .26) * d
        size = s.chance(3.0, 5.2) * min(1.15, max(.6, min(w, d) / 16))
        roof_piece(s, k, x, y, heap(x, y) + .5 + size * .16, size * 1.2, size, s.chance(0, 360), s.chance(12, 30))
    if m < 2: shards(s, k, heap, w, d, round(area / (34, 60)[m] * (.5 + .5 * k.walls)))
    loose(s, k, heap, w, d, round((area / 3.4 + 12) * (1, .30, .08)[m]))
    crumbs(s, k, heap, w, d, round(area * .8))
    if k.columns and area > 300 and m < 2: columns(s, k.columns, heap, w, d, round(area / 90))
    glow(s, heap, max(1, round(area / 220)))
    if m == 0:
        for _ in range(max(1, round(area / 260))):       # household goods
            x, y, turn, tint = s.chance(-.40, .40) * w, s.chance(-.40, .40) * d, s.chance(0, 360), shade_of((.62, .40, .28), s.chance(.7, 1.0))
            def thing():
                with s.here(0, 0, 0, 0, 1.15): t.barrel(s, tint=shade_of(k.wood, .9)) if s.chance() < .5 else t.vase(s, tint=tint)
            tilted(s, thing, "x", s.chance(62, 104), (x, y, heap(x, y) + .45), turn)
    if extra: extra(s, k, heap)


def wall_ruin(s, family, long, deep=5.2):
    """A town wall that has been broken down: its foot, blocks on both sides."""
    k = FAMILIES[family]
    heap = Heap(s, long * 1.02, deep * 1.5, 1.7)
    heap.draw(s, k.dust)
    strip = "ashlar" if family in ("hele", "rome", "kart") else "drywall" if family == "celt" else k.core[0]
    face = Ruin(**{**k.__dict__, "wall": (strip, k.stone[1]), "paint": None})
    at = -long / 2 + .4
    while at < long / 2 - 1.5:
        n = min(s.chance(2.5, 6.5), long / 2 - .4 - at)
        for q in (-1, 1):
            if s.chance() < .72: broken_wall(s, face, (at, q * deep * .36), (at + n, q * deep * .36), s.chance(1.0, 3.0), 1.0)
        at += n + s.chance(0, 1.6)
    m = s.detail
    loose(s, face, heap, long, deep * 1.7, round(long * deep / 2.6 * (1, .35, .12)[m]))
    if family in ("celt", "wood", "clay", "han", "maur"): beams(s, k, heap, long, deep, round(long / 3 * (1, .6, .3)[m]), 4.0)
    crumbs(s, face, heap, long, deep * 1.6, round(long * deep * .9))
    if m < 2: shards(s, face, heap, long, deep * 1.3, round(long / 5))


def tower_ruin(s, family):
    ruin(s, family, 10.5, 10.5, 2.3, 4)


def palisade_ruin(s, w, d):
    """Trunks of a palisade, broken, leaning and lying."""
    k = FAMILIES["wood"]
    heap = Heap(s, w, d, .45)
    heap.draw(s, k.dust)
    for i in range(round(w / .62 / (1, 1.6, 3)[s.detail])):
        x = -w / 2 + .5 + (w - 1) * (i + .5) / round(w / .62 / (1, 1.6, 3)[s.detail])
        r, luck = s.chance(.24, .34), s.chance()
        if luck < .42: beam(s, k, (x, 0, -.6), (x + s.chance(-.3, .3), s.chance(-.5, .5), s.chance(.6, 3.4)), r, s.chance(.1, .9))
        elif luck < .8:
            a = s.chance(-.5, .5) + (math.pi if s.chance() < .5 else 0)
            beam(s, k, (x, s.chance(-.6, .6), heap(x, 0) + r), (x + math.sin(a) * 3.6, math.cos(a) * s.chance(2.6, 4.6), r + s.chance(0, .4)), r, s.chance(0, .8))
    loose(s, k, heap, w, d * 1.1, round(w * 1.2 * (1, .4, .15)[s.detail]))


# Centres --------------------------------------------------------------------------------------------------------------------------------

def greek_things(s, k, heap):
    for x, y, turn in ((-8.5, -10.5, 30), (9.5, -7.0, 200)):
        with s.here(x, y, heap(x, y) - .2, turn): t.pedestal(s, 1.9, None, 1.4)
    if s.detail < 2: tilted(s, lambda: t.person(s, t.HERO, "idle.civil", .1, 1.3, t.MARBLE, "marble"), "x", 84, (-5.8, -11.4, .75), 40)


def persian_things(s, k, heap):
    for i, (x, y) in enumerate(((-7, -6), (7, -6), (-7, 6), (7, 6), (0, 0))):
        with s.here(x, y, heap(x, y) - .2):
            s.use("fixed", (.84, .76, .62)), s.lathe(vec(0, 0, 0), [(1.1, 0), (1.15, .5), (.82, .8), (.78, 1.0 + 1.1 * i)], "stone", s.segments(16, 9, 6), shape=lambda n, a: 1 - .05 * (n > 1) * abs(math.sin(8 * a)))
    if s.detail < 2: tilted(s, lambda: drum(s, .72, 5.0, (.84, .76, .62)), "x", 88, (3, -9.5, heap(3, -9.5) + .6), 70)


def celtic_things(s, k, heap):
    """The hall was round: a ring of posts still stands."""
    for i in range(14 if s.detail < 2 else 7):
        a = 2 * math.pi * i / (14 if s.detail < 2 else 7) + .1
        x, y = math.cos(a) * 10.5, math.sin(a) * 10.5
        if s.chance() < .75: beam(s, k, (x, y, -.4), (x * s.chance(.82, 1.05), y * s.chance(.82, 1.05), s.chance(1.4, 5.4)), .33, s.chance(.2, 1))
    with s.here(0, 0, heap(0, 0) - .1, 0, 1.6): t.hearth(s, 2.0, 2.0, .8, chimney=0) if s.detail < 2 else None


def indian_things(s, k, heap):
    if s.detail < 2: tilted(s, lambda: drum(s, .60, 7.5, (.86, .74, .56)), "x", 87, (-6, -9.0, heap(-6, -9) + .5), 110)
    with s.here(9.0, -9.5, 0, 20): s.use("fixed", (.86, .74, .56)), s.block(-1.3, 1.3, -1.3, 1.3, -.4, .9, "relief", bevel=.08)
    if s.detail < 2:
        with s.here(9.6, -7.0, .1, 130, 1.3): t.animal(s, "lion", 1.0, (.86, .74, .56), "stone", True)


# Piers -----------------------------------------------------------------------------------------------------------------------------------

def pier(s, family, w=17.0, d=24.0):
    """A harbour: a ruined shed on the shore, broken posts with hanging boards in the water, a wrecked boat."""
    k = FAMILIES[family]
    wood = Ruin(**{**k.__dict__, "wood": (.44, .33, .23)})
    with s.here(0, d * .30, 0): ruin(s, family, w, d * .42, 1.2)
    nx, ny = 4, 5
    for j in range(ny):
        for i in range(nx):
            x, y = (i / (nx - 1) - .5) * w * .8, -d * .48 + j * d * .13
            top = s.chance(1.6, 6.2)
            beam(s, FAMILIES["celt"] if k.round else wood, (x, y, -4.0), (x + s.chance(-.7, .7), y + s.chance(-.6, .6), top), .34, s.chance(0, .8))
    m = (22, 12, 5)[s.detail]
    for _ in range(m):                                   # boards that hang down or lie on the posts
        x, y, a = s.chance(-.42, .42) * w, s.chance(-.5, .12) * d, s.chance(0, 6.28)
        n, z = s.chance(1.6, 3.6), s.chance(.4, 4.4)
        way = vec(math.cos(a), math.sin(a), s.chance(-.7, .5))
        s.use("fixed", blend(shade_of((.58, .44, .31), s.chance(.75, 1.1)), CHAR, s.chance(0, .5)))
        s.bar(vec(x, y, z) - way * n, vec(x, y, z) + way * n, .62, .13, "wood")
    for x, y, turn, tilt in ((w * .40, -d * .30, 24, 16),):
        first = len(s.points)
        t.boat(s, 6.2, 2.0, (.50, .37, .25), oars=False, swim=False) if s.detail < 2 else None
        r = turning(turn, tilt, 34)
        for i in range(first, len(s.points)): s.points[i] = r @ (s.points[i] * 1.3) + vec(x, y, 1.4)
    if s.detail == 0:
        for x, y in ((-w * .3, -d * .2), (w * .1, -d * .44), (w * .22, d * .02)):
            with s.here(x, y, 2.6, s.chance(0, 360), 1.5): t.barrel(s, lying=True)


# The camp of the Romans ----------------------------------------------------------------------------------------------------------------

def camp(s, w=34.0):
    """Turf wall and palisade in pieces, tents that have fallen in."""
    k = FAMILIES["wood"]
    heap = Heap(s, w, w, .35)
    heap.draw(s, (.46, .37, .27), "earth")
    for side in range(4):
        with s.here(0, 0, 0, side * 90):
            y = -w / 2 + 1.0
            m = (12, 7, 4)[s.detail]
            for i in range(m):                           # the bank of turf
                if side == 0 and abs(i - (m - 1) / 2) < m * .12: continue
                x0, x1 = -w / 2 + w * i / m, -w / 2 + w * (i + 1.02) / m
                h = s.chance(.5, 2.0)
                s.use("fixed", shade_of((.37, .36, .21), s.chance(.75, 1.05)))
                s.hexa([(x0, y - 1.5, -.4), (x1, y - 1.5, -.4), (x1, y + 1.5, -.4), (x0, y + 1.5, -.4)], [(x0, y - .7, h), (x1, y - .7, h * s.chance(.7, 1)), (x1, y + .7, h * s.chance(.7, 1)), (x0, y + .7, h)], "turf")
                for _ in range((3, 2, 1)[s.detail]):
                    x, luck, r = s.chance(x0, x1), s.chance(), s.chance(.18, .26)
                    if luck < .55: beam(s, k, (x, y, 0), (x + s.chance(-.6, .6), y + s.chance(-1.2, .8), h + s.chance(.5, 2.9)), r, s.chance(0, .9))
                    else: beam(s, k, (x, y - .5, h * .8), (x + s.chance(-2, 2), y - s.chance(2.2, 3.8), r), r, s.chance(0, .8))
    for i, (x, y) in enumerate(((-9, -7), (-9, 3), (9, -7), (9, 3), (-6, 11), (6, 11))):
        with s.here(x, y, heap(x, y), s.chance(-20, 20) + 90 * (i % 2)):
            n = s.segments(9, 5, 3)
            red = (.60, .20, .15) if i % 3 == 0 else (.80, .73, .58)
            grid = [[vec((u / n - .5) * 6.4, (v / n - .5) * 5.0, .12 + 1.5 * math.exp(-((u / n - .4) ** 2 + (v / n - .55) ** 2) * 14) * s.chance(.7, 1.1) + s.chance(0, .22)) for u in range(n + 1)] for v in range(n + 1)]
            s.use("fixed", red), s.rows(grid, [[s.spot("linen", p[0], -p[1]) for p in row] for row in grid], None, [[blend(shade_of(red, s.chance(.85, 1.1)), CHAR, .7 * heap.soot(p[0] + x, p[1] + y)) for p in row] for row in grid])
            beam(s, k, (-.6, .2, .2), (.2, .5, 2.6), .11, .4), beam(s, k, (-3.2, -1.5, .3), (2.8, 1.2, .5), .10, .3)
    if s.detail < 2:
        with s.here(0, 1, .1, 0, 1.6): t.campfire(s)
        with s.here(-2.5, -8, .1, 40, 1.5): t.spear_rack(s)
        with s.here(3.6, 7, .1, 120, 1.5): t.crate(s)
    loose(s, k, heap, w, w, (60, 24, 8)[s.detail]), glow(s, heap, 3)


# Names -----------------------------------------------------------------------------------------------------------------------------------

SIZES = {"stone_2x2": (9.5, 9.5), "stone_3x3": (15.5, 15.5), "stone_4x2": (20.0, 10.5), "stone_4x4": (20.5, 20.5), "stone_4x6": (30.0, 20.0), "stone_5x5": (25.5, 25.5), "stone_6x6": (31.0, 31.0)}
for family in FAMILIES:
    end = "" if family == "hele" else "|" + family
    for size, (w, d) in SIZES.items():
        name = f"rubble/{family}_{size}"
        work(name, family, w, d)(ruin), look(f"structures/destruct_{size}{end}", name)
    look(f"structures/destruct_stone_6x4{end}", f"rubble/{family}_stone_4x6")
    for size, long in (("long", 36.0), ("medium", 24.0), ("short", 12.0)):
        work(f"rubble/{family}_wall_{size}", family, long)(wall_ruin), look(f"structures/destruct_stone_wall_{size}{end}", f"rubble/{family}_wall_{size}")
    work(f"rubble/{family}_wall_tower", family)(tower_ruin), look(f"structures/destruct_stone_wall_tower{end}", f"rubble/{family}_wall_tower")

work("rubble/wood_3x3", "wood", 15.0, 15.0)(ruin), look("structures/destruct_3x3", "rubble/wood_3x3")
work("rubble/palisade", 12.0, 5.0)(palisade_ruin), look("structures/destruct_stone_2x2|palisade", "rubble/palisade")
work("rubble/camp")(camp), look("structures/destruct_rome_camp_palisade", "rubble/camp")
for name, family, extra in (("hele_cc", "hele", greek_things), ("rome_cc", "rome", greek_things), ("kart_cc", "kart", None), ("iber_cc", "iber", None), ("pers_cc", "clay", persian_things), ("maur_cc", "maur", indian_things), ("brit_cc", "celt", celtic_things), ("gaul_civic_center", "celt", celtic_things)):
    work("rubble/" + name, family, 31.0, 31.0, 1.8, 4, extra)(ruin), look("structures/destruct_" + name, "rubble/" + name)
work("rubble/han_cc", "han", 31.0, 31.0, 1.8, 4)(ruin), look("structures/destruct_hele_cc|han", "rubble/han_cc"), look("structures/destruct_hele_cc|clay", "rubble/pers_cc")
for name, family in (("celt", "celt"), ("hele", "hele"), ("iber", "iber"), ("kart", "kart"), ("pers", "clay"), ("rome", "rome")):
    work(f"rubble/{name}_dock", family)(pier), look(f"structures/destruct_{name}_dock_rubble", f"rubble/{name}_dock")
work("rubble/han_dock", "han")(pier), look("structures/destruct_hele_dock_rubble|han", "rubble/han_dock"), look("structures/destruct_hele_dock_rubble|clay", "rubble/pers_dock"), look("structures/destruct_hele_dock_rubble|maur", "rubble/pers_dock")
