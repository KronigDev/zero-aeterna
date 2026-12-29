"""Carthage: tall white houses with stone pillars in the plaster, roof gardens, blue doors, temples between free-standing pillars, the round war harbour."""
import math

import grammar as g
import greek_big as big
import hellenes as h
import huts
import nile as n
import things as t
from grammar import Style, arcade, band, colours, disc, door, drape, enclosure, floor, gate, greenery, ledge, mass, portico, teeth, window, windows
from hellenes import clutter, shields_on
from kit import X, Y, Z, blend, shade_of, vec
from nile import palm
from works import look, work

BLUE, RED, GOLD, WHITE, SAND = (.20, .42, .58), (.66, .25, .17), (.90, .68, .28), (.95, .91, .83), (.86, .75, .56)
PUN = Style(wall="plaster", wall_tint=WHITE, base="ashlar", base_tint=(.78, .67, .50), base_high=1.2, stone=SAND, roof="tiles", roof_tint=(.80, .45, .30), pitch=.36, wood=(.46, .31, .19), door=("doors", 3), door_paint=(.40, .56, .68), window=("windows", 3), frame="wood", frame_wood=(.36, .25, .17), shutters=.35,
            shutter_paint=BLUE, order="ionic", column=(.93, .87, .76), column_paint=None, frieze="palmettes", frieze_paint=BLUE, accent=RED, merlon="round", fort="ashlar", fort_tint=(.90, .82, .66), quoins=SAND, emblem=24, floor=("paving", (.86, .77, .62)), flat=("clay", (.80, .60, .46)),
            more={"floor": "stone", "second": 25, "gate": 3, "capital": (.94, .84, .62)})
OCHRE = PUN.but(wall_tint=(.90, .76, .54), shutter_paint=(.30, .48, .42), door_paint=(.62, .40, .28))
ROSE = PUN.but(wall_tint=(.90, .74, .62), shutter_paint=(.26, .44, .56))
MARBLE = (.92, .88, .80)


def pillars(s, a, b, z0, z1, holes=(), tint=SAND, gap=3.0):
    """Opus africanum: pillars of upright and lying stones show in the plastered wall from a to b."""
    if s.detail == 2:
        return
    a, b = vec(*a, 0), vec(*b, 0)
    long = float(((b - a) ** 2).sum()) ** .5
    d = (b - a) / long
    out = vec(d[1], -d[0], 0)
    k = max(1, round(long / gap))
    for i in range(1, k):
        c = long * i / k
        if any(abs(c - (long / 2 + o)) < w / 2 + .62 for o, w in holes):
            continue
        z, j = z0, i % 2
        if s.detail:
            s.use("fixed", shade_of(tint, .97)), s.bar(a + d * c + Z * z0 + out * .02, a + d * c + Z * z1 + out * .02, .5, .10, "stone", up=out)
            continue
        while z < z1 - .2:
            tall = min((1.15, .42)[j % 2] * s.chance(.9, 1.12), z1 - z)
            w = (.46, 1.0)[j % 2] * s.chance(.92, 1.08)
            s.use("fixed", shade_of(tint, s.chance(.86, 1.06)))
            p = a + d * c + Z * (z + tall / 2) + out * .02
            s.bar(p - d * w / 2, p + d * w / 2, .12, tall - .03, "stone", up=Z)
            z, j = z + tall, j + 1


def body(s, st, x0, x1, y0, y1, high, z=0.0, floors=(), parapet=.9, crown=None, stones=True, skip="", foot=None, lip=True, **sides):
    """A white cube with a flat roof, ledges between the storeys and stone pillars in its walls. Gives the height of the roof."""
    top = mass(s, st, x0, x1, y0, y1, high, z, roof="flat", parapet=parapet, coping=st.stone, merlon=crown or False, floors=floors, skip=skip, base=foot, **sides)
    if lip:
        ledge(s, x0, x1, y0, y1, z + high - .28, .28, .20, st.stone, sides="".join(k for k in "SENW" if k not in skip))
    if stones:
        for side, (a, b) in g.rim(x0, x1, y0, y1).items():
            if side not in skip:
                pillars(s, a, b, z + (st.base_high if z == 0 else .05), z + high - .3, [((o["c"] if side in "SE" else -o["c"]), o["w"]) for o in sides.get(side, ())], st.stone)
    return top


def pane(st, c, z=2.0, w=.95, tall=1.3, **more):
    return window(st, c, z, w, tall, **more)


def panes(st, count, span, z=2.0, w=.95, tall=1.3, c=0.0, **more):
    return windows(st, count, span, z, w, tall, c, **more)


def dark(st, c, w=2.4, tall=3.0, cloth=None, z=.1):
    """An open shop with an awning."""
    o = dict(door(st, c, w, tall, z), look=("dark", 0), steps=0)
    return {**o, "awning": (w + .8, 2.1, .8, ("player",) if cloth is None else ("fixed", cloth))}


def terrace(s, st, x, y, z, w=4.0, d=3.0, kind="cloth", things=True):
    """Life on the roof: cloth, vine or reed over cushions and pots."""
    with s.here(x, y, z):
        if kind == "vine":
            with s.at(0, 0): t.pergola(s, w / 1.6, d / 1.6, 1.7, st.wood, True, .16)
        else:
            n.shade_roof(s, -w / 2, w / 2, -d / 2, d / 2, 0, 2.6, cloth="player" if kind == "cloth" else (.30, .50, .60) if kind == "blue" else None)
        if things and s.detail < 2:
            s.use("fixed", RED), s.block(-w * .3, w * .3, -d * .22, d * .28, .02, .10, "carpet")
            with s.at(-w * .28, d * .1, 0, .1, .7): t.vases(s, 3, .9, .3)
            with s.at(w * .28, .2, 0, .1, .7): t.basket(s, content="figs")


def cistern(s, st, x, y, r=1.3):
    """The mouth of a cistern under a little white dome."""
    with s.here(x, y):
        k = s.segments(16, 10, 6)
        s.use("fixed", st.wall_tint), s.lathe(vec(0, 0, 0), [(r * 1.1, -.5), (r * 1.1, 1.1), (r * 1.18, 1.15), (r * 1.18, 1.32), (r, 1.34), (r * .94, 1.7), (r * .72, 2.1), (r * .38, 2.36), (.12, 2.44), (.10, 2.7), (.02, 2.8)], "plaster", k)
        s.use("fixed", (.10, .08, .07)), s.block(-.4, .4, -r * 1.13, -r * .9, .3, 1.1, "dark")
        s.use("fixed", BLUE), s.lathe(vec(0, 0, 0), [(r * 1.115, .96), (r * 1.115, 1.12)], "plaster", k)


def palmette(s, z, size=1.0, tint=GOLD):
    """The sign of Tanit: a triangle, a bar with raised ends, a disc; stands upright in the plane y = 0."""
    s.use("fixed", tint)
    a = size
    s.poly([vec(-.5 * a, -.06, z), vec(.5 * a, -.06, z), vec(0, -.06, z + 1.0 * a)], "bronze"), s.poly([vec(.5 * a, .06, z), vec(-.5 * a, .06, z), vec(0, .06, z + 1.0 * a)], "bronze")
    s.bar(vec(-.5 * a, 0, z), vec(.5 * a, 0, z), .16, .10, "bronze", up=Z)
    s.bar(vec(-.52 * a, 0, z + a), vec(.52 * a, 0, z + a), .14, .10 * a, "bronze", up=Z)
    for k in (-1, 1):
        s.bar(vec(k * .5 * a, 0, z + a), vec(k * .5 * a, 0, z + 1.3 * a), .12, .10 * a, "bronze")
        s.bar(vec(k * .5 * a, 0, z), vec(0, 0, z + a), .12, .09 * a, "bronze", up=Y)
    s.lathe(vec(0, -.09, z + 1.32 * a), [(.02, 0), (.27 * a, 0), (.27 * a, .18), (.02, .18)], "bronze", s.segments(14, 9, 6), up=Y)


def holy_pillar(s, x, y, high, r=.5, tint=(.80, .58, .26), strip="bronze", z=0.0, fire=False):
    """One of the two pillars in front of a temple, with a capital of palm leaves."""
    with s.here(x, y, z):
        k = s.segments(16, 10, 6)
        s.use("fixed", SAND), s.block(-r * 1.7, r * 1.7, -r * 1.7, r * 1.7, -.6, .7, "stone", bevel=.06)
        s.use("fixed", tint), s.lathe(vec(0, 0, .7), [(r * 1.35, 0), (r * 1.4, .18), (r * 1.1, .36), (r, .5), (r * .86, high * .92), (r * 1.0, high * .925), (r * 1.0, high * .94), (r * .84, high * .945)], strip, k)
        top = .7 + high * .945
        if s.detail < 2:
            for i in range(9 if s.detail == 0 else 6):
                a = 2 * math.pi * i / (9 if s.detail == 0 else 6)
                o = vec(math.cos(a), math.sin(a), 0)
                s.sweep([vec(0, 0, top) + o * r * .7, vec(0, 0, top + r * 1.1) + o * r * 1.0, vec(0, 0, top + r * 1.8) + o * r * 1.55, vec(0, 0, top + r * 1.65) + o * r * 1.95], [r * .22, r * .26, r * .20, r * .05], strip, 5, up=o)
        s.lathe(vec(0, 0, top), [(r * .8, 0), (r * 1.1, r * 1.6), (r * 1.3, r * 1.9), (r * 1.3, r * 2.3), (.05, r * 2.35)], strip, k)
        if fire:
            with s.here(0, 0, top + r * 2.3): t.embers(s, r * 1.1)
        else:
            s.ball(vec(0, 0, top + r * 3.0), r * .8, strip, sides=k)


# Houses ----------------------------------------------------------------------------------------------------------------------------------------------------------

def house_court(s, st, variant=0):
    """Two storeys around a small court with a cistern; stairs lead to the roof."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.2, 7.2, -7.2, 7.2, *st.floor)
    a, b = xs(-7.0, 1.2)
    top = body(s, st, a, b, .2, 7.0, 8.2, floors=(4.2,), S=[door(st, 1.4 * m, 1.8, 3.3), pane(st, -2.0 * m, 1.9)] + panes(st, 3, 5.0, 5.6), N=panes(st, 3, 5.0, 5.6) + [pane(st, 0, 2.0)], **{("W" if m > 0 else "E"): panes(st, 2, 3.4, 5.6), ("E" if m > 0 else "W"): [pane(st, -.6 * m, 5.6), pane(st, 1.4 * m, 5.6)]})
    a, b = xs(1.2, 7.0)
    low = body(s, st, a, b, 1.8, 7.0, 4.2, skip="W" if m > 0 else "E", S=[door(st, .8 * m, 1.7, 3.2), pane(st, -1.4 * m, 1.8)], N=[pane(st, 0, 2.0)], **{("E" if m > 0 else "W"): [pane(st, 0, 2.0)]})
    a, b = xs(-7.0, -3.4)
    wing = body(s, st, a, b, -7.0, .2, 4.2, skip="N", S=[pane(st, 0, 2.0)], **{("E" if m > 0 else "W"): [door(st, .8, 1.7, 3.2), pane(st, -1.6, 1.8)], ("W" if m > 0 else "E"): panes(st, 2, 3.4, 2.0)})
    n.outer_stair(s, *xs(2.0, 7.0), .4, 1.8, 4.2, "E" if m > 0 else "W", st.wall_tint, st.wall)
    enclosure(s, st, [(-3.4, -6.7), (-1.3, -6.7)] if m > 0 else [(1.3, -6.7), (3.4, -6.7)], 2.8, coping="stone"), enclosure(s, st, [(1.3, -6.7), (6.8, -6.7), (6.8, .4)] if m > 0 else [(-6.8, .4), (-6.8, -6.7), (-1.3, -6.7)], 2.8, coping="stone")
    for x in (-1.3, 1.3):
        s.use("fixed", st.stone), s.block(x - .38, x + .38, -7.1, -6.3, -.5, 3.2, "stone", bevel=.05)
    s.use("fixed", st.stone), s.block(-1.9, 1.9, -7.15, -6.25, 3.2, 3.7, "stone", "TBNESW", bevel=.05)
    cistern(s, st, 4.6 * m, -4.2)
    terrace(s, st, -2.9 * m, 3.8, top, 5.0, 3.6, "vine" if variant == 0 else "cloth")
    terrace(s, st, -5.2 * m, -4.2, wing, 2.6, 3.6, "blue", False)
    if s.detail < 2:
        with s.at(4.6 * m, 5.2, 0, low, .8): t.laundry(s, 2.6, 1.6)
        with s.at(-1.4 * m, -4.4, 0, .1): t.garden(s, 1.2, 1.0, 2, blossom=.5)
        with s.at(1.4 * m, -5.8, 0, .1, .8): t.pot(s, .9)
        with s.at(-6.4 * m, 6.2, 0, top, .7): t.pot(s, .8, blossom=.6)
        greenery(s, 6.9 * m, -4.4, 1.2, 28, .5), greenery(s, -7.1 * m, -3, 1.0, 24, .4)
    palm(s, 1.8 * m, -2.0, 8.6)
    clutter(s, st, [("vases", -1.8 * m, -.7, 0), ("sacks", 5.8 * m, -1.0, 0)])
    drape(s, -.2 * m, .16, 7.6, w=1.2, h=3.0, emblem=st.emblem)
    colours(s, st, -6.2 * m, 6.2, top + .5, 4.6, (2.6, 1.6), garrison=(.4 * m, 6.2, top + .5, 4.4))


def house_tower(s, st, variant=0):
    """A slender house of four storeys with a wooden balcony and a shop at the street."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.2, 7.2, -7.2, 7.2, *st.floor)
    x0, x1 = xs(-6.8, 1.4)
    c = (x0 + x1) / 2
    first = body(s, st, x0, x1, -4.2, 6.8, 8.4, floors=(4.4,), parapet=.35, S=[dark(st, -1.8, 2.5, 3.0), door(st, 2.2, 1.7, 3.2)] + panes(st, 3, 5.2, 5.8), N=panes(st, 3, 5.2, 5.8) + panes(st, 2, 4, 2.0), E=panes(st, 4, 8.4, 5.8) + [pane(st, 0, 2.0)], W=panes(st, 4, 8.4, 5.8) + [pane(st, 2, 2.0)])
    a, b = x0 + .5, x1 - .5
    top = body(s, st, a, b, -2.2, 6.4, 7.4, first, floors=(3.8,), parapet=.9, crown=None, S=[door(st, -1.8, 1.5, 2.9, .05, steps=0), pane(st, 1.4, 1.4)] + panes(st, 3, 4.4, 5.0), N=panes(st, 3, 4.4, 1.4) + panes(st, 3, 4.4, 5.0), E=panes(st, 3, 5.2, 1.4) + panes(st, 3, 5.2, 5.0), W=panes(st, 3, 5.2, 1.4) + panes(st, 3, 5.2, 5.0))
    g.balcony(s, st, a + .4, b - .4, -3.6, -2.2, first + 3.9)
    for x in (a + .5, b - .5):                       # horns at the corners of the roof
        for y in (-1.7, 5.9):
            s.use("fixed", st.wall_tint), s.block(x - .5, x + .5, y - .5, y + .5, top + .8, top + 2.0, "plaster", taper=.24)
    terrace(s, st, c, 2.8, top, 4.6, 4.0, "cloth")
    a, b = xs(1.4, 6.9)
    low = body(s, st, a, b, .6, 6.6, 4.3, skip="W" if m > 0 else "E", S=[door(st, -.6 * m, 1.7, 3.2), pane(st, 1.4 * m, 1.9)], N=[pane(st, 0, 2.0)], **{("E" if m > 0 else "W"): panes(st, 2, 3, 2.0)})
    terrace(s, st, 4.2 * m, 3.8, low, 3.8, 3.4, "vine")
    enclosure(s, st, [(1.4, -3.4), (6.6, -3.4), (6.6, .6)] if m > 0 else [(-6.6, .6), (-6.6, -3.4), (-1.4, -3.4)], 1.7, coping="stone")
    if s.detail < 2:
        with s.at(4.2 * m, -1.4, 0, .1): t.garden(s, 2.4, 1.2, 3, blossom=.5)
        with s.at(c - 1.6, -6.0, 4, .1, .9): t.vases(s, 6, 1.8, .5)
        with s.at(c + 3.0, -5.6, 0, .1, .8): t.pot(s)
        with s.at(5.4 * m, -5.4, 60, .1): t.cart(s, st.wood, load="sacks")
        greenery(s, 6.8 * m, -3.2, 1.2, 28, .5), greenery(s, x0 - .2 if m > 0 else x1 + .2, 2, 1.1, 24, .3)
    drape(s, c + 3.2, -4.26, 7.8, w=1.0, h=2.8, emblem=st.emblem), drape(s, c - 3.2, -4.26, 7.8, w=1.0, h=2.8, emblem=st.emblem)
    colours(s, st, c + 2.0, 5.6, top + .6, 5.0, (2.8, 1.7), garrison=(c - 2.0, 5.6, top + .6, 4.8))


