"""All trees, bushes and grasses of the maps, for every climate and season."""
import math

import numpy as np

from plant import CELLS, Plant, TAU, UP, bezier, fibonacci, unit
from works import look, work

# Colours ------------------------------------------------------------------------------------------------------------------------------
OAK = [(.32, .43, .17), (.39, .49, .19), (.28, .39, .17)]
BEECH = [(.33, .47, .18), (.42, .54, .22), (.29, .42, .17)]
ELM = [(.29, .41, .17), (.36, .47, .20), (.26, .37, .17)]
BIRCH = [(.45, .55, .22), (.53, .60, .26), (.40, .51, .21)]
MAPLE = [(.34, .50, .20), (.43, .57, .24), (.30, .45, .19)]
HOLM = [(.23, .33, .17), (.29, .38, .19), (.21, .30, .16)]
OLIVE = [(.42, .47, .31), (.49, .53, .37), (.37, .43, .29)]
CAROB = [(.24, .36, .16), (.31, .42, .18), (.22, .33, .16)]
PINE = [(.20, .32, .19), (.26, .37, .21), (.17, .28, .18)]
ALEPPO = [(.29, .39, .20), (.35, .44, .22), (.25, .35, .20)]
BLACK = [(.19, .30, .17), (.24, .35, .19), (.17, .27, .16)]
FIR = [(.19, .32, .19), (.24, .37, .22), (.17, .29, .18)]
CEDAR = [(.28, .40, .28), (.34, .45, .31), (.25, .36, .26)]
CYPRESS = [(.21, .32, .16), (.26, .37, .18), (.18, .28, .15)]
JUNIPER = [(.33, .42, .25), (.39, .47, .28), (.29, .38, .24)]
DRY = [(.52, .50, .26), (.58, .54, .30), (.46, .46, .25)]
SAVANNA = [(.42, .47, .20), (.49, .52, .23), (.37, .43, .20)]
TROPIC = [(.23, .43, .15), (.30, .50, .18), (.20, .38, .15)]
LUSH = [(.30, .52, .16), (.38, .58, .19), (.26, .46, .16)]
PALM = [(.34, .48, .18), (.42, .54, .21), (.30, .43, .17)]
DATE = [(.38, .47, .29), (.45, .52, .32), (.34, .43, .27)]
TAMARIX = [(.52, .52, .36), (.58, .50, .44), (.46, .49, .33)]
AUTUMN = [(.72, .42, .11), (.78, .52, .14), (.62, .30, .10), (.68, .56, .18)]
GOLDEN = [(.82, .62, .14), (.76, .54, .13), (.70, .62, .20)]
RED = [(.70, .20, .08), (.78, .34, .10), (.60, .16, .09), (.80, .46, .12)]
RUST = [(.56, .32, .13), (.62, .40, .16), (.50, .27, .12)]
WINTER = [(.50, .46, .42), (.57, .53, .48)]
DEAD = [(.60, .56, .50), (.66, .62, .56)]
STRAW = [(.68, .58, .34), (.74, .64, .40), (.60, .52, .32)]
BLOOM = [(.96, .92, .93), (.96, .86, .90)]
BROWN, GREY, DARK, REDDISH, PALE, WHITE = (.44, .36, .28), (.56, .53, .48), (.36, .30, .25), (.60, .38, .25), (.62, .54, .44), (.92, .91, .88)


# Trees with leaves -------------------------------------------------------------------------------------------------------------------------

def heads(s, n, reach, z0, z1, r, flat=1.0, top=True, lumpy=.18, tilt=0.0, bulge=1.0):
    """Middle points and sizes of the round heads of a crown between z0 and z1."""
    zc, half = (z0 + z1) / 2, (z1 - z0) / 2
    out = []
    turn = s.chance(0, TAU)
    for i, d in enumerate(fibonacci(n, turn)):
        k = r * s.chance(1 - lumpy, 1 + lumpy)
        a = np.array((d[0] * (reach - k), d[1] * (reach - k), d[2] * max(half - k * flat, .0) * bulge))
        a[:2] *= s.chance(.86, 1.04)
        out.append((np.array((a[0] + a[2] * tilt, a[1], zc + a[2])), (k, k, k * flat)))
    if top:
        out.append((np.array((0, 0, zc + half * .18)), (r * 1.1, r * 1.1, r * 1.1 * flat)))
    return out


def trunk_of(s, high, r, lean=.4, curl=.25, points=None, foot=(0.0, 0.0)):
    n = points or s.pick(9, 5, 3)
    a = np.array((foot[0], foot[1], -1.2))
    c = np.array((foot[0] + s.chance(-lean, lean), foot[1] + s.chance(-lean, lean), high))
    b = (a + c) / 2 + np.array((s.chance(-curl, curl), s.chance(-curl, curl), 0)) * high * .25
    return bezier(a, b, c, n)


def broad(s, high, reach, z0, r, cells, tints, bark="bark", tone=BROWN, n=10, blob=None, card=3.3, per=44, flat=.86, lean=.5, curl=.3, flare=.9, wide=1.0, fork=.62, rise=.35, hang=0.0, tilt=0.0, open_=.15, ribs=5, snow=0.0, thick=1.0, gnarl=.10, inner=.22, twigs=4, below=-.45, bulge=1.0):
    """A tree with a round crown."""
    s.high, s.snow = high, snow
    blobs = heads(s, n, reach, z0, high, blob or reach * .44, flat, tilt=tilt, bulge=bulge)
    top = z0 + (high - z0) * fork
    path = trunk_of(s, top, r, lean, curl)
    s.tube(path, (r, r * .82, r * .66, r * .42), bark, tone, s.pick(11, 7, 4), (1, .74), (r * flare, 1.3, ribs), .05 if s.detail == 0 else 0, thick=thick)
    def start(i, c):
        t = np.clip((c[2] - high * .30) / (high * .9), .30, .92) * s.chance(.80, 1.0)
        k = t * (len(path) - 1)
        j = min(int(k), len(path) - 2)
        return path[j] + (path[j + 1] - path[j]) * (k - j), r * (.62 - .30 * t)
    s.boughs(start, blobs, r, bark, tone, twigs=twigs, rise=rise, gnarl=gnarl, thick=thick)
    s.crown(blobs, per, card, cells, tints, z0, high, wide=wide, hang=hang, open_=open_, inner=inner, below=below)
    return path, blobs


