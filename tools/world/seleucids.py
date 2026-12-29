"""What only the Seleucids have: the colony of their veterans, the stable for the elephants from India, the sanctuary of Apollo at Daphne."""
import math

import numpy as np

import grammar as g
import things as t
from grammar import band, colonnade, colours, disc, door, drape, enclosure, floor, gate, greenery, ledge, mass, pediment_roof, portico, window, windows
from greek_big import cypress, monument, olive, temple
from hellenes import SELEUKID, shields_on
from kit import X, Y, Z, blend, shade_of, vec
from works import look, work

LAUREL = [(.24, .40, .18), (.30, .46, .22), (.20, .34, .16), (.36, .50, .26)]
WATER, LIME, GOLD = (.16, .40, .42), (.86, .81, .70), t.GOLD
BLUE = (.16, .34, .56)


def glazed_tower(s, st, x0, x1, y0, y1, h, doors="", bands=(.42, .92)):
    """A brick tower with blue glazed stripes and stepped battlements."""
    sides = {k: [window(st, 0, h * .62, 1.0, 1.6)] for k in "SENW" if k not in doors}
    for k in doors:
        sides[k] = [door(st, 0, 2.0, 3.6), window(st, 0, h * .62, 1.0, 1.6)]
    mass(s, st, x0, x1, y0, y1, h, roof="flat", wall="brick", tint=st.fort_tint, base=(st.base, st.base_tint, 1.9), parapet=1.1, batter=.18, merlon="steps", coping=st.stone, **sides)
    for i, k in enumerate(bands):
        band(s, x0 + .16 * k, x1 - .16 * k, y0 + .16 * k, y1 - .16 * k, h * k - .4, .85, ("beasts_walking", "rosettes")[i % 2], st.frieze_paint, .08)


