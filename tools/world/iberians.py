"""The Iberians. Hill towns of dry stone and white plaster with a red foot, flat roofs of clay on round beams, wooden galleries, round houses under thatch in the mountains, beasts of granite."""
import math

import grammar as g
import greek_big as big
import things as t
from celts import feast, furnace, ram, spiral, wheel, wagon
from grammar import Style, band, colours, door, drape, floor, gate, greenery, ledge, mass, window
from hellenes import shields_on
from huts import basket_store, hut
from kit import X, Y, Z, blend, shade_of, vec
from nile import moulding, shade_roof
from works import look, work

STONE, SAND, GRANITE, WHITE, OCHRE, RED = (.72, .65, .54), (.86, .74, .54), (.66, .65, .62), (.95, .91, .82), (.90, .72, .46), (.62, .24, .15)
CLAY, WOOD, PALE, STRAW, EARTH, GOLD = (.80, .62, .43), (.46, .32, .21), (.68, .51, .34), (.74, .62, .42), (.76, .64, .46), (.90, .68, .28)
TREES = ((.34, .45, .22), (.42, .52, .28), (.50, .58, .34))
IBER = Style(wall="plaster", wall_tint=WHITE, base="drywall", base_tint=STONE, base_high=.8, stone=(.84, .77, .64), roof="thatch", roof_tint=STRAW, pitch=1.0, over=.9, wood=WOOD, door=("doors", 0), door_paint=(.52, .34, .22), window=("windows", 3), frame="wood", frame_wood=WOOD, shutters=0, shutter_paint=RED,
             order="wood", column=PALE, frieze="scrolls", frieze_paint=RED, accent=OCHRE, merlon="round", fort="polygonal", fort_tint=(.80, .71, .56), quoins=(), emblem=46, floor=("cobble", (.80, .72, .58)), flat=("clay", CLAY), greens=TREES, more={"second": 31})
SUN = IBER.but(wall_tint=OCHRE)
ROCK = IBER.but(wall="drywall", wall_tint=(.80, .73, .61))


# Parts --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def pane(st, c, z=2.0, w=.8, tall=1.0, **more):
    return window(st, c, z, w, tall, **more)


def panes(st, count, span, z=2.0, w=.8, tall=1.0, c=0.0, **more):
    return [pane(st, c - span / 2 + (span * i / (count - 1) if count > 1 else span / 2), z, w, tall, **more) for i in range(count)]


def cube(s, st, x0, x1, y0, y1, h, z=0.0, S=(), E=(), N=(), W=(), skip="", parapet=.55, foot=True, beams=True, red=1.55, merlon=False, floors=(), frieze=False, wall=None, tint=None, batter=0.0, floor_=None):
    """A house of the Iberians: flat roof on round beams whose heads look out, a red foot. Gives the height of the roof."""
    sides = "".join(k for k in "SENW" if k not in skip)
    if foot and z == 0 and red and wall is None and s.detail < 2:
        gaps = {}
        for (side, (a, b)), holes in zip(g.rim(x0, x1, y0, y1).items(), (S, E, N, W)):
            half = math.dist(a, b) / 2
            gaps[side] = [(half + (o["c"] if side in "SE" else -o["c"]) - o["w"] / 2 - .2, half + (o["c"] if side in "SE" else -o["c"]) + o["w"] / 2 + .2) for o in holes if o["z"] < red]
        for side, (a, b) in g.rim(x0 - .05, x1 + .05, y0 - .05, y1 + .05).items():
            if side not in sides:
                continue
            a_, b_ = vec(*a, 0), vec(*b, 0)
            long = math.dist(a, b)
            d, at_ = (b_ - a_) / long, 0.0
            for q0, q1 in sorted(gaps[side]) + [(long, long)]:
                if q0 - at_ > .1:
                    p, q = a_ + d * at_, a_ + d * q0
                    s.use("fixed", RED), s.quad(p + Z * (z + .3), q + Z * (z + .3), q + Z * (z + red), p + Z * (z + red), "plaster", max(1, round((q0 - at_) / 4)))
                at_ = q1
    top = mass(s, st, x0, x1, y0, y1, h, z, roof="flat", S=S, E=E, N=N, W=W, skip=skip, parapet=parapet, base=None if foot else False, merlon=merlon, frieze=frieze, wall=wall, tint=tint, batter=batter, floor=floor_)
    if beams and s.detail < 2:
        for level in tuple(floors) + (h - .28,):
            for side, (a, b) in g.rim(x0, x1, y0, y1).items():
                if side not in sides or side in "EW" and s.detail and not floors:
                    continue
                a_, b_ = vec(*a, z + level), vec(*b, z + level)
                long = math.dist(a, b)
                d = (b_ - a_) / long
                o = vec(d[1], -d[0], 0)
                m = max(2, round(long / (.95 if s.detail == 0 else 1.9)))
                for i in range(m):
                    p = a_ + d * long * (i + .5) / m
                    s.use("fixed", shade_of(WOOD, s.chance(.8, 1.2))), s.pole(p - o * .1, p + o * s.chance(.34, .48), .13, .12, "bark", 5, (False, True))
    return top


def gallery(s, st, x0, x1, y0, y1, z, h=2.8, n=4, roof=True, rail=True, slab=True):
    """A wooden gallery before a wall (which stands at y1)."""
    s.use("fixed", WOOD)
    for i in range(n):
        x = x0 + .15 + (x1 - x0 - .3) * i / (n - 1)
        s.use("fixed", WOOD), s.pole(vec(x, y0 + .15, 0 if z > 0 else -.3), vec(x, y0 + .15, z + h), .15, .13, "bark", s.segments(7, 5, 4))
        if s.detail == 0:
            s.bar(vec(x - .5, y0 + .15, z + h - .08), vec(x + .5, y0 + .15, z + h - .08), .2, .18)
    if z > 0 and slab:
        s.use("fixed", PALE), s.block(x0, x1, y0, y1, z - .18, z, "planks", "TBNESW")
    if rail and z > 0:
        s.use("fixed", RED)
        s.bar(vec(x0, y0 + .15, z + 1.05), vec(x1, y0 + .15, z + 1.05), .10, .10)
        if s.detail < 2:
            m = round((x1 - x0) / .55)
            for i in range(m + 1):
                x = x0 + (x1 - x0) * i / m
                s.bar(vec(x, y0 + .15, z), vec(x, y0 + .15, z + 1.05), .07, .07, up=Y)
            for x in (x0 + .05, x1 - .05):
                s.bar(vec(x, y0 + .15, z + 1.05), vec(x, y1, z + 1.05), .09, .09)
    s.use("fixed", WOOD), s.bar(vec(x0 - .2, y0 + .15, z + h + .1), vec(x1 + .2, y0 + .15, z + h + .1), .22, .22)
    if roof:
        s.use("fixed", CLAY), s.block(x0 - .25, x1 + .25, y0 - .3, y1, z + h + .2, z + h + .48, "clay", "TBSEW")


def stairs(s, st, x0, x1, y0, y1, z, side="S"):
    s.use("fixed", st.wall_tint), s.steps(x0, x1, y0, y1, 0, z, side, "plaster")


def drum(s, st, r, h, strip=None, tint=None, batter=.5, z=0.0, sides=None, foot=None, cap=True):
    """A round tower, a little narrower at the top."""
    n = sides or s.segments(22, 13, 8)
    s.use("fixed", tint or st.fort_tint)
    if foot:
        s.lathe(vec(0, 0, z), [(r + .35, -2.0), (r + .28, foot), (r + .05, foot + .1)], "polygonal", n)
    s.lathe(vec(0, 0, z), [(r, -1.6 if z == 0 else 0), (r - batter * .55, h * .5), (r - batter, h)], strip or st.fort, n)
    if cap:
        s.use("fixed", CLAY), s.lathe(vec(0, 0, z), [(r - batter, h), (.02, h + .02)], "clay", n)
    return z + h


def crown(s, r, z, count=None, strip="plaster", tint=WHITE, high=1.3, wide=1.0, wall=.7):
    """A breastwork with round battlements in a circle."""
    n = s.segments(22, 13, 8)
    s.use("fixed", tint), s.lathe(vec(0, 0, z), [(r, 0), (r, wall), (r - .42, wall), (r - .42, 0)], strip, n)
    m = count or max(6, round(2 * math.pi * r / (wide * 1.9)))
    for i in range(m):
        with s.here(0, 0, z, 360 * i / m):
            a, b = -r, -r + .42
            top = wall + high
            if s.detail == 0:
                k = 6
                arc = [(wide / 2 * math.cos(math.pi * j / k), top - wide / 2 + wide / 2 * math.sin(math.pi * j / k)) for j in range(k + 1)]
                f = [(wide / 2, wall)] + arc + [(-wide / 2, wall)]
                s.poly([vec(-x, a - .01, zz) for x, zz in f], strip), s.poly([vec(x, b, zz) for x, zz in f], strip)
                for (x0, z0), (x1, z1) in zip(f, f[1:]):
                    s.poly([vec(x0, a, z0), vec(x0, b, z0), vec(x1, b, z1), vec(x1, a, z1)], strip)
            else:
                s.block(-wide / 2, wide / 2, a, b, wall, top - .15, strip, "TNESW")


def beast(s, x, y, turn=0.0, kind="bull", size=.8, high=.5, tint=GRANITE, w=1.0, z=0.0, strip="stone", lying=False):
    """A boar or bull of granite, as herdsmen of the high plains set them up."""
    with s.here(x, y, z, turn):
        s.use("fixed", shade_of(tint, .94)), s.block(-w * .62, w * .62, -w * 1.25, w * 1.25, -.4, high, "stone", "TNESW", bevel=.05)
        with s.here(0, 0, high): t.animal(s, kind, size, tint, strip, lying)


def jars(s, x, y, count=4, wide=1.6, z=.1):
    with s.at(x, y, 0, z): t.vases(s, count, wide, .5, forms=("jar", "pithos", "amphora", "krater"), tints=((.84, .60, .38), (.88, .70, .50), (.76, .48, .30)), painted=.7)


def ground(s, a, b, strip="earth", tint=EARTH):
    floor(s, -a, a, -b, b, strip, tint)


def low_wall(s, *points, h=1.4, thick=.55):
    g.enclosure(s, IBER, list(points), h, thick, "drywall", (.78, .70, .57), coping="stone", base=False)


def oven(s, x, y, turn=0.0):
    with s.at(x, y, turn, .1): t.oven(s, .8)