def house_loggia(s, st, variant=0):
    """The house of a merchant: an open hall of columns above, a garden with a pool in front."""
    floor(s, -7.3, 7.3, -7.2, 7.2, *st.floor)
    first = body(s, st, -7.0, 7.0, -.4, 6.9, 4.6, S=[door(st, 0, 2.2, 3.7)] + [pane(st, c, 1.9, 1.0, 1.5) for c in (-5.2, -2.8, 2.8, 5.2)], N=panes(st, 4, 9.6, 2.0), E=panes(st, 2, 3.6, 2.0), W=panes(st, 2, 3.6, 2.0), parapet=.2)
    body(s, st, -7.0, 7.0, 2.4, 6.9, 4.4, first, skip="", S=[door(st, 0, 1.8, 3.2, .05, steps=0)] + [pane(st, c, 1.3, 1.0, 1.5) for c in (-4.6, 4.6)], N=panes(st, 4, 9.6, 1.6), parapet=.2)
    s.use("fixed", st.stone)
    for i in range(6):                               # the loggia
        s.column(vec(-6.5 + 13 * i / 5, .1, first + .1), 4.0, .30, "ionic", st.column, second=st.more["capital"])
    s.beam_course((-6.9, .1), (6.9, .1), first + 4.1, .8, g.beams(st, .6))
    s.bar(vec(-6.7, .05, first + 1.15), vec(6.7, .05, first + 1.15), .22, .18, "stone", up=Z)
    if s.detail < 2:                                 # a lattice between the columns
        for i in range(5):
            a, b = -6.5 + 13 * i / 5 + .34, -6.5 + 13 * (i + 1) / 5 - .34
            s.use("fixed", BLUE), s.quad(vec(a, .05, first + .15), vec(b, .05, first + .15), vec(b, .05, first + 1.08), vec(a, .05, first + 1.08), "wicker", 2, 1), s.quad(vec(b, .07, first + .15), vec(a, .07, first + .15), vec(a, .07, first + 1.08), vec(b, .07, first + 1.08), "wicker", 2, 1)
    top = first + 5.0
    s.use("fixed", st.wall_tint), s.block(-7.0, 7.0, -.3, 6.9, first + 4.62, top, "plaster", "TBNESW", cap_strip="clay")
    for side in ((-7.0, 7.0, -.3, .1), (-7.0, 7.0, 6.5, 6.9), (-7.0, -6.6, .1, 6.5), (6.6, 7.0, .1, 6.5)):
        s.use("fixed", st.wall_tint), s.block(*side, top, top + .8, "plaster", cap_strip="stone")
    s.merlons((-7.0, -.1), (7.0, -.1), top + .8, "steps", .9, .9, .9, .35, "plaster", st.wall_tint)
    terrace(s, st, -3.2, 3.6, top, 5.0, 3.8, "vine"), terrace(s, st, 3.8, 3.6, top, 4.2, 3.6, "cloth")
    with s.at(0, -4.0, 0, .05): t.pool(s, 2.6, 1.2, st.stone, rim=.2, high=.3)
    enclosure(s, st, [(-7.0, -.4), (-7.0, -6.9), (-1.6, -6.9)], 2.1, coping="stone"), enclosure(s, st, [(1.6, -6.9), (7.0, -6.9), (7.0, -.4)], 2.1, coping="stone")
    for k in (-1, 1):
        holy_pillar(s, k * 1.7, -6.8, 2.6, .24, st.stone, "stone")
        big.cypress(s, k * 5.8, -5.6, 7.4, .7)
        if s.detail < 2:
            with s.at(k * 4.8, -2.6, 0, .1): t.garden(s, 1.3, 1.1, 2, blossom=.6)
            greenery(s, k * 7.0, -3.4, 1.2, 28, .5)
        drape(s, k * 4.0, -.46, 4.3, w=1.0, h=2.4, emblem=st.emblem)
    palm(s, -4.0, -5.4, 7.6)
    clutter(s, st, [("vases", 3.6, -1.2, 0), ("bench", -3.8, -1.3, 0)])
    colours(s, st, .4, 6.2, top + .4, 5.0, (2.8, 1.7), garrison=(6.2, 6.2, top + .4, 4.6))


