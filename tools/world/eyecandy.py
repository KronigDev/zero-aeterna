"""Small things that stand around on the maps: barrels, baskets, hay, wells, carts, tables, treasures, piles of stone and wood."""
import math

import numpy as np

import things as t
from kit import X, Y, Z, blend, shade_of, vec
from works import look, work

WOOD, PALE, DARK, GREY, OAK = (.50, .36, .24), (.70, .54, .36), (.34, .25, .18), (.56, .50, .42), (.44, .33, .23)
STONES = {"granite": ("stone", (.60, .59, .58)), "limestone": ("stone", (.84, .79, .68)), "sandstone": ("stone", (.84, .68, .46)), "red": ("stone", (.68, .38, .28)), "redstone": ("stone", (.68, .38, .28)), "marble": ("marble", (.92, .90, .86))}
CLAYS = {"hele": ((.74, .40, .24), (.22, .16, .14), (.82, .60, .38)), "rome": ((.72, .38, .24), (.80, .56, .36), (.60, .28, .18)), "iber": ((.80, .56, .36), (.72, .42, .26), (.86, .72, .52)), "celt": ((.56, .40, .28), (.44, .32, .24), (.66, .48, .32))}
GOLD, BRONZE, IRON, LINEN, STRAW = t.GOLD, t.BRONZE, t.IRON, t.LINEN, t.STRAW
P = "props/special/eyecandy/"


def prop(actor, *variants, free=True, folder="things", **options):
    """Every variant: (function, arguments...) or (function, arguments, options)."""
    looks = []
    for i, v in enumerate(variants):
        maker, *arguments = v
        more = arguments.pop() if arguments and isinstance(arguments[-1], dict) else {}
        name = folder + "/" + actor.split("/", 1)[-1].replace("special/eyecandy/", "").replace("structures/", "").replace("/", "_") + ("." + "abcdefghijkl"[i] if len(variants) > 1 else "")
        work(name, *arguments, **more)(maker)
        looks.append([name])
    look(actor, *looks, free_turn=free, spread=options.pop("spread", .06 if free else 0), **options)


def same(actor, other):
    """An actor that looks like another one."""
    from works import LOOKS
    LOOKS[actor] = LOOKS[other]


def turned(s, a, f, *arguments):
    with s.here(0, 0, 0, a): f(s, *arguments)


def scaled(s, k, f, *arguments):
    with s.here(0, 0, 0, 0, k): f(s, *arguments)


# Barrels, boxes, pots --------------------------------------------------------------------------------------------------------------------

def barrel(s, k=1.6, tint=WOOD, open_=None):
    with s.here(0, 0, 0, 0, k): t.barrel(s, tint=tint, open_=open_)


def barrels(s, spots, tint=WOOD, k=1.6):
    """Spots: x, y, z, turn, lying."""
    for i, (x, y, z, turn, lying) in enumerate(spots):
        with s.here(x, y, z, turn, k * (1 - .06 * (i % 3))): t.barrel(s, tint=shade_of(tint, .9 + .12 * (i % 3)), lying=lying)


def sunk(s, float_=False):
    """Barrels, boards and a chest that stick in the sand or drift in the water."""
    for i, (x, y, z, turn, tilt) in enumerate(((-.5, -1.6, -.9, 20, .5), (.6, .2, -1.1, 130, -.7), (-.4, 1.7, -.7, 260, .9))):
        first = len(s.points)
        with s.here(0, 0, 0, 0, 1.6): t.barrel(s, tint=shade_of(WOOD, .8 + .1 * i))
        c, q = math.cos(tilt), math.sin(tilt)
        for k in range(first, len(s.points)):
            p = s.points[k]
            s.points[k] = vec(p[0] * c + p[2] * q + x, p[1] + y, p[2] * c - p[0] * q + z + .4)
    for i in range(5):
        a = s.chance(0, 6.3)
        p = vec(s.chance(-1.1, 1.1), s.chance(-2.3, 2.3), .06)
        s.use("fixed", shade_of(PALE, s.chance(.75, 1.05)))
        s.bar(p - vec(math.cos(a), math.sin(a), .10) * 1.1, p + vec(math.cos(a), math.sin(a), .12) * 1.1, .34, .09, "wood")
    if float_:
        with s.here(.7, -1.0, -.25, 35, 1.3): t.crate(s, 1.0, .9, .8, PALE)


def crate(s, k=1.2, content=None, tint=PALE):
    with s.here(0, 0, 0, 0, 1): t.crate(s, k, k, k, tint, content)


def boxes(s, spots, k=1.2, tint=PALE):
    for i, (x, y, z, turn, size) in enumerate(spots):
        with s.here(x, y, z, turn): t.crate(s, k * size, k * size, k * size, shade_of(tint, .85 + .1 * (i % 4)), None)


TOWER = [(0, 0, 0, 3, 1), (.05, 0, 1.2, -8, .95), (-.04, .03, 2.34, 12, .92), (0, 0, 3.44, -4, .86)]
DOUBLE = [(-.72, 0, 0, 4, 1), (.72, 0, 0, -5, 1), (-.70, 0, 1.2, -6, .95), (.66, .04, 1.2, 10, .9), (-.62, 0, 2.34, 9, .92), (-.6, 0, 3.44, 0, .86)]


def bin_(s, content="apples"):
    """A box on short legs, full to the brim."""
    s.use("fixed", WOOD)
    for x in (-.72, .72):
        for y in (-1.1, 1.1):
            s.bar(vec(x, y, 0), vec(x, y, 1.25), .16, .16, "wood", up=Y)
    with s.here(0, 0, .35): t.crate(s, 1.6, 2.4, .95, PALE, content)


