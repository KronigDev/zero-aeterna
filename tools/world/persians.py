"""Persia: walls of mud brick with niches and stepped teeth, glazed friezes in blue and gold, halls of slender columns with bulls, walled gardens with water."""
import math

import grammar as g
import greek_big as big
import hellenes as h
import nile as n
import things as t
from grammar import Style, band, colours, disc, door, drape, enclosure, floor, gate, greenery, ledge, mass, teeth, window, windows
from hellenes import clutter, shields_on
from kit import X, Y, Z, blend, shade_of, vec
from nile import palm
from rig import unit
from works import look, work

BLUE, TURQUOISE, GOLD, OCHRE, STONE, RED = (.14, .32, .54), (.16, .50, .54), (.92, .70, .28), (.86, .68, .46), (.78, .75, .69), (.62, .24, .17)
PERS = Style(wall="plaster", wall_tint=(.90, .77, .56), base="mudbrick", base_tint=(.74, .55, .38), base_high=1.2, stone=STONE, roof="reed", roof_tint=(.78, .66, .42), pitch=.30, thick=.3, wood=(.44, .29, .18), door=("doors", 3), door_paint=(.58, .66, .64), window=("windows", 2), frame="wood", frame_wood=(.36, .24, .15),
             shutters=.0, order="persian", column=(.82, .79, .73), column_paint=None, frieze="rosettes", frieze_paint=BLUE, accent=GOLD, merlon="steps", fort="brick", fort_tint=(.86, .70, .50), emblem=28, floor=("paving", (.84, .77, .65)), flat=("daub", (.84, .71, .52)), quoins=(),
             more={"second": 29, "gate": 3, "capital": (.86, .74, .50), "leaves": (BLUE, GOLD, TURQUOISE), "lip": (.90, .80, .60)})
PALE = PERS.but(wall_tint=(.93, .84, .68))
CLAY = PERS.but(wall_tint=(.86, .68, .47), wall="daub")
GREY = PERS.but(wall="ashlar_fine", wall_tint=STONE, base="ashlar", base_tint=(.70, .67, .62))


def pane(st, c, z=2.2, w=.85, tall=1.2, **more):
    return window(st, c, z, w, tall, **{"shut": 0, **more})


def panes(st, count, span, z=2.2, w=.85, tall=1.2, c=0.0, **more):
    return [pane(st, c - span / 2 + (span * i / (count - 1) if count > 1 else span / 2), z, w, tall, **more) for i in range(count)]


def piers(s, st, x0, x1, y0, y1, z0, z1, sides="SENW", skip={}, gap=2.6, wide=.9, out=.16, tint=None):
    """Flat pillars that make shadows on the long walls of mud brick; `skip`: side -> places (from the middle) of openings with their widths."""
    if s.detail == 2:
        return
    for side, (a, b) in g.rim(x0, x1, y0, y1).items():
        if side not in sides:
            continue
        a, b = vec(*a, 0), vec(*b, 0)
        long = float(((b - a) ** 2).sum()) ** .5
        d = (b - a) / long
        o = vec(d[1], -d[0], 0)
        k = max(1, round(long / gap))
        for i in range(k + 1):
            c = min(max(long * i / k, wide / 2), long - wide / 2)
            if any(abs(c - (long / 2 + (q if side in "SE" else -q))) < w / 2 + wide / 2 + .12 for q, w in skip.get(side, ())):
                continue
            s.use("fixed", tint or shade_of(st.wall_tint, 1.02))
            p = a + d * c + o * out / 2
            s.bar(p + Z * z0, p + Z * z1, wide, out, "plaster" if st.wall != "ashlar_fine" else st.wall, up=o)


def mud(s, st, x0, x1, y0, y1, high, z=0.0, parapet=.9, crown=True, glaze=None, pier=True, skip="", foot=None, stripe=True, **sides):
    """A body of mud brick: pillars in the wall, a band of glazed bricks, stepped teeth. Gives the height of the roof."""
    top = mass(s, st, x0, x1, y0, y1, high, z, roof="flat", parapet=parapet, coping=None, merlon=False, skip=skip, base=foot, quoins=(), **sides)
    keep = "".join(k for k in "SENW" if k not in skip)
    e = z + high
    if pier:
        piers(s, st, x0, x1, y0, y1, z + (st.base_high if z == 0 and foot is not False else .02), e - (.75 if glaze else .1), keep, {k: [(o["c"], o["w"] + (.5 if o.get("frame") != "none" else 0)) for o in sides.get(k, ())] for k in "SENW"})
    if glaze:
        name, tint = glaze if isinstance(glaze, tuple) and isinstance(glaze[0], str) else (st.frieze, st.frieze_paint)
        band(s, x0, x1, y0, y1, e - .75, .75, name, tint, .17 if pier else .05, keep)
    if stripe:
        s.use("fixed", st.stone if st.wall == "ashlar_fine" else shade_of(st.wall_tint, 1.05)), n.moulding(s, x0, x1, y0, y1, [(.0, e), (.24, e + .06), (.24, e + .30), (.0, e + .36)], keep)
    if crown:
        teeth(s, st, x0, x1, y0, y1, e + parapet, "steps", shade_of(st.wall_tint, 1.03) if st.wall != "ashlar_fine" else st.wall_tint, "plaster" if st.wall != "ashlar_fine" else "stone", keep, .9, .95, .75, .38)
    return top


def talar(s, st, x0, x1, y0, y1, high, count, rows=1, z=0.0, r=.26, order="wood", crown=True, roof_strip="daub"):
    """An open hall: slender columns, painted beams, a flat roof."""
    for j in range(rows):
        for i in range(count):
            if s.detail == 2 and 0 < i < count - 1 and j:
                continue
            s.column(vec(x0 + r * 1.6 + (x1 - x0 - 3.2 * r) * i / max(count - 1, 1), y0 + r * 1.6 + (y1 - y0 - 3.2 * r) * j / max(rows - 1, 1), z), high, r, order, st.wood if order == "wood" else st.column, st.column_paint, second=st.more["capital"])
    t0 = z + high
    s.use("fixed", st.wood), s.block(x0 - .3, x1 + .3, y0 - .3, y1 + .1, t0, t0 + .42, "wood", "TBNESW")
    if s.detail < 2:
        for i in range(round((x1 - x0) / 1.1) + 1):  # ends of the beams
            x = x0 + (x1 - x0) * i / round((x1 - x0) / 1.1)
            s.bar(vec(x, y0 - .62, t0 + .58), vec(x, y0 + .6, t0 + .58), .24, .3, "wood")
    s.use("fixed", st.frieze_paint), s.block(x0 - .3, x1 + .3, y0 - .3, y1 + .1, t0 + .72, t0 + 1.25, "rosettes", "NESW")
    s.use("fixed", st.flat[1]), s.block(x0 - .42, x1 + .42, y0 - .42, y1 + .1, t0 + 1.25, t0 + 1.42, roof_strip, "TBNESW")
    if crown:
        teeth(s, st, x0 - .3, x1 + .3, y0 - .3, y1 + .1, t0 + 1.42, "steps", shade_of(st.wall_tint, 1.03), "plaster", "SEW", .8, .8, .7, .3)
    return t0 + 1.42


def badgir(s, st, x, y, z, w=1.7, high=4.4, turn=0.0):
    """A tower that catches the wind."""
    with s.here(x, y, z, turn):
        q = w / 2
        s.use("fixed", st.wall_tint), s.block(-q, q, -q, q, -.2, high - 1.7, "plaster")
        for a in range(4):
            with s.here(0, 0, 0, 90 * a):
                s.use("fixed", (.13, .10, .08)), s.quad(vec(-q + .1, -q + .16, high - 1.7), vec(q - .1, -q + .16, high - 1.7), vec(q - .1, -q + .16, high - .3), vec(-q + .1, -q + .16, high - .3), "dark")
                s.use("fixed", st.wall_tint)
                for i in range(4 if s.detail < 2 else 2):
                    c = -q + .1 + (w - .2) * i / (3 if s.detail < 2 else 1)
                    s.block(c - .10, c + .10, -q, -q + .3, high - 1.7, high - .3, "plaster", "ESW")
        s.use("fixed", st.wall_tint), s.block(-q - .14, q + .14, -q - .14, q + .14, high - .3, high, "plaster", "TBNESW")
        s.use("fixed", TURQUOISE), s.block(-q - .03, q + .03, -q - .03, q + .03, high - 2.15, high - 1.8, "rosettes", "NESW")


def dome(s, st, x, y, z, r, rise=None, tint=None, tip=True):
    k = s.segments(22, 13, 8)
    rise = rise or r * .95
    with s.here(x, y, z):
        s.use("fixed", tint or st.wall_tint)
        s.lathe(vec(0, 0, 0), [(r * 1.04, -.2), (r * 1.04, .35)] + [(r * math.cos(a) ** .82 if a < 1.5 else .06, .35 + rise * math.sin(a)) for a in (0, .3, .6, .9, 1.15, 1.35, 1.57)], "daub" if tint is None else "scales", k)
        if tip:
            s.use("fixed", GOLD), s.lathe(vec(0, 0, rise + .3), [(.10, 0), (.16, .2), (.07, .34), (.12, .5), (.02, .9)], "bronze", 7)


def roof_life(s, st, x, y, z, w=4.0, d=3.0, cloth="player", things=True):
    with s.here(x, y, z):
        n.shade_roof(s, -w / 2, w / 2, -d / 2, d / 2, 0, 2.5, cloth=cloth)
        if things and s.detail < 2:
            s.use("fixed", (.58, .18, .16)), s.block(-w * .32, w * .32, -d * .28, d * .28, .02, .09, "carpet")
            with s.at(-w * .26, 0, 0, .09, .7): t.vases(s, 3, .9, .3, tints=(TURQUOISE, t.TERRA, t.OCHRE))
            with s.at(w * .26, .1, 0, .09, .7): t.basket(s, content="fruit")


def channel(s, st, x0, x1, y0, y1, z=.1):
    """A narrow canal of cut stone."""
    s.use("fixed", st.stone)
    if x1 - x0 > y1 - y0:
        s.block(x0, x1, y0 - .28, y0, -.2, z + .16, "stone"), s.block(x0, x1, y1, y1 + .28, -.2, z + .16, "stone")
    else:
        s.block(x0 - .28, x0, y0, y1, -.2, z + .16, "stone"), s.block(x1, x1 + .28, y0, y1, -.2, z + .16, "stone")
    s.use("fixed", (.20, .46, .50)), s.quad(vec(x0, y0, z + .05), vec(x1, y0, z + .05), vec(x1, y1, z + .05), vec(x0, y1, z + .05), "water", max(1, round((x1 - x0) / 2)), max(1, round((y1 - y0) / 2)))


def lamassu(s, size=1.0, tint=(.80, .76, .69), strip="stone"):
    """A bull with wings and the head of a king; it looks to the front."""
    with s.here(0, 0, 0, 0, size):
        s.use("fixed", shade_of(tint, .92)), s.block(-.95, .95, -2.6, 2.1, -.6, .5, strip, bevel=.05)
        with s.here(0, 0, .5): t.animal(s, "bull", 1.0, tint, strip)
        k = s.segments(12, 8, 6)
        s.use("fixed", tint)                         # head with beard and high crown over that of the bull
        s.lathe(vec(0, -2.15, 3.55), [(.30, -.2), (.46, .15), (.50, .5), (.46, .95), (.52, 1.0), (.54, 1.55), (.60, 1.9), (.48, 1.95), (.05, 2.0)], strip, k)
        s.block(-.36, .36, -2.86, -2.3, 2.5, 3.95, strip, taper=-.02, bevel=.08)
        for q in (-1, 1):
            s.use("fixed", tint)
            rows = [[vec(q * .72, -1.5 + 2.9 * u, 1.9 + 1.5 * u + (0 if v == 0 else (1.3 + 1.6 * u) * v)) + vec(q * .18 * v, .5 * v * u, 0) for u in (0, .3, .65, 1.0)] for v in (0, .5, 1.0)]
            [s.quad(*( (rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]) if q > 0 else (rows[j][i + 1], rows[j][i], rows[j + 1][i], rows[j + 1][i + 1])), "relief") for j in range(2) for i in range(3)]
            [s.quad(*((rows[j][i + 1], rows[j][i], rows[j + 1][i], rows[j + 1][i + 1]) if q > 0 else (rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])), "relief") for j in range(2) for i in range(3)]


def grand_stair(s, st, x, y, w, z, deep=2.2, z0=0.0, tint=STONE):
    """A double stair along the front of a terrace: two flights meet in the middle; its wall shows guards and beasts. The terrace begins at y."""
    q = w / 2
    s.use("fixed", tint), s.steps(x - q, x - 1.5, y - deep, y, z0, z0 + z, "W", "stone"), s.use("fixed", tint), s.steps(x + 1.5, x + q, y - deep, y, z0, z0 + z, "E", "stone")
    s.use("fixed", tint), s.block(x - 1.5, x + 1.5, y - deep, y, z0 - 1, z0 + z, "ashlar_fine", cap_strip="paving")
    front = y - deep - .3
    s.poly([vec(x - q, front, z0 - .5), vec(x + q, front, z0 - .5), vec(x + q, front, z0 + .5), vec(x + 1.5, front, z0 + z + .7), vec(x - 1.5, front, z0 + z + .7), vec(x - q, front, z0 + .5)], "ashlar_fine")
    s.poly([vec(x - q, front + .3, z0 + .5), vec(x - 1.5, front + .3, z0 + z + .7), vec(x + 1.5, front + .3, z0 + z + .7), vec(x + q, front + .3, z0 + .5), vec(x + q, front + .3, z0 - .5), vec(x - q, front + .3, z0 - .5)], "ashlar_fine")
    for a, b in ((vec(x - q, front, z0 + .5), vec(x - 1.5, front, z0 + z + .7)), (vec(x - 1.5, front, z0 + z + .7), vec(x + 1.5, front, z0 + z + .7)), (vec(x + 1.5, front, z0 + z + .7), vec(x + q, front, z0 + .5))):
        s.bar(a + Y * .15, b + Y * .15, .42, .14, "stone", up=Z)
    if s.detail < 2:
        s.use("fixed", (.86, .80, .70)), s.quad(vec(x - 1.4, front - .03, z0 + .3), vec(x + 1.4, front - .03, z0 + .3), vec(x + 1.4, front - .03, z0 + z * .92), vec(x - 1.4, front - .03, z0 + z * .92), "battle", 1, 1)
        for k in (-1, 1):
            a, b = sorted((x + k * 1.6, x + k * (q - (q - 1.5) * .45)))
            s.use("fixed", (.86, .80, .70)), s.quad(vec(a, front - .03, z0 + .25), vec(b, front - .03, z0 + .25), vec(b, front - .03, z0 + z * .5), vec(a, front - .03, z0 + z * .5), "beasts_walking", max(1, round((b - a) / 5)), 1)
        for k in (-1, 1):                            # stepped teeth on the slanting wall
            for i in range(round(q - 1.5)):
                f = (i + .5) / round(q - 1.5)
                p = vec(x + k * (1.5 + (q - 1.5) * f), front + .15, z0 + z + .7 - (z + .2) * f)
                s.use("fixed", tint), s.block(p[0] - .34, p[0] + .34, p[1] - .13, p[1] + .13, p[2] - .2, p[2] + .5, "stone"), s.block(p[0] - .17, p[0] + .17, p[1] - .13, p[1] + .13, p[2] + .5, p[2] + .8, "stone")


def archers(s, x0, x1, y, z, high=2.6, turn=0.0):
    """The guards of glazed brick on a wall that looks to the front."""
    m = max(1, round((x1 - x0) / (high * .78)))
    for i in range(m):
        a, b = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m
        s.use("fixed", (1, 1, 1)), s.picture(vec(a, y, z), vec(b, y, z), vec(b, y, z + high), vec(a, y, z + high), "murals", 1)


