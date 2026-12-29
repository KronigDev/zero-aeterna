"""The Greek peoples: Athenians and Macedonians share most houses, Spartans build in rough stone and dark red, Seleucids in brick and tiles of blue glaze."""
import math

import grammar as g
import things as t
from grammar import Style, band, colonnade, colours, disc, door, drape, enclosure, floor, gate, greenery, ledge, mass, portico, teeth, window, windows
from kit import X, Y, Z, shade_of, vec
from works import look, work

HELLAS = Style(quoins=None, door_paint=(.42, .60, .74), shutter_paint=(.34, .52, .70), more={"capital": None})
SPARTA = Style(wall="plaster_worn", wall_tint=(.86, .77, .62), base="polygonal", base_tint=(.72, .66, .56), base_high=1.7, stone=(.76, .69, .57), roof_tint=(.66, .34, .24), pitch=.36, wood=(.34, .22, .14),
               door=("doors", 0), door_paint=(.62, .20, .14), window=("windows", 2), shutters=.75, shutter_paint=(.58, .16, .11), column=(.80, .73, .60), column_paint={"capital": (.60, .18, .12)}, frieze="triglyphs", frieze_paint=(.56, .15, .10),
               accent=(.56, .15, .10), fort="polygonal", fort_tint=(.76, .69, .58), quoins=(.74, .67, .56), emblem=1, floor=("cobble", (.70, .63, .52)))
MAKEDON = Style(wall_tint=(.94, .82, .60), base="ashlar", base_tint=(.80, .74, .64), stone=(.90, .85, .76), roof_tint=(.76, .40, .28), door=("doors", 4), door_paint=(.90, .70, .42), shutter_paint=(.72, .50, .20), order="ionic", column=(.92, .88, .80),
                frieze="palmettes", frieze_paint=(.16, .24, .40), accent=(.80, .58, .24), emblem=3, quoins=(.88, .83, .74), floor=("paving", (.84, .78, .68)))
SELEUKID = Style(wall="mudbrick", wall_tint=(.90, .74, .54), base="brick", base_tint=(.74, .52, .38), base_high=1.3, stone=(.86, .78, .64), roof_tint=(.80, .48, .33), wood=(.42, .28, .17), door=("doors", 3), door_paint=(.62, .46, .32), window=("windows", 11),
                 shutters=.3, shutter_paint=(.20, .42, .54), order="corinthian", column=(.92, .86, .74), column_paint={"capital": (.90, .76, .46)}, frieze="rosettes", frieze_paint=(.12, .38, .56), accent=(.88, .64, .24), merlon="steps", fort="brick",
                 fort_tint=(.82, .62, .46), emblem=35, floor=("brick", (.76, .60, .46)), more={"capital": (.62, .62, .34)})


# Houses ----------------------------------------------------------------------------------------------------------------------------------------

def clutter(s, st, spots):
    """Things of daily life: (kind, x, y, turn)."""
    if s.detail == 2:
        return
    for kind, x, y, turn in spots:
        with s.at(x, y, turn, .1):
            {"vases": lambda: t.vases(s, 4, 1.5, .6, forms=("amphora", "jar", "amphora", "krater")), "pots": lambda: t.vases(s, 3, 1.1, .4, forms=("amphora", "jar", "bottle")), "pithos": lambda: t.vase(s, "pithos", .85), "jar": lambda: t.vase(s, "jar"), "flowers": lambda: t.pot(s, .9),
             "barrel": lambda: t.barrel(s), "crate": lambda: t.crate(s, content="apples"), "figs": lambda: t.crate(s, content="figs"), "basket": lambda: t.basket(s), "olives": lambda: t.basket(s, content="olives"), "sacks": lambda: t.sacks(s, 4),
             "firewood": lambda: t.firewood(s, 1.8, 4), "bench": lambda: t.bench(s, 1.6), "table": lambda: t.table(s, 1.5, .8, .8), "cart": lambda: t.cart(s, wheels=True), "ladder": lambda: t.ladder(s, 3.4, .7), "oven": lambda: t.oven(s, .8),
             "well": lambda: t.well(s, .7, .7), "trough": lambda: t.trough(s, 1.7, .6, .5), "laundry": lambda: t.laundry(s, 2.6, 2.0), "garden": lambda: t.garden(s, 2.2, 1.4, 3), "millstone": lambda: t.millstone(s), "beehive": lambda: t.beehive(s),
             "hay": lambda: t.hay(s, 1.3, 1.0, .7), "logs": lambda: t.logs(s, 6, 3.0, .22), "blocks": lambda: t.blocks(s, 5, .7), "bale": lambda: t.bale(s), "timber": lambda: t.timber(s, 9, 3.2)}[kind]()


def house_court(s, st, variant=0):
    """Two storeys at the back, a low wing and a walled court with a pergola."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7, 7, -7, 6.8, "earth", (.80, .68, .52))
    x0, x1 = xs(-7, 7)
    mass(s, st, x0, x1, 1.6, 7, 7.0, roof="gable", frieze=False, floors=(3.9,), S=[door(st, 1.2 * m), window(st, 4.9 * m, 1.7), window(st, 4.6 * m, 4.7), window(st, .6 * m, 4.7)], N=windows(st, 3, 8.6, 4.7, .9, 1.2), E=[window(st, 0, 4.7)], W=[window(st, 0, 4.7), window(st, 0, 1.8, .8, .8)])
    a, b = xs(-7, -2.4)
    mass(s, st, a, b, -6.6, 1.6, 3.9, roof="gable", axis="y", skip="N", gables=(True, False), S=[window(st, 0, 1.6, awning=(2.4, 1.5, .5))], **{("E" if m > 0 else "W"): [door(st, .6, 1.7, 3.2), window(st, -2.6, 1.6, .9, 1.1)]}, **{("W" if m > 0 else "E"): [window(st, 0, 1.7)]})
    enclosure(s, st, [(-2.4, -6.4), (.6, -6.4)] if m > 0 else [(-.6, -6.4), (2.4, -6.4)], 2.7)
    enclosure(s, st, [(3.6, -6.4), (6.75, -6.4), (6.75, 1.6)] if m > 0 else [(-6.75, 1.6), (-6.75, -6.4), (-3.6, -6.4)], 2.7)
    for x in (.6, 3.6):                              # the gate of the court with a small roof
        s.use("fixed", st.stone)
        s.block(x * m - .3, x * m + .3, -6.75, -6.05, -1, 3.7, "stone", bevel=.05)
    s.use("fixed", st.roof_tint)
    lo, hi = xs(.1, 4.1)
    s.gable_roof(lo, hi, -7.0, -5.8, 3.7, .55, "x", st.roof, .3, .2, "stone", st.stone, st.wood, rafters=False)
    with s.at(4.7 * m, -1.0, 0, .1):
        t.pergola(s, 2.4, 2.3, 2.0, st.wood, True, .12)
    clutter(s, st, [("vases", 1.0 * m, .9, 0), ("table", 4.7 * m, -1.2, 10), ("bench", 4.7 * m, .5, 0), ("jar", 6.0 * m, -5.4, 0), ("flowers", -1.6 * m, -5.6, 0), ("basket", 3.3 * m, -.4, 0)])
    if s.detail < 2:
        greenery(s, 5.8 * m, -7.3, 1.3, 30, .2), greenery(s, -4.6 * m, -7.3, 1.0, 24, .1)
        s.climber(vec(6.6 * m if m > 0 else 6.6 * m, 1.45, .2), X * -m, 5.0, 4, 1.2, .35)
    drape(s, 2.8 * m, 1.52, 6.7, w=1.3, h=2.6, emblem=st.emblem)
    colours(s, st, 6.2 * m, 6.2, 7.0, 4.4, (2.4, 1.5), garrison=(-6.2 * m, 6.2, 7.0, 4.2))


def house_tower(s, st, variant=0):
    """A square tower house with a low hall in front and beside it."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7, 7, -7, 7, "earth", (.80, .68, .52))
    a, b = xs(1.0, 6.8)
    mass(s, st, a, b, .8, 6.8, 9.4, roof="hip", floors=(3.9, 6.7), frieze=False, quoins=st.stone, S=[window(st, 0, 4.6), window(st, 0, 7.2, 1.0, 1.2)], N=[window(st, 0, 4.6), window(st, 0, 7.2)], E=[window(st, 0, 7.2), window(st, 1, 4.6)], W=[window(st, 0, 7.2)])
    a, b = xs(-6.8, 1.0)
    mass(s, st, a, b, 1.2, 6.8, 4.2, roof="gable", axis="x", skip="E" if m > 0 else "W", gables=(True, False) if m > 0 else (False, True), S=[door(st, 1.6 * m, 1.9, 3.4), window(st, -1.8 * m, 1.7)], N=windows(st, 2, 4, 1.8))
    a, b = xs(1.0, 6.8)
    mass(s, st, a, b, -4.4, .8, 3.6, roof="shedS", skip="N", rise=1.2, S=[door(st, -1.2 * m, 1.7, 3.1), window(st, 1.4 * m, 1.6, .9, 1.1)], E=[window(st, 0, 1.6)] if m > 0 else (), W=() if m > 0 else [window(st, 0, 1.6)])
    # the porch in the corner
    a, b = xs(-6.8, .8)
    s.use("fixed", st.wood)
    for x in (-6.4, -2.9, .6):
        s.pole(vec(x * m, -2.2, -.4), vec(x * m, -2.2, 3.0), .2, .17, "wood")
    s.bar(vec(a, -2.2, 3.15), vec(b, -2.2, 3.15), .3, .34)
    s.use("fixed", st.roof_tint)
    s.shed_roof(a, b, -2.2, 1.2, 3.3, 4.3, "S", st.roof, .5, st.wood)
    clutter(s, st, [("vases", -4.8 * m, .4, 0), ("bench", -1.5 * m, .4, 0), ("oven", -5.2 * m, -4.6, 0), ("firewood", -2.2 * m, -5.2, 0), ("garden", 4.2 * m, -6.0, 0), ("pots", -.2 * m, -2.9, 0), ("ladder", .2 * m, -.6, 90 * m)])
    if s.detail < 2:
        greenery(s, -6.6 * m, -2.8, 1.2, 26, .3), s.climber(vec(3.4 * m, .68, 4.4), X, 4.2, 3, 1.4, .3)
    drape(s, 5.6 * m, .72, 8.9, w=1.3, h=3.0, emblem=st.emblem)
    colours(s, st, 3.9 * m, 3.8, 10.6, 3.6, (2.4, 1.5), garrison=(-6.2 * m, 6.0, 4.4, 4.0))