def house_steps(s, st, variant=0):
    """Cubes piled up like stairs, every roof is the terrace of the next one."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.2, 7.2, -7.2, 7.2, *st.floor)
    a, b = xs(-7.0, 6.8)
    first = body(s, st, a, b, -2.0, 6.9, 4.3, S=[door(st, -3.6 * m, 1.9, 3.3), pane(st, -.8 * m, 1.9), door(st, 2.4 * m, 1.7, 3.2), pane(st, 5.0 * m, 1.9)], N=panes(st, 4, 9.4, 2.0), E=panes(st, 2, 4, 2.0), W=panes(st, 2, 4, 2.0))
    a, b = xs(-7.0, 2.6)
    second = body(s, st, a, b, 1.2, 6.9, 4.0, first, S=[door(st, -2.0 * m, 1.6, 3.0, .05, steps=0), pane(st, 1.4 * m, 1.4)], N=panes(st, 3, 6, 1.5), E=[pane(st, 0, 1.5)], W=[pane(st, 0, 1.5)])
    a, b = xs(-7.0, -2.0)
    third = body(s, st, a, b, 2.4, 6.9, 3.8, second, S=[pane(st, -1.0, 1.4), pane(st, 1.0, 1.4)], N=[pane(st, 0, 1.4)], E=[door(st, 0, 1.5, 2.8, .05, steps=0)] if m > 0 else [pane(st, 0, 1.4)], W=[pane(st, 0, 1.4)] if m > 0 else [door(st, 0, 1.5, 2.8, .05, steps=0)])
    with s.here(0, 0, first): n.outer_stair(s, *xs(2.8, 6.6), 5.4, 6.8, 4.0, "E" if m > 0 else "W", st.wall_tint, st.wall)
    n.outer_stair(s, *xs(2.0, 7.0), -3.3, -2.0, 4.3, "E" if m > 0 else "W", st.wall_tint, st.wall)
    terrace(s, st, -4.6 * m, -.4, first, 3.6, 2.4, "cloth"), terrace(s, st, 4.6 * m, 2.6, first, 3.6, 3.6, "vine"), terrace(s, st, .4 * m, 4.2, second, 3.4, 3.6, "blue")
    with s.here(-4.5 * m, 4.6, third + .1):
        k = s.segments(18, 11, 7)
        s.use("fixed", st.wall_tint), s.lathe(vec(0, 0, 0), [(1.9, 0), (1.9, .5), (1.75, .56), (1.62, 1.2), (1.25, 1.8), (.7, 2.2), (.1, 2.36)], "plaster", k)
        s.use("fixed", GOLD), s.pole(vec(0, 0, 2.3), vec(0, 0, 3.2), .05, .03, "bronze", 5), s.ball(vec(0, 0, 3.2), .16, "bronze")
    enclosure(s, st, [(-6.9, -2.0), (-6.9, -6.8), (-2.4, -6.8)] if m > 0 else [(2.4, -6.8), (6.9, -6.8), (6.9, -2.0)], 1.9, coping="stone")
    if s.detail < 2:
        with s.at(-4.8 * m, -5.0, 0, .1): t.garden(s, 2.2, 1.2, 3, blossom=.5)
        with s.at(3.4 * m, -5.4, 0, .1): t.vases(s, 5, 1.8, .6)
        with s.at(6.0 * m, -5.2, 30, .1): t.crate(s, content="olives")
        with s.at(1.0 * m, -.8, 0, first, .8): t.laundry(s, 2.2, 1.5)
        greenery(s, -7.0 * m, -4.2, 1.2, 28, .6), greenery(s, 7.0 * m, 1.0, 1.0, 24, .4)
    big.olive(s, -.6 * m, -5.4, 4.6, 1.7)
    drape(s, .3 * m, -2.06, 4.0, w=1.1, h=2.5, emblem=st.emblem), drape(s, -4.5 * m, 2.34, third - .5, w=1.0, h=2.2, emblem=st.emblem)
    colours(s, st, -6.3 * m, 6.2, third + .6, 4.6, (2.6, 1.6), garrison=(6.0 * m, 6.2, first + .6, 4.4))


def apartment(s, st):
    """One of the houses with six storeys Appian speaks of."""
    floor(s, -7.3, 7.3, -7.3, 7.3, *st.floor)
    rows = lambda count, span, zs: [pane(st, w["c"], z, .95, 1.35) for z in zs for w in panes(st, count, span)]
    a = body(s, st, -7.0, 7.0, -5.6, 7.0, 12.4, floors=(4.4, 8.4), parapet=.4, S=[dark(st, -4.4), door(st, 0, 2.0, 3.5), dark(st, 4.4, cloth=(.86, .74, .48))] + rows(5, 10.4, (5.7, 9.6)), N=rows(5, 10.4, (1.9, 5.7, 9.6)), E=rows(4, 8.8, (5.7, 9.6)) + panes(st, 2, 5, 2.0), W=rows(4, 8.8, (5.7, 9.6)) + panes(st, 2, 5, 2.0))
    b = body(s, st, -6.4, 6.4, -3.6, 6.6, 7.8, a, floors=(3.9,), parapet=.4, S=[door(st, -4.0, 1.5, 2.9, .05, steps=0), door(st, 4.0, 1.5, 2.9, .05, steps=0)] + rows(4, 9.0, (5.2,)) + [pane(st, c, 1.3) for c in (-1.4, 1.4)], N=rows(4, 9.0, (1.3, 5.2)), E=rows(3, 6.4, (1.3, 5.2)), W=rows(3, 6.4, (1.3, 5.2)))
    c = body(s, st, -2.6, 5.8, -1.2, 6.2, 4.0, b, S=[door(st, -2.2, 1.5, 2.9, .05, steps=0), pane(st, .6, 1.4), pane(st, 2.6, 1.4)], N=panes(st, 3, 5.4, 1.4), E=panes(st, 2, 3.2, 1.4), W=[pane(st, 0, 1.4)])
    g.balcony(s, st, -5.0, -1.4, -7.0, -5.6, 8.5), g.balcony(s, st, 1.4, 5.0, -7.0, -5.6, 8.5), g.balcony(s, st, -3.4, 3.4, -5.0, -3.6, a + 4.0)
    terrace(s, st, 1.6, 2.6, c, 6.0, 4.4, "cloth"), terrace(s, st, -4.6, 2.8, b, 3.0, 4.6, "vine")
    if s.detail < 2:
        for x in (-5.4, 5.6):
            with s.at(x, -4.7, 0, a, .7): t.pot(s, .9, blossom=.6)
        with s.at(0, -2.4, 0, b, .8): t.laundry(s, 3.0, 1.6)
        with s.at(-4.4, -6.7, 0, .1, .9): t.vases(s, 5, 1.8, .4)
        with s.at(4.4, -6.7, 0, .1, .9): t.basket(s, content="oranges")
        with s.at(5.6, -6.6, 0, .1, .9): t.basket(s, content="figs")
        s.use("fixed", (.40, .56, .26))
        for x in (-6.8, 6.8):
            s.climber(vec(x - .8 * (x > 0), -5.68, 0), X, 9.0, 3, 1.4, .4)
        greenery(s, 7.2, 4, 1.2, 28, .4), greenery(s, -7.2, 1, 1.2, 28, .4)
    for x in (-2.3, 2.3):
        drape(s, x, -5.66, 8.0, w=1.2, h=3.4, emblem=st.emblem)
    colours(s, st, 5.0, 5.4, c + .6, 5.4, (3.0, 1.8), garrison=(-5.8, 6.0, b + .6, 5.0))


# Work ----------------------------------------------------------------------------------------------------------------------------------------------------------------

def storehouse(s, st):
    """A magazine with three gates and rows of amphorae, a crane on the roof."""
    floor(s, -7.8, 7.8, -7.8, 7.8, *st.floor)
    top = body(s, st, -7.4, 3.0, -.6, 7.4, 5.8, crown="round", S=[gate(st, c, 2.6, 4.0, frame="stone", thick=.3) for c in (-3.4, 0, 3.4)], N=panes(st, 4, 7.6, 3.2), W=panes(st, 2, 4, 3.2))
    low = body(s, st, 3.0, 7.4, 1.4, 7.4, 4.0, skip="W", S=[door(st, 0, 1.8, 3.2)], E=panes(st, 2, 3, 2.0), N=[pane(st, 0, 2.0)])
    n.shade_roof(s, 3.0, 7.4, -5.6, 1.2, 0, 3.7, lean=.5)
    s.use("fixed", st.wood), s.bar(vec(-2.2, .6, top + 1.2), vec(-2.2, -3.4, top + 2.0), .28, .3), s.bar(vec(-2.2, 1.6, top), vec(-2.2, -.4, top + 1.5), .26, .26)
    s.use("fixed", (.72, .60, .42)), s.pole(vec(-2.2, -3.2, top + 1.9), vec(-2.2, -3.2, 3.6), .05, .05, "rope", 5)
    with s.at(-2.2, -3.2, 10, 2.4, .8): t.bale(s, tint=(.82, .72, .54))
    if s.detail < 2:
        for y, k in ((-4.4, 9), (-1.6, 8)):
            with s.at(5.2, y, 90, .1): t.logs(s, k, 2.0, .24)
        for x in (-6.0, -4.6, -.4):
            with s.at(x, -1.8, 0, .1): t.vases(s, 4, 1.0, .5, forms=("amphora", "amphora", "pithos"))
        with s.at(-5.4, -5.2, 12, .1): t.blocks(s, 9, .9, st.stone)
        with s.at(-1.8, -6.2, -8, .1): t.ingots(s, 14)
        with s.at(1.4, -5.4, 80, .1): t.timber(s, 14, 2.4)
        with s.at(2.0, -1.9, 0, .1): t.sacks(s, 5)
        with s.at(-5.0, 4.0, 0, top, .9): t.sacks(s, 6)
        with s.at(5.2, 4.6, 20, low, .8): t.crate(s, content="olives")
        greenery(s, -7.7, 4, 1.1, 26, .3)
    drape(s, -3.9, -.66, 5.2, w=1.1, h=2.8, emblem=st.emblem), drape(s, -.5, -.66, 5.2, w=1.1, h=2.8, emblem=st.emblem)
    colours(s, st, -6.6, 6.6, top + .5, 4.8, (2.6, 1.6), garrison=(2.2, 6.6, top + .5, 4.6))


def farmstead(s, st):
    """A country house with its tower, an oil press and vines; Mago wrote his book on farming in such a place."""
    floor(s, -8.4, 8.4, -9.3, 9.3, "earth", (.82, .69, .50))
    tower = body(s, st, -8.0, -2.4, 2.6, 9.0, 9.6, floors=(4.6,), crown="round", S=[door(st, 0, 1.7, 3.2), pane(st, 0, 6.2)], N=[pane(st, 0, 6.2)], E=[pane(st, 1, 6.4)], W=[pane(st, 0, 2.2), pane(st, 0, 6.2)])
    low = body(s, st, -2.4, 8.0, 3.4, 9.0, 4.4, skip="W", S=[door(st, -3.0, 1.8, 3.3), pane(st, -.6, 2.0), gate(st, 3.0, 2.6, 3.4, frame="wood", wood=st.wood)], N=panes(st, 3, 7, 2.2), E=[pane(st, 0, 2.2)])
    with s.at(1.6, 1.6, 0, .1): t.pergola(s, 5.4, 1.7, 1.9, st.wood, True, .10)
    n.shade_roof(s, -8.0, -3.4, -4.0, 1.4, 0, 3.6, lean=.4)
    terrace(s, st, 4.4, 6.4, low, 4.4, 3.4, "cloth")
    for i, x in enumerate((-6.6, -4.8)):             # the press: two stones with a beam
        with s.at(x, -1.2 + i * .4, 0, .1): t.millstone(s)
    s.use("fixed", st.wood), s.bar(vec(-7.6, -2.2, 1.0), vec(-3.4, -2.4, 1.9), .34, .4)
    if s.detail < 2:
        for i in range(3):
            for k in range(3):
                x, y = -5.8 + k * 2.6, -8.0 + i * 1.7
                s.use("fixed", (.44, .32, .22)), s.pole(vec(x, y, -.1), vec(x + .1, y, 1.5), .08, .06, "bark", 5)
                s.use("fixed", (.40, .56, .24)), s.bush(vec(x, y, 1.35), vec(.6, .45, .5), 18, .22, blossoms=[(.36, .18, .40)])
        with s.at(4.4, -6.6, 0, .1): t.garden(s, 3.2, 2.0, 5, blossom=.10)
        with s.at(5.6, -2.4, 60, .1): t.cart(s, st.wood, load="hay")
        with s.at(1.6, -2.4, 0, .1): t.vases(s, 6, 1.8, .8, forms=("pithos", "amphora", "jar"))
        with s.at(7.2, 1.0, 0, .1): t.sacks(s, 5)
        with s.at(-1.2, -1.6, 0, .1): t.basket(s, content="olives")
        with s.at(-.2, -2.4, 0, .1): t.basket(s, content="figs")
        with s.at(7.6, -4.6, 0, .1): t.haystack(s, 1.0, 2.2)
        greenery(s, 8.2, 3, 1.2, 28, .4), greenery(s, -8.2, 1, 1.2)
    big.olive(s, 7.0, -8.0, 5.0, 1.9), palm(s, -7.4, -5.0, 8.0)
    drape(s, -7.2, 2.54, 8.8, w=1.0, h=3.2, emblem=st.emblem), drape(s, -3.2, 2.54, 8.8, w=1.0, h=3.2, emblem=st.emblem)
    colours(s, st, -7.2, 8.2, tower + .6, 5.0, (2.6, 1.6), garrison=(7.2, 8.2, low + .6, 4.6))


def corral(s, st):
    floor(s, -8.8, 8.8, -8.1, 8.1, "earth", (.76, .64, .47), ragged=.7)
    enclosure(s, st, [(2.0, -7.8), (8.5, -7.8), (8.5, 7.8), (-8.5, 7.8), (-8.5, -7.8), (-2.0, -7.8)], 2.2, .55, coping="stone")
    for x in (-2.0, 2.0):
        s.use("fixed", st.stone), s.block(x - .5, x + .5, -8.3, -7.3, -1, 3.3, "stone", bevel=.06), s.ball(vec(x, -7.8, 3.6), .42, "stone")
    s.use("fixed", st.wood)
    with s.here(-1.5, -7.8, .2, 40):
        for z in (.4, 1.0, 1.6):
            s.bar(vec(0, 0, z), vec(3.0, 0, z), .12, .2, up=Z)
        for x in (.1, 2.9):
            s.bar(vec(x, 0, .1), vec(x, 0, 2.0), .14, .14)
    top = body(s, st, 2.8, 8.2, 2.4, 7.6, 4.2, S=[door(st, 0, 1.8, 3.2)], W=[pane(st, 0, 2.2)], E=[pane(st, 0, 2.2)])
    arcade(s, -8.2, 2.8, 3.4, 3.9, 4, strip="plaster", tint=st.wall_tint, ring=st.stone, thick=.6, open_=2.0, spring=2.0)
    s.use("fixed", st.roof_tint), s.shed_roof(-8.3, 2.8, 3.2, 7.6, 3.9, 4.8, "S", "tiles", .4, st.wood)
    s.use("fixed", st.wall_tint), s.wall((2.8, 7.7), (-8.3, 7.7), -.5, 4.8, "plaster", back=.3)
    terrace(s, st, 5.5, 5.0, top, 4.0, 3.4, "cloth")
    if s.detail < 2:
        for x in (-6.6, -4.0, -1.2):
            with s.at(x, 6.0, 0, .1): t.hay(s, 1.3, .8, .7)
        with s.at(-4.4, .6, 0, .1): t.trough(s, 2.2, .7, .5, st.stone)
        with s.at(6.4, -1.4, 90, .1): t.trough(s, 2.2, .7, .5, st.wood, "grain", "planks")
        with s.at(-6.6, -5.6, 0, .1): t.haystack(s, 1.1, 2.4)
        with s.at(6.6, -5.6, 10, .1): t.hay(s, 1.3, .9, .7)
        greenery(s, 8.7, -4, 1.1, 26, .3), greenery(s, -8.7, 1, 1.1, 26, .3)
    big.olive(s, -7.0, -1.6, 5.0, 1.8)
    drape(s, 7.2, 2.36, 3.9, w=1.1, h=2.4, emblem=st.emblem)
    colours(s, st, -2.0, -7.8, 3.3, 4.8, (2.6, 1.6), garrison=(2.0, -7.8, 3.3, 4.8))


def forge(s, st):
    """The quarter of the smiths: a hall of arches with a tall white chimney."""
    floor(s, -10.8, 10.8, -10.8, 10.8, *st.floor)
    top = body(s, st, -10.4, 10.4, 4.0, 10.4, 5.4, crown="round", S=[door(st, 7.4, 1.8, 3.4), pane(st, 5.0, 2.2), door(st, -8.4, 1.8, 3.4)], N=panes(st, 5, 16, 2.8), E=[pane(st, 0, 2.4)], W=[pane(st, 0, 2.4)])
    arcade(s, -10.4, 3.4, -5.4, 4.6, 3, strip="plaster", tint=st.wall_tint, ring=st.stone, thick=.8, open_=3.3, spring=2.5)
    for y0, y1, k in ((-4.6, 4.0, -1), (-4.6, 4.0, 1)):
        x = -10.4 if k < 0 else 3.4
        with s.here(x, (y0 + y1) / 2, 0, -90 if k < 0 else 90): arcade(s, -4.3, 4.3, 0, 4.6, 2, strip="plaster", tint=st.wall_tint, ring=st.stone, thick=.7, open_=3.0, spring=2.5)
    s.use("fixed", st.wood)
    for i in range(6):
        s.bar(vec(-10.2 + 2.68 * i, -5.0, 4.75), vec(-10.2 + 2.68 * i, 4.0, 4.75), .26, .3)
    s.use("fixed", st.roof_tint), s.shed_roof(-10.5, 3.5, -5.5, 4.0, 4.9, 6.6, "S", "tiles", .5, st.wood)
    for x in (-7.2, -1.2):
        with s.at(x, 1.8, 0, .1, 1.0): t.hearth(s, 2.2, 1.7, .9, st.stone, 6.4, "plaster")
    if s.detail < 2:
        for x, y, a in ((-7.0, -2.2, 20), (-1.4, -2.0, -15), (1.4, -4.0, 60)):
            with s.at(x, y, a, .1): t.anvil(s)
        with s.at(-9.2, .6, 90, .1): t.bellows(s)
        with s.at(6.0, .6, -10, .1): t.grindstone(s)
        with s.at(9.2, -5.0, -90, .1): t.spear_rack(s, 2.8, 9, 3, (24, 27, 25))
        for y in (-1.6, .6, 2.6):
            with s.at(9.2, y, -90, .1): t.armour_stand(s)
        with s.at(5.6, -8.4, 10, .1): t.ingots(s, 15)
        with s.at(-8.4, -8.6, 0, .1): t.trough(s, 1.9, .7, .6, st.stone)
        with s.at(-3.6, -8.6, 12, .1): t.firewood(s, 2.2, 5)
        with s.at(1.2, -8.8, -10, .1): t.vases(s, 5, 1.8, .5)
        with s.at(6.4, -4.8, 0, .1): t.barrel(s)
        with s.at(-4.0, 7.4, 0, top, .8): t.firewood(s, 2.4, 4)
        greenery(s, 10.7, 6, 1.3, 30, .4), greenery(s, -10.7, 2, 1.2, 28, .4)
    terrace(s, st, 5.6, 7.4, top, 5.0, 4.0, "cloth")
    palm(s, 9.4, -9.4, 8.6)
    shields_on(s, st, [(-5.8, -5.44, 3.9, 0), (-1.2, -5.44, 3.9, 0)], .95)
    drape(s, 3.4, 3.94, 4.9, w=1.3, h=2.9, emblem=st.emblem), drape(s, 9.4, 3.94, 4.9, w=1.1, h=2.9, emblem=st.emblem)
    colours(s, st, -9.4, 9.4, top + .6, 5.4, (3.0, 1.8), garrison=(9.6, 9.6, top + .6, 5.2))


def market(s, st):
    """The agora near the harbour: arcades with rooms above, bright cloths, goods of the whole sea."""
    floor(s, -14.8, 14.8, -13.8, 13.8, *st.floor)
    x, y = 14.5, 13.5
    # the arcades: below arches, above rooms with lattice windows
    def wing(long, deep, turn, cx, cy, count, flags):
        with s.here(cx, cy, 0, turn):
            arcade(s, -long / 2, long / 2, -deep / 2, 4.4, count, strip="plaster", tint=st.wall_tint, ring=st.stone, thick=.7, open_=long / count * .70, spring=2.3)
            s.use("fixed", (.30, .22, .17)), s.wall((-long / 2, -deep / 2 + 2.6), (long / 2, -deep / 2 + 2.6), 0, 4.4, "plaster", [dict(door(st, 0, 1.8, 3.2), s=long * (i + .5) / count) for i in range(count)], tint=shade_of(st.wall_tint, .86))
            s.use("fixed", st.wood), s.block(-long / 2, long / 2, -deep / 2, deep / 2, 4.3, 4.6, "planks", "BNESW")
            up = body(s, st, -long / 2, long / 2, -deep / 2 + .02, deep / 2, 3.8, 4.5, S=[pane(st, w["c"], 1.2, .95, 1.4) for w in panes(st, count * 2, long * (1 - .5 / count))], N=panes(st, count, long * .8, 1.4), E=[pane(st, 0, 1.4)], W=[pane(st, 0, 1.4)], crown="round" if flags else None)
            for q in (-1, 1):                        # closed ends and back
                s.use("fixed", st.wall_tint)
                a, b = vec(q * long / 2, -q * deep / 2, 0), vec(q * long / 2, q * deep / 2, 0)
                s.wall(a[:2], b[:2], -.6, 4.5, "plaster")
            s.wall((long / 2, deep / 2), (-long / 2, deep / 2), -.6, 4.5, "plaster", [dict(pane(st, 0, 2.0), s=long * (i + .5) / count) for i in range(count)])
        return up
    up = wing(2 * x, 6.4, 0, 0, y - 3.2, 7, True)
    for k in (-1, 1):
        wing(15.4, 5.0, -90 * k, k * (x - 2.5), -.9, 4, False)
        terrace(s, st, k * (x - 2.5), 1.6, up, 3.6, 5.0, "vine" if k < 0 else "cloth")
        s.flag(vec(k * 13.4, -12.8, 0), 10.0, (1.8, 4.2), 0, hang=True, emblem=st.emblem, r=.12)
        drape(s, k * 4.15, y - 6.46, 7.8, w=1.3, h=3.0, emblem=st.emblem)
    terrace(s, st, -6.0, y - 3.0, up, 6.0, 3.6, "blue"), terrace(s, st, 6.4, y - 3.0, up, 6.0, 3.6, "cloth")
    goods = [("fruit", "oranges", "figs", "olives"), ("fish", "olives", "fish", "figs"), ("grain", "grain", "figs", "apples"), ("oranges", "fruit", "apples", "figs"), ("figs", "olives", "grain", "fruit")]
    for i, (a, b, r, cloth) in enumerate(((-6.4, -10.6, 8, "player"), (.4, -11.6, -4, (.24, .44, .60)), (6.8, -10.4, -10, "player"), (-5.4, 2.4, 176, (.86, .60, .26)), (5.6, 2.4, 186, "player"))):
        with s.at(a, b, r, .1, 1.1): t.stall(s, 3.0, 2.0, 2.7, cloth, goods=goods[i], wood=st.wood)
    # a fountain house with a gilded dome in the middle
    with s.here(0, -3.6, .1):
        s.use("fixed", st.stone), s.lathe(vec(0, 0, 0), [(3.0, 0), (3.0, .4), (2.6, .4), (2.6, .75)], "stone", 8), s.lathe(vec(0, 0, 0), [(2.6, .7), (.1, .7)], "stone", 8)
        for i in range(8):
            a = math.pi / 4 * (i + .5)
            s.column(vec(2.2 * math.cos(a), 2.2 * math.sin(a), .75), 3.2, .24, "ionic", st.column, second=st.more["capital"])
        s.use("fixed", st.stone), s.lathe(vec(0, 0, 3.95), [(1.7, 0), (2.6, 0), (2.6, .4), (2.8, .45), (2.8, .65), (2.3, .7)], "stone", 8)
        s.use("fixed", BLUE), s.lathe(vec(0, 0, 4.6), [(2.35, 0), (2.25, .7), (1.8, 1.4), (1.1, 1.9), (.4, 2.15), (.05, 2.2)], "scales", s.segments(20, 12, 8))
        with s.here(0, 0, 6.7, 0, .7): palmette(s, 0, 1.0)
        with s.at(0, 0, 0, .7, .9): t.fountain(s, .8, st.stone)
    if s.detail < 2:
        with s.at(-10.4, -11.8, 40, .1): t.cart(s, st.wood, load="sacks")
        with s.at(10.6, -12.0, 0, .1): t.bale(s, tint=(.52, .20, .42)), t.bale(s, 1.0, .7, 1.2, "player")
        with s.at(-3.6, -7.4, 0, .1): t.vases(s, 7, 2.4, .8, tints=(t.TERRA, BLUE, t.OCHRE, WHITE))
        with s.at(3.6, -7.4, 8, .1): t.rug(s, 1.3, 1.9, (.46, .16, .36))
        with s.at(5.6, -6.8, -8, .1): t.rug(s, 1.2, 1.8, (.22, .36, .50))
        with s.at(8.2, -3.6, 0, .1): t.ingots(s, 14)
        with s.at(-8.2, -3.8, 0, .1): t.sacks(s, 6)
        with s.at(8.2, -.6, 20, .1): t.crate(s, content="oranges")
        with s.at(-8.4, -.8, 0, .1): t.barrel(s)
        pass
        greenery(s, 14.6, 6, 1.4, 30, .5), greenery(s, -14.6, 9, 1.4, 30, .5)
    palm(s, -9.6, -6.6, 9.0), palm(s, 9.6, -6.8, 9.8)
    colours(s, st, -13.4, 12.4, up + .6, 5.6, (3.2, 1.9), garrison=(13.4, 12.4, up + .6, 5.4))


# Soldiers -------------------------------------------------------------------------------------------------------------------------------------------------------------

def barracks(s, st):
    """The house of the Sacred Band: three storeys behind a drill ground, a gate between two towers."""
    floor(s, -12.0, 12.0, -12.4, 12.4, "earth", (.84, .73, .54))
    top = body(s, st, -11.6, 11.6, 5.4, 12.0, 8.8, floors=(4.6,), crown="round", S=[door(st, 0, 2.2, 3.8), door(st, -7.4, 1.8, 3.3), door(st, 7.4, 1.8, 3.3)] + [pane(st, c, 1.9) for c in (-4.2, 4.2, -10, 10)] + panes(st, 7, 19, 6.0), N=panes(st, 7, 19, 6.0) + panes(st, 4, 14, 2.0), E=panes(st, 2, 3.4, 6.0), W=panes(st, 2, 3.4, 6.0))
    keep = body(s, st, -4.2, 4.2, 6.2, 11.6, 4.4, top, crown="round", S=panes(st, 3, 5, 1.5), N=panes(st, 3, 5, 1.5), E=[pane(st, 0, 1.5)], W=[pane(st, 0, 1.5)])
    portico(s, st, -6.0, 6.0, 3.2, 5.4, 4.0, 5, r=.30, side=None, rise=.8)
    for k in (-1, 1):
        a, b = sorted((k * 11.6, k * 7.6))
        i, o = ("E", "W") if k < 0 else ("W", "E")
        low = body(s, st, a, b, -7.6, 5.4, 4.4, skip="N", **{i: [door(st, c, 1.7, 3.2) for c in (-4.4, 0, 4.4)] + [pane(st, c, 2.0) for c in (-2.2, 2.2)], o: panes(st, 4, 9.6, 2.2), "S": [pane(st, 0, 2.0)]})
        terrace(s, st, k * 9.6, -1.0, low, 3.2, 5.4, "blue" if k < 0 else "cloth", False)
        a, b = sorted((k * 6.2, k * 2.4))
        tower = body(s, st, a, b, -12.0, -8.4, 7.6, crown="round", stones=False, S=[pane(st, 0, 5.2)], N=[door(st, 0, 1.4, 2.8)])
        drape(s, k * 4.3, -12.06, 5.0, w=1.4, h=2.8, emblem=st.emblem)
        shields_on(s, st, [(k * 2.9, -12.06, 6.9, 0), (k * 5.7, -12.06, 6.9, 0)], .7)
        enclosure(s, st, [(a - 5.4, -11.4), (a, -11.4)] if k < 0 else [(b, -11.4), (b + 5.4, -11.4)], 3.4, coping="stone")
        enclosure(s, st, [(-11.4, -7.6), (-11.4, -11.4)] if k < 0 else [(11.4, -11.4), (11.4, -7.6)], 3.4, coping="stone")
        palm(s, k * 9.6, -9.6, 8.8 + k)
    g.arch_bay(s, 5.0, 6.4, 3.6, 3.0, 1.4, "plaster", st.wall_tint, st.stone, y=-11.4)
    s.use("fixed", st.wall_tint), s.merlons((-2.4, -11.2), (2.4, -11.2), 6.4, "round", .9, 1.0, .6, .4, "plaster", st.wall_tint)
    with s.here(0, -10.7, 6.4, 0, .9): palmette(s, 0)
    if s.detail < 2:
        for a, b in ((-3.6, -4.6), (0, -5.4), (3.6, -4.6)):
            with s.at(a, b, 0, .1): t.dummy(s)
        with s.at(-6.0, 1.8, 0, .1): t.spear_rack(s, 2.4, 8, 3, (24, 27, 24))
        with s.at(6.0, 1.8, 0, .1): t.spear_rack(s, 2.4, 8, 3, (27, 24, 25))
        with s.at(-2.4, 1.8, 0, .1): t.armour_stand(s)
        with s.at(2.4, 1.8, 0, .1): t.armour_stand(s)
        with s.at(6.6, -6.6, 90, .1): t.bench(s, 1.8)
        with s.at(-6.6, -6.4, 0, .1): t.vases(s, 3, 1.2, .4)
        greenery(s, 11.9, 3, 1.3, 30, .4), greenery(s, -11.9, -4, 1.3, 30, .4)
    with s.here(0, -.8, .05): t.statue(s, t.WARRIOR, "idle.spear", high=2.0, tint=t.BRONZE, strip="bronze", base=st.stone)
    drape(s, -2.8, 5.34, 8.2, w=1.3, h=2.6, emblem=st.emblem), drape(s, 2.8, 5.34, 8.2, w=1.3, h=2.6, emblem=st.emblem)
    colours(s, st, 0, 8.8, keep + .4, 6.4, (3.4, 2.0), garrison=(10.6, 11.0, top + .6, 5.4))


def shooting(s, st):
    """The range of the slingers and archers."""
    floor(s, -12.3, 12.3, -12.3, 12.3, "earth", (.82, .72, .50), ragged=.6)
    enclosure(s, st, [(12.0, -6.6), (12.0, 12.0), (-12.0, 12.0), (-12.0, -6.6)], 2.9, .7, coping="stone")
    top = body(s, st, -12.0, -4.6, -12.0, -5.8, 6.0, crown="round", S=[door(st, 1.6, 1.8, 3.3), pane(st, -1.8, 2.2)], N=[door(st, 0, 1.8, 3.3)], W=panes(st, 2, 3, 2.4), E=[pane(st, 0, 3.8)])
    arcade(s, -4.6, 12.0, -11.6, 4.0, 5, strip="plaster", tint=st.wall_tint, ring=st.stone, thick=.6, open_=2.4, spring=2.1), arcade(s, -4.6, 12.0, -6.8, 4.0, 5, strip="plaster", tint=st.wall_tint, ring=st.stone, thick=.6, open_=2.4, spring=2.1)
    s.use("fixed", st.wall_tint), s.block(-4.6, 12.0, -11.6, -6.2, 4.0, 4.4, "plaster", "TBNESW", cap_strip="clay")
    terrace(s, st, 4.0, -8.9, 4.4, 8.0, 3.8, "cloth"), terrace(s, st, -8.4, -9.0, top, 5.0, 4.0, "vine")
    for x in (-8.4, -2.8, 2.8, 8.4):
        with s.at(x, 9.4, s.chance(-4, 4), .1, 1.1): t.butt(s, .85)
    if s.detail < 2:
        for x in (-5.6, 0, 5.6):
            with s.at(x, 6.6, 0, .1): t.dummy(s)
        for x in (-2.6, 2.6, 8.0):
            with s.at(x, -5.2, 0, .1): t.barrel(s, .32, .8, st.wood)
            s.use("fixed", (.86, .78, .62))
            for i in range(9):
                a, q = s.chance(0, 6.3), s.chance(0, .32)
                s.bar(vec(x + math.cos(a) * q, -5.2 + math.sin(a) * q, .6), vec(x + math.cos(a) * q * 2, -5.2 + math.sin(a) * q * 2, 2.5), .05, .05)
        with s.at(5.4, -4.6, 0, .1): t.boulders(s, 8, .16, .5)
        with s.at(-10.6, -1.0, 90, .1): t.spear_rack(s, 2.4, 6, 2, (24, 25))
        with s.at(10.6, 1.0, -90, .1): t.bench(s, 2.2)
        with s.at(9.6, -9.0, 0, .1): t.table(s, 1.8, .8, .8)
        with s.at(1.0, -9.0, 0, .1): t.crate(s)
        greenery(s, 12.2, 8, 1.3, 30, .5), greenery(s, -12.2, 4, 1.2, 28, .4)
    palm(s, -10.6, 10.0, 9.0), palm(s, 10.6, 10.2, 8.2), big.olive(s, -10.0, 3.6, 4.8, 1.8)
    drape(s, -10.9, -12.06, 5.4, w=1.1, h=2.9, emblem=st.emblem), drape(s, -5.7, -12.06, 5.4, w=1.1, h=2.9, emblem=st.emblem)
    colours(s, st, -11.2, -6.6, top + .6, 5.4, (3.0, 1.8), garrison=(11.6, 11.6, 2.9, 5.6))


def stable(s, st, elephants=False):
    """In the walls of the city stood three hundred elephants below and four thousand horses above."""
    x, y = (15.4, 14.4) if elephants else (12.3, 12.3)
    floor(s, -x, x, -y, y, "earth", (.80, .67, .48))
    wide, tall, storey = (4.2, 6.2, 8.0) if elephants else (2.3, 3.4, 4.8)
    def row(long, deep, turn, cx, cy, count, upper):
        with s.here(cx, cy, 0, turn):
            top = body(s, st, -long / 2, long / 2, -deep / 2, deep / 2, storey, parapet=.3 if upper else .9, S=[gate(st, -long / 2 + long * (i + .5) / count, wide, tall, thick=.34, deep=1.0) for i in range(count)], N=panes(st, count, long * .8, storey * .6), E=[pane(st, 0, storey * .6)], W=[pane(st, 0, storey * .6)])
            if upper:                                # the floor above for hay and horses
                top = body(s, st, -long / 2 + .4, long / 2 - .4, -deep / 2 + 1.4, deep / 2 - .2, 3.8, top, crown="round", S=[pane(st, w["c"], 1.2, 1.1, 1.5, look=("dark", 0)) if i % 3 == 1 else pane(st, w["c"], 1.3) for i, w in enumerate(panes(st, count * 2 + 1, long * .86))], N=panes(st, count, long * .8, 1.4))
        return top
    deep = 8.0 if elephants else 6.4
    count = 4 if elephants else 5
    top = row(2 * x - .6, deep, 0, 0, y - .3 - deep / 2, count, True)
    side, long = (6.6 if elephants else 5.0), 2 * y - .6 - deep
    for k in (-1, 1):
        low = row(long, side, -90 * k, k * (x - .3 - side / 2), -y + .3 + long / 2, 3, False)
        terrace(s, st, k * (x - .3 - side / 2), -y + 5.0, low, side - 1.4, 5.0, "cloth" if k > 0 else "blue")
        for q in (-1, 1):
            drape(s, k * (x - .3 - side / 2) + q * 1.6, -y + .24, storey - .8, w=1.2, h=3.0, emblem=36 if elephants else 27)
        g0 = x - .3 - side
        enclosure(s, st, [(-g0, -y + .8), (-3.4, -y + .8)] if k < 0 else [(3.4, -y + .8), (g0, -y + .8)], 3.0, coping="stone")
        a, b = sorted((k * 4.6, k * 2.8))
        body(s, st, a, b, -y + .2, -y + 2.0, 5.2 if elephants else 4.4, crown="round", stones=False)
        palm(s, k * (g0 - 1.4), -2.0, 9.4 + k * .8)
    if s.detail < 2:
        with s.at(0, -2.0, 0, .1): t.pool(s, 3.4 if elephants else 2.4, 1.8 if elephants else 1.2, st.stone, rim=.25, high=.4, lilies=False)
        with s.at(-g0 + 2.2, y - deep - 2.2, 5, .1): t.hay(s, 1.6, 1.0, .9)
        with s.at(g0 - 2.2, y - deep - 2.2, -10, .1): t.hay(s, 1.5, .9, .8)
        with s.at(g0 - 2.8, -y + 4.6, 60, .1): t.cart(s, st.wood)
        with s.at(-g0 + 2.2, -y + 4.4, 0, .1): t.haystack(s, 1.3, 2.7)
        with s.at(1.8, y - deep - 1.6, 0, .1): t.sacks(s, 4)
        with s.at(-1.8, y - deep - 1.4, 0, .1): t.vases(s, 3, 1.2, .3)
        greenery(s, x, y * .6, 1.3, 30, .4), greenery(s, -x, -y * .4, 1.3, 30, .4)
    colours(s, st, -x + 1.8, y - 1.8, top + .6, 5.6, (3.2, 1.9), garrison=(x - 1.8, y - 1.8, top + .6, 5.4))


def arsenal(s, st):
    """The arsenal: three great vaulted halls; after the siege had begun it made a hundred shields a day."""
    floor(s, -14.8, 14.8, -14.8, 14.8, *st.floor)
    for i in range(3):
        x0 = -14.4 + i * 6.6
        with s.here(x0 + 3.3, 0):
            s.use("fixed", st.wall_tint)
            mass(s, st, -3.3, 3.3, -2.0, 14.4, 6.6, roof=None, skip=("W" if i else "") + ("E" if i < 2 else ""), E=panes(st, 3, 9, 3.6) if i == 2 else (), W=panes(st, 3, 9, 3.6) if i == 0 else (), N=[gate(st, 0, 2.4, 3.8, frame="wood", wood=st.wood)], S=[gate(st, 0, 4.2, 5.8, thick=.4)])
            s.use("fixed", st.roof_tint), s.gable_roof(-3.3, 3.3, -2.0, 14.4, 6.6, 2.0, "y", "tiles", .25, .45, "plaster", st.wall_tint, st.wood, cornice=True)
            drape(s, 0, -2.1, 8.0, w=1.2, h=2.0, emblem=st.emblem)
        shields_on(s, st, [(x0, -2.1, 5.4, 0)], 1.0) if i else None
    tower = body(s, st, 5.4, 14.4, 5.6, 14.4, 9.4, floors=(4.8,), crown="round", skip="W", S=[door(st, 0, 2.0, 3.5), pane(st, -2.8, 2.0), pane(st, 2.8, 2.0)] + panes(st, 3, 5.6, 6.2), N=panes(st, 3, 5.6, 6.2), E=panes(st, 3, 5.6, 6.2) + panes(st, 2, 4, 2.0))
    terrace(s, st, 10.0, 10.2, tower, 5.6, 4.4, "cloth")
    n.shade_roof(s, 6.4, 14.2, -1.2, 5.2, 0, 4.2, lean=.6)
    with s.here(-9.6, -8.8, .1, 8): h.engine_frame(s, st)
    with s.at(3.4, -9.4, -90, .1, 1.1): t.crane(s, 6.0, 3.6, st.wood)
    if s.detail < 2:
        with s.at(10.8, -11.6, 4, .1): t.timber(s, 18, 3.6)
        with s.at(11.2, -7.4, -4, .1): t.logs(s, 9, 3.6, .28, peeled=True)
        for i in range(3):
            with s.at(13.4, -3.4 + .8 * i, 72, .1): t.wheel(s, .9)
        with s.at(-3.4, -12.8, 10, .1): t.blocks(s, 7, .8, st.stone)
        with s.at(8.6, 2.0, 0, .1): t.table(s, 2.4, 1.0, .9)
        with s.at(12.0, 1.6, 10, .1): t.anvil(s)
        with s.at(12.4, 4.6, 0, .1): t.spear_rack(s, 2.0, 7, 2, (24, 27))
        with s.at(-5.0, -5.4, 0, .1): t.boulders(s, 7, .3, .7)
        with s.at(7.4, -13.4, 20, .1): t.crate(s)
        with s.at(-13.4, -4.4, 0, .1): t.vases(s, 4, 1.4, .4)
        with s.at(1.4, -4.6, 0, .1): t.spear_rack(s, 2.4, 0, 3, (24, 27, 25))
        greenery(s, 14.8, 8, 1.4, 30, .4), greenery(s, -14.8, 4, 1.4, 30, .4)
    palm(s, 13.4, -13.6, 9.2), palm(s, -13.6, -13.0, 8.4)
    drape(s, 7.2, 5.54, 8.6, w=1.2, h=3.4, emblem=st.emblem), drape(s, 12.6, 5.54, 8.6, w=1.2, h=3.4, emblem=st.emblem)
    colours(s, st, 13.4, 13.4, tower + .6, 6.0, (3.4, 2.0), garrison=(6.4, 13.4, tower + .6, 5.6))


def tower(s, st, kind="scout"):
    """A tower of big blocks below and white plaster above, crowned with round teeth."""
    floor(s, -4.9, 4.9, -4.9, 4.9, *st.floor)
    slit = lambda c, z, a=.55, b=1.5: dict(c=c, z=z, w=a, h=b, look=("windows", 12), frame="none", deep=.6, sill=False)
    big_ = kind != "scout"
    w = 4.5 if big_ else 4.0
    first = mass(s, st, -w, w, -w, w, 7.4, roof="flat", wall=st.fort, tint=st.fort_tint, base=(st.fort, shade_of(st.fort_tint, .84), 1.8), batter=.30, parapet=.1, quoins=False, S=[door(st, 0, 1.9, 3.4), slit(-2.4, 5.2), slit(2.4, 5.2)], E=[slit(0, 4.4)], N=[slit(0, 4.4)], W=[slit(0, 4.4)])
    q = w - .5
    top = body(s, st, -q, q, -q, q, 6.6 if big_ else 8.6, first, floors=(), parapet=1.0, crown="round", S=[pane(st, -1.6, 2.2, .8, 1.2), pane(st, 1.6, 2.2, .8, 1.2)], N=[slit(0, 2.4)], E=[slit(-1.4, 2.4), slit(1.4, 2.4)], W=[slit(-1.4, 2.4), slit(1.4, 2.4)])
    band(s, -q, q, -q, q, first + .5, .8, "lotus", BLUE, .05), band(s, -q, q, -q, q, top - 1.3, .8, "waves", RED, .05)
    if s.detail < 2:                                 # brackets under the crown
        s.use("fixed", st.stone)
        for a in range(4):
            with s.here(0, 0, 0, 90 * a):
                for i in range(6):
                    c = -q + .5 + (2 * q - 1) * i / 5
                    s.block(c - .16, c + .16, -q - .34, -q, top - .4, top + .02, "stone", "BNESW")
    if big_:
        with s.here(0, 0, top + .05, 0, .8 if kind == "bolt" else .9): h.machine(s, kind)
        for x in (-q + 1, q - 1):
            with s.at(x, q - 1, 0, top): t.boulders(s, 5, .22, .4) if kind == "artillery" else t.vases(s, 3, .6, .3, forms=("amphora",))
        colours(s, st, q - .8, q - .8, top + .6, 6.0, (3.0, 1.8), garrison=(-q + .8, q - .8, top + .6, 6.0))
    else:
        s.use("fixed", st.wood)
        for x in (-2.4, 2.4):
            for y in (-2.4, 2.4):
                s.pole(vec(x, y, top), vec(x, y, top + 3.4), .17, .15)
        s.use("fixed", st.roof_tint), s.hip_roof(-2.6, 2.6, -2.6, 2.6, top + 3.4, 2.0, "tiles", .8, wood=st.wood)
        with s.at(0, 0, 0, top, .8): t.brazier(s, 1.2)
        colours(s, st, 0, 0, top + 5.2, 4.4, (3.0, 1.8), garrison=(-q + .6, q - .6, top + .6, 6.0))
    if s.detail < 2:
        with s.at(3.4, -5.3, 20, .1): t.vases(s, 3, 1.0, .3)
        greenery(s, 4.9, 2.6, 1.1, 26, .4), greenery(s, -4.9, -1.0, 1.1, 26, .4)
        shields_on(s, st, [(-2.4, -w + .1, 3.0, 0), (2.4, -w + .1, 3.0, 0)], .85)
    for a in (0, 90, 180, 270):
        with s.here(0, 0, 0, a): drape(s, 0, -q - .06, top - 1.5, w=1.6, h=3.6, emblem=st.emblem)


def fortress(s, st):
    """The citadel: double walls with round teeth, corner towers with tiled caps, a keep of four storeys."""
    floor(s, -14.8, 14.8, -15.8, 15.8, *st.floor)
    def caps(w, high):
        s.use("fixed", st.wood)
        for a in (-1, 1):
            for b in (-1, 1):
                s.pole(vec(a * (w - .6), b * (w - .6), high), vec(a * (w - .6), b * (w - .6), high + 3.0), .2, .18)
        s.use("fixed", st.roof_tint), s.hip_roof(-w + .4, w - .4, -w + .4, w - .4, high + 3.0, 2.2, "tiles", .8, wood=st.wood)
    f = st.but(frieze="lotus")
    g.fort_ring(s, f, 13.4, 13.8, walk=9.4, tower=3.0, high=14.6, gate_w=2.5, gate_h=6.8, gate_top=12.4, roofs=None, base=2.6, arch=True, batter=.3)
    for x in (-1, 1):
        for y in (-1, 1):                            # white storeys upon the towers
            with s.here(x * (13.4 - 2.16), y * (13.8 - 1.8)):
                z = body(s, st, -2.1, 2.1, -2.1, 2.1, 3.6, 14.6, S=[pane(st, 0, 1.3)], N=[pane(st, 0, 1.3)], E=[pane(st, 0, 1.3)], W=[pane(st, 0, 1.3)], parapet=.2, stones=False)
                s.use("fixed", st.roof_tint), s.hip_roof(-2.1, 2.1, -2.1, 2.1, z + .2, 2.0, "tiles", .7, wood=st.wood)
    first = body(s, st, -7.0, 7.0, -1.6, 9.4, 9.0, floors=(4.6,), crown="round", S=[door(st, 0, 2.4, 4.0)] + panes(st, 5, 10.8, 6.2), N=panes(st, 5, 10.8, 6.2), E=panes(st, 4, 8, 6.2) + panes(st, 3, 6, 2.2), W=panes(st, 4, 8, 6.2) + panes(st, 3, 6, 2.2))
    second = body(s, st, -4.8, 4.8, .6, 8.4, 8.0, first, floors=(4.0,), crown="round", S=[door(st, 0, 1.7, 3.0, .05, steps=0), pane(st, -2.8, 1.5), pane(st, 2.8, 1.5)] + panes(st, 4, 7, 5.4), N=panes(st, 3, 6, 1.5) + panes(st, 4, 7, 5.4), E=panes(st, 3, 5.4, 1.5) + panes(st, 3, 5.4, 5.4), W=panes(st, 3, 5.4, 1.5) + panes(st, 3, 5.4, 5.4))
    band(s, -4.8, 4.8, .6, 8.4, second - 1.4, .8, "waves", RED, .05), band(s, -7.0, 7.0, -1.6, 9.4, first - 1.4, .8, "lotus", BLUE, .05)
    terrace(s, st, 0, 4.4, second, 5.6, 4.6, "cloth")
    portico(s, st, -4.0, 4.0, -4.0, -1.6, 4.4, 4, r=.32, side=None, rise=.8)
    for k in (-1, 1):
        a, b = sorted((k * 11.0, k * 7.0))
        low = body(s, st, a, b, 3.6, 11.2, 4.6, skip="W" if k > 0 else "E", S=[door(st, 0, 1.8, 3.3)], N=[pane(st, 0, 2.2)])
        drape(s, k * 2.6, -1.66, 8.0, w=1.4, h=3.4, emblem=st.emblem)
        holy_pillar(s, k * 5.4, -5.6, 7.4, .46)
        palm(s, k * 9.4, 1.6, 8.8)
        if s.detail < 2:
            with s.at(k * 9.6, -6.0, -90 * k, .1): t.spear_rack(s, 2.8, 9, 3, (24, 27, 24))
            with s.at(k * 4.2, -8.4, 0, .1): t.dummy(s)
            with s.at(k * 2.9, -15.5, 0, 2.6, .9): t.torch(s, 1.6)
            with s.at(k * 9.6, -1.6, 0, .1): t.vases(s, 4, 1.2, .5) if k > 0 else t.sacks(s, 5)
            with s.at(k * 9.0, 7.0, 0, low, .8): t.sacks(s, 4) if k > 0 else t.barrel(s)
            greenery(s, k * 14.0, 3, 1.4, 30, .3), greenery(s, k * 6.4, -15.6, 1.2)
    colours(s, st, -3.8, 7.4, second + .6, 6.6, (4.2, 2.4), garrison=(3.8, 7.4, second + .6, 6.4))


# The harbour ------------------------------------------------------------------------------------------------------------------------------------------------------------

def shed(s, st, w, long, high, z, boat=True, columns=True, paint="player"):
    """One berth: two columns in front, a roof, a slip that runs into the water; its front lies at y = 0."""
    for k in (-1, 1):
        if columns:
            s.column(vec(k * w / 2, .5, z), high, .36, "ionic", st.column, second=st.more["capital"])
        s.use("fixed", st.wall_tint), s.block(k * w / 2 - .28, k * w / 2 + .28, 1.6, long, z - .3, z + high, "plaster")
    s.use("fixed", st.stone), s.block(-w / 2 - .4, w / 2 + .4, .05, .95, z + high, z + high + .7, "stone", "TBNESW", bevel=.05)
    if s.detail < 2:
        s.use("fixed", BLUE), s.quad(vec(-w / 2 - .3, .03, z + high + .1), vec(w / 2 + .3, .03, z + high + .1), vec(w / 2 + .3, .03, z + high + .6), vec(-w / 2 - .3, .03, z + high + .6), "waves", max(1, round(w / 2.4)), 1)
    s.use("fixed", st.roof_tint), s.gable_roof(-w / 2, w / 2, .1, long, z + high + .7, w * .24, "y", "tiles", .3, .4, "plaster", st.wall_tint, st.wood)
    s.use("fixed", st.wood)
    if s.detail < 2:
        for i in range(5):                           # sleepers of the slip
            y = .6 + (long - 1.2) * i / 4
            s.bar(vec(-w * .34, y, z - .1 + .10 * i / 4), vec(w * .34, y, z - .1 + .10 * i / 4), .3, .3, "wood", up=Z)
    if boat:
        with s.here(0, long * .46, z + .15, 0, long / 6.2): t.boat(s, 5.4, 1.25, (.58, .40, .25), paint, oars=False, swim=False)


def dock(s, st, w=34.0, d=23.0):
    """The merchants' harbour: a customs house with a light, berths, a crane, round ships."""
    x, y, z = w / 2, d / 2, 1.6
    s.use("fixed", shade_of(st.stone, .92)), s.block(-x + .4, x - .4, -1.0, y - .3, -5, z, "ashlar", cap_strip="paving", bevel=.08)
    s.use("fixed", st.stone), s.block(-x + .1, x - .1, -1.5, -.5, -5, z + .12, "stone", bevel=.06, split=5)
    big.pier(s, -x + 2.0, -x + 5.8, -y + .4, -1.2, z), big.pier(s, -1.8, 1.8, -y + .4, -1.2, z), big.pier(s, x - 6.0, x - 2.4, -y + .4, -1.2, z)
    with s.here(0, 0, z):
        top = body(s, st, -x + 1.0, -x + 11.4, 2.4, y - .8, 7.8, floors=(4.2,), crown="round", S=[gate(st, -2.6, 2.8, 3.8, frame="stone", thick=.3), door(st, 2.4, 1.8, 3.3, .05, steps=0)] + panes(st, 4, 7.6, 5.4), N=panes(st, 4, 7.6, 5.4), E=panes(st, 2, 4, 5.4), W=panes(st, 3, 5.4, 5.4) + panes(st, 2, 4, 1.9))
        light = body(s, st, -x + 7.0, -x + 11.0, 5.6, 9.6, 5.4, top, crown="round", stones=False, S=[pane(st, 0, 2.0)], N=[pane(st, 0, 2.0)], E=[pane(st, 0, 2.0)], W=[pane(st, 0, 2.0)])
        with s.at(-x + 9.0, 7.6, 0, light, 1.1): t.brazier(s, 1.2)
        terrace(s, st, -x + 4.0, 6.4, top, 4.6, 5.0, "cloth")
    for i in range(3):
        with s.here(-x + 14.6 + i * 5.2, 1.2, 0): shed(s, st, 5.2, y - 2.2, 4.8, z, boat=i != 1, paint="player" if i else (.24, .44, .60))
    with s.at(-1.0 + 14.4, 1.0, 0, z): t.vases(s, 5, 1.6, .5, forms=("amphora",)) if s.detail < 2 else None
    with s.here(-7.0, -6.8, .15, 5, 1.6): t.boat(s, 5.6, 1.9)
    with s.here(6.4, -6.6, .15, -6, 1.5): t.boat(s, 5.0, 1.7, (.40, .30, .22), (.24, .44, .60))
    with s.at(-4.4, .2, 180, z, .95): t.crane(s, 6.4, 3.2, st.wood)
    if s.detail < 2:
        with s.at(-x + 2.4, .8, 90, z): t.fish_rack(s, 2.2, 1.7)
        with s.at(-8.4, 1.0, 5, z): t.vases(s, 9, 2.6, 1.0, forms=("amphora", "amphora", "pithos"))
        with s.at(-11.6, .8, 0, z): t.sacks(s, 6)
        with s.at(x - 4.2, -y + 2.2, 0, z): t.crate(s, content="fish")
        with s.at(x - 1.6, 4.0, 90, z): t.net(s)
        with s.at(x - 1.6, 8.0, 0, z): t.bale(s, tint=(.52, .20, .42))
        with s.at(.6, -6.0, 0, z): t.barrel(s)
        with s.at(-.6, -8.6, 8, z): t.crate(s, content="figs")
        with s.at(-x + 3.6, -6.0, 0, z): t.basket(s, content="fish")
        for xx in (-13, -5, 5, 9.4, 15):
            with s.at(xx, -.9, 0, z): t.bollard(s)
        with s.at(3.4, .2, 0, z): t.anchor_(s)
    with s.here(0, 0, z): palm(s, x - 1.4, 10.0, 9.6), palm(s, -x + 13.0, 10.2, 8.8)
    with s.here(0, 0, z): drape(s, -x + 3.0, 2.34, 7.0, w=1.2, h=3.0, emblem=st.emblem), drape(s, -x + 9.4, 2.34, 7.0, w=1.2, h=3.0, emblem=st.emblem)
    for q in (-x + 2.4, x - 2.8):
        s.flag(vec(q, -y + 1.0, z), 7.8, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12)
    colours(s, st, -x + 1.8, y - 1.6, z + top + .6, 5.6, (3.2, 1.9), garrison=(-x + 8.0, 9.0, z + light + .4, 5.4))