# Houses ----------------------------------------------------------------------------------------------------------------------------------------------------------------

def house_court(s, st, variant=0):
    """Rooms around a court with a pool, a wind tower and a roof to sleep on."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.2, 7.2, -7.6, 7.6, "earth", (.84, .72, .53))
    top = mud(s, st, -7.0, 7.0, 1.6, 7.3, 5.0, glaze=True, S=[door(st, 0, 2.0, 3.5), pane(st, -4.6), pane(st, 4.6)], N=panes(st, 4, 10), E=[pane(st, 0)], W=[pane(st, 0)])
    a, b = xs(-7.0, -2.8)
    wing = mud(s, st, a, b, -7.2, 1.6, 4.2, skip="N", S=[pane(st, 0)], **{("E" if m > 0 else "W"): [door(st, 1.4, 1.7, 3.1), pane(st, -1.8)], ("W" if m > 0 else "E"): panes(st, 2, 4)})
    a, b = xs(1.4, 6.8)
    up = mud(s, st, a, b, 2.4, 7.0, 3.6, top, glaze=("diamonds", TURQUOISE), S=[pane(st, -1.4, 1.2), pane(st, 1.4, 1.2)], N=[pane(st, 0, 1.2)], **{("W" if m > 0 else "E"): [door(st, 0, 1.5, 2.8, .05, steps=0)], ("E" if m > 0 else "W"): [pane(st, 0, 1.2)]})
    talar(s, st, *xs(-2.8, 6.8), -.8, 1.7, 3.0, 4, r=.20, crown=False)
    badgir(s, st, -5.4 * m, 5.6, top, 1.7, 4.6)
    roof_life(s, st, -1.8 * m, 4.6, top, 4.0, 3.4)
    enclosure(s, st, [(xs(2.6, 6.8)[0], -7.0), (xs(2.6, 6.8)[1], -7.0)], 2.5, .5, coping=None)
    enclosure(s, st, [(6.8, -7.0), (6.8, 1.6)] if m > 0 else [(-6.8, 1.6), (-6.8, -7.0)], 2.5, .5, coping=None)
    enclosure(s, st, [(xs(-2.8, -.2)[0], -7.0), (xs(-2.8, -.2)[1], -7.0)], 2.5, .5, coping=None)
    for x in (-.2, 2.6):
        s.use("fixed", st.wall_tint), s.block(x * m - .42, x * m + .42, -7.5, -6.5, -.5, 3.3, "plaster", taper=.04)
    s.use("fixed", st.wood), s.bar(vec(-.6 * m, -7.0, 3.45), vec(3.0 * m, -7.0, 3.45), .7, .28, up=Z)
    with s.at(2.0 * m, -3.6, 0, .05): t.pool(s, 1.8, 1.3, st.stone, rim=.18, high=.3)
    if s.detail < 2:
        with s.at(5.2 * m, -5.4, 0, .1): t.garden(s, 1.5, 1.2, 3, blossom=.6)
        with s.at(5.4 * m, -2.4, 0, .1): t.pot(s, 1.0, blossom=.6)
        with s.at(-4.9 * m, -3.4, 0, wing, .8): t.rug(s, 1.3, 2.0, (.56, .18, .16))
        with s.at(-4.9 * m, -.4, 0, wing, .8): t.vases(s, 4, 1.2, .5)
        greenery(s, 6.9 * m, -4.4, 1.2, 28, .5), greenery(s, -7.1 * m, 3, 1.0, 24, .3)
    big.cypress(s, 5.8 * m, -4.0, 7.6, .7), palm(s, -.8 * m, -2.6, 7.2)
    clutter(s, st, [("vases", 5.4 * m, .6, 0), ("bench", -1.6 * m, .7, 0)])
    drape(s, -4.9 * m, -7.38, 3.9, w=1.2, h=2.4, emblem=st.emblem)
    colours(s, st, 6.0 * m, 6.4, up + .7, 4.4, (2.6, 1.6), garrison=(-3.2 * m, 6.6, top + .7, 4.6))


def house_dome(s, st, variant=0):
    """A house with two domes of mud brick, the way they are built where wood is rare."""
    m = -1 if variant % 2 else 1
    floor(s, -7.2, 7.2, -7.6, 7.6, "earth", (.82, .69, .50))
    c = st.but(wall="daub")
    top = mud(s, c, -7.0, 7.0, -.4, 7.2, 4.6, crown=False, parapet=.5, S=[door(st, -3.4 * m, 1.9, 3.3), pane(st, -.6 * m), door(st, 3.4 * m, 1.7, 3.1)], N=panes(st, 3, 8), E=[pane(st, 0)], W=[pane(st, 0)])
    dome(s, c, -3.4 * m, 3.4, top + .3, 3.0, 2.9), dome(s, c, 3.6 * m, 4.2, top + .3, 2.3, 2.2)
    n.outer_stair(s, *sorted((1.4 * m, 6.8 * m)), -1.7, -.4, 4.6, "E" if m > 0 else "W", c.wall_tint, "daub")
    badgir(s, c, .4 * m, 6.0, top, 1.5, 4.2)
    roof_life(s, st, 4.4 * m, .9, top, 3.4, 2.0, "player", False)
    enclosure(s, c, [(-6.8, -.4), (-6.8, -7.0), (-1.6, -7.0)], 2.2, .55, "daub", c.wall_tint, None), enclosure(s, c, [(1.6, -7.0), (6.8, -7.0), (6.8, -.4)], 2.2, .55, "daub", c.wall_tint, None)
    n.shade_roof(s, -6.6 if m > 0 else 3.4, -3.4 if m > 0 else 6.6, -5.0, -.8, 0, 2.9, lean=.3)
    if s.detail < 2:
        with s.at(3.8 * m, -5.0, 0, .1): t.oven(s, .8, (.82, .64, .44))
        with s.at(-4.8 * m, -2.8, 0, .1): t.table(s, 1.6, .7, .7)
        with s.at(.6 * m, -4.4, 0, .1): t.vases(s, 5, 1.6, .6, tints=(TURQUOISE, t.TERRA, t.OCHRE))
        with s.at(5.4 * m, -3.2, 0, .1): t.garden(s, 1.4, 1.0, 2, blossom=.4)
        with s.at(-5.4 * m, -6.0, 0, .1): t.sacks(s, 4)
        greenery(s, 7.0 * m, -5.0, 1.2, 26, .4), greenery(s, -7.1 * m, 1, 1.0)
    palm(s, 5.6 * m, -5.8, 8.6), palm(s, -5.8 * m, -5.6, 7.0)
    drape(s, -1.8 * m, -.6, 4.4, w=1.1, h=2.6, emblem=st.emblem)
    colours(s, st, 6.2 * m, 6.4, top + .4, 5.6, (2.6, 1.6), garrison=(-6.4 * m, 6.6, top + .4, 5.0))


def house_talar(s, st, variant=0):
    """The house of a nobleman: a high porch of painted columns between two towers, a garden with a canal."""
    floor(s, -7.3, 7.3, -7.7, 7.7, *st.floor)
    s.use("fixed", st.stone), s.block(-7.0, 7.0, -.6, 7.3, -1, .7, "ashlar_fine", cap_strip="paving", bevel=.05)
    with s.here(0, 0, .7):
        s.use("fixed", st.stone), s.steps(-2.2, 2.2, -1.8, -.6, -.7, 0, "S", "stone")
        top = mud(s, st, -6.8, 6.8, 2.6, 7.1, 6.0, .0, glaze=True, foot=False, S=[door(st, 0, 2.2, 4.0, .05, steps=0), pane(st, -2.8, 2.2), pane(st, 2.8, 2.2)], N=panes(st, 4, 10, 2.6), E=[pane(st, 0, 2.6)], W=[pane(st, 0, 2.6)])
        for k in (-1, 1):
            a, b = sorted((k * 6.8, k * 3.9))
            mud(s, st, a, b, -.4, 2.7, 7.2, foot=False, glaze=("diamonds", TURQUOISE), skip="N", S=[pane(st, 0, 1.6), pane(st, 0, 4.6)], **{("W" if k < 0 else "E"): [pane(st, 0, 4.6)]})
            drape(s, k * 5.35, -.6, 6.2, w=1.0, h=2.4, emblem=st.emblem)
        talar(s, st, -3.9, 3.9, -.2, 2.7, 4.6, 4, r=.27, order="persian")
        roof_life(s, st, 0, 4.8, top, 5.0, 3.4), badgir(s, st, 5.2, 5.6, top, 1.6, 4.2)
    channel(s, st, -.5, .5, -7.4, -2.0)
    enclosure(s, st, [(-7.0, -.6), (-7.0, -7.4), (-1.6, -7.4)], 2.2, .5, coping="stone"), enclosure(s, st, [(1.6, -7.4), (7.0, -7.4), (7.0, -.6)], 2.2, .5, coping="stone")
    for k in (-1, 1):
        s.use("fixed", st.stone), s.block(k * 1.7 - .4, k * 1.7 + .4, -7.8, -7.0, -1, 3.0, "stone", bevel=.05)
        big.cypress(s, k * 2.4, -5.4, 7.0, .6), big.cypress(s, k * 6.0, -2.2, 7.4, .6)
        if s.detail < 2:
            with s.at(k * 4.4, -4.4, 0, .1): t.garden(s, 1.7, 2.0, 4, blossom=.7)
            greenery(s, k * 7.1, -5, 1.2, 28, .6)
    colours(s, st, -5.4, 6.4, 7.6, 4.8, (2.8, 1.7), garrison=(3.0, 6.4, 7.6, 4.6))


def house_tower(s, st, variant=0):
    """Two storeys with a gallery of wood in front; shops below."""
    m = -1 if variant % 2 else 1
    floor(s, -7.2, 7.2, -7.6, 7.6, "earth", (.84, .72, .53))
    a, b = (-6.8, 3.2) if m > 0 else (-3.2, 6.8)
    c = (a + b) / 2
    first = mud(s, st, a, b, -2.6, 7.0, 4.6, crown=False, parapet=.15, S=[dict(door(st, -2.6, 2.3, 3.0), look=("dark", 0), steps=0, awning=(3.1, 2.0, .7, ("player",))), door(st, 1.2, 1.8, 3.3), pane(st, 3.6)], N=panes(st, 3, 7), E=panes(st, 3, 6), W=panes(st, 3, 6))
    top = mud(s, st, a, b, -.4, 7.0, 4.6, first, glaze=True, S=[door(st, 0, 1.7, 3.1, .05, steps=0), pane(st, -3.2, 1.4), pane(st, 3.2, 1.4)], N=panes(st, 3, 7, 1.6), E=panes(st, 2, 4, 1.6), W=panes(st, 2, 4, 1.6))
    with s.here(0, 0, first): talar(s, st, a + .2, b - .2, -2.4, -.3, 3.3, 5, r=.17, crown=False)
    g.balcony(s, st, a + .1, b - .1, -3.0, -2.5, first + .1, supports=False) if s.detail < 2 else None
    a2, b2 = (3.2, 6.9) if m > 0 else (-6.9, -3.2)
    low = mud(s, st, a2, b2, .4, 7.0, 4.0, skip="W" if m > 0 else "E", S=[door(st, 0, 1.7, 3.1)], N=[pane(st, 0)], **{("E" if m > 0 else "W"): panes(st, 2, 3)})
    badgir(s, st, a + 1.6 if m > 0 else b - 1.6, 5.4, top, 1.8, 5.0)
    roof_life(s, st, c + 1.4 * m, 3.6, top, 4.6, 4.0), roof_life(s, st, 5.1 * m, 3.8, low, 2.8, 4.0, (.18, .50, .54), False)
    if s.detail < 2:
        with s.at(c - 2.6, -4.6, 0, .1): t.vases(s, 5, 1.6, .5, tints=(TURQUOISE, t.TERRA, t.OCHRE))
        with s.at(5.0 * m, -2.0, 0, .1): t.garden(s, 1.6, 1.6, 3, blossom=.5)
        with s.at(5.2 * m, -5.4, 40, .1): t.cart(s, st.wood, load="sacks")
        with s.at(c + 3.4, -4.4, 0, .1): t.bale(s, 1.0, .7, .8, (.60, .20, .17))
        greenery(s, 7.0 * m, -1, 1.1, 26, .5), greenery(s, a - .2 if m > 0 else b + .2, 3, 1.1, 26, .3)
    big.cypress(s, 6.2 * m, -3.4, 7.8, .7), palm(s, -5.8 * m, -5.6, 8.6)
    drape(s, c + 4.3, -2.8, 4.2, w=.9, h=2.6, emblem=st.emblem)
    colours(s, st, c - 4.0 * m, 1.2, top + .7, 5.0, (2.8, 1.7), garrison=(c + 4.0 * m, 6.2, top + .7, 4.8))


def alt_house(s, st, w=19.0, d=14.0, variant=0):
    """Larger dwellings: an iwan in the middle between two wings."""
    x, y = w / 2, d / 2
    floor(s, -x + .2, x - .2, -y + .2, y - .2, "earth", (.84, .72, .53))
    q = 2.6
    top = mud(s, st, -x + .5, x - .5, .2, y - .4, 5.0, glaze=True, S=[pane(st, c) for c in (-x + 3.0, x - 3.0)] + [door(st, k * (q + 2.0), 1.7, 3.2) for k in (-1, 1)], N=panes(st, 5, w - 5), E=[pane(st, 0)], W=[pane(st, 0)])
    with s.here(0, -.5): g.arch_bay(s, 2 * q + 1.6, 7.2, 2 * q - .6, 3.6, 1.6, "plaster", st.wall_tint, None, fill=(.40, .30, .22), sides=True)
    band(s, -q - .8, q + .8, -.5, 1.0, 6.3, .8, st.frieze, st.frieze_paint, .04), s.use("fixed", st.wall_tint), s.block(-q - .8, q + .8, -.5, y - 1.0, 7.1, 7.4, "plaster", "TBNESW")
    teeth(s, st, -q - .7, q + .7, -.4, y - 1.2, 7.4, "steps", shade_of(st.wall_tint, 1.03), "plaster", wide=.8, high=.8, gap=.7, thick=.3)
    up = mud(s, st, *((-x + .7, -q - 1.2) if variant % 2 == 0 else (q + 1.2, x - .7)), 1.0, y - .6, 3.8, top, glaze=("diamonds", TURQUOISE), S=[pane(st, 0, 1.3)], N=[pane(st, 0, 1.3)], E=[pane(st, 0, 1.3)], W=[pane(st, 0, 1.3)])
    k = 1 if variant % 2 == 0 else -1
    roof_life(s, st, k * (x + q) / 2, y / 2, top, x - q - 2.6, y - 3.2), badgir(s, st, k * (x - 1.8), y - 1.8, top, 1.6, 4.4)
    enclosure(s, st, [(-x + .6, .2), (-x + .6, -y + .6), (-1.6, -y + .6)], 2.2, .5, coping=None), enclosure(s, st, [(1.6, -y + .6), (x - .6, -y + .6), (x - .6, .2)], 2.2, .5, coping=None)
    with s.at(0, -3.6, 0, .05): t.pool(s, 1.8, 1.0, st.stone, rim=.18, high=.3)
    for j in (-1, 1):
        s.use("fixed", st.wall_tint), s.block(j * 1.7 - .4, j * 1.7 + .4, -y + .2, -y + 1.0, -1, 3.0, "plaster", taper=.04)
        big.cypress(s, j * (x - 1.8), -y + 2.0, 7.4, .65)
        drape(s, j * (q + 3.6), .02, 4.4, w=1.0, h=2.6, emblem=st.emblem)
        if s.detail < 2:
            with s.at(j * (x - 4.4), -y + 2.6, 0, .1): t.garden(s, 1.7, 1.2, 3, blossom=.6)
            greenery(s, j * (x - .4), -2.4, 1.2, 26, .5)
    palm(s, -k * 4.2, -3.0, 8.0)
    clutter(s, st, [("vases", 5.6, -.9, 0), ("sacks", -5.6, -.9, 0)])
    colours(s, st, -k * (x - 1.6), y - 1.4, up + .7, 4.8, (2.8, 1.7), garrison=(k * 1.6, y - 1.8, 7.4, 4.8))


def inn(s, st, w=30.0, d=17.0):
    """A caravanserai: arches around a yard with a well, bales and hay."""
    x, y = w / 2, d / 2
    floor(s, -x + .2, x - .2, -y + .2, y - .2, "earth", (.82, .70, .52))
    top = mud(s, st, -x + .5, x - .5, y - 5.4, y - .4, 5.4, glaze=True, S=[dict(door(st, -x + 3.2 + (w - 6.4) * i / 6, 2.4, 3.5), look=("dark", 0), steps=0, arch=True) for i in range(7)], N=panes(st, 7, w - 5, 2.8), E=[pane(st, 0)], W=[pane(st, 0)])
    for k in (-1, 1):
        a, b = sorted((k * (x - .5), k * (x - 5.0)))
        mud(s, st, a, b, -y + .5, y - 5.4, 4.6, skip="N", S=[pane(st, 0)], **{("E" if k < 0 else "W"): [dict(door(st, c, 2.2, 3.3), look=("dark", 0), steps=0, arch=True) for c in (-3.2, .4, 3.8)], ("W" if k < 0 else "E"): panes(st, 3, 7)})
        a, b = sorted((k * 5.4, k * 2.2))
        gt = mud(s, st, a, b, -y + .4, -y + 3.4, 6.4, glaze=("diamonds", TURQUOISE), S=[pane(st, 0, 3.6)])
        enclosure(s, st, [(k * 5.4, -y + .8), (k * (x - 5.0), -y + .8)][::k], 3.2, .6, coping=None)
        drape(s, k * 3.8, -y + .2, 5.4, w=1.3, h=3.2, emblem=st.emblem)
        palm(s, k * 8.4, -2.6, 9.0 + k)
        with s.at(k * 6.6, 1.0, 20 * k, .1, 1.0): t.bale(s, tint=(.60, .20, .17) if k < 0 else (.20, .44, .50))
    with s.here(0, -y + .8): g.arch_bay(s, 4.6, 5.6, 3.6, 2.8, 2.0, "plaster", st.wall_tint, st.stone)
    teeth(s, st, -2.2, 2.2, -y + .8, -y + 2.6, 5.6, "steps", shade_of(st.wall_tint, 1.03), "plaster", "SN", .8, .8, .7, .3)
    roof_life(s, st, -6.4, y - 3.0, top, 6.0, 3.4), roof_life(s, st, 5.4, y - 3.0, top, 5.0, 3.4, (.18, .50, .54)), badgir(s, st, x - 2.4, y - 2.4, top, 1.9, 5.0)
    with s.at(0, -.8, 0, .1): t.well(s, .8, .8, st.stone)
    if s.detail < 2:
        with s.at(-3.6, .4, 0, .1): t.hay(s, 1.4, .9, .7)
        with s.at(3.2, -1.0, 90, .1): t.trough(s, 2.0, .7, .5, st.stone)
        with s.at(-8.0, -5.6, 30, .1): t.cart(s, st.wood, load="sacks")
        with s.at(8.2, -5.2, 0, .1): t.vases(s, 6, 1.8, .6)
        with s.at(-5.4, -3.6, 0, .1): t.rug(s, 1.3, 2.0, (.58, .18, .16))
        with s.at(5.0, 2.2, 0, .1): t.sacks(s, 5)
        greenery(s, x - .2, 2, 1.2, 26, .4), greenery(s, -x + .2, -2, 1.2, 26, .4)
    colours(s, st, -x + 1.8, y - 1.6, top + .7, 5.2, (3.0, 1.8), garrison=(1.0, y - 1.6, top + .7, 5.0))


def warehouse(s, st, size=26.0):
    """Vaulted magazines side by side."""
    x = size / 2
    floor(s, -x + .2, x - .2, -x + .2, x - .2, *st.floor)
    for i in range(4):
        a = -x + .6 + i * (size - 1.2) / 4
        b = a + (size - 1.2) / 4
        mass(s, st, a, b, -3.0, x - .5, 5.2, roof=None, skip=("W" if i else "") + ("E" if i < 3 else ""), S=[dict(gate(st, 0, 3.2, 4.2), arch=True, frame="stone", thick=.3)], N=[pane(st, 0, 3.0)], **({"W": panes(st, 4, 11, 2.8)} if i == 0 else {}), **({"E": panes(st, 4, 11, 2.8)} if i == 3 else {}))
        s.use("fixed", st.wall_tint), s.vault(a, b, -3.0, x - .5, 5.2, (b - a) * .30, "y", "clay", .1, .2, .3, 0.0, False, st.wood, True, st.wall, st.wall_tint)
        drape(s, a, -3.06, 5.0, w=1.0, h=2.8, emblem=st.emblem) if i else None
    mud(s, st, -x + .6, -x + 7.4, -x + .6, -6.6, 5.0, glaze=True, S=[door(st, 1.2, 1.8, 3.3), pane(st, -1.8)], N=[door(st, 0, 1.8, 3.3)], E=[pane(st, 0)], W=[pane(st, 0)])
    roof_life(s, st, -x + 4.0, -9.4, 5.0, 4.4, 3.4)
    if s.detail < 2:
        for i, (a, b) in enumerate(((-2.0, -5.0), (3.4, -5.4), (8.6, -5.0))):
            with s.at(a, b, 8 * i, .1): (t.vases(s, 7, 2.0, .8), t.sacks(s, 7), t.crate(s, content="fruit"))[i]
        with s.at(2.0, -10.4, 20, .1): t.cart(s, st.wood, load="sacks")
        with s.at(8.6, -10.0, -10, .1): t.timber(s, 14, 3.0)
        with s.at(10.4, -6.6, 0, .1): t.bale(s, tint=(.60, .20, .17))
        with s.at(-2.4, -9.0, 0, .1): t.blocks(s, 8, .9, st.stone)
        greenery(s, x - .3, -4, 1.3, 28, .4), greenery(s, -x + .3, 3, 1.3, 28, .4)
    palm(s, 11.2, -11.2, 9.6), palm(s, -3.4, -11.6, 8.4)
    colours(s, st, -x + 1.6, -7.8, 5.7, 5.0, (3.0, 1.8), garrison=(-x + 6.4, -x + 1.6, 5.7, 5.0))


# Work -------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def storehouse(s, st):
    floor(s, -7.4, 7.4, -7.4, 7.4, "earth", (.84, .72, .53))
    top = mud(s, st, -7.0, 7.0, .4, 7.0, 5.2, glaze=True, S=[dict(gate(st, -3.6, 3.0, 3.9), arch=True, frame="stone", thick=.3), dict(gate(st, .6, 3.0, 3.9), arch=True, frame="stone", thick=.3), door(st, 4.8, 1.7, 3.2)], N=panes(st, 4, 10, 3.0), E=[pane(st, 0)], W=[pane(st, 0)])
    talar(s, st, -6.8, -2.6, -6.4, .3, 3.2, 2, 3, r=.2, crown=False)
    with s.here(4.6, -3.4): dome(s, st.but(wall="daub"), 0, 0, 0, 2.2, 3.6)
    s.use("fixed", (.14, .10, .08)), s.block(4.0, 5.2, -5.9, -5.0, .1, 1.7, "dark")
    if s.detail < 2:
        for y, k in ((-5.0, 8), (-2.2, 9)):
            with s.at(-4.7, y, 0, .1): t.logs(s, k, 2.0, .24)
        with s.at(-.6, -2.2, 0, .1): t.vases(s, 6, 1.4, .7, tints=(TURQUOISE, t.TERRA, t.OCHRE))
        with s.at(.8, -5.6, 12, .1): t.blocks(s, 8, .9, st.stone)
        with s.at(-1.4, -4.6, -8, .1): t.ingots(s, 14)
        with s.at(1.8, -1.0, 0, .1): t.sacks(s, 5)
        with s.at(5.6, -.7, 0, .1): t.barrel(s)
        with s.at(-4.6, 4.0, 0, top, .9): t.sacks(s, 5)
        greenery(s, 7.3, 2, 1.1), greenery(s, -7.3, 4, 1.1, 24, .4)
    roof_life(s, st, 2.6, 3.8, top, 5.6, 3.6)
    drape(s, -1.5, .18, 4.6, w=1.0, h=2.8, emblem=st.emblem), drape(s, 3.0, .18, 4.6, w=1.0, h=2.8, emblem=st.emblem)
    colours(s, st, -6.2, 6.2, top + .7, 4.8, (2.6, 1.6), garrison=(6.2, 6.2, top + .7, 4.6))


def farmstead(s, st):
    """Farmhouse with a pigeon tower and a water channel between beds: the first paradise."""
    floor(s, -9.8, 9.8, -9.8, 9.8, "earth", (.80, .68, .48))
    top = mud(s, st, -9.4, 2.4, 2.6, 9.2, 5.0, glaze=True, S=[door(st, 0, 1.9, 3.3), pane(st, -3.4), dict(gate(st, 3.6, 2.6, 3.4), arch=True, frame="wood", wood=st.wood)], N=panes(st, 3, 8), E=[pane(st, 0)], W=[pane(st, 0)])
    with s.here(6.2, 5.8): n.pigeon_tower(s, 2.5, 9.6, st.wall_tint, (BLUE, (.92, .86, .74)))
    talar(s, st, -9.2, -3.2, -.2, 2.6, 3.0, 3, 1, r=.19, crown=False)
    channel(s, st, -8.8, 8.8, -3.8, -2.8), channel(s, st, -.5, .5, -9.2, -3.8)
    if s.detail < 2:
        for x, y in ((-5.0, -6.6), (4.8, -6.6)):
            with s.at(x, y, 0, .1): t.garden(s, 4.0, 2.2, 6, blossom=.10, soil=(.38, .28, .19))
        with s.at(7.4, .6, 0, .1): t.haystack(s, 1.2, 2.5)
        with s.at(3.2, -.6, 40, .1): t.cart(s, st.wood, load="hay")
        with s.at(-7.6, .8, 0, .1): t.hay(s, 1.3, .8, .7)
        with s.at(-4.6, .8, 0, .1): t.vases(s, 4, 1.2, .4)
        with s.at(.4, .8, 0, .1): t.sacks(s, 5)
        with s.at(-6.4, 6.4, 0, top, .8): t.straw_bundles(s, 5)
        greenery(s, 9.4, 2, 1.2, 28, .4), greenery(s, -9.6, 1, 1.1)
    roof_life(s, st, -1.4, 6.0, top, 5.0, 3.8), badgir(s, st, -8.0, 7.8, top, 1.6, 4.4)
    big.cypress(s, -8.8, -5.0, 8.0, .7), big.cypress(s, 8.8, -5.0, 8.4, .7), palm(s, 9.0, 9.0, 8.6), big.olive(s, 3.0, -1.8, 4.4, 1.6)
    drape(s, -5.2, 2.38, 4.6, w=1.0, h=2.6, emblem=st.emblem)
    colours(s, st, 1.4, 8.2, top + .7, 5.0, (2.6, 1.6), garrison=(-4.6, 8.2, top + .7, 4.8))


def corral(s, st):
    x, y = 9.8, 6.3
    c = st.but(wall="daub")
    floor(s, -x, x, -y, y, "earth", (.76, .63, .45), ragged=.6)
    enclosure(s, c, [(2.0, -y + .3), (x - .3, -y + .3), (x - .3, y - .3), (-x + .3, y - .3), (-x + .3, -y + .3), (-2.0, -y + .3)], 2.2, .6, "daub", c.wall_tint, None)
    for k in (-2.0, 2.0):
        s.use("fixed", c.wall_tint), s.block(k - .5, k + .5, -y - .2, -y + .8, -1, 3.2, "daub", taper=.06)
    s.use("fixed", st.wood)
    with s.here(-1.5, -y + .3, .2, 40):
        for z in (.4, 1.0, 1.6):
            s.bar(vec(0, 0, z), vec(3.0, 0, z), .12, .2, up=Z)
    top = mud(s, st, 4.2, x - .3, 1.0, y - .3, 4.0, S=[door(st, 0, 1.7, 3.1)], W=[pane(st, 0)], E=[pane(st, 0)])
    talar(s, c, -x + .6, 3.8, 2.0, y - .4, 2.9, 5, 1, r=.18, crown=False)
    if s.detail < 2:
        for a in (-7.4, -4.4, -1.2):
            with s.at(a, 4.6, 0, .1): t.hay(s, 1.3, .8, .7)
        with s.at(-3.6, -.6, 0, .1): t.trough(s, 2.4, .7, .5, st.stone)
        with s.at(6.8, -2.6, 0, .1): t.haystack(s, 1.1, 2.3)
        with s.at(-7.6, -3.6, 0, .1): t.hay(s, 1.2, .9, .6)
        greenery(s, x, -1, 1.1), greenery(s, -x, 2, 1.1, 24, .3)
    roof_life(s, st, 6.8, 3.4, top, 3.8, 3.2, "player", False), palm(s, 8.6, -4.8, 8.4)
    drape(s, 5.2, .8, 3.7, w=1.0, h=2.3, emblem=st.emblem)
    colours(s, st, -2.0, -y + .3, 3.2, 4.8, (2.6, 1.6), garrison=(2.0, -y + .3, 3.2, 4.8))


def forge(s, st):
    floor(s, -10.6, 10.6, -10.6, 10.6, *st.floor)
    top = mud(s, st, -10.3, 10.3, 3.6, 10.3, 5.4, glaze=True, S=[door(st, 6.8, 1.9, 3.4), pane(st, 4.2), door(st, -8.0, 1.9, 3.4)], N=panes(st, 5, 16, 2.8), E=[pane(st, 0)], W=[pane(st, 0)])
    talar(s, st, -9.8, 3.4, -5.6, 3.5, 4.6, 4, 2, r=.30, order="persian")
    for x in (-7.0, -1.2):
        with s.at(x, 1.2, 0, .1): t.hearth(s, 2.2, 1.7, .9, (.76, .58, .40), 6.6, "mudbrick")
    for x, y in ((6.2, -.8), (8.4, .8)):
        with s.here(x, y, .1):
            s.use("fixed", (.72, .48, .34)), s.lathe(vec(0, 0, 0), [(1.1, 0), (1.0, 1.2), (.62, 2.4), (.42, 2.7), (.32, 2.6)], "daub", s.segments(14, 8, 5))
            with s.here(0, 0, 2.3): t.embers(s, .42)
            s.use("fixed", (.12, .08, .06)), s.block(-.30, .30, -1.12, -.9, .1, .7, "dark")
    if s.detail < 2:
        for x, y, a in ((-6.8, -2.8, 20), (-1.2, -2.6, -15), (1.6, -4.2, 60)):
            with s.at(x, y, a, .1): t.anvil(s)
        with s.at(-9.0, .4, 90, .1): t.bellows(s)
        with s.at(1.8, 1.2, 0, .1): t.grindstone(s)
        with s.at(9.0, -5.6, -90, .1): t.spear_rack(s, 2.8, 9, 3, (28, 30, 29))
        for y in (-7.4, -3.4):
            with s.at(5.4, y, -60, .1): t.armour_stand(s)
        with s.at(3.6, -8.6, 10, .1): t.ingots(s, 15)
        with s.at(-8.4, -8.4, 0, .1): t.trough(s, 1.9, .7, .6, st.stone)
        with s.at(-3.6, -8.4, 12, .1): t.firewood(s, 2.2, 5)
        with s.at(8.4, -8.8, 0, .1): t.vases(s, 4, 1.4, .5)
        greenery(s, 10.6, 5, 1.2, 28, .4), greenery(s, -10.6, 1, 1.2, 28, .4)
    roof_life(s, st, -5.4, 7.0, top, 5.0, 4.0), badgir(s, st, 8.6, 8.4, top, 1.9, 4.8)
    big.cypress(s, 9.6, -2.6, 8.0, .7)
    shields_on(s, st, [(-5.4, 3.36, 4.0, 0), (1.4, 3.36, 4.0, 0)], .9)
    drape(s, 9.0, 3.36, 4.8, w=1.2, h=2.8, emblem=st.emblem)
    colours(s, st, 1.4, 9.2, top + .7, 5.4, (3.0, 1.8), garrison=(-9.2, 9.2, top + .7, 5.2))


def market(s, st):
    """The bazaar: a domed crossing in the middle, arcades with shops, carpets and spices."""
    x = 12.8
    floor(s, -x, x, -x, x, *st.floor)
    shop = lambda c, w=2.4: dict(door(st, c, w, 3.4), look=("dark", 0), steps=0, arch=True)
    top = mud(s, st, -x + .3, x - .3, 6.0, x - .3, 5.6, glaze=True, S=[shop(c) for c in (-10.4, -6.8, 6.8, 10.4)], N=panes(st, 6, 20, 3.0), E=[pane(st, 0)], W=[pane(st, 0)])
    for k in (-1, 1):
        a, b = sorted((k * (x - .3), k * (x - 5.2)))
        low = mud(s, st, a, b, -8.6, 6.0, 4.8, skip="N", glaze=("diamonds", TURQUOISE), S=[pane(st, 0)], **{("E" if k < 0 else "W"): [dict(shop(c), awning=(3.2, 2.0, .7, ("player",) if (i + (k > 0)) % 2 else ("fixed", (.88, .72, .40)))) for i, c in enumerate((-4.6, 0, 4.6))], ("W" if k < 0 else "E"): panes(st, 4, 10)})
        roof_life(s, st, k * (x - 2.8), -1.6, low, 3.4, 5.4, "player" if k > 0 else (.18, .50, .54))
        s.flag(vec(k * (x - 1.0), -x + 1.4, 0), 10.0, (1.8, 4.2), 0, hang=True, emblem=st.emblem, r=.12)
        badgir(s, st, k * (x - 2.2), x - 2.4, top, 1.9, 5.0)
    # the domed hall
    with s.here(0, 7.0):
        mass(s, st, -4.4, 4.4, -4.4, 4.4, 8.4, roof="flat", parapet=.6, merlon=False, base=("ashlar", STONE, 1.2), S=[dict(gate(st, 0, 4.2, 6.2), arch=True, frame="stone", thick=.4)], E=[pane(st, 0, 6.2)], W=[pane(st, 0, 6.2)], N=[dict(gate(st, 0, 3.4, 5.0), arch=True, frame="stone", thick=.4)])
        band(s, -4.4, 4.4, -4.4, 4.4, 7.2, 1.0, "rosettes", BLUE, .05), teeth(s, st, -4.4, 4.4, -4.4, 4.4, 9.0, "steps", shade_of(st.wall_tint, 1.03), "plaster", wide=.9, high=.9, gap=.7, thick=.35)
        dome(s, st, 0, 0, 8.6, 3.9, 3.8, TURQUOISE)
        for k in (-1, 1):
            drape(s, k * 3.4, -4.44, 7.0, w=1.2, h=3.6, emblem=st.emblem)
    goods = [("fruit", "figs", "grain", "olives"), ("grain", "olives", "oranges", "figs"), ("grain", "grain", "figs", "apples")]
    for i, (a, b, r, cloth) in enumerate(((-4.2, -9.6, 6, "player"), (4.4, -9.4, -8, (.18, .50, .54)), (0, -2.6, 180, "player"))):
        with s.at(a, b, r, .1, 1.08): t.stall(s, 3.0, 2.0, 2.7, cloth, goods=goods[i], wood=st.wood)
    with s.at(0, -6.0, 0, .05): t.pool(s, 1.6, .8, st.stone, rim=.2, high=.3)
    if s.detail < 2:
        for i, (a, b, c) in enumerate(((-3.4, -5.6, (.58, .16, .15)), (3.6, -5.8, (.16, .30, .46)), (-1.4, -11.2, (.60, .34, .14)), (1.6, -11.4, (.46, .14, .24)))):
            with s.at(a, b, 8 * (i - 1), .1): t.rug(s, 1.3, 1.9, c)
        with s.at(-5.4, 2.6, 0, .1): t.vases(s, 7, 2.0, .8, tints=(TURQUOISE, BLUE, t.OCHRE))
        with s.at(5.6, 2.4, 0, .1): t.sacks(s, 6)
        with s.at(-8.4, -11.0, 40, .1): t.cart(s, st.wood, load="sacks")
        with s.at(8.6, -11.0, 0, .1): t.bale(s, tint=(.60, .20, .17)), t.bale(s, 1.0, .7, 1.2, "player")
        greenery(s, x, 8, 1.3, 30, .5), greenery(s, -x, 2, 1.3, 30, .5)
    big.cypress(s, -6.6, -6.4, 8.6, .75), big.cypress(s, 6.6, -6.4, 8.6, .75)
    colours(s, st, -5.8, x - 1.6, top + .7, 5.6, (3.2, 1.9), garrison=(5.8, x - 1.6, top + .7, 5.4))


# Soldiers -------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def barracks(s, st):
    """Quarters of the Immortals: a gate with glazed guards, a yard, two storeys behind."""
    x = 9.4
    floor(s, -x, x, -x, x, "earth", (.84, .72, .53))
    top = mud(s, st, -x + .2, x - .2, 3.4, x - .2, 8.4, glaze=True, S=[door(st, 0, 2.2, 3.8), pane(st, -4.4), pane(st, 4.4)] + panes(st, 5, 13, 5.6), N=panes(st, 5, 13, 5.6), E=panes(st, 2, 3, 5.6), W=panes(st, 2, 3, 5.6))
    for k in (-1, 1):
        a, b = sorted((k * (x - .2), k * (x - 3.8)))
        low = mud(s, st, a, b, -5.4, 3.4, 4.6, skip="N", **{("E" if k < 0 else "W"): [door(st, c, 1.7, 3.2) for c in (-2.4, 2.2)] + [pane(st, 0)], ("W" if k < 0 else "E"): panes(st, 3, 6)})
        a, b = sorted((k * 5.4, k * 2.1))
        mud(s, st, a, b, -x + .3, -5.8, 7.6, glaze=("diamonds", TURQUOISE), S=[], N=[pane(st, 0, 4.6)], pier=False)
        archers(s, a + .4, b - .4, -x + .26, 1.7, 3.6)
        enclosure(s, st, [(k * 5.4, -x + .8), (k * (x - .5), -x + .8)][::k], 3.2, .6, coping=None), enclosure(s, st, [(k * (x - .5), -x + .8), (k * (x - .5), -5.4)][::k], 3.2, .6, coping=None)
        roof_life(s, st, k * (x - 2.0), -1.4, low, 2.6, 4.4, "player" if k > 0 else (.18, .50, .54), False)
        big.cypress(s, k * (x - 1.6), -7.2, 7.4, .65)
    with s.here(0, -x + 1.0): g.arch_bay(s, 4.4, 6.4, 3.4, 2.9, 1.8, "plaster", st.wall_tint, st.stone)
    band(s, -2.1, 2.1, -x + 1.0, -x + 2.4, 5.3, .8, "rosettes", BLUE, .05, "SN"), teeth(s, st, -2.1, 2.1, -x + 1.0, -x + 2.6, 6.4, "steps", shade_of(st.wall_tint, 1.03), "plaster", "SN", .8, .8, .7, .3)
    talar(s, st, -3.4, 3.4, 1.0, 3.3, 4.4, 4, 1, r=.24, order="persian")
    if s.detail < 2:
        for a, b in ((-2.6, -2.8), (2.6, -2.8)):
            with s.at(a, b, 0, .1): t.dummy(s)
        with s.at(-4.4, .8, 0, .1): t.spear_rack(s, 1.8, 7, 2, (28, 30))
        with s.at(4.4, .8, 0, .1): t.spear_rack(s, 1.8, 7, 2, (30, 28))
        with s.at(0, -.6, 0, .1): t.brazier(s, 1.3)
        with s.at(5.0, -5.6, 0, .1): t.vases(s, 3, 1.0, .4)
        greenery(s, x, 1, 1.2, 26, .4), greenery(s, -x, -3, 1.2, 26, .4)
    roof_life(s, st, 0, 6.6, top, 7.0, 4.0)
    drape(s, -2.4, 3.18, 7.8, w=1.2, h=2.6, emblem=st.emblem), drape(s, 2.4, 3.18, 7.8, w=1.2, h=2.6, emblem=st.emblem)
    colours(s, st, -8.2, 8.2, top + .7, 5.4, (3.2, 1.9), garrison=(8.2, 8.2, top + .7, 5.4))


def shooting(s, st):
    """Where the best archers of the world learn."""
    floor(s, -12.3, 12.3, -12.3, 12.3, "earth", (.82, .71, .50), ragged=.6)
    enclosure(s, st, [(12.0, -6.6), (12.0, 12.0), (-12.0, 12.0), (-12.0, -6.6)], 2.8, .7, "daub", CLAY.wall_tint, None)
    top = mud(s, st, -12.0, -4.8, -12.0, -6.2, 5.6, glaze=True, S=[door(st, 1.6, 1.8, 3.4), pane(st, -1.8)], N=[door(st, 0, 1.8, 3.4)], W=[pane(st, 0)], E=[pane(st, 0, 3.4)])
    r = talar(s, st, -4.6, 11.8, -11.4, -6.6, 4.2, 6, 2, r=.27, order="persian")
    roof_life(s, st, -8.4, -9.0, top, 4.8, 3.6)
    for x in (-8.4, -2.8, 2.8, 8.4):
        with s.at(x, 9.4, s.chance(-4, 4), .1, 1.1): t.butt(s, .85)
    if s.detail < 2:
        for x in (-5.6, 5.6):
            with s.at(x, 6.4, 0, .1): t.dummy(s)
        for x in (-2.6, 2.6, 8.0):
            with s.at(x, -5.4, 0, .1): t.barrel(s, .32, .8, st.wood)
            s.use("fixed", (.86, .78, .62))
            for i in range(9):
                a, q = s.chance(0, 6.3), s.chance(0, .32)
                s.bar(vec(x + math.cos(a) * q, -5.4 + math.sin(a) * q, .6), vec(x + math.cos(a) * q * 2, -5.4 + math.sin(a) * q * 2, 2.5), .05, .05)
        with s.at(-10.6, -1.0, 90, .1): t.spear_rack(s, 2.4, 6, 2, (30, 29))
        with s.at(10.6, 1.0, -90, .1): t.bench(s, 2.2)
        with s.at(4.0, -9.0, 0, .1): t.rug(s, 1.4, 2.2, (.58, .16, .15))
        with s.at(9.4, -9.0, 0, .1): t.table(s, 1.6, .8, .8)
        greenery(s, 12.2, 8, 1.2, 28, .4), greenery(s, -12.2, 4, 1.2, 28, .3)
    for x, y in ((-10.6, 10.4), (10.6, 10.4), (-10.6, 3.4), (10.8, -4.6)):
        big.cypress(s, x, y, 8.4, .7)
    drape(s, -10.8, -12.2, 5.0, w=1.1, h=2.8, emblem=st.emblem), drape(s, -5.9, -12.2, 5.0, w=1.0, h=2.8, emblem=st.emblem)
    colours(s, st, -11.2, -7.0, top + .7, 5.4, (3.0, 1.8), garrison=(11.6, 11.6, 2.8, 5.6))


def stable(s, st, elephants=False):
    x, y = (15.4, 14.4) if elephants else (10.8, 9.8)
    floor(s, -x, x, -y, y, "earth", (.80, .67, .48))
    wide, tall, storey = (4.0, 6.0, 7.8) if elephants else (2.2, 3.4, 4.8)
    box = lambda c: dict(gate(st, c, wide, tall), arch=True, frame="stone", thick=.3, deep=.9)
    deep = 7.4 if elephants else 5.4
    count = 5 if not elephants else 4
    top = mud(s, st, -x + .3, x - .3, y - .3 - deep, y - .3, storey, glaze=True, S=[box((-1 + 2 * (i + .5) / count) * (x - (5.6 if elephants else 4.6))) for i in range(count)], N=panes(st, 5, 2 * x - 6, storey * .6), E=[pane(st, 0, storey * .6)], W=[pane(st, 0, storey * .6)])
    side, long = (6.2 if elephants else 4.4), 2 * y - .6 - deep
    g0 = x - .3 - side
    for k in (-1, 1):
        a, b = sorted((k * (x - .3), k * g0))
        m = 3
        low = mud(s, st, a, b, -y + .3, y - .3 - deep, storey - 1.0, skip="N", glaze=("diamonds", TURQUOISE), S=[pane(st, 0)], **{("E" if k < 0 else "W"): [dict(box((-1 + 2 * (i + .5) / m) * (long / 2 - .3)), h=tall - (.6 if elephants else .2)) for i in range(m)], ("W" if k < 0 else "E"): panes(st, 3, long - 4, 3.0)})
        roof_life(s, st, k * (x - .3 - side / 2), -y + 5.0, low, side - 1.4, 4.4, "player" if k > 0 else (.18, .50, .54))
        for q in (-1, 1):
            drape(s, k * (x - .3 - side / 2) + q * 1.5, -y + .1, storey - 1.8, w=1.1, h=2.8, emblem=36 if elephants else 5)
        enclosure(s, st, [(k * 3.0, -y + .8), (k * g0, -y + .8)][::k], 2.8, .6, coping=None)
        s.use("fixed", STONE), s.block(k * 3.0 - .6, k * 3.0 + .6, -y + .1, -y + 1.5, -1, 4.0, "ashlar_fine", bevel=.05)
        with s.here(k * 3.0, -y + .8, 4.0, 0, .7): t.animal(s, "bull" if elephants else "horse", .8, (.84, .80, .72), "stone")
        big.cypress(s, k * (g0 - 1.0), y - deep - 1.6, 8.4, .7)
    if s.detail < 2:
        with s.at(0, -1.0, 0, .1): t.pool(s, 3.0 if elephants else 2.0, 1.6 if elephants else 1.0, st.stone, rim=.22, high=.4, lilies=False)
        with s.at(-g0 + 2.0, -y + 4.4, 0, .1): t.haystack(s, 1.2, 2.6)
        with s.at(g0 - 2.0, -y + 4.0, 10, .1): t.hay(s, 1.4, .9, .8)
        with s.at(2.6, y - deep - 1.5, 0, .1): t.sacks(s, 4)
        with s.at(-2.6, y - deep - 1.4, 0, .1): t.vases(s, 3, 1.2, .3)
        greenery(s, x, y * .5, 1.2, 28, .4), greenery(s, -x, 0, 1.2, 28, .4)
    roof_life(s, st, 0, y - .3 - deep / 2, top, 7.0, deep - 2.4)
    colours(s, st, -x + 1.6, y - 1.6, top + .7, 5.4, (3.2, 1.9), garrison=(x - 1.6, y - 1.6, top + .7, 5.4))


def arsenal(s, st):
    floor(s, -14.8, 14.8, -14.8, 14.8, "earth", (.82, .70, .52))
    big_gate = lambda c, w=4.8, t_=6.2: dict(gate(st, c, w, t_), arch=True, frame="stone", thick=.4)
    top = mud(s, st, -14.4, 2.0, -2.6, 14.4, 8.6, glaze=True, S=[big_gate(-4.0), big_gate(3.8)], W=panes(st, 5, 13, 5.4), N=panes(st, 4, 11, 5.4), E=[door(st, -6.0, 2.0, 3.6), pane(st, 1, 5.6)])
    low = mud(s, st, 2.0, 14.4, 6.0, 14.4, 5.4, skip="W", glaze=("diamonds", TURQUOISE), S=[big_gate(1.6, 3.4, 4.0), pane(st, -3.6)], N=panes(st, 3, 8), E=[pane(st, 0)])
    talar(s, st, 3.0, 14.2, -.4, 5.9, 4.2, 4, 2, r=.26, crown=False)
    with s.here(-9.8, -8.8, .1, 8): h.engine_frame(s, st)
    with s.at(3.4, -9.4, -90, .1, 1.1): t.crane(s, 6.0, 3.6, st.wood)
    if s.detail < 2:
        with s.at(11.0, -11.6, 4, .1): t.timber(s, 18, 3.6)
        with s.at(11.4, -7.4, -4, .1): t.logs(s, 9, 3.6, .28, peeled=True)
        for i in range(3):
            with s.at(13.4, -3.4 + .8 * i, 72, .1): t.wheel(s, .9)
        with s.at(-3.4, -12.8, 10, .1): t.blocks(s, 7, .8, st.stone)
        with s.at(5.8, 2.6, 0, .1): t.table(s, 2.4, 1.0, .9)
        with s.at(9.6, 2.4, 10, .1): t.anvil(s)
        with s.at(12.4, 4.6, 0, .1): t.spear_rack(s, 2.0, 7, 0)
        with s.at(-5.0, -5.4, 0, .1): t.boulders(s, 7, .3, .7)
        with s.at(7.4, -13.4, 20, .1): t.crate(s)
        with s.at(-13.4, -5.4, 0, .1): t.vases(s, 4, 1.4, .4)
        greenery(s, 14.8, 8, 1.4, 30, .4), greenery(s, -14.8, 2, 1.4, 30, .4)
    roof_life(s, st, -8.0, 8.4, top, 6.4, 5.0), badgir(s, st, 12.4, 12.4, low, 2.0, 5.0)
    big.cypress(s, 13.4, -13.6, 8.8, .75), palm(s, -13.6, -13.0, 8.4)
    drape(s, -6.3, -2.82, 7.6, w=1.4, h=3.6, emblem=st.emblem), drape(s, -13.2, -2.82, 7.6, w=1.1, h=3.6, emblem=st.emblem), drape(s, .9, -2.82, 7.6, w=1.1, h=3.6, emblem=st.emblem)
    colours(s, st, -13.0, 13.0, top + .7, 6.0, (3.6, 2.1), garrison=(.8, 13.0, top + .7, 5.6))


def tower(s, st, glazed=False):
    """A tower with false windows as at Naqsh-e Rostam, or one of Babylon in blue tiles."""
    floor(s, -4.9, 4.9, -4.9, 4.9, *st.floor)
    slit = lambda c, z, a=.55, b=1.5: dict(c=c, z=z, w=a, h=b, look=("windows", 12), frame="none", deep=.6, sill=False)
    w, high = 4.2, 15.0
    c = st.but(wall="glazed", wall_tint=(.13, .30, .52), base="ashlar", base_tint=STONE) if glazed else st.but(wall="brick", wall_tint=(.88, .72, .52), base="ashlar", base_tint=STONE)
    for i in range(3):
        s.use("fixed", STONE), s.block(-w - .7 + .3 * i, w + .7 - .3 * i, -w - .7 + .3 * i, w + .7 - .3 * i, -1 if i == 0 else .4 * i - .02, .4 * (i + 1), "stone")
    top = mass(s, c, -w, w, -w, w, high, .0, roof="flat", parapet=1.0, merlon=False, base=False, batter=.30, S=[door(st, 0, 1.9, 3.4, 1.2, steps=0), slit(-2.4, 8.4), slit(2.4, 8.4)], E=[slit(0, 6), slit(0, 10.8)], N=[slit(0, 6), slit(0, 10.8)], W=[slit(0, 6), slit(0, 10.8)])
    q = w - .3
    for z, name, tint in ((5.6, "rosettes", GOLD if glazed else BLUE), (high - 1.9, "beasts_walking" if glazed else "rosettes", GOLD if glazed else BLUE)):
        b = w - .30 * z / high
        band(s, -b, b, -b, b, z, 1.0, name, tint, .06)
    if s.detail < 2:
        for a in range(4):
            with s.here(0, 0, 0, 90 * a):
                for x in (-3.4, -1.3, 1.3, 3.4) if not glazed else (-3.3, 3.3):
                    s.use("fixed", shade_of(c.wall_tint, 1.06) if not glazed else (.88, .68, .30)), s.block(x - .42, x + .42, -w + .04, -w + .34, 6.8, high - 2.1, "plaster" if not glazed else "glazed", "ESW")
                if glazed:
                    s.use("fixed", (1, 1, 1)), s.quad(vec(-2.4, -w + .12, 7.0), vec(2.4, -w + .12, 7.0), vec(2.4, -w + .2, 9.4), vec(-2.4, -w + .2, 9.4), "beasts_walking", 1, 1)
    ledge(s, -q, q, -q, q, high - .4, .4, .35, STONE)
    teeth(s, st, -q, q, -q, q, top + 1.0, "steps", (.90, .72, .36) if glazed else shade_of(st.wall_tint, 1.03), "glazed" if glazed else "plaster", wide=1.0, high=1.2, gap=.7, thick=.45)
    s.use("fixed", st.wood)
    for x in (-2.0, 2.0):
        for y in (-2.0, 2.0):
            s.pole(vec(x, y, top), vec(x, y, top + 3.4), .17, .15)
    n.shade_roof(s, -2.6, 2.6, -2.6, 2.6, top + .9, 2.8, cloth="player", lean=.3)
    with s.at(0, 0, 0, top, .8): t.brazier(s, 1.2)
    if s.detail < 2:
        with s.at(3.4, -5.4, 20, .1): t.vases(s, 3, 1.0, .3)
        greenery(s, 4.9, 2.6, 1.1, 26, .3), greenery(s, -4.9, -1.0, 1.1, 26, .3)
    for a in (0, 90, 180, 270):
        with s.here(0, 0, 0, a): drape(s, 0, -w + .10, high - 2.2, w=1.6, h=3.8, emblem=st.emblem)
    colours(s, st, q - .7, q - .7, top + .8, 6.2, (3.0, 1.8), garrison=(-q + .7, q - .7, top + .8, 6.2))


def fortress(s, st):
    """The citadel of a satrap: brick walls with stepped teeth, a gate with bulls, a keep under blue tiles."""
    floor(s, -14.8, 14.8, -14.8, 14.8, *st.floor)
    f = st.but(fort="brick", fort_tint=(.88, .71, .50), base="ashlar", base_tint=STONE, frieze="rosettes")
    g.fort_ring(s, f, 13.4, 12.8, walk=9.6, tower=3.0, high=14.8, gate_w=2.5, gate_h=6.8, gate_top=12.6, base=2.4, arch=True, batter=.3)
    for x in (-1, 1):
        for y in (-1, 1):
            with s.here(x * (13.4 - 2.16), y * (12.8 - 1.8)): band(s, -2.75, 2.75, -2.75, 2.75, 12.4, 1.0, "rosettes", BLUE, .06)
        with s.here(x * 4.0, -15.0, .1, 0, .74): lamassu(s)
        archers(s, x * 4.0 - 1.4, x * 4.0 + 1.4, -14.26, 5.2, 3.4)
    s.use("fixed", STONE), s.block(-7.4, 7.4, -1.8, 9.4, -1, 1.4, "ashlar_fine", cap_strip="paving", bevel=.08)
    grand_stair(s, st, 0, -1.8, 11.0, 1.4, 1.8)
    with s.here(0, 0, 1.4):
        first = mud(s, st, -7.0, 7.0, 1.2, 9.0, 8.4, glaze=True, foot=False, S=[door(st, 0, 2.4, 4.4, .05, steps=0)] + panes(st, 4, 9.6, 5.6), N=panes(st, 5, 11, 5.6), E=panes(st, 3, 5.4, 5.6), W=panes(st, 3, 5.4, 5.6))
        second = mud(s, st, -4.8, 4.8, 2.0, 8.4, 5.4, first, glaze=("beasts_walking", GOLD), S=[door(st, 0, 1.7, 3.1, .05, steps=0), pane(st, -2.8, 1.8), pane(st, 2.8, 1.8)], N=panes(st, 3, 6, 1.8), E=panes(st, 2, 3.4, 1.8), W=panes(st, 2, 3.4, 1.8))
        talar(s, st, -5.0, 5.0, -1.4, 1.3, 5.2, 4, 1, r=.34, order="persian")
        roof_life(s, st, 0, 5.2, second, 5.4, 4.0)
        for k in (-1, 1):
            drape(s, k * 2.9, .98, 7.6, w=1.3, h=3.2, emblem=st.emblem)
        colours(s, st, -3.8, 7.6, second + .7, 6.4, (4.2, 2.4), garrison=(3.8, 7.6, second + .7, 6.2))
    for k in (-1, 1):
        a, b = sorted((k * 11.0, k * 8.0))
        low = mud(s, st, a, b, 2.4, 10.4, 4.6, S=[door(st, 0, 1.7, 3.2)], N=[pane(st, 0)], pier=False)
        big.cypress(s, k * 8.6, -.6, 8.4, .7), big.cypress(s, k * 9.0, -4.2, 8.4, .7)
        if s.detail < 2:
            with s.at(k * 9.4, -7.6, -90 * k, .1): t.spear_rack(s, 2.6, 8, 3, (28, 30, 29))
            with s.at(k * 4.4, -7.4, 0, .1): t.dummy(s)
            with s.at(k * 9.4, 6.0, 0, low, .8): t.sacks(s, 4) if k > 0 else t.vases(s, 5, 1.2, .6)
            greenery(s, k * 14.0, 3, 1.3, 28, .3)


# The harbour, the ice house --------------------------------------------------------------------------------------------------------------------------------------------------------

def dock(s, st, w=23.5, d=16.0):
    x, y, z = w / 2, d / 2 + 2.0, 1.6
    s.use("fixed", shade_of(STONE, .94)), s.block(-x + .4, x - .4, -1.2, y - .3, -5, z, "ashlar", cap_strip="paving", bevel=.08)
    s.use("fixed", STONE), s.block(-x + .1, x - .1, -1.7, -.7, -5, z + .12, "stone", bevel=.06, split=4)
    big.pier(s, -x + 1.2, -x + 4.8, -y + .4, -1.4, z), big.pier(s, 2.6, 6.2, -y + 1.0, -1.4, z)
    with s.here(0, 0, z):
        top = mud(s, st, -x + .8, .2, 3.2, y - .8, 5.8, glaze=True, S=[dict(gate(st, -2.4, 2.8, 3.8), arch=True, frame="stone", thick=.3), door(st, 2.8, 1.7, 3.2, .05, steps=0)], N=panes(st, 3, 7, 2.8), E=[pane(st, 0)], W=[pane(st, 0)])
        talar(s, st, 1.0, x - .8, 2.4, y - .8, 4.4, 3, 2, r=.30, order="persian")
        roof_life(s, st, -4.0, 6.2, top, 5.0, 3.6), palm(s, x - 1.4, y - 1.2, 8.8)
        drape(s, -x + 1.9, 2.98, 5.2, w=1.0, h=2.8, emblem=st.emblem), drape(s, -.8, 2.98, 5.2, w=1.0, h=2.8, emblem=st.emblem)
    for i in range(2):
        with s.here(3.8 + i * 4.8, 6.0, z + .1, 0, 1.25): t.boat(s, 6.0, 1.7, (.60, .42, .26), "player" if i else (.18, .50, .54), oars=False, swim=False)
    with s.here(-1.8, -6.0, .15, 6, 1.4): t.boat(s, 5.4, 1.7)
    with s.here(9.2, -5.4, .15, -4, 1.2): t.boat(s, 4.6, 1.5, (.40, .30, .22), (.88, .72, .40))
    with s.at(-3.4, .6, 180, z, .85): t.crane(s, 5.6, 3.0, st.wood)
    if s.detail < 2:
        with s.at(-x + 2.0, 1.4, 90, z): t.fish_rack(s, 2.0, 1.6)
        with s.at(-6.4, 1.6, 5, z): t.vases(s, 6, 1.8, .7)
        with s.at(.8, 1.0, 0, z): t.sacks(s, 5)
        with s.at(4.4, -6.6, 0, z): t.crate(s, content="fish")
        with s.at(-x + 3.0, -6.4, 0, z): t.basket(s, content="fish")
        with s.at(x - 1.2, 1.4, 90, z): t.net(s, 2.0, 1.4)
        for q in (-8.0, -1.0, 8.6):
            with s.at(q, -1.1, 0, z): t.bollard(s)
    s.flag(vec(-x + 1.6, -y + 1.0, z), 7.4, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.12), s.flag(vec(5.8, -y + 1.6, z), 7.4, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.12)
    colours(s, st, -x + 1.8, y - 1.8, z + top + .7, 5.2, (3.0, 1.8), garrison=(-.8, y - 1.8, z + top + .7, 5.0))


def ice_house(s, st):
    """A yakhchal: a stepped dome over a pit full of ice, a shadow wall, shallow pools that freeze at night."""
    disc(s, 9.8, "earth", (.82, .70, .52), .10)
    c = (.88, .73, .52)
    k = s.segments(36, 20, 11)
    with s.here(0, 1.6):
        profile = [(6.4, -1)]
        steps = 9 if s.detail < 2 else 4
        for i in range(steps):
            f0, f1 = i / steps, (i + 1) / steps
            r0, r1 = 6.4 * (1 - f0 ** 1.35) + .5 * f0, 6.4 * (1 - f1 ** 1.35) + .5 * f1
            profile += [(r0, 10.4 * f0 + .9), (r0 - .10, 10.4 * f1 + .55), (r1 + .02, 10.4 * f1 + .72)]
        s.use("fixed", c), s.lathe(vec(0, 0, 0), profile + [(.5, 11.4), (.02, 11.5)], "daub", k)
        s.use("fixed", TURQUOISE), s.lathe(vec(0, 0, 0), [(6.46, .25), (6.46, .85)], "rosettes", k)
        s.use("fixed", (.14, .10, .08)), s.block(-.28, .28, -.28, .28, 11.4, 11.9, "dark")
        with s.here(0, -6.3): g.arch_bay(s, 3.4, 4.4, 1.9, 2.1, 1.6, "plaster", st.wall_tint, STONE, fill=(.16, .13, .12), sides=True)
        s.use("fixed", st.wall_tint), s.block(-1.7, 1.7, -6.3, -4.2, 4.4, 4.7, "plaster", "TBNESW"), teeth(s, st, -1.7, 1.7, -6.3, -4.4, 4.7, "steps", st.wall_tint, "plaster", "SEW", .7, .7, .5, .3)
        for q in (-1, 1):
            drape(s, q * 2.6, -6.0, 3.6, turn=q * 24, w=1.0, h=2.4, emblem=st.emblem)
    s.use("fixed", c)                                # the wall that throws the shadow
    for a, b in (((8.8, -6.0), (8.8, 5.0)),):
        s.block(8.4, 9.2, -6.0, 5.0, -1, 5.4, "daub", taper=.18, split=3)
        teeth(s, st, 8.4, 9.2, -6.0, 5.0, 5.4, "steps", c, "daub", "E", .8, .7, .8, .3)
    for i in range(2):
        with s.at(-4.4 + i * 4.6, -7.4 + .3 * i, 0, .02): t.pool(s, 2.2, .9, STONE, (.62, .80, .86), .16, .22, False)
    if s.detail < 2:
        with s.at(4.8, -7.0, 0, .1): t.blocks(s, 7, .7, (.80, .92, .98), "marble")
        with s.at(5.6, -4.4, 30, .1): t.cart(s, st.wood, load="hay")
        with s.at(-7.6, -2.6, 0, .1): t.vases(s, 5, 1.4, .6, tints=(TURQUOISE, t.TERRA))
        with s.at(-7.4, 1.4, 0, .1): t.straw_bundles(s, 5)
        greenery(s, -8.6, 4.6, 1.2, 28, .4), greenery(s, 6.6, 7.4, 1.2, 28, .4)
    big.cypress(s, -7.8, -5.4, 7.6, .65), palm(s, -6.6, 7.4, 8.4)
    colours(s, st, 8.8, 4.0, 5.4, 6.0, (3.0, 1.8), garrison=(8.8, -5.0, 5.4, 6.0))


# Palaces --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def apadana(s, st, x0, x1, y0, y1, high, nx, ny, z=0.0, r=.5, skip=()):
    """A roof of cedar on a forest of columns with bulls."""
    top = z + high
    for i in range(nx):
        for j in range(ny):
            if (i, j) in skip or s.detail == 2 and 0 < i < nx - 1 and 0 < j < ny - 1:
                continue
            s.column(vec(x0 + r * 1.8 + (x1 - x0 - 3.6 * r) * i / max(nx - 1, 1), y0 + r * 1.8 + (y1 - y0 - 3.6 * r) * j / max(ny - 1, 1), z), high, r, "persian", st.column, None, second=st.more["capital"])
    s.use("fixed", st.wood), s.block(x0 - .3, x1 + .3, y0 - .3, y1 + .3, top, top + .6, "wood", "TBNESW")
    if s.detail < 2:
        s.use("fixed", (.30, .40, .52)), s.quad(vec(x0, y1, top - .02), vec(x1, y1, top - .02), vec(x1, y0, top - .02), vec(x0, y0, top - .02), "coffers", max(1, round((x1 - x0) / 4)), max(1, round((y1 - y0) / 4)))
        s.use("fixed", shade_of(st.wood, 1.1))
        for i in range(round((x1 - x0) / 1.2) + 1):
            x = x0 + (x1 - x0) * i / round((x1 - x0) / 1.2)
            s.bar(vec(x, y0 - .75, top + .82), vec(x, y0 + .8, top + .82), .30, .38, "wood"), s.bar(vec(x, y1 + .75, top + .82), vec(x, y1 - .8, top + .82), .30, .38, "wood")
    s.use("fixed", BLUE), s.block(x0 - .4, x1 + .4, y0 - .4, y1 + .4, top + 1.0, top + 1.9, "beasts_walking", "NESW", tint=GOLD)
    band(s, x0 - .4, x1 + .4, y0 - .4, y1 + .4, top + 1.0, .3, "rosettes", BLUE, .03), band(s, x0 - .4, x1 + .4, y0 - .4, y1 + .4, top + 1.65, .3, "rosettes", BLUE, .03)
    s.use("fixed", st.flat[1]), s.block(x0 - .6, x1 + .6, y0 - .6, y1 + .6, top + 1.9, top + 2.2, "daub", "TBNESW")
    teeth(s, st, x0 - .4, x1 + .4, y0 - .4, y1 + .4, top + 2.2, "steps", STONE, "stone", wide=1.0, high=1.1, gap=.8, thick=.4)
    return top + 2.2


def centre(s, st):
    """The seat of a satrap: a terrace with a double stair, a hall of columns between glazed towers, gardens at the sides."""
    x, y = 19.8, 13.4
    floor(s, -x, x, -y, y, *st.floor)
    z = 2.4
    s.use("fixed", STONE), s.block(-13.0, 13.0, -4.6, y - .5, -1, z, "ashlar", cap_strip="paving", bevel=.10)
    n.moulding(s, -13.0, 13.0, -4.6, y - .5, [(0, z - .4), (.2, z - .25), (.2, z), (-.1, z)])
    grand_stair(s, st, 0, -4.6, 18.0, z, 2.4)
    with s.here(0, 0, z):
        back = mud(s, st, -8.6, 8.6, 4.4, y - .9, 8.6, foot=False, glaze=True, S=[door(st, 0, 2.8, 5.0, .05, steps=0), door(st, -5.4, 1.8, 3.4, .05, steps=0), door(st, 5.4, 1.8, 3.4, .05, steps=0)], N=panes(st, 6, 14, 5.4), E=[pane(st, 0, 5.4)], W=[pane(st, 0, 5.4)])
        roof = apadana(s, st, -7.6, 7.6, -3.4, 4.4, 7.4, 5, 3, 0, .46)
        for k in (-1, 1):
            a, b = sorted((k * 12.6, k * 8.2))
            top = mud(s, st, a, b, -3.8, 4.6, 11.4, foot=False, glaze=("rosettes", BLUE), pier=False, S=[pane(st, 0, 7.4)], N=[pane(st, 0, 7.4)], **{("W" if k < 0 else "E"): panes(st, 2, 4, 7.4)})
            archers(s, a + .3, b - .3, -3.84, .6, 4.8)
            for v, name in ((5.8, "diamonds"), (10.2, "rosettes")):
                band(s, a, b, -3.8, 4.6, v, .7, name, TURQUOISE if name == "diamonds" else BLUE, .05)
            drape(s, k * 10.4, -3.86, 9.9, w=1.6, h=2.9, emblem=st.emblem)
            badgir(s, st, k * 10.4, 2.6, top, 2.2, 5.0), roof_life(s, st, k * 5.8, 8.8, back, 4.8, 4.4, "player" if k > 0 else (.18, .50, .54))
            colours(s, st, k * 10.4, -2.6, top + .7, 6.4, (3.8, 2.2), garrison=(k * 9.2, 11.4, back + .7, 6.0))
        up = mud(s, st, -3.2, 3.2, 6.0, y - 1.2, 4.6, back, glaze=("beasts_walking", GOLD), S=[pane(st, -1.4, 1.6), pane(st, 1.4, 1.6)], N=panes(st, 2, 3, 1.6), E=[pane(st, 0, 1.6)], W=[pane(st, 0, 1.6)])
        dome(s, st, 0, 9.2, up + .5, 2.5, 2.3, TURQUOISE)
    for k in (-1, 1):                                # gardens and side houses
        a, b = sorted((k * (x - .4), k * 13.6))
        low = mud(s, st, a, b, 5.0, y - .6, 5.0, glaze=True, S=[door(st, k * 1.2, 1.8, 3.3), pane(st, -k * 1.6)], N=panes(st, 2, 3.4), **{("W" if k < 0 else "E"): [pane(st, 0)]})
        roof_life(s, st, k * 16.6, 9.2, low, 4.0, 4.4, "player")
        channel(s, st, *sorted((k * 13.6, k * 19.0)), -1.6, -.7), channel(s, st, *sorted((k * 16.0, k * 16.9)), -9.8, -1.6)
        enclosure(s, st, [(k * (x - .4), 5.0), (k * (x - .4), -y + 1.4), (k * 13.2, -y + 1.4)][::-k], 1.9, .5, coping="stone")
        for q in ((13.8, -4.6), (13.8, -10.4), (18.6, -4.6), (18.6, -10.4), (18.6, 2.6)):
            big.cypress(s, k * q[0], q[1], 8.6, .7)
        if s.detail < 2:
            for a, b in ((14.9, -4.8), (18.0, -4.8), (14.9, -8.4), (18.0, -8.4)):
                with s.at(k * a, b, 0, .1): t.garden(s, .9, 1.7, 2, blossom=.8)
            with s.at(k * 14.6, 2.6, 0, .1): t.pergola(s, 1.6, 1.8, 1.8, st.wood, True, .4)
            greenery(s, k * x, -4, 1.4, 30, .5)
        with s.here(k * 10.8, -9.6, .1, 0, .70): lamassu(s)
        s.flag(vec(k * 6.6, -y + 1.2, 0), 11.0, (2.0, 4.8), 0, hang=True, emblem=st.emblem, r=.13)
    if s.detail < 2:
        with s.at(-3.4, -y + 1.6, 6, .1, 1.05): t.stall(s, 2.6, 1.7, 2.6, goods=("figs", "grain", "fruit", "olives"), wood=st.wood)
        with s.at(3.6, -y + 1.6, -6, .1, 1.05): t.stall(s, 2.6, 1.7, 2.6, (.18, .50, .54), goods=("grain", "grain", "oranges", "olives"), wood=st.wood)
        with s.at(0, -y + 1.0, 0, .1): t.rug(s, 1.3, 1.8, (.58, .16, .15))
        for q in (-1.9, 1.9):
            with s.at(q, -7.6, 0, .1): t.brazier(s, 1.4)


def gate_nations(s, st):
    """The Gate of All Nations: four huge columns, bulls and winged bulls in the doors."""
    floor(s, -12.3, 12.3, -12.3, 12.3, *st.floor)
    z = 1.8
    s.use("fixed", STONE), s.block(-11.4, 11.4, -9.4, 11.8, -1, z, "ashlar", cap_strip="paving", bevel=.10)
    grand_stair(s, st, 0, -9.4, 17.0, z, 2.2)
    with s.here(0, 0, z):
        c = GREY.but(wall="plaster", wall_tint=(.90, .78, .58))
        w, d = 9.6, 9.0
        openings = dict(S=[dict(gate(st, 0, 4.6, 8.2), frame="stone", thick=.7)], N=[dict(gate(st, 0, 4.6, 8.2), frame="stone", thick=.7)], E=[dict(gate(st, 0, 4.0, 7.6), frame="stone", thick=.7)], W=[dict(gate(st, 0, 4.0, 7.6), frame="stone", thick=.7)])
        for x0, x1, y0, y1, side in ((-w, w, -d, -d + 1.8, "S"), (-w, w, d - 1.8, d, "N"), (-w, -w + 1.8, -d + 1.8, d - 1.8, "W"), (w - 1.8, w, -d + 1.8, d - 1.8, "E")):
            hw, hh = (2.3, 8.2) if side in "SN" else (2.0, 7.6)          # walls with a real passage
            parts = [(x0, -hw, y0, y1), (hw, x1, y0, y1)] if side in "SN" else [(x0, x1, y0, -hw), (x0, x1, hw, y1)]
            for q in parts:
                s.use("fixed", c.wall_tint), s.block(*q, -.2, 11.4, "plaster", "NESW")
                s.use("fixed", STONE), s.block(q[0] - .08, q[1] + .08, q[2] - .08, q[3] + .08, -.2, 1.3, "ashlar_fine", "TNESW")
            q = (-hw, hw, y0, y1) if side in "SN" else (x0, x1, -hw, hw)
            s.use("fixed", STONE), s.block(q[0] - (.5 if side in "SN" else .1), q[1] + (.5 if side in "SN" else .1), q[2] - (.1 if side in "SN" else .5), q[3] + (.1 if side in "SN" else .5), hh, hh + .9, "stone", "TBNESW")
            s.use("fixed", c.wall_tint), s.block(*q, hh + .9, 11.4, "plaster", "TBNESW")
        for v, name, tint in ((9.6, "rosettes", BLUE), (10.4, "beasts_walking", GOLD), (11.0, "rosettes", BLUE)):
            band(s, -w, w, -d, d, v, .8 if name != "rosettes" else .5, name, tint, .06)
        for i in (-1, 1):
            for j in (-1, 1):
                s.column(vec(i * 3.6, j * 3.4, 0), 11.2, .72, "persian", st.column, None, second=st.more["capital"])
        s.use("fixed", st.wood), s.block(-w + 1, w - 1, -d + 1, d - 1, 11.3, 12.0, "wood", "TBNESW")
        s.use("fixed", (.30, .40, .52)), s.quad(vec(-w + 1.8, d - 1.8, 11.28), vec(w - 1.8, d - 1.8, 11.28), vec(w - 1.8, -d + 1.8, 11.28), vec(-w + 1.8, -d + 1.8, 11.28), "coffers", 4, 4)
        s.use("fixed", st.flat[1]), s.block(-w - .3, w + .3, -d - .3, d + .3, 12.0, 12.4, "daub", "TBNESW")
        s.use("fixed", c.wall_tint), s.block(-w, w, -d, d, 11.4, 12.0, "plaster", "NESW")
        teeth(s, st, -w - .1, w + .1, -d - .1, d + .1, 12.4, "steps", STONE, "stone", wide=1.1, high=1.3, gap=.8, thick=.45)
        for k in (-1, 1):
            with s.here(k * 3.6, -d - .1, 0, 0, .98): lamassu(s)
            with s.here(k * 3.6, d + .1, 0, 180, .98): lamassu(s)
            drape(s, k * 7.4, -d - .02, 9.0, w=2.0, h=5.4, emblem=st.emblem), drape(s, k * 7.4, d + .02, 9.0, 180, 2.0, 5.4, st.emblem)
            if s.detail < 2:
                with s.at(k * 5.6, -4.4, 0, .05): t.brazier(s, 1.5)
                with s.at(k * 10.3, -8.2, 0, .02): t.pot(s, 1.1, blossom=.7)
        s.use("fixed", (.58, .16, .15)), s.block(-1.2, 1.2, -d - .6, d + .6, .01, .06, "carpet")
        colours(s, st, -7.6, 6.8, 12.4, 6.4, (3.8, 2.2), garrison=(7.6, 6.8, 12.4, 6.2))
    for k in (-1, 1):
        big.cypress(s, k * 11.6, -10.6, 9.0, .75)
        s.flag(vec(k * 9.8, -11.6, 0), 11.0, (2.0, 4.8), 0, hang=True, emblem=st.emblem, r=.13)
        greenery(s, k * 12.2, 2, 1.3, 28, .5) if s.detail < 2 else None


def tachara(s, st):
    """The winter palace: a dark polished hall on its own terrace, porches, a garden with a long pool."""
    x = 15.8
    floor(s, -x, x, -x, x, *st.floor)
    z = 2.6
    s.use("fixed", shade_of(STONE, .96)), s.block(-12.6, 12.6, -3.6, x - .5, -1, z, "ashlar_fine", cap_strip="paving", bevel=.10)
    grand_stair(s, st, 0, -3.6, 20.0, z, 2.4)
    with s.here(0, 0, z):
        c = GREY.but(wall_tint=(.62, .60, .57))
        core = mass(s, st, -11.0, 11.0, 2.0, x - 1.2, 8.2, roof="flat", parapet=.6, merlon=False, base=("ashlar_fine", (.60, .58, .55), 1.6), S=[dict(door(st, 0, 2.6, 5.2, .05, steps=0), frame="stone", stone=c.wall_tint, thick=.5)] + [dict(window(st, q, 1.7, 1.5, 3.2), frame="stone", stone=c.wall_tint, thick=.4, shut=0) for q in (-9.0, -6.0, -3.2, 3.2, 6.0, 9.0)], N=[dict(window(st, q, 1.7, 1.4, 3.0), frame="stone", stone=c.wall_tint, thick=.4, shut=0) for q in (-8, -4, 0, 4, 8)],
                    E=[dict(window(st, q, 1.7, 1.4, 3.0), frame="stone", stone=c.wall_tint, thick=.4, shut=0) for q in (-3.6, 0, 3.6)], W=[dict(window(st, q, 1.7, 1.4, 3.0), frame="stone", stone=c.wall_tint, thick=.4, shut=0) for q in (-3.6, 0, 3.6)])
        band(s, -11.0, 11.0, 2.0, x - 1.2, 6.9, 1.2, "beasts_walking", GOLD, .06), band(s, -11.0, 11.0, 2.0, x - 1.2, 6.5, .4, "rosettes", BLUE, .06)
        teeth(s, st, -11.0, 11.0, 2.0, x - 1.2, core + .6, "steps", STONE, "stone", "NEW", 1.0, 1.1, .8, .4)
        apadana(s, st, -7.4, 7.4, -3.0, 2.0, 7.0, 6, 2, 0, .42)
        for k in (-1, 1):
            a, b = sorted((k * 11.6, k * 7.8))
            top = mud(s, st, a, b, -3.0, 2.2, 9.6, foot=False, glaze=("rosettes", BLUE), pier=False, S=[], N=[pane(st, 0, 5)], **{("W" if k < 0 else "E"): [pane(st, 0, 5)]})
            archers(s, a + .4, b - .4, -3.06, .9, 5.2)
            drape(s, k * 9.7, -3.08, 8.6, w=1.4, h=2.2, emblem=st.emblem)
            colours(s, st, k * 9.7, -.4, top + .7, 6.0, (3.6, 2.1), garrison=(k * 9.6, 12.6, core + .8, 5.8))
        up = mud(s, st, -5.4, 5.4, 5.0, x - 2.4, 5.0, core, glaze=("diamonds", TURQUOISE), S=[door(st, 0, 1.8, 3.2, .05, steps=0)] + [pane(st, q, 1.7) for q in (-3.4, 3.4)], N=panes(st, 3, 7, 1.7), E=panes(st, 2, 4, 1.7), W=panes(st, 2, 4, 1.7))
        roof_life(s, st, 0, 9.4, up, 6.4, 5.0), badgir(s, st, 8.4, 11.6, core, 2.2, 5.4), badgir(s, st, -8.4, 11.6, core, 2.2, 5.4)
    n.lotus_pool(s, 0, -10.6, 6.0, 5.4, st, .05)
    channel(s, st, -14.6, -3.6, -11.1, -10.2), channel(s, st, 3.6, 14.6, -11.1, -10.2)
    for k in (-1, 1):
        for a, b in ((5.2, -14.2), (5.2, -7.6), (9.8, -14.2), (9.8, -7.8), (14.6, -14.2), (14.6, -7.6), (14.4, 0), (14.4, 6), (14.4, 12)):
            big.cypress(s, k * a, b, 8.8, .72)
        if s.detail < 2:
            for a in (7.5, 12.2):
                for b in (-13.0, -8.6):
                    with s.at(k * a, b, 0, .1): t.garden(s, 1.8, 1.1, 3, blossom=.8)
            greenery(s, k * x, -3, 1.4, 30, .6)
        with s.here(k * 3.6, -14.4, .1, 0, .66): lamassu(s)


def temple(s, st):
    """A temple of fire: a tall white house with blind windows on steps, the flame before it."""
    x = 9.4
    floor(s, -x, x, -x, x, *st.floor)
    s.use("fixed", STONE)
    z = s.crepis(-7.6, 7.6, -5.6, 8.6, 0, 4, .5, .5, "stone")
    s.use("fixed", STONE), s.steps(-2.6, 2.6, -8.6, -5.8, 0, z, "S", "stone", .6)
    with s.here(0, 0, z):
        c = GREY.but(wall_tint=(.90, .87, .79))
        w = 3.9
        for k in (-1, 1):
            s.use("fixed", c.wall_tint), s.block(*sorted((k * 7.0, k * 3.8)), 1.0, 8.0, -.2, 5.4, "ashlar_fine", cap_strip="paving")
            band(s, *sorted((k * 7.0, k * 3.8)), 1.0, 8.0, 4.5, .8, "rosettes", BLUE, .05), teeth(s, st, *sorted((k * 7.0, k * 3.8)), 1.0, 8.0, 5.4, "steps", c.wall_tint, "stone", "SNE" if k > 0 else "SNW", .9, .9, .7, .35)
            drape(s, k * 5.4, .94, 4.4, w=1.2, h=3.0, emblem=st.emblem)
        s.use("fixed", c.wall_tint), s.block(-w, w, .4, 8.2, -.2, 12.4, "ashlar_fine", "NESW")
        for a, long in ((0, w), (90, 3.9), (180, w), (270, 3.9)):       # corner pillars and blind windows of dark stone
            with s.here(0, 4.3, 0, a):
                for q in (-1, 1):
                    s.use("fixed", shade_of(c.wall_tint, 1.04)), s.block(q * 3.45 - .5, q * 3.45 + .5, -4.12, -3.8, 0, 12.4, "ashlar_fine", "ESW")
                for v in (6.6, 9.4):
                    for q in (-1.5, 1.5):
                        s.use("fixed", (.24, .23, .24)), s.block(q - .55, q + .55, -4.02, -3.8, v, v + 1.7, "stone", "TBESW"), s.use("fixed", (.12, .11, .12)), s.block(q - .32, q + .32, -4.05, -3.9, v + .25, v + 1.45, "stone", "TBESW")
        s.use("fixed", c.wall_tint)
        n.moulding(s, -w - .2, w + .2, .2, 8.4, [(0, 12.2), (.35, 12.5), (.35, 12.9), (.6, 13.1), (.6, 13.6), (-.2, 13.6)])
        if s.detail < 2:
            for a in range(4):
                with s.here(0, 4.3, 0, 90 * a):
                    for i in range(9):
                        q = -3.8 + 7.6 * i / 8
                        s.use("fixed", STONE), s.block(q - .18, q + .18, -4.55, -4.1, 12.5, 12.85, "stone")
        s.use("fixed", STONE), s.quad(vec(-w - .6, -.2, 13.5), vec(w + .6, -.2, 13.5), vec(w + .6, 8.8, 13.5), vec(-w - .6, 8.8, 13.5), "paving", 2, 2)
        teeth(s, st, -w - .5, w + .5, -.1, 8.7, 13.6, "steps", c.wall_tint, "stone", wide=.9, high=1.0, gap=.7, thick=.35)
        s.use("fixed", (1, 1, 1)), s.picture(vec(-1.1, .36, .3), vec(1.1, .36, .3), vec(1.1, .36, 4.6), vec(-1.1, .36, 4.6), "doors", 4), n.door_frame(s, GREY, 0, .4, 2.2, 4.3, .3, .5, .45, sun=False, high=.8)
        n.winged_sun(s, 0, .16, 5.7, 3.6, 1.2)
        for k in (-1, 1):
            s.column(vec(k * 2.9, -2.4, 0), 6.4, .42, "persian", st.column, None, second=st.more["capital"])
        with s.here(0, -3.4, .02):                   # the altar with the holy fire
            s.use("fixed", STONE), s.block(-1.5, 1.5, -1.3, 1.3, -.2, .35, "stone", bevel=.05), s.block(-1.1, 1.1, -.9, .9, .35, .7, "stone", bevel=.05), s.block(-.62, .62, -.62, .62, .7, 2.0, "stone")
            s.block(-.9, .9, -.9, .9, 2.0, 2.3, "stone", bevel=.04), s.block(-1.15, 1.15, -1.15, 1.15, 2.3, 2.65, "stone", bevel=.04)
            with s.here(0, 0, 2.6): t.embers(s, .95)
            s.use("fixed", (.98, .58, .16))
            for i in range(9 if s.detail == 0 else 4):
                a, q = s.chance(0, 6.3), s.chance(0, .5)
                p = vec(math.cos(a) * q, math.sin(a) * q, 2.6)
                s.sweep([p, p + vec(s.chance(-.1, .1), s.chance(-.1, .1), .6), p + vec(s.chance(-.2, .2), s.chance(-.2, .2), s.chance(1.0, 1.7))], [.20, .16, .01], "embers", 5)
        if s.detail < 2:
            for k in (-1, 1):
                with s.at(k * 5.6, -3.4, 0, .02): t.pot(s, 1.2, blossom=.6)
        colours(s, st, -3.4, 7.6, 13.6, 5.6, (3.4, 2.0), garrison=(3.4, 7.6, 13.6, 5.4))
    for k in (-1, 1):
        big.cypress(s, k * 8.4, -7.8, 8.4, .7), big.cypress(s, k * 8.8, 8.4, 9.0, .7)
        s.flag(vec(k * 5.0, -8.8, 0), 9.4, (1.8, 4.2), 0, hang=True, emblem=st.emblem, r=.12)
        greenery(s, k * 9.2, 1, 1.2, 28, .5) if s.detail < 2 else None


def fire_shrine(s, st):
    """A small sanctuary with four pillars and a dome over the flame."""
    floor(s, -6.1, 6.1, -6.1, 6.1, *st.floor)
    s.use("fixed", STONE)
    z = s.crepis(-4.6, 4.6, -4.6, 4.6, 0, 3, .4, .5, "stone")
    with s.here(0, 0, z):
        for a in range(4):
            with s.here(0, 0, 0, 90 * a): g.arch_bay(s, 7.2, 6.4, 4.0, 3.2, 1.3, "plaster", st.wall_tint, STONE, y=-3.6)
        band(s, -3.6, 3.6, -3.6, 3.6, 5.5, .8, "rosettes", BLUE, .06), s.use("fixed", st.wall_tint), s.block(-3.7, 3.7, -3.7, 3.7, 6.4, 6.8, "plaster", "TBNESW")
        teeth(s, st, -3.6, 3.6, -3.6, 3.6, 6.8, "steps", shade_of(st.wall_tint, 1.03), "plaster", wide=.8, high=.9, gap=.6, thick=.3), dome(s, st, 0, 0, 6.8, 3.0, 2.9, TURQUOISE)
        s.use("fixed", STONE), s.block(-1.0, 1.0, -1.0, 1.0, -.1, .4, "stone", bevel=.04), s.block(-.5, .5, -.5, .5, .4, 1.6, "stone"), s.block(-.85, .85, -.85, .85, 1.6, 2.0, "stone", bevel=.04)
        with s.here(0, 0, 1.95): t.embers(s, .7)
        s.use("fixed", (.98, .58, .16))
        for i in range(7 if s.detail == 0 else 3):
            p = vec(s.chance(-.3, .3), s.chance(-.3, .3), 1.95)
            s.sweep([p, p + vec(0, s.chance(-.1, .1), .5), p + vec(s.chance(-.2, .2), 0, s.chance(.9, 1.4))], [.16, .13, .01], "embers", 5)
    for x in (-5.2, 5.2):
        for y in (-5.2, 5.2):
            big.cypress(s, x, y, 7.4, .6)
    if s.detail < 2:
        greenery(s, 6.0, 0, 1.0, 24, .5), greenery(s, -6.0, 1, 1.0, 24, .5)


def gardens(s, st):
    """The Hanging Gardens: terraces on arches full of trees, water falls from basin to basin, a gate of blue tiles in front."""
    H = 30.6
    floor(s, -H, H, -H, H, *st.floor)
    brick = (.86, .68, .48)
    levels = [(27.0, -19.0, 28.5, 7.0), (21.5, -12.5, 27.0, 13.6), (16.0, -6.0, 25.5, 19.8), (10.5, .5, 24.0, 25.6)]
    z = 0.0
    trees = []
    for i, (w, y0, y1, top) in enumerate(levels):
        high = top - z
        s.use("fixed", brick)
        k = max(3, round(2 * w / 5.6))
        # behind the arches lies a dark wall
        s.use("fixed", (.34, .25, .19)), s.block(-w + 1.6, w - 1.6, y0 + 1.6, y1 - .2, z - (1 if i == 0 else 0), top, "brick", "NESW")
        for side in ("S", "E", "W"):
            long = 2 * w if side == "S" else y1 - y0
            m = max(3, round(long / 5.6))
            turn, cx, cy = (0, 0, y0) if side == "S" else (90, w, (y0 + y1) / 2) if side == "E" else (-90, -w, (y0 + y1) / 2)
            with s.here(cx, cy, z, turn):
                for j in range(m):
                    g.arch_bay(s, long / m, high - .9, long / m * .66, (high - .9) * .52, 1.5, "brick", shade_of(brick, 1.0), (.92, .80, .58) if s.detail == 0 else None, x=-long / 2 + long / m * (j + .5), back=False)
                    if side == "S" and s.detail < 2 and j % 2 == 0:
                        drape(s, -long / 2 + long / m * j if j else -long / 2 + .7, -.04, high - 1.2, w=1.3, h=high * .5, emblem=st.emblem)
        s.use("fixed", brick), s.wall((w, y1), (-w, y1), z - (1 if i == 0 else 0), top, "brick")
        band(s, -w, w, y0, y1, top - .95, .95, "rosettes" if i % 2 == 0 else "beasts_walking", BLUE if i % 2 == 0 else GOLD, .08)
        s.use("fixed", STONE), s.block(-w - .25, w + .25, y0 - .25, y1 + .25, top, top + .35, "stone", "TBNESW", cap_strip="paving", split=3)
        # parapet with hanging green
        inner = levels[i + 1] if i < 3 else None
        s.use("fixed", (.90, .80, .62))
        for a, b in (((-w, y0), (-3.2 if i < 3 else w, y0)), ((3.2, y0), (w, y0)) if i < 3 else ((0, 0), (0, 0)), ((w, y0), (w, y1)), ((-w, y1), (-w, y0)), ((w, y1), (-w, y1))):
            if a == b:
                continue
            p, q = vec(*a, top + .85), vec(*b, top + .85)
            s.bar(p, q, .4, 1.0, "plaster", up=Z)
            long = float(((q - p) ** 2).sum()) ** .5
            d = (q - p) / long
            o = vec(d[1], -d[0], 0)
            if s.detail < 2:
                for j in range(max(1, round(long / (3.4 if s.detail == 0 else 7)))):
                    c = p + d * (long * (j + s.chance(.2, .8)) / max(1, round(long / (3.4 if s.detail == 0 else 7))))
                    s.use("fixed", (.36, .52, .22)), s.bush(c + o * .35 - Z * .6, vec(1.1, 1.1, .9) if abs(d[0]) > .5 else vec(.9, 1.1, .9), 26 if s.detail == 0 else 12, .30, greens=None)
                    s.use("fixed", (.36, .52, .22)), s.bush(c + o * .30 - Z * 1.9, vec(.7, .5, 1.3), 18 if s.detail == 0 else 7, .18, greens=None)
        # trees and beds in the soil of the terrace
        z1 = top + .35
        if inner:
            iw, iy0 = inner[0], inner[1]
            for k_ in (-1, 1):
                spots = [(k_ * (iw + (w - iw) * .5), y0 + 2.4 + j * 6.0) for j in range(int((y1 - y0 - 3) / 6.0) + 1)] + [(k_ * (5.4 + j * 5.2), y0 + 2.9) for j in range(int((w - 6.4) / 5.2))]
                for j, (a, b) in enumerate(spots):
                    trees.append((a, b, z1, (i + j) % 4))
                if s.detail < 2:
                    for j in range(int((w - 6) / 5.2)):
                        with s.at(k_ * (8.0 + j * 5.2), y0 + 2.6, 0, z1): t.garden(s, 1.7, 1.6, 4, blossom=.7)
            # the stair in the middle and water beside it
            with s.here(0, 0, z1):
                nz = levels[i + 1][3] - top
                s.use("fixed", STONE), s.steps(-2.6, 2.6, y0 + 1.6, iy0 + .2, 0, nz, "S", "stone", .5)
            for k_ in (-1, 1):
                x_ = k_ * 4.2
                s.use("fixed", (.40, .58, .58))
                with t.falling(s): s.quad(vec(x_ - .8, iy0 - .06, z1 + .2), vec(x_ + .8, iy0 - .06, z1 + .2), vec(x_ + .8, iy0 - .12, inner[3] + .2), vec(x_ - .8, iy0 - .12, inner[3] + .2), "water", 1, 3)
                with s.at(x_, iy0 - 1.2, 0, z1): t.pool(s, 1.3, .8, STONE, (.22, .50, .54), .18, .4, False)
        z = top
    # the ground stair
    s.use("fixed", STONE), s.steps(-3.4, 3.4, -26.0, -18.8, 0, levels[0][3] + .35, "S", "stone", .7)
    for k_ in (-1, 1):
        s.use("fixed", (.40, .58, .58))
        with t.falling(s): s.quad(vec(k_ * 5.2 - .9, -19.1, .3), vec(k_ * 5.2 + .9, -19.1, .3), vec(k_ * 5.2 + .9, -19.2, levels[0][3] + .2), vec(k_ * 5.2 - .9, -19.2, levels[0][3] + .2), "water", 1, 3)
        with s.at(k_ * 5.2, -20.6, 0, .05): t.pool(s, 1.8, 1.2, STONE, (.22, .50, .54), .2, .45, False)
    # the pavilion on top
    w, y0, y1, top = levels[3]
    with s.here(0, 0, top + .35):
        roof = apadana(s, st, -6.0, 6.0, 5.0, 15.0, 6.4, 4, 4, 0, .42, skip=((1, 1), (2, 1), (1, 2), (2, 2)))
        s.use("fixed", (.58, .16, .15)), s.block(-3.6, 3.6, 6.6, 13.4, .02, .08, "carpet")
        with s.at(0, 10.4, 0, .05): t.pool(s, 1.8, 1.4, STONE, (.22, .50, .54), .2, .4)
        house = mud(s, st, -7.4, 7.4, 16.4, 23.0, 7.4, foot=False, glaze=("beasts_walking", GOLD), S=[door(st, 0, 2.4, 4.4, .05, steps=0)] + [pane(st, q, 2.6, 1.0, 1.7) for q in (-5.4, -3, 3, 5.4)], N=panes(st, 4, 10, 2.6), E=[pane(st, 0, 2.6)], W=[pane(st, 0, 2.6)])
        dome(s, st, 0, 19.7, house + .5, 3.2, 3.0, TURQUOISE)
        for k_ in (-1, 1):
            trees += [(k_ * 8.4, 3.0, top + .35, 0), (k_ * 8.4, 8.6, top + .35, 1), (k_ * 8.4, 13.6, top + .35, 0)]
            colours(s, st, k_ * 6.2, 21.8, house + .7, 7.0, (4.4, 2.6), garrison=(k_ * 4.8, 5.8, roof, 6.4) if k_ > 0 else None)
    for a, b, zz, kind in trees:
        with s.here(0, 0, zz):
            if kind == 0:
                big.cypress(s, a, b, s.chance(6.6, 8.6), .7)
            elif kind == 1:
                palm(s, a, b, s.chance(6.4, 8.6))
            elif kind == 2:
                big.olive(s, a, b, s.chance(4.6, 5.6), 1.9)
            else:
                with s.at(a, b, 0, 0, .9): t.tree_of(s, 3.4, 1.4, .18, blossom=.45)
    # the gate of Ishtar in front
    c = st.but(wall="glazed", wall_tint=(.12, .28, .52), base="ashlar", base_tint=STONE)
    for k_ in (-1, 1):
        a, b = sorted((k_ * 8.6, k_ * 3.6))
        gt = mass(s, c, a, b, -H + .4, -H + 4.6, 11.4, roof="flat", parapet=.9, merlon=False, base=("ashlar", STONE, 1.2), batter=.15)
        for v, name, tint in ((2.0, "rosettes", GOLD), (4.6, "beasts_walking", GOLD), (7.4, "beasts_walking", (.92, .88, .78)), (10.2, "rosettes", GOLD)):
            band(s, a + .06, b - .06, -H + .46, -H + 4.5, v, 1.5 if name != "rosettes" else .7, name, tint, .06)
        teeth(s, st, a + .1, b - .1, -H + .5, -H + 4.5, 12.3, "steps", (.90, .72, .36), "glazed", wide=1.0, high=1.2, gap=.7, thick=.4)
        colours(s, st, k_ * 6.1, -H + 2.4, 12.0, 6.6, (3.6, 2.2))
        with s.here(k_ * 11.4, -H + 3.0, .1, 0, .9): lamassu(s)
        for j in range(4):
            big.cypress(s, k_ * (13.6 + j * 4.6), -H + 3.4, 9.6, .8), palm(s, k_ * (29.2), -24.0 + j * 13.0, 10.0)
        channel(s, st, *sorted((k_ * 8.6, k_ * 28.0)), -H + 6.4, -H + 7.6)
        if s.detail < 2:
            for j in range(3):
                with s.at(k_ * (11.6 + j * 6.4), -H + 9.6, 0, .1): t.garden(s, 3.0, 1.2, 3, blossom=.8)
        greenery(s, k_ * 30.2, -10, 1.6, 34, .5) if s.detail < 2 else None
    with s.here(0, -H + .9): g.arch_bay(s, 7.6, 9.8, 5.6, 4.6, 3.2, "glazed", c.wall_tint, (.92, .74, .36))
    band(s, -3.7, 3.7, -H + .9, -H + 4.0, 8.4, 1.2, "beasts_walking", GOLD, .07, "SN"), teeth(s, st, -3.6, 3.6, -H + 1.0, -H + 4.0, 9.8, "steps", (.90, .72, .36), "glazed", "SN", 1.0, 1.2, .7, .4)


def ishtar(s, st, w=40.0, d=17.0):
    """The gate of Ishtar: two pairs of towers in blue glaze with bulls and dragons in gold."""
    x, y = w / 2, d / 2
    floor(s, -x + .2, x - .2, -y + .2, y - .2, *st.floor)
    c = st.but(wall="glazed", wall_tint=(.12, .28, .52), base="ashlar", base_tint=STONE)
    for k in (-1, 1):
        for y0, y1, a0, a1, high in ((-y + .6, -y + 6.2, 4.0, 10.4, 15.4), (-1.6, y - .6, 4.6, 12.0, 21.0)):
            a, b = sorted((k * a0, k * a1))
            top = mass(s, c, a, b, y0, y1, high, roof="flat", parapet=1.0, merlon=False, base=("ashlar", STONE, 1.6), batter=.2)
            for i in range(int((high - 4) / 3.2)):
                band(s, a + .1, b - .1, y0 + .1, y1 - .1, 2.6 + i * 3.2, 1.9, "beasts_walking", GOLD if i % 2 else (.92, .88, .78), .08)
            band(s, a + .15, b - .15, y0 + .15, y1 - .15, high - 1.5, 1.0, "rosettes", GOLD, .09), band(s, a + .1, b - .1, y0 + .1, y1 - .1, 1.7, .6, "rosettes", GOLD, .09)
            teeth(s, st, a + .2, b - .2, y0 + .2, y1 - .2, high + 1.0, "steps", (.90, .72, .36), "glazed", wide=1.2, high=1.5, gap=.8, thick=.5)
            drape(s, (a + b) / 2, y0 - .02, high - 2.2, w=1.8, h=4.6, emblem=st.emblem)
            colours(s, st, (a + b) / 2, (y0 + y1) / 2, high + .4, 7.0, (3.8, 2.3))
        a, b = sorted((k * 12.0, k * (x - .3)))
        low = mass(s, c, a, b, 1.4, y - 1.4, 11.6, roof="flat", parapet=.9, merlon=False, base=("ashlar", STONE, 1.6))
        for i in range(2):
            band(s, a, b, 1.4, y - 1.4, 3.2 + i * 3.6, 2.0, "beasts_walking", GOLD if i else (.92, .88, .78), .06)
        band(s, a, b, 1.4, y - 1.4, 10.4, .9, "rosettes", GOLD, .06), teeth(s, st, a, b, 1.4, y - 1.4, low + .9, "steps", (.90, .72, .36), "glazed", wide=1.2, high=1.4, gap=.8, thick=.5)
        with s.here(k * 14.2, -3.6, .1, 0, 1.0): lamassu(s)
        palm(s, k * 17.8, -5.6, 10.6), big.cypress(s, k * 11.6, -6.4, 8.8, .75)
        greenery(s, k * (x - .4), -1, 1.4, 30, .5) if s.detail < 2 else None
    for yy, high, open_, ww in ((-y + 1.4, 12.4, 5.4, 8.4), (-.6, 17.4, 6.0, 9.6)):
        with s.here(0, yy): g.arch_bay(s, ww, high, open_, high * .48, 3.2, "glazed", c.wall_tint, (.92, .74, .36))
        band(s, -ww / 2, ww / 2, yy, yy + 3.2, high - 2.6, 1.6, "beasts_walking", GOLD, .07, "SN"), band(s, -ww / 2, ww / 2, yy, yy + 3.2, high - .8, .7, "rosettes", GOLD, .07, "SN")
        teeth(s, st, -ww / 2, ww / 2, yy, yy + 3.2, high, "steps", (.90, .72, .36), "glazed", "SN", 1.2, 1.4, .8, .5)


# Walls: the soldiers stand 10.6 high, over the gate 12.8 -------------------------------------------------------------------------------------------------------------------------------------

def wall_piece(s, st, long, flags=1):
    f = st.but(fort="brick", fort_tint=(.88, .72, .51), base="ashlar", base_tint=STONE)
    h.curtain(s, f, long, 10.6, 2.8, "steps", ends=True, plinth=2.0)
    if s.detail < 2:
        for y, k in ((-2.74, 1), (2.74, -1)):
            lean = .25 * 8.6 / 10.6 - .06
            a, b = (vec(-long / 2, y + lean, 8.6), vec(long / 2, y + lean, 8.6)) if k > 0 else (vec(long / 2, y - lean, 8.6), vec(-long / 2, y - lean, 8.6))
            s.use("fixed", BLUE), s.quad(a, b, b + vec(0, .03 * k, 1.0), a + vec(0, .03 * k, 1.0), "rosettes", max(1, round(long / 6)))
    m = max(1, round(long / 4.4))
    for i in range(m + 1):                           # pillars of brick
        c = min(max(-long / 2 + long * i / m, -long / 2 + .7), long / 2 - .7)
        if flags and any(abs(c - (-long / 2 + long * (j + .5) / flags)) < 1.7 for j in range(flags)):
            continue
        s.use("fixed", shade_of(f.fort_tint, 1.03)), s.block(c - .7, c + .7, -3.2, -2.4, -2, 8.5, "brick", "TESW", taper=.05)
    for i in range(flags):
        drape(s, -long / 2 + long * (i + .5) / flags, -2.72, 9.9, w=1.8, h=4.4, emblem=st.emblem)
    if s.detail < 2:
        for i in range(max(1, round(long / 9))):
            greenery(s, s.chance(-long / 2 + 1, long / 2 - 1), -3.7, s.chance(.8, 1.1), 22, .2)


def wall_tower(s, st):
    w = 3.9
    c = st.but(wall="brick", wall_tint=(.90, .73, .52), base="ashlar", base_tint=STONE)
    slit = lambda c_, z: dict(c=c_, z=z, w=.55, h=1.5, look=("windows", 12), frame="none", deep=.6, sill=False)
    top = mass(s, c, -w, w, -w, w, 15.4, roof="flat", parapet=1.0, merlon=False, base=("ashlar", STONE, 2.4), batter=.25, S=[slit(-1.8, 5.0), slit(1.8, 5.0), slit(0, 11.6)], N=[door(st, 0, 1.7, 3.3), slit(0, 9)], E=[door(st, 0, 1.6, 3.2, 10.6, steps=0)], W=[door(st, 0, 1.6, 3.2, 10.6, steps=0)])
    b = w - .24
    band(s, -b, b, -b, b, 13.6, 1.1, "rosettes", BLUE, .07), band(s, -w + .1, w - .1, -w + .1, w - .1, 8.0, 1.1, "beasts_walking", GOLD, .07, "SN")
    ledge(s, -b, b, -b, b, 15.0, .4, .3, STONE)
    teeth(s, st, -b, b, -b, b, top + 1.0, "steps", shade_of(st.wall_tint, 1.03), "plaster", wide=1.0, high=1.3, gap=.7, thick=.45)
    archers(s, -1.7, 1.7, -w + .03, 2.8, 4.2)
    drape(s, 0, -w + .02, 13.2, w=1.8, h=3.8, emblem=st.emblem)
    if s.detail < 2:
        greenery(s, 3.0, -w - .5, 1.0), greenery(s, -w - .4, -w, .9)
    colours(s, st, 0, 0, top, 7.0, (3.2, 1.9))


def wall_gate(s, st):
    f = st.but(fort="brick", fort_tint=(.88, .72, .51), base="ashlar", base_tint=STONE, merlon="steps", frieze="rosettes", frieze_paint=BLUE)
    h.wall_gate(s, f, 37.0, 12.8, 2.8, 3.9, 8.4, arch=True)
    for k in (-1, 1):
        with s.here(k * 6.5, -5.4, .06, 0, .86): lamassu(s)
        band(s, *sorted((k * 8.9, k * 4.1)), -3.7, 0, 9.6, 1.0, "beasts_walking", GOLD, .08, "S")


# --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

P, A, Q = "persians/", "structures/persians/", "props/structures/persians/alt_building_"
work(P + "house_a", PERS)(house_court)
work(P + "house_b", CLAY, 0)(house_dome)
work(P + "house_c", PALE)(house_talar)
work(P + "house_d", PALE, 1)(house_tower)
work(P + "house_e", CLAY.but(wall="plaster"), 1)(house_court)
look(A + "house", *[[P + "house_" + k] for k in "abcde"])
for name, actor, maker, args, more in (("warehouse", Q + "01", warehouse, (), {}), ("manor_a", Q + "02", alt_house, (19.0, 14.0, 0), {}), ("manor_b", Q + "05", alt_house, (17.0, 14.0, 1), {}), ("apartment", Q + "03", alt_house, (25.0, 14.0, 0), {}), ("inn", Q + "04", inn, (), {}), ("storehouse", A + "storehouse", storehouse, (), {}),
                                       ("farmstead", A + "farmstead", farmstead, (), {}), ("corral", A + "corral", corral, (), {}), ("forge", A + "blacksmith", forge, (), {}), ("market", A + "market", market, (), {}), ("barracks", A + "barracks", barracks, (), {}), ("range", A + "range", shooting, (), {}), ("stable", A + "stable", stable, (), {}),
                                       ("elephants", A + "stable_elephant", stable, (True,), {}), ("arsenal", A + "workshop", arsenal, (), {}), ("tower", A + "scout_tower", tower, (), {}), ("tower_blue", A + "babylonian_tower", tower, (True,), {}), ("sentry", A + "wooden_tower", h.sentry, (), {}), ("outpost", A + "outpost", h.outpost, (), {}),
                                       ("dock", A + "dock", dock, (), {}), ("fortress", A + "fortress", fortress, (), {}), ("centre", A + "civil_centre", centre, (), {}), ("gate_nations", A + "hall", gate_nations, (), {}), ("tachara", A + "tachara", tachara, (), {}), ("temple", A + "temple", temple, (), {}), ("shrine", A + "shrine", fire_shrine, (), {}),
                                       ("ice_house", A + "ice_house", ice_house, (), {}), ("gardens", A + "gardens_struct", gardens, (), {}), ("ishtar", "props/special/pers_ishtar_gate", ishtar, (), {}), ("wall_tower", A + "wall_tower", wall_tower, (), {}), ("wall_gate", A + "wall_gate", wall_gate, (), {})):
    work(P + name, PERS, *args, **more)(maker), look(actor, P + name)
for kind, long, flags in (("long", 37, 2), ("medium", 25, 1), ("short", 13, 1)):
    work(P + "wall_" + kind, PERS, long, flags)(wall_piece), look(A + "wall_" + kind, P + "wall_" + kind)