def colony(s, st):
    """A small fortress of settlers: hall, watchtowers, rooms for the men around the drill ground."""
    floor(s, -15.4, 15.4, -15.4, 15.4, "earth", (.80, .67, .49), .10)
    disc(s, 7.0, "brick", (.82, .66, .52), .20, 0, -3.4)
    disc(s, 4.6, "paving", (.86, .78, .64), .26, 0, -3.4)
    # the hall of the commander with a porch
    top = mass(s, st, -7.4, 7.4, 6.6, 14.6, 7.6, roof="flat", parapet=1.0, merlon="steps", coping=st.stone, S=[door(st, 0, 2.6, 4.4)] + windows(st, 2, 10.6, 2.0) + windows(st, 4, 11, 5.4, .9, 1.2), N=windows(st, 5, 12, 5.0), E=windows(st, 2, 4.4, 5.0), W=windows(st, 2, 4.4, 5.0))
    band(s, -7.4, 7.4, 6.6, 14.6, 6.9, .8, "rosettes", st.frieze_paint, .06)
    portico(s, st, -5.0, 5.0, 3.6, 6.6, 4.6, 5, r=.36, rise=1.2)
    with s.at(3.6, 11.4, 0, top): t.pergola(s, 2.6, 2.6, 1.9, st.wood, False)
    s.use("player"), s.awning(vec(-6.4, 13.6, top + 3.0), X, 5.0, 4.0, .5, posts=True, fringe=.4, ground=top)
    for k in (-1, 1):
        a, b = sorted((k * 15.0, k * 10.0))
        glazed_tower(s, st, a, b, 9.6, 14.8, 11.4)
        shields_on(s, st, [((a + b) / 2, 9.55, 5.9, 0)], 1.25)
        # rooms for the soldiers, one door beside the other
        a, b = sorted((k * 14.6, k * 9.6))
        inner, outer = ("E", "W") if k < 0 else ("W", "E")
        mass(s, st, a, b, -10.4, 9.6, 4.4, roof="gable", axis="y", gables=(True, False), S=[window(st, 0, 2.0)], **{inner: [door(st, c, 1.7, 3.2) for c in (-7.4, -2.6, 2.2, 7.0)] + [window(st, c, 1.9, .8, 1.0) for c in (-5.0, -.2, 4.6)]}, **{outer: windows(st, 5, 16, 2.4, .8, .9)})
        for y in (-7.0, 2.6):                            # chimneys and shields beside the doors
            s.use("fixed", st.base_tint), s.block(k * 12.9 - .4, k * 12.9 + .4, y - .4, y + .4, 4.4, 7.0, "brick", cap_strip="dark")
        shields_on(s, st, [(k * 9.55, y, 2.6, -90 * k) for y in (-5.2, -.4, 4.4)], .7)
        s.use("fixed", st.wood)
        for y in (-8.0, -3.2, 1.6, 6.4):
            s.pole(vec(k * 7.9, y, 0), vec(k * 7.9, y, 3.3), .14, .12, "wood", s.segments(8, 5, 4))
        s.bar(vec(k * 7.9, -8.6, 3.35), vec(k * 7.9, 7.0, 3.35), .24, .26)
        s.use("fixed", (.72, .60, .40))                  # a roof of reed over the walk
        s.roof(*((vec(k * 7.5, -8.8, 3.35), vec(k * 7.5, 7.2, 3.35)) if k > 0 else (vec(k * 7.5, 7.2, 3.35), vec(k * 7.5, -8.8, 3.35)))[:: -1], *((vec(k * 9.6, -8.8, 4.0), vec(k * 9.6, 7.2, 4.0)) if k > 0 else (vec(k * 9.6, 7.2, 4.0), vec(k * 9.6, -8.8, 4.0))), "reed", wood=st.wood)
        a, b = sorted((k * 14.8, k * 3.4))
        enclosure(s, st, [(a, -13.4), (b, -13.4)], 3.2, .8, "brick", st.fort_tint, "stone")
        enclosure(s, st, [(k * 14.4, -10.4), (k * 14.4, -13.4)][::-k], 3.2, .8, "brick", st.fort_tint, "stone")
        glazed_tower(s, st, *sorted((k * 5.6, k * 2.7)), -14.9, -12.0, 7.2, bands=(.90,))
        drape(s, k * 4.15, -15.0, 6.0, w=1.5, h=3.6, emblem=st.emblem)
        s.flag(vec(k * 7.6, -14.6, 0), 9.4, (1.8, 4.2), 0, hang=True, emblem=st.emblem, r=.12)
    s.use("fixed", st.wood), s.bar(vec(-2.8, -13.4, 5.6), vec(2.8, -13.4, 5.6), .5, .5), s.bar(vec(-2.8, -13.0, 5.1), vec(2.8, -13.0, 5.1), .3, .4)
    s.use("player"), s.cloth(vec(-2.4, -13.7, 5.5), X, 4.8, 1.3, 8)
    with s.here(0, -3.4, .26): t.rider(s, 1.35, 2.3, t.BRONZE, "bronze", st.stone)
    if s.detail < 2:
        with s.at(-5.2, -8.4, 90, .1): t.spear_rack(s, 2.6, 8, 3, (35, 3, 35))
        with s.at(5.2, -8.6, -90, .1): t.spear_rack(s, 2.6, 8, 3, (35, 3, 35))
        with s.at(-5.0, 1.0, 40, .1): t.dummy(s)
        with s.at(-3.4, 1.9, 10, .1): t.dummy(s)
        with s.at(5.4, .8, -30, .1): t.armour_stand(s)
        with s.at(5.2, 2.6, 0, .1): t.sacks(s, 4)
        with s.at(-12.4, -11.8, 0, .1): t.vases(s, 4, 1.4, .5)
        with s.at(12.2, -11.8, 12, .1): t.cart(s, st.wood)
        with s.at(-6.6, 4.6, 0, .1): t.well(s, .8, .8, st.stone)
        for x, y, h in ((-7.4, -11.6, 7.6), (7.4, -11.6, 8.2), (8.9, 8.6, 9.6)):
            with s.here(x, y, .1): t.palm_of(s, h)
        cypress(s, -8.8, 8.6, 8.6), cypress(s, -15.2, -12.6, 7.0)
        greenery(s, -15.2, 0, 1.3), greenery(s, 15.2, 4, 1.4, 30, .35), greenery(s, 1.8, -15.0, 1.0, 22, .3)
    colours(s, st, -12.5, 12.2, 11.4, 5.4, (3.4, 2.0), garrison=(12.5, 12.2, 11.4, 5.4))


