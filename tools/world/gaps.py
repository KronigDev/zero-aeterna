"""What was still missing: waterfalls, basins, wicker fences, bare fields, foundations, the chalk horse, a tomb and a palace of Carthage, signs for the editor."""
import math

import numpy as np

import carthaginians as c
import things as t
import trees
from fields import DARK_EARTH, EARTH, LOESS, MUD, P, V, border, field, soil
from grammar import band, colours, drape, enclosure, floor, greenery
from greek_big import cypress
from kit import NUMBER, Z, blend, shade_of, vec
from plant import TAU, UP, unit
from rocks import Rocks, SKINS, seeds
from works import look, work

DEEP, SHALLOW, FOAM = (.13, .30, .31), (.27, .45, .45), (.62, .76, .77)

# Waterfalls ---------------------------------------------------------------------------------------------------------------------------------
# A fall is a way of the water from above, seen from the front (-y): (y, z, half the width), and the middle x.

# The origin lies on the water; the rocks reach far below, because the falls stand in steep banks.

FALLS = {
    "single": dict(size=(16, 12, 11.4), low=-3.2, ways=[(0.0, [(3.2, 9.6, 1.5), (1.4, 9.4, 1.7), (.5, 8.0, 1.8), (.1, 5.6, 1.9), (-.9, 5.2, 2.1), (-1.6, 3.8, 2.2), (-2.1, .2, 2.6)])], ledges=[(0, .8, 5.1, 3.3)]),
    "double": dict(size=(20, 14, 12.4), low=-6.6, step=-4.5, ways=[(0.0, [(3.4, 10.8, 1.5), (1.5, 10.6, 1.7), (.6, 9.2, 1.8), (.1, 5.0, 1.9), (-.6, .3, 2.2), (-2.6, .1, 2.6), (-3.9, -.6, 2.6), (-4.6, -2.4, 2.6), (-5.0, -4.3, 3.0)])], ledges=[(0, -1.6, -.1, 4.4)]),
    "dual": dict(size=(22, 12, 13.2), low=-6.8, ways=[(-3.6, [(3.6, 10.9, 1.6), (1.5, 10.6, 1.8), (.6, 9.0, 1.9), (.2, 5.9, 2.1), (-.8, 5.5, 2.5), (-1.5, 4.0, 2.6), (-2.0, .2, 3.0)]), (4.4, [(3.6, 9.9, 1.2), (1.5, 9.6, 1.3), (.5, 7.8, 1.4), (-.3, 3.6, 1.6), (-1.4, .2, 2.0)])], ledges=[(-3.6, .7, 5.4, 3.7)]),
    "cave": dict(size=(22, 12, 13.2), low=-6.8, ways=[(0.0, [(3.6, 11.0, 2.4), (.4, 10.7, 2.7), (-1.2, 9.2, 2.8), (-1.9, 5.4, 3.0), (-2.3, .2, 3.4)])], ledges=[], cave=True)}


