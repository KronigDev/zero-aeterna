"""Palisades, fences, statues, columns, ruins, wonders without a people, wrecks, bridges and tents."""
import math

import numpy as np

import grammar as g
import kushites
import nile as n
import ptolemies
import rome
import things as t
from eyecandy import S_, P, market, prop, stall, turned
from kit import X, Y, Z, shade_of, vec
from works import look, work

OAK, PALE, DARK, GREY = (.46, .35, .25), (.70, .54, .36), (.32, .24, .17), (.56, .50, .42)
STONE, LIME, SAND, MARBLE, GRANITE = (.66, .65, .61), (.86, .81, .70), (.88, .74, .52), (.93, .91, .87), (.62, .44, .38)
GOLD, BRONZE, IRON, LINEN, ROPE = t.GOLD, t.BRONZE, t.IRON, t.LINEN, (.78, .66, .44)


def moved(s, first, f):
    """Bends or turns everything drawn since `first`."""
    for i in range(first, len(s.points)):
        s.points[i] = f(s.points[i])


def tilted(s, draw, axis="x", angle=90.0, at=(0, 0, 0), turn=0.0):
    """Draws something and lays it over."""
    first = len(s.points)
    draw()
    c, q, e, f = math.cos(math.radians(angle)), math.sin(math.radians(angle)), math.cos(math.radians(turn)), math.sin(math.radians(turn))
    def move(p):
        x, y, z = (p[0], p[1] * c - p[2] * q, p[1] * q + p[2] * c) if axis == "x" else (p[0] * c + p[2] * q, p[1], p[2] * c - p[0] * q)
        return vec(x * e - y * f + at[0], x * f + y * e + at[1], z + at[2])
    moved(s, first, move)


# Palisades -----------------------------------------------------------------------------------------------------------------------------------

def stones(s, points, size=.62, wide=.75, tint=STONE, per=.8):
    """Boulders along both sides of a wall that hold its trunks."""
    if s.detail == 2: return
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        a, b = vec(ax, ay, 0), vec(bx, by, 0)
        long = float(np.linalg.norm(b - a))
        side = np.cross((b - a) / long, Z)
        m = max(1, round(long / per / (1 if s.detail == 0 else 2)))
        for q in (-1, 1):
            for i in range(m):
                k = size * s.chance(.6, 1.2) * (1 if s.detail == 0 else 1.5)
                p = a + (b - a) * (i + s.chance(.1, .9)) / m + side * q * (wide + s.chance(-.12, .25))
                s.use("fixed", shade_of(tint, s.chance(.80, 1.12))), s.ball(p + Z * k * .28, k, "rock", .20, s.segments(8, 6, 4), .72)


def row(s, points, high=6.0, r=.36, tint=OAK, rocks=True, wild=.12):
    for a, b in zip(points, points[1:]): t.palisade(s, a, b, high, r, tint, True, True, wild)
    if rocks: stones(s, points)


def curve(s):
    pts = [(-1.35 + 1.9 * (y / 5.0) ** 2, y) for y in np.linspace(-4.9, 4.9, 6)]
    row(s, pts)


def frame(s, w, d, z0, z1, r=.26, tint=OAK, lean=0.0, cross=True):
    """Four posts with braces."""
    c = [vec(x * w / 2, y * d / 2, z0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    e = [vec(x * (w / 2 - lean), y * (d / 2 - lean), z1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    s.use("fixed", tint)
    for a, b in zip(c, e): s.pole(a, b, r, r * .85, "bark", s.segments(8, 6, 4))
    if cross and s.detail < 2:
        for i in range(4):
            j = (i + 1) % 4
            lo, hi = lambda k, f: c[k] + (e[k] - c[k]) * f, None
            for f0, f1 in ((.12, .50), (.52, .90)):
                s.use("fixed", shade_of(tint, s.chance(.85, 1.1))), s.pole(lo(i, f0), lo(j, f1), r * .48, r * .44, "bark", s.segments(6, 4, 3)), s.pole(lo(j, f0), lo(i, f1), r * .48, r * .44, "bark", s.segments(6, 4, 3))
            s.pole(lo(i, .51), lo(j, .51), r * .5, r * .5, "bark", s.segments(6, 4, 3))


def deck(s, w, d, z, tint=PALE, thick=.16):
    m = max(2, round(w / .55))
    for i in range(m):
        s.use("fixed", shade_of(tint, s.chance(.82, 1.08))), s.block(-w / 2 + i * w / m, -w / 2 + (i + .96) * w / m, -d / 2 - s.chance(0, .12), d / 2 + s.chance(0, .12), z, z + thick, "planks", "TBNESW")


def parapet(s, w, d, z, high=1.5, tint=OAK, sharp=True, gap=()):
    for k, (a, b) in enumerate((((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)), ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2)))):
        if k not in gap: t.palisade(s, a, b, high, .17, tint, sharp, True, .08, z + .5)


def post_tower(s, w=4.4, floor=6.6, high=8.3, base=True):
    """The square post between two pieces of a palisade."""
    row(s, [(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2), (-w / 2, -w / 2)], high - .3, .34, OAK, True, .06)
    s.use("fixed", PALE)
    with s.here(0, 0, 0): deck(s, w - .5, w - .5, floor)
    with s.here(0, 0, floor): s.flag(vec(w * .3, w * .3, 0), 5.0, (2.1, 1.3), 0)


def watchtower(s, w=4.2, floor=6.6, top=10.0, roof=True, rough=False):
    frame(s, w, w, -.6, floor, .28, OAK, .25)
    with s.here(0, 0, 0): deck(s, w + .5, w + .5, floor)
    parapet(s, w + .3, w + .3, floor, 1.55)
    if roof:
        s.use("fixed", OAK)
        for x in (-1, 1):
            for y in (-1, 1): s.pole(vec(x * w * .44, y * w * .44, floor), vec(x * w * .44, y * w * .44, top - 1.0), .13, .12, "bark", s.segments(6, 4, 3))
        s.use("fixed", (.74, .60, .38)), s.hip_roof(-w * .5, w * .5, -w * .5, w * .5, top - 1.1, 1.9, "thatch", .55, .28)
    with s.here(-w * .30, -w / 2 - .5, 0, 0, 1): t.ladder(s, floor + .7, .95, 1.1)
    stones(s, [(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2), (-w / 2, -w / 2)], .55, .1, per=1.5)
    s.flag(vec(w * .38, w * .38, floor), top - floor + 2.2, (2.0, 1.25), 0)


def block_house(s):
    """The large wooden tower in a palisade: a closed base, above it an open floor with a roof."""
    w, d = 9.0, 7.6
    row(s, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2), (-w / 2, -d / 2)], 7.4, .38, OAK, True, .03)
    deck(s, w - .4, d - .4, 6.6)
    with s.here(0, 0, 0): parapet(s, w + .5, d + .5, 6.2, 1.9)
    s.use("fixed", OAK)
    for x in (-1, 0, 1):
        for y in (-1, 1): s.pole(vec(x * (w / 2 - .4), y * (d / 2 - .4), 6.6), vec(x * (w / 2 - .4), y * (d / 2 - .4), 11.2), .19, .17, "bark", s.segments(7, 5, 3))
    s.use("fixed", (.72, .58, .37)), s.hip_roof(-w / 2 + .1, w / 2 - .1, -d / 2 + .1, d / 2 - .1, 11.0, 3.4, "thatch", .9, .40)
    for k in (-1, 1): s.flag(vec(k * w * .52, -d * .52, 6.2), 6.4, (2.2, 1.4), 0)
    g.drape(s, 0, -d / 2 - .55, 5.9, 0, 1.6, 3.2)


def lookout(s):
    """A tall narrow lookout."""
    frame(s, 4.6, 4.6, -.6, 10.6, .30, OAK, .7)
    row(s, [(-2.9, -2.9), (2.9, -2.9), (2.9, 2.9), (-2.9, 2.9), (-2.9, -2.9)], 3.6, .30, OAK, True)
    deck(s, 4.0, 4.0, 10.6), parapet(s, 3.9, 3.9, 10.6, 1.5)
    s.use("fixed", OAK)
    for x in (-1, 1):
        for y in (-1, 1): s.pole(vec(x * 1.7, y * 1.7, 10.6), vec(x * 1.7, y * 1.7, 13.6), .12, .11, "bark", s.segments(6, 4, 3))
    s.use("fixed", (.74, .60, .38)), s.hip_roof(-1.8, 1.8, -1.8, 1.8, 13.4, 1.6, "thatch", .6, .28)
    for k in (-1, 1): g.drape(s, k * .9, -2.35, 10.4, 0, 1.1, 3.0)
    with s.here(0, 2.2, 0, 180): t.ladder(s, 11.2, .95, 1.6)
    s.flag(vec(1.5, 1.5, 13.0), 4.6, (2.1, 1.3), 0)


def gate(s, w=15.0):
    """A gate in the palisade: two posts, a beam with a walk, and leaves that swing."""
    side = 3.4
    for k in (-1, 1): row(s, [(k * w / 2, 0), (k * (w / 2 - side), 0)], 6.2, .36)
    s.use("fixed", OAK)
    for k in (-1, 1): s.pole(vec(k * (w / 2 - side), 0, -.6), vec(k * (w / 2 - side), 0, 8.0), .48, .42, "bark", s.segments(10, 7, 4))
    for z, r in ((6.9, .30), (7.5, .26)): s.pole(vec(-w / 2 + side - .9, 0, z), vec(w / 2 - side + .9, 0, z), r, r, "bark", s.segments(9, 6, 4), (True, True))
    q = w / 2 - side - .45
    g.leaves_of_gate(s, -q, q, 0, .15, 6.3, "planks", (.50, .37, .25))
    if s.detail < 2:
        with s.here(0, -.36, 7.2, 0, 1.6): t.shield(s, "round", 15)
        for k in (-1, 1):
            with s.here(k * (w / 2 - side), -.5, 6.2, 0, 1.3): kushites.skull(s)
    for k in (-1, 1): s.flag(vec(k * (w / 2 - side), 0, 7.6), 4.2, (2.1, 1.3), 0)