# Homes and stores -------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def house(s, st, variant=0):
    ground(s, 6.4, 6.4)
    m = -1 if variant in (1, 4) else 1
    if variant in (0, 1):                            # stepped house with a terrace
        cube(s, st, *sorted((-5.4 * m, 1.2 * m)), .2, 5.6, 6.6, S=[pane(st, -.8, 4.4), pane(st, 1.4, 4.4)], N=panes(st, 2, 3, 4.4), E=[pane(st, 0, 4.4)], W=[pane(st, 0, 4.4)], floors=(3.3,), frieze=True)
        low = SUN if variant else st
        cube(s, low, *sorted((-5.4 * m, 5.6 * m)), -3.6, 3.0, 3.4, S=[door(st, -.6 * m, 1.7, 2.7), pane(st, 2.6 * m), pane(st, -3.6 * m)], E=[pane(st, 0)], W=[pane(st, 0)])
        with s.here(3.4 * m, .2, 3.42): shade_roof(s, -1.6, 1.6, -1.6, 2.2, 0, 2.2, (.78, .66, .42), PALE)
        with s.here(-3.0 * m, -1.8, 3.42, 180): t.ladder(s, 4.2, .9) if s.detail < 2 else None
        jars(s, 4.6 * m, -4.6, 4, 1.4), oven(s, -4.6 * m, -4.8, 20 * m)
        if s.detail < 2:
            with s.at(1.4 * m, -2.6, 0, 3.42): t.basket(s, content="apples")
            with s.at(2.4 * m, -5.0, 0, .1): t.bench(s, 1.4, PALE)
            with s.at(-1.6 * m, -2.4, 0, 3.42): t.pot(s, .8)
            greenery(s, 5.8 * m, 5.2, 1.0, 24, .4, greens=TREES)
        big.olive(s, 4.2 * m, 4.8, 4.4, 1.4)
    elif variant == 2:                               # house with a gallery on posts
        cube(s, st, -5.6, 5.6, -.6, 5.6, 6.4, S=[door(st, -2.6, 1.7, 2.7), pane(st, 1.0), pane(st, 3.4), door(st, 1.6, 1.4, 2.4, 3.5, steps=0), pane(st, -2.6, 4.6)], N=panes(st, 3, 7, 4.4), E=panes(st, 2, 3, 4.4), W=panes(st, 2, 3, 4.4), floors=(3.2,), frieze=True)
        gallery(s, st, -1.2, 5.4, -2.8, -.6, 3.5, 2.4, 4)
        stairs(s, st, -4.8 + .2, -1.2, -2.2, -.7, 3.5, "W")
        jars(s, 4.0, -3.8, 5, 1.8), oven(s, -5.0, -4.2, 0)
        if s.detail < 2:
            with s.at(1.0, -4.6, 0, .1): t.garden(s, 1.8, 1.2, 3)
            with s.at(5.4, -5.4, 0, .1): t.firewood(s, 1.0, 4)
            with s.at(2.0, -1.8, 0, 3.55): t.pot(s, .6)
        greenery(s, -5.8, 5.8, 1.0, 24, .4, greens=TREES)
    elif variant == 3:                               # round house and a small square one
        hut(s, ROCK, 3.4, 2.6, 4.0, 12, (0,), (110,), 1.7, 2.5, roof_tint=STRAW, x=-2.2, y=1.6, posts=False, over=.8, lean=.15)
        cube(s, st, 1.6, 5.8, -.6, 5.6, 3.2, S=[door(st, 0, 1.6, 2.5)], E=panes(st, 2, 3), N=[pane(st, 0)])
        low_wall(s, (-5.8, -1.2), (-5.8, -5.8), (-.8, -5.8))
        with s.at(-3.6, -4.2, 0, .1): t.garden(s, 1.7, 1.2, 4)
        jars(s, 5.0, -2.0, 3, 1.1), oven(s, 2.0, -4.6, -20)
        if s.detail < 2:
            with s.at(3.6, 1.6, 0, 3.22): t.hay(s, 1.2, 1.0, .5)
            with s.at(4.6, -5.0, 0, .1): t.basket(s, content="olives")
            with s.at(.0, -3.4, 20, .1): t.millstone(s)
        big.olive(s, 5.4, -4.2, 3.8, 1.2)
    else:                                            # tower house
        cube(s, SUN, -5.6, -1.2, .6, 5.6, 9.0, S=[pane(st, 0, 4.4), pane(st, 0, 7.0)], N=[pane(st, 0, 7.0)], E=[pane(st, 0, 7.0)], W=panes(st, 2, 2.4, 4.4), floors=(3.4, 6.2), merlon=False, frieze=True)
        cube(s, st, -1.2, 5.6, -.8, 5.6, 3.6, skip="W", S=[door(st, -1.0, 1.7, 2.7), pane(st, 1.8)], E=panes(st, 2, 3), N=panes(st, 2, 3))
        cube(s, st, -5.6, -1.2, -3.8, .6, 3.2, S=[pane(st, 0)], E=[door(st, .6, 1.5, 2.5)], W=[pane(st, 0)], skip="N")
        with s.here(2.2, 2.6, 3.62): shade_roof(s, -2.6, 2.6, -1.8, 2.0, 0, 2.2, (.78, .66, .42), PALE)
        with s.here(-3.4, -1.0, 3.22, 180): t.ladder(s, 4.0, .9) if s.detail < 2 else None
        jars(s, 1.8, -2.4, 4, 1.4), oven(s, 5.0, -3.0, -30)
        if s.detail < 2:
            with s.at(1.6, -4.8, 0, .1): t.garden(s, 2.0, 1.2, 3)
            with s.at(5.4, -5.4, 0, .1): t.basket(s, content="apples")
        greenery(s, -5.6, -5.2, 1.0, 24, .4, greens=TREES)
    colours(s, st, 5.9 * m, 5.9, 0, 9.8 if variant != 4 else 11.6, (2.4, 1.5), garrison=(-5.9 * m, 5.9, 0, 9.4))
    drape(s, (1.0 * m if variant < 2 else (-4.4 if variant == 2 else 3.4 if variant == 3 else -3.4)), (-3.7 if variant < 2 else -.7 if variant == 2 else -.7 if variant == 3 else -3.9), 2.9, w=.9, h=1.5, emblem=st.emblem)


def storehouse(s, st):
    """Grain lies high and dry: a store on piers of stone with slits for the wind."""
    ground(s, 7.3, 7.3)
    with s.here(-1.8, 3.0):
        s.use("fixed", (.78, .72, .62))
        for x in (-4.4, -1.5, 1.5, 4.4):
            for y in (-2.6, 2.6):
                s.block(x - .35, x + .35, y - .35, y + .35, -.5, 1.4, "stone", "TNESW", taper=.10)
                if s.detail == 0:
                    s.lathe(vec(x, y, 1.35), [(.72, 0), (.70, .16), (.3, .18)], "stone", 9)
        s.use("fixed", WOOD), s.block(-5.1, 5.1, -3.4, 3.4, 1.5, 1.8, "planks", "TBNESW")
        slits = [dict(c=c, z=.6, w=.28, h=1.7, look=("dark", 0), frame="none", deep=.3, sill=False) for c in (-3.9, -3.0, -2.1, 2.1, 3.0, 3.9)]
        mass(s, ROCK, -4.8, 4.8, -3.0, 3.0, 3.0, 1.8, roof=None, base=False, S=[door(st, 0, 1.6, 2.5, .02, steps=0)] + slits, N=slits, E=[dict(q, c=c) for q, c in zip(slits, (-1.8, -.6, .6, 1.8))], W=[dict(q, c=c) for q, c in zip(slits, (-1.8, -.6, .6, 1.8))])
        s.use("fixed", STRAW), s.hip_roof(-4.8, 4.8, -3.0, 3.0, 4.8, 3.0, "thatch", .9, wood=WOOD, thick=.45)
        s.use("fixed", (.80, .73, .61)), s.steps(-1.0, 1.0, -5.4, -3.4, 0, 1.7, "S", "stone", n=5)
    cube(s, st, 4.2, 7.0, -1.8, 6.6, 3.0, W=[door(st, 1.0, 1.5, 2.4), pane(st, -2.0)], S=[pane(st, 0)], E=panes(st, 2, 4))
    with s.at(-5.4, -4.6, 90, .1): t.logs(s, 9, 3.0, .28)
    with s.at(-1.6, -5.8, 0, .1): t.blocks(s, 9, .62, SAND)
    jars(s, 2.6, -3.4, 6, 2.2)
    if s.detail < 2:
        with s.at(5.4, -5.4, 0, .1): t.boulders(s, 7, .40, 1.0, STONE)
        with s.at(2.4, -6.2, 0, .1): t.ingots(s, 9, (.80, .80, .78))
        with s.at(4.6, -3.2, 0, .1): t.sacks(s, 3)
        with s.at(-6.4, -1.0, 0, .1): t.basket(s, content="grain")
        greenery(s, 6.8, -7.0, .9, 22, .3, greens=TREES)
    drape(s, -4.8, -.1, 4.6, w=1.1, h=2.0, emblem=st.emblem), drape(s, 1.2, -.1, 4.6, w=1.1, h=2.0, emblem=st.emblem)
    colours(s, st, -6.9, 6.8, 0, 10.0, (2.6, 1.6), garrison=(6.9, 6.8, 0, 9.0))


def farmstead(s, st):
    ground(s, 5.9, 6.3)
    hut(s, ROCK, 3.3, 2.6, 3.9, 10, (0,), (), 2.0, 2.5, roof_tint=STRAW, x=-2.0, y=2.4, over=.8, lean=.15)
    cube(s, st, 1.6, 5.6, .4, 5.8, 3.0, S=[door(st, 0, 1.6, 2.4)], E=panes(st, 2, 3), N=[pane(st, 0)])
    with s.here(-2.6, -3.6):                         # threshing floor
        s.use("fixed", (.82, .76, .64)), s.lathe(vec(0, 0, 0), [(2.7, -.3), (2.7, .28), (2.3, .3), (2.3, .16), (.02, .18)], "paving", s.segments(22, 14, 8))
        with s.at(.3, .2, 0, .15): t.hay(s, 1.5, 1.2, .5)
        with s.at(-1.1, -.8, 0, .15): t.straw_bundles(s, 3)
    jars(s, 4.4, -1.0, 4, 1.3), oven(s, 1.4, -1.2, 0)
    with s.at(4.2, -4.2, 0, .1): t.trough(s, 1.4, .5, .5, STONE, "grain")
    if s.detail < 2:
        with s.at(1.6, -4.6, 0, .1): t.basket(s, content="olives")
        with s.at(2.2, -5.4, 0, .1): t.basket(s, content="grain")
        with s.at(3.6, 3.0, 0, 3.02): t.hay(s, 1.3, 1.2, .5)
        with s.at(.8, -3.2, 20, .1): t.millstone(s)
    big.olive(s, 5.0, -5.6, 3.8, 1.2)
    drape(s, 2.2, .3, 2.7, w=.8, h=1.4, emblem=st.emblem)
    colours(s, st, -5.5, 5.8, 0, 9.0, (2.4, 1.5), garrison=(5.7, 6.0, 0, 8.6))


def corral(s, st):
    ground(s, 8.3, 9.3, "earth", (.72, .60, .42))
    cube(s, st, -8.0, 8.0, 5.0, 9.0, 3.0, S=[gate(st, -4.8, 2.6, 2.4, frame="wood", wood=WOOD, look=("dark", 0)), gate(st, 0, 2.6, 2.4, frame="wood", wood=WOOD, look=("dark", 0)), gate(st, 4.8, 2.6, 2.4, frame="wood", wood=WOOD, look=("dark", 0))], N=panes(st, 4, 11))
    gallery(s, st, -7.8, 7.8, 3.2, 5.0, 0, 2.6, 6, rail=False)
    low_wall(s, (-8.0, 5.0), (-8.0, -9.0), (-2.2, -9.0), h=1.7), low_wall(s, (2.2, -9.0), (8.0, -9.0), (8.0, 5.0), h=1.7)
    for q in (-2.2, 2.2):
        s.use("fixed", (.80, .72, .58)), s.block(q - .5, q + .5, -9.5, -8.5, -.4, 2.8, "drywall", taper=.06), beast(s, q, -9.0, 0, "boar", .5, .25, w=.6, z=2.8)
    with s.at(-4.4, -2.0, 90, .1): t.trough(s, 2.4, .8, .65, STONE)
    with s.at(4.6, -2.4, 0, .1): t.haystack(s, 1.1, 2.1)
    if s.detail < 2:
        with s.at(0, 2.0, 0, .1): t.trough(s, 1.7, .6, .5, STONE, "grain")
        with s.at(-6.4, 1.4, 0, .1): t.straw_bundles(s, 4)
        with s.at(4.0, 7.0, 0, 3.02): t.hay(s, 1.6, 1.2, .6)
        with s.at(6.6, -7.0, 0, .1): t.basket(s, content="grain")
    big.olive(s, -6.0, -6.4, 4.4, 1.6)
    drape(s, -2.4, 4.9, 2.8, w=.8, h=1.4, emblem=st.emblem), drape(s, 2.4, 4.9, 2.8, w=.8, h=1.4, emblem=st.emblem)
    colours(s, st, -8.0, 9.2, 0, 9.0, (2.6, 1.6), garrison=(8.0, 9.2, 0, 8.6))