def gorge(s, kind, skin="temperate"):
    """The rocks behind and beside the water."""
    f = FALLS[kind]
    skin, more = SKINS[skin], seeds(s)
    r = np.random.default_rng(next(more))
    w, d, h = f["size"]
    base, front = f.get("step", 0.0), min(way[-1][0] for _, way in f["ways"]) + .7
    def lip(x):                                          # how high the rock is, so that the water runs over it
        for m, way in f["ways"]:
            if abs(x - m) < way[0][2] + 1.0:
                return way[0][1] - .45
        return h * (1.03 - .34 * (abs(x) / (w / 2)) ** 2.2)
    n = max(5, round(w / 2.7))
    for i in range(n):
        x = (i + .5) / n * w - w / 2
        open_ = f.get("cave") and abs(x) < 3.2
        s.pillar(x, 3.4 + (1.5 if open_ else 0) + r.uniform(-.3, .3), w / n * .86, 2.9 * r.uniform(.9, 1.15), lip(x) * (1 if any(abs(x - m) < v[0][2] + 1 for m, v in f["ways"]) else r.uniform(.9, 1.04)), skin, next(more), count=5, taper=.12, foot=.18, strata=.07, low=f["low"])
    if f.get("cave"):                                    # a roof of rock over a dark hollow, the water falls in front of it
        for x in (-3.4, 0, 3.4):
            s.stone((x, 1.1, h * .70 - abs(x) * .2), (2.7, 2.5, 1.7), skin, next(more), 0, 9, 0, 0, .0, strata=.3)
    for k in (-1, 1):                                    # the sides come forward and get lower
        for i, (dx, y, high) in enumerate(((.46, .8, .60), (.50, -1.9, .36), (.43, -3.9, .17))):
            s.pillar(k * w * dx * r.uniform(.94, 1.04), y, w * .10, 1.9, h * high * r.uniform(.85, 1.15), skin, next(more), fine=min(1, i), count=4, taper=.2, foot=.25, low=f["low"])
    for x, y, z, wide in f["ledges"]:
        s.stone((x, y, z - 1.5), (wide * .92, 1.9, 1.5), skin, next(more), 0, 10, 0, 0, .0, square=.5, strata=.3)
        s.stone((x + .3, y + .5, z - 4.0), (wide * .8, 1.7, 2.6), skin, next(more), 0, 10, .2, 0, .0, square=.3, strata=.3)
    for i in range(15):                                  # boulders around the pool
        a = math.pi * (1.02 + .96 * i / 14)
        k = r.uniform(.45, 1.15) * (1.2 if i in (0, 1, 13, 14) else .8)
        s.stone((math.cos(a) * w * .36 * r.uniform(.94, 1.1), front + .2 + math.sin(a) * 4.4 * r.uniform(.92, 1.1), base), (k * 1.3, k, k * .85), skin, next(more), 1, 8, sink=.3)
    for i in range(5):                                   # stones in the water
        k = r.uniform(.25, .6)
        s.stone((r.uniform(-.24, .24) * w, front + r.uniform(-2.8, -1.0), base + .1), (k * 1.3, k, k * .8), skin, next(more), 2, 8, sink=.3)
    s.green(skin, w * .47, 26, .7, y=.55)
    if s.detail < 2:                                     # ferns and bushes on the ledges and the edge of the cliff
        cells, tints = ["fern", "grass", "grass_tall"], trees.BEECH
        n = s.pick(46, 20, 0)
        x = s.rng.uniform(-w * .48, w * .48, n)
        keep = np.array([not any(abs(q - m) < v[0][2] + .3 for m, v in f["ways"]) for q in x])
        x = x[keep]
        n = len(x)
        p = np.column_stack((x, s.rng.uniform(1.2, 4.4, n), np.array([lip(q) for q in x]) - s.rng.uniform(.0, .7, n)))
        face = unit(np.column_stack((s.rng.normal(0, .5, n), -np.ones(n), np.zeros(n))))
        keep, s.high, s.stiff = (s.high, s.stiff), 60, .4
        high = s.rng.uniform(1.0, 2.1, n)
        s.cards(p, unit(UP + s.rng.normal(0, .25, (n, 3))), face, high, high * 1.3, s.names(cells, n), s.shades(tints, n), (.5, 1), UP + face * .3, 1.0)
        s.high, s.stiff = keep


def sheet(s, x, way, speed=.34, foam=.55):
    """Water that runs over the edge, falls and gets white and wide."""
    way = np.array(way, float)
    n, m = s.segments(22, 10, 5), s.segments(9, 5, 3)
    steps = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(way[:, :2], axis=0).T))))
    at = np.linspace(0, steps[-1], n)
    y, z, half = (np.interp(at, steps, way[:, i]) for i in range(3))
    fall = np.gradient(z, at)
    grid, uvs, tints = [], [], []
    for i in range(n):
        row, uv, tint = [], [], []
        for j in range(m):
            k = j / (m - 1) * 2 - 1
            out = .30 * (1 - k * k) * (1.2 if fall[i] < -.5 else .5)
            row.append(vec(x + k * half[i] * (1 + .05 * math.sin(at[i] * 1.7 + 2 * k)), y[i] - out, z[i] + (0 if fall[i] < -.5 else .10 * (1 - k * k)) - .25 * k ** 6))
            uv.append(s.spot("water", row[-1][0], at[i]))
            tint.append(blend(SHALLOW, FOAM, min(1, max(0, (at[i] / steps[-1] - .2) * 1.1)) * .8 + .2 * k * k))
        grid.append(row), uvs.append(uv), tints.append(tint)
    s.sway = lambda p: (5, int(speed * 255), int(min(.86, foam + .30 * (1 - p[2] / way[0][1])) * 255), 0)
    s.rows(grid, uvs, None, tints, flip=True)
    s.group += 1
    s.sway = None