def spikes(s, long=11.0, high=2.0, r=.13, gap=.75, both=True, cross=True):
    """Pointed poles that lean outwards, along y."""
    m = round(long / gap / (1 if s.detail == 0 else 1.6 if s.detail == 1 else 3))
    for i in range(m):
        y = -long / 2 + (i + .5) * long / m
        q = (1 if i % 2 else -1) if both else 1
        a, b = vec(-q * high * .55, y + s.chance(-.1, .1), -.35), vec(q * high * .75, y + s.chance(-.1, .1), high * s.chance(.88, 1.06))
        c = a + (b - a) * .86
        s.use("fixed", shade_of(OAK, s.chance(.8, 1.12))), s.pole(a, c, r, r * .92, "bark", s.segments(7, 5, 3))
        s.use("fixed", (.84, .68, .46)), s.pole(c, b, r * .92, .015, "wood", s.segments(7, 5, 3))
    if cross:
        s.use("fixed", OAK), s.pole(vec(0, -long / 2, high * .42), vec(0, long / 2, high * .42), r * .95, r * .85, "bark", s.segments(7, 5, 3))


def one_spike(s):
    a, b = vec(-1.7, 0, -.6), vec(2.0, 0, 4.0)
    c = a + (b - a) * .88
    s.use("fixed", OAK), s.pole(a, c, .24, .21, "bark", s.segments(9, 6, 4)), s.use("fixed", (.84, .68, .46)), s.pole(c, b, .21, .02, "wood", s.segments(9, 6, 4))
    s.use("fixed", shade_of(OAK, .9)), s.pole(vec(1.0, 0, -.5), vec(.6, 0, 2.6), .15, .13, "bark", s.segments(7, 5, 3))


SP = "props/special/"
def pal(name, *v, **o): prop(SP + name, v, free=False, folder="palisades", **o)
pal("palisade_rocks_long", row, [(-7.5, 0), (7.5, 0)]), pal("palisade_rocks_medium", row, [(-5, 0), (5, 0)]), pal("palisade_rocks_short", row, [(-2.5, 0), (2.5, 0)])
pal("palisade_rocks_straight", row, [(0, -5.6), (0, 5.6)]), pal("palisade_rocks_end", row, [(0, -.5), (0, 3.0)]), pal("palisade_rocks_curve", curve)
pal("palisade_rocks_gate", gate), pal("palisade_rocks_tower", post_tower), pal("palisade_rocks_watchtower", watchtower), pal("palisade_rocks_fort", block_house), pal("palisade_rocks_outpost", lookout)
pal("palisade_small_spikes", spikes), pal("palisade_tall_spikes", spikes, 12.2, 4.3, .19, .95), pal("palisade_angle_spike", one_spike)
prop(S_ + "britons/outpost_palisade", (row, [(-5.2, -4.9), (0, -5.3), (5.2, -4.9), (5.5, 0), (5.2, 4.9), (0, 5.3), (-5.2, 4.9), (-5.5, 0), (-5.2, -4.9)], 4.4, .32), free=False)


# Walls around fields -------------------------------------------------------------------------------------------------------------------------------

def dry_wall(s, long, high=2.2, thick=.85, tint=LIME, along="x"):
    """A low wall of stones laid without mortar, with stones on edge along its top."""
    a = 0 if along == "x" else 90
    with s.here(0, 0, 0, a):
        m = max(1, round(long / 1.7)) if s.detail < 2 else 1
        tops = [high * s.chance(.80, .92) for _ in range(m + 1)]
        for i in range(m):
            x0, x1 = -long / 2 + long * i / m, -long / 2 + long * (i + 1) / m
            s.use("fixed", tint), s.hexa([(x0, -thick / 2, -.8), (x1, -thick / 2, -.8), (x1, thick / 2, -.8), (x0, thick / 2, -.8)], [(x0, -thick * .36, tops[i]), (x1, -thick * .36, tops[i + 1]), (x1, thick * .36, tops[i + 1]), (x0, thick * .36, tops[i])], "drywall", "TSN" + ("W" if i == 0 else "") + ("E" if i == m - 1 else ""))
        if s.detail < 2:
            x = -long / 2
            while x < long / 2 - .1:
                w = s.chance(.34, .72) * (1 if s.detail == 0 else 2)
                z = np.interp(x + w / 2, np.linspace(-long / 2, long / 2, m + 1), tops)
                with s.here(x + w / 2, s.chance(-.05, .05), z - .05, s.chance(-9, 9)): s.use("fixed", shade_of(tint, s.chance(.80, 1.10))), s.block(-w / 2 + .015, w / 2 - .015, -thick * .42, thick * .42, 0, s.chance(.24, .42), "stone", bevel=.05 if s.detail == 0 else 0)
                x += w
            for i in range(round(long / 2.2)):
                with s.here(s.chance(-.48, .48) * long, s.chance(.5, 1.0) * (1 if s.chance() > .5 else -1), 0): s.use("fixed", shade_of(tint, .95)), s.ball(vec(0, 0, .08), s.chance(.18, .34), "rock", .22, s.segments(7, 5, 4), .7)


def boulder_wall(s, long, high=2.3, tint=STONE):
    """Rounded stones heaped to a wall."""
    layers = ((.60, .0, 1.35), (.52, .78, 1.15), (.42, 1.42, 1.0)) if s.detail < 2 else ((1.0, .2, 2.2),)
    for size, z, step in layers:
        m = max(1, round(long / step / (1 if s.detail == 0 else 1.5)))
        for i in range(m):
            for q in ((-1, 1) if z < 1 and s.detail < 2 else (0,)):
                k = size * s.chance(.82, 1.18) * (1 if s.detail == 0 else 1.35)
                s.use("fixed", shade_of(tint, s.chance(.80, 1.12))), s.ball(vec(-long / 2 + (i + .5 + s.chance(-.2, .2)) * long / m, q * .34 + s.chance(-.08, .08), z + k * .55), k * vec(1.15, .9, 1)[0], "rock", .18, s.segments(9, 7, 4), .82)


def stub(s, rock):
    boulder_wall(s, 2.0, 2.4) if rock else (dry_wall(s, 2.0, 2.4, 1.9), None)


for name, long in (("long", 20.0), ("medium", 10.2), ("short", 5.2)):
    prop(P + "fence_stone_" + name, (dry_wall, long), free=False), prop(P + "fence_rock_" + name, (boulder_wall, long), free=False)
prop(P + "fence_stone_stub", (stub, False), free=False), prop(P + "fence_rock_stub", (stub, True), free=False)
prop(P + "fence_stone_medit", (dry_wall, 10.4, 2.0, .9, (.90, .84, .70), "y"), free=False)
for name, long in (("long", 13.0), ("short", 6.5)):
    prop("temp/fence_wood_" + name + "_a", (lambda s, k=long: t.fence(s, (0, -k / 2), (0, k / 2), 2.0, GREY, 3, 2.15),), free=False)


# Columns, obelisks, standing stones ------------------------------------------------------------------------------------------------------------------

def lone_column(s, order="doric", high=9.2, r=.92, broken=0.0, tint=LIME):
    """A column on its slab; `broken`: how much of it is missing."""
    s.use("fixed", tint), s.block(-r * 1.25, r * 1.25, -r * 1.25, r * 1.25, -.4, .22, "stone", bevel=.05)
    if not broken:
        s.column((0, 0, .22), high - .2, r, order, tint)
        return
    k = s.segments(20, 12, 7)
    top = high * (1 - broken)
    s.lathe(vec(0, 0, .2), [(r, 0), (r * .97, top * .5), (r * .93, top - .3)], "stone", k, shape=(lambda i, a: 1 - (.05 if round(a / (2 * math.pi) * k) % 2 else 0)) if s.detail == 0 else None)
    edge = [vec(math.cos(a) * r * .93, math.sin(a) * r * .93, top - .1 + s.chance(-.35, .45)) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)]
    base = [vec(math.cos(a) * r * .93, math.sin(a) * r * .93, top - .3) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)]
    m = vec(0, 0, top - .1)
    for i in range(k):
        j = (i + 1) % k
        s.poly([base[i], base[j], edge[j], edge[i]], "stone"), s.poly([m, edge[i], edge[j]], "rock")


def drum(s, r=.92, h=1.7, tint=LIME):
    k = s.segments(20, 10, 6)
    s.use("fixed", tint), s.lathe(vec(0, 0, 0), [(.02, 0), (r, .02), (r * .98, h - .02), (.02, h)], "stone", k, shape=(lambda i, a: 1 - (.05 if round(a / (2 * math.pi) * k) % 2 else 0)) if s.detail == 0 else None)


def fallen(s, kind):
    """Drums of a column that lie in the grass."""
    if kind == 0:
        lone_column(s, broken=.62)
        for i, (y, turn, z) in enumerate(((2.6, 12, .75), (5.0, -14, .70), (7.4, 25, .62))): tilted(s, lambda: drum(s, .90 - .04 * i, 2.0), "x", 86 + 4 * i, (.2 * i - .2, y - 2.6, z), turn)
    elif kind == 1:
        for i in range(5): tilted(s, lambda: drum(s, .92 - .03 * i, 2.1), "x", 90, (.10 * (i % 2) - .05, 5.4 - i * 2.25, .74 - .03 * i), s.chance(-5, 5))
        tilted(s, lambda: s.column((0, 0, 0), 1.2, .78, "doric", LIME), "x", 82, (.2, -5.6, .55), 20)
    elif kind == 2:
        for i in range(4): tilted(s, lambda: drum(s, .88, 2.4), "x", 90, (s.chance(-.5, .5), 4.4 - i * 2.9, .55), s.chance(-25, 25))
        with s.here(.3, -5.2, 0, 30): s.use("fixed", LIME), s.block(-1.0, 1.0, -.9, .9, -.2, .5, "stone", bevel=.05)
    elif kind == 3: lone_column(s, broken=.58)
    elif kind == 4: tilted(s, lambda: drum(s, .74, 1.4), "x", 90, (0, .7, .68), 0)
    else: drum(s, .78, 1.4)


