"""Rome: walls of ochre plaster over a dark red foot, arches, brick courses, atrium houses, storeys with balconies, temples on high podiums."""
import math

import grammar as g
import greek_big as big
import hellenes as h
import things as t
from grammar import Style, arcade, arch_bay, band, colonnade, colours, disc, door, drape, enclosure, floor, fort_ring, gate, greenery, ledge, mass, pediment_roof, portico, teeth, window, windows
from hellenes import clutter, posts, shields_on
from greek_big import cypress, monument, olive
from kit import X, Y, Z, blend, shade_of, vec
from works import look, work

RED = (.56, .15, .11)
ROMA = Style(wall="plaster", wall_tint=(.95, .80, .55), base="plaster_worn", base_tint=RED, base_high=1.7, stone=(.86, .81, .71), roof_tint=(.78, .42, .28), pitch=.42, wood=(.42, .27, .17), door=("doors", 0), door_paint=(.36, .46, .30), window=("windows", 1),
             shutters=.7, shutter_paint=(.32, .46, .30), order="tuscan", column=(.90, .86, .77), column_paint={"low": RED}, frieze="scrolls", frieze_paint=(.60, .20, .14), accent=(.60, .20, .14), merlon="capped", fort="rubble", fort_tint=(.80, .74, .64), emblem=10,
             floor=("paving", (.76, .71, .63)), more={"bands": ("brick", (.76, .44, .32)), "second": 9})
CIVIC = ROMA.but(wall_tint=(.93, .87, .76), order="corinthian", column=(.92, .88, .80), column_paint=None, base="ashlar", base_tint=(.80, .75, .66), door=("doors", 4), door_paint=(.88, .66, .38), quoins=(.86, .81, .71))


def atrium_roof(s, st, x0, x1, y0, y1, low, high, hx, hy, cx=0.0, cy=0.0):
    """Four planes that fall inwards to an opening."""
    a = [(cx + hx, cy - hy), (cx - hx, cy - hy), (cx - hx, cy + hy), (cx + hx, cy + hy)]
    o = [(x1, y0), (x0, y0), (x0, y1), (x1, y1)]
    for i in range(4):
        j = (i + 1) % 4
        s.use("fixed", st.roof_tint)
        # seen from the opening: to the south its left corner is the eastern one, and so on around
        s.roof(vec(*a[i], low), vec(*a[j], low), vec(*o[j], high), vec(*o[i], high), st.roof, wood=st.wood)
        s.ridge([vec(*a[i], low + .12), vec(*o[i], high + .12)], st.roof, .2)


def domus(s, st, variant=0):
    """A town house: shops on the street, an atrium with its pool, a garden with columns behind."""
    m = -1 if variant % 2 else 1
    floor(s, -7.8, 7.8, -7.8, 7.8, *st.floor)
    shop = lambda c, cloth="player": dict(door(st, c, 2.4, 3.2), look=("dark", 0), steps=0, awning=(3.0, 1.7, .7, (cloth,) if isinstance(cloth, str) else ("fixed", cloth)))
    mass(s, st, -7.4, 7.4, -6.2, -1.4, 6.9, roof="gable", axis="x", S=[door(st, 0, 2.0, 3.8, pediment=True), shop(-4.7), shop(4.7, (.86, .78, .60))] + windows(st, 5, 11.6, 4.8, .9, 1.2), E=[window(st, 0, 4.8, .9, 1.2)], W=[window(st, 0, 4.8, .9, 1.2)], N=windows(st, 3, 10, 5.0, .8, 1.0))
    # the atrium
    for x in (-7.4, 7.4):
        k = 1 if x > 0 else -1
        s.use("fixed", st.wall_tint)
        a, b = ((x, -1.4), (x, 3.6)) if k > 0 else ((x, 3.6), (x, -1.4))
        s.wall(a, b, -.6, 5.3, st.wall, back=.3)
        g.socle(s, -7.4, 7.4, -1.4, 3.6, 0, st.base_high, st.base, st.base_tint, {}, "E" if k > 0 else "W")
    atrium_roof(s, st, -7.6, 7.6, -1.6, 3.8, 4.1, 5.5, 1.7, 1.2, 0, 1.1)
    for x in (-1.6, 1.6):
        for y in (0, 2.2):
            s.column(vec(x, y, .1), 3.9, .22, "tuscan", st.column)
    s.use("fixed", (1, 1, 1)), s.poly([vec(-3.4, -.9, .13), vec(3.4, -.9, .13), vec(3.4, 3.0, .13), vec(-3.4, 3.0, .13)], "mosaic")
    with s.at(0, 1.1, 0, .1): t.pool(s, 1.5, 1.0, st.stone, rim=.14, high=.2, lilies=False)
    # living rooms and the garden
    a, b = sorted((-7.4 * m, -1.2 * m))
    mass(s, st, a, b, 3.6, 7.4, 5.2, roof="gable", axis="x", N=windows(st, 2, 3, 2.2), **{("E" if m > 0 else "W"): [door(st, .2, 1.7, 3.2)]}, **{("W" if m > 0 else "E"): [window(st, 0, 2.2)]})
    enclosure(s, st, [(7.2, 3.6), (7.2, 7.2), (-1.0, 7.2)] if m > 0 else [(1.0, 7.2), (-7.2, 7.2), (-7.2, 3.6)], 3.0)
    if s.detail < 2:
        with s.at(3.4 * m, 5.4, 0, .1): t.garden(s, 2.6, 1.2, 3, blossom=.4)
        cypress(s, 6.2 * m, 6.4, 5.6, .7)
        greenery(s, 7.8 * m, -6.6, 1.0, 22, .3), greenery(s, .8 * m, 6.4, 1.2, 28, .4)
        s.climber(vec(2.0, -6.35, .2), X, 5.2, 3, .8, .3)
    clutter(s, st, [("vases", -2.6, -6.9, 0), ("olives", 3.1, -6.8, 0), ("figs", 6.2, -7.2, 0), ("flowers", 1.6, -6.9, 0), ("jar", -6.6, -7.0, 0)])
    drape(s, -2.3, -6.32, 6.5, w=1.1, h=2.4, emblem=st.emblem), drape(s, 2.3, -6.32, 6.5, w=1.1, h=2.4, emblem=st.emblem)
    colours(s, st, 6.2 * m, -3.8, 7.6, 4.0, (2.4, 1.5), garrison=(-6.2 * m, -3.8, 7.6, 4.0))


def insula(s, st, variant=0):
    """A house for many families with shops, balconies and washing on the roof terrace."""
    floor(s, -7.6, 7.6, -7.6, 7.6, *st.floor)
    brick = st.but(wall="brick", wall_tint=(.86, .60, .44), base="ashlar", base_tint=st.stone, base_high=.7)
    shop = lambda c: dict(door(st, c, 2.3, 3.0), look=("dark", 0), steps=0, arch=.35, frame="none", stone=(.82, .52, .38), fan="dark")
    mass(s, brick, -7, 7, -5.6, 7, 4.3, roof=None, S=[shop(-5.0), shop(-1.6), door(st, 1.8, 1.7, 3.2), shop(5.0)], E=[shop(-3.4), shop(3.4)], W=[window(st, -3, 1.9), window(st, 3, 1.9)], N=windows(st, 4, 10, 1.9))
    up = lambda n, w, z: windows(st, n, w, z, 1.0, 1.4)
    mass(s, st, -7, 7, -5.6, 7, 7.0, 4.3, roof=None, base=False, floors=(3.5,), S=up(5, 11, .9) + [door(st, 2.75, 1.4, 2.7, .1, steps=0)][:0] + up(5, 11, 4.5), E=up(4, 9, .9) + up(4, 9, 4.5), W=up(4, 9, .9) + up(4, 9, 4.5), N=up(5, 11, .9) + up(5, 11, 4.5))
    ledge(s, -7, 7, -5.6, 7, 4.15, .3, .2, (.82, .52, .38))
    s.use("fixed", st.roof_tint)
    s.hip_roof(-7.1, 7.1, -5.7, 1.4, 11.3, 1.9, st.roof, .6, wood=st.wood)
    s.use("fixed", st.wall_tint)                     # the terrace behind
    mass(s, st, -7, 7, 1.4, 7, .3, 11.3, roof="flat", base=False, parapet=.9, coping=st.stone)
    g.balcony(s, st, -6.4, -1.0, -7.2, -5.6, 4.7), g.balcony(s, st, 1.0, 6.4, -7.2, -5.6, 8.1)
    with s.here(7, .8, 0, 90): g.balcony(s, st, -4.0, 4.0, -1.5, 0, 4.7)
    if s.detail < 2:
        for x, z in ((-5.6, 4.8), (-3.0, 4.8), (2.0, 8.2), (5.4, 8.2)):
            with s.at(x, -6.8, 0, z, .75): t.pot(s)
        with s.at(-2.6, 4.4, 0, 11.6): t.laundry(s, 2.6, 1.7)
        with s.at(4.4, 4.8, 0, 11.6): t.pergola(s, 2.4, 2.0, 1.7, st.wood)
        s.use("player"), s.cloth(vec(-6.2, -7.22, 6.1), X, 1.5, 1.6, 4), s.use("fixed", (.88, .80, .62)), s.cloth(vec(1.6, -7.22, 9.5), X, 1.3, 1.5, 4)
        with s.at(-5.0, -5.9, 0, .1, .9): t.vases(s, 4, 1.4, .3)
        greenery(s, 7.4, 6.6, 1.2), greenery(s, -7.5, 2.0, 1.2, 26, .3)
    for x, cloth in ((-6.3, "player"), (3.7, (.86, .76, .56))):
        s.use(cloth if isinstance(cloth, str) else "fixed", None if isinstance(cloth, str) else cloth), s.awning(vec(x, -5.65, 3.7), X, 2.7, 1.8, .7)
    clutter(s, st, [("figs", -4.4, -7.0, 0), ("sacks", 4.6, -6.6, 0), ("bench", .2, -6.4, 0), ("barrel", 6.7, -6.2, 0)])
    drape(s, 0, -5.72, 10.4, w=1.4, h=3.6, emblem=st.emblem)
    colours(s, st, 0, -2.1, 13.2, 3.8, (2.4, 1.5), garrison=(-6.4, 6.4, 11.6, 4.6))