# Crafts and trade ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def forge(s, st):
    """Here the best swords of the age are made: falcatas of folded iron."""
    ground(s, 10.8, 10.8, "earth", (.62, .52, .40))
    cube(s, st, -10.0, 1.0, 3.6, 10.0, 4.2, S=[gate(st, -2.6, 3.4, 3.0, frame="wood", wood=WOOD, look=("dark", 0)), gate(st, 2.4, 3.4, 3.0, frame="wood", wood=WOOD, look=("dark", 0))], N=panes(st, 4, 8), W=panes(st, 2, 3), E=[pane(st, 1.0)], frieze=True)
    gallery(s, st, -9.8, .8, .4, 3.6, 0, 3.4, 5, rail=False)
    cube(s, SUN, 4.0, 10.0, 1.6, 10.0, 6.4, W=[door(st, 1.6, 1.7, 2.7), pane(st, -2.2), pane(st, 0, 4.6)], S=panes(st, 2, 3, 4.6) + [pane(st, 0)], E=panes(st, 3, 5, 4.6), N=panes(st, 2, 3, 4.6), floors=(3.3,), frieze=True)
    s.use("fixed", (.62, .56, .48)), s.block(-8.8, -6.8, 7.6, 9.6, 0, 8.8, "drywall", taper=.14)
    furnace(s, 5.0, -2.6, 3.0, 1.15), furnace(s, 8.0, -2.0, 3.0, 1.15), furnace(s, 7.2, -5.6, 2.6, 1.0)
    with s.at(-7.4, 2.0, 0, .1): t.hearth(s, chimney=0)
    with s.at(-4.0, 1.8, 15, .1): t.anvil(s)
    with s.at(-1.0, 1.6, -15, .1): t.anvil(s)
    with s.here(-6.4, -3.6, .1):                      # swords with bent blades on a stand
        s.use("fixed", WOOD), s.pole(vec(-1.9, 0, -.2), vec(-1.9, 0, 2.3), .10, .09, "bark", 6), s.pole(vec(1.9, 0, -.2), vec(1.9, 0, 2.3), .10, .09, "bark", 6), s.bar(vec(-2.1, 0, 2.2), vec(2.1, 0, 2.2), .14, .14)
        for i in range(7 if s.detail == 0 else 4 if s.detail == 1 else 0):
            x = -1.5 + i * (.5 if s.detail == 0 else 1.0)
            s.use("fixed", (.66, .66, .68)), s.sweep([vec(x, -.10, 2.0), vec(x + .02, -.12, 1.5), vec(x + .12, -.13, 1.1), vec(x + .10, -.13, .72), vec(x - .02, -.12, .45)], [.035, .05, .09, .08, .01], "iron", 5), s.use("fixed", (.40, .26, .16)), s.sweep([vec(x, -.1, 2.0), vec(x, -.1, 2.24), vec(x + .14, -.1, 2.26)], [.05, .05, .04], "wood", 5)
    if s.detail < 2:
        with s.at(-1.6, -3.4, 0, .1): t.armour_stand(s, (.76, .58, .32))
        with s.at(.8, -3.4, 0, .1): t.armour_stand(s, (.50, .50, .53))
        with s.at(-8.0, -7.6, 0, .1): t.firewood(s, 2.4, 5)
        with s.at(-3.6, -8.0, 0, .1): t.ingots(s, 9, (.46, .46, .48))
        with s.at(.6, -7.4, 0, .1): t.grindstone(s)
        with s.at(4.0, -8.6, 0, .1): t.boulders(s, 7, .36, .9, (.54, .38, .28))
        with s.at(9.0, -8.6, 0, .1): t.barrel(s, open_="water")
        jars(s, 9.6, .2, 3, 1.0)
        greenery(s, -10.2, -.6, 1.0, 24, .3, greens=TREES)
    shields_on(s, st, [(-7.2, 3.5, 3.4, 0), (-4.5 + .3, 3.5, 3.4, 0), (-.0, 3.5, 3.4, 0)], .7)
    drape(s, 7.0, 1.5, 3.4, w=1.2, h=2.0, emblem=st.emblem)
    colours(s, st, 10.2, 10.4, 0, 11.6, (2.8, 1.7), garrison=(-10.2, 10.4, 0, 10.0))


def market(s, st):
    """A square with galleries, a round fountain, a trader's counter under every arch."""
    ground(s, 9.8, 11.8, "cobble", (.82, .74, .60))
    cube(s, st, -9.4, 9.4, 7.4, 11.4, 6.6, S=[door(st, 0, 2.0, 2.9)] + [pane(st, x) for x in (-7.4, -4.6, 4.6, 7.4)] + panes(st, 4, 13, 4.6), N=panes(st, 5, 14, 4.6), E=[pane(st, 0, 4.6)], W=[pane(st, 0, 4.6)], floors=(3.3,), frieze=True)
    gallery(s, st, -9.2, 9.2, 5.0, 7.4, 0, 3.0, 7, rail=False)
    for q in (-1, 1):
        x0, x1 = sorted((q * 9.4, q * 6.4))
        side = {"E" if q < 0 else "W": [gate(st, c, 2.4, 2.6, frame="wood", wood=WOOD, look=("dark", 0)) for c in (-3.8, 0, 3.8)]}
        cube(s, SUN if q > 0 else st, x0, x1, -7.4, 5.0, 3.4, S=[pane(st, 0)], skip="N", **side)
        for i, c in enumerate((-5.0, -1.2, 2.6)):
            s.use(*(("player",) if (i + (q > 0)) % 2 == 0 else ("fixed", (.88, .78, .54))))
            with s.here(q * 6.4, c, 2.95, 90 if q < 0 else -90): s.awning(vec(-1.6, 0, 0), X, 3.2, 1.9, .7, stripes=(.93, .88, .76), posts=False)
            s.use("fixed", PALE), s.block(*sorted((q * 5.6, q * 4.9)), c - 1.4, c + 1.4, .1, 1.1, "planks", "TNESW")
            if s.detail < 2:
                for k, what in enumerate((("grain", "olives", "figs"), ("fish", "apples", "fish"), ("fruit", "grain", "olives"))[i]):
                    with s.at(q * 5.25, c - .9 + k * .9, 0, 1.1, .56): t.basket(s, content=what)
    with s.at(0, -.6, 0, .1): t.fountain(s, 1.5, SAND)
    beast(s, 0, -8.4, 0, "bull", 1.0, 1.2, GRANITE, 1.3)
    for q in (-1, 1):
        s.use("fixed", (.84, .77, .64)), s.block(q * 3.6 - .5, q * 3.6 + .5, -10.6, -9.6, -.3, 4.2, "ashlar_fine", taper=.06), s.block(q * 3.6 - .7, q * 3.6 + .7, -10.8, -9.4, 4.2, 4.5, "stone")
        with s.at(q * 3.6, -10.1, 0, 4.5, .9): t.brazier(s, .7)
        drape(s, q * 3.6, -10.72, 3.9, w=.9, h=2.4, emblem=st.emblem)
    jars(s, -5.8, -9.4, 7, 2.6), jars(s, 6.4, -9.6, 6, 2.2)
    if s.detail < 2:
        with s.at(2.8, 3.0, 0, .1): t.bale(s)
        with s.at(-2.6, 3.2, 10, .1): t.bale(s, tint=(.90, .84, .70))
        with s.at(-3.0, -4.6, 0, .1): t.ingots(s, 9, (.82, .82, .80))
        with s.at(3.2, -4.4, 0, .1): t.sacks(s, 4)
        with s.at(-1.6, 5.8, 0, .1): t.pot(s, .9)
        with s.at(1.6, 5.8, 0, .1): t.pot(s, .9)
        with s.here(4.6, 9.4, 6.62): shade_roof(s, -2.6, 2.6, -1.4, 1.4, 0, 2.0, (.78, .66, .42), PALE)
    colours(s, st, -9.2, 11.6, 0, 12.0, (3.0, 1.8), garrison=(9.2, 11.6, 0, 11.6))


# Warriors ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def barracks(s, st):
    ground(s, 9.3, 9.3, "earth", (.74, .63, .46))
    cube(s, st, -9.0, 9.0, 3.6, 9.0, 6.8, S=[door(st, 0, 2.0, 2.9)] + panes(st, 4, 12) + panes(st, 5, 14, 4.8), N=panes(st, 6, 15, 4.8), floors=(3.4,), frieze=True)
    gallery(s, st, -8.6, 8.6, 1.6, 3.6, 3.6, 2.5, 7)
    with s.here(-6.2, -5.6):
        drum(s, st, 3.0, 9.6, foot=1.4), crown(s, 2.7, 9.6)
        for a in (20, 140, 250):
            with s.here(0, 0, 0, a): s.use("fixed", (.10, .09, .08)), s.poly([vec(-.2, -2.86, 5.4), vec(.2, -2.86, 5.4), vec(.2, -2.78, 6.7), vec(-.2, -2.78, 6.7)], "dark")
        drape(s, 0, -3.05, 8.6, w=1.4, h=3.4, emblem=st.emblem)
    low_wall(s, (-9.0, 3.6), (-9.0, -4.0), h=2.4), low_wall(s, (-3.4, -8.8), (-1.8, -8.8), h=2.4), low_wall(s, (2.6, -8.8), (9.0, -8.8), (9.0, 3.6), h=2.4)
    for q in (-1.6, 2.4):
        s.use("fixed", (.84, .77, .64)), s.block(q - .45, q + .45, -9.2, -8.3, -.4, 3.6, "stone", taper=.05)
    s.use("fixed", WOOD), s.bar(vec(-2.4, -8.8, 3.8), vec(3.2, -8.8, 3.8), .5, .4), shields_on(s, st, [(-.5, -9.1, 3.8, 0), (1.3, -9.1, 3.8, 0)], .75)
    with s.at(7.6, -3.0, -90, .1): t.spear_rack(s, 2.6, 8, 3, (46, 31, 16), WOOD)
    beast(s, 6.4, -6.6, 20, "bull", .75, .7, w=.9)
    if s.detail < 2:
        for x, y, turn in ((-2.6, -3.0, 10), (.8, -2.4, -8), (3.8, -3.6, 0)):
            with s.at(x, y, turn, .1): t.dummy(s)
        jars(s, -7.6, 1.0, 3, 1.1)
        with s.at(7.8, 1.0, 0, .1): t.barrel(s, open_="water")
        greenery(s, 8.4, -8.0, .9, 22, .3, greens=TREES)
    shields_on(s, st, [(-2.4, 3.5, 2.4, 0), (2.4, 3.5, 2.4, 0)], .75)
    colours(s, st, 8.8, 9.2, 0, 12.0, (3.0, 1.8), garrison=(-8.8, 9.2, 0, 11.6))


def archery(s, st):
    floor(s, -12.3, 12.3, -10.8, 10.8, "earth", (.76, .66, .48))
    cube(s, st, -11.6, -3.2, 3.8, 10.2, 3.8, S=[door(st, 0, 1.9, 2.8), pane(st, -2.8), pane(st, 2.8)], N=panes(st, 3, 6), E=[pane(st, 0)], W=[pane(st, 0)], frieze=True)
    cube(s, SUN, -11.6, -7.0, 5.4, 10.2, 3.0, 3.8, S=[pane(st, 0, 1.2)], E=[door(st, 0, 1.4, 2.3, .02, steps=0)], W=[pane(st, 0, 1.2)], foot=False)
    with s.here(4.4, 8.4):
        s.use("fixed", (.84, .77, .64)), s.wall((-7.2, 2.0), (-7.2, -1.8), -.5, 3.0, "drywall"), s.wall((7.2, -1.8), (7.2, 2.0), -.5, 3.0, "drywall"), s.wall((7.2, 2.0), (-7.2, 2.0), -.5, 3.4, "plaster"), s.wall((-7.2, 1.9), (7.2, 1.9), -.5, 3.4, "plaster")
        gallery(s, st, -7.2, 7.2, -2.0, 2.0, 0, 3.0, 6, rail=False)
        for x in (-4.8, 0, 4.8):
            with s.at(x, .9, 0, .1): t.spear_rack(s, 2.4, 8, 3 if x else 0, (46, 31, 16), WOOD)
    for i, x in enumerate((-8.4, -2.8, 2.8, 8.4)):
        with s.at(x, -8.2 + (i % 2) * .7, 180, .1): t.butt(s, .8)
    low_wall(s, (-12.0, 3.0), (-12.0, -10.4), (12.0, -10.4), (12.0, 6.0), h=1.8)
    beast(s, 9.4, 2.2, -30, "boar", 1.0, .7, w=.9)
    big.olive(s, -10.0, -4.0, 5.2, 1.9), big.cypress(s, 11.0, -1.4, 7.4) if s.detail < 2 else None
    if s.detail < 2:
        with s.at(-1.6, 3.0, 0, .1): t.dummy(s)
        with s.at(5.8, 3.6, 0, .1): t.boulders(s, 9, .22, .8, STONE)
        jars(s, -5.4, 2.8, 3, 1.1)
    drape(s, -5.8, 3.7, 3.4, w=1.0, h=1.7, emblem=st.emblem), drape(s, -9.0, 3.7, 3.4, w=1.0, h=1.7, emblem=st.emblem)
    colours(s, st, -11.8, 10.6, 0, 11.4, (2.8, 1.7), garrison=(-2.6, 10.6, 0, 10.0))