def drapery(s, w, h, y=-.05):
    s.use("player"), s.cloth(vec(-w / 2, y, h), X, w, h * .9, 8)


def standing(s, kind):
    """A rough stone set up long ago."""
    w, d, h = ((1.1, .75, 3.9), (.9, .8, 3.2), (.85, .7, 3.1), (1.0, .9, 3.0), (.7, 1.0, 3.2))[kind]
    m = s.segments(9, 7, 5)
    rows = []
    for i, z in enumerate(np.linspace(-.6, h, s.segments(7, 5, 3))):
        f = max(z, 0) / h
        k = (1.05 - .30 * f - .35 * max(0, f - .8) / .2) * s.chance(.94, 1.06)
        rows.append([vec(math.cos(a) * w * k * s.chance(.88, 1.08) + .18 * f * (kind - 2) * .5, math.sin(a) * d * k * s.chance(.88, 1.08), z + .25 * math.sin(a + kind) * f) for a in np.linspace(0, 2 * math.pi, m, endpoint=False)])
    s.use("fixed", (.62, .61, .58))
    for a, b in zip(rows, rows[1:]):
        for i in range(m):
            j = (i + 1) % m
            s.poly([a[i], a[j], b[j], b[i]], "rock_sharp")
    s.poly(rows[-1], "moss")
    if s.detail < 2:
        for i in range(5):
            a = s.chance(0, 6.3)
            s.use("fixed", (.58, .57, .54)), s.ball(vec(math.cos(a) * w * 1.3, math.sin(a) * d * 1.4, .05), s.chance(.16, .34), "rock", .2, 6, .7)


prop(P + "column_doric", (lone_column,), free=False), prop(P + "column_doric_fallen", (fallen, 0), (fallen, 1), (fallen, 2)), prop(P + "column_doric_fallen_b", (fallen, 3), (fallen, 4), (fallen, 5))
prop(P + "column_roman", (lone_column, "corinthian", 15.2, .95, 0, MARBLE), (lone_column, "ionic", 15.2, .92, 0, LIME), (lone_column, "corinthian", 15.2, .95, 0, (.80, .58, .50)), (lone_column, "corinthian", 15.2, .95, .35, MARBLE), free=False)
prop(P + "obelisk", (t.obelisk, 18.6, 2.4), free=False), prop(P + "obelisk_b", (t.obelisk, 18.6, 2.4, (.84, .70, .52)), free=False), prop(P + "obelisk_03", (t.obelisk, 15.3, 2.2, GRANITE), free=False), prop(P + "obelisk_04", (t.obelisk, 13.0, 1.7, (.86, .72, .52)), free=False)
prop(P + "standing_stones", *[(standing, i) for i in range(5)], spread=.12)


# Statues --------------------------------------------------------------------------------------------------------------------------------------------------

EGYPT_KING = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "skirt.wrap", "feet.bare")


def on_base(s, pieces, clip, size, high, tint, strip, base, w=2.2, when=.1):
    h = t.pedestal(s, w, None, high, base, "marble" if base[0] > .9 else "stone")
    with s.here(0, 0, h): t.person(s, pieces, clip, when, size, tint, strip)


def king(s, walking=False, woman=False, tint=(.40, .38, .38)):
    """A pharaoh of dark stone who stands or strides, with his headcloth."""
    h = t.pedestal(s, 2.4, 2.7, 1.9, SAND)
    s.use("fixed", shade_of(tint, .95)), s.block(-.42, .42, .55, .95, h, h + 6.6, "stone", bevel=.04)
    with s.here(0, 0, h):
        body = 1.72
        s.use("fixed", tint)
        k = s.segments(10, 7, 4)
        for q in (-1, 1):
            step = -.55 if walking and q < 0 else .12
            s.sweep([vec(q * .30, step - .02, .05), vec(q * .31, step * .7, 1.2), vec(q * .30, step * .25, 2.5), vec(q * .27, .08, 3.3)], [.17, .25, .30, .40], "stone", k)
            s.hexa([(q * .30 - .19, step - .62, 0), (q * .30 + .19, step - .62, 0), (q * .30 + .19, step + .26, 0), (q * .30 - .19, step + .26, 0)], [(q * .30 - .15, step - .55, .18), (q * .30 + .15, step - .55, .18), (q * .30 + .15, step + .24, .36), (q * .30 - .15, step + .24, .36)], "stone", "TNESW")
            s.sweep([vec(q * .92, .12, 4.95), vec(q * 1.02, .12, 4.0), vec(q * .98, .0, 3.1), vec(q * .90, -.06, 2.7)], [.24, .22, .17, .15], "stone", k)
            s.ball(vec(q * .89, -.07, 2.58), .19, "stone", 0, k)
        s.use("fixed", shade_of(tint, 1.10))
        skirt = [(.62, 2.0), (.56, 2.9), (.50, 3.45)] if not woman else [(.44, .5), (.50, 2.0), (.56, 3.0), (.46, 3.5)]
        s.lathe(vec(0, .06, 0), skirt, "relief", s.segments(14, 9, 6), shape=lambda i, a: 1 - .22 * abs(math.sin(a)))
        s.use("fixed", tint)
        s.lathe(vec(0, .10, 0), [(.48, 3.35), (.52, 3.9), (.80, 4.7), (.84, 5.05), (.50, 5.28), (.22, 5.45)], "stone", s.segments(14, 9, 6), shape=lambda i, a: 1 - .42 * abs(math.sin(a)))
        del body
        with s.here(0, .10, 5.75): n.nemes(s, .46, tint, (shade_of(tint, 1.15), shade_of(tint, .85)), not woman, not woman)


def seated(s, woman=False, tint=(.42, .40, .40)):
    with s.here(0, 0, 0, 0, .74): n.colossus(s, 1.0, tint, None, not woman, (shade_of(tint, 1.2), shade_of(tint, .8)))


def beast(s, kind, tint=SAND, k=1.0):
    """A lying sphinx or jackal on a long base."""
    h = t.pedestal(s, 2.0 * k, 4.4 * k, 1.5, shade_of(tint, .92))
    with s.here(0, .1, h, 0, .62 * k):
        n.sphinx(s, 1.0, tint, ram=kind == "ram", base=False) if kind != "dog" else None
    if kind == "dog":
        with s.here(0, 0, h - .55): t.animal(s, "wolf", 1.25 * k, (.16, .15, .17), "stone", lying=True)
        s.use("fixed", GOLD), s.lathe(vec(0, -1.35 * k, h + 1.05), [(.34, 0), (.36, .12), (.33, .2)], "bronze", s.segments(10, 7, 5))


def bare_base(s, w=2.4, d=2.7, h=1.9, tint=SAND):
    t.pedestal(s, w, d, h, tint)


def horus(s, tint=(.52, .50, .50), base=True):
    h = t.pedestal(s, 1.3, 2.4, .9, SAND) if base else 0
    with s.here(0, 0, h, 0, .62): ptolemies.falcon(s, tint)


def ram_statue(s, kind="ram", base=True):
    h = t.pedestal(s, 1.1, 2.6, 1.6, SAND) if base else 0
    with s.here(0, 0, h, 0, .44 if kind == "ram" else 1): n.sphinx(s, 1.0, SAND, ram=True, base=False) if kind == "ram" else t.animal(s, "lion", .52, SAND, "stone", lying=True)


def aphrodite(s, size=1.0, tint=MARBLE, high=1.4):
    on_base(s, t.GODDESS, "idle.civil", size, high, tint, "marble", MARBLE, 1.5 * size)


def discus(s):
    """The thrower, still half under the cloth of the workshop."""
    h = t.pedestal(s, 4.6, None, 2.4, MARBLE, "marble")
    with s.here(0, 0, h): t.person(s, t.NAKED, "ranged.sling", .30, 2.3, BRONZE, "bronze")
    veil(s, 1.7, 1.4, h, 3.6)


def veil(s, rx, ry, z, high):
    """A linen sheet that covers the lower part of a statue."""
    k = s.segments(22, 12, 6)
    s.use("fixed", LINEN)
    s.lathe(vec(0, 0, z), [(rx * 1.35, .02), (rx * 1.05, high * .30), (rx * .86, high * .72), (rx * .62, high)], "linen", k, shape=lambda i, a: (1 + .10 * math.sin(a * 9 + i)) * (1 - (1 - ry / rx) * abs(math.sin(a))))
    s.use("fixed", ROPE), s.lathe(vec(0, 0, z + high * .55), [(rx * .98, 0), (rx * .98, .12)], "rope", k)


def poseidon(s):
    h = t.pedestal(s, 3.0, 9.0, 2.2, MARBLE, "marble")
    with s.here(0, 0, h): t.person(s, t.NAKED, "ranged.javelin", .30, 2.4, BRONZE, "bronze")
    a, b = vec(1.3, 5.6, h + 7.0), vec(1.3, -6.4, h + 7.4)
    s.use("fixed", BRONZE), s.pole(a, b, .12, .10, "bronze", s.segments(8, 6, 4))
    for q in (-.6, 0, .6): s.sweep([b, b + vec(q, -.4, 0), b + vec(q, -1.6, 0)], [.10, .09, .02], "bronze", s.segments(6, 5, 3))
    veil(s, 1.6, 1.3, h, 3.4)


def apollo(s):
    """The god of Daphne in gold with his lyre on a painted base."""
    h = t.pedestal(s, 5.6, None, 4.6, MARBLE, "marble", "battle")
    with s.here(0, 0, h):
        t.person(s, t.GODDESS, "idle.civil", .1, 2.9, GOLD, "bronze")
        with s.here(1.7, -.6, 5.2):
            s.use("fixed", (.94, .90, .80))
            for q in (-1, 1): s.sweep([vec(q * .3, 0, 0), vec(q * .75, 0, .7), vec(q * .55, 0, 1.5), vec(q * .75, 0, 2.0)], [.14, .12, .09, .06], "stone", s.segments(7, 5, 4))
            s.bar(vec(-.75, 0, 1.75), vec(.75, 0, 1.75), .10, .10, "bronze"), s.ball(vec(0, 0, -.1), .45, "bronze", 0, 8, .8)