def house_gallery(s, st, variant=0):
    """A long house with a wooden gallery in front of the upper storey."""
    m = -1 if variant % 2 else 1
    floor(s, -7.2, 7.2, -6.6, 6.8, "earth", (.80, .68, .52))
    mass(s, st, -7, 7, -.6, 6.6, 7.4, roof="gable", axis="x", floors=(), S=[door(st, -3.4 * m, 2.0, 3.5), window(st, .4 * m, 1.7), window(st, 4.4 * m, 1.7, awning=(2.4, 1.6, .5)), door(st, 0, 1.6, 3.0, 4.1, steps=0), window(st, -4.4 * m, 4.8), window(st, 4.4 * m, 4.8)],
         N=windows(st, 4, 10, 4.8), E=[window(st, 1.4, 4.8), window(st, -1.4, 4.8)], W=[window(st, 1.4, 4.8), window(st, -1.4, 1.8)])
    g.balcony(s, st, -6.8, 6.8, -3.2, -.6, 4.05, posts=0.0, roof=6.7)
    s.use("fixed", st.roof_tint)
    s.shed_roof(-6.9, 6.9, -3.2, -.6, 6.75, 7.5, "S", st.roof, .5, st.wood)
    enclosure(s, st, [(-6.8 * m, -6.2), (-1.6 * m, -6.2)] if m > 0 else [(1.6, -6.2), (6.8, -6.2)], 1.7, coping="stone")
    clutter(s, st, [("vases", -.9 * m, -1.7, 0), ("bench", 2.2 * m, -1.3, 0), ("barrel", 6.0 * m, -1.7, 0), ("crate", 4.6 * m, -4.6, 20), ("sacks", 2.4 * m, -4.8, 0), ("garden", -4.4 * m, -4.7, 0), ("flowers", -5.7 * m, -2.6, 0), ("flowers", 1.2 * m, -3.6, 0)])
    with s.at(-5.0 * m, -2.9, 0, 4.15, .7):
        t.pot(s)
    if s.detail < 2:
        greenery(s, -6.6 * m, -6.9, 1.0, 26, .2), greenery(s, 6.8 * m, -3.8, 1.3, 30, .3)
    drape(s, 2.6 * m, -3.3, 5.35, w=1.5, h=1.9, emblem=st.emblem, rod=False)
    colours(s, st, 6.2 * m, 5.8, 7.6, 4.2, (2.4, 1.5), garrison=(-6.2 * m, 5.8, 7.6, 4.0))


def house_peristyle(s, st, variant=0):
    """A small town house around a court with columns."""
    m = -1 if variant % 2 else 1
    floor(s, -7.4, 7.4, -7.4, 7.4, *st.floor)
    mass(s, st, -7.2, 7.2, 2.6, 7.2, 6.6, roof="gable", axis="x", frieze=True, S=[door(st, 0, 2.0, 3.5), window(st, -4.4, 1.7), window(st, 4.4, 1.7)], N=windows(st, 4, 10, 4.0), E=[window(st, 0, 4.0)], W=[window(st, 0, 4.0)])
    for k in (-1, 1):
        a, b = sorted((k * 7.2, k * 3.7))
        mass(s, st, a, b, -7.0, 2.6, 4.2, roof="shed" + ("E" if k < 0 else "W"), rise=1.3, skip="N", S=[window(st, 0, 1.8)], **{("E" if k < 0 else "W"): [door(st, -.4, 1.6, 3.1), window(st, -4.2, 1.7, .9, 1.1)]}, **{("W" if k < 0 else "E"): windows(st, 2, 4.4, 1.9)})
    enclosure(s, st, [(-3.7, -6.7), (-1.5, -6.7)], 3.4), enclosure(s, st, [(1.5, -6.7), (3.7, -6.7)], 3.4)
    colonnade(s, st, (-1.3, -6.7), (1.3, -6.7), 2, 3.7, .1, .3)
    s.use("fixed", st.roof_tint)
    s.gable_roof(-1.9, 1.9, -7.4, -5.9, 4.6, .9, "y", st.roof, .3, .2, "stone", st.frieze_paint, st.wood, rafters=False, cornice=st.stone)
    portico(s, st, -3.7, 3.7, .6, 2.6, 3.6, 4, r=.26, side=None, rise=.7)
    with s.at(0, -2.6, 0, .1):
        t.pool(s, 2.0, 1.7, rim=.2, high=.3)
    clutter(s, st, [("flowers", -2.6, -5.2, 0), ("flowers", 2.6, -5.2, 0), ("vases", 2.6, .1, 0), ("bench", -2.5, -.2, 0)])
    drape(s, 5.4 * m, -7.05, 4.0, w=1.3, h=2.5, emblem=st.emblem), drape(s, -5.4 * m, -7.05, 4.0, w=1.3, h=2.5, emblem=st.emblem)
    colours(s, st, 6.4 * m, 6.4, 6.8, 4.2, (2.4, 1.5), garrison=(-6.4 * m, 6.4, 6.8, 4.0))

# Economy ------------------------------------------------------------------------------------------------------------------------------------------

def posts(s, st, x0, x1, y, h, n, r=.2, z=0.0):
    """Wooden posts with a beam."""
    s.use("fixed", st.wood)
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        s.pole(vec(x, y, z - .4), vec(x, y, z + h), r, r * .9, "wood")
        if s.detail == 0:
            for k in (-1, 1):
                if x0 - .1 <= x + k * .8 <= x1 + .1:
                    s.bar(vec(x + k * .08, y, z + h - .95), vec(x + k * .85, y, z + h - .05), .13, .15)
    s.bar(vec(x0 - .3, y, z + h + .16), vec(x1 + .3, y, z + h + .16), .3, .34)


def storehouse(s, st):
    floor(s, -7.3, 7.3, -7.6, 7.6, "earth", (.78, .67, .52))
    mass(s, st, -3.4, 6.8, -.6, 7.2, 5.4, roof="gable", axis="x", S=[gate(st, -.4, 3.8, 4.4, frame="wood", wood=st.wood), window(st, 3.7, 2.4, 1.0, 1.0, shut=1)], E=[window(st, 0, 3.0, 1.0, 1.0)], N=windows(st, 3, 6.5, 3.0, 1.0, 1.0), floors=(), frieze=False, quoins=st.stone)
    s.use("fixed", st.wood)                          # leaves of the gate, open
    for x, a in ((-.65, 205), (3.2, -25)):
        with s.here(x, -.75, .05, a):
            s.block(0, 1.85, -.08, .08, 0, 4.2, "planks", "TBNESW")
            for z in (.8, 3.4):
                s.bar(vec(.1, -.12, z), vec(1.75, -.12, z), .1, .22, up=Z)
    for x, h in ((-6.6, 3.7), (-3.9, 4.6)):
        with s.here(x, 0, 0, 90): posts(s, st, -6.5, 6.5, 0, h, 4)
    s.use("fixed", st.roof_tint)
    s.shed_roof(-6.9, -3.6, -6.8, 6.8, 4.1, 5.2, "W", st.roof, .5, st.wood)
    if s.detail < 2:
        for y, k in ((-4.6, 8), (.2, 10), (4.4, 9)):
            with s.at(-5.2, y, 90, .1):
                t.logs(s, k, 2.3, .26)
        with s.at(1.2, -5.0, 12): t.blocks(s, 8, .9, st.stone)
        with s.at(5.2, -5.6, -8): t.ingots(s, 14)
        with s.at(5.6, -3.0, 80): t.timber(s, 14, 2.6)
        with s.at(3.4, -2.6): t.sacks(s, 5)
        with s.at(-2.0, -1.6): t.vases(s, 4, 1.4, .5, forms=("amphora", "jar", "amphora"))
        with s.at(-1.7, -5.8, 30): t.crate(s, content="olives")
        with s.at(3.3, -6.8, -20): t.barrel(s)
        s.use("fixed", st.wood)                      # a beam with a rope over the gate
        s.bar(vec(1.3, .4, 5.6), vec(1.3, -2.6, 5.75), .24, .28)
        s.use("fixed", (.72, .60, .42))
        s.pole(vec(1.3, -2.4, 5.6), vec(1.3, -2.4, 3.0), .05, .05, "rope", 5)
        with s.at(1.3, -2.4, 10, 1.9, .8): t.bale(s, tint=(.82, .72, .54))
        greenery(s, 7.2, 7.4, 1.2), greenery(s, 7.4, -1.0, 1.0)
    drape(s, 4.9, -.72, 5.2, w=1.4, h=2.6, emblem=st.emblem)
    colours(s, st, 6.2, 3.3, 7.0, 4.0, (2.6, 1.6), garrison=(-2.8, 3.3, 7.0, 4.0))