def cothon(s, st):
    """The round harbour of the fleet: berths behind Ionic columns all around, the admiral's tower on the island, a channel to the sea."""
    cy, r0, r1, z = 5.6, 13.6, 20.6, 1.7
    k = s.segments(64, 36, 20)
    gap = math.radians(26)
    arc = [-math.pi / 2 + gap + (2 * math.pi - 2 * gap) * i / k for i in range(k + 1)]
    with s.here(0, cy):
        # own water, so that the basin is full wherever the harbour stands
        s.use("fixed", (.16, .40, .46))
        ring = [vec(math.cos(2 * math.pi * i / 40) * (r0 + .6), math.sin(2 * math.pi * i / 40) * (r0 + .6), .32) for i in range(40)]
        s.poly(ring, "water")
        s.poly([vec(-5.6, -28, .26), vec(5.6, -28, .26), vec(5.6, -r0 + 2, .26), vec(-5.6, -r0 + 2, .26)], "water")
        for (r, up, strip, tint) in ((r0, 1, "ashlar", st.stone), (r1 + .3, -1, "ashlar", st.fort_tint)):
            s.use("fixed", tint)
            for a, b in zip(arc, arc[1:]):
                p, q = vec(math.cos(a), math.sin(a), 0) * r, vec(math.cos(b), math.sin(b), 0) * r
                if up > 0:
                    s.quad(q - Z * 4, p - Z * 4, p + Z * z, q + Z * z, strip)
                else:
                    s.quad(p - Z * 4, q - Z * 4, q + Z * 9.4, p + Z * 9.4, strip)
        s.use("fixed", st.floor[1])
        for a, b in zip(arc, arc[1:]):
            p, q = vec(math.cos(a), math.sin(a), 0), vec(math.cos(b), math.sin(b), 0)
            s.quad(p * r0 + Z * z, p * (r1 + .3) + Z * z, q * (r1 + .3) + Z * z, q * r0 + Z * z, "paving", 2, 1)
            s.use("fixed", st.wall_tint), s.quad(q * (r1 - .2) + Z * z, p * (r1 - .2) + Z * z, p * (r1 - .2) + Z * 9.4, q * (r1 - .2) + Z * 9.4, "plaster"), s.quad(p * (r1 - .2) + Z * 9.4, p * (r1 + .3) + Z * 9.4, q * (r1 + .3) + Z * 9.4, q * (r1 - .2) + Z * 9.4, "stone")
            s.merlons((p * (r1 + .1))[:2], (q * (r1 + .1))[:2], 9.4, "round", 1.0, 1.2, .7, .4, st.fort, st.fort_tint) if s.detail < 2 else None
            s.use("fixed", st.floor[1])
        # the berths
        m = 13
        w = 2 * (r0 + .5) * math.sin(math.radians(270 / m) / 2) * 1.0
        for i in range(m):
            with s.here(0, 0, 0, -135 + 270 * (i + .5) / m):
                with s.here(0, r0 + .5): shed(s, st, w - .1, 6.4, 4.4, z, boat=i % 3 != 1 and (s.detail < 2 or i % 2 == 0), paint="player" if i % 2 else (.24, .44, .60))
        # the island with the tower
        s.use("fixed", st.stone), s.lathe(vec(0, 0, 0), [(6.2, -4), (6.2, z - .1), (6.3, z), (5.9, z + .05)], "ashlar", s.segments(24, 14, 8))
        s.use("fixed", st.floor[1]), s.lathe(vec(0, 0, z), [(5.95, .04), (.05, .04)], "paving", s.segments(24, 14, 8))
        big.ring(s, st, 4.9, 12 if s.detail < 2 else 8, 4.6, z, .34)
        s.use("fixed", st.wall_tint), s.lathe(vec(0, 0, z), [(3.6, 0), (3.5, 5.6), (3.7, 5.7), (3.7, 6.1), (3.0, 6.12), (2.9, 11.0), (3.2, 11.3), (3.2, 12.2), (2.8, 12.2), (2.8, 11.4), (.1, 11.4)], "plaster", s.segments(20, 12, 8))
        s.use("fixed", BLUE), s.lathe(vec(0, 0, z), [(3.02, 9.7), (3.0, 10.5)], "waves", s.segments(20, 12, 8))
        for a in range(4):
            with s.here(0, 0, z, 90 * a):
                s.use("fixed", st.wood), s.picture(vec(-.8, -3.62, .05), vec(.8, -3.62, .05), vec(.8, -3.58, 3.0), vec(-.8, -3.58, 3.0), "doors", 3)
                for q in (-.9, .9):
                    s.use("fixed", (1, 1, 1)), s.picture(vec(q - .4, -3.02, 7.4), vec(q + .4, -3.02, 7.4), vec(q + .4, -2.99, 8.6), vec(q - .4, -2.99, 8.6), "windows", 3)
        for i in range(10 if s.detail < 2 else 0):
            a = 2 * math.pi * i / 10
            with s.here(0, 0, 0, math.degrees(a)): s.use("fixed", st.wall_tint), s.block(-.5, .5, -3.24, -2.84, z + 12.1, z + 13.2, "plaster")
        with s.at(0, 0, 0, z + 11.5, 1.3): t.brazier(s, 1.6)
        with s.here(-3.2, -7.6, .3, 70, 1.3): t.boat(s, 5.4, 1.4, (.58, .40, .25))
        with s.here(8.6, 5.6, .3, 40, 1.35): t.boat(s, 5.4, 1.4, (.50, .36, .24), (.24, .44, .60))
        with s.here(0, 0, 0, 0): drape(s, 0, -3.1, z + 10.8, w=1.5, h=3.6, emblem=st.emblem), drape(s, 0, 3.1, z + 10.8, 180, 1.5, 3.6, st.emblem)
        colours(s, st, 0, .1, z + 12.0, 8.0, (4.0, 2.4))
    # two towers guard the channel, a chain between them
    for q in (-1, 1):
        with s.here(q * 9.4, -13.2):
            s.use("fixed", st.stone), s.block(-3.6, 3.6, -9.6, 3.6, -5, z, "ashlar", cap_strip="paving", bevel=.08)
            top = mass(s, st, -3.2, 3.2, -3.2, 3.2, 11.0, z, roof="flat", wall=st.fort, tint=st.fort_tint, base=(st.fort, shade_of(st.fort_tint, .84), 1.8), batter=.25, parapet=1.0, merlon="round", quoins=False, S=[door(st, 0, 1.8, 3.3, .05, steps=0), window(st, 0, 7.0, .8, 1.3)], E=[window(st, 0, 7.0, .8, 1.3)], W=[window(st, 0, 7.0, .8, 1.3)], N=[window(st, 0, 7.0, .8, 1.3)])
            band(s, -2.95, 2.95, -2.95, 2.95, top - 1.2, .8, "waves", RED, .06)
            drape(s, 0, -3.1, z + 9.6, w=1.8, h=4.2, emblem=st.emblem)
            colours(s, st, 0, 0, top + .4, 6.6, (3.4, 2.0), garrison=(1.8, 1.8, top + .4, 6.0))
            if s.detail < 2:
                with s.at(q * 1.4, -6.4, 0, z): t.vases(s, 5, 1.6, .6, forms=("amphora",))
                with s.at(-q * 1.6, -8.4, 0, z): t.bollard(s)
                with s.at(q * 1.8, -8.2, 20, z): t.crate(s)
                greenery(s, q * 3.2, 1.0, 1.2, 26, .3)
            palm(s, q * 2.4, -5.0, 9.0)
        big.pier(s, *sorted((q * 6.2, q * 9.4)), -28.8, -22.6, z)