def villa(s, st, variant=0):
    """A suburban house: L of rooms with a covered walk, a tower, a garden with a wall."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.6, 7.6, -7.6, 7.6, "earth", (.80, .67, .50))
    a, b = xs(-7.2, 7.2)
    mass(s, st, a, b, 2.2, 7.2, 4.8, roof="gable", axis="x", S=[door(st, .6 * m, 1.9, 3.4), window(st, -2.4 * m, 2.1), window(st, 3.0 * m, 2.1)], N=windows(st, 4, 10, 2.3), E=[window(st, 0, 2.2)], W=[window(st, 0, 2.2)])
    a, b = xs(-7.2, -2.8)
    mass(s, st, a, b, -6.4, -2.0, 8.6, roof="hip", floors=(4.4,), S=[door(st, 0, 1.8, 3.4), window(st, 0, 5.6, 1.2, 1.5)], N=[window(st, 0, 5.8)], E=[window(st, 0, 5.8), window(st, 0, 2.2)], W=[window(st, 0, 5.8), window(st, 0, 2.2)])
    mass(s, st, a, b, -2.0, 2.2, 4.4, roof="gable", axis="y", gables=(False, False), skip="NS", E=[door(st, 0, 1.7, 3.2)] if m > 0 else [window(st, 0, 2.2)], W=[window(st, 0, 2.2)] if m > 0 else [door(st, 0, 1.7, 3.2)])
    a, b = xs(-2.4, 7.0)
    portico(s, st, a, b, .2, 2.2, 3.7, 5, r=.24, side=None, rise=.6)
    enclosure(s, st, [(-2.8, -6.0), (.2, -6.0)] if m > 0 else [(-.2, -6.0), (2.8, -6.0)], 2.3), enclosure(s, st, [(3.0, -6.0), (7.0, -6.0), (7.0, 2.2)] if m > 0 else [(-7.0, 2.2), (-7.0, -6.0), (-3.0, -6.0)], 2.3)
    if s.detail < 2:
        with s.at(4.6 * m, -3.0, 0, .1): t.garden(s, 2.4, 2.2, 4, blossom=.25)
        with s.at(.4 * m, -2.6, 0, .1): t.fountain(s, .8, st.stone)
        cypress(s, 6.2 * m, -5.0, 6.2, .75), greenery(s, 1.0 * m, -6.6, 1.1, 24, .4), greenery(s, -7.6 * m, .6, 1.2, 26, .3)
        with s.at(5.2 * m, .9, 0, .4): t.bench(s, 1.6)
    clutter(s, st, [("vases", -.6 * m, .9, 0), ("olives", 2.8 * m, .9, 0), ("barrel", -7.0 * m, -7.0, 0)])
    drape(s, -6.4 * m, -6.52, 8.0, w=1.1, h=2.8, emblem=st.emblem)
    colours(s, st, -5.0 * m, -4.2, 10.2, 3.8, (2.4, 1.5), garrison=(6.2 * m, 4.7, 5.8, 4.0))


def horreum(s, st):
    """A granary: thick walls with buttresses, a raised floor, arches for the carts."""
    floor(s, -7.8, 7.8, -7.4, 7.4, *st.floor)
    f = st.but(wall="rubble", wall_tint=st.fort_tint, base="ashlar", base_tint=st.stone, base_high=1.1, fort="rubble")
    mass(s, f, -7.0, 4.4, -2.6, 6.8, 6.2, roof="gable", axis="x", quoins=st.stone, S=[gate(st, -2.6, 3.0, 3.4, arch=.9, fan="dark", frame="none"), gate(st, 2.6, 3.0, 3.4, arch=.9, fan="dark", frame="none")], N=windows(st, 4, 8, 3.8, .7, 1.1), E=[window(st, 0, 3.6, .8, 1.2)], W=[window(st, 0, 3.6, .8, 1.2)])
    s.use("fixed", (.80, .50, .36))
    for x in (-6.4, -1.3, 3.8):
        s.block(x - .45, x + .45, -3.4, -2.5, -1, 5.2, "brick", taper=.05), s.block(x - .45, x + .45, 6.7, 7.4, -1, 5.2, "brick", taper=.05)
    posts(s, st, 4.9, 7.4, -2.2, 3.4, 2), posts(s, st, 4.9, 7.4, 6.4, 3.4, 2)
    s.use("fixed", st.roof_tint), s.shed_roof(4.4, 7.5, -2.8, 6.8, 3.7, 4.8, "E", st.roof, .4, st.wood)
    if s.detail < 2:
        with s.at(6.0, -.2, 90, .1): t.logs(s, 8, 2.4, .26)
        with s.at(6.0, 4.4, 90, .1): t.logs(s, 9, 2.4, .26)
        with s.at(-5.8, -5.6, 8, .1): t.blocks(s, 9, .9, st.stone)
        with s.at(-1.4, -5.6, 0, .1): t.sacks(s, 6)
        with s.at(2.2, -5.4, -10, .1): t.ingots(s, 14)
        with s.at(5.2, -5.4, 10, .1): t.timber(s, 14, 2.6)
        with s.at(-4.2, -3.6, 0, .1): t.vases(s, 4, 1.6, .3, forms=("amphora",))
        with s.at(.8, -6.6, 30, .1): t.barrel(s)
        greenery(s, -7.6, 5, 1.2), greenery(s, 7.6, 7.0, 1.2)
    drape(s, -1.3, -3.48, 5.4, w=1.0, h=2.8, emblem=st.emblem), drape(s, 3.8, -3.48, 5.4, w=1.0, h=2.8, emblem=st.emblem)
    colours(s, st, 3.4, 2.1, 8.0, 4.0, (2.6, 1.6), garrison=(-6.0, 2.1, 8.0, 4.0))


def rustica(s, st):
    """A country estate: barn, mill and vineyard."""
    floor(s, -10.8, 10.8, -8.8, 8.8, "earth", (.82, .68, .50))
    mass(s, st, -10.4, -2.4, -2.0, 8.4, 6.0, roof="gable", axis="y", S=[gate(st, 0, 3.6, 3.6, arch=.8, fan="dark", frame="none")], W=windows(st, 3, 7, 3.0, .9, 1.1), N=windows(st, 2, 4, 3.0), E=[door(st, -2.8, 1.8, 3.4), window(st, 3, 3.0)], holes=(dict(z=.6, w=1.4, h=1.2, look=("dark", 0), wood=st.wood), None))
    mass(s, st, -2.4, 6.6, 3.2, 8.4, 4.4, roof="gable", axis="x", gables=(False, False), skip="WE", S=[door(st, -1.4, 1.8, 3.3), window(st, 1.8, 2.0)], N=windows(st, 3, 6, 2.2))
    mass(s, st, 6.6, 10.4, 3.0, 8.4, 7.4, roof="hip", S=[window(st, 0, 5.0), window(st, 0, 2.0)], E=[window(st, 0, 5.0)], N=[window(st, 0, 5.0)], W=[window(st, 0, 5.4)])
    portico(s, st, -2.2, 6.4, .8, 3.2, 3.5, 4, r=.26, side=None, rise=.7)
    if s.detail < 2:
        s.use("fixed", st.wood)                      # rows of vines
        for y in (-7.4, -5.2, -3.0):
            for i in range(5):
                x = 3.0 + i * 1.8
                s.use("fixed", (.52, .40, .28)), s.pole(vec(x, y, -.2), vec(x, y, 2.3), .09, .08, "bark", 5)
                s.bush(vec(x, y, 1.7), .75, 40, .0, flat=.8, size=.45, greens=[(.40, .54, .20), (.34, .48, .18), (.52, .60, .26)])
                s.bush(vec(x + .9, y, 1.9), .5, 26, .35, flat=.7, size=.32, greens=[(.40, .54, .20)], blossoms=[(.38, .16, .34)])
            s.use("fixed", (.46, .34, .24)), s.bar(vec(2.8, y, 2.1), vec(10.4, y, 2.1), .06, .06)
        with s.at(-8.8, -4.4, 10, .1): t.hay(s, 1.6, 1.1, .9)
        with s.at(-3.4, -6.2, 60, .1): t.cart(s, st.wood)
        with s.at(-.6, -1.0, 0, .1): t.millstone(s)
        with s.at(-9.4, -7.2, 0, .1): t.haystack(s, 1.2, 2.5)
        with s.at(1.0, 1.9, 0, .35): t.vases(s, 5, 2.0, .4, forms=("pithos", "amphora", "jar"))
        with s.at(5.0, 1.9, 0, .35): t.sacks(s, 4)
        with s.at(-5.6, -3.4, 0, .1): t.barrel(s)
        greenery(s, 10.8, 2.4, 1.3), greenery(s, -10.8, -2.4, 1.2, 26, .3)
    drape(s, -9.4, -2.12, 5.8, w=1.2, h=2.8, emblem=st.emblem), drape(s, -3.4, -2.12, 5.8, w=1.2, h=2.8, emblem=st.emblem)
    colours(s, st, 8.5, 5.7, 9.2, 3.8, (2.6, 1.6), garrison=(-6.4, 7.6, 7.4, 4.0))


def corral_roman(s, st):
    with s.here(0, 0, 0, 90, .92): h.corral(s, st)


def macellum(s, st):
    """The meat and fish market: a square with arcades and a round pavilion in the middle."""
    floor(s, -17.6, 17.6, -14.6, 14.6, *st.floor)
    # the back row with an upper storey
    mass(s, st, -17, 17, 9.6, 14.2, 8.0, roof="gable", axis="x", floors=(), skip="", S=windows(st, 9, 30, 5.6, 1.0, 1.4) + [dict(door(st, c, 2.2, 3.4), look=("dark", 0), steps=0) for c in (-13.6, -10.2, -6.8, -3.4, 0, 3.4, 6.8, 10.2, 13.6)], N=windows(st, 9, 30, 5.4), E=[window(st, 0, 5.4)], W=[window(st, 0, 5.4)])
    with s.here(0, 6.4):
        arcade(s, -17, 17, 0, 4.6, 10, strip="plaster", tint=st.wall_tint, ring=(.80, .50, .36), thick=.7, open_=2.3, spring=2.6)
    s.use("fixed", st.roof_tint), s.shed_roof(-17.1, 17.1, 6.4, 9.6, 4.7, 5.5, "S", st.roof, .5, st.wood)
    for k in (-1, 1):
        a, b = sorted((k * 17, k * 13.4))
        mass(s, st, a, b, -13.8, 6.4, 4.7, roof=None, skip="N", S=[window(st, 0, 2.0)], **{("E" if k < 0 else "W"): [dict(door(st, c, 2.2, 3.2), look=("dark", 0), steps=0) for c in (-7.4, -3.7, 0, 3.7, 7.4)]}, **{("W" if k < 0 else "E"): windows(st, 6, 17, 2.4, .8, 1.0)})
        with s.here(k * 11.0, -3.7, 0, 90 if k < 0 else -90):
            arcade(s, -10.1, 10.1, 0, 4.4, 6, strip="plaster", tint=st.wall_tint, ring=(.80, .50, .36), thick=.6, open_=2.3, spring=2.5)
        s.use("fixed", st.roof_tint)
        a, b = sorted((k * 17.1, k * 10.8))
        s.gable_roof(a, b, -13.9, 6.6, 4.7, 1.8, "y", st.roof, .5, .5, st.wall, st.wall_tint, st.wood, gables=(True, False))
        drape(s, k * 15.2, -13.92, 4.6, w=1.6, h=2.6, emblem=st.emblem)
    # round pavilion with the fish tank
    s.use("fixed", st.stone)
    for i in range(2):
        s.lathe(vec(0, -2.4, 0), [(5.4 - .5 * i, -1 if i == 0 else .3), (5.4 - .5 * i, .35 * (i + 1)), (.1, .35 * (i + 1))], "stone", s.segments(40, 20, 12))
    top = big.ring(s, CIVIC, 4.2, 10, 5.2, .7, .32, y=-2.4)
    s.use("fixed", st.roof_tint), s.cone_roof(vec(0, -2.4, 0), 4.7, top + .1, 2.4, "tiles", .4, sides=s.segments(32, 18, 10))
    s.use("fixed", t.GOLD), s.lathe(vec(0, -2.4, top + 2.6), [(.4, 0), (.25, .3), (.36, .6), (.02, 1.5)], "bronze", s.segments(10, 6, 4))
    with s.at(0, -2.4, 0, .7): t.fountain(s, 1.3, st.stone)
    stalls = [(-6.8, -10.6, 6, "player", ("fish", "fish", "olives", "fish")), (0, -11.8, 0, (.88, .74, .46), ("grain", "figs", "apples", "oranges")), (6.8, -10.6, -6, "player", ("fruit", "apples", "oranges", "figs")), (-7.4, 2.6, 182, (.66, .30, .22), ("olives", "grain", "fruit", "apples")), (7.4, 2.6, 178, "player", ("figs", "fish", "grain", "olives"))]
    for x, y, a, cloth, goods in stalls:
        with s.at(x, y, a, .1, 1.12): t.stall(s, 3.0, 2.0, 2.7, cloth, goods=goods, wood=st.wood)
    if s.detail < 2:
        with s.at(-11.4, -13.4, 40, .1): t.cart(s, st.wood, load="sacks")
        with s.at(12.6, -13.2, -35, .1): t.cart(s, st.wood)
        with s.at(-3.2, 4.4, 0, .1): t.vases(s, 7, 2.6, .6, forms=("amphora", "amphora", "jar", "krater"))
        with s.at(3.4, 4.6, 0, .1): t.sacks(s, 5)
        with s.at(9.0, -6.0, 0, .1): t.crate(s, content="figs")
        with s.at(-8.8, -5.6, 0, .1): t.barrel(s)
        greenery(s, 17.4, 11, 1.3), greenery(s, -17.4, -2, 1.3, 28, .3)
    for x in (-3.4, 3.4):
        s.flag(vec(x * 1.1, -14.0, 0), 9.4, (1.8, 4.0), 0, hang=True, emblem=st.emblem, r=.12)
    drape(s, -5.1, 9.48, 7.6, w=1.4, h=2.4, emblem=st.emblem), drape(s, 5.1, 9.48, 7.6, w=1.4, h=2.4, emblem=st.emblem)
    colours(s, st, 15.6, 11.9, 9.6, 4.6, (3.2, 1.9), garrison=(-15.6, 11.9, 9.6, 4.6))


def castra(s, st):
    """The barracks: long rooms around a drill ground, a gate with an arch."""
    floor(s, -10.8, 10.8, -10.8, 10.8, "earth", (.80, .67, .50))
    mass(s, st, -10.6, 10.6, 5.4, 10.6, 8.2, roof="gable", axis="x", floors=(4.3,), S=[door(st, 0, 2.2, 3.7), door(st, -6.6, 1.8, 3.3), door(st, 6.6, 1.8, 3.3), window(st, -3.4, 2.1), window(st, 3.4, 2.1)] + windows(st, 6, 17, 5.4, 1.0, 1.4), N=windows(st, 6, 17, 5.4), E=[window(st, 0, 5.4), window(st, 0, 2.1)], W=[window(st, 0, 5.4), window(st, 0, 2.1)])
    for k in (-1, 1):
        a, b = sorted((k * 10.6, k * 6.6))
        i, o = ("E", "W") if k < 0 else ("W", "E")
        mass(s, st, a, b, -10.4, 5.4, 4.4, roof="gable", axis="y", gables=(True, False), skip="N", S=[window(st, 0, 2.2)], **{i: [door(st, c, 1.7, 3.2) for c in (-5.4, -.6, 4.4)] + [window(st, c, 2.2, .9, 1.1) for c in (-3, 1.9)]}, **{o: windows(st, 4, 11, 2.4, .8, 1.0)})
        posts(s, st, *sorted((k * 5.0, k * 5.0 + .01)), 0, 3, 2) if False else None
        shields = [(k * 8.6, -10.52, 5.4, 0)]
    f = st.but(wall=st.fort, wall_tint=st.fort_tint)
    for k in (-1, 1):
        a, b = sorted((k * 5.0, k * 1.9))
        mass(s, f, a, b, -10.8, -7.8, 8.0, roof="flat", base=("ashlar", st.stone, 1.6), parapet=.9, merlon="capped", quoins=st.stone, S=[dict(window(st, 0, 4.6, .6, 1.4), look=("windows", 12), frame="none", shut=0)])
        drape(s, k * 3.45, -10.92, 7.6, w=1.5, h=3.2, emblem=st.emblem)
        enclosure(s, st, [(sorted((k * 6.6, k * 5.0))[0], -10.0), (sorted((k * 6.6, k * 5.0))[1], -10.0)], 3.4)
    with s.here(0, -10.3): arch_bay(s, 4.0, 7.2, 3.4, 3.1, 2.2, st.fort, st.fort_tint, st.stone)
    s.use("fixed", st.fort_tint), s.poly([vec(-2, -10.3, 7.2), vec(2, -10.3, 7.2), vec(2, -8.1, 7.2), vec(-2, -8.1, 7.2)], "paving"), s.merlons((-2, -10.3), (2, -10.3), 7.2, "capped", 1.0, 1.2, .5, .4, st.fort, st.fort_tint)
    band(s, -2, 2, -10.3, -9, 5.9, .7, "laurel", (.80, .60, .28), .05, "S")
    if s.detail < 2:
        for x, y in ((-3.4, -3.4), (0, -4.0), (3.4, -3.4)):
            with s.at(x, y, 0, .1): t.dummy(s)
        with s.at(-4.4, 3.8, 0, .1): t.spear_rack(s, 2.4, 8, 3, (st.emblem, 9, st.emblem), oval=True)
        with s.at(4.4, 3.8, 0, .1): t.spear_rack(s, 2.4, 8, 3, (9, st.emblem, 9), oval=True)
        with s.at(5.4, -6.4, 90, .1): t.bench(s, 2.0)
        with s.at(-5.4, -6.6, 0, .1): t.barrel(s)
        with s.at(-2.0, 4.0, 0, .1): t.armour_stand(s, t.IRON)
        with s.at(2.0, 4.0, 0, .1): t.armour_stand(s, t.IRON)
        eagle_pole(s, 0, 1.0)
        greenery(s, 10.9, 3, 1.2), greenery(s, -10.9, -5, 1.2)
    colours(s, st, -9.0, 8.0, 9.6, 4.6, (3.0, 1.8), garrison=(9.0, 8.0, 9.6, 4.6))


def eagle_pole(s, x, y, high=6.4):
    """The standard of a legion on a stone."""
    with s.here(x, y, 0):
        t.pedestal(s, 1.5, None, .9, ROMA.stone)
        s.use("fixed", (.50, .34, .20)), s.pole(vec(0, 0, .9), vec(0, 0, high), .10, .08, "wood")
        s.use("fixed", t.GOLD)
        for i in range(4):
            z = high - 1.4 - i * .62
            s.lathe(vec(0, -.1, z), [(.02, 0), (.26, .03), (.26, .09), (.05, .16)], "bronze", s.segments(12, 7, 4), up=-Y)
        s.bar(vec(-.8, 0, high - .6), vec(.8, 0, high - .6), .09, .09, "bronze")
        s.ball(vec(0, 0, high + .3), .24, "bronze", sides=8)
        for k in (-1, 1):                            # wings
            for i in range(4):
                s.leaf(vec(k * .1, 0, high + .4), vec(k * (.5 + .25 * i), 0, .9 - .28 * i) / math.hypot(.5 + .25 * i, .9 - .28 * i), -Y, 1.0 + .06 * i, t.GOLD), s.leaf(vec(k * .1, .03, high + .4), vec(k * (.5 + .25 * i), 0, .9 - .28 * i) / math.hypot(.5 + .25 * i, .9 - .28 * i), Y, 1.0 + .06 * i, t.GOLD)
        s.use("player"), s.cloth(vec(-.7, -.06, high - .65), X, 1.4, 1.5, 4)


def fortress_roman(s, st):
    floor(s, -14.8, 14.8, -14.8, 14.8, *st.floor)
    fort_ring(s, st, 14.2, 13.4, 9.0, 2.9, 14.2, 2.4, 6.0, 12.0, arch=True)
    mass(s, st, -7.6, 7.6, 1.6, 10.4, 9.4, roof="gable", axis="x", floors=(4.8,), quoins=st.stone, S=[door(st, 0, 2.6, 4.2)] + windows(st, 6, 12.6, 6.0, 1.0, 1.5) + [window(st, -5, 2.2), window(st, 5, 2.2)], N=windows(st, 6, 12.6, 6.0), E=windows(st, 3, 6, 6.0), W=windows(st, 3, 6, 6.0))
    portico(s, st, -4.4, 4.4, -1.4, 1.6, 4.8, 4, r=.36, side=0, roof=None)
    pediment_roof(s, st, -4.6, 4.6, -1.6, 2.6, 5.9, 1.5, False, akroteria=False)
    for k in (-1, 1):
        a, b = sorted((k * 11.4, k * 8.6))
        mass(s, st, a, b, -7.4, 6.4, 4.4, roof="shed" + ("E" if k < 0 else "W"), rise=1.2, **{("E" if k < 0 else "W"): [door(st, c, 1.7, 3.2) for c in (-4.4, 0, 4.4)]})
    if s.detail < 2:
        with s.at(-4.4, -6.2, 0, .1): t.dummy(s)
        with s.at(4.4, -6.2, 0, .1): t.dummy(s)
        eagle_pole(s, 0, -5.4, 7.4)
        with s.at(-7.4, -7.6, 60, .1): t.spear_rack(s, 2.4, 8, 3, (10, 9, 10), oval=True)
        with s.at(7.2, -7.8, -60, .1): t.spear_rack(s, 2.4, 8, 3, (10, 9, 10), oval=True)
        with s.at(7.6, -4.0, 0, .1): t.barrel(s)
        with s.at(-7.4, -3.4, 0, .1): t.well(s, .7, .7)
        greenery(s, 15.0, 4, 1.3), greenery(s, -15, -5, 1.3), greenery(s, 7.4, -15.2, 1.2)
    shields_on(s, st, [(k * 3.9, -14.95, 5.2, 0) for k in (-1, 1)], 1.0)
    drape(s, -2.9, 1.48, 8.9, w=1.5, h=3.0, emblem=st.emblem), drape(s, 2.9, 1.48, 8.9, w=1.5, h=3.0, emblem=st.emblem)
    colours(s, st, -5.6, 6.0, 11.8, 5.4, (4.0, 2.4), garrison=(5.6, 6.0, 11.8, 5.2))


def temple_roman(s, st, w=19.0, d=31.5, front=6, deep=3, h=8.6, r=.56, podium=2.8, order=None, figures=5, quadriga=False, apse=False, three=False):
    """A podium with stairs in front only, a deep porch, half columns along the house of the god."""
    x, y = w / 2 - .5, d / 2 - .4
    stairs = podium * 1.7
    y0 = -y + stairs
    s.use("fixed", st.stone)
    s.block(-x - .2, x + .2, y0 - .2, y + .2, -2, .5, "stone", bevel=.08)
    s.block(-x, x, y0, y, .5, podium - .4, "ashlar_fine", "NESW", split=3 if s.detail == 0 else 1), s.block(-x - .25, x + .25, y0 - .25, y + .25, podium - .4, podium, "stone", bevel=.08)
    s.steps(-x + 1.7, x - 1.7, -y, y0, 0, podium, "S", "stone", 1.5)
    for k in (-1, 1):
        monument(s, k * (x - .85), -y + 1.0, t.GODDESS if k < 0 else t.HERO, "idle.civil", 1.3, podium + .3, 0, t.BRONZE, "bronze", st.stone, 1.4) if w < 22 else None
    e = r * 1.5
    a, b0, b1 = x - e, y0 + e, y - e
    step = 2 * a / (front - 1)
    for j in range(deep if s.detail < 2 else 1):
        for i in range(front):
            if j and 0 < i < front - 1 and j < deep - 1 and front > 4:
                continue
            s.column(vec(-a + step * i, b0 + step * j, podium), h, r, order or st.order, st.column, st.column_paint, second=st.more.get("capital"))
    c0 = b0 + step * (deep - 1) + step * .8
    wall = "ashlar_fine"
    n = max(2, round((b1 - c0) / step))
    doors = [door(st, 0, 3.0, h * .72, 0, steps=0, frame="stone", thick=.4)] + ([door(st, c, 2.4, h * .62, 0, steps=0, frame="stone", thick=.34) for c in (-a * .66, a * .66)] if three else [])
    mass(s, st, -a, a, c0, b1, h + .1, podium, roof=None, base=False, wall=wall, tint=blend(st.wall_tint, st.stone, .4), quoins=False, S=doors)
    for i in range(n + 1):                           # half columns
        yy = c0 + (b1 - c0) * i / n
        for k in (-1, 1):
            s.column(vec(k * a, yy, podium), h, r * .96, order or st.order, st.column, st.column_paint, second=st.more.get("capital"))
    layers = g.beams(st, r * 2.2)
    top = podium + h
    for p, q in (((-a, b0), (a, b0)), ((a, b0), (a, b1)), ((a, b1), (-a, b1)), ((-a, b1), (-a, b0))):
        long = math.hypot(q[0] - p[0], q[1] - p[1])
        u = ((q[0] - p[0]) / long * r * 1.05, (q[1] - p[1]) / long * r * 1.05)
        s.beam_course((p[0] - u[0], p[1] - u[1]), (q[0] + u[0], q[1] + u[1]), top, r * 2.1, layers)
    high = top + sum(v[0] for v in layers)
    s.use("fixed", (.88, .82, .70)), s.poly([vec(-a, c0, top + .5), vec(a, c0, top + .5), vec(a, b0, top + .5), vec(-a, b0, top + .5)], "coffers")
    peak = pediment_roof(s, st, -x + .1, x - .1, y0 + .1, y - .1, high, (w / 2) * .42, True, paint=RED, figures=figures, over=.6)
    if quadriga and s.detail < 2:
        for k in (-1.5, -.5, .5, 1.5):
            with s.here(k * 1.5, y0 + 1.6, peak - .1, 0, .8): t.animal(s, "horse", 1.0, t.GOLD, "bronze")
        with s.here(0, y0 + 4.0, peak + .5, 0, 1.2): t.person(s, t.HERO, "idle.spear", .1, 1.0, t.GOLD, "bronze")
        s.use("fixed", t.GOLD), s.block(-1.2, 1.2, y0 + 3.2, y0 + 4.8, peak - .2, peak + .9, "bronze", bevel=.1)
    for k in (-1, 1):
        for i in (0, 1) if front > 4 else (0,):
            c = k * (a - step * (i + .5))
            drape(s, c, b0 + r * .3, top - .1, w=min(step - 2 * r, 1.8), h=h * .42, emblem=st.emblem)
    return high, peak, y0


def temple_city(s, st, **more):
    high, peak, y0 = temple_roman(s, st, **more)
    d = more.get("d", 31.5)
    w = more.get("w", 19.0)
    if s.detail < 2:
        with s.at(0, -d / 2 + .5, 0, .05, 1.0): t.altar(s, 1.5, .8, .9, st.stone) if w > 18 else None
        greenery(s, w / 2, 4, 1.4, 30), greenery(s, -w / 2, 8, 1.3, 28, .3)
    colours(s, st, 0, d / 2 - 2.6, peak - .4, 4.8, (3.4, 2.0), garrison=(0, y0 + 3.4, peak - .4, 4.8))


def vesta(s, st):
    disc(s, 10.6, *st.floor)
    s.use("fixed", st.stone)
    s.lathe(vec(0, 0, 0), [(7.4, -1), (7.4, .5), (7.1, .6), (7.1, 2.0), (7.4, 2.1), (7.4, 2.5), (.1, 2.5)], "stone", s.segments(48, 24, 14))
    s.steps(-2.2, 2.2, -10.2, -6.6, 0, 2.5, "S", "stone", .6)
    top = big.ring(s, st, 6.2, 16, 7.2, 2.5, .42)
    s.use("fixed", blend(st.wall_tint, st.stone, .4)), s.lathe(vec(0, 0, 0), [(4.5, 2.5), (4.5, top - .3)], "ashlar_fine", s.segments(36, 18, 10))
    s.use("fixed", (.90, .68, .40)), s.picture(vec(-1.2, -4.56, 2.5), vec(1.2, -4.56, 2.5), vec(1.2, -4.56, 7.2), vec(-1.2, -4.56, 7.2), "doors", 4)
    s.use("fixed", st.stone), s.bar(vec(-1.6, -4.5, 7.4), vec(1.6, -4.5, 7.4), .5, .4, "stone", up=Z)
    for a in range(16):                              # lattices between the columns
        if a in (11, 12):
            continue
        p, q = 2 * math.pi * a / 16, 2 * math.pi * (a + 1) / 16
        u, v = vec(math.cos(p) * 6.2, math.sin(p) * 6.2, 2.5), vec(math.cos(q) * 6.2, math.sin(q) * 6.2, 2.5)
        s.use("fixed", t.GOLD), s.quad(u, v, v + Z * 1.6, u + Z * 1.6, "diamonds"), s.quad(v, u, u + Z * 1.6, v + Z * 1.6, "diamonds")
    s.use("fixed", (.70, .50, .30))
    n = s.segments(32, 18, 10)
    s.use("fixed", st.roof_tint)
    peak = s.cone_roof(vec(0, 0, 0), 6.7, top + .1, 3.4, "tiles", .5)
    s.use("fixed", t.BRONZE), s.lathe(vec(0, 0, peak - .7), [(1.2, 0), (1.0, .8), (1.3, .9), (1.2, 1.2), (.3, 1.25)], "bronze", s.segments(14, 8, 5))
    with s.here(0, 0, peak + .5): t.embers(s, .9)
    if s.detail < 2:
        with s.at(5.2, -7.6, 0, .1): t.brazier(s, 1.4)
        with s.at(-5.2, -7.6, 0, .1): t.brazier(s, 1.4)
        greenery(s, 9.4, 4, 1.3, 30, .3), greenery(s, -9.4, 3, 1.3, 30, .3), cypress(s, 7.0, 7.4, 7.4, .85), cypress(s, -7.0, 7.4, 7.0, .85)
    for k in (-1, 1):
        s.flag(vec(k * 3.6, -9.8, 0), 8.6, (1.7, 3.8), 0, hang=True, emblem=st.emblem, r=.12)
    s.flag(vec(0, 5.6, top), 6.6, (2.6, 2.6), 20, cloth=(.93, .90, .82), part=1, r=.09)


def triumph(s, st):
    """An arch of honour with three passages and a chariot on top."""
    floor(s, -10.6, 10.6, -6.2, 6.2, *st.floor)
    marble = (.90, .86, .77)
    y0, y1 = -3.6, 3.6
    s.use("fixed", marble)
    with s.here(0, y0): arch_bay(s, 7.4, 10.6, 5.0, 5.4, y1 - y0, "ashlar_fine", marble, marble)
    for k in (-1, 1):
        with s.here(k * 6.4, y0): arch_bay(s, 5.4, 10.6, 2.6, 3.4, y1 - y0, "ashlar_fine", marble, marble)
        x = k * 9.1
        s.use("fixed", marble)
        s.poly([vec(x, y0, -1), vec(x, y1, -1), vec(x, y1, 10.6), vec(x, y0, 10.6)][::k], "ashlar_fine")
        for y, a in ((y0 - .04, 0), (y1 + .04, 180)):
            with s.here(k * 6.4, y, 6.6, a):         # round pictures over the small passages
                s.use("fixed", (.86, .82, .74)), s.poly([vec(-1.9, 0, -.1), vec(1.9, 0, -.1), vec(1.9, 0, 2.6), vec(-1.9, 0, 2.6)], "relief"), s.use("fixed", marble)
                for z in (-.2, 2.7):
                    s.bar(vec(-2.1, -.05, z), vec(2.1, -.05, z), .3, .24, "stone", up=Z)
    s.use("fixed", marble)
    s.poly([vec(-9.1, y0, 10.6), vec(9.1, y0, 10.6), vec(9.1, y1, 10.6), vec(-9.1, y1, 10.6)], "stone")
    for y in (y0 - .7, y1 + .7):
        for x in (-8.6, -4.0, 4.0, 8.6):
            k = -1 if y < 0 else 1
            s.use("fixed", marble), s.block(x - .75, x + .75, y - .75, y + .75, -.8, 2.0, "stone", bevel=.08)
            s.column(vec(x, y, 2.0), 7.6, .46, "corinthian", (.84, .70, .48))
            s.use("fixed", marble), s.block(x - .7, x + .7, y - .7, y + .7, 9.6, 11.2, "stone", bevel=.05)
            with s.here(x, y, 11.6, 0 if k < 0 else 180): t.person(s, t.WARRIOR if abs(x) > 5 else t.ORATOR, "idle.civil", s.chance(), .78, t.BRONZE, "bronze") if s.detail < 2 else None
    ledge(s, -9.1, 9.1, y0, y1, 10.4, .7, .5, marble)
    mass(s, st.but(quoins=False), -8.4, 8.4, y0 + .4, y1 - .4, 3.2, 11.0, roof=None, base=False, wall="ashlar_fine", tint=marble)
    band(s, -5.0, 5.0, y0 + .4, y1 - .4, 11.7, 1.8, "laurel", (.86, .64, .30), .06, "SN")
    ledge(s, -8.4, 8.4, y0 + .4, y1 - .4, 14.0, .5, .4, marble)
    s.use("fixed", marble), s.poly([vec(-8.5, y0 + .3, 14.4), vec(8.5, y0 + .3, 14.4), vec(8.5, y1 - .3, 14.4), vec(-8.5, y1 - .3, 14.4)], "stone")
    if s.detail < 2:
        for i in range(4):
            with s.here((i - 1.5) * 1.55, -1.4, 14.5, 0, .85): t.animal(s, "horse", 1.0, t.GOLD, "bronze")
        with s.here(0, 1.4, 15.3, 0, 1.2): t.person(s, t.HERO, "idle.spear", .1, 1.0, t.GOLD, "bronze")
        s.use("fixed", t.GOLD), s.block(-1.2, 1.2, .7, 2.2, 14.4, 15.7, "bronze", bevel=.1)
        greenery(s, 10.2, 4.6, 1.2), greenery(s, -10.2, -4.4, 1.2)
    for k in (-1, 1):
        drape(s, k * 2.95, y0 - .06, 10.0, w=.9, h=3.6, emblem=None)
        colours(s, st, k * 7.6, 0, 14.4, 5.2, (3.2, 1.9), 20 + 5 * k)


def forum(s, st):
    """The heart of a Roman town: basilica, temple, colonnades and speaker's platform around a paved square."""
    c = CIVIC
    floor(s, -19.8, 19.8, -19.8, 19.8, "paving", (.86, .81, .71), .14)
    # the basilica at the back: a high nave between low aisles
    mass(s, st, -17.0, 8.6, 9.4, 18.8, 6.2, roof=None, quoins=st.stone, S=[dict(door(st, c_, 2.4, 3.6), arch=.5, fan="dark", steps=1) for c_ in (-8.4, -2.8, 2.8, 8.4)], N=windows(st, 8, 22, 3.2, 1.1, 1.7), W=windows(st, 2, 5, 3.2, 1.1, 1.7), E=())
    s.use("fixed", st.roof_tint)
    s.shed_roof(-17.0, 8.6, 9.4, 12.0, 6.2, 7.3, "S", st.roof, .6, st.wood), s.shed_roof(-17.0, 8.6, 16.2, 18.8, 6.2, 7.3, "N", st.roof, .6, st.wood)
    for k, y in ((-1, 9.4), (1, 16.2)):
        for x in (-17.0, 8.6):
            s.use("fixed", st.wall_tint)
            q = [vec(x, y, 6.2), vec(x, y + 2.6, 6.2), vec(x, y + (2.6 if k < 0 else 0), 7.4)]
            s.poly(q if x > 0 else q[::-1], st.wall)
    mass(s, st, -17.0, 8.6, 12.0, 16.2, 10.6, roof="gable", axis="x", base=False, S=windows(st, 8, 22, 8.0, 1.2, 1.7), N=windows(st, 8, 22, 8.0, 1.2, 1.7), E=[window(st, 0, 8.4, 1.4, 1.6)], W=[window(st, 0, 8.4, 1.4, 1.6)], frieze=False)
    portico(s, c, -17.0, 8.6, 6.0, 9.4, 5.6, 9, r=.42, side=0, roof="shed", rise=.9)
    # a temple in the corner
    with s.here(14.0, 9.4, 0): temple_roman(s, c, 11.0, 20.0, 4, 2, 7.4, .48, 2.4, figures=3)
    # colonnades on both sides
    for k in (-1, 1):
        y1 = 6.0 if k < 0 else -2.4
        a, b = sorted((k * 19.2, k * 15.6))
        mass(s, st, a, b, -18.6, y1, 5.2, roof=None, S=[window(st, 0, 2.2)], N=[window(st, 0, 2.2)] if k > 0 else (), **{("E" if k < 0 else "W"): [door(st, c_, 1.9, 3.4) for c_ in ((-9, -4.5, 0, 4.5, 9) if k < 0 else (-5.4, 0, 5.4))]}, **{("W" if k < 0 else "E"): windows(st, 6 if k < 0 else 4, y1 + 18.6 - 4, 2.6, .9, 1.1)})
        with s.here(k * 14.2, (y1 - 18.6) / 2, 0, 90 if k < 0 else -90):
            w = (y1 + 18.6) / 2
            portico(s, c, -w, w, -1.6, 1.4, 5.2, 8 if k < 0 else 6, r=.34, side=None, roof=None)
        s.use("fixed", st.roof_tint)
        a, b = sorted((k * 19.4, k * 12.6))
        s.gable_roof(a, b, -18.8, y1 + .1, 6.1, 1.9, "y", st.roof, .4, .5, st.wall, st.wall_tint, st.wood)
        drape(s, k * 17.4, -18.72, 5.0, w=1.7, h=2.8, emblem=st.emblem)
    # the platform of the speakers and the monuments
    s.use("fixed", (.80, .74, .64)), s.block(-4.6, 4.6, -1.0, 3.0, -1, 1.7, "ashlar_fine", cap_strip="paving", bevel=.06), s.use("fixed", st.stone), s.steps(-1.6, 1.6, 3.0, 4.6, 0, 1.7, "N", "stone")
    if s.detail < 2:
        s.use("fixed", t.BRONZE)                     # beaks of captured ships
        for x in (-3.2, 0, 3.2):
            s.hexa([(x - .5, -1.0, .5), (x - .2, -2.6, .75), (x + .2, -2.6, .75), (x + .5, -1.0, .5)], [(x - .5, -1.0, 1.2), (x - .2, -2.6, .95), (x + .2, -2.6, .95), (x + .5, -1.0, 1.2)], "bronze", "TBNESW")
        for x in (-3.8, 3.8):
            with s.here(x, 1.0, 1.7): t.person(s, t.ORATOR, "idle.civil", .3, 1.0, t.MARBLE, "marble")
    with s.here(0, -9.2, .1): t.rider(s, 1.7, 2.8, t.GOLD, "bronze", st.stone)
    for k in (-1, 1):                                # columns of victory
        with s.here(k * 7.4, -14.4, 0):
            t.pedestal(s, 2.2, None, 1.8, st.stone)
            s.column(vec(0, 0, 1.8), 9.4, .68, "tuscan", st.column)
            with s.here(0, 0, 11.2): t.person(s, t.GODDESS if k < 0 else t.HERO, "idle.civil", .2, 1.2, t.GOLD, "bronze")
    if s.detail < 2:
        with s.at(-9.0, -7.0, 20, .12, 1.1): t.stall(s, 2.8, 1.9, 2.7)
        with s.at(8.8, -7.4, -20, .12, 1.1): t.stall(s, 2.8, 1.9, 2.7, (.88, .74, .46), goods=("figs", "grain", "olives", "fish"))
        with s.at(-8.4, 1.6, 0, .12): t.fountain(s, 1.3, st.stone)
        with s.at(5.6, -4.4, 0, .12): t.bench(s, 2.0, st.stone, True)
        with s.at(-5.6, -4.4, 0, .12): t.bench(s, 2.0, st.stone, True)
        olive(s, 9.0, 3.4, 5.4, 2.1), cypress(s, -11.2, -17.4, 7.0, .8), cypress(s, 11.2, -17.4, 7.2, .8)
        for x in (-4.4, 4.4):
            with s.at(x, -17.6, 0, .12, 1.1): t.pot(s, 1.1)
        greenery(s, -19.8, 9, 1.4), greenery(s, 19.6, 3, 1.4), greenery(s, 0, 19.4, 1.4)
        eagle_pole(s, -3.4, -3.4, 6.2), eagle_pole(s, 3.4, -3.4, 6.2)
    for k in (-1, 1):
        s.flag(vec(k * 3.6, -19.0, 0), 11.0, (2.1, 4.8), 0, hang=True, emblem=st.emblem, r=.13)
    for x in (-13.8, -9.0, -4.2, .6, 5.4):
        drape(s, x, 11.88, 10.3, w=1.3, h=2.0, emblem=st.emblem)
    colours(s, st, -15.2, 14.1, 12.4, 5.4, (4.0, 2.4), garrison=(6.8, 14.1, 12.4, 5.4))


