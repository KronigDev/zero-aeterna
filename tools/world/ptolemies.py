"""The Ptolemies: Egypt under Greek kings. Whitewashed houses of mud with roof terraces, sandstone temples with pylons, lotus columns, the lighthouse."""
import math

import grammar as g
import greek_big as big
import hellenes as h
import nile as n
import things as t
from grammar import Style, arch_bay, band, colonnade, colours, disc, door, drape, enclosure, floor, fort_ring, gate, greenery, ledge, mass, pediment_roof, portico, teeth, window, windows
from hellenes import clutter, shields_on
from kit import X, Y, Z, blend, shade_of, vec
from nile import BLUE, GREEN, RED, YELLOW, block, palm
from works import look, work

SAND = (.90, .77, .55)
PTOL = Style(wall="plaster", wall_tint=(.95, .88, .74), base="mudbrick", base_tint=(.78, .60, .42), base_high=1.1, stone=SAND, roof="reed", roof_tint=(.80, .68, .42), pitch=.34, thick=.3, wood=(.48, .33, .20), door=("doors", 3), door_paint=(.52, .66, .66), window=("windows", 11),
             frame="wood", shutters=.0, order="lotus", column=(.92, .80, .58), column_paint=None, frieze="lotus", frieze_paint=(.36, .58, .52), accent=RED, merlon="round", fort="ashlar", fort_tint=(.88, .75, .53), emblem=32, floor=("paving", (.86, .75, .56)), flat=("daub", (.84, .72, .54)),
             more={"capital": (.24, .50, .44), "second": 34, "lip": (.93, .82, .62), "leaves": (GREEN, RED, BLUE), "gate": 3})
MUD = PTOL.but(wall="daub", wall_tint=(.86, .70, .50))
WHITE = PTOL.but(wall_tint=(.96, .92, .82))


def small_window(st, c, z, w=.8, h=1.0):
    return window(st, c, z, w, h, frame="wood", shut=0)


def terrace(s, st, x, y, z, w=3.4, d=2.8, cloth=None, things=True):
    """Life on a flat roof: a shade of reed, cushions and pots."""
    with s.here(x, y, z):
        n.shade_roof(s, -w / 2, w / 2, -d / 2, d / 2, 0, 2.5, cloth=cloth)
        if things and s.detail < 2:
            s.use("fixed", (.66, .24, .16)), s.block(-w * .3, w * .3, -d * .2, d * .3, .02, .10, "carpet")
            with s.at(-w * .2, 0, 0, .1, .7): t.vases(s, 3, .9, .3)
            with s.at(w * .22, .2, 0, .1, .7): t.basket(s, content="figs")


# Houses ----------------------------------------------------------------------------------------------------------------------------------------------------

def house_nile(s, st, variant=0):
    """Two storeys behind a court with a palm; stairs outside lead to the terrace."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.2, 7.2, -6.8, 6.8, "earth", (.84, .71, .52))
    a, b = xs(-7.0, 1.6)
    top = block(s, st, a, b, -.6, 6.6, 7.2, cornice=.9, parapet=.8, S=[door(st, 1.6 * m, 1.8, 3.4), small_window(st, -2.2 * m, 2.0), small_window(st, -2.4 * m, 5.0), small_window(st, 0, 5.0), small_window(st, 2.4 * m, 5.0)], N=[small_window(st, c, 5.0) for c in (-2.6, 0, 2.6)], E=[small_window(st, 0, 5.0)], W=[small_window(st, 0, 5.0), small_window(st, 1, 2.2)])
    a, b = xs(1.6, 7.0)
    low = block(s, st, a, b, 1.0, 6.6, 4.0, cornice=.7, parapet=.7, S=[door(st, .3 * m, 1.6, 3.1)], N=[small_window(st, 0, 2.2)], E=[small_window(st, 0, 2.2)] if m > 0 else (), W=[small_window(st, 0, 2.2)] if m < 0 else ())
    a, b = xs(1.8, 7.4)                              # stairs to the lower terrace
    n.outer_stair(s, a, b, -.6, 1.0, 4.0, "E" if m > 0 else "W", st.wall_tint, st.wall)
    n.catcher(s, st, -4.6 * m, 4.8, top, 2.2, 0)
    terrace(s, st, -1.4 * m, 2.6, top, 4.0, 3.4, "player" if variant != 1 else None)
    if s.detail < 2:
        with s.at(5.2 * m, 4.6, 0, low, .8): t.vases(s, 4, 1.4, .5)
        with s.at(3.4 * m, 5.4, 0, low, .8): t.sacks(s, 3)
    enclosure(s, st, [(-6.8, -6.5), (-1.4, -6.5)], 2.3, coping=None), enclosure(s, st, [(1.4, -6.5), (6.8, -6.5)], 2.3, coping=None)
    enclosure(s, st, [(6.8, -6.5), (6.8, -.7)], 2.3, coping=None), enclosure(s, st, [(-6.8, -.7), (-6.8, -6.5)], 2.3, coping=None)
    n.door_frame(s, st, 0, -6.7, 1.9, 2.8, 0, .45, .25, sun=False, high=.8)
    palm(s, -4.6 * m, -3.8, 9.6), palm(s, 5.4 * m, -4.4, 6.8)
    if s.detail < 2:
        with s.at(3.4 * m, -3.6, 0, .1): t.oven(s, .8, (.86, .70, .52))
        with s.at(-1.6 * m, -2.6, 0, .1): t.garden(s, 1.8, 1.0, 3, blossom=.3)
        greenery(s, 6.2 * m, -7.0, .9, 20, .3), greenery(s, -5.6 * m, -7.0, 1.0, 22, .1)
    clutter(s, st, [("vases", 1.8 * m, -1.6, 0), ("basket", 4.8 * m, -1.6, 0), ("jar", -6.0 * m, -1.4, 0)])
    drape(s, -4.7 * m, -.62, 6.2, w=1.2, h=2.6, emblem=st.emblem)
    colours(s, st, -6.0 * m, .4, top, 4.6, (2.4, 1.5), garrison=(.8 * m, 5.8, top, 4.4))


def house_tower_nile(s, st, variant=0):
    """A narrow tower house as the small clay models show them: three storeys, each a little smaller."""
    m = -1 if variant % 2 else 1
    floor(s, -7.0, 7.0, -6.8, 6.8, "earth", (.84, .71, .52))
    x0, x1 = (-6.8, .8) if m > 0 else (-.8, 6.8)
    c = (x0 + x1) / 2
    first = block(s, st, x0, x1, -2.4, 6.4, 7.6, cornice=.7, parapet=.3, batter=.35, S=[door(st, 0, 1.9, 3.5), small_window(st, -2.2, 2.2), small_window(st, 2.2, 2.2)] + [small_window(st, q, 5.4) for q in (-2.2, 0, 2.2)], N=[small_window(st, q, 5.4) for q in (-2.2, 0, 2.2)], E=[small_window(st, q, 5.4) for q in (-2, 2)], W=[small_window(st, q, 5.4) for q in (-2, 2)])
    top = block(s, st, x0 + .7, x1 - .7, -1.4, 5.8, 4.2, first, cornice=.9, parapet=.9, batter=.2, base=False, S=[small_window(st, q, 1.6, .9, 1.4) for q in (-1.9, 0, 1.9)], N=[small_window(st, q, 1.6, .9, 1.4) for q in (-1.9, 0, 1.9)], E=[small_window(st, 0, 1.6)], W=[small_window(st, 0, 1.6)])
    for x in (x0 + 1.0, x1 - 1.0):                   # horns at the corners of the roof
        for y in (-1.1, 5.5):
            s.use("fixed", st.wall_tint), s.block(x - .42, x + .42, y - .42, y + .42, top + .7, top + 1.9, st.wall, taper=.20)
    terrace(s, st, c, 2.4, top, 3.8, 3.4)
    a, b = sorted(((x1 if m > 0 else x0), 6.8 * m))
    low = block(s, st, a, b, -.4, 6.4, 3.9, cornice=.7, parapet=.7, S=[door(st, .4 * m, 1.7, 3.1)], N=[small_window(st, 0, 2.2)], E=[small_window(st, 0, 2.2)] if m > 0 else (), W=[small_window(st, 0, 2.2)] if m < 0 else ())
    n.outer_stair(s, *sorted((1.0 * m, 6.6 * m)), -1.8, -.4, 3.9, "E" if m > 0 else "W", st.wall_tint, st.wall)
    if s.detail < 2:
        with s.at(4.6 * m, 4.6, 0, low): t.laundry(s, 2.4, 1.6)
        with s.at(5.4 * m, 1.8, 0, low, .8): t.vases(s, 4, 1.2, .5)
        with s.at(2.4 * m, 5.0, 0, low, .8): t.basket(s, content="grain")
        greenery(s, 6.0 * m, -3.0, 1.1, 26, .25), greenery(s, -7.0 * m, 1.0, 1.0)
    palm(s, 5.4 * m, -4.6, 8.4), palm(s, 3.6 * m, -5.6, 6.2)
    s.use("player"), s.awning(vec(c - 1.7, -2.5, 4.5), X, 3.4, 2.0, .7)
    clutter(s, st, [("bench", c + 2.4, -3.2, 0), ("vases", c - 2.6, -3.4, 0), ("sacks", 2.2 * m, -3.6, 0)])
    drape(s, x0 + 1.3 if m > 0 else x1 - 1.3, -2.36, 7.0, w=1.1, h=2.6, emblem=st.emblem)
    colours(s, st, c + 1.6, 4.8, top, 4.6, (2.4, 1.5), garrison=(c - 1.6, 4.8, top, 4.6))


def house_villa_nile(s, st, variant=0):
    """A rich man's house: porch of lotus columns, a pool with water lilies, trees."""
    floor(s, -7.4, 7.4, -6.8, 6.8, *st.floor)
    top = block(s, st, -7.0, 7.0, 1.4, 6.6, 4.8, cornice=1.0, parapet=.7, S=[door(st, 0, 2.0, 3.6), small_window(st, -4.6, 2.2, 1.0, 1.3), small_window(st, 4.6, 2.2, 1.0, 1.3)], N=[small_window(st, q, 2.4) for q in (-4.5, 0, 4.5)], E=[small_window(st, 0, 2.4)], W=[small_window(st, 0, 2.4)])
    up = block(s, st, -3.6, 3.6, 2.4, 6.4, 3.8, top, cornice=.9, parapet=.6, base=False, S=[small_window(st, q, 1.4, .9, 1.4) for q in (-2, 0, 2)], N=[small_window(st, q, 1.4) for q in (-2, 0, 2)], E=[door(st, -.4, 1.4, 2.8, .05, steps=0)], W=[small_window(st, 0, 1.4)])
    n.catcher(s, st, 1.6, 5.0, up, 1.8)
    n.hall(s, st, -3.4, 3.4, -.9, 1.5, 3.7, 4, 1, .15, .30, screen=False, cornice=.7, beam=.5)
    terrace(s, st, -5.4, 4.2, top, 2.6, 2.8, "player", False)
    n.lotus_pool(s, 0, -3.8, 4.6, 2.6, st, .05)
    enclosure(s, st, [(-7.1, 1.4), (-7.1, -6.5), (-1.6, -6.5)], 2.1, coping="stone"), enclosure(s, st, [(1.6, -6.5), (7.1, -6.5), (7.1, 1.4)], 2.1, coping="stone")
    n.door_frame(s, st, 0, -6.7, 2.0, 2.7, 0, .5, .3, sun=True, high=.9)
    for x, y, q in ((-5.6, -4.8, 8.8), (5.6, -5.0, 8.0), (-5.4, -1.2, 6.4), (5.6, -1.0, 7.0)):
        palm(s, x, y, q)
    if s.detail < 2:
        with s.at(5.4, 4.2, 0, top, .8): t.pot(s)
        with s.at(3.9, -2.6, 0, .1): t.bench(s, 1.4, st.stone, True)
        with s.at(-3.6, -5.6, 0, .1, .8): t.garden(s, 1.6, .7, 2, blossom=.5)
        with s.at(3.6, -5.6, 0, .1, .8): t.garden(s, 1.6, .7, 2, blossom=.5)
        greenery(s, -6.6, -6.0, .8, 18, .4), greenery(s, 6.6, -6.0, .8, 18, .4)
    clutter(s, st, [("vases", -2.0, .6, 0), ("jar", 2.4, .7, 0)])
    drape(s, -6.2, 1.38, 4.0, w=1.0, h=2.4, emblem=st.emblem), drape(s, 6.2, 1.38, 4.0, w=1.0, h=2.4, emblem=st.emblem)
    colours(s, st, -3.0, 5.8, up, 4.2, (2.4, 1.5), garrison=(6.2, 5.8, top, 4.4))


# Work --------------------------------------------------------------------------------------------------------------------------------------------------------