def isis(s):
    h = t.pedestal(s, 5.4, None, 3.6, SAND)
    with s.here(0, 0, h - 1.9, 0, 1.75): king(s, False, True, (.74, .60, .34))
    for k in (-1, 1):
        with s.here(k * 2.0, -2.0, h): t.brazier(s, 1.7)


def wolf(s):
    """The she-wolf of the Capitol with the twins."""
    h = t.pedestal(s, 11.5, 5.4, 3.4, MARBLE, "marble", "laurel")
    with s.here(0, 0, h, 90, 2.6): t.animal(s, "wolf", 1.25, (.36, .42, .34), "bronze")
    for k in (-1, 1):
        with s.here(k * 1.5, -.4, h, 90 * k, .62): t.person(s, t.NAKED, "idle.civil", .3 + .2 * k, 1.0, (.42, .46, .36), "bronze")


def lamassu(s, ruined=True):
    """A winged bull with the head of a man."""
    tint = (.80, .74, .64)
    s.use("fixed", shade_of(tint, .9)), s.block(-1.15, 1.15, -2.6, 2.9, -.5, .7, "stone", bevel=.05)
    with s.here(0, .1, .7): t.animal(s, "bull", 1.05, tint, "stone")
    with s.here(0, -2.15, 4.3): n.nemes(s, .52, tint, (shade_of(tint, 1.1), shade_of(tint, .85)), False, True)
    s.use("fixed", shade_of(tint, 1.04)), s.lathe(vec(0, -2.1, 4.75), [(.50, 0), (.52, .75), (.56, .80), (.50, .85)], "rosettes", s.segments(14, 9, 6))
    for q in (-1, 1):
        for i in range(s.segments(8, 5, 2)):
            k = i / max(1, s.segments(8, 5, 2) - 1)
            a = vec(q * .72, -1.3 + .8 * k, 2.6 + .5 * k)
            b = a + vec(q * .25, 2.7 - .5 * k, 2.6 - 2.2 * k)
            s.use("fixed", shade_of(tint, .94 + .1 * (i % 2)))
            w = vec(0, .12, -.42)
            s.poly([a, a + w, b + w * .5, b] if q < 0 else [b, b + w * .5, a + w, a], "relief"), s.poly([b, b + w * .5, a + w, a] if q < 0 else [a, a + w, b + w * .5, b], "relief")
    if ruined and s.detail < 2:
        for i in range(7):
            a = s.chance(0, 6.3)
            s.use("fixed", shade_of(tint, .92)), s.ball(vec(math.cos(a) * 2.0, math.sin(a) * 3.2, .1), s.chance(.18, .45), "rock", .22, 6, .75)


def roman_figure(s, kind):
    if kind == 2:
        return t.rider(s, 1.35, 3.2, BRONZE, "bronze", MARBLE)
    on_base(s, (t.ORATOR, t.WARRIOR, None, t.GODDESS, t.HERO)[kind], ("idle.civil", "idle.spear", "", "idle.civil", "idle.spear")[kind], 1.55, 3.1, (MARBLE, BRONZE, None, MARBLE, BRONZE)[kind], ("marble", "bronze", "", "marble", "bronze")[kind], LIME)


def bull(s, lying=False):
    h = t.pedestal(s, 1.8, 4.6, .8, LIME)
    with s.here(0, 0, h): t.animal(s, "bull", .78, (.82, .72, .54), "stone", lying=lying)


def line_of(s, count, step, f, *arguments):
    for i in range(count):
        with s.here((i - (count - 1) / 2) * step, 0): f(s, *arguments)


prop(P + "statues_ptol", (king,), (king, True), (king, True, True), (seated,), (seated, True), (beast, "sphinx"), (beast, "dog"), free=False)
prop(P + "statues_kush", (king, False, False, (.20, .19, .20)), (king, True, False, (.20, .19, .20)), (king, True, True, (.20, .19, .20)), (seated, False, (.24, .22, .23)), (seated, True, (.24, .22, .23)), free=False)
for name, v in (("sphynx", (bare_base, 2.2, 4.4, 1.5)), ("dog", (bare_base, 2.2, 4.4, 1.5)), ("sit_female", (bare_base, 1.5, 3.0, 1.2)), ("sit_male", (bare_base, 1.5, 3.0, 1.2)), ("walking_male", (bare_base,)), ("walking_female", (bare_base,)), ("standing_male", (bare_base,)), ("standing_female", (bare_base,))):
    prop(P + f"ptol_statues_{name}_base", v, free=False)
prop(P + "statues_roman", *[(roman_figure, i) for i in range(5)], free=False)
prop(P + "statue_aphrodite_small", (aphrodite, 1.25, MARBLE, 1.3), free=False), prop(P + "statue_aphrodite_huge", (aphrodite, 3.1, MARBLE, 2.0), free=False)
prop(P + "statue_discobolus_covered", (discus,), free=False), prop(P + "statue_poseidon_covered", (poseidon,), free=False)
prop("structures/seleucids/cult_statue", (apollo,), free=False), prop("structures/ptolemies/statue_isis", (isis,), free=False), prop("structures/romans/cult_statue_pedestal", (wolf,), free=False), prop("structures/persians/lamassu_ruin", (lamassu,), free=False)
prop(S_ + "kushites/statue_bird", (horus,), free=False), prop(S_ + "kushites/statue_ram", (ram_statue, "ram", False), free=False), prop(S_ + "kushites/statue_pedestal_rectangular", (ram_statue,), free=False), prop(S_ + "kushites/statue_pedestal_rectangular_lion", (ram_statue, "lion"), free=False), prop(S_ + "kushites/statue_lion", (ram_statue, "lion", False), free=False)
prop(S_ + "kushites/civic_centre_lion_statues", (line_of, 6, 4.8, ram_statue, "lion"), free=False), prop(S_ + "ptolemies/edfu_statues", (line_of, 2, 7.0, horus), free=False)
prop(S_ + "iberians/iber_bull_statue", (bull,), free=False)


# Ruins and buildings without a people -----------------------------------------------------------------------------------------------------------------------

def egypt_pyramid(s, w, courses=44, top=True):
    """A great pyramid: courses of limestone, the smooth casing left at the tip."""
    h = w * .636
    m = courses if s.detail == 0 else courses // 2 if s.detail == 1 else 1
    if s.detail == 2:
        s.use("fixed", (.86, .74, .54)), s.hexa([(-w / 2, -w / 2, -1), (w / 2, -w / 2, -1), (w / 2, w / 2, -1), (-w / 2, w / 2, -1)], [(-.1, -.1, h), (.1, -.1, h), (.1, .1, h), (-.1, .1, h)], "ashlar", "NESW", split=2)
        return
    for i in range(m):
        f0, f1 = i / m, (i + 1) / m
        q = w / 2 * (1 - f0) + .05
        smooth = top and f0 > .78
        q1 = w / 2 * (1 - f1) if smooth else q - .06
        s.use("fixed", (.95, .90, .80) if smooth else shade_of((.86, .73, .52), s.chance(.90, 1.08)))
        s.hexa([(-q, -q, h * f0 - (1 if i == 0 else 0)), (q, -q, h * f0 - (1 if i == 0 else 0)), (q, q, h * f0 - (1 if i == 0 else 0)), (-q, q, h * f0 - (1 if i == 0 else 0))], [(-q1, -q1, h * f1), (q1, -q1, h * f1), (q1, q1, h * f1), (-q1, q1, h * f1)], "plaster_worn" if smooth else "ashlar", "TNESW", split=max(1, round(q / 5)))
    s.use("fixed", GOLD), s.lathe(vec(0, 0, h - .9), [(1.2, 0), (.02, 1.2)], "bronze", 4, start=math.pi / 4)
    for i in range(26 if s.detail == 0 else 10):     # fallen stones at its foot
        a = s.chance(-w / 2, w / 2)
        k, side = s.chance(.5, 1.2), i % 4
        x, y = ((a, -w / 2 - 1.2), (w / 2 + 1.2, a), (a, w / 2 + 1.2), (-w / 2 - 1.2, a))[side]
        with s.here(x, y, 0, s.chance(0, 90)): s.use("fixed", shade_of((.86, .73, .52), s.chance(.85, 1.05))), s.block(-k, k, -k * .7, k * .7, -.4, k * .9, "stone", bevel=.08)
    with s.here(0, -w / 2 - .3, 0):                  # the entrance
        s.use("fixed", SAND), s.block(-2.6, 2.6, -1.6, 3, -.5, 3.6, "ashlar_fine"), s.block(-1.0, 1.0, -1.7, -1.55, 0, 2.5, "dark", "S")
        for k in (-1, 1):
            with s.here(k * 4.6, -3.0, 0, 0, .85): n.sphinx(s, 1.0, SAND)


def ruin(s, w, d, high=3.2, tint=(.84, .74, .56), rooms=1):
    """The first courses of a house that was never finished or has fallen in."""
    s.use("fixed", (.70, .60, .44)), g.floor(s, -w / 2, w / 2, -d / 2, d / 2, "paving", (.80, .72, .58)) if s.detail < 2 else None
    def wall(a, b):
        a, b = vec(*a, 0), vec(*b, 0)
        long = float(np.linalg.norm(b - a))
        m = max(1, round(long / 1.5)) if s.detail < 2 else 1
        way = (b - a) / long
        side = np.cross(way, Z) * .38
        tops = [max(.35, high * s.chance(.25, 1.0)) for _ in range(m + 1)]
        for i in range(m):
            p, q = a + way * long * i / m, a + way * long * (i + 1) / m
            top = tops[i]
            s.use("fixed", shade_of(tint, s.chance(.92, 1.05)))
            o = [p + side, q + side, q - side, p - side]
            s.hexa([(*v[:2], -.6) for v in o], [(*v[:2], top) for v in o], "ashlar", "TNESW", cap_strip="rubble")
    e, f = w / 2 - .4, d / 2 - .4
    wall((-e, -f), (-1.3, -f)), wall((1.3, -f), (e, -f)), wall((e, -f), (e, f)), wall((e, f), (-e, f)), wall((-e, f), (-e, -f))
    if rooms: wall((-e, .1 * d), (e * .3, .1 * d))
    if rooms > 1: wall((e * .1, .1 * d), (e * .1, f))
    with s.here(e * .45, -f * .3, 0, 20, 1.2): t.blocks(s, 5, .8, tint, "stone")
    with s.here(-e * .5, f * .5, 0, 70, 1.1): t.boulders(s) if s.detail < 2 else None


