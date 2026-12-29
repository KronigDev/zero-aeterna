"""Paints all surfaces of buildings, rocks and things that stand around: masonry, plaster, roofs, wood, friezes, doors.

    python surfaces.py <output folder> [names]        (the Python inside Blender has everything that is needed)

Every surface is a tile of 1024 x 1024 pixels that covers 12 x 12 units and repeats in both directions; pictures are rasters of cells.
works_colour.png: colour, alpha is the share that takes the tint of the model. works_detail.png: normal, roughness, metal.
The tiles stand below each other in rows of eight; `kit.py` knows their numbers from LAYERS.
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [os.path.join(HERE, "..", "figures"), os.path.join(HERE, "..", "modelkit")]
import people_sheet as draw  # noqa: E402
from hellenic_sheet import blur, masonry, mix, noise, smooth, write_png  # noqa: E402

F, N, UNITS, TAU = np.float32, 1024, 12.0, 2 * math.pi
LAYERS = ["plaster", "plaster_worn", "ashlar", "ashlar_fine", "rubble", "polygonal", "drywall", "mudbrick", "brick", "glazed", "daub", "marble", "stone",
          "wood", "planks", "bark", "shingles", "wicker", "clay", "tiles", "thatch", "reed", "earth", "turf",
          "paving", "cobble", "gravel", "mosaic", "bronze", "iron", "linen", "carpet", "leather", "rope", "grain", "soil", "water", "snow", "leaf",
          "rock", "rock_layer", "rock_lime", "rock_sharp", "ore", "frieze_a", "frieze_b", "frieze_c", "doors", "windows", "murals", "coffers", "fruit", "dark", "fur", "skin", "ceramic",
          "embers", "moss", "relief", "bamboo", "tiles_round", "logs", "timbered", "scales",
          "bark_pine", "bark_birch", "bark_smooth", "bark_palm", "bark_date", "bark_oak", "bark_dead", "ice"]
COLUMNS = 8
X, Y = np.meshgrid(np.arange(N, dtype=F), np.arange(N, dtype=F))


class Layer(draw.Layer):
    def __init__(self, **k):
        super().__init__(N, N, **k)


def n(beta, seed, stretch=(1.0, 1.0), lowest=2.0):
    """`stretch`: how fine it is along x and along y."""
    return noise(N, N, beta, seed, stretch[::-1], lowest)


def wrapped(a, sigma):
    """Blur that goes on over the edges."""
    k = min(int(sigma * 3) + 2, N // 2)
    b = np.pad(a, k, mode="wrap")
    return blur(b, sigma)[k:-k, k:-k]


def crevices(s, strength=.35, wide=9):
    s.c = s.c * np.clip(1 + strength * (s.h - wrapped(s.h, wide)), .35, 1.35)[..., None]
    return s


def cells(count, seed, jitter=.9, warp=None, stretch=1.0):
    """Tileable cell pattern: distance to the border and a random number per cell."""
    rng = np.random.default_rng(seed)
    cy = max(1, round(count * stretch))
    offset = .5 + (rng.random((cy, count, 2)) - .5) * jitter
    ids = rng.random((cy, count))
    c = np.stack(((X + .5) / N * count, (Y + .5) / N * cy), -1)
    if warp is not None:
        c = c + warp
    cell = np.floor(c).astype(int)
    points, distances, numbers = [], [], []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            k = cell + (dx, dy)
            p = k + offset[k[..., 1] % cy, k[..., 0] % count]
            points.append(p), distances.append(((p - c) ** 2).sum(-1)), numbers.append(ids[k[..., 1] % cy, k[..., 0] % count])
    points, distances, numbers = np.stack(points), np.stack(distances), np.stack(numbers)
    nearest = distances.argmin(0)[None]
    home = np.take_along_axis(points, nearest[..., None], 0)[0]
    border = np.full((N, N), 9.0)
    for p in points:
        across = p - home
        length = np.hypot(across[..., 0], across[..., 1])
        ok = length > 1e-6
        border = np.minimum(border, np.where(ok, (((home + p) / 2 - c) * across).sum(-1) / np.where(ok, length, 1), 9))
    return border.astype(F), np.take_along_axis(numbers, nearest, 0)[0].astype(F)


def bricks(course, long, joint, seed, bond=.5, wobble=0.0, vary=.0):
    """Even bricks: how far from the joint (0..1), random number per brick, place in the brick."""
    x = X + (n(1.5, seed + 1) - .5) * wobble
    y = Y + (n(1.5, seed + 2) - .5) * wobble
    rows, columns = round(N / course), round(N / long)
    r = np.floor(y / N * rows)
    a = x / N * columns + bond * (r % 2) + vary * np.sin(r * 12.9898) * .5
    c = np.floor(a)
    u, v = a - c, y / N * rows - r
    dx, dy = np.minimum(u, 1 - u) * N / columns, np.minimum(v, 1 - v) * N / rows
    far = np.clip(np.minimum(dx, dy) / joint, 0, 1)
    number = np.random.default_rng(seed).random((rows + 1, columns + 1))[r.astype(int) % rows, c.astype(int) % columns]
    return far.astype(F), number.astype(F), u, v


def stones(s, face, tone, light, tilt, seed, mortar=(.62, .56, .47), rough=.30, vary=.30, edge=(.12, .75)):
    f = smooth(*edge, face)
    big, fine, grain = n(1.3, seed + 5), n(.8, seed + 6), n(.35, seed + 7)
    s.h = (f * (1.5 + .5 * light + .8 * tilt) + (big - .5) * rough * 2.4 * f + (fine - .5) * .5 + (grain - .5) * .22) * 1.6
    s.c = draw.grey((1 - vary / 2 + vary * light) * (.80 + .40 * big) * (.90 + .20 * fine), N, N)
    s.c = s.c * mix((1.04, 1.0, .94), (.97, 1.0, 1.01), tone)
    s.c = mix(np.array(mortar, F) * (.75 + .5 * fine)[..., None], s.c, f)
    s.t = f
    return crevices(s, .10, 14)


# Walls ------------------------------------------------------------------------------------------------------------------


def plaster():
    s = Layer(rough=.93)
    a, b, c = n(1.7, 1), n(1.0, 2), n(.4, 3)
    s.c = draw.grey(.86 + .16 * a + .07 * (b - .5), N, N)
    s.h = (b - .5) * 2.2 + (c - .5) * .5 + a * 2
    cracks = np.abs(n(1.3, 4) - .5)
    s.times(1 - .22 * (1 - smooth(.0, .012, cracks)) * smooth(.55, .75, n(1.6, 5)))
    s.times(1 - .10 * smooth(.62, .9, n(1.4, 6, (3, .6))))         # streaks of rain
    return s


def plaster_worn():
    s, below = plaster(), Layer(rough=.95)
    stones(below, *masonry(N, N, 11, course=(34, 64), width=(46, 110), radius=(14, 26)), 11)
    gone = smooth(.60, .635, n(1.45, 12) * .75 + n(.8, 13) * .25)
    edge = np.clip(gone * (1 - gone) * 4, 0, 1)
    s.c = mix(s.c * (1 - .18 * edge)[..., None], below.c * (.86, .80, .70), gone)
    s.h = mix((s.h + 5)[..., None], (below.h * .8)[..., None], gone)[..., 0]
    s.t = 1 - gone * .45
    return s


def ashlar():
    s = stones(Layer(rough=.88), *masonry(N, N, 21, course=(102, 103), width=(170, 270), radius=(9, 14), split=0, wobble=3), 21, vary=.20, rough=.16, mortar=(.55, .52, .47))
    chips = smooth(.76, .86, n(.9, 29))
    s.h -= chips * 1.6
    s.times(1 - .14 * chips)
    return s


def ashlar_fine():
    return stones(Layer(rough=.74), *masonry(N, N, 31, course=(64, 65), width=(128, 200), radius=(5, 7), split=0, wobble=1), 31, vary=.12, rough=.07, mortar=(.60, .58, .54))


def rubble():
    return stones(Layer(rough=.95), *masonry(N, N, 41, course=(38, 86), width=(44, 120), radius=(18, 36), split=.32, wobble=30), 41, vary=.42, edge=(.03, .42))


def polygonal():
    warp = np.stack((n(1.6, 51) - .5, n(1.6, 52) - .5), -1) * .5
    far, number = cells(9, 50, .95, warp)
    second = np.random.default_rng(53).random(4096)[(number * 4095).astype(int)]
    return stones(Layer(rough=.92), np.clip(far * 5.5, 0, 1), number, second, (n(1.8, 54) - .5) * 1.5, 50, vary=.26, mortar=(.34, .31, .27), edge=(.05, .55))


def drywall():
    return stones(Layer(rough=.96), *masonry(N, N, 61, course=(15, 34), width=(56, 170), radius=(7, 14), split=.12, wobble=14), 61, vary=.40, mortar=(.36, .33, .28))


def mudbrick():
    s = Layer(rough=.97)
    far, number, u, v = bricks(36, 93, 9, 71, wobble=9, vary=.3)
    f = smooth(.0, .9, far)
    a, b, c = n(1.6, 74), n(.9, 75), n(.35, 76)
    s.h = f * 2.6 * (.7 + .5 * number) + (b - .5) * 2.4 + (c - .5) * .6
    s.c = draw.grey((.70 + .22 * number) * (.82 + .36 * a) * (.9 + .2 * b) * (.80 + .20 * f), N, N) * mix((1.05, .99, .90), (.98, 1.0, 1.0), number)
    straw = smooth(.80, .86, n(.55, 77, (6, 1))) + smooth(.80, .86, n(.55, 78, (1, 6)))
    s.c = mix(s.c, (.98, .90, .66), np.clip(straw, 0, 1) * .35)
    worn = smooth(.58, .74, n(1.7, 79))
    s.h = s.h * (1 - .6 * worn)
    return crevices(s, .06, 12)


def brick():
    s = Layer(rough=.90)
    far, number, u, v = bricks(22.3, 73, 3.4, 81, wobble=2, vary=.2)
    f = smooth(.25, .95, far)
    a, c = n(1.5, 84), n(.4, 85)
    s.h = f * 2.4 * (.8 + .4 * number) + (c - .5) * .7
    s.c = draw.grey((.66 + .34 * number) * (.86 + .28 * a), N, N) * mix((1.08, .96, .90), (.94, 1.0, 1.06), np.modf(number * 7.3)[0])
    s.c, s.t = mix((.70, .66, .58), s.c, f), f
    return crevices(s, .10, 8)


def glazed():
    s = Layer(rough=.26)
    far, number, u, v = bricks(32, 85.3, 3.0, 91, vary=.0)
    f = smooth(.2, .95, far)
    s.h = f * 2.2 * (.85 + .3 * number) + n(1.4, 94) * 1.2
    s.c = draw.grey((.74 + .26 * number) * (.88 + .24 * n(1.2, 95)), N, N)
    s.c, s.t = mix((.50, .45, .38), s.c, f), f
    s.r += .5 * (1 - f) + .2 * smooth(.7, .8, n(1.2, 96))
    return s


def daub():
    s = Layer(rough=.98)
    a, b, c = n(1.8, 101), n(1.1, 102), n(.5, 103)
    s.h = a * 9 + (b - .5) * 5 + (c - .5) * 1.0
    s.c = draw.grey(.78 + .24 * a + .10 * (b - .5), N, N)
    for i, q in enumerate(((5, .8), (.8, 5), (4, 3))):
        straw = smooth(.83, .88, n(.5, 105 + i, q))
        s.c, s.h = mix(s.c, (1.0, .92, .66), straw * .55), s.h + straw * .7
    cracks = 1 - smooth(.0, .012, np.abs(n(1.25, 109) - .5))
    s.h -= cracks * 1.6
    s.times(1 - .30 * cracks)
    return s


def marble():
    s = Layer(rough=.34)
    a = n(1.7, 111)
    vein = 1 - smooth(.0, .035, np.abs(n(1.5, 112) + .15 * n(.8, 113) - .575))
    fine = 1 - smooth(.0, .012, np.abs(n(1.3, 114) - .5))
    s.c = draw.grey(.92 + .10 * a, N, N) * mix((1, 1, 1), (.80, .82, .86), np.clip(vein * .55 + fine * .25, 0, 1))
    s.h = n(1.0, 115) * .6
    s.r += .15 * n(1.2, 116)
    return s


def stone():
    s = Layer(rough=.86)
    a, b, c = n(1.6, 121), n(.8, 122), n(.3, 123)
    s.c = draw.grey(.82 + .20 * a + .10 * (b - .5) + .05 * (c - .5), N, N)
    s.h = (b - .5) * 2.0 + (c - .5) * .8
    pits = smooth(.80, .87, n(.7, 124))
    s.h -= pits * 1.4
    s.times(1 - .16 * pits)
    return s


# Wood and what grows ------------------------------------------------------------------------------------------------------


def grain_of(seed, along, knots=14, bend=26.0):
    """Lines of wood that flow around knots; `along` is the axis of the fibres."""
    a, b = (X, Y) if along == "x" else (Y, X)
    rng = np.random.default_rng(seed)
    b = b + (n(1.9, seed + 1, (.35, 1) if along == "x" else (1, .35)) - .5) * bend * 2
    dark = np.zeros((N, N), F)
    for _ in range(knots):
        ka, kb, r = rng.random() * N, rng.random() * N, rng.uniform(5, 12)
        da, db = (a - ka + N / 2) % N - N / 2, (b - kb + N / 2) % N - N / 2
        d = np.hypot(da * .35, db)
        b = b + np.sign(db) * r * np.exp(-(d / (r * 2.4)) ** 2)
        dark = np.maximum(dark, 1 - smooth(r * .4, r, np.hypot(da * .6, db)))
    rings = (np.sin(b * TAU / 21.33 + 5 * n(1.4, seed + 2, (.3, 1) if along == "x" else (1, .3))) * .5 + .5) ** 2
    fine = n(.6, seed + 3, (.06, 1.6) if along == "x" else (1.6, .06))
    return rings, fine, dark


def wood():
    s = Layer(rough=.86)
    rings, fine, dark = grain_of(131, "x")
    s.c = draw.grey(.90 - .16 * rings + .22 * (fine - .5), N, N) * (1 - .55 * dark)[..., None] * (.88 + .24 * n(1.6, 135))[..., None]
    split = smooth(.80, .86, n(.7, 136, (.05, 2)))
    s.h = -rings * 1.2 + (fine - .5) * 1.8 - split * 2.6
    s.times(1 - .35 * split)
    return s


def planks():
    s = Layer(rough=.88)
    rings, fine, dark = grain_of(141, "y", 26)
    rng = np.random.default_rng(142)
    cuts = np.cumsum(np.r_[0, rng.uniform(56, 92, 14)])
    cuts *= N / cuts[-1]
    k = np.searchsorted(cuts, X[0], side="right") - 1
    k = np.clip(k, 0, 13)
    tone, high = rng.random(14)[k], rng.random(14)[k]
    d = np.minimum(X[0] - cuts[k], cuts[k + 1] - X[0])
    gap = np.broadcast_to(1 - smooth(.6, 3.4, d), (N, N))
    s.c = draw.grey((.72 + .26 * tone[None]) * (.94 - .15 * rings + .20 * (fine - .5)), N, N) * (1 - .5 * dark)[..., None]
    s.c = s.c * (1 - .72 * gap)[..., None] * mix((1.04, 1, .95), (.96, 1, 1.05), np.broadcast_to(high, (N, N)))
    s.h = high[None] * 2.2 - rings * .8 + (fine - .5) * 1.4 - gap * 6
    for y in (120, 632):                # nails
        for i in range(14):
            for q in (.25, .75):
                r = np.hypot(X - (cuts[i] + (cuts[i + 1] - cuts[i]) * q), Y - y)
                on = 1 - smooth(2.2, 3.6, r)
                s.c, s.t, s.h = mix(s.c, (.20, .18, .17), on), s.t * (1 - on), s.h + on * 1.6
    return s


def bark():
    s = Layer(rough=.97)
    a = n(1.0, 151, (2.6, .35))
    ridge = 1 - np.abs(a - .5) * 2
    s.h = ridge ** 2 * 7 + (n(.6, 152) - .5) * 1.6
    s.c = draw.grey(.40 + .62 * ridge ** 1.6 + .14 * (n(1.4, 153) - .5), N, N) * mix((1.0, 1.0, 1.0), (.95, 1.02, .93), smooth(.6, .8, n(1.7, 154)))
    return s


def shingles():
    s = Layer(rough=.92)
    course = N / 14
    r = np.floor(Y / course)
    v = Y / course - r
    rng = np.random.default_rng(161)
    s.h, tone = np.zeros((N, N), F), np.zeros((N, N), F)
    gap = np.zeros((N, N), F)
    for i in range(14):
        cuts = np.cumsum(np.r_[0, rng.uniform(26, 50, 27)])
        cuts *= N / cuts[-1]
        k = np.clip(np.searchsorted(cuts, X[0], side="right") - 1, 0, 26)
        rows = slice(int(np.ceil(i * course)), int(np.ceil((i + 1) * course)))
        t, end = rng.random(27)[k], rng.uniform(.86, 1.0, 27)[k]
        d = np.minimum(X[0] - cuts[k], cuts[k + 1] - X[0])
        tone[rows] = t
        gap[rows] = np.maximum(1 - smooth(.4, 2.2, d)[None], smooth(0, .03, v[rows] - end[None]))
        s.h[rows] = v[rows] * 7 + t * 2
    fine = n(.6, 162, (1.8, .08))
    s.h += (fine - .5) * 2 - gap * 6
    s.c = draw.grey((.60 + .36 * tone) * (.82 + .3 * v) * (.88 + .24 * fine) * (1 - .62 * gap), N, N)
    return s


def wicker():
    s = Layer(rough=.94)
    p, q = 32.0, 16.0
    column = np.floor(X / p)
    row = np.floor(Y / q)
    v, u = (Y / q) % 1 - .5, (X / p) % 1 - .5
    over = ((row + column) % 2) * 2 - 1
    s.h = np.sqrt(np.clip(1 - (v * 2) ** 2, 0, 1)) * 3 + over * np.cos(u * math.pi) * 2.4
    s.c = draw.grey(.42 + .13 * s.h.clip(0, 6) / 1.4, N, N) * (.84 + .32 * np.random.default_rng(171).random((64, 32))[row.astype(int) % 64, column.astype(int) % 32])[..., None] * (.88 + .24 * n(.6, 172, (.2, 2)))[..., None]
    return s


# Roofs ----------------------------------------------------------------------------------------------------------------------


def clay():
    s = Layer(rough=.90)
    a, b, c = n(1.6, 181), n(.9, 182), n(.35, 183)
    s.c = draw.grey(.80 + .26 * a + .16 * (b - .5) + .05 * (c - .5), N, N)
    s.c = mix(s.c, (.80, .84, .70), smooth(.72, .86, n(1.1, 184)) * .45)
    s.c = mix(s.c, (.42, .36, .32), smooth(.72, .9, n(1.3, 185)) * .35)
    s.h = (b - .5) * 1.8 + (c - .5) * .9
    return s


def tiles():
    """A finished roof of pan and cover tiles for models seen from afar; it runs down along the picture."""
    s = Layer(rough=.90)
    p, course = N / 18, N / 12          # the same size as the tiles of `kit.py`
    c, r = np.floor(X / p), np.floor(Y / course)
    u, v = X / p - c - .5, Y / course - r
    k = np.random.default_rng(191).random((12, 36))
    cover = np.abs(u) < .24
    round_ = np.where(cover, np.sqrt(np.clip(1 - (u / .24) ** 2, 0, 1)) * 8 + 3, -np.sqrt(np.clip(1 - ((np.abs(u) - .5) / .30) ** 2, 0, 1)) * 2)
    tone = k[r.astype(int) % 12, (c * 2 + cover).astype(int) % 36]
    s.h = round_ + v * 3.5 + (n(.8, 192) - .5) * 1.4
    edge = np.maximum(1 - smooth(.0, .10, v), 1 - smooth(.0, .06, np.abs(np.abs(u) - .25)))
    s.c = draw.grey((.62 + .40 * tone) * (.86 + .28 * n(1.5, 193)) * (1 - .52 * edge) * np.where(cover, 1.06, .74), N, N)
    s.c = s.c * mix((1.06, .98, .90), (.94, 1.0, 1.06), np.modf(tone * 5.7)[0])
    s.c = mix(s.c, (.60, .62, .44), smooth(.70, .84, n(1.2, 194)) * .35)
    return s


def thatch_of(seed, rows, stretch, ragged):
    s = Layer(rough=.97)
    course = N / rows
    y = Y + (n(1.1, seed, (4, .4)) - .5) * ragged
    v = (y / course) % 1
    fibre, big = n(.7, seed + 1, stretch), n(1.2, seed + 2, (3.0, .4))
    s.h = v * 9 + (fibre - .5) * 5 + big * 4
    s.c = draw.grey((.52 + .42 * fibre + .22 * big) * (.62 + .46 * v), N, N)
    s.c = s.c * mix((1.03, 1.0, .93), (.95, .95, .93), smooth(.5, .8, n(1.7, seed + 3)))
    return s


def thatch():
    return thatch_of(201, 6, (3.4, .10), 80)


def reed():
    s = thatch_of(211, 9, (1.9, .06), 60)
    return s


def earth():
    s = Layer(rough=.98)
    a, b, c = n(1.8, 221), n(1.0, 222), n(.4, 223)
    far, number = cells(26, 224, .95, np.stack((n(1.4, 225) - .5, n(1.4, 226) - .5), -1) * 1.0)
    crack = (1 - smooth(.0, .035, far)) * smooth(.45, .65, n(1.6, 227))
    s.h = a * 5 + (b - .5) * 3.4 + (c - .5) * 1.0 - crack * 2.2
    s.c = draw.grey((.82 + .22 * a + .12 * (b - .5)) * (1 - .30 * crack), N, N)
    pebbles = smooth(.84, .88, n(.8, 228))
    s.h, s.c = s.h + pebbles * 1.5, mix(s.c, (.80, .78, .74), pebbles * .5)
    return s


def turf():
    """Grass that has its own colour; the tint only shifts it a little."""
    s = Layer(rough=.96)
    warp = np.stack((n(1.4, 233) - .5, n(1.4, 234) - .5), -1) * 1.4
    far, number = cells(26, 235, .95, warp)          # tufts
    small, other = cells(70, 236, .95, warp * 2.4)
    blades = n(.30, 231, (2.6, .4)) * .5 + n(.30, 237, (.5, 2.4)) * .5
    wide = n(1.6, 232)
    dome = np.sqrt(np.clip(far * 2.2, 0, 1))
    s.h = dome * 7 + np.sqrt(np.clip(small * 3, 0, 1)) * 4 + blades * 7
    fresh, dry = smooth(.35, .75, wide), smooth(.62, .86, n(1.7, 238))
    s.c = mix((.29, .34, .15), (.40, .45, .20), fresh) * np.ones((N, N, 1), F)
    s.c = mix(s.c, (.54, .50, .28), dry * .55)
    s.c = s.c * (.62 + .22 * dome + .34 * blades + .20 * (number - .5) + .16 * (other - .5))[..., None]
    bloom = (other > .965) & (small > .22)           # a few small flowers
    s.c = mix(s.c, mix((.90, .84, .50), (.92, .90, .84), number > .5), bloom * .8)
    s.t = np.full((N, N), .30, F)
    return crevices(s, .10, 7)


# Floors -------------------------------------------------------------------------------------------------------------------------


def paving():
    s = stones(Layer(rough=.84), *masonry(N, N, 241, course=(80, 160), width=(110, 240), radius=(12, 22), split=.25, wobble=12), 241, vary=.26, rough=.14, mortar=(.44, .40, .32), edge=(.1, .45))
    return s


def cobble():
    warp = np.stack((n(1.6, 251) - .5, n(1.6, 252) - .5), -1) * .6
    far, number = cells(19, 250, .8, warp)
    dome = np.sqrt(np.clip(far * 2.6, 0, 1))
    s = stones(Layer(rough=.90), np.clip(far * 4.5, 0, 1), number, np.modf(number * 7.7)[0], dome - .5, 250, vary=.40, mortar=(.42, .37, .29), edge=(.05, .6))
    return s


def gravel():
    s = Layer(rough=.95)
    s.h, light, tone = np.zeros((N, N), F), np.full((N, N), .55, F), np.zeros((N, N), F)
    for i, count in enumerate((60, 38, 24)):
        far, number = cells(count, 261 + i, .95)
        on = smooth(.04, .20, far) * (np.modf(number * 9.1)[0] < (1.0, .55, .28)[i])
        s.h = np.where(on > .1, np.sqrt(on) * (3 + 2.4 * i) + i, s.h)
        light, tone = mix(light[..., None], (.58 + .42 * number)[..., None], on)[..., 0], np.where(on > .5, number, tone)
    s.c = draw.grey(light * (.90 + .2 * n(.5, 266)), N, N) * mix((1.05, 1, .92), (.94, 1, 1.05), tone)
    return crevices(s, .06, 7)


def mosaic():
    """A floor of small cubes: a field of circles with rosettes, framed by a plait."""
    s = Layer(rough=.55)
    q = 8.0
    cx, cy = np.floor(X / q), np.floor(Y / q)
    u, v = (cx + .5) * q / N * 4, (cy + .5) * q / N * 4
    a, b = u % 1 - .5, v % 1 - .5
    d, w = np.hypot(a, b), np.arctan2(b, a)
    light, red, blue, black, gold = (.90, .85, .74), (.62, .22, .14), (.20, .32, .46), (.13, .12, .12), (.82, .62, .28)
    c = np.full((N, N, 3), light, F)
    flower = d < .19 + .055 * np.cos(8 * w)
    for on, colour in (((d > .40) & (d < .455), black), ((d > .33) & (d < .36), red), (flower, blue), (d < .07, gold), ((np.abs(a) + np.abs(b) > .80), red), ((np.abs(a) + np.abs(b) > .90), gold), (np.minimum(.5 - np.abs(a), .5 - np.abs(b)) < .016, black)):
        c[on] = colour
    k = np.random.default_rng(271).random((128, 128))[cy.astype(int) % 128, cx.astype(int) % 128]
    far = np.minimum(np.minimum(X % q, q - X % q), np.minimum(Y % q, q - Y % q))
    f = smooth(.3, 1.6, far)
    s.c = mix((.52, .48, .42), c * (.78 + .36 * k)[..., None], f)
    s.h, s.t = f * (1.2 + .8 * k), np.zeros((N, N), F)
    return s


# Metal, cloth and fillings ----------------------------------------------------------------------------------------------------------


def bronze():
    s = Layer(rough=.36, metal=.95)
    far, number = cells(34, 281, .9)
    s.h = -np.exp(-(far * 4) ** 2) * .9 + n(1.2, 282) * 1.4
    s.c = draw.grey(.84 + .16 * n(1.4, 283) + .06 * number, N, N)
    green = smooth(.66, .80, n(1.3, 284))
    s.c, s.r, s.m = mix(s.c, (.46, .66, .56), green * .35), s.r + green * .35 + .12 * n(.8, 285), s.m * (1 - .6 * green)
    return s


def iron():
    s = Layer(rough=.58, metal=.8)
    a = n(1.2, 291)
    s.c = draw.grey(.66 + .30 * a, N, N)
    rust = smooth(.60, .78, n(1.3, 292))
    s.c, s.r, s.m = mix(s.c, (.52, .30, .18), rust * .6), s.r + rust * .3, s.m * (1 - .8 * rust)
    s.h = (n(.7, 293) - .5) * 2.2
    return s


def linen():
    s = Layer(rough=.93)
    s.h = np.sin(X * TAU / 4) * np.sin(Y * TAU / 4) * .8 + n(.5, 301, (.1, 2)) * .8 + n(.5, 302, (2, .1)) * .8 + n(1.8, 303) * 7
    s.c = draw.grey(.80 + .24 * n(1.7, 304) + .10 * (n(.5, 305, (.1, 2)) - .5) + .10 * (n(.5, 306, (2, .1)) - .5), N, N)
    return s


def carpet():
    s = linen()
    q = N / 4
    a, b = np.abs((X % q) - q / 2) / (q / 2), np.abs((Y % q) - q / 2) / (q / 2)
    cream, blue, gold = (.93, .86, .70), (.13, .22, .38), (.84, .62, .28)
    k = np.maximum(a, b)
    d, w = np.hypot(a, b), np.arctan2(b, a)
    for on, colour in (((k > .84) & (k < .93), blue), ((k > .74) & (k < .80), cream), ((np.abs(a + b - .62) < .05), gold), (d < .26 + .07 * np.cos(8 * w), cream), (d < .12, blue), ((k > .80) & (k < .84) & ((np.floor((X + Y) / 16) % 2) == 0), gold)):
        s.c = np.where(on[..., None], np.array(colour, F) * (.85 + .3 * s.c.mean(axis=2) - .1)[..., None], s.c)
        s.t = np.where(on, 0, s.t)
    s.h += np.sin(Y * TAU / 6) * .8
    return s


def leather():
    s = Layer(rough=.72)
    far, number = cells(90, 311, .95)
    s.h = smooth(.0, .25, far) * 1.0 + n(1.6, 312) * 4
    s.c = draw.grey(.72 + .34 * n(1.6, 313) + .06 * number, N, N)
    return s


def rope():
    s = Layer(rough=.96)
    k = ((X + Y * 1.0) / 16) % 1
    s.h = np.sqrt(np.clip(1 - (k * 2 - 1) ** 2, 0, 1)) * 4 + n(.5, 321) * 1.5
    s.c = draw.grey(.42 + .13 * s.h, N, N)
    return s


def grain():
    """Heaps of corn."""
    s = Layer(rough=.88)
    far, number = cells(74, 331, .95, None, 1.6)
    s.h = np.sqrt(np.clip(far * 3, 0, 1)) * 3.4 + n(1.5, 332) * 5
    s.c = draw.grey(.40 + .50 * np.sqrt(np.clip(far * 3, 0, 1)) + .16 * number, N, N)
    return s


def soil():
    s = Layer(rough=.98)
    furrow = np.sin(X * TAU / 64) * .5 + .5
    a, b = n(1.0, 341), n(.6, 342)
    s.h = furrow * 9 + a * 7 + b * 2.4
    s.c = draw.grey(.50 + .30 * furrow + .30 * a + .10 * (b - .5), N, N)
    return s


def water():
    s = Layer(rough=.05)
    s.h = n(1.7, 351) * 9
    s.c = draw.grey(.80 + .15 * n(1.7, 352), N, N)
    return s


def snow():
    s = Layer(rough=.72)
    s.h = n(1.7, 361) * 12 + n(.5, 362) * .8
    s.c = np.full((N, N, 3), (.96, .98, 1.0), F) * (.90 + .12 * n(1.6, 363))[..., None]
    s.t = np.full((N, N), .25, F)
    return s


def leaf():
    s = Layer(rough=.62)
    p = 128.0
    u, v = (X % p) / p - .5, (Y % p) / p
    side = np.abs(np.sin((v * 9 + np.abs(u) * 6) * math.pi))
    s.h = -(1 - smooth(.0, .06, np.abs(u))) * 2 + side * .8
    s.c = draw.grey(.70 + .22 * side + .22 * (n(1.4, 371) - .5) + .10 * (1 - smooth(.0, .05, np.abs(u))), N, N)
    return s


# Rock ----------------------------------------------------------------------------------------------------------------------------


def cracks(seed, count, wide=.05, warp=.9):
    far, number = cells(count, seed, .95, np.stack((n(1.7, seed + 1) - .5, n(1.7, seed + 2) - .5), -1) * warp * 2)
    return 1 - smooth(.0, wide, far), number


def rock():
    s = Layer(rough=.90)
    a, b, c = n(1.9, 381), n(1.1, 382), n(.4, 383)
    k1, m1 = cracks(384, 5, .035)
    k2, m2 = cracks(387, 13, .05)
    s.h = a * 22 + m1 * 9 + m2 * 4 + (b - .5) * 7 + (c - .5) * 1.8 - k1 * 7 - k2 * 2.5
    s.c = draw.grey((.74 + .20 * a + .14 * m1 + .08 * m2 + .16 * (b - .5) + .10 * (c - .5)) * (1 - .45 * k1) * (1 - .22 * k2), N, N)
    speck = smooth(.74, .80, n(.25, 390))
    s.c = mix(s.c, (.32, .32, .34), speck * .35)
    s.c = mix(s.c, (.70, .72, .52), smooth(.70, .82, n(1.2, 391)) * .30)
    return s


def rock_layer():
    s = Layer(rough=.94)
    y = Y + (n(1.8, 401, (.5, 1)) - .5) * 120
    bands = np.interp(y % N, np.arange(N), wrapped(np.random.default_rng(402).random((N, 1)).astype(F).repeat(N, 1), 5)[:, 0])
    bands = (bands - bands.min()) / (bands.max() - bands.min())
    a, b, c = n(1.6, 403), n(.9, 404, (.6, 1.4)), n(.35, 405)
    steps = np.floor(bands * 6) / 6
    s.h = steps * 16 + a * 9 + (b - .5) * 7 + (c - .5) * 1.4
    s.c = draw.grey(.66 + .26 * bands + .22 * (a - .5) + .20 * (b - .5) + .05 * (c - .5), N, N) * mix((1.05, .98, .92), (.97, 1.0, 1.0), bands)
    k, _ = cracks(406, 6, .02)
    s.h, s.c = s.h - k * 5, s.c * (1 - .35 * k)[..., None]
    return crevices(s, .02, 9)


def rock_lime():
    s = Layer(rough=.88)
    a, b, c = n(1.8, 411), n(1.0, 412), n(.4, 413)
    k1, m1 = cracks(414, 6, .05)
    pits = smooth(.70, .82, n(.9, 417))
    s.h = a * 18 + (b - .5) * 9 + m1 * 6 - k1 * 8 - pits * 4 + (c - .5) * 1.4
    s.c = draw.grey((.86 + .18 * (a - .5) + .16 * (b - .5) + .07 * m1) * (1 - .42 * k1) * (1 - .24 * pits), N, N)
    s.c = mix(s.c, (.80, .66, .46), smooth(.66, .84, n(1.4, 418)) * .30)
    return s


def rock_sharp():
    s = Layer(rough=.84)
    x = X * .8 + Y * .6
    slate = n(.8, 421, (.35, 2.2))
    a, c = n(1.8, 422), n(.4, 423)
    k1, m1 = cracks(424, 7, .03, 1.4)
    s.h = a * 20 + slate * 14 + m1 * 10 - k1 * 6 + (c - .5) * 1.4
    s.c = draw.grey((.60 + .22 * a + .30 * slate + .16 * m1) * (1 - .42 * k1), N, N) * (.97, 1.0, 1.03)
    return crevices(s, .02, 10)


def ore():
    """Rock with veins and lumps of metal; the tint colours the metal."""
    s = rock()
    s.c = s.c * .62
    vein = smooth(.955, .985, 1 - np.abs(n(1.35, 431) + .10 * n(.6, 432) - .55)) * smooth(.35, .55, n(1.6, 433))
    lumps = smooth(.70, .76, n(.95, 434))
    m = np.clip(vein + lumps, 0, 1)
    glint = n(.3, 435)
    s.c = mix(s.c, draw.grey(.70 + .45 * glint, N, N), m)
    s.t, s.m, s.r = m, m * .95, s.r * (1 - m) + (.28 + .3 * glint) * m
    s.h += m * (4 + 5 * glint)
    return s


# Friezes -------------------------------------------------------------------------------------------------------------------------------
# Eight bands of 128 pixels (1.5 units) each; they repeat along x.


def picture(function, w, h):
    """A drawing of people_sheet in w x h pixels."""
    m = function()
    if isinstance(m, (tuple, list)):    # several masks, perhaps with colours
        m = np.logical_or.reduce([q[0] if isinstance(q, tuple) else q for q in m])
    m = np.asarray(m, F)
    k = draw.N
    return m[:k // h * h, :k // w * w].reshape(h, k // h, w, k // w).mean(axis=(1, 3))


def border_band(name):
    keep = draw.grid
    try:
        draw.grid = lambda h, w=draw.W: tuple(a / f for a, f in zip(keep(h, w), (4.0, 1.0)))
        s = draw.border(name, 128)
        return s.t[:, :N]
    finally:
        draw.grid = keep


def bands(names, inks):
    s = stone()
    for i, name in enumerate(names):
        rows = slice(i * 128, i * 128 + 128)
        mask, relief = BANDS[name]() if name in BANDS else (1 - border_band(name), 0)
        ink = inks.get(name)
        if ink:
            s.c[rows] = mix(s.c[rows], np.array(ink, F) * (.80 + .4 * n(1.0, 440 + i)[rows])[..., None], np.clip(mask, 0, 1))
            s.t[rows] = 1 - np.clip(mask, 0, 1)
        s.h[rows] += mask * (relief or 1.2)
        if relief:
            around = blur(np.pad(mask, 8, mode="wrap"), 4)[8:-8, 8:-8]
            s.c[rows] *= (1 - .42 * np.clip(around - mask, 0, 1))[..., None]
    return s


V, U = (Y[:128] + .5) / 128, X[:128] / 128.0


def egg_dart():
    a = (U * 2) % 1 - .5
    egg = np.hypot(a / .30, (V - .30) / .42) < 1
    shell = (np.hypot(a / .42, (V - .28) / .58) < 1) & (np.hypot(a / .35, (V - .28) / .50) > 1)
    dart = (np.abs(np.abs(a) - .5) < .05 * (1 - V)) & (V > .1)
    m = np.where(egg, np.sqrt(np.clip(1 - np.hypot(a / .30, (V - .30) / .42) ** 2, 0, 1)), 0) + shell * .6 + dart * .7
    return (m * (V < .84) + (V > .88) * .9).astype(F), 7


def dentils():
    a = (U * 4) % 1
    return ((a < .58) & (V > .16) & (V < .62)).astype(F) + (V > .80) * .8 + (V < .10) * .9, 6


def triglyphs():
    a = (U * .5) % 1
    tri = a < .36
    groove = np.abs(((a / .36 * 3) % 1) - .5) > .36
    disc_ = np.hypot((a - .68) * 2, V - .52)
    m = np.where(tri, .9 - .5 * groove, 0) + np.where((~tri) & (disc_ < .30), .7 - .3 * (np.abs(disc_ - .18) < .03), 0)
    return (m * (V > .12) * (V < .92) + (V <= .10) * 1.0).astype(F), 7


def palmettes():
    a, b = (U % 1 - .5) * 2, (.92 - V) * 1.25
    d, w = np.hypot(a, b), np.arctan2(a, b)
    fan = (d < .82 - .1 * np.abs(w)) & (d > .22) & (np.abs(((w / math.pi * 9) % 1) - .5) < .34) & (np.abs(w) < 1.45)
    other = (U + .5) % 1 - .5
    bud = (np.abs(other * 2) < .20 * np.sqrt(np.clip(1 - ((b - .45) / .5) ** 2, 0, 1)))
    curl = np.abs(np.hypot(a * 1.0, b - .04) - 1.0) < .035
    return (fan | (d < .16) | bud | curl | (V > .94)).astype(F), 0


def rosettes():
    a, b = (U % 1 - .5), V - .5
    d, w = np.hypot(a, b), np.arctan2(b, a)
    return ((d < .30 + .07 * np.cos(12 * w)) & (d > .10) | (d < .07) | (np.abs(V - .06) < .03) | (np.abs(V - .94) < .03)).astype(F), 4


def tiled(functions, w=128):
    row = np.concatenate([picture(f, w, 128) for f in functions], axis=1)
    return np.tile(row, (1, N // row.shape[1] + 1))[:, :N]


def beasts_walking():
    return tiled([draw.lion]) + (V > .95) + (V < .05), 5


def horses():
    return tiled([draw.horse]) + (V > .95) + (V < .05), 5


def elephants():
    return tiled([draw.elephant]) + (V > .95) + (V < .05), 5


def glyphs():
    """Signs of an invented hieroglyphic script."""
    L, D, P, R = draw.line, draw.disc, draw.poly, draw.ring
    signs = [lambda: L([(-.6, .5), (0, .7), (.6, .5)], .07) | L([(0, .6), (0, -.7)], .06) | L([(-.4, -.7), (.4, -.7)], .07),
             lambda: draw.horus(), lambda: R(.30, .07, 0, .42) | L([(0, .15), (0, -.8)], .08) | L([(-.45, -.1), (.45, -.1)], .08),
             lambda: L([(-.7, .3), (-.35, .5), (0, .3), (.35, .5), (.7, .3)], .06) | L([(-.7, -.1), (-.35, .1), (0, -.1), (.35, .1), (.7, -.1)], .06) | L([(-.7, -.5), (-.35, -.3), (0, -.5), (.35, -.3), (.7, -.5)], .06),
             lambda: draw.shape([(-.5, -.5), (-.1, .4), (.1, .75), (.35, .55), (.2, .3), (.45, -.1), (.2, -.5)]) | L([(.0, -.5), (0, -.8)], .05) | L([(.2, -.5), (.2, -.8)], .05),
             lambda: D(0, .2, .45) & ~D(0, .2, .25) | P([(-.6, -.8), (.6, -.8), (.6, -.55), (-.6, -.55)]),
             lambda: L([(-.5, -.8), (-.5, .5), (-.2, .8), (.1, .5)], .08) | L([(.4, -.8), (.4, .8)], .08),
             lambda: P([(-.7, -.6), (0, .7), (.7, -.6)]) & ~P([(-.35, -.42), (0, .28), (.35, -.42)])]
    return tiled(signs), 0


def winged_suns():
    wide = np.concatenate([picture(lambda: draw.winged_disc(), 256, 128)], axis=1)
    return np.tile(wide, (1, 4))[:, :N], 0


def rail():
    """Fence of a stupa: posts with rosettes and three cross bars."""
    a = (U * 1.0) % 1
    post = a < .34
    r = np.hypot(a - .17, V - .5)
    bars = np.abs(((V * 3) % 1) - .5) < .34
    m = np.where(post, .9 - .4 * ((r < .13) & (r > .05)), bars * .6)
    return (m * (V > .08) + (V <= .06) * 1.0).astype(F), 7


def knots():
    a, b = (U * 1.0) % 1 * TAU, (V - .5) * 2
    one, two = np.abs(b - .52 * np.sin(a)), np.abs(b + .52 * np.sin(a))
    over = np.cos(a) > 0
    m = np.where(over, np.where(one < .17, 1.0, (two < .17) * .6), np.where(two < .17, 1.0, (one < .17) * .6))
    return (m + (np.abs(V - .04) < .03) + (np.abs(V - .96) < .03)).astype(F), 5


def leiwen():
    """Square spirals of China."""
    a, b = (U * 2) % 1 * 9, (V - .08) / .84 * 9
    c, r = np.floor(a).astype(int), np.floor(b).astype(int)
    plan = ["111111110", "100000010", "101111010", "101001010", "101011010", "101000010", "101111110", "100000000", "111111111"]
    return (np.array([[ch == "1" for ch in row] for row in plan])[np.clip(r, 0, 8), np.clip(c, 0, 8)] & (V > .08) & (V < .92)).astype(F), 0


def battle():
    """A row of warriors with spears and shields, as on painted vases."""
    L, D = draw.line, draw.disc
    man = lambda: (D(.05, .62, .15) | L([(.05, .85), (-.15, .80), (-.30, .55)], .05) | L([(0, .45), (-.02, .05)], .15, .11) | L([(0, .0), (.25, -.35), (.18, -.85), (.36, -.88)], .10, .05)
                   | L([(-.05, .0), (-.28, -.40), (-.50, -.80), (-.36, -.88)], .10, .05) | D(.22, .22, .33) | L([(-.75, .10), (.95, .52)], .028))
    return tiled([man]) + (V > .95) + (V < .05), 0


def scrolls():
    a, b = (U * 1.0) % 1, V - .5
    x = a * 2 - 1
    wave_ = np.abs(b - .26 * np.sin(a * TAU)) < .035
    out = wave_.copy()
    for cx, cy in ((.25, -.08), (.75, .08)):
        d, w = np.hypot((a - cx), b - cy), np.arctan2(b - cy, a - cx)
        out |= (np.abs(d - .035 - .026 * ((w * (1 if cy > 0 else -1) + 3.3) % TAU)) < .022) & (d < .24)
        for k in range(3):
            lx, ly = cx + .20 * math.cos(k * 2.1 + 1), cy + .20 * math.sin(k * 2.1 + 1)
            out |= np.hypot((a - lx) / .06, (b - ly) / .035) < 1
    return (out | (np.abs(V - .05) < .03) | (np.abs(V - .95) < .03)).astype(F), 0


BANDS = {f.__name__: f for f in (egg_dart, dentils, triglyphs, palmettes, rosettes, beasts_walking, horses, elephants, glyphs, winged_suns, rail, knots, leiwen, battle, scrolls)}
FRIEZES = {"frieze_a": ["meander", "waves", "palmettes", "egg_dart", "dentils", "triglyphs", "battle", "rosettes"],
           "frieze_b": ["glyphs", "winged_suns", "lotus", "beasts_walking", "diamonds", "zigzag", "triangles", "chevrons"],
           "frieze_c": ["leiwen", "clouds", "rail", "knots", "scrolls", "elephants", "horses", "laurel"]}


def frieze_a():
    return bands(FRIEZES["frieze_a"], {"meander": (.12, .26, .50), "waves": (.14, .30, .52), "palmettes": (.60, .20, .12), "battle": (.12, .09, .08)})


def frieze_b():
    return bands(FRIEZES["frieze_b"], {"glyphs": (.10, .28, .40), "winged_suns": (.78, .46, .12), "lotus": (.12, .42, .44), "diamonds": (.52, .16, .10), "zigzag": (.10, .22, .42), "triangles": (.58, .20, .10), "chevrons": (.16, .34, .26)})


def frieze_c():
    return bands(FRIEZES["frieze_c"], {"leiwen": (.80, .62, .24), "clouds": (.90, .84, .70), "scrolls": (.80, .60, .22), "laurel": (.24, .38, .18)})


# Pictures in cells ----------------------------------------------------------------------------------------------------------------------


def put(s, x, y, w, h, function):
    """Paints one cell; the function gets places from 0 to 1 (v downwards) and returns colour, tint, height[, rough[, metal]]."""
    u, v = np.meshgrid((np.arange(w, dtype=F) + .5) / w, (np.arange(h, dtype=F) + .5) / h)
    part = (slice(y, y + h), slice(x, x + w))
    out = function(u, v, part)
    s.c[part], s.t[part], s.h[part] = out[0], out[1], out[2]
    if len(out) > 3:
        s.r[part] = out[3]
    if len(out) > 4:
        s.m[part] = out[4]


_boards = []


def timber(part):
    if not _boards:
        _boards.append(planks())
        _boards.append(wood())
    return _boards[0], _boards[1]


def raised(value, at, wide=.02):
    return smooth(at - wide, at, value)


def door(kind):
    def go(u, v, part):
        plank, plain = timber(part)
        a, b = np.abs(u - .5), v
        frame_ = (a > .44) | (v < .035)
        metal, rough = np.zeros_like(u), np.full_like(u, .8)
        c, t, h = plank.c[part].copy(), np.ones_like(u), plank.h[part].copy()
        half = np.abs(u * 2 % 1 - .5)
        def rivets(rows, columns, size, colour, m=.9):
            nonlocal c, t, h
            for y in rows:
                for x in columns:
                    on = np.hypot((u - x) * 1.0, (v - y) * 2.0) < size
                    c, t, h = np.where(on[..., None], np.array(colour, F), c), np.where(on, 0, t), h + on * 5
                    metal[on] = m
        def panels_at(rows, deep=6.0):
            nonlocal c, h
            for y0, y1 in rows:
                inside = np.minimum(np.minimum(.36 - half, .5), np.minimum(v - y0, y1 - v) * 2)
                rim = smooth(.0, .03, inside) * (1 - smooth(.05, .09, inside))
                c, h = c * (1 - .45 * rim)[..., None], h - rim * deep
        if kind == 0:                   # boards with iron bands
            for y in (.16, .52, .86):
                on = (np.abs(v - y) < .022) & (a < .42)
                c, t, h = np.where(on[..., None], np.array((.22, .21, .21), F), c), np.where(on, 0, t), h + on * 3
                metal[on] = .7
            rivets((.16, .52, .86), np.linspace(.14, .86, 7), .016, (.34, .33, .33))
        elif kind == 1:                 # Greek door with bosses
            c, h = plain.c[part] * .95, plain.h[part] * .6
            panels_at(((.08, .44), (.50, .94)))
            rivets((.06, .47, .96), np.linspace(.10, .90, 9), .018, (.86, .64, .28))
            rivets((.48,), (.44, .56), .034, (.86, .64, .28))
        elif kind == 2:                 # red gate of China with rows of nails
            c, h = np.full((*u.shape, 3), .82, F) * (.9 + .2 * n(1.4, 450)[part])[..., None], n(1.0, 451)[part] * 2
            rivets(np.linspace(.10, .92, 7), np.r_[np.linspace(.10, .42, 4), np.linspace(.58, .90, 4)], .020, (.90, .70, .30))
            rivets((.52,), (.43, .57), .042, (.86, .64, .28))
        elif kind == 3:                 # cedar with painted fields
            c, h = plain.c[part] * .95, plain.h[part] * .6
            panels_at(((.10, .34), (.40, .64), (.70, .94)))
            for k, ink in ((.22, (.14, .40, .42)), (.52, (.72, .24, .12)), (.82, (.86, .62, .22))):
                on = (half < .24) & (np.abs(v - k) < .07)
                c, t = np.where(on[..., None], np.array(ink, F) * plain.c[part] * 1.1, c), np.where(on, 0, t)
        elif kind == 4:                 # bronze door
            c, h, metal[:], rough[:] = np.full((*u.shape, 3), .80, F) * (.8 + .4 * n(1.3, 452)[part])[..., None], n(1.0, 453)[part] * 2, .9, .4
            panels_at(((.06, .30), (.35, .64), (.69, .95)), 9)
            rivets((.03, .325, .665, .98), np.linspace(.08, .92, 10), .016, (.90, .68, .34))
        elif kind == 5:                 # crossed boards
            for q in (-1, 1):
                on = np.abs((v - .5) * q - (u - .5) * .92) < .045
                c, h = np.where((on & (a < .43))[..., None], plain.c[part] * .92, c), h + on * 4
        elif kind == 6:                 # carved door of India
            c, h = plain.c[part] * .92, plain.h[part] * .5
            d = np.hypot(half * 2.0, ((v * 5) % 1 - .5))
            w = np.arctan2((v * 5) % 1 - .5, half)
            flower = (d < .34 + .07 * np.cos(8 * w)) & (d > .10)
            c, h = c * (1 - .30 * (d < .44) + .30 * flower)[..., None], h + flower * 5 - (d < .44) * 3
            rivets(np.linspace(.0, 1, 6), (.04, .5, .96), .020, (.86, .64, .28))
        else:                           # a hanging cloth
            fold = np.sin(u * TAU * 6 + v * 2) * .5 + .5
            c, h = draw.grey(.62 + .34 * fold, *u.shape), fold * 9
            on = (np.abs(v - .10) < .02) | (np.abs(v - .90) < .025)
            c, t = np.where(on[..., None], np.array((.92, .84, .62), F), c), np.where(on, 0, t)
        seam = (np.abs(u - .5) < .008) & (kind != 0) & (kind != 7)
        c, h = np.where(seam[..., None], c * .25, c), h - seam * 5
        if kind != 7:
            c, h = np.where(frame_[..., None], plain.c[part] * .80, c), np.where(frame_, plain.h[part] * .5 + 8, h)
            metal[frame_] = 0
        return c, t, h, rough, metal
    return go


def doors():
    s = Layer(rough=.8)
    for i in range(8):
        put(s, i % 4 * 256, i // 4 * 512, 256, 512, door(i))
    return s


def window(kind):
    def go(u, v, part):
        plank, plain = timber(part)
        a, b = np.abs(u - .5), np.abs(v - .5)
        k = np.maximum(a, b)
        dark = np.full((*u.shape, 3), (.045, .035, .035), F) * (1 + 1.2 * v)[..., None]
        c, t, h = dark, np.zeros_like(u), np.zeros_like(u) - 6
        def bar(on, high=5.0, tone=1.0):
            nonlocal c, t, h
            c, t, h = np.where(on[..., None], plain.c[part] * tone, c), np.where(on, 1, t), np.where(on, high + plain.h[part] * .4, h)
        if kind == 0:                   # closed shutters
            c, t, h = plank.c[part].copy(), np.ones_like(u), plank.h[part].copy()
            bar((np.abs(b - .28) < .045), 5, .85), bar(np.abs(u - .5) < .012, -4, .2)
        elif kind == 1:                 # cross bars
            bar((np.abs((u * 3) % 1 - .5) > .42)), bar(np.abs((v * 3) % 1 - .5) > .42)
        elif kind == 2:                 # upright bars
            bar(np.abs((u * 6) % 1 - .5) > .26)
        elif kind == 3:                 # fine lattice
            bar(np.abs(((u + v) * 9) % 1 - .5) > .30), bar(np.abs(((u - v) * 9) % 1 - .5) > .30)
        elif kind == 4:                 # Chinese lattice: squares in squares
            for r in (.12, .24, .36):
                bar(np.abs(k - r) < .016)
            bar((a < .016) & (k > .12)), bar((b < .016) & (k > .12)), bar(np.abs(a - b) < .012)
        elif kind == 5:                 # Chinese lattice: narrow field
            bar(np.abs((u * 8) % 1 - .5) > .38), bar(np.abs((v * 4) % 1 - .5) > .44), bar(b < .10)
        elif kind == 6:                 # curtain
            fold = np.sin(u * TAU * 7) * .5 + .5
            c, t, h = draw.grey(.55 + .4 * fold, *u.shape), np.ones_like(u), fold * 7
        elif kind == 7:                 # slits
            bar(np.abs((u * 4) % 1 - .5) > .14, 6, 1.0)
            bar(b > .36, 6)
        elif kind == 8:                 # round window
            d = np.hypot(u - .5, v - .5)
            bar((d > .40) | (np.abs(((np.arctan2(v - .5, u - .5) / TAU * 8) % 1) - .5) > .42) | (np.abs(d - .20) < .025))
        elif kind == 9:                 # horseshoe arch of India
            d = np.hypot(u - .5, (v - .55))
            bar((d > .40) | (np.abs(d - .30) < .03)), bar((v > .55) & (np.abs((u * 5) % 1 - .5) > .36))
        elif kind == 10:                # half open shutters with a lit room
            c = np.full((*u.shape, 3), (.90, .55, .18), F) * (.35 + .5 * v)[..., None]
            bar(a > .25), bar(np.abs(b - .30) < .03 * (a > .25), 6, .8)
        elif kind == 11:                # stone grille
            bar((np.hypot(((u * 4) % 1 - .5), ((v * 4) % 1 - .5)) > .36), 6, 1.05)
        elif kind == 12:                # arrow slit
            bar((a > .07) | (b > .38), 6, 1.0)
        elif kind == 13:                # crossed bars of iron
            on = (np.abs((u * 4) % 1 - .5) > .43) | (np.abs((v * 4) % 1 - .5) > .43)
            c, t, h = np.where(on[..., None], np.array((.22, .22, .23), F), c), t, np.where(on, 5, h)
        elif kind == 14:                # boards with gaps
            bar(np.abs((v * 6) % 1 - .5) < .40, 4)
        if kind != 15:
            bar(k > .44, 9, .82)
        return c, t, h
    return go


def windows():
    s = Layer(rough=.85)
    for i in range(16):
        put(s, i % 4 * 256, i // 4 * 256, 256, 256, window(i))
    return s


def person(stand=0.0, arm=(.55, .25), other=(-.45, .1), long=True, hat=0, x=0.0, size=1.0, stick=None):
    """A figure in the old way of drawing: head and legs from the side."""
    q = lambda *points: [(x + a * size, b * size) for a, b in points]
    L = draw.line
    out = draw.disc(x + .03 * size, .62 * size, .13 * size) | L(q((.0, .50), (.0, .34)), .06 * size) | draw.poly(q((-.24, .40), (.24, .40), (.13, .0), (-.13, .0)))
    out |= draw.poly(q((-.14, .02), (.14, .02), (.26, -.70), (-.20, -.70))) if long else draw.poly(q((-.15, .02), (.15, .02), (.24, -.30), (-.22, -.30)))
    out |= L(q((-.08, -.28), (-.16 - stand, -.86), (.02 - stand, -.90)), .065 * size, .045 * size) | L(q((.08, -.28), (.16 + stand, -.86), (.34 + stand, -.90)), .065 * size, .045 * size)
    out |= L(q((.20, .36), ((arm[0] + .2) / 2 + .06, (arm[1] + .36) / 2 - .10), arm), .050 * size, .040 * size) | L(q((-.20, .36), ((other[0] - .2) / 2 - .05, (other[1] + .36) / 2 - .08), other), .050 * size, .040 * size)
    if hat == 1:
        out |= draw.poly(q((-.12, .70), (.14, .70), (.20, 1.0), (-.08, 1.0)))
    elif hat == 2:
        out |= draw.poly(q((-.10, .70), (.15, .72), (.02, 1.02)))
    elif hat == 3:
        out |= L(q((-.10, .68), (-.20, .42)), .07 * size) | draw.disc(x + .02 * size, .84 * size, .10 * size)
    if stick:
        out |= L(q((stick, .72), (stick, -.90)), .022 * size)
    return out


def murals():
    """Eight pictures of 512 x 256: Egypt, Persia, Greece, Rome, China, India, Carthage and Kush."""
    s = plaster()
    scenes = [
        ([lambda x=x, h=h, st=st: person(.10, (.50, .30), (-.42, -.1), True, h, x, .92, st) for x, h, st in ((-.62, 1, None), (0, 2, .52), (.62, 3, None))], ((.62, .26, .12), (.10, .34, .40), (.80, .54, .16)), (.93, .85, .66)),
        ([lambda x=x: person(.06, (.36, .20), (-.3, -.05), True, 1, x, .92, .40) for x in (-.66, -.22, .22, .66)], ((.86, .62, .22), (.88, .82, .62), (.52, .22, .10), (.86, .62, .22)), (.12, .30, .42)),
        ([lambda: person(.26, (.62, .55), (-.5, .35), False, 2, -.45, .92, None), lambda: person(.26, (-.60, .5), (.5, .1), False, 2, .45, .92, .66)], ((.10, .08, .08), (.10, .08, .08)), (.78, .40, .20)),
        ([lambda: person(.05, (.45, .6), (-.4, .1), True, 0, -.50, .9), lambda: draw.palm(), lambda: person(.05, (.5, .1), (-.45, .5), True, 0, .55, .9)], ((.90, .80, .62), (.26, .40, .22), (.92, .84, .66)), (.52, .13, .09)),
        ([lambda: draw.dragon_face(), lambda: draw.cloud_scroll()], ((.86, .66, .26), (.90, .86, .74)), (.46, .12, .09)),
        ([lambda: draw.elephant(), lambda: draw.peacock()], ((.90, .82, .62), (.16, .42, .40)), (.66, .26, .14)),
        ([lambda: draw.tanit(), lambda: draw.palm()], ((.90, .84, .68), (.22, .38, .24)), (.28, .16, .34)),
        ([lambda x=x: person(.10, (.50, .42), (-.42, .0), False, 1, x, .92, .56) for x in (-.55, .05, .65)], ((.30, .14, .09), (.86, .60, .18), (.30, .14, .09)), (.86, .72, .46))]
    fade = .72 + .5 * n(1.3, 460)
    flake = smooth(.66, .70, n(1.2, 461))
    for i, (figures_, colours, ground) in enumerate(scenes):
        part = (slice(i // 2 * 256, i // 2 * 256 + 256), slice(i % 2 * 512, i % 2 * 512 + 512))
        c = np.full((256, 512, 3), ground, F)
        h = np.zeros((256, 512), F)
        for f, ink in zip(figures_, colours):
            m = picture(f, 512, 256)
            line_ = np.clip(blur(m, 1.5) * (1 - m) * 4, 0, 1)
            c, h = mix(c * (1 - .5 * line_)[..., None], ink, m), h + m * 1.5
        y = np.arange(256)
        edge = (y < 12) | (y > 243)
        c[edge] = (.86, .74, .44)
        c[(y == 12) | (y == 243)] = (.15, .10, .08)
        c = c * fade[part][..., None]
        gone = flake[part] * .8
        s.c[part], s.t[part], s.h[part] = mix(c, s.c[part], gone), gone, s.h[part] * .5 + h * (1 - gone)
    return s


def coffers():
    """Ceilings and carved fields."""
    s = stone()
    q = N / 8
    a, b = np.abs((X % q) - q / 2) / (q / 2), np.abs((Y % q) - q / 2) / (q / 2)
    k = np.maximum(a, b)
    step_ = smooth(.80, .84, k) + smooth(.60, .64, k)
    d, w = np.hypot(a, b), np.arctan2(b, a)
    flower = (d < .34 + .08 * np.cos(8 * w)) & (d > .10)
    s.h += step_ * 8 + flower * 5
    s.c = s.c * (.55 + .22 * step_ + .25 * flower)[..., None]
    return crevices(s, .03, 8)


def fruit():
    s = Layer(rough=.45)
    far, number = cells(46, 471, .7)
    ball = np.sqrt(np.clip(far * 2.4, 0, 1))
    s.h = ball * 12
    s.c = draw.grey(.30 + .62 * ball, N, N) * mix((1, .92, .80), (.90, 1.04, .84), number)
    return s


def dark():
    s = Layer(rough=1.0)
    s.c = np.full((N, N, 3), (.050, .042, .040), F) * (.8 + .4 * n(1.4, 481))[..., None]
    s.t = np.zeros((N, N), F)
    return s


def fur():
    s = Layer(rough=.95)
    a = n(.6, 491, (2.6, .5))
    s.h = a * 9 + n(1.6, 492) * 6
    s.c = draw.grey(.44 + .60 * a, N, N)
    return s


def skin():
    s = Layer(rough=.6)
    s.c = draw.grey(.86 + .12 * n(1.6, 501), N, N)
    s.h = n(.6, 502) * .8
    return s


def ceramic():
    """Burnt clay with painted bands, for vases."""
    s = Layer(rough=.42)
    s.c = draw.grey(.84 + .14 * n(1.6, 511), N, N)
    v = (Y / 256) % 1
    black = (np.abs(v - .10) < .05) | (np.abs(v - .90) < .06) | (np.abs(v - .34) < .02) | (np.abs(v - .66) < .02)
    u = (X / 64) % 1 - .5
    black |= (np.abs(v - .50 - .08 * np.sign(np.sin(X * TAU / 64))) < .025) | ((np.abs(np.abs(u) - .25) < .05) & (np.abs(v - .5) < .10))
    s.c = np.where(black[..., None], np.array((.10, .08, .08), F), s.c)
    s.t = np.where(black, 0, 1).astype(F)
    s.h = n(1.0, 512) * 1.0
    return s


def embers():
    """Glowing coals; the shader lets them shine."""
    s = Layer(rough=.9)
    far, number = cells(58, 521, .95)
    glow = np.clip(1 - far * 7, 0, 1) + smooth(.55, .8, n(1.2, 522)) * .8
    s.c = mix((.05, .04, .04), (1.0, 1.0, 1.0), np.clip(glow, 0, 1))
    s.h = np.sqrt(np.clip(far * 3, 0, 1)) * 4
    return s


def moss():
    s = Layer(rough=.98)
    a, b = n(.7, 531), n(1.5, 532)
    s.h = a * 6 + b * 9
    s.c = draw.grey(.44 + .56 * a, N, N) * mix((.90, 1.05, .66), (1.05, 1.02, .72), b)
    return s


def relief():
    """A wall with rows of carved figures: guards, tribute bearers, lions."""
    s = stone()
    figures_ = [lambda: person(.10, (.42, .10), (-.32, -.05), True, 1, 0, .95, .52), lambda: person(.14, (.46, .42), (-.40, .30), True, 3, 0, .95), lambda: draw.lion(), lambda: person(.06, (.36, .20), (-.3, -.05), True, 2, 0, .95, .40)]
    kinds = [[0, 0, 0, 0, 0, 0, 0, 0], [2, 2, 2, 2], [1, 3, 1, 3, 1, 3, 1, 3], [2, 2, 2, 2]]
    high = [320, 192, 320, 192]
    y = 0
    for row, h in zip(kinds, high):
        w = N // len(row)
        for i, k in enumerate(row):
            m = picture(figures_[k], w, h - 32 if (h - 32) in (256, 128) else 256 if h > 256 else 128)
            field = np.zeros((h, w), F)
            top = (h - m.shape[0]) // 2
            field[top:top + m.shape[0]] = m
            soft = blur(np.pad(field, 6), 2.2)[6:-6, 6:-6]
            part = (slice(y, y + h), slice(i * w, i * w + w))
            s.h[part] += soft * 9
            s.c[part] *= (1 - .42 * np.clip(soft * (1 - field) * 3, 0, 1) + .06 * field)[..., None]
        for q in (0, h - 8):
            s.h[y + q:y + q + 8] += 7
            s.c[y + q:y + q + 8] *= 1.05
        y += h
    return s


def bamboo():
    s = Layer(rough=.60)
    p = 32.0
    v = (Y / p) % 1 - .5
    k = np.random.default_rng(541).random(32)[np.floor(Y / p).astype(int) % 32]
    x = (X + k * 977) % N
    knot = np.minimum(x % 170.67, 170.67 - x % 170.67)
    ring_ = np.exp(-(knot / 3.2) ** 2)
    s.h = np.sqrt(np.clip(1 - (v * 2) ** 2, 0, 1)) * 9 + ring_ * 2.4
    s.c = draw.grey((.60 + .34 * k) * (1 - .42 * ring_) * (.62 + .05 * s.h) * (.92 + .16 * n(.8, 542, (.2, 2))), N, N) * mix((1.03, 1.0, .90), (.94, 1.03, .88), k)
    return s


def tiles_round():
    """The grey roofs of China from afar: long half pipes with a flat channel between them."""
    s = Layer(rough=.72)
    p, course = N / 18, N / 12
    u, v = (X / p) % 1 - .5, (Y / course) % 1
    c, r = np.floor(X / p).astype(int), np.floor(Y / course).astype(int)
    k = np.random.default_rng(551).random((12, 36))
    cover = np.abs(u) < .27
    tone = k[r % 12, (c * 2 + cover) % 36]
    s.h = np.where(cover, np.sqrt(np.clip(1 - (u / .27) ** 2, 0, 1)) * 10 + 3, 0) + v * 2.5
    edge = np.maximum(1 - smooth(.0, .07, v), 1 - smooth(.0, .06, np.abs(np.abs(u) - .28)))
    s.c = draw.grey((.72 + .24 * tone) * (.88 + .24 * n(1.5, 552)) * (1 - .46 * edge) * np.where(cover, 1.08, .72), N, N)
    return s


def logs():
    """A wall of round trunks that lie on each other."""
    s = Layer(rough=.93)
    p = N / 16
    k = np.random.default_rng(561).random(16)[np.floor(Y / p).astype(int) % 16]
    v = ((Y + (n(1.6, 562, (.6, .3)) - .5) * 9) / p) % 1 - .5
    rings, fine, dark = grain_of(563, "x", 20, 12)
    s.h = np.sqrt(np.clip(1 - (v * 2) ** 2, 0, 1)) * 16 + (fine - .5) * 3 - rings
    s.c = draw.grey((.66 + .30 * k) * (.40 + .60 * np.sqrt(np.clip(1 - (v * 2) ** 2, 0, 1))) * (.92 + .2 * (fine - .5)) * (1 - .4 * dark), N, N)
    moss_ = smooth(.62, .80, n(1.4, 564)) * (np.abs(v) > .36)
    s.c = mix(s.c, (.42, .46, .28), moss_ * .5)
    return s


def timbered():
    """Clay fields between dark beams."""
    s = daub()
    beam_, plain = np.zeros((N, N), F), wood()
    q = N / 4
    x, y = X % q, Y % (q * 1.5 if False else q)
    for on in ((np.minimum(x, q - x) < 13), (np.minimum(y, q - y) < 13), (np.abs((x - q / 2) - (y - q / 2)) < 15) & ((np.floor(X / q) + np.floor(Y / q)) % 4 == 0), (np.abs((x - q / 2) + (y - q / 2)) < 15) & ((np.floor(X / q) + np.floor(Y / q)) % 4 == 2)):
        beam_ = np.maximum(beam_, on)
    soft = wrapped(beam_.astype(F), 1.0)
    s.c = mix(s.c * (1 - .35 * np.clip(wrapped(beam_, 6) - beam_, 0, 1))[..., None], np.array((.34, .23, .15), F) * (plain.c.mean(axis=2) * 1.25)[..., None], soft)
    s.t, s.h = 1 - soft, s.h * .6 + soft * 9
    return s


def scales():
    s = Layer(rough=.42, metal=.5)
    p, q = N / 32, N / 28
    row = np.floor(Y / q)
    best, tone = np.full((N, N), -1.0, F), np.zeros((N, N), F)
    k = np.random.default_rng(571).random((28, 33))
    for back in (0, 1):
        r = row - back
        u = X / p + .5 * (r % 2)
        c = np.floor(u)
        a, b = u - c - .5, (Y - r * q) / (q * 1.7)
        inside = (np.abs(a) < .47) & ((b < .55) | (np.hypot(a / .47, (b - .55) / .45) < 1))
        h = np.where(inside, 2 + b * 5 - back * 0, -1)
        on = h > best
        best, tone = np.where(on, h, best), np.where(on, k[r.astype(int) % 28, c.astype(int) % 32], tone)
    s.h = best * 2
    s.c = draw.grey((.60 + .34 * tone) * (.62 + .09 * best), N, N)
    return s


# Result ----------------------------------------------------------------------------------------------------------------------------------


# Barks: the trunk runs along x. ----------------------------------------------------------------------------------------------------------


def bark_pine():
    """Plates with dark cracks between them, reddish in the middle."""
    s = Layer(rough=.95)
    warp = np.stack((n(1.3, 701) - .5, n(1.3, 702) - .5), -1) * 1.5
    far, number = cells(13, 703, .95, warp, 2.3)
    fine, _ = cells(40, 704, .95, warp * 3, 2.0)
    edge = smooth(.02, .30, far)
    a = n(.7, 705, (1.6, .7))
    s.h = edge * 11 + np.sqrt(np.clip(far, 0, 1)) * 5 + a * 4 + smooth(0, .3, fine) * 1.6
    tone = .70 + .08 * edge + .16 * (number - .5) + .20 * (a - .5)
    s.c = draw.grey(tone, N, N) * mix((1.10, .94, .82), (.94, 1.0, 1.04), smooth(.35, .75, n(1.6, 706)))
    s.c = s.c * mix((.52, .46, .42), (1.0, 1.0, 1.0), edge)
    return crevices(s, .012, 9)


def bark_oak():
    """Deep furrows that meet and part again."""
    s = Layer(rough=.97)
    warp = np.stack((n(1.5, 711) - .5, n(1.5, 712) - .5), -1) * 1.8
    far, number = cells(8, 713, .95, warp, 4.2)
    ridge = smooth(.0, .42, far)
    a, b = n(.8, 714, (.6, 2.2)), n(.45, 715)
    s.h = ridge * 14 + a * 7 + (b - .5) * 2.2
    s.c = draw.grey(.52 + .26 * ridge + .28 * (a - .5) + .10 * (number - .5) + .08 * (b - .5), N, N) * mix((1.0, 1.0, 1.0), (.94, 1.02, .88), smooth(.60, .82, n(1.7, 716)))
    return crevices(s, .012, 9)


def bark_birch():
    """White paper with dark dashes across the trunk and black scars."""
    s = Layer(rough=.72)
    soft = n(1.3, 721)
    across = n(.75, 722, (3.4, .35))
    dash = smooth(.68, .76, across) * smooth(.42, .60, n(1.0, 723))
    scars = smooth(.80, .86, n(1.05, 724, (1.6, .8)) + .10 * n(.5, 725))
    black = np.clip(dash * .85 + scars, 0, 1)
    peel = n(.9, 726, (2.6, .45))
    s.c = mix((1.0, .99, .96), (1.0, .90, .80), smooth(.55, .85, soft) * .6) * (.92 + .16 * (peel - .5))[..., None]
    s.c = mix(s.c, (.13, .12, .12), black)
    s.t = 1 - black
    s.h = peel * 2.5 - dash * 3 + scars * (3 + 6 * n(.5, 727))
    return s


def bark_smooth():
    """Beech, fig and baobab: smooth, grey, with faint wrinkles across."""
    s = Layer(rough=.80)
    a, b, c = n(1.7, 731), n(.9, 732, (2.4, .5)), n(.4, 733)
    s.h = a * 14 + (b - .5) * 5 + (c - .5) * 1.0
    s.c = draw.grey(.80 + .18 * (a - .5) + .16 * (b - .5) + .05 * (c - .5), N, N)
    s.c = s.c * mix((1.0, 1.0, 1.0), (.90, .98, .86), smooth(.60, .80, n(1.5, 734)) * .8)
    s.c = mix(s.c, s.c * 1.10, smooth(.66, .78, n(1.35, 735)))          # pale lichen
    return s


def bark_palm():
    """Rings that fallen leaves have left."""
    s = Layer(rough=.90)
    x = X + (n(1.6, 741, (.6, 1)) - .5) * 26
    ring = N / 26
    f = np.modf(x / ring)[0]
    k = np.floor(x / ring).astype(int) % 26
    tone = np.random.default_rng(742).random(26)[k]
    a, b = n(.7, 743, (.7, 2.6)), n(1.6, 744)
    lip = np.exp(-((f - .08) / .07) ** 2)
    s.h = lip * 7 - f * 4 + a * 4
    s.c = draw.grey(.70 + .12 * (tone - .5) + .22 * lip - .20 * smooth(.80, 1.0, f) + .26 * (a - .5) + .16 * (b - .5), N, N) * mix((1.04, .99, .92), (.96, 1.0, 1.02), b)
    return crevices(s, .03, 7)


def bark_date():
    """Stumps of cut leaves in rows like the scales of a cone."""
    s = Layer(rough=.94)
    nx, ny = 20, 12
    x, y = X / N * nx + (n(1.4, 751) - .5) * .4, Y / N * ny + (n(1.4, 752) - .5) * .4
    s.h, tone = np.full((N, N), -9, F), np.zeros((N, N), F)
    fibre = n(.6, 753, (.6, 2.4))
    for odd in (0, 1):
        for step in (1, 0):
            i = np.floor(x) - step
            u = x - i
            shift = np.where((i % 2) == odd, 0, 99)
            v = np.modf(y + .5 * odd + 9)[0] - .5
            j = np.floor(y + .5 * odd)
            wide = .56 * np.clip(1.55 - u, 0, 1) ** .55
            inside = smooth(.0, .10, wide - np.abs(v) - .02) * (u < 1.5) + shift * -1
            high = (u * 8 + 6 * (1 - (np.abs(v) / np.maximum(wide, .05)) ** 2)) * (inside > 0) - 9 * (inside <= 0)
            r = np.modf(np.sin(i % nx * 12.9 + j % ny * 78.2) * 437.5)[0] % 1
            better = high > s.h
            s.h = np.where(better, high, s.h)
            tone = np.where(better, .52 + .30 * smooth(.2, 1.4, u) + .18 * (r - .5) - .25 * smooth(1.25, 1.5, u), tone)
    s.h = wrapped(s.h.astype(F), 1.2) + fibre * 3
    s.c = draw.grey(np.maximum(tone, .22) + .24 * (fibre - .5), N, N) * mix((1.08, .97, .84), (.96, 1.0, 1.0), n(1.5, 754))
    return crevices(s, .03, 8)


def bark_dead():
    """Bleached wood without bark, split along the trunk."""
    s = Layer(rough=.92)
    a, b = n(.95, 761, (.30, 3.2)), n(.5, 762, (.5, 2.0))
    split = smooth(.74, .80, n(.95, 763, (.32, 3.0)))
    s.h = a * 10 + b * 3 - split * 9
    s.c = draw.grey((.74 + .30 * (a - .5) + .14 * (b - .5)) * (1 - .62 * split), N, N) * mix((1.05, 1.0, .93), (.95, 1.0, 1.04), n(1.6, 764))
    return s


def ice():
    s = Layer(rough=.22)
    a, b = n(1.9, 771), n(1.0, 772)
    k1, m1 = cracks(773, 4, .02)
    k2, m2 = cracks(776, 11, .03)
    snow_ = smooth(.55, .75, a)
    s.h = a * 20 + (b - .5) * 5 + m1 * 5 - k1 * 5
    s.c = mix((.70, .84, .92), (.52, .74, .86), smooth(.3, .7, b)) * (1 + .10 * (m1 - .5) + .10 * (m2 - .5))[..., None]
    s.c = mix(s.c, (.90, .96, .99), np.clip(k1 * .8 + k2 * .5, 0, 1) * .7)
    s.c = mix(s.c, (.95, .97, .99), snow_ * .85)
    s.r = s.r + snow_ * .6
    return s


def finished(name):
    s = globals()[name]()
    pictures = name in ("doors", "windows", "murals", "dark", "ore", "mosaic", "embers")
    if not pictures:                    # all tinted surfaces have the same brightness, so that tints look the same everywhere
        light = s.c.mean(axis=2)
        w = s.t + 1e-4
        s.c = mix(s.c, s.c * (.80 / max((light * w).sum() / w.sum(), .05)), s.t)
    colour, detail = draw.bake(s, True)
    return name, (np.clip(colour, 0, 1) * 255 + .5).astype(np.uint8), (np.clip(detail, 0, 1) * 255 + .5).astype(np.uint8)


def main(out, names):
    os.makedirs(out, exist_ok=True)
    keep = os.path.join(HERE, "..", "..", ".build", "surfaces")
    os.makedirs(keep, exist_ok=True)
    todo = [n_ for n_ in LAYERS if not names or n_ in names]
    with ProcessPoolExecutor(4) as pool:
        for name, colour, detail in pool.map(finished, todo):
            np.savez(os.path.join(keep, name + ".npz"), colour=colour, detail=detail)
            print("SURFACE", name, flush=True)
    rows = math.ceil(len(LAYERS) / COLUMNS)
    for kind in ("colour", "detail"):
        sheet = np.zeros((rows * N, COLUMNS * N, 4), np.uint8)
        for i, name in enumerate(LAYERS):
            y, x = i // COLUMNS * N, i % COLUMNS * N
            sheet[y:y + N, x:x + N] = np.load(os.path.join(keep, name + ".npz"))[kind]
        write_png(os.path.join(out, f"works_{kind}.png"), sheet.astype(F) / 255)
        small = sheet[::4, ::4, :3].astype(F) / 255
        write_png(os.path.join(keep, f"overview_{kind}.png"), small)
    print("SHEET", rows, "x", COLUMNS)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
