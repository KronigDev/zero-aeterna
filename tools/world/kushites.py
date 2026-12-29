"""Kush: red sandstone and ochre plaster, steep pyramids with little chapels, temples of the lion god and the ram god, round huts with painted bands."""
import math

import numpy as np

import grammar as g
import greek_big as big
import hellenes as h
import huts
import nile as n
import things as t
from grammar import Style, colours, disc, door, drape, enclosure, floor, gate, greenery, ledge, mass, teeth, window
from hellenes import clutter, shields_on
from huts import hut, jar, thorn_fence
from kit import X, Y, Z, blend, shade_of, vec
from nile import BLUE, GREEN, RED, YELLOW, block, palm
from works import look, work

SAND, ROSE = (.86, .62, .42), (.78, .52, .34)
KUSH = Style(wall="plaster", wall_tint=(.88, .58, .36), base="ashlar", base_tint=(.72, .50, .35), base_high=1.0, stone=SAND, roof="thatch", roof_tint=(.74, .60, .37), thick=.45, wood=(.42, .28, .17), door=("doors", 3), door_paint=(.80, .62, .40), window=("windows", 11), frame="wood",
             shutters=.0, order="bell", column=(.88, .66, .45), frieze="lotus", frieze_paint=(.74, .48, .24), accent=(.90, .74, .40), merlon="point", fort="ashlar", fort_tint=(.80, .56, .38), emblem=33, floor=("earth", (.80, .60, .42)), flat=("daub", (.76, .56, .39)),
             more={"capital": (.22, .44, .42), "second": 38, "lip": (.90, .70, .48), "leaves": (YELLOW, GREEN, RED), "gate": 3})
WHITE = KUSH.but(wall_tint=(.95, .88, .76))
CLAY = KUSH.but(wall="daub", wall_tint=(.80, .58, .40))
DARK = (.30, .27, .27)                               # black granite
BANDS = ((("zigzag", (.94, .86, .70), .75, 1.25),), (("diamonds", (.32, .44, .48), 1.3, 1.95), ("zigzag", (.94, .86, .70), .75, 1.1)), (("triangles", (.92, .84, .68), .55, 1.3),), (("chevrons", (.90, .72, .36), 1.5, 2.1), ("triangles", (.92, .84, .68), .6, 1.0)))


def small_window(st, c, z, w=.8, h=1.0):
    return window(st, c, z, w, h, frame="wood", shut=0)


def lion(s, x, y, z=0.0, turn=0.0, size=1.0, high=1.0, tint=None, sit=False):
    """A lion of stone on a block, the beast of the god Apedemak."""
    with s.here(x, y, z, turn):
        tint = tint or SAND
        s.use("fixed", shade_of(tint, .92)), s.block(-.85 * size, .85 * size, -2.1 * size, 2.0 * size, -.5, high, "stone", bevel=.05), s.block(-1.0 * size, 1.0 * size, -2.25 * size, 2.15 * size, -.5, .26, "stone", bevel=.04)
        if s.detail == 0:
            s.use("fixed", (.86, .60, .32))
            for q in (-1, 1):
                a, b = (vec(q * .86 * size, 1.8 * size, .4), vec(q * .86 * size, -1.9 * size, .4)) if q < 0 else (vec(q * .86 * size, -1.9 * size, .4), vec(q * .86 * size, 1.8 * size, .4))
                s.quad(a, b, b + Z * (high - .52), a + Z * (high - .52), "glyphs", 1)
        with s.here(0, 0, high): t.animal(s, "lion", 1.05 * size, tint, "stone")


def crag(s, rings, strip="rock_layer", tint=(.72, .50, .36), n=26, wild=.10, seed=1, cap=True, squash=(1, 1), lumps=5):
    """Rock from rings (radius, height): cliffs with ribs and ledges."""
    rng = np.random.default_rng(seed)
    n = n if s.detail == 0 else round(n * .62) if s.detail == 1 else max(7, round(n * .38))
    phases = rng.uniform(0, 6.28, (4, 2))
    def radius(a, k, r):
        q = sum(math.sin(a * f + phases[i][0] + k * .5 * phases[i][1]) * w for i, (f, w) in enumerate(((3, .42), (lumps, .32), (lumps * 2 + 1, .20), (lumps * 4 - 1, .14))))
        return r * (1 + wild * q)
    rows = []
    for k, (r, z) in enumerate(rings):
        rows.append([vec(math.cos(a) * radius(a, k, r) * squash[0], math.sin(a) * radius(a, k, r) * squash[1], z + (wild * r * .28 * math.sin(a * 4 + phases[0][0] + k) if 0 < k else 0)) for a in (2 * math.pi * i / n for i in range(n))])
    s.use("fixed", tint)
    for lo, hi in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            s.quad(lo[i], lo[j], hi[j], hi[i], strip)
    if cap:
        s.cap(rows[-1], "rock", None, True, shade_of(tint, 1.06))
    return rows


# Houses ----------------------------------------------------------------------------------------------------------------------------------------------------------

def yard(s, points, high=1.6):
    thorn_fence(s, points, high)


def house_huts(s, st, variant=0):
    """A family's yard: two round huts with painted bands, a granary, a fence of branches."""
    m = -1 if variant % 2 else 1
    disc(s, 7.8, "earth", (.80, .60, .42), .1)
    top = hut(s, st if variant < 2 else WHITE, 3.9, 3.2, 4.6, 8 * m, panes=(90, 270), band=BANDS[variant % 4], x=-2.7 * m, y=2.6, over=1.2, posts=True)
    hut(s, WHITE if variant < 2 else CLAY, 2.7, 2.7, 3.3, -34 * m, band=BANDS[(variant + 2) % 4], x=4.0 * m, y=-.8, over=.9)
    with s.here(3.8 * m, 5.0): jar(s, 1.15, 2.7, band=(.93, .84, .66))
    with s.here(6.2 * m, 3.4): jar(s, .85, 2.0, (.80, .56, .38))
    yard(s, [(7.4 * m, 1.4), (7.0 * m, 5.4), (4.4 * m, 7.2), (.6 * m, 7.3)] if m > 0 else [(.6 * m, 7.3), (4.4 * m, 7.2), (7.0 * m, 5.4), (7.4 * m, 1.4)])
    yard(s, [(6.4 * m, -3.8), (4.2 * m, -6.6), (1.4 * m, -7.2)] if m < 0 else [(1.4 * m, -7.2), (4.2 * m, -6.6), (6.4 * m, -3.8)])
    yard(s, [(-1.6 * m, -7.2), (-5.0 * m, -5.8), (-7.0 * m, -2.6)] if m > 0 else [(-7.0 * m, -2.6), (-5.0 * m, -5.8), (-1.6 * m, -7.2)])
    if s.detail < 2:
        with s.at(.4 * m, -4.0, 0, .1): t.campfire(s, .55, kettle=True)
        with s.at(-4.8 * m, -3.6, 0, .1): t.vases(s, 5, 1.6, .7, tints=(t.TERRA, (.52, .30, .20), t.OCHRE))
        with s.at(-1.6 * m, -5.8, 20, .1): t.rug(s, 1.2, 1.7, (.70, .28, .16))
        with s.at(2.2 * m, 6.0, 0, .1): t.firewood(s, 1.5, 4)
        with s.at(5.6 * m, -4.0, 0, .1): t.millstone(s)
        with s.at(-6.4 * m, .4, 0, .1): t.basket(s, content="grain")
        greenery(s, -6.9 * m, 4.8, 1.0, 24, .2)
    palm(s, -.4 * m, 6.6, 8.6)
    with s.here(-2.7 * m, 2.6, 0, 8 * m): drape(s, 2.0, -4.35, 2.6, 26, w=.9, h=1.9, emblem=st.emblem)
    colours(s, st, -5.8 * m, -4.4, 0, 6.6, (2.2, 1.4), garrison=(-6.4 * m, 4.0, 0, 6.6))