def bare(s, high, reach, z0, r, bark="bark_dead", tone=DEAD[0], n=9, fork=.72, twigs=7, card=3.2, tints=DEAD, snow=0.0, per=8, lean=.6, curl=.4, flare=.9, flat=.9, broken=0.0, gnarl=.13):
    """The same without leaves."""
    s.high, s.snow, s.stiff = high, snow, .4
    blobs = heads(s, n, reach, z0, high, reach * .42, flat)
    if broken:
        blobs = [b for b in blobs if s.chance() > broken]
    top = z0 + (high - z0) * fork
    path = trunk_of(s, top, r, lean, curl)
    s.tube(path, (r, r * .80, r * .62, r * .30), bark, tone, s.pick(11, 7, 4), (1, .92), (r * flare, 1.2, 5), .06 if s.detail == 0 else 0)
    def start(i, c):
        t = np.clip((c[2] - high * .25) / (high * .9), .25, .95) * s.chance(.80, 1.0)
        j = min(int(t * (len(path) - 1)), len(path) - 2)
        return path[j], r * (.60 - .32 * t)
    s.boughs(start, blobs, r, bark, tone, twigs=twigs, gnarl=gnarl, dark=.95)
    if per:
        P, W = [], []
        for c, q in blobs:
            d = unit(s.rng.normal(size=(s.pick(per, max(2, per // 2), max(1, per // 5)), 3)) + (0, 0, .7) + unit(c - (0, 0, z0)) * .8)
            P.append(c + d * np.asarray(q) * s.rng.uniform(.10, .5, (len(d), 1))), W.append(d)
        p, w = np.concatenate(P), np.concatenate(W)
        size = card * s.pick(1, 1.4, 2.2) * s.rng.uniform(.8, 1.15, len(p))
        s.cards(p, w, unit(s.rng.normal(size=(len(p), 3)) + UP * .8), size, size, s.names(["twigs_a", "twigs_b"], len(p)), s.shades(tints, len(p), .06), (.86, 1.0), w * .5 + UP * .6, .35)


# Trees with needles -----------------------------------------------------------------------------------------------------------------------------

def spruce(s, high, reach, z0, r, tints, cell=("fir_a", "fir_b"), tone=DARK, levels=17, ring=7, droop=.30, wide=.80, power=.85, snow=0.0, rough=.12, up=0.0, bark="bark_pine", dead=0):
    """Straight trunk with whorls of flat branches."""
    s.high, s.snow, s.stiff = high, snow, .8
    s.tube(trunk_of(s, high * .96, r, .15, .08, s.pick(6, 4, 2)), (r, r * .6, r * .12), bark, tone, s.pick(8, 5, 3), (.85, .60), (r * .5, .8, 5))
    levels, ring = s.pick((levels, ring), (round(levels * .55), max(4, ring - 2)), (max(4, round(levels * .30)), 4))
    big = s.pick(1.0, 1.22, 1.55)
    P, W, F, L, D, N = [], [], [], [], [], []
    for i in range(levels):
        t = (i + .3 * s.chance()) / levels
        z = z0 + (high - z0) * t ** .92
        far = reach * (1 - t) ** power + reach * .10
        turn = s.chance(0, TAU)
        for j in range(ring):
            a = turn + TAU * (j + s.chance(-.2, .2)) / ring
            out = np.array((math.cos(a), math.sin(a), 0))
            k = far * s.chance(1 - rough * 1.6, 1 + rough * .6)
            lift = up + .34 * t - droop * .35
            for roll in ((-.45, .45) if s.detail == 0 else (0,)):
                w = unit(out + UP * (lift + (.03 if roll > 0 else 0)))
                P.append(np.array((0, 0, z)) + out * k * .02), W.append(w), F.append(unit(UP + np.cross(out, UP) * roll)), L.append(k), D.append(.70 + .30 * t), N.append(out * .55 + UP * .75)
    n = len(P)
    size = np.array(L) * 1.02
    light = np.array(D)[:, None] * np.array((.42, 1.04))
    s.cards(np.array(P), np.array(W), np.array(F), size, size * wide * big, s.names(list(cell), n), s.shades(tints, n, .09), light, np.array(N), .35, s.pick(2, 2, 1), size * droop)
    k = s.pick(6, 3, 2)                              # the tip
    a = np.arange(k) / k * math.pi
    s.cards(np.tile((0, 0, high - reach * .55), (k, 1)), np.tile((0, 0, 1.0), (k, 1)), np.column_stack((np.cos(a), np.sin(a), np.zeros(k))), reach * .62, reach * .42, cell[0], s.shades(tints, k), (.8, 1.05), np.column_stack((np.cos(a), np.sin(a), np.full(k, .5))), .3)
    if dead and s.detail == 0:
        for i in range(dead):
            a = s.chance(0, TAU)
            z = s.chance(1.6, z0 + 1.0)
            e = np.array((math.cos(a), math.sin(a), s.chance(-.2, .1))) * reach * s.chance(.25, .5)
            s.tube([(0, 0, z), e + (0, 0, z)], (r * .22, .03), bark, tone, 4, (.7, .9))


def pads(s, high, reach, z0, r, tints, n=9, cells=("cedar_a", "cedar_b"), tone=GREY, card=3.4, per=26, flat=.20, taper=.55, bark="bark", lean=.5, dead=False):
    """Cedar: broad shelves of needles, one above the other."""
    s.high, s.stiff = high, .7
    path = trunk_of(s, high * .95, r, lean, .15)
    s.tube(path, (r, r * .78, r * .5, r * .14), bark, tone, s.pick(10, 6, 4), (.95, .70), (r * .8, 1.2, 5))
    blobs = []
    turn = s.chance(0, TAU)
    for i in range(n):
        t = (i + .5) / n
        z = z0 + (high - z0) * t ** .95
        far = reach * (1 - taper * t) * s.chance(.82, 1.05)
        a = turn + i * 2.399963
        k = far * s.chance(.46, .58)
        blobs.append((np.array((math.cos(a) * (far - k), math.sin(a) * (far - k), z)), (k, k, max(.6, k * flat))))
        if i % 2 == 0 and t < .8:
            b = a + s.chance(2.2, 3.8)
            k2 = far * s.chance(.30, .42)
            blobs.append((np.array((math.cos(b) * (far - k2), math.sin(b) * (far - k2), z + s.chance(-.6, .9))), (k2, k2, max(.5, k2 * flat))))
    blobs.append((np.array((path[-1][0], path[-1][1], high - .9)), (reach * .22, reach * .22, .9)))
    def start(i, c):
        t = np.clip(c[2] / high - .06, .1, .98)
        j = min(int(t * (len(path) - 1)), len(path) - 2)
        f = t * (len(path) - 1) - j
        return path[j] + (path[j + 1] - path[j]) * f, r * (.42 - .28 * t)
    s.boughs(start, blobs, r, bark, tone, twigs=3 if not dead else 7, rise=.25, dark=.7)
    if dead:
        n = s.pick(60, 26, 9)
        b = [blobs[i] for i in s.rng.integers(len(blobs), size=n)]
        d = unit(s.rng.normal(size=(n, 3)) * (1, 1, .3))
        p = np.array([c for c, _ in b]) + d * np.array([q for _, q in b]) * .3
        size = card * s.pick(.85, 1.2, 2) * s.rng.uniform(.8, 1.1, n)
        s.cards(p, d + UP * .15, np.tile(UP, (n, 1)) + s.rng.normal(0, .3, (n, 3)), size, size, s.names(["twigs_a", "twigs_b"], n), s.shades(DEAD, n, .06), (.86, 1), UP + d * .3, .3)
    else:
        s.crown(blobs, per, card, list(cells), tints, z0, high, inner=.10, open_=.05, rise=.08, below=-.25)


def column(s, high, reach, z0, r, cells, tints, bark="bark", tone=BROWN, count=230, card=3.0, profile=None, lean=0.0, wide=.72, up=1.1, stems=1, rough=.12, snow=0.0, thin=0.0, wind=None):
    """Slim trees whose twigs all point upwards: cypress, Lombardy poplar, juniper."""
    s.high, s.snow, s.stiff = high, snow, 1.2
    profile = profile or (lambda t: math.sin(math.pi * min(.10 + t * .90, 1)) ** .62)
    bend = np.array(wind if wind is not None else (s.chance(-lean, lean), s.chance(-lean, lean)))
    axis = lambda t: np.array((bend[0] * t ** 1.7, bend[1] * t ** 1.7, high * t))
    s.tube([axis(t) if t > 0 else np.array((0, 0, -1.0)) for t in np.linspace(0, .93, s.pick(8, 5, 3))], (r, r * .7, r * .15), bark, tone, s.pick(8, 6, 4), (.90, .55), (r * .6, .9, 5))
    n = round(count * s.pick(1, .30, .085))
    size = card * s.pick(1, 1.65, 2.7)
    t = (np.arange(n) + s.rng.random(n)) / n
    t = t ** .92
    a = np.arange(n) * 2.399963 + s.rng.normal(0, .3, n)
    lump = 1 + rough * np.sin(a * 3 + t * 21 + s.chance(0, 6)) + rough * .6 * np.sin(a * 5 - t * 33)
    far = np.array([profile(x) for x in t]) * reach * lump * s.rng.uniform(.82, 1.06, n)
    out = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
    z = z0 + (high - z0) * t
    share = z / high
    length = size * s.rng.uniform(.8, 1.15, n) * (.62 + .38 * np.minimum(1, far / (reach * .6)))
    way = unit(out * .42 + UP * up + s.rng.normal(0, .12, (n, 3)) + np.append(bend, 0) / high * 1.2)
    p = np.column_stack((bend[0] * share ** 1.7, bend[1] * share ** 1.7, z)) + out * (far - size * .10)[:, None] * .86 - way * (length * .55)[:, None]
    keep = p[:, 2] > -.4
    light = (.70 + .30 * t)
    s.cards(p[keep], way[keep], unit(out + s.rng.normal(0, .22, (n, 3)))[keep], length[keep], (length * wide)[keep], s.names(list(cells), int(keep.sum())), s.shades(tints, n, .09)[keep] * (.90 + .16 * t[keep])[:, None], np.column_stack((light * .58, light * 1.05))[keep], (out + UP * .45)[keep], .40)


def windswept(s, high, lean_, tints=CYPRESS):
    """A cypress on the coast, bent by the wind."""
    s.high = high
    path = bezier((0, 0, -1.2), (0, -.6, high * .5), (0, lean_, high * .86), s.pick(9, 5, 3))
    s.tube(path, (.62, .48, .34, .14), "bark", GREY, s.pick(9, 6, 4), (1, .7), (.6, 1.0, 5), .08 if s.detail == 0 else 0)
    blobs = []
    for i in range(8):
        t = .38 + .62 * i / 7
        c = path[int(t * (len(path) - 1))]
        k = s.chance(1.7, 2.6) * (1.12 - .35 * t)
        blobs.append((c + (s.chance(-1.6, 1.6), s.chance(.6, 2.6), s.chance(-.2, .9)), (k, k * 1.5, k * .60)))
    s.boughs(lambda i, c: (path[int((.32 + .55 * i / 8) * (len(path) - 1))], .24), blobs, .5, "bark", GREY, twigs=2)
    s.crown(blobs, 30, 2.6, ["cypress_a", "cypress_b"], tints, inner=.15, rise=.25)


# Palms ---------------------------------------------------------------------------------------------------------------------------------------------

def fronds(s, top, count, long, wide, cell, tints, high_=78, low_=-38, fold=.30, sag=.42, dead=0, light=1.0, sheaf=1.0, twist=.25):
    """A crown of palm leaves around `top`."""
    n = s.pick(count, max(8, round(count * .62)), max(6, round(count * .36)))
    i = np.arange(n)
    t = (i + .5) / n                                  # the youngest first
    rise = np.radians(high_ + (low_ - high_) * t ** .85 + s.rng.normal(0, 5, n))
    a = i * 2.399963 + s.chance(0, TAU)
    out = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
    way = out * np.cos(rise)[:, None] + UP * np.sin(rise)[:, None]
    face = unit(UP * np.cos(rise)[:, None] - out * np.sin(rise)[:, None] + np.cross(out, UP) * s.rng.normal(0, twist, n)[:, None])
    size = long * s.rng.uniform(.88, 1.06, n) * (.80 + .20 * np.sin(math.pi * np.clip(t + .25, 0, 1)))
    shade = light * (1.02 - .30 * t)
    s.cards(np.asarray(top, float) + out * .12, way, face, size, wide * s.pick(1, 1.1, 1.25) * s.rng.uniform(.9, 1.08, n), cell, s.shades(tints, n, .08), np.column_stack((shade * .60, shade)), way * .35 + UP * .75, .8, s.pick(6, 4, 2), size * sag * (1.05 - .55 * np.abs(np.sin(rise))), True, fold if s.detail < 2 else 0)
    if dead and s.detail < 2:
        m = dead if s.detail == 0 else dead // 2
        a = np.arange(m) / m * TAU + s.rng.normal(0, .2, m)
        out = np.column_stack((np.cos(a), np.sin(a), np.zeros(m)))
        s.cards(np.asarray(top, float) - UP * .3 + out * .15, out * .42 - UP, out + UP * .4, long * s.rng.uniform(.55, .75, m), wide * .7, cell, s.shades(STRAW, m, .08), (.45, .75), out + UP * .3, .5, 2, long * .02, True, 0)


def palm_trunk(s, high, r, layer, tone, lean=1.0, foot=.35, slim=.72, belly=0.0):
    b = np.array((s.chance(-lean, lean), s.chance(-lean, lean)))
    path = bezier((0, 0, -1.2), (b[0] * .1, b[1] * .1, high * .55), (b[0], b[1], high), s.pick(12, 7, 3))
    t = np.linspace(0, 1, len(path))
    radii = r * (1 - (1 - slim) * t) * (1 + belly * np.sin(math.pi * np.clip(t * 1.1, 0, 1)) ** 2)
    s.tube(path, radii, layer, tone, s.pick(10, 7, 4), (1, .70), (foot, .8, 7), 0)
    return path[-1]


def palm(s, high, long, wide, cell="palm", tints=PALM, r=.42, layer="bark_palm", tone=PALE, count=24, dead=4, lean=1.2, fruit=None, shaft=None, low_=-38, high_=78, sag=.42, slim=.72, belly=0.0, fold=.30, heads_=1):
    s.high, s.stiff = high + long * .5, 1.1
    top = palm_trunk(s, high, r, layer, tone, lean, r * .7, slim, belly)
    if shaft:                                         # the green neck of royal and areca palms
        s.tube([top - UP * .2, top + UP * 1.1, top + UP * 2.2], (r * .72, r * .80, r * .32), "bark_smooth", shaft, s.pick(9, 6, 4), (.85, .95))
        top = top + UP * 2.0
    elif s.detail == 0:
        s.ball(top + UP * .1, r * 1.15, "bark_date", tone, 1.2, .65, 8)
    fronds(s, top + UP * .25, count, long, wide, cell, tints, high_, low_, fold, sag, dead)
    if fruit == "dates":
        n = s.pick(7, 5, 3)
        a = np.arange(n) / n * TAU + .4
        out = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
        for turn in ((0, 90) if s.detail == 0 else (0,)):
            f = out if turn == 0 else np.cross(out, UP)
            s.cards(top + out * long * .20 - UP * 3.3, np.tile(UP, (n, 1)), f, 3.5, 2.7, "dates", (.8, .8, .8), (1.0, .7), out + UP * .5, .1)
    elif fruit == "nuts":
        for i in range(s.pick(9, 6, 0)):
            a = TAU * i / 9 * 1.7
            s.ball(top + (math.cos(a) * .62, math.sin(a) * .62, -.25 - .3 * (i % 2)), .36, "fruit", (.42, .46, .18) if i % 3 else (.46, .32, .16), 1.2, .85)
    return top


def fan_palm(s, high, size, tints=PALM, r=.45, layer="bark_date", tone=BROWN, count=34, lean=.8, dead=6, stalk=.5, top=None, reach=1.0):
    """Palms with leaves like open hands."""
    s.high = high + size
    top = palm_trunk(s, high, r, layer, tone, lean, r * .5) if top is None else np.asarray(top, float)
    n = s.pick(count, round(count * .55), max(6, round(count * .28)))
    big = s.pick(1, 1.25, 1.75)
    i = np.arange(n)
    t = (i + .5) / n
    rise = np.radians(80 - 118 * t ** .9 + s.rng.normal(0, 6, n))
    a = i * 2.399963 + s.chance(0, TAU)
    out = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
    way = out * np.cos(rise)[:, None] + UP * np.sin(rise)[:, None]
    face = unit(UP * np.cos(rise)[:, None] - out * np.sin(rise)[:, None] + np.cross(out, UP) * s.rng.normal(0, .35, n)[:, None] + out * .25)
    k = size * big * s.rng.uniform(.85, 1.1, n)
    s.cards(top + way * (stalk * reach), way, face, k, k, "fan", s.shades(tints, n, .08), np.column_stack((.52 + .1 * (1 - t), 1.02 - .28 * t)), way * .5 + UP * .65, .6, s.pick(2, 1, 1), k * .22)
    if dead and s.detail < 2:
        a = np.arange(dead) / dead * TAU
        out = np.column_stack((np.cos(a), np.sin(a), np.zeros(dead)))
        s.cards(top - UP * .3, out * .4 - UP, out, size * .8, size * .8, "fan", s.shades(STRAW, dead, .08), (.5, .8), out + UP * .3, .4)
    return top


# Trees of their own kind ------------------------------------------------------------------------------------------------------------------------------

def acacia(s, high, reach, n=7, r=.50, tints=SAVANNA, stems=2, card=2.9, per=34, dead=False):
    """Umbrella thorn: several boughs carry one flat roof of leaves."""
    s.high, s.stiff = high, .7
    blobs = []
    turn = s.chance(0, TAU)
    for i in range(n):
        d = reach * math.sqrt((i + .4) / n) * .78
        a = turn + i * 2.399963
        k = reach * (.42 if n < 10 else .30) * s.chance(.85, 1.12)
        blobs.append((np.array((math.cos(a) * d, math.sin(a) * d, high - k * .34 - .10 * d * d / reach - s.chance(0, .10) * high)), (k, k, k * .30)))
    split = high * .30
    s.tube(bezier((0, 0, -1), (s.chance(-.5, .5), s.chance(-.5, .5), split * .5), (s.chance(-.6, .6), s.chance(-.6, .6), split), s.pick(5, 3, 2)), (r, r * .82), "bark_oak", BROWN, s.pick(10, 7, 4), (1, .9), (r * .8, .9, 5), .06 if s.detail == 0 else 0)
    s.boughs(lambda i, c: (np.array((c[0] * .04, c[1] * .04, split * (.80 + .15 * (i % 2)))), r * .52), blobs, r, "bark_oak", BROWN, (7, 5, 3), twigs=5, rise=.9, gnarl=.06, dark=.72)
    s.crown(blobs, per, card, ["acacia_a", "acacia_b"], tints, high * .7, high, inner=.12, open_=.05, rise=.05, below=-.15)


def baobab(s, high, reach, r, leaves=True, n=9, tints=SAVANNA, per=20, card=3.4, sparse=.35):
    """Fat trunk, short thick boughs."""
    s.high, s.stiff = high, .35
    split = high * .52
    path = bezier((0, 0, -1.6), (s.chance(-.4, .4), s.chance(-.4, .4), split * .5), (0, 0, split), s.pick(9, 5, 3))
    s.tube(path, (r * .98, r * 1.10, r * 1.06, r * .88, r * .62), "bark_smooth", (.60, .53, .46), s.pick(18, 10, 6), (1, .92), (r * .42, 1.6, 7), .07 if s.detail == 0 else 0, True)
    blobs = heads(s, n, reach, high * .55, high, reach * .30, .62, top=False)
    for i in range(3):
        blobs.append((np.array((s.chance(-2, 2), s.chance(-2, 2), high - reach * .22)), (reach * .28, reach * .28, reach * .18)))
    def start(i, c):
        d = unit(np.array((c[0], c[1], 0.001)))
        return np.array((0, 0, split * s.chance(.80, .96))) + d * r * .45, r * .34
    s.boughs(start, blobs, r, "bark_smooth", (.60, .53, .46), (8, 5, 4), twigs=8, rise=.5, gnarl=.12, dark=.90)
    if leaves:
        s.crown(blobs, per, card, [("beech_a", 1), ("beech_b", 1), ("acacia_a", 1)], tints, high * .5, high, inner=0, open_=.3)
    else:
        n = s.pick(70, 28, 10)
        b = [blobs[i] for i in s.rng.integers(len(blobs), size=n)]
        d = unit(s.rng.normal(size=(n, 3)) + (0, 0, .8))
        size = card * s.pick(.9, 1.3, 2.2) * s.rng.uniform(.8, 1.1, n)
        s.cards(np.array([c for c, _ in b]) + d * np.array([q for _, q in b]) * .35, d, unit(s.rng.normal(size=(n, 3)) + UP), size, size, s.names(["twigs_a", "twigs_b"], n), s.shades(DEAD, n, .06), (.9, 1), d * .5 + UP * .6, .3)


def banyan(s, high, reach, r, tints=TROPIC, roots=16, n=15):
    """A small wood that is one tree: its boughs rest on roots that grew down from above."""
    s.high, s.stiff = high, .4
    blobs = heads(s, n, reach, high * .42, high, reach * .32, .72)
    path = trunk_of(s, high * .55, r, .5, .1)
    s.tube(path, (r, r * .85, r * .7), "bark_smooth", GREY, s.pick(16, 9, 5), (1, .7), (r * .9, 1.6, 8), .10 if s.detail == 0 else 0)
    s.boughs(lambda i, c: (np.array((c[0] * .08, c[1] * .08, high * s.chance(.30, .48))), r * .42), blobs, r, "bark_smooth", GREY, (8, 5, 4), twigs=3, rise=.6)
    for i in range(s.pick(roots, roots // 2, 3)):
        a, d = i * 2.399963, reach * math.sqrt((i + 1.5) / (roots + 1)) * .72
        x, y = math.cos(a) * d, math.sin(a) * d
        k = s.chance(.10, .34)
        s.tube(bezier((x + s.chance(-.4, .4), y + s.chance(-.4, .4), -.8), (x, y, high * .25), (x * .94, y * .94, high * .56), s.pick(6, 4, 2)), (k * 1.3, k, k), "bark_smooth", GREY, s.pick(6, 4, 3), (.80, .55), (k, .5, 3))
    s.crown(blobs, 46, 3.9, ["beech_a", "beech_b"], tints, high * .4, high)
    if s.detail < 2:
        m = s.pick(26, 10, 0)
        a, d = s.rng.random(m) * TAU, reach * np.sqrt(s.rng.random(m)) * .8
        s.cards(np.column_stack((np.cos(a) * d, np.sin(a) * d, np.full(m, high * .28))), np.tile(UP, (m, 1)), np.column_stack((np.cos(a), np.sin(a), np.zeros(m))), high * .30, 3.0, "ivy", s.shades(tints, m), (.75, .5), np.column_stack((np.cos(a), np.sin(a), np.full(m, .4))), .3)


def strangler(s, high, reach, r):
    """A fig that has wrapped itself around another tree."""
    s.high, s.stiff = high, .6
    blobs = heads(s, 11, reach, high * .60, high, reach * .42, .78)
    path = trunk_of(s, high * .78, r, .5, .12)
    s.tube(path, (r, r * .78, r * .6, r * .4), "bark", DARK, s.pick(10, 7, 4), (.8, .6), (r * .5, 1.2, 5))
    for i in range(s.pick(13, 6, 0)):
        a0, w = TAU * i / 13, s.chance(.6, 1.9) * (1 if i % 2 else -1)
        t = np.linspace(0, 1, 14)
        k = r * (1.02 - .42 * t) * 1.08 + .9 * np.exp(-t * 14)
        j = (t * (len(path) - 1)).astype(int)
        p = path[j] + np.column_stack((np.cos(a0 + w * t * TAU * .5) * k, np.sin(a0 + w * t * TAU * .5) * k, (t - j / (len(path) - 1)) * high * .78))
        s.tube(p, (s.chance(.22, .38), .16, .08), "bark_smooth", GREY, s.pick(6, 4, 3), (1, .7), rough=.12 if s.detail == 0 else 0)
    s.boughs(lambda i, c: (path[int(s.chance(.72, .95) * (len(path) - 1))], r * .38), blobs, r, "bark_smooth", GREY, twigs=3, rise=.6)
    s.crown(blobs, 46, 3.6, ["beech_a", "beech_b"], TROPIC, high * .58, high)
    m = s.pick(22, 9, 3)
    a, z = s.rng.random(m) * TAU, s.rng.uniform(.05, .58, m) * high
    s.cards(np.column_stack((np.cos(a) * r * 1.2, np.sin(a) * r * 1.2, z)), np.tile(UP, (m, 1)), np.column_stack((np.cos(a), np.sin(a), np.zeros(m))), 5.5, 3.2, "ivy", s.shades(TROPIC, m), (.8, .75), np.column_stack((np.cos(a), np.sin(a), np.full(m, .4))), .25)


def mangrove(s, high, reach, r=.42):
    s.high = high
    foot = 3.4
    blobs = heads(s, 9, reach, high * .42, high, reach * .46, .80)
    path = trunk_of(s, high * .72, r, .5, .15)
    s.tube(path[1:] if s.detail < 2 else path, (r, r * .8, r * .5), "bark_smooth", GREY, s.pick(8, 6, 4), (.9, .7))
    for i in range(s.pick(15, 8, 4)):
        a = TAU * i / s.pick(15, 8, 4) + s.chance(-.2, .2)
        far = s.chance(1.9, 4.2)
        d = np.array((math.cos(a), math.sin(a), 0))
        s.tube(bezier(d * r * .5 + UP * foot * s.chance(.8, 1.35), d * far * .75 + UP * foot * 1.1, d * far - UP * 2.6, s.pick(7, 4, 2)), (.20, .15, .11), "bark_smooth", GREY, s.pick(5, 4, 3), (.9, .7))
    s.boughs(lambda i, c: (path[int(s.chance(.55, .9) * (len(path) - 1))], r * .5), blobs, r, "bark_smooth", GREY, twigs=3)
    s.crown(blobs, 42, 2.7, ["beech_a", "beech_b"], LUSH, high * .4, high)


def bamboo(s, high, reach, culms=16, r=.17, tint=(.56, .62, .24), tints=LUSH, card=3.2, per=9):
    s.high, s.stiff = high, 1.6
    n = s.pick(culms, max(4, round(culms * .6)), max(2, round(culms * .3)))
    fat = s.pick(1, 1.15, 1.6)
    P, W, T = [], [], []
    for i in range(n):
        a, d = i * 2.399963, reach * .34 * math.sqrt((i + .3) / n)
        x, y = math.cos(a) * d, math.sin(a) * d
        h = high * s.chance(.72, 1.0)
        out = unit(np.array((x + s.chance(-.5, .5), y + s.chance(-.5, .5), 0)))
        far = reach * s.chance(.35, .85)
        path = bezier((x, y, -.8), (x + out[0] * far * .15, y + out[1] * far * .15, h * .66), (x + out[0] * far, y + out[1] * far, h), s.pick(10, 6, 3))
        s.tube(path, (r * fat, r * fat * .85, r * fat * .3), "bamboo", s.shades([tint, (.50, .58, .22), (.66, .64, .28)], 1)[0], s.pick(6, 5, 3), (.75, 1.0), thick=.8)
        m = s.pick(per, max(3, per // 2), 2)
        for t in np.linspace(.36, .99, m):
            k = t * (len(path) - 1)
            j = min(int(k), len(path) - 2)
            b = s.chance(0, TAU)
            for q in (0, 1) if s.detail == 0 else (0,):
                P.append(path[j] + (path[j + 1] - path[j]) * (k - j)), W.append((math.cos(b + q * 2.6), math.sin(b + q * 2.6), s.chance(-.1, .55))), T.append(t)
    m, t = len(P), np.array(T)
    size = card * s.pick(1, 1.5, 2.5) * s.rng.uniform(.75, 1.15, m) * (1.1 - .35 * t)
    w = unit(np.array(W))
    s.cards(np.array(P), w, unit(UP + s.rng.normal(0, .35, (m, 3))), size, size * .9, s.names(["bamboo_a", "bamboo_b"], m), s.shades(tints, m, .09), np.column_stack((.50 + .25 * t, .74 + .30 * t)), w * .4 + UP * .7, .9, 1, size * .18)


def banana(s, high, reach, plants=3, fruit=True):
    s.high, s.stiff = high, 1.0
    for i in range(s.pick(plants, plants, max(1, plants - 1))):
        a = TAU * i / plants + s.chance(-.3, .3)
        d = 0 if i == 0 else reach * .34
        h = high * (.62 if i == 0 else s.chance(.38, .52))
        x, y = math.cos(a) * d, math.sin(a) * d
        b = np.array((x * 1.3 + s.chance(-.3, .3), y * 1.3 + s.chance(-.3, .3), h))
        s.tube(bezier((x, y, -.8), (x, y, h * .5), b, s.pick(6, 4, 2)), (.46, .36, .22), "bark_smooth", (.52, .52, .28), s.pick(9, 6, 4), (.8, .9), (.12, .5, 5))
        k = (1 if i == 0 else .72)
        fronds(s, b, 13, reach * .78 * k, 2.3 * k, "banana", [(.36, .56, .17), (.44, .62, .20), (.32, .50, .17)], 80, 2, .22, .50, 2)
        if fruit and i == 0 and s.detail < 2:
            for j in range(s.pick(26, 10, 0)):
                t = (j // 6) / 4
                c = TAU * j / 6 + t
                o = b + (.95, .2, -.6 - 1.7 * t)
                q = np.array((math.cos(c), math.sin(c), 0))
                s.tube(bezier(o + q * .12, o + q * .48 + UP * .02, o + q * .40 + UP * .5, 4), (.07, .13, .11, .03), "skin", (.86, .74, .20) if j % 4 else (.62, .70, .22), 5, (.8, 1))
            s.tube([b, b + (.7, .15, .2), b + (.95, .2, -.7), b + (.95, .2, -2.6)], (.10, .09, .07, .06), "bark_smooth", (.50, .56, .26), 5)
            s.ball(b + (.95, .2, -2.9), .26, "skin", (.40, .10, .18), 1.6)


# Low things ------------------------------------------------------------------------------------------------------------------------------------------------

def bush(s, high, reach, cells, tints, n=5, card=1.7, per=26, flat=.8, stems=6, bark="bark", tone=BROWN, snow=0.0, wide=1.0, inner=.15, rise=.35, blob=None, dead=False, hang=0.0):
    s.high, s.snow, s.stiff = high * 1.4, snow, .5
    k = blob or reach * .52
    blobs = []
    turn = s.chance(0, TAU)
    for i in range(n):
        a, d = turn + i * 2.399963, (reach - k) * math.sqrt((i + .2) / n)
        q = k * s.chance(.82, 1.15)
        h = max(high * (1 - .30 * d / max(reach, .1)) * s.chance(.86, 1.02), .6)
        blobs.append((np.array((math.cos(a) * d, math.sin(a) * d, max(h - q * flat, q * flat * .45))), (q, q, q * flat)))
    if s.detail == 0:
        for i in range(stems):
            a = TAU * i / stems + s.chance(-.3, .3)
            c = blobs[i % len(blobs)][0]
            s.tube(bezier((math.cos(a) * .15, math.sin(a) * .15, -.3), (c[0] * .4, c[1] * .4, c[2] * .5), c + s.rng.normal(0, .3, 3), 4), (high * .030, high * .012), bark, tone, 4, (.7, .7))
    s.crown(blobs, per, card, cells, tints, 0, high, inner=inner, rise=rise, wide=wide, below=-.2, coarse=(.36, .12), grow=(1.6, 2.6), hang=hang)


def rosette(s, size, cells, tints, n=6, lean=.55, ring=.12, wide=1.0, parts=1, hang=0.0, snow=0.0, dark=.55):
    """Pictures that rise from one point to all sides: ferns, thistles, aloe, large leaves."""
    s.high, s.snow, s.stiff = size * 1.6, snow, .6
    n = s.pick(n, max(3, round(n * .7)), 3 if n > 3 else 2)
    a = np.arange(n) / n * TAU + s.chance(0, TAU) + s.rng.normal(0, .15, n)
    out = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
    way = unit(out * (lean + s.rng.uniform(-.15, .15, n))[:, None] + UP)
    k = size * s.rng.uniform(.82, 1.12, n)
    s.cards(out * ring * size, way, unit(-out + UP * lean), k, k * wide, s.names(list(cells), n), s.shades(tints, n, .08), (dark, 1.0), UP * .85 + out * .35, .55, s.pick(parts, 1, 1), hang * k)


def ferns(s, size, n=11, tints=BEECH, low_=8):
    s.high, s.stiff = size, .4
    fronds(s, (0, 0, .05), n, size, size * .42, "fern", tints, 72, low_, .2, .45, 0, 1.0)


def tufts(s, cells, tints, reach, high, n=9, wide=1.25, lean=.20, snow=0.0, share=.55, fringe=.75, foot=.0, stiff=1.6):
    """Grass: upright pictures scattered over a round patch, lower towards its rim."""
    s.high, s.snow, s.stiff = high * 1.05, snow, stiff
    s.cling = 1.0 if reach > 3 else 0.0
    n = s.pick(n, max(2, round(n * share)), max(1, round(n * share * .45)))
    big = s.pick(1, 1.18, 1.5)
    sheaf = s.pick(3, 2, 1)                              # pictures that cross in one tuft
    spots, n = n, n * sheaf
    i = np.arange(n) // sheaf
    a, d = i * 2.399963 + s.chance(0, TAU), np.sqrt((i + .15) / spots)
    d = np.minimum(d + np.repeat(s.rng.normal(0, .06, spots), sheaf), 1)
    spot = np.column_stack((np.cos(a) * d * reach, np.sin(a) * d * reach, np.full(n, foot - .06)))
    b = np.repeat(s.rng.random(spots) * math.pi, sheaf) + np.arange(n) % sheaf * math.pi / sheaf + s.rng.normal(0, .16, n)
    face = np.column_stack((np.cos(b), np.sin(b), np.zeros(n)))
    way = unit(UP + np.column_stack((np.cos(a), np.sin(a), np.zeros(n))) * (d * lean)[:, None] + face * s.rng.normal(0, .10, n)[:, None])
    h = high * s.rng.uniform(.80, 1.12, n) * (1 - (1 - fringe) * d) * big ** .5
    spot = spot + face * s.rng.normal(0, .05, n)[:, None] * high
    s.cards(spot, way, face, h, high * wide * s.pick(.74, .86, 1) * big * s.rng.uniform(.9, 1.15, n), [c for c in s.names(list(cells), spots) for _ in range(sheaf)], np.repeat(s.shades(tints, spots, .09), sheaf, 0), (.50, 1.0), UP + face * .12, 1.0)


def patch(s, cell, size, tints=((.8, .8, .8),), n=1, z=.10, spread=0.0, tone=(.95, .95), edge=1):
    """A picture that lies on the ground, bent a little at its corners."""
    s.high, s.stiff, s.cling = 1e6, 0, 0.0 if cell == "lilies" else 1.0
    n = s.pick(n, max(1, n // 2) if n > 2 else n, 1)
    for i in range(n):
        a, d = i * 2.399963 + s.chance(0, 6), spread * math.sqrt(i / max(n, 1))
        b = s.chance(0, TAU)
        k = size * s.chance(.85, 1.1)
        w = np.array((math.cos(b), math.sin(b), 0))
        s.cards([np.array((math.cos(a) * d, math.sin(a) * d, z + .02 * i)) - w * k / 2], [w], [UP], k, k, cell, s.shades(tints, 1, .05), tone, [UP], 0)


# Registration ------------------------------------------------------------------------------------------------------------------------------------------------

COUNT = {}


def grow(actor, *variants, **options):
    """Every variant is (maker, arguments, options); the same maker with other numbers gives another look."""
    looks = []
    for i, (maker, arguments, more) in enumerate(variants):
        name = "plants/" + actor.split("/")[-1] + ("_" + "abcdefghijkl"[i])
        while name in COUNT:
            name += "x"
        COUNT[name] = 1
        work(name, *arguments, material="plants", cls=Plant, **more)(maker)
        looks.append([name])
    options.setdefault("spread", .16)
    look(actor, *looks, free_turn=True, **options)


def v(maker, *arguments, **more):
    return maker, arguments, more


def many(maker, sets, **more):
    """One variant per set of numbers."""
    return [(maker, tuple(q), dict(more)) for q in sets]


TREES = "flora/trees/"
FLORA = "props/flora/"
LEAF_OAK, LEAF_BEECH, LEAF_MAPLE, LEAF_BIRCH, LEAF_OLIVE, LEAF_PINE, LEAF_ACACIA, LEAF_SCALE = ([n + "_a", n + "_b"] for n in ("oak", "beech", "maple", "birch", "olive", "pine", "acacia", "cypress"))

# Oaks: high, reach, foot of the crown, trunk, pictures, colours
oaks = [(20, 10.3, 5.2, .95), (17.5, 10.8, 4.6, .90), (16, 7.4, 4.4, .70)]
for name, tints in (("oak", OAK), ("oak_aut", AUTUMN), ("oak_old", OAK)):
    grow(TREES + name, *many(broad, [q + (LEAF_OAK, tints, "bark_oak") for q in oaks], n=11, per=44, card=3.3, flare=1.0))
grow(TREES + "oak_large", *many(broad, [(21, 9.6, 5, 1.35, LEAF_OAK, OAK, "bark_oak"), (20.5, 10, 5, 1.45, LEAF_OAK, OAK, "bark_oak")], n=12, per=46, card=3.4, flare=1.2, gnarl=.16))
big_oaks = [(23, 10.5, 6.5, 1.05), (25, 11, 7.5, 1.1), (21.5, 12.5, 5.5, 1.15), (22, 11.5, 6, 1.0)]
grow(TREES + "oak_new", *many(broad, [q + (LEAF_OAK, OAK, "bark_oak") for q in big_oaks], n=13, per=46, card=3.7, gnarl=.13))
grow(TREES + "oak_new_aut", *many(broad, [q + (LEAF_OAK, AUTUMN, "bark_oak") for q in big_oaks], n=13, per=44, card=3.7, gnarl=.13))
holly = [(19, 8.6, 4.5, .80), (21, 11.8, 5, 1.0), (24, 11.6, 6.5, 1.05), (20, 9.8, 5, .85)]
grow(TREES + "oak_holly", *many(broad, [q + (LEAF_BEECH, HOLM, "bark_oak", DARK) for q in holly], n=12, per=50, card=2.9, inner=.3))
grow(TREES + "oak_holly_autumn", *many(broad, [q + (LEAF_BEECH, RUST + HOLM[:1], "bark_oak", DARK) for q in holly], n=12, per=46, card=2.9))
hungary = [(18.5, 10, 5, .95), (23.5, 10.8, 6, 1.05), (19, 12.4, 5, 1.1)]
grow(TREES + "oak_hungarian", *many(broad, [q + (LEAF_OAK, [(.30, .45, .17), (.38, .52, .20), (.27, .40, .17)], "bark_oak", GREY) for q in hungary], n=12, per=46, card=3.5))
grow(TREES + "oak_hungarian_autumn", *many(broad, [q + (LEAF_OAK, GOLDEN + AUTUMN[:1], "bark_oak", GREY) for q in hungary], n=12, per=44, card=3.5))
grow(TREES + "oak_dead", *many(bare, [(21, 9.8, 6, .95), (18, 11, 5, 1.0), (19, 8, 5.5, .8)], n=11))

beeches = [(19.4, 5.8, 3.8, .62), (18.4, 6.4, 3.4, .66)]
grow(TREES + "european_beech", *many(broad, [q + (LEAF_BEECH, BEECH, "bark_smooth", GREY) for q in beeches], n=10, per=44, card=2.9, blob=3.1, flat=1.05))
grow(TREES + "european_beech_aut", *many(broad, [q + (LEAF_BEECH, AUTUMN, "bark_smooth", GREY) for q in beeches], n=10, per=42, card=2.9, blob=3.1, flat=1.05))
elms = [(30, 9.4, 8, 1.0), (22.5, 7, 6, .72), (25.5, 6.8, 7, .75), (26, 11, 7, 1.0)]
grow(TREES + "elm", *many(broad, [q + (LEAF_BEECH, ELM, "bark_oak", BROWN) for q in elms], n=12, per=44, card=3.4, flat=.95, rise=.7))
grow(TREES + "elm_dead", *many(bare, elms, n=11))
grow(TREES + "euro_birch_tree", *many(broad, [(19, 6.6, 5, .40), (17.6, 5.6, 5, .36), (14, 5.4, 4, .32), (17, 7.4, 4.5, .38)], cells=LEAF_BIRCH, tints=BIRCH, bark="bark_birch", tone=WHITE, n=10, per=30, card=2.6, blob=2.5, flat=1.15, hang=.30, open_=.35, flare=.5, inner=.10, rise=.8, lean=.9))
maples = [(17, 7.8, 4.4, .66), (20, 7.9, 5, .74)]
grow(TREES + "temperate_maple_trees", *many(broad, [q + (LEAF_MAPLE, MAPLE, "bark", GREY) for q in maples], n=11, per=44, card=3.1))
grow(TREES + "maple_autumn", *many(broad, [q + (LEAF_MAPLE, RED, "bark", GREY) for q in maples], n=11, per=44, card=3.1))
poplars = [(26, 7.6, 7, .85), (26.6, 7.4, 6.6, .80), (27, 11, 7, 1.05)]
grow(TREES + "poplar", *many(broad, [q + (LEAF_BIRCH, [(.36, .47, .20), (.44, .54, .25), (.52, .58, .34)], "bark_oak", GREY) for q in poplars], n=12, per=44, card=3.2, flat=1.1, hang=.12))
grow(TREES + "poplar_autumn", *many(broad, [q + (LEAF_BIRCH, GOLDEN, "bark_oak", GREY) for q in poplars], n=12, per=42, card=3.2, flat=1.1, hang=.12))
grow(TREES + "poplar_dead", *many(bare, poplars, n=11, flat=1.1))
flame = lambda t: math.sin(math.pi * min(.12 + t * .88, 1)) ** .55
grow(TREES + "poplar_lombardy", *many(column, [(21, 3.6, 2.2, .50), (18.5, 3.7, 2.0, .48), (24, 3.9, 2.6, .55)], cells=LEAF_BIRCH, tints=[(.34, .47, .18), (.42, .54, .22), (.30, .42, .17)], bark="bark_oak", tone=GREY, count=300, card=3.0, wide=.85, up=1.25, profile=flame))
grow(TREES + "poplar_lombardy_dead", *many(column, [(21, 3.2, 2.2, .50), (18.5, 3.3, 2.0, .48), (24, 3.4, 2.6, .55)], cells=["twigs_a", "twigs_b"], tints=DEAD, bark="bark_dead", tone=DEAD[0], count=80, card=4.0, wide=.6, up=1.6, profile=flame))
mixed = [(14, 6, 3.4, .52, LEAF_OAK), (22, 8.2, 6, .80, LEAF_BEECH), (18.5, 6, 4.6, .58, LEAF_MAPLE), (20, 7.4, 5.2, .72, LEAF_OAK), (13, 5.6, 3.2, .46, LEAF_BEECH)]
grow(TREES + "temperate_forest_biome_tree", *many(broad, [q + (t, "bark", BROWN) for q, t in zip(mixed, (OAK, BEECH, MAPLE, ELM, BEECH))], n=10, per=44, card=3.1))
grow(TREES + "temperate_forest_biome_tree_autumn", *many(broad, [q + (t, "bark", BROWN) for q, t in zip(mixed, (AUTUMN, GOLDEN, RED, RUST, AUTUMN))], n=10, per=42, card=3.1))
grow(TREES + "temperate_forest_biome_tree_winter", *many(bare, [q[:4] + ("bark", BROWN) for q in mixed[:4]], tints=WINTER, snow=.75, twigs=8, n=11, per=14))
grow(TREES + "temperate_dead_forest", v(bare, 21, 5, 7, .55, n=7), v(bare, 16.5, 5.6, 5, .50, n=8), v(bare, 9.4, 2.6, 4, .42, n=5, broken=.4, per=2), v(bare, 15.5, 6.2, 4, .58, n=8, broken=.2))
grow(TREES + "olive", *many(broad, [(12, 6.5, 2.6, .80), (11.2, 7.1, 2.5, .95), (12.6, 6.8, 2.8, .85)], cells=LEAF_OLIVE, tints=OLIVE, bark="bark_oak", tone=GREY, n=10, per=40, card=2.5, curl=.9, lean=1.0, gnarl=.22, flare=.9, open_=.35, fork=.5))
carobs = [(15, 9, 3.2, .85), (15.4, 9.2, 3.4, .90)]
grow(TREES + "carob", *many(broad, [q + (LEAF_BEECH, CAROB, "bark", GREY) for q in carobs], n=11, per=48, card=3.0, inner=.3))
grow(TREES + "orchard_tree", *many(broad, [q + (LEAF_BEECH, OAK, "bark", GREY) for q in carobs], n=11, per=46, card=3.0))
grow(TREES + "cherryblossom", *many(broad, [q + ([("blossom", 5), ("beech_a", 1)], [(.42, .50, .24)], "bark_smooth", DARK) for q in carobs], n=11, per=46, card=3.0, open_=.3))
grow(TREES + "apple_bloom", *many(broad, [(13, 7.2, 2.9, .60), (13.8, 7.4, 3, .62), (11.4, 6.6, 2.6, .55)], cells=[("apples", 5), ("beech_a", 2), ("blossom", 1)], tints=[(.36, .50, .20), (.44, .56, .23)], bark="bark", tone=GREY, n=9, per=42, card=3.0, curl=.5, gnarl=.16))
grow(TREES + "apple", *many(broad, [(13, 7.2, 2.9, .60)], cells=[("apples", 3), ("beech_a", 2)], tints=[(.36, .50, .20)], bark="bark", tone=GREY, n=9, per=42, card=3.0))
grow(TREES + "fig", *many(broad, [(15, 9.2, 2.6, .85), (14, 9.6, 2.4, .9)], cells=[("figs", 3), ("maple_a", 1)], tints=[(.30, .47, .18), (.38, .53, .21)], bark="bark_smooth", tone=GREY, n=11, per=42, card=3.4, gnarl=.2, curl=.6))
grow(TREES + "teak", *many(broad, [(31, 12, 14, 1.0), (31, 11.8, 13, 1.05), (37, 12.2, 17, 1.15)], cells=LEAF_BEECH, tints=TROPIC, bark="bark", tone=PALE, n=13, per=40, card=4.4, flare=1.2, ribs=6, lean=.8))
grow(TREES + "tree_tropic", *many(broad, [(22, 9, 7, .85), (21, 9.3, 6.6, .9), (23, 8.8, 8, .85)], cells=LEAF_BEECH, tints=TROPIC, bark="bark_smooth", tone=GREY, n=12, per=46, card=3.5, flare=1.3, ribs=6))
rain = [(19.5, 8.4, 6, .8, LEAF_BEECH), (23, 7.6, 8, .85, LEAF_MAPLE), (14, 5.8, 4, .5, LEAF_BEECH), (13, 8.4, 4, .7, [("jungle_b", 1), ("beech_a", 3)])]
grow(TREES + "tropic_forest_biome_tree", *many(broad, [q + (t, "bark_smooth", GREY) for q, t in zip(rain, (TROPIC, LUSH, LUSH, TROPIC))], n=11, per=46, card=3.6, flare=1.2))
grow(TREES + "tamarix", *many(broad, [(14.4, 5.6, 3, .55), (13.4, 5.9, 2.8, .58)], cells=["cypress_a", "acacia_a"], tints=TAMARIX, bark="bark", tone=DARK, n=10, per=40, card=2.8, hang=.25, open_=.4, curl=.8, lean=1.2, gnarl=.2))
grow(TREES + "willow_a", *many(broad, [(16, 8.4, 5, .85)], cells=LEAF_OLIVE, tints=BIRCH, bark="bark_oak", tone=GREY, n=11, per=46, card=4.2, hang=.75, flat=.9))
grow(TREES + "acacia", *many(acacia, [(10.4, 7.4), (12.6, 7.6), (14.6, 7.8), (13, 9.6)], per=40, card=2.7))
grow(TREES + "acacia_large", v(acacia, 18, 21.5, 19, 1.05, per=44, card=3.8), v(acacia, 17.6, 20.5, 17, 1.1, per=44, card=3.8))
grow(TREES + "banyan", v(banyan, 21, 15.8, 2.3), v(banyan, 20.4, 16.2, 2.5))
grow(TREES + "strangler", v(strangler, 30, 10.4, 1.25), v(strangler, 29.4, 10.6, 1.35))
grow(TREES + "mangrove", v(mangrove, 12, 5.9), v(mangrove, 11, 6.1))
grow(TREES + "baobab", v(baobab, 17.6, 12.6, 2.7), v(baobab, 14.6, 10, 2.3), v(baobab, 15.4, 12, 2.9), v(baobab, 19.6, 11, 2.5))
grow(TREES + "baobab_new", v(baobab, 23.4, 15.2, 3.7, n=12, card=4), v(baobab, 23, 15.4, 4.0, n=12, card=4))
grow(TREES + "baobab_new_dead", v(baobab, 23.4, 14.8, 3.7, False, n=12, card=4), v(baobab, 23, 15, 4.0, False, n=12, card=4))
grow(TREES + "baobab_new_sapling", v(broad, 6.2, 3.6, 2.2, .26, LEAF_BEECH, SAVANNA, "bark_smooth", GREY, n=5, per=24, card=2.0, open_=.3))
grow(TREES + "baobab_new_young", v(baobab, 15.4, 7, 1.35, n=8, card=3), v(baobab, 14.6, 6.6, 1.45, n=8, card=3))

# Needles
grow(TREES + "fir_tree", *many(spruce, [(17.6, 4.1, 1.6, .40), (14, 2.8, 1.2, .30), (16, 4.9, 1.4, .42), (20.4, 3.6, 2.0, .42), (18.5, 3.2, 1.8, .38)], tints=FIR))
grow(TREES + "fir_tree_winter", *many(spruce, [(17.6, 4.1, 1.6, .40), (14, 2.8, 1.2, .30), (16, 4.9, 1.4, .42), (20.4, 3.6, 2.0, .42)], tints=FIR, snow=1.0, droop=.42))
grow(TREES + "snow_pine2", v(spruce, 17.6, 4.1, 1.6, .40, FIR, snow=1.0, droop=.42))
grow(TREES + "fir_sapling", *many(spruce, [(9.8, 4.2, .3, .20), (7.6, 4.3, .2, .20)], tints=[(.27, .41, .24), (.33, .47, .27)], levels=11))
grow(TREES + "cedar_atlas_sapling", v(spruce, 10.6, 4.8, .5, .24, CEDAR, ("cedar_a", "cedar_b"), GREY, levels=11, wide=.75, droop=.1, up=.12, bark="bark"))
grow(TREES + "cedar_atlas_young", *many(spruce, [(23.4, 5.3, 2.2, .55), (22, 5.4, 2, .55), (20, 4.9, 1.8, .48)], tints=CEDAR, cell=("cedar_a", "cedar_b"), tone=GREY, levels=16, wide=.72, droop=.08, up=.10, bark="bark", rough=.24, dead=4))
grow(TREES + "cedar_atlas", *many(pads, [(31, 11.4, 6.5, 1.0), (28, 10.8, 6, .95), (28.4, 10.2, 5.6, .95)], tints=CEDAR, n=11, per=36, card=3.6))
grow(TREES + "cedar_atlas_dead", *many(pads, [(31, 11.4, 6.5, 1.0), (28, 10.8, 6, .95)], tints=DEAD, n=11, dead=True, bark="bark_dead", tone=DEAD[0]))
pines = [(19, 8, 7.4, .60), (20.6, 7, 8, .58), (17.8, 6.8, 7, .52), (16.2, 7.4, 6, .52)]
grow(TREES + "pine", *many(broad, [q + (LEAF_PINE, PINE, "bark_pine", REDDISH) for q in pines], n=9, per=46, card=2.9, blob=3.1, flat=.62, open_=.3, flare=.6, lean=.9, inner=.1, fork=.75, rise=.5))
grow(TREES + "pine_w", *many(broad, [q + (LEAF_PINE, PINE, "bark_pine", REDDISH) for q in pines], n=9, per=46, card=2.9, blob=3.1, flat=.62, open_=.3, flare=.6, lean=.9, snow=1.0, inner=.1, fork=.75, rise=.5))
grow(TREES + "aleppo_pine", *many(broad, [(20, 7.6, 7, .58), (21.4, 7.8, 8, .60), (19.6, 5.6, 7, .50), (14.6, 4.4, 5, .40)], cells=LEAF_PINE, tints=ALEPPO, bark="bark_pine", tone=GREY, n=10, per=46, card=2.8, blob=2.9, flat=.75, open_=.35, lean=1.6, curl=.6, inner=.1, fork=.8, rise=.6))
grow(TREES + "pine_black", *many(broad, [(24, 8.4, 9, .72), (19.4, 9.4, 7, .75), (23.4, 8.2, 8.6, .72)], cells=[("pine_a", 2), ("pine_b", 2), ("cones", 1)], tints=BLACK, bark="bark_pine", tone=GREY, n=11, per=46, card=3.0, blob=3.4, flat=.58, flare=.7, inner=.1, fork=.8, rise=.45))
grow(TREES + "pine_black_dead", *many(bare, [(23.4, 7.2, 9, .70), (18.4, 9, 7, .75)], n=11, flat=.6))
grow(TREES + "pine_maritime", *many(broad, [(23, 7.2, 14, .62), (22.4, 7, 13.4, .60), (23.4, 7.4, 14.6, .62)], cells=LEAF_PINE, tints=ALEPPO, bark="bark_pine", tone=REDDISH, n=9, per=48, card=3.0, blob=3.2, flat=.55, flare=.6, lean=2.2, curl=.5, inner=.1, fork=.6, rise=.9))
grow(TREES + "pine_maritime_short", *many(broad, [(14, 8, 7, .62), (14.4, 7.8, 7, .60)], cells=LEAF_PINE, tints=ALEPPO, bark="bark_pine", tone=REDDISH, n=9, per=48, card=3.0, blob=3.3, flat=.52, flare=.6, lean=2.0, curl=.6, inner=.1, fork=.6, rise=.9))
slim_ = lambda t: math.sin(math.pi * min(.16 + t * .84, 1)) ** .60
grow(TREES + "mediterranean_cypress", *many(column, [(11, 1.75, .6, .28), (14, 1.85, .8, .32), (17, 2.2, 1.0, .36), (18.4, 1.9, 1.0, .36)], cells=LEAF_SCALE, tints=CYPRESS, count=250, card=2.3, wide=.62, up=1.7, profile=slim_, rough=.07))
grow(TREES + "mediterranean_cypress_tall", v(column, 16, 1.25, .8, .28, LEAF_SCALE, CYPRESS, count=210, card=2.0, wide=.62, up=1.9, profile=slim_, rough=.06))
grow(TREES + "cypress_mediterranean_wild", *many(column, [(16.4, 2.1, 1, .34), (18.6, 3.0, 1.2, .42), (21.6, 3.8, 1.6, .50), (13.6, 1.7, .8, .30)], cells=LEAF_SCALE, tints=CYPRESS, count=270, card=2.7, wide=.68, up=1.2, profile=slim_, rough=.24, lean=.8))
grow(TREES + "cypress_mediterranean_windswept", v(windswept, 11, 6.5), v(windswept, 13.4, 7.6), v(windswept, 14.6, 5.8), v(windswept, 9.4, 7.8))
grow(TREES + "juniper_prickly", v(column, 13, 5, .8, .55, LEAF_SCALE, JUNIPER, count=330, card=3.1, wide=.75, up=.7, rough=.30, lean=.8), v(column, 24, 5, 1.4, .70, LEAF_SCALE, JUNIPER, count=430, card=3.5, wide=.75, up=.9, rough=.28, lean=1), v(column, 10, 6, .5, .55, LEAF_SCALE, JUNIPER, count=330, card=3.0, wide=.8, up=.6, rough=.34))

# Palms: height of the trunk, length and width of a frond
palms_d = [(13, 6.2, 2.3), (19.4, 5.8, 2.2), (11.4, 6.2, 2.3), (22, 6.2, 2.3)]
for name in ("palm_date", "palm_date_new"):
    grow(TREES + name, *many(palm, palms_d, cell="date", tints=DATE, layer="bark_date", tone=BROWN, r=.48, count=34, dead=6, lean=1.0, fruit="dates", slim=.86, sag=.34))
grow(TREES + "palm_date_new_fruit", *many(palm, [(11.6, 6.1, 2.3), (17, 5.2, 2.1)], cell="date", tints=DATE, layer="bark_date", tone=BROWN, r=.48, count=34, dead=3, lean=.8, fruit="dates", slim=.86, sag=.34))
def stump_palm(s, high, r=.42):
    s.high, s.stiff = high, .4
    top = palm_trunk(s, high, r, "bark_date", (.52, .46, .38), 1.2, .3, .8)
    fronds(s, top, 5, 2.6, 1.0, "date", STRAW, 30, -70, .2, .6, 0, .8)
grow(TREES + "palm_date_dead", v(stump_palm, 17), v(stump_palm, 10), v(stump_palm, 11.6), v(stump_palm, 6))
grow(TREES + "palm_cretan_date_tall", *many(palm, [(22, 5.5, 2.0), (18, 4.8, 1.9), (13.6, 4.8, 1.9)], cell="date", tints=PALM, layer="bark_date", tone=BROWN, r=.40, count=30, dead=6, lean=1.3))
grow(TREES + "palm_cretan_date_short", *many(palm, [(13, 4.8, 1.9), (7, 4.2, 1.7), (4.6, 4.3, 1.7)], cell="date", tints=PALM, layer="bark_date", tone=BROWN, r=.40, count=28, dead=5, lean=.8))
grow(TREES + "palm_cretan_date_short_building", *many(palm, [(7, 4.2, 1.7), (5, 4.2, 1.7)], cell="date", tints=PALM, layer="bark_date", tone=BROWN, r=.38, count=26, dead=2, lean=.5))
grow(TREES + "palm_cretan_date", *many(palm, [(20, 5.4, 2.0), (12, 4.8, 1.9), (6, 4.2, 1.7)], cell="date", tints=PALM, layer="bark_date", tone=BROWN, r=.40, count=28, dead=5, lean=1))
def palm_group(s, sets, **more):
    keep, blocks = s.high, []
    for x, y, high, long, wide in sets:
        first = len(s.blocks)
        palm(s, high, long, wide, **more)
        for b in range(first, len(s.blocks)):
            q = list(s.blocks[b])
            q[0] = q[0] + np.array((x, y, 0))
            s.blocks[b] = tuple(q)
grow(TREES + "palm_cretan_date_patch", v(palm_group, ((0, 0, 13, 4.8, 1.9), (2.6, 1.6, 8, 4.3, 1.7), (-2.2, 2.0, 5.4, 4.1, 1.7), (.6, -2.6, 3.4, 4.0, 1.6)), cell="date", tints=PALM, layer="bark_date", tone=BROWN, r=.38, count=22, dead=3, lean=1.4))
senegal = [((0, 0, 11, 4.2, 1.7), (1.4, .8, 7.4, 3.9, 1.6), (-1.1, 1.0, 4.6, 3.7, 1.5)), ((0, 0, 9.4, 4.2, 1.7), (-1.4, -.6, 6, 3.9, 1.6)), ((0, 0, 5, 3.8, 1.6),), ((0, 0, 10, 4.0, 1.7),)]
grow(TREES + "palm_senegal_date", *many(palm_group, [(q,) for q in senegal], cell="date", tints=SAVANNA, layer="bark_date", tone=BROWN, r=.30, count=22, dead=3, lean=1.6))
grow(TREES + "palm_tropical", *many(palm, [(20, 6.6, 3.0), (14, 6.6, 3.0), (11, 7, 3.1), (21, 6.8, 3.0)], tints=PALM, r=.40, count=24, lean=4.0, fruit="nuts", dead=3, slim=.62, sag=.55))
grow(TREES + "palm_tropical_tall", *many(palm, [(22, 5.6, 2.7), (14, 5.2, 2.6), (18, 5, 2.6)], tints=PALM, r=.36, count=24, lean=2.0, fruit="nuts", dead=3, slim=.62, sag=.52))
grow(TREES + "palm_royal", *many(palm, [(19, 5.6, 2.8), (21, 7.2, 3.2), (22, 7.6, 3.3), (19.6, 6.2, 3.0)], tints=PALM, r=.58, count=20, lean=.4, dead=0, shaft=(.42, .56, .22), tone=(.74, .70, .62), slim=.66, belly=.16, sag=.50))
grow(TREES + "palm_areca", *many(palm, [(15, 4.6, 2.2), (20, 5.4, 2.4), (24.6, 5, 2.3), (27, 5.2, 2.4)], tints=LUSH, r=.24, count=14, lean=1.2, dead=0, shaft=(.44, .60, .22), tone=(.60, .60, .44), slim=.85, sag=.45, low_=-10))
grow(TREES + "palm_nipa", *many(palm, [(1.2, 11, 3.0), (.8, 11.5, 3.0)], tints=LUSH, r=.5, count=16, lean=.2, dead=2, low_=22, high_=84, sag=.22))
grow(TREES + "palm_palmyra", *many(fan_palm, [(12, 4.4), (16, 4.6), (23, 4.6)], tints=SAVANNA, r=.48, layer="bark_palm", tone=DARK, count=40, dead=8, lean=.6))
def doum(s, high, size):
    """The only palm whose trunk forks."""
    s.high = high + size
    fork = high * .42
    s.tube(bezier((0, 0, -1.2), (.2, .1, fork * .5), (0, 0, fork), s.pick(6, 4, 2)), (.50, .44, .42), "bark_palm", BROWN, s.pick(9, 6, 4), (1, .85), (.35, .8, 7))
    for i, (x, y, z) in enumerate(((-3.4, .6, high * .92), (3.2, -1.2, high), (.4, 3.2, high * .84), (-.4, -3.0, high * .78))):
        if s.detail == 2 and i == 3:
            continue
        s.tube(bezier((0, 0, fork - .3), (x * .75, y * .75, fork + (z - fork) * .35), (x, y, z), s.pick(6, 4, 2)), (.38, .32, .28), "bark_palm", BROWN, s.pick(8, 5, 3), (.85, .75))
        fan_palm(s, z, size, SAVANNA, count=22, dead=4, top=(x, y, z))
        for j in range(s.pick(5, 0, 0)):
            a = j * 1.3
            s.ball((x + math.cos(a) * .7, y + math.sin(a) * .7, z - .3 - .2 * (j % 2)), .30, "fruit", (.56, .32, .14))
grow(TREES + "palm_doum", v(doum, 16, 3.4), v(doum, 18, 3.8))
def fan_group(s, sets, **more):
    for x, y, high, size in sets:
        top = np.array((x * 1.5, y * 1.5, high))
        s.high = high + size
        s.tube(bezier((x * .4, y * .4, -1), (x, y, high * .5), top, s.pick(7, 4, 2)), (.38, .34, .32), "bark_date", BROWN, s.pick(8, 6, 4), (.9, .7), (.2, .6, 5))
        fan_palm(s, high, size, top=top, **more)
fans = [((0, 0, 6.4, 3.4), (2.4, 1.2, 4.6, 3.1), (-2.0, 1.6, 3.2, 3.0), (.4, -2.4, 2.4, 2.9)), ((0, 0, 9.6, 3.4),), ((.5, 0, 12, 3.5), (-2.2, 1.2, 7, 3.2)), ((0, 0, 7.4, 3.3), (1.8, -1.4, 4, 3))]
grow(TREES + "palm_medit_fan_new", *many(fan_group, [(q,) for q in fans], tints=[(.38, .49, .24), (.45, .54, .27)], count=26, dead=5))
grow(TREES + "palm_medit_fan_palm", *many(fan_group, [(q,) for q in fans[1:]], tints=[(.38, .49, .24), (.45, .54, .27)], count=26, dead=5))
grow(TREES + "bamboo", v(bamboo, 17, 5, 14), v(bamboo, 20, 6, 18))
grow(TREES + "bamboo_02", v(bamboo, 17, 5, 14))
grow(TREES + "bamboo_single", v(bamboo, 17, 3.8, 6, .19), v(bamboo, 15.6, 4.1, 5, .19), v(bamboo, 13.6, 3.6, 5, .17))
grow(TREES + "bamboo_dragon", v(bamboo, 31, 13.5, 34, .34, (.46, .52, .22), card=4.6, per=9))
grow(TREES + "banana", v(banana, 11.4, 4.8), v(banana, 13, 5.4))

# Bushes
grow(TREES + "temperate_bush_biome", v(bush, 5, 4.4, LEAF_BEECH, OAK), v(bush, 6.6, 6.2, LEAF_OAK, BEECH, n=7, card=2.1), v(bush, 3.6, 5.2, LEAF_BEECH, ELM, n=6), v(bush, 8.4, 5.8, LEAF_MAPLE, MAPLE, n=8, card=2.2))
grow(TREES + "temperate_bush_biome_winter", *many(bush, [(5, 4.4), (6.6, 6.2), (3.6, 5.2), (8.4, 5.8)], cells=["twigs_a", "twigs_b"], tints=WINTER, snow=.8, card=2.4, per=16))
grow(FLORA + "bush_temperate_autumn", v(bush, 5, 4.4, LEAF_BEECH, RED), v(bush, 6.6, 6.2, LEAF_OAK, AUTUMN, n=7, card=2.1), v(bush, 3.6, 5.2, LEAF_BEECH, GOLDEN, n=6), v(bush, 8.4, 5.8, LEAF_MAPLE, RUST, n=8, card=2.2))
grow(TREES + "tropic_bush_biome", v(rosette, 5.2, ["jungle_a"], LUSH, 8, .85, .08, 1.0, 2, .15), v(bush, 5.2, 4.3, LEAF_BEECH, TROPIC, card=2.2), v(rosette, 4.2, ["jungle_b"], TROPIC, 8, .75, .08, 1.1, 2, .2), v(bush, 7.6, 3.6, ["jungle_b", "beech_a"], LUSH, card=2.8, n=6, per=18))
grow(TREES + "acacia_bush_small", v(bush, 3.4, 3, LEAF_ACACIA, SAVANNA, card=1.7))
def grape_row(s):
    s.high = 7
    for y in (-2, 2):
        s.tube([(0, y, -.4), (0, y, 4.0)], (.13, .11), "bark", BROWN, s.pick(6, 5, 3))
    for z in (2.2, 3.6):
        s.tube([(0, -2.3, z), (0, 2.3, z)], (.05, .05), "bark", BROWN, 4)
    s.tube(bezier((0, .2, -.3), (.2, .6, 1.4), (0, 0, 2.6), s.pick(6, 4, 2)), (.20, .14), "bark_oak", DARK, s.pick(7, 5, 3), rough=.1 if s.detail == 0 else 0)
    s.crown([(np.array((0, y, 3.2)), (.75, 1.1, 1.3)) for y in (-1.5, 0, 1.5)], 24, 1.7, [("grapes", 3), ("maple_a", 1)], [(.36, .52, .20), (.44, .57, .23)], 1.2, 4.6, below=-.8)
grow(FLORA + "forage_grapes", v(grape_row))
berry_leaf = [(.32, .46, .19), (.40, .52, .22), (.28, .41, .18)]
grow(FLORA + "berry_bush", v(bush, 4.6, 4.3, [("berries", 4), ("beech_a", 1)], berry_leaf, n=6, card=2.0), v(bush, 4.2, 4.4, [("berries", 4), ("beech_b", 1)], berry_leaf, n=6, card=2.0))
grow(FLORA + "berry_bush_02", v(bush, 3.0, 2.9, [("berries", 4), ("beech_a", 1)], berry_leaf, card=1.6), v(bush, 3.1, 2.8, [("berries", 1)], berry_leaf, card=1.6))
grow(FLORA + "berry_bush_03", v(bush, 3.0, 2.9, [("berries_dark", 4), ("beech_a", 1)], [(.28, .43, .22), (.36, .49, .25)], card=1.6), v(bush, 3.1, 2.8, [("berries_dark", 1)], [(.28, .43, .22), (.36, .49, .25)], card=1.6))
grow(FLORA + "berry_bush_autumn_01", v(bush, 3.0, 2.9, [("berries", 4), ("beech_a", 1)], AUTUMN, card=1.6), v(bush, 3.1, 2.8, [("berries", 1)], GOLDEN, card=1.6))
grow(FLORA + "bush_berries_large", v(bush, 3.3, 3.4, [("berries_dark", 3), ("maple_a", 1)], berry_leaf, n=6, card=1.8), v(bush, 3.4, 3.3, [("berries", 3), ("maple_a", 1)], berry_leaf, n=6, card=1.8))
SCRUB = [(.44, .47, .27), (.50, .52, .30), (.38, .43, .25)]
PARCHED = [(.60, .54, .32), (.66, .58, .36), (.54, .50, .30)]
grow("flora/bushes/medit_scrub_01", v(bush, 2.9, 2.2, LEAF_OLIVE, OLIVE, card=1.4), v(bush, 3.5, 3.4, LEAF_BEECH, CAROB, card=1.4), v(bush, 2.0, 2.9, ["lavender", "olive_a"], OLIVE, card=1.5), v(bush, 4.7, 3.0, LEAF_SCALE, JUNIPER, card=1.7))
grow("flora/bushes/medit_scrub_02", v(bush, 2.9, 2.2, ["scrub", "olive_a"], PARCHED, card=1.6), v(bush, 3.5, 3.4, ["scrub", "beech_a"], PARCHED, card=1.6), v(bush, 2.0, 2.9, ["scrub"], PARCHED, card=1.7), v(bush, 4.7, 3.0, LEAF_SCALE, DRY, card=1.7))


def set_of(names, builders, **options):
    for name in names.split():
        grow(FLORA + name, *builders, **options)


def bushes(tints, dry, lush):
    """Small, middle and large bushes in three moods."""
    return {"": tints, "_dry": dry, "_lush": lush}


for kind, moods, cells in (("medit", bushes(SCRUB, PARCHED, CAROB), LEAF_OLIVE + LEAF_BEECH[:1]), ("tempe", bushes(OAK, DRY, BEECH), LEAF_BEECH + LEAF_OAK[:1])):
    for mood, tints in moods.items():
        leaves = cells if mood != "_dry" else ["scrub"] + cells
        grow(FLORA + f"bush_{kind}_sm{mood}", *many(bush, [(2.6, 1.6), (2.4, 1.8), (1.9, 1.9)], cells=leaves, tints=tints, n=3, card=1.25, per=14, stems=3), spread=.3)
        grow(FLORA + f"bush_{kind}_me{mood}", *many(bush, [(5.6, 2.4), (5.0, 2.3), (6.0, 2.8)], cells=leaves, tints=tints, n=5, card=1.7, per=20), spread=.25)
        grow(FLORA + f"bush_{kind}_la{mood}", *many(bush, [(5.6, 3.2), (6.2, 4.0), (6.8, 3.6)], cells=leaves, tints=tints, n=6, card=2.0, per=24), spread=.25)
set_of("bush_medit_underbrush", many(bush, [(3.8, 6.0), (4.2, 6.4)], cells=LEAF_OLIVE + ["scrub"], tints=SCRUB, n=9, card=2.0, per=18, blob=2.1))
set_of("bush_tempe_underbrush", many(bush, [(3.8, 6.0), (4.2, 6.4)], cells=LEAF_BEECH + ["heather"], tints=DRY + OAK[:1], n=9, card=2.0, per=18, blob=2.1))
set_of("bush_tempe_a", [v(bush, 3.8, 4.0, LEAF_BEECH + ["scrub"], DRY, card=1.8), v(bush, 6.8, 5.2, LEAF_OAK, OAK, n=7, card=2.2), v(bush, 5.4, 6.4, LEAF_BEECH, DRY + OAK, n=8, card=2.2)])
set_of("bush_tempe_b", [v(bush, 3.8, 4.4, LEAF_OAK, OAK, card=2.0), v(bush, 7.6, 6.4, LEAF_MAPLE, BEECH, n=8, card=2.4)])
set_of("bush_juniper_prickly", many(bush, [(3.0, 4.4), (2.9, 4.3), (2.5, 3.9)], cells=LEAF_SCALE, tints=JUNIPER, n=6, card=1.8, per=24))
set_of("bush_highlands", [v(bush, 3.4, 1.4, ["heather"], [(.42, .44, .26)], n=3, card=1.7, per=14), v(bush, 3.6, 1.9, ["heather", "scrub"], [(.42, .44, .26)], n=4, card=1.7, per=14), v(bush, 3.0, 1.5, ["heather"], [(.46, .46, .28)], n=3, card=1.6, per=14)])
set_of("bush foliagebush", [v(bush, 2.4, 1.4, LEAF_BEECH, BEECH, n=3, card=1.3, per=14), v(bush, 3.4, 1.8, LEAF_BEECH, OAK, n=4, card=1.4, per=16)])
set_of("bush_dry_a", [v(bush, 2.7, 2.6, ["scrub", "olive_a"], PARCHED, n=4, card=1.6, per=13), v(bush, 3.3, 2.5, ["scrub"], PARCHED, n=4, card=1.8, per=12), v(bush, 2.1, 1.8, ["scrub"], PARCHED, n=3, card=1.4, per=12)], spread=.3)
set_of("bush_desert_dry_a", [v(bush, 3.4, 3.4, ["scrub"], PARCHED, n=5, card=2.1, per=11), v(bush, 2.0, 3.6, ["scrub"], [(.56, .48, .34)], n=5, card=1.8, per=11)], spread=.3)
set_of("bush_desert_a", [v(bush, 3.6, 3.5, ["scrub", "olive_a"], OLIVE, n=5, card=1.9, per=14), v(bush, 2.0, 3.6, ["scrub", "acacia_a"], SCRUB, n=5, card=1.7, per=14)], spread=.3)
set_of("plant_desert_a", [v(rosette, 2.7, ["aloe"], [(.44, .52, .34), (.50, .56, .38)], 7, .75, .06), v(rosette, 1.9, ["aloe"], [(.46, .50, .32)], 6, .7, .06), v(tufts, ["grass_wispy", "grass_dry"], STRAW, 1.6, 2.3, 7)], spread=.3)
set_of("plant_medit_artichoke", [v(rosette, 1.9, ["thistle"], [(.48, .55, .40), (.54, .60, .44)], 6, .55), v(rosette, 1.4, ["thistle"], [(.48, .55, .40)], 5, .5)], spread=.3)
set_of("shrub_spikes", [v(rosette, 2.4, ["aloe"], [(.42, .52, .36)], 8, .7)])
set_of("bush_tropic_a", [v(rosette, 4.2, ["jungle_a"], LUSH, 7, .85, .08, 1, 2, .15), v(bush, 2.4, 3.4, LEAF_BEECH, TROPIC, card=1.8), v(rosette, 3.4, ["jungle_b"], TROPIC, 7, .7, .08, 1.1, 2, .2), v(rosette, 2.6, ["jungle_a"], TROPIC, 6, .8)])
set_of("bush_tropic_b", [v(rosette, 3.3, ["jungle_b"], LUSH, 7, .75, .08, 1.1, 2, .2), v(bush, 3.6, 2.6, LEAF_BEECH, LUSH, card=1.7, n=4), v(rosette, 2.5, ["jungle_a"], TROPIC, 6, .8)])
set_of("plant_tropic_large", [v(rosette, 2.4, ["jungle_a"], TROPIC, 7, 1.3, .06, 1, 2, .15), v(rosette, 2.8, ["jungle_b"], LUSH, 7, 1.3, .06, 1.1, 2, .2), v(ferns, 2.8)], spread=.3)
set_of("plant_tropic_a", [v(rosette, 2.1, ["jungle_a"], LUSH, 6, .9), v(rosette, 1.4, ["jungle_b"], TROPIC, 5, .8)], spread=.3)
set_of("plant_sm plant_lg", [v(rosette, 1.7, ["jungle_b"], BEECH, 6, .9), v(rosette, 1.4, ["thistle"], BEECH, 5, .7)], spread=.3)
set_of("shrub_tropic_plant_a shrub_tropic_plant_b", [v(rosette, 2.8, ["jungle_a"], TROPIC, 7, .75, .08, 1, 2, .1), v(rosette, 2.8, ["jungle_b"], LUSH, 7, .7, .08, 1.1, 2, .2)])
def flowering(s, size):
    rosette(s, size, ["jungle_b"], LUSH, 7, .75, .08, 1.1, 2, .2)
    for i in range(s.pick(5, 3, 0)):
        a = i * 2.4
        e = np.array((math.cos(a) * size * .28, math.sin(a) * size * .28, size * s.chance(.8, 1.05)))
        s.tube(bezier((0, 0, 0), (0, 0, size * .5), e, 4), (.05, .03), "bark_smooth", (.42, .54, .22), 4)
        s.cards([e - UP * .1] * 3, [UP + (math.cos(b) * .5, math.sin(b) * .5, 0) for b in (0, 2.1, 4.2)], [(math.cos(b), math.sin(b), .2) for b in (0, 2.1, 4.2)], .9, .8, "aloe", (.90, .24, .16) if i % 2 else (.92, .52, .16), (.8, 1.05), UP, .3)
set_of("shrub_tropic_plant_flower", [v(flowering, 3.2)])
set_of("shrub_tropic_palm", [v(palm, .3, 3.0, 1.4, tints=TROPIC, r=.25, count=14, lean=.1, dead=0, low_=12)])
set_of("shrub_fanpalm", [v(fan_palm, .8, 2.3, [(.38, .49, .24), (.45, .54, .27)], r=.32, count=20, lean=.1, dead=3)])
set_of("ferns eyecandy_fern", [v(ferns, 2.9), v(ferns, 2.5, 9)], spread=.25)
grow(TREES + "eyecandy_fern", v(ferns, 2.7), v(ferns, 2.4, 9))
def fern_field(s, reach, n, tints=BEECH):
    for i in range(s.pick(n, n * 2 // 3, n // 3)):
        first, a, d = len(s.blocks), i * 2.399963, reach * math.sqrt((i + .4) / n)
        ferns(s, s.chance(1.8, 2.8), 9, tints)
        for b in range(first, len(s.blocks)):
            q = list(s.blocks[b])
            q[0] = q[0] + np.array((math.cos(a) * d, math.sin(a) * d, 0))
            s.blocks[b] = tuple(q)
grow("props/special/eyecandy/forest_floor_ferns", v(fern_field, 5.6, 15))
grow(TREES + "lavender_bush_01", v(bush, 2.3, 2.2, ["lavender"], [(.46, .54, .36)], n=4, card=1.9, per=15, rise=.9))
grow(TREES + "lavender_bush_02", v(bush, 2.3, 2.2, ["lavender"], [(.46, .54, .36)], n=4, card=1.9, per=15, rise=.9))
grow(TREES + "poppy_bush_01", v(tufts, ["poppies"], [(.42, .52, .24)], 1.9, 2.3, 12))
grow(FLORA + "plants_healer", v(tufts, ["lavender", "grass_bloom"], BEECH, 1.6, 2.6, 9), v(rosette, 3, ["thistle"], BEECH, 7, .6), v(bush, 4, 2, ["berries", "beech_a"], OAK, n=3, card=1.5))

# Grass: pictures, colours, reach, height, number
FRESH, FIELD, BROWNED, GOLD = [(.42, .54, .22), (.48, .58, .25), (.38, .50, .21)], [(.50, .56, .27), (.56, .60, .30), (.45, .53, .25)], [(.60, .56, .32), (.66, .60, .36), (.54, .52, .30)], [(.70, .62, .36), (.76, .67, .41), (.64, .58, .34)]
def lawn(cells, tints, high, reach=3.0, wide_reach=5.0, n=(10, 20)):
    return [v(tufts, cells, tints, reach, high, n[0]), v(tufts, cells, tints, wide_reach, high, n[1]), v(tufts, cells, tints, reach * 1.15, high * .9, n[0])]
G, T, D_, W_ = "grass", "grass_tall", "grass_dry", "grass_wispy"
for names, cells, tints, high in (
        ("grass_medit_field", [T, D_], FIELD, 2.0), ("grass_soft_large_tall", [T, G], FRESH, 2.2), ("grass_savanna", [D_, W_], GOLD, 2.2), ("grass_temp_field", [T, G], FRESH, 1.9), ("grass_soft_small_tall", [G, T], FRESH, 1.8), ("grass_soft_large", [G], FRESH, 1.5),
        ("grass_soft_dry_small", [G, D_], BROWNED, 1.3), ("grass_soft_dry_small_tall", [D_, T], BROWNED, 1.8), ("grass_soft_small", [G], FRESH, 1.3), ("grass_tropic_field", [T, G], [(.36, .54, .18), (.43, .60, .21)], 2.1), ("grass_temp_field_dry", [T, D_], BROWNED, 1.9), ("grass_soft_dry_large_tall", [D_, T], BROWNED, 2.2),
        ("grass_soft_dry_large", [G, D_], BROWNED, 1.5), ("grass_tropical", [T, G], [(.36, .54, .18), (.43, .60, .21)], 2.0), ("grass_woody", [W_, G], FIELD, 1.9), ("grass_woody_dry", [W_, D_], GOLD, 1.9), ("grass_temp_field_brown", [D_, T], [(.52, .44, .28), (.58, .50, .32)], 1.9), ("grass_field_flowering_tall", [("grass_bloom", 2), (T, 1)], FRESH, 1.9),
        ("grass_field_dry_tall grass_field_dry_tall_b farming_barley_harvest_b", [D_, "wheat"], GOLD, 2.0)):
    set_of(names, lawn(cells, tints, high), spread=.3)
for names, cells, tints, high in (("grass_tufts_a", [G, D_], FIELD, 1.2), ("grass_soft_tuft_a", [G], FRESH, 1.2), ("grass_soft_dry_tuft_a", [G, D_], BROWNED, 1.2), ("grass_field_bloom_short", ["grass_bloom"], FRESH, 1.2), ("grass_field_lush_short", [G], LUSH, 1.2), ("grass_field_parched_short", [D_, G], GOLD, 1.1), ("reeds_a", [T, "reeds"], FIELD, 1.8)):
    set_of(names, [v(tufts, cells, tints, .9, high, 5), v(tufts, cells, tints, .7, high * 1.5, 4), v(tufts, cells, tints, 1.0, high, 5)], spread=.35)
for names, cells, tints, high in (("reeds_pond_lush_a reeds_pond_lush_b", ["reeds", T], FRESH, 3.6), ("reeds_pond_dry", ["reeds", D_], GOLD, 3.6), ("reeds_beach reeds_beach_mythos reeds_beach_2", ["reeds", W_], FIELD, 3.2), ("grass_field_lush_tall", [T, G], LUSH, 2.9), ("grass_medit_flowering_tall", [("grass_bloom", 2), (T, 2), ("lavender", 1)], FIELD, 2.7), ("farming_barley_harvest_a", ["wheat"], GOLD, 2.8), ("grass_field_parched_tall", [D_, W_], GOLD, 2.8)):
    set_of(names, [v(tufts, cells, tints, 2.0, high, 10, .95), v(tufts, cells, tints, 2.0, high * 1.3, 9, .9), v(tufts, cells, tints, 1.9, high, 9, .95)], spread=.25)
set_of("reeds_giant", [v(tufts, ["reeds", "cattails"], FIELD, 2.8, 6.4, 13, .62, .16), v(tufts, ["reeds"], FRESH, 2.5, 6.0, 12, .62, .16)])
set_of("papyrus", [v(tufts, ["papyrus"], LUSH, 2.8, 6.6, 12, .82, .22), v(tufts, ["papyrus"], LUSH, 2.5, 6.0, 11, .82, .22)])
set_of("cattails", [v(tufts, ["cattails"], FRESH, 1.4, 5.8, 8, .60, .12), v(tufts, ["cattails"], FRESH, 1.3, 5.2, 7, .62, .12)])
set_of("cattails_autumn", [v(tufts, ["cattails"], GOLD, 1.4, 5.8, 8, .60, .12)])
set_of("grass_summer grass_leafy", [v(tufts, [T, "grass_bloom"], FRESH, 2.2, 2.0, 9), v(tufts, [G, T], FIELD, 2.3, 2.7, 9)], spread=.25)
set_of("grass_wispy", [v(tufts, [W_], GOLD, 1.0, 4.0, 6, .8)])
set_of("grass_tropic_field_tall", [v(tufts, [T, G], [(.36, .54, .18), (.43, .60, .21)], 18, 3.0, 120, 1.5, .1)])
set_of("grass_savanna_field_tall", [v(tufts, [D_, W_], GOLD, 18, 3.0, 120, 1.5, .1)])
set_of("flower_bright", [v(tufts, ["poppies", "grass_bloom"], FRESH, .5, 2.0, 4)])
grow(TREES + "grass_1", v(tufts, [G], FRESH, .5, 1.6, 4))
grow("flora/rice_sprout", v(tufts, ["rice"], FRESH, .5, 1.5, 3))
grow("flora/rice_sprout_paddy", v(tufts, ["rice"], FRESH, .5, 1.5, 3))
def meadow_floor(s, reach):
    patch(s, "floor", 6.5, OAK, 4, .08, reach * .55)
    keep = list(s.blocks)
    tufts(s, ["grass", ("grass_bloom", .4)], FRESH, reach, 1.1, 22)
set_of("temperate_forest_floor_grass", [v(meadow_floor, 5.6), v(meadow_floor, 5.2)])
set_of("grass_underbrush_mediterranean", [v(tufts, [G, D_], FIELD, 12, .9, 70, 1.8)])
set_of("water_lillies", [v(patch, "lilies", 3.9, [(.36, .54, .22), (.42, .58, .25)], 1, .05), v(patch, "lilies", 3.5, [(.38, .54, .22)], 1, .05)], spread=.25)
set_of("pond_lillies_large", [v(patch, "lilies", 5.4, [(.36, .54, .22), (.42, .58, .25)], 12, .05, 9.0)])
set_of("decals_flowers_daisies", [v(patch, "daisies", 5, FRESH, 3, .06, 3)])
set_of("decal_palms", [v(patch, "litter", 5, STRAW, 2, .06, 2)])
set_of("decal_palms_patch", [v(patch, "litter", 6, STRAW, 4, .06, 5)])
set_of("olive_decal", [v(patch, "litter", 5, OLIVE, 2, .06, 2)])
set_of("decal_dates", [v(patch, "litter", 5, RUST, 2, .06, 2)])
grow("props/special/eyecandy/ground_leaves_decal_01", v(patch, "litter", 7, AUTUMN, 4, .06, 4))
def fallen(s, n, size, cell="date", tints=STRAW):
    """Dry fronds on the ground."""
    s.high, s.stiff = 1e6, 0
    for i in range(n):
        a = s.chance(0, TAU)
        d = np.array((math.cos(a), math.sin(a), .05))
        s.cards([-d * size * .5 + (s.chance(-1, 1) * (n > 1), s.chance(-1, 1) * (n > 1), .12 + .10 * i)], [d], [UP + (0, 0, 0)], size, size * .38, cell, s.shades(tints, 1), (.8, .95), [UP], 0, s.pick(3, 2, 1), size * .05, True, .12)
set_of("palm_date_leaves_fallen palm_date_leaves_a palm_date_leaves_b", [v(fallen, 4, 5.4), v(fallen, 3, 5.0)])
set_of("palm_date_leaves_c palm_date_leaves_d", [v(fallen, 1, 5.2)])
def apples_down(s, n, reach):
    s.high = 1e6
    for i in range(s.pick(n, n // 2, n // 4)):
        a, d = i * 2.399963, reach * math.sqrt((i + .3) / n) * s.chance(.7, 1.1)
        s.ball((math.cos(a) * d, math.sin(a) * d, .22), .24, "fruit", s.shades([(.70, .16, .08), (.76, .42, .14), (.60, .50, .16)], 1)[0], .92)
set_of("fallen_apples", [v(apples_down, 26, 4), v(apples_down, 20, 3.4)])
def row(s, n, step, high, reach):
    for i in range(n):
        first = len(s.blocks)
        column(s, high * s.chance(.94, 1.04), reach, .3, .16, LEAF_SCALE, CYPRESS, count=110, card=1.6, wide=.62, up=1.8, profile=slim_, rough=.06)
        for b in range(first, len(s.blocks)):
            q = list(s.blocks[b])
            q[0] = q[0] + np.array(((i - (n - 1) / 2) * step, 0, 0))
            s.blocks[b] = tuple(q)
set_of("cypress_row_a", [v(row, 4, 1.6, 9.4, .75)])
for name, high, reach in (("cypress_potted_a", 6.0, .62), ("cypress_potted_b", 4.4, .62)):
    def potted(s, high=high, reach=reach):
        s.high = high
        s.tube([(0, 0, -.1), (0, 0, .5), (0, 0, 1.1)], (.42, .60, .66), "ceramic", (.72, .44, .28), s.pick(12, 8, 5))
        s.tube([(0, 0, 1.0), (0, 0, 1.02)], (.60, .01), "soil", (.36, .26, .18), s.pick(12, 8, 5))
        first = len(s.blocks)
        column(s, high, reach, .2, .10, LEAF_SCALE, CYPRESS, count=100, card=1.3, wide=.62, up=1.8, profile=slim_, rough=.05)
        for b in range(first, len(s.blocks)):
            q = list(s.blocks[b])
            q[0] = q[0] + np.array((0, 0, 1.0))
            s.blocks[b] = tuple(q)
    grow("props/special/eyecandy/" + name, v(potted))

# Small copies for the big maps of the campaigns
for name, maker, sets in (("trees_pine_clumps", "fir", ((13, 9), (7, 6.6))), ("trees_palm_clumps", "palm", ((9, 7), (7, 6))), ("trees_cypress_clumps", "cypress", ((6, 6.4), (5, 6.4)))):
    def clump(s, reach, high, kind=maker):
        n = s.pick(9, 9, 6)
        for i in range(n):
            first = len(s.blocks)
            h, d, a = high * s.chance(.7, 1.0), reach * .42 * math.sqrt((i + .2) / n), i * 2.399963
            if kind == "fir":
                spruce(s, h, h * .24, .4, .12, FIR, levels=8, ring=5)
            elif kind == "palm":
                palm(s, h * .72, h * .36, h * .15, tints=PALM, r=.14, count=12, lean=.6, dead=0)
            else:
                column(s, h, h * .12, .2, .1, LEAF_SCALE, CYPRESS, count=60, card=h * .18, up=1.7, profile=slim_, rough=.06)
            for b in range(first, len(s.blocks)):
                q = list(s.blocks[b])
                q[0] = q[0] + np.array((math.cos(a) * d, math.sin(a) * d, 0))
                s.blocks[b] = tuple(q)
    grow("campaigns/flora/" + name, *many(clump, sets))