def granary(s, st):
    """The store: a row of silos on a platform, a magazine for wood and stone."""
    floor(s, -9.3, 9.3, -8.8, 8.8, "earth", (.84, .71, .52))
    top = block(s, st, -9.0, 9.0, 2.6, 8.4, 4.6, cornice=.9, parapet=.6, S=[gate(st, -5.0, 3.0, 3.6, frame="wood", wood=st.wood), gate(st, 0, 3.0, 3.6, frame="wood", wood=st.wood), door(st, 5.6, 1.8, 3.3)], N=[small_window(st, q, 2.8) for q in (-6, -2, 2, 6)], E=[small_window(st, 0, 2.6)], W=[small_window(st, 0, 2.6)])
    s.use("fixed", st.base_tint), s.block(1.0, 9.0, -6.4, .4, -1, .9, "mudbrick", cap_strip="earth", bevel=.05)
    for i, (x, y) in enumerate(((2.8, -1.6), (6.2, -1.6), (4.5, -4.6), (7.7, -4.5))):
        with s.here(x, y, .9): n.silo(s, 1.55, 5.0 + .3 * (i % 2), shade_of((.90, .74, .54), .94 + .05 * i))
    s.use("fixed", st.wood), s.steps(-.6, 1.0, -4.4, -2.6, 0, .9, "W", "mudbrick")
    n.shade_roof(s, -9.0, -3.2, -6.2, -1.2, 0, 3.8, lean=.6)
    terrace(s, st, 5.4, 5.4, top, 4.2, 3.2, None)
    if s.detail < 2:
        for y, k in ((-4.8, 9), (-2.6, 8)):
            with s.at(-7.0, y, 0, .1): t.logs(s, k, 2.2, .24)
        with s.at(-4.6, -3.6, 90, .1): t.timber(s, 14, 2.4)
        with s.at(-1.4, -6.6, 10, .1): t.blocks(s, 9, 1.0, st.stone)
        with s.at(-1.2, -1.4, 0, .1): t.sacks(s, 6)
        with s.at(-5.8, -7.6, 0, .1): t.ingots(s, 12)
        with s.at(1.8, -7.6, 0, .1): t.vases(s, 5, 2.0, .4, forms=("amphora", "pithos", "jar"))
        with s.at(6.4, -7.6, -10, .1): t.cart(s, st.wood, load="sacks")
        with s.at(-3.4, 5.2, 0, top, .8): t.sacks(s, 4)
        with s.at(-7.2, 6.4, 20, top, .8): t.crate(s, content="grain")
        with s.at(-9.0, 1.2, 0, .1): t.barrel(s)
        with s.here(2.6, .5, .9, 0): t.ladder(s, 5.4, 1.4, .8)
    palm(s, -8.6, .6, 8.8), palm(s, 9.0, 1.2, 7.4)
    drape(s, 3.4, 2.58, 4.0, w=1.3, h=2.6, emblem=st.emblem), drape(s, -2.5, 2.58, 4.0, w=1.1, h=2.6, emblem=st.emblem)
    colours(s, st, -8.0, 7.4, top, 5.2, (2.8, 1.7), garrison=(.4, 7.4, top, 5.0))


def shaduf(s, wood=(.52, .37, .23)):
    """A beam with a bucket that lifts water."""
    s.use("fixed", (.80, .64, .46))
    for x in (-.7, .7):
        s.block(x - .26, x + .26, -.3, .3, -.5, 2.6, "daub", taper=.06)
    s.use("fixed", wood), s.bar(vec(-1.0, 0, 2.6), vec(1.0, 0, 2.6), .2, .2)
    a, b = vec(0, 2.2, 1.5), vec(0, -3.2, 4.2)
    s.bar(a, b, .16, .18)
    s.use("fixed", (.70, .54, .38)), s.ball(a - Z * .1, .52, "daub", .1, sides=7)
    s.use("fixed", (.72, .60, .42)), s.pole(b, b - Z * 3.0, .04, .04, "rope", 4)
    s.use("fixed", (.56, .38, .24)), s.lathe(b - Z * 3.6, [(.18, 0), (.36, .1), (.42, .6)], "leather", s.segments(9, 6, 4))


def farm_nile(s, st):
    """Farmhouse with pigeon towers, a pool with a shaduf and beds of vegetables."""
    floor(s, -9.8, 9.8, -8.8, 8.8, "earth", (.82, .69, .50))
    top = block(s, st, -9.4, -.6, 1.0, 8.2, 4.8, cornice=.8, parapet=.7, S=[door(st, 1.6, 1.8, 3.3), small_window(st, -1.6, 2.2), small_window(st, -3.2, 2.2)], N=[small_window(st, q, 2.4) for q in (-2.6, 0, 2.6)], W=[small_window(st, 0, 2.4)], E=[small_window(st, 1, 2.4)])
    for x, y, r, high in ((2.6, 5.8, 1.9, 9.4), (6.6, 6.2, 2.1, 10.6)):
        with s.here(x, y): n.pigeon_tower(s, r, high)
    s.use("fixed", (.92, .80, .60)), s.block(2.6, 6.6, 5.4, 6.6, -1, 4.6, "daub")
    terrace(s, st, -5.6, 4.8, top, 4.4, 3.6)
    n.lotus_pool(s, 6.4, -2.6, 4.4, 3.4, st, .02)
    with s.here(6.4, 1.0, 0, 0): shaduf(s)
    n.shade_roof(s, -9.2, -4.4, -3.4, .6, 0, 3.4, lean=.4)
    if s.detail < 2:
        for x, y in ((-1.0, -6.4), (3.4, -6.8)):
            with s.at(x, y, 0, .1): t.garden(s, 2.4, 1.4, 4, blossom=.12, soil=(.36, .26, .18))
        with s.at(-6.8, -1.6, 0, .1): t.hay(s, 1.6, 1.1, .8)
        with s.at(-8.2, -5.8, 0, .1): t.haystack(s, 1.1, 2.3)
        with s.at(-4.8, -6.2, 50, .1): t.cart(s, st.wood)
        with s.at(-2.6, -1.6, 0, .1): t.sacks(s, 5)
        with s.at(-5.2, -1.2, 0, .1): t.straw_bundles(s, 4)
        with s.at(.8, .2, 0, .1): t.oven(s, .8, (.86, .70, .52))
        with s.at(-2.4, 5.4, 0, top, .8): t.vases(s, 4, 1.4, .5)
        with s.at(1.2, -2.2, 0, .1): t.millstone(s)
        greenery(s, 9.4, -.4, 1.0, 26, .2), greenery(s, -9.6, 0, 1.0)
    palm(s, 9.0, -5.8, 9.4), palm(s, 8.0, -7.6, 6.8), palm(s, .2, 8.2, 8.0)
    drape(s, -8.4, .98, 4.2, w=1.2, h=2.5, emblem=st.emblem), drape(s, -5.2, .98, 4.2, w=1.2, h=2.5, emblem=st.emblem)
    colours(s, st, -8.4, 7.2, top, 5.0, (2.6, 1.6), garrison=(-1.6, 7.2, top, 5.0))


def corral_nile(s, st):
    floor(s, -6.8, 6.8, -10.6, 10.6, "earth", (.78, .65, .47), ragged=.7)
    enclosure(s, MUD, [(1.9, -10.2), (6.5, -10.2), (6.5, 10.2), (-6.5, 10.2), (-6.5, -10.2), (-1.9, -10.2)], 2.2, .6, "daub", (.86, .70, .50), None)
    for x in (-1.9, 1.9):
        s.use("fixed", st.wall_tint), s.block(x - .5, x + .5, -10.7, -9.7, -1, 3.2, "plaster", taper=.06)
    s.use("fixed", st.wood)
    with s.here(-1.5, -10.2, .2, 40):
        for z in (.4, 1.0, 1.6):
            s.bar(vec(0, 0, z), vec(3.0, 0, z), .12, .2, up=Z)
        for x in (.1, 2.9):
            s.bar(vec(x, 0, .1), vec(x, 0, 2.0), .14, .14)
    top = block(s, st, .6, 6.2, 5.4, 9.8, 4.2, cornice=.7, parapet=.6, S=[door(st, 0, 1.8, 3.2)], W=[small_window(st, 0, 2.2)], E=[small_window(st, 0, 2.2)])
    n.shade_roof(s, -6.0, .2, 5.8, 9.6, 0, 3.4, lean=.5), n.shade_roof(s, 2.8, 6.0, -5.6, 1.6, 0, 3.0, lean=.3)
    if s.detail < 2:
        for x in (-4.6, -1.6):
            with s.at(x, 8.4, 0, .1): t.hay(s, 1.4, .8, .7)
        with s.at(-3.8, 3.4, 0, .1): t.trough(s, 2.2, .7, .5, st.stone)
        with s.at(4.8, -2.0, 90, .1): t.trough(s, 2.4, .7, .5, st.wood, "grain", "planks")
        with s.at(-4.8, -7.2, 0, .1): t.haystack(s, 1.1, 2.4)
        with s.at(4.6, -7.8, 10, .1): t.hay(s, 1.3, .9, .7)
        with s.at(3.4, 7.4, 0, top, .8): t.sacks(s, 3)
        greenery(s, -6.9, -4, 1.0), greenery(s, 7.0, 3.4, 1.0)
    palm(s, -5.4, -.6, 8.6), palm(s, 5.6, 3.6, 6.8)
    drape(s, 5.2, 5.38, 3.8, w=1.1, h=2.4, emblem=st.emblem)
    colours(s, st, -1.9, -10.2, 3.2, 4.8, (2.6, 1.6), garrison=(1.9, -10.2, 3.2, 4.8))


def forge_nile(s, st):
    """The bronze caster: furnaces under a high reed roof, a pylon-like chimney."""
    floor(s, -10.6, 10.6, -10.6, 10.6, *st.floor)
    top = block(s, st, -10.2, 10.2, 4.0, 10.2, 5.2, cornice=1.0, parapet=.6, S=[door(st, -6.8, 1.9, 3.5), door(st, 6.8, 1.9, 3.5), small_window(st, 4.0, 2.4), small_window(st, 9.0, 2.4)], N=[small_window(st, q, 2.8) for q in (-7, -2.4, 2.4, 7)], E=[small_window(st, 0, 2.6)], W=[small_window(st, 0, 2.6)])
    n.shade_roof(s, -9.8, 3.4, -5.8, 3.4, 0, 5.4, lean=1.0)
    for x in (-6.8, -1.4):
        with s.at(x, 1.2, 0, .1, 1.0): t.hearth(s, 2.2, 1.7, .9, (.78, .60, .42), 5.4, "mudbrick")
    for x, y in ((6.4, -1.0), (8.6, .8)):            # small smelting furnaces
        with s.here(x, y, .1):
            s.use("fixed", (.72, .48, .34)), s.lathe(vec(0, 0, 0), [(1.1, 0), (1.0, 1.2), (.62, 2.4), (.42, 2.7), (.32, 2.6)], "daub", s.segments(14, 8, 5))
            with s.here(0, 0, 2.3): t.embers(s, .42)
            s.use("fixed", (.12, .08, .06)), s.block(-.30, .30, -1.12, -.9, .1, .7, "dark")
    if s.detail < 2:
        for x, y, a in ((-6.4, -2.8, 20), (-1.2, -2.6, -15), (1.6, -4.4, 60)):
            with s.at(x, y, a, .1): t.anvil(s)
        with s.at(-9.0, -.6, 90, .1): t.bellows(s)
        with s.at(1.8, 1.8, 0, .1): t.grindstone(s)
        with s.at(8.8, -6.6, -90, .1): t.spear_rack(s, 2.8, 9, 3, (st.emblem, 9, 34))
        for y in (-3.8, -2.0):
            with s.at(5.0, y, -60, .1): t.armour_stand(s, t.BRONZE)
        with s.at(4.6, -8.6, 10, .1): t.ingots(s, 15)
        with s.at(-8.6, -8.6, 0, .1): t.trough(s, 1.9, .7, .6, st.stone)
        with s.at(-4.2, -8.6, 12, .1): t.firewood(s, 2.2, 5)
        with s.at(.6, -8.8, -10, .1): t.vases(s, 5, 1.8, .4)
        greenery(s, 10.6, 3.4, 1.2, 28), greenery(s, -10.7, 6.0, 1.2, 26, .3)
        with s.at(-4.0, 7.4, 0, top, .8): t.sacks(s, 4)
    terrace(s, st, 5.4, 7.2, top, 4.6, 3.4, "player")
    palm(s, 9.6, -9.4, 8.4)
    shields_on(s, st, [(-9.2, 3.94, 3.6, 0), (-4.4, 3.94, 3.6, 0), (1.4, 3.94, 3.6, 0)], .9)
    drape(s, 2.6, 3.98, 4.6, w=1.3, h=2.8, emblem=st.emblem)
    colours(s, st, -9.2, 9.2, top, 5.4, (3.0, 1.8), garrison=(9.2, 9.2, top, 5.2))