def capitol(s, st):
    """The temple of the highest god with three doors, wings of columns at its sides."""
    marble = (.91, .87, .78)
    c = CIVIC.but(roof="tiles", roof_tint=(.84, .60, .30), stone=marble)
    floor(s, -18.8, 18.8, -22.8, 22.8, "paving", (.86, .81, .71), .14)
    s.use("fixed", (.80, .74, .64))
    s.block(-18.0, 18.0, -12.4, 22.2, -2, 2.4, "ashlar", cap_strip="paving", bevel=.1, split=3 if s.detail == 0 else 1)
    s.use("fixed", marble), s.steps(-7.0, 7.0, -18.0, -12.4, 0, 2.4, "S", "stone", 1.4)
    with s.here(0, 5.4, 2.4): high, peak, y0 = temple_roman(s, c, 25.0, 33.0, 6, 3, 11.4, .84, 3.0, figures=7, quadriga=True, three=True)
    for k in (-1, 1):
        with s.here(k * 15.6, 5.0, 2.4, 90 if k < 0 else -90):
            colonnade(s, c, (-16.4, 0), (16.4, 0), 14, 5.4, 0, .4, "corinthian", size=.95)
        s.use("fixed", st.wall_tint)
        a, b = ((k * 17.6, 21.6), (k * 17.6, -11.8)) if k < 0 else ((k * 17.6, -11.8), (k * 17.6, 21.6))
        s.wall(a, b, 2.4, 9.3, st.wall, back=.4)
        g.socle(s, -17.6, 17.6, -11.8, 21.6, 2.4, 1.4, st.base, RED, {}, "W" if k < 0 else "E", deep=.2)
        s.use("fixed", c.roof_tint)
        a, b = sorted((k * 15.0, k * 17.9))
        s.shed_roof(a, b, -12.0, 21.8, 9.1, 10.2, "E" if k < 0 else "W", "tiles", .3, st.wood)
        monument(s, k * 9.8, -19.4, t.HERO if k < 0 else t.WARRIOR, "idle.spear", 2.0, 3.0, 0, t.GOLD, "bronze", marble, 2.6)
        with s.here(k * 8.8, -14.2, 2.4 - 2.4): t.pedestal(s, 2.0, 3.2, 3.8, marble)
        with s.here(k * 8.8, -14.0, 3.8): t.animal(s, "lion", 1.2, t.BRONZE, "bronze")
        s.flag(vec(k * 13.4, -14.4, 0), 14.0, (2.5, 5.8), 0, hang=True, emblem=st.emblem, r=.15)
        for y in (-6, 2, 10, 18):
            with s.here(k * 15.45, y, 7.6, -90 * k): t.shield(s, "round", st.emblem, r=1.0) if s.detail < 2 else None
    with s.here(0, -20.2, .1, 0, 2.0): t.altar(s, 2.0, 1.2, 1.1, marble)
    if s.detail < 2:
        for k in (-1, 1):
            cypress(s, k * 16.4, -19.8, 9.0, 1.0), cypress(s, k * 16.6, -15.6, 7.8, .9)
            greenery(s, k * 18.4, 6, 1.5, 32, .2), greenery(s, k * 18.4, -8, 1.5, 32, .2)
        eagle_pole(s, -5.6, -20.8, 7.0), eagle_pole(s, 5.6, -20.8, 7.0)
    colours(s, st, 0, 18.0, 2.4 + peak - .4, 5.6, (4.6, 2.8), garrison=(0, 8.0, 2.4 + peak - .4, 5.4))