def elephant_stable(s, st):
    """Halls with gates as high as an elephant, a yard with a pond, fodder and a loading ramp."""
    floor(s, -15.4, 15.4, -14.4, 14.4, "earth", (.80, .66, .48), .10)
    box = lambda c, w=4.0, h=6.0: gate(st, c, w, h, 0, stone=st.stone, thick=.42, deep=1.1)
    mass(s, st, -15.0, 15.0, 4.6, 14.0, 7.8, roof="gable", axis="x", wall="mudbrick", quoins=st.fort_tint, S=[box(c) for c in (-7.8, -2.6, 2.6, 7.8)], N=windows(st, 7, 24, 5.4, 1.0, .9), E=windows(st, 2, 4.4, 5.2, 1.0, 1.0), W=windows(st, 2, 4.4, 5.2, 1.0, 1.0), holes=(dict(z=.9, w=1.4, h=1.2, look=("dark", 0)), dict(z=.9, w=1.4, h=1.2, look=("dark", 0))))
    band(s, -15.0, 15.0, 4.6, 14.0, 6.75, .95, "elephants", st.frieze_paint, .07, "SEW")
    for c in (-10.4, -5.2, 0, 5.2, 10.4):                # pillars between the gates
        s.use("fixed", st.fort_tint), s.block(c - .55, c + .55, 3.9, 4.7, -1, 6.6, "brick"), s.use("fixed", st.stone), s.block(c - .7, c + .7, 3.8, 4.7, 6.6, 6.95, "stone", bevel=.05)
        drape(s, c, 3.85, 6.2, w=.95, h=2.5, emblem=st.emblem)
    for k in (-1, 1):
        a, b = sorted((k * 15.0, k * 8.4))
        inner, outer = ("E", "W") if k < 0 else ("W", "E")
        mass(s, st, a, b, -10.0, 4.6, 7.0, roof="gable", axis="y", gables=(True, False), skip="N", S=[window(st, 0, 3.4, 1.2, 1.4)], holes=(dict(z=.5, w=1.2, h=1.0, look=("dark", 0)), None), **{inner: [box(c, 3.9, 5.7) for c in (-4.2, 1.4)]}, **{outer: windows(st, 5, 12, 4.8, .9, .9)})
        band(s, a, b, -10.0, 4.6, 6.0, .8, "rosettes", st.frieze_paint, .06, "S" + inner)
        glazed_tower(s, st, *sorted((k * 7.0, k * 3.2)), -14.0, -10.2, 9.0, bands=(.88,))
        with s.here(k * 5.1, -12.1, 9.05), s.rougher(): t.animal(s, "elephant_asian", .52, t.BRONZE, "bronze")
        band(s, *sorted((k * 7.0 - k * .1, k * 3.2 + k * .1)), -13.95, -10.3, 4.6, 1.2, "elephants", st.frieze_paint, .10)
        a, b = sorted((k * 14.6, k * 7.0))
        enclosure(s, st, [(a, -12.2), (b, -12.2)], 3.4, .9, "brick", st.fort_tint, "stone"), enclosure(s, st, [(k * 14.5, -10.0), (k * 14.5, -12.2)][::-k], 3.4, .9, "brick", st.fort_tint, "stone")
        shields_on(s, st, [(k * 10.8, -12.72, 2.2, 0)], .9)
    s.use("fixed", st.wood), s.bar(vec(-3.4, -12.1, 7.4), vec(3.4, -12.1, 7.4), .6, .6), s.bar(vec(-3.4, -11.6, 6.8), vec(3.4, -11.6, 6.8), .35, .45)
    s.use("player"), s.cloth(vec(-3.0, -12.45, 7.3), X, 6.0, 1.5, 9)
    # a ramp from which the howdahs are put on
    s.use("fixed", (.80, .62, .44))
    s.block(3.4, 7.4, -1.8, 1.4, -.5, 3.4, "mudbrick", cap_strip="planks"), s.steps(3.6, 7.2, -5.4, -1.8, .1, 3.4, "S", "brick", .4, 7)
    for x, y, size, turn in ((-2.5, 5.0, .95, 6), (7.7, 5.6, .82, -8)):   # two of them look out of their gates
        with s.here(x, y, .1, turn), s.rougher(): t.animal(s, "elephant_asian", size, (.50, .46, .44), "leather")
    if s.detail < 2:
        with s.here(5.4, -.2, 3.4, 20):                  # a howdah stands ready
            s.use("player"), s.block(-1.0, 1.0, -1.1, 1.1, .1, .35, "carpet", bevel=.05)
            s.use("fixed", (.52, .36, .22))
            for x in (-1, 1):
                for y in (-1.1, 1.1): s.bar(vec(x, y, .1), vec(x, y, 1.5), .14, .14)
            s.use("fixed", (.72, .46, .26))
            for x in (-1, 1): s.block(x - .05, x + .05, -1.1, 1.1, .35, 1.25, "wicker")
            for y in (-1.1, 1.1): s.block(-1.0, 1.0, y - .05, y + .05, .35, 1.25, "wicker")
        with s.at(-2.2, -4.4, 0, .1): t.pool(s, 3.6, 2.2, st.stone, rim=.24, high=.4, lilies=False)
        with s.at(-6.4, .8, 0, .1): t.haystack(s, 1.25, 2.6)
        with s.at(-5.6, -8.0, 12, .1): t.hay(s, 1.6, 1.1, .9)
        with s.at(6.6, -8.2, 0, .1): t.logs(s, 6, 2.8, .22)
        with s.at(0, 2.4, 0, .1): t.sacks(s, 5)
        with s.at(-2.6, 2.6, 0, .1): t.trough(s, 2.4, .8, .6, st.stone, "apples")
        for i in range(5):                               # cut branches
            s.use("fixed", (.42, .60, .24)), s.bush(vec(-6.6 + s.chance(-1.1, 1.1), -3.6 + s.chance(-.9, .9), .5), .8, 22, .0)
        for x, y, h in ((-7.6, 3.2, 9.2), (7.7, 3.4, 8.4), (-13.4, -13.4, 7.2)):
            with s.here(x, y, .1): t.palm_of(s, h)
        greenery(s, 15.4, 6, 1.5, 28, .3), greenery(s, -15.4, -4, 1.4), greenery(s, 13.0, -13.4, 1.2, 26, .4)
    colours(s, st, -11.8, -8.6, 7.6, 7.0, (3.4, 2.0), garrison=(11.8, -8.6, 7.6, 7.0))