def stable(s, st):
    ground(s, 12.3, 12.3, "earth", (.74, .62, .44))
    cube(s, st, -11.8, 11.8, 6.0, 11.8, 4.0, S=[gate(st, x, 2.4, 2.8, frame="wood", wood=WOOD, look=("dark", 0)) for x in (-9.4, -5.8, 5.8, 9.4)] + [gate(st, 0, 3.4, 3.2, frame="wood", wood=WOOD), pane(st, -3.2), pane(st, 3.2)], N=panes(st, 7, 19), frieze=True)
    cube(s, SUN, -3.6, 3.6, 7.4, 11.8, 3.0, 4.0, S=panes(st, 3, 4.8, 1.2), N=panes(st, 3, 4.8, 1.2), E=[pane(st, 0, 1.2)], W=[pane(st, 0, 1.2)], foot=False)
    for q in (-1, 1):
        x0, x1 = sorted((q * 11.8, q * 7.6))
        s.use("fixed", (.80, .72, .58)), s.wall((q * 11.8, -8.0 if q > 0 else 6.0), (q * 11.8, 6.0 if q > 0 else -8.0), -.5, 3.4, "drywall"), s.wall((q * 11.4, 6.0 if q > 0 else -8.0), (q * 11.4, -8.0 if q > 0 else 6.0), -.5, 3.4, "drywall")
        for y in (-7.8, -4.4, -1.0, 2.4, 5.8):
            s.use("fixed", WOOD), s.pole(vec(q * 7.8, y, -.3), vec(q * 7.8, y, 3.0), .18, .16, "bark", 6)
        s.bar(vec(q * 7.8, -8.0, 3.1), vec(q * 7.8, 6.0, 3.1), .24, .24)
        s.use("fixed", CLAY), s.block(x0 - (.0 if q > 0 else .1), x1 + (.1 if q > 0 else .0), -8.2, 6.0, 3.2, 3.5, "clay", "TBNESW")
        for y in (-6.2, -2.8, .6, 4.0):
            with s.at(q * 10.6, y, 90, .1): t.trough(s, 1.7, .6, .55, STONE, "grain")
    low_wall(s, (-11.8, -8.0), (-11.8, -11.8), (-2.6, -11.8), h=1.9), low_wall(s, (2.6, -11.8), (11.8, -11.8), (11.8, -8.0), h=1.9)
    for q in (-1, 1):
        s.use("fixed", (.84, .77, .64)), s.block(q * 2.6 - .6, q * 2.6 + .6, -12.3, -11.2, -.4, 3.0, "stone", taper=.05)
        beast(s, q * 2.6, -11.8, 0, "horse", .44, .15, SAND, .6, 3.0)
        drape(s, q * 2.0, 5.9, 3.7, w=.9, h=1.7, emblem=st.emblem)
    with s.at(-2.6, -2.6, 90, .1): t.trough(s, 3.0, .9, .7, STONE)
    with s.at(3.4, -4.4, 0, .1): t.haystack(s, 1.1, 2.1)
    if s.detail < 2:
        with s.at(4.2, .8, 0, .1): t.hay(s, 1.6, 1.1, .8)
        with s.at(-4.0, -8.4, 0, .1): t.straw_bundles(s, 5)
        jars(s, 6.0, -9.8, 3, 1.1)
        with s.at(-7.0, 9.0, 0, 4.02): t.hay(s, 2.2, 1.6, .7)
        with s.at(7.4, 9.4, 0, 4.02): t.hay(s, 1.8, 1.4, .6)
    big.olive(s, -5.4, -5.4, 4.6, 1.6)
    colours(s, st, -11.8, 12.0, 0, 11.4, (3.0, 1.8), garrison=(11.8, 12.0, 0, 11.0))


def workshop(s, st):
    ground(s, 14.8, 14.8, "earth", (.72, .61, .45))
    with s.here(-4.6, 8.4):                          # an open hall under a flat roof
        a, b = 9.4, 5.6
        s.use("fixed", (.84, .77, .64)), s.wall((a, b), (-a, b), -.5, 5.4, "plaster"), s.wall((-a, b - .5), (a, b - .5), -.5, 5.4, "plaster")
        for x in (-a, -a / 3, a / 3, a):
            for y in (-b, 0, b - .4):
                s.use("fixed", (.84, .77, .64)), s.block(x - .45, x + .45, y - .45, y + .45, -.4, 1.0, "stone", taper=.05)
                s.use("fixed", WOOD), s.pole(vec(x, y, .9), vec(x, y, 5.0), .32, .27, "bark", s.segments(8, 6, 4))
                if s.detail == 0:
                    s.bar(vec(x - .9, y, 4.9), vec(x + .9, y, 4.9), .36, .3)
        s.use("fixed", WOOD)
        for y in (-b, 0, b - .4):
            s.bar(vec(-a - .4, y, 5.2), vec(a + .4, y, 5.2), .4, .4)
        s.use("fixed", CLAY), s.block(-a - .5, a + .5, -b - .6, b + .3, 5.5, 5.9, "clay", "TBNESW"), s.use("fixed", WHITE), [s.wall(p, q, 5.9, 6.5, "plaster") for p, q in g.rim(-a - .5, a + .5, -b - .6, b + .3).values()], [s.wall(q, p, 5.9, 6.5, "plaster") for p, q in g.rim(-a - .1, a + .1, -b - .2, b - .1).values()]
        for p, q in g.rim(-a - .5, a + .5, -b - .6, b + .3).values():
            u, v = vec(*p, 6.5), vec(*q, 6.5)
            i_ = vec(-(v - u)[1], (v - u)[0], 0) / math.dist(p, q) * .2
            s.bar(u + i_, v + i_, .42, .06, "plaster", up=Z)
        if s.detail < 2:
            m = 22 if s.detail == 0 else 11
            for i in range(m):
                x = -a + 2 * a * (i + .5) / m
                s.use("fixed", shade_of(WOOD, s.chance(.8, 1.2))), s.pole(vec(x, -b - .3, 5.38), vec(x, -b - 1.0, 5.38), .15, .14, "bark", 5, (False, True))
        with s.here(-2.8, 0, .1, 90): ram(s)
        with s.here(5.6, .6, .1): wagon(s)
    cube(s, SUN, 7.4, 14.2, 2.4, 14.2, 7.0, W=[door(st, 2.0, 1.9, 2.9), pane(st, -1.6), pane(st, -4.4)] + panes(st, 3, 7, 4.9), S=[pane(st, 0)] + panes(st, 2, 3, 4.9), E=panes(st, 4, 9, 4.9), N=panes(st, 2, 3, 4.9), floors=(3.6,), frieze=True)
    low_wall(s, (-14.2, 2.6), (-14.2, -14.2), (-3.4, -14.2), h=2.4), low_wall(s, (3.4, -14.2), (14.2, -14.2), (14.2, 2.4), h=2.4)
    for q in (-1, 1):
        with s.here(q * 4.4, -14.0): drum(s, st, 1.5, 4.6, batter=.2, sides=s.segments(14, 9, 6)), crown(s, 1.4, 4.6, 6, high=.8, wide=.7, wall=.4), drape(s, 0, -1.6, 4.4, w=1.0, h=2.6, emblem=st.emblem)
    with s.at(-9.4, -5.6, 90, .1): t.logs(s, 10, 4.2, .34)
    with s.at(-3.0, -8.0, 80, .1): t.logs(s, 6, 4.0, .30, peeled=True)
    with s.at(4.4, -6.0, 10, .1): t.timber(s, 14, 3.2)
    with s.at(10.4, -8.6, 180, .1, 1.05): t.crane(s, 6.2, 3.4, WOOD, load="blocks")
    if s.detail < 2:
        with s.here(3.0, -10.6, .1, 70): wheel(s, 1.4)
        with s.here(1.0, -11.0, .1, 60): wheel(s, 1.4)
        with s.at(5.4, -1.2, 0, .1): t.firewood(s, 2.0, 5)
        jars(s, -12.2, -11.0, 4, 1.5)
        with s.here(10.8, 8.4, 7.02): shade_roof(s, -2.6, 2.6, -3.4, 3.4, 0, 2.0, (.78, .66, .42), PALE)
    colours(s, st, 14.2, 14.4, 0, 13.4, (3.2, 1.9), garrison=(-14.2, 14.4, 0, 11.6))


def round_tower(s, st):
    """A tower of huge stones on the ridge, whitewashed at the top."""
    g.disc(s, 7.4, "earth", EARTH, .10)
    n = s.segments(24, 14, 8)
    s.use("fixed", (.78, .69, .54)), s.lathe(vec(0, 0, 0), [(5.6, -1.6), (5.4, 1.7), (4.6, 1.9)], "polygonal", n)
    drum(s, st, 4.6, 11.0, batter=.6), 
    s.use("fixed", WHITE), s.lathe(vec(0, 0, 0), [(4.12, 8.4), (4.02, 11.2)], "plaster", n), s.use("fixed", RED), s.lathe(vec(0, 0, 0), [(4.16, 8.3), (4.13, 9.0)], "plaster", n)
    m = 20 if s.detail == 0 else 10 if s.detail == 1 else 0
    for i in range(m):
        with s.here(0, 0, 0, 360 * i / m): s.use("fixed", shade_of(WOOD, s.chance(.8, 1.2))), s.pole(vec(0, -3.6, 10.9), vec(0, -4.75, 10.9), .15, .14, "bark", 5, (False, True))
    s.use("fixed", CLAY), s.lathe(vec(0, 0, 11.05), [(4.6, 0), (4.6, .22), (.02, .24)], "clay", n)
    crown(s, 4.5, 11.25, high=1.2, wide=1.1)
    with s.here(0, -5.3):
        s.use("fixed", (.84, .77, .64))
        for q in (-1, 1):
            s.bar(vec(q * 1.15, -.1, -.4), vec(q * .95, .35, 3.2), .6, .9, "stone", up=Y)
        s.bar(vec(-1.7, .2, 3.5), vec(1.7, .2, 3.5), .8, .7, "stone", up=Z), s.use("fixed", (.50, .34, .22)), s.quad(vec(-.9, .22, 0), vec(.9, .22, 0), vec(.8, .5, 3.2), vec(-.8, .5, 3.2), "planks", 1)
    for a, z in ((50, 5.4), (130, 6.8), (225, 5.4), (310, 6.8), (0, 6.6)):
        with s.here(0, 0, 0, a): s.use("fixed", (.10, .09, .08)), s.poly([vec(-.22, -4.42, z), vec(.22, -4.42, z), vec(.22, -4.34, z + 1.4), vec(-.22, -4.34, z + 1.4)], "dark")
    with s.here(0, .6, 11.3): shade_roof(s, -2.2, 2.2, -1.8, 1.8, 0, 3.4, (.76, .64, .40), PALE, lean=.3)
    for a in (-38, 38):
        with s.here(0, 0, 0, a): drape(s, 0, -4.25, 8.1, w=1.4, h=3.4, emblem=st.emblem)
    shields_on(s, st, [(0, -4.35, 9.7, 0)], 1.0)
    if s.detail < 2:
        jars(s, 5.6, -3.4, 3, 1.0)
        with s.at(-5.6, -3.4, 0, .1): t.boulders(s, 6, .4, 1.0, STONE)
        greenery(s, 5.8, 2.8, 1.0, 24, .3, greens=TREES), greenery(s, -5.6, 3.2, 1.0, 24, .3, greens=TREES)
    colours(s, st, 0, 2.6, 11.3, 9.4, (3.0, 1.8), garrison=(-2.8, -1.6, 11.3, 6.4))


def sentry(s, st):
    ground(s, 4.6, 4.1)
    s.use("fixed", (.78, .69, .54)), s.block(-3.3, 3.3, -2.9, 2.9, -1.0, 3.4, "drywall", "TNESW", taper=.06, cap_strip="gravel")
    with s.here(0, 0, 3.4):
        g.framework(s, -2.7, 2.7, -2.3, 2.3, 0, 5.0, WOOD, .22, .06, True, 1)
        s.use("fixed", PALE), s.block(-3.0, 3.0, -2.6, 2.6, 4.9, 5.1, "planks", "TBNESW"), s.use("fixed", RED)
        for p, q in g.rim(-2.85, 2.85, -2.45, 2.45).values():
            s.bar(vec(*p, 6.2), vec(*q, 6.2), .12, .12), s.bar(vec(*p, 5.65), vec(*q, 5.65), .08, .08)
            if s.detail < 2:
                m = 7
                for i in range(m + 1):
                    c = vec(*p, 5.1) + (vec(*q, 5.1) - vec(*p, 5.1)) * i / m
                    s.bar(c, c + Z * 1.1, .08, .08, up=Y)
        for x in (-2.6, 2.6):
            for y in (-2.2, 2.2):
                s.use("fixed", WOOD), s.pole(vec(x, y, 5.1), vec(x, y, 8.4), .14, .12, "bark", 6)
        s.use("fixed", STRAW), s.hip_roof(-2.6, 2.6, -2.2, 2.2, 8.4, 1.9, "reed", .8, wood=WOOD, thick=.3)
    with s.here(1.4, -3.5, 0, 0, 1.5): t.ladder(s, 5.6, .8)
    drape(s, -1.0, -2.8, 8.3, w=1.4, h=2.8, emblem=st.emblem), shields_on(s, st, [(-1.6, -2.72, 9.1, 0), (.8, -2.72, 9.1, 0)], .65)
    if s.detail < 2:
        jars(s, -3.6, -3.4, 2, .7), greenery(s, 4.0, 2.6, .9, 22, .3, greens=TREES)
    colours(s, st, 0, 0, 13.4, 4.4, (2.6, 1.6), garrison=(-2.4, 2.0, 8.5, 7.2))