def farmstead(s, st):
    floor(s, -8.8, 8.8, -6.3, 6.3, "earth", (.80, .67, .50))
    mass(s, st, -8.4, -.6, -3.4, 6.0, 5.2, roof="gable", axis="y", gables=(True, True), S=[gate(st, 0, 3.6, 4.2, frame="wood", wood=st.wood)], W=windows(st, 2, 5, 2.6, .9, .9), E=[door(st, -2.4, 1.6, 3.2)], holes=(dict(z=.5, w=1.1, h=1.1, look=("dark", 0), wood=st.wood), None), quoins=st.stone)
    mass(s, st, -.6, 8.4, 1.0, 6.0, 3.9, roof="gable", axis="x", gables=(False, True), skip="W", S=[door(st, -2.0, 1.7, 3.2), window(st, .8, 1.7), window(st, 3.0, 1.7)], N=windows(st, 3, 6, 1.7), E=[window(st, 0, 1.7)])
    posts(s, st, .2, 8.0, -1.6, 2.8, 4)
    s.use("fixed", st.roof_tint)
    s.shed_roof(0.0, 8.2, -1.6, 1.0, 3.1, 4.0, "S", st.roof, .4, st.wood)
    if s.detail < 2:
        with s.at(-7.0, -5.0, 10): t.hay(s, 1.6, 1.1, .9)
        with s.at(6.8, -4.4): t.haystack(s, 1.2, 2.5)
        with s.at(3.0, -4.6, 60): t.cart(s, st.wood)
        with s.at(-1.0, -4.9): t.sacks(s, 5)
        with s.at(5.6, -.6): t.trough(s, 1.8, .6, .5)
        with s.at(1.3, -.3): t.vases(s, 3, 1.2, .4, forms=("amphora", "jar"))
        with s.at(3.3, -.4): t.straw_bundles(s, 5)
        with s.at(-3.0, -4.4, 20): t.barrel(s)
        with s.at(8.2, -1.6): t.beehive(s)
        with s.at(8.3, -.2): t.beehive(s)
        greenery(s, -8.9, -3.6, 1.1), greenery(s, 8.8, 4.4, 1.3, 30, .3), greenery(s, .4, 6.5, 1.0)
        with s.at(-4.5, -3.55, 0, 5.8, .7): t.hay(s, 1.2, .5, .6)
    drape(s, -1.5, -3.52, 5.2, w=1.3, h=2.5, emblem=st.emblem), drape(s, -7.5, -3.52, 5.2, w=1.3, h=2.5, emblem=st.emblem)
    colours(s, st, 7.4, 3.5, 5.0, 3.8, (2.4, 1.5), garrison=(-4.5, 5.4, 6.6, 3.8))


def corral(s, st, wall=True):
    floor(s, -8.7, 8.7, -8.2, 8.2, "earth", (.74, .62, .46), ragged=.7)
    if wall:
        enclosure(s, st, [(-2.2, -7.9), (-8.5, -7.9), (-8.5, 7.9), (8.5, 7.9), (8.5, -7.9), (2.2, -7.9)][::-1], 1.9, .5, st.base, st.base_tint, None, base=False)
        for x in (-2.2, 2.2):
            s.use("fixed", st.stone)
            s.block(x - .4, x + .4, -8.3, -7.5, -1, 3.0, "stone", bevel=.06)
    else:
        t.fence(s, (-8.4, -7.8), (-2.2, -7.8), 2.2, st.wood), t.fence(s, (2.2, -7.8), (8.4, -7.8), 2.2, st.wood), t.fence(s, (8.4, -7.8), (8.4, 7.8), 2.2, st.wood), t.fence(s, (-8.4, 7.8), (-8.4, -7.8), 2.2, st.wood), t.fence(s, (8.4, 7.8), (-8.4, 7.8), 2.2, st.wood)
    s.use("fixed", st.wood)                          # the gate of bars, half open
    with s.here(-1.8, -7.9, .2, 35):
        for z in (.4, 1.0, 1.6):
            s.bar(vec(0, 0, z), vec(3.4, 0, z), .12, .2, up=Z)
        for x in (.1, 1.7, 3.3):
            s.bar(vec(x, 0, .1), vec(x, 0, 2.0), .14, .14)
        s.bar(vec(.1, .02, .3), vec(3.3, .02, 1.8), .10, .16, up=Z)
    posts(s, st, -7.6, 1.2, 3.2, 3.6, 4)
    s.use("fixed", st.roof_tint)
    s.shed_roof(-8.2, 1.8, 3.2, 7.7, 3.9, 5.2, "S", st.roof, .6, st.wood)
    s.use("fixed", st.wall_tint)
    s.wall((-8.1, 7.6), (-8.1, 3.4), -.5, 4.0, st.wall, back=.3), s.wall((1.7, 3.4), (1.7, 7.6), -.5, 4.0, st.wall, back=.3), s.wall((1.8, 7.7), (-8.2, 7.7), -.5, 5.2, st.wall, back=.3)
    mass(s, st, 3.6, 8.2, 3.2, 7.6, 4.2, roof="gable", axis="y", S=[door(st, 0, 1.7, 3.2)], W=[window(st, 0, 1.8, .9, .9)], E=[window(st, 0, 1.8, .9, .9)])
    if s.detail < 2:
        for x in (-6.2, -3.2, -.4):
            with s.at(x, 6.6, s.chance(-8, 8)): t.hay(s, 1.4, .8, .7)
        with s.at(-5.0, 1.0): t.trough(s, 2.4, .7, .55, st.stone)
        with s.at(5.4, -1.0, 90): t.trough(s, 2.2, .7, .5, st.wood, "grain", "planks")
        with s.at(-6.6, -5.4): t.haystack(s, 1.1, 2.3)
        with s.at(6.6, -5.6, 12): t.hay(s, 1.4, 1.0, .8)
        with s.at(2.6, 5.6): t.sacks(s, 3)
        greenery(s, 9.0, 8.4, 1.2), greenery(s, -9.0, -2.0, 1.0)
    drape(s, 7.4, 3.08, 4.4, w=1.2, h=2.4, emblem=st.emblem, rod=True)
    colours(s, st, -2.2, -7.9, 3.0, 4.6, (2.6, 1.6), garrison=(2.2, -7.9, 3.0, 4.6))


def forge(s, st):
    floor(s, -10.6, 10.6, -10.6, 10.6, st.floor[0], st.floor[1])
    # the house of the smith
    mass(s, st, -10.2, 10.2, 3.4, 10.2, 5.8, roof="gable", axis="x", frieze=bool(st.frieze), quoins=st.stone, S=[door(st, 6.6, 1.9, 3.5), window(st, 8.8, 2.0, .9, 1.2), door(st, -7.6, 1.9, 3.5)], N=windows(st, 5, 16, 2.6), E=[window(st, 0, 2.4)], W=[window(st, 0, 2.4)])
    # the workshop: an open hall
    for y, h in ((-6.6, 4.3), (-1.6, 5.3)):
        for x in (-9.4, -3.2, 3.2):
            if st.order == "wood":
                s.use("fixed", st.wood), s.pole(vec(x, y, -.3), vec(x, y, h), .24, .22, "wood")
            else:
                s.column(vec(x, y, .1), h - .1, .36, "tuscan", st.column, st.column_paint)
        s.use("fixed", st.wood)
        s.bar(vec(-9.9, y, h + .2), vec(3.7, y, h + .2), .36, .4)
    s.use("fixed", st.roof_tint)
    s.shed_roof(-10.2, 4.0, -7.0, 3.4, 4.7, 7.0, "S", st.roof, .6, st.wood)
    s.use("fixed", st.wall_tint)
    s.wall((-10.0, 3.4), (-10.0, -3.0), -.6, 5.4, st.wall, back=.4)
    with s.at(-6.8, .8, 0, .1, 1.05): t.hearth(s, 2.2, 1.7, .9, st.base_tint, 5.2, st.base)
    with s.at(-1.6, 1.0, 0, .1, .95): t.hearth(s, 2.0, 1.6, .9, st.base_tint, 5.6, st.base)
    if s.detail < 2:
        for x, y, a in ((-6.6, -3.2, 20), (-1.4, -2.8, -15), (.9, -5.0, 60)):
            with s.at(x, y, a, .1): t.anvil(s)
        with s.at(-9.0, -1.0, 90, .1): t.bellows(s)
        with s.at(6.4, -1.4, -10, .1): t.grindstone(s)
        with s.at(2.4, 2.4, 0, .1): t.spear_rack(s, 2.2, 7, 2, (st.emblem, 5))
        with s.at(8.6, -7.2, -90, .1): t.spear_rack(s, 2.8, 9, 3, (st.emblem, 8, st.emblem))
        for y in (-3.4, -1.0, 1.2):
            with s.at(8.8, y, -90, .1): t.armour_stand(s)
        with s.at(5.2, -8.6, 10, .1): t.ingots(s, 14)
        with s.at(-8.6, -8.8, 0, .1): t.trough(s, 1.9, .7, .6, st.stone)
        with s.at(-4.2, -8.8, 12, .1): t.firewood(s, 2.2, 5)
        with s.at(.8, -8.8, -10, .1): t.crate(s, content="grain")
        with s.at(2.2, -9.2, 25, .1): t.barrel(s)
        for i, x in enumerate((-4.6, 0, 2.6)):
            with s.here(x, 3.3, 4.6): s.here, t.shield(s, "round", st.emblem if i != 1 else 5, r=1.0)
        s.use("fixed", (.12, .11, .11))
        s.lathe(vec(-9.0, -5.0, .1), [(1.1, 0), (.8, .5), (.05, .9)], "rock_sharp", s.segments(9, 6))
        greenery(s, 10.6, 9.6, 1.4, 30), greenery(s, 10.8, 3.0, 1.0, 24, .3)
    drape(s, 4.6, 3.28, 5.0, w=1.4, h=2.9, emblem=st.emblem)
    colours(s, st, 9.4, 6.8, 7.4, 4.4, (2.8, 1.7), garrison=(-9.4, 6.8, 7.4, 4.4))