# The wonder ------------------------------------------------------------------------------------------------------------------------------

def crag(s, x, y, rx, ry, high, tint=(.74, .69, .60), z=0.0, plants=True):
    """A rock with ledges, ferns and grass on it."""
    n = (3, 2, 1)[s.detail]
    for i in range(n):
        k = 1 - .26 * i
        s.use("fixed", shade_of(tint, s.chance(.88, 1.08)))
        first = len(s.points)
        s.ball(vec(0, 0, 0), 1.0, "rock_lime", .15, s.segments(13, 8, 6), 1.0)
        q, o = s.chance(0, 6.28), vec(x + s.chance(-.2, .2) * rx * i, y + s.chance(-.2, .2) * ry * i, z + high * .22 * i)
        c, e = math.cos(q), math.sin(q)
        for j in range(first, len(s.points)):
            p = s.points[j]
            u, v = p[0] * c - p[1] * e, p[0] * e + p[1] * c
            w = p[2]
            w = round(w * 3) / 3 * .6 + w * .4           # it breaks in steps
            s.points[j] = vec(u * rx * k, v * ry * k, w * high * (.62 if n > 1 else .95)) + o
    if plants and s.detail < 2:
        for _ in range(3):
            a = s.chance(0, 6.28)
            s.bush(vec(x + math.cos(a) * rx * .6, y + math.sin(a) * ry * .6, z + high * .52), s.chance(.5, .9), 20, .1, greens=LAUREL)


def laurel(s, x, y, h=4.6, r=1.6, z=0.0):
    with s.here(x, y, z): t.tree_of(s, h, r, .20, (.40, .31, .22), LAUREL, .03)


def fall(s, x, y0, y1, z0, z1, w):
    """Water that runs over a ledge and falls from y1, z1 to y0, z0."""
    n = (7, 4, 2)[s.detail]
    rows, spots = [], []
    for i in range(n + 1):
        k = i / n
        y, z = y1 + (y0 - y1) * k ** .6, z1 + (z0 - z1) * k ** 1.7
        rows.append([vec(x + (u - .5) * w * (1 + .25 * k) , y - .08 * math.sin(u * 9 + i), z) for u in np.linspace(0, 1, 5 if s.detail == 0 else 3)])
        spots.append([s.spot("water", p[0], -p[2]) for p in rows[-1]])
    s.use("fixed", (.40, .58, .58))
    with t.falling(s): s.rows(rows[::-1], spots[::-1])


APOLLO = ("head.m", "neck.m", "arms.m", "gown.peplos", "feet.sandals", "hair.curly")