def outpost(s, st):
    """One guard on a square block of stone and wood."""
    s.use("fixed", (.78, .69, .54)), s.block(-2.3, 2.3, -2.3, 2.3, -.8, 3.0, "drywall", "TNESW", taper=.08, cap_strip="gravel")
    with s.here(0, 0, 3.0):
        g.framework(s, -1.7, 1.7, -1.7, 1.7, 0, 4.8, WOOD, .20, .05, True, 1)
        s.use("fixed", PALE), s.block(-1.8, 1.8, -1.8, 1.8, 4.78, 5.0, "planks", "TBNESW"), s.use("fixed", RED)
        for p, q in g.rim(-1.7, 1.7, -1.7, 1.7).values():
            s.bar(vec(*p, 6.1), vec(*q, 6.1), .11, .11)
            if s.detail < 2:
                for i in range(6):
                    c = vec(*p, 5.0) + (vec(*q, 5.0) - vec(*p, 5.0)) * i / 5
                    s.bar(c, c + Z * 1.1, .07, .07, up=Y)
        for x in (-1.6, 1.6):
            for y in (-1.6, 1.6):
                s.use("fixed", WOOD), s.pole(vec(x, y, 5.0), vec(x, y, 9.6), .11, .10, "bark", 5)
        s.use("fixed", STRAW), s.hip_roof(-1.6, 1.6, -1.6, 1.6, 9.6, 1.5, "reed", .7, wood=WOOD, thick=.28)
    with s.here(0, -2.7, 0, 0, 1.5): t.ladder(s, 5.3, .5)
    drape(s, 0, -1.95, 7.8, w=1.2, h=2.4, emblem=st.emblem)
    if s.detail < 2:
        jars(s, 2.6, -2.4, 2, .6), greenery(s, -2.6, 2.4, .8, 20, .3, greens=TREES)
    colours(s, st, 1.4, 1.4, 13.6, 3.4, (2.4, 1.5))


# At the water ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def dock(s, st):
    z = 1.6
    s.use("fixed", (.80, .71, .56)), s.block(-7.8, 7.8, .6, 12.8, -5.0, z, "polygonal", cap_strip="cobble", bevel=.1), s.block(-7.8, -4.2, -11.6, .6, -5.0, z, "polygonal", cap_strip="cobble", bevel=.1)
    with s.here(0, 0, z):
        cube(s, st, -7.2, 2.0, 6.0, 12.2, 6.2, S=[door(st, -2.6, 1.8, 2.8), pane(st, .8), pane(st, 3.0)] + panes(st, 3, 6, 4.4), N=panes(st, 3, 6, 4.4), E=[pane(st, 0, 4.4)], W=panes(st, 2, 3, 4.4), floors=(3.2,), frieze=True)
        gallery(s, st, -7.0, 1.8, 3.8, 6.0, 0, 2.9, 5, rail=False)
        for x in (3.2, 7.2):
            for y in (2.6, 7.0, 11.6):
                s.use("fixed", WOOD), s.pole(vec(x, y, -.2), vec(x, y, 3.2), .20, .17, "bark", 7)
        s.use("fixed", CLAY), s.block(2.8, 7.6, 2.2, 12.0, 3.3, 3.62, "clay", "TBNESW")
        with s.here(5.2, 7.2, .1, 0, 1.25): t.boat(s, 5.6, 1.6, (.52, .36, .22), "player", oars=False, swim=False)
    with s.here(-6.0, -9.6, z):                      # beacon at the end of the mole
        drum(s, st, 1.5, 5.6, batter=.25, z=0.0, sides=s.segments(16, 10, 6)), crown(s, 1.4, 5.6, 6, high=.7, wide=.7, wall=.4)
        with s.at(0, 0, 0, 5.7, 1.0): t.brazier(s, .8)
        drape(s, 0, -1.6, 5.2, w=1.0, h=2.8, emblem=st.emblem)
    big.pier(s, 1.4, 4.4, -11.8, .6, z, PALE)
    with s.here(-1.6, -5.4, .15, 0, 1.4): t.boat(s, 5.2, 1.6, (.56, .38, .24), RED)
    with s.here(6.2, -5.6, .15, 6, 1.2): t.boat(s, 4.8, 1.5, (.48, .34, .22))
    if s.detail < 2:
        with s.at(-6.0, -2.0, 0, z): t.fish_rack(s, 1.6, 1.6)
        with s.at(-5.2, -5.4, 0, z): t.net(s, 1.6, 1.1)
        jars(s, -.4, 2.4, 6, 2.2, z)
        with s.at(2.8, -4.0, 0, z): t.crate(s, content="fish")
        with s.at(3.4, -7.4, 0, z): t.basket(s, content="fish")
        with s.at(1.8, -11.2, 0, z): t.bollard(s)
        with s.at(4.0, -11.2, 0, z): t.bollard(s)
        with s.at(-6.4, 2.6, 0, z): t.sacks(s, 3)
        with s.at(5.2, 10.0, 0, z + 3.64): t.net(s, 2.0, 1.4)
    drape(s, 1.0, 5.9, z + 3.0, w=.9, h=1.7, emblem=st.emblem)
    colours(s, st, -7.2, 12.4, z, 10.6, (2.8, 1.7), garrison=(7.2, 12.4, z, 9.0))


# What is holy ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def volute(s, x, y, z, w=1.5, d=1.2, h=1.0, tint=SAND):
    """A capital with rolled leaves."""
    with s.here(x, y, z):
        s.use("fixed", tint), s.block(-w * .32, w * .32, -d * .42, d * .42, 0, h * .8, "stone")
        for k in (-1, 1):
            s.pole(vec(k * w * .36, -d * .48, h * .52), vec(k * w * .36, d * .48, h * .52), h * .36, h * .36, "stone", s.segments(12, 8, 5), (True, True))
            if s.detail < 2:
                spiral(s, vec(k * w * .36, -d * .50, h * .52), h * .30, RED, 2.0, .035)
        s.use("fixed", tint), s.block(-w * .62, w * .62, -d * .55, d * .55, h * .84, h * 1.1, "stone")


def lady(s, x, y, z=0.0, k=1.0, turn=0.0):
    """The stone lady with the great wheels beside her face."""
    with s.here(x, y, z, turn, k):
        n = s.segments(16, 10, 6)
        s.use("fixed", (.88, .78, .60)), s.lathe(vec(0, 0, 0), [(1.45, 0), (1.5, .5), (1.35, 1.3), (.95, 1.85), (.42, 2.1), (.36, 2.35)], "stone", n, shape=lambda i, a: 1 - .32 * abs(math.sin(a)))
        s.ball(vec(0, -.12, 2.85), .56, "stone", 0, n, 1.22)
        s.use("fixed", (.86, .66, .40)), s.lathe(vec(0, .05, 3.0), [(.62, -.1), (.64, .15), (.50, .55), (.20, .95), (.02, 1.0)], "stone", n)
        for q in (-1, 1):
            s.use("fixed", (.88, .72, .46)), s.pole(vec(q * .62, -.02, 2.85), vec(q * .98, -.02, 2.85), .62, .62, "stone", n, (True, True))
            if s.detail < 2:
                s.use("fixed", RED), s.pole(vec(q * .985, -.02, 2.85), vec(q * 1.03, -.02, 2.85), .40, .40, "stone", n, (True, True))
            s.use("fixed", GOLD), s.pole(vec(q * .985, -.02, 2.85), vec(q * 1.06, -.02, 2.85), .16, .16, "bronze", 8, (True, True))
        if s.detail < 2:                             # face and necklaces
            s.use("fixed", (.84, .72, .54)), s.bar(vec(0, -.66, 2.98), vec(0, -.74, 2.72), .11, .12, "stone")
            s.use("fixed", (.30, .20, .15))
            for q in (-1, 1):
                s.bar(vec(q * .13, -.66, 3.0), vec(q * .32, -.60, 3.0), .06, .06, "stone")
            s.use("fixed", (.62, .28, .20)), s.bar(vec(-.13, -.68, 2.55), vec(.13, -.68, 2.55), .06, .06, "stone")
            for i, r in enumerate((.62, .82, 1.02)):
                s.use("fixed", (GOLD, RED, GOLD)[i])
                pts = [vec(math.sin(a) * r, -(.66 + .10 * i) * math.cos(a) * .95 - .16, 2.02 - .26 * i - .26 * math.cos(a)) for a in (-1.2, -.8, -.4, 0, .4, .8, 1.2)]
                s.sweep(pts, [.07] * 7, "bronze", 5)


def temple(s, st):
    """A temple on a terrace: two columns with rolled capitals, lions beside the stairs, the lady in the court."""
    ground(s, 11.8, 11.8, "paving", (.86, .78, .63))
    stone = IBER.but(wall="ashlar_fine", wall_tint=(.88, .78, .60))
    with s.here(0, 4.2):
        s.use("fixed", (.84, .74, .57)), s.block(-8.4, 8.4, -5.6, 7.0, -.8, 1.6, "ashlar", cap_strip="paving", bevel=.08), s.steps(-2.6, 2.6, -9.0, -5.6, 0, 1.6, "S", "stone", cheeks=.8, n=5)
        with s.here(0, 0, 1.6):
            cube(s, stone, -6.8, 6.8, -.8, 6.2, 6.4, S=[door(st, 0, 2.4, 4.2, .02, steps=0, look=("doors", 4))], N=panes(st, 2, 6, 4.0), E=panes(st, 2, 4, 4.0), W=panes(st, 2, 4, 4.0), foot=False, beams=False, parapet=.8)
            for q in (-1, 1):
                s.use("fixed", stone.wall_tint), s.block(q * 5.9 - .9, q * 5.9 + .9, -4.6, -.8, 0, 6.4, "ashlar_fine", "SEWT")
                s.use("fixed", SAND), s.lathe(vec(q * 2.3, -3.9, 0), [(.85, 0), (.85, .25), (.62, .35), (.58, .45)], "stone", s.segments(16, 10, 6)), s.use("fixed", (.90, .82, .66)), s.lathe(vec(q * 2.3, -3.9, .4), [(.58, 0), (.50, 4.7)], "stone", s.segments(16, 10, 6)), s.use("fixed", RED), s.lathe(vec(q * 2.3, -3.9, .4), [(.60, .05), (.585, 1.1)], "plaster", s.segments(16, 10, 6))
                volute(s, q * 2.3, -3.9, 5.1, 2.0, 1.3, 1.1)
            s.use("fixed", stone.wall_tint), s.block(-6.8, 6.8, -4.6, -.6, 6.35, 7.2, "ashlar_fine", "TBSEW", cap_strip="clay")
            moulding(s, -6.8, 6.8, -4.6, 6.2, [(0, 7.0), (.06, 7.1), (.06, 7.35, RED), (.14, 7.5), (.55, 8.0, SAND), (.55, 8.25, SAND), (.0, 8.25, SAND)])
            band(s, -6.8, 6.8, -4.6, 6.2, 6.2, .7, "scrolls", RED, .04, thick=False)
            with s.here(0, .8, 7.2):
                cube(s, stone, -3.6, 3.6, -1.0, 4.4, 2.6, S=panes(st, 3, 4.6, .9), N=panes(st, 3, 4.6, .9), E=[pane(st, 0, .9)], W=[pane(st, 0, .9)], foot=False, beams=False, parapet=.6)
                moulding(s, -3.6, 3.6, -1.0, 4.4, [(0, 2.7), (.30, 3.1, SAND), (.30, 3.3, SAND), (0, 3.3, SAND)])
            for q in (-1, 1):
                drape(s, q * 5.9, -4.75, 5.6, w=1.2, h=3.6, emblem=st.emblem)
    for q in (-1, 1):
        beast(s, q * 4.6, -4.2, 0, "lion", 1.05, 1.1, SAND, 1.1, lying=True)
        s.use("fixed", (.84, .74, .57)), s.block(*sorted((q * 11.4, q * 10.4)), -11.4, 11.4, -.4, 1.3, "ashlar_fine")
        with s.at(q * 3.0, -8.6, 0, .1): t.tripod(s, 1.0)
        big.cypress(s, q * 9.4, -6.6, 7.4), big.cypress(s, q * 9.6, 9.8, 7.8), big.olive(s, q * 8.6, -1.0 + .4, 4.4, 1.5)
        jars(s, q * 7.4, -9.6, 4, 1.4)
        if s.detail < 2:
            greenery(s, q * 9.8, -10.4, 1.0, 24, .5, greens=TREES), greenery(s, q * 9.8, 2.6, 1.0, 24, .5, greens=TREES)
    s.use("fixed", (.82, .72, .55)), s.block(-1.5, 1.5, -10.2, -8.0, -.3, 1.3, "ashlar_fine", bevel=.04), s.block(-1.7, 1.7, -10.4, -7.8, 1.3, 1.55, "stone"), lady(s, 0, -9.0, 1.5, .95)
    colours(s, st, -10.6, 11.2, 0, 12.4, (3.0, 1.8), garrison=(10.6, 11.2, 0, 12.0))