def torrent(s, kind):
    """The falling water and the pool it has dug."""
    f = FALLS[kind]
    w, base, front = f["size"][0], f.get("step", 0.0), min(way[-1][0] for _, way in f["ways"]) + .7
    for x, way in f["ways"]:
        sheet(s, x, way)
    n, rings = s.segments(30, 18, 10), s.segments(6, 4, 3)
    grid, uvs, tints = [], [], []
    for i in range(rings):
        k = i / (rings - 1)
        row = [vec(math.cos(a) * w * .37 * k * (1 + .06 * math.sin(3 * a + 1)), front + math.sin(a) * 4.7 * k * (1 + .06 * math.sin(4 * a)), base + .16 - .35 * k ** 8) for a in np.arange(n) / n * TAU]
        grid.append(row), uvs.append([s.spot("water", p[0], p[1]) for p in row]), tints.append([blend(DEEP, SHALLOW, k)] * n)
    s.use("fixed", DEEP)
    s.rows(grid, uvs, None, tints, closed=True, flip=True)
    s.group += 1
    for x, way in f["ways"]:                             # it boils where the water comes down
        y, _, half = way[-1]
        s.sway = lambda p: (5, 24, 190, 0)
        a = np.arange(s.segments(16, 10, 7)) / s.segments(16, 10, 7) * TAU
        grid = [[vec(x + math.cos(q) * (half + .9) * k, y - .2 + math.sin(q) * 1.7 * k, base + .26 + .16 * math.sin(k * math.pi)) for q in a] for k in (.02, .5, 1.0)]
        s.rows(grid, [[s.spot("water", p[0], p[1]) for p in row] for row in grid], None, [[FOAM] * len(a)] * 3, closed=True, flip=True)
        s.group += 1
        s.sway = None


for name in FALLS:
    work("nature/gorge_" + name, name, material="plants", cls=Rocks, rays=48, reach=5.0)(gorge)
    work("nature/torrent_" + name, name, ground=False, crease=80)(torrent)
    look("geology/geo_waterfall_" + name, "nature/gorge_" + name, "nature/torrent_" + name, free_turn=False)


# Basins of the reservoir ------------------------------------------------------------------------------------------------------------------------------

def basin_water(s, x0, x1, y0, y1, z=1.6):
    """Still water that joins the next square."""
    s.use("fixed", (.13, .36, .40))
    s.quad(vec(x0, y0, z), vec(x1, y0, z), vec(x1, y1, z), vec(x0, y1, z), "water")


def basin_wall(s, x0=-2.8, x1=1.0, y0=-2.8, y1=1.0, high=2.0):
    """An open box of stone; many of them make a long basin."""
    k = .17
    for box in ((x0, x1, y0, y0 + k), (x0, x1, y1 - k, y1), (x0, x0 + k, y0 + k, y1 - k), (x1 - k, x1, y0 + k, y1 - k)):
        s.use("fixed", (.78, .71, .58)), s.block(*box, -1.0, high - .3, "ashlar")
        s.use("fixed", (.86, .80, .68)), s.block(box[0] - .04, box[1] + .04, box[2] - .04, box[3] + .04, high - .3, high, "ashlar_fine", bevel=.03)
    s.use("fixed", (.62, .56, .46)), s.block(x0 + k, x1 - k, y0 + k, y1 - k, -1.0, .2, "ashlar", faces="T")


def basin_fall(s):
    """A free fall of water that gets narrower and boils below."""
    sheet(s, 0, [(1.0, 9.8, 1.8), (-3.07, 8.9, 1.2), (-4.84, 6.95, 1.25), (-5.7, 4.4, 1.2), (-6.26, 1.8, 1.25), (-6.42, -.1, 1.4)], .30, .5)
    s.sway = lambda p: (5, 24, 190, 0)
    a = np.arange(s.segments(16, 10, 7)) / s.segments(16, 10, 7) * TAU
    grid = [[vec(math.cos(q) * 2.6 * k, -6.3 + math.sin(q) * 2.0 * k, .12 + 1.4 * math.sin(k * math.pi) * (k < .9)) for q in a] for k in (.02, .4, .75, 1.0)]
    s.rows(grid, [[s.spot("water", p[0], p[1]) for p in row] for row in grid], None, [[FOAM] * len(a)] * 4, closed=True, flip=True)
    s.sway = None


work("nature/basin_water", -2.70, .87, -2.68, .89)(basin_water), look("temp/reservoir_water", "nature/basin_water", free_turn=False)
work("nature/basin_plane", -5.7, .9, -16.3, 3.3)(basin_water), look("temp/water_plane", "nature/basin_plane", free_turn=False)
work("nature/basin_wall")(basin_wall), look("temp/reservoir", "nature/basin_wall", free_turn=False)
work("nature/basin_fall", ground=False, crease=80)(basin_fall), look("temp/waterfall", "nature/basin_fall", free_turn=False)


# Fences of the Germans -----------------------------------------------------------------------------------------------------------------------------------------