def daphne(s, st):
    """The grove of Daphne: springs run from the rocks below the temple into a long basin between laurels and cypresses."""
    st = st.but(order="ionic", stone=(.90, .86, .76), wall_tint=(.92, .86, .74))
    floor(s, -14.4, 14.4, -29.2, 29.2, "turf", (.46, .52, .28), .10, .7)
    s.use("fixed", st.stone)
    for x0, x1 in ((-9.8, -5.2), (5.2, 9.8)): s.poly([vec(x0, -28.6, .16), vec(x1, -28.6, .16), vec(x1, -6.0, .16), vec(x0, -6.0, .16)], "paving")
    s.poly([vec(-5.2, -28.6, .16), vec(5.2, -28.6, .16), vec(5.2, -24.6, .16), vec(-5.2, -24.6, .16)], "paving")
    # the basin
    s.use("fixed", shade_of(st.stone, 1.02))
    for x0, x1, y0, y1 in ((-5.2, -4.4, -24.6, -6.6), (4.4, 5.2, -24.6, -6.6), (-4.4, 4.4, -24.6, -23.8)): s.block(x0, x1, y0, y1, -.6, .85, "stone", bevel=.07)
    s.use("fixed", WATER), s.quad(vec(-4.4, -23.8, .52), vec(4.4, -23.8, .52), vec(4.4, -6.2, .52), vec(-4.4, -6.2, .52), "water", 4, 7)
    s.use("fixed", (1, 1, 1))
    for y in (-19.6, -12.6):                             # two round islands with statues
        s.use("fixed", st.stone), s.lathe(vec(0, y, 0), [(1.25, -.4), (1.25, .9), (1.05, 1.05), (.1, 1.05)], "stone", s.segments(20, 12, 7))
        with s.here(0, y, 1.05): (t.fountain(s, .85, st.stone) if s.detail < 2 else None)
    if s.detail == 0:
        for _ in range(16):
            a = vec(s.chance(-3.9, 3.9), s.chance(-23, -8), .56)
            s.use("fixed", shade_of((.32, .50, .24), s.chance(.8, 1.15))), s.lathe(a, [(s.chance(.18, .34), 0), (.01, .015)], "leaf", 7)
            if s.chance() < .4: s.use("fixed", (.94, .80, .84)), s.lathe(a, [(.03, .0), (.12, .10), (.02, .08)], "linen", 6)
    # the terrace of rock with the grotto of the nymphs
    z = 4.6
    s.use("fixed", (.78, .72, .61))
    s.block(-12.6, 12.6, -3.0, 28.6, -1, z, "polygonal", cap_strip="paving", split=5, bevel=.08)
    ledge(s, -12.6, 12.6, -3.0, 28.6, z - .1, .3, .2, st.stone)
    s.use("fixed", (.74, .67, .56))
    g.arch_bay(s, 5.6, 4.5, 3.4, 1.9, 1.6, "rock_lime", (.76, .70, .60), y=-3.9, back=True, fill=None)
    s.use("fixed", (.10, .13, .14)), s.quad(vec(-2.0, -3.1, .2), vec(2.0, -3.1, .2), vec(2.0, -3.1, 3.7), vec(-2.0, -3.1, 3.7), "dark")
    fall(s, 0, -5.6, -3.4, .5, 2.9, 2.0)
    for k in (-1, 1):
        s.use("fixed", st.stone), s.steps(*sorted((k * 5.6, k * 9.4)), -9.4, -3.0, .1, z, "S", "stone", .7, 12 if s.detail == 0 else 7)
        crag(s, k * 3.9, -4.6, 1.5, 1.7, 5.2), crag(s, k * 4.6, -6.6, 1.0, 1.2, 2.2)
        crag(s, k * 11.6, -5.2, 1.9, 2.4, 5.4), crag(s, k * 12.9, -8.4, 1.3, 1.6, 2.6)
        fall(s, k * 11.4, -8.2, -5.4, .3, 4.4, 1.1)
        s.use("fixed", WATER), s.lathe(vec(k * 11.6, -9.0, .1), [(1.9, 0), (1.7, .22), (.02, .22)], "water", s.segments(16, 9, 6))
        for y in (2, 9, 16, 23): crag(s, k * 13.3, y + s.chance(-1, 1), 1.1, s.chance(1.7, 2.6), s.chance(3.0, 5.2))
        crag(s, k * 9.0, 28.6, 3.0, 1.3, 5.6)
    crag(s, 0, 28.9, 4.2, 1.2, 6.2)
    with s.here(0, 13.6, z):
        high, peak = temple(s, st, 19.0, 28.0, 6, 9, 8.4, .56, 3, "ionic", figures=7, dress=False)
        for k in (-1, 1): drape(s, k * 6.6, -12.6, 8.2, w=1.5, h=4.0, emblem=st.emblem), drape(s, k * 3.4, -12.6, 8.2, w=1.5, h=4.0, emblem=st.emblem)
    # Apollo with his lyre above the spring, as large as a house
    s.use("fixed", st.stone), s.block(-1.9, 1.9, -3.4, .2, z, z + 1.7, "marble", bevel=.08), band(s, -1.9, 1.9, -3.4, .2, z + .45, .8, "laurel", (.30, .44, .22), .04)
    with s.here(0, -1.6, z + 1.7, 0, 2.3), s.rougher(1 if s.detail else 0): t.person(s, APOLLO, "idle.civil", .1, 1.0, (.94, .90, .82), "marble")
    with s.here(1.7, -2.3, z + 5.2, -14, 1.35):
        s.use("fixed", GOLD)                             # the kithara
        s.block(-.55, .55, -.16, .16, 0, .75, "bronze", taper=.05, bevel=.04)
        for k in (-1, 1): s.sweep([vec(k * .45, 0, .7), vec(k * .66, 0, 1.3), vec(k * .50, 0, 1.9), vec(k * .62, 0, 2.25)], [.12, .10, .08, .07], "bronze", s.segments(7, 5, 3))
        s.bar(vec(-.75, 0, 2.05), vec(.75, 0, 2.05), .12, .12, "bronze")
        if s.detail == 0:
            for i in range(7): s.pole(vec(-.36 + .12 * i, -.05, .5), vec(-.36 + .12 * i, -.05, 2.05), .012, .012, "bronze", 3)
    s.use("fixed", GOLD), s.lathe(vec(0, -1.62, z + 1.7 + 8.45), [(.60, 0), (.68, .10), (.60, .22)], "bronze", s.segments(14, 9, 6))
    # the way to the temple
    for k in (-1, 1):
        monument(s, k * 7.5, -27.0, t.GODDESS if k > 0 else t.HERO, "idle.civil", 1.6, 2.2, 0, t.BRONZE if k > 0 else t.MARBLE, "bronze" if k > 0 else "marble", st.stone, 2.0)
        s.flag(vec(k * 11.4, -27.4, 0), 12.0, (2.2, 5.0), 0, hang=True, emblem=st.emblem, r=.14)
        with s.here(k * 7.5, -10.6, .16, 0, 1.8): t.tripod(s, 1.1, GOLD)
        for i, y in enumerate((-25.0, -20.6, -16.2, -11.8)):
            if s.detail < 2: (cypress if i % 2 == 0 else laurel)(s, k * 11.9, y, 8.6 if i % 2 == 0 else 5.0)
        if s.detail < 2:
            laurel(s, k * 13.0, -14.2, 4.4, 1.5), laurel(s, k * 11.4, .6, 4.4, 1.5, z), cypress(s, k * 12.8, 27.4, 11.0, 1.0)
            greenery(s, k * 10.6, -18.4, 1.1, 30, .5), greenery(s, k * 10.4, -23.0, 1.0, 28, .4), greenery(s, k * 13.4, -21, 1.3, 30, .3)
            with s.here(k * 6.2, -14.6, .16, 90, 1.6): t.bench(s, 2.2, st.stone, True)
            with s.here(k * 6.2, -21.4, .16, 90, 1.6): t.bench(s, 2.2, st.stone, True)
            with s.at(k * 5.0, -.6, 0, z): t.brazier(s, 1.3, GOLD)
    if s.detail < 2:
        with s.here(0, -26.6, .16, 0, 1.9): t.altar(s, 2.0, 1.2, 1.1, st.stone, "palmettes")
        for x, y in ((-10.8, 4), (10.8, 4), (-10.9, 14), (10.9, 14), (-10.8, 23), (10.8, 23)): laurel(s, x, y, s.chance(3.4, 4.6), 1.25, z)
    colours(s, st, 0, 24.0, z + peak - .4, 5.6, (4.4, 2.6), garrison=(0, 3.6, z + peak - .4, 5.6))


work("seleucids/colony", SELEUKID)(colony), look("structures/seleucids/military_colony", "seleucids/colony")
work("seleucids/stable_elephant", SELEUKID)(elephant_stable), look("structures/seleucids/stable_elephant", "seleucids/stable_elephant")
work("seleucids/wonder", SELEUKID.but(roof_tint=(.76, .44, .30)))(daphne), look("structures/seleucids/wonder", "seleucids/wonder")