def bazaar_nile(s, st):
    """The market: a court of lotus columns around bright awnings, an obelisk and a well."""
    floor(s, -13.3, 13.3, -13.3, 13.3, *st.floor)
    top = block(s, st, -13.0, 13.0, 9.0, 13.0, 6.2, cornice=1.1, parapet=.6, S=[door(st, q, 1.9, 3.5) for q in (-10, -5, 0, 5, 10)], N=[small_window(st, q, 3.4) for q in (-9, -4.5, 0, 4.5, 9)], E=[small_window(st, 0, 3.0)], W=[small_window(st, 0, 3.0)])
    n.hall(s, st, -13.0, 13.0, 5.6, 9.1, 4.2, 9, 1, .1, .36, screen=False, cornice=.9, beam=.5)
    for k in (-1, 1):
        a, b = sorted((k * 13.0, k * 9.4))
        i = "E" if k < 0 else "W"
        low = block(s, st, a, b, -8.6, 5.6, 4.2, cornice=.8, parapet=.5, skip="N", S=[small_window(st, 0, 2.2)], **{i: [dict(door(st, q, 2.4, 3.0), look=("dark", 0), steps=0, awning=(3.2, 2.2, .8, ("player",) if (j + (k > 0)) % 2 == 0 else ("fixed", (.88, .76, .50)))) for j, q in enumerate((-4.6, 0, 4.4) if k > 0 else (-4.4, 0, 4.6))]}, **{("W" if k < 0 else "E"): [small_window(st, q, 2.6) for q in (-4, 0, 4)]})
        terrace(s, st, k * 11.2, -2.0, low, 2.8, 5.0, None)
    goods = [("fruit", "figs", "grain", "olives"), ("fish", "olives", "fish", "figs"), ("grain", "grain", "figs", "apples"), ("oranges", "fruit", "apples", "figs")]
    for i, (x, y, a, cloth) in enumerate(((-5.4, -9.4, 6, "player"), (5.6, -9.2, -8, (.86, .48, .26)), (-5.0, 2.0, 176, (.30, .52, .54)), (5.0, 2.2, 186, "player"))):
        with s.at(x, y, a, .1, 1.08): t.stall(s, 3.0, 2.0, 2.7, cloth, goods=goods[i], wood=st.wood)
    with s.here(0, -3.4, .1): t.obelisk(s, 11.0, 1.5, (.84, .60, .46))
    if s.detail < 2:
        with s.at(-3.4, -3.4, 0, .1): t.well(s, .8, .8, st.stone)
        with s.at(3.6, -3.6, 0, .1): t.vases(s, 6, 2.0, .8)
        with s.at(0, -11.6, 0, .1): t.rug(s, 1.4, 2.0)
        with s.at(1.8, -11.4, 8, .1): t.rug(s, 1.3, 1.9, (.22, .36, .50))
        with s.at(-2.0, -11.6, -6, .1): t.vases(s, 5, 1.6, .5, tints=(t.TERRA, BLUE, t.OCHRE))
        with s.at(-9.6, -11.6, 40, .1): t.cart(s, st.wood, load="sacks")
        with s.at(9.6, -11.8, 0, .1): t.bale(s), t.bale(s, 1.0, .7, 1.2, (.86, .70, .40))
        with s.at(2.6, 3.8, 0, .1): t.sacks(s, 5)
        with s.at(-1.6, 4.0, 0, .1): t.crate(s, content="figs")
        greenery(s, 13.2, 7.4, 1.2), greenery(s, -13.2, 6.6, 1.2, 26, .3)
    palm(s, -8.0, -5.6, 9.6), palm(s, 8.0, -5.4, 8.6), palm(s, 7.6, 4.0, 7.2)
    for x in (-12.6, 12.6):
        s.flag(vec(x, -11.0, 0), 9.4, (1.7, 3.8), 0, hang=True, emblem=st.emblem, r=.12)
    drape(s, -2.5, 8.98, 5.4, w=1.3, h=2.6, emblem=st.emblem), drape(s, 2.5, 8.98, 5.4, w=1.3, h=2.6, emblem=st.emblem)
    colours(s, st, -11.8, 12.0, top, 5.6, (3.2, 1.9), garrison=(11.8, 12.0, top, 5.4))


# Soldiers --------------------------------------------------------------------------------------------------------------------------------------------------------

def barracks_nile(s, st):
    """A small pylon leads into the drill ground; rooms around it, the house of the captain behind."""
    floor(s, -11.4, 11.4, -11.4, 11.4, "earth", (.82, .69, .50))
    n.pylon(s, st, 0, -11.2, 14.0, 2.8, 8.2, 3.6, 4.6, murals=(0, 0), masts=1, cornice=1.1, glyphs=True, batter=.6)
    top = block(s, st, -11.2, 11.2, 5.6, 11.2, 7.6, cornice=1.1, parapet=.7, S=[door(st, 0, 2.2, 3.8), door(st, -7.2, 1.8, 3.4), door(st, 7.2, 1.8, 3.4)] + [small_window(st, q, 2.4) for q in (-4, 4)] + [small_window(st, q, 5.4, .9, 1.2) for q in (-9, -6, -3, 0, 3, 6, 9)], N=[small_window(st, q, 5.2) for q in (-8, -4, 0, 4, 8)], E=[small_window(st, 0, 5.2)], W=[small_window(st, 0, 5.2)])
    for k in (-1, 1):
        a, b = sorted((k * 11.2, k * 7.4))
        i = "E" if k < 0 else "W"
        low = block(s, st, a, b, -8.2, 5.6, 4.2, cornice=.8, parapet=.6, skip="N", S=[], **{i: [door(st, q, 1.7, 3.2) for q in (-4.6, 0, 4.4)] + [small_window(st, q, 2.2) for q in (-2.3, 2.2)]}, **{("W" if k < 0 else "E"): [small_window(st, q, 2.6) for q in (-4, 0, 4)]})
        if s.detail < 2:
            with s.at(k * 9.4, 1.8, 90, low, .9): t.spear_rack(s, 1.8, 6, 1, (st.emblem,))
            with s.at(k * 9.4, -3.6, 0, low, .8): t.sacks(s, 3)
    n.hall(s, st, -5.0, 5.0, 3.0, 5.6, 3.9, 4, 1, .1, .34, screen=False, cornice=.8, beam=.5)
    if s.detail < 2:
        for x, y in ((-3.6, -4.8), (0, -5.4), (3.6, -4.8)):
            with s.at(x, y, 0, .1): t.dummy(s)
        with s.at(-5.4, 1.4, 0, .1): t.spear_rack(s, 2.2, 8, 3, (st.emblem, 34, 9))
        with s.at(5.4, 1.4, 0, .1): t.spear_rack(s, 2.2, 8, 3, (9, st.emblem, 34))
        with s.at(-1.8, 2.0, 0, .1): t.armour_stand(s)
        with s.at(1.8, 2.0, 0, .1): t.armour_stand(s)
        with s.at(5.8, -7.0, 90, .1): t.bench(s, 1.8)
        with s.at(-5.8, -7.0, 0, .1): t.vases(s, 3, 1.2, .4)
        greenery(s, 11.4, 4.2, 1.2), greenery(s, -11.4, -5.0, 1.1, 24, .2)
    with s.here(0, -1.2, .05): t.pedestal(s, 1.6, None, 1.4, st.stone)
    with s.here(0, -1.2, 1.4, 0, .62): n.sphinx(s, 1.0, SAND, base=False)
    palm(s, -9.4, -10.4, 8.4), palm(s, 9.4, -10.4, 7.6)
    drape(s, -3.4, 5.58, 7.0, w=1.3, h=2.0, emblem=st.emblem), drape(s, 3.4, 5.58, 7.0, w=1.3, h=2.0, emblem=st.emblem)
    colours(s, st, -10.2, 10.2, top, 5.4, (3.2, 1.9), garrison=(10.2, 10.2, top, 5.4))


def range_nile(s, st):
    """The shooting ground beside the river: a hall in front, targets against a mud wall."""
    floor(s, -13.3, 13.3, -13.3, 13.3, "earth", (.80, .70, .48), ragged=.6)
    enclosure(s, MUD, [(13.0, -7.0), (13.0, 13.0), (-13.0, 13.0), (-13.0, -7.0)], 2.8, .7, "daub", (.88, .74, .54), None)
    s.use("fixed", (.88, .74, .52)), s.poly([vec(-9.8, -6, .14), vec(9.8, -6, .14), vec(9.8, 10.4, .14), vec(-9.8, 10.4, .14)], "earth")
    top = block(s, st, -13.0, -5.4, -13.0, -7.0, 5.4, cornice=.9, parapet=.7, S=[door(st, 1.6, 1.8, 3.4), small_window(st, -1.8, 2.4)], N=[door(st, 0, 1.8, 3.4)], W=[small_window(st, 0, 2.4)], E=[small_window(st, 0, 3.4)])
    n.hall(s, st, -5.4, 13.0, -12.4, -7.2, 4.0, 7, 2, .1, .36, screen=False, cornice=.9, beam=.5)
    terrace(s, st, -9.2, -10.0, top, 4.4, 3.4, "player")
    for x in (-8.6, -2.9, 2.9, 8.6):
        with s.at(x, 10.0, s.chance(-4, 4), .1, 1.1): t.butt(s, .85)
    if s.detail < 2:
        for x in (-5.8, 5.8):
            with s.at(x, 7.0, 0, .1): t.dummy(s)
        for x in (-2.0, 3.0, 8.0):
            with s.at(x, -5.8, 0, .1): t.barrel(s, .32, .8, st.wood)
            s.use("fixed", (.86, .78, .62))
            for i in range(9):
                a, q = s.chance(0, 6.3), s.chance(0, .32)
                s.bar(vec(x + math.cos(a) * q, -5.8 + math.sin(a) * q, .6), vec(x + math.cos(a) * q * 2, -5.8 + math.sin(a) * q * 2, 2.5), .05, .05)
        with s.at(-11.6, -1.0, 90, .1): t.spear_rack(s, 2.4, 6, 2, (st.emblem, 34))
        with s.at(11.6, 1.0, -90, .1): t.bench(s, 2.2)
        with s.at(10.4, -9.8, 0, .1): t.table(s, 1.8, .8, .8)
        with s.at(4.0, -9.8, 0, .1): t.crate(s)
        greenery(s, 13.3, 9.0, 1.2), greenery(s, -13.4, 3.0, 1.1)
    palm(s, -11.4, 10.8, 9.0), palm(s, 11.4, 11.0, 8.0), palm(s, 11.6, -4.6, 7.4), palm(s, -11.6, -4.8, 8.2)
    drape(s, -11.9, -12.98, 4.8, w=1.2, h=2.7, emblem=st.emblem), drape(s, -6.4, -12.98, 4.8, w=1.0, h=2.7, emblem=st.emblem)
    colours(s, st, -12.0, -8.0, top, 5.4, (3.0, 1.8), garrison=(12.6, 12.6, 2.8, 5.4))


def stable_nile(s, st, elephants=False):
    """Boxes around a yard; the elephants get higher gates and a pool."""
    x, y = (15.2, 14.2) if elephants else (12.3, 12.3)
    floor(s, -x, x, -y, y, "earth", (.80, .67, .48))
    wide, high, tall = (4.0, 6.2, 8.2) if elephants else (2.3, 3.5, 5.0)
    count = 4 if elephants else 5
    spots = [(-1 + 2 * (i + .5) / count) * (x - (5.4 if elephants else 5.0)) for i in range(count)]
    box = lambda c: dict(gate(st, c, wide, high, frame="stone", thick=.3, deep=.8))
    deep = 7.4 if elephants else 6.0
    top = block(s, st, -x + .3, x - .3, y - .3 - deep, y - .3, tall, cornice=1.1, parapet=.6, S=[box(c) for c in spots], N=[small_window(st, c, tall * .62) for c in spots], E=[small_window(st, 0, tall * .6)], W=[small_window(st, 0, tall * .6)])
    side = 6.4 if elephants else 5.0
    for k in (-1, 1):
        a, b = sorted((k * (x - .3), k * (x - .3 - side)))
        long = 2 * y - .6 - deep
        m = 3 if elephants else 4
        cs = [(-1 + 2 * (i + .5) / m) * (long / 2 - .4) for i in range(m)]
        block(s, st, a, b, -y + .3, y - .3 - deep, tall - 1.2, cornice=.9, parapet=.5, skip="N", S=[small_window(st, 0, 2.6, 1.0, 1.2)], **{("E" if k < 0 else "W"): [box(c) if not elephants else dict(box(c), h=high - .8) for c in cs]}, **{("W" if k < 0 else "E"): [small_window(st, c, 3.4) for c in cs]})
        q = k * (x - .3 - side / 2)
        drape(s, q - 1.9, -y + .28, tall - 1.8, w=1.2, h=2.8, emblem=36 if elephants else 5), drape(s, q + 1.9, -y + .28, tall - 1.8, w=1.2, h=2.8, emblem=36 if elephants else 5)
        terrace(s, st, q, -2.0, tall - 1.2, side - 1.6, 5.0)
    g0 = x - .3 - side
    enclosure(s, st, [(-g0, -y + .8), (-3.0, -y + .8)], 3.0, coping=None), enclosure(s, st, [(3.0, -y + .8), (g0, -y + .8)], 3.0, coping=None)
    for k in (-1, 1):
        block(s, st, *sorted((k * 4.4, k * 2.6)), -y + .2, -y + 2.0, 5.0 if elephants else 4.2, cornice=.8, batter=.2)
    if s.detail < 2:
        if elephants:
            n.lotus_pool(s, 0, -3.0, 6.4, 4.4, st, .02)
        else:
            with s.at(0, -2.0, 0, .1): t.trough(s, 3.0, .8, .6, st.stone)
        with s.at(-g0 + 1.8, y - deep - 1.8, 5, .1): t.hay(s, 1.6, 1.0, .9)
        with s.at(g0 - 1.8, y - deep - 1.9, -10, .1): t.hay(s, 1.5, .9, .8)
        with s.at(g0 - 2.4, -y + 4.4, 60, .1): t.cart(s, st.wood)
        with s.at(-g0 + 1.8, -y + 4.0, 0, .1): t.haystack(s, 1.3, 2.7)
        with s.at(1.6, y - deep - 1.4, 0, .1): t.sacks(s, 4)
        with s.at(-1.6, y - deep - 1.2, 0, .1): t.vases(s, 3, 1.2, .3)
        if elephants:
            with s.at(-g0 + 1.4, -1.0, 90, .1): t.logs(s, 7, 2.6, .26)
        greenery(s, x, y * .6, 1.2), greenery(s, -x, -y * .5, 1.2, 26, .2)
    palm(s, -g0 + 1.2, .6, 8.6), palm(s, g0 - 1.2, .8, 9.6)
    colours(s, st, -x + 1.6, y - 1.6, top, 5.4, (3.2, 1.9), garrison=(x - 1.6, y - 1.6, top, 5.4))