def wicker(s, long):
    """Hazel rods woven around stakes; long along x."""
    n = max(2, round(long / 1.05))
    step = long / n
    for i in range(n + 1):
        x = -long / 2 + i * step
        high = s.chance(2.1, 2.6)
        s.use("fixed", shade_of((.46, .36, .25), s.chance(.85, 1.15)))
        s.pole(vec(x, 0, -.5), vec(x + s.chance(-.05, .05), s.chance(-.05, .05), high), .10, .075, "bark", s.segments(7, 5, 3))
        if s.detail == 0:
            s.use("fixed", (.74, .60, .40)), s.pole(vec(x, 0, high), vec(x, 0, high + .02), .075, .07, "wood", 7)
    rows = s.segments(15, 8, 1)
    if rows == 1:
        s.use("fixed", (.52, .41, .28))
        for k in (-1, 1):
            a, b = vec(-k * long / 2, -k * .06, .1), vec(k * long / 2, -k * .06, .1)
            s.quad(a, b, b + Z * 1.85, a + Z * 1.85, "wicker")
        return
    for j in range(rows):
        z = .14 + 1.8 * j / (rows - 1)
        s.use("fixed", shade_of(((.54, .42, .28), (.60, .47, .32), (.47, .37, .25))[int(s.chance(0, 3))], s.chance(.85, 1.15)))
        path = []
        for i in range(n * 2 + 1):
            side = (-1) ** (i // 2 + j) * .12 if i % 2 == 0 else 0
            path.append(vec(-long / 2 - .14 + i * (step / 2) * (long + .28) / long, side, z + s.chance(-.03, .03)))
        r = 1.8 / rows * .56
        for a, b in zip(path, path[1:]):
            s.pole(a, b, r, r, "bark", s.segments(5, 4, 3), (False, False))


for name, long in (("large", 15.0), ("medium", 8.0), ("short", 4.0)):
    work("germans/fence_wicker_" + name, long)(wicker), look("props/structures/germans/fence_wicker_" + name, "germans/fence_wicker_" + name)


# Fields that rest ----------------------------------------------------------------------------------------------------------------------------------------------

def fallow(s, w=28.0, d=28.0, tint=EARTH):
    """A field that nobody works on any more: furrows, stubble, the first weeds."""
    s.high, s.stiff, s.cling = 1.4, 1.2, 1.0
    soil(s, w, d, tint, deep=.12)
    n = s.pick(420, 170, 60)
    p = np.column_stack((s.rng.uniform(-w / 2 + 1, w / 2 - 1, n), s.rng.uniform(-d / 2 + 1, d / 2 - 1, n), np.full(n, .2)))
    wild = np.sin(p[:, 0] * .45 + 1) * np.sin(p[:, 1] * .38) + s.rng.normal(0, .5, n)
    face = unit(np.column_stack((s.rng.normal(size=n), s.rng.normal(size=n), np.zeros(n))))
    for keep, cells, tints, high in ((wild > .1, ["grass", "grass_wispy", "thistle"], trees.FIELD, .8), (wild <= .1, ["grass_dry", "grass_wispy"], trees.GOLD, .55)):
        q, m = p[keep], int(keep.sum())
        h = high * s.rng.uniform(.6, 1.3, m) * s.pick(1, 1.3, 1.9)
        s.cards(q, unit(UP + s.rng.normal(0, .2, (m, 3))), face[keep], h, h * 1.5, s.names(cells, m), s.shades(tints, m, .1), (.55, 1), UP, .95)
    border(s, w, d, "dry", (.52, .40, .28))


def mud(s, w=22.0, d=22.0):
    """A drained field for rice: wet mud with puddles between broken banks."""
    s.high, s.stiff, s.cling = 1.5, 1.2, 1.0
    soil(s, w, d, MUD, 2.2, .10, .16)
    for i in range(s.pick(16, 12, 7)):                   # puddles
        a = np.arange(12) / 12 * TAU
        x, y, rx, ry = s.chance(-w * .40, w * .40), s.chance(-d * .40, d * .40), s.chance(.7, 2.0), s.chance(1.0, 3.2)
        q = np.column_stack((x + np.cos(a) * rx * (1 + .2 * np.sin(3 * a + i)), y + np.sin(a) * ry * (1 + .15 * np.cos(2 * a + i)), np.full(12, .27)))
        q = np.vstack((q, (x, y, .28)))
        s.block(q, np.tile(UP, (13, 1)), np.column_stack((q[:, 0] / 12, q[:, 1] / 12, np.full(13, NUMBER["water"]))), np.column_stack((np.arange(12), (np.arange(12) + 1) % 12, np.full(12, 12))), (.20, .22, .17), .95, bend=0)
    n = s.pick(150, 70, 24)
    p = np.column_stack((s.rng.uniform(-w / 2 + 1, w / 2 - 1, n), s.rng.uniform(-d / 2 + 1, d / 2 - 1, n), np.full(n, .24)))
    face = unit(np.column_stack((s.rng.normal(size=n), s.rng.normal(size=n), np.zeros(n))))
    h = s.rng.uniform(.3, .8, n) * s.pick(1, 1.3, 1.9)
    s.cards(p, unit(UP + s.rng.normal(0, .35, (n, 3))), face, h, h * 1.4, s.names(["grass_dry", "rice"], n), s.shades(trees.GOLD, n, .1), (.55, 1), UP, .95)
    border(s, w, d, "dry", (.44, .36, .26))


field(P + "plot_field_fallow", V(fallow), V(fallow, tint=DARK_EARTH), V(fallow, tint=LOESS))
field(P + "plot_field_rice_mud", V(mud))


# The horse of Uffington ----------------------------------------------------------------------------------------------------------------------------------------------

LINES = [                                                # way of the chalk, width in the middle and at the ends; the horse runs to the left
    ([(29, 7.5), (22, 9.5), (13, 8.4), (4, 6.2), (-4, 5.4), (-10, 7.0), (-15, 10.6), (-19, 12.6), (-22, 12.2)], 1.7, .5),   # tail, back, neck
    ([(-22, 12.2), (-25, 10.4), (-26.6, 7.8)], 1.2, .5), ([(-21, 12.8), (-24, 13.6), (-27.4, 11.6)], .9, .4),            # beak
    ([(-19.4, 12.6), (-20.6, 14.6)], .6, .3), ([(-17.6, 12.2), (-18.0, 14.4)], .6, .3),                                    # ears
    ([(-10, 7.0), (-13, 3.0), (-18, .4), (-24, .6), (-28, -1.6)], 1.3, .4),                                              # front legs
    ([(-9, 4.4), (-10.6, -1.0), (-15, -5.0), (-20, -8.8), (-22, -12.6)], 1.2, .4),
    ([(4, 6.0), (7.4, 1.0), (13, -3.4), (17, -7.6), (24, -9.8)], 1.4, .4),                                               # hind legs
    ([(2, 3.0), (2.4, -3.0), (5.0, -7.8), (4.0, -12.6)], 1.1, .4)]


def ribbon(s, path, wide, ends, tint=(.93, .92, .87), z=.10):
    p = np.array(path, float)
    n = s.pick(26, 14, 8)
    k = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
    at = np.linspace(0, k[-1], n)
    q = np.column_stack([np.interp(at, k, p[:, i]) for i in (0, 1)])
    for _ in range(3):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    d = np.gradient(q, axis=0)
    side = np.column_stack((-d[:, 1], d[:, 0])) / np.linalg.norm(d, axis=1)[:, None]
    half = (ends + (wide - ends) * np.sin(np.linspace(0, math.pi, n)) ** .7) / 2 * s.rng.uniform(.9, 1.1, n)
    rows = [(-1.35, -.12), (-1.0, z), (1.0, z), (1.35, -.12)]
    points = np.array([(*(q[i] + side[i] * half[i] * a), h) for i in range(n) for a, h in rows])
    colour = np.array([tint if h > 0 else (.62, .60, .46) for _ in range(n) for _, h in rows])
    i = (np.arange(n - 1)[:, None] * 4 + np.arange(3)).ravel()
    f = np.concatenate((np.column_stack((i, i + 4, i + 5)), np.column_stack((i, i + 5, i + 1))))
    if np.cross(points[f[0][1]] - points[f[0][0]], points[f[0][2]] - points[f[0][0]])[2] < 0:
        f = f[:, ::-1]
    s.block(points, np.tile(UP, (len(points), 1)), np.column_stack((points[:, 0] / 12, points[:, 1] / 12, np.full(len(points), NUMBER["gravel"]))), f, colour, .98, bend=0)


def horse(s):
    s.high, s.cling = 10, 1.0
    for path, wide, ends in LINES:
        ribbon(s, path, wide, ends)
    a = np.linspace(0, TAU, 9)
    ribbon(s, np.column_stack((-22.0 + np.cos(a) * .55, 10.9 + np.sin(a) * .55)), .9, .9)


field("structures/britons/uffington_horse", V(horse))


# Carthage: the tower over a tomb and the palace on the Byrsa ------------------------------------------------------------------------------------------------------------

def cenotaph(s, st):
    """A tomb like the one of Thugga: steps, a storey with false doors, one with columns, riders at the corners and a pyramid with a lion."""
    stone, light = (.80, .68, .50), (.88, .78, .60)
    s.use("fixed", stone)
    for i in range(5):
        r = 5.6 - i * .55
        s.block(-r, r, -r, r, i * .5 - (1.0 if i == 0 else 0), (i + 1) * .5, "ashlar", bevel=.05)
    z = 2.5
    s.block(-2.9, 2.9, -2.9, 2.9, z, z + 5.4, "ashlar_fine", tint=light, bevel=.06)
    for k in (-1, 1):
        for q in (-1, 1):
            s.block(*sorted((k * 3.05, k * 2.4)), *sorted((q * 3.05, q * 2.4)), z, z + 5.4, "ashlar_fine", tint=shade_of(light, 1.06), bevel=.05)
    for turn in range(4):
        with s.here(0, 0, z, turn * 90):
            s.use("fixed", (.66, .55, .40)), s.block(-.85, .85, -3.0, -2.8, .5, 4.2, "wood", faces="SEWT")
            s.use("fixed", shade_of(light, 1.08)), s.block(-1.2, 1.2, -3.1, -2.8, 4.2, 4.6, "ashlar_fine"), s.block(-1.15, -.85, -3.05, -2.8, .4, 4.2, "ashlar_fine"), s.block(.85, 1.15, -3.05, -2.8, .4, 4.2, "ashlar_fine")
    band(s, -2.95, 2.95, -2.95, 2.95, z + 5.4, .7, "egg_dart", (.90, .80, .62), .16)
    s.use("fixed", light), s.block(-3.5, 3.5, -3.5, 3.5, z + 6.1, z + 6.6, "ashlar_fine", bevel=.06)
    z += 6.6
    s.block(-2.1, 2.1, -2.1, 2.1, z, z + 5.2, "ashlar_fine", tint=shade_of(light, .97), bevel=.05)
    for turn in range(4):
        with s.here(0, 0, z, turn * 90):
            for x in (-2.35, -.8, .8, 2.35):
                s.column(vec(x, -2.35, 0), 5.2, .34, "ionic", light)
    s.use("fixed", light)
    s.block(-2.9, 2.9, -2.9, 2.9, z + 5.2, z + 5.8, "ashlar_fine", bevel=.05), band(s, -2.8, 2.8, -2.8, 2.8, z + 5.8, .6, "palmettes", (.72, .40, .28), .10)
    s.block(-3.2, 3.2, -3.2, 3.2, z + 6.4, z + 6.8, "ashlar_fine", bevel=.05)
    z += 6.8
    for k in (-1, 1):
        for q in (-1, 1):
            with s.here(k * 2.35, q * 2.35, z, 0 if q < 0 else 180): t.rider(s, .72, .5, shade_of(light, .95), "stone", light)
    s.use("fixed", shade_of(light, 1.02))
    s.block(-1.5, 1.5, -1.5, 1.5, z, z + 2.0, "ashlar_fine", bevel=.05), s.block(-1.75, 1.75, -1.75, 1.75, z + 2.0, z + 2.3, "ashlar_fine")
    s.hexa([(-1.6, -1.6, z + 2.3), (1.6, -1.6, z + 2.3), (1.6, 1.6, z + 2.3), (-1.6, 1.6, z + 2.3)], [(-.35, -.35, z + 5.0), (.35, -.35, z + 5.0), (.35, .35, z + 5.0), (-.35, .35, z + 5.0)], "ashlar_fine")
    with s.here(0, 0, z + 5.0, 0, .8): t.animal(s, "lion", .9, light, "stone")
    with s.here(0, -6.8, 0): t.altar(s, 1.8, 1.1, 1.2, light, "palmettes")
    cypress(s, -7.4, 4.6, 9.4), cypress(s, 7.4, 5.0, 8.6), cypress(s, -7.2, -4.4, 7.2)
    greenery(s, 6.4, -3.4, 1.2), greenery(s, -5.9, 0.4, 1.0)


def palace(s, st):
    """The house of the rulers: a courtyard with columns, terraces, a tower and gardens."""
    floor(s, -19.6, 19.6, -15.6, 15.6, "paving", (.86, .78, .64), .12)
    back = c.body(s, st, -19, 19, 6.4, 15.2, 10.4, floors=(5.2,), S=[c.dark(st, 0, 3.0, 4.2)] + c.panes(st, 6, 31, 6.6) + c.panes(st, 4, 24, 2.2), N=c.panes(st, 9, 34, 6.6), E=c.panes(st, 3, 5.6, 6.6), W=c.panes(st, 3, 5.6, 6.6))
    for k in (-1, 1):
        a, b = sorted((k * 19.0, k * 11.4))
        inner = "E" if k < 0 else "W"
        side = c.body(s, st, a, b, -12.4, 6.4, 6.2, skip="N", **{inner: [c.dark(st, q, 1.9, 3.0) for q in (-5.4, 0, 5.4)] + c.panes(st, 2, 5.4, 2.6)}, S=c.panes(st, 3, 4.8, 2.6), **{"W" if k < 0 else "E": c.panes(st, 7, 15.6, 3.2)})
        c.terrace(s, st, k * 15.2, -8.0, side, 5.4, 4.4, "cloth"), c.terrace(s, st, k * 15.4, 1.6, side, 4.6, 3.6, "vine" if k > 0 else "cloth")
        for y in (-11.2, -7.7, -4.2, -.7, 2.8):
            s.column(vec(k * 9.2, y, .12), 4.3, .34, "ionic")
        s.use("fixed", st.stone), s.block(*sorted((k * 11.5, k * 8.7)), -11.9, 6.4, 4.4, 5.0, "ashlar_fine", cap_strip="clay", bevel=.05)
        c.holy_pillar(s, k * 3.6, -13.2, 7.4, fire=True)
        drape(s, k * 6.6, 6.36, 9.6, w=2.0, h=4.6, emblem=st.emblem)
        cypress(s, k * 7.0, -8.6, 8.4), greenery(s, k * 7.2, 1.4, 1.2)
    top = c.body(s, st, -6.2, 6.2, 8.4, 14.8, 7.0, z=back, floors=(), S=c.panes(st, 4, 8.6, 2.6), N=c.panes(st, 4, 8.6, 2.6), E=c.panes(st, 2, 3, 2.6), W=c.panes(st, 2, 3, 2.6))
    c.terrace(s, st, 0, 11.4, top, 7.0, 4.4, "cloth"), c.terrace(s, st, -12.8, 10.6, back, 5.6, 4.4, "vine"), c.terrace(s, st, 12.8, 10.6, back, 5.6, 4.4, "cloth")
    for x in (-3.0, -1.0, 1.0, 3.0):
        s.column(vec(x * 1.5, 4.6, .12), 5.0, .40, "ionic")
    s.use("fixed", st.stone), s.block(-5.2, 5.2, 4.1, 6.5, 5.1, 5.8, "ashlar_fine", bevel=.05), band(s, -5.2, 5.2, 4.1, 6.4, 5.8, .7, "palmettes", (.70, .30, .22), .08)
    with s.here(0, -3.0, .1): t.fountain(s, 2.6, (.90, .86, .78))
    enclosure(s, st, [(-19, -14.6), (-3.2, -14.6)], 3.0, .8, "ashlar", st.stone, "stone"), enclosure(s, st, [(3.2, -14.6), (19, -14.6)], 3.0, .8, "ashlar", st.stone, "stone")
    colours(s, st, -15.4, 10.8, back, 5.4, (3.4, 2.0), garrison=(15.4, 10.8, back, 5.4))
    if s.detail < 2:
        for x, y, h in ((-5.0, -10.8, 8.0), (5.2, -11.2, 7.4), (-4.6, 1.2, 6.6), (4.8, .6, 7.2)):
            with s.here(x, y, .1): t.palm_of(s, h)
        with s.at(-7.6, -4.0, 90, .1): t.bench(s, 2.2, st.wood)
        with s.at(7.6, -4.4, -90, .1): t.vases(s, 5, 2.0, .6)


work("carthaginians/cenotaph", c.PUN)(cenotaph), look("structures/carthaginians/cenotaph", "carthaginians/cenotaph")
work("carthaginians/palace", c.PUN)(palace), look("structures/carthaginians/palace", "carthaginians/palace")


# Bare foundations ----------------------------------------------------------------------------------------------------------------------------------------

def stakes(s, w, d, stone=False):
    """Levelled earth with stakes and ropes, or a first course of stones."""
    s.use("fixed", (.60, .48, .34))
    x, y = w / 2, d / 2
    s.hexa([(-x, -y, -.6), (x, -y, -.6), (x, y, -.6), (-x, y, -.6)], [(-x + .5, -y + .5, .12), (x - .5, -y + .5, .12), (x - .5, y - .5, .12), (-x + .5, y - .5, .12)], "earth", "TESWN")
    corners = [(-x + .7, -y + .7), (x - .7, -y + .7), (x - .7, y - .7), (-x + .7, y - .7)]
    if stone:
        s.use("fixed", (.74, .69, .60))
        s.block(-x + .7, x - .7, -y + .7, y - .7, 0, .9, "rubble", bevel=.08)
        return
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        long = math.hypot(bx - ax, by - ay)
        n = max(1, round(long / 6))
        for i in range(n):
            px, py = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
            s.use("fixed", shade_of((.62, .46, .30), s.chance(.85, 1.15)))
            s.pole(vec(px, py, -.3), vec(px + s.chance(-.06, .06), py, 1.25), .10, .08, "wood", s.segments(6, 5, 4))
        if s.detail < 2:
            s.use("fixed", (.82, .74, .56)), s.pole(vec(ax, ay, .95), vec(bx, by, .95), .035, .035, "rope", 4)


for a in range(2, 10):
    for b in range(2, 10):
        work(f"sites/bare_{a}x{b}", a * 6.2, b * 6.2)(stakes), look(f"structures/fndn_{a}x{b}", f"sites/bare_{a}x{b}")
for a in (3, 6, 9):
    work(f"sites/bare_{a}x3_wall", a * 4.0, 5.0, True)(stakes), look(f"structures/fndn_{a}x3_wall", f"sites/bare_{a}x3_wall")
work("sites/bare_dock", 26.0, 14.0)(stakes), look("structures/fndn_dock_iber", "sites/bare_dock")


# Pieces of the campaign map -------------------------------------------------------------------------------------------------------------------------------------

def champion(s, who):
    """A figure on a base in the colour of its player."""
    s.use("fixed", (.80, .75, .66)), s.lathe(vec(0, 0, -.4), [(2.5, 0), (2.5, .8), (2.2, 1.0), (2.2, 1.5), (0, 1.5)], "ashlar_fine", s.segments(24, 14, 8))
    s.use("player"), s.lathe(vec(0, 0, .55), [(2.28, 0), (2.28, .34)], "linen", s.segments(24, 14, 8))
    with s.here(0, 0, 1.1):
        if who == "alexander":
            t.rider(s, 1.5, .3, t.BRONZE, "bronze", (.80, .75, .66))
        else:
            t.statue(s, size=1.7, high=.3, tint=t.BRONZE if who == "leonidas" else (.70, .66, .58), strip="bronze" if who == "leonidas" else "stone")
    s.flag(vec(0, 1.7, 1.0), 7.4, (2.6, 1.7), 0, emblem=5 if who == "leonidas" else 4, r=.09)


for name, who in (("army_mace_hero_alexander", "alexander"), ("army_mace_soldier", "soldier"), ("army_spart_hero_leonidas", "leonidas")):
    work("campaign/" + who, who)(champion), look("campaigns/units/" + name, "campaign/" + who)


def curtain(s):
    """Walls and towers around a small town."""
    r, n = 9.0, 8
    points = [(math.cos(i / n * TAU + math.pi / n) * r, math.sin(i / n * TAU + math.pi / n) * r) for i in range(n)]
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        s.use("fixed", (.80, .73, .60)), s.bar(vec(ax, ay, .9), vec(bx, by, .9), 1.0, 2.6, "ashlar")
        s.use("fixed", (.84, .77, .64))
        for k in range(5):
            f = (k + .5) / 5
            s.block(ax + (bx - ax) * f - .4, ax + (bx - ax) * f + .4, ay + (by - ay) * f - .4, ay + (by - ay) * f + .4, 2.2, 2.7, "ashlar")
    for x, y in points:
        s.use("fixed", (.82, .75, .62)), s.block(x - 1.0, x + 1.0, y - 1.0, y + 1.0, -.5, 3.6, "ashlar", bevel=.05)
        s.use("fixed", (.78, .44, .30)), s.lathe(vec(x, y, 3.6), [(1.5, 0), (0, 1.2)], "tiles", 4, start=math.pi / 4)


work("campaign/curtainwall")(curtain), look("campaigns/structures/hellenes/settlement_curtainwall", "campaign/curtainwall")


# Signs that only the editor shows --------------------------------------------------------------------------------------------------------------------------------------

STROKES = {"a": "ABCEFG", "b": "CDEFG", "c": "ADEF", "d": "BCDEG", "e": "ADEFG", "f": "AEFG", "g": "ACDEF", "h": "BCEFG", "i": "BC", "j": "BCDE", "k": "BCEFGH"}
PLACE = {"A": (0, 1, .5, .1), "B": (.5, .5, .1, .5), "C": (.5, -.5, .1, .5), "D": (0, -1, .5, .1), "E": (-.5, -.5, .1, .5), "F": (-.5, .5, .1, .5), "G": (0, 0, .5, .1), "H": (0, .5, .1, .3)}


def sign(s, letter):
    s.use("fixed", (.44, .30, .18)), s.pole(vec(0, 0, -.5), vec(0, 0, 5.4), .16, .13, "wood", 8)
    s.use("fixed", (.86, .72, .46)), s.block(-1.3, 1.3, -.16, .16, 3.2, 6.6, "planks", bevel=.05)
    s.use("fixed", (.62, .12, .08))
    for side in (0, 180):
        with s.here(0, 0, 4.9, side):
            for k in STROKES[letter]:
                x, z, w, h = PLACE[k]
                s.block(x * 1.1 - w - .06, x * 1.1 + w + .06, -.26, -.1, z * 1.15 - h - .06, z * 1.15 + h + .06, "linen")


for letter in STROKES:
    work("signs/" + letter, letter)(sign), look("props/special/common/marker_object_char_" + letter, "signs/" + letter)