def pozo_moro(s, st):
    """The tomb of a king: a tower of carved blocks, lions carry its corners."""
    ground(s, 3.9, 3.9, "cobble", (.84, .76, .62))
    s.use("fixed", (.82, .74, .60))
    for i in range(3):
        a = 3.5 - i * .45
        s.block(-a, a, -a, a, -.6 if i == 0 else i * .4, (i + 1) * .4, "ashlar", "TNESW", cap_strip="stone", bevel=.03)
    z = 1.2
    for x in (-1, 1):
        for y in (-1, 1):
            with s.here(x * 1.95, y * 2.0, z, 0 if y < 0 else 180): s.use("fixed", SAND), s.block(-.45, .45, -.6, .9, 0, .15, "stone"), t.animal(s, "lion", .55, (.86, .74, .54), "stone", True)
    with s.here(0, 0, z):
        s.use("fixed", (.86, .76, .58)), s.block(-1.75, 1.75, -1.75, 1.75, 0, 3.3, "ashlar_fine", "TNESW")
        for i, (p, q) in enumerate(g.rim(-1.79, 1.79, -1.79, 1.79).values()):
            p, q = vec(*p, 0), vec(*q, 0)
            s.use("fixed", (.80, .66, .48)), s.quad(p + (q - p) * .06 + Z * 1.75, p + (q - p) * .94 + Z * 1.75, p + (q - p) * .94 + Z * 3.0, p + (q - p) * .06 + Z * 3.0, "beasts_walking", 1)
        moulding(s, -1.75, 1.75, -1.75, 1.75, [(0, 3.2), (.08, 3.3, RED), (.08, 3.5, RED), (.45, 3.95, SAND), (.45, 4.2, SAND), (0, 4.2, SAND)])
        s.use("fixed", (.86, .76, .58)), s.block(-1.35, 1.35, -1.35, 1.35, 4.2, 6.6, "ashlar_fine", "TNESW")
        for (p, q) in g.rim(-1.39, 1.39, -1.39, 1.39).values():
            p, q = vec(*p, 0), vec(*q, 0)
            s.use("fixed", RED), s.quad(p + Z * 4.5, q + Z * 4.5, q + Z * 5.0, p + Z * 5.0, "scrolls", 1)
        moulding(s, -1.35, 1.35, -1.35, 1.35, [(0, 6.5), (.35, 6.9, SAND), (.35, 7.1, SAND), (0, 7.1, SAND)])
        s.use("fixed", SAND), s.hexa([vec(-1.3, -1.3, 7.1), vec(1.3, -1.3, 7.1), vec(1.3, 1.3, 7.1), vec(-1.3, 1.3, 7.1)], [vec(-.12, -.12, 8.6), vec(.12, -.12, 8.6), vec(.12, .12, 8.6), vec(-.12, .12, 8.6)], "stone", "TNESW")
        s.use("fixed", GOLD), s.ball(vec(0, 0, 8.8), .26, "bronze", 0, 9)
    for q in (-1, 1):
        with s.at(q * 1.2, -3.4, 0, .1, .8): t.vases(s, 1, .1, .1, forms=("krater",), painted=1)
        with s.at(q * 2.9, -3.3, 0, .1, .8): t.torch(s)
    drape(s, 0, -1.9, z + 1.7, w=.9, h=1.4, emblem=st.emblem, rod=True)
    colours(s, st, -3.4, 3.4, 0, 10.4, (2.4, 1.5), garrison=(3.4, 3.4, 0, 10.0))


# The seats of power --------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def centre(s, st):
    """The upper town: a terrace of huge stones, the tower of the prince, houses with galleries, a square with the bull."""
    ground(s, 15.8, 15.8, "cobble", (.80, .72, .58))
    z = 2.6
    s.use("fixed", (.80, .70, .54)), s.block(-15.0, 15.0, 1.6, 15.2, -1.2, z, "polygonal", cap_strip="paving", taper=.02, bevel=.1)
    s.use("fixed", (.86, .78, .63)), s.steps(-3.4, 3.4, -2.6, 1.6, 0, z, "S", "stone", cheeks=.9, n=7)
    with s.here(0, 0, z):
        cube(s, st, -8.0, 8.0, 7.0, 14.6, 5.0, S=[door(st, 0, 2.4, 3.4, look=("doors", 4)), pane(st, -5.6), pane(st, -3.2), pane(st, 3.2), pane(st, 5.6)], N=panes(st, 5, 12), frieze=True)
        gallery(s, st, -7.8, 7.8, 4.2, 7.0, 0, 3.9, 6, rail=False)
        cube(s, SUN, -4.6, 4.6, 8.2, 14.6, 5.2, 5.0, S=[door(st, 0, 1.7, 2.7, .02, steps=0), pane(st, -2.8, 1.6), pane(st, 2.8, 1.6)], N=panes(st, 3, 6, 2.4), E=panes(st, 2, 3, 2.4), W=panes(st, 2, 3, 2.4), foot=False, frieze=True)
        with s.here(0, 0, 10.2):
            for p, q in g.rim(-4.6, 4.6, 8.2, 14.6).values():
                s.merlons(p, q, .55, "round", 1.1, 1.1, .8, .4, "plaster", OCHRE)
        for q in (-1, 1):
            x0, x1 = sorted((q * 14.6, q * 9.4))
            cube(s, st if q > 0 else SUN, x0, x1, 3.0, 13.8, 6.4, S=[pane(st, 0), pane(st, 0, 4.4)], **{"W" if q > 0 else "E": [door(st, 0, 1.7, 2.7), pane(st, 3.2), pane(st, -3.2)] + panes(st, 3, 7, 4.4), "E" if q > 0 else "W": panes(st, 4, 8, 4.4)}, N=[pane(st, 0, 4.4)], floors=(3.2,))
            with s.here(q * 12.0, 9.0, 6.42): shade_roof(s, -2.0, 2.0, -3.0, 3.0, 0, 2.0, (.78, .66, .42), PALE) if q > 0 else shade_roof(s, -2.0, 2.0, -3.0, 3.0, 0, 2.0, cloth="player", wood=PALE)
            drape(s, q * 1.9, 6.9, 4.6, w=.9, h=2.4, emblem=st.emblem), shields_on(s, st, [(q * 4.4, 6.9, 3.9, 0)], .8)
    for q in (-1, 1):
        with s.here(q * 12.0, -10.8):                 # round towers at the front
            drum(s, st, 3.3, 8.6, foot=1.4), crown(s, 2.9, 8.6)
            s.use("fixed", WHITE), s.lathe(vec(0, 0, 0), [(2.95, 6.8), (2.88, 8.8)], "plaster", s.segments(22, 13, 8)), s.use("fixed", RED), s.lathe(vec(0, 0, 0), [(3.0, 6.7), (2.98, 7.2)], "plaster", s.segments(22, 13, 8))
            drape(s, 0, -3.15, 6.8, w=1.5, h=3.6, emblem=st.emblem)
        low_wall(s, *(((-15.2, 1.6), (-15.2, -9.4)) if q < 0 else ((15.2, -9.4), (15.2, 1.6))), h=2.8, thick=.8), low_wall(s, *(((-9.0, -12.6), (-3.6, -12.6)) if q < 0 else ((3.6, -12.6), (9.0, -12.6))), h=2.8, thick=.8)
        s.use("fixed", SAND), s.block(q * 3.4 - .7, q * 3.4 + .7, -13.4, -11.8, -.4, 3.8, "ashlar_fine", taper=.05), beast(s, q * 3.4, -12.6, 0, "lion", .62, .25, SAND, .75, 3.8, lying=True)
        beast(s, q * 6.4, -.4, 14 * q, "boar", 1.0, .8, w=1.0)
        with s.at(q * 4.8, -9.6, 0, .1): t.brazier(s)
        big.olive(s, q * 11.2, -3.4, 5.0, 1.8), big.cypress(s, q * 8.4, .2, 7.0)
    beast(s, 0, -7.4, 0, "bull", 1.5, 1.6, GRANITE, 1.7)
    with s.at(-7.6, -5.0, 0, .1): t.fountain(s, 1.3, SAND)
    with s.at(7.2, -5.2, 12, .1, .92): t.stall(s, goods=("olives", "grain", "fish", "figs"), wood=WOOD)
    if s.detail < 2:
        jars(s, 9.6, -7.0, 5, 1.8), jars(s, -10.4, -6.4, 4, 1.5)
        with s.at(-8.4, -10.4, 0, .1): t.spear_rack(s, 2.4, 8, 3, (46, 31, 16), WOOD)
        with s.at(7.2, -10.4, 0, .1): t.sacks(s, 4)
        for q in (-1, 1):
            with s.at(q * 2.4, 3.4, 0, z): t.pot(s, 1.0)
            greenery(s, q * 13.6, -6.2, 1.0, 24, .5, greens=TREES)
    colours(s, st, 0, 11.4, z + 10.2, 6.4, (4.0, 2.4), garrison=(8.8, 14.4, z, 13.0))
    for q in (-1, 1):
        colours(s, st, q * 12.0, -10.8, 8.6, 5.0, (2.6, 1.6))


def fortress(s, st):
    """A castle on the hill: a ring of huge stones with round towers, the keep in the middle."""
    ground(s, 14.9, 14.9, "earth", (.74, .64, .48))
    walk = 7.0
    for turn in (90, 180, 270):
        with s.here(0, 0, 0, turn), s.here(0, -12.6): rampart(s, st, 24.0, walk, 1.8, 0, ends=False, plants=False)
    for q in (-1, 1):
        with s.here(q * 7.6, -12.6): rampart(s, st, 9.0, walk, 1.8, 1, plants=False)
    for x, y in ((-12.2, -12.2), (12.2, -12.2), (12.2, 12.2), (-12.2, 12.2)):
        with s.here(x, y):
            drum(s, st, 3.5, 10.6, foot=1.8), crown(s, 3.05, 10.6)
            s.use("fixed", WHITE), s.lathe(vec(0, 0, 0), [(3.12, 8.6), (3.05, 10.8)], "plaster", s.segments(22, 13, 8)), s.use("fixed", RED), s.lathe(vec(0, 0, 0), [(3.17, 8.5), (3.15, 9.0)], "plaster", s.segments(22, 13, 8))
            for a in (-45, 0, 45) if y < 0 else (180,):
                with s.here(0, 0, 0, a): s.use("fixed", (.10, .09, .08)), s.poly([vec(-.2, -3.36, 5.0), vec(.2, -3.36, 5.0), vec(.2, -3.28, 6.3), vec(-.2, -3.28, 6.3)], "dark")
            if y < 0:
                drape(s, 0, -3.35, 8.4, w=1.6, h=3.6, emblem=st.emblem), colours(s, st, 0, 0, 10.6, 5.4, (3.0, 1.8))
    for q in (-1, 1):                                # gate towers
        with s.here(q * 4.6, -13.2):
            mass(s, st, -1.7, 1.7, -2.0, 2.0, 9.4, roof="flat", wall=st.fort, tint=st.fort_tint, base=False, batter=.2, parapet=.6, merlon="round", S=[dict(c=0, z=5.4, w=.45, h=1.3, look=("windows", 12), frame="none", deep=.5, sill=False)])
            shields_on(s, st, [(0, -2.05, 4.0, 0)], .9)
    s.use("fixed", st.fort_tint), s.wall((-3.0, -14.6), (3.0, -14.6), 6.0, 8.4, st.fort), s.wall((3.0, -11.8), (-3.0, -11.8), 6.0, 8.4, st.fort), s.poly([vec(3.0, -14.6, 6.0), vec(-3.0, -14.6, 6.0), vec(-3.0, -11.8, 6.0), vec(3.0, -11.8, 6.0)], "planks"), s.use("fixed", CLAY), s.poly([vec(-3, -14.6, 8.0), vec(3, -14.6, 8.0), vec(3, -11.8, 8.0), vec(-3, -11.8, 8.0)], "clay"), s.merlons((-3.0, -14.6), (3.0, -14.6), 8.4, "round", 1.1, 1.2, .8, .45, st.fort, st.fort_tint)
    s.use("fixed", (.86, .78, .63)), s.bar(vec(-3.2, -14.7, 6.2), vec(3.2, -14.7, 6.2), .6, .8, "stone", up=Z), g.leaves_of_gate(s, -2.9, 2.9, -13.4, .1, 5.9, "planks", (.50, .34, .22))
    cube(s, st, -6.6, 6.6, 1.0, 9.2, 5.6, S=[door(st, 0, 2.2, 3.2), pane(st, -4.6), pane(st, 4.6), pane(st, -2.8, 3.6), pane(st, 2.8, 3.6)], N=panes(st, 4, 9, 3.4), E=panes(st, 2, 4, 3.4), W=panes(st, 2, 4, 3.4), frieze=True)
    cube(s, SUN, -3.8, 3.8, 3.0, 9.2, 7.2, 5.6, S=[pane(st, 0, 1.6), pane(st, -1.8, 4.6), pane(st, 1.8, 4.6)], N=panes(st, 2, 3, 4.6), E=panes(st, 2, 3, 4.6), W=panes(st, 2, 3, 4.6), foot=False, floors=(3.4,), merlon="round", frieze=True)
    for q in (-1, 1):
        x0, x1 = sorted((q * 10.6, q * 7.4))
        cube(s, st, x0, x1, -9.4, -1.6, 3.2, S=[pane(st, 0)], **{"W" if q > 0 else "E": [door(st, 0, 1.6, 2.5), pane(st, -2.6), pane(st, 2.6)]})
        beast(s, q * 3.4, -2.2, 0, "bull" if q < 0 else "boar", .85 if q < 0 else 1.0, .8, w=.9), drape(s, q * 1.8, .9, 5.0, w=.9, h=2.4, emblem=st.emblem)
    feast(s, 0, -6.0)
    if s.detail < 2:
        with s.at(-5.8, -4.0, 90, .1): t.spear_rack(s, 2.2, 7, 3, (46, 31, 16), WOOD)
        jars(s, 6.0, -3.8, 4, 1.4), jars(s, 8.8, 4.0, 4, 1.4)
        with s.at(-8.8, 6.0, 0, .1): t.firewood(s, 1.6, 5)
    big.olive(s, 9.2, 8.6, 4.4, 1.5)
    colours(s, st, 0, 6.2, 12.8, 6.4, (4.0, 2.4), garrison=(-8.8, 9.0, 0, 13.4))