# Temples ---------------------------------------------------------------------------------------------------------------------------------------------------------------

def temple(s, st, w=19.0, d=32.0):
    """The temple of Eshmun: up a high stair, between two bronze pillars, into an open court before the holy of holies."""
    x, y = w / 2, d / 2
    floor(s, -x, x, -y, y, *st.floor)
    z = 3.0
    s.use("fixed", st.stone), s.block(-x + .5, x - .5, -y + 6.4, y - .4, -1, z, "ashlar", cap_strip="paving", bevel=.10)
    n.moulding(s, -x + .5, x - .5, -y + 6.4, y - .4, [(0, z - .5), (.22, z - .3), (.22, z), (0, z)])
    s.steps(-4.4, 4.4, -y + .8, -y + 6.4, 0, z, "S", "stone", 1.0)
    with s.here(0, 0, z):
        wall = st.but(wall="ashlar_fine", wall_tint=MARBLE, quoins=())
        for k in (-1, 1):                            # the walls of the court and two low towers in front
            a, b = sorted((k * (x - 1.0), k * (x - 4.8)))
            top = mass(s, wall, a, b, -y + 6.8, -y + 10.4, 10.4, roof="flat", parapet=1.0, merlon="steps", base=False, batter=.2, S=[window(st, 0, 5.6, 1.0, 1.6)], N=[window(st, 0, 5.6, 1.0, 1.6)])
            n.cavetto(s, a + .2, b - .2, -y + 7.0, -y + 10.2, 9.4, 1.0, st.stone, (BLUE, RED, BLUE))
            drape(s, k * (x - 2.9), -y + 6.86, 8.8, w=1.7, h=4.8, emblem=st.emblem)
            s.use("fixed", MARBLE)
            s.block(*sorted((k * (x - 1.0), k * (x - 1.8))), -y + 10.4, 2.0, -.2, 5.4, "ashlar_fine", cap_strip="stone")
            s.merlons((k * (x - 1.4), -y + 10.4)[::1], (k * (x - 1.4), 2.0), 5.4, "steps", 1.0, .9, .8, .4, "ashlar_fine", MARBLE)
            for i in range(4):                       # a walk of columns on both sides of the court
                s.column(vec(k * (x - 3.6), -y + 11.6 + i * 2.35, .05), 4.3, .32, "ionic", st.column, second=st.more["capital"])
            s.use("fixed", st.stone), s.block(*sorted((k * (x - 1.2), k * (x - 4.0))), -y + 10.6, 2.0, 4.35, 4.9, "stone", "TBNESW")
            holy_pillar(s, k * 3.0, -y + 7.8, 10.6, .58)
        # the house of the god
        mass(s, wall, -x + 2.0, x - 2.0, 2.0, y - 1.0, 10.0, roof="flat", parapet=1.2, merlon="steps", base=False, S=[dict(door(st, 0, 2.8, 5.6, .5, steps=0), frame="stone", thick=.4)])
        n.cavetto(s, -x + 2.0, x - 2.0, 2.0, y - 1.0, 8.7, 1.3, st.stone, (BLUE, RED, BLUE))
        band(s, -x + 2.0, x - 2.0, 2.0, y - 1.0, 7.3, 1.1, "palmettes", BLUE, .06)
        s.use("fixed", st.stone), s.steps(-3.0, 3.0, .6, 2.0, 0, .5, "S", "stone")
        portico(s, wall.but(roof="tiles"), -5.0, 5.0, -.8, 2.0, 7.0, 4, .5, .48, side=None, roof="gable", rise=1.6, floor_high=0)
        n.winged_sun(s, 0, 1.94, 6.3, 3.4, 1.0)
        high = body(s, wall, -4.2, 4.2, 4.6, y - 1.8, 4.6, 10.0, crown="steps", stones=False, S=panes(st, 3, 5, 1.6), N=panes(st, 3, 5, 1.6), E=panes(st, 2, 4, 1.6), W=panes(st, 2, 4, 1.6))
        with s.here(0, 4.7, high + 1.0, 0, 2.2): palmette(s, 0)
        with s.at(0, -y + 13.4, 0, .05, 1.2): t.altar(s, 1.8, 1.2, 1.2, st.stone)
        if s.detail < 2:
            for k in (-1, 1):
                with s.at(k * 2.6, -.9, 0, .05): t.brazier(s, 1.4)
                with s.at(k * 2.9, -y + 12.4, 0, .05): t.stele(s, 1.6, .7, st.stone)
                with s.at(k * 5.0, -y + 12.0, 0, .05, .8): t.pot(s, 1.2, blossom=.5)
        colours(s, st, -3.4, y - 2.6, high + .6, 6.0, (3.6, 2.1), garrison=(3.4, y - 2.6, high + .6, 5.8))
    for k in (-1, 1):
        with s.here(k * (x - 2.6), -y + 3.4, .1, 0, 1.0): t.pedestal(s, 1.8, 2.8, 1.5, st.stone)
        with s.here(k * (x - 2.6), -y + 3.4, 1.6, 0, .9): t.animal(s, "lion", .9, (.80, .62, .34), "bronze")
        big.cypress(s, k * (x - .8), -y + 5.0, 8.0, .7)
        if s.detail < 2:
            greenery(s, k * (x - .1), 0, 1.3, 30, .5), greenery(s, k * (x - .1), 9, 1.2, 28, .5)