def temple_ruin(s, kind=0, cranes=True):
    """A Greek temple that is still being built: steps, columns of different height, the first beams, a crane."""
    w, d, h, r = 17.0, 29.5, 8.4, .74
    top = s.crepis(-w / 2, w / 2, -d / 2, d / 2, -.4, 3, .5, .6)
    s.use("fixed", LIME), s.poly([vec(-w / 2, -d / 2, top), vec(w / 2, -d / 2, top), vec(w / 2, d / 2, top), vec(-w / 2, d / 2, top)], "paving")
    spots = [(x, y) for x in np.linspace(-w / 2 + 1.1, w / 2 - 1.1, 6) for y in (-d / 2 + 1.1, d / 2 - 1.1)] + [(x, y) for y in np.linspace(-d / 2 + 1.1, d / 2 - 1.1, 11)[1:-1] for x in (-w / 2 + 1.1, w / 2 - 1.1)]
    for i, (x, y) in enumerate(spots):
        done = {0: y > -4, 1: y > 6 or x < -5, 2: (i * 7) % 5 > 1}[kind]
        with s.here(x, y, top - .2):
            if done: s.use("fixed", LIME), s.column((0, 0, .2), h, r, "doric", LIME)
            else: lone_column(s, "doric", h, r, [.35, .55, .75, .62][i % 4], LIME)
    z = top + h
    if kind < 2:
        y0 = -3.0 if kind == 0 else 7.2
        for x in (-w / 2 + 1.1, w / 2 - 1.1): s.use("fixed", LIME), s.block(x - .8, x + .8, y0, d / 2 - .3, z, z + 1.2, "ashlar_fine", "TBNESW")
        s.block(-w / 2 + .3, w / 2 - .3, d / 2 - 1.9, d / 2 - .3, z, z + 1.2, "ashlar_fine", "TBNESW")
        s.use("fixed", (.90, .86, .76)), s.quad(vec(w / 2 - .3, d / 2 - .29, z + 1.2), vec(-w / 2 + .3, d / 2 - .29, z + 1.2), vec(-w / 2 + .3, d / 2 - .29, z + 2.3), vec(w / 2 - .3, d / 2 - .29, z + 2.3), "triglyphs", 8, 1), s.block(-w / 2 + .3, w / 2 - .3, d / 2 - 1.6, d / 2 - .3, z + 1.2, z + 2.3, "ashlar_fine", "TS")
    for k in (-1, 1): s.use("fixed", (.84, .78, .66)), s.block(k * 3.8 - .5, k * 3.8 + .5, -4.5, 9.5, top, top + (3.6 if k < 0 else 2.2), "ashlar", "TNESW")
    if cranes:
        with s.here(w / 2 + 2.4 if kind else 0, -2.0 if kind else -9.0, 0 if kind else top, 200): t.crane(s, 11.5, 6.0)
        for x, y in ((-w / 2 - 2.6, -6), (w / 2 + 2.4, 9), (-w / 2 - 2.2, 7)):
            with s.here(x, y, 0, s.chance(0, 90), 1.4): t.blocks(s, 6, .8, LIME, "stone")
        with s.here(-w / 2 - 2.0, 0): tilted(s, lambda: drum(s, r, 1.8, LIME), "x", 90, (0, .9, .7), 70)
        with s.here(-3, -d / 2 + 4, top): drum(s, r, 1.8, LIME)


def rostrum(s):
    """Tall columns with statues above the speakers' platform on the forum."""
    st = rome.CIVIC
    s.use("fixed", MARBLE), s.block(-16.6, 16.6, -4.6, 7.6, -.5, 3.0, "ashlar_fine", "TNESW", cap_strip="paving", split=4)
    s.use("fixed", (.62, .20, .16)), s.quad(vec(-16.6, -4.62, 1.2), vec(16.6, -4.62, 1.2), vec(16.6, -4.62, 2.4), vec(-16.6, -4.62, 2.4), "battle", 14, 1)
    s.use("fixed", LIME), s.steps(-3.0, 3.0, -7.9, -4.6, 0, 3.0, "S")
    for i in range(5):
        x = (i - 2) * 7.0
        with s.here(x, 3.2, 3.0):
            s.use("fixed", MARBLE), s.block(-1.0, 1.0, -1.0, 1.0, 0, 1.2, "marble", bevel=.05), s.column((0, 0, 1.2), 9.0, .62, "corinthian", ((.78, .50, .44), (.86, .84, .80))[i % 2])
            with s.here(0, 0, 10.2): t.person(s, (t.ORATOR, t.WARRIOR, t.HERO, t.WARRIOR, t.ORATOR)[i], "idle.civil" if i % 2 == 0 else "idle.spear", .1 * i, 1.15, GOLD, "bronze") if s.detail < 2 else None
    for i in range(6):                               # rams of beaten ships
        with s.here(-13 + i * 5.2, -4.6, 1.7) if abs(-13 + i * 5.2) > 3 else s.here(0, 0, -50):
            s.use("fixed", BRONZE), [s.hexa([(-.22, -1.7, z), (.22, -1.7, z), (.35, 0, z - .1), (-.35, 0, z - .1)], [(-.22, -1.7, z + .16), (.22, -1.7, z + .16), (.35, 0, z + .26), (-.35, 0, z + .26)], "bronze") for z in (-.5, -.1, .3)]


def mausoleum(s):
    """The tomb of king Maussollos: a high base with friezes, a ring of ionic columns, a stepped pyramid with a chariot."""
    w, d = 30.0, 37.0
    s.use("fixed", LIME), s.block(-18.4, 18.4, -22.4, 22.4, -.5, 1.2, "ashlar", "TNESW", cap_strip="paving", split=4)
    s.steps(-5, 5, -24.6, -22.4, 0, 1.2, "S")
    z = 1.2
    for a, b, h, band in ((0, 0, 6.6, "battle"), (1.5, 1.5, 6.0, "horses"), (2.8, 2.8, 4.6, "battle")):
        x, y = w / 2 - a, d / 2 - b
        s.use("fixed", MARBLE), s.block(-x, x, -y, y, z, z + h, "ashlar_fine", "TNESW", cap_strip="paving", split=5)
        s.block(-x - .25, x + .25, -y - .25, y + .25, z, z + .6, "stone", "TNESW")
        for (p0, p1) in g.rim(-x, x, -y, y).values(): s.use("fixed", (1, .96, .88)), s.quad(vec(*(np.array(p0) * 1.002), z + h - 1.8), vec(*(np.array(p1) * 1.002), z + h - 1.8), vec(*(np.array(p1) * 1.002), z + h - .4), vec(*(np.array(p0) * 1.002), z + h - .4), band, 12, 1)
        s.use("fixed", LIME), s.block(-x - .3, x + .3, -y - .3, y + .3, z + h - .4, z + h, "stone", "TBNESW")
        if s.detail < 2:
            for q in (-1, 1):
                for i in range(5):
                    with s.here(q * (x + .75), -y + 2 + i * (2 * y - 4) / 4, z, 90 * q): t.person(s, (t.WARRIOR, t.ORATOR, t.HERO)[i % 3], "idle.spear" if i % 3 != 1 else "idle.civil", i * .1, 1.0, MARBLE, "marble") if a == 0 else None
                for i in range(4):
                    with s.here(-x + 2 + i * (2 * x - 4) / 3, q * (y + .75), z, 0 if q < 0 else 180): t.person(s, (t.ORATOR, t.GODDESS, t.WARRIOR)[i % 3], "idle.civil", i * .1, 1.0, MARBLE, "marble") if a == 0 else None
        z += h
    x, y = 11.6, 14.6
    s.use("fixed", MARBLE), s.block(-x + 2.6, x - 2.6, -y + 2.6, y - 2.6, z, z + 9.2, "ashlar_fine", "NESW")
    for i in range(9): [s.column((-x + .6 + i * (2 * x - 1.2) / 8, q * (y - .6), z), 9.2, .55, "ionic", MARBLE) for q in (-1, 1)]
    for i in range(1, 10): [s.column((q * (x - .6), -y + .6 + i * (2 * y - 1.2) / 10, z), 9.2, .55, "ionic", MARBLE) for q in (-1, 1)]
    z += 9.2
    s.use("fixed", MARBLE), s.block(-x - .1, x + .1, -y - .1, y + .1, z, z + 1.0, "ashlar_fine", "TBNESW"), s.block(-x - .5, x + .5, -y - .5, y + .5, z + 1.0, z + 1.7, "stone", "TBNESW")
    for i in range(6 if s.detail < 2 else 0):
        for q in (-1, 1):
            with s.here(q * (x - .2), -y + 2.5 + i * (2 * y - 5) / 5, z + 1.7, 90 * q): t.animal(s, "lion", .8, (.94, .84, .56), "marble")
    z += 1.7
    m = 24 if s.detail == 0 else 12 if s.detail == 1 else 4
    for i in range(m):
        f = i / m
        a, b = 2.2 + (x - 1.6 - 2.2) * (1 - f), 3.0 + (y - 1.6 - 3.0) * (1 - f)
        s.use("fixed", shade_of(MARBLE, s.chance(.95, 1.02))), s.block(-a, a, -b, b, z + 8.4 * f, z + 8.4 * (f + 1 / m), "marble", "TNESW")
    z += 8.4
    s.use("fixed", MARBLE), s.block(-2.3, 2.3, -3.1, 3.1, z, z + 1.3, "marble", bevel=.06)
    with s.here(0, 0, z + 1.3):
        for i in range(4):
            with s.here((i - 1.5) * 1.15, -1.0, 0, 0, .8): t.animal(s, "horse", 1.0, GOLD, "bronze")
        s.use("fixed", GOLD), s.block(-1.3, 1.3, 1.2, 2.8, .8, 2.2, "bronze", "TNESWB")
        for q in (-1, 1):
            with s.here(q * 1.45, 2.0, 0, 0, 1.3): t.wheel(s, .7)
        with s.here(0, 2.0, 1.2): t.person(s, t.ORATOR, "idle.civil", .1, 1.2, GOLD, "bronze")
    for q in (-1, 1): g.drape(s, q * 6.0, -d / 2 - .1, 7.2, 0, 2.2, 5.0)
    for q in (-1, 1): s.flag(vec(q * 16.4, -21.0, 1.2), 9.0, (3.2, 1.9), 0)