# Walls ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def rampart(s, st, long, walk=9.0, deep=2.8, flags=1, x=0.0, ends=True, plants=True):
    """Huge stones below, whitewashed clay above, round battlements."""
    with s.here(x):
        a, b = -long / 2, long / 2
        mid = walk * .62
        w = deep - .35
        for y0, y1, p, q in ((-deep, -w, a, b), (deep, w, b, a)):
            s.use("fixed", st.fort_tint), s.wall((p, y0), (q, y0), -3.0, mid, "polygonal", batter=.25, step=3.4)
            k = -1 if y0 < 0 else 1
            s.use("fixed", (.86, .78, .63)), s.bar(vec(a, k * (deep - .28), mid + .08), vec(b, k * (deep - .28), mid + .08), .5, .26, "stone", up=Z)
            s.use("fixed", WHITE), s.wall((p, y1), (q, y1), mid, walk + (.9 if k < 0 else .5), "plaster_worn", step=3.4)
            s.use("fixed", RED), s.wall((p, y1 + k * .03), (q, y1 + k * .03), mid + .2, mid + .75, "plaster", step=5)
            i0 = y1 - k * .45
            s.use("fixed", WHITE), s.wall((q, i0), (p, i0), walk, walk + (.9 if k < 0 else .5), "plaster", step=5), s.poly([vec(p, y1, walk + (.9 if k < 0 else .5)), vec(q, y1, walk + (.9 if k < 0 else .5)), vec(q, i0, walk + (.9 if k < 0 else .5)), vec(p, i0, walk + (.9 if k < 0 else .5))], "plaster")
        s.merlons((a, -w), (b, -w), walk + .9, "round", 1.15, 1.25, .85, .45, "plaster", WHITE)
        s.use("fixed", CLAY), s.quad(vec(a, -w + .4, walk), vec(b, -w + .4, walk), vec(b, w - .4, walk), vec(a, w - .4, walk), "clay", max(1, round(long / 4)), 1)
        if s.detail == 0:
            m = max(1, round(long / 1.25))
            for i in range(m):
                px = a + long * (i + .5) / m
                s.use("fixed", shade_of(WOOD, s.chance(.8, 1.2))), s.pole(vec(px, -w + .1, walk - .3), vec(px, -w - .36, walk - .3), .13, .12, "bark", 5, (False, True)), s.pole(vec(px, w - .1, walk - .3), vec(px, w + .36, walk - .3), .13, .12, "bark", 5, (False, True))
        if ends:
            for px, k in ((a, -1), (b, 1)):
                e = [vec(px, deep, -3), vec(px, -deep, -3), vec(px, -deep + .25, mid), vec(px, deep - .25, mid)]
                f = [vec(px, w, mid), vec(px, -w, mid), vec(px, -w, walk), vec(px, w, walk)]
                s.use("fixed", st.fort_tint), s.poly(e if k < 0 else [e[1], e[0], e[3], e[2]], "polygonal"), s.use("fixed", WHITE), s.poly(f if k < 0 else [f[1], f[0], f[3], f[2]], "plaster")
        for i in range(flags):
            px = a + long * (i + .5) / flags
            drape(s, px, -w - .12, walk - .7, w=1.7, h=3.8, emblem=st.emblem)
            if s.detail < 2:
                shields_on(s, st, [(px - 2.6, -w - .06, walk - 1.4, 0), (px + 2.6, -w - .06, walk - 1.4, 0)], .8)
        if s.detail < 2 and plants:
            for i in range(max(1, round(long / 9))):
                greenery(s, s.chance(a + 1, b - 1), -deep - .6, s.chance(.7, 1.1), 22, .3, greens=TREES)


def wall_tower(s, st):
    """A round tower of the city wall."""
    n = s.segments(26, 15, 9)
    r, high = 5.0, 14.0
    s.use("fixed", (.78, .69, .54)), s.lathe(vec(0, 0, 0), [(r + .7, -3), (r + .5, 2.2), (r, 2.4)], "polygonal", n)
    s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r, 2.0), (r - .3, 6.0), (r - .5, 9.4)], "polygonal", n)
    s.use("fixed", (.86, .78, .63)), s.lathe(vec(0, 0, 9.4), [(r - .5, 0), (r - .3, .05), (r - .3, .32), (r - .55, .36)], "stone", n)
    s.use("fixed", WHITE), s.lathe(vec(0, 0, 0), [(r - .55, 9.6), (r - .65, high)], "plaster_worn", n), s.use("fixed", RED), s.lathe(vec(0, 0, 0), [(r - .52, 9.8), (r - .54, 10.5)], "plaster", n)
    m = 22 if s.detail == 0 else 11 if s.detail == 1 else 0
    for i in range(m):
        with s.here(0, 0, 0, 360 * i / m): s.use("fixed", shade_of(WOOD, s.chance(.8, 1.2))), s.pole(vec(0, -r + 1.0, high - .15), vec(0, -r + .1, high - .15), .16, .15, "bark", 5, (False, True))
    s.use("fixed", CLAY), s.lathe(vec(0, 0, high), [(r - .1, 0), (r - .1, .24), (.02, .26)], "clay", n), crown(s, r - .2, high + .2, high=1.25, wide=1.15)
    for a in (-60, 0, 60, 180):
        with s.here(0, 0, 0, a): s.use("fixed", (.10, .09, .08)), s.poly([vec(-.25, -r + .33, 11.2), vec(.25, -r + .33, 11.2), vec(.25, -r + .40, 12.6), vec(-.25, -r + .40, 12.6)], "dark")
    for a in (-32, 32):
        with s.here(0, 0, 0, a): drape(s, 0, -r + .35, 9.2, w=1.6, h=4.0, emblem=st.emblem)
    shields_on(s, st, [(0, -r + .25, 7.6, 0)], 1.1)
    with s.here(0, .4, high + .26): shade_roof(s, -2.0, 2.0, -1.8, 1.8, 0, 3.4, (.76, .64, .40), PALE, lean=.3)
    if s.detail < 2:
        greenery(s, 4.0, -4.4, 1.0, 24, .3, greens=TREES), greenery(s, -4.4, -4.2, 1.0, 24, .3, greens=TREES)
    colours(s, st, 0, 2.6, high + .3, 8.4, (3.0, 1.8))


def wall_gate(s, st):
    """Two round towers and the gate between them."""
    long, walk, high = 37.0, 11.7, 17.0
    for k in (-1, 1):
        with s.here(k * 18.05): rampart(s, st, .9, 9.0, 2.8, 0, plants=False)
        with s.here(k * 14.0):
            n = s.segments(26, 15, 9)
            r = 4.0
            s.use("fixed", (.78, .69, .54)), s.lathe(vec(0, 0, 0), [(r + .5, -3), (r + .35, 2.4), (r, 2.6)], "polygonal", n), s.use("fixed", st.fort_tint), s.lathe(vec(0, 0, 0), [(r, 2.2), (r - .15, 6), (r - .3, 11.4)], "polygonal", n), s.use("fixed", (.86, .78, .63)), s.lathe(vec(0, 0, 11.4), [(r - .3, 0), (r - .1, .05), (r - .1, .32), (r - .35, .36)], "stone", n)
            s.use("fixed", WHITE), s.lathe(vec(0, 0, 0), [(r - .35, 11.6), (r - .4, high)], "plaster_worn", n), s.use("fixed", RED), s.lathe(vec(0, 0, 0), [(r - .32, 11.8), (r - .33, 12.5)], "plaster", n)
            m = 18 if s.detail == 0 else 9 if s.detail == 1 else 0
            for i in range(m):
                with s.here(0, 0, 0, 360 * i / m): s.use("fixed", shade_of(WOOD, s.chance(.8, 1.2))), s.pole(vec(0, -r + .8, high - .15), vec(0, -r - .1, high - .15), .16, .15, "bark", 5, (False, True))
            s.use("fixed", CLAY), s.lathe(vec(0, 0, high - .02), [(r, -.2), (r, .0), (.02, .02)], "clay", n), crown(s, r - .05, high, high=1.2, wide=1.1)
            for a in (-40, 40, 180):
                with s.here(0, 0, 0, a): s.use("fixed", (.10, .09, .08)), s.poly([vec(-.25, -r + .22, 13.4), vec(.25, -r + .22, 13.4), vec(.25, -r + .25, 14.9), vec(-.25, -r + .25, 14.9)], "dark")
            drape(s, 0, -r + .05, 11.0, w=1.9, h=5.4, emblem=st.emblem)
        a, b = sorted((k * 11.0, k * 3.6))
        with s.here((a + b) / 2): rampart(s, st, b - a, walk, 3.1, 0, plants=False)
        beast(s, k * 5.2, -5.0, 0, "bull", .95, 1.2, w=1.1)
        shields_on(s, st, [(k * 7.4, -2.95, 9.2, 0), (k * 5.4, -2.95, 9.2, 0), (k * 9.2, -2.95, 9.2, 0)], .95)
        s.use("fixed", (.86, .78, .63)), s.block(*sorted((k * 4.3, k * 3.3)), -3.5, 3.5, -1.5, 8.4, "stone", "TNESW")
    s.use("fixed", (.88, .80, .65))                  # the lintel and what stands on it
    for y in (-3.1, 3.1):
        s.bar(vec(-4.4, y, 8.7), vec(4.4, y, 8.7), .9, 1.2, "stone", up=Z)
    s.use("fixed", WHITE), s.wall((-3.7, -2.75), (3.7, -2.75), 9.2, walk + .9, "plaster_worn"), s.wall((3.7, 2.75), (-3.7, 2.75), 9.2, walk + .5, "plaster_worn"), s.wall((3.7, -2.3), (-3.7, -2.3), walk, walk + .9, "plaster"), s.wall((-3.7, 2.3), (3.7, 2.3), walk, walk + .5, "plaster")
    s.poly([vec(-3.7, -2.75, walk + .9), vec(3.7, -2.75, walk + .9), vec(3.7, -2.3, walk + .9), vec(-3.7, -2.3, walk + .9)], "plaster"), s.poly([vec(-3.7, 2.3, walk + .5), vec(3.7, 2.3, walk + .5), vec(3.7, 2.75, walk + .5), vec(-3.7, 2.75, walk + .5)], "plaster")
    s.use("fixed", CLAY), s.quad(vec(-3.7, -2.4, walk), vec(3.7, -2.4, walk), vec(3.7, 2.4, walk), vec(-3.7, 2.4, walk), "clay", 2, 1), s.use("fixed", WOOD), s.poly([vec(3.4, -3.0, 9.1), vec(-3.4, -3.0, 9.1), vec(-3.4, 3.0, 9.1), vec(3.4, 3.0, 9.1)], "planks"), s.merlons((-3.7, -2.75), (3.7, -2.75), walk + .9, "round", 1.15, 1.25, .85, .45, "plaster", WHITE)
    band(s, -3.6, 3.6, -2.8, 2.8, 9.7, .9, "scrolls", RED, .03, "SN", thick=False)
    s.use("fixed", (.66, .58, .46)), s.block(-3.4, 3.4, -5.0, 5.0, -.8, .06, "cobble", "TSN"), g.leaves_of_gate(s, -3.25, 3.25, -1.4, .1, 8.0, "planks", (.50, .34, .22))
    colours(s, st, -14.0, .6, high, 7.6, (3.2, 1.9), garrison=(14.0, .6, high, 7.6))