def arsenal_nile(s, st):
    """The workshop of the engineers."""
    floor(s, -14.8, 14.8, -14.8, 14.8, "earth", (.80, .68, .50))
    top = block(s, st, -14.4, 1.4, -3.4, 14.4, 8.6, cornice=1.4, parapet=.8, S=[gate(st, -3.8, 4.8, 6.4), gate(st, 3.6, 4.8, 6.4)], W=[small_window(st, q, 5.0, 1.1, 1.5) for q in (-6, -2, 2, 6)], N=[small_window(st, q, 5.0, 1.1, 1.5) for q in (-4, 0, 4)], E=[door(st, -6.6, 2.0, 3.6), small_window(st, 2, 5.6, 1.1, 1.5)], floor=("daub", st.flat[1]))
    low = block(s, st, 1.4, 14.4, 6.6, 14.4, 5.0, cornice=1.0, parapet=.6, skip="W", S=[gate(st, 1.6, 3.6, 4.0, frame="wood", wood=st.wood), small_window(st, -3.4, 2.4)], N=[small_window(st, q, 2.8) for q in (-3, 1, 5)], E=[small_window(st, 0, 2.6)])
    n.shade_roof(s, 3.0, 14.2, .2, 6.4, 0, 4.4, lean=.8)
    n.shade_roof(s, -11.6, -1.6, 4.0, 11.6, top, 3.2, cloth=None)
    with s.here(-10.0, -9.6, .1, 8): h.engine_frame(s, st)
    with s.at(3.4, -9.2, -90, .1, 1.1): t.crane(s, 6.0, 3.6, st.wood)
    if s.detail < 2:
        with s.at(11.0, -11.6, 4, .1): t.timber(s, 18, 3.6)
        with s.at(11.4, -7.2, -4, .1): t.logs(s, 9, 3.6, .28, peeled=True)
        for i in range(3):
            with s.at(13.2, -2.6 + .8 * i, 72, .1): t.wheel(s, .9)
        with s.at(-3.4, -12.6, 10, .1): t.blocks(s, 7, .8, st.stone)
        with s.at(5.6, 2.8, 0, .1): t.table(s, 2.4, 1.0, .9)
        with s.at(9.4, 2.8, 10, .1): t.anvil(s)
        with s.at(12.2, 4.6, 0, .1): t.spear_rack(s, 2.0, 7, 0)
        with s.at(-5.8, -5.4, 0, .1): t.boulders(s, 7, .3, .7)
        with s.at(7.6, -13.2, 20, .1): t.crate(s)
        with s.at(-13.2, -5.6, 0, .1): t.vases(s, 4, 1.4, .4)
        with s.at(-6.6, 7.6, 0, top, .9): t.timber(s, 9, 2.6)
        greenery(s, 14.8, 8, 1.3), greenery(s, -14.8, 2, 1.3)
    palm(s, 13.4, -13.4, 9.2), palm(s, -13.6, -12.8, 8.0)
    drape(s, -6.5, -3.42, 7.8, w=1.6, h=3.6, emblem=st.emblem)
    drape(s, -13.0, -3.42, 7.4, w=1.1, h=3.6, emblem=st.emblem), drape(s, 0, -3.42, 7.4, w=1.1, h=3.6, emblem=st.emblem)
    colours(s, st, -13.0, 13.0, top, 6.0, (3.6, 2.1), garrison=(13.0, 13.0, low, 5.6))


def tower_nile(s, st, kind="scout"):
    """A sloping tower of sandstone with a hollow cornice."""
    floor(s, -4.9, 4.9, -5.0, 5.0, *st.floor)
    slit = lambda c, z, a=.55, b=1.5: dict(c=c, z=z, w=a, h=b, look=("windows", 12), frame="none", deep=.6, sill=False)
    big_ = kind != "scout"
    w, high = 4.6, 14.6 if big_ else 14.0
    top = block(s, st, -w, w, -w, w, high, wall=st.fort, tint=st.fort_tint, batter=.85, cornice=1.5, parapet=1.1, base=(st.fort, shade_of(st.fort_tint, .88), 1.8), S=[slit(-2, 5.6), slit(2, 5.6), slit(0, 9.6)], E=[slit(0, 4.4), slit(-1.6, 8.6), slit(1.6, 11.2)], N=[slit(0, 6), slit(0, 10.4)], W=[slit(0, 4.4), slit(1.6, 8.6), slit(-1.6, 11.2)])
    n.door_frame(s, st, 0, -w + .1, 2.0, 3.5, 0, .5, .4, sun=True, high=1.0)
    s.use("fixed", (1, 1, 1)), s.picture(vec(-1.0, -w - .02, 0), vec(1.0, -w - .02, 0), vec(1.0, -w - .02, 3.5), vec(-1.0, -w - .02, 3.5), "doors", 3)
    face = lambda z: -w + .85 * z / high
    if s.detail < 2:
        for a in range(4):
            with s.here(0, 0, 0, 90 * a): n.signs(s, -3.4, 3.4, 12.0, 12.9, face, "lotus", (.40, .62, .54), .9)
    q = w - 1.35
    if not big_:
        for x in (-q, q):
            for y in (-q, q):
                s.column(vec(x, y, top), 3.4, .36, "papyrus", st.column, second=st.more["capital"])
        s.use("fixed", st.stone), s.block(-q - .5, q + .5, -q - .5, q + .5, top + 3.4, top + 3.9, "stone", "TBNESW")
        n.cavetto(s, -q - .5, q + .5, -q - .5, q + .5, top + 3.9, .8, st.more["lip"])
        s.use("fixed", st.flat[1]), s.quad(vec(-q - .5, -q - .5, top + 4.5), vec(q + .5, -q - .5, top + 4.5), vec(q + .5, q + .5, top + 4.5), vec(-q - .5, q + .5, top + 4.5), "daub")
    else:
        with s.here(0, 0, top + .05, 0, .8 if kind == "bolt" else .9): h.machine(s, kind)
        for x in (-q, q):
            with s.at(x, q, 0, top): t.boulders(s, 5, .22, .4) if kind == "artillery" else t.vases(s, 3, .6, .3, forms=("amphora",))
    if s.detail < 2:
        with s.at(3.4, -5.4, 20, .1): t.vases(s, 3, 1.0, .3)
        greenery(s, 5.0, 3.0, 1.0), greenery(s, -5.0, -1.0, 1.0)
        shields_on(s, st, [(-2.6, face(4.4) - .05, 4.4, 0), (2.6, face(4.4) - .05, 4.4, 0)], .85)
    for a in (0, 90, 180, 270):
        with s.here(0, 0, 0, a): drape(s, 0, face(9) - .02, 11.6, w=1.6, h=3.6, emblem=st.emblem)
    if big_:
        colours(s, st, w - 1.4, w - 1.4, top, 6.2, (3.0, 1.8), garrison=(-w + 1.4, w - 1.4, top, 6.2))
    else:
        colours(s, st, 0, 0, top + 4.5, 5.0, (3.0, 1.8), garrison=(-w + 1.1, w - 1.1, top, 6.4))


def fortress_nile(s, st):
    """Buhen: buttressed walls of mud brick, a double tower gate of stone, the palace of the commander inside."""
    floor(s, -13.2, 13.2, -14.2, 14.2, *st.floor)
    f = st.but(fort="mudbrick", fort_tint=(.90, .74, .54), base="ashlar", base_tint=SAND, frieze=None)
    X0, Y0, walk = 12.6, 13.4, 9.0
    for x0, x1, y0, y1, out in ((-X0, X0, -Y0 + 1.0, -Y0 + 3.4, "S"), (-X0, X0, Y0 - 2.4, Y0, "N"), (-X0, -X0 + 2.4, -Y0 + 3.4, Y0 - 2.4, "W"), (X0 - 2.4, X0, -Y0 + 3.4, Y0 - 2.4, "E")):
        parts = [(x0, -4.4), (4.4, x1)] if out == "S" else [(x0, x1)]
        for a, b in parts:
            mass(s, f, a, b, y0, y1, walk, roof="flat", wall=f.fort, tint=f.fort_tint, base=("ashlar", SAND, 2.0), parapet=.8, merlon=False, quoins=False, floor=("paving", st.floor[1]))
            s.merlons(*g.rim(a, b, y0, y1)[out], walk + .8, "round", 1.1, 1.4, .7, .45, f.fort, f.fort_tint)
        if s.detail < 2:                             # buttresses
            a, b = g.rim(x0, x1, y0, y1)[out]
            long = math.dist(a, b)
            k = round(long / 3.6)
            for i in range(k + 1):
                c = (a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k)
                if out == "S" and abs(c[0]) < 5.0:
                    continue
                s.use("fixed", shade_of(f.fort_tint, .97)), s.block(c[0] - .55, c[0] + .55, c[1] - .55, c[1] + .55, -1, walk + 1.0, f.fort, taper=.10)
    for x, y in ((-X0 + 1.9, -Y0 + 2.6), (X0 - 1.9, -Y0 + 2.6), (X0 - 1.9, Y0 - 1.9), (-X0 + 1.9, Y0 - 1.9)):
        with s.here(x, y):
            top = block(s, st, -2.5, 2.5, -2.5, 2.5, 13.4, wall=f.fort, tint=f.fort_tint, base=("ashlar", SAND, 2.6), batter=.45, cornice=1.2, parapet=.9, S=[dict(c=0, z=6, w=.6, h=1.6, look=("windows", 12), frame="none")], E=[dict(c=0, z=6, w=.6, h=1.6, look=("windows", 12), frame="none")], W=[dict(c=0, z=6, w=.6, h=1.6, look=("windows", 12), frame="none")], N=[dict(c=0, z=6, w=.6, h=1.6, look=("windows", 12), frame="none")])
            teeth(s, st, -2.0, 2.0, -2.0, 2.0, top + .9, "round", f.fort_tint, f.fort, wide=.9, high=1.1, gap=.6)
            drape(s, 0, -2.2 if y < 0 else 2.2, 12.0, 0 if y < 0 else 180, 1.6, 4.0, st.emblem)
            if y > 0:
                colours(s, st, 0, 0, top, 6.8, (3.2, 1.9))
    n.pylon(s, st, 0, -Y0 - .4, 13.4, 3.8, 12.6, 4.0, 5.6, murals=(0, 0), masts=1, cornice=1.5)
    top = block(s, st, -7.4, 7.4, 2.0, 10.4, 7.6, cornice=1.3, parapet=.8, S=[door(st, 0, 2.4, 4.0), small_window(st, -5.4, 2.4), small_window(st, 5.4, 2.4)] + [small_window(st, q, 5.4) for q in (-5.4, -2.7, 2.7, 5.4)], N=[small_window(st, q, 5.2) for q in (-5, 0, 5)], E=[small_window(st, q, 5.2) for q in (-2, 2)], W=[small_window(st, q, 5.2) for q in (-2, 2)])
    up = block(s, st, -4.6, 4.6, 4.0, 9.6, 4.6, top, cornice=1.1, parapet=.7, base=False, S=[small_window(st, q, 1.8, .9, 1.4) for q in (-2.6, 0, 2.6)], N=[small_window(st, q, 1.8) for q in (-2.6, 2.6)], E=[small_window(st, 0, 1.8)], W=[small_window(st, 0, 1.8)])
    n.hall(s, st, -4.6, 4.6, -1.4, 2.1, 4.6, 4, 1, .15, .44, screen=False, cornice=1.0, beam=.6)
    for k in (-1, 1):
        with s.here(k * 2.6, -5.4, .1, 0, .8): n.sphinx(s, 1.0, SAND)
    if s.detail < 2:
        for x in (-6.6, 6.6):
            with s.at(x, -5.4, 0, .1): t.dummy(s)
            with s.at(x * 1.24, -1.4, 90 if x < 0 else -90, .1): t.spear_rack(s, 2.4, 8, 3, (st.emblem, 9, 34))
        with s.at(8.8, -8.4, 0, .1): t.vases(s, 4, 1.4, .5)
        with s.at(-8.6, -8.4, 0, .1): t.sacks(s, 5)
        greenery(s, 13.4, 3, 1.3), greenery(s, -13.4, -4, 1.3)
    palm(s, -8.8, 1.0, 8.6), palm(s, 8.9, 1.2, 9.6)
    drape(s, -3.9, 1.98, 6.8, w=1.3, h=2.6, emblem=st.emblem), drape(s, 3.9, 1.98, 6.8, w=1.3, h=2.6, emblem=st.emblem)
    colours(s, st, -3.6, 8.6, up, 6.4, (4.0, 2.4), garrison=(3.6, 8.6, up, 6.2))


# Temples and halls ---------------------------------------------------------------------------------------------------------------------------------------------------

def temple_nile(s, st, w=18.4, d=36.0, h=12.6):
    """Pylon, open court with columns, hall of columns, the dark house of the god."""
    x, y = w / 2, d / 2
    floor(s, -x - .2, x + .2, -y, y, *st.floor)
    front = -y + 7.0
    n.pylon(s, st, 0, front, w, 4.4, h, 4.2, h * .50, murals=(0, 0), masts=2, cornice=1.8)
    tint = st.fort_tint
    y0, y1 = front + 4.4, y - 13.0                   # the court
    e = x - 1.1
    for k in (-1, 1):
        s.use("fixed", tint)
        a, b = ((k * e, y1), (k * e, y0)) if k < 0 else ((k * e, y0), (k * e, y1))
        s.wall(a, b, -1, 6.6, "ashlar_fine", back=.8)
        n.cavetto(s, *sorted((k * e, k * (e - .8))), y0, y1, 6.6, 1.0, st.more["lip"], sides="E" if k > 0 else "W")
        s.use("fixed", (1, .97, .92))
        if s.detail < 2:
            p = [vec(k * (e + .03), y1 - .6, 1.2), vec(k * (e + .03), y0 + .6, 1.2), vec(k * (e + .03), y0 + .6, 5.8), vec(k * (e + .03), y1 - .6, 5.8)]
            s.picture(*(p if k < 0 else [p[1], p[0], p[3], p[2]]), "murals", 0)
        m = max(3, round((y1 - y0) / 2.6))
        for i in range(m):
            s.column(vec(k * (e - 2.4), y0 + 1.0 + (y1 - y0 - 2.0) * i / (m - 1), .15), 4.8, .44, "papyrus", st.column, second=RED)
        s.use("fixed", st.stone), s.bar(vec(k * (e - 2.4), y0, 5.3), vec(k * (e - 2.4), y1, 5.3), .9, .8, "ashlar_fine", up=Z)
        s.use("fixed", shade_of(st.stone, .95))
        q = sorted((k * (e - 3.0), k * (e - .4)))
        s.block(q[0], q[1], y0, y1, 5.7, 6.1, "paving", "TBNESW")
    top = n.hall(s, st, -x + .4, x - .4, y1, y1 + 6.4, 7.4, 6, 2, .4, .62, screen=True, cornice=1.5)
    s.use("fixed", st.stone), s.block(-x + .2, x - .2, y1 - .3, y - .2, -1, .4, "ashlar_fine", cap_strip="paving")
    low = block(s, st, -x + .9, x - .9, y1 + 5.8, y - .2, 7.0, .4, cornice=1.4, wall="ashlar_fine", tint=tint, base=False, batter=.5, S=[])
    if s.detail < 2:
        for k in (-1, 1):
            f = lambda z: k * (x - .9 - .5 * (z - .4) / 7.0) + k * .03
            a, b = (y - .9, y1 + 7.0) if k < 0 else (y1 + 7.0, y - .9)
            s.use("fixed", (1, .97, .92)), s.picture(vec(f(1.4), a, 1.4), vec(f(1.4), b, 1.4), vec(f(6.4), b, 6.4), vec(f(6.4), a, 6.4), "murals", 0)
        s.use("fixed", (1, .97, .92)), s.picture(vec(x - 1.8, y - .3, 1.4), vec(-x + 1.8, y - .3, 1.4), vec(-x + 1.8, y - .62, 6.4), vec(x - 1.8, y - .62, 6.4), "murals", 0)
    with s.here(0, (y0 + y1) / 2, .15): t.altar(s, 2.2, 1.6, 1.6, st.stone, "lotus")
    for k in (-1, 1):
        for i in range(2):
            with s.here(k * 3.1, -y + 2.6 + i * 3.6, .1, 0, .56): n.sphinx(s, 1.0, SAND)
        with s.here(k * (x - 2.6), front - 2.6, .1): t.obelisk(s, h * 1.02, 1.5, (.86, .62, .48))
        palm(s, k * (x - .8), -y + 2.0, 8.4)
    if s.detail < 2:
        with s.at(-1.5, (y0 + y1) / 2 + 1.6, 0, .1): t.vases(s, 2, .8, .3)
        greenery(s, x, y - 3, 1.2), greenery(s, -x, y - 6, 1.2, 26, .3)
    colours(s, st, 0, y - 2.0, .4 + 7.0, 6.2, (3.4, 2.0), garrison=(0, y1 + 8.4, .4 + 7.0, 5.6))
    return top