def fountain_house(s, st, x, y):
    with s.at(x, y, 0, .1): t.fountain(s, 1.5, st.stone)


def market(s, st, storeys=1):
    floor(s, -16, 16, -14, 14, *st.floor)
    # the hall behind
    mass(s, st, -15.6, 15.6, 9.4, 13.6, 6.6, roof=None, S=[door(st, c, 2.0, 3.6) for c in (-12, -6, 0, 6, 12)], N=windows(st, 7, 26, 3.6), E=[window(st, 0, 3.4)], W=[window(st, 0, 3.4)], quoins=st.stone)
    portico(s, st, -15.6, 15.6, 5.2, 9.4, 5.9, 11, r=.42, side=0, roof=None)
    s.use("fixed", st.roof_tint)
    s.gable_roof(-15.8, 15.8, 4.9, 13.7, 7.4, 2.4, "x", st.roof, .55, .4, st.wall, st.wall_tint, st.wood)
    # shops at the sides
    for k in (-1, 1):
        a, b = sorted((k * 15.6, k * 11.2))
        mass(s, st, a, b, -8.6, 4.6, 4.4, roof="shed" + ("E" if k < 0 else "W"), rise=1.5, S=[window(st, 0, 1.8)], N=(), **{("E" if k < 0 else "W"): [door(st, 2.6, 1.8, 3.3), dict(window(st, -.9, 1.5, 2.6, 1.9), look=("dark", 0), shut=0, awning=(4.2, 2.4, 1.0)), dict(window(st, -5.0, 1.5, 2.4, 1.9), look=("dark", 0), shut=0, awning=(3.6, 2.2, 1.0, ("fixed", (.86, .78, .62))))]}, **{("W" if k < 0 else "E"): windows(st, 3, 8, 2.2)})
    cloths = ["player", (.90, .78, .50), "player", (.62, .30, .22), "player"]
    goods = [("fruit", "apples", "grain", "olives"), ("fish", "olives", "fish", "figs"), ("grain", "grain", "figs", "apples"), ("oranges", "fruit", "apples", "figs"), ("figs", "olives", "grain", "fruit")]
    for i, (x, y, a) in enumerate(((-6.6, -9.4, 8), (.2, -10.6, -4), (6.8, -9.2, -10), (-6.0, -2.6, 175), (6.2, -2.4, 190))):
        with s.at(x, y, a, .1, 1.12): t.stall(s, 3.0, 2.0, 2.7, cloths[i], goods=goods[i], wood=st.wood)
    fountain_house(s, st, 0, -3.2)
    if s.detail < 2:
        with s.at(-11.4, -11.6, 40, .1): t.cart(s, st.wood, load="hay")
        with s.at(11.6, -11.8, -30, .1): t.cart(s, st.wood, load="sacks")
        with s.at(-3.0, 2.6, 0, .1): t.vases(s, 7, 2.6, .8, forms=("amphora", "jar", "krater", "amphora"))
        with s.at(3.4, 2.8, 0, .1): t.sacks(s, 6)
        with s.at(9.4, 1.8, 10, .1): t.bale(s)
        with s.at(9.6, .2, 20, .1): t.bale(s, tint=(.70, .30, .24))
        with s.at(-9.6, 1.0, 5, .1): t.crate(s, content="oranges")
        with s.at(-9.4, 2.6, 15, .1): t.barrel(s)
        with s.here(-3.8, -6.6, .1, 200): t.statue(s, t.ORATOR, "idle.civil", high=2.2, tint=t.BRONZE, strip="bronze", base=st.stone)
        with s.at(-13.4, -10.6, 0, .1): t.pot(s, 1.2)
        with s.at(13.4, -10.0, 0, .1): t.pot(s, 1.2)
        greenery(s, 15.8, 12.8, 1.4), greenery(s, -15.9, 11.5, 1.2)
    for x in (-15.2, 15.2):
        s.flag(vec(x, -10.4, 0), 9.0, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.11)
    drape(s, -3.0, 9.28, 5.6, w=1.4, h=2.8, emblem=st.emblem), drape(s, 3.0, 9.28, 5.6, w=1.4, h=2.8, emblem=st.emblem)
    colours(s, st, 14.8, 9.3, 9.6, 4.6, (3.0, 1.8), garrison=(-14.8, 9.3, 9.6, 4.6))


# Soldiers --------------------------------------------------------------------------------------------------------------------------------------------

def shields_on(s, st, spots, r=1.0):
    if s.detail < 2:
        for i, (x, y, z, a) in enumerate(spots):
            with s.here(x, y, z, a): t.shield(s, "round", st.emblem if i % 2 == 0 else st.more.get("second", 5), r=r)


def barracks(s, st, storeys=2, order=None):
    """A drill ground between wings, the main house at the back, a gate with a gable in front."""
    floor(s, -12.3, 12.3, -12.3, 12.3, "earth", (.80, .68, .50))
    mass(s, st, -12, 12, 5.6, 12, 8.4 if storeys == 2 else 5.4, roof="gable", axis="x", frieze=True, floors=(4.4,) if storeys == 2 else (), quoins=st.stone, S=[door(st, 0, 2.2, 3.8)] + [door(st, c, 1.8, 3.4) for c in (-8, 8)] + [window(st, c, 1.9) for c in (-4.4, 4.4)] + (windows(st, 7, 21, 5.4, 1.0, 1.4) if storeys == 2 else []),
         N=windows(st, 7, 20, 5.2 if storeys == 2 else 2.4), E=windows(st, 2, 3, 2.2) + (windows(st, 2, 3, 5.4) if storeys == 2 else []), W=windows(st, 2, 3, 2.2) + (windows(st, 2, 3, 5.4) if storeys == 2 else []))
    portico(s, st, -7.6, 7.6, 3.0, 5.6, 4.1, 6, r=.30, side=None, rise=.8, order=order)
    for k in (-1, 1):
        a, b = sorted((k * 12, k * 8.0))
        side, other = ("E", "W") if k < 0 else ("W", "E")
        mass(s, st, a, b, -11.6, 5.6, 4.4, roof="shed" + side, rise=1.5, skip="N", S=[window(st, 0, 2.0)], **{side: [door(st, c, 1.7, 3.3) for c in (-6, -1, 4.6)] + [window(st, c, 2.0, .9, 1.1) for c in (-3.5, 1.7)]}, **{other: windows(st, 4, 12, 2.4, .8, 1.0)})
    for k in (-1, 1):
        a, b = sorted((k * 8.0, k * 2.6))
        enclosure(s, st, [(a, -11.2), (b, -11.2)], 3.6)
    # the gate
    for x in (-2.4, 2.4):
        s.use("fixed", st.stone)
        s.block(x - .55, x + .55, -12.0, -10.4, -1, 4.9, st.fort if st.fort != "brick" else "stone", bevel=.06)
    s.use("fixed", st.stone)
    s.beam_course((-2.9, -11.2), (2.9, -11.2), 4.9, 1.6, g.beams(st, .8))
    g.pediment_roof(s, st, -3.1, 3.1, -12.1, -10.3, 5.96, 1.2, back=True)
    if s.detail < 2:
        for x, y, a in ((-4.0, -6.8, 0), (0, -7.4, 0), (4.0, -6.8, 0)):
            with s.at(x, y, a): t.dummy(s)
        with s.at(-5.8, 1.6, 0): t.spear_rack(s, 2.6, 8, 3, (st.emblem, 5, st.emblem))
        with s.at(5.8, 1.6, 0): t.spear_rack(s, 2.6, 8, 3, (5, st.emblem, 8))
        with s.at(-6.8, -9.4, 90): t.bench(s, 2.0)
        with s.at(6.8, -9.4, 90): t.bench(s, 2.0)
        with s.at(6.8, -4.6): t.barrel(s)
        with s.at(-7.0, -4.4): t.vases(s, 3, 1.2, .5, forms=("amphora",))
        with s.at(-2.2, 1.8): t.armour_stand(s)
        with s.at(2.2, 1.8): t.armour_stand(s)
        with s.here(0, -1.6, .05, 0): t.statue(s, t.WARRIOR, "idle.spear", high=2.0, tint=t.BRONZE, strip="bronze", base=st.stone)
        greenery(s, 12.4, 4.0, 1.2), greenery(s, -12.4, -8, 1.2), greenery(s, 5.6, -11.9, 1.0), greenery(s, -5.6, -11.9, 1.0, 24, .3)
    shields_on(s, st, [(-2.4, -12.1, 3.4, 0), (2.4, -12.1, 3.4, 0), (-10, -11.75, 4.6, 0), (10, -11.75, 4.6, 0)])
    drape(s, -2.6, 5.5, 8.0, w=1.5, h=2.4, emblem=st.emblem), drape(s, 2.6, 5.5, 8.0, w=1.5, h=2.4, emblem=st.emblem)
    colours(s, st, 11.0, 8.8, 9.4, 5.0, (3.2, 1.9), garrison=(-11.0, 8.8, 9.4, 5.0))