# The wonder ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def cancho_roano(s, st):
    """The palace of Cancho Roano: a square of white and red walls in a moat, towers beside the gate, small rooms around, the altar in the shape of a hide."""
    r = 21.2
    stone = (.80, .71, .56)
    s.use("fixed", (.74, .64, .46)), floor(s, -r, r, -r, r, "earth", (.76, .66, .48))
    m0, m1 = 19.6, 16.4                              # the moat
    for (a, b), (c, d) in zip(g.rim(-m0, m0, -m0, m0).values(), g.rim(-m1, m1, -m1, m1).values()):
        s.use("fixed", (.16, .34, .36)), s.poly([vec(*a, .34), vec(*b, .34), vec(*d, .34), vec(*c, .34)], "water")
        for p, q, k, thick in ((a, b, 1, .7), (c, d, -1, .7)):
            u, v = vec(*p, 0), vec(*q, 0)
            o = vec((v - u)[1], -(v - u)[0], 0) / math.dist(p, q)
            if k > 0 and p[1] == q[1] == -m0:
                parts = ((u, vec(-3.0, -m0, 0)), (vec(3.0, -m0, 0), v))
            else:
                parts = ((u, v),)
            for e, f in parts:
                s.use("fixed", stone), s.bar(e + Z * .35, f + Z * .35, thick, .9, "drywall", up=Z)
    s.use("fixed", (.84, .76, .62)), s.block(-2.8, 2.8, -20.6, -15.2, -.4, .62, "stone", cap_strip="paving", bevel=.05)   # bridge
    for q in (-1, 1):
        s.block(q * 2.8 - .3, q * 2.8 + .3, -20.6, -15.6, .6, 1.4, "stone")
    # the platform and the ring of small rooms
    s.use("fixed", (.84, .75, .59)), s.block(-16.0, 16.0, -16.0, 16.0, -.6, 1.3, "drywall", cap_strip="paving", bevel=.08)
    z = 1.3
    with s.here(0, 0, z):
        rooms = SUN
        for turn in (90, 180, 270):
            with s.here(0, 0, 0, turn):
                mass(s, rooms, -15.4, 15.4, -15.4, -11.8, 3.6, roof="flat", parapet=.45, base=False, S=panes(st, 9, 26, 1.7, .7, .9), N=[door(st, -12.6 + 3.6 * i, 1.4, 2.4, .02, steps=0) for i in range(1, 7)], skip="EW" if turn == 180 else "")
                if s.detail < 2:
                    m = 30 if s.detail == 0 else 15
                    for i in range(m):
                        px = -14.8 + 29.6 * (i + .5) / m
                        s.use("fixed", shade_of(WOOD, s.chance(.8, 1.2))), s.pole(vec(px, -15.3, 3.4), vec(px, -15.85, 3.4), .13, .12, "bark", 5, (False, True))
                    s.use("fixed", RED), s.quad(vec(-15.45, -15.45, .1), vec(15.45, -15.45, .1), vec(15.45, -15.45, 1.4), vec(-15.45, -15.45, 1.4), "plaster", 8)
        for q in (-1, 1):                            # front rooms and the two towers
            a, b = sorted((q * 15.4, q * 7.6))
            mass(s, rooms, a, b, -15.4, -11.8, 3.6, roof="flat", parapet=.45, base=False, S=panes(st, 2, 4, 1.7, .7, .9))
            s.use("fixed", RED), s.quad(vec(a, -15.45, .1), vec(b, -15.45, .1), vec(b, -15.45, 1.4), vec(a, -15.45, 1.4), "plaster", 2)
            with s.here(q * 5.4, -14.2):
                cube(s, st, -2.4, 2.4, -2.4, 2.4, 9.6, S=[pane(st, 0, 4.4), pane(st, 0, 7.2)], E=[pane(st, 0, 7.2)], W=[pane(st, 0, 7.2)], N=[pane(st, 0, 7.2)], floors=(3.6, 6.4), merlon="round", frieze=True)
            drape(s, q * 5.4 - 1.6 * q, -16.75, 6.2, w=1.0, h=4.2, emblem=st.emblem), drape(s, q * 5.4 + 1.6 * q, -16.75, 6.2, w=1.0, h=4.2, emblem=st.emblem)
            shields_on(s, st, [(q * 5.4, -16.75, 3.2, 0)], 1.1)
        s.use("fixed", WHITE), s.wall((-3.0, -15.0), (3.0, -15.0), 4.6, 6.4, "plaster"), s.wall((3.0, -13.4), (-3.0, -13.4), 4.6, 6.4, "plaster"), s.use("fixed", CLAY), s.poly([vec(-3, -15, 6.4), vec(3, -15, 6.4), vec(3, -13.4, 6.4), vec(-3, -13.4, 6.4)], "clay"), s.poly([vec(3, -15, 4.6), vec(-3, -15, 4.6), vec(-3, -13.4, 4.6), vec(3, -13.4, 4.6)], "planks")
        band(s, -3.0, 3.0, -15.0, -13.4, 5.2, .8, "scrolls", RED, .04, "SN", thick=False), g.leaves_of_gate(s, -2.9, 2.9, -14.0, .05, 4.6, "planks", (.52, .35, .22)), s.merlons((-3.0, -15.0), (3.0, -15.0), 6.4, "round", 1.0, 1.0, .8, .4, "plaster", WHITE)
        # the palace itself, stepped
        inner = st
        cube(s, inner, -9.6, 9.6, -5.4, 9.6, 5.4, S=[door(st, 0, 2.6, 3.6, .02, steps=0, look=("doors", 4))] + [pane(st, x) for x in (-7.6, -5.2, 5.2, 7.6)], N=panes(st, 6, 15), E=panes(st, 5, 12), W=panes(st, 5, 12), foot=False, frieze=True, parapet=.6)
        s.use("fixed", RED)
        for p, q in g.rim(-9.65, 9.65, -5.45, 9.65).values():
            s.quad(vec(*p, .05), vec(*q, .05), vec(*q, 1.5), vec(*p, 1.5), "plaster", 5) if p[1] != q[1] or p[1] > 0 else [s.quad(vec(e, -5.45, .05), vec(f, -5.45, .05), vec(f, -5.45, 1.5), vec(e, -5.45, 1.5), "plaster", 2) for e, f in ((-9.65, -1.6), (1.6, 9.65))]
        gallery(s, st, -8.8, 8.8, -8.2, -5.4, 0, 3.9, 6, rail=False)
        with s.here(0, 0, 5.4):
            cube(s, SUN, -6.6, 6.6, -2.4, 8.2, 4.6, S=[door(st, 0, 1.8, 2.8, .02, steps=0)] + [pane(st, x, 1.6) for x in (-4.8, -2.6, 2.6, 4.8)], N=panes(st, 5, 10, 1.8), E=panes(st, 4, 8, 1.8), W=panes(st, 4, 8, 1.8), foot=False, frieze=True)
            with s.here(0, 0, 4.6):
                cube(s, st, -3.6, 3.6, .6, 6.8, 4.4, S=panes(st, 3, 4.6, 1.8), N=panes(st, 3, 4.6, 1.8), E=panes(st, 2, 3, 1.8), W=panes(st, 2, 3, 1.8), foot=False, merlon="round", frieze=True)
            for q in (-1, 1):
                with s.here(q * 8.2, 1.6, .02): shade_roof(s, -1.2, 1.2, -4.0, 4.0, 0, 2.1, cloth="player" if q < 0 else None, wood=PALE)
                with s.at(q * 5.2, -4.2, 0, .02): t.pot(s, 1.1)
                drape(s, q * 1.7, -2.55, 4.0, w=1.0, h=2.6, emblem=st.emblem)
        # the court with the altar
        with s.here(0, -9.9, .05):
            e = [vec(-1.7, -.9, 0), vec(-1.1, -.62, 0), vec(1.1, -.62, 0), vec(1.7, -.9, 0), vec(1.35, 0, 0), vec(1.7, .9, 0), vec(1.1, .62, 0), vec(-1.1, .62, 0), vec(-1.7, .9, 0), vec(-1.35, 0, 0)]
            s.use("fixed", RED), s.poly([p + Z * .8 for p in e], "plaster")
            for p, q in zip(e, e[1:] + e[:1]):
                s.use("fixed", WHITE), s.poly([p, q, q + Z * .8, p + Z * .8], "plaster")
            t.embers(s, .5, .84)
        for q in (-1, 1):
            beast(s, q * 4.2, -10.4, 12 * q, "bull", 1.1, .9, SAND, 1.1)
            with s.at(q * 2.6, -8.8, 0, .02): t.tripod(s, 1.1)
            jars(s, q * 9.8, -9.4, 7, 2.6, .02), big.cypress(s, q * 7.4, -9.6, 6.8)
            shields_on(s, st, [(q * 3.2, -5.6, 3.9, 0), (q * 6.4, -5.6, 3.9, 0)], .85)
            for y in (-3.0, 3.0, 8.6):
                with s.at(q * 10.7, y, 0, .02): t.pot(s, 1.0)
            if s.detail < 2:
                with s.at(q * 13.6, -5.0, 0, 3.64): t.hay(s, 1.4, 1.2, .5) if q > 0 else t.laundry(s, 3.0, 1.9)
                with s.at(q * 13.6, 4.0, 0, 3.64): t.pot(s, .9)
                with s.at(q * 13.4, 9.0, 0, 3.64): t.basket(s, content="figs")
    for q in (-1, 1):                                # outside the moat
        s.use("fixed", SAND), s.block(q * 3.9 - .7, q * 3.9 + .7, -21.4, -20.0, -.4, 3.0, "ashlar_fine", taper=.05), beast(s, q * 3.9, -20.7, 0, "lion", .62, .2, SAND, .72, 3.0, lying=True)
        s.flag(vec(q * 6.2, -20.6, 0), 9.4, (1.9, 4.0), 0, hang=True, emblem=st.emblem, r=.13)
        for x, y in ((20.4, -14.0), (20.4, 14.0), (20.4, 0)):
            big.cypress(s, q * x, y, 7.6) if y else greenery(s, q * x, y, 1.1, 26, .4, greens=TREES)
        if s.detail < 2:
            greenery(s, q * 12.0, -20.4, 1.1, 26, .5, greens=TREES), greenery(s, q * 9.0, 20.4, 1.1, 26, .5, greens=TREES)
    colours(s, st, 0, 3.8, z + 14.4, 7.0, (4.4, 2.6), garrison=(12.0, -13.6, z + 3.6, 11.0))
    for q in (-1, 1):
        colours(s, st, q * 5.4, -14.2, z + 9.6, 5.2, (3.0, 1.8))


# Registration ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

for i, key in enumerate("abcde"):
    work("iberians/house_" + key, IBER, i)(house)
look("structures/iberians/house", *[["iberians/house_" + k] for k in "abcde"])
for name, make, actor, args in (("storehouse", storehouse, "storehouse", ()), ("farmstead", farmstead, "farmstead", ()), ("corral", corral, "corral", ()), ("forge", forge, "blacksmith", ()), ("market", market, "market", ()), ("barracks", barracks, "barracks", ()), ("range", archery, "range", ()), ("stable", stable, "stable", ()), ("arsenal", workshop, "workshop", ()),
                                ("tower", round_tower, "scout_tower", ()), ("sentry", sentry, "wooden_tower", ()), ("outpost", outpost, "outpost", ()), ("dock", dock, "dock", ()), ("temple", temple, "temple", ()), ("tomb", pozo_moro, "sb_1", ()), ("centre", centre, "civic_center", ()), ("fortress", fortress, "fortress", ()), ("wonder", cancho_roano, "wonder", ()),
                                ("wall_long", rampart, "wall_long", (37.0, 9.0, 2.8, 3)), ("wall_medium", rampart, "wall_medium", (25.0, 9.0, 2.8, 2)), ("wall_short", rampart, "wall_short", (13.0, 9.0, 2.8, 1)), ("wall_tower", wall_tower, "wall_tower", ()), ("wall_gate", wall_gate, "wall_gate", ())):
    work("iberians/" + name, IBER, *args)(make)
    look("structures/iberians/" + actor, "iberians/" + name)