def helios(s):
    """The giant of Rhodes on his white base."""
    k = s.segments(36, 20, 10)
    s.use("fixed", LIME), s.lathe(vec(0, 0, 0), [(10.8, -.5), (10.8, .7), (10.0, .7), (10.0, 1.4), (9.2, 1.4)], "stone", k), s.cap([vec(math.cos(a) * 9.3, math.sin(a) * 9.3, 1.4) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)], "paving", None, True)
    s.use("fixed", MARBLE), s.lathe(vec(0, 0, 1.4), [(7.2, 0), (7.2, .6), (6.7, .8), (6.6, 6.6), (7.1, 6.9), (7.2, 7.4), (6.4, 7.4)], "ashlar_fine", k), s.cap([vec(math.cos(a) * 6.5, math.sin(a) * 6.5, 8.8) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)], "marble", None, True)
    s.use("fixed", (1, .95, .86)), s.lathe(vec(0, 0, 4.4), [(6.66, 0), (6.64, 2.2)], "battle", k)
    with s.here(0, 0, 8.8):
        t.person(s, t.HERO, "idle.spear", .1, 7.2, (.78, .56, .34), "bronze")
        with s.here(0, -.2, 25.4):                   # rays of the sun
            s.use("fixed", GOLD)
            for i in range(9):
                a = math.radians(-80 + i * 20)
                s.pole(vec(math.sin(a) * 2.0, .2, math.cos(a) * 2.0), vec(math.sin(a) * 4.4, .3, math.cos(a) * 4.4), .26, .03, "bronze", s.segments(6, 5, 4))
    for i in range(4):
        with s.here(0, 0, 1.4, 45 + 90 * i), s.here(0, -8.4): t.brazier(s, 2.2)
    for q in (-1, 1): s.flag(vec(q * 7.6, -7.6, 1.0), 9.0, (3.2, 1.9), 0)
    with s.here(0, 0, 0): g.drape(s, 0, -7.2, 7.6, 0, 2.2, 5.0)


prop("special/pyramid", (egypt_pyramid, 60.0, 54), free=False), prop("special/pyramid_minor", (egypt_pyramid, 35.0, 34), free=False)
prop("structures/carthaginians/fndn_farmstead", (ruin, 14, 17, 3.0, (.84, .74, .56), 2), free=False), prop("structures/carthaginians/fndn_house", (ruin, 13, 13, 3.2), free=False), prop("structures/carthaginians/fndn_wooden_tower", (ruin, 7, 7, 3.6, (.80, .72, .58), 0), free=False), prop("structures/carthaginians/fndn_defense_tower", (ruin, 9, 6.4, 4.4, (.80, .72, .58), 0), free=False)
prop(P + "greek_temple_unfinished", (temple_ruin, 0), (temple_ruin, 1), (temple_ruin, 2), free=False), prop(P + "greek_temple_unfinished_columns", (temple_ruin, 2, False), free=False)
prop(P + "roman_rostrum", (rostrum,), free=False), prop("structures/global/mausoleum", (mausoleum,), free=False), prop("structures/wonders/colossus_of_rhodes_covered", (helios,), free=False)
prop(P + "sele_colonnade", (lambda s: ([lone_column(s_, "corinthian", 10.6, .58, 0, MARBLE) for s_ in (s,)], None),), free=False)


# Wrecks --------------------------------------------------------------------------------------------------------------------------------------------------

def hull(s, long, wide, high, hole=(), tint=(.50, .40, .30), planks=9, sheer=1.2, ends=(1, 1), cut=None, ram=False, stripe=None, ribs=True, deck_=False):
    """An old hull along y, bow to -y. `hole`: (from, to, from below) along -1..1 where planks are missing. `cut`: only up to this place."""
    nu = s.segments(26, 14, 7)
    k = planks if s.detail == 0 else 5 if s.detail == 1 else 3
    us = np.linspace(-1, cut if cut is not None else 1, nu)
    def at(u, v, out=0.0):
        w = wide / 2 * max(.02, 1 - abs(u) ** (3.2 if u > 0 else 2.4)) ** .62
        a = v * math.pi / 2
        x = w * max(math.sin(a), 0) ** .72 + out
        lift = sheer * (abs(u) ** 2.6) * (1.25 if u > 0 else .9)
        z = high * (1 - max(math.cos(a), 0) ** 1.15) * (1 + .1 * v) + lift * (.35 + .65 * v)
        return vec(x, u * long / 2, z)
    rng = np.random.default_rng(3)
    for q in (-1, 1):
        m = vec(q, 1, 1)
        for j in range(k):
            v0, v1 = (j / k) ** .9, ((j + 1) / k) ** .9
            band = stripe if j == k - 2 and stripe else None
            shade = .80 + .32 * rng.random()
            for i in range(nu - 1):
                u = (us[i] + us[i + 1]) / 2
                if any(a < u < b and v1 > low and rng.random() < .82 and (side == 0 or side == q) for a, b, low, side in hole): continue
                p = [at(us[i], v0) * m, at(us[i + 1], v0) * m, at(us[i + 1], v1) * m, at(us[i], v1) * m]
                p = p if q > 0 else p[::-1]
                s.use("fixed", band or shade_of(tint, shade)), s.poly(p, "wood"), s.use("fixed", shade_of(tint, shade * .62)), s.poly([v_ - vec(q * .09, 0, -.03) for v_ in p[::-1]], "wood")
    if ribs and s.detail < 2:
        for u in np.linspace(us[0] * .84, us[-1] * .88 if cut is None else us[-1] + .10, s.segments(13, 8, 4)):
            for q in (-1, 1):
                top = 1.0 + s.chance(-.12, .10)
                s.use("fixed", shade_of(tint, .72)), s.sweep([at(u, v, -.12) * vec(q, 1, 1) + Z * .05 for v in (0, .3, .6, .85, top)], [.13] * 5, "wood", 5)
            s.pole(at(u, .62) * vec(1, 1, 1), at(u, .62) * vec(-1, 1, 1), .10, .10, "wood", 5) if s.chance() < .5 else None
    keel = [at(u, 0) - Z * .10 for u in us]
    if ends[0]: keel = [at(-1, 1) + vec(0, -.7, 1.3)] + [at(-1, v) - Y * .12 for v in (.8, .4)] + keel
    if ends[1] and cut is None: keel += [at(1, v) + Y * .12 for v in (.4, .8)] + [at(1, 1) + vec(0, .9, 1.9), at(1, 1) + vec(0, .2, 2.9)]
    s.use("fixed", shade_of(tint, .8)), s.sweep(keel, [.17] * len(keel), "wood", s.segments(7, 5, 4))
    if ram:
        b = at(-1, .15)
        s.use("fixed", (.44, .58, .46)), [s.hexa([(-.18, b[1] - 2.4, b[2] + z), (.18, b[1] - 2.4, b[2] + z), (.42, b[1] + .3, b[2] + z - .1), (-.42, b[1] + .3, b[2] + z - .1)], [(-.18, b[1] - 2.4, b[2] + z + .22), (.18, b[1] - 2.4, b[2] + z + .22), (.42, b[1] + .3, b[2] + z + .3), (-.42, b[1] + .3, b[2] + z + .3)], "bronze") for z in (-.35, .05, .45)]
    if deck_ and s.detail < 2:
        for i in range(round(long * .8 / .7)):
            y = -long * .4 + i * .7
            if s.chance() < .55:
                w = at(y / long * 2, .8)[0] - .15
                s.use("fixed", shade_of(PALE, s.chance(.6, .85))), s.block(-w, w * s.chance(-.2, 1), y, y + .62, high * .72, high * .78, "planks", "TBNESW")
    return at


def wreck(s, roll=24.0, pitch=6.0, sink=1.0, turn=90.0, mast=None, sail=False, sand=True, **shape):
    """A hull that lies on its side in the sand."""
    first = len(s.points)
    hull(s, **shape)
    if mast:
        s.use("fixed", OAK), s.pole(vec(0, -.4, .3), vec(0, -.2, mast), .24, .17, "wood", s.segments(8, 6, 4))
        if sail:
            s.pole(vec(-mast * .42, -.5, mast * .86), vec(mast * .36, -.5, mast * .80), .13, .10, "wood", s.segments(6, 5, 3))
            s.use("fixed", (.84, .76, .60)), s.cloth(vec(-mast * .38, -.62, mast * .84), X, mast * .30, mast * .48, 5), s.cloth(vec(mast * .02, -.62, mast * .82), X, mast * .26, mast * .30, 4)
    a, b, c = (math.radians(v) for v in (roll, pitch, turn))
    def move(p):
        x, z = p[0] * math.cos(a) + p[2] * math.sin(a), p[2] * math.cos(a) - p[0] * math.sin(a)
        y, z = p[1] * math.cos(b) - z * math.sin(b), p[1] * math.sin(b) + z * math.cos(b)
        return vec(x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c), z - sink)
    moved(s, first, move)
    if sand and s.detail < 2:
        long = shape["long"]
        for i in range(9):                           # boards around it
            x, y = s.chance(-.55, .55) * long, s.chance(-.5, .5) * shape["wide"] * 2.0
            with s.here(*((x, y) if abs(turn) == 90 else (y, x)), .05, s.chance(0, 180)): s.use("fixed", shade_of(PALE, s.chance(.6, .9))), s.block(-1.1, 1.1, -.16, .16, -.03, .06, "wood")
        with s.here(*((long * .28, -shape["wide"] * .8) if abs(turn) == 90 else (-shape["wide"] * .8, long * .28)), 0, 40, 1.5): t.barrel(s, lying=True)
        with s.here(*((-long * .2, -shape["wide"] * .9) if abs(turn) == 90 else (-shape["wide"] * .9, -long * .2)), 0, 10, 1.4): t.vases(s, 3, 1.2, .7)