def archery(s, st):
    """The shooting ground: a hall for the archers in front, targets at the far end."""
    floor(s, -13.2, 13.2, -12.2, 12.2, "turf", (.62, .66, .38), ragged=.6)
    enclosure(s, st, [(12.8, -7.0), (12.8, 11.8), (-12.8, 11.8), (-12.8, -7.0)], 2.6)
    s.use("fixed", (.80, .68, .48))
    s.poly([vec(-9.5, -6, .14), vec(9.5, -6, .14), vec(9.5, 9.4, .14), vec(-9.5, 9.4, .14)], "earth")
    # the hall with its back to the visitor
    mass(s, st, -12.6, -4.0, -11.8, -6.4, 5.0, roof="hip", quoins=st.stone, frieze=False, S=[door(st, 1.6, 1.9, 3.5), window(st, -2.2, 2.0)], W=[window(st, 0, 2.0)], N=[door(st, 0, 1.8, 3.4)], E=[window(st, 0, 2.0)])
    portico(s, st, -3.6, 12.6, -11.6, -6.6, 4.4, 7, r=.32, side=1, rise=None, roof=None)
    colonnade(s, st, (-3.2, -6.9), (12.2, -6.9), 7, 4.05, .35, .32, ends=(False, False))
    s.use("fixed", st.roof_tint)
    s.hip_roof(-3.9, 12.9, -11.9, -6.3, 5.4, 1.7, st.roof, .4, wood=st.wood)
    for i, x in enumerate((-8.4, -2.8, 2.8, 8.4)):
        with s.at(x, 9.0, s.chance(-4, 4), .1, 1.1): t.butt(s, .85)
    if s.detail < 2:
        for x in (-5.6, 5.6):
            with s.at(x, 6.0, 0, .1): t.dummy(s)
        for x in (-1.0, 3.0, 7.0):
            with s.at(x, -5.2, 0, .1): t.barrel(s, .32, .8, st.wood)
            s.use("fixed", (.86, .78, .62))
            for i in range(9):
                a, q = s.chance(0, 6.3), s.chance(0, .32)
                s.bar(vec(x + math.cos(a) * q, -5.2 + math.sin(a) * q, .6), vec(x + math.cos(a) * q * 2, -5.2 + math.sin(a) * q * 2, 2.5), .05, .05)
        with s.at(-11.4, -1.0, 90, .1): t.spear_rack(s, 2.4, 6, 2, (st.emblem, 5))
        with s.at(11.4, -1.0, -90, .1): t.bench(s, 2.2)
        with s.at(11.4, 4.0, -90, .1): t.bench(s, 2.2)
        with s.at(10.6, -9.6, 0, .35): t.table(s, 1.8, .8, .8)
        with s.at(5.4, -9.6, 0, .35): t.crate(s)
        with s.at(-11.2, 9.6, 0, .1): t.hay(s, 1.3, 1.0, .8)
        greenery(s, 13.2, 11.0, 1.3), greenery(s, -13.3, 2.0, 1.1), greenery(s, -12.9, -6.2, 1.1, 26, .4)
        s.climber(vec(-13.1, 6.0, 0), Y, 2.6, 4, 1.4, .3)
    drape(s, -5.2, -11.92, 4.8, w=1.4, h=2.8, emblem=st.emblem), drape(s, -11.4, -11.92, 4.8, w=1.4, h=2.8, emblem=st.emblem)
    colours(s, st, -8.3, -9.1, 6.0, 5.4, (3.0, 1.8), garrison=(12.4, 11.4, 2.6, 5.0))


def stable(s, st):
    """Boxes around a yard."""
    floor(s, -12.3, 12.3, -12.3, 12.3, "earth", (.78, .65, .48))
    box = lambda c: [dict(door(st, c, 2.3, 3.5), look=("dark", 0), steps=0, z=.1)]
    mass(s, st, -12, 12, 5.4, 12, 5.2, roof="gable", axis="x", quoins=st.stone, S=sum((box(c) for c in (-5.2, -1.7, 1.8, 5.3)), []), N=windows(st, 6, 18, 3.0, .9, .9), E=[window(st, 0, 2.6)], W=[window(st, 0, 2.6)], holes=(dict(z=.5, w=1.2, h=1.0, look=("dark", 0)), dict(z=.5, w=1.2, h=1.0, look=("dark", 0))))
    for k in (-1, 1):
        a, b = sorted((k * 12, k * 7.0))
        side, other = ("E", "W") if k < 0 else ("W", "E")
        mass(s, st, a, b, -11.8, 5.4, 4.8, roof="gable", axis="y", gables=(True, False), skip="N", S=[window(st, 0, 2.2, 1.2, 1.3)], holes=(dict(z=.4, w=1.1, h=.9, look=("dark", 0)), None), **{side: sum((box(c) for c in (-6.0, -2.4, 1.2, 4.8)), [])}, **{other: windows(st, 4, 12, 2.8, .9, .9)})
    s.use("fixed", shade_of(st.wood, 1.15))          # the lower halves of the doors
    if s.detail < 2:
        for x in (-5.2, -1.7, 1.8, 5.3):
            s.block(x - 1.1, x + 1.1, 5.22, 5.34, .15, 1.9, "planks", "TNESW")
            s.bar(vec(x - 1.0, 5.18, .4), vec(x + 1.0, 5.18, 1.7), .08, .2, up=Z)
        for k in (-1, 1):
            for y in (-9.2, -5.6, -2.0, 1.6):
                s.block(k * 6.82 - .07, k * 6.82 + .07, y - 1.1, y + 1.1, .15, 1.9, "planks", "TNESW")
        with s.at(0, -2.0, 0): t.trough(s, 3.0, .8, .6, st.stone)
        with s.at(-4.6, 3.4, 5): t.hay(s, 1.5, 1.0, .8)
        with s.at(4.4, 3.2, -10): t.hay(s, 1.3, .9, .7)
        with s.at(3.4, -8.4, 60): t.cart(s, st.wood)
        with s.at(-4.4, -9.4): t.haystack(s, 1.2, 2.6)
        with s.at(5.6, -11.0, 0): t.sacks(s, 4)
        with s.at(0, 3.6): t.barrel(s)
        s.use("fixed", st.wood)                      # rails to tie the horses to
        for x in (-3.6, 3.6):
            s.bar(vec(x, -5.2, 0), vec(x, -5.2, 2.0), .2, .2), s.bar(vec(x, -3.2, 0), vec(x, -3.2, 2.0), .2, .2), s.bar(vec(x, -5.5, 1.8), vec(x, -2.9, 1.8), .16, .16)
        greenery(s, 12.5, 9.0, 1.3), greenery(s, -12.5, -10.0, 1.1, 26, .3)
    enclosure(s, st, [(-7, -11.4), (-2.4, -11.4)], 2.2, coping="stone"), enclosure(s, st, [(2.4, -11.4), (7, -11.4)], 2.2, coping="stone")
    for x in (-2.4, 2.4):
        s.use("fixed", st.stone)
        s.block(x - .42, x + .42, -11.9, -10.9, -1, 3.4, "stone", bevel=.06)
        s.ball(vec(x, -11.4, 3.8), .42, "stone")
    for x in (-11.2, -7.8, 7.8, 11.2):
        drape(s, x, -11.95, 4.7, w=1.1, h=2.6, emblem=5)
    colours(s, st, 9.5, 8.7, 7.2, 4.6, (3.0, 1.8), garrison=(-9.5, 8.7, 7.2, 4.6))


def engine_frame(s, st, size=1.0):
    """A half built stone thrower."""
    w = (.66, .48, .30)
    s.use("fixed", w)
    for x in (-1.3, 1.3):
        s.bar(vec(x, -3.0, .95), vec(x, 3.0, .95), .34, .42)
        s.bar(vec(x, -.6, .95), vec(x, -.6, 4.4), .32, .34), s.bar(vec(x, .6, .95), vec(x, .6, 4.4), .32, .34)
        s.bar(vec(x, -2.6, 1.1), vec(x, -.7, 3.6), .22, .26)
    for y in (-2.8, 0, 2.8):
        s.bar(vec(-1.5, y, .95), vec(1.5, y, .95), .3, .34)
    for z in (1.9, 4.4):
        s.bar(vec(-1.9, 0, z), vec(1.9, 0, z), 1.3, .3, up=Z)
    s.bar(vec(0, -.2, 2.2), vec(0, 3.6, 5.6), .3, .34)
    s.use("fixed", (.84, .74, .54))
    for x in (-.55, .55):
        s.pole(vec(x, 0, 1.9), vec(x, 0, 4.4), .3, .3, "rope", s.segments(8, 5, 4))
    for x in (-1.75, 1.75):
        for y in (-2.0, 2.0):
            with s.here(x, y, 0): t.wheel(s, .95, 8, w)