def tophet(s, st):
    """The holy field of Tanit: rows of carved stones and urns under old olive trees, a small chapel, an altar with fire."""
    x, y = 11.8, 12.8
    floor(s, -x, x, -y, y, "earth", (.78, .68, .50))
    enclosure(s, st, [(2.4, -y + .4), (x - .4, -y + .4), (x - .4, y - .4), (-x + .4, y - .4), (-x + .4, -y + .4), (-2.4, -y + .4)], 3.2, .7, coping="stone")
    for k in (-1, 1):
        holy_pillar(s, k * 2.7, -y + .4, 5.4, .42, st.stone, "stone", fire=True)
    s.use("fixed", st.floor[1]), s.poly([vec(-1.6, -y, .13), vec(1.6, -y, .13), vec(1.6, 5.6, .13), vec(-1.6, 5.6, .13)], "paving")
    # the chapel
    s.use("fixed", st.stone), s.block(-5.2, 5.2, 5.0, y - 1.2, -1, 1.0, "ashlar_fine", cap_strip="paving", bevel=.06), s.steps(-2.0, 2.0, 3.8, 5.0, 0, 1.0, "S", "stone")
    wall = st.but(wall="ashlar_fine", wall_tint=MARBLE, quoins=())
    mass(s, wall, -4.6, 4.6, 7.2, y - 1.6, 6.0, 1.0, roof="flat", parapet=.8, merlon="steps", base=False, S=[dict(door(st, 0, 2.0, 3.9, .05, steps=0), frame="stone", thick=.3)])
    n.cavetto(s, -4.6, 4.6, 7.2, y - 1.6, 6.0, 1.0, st.stone, (BLUE, RED, BLUE))
    for q in (-3.8, -1.5, 1.5, 3.8):
        s.column(vec(q, 5.8, 1.0), 4.6, .32, "ionic", st.column, second=st.more["capital"])
    s.use("fixed", st.stone), s.block(-4.5, 4.5, 5.3, 7.4, 5.6, 6.2, "stone", "TBNESW")
    n.winged_sun(s, 0, 7.12, 5.05, 2.6, .8)
    with s.here(0, 5.4, 6.2, 0, 1.6): palmette(s, 0)
    with s.at(0, .6, 0, .1, 1.3): t.altar(s, 1.8, 1.8, 1.3, st.stone)
    for i in range(6 if s.detail < 2 else 4):        # the stones
        for j in range(4):
            for k in (-1, 1):
                a, b = k * (3.6 + j * 2.0) + s.chance(-.3, .3), -y + 3.4 + i * (2.5 if s.detail < 2 else 3.8) + s.chance(-.35, .35)
                if b > 3.4 and abs(a) < 6 or b > 5:
                    continue
                with s.here(a, b, 0, s.chance(-9, 9), 1.0):
                    q = s.chance(1.5, 2.6)
                    tint = shade_of(st.stone, s.chance(.84, 1.08))
                    s.use("fixed", tint), s.block(-.42, .42, -.17, .17, -.4, q, "stone", taper=.03, bevel=.03)
                    s.poly([vec(-.40, -.15, q), vec(.40, -.15, q), vec(0, -.12, q + .55)], "stone"), s.poly([vec(.40, .15, q), vec(-.40, .15, q), vec(0, .12, q + .55)], "stone"), s.quad(vec(.40, -.15, q), vec(.40, .15, q), vec(0, .12, q + .55), vec(0, -.12, q + .55), "stone"), s.quad(vec(-.40, .15, q), vec(-.40, -.15, q), vec(0, -.12, q + .55), vec(0, .12, q + .55), "stone")
                    if s.detail == 0:
                        with s.here(0, -.16, q * .45, 0, .42): palmette(s, 0, 1.0, (.62, .24, .18) if (i + j) % 2 else (.24, .40, .54))
                    if s.detail < 2 and (i * 3 + j) % 3 == 0:
                        with s.at(.8, -.2, 0, 0, .7): t.vase(s, "jar", .8, t.TERRA)
    big.olive(s, -8.6, 7.6, 6.4, 2.6), big.olive(s, 8.8, 8.0, 6.0, 2.4), big.cypress(s, -6.8, 10.8, 9.0, .8), big.cypress(s, 6.8, 10.8, 9.4, .8)
    if s.detail < 2:
        greenery(s, x, 2, 1.3, 30, .5), greenery(s, -x, -3, 1.3, 30, .5), greenery(s, -5.0, -y + .8, 1.0, 24, .6)
    drape(s, -3.4, 7.14, 5.8, w=1.0, h=3.0, emblem=st.emblem), drape(s, 3.4, 7.14, 5.8, w=1.0, h=3.0, emblem=st.emblem)
    for k in (-1, 1):
        s.flag(vec(k * 5.6, -y + .2, 0), 8.4, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.11)
    colours(s, st, -3.6, y - 2.4, 7.4, 5.0, (3.0, 1.8), garrison=(3.6, y - 2.4, 7.4, 5.0))


# The guests -------------------------------------------------------------------------------------------------------------------------------------------------------------------

def embassy(s, st):
    """Where the envoys of Numidia and Libya are received: a hall with two storeys of columns, tents and camels' gear in the yard."""
    floor(s, -13.8, 13.8, -13.8, 13.8, *st.floor)
    top = body(s, st, -11.0, 11.0, 3.4, 13.4, 6.0, parapet=.2, S=[door(st, 0, 2.6, 4.4)] + [pane(st, c, 2.2, 1.1, 1.6) for c in (-8.4, -5.2, 5.2, 8.4)], N=panes(st, 6, 18, 2.4), E=panes(st, 3, 6.4, 2.4), W=panes(st, 3, 6.4, 2.4))
    up = body(s, st, -8.0, 8.0, 5.4, 13.0, 5.4, top, crown="round", S=[door(st, 0, 1.8, 3.3, .05, steps=0)] + [pane(st, c, 1.6, 1.0, 1.5) for c in (-5.6, -3, 3, 5.6)], N=panes(st, 5, 12, 1.7), E=panes(st, 2, 4, 1.7), W=panes(st, 2, 4, 1.7))
    for i in range(8):                               # the porch
        s.column(vec(-9.8 + 2.8 * i, 1.2, .1), 5.6, .40, "ionic", st.column, second=st.more["capital"])
    s.beam_course((-10.4, 1.2), (10.4, 1.2), 5.7, .9, g.beams(st, .7))
    s.use("fixed", st.wall_tint), s.block(-10.8, 10.8, .7, 3.5, 6.2 + .2, 6.8, "plaster", "TBNESW", cap_strip="clay")
    s.merlons((-10.8, .9), (10.8, .9), 6.8, "steps", 1.0, .9, .9, .35, "plaster", st.wall_tint)
    band(s, -8.0, 8.0, 5.4, 13.0, up - 1.3, .8, "palmettes", BLUE, .05)
    terrace(s, st, -9.4, 9.4, top, 2.4, 5.0, "blue"), terrace(s, st, 9.4, 9.4, top, 2.4, 5.0, "vine"), terrace(s, st, 3.4, 9.2, up, 6.0, 4.6, "cloth")
    for k in (-1, 1):
        enclosure(s, st, [(-13.4, 3.4), (-13.4, -13.4), (-3.0, -13.4)] if k < 0 else [(3.0, -13.4), (13.4, -13.4), (13.4, 3.4)], 2.4, coping="stone")
        s.use("fixed", st.stone), s.block(k * 3.0 - .7, k * 3.0 + .7, -14.0, -12.6, -1, 4.0, "ashlar_fine", bevel=.06)
        with s.here(k * 3.0, -13.3, 4.0, 0, .8): t.animal(s, "horse", .8, (.80, .62, .34), "bronze")
        palm(s, k * 11.6, 1.0, 10.4), palm(s, k * 4.8, -2.4, 8.6)
        drape(s, k * 3.4, 3.34, 5.4, w=1.4, h=3.2, emblem=st.emblem), drape(s, k * 10.0, 3.34, 5.4, w=1.2, h=3.2, emblem=st.emblem)
    with s.at(-8.4, -7.6, 60, .1, 1.1): t.tent(s, 3.4, 4.2, 2.6, (.78, .60, .40))
    with s.at(8.6, -7.8, -60, .1, 1.1): t.tent(s, 3.2, 4.0, 2.5, (.86, .78, .62), (.24, .44, .60))
    with s.here(0, -6.0, .1): t.pedestal(s, 2.6, 3.8, 1.8, st.stone)
    with s.here(0, -6.0, 1.9, 0, .8): t.rider(s, 1.05, .1)
    if s.detail < 2:
        with s.at(-4.4, -10.4, 0, .1): t.campfire(s, .7, kettle=True)
        with s.at(5.0, -10.6, 0, .1): t.spear_rack(s, 2.2, 8, 3, (37, 24, 27))
        with s.at(-11.6, -3.4, 90, .1): t.hay(s, 1.4, .9, .7)
        with s.at(11.6, -3.6, 90, .1): t.trough(s, 2.0, .7, .5, st.stone)
        with s.at(-5.0, -5.4, 20, .1): t.rug(s, 1.3, 2.0, (.60, .22, .16))
        with s.at(4.8, -5.2, 0, .1): t.vases(s, 5, 1.6, .5)
        greenery(s, 13.7, -6, 1.4, 30, .5), greenery(s, -13.7, 6, 1.4, 30, .5)
    colours(s, st, -7.0, 12.0, up + .6, 5.8, (3.4, 2.0), garrison=(7.0, 12.0, up + .6, 5.6))