def serapeum(s, st):
    """The great temple of Serapis in Alexandria: a Greek house of the god on a high platform, courts and halls around it."""
    marble = (.92, .86, .74)
    c = st.but(order="corinthian", column=(.93, .87, .75), stone=marble, roof="tiles", roof_tint=(.80, .52, .34), thick=None, frieze="winged_suns", frieze_paint=(.30, .48, .54), accent=(.80, .60, .26), more={**st.more, "capital": (.86, .66, .34)})
    floor(s, -14.8, 14.8, -16.3, 16.3, *st.floor)
    s.use("fixed", SAND), s.block(-14.4, 14.4, -9.6, 16.0, -1.5, 2.6, "ashlar", cap_strip="paving", bevel=.1, split=3 if s.detail == 0 else 1)
    s.use("fixed", marble), s.steps(-4.6, 4.6, -15.2, -9.6, 0, 2.6, "S", "stone", 1.2)
    with s.here(0, 4.6, 2.6):
        big.temple(s, c, 13.4, 20.0, 4, 7, 7.0, .50, 2, fire=False, figures=3, banners=False)
    for k in (-1, 1):                                # halls with lotus columns at the sides
        with s.here(k * 11.9, 3.2, 2.6, 90 if k < 0 else -90):
            n.hall(s, st, -12.4, 12.4, -1.9, 1.6, 4.4, 9, 1, 0, .40, screen=False, cornice=.9, beam=.5)
        s.use("fixed", st.wall_tint)
        a, b = ((k * 13.9, 15.6), (k * 13.9, -9.2)) if k < 0 else ((k * 13.9, -9.2), (k * 13.9, 15.6))
        s.wall(a, b, 2.6, 7.6, st.wall, back=.5)
        with s.here(k * 7.2, -12.6, .1): t.obelisk(s, 13.0, 1.7, (.86, .62, .48))
        with s.here(k * 11.0, -12.4, .1, 0, .95): n.sphinx(s, 1.0, SAND)
        with s.here(k * 6.6, -7.2, 2.6, 0, .84): n.colossus(s, 1.0, SAND)
        palm(s, k * 13.4, -14.8, 9.4)
        s.flag(vec(k * 9.2, -9.0, 2.6), 10.5, (2.0, 4.6), 0, hang=True, emblem=st.emblem, r=.13)
    if s.detail < 2:
        with s.at(0, -7.4, 0, 2.6, 1.1): t.altar(s, 1.7, 1.0, 1.1, marble, "lotus")
        greenery(s, 14.8, 4, 1.4, 30, .2), greenery(s, -14.8, -4, 1.4, 30, .2)
    colours(s, st, 0, 12.6, 12.2, 6.0, (3.6, 2.2), garrison=(0, 15.2, 2.6, 9.0))


def kiosk_isis(s, st):
    """The pavilion of Philae as a holy place."""
    floor(s, -9.3, 9.3, -15.4, 15.4, *st.floor)
    n.kiosk(s, st, 0, 4.0, 14.0, 19.0, 9.0, 4, 5, 0, .78)
    for k in (-1, 1):
        for y in (-13.0, -9.4):
            with s.here(k * 3.6, y, .1, 0, .62): n.sphinx(s, 1.0, SAND)
        palm(s, k * 7.8, -12.6, 9.4), palm(s, k * 8.4, -8.2, 7.4)
        with s.here(k * 6.4, -6.8, .1): t.obelisk(s, 10.4, 1.3, (.86, .62, .48))
        s.flag(vec(k * 2.6, -7.2, 0), 9.4, (1.6, 4.0), 0, hang=True, emblem=st.emblem, r=.12)
    with s.here(0, 5.0, .5): t.altar(s, 2.4, 1.6, 1.6, st.stone, "lotus")
    with s.here(0, 9.4, .5, 0, .8): n.colossus(s, 1.0, SAND)
    if s.detail < 2:
        with s.at(2.4, 4.6, 0, .5): t.vases(s, 3, 1.0, .4)
        greenery(s, 8.6, 14, 1.4, 30, .3), greenery(s, -8.6, 13, 1.4, 30, .3)
    s.flag(vec(0, 13.6, 0), 15.0, (2.8, 2.8), 20, cloth=(.93, .90, .82), part=1, r=.10)


def library_nile(s, st):
    """The library of Alexandria: a front of tall columns, reading halls around a garden, a round hall of scrolls behind."""
    marble = (.93, .87, .75)
    c = st.but(order="corinthian", column=marble, stone=marble, more={**st.more, "capital": (.86, .66, .34)}, frieze="winged_suns", frieze_paint=(.30, .48, .54))
    floor(s, -14.3, 14.3, -16.8, 16.8, *st.floor)
    s.use("fixed", SAND), s.block(-13.8, 13.8, -11.6, 16.4, -1.5, 1.4, "ashlar", cap_strip="paving", bevel=.08, split=3 if s.detail == 0 else 1)
    s.use("fixed", marble), s.steps(-5.6, 5.6, -15.0, -11.6, 0, 1.4, "S", "stone", 1.0)
    top = block(s, st, -13.4, 13.4, -7.4, -1.8, 9.0, 1.4, cornice=1.4, parapet=.7, base=("ashlar", SAND, 1.0), S=[door(c, 0, 2.6, 4.8, .05, steps=0, frame="stone")] + [window(st, q, 2.0, 1.2, 2.4, frame="stone") for q in (-10.6, -6.4, 6.4, 10.6)] + [small_window(st, q, 6.4, 1.1, 1.4) for q in (-10.6, -6.4, -2.6, 2.6, 6.4, 10.6)], N=[small_window(st, q, 5.8, 1.1, 1.6) for q in (-9, -3, 3, 9)], E=[small_window(st, 0, 5.8)], W=[small_window(st, 0, 5.8)])
    e = colonnade(s, c, (-7.4, -10.4), (7.4, -10.4), 6, 8.2, 1.4, .56)
    s.use("fixed", (.84, .56, .36))
    pediment_roof(s, c.but(roof="tiles", roof_tint=(.80, .52, .34), thick=None), -8.2, 8.2, -11.1, -7.0, e, 2.6, False, figures=5)
    for k in (-1, 1):
        a, b = sorted((k * 13.4, k * 8.8))
        low = block(s, st, a, b, -1.8, 9.6, 6.2, 1.4, cornice=1.1, parapet=.6, base=("ashlar", SAND, 1.0), skip="S", N=[small_window(st, 0, 2.8)], **{("E" if k < 0 else "W"): [door(st, q, 1.8, 3.4, .05, steps=0) for q in (-3, 3)] + [small_window(st, 0, 2.6)]}, **{("W" if k < 0 else "E"): [small_window(st, q, 3.4, 1.0, 1.5) for q in (-4, -1.3, 1.3, 4)]})
        with s.here(k * 7.8, 3.6, 1.4, 90 if k < 0 else -90): n.hall(s, st, -5.2, 5.2, -.6, 1.1, 4.2, 5, 1, 0, .34, screen=False, cornice=.8, beam=.5)
        for y in (-14.6,):
            with s.here(k * 10.6, y, .1, 0, .9): n.sphinx(s, 1.0, SAND)
        with s.here(k * 7.8, -13.4, .1): t.statue(s, t.SAGE if k < 0 else t.GODDESS, "idle.civil", size=1.5, high=2.4, tint=t.MARBLE, strip="marble", base=marble, wide=2.2)
        drape(s, k * 12.4, -7.42, 9.4, w=1.3, h=4.4, emblem=st.emblem), drape(s, k * 8.6, -7.42, 9.4, w=1.3, h=4.4, emblem=st.emblem)
    # the round hall with its light on top
    r = 5.6
    y = 10.6
    nn = s.segments(40, 22, 12)
    s.use("fixed", st.wall_tint), s.lathe(vec(0, y, 1.4), [(r, 0), (r, 8.4)], "ashlar_fine", nn)
    big.ring(s, c, r + .3, 14 if s.detail < 2 else 8, 6.6, 1.4, .34, y=y)
    s.use("fixed", st.more["lip"]), s.lathe(vec(0, y, 9.8), [(r, 0), (r + .5, .3), (r + .5, .7), (r - .2, .8)], "stone", nn)
    s.use("fixed", (.36, .56, .56))
    s.lathe(vec(0, y, 10.4), [(r - .1, 0), (r * .94, 1.4), (r * .78, 2.8), (r * .52, 3.9), (r * .28, 4.4)], "bronze", nn)
    s.use("fixed", t.GOLD), s.lathe(vec(0, y, 14.7), [(r * .28, 0), (r * .30, .3), (.3, .6), (.5, 1.1), (.02, 2.2)], "bronze", s.segments(16, 9, 5))
    n.lotus_pool(s, 0, 1.6, 4.4, 2.6, st, 1.42)
    if s.detail < 2:
        palm(s, -4.4, 4.0, 7.6), palm(s, 4.4, 4.2, 8.4), palm(s, -4.6, -.6, 6.4)
        with s.at(3.4, -.4, 0, 1.42): t.bench(s, 1.6, marble, True)
        with s.at(-2.6, -8.6, 0, 1.42, .9): t.table(s, 1.4, .8, .8)
        for k in (-1, 1):                            # scrolls in baskets
            with s.here(k * 3.6, -8.2, 1.42):
                s.use("fixed", (.66, .46, .28)), s.lathe(vec(0, 0, 0), [(.46, 0), (.5, .9), (.44, .9)], "wicker", 9)
                s.use("fixed", (.93, .86, .68))
                for i in range(7):
                    a = i * 2.4
                    s.pole(vec(math.cos(a) * .24, math.sin(a) * .24, .5), vec(math.cos(a) * .34, math.sin(a) * .34, 1.5), .11, .11, "linen", 6)
        greenery(s, 14.0, 8, 1.4, 30, .2), greenery(s, -14.0, 2, 1.4, 30, .2)
    colours(s, st, -12.2, -3.0, top, 6.2, (3.6, 2.1), garrison=(12.2, -3.0, top, 6.0))