def bins(s, n):
    for i, kind in enumerate(("apples", "grain", "olives", "fruit", "figs", "oranges")[:n]):
        with s.here((i % 3 - 1) * 2.6, (i // 3 - .5) * 3.3, 0, s.chance(-6, 6)): bin_(s, kind)


def jug(s, form, size, tint, painted=None):
    with s.here(0, 0, 0): t.vase(s, form, size, tint, painted)


def jugs(s, count, wide, deep, k=1.35, tints=CLAYS["hele"]):
    for i in range(count):
        a, d = i * 2.4, math.sqrt((i + .3) / count)
        with s.here(math.cos(a) * d * wide, math.sin(a) * d * deep, 0, s.chance(0, 360)): t.vase(s, ("amphora", "jar", "pithos", "amphora", "krater")[i % 5], k * s.chance(.85, 1.1), tints[i % len(tints)])


def basket(s, k=1.5, content="fruit", lying=False, tint=(.70, .52, .30)):
    with s.here(0, 0, 0, 0, k): t.basket(s, content=content, tint=tint)


def tall_basket(s, tint=(.66, .48, .28)):
    n = s.segments(14, 9, 6)
    s.use("fixed", tint), s.lathe(vec(0, 0, 0), [(.36, 0), (.52, .5), (.55, 1.1), (.40, 1.7), (.44, 1.86), (.36, 1.84)], "wicker", n)
    s.use("fixed", shade_of(tint, .85)), s.lathe(vec(0, 0, 1.84), [(.50, 0), (.42, .16), (.10, .27), (.02, .28)], "wicker", n)


SETS = lambda clay: [(jug, "amphora", 1.25, clay[0]), (jug, "krater", 1.45, clay[1]), (jug, "pithos", 1.1, clay[2]), (jug, "amphora", 1.3, clay[2]), (jug, "bottle", 1.6, clay[0]), (jug, "urn", 1.15, clay[1])]
for civ, key in (("vase_iberians_a", "iber"), ("vase_rome_a", "rome")):
    prop(P + civ, *SETS(CLAYS[key]))
prop(P + "vase_hele_a", (jug, "jar", 1.35, CLAYS["hele"][0]), (jug, "bowl", 1.6, CLAYS["hele"][1]), (jug, "krater", 1.35, CLAYS["hele"][1]), (jug, "pithos", 1.25, CLAYS["hele"][0]), (jugs, 4, .9, .9, 1.1))
prop(P + "vase", (jug, "bowl", 1.5, CLAYS["hele"][0]))
prop(P + "amphorae", (jugs, 13, 2.4, 2.4, 1.35))
for civ in ("celt", "iber", "rome", "hele"):
    prop(P + f"basket_{civ}_a", (basket, 1.4, "fruit"), (basket, 1.75, "apples"), (basket, 1.4, "grain"), (basket, 1.2, "olives"), (tall_basket,))
prop(P + "barrel_a", (barrel,), (barrel, 1.6, OAK, "water"))
prop(P + "barrels_buried", (sunk,))
prop(P + "barrels_floating", (sunk, True))
prop(P + "crate_a", (crate,), (crate, 1.2, "apples"))
prop(P + "box", (crate,))
prop(P + "box_pile", (boxes, DOUBLE), (boxes, TOWER))
prop(P + "crate_pile", (boxes, DOUBLE), (boxes, TOWER))
prop(P + "produce_bin_a", *[(bin_, k) for k in ("apples", "grain", "olives", "fruit")])
prop(P + "produce_bins", (bins, 6), (bins, 5))


# Hay, wood, stone ---------------------------------------------------------------------------------------------------------------------------

def hay(s, w, d, h, fork=True):
    k = max(w, d) / 2
    t.haystack(s, k, h) if h > 3.4 else t.hay(s, w, d, h, STRAW, 60)
    if fork:
        a = vec(w * .36, -d * .30, .1)
        b = vec(w * .16, -d * .16, 3.6)
        s.use("fixed", PALE), s.pole(a, b, .055, .05, "wood", 5)
        if s.detail < 2:
            for q in (-.14, 0, .14):
                s.use("fixed", IRON), s.pole(b + X * q, b + X * q + Z * .55, .03, .012, "iron", 4)
            s.bar(b - X * .16, b + X * .16, .06, .06, "iron")


def pile(s, kind, w, d, h, wild=.04, holes=.12):
    """Cut stones or bricks, stacked in courses."""
    strip, tint = STONES[kind] if kind in STONES else ("brick", (.76, .44, .32))
    a, b, c = (1.0, .5, .42) if kind != "brick" else (.62, .32, .20)
    a, b, c = a * 1.15, b * 1.15, c * 1.15
    if s.detail == 2:
        s.use("fixed", tint), s.block(-w / 2, w / 2, -d / 2, d / 2, 0, h, strip)
        return
    for k in range(max(1, round(h / c))):
        shrink = 1 - .13 * k * c / max(h, .1)
        turned_ = k % 2
        u, v = (a, b) if not turned_ else (b, a)
        for i in range(max(1, round(w * shrink / u))):
            for j in range(max(1, round(d * shrink / v))):
                nx, ny = max(1, round(w * shrink / u)), max(1, round(d * shrink / v))
                inside = 0 < i < nx - 1 and 0 < j < ny - 1
                if inside or k > 0 and s.chance() < holes * k:
                    continue
                x, y = (i - (nx - 1) / 2) * u, (j - (ny - 1) / 2) * v
                with s.here(x + s.chance(-wild, wild), y + s.chance(-wild, wild), k * c, s.chance(-60, 60) * wild):
                    s.use("fixed", shade_of(tint, s.chance(.86, 1.10))), s.block(-u / 2 + .02, u / 2 - .02, -v / 2 + .02, v / 2 - .02, 0, c - .015, strip, bevel=.02 if s.detail == 0 else 0)


def one_block(s, kind, w=.8, d=.5, h=.5):
    strip, tint = STONES.get(kind, ("brick", (.76, .44, .32)))
    s.use("fixed", tint), s.block(-w / 2, w / 2, -d / 2, d / 2, -.03, h, strip, bevel=.035)


def loose(s, kind, count, r, k=.6):
    """Rough stones on a heap."""
    strip, tint = STONES[kind]
    for i in range(count):
        a, d = i * 2.4, math.sqrt((i + .2) / count)
        z = max(0, (1 - d) * 1.05)
        size = k * s.chance(.7, 1.15)
        with s.here(math.cos(a) * d * r, math.sin(a) * d * r, z, s.chance(0, 360)):
            s.use("fixed", shade_of(tint, s.chance(.85, 1.12))), s.ball(vec(0, 0, size * .55), size, "rock", .22, s.segments(8, 6, 4), .72)


def stack(s, count, length, r, turn=0, x=0.0, y=0.0):
    with s.here(x, y, 0, turn): t.logs(s, count, length, r)


def planks(s, n, w, length, spread=1.0, layers=1):
    for i in range(n):
        a = s.chance(-.5, .5) * spread
        z = .06 + .11 * (i % layers) if layers > 1 else .05 + .025 * (i % 3)
        with s.here((i - (n - 1) / 2) * w * .9 * spread, s.chance(-.3, .3) * spread, z, math.degrees(a)):
            s.use("fixed", shade_of(PALE, s.chance(.75, 1.05))), s.block(-w / 2, w / 2, -length / 2, length / 2, -.05, .05, "planks")


def stick(s, length=2.7, r=.12):
    pts = [vec(s.chance(-.12, .12), length * (i / 5 - .5), .12 + s.chance(0, .12)) for i in range(6)]
    s.use("fixed", OAK), s.sweep(pts, [r, r * .95, r * .85, r * .7, r * .5, r * .2], "bark", s.segments(6, 5, 4))
    if s.detail < 2:
        s.sweep([pts[2], pts[2] + vec(.35, .35, .2), pts[2] + vec(.5, .75, .3)], [r * .5, r * .3, r * .1], "bark", 5)


def log(s):
    """A trunk that has been in the water for long."""
    pts = [vec(.3 * math.sin(i * .9), -4 + i * 1.33, .55 + .1 * math.sin(i * 1.7)) for i in range(7)]
    s.use("fixed", (.46, .38, .30)), s.sweep(pts, [.62, .60, .56, .55, .50, .44, .36], "bark", s.segments(12, 8, 5))
    for i, (k, x, z) in enumerate(((1, 1.4, .8), (3, -1.5, .9), (4, 1.0, 1.0), (5, -.9, .6))):
        s.sweep([pts[k], pts[k] + vec(x * .5, .3, z * .4), pts[k] + vec(x, .9, z * .6)], [.22, .15, .05], "bark", s.segments(7, 5, 3))
    if s.detail < 2:
        s.use("fixed", (.40, .48, .24))
        for i in range(5): s.ball(pts[i + 1] + vec(0, 0, .42), .34, "moss", .3, 6, .35)


prop(P + "hay_a", (hay, 5.4, 5.2, 2.4), (hay, 5.0, 5.4, 2.6))
prop(P + "hay_large", (hay, 5.0, 4.8, 1.9))
prop(P + "hay_small", (hay, 3.5, 3.4, 1.3, False))
S_ = "props/structures/"
prop(S_ + "gauls/stable_hay_stack", (hay, 5.0, 5.0, 4.9))
prop(S_ + "celts/special_hay", (hay, 9.0, 8.4, 2.5))
prop(S_ + "celts/rotary_mill_hay_big", (hay, 5.5, 5.5, 2.5))
prop(S_ + "celts/rotary_mill_hay_small", (hay, 4.4, 4.3, 1.9))
prop(S_ + "iberians/farmstead_hay", (hay, 5.2, 9.6, 2.5))
prop(S_ + "hellenes/farmstead_hay", (hay, 7.4, 5.4, 1.5))
prop(S_ + "hellenes/corral_hay", (hay, 2.5, 2.5, 1.4, False))
for kind in ("granite", "limestone", "sandstone", "redstone"):
    a, b = (pile, kind, .9, 2.1, 1.1), (pile, kind, 2.4, .8, 1.1)
    if kind != "granite":
        prop(P + f"blocks_{kind}_pile", a, b)
    if kind != "redstone":
        prop(P + f"blocks_{kind}_pile_a", a), prop(P + f"blocks_{kind}_pile_b", b), prop(P + f"block_{kind}", (one_block, kind))
prop(P + "brick", (one_block, "brick", 1.3, .7, .8))
for i, (w, d, h) in {1: (3.4, 3.6, 1.6), 2: (6.0, 1.0, 1.5), 3: (1.4, 6.7, 3.5), 9: (1.2, 6.7, 1.5)}.items():
    prop(P + f"brick_pile_0{i}", (pile, "brick", w, d, h))
prop(P + "brick_pile_06", (pile, "granite", 4.0, 4.0, 3.9))
for name, kind in (("stone_pile", "granite"), ("stone_pile_red", "red"), ("stone_pile_sandstone", "sandstone")):
    prop(P + name, (loose, kind, 34, 2.2))
prop(P + "wood_pile", (stack, 14, 6.6, .32), (stack, 11, 7.0, .36))
prop(P + "wood_pile_1_a", (stack, 9, 6.0, .22, 90))
prop(P + "wood_pile_1_b", (stack, 9, 4.9, .25, 90))
prop(P + "woodcord", (lambda s: t.firewood(s, 3.7, 7, length=2.0),))
prop(P + "wood_small_1_a", (stack, 1, 2.0, .15, 90))
prop(P + "wood_stick", (stick,))
prop(P + "wood_sm_pile_a", (stack, 6, 2.3, .13))
prop(P + "wood_sm_pile_b", (stack, 6, 1.8, .15))
prop(P + "plank_pile_big_01", (planks, 5, .9, 5.0, .9))
prop(P + "plank_pile_big_02", (planks, 9, .9, 5.0, .7, 3))
prop(P + "plank_big_01", (planks, 1, 1.05, 4.0, 0))
prop("props/flora/water_log", (log,))
prop(S_ + "romans/farmstead_wood", (stack, 12, 4.4, .30))
prop(S_ + "iberians/corral_planks", (planks, 12, .8, 6.6, .4, 4))


# Wells, tables, carts, fires -------------------------------------------------------------------------------------------------------------------

def well(s, kind=0):
    roof = (None, "thatch", "tiles", "planks")[kind]
    strips, tints = ("rubble", "drywall", "ashlar", "cobble")[kind], ((.76, .70, .60), (.70, .62, .50), (.82, .76, .64), (.62, .60, .56))[kind]
    with s.here(0, 0, 0, 0, 1.5): t.well(s, 1.05, .85, tints, roof, strips, roof_tint={"thatch": (.80, .66, .42), "planks": (.52, .38, .25)}.get(roof, t.TERRA))
    with s.here(1.7, -1.0, 0, 20, 1.3): t.barrel(s, .30, .55, WOOD, "water")


def disc_water(s, r=1.5, z=.02):
    s.use("fixed", (.20, .36, .40)), s.cap([vec(math.cos(a) * r, math.sin(a) * r, z) for a in np.linspace(0, 2 * math.pi, s.segments(20, 12, 6), endpoint=False)], "water", None, True)


def pit(s, r=1.7, lit=True, kettle=False, seats=True):
    with s.here(0, 0, 0, 0, 1.6): t.campfire(s, r / 1.9, lit, kettle)
    if seats and s.detail < 2:
        for a in (.4, 2.5, 4.4):
            with s.here(math.cos(a) * r * 1.35, math.sin(a) * r * 1.35, 0, math.degrees(a) + 90): s.use("fixed", OAK), s.pole(vec(-.8, 0, .28), vec(.8, 0, .28), .30, .28, "bark", 8, (True, True))


def table(s, w, d, h=1.7, set_=("fruit",), benches=False, stone=False):
    with s.here(0, 0, 0): t.table(s, w, d, h, WOOD, set_)
    if benches:
        for q in (-1, 1):
            with s.here(0, q * (d / 2 + .75), 0): t.bench(s, w * .9)


def bench(s, w=3.6):
    with s.here(0, 0, 0, 90, 1.5): t.bench(s, w / 1.5)


def weapons_table(s):
    table(s, 4.4, 1.9, 1.9, ())
    for i, (x, kind) in enumerate(((-1.4, 46), (0, 31), (1.4, 39))):
        with s.here(x, .1, 2.0): s.use("fixed", IRON), s.bar(vec(-.1, -.7, .05), vec(.1, .5, .05), .12, .03, "iron"), s.use("fixed", BRONZE), s.bar(vec(-.22, .5, .05), vec(.30, .52, .05), .09, .06, "bronze"), s.use("fixed", DARK), s.pole(vec(.1, .5, .05), vec(.15, .85, .05), .05, .05, "leather", 5)
    for q in (-1, 1):
        with s.here(q * 1.1, 1.35, 2.1, 0, 1.5): t.shield(s, "round", 46 if q < 0 else 45)
    s.use("fixed", WOOD), s.bar(vec(-2.2, 1.45, 3.1), vec(2.2, 1.45, 3.1), .12, .12), [s.bar(vec(q * 2.1, 1.45, 0), vec(q * 2.1, 1.45, 3.2), .14, .14, "wood", up=Y) for q in (-1, 1)]


def rugs(s):
    """A stand with carpets that hang over a pole."""
    for q in (-1, 1): s.use("fixed", WOOD), s.pole(vec(q * 2.0, 0, 0), vec(q * 2.0, 0, 3.0), .10, .08, "wood"), s.bar(vec(q * 2.0, -1.0, .05), vec(q * 2.0, 1.0, .05), .16, .12)
    s.pole(vec(-2.15, 0, 2.9), vec(2.15, 0, 2.9), .07, .07, "wood")
    for i, (x, tint) in enumerate(((-1.3, (.66, .20, .14)), (0, (.24, .34, .52)), (1.3, (.76, .54, .24)))):
        s.use("fixed", tint)
        for q in (-1, 1):
            a, b = vec(x - .55 * q, -.10 * q, 2.96), vec(x + .55 * q, -.10 * q, 2.96)
            s.quad(a + vec(0, -.12 * q, -2.3), b + vec(0, -.12 * q, -2.3), b, a, "carpet", 1, 2)


def cart(s, load="hay", broken=False, tint=WOOD, k=1.45, w=1.5, length=2.5):
    first = len(s.points)
    with s.here(0, 0, 0, 90, k): t.cart(s, tint, not broken, load, w, length, .72)
    if broken:
        for i in range(first, len(s.points)):
            p = s.points[i]
            s.points[i] = vec(p[0], p[1] * .97 + p[2] * .22, p[2] * .97 - p[1] * .22 - .35)
        with s.here(1.6, -1.9, .12, 30, 1.45): lying_wheel(s)
        s.use("fixed", PALE), s.bar(vec(-1.6, -1.9, .06), vec(-.2, -1.5, .10), .24, .07, "wood")


def lying_wheel(s, r=.72):
    first = len(s.points)
    t.wheel(s, r)
    p = np.array(s.points[first:])
    axis = int(np.argmin(p.max(0) - p.min(0)))
    order = [a for a in range(3) if a != axis] + [axis]
    for i in range(first, len(s.points)):
        q = s.points[i]
        s.points[i] = vec(q[order[0]], q[order[1]] - (p[:, order[1]].min() + p[:, order[1]].max()) / 2, q[order[2]]) if axis != 2 else q


def chariot(s):
    """A light Celtic chariot without its ponies."""
    s.use("fixed", OAK)
    for q in (-1, 1):
        with s.here(q * 1.55, 1.6, 0, 0, 1.55): t.wheel(s, .82, 12)
        s.use("fixed", WOOD), s.sweep([vec(q * 1.15, .3, 1.35), vec(q * 1.2, .5, 2.5), vec(q * 1.2, 1.6, 2.9), vec(q * 1.15, 2.8, 2.4), vec(q * 1.1, 3.0, 1.35)], [.07] * 5, "wood", 6), s.quad(vec(q * 1.17, .4, 1.4), vec(q * 1.17, 2.9, 1.4), vec(q * 1.2, 2.7, 2.4), vec(q * 1.2, .6, 2.45), "wicker"), s.quad(vec(q * 1.15, 2.9, 1.4), vec(q * 1.15, .4, 1.4), vec(q * 1.18, .6, 2.45), vec(q * 1.18, 2.7, 2.4), "wicker")
    s.use("fixed", WOOD), s.pole(vec(-1.6, 1.6, 1.27), vec(1.6, 1.6, 1.27), .10, .10, "wood"), s.block(-1.15, 1.15, .3, 3.0, 1.3, 1.42, "planks", "TBNESW")
    s.pole(vec(0, 2.6, 1.3), vec(0, -4.2, .35), .10, .08, "wood"), s.pole(vec(-1.1, -3.9, .55), vec(1.1, -3.9, .55), .07, .07, "wood")
    with s.here(0, .30, 1.5, 0, 1.3): t.shield(s, "oval", 18)


def trough(s, w=3.1, d=.9, h=1.3):
    with s.here(0, 0, 0): t.trough(s, w, d, h, WOOD, "water", "planks")


def sack(s, tint=(.80, .71, .53)):
    with s.here(0, 0, 0, 0, 1.7): t.sack(s, tint=tint, lying=True)


def goods(s):
    """All sorts of things on a heap under a net."""
    for i, (x, y, f) in enumerate(((-1.6, .8, lambda: t.barrel(s)), (.2, 1.4, lambda: t.crate(s)), (1.4, .4, lambda: t.sacks(s, 4)), (-.3, -.5, lambda: t.bale(s, tint=(.60, .24, .18))), (-1.6, -1.1, lambda: t.basket(s, content="apples")), (1.2, -1.2, lambda: t.vases(s, 3, 1.2, .6)))):
        with s.here(x, y, 0, i * 40, 1.5): f()


def anvil(s):
    with s.here(0, 0, 0, 90, 1.35): t.anvil(s)


def dummy(s, k=1.7):
    with s.here(0, 0, 0, 0, k): t.dummy(s)


def bone_man(s, sitting=False):
    """What is left of somebody."""
    bone = (.86, .82, .70)
    s.use("fixed", bone)
    k = s.segments(6, 4, 3)
    def limb(a, b, r=.055):
        s.pole(vec(*a), vec(*b), r, r, "stone", k)
        if s.detail == 0: s.ball(vec(*a), r * 1.6, "stone", 0, 6), s.ball(vec(*b), r * 1.6, "stone", 0, 6)
    if sitting:
        spine, head = [(0, .55, .25), (0, .72, .8), (0, .62, 1.35)], (0, .45, 1.75)
        legs, arms = (((-.18, .5, .25), (-.32, -.45, .75), (-.36, -1.1, .08)), ((.18, .5, .25), (.45, -.45, .12), (.62, -1.35, .08))), (((-.36, .62, 1.25), (-.62, .35, .6), (-.4, -.1, .15)), ((.36, .62, 1.25), (.66, .5, .55), (.7, .1, .08)))
    else:
        spine, head = [(0, -.1, .14), (.04, .45, .18), (.02, 1.0, .20)], (.10, 1.55, .26)
        legs, arms = (((-.18, -.15, .12), (-.42, -1.05, .12), (-.30, -1.95, .08)), ((.18, -.15, .12), (.50, -1.0, .30), (.36, -1.9, .08))), (((-.36, .95, .16), (-.80, .45, .10), (-1.0, -.15, .08)), ((.36, .95, .16), (.88, 1.15, .10), (1.05, 1.75, .08)))
    s.sweep([vec(*p) for p in spine], [.075, .07, .06], "stone", k), s.ball(vec(*head), .25, "stone", .05, s.segments(10, 7, 5), 1.1)
    if s.detail == 0:
        s.use("fixed", (.12, .10, .08))
        f = vec(*head) + (vec(0, -.20, .02) if sitting else vec(0, .02, .20))
        for q in (-1, 1): s.ball(f + vec(q * .09, 0, .03), .06, "dark", 0, 6)
        s.use("fixed", bone)
    for a, b, c in legs + arms: limb(a, b), limb(b, c, .045)
    if s.detail < 2:
        lo, hi = vec(*spine[1]), vec(*spine[2])
        for i in range(5):
            p = lo + (hi - lo) * (i / 4)
            w = .30 - .03 * abs(i - 2)
            f = vec(0, -.30, 0) if sitting else vec(0, 0, .26)
            for q in (-1, 1): s.sweep([p, p + vec(q * w, 0, 0) + f * .3, p + vec(q * w * .7, 0, 0) + f, p + vec(q * .04, 0, 0) + f * 1.05], [.03] * 4, "stone", 4)
    s.use("fixed", (.44, .42, .40)), s.bar(vec(.9, -.6, .06), vec(1.15, .8, .06), .13, .03, "iron")
    with s.here(-1.0, .5, .15, 20, 1.2): t.shield(s, "round", 49, main=(.46, .34, .24), second=(.5, .46, .40))


prop(P + "well_1_a", (well, 1)), prop(P + "well_1_b", (well, 2)), prop(P + "well_1_c", (well, 3)), prop(P + "well_1_d", (well, 0))
prop(P + "well_water", (disc_water, 1.55))
prop(S_ + "romans/blacksmith_bucket_water", (disc_water, 1.0)), prop(S_ + "hellenes/corral_water", (disc_water, 1.0))
prop(P + "campfire", (pit,)), prop(P + "campfire_prop", (pit, 1.7, False)), prop(S_ + "ptolemies/settlement_campfire", (pit, 1.8, True, True))
prop(P + "bench_1", (bench,))
prop(P + "table_rectangle", (lambda s: turned(s, 90, table, 4.6, 1.5, 1.7, ("fruit", "amphora"), True),)), prop(P + "table_square", (table, 1.9, 1.9, 1.7, ("fruit",), True))
prop(P + "table1_long", (table, 5.6, 1.4, 1.65, ("fruit", "amphora"), True)), prop(P + "table1_short", (table, 2.7, 1.9, 1.3, ()))
prop(P + "tables_weapons_iber", (weapons_table,)), prop(P + "rug_stand_iber", (rugs,))
prop(P + "hay_cart", (cart, "hay"), (cart, "hay", False, OAK, 1.9)), prop(P + "handcart_1", (cart, "sacks")), prop(P + "handcart_1_broken", (cart, None, True))
prop(P + "unyoked_chariot_celt", (chariot,)), prop(P + "wheel_laying", (lambda s: scaled(s, 1.1, lying_wheel),))
prop(P + "waterbin_a", (trough,)), prop(P + "sack_1", (sack,)), prop(P + "sack_1_rough", (sack, (.62, .50, .36))), prop(P + "object_pile", (goods,))
prop(P + "anvil", (anvil,)), prop(P + "dummy_a", (dummy, 2.5)), prop(P + "skeleton", (bone_man,), (bone_man, True)), prop(P + "skeleton_propped", (bone_man, True))


# Treasures ----------------------------------------------------------------------------------------------------------------------------------

def coins(s, r, high, tint=GOLD):
    """A heap of gold."""
    n = s.segments(18, 10, 6)
    s.use("fixed", tint), s.lathe(vec(0, 0, 0), [(r, 0), (r * .82, high * .28), (r * .5, high * .68), (r * .18, high * .96), (.02, high)], "bronze", n, shape=lambda i, a: 1 + .12 * math.sin(a * 3 + i) + .06 * math.sin(a * 7))
    for i in range((46, 14, 0)[s.detail]):
        a, d = i * 2.4, math.sqrt(s.chance(.02, 1.25))
        z = high * max(0, 1 - d) ** 1.1 + .03
        k = s.chance(.09, .14)
        p = vec(math.cos(a) * d * r, math.sin(a) * d * r, z)
        s.use("fixed", shade_of(tint, s.chance(.85, 1.15))), s.pole(p, p + vec(s.chance(-.03, .03), s.chance(-.03, .03), .05), k, k, "bronze", 7, (False, True))


def chest(s, w=1.9, d=1.2, h=1.0, full=True):
    s.use("fixed", WOOD), s.block(-w / 2, w / 2, -d / 2, d / 2, 0, h, "planks", "NESWB")
    s.block(-w / 2 + .1, w / 2 - .1, -d / 2 + .1, d / 2 - .1, .1, h - .12, "dark", "T")
    s.use("fixed", BRONZE)
    for x in (-w * .38, 0, w * .38): s.block(x - .08, x + .08, -d / 2 - .03, d / 2 + .03, -.01, h + .01, "bronze", "NESW")
    n = s.segments(10, 6, 4)
    s.use("fixed", WOOD)                             # the lid, thrown back
    pts = [vec(0, d / 2 + .05 + .30 * (1 - math.cos(a)) , h + d * .5 - d * .5 * math.cos(a)) for a in np.linspace(0, math.pi, n)]
    for a, b in zip(pts, pts[1:]):
        s.quad(a + X * w / 2, a - X * w / 2, b - X * w / 2, b + X * w / 2, "planks"), s.quad(a - X * w / 2 + Y * .08, a + X * w / 2 + Y * .08, b + X * w / 2 + Y * .08, b - X * w / 2 + Y * .08, "planks")
    if full:
        with s.here(0, 0, h - .25): coins(s, min(w, d) * .55, .55)


def riches(s, big):
    """Persian gold: chests, vessels, a rug, a golden beast."""
    k = 1.0 if big else .72
    with s.here(0, 0, .02, 0, 1): s.use("fixed", (.62, .18, .14)), s.quad(vec(-3.4 * k, -3.6 * k, .04), vec(3.4 * k, -3.6 * k, .04), vec(3.4 * k, 3.6 * k, .04), vec(-3.4 * k, 3.6 * k, .04), "carpet", 2, 2)
    with s.here(-1.5 * k, 1.2 * k, .05, 12): chest(s)
    with s.here(.6 * k, -.9 * k, .05): coins(s, 1.7 * k, 1.1 * k)
    for i, (x, y, form) in enumerate(((2.3, .6, "krater"), (2.4, -1.6, "amphora"), (-2.4, -1.2, "jar"), (-1.2, -2.6, "bottle"))):
        with s.here(x * k, y * k, .05, i * 60): t.vase(s, form, 1.15, GOLD if i % 2 == 0 else (.86, .86, .88), "bronze")
    if big:
        with s.here(1.4, 2.0, .05, 20): t.pedestal(s, 1.2, 2.4, 1.6, (.30, .28, .30), "marble")
        with s.here(1.4, 2.0, 1.65, 20): t.animal(s, "lion", .62, GOLD, "bronze")
        with s.here(-2.6, 2.6, .05): t.tripod(s, 1.5)
    if s.detail < 2:
        with s.here(-.2 * k, -2.5 * k, .10, 30, 1.3): t.shield(s, "round", 29, main=(.86, .64, .28), second=GOLD)


def feast(s, big):
    k = 1.0 if big else .55
    s.use("fixed", (.24, .32, .50)), s.quad(vec(-5.4 * k, -4.4 * k, .05), vec(5.4 * k, -4.4 * k, .05), vec(5.4 * k, 4.4 * k, .05), vec(-5.4 * k, 4.4 * k, .05), "carpet", 3 if big else 1, 2 if big else 1)
    kinds = ("fruit", "apples", "grain", "olives", "figs", "oranges")
    for i in range(12 if big else 6):
        a, d = i * 2.4, math.sqrt((i + .5) / (12 if big else 6))
        with s.here(math.cos(a) * d * 4.5 * k, math.sin(a) * d * 3.6 * k, .05, i * 50, 1.6 if i % 3 else 1.45):
            (t.basket(s, content=kinds[i % 6]) if i % 3 else t.vase(s, ("amphora", "pithos", "jar")[i // 3 % 3], 1.0, CLAYS["iber"][i % 3])) if i % 5 else t.sacks(s, 3)


def arms(s, kind):
    if kind == 0:
        with s.here(0, 0, 0, 0, 1.3): t.spear_rack(s, 2.4, 8, 0)
    elif kind == 1:
        with s.here(0, 0, 0, 0, 1.65): t.armour_stand(s, GOLD)
    elif kind == 2:
        for i, x in enumerate((-.4, .1, .5)): t.spear(s, vec(x, -.3 + .2 * i, 0), vec(x * .3, .3, 4.5 - .3 * i), head=GOLD, r=.045)
        with s.here(0, -.45, 1.0, 0, 1.3): t.shield(s, "round", 8, second=GOLD)
    elif kind == 3:
        for i, (x, y) in enumerate(((-.5, -.3), (.6, .3), (-.1, .8))):
            with s.here(x, y, .75 - .1 * i, i * 50 + 10, 1.3): t.shield(s, "round", (6, 12, 5)[i], main="player" if i else (.80, .60, .26))
        s.use("fixed", IRON), s.bar(vec(-1.0, -1.0, .06), vec(.9, -1.1, .06), .14, .04, "iron")
    else:
        with s.here(0, 0, 0): chest(s, 1.9, 1.3, 1.0, False)
        for i in range(5):
            s.use("fixed", (IRON, GOLD)[i % 2]), s.bar(vec(-.6 + .3 * i, .1, .5), vec(-.9 + .45 * i, -.2, 1.9), .12, .04, "iron" if i % 2 == 0 else "bronze")


def fleece(s):
    """The hide of the golden ram on its oak."""
    s.use("fixed", OAK), s.sweep([vec(0, .5, -.4), vec(.1, .5, 2.0), vec(-.1, .45, 4.0), vec(.2, .4, 6.2)], [.55, .45, .38, .22], "bark", s.segments(11, 8, 5))
    s.sweep([vec(-.1, .45, 4.0), vec(-1.1, .1, 4.8), vec(-2.1, .0, 5.0)], [.26, .18, .08], "bark", s.segments(8, 6, 4)), s.sweep([vec(0, .45, 4.2), vec(1.2, .2, 5.0), vec(2.2, .1, 5.1)], [.24, .17, .07], "bark", s.segments(8, 6, 4))
    pts = [(-1.7, 4.9), (-1.0, 4.4), (-.45, 5.1), (.45, 5.1), (1.0, 4.4), (1.7, 4.9), (1.35, 3.5), (1.1, 2.6), (1.5, 1.7), (.75, 1.9), (0, 1.5), (-.75, 1.9), (-1.5, 1.7), (-1.1, 2.6), (-1.35, 3.5)]
    s.use("fixed", (1.0, .78, .28))
    middle = vec(0, -.45, 3.2)
    for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
        s.poly([middle, vec(x1, -.12, z1), vec(x0, -.12, z0)], "fur"), s.poly([vec(0, -.05, 3.2), vec(x0, -.02, z0), vec(x1, -.02, z1)], "fur")
    if s.detail < 2:
        for i in range(60 if s.detail == 0 else 20):
            a, d = i * 2.4, math.sqrt((i + .5) / 60)
            s.ball(vec(math.cos(a) * d * 1.05, -.40 + .28 * d, 3.2 + math.sin(a) * d * 1.45), .20, "bronze", .3, 6, .8)
    with s.here(0, -.28, 5.15, 0, 1):                 # the head with its horns
        s.ball(vec(0, -.1, .1), .34, "bronze", 0, s.segments(10, 7, 5), 1.25)
        for q in (-1, 1): s.sweep([vec(q * .2, 0, .35), vec(q * .6, .1, .5), vec(q * .75, .0, .1), vec(q * .55, -.15, -.15)], [.13, .12, .09, .03], "bronze", s.segments(8, 6, 4))
    with s.here(1.6, -1.2, 0): coins(s, .8, .4)


def pegasus(s):
    white = (.94, .94, .93)
    t.animal(s, "horse", 1.0, white, "marble")
    for q in (-1, 1):
        for i in range(11 if s.detail == 0 else 6 if s.detail == 1 else 3):
            k = i / (10 if s.detail == 0 else 5 if s.detail == 1 else 2)
            root = vec(q * .85, -.7 + .9 * k, 4.2)
            tip = root + vec(q * (3.9 - 1.6 * k), .4 + 2.2 * k, 2.9 - 2.4 * k)
            wide = vec(0, .42 + .12 * k, -.22)
            s.use("fixed", shade_of(white, .93 + .07 * (i % 2))), s.poly([root, root + wide, tip + wide * .55, tip], "linen"), s.poly([tip, tip + wide * .55, root + wide, root], "linen")


prop(P + "treasure_persian_metal_big", (riches, True)), prop(P + "treasure_persian_metal_small", (riches, False))
prop(P + "treasure_persian_food_big", (feast, True)), prop(P + "treasure_persian_food_small", (feast, False))
prop(P + "treasure_weapons", *[(arms, i) for i in range(5)]), prop(P + "sword_rack", (arms, 0))
prop("special/golden_fleece", (fleece,)), prop("special/pegasus", (pegasus,))


# What belongs to buildings of the original and also stands alone ----------------------------------------------------------------------------------

def stall(s, w, d, h, stripes, wares=("fruit", "apples", "grain", "olives")):
    with s.here(0, 0, 0, 0, 1.5): t.stall(s, w / 1.5, d / 1.5, h / 1.5, "player", stripes, wares)


def counter(s, w, d, h=1.8, wares=("fruit", "grain", "amphora")):
    with s.here(0, 0, 0): t.table(s, w, d * .55, h * .8, WOOD, wares)
    for i in range(max(2, int(w / 1.6))):
        with s.here(-w / 2 + .8 + i * 1.5, -d * .38, 0, i * 30, 1.35): t.basket(s, content=("apples", "olives", "grain", "fruit")[i % 4]) if i % 2 else t.vase(s, "pithos", .8, CLAYS["iber"][i % 3])


def market(s, w, d, seed=0):
    for i in range(4):
        x, y = (-1 if i % 2 else 1) * w * .24, (-1 if i < 2 else 1) * d * .27
        with s.here(x, y, 0, (90, -90, 90, -90)[(i + seed) % 4]): counter(s, min(w, d) * .30, 2.6) if (i + seed) % 3 == 0 else stall(s, min(w, d) * .30, 2.8, 3.4, ((.86, .80, .68), (.72, .30, .20), (.30, .44, .56), (.80, .62, .30))[i])
    for i in range(6):
        with s.here(s.chance(-.42, .42) * w, s.chance(-.42, .42) * d, 0, i * 60, 1.5): [t.barrel, t.crate, t.sacks, t.vases, t.bale, t.basket][i](s)


def pelts(s):
    """Skins on frames and over poles."""
    for i, (x, y, a) in enumerate(((-2.4, -3.5, 10), (2.0, -2.8, -20), (-1.6, 1.0, 5), (2.4, 2.4, -8), (-.4, 4.6, 14))):
        with s.here(x, y, 0, a):
            s.use("fixed", OAK)
            for q in (-1, 1): s.pole(vec(q * 1.3, 0, -.2), vec(q * 1.2, 0, 4.2), .10, .08, "bark", 6)
            for z in (.7, 4.0): s.pole(vec(-1.5, 0, z), vec(1.5, 0, z), .08, .07, "bark", 6)
            s.use("fixed", ((.58, .40, .26), (.76, .66, .52), (.40, .30, .22), (.66, .50, .34), (.50, .46, .42))[i])
            o = [vec(x_, -.08, z_) for x_, z_ in ((-.4, .9), (-.95, 1.0), (-.7, 1.9), (-.75, 2.9), (-1.05, 3.7), (-.3, 3.5), (0, 3.9), (.3, 3.5), (1.05, 3.7), (.75, 2.9), (.7, 1.9), (.95, 1.0), (.4, .9))]
            m = vec(0, -.14, 2.4)
            for a_, b_ in zip(o, o[1:] + o[:1]): s.poly([m, a_, b_], "fur"), s.poly([m + Y * .1, b_, a_], "leather")


def scaffold(s, w, d, h, floors=4, sides="S", ladder=True):
    """Poles tied together, boards on every storey."""
    nx, ny = max(1, round(w / 3.6)), max(1, round(d / 3.4))
    tie = (.80, .68, .46)
    xs, ys = np.linspace(-w / 2, w / 2, nx + 1), np.linspace(-d / 2, d / 2, ny + 1)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            top = h * s.chance(.90, 1.0)
            s.use("fixed", shade_of(OAK, s.chance(.85, 1.15))), s.pole(vec(x, y, -.4), vec(x + s.chance(-.12, .12), y + s.chance(-.12, .12), top), .17, .12, "bark", s.segments(7, 5, 3))
    for f in range(floors):
        z = (f + 1) * h / (floors + .55)
        for y in ys:
            s.use("fixed", shade_of(OAK, s.chance(.85, 1.1))), s.pole(vec(-w / 2 - .5, y - .16, z), vec(w / 2 + .5, y - .16, z + s.chance(-.1, .1)), .11, .10, "bark", s.segments(6, 4, 3))
        if s.detail < 2:
            for x in xs: s.pole(vec(x + .16, -d / 2 - .5, z + .12), vec(x + .16, d / 2 + .5, z + .12), .10, .09, "bark", s.segments(6, 4, 3))
        n = max(2, round(d / .62))
        for k in range(n):
            if s.detail < 2 and s.chance() < .88:
                y = -d / 2 + (k + .5) * d / n
                s.use("fixed", shade_of(PALE, s.chance(.78, 1.06))), s.block(-w / 2 - s.chance(.1, .6), w / 2 + s.chance(.1, .6), y - .29, y + .29, z + .22, z + .32, "planks", "TBNESW")
        if s.detail == 2: s.use("fixed", PALE), s.block(-w / 2, w / 2, -d / 2, d / 2, z + .2, z + .3, "planks", "TBNESW")
        if ladder and s.detail < 2:
            with s.here(-w / 2 + 1.2 + (f % 2) * (w - 2.6), -d / 2 + .3, f * h / (floors + .55) + (.3 if f else 0), 0, 1): t.ladder(s, h / (floors + .55) + .8, .9, .9)
    if s.detail < 2:                                 # braces
        for f in range(floors):
            z0, z1 = f * h / (floors + .55) + .3, (f + 1) * h / (floors + .55)
            q = 1 if f % 2 else -1
            s.use("fixed", OAK), s.pole(vec(-w / 2 * q, d / 2 + .16, z0), vec(w / 2 * q, d / 2 + .16, z1), .09, .08, "bark", 5)


def ring_scaffold(s, w, d, h, deep=3.0, floors=4):
    for a, long, off in ((0, w, d / 2), (180, w, d / 2), (90, d, w / 2), (270, d, w / 2)):
        with s.here(0, 0, 0, a), s.here(0, -off + deep / 2): scaffold(s, long - (deep if a in (90, 270) else 0), deep, h, floors)


def panel(s, kind):
    """Fences of the builders."""
    t.fence(s, (0, -.9), (0, .9), 1.35, PALE, 2 + (kind == 2), 1.8, wicker=kind == 1)
    if kind == 0: s.use("fixed", PALE), s.pole(vec(0, -.85, .2), vec(0, .85, 1.15), .05, .05, "wood", 5)


STALLS = {"01": (stall, 8.0, 5.0, 7.6, LINEN), "02": (counter, 6.4, 3.2), "03": (counter, 6.4, 9.0), "04": (counter, 3.0, 3.0), "05": (stall, 4.6, 6.0, 7.8, (.72, .30, .20)), "06": (counter, 3.8, 6.2)}
for k, v in STALLS.items():
    prop(S_ + "carthaginians/kart_tc_stall_" + k, v, free=False)
for k, v in (("a_stall1", (counter, 9.0, 4.2)), ("a_stall2", (counter, 5.2, 8.4)), ("a_stall3", (stall, 5.6, 7.6, 4.2, LINEN)), ("a_stall6", (stall, 5.2, 8.4, 5.4, (.30, .44, .56))), ("b_stall2", (stall, 5.2, 7.6, 4.1, (.80, .62, .30)))):
    prop(S_ + "persians/market_" + k, v, free=False)
prop(S_ + "iberians/market_01", (market, 16, 21), (market, 16, 21, 1), free=False)
prop(S_ + "carthaginians/market_old", (market, 19, 24), (market, 24.8, 15.4, 1), free=False)
prop(S_ + "ptolemies/market_props", (counter, 6.4, 2.6), free=False)
prop(S_ + "britons/workshop_pelts", (pelts,), free=False)
prop(S_ + "britons/workshop_box_pile_01", (boxes, [(0, 0, 0, 0, 1.1), (.05, 0, 1.3, 20, .85)])), prop(S_ + "britons/workshop_box_pile_02", (boxes, [(-.6, -1.2, 0, 5, 1), (.6, -1.1, 0, -8, 1), (0, .3, 0, 12, 1.1), (.1, 1.5, 0, 3, .9), (0, -1.1, 1.2, 25, .9)])), prop(S_ + "britons/workshop_boxes", (boxes, [(-.7, -.9, 0, 5, 1), (.7, -.6, 0, -20, 1.1), (0, .9, 0, 30, 1.2)]))
prop(S_ + "britons/workshop_barrels_01", (barrels, [(-1.9, -.7, 0, 0, False), (-.4, -.9, 0, 0, False), (1.2, -.6, 0, 0, False), (-1.1, .7, 0, 0, False), (.6, .8, 0, 0, False), (2.1, .6, 0, 40, True)])), prop(S_ + "britons/workshop_barrels_02", (barrels, [(-.8, 0, 0, 0, False), (.8, .2, 0, 0, False), (0, -1.3, 0, 30, True)])), prop(S_ + "britons/workshop_empty_barrel", (barrel, 1.7, OAK, "water"))
prop(S_ + "britons/workshop_anvil", (anvil,)), prop(S_ + "britons/workshop_chariot_01", (chariot,)), prop(S_ + "britons/workshop_chariot_prop_wheel", (lambda s: scaled(s, 1.35, t.wheel),))
def wheels(s, n, r=.75):
    for i in range(n):
        with s.here((i - (n - 1) / 2) * 1.2, .3 * (i % 2), .08 + .22 * i * (i < 3), 20 * i, 1.4): lying_wheel(s, r)
prop(S_ + "britons/workshop_chariot_props_02", (wheels, 2)), prop(S_ + "britons/workshop_ram_wheels", (wheels, 3))
prop(S_ + "iberians/blacksmith_barrels", (barrels, [(0, -1.2, 0, 0, False), (.1, .1, 0, 0, False), (-.1, 1.3, 0, 90, True)])), prop(S_ + "romans/blacksmith_barrel", (barrel, 1.35)), prop(S_ + "romans/blacksmith_bucket", (barrel, 2.2, WOOD, "water"))
def tartan(s, first, second):
    """A woven cloth that hangs over a rope between two posts to dry."""
    s.use("fixed", GREY)
    for x in (-1.62, 1.62):
        s.pole(vec(x, 0, -.3), vec(x + s.chance(-.05, .05), 0, 2.72), .065, .05, "wood", s.segments(7, 5, 3))
    s.use("fixed", (.72, .62, .44))
    s.pole(vec(-1.62, 0, 2.6), vec(1.62, 0, 2.6), .018, .018, "rope", 4)
    # Warp and weft: every small square mixes the colour of its column with that of its row.
    sett = [first, first, second, first, LINEN, first, second, second, first, first, second, first]
    n = (12, 9) if s.detail == 0 else (6, 5) if s.detail == 1 else (3, 1)
    def at(i, k, side):
        x, z = -1.5 + 3.0 * i / n[0], 2.6 - 2.3 * k / n[1]
        return vec(x, side * .015 + .07 * math.sin(x * 3.6 + 1) * (k / n[1]), z)
    for i in range(n[0]):
        for k in range(n[1]):
            s.use("fixed", shade_of(blend(sett[i * 12 // n[0]], sett[(k * 12 // n[1] + 1) % 12], .5), .95))
            s.quad(at(i, k + 1, -1), at(i + 1, k + 1, -1), at(i + 1, k, -1), at(i, k, -1), "linen")
            s.quad(at(i + 1, k + 1, 1), at(i, k + 1, 1), at(i, k, 1), at(i + 1, k, 1), "linen")


def tool_barrel(s):
    """An open barrel with tools that stick out."""
    barrel(s, 1.7, OAK, (.16, .12, .09))
    for i in range(6):
        a = i * 1.05 + s.chance(-.2, .2)
        foot, head = vec(.22 * math.cos(a), .22 * math.sin(a), .5), vec(.62 * math.cos(a), .62 * math.sin(a), s.chance(2.4, 3.0))
        s.use("fixed", shade_of(PALE, s.chance(.8, 1.1)))
        s.pole(foot, head, .035, .03, "wood", s.segments(6, 4, 3))
        s.use("fixed", IRON)
        side = vec(-math.sin(a), math.cos(a), 0)
        s.pole(head - side * .20, head + side * .20, .055, .03 if i % 2 else .06, "iron", s.segments(6, 4, 3))


def paddock(s):
    """A fence around a small field with an open gate, as on the plots of Jebel Barkal."""
    left, right, end = -4.3, 3.3, 9.3
    for a, b in (((left, -end), (left, end)), ((left, end), (right, end)), ((right, end), (right, 1.9)), ((right, -1.7), (right, -end)), ((right, -end), (left, -end))):
        t.fence(s, a, b, 2.9, (.55, .44, .31), 3, 3.6)


prop(S_ + "celts/blacksmith_bucket", (barrel, 1.5, WOOD, "water")), prop(S_ + "gauls/storehouse_barrel_b", (tool_barrel,)), prop("props/special/common/plot_fence", (paddock,), free=False)
prop(S_ + "celts/tartan_a", (tartan, (.62, .20, .16), (.30, .42, .26)), (tartan, (.26, .38, .52), (.74, .58, .26)), (tartan, (.34, .46, .26), (.62, .22, .16)), free=False)
prop(S_ + "romans/rome_tent_c_props", (goods,)), prop(S_ + "gauls/farmstead_props", (market, 15, 11)), prop(S_ + "carthaginians/farmstead", (counter, 7.0, 3.0))
prop(S_ + "celts/rotary_mill_vases", (jugs, 5, 1.1, 1.1, 1.3, CLAYS["celt"])), prop(S_ + "ptolemies/fishing_boat_basket", (basket, 1.4, "fish"), (basket, 1.6, "fish"), (basket, 1.3, "fish"))
prop(S_ + "hellenes/merchantship_cargo", (lambda s: turned(s, 90, cargo),))
def cargo(s):
    for i in range(10):
        with s.here(-4.3 + (i % 5) * 2.1, -1.1 + (i // 5) * 2.2, 0, i * 25, 1.55): [t.vases, t.crate, t.sacks, t.bale, t.barrel][i % 5](s)
prop(S_ + "carthaginians/farmstead_cart", (lambda s: turned(s, 90, cart, "hay", False, WOOD, 2.6, 1.6, 3.4),), free=False), prop(S_ + "persians/farmstead_cart_big", (cart, "sacks", False, WOOD, 2.3, 1.7, 3.0), free=False)
prop(S_ + "gauls/stable_ladder", (lambda s: scaled(s, 1.6, t.ladder, 5.2, 2.4, .9),))
def flowers(s, w, d):
    with s.here(0, 0, 0): t.garden(s, w, d, max(2, round(d / 1.4)), blossom=.6)
prop(S_ + "ptolemies/ptol_military_settlement_flowers", (flowers, 22, 6), free=False)
prop(S_ + "construction/scaffold", (scaffold, 9.6, 3.4, 20), (scaffold, 13.2, 3.6, 15, 3), (scaffold, 9.6, 6.6, 23.5, 5), free=False)
prop(S_ + "construction/scaffold_small", (scaffold, 9.4, 3.4, 10, 2), (scaffold, 10.2, 3.4, 10, 2), free=False)
prop(S_ + "construction/scaf_3x3", (lambda s: turned(s, 90, scaffold, 9.4, 3.6, 10, 2),), free=False)
prop(S_ + "construction/scaf_4x4", (ring_scaffold, 18.4, 17.6, 24, 3, 5), free=False), prop(S_ + "construction/scaf_5x5_1", (ring_scaffold, 20, 19.6, 20), free=False), prop(S_ + "construction/scaf_6x3", (ring_scaffold, 26.4, 14.4, 22), free=False), prop(S_ + "construction/scaf_5x7_temple", (ring_scaffold, 26.4, 29.4, 22.6), free=False)
prop(S_ + "gauls/house_c_scaffold", (scaffold, 12, 3.8, 8, 2), free=False)
for i, k in enumerate("abc"):
    prop(S_ + "construction/fence_" + k, (panel, i), free=False)


def banner(s, high=8.6):
    s.use("player"), s.flag(vec(0, 0, 0), high, (3.2, 1.9), 0)


prop("props/special/common/waypoint_flag_factions", (banner,), free=False), prop(S_ + "hellenes/garrisonflag", (banner,), free=False)
prop("props/units/tools/basket_berries", (basket, 1.0, "fruit")), prop("props/units/seed_bag", (sack,)), prop("props/units/weapons/rock", (one_block, "granite", .5, .45, .4)), prop("props/units/shuttle_stone", (one_block, "granite", .6, .4, .4))