def amphitheatre(s, st):
    """The oval of Pompeii: sand, seats in two ranks, an outer ring of arches with stairs."""
    A, B = 32.0, 44.0                                # half axes of the outer edge along x and y
    ra, rb = 13.0, 24.0                              # the arena
    n = (64, 40, 24)[s.detail]
    high = 12.0
    on = lambda a, q: (math.cos(a) * (ra + (A - ra) * q), math.sin(a) * (rb + (B - rb) * q))
    floor(s, -33, 33, -45, 45, *st.floor, deep=1.0)
    s.use("fixed", (.90, .78, .56)), s.cap([vec(math.cos(2 * math.pi * i / n) * ra, math.sin(2 * math.pi * i / n) * rb, .16) for i in range(n)], "earth", None, True)
    tiers = (13, 7, 4)[s.detail]
    seat = (.86, .81, .70)
    rows, uvs, tones = [], [], []
    level = [(0.0, .1), (0.0, 2.2)]
    for i in range(tiers):
        q0, q1 = .04 + .84 * i / tiers, .04 + .84 * (i + 1) / tiers
        z = 2.2 + (high - 2.4) * (i + 1) / tiers
        level += [(q0, z), (q1, z)] if i else [(q0, 2.2), (q0, z), (q1, z)]
    level += [(.88, high + 1.6), (.95, high + 1.6)]
    far = 0.0
    for k, (q, z) in enumerate(level):
        if k:
            far += math.hypot((q - level[k - 1][0]) * 19, z - level[k - 1][1])
        rows.append([vec(*on(2 * math.pi * i / n, q), z) for i in range(n + 1)])
        uvs.append([s.spot("stone", i * 230 / n * (.5 + .5 * q), far) for i in range(n + 1)])
        tones.append([shade_of(seat if k > 1 else RED, (.92, 1.04)[(k // 2) % 2])] * (n + 1))
    s.use("fixed", seat), s.rows(rows, uvs, None, tones, flip=True)
    if s.detail < 2:                                 # stairs between the blocks of seats
        for j in range(20):
            a = 2 * math.pi * (j + .5) / 20
            p, q = vec(*on(a, .05), 2.6), vec(*on(a, .87), high)
            s.use("fixed", shade_of(seat, 1.1)), s.bar(p, q, 1.0, .5, "stone", up=Z)
        for a in (math.pi / 2, -math.pi / 2):        # the gates of the arena
            p = vec(*on(a, 0), 0)
            s.use("fixed", (.44, .29, .18))
            k = 1 if a > 0 else -1
            c = [p + vec(-2.0, -.12 * k, .1), p + vec(2.0, -.12 * k, .1), p + vec(2.0, -.12 * k, 2.1 + 1.6), p + vec(-2.0, -.12 * k, 2.1 + 1.6)]
            s.picture(*(c if k > 0 else [c[1], c[0], c[3], c[2]]), "doors", 0)
    # the outer ring
    bays = (44, 44, 22)[s.detail]
    for j in range(bays):
        a, b = 2 * math.pi * j / bays, 2 * math.pi * (j + 1) / bays
        p, q = vec(*on(a, .95), 0), vec(*on(b, .95), 0)
        w = float(((q - p) ** 2).sum()) ** .5
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        c = (p + q) / 2
        with s.here(c[0], c[1], 0, ang), s.rougher(1 if s.detail == 0 else 0):
            arch_bay(s, w + .05, 7.4, w * .62, 4.0, 1.2, "rubble", st.fort_tint, (.80, .50, .36), back=False, fill=True, low=-1)
            s.use("fixed", (.80, .50, .36)), s.bar(vec(-w / 2, -.1, 7.5), vec(w / 2, -.1, 7.5), .5, .4, "brick", up=Z)
            s.use("fixed", st.fort_tint), s.quad(vec(-w / 2 - .02, .1, 7.6), vec(w / 2 + .02, .1, 7.6), vec(w / 2 + .02, .1, high + 1.6), vec(-w / 2 - .02, .1, high + 1.6), "rubble")
            s.use("fixed", (.80, .50, .36)), s.bar(vec(-w / 2, -.02, high + 1.7), vec(w / 2, -.02, high + 1.7), .7, .4, "brick", up=Z)
            if s.detail < 2:
                s.use("fixed", (.80, .50, .36)), s.block(-w / 2 - .3, -w / 2 + .3, -.45, .2, -1, high + 1.5, "brick")
                if j % 2 == 0:
                    s.use("fixed", (.52, .36, .22)), s.pole(vec(0, .4, high + 1.4), vec(0, .4, high + 4.6), .1, .08, "wood", 5)
        if j % 4 == 1:
            m = c * 1.004
            drape(s, m[0], m[1], high + 1.2, ang, 2.0, 4.4, st.emblem)
    if s.detail < 2:                                 # sails against the sun
        for j in range(0, bays, 4):
            a, b = 2 * math.pi * (j + .5) / bays, 2 * math.pi * (j + 2.5) / bays
            p, q, u, v = vec(*on(a, .93), high + 4.4), vec(*on(b, .93), high + 4.4), vec(*on(b, .42), high + 2.4), vec(*on(a, .42), high + 2.4)
            s.use("player" if j % 8 == 0 else "fixed", None if j % 8 == 0 else (.90, .84, .70))
            s.quad(p, q, u, v, "linen", 3, 3), s.quad(q, p, v, u, "linen", 3, 3)
        for k in (-1, 1):                            # stairs outside
            for x in (-14, 14):
                with s.here(x * 1.02, k * 40.6, 0, (12 if x * k < 0 else -12) if k < 0 else (168 if x < 0 else 192)):
                    s.use("fixed", st.fort_tint)
                    for i in range(8):
                        s.block(-4 + i, 4 - i, -3.0, 0, -1 if i == 0 else i * .9, (i + 1) * .9, "rubble", cap_strip="stone")
        for a in (.4, 1.0, 2.1, 2.8, 3.6, 4.2, 5.2, 5.9):
            greenery(s, math.cos(a) * 33, math.sin(a) * 45, 1.4, 32, .2)
    for a in (0, math.pi):
        colours(s, st, *on(a, .93), high + 1.6, 6.0, (4.0, 2.4))
    s.flag(vec(*on(math.pi / 2, .93), high + 1.6), 6.0, (3.0, 3.0), 20, cloth=(.93, .90, .82), part=1, r=.1)


# In the field ------------------------------------------------------------------------------------------------------------------------------------------------

TIMBER = (.60, .44, .29)


def camp(s, st):
    """A marching camp with rampart, four towers, tents in rows."""
    hx, hy = 17.6, 20.0
    floor(s, -hx - .4, hx + .4, -hy - .4, hy + .4, "earth", (.74, .62, .45), ragged=.8)
    for a, b, skip in (((-hx, -hy), (hx, -hy), True), ((hx, -hy), (hx, hy), False), ((hx, hy), (-hx, hy), False), ((-hx, hy), (-hx, -hy), False)):
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        d = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
        parts = ((0, long / 2 - 3.2), (long / 2 + 3.2, long)) if skip else ((0, long),)
        for p, q in parts:
            u, v = (a[0] + d[0] * p, a[1] + d[1] * p), (a[0] + d[0] * q, a[1] + d[1] * q)
            t.palisade(s, u, v, 4.2, .28, TIMBER, True, True, .08)
            inn = (-d[1], d[0])
            s.use("fixed", (.62, .54, .34)), s.quad(vec(u[0] + inn[0] * 2.6, u[1] + inn[1] * 2.6, .1), vec(u[0] + inn[0] * .3, u[1] + inn[1] * .3, 1.6), vec(v[0] + inn[0] * .3, v[1] + inn[1] * .3, 1.6), vec(v[0] + inn[0] * 2.6, v[1] + inn[1] * 2.6, .1), "turf")
            out = 1.6
            s.use("fixed", (.40, .30, .20)), s.quad(vec(u[0] - inn[0] * (out + .6), u[1] - inn[1] * (out + .6), .14), vec(v[0] - inn[0] * (out + .6), v[1] - inn[1] * (out + .6), .14), vec(v[0] - inn[0] * .4, v[1] - inn[1] * .4, .14), vec(u[0] - inn[0] * .4, u[1] - inn[1] * .4, .14), "soil") if False else None
    for x, y in ((-hx + 1.6, -hy + 1.6), (hx - 1.6, -hy + 1.6), (hx - 1.6, hy - 1.6), (-hx + 1.6, hy - 1.6), (-4.6, -hy + 1.2), (4.6, -hy + 1.2)):
        with s.here(x, y): watch(s, st, 6.6 if abs(x) > 5 else 7.6)
    s.use("fixed", TIMBER), s.bar(vec(-3.4, -hy + .2, 6.4), vec(3.4, -hy + .2, 6.4), .5, .6), s.block(-3.2, 3.2, -hy - .1, -hy + .6, 5.0, 6.2, "planks")
    drape(s, 0, -hy - .12, 6.2, w=2.6, h=1.9, emblem=st.emblem, rod=False, swallow=False)
    with s.here(0, 6.4, .1): t.pavilion(s, 9.0, 7.4, 7.2, 4.0, "player")
    leather = (.70, .52, .34)
    rows = [(-11.6, y) for y in (-13.4, -7.6, -1.8, 4.0, 9.8)] + [(11.6, y) for y in (-13.4, -7.6, -1.8, 4.0, 9.8)] + [(-6.0, -13.4), (6.0, -13.4), (-6.0, -7.6), (6.0, -7.6), (-9, 15.4), (-3, 15.4), (3, 15.4), (9, 15.4)]
    for i, (x, y) in enumerate(rows):
        with s.here(x, y, .1, 90 if x < -9.5 else -90 if x > 9.5 else (0 if y > 0 else 0), 1.2): t.tent(s, 3.0, 4.0, 2.8, (.86, .80, .66) if i % 3 else leather, "player")
    if s.detail < 2:
        eagle_pole(s, -3.6, .8, 7.0), eagle_pole(s, 3.6, .8, 7.0)
        with s.at(0, -4.4, 0, .1): t.campfire(s, .8, kettle=True)
        with s.at(-1.6, -11.2, 0, .1): t.campfire(s, .7)
        with s.at(-7.6, 1.2, 90, .1): t.spear_rack(s, 2.4, 8, 3, (10, 9, 10), oval=True)
        with s.at(7.6, 1.2, -90, .1): t.spear_rack(s, 2.4, 8, 3, (10, 9, 10), oval=True)
        with s.at(6.6, 10.6, 0, .1): t.sacks(s, 6)
        with s.at(-6.8, 10.8, 0, .1): t.barrel(s)
        with s.at(-5.4, 11.2, 0, .1): t.barrel(s)
        with s.at(5.2, -3.4, 0, .1): t.dummy(s)
        with s.at(14.6, 15.4, 90, .1): t.hay(s, 1.6, 1.1, .9)
        with s.at(-14.6, 14.8, 30, .1): t.cart(s)
    colours(s, st, -4.6, -hy + 1.2, 11.4, 4.6, (3.2, 1.9), garrison=(4.6, -hy + 1.2, 11.4, 4.6))


def watch(s, st, z, w=1.5):
    """A corner tower of poles."""
    g.framework(s, -w, w, -w, w, 0, z, TIMBER, .2, .0, rows=2)
    s.use("fixed", shade_of(TIMBER, 1.15)), s.block(-w - .2, w + .2, -w - .2, w + .2, z - .1, z + .1, "planks", "TBNESW")
    for a, b in ((vec(-w - .1, -w - .1, 0), vec(w + .1, -w - .1, 0)), (vec(w + .1, -w - .1, 0), vec(w + .1, w + .1, 0)), (vec(w + .1, w + .1, 0), vec(-w - .1, w + .1, 0)), (vec(-w - .1, w + .1, 0), vec(-w - .1, -w - .1, 0))):
        s.use("fixed", TIMBER)
        s.quad(a + Z * z, b + Z * z, b + Z * (z + 1.5), a + Z * (z + 1.5), "wicker"), s.quad(b + Z * z, a + Z * z, a + Z * (z + 1.5), b + Z * (z + 1.5), "wicker")
        s.pole(a + Z * z, a + Z * (z + 3.4), .12, .1, "bark", 5), s.bar(a + Z * (z + 1.5), b + Z * (z + 1.5), .14, .14)
    s.use("fixed", (.80, .66, .40)), s.hip_roof(-w - .1, w + .1, -w - .1, w + .1, z + 3.4, 1.4, "thatch", .4, thick=.3, wood=TIMBER, rafters=False)


def siege_wall(s, st, long):
    """An earthwork with a palisade; soldiers stand behind it at a height of 5.7."""
    walk, half = 5.7, long / 2
    s.use("fixed", (.62, .60, .36))
    c = [(-half, -2.4), (half, -2.4), (half, 2.6), (-half, 2.6)]
    s.hexa([(x, y, -2) for x, y in c], [(x, y * .55 if y < 0 else y * .5, 4.0) for x, y in c], "turf", "TNESW", split=max(1, round(long / 5)) if s.detail == 0 else 1)
    s.use("fixed", (.58, .42, .28))
    s.block(-half, half, -1.3, 1.3, walk - .22, walk, "planks", "TBNESW")
    for i in range(max(2, round(long / 3.2)) + 1):
        x = -half + .2 + (long - .4) * i / max(2, round(long / 3.2))
        for y in (-1.1, 1.1):
            s.pole(vec(x, y, 1), vec(x, y, walk - .2), .16, .16, "bark", s.segments(6, 4, 3))
    t.palisade(s, (-half, -1.5), (half, -1.5), walk + 1.9, .24, TIMBER, True, True, .07)
    s.use("fixed", TIMBER), s.bar(vec(-half, 1.25, walk + 1.3), vec(half, 1.25, walk + 1.3), .12, .12)
    if s.detail < 2:
        for i in range(round(long / 3)):             # sharpened branches in front
            x = -half + 1 + (long - 2) * i / max(1, round(long / 3) - 1)
            s.use("fixed", shade_of(TIMBER, .9)), s.pole(vec(x, -1.8, .6), vec(x + s.chance(-.5, .5), -3.6, 1.8), .10, .02, "bark", 4)
        for i in range(max(1, round(long / 9))):
            x = -half + long * (i + .5) / max(1, round(long / 9))
            s.use("fixed", (.72, .56, .36)), s.quad(vec(x - 1.4, -1.86, walk - .2), vec(x + 1.4, -1.86, walk - .2), vec(x + 1.4, -1.82, walk + 1.4), vec(x - 1.4, -1.82, walk + 1.4), "wicker")
    for i in range(max(1, round(long / 14))):
        drape(s, -half + long * (i + .5) / max(1, round(long / 14)), -1.95, walk + 1.5, w=1.5, h=3.0, emblem=st.emblem)


def siege_tower(s, st, walk=11.5, w=2.6, roof=False):
    s.use("fixed", (.62, .60, .36)), s.hexa([(-3.4, -3.4, -2), (3.4, -3.4, -2), (3.4, 3.4, -2), (-3.4, 3.4, -2)], [(-2.6, -2.6, 2.6), (2.6, -2.6, 2.6), (2.6, 2.6, 2.6), (-2.6, 2.6, 2.6)], "turf")
    g.framework(s, -w, w, -w, w, 0, walk, TIMBER, .26, .03, rows=3)
    s.use("fixed", shade_of(TIMBER, 1.1))
    for z in (5.7, walk):
        s.block(-w, w, -w, w, z - .22, z, "planks", "TBNESW")
    q = w - .1
    for a, b in ((vec(-q, -q, 0), vec(q, -q, 0)), (vec(q, -q, 0), vec(q, q, 0)), (vec(q, q, 0), vec(-q, q, 0)), (vec(-q, q, 0), vec(-q, -q, 0))):
        s.use("fixed", (.74, .56, .38))
        s.quad(a + Z * 5.8, b + Z * 5.8, b + Z * (walk - .3), a + Z * (walk - .3), "planks"), s.use("fixed", TIMBER)
        s.quad(a + Z * walk, b + Z * walk, b + Z * (walk + 1.3), a + Z * (walk + 1.3), "wicker"), s.quad(b + Z * walk, a + Z * walk, a + Z * (walk + 1.3), b + Z * (walk + 1.3), "wicker")
        s.bar(a + Z * walk, a + Z * (walk + 1.7), .24, .24), s.bar(a + Z * (walk + 1.35), b + Z * (walk + 1.35), .18, .18)
    if s.detail < 2:
        with s.here(1.0, -3.6, 0, 0): t.ladder(s, 6.2, .9, .9)
    drape(s, 0, -w - .06, walk - .4, w=1.8, h=3.8, emblem=st.emblem)
    shields_on(s, st, [(-1.5, -w - .06, walk + .7, 0), (1.5, -w - .06, walk + .7, 0)], .7)
    colours(s, st, w - .3, w - .3, walk, 5.6, (3.0, 1.8))


def siege_gate(s, st):
    """Towers left and right of the gate, their platforms at a height of 11.5."""
    for k in (-1, 1):
        with s.here(k * 9.5, 0):
            g.framework(s, -3.6, 3.6, -2.6, 2.6, 0, 11.5, TIMBER, .28, .0, rows=3)
            s.use("fixed", shade_of(TIMBER, 1.1)), s.block(-3.8, 3.8, -2.8, 2.8, 11.28, 11.5, "planks", "TBNESW"), s.block(-3.6, 3.6, -2.6, 2.6, 5.5, 5.7, "planks", "TB")
            c = [vec(-3.6, -2.7, 0), vec(3.6, -2.7, 0), vec(3.6, 2.7, 0), vec(-3.6, 2.7, 0)]
            for i in range(4):
                a, b = c[i], c[(i + 1) % 4]
                s.use("fixed", (.74, .56, .38)), s.quad(a - Z, b - Z, b + Z * 11.2, a + Z * 11.2, "logs" if i in (0, 2) else "planks", 2, 3)
                s.use("fixed", TIMBER), s.quad(a + Z * 11.5, b + Z * 11.5, b + Z * 13.0, a + Z * 13.0, "wicker"), s.quad(b + Z * 11.5, a + Z * 11.5, a + Z * 13.0, b + Z * 13.0, "wicker"), s.bar(a + Z * 13.0, b + Z * 13.0, .2, .2), s.pole(a + Z * 11, a + Z * 13.6, .22, .2, "bark", 6)
            drape(s, 0, -2.86, 10.6, w=2.0, h=5.0, emblem=st.emblem)
            shields_on(s, st, [(0, -2.86, 4.4, 0)], 1.1)
            colours(s, st, 0, 1.6, 11.5, 6.0, (3.2, 1.9), 20 + 5 * k)
        a, b = sorted((k * 18.5, k * 13.2))
        with s.here((a + b) / 2, 0): siege_wall(s, st, b - a)
    s.use("fixed", TIMBER)
    s.bar(vec(-6.2, -.8, 9.0), vec(6.2, -.8, 9.0), .7, .8), s.bar(vec(-6.2, .8, 9.0), vec(6.2, .8, 9.0), .7, .8), s.block(-6, 6, -1.0, 1.0, 9.4, 9.6, "planks", "TBNESW"), s.quad(vec(-6, -1.0, 9.6), vec(6, -1.0, 9.6), vec(6, -1.0, 11.0), vec(-6, -1.0, 11.0), "wicker", 3), s.quad(vec(6, -1.0, 9.6), vec(-6, -1.0, 9.6), vec(-6, -1.0, 11.0), vec(6, -1.0, 11.0), "wicker", 3)
    g.leaves_of_gate(s, -5.8, 5.8, 0, .1, 8.5, "planks", TIMBER)


def tent_roman(s, st):
    with s.here(0, 0, 0, 0, 1.75): t.tent(s, 4.6, 5.4, 3.2, (.86, .80, .66), "player")
    if s.detail < 2:
        with s.at(3.6, -4.4, 0): t.campfire(s, .6)
        with s.at(-3.8, -4.6, 20): t.spear_rack(s, 1.5, 5, 1, (10,), oval=True)
        with s.at(4.6, -1.0): t.barrel(s)


def tuscan_dock(s, st):
    big.dock(s, st, 24.0, 28.0)
    for i in range(1):                               # a small light at the end of the pier
        with s.here(9.6, -9.4, 1.6):
            mass(s, st.but(quoins=st.stone), -1.4, 1.4, -1.4, 1.4, 5.4, roof="flat", wall=st.fort, tint=st.fort_tint, base=False, parapet=.6, S=[door(st, 0, 1.2, 2.6)])
            with s.here(0, 0, 5.5): t.embers(s, .9)


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------

work("romans/house_a", ROMA)(domus)
work("romans/house_b", ROMA)(insula)
work("romans/house_c", ROMA)(villa)
work("romans/house_d", ROMA.but(wall_tint=(.92, .70, .50), shutter_paint=(.52, .30, .20)), 1)(domus)
work("romans/house_e", ROMA.but(wall_tint=(.94, .86, .70)), 1)(villa)
look("structures/romans/house", *[["romans/house_" + k] for k in "abcde"])
for name, actor, maker, more in (("storehouse", "storehouse", horreum, {}), ("farmstead", "farmstead", rustica, {}), ("corral", "corral", corral_roman, {}), ("forge", "blacksmith", h.forge, {}), ("market", "market", macellum, {}), ("barracks", "barracks", castra, {}), ("range", "range", h.archery, {}), ("stable", "stable", h.stable, {}),
                                 ("arsenal", "workshop", h.arsenal, {}), ("tower", "scout_tower", h.tower, {}), ("tower_bolt", "tower_bolt", h.tower, dict(kind="bolt")), ("tower_artillery", "tower_artillery", h.tower, dict(kind="artillery")), ("sentry", "wooden_tower", h.sentry, {}), ("outpost", "outpost", h.outpost, {}), ("dock", "dock", tuscan_dock, {}), ("fortress", "fortress", fortress_roman, {}),
                                 ("centre", "civic_centre", forum, {}), ("arch", "triumphal_arch", triumph, {}), ("camp", "camp", camp, {}), ("amphitheatre", "amphitheater_pompeii", amphitheatre, {}), ("siege_tower", "siege_wall_tower", siege_tower, {}), ("siege_gate", "siege_wall_gate", siege_gate, {})):
    work("romans/" + name, ROMA, **more)(maker), look("structures/romans/" + actor, "romans/" + name)
work("romans/temple", CIVIC)(temple_city), look("structures/romans/temple", "romans/temple")
work("romans/temple_mars", CIVIC.but(emblem=9), w=24.0, d=44.0, front=8, deep=3, h=10.6, r=.62, podium=3.4, figures=7)(temple_city), look("structures/romans/temple_mars", "romans/temple_mars")
work("romans/temple_vesta", CIVIC)(vesta), look("structures/romans/temple_vesta", "romans/temple_vesta")
work("romans/wonder", ROMA)(capitol), look("structures/romans/capitoline", "romans/wonder")
work("romans/tent", ROMA)(tent_roman), look("props/romans/rome_tent", "romans/tent")
for kind, long, flags in (("long", 37, 2), ("medium", 25, 1), ("short", 13, 1)):
    work(f"romans/wall_{kind}", ROMA, long, 8.9, 3.6, flags=flags)(h.wall_piece), look(f"structures/romans/wall_{kind}", f"romans/wall_{kind}")
    work(f"romans/siege_wall_{kind}", ROMA, long)(siege_wall), look(f"structures/romans/siege_wall_{kind}", f"romans/siege_wall_{kind}")
work("romans/wall_tower", ROMA, 5.2, 14.6, 8.9, "tiles")(h.wall_tower), look("structures/romans/wall_tower", "romans/wall_tower")
work("romans/wall_gate", ROMA, 37.0, 10.9, h=8.2, w=3.9)(h.wall_gate), look("structures/romans/wall_gate", "romans/wall_gate")