def pharos(s, st):
    """The lighthouse of Alexandria: square, eight-sided and round, a fire and a god on top."""
    white = (.94, .89, .78)
    disc(s, 13.6, "rubble", (.76, .68, .55), 1.0, deep=6.0)
    s.use("fixed", SAND), s.block(-10.2, 10.2, -10.2, 10.2, -4, 3.4, "ashlar", cap_strip="paving", bevel=.12, taper=.2, split=3 if s.detail == 0 else 1)
    teeth(s, st, -10.0, 10.0, -10.0, 10.0, 3.4, "square", white, "ashlar_fine", wide=1.2, high=1.0, gap=1.0, thick=.4)
    s.use("fixed", white), s.steps(-2.4, 2.4, -13.4, -10.0, .6, 3.4, "S", "stone", .7)
    win = lambda c, z: window(st, c, z, .8, 1.5, frame="stone", stone=white)
    tint, w, h1 = (.95, .91, .80), 5.6, 20.0
    top = mass(s, st, -w, w, -w, w, h1, 3.4, roof="flat", wall="ashlar_fine", tint=tint, base=("ashlar", SAND, 2.0), batter=.9, parapet=.2, merlon=False, quoins=white, S=[door(st, 0, 2.4, 4.4, .05, steps=0, frame="stone", stone=white, pediment=True)] + [win(q, z) for z in (7, 11, 15) for q in (-2.4, 2.4)], **{k: [win(q, z) for z in (4, 8, 12, 16) for q in (-2.4, 2.4)] for k in "ENW"})
    q = w - .9
    ledge(s, -q, q, -q, q, top - .8, .8, .7, white), teeth(s, st, -q - .6, q + .6, -q - .6, q + .6, top, "square", white, "ashlar_fine", wide=.9, high=1.1, gap=.7, thick=.35)
    for x in (-q, q):                                # tritons blow their horns at the corners
        for y in (-q, q):
            with s.here(x, y, top, math.degrees(math.atan2(x, -y))): t.person(s, t.HERO, "idle.civil", .2, .8, t.BRONZE, "bronze") if s.detail < 2 else None
    eight = lambda r, z: [vec(r * math.cos(math.pi / 8 + math.pi / 4 * i), r * math.sin(math.pi / 8 + math.pi / 4 * i), z) for i in range(8)]
    a, b = eight(3.9, top), eight(3.4, top + 10.6)
    s.use("fixed", tint)
    for i in range(8):
        j = (i + 1) % 8
        s.quad(a[i], a[j], b[j], b[i], "ashlar_fine", 1, 3)
        if s.detail < 2:
            for z in (2.6, 6.4):
                m = lambda f, zz: (a[i] + (a[j] - a[i]) * f) * (1 - zz / 10.6) + (b[i] + (b[j] - b[i]) * f) * (zz / 10.6)
                o = (a[i] + a[j]) / 2 * vec(1, 1, 0)
                o = o / float((o ** 2).sum()) ** .5 * .03
                s.use("fixed", (1, 1, 1)), s.picture(m(.36, z) + o, m(.64, z) + o, m(.64, z + 1.4) + o, m(.36, z + 1.4) + o, "windows", 12), s.use("fixed", tint)
    s.use("fixed", white)
    t2 = top + 10.6
    s.lathe(vec(0, 0, t2), [(3.4, -.2), (4.1, .2), (4.1, .8), (2.4, .8)], "stone", 8, start=math.pi / 8)
    s.lathe(vec(0, 0, t2 + .8), [(2.3, 0), (2.2, 4.6), (2.7, 4.8), (2.7, 5.2), (.1, 5.2)], "ashlar_fine", s.segments(24, 14, 8))
    t3 = t2 + 6.0
    m = 8
    for i in range(m):
        s.column(vec(2.1 * math.cos(2 * math.pi * i / m), 2.1 * math.sin(2 * math.pi * i / m), t3), 3.0, .26, "corinthian" if s.detail == 0 else "plain", white)
    with s.here(0, 0, t3): t.brazier(s, 1.2)
    with s.here(0, 0, t3 + 1.0): t.embers(s, 1.1)
    s.use("fixed", white), s.lathe(vec(0, 0, t3 + 3.0), [(2.5, 0), (2.6, .5), (1.8, 1.1), (.8, 1.8), (.7, 2.4), (.1, 2.4)], "stone", s.segments(24, 14, 8))
    with s.here(0, 0, t3 + 5.4): t.person(s, t.HERO, "idle.spear", .1, 1.2, t.GOLD, "bronze")
    if s.detail < 2:
        for x, y, r in ((-11, -8, 1.6), (11.5, -5, 1.4), (10.5, 8, 1.8), (-10, 9, 1.5), (0, 12.4, 1.5), (-12.6, 1, 1.3)):
            with s.here(x, y, .2): t.boulders(s, 4, r * .5, r)
        with s.at(-7.6, -7.8, 0, 3.4): t.vases(s, 4, 1.4, .5)
        with s.at(7.6, -7.6, 0, 3.4): t.firewood(s, 2.2, 5)
        with s.at(7.8, -4.8, 90, 3.4): t.firewood(s, 2.2, 5)
        with s.at(-7.8, 5.6, 0, 3.4): t.crane(s, 4.0, 2.4, st.wood)
    with s.here(4.8, -10.8, 3.4 - 3.3): n.colossus(s, 1.0, SAND)
    with s.here(-4.8, -10.8, 3.4 - 3.3): n.colossus(s, 1.0, SAND)
    for a in (0, 90, 180, 270):
        with s.here(0, 0, 0, a): drape(s, 0, -w + .55, 3.4 + 14.0, w=2.0, h=5.4, emblem=st.emblem)
    for x in (-9.0, 9.0):
        colours(s, st, x, -9.0, 3.4, 8.0, (3.4, 2.0))
    s.flag(vec(8.8, 8.8, 3.4), 9.0, (2.8, 2.8), 20, cloth=(.93, .90, .82), part=1, r=.1)


# Centre and wonder ---------------------------------------------------------------------------------------------------------------------------------------------------------

def centre_nile(s, st):
    """The heart of a town: a pylon with an avenue of sphinxes, a hall of columns, market awnings and gardens."""
    X0, Y0 = 20.2, 16.2
    floor(s, -X0, X0, -Y0, Y0, *st.floor)
    # the palace behind: hall of columns between two wings
    n.pylon(s, st, 0, -1.6, 20.0, 3.8, 13.0, 4.6, 6.2, murals=(0, 0), masts=2, cornice=1.9)
    s.use("fixed", st.stone), s.block(-9.6, 9.6, 2.2, 15.8, -1, .5, "ashlar_fine", cap_strip="paving")
    top = n.hall(s, st, -8.8, 8.8, 2.4, 9.0, 8.0, 6, 2, .5, .62, screen=False, cornice=1.6)
    house = block(s, st, -8.2, 8.2, 9.0, 15.8, 9.6, .0, cornice=1.6, parapet=.8, N=[small_window(st, q, 5.4, 1.0, 1.5) for q in (-5.4, -1.8, 1.8, 5.4)], E=[small_window(st, 0, 5.4)], W=[small_window(st, 0, 5.4)])
    up = block(s, st, -5.0, 5.0, 10.2, 15.2, 4.4, house, cornice=1.1, parapet=.7, base=False, S=[small_window(st, q, 1.6, .9, 1.4) for q in (-3, -1, 1, 3)], N=[small_window(st, q, 1.6, .9, 1.4) for q in (-3, 0, 3)], E=[small_window(st, 0, 1.6)], W=[small_window(st, 0, 1.6)])
    for k in (-1, 1):
        a, b = sorted((k * (X0 - .4), k * 10.2))
        first = block(s, st, a, b, 5.0, 15.8, 5.0, cornice=1.0, parapet=.7, S=[door(st, k * -1.6, 2.0, 3.6), small_window(st, k * 2.4, 2.4)], N=[small_window(st, q, 2.8) for q in (-2.6, 2.6)], **{("W" if k < 0 else "E"): [small_window(st, q, 2.8) for q in (-3.4, 0, 3.4)]})
        a, b = sorted((k * (X0 - 1.2), k * 13.8))
        second = block(s, st, a, b, 9.0, 15.2, 4.0, first, cornice=.9, parapet=.7, base=False, S=[small_window(st, q, 1.5) for q in (-1.6, 1.6)], N=[small_window(st, 0, 1.5)], **{("W" if k < 0 else "E"): [small_window(st, q, 1.5) for q in (-1.6, 1.6)], ("E" if k < 0 else "W"): [door(st, 1.6, 1.5, 2.8, .05, steps=0)]})
        n.catcher(s, st, k * 16.8, 13.4, second, 2.2)
        terrace(s, st, k * 15.2, 6.8, first, 5.4, 2.8, "player")
        # little houses and a colonnade at the square
        a, b = sorted((k * (X0 - .4), k * 15.6))
        low = block(s, st, a, b, -9.4, 5.0, 4.4, cornice=.8, parapet=.6, skip="N", S=[small_window(st, 0, 2.4)], **{("E" if k < 0 else "W"): [door(st, q, 1.8, 3.3) for q in (-4.6, 0, 4.6)] + [small_window(st, q, 2.3) for q in (-2.3, 2.3)], ("W" if k < 0 else "E"): [small_window(st, q, 2.6) for q in (-4.6, 0, 4.6)]})
        with s.here(k * 14.4, -2.2, 0, 90 if k < 0 else -90): n.hall(s, st, -7.0, 7.0, -.8, 1.1, 3.9, 6, 1, .1, .34, screen=False, cornice=.8, beam=.5)
        for i in range(3):
            with s.here(k * 3.0, -14.2 + i * 3.7, .1, 0, .68): n.sphinx(s, 1.0, SAND)
        with s.here(k * 6.2, -4.4, .1): t.obelisk(s, 14.6, 1.8, (.86, .62, .48))
        with s.here(k * 9.4, -3.6, .1, 0, 1.0): n.colossus(s, 1.0, SAND)
        drape(s, k * 17.8, -9.42, 4.0, w=1.5, h=2.6, emblem=st.emblem)
        s.flag(vec(k * 7.4, -14.8, 0), 11.0, (2.0, 4.8), 0, hang=True, emblem=st.emblem, r=.13)
        palm(s, k * 12.6, -11.8, 10.6), palm(s, k * 18.4, -12.2, 9.0), palm(s, k * 11.6, 3.2, 9.4)
        n.lotus_pool(s, k * 11.0, -7.4, 4.0, 3.0, st, .05)
        drape(s, k * 12.2, 4.98, 4.4, w=1.4, h=2.8, emblem=st.emblem)
    if s.detail < 2:
        with s.at(-15.6, -13.6, 12, .1, 1.1): t.stall(s, 2.8, 1.9, 2.7, goods=("figs", "grain", "fruit", "olives"), wood=st.wood)
        with s.at(15.6, -13.6, -12, .1, 1.1): t.stall(s, 2.8, 1.9, 2.7, (.32, .54, .56), goods=("fish", "grain", "oranges", "olives"), wood=st.wood)
        with s.at(9.6, -13.6, 0, .1): t.vases(s, 6, 2.2, .7)
        with s.at(-9.8, -13.6, 0, .1): t.sacks(s, 6)
        for x in (-2.7, 2.7):
            with s.at(x, -2.6, 0, .1): t.brazier(s, 1.2)
        greenery(s, X0, 10, 1.4, 30, .2), greenery(s, -X0, 2, 1.4, 30, .2), greenery(s, 0, 16.2, 1.4)
    colours(s, st, -3.8, 14.2, up, 6.4, (4.2, 2.5), garrison=(3.8, 14.2, up, 6.2))


def wonder_nile(s, st):
    """The temple of Horus at Edfu with its great pylon, court, halls and an avenue of sphinxes."""
    X0, Y0 = 23.6, 32.6
    floor(s, -X0, X0, -Y0, Y0, *st.floor)
    tint = (.92, .79, .57)
    c = st.but(fort_tint=tint)
    front, h = -Y0 + 14.0, 25.0
    n.pylon(s, c, 0, front, 45.0, 8.0, h, 7.0, 11.4, murals=(0, 0), masts=2, cornice=3.0)
    # enclosing wall
    y0, y1 = front + 8.0, Y0 - .6
    for k in (-1, 1):
        e = 18.6
        s.use("fixed", tint)
        a, b = ((k * e, y1), (k * e, y0)) if k < 0 else ((k * e, y0), (k * e, y1))
        s.wall(a, b, -1, 10.4, "ashlar_fine", back=1.2, batter=.4)
        n.cavetto(s, *sorted((k * (e - .4), k * (e - 1.4))), y0, y1, 10.4, 1.4, st.more["lip"], sides="E" if k > 0 else "W")
        if s.detail < 2:
            f = lambda z: k * (e - .4 * (z + 1) / 11.4 + .04)
            for i in range(4):
                p0, p1 = y0 + .8 + (y1 - y0 - 1.6) * i / 4, y0 + .8 + (y1 - y0 - 1.6) * (i + .96) / 4
                a, b = (p1, p0) if k < 0 else (p0, p1)
                s.use("fixed", (1, .97, .92)), s.picture(vec(f(1.6), a, 1.6), vec(f(1.6), b, 1.6), vec(f(9.6), b, 9.6), vec(f(9.6), a, 9.6), "murals", 0)
        # columns of the court
        m = 6
        ym = y0 + 15.0
        for i in range(m):
            s.column(vec(k * 13.6, y0 + 1.6 + (ym - y0 - 2.4) * i / (m - 1), .2), 8.0, .80, "palm" if i % 2 else "lotus", st.column, second=st.more["capital"])
        s.use("fixed", st.stone), s.bar(vec(k * 13.6, y0, 8.8), vec(k * 13.6, ym, 8.8), 1.6, 1.2, "ashlar_fine", up=Z)
        s.block(*sorted((k * 12.8, k * 17.4)), y0, ym, 9.4, 9.9, "paving", "TBNESW")
        n.cavetto(s, *sorted((k * 12.8, k * 14.4)), y0, ym, 9.4, 1.2, st.more["lip"], sides="W" if k > 0 else "E")
    s.use("fixed", tint), s.wall((18.6, y1), (-18.6, y1), -1, 10.4, "ashlar_fine", back=1.2, batter=.4)
    n.cavetto(s, -18.2, 18.2, y1 - 1.4, y1 - .4, 10.4, 1.4, st.more["lip"], sides="N")
    s.use("fixed", st.stone), s.block(-16.6, 16.6, ym - .6, y1 - 1.4, -1, .7, "ashlar_fine", cap_strip="paving")
    top = n.hall(s, st, -15.4, 15.4, ym, ym + 9.0, 11.6, 6, 2, .7, 1.05, screen=True, cornice=2.4, beam=1.2)
    a = block(s, c, -13.6, 13.6, ym + 8.6, y1 - 2.2, 11.4, .7, cornice=2.0, wall="ashlar_fine", tint=tint, base=False, batter=.8)
    b = block(s, c, -9.0, 9.0, ym + 11.0, y1 - 3.4, 3.4, a, cornice=1.2, wall="ashlar_fine", tint=tint, base=False, batter=.3)
    for k in (-1, 1):
        with s.here(k * 5.4, ym - 3.0, .2, 0, .92): falcon(s)
        for i in range(3):
            with s.here(k * 4.6, -Y0 + 2.6 + i * 4.6, .1, 0, .92): n.sphinx(s, 1.0, SAND, ram=False)
        with s.here(k * 9.4, front - 3.6, .1): t.obelisk(s, 24.0, 2.7, (.88, .60, .48))
        with s.here(k * 14.4, front - 3.2, .1, 0, 1.75): n.colossus(s, 1.0, SAND)
        with s.here(k * 19.0, front - 3.0, .1, 0, 1.5): n.colossus(s, 1.0, SAND)
        s.flag(vec(k * 7.4, -Y0 + 1.6, 0), 13.0, (2.4, 5.6), 0, hang=True, emblem=st.emblem, r=.15)
        n.lotus_pool(s, k * 13.6, -Y0 + 5.4, 6.4, 4.4, st, .05)
        palm(s, k * 9.6, -Y0 + 3.0, 10.4), palm(s, k * 18.6, -Y0 + 3.4, 11.4), palm(s, k * 21.4, -Y0 + 8.4, 9.6), palm(s, k * 21.6, 4, 10.6), palm(s, k * 21.6, 14, 9.4), palm(s, k * 21.4, 24, 11.0)
    with s.here(0, (y0 + ym) / 2 - 2, .1): t.altar(s, 3.4, 2.4, 2.4, st.stone, "lotus")
    if s.detail < 2:
        with s.at(-3.6, front - 1.0, 0, .1, 1.3): t.brazier(s, 1.4)
        with s.at(3.6, front - 1.0, 0, .1, 1.3): t.brazier(s, 1.4)
        for y in (6, 18, 28):
            greenery(s, 20.4, y, 1.5, 32, .25), greenery(s, -20.4, y - 3, 1.5, 32, .25)
    colours(s, st, 0, y1 - 5.0, b, 7.4, (5.0, 3.0), garrison=(-6.4, y1 - 5.0, b, 7.0))