def arsenal(s, st):
    floor(s, -14.8, 14.8, -14.8, 14.8, "earth", (.76, .65, .50))
    # the great hall with an open front
    mass(s, st, -14.2, 1.6, -4.0, 14.2, 8.0, roof=None, quoins=st.stone, S=[gate(st, -3.8, 5.2, 6.6), gate(st, 3.8, 5.2, 6.6)], W=windows(st, 4, 13, 4.4, 1.2, 1.6), N=windows(st, 3, 9, 4.4, 1.2, 1.6), E=[door(st, -5.4, 2.0, 3.6), window(st, 2, 4.4, 1.2, 1.6)], frieze=True)
    s.use("fixed", st.roof_tint)
    s.gable_roof(-14.2, 1.6, -4.0, 14.2, 8.0, 3.4, "y", st.roof, .7, .7, st.wall, st.wall_tint, st.wood, holes=(dict(z=.6, w=1.8, h=1.5, look=("windows", 8)), None))
    # smithy and store at the side
    mass(s, st, 1.6, 14.2, 5.6, 14.2, 5.2, roof="gable", axis="x", gables=(False, True), skip="W", quoins=st.stone, S=[gate(st, 1.6, 4.0, 4.2, frame="wood", wood=st.wood), window(st, -3.4, 2.2)], N=windows(st, 3, 8, 2.6), E=windows(st, 2, 4, 2.4))
    posts(s, st, 3.0, 13.8, .6, 4.0, 4)
    s.use("fixed", st.roof_tint)
    s.shed_roof(2.4, 14.2, .6, 5.6, 4.3, 5.8, "S", st.roof, .5, st.wood)
    with s.here(-10.0, -9.6, .1, 8): engine_frame(s, st)
    with s.at(3.4, -9.2, -90, .1, 1.1): t.crane(s, 6.0, 3.6, st.wood)
    if s.detail < 2:
        with s.at(11.0, -11.6, 4, .1): t.timber(s, 18, 3.6)
        with s.at(11.4, -7.2, -4, .1): t.logs(s, 9, 3.6, .28, peeled=True)
        for i, (x, y) in enumerate(((13.2, -2.6), (13.2, -1.8), (13.3, -1.0))):
            with s.at(x, y, 72, .1): t.wheel(s, .9)
        with s.at(-3.4, -12.6, 10, .1): t.blocks(s, 7, .8, st.stone)
        with s.at(-13.0, -6.4, 0, .1): t.barrel(s)
        with s.at(5.4, 2.6, 0, .1): t.table(s, 2.4, 1.0, .9)
        with s.at(9.4, 2.8, 10, .1): t.anvil(s)
        with s.at(12.2, 3.6, 0, .1): t.spear_rack(s, 2.0, 7, 0)
        with s.at(-5.8, -5.6, 0, .1): t.boulders(s, 7, .3, .7)
        with s.at(7.6, -13.2, 20, .1): t.crate(s)
        greenery(s, 14.8, 12.0, 1.4), greenery(s, -14.8, -2.0, 1.2), greenery(s, -14.7, 9.0, 1.2, 26, .3)
    drape(s, -6.3, -4.12, 7.4, w=1.6, h=4.2, emblem=st.emblem), drape(s, -13.3, -4.12, 7.4, w=1.2, h=3.4, emblem=st.emblem), drape(s, .8, -4.12, 7.4, w=1.2, h=3.4, emblem=st.emblem)
    colours(s, st, -6.3, 12.6, 11.2, 4.6, (3.2, 1.9), garrison=(12.8, 10.0, 7.0, 4.6))


# Towers and walls -------------------------------------------------------------------------------------------------------------------------------------------

def tower(s, st, kind="scout", w=4.2, h=15.0):
    """A stone tower: `scout` with a roofed top floor, `bolt` and `artillery` with a machine behind the battlements."""
    floor(s, -4.8, 4.8, -5.0, 5.0, st.floor[0], st.floor[1])
    slit = lambda c, z, a=.55, b=1.5: dict(c=c, z=z, w=a, h=b, look=("windows", 12), frame="none", deep=.6, sill=False)
    big = kind != "scout"
    w = w + (.2 if big else 0)
    mass(s, st, -w, w, -w, w, h, roof="flat", wall=st.fort, tint=st.fort_tint, base=(st.base, st.base_tint, 2.2), batter=.35, parapet=1.2, quoins=st.stone if st.fort != "brick" else (), coping=None, merlon=st.merlon if big else False, floors=(5.6, 10.4) if st.more.get("floor") == "stone" or big else (),
         S=[door(st, 0, 2.0, 3.7), slit(0, 7.0), slit(-2.2, 11.4), slit(2.2, 11.4)], E=[slit(0, 4.0), slit(-1.6, 8.6), slit(1.6, 11.8)], N=[slit(0, 6.0), slit(0, 11.2)], W=[slit(0, 4.0), slit(1.6, 8.6), slit(-1.6, 11.8)])
    ledge(s, -w + .3, w - .3, -w + .3, w - .3, h - .5, .4, .35, st.stone)
    if not big:
        q = w - .7
        mass(s, st, -q, q, -q, q, 3.2, h, roof="hip", base=False, S=[dict(slit(c, .8, 1.1, 1.6), look=("dark", 0)) for c in (-1.8, 0, 1.8)], E=[dict(slit(c, .8, 1.1, 1.6), look=("dark", 0)) for c in (-1.8, 0, 1.8)], N=[dict(slit(c, .8, 1.1, 1.6), look=("dark", 0)) for c in (-1.8, 0, 1.8)], W=[dict(slit(c, .8, 1.1, 1.6), look=("dark", 0)) for c in (-1.8, 0, 1.8)], over=1.1, quoins=False)
        teeth(s, st, -w + .35, w - .35, -w + .35, w - .35, h + 1.2, strip=st.fort) if s.detail < 2 and st.merlon != "square" else None
    else:
        with s.here(0, 0, h + .05, 0, .8 if kind == "bolt" else .92):
            machine(s, kind)
        for x, y in ((-w + 1.1, w - 1.1), (w - 1.1, w - 1.1)):
            with s.at(x, y, 0, h): t.boulders(s, 5, .22, .4) if kind == "artillery" else t.barrel(s, .3, .7)
    if s.detail < 2:
        with s.at(3.4, -5.0, 20, .1): t.barrel(s)
        with s.at(-3.6, -5.2, 0, .1): t.vases(s, 2, .8, .3, forms=("amphora",))
        greenery(s, 4.9, 3.4, 1.0), greenery(s, -4.9, -1.0, 1.0)
        shields_on(s, st, [(-2.4, -w - .04, 6.4, 0), (2.4, -w - .04, 6.4, 0)], .9)
        for x in (-1.7, 1.7):
            with s.at(x, -w - .35, 0, 1.6, .8): t.torch(s, 1.6)
    drape(s, 0, -w + .1, 13.6 if not big else 14.0, w=1.7, h=3.4, emblem=st.emblem)
    for turn, x, y in ((90, w - .1, 0), (-90, -w + .1, 0), (180, 0, w - .1)):
        drape(s, x, y, h - 3.2, turn, 1.5, 3.4, st.emblem)
    if big:
        colours(s, st, w - .9, w - .9, h, 6.0, (3.0, 1.8), garrison=(-w + .9, w - .9, h, 6.0))
    else:
        colours(s, st, 0, 0, h + 4.8, 4.0, (3.0, 1.8), garrison=(-w + .7, -w + .7, h + 1.2, 5.0))


def machine(s, kind):
    """A bolt shooter or stone thrower that looks to -y."""
    w = (.58, .42, .27)
    s.use("fixed", w)
    big = kind == "artillery"
    k = 1.25 if big else 1.0
    s.bar(vec(0, 0, 0), vec(0, 0, 1.9 * k), .5, .5)
    for a in range(4):
        d = vec(math.cos(a * math.pi / 2 + .785), math.sin(a * math.pi / 2 + .785), 0)
        s.bar(d * 1.5 * k, Z * 1.5 * k, .2, .24)
    s.bar(vec(0, -2.6 * k, 2.35 * k), vec(0, 2.6 * k, 1.9 * k), .4, .36)
    s.bar(vec(-1.35 * k, -1.7 * k, 1.5 * k), vec(1.35 * k, -1.7 * k, 1.5 * k), .5, .22, up=Z), s.bar(vec(-1.35 * k, -1.7 * k, 3.3 * k), vec(1.35 * k, -1.7 * k, 3.3 * k), .5, .22, up=Z)
    for x in (-1.25, -.5, .5, 1.25):
        s.bar(vec(x * k, -1.7 * k, 1.5 * k), vec(x * k, -1.7 * k, 3.3 * k), .18, .4)
    s.use("fixed", (.84, .74, .52))
    for x in (-.87, .87):
        s.pole(vec(x * k, -1.7 * k, 1.35 * k), vec(x * k, -1.7 * k, 3.45 * k), .22, .22, "rope", s.segments(8, 5, 4))
    s.use("fixed", w)
    for x in (-1, 1):
        s.bar(vec(x * .87 * k, -1.7 * k, 2.4 * k), vec(x * 2.7 * k, -.5 * k, 2.4 * k), .16, .2)
        s.use("fixed", (.80, .72, .56)), s.bar(vec(x * 2.7 * k, -.5 * k, 2.4 * k), vec(0, 1.6 * k, 2.25 * k), .05, .05, "rope"), s.use("fixed", w)
    if big:
        s.use("fixed", (.62, .60, .56)), s.ball(vec(0, .9 * k, 2.55 * k), .34, "rock")
    else:
        s.use("fixed", (.80, .66, .44)), s.bar(vec(0, -2.8, 2.65), vec(0, 1.4, 2.3), .10, .10)