def house_mud(s, st, variant=0):
    """A house of ochre plaster with a painted front, a terrace, a hut for the kitchen."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.6, 7.6, -7.4, 7.4, "earth", (.80, .60, .42))
    a, b = xs(-7.2, 2.4)
    top = block(s, st, a, b, .2, 6.8, 5.0, batter=.35, cornice=.7, parapet=.9, S=[door(st, .6 * m, 1.9, 3.3), small_window(st, -2.8 * m, 2.2), small_window(st, 3.4 * m, 2.2)], N=[small_window(st, c, 2.6) for c in (-2.6, 2.6)], E=[small_window(st, 0, 2.6)], W=[small_window(st, 0, 2.6)])
    face = lambda z: .2 + .35 * z / 5.0
    n.signs(s, a + .5, b - .5, 3.7, 4.4, face, "diamonds", (.94, .84, .64), .7)
    for q in (a + .7, b - .7):                       # points at the corners of the roof
        for y in (.9, 6.1):
            s.use("fixed", st.wall_tint), s.lathe(vec(q, y, top + .5), [(.46, 0), (.40, .6), (.05, 1.5)], st.wall, s.segments(9, 6, 4))
    a, b = xs(-6.6, -.6)
    up = block(s, WHITE, a, b, 2.4, 6.4, 3.6, top, batter=.2, cornice=.6, parapet=.7, base=False, S=[door(st, 1.2 * m, 1.5, 2.6, .05, steps=0), small_window(st, -1.6 * m, 1.4)], N=[small_window(st, 0, 1.4)], E=[small_window(st, 0, 1.4)], W=[small_window(st, 0, 1.4)])
    with s.here(.9 * m, 4.2, top): n.shade_roof(s, -1.3, 1.3, -1.8, 1.8, 0, 2.4, tint=st.roof_tint)
    hut(s, WHITE, 2.5, 2.6, 3.0, -20 * m, band=BANDS[variant % 4], x=5.0 * m, y=.2, over=.9)
    n.outer_stair(s, *xs(2.4, 4.8), 4.6, 6.2, 5.0, "E" if m > 0 else "W", st.wall_tint, st.wall)
    n.shade_roof(s, *xs(-7.0, -2.0), -3.4, -.2, 0, 2.9, tint=st.roof_tint, lean=.3)
    with s.here(-5.6 * m, -5.2): jar(s, 1.0, 2.5, band=(.93, .84, .66))
    with s.here(-3.3 * m, -5.8): jar(s, .8, 1.9, (.80, .56, .38))
    if s.detail < 2:
        with s.at(-4.6 * m, -1.6, 0, .1): t.vases(s, 5, 2.0, .6)
        with s.at(1.6 * m, -5.0, 0, .1): t.garden(s, 1.8, 1.0, 3, blossom=.25)
        with s.at(4.6 * m, -4.6, 0, .1): t.oven(s, .8, (.80, .58, .42))
        with s.at(.4 * m, -1.4, 0, .1): t.basket(s, content="figs")
        greenery(s, 7.0 * m, 3.8, 1.1, 24, .2)
    palm(s, 6.6 * m, -5.4, 9.2), palm(s, 6.2 * m, 7.0, 7.0)
    drape(s, -1.4 * m, .22, 4.4, w=1.1, h=2.3, emblem=st.emblem)
    colours(s, st, -5.6 * m, 5.6, up, 4.6, (2.4, 1.5), garrison=(1.4 * m, 6.2, top, 4.6))


# Work ---------------------------------------------------------------------------------------------------------------------------------------------------------------

def store_kush(s, st):
    floor(s, -7.4, 7.4, -7.4, 7.4, *st.floor)
    top = block(s, st, -7.0, 7.0, 1.6, 7.0, 4.8, batter=.35, cornice=.8, parapet=.8, S=[gate(st, -3.6, 3.2, 3.8, frame="wood", wood=st.wood), door(st, 2.6, 1.9, 3.4), small_window(st, 5.2, 2.4)], N=[small_window(st, q, 2.8) for q in (-4, 0, 4)], E=[small_window(st, 0, 2.8)], W=[small_window(st, 0, 2.8)])
    n.signs(s, -6.4, 6.4, 3.9, 4.5, lambda z: 1.6 + .35 * z / 4.8, "triangles", (.94, .84, .64), .6)
    for x, y, r, high, tint in ((3.0, -1.4, 1.35, 3.6, (.76, .52, .35)), (6.0, -1.0, 1.15, 3.0, (.82, .60, .42)), (4.9, -4.2, 1.35, 3.4, (.72, .48, .32))):
        with s.here(x, y): jar(s, r, high, tint, band=(.93, .84, .66))
    n.shade_roof(s, -7.0, -1.8, -5.4, -.6, 0, 3.4, tint=st.roof_tint, lean=.5)
    if s.detail < 2:
        with s.at(-5.4, -3.0, 90, .1): t.logs(s, 9, 2.0, .24)
        with s.at(-3.0, -3.0, 90, .1): t.timber(s, 12, 2.0)
        with s.at(.2, -5.4, 10, .1): t.blocks(s, 8, .9, SAND)
        with s.at(.2, -1.4, 0, .1): t.sacks(s, 5)
        with s.at(-4.2, -6.4, 0, .1): t.ingots(s, 12, (.34, .30, .28))
        with s.at(2.4, -6.4, 0, .1): t.vases(s, 4, 1.4, .4)
        with s.at(-3.0, 4.6, 0, top, .8): t.sacks(s, 4)
        with s.at(3.4, 4.4, 0, top, .8): t.vases(s, 5, 1.8, .6)
        with s.at(-1.3, .8, 0, .1): t.basket(s, content="grain")
        greenery(s, 7.4, 3, 1.0)
    palm(s, -7.0, -6.4, 8.2)
    drape(s, .6, 1.62, 4.2, w=1.1, h=2.4, emblem=st.emblem)
    colours(s, st, -6.0, 6.0, top, 5.0, (2.6, 1.6), garrison=(6.0, 6.0, top, 5.0))


def farm_kush(s, st):
    floor(s, -8.8, 8.8, -8.8, 8.8, *st.floor)
    hut(s, st, 4.2, 3.4, 5.0, 6, panes=(80, 280), band=BANDS[1], x=-4.0, y=3.6, over=1.3, posts=True, porch=1.4)
    hut(s, WHITE, 2.8, 2.8, 3.4, -20, band=BANDS[0], x=3.6, y=5.2, over=.9)
    for x, y, r, high in ((7.2, 3.2, 1.2, 3.0), (7.0, 6.4, 1.0, 2.5), (.8, 7.6, .9, 2.2)):
        with s.here(x, y): jar(s, r, high, band=(.93, .84, .66))
    thorn_fence(s, [(-8.4, -1.4), (-8.4, -8.2), (-1.8, -8.2), (-1.8, -3.4)], 1.6)
    n.shade_roof(s, -8.0, -4.4, -7.8, -5.0, 0, 2.6, tint=st.roof_tint)
    n.lotus_pool(s, 6.2, -1.6, 3.8, 2.6, st, .02)
    import ptolemies
    with s.here(3.2, -1.4, 0, -90): ptolemies.shaduf(s, st.wood)
    if s.detail < 2:
        for x in (2.2, 6.4):
            with s.at(x, -6.2, 0, .1): t.garden(s, 2.0, 2.2, 5, blossom=.12, soil=(.36, .22, .15))
        with s.at(-5.8, -6.4, 0, .1): t.hay(s, 1.4, .8, .7)
        with s.at(-3.4, -4.6, 90, .1): t.trough(s, 1.7, .6, .5, st.wood, "water", "planks")
        with s.at(.2, -.6, 0, .1): t.haystack(s, .9, 2.0)
        with s.at(-.2, 1.6, 0, .1): t.sacks(s, 4)
        with s.at(-7.6, .6, 0, .1): t.vases(s, 4, 1.4, .5)
        with s.at(.4, 4.0, 0, .1): t.millstone(s)
        greenery(s, 8.8, .4, 1.0, 24, .2)
    palm(s, -8.0, 7.6, 9.2), palm(s, 8.2, -4.4, 8.0)
    with s.here(-4.0, 3.6, 0, 6): drape(s, -2.4, -4.62, 2.7, -28, w=.9, h=2.0, emblem=st.emblem)
    colours(s, st, .2, -8.0, 0, 7.0, (2.4, 1.5), garrison=(8.2, 8.2, 0, 7.4))


def corral_kush(s, st):
    disc(s, 7.6, "earth", (.76, .57, .39), .1)
    ring = [(math.sin(a) * 6.9, -math.cos(a) * 7.8) for a in np.linspace(.30, 2 * math.pi - .30, 15)]
    thorn_fence(s, ring, 2.0)
    for k in (-1, 1):
        s.use("fixed", st.wood), s.pole(vec(k * 2.1, -7.5, -.4), vec(k * 2.1, -7.5, 3.0), .2, .16, "bark", 7)
        with s.here(k * 2.1, -7.5, 3.0, 0, .55): skull(s)
    s.use("fixed", st.wood)
    with s.here(-1.8, -7.4, .2, 40):
        for z in (.4, 1.0, 1.6):
            s.pole(vec(0, 0, z), vec(3.2, 0, z), .08, .08, "bark", 5)
        for x in (.1, 3.0):
            s.pole(vec(x, 0, 0), vec(x, 0, 2.0), .08, .08, "bark", 5)
    hut(s, st, 2.5, 2.7, 3.2, 20, band=BANDS[2], x=3.2, y=4.0, over=.9)
    n.shade_roof(s, -5.4, -.4, 3.4, 6.4, 0, 3.0, tint=st.roof_tint, lean=.4)
    if s.detail < 2:
        with s.at(-3.0, 5.2, 0, .1): t.hay(s, 1.7, .8, .7)
        with s.at(-3.6, .8, 0, .1): t.trough(s, 2.0, .7, .5, st.wood, "water", "planks")
        with s.at(4.4, -.6, 80, .1): t.trough(s, 1.8, .6, .5, st.wood, "grain", "planks")
        with s.at(-4.2, -3.6, 0, .1): t.haystack(s, .95, 2.0)
        with s.at(4.0, -4.2, 10, .1): t.hay(s, 1.2, .8, .6)
        greenery(s, -7.2, 2, 1.0), greenery(s, 7.4, -2, 1.0, 24, .2)
    palm(s, .6, 7.8, 8.4)
    colours(s, st, -2.1, -7.6, 0, 6.8, (2.4, 1.5), garrison=(2.1, -7.6, 0, 6.8))


def skull(s):
    """Horns of a long-horned ox on a post."""
    s.use("fixed", (.93, .88, .76))
    s.sweep([vec(0, -.1, .55), vec(0, -.3, .3), vec(0, -.42, -.35)], [.30, .26, .13], "stone", s.segments(7, 5, 4), up=X)
    for k in (-1, 1):
        s.sweep([vec(k * .18, -.1, .55), vec(k * .9, -.05, .75), vec(k * 1.5, -.1, 1.4), vec(k * 1.55, -.1, 2.1)], [.14, .12, .08, .02], "stone", s.segments(6, 4, 3), up=Y)


def forge_kush(s, st):
    """The iron works of Meroe: tall clay furnaces with bellows, heaps of slag."""
    floor(s, -10.7, 10.7, -10.7, 10.7, "earth", (.62, .47, .36))
    top = block(s, st, -10.2, 1.0, 4.6, 10.2, 5.2, batter=.35, cornice=.8, parapet=.8, S=[door(st, -2.6, 1.9, 3.4), door(st, 3.0, 1.9, 3.4), small_window(st, .2, 2.4)], N=[small_window(st, q, 2.8) for q in (-3, 0, 3)], W=[small_window(st, 0, 2.8)], E=[small_window(st, 0, 2.8)])
    n.signs(s, -9.6, .4, 4.2, 4.9, lambda z: 4.6 + .35 * z / 5.2, "diamonds", (.94, .84, .64), .7)
    hut(s, WHITE, 3.0, 2.9, 3.7, -24, band=BANDS[3], x=6.2, y=6.6, over=1.0)
    s.use("fixed", st.wood)                          # the great open roof
    for x in (-8.6, -3.4, 1.8):
        for y in (-4.8, 2.0):
            s.pole(vec(x, y, -.3), vec(x, y, 5.0), .24, .2, "bark", s.segments(8, 6, 4))
    s.use("fixed", st.roof_tint), s.gable_roof(-9.4, 2.6, -5.2, 2.4, 4.8, 3.6, "x", "thatch", .8, .6, "wicker", (.70, .54, .36), st.wood)
    for i, (x, y) in enumerate(((5.0, -.8), (8.4, -2.2), (5.6, -4.8))):      # furnaces
        with s.here(x, y, .05, -30 + 20 * i):
            s.use("fixed", (.64, .38, .26))
            s.lathe(vec(0, 0, 0), [(1.45, -.3), (1.35, 1.2), (1.05, 2.6), (.80, 3.6), (.66, 4.0), (.50, 4.0), (.46, 3.6)], "daub", s.segments(16, 9, 6))
            with s.here(0, 0, 3.5): t.embers(s, .50)
            if s.detail < 2:
                s.use("fixed", (.40, .22, .16)), s.lathe(vec(0, 0, 0), [(1.38, 1.0), (1.44, 1.15), (1.30, 1.3)], "rope", s.segments(16, 9, 6))
                s.use("fixed", (.12, .07, .05)), s.poly([vec(-.42, -1.44, .05), vec(.42, -1.44, .05), vec(.42, -1.38, .8), vec(0, -1.34, 1.1), vec(-.42, -1.38, .8)], "dark")
                with s.here(0, -1.7, .05): t.embers(s, .34)
                with s.at(1.9, .2, 90, 0, .8): t.bellows(s)
    for x, y, r in ((9.4, -7.2, 1.5), (8.0, -8.8, 1.1), (3.4, -8.4, 1.0)):   # slag
        s.use("fixed", (.16, .14, .14)), s.lathe(vec(x, y, 0), [(r * 1.2, 0), (r * .8, r * .4), (r * .3, r * .7), (.02, r * .74)], "rock_sharp", s.segments(11, 7, 5))
    if s.detail < 2:
        for x, y, a in ((-6.4, -2.4, 20), (-1.6, -2.8, -15)):
            with s.at(x, y, a, .1): t.anvil(s)
        with s.at(-6.8, 1.0, 0, .1): t.hearth(s, 1.8, 1.4, .8, (.66, .44, .32), 3.2, "daub")
        with s.at(-1.0, 1.0, 0, .1): t.spear_rack(s, 2.4, 9, 2, (st.emblem, 38))
        with s.at(-8.8, -7.6, 0, .1): t.logs(s, 8, 2.4, .24)
        with s.at(-4.6, -7.8, 0, .1): t.ingots(s, 15, (.36, .32, .31))
        with s.at(-1.2, -7.6, 0, .1): t.vases(s, 4, 1.4, .5)
        with s.at(1.2, -7.0, 0, .1): t.basket(s, content="grain")
        with s.at(9.6, 3.0, -90, .1): t.armour_stand(s, (.40, .38, .37))
        with s.at(-5.0, 7.6, 0, top, .8): t.sacks(s, 4)
        greenery(s, -10.8, 3, 1.1)
    palm(s, 10.0, 9.8, 8.8)
    drape(s, -4.4, 4.62, 4.6, w=1.2, h=2.6, emblem=st.emblem)
    colours(s, st, -9.2, 9.2, top, 5.2, (2.8, 1.7), garrison=(0, 9.2, top, 5.2))


def market_kush(s, st):
    """A big round roof in the middle, booths and huts around it, goods from the south: ivory, hides, gold."""
    floor(s, -15.8, 15.8, -15.8, 15.8, *st.floor)
    disc(s, 7.4, "paving", (.84, .62, .43), .3, 0, 1.0)
    m = s.segments(12, 8, 6)
    for i in range(m):                               # carved posts
        a = 2 * math.pi * (i + .5) / m
        c = vec(math.cos(a) * 6.2, math.sin(a) * 6.2 + 1.0, .3)
        s.use("fixed", (.46, .28, .17)), s.pole(c, c + Z * 3.6, .26, .22, "wood", s.segments(8, 6, 4))
        s.use("fixed", YELLOW if i % 2 else RED), s.lathe(c, [(.29, 2.5), (.33, 2.7), (.29, 2.9)], "wood", s.segments(8, 6, 4))
    s.use("fixed", st.wood), s.pole(vec(0, 1.0, 0), vec(0, 1.0, 9.6), .32, .24, "bark", 8)
    s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 1.0, .3), 6.2, 3.6, 5.6, "thatch", 1.5, thick=.6, power=.92, wood=st.wood)
    s.use("fixed", t.GOLD), s.ball(vec(0, 1.0, 10.4), .42, "bronze")
    top = block(s, st, -10.0, 10.0, 11.0, 15.4, 5.6, batter=.4, cornice=.9, parapet=.8, S=[door(st, q, 1.9, 3.4) for q in (-7, -2.4, 2.4, 7)] + [small_window(st, q, 2.4) for q in (-4.7, 0, 4.7)], N=[small_window(st, q, 3) for q in (-6, -2, 2, 6)], E=[small_window(st, 0, 3)], W=[small_window(st, 0, 3)])
    n.signs(s, -9.3, 9.3, 4.4, 5.2, lambda z: 11.0 + .4 * z / 5.6, "diamonds", (.94, .84, .64), .8)
    hut(s, st, 3.0, 2.9, 3.7, 40, band=BANDS[1], x=-12.0, y=9.4, over=1.0), hut(s, WHITE, 3.0, 2.9, 3.7, -40, band=BANDS[2], x=12.0, y=9.4, over=1.0)
    hut(s, WHITE, 2.6, 2.7, 3.2, 90, band=BANDS[3], x=-12.8, y=-1.6, over=.9), hut(s, st, 2.6, 2.7, 3.2, -90, band=BANDS[0], x=12.8, y=-1.6, over=.9)
    goods = [("fruit", "figs", "grain", "oranges"), ("fish", "grain", "fish", "figs"), ("grain", "figs", "grain", "apples"), ("oranges", "fruit", "figs", "figs")]
    for i, (x, y, a, cloth) in enumerate(((-8.8, -9.4, 14, "player"), (8.8, -9.4, -14, (.90, .66, .30)), (-3.0, -11.6, 4, (.72, .30, .18)), (3.4, -11.6, -4, "player"))):
        with s.at(x, y, a, .1, 1.08): t.stall(s, 3.0, 2.0, 2.6, cloth, goods=goods[i], wood=st.wood)
    for i, (x, y) in enumerate(((-2.6, 1.6), (2.6, 1.6), (0, -2.2))):
        with s.at(x, y, 0, .3): t.rug(s, 1.6, 1.4, ((.72, .24, .14), (.24, .40, .44), (.84, .60, .24))[i])
        if s.detail < 2:
            with s.at(x, y + .2, 0, .4, .8): [lambda: t.vases(s, 5, 1.8, .7), lambda: t.ingots(s, 12, t.GOLD), lambda: ivory(s)][i]()
    if s.detail < 2:
        with s.at(-12.6, -7.0, 0, .1): t.bale(s), t.bale(s, 1.0, .7, 1.3, (.88, .62, .30))
        with s.at(12.8, -7.2, 0, .1): t.sacks(s, 6)
        with s.at(-12.0, -13.0, 40, .1): t.cart(s, st.wood, load="sacks")
        with s.at(7.8, 7.6, 0, .1): t.vases(s, 6, 2.0, .7)
        with s.at(-7.8, 7.8, 0, .1): t.crate(s, content="oranges")
        with s.at(0, 9.8, 0, .1): t.well(s, .8, .8, SAND)
        with s.here(12.4, -12.6, .1): hides(s, st)
        greenery(s, 15.8, 5, 1.2), greenery(s, -15.8, 4, 1.2, 26, .2)
    palm(s, -14.6, -10.0, 9.6), palm(s, 14.8, 14.4, 10.2), palm(s, -14.6, 14.2, 8.6)
    for x in (-15.0, 15.0):
        s.flag(vec(x, -14.6, 0), 9.0, (1.7, 3.8), 0, hang=True, emblem=st.emblem, r=.12)
    drape(s, -4.8, 11.02, 5.0, w=1.2, h=2.4, emblem=st.emblem), drape(s, 4.8, 11.02, 5.0, w=1.2, h=2.4, emblem=st.emblem)
    colours(s, st, -9.0, 14.4, top, 5.4, (3.0, 1.8), garrison=(9.0, 14.4, top, 5.4))


def ivory(s):
    s.use("fixed", (.94, .89, .76))
    for i in range(5):
        x = -.7 + i * .34
        s.sweep([vec(x, -.6, .08), vec(x + .04, 0, .12 + .04 * i), vec(x + .1, .5, .34), vec(x + .14, .8, .72)], [.11, .10, .07, .015], "stone", s.segments(7, 5, 3), up=X)


def hides(s, st):
    """Skins stretched on frames to dry."""
    for i, (x, tint) in enumerate(((-1.5, (.80, .58, .34)), (1.0, (.52, .36, .26)))):
        s.use("fixed", st.wood)
        for a, b in ((vec(x - 1, 0, 0), vec(x - .9, .3, 3.0)), (vec(x + 1, 0, 0), vec(x + .9, .3, 3.0)), (vec(x - 1.1, .28, 2.8), vec(x + 1.1, .28, 2.8)), (vec(x - 1.1, .05, .6), vec(x + 1.1, .05, .6))):
            s.pole(a, b, .07, .06, "bark", 5)
        s.use("fixed", tint)
        p = [vec(x + u * .85, .12 + .05 * v, v) for u, v in ((-.3, .75), (.3, .75), (.95, .95), (.62, 1.5), (.95, 2.4), (.3, 2.3), (0, 2.65), (-.3, 2.3), (-.95, 2.4), (-.62, 1.5), (-.95, .95))]
        s.poly(p, "fur"), s.poly([q + Y * .04 for q in p[::-1]], "skin")


# Soldiers ---------------------------------------------------------------------------------------------------------------------------------------------------------------

def barracks_kush(s, st):
    """A ring wall with a gate of two towers, the long hall of the guards, huts for the archers."""
    floor(s, -12.3, 12.3, -12.3, 12.3, *st.floor)
    enclosure(s, st, [(3.0, -11.6), (11.8, -11.6), (11.8, 11.8), (-11.8, 11.8), (-11.8, -11.6), (-3.0, -11.6)], 3.4, .9, "ashlar", st.fort_tint, None)
    for k in (-1, 1):                                # round towers at the gate
        with s.here(k * 4.2, -11.2):
            r = 2.1
            s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r + .5, -1.5), (r + .3, 1.6), (r + .1, 1.7), (r - .1, 7.2)], "ashlar", s.segments(18, 11, 7))
            s.use("fixed", st.stone), s.lathe(vec(0, 0, 0), [(r - .1, 7.0), (r + .35, 7.4), (r + .35, 7.9), (r - .4, 7.95), (.05, 7.96)], "stone", s.segments(18, 11, 7))
            crown(s, st, r + .1, 7.9, 9)
            s.use("fixed", (.94, .84, .64)), s.lathe(vec(0, 0, 0), [(r + .02, 5.4), (r - .02, 6.3)], "triangles", s.segments(18, 11, 7)) if s.detail < 2 else None
        drape(s, k * 4.2, -13.45, 6.8, w=1.3, h=3.2, emblem=st.emblem)
    s.use("fixed", st.stone), s.block(-2.6, 2.6, -11.9, -10.5, 5.2, 6.4, "ashlar_fine", "TBNESW")
    n.winged_sun(s, 0, -11.93, 5.25, 4.6, 1.1)
    top = block(s, st, -11.0, 11.0, 5.4, 11.2, 6.4, batter=.4, cornice=1.0, parapet=.9, S=[door(st, 0, 2.2, 3.7), door(st, -6.6, 1.8, 3.3), door(st, 6.6, 1.8, 3.3)] + [small_window(st, q, 2.6) for q in (-9, -3.4, 3.4, 9)], N=[small_window(st, q, 3.6) for q in (-7, 0, 7)], E=[small_window(st, 0, 3.6)], W=[small_window(st, 0, 3.6)])
    n.signs(s, -10.4, 10.4, 4.8, 5.8, lambda z: 5.4 + .4 * z / 6.4, "diamonds", (.94, .84, .64), 1.0)
    n.hall(s, st, -4.2, 4.2, 2.8, 5.5, 3.9, 4, 1, .1, .34, screen=False, cornice=.8, beam=.5)
    hut(s, WHITE, 2.8, 2.8, 3.4, 60, band=BANDS[1], x=-8.2, y=-1.4, over=.9), hut(s, st, 2.8, 2.8, 3.4, -60, band=BANDS[3], x=8.2, y=-1.4, over=.9)
    lion(s, -3.0, .4, .05, 0, .9, .9), lion(s, 3.0, .4, .05, 0, .9, .9)
    if s.detail < 2:
        for x, y in ((-3.4, -5.0), (0, -5.8), (3.4, -5.0)):
            with s.at(x, y, 0, .1): t.dummy(s)
        with s.at(-7.4, -7.6, 45, .1): t.butt(s, .8)
        with s.at(7.6, -7.4, 0, .1): t.spear_rack(s, 2.6, 9, 3, (st.emblem, 38, 37), oval=True)
        with s.at(6.0, 3.8, 0, .1): t.vases(s, 3, 1.2, .4)
        with s.at(-6.4, 3.6, 0, .1): t.spear_rack(s, 2.2, 8, 3, (38, st.emblem, 37), oval=True)
        with s.at(6.4, 8.2, 0, top, .8): t.sacks(s, 4)
        greenery(s, 12.2, 4, 1.1), greenery(s, -12.2, -5, 1.1, 24, .2)
    palm(s, -10.4, -9.6, 8.6), palm(s, 10.6, -9.8, 7.8)
    drape(s, -3.4, 5.42, 6.0, w=1.2, h=2.0, emblem=st.emblem), drape(s, 3.4, 5.42, 6.0, w=1.2, h=2.0, emblem=st.emblem)
    colours(s, st, -10.0, 10.2, top, 5.6, (3.2, 1.9), garrison=(10.0, 10.2, top, 5.6))


def crown(s, st, r, z, count, high=1.1, tint=None):
    """Pointed teeth around a round tower."""
    count = count if s.detail == 0 else max(5, round(count * .7)) if s.detail == 1 else 0
    s.use("fixed", tint or st.fort_tint)
    for i in range(count):
        a0, a1 = 2 * math.pi * (i + .14) / count, 2 * math.pi * (i + .86) / count
        am = (a0 + a1) / 2
        p = lambda a, q, zz: (math.cos(a) * q, math.sin(a) * q, zz)
        s.hexa([p(a0, r, z), p(a1, r, z), p(a1, r - .45, z), p(a0, r - .45, z)], [p(am - .06, r, z + high), p(am + .06, r, z + high), p(am + .06, r - .45, z + high), p(am - .06, r - .45, z + high)], st.fort)


def range_kush(s, st):
    """Ta-Seti, the land of the bow: targets under palms, a hall of the bowmen."""
    floor(s, -13.2, 13.2, -12.2, 12.2, "earth", (.80, .61, .42), ragged=.7)
    thorn_fence(s, [(12.6, -6.4), (12.6, 11.6), (-12.6, 11.6), (-12.6, -6.4)], 2.2)
    s.use("fixed", (.88, .66, .44)), s.poly([vec(-9.8, -5.4, .14), vec(9.8, -5.4, .14), vec(9.8, 9.6, .14), vec(-9.8, 9.6, .14)], "earth")
    s.use("fixed", st.wood)
    for x in (-3.4, 1.4, 6.2, 11.0):
        for y in (-11.2, -7.0):
            s.pole(vec(x, y, -.3), vec(x, y, 3.8), .22, .18, "bark", s.segments(8, 6, 4))
    s.use("fixed", st.roof_tint), s.gable_roof(-4.0, 11.8, -11.6, -6.6, 3.7, 3.0, "x", "thatch", .8, .6, "wicker", (.70, .54, .36), st.wood)
    hut(s, st, 3.6, 3.1, 4.2, 0, doors=(0, 180), band=BANDS[1], x=-8.8, y=-8.4, over=1.1, posts=True)
    for x in (-8.6, -2.9, 2.9, 8.6):
        with s.at(x, 9.2, s.chance(-4, 4), .1, 1.1): t.butt(s, .85)
    with s.here(0, -4.2, .05): t.statue(s, t.WARRIOR, "idle.spear", high=2.0, tint=DARK, strip="stone", base=SAND)
    if s.detail < 2:
        for x in (-5.8, 5.8):
            with s.at(x, 6.4, 0, .1): t.dummy(s)
        for x in (-1.6, 3.8, 8.6):
            with s.at(x, -5.2, 0, .1): t.basket(s, .34, .8, "grain")
            s.use("fixed", (.86, .78, .62))
            for i in range(9):
                a, q = s.chance(0, 6.3), s.chance(0, .32)
                s.bar(vec(x + math.cos(a) * q, -5.2 + math.sin(a) * q, .6), vec(x + math.cos(a) * q * 2, -5.2 + math.sin(a) * q * 2, 2.6), .05, .05)
        with s.at(-11.4, -.6, 90, .1): t.spear_rack(s, 2.4, 6, 2, (st.emblem, 37), oval=True)
        with s.at(11.4, 1.0, -90, .1): t.bench(s, 2.2)
        with s.at(3.8, -9.2, 0, .1): t.table(s, 1.8, .8, .8)
        with s.at(8.6, -9.2, 0, .1): t.vases(s, 4, 1.4, .5)
        with s.at(-1.0, -9.2, 0, .1): t.rug(s, 1.4, 1.8)
        greenery(s, 13, 9, 1.2), greenery(s, -13, 3, 1.1)
    palm(s, -11.2, 10.2, 9.6), palm(s, 11.4, 10.0, 8.6), palm(s, 11.6, -4.4, 7.6), palm(s, -4.8, -11.4, 8.0)
    for x in (-3.4, 11.0):
        drape(s, x, -11.75, 3.3, w=1.1, h=2.4, emblem=st.emblem)
    colours(s, st, -12.0, -11.4, 0, 9.6, (3.0, 1.8), garrison=(12.2, 11.2, 0, 9.0))


def stable_kush(s, st):
    floor(s, -12.0, 12.0, -13.0, 13.0, "earth", (.76, .57, .40))
    box = lambda c: dict(gate(st, c, 2.3, 3.4, frame="stone", thick=.3, deep=.8))
    top = block(s, st, -11.6, 11.6, 6.8, 12.6, 5.0, batter=.35, cornice=.9, parapet=.8, S=[box(c) for c in (-8.4, -4.2, 0, 4.2, 8.4)], N=[small_window(st, c, 3) for c in (-8, -4, 0, 4, 8)], E=[small_window(st, 0, 3)], W=[small_window(st, 0, 3)])
    n.signs(s, -11.0, 11.0, 3.95, 4.6, lambda z: 6.8 + .35 * z / 5.0, "horses", (.94, .80, .58), .65)
    for k in (-1, 1):                                # thatched rows of boxes
        a, b = sorted((k * 11.6, k * 7.0))
        s.use("fixed", st.wood)
        for y in (-11.6, -7.4, -3.2, 1.0, 5.2):
            s.pole(vec(k * 7.3, y, -.3), vec(k * 7.3, y, 3.4), .2, .17, "bark", s.segments(8, 6, 4))
        i, o = ("E", "W") if k < 0 else ("W", "E")
        e = k * 11.4
        s.use("fixed", st.wall_tint)
        p, q = ((e, 6.6), (e, -12.2)) if k < 0 else ((e, -12.2), (e, 6.6))
        s.wall(p, q, -.8, 3.6, st.wall, back=.4)
        s.use("fixed", st.roof_tint), s.gable_roof(a - .2, b + .2, -12.4, 6.4, 3.4, 2.4, "y", "thatch", .7, .5, "wicker", (.70, .54, .36), st.wood)
        for y in (-9.5, -5.3, -1.1, 3.1):
            s.use("fixed", shade_of(st.wood, 1.2))
            s.pole(vec(k * 7.3, y - 2, 1.0), vec(k * 7.3, y + 2, 1.0), .09, .09, "bark", 5), s.pole(vec(k * 7.3, y - 2, 1.9), vec(k * 7.3, y + 2, 1.9), .09, .09, "bark", 5)
            if s.detail < 2:
                with s.at(k * 10.2, y, 90, .1): t.hay(s, 1.3, .7, .6)
    lion(s, -3.6, -12.0, 0, 0, .9, 1.1), lion(s, 3.6, -12.0, 0, 0, .9, 1.1)
    if s.detail < 2:
        with s.at(0, -2.6, 0, .1): t.trough(s, 3.0, .8, .6, SAND)
        with s.at(-3.6, 4.4, 5, .1): t.haystack(s, 1.1, 2.4)
        with s.at(3.8, 4.4, 0, .1): t.sacks(s, 5)
        with s.at(3.2, -7.6, 60, .1): t.cart(s, st.wood)
        with s.at(-3.6, -6.8, 0, .1): t.vases(s, 4, 1.4, .4)
        greenery(s, 12.2, 8, 1.1), greenery(s, -12.2, -4, 1.1, 24, .2)
    palm(s, -4.8, -9.6, 8.8), palm(s, 5.2, -.2, 8.0)
    for x in (-10.0, -5.0, 5.0, 10.0):
        drape(s, x + (1.0 if x < 0 else -1.0), 6.82, 3.9, w=.9, h=2.2, emblem=5)
    colours(s, st, -10.6, 11.6, top, 5.4, (3.0, 1.8), garrison=(10.6, 11.6, top, 5.4))


def elephants_kush(s, st):
    """The Great Enclosure of Musawwarat: courts on terraces joined by ramps, columns carved with elephants."""
    X0, Y0 = 15.2, 14.2
    floor(s, -X0, X0, -Y0, Y0, *st.floor)
    enclosure(s, st, [(3.4, -13.8), (15.0, -13.8), (15.0, 14.0), (-15.0, 14.0), (-15.0, -13.8), (-3.4, -13.8)], 3.6, .9, "ashlar", st.fort_tint, None)
    for k in (-1, 1):
        block(s, st, *sorted((k * 5.4, k * 3.0)), -14.4, -12.2, 5.8, wall="ashlar_fine", tint=st.fort_tint, batter=.25, cornice=1.0)
        with s.here(k * 4.2, -13.3, 6.5, 0, .72): t.animal(s, "elephant_african", .55, SAND, "stone")
        drape(s, k * 4.2, -14.42, 4.9, w=1.2, h=2.6, emblem=36)
    s.use("fixed", st.fort_tint), s.block(-8.6, 8.6, 1.0, 13.4, -1, 1.9, "ashlar", cap_strip="paving", bevel=.06)
    s.hexa([(-2.4, -6.4, -.4), (2.4, -6.4, -.4), (2.4, 1.0, -.4), (-2.4, 1.0, -.4)], [(-2.4, -6.4, .06), (2.4, -6.4, .06), (2.4, 1.0, 1.9), (-2.4, 1.0, 1.9)], "ashlar", cap_strip="paving")     # ramp
    box = lambda c, w=3.8, hh=5.6: dict(gate(st, c, w, hh, frame="stone", thick=.35, deep=1.0))
    top = block(s, st, -7.8, 7.8, 5.4, 13.0, 8.0, 1.9, wall="ashlar_fine", tint=st.fort_tint, batter=.45, cornice=1.4, parapet=.8, base=False, S=[box(0, 4.2, 5.8)] + [small_window(st, q, 4.4) for q in (-5.4, 5.4)], N=[small_window(st, q, 4.6) for q in (-4, 0, 4)], E=[small_window(st, 0, 4.6)], W=[small_window(st, 0, 4.6)])
    s.use("fixed", (.92, .76, .54)), s.quad(vec(-7.2, 5.4 + .33, 8.0), vec(7.2, 5.4 + .33, 8.0), vec(7.2, 5.4 + .40, 9.3), vec(-7.2, 5.4 + .40, 9.3), "elephants", 2)
    for x in (-6.4, -3.6, 3.6, 6.4):
        s.column(vec(x, 2.6, 1.9), 5.2, .5, "bell", st.column, second=st.more["capital"])
    s.use("fixed", st.stone), s.block(-7.2, 7.2, 2.0, 3.2, 7.1, 7.9, "ashlar_fine", "TBNESW")
    n.cavetto(s, -7.2, 7.2, 2.0, 3.2, 7.9, .9, st.more["lip"], st.more["leaves"], "SN")
    for k in (-1, 1):                                # the boxes at the sides
        a, b = sorted((k * 14.4, k * 9.4))
        block(s, st, a, b, -10.6, 13.0, 6.8, batter=.4, cornice=1.0, parapet=.6, **{("E" if k < 0 else "W"): [box(c, 3.6, 5.0) for c in (-8.4, -2.8, 2.8, 8.4)], ("W" if k < 0 else "E"): [small_window(st, c, 4) for c in (-8, 0, 8)], "S": [small_window(st, 0, 3.4)]})
        if s.detail < 2:
            with s.at(k * 7.2, -9.4, 0, .1): t.hay(s, 1.7, 1.1, .9)
            with s.at(k * 6.6, -2.4, 90, .1): t.logs(s, 7, 2.4, .25)
        palm(s, k * 7.0, -11.4, 9.0)
    n.lotus_pool(s, -5.8, -5.6, 3.0, 4.0, st, .02) if s.detail < 2 else None
    if s.detail < 2:
        with s.at(5.4, -5.8, 0, .1): t.trough(s, 2.6, 1.0, .7, SAND)
        with s.at(5.6, 2.2, 0, 1.9): t.vases(s, 3, 1.2, .4)
        greenery(s, 15.4, 3, 1.2), greenery(s, -15.4, -3, 1.2, 24, .2)
    colours(s, st, -6.6, 11.8, top, 5.8, (3.4, 2.0), garrison=(6.6, 11.8, top, 5.8))


def arsenal_kush(s, st):
    floor(s, -14.8, 14.8, -14.8, 14.8, "earth", (.78, .58, .41))
    top = block(s, st, -14.4, -1.0, 2.0, 14.4, 7.6, batter=.5, cornice=1.2, parapet=.9, S=[gate(st, 0, 5.0, 5.8)] + [small_window(st, q, 5.0) for q in (-4.6, 4.6)], W=[small_window(st, q, 4.8) for q in (-4, 0, 4)], N=[small_window(st, q, 4.8) for q in (-4, 0, 4)], E=[small_window(st, 3, 4.8)])
    n.signs(s, -13.4, -2.0, 6.0, 7.0, lambda z: 2.0 + .5 * z / 7.6, "diamonds", (.94, .84, .64), 1.0)
    s.use("fixed", st.wood)
    for x in (1.0, 7.4, 13.8):
        for y in (3.4, 8.6, 13.8):
            s.pole(vec(x, y, -.3), vec(x, y, 5.6), .28, .22, "bark", s.segments(8, 6, 4))
    s.use("fixed", st.roof_tint), s.gable_roof(.4, 14.4, 2.8, 14.4, 5.4, 4.8, "x", "thatch", .9, .6, "wicker", (.70, .54, .36), st.wood)
    with s.here(7.4, 7.6, .1, 90): h.engine_frame(s, st)
    with s.here(-9.0, -7.4, .1, 8): tower_on_wheels(s, st)
    with s.at(2.0, -9.4, -90, .1, 1.05): t.crane(s, 5.6, 3.4, st.wood)
    hut(s, WHITE, 3.0, 2.9, 3.7, -50, band=BANDS[1], x=11.0, y=-9.6, over=1.0)
    if s.detail < 2:
        with s.at(10.6, -2.4, 4, .1): t.timber(s, 16, 3.4)
        with s.at(5.4, -2.0, -4, .1): t.logs(s, 9, 3.2, .28)
        with s.at(-3.4, -12.6, 10, .1): t.blocks(s, 7, .8, SAND)
        with s.at(5.4, -13.2, 0, .1): t.boulders(s, 7, .3, .7, SAND)
        for i in range(3):
            with s.at(13.6, .2 + .8 * i, 72, .1): t.wheel(s, .9)
        with s.at(-12.8, -.4, 0, .1): t.vases(s, 4, 1.4, .4)
        with s.at(-2.4, -.4, 0, .1): t.table(s, 2.2, .9, .9)
        with s.at(-6.4, 8.8, 0, top, .9): t.timber(s, 8, 2.6)
        greenery(s, 14.8, -4, 1.2), greenery(s, -14.8, -3, 1.2)
    palm(s, 13.6, -13.4, 9.2), palm(s, -13.4, -13.0, 8.6)
    drape(s, -11.4, 2.02, 6.6, w=1.4, h=3.4, emblem=st.emblem), drape(s, -4.0, 2.02, 6.6, w=1.4, h=3.4, emblem=st.emblem)
    colours(s, st, -13.0, 13.0, top, 6.0, (3.4, 2.0), garrison=(-2.4, 13.0, top, 5.8))


def tower_on_wheels(s, st):
    """The frame of a siege tower."""
    g.framework(s, -2.2, 2.2, -2.4, 2.4, .9, 8.6, (.62, .44, .28), .2, .06, rows=3)
    s.use("fixed", (.64, .46, .30))
    for z in (.95, 3.6, 6.2, 8.6):
        s.block(-2.1 + .03 * z, 2.1 - .03 * z, -2.3 + .03 * z, 2.3 - .03 * z, z, z + .16, "planks", "TBNESW")
    s.use("fixed", (.72, .50, .32)), s.quad(vec(-2.25, -2.5, 1.0), vec(2.25, -2.5, 1.0), vec(2.1, -2.36, 6.2), vec(-2.1, -2.36, 6.2), "fur", 1, 2)
    for x in (-2.3, 2.3):
        for y in (-1.6, 1.6):
            with s.here(x, y, 0): t.wheel(s, .95, 8, (.52, .36, .22), solid=True)


def tower_kush(s, st):
    """A round tower of red stone on a square foot, with a gallery under thatch."""
    floor(s, -4.9, 4.9, -4.9, 4.9, *st.floor)
    base = block(s, st, -4.5, 4.5, -4.5, 4.5, 5.0, wall="ashlar", tint=st.fort_tint, batter=.45, cornice=.9, parapet=.2, S=[door(st, 0, 2.0, 3.5)], E=[small_window(st, 0, 2.6)], W=[small_window(st, 0, 2.6)], N=[small_window(st, 0, 2.6)])
    r = 3.5
    k = s.segments(24, 14, 8)
    s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r + .3, 4.6), (r + .25, 5.6), (r, 6.0), (r - .25, 14.0)], "ashlar", k)
    if s.detail < 2:
        s.use("fixed", (.94, .84, .64)), s.lathe(vec(0, 0, 0), [(r - .11, 10.2), (r - .15, 11.4)], "triangles", k)
        s.use("fixed", (.40, .50, .50)), s.lathe(vec(0, 0, 0), [(r - .08, 9.5), (r - .11, 10.2)], "diamonds", k)
        for i in range(8):
            with s.here(0, 0, 0, 22 + 45 * i): s.use("fixed", (1, 1, 1)), s.picture(vec(-.3, -r + .02, 7.0), vec(.3, -r + .02, 7.0), vec(.3, -r + .07, 8.7), vec(-.3, -r + .07, 8.7), "windows", 12)
    s.use("fixed", st.stone), s.lathe(vec(0, 0, 0), [(r - .3, 13.6), (r + .55, 14.1), (r + .55, 14.6), (.05, 14.62)], "stone", k)
    s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r + .50, 14.6), (r + .46, 15.5), (r + .1, 15.5), (r + .1, 14.6)], "ashlar", k)
    crown(s, st, r + .48, 15.5, 11, .9)
    m = s.segments(8, 6, 4)
    s.use("fixed", st.wood)
    for i in range(m):
        a = 2 * math.pi * (i + .5) / m
        s.pole(vec(math.cos(a) * 2.7, math.sin(a) * 2.7, 14.6), vec(math.cos(a) * 2.7, math.sin(a) * 2.7, 18.0), .15, .13, "bark", 6)
    s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 0, 14.6), 2.7, 3.2, 3.2, "thatch", 1.0, thick=.42, wood=st.wood)
    if s.detail < 2:
        with s.at(3.4, -5.3, 20, .1): t.vases(s, 3, 1.0, .3)
        greenery(s, 4.9, 3.0, 1.0), greenery(s, -4.9, -1.0, 1.0)
        shields_on(s, st, [(-2.6, -4.32, 3.6, 0), (2.6, -4.32, 3.6, 0)], .8)
    for a in (0, 90, 180, 270):
        with s.here(0, 0, 0, a): drape(s, 0, -r + .05, 13.2, w=1.5, h=3.4, emblem=st.emblem)
    colours(s, st, 0, 0, 20.4, 4.4, (3.0, 1.8), garrison=(-3.4, 1.6, 14.6, 5.6))


def sentry_kush(s, st):
    disc(s, 4.3, "earth", (.78, .58, .41), .1)
    r = 2.7
    k = s.segments(20, 12, 7)
    s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r + .6, -1), (r + .45, 1.2), (r + .2, 1.3), (r - .15, 9.0)], "ashlar", k)
    s.use("fixed", st.stone), s.lathe(vec(0, 0, 0), [(r - .2, 8.6), (r + .4, 9.0), (r + .4, 9.4), (.05, 9.42)], "stone", k)
    crown(s, st, r + .34, 9.4, 9, 1.2)
    with s.here(0, 0, 0): s.use("fixed", (1, 1, 1)), s.picture(vec(-.8, -r - .47, 0), vec(.8, -r - .47, 0), vec(.8, -r - .22, 2.9), vec(-.8, -r - .22, 2.9), "doors", 3)
    n.door_frame(s, st, 0, -r - .25, 1.7, 2.9, 0, .35, .3, sun=False, high=.6)
    if s.detail < 2:
        s.use("fixed", (.94, .84, .64)), s.lathe(vec(0, 0, 0), [(r - .02, 6.4), (r - .06, 7.4)], "triangles", k)
        with s.at(2.8, -3.0, 0, .1): t.firewood(s, .9, 3)
        greenery(s, -3.4, -2, .9)
    s.use("fixed", st.wood)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        s.pole(vec(math.cos(a) * 2.0, math.sin(a) * 2.0, 9.4), vec(math.cos(a) * 2.0, math.sin(a) * 2.0, 12.6), .14, .12, "bark", 6)
    s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 0, 9.4), 2.0, 3.1, 2.6, "thatch", 1.0, thick=.4, wood=st.wood)
    for a in (-60, 60, 180):
        with s.here(0, 0, 0, a): drape(s, 0, -r - .05, 6.2, w=1.2, h=2.8, emblem=st.emblem)
    colours(s, st, 0, 0, 14.6, 4.0, (2.6, 1.6), garrison=(-2.0, 1.6, 9.4, 5.4))


def fortress_kush(s, st):
    """Walls with round bastions around the white keep of the king."""
    floor(s, -14.6, 14.6, -14.6, 14.6, *st.floor)
    q, walk = 12.4, 9.4
    for x0, x1, y0, y1, out in ((-q, q, -q - .9, -q + 1.3, "S"), (-q, q, q - 1.3, q + .9, "N"), (-q - .9, -q + 1.3, -q, q, "W"), (q - 1.3, q + .9, -q, q, "E")):
        for a, b in ([(x0, -3.4), (3.4, x1)] if out == "S" else [(x0, x1)]):
            mass(s, st, a, b, y0, y1, walk, roof="flat", wall=st.fort, tint=st.fort_tint, base=("ashlar", st.base_tint, 2.0), parapet=.8, merlon=False, quoins=False, floor=("paving", (.80, .60, .42)))
            s.merlons(*g.rim(a, b, y0, y1)[out], walk + .8, "point", 1.1, 1.2, .5, .45, st.fort, st.fort_tint)
    spots = [(-q, -q, 2.7, 13.2, 1), (q, -q, 2.7, 13.2, 1), (q, q, 2.7, 13.2, 1), (-q, q, 2.7, 13.2, 1), (-q - .5, 0, 2.2, 10.6, 0), (q + .5, 0, 2.2, 10.6, 0), (0, q + .5, 2.2, 10.6, 0), (-7.6, -q - .5, 1.9, 10.6, 0), (7.6, -q - .5, 1.9, 10.6, 0), (-3.9, -q - .6, 2.1, 13.4, 1), (3.9, -q - .6, 2.1, 13.4, 1)]
    k = s.segments(20, 12, 7)
    for x, y, r, high, hat in spots:
        with s.here(x, y):
            s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r + .6, -1.5), (r + .4, 2.0), (r + .2, 2.1), (r - .1, high)], "ashlar", k)
            s.use("fixed", st.stone), s.lathe(vec(0, 0, 0), [(r - .15, high - .5), (r + .4, high), (r + .4, high + .4), (.05, high + .42)], "stone", k)
            crown(s, st, r + .34, high + .4, max(7, round(r * 3.6)), 1.2)
            if s.detail < 2:
                s.use("fixed", (.94, .84, .64)), s.lathe(vec(0, 0, 0), [(r + .03, high - 2.4), (r, high - 1.3)], "triangles", k)
            if abs(x) > 5 and abs(y) > 5 and hat:
                colours(s, st, 0, 0, high + .4, 6.6, (3.2, 1.9)) if y > 0 else None
        if hat:
            drape(s, x, y - r - .02, high - 2.6, w=1.4, h=4.0, emblem=st.emblem)
    s.use("fixed", st.stone), s.block(-2.4, 2.4, -q - 1.3, -q + 1.3, 6.2, 9.4, "ashlar_fine", "TBNESW", cap_strip="paving")
    n.winged_sun(s, 0, -q - 1.33, 6.4, 4.2, 1.2)
    s.merlons((-2.2, -q - 1.2), (2.2, -q - 1.2), 9.4, "point", 1.0, 1.2, .5, .45, st.fort, st.fort_tint)
    g.leaves_of_gate(s, -2.2, 2.2, -q + .2, .1, 6.2, "planks", st.wood, picture=3)
    top = block(s, WHITE, -7.4, 7.4, -.4, 9.4, 9.0, batter=.7, cornice=1.3, parapet=1.0, S=[door(st, 0, 2.4, 4.0), small_window(st, -5, 2.6), small_window(st, 5, 2.6)] + [small_window(st, c, 6.0, .9, 1.4) for c in (-5, -2.5, 0, 2.5, 5)], N=[small_window(st, c, 6) for c in (-5, 0, 5)], E=[small_window(st, c, 6) for c in (-3, 0, 3)], W=[small_window(st, c, 6) for c in (-3, 0, 3)])
    n.signs(s, -6.4, 6.4, 7.6, 8.6, lambda z: -.4 + .7 * z / 9, "diamonds", (.84, .48, .28), 1.0)
    up = block(s, st, -4.4, 4.4, 1.6, 7.8, 5.2, top, batter=.35, cornice=1.0, parapet=.9, base=False, S=[small_window(st, c, 1.8, .9, 1.4) for c in (-2.4, 0, 2.4)], N=[small_window(st, c, 1.8) for c in (-2.4, 2.4)], E=[small_window(st, 0, 1.8)], W=[small_window(st, 0, 1.8)])
    teeth(s, st, -4.0, 4.0, 2.0, 7.4, up + .9, "point", st.wall_tint, st.wall, wide=.9, high=1.1, gap=.4)
    n.hall(s, st, -4.0, 4.0, -3.4, -.2, 4.4, 4, 1, .1, .40, screen=False, cornice=.9, beam=.6)
    lion(s, -5.4, -4.6, 0, 0, 1.1, 1.3, DARK), lion(s, 5.4, -4.6, 0, 0, 1.1, 1.3, DARK)
    hut(s, st, 2.5, 2.7, 3.2, 60, band=BANDS[1], x=-8.0, y=-7.4, over=.8), hut(s, CLAY, 2.5, 2.7, 3.2, -60, band=BANDS[3], x=8.0, y=-7.4, over=.8)
    if s.detail < 2:
        with s.at(-3.2, -8.0, 0, .1): t.dummy(s)
        with s.at(3.2, -8.0, 0, .1): t.dummy(s)
        with s.at(9.6, .6, -90, .1): t.spear_rack(s, 2.6, 9, 3, (st.emblem, 38, 37), oval=True)
        with s.at(-9.6, .6, 90, .1): t.spear_rack(s, 2.6, 9, 3, (38, st.emblem, 37), oval=True)
        with s.at(9.4, 9.0, 0, .1): t.sacks(s, 5)
        with s.here(-9.2, 8.8): jar(s, 1.2, 3.0)
    palm(s, -9.4, 4.8, 9.6), palm(s, 9.4, 5.0, 10.6)
    drape(s, -3.7, -.38, 8.0, w=1.3, h=2.6, emblem=st.emblem), drape(s, 3.7, -.38, 8.0, w=1.3, h=2.6, emblem=st.emblem)
    colours(s, st, -3.4, 6.8, up, 6.6, (4.0, 2.4), garrison=(3.4, 6.8, up, 6.4))


# Gods and kings ---------------------------------------------------------------------------------------------------------------------------------------------------------------

def pyramid(s, st, w, h, x=0.0, y=0.0, z=0.0, courses=22, plaster=None, tip=True, broken=False, chapel=True):
    """A steep pyramid of Meroe: courses of sandstone, smooth ribs along the edges, a chapel with a small pylon in front."""
    with s.here(x, y, z):
        a = w / 2
        s.use("fixed", shade_of(st.fort_tint, .9)), s.block(-a - .5, a + .5, -a - .5, a + .5, -1.5, .5, "ashlar", bevel=.06)
        count = courses if s.detail == 0 else round(courses * .5) if s.detail == 1 else 1
        top = .10 * w
        half = lambda f: a + (top / 2 - a) * f
        tint = st.fort_tint
        if s.detail == 2:
            s.use("fixed", tint), s.hexa([(-a, -a, .5), (a, -a, .5), (a, a, .5), (-a, a, .5)], [(-top / 2, -top / 2, h), (top / 2, -top / 2, h), (top / 2, top / 2, h), (-top / 2, top / 2, h)], "ashlar", split=2)
        else:
            for i in range(count):
                f0, f1 = i / count, (i + 1) / count
                q, q1 = half(f0), half(f1)
                z0, z1 = .5 + (h - .5) * f0, .5 + (h - .5) * f1
                tone = plaster if plaster and f0 > .52 else shade_of(tint, s.chance(.93, 1.07))
                s.use("fixed", tone)
                e = q - (q - q1) * .30
                strip = "plaster_worn" if plaster and f0 > .52 else "ashlar"
                s.hexa([(-q, -q, z0), (q, -q, z0), (q, q, z0), (-q, q, z0)], [(-e, -e, z1), (e, -e, z1), (e, e, z1), (-e, e, z1)], strip, "TNESW", split=max(1, round(q / 3)))
            if plaster:                              # a painted band where the plaster begins
                f = .52
                q = half(f) + .05
                z0 = .5 + (h - .5) * f
                s.use("fixed", (.92, .72, .40))
                for (p0, p1) in g.rim(-q, q, -q, q).values():
                    s.quad(vec(*p0, z0), vec(*p1, z0), vec(p1[0] * .96, p1[1] * .96, z0 + .9), vec(p0[0] * .96, p0[1] * .96, z0 + .9), "rosettes", max(1, round(q)))
        for kx in (-1, 1):                           # ribs
            for ky in (-1, 1):
                s.use("fixed", shade_of(st.stone, 1.03)), s.bar(vec(kx * (a - .1), ky * (a - .1), .3), vec(kx * top / 2, ky * top / 2, h), .5, .5, "stone", taper=.5)
        if tip:
            q = top / 2
            s.use("fixed", t.GOLD), s.lathe(vec(0, 0, h - .1), [(q * 1.5, 0), (q * 1.5, .3), (q * .9, .4), (.02, 2.2)], "bronze", 4, start=math.pi / 4)
        if chapel:
            c = w * .30
            y0 = -a - w * .30
            s.use("fixed", st.stone), s.block(-c * .74, c * .74, y0 + .8, -a + w * .12, -1, w * .30, "ashlar_fine", cap_strip="paving")
            n.cavetto(s, -c * .74, c * .74, y0 + .8, -a + w * .12, w * .30, .6, st.more["lip"], st.more["leaves"], "EW")
            n.pylon(s, st, 0, y0 - .6, c * 2.1, 1.5, w * .40, c * .62, w * .22, batter=.25, murals=(7, 7), masts=0, banner=False, cornice=.7, passage=False, glyphs=False)


def pyramid_large(s, st):
    floor(s, -10.8, 10.8, -12.8, 12.8, "earth", (.84, .64, .45), ragged=.8)
    pyramid(s, st, 15.0, 23.5, 0, 4.6, courses=26, plaster=(.93, .80, .62))
    for k in (-1, 1):
        lion(s, k * 4.4, -9.8, 0, 0, 1.0, 1.2)
        with s.here(k * 7.6, -9.0): t.obelisk(s, 8.6, 1.1, (.78, .50, .36))
        with s.here(k * 2.4, -10.6): t.brazier(s, 1.9)
        s.flag(vec(k * 9.6, -11.4, 0), 9.6, (1.7, 4.2), 0, hang=True, emblem=st.emblem, r=.12)
    with s.at(0, -9.2, 0, .1, .9): t.altar(s, 1.4, .9, .9, SAND, "lotus")
    if s.detail < 2:
        with s.at(-1.6, -11.2, 0, .1): t.vases(s, 3, 1.0, .3)
        greenery(s, 10.4, 8, 1.1, 24, .2), greenery(s, -10.4, 0, 1.1, 24, .1)
        for x, y in ((9.6, -4), (-9.8, 9.6), (9.4, 11.4)):
            with s.here(x, y): t.boulders(s, 4, .5, .8, SAND)
    colours(s, st, -9.6, -4.4, 0, 9.0, (3.0, 1.8), garrison=(9.6, -4.4, 0, 9.0))


def pyramid_small(s, st):
    floor(s, -8.8, 8.8, -8.8, 8.8, "earth", (.84, .64, .45), ragged=.8)
    pyramid(s, st, 9.6, 14.6, -1.8, 2.6, courses=18, plaster=None)
    pyramid(s, st, 5.0, 7.4, 6.0, 5.2, courses=11, plaster=(.93, .80, .62), chapel=False)
    lion(s, -5.6, -6.2, 0, 0, .8, 1.0), lion(s, 2.0, -6.2, 0, 0, .8, 1.0)
    for x in (-3.6, 0):
        with s.here(x, -6.8): t.brazier(s, 1.7)
    with s.here(6.0, 1.2): t.stele(s, 3.0, 1.3, SAND)
    if s.detail < 2:
        with s.at(5.6, -3.0, 0, .1): t.vases(s, 3, 1.2, .4)
        with s.here(7.4, -6.6): t.boulders(s, 4, .5, .8, SAND)
        greenery(s, 8.4, -1, 1.0, 22, .2)
    palm(s, 7.4, -4.8, 8.2)
    s.flag(vec(-8.0, -7.6, 0), 8.4, (1.6, 3.8), 0, hang=True, emblem=st.emblem, r=.12)
    colours(s, st, -8.0, 6.8, 0, 9.0, (2.8, 1.7), garrison=(8.0, 8.0, 0, 9.0))


def temple_lion(s, st):
    """The temple of Apedemak at Naga: one hall behind a pylon where king and queen defeat their enemies."""
    floor(s, -12.0, 12.0, -18.0, 18.0, "paving", (.84, .62, .43))
    s.use("fixed", st.fort_tint), s.block(-10.0, 10.0, -8.4, 17.2, -1.5, 1.5, "ashlar", cap_strip="paving", bevel=.08, split=3 if s.detail == 0 else 1)
    s.hexa([(-2.8, -15.6, -.4), (2.8, -15.6, -.4), (2.8, -8.4, -.4), (-2.8, -8.4, -.4)], [(-2.8, -15.6, .1), (2.8, -15.6, .1), (2.8, -8.4, 1.5), (-2.8, -8.4, 1.5)], "ashlar", cap_strip="paving")
    with s.here(0, 0, 1.5):
        n.pylon(s, st, 0, -7.0, 18.4, 4.0, 12.4, 4.2, 6.4, murals=(7, 7), masts=2, cornice=1.7)
        top = block(s, st, -8.0, 8.0, -3.2, 16.0, 8.4, wall="ashlar_fine", tint=st.fort_tint, batter=.5, cornice=1.6, parapet=.6, base=False, N=[small_window(st, 0, 5.8)])
        if s.detail < 2:
            for k in (-1, 1):
                f = lambda z: k * (8.03 - .5 * z / 8.4)
                a, b = (15.2, -2.6) if k < 0 else (-2.6, 15.2)
                m = (a + b) / 2
                for p, q in ((a, m), (m, b)):
                    s.use("fixed", (1, .96, .9)), s.picture(vec(f(1.4), p, 1.4), vec(f(1.4), q, 1.4), vec(f(6.8), q, 6.8), vec(f(6.8), p, 6.8), "murals", 7)
            s.use("fixed", (1, .96, .9)), s.picture(vec(7.0, 16.03 - .08, 1.4), vec(-7.0, 16.03 - .08, 1.4), vec(-7.0, 16.03 - .40, 6.8), vec(7.0, 16.03 - .40, 6.8), "murals", 7)
    for k in (-1, 1):
        lion(s, k * 4.6, -12.0, 0, 0, 1.4, 1.6), lion(s, k * 4.6, -16.2, 0, 0, 1.1, 1.2, DARK)
        with s.here(k * 9.4, -11.4): t.obelisk(s, 10.4, 1.3, (.78, .50, .36))
        palm(s, k * 10.8, -15.2, 9.6), palm(s, k * 11.2, 2, 8.4), palm(s, k * 11.2, 12, 10.0)
    if s.detail < 2:
        for k in (-1, 1):
            with s.at(k * 2.0, -8.2, 0, 1.5, 1.1): t.brazier(s, 1.2)
        with s.at(8.6, -8.2, 0, .1): t.vases(s, 4, 1.4, .5)
        greenery(s, 11.0, 7, 1.2, 26, .2), greenery(s, -11.0, -3, 1.2, 26, .2)
    colours(s, st, -6.6, 14.6, 1.5 + top, 6.0, (3.4, 2.0), garrison=(6.6, 14.6, 1.5 + top, 6.0))


def temple_amun(s, st):
    """The house of Amun: an avenue of rams, a kiosk, two pylons, courts and halls."""
    floor(s, -16.0, 16.0, -31.0, 31.0, "paving", (.84, .62, .43))
    for k in (-1, 1):
        for i in range(5):
            with s.here(k * 4.2, -28.6 + i * 4.0, .1, 0, .74): n.sphinx(s, 1.0, SAND, ram=True)
        for i, y in enumerate((-29.0, -20.6, -13.2)):
            palm(s, k * (9.4 + 1.2 * (i % 2)), y, 9.0 + (i % 3))
        with s.here(k * 7.8, -11.8, .1): t.obelisk(s, 15.6, 1.8, (.78, .50, .36))
        with s.here(k * 11.4, -11.0, .1, 0, 1.15): n.colossus(s, 1.0, DARK)
        n.lotus_pool(s, k * 12.4, -22.6, 4.6, 6.4, st, .05)
    n.kiosk(s, st, 0, -13.4 + 1.4, 5.6, 6.4, 6.4, 2, 3, 0, .5)
    n.pylon(s, st, 0, -7.0, 30.0, 5.2, 17.0, 5.4, 8.2, murals=(7, 7), masts=2, cornice=2.2)
    y0, y1 = -1.8, 12.4
    for k in (-1, 1):
        e = 13.0
        s.use("fixed", st.fort_tint)
        a, b = ((k * e, 28.0), (k * e, y0)) if k < 0 else ((k * e, y0), (k * e, 28.0))
        s.wall(a, b, -1, 7.8, "ashlar_fine", back=1.0)
        n.cavetto(s, *sorted((k * e, k * (e - 1.0))), y0, 28.0, 7.8, 1.1, st.more["lip"], st.more["leaves"], "E" if k > 0 else "W")
        if s.detail < 2:
            for i in range(3):
                p, q = y0 + .6 + 9.6 * i, y0 + 9.8 + 9.6 * i
                a, b = (q, p) if k < 0 else (p, q)
                s.use("fixed", (1, .96, .9)), s.picture(vec(k * (e + .04), a, 1.2), vec(k * (e + .04), b, 1.2), vec(k * (e + .04), b, 6.8), vec(k * (e + .04), a, 6.8), "murals", 7)
        m = 5
        for i in range(m):
            s.column(vec(k * 9.6, y0 + 1.4 + (9.0 - 1.4) * i / (m - 1), .15), 5.8, .58, "bell", st.column, second=st.more["capital"])
        s.use("fixed", st.stone), s.bar(vec(k * 9.6, y0, 6.35), vec(k * 9.6, 8.4, 6.35), 1.2, .9, "ashlar_fine", up=Z), s.block(*sorted((k * 9.0, k * 12.2)), y0, 8.4, 6.8, 7.2, "paving", "TBNESW")
    n.pylon(s, st, 0, 7.6, 22.4, 3.4, 12.4, 4.2, 6.4, murals=(7, 7), masts=0, cornice=1.7)
    s.use("fixed", st.stone), s.block(-11.8, 11.8, 11.0, 28.0, -1, .6, "ashlar_fine", cap_strip="paving")
    n.hall(s, st, -10.6, 10.6, 11.2, 17.8, 7.6, 6, 2, .6, .66, screen=False, cornice=1.4)
    top = block(s, st, -9.8, 9.8, 17.4, 29.4, 8.2, .4, wall="ashlar_fine", tint=st.fort_tint, batter=.5, cornice=1.5, base=False, parapet=.6)
    up = block(s, st, -5.4, 5.4, 20.0, 28.6, 2.8, .4 + 8.2, wall="ashlar_fine", tint=st.fort_tint, batter=.25, cornice=1.0, base=False, parapet=.4)
    s.use("fixed", st.fort_tint), s.wall((13.0, 28.0), (9.0, 28.0), -1, 7.8, "ashlar_fine", back=.8), s.wall((-9.0, 28.0), (-13.0, 28.0), -1, 7.8, "ashlar_fine", back=.8)
    with s.here(0, 2.8, .1): t.altar(s, 2.8, 1.9, 1.9, DARK, "lotus")
    if s.detail < 2:
        with s.at(2.6, -7.8, 0, .1, 1.2): t.brazier(s, 1.3)
        with s.at(-2.6, -7.8, 0, .1, 1.2): t.brazier(s, 1.3)
        for y in (0, 12, 24):
            greenery(s, 14.6, y, 1.3, 28, .2), greenery(s, -14.6, y + 4, 1.3, 28, .2)
    palm(s, 14.6, 8, 10.0), palm(s, -14.6, 16, 10.4), palm(s, 14.8, 26, 9.0)
    for k in (-1, 1):
        s.flag(vec(k * 6.6, -30.0, 0), 12.0, (2.2, 5.2), 0, hang=True, emblem=st.emblem, r=.14)
    colours(s, st, 0, 27.0, .4 + up, 6.6, (4.0, 2.4), garrison=(-8.4, 28.0, .4 + 8.2, 6.4))


def shrine_kush(s, st):
    """The kiosk of Naga beside a small chapel: Rome, Egypt and Meroe in one house."""
    floor(s, -11.4, 11.4, -11.9, 11.9, "paving", (.84, .62, .43))
    s.use("fixed", st.fort_tint), s.block(-7.4, 7.4, -4.6, 10.8, -1.5, 1.3, "ashlar", cap_strip="paving", bevel=.08), s.use("fixed", SAND), s.steps(-2.6, 2.6, -7.8, -4.6, 0, 1.3, "S", "stone", .7)
    for x in (-6.2, -3.7, 3.7, 6.2):                 # a ring of columns around the chapel
        s.column(vec(x, -3.4, 1.3), 5.4, .48, "bell", st.column, second=st.more["capital"])
    for y in (-.6, 2.2, 5.0, 7.8):
        for x in (-6.2, 6.2):
            s.column(vec(x, y, 1.3), 5.4, .48, "bell", st.column, second=st.more["capital"])
    s.use("fixed", st.stone)
    for a, b in ((vec(-6.8, -3.4, 7.1), vec(6.8, -3.4, 7.1)), (vec(-6.2, -3.4, 7.1), vec(-6.2, 10.0, 7.1)), (vec(6.2, -3.4, 7.1), vec(6.2, 10.0, 7.1))):
        s.bar(a, b, 1.1, .8, "ashlar_fine", up=Z)
    n.cavetto(s, -6.8, 6.8, -4.0, 10.2, 7.5, 1.3, st.more["lip"], st.more["leaves"])
    s.use("fixed", (.82, .62, .44)), s.quad(vec(-6.8, -4.0, 8.4), vec(6.8, -4.0, 8.4), vec(6.8, 10.2, 8.4), vec(-6.8, 10.2, 8.4), "paving", 3, 3)
    block(s, st, -4.4, 4.4, -.6, 9.8, 7.0, 1.3, wall="ashlar_fine", tint=st.fort_tint, batter=.2, cornice=0, base=False, edges=False, S=[door(st, 0, 2.0, 4.0, .05, steps=0, frame="stone")])
    n.relief(s, -4.0, -1.5, 2.2, 7.2, lambda z: -.56, 7), n.relief(s, 1.5, 4.0, 2.2, 7.2, lambda z: -.56, 7)
    for k in (-1, 1):
        lion(s, k * 4.6, -7.4, 0, 0, 1.0, 1.2)
        with s.here(k * 9.4, -8.2, .1, 0, .62): n.sphinx(s, 1.0, SAND, ram=True)
        palm(s, k * 10.0, -3.0, 8.8), palm(s, k * 9.8, 7.4, 9.8)
        with s.here(k * 2.0, -10.2): t.brazier(s, 1.8)
        s.flag(vec(k * 7.4, -10.6, 0), 9.4, (1.6, 4.0), 0, hang=True, emblem=st.emblem, r=.12)
    if s.detail < 2:
        with s.at(0, -9.4, 0, .1, .9): t.altar(s, 1.4, .9, .9, SAND, "lotus")
        greenery(s, 9.4, 2, 1.1, 24, .3), greenery(s, -9.4, 3, 1.1, 24, .3)
    s.flag(vec(8.6, 10.6, 0), 9.6, (2.8, 2.8), 20, cloth=(.93, .90, .82), part=1, r=.10)


def centre_kush(s, st):
    """The palace of Natakamani: a red house on a terrace with columns, lions and painted walls, the huts of the people at its feet."""
    X0 = 15.8
    floor(s, -X0, X0, -X0, X0, "paving", (.84, .62, .43))
    s.use("fixed", st.fort_tint), s.block(-11.4, 11.4, -4.6, 15.2, -1.5, 2.4, "ashlar", cap_strip="paving", bevel=.1, split=3 if s.detail == 0 else 1)
    s.use("fixed", WHITE.wall_tint)
    for y, (a, b) in ((-4.64, (-11.4, -3.2)), (-4.64, (3.2, 11.4))):
        s.quad(vec(a, y, .4), vec(b, y, .4), vec(b, y, 2.0), vec(a, y, 2.0), "triangles", 2) if s.detail < 2 else None
    s.use("fixed", SAND), s.steps(-3.0, 3.0, -8.8, -4.6, 0, 2.4, "S", "stone", .9)
    top = block(s, st, -10.4, 10.4, .6, 14.4, 6.6, 2.4, batter=.45, cornice=1.2, parapet=.8, base=("ashlar", SAND, 1.0), S=[door(st, 0, 2.6, 4.4, .05, steps=0, frame="stone")] + [small_window(st, q, 2.8, 1.0, 1.5) for q in (-8, -5, 5, 8)], N=[small_window(st, q, 3.6) for q in (-7, -3.5, 0, 3.5, 7)], E=[small_window(st, q, 3.6) for q in (-4, 0, 4)], W=[small_window(st, q, 3.6) for q in (-4, 0, 4)])
    n.signs(s, -9.6, 9.6, 7.4, 8.5, lambda z: .6 + .45 * (z - 2.4) / 6.6, "diamonds", (.94, .84, .64), 1.1)
    up = block(s, WHITE, -7.4, 7.4, 3.4, 13.0, 5.4, 2.4 + 6.6, batter=.35, cornice=1.1, parapet=.8, base=False, S=[small_window(st, q, 1.8, 1.0, 1.6) for q in (-5, -2.5, 0, 2.5, 5)], N=[small_window(st, q, 1.8, 1.0, 1.6) for q in (-4, 0, 4)], E=[small_window(st, q, 1.8) for q in (-2.6, 2.6)], W=[small_window(st, q, 1.8) for q in (-2.6, 2.6)])
    n.signs(s, -6.8, 6.8, 9.0 + 4.0, 9.0 + 5.0, lambda z: 3.4 + .35 * (z - 9.0) / 5.4, "zigzag", (.82, .46, .28), 1.0)
    roof = block(s, st, -3.4, 3.4, 5.4, 11.4, 3.6, up, batter=.2, cornice=.9, parapet=.7, base=False, S=[small_window(st, q, 1.2) for q in (-1.4, 1.4)], N=[small_window(st, 0, 1.2)], E=[small_window(st, 0, 1.2)], W=[small_window(st, 0, 1.2)])
    n.hall(s, st, -8.6, 8.6, -3.2, .8, 5.4, 7, 1, 2.4, .46, screen=False, cornice=1.0, beam=.6)
    for k in (-1, 1):
        lion(s, k * 4.6, -6.6, 0, 0, 1.3, 1.6, DARK)
        with s.here(k * 9.6, -7.6, 0, 0, .78): n.sphinx(s, 1.0, SAND, ram=True)
        with s.here(k * 6.8, -10.4, .1): t.obelisk(s, 11.6, 1.4, (.78, .50, .36))
        q = k * 13.4
        hut(s, WHITE if k > 0 else st, 2.4, 2.7, 3.1, -k * 90, band=BANDS[1 if k > 0 else 3], x=q, y=1.4, over=.8)
        hut(s, st if k > 0 else WHITE, 2.4, 2.7, 3.1, -k * 60, band=BANDS[0 if k > 0 else 2], x=k * 13.2, y=-12.6, over=.8)
        with s.here(k * 13.6, 6.0): jar(s, 1.15, 3.0, band=(.93, .84, .66))
        with s.here(k * 13.8, 9.2): jar(s, 1.0, 2.6, (.80, .56, .38))
        palm(s, k * 14.4, -5.4, 9.8), palm(s, k * 13.6, 13.6, 10.6), palm(s, k * 9.6, -13.6, 8.6)
        s.flag(vec(k * 3.6, -14.6, 0), 10.6, (2.0, 4.8), 0, hang=True, emblem=st.emblem, r=.13)
        with s.here(k * 2.4, -9.6): t.brazier(s, 2.0)
        drape(s, k * 8.9, .62, 8.2, w=1.3, h=3.2, emblem=st.emblem), drape(s, k * 6.2, 3.42, 9.0 + 4.6, w=1.2, h=2.8, emblem=st.emblem)
    if s.detail < 2:
        with s.at(9.6, -12.0, -8, .1, 1.05): t.stall(s, 2.6, 1.8, 2.6, goods=("figs", "grain", "oranges", "fruit"), wood=st.wood)
        with s.at(-9.8, -11.8, 8, .1, 1.05): t.stall(s, 2.6, 1.8, 2.6, (.90, .66, .30), goods=("fish", "grain", "figs", "fruit"), wood=st.wood)
        with s.at(0, -12.6, 0, .1): t.well(s, .9, .9, SAND)
        greenery(s, X0, 4, 1.2, 26, .2), greenery(s, -X0, -3, 1.2, 26, .2), greenery(s, 0, 15.6, 1.2)
    colours(s, st, -2.4, 10.4, roof, 6.4, (4.0, 2.4), garrison=(2.4, 10.4, roof, 6.2))


def wonder_kush(s, st):
    """Jebel Barkal: the holy mountain with its needle like a rearing cobra, the great temple of Amun at its foot, pyramids beside it."""
    X0, Y0 = 23.8, 32.8
    floor(s, -X0, X0, -Y0, Y0, "earth", (.84, .64, .45), ragged=1.0)
    rock = (.76, .50, .35)
    with s.here(0, 17.6):                            # the table mountain
        crag(s, [(25.5, -1.5), (23.0, 2.2), (20.4, 5.6), (18.8, 9.0), (18.2, 13.0), (17.6, 17.5), (17.0, 22.0), (16.2, 26.0), (14.8, 28.6), (12.6, 29.4)], "rock_layer", rock, 40, .10, 11, squash=(1.0, .62), lumps=6)
        for i, (x, y, r) in enumerate(((-15, -10.6, 2.6), (-10.5, -12.6, 1.7), (13.6, -11.6, 2.2), (19.4, -8.2, 2.8), (-20.0, -6.0, 2.2), (8.8, -13.2, 1.3), (21.4, 6, 2.4), (-21.6, 5, 2.6))):
            with s.here(x, y, 0, 40 * i): crag(s, [(r * 1.1, -.6), (r, r * .5), (r * .7, r * 1.0), (r * .3, r * 1.25)], "rock_layer", shade_of(rock, 1.03), 10, .22, 20 + i, lumps=3)
    with s.here(-13.6, 5.4):                         # the needle: a cobra with the white crown
        crag(s, [(3.6, -1), (3.0, 3), (2.5, 8), (2.1, 13), (1.9, 17.5), (2.2, 20.0), (2.5, 21.6), (2.0, 23.4), (1.2, 24.8), (.7, 26.4), (.3, 27.4)], "rock_layer", shade_of(rock, 1.05), 14, .12, 5, lumps=3)
        s.use("fixed", t.GOLD), s.lathe(vec(0, 0, 27.2), [(.5, 0), (.5, .4), (.2, .8), (.02, 1.8)], "bronze", 7)
    # the temple
    y = -13.0
    n.pylon(s, st, 0, y, 27.0, 5.0, 16.4, 5.2, 8.0, murals=(7, 7), masts=2, cornice=2.1)
    for k in (-1, 1):
        s.use("fixed", st.fort_tint)
        e = 10.6
        a, b = ((k * e, 8.0), (k * e, y + 5)) if k < 0 else ((k * e, y + 5), (k * e, 8.0))
        s.wall(a, b, -1, 7.6, "ashlar_fine", back=.9)
        n.cavetto(s, *sorted((k * e, k * (e - .9))), y + 5, 8.0, 7.6, 1.1, st.more["lip"], st.more["leaves"], "E" if k > 0 else "W")
        if s.detail < 2:
            a, b = (0.4, y + 5.4) if k < 0 else (y + 5.4, 0.4)
            s.use("fixed", (1, .96, .9)), s.picture(vec(k * (e + .04), a, 1.2), vec(k * (e + .04), b, 1.2), vec(k * (e + .04), b, 6.6), vec(k * (e + .04), a, 6.6), "murals", 7)
        for i in range(4):
            s.column(vec(k * 7.4, y + 6.4 + 2.2 * i, .15), 5.6, .56, "bell", st.column, second=st.more["capital"])
        s.use("fixed", st.stone), s.bar(vec(k * 7.4, y + 5.2, 6.15), vec(k * 7.4, y + 14.0, 6.15), 1.2, .9, "ashlar_fine", up=Z), s.block(*sorted((k * 6.8, k * 9.8)), y + 5.2, y + 14.0, 6.6, 7.0, "paving", "TBNESW")
    s.use("fixed", st.stone), s.block(-9.8, 9.8, 1.2, 10.0, -1, .6, "ashlar_fine", cap_strip="paving")
    n.hall(s, st, -9.4, 9.4, 1.4, 7.4, 7.6, 6, 2, .6, .62, screen=True, cornice=1.5)
    n.pylon(s, st, 0, 7.0, 13.4, 3.0, 12.6, 3.4, 6.2, murals=(7, 7), masts=0, cornice=1.6, passage=False)            # the gate into the mountain
    for k in (-1, 1):
        for i in range(4):
            with s.here(k * 4.0, -Y0 + 2.4 + 4.2 * i, .1, 0, .84): n.sphinx(s, 1.0, SAND, ram=True)
        with s.here(k * 6.8, y - 3.0, .1): t.obelisk(s, 17.0, 2.0, (.78, .50, .36))
        with s.here(k * 10.4, y - 2.4, .1, 0, 1.35): n.colossus(s, 1.0, DARK)
        s.flag(vec(k * 6.6, -Y0 + 1.6, 0), 12.4, (2.3, 5.4), 0, hang=True, emblem=st.emblem, r=.15)
        palm(s, k * 9.0, -Y0 + 6.0, 10.4), palm(s, k * 21.6, -Y0 + 2.6, 9.8), palm(s, k * 12.6, y - 5.4, 9.0), palm(s, k * 14.6, 0.6 if k > 0 else -5.6, 9.6)
    for x, yy, w, hh, white in ((17.8, -22.4, 7.6, 12.4, True), (18.6, -11.4, 6.6, 10.4, False), (-17.8, -22.4, 7.6, 12.0, False), (-18.8, -11.6, 6.6, 10.6, True)):
        pyramid(s, st, w, hh, x, yy, courses=14, plaster=(.93, .80, .62) if white else None)
    with s.here(0, y + 9.0, .1): t.altar(s, 2.6, 1.8, 1.8, DARK, "lotus")
    if s.detail < 2:
        for k in (-1, 1):
            with s.at(k * 2.8, y - 1.2, 0, .1, 1.2): t.brazier(s, 1.3)
            greenery(s, k * 12.0, -Y0 + 10.0, 1.3, 26, .2), greenery(s, k * 22.6, -4, 1.3, 26, .2)
    colours(s, st, 4.6, 16.0, 29.0, 7.6, (5.0, 3.0), garrison=(-4.6, 14.6, 29.0, 7.0))


# Outside -------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def camp_blemmye(s, st):
    """A camp of desert nomads: domes of mats, a pen for camels, hides and rugs."""
    disc(s, 14.2, "earth", (.84, .64, .44), .1)
    for x, y, a, r, tint in ((-8.2, 4.6, 40, 2.9, (.80, .66, .44)), (-2.2, 9.6, 10, 3.2, (.76, .60, .40)), (5.6, 8.4, -24, 2.9, (.84, .70, .48)), (-10.4, -3.0, 76, 2.6, (.78, .62, .42)), (9.8, 2.6, -64, 2.6, (.76, .60, .40))):
        huts.mats(s, r, r * 1.05, tint, a, x, y, 1.2)
    with s.here(.6, 3.0, .1, 0, 1.0): t.pavilion(s, 5.0, 4.4, 4.0, 2.5, "player", (.88, .74, .48), st.wood)
    thorn_fence(s, [(12.6, -3.2), (12.0, -8.6), (7.8, -12.0), (2.8, -12.6)][::-1], 1.8), thorn_fence(s, [(2.8, -12.6), (3.6, -6.6), (7.6, -3.4), (12.6, -3.2)][::-1], 1.8)
    if s.detail < 2:
        with s.at(-3.2, -2.6, 0, .1): t.campfire(s, .8, kettle=True)
        for x, y, a in ((-5.4, -1.6, 60), (-3.4, -5.0, 10), (-1.0, -2.0, -70)):
            with s.at(x, y, a, .1): t.rug(s, 1.0, 1.6, ((.70, .22, .14), (.24, .38, .42), (.84, .60, .26))[int(abs(x)) % 3])
        with s.here(-9.2, -8.8, .1, 30): hides(s, st)
        with s.at(-5.6, -10.0, 20, .1): t.spear_rack(s, 2.4, 8, 3, (37, 38, 37), oval=True)
        with s.at(5.4, 3.6, 0, .1): t.vases(s, 4, 1.4, .5)
        with s.at(7.8, -8.4, 0, .1): t.trough(s, 1.9, .7, .5, st.wood, "water", "planks")
        with s.at(9.4, -6.0, 20, .1): t.hay(s, 1.3, .8, .6)
        with s.at(12.0, -.6, 0, .1): t.bale(s), t.bale(s, .9, .7, 1.2, (.88, .62, .30))
        with s.at(-12.2, 1.6, 0, .1): t.sacks(s, 4)
        with s.at(1.6, -5.4, 0, .1): t.dummy(s)
        greenery(s, 12.6, 6.6, 1.0, 20, .1), greenery(s, -6.6, 12.0, 1.0, 20, .1)
    palm(s, 10.4, 9.6, 9.0), palm(s, -12.0, 7.6, 8.2)
    colours(s, st, -.4, -12.4, 0, 9.0, (3.0, 1.8), garrison=(-12.6, -6.0, 0, 8.6))


def camp_nuba(s, st):
    """A village of the Noba: rings of huts with high pointed roofs around a tree, a wall of rough stones."""
    disc(s, 17.2, "earth", (.78, .56, .38), .1)
    ring = [(math.sin(a) * 16.4, -math.cos(a) * 16.4) for a in np.linspace(.22, 2 * math.pi - .22, 26 if s.detail == 0 else 16)]
    enclosure(s, st, ring, 2.2, 1.0, "drywall", (.74, .52, .38), None, base=False)
    for k in (-1, 1):
        s.use("fixed", st.wood), s.pole(vec(k * 3.4, -16.2, -.5), vec(k * 3.2, -16.2, 6.4), .32, .26, "bark", 8)
        with s.here(k * 3.2, -16.4, 5.6, 0, 1.0): skull(s)
    s.use("fixed", st.wood), s.pole(vec(-4.0, -16.2, 5.6), vec(4.0, -16.2, 5.6), .22, .22, "bark", 7)
    s.use("player"), s.cloth(vec(-2.8, -16.35, 5.5), X, 5.6, 1.4, 7)
    for i, (x, y, r, a) in enumerate(((-9.6, 7.4, 3.0, 40), (-3.6, 11.2, 3.3, 12), (4.0, 11.0, 3.0, -14), (10.2, 6.6, 3.3, -50), (-11.8, -.6, 2.7, 84), (11.8, -1.6, 2.7, -84))):
        hut(s, (CLAY, st, WHITE)[i % 3], r, 2.9, r * 1.75, a, band=BANDS[i % 4], x=x, y=y, over=.9, power=1.0)
    for x, y in ((-7.0, 11.4), (.4, 13.4), (7.8, 10.6), (-12.6, 3.6)):
        with s.here(x, y): jar(s, 1.0, 2.6, band=(.93, .84, .66))
    with s.here(0, 3.4): t.tree_of(s, 8.6, 3.4, .5, (.46, .34, .25), [(.30, .42, .16), (.36, .48, .18), (.26, .36, .14)])
    if s.detail < 2:
        with s.at(0, -4.4, 0, .1): t.campfire(s, .9, kettle=True)
        for x, y, a in ((-3.6, -3.0, 50), (3.6, -3.2, -50), (0, -7.4, 0)):
            with s.at(x, y, a, .1): t.bench(s, 1.6, st.wood)
        with s.at(-7.4, -9.6, 40, .1): t.spear_rack(s, 2.6, 9, 3, (37, 38, 37), oval=True)
        with s.at(7.6, -9.4, 0, .1): t.butt(s, .85)
        with s.at(9.6, -6.4, 0, .1): t.dummy(s)
        with s.here(-9.6, -5.6, .1, 60): hides(s, st)
        with s.at(5.8, 5.0, 0, .1): t.vases(s, 5, 1.8, .6)
        with s.at(-5.6, 4.0, 0, .1): t.millstone(s)
        with s.at(5.0, -12.6, 0, .1): t.firewood(s, 1.8, 5)
        greenery(s, 14, 7, 1.2), greenery(s, -14, -7, 1.2, 24, .2)
    colours(s, st, -5.6, -14.4, 0, 9.6, (3.2, 1.9), garrison=(5.6, -14.4, 0, 9.4))


def dock_kush(s, st, w=23.4, d=21.6):
    x, y = w / 2, d / 2
    z = 1.6
    s.use("fixed", shade_of(st.fort_tint, .92)), s.block(-x + .3, x - .3, -.6, y - .2, -5, z, "ashlar", cap_strip="paving", bevel=.08)
    s.use("fixed", st.stone), s.block(-x + .1, x - .1, -1.0, -.1, -5, z + .12, "stone", bevel=.06, split=4)
    big.pier(s, -x + 1.0, -x + 4.4, -y + .4, -.8, z), big.pier(s, 3.4, 6.6, -y + 1.2, -.8, z), big.pier(s, 6.6, x - .4, -y + 1.2, -y + 3.8, z)
    with s.here(0, 0, z):
        top = block(s, st, -x + .8, 1.4, 3.6, y - .8, 5.4, batter=.35, cornice=.9, parapet=.8, S=[gate(st, -2.6, 3.0, 3.8, frame="wood", wood=st.wood), door(st, 2.6, 1.8, 3.3, .05, steps=0)], N=[small_window(st, q, 3.2) for q in (-3, 3)], W=[small_window(st, 0, 3)], E=[small_window(st, 0, 3)])
        n.signs(s, -x + 1.4, .8, 4.2, 5.0, lambda q: 3.6 + .35 * q / 5.4, "waves", (.94, .84, .64), .8)
        s.use("fixed", st.wood)
        for px in (2.8, 6.8, 10.8):
            for py in (2.2, 9.4):
                s.pole(vec(px, py, -.3), vec(px, py, 4.0), .24, .2, "bark", s.segments(8, 6, 4))
        s.use("fixed", st.roof_tint), s.gable_roof(2.2, x - .3, 1.8, y - .8, 3.9, 3.4, "y", "thatch", .7, .5, "wicker", (.70, .54, .36), st.wood)
    with s.here(6.8, 5.4, z + .1, 0, 1.4): t.boat(s, 5.4, 1.7, (.56, .38, .24), "player", oars=False, swim=False)
    import ptolemies
    with s.here(-1.6, -6.4, .15, 6, 1.4): ptolemies.papyrus_boat(s)
    with s.here(9.8, -4.0, .15, -4, 1.3): ptolemies.papyrus_boat(s)
    with s.at(.2, .6, 180, z, .85): t.crane(s, 5.4, 2.8, st.wood)
    if s.detail < 2:
        with s.at(-x + 2.6, 1.8, 0, z): t.fish_rack(s, 2.2, 1.6)
        with s.at(-3.8, 1.8, 5, z): t.vases(s, 6, 2.0, .7)
        with s.at(9.4, -y + 2.4, 0, z): t.basket(s, content="fish")
        with s.at(x - 1.4, .8, 90, z): t.net(s, 2.0, 1.4)
        with s.at(-x + 2.6, -5.4, 0, z): t.basket(s, content="fish")
        with s.at(4.8, -3.4, 0, z): t.sacks(s, 3)
        for xx in (-7.0, .8, 9.6):
            with s.at(xx, -.5, 0, z): t.bollard(s)
    with s.here(0, 0, z): palm(s, 1.9, y - .8, 9.4)
    with s.here(0, 0, z): drape(s, -4.8, 3.62, 4.8, w=1.2, h=2.6, emblem=st.emblem)
    s.flag(vec(-x + 1.4, -y + 1.0, z), 7.6, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.12), s.flag(vec(6.2, -y + 1.6, z), 7.6, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.12)
    colours(s, st, -x + 1.8, y - 1.6, z + top, 5.2, (3.0, 1.8), garrison=(.4, y - 1.6, z + top, 5.2))


# Walls: the soldiers stand 11.6 high ---------------------------------------------------------------------------------------------------------------------------------------------

def wall_kush(s, st, long, flags=1):
    h.curtain(s, st, long, 11.6, 2.6, "point", ends=True, plinth=2.2, wide=1.15, gap=.45)
    k = s.segments(16, 9, 6)
    if s.detail < 2:                                 # painted bands
        for y, q in ((-2.6 + .20, 1), (2.6 - .20, -1)):
            a, b = (vec(-long / 2, y - .02 * q, 9.4), vec(long / 2, y - .02 * q, 9.4)) if q > 0 else (vec(long / 2, y - .02 * q, 9.4), vec(-long / 2, y - .02 * q, 9.4))
            s.use("fixed", (.94, .82, .62)), s.quad(a, b, b + vec(0, .03 * q, 1.2), a + vec(0, .03 * q, 1.2), "triangles", max(1, round(long / 9)))
    m = max(1, round(long / 9))
    for i in range(m + 1):                           # half round bastions
        x = -long / 2 + long * i / m
        if i in (0, m) or not flags:
            continue
        s.use("fixed", st.fort_tint), s.lathe(vec(x, -2.0, 0), [(1.75, -2), (1.6, 2.2), (1.45, 2.3), (1.25, 11.6)], "ashlar", k, start=math.pi, sweep=math.pi)
        s.use("fixed", st.stone), s.lathe(vec(x, -2.0, 0), [(1.2, 11.2), (1.55, 11.6), (1.55, 12.0), (.05, 12.02)], "stone", k, start=math.pi, sweep=math.pi)
    for i in range(flags):
        drape(s, -long / 2 + long * (i + .5) / m if m > 1 and flags > 1 else 0 if m % 2 else -long / 4, -2.52, 9.2, w=1.6, h=4.0, emblem=st.emblem)
    if s.detail < 2:
        for i in range(max(1, round(long / 10))):
            greenery(s, s.chance(-long / 2 + 1, long / 2 - 1), -3.8, s.chance(.7, 1.1), 22, .1)


def wall_tower_kush(s, st):
    r, high = 4.0, 16.4
    k = s.segments(24, 14, 8)
    s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r + .6, -3), (r + .45, 2.2), (r + .2, 2.4), (r - .15, high)], "ashlar", k)
    s.use("fixed", st.stone), s.lathe(vec(0, 0, 0), [(r - .2, high - .6), (r + .45, high), (r + .45, high + .5), (.05, high + .52)], "stone", k)
    crown(s, st, r + .38, high + .5, 13, 1.3)
    if s.detail < 2:
        s.use("fixed", (.94, .82, .62)), s.lathe(vec(0, 0, 0), [(r - .04, 13.2), (r - .08, 14.6)], "triangles", k)
        for a in (-30, 30, 150, 210):
            with s.here(0, 0, 0, a): s.use("fixed", (1, 1, 1)), s.picture(vec(-.3, -r - .04, 6.0), vec(.3, -r - .04, 6.0), vec(.3, -r + .02, 7.7), vec(-.3, -r + .02, 7.7), "windows", 12)
        for a in (90, -90):
            with s.here(0, 0, 0, a): s.use("fixed", (1, 1, 1)), s.picture(vec(-.8, -r - .02, 11.6), vec(.8, -r - .02, 11.6), vec(.8, -r + .04, 14.6), vec(-.8, -r + .04, 14.6), "doors", 3)
        greenery(s, 3.2, -r - .4, 1.0)
        shields_on(s, st, [(-1.9, -3.72, 9.6, -26), (1.9, -3.72, 9.6, 26)], .85)
    m = 6
    s.use("fixed", st.wood)
    for i in range(m):
        a = 2 * math.pi * (i + .5) / m
        s.pole(vec(math.cos(a) * 2.6, math.sin(a) * 2.6, high + .5), vec(math.cos(a) * 2.6, math.sin(a) * 2.6, high + 3.7), .15, .13, "bark", 6)
    s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 0, high + .5), 2.6, 3.1, 3.0, "thatch", 1.0, thick=.42, wood=st.wood)
    drape(s, 0, -r - .06, 12.8, w=1.7, h=4.2, emblem=st.emblem)
    colours(s, st, 0, 0, high + 6.2, 4.4, (3.0, 1.8))


def wall_gate_kush(s, st):
    long, x1, x2 = 37.0, 14.2, 4.0
    for k in (-1, 1):
        a, b = sorted((k * long / 2, k * x1))
        with s.here((a + b) / 2, 0): h.curtain(s, st, b - a, 11.6, 2.6, "point", ends=True, plinth=2.2, wide=1.15, gap=.45)
        a, b = sorted((k * x1, k * x2))
        top = block(s, st, a, b, -4.4, 4.4, 11.6, wall="ashlar_fine", tint=st.fort_tint, base=("ashlar", st.base_tint, 2.2), batter=.5, cornice=1.4, parapet=.9)
        teeth(s, st, a + .5, b - .5, -3.9, 3.9, 12.5, "point", st.fort_tint, st.fort, wide=1.1, high=1.2, gap=.4)
        face = lambda z: -4.4 + .5 * z / 11.6
        if s.detail < 2:
            n.relief(s, a + 1.0, b - 1.0, 3.0, 9.0, face, 7, (1, .96, .9))
            f = lambda z: 4.4 - .5 * z / 11.6
            s.use("fixed", (1, .96, .9)), s.picture(vec(b - 1.0, f(3) + .03, 3.0), vec(a + 1.0, f(3) + .03, 3.0), vec(a + 1.0, f(9) + .03, 9.0), vec(b - 1.0, f(9) + .03, 9.0), "murals", 7)
            n.signs(s, a + .8, b - .8, 9.3, 10.3, face, "diamonds", (.94, .82, .62), 1.0)
        lion(s, k * 5.4, -6.4, 0, 0, 1.1, 1.4)
        n.mast(s, k * 11.4, -4.6, 17.0, lean=.4)
        drape(s, k * 12.9, face(8) - .02, 9.6, w=1.4, h=4.6, emblem=st.emblem)
        colours(s, st, k * 9.2, 3.0, 11.6, 7.6, (3.4, 2.0), 20 + 6 * k)
    s.use("fixed", st.fort_tint), s.block(-x2 - .5, x2 + .5, -3.0, 3.0, 8.2, 11.6, "ashlar_fine", "TBNESW", cap_strip="paving")
    for q in (-1, 1):
        s.block(*sorted((q * (x2 + .6), q * (x2 - .5))), -3.0, 3.0, -1, 8.2, "ashlar_fine")
    n.winged_sun(s, 0, -3.03, 8.5, 6.6, 1.8)
    n.cavetto(s, -x2 - .2, x2 + .2, -3.0, 3.0, 10.5, 1.1, st.more["lip"], st.more["leaves"], "SN")
    for y in (-3.3, 3.3):
        a, b = ((-x2, y), (x2, y)) if y < 0 else ((x2, y), (-x2, y))
        s.merlons(a, b, 11.6, "point", 1.1, 1.2, .4, .45, st.fort, st.fort_tint)
    g.leaves_of_gate(s, -x2 + .5, x2 - .5, -.6, .1, 8.15, "planks", st.wood, picture=3)
    if s.detail < 2:
        greenery(s, 16.6, -3.8, 1.0), greenery(s, -16.4, -3.8, 1.0)


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

P = "kushites/"
work(P + "house_a", KUSH, 0)(house_huts)
work(P + "house_b", KUSH, 1)(house_mud)
work(P + "house_c", KUSH, 3)(house_huts)
work(P + "house_d", KUSH.but(wall_tint=(.92, .70, .44)), 2)(house_mud)
look("structures/kushites/house", *[[P + "house_" + k] for k in "abcd"])
for name, actor, maker in (("storehouse", "storehouse", store_kush), ("farmstead", "farmstead", farm_kush), ("corral", "corral", corral_kush), ("forge", "blacksmith", forge_kush), ("market", "market", market_kush), ("barracks", "barracks", barracks_kush), ("range", "range", range_kush), ("stable", "stable", stable_kush),
                           ("elephants", "stable_elephant", elephants_kush), ("arsenal", "workshop", arsenal_kush), ("tower", "defense_tower_stone", tower_kush), ("sentry", "outpost_stone", sentry_kush), ("outpost", "outpost", h.outpost), ("fortress", "fortress", fortress_kush), ("centre", "civic_centre_kush", centre_kush), ("temple", "temple", temple_lion),
                           ("temple_amun", "temple_amun", temple_amun), ("shrine", "shrine", shrine_kush), ("pyramid_large", "pyramid_large", pyramid_large), ("pyramid_small", "pyramid_small", pyramid_small), ("dock", "dock", dock_kush), ("wonder", "wonder", wonder_kush), ("wall_tower", "wall_tower", wall_tower_kush), ("wall_gate", "wall_gate", wall_gate_kush)):
    work(P + name, KUSH)(maker), look("structures/kushites/" + actor, P + name)
for kind, long, flags in (("long", 37, 2), ("medium", 25, 1), ("short", 13, 1)):
    work(P + "wall_" + kind, KUSH, long, flags)(wall_kush), look("structures/kushites/wall_" + kind, P + "wall_" + kind)
work(P + "camp_blemmye", KUSH)(camp_blemmye), look("structures/mercenaries/camp_blemmye", P + "camp_blemmye")
work(P + "camp_nuba", KUSH)(camp_nuba), look("structures/mercenaries/camp_nuba", P + "camp_nuba")