def falcon(s, tint=(.52, .50, .50)):
    """Horus as a hawk of granite with the double crown."""
    s.use("fixed", shade_of(tint, 1.3)), s.block(-1.0, 1.0, -1.7, 1.7, -.3, .8, "stone", bevel=.06)
    s.use("fixed", tint)
    n_ = s.segments(12, 8, 5)
    s.sweep([vec(0, 1.5, 1.0), vec(0, .7, 1.7), vec(0, -.2, 2.9), vec(0, -.4, 4.0), vec(0, -.45, 4.7)], [.30, .74, .95, .72, .46], "stone", n_, up=X)
    s.ball(vec(0, -.55, 5.0), .58, "stone", sides=n_)
    s.use("fixed", (.84, .62, .26)), s.sweep([vec(0, -1.0, 5.05), vec(0, -1.35, 4.95), vec(0, -1.42, 4.62)], [.20, .13, .02], "bronze", 6, up=X)
    s.use("fixed", tint)
    for x in (-.40, .40):
        s.pole(vec(x, -.35, .8), vec(x, -.25, 2.0), .26, .34, "stone", n_)
        for i in (-1, 0, 1):
            s.bar(vec(x + i * .14, -.4, .9), vec(x + i * .2, -.95, .85), .13, .16, "stone")
        s.use("fixed", (.88, .70, .24)), s.lathe(vec(x * 1.28, -.80, 5.14), [(.11, 0), (.02, .05)], "bronze", 7, up=vec(x * 2, -.6, 0) / math.hypot(x * 2, .6)), s.use("fixed", tint)
    if s.detail == 0:
        s.use("fixed", shade_of(tint, .8))
        for x in (-1, 1):                            # wings with feathers
            for i in range(5):
                s.sweep([vec(x * (.80 - .02 * i), -.5 + .22 * i, 4.0 - .12 * i), vec(x * (.98 - .03 * i), -.1 + .26 * i, 2.8 - .1 * i), vec(x * (.62 - .05 * i), .9 + .16 * i, 1.4)], [.12, .16, .05], "stone", 5, up=X)
    s.use("fixed", (.72, .20, .14)), s.lathe(vec(0, -.45, 5.45), [(.42, 0), (.52, .5), (.40, .55)], "stone", n_)
    s.use("fixed", (.93, .90, .82)), s.lathe(vec(0, -.45, 5.7), [(.36, 0), (.32, .7), (.16, 1.1), (.18, 1.25), (.02, 1.4)], "stone", n_)


# Outside the walls ----------------------------------------------------------------------------------------------------------------------------------------------------------

def dock_nile(s, st, w=29.0, d=33.0):
    """A quay with a pylon-like customs house, sheds of lotus columns, palms, papyrus boats."""
    x, y = w / 2, d / 2
    z = 1.6
    s.use("fixed", shade_of(SAND, .9)), s.block(-x + .4, x - .4, -1.4, y - .3, -5, z, "ashlar", cap_strip="paving", bevel=.08)
    s.use("fixed", st.stone), s.block(-x + .1, x - .1, -1.9, -.9, -5, z + .12, "stone", bevel=.06, split=4)
    big.pier(s, -x + 1.6, -x + 5.4, -y + .6, -1.6, z), big.pier(s, 3.4, 7.0, -y + 1.6, -1.6, z), big.pier(s, 7.0, x - .6, -y + 1.8, -y + 4.8, z)
    with s.here(0, 0, z):
        top = block(s, st, -x + 1.0, .6, 6.4, y - 1.0, 7.0, base=(st.base, st.base_tint, .9), cornice=1.2, parapet=.7, S=[gate(st, -3.6, 3.2, 4.4, frame="wood", wood=st.wood), door(st, 3.4, 1.9, 3.5, .05, steps=0)] + [small_window(st, q, 5.2) for q in (-5, -1, 1.2, 4.6)], N=[small_window(st, q, 4.6) for q in (-5, 0, 5)], W=[small_window(st, 0, 4.4)], E=[small_window(st, 1.6, 4.6)])
        n.hall(s, st, 1.4, x - .8, 2.4, y - 1.2, 5.0, 3, 4 if s.detail < 2 else 2, 0, .42, screen=False, cornice=1.0, beam=.6)
    for i in range(2):
        with s.here(4.4 + i * 5.2, 8.0, z + .1, 0, 1.45): t.boat(s, 6.4, 1.9, (.72, .56, .32), "player", oars=False, swim=False)
    terrace(s, st, -x + 7.0, 10.6, z + top, 5.6, 3.8, "player")
    with s.here(-3.0, -8.4, .15, 6, 1.5): papyrus_boat(s)
    with s.here(.4, -11.6, .15, -8, 1.3): papyrus_boat(s)
    with s.here(10.6, -7.6, .15, 4, 1.4): t.boat(s, 5.2, 1.6, (.56, .40, .26))
    with s.at(-x + 8.2, 1.0, 180, z, .95): t.crane(s, 6.0, 3.0, st.wood)
    for k in (-1, 1):
        with s.here(-x + 3.5 + k * 1.3, .4, z, 0, .5): n.sphinx(s, 1.0, SAND)
    if s.detail < 2:
        with s.at(-x + 2.6, 3.6, 90, z): t.fish_rack(s, 2.4, 1.7)
        with s.at(-2.6, 3.4, 5, z): t.vases(s, 7, 2.2, .8, forms=("amphora", "amphora", "jar", "pithos"))
        with s.at(-6.0, 4.6, 0, z): t.sacks(s, 6)
        with s.at(9.8, -y + 3.4, 0, z): t.crate(s, content="fish")
        with s.at(11.4, -y + 3.2, 10, z): t.barrel(s)
        with s.at(x - 1.6, 1.0, 90, z): t.net(s)
        with s.at(5.2, -5.0, 0, z): t.basket(s, content="fish")
        with s.at(-x + 2.6, -6.6, 0, z): t.basket(s, content="fish")
        with s.at(-x + 3.2, -10.0, 0, z): t.net(s, 1.8, 1.2)
        for xx in (-10.4, -4.2, .4, 10.4):
            with s.at(xx, -1.3, 0, z): t.bollard(s)
        greenery(s, -x + .8, y - .8, 1.2)
    with s.here(0, 0, z): palm(s, -x + 1.4, 4.0, 8.6), palm(s, .8, 4.2, 9.4), palm(s, x - 1.2, y - 1.0, 9.8)
    with s.here(0, 0, z):
        drape(s, -x + 3.4, 6.38, 6.2, w=1.3, h=3.0, emblem=st.emblem), drape(s, -3.2, 6.38, 6.2, w=1.3, h=3.0, emblem=st.emblem)
    s.flag(vec(-x + 2.0, -y + 1.2, z), 7.8, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12), s.flag(vec(6.6, -y + 2.2, z), 7.8, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12)
    colours(s, st, -x + 2.4, y - 2.2, z + top, 5.6, (3.4, 2.0), garrison=(-1.0, y - 2.2, z + top, 5.4))


def papyrus_boat(s):
    """A raft of bundled reeds with raised ends."""
    first = len(s.points)
    s.use("fixed", (.80, .68, .38))
    path = [vec(0, y , z) for y, z in ((-3.4, 1.35), (-2.9, .75), (-1.8, .28), (0, .16), (1.8, .30), (2.7, .85), (2.9, 1.6), (2.5, 2.0))]
    for x in (-.42, 0, .42):
        s.sweep([p + X * x * (1 - .55 * abs(i - 3.5) / 3.5) for i, p in enumerate(path)], [.07, .20, .32, .36, .32, .22, .14, .06], "reed", s.segments(8, 5, 4), up=X)
    if s.detail < 2:
        s.use("fixed", (.60, .46, .28))
        for i in range(1, 6):
            p = path[i]
            s.bar(p + vec(-.66, 0, .30), p + vec(.66, 0, .30), .10, .06, "rope")
        with s.here(.1, .8, .45): t.basket(s, content="fish")
        s.use("fixed", (.56, .40, .25)), s.pole(vec(.3, -1.6, .6), vec(-.2, 1.9, .75), .05, .05, "wood", 4)
        s.use("player"), s.block(-.4, .4, -.7, .1, .46, .52, "linen")
    phase = int(s.chance(0, 255))
    for i in range(first, len(s.points)):
        if hasattr(s, "bones"):
            s.bones[i] = (4, 40, phase, 0)


def tents(s, st, rows, cloths=((.88, .80, .62), "player", (.74, .46, .30))):
    for i, (x, y, a) in enumerate(rows):
        with s.here(x, y, .1, a, 1.2): t.tent(s, 3.0, 4.0, 2.8, cloths[i % len(cloths)] if not isinstance(cloths[i % len(cloths)], str) else t.LINEN, "player")


def mercenaries(s, st):
    """A camp of soldiers from foreign lands inside a mud wall."""
    floor(s, -12.6, 12.6, -12.6, 12.6, "earth", (.80, .67, .48), ragged=.8)
    enclosure(s, MUD, [(2.6, -12.2), (12.2, -12.2), (12.2, 12.2), (-12.2, 12.2), (-12.2, -12.2), (-2.6, -12.2)], 3.0, .8, "mudbrick", (.88, .72, .52), None)
    for k in (-1, 1):
        block(s, MUD, *sorted((k * 5.0, k * 2.4)), -12.8, -10.4, 6.4, cornice=.9, parapet=.6, batter=.3)
        drape(s, k * 3.7, -12.74, 5.6, w=1.3, h=3.0, emblem=st.emblem)
    s.use("fixed", st.wood), s.bar(vec(-2.6, -11.6, 5.0), vec(2.6, -11.6, 5.0), .4, .5)
    s.use("player"), s.cloth(vec(-2.3, -11.7, 4.8), X, 4.6, 1.3, 6)
    top = block(s, st, -6.0, 6.0, 5.4, 11.6, 5.6, cornice=1.0, parapet=.7, S=[door(st, 0, 2.0, 3.6), small_window(st, -3.6, 2.4), small_window(st, 3.6, 2.4)], N=[small_window(st, q, 2.6) for q in (-3, 3)], E=[small_window(st, 0, 2.6)], W=[small_window(st, 0, 2.6)])
    terrace(s, st, 0, 8.6, top, 6.0, 3.6, "player")
    tents(s, st, ((-8.8, -7.4, 90), (-8.8, -1.6, 90), (-9.0, 4.2, 90), (8.8, -7.4, -90), (8.8, -1.6, -90), (9.0, 4.2, -90)))
    if s.detail < 2:
        with s.at(0, -2.6, 0, .1): t.campfire(s, .8, kettle=True)
        with s.at(-3.0, 3.4, 0, .1): t.spear_rack(s, 2.4, 8, 3, (5, 9, 30))
        with s.at(3.0, 3.4, 0, .1): t.spear_rack(s, 2.4, 8, 3, (0, st.emblem, 37), oval=True)
        for x in (-3.4, 3.4):
            with s.at(x, -6.4, 0, .1): t.dummy(s)
        with s.at(2.4, -1.4, 40, .1): t.bench(s, 1.5)
        with s.at(-2.6, -1.2, -40, .1): t.bench(s, 1.5)
        with s.at(9.8, 9.6, 0, .1): t.sacks(s, 5)
        with s.at(-9.6, 9.8, 0, .1): t.vases(s, 5, 1.8, .5)
        greenery(s, 12.6, 1, 1.2), greenery(s, -12.6, -7, 1.2)
    palm(s, 8.2, 10.4, 8.8), palm(s, -7.6, 10.8, 7.8)
    colours(s, st, -5.0, 10.6, top, 5.6, (3.2, 1.9), garrison=(5.0, 10.6, top, 5.4))