def sentry(s, st, roof=None):
    """A watchtower of timber."""
    floor(s, -4.4, 4.4, -4.0, 4.0, "earth", (.78, .66, .48))
    socle_ = (st.base, st.base_tint)
    s.use("fixed", socle_[1])
    s.block(-3.2, 3.2, -2.8, 2.8, -1.5, 1.3, socle_[0], taper=.1, cap_strip="stone")
    g.framework(s, -2.8, 2.8, -2.4, 2.4, 1.2, 9.0, st.wood, .22, .04, rows=2)
    s.use("fixed", shade_of(st.wood, 1.2))
    for z in (5.0,):
        s.block(-2.9, 2.9, -2.5, 2.5, z - .1, z + .1, "planks", "TBNESW")
    z = 9.0
    s.block(-3.5, 3.5, -3.1, 3.1, z - .12, z + .12, "planks", "TBNESW")
    for a, b in ((vec(-3.4, -3.0, 0), vec(3.4, -3.0, 0)), (vec(3.4, -3.0, 0), vec(3.4, 3.0, 0)), (vec(3.4, 3.0, 0), vec(-3.4, 3.0, 0)), (vec(-3.4, 3.0, 0), vec(-3.4, -3.0, 0))):
        s.use("fixed", shade_of(st.wood, 1.25))
        out = vec(*(b - a)[:2], 0)
        s.bar((a + b) / 2 + Z * z, (a + b) / 2 + Z * (z + 1.7), float(abs((b - a)[0]) + abs((b - a)[1])), .10, "planks", up=vec(-(b - a)[1], (b - a)[0], 0) / max(1e-6, float(((b - a) ** 2).sum()) ** .5))
        s.use("fixed", st.wood)
        s.bar(a + Z * (z + 1.7), b + Z * (z + 1.7), .2, .2)
        s.bar(a + Z * z, a + Z * (z + 4.1), .24, .24)
        if s.detail < 2:
            s.bar(a + Z * (z + 3.2), a + (b - a) * .16 + Z * (z + 4.0), .12, .12), s.bar(b + Z * (z + 3.2), b - (b - a) * .16 + Z * (z + 4.0), .12, .12)
        s.bar(a + Z * (z + 4.1), b + Z * (z + 4.1), .24, .26)
    s.use("fixed", st.roof_tint)
    s.hip_roof(-3.4, 3.4, -3.0, 3.0, z + 4.2, 2.2, roof or st.roof, .6, wood=st.wood, thick=.4 if (roof or st.roof) == "thatch" else None)
    with s.here(1.6, -4.6, 0, 0): t.ladder(s, 9.6, 1.6, .95)
    if s.detail < 2:
        with s.at(-3.6, -3.4, 0, .1): t.firewood(s, 1.2, 3)
        with s.at(3.7, 1.0, 0, .1): t.barrel(s)
        s.use("fixed", t.BRONZE), s.lathe(vec(-1.2, -2.2, z + 2.8), [(.34, 0), (.30, .1), (.22, .4), (.1, .55)], "bronze", 9)
        shields_on(s, st, [(-1.6, -3.12, z + .95, 0), (1.6, -3.12, z + .95, 0)], .72)
        greenery(s, 4.4, -3.2, 1.0)
    drape(s, 0, -3.1, z + .1, w=1.5, h=3.0, emblem=st.emblem), drape(s, 3.5, 0, z + .1, 90, 1.5, 3.0, st.emblem), drape(s, -3.5, 0, z + .1, -90, 1.5, 3.0, st.emblem)
    colours(s, st, 0, 0, z + 6.4, 3.6, (2.8, 1.7), garrison=(3.2, 2.8, z + 1.7, 5.0))


def outpost(s, st):
    """A platform on four trunks; the guard stands at a height of eight."""
    floor(s, -3.3, 3.3, -3.3, 3.3, "earth", (.78, .66, .48))
    g.framework(s, -2.6, 2.6, -2.6, 2.6, 0, 7.8, st.wood, .24, .11, rows=2)
    s.use("fixed", shade_of(st.wood, 1.2))
    s.block(-2.3, 2.3, -2.3, 2.3, 7.75, 7.95, "planks", "TBNESW")
    for a, b in ((vec(-2.2, -2.2, 0), vec(2.2, -2.2, 0)), (vec(2.2, -2.2, 0), vec(2.2, 2.2, 0)), (vec(2.2, 2.2, 0), vec(-2.2, 2.2, 0)), (vec(-2.2, 2.2, 0), vec(-2.2, -2.2, 0))):
        s.use("fixed", st.wood)
        s.bar(a + Z * 7.8, a + Z * 9.6, .2, .2)
        for z in (8.7, 9.5):
            s.bar(a + Z * z, b + Z * z, .12, .14)
    with s.here(1.2, -3.9, 0, 0): t.ladder(s, 8.6, 1.6, .9)
    if s.detail < 2:
        with s.at(-2.4, -3.0, 0, .1): t.brazier(s, 1.0)
        with s.at(2.8, 1.4, 0, .1): t.firewood(s, 1.0, 3)
        s.use("player")
        s.cloth(vec(-2.25, -2.32, 9.5), X, 4.5, 1.5, 6), s.cloth(vec(2.32, -2.25, 9.5), Y, 4.5, 1.5, 6), s.cloth(vec(2.25, 2.32, 9.5), -X, 4.5, 1.5, 6), s.cloth(vec(-2.32, 2.25, 9.5), -Y, 4.5, 1.5, 6)
    colours(s, st, -2.2, 2.2, 7.8, 6.0, (2.6, 1.6))


def curtain(s, st, long, walk, deep=2.9, merlon=None, high=1.5, plinth=2.0, ends=False, arches=False, wide=1.2, gap=.9, line=True, back_merlon=False):
    """A wall along x: the walk on top lies at the height where the soldiers stand."""
    x0, x1 = -long / 2, long / 2
    s.use("fixed", st.fort_tint)
    for a, b, batter in (((x0, -deep), (x1, -deep), .25), ((x1, deep), (x0, deep), .25)):
        s.wall(a, b, -3.0, walk, st.fort, batter=batter, step=3.4)
    if st.more.get("bands"):
        g.belts(s, st, x0, x1, -deep, deep, 0, walk - .6, .22, "SN")
    s.use("fixed", st.base_tint)
    for y, k in ((-deep - .2, -1), (deep + .2, 1)):
        a, b = ((x0, y), (x1, y)) if k < 0 else ((x1, y), (x0, y))
        s.wall(a, b, -3.0, plinth, st.base, step=3.6)
        s.use("fixed", st.stone), s.bar(vec(x0, y - k * .1, plinth + .08), vec(x1, y - k * .1, plinth + .08), .34, .22, "stone", up=Z), s.use("fixed", st.base_tint)
    d = deep - .25
    s.use("fixed", shade_of(st.floor[1], .98))
    s.quad(vec(x0, -d, walk), vec(x1, -d, walk), vec(x1, d, walk), vec(x0, d, walk), "paving", max(1, round(long / 4)), 1)
    m = merlon or st.merlon
    for y, k in ((-d - .3, -1), (d + .3, 1)):
        a, b = ((x0, y), (x1, y)) if k < 0 else ((x1, y), (x0, y))
        s.use("fixed", st.stone)
        s.bar(vec(x0, y + .22 * -k * -1 * 0 - k * .25, walk - .12), vec(x1, y - k * .25, walk - .12), .75, .3, "stone", up=Z)
        s.use("fixed", st.fort_tint)
        p = walk + (.75 if k < 0 or back_merlon else .55)
        s.bar(vec(x0, y - k * .25, (walk + p) / 2), vec(x1, y - k * .25, (walk + p) / 2), .5, p - walk, st.fort, up=Z)
        if k < 0 or back_merlon:
            s.merlons(a, b, p, m, wide, high, gap, .5, st.fort, st.fort_tint)
    if line and st.frieze and s.detail < 2 and st.more.get("wall_band"):
        s.use("fixed", st.frieze_paint)
        s.quad(vec(x0, -d - .10, walk - 1.4), vec(x1, -d - .10, walk - 1.4), vec(x1, -d - .06, walk - .5), vec(x0, -d - .06, walk - .5), st.more["wall_band"], max(1, round(long / 3)))
    if s.detail == 0:                                # holes for water and arrows
        s.use("fixed", (.12, .11, .10))
        for i in range(max(1, round(long / 7))):
            x = x0 + long * (i + .5) / max(1, round(long / 7))
            s.poly([vec(x - .16, -deep - .02 + .14, walk * .52), vec(x + .16, -deep - .02 + .14, walk * .52), vec(x + .16, -deep + .18, walk * .52 + 1.3), vec(x - .16, -deep + .18, walk * .52 + 1.3)], "dark")
    if ends:
        s.use("fixed", st.fort_tint)
        for x, k in ((x0, -1), (x1, 1)):
            c = [vec(x, -k * deep if False else (deep if k < 0 else -deep), -3), vec(x, (-deep if k < 0 else deep), -3), vec(x, (-d if k < 0 else d), walk), vec(x, (d if k < 0 else -d), walk)]
            s.poly(c, st.fort)


def wall_piece(s, st, long, walk=11.5, deep=2.8, flags=1, **more):
    curtain(s, st, long, walk, deep, ends=True, **more)
    if flags:
        for i in range(flags):
            x = -long / 2 + long * (i + .5) / flags
            drape(s, x, -deep - .02 + .2, walk - .4, w=1.7, h=3.8, emblem=st.emblem)
    if s.detail < 2:
        for i in range(max(1, round(long / 9))):
            x = s.chance(-long / 2 + 1, long / 2 - 1)
            greenery(s, x, -deep - .6, s.chance(.7, 1.2), 22, .1)