HOLED = ((-.25, .30, .35, 1), (.45, .75, .55, 0))
prop(P + "shipwreck_ram_side", (wreck, 30, 5, 1.2, 90, 9.0, dict(long=22.0, wide=5.6, high=3.4, hole=HOLED, ram=True, stripe=(.60, .24, .18), deck_=True)), free=False)
prop(P + "shipwreck_ram_bow", (wreck, 14, 12, 1.6, 90, None, dict(long=23.0, wide=5.8, high=3.4, hole=((.35, 1.0, .25, 0),), ram=True, stripe=(.28, .38, .56), deck_=True)), free=False)
prop(P + "shipwreck_argo", (wreck, 10, 7, .9, 90, 9.5, True, dict(long=23.0, wide=5.8, high=3.4, hole=((-.1, .2, .5, 1),), ram=True, stripe=(.90, .70, .30), tint=(.62, .46, .30), deck_=True)), free=False)
prop(P + "shipwreck_sail_boat", (wreck, 16, 4, .5, 0, 9.4, True, dict(long=12.6, wide=4.4, high=2.4, hole=((.0, .35, .45, 1),), stripe=(.24, .44, .52))), free=False)
prop(P + "shipwreck_sail_boat_cut", (wreck, 12, -5, .5, 0, None, dict(long=17.0, wide=5.2, high=2.8, hole=((.1, .5, .6, 0),), cut=.45, stripe=(.60, .28, .20))), free=False)
prop(P + "shipwreck_hull", (wreck, 20, 8, 2.0, 35, None, dict(long=31.0, wide=9.0, high=5.2, hole=((-.5, -.1, .3, 1), (.2, .7, .5, 0)), deck_=False)), (wreck, -16, -6, 1.8, -30, None, dict(long=27.0, wide=8.4, high=5.0, hole=((-.8, -.3, .4, 0), (.1, .4, .2, -1)), deck_=True)), free=False)


# Bridges --------------------------------------------------------------------------------------------------------------------------------------------------

def wooden_bridge(s, long=86.0, w=12.0, deep=13.0, high=1.3):
    """A long bridge on trestles; only its frame and rails, the way itself is ground."""
    m = round(long / 5.6)
    for i in range(m + 1):
        x = -long / 2 + i * long / m
        for q in (-1, 1):
            s.use("fixed", shade_of(OAK, s.chance(.85, 1.1))), s.pole(vec(x, q * (w / 2 + .9), -deep), vec(x, q * w / 2, high), .34, .28, "bark", s.segments(8, 6, 4), (False, True))
        if s.detail < 2:
            s.pole(vec(x, -w / 2 - .6, -1.3), vec(x, w / 2 + .6, -1.3), .26, .24, "bark", 6), s.pole(vec(x, -w / 2 - .5, -deep * .85), vec(x, w / 2, -2.0), .16, .15, "bark", 5), s.pole(vec(x, w / 2 + .5, -deep * .85), vec(x, -w / 2, -2.0), .16, .15, "bark", 5)
    for q in (-1, 1):
        s.use("fixed", OAK), s.bar(vec(-long / 2, q * w / 2, -.6), vec(long / 2, q * w / 2, -.6), .5, .5, "wood")
        for z in (.55, 1.1): s.use("fixed", PALE), s.bar(vec(-long / 2, q * (w / 2 + .1), z), vec(long / 2, q * (w / 2 + .1), z), .12, .20, "wood")
        if s.detail == 0:
            for i in range(m): s.use("fixed", PALE), s.pole(vec(-long / 2 + (i + .5) * long / m, q * w / 2, -.4), vec(-long / 2 + (i + .5) * long / m, q * w / 2, 1.3), .10, .09, "wood", 5)


def stone_bridge(s, long=64.0, w=4.6, deep=11.0, high=2.2):
    """The side of a stone bridge with arches and a balustrade."""
    m = 5
    step = long / m
    k = s.segments(10, 7, 4)
    for i in range(m):
        c, r = -long / 2 + (i + .5) * step, step * .36
        for q in (-1, 1):
            y = q * w / 2
            arc = [(c + r * math.cos(a), -deep * .55 + r * math.sin(a)) for a in np.linspace(math.pi, 0, k)]
            outer = [(c - step / 2, -deep), (c - r, -deep)] + arc + [(c + r, -deep), (c + step / 2, -deep)]
            s.use("fixed", LIME)
            for (x0, z0), (x1, z1) in zip(outer[1:-1], outer[2:-1]):
                if x1 > x0 + 1e-6: s.poly([vec(x0, y, z0), vec(x1, y, z1), vec(x1, y, .2), vec(x0, y, .2)][::1 if q < 0 else -1], "ashlar")
            for x0, x1 in ((c - step / 2, c - r), (c + r, c + step / 2)): s.poly([vec(x0, y, -deep), vec(x1, y, -deep), vec(x1, y, .2), vec(x0, y, .2)][::1 if q < 0 else -1], "ashlar")
        for (x0, z0), (x1, z1) in zip(arc, arc[1:]): s.use("fixed", shade_of(LIME, .85)), s.quad(vec(x0, w / 2, z0), vec(x0, -w / 2, z0), vec(x1, -w / 2, z1), vec(x1, w / 2, z1), "ashlar", 2, 1)
        for x, face in ((c - r, 1), (c + r, -1)): s.poly([vec(x, -w / 2, -deep), vec(x, w / 2, -deep), vec(x, w / 2, -deep * .55), vec(x, -w / 2, -deep * .55)][::face], "ashlar")
    for q in (-1, 1): s.use("fixed", shade_of(LIME, 1.06)), s.block(-long / 2, long / 2, q * w / 2 - .35, q * w / 2 + .35, .1, .55, "stone", "TBNESW", split=6), s.block(-long / 2, long / 2, q * w / 2 - .22, q * w / 2 + .22, .55, 1.6, "ashlar_fine", "TNESW", split=6), s.block(-long / 2, long / 2, q * w / 2 - .32, q * w / 2 + .32, 1.6, 1.9, "stone", "TBNESW", split=6)
    for i in range(m + 1):
        for q in (-1, 1):
            x = -long / 2 + i * step
            s.use("fixed", LIME), s.block(max(x - .8, -long / 2), min(x + .8, long / 2), q * w / 2 - .5, q * w / 2 + .5, -deep, high + .3, "ashlar_fine", "TNESW")
            if s.detail < 2:
                with s.here(min(max(x, -long / 2 + .8), long / 2 - .8), q * w / 2, high + .3): t.vase(s, "krater", 1.0, LIME)