def yard(s, st, x, y, gap=2.0, high=2.2):
    """The white wall of Carthage around the house of the guests."""
    enclosure(s, st, [(gap, -y), (x, -y), (x, y), (-x, y), (-x, -y), (-gap, -y)], high, .5, coping="stone")
    for k in (-1, 1):
        s.use("fixed", st.stone), s.block(k * gap - .45, k * gap + .45, -y - .45, -y + .45, -1, high + 1.1, "stone", bevel=.05), s.ball(vec(k * gap, -y, high + 1.4), .4, "stone")


def embassy_celtic(s, st):
    """Celts among white walls: a timbered hall under thatch, a round store, oxen skulls and long shields."""
    floor(s, -7.8, 7.8, -6.4, 6.4, "earth", (.66, .58, .40))
    yard(s, st, 7.5, 6.1)
    c = Style(wall="daub", wall_tint=(.88, .80, .64), base="rubble", base_tint=(.62, .58, .52), base_high=.7, stone=(.66, .62, .55), roof="thatch", roof_tint=(.78, .66, .42), pitch=.95, over=1.0, thick=.6, wood=(.40, .28, .18), door=("doors", 0), door_paint=None, window=("windows", 0), frame="wood", frieze=None, order="wood", emblem=14)
    mass(s, c, -6.8, 2.6, .2, 5.6, 3.6, axis="x", S=[door(c, -1.2, 1.9, 3.0), window(c, -3.4, 1.6, .8, .9), window(c, 1.6, 1.6, .8, .9)], N=[window(c, 0, 1.6, .8, .9)])
    g.framework(s, -6.8, 2.6, .2, 5.6, .7, 3.6, c.wood, .15)
    huts.hut(s, c, 1.9, 2.4, 2.6, x=5.0, y=3.4, turn=0, over=.7)
    if s.detail < 2:
        with s.at(4.6, -3.0, 0, .1): t.campfire(s, .7, kettle=True)
        with s.at(-5.4, -3.4, 0, .1): t.firewood(s, 1.8, 5, tint=(.56, .42, .28))
        with s.at(.8, -.7, 0, .1, .9): t.barrel(s)
        with s.at(-1.0, -4.2, 0, .1): t.bench(s, 1.6)
        with s.at(1.4, -4.0, 0, .1, .9): t.barrel(s, lying=True)
        for i, x in enumerate((-5.6, -.6, 1.9)):
            with s.here(x, .06, 2.4): t.oblong(s, (14, 18, 13)[i], .9, 1.7)
        with s.at(6.4, -.2, 0, .1): t.sacks(s, 3)
        greenery(s, -7.5, 0, 1.2, 28, .2)
    t.palisade(s, (-6.9, -1.2), (-6.9, .4), 2.4, .16) if s.detail < 2 else None
    drape(s, -4.3, .1, 3.5, w=1.0, h=2.0, emblem=14)
    colours(s, st, -2.0, -6.1, 3.3, 5.0, (2.6, 1.6), garrison=(2.0, -6.1, 3.3, 5.0))


def embassy_iberian(s, st):
    """Iberians: walls of field stones, a round tower, a court with an oven."""
    floor(s, -7.8, 7.8, -7.8, 7.8, "earth", (.80, .66, .46))
    yard(s, st, 7.5, 7.5)
    c = Style(wall="drywall", wall_tint=(.82, .70, .54), base="rubble", base_tint=(.70, .58, .44), base_high=.9, stone=(.78, .66, .50), roof="tiles", roof_tint=(.74, .42, .28), pitch=.30, over=.5, wood=(.44, .30, .19), door=("doors", 0), door_paint=(.70, .44, .30), window=("windows", 1), frame="wood", frieze=None, order="wood", merlon="square", flat=("daub", (.80, .64, .44)), emblem=37)
    mass(s, c, -7.0, 3.0, 1.0, 7.0, 4.4, axis="x", roof="gable", S=[door(c, 1.2, 1.8, 3.2), window(c, -2.4, 1.8, .9, 1.1)], N=[window(c, 0, 1.8, .9, 1.1)])
    k = s.segments(20, 12, 8)
    with s.here(4.8, 4.8):
        s.use("fixed", c.wall_tint), s.lathe(vec(0, 0, 0), [(2.6, -1), (2.35, 8.4), (2.6, 8.5), (2.6, 9.4), (2.2, 9.4), (2.2, 8.7), (.1, 8.7)], "drywall", k)
        s.use("fixed", (1, 1, 1)), s.picture(vec(-.75, -2.60, .05), vec(.75, -2.60, .05), vec(.75, -2.55, 3.0), vec(-.75, -2.55, 3.0), "doors", 0)
        for i in range(8 if s.detail < 2 else 0):
            with s.here(0, 0, 0, 45 * i): s.use("fixed", c.wall_tint), s.block(-.5, .5, -2.62, -2.2, 9.3, 10.4, "drywall")
        drape(s, 0, -2.5, 8.2, w=1.2, h=3.2, emblem=37)
        colours(s, st, 0, 0, 8.7, 5.6, (2.8, 1.7), garrison=(-5.8, .4, 5.6, 4.0))
    n.shade_roof(s, -7.0, -2.8, -3.6, .6, 0, 3.0, lean=.3)
    if s.detail < 2:
        with s.at(5.4, -2.6, -90, .1): t.oven(s, .9)
        with s.at(-5.0, -1.6, 0, .1): t.table(s, 1.8, .8, .8)
        with s.at(-1.0, -.2, 0, .1): t.vases(s, 5, 1.6, .5)
        with s.at(2.0, -4.6, 0, .1): t.spear_rack(s, 2.0, 7, 2, (37, 16))
        with s.at(-5.4, -5.6, 0, .1): t.sacks(s, 4)
        for i, x in enumerate((-5.8, -3.4)):
            with s.here(x, .9, 3.0): t.shield(s, "round", (37, 16)[i], r=.8)
        greenery(s, 7.5, 0, 1.2, 28, .5)
    big.olive(s, 5.2, -5.6, 4.8, 1.8)


def embassy_italic(s, st):
    """Italic allies: an atrium house with red socle, tiled roofs and a small tuscan porch."""
    floor(s, -6.4, 6.4, -7.6, 7.6, "paving", (.82, .75, .64))
    c = Style(wall="plaster", wall_tint=(.93, .84, .68), base="plaster", base_tint=(.54, .20, .15), base_high=1.3, stone=(.84, .78, .68), roof="tiles", roof_tint=(.78, .40, .27), pitch=.40, door=("doors", 1), door_paint=(.50, .36, .24), window=("windows", 2), order="tuscan", column=(.92, .87, .78), frieze="waves", frieze_paint=(.60, .24, .17), emblem=15)
    for x0, x1, y0, y1, axis in ((-6.0, 6.0, 3.2, 7.2, "x"), (-6.0, -2.6, -3.0, 3.2, "y"), (2.6, 6.0, -3.0, 3.2, "y")):
        mass(s, c, x0, x1, y0, y1, 4.2, axis=axis, roof="hip" if axis == "x" else "gable", S=[window(c, 0, 1.9)] if axis == "y" else [door(c, 0, 1.8, 3.2)], N=windows(c, 3, 7, 2.0) if axis == "x" else (), W=[window(c, 0, 2.0)] if x0 < -5 else [door(c, 0, 1.6, 3.0)], E=[window(c, 0, 2.0)] if x1 > 5 else [door(c, 0, 1.6, 3.0)])
    portico(s, c, -2.7, 2.7, -5.4, -2.4, 4.4, 4, r=.30, roof="gable", rise=1.3, side=None)
    enclosure(s, st, [(-6.0, -3.0), (-6.0, -7.2), (-1.6, -7.2)], 2.0, coping="stone"), enclosure(s, st, [(1.6, -7.2), (6.0, -7.2), (6.0, -3.0)], 2.0, coping="stone")
    with s.at(0, .6, 0, .05): t.pool(s, 1.6, 1.4, c.stone, rim=.2, high=.3)
    for k in (-1, 1):
        s.use("fixed", st.stone), s.block(k * 1.6 - .4, k * 1.6 + .4, -7.6, -6.8, -1, 3.0, "stone", bevel=.05)
        big.cypress(s, k * 4.9, -6.0, 7.0, .65)
        drape(s, k * 4.3, -3.08, 4.0, w=1.0, h=2.4, emblem=15)
        if s.detail < 2:
            with s.at(k * 3.4, -4.6, 0, .1): t.garden(s, .9, 1.0, 2, blossom=.5)
            with s.at(k * 2.2, -6.4, 0, .1, .8): t.pot(s, .9)
    if s.detail < 2:
        with s.at(0, 2.4, 0, .1): t.vases(s, 4, 1.4, .3)
        with s.at(4.0, -4.0, 0, .1): t.spear_rack(s, 1.4, 5, 1, (15,))
        greenery(s, 6.2, 5, 1.2, 28, .4)
    colours(s, st, -1.6, -7.2, 3.0, 5.2, (2.6, 1.6), garrison=(1.6, -7.2, 3.0, 5.2))


# The heart of the city ----------------------------------------------------------------------------------------------------------------------------------------------------------

def centre(s, st):
    """The house of the Shofets on the Byrsa: stairs, a hall of columns, storeys piled up to a tower, markets below."""
    X0 = 15.8
    floor(s, -X0, X0, -X0, X0, *st.floor)
    # the terrace on which everything stands
    s.use("fixed", st.stone), s.block(-11.4, 11.4, -2.6, 15.4, -1, 2.2, "ashlar", cap_strip="paving", bevel=.08)
    s.steps(-4.0, 4.0, -6.2, -2.6, 0, 2.2, "S", "stone", .9)
    with s.here(0, 0, 2.2):
        first = body(s, st, -11.0, 11.0, 2.6, 15.0, 6.6, crown=None, parapet=.3, S=[door(st, 0, 2.6, 4.6)] + [pane(st, c, 2.2, 1.1, 1.7) for c in (-8.8, -6.0, -3.2, 3.2, 6.0, 8.8)], N=panes(st, 7, 18, 2.6), E=panes(st, 4, 9, 2.6), W=panes(st, 4, 9, 2.6))
        band(s, -11.0, 11.0, 2.6, 15.0, first - 1.2, .85, "palmettes", BLUE, .05)
        for i in range(8):
            s.column(vec(-9.8 + 2.8 * i, .2, 0), 5.4, .42, "ionic", st.column, second=st.more["capital"])
        s.beam_course((-10.4, .2), (10.4, .2), 5.4, 1.0, g.beams(st, .8))
        s.use("fixed", st.wall_tint), s.block(-10.9, 10.9, -.4, 2.7, 6.3, 6.9, "plaster", "TBNESW", cap_strip="clay")
        s.merlons((-10.9, -.2), (10.9, -.2), 6.9, "steps", 1.0, 1.0, .9, .4, "plaster", st.wall_tint)
        second = body(s, st, -8.4, 8.4, 5.0, 14.4, 5.4, first, crown="round", S=[door(st, 0, 1.9, 3.4, .05, steps=0)] + [pane(st, c, 1.6, 1.0, 1.6) for c in (-6.4, -4.2, -2.2, 2.2, 4.2, 6.4)], N=panes(st, 6, 13, 1.7), E=panes(st, 3, 6, 1.7), W=panes(st, 3, 6, 1.7))
        third = body(s, st, -4.4, 4.4, 6.8, 13.8, 7.6, second, floors=(3.8,), crown="round", S=[door(st, 0, 1.7, 3.1, .05, steps=0), pane(st, -2.8, 1.5), pane(st, 2.8, 1.5)] + panes(st, 4, 6.4, 5.0), N=panes(st, 3, 5.6, 1.5) + panes(st, 4, 6.4, 5.0), E=panes(st, 3, 4.6, 1.5) + panes(st, 3, 4.6, 5.0), W=panes(st, 3, 4.6, 1.5) + panes(st, 3, 4.6, 5.0))
        band(s, -4.4, 4.4, 6.8, 13.8, third - 1.4, .9, "waves", RED, .05)
        with s.here(0, 6.9, third + 1.0, 0, 1.6): palmette(s, 0)
        terrace(s, st, -6.4, 9.6, second, 3.0, 5.0, "vine"), terrace(s, st, 6.4, 9.6, second, 3.0, 5.0, "cloth"), terrace(s, st, 0, 10.8, third, 5.0, 4.0, "blue")
        for k in (-1, 1):
            holy_pillar(s, k * 4.9, -1.6, 8.6, .52)
            drape(s, k * 1.95, 2.54, 6.0, w=1.2, h=3.6, emblem=st.emblem), drape(s, k * 7.4, 2.54, 6.0, w=1.3, h=3.6, emblem=st.emblem)
            drape(s, k * 3.4, 4.94, first + 5.0, w=1.2, h=2.4, emblem=st.emblem)
            if s.detail < 2:
                with s.at(k * 9.6, -1.6, 0, .05, .9): t.pot(s, 1.3, blossom=.6)
                with s.at(k * 6.8, -1.4, 0, .05): t.brazier(s, 1.4)
        colours(s, st, -3.4, 12.8, third + .6, 7.0, (4.4, 2.6), garrison=(3.4, 12.8, third + .6, 6.8))
    for k in (-1, 1):                                # houses at the sides, trees and markets in front
        a, b = sorted((k * 15.5, k * 11.4))
        i, o = ("E", "W") if k < 0 else ("W", "E")
        low = body(s, st, a, b, -7.4, 6.6, 5.0, S=[pane(st, 0, 2.0)], N=[pane(st, 0, 2.0)], **{i: [dark(st, c, 2.4, 3.0, None if (j + (k > 0)) % 2 else (.86, .74, .48)) for j, c in enumerate((-3.0, 1.0) if k > 0 else (-1.0, 3.0))], o: panes(st, 4, 10, 2.2)})
        a, b = sorted((k * 15.2, k * 12.0))
        body(s, st, a, b, -.6, 6.2, 4.0, low, crown="round", S=[pane(st, 0, 1.4)], N=[pane(st, 0, 1.4)], **{o: panes(st, 3, 4.6, 1.4), i: panes(st, 2, 3, 1.4)})
        terrace(s, st, k * 13.4, -4.2, low, 3.2, 5.0, "cloth" if k < 0 else "vine")
        with s.here(k * 7.2, -9.4, .1): t.pedestal(s, 2.2, 3.2, 2.0, st.stone)
        with s.here(k * 7.2, -9.4, 2.1, 0, .85): t.animal(s, "horse", 1.0, (.80, .62, .34), "bronze")
        palm(s, k * 10.0, -5.4, 10.0), palm(s, k * 14.0, -13.4, 9.0), palm(s, k * 14.4, 12.2, 9.6)
        big.cypress(s, k * 13.0, 9.2, 8.6, .8)
        s.flag(vec(k * 4.8, -14.8, 0), 11.0, (2.0, 4.8), 0, hang=True, emblem=st.emblem, r=.13)
        drape(s, k * 14.4, -7.46, 4.6, w=1.0, h=2.8, emblem=st.emblem)
        if s.detail < 2:
            with s.at(k * 13.2, 11.6, 0, .1): t.garden(s, 1.8, 1.6, 3, blossom=.6)
            greenery(s, k * X0, 2, 1.4, 30, .5), greenery(s, k * X0, -10, 1.3, 30, .5)
    cistern(s, st, 0, -10.4, 1.7)
    if s.detail < 2:
        with s.at(-10.4, -12.8, 12, .1, 1.1): t.stall(s, 2.8, 1.9, 2.7, goods=("figs", "grain", "fruit", "olives"), wood=st.wood)
        with s.at(10.4, -12.8, -12, .1, 1.1): t.stall(s, 2.8, 1.9, 2.7, (.24, .44, .60), goods=("fish", "grain", "oranges", "olives"), wood=st.wood)
        with s.at(3.4, -12.4, 0, .1): t.vases(s, 6, 2.0, .7)
        with s.at(-3.2, -12.8, 0, .1): t.sacks(s, 5)
        with s.at(9.4, -8.6, 30, .1): t.bale(s, tint=(.52, .20, .42))
        with s.at(-9.8, -8.8, -20, .1): t.crate(s, content="oranges")