def wall_tower(s, st, w=3.9, h=17.0, walk=11.5, roof=None):
    slit = lambda c, z: dict(c=c, z=z, w=.55, h=1.5, look=("windows", 12), frame="none", deep=.6, sill=False)
    mass(s, st, -w, w, -w, w, h - 1.2, roof="flat", wall=st.fort, tint=st.fort_tint, base=(st.base, st.base_tint, 2.4), batter=.3, parapet=1.0, quoins=st.stone if st.fort != "brick" else (), merlon=st.merlon if not roof else False, S=[slit(0, 5.5), slit(-1.7, 11.0), slit(1.7, 11.0)], N=[slit(0, 8), door(st, 0, 1.8, 3.4)],
         E=[door(st, 0, 1.6, 3.2, walk, steps=0)], W=[door(st, 0, 1.6, 3.2, walk, steps=0)])
    ledge(s, -w + .25, w - .25, -w + .25, w - .25, h - 1.7, .4, .32, st.stone)
    if roof:
        q = w - .5
        for x in (-q, 0, q):
            for y in (-q, q):
                s.use("fixed", st.wood), s.bar(vec(x, y, h - .4), vec(x, y, h + 1.8), .3, .3)
        s.use("fixed", st.roof_tint)
        s.hip_roof(-q, q, -q, q, h + 1.8, 2.2, roof, 1.0, wood=st.wood)
    drape(s, 0, -w + .1, 14.4, w=1.8, h=3.6, emblem=st.emblem)
    if s.detail < 2:
        greenery(s, 3.0, -w - .5, 1.0), greenery(s, -w - .4, -w, .9)
        shields_on(s, st, [(-2.2, -w - .0, 8.6, 0), (2.2, -w - .0, 8.6, 0)], .85)
    colours(s, st, 0, 0, h + (4.0 if roof else -1.2), 4.4 if roof else 6.0, (3.0, 1.8))


def wall_gate(s, st, long=37.0, walk=14.5, deep=2.9, w=4.0, h=9.0, side=11.5, arch=True):
    """Two towers with the gate between them, wall on both sides."""
    half = 9.0                                       # the raised middle reaches so far to both sides
    for k in (-1, 1):
        a, b = sorted((k * long / 2, k * half))
        with s.here((a + b) / 2, 0, 0): curtain(s, st, b - a, walk, deep, ends=True)
    for k in (-1, 1):                                # the piers of the gate
        a, b = sorted((k * half, k * w))
        s.use("fixed", st.fort_tint)
        for y0, y1, p, q in ((-deep - 1.0, -deep - 1.0, a, b), (deep + .6, deep + .6, b, a)):
            s.wall((p, y0), (q, y1), -3, walk - .1, st.fort, batter=.2, step=3)
        x = k * w
        c = [(x, -deep - 1.0), (x, deep + .6)] if k < 0 else [(x, deep + .6), (x, -deep - 1.0)]
        s.wall(*c, -3, h + 1.5, st.fort, step=3)
        x = k * half
        c = [(x, deep + .6), (x, -deep - 1.0)] if k < 0 else [(x, -deep - 1.0), (x, deep + .6)]
        s.wall(*c, -3, walk - .1, st.fort, step=3)
        s.use("fixed", st.stone)
        for y in (-deep - 1.0,):
            s.quoins(b if k < 0 else a, y, -1 if k < 0 else 1, 1, 0, h, size=1.3), s.quoins(a if k < 0 else b, y, 1 if k < 0 else -1, 1, 0, walk - .2, size=1.2)
        ledge(s, a, b, -deep - .9, deep + .5, walk - .5, .4, .25, st.stone)
    s.use("fixed", st.fort_tint)                     # above the passage
    for y, k in ((-deep - .7, -1), (deep + .4, 1)):
        a, b = ((-w, y), (w, y)) if k < 0 else ((w, y), (-w, y))
        s.wall(a, b, h, walk - .1, st.fort, step=3)
    s.poly([vec(w, -deep - .7, h), vec(-w, -deep - .7, h), vec(-w, deep + .4, h), vec(w, deep + .4, h)][::1], "stone")
    s.use("fixed", st.stone)
    if arch:
        n = 11 if s.detail == 0 else 6
        for y in (-deep - .8, deep + .5):
            pts = [vec(-w * math.cos(math.pi * i / n), y, h - w * .5 + w * .5 * math.sin(math.pi * i / n) - .1) for i in range(n + 1)]
            for p, q in zip(pts, pts[1:]):
                s.bar(p, q, .5, .8, "stone", up=vec(p[0] + q[0], 0, 1.2 * w), tint=shade_of(st.stone, s.chance(.88, 1.06)))
            s.use("fixed", st.fort_tint)
            for k in (-1, 1):                        # the corners beside the arch
                side_ = [q for q in pts if q[0] * k >= -1e-6]
                corner = vec(k * w, y, h)
                chain = [corner] + (side_ if k < 0 else side_[::-1])
                for i in range(1, len(chain) - 1):
                    f = [chain[0], chain[i], chain[i + 1]]
                    if k > 0:
                        f = f[::-1]
                    s.poly(f if y < 0 else f[::-1], st.fort), s.poly(f[::-1] if y < 0 else f, st.fort)
            s.use("fixed", st.stone)
    else:
        for y in (-deep - .8, deep + .5):
            s.bar(vec(-w - .6, y, h + .3), vec(w + .6, y, h + .3), .5, 1.0, "stone", up=Z)
    # the platform over the gate
    s.use("fixed", shade_of(st.floor[1], .98))
    s.quad(vec(-half, -deep - .8, walk), vec(half, -deep - .8, walk), vec(half, deep + .4, walk), vec(-half, deep + .4, walk), "paving", 5, 2)
    if st.frieze and s.detail < 2:
        band(s, -half, half, -deep - .85, deep + .5, walk - 1.75, .9, st.frieze, st.frieze_paint, .06, "SN")
    x = half + .1
    for side_ in "SNEW":
        a, b = g.rim(-x, x, -deep - 1.1, deep + .7)[side_]
        s.use("fixed", st.fort_tint)
        a_, b_ = vec(*a, walk + .35), vec(*b, walk + .35)
        inward = Z * 0 + vec(-(b_ - a_)[1], (b_ - a_)[0], 0) / float(((b_ - a_) ** 2).sum()) ** .5 * .25
        s.bar(a_ + inward, b_ + inward, .5, .7, st.fort, up=Z)
        s.merlons(a, b, walk + .7, st.merlon, 1.2, 1.5, .9, .5, st.fort, st.fort_tint)
    s.use("fixed", (.62, .56, .46))
    s.block(-w, w, -deep - 1.0, deep + .6, -1.0, .06, "cobble", "T")
    g.leaves_of_gate(s, -w + .05, w - .05, -deep + .6, .1, h - (.4 if not arch else .2) - (w * .12 if arch else 0), "planks", shade_of(st.wood, 1.0), picture=st.more.get("gate"))
    for k in (-1, 1):
        drape(s, k * 6.5, -deep - 1.0, walk - 2.2, w=2.0, h=5.4, emblem=st.emblem)
        shields_on(s, st, [(k * 6.5, -deep - 1.04, 5.0, 0)], 1.2)
        with s.at(k * (w + .7), -deep - 1.4, 0, 3.0, .9): t.torch(s, 1.6)
    colours(s, st, half - .6, 0, walk, 6.2, (3.4, 2.0)), colours(s, st, -half + .6, 0, walk, 6.2, (3.4, 2.0), 25)

work("hellenes/house_a", HELLAS)(house_court)
work("hellenes/house_b", HELLAS)(house_tower)
work("hellenes/house_c", HELLAS)(house_gallery)
work("hellenes/house_d", HELLAS)(house_peristyle)
work("hellenes/house_e", HELLAS.but(shutter_paint=(.56, .34, .22), door_paint=(.62, .42, .28)), 1)(house_court)
look("structures/hellenes/house", ["hellenes/house_a"], ["hellenes/house_b"], ["hellenes/house_c"], ["hellenes/house_d"], ["hellenes/house_e"])

work("hellenes/storehouse", HELLAS)(storehouse), look("structures/hellenes/storehouse", "hellenes/storehouse")
work("hellenes/farmstead", HELLAS)(farmstead), look("structures/hellenes/farmstead", "hellenes/farmstead")
work("hellenes/corral", HELLAS)(corral), look("structures/hellenes/corral", "hellenes/corral")
work("hellenes/forge", HELLAS)(forge), look("structures/hellenes/blacksmith", "hellenes/forge")
work("hellenes/market", HELLAS)(market), look("structures/hellenes/market", "hellenes/market")
work("hellenes/range", HELLAS)(archery), look("structures/hellenes/range", "hellenes/range")
work("hellenes/stable", HELLAS)(stable), look("structures/hellenes/stable", "hellenes/stable")
work("hellenes/arsenal", HELLAS)(arsenal), look("structures/hellenes/workshop", "hellenes/arsenal")
work("hellenes/tower", HELLAS)(tower), look("structures/hellenes/scout_tower", "hellenes/tower")
work("hellenes/tower_bolt", HELLAS, "bolt")(tower), look("structures/hellenes/tower_bolt", "hellenes/tower_bolt")
work("hellenes/tower_artillery", HELLAS, "artillery")(tower), look("structures/hellenes/tower_artillery", "hellenes/tower_artillery")
work("hellenes/sentry", HELLAS)(sentry), look("structures/hellenes/wooden_tower", "hellenes/sentry")
work("hellenes/outpost", HELLAS)(outpost), look("structures/hellenes/outpost", "hellenes/outpost")
work("athenians/barracks", HELLAS)(barracks), look("structures/athenians/barracks", "athenians/barracks")
for name, st, folder in (("hellenes", SPARTA.but(fort="ashlar", fort_tint=(.80, .73, .62), emblem=0), "hellenes"), ("athenians", HELLAS, "athenians")):
    for kind, long, flags in (("long", 37, 2), ("medium", 25, 1), ("short", 13, 1)):
        work(f"{name}/wall_{kind}", st, long, flags=flags)(wall_piece), look(f"structures/{folder}/wall_{kind}", f"{name}/wall_{kind}")
    work(f"{name}/wall_tower", st)(wall_tower), look(f"structures/{folder}/wall_tower", f"{name}/wall_tower")
    work(f"{name}/wall_gate", st)(wall_gate), look(f"structures/{folder}/wall_gate" + ("_door" if name == "athenians" else ""), f"{name}/wall_gate")