def rope_bridge(s, long=70.0, w=2.6):
    """A bridge of ropes and boards that broke long ago."""
    m = s.segments(34, 18, 8)
    sag = lambda y: 3.6 - 6.0 * (1 - (abs(y) / (long / 2)) ** 1.6)
    for q in (-1, 1):
        for up, r in ((0, .09), (2.2, .07)):
            for a, b in ((-long / 2, -3.0), (4.5, long / 2)):
                pts = [vec(q * w / 2 * (1 + .12 * (up > 0)), y, sag(y) + up * (.5 + .5 * abs(y) / long * 2)) for y in np.linspace(a, b, m // 2)]
                s.use("fixed", ROPE), s.sweep(pts, [r] * len(pts), "rope", s.segments(5, 4, 3))
            s.sweep([vec(q * w / 2, -3.0, sag(-3) + up * .5), vec(q * w / 2 + .1, -2.4, sag(-3) - 1.4), vec(q * w / 2, -2.5, -4.2)], [r, r, r * .6], "rope", 4)
        if s.detail == 0:
            for i in range(24):
                y = -long / 2 + 1.5 + i * (long - 3) / 23
                if -3 < y < 4.5: continue
                s.use("fixed", ROPE), s.pole(vec(q * w / 2, y, sag(y)), vec(q * w / 2 * 1.12, y, sag(y) + 2.2 * (.5 + abs(y) / long)), .04, .04, "rope", 3, (False, False))
        for y in (-long / 2, long / 2): s.use("fixed", OAK), s.pole(vec(q * w / 2 * 1.1, y, -2.0), vec(q * w / 2 * 1.1, y, 6.2), .26, .22, "bark", s.segments(8, 6, 4))
    for i in range(s.segments(90, 45, 18)):
        y = -long / 2 + .4 + i * (long - .8) / (s.segments(90, 45, 18) - 1)
        if -3 < y < 4.5 or s.chance() < .22: continue
        with s.here(0, y, sag(y) + .02, s.chance(-7, 7)): s.use("fixed", shade_of(PALE, s.chance(.65, .95))), s.block(-w / 2 - .1, w / 2 + .1, -.24, .24, 0, .09, "planks", "TBNESW")


prop(P + "bridge_edge_wooden", (wooden_bridge,), free=False), prop(P + "bridge_edge_hele", (stone_bridge,), free=False), prop(P + "broken_rope_bridge_long", (rope_bridge,), free=False)


# Tents, stalls and the rest ----------------------------------------------------------------------------------------------------------------------------------

def black_tent(s, w=11.6, d=9.6, cloth=(.26, .22, .20), stripe=(.86, .78, .62), props=True):
    """A low wide tent of goat hair on several poles, open in front."""
    xs = np.linspace(-w / 2, w / 2, s.segments(13, 7, 4))
    ys = [-d / 2, -d * .22, 0.0, d * .26, d / 2]
    zs = [2.6, 3.7, 4.2, 3.4, .1]
    grid = [[vec(x, y, z - (.42 if y < d * .4 else 0) * (1 - abs(math.cos(x / w * math.pi * 3))) * 1.1 - .25 * abs(x / w * 2) ** 3 * (z > 1)) for x in xs] for y, z in zip(ys, zs)]
    for i in range(len(ys) - 1):
        for j in range(len(xs) - 1):
            s.use("fixed", stripe if j % 4 == 1 else shade_of(cloth, .9 + .15 * (j % 2)))
            q = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            s.poly(q, "carpet" if j % 4 == 1 else "linen"), s.poly([p - Z * .05 for p in q[::-1]], "linen")
    s.use("fixed", shade_of(cloth, 1.1))
    for q in (-1, 1):
        side = [grid[i][0 if q < 0 else -1] for i in range(1, 5)]
        for a, b in zip(side, side[1:]):
            c = [vec(b[0], b[1], 0), vec(a[0], a[1], 0), a, b]
            s.poly(c if q < 0 else c[::-1], "linen"), s.poly(c[::-1] if q < 0 else c, "linen")
    for x in (-w / 3, 0, w / 3):
        for y, z in ((-d / 2 + .1, 2.6), (0, 4.2)): s.use("fixed", OAK), s.pole(vec(x, y, 0), vec(x, y, z + .25), .11, .09, "wood", s.segments(6, 5, 3))
    if s.detail < 2:
        for x in np.linspace(-w / 2, w / 2, 5): s.use("fixed", ROPE), s.pole(vec(x, -d / 2, 2.4), vec(x * 1.1, -d / 2 - 2.6, .05), .03, .03, "rope", 3, (False, False))
        if props:
            s.use("fixed", (.62, .20, .14)), s.quad(vec(-w * .38, -d * .36, .05), vec(w * .10, -d * .36, .05), vec(w * .10, d * .12, .05), vec(-w * .38, d * .12, .05), "carpet", 2, 1)
            with s.here(w * .28, -d * .1, 0, 0, 1.5): t.vases(s, 5, 1.6, .9)
            with s.here(-w * .05, d * .12, 0, 0, 1.5): t.sacks(s, 5)
            with s.here(-w * .30, -d * .1, 0, 0, 1.3): t.brazier(s, .7)


def desert_tent(s, w=11.0, d=10.0):
    """A large tent on a frame with coloured borders."""
    with s.here(0, 0, 0): t.pavilion(s, w - 1.6, d - 1.6, 8.2, 4.4, (.88, .80, .64), (.66, .24, .18))
    with s.here(0, -d * .30, .02): s.use("fixed", (.26, .34, .52)), s.quad(vec(-2.4, -1.6, .05), vec(2.4, -1.6, .05), vec(2.4, 1.6, .05), vec(-2.4, 1.6, .05), "carpet", 2, 1)
    with s.here(w * .36, -d * .40, 0, 0, 1.5): t.vases(s, 4, 1.2, .8)


def camp_tent(s, w=8.2, d=8.6, h=6.6, trim="player", cloth=LINEN):
    t.tent(s, w, d, h, cloth, trim, True, 1.8)
    with s.here(-w / 2 - .2, -d / 2 - .9, 0, 0, 1.4): t.spear_rack(s, 1.8, 5, 1)
    with s.here(w / 2 - .6, -d / 2 - .8, 0, 0, 1.4): t.barrel(s)


def awning(s, w, d, z0, z1, tint=PALE):
    """A roof of planks on posts."""
    s.use("fixed", OAK)
    for x in np.linspace(-w / 2 + .25, w / 2 - .25, max(2, round(w / 3))):
        s.pole(vec(x, -d / 2 + .3, -z0), vec(x, -d / 2 + .3, z1 - .9), .15, .13, "wood", s.segments(7, 5, 3)), s.pole(vec(x, d / 2 - .2, -z0), vec(x, d / 2 - .2, z1 - .1), .15, .13, "wood", s.segments(7, 5, 3))
        if s.detail < 2: s.pole(vec(x, d / 2 - .2, z1 - .15), vec(x, -d / 2 + .1, z1 - .85), .11, .11, "wood", 5), s.pole(vec(x, -d / 2 + .3, z1 - 1.9), vec(x, -d / 2 + 1.3, z1 - .75), .08, .08, "wood", 4)
    m = round(w / .5)
    for i in range(m):
        x0, x1 = -w / 2 + i * w / m, -w / 2 + (i + .95) * w / m
        a, b = z1 - .82 + s.chance(-.03, .05), z1 - .02 + s.chance(-.03, .05)
        y0 = -d / 2 - s.chance(0, .25)
        s.use("fixed", shade_of(tint, s.chance(.74, 1.02))), s.hexa([(x0, y0, a), (x1, y0, a), (x1, d / 2, b), (x0, d / 2, b)], [(x0, y0, a + .10), (x1, y0, a + .10), (x1, d / 2, b + .10), (x0, d / 2, b + .10)], "planks")


def iceberg(s, w, d, seed=0):
    m = s.segments(14, 10, 6)
    rows = []
    for i, (f, z) in enumerate(((.9, -2.0), (1.0, 0), (.86, .8), (.60, 1.8), (.28, 2.4))):
        rows.append([vec(math.cos(a) * w / 2 * f * s.chance(.80, 1.08), math.sin(a) * d / 2 * f * s.chance(.80, 1.08), z + (s.chance(-.25, .5) if i > 1 else 0) + (1.4 * max(0, math.cos(a - seed)) if i > 2 else 0)) for a in np.linspace(0, 2 * math.pi, m, endpoint=False)])
    s.use("fixed", (.90, .96, 1.0))
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(m): s.poly([a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]], "ice" if i < 2 else "snow")
    s.poly(rows[-1], "snow")


def control_tower(s):
    """The tower beside the runway of the flying machines, built by a very early engineer."""
    st = rome.CIVIC
    g.mass(s, st, -6.6, 6.6, -4, 14, 7.6, roof="hip")
    g.mass(s, st, -4.2, 4.2, -13.0, -4.6, 21.0, roof=None)
    with s.here(0, -8.8, 21.0):
        s.use("fixed", LIME), s.block(-5.2, 5.2, -5.2, 5.2, 0, .7, "stone", "TBNESW", bevel=.05)
        for x in (-1, 1):
            for y in (-1, 1): s.column((x * 4.2, y * 4.2, .7), 4.6, .34, "tuscan", LIME)
        s.use("fixed", (.72, .38, .26)), s.hip_roof(-4.7, 4.7, -4.7, 4.7, 5.3, 2.8, "tiles", .8)
    s.flag(vec(0, -8.8, 28.6), 4.0, (3.0, 1.8), 0)


def stake(s):
    """A marked post at the edge of the map."""
    s.use("fixed", OAK), s.pole(vec(0, 0, -.5), vec(0, 0, 2.7), .20, .17, "bark", s.segments(8, 6, 4)), s.use("fixed", (.76, .26, .18)), s.lathe(vec(0, 0, 1.9), [(.22, 0), (.22, .4)], "linen", s.segments(8, 6, 4))
    stones(s, [(-.6, 0), (.6, 0)], .5, .45, per=.7)


def gravestone(s):
    s.use("fixed", MARBLE), s.block(-.75, .75, -.22, .22, -.4, 3.0, "marble", bevel=.04), s.use("fixed", LIME), s.block(-.95, .95, -.35, .35, -.4, .35, "stone", bevel=.04)
    s.use("fixed", (.95, .92, .85)), s.quad(vec(-.6, -.23, 1.0), vec(.6, -.23, 1.0), vec(.6, -.23, 2.2), vec(-.6, -.23, 2.2), "battle", 1, 1), s.block(-.85, .85, -.30, .30, 3.0, 3.2, "palmettes", "TBNESW")
    with s.here(.9, -.7, 0): t.vase(s, "amphora", .9, t.TERRA)


def doors(s, w=9.4, z=9.6, tint=(.50, .37, .26)):
    g.leaves_of_gate(s, -w / 2, w / 2, 0, .1, z, "planks", tint)


def ring_gates(s):
    """The four carved gates around a stupa."""
    import mauryas
    f = getattr(mauryas, "torana", None)
    for i in range(4):
        with s.here(0, 0, 0, 90 * i), s.here(0, -26.5):
            if f: f(s, 4.6, 7.6)
            else:
                for x in (-2.2, 2.2): s.use("fixed", (.86, .70, .50)), s.block(x - .45, x + .45, -.45, .45, -.5, 7.2, "relief", bevel=.04)
                for z in (5.0, 6.6, 8.2): s.block(-4.4, 4.4, -.32, .32, z, z + .8, "relief", bevel=.05)


prop("structures/tent_arab", (black_tent,), free=False), prop("structures/tent_big", (desert_tent,), free=False), prop("structures/tent_greek", (camp_tent,), free=False), prop(S_ + "ptolemies/settlement_arabtent", (black_tent, 11.6, 9.8, (.42, .30, .20), (.86, .62, .34)), free=False)
prop("structures/ptolemies/stall_big", (market, 12, 11), free=False), prop("structures/ptolemies/stall_med", (lambda s: (line_of(s, 2, 7.2, stall, 6.0, 5.0, 5.6, (.30, .48, .60)), None),), free=False)
prop("structures/ptolemies/stall_small_a", (stall, 5.0, 4.4, 5.4, (.76, .34, .22)), free=False), prop("structures/ptolemies/stall_small_b", (stall, 5.0, 4.4, 5.4, (.84, .66, .32), ("fish", "olives", "spice", "figs")), free=False)
prop(P + "awning_wood_large", (awning, 7.2, 5.0, 4.7, 5.6), free=False), prop(P + "awning_wood_small", (awning, 4.2, 4.2, .3, 5.5), free=False)
prop(P + "iceberg", (iceberg, 17.4, 12.2, 0), (iceberg, 14.2, 13.4, 2)), prop(P + "control_tower", (control_tower,), free=False), prop(P + "delimitator", (stake,)), prop("structures/gravestone", (gravestone,), free=False)
prop(S_ + "kushites/wall_gate_door", (doors, 9.4, 9.8, (.56, .38, .26)), free=False), prop(S_ + "seleucids/gate", (doors, 8.6, 7.4), free=False), prop(S_ + "mauryas/stupa_big_gates", (ring_gates,), free=False)