def wonder(s, st):
    """The great temple on the Byrsa: sixty steps between terraces, bronze pillars, a front of ten columns, towers and a golden roof."""
    x, y = 14.4, 29.4
    marble = MARBLE
    wall = st.but(wall="ashlar_fine", wall_tint=marble, quoins=(), column=(.95, .91, .83))
    floor(s, -x - 1.5, x + 1.5, -y, y, *st.floor)
    z1, z2 = 4.4, 9.0
    s.use("fixed", st.stone), s.block(-x, x, -y + 9.0, y - .4, -1, z1, "ashlar", cap_strip="paving", bevel=.12, split=3)
    n.moulding(s, -x, x, -y + 9.0, y - .4, [(0, z1 - .8), (.3, z1 - .45), (.3, z1), (-.2, z1)])
    band(s, -x, x, -y + 9.0, y - .4, 1.4, 1.5, "beasts_walking", (.86, .72, .50), .05)
    s.use("fixed", st.stone), s.block(-x + 2.2, x - 2.2, -y + 18.6, y - 1.6, z1, z2, "ashlar_fine", cap_strip="paving", bevel=.10, split=3)
    n.moulding(s, -x + 2.2, x - 2.2, -y + 18.6, y - 1.6, [(0, z2 - .8), (.3, z2 - .45), (.3, z2), (-.2, z2)])
    s.use("fixed", shade_of(marble, 1.02)), s.steps(-5.4, 5.4, -y + 1.0, -y + 9.0, 0, z1, "S", "stone", 1.3), s.use("fixed", shade_of(marble, 1.02))
    with s.here(0, 0, z1): s.steps(-5.0, 5.0, -y + 12.0, -y + 18.6, 0, z2 - z1, "S", "stone", 1.2)
    # towers left and right of the lower stair
    for k in (-1, 1):
        a, b = sorted((k * (x - .2), k * (x - 5.4)))
        with s.here(0, 0, z1):
            top = mass(s, wall, a, b, -y + 9.4, -y + 14.6, 11.6, roof="flat", parapet=1.0, merlon="steps", base=False, batter=.3, S=[window(st, 0, 6.4, 1.1, 1.8)], N=[window(st, 0, 6.4, 1.1, 1.8)], E=[window(st, 0, 6.4, 1.1, 1.8)], W=[window(st, 0, 6.4, 1.1, 1.8)])
            n.cavetto(s, a + .3, b - .3, -y + 9.7, -y + 14.3, 10.3, 1.3, st.stone, (BLUE, RED, BLUE))
            band(s, a + .2, b - .2, -y + 9.6, -y + 14.4, 9.0, 1.0, "lotus", BLUE, .07)
            drape(s, k * (x - 2.8), -y + 9.5, 8.8, w=2.0, h=6.0, emblem=st.emblem)
            colours(s, st, k * (x - 2.8), -y + 12.0, top + .4, 7.4, (4.0, 2.4))
            with s.at(k * (x - 2.0), -y + 16.6, 0, .05, 1.3): t.pot(s, 1.3, blossom=.6)
            holy_pillar(s, k * 6.6, -y + 11.0, 13.0, .74, fire=False)
            big.cypress(s, k * (x - .9), -y + 20.4, 9.4, .8), big.cypress(s, k * (x - .9), 2.0, 9.4, .8), big.cypress(s, k * (x - .9), 14.0, 9.4, .8)
            for i in range(3):
                with s.at(k * (x - 1.1), -3.0 + 8.6 * i, 90 * k, .05, 1.0): t.garden(s, 2.0, .7, 2, blossom=.6) if s.detail < 2 else None
        with s.here(k * 7.6, -y + 3.4, .1): t.pedestal(s, 2.4, 3.8, 2.2, st.stone)
        with s.here(k * 7.6, -y + 3.4, 2.3, 0, 1.0): t.animal(s, "lion", 1.15, (.84, .66, .34), "bronze")
        palm(s, k * (x - .8), -y + 4.0, 11.0), palm(s, k * (x - 3.4), -y + 6.4, 9.4)
        s.flag(vec(k * 11.0, -y + 1.2, 0), 13.0, (2.2, 5.6), 0, hang=True, emblem=st.emblem, r=.14)
    # the temple itself
    X, y0, y1 = x - 3.0, -y + 20.0, y - 2.4
    tall, r = 11.0, .66
    with s.here(0, 0, z2):
        for i in range(6):
            q = -X + r * 1.4 + (2 * X - r * 2.8) * i / 5
            s.column(vec(q, y0 + 1.0, 0), tall, r, "ionic", wall.column, second=GOLD)
            s.column(vec(q, y0 + 4.4, 0), tall, r, "ionic", wall.column, second=GOLD) if i in (0, 5) or s.detail < 2 else None
        m = 11 if s.detail < 2 else 7
        for i in range(1, m):
            for k in (-1, 1):
                s.column(vec(k * (X - r * 1.4), y0 + 1.0 + (y1 - y0 - 2.0) * i / (m - 1), 0), tall, r, "ionic", wall.column, second=GOLD)
        for i in range(1, 5):
            s.column(vec(-X + r * 1.4 + (2 * X - r * 2.8) * i / 5, y1 - 1.0, 0), tall, r, "ionic", wall.column, second=GOLD)
        layers = g.beams(wall, 1.5)
        a, c, e = X - r * 1.4, y0 + 1.0, y1 - 1.0
        for p, q in (((-a - r, c), (a + r, c)), ((a, c - r), (a, e + r)), ((a + r, e), (-a - r, e)), ((-a, e + r), (-a, c - r))):
            s.beam_course(p, q, tall, r * 2.1, layers)
        high = tall + sum(v[0] for v in layers)
        ca, cc, ce = X - 3.4, y0 + 7.6, y1 - 3.6
        mass(s, wall, -ca, ca, cc, ce, tall + .8, roof=None, base=False, S=[dict(door(st, 0, 3.6, 7.6, .0, steps=0), frame="stone", thick=.5)])
        band(s, -ca, ca, cc, ce, tall - 1.6, 1.4, "beasts_walking", BLUE, .07), band(s, -ca, ca, cc, ce, .1, 1.2, "palmettes", BLUE, .07)
        n.winged_sun(s, 0, cc - .06, 8.6, 5.0, 1.5)
        if s.detail < 2:
            s.use("fixed", (.90, .80, .62)), s.poly([vec(-a, e, tall + .6), vec(a, e, tall + .6), vec(a, c, tall + .6), vec(-a, c, tall + .6)], "coffers")
        roof = wall.but(roof="tiles", roof_tint=(.92, .70, .30))
        peak = g.pediment_roof(s, roof, -X, X, y0 + .1, y1 - .1, high, None, True, figures=7 if s.detail == 0 else 0, over=.7)
        with s.here(0, y0 + .6, (peak or high + 4.0) + .3, 0, 2.4): palmette(s, 0)
        for k in (-1, 1):
            drape(s, k * (X - r * 1.4 - (2 * X - r * 2.8) / 10), y0 + 1.0, tall - .2, w=2.0, h=5.6, emblem=st.emblem)
            drape(s, k * 3.4, cc - .08, 9.0, w=1.5, h=6.0, emblem=st.emblem)
            with s.at(k * 2.4, y0 + 2.6, 0, .05, 1.2): t.brazier(s, 1.6)
        colours(s, st, 0, y1 - 1.4, (peak or high + 4.0) - .4, 8.0, (5.0, 3.0), garrison=(2.0, y0 + 6.0, (peak or high + 4.0) - .6, 7.0))
    with s.at(0, -y + 10.4, 0, z1, 1.4): t.altar(s, 2.2, 1.2, 1.2, st.stone)
    if s.detail < 2:
        greenery(s, x + .4, -4, 1.6, 34, .5), greenery(s, -x - .4, 6, 1.6, 34, .5), greenery(s, x + .4, 18, 1.5, 34, .5), greenery(s, -x - .4, -12, 1.5, 34, .5)


# Walls: the soldiers stand 12 high, over the gate 15.5 -------------------------------------------------------------------------------------------------------------------------------

def wall_piece(s, st, long, flags=1):
    """The great wall: blocks below, white above, casemates behind arches, round teeth."""
    h.curtain(s, st, long, 12.0, 3.5, "round", ends=True, plinth=2.6)
    if s.detail < 2:
        for y, k in ((-3.44, 1), (3.44, -1)):
            for z0, z1, strip, tint in ((8.6, 11.2, "plaster", st.wall_tint), (8.0, 8.62, "waves", RED), (10.5, 11.25, "lotus", BLUE)):
                lean = .25 * z0 / 12 - .04 - (.02 if strip != "plaster" else 0)
                a, b = (vec(-long / 2, y + lean, z0), vec(long / 2, y + lean, z0)) if k > 0 else (vec(long / 2, y - lean, z0), vec(-long / 2, y - lean, z0))
                rise = vec(0, .25 * (z1 - z0) / 12 * k, z1 - z0)
                s.use("fixed", tint), s.quad(a, b, b + rise, a + rise, strip, max(1, round(long / (4 if strip != "plaster" else 6))))
    m = max(1, round(long / 6.2))
    for i in range(m):                               # niches with arches at the inner side, buttresses outside
        c = -long / 2 + long * (i + .5) / m
        if s.detail < 2:
            with s.here(c, 3.0 + .72, 0, 180): g.arch_bay(s, 4.2, 6.6, 2.8, 3.6, .55, st.fort, st.fort_tint, st.stone, back=False, sides=True, fill=(.20, .16, .13))
        if not flags or all(abs(c - (-long / 2 + long * (j + .5) / flags)) > 1.6 for j in range(flags)):
            s.use("fixed", shade_of(st.fort_tint, .97)), s.block(c - .8, c + .8, -4.1, -3.0, -2, 7.8, "ashlar", taper=.10, cap_strip="stone")
    for i in range(flags):
        drape(s, -long / 2 + long * (i + .5) / flags, -3.42, 10.9, w=1.9, h=4.6, emblem=st.emblem)
    if s.detail < 2:
        for i in range(max(1, round(long / 9))):
            greenery(s, s.chance(-long / 2 + 1, long / 2 - 1), -4.6, s.chance(.8, 1.2), 24, .3)


def wall_tower(s, st):
    w = 5.4
    slit = lambda c, z: dict(c=c, z=z, w=.55, h=1.5, look=("windows", 12), frame="none", deep=.6, sill=False)
    first = mass(s, st, -w, w, -w, w, 11.9, roof="flat", wall=st.fort, tint=st.fort_tint, base=(st.fort, shade_of(st.fort_tint, .84), 2.6), batter=.35, parapet=.1, quoins=False, S=[slit(-2.6, 5.4), slit(2.6, 5.4)], N=[door(st, 0, 1.9, 3.5), slit(0, 7.6)])
    q = w - .6
    top = body(s, st, -q, q, -q, q, 6.4, first, parapet=1.1, crown="round", S=panes(st, 3, 5.6, 2.2, .9, 1.4), N=panes(st, 3, 5.6, 2.2, .9, 1.4), E=[door(st, 0, 1.6, 3.2, .1, steps=0)], W=[door(st, 0, 1.6, 3.2, .1, steps=0)])
    band(s, -q, q, -q, q, first + .1, .8, "lotus", BLUE, .06, "SN"), band(s, -q, q, -q, q, top - 1.4, .9, "waves", RED, .06)
    s.use("fixed", st.wood)
    for x in (-2.6, 2.6):
        for y in (-2.6, 2.6):
            s.pole(vec(x, y, top), vec(x, y, top + 3.4), .19, .17)
    s.use("fixed", st.roof_tint), s.hip_roof(-2.9, 2.9, -2.9, 2.9, top + 3.4, 2.2, "tiles", .8, wood=st.wood)
    drape(s, 0, -w + .24, 9.6, w=2.0, h=4.6, emblem=st.emblem)
    shields_on(s, st, [(-3.0, -w + .2, 8.4, 0), (3.0, -w + .2, 8.4, 0)], .95)
    if s.detail < 2:
        greenery(s, 4.2, -w - .5, 1.2, 26, .3), greenery(s, -w - .4, -w, 1.0)
    colours(s, st, 0, 0, top + 5.4, 4.8, (3.4, 2.0))


def wall_gate(s, st):
    h.wall_gate(s, st.but(merlon="round", frieze="lotus"), 37.0, 15.5, 3.5, 4.2, 9.6, arch=True)
    for k in (-1, 1):
        holy_pillar(s, k * 8.0, -6.2, 7.6, .5, st.stone, "stone", fire=True)
    with s.here(0, -4.6, 13.0, 0, 1.2): palmette(s, 0)


def low_wall(s, st, long):
    """The quick wall of mud brick."""
    m = st.but(fort="mudbrick", fort_tint=(.84, .68, .48))
    s.use("fixed", m.fort_tint)
    s.block(-long / 2, long / 2, -.8, .8, -2, 4.6, "mudbrick", taper=0, split=max(1, round(long / 4)))
    s.use("fixed", (.72, .62, .48)), s.block(-long / 2, long / 2, -1.05, 1.05, -2, 1.1, "rubble", split=max(1, round(long / 4)))
    s.use("fixed", shade_of(m.fort_tint, 1.06)), s.block(-long / 2, long / 2, -.95, .95, 4.55, 4.85, "daub", "TBNESW")
    s.merlons((-long / 2, -.55), (long / 2, -.55), 4.85, "round", 1.0, 1.1, .7, .5, "daub", m.fort_tint)
    if long > 7:
        drape(s, 0, -.86, 4.4, w=1.3, h=2.8, emblem=st.emblem)
    if s.detail < 2:
        s.use("fixed", st.wood)
        for i in range(max(1, round(long / 2.4))):   # beams in the mud
            x = -long / 2 + long * (i + .5) / max(1, round(long / 2.4))
            s.bar(vec(x, -1.05, 3.4), vec(x, 1.05, 3.4), .18, .18)
        greenery(s, long * .3, -1.3, .9, 20, .2)


def low_tower(s, st):
    m = st.but(fort="mudbrick", fort_tint=(.86, .70, .50))
    top = mass(s, m, -2.0, 2.0, -2.0, 2.0, 6.6, roof="flat", wall="mudbrick", tint=m.fort_tint, base=("rubble", (.72, .62, .48), 1.3), batter=.12, parapet=.7, merlon="round", quoins=False, S=[window(st, 0, 4.0, .7, 1.1)], N=[door(st, 0, 1.4, 2.8)])
    drape(s, 0, -1.95, 3.8, w=1.2, h=2.4, emblem=st.emblem)
    if s.detail < 2:
        greenery(s, 2.0, -2.2, .9, 20, .2)
    colours(s, st, 0, 0, top, 5.2, (2.4, 1.5))


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

P, A = "carthaginians/", "structures/carthaginians/"
work(P + "house_a", PUN)(house_court)
work(P + "house_b", OCHRE, 0)(house_tower)
work(P + "house_c", PUN)(house_loggia)
work(P + "house_d", PUN.but(shutter_paint=(.30, .50, .44), door_paint=(.46, .62, .56)), 1)(house_steps)
work(P + "house_e", ROSE, 1)(house_court)
look(A + "house", *[[P + "house_" + k] for k in "abcde"])
for name, actor, maker, more in (("apartment", "apartment", apartment, {}), ("storehouse", "storehouse", storehouse, {}), ("farmstead", "farmstead", farmstead, {}), ("corral", "corral", corral, {}), ("forge", "blacksmith", forge, {}), ("market", "market", market, {}), ("barracks", "barracks", barracks, {}),
                                 ("range", "range", shooting, {}), ("stable", "stable", stable, {}), ("elephants", "stable_elephant", stable, dict(elephants=True)), ("arsenal", "workshop", arsenal, {}), ("tower", "scout_tower", tower, {}), ("tower_bolt", "tower_bolt", tower, dict(kind="bolt")),
                                 ("tower_artillery", "tower_artillery", tower, dict(kind="artillery")), ("sentry", "wooden_tower", h.sentry, {}), ("outpost", "outpost", h.outpost, {}), ("dock", "dock", dock, {}), ("cothon", "super_dock", cothon, {}), ("fortress", "fortress", fortress, {}), ("centre", "civil_centre", centre, {}),
                                 ("temple", "temple_big", temple, {}), ("tophet", "tophet", tophet, {}), ("embassy", "embassy", embassy, {}), ("embassy_celtic", "embassy_celtic", embassy_celtic, {}), ("embassy_iberian", "embassy_iberian", embassy_iberian, {}), ("embassy_italic", "embassy_italic", embassy_italic, {}),
                                 ("wonder", "wonder", wonder, {}), ("wall_tower", "wall_tower", wall_tower, {}), ("wall_gate", "wall_gate", wall_gate, {}), ("low_tower", "short_wall_tower", low_tower, {})):
    work(P + name, PUN, **more)(maker), look(A + actor, P + name)
for kind, long, flags in (("long", 37, 2), ("medium", 25, 1), ("short", 13, 1)):
    work(P + "wall_" + kind, PUN, long, flags)(wall_piece), look(A + "wall_" + kind, P + "wall_" + kind)
for kind, long in (("long", 15), ("medium", 10), ("short", 5)):
    work(P + "low_" + kind, PUN, long)(low_wall), look(A + "short_wall_" + kind, P + "low_" + kind)