def colony(s, st):
    """A settlement of Greek veterans: a wall with towers around houses, a small temple and fields."""
    X0, Y0 = 16.6, 16.0
    floor(s, -X0, X0, -Y0, Y0, *st.floor)
    f = st.but(fort="mudbrick", fort_tint=(.90, .74, .54))
    for a, b, out in (((-X0 + .4, -Y0 + .6), (-3.0, -Y0 + 2.4), "S"), ((3.0, -Y0 + .6), (X0 - .4, -Y0 + 2.4), "S"), ((-X0 + .4, Y0 - 2.2), (X0 - .4, Y0 - .4), "N"), ((-X0 + .4, -Y0 + 2.4), (-X0 + 2.2, Y0 - 2.2), "W"), ((X0 - 2.2, -Y0 + 2.4), (X0 - .4, Y0 - 2.2), "E")):
        mass(s, f, a[0], b[0], a[1], b[1], 6.2, roof="flat", wall=f.fort, tint=f.fort_tint, base=("ashlar", SAND, 1.5), parapet=.7, merlon=False, quoins=False, floor=("paving", st.floor[1]))
        s.merlons(*g.rim(a[0], b[0], a[1], b[1])[out], 6.9, "round", 1.0, 1.2, .7, .4, f.fort, f.fort_tint)
    for x, y in ((-X0 + 2.2, -Y0 + 2.2), (X0 - 2.2, -Y0 + 2.2), (X0 - 2.2, Y0 - 2.2), (-X0 + 2.2, Y0 - 2.2)):
        with s.here(x, y):
            top = block(s, st, -2.2, 2.2, -2.2, 2.2, 9.4, wall=f.fort, tint=f.fort_tint, base=("ashlar", SAND, 2.0), batter=.35, cornice=1.0, parapet=.8)
            teeth(s, st, -1.85, 1.85, -1.85, 1.85, top + .8, "round", f.fort_tint, f.fort, wide=.8, high=1.0, gap=.6)
            drape(s, 0, -2.0 if y < 0 else 2.0, 8.4, 0 if y < 0 else 180, 1.4, 3.2, st.emblem)
    n.pylon(s, st, 0, -Y0 + .2, 10.6, 3.0, 9.6, 3.8, 5.0, murals=(0, 0), masts=1, cornice=1.2)
    main = block(s, st, -7.0, 7.0, 6.2, 13.2, 7.4, cornice=1.2, parapet=.7, S=[door(st, 0, 2.2, 3.8), small_window(st, -4.6, 2.4), small_window(st, 4.6, 2.4)] + [small_window(st, q, 5.2) for q in (-4.6, -1.6, 1.6, 4.6)], N=[small_window(st, q, 5) for q in (-4, 0, 4)], E=[small_window(st, 0, 5)], W=[small_window(st, 0, 5)])
    n.hall(s, st, -4.4, 4.4, 3.2, 6.3, 4.2, 4, 1, .1, .40, screen=False, cornice=.9, beam=.5)
    for k in (-1, 1):
        a, b = sorted((k * 13.8, k * 8.4))
        q = block(s, st if k < 0 else MUD, a, b, .6, 8.4, 4.4, cornice=.8, parapet=.7, S=[door(st, 0, 1.8, 3.3)], **{("E" if k < 0 else "W"): [small_window(st, 0, 2.4)]})
        terrace(s, st, k * 11.1, 4.4, q, 4.0, 3.4, "player" if k > 0 else None)
        a, b = sorted((k * 13.8, k * 9.0))
        q = block(s, MUD if k < 0 else st, a, b, -11.8, -5.6, 4.0, cornice=.7, parapet=.7, N=[door(st, 0, 1.8, 3.2)], **{("E" if k < 0 else "W"): [small_window(st, 0, 2.2)]})
        n.catcher(s, st, k * 11.4, -8.0, q, 1.8)
        palm(s, k * 6.8, -4.0, 9.4), palm(s, k * 12.4, -2.4, 8.0), palm(s, k * 8.2, 11.4, 8.6)
    if s.detail < 2:
        n.lotus_pool(s, 0, -2.4, 4.6, 3.0, st, .05)
        with s.at(-4.2, -7.4, 0, .1): t.dummy(s)
        with s.at(4.2, -7.4, 0, .1): t.dummy(s)
        with s.at(-6.0, 1.2, 0, .1): t.spear_rack(s, 2.4, 8, 3, (3, st.emblem, 9))
        with s.at(6.0, 1.2, 0, .1): t.sacks(s, 5)
        with s.at(5.4, -10.6, 40, .1): t.cart(s, st.wood)
        with s.at(-5.6, -10.4, 0, .1): t.vases(s, 5, 1.8, .6)
        with s.at(12.4, 10.8, 0, .1): t.garden(s, 1.6, 2.0, 4, blossom=.2)
        with s.at(-12.4, 10.8, 0, .1): t.garden(s, 1.6, 2.0, 4, blossom=.2)
        greenery(s, X0, 3, 1.3), greenery(s, -X0, -3, 1.3)
    drape(s, -3.1, 6.18, 6.8, w=1.2, h=2.2, emblem=st.emblem), drape(s, 3.1, 6.18, 6.8, w=1.2, h=2.2, emblem=st.emblem)
    colours(s, st, -5.8, 12.0, main, 6.0, (3.8, 2.2), garrison=(5.8, 12.0, main, 5.8))


# Walls: the soldiers stand 9.8 high, over the gate 16.8, on its towers 18.2 --------------------------------------------------------------------------------------------------

def wall_nile(s, st, long, flags=1):
    h.curtain(s, st, long, 9.8, 2.7, "round", ends=True, plinth=1.8)
    if s.detail < 2:                                 # a painted stripe below the walk
        for y, k in ((-2.62, 1), (2.62, -1)):
            a, b = (vec(-long / 2, y, 7.7), vec(long / 2, y, 7.7)) if k > 0 else (vec(long / 2, y, 7.7), vec(-long / 2, y, 7.7))
            s.use("fixed", (.44, .64, .56)), s.quad(a, b, b + vec(0, .03 * k, .95), a + vec(0, .03 * k, .95), "lotus", max(1, round(long / 6)))
    m = max(1, round(long / 6.5))
    for i in range(m):                               # half round buttresses
        x = -long / 2 + long * (i + .5) / m
        if flags and any(abs(x - (-long / 2 + long * (j + .5) / flags)) < 1.4 for j in range(flags)):
            continue
        s.use("fixed", st.fort_tint), s.lathe(vec(x, -2.45, 0), [(1.15, -2), (1.0, 9.2), (.6, 9.8), (.02, 9.8)], "ashlar", s.segments(14, 8, 5))
    for i in range(flags):
        drape(s, -long / 2 + long * (i + .5) / flags, -2.66, 9.4, w=1.6, h=3.8, emblem=st.emblem)
    if s.detail < 2:
        for i in range(max(1, round(long / 10))):
            greenery(s, s.chance(-long / 2 + 1, long / 2 - 1), -3.6, s.chance(.7, 1.1), 22, .1)


def wall_tower_nile(s, st):
    w = 4.7
    slit = lambda c, z: dict(c=c, z=z, w=.55, h=1.5, look=("windows", 12), frame="none", deep=.6, sill=False)
    top = block(s, st, -w, w, -w, w, 14.6, wall=st.fort, tint=st.fort_tint, base=(st.fort, shade_of(st.fort_tint, .88), 2.0), batter=.6, cornice=1.6, parapet=1.0, S=[slit(-2, 5.4), slit(2, 5.4), slit(-2.6, 10.4), slit(2.6, 10.4)], N=[door(st, 0, 1.8, 3.4), slit(0, 9)], E=[door(st, 0, 1.6, 3.2, 9.8, steps=0)], W=[door(st, 0, 1.6, 3.2, 9.8, steps=0)])
    teeth(s, st, -w + .6, w - .6, -w + .6, w - .6, top + 1.0, "round", st.fort_tint, st.fort)
    face = lambda z: -w + .6 * z / 14.6
    n.signs(s, -3.6, 3.6, 12.2, 13.1, face, "lotus", (.44, .64, .56), .9)
    drape(s, 0, face(10) - .02, 11.8, w=1.9, h=4.4, emblem=st.emblem)
    shields_on(s, st, [(-2.6, face(8) - .05, 8.4, 0), (2.6, face(8) - .05, 8.4, 0)], .85)
    if s.detail < 2:
        greenery(s, 3.6, -w - .5, 1.0), greenery(s, -w - .4, -w, .9)
    colours(s, st, 0, 0, top, 7.0, (3.2, 1.9))


def wall_gate_nile(s, st):
    """A real pylon as town gate."""
    long, half = 39.0, 15.6
    for k in (-1, 1):
        a, b = sorted((k * long / 2, k * half))
        with s.here((a + b) / 2, 0): h.curtain(s, st, b - a, 9.8, 2.7, "round", ends=True, plinth=1.8)
    w, gap, d, H = 2 * half + .4, 8.6, 9.4, 18.2
    batter = .9
    y = -d / 2
    side = (w - gap) / 2
    face = lambda z: y + batter * z / H
    for k in (-1, 1):
        a, b = sorted((k * gap / 2, k * w / 2))
        top = block(s, st, a, b, y, y + d, H, 0, batter, 1.8, parapet=1.0, wall="ashlar_fine", tint=st.fort_tint, base=("ashlar", shade_of(st.fort_tint, .86), 1.8), **{("W" if k < 0 else "E"): [door(st, 0, 1.6, 3.2, 9.8, steps=0)]})
        teeth(s, st, a + batter, b - batter, y + batter, y + d - batter, top + 1.0, "round", st.fort_tint, st.fort, wide=1.0, high=1.1)
        if s.detail < 2:
            n.relief(s, a + 1.3, b - 1.3, 4.6, 12.2, face, 0, (1, .97, .92)), n.signs(s, a + 1.4, b - 1.4, 13.0, 14.2, face, "glyphs", (.92, .68, .36), 1.2), n.signs(s, a + 1.0, b - 1.0, 2.0, 3.9, face, "lotus", (.40, .60, .50), .95)
            f = lambda z: -face(z)
            s.use("fixed", (1, .97, .92)), s.picture(vec(b - 1.3, f(4.6) + .03, 4.6), vec(a + 1.3, f(4.6) + .03, 4.6), vec(a + 1.3, f(12.2) + .03, 12.2), vec(b - 1.3, f(12.2) + .03, 12.2), "murals", 0)
        n.mast(s, k * (gap / 2 + side * .80), y - .3, H + 5.5, lean=batter * .9)
        drape(s, k * (gap / 2 + 1.9), face(13) - .02, 14.6, w=2.0, h=6.0, emblem=st.emblem)
    # over the passage: soldiers stand at 16.8
    gh = 9.4
    s.use("fixed", st.fort_tint)
    for q in (-1, 1):
        s.block(*sorted((q * gap / 2 + q * .6, q * (gap / 2 - .4))), y + 1.0, y + d - 1.0, -1, gh, "ashlar_fine")
    s.block(-gap / 2 - .8, gap / 2 + .8, y + 1.0, y + d - 1.0, gh, 16.8, "ashlar_fine", "TBNESW", cap_strip="paving")
    n.winged_sun(s, 0, y + .97, gh + .5, gap - .6, 2.0)
    n.signs(s, -gap / 2 + .4, gap / 2 - .4, gh + 3.0, gh + 4.4, lambda z: y + 1.0, "glyphs", (.92, .68, .36), 1.3)
    n.cavetto(s, -gap / 2 - .4, gap / 2 + .4, y + 1.0, y + d - 1.0, 15.4, 1.4, st.more["lip"], sides="SN")
    s.merlons((-gap / 2 - .2, y + .7), (gap / 2 + .2, y + .7), 16.8, "round", 1.1, 1.3, .7, .45, st.fort, st.fort_tint)
    g.leaves_of_gate(s, -gap / 2 + .4, gap / 2 - .4, -1.0, .1, gh - .05, "planks", st.wood, picture=3)
    for k in (-1, 1):
        if s.detail < 2:
            greenery(s, k * 17.6, -4.0, 1.1)
        colours(s, st, k * (gap / 2 + side / 2), 2.0, H, 7.4, (3.6, 2.1), 20 + 6 * k)


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

P = "ptolemies/"
work(P + "house_a", PTOL)(house_nile)
work(P + "house_b", MUD.but(more={**PTOL.more, "lip": (.90, .76, .54)}), 1)(house_tower_nile)
work(P + "house_c", WHITE)(house_villa_nile)
work(P + "house_d", MUD.but(wall_tint=(.90, .76, .56)), 1)(house_nile)
work(P + "house_e", WHITE, 0)(house_tower_nile)
look("structures/ptolemies/house", *[[P + "house_" + k] for k in "abcde"])
for name, actor, maker, more in (("storehouse", "storehouse", granary, {}), ("farmstead", "farmstead", farm_nile, {}), ("corral", "corral", corral_nile, {}), ("forge", "blacksmith", forge_nile, {}), ("market", "market", bazaar_nile, {}), ("barracks", "barracks", barracks_nile, {}), ("range", "range", range_nile, {}),
                                 ("stable", "stable", stable_nile, {}), ("elephants", "stable_elephant", stable_nile, dict(elephants=True)), ("arsenal", "workshop", arsenal_nile, {}), ("tower", "defense_tower", tower_nile, {}), ("tower_bolt", "tower_bolt", tower_nile, dict(kind="bolt")), ("tower_artillery", "tower_artillery", tower_nile, dict(kind="artillery")),
                                 ("sentry", "wooden_tower", h.sentry, {}), ("dock", "dock", dock_nile, {}), ("fortress", "fortress", fortress_nile, {}), ("centre", "civic_centre", centre_nile, {}), ("temple", "temple", temple_nile, {}), ("serapeum", "temple_2", serapeum, {}), ("library", "library", library_nile, {}), ("pharos", "lighthouse", pharos, {}),
                                 ("mercenaries", "settlement", mercenaries, {}), ("colony", "military_colony", colony, {}), ("wonder", "wonder", wonder_nile, {}), ("kiosk", "kiosk", kiosk_isis, {}), ("wall_tower", "wall_tower", wall_tower_nile, {}), ("wall_gate", "wall_gate", wall_gate_nile, {})):
    work(P + name, PTOL, **more)(maker), look("structures/ptolemies/" + actor, P + name)
for kind, long, flags in (("long", 39, 2), ("medium", 26, 1), ("short", 16, 1)):
    work(P + "wall_" + kind, PTOL, long, flags)(wall_nile), look("structures/ptolemies/wall_" + kind, P + "wall_" + kind)
look("structures/mercenaries/camp_egyptian", P + "mercenaries")
