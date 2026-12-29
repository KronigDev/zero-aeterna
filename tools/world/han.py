"""China under the Han: halls of red timber on terraces, white walls, grey round tiles with swept corners, watch towers of many storeys, gates with twin pillars."""
import math

import grammar as g
import greek_big as big
import hellenes as h
import things as t
from grammar import Style, band, colours, door, drape, enclosure, floor, gate, greenery, ledge, mass, window
from hellenes import shields_on
from kit import X, Y, Z, blend, shade_of, vec
from rig import unit
from works import look, work

RED, DARK, GREY, WHITE, EARTH = (.52, .19, .14), (.32, .20, .15), (.46, .49, .52), (.93, .89, .80), (.80, .66, .48)
STONE, GOLD, JADE, BAMBOO, SILK = (.78, .77, .73), (.92, .70, .28), (.24, .45, .40), (.70, .68, .36), (.90, .84, .68)
PINE = ((.16, .32, .20), (.20, .38, .22), (.26, .44, .24))
LEAF = ((.34, .52, .20), (.44, .60, .24), (.54, .66, .30))
HAN = Style(wall="plaster", wall_tint=WHITE, base="ashlar_fine", base_tint=(.70, .69, .66), base_high=.8, stone=STONE, roof="grey", roof_tint=GREY, pitch=.5, over=1.1, wood=RED, door=("doors", 2), door_paint=None, window=("windows", 4), frame="wood", frame_wood=RED, shutters=.0,
            order="wood", column=RED, frieze="clouds", frieze_paint=JADE, accent=GOLD, merlon="square", fort="brick", fort_tint=(.62, .62, .60), emblem=44, floor=("paving", (.74, .72, .67)), flat=("paving", (.70, .68, .64)), quoins=(), cloth=SILK, greens=LEAF, more={"second": 43, "gate": 2})
FARM = HAN.but(wall="daub", wall_tint=(.86, .72, .52), wood=(.44, .29, .19), frame_wood=(.42, .28, .18), base="rubble", base_tint=(.70, .66, .58), window=("windows", 5), frieze="rail", frieze_paint=(.46, .33, .22), floor=("earth", (.78, .64, .46)))
PALACE = HAN.but(wall_tint=(.72, .27, .19), frieze="leiwen", frieze_paint=(.20, .42, .42), base="stone", base_tint=(.86, .84, .79), roof_tint=(.42, .46, .50))


# Parts --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def pane(st, c, z=1.7, w=1.3, tall=1.6, **more):
    return window(st, c, z, w, tall, **{"shut": 0, **more})


def panes(st, count, span, z=1.7, w=1.3, tall=1.6, c=0.0, **more):
    return [pane(st, c - span / 2 + (span * i / (count - 1) if count > 1 else span / 2), z, w, tall, **more) for i in range(count)]


def post(s, st, x, y, z0, z1, r=.21, stone=True, tint=None):
    if stone and s.detail < 2:
        s.use("fixed", st.stone), s.lathe(vec(x, y, z0), [(r * 1.9, -.25), (r * 1.9, .10), (r * 1.45, .28), (.01, .29)], "stone", s.segments(10, 6, 4))
    s.use("fixed", tint or st.wood), s.pole(vec(x, y, z0 - (0 if stone else .8)), vec(x, y, z1), r, r * .92, "wood", s.segments(10, 6, 4))


def bracket(s, x, y, z, turn, k=1.0, arms=JADE):
    """What carries the eaves: a block, two crossed arms and small blocks on them."""
    if s.detail == 2:
        return
    with s.here(x, y, z, turn):
        if s.detail == 1:
            s.use("fixed", arms), s.bar(vec(0, .1, .3 * k), vec(0, -.6 * k, .5 * k), .5 * k, .34 * k, "wood", up=Z)
            return
        s.use("fixed", (.78, .58, .28)), s.block(-.16 * k, .16 * k, -.24 * k, .10, -.04 * k, .16 * k, "wood")
        s.use("fixed", arms), s.bar(vec(-.62 * k, -.10 * k, .27 * k), vec(.62 * k, -.10 * k, .27 * k), .16 * k, .20 * k, "wood", up=Z), s.bar(vec(0, .1, .27 * k), vec(0, -.72 * k, .30 * k), .16 * k, .20 * k, "wood", up=Z)
        s.use("fixed", (.78, .58, .28))
        for a, b in ((-.54, -.10), (.54, -.10), (0, -.62)):
            s.block((a - .11) * k, (a + .11) * k, (b - .11) * k, (b + .11) * k, .36 * k, .50 * k, "wood")
        s.use("fixed", shade_of(arms, 1.15)), s.bar(vec(-.50 * k, -.62 * k, .58 * k), vec(.50 * k, -.62 * k, .58 * k), .14 * k, .16 * k, "wood", up=Z)


def rail(s, points, z=0.0, high=1.05, tint=RED, closed=False, strip="wood", step=1.5):
    """A railing with lattice between its posts."""
    pts = [vec(*p[:2], z) for p in points] + ([vec(*points[0][:2], z)] if closed else [])
    s.use("fixed", tint)
    for a, b in zip(pts, pts[1:]):
        long = float(((b - a) ** 2).sum()) ** .5
        if long < .3:
            continue
        m = max(1, round(long / (step * (1, 1.6, 4)[s.detail])))
        for v, q in ((.96, .16), (.62, .09), (.14, .10)) if s.detail < 2 else ((.96, .2), (.5, .12)):
            s.bar(a + Z * high * v, b + Z * high * v, q, q, strip, up=Z)
        for i in range(m + 1):
            p = a + (b - a) * i / m
            s.bar(p - Z * .1, p + Z * high * 1.12, .15, .15, strip)
            if s.detail == 0 and i < m:
                q = a + (b - a) * (i + 1) / m
                s.bar(p + Z * high * .16, q + Z * high * .60, .06, .06, strip), s.bar(q + Z * high * .16, p + Z * high * .60, .06, .06, strip)


def tail(s, p, way, k=1.0, tint=GREY):
    """The end of a ridge: a tail that curls upwards."""
    if s.detail == 2:
        return
    s.use("fixed", shade_of(tint, .88))
    way = vec(*way, 0)
    s.sweep([p - way * .5 * k - Z * .05, p + way * .10 * k + Z * .16 * k, p + way * .36 * k + Z * .62 * k, p + way * .16 * k + Z * 1.05 * k, p - way * .16 * k + Z * 1.10 * k], [.20 * k, .24 * k, .20 * k, .13 * k, .05 * k], "clay", s.segments(7, 5, 4))


def crest(s, a, b, tint=GREY, k=1.0, bird=False):
    """The high ridge with its two tails, in the middle a pearl or a bird of bronze."""
    a, b = vec(*a), vec(*b)
    d = unit(b - a)
    s.use("fixed", shade_of(tint, .92)), s.bar(a, b, .36 * k, .62 * k, "clay", up=Z)
    if s.detail < 2:
        s.use("fixed", shade_of(tint, 1.12)), s.bar(a + Z * .32 * k, b + Z * .32 * k, .48 * k, .14 * k, "clay", up=Z)
        tail(s, b, d[:2], k, tint), tail(s, a, -d[:2], k, tint)
    if bird and s.detail < 2:
        m = (a + b) / 2 + Z * .35 * k
        s.use("fixed", GOLD), s.lathe(m, [(.3 * k, 0), (.36 * k, .16 * k), (.2 * k, .3 * k), (.34 * k, .55 * k), (.2 * k, .82 * k), (.02, 1.15 * k)], "bronze", s.segments(9, 6, 4))


def swept(s, st, x0, x1, y0, y1, eave, slope=.56, over=1.2, lift=.7, sag=.22, short=None, tint=None, k=1.0, bird=False, crown=None):
    """A hipped roof whose corners rise. With `crown` (distance from the walls) only its lower part, as a skirt around the next storey. Gives its height."""
    tint = tint or st.roof_tint
    half = min(x1 - x0, y1 - y0) / 2
    s.use("fixed", tint)
    top = s.hip_roof(x0, x1, y0, y1, eave, slope * half, "grey", over, sag, lift, st.wood, short=short, crown=(over + crown) / (half + over) if crown is not None else None)
    e = [(x0 - over, y0 - over), (x1 + over, y0 - over), (x1 + over, y1 + over), (x0 - over, y1 + over)]
    if s.detail == 0:
        for x, y in e:                               # the little curls at the corners
            d = unit(vec(x - (x0 + x1) / 2, y - (y0 + y1) / 2, 0))
            d = vec(math.copysign(.7, d[0]), math.copysign(.7, d[1]), 0)
            p = vec(x, y, eave - over * slope + lift + .28)
            s.use("fixed", shade_of(tint, .86)), s.sweep([p - d * .7 - Z * .05, p + d * .04 + Z * .10, p + d * .26 + Z * .42, p + d * .12 + Z * .62], [.15, .16, .11, .04], "clay", 6)
    if crown is not None:
        return eave + slope * crown + .16
    rest = half if short is None else short
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a, b = ((x0 + rest, cy, top + .3), (x1 - rest, cy, top + .3)) if x1 - x0 >= y1 - y0 else ((cx, y0 + rest, top + .3), (cx, y1 - rest, top + .3))
    if abs(a[0] - b[0]) + abs(a[1] - b[1]) > .5:
        crest(s, a, b, tint, k, bird)
    else:
        s.use("fixed", GOLD if bird else shade_of(tint, .9)), s.lathe(vec(cx, cy, top), [(.5 * k, -.15), (.55 * k, .2 * k), (.28 * k, .42 * k), (.42 * k, .75 * k), (.36 * k, 1.05 * k), (.12 * k, 1.35 * k), (.16 * k, 1.5 * k), (.02, 2.2 * k)], "bronze" if bird else "clay", s.segments(12, 8, 5))
    return top


def gabled(s, st, x0, x1, y0, y1, eave, slope=.56, over=1.2, lift=.7, sag=.12, step=None, tint=None, k=1.0, bird=False):
    """The noblest roof: hipped below, with a gable above."""
    tint = tint or st.roof_tint
    along = x1 - x0 >= y1 - y0
    half = min(x1 - x0, y1 - y0) / 2
    step = step or half * .46
    swept(s, st, x0, x1, y0, y1, eave, slope, over, lift, sag, tint=tint, crown=step)
    low, rise = eave + slope * step + .02, slope * 1.22 * (half - step)
    s.use("fixed", tint)
    s.gable_roof(x0 + step, x1 - step, y0 + step, y1 - step, low, rise, "x" if along else "y", "grey", .14, .42, "plaster", st.wall_tint, st.wood, rafters=False)
    cx, cy, top = (x0 + x1) / 2, (y0 + y1) / 2, low + rise + .42
    crest(s, (x0 + step - .5, cy, top) if along else (cx, y0 + step - .5, top), (x1 - step + .5, cy, top) if along else (cx, y1 - step + .5, top), tint, k, bird)
    return low + rise


def chamber(s, st, x0, x1, y0, y1, high, z=0.0, S=(), E=(), N=(), W=(), skip="", bays=2.9, arms=1.0, base=None, painted=True, **more):
    """White walls between red posts, a painted beam, brackets under the eaves. Gives the height of the eaves."""
    mass(s, st, x0, x1, y0, y1, high, z, roof=None, S=S, E=E, N=N, W=W, skip=skip, base=base, **more)
    keep, e = "".join(q for q in "SENW" if q not in skip), z + high
    holes = {k: [(o["c"], o["w"] / 2 + .25) for o in v] for k, v in (("S", S), ("E", E), ("N", N), ("W", W))}
    foot = st.base_high if z == 0 and base is not False else 0
    for side, (a, b) in g.rim(x0, x1, y0, y1).items():
        if side in skip:
            continue
        a, b = vec(*a, 0), vec(*b, 0)
        long = float(((b - a) ** 2).sum()) ** .5
        d = (b - a) / long
        o = vec(d[1], -d[0], 0)
        turn = {"S": 0, "E": 90, "N": 180, "W": -90}[side]
        m = max(1, round(long / bays))
        s.use("fixed", st.wood)
        s.bar(a + o * .06 + Z * (e - .12) - d * .1, b + o * .06 + Z * (e - .12) + d * .1, .30, .30, "wood", up=Z)
        if s.detail == 2:
            continue
        s.bar(a + o * .06 + Z * (e - 1.30), b + o * .06 + Z * (e - 1.30), .22, .20, "wood", up=Z)
        for i in range(m + 1):
            c = min(max(long * i / m, .15), long - .15)
            if not any(abs(c - (long / 2 + (q if side in "SE" else -q))) < w for q, w in holes[side]):
                s.use("fixed", st.wood), s.bar(a + d * c + o * .06 + Z * (z + foot), a + d * c + o * .06 + Z * (e - .1), .32, .26, "wood", up=o)
            if arms:
                p = a + d * c + o * .16
                bracket(s, p[0], p[1], e - .62 * arms, turn, arms)
                if i < m and s.detail == 0 and long / m > 2.0:
                    p = p + d * long / m / 2
                    bracket(s, p[0], p[1], e - .62 * arms, turn, arms * .8)
    if painted:
        band(s, x0, x1, y0, y1, e - 1.20, .56, st.frieze, st.frieze_paint, .09, keep, thick=False)
    return e


def open_hall(s, st, x0, x1, y0, y1, high, nx, ny, z=0.0, r=.22, back="", arms=.9, gap=None, beam=True):
    """Posts around a rectangle; `back` names the sides that are closed with a wall."""
    e = z + high
    if back:
        mass(s, st, x0, x1, y0, y1, high, z, roof=None, skip="".join(q for q in "SENW" if q not in back), base=False)
        for q in back:                               # what one sees of it from inside
            a, b = g.rim(x0 + .2, x1 - .2, y0 + .2, y1 - .2)[q]
            s.use("fixed", shade_of(st.wall_tint, .92)), s.wall(b, a, z, e, st.wall)
    places = [(x0 + (x1 - x0) * i / (nx - 1), y, 0 if y == y0 else 180) for i in range(nx) for y in (y0, y1)] + [(x, y0 + (y1 - y0) * i / (ny - 1), 90 if x == x1 else -90) for i in range(1, ny - 1) for x in (x0, x1)]
    for x, y, turn in places:
        if gap and gap[0] < x < gap[1] and y == y0:
            continue
        post(s, st, x, y, z, e - .1, r)
        if arms:
            d = math.radians(turn)
            bracket(s, x + math.sin(d) * .2, y - math.cos(d) * .2, e - .62 * arms, turn, arms)
    s.use("fixed", st.wood)
    for side, (a, b) in g.rim(x0, x1, y0, y1).items():
        s.bar(vec(*a, e - .12), vec(*b, e - .12), .30, .34, "wood", up=Z)
        if beam and s.detail < 2:
            s.bar(vec(*a, e - 1.18), vec(*b, e - 1.18), .18, .20, "wood", up=Z)
    if beam:
        band(s, x0, x1, y0, y1, e - 1.08, .46, st.frieze, st.frieze_paint, .05, thick=False)
        s.use("fixed", shade_of(st.wood, .8))
        for side, (a, b) in g.rim(x0 + .05, x1 - .05, y0 + .05, y1 - .05).items():
            s.quad(vec(*b, e - 1.08), vec(*a, e - 1.08), vec(*a, e - .62), vec(*b, e - .62), "wood", 2)
    s.use("fixed", shade_of(st.wood, .7)), s.poly([vec(x1, y0, e - .02), vec(x0, y0, e - .02), vec(x0, y1, e - .02), vec(x1, y1, e - .02)], "coffers")
    return e


def lantern(s, x, y, z, k=1.0, cord=.5):
    """Round, of silk, with a tassel."""
    if s.detail == 2:
        return
    n_ = s.segments(10, 6, 4)
    p = vec(x, y, z)
    s.use("fixed", DARK), s.pole(p + Z * .3 * k, p + Z * (.3 * k + cord), .025, .025, "wood", 4)
    s.use("player"), s.lathe(p, [(.16 * k, -.34 * k), (.36 * k, -.20 * k), (.42 * k, 0), (.36 * k, .20 * k), (.16 * k, .34 * k)], "linen", n_)
    s.use("fixed", GOLD), s.lathe(p, [(.17 * k, .32 * k), (.17 * k, .42 * k), (.01, .43 * k)], "bronze", n_), s.lathe(p, [(.01, -.46 * k), (.17 * k, -.44 * k), (.17 * k, -.33 * k)], "bronze", n_)
    if s.detail == 0:
        s.use("fixed", (.86, .62, .26)), s.lathe(p, [(.01, -.98 * k), (.09 * k, -.96 * k), (.04 * k, -.46 * k)], "linen", 5)


def terrace(s, st, x0, x1, y0, y1, high, stairs=(("S", 0, 4.0),), rails=True, tint=None, strip="ashlar_fine", tread=.55, top=("paving", (.78, .76, .71))):
    """A platform of stone with stairs (side, middle, width) and railings."""
    tint = tint or st.base_tint
    s.use("fixed", tint), s.block(x0, x1, y0, y1, -1.0, high - .2, strip, "SENW", split=3)
    s.use("fixed", st.stone), s.block(x0 - .15, x1 + .15, y0 - .15, y1 + .15, high - .3, high, "stone", "SENWB")
    s.use("fixed", top[1]), s.quad(vec(x0 - .15, y0 - .15, high), vec(x1 + .15, y0 - .15, high), vec(x1 + .15, y1 + .15, high), vec(x0 - .15, y1 + .15, high), top[0], 3, 3)
    if s.detail < 2:
        s.use("fixed", shade_of(st.stone, .95)), s.block(x0 - .10, x1 + .10, y0 - .10, y1 + .10, -.6, .22, "stone", "TSENW")
    steps = max(2, round(high / .3))
    deep = steps * tread * .62
    for side, c, w in stairs:
        s.use("fixed", st.stone)
        if side == "S":
            s.steps(c - w / 2, c + w / 2, y0 - deep, y0, 0, high, "S", "stone", cheeks=.35, n=steps)
        elif side == "N":
            s.steps(c - w / 2, c + w / 2, y1, y1 + deep, 0, high, "N", "stone", cheeks=.35, n=steps)
        elif side == "E":
            s.steps(x1, x1 + deep, c - w / 2, c + w / 2, 0, high, "E", "stone", cheeks=.35, n=steps)
        else:
            s.steps(x0 - deep, x0, c - w / 2, c + w / 2, 0, high, "W", "stone", cheeks=.35, n=steps)
    if rails:
        q = .22
        for side, (a, b) in {"S": ((x0 + q, y0 + q), (x1 - q, y0 + q)), "N": ((x0 + q, y1 - q), (x1 - q, y1 - q)), "W": ((x0 + q, y0 + q), (x0 + q, y1 - q)), "E": ((x1 - q, y0 + q), (x1 - q, y1 - q))}.items():
            i = 0 if side in "SN" else 1
            at_, cuts = a[i], sorted((c - w / 2 - .3, c + w / 2 + .3) for sd, c, w in stairs if sd == side)
            for c0, c1 in cuts + [(b[i], b[i])]:
                if c0 - at_ > .6:
                    p, r_ = list(a), list(a)
                    p[i], r_[i] = at_, c0
                    stone_rail(s, [p, r_], high, STONE if rails is True else rails)
                at_ = c1


def stone_rail(s, points, z, tint=STONE, high=1.1):
    pts = [vec(*p[:2], z) for p in points]
    for a, b in zip(pts, pts[1:]):
        long = float(((b - a) ** 2).sum()) ** .5
        m = max(1, round(long / (1.9 * (1, 1.5, 4)[s.detail])))
        s.use("fixed", tint)
        for i in range(m + 1):
            p = a + (b - a) * i / m
            s.bar(p, p + Z * high * 1.05, .26, .26, "stone")
            if s.detail == 0:
                s.lathe(p + Z * high * 1.05, [(.10, 0), (.17, .10), (.15, .24), (.02, .36)], "stone", 6)
        s.bar(a + Z * high * .86, b + Z * high * .86, .20, .16, "stone", up=Z)
        s.use("fixed", shade_of(tint, .95)), s.bar(a + Z * high * .34, b + Z * high * .34, .11, high * .60, "stone", up=Z)


def que(s, st, x, y, turn=0.0, w=1.9, high=9.5, child=1, z=0.0, tint=None):
    """One of the two pillars beside a gate: a pier of carved stone, a chamber and a roof on it, a smaller one at its side."""
    tint = tint or STONE
    with s.here(x, y, z, turn):
        for q, (cx, k, hh) in enumerate(((0, 1.0, high), (child * w * 1.55, .66, high * .66))):
            if not child and q:
                break
            a, b = w * k, w * k * .86
            s.use("fixed", shade_of(tint, .9)), s.block(cx - a * 1.18, cx + a * 1.18, -b * 1.2, b * 1.2, -1, .6, "stone", bevel=.06)
            s.use("fixed", tint), s.block(cx - a, cx + a, -b, b, .5, hh * .70, "ashlar_fine", "SENW", taper=.12)
            if s.detail < 2:
                f = b - .02
                s.use("fixed", shade_of(tint, .93)), s.quad(vec(cx - a * .74, -f, hh * .16), vec(cx + a * .74, -f, hh * .16), vec(cx + a * .70, -f + .10 * f, hh * .44), vec(cx - a * .70, -f + .10 * f, hh * .44), "relief", 1, 1)
                s.use("fixed", (.52, .52, .48)), s.quad(vec(cx - a * .80, -f + .02, hh * .50), vec(cx + a * .80, -f + .02, hh * .50), vec(cx + a * .80, -f + .05, hh * .58), vec(cx - a * .80, -f + .05, hh * .58), "leiwen", 1, 1)
            e = hh * .70
            for i in range(3):
                s.use("fixed", (JADE, GOLD, RED)[i]), s.block(cx - a * (.98 + .12 * i), cx + a * (.98 + .12 * i), -b * (.98 + .14 * i), b * (.98 + .14 * i), e + i * .28, e + .28 + i * .28, "wood")
            e += .84
            c, d = a * 1.12, b * 1.16
            s.use("fixed", st.wall_tint), s.block(cx - c, cx + c, -d, d, e, e + 1.5 * k + .5, st.wall, "SENW")
            s.use("fixed", st.wood)
            if s.detail < 2:
                for u in (-c, 0, c):
                    for v in (-d, d):
                        s.bar(vec(cx + u * .97, v, e), vec(cx + u * .97, v, e + 1.5 * k + .5), .18, .18, "wood")
                for v in (-1, 1):
                    s.picture(*(vec(cx + p * v * -1, v * (d + .03), e + r_) for p, r_ in ((-c * .85, .35), (-c * .15, .35), (-c * .15, 1.5 * k + .1), (-c * .85, 1.5 * k + .1))), *st.window) if q == 0 else None
                    s.picture(*(vec(cx + p * v * -1, v * (d + .03), e + r_) for p, r_ in ((c * .15, .35), (c * .85, .35), (c * .85, 1.5 * k + .1), (c * .15, 1.5 * k + .1))), *st.window) if q == 0 else None
            e += 1.5 * k + .5
            swept(s, st, cx - c, cx + c, -d, d, e, .5, .85 * k + .1, .45, .06, short=d * .72, k=.8 * k)
            if q == 0:
                drape(s, cx, -b - .02 + .06, hh * .69, w=1.3 * a / 1.9 + .2, h=hh * .34, emblem=st.emblem)


def bixie(s, x, y, turn=0.0, k=1.0, tint=STONE, strip="stone", high=1.5):
    """A winged lion of stone that guards an entrance."""
    with s.here(x, y, 0, turn):
        s.use("fixed", shade_of(tint, .9) if strip == "stone" else STONE), s.block(-.95 * k, .95 * k, -1.7 * k, 1.7 * k, -.8, high * .3, "stone", bevel=.06), s.block(-.78 * k, .78 * k, -1.5 * k, 1.5 * k, high * .3, high, "stone", bevel=.04)
        with s.here(0, 0, high), s.rougher(): t.animal(s, "lion", .62 * k, tint, strip)
        if s.detail < 2:                             # its wings
            for q in (-1, 1):
                for i in range(4):
                    s.use("fixed", tint), s.sweep([vec(q * .36 * k, -.30 * k + i * .10, high + (1.75 - .08 * i) * k), vec(q * .52 * k, .25 * k + i * .10, high + (2.05 - .16 * i) * k), vec(q * .46 * k, .85 * k + i * .02, high + (2.10 - .26 * i) * k)], [.10 * k, .12 * k, .02], strip, 5)


def pine(s, x, y, high=7.0, lean=1.2, turn=0.0, z=0.0):
    """An old pine whose needles lie in clouds on crooked boughs."""
    with s.here(x, y, z, turn):
        s.use("fixed", (.46, .33, .25))
        k = high / 7
        path = [vec(0, 0, -.5), vec(lean * .3, .1, high * .26), vec(-lean * .15, .2 * k, high * .48), vec(lean * .45, 0, high * .70), vec(lean * .2, 0, high * .92)]
        s.sweep(path, [.34 * k, .26 * k, .22 * k, .15 * k, .06 * k], "bark", s.segments(8, 6, 4))
        for i, (a, b, q, r) in enumerate(((1.7, .3, .50, 1.25), (-1.6, -.3, .60, 1.15), (.9, -.9, .74, 1.1), (-.7, .9, .82, 1.0), (.25, 0, 1.0, 1.05))):
            c = vec(a * k, b * k, high * q)
            if s.detail < 2:
                j = 2 if q < .6 else 3
                s.use("fixed", (.46, .33, .25)), s.sweep([path[j], (path[j] + c) / 2 + Z * .12, c - Z * .1], [.13 * k, .09 * k, .04 * k], "bark", 5)
            for _ in range(2 if s.detail == 0 else 1):
                o = vec(s.chance(-.3, .3), s.chance(-.3, .3), s.chance(-.08, .10)) * k * (s.detail == 0)
                s.bush(c + o, vec(r * k, r * k, .36 * k), 40 if s.detail == 0 else 60, .0, size=.36 * k, greens=PINE)


def bamboos(s, x, y, count=7, high=6.5, r=1.0, z=0.0):
    """A clump of bamboo."""
    m = max(2, round(count * (1, .6, .4)[s.detail]))
    for i in range(m):
        a = i * 2.4
        q = r * math.sqrt((i + .3) / m)
        tall = high * s.chance(.72, 1.1)
        p, e = vec(x + math.cos(a) * q, y + math.sin(a) * q, z), vec(math.cos(a), math.sin(a), 0) * s.chance(.25, .7)
        s.use("fixed", shade_of((.56, .62, .28), s.chance(.85, 1.12)))
        s.sweep([p - Z * .3, p + e * .2 + Z * tall * .5, p + e + Z * tall], [.085, .075, .02], "bamboo", s.segments(6, 4, 3))
        for v in (.55, .75, .95):
            s.bush(p + e * v * v + Z * tall * v, vec(.62, .62, .42), 15, .0, size=.34, greens=((.42, .58, .22), (.50, .66, .26), (.36, .50, .20)))


def plum(s, x, y, high=4.6, r=1.7, blossom=.85, z=0.0, colour=(.94, .68, .70)):
    """A plum tree in flower."""
    with s.here(x, y, z):
        s.use("fixed", (.36, .27, .23))
        s.sweep([vec(0, 0, -.4), vec(.18, .1, high * .3), vec(-.15, 0, high * .55), vec(.1, .1, high * .8)], [.22, .17, .12, .05], "bark", s.segments(7, 5, 4))
        for i in range(6 if s.detail < 2 else 3):
            a = i * 2.2
            c = vec(math.cos(a) * r * .62, math.sin(a) * r * .62, high * (.62 + .07 * (i % 5)))
            if s.detail < 2:
                s.use("fixed", (.36, .27, .23)), s.sweep([vec(0, 0, high * .42), c * .6 + Z * high * .22, c], [.10, .07, .03], "bark", 4)
            s.bush(c, vec(r * .50, r * .50, r * .36), 34 if s.detail == 0 else 40, blossom, size=.24, greens=LEAF, blossoms=[colour, shade_of(colour, 1.08), (.98, .88, .88)])


def drum(s, st, k=1.0, high=1.2):
    """A great drum on its stand; the skins look to the front and to the back."""
    c = vec(0, 0, high + 1.0 * k)
    n_ = s.segments(18, 11, 7)
    s.use("fixed", (.62, .20, .14)), s.lathe(c - Y * .75 * k, [(.86 * k, 0), (1.0 * k, .35 * k), (1.05 * k, .75 * k), (1.0 * k, 1.15 * k), (.86 * k, 1.5 * k)], "planks", n_, up=Y)
    for q in (-1, 1):
        s.use("fixed", (.90, .80, .62)), s.pole(c + Y * q * .70 * k, c + Y * q * .77 * k, .86 * k, .84 * k, "leather", n_, caps=(True, True))
        if s.detail < 2:
            s.use("fixed", GOLD), s.lathe(c + Y * q * .70 * k - Y * .04, [(.88 * k, 0), (.92 * k, .05), (.88 * k, .10)], "bronze", n_, up=Y)
    s.use("fixed", st.wood)
    for x in (-1, 1):
        s.bar(vec(x * .75 * k, 0, 0), vec(x * 1.0 * k, 0, high + .85 * k), .16, .5 * k, "wood", up=Y), s.bar(vec(x * .75 * k, -.7 * k, .08), vec(x * .75 * k, .7 * k, .08), .2, .18, "wood", up=Z)
    s.bar(vec(-.85 * k, 0, high * .45), vec(.85 * k, 0, high * .45), .14, .16, "wood", up=Z)


def bells(s, st, w=4.6, rows=2):
    """A stand with bronze bells of all sizes."""
    s.use("fixed", st.wood)
    for x in (-w / 2, w / 2):
        s.bar(vec(x, 0, 0), vec(x, 0, 2.6), .16, .16), s.bar(vec(x, -.5, .06), vec(x, .5, .06), .2, .14, "wood", up=Z)
    for i in range(rows):
        z = 2.5 - i * 1.15
        s.use("fixed", st.wood), s.bar(vec(-w / 2 - .3, 0, z), vec(w / 2 + .3, 0, z), .16, .18, "wood", up=Z)
        m = (6 + 2 * (1 - i)) if s.detail == 0 else 4
        for j in range(m):
            k = .60 + .5 * j / m + .2 * i
            p = vec(-w / 2 + .4 + (w - .8) * j / (m - 1), 0, z - .16)
            s.use("fixed", (.50, .58, .44) if j % 3 else (.72, .54, .26)), s.lathe(p, [(.30 * k, -.72 * k), (.27 * k, -.40 * k), (.20 * k, -.06 * k), (.01, 0)], "bronze", s.segments(8, 5, 4)), s.pole(p - Z * .02, p + Z * .12, .03, .03, "bronze", 4)


def cauldron(s, k=1.0, fire=True):
    """The three-legged vessel for the ancestors."""
    n_ = s.segments(16, 10, 6)
    s.use("fixed", (.48, .54, .40)), s.lathe(vec(0, 0, 0), [(.02, .70 * k), (.52 * k, .78 * k), (.82 * k, 1.05 * k), (.86 * k, 1.45 * k), (.78 * k, 1.66 * k), (.92 * k, 1.74 * k), (.92 * k, 1.84 * k), (.78 * k, 1.84 * k), (.74 * k, 1.60 * k), (.02, 1.58 * k)], "bronze", n_)
    s.use("fixed", (.60, .66, .48)), s.lathe(vec(0, 0, 0), [(.87 * k, 1.12 * k), (.885 * k, 1.42 * k)], "leiwen", n_)
    s.use("fixed", (.48, .54, .40))
    for a in range(3):
        d = vec(math.cos(a * 2.094 + .5), math.sin(a * 2.094 + .5), 0) * k
        s.sweep([d * .62 + Z * .95 * k, d * .84 + Z * .55 * k, d * .80 + Z * 0], [.15 * k, .10 * k, .13 * k], "bronze", s.segments(7, 5, 4))
    if s.detail < 2:
        for q in (-1, 1):
            s.sweep([vec(q * .80 * k, -.25 * k, 1.8 * k), vec(q * .90 * k, -.25 * k, 2.25 * k), vec(q * .90 * k, .25 * k, 2.25 * k), vec(q * .80 * k, .25 * k, 1.8 * k)], [.07 * k] * 4, "bronze", 5)
    if fire:
        t.embers(s, .7 * k, 1.60 * k)


def bin_(s, x, y, r=1.5, high=3.4, z=0.0, tint=(.86, .74, .56)):
    """A round granary with a tiled cap, as in the tombs of the Han."""
    n_ = s.segments(18, 11, 7)
    with s.here(x, y, z):
        s.use("fixed", STONE)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            s.block(math.cos(a) * r * .75 - .2, math.cos(a) * r * .75 + .2, math.sin(a) * r * .75 - .2, math.sin(a) * r * .75 + .2, -.5, .55, "stone")
        s.use("fixed", (.52, .36, .24)), s.lathe(vec(0, 0, .5), [(.01, 0), (r * 1.08, .02), (r * 1.08, .20), (r * .9, .22)], "planks", n_)
        s.use("fixed", tint), s.lathe(vec(0, 0, .7), [(r * .96, 0), (r, high * .5), (r * .97, high)], "daub", n_)
        s.use("fixed", (.56, .40, .26))
        for q in (.25, .75):
            s.lathe(vec(0, 0, .7), [(r * 1.0, high * q - .07), (r * 1.03, high * q), (r * 1.0, high * q + .07)], "rope", n_)
        s.use("fixed", GREY), s.cone_roof(vec(0, 0, 0), r, .7 + high, r * .72, "shingles", .55, n_, .2, 1.0, .0, RED)
        s.use("fixed", shade_of(GREY, .85)), s.lathe(vec(0, 0, .7 + high + r * .72), [(.34, -.2), (.36, .15), (.18, .3), (.02, .7)], "clay", 8)
        if s.detail < 2:
            s.picture(vec(-.42, -r - .04, 1.3), vec(.42, -r - .04, 1.3), vec(.42, -r - .04, 2.4), vec(-.42, -r - .04, 2.4), "doors", 0)


def portal(s, st, x, y, turn=0.0, w=2.6, high=4.0, leaves=True, flank=.9, lamps=True):
    """The gate in the wall of a court with its own little roof."""
    with s.here(x, y, 0, turn):
        a = w / 2
        for q in (-1, 1):
            p, r_ = sorted((q * a, q * (a + flank)))
            s.use("fixed", st.wall_tint), s.block(p, r_, -.55, .55, -.8, high - .1, st.wall, "SENW")
            s.use("fixed", st.base_tint), s.block(p - .06, r_ + .06, -.62, .62, -.8, .7, st.base, "TSENW")
            post(s, st, q * a, -.62, 0, high - .15, .17), post(s, st, q * a, .62, 0, high - .15, .17)
        s.use("fixed", st.wood)
        for yy in (-.62, .62):
            s.bar(vec(-a - flank, yy, high - .2), vec(a + flank, yy, high - .2), .24, .30, "wood", up=Z)
        s.use("fixed", st.frieze_paint), s.quad(vec(-a, -.56, high - 1.0), vec(a, -.56, high - 1.0), vec(a, -.56, high - .35), vec(-a, -.56, high - .35), st.frieze, 1)
        s.quad(vec(a, .56, high - 1.0), vec(-a, .56, high - 1.0), vec(-a, .56, high - .35), vec(a, .56, high - .35), st.frieze, 1)
        for q in (-1, 0, 1):
            bracket(s, q * a, -.66, high - .5, 0, .7), bracket(s, q * a, .66, high - .5, 180, .7)
        swept(s, st, -a - flank, a + flank, -.8, .8, high, .66, .8, .42, .05, short=.55, k=.75)
        if leaves:
            g.leaves_of_gate(s, -a + .1, a - .1, .1, .1, high - 1.0, "planks", RED, picture=2, thick=.2)
        s.use("fixed", STONE), s.block(-a - .1, a + .1, -.9, .9, -.4, .12, "stone")
        if lamps:
            for q in (-1, 1):
                lantern(s, q * (a + .5), -1.25, high - 1.0, .8, .75)


def court(s, st, x0, x1, y0, y1, gate_at=0.0, gate_w=2.6, high=2.7, gate_high=4.0, sides="SENW", **more):
    """A wall with grey tiles around a court and a gate in front."""
    k = gate_w / 2 + .9
    a, b = gate_at - k, gate_at + k
    if "S" in sides:
        enclosure(s, st, [(x0, y0), (a, y0)], high) if a - x0 > .6 else None
        enclosure(s, st, [(b, y0), (x1, y0)], high) if x1 - b > .6 else None
        portal(s, st, gate_at, y0, 0, gate_w, gate_high, **more)
    if "E" in sides:
        enclosure(s, st, [(x1, y0), (x1, y1)], high)
    if "N" in sides:
        enclosure(s, st, [(x1, y1), (x0, y1)], high)
    if "W" in sides:
        enclosure(s, st, [(x0, y1), (x0, y0)], high)


def storeys(s, st, w, d, heights, z=0.0, step=.7, out=1.1, slope=.5, lower=None, top="gabled", galleries=True, door_=True, wins=None, k=1.0, bird=True, lamps=True, lift=.6):
    """A tower: every storey a bit smaller than the one below, with a skirt of tiles and a gallery. Gives the height of its top."""
    for i, high in enumerate(heights):
        a, b = w / 2 - step * i, d / 2 - step * i
        kind = lower if lower and i == 0 else st
        m = wins or max(1, round((2 * a - 1.6) / 2.4))
        front = panes(kind, m, 2 * a - 2.6, .9 if i else 1.6, 1.2, 1.5) if m > 1 else [pane(kind, 0, .9)]
        if i == 0 and door_:
            front = [door(kind, 0, 2.0, 3.3, min(.14, z + .14) if z == 0 else .08, steps=0)] + ([pane(kind, -a + 1.3, 1.6, 1.2), pane(kind, a - 1.3, 1.6, 1.2)] if a > 3.2 else [])
        side = panes(kind, max(1, round((2 * b - 1.6) / 2.4)), 2 * b - 2.6, .9 if i else 1.6, 1.2, 1.5) if b > 2.2 else [pane(kind, 0, .9)]
        e = chamber(s, kind, -a, a, -b, b, high, z, S=front, N=panes(kind, max(1, m), max(2 * a - 2.6, .1), .9 if i else 1.6, 1.2, 1.5), E=side, W=side, arms=.85 * k, base=None if z == 0 else False)
        last = i == len(heights) - 1
        if not last:
            z = swept(s, st, -a, a, -b, b, e, slope, out, lift, .06, crown=step)
            if galleries and s.detail < 2:
                q = .30
                rail(s, [(-a + q, -b + q), (a - q, -b + q), (a - q, b - q), (-a + q, b - q)], z - slope * (step - q) + .02, .95, st.wood, True)
            if lamps and s.detail < 2:
                for x in (-a - out * .5, a + out * .5):
                    lantern(s, x, -b - out * .5, e - 1.0, .8, .6)
        else:
            z = (gabled if top == "gabled" else swept)(s, st, -a, a, -b, b, e, slope * 1.15, out * 1.05, lift * 1.1, .10, k=.9 * k, bird=bird)
    return z


def pond(s, x, y, w, d, z=0.0, plants=True):
    with s.here(x, y, z):
        t.pool(s, w, d, STONE, (.18, .36, .34), .3, .32, lilies=plants)
        if s.detail < 2:
            with s.rougher():
                for i in range(5 if s.detail == 0 else 2):
                    s.use("fixed", shade_of((.62, .61, .58), s.chance(.8, 1.1))), s.ball(vec(w * s.chance(-.52, .52), (-1 if i % 2 else 1) * d * .52, .2), s.chance(.25, .5), "rock", .25, 7)


def rocks(s, x, y, k=1.0, z=0.0):
    """Stones as garden lovers set them."""
    with s.here(x, y, z):
        for a, b, r, f in ((0, 0, .8, 1.7), (.8, .2, .5, 1.1), (-.7, .3, .55, .9), (.2, -.6, .38, .7)):
            s.use("fixed", shade_of((.62, .63, .62), s.chance(.85, 1.08))), s.ball(vec(a * k, b * k, r * k * .5), r * k, "rock_lime", .32, s.segments(9, 6, 4), f)


# Houses ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def house_court(s, st, variant=0):
    """A hall and a wing around a court, a wall with a gate in front."""
    m = -1 if variant % 2 else 1
    floor(s, -6.6, 6.6, -6.6, 6.6, *st.floor)
    e = chamber(s, st, -6.2, 6.2, .8, 6.2, 4.2, S=[door(st, 0, 2.0, 3.2), pane(st, -2.6), pane(st, 2.6), pane(st, -4.9), pane(st, 4.9)], N=panes(st, 4, 9), E=[pane(st, 0)], W=[pane(st, 0)])
    gabled(s, st, -6.2, 6.2, .8, 6.2, e, .58)
    x0, x1 = sorted((m * 6.2, m * 2.6))
    e = chamber(s, st, x0, x1, -5.8, .5, 3.4, skip="N", **{"W" if m > 0 else "E": [door(st, 1.0, 1.6, 2.7), pane(st, -1.4, 1.4, 1.1, 1.3)], "E" if m > 0 else "W": panes(st, 2, 3, 1.4, 1.1, 1.3)}, S=[pane(st, 0, 1.4, 1.2, 1.3)], arms=.75)
    swept(s, st, x0, x1, -5.8, .4, e, .55, .8, .45, .08, k=.7)
    court(s, st, -6.3, 6.3, -6.3, .6, -m * 2.0, 2.2, 2.5, 3.7, sides="S")
    enclosure(s, st, [(-m * 6.3, .8), (-m * 6.3, -6.3)] if m > 0 else [(-m * 6.3, -6.3), (-m * 6.3, .8)], 2.5)
    plum(s, -m * 4.6, -2.8, 4.8, 1.7)
    if s.detail < 2:
        with s.at(-m * 1.2, -1.2, 0, .1): t.table(s, 1.2, .8, .5, st.wood)
        with s.at(-m * 5.2, .2, 0, .1): t.vases(s, 3, 1.0, .4, forms=("jar", "pithos"), tints=(JADE, t.TERRA, (.5, .5, .48)), painted=0)
        with s.at(m * 1.7, -5.2, 0, .1): t.pot(s, .9, blossom=.6)
        rocks(s, -m * 5.4, -5.2, .7), greenery(s, -m * 4.0, -5.3, 1.0, 22, .2, greens=LEAF)
        for x in (-1.4, 1.4):
            lantern(s, x, .1, 3.0, .85, .7)
    colours(s, st, m * 5.4, 5.6, 5.4, 5.6, (2.4, 1.5), garrison=(-m * 5.4, 5.6, 5.4, 5.4))


def house_lou(s, st, variant=0):
    """A house as a tower: three storeys, as they stand in the tombs of rich families."""
    m = -1 if variant % 2 else 1
    floor(s, -6.4, 6.4, -6.4, 6.4, *st.floor)
    with s.here(-m * 1.6, 1.8):
        storeys(s, st, 7.6, 7.0, (4.2, 3.4, 3.0), step=.85, lower=st)
    x0, x1 = sorted((m * 2.6, m * 6.2))
    e = chamber(s, st, x0, x1, -1.2, 5.4, 3.4, skip="W" if m > 0 else "E", S=[door(st, 0, 1.6, 2.7)], **{"E" if m > 0 else "W": panes(st, 2, 3.4, 1.3, 1.1, 1.3)}, N=[pane(st, 0, 1.4, 1.1, 1.3)], arms=.75)
    swept(s, st, x0, x1, -1.2, 5.4, e, .52, .8, .45, .06, k=.7)
    court(s, st, -6.3, 6.3, -6.2, 6.2, m * 1.4, 2.2, 2.4, 3.6, sides="SEW" )
    pine(s, -m * 4.6, -4.2, 5.6, .9, 40)
    if s.detail < 2:
        pond(s, -m * 1.8, -4.4, 2.6, 1.7, .1)
        with s.at(m * 5.2, -3.4, 90, .1): t.bench(s, 1.6, st.wood)
        with s.at(m * 4.9, -5.2, 0, .1): t.pot(s, .9, blossom=.7)
        greenery(s, m * 5.6, -2.2, 1.0, 22, .3, greens=LEAF)
    colours(s, st, m * 5.2, 4.6, 4.4, 5.8, (2.4, 1.5), garrison=(-m * 5.6, 5.6, 0, 9.0))


def house_farm(s, st, variant=0):
    """Clay between dark posts, a corner of bamboo, chickens' yard."""
    st = FARM.but(emblem=st.emblem)
    m = -1 if variant % 2 else 1
    floor(s, -6.4, 6.4, -6.4, 6.4, *st.floor)
    e = chamber(s, st, -5.8, 5.8, .6, 5.6, 3.9, S=[door(st, -m * .8, 1.8, 3.0), pane(st, m * 2.2), pane(st, m * 4.4), pane(st, -m * 4.0)], N=panes(st, 4, 8.6), E=[pane(st, 0)], W=[pane(st, 0)], arms=.8)
    s.use("fixed", (.52, .52, .50)), s.gable_roof(-5.8, 5.8, .6, 5.6, e, 2.0, "x", "grey", 1.0, .8, st.wall, st.wall_tint, st.wood)
    crest(s, (-6.4, 3.1, e + 2.3), (6.4, 3.1, e + 2.3), (.50, .50, .49), .75)
    x0, x1 = sorted((m * 2.2, m * 5.8))
    e = chamber(s, st, x0, x1, -5.0, .4, 3.2, skip="N", **{"W" if m > 0 else "E": [door(st, .6, 1.6, 2.6), pane(st, -1.6, 1.3, 1.0, 1.2)], "E" if m > 0 else "W": [pane(st, 0, 1.3, 1.0, 1.2)]}, S=[pane(st, 0, 1.3, 1.0, 1.2)], arms=.7)
    s.use("fixed", (.74, .60, .38)), s.gable_roof(x0, x1, -5.0, .8, e, 1.9, "y", "thatch", .8, .7, st.wall, st.wall_tint, st.wood)
    t.fence(s, vec(-m * 6.2, -6.0, 0), vec(m * 1.6, -6.0, 0), 1.5, (.66, .60, .34), wicker=True), t.fence(s, vec(-m * 6.2, .4, 0), vec(-m * 6.2, -6.0, 0), 1.5, (.66, .60, .34), wicker=True)
    bamboos(s, -m * 5.0, -4.6, 9, 6.4, 1.1)
    if s.detail < 2:
        with s.at(-m * 1.6, -3.8, 0, .1): t.garden(s, 2.0, 1.4, 4)
        with s.at(m * .8, -1.6, 0, .1): t.millstone(s)
        with s.at(-m * 5.0, -.2, 0, .1): t.vases(s, 3, 1.0, .4, forms=("jar", "pithos"), painted=0)
        with s.at(-m * 3.4, -.4, 0, .1): t.basket(s, content="grain")
        with s.at(m * 1.2, -4.8, 20, .1): t.firewood(s, 1.2, 4)
        greenery(s, m * 6.0, -5.2, 1.0, 24, .3, greens=LEAF)
    colours(s, st, m * 4.0, 5.0, 4.6, 6.0, (2.4, 1.5), garrison=(-m * 4.6, 5.0, 4.6, 5.8))


def house_gallery(s, st, variant=0):
    """Two storeys with a gallery to the street, a garden with a pond."""
    m = -1 if variant % 2 else 1
    floor(s, -6.4, 6.4, -6.4, 6.4, *st.floor)
    z = 4.0
    chamber(s, st, -5.6, 5.6, -.2, 5.8, z, S=[door(st, 0, 2.0, 3.2), pane(st, -2.6), pane(st, 2.6), pane(st, -4.4), pane(st, 4.4)], N=panes(st, 4, 8.4), E=panes(st, 2, 2.8), W=panes(st, 2, 2.8), arms=0, painted=False)
    for i in range(5):
        post(s, st, -5.4 + 2.7 * i, -2.0, .1, z - .1, .19)
    s.use("fixed", RED), s.block(-5.9, 5.9, -2.3, 5.9, z - .05, z + .18, "planks", "TBNESW")
    rail(s, [(-5.7, -.2), (-5.7, -2.1), (5.7, -2.1), (5.7, -.2)], z + .18, 1.0, st.wood)
    e = chamber(s, st, -5.6, 5.6, -.2, 5.8, 3.6, z + .18, S=[door(st, 0, 1.8, 2.8, .05, steps=0)] + [pane(st, x, .9, 1.4) for x in (-4.2, -2.3, 2.3, 4.2)], N=panes(st, 4, 8.4, .9), E=panes(st, 2, 2.8, .9), W=panes(st, 2, 2.8, .9))
    for i in range(5):
        post(s, st, -5.4 + 2.7 * i, -2.0, z + .18, e - .3, .15, False)
    gabled(s, st, -5.7, 5.7, -1.9, 5.8, e, .54, 1.0)
    enclosure(s, st, [(-6.2, -6.0), (m * -1.4 - 1.2 if m > 0 else 1.4 - 1.2, -6.0)], 1.5), enclosure(s, st, [((m * -1.4 + 1.2) if m > 0 else 1.4 + 1.2, -6.0), (6.2, -6.0)], 1.5)
    pond(s, m * 3.4, -4.2, 3.4, 1.9, .1), plum(s, -m * 5.2, -4.4, 4.2, 1.4, colour=(.96, .90, .86))
    if s.detail < 2:
        bamboos(s, m * 5.8, -4.4, 5, 4.6, .4), rocks(s, m * 1.2, -4.9, .55, .1)
        with s.at(-m * 3.6, -3.4, 0, .1): t.bench(s, 1.4, st.wood)
        for x in (-4.0, -1.35, 1.35, 4.0):
            lantern(s, x, -2.0, 2.9, .75, .7)
        with s.at(-4.8, -1.2, 0, .1): t.pot(s, .8, blossom=.8)
        with s.at(4.8, -1.2, 0, .1): t.pot(s, .8, blossom=.8)
    colours(s, st, -m * 5.0, 5.2, e + .8, 5.0, (2.4, 1.5), garrison=(m * 5.0, 5.2, e + .8, 4.8))


# Work ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def storehouse(s, st):
    """A granary on stone feet with a gallery, round bins, timber and ore in the yard."""
    floor(s, -7.3, 7.3, -9.0, 9.0, "paving", (.72, .68, .60))
    s.use("fixed", STONE)
    for x in (-4.6, -1.5, 1.6, 4.7):
        for y in (.0, 3.6, 7.2):
            s.block(x - .3, x + .3, y - .3, y + .3, -.6, 1.3, "stone", taper=.06)
    s.use("fixed", RED), s.block(-5.6, 5.6, -1.2, 8.2, 1.25, 1.55, "planks", "TBNESW")
    e = chamber(s, st, -5.0, 5.0, .2, 7.8, 4.6, 1.55, S=[door(st, 0, 2.4, 3.2, .05, steps=0), pane(st, -3.2, 2.2, 1.3, .8), pane(st, 3.2, 2.2, 1.3, .8)], N=panes(st, 4, 7, 2.6, 1.0, .8), E=panes(st, 3, 5, 2.6, 1.0, .8), W=panes(st, 3, 5, 2.6, 1.0, .8), base=False)
    gabled(s, st, -5.0, 5.0, .2, 7.8, e, .60, 1.2, bird=True)
    for x in (-2.4, 2.4):                            # vents on the roof
        with s.here(x, 2.4, e + 1.3): s.use("fixed", st.wall_tint), s.block(-.7, .7, -.7, .9, -.6, .9, "plaster", "SENW"), s.picture(vec(-.5, -.73, .1), vec(.5, -.73, .1), vec(.5, -.73, .8), vec(-.5, -.73, .8), *st.window), swept(s, st, -.7, .7, -.7, .9, .9, .6, .35, .2, .0, short=.5, k=.4)
    rail(s, [(-5.4, .2), (-5.4, -1.0), (-1.5, -1.0)], 1.55, 1.0, st.wood), rail(s, [(1.5, -1.0), (5.4, -1.0), (5.4, .2)], 1.55, 1.0, st.wood)
    s.use("fixed", shade_of(RED, .9)), s.poly([vec(-1.3, -5.0, .1), vec(1.3, -5.0, .1), vec(1.3, -1.1, 1.52), vec(-1.3, -1.1, 1.52)], "planks"), s.poly([vec(-1.3, -1.1, 1.52), vec(-1.3, -1.1, 0), vec(-1.3, -5.0, .1)], "planks"), s.poly([vec(1.3, -5.0, .1), vec(1.3, -1.1, 0), vec(1.3, -1.1, 1.52)], "planks")
    bin_(s, -5.0, -5.0, 1.5, 3.2), bin_(s, -4.6, -8.0 + .3, 1.1, 2.4)
    with s.at(4.8, -4.4, 90, .1): t.logs(s, 8, 3.2, .26)
    if s.detail < 2:
        with s.at(5.2, -7.4, 0, .1): t.blocks(s, 7, .7, STONE)
        with s.at(2.4, -7.4, 0, .1): t.ingots(s, 7)
        with s.at(.4, -7.3, 90, .1): t.cart(s, st.wood, load="hay", w=1.4, length=2.2, r=.75)
        with s.at(-2.6, -3.0, 0, .1): t.sacks(s, 5)
        with s.at(3.0, -2.2, 0, .1): t.crate(s, content="grain")
        greenery(s, 7.0, 4, 1.0, 24, .1, greens=LEAF), greenery(s, -6.9, 5, 1.0, 24, .1, greens=LEAF)
    for x in (-1.9, 1.9):
        lantern(s, x, -.8, 4.6, .9, .7)
    colours(s, st, 4.2, 7.0, e + .9, 5.2, (2.8, 1.7), garrison=(-4.2, 7.0, e + .9, 5.0))


def farmstead(s, st):
    """A farm with a threshing floor, bins, a mill driven by the foot and the winnowing machine."""
    st = FARM
    floor(s, -8.8, 8.8, -8.8, 8.8, *st.floor)
    e = chamber(s, st, -7.6, 3.4, 2.6, 8.0, 4.1, S=[door(st, -2.2, 2.0, 3.1), pane(st, -6.2), pane(st, -4.4), pane(st, .4), pane(st, 2.2)], N=panes(st, 4, 8), E=[pane(st, 0)], W=[pane(st, 0)], arms=.85)
    gabled(s, st, -7.6, 3.4, 2.6, 8.0, e, .58, 1.1, tint=(.52, .52, .50))
    e = open_hall(s, st, -8.0, -4.0, -4.6, 2.2, 3.4, 2, 3, r=.19, back="W", arms=.7)
    s.use("fixed", (.76, .62, .38)), s.gable_roof(-8.0, -4.0, -4.6, 2.2, e, 1.9, "y", "thatch", .7, .6, "daub", st.wall_tint, st.wood)
    bin_(s, 6.6, 6.4, 1.7, 3.9), bin_(s, 7.0, 2.6, 1.3, 3.0)
    s.use("fixed", (.86, .72, .48)), s.lathe(vec(2.4, -3.0, 0), [(3.4, -.5), (3.3, .14), (.01, .16)], "earth", s.segments(24, 14, 8))
    if s.detail < 2:
        with s.here(2.4, -3.2, .16, 25):              # the winnowing machine
            s.use("fixed", (.62, .44, .28)), s.lathe(vec(-.9, .5, 1.5), [(.95, -1.0), (.95, 0)], "planks", 14, up=Y), s.pole(vec(-.9, -.52, 1.5), vec(-.9, .52, 1.5), .95, .95, "planks", s.segments(14, 8, 6), caps=(True, True))
            s.block(-.7, 2.0, -.5, .5, .75, 1.7, "planks"), s.block(-.1, .9, -.45, .45, 1.7, 2.3, "planks", taper=-.12)
            for x in (-1.5, -.3, 1.8):
                for y in (-.42, .42):
                    s.bar(vec(x, y, 0), vec(x, y, .9), .13, .13)
            s.use("fixed", DARK), s.pole(vec(-.9, -.75, 1.5), vec(-.9, -.5, 1.5), .1, .1, "wood", 6), s.bar(vec(-.9, -.72, 1.5), vec(-.5, -.72, 1.8), .08, .08)
            s.use("fixed", (.90, .74, .40)), s.lathe(vec(2.5, 0, 0), [(.9, 0), (.4, .4), (.02, .6)], "grain", 10)
        with s.here(-6.0, -2.8, .1, 90):              # the hammer for rice
            s.use("fixed", (.52, .37, .25)), s.bar(vec(-1.6, 0, .75), vec(1.4, 0, .95), .24, .24), s.bar(vec(-.2, -.5, .8), vec(-.2, .5, .8), .16, .16), s.bar(vec(1.3, 0, 1.0), vec(1.3, 0, .2), .3, .3)
            for y in (-.45, .45):
                s.bar(vec(-.2, y, 0), vec(-.2, y, .95), .16, .16)
            s.use("fixed", STONE), s.lathe(vec(1.3, 0, 0), [(.6, 0), (.62, .4), (.45, .4), (.3, .1), (.01, .08)], "stone", 10)
        with s.at(5.2, -6.6, 0, .1): t.straw_bundles(s, 6)
        with s.at(-1.6, -7.2, 0, .1): t.basket(s, content="grain")
        with s.at(-2.6, -6.6, 0, .1): t.basket(s, content="apples")
        with s.at(-6.4, 1.0, 0, .1): t.sacks(s, 4)
        with s.at(-1.0, 1.4, 0, .1): t.vases(s, 4, 1.4, .5, forms=("jar", "pithos"), painted=0)
        with s.at(-6.0, -7.2, 0, .1): t.garden(s, 2.4, 1.3, 4)
        greenery(s, -8.4, 6, 1.0, 24, .1, greens=LEAF), greenery(s, 3.6, 8.4, 1.0, 24, .1, greens=LEAF)
    t.fence(s, vec(-8.6, -8.5, 0), vec(-.4, -8.5, 0), 1.4, (.66, .60, .34), wicker=True), t.fence(s, vec(4.2, -8.5, 0), vec(8.5, -8.5, 0), 1.4, (.66, .60, .34), wicker=True), t.fence(s, vec(8.5, -8.5, 0), vec(8.5, .6, 0), 1.4, (.66, .60, .34), wicker=True)
    bamboos(s, 7.4, -6.8, 8, 6.6, 1.0), plum(s, 5.6, .0, 4.6, 1.5, .55)
    drape(s, -.2, 2.3, 3.0, w=1.1, h=1.9, emblem=st.emblem)
    colours(s, st, 2.4, 7.2, 5.0, 5.6, (2.6, 1.6), garrison=(-6.8, 7.2, 5.0, 5.4))


def corral(s, st):
    """A yard with a tiled shelter, bamboo rails and a trough under a plum tree."""
    st = FARM
    floor(s, -10.6, 10.6, -9.6, 9.6, "earth", (.76, .60, .42))
    e = open_hall(s, st, -9.6, 9.6, 4.8, 9.0, 3.6, 7, 2, r=.2, back="N", arms=.8)
    s.use("fixed", (.52, .52, .50)), s.gable_roof(-9.6, 9.6, 4.8, 9.0, e, 1.7, "x", "grey", .9, .8, "daub", st.wall_tint, st.wood)
    crest(s, (-10.2, 6.9, e + 2.0), (10.2, 6.9, e + 2.0), (.50, .50, .49), .7)
    pts = [(-9.9, 4.6), (-9.9, -8.9), (-2.4, -8.9)], [(2.4, -8.9), (9.9, -8.9), (9.9, 4.6)]
    for line in pts:
        for a, b in zip(line, line[1:]):
            long = math.hypot(b[0] - a[0], b[1] - a[1])
            m = round(long / 1.5) if s.detail < 2 else round(long / 4)
            s.use("fixed", BAMBOO)
            for i in range(m + 1):
                p = vec(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m, 0)
                s.pole(p - Z * .5, p + Z * s.chance(1.75, 2.1), .13, .12, "bamboo", s.segments(7, 5, 3))
            for z in (.55, 1.1, 1.6):
                s.use("fixed", shade_of(BAMBOO, .92)), s.pole(vec(*a, z), vec(*b, z), .09, .09, "bamboo", s.segments(6, 4, 3))
    for x in (-2.4, 2.4):
        post(s, st, x, -8.9, 0, 4.0, .22)
    s.use("fixed", st.wood), s.bar(vec(-3.2, -8.9, 3.6), vec(3.2, -8.9, 3.6), .26, .34, "wood", up=Z)
    swept(s, st, -2.9, 2.9, -9.3, -8.5, 4.0, .7, .5, .3, .0, short=.3, k=.6, tint=(.50, .50, .49))
    for x, w in ((-6.4, 5.6), (0, 5.6), (6.4, 5.6)):
        with s.at(x, 7.8, 0, .1): t.hay(s, w / 1.6 * .7, .8, .6)
    with s.at(6.4, -1.0, 90, .1): t.trough(s, 2.6, .8, .6, STONE)
    with s.at(-6.6, .8, 0, .1): t.haystack(s, 1.3, 2.4)
    plum(s, 7.0, -5.6, 5.0, 1.9, .7), bamboos(s, -9.0, -7.6, 6, 5.6, .5)
    if s.detail < 2:
        with s.at(-7.6, -6.8, 0, .1): t.trough(s, 2.0, .7, .5, (.52, .37, .25), "grain", "wood")
        with s.at(4.8, 3.6, 0, .1): t.straw_bundles(s, 4)
        with s.at(-3.6, 3.4, 0, .1): t.basket(s, content="grain")
        greenery(s, 9.4, -8.0, 1.0, 22, .3, greens=LEAF)
    lantern(s, 0, -8.9, 2.8, .9, .5)
    drape(s, -4.6, 4.62, 3.1, w=1.1, h=1.9, emblem=st.emblem), drape(s, 4.6, 4.62, 3.1, w=1.1, h=1.9, emblem=st.emblem)
    colours(s, st, 9.0, 8.4, 4.4, 5.6, (2.6, 1.6), garrison=(-9.0, 8.4, 4.4, 5.4))


def waterwheel(s, r=2.4, w=1.0, tint=(.46, .32, .22)):
    """A wheel with paddles on an axle along y."""
    c = vec(0, 0, 0)
    n_ = 16 if s.detail == 0 else 10 if s.detail == 1 else 6
    for y in (-w / 2, w / 2):
        ring = [vec(math.cos(2 * math.pi * i / n_) * r * .86, y, math.sin(2 * math.pi * i / n_) * r * .86) for i in range(n_)]
        s.use("fixed", tint)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            s.bar(a, b, .12, .26, "wood", up=a + b)
        for i in range(0, n_, 2):
            s.bar(c + Y * y, ring[i], .12, .12, "wood", up=Y)
    for i in range(n_):
        a = 2 * math.pi * i / n_
        d = vec(math.cos(a), 0, math.sin(a))
        s.use("fixed", shade_of(tint, s.chance(.9, 1.2))), s.bar(d * r * .72, d * r, w, .09, "planks", up=vec(-d[2], 0, d[0]))
    s.use("fixed", DARK), s.pole(vec(0, -w / 2 - .5, 0), vec(0, w / 2 + 1.6, 0), .17, .17, "wood", 8)


def forge(s, st):
    """A blast furnace whose bellows are driven by water, as Du Shi built them."""
    floor(s, -11.4, 11.4, -11.4, 11.4, "paving", (.62, .58, .54))
    # the stream at the side
    s.use("fixed", STONE)
    for x in (6.6, 10.6):
        s.block(x - .35, x + .35, -11.2, 11.0, -.8, .75, "ashlar", bevel=.05, split=6)
    s.use("fixed", (.20, .40, .40)), s.quad(vec(6.9, -11.2, .35), vec(10.3, -11.2, .35), vec(10.3, 11.0, .35), vec(6.9, 11.0, .35), "water", 1, 6)
    with s.here(8.6, -1.0, 2.2, 90): waterwheel(s, 2.5, 1.6)
    s.use("fixed", st.wood)
    for x in (6.5, 10.7):
        s.bar(vec(x, -1.0, .4), vec(x, -1.0, 2.5), .4, .5)
    # the furnace: a tower of clay and brick
    n_ = s.segments(20, 12, 7)
    with s.here(1.4, 3.8):
        s.use("fixed", (.66, .50, .38)), s.lathe(vec(0, 0, 0), [(2.9, -1), (2.8, 1.6), (2.2, 5.2), (1.5, 8.0), (1.55, 8.3), (1.2, 8.3), (1.1, 7.6), (.02, 7.4)], "brick", n_)
        t.embers(s, 1.05, 7.6)
        s.use("fixed", (.44, .42, .40))
        for z, q in ((1.7, 2.82), (3.6, 2.5), (5.4, 2.2)):
            s.lathe(vec(0, 0, z), [(q, -.12), (q + .08, 0), (q, .12)], "iron", n_)
        s.use("fixed", (.2, .14, .12)), s.block(-.9, .9, -3.1, -2.4, -.3, 1.6, "stone")
        with s.here(0, -3.0, .1): t.embers(s, .7, .5)
        s.use("fixed", (.62, .60, .56)), s.block(-1.3, -.8, -3.3, -2.2, -.3, 1.9, "stone"), s.block(.8, 1.3, -3.3, -2.2, -.3, 1.9, "stone"), s.block(-1.3, 1.3, -3.3, -2.2, 1.8, 2.3, "stone")
    # beam and box bellows between wheel and furnace
    s.use("fixed", (.50, .35, .23))
    s.bar(vec(6.0, -1.0, 2.2), vec(4.2, .6, 2.6), .22, .22), s.block(3.9, 5.9, 2.4, 4.8, .1, 1.9, "planks", bevel=.05), s.bar(vec(4.3, .6, 0), vec(4.3, .6, 3.6), .26, .26), s.bar(vec(4.3, .6, 2.6), vec(4.8, 2.5, 1.2), .16, .16)
    # workshop
    e = open_hall(s, st, -10.4, -1.8, -4.4, 6.0, 4.6, 4, 4, r=.24, back="W")
    gabled(s, st, -10.4, -1.8, -4.4, 6.0, e, .56, 1.2, bird=True)
    e = chamber(s, st, -10.4, -2.6, 6.4, 10.6, 3.8, S=[], N=panes(st, 3, 5), E=[door(st, 0, 1.6, 2.8)], W=[pane(st, 0)], arms=.75)
    swept(s, st, -10.4, -2.6, 6.4, 10.6, e, .55, .8, .45, .08, k=.75)
    with s.at(-8.4, 3.2, 90, .1): t.hearth(s, chimney=0)
    with s.at(-5.4, 1.4, 30, .1): t.anvil(s)
    with s.at(-3.6, -2.2, -20, .1): t.anvil(s)
    if s.detail < 2:
        with s.at(-9.4, -1.6, 90, .1): t.spear_rack(s, 2.4, 7, 0, wood=st.wood)
        with s.at(-6.4, 4.8, 0, .1): t.table(s, 2.0, .8, .9, st.wood)
        with s.at(-6.4, -6.4, 0, .1): t.ingots(s, 9, (.5, .5, .52))
        with s.at(-9.0, -7.6, 0, .1): t.firewood(s, 2.4, 5)
        with s.at(.6, -6.4, 12, .1): t.cart(s, st.wood, w=1.4, length=2.2, r=.7)
        with s.at(3.4, -8.4, 0, .1): t.boulders(s, 6, .42, 1.0, (.50, .36, .30))
        with s.at(3.2, 9.4, 0, .1): t.barrel(s, open_="water")
        with s.at(-1.0, -9.4, 0, .1): t.armour_stand(s, (.42, .42, .44))
        with s.at(-3.0, -9.4, 0, .1): t.grindstone(s)
        greenery(s, 11.2, 6, 1.1, 26, .2, greens=LEAF), greenery(s, 11.0, -7, 1.1, 26, .2, greens=LEAF)
    pine(s, 4.4, 9.6, 6.2, .9, 60)
    for x in (-10.4, -7.53, -4.67, -1.8):
        lantern(s, x, -5.0, 3.4, .8, .7)
    drape(s, -6.1, -4.55, 4.0, w=1.4, h=2.2, emblem=st.emblem)
    colours(s, st, -9.6, 9.8, 4.8, 6.0, (2.8, 1.7), garrison=(-3.4, 9.8, 4.8, 5.8))


def market(s, st):
    """The market tower with its drum in the middle, rows of shops around it, a gate on the street."""
    floor(s, -13.8, 13.8, -13.8, 13.8, *st.floor)
    with s.here(0, 2.6):
        terrace(s, st, -5.0, 5.0, -4.6, 4.6, .9, (("S", 0, 3.0), ("N", 0, 3.0)))
        with s.here(0, 0, .9):
            e = open_hall(s, st, -3.6, 3.6, -3.2, 3.2, 4.4, 3, 3, r=.28)
            with s.here(0, .2, 0): drum(s, st, 1.0, .9)
            z = swept(s, st, -3.6, 3.6, -3.2, 3.2, e, .5, 1.2, .6, .06, crown=.7)
        with s.here(0, 0, .9 + z):
            storeys(s, st, 5.8, 5.0, (3.4, 3.0), step=.7, door_=False)
        rail(s, [(-3.2, -2.8), (3.2, -2.8), (3.2, 2.8), (-3.2, 2.8)], .9 + z - .2, .95, st.wood, True)
    for m in (-1, 1):                                # shops to both sides
        x0, x1 = sorted((m * 13.2, m * 9.0))
        e = open_hall(s, st, x0, x1, -9.4, 12.8, 3.8, 2, 7, r=.2, back="W" if m < 0 else "E", arms=.75)
        s.use("fixed", st.roof_tint), s.gable_roof(x0, x1, -9.4, 12.8, e, 1.7, "y", "grey", .9, .7, "plaster", st.wall_tint, st.wood)
        crest(s, (m * 11.1, -10.0, e + 2.0), (m * 11.1, 13.4, e + 2.0), GREY, .75)
        for i, goods in enumerate((("fruit", "apples"), ("grain", "olives"), ("fish", "fish"), ("figs", "grain"), ("fruit", "apples"), ("olives", "figs"))):
            y = -7.6 + i * 3.7
            s.use("fixed", (.56, .38, .25)), s.block(*sorted((m * 9.2, m * 10.4)), y - 1.35, y + 1.35, 0, 1.25, "planks", "TSENW")
            if s.detail < 2:
                for j in (-.7, .7):
                    with s.at(m * 9.8, y + j, 0, 1.25, .75): t.basket(s, content=goods[j > 0])
                with s.at(m * 12.4, y, 90, .1, .9): t.vases(s, 3, 1.2, .3, forms=("jar", "pithos"), tints=(JADE, (.80, .78, .70), t.TERRA), painted=.3) if i % 2 else t.bale(s)
            if i < 5:
                s.use("fixed", st.wall_tint), s.block(*sorted((m * 10.4, m * 13.0)), y + 1.78, y + 1.92, 0, 3.6, "plaster", "SENW")
            s.use("player" if i % 2 == 0 else "fixed", SILK), s.poly([vec(m * 8.0, y - 1.5 * m, 2.6), vec(m * 8.0, y + 1.5 * m, 2.6), vec(m * 9.0, y + 1.5 * m, 3.3), vec(m * 9.0, y - 1.5 * m, 3.3)], "linen"), s.poly([vec(m * 8.0, y + 1.5 * m, 2.58), vec(m * 8.0, y - 1.5 * m, 2.58), vec(m * 9.0, y - 1.5 * m, 3.28), vec(m * 9.0, y + 1.5 * m, 3.28)], "linen")
            if s.detail < 2:
                lantern(s, m * 8.8, y + 1.85, 2.5, .7, .6)
    e = chamber(s, st, -7.6, 7.6, 9.4, 13.2, 3.8, S=[door(st, 0, 1.9, 2.9), pane(st, -2.8), pane(st, 2.8), pane(st, -5.6), pane(st, 5.6)], N=panes(st, 5, 12), E=[pane(st, 0)], W=[pane(st, 0)], arms=.8)
    gabled(s, st, -7.6, 7.6, 9.4, 13.2, e, .6, .9)
    enclosure(s, st, [(-13.4, -12.8), (-3.6, -12.8)], 2.5), enclosure(s, st, [(3.6, -12.8), (13.4, -12.8)], 2.5)
    with s.here(0, -12.8): gatehouse(s, st)
    for x, y, turn, c, goods in ((-5.0, -7.0, 0, "player", ("fruit", "apples", "grain", "olives")), (4.8, -7.4, -6, SILK, ("fish", "fish", "figs", "olives"))):
        with s.at(x, y, turn, .1, .92): t.stall(s, cloth=c, goods=goods, wood=st.wood)
    if s.detail < 2:
        with s.at(-1.2, -9.4, 14, .1): t.cart(s, st.wood, w=1.4, length=2.2, r=.7)
        with s.at(7.0, -3.4, 0, .1): t.sacks(s, 5)
        with s.at(-6.8, -3.2, 0, .1): t.crate(s, content="fruit")
        with s.at(-6.6, -1.6, 0, .1): t.bale(s, tint="player")
        with s.at(6.6, 6.6, 0, .1): t.well(s)
        for x in (-12.6, 12.6):
            with s.at(x, -11.6, 0, .1): t.pot(s, 1.0, blossom=.7)
    plum(s, -6.6, 6.4, 4.8, 1.7)
    colours(s, st, -7.0, 12.4, 4.8, 6.0, (3.0, 1.8), garrison=(7.0, 12.4, 4.8, 6.0))


def gatehouse(s, st, w=3.2, deep=1.3, high=4.6, wing=2.0, leaves=True):
    """Three bays: the middle one higher, with doors."""
    a = w / 2
    for x in (-a - wing, -a, a, a + wing):
        for y in (-deep, deep):
            post(s, st, x, y, .05, high - (0 if abs(x) < a + .1 else 1.0), .22)
    for q in (-1, 1):
        x0, x1 = sorted((q * a, q * (a + wing)))
        s.use("fixed", st.wall_tint), s.block(x0, x1, -.25, .25, -.5, high - 1.2, st.wall, "SENW"), s.use("fixed", st.base_tint), s.block(x0, x1, -.35, .35, -.5, .8, st.base, "TSENW")
        s.use("fixed", st.wood)
        for y in (-deep, deep):
            s.bar(vec(x0, y, high - 1.1), vec(x1, y, high - 1.1), .22, .28, "wood", up=Z)
        swept(s, st, x0, x1 , -deep, deep, high - .9, .6, .7, .4, .05, short=.3, k=.6)
    s.use("fixed", st.wood)
    for y in (-deep, deep):
        s.bar(vec(-a - .2, y, high - .15), vec(a + .2, y, high - .15), .26, .32, "wood", up=Z)
    band(s, -a, a, -deep, deep, high - .95, .55, st.frieze, st.frieze_paint, .04, "SN", thick=False)
    for x in (-a, 0, a):
        bracket(s, x, -deep - .1, high - .4, 0, .8), bracket(s, x, deep + .1, high - .4, 180, .8)
    gabled(s, st, -a - .3, a + .3, -deep - .1, deep + .1, high + .1, .66, .9, .5, .05, k=.8)
    if leaves:
        g.leaves_of_gate(s, -a + .2, a - .2, 0, .1, high - 1.0, "planks", RED, picture=2, thick=.2)
    s.use("fixed", STONE), s.block(-a - .2, a + .2, -deep - .5, deep + .5, -.4, .12, "stone")
    for q in (-1, 1):
        lantern(s, q * a, -deep - .75, high - 1.3, .95, .9)


# War -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def barracks(s, st):
    """A walled court with halls on three sides and a drum tower above the gate."""
    floor(s, -10.8, 10.8, -10.8, 10.8, "earth", (.80, .68, .50))
    e = chamber(s, st, -9.0, 9.0, 4.6, 10.2, 4.4, S=[door(st, 0, 2.4, 3.3)] + [pane(st, x) for x in (-7.4, -5.2, -3.0, 3.0, 5.2, 7.4)], N=panes(st, 6, 14), E=panes(st, 2, 2.6), W=panes(st, 2, 2.6))
    gabled(s, st, -9.0, 9.0, 4.6, 10.2, e, .60, bird=True)
    for m in (-1, 1):
        x0, x1 = sorted((m * 10.4, m * 6.6))
        e = open_hall(s, st, x0, x1, -6.0, 4.0, 3.8, 2, 4, r=.2, back="E" if m > 0 else "W", arms=.8)
        swept(s, st, x0, x1, -6.0, 4.0, e, .56, .9, .5, .08, k=.75)
    for m in (-1, 1):
        enclosure(s, st, [(-10.4, -9.6), (-4.0, -9.6)] if m < 0 else [(4.0, -9.6), (10.4, -9.6)], 3.0), enclosure(s, st, [(-10.4, -6.0), (-10.4, -9.6)] if m < 0 else [(10.4, -9.6), (10.4, -6.0)], 3.0)
    lower = st.but(wall="brick", wall_tint=(.64, .63, .61))
    for m in (-1, 1):                                # drum tower over the passage
        x0, x1 = sorted((m * 1.7, m * 3.9))
        mass(s, lower, x0, x1, -10.4, -7.0, 4.8, roof=None, base=("ashlar_fine", st.base_tint, 1.0), S=[], quoins=())
    s.use("fixed", lower.wall_tint), s.wall((-1.8, -10.0), (1.8, -10.0), 3.9, 4.8, "brick"), s.wall((1.8, -7.3), (-1.8, -7.3), 3.9, 4.8, "brick"), s.poly([vec(1.8, -10.0, 3.9), vec(-1.8, -10.0, 3.9), vec(-1.8, -7.3, 3.9), vec(1.8, -7.3, 3.9)], "planks")
    s.use("fixed", RED), s.block(-4.3, 4.3, -10.9, -6.5, 4.75, 5.05, "planks", "TBNESW")
    rail(s, [(-4.1, -10.7), (4.1, -10.7), (4.1, -6.7), (-4.1, -6.7)], 5.05, 1.0, st.wood, True)
    with s.here(0, -8.7, 5.05):
        with s.here(0, 0, 0): drum(s, st, .75, .5)
        e = open_hall(s, st, -3.0, 3.0, -1.4, 1.4, 3.6, 3, 2, r=.18, arms=.75, beam=True)
        gabled(s, st, -3.0, 3.0, -1.4, 1.4, e, .62, 1.1, .6, .06, k=.85)
    g.leaves_of_gate(s, -1.65, 1.65, -9.2, .1, 3.8, "planks", RED, picture=2, thick=.25)
    with s.at(-8.4, -3.4, 90, .1): t.spear_rack(s, 2.4, 8, 3, (44, 43, 45), st.wood)
    with s.at(-8.4, 1.4, 90, .1): t.spear_rack(s, 2.4, 8, 3, (43, 44, 45), st.wood)
    if s.detail < 2:
        for x, y, turn in ((-3.4, -1.0, 10), (0, -.4, -6), (3.4, -1.2, 4)):
            with s.at(x, y, turn, .1): t.dummy(s)
        with s.at(8.6, 2.4, -90, .1): t.armour_stand(s, (.40, .40, .43))
        with s.at(8.6, .2, -90, .1): t.armour_stand(s, (.44, .30, .24))
        with s.at(8.4, -3.6, -90, .1): t.table(s, 2.0, .8, .9, st.wood)
        with s.at(4.6, 3.4, 0, .1): t.barrel(s, open_="water")
        with s.at(-5.4, 3.4, 0, .1): t.crate(s)
        bixie(s, -5.4, -11.6 + .8, 0, .62), bixie(s, 5.4, -11.6 + .8, 0, .62)
    for x in (-5.6, 5.6):
        drape(s, x, 4.32, 3.2, w=1.3, h=2.4, emblem=st.emblem)
    for x in (-3.0, 3.0):
        drape(s, x, -10.45, 4.5, w=1.4, h=2.8, emblem=st.emblem)
    pine(s, 5.2, -5.2, 5.4, .8, 20)
    colours(s, st, 8.0, 9.4, 5.4, 6.4, (3.0, 1.8), garrison=(-8.0, 9.4, 5.4, 6.2))


def archery(s, st):
    """Where the crossbow is learned: an open hall, butts before a bank of earth."""
    floor(s, -10.8, 10.8, -10.8, 10.8, "turf", (.52, .62, .34))
    terrace(s, st, -10.2, 10.2, 3.8, 10.2, .6, (("S", 0, 3.6),), rails=False)
    with s.here(0, 0, .6):
        e = open_hall(s, st, -9.4, 9.4, 4.6, 9.6, 4.2, 7, 2, r=.22, back="N")
        gabled(s, st, -9.4, 9.4, 4.6, 9.6, e, .60, bird=True)
        for x in (-7.8, -2.6, 2.6, 7.8):
            with s.at(x, 8.8, 0, 0): t.spear_rack(s, 1.9, 6, 0, wood=st.wood)
        if s.detail < 2:
            for i in range(5):
                x = -7.8 + 3.9 * i
                with s.here(x, 6.4, 0): crossbow_stand(s, st)
    for i in range(4):                               # butts
        x = -7.2 + 4.8 * i
        with s.at(x, -8.4, 180, .1): t.butt(s, .8)
    for i in range(7 if s.detail < 2 else 3):
        x = -9.0 + 18.0 * i / (6 if s.detail < 2 else 2)
        s.use("fixed", (.50, .60, .32)), s.ball(vec(x, -10.4, -.3), 1.7 if s.detail < 2 else 3.6, "turf", .12, s.segments(10, 7, 5), .9 if s.detail < 2 else .5)
    enclosure(s, st, [(10.6, -7.6), (10.6, 3.6)], 2.2), enclosure(s, st, [(-10.6, 3.6), (-10.6, -7.6)], 2.2)
    bamboos(s, -9.4, 1.8, 7, 6.0, .9), pine(s, 8.6, 1.4, 6.0, 1.0, -30)
    if s.detail < 2:
        with s.at(5.4, 2.4, 0, .1): t.table(s, 2.0, .8, .9, st.wood)
        with s.at(-5.6, 2.2, 0, .1): t.basket(s, content="grain")
        with s.at(3.0, 2.0, 10, .1): t.crate(s)
        with s.here(-3.2, 1.6, 0, 10): drum(s, st, .6, .5)
    for x in (-6.2, -3.1, 3.1, 6.2):
        lantern(s, x, 4.2, 3.7, .8, .7)
    drape(s, -4.7, 4.42, 4.2, w=1.2, h=2.1, emblem=st.emblem), drape(s, 4.7, 4.42, 4.2, w=1.2, h=2.1, emblem=st.emblem)
    colours(s, st, 9.0, 9.0, 5.6, 6.2, (2.8, 1.7), garrison=(-9.0, 9.0, 5.6, 6.0))


def crossbow_stand(s, st):
    """A crossbow on a trestle."""
    s.use("fixed", st.wood)
    for x in (-.35, .35):
        s.bar(vec(x, 0, 0), vec(x, 0, 1.5), .1, .1)
    s.bar(vec(-.5, 0, 1.5), vec(.5, 0, 1.5), .1, .1)
    s.use("fixed", (.44, .28, .18)), s.bar(vec(0, .8, 1.62), vec(0, -.9, 1.66), .14, .16, "wood", up=Z)
    pts = [vec(x, -.72 + .34 * abs(x) ** 1.5, 1.70) for x in (-1.0, -.55, 0, .55, 1.0)]
    s.use("fixed", (.56, .38, .22))
    for a, b in zip(pts, pts[1:]):
        s.bar(a, b, .09, .10, "wood", up=Z)
    s.use("fixed", (.86, .80, .66)), s.bar(pts[0], vec(0, .1, 1.70), .03, .03), s.bar(pts[-1], vec(0, .1, 1.70), .03, .03)


def stable(s, st):
    """Stalls around a yard, a hall for hay above them, a chariot at the gate."""
    floor(s, -12.2, 12.2, -12.2, 12.2, "earth", (.78, .64, .46))
    e = open_hall(s, st, -11.4, 11.4, 6.0, 11.6, 4.0, 8, 2, r=.24, back="NEW", arms=.9)
    z = swept(s, st, -11.4, 11.4, 6.0, 11.6, e, .5, 1.2, .6, .06, crown=.9)
    e = chamber(s, st, -10.5, 10.5, 6.9, 10.7, 2.8, z, S=panes(st, 7, 18, .7, 1.4, 1.2), N=panes(st, 7, 18, .7, 1.4, 1.2), E=[pane(st, 0, .7)], W=[pane(st, 0, .7)], arms=.8, base=False)
    gabled(s, st, -10.5, 10.5, 6.9, 10.7, e, .62, 1.1, bird=True)
    for m in (-1, 1):
        x0, x1 = sorted((m * 11.6, m * 7.4))
        e = open_hall(s, st, x0, x1, -8.4, 5.4, 3.7, 2, 5, r=.21, back="E" if m > 0 else "W", arms=.8)
        swept(s, st, x0, x1, -8.4, 5.4, e, .56, .9, .5, .08, k=.75)
        for i in range(4):
            y = -6.7 + i * 3.45
            if s.detail < 2:
                if i:
                    s.use("fixed", (.56, .40, .27)), s.block(*sorted((m * 7.8, m * 11.3)), y - 1.80, y - 1.66, 0, 1.7, "planks", "TSENW")
                with s.at(m * 10.6, y, 90, .1): t.trough(s, 1.3, .55, .55, (.50, .36, .25), "grain", "wood")
    for i in range(7):
        x = -9.8 + 19.6 * i / 6
        if s.detail < 2:
            with s.at(x, 10.7, 0, .1): t.trough(s, 1.3, .55, .55, (.50, .36, .25), "grain", "wood")
            if i < 6:
                s.use("fixed", (.56, .40, .27)), s.block(x + 1.56, x + 1.70, 6.4, 11.3, 0, 1.7, "planks", "TSENW")
    enclosure(s, st, [(-11.8, -11.0), (-4.0, -11.0)], 2.6), enclosure(s, st, [(4.0, -11.0), (11.8, -11.0)], 2.6), enclosure(s, st, [(-11.8, -8.4), (-11.8, -11.0)], 2.6), enclosure(s, st, [(11.8, -11.0), (11.8, -8.4)], 2.6)
    with s.here(0, -11.0): gatehouse(s, st, 3.8, 1.2, 4.8, 1.9)
    with s.here(-2.8, -2.4, .1, 160): chariot(s, st)
    with s.at(3.4, 2.0, 0, .1): t.haystack(s, 1.2, 2.2)
    with s.at(2.6, -4.6, 90, .1): t.trough(s, 2.4, .8, .65, STONE)
    if s.detail < 2:
        with s.at(5.4, 3.6, 0, .1): t.straw_bundles(s, 5)
        with s.at(-5.4, 4.2, 0, .1): t.sacks(s, 4)
        with s.at(-3.6, 4.4, 0, .1): t.barrel(s, open_="water")
        with s.at(5.6, -9.0, 0, .1): t.crate(s)
        for x in (-8.2, 0, 8.2):
            lantern(s, x, 5.4, 3.0, .85, .7)
    drape(s, -4.9, 5.8, 3.4, w=1.3, h=2.4, emblem=st.emblem), drape(s, 4.9, 5.8, 3.4, w=1.3, h=2.4, emblem=st.emblem)
    plum(s, -5.4, -8.2, 4.4, 1.5)
    colours(s, st, 9.8, 10.2, z + 3.4, 5.6, (3.0, 1.8), garrison=(-9.8, 10.2, z + 3.4, 5.4))


def chariot(s, st):
    """A light carriage with a silk umbrella."""
    s.use("fixed", (.36, .20, .15)), s.block(-.9, .9, -.8, .9, 1.35, 1.5, "planks", "TBNESW")
    for x in (-1, 1):
        with s.here(x * 1.25, .1, 1.35, 90): s.use("fixed", RED), wheel(s, 1.35, 14)
    s.use("fixed", DARK), s.pole(vec(-1.5, .1, 1.35), vec(1.5, .1, 1.35), .09, .09, "wood", 6)
    rail(s, [(-.85, .85), (-.85, -.75), (.85, -.75), (.85, .85)], 1.5, .9, RED, step=.9)
    s.use("fixed", (.36, .20, .15)), s.sweep([vec(0, -.6, 1.4), vec(0, -2.0, 1.2), vec(0, -4.0, 1.9)], [.09, .09, .06], "wood", 6), s.bar(vec(-1.1, -3.9, 1.95), vec(1.1, -3.9, 1.95), .1, .1)
    s.pole(vec(0, .1, 1.5), vec(0, .1, 4.6), .06, .05, "wood", 6)
    n_ = s.segments(16, 10, 6)
    s.use("player"), s.lathe(vec(0, .1, 4.2), [(1.75, 0), (1.55, .22), (.9, .45), (.02, .58)], "linen", n_), s.lathe(vec(0, .1, 4.2), [(.02, .50), (.9, .38), (1.75, -.02)], "linen", n_)
    s.use("fixed", GOLD), s.lathe(vec(0, .1, 4.75), [(.10, 0), (.14, .1), (.01, .3)], "bronze", 6)


def wheel(s, r=1.3, spokes=14):
    """A big thin wheel with many spokes; its axle lies along y."""
    n_ = s.segments(20, 12, 8)
    ring = [vec(math.cos(2 * math.pi * i / n_) * r, 0, math.sin(2 * math.pi * i / n_) * r) for i in range(n_)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        s.bar(a, b, .13, .13, "wood", up=a + b)
    for i in range(spokes if s.detail == 0 else 6 if s.detail == 1 else 4):
        a = 2 * math.pi * i / (spokes if s.detail == 0 else 6 if s.detail == 1 else 4)
        s.bar(vec(0, 0, 0), vec(math.cos(a) * r, 0, math.sin(a) * r), .055, .055, "wood", up=Y)
    s.pole(vec(0, -.2, 0), vec(0, .2, 0), .19, .19, "wood", 8)


def arsenal(s, st):
    """The imperial works: a high hall for engines, workshops, a siege tower and a repeating catapult being built."""
    floor(s, -14.8, 14.8, -14.8, 14.8, "paving", (.68, .64, .58))
    e = open_hall(s, st, -13.6, 5.4, 3.2, 13.6, 6.4, 6, 4, r=.32, back="N", arms=1.1)
    gabled(s, st, -13.6, 5.4, 3.2, 13.6, e, .54, 1.4, .8, bird=True)
    e = chamber(s, st, 7.0, 14.0, .6, 13.6, 4.4, S=[door(st, 0, 2.2, 3.3), pane(st, -2.4), pane(st, 2.4)], N=panes(st, 2, 3.6), E=panes(st, 4, 9), W=[door(st, 3.4, 2.0, 3.2), pane(st, -.6), pane(st, -3.6)])
    z = swept(s, st, 7.0, 14.0, .6, 13.6, e, .5, 1.1, .6, .06, crown=1.0)
    e = chamber(s, st, 8.0, 13.0, 1.6, 12.6, 3.0, z, S=panes(st, 2, 2.4, .8), N=panes(st, 2, 2.4, .8), E=panes(st, 4, 8, .8), W=panes(st, 4, 8, .8), base=False, arms=.8)
    gabled(s, st, 8.0, 13.0, 1.6, 12.6, e, .56, 1.0)
    enclosure(s, st, [(-14.2, 3.0), (-14.2, -13.8)], 2.8), enclosure(s, st, [(-14.2, -13.8), (-4.4, -13.8)], 2.8), enclosure(s, st, [(4.4, -13.8), (14.2, -13.8)], 2.8), enclosure(s, st, [(14.2, -13.8), (14.2, .4)], 2.8)
    with s.here(0, -13.8): gatehouse(s, st, 4.6, 1.2, 5.2, 1.7)
    with s.here(-8.6, 7.6, .1): mangonel(s, st)
    with s.here(.2, 8.2, .1, 0): mangonel(s, st, False)
    with s.here(-8.6, -5.4, .1): tower_frame(s, st, 9.6)
    with s.at(8.4, -7.2, 180, .1, 1.1): t.crane(s, 7.0, 3.6, st.wood)
    with s.at(2.6, -5.0, 20, .1): t.timber(s, 14, 3.4)
    with s.at(-1.8, -8.6, 90, .1): t.logs(s, 8, 3.6, .28, peeled=True)
    if s.detail < 2:
        with s.at(11.8, -3.6, 0, .1): t.wheel(s, .9)
        with s.at(12.4, -9.8, 0, .1): t.blocks(s, 7, .7, STONE)
        with s.at(4.8, -.8, 0, .1): t.table(s, 2.4, 1.0, .95, st.wood)
        with s.at(-3.4, -1.0, 0, .1): t.barrel(s)
        with s.at(-12.6, -11.4, 0, .1): t.boulders(s, 8, .36, 1.2, STONE)
        with s.at(10.2, -11.6, 0, .1): t.crate(s)
        with s.here(3.4, 11.6, .1): crossbow_stand(s, st)
        greenery(s, -13.6, 1.6, 1.0, 24, .2, greens=LEAF)
    pine(s, 12.2, -5.8, 6.4, 1.0, 10)
    for x in (-9.8, -4.1, 1.6):
        drape(s, x, 2.98, 5.8, w=1.5, h=2.8, emblem=st.emblem)
    colours(s, st, 12.6, 12.6, z + 3.8, 6.2, (3.2, 1.9), garrison=(-12.4, 12.8, 7.4, 6.2))


def mangonel(s, st, complete=True):
    """A traction catapult: a long arm on a frame, ropes for the crew."""
    w = (.56, .40, .26)
    s.use("fixed", w)
    for x in (-1.3, 1.3):
        s.bar(vec(x, -2.4, .3), vec(x, 2.4, .3), .3, .3), s.bar(vec(x, -1.8, .3), vec(x * .7, 0, 4.0), .24, .24), s.bar(vec(x, 1.8, .3), vec(x * .7, 0, 4.0), .24, .24)
    for y in (-2.2, 2.2):
        s.bar(vec(-1.5, y, .3), vec(1.5, y, .3), .28, .28)
    s.use("fixed", DARK), s.pole(vec(-1.2, 0, 4.0), vec(1.2, 0, 4.0), .15, .15, "wood", 7)
    if complete:
        s.use("fixed", BAMBOO)
        for x in (-.12, .12):
            s.pole(vec(x, -2.6, 2.3), vec(x * .4, 4.6, 6.6), .12, .07, "bamboo", s.segments(7, 5, 3))
        s.use("fixed", (.80, .70, .50))
        for i in range(7 if s.detail == 0 else 3):
            s.pole(vec(-.5 + i * .16, -2.6, 2.3), vec(-.9 + i * .3, -3.0, .5), .035, .035, "rope", 4)
        s.sweep([vec(0, 4.6, 6.6), vec(0, 5.0, 5.2), vec(0, 4.7, 4.3)], [.03, .04, .1], "rope", 4)
    for x in (-1.3, 1.3):
        for y in (-1.7, 1.7):
            with s.here(x * 1.25, y, .6, 90): s.use("fixed", w), wheel(s, .6, 8)


def tower_frame(s, st, high=9.0):
    """A siege tower that is just being covered."""
    w = (.60, .43, .28)
    g.framework(s, -1.9, 1.9, -1.9, 1.9, .6, high, w, .17, .02, True, 3)
    for z in (3.4, 6.2, high - .1):
        s.use("fixed", shade_of(w, 1.08)), s.block(-1.95, 1.95, -1.95, 1.95, z - .12, z, "planks", "TBNESW")
    s.use("fixed", (.52, .36, .26)), s.quad(vec(-2.0, -2.05, .8), vec(2.0, -2.05, .8), vec(1.9, -2.0, 6.1), vec(-1.9, -2.0, 6.1), "leather", 1, 2)
    for x in (-1.7, 1.7):
        for y in (-1.5, 1.5):
            with s.here(x * 1.2, y, .7, 90): s.use("fixed", (.50, .35, .23)), wheel(s, .7, 8)
    rail(s, [(-1.8, -1.8), (1.8, -1.8), (1.8, 1.8), (-1.8, 1.8)], high - .05, 1.1, w, True)
    if s.detail < 2:
        with s.here(2.6, 1.0, 0, 90, 1.4): t.ladder(s, 4.4, .8)


# Towers ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def tower(s, st, great=False):
    """A watch tower: a tall foot of brick, two storeys of timber above it."""
    w, high = (3.5, 8.6) if not great else (3.9, 9.6)
    lower = st.but(wall="brick", wall_tint=(.64, .63, .61))
    floor(s, -4.8, 4.8, -4.8, 4.8, *st.floor)
    slit = lambda c, z: dict(c=c, z=z, w=.6, h=1.5, look=("windows", 12), frame="none", deep=.6, sill=False)
    mass(s, lower, -w, w, -w, w, high, roof=None, base=("ashlar_fine", st.base_tint, 2.0), batter=.55, S=[door(st, 0, 2.0, 3.4), slit(-1.6, 6.0), slit(1.6, 6.0)], N=[slit(0, 5.6)], E=[slit(-1.2, 4.6), slit(1.2, 6.4)], W=[slit(-1.2, 6.4), slit(1.2, 4.6)])
    ledge(s, -w + .5, w - .5, -w + .5, w - .5, high - .5, .4, .3, STONE)
    a = w + .35
    s.use("fixed", RED), s.block(-a, a, -a, a, high - .1, high + .2, "planks", "TBNESW")
    for x in (-w + .7, 0, w - .7):
        for sx, sy, turn in ((x, -w + .45, 0), (x, w - .45, 180), (w - .45, x, 90), (-w + .45, x, -90)):
            bracket(s, sx, sy, high - .75, turn, 1.0)
    rail(s, [(-a + .15, -a + .15), (a - .15, -a + .15), (a - .15, a - .15), (-a + .15, a - .15)], high + .2, 1.1, st.wood, True)
    with s.here(0, 0, high + .2):
        z = storeys(s, st, 2 * w - 1.7, 2 * w - 1.7, (3.6, 3.0) if not great else (3.6, 3.2, 2.8), step=.62, out=1.15, top="swept", door_=False, wins=2)
    if great:
        for x in (-1, 1):
            lantern(s, x * (a + .1), -a - .1, high + 1.9, .9, .6)
    drape(s, -2.0, -w + .12, high - 1.0, w=1.3, h=3.4, emblem=st.emblem), drape(s, 2.0, -w + .12, high - 1.0, w=1.3, h=3.4, emblem=st.emblem)
    if s.detail < 2:
        with s.at(-3.9, -4.0, 0, .1): t.barrel(s, open_="water")
        with s.at(3.9, -3.9, 0, .1): t.crate(s)
        greenery(s, 4.3, 2.0, 1.1, 26, .2, greens=LEAF), greenery(s, -4.3, 2.6, 1.1, 26, .2, greens=LEAF)
        shields_on(s, st, [(-1.3, -a - .02, high + .8, 0), (1.3, -a - .02, high + .8, 0)], .7)
    colours(s, st, 0, 0, high + .2 + z, 5.4, (3.0, 1.8), garrison=(a - .3, a - .3, high + .2, 6.4))


def sentry(s, st):
    """Four posts of timber, a cabin with a tiled roof, a ladder."""
    st = st.but(wood=(.46, .29, .19), frame_wood=(.46, .29, .19), wall="planks", wall_tint=(.62, .44, .29))
    floor(s, -4.2, 4.2, -3.8, 3.8, "earth", (.78, .64, .46))
    z = 7.4
    g.framework(s, -2.6, 2.6, -2.4, 2.4, 0, z, st.wood, .24, .06, True, 2)
    s.use("fixed", (.62, .44, .29)), s.block(-2.8, 2.8, -2.7, 2.7, z - .1, z + .16, "planks", "TBNESW")
    with s.here(0, 0, z + .16):
        for a, b in (((-2.6, -2.5), (2.6, -2.5)), ((2.6, -2.5), (2.6, 2.5)), ((2.6, 2.5), (-2.6, 2.5)), ((-2.6, 2.5), (-2.6, -2.5))):
            s.use("fixed", (.64, .46, .30)), s.bar(vec(*a, .65), vec(*b, .65), .12, 1.3, "planks", up=Z)
        e = open_hall(s, st, -2.4, 2.4, -2.3, 2.3, 3.6, 3, 3, r=.15, arms=.7, beam=True)
        swept(s, st, -2.4, 2.4, -2.3, 2.3, e, .62, 1.1, .6, .05, k=.8)
        shields_on(s, st, [(-1.3, -2.62, .7, 0), (1.3, -2.62, .7, 0)], .75)
        with s.at(0, .6, 0, 0, .6): t.brazier(s, lit=False)
    with s.here(2.9, .4, 0, 90, 1.5): t.ladder(s, z / 1.5, .55)
    drape(s, 0, -2.76, z - .1, w=1.5, h=3.0, emblem=st.emblem)
    if s.detail < 2:
        with s.at(-1.0, .8, 0, .1): t.crate(s)
        with s.at(.8, .6, 0, .1): t.barrel(s)
        with s.at(-3.4, -2.8, 0, .1): t.firewood(s, 1.0, 3)
        greenery(s, -3.6, 2.6, .9, 22, .2, greens=LEAF)
    colours(s, st, 1.6, 1.6, z + 5.0, 5.4, (2.6, 1.6), garrison=(-2.4, 2.4, z, 7.0))


def outpost(s, st):
    """A platform with a guard, the beacon beside him."""
    st = st.but(wood=(.46, .29, .19))
    s.use("fixed", (.62, .60, .56))
    z = 8.0
    g.framework(s, -1.8, 1.8, -1.8, 1.8, 0, z - .2, st.wood, .2, .08, True, 2)
    s.use("fixed", (.62, .44, .29)), s.block(-1.75, 1.75, -1.75, 1.75, z - .24, z, "planks", "TBNESW")
    rail(s, [(-1.6, -1.6), (1.6, -1.6), (1.6, 1.6), (-1.6, 1.6)], z, 1.15, st.wood, True)
    for x in (-1.55, 1.55):
        for y in (-1.55, 1.55):
            s.use("fixed", st.wood), s.pole(vec(x, y, z), vec(x, y, z + 4.5), .11, .10, "wood", s.segments(7, 5, 3))
    s.use("fixed", (.58, .46, .32)), s.poly([vec(1.6, -1.6, z + 4.46), vec(-1.6, -1.6, z + 4.46), vec(-1.6, 1.6, z + 4.46), vec(1.6, 1.6, z + 4.46)], "planks")
    swept(s, st, -1.6, 1.6, -1.6, 1.6, z + 4.5, .6, .8, .45, .0, k=.7)
    with s.here(2.0, 0, 0, 90, 1.5): t.ladder(s, z / 1.5, .4)
    drape(s, 0, -1.72, z - .3, w=1.3, h=2.6, emblem=st.emblem)
    if s.detail < 2:
        with s.at(-2.4, -2.0, 0, 0): t.firewood(s, 1.0, 3)
        greenery(s, 2.6, 2.0, .8, 20, .2, greens=LEAF)
    lantern(s, 1.9, -1.9, z + 3.3, .7, .6)
    colours(s, st, -1.2, 1.2, z + 4.9, 4.6, (2.4, 1.5))


# Harbour ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def dock(s, st):
    """A quay with a two-storeyed warehouse, a crane and a boat house on posts in the water."""
    z = 1.6
    s.use("fixed", (.62, .62, .60)), s.block(-12.6, 12.6, -1.0, 15.6, -5.0, z, "ashlar", cap_strip="paving", bevel=.08, split=4)
    s.use("fixed", STONE), s.block(-12.9, 12.9, -1.4, -.4, -5.0, z + .14, "stone", bevel=.06, split=4)
    big.pier(s, -11.6, -7.8, -15.4, -1.2, z, (.56, .38, .26)), big.pier(s, 2.4, 6.0, -14.6, -1.2, z, (.56, .38, .26)), big.pier(s, 6.0, 12.4, -14.4, -11.0, z, (.56, .38, .26))
    with s.here(-4.6, 9.2, z):
        e = chamber(s, st, -7.2, 7.2, -3.6, 5.2, 4.4, S=[gate(st, 0, 3.0, 3.5, .02, frame="wood", wood=st.wood), pane(st, -4.0), pane(st, 4.0), pane(st, -6.0), pane(st, 6.0)], N=panes(st, 5, 11), E=panes(st, 3, 5.6), W=panes(st, 3, 5.6))
        q = swept(s, st, -7.2, 7.2, -3.6, 5.2, e, .5, 1.2, .6, .06, crown=1.1)
        e = chamber(s, st, -6.1, 6.1, -2.5, 4.1, 3.2, q, S=panes(st, 5, 9.6, .8), N=panes(st, 5, 9.6, .8), E=panes(st, 2, 3, .8), W=panes(st, 2, 3, .8), base=False, arms=.85)
        gabled(s, st, -6.1, 6.1, -2.5, 4.1, e, .58, 1.2, bird=True)
        for x in (-2.2, 2.2):
            lantern(s, x, -4.4, 3.2, .95, .8)
        drape(s, -5.0, -3.86, 3.2, w=1.2, h=2.2, emblem=st.emblem), drape(s, 5.0, -3.86, 3.2, w=1.2, h=2.2, emblem=st.emblem)
        colours(s, st, -5.4, 3.4, e + .8, 5.6, (3.2, 1.9), garrison=(5.4, 3.4, e + .8, 5.4))
    e = open_hall(s, st, 4.6, 12.0, 1.6, 14.6, 4.6, 3, 5, z, r=.26)         # boats under a roof
    swept(s, st, 4.6, 12.0, 1.6, 14.6, e, .56, 1.1, .6, .10, k=.9)
    with s.here(8.3, 8.2, z + .1, 0, 1.5): t.boat(s, 6.8, 1.9, (.60, .40, .26), "player", oars=False, swim=False)
    s.use("fixed", (.56, .38, .26))
    with s.here(9.2, -12.7, z): storeys(s, st, 4.2, 2.6, (3.2,), top="swept", door_=False, k=.8)
    with s.here(-3.2, -8.0, .15, 6, 1.5): t.boat(s, 6.0, 1.7, (.54, .34, .22))
    with s.here(-.4, -11.6, .15, -10, 1.3): t.boat(s, 4.4, 1.4, (.40, .28, .20), SILK)
    with s.at(-9.8, 1.4, 180, z, .95): t.crane(s, 6.0, 3.0, st.wood)
    if s.detail < 2:
        with s.at(.8, 1.8, 0, z): t.vases(s, 5, 1.8, .7, forms=("jar", "pithos"), tints=(JADE, t.TERRA, (.5, .5, .48)), painted=0)
        with s.at(-3.0, 1.6, 0, z): t.sacks(s, 5)
        with s.at(-6.4, 2.0, 6, z): t.bale(s, tint=SILK)
        with s.at(-5.2, 1.2, 20, z): t.bale(s, tint="player")
        with s.at(3.2, 1.0, 90, z): t.fish_rack(s, 2.0, 1.5)
        with s.at(-10.6, -6.2, 0, z): t.basket(s, content="fish")
        with s.at(-10.4, -9.4, 0, z): t.net(s, 1.8, 1.2)
        with s.at(3.2, -6.0, 0, z): t.crate(s, content="fish")
        with s.at(5.2, -9.4, 0, z): t.barrel(s)
        for x in (-6.4, -2.0, 1.6, 8.0):
            with s.at(x, -.9, 0, z): t.bollard(s)
        with s.at(10.8, .2, 0, z): t.anchor_(s)
    s.flag(vec(-11.2, -15.0, z), 7.6, (1.7, 3.4), 0, hang=True, emblem=st.emblem, r=.12), s.flag(vec(2.8, -14.2, z), 7.6, (1.7, 3.4), 0, hang=True, emblem=st.emblem, r=.12)


# State -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def great_hall(s, st, w, d, z, high=5.4, second=3.0, step=1.5, porch=2.4, n_=6, bird=True):
    """A palace hall: posts all around, two roofs above each other. Middle at 0, front at -d/2."""
    a, b = w / 2, d / 2
    for i in range(n_):
        x = -a + 2 * a * i / (n_ - 1)
        post(s, st, x, -b, z, z + high - .2, .30), post(s, st, x, b, z, z + high - .2, .26)
        bracket(s, x, -b - .2, z + high - .66, 0, 1.0), bracket(s, x, b + .2, z + high - .66, 180, 1.0)
    side = max(2, round(2 * b / 3.6))
    for i in range(1, side):
        y = -b + 2 * b * i / side
        for x, turn in ((-a, -90), (a, 90)):
            post(s, st, x, y, z, z + high - .2, .26), bracket(s, x + (.2 if turn > 0 else -.2), y, z + high - .66, turn, 1.0)
    s.use("fixed", st.wood)
    for p, q in g.rim(-a, a, -b, b).values():
        s.bar(vec(*p, z + high - .15), vec(*q, z + high - .15), .36, .40, "wood", up=Z), s.bar(vec(*p, z + high - 1.2), vec(*q, z + high - 1.2), .2, .22, "wood", up=Z)
    band(s, -a, a, -b, b, z + high - 1.08, .62, st.frieze, st.frieze_paint, .05, thick=False)
    s.use("fixed", shade_of(st.wood, .75)), s.poly([vec(a, -b, z + high - .05), vec(-a, -b, z + high - .05), vec(-a, b, z + high - .05), vec(a, b, z + high - .05)], "coffers")
    m = n_ - 1
    spots = [-a + 2 * a * (i + .5) / m for i in range(m)]
    front = [door(st, x, 2.0, 3.6, .02, steps=0) for x in spots if abs(x) < a * .55] + [pane(st, x, 1.0, 1.7, 2.2) for x in spots if abs(x) >= a * .55 and abs(x) < a - 1.6]
    chamber(s, st, -a + 1.2, a - 1.2, -b + porch, b - 1.2, high - .1, z, S=front, N=panes(st, m - 1, 2 * a - 5, 1.2, 1.5, 1.8), E=panes(st, 2, b, 1.2), W=panes(st, 2, b, 1.2), arms=0, painted=False, base=False)
    q = swept(s, st, -a, a, -b, b, z + high, .5, 1.5, .85, .08, crown=step)
    e = chamber(s, st, -a + step, a - step, -b + step, b - step, second, q, S=panes(st, m, 2 * a - 2 * step - 2.6, .7, 1.5, 1.2), N=panes(st, m, 2 * a - 2 * step - 2.6, .7, 1.5, 1.2), E=panes(st, 2, b, .7, 1.5, 1.2), W=panes(st, 2, b, .7, 1.5, 1.2), base=False, arms=1.0)
    top = gabled(s, st, -a + step, a - step, -b + step, b - step, e, .60, 1.6, .9, bird=bird)
    for i, x in enumerate(spots):
        if i % 2 == 0:
            drape(s, x, -b - .25, z + high - 1.2, w=1.4, h=2.6, emblem=st.emblem if i % 4 == 0 else st.more["second"]) if len(spots) > 4 else None
        else:
            lantern(s, x, -b - .4, z + high - 1.9, 1.05, .8)
    return e, top


def centre(s, st, court_=False):
    """The seat of the governor: a hall on a terrace of stone, wings with roofs, twin pillars before the gate, winged lions."""
    st = PALACE if court_ else st
    floor(s, -21.0, 21.0, -17.0, 17.0, *st.floor)
    terrace(s, st, -13.6, 13.6, .6, 15.6, 1.5, (("S", 0, 5.0), ("S", -9.4, 2.4), ("S", 9.4, 2.4)), tint=(.80, .79, .75))
    with s.here(0, 8.6):
        e, top = great_hall(s, st, 22.0, 11.6, 1.5, 5.6, 3.2 if not court_ else 3.8, 1.7, 2.6, 8)
    for m in (-1, 1):                                # wings
        x0, x1 = sorted((m * 20.2, m * 15.4))
        e2 = chamber(s, st, x0, x1, -6.4, 14.6, 4.2, S=[pane(st, 0)], N=[pane(st, 0)], **{"W" if m > 0 else "E": [door(st, 0, 2.0, 3.2), door(st, 6.6, 1.8, 3.0), door(st, -6.6, 1.8, 3.0), pane(st, 3.3), pane(st, -3.3), pane(st, 9.0), pane(st, -9.0)], "E" if m > 0 else "W": panes(st, 6, 17)})
        gabled(s, st, x0, x1, -6.4, 14.6, e2, .58, 1.1, bird=court_)
        with s.here(m * 17.8, -10.6): storeys(s, st, 5.6, 5.6, (4.4, 3.4, 3.0) if court_ else (4.4, 3.4), step=.75, top="swept")
        que(s, st, m * 6.4, -14.8, 0, 1.5, 10.4 if not court_ else 11.6, child=m, tint=(.80, .79, .74))
        bixie(s, m * 3.6, -9.6, 0, .95, GOLD if court_ else STONE, "bronze" if court_ else "stone", 1.4)
        enclosure(s, st, [(m * 14.6, -14.8), (m * 9.9, -14.8)] if m < 0 else [(m * 9.9, -14.8), (m * 14.6, -14.8)], 3.0), enclosure(s, st, [(m * 4.6, -14.8), (m * 3.6, -14.8)] if m < 0 else [(m * 3.6, -14.8), (m * 4.6, -14.8)], 3.0)
        plum(s, m * 11.4, -6.4, 5.4, 2.0) if not court_ else pine(s, m * 11.4, -6.4, 7.0, 1.2 * m, 30)
    with s.here(0, -14.8): gatehouse(s, st, 4.4, 1.4, 5.6, 1.4)
    with s.here(0, -3.8, .1): cauldron(s, 1.1)
    if s.detail < 2:
        pond(s, -9.6, -2.6, 4.6, 2.8, .1), pond(s, 9.6, -2.6, 4.6, 2.8, .1)
        rocks(s, -12.8, -2.0, .9, .1), rocks(s, 12.8, -2.0, .9, .1)
        for x in (-12.6, 12.6):
            with s.at(x, -11.8, 0, .1): t.pot(s, 1.2, blossom=.7)
        with s.here(-7.0, 1.9, 1.5): drum(s, st, .6, .5)
        with s.here(7.0, 1.9, 1.5): bells(s, st, 3.2)
        with s.at(4.8, -6.4, 90, .1): t.bench(s, 1.8, STONE, True)
        with s.at(-4.8, -6.4, 90, .1): t.bench(s, 1.8, STONE, True)
        greenery(s, -14.6, -12.4, 1.2, 28, .3, greens=LEAF), greenery(s, 14.6, -12.4, 1.2, 28, .3, greens=LEAF), greenery(s, -14.4, 16.2, 1.2, 28, .1, greens=LEAF), greenery(s, 14.4, 16.2, 1.2, 28, .1, greens=LEAF)
    colours(s, st, 0, 8.6, top, 6.4, (4.0, 2.4), garrison=(12.6, 14.6, 1.5, 12.5))
    for m in (-1, 1):
        s.flag(vec(m * 2.8, -16.6, 0), 8.6, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12)


def ministry(s, st):
    """The office of the ministers: gate, court with trees, archive with a gallery, side halls where scribes work."""
    st = st.but(wall_tint=(.93, .88, .76), frieze="leiwen", frieze_paint=(.26, .40, .50))
    floor(s, -15.8, 15.8, -17.6, 17.6, *st.floor)
    terrace(s, st, -11.6, 11.6, 5.0, 17.0, 1.2, (("S", 0, 4.6),))
    with s.here(0, 11.2, 1.2):
        storeys(s, st, 18.4, 9.0, (4.6, 3.6, 3.0), 0.02, step=1.25, out=1.4, lift=.8, wins=6)
    for m in (-1, 1):
        x0, x1 = sorted((m * 15.2, m * 10.2))
        e = open_hall(s, st, x0, x1, -11.4, 3.2, 4.2, 2, 5, r=.24, back="E" if m > 0 else "W")
        gabled(s, st, x0, x1, -11.4, 3.2, e, .58, 1.1)
        for i in range(4):
            y = -9.4 + i * 3.7
            if s.detail < 2:
                with s.at(m * 12.4, y, 90, .1, .8): t.table(s, 1.8, .8, .55, (.44, .20, .14))
                s.use("fixed", (.86, .76, .50))
                for j in range(3):
                    s.pole(vec(m * 12.2, y - .7 + j * .5, .95), vec(m * 12.7, y - .6 + j * .5, .95), .12, .12, "bamboo", 6, caps=(True, True))
                s.use("fixed", (.52, .34, .22)), s.block(*sorted((m * 14.2, m * 14.9)), y - 1.5, y + 1.5, 0, 2.8, "planks", "TSENW")
                s.use("fixed", (.86, .76, .50)), s.quad(*(vec(m * 14.18, y + p * m * -1, q) for p, q in ((-1.4, .3), (1.4, .3), (1.4, 2.7), (-1.4, 2.7))), "bamboo", 2, 2)
        enclosure(s, st, [(-15.4, -16.6), (-4.4, -16.6)] if m < 0 else [(4.4, -16.6), (15.4, -16.6)], 3.0), enclosure(s, st, [(-15.4, 16.6), (-15.4, -16.6)] if m < 0 else [(15.4, -16.6), (15.4, 16.6)], 3.0)
        bixie(s, m * 4.6, 2.2, 0, .85, GOLD, "bronze", 1.3)
        pine(s, m * 6.4, -9.4, 6.6, 1.1 * m, 20 * m) if m < 0 else plum(s, 6.4, -9.4, 5.2, 1.9)
    with s.here(0, -16.0): gatehouse(s, st, 4.2, 1.4, 5.4, 2.2)
    with s.here(0, -2.4, .1): cauldron(s, 1.0)
    pond(s, 5.6, -3.8, 4.4, 2.6, .1), rocks(s, 7.8, -5.6, .8, .1)
    if s.detail < 2:
        with s.at(-5.8, -3.0, 0, .1): t.bench(s, 1.8, STONE, True)
        bamboos(s, -13.8, 14.6, 8, 6.8, .9), bamboos(s, 13.8, 14.6, 8, 6.8, .9)
        for x in (-8.2, 8.2):
            with s.at(x, -13.6, 0, .1): t.pot(s, 1.1, blossom=.7)
    colours(s, st, -12.6, 5.4, 1.2, 11.0, (3.4, 2.0), garrison=(12.6, 5.4, 1.2, 11.0))


def academy(s, st):
    """The imperial academy: an open hall where the masters teach, stones with the classics, bells, a pond."""
    floor(s, -11.8, 11.8, -11.8, 11.8, *st.floor)
    terrace(s, st, -9.6, 9.6, 1.6, 11.4, 1.0, (("S", 0, 4.0),))
    with s.here(0, 6.6, 1.0):
        e = open_hall(s, st, -8.2, 8.2, -3.8, 3.8, 4.8, 6, 3, r=.27, back="N", arms=1.0)
        q = swept(s, st, -8.2, 8.2, -3.8, 3.8, e, .5, 1.4, .8, .06, crown=1.2)
        e = chamber(s, st, -7.0, 7.0, -2.6, 2.6, 2.4, q, S=panes(st, 6, 11.4, .55, 1.4, 1.1), N=panes(st, 6, 11.4, .55, 1.4, 1.1), E=[pane(st, 0, .55)], W=[pane(st, 0, .55)], base=False, arms=.9)
        top = gabled(s, st, -7.0, 7.0, -2.6, 2.6, e, .64, 1.4, .8, bird=True)
        with s.here(0, 2.2, 0): s.use("fixed", (.44, .20, .14)), s.block(-1.6, 1.6, -.7, .9, 0, .5, "planks"), s.use("player"), s.block(-1.1, 1.1, -.5, .6, .5, .62, "carpet")
        if s.detail < 2:
            for i in range(8 if s.detail == 0 else 3):
                x, y = -5.6 + (i % 4) * 3.7, -2.4 + (i // 4) * 1.7
                with s.here(x, y, 0): s.use("fixed", (.80, .70, .44)), s.block(-.6, .6, -.5, .5, 0, .10, "wicker"), s.use("fixed", (.46, .22, .15)), s.block(-.5, .5, -1.05, -.65, .30, .42, "planks"), s.block(-.45, -.35, -1.0, -.7, 0, .3, "wood"), s.block(.35, .45, -1.0, -.7, 0, .3, "wood"), s.use("fixed", (.88, .78, .52)), s.pole(vec(-.25, -.85, .48), vec(.25, -.85, .48), .07, .07, "bamboo", 5)
    for m in (-1, 1):                                # the classics cut in stone
        for i in range(3):
            with s.here(m * 10.2, -1.4 - i * 2.8, 0, -90 * m):
                s.use("fixed", shade_of(STONE, .9)), s.block(-1.0, 1.0, -.45, .45, -.5, .5, "stone", bevel=.05), s.use("fixed", (.52, .54, .54)), s.block(-.8, .8, -.2, .2, .5, 3.3, "stone", bevel=.05)
                s.use("fixed", (.66, .68, .66)), s.quad(vec(-.66, -.22, .75), vec(.66, -.22, .75), vec(.66, -.22, 2.9), vec(-.66, -.22, 2.9), "leiwen", 1, 3)
                swept(s, st, -.9, .9, -.3, .3, 3.3, .7, .3, .15, 0, short=.2, k=.4) if s.detail < 2 else None
    enclosure(s, st, [(-11.4, 1.0), (-11.4, -11.0)], 2.6), enclosure(s, st, [(11.4, -11.0), (11.4, 1.0)], 2.6), enclosure(s, st, [(-11.4, -11.0), (-4.2, -11.0)], 2.6), enclosure(s, st, [(4.2, -11.0), (11.4, -11.0)], 2.6)
    with s.here(0, -11.0): gatehouse(s, st, 3.6, 1.1, 4.8, 2.2)
    pond(s, -4.6, -4.4, 5.0, 3.2, .1), rocks(s, -7.4, -5.4, .9, .1), pine(s, -7.6, -8.0, 6.2, 1.0, 10), plum(s, 7.2, -7.6, 4.8, 1.7)
    with s.here(5.0, -1.0, .1, 0): bells(s, st, 4.2)
    if s.detail < 2:
        with s.at(3.6, -5.2, 20, .1): t.bench(s, 1.6, STONE, True)
        with s.at(-1.8, .4, 0, .1): t.pot(s, .9, blossom=.7)
        with s.at(1.8, .4, 0, .1): t.pot(s, .9, blossom=.7)
        for x in (-6.5, -3.3, 3.3, 6.5):
            lantern(s, x, 2.3, 4.0, .9, .8)
    drape(s, -4.9, 2.6, 4.6, w=1.3, h=2.6, emblem=st.emblem), drape(s, 4.9, 2.6, 4.6, w=1.3, h=2.6, emblem=st.emblem)
    colours(s, st, -8.8, 10.6, 1.0, 13.0, (3.2, 1.9), garrison=(8.8, 10.6, 1.0, 12.0))


def temple(s, st):
    """The temple of the ancestors: a red hall on two terraces, a great cauldron, stone lamps on the way to it."""
    st = PALACE
    floor(s, -12.2, 12.2, -13.8, 13.8, *st.floor)
    terrace(s, st, -11.2, 11.2, -2.4, 13.4, .9, (("S", 0, 5.0),), tint=(.80, .79, .75))
    with s.here(0, 0, .9): terrace(s, st, -9.6, 9.6, -.6, 12.8, .9, (("S", 0, 4.0),), rails=False, tint=(.86, .85, .81))
    with s.here(0, 6.4):
        e, top = great_hall(s, st, 16.6, 11.2, 1.8, 5.4, 3.0, 1.6, 2.6, 6)
    for m in (-1, 1):
        que(s, st, m * 7.6, -12.2, 0, 1.15, 8.4, child=m)
        for y in (-9.4, -5.6):                       # lamps of stone
            with s.here(m * 3.6, y, .1):
                s.use("fixed", STONE), s.lathe(vec(0, 0, 0), [(.6, -.4), (.6, .3), (.26, .45), (.22, 1.6), (.5, 1.85), (.5, 1.95)], "stone", 6), s.lathe(vec(0, 0, 1.95), [(.36, 0), (.36, .7)], "stone", 6), s.lathe(vec(0, 0, 2.65), [(.72, 0), (.4, .3), (.1, .5), (.14, .7), (.01, .95)], "stone", 6)
                if s.detail < 2:
                    for a in range(6):
                        with s.here(0, 0, 0, 60 * a + 30): s.use("fixed", (1.0, .8, .5)), s.poly([vec(-.13, -.33, 2.05), vec(.13, -.33, 2.05), vec(.13, -.33, 2.5), vec(-.13, -.33, 2.5)], "embers")
        bixie(s, m * 4.6, -3.6, 0, .8)
        pine(s, m * 9.4, -7.2, 7.4, 1.2 * m, 35 * m)
        enclosure(s, st, [(-11.8, -12.2), (-10.6, -12.2)] if m < 0 else [(10.6, -12.2), (11.8, -12.2)], 2.6), enclosure(s, st, [(-11.8, -2.6), (-11.8, -12.2)] if m < 0 else [(11.8, -12.2), (11.8, -2.6)], 2.6)
        enclosure(s, st, [(-6.2, -12.2), (-3.6, -12.2)] if m < 0 else [(3.6, -12.2), (6.2, -12.2)], 2.6)
    with s.here(0, -12.2): gatehouse(s, st, 3.6, 1.1, 5.0, 1.8)
    with s.here(0, -6.6, .1): cauldron(s, 1.35)
    if s.detail < 2:
        with s.here(-6.6, .3, 1.8): bells(s, st, 3.0)
        with s.here(6.6, .3, 1.8): drum(s, st, .6, .5)
        with s.at(-6.4, -9.8, 0, .1): t.pot(s, 1.1, blossom=.8)
        with s.at(6.4, -9.8, 0, .1): t.pot(s, 1.1, blossom=.8)
    colours(s, st, -10.4, 12.4, .9, 13.0, (3.4, 2.0), garrison=(10.4, 12.4, .9, 12.4))


def shrine(s, st):
    """The gate of Laozi: three roofs over five bays of red posts, clouds painted on the beams."""
    st = st.but(frieze_paint=(.20, .42, .50))
    s.use("fixed", (.80, .79, .75)), s.block(-11.8, 11.8, -3.4, 3.4, -.8, .5, "ashlar_fine", cap_strip="paving", bevel=.05, split=4)
    s.use("fixed", STONE), s.steps(-3.4, 3.4, -4.2, -3.4, 0, .5, "S", "stone", n=2), s.steps(-3.4, 3.4, 3.4, 4.2, 0, .5, "N", "stone", n=2)
    z = .5
    for x, high in ((-10.4, 7.4), (-6.4, 7.4), (-3.2, 9.6), (3.2, 9.6), (6.4, 7.4), (10.4, 7.4)):
        for y in (-2.0, 2.0):
            post(s, st, x, y, z, z + high, .36 if abs(x) < 4 else .30)
        if s.detail < 2:
            s.use("fixed", st.wood), s.bar(vec(x, -2.0, z + high - 1.4), vec(x, 2.0, z + high - 1.4), .24, .34, "wood", up=Z)
    for a, b, high in ((-10.4, -6.4, 7.4), (6.4, 10.4, 7.4), (-6.4, -3.2, 7.4), (3.2, 6.4, 7.4), (-3.2, 3.2, 9.6)):
        s.use("fixed", st.wood)
        for y in (-2.0, 2.0):
            s.bar(vec(a, y, z + high - .2), vec(b, y, z + high - .2), .34, .42, "wood", up=Z), s.bar(vec(a, y, z + high - 1.75), vec(b, y, z + high - 1.75), .24, .30, "wood", up=Z)
        band(s, a, b, -2.0, 2.0, z + high - 1.6, 1.2, st.frieze, st.frieze_paint, .06, "SN", thick=False)
        for x in ((a + b) / 2, a, b):
            bracket(s, x, -2.15, z + high - .5, 0, 1.0), bracket(s, x, 2.15, z + high - .5, 180, 1.0)
    for m in (-1, 1):
        x0, x1 = sorted((m * 3.0, m * 10.6))
        swept(s, st, x0, x1, -2.2, 2.2, z + 7.5, .62, 1.2, .75, .10, k=.9)
        with s.here(m * 8.4, 0, z): s.use("fixed", (.72, .27, .19)), s.block(-2.0, 2.0, -.3, .3, 0, 5.4, "plaster", "SENW"), s.use("fixed", (.96, .94, .88)), s.picture(vec(-1.3, -.33, .9), vec(1.3, -.33, .9), vec(1.3, -.33, 4.6), vec(-1.3, -.33, 4.6), "murals", 4), s.picture(vec(1.3, .33, .9), vec(-1.3, .33, .9), vec(-1.3, .33, 4.6), vec(1.3, .33, 4.6), "murals", 4)
        bixie(s, m * 4.8, -4.2 + .6, 0, .7)
        lantern(s, m * 4.8, -2.4, z + 4.6, 1.1, 1.0), drape(s, m * 8.4, -2.25, z + 5.6, w=1.4, h=3.0, emblem=st.emblem)
        greenery(s, m * 11.4, 2.6, 1.1, 26, .3, greens=LEAF)
    z2 = swept(s, st, -3.5, 3.5, -2.3, 2.3, z + 9.7, .55, 1.4, .85, .06, crown=.8)
    e = chamber(s, st, -2.7, 2.7, -1.5, 1.5, 1.8, z2, S=[pane(st, -1.3, .35, 1.4, .9), pane(st, 1.3, .35, 1.4, .9)], N=[pane(st, -1.3, .35, 1.4, .9), pane(st, 1.3, .35, 1.4, .9)], base=False, arms=.8)
    gabled(s, st, -2.7, 2.7, -1.5, 1.5, e, .70, 1.2, .8, k=1.0, bird=True)
    s.use("fixed", (.20, .30, .36)), s.block(-1.3, 1.3, -2.55, -2.35, z + 7.9, z + 9.2, "planks"), s.use("fixed", GOLD), s.quad(vec(-1.1, -2.57, z + 8.05), vec(1.1, -2.57, z + 8.05), vec(1.1, -2.57, z + 9.05), vec(-1.1, -2.57, z + 9.05), "leiwen", 1, 1)
    colours(s, st, -10.4, 2.6, z, 12.6, (3.0, 1.8), garrison=(10.4, 2.6, z, 12.6))


def pagoda(s, st):
    """Five storeys, each with its own roof, a mast with rings on top."""
    st = st.but(wall_tint=(.80, .42, .30))
    terrace(s, st, -4.8, 4.8, -4.8, 4.8, .8, (("S", 0, 2.4),))
    with s.here(0, 0, .8): z = storeys(s, st, 7.0, 7.0, (4.0, 3.2, 3.0, 2.8, 2.6), .02, step=.55, out=1.1, top="swept", galleries=False)
    s.use("fixed", GOLD), s.lathe(vec(0, 0, .8 + z + 1.0), [(.3, -.4)] + [(r, .5 * i + .1 * j) for i in range(5) for j, r in ((0, .12), (1, .5 - .06 * i), (3, .5 - .06 * i), (4, .12))] + [(.02, 3.4)], "bronze", s.segments(12, 8, 5))
    greenery(s, -4.6, -4.8, 1.0, 24, .3, greens=LEAF), greenery(s, 4.8, 3.8, 1.0, 24, .3, greens=LEAF)


def fortress(s, st, old=False):
    """Walls of grey brick with towers under tiled roofs, a keep of four storeys in the middle."""
    a, b = (15.6, 15.6) if not old else (18.4, 18.8)
    floor(s, -a, a, -b, b, *st.floor)

    def roofs(w, high):
        with s.here(0, 0, high):
            rail(s, [(-w + .1, -w + .1), (w - .1, -w + .1), (w - .1, w - .1), (-w + .1, w - .1)], 0, 1.1, st.wood, True)
            e = open_hall(s, st, -w + .7, w - .7, -w + .7, w - .7, 3.0, 3, 3, r=.17, arms=.75)
            swept(s, st, -w + .7, w - .7, -w + .7, w - .7, e, .60, 1.1, .6, .06, k=.8)
    g.fort_ring(s, st, a - .4, b - .4, 8.4, 2.9, 11.8, 2.4, 5.8, 9.4, merlon="square", roofs=roofs, base=2.0)
    with s.here(0, -b - 1.0 + .9 + 1.2, 9.0):         # the house on the gate
        s.use("fixed", RED), s.block(-5.0, 5.0, -1.6, 2.2, .9, 1.15, "planks", "TBNESW")
        with s.here(0, .3, 1.15):
            e = chamber(s, st, -4.2, 4.2, -1.5, 1.5, 3.0, S=panes(st, 4, 6.4, .8, 1.3, 1.3), N=panes(st, 4, 6.4, .8, 1.3, 1.3), E=[pane(st, 0, .8)], W=[pane(st, 0, .8)], base=False, arms=.85)
            gabled(s, st, -4.2, 4.2, -1.5, 1.5, e, .64, 1.2, .7, k=.9)
    y = 3.2
    lower = st.but(wall="brick", wall_tint=(.64, .63, .61))
    with s.here(0, y):
        mass(s, lower, -6.6, 6.6, -5.4, 5.4, 5.4, roof="flat", base=("ashlar_fine", st.base_tint, 1.6), batter=.3, parapet=.1, merlon=False, S=[door(st, 0, 2.4, 3.8), pane(lower, -4.0, 2.4, 1.2), pane(lower, 4.0, 2.4, 1.2)], E=panes(lower, 3, 7, 2.6, 1.0), W=panes(lower, 3, 7, 2.6, 1.0), N=panes(lower, 3, 8, 2.6, 1.0))
        rail(s, [(-6.1, -4.9), (6.1, -4.9), (6.1, 4.9), (-6.1, 4.9)], 5.5, 1.1, st.wood, True)
        with s.here(0, 0, 5.5): top = storeys(s, st, 10.4, 8.0, (4.0, 3.6, 3.2), .02, step=1.0, out=1.4, lift=.8, door_=False)
        drape(s, -2.6, -5.3, 5.2, w=1.5, h=3.4, emblem=st.emblem), drape(s, 2.6, -5.3, 5.2, w=1.5, h=3.4, emblem=st.emblem)
        colours(s, st, 0, 0, 5.5 + top, 5.8, (4.0, 2.4), garrison=(5.6, 4.4, 5.5, 14.0))
    q = a - 4.6
    for m in (-1, 1):
        x0, x1 = sorted((m * (q + 1.2), m * (q - 2.0)))
        e = open_hall(s, st, x0, x1, -b + 7.4, b - 6.0, 3.4, 2, 5 if not old else 6, r=.18, arms=.7)
        swept(s, st, x0, x1, -b + 7.4, b - 6.0, e, .52, .7, .4, .06, k=.65)
        if s.detail < 2:
            for i in range(3):
                with s.at(m * (q - .2), -b + 9.4 + i * 4.6, 90, .1): t.spear_rack(s, 2.0, 7, 2, (44, 43, 45), st.wood) if i % 2 == 0 else t.armour_stand(s, (.40, .40, .43))
    with s.here(-4.0, -b + 7.0, .1, 20): drum(s, st, .75, .6)
    if s.detail < 2:
        with s.at(4.4, -b + 6.6, 0, .1): t.barrel(s, open_="water")
        with s.at(5.8, -b + 6.8, 0, .1): t.crate(s)
        with s.at(0, b - 4.4, 0, .1): t.firewood(s, 2.4, 5)
        with s.at(4.2, b - 4.4, 0, .1): t.well(s)
        for x in (-3.4, 3.4):
            lantern(s, x, -b - 2.0, 5.2, 1.1, 1.0)
    bixie(s, -5.6, -b - .6 - .8, 0, .7), bixie(s, 5.6, -b - .6 - .8, 0, .7)


def wonder(s, st):
    """Mingtang and Biyong: the hall of light, square like the earth, its crown round like the sky, inside a ring of water."""
    st = PALACE.but(wall_tint=(.93, .89, .80))
    k = s.segments(64, 36, 20)
    r0, r1 = 15.4, 19.0
    # ground, ring of water, its walls
    s.use("fixed", (.52, .60, .36)), s.lathe(vec(0, 0, 0), [(r1 + 1.9, -1.0), (r1 + 1.7, .22), (r1 + .5, .24)], "turf", k)
    s.use("fixed", STONE), s.lathe(vec(0, 0, 0), [(r1 + .7, .1), (r1 + .7, .65), (r1, .65), (r1, -.6)], "ashlar_fine", k), s.lathe(vec(0, 0, 0), [(r0, -.6), (r0, .65), (r0 - .7, .65), (r0 - .7, .2)], "ashlar_fine", k)
    s.use("fixed", (.16, .38, .38)), s.lathe(vec(0, 0, 0), [(r1 + .05, .22), ((r0 + r1) / 2, .23), (r0 - .05, .22)], "water", k)
    s.use("fixed", st.floor[1]), s.lathe(vec(0, 0, 0), [(r0 - .6, .20), (r0 * .5, .21), (.01, .22)], "paving", k)
    if s.detail < 2:
        for i in range(9 if s.detail == 0 else 4):    # lotus on the water
            a = i * .7 + .35
            with s.here(math.cos(a) * 17.2, math.sin(a) * 17.2, .26): s.use("fixed", (.34, .52, .26)), [s.lathe(vec(s.chance(-1, 1), s.chance(-1, 1), 0), [(.42, 0), (.02, .02)], "leaf", 7) for _ in range(3)], s.use("fixed", (.95, .70, .76)), s.lathe(vec(.2, .3, .05), [(.05, 0), (.24, .12), (.10, .3)], "linen", 6)
    for turn in (0, 90, 180, 270):                   # bridges and gates
        with s.here(0, 0, 0, turn):
            pts = [(-r1 - 1.6, .24), (-r1 - .3, .85), (-(r0 + r1) / 2, 1.25), (-r0 + .3, .85), (-r0 + 1.8, .22)]
            s.use("fixed", (.80, .79, .75))
            for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
                s.quad(vec(-2.0, y0, z0), vec(2.0, y0, z0), vec(2.0, y1, z1), vec(-2.0, y1, z1), "paving", 1, 1)
                for q in (-1, 1):
                    e = [vec(q * 2.0, y0, z0 - .5), vec(q * 2.0, y1, z1 - .5), vec(q * 2.0, y1, z1), vec(q * 2.0, y0, z0)]
                    s.poly(e if q > 0 else e[::-1], "ashlar_fine")
                    if s.detail < 2:
                        s.bar(vec(q * 1.85, y0, z0 + .85), vec(q * 1.85, y1, z1 + .85), .2, .16, "stone", up=Z), s.bar(vec(q * 1.85, y0, z0), vec(q * 1.85, y0, z0 + 1.1), .26, .26, "stone"), s.bar(vec(q * 1.85, y0, z0 + .38), vec(q * 1.85, y1, z1 + .38), .1, .6, "stone", up=Z)
            with s.here(0, -r0 + 2.4, .2): gatehouse(s, st, 3.2, .9, 4.2, 1.5, leaves=False)
            for q in (-1, 1):
                a, b = (q * 9.6, -9.9), (q * 3.3, -12.9)
                enclosure(s, st, [a, b] if q < 0 else [b, a], 2.2)
            for q in (-1, 1):
                pine(s, q * 6.4, -r1 - 1.0 + (.4 if turn in (90, 270) else 0), 5.4, .8 * q, 30 * q) if turn in (90, 270) else None
    # the hall
    with s.here(0, 0, .2):
        terrace(s, st, -9.6, 9.6, -9.6, 9.6, 1.4, tuple((q, 0, 3.6) for q in "SENW"), tint=(.84, .83, .79))
        z = 1.4
        for turn in (0, 90, 180, 270):               # four arms with three rooms each
            with s.here(0, 0, 0, turn):
                e = chamber(s, st, -4.4, 4.4, -8.4, -3.0, 4.4, z, S=[door(st, 0, 2.2, 3.4, .02, steps=0), pane(st, -2.8, 1.0, 1.4, 1.8), pane(st, 2.8, 1.0, 1.4, 1.8)], E=[pane(st, 0, 1.0, 1.4, 1.8)], W=[pane(st, 0, 1.0, 1.4, 1.8)], skip="N", base=False)
                for x in (-4.0, -1.4, 1.4, 4.0):
                    post(s, st, x, -9.0, z, z + 4.2, .22)
                swept(s, st, -4.6, 4.6, -8.8, -2.2, e, .5, 1.1, .7, .08, k=.9)
                drape(s, -2.8, -9.2, z + 4.0, w=1.2, h=2.4, emblem=st.emblem), drape(s, 2.8, -9.2, z + 4.0, w=1.2, h=2.4, emblem=st.emblem)
                lantern(s, 0, -9.6, z + 3.0, 1.0, .9)
        e = chamber(s, st, -5.6, 5.6, -5.6, 5.6, 7.6, z, S=(), arms=1.0, base=False)
        for x in (-1, 1):                            # corner towers
            for y in (-1, 1):
                with s.here(x * 6.4, y * 6.4, z): storeys(s, st, 3.6, 3.6, (4.8, 3.2), .02, step=.45, out=.9, top="swept", door_=False, wins=1, k=.85, lamps=False)
        q = swept(s, st, -5.6, 5.6, -5.6, 5.6, e, .48, 1.6, .95, .08, crown=1.2)
        rail(s, [(-5.0, -5.0), (5.0, -5.0), (5.0, 5.0), (-5.0, 5.0)], q - .3, 1.0, st.wood, True)
        e = chamber(s, st, -4.4, 4.4, -4.4, 4.4, 4.0, q, S=panes(st, 4, 6.4, .8, 1.3, 1.9), E=panes(st, 4, 6.4, .8, 1.3, 1.9), N=panes(st, 4, 6.4, .8, 1.3, 1.9), W=panes(st, 4, 6.4, .8, 1.3, 1.9), base=False, arms=1.1)
        q = swept(s, st, -4.4, 4.4, -4.4, 4.4, e, .48, 1.6, .95, .06, crown=1.3)
        n_ = s.segments(28, 16, 9)                   # the round crown
        s.use("fixed", st.wood), s.lathe(vec(0, 0, q), [(3.5, -.5), (3.5, .25), (3.2, .25)], "wood", n_)
        s.use("fixed", (.93, .89, .80)), s.lathe(vec(0, 0, q), [(2.9, .2), (2.9, 3.0)], "plaster", n_)
        s.use("fixed", JADE), s.lathe(vec(0, 0, q), [(2.96, 2.2), (2.96, 2.8)], "clouds", n_)
        for i in range(12 if s.detail < 2 else 6):
            a = 2 * math.pi * i / (12 if s.detail < 2 else 6)
            post(s, st, math.sin(a) * 3.0, -math.cos(a) * 3.0, q + .2, q + 3.0, .15, False)
            if s.detail < 2:
                bracket(s, math.sin(a) * 3.05, -math.cos(a) * 3.05, q + 2.5, math.degrees(a), .8)
                with s.here(0, 0, q, math.degrees(a) + 15): s.picture(vec(-.55, -2.94, .5), vec(.55, -2.94, .5), vec(.55, -2.94, 2.0), vec(-.55, -2.94, 2.0), *st.window)
        s.use("fixed", (.24, .38, .52)), s.cone_roof(vec(0, 0, 0), 3.0, q + 3.0, 3.4, "shingles", 1.5, n_, .22, .82, .0, st.wood)
        t_ = q + 6.4
        s.use("fixed", GOLD), s.lathe(vec(0, 0, t_), [(.6, -.4), (.7, 0), (.3, .3), (.55, .7), (.62, 1.05), (.45, 1.4), (.15, 1.6), (.22, 1.8), (.02, 2.8)], "bronze", s.segments(14, 9, 6))
        colours(s, st, 0, 0, t_ + 2.0, 5.0, (4.0, 2.4), garrison=(9.0, 9.0, 1.4, 11.0))
    if s.detail < 2:
        for x in (-1, 1):
            bixie(s, x * 3.4, -r1 - 1.6 + .3, 0, .7, STONE, "stone", 1.1)
            for y in (-1, 1):
                plum(s, x * 9.8, y * 9.6 - .2, 4.4, 1.4, z=.2) if y < 0 else bamboos(s, x * 9.8, y * 9.8, 6, 5.0, .7, .2)
        with s.here(3.2, -10.6, .2): cauldron(s, .8)
        with s.here(-3.2, -10.6, .2): drum(s, st, .6, .5)


# Walls ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def wall_piece(s, st, long, flags):
    """Rammed earth faced with grey brick; small roofs of tiles on the parapet."""
    h.wall_piece(s, st, long, 10.0, 3.2, flags, plinth=1.6)
    if s.detail < 2:
        for i in range(max(1, round(long / 6))):     # stone gutters
            x = -long / 2 + long * (i + .5) / max(1, round(long / 6))
            s.use("fixed", STONE), s.bar(vec(x, 3.0, 9.6), vec(x, 4.0, 9.35), .34, .26, "stone", up=Z)
        for i in range(max(1, round(long / 12))):
            x = -long / 2 + long * (i + .5) / max(1, round(long / 12)) + 2.6
            lantern(s, x, -3.7, 8.8, .9, .6), s.use("fixed", st.wood), s.bar(vec(x, -3.0, 9.72), vec(x, -4.0, 9.72), .12, .12, "wood", up=Z)


def wall_tower(s, st):
    w = 4.4
    slit = lambda c, z: dict(c=c, z=z, w=.55, h=1.5, look=("windows", 12), frame="none", deep=.6, sill=False)
    mass(s, st, -w, w, -w, w, 13.0, roof=None, base=("ashlar_fine", st.base_tint, 2.0), batter=.4, S=[slit(0, 5.0), slit(-1.8, 9.4), slit(1.8, 9.4)], N=[door(st, 0, 1.9, 3.4), slit(0, 8.5)], E=[door(st, 0, 1.7, 3.2, 10.0, steps=0)], W=[door(st, 0, 1.7, 3.2, 10.0, steps=0)])
    ledge(s, -w + .4, w - .4, -w + .4, w - .4, 12.4, .5, .35, STONE)
    a = w + .3
    s.use("fixed", RED), s.block(-a, a, -a, a, 12.9, 13.2, "planks", "TBNESW")
    rail(s, [(-a + .15, -a + .15), (a - .15, -a + .15), (a - .15, a - .15), (-a + .15, a - .15)], 13.2, 1.1, st.wood, True)
    for x in (-2.6, 0, 2.6):
        for sx, sy, turn in ((x, -w + .35, 0), (x, w - .35, 180), (w - .35, x, 90), (-w + .35, x, -90)):
            bracket(s, sx, sy, 12.25, turn, 1.0)
    with s.here(0, 0, 13.2): z = storeys(s, st, 6.8, 6.8, (3.4, 2.8), .02, step=.7, out=1.2, door_=False, wins=2)
    drape(s, 0, -w + .15, 11.8, w=1.9, h=4.0, emblem=st.emblem)
    if s.detail < 2:
        greenery(s, 3.4, -w - .5, 1.0, 24, .2, greens=LEAF), greenery(s, -w - .4, -w, .9, 24, .2, greens=LEAF)
    colours(s, st, 0, 0, 13.2 + z, 5.0, (3.0, 1.8))


def wall_gate(s, st):
    """The gate of a city with its house of two storeys; the guards stand in the open lower one."""
    h.wall_gate(s, st, 37.0, 12.0, 3.6, 3.6, 7.6, 10.0)
    z = 12.0
    with s.here(0, -.2, z):
        for x in (-7.6, -4.56, -1.52, 1.52, 4.56, 7.6):
            for y in (-3.4, 3.4):
                post(s, st, x, y, 0, 4.6, .22, False)
        for x in (-7.6, 7.6):
            post(s, st, x, 0, 0, 4.6, .22, False)
        e = 4.6
        s.use("fixed", st.wood)
        for p, q in g.rim(-7.6, 7.6, -3.4, 3.4).values():
            s.bar(vec(*p, e - .1), vec(*q, e - .1), .32, .36, "wood", up=Z)
        band(s, -7.6, 7.6, -3.4, 3.4, e - .75, .5, st.frieze, st.frieze_paint, .05, thick=False)
        s.use("fixed", shade_of(st.wood, .75)), s.poly([vec(7.6, -3.4, e), vec(-7.6, -3.4, e), vec(-7.6, 3.4, e), vec(7.6, 3.4, e)], "coffers")
        for x in (-7.6, -4.56, -1.52, 1.52, 4.56, 7.6):
            bracket(s, x, -3.55, e - .5, 0, 1.0), bracket(s, x, 3.55, e - .5, 180, 1.0)
        q = swept(s, st, -7.6, 7.6, -3.4, 3.4, e, .5, 1.5, .85, .06, crown=1.0)
        e = chamber(s, st, -6.6, 6.6, -2.4, 2.4, 3.2, q, S=panes(st, 5, 10.4, .8, 1.5, 1.5), N=panes(st, 5, 10.4, .8, 1.5, 1.5), E=[pane(st, 0, .8, 1.4, 1.5)], W=[pane(st, 0, .8, 1.4, 1.5)], base=False)
        top = gabled(s, st, -6.6, 6.6, -2.4, 2.4, e, .66, 1.5, .9, bird=True)
        for x in (-6.1, -3.0, 3.0, 6.1):
            lantern(s, x, -4.2, 2.9, 1.0, 1.0)
    for x in (-6.4, 6.4):
        drape(s, x, -4.45, 10.6, w=1.9, h=4.6, emblem=st.emblem)
    bixie(s, -5.4, -6.4, 0, .9), bixie(s, 5.4, -6.4, 0, .9)
    colours(s, st, -7.0, 0, z + top - 1.4, 6.0, (3.2, 1.9), garrison=(7.0, 0, z + top - 1.4, 6.0))


# Bamboo palisades -------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def canes(s, a, b, high=5.0, r=.17, z=0.0, wild=.14):
    """A row of thick canes, tied to cross pieces."""
    a, b = vec(*a, 0), vec(*b, 0)
    long = float(((b - a) ** 2).sum()) ** .5
    d = (b - a) / long
    o = vec(d[1], -d[0], 0)
    m = max(2, round(long / (r * 2.06 * (1, 1.5, 3.4)[s.detail])))
    for i in range(m):
        p = a + d * long * (i + .5) / m + o * s.chance(-.05, .05)
        tall = high * s.chance(1 - wild, 1 + wild)
        q = r * (1, 1.45, 3.2)[s.detail] * s.chance(.88, 1.08)
        s.use("fixed", shade_of(blend(BAMBOO, (.60, .62, .30), s.chance(0, 1)), s.chance(.86, 1.10)))
        s.pole(p - Z * .8, p + Z * (z + tall), q, q * .92, "bamboo", s.segments(7, 5, 4))
        if s.detail == 0:                            # cut at a slant
            s.use("fixed", (.90, .84, .60)), s.pole(p + Z * (z + tall - .02), p + Z * (z + tall + .22) + d * .06, q * .9, .01, "bamboo", 5)
    for v in (.30, .72):
        for k in (-1, 1) if s.detail < 2 else (1,):
            s.use("fixed", shade_of(BAMBOO, .86)), s.pole(a + o * k * (r + .10) + Z * high * v, b + o * k * (r + .10) + Z * high * v, .11, .11, "bamboo", s.segments(6, 4, 3))
        if s.detail == 0:
            for i in range(max(2, round(long / 1.6))):
                p = a + d * long * (i + .5) / max(2, round(long / 1.6)) + Z * high * v
                s.use("fixed", (.72, .58, .36)), s.bar(p - o * (r + .24), p + o * (r + .24), .16, .30, "rope", up=Z)


def bamboo_piece(s, long, props_=True):
    canes(s, (-long / 2, 0), (long / 2, 0))
    m = max(1, round(long / 5))
    for i in range(m):
        x = -long / 2 + long * (i + .5) / m
        s.use("fixed", shade_of(BAMBOO, .80)), s.pole(vec(x, 2.0, -.4), vec(x, .2, 3.6), .14, .12, "bamboo", s.segments(6, 4, 3))
    if s.detail < 2 and props_:
        greenery(s, -long * .3, -.7, .8, 20, .1, greens=LEAF), greenery(s, long * .32, .8, .7, 18, .1, greens=LEAF)


def bamboo_tower(s, st):
    for a, b in (((-2.2, -2.2), (2.2, -2.2)), ((2.2, -2.2), (2.2, 2.2)), ((2.2, 2.2), (-2.2, 2.2)), ((-2.2, 2.2), (-2.2, -2.2))):
        canes(s, a, b, 6.4, .18)
    s.use("fixed", (.70, .62, .36)), s.block(-2.5, 2.5, -2.5, 2.5, 5.6, 5.8, "bamboo", "TBNESW")
    for x in (-2.0, 2.0):
        for y in (-2.0, 2.0):
            s.use("fixed", shade_of(BAMBOO, .9)), s.pole(vec(x, y, 5.6), vec(x, y, 9.4), .13, .12, "bamboo", s.segments(7, 5, 3))
    s.use("fixed", (.76, .64, .40)), s.hip_roof(-2.1, 2.1, -2.1, 2.1, 9.4, 1.7, "thatch", .8, thick=.3, wood=BAMBOO)
    drape(s, 0, -2.5, 5.4, w=1.4, h=2.8, emblem=44)
    lantern(s, 2.4, -2.5, 8.0, .8, .8)
    colours(s, st, 0, 0, 11.0, 4.0, (2.4, 1.5))


def bamboo_gate(s, st):
    for q in (-1, 1):
        canes(s, *(((-7.5, 0), (-3.0, 0)) if q < 0 else ((3.0, 0), (7.5, 0))), 5.0, .17)
        for x in (2.7, 3.3):
            s.use("fixed", shade_of(BAMBOO, .84)), s.pole(vec(q * x, 0, -.8), vec(q * x, 0, 6.8), .24, .22, "bamboo", s.segments(8, 6, 4))
        lantern(s, q * 2.2, -.6, 4.6, .8, .9)
    s.use("fixed", (.50, .36, .24))
    for z in (5.7, 6.4):
        s.bar(vec(-3.8, 0, z), vec(3.8, 0, z), .26, .26, "wood", up=Z)
    s.use("fixed", (.76, .64, .40)), s.gable_roof(-3.8, 3.8, -.9, .9, 6.7, .9, "x", "thatch", .5, .4, "bamboo", BAMBOO, BAMBOO, thick=.25)
    g.leaves_of_gate(s, -2.45, 2.45, 0, .1, 5.0, "bamboo", (.72, .70, .40), (.60, .46, .28))


def bamboo_curve(s, st):
    """A bow of the fence."""
    pts = [(math.sin(a) * 6.0, 6.0 - math.cos(a) * 6.0) for a in (-.42, -.21, 0, .21, .42)]
    for a, b in zip(pts, pts[1:]):
        canes(s, a, b)
    greenery(s, 1.2, -.7, .8, 20, .1, greens=LEAF)


# Registration ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------

for key, make, variant in (("a", house_court, 0), ("b", house_lou, 0), ("c", house_farm, 0), ("d", house_gallery, 0), ("e", house_court, 1), ("f", house_lou, 1), ("g", house_farm, 1), ("h", house_gallery, 1)):
    work(f"han/house_{key}", HAN, variant)(make)
look("structures/han/house", ["han/house_a"], ["han/house_b"], ["han/house_c"], ["han/house_d"], ["han/house_e"], ["han/house_f"], ["han/house_g"], ["han/house_h"])
for name, make, *args in (("storehouse", storehouse), ("farmstead", farmstead), ("corral", corral), ("forge", forge), ("market", market), ("barracks", barracks), ("range", archery), ("stable", stable), ("arsenal", arsenal), ("academy", academy), ("temple", temple), ("shrine", shrine), ("dock", dock), ("outpost", outpost), ("wonder", wonder), ("pagoda", pagoda), ("fortress", fortress), ("wall_tower", wall_tower), ("wall_gate", wall_gate)):
    work("han/" + name, HAN, *args)(make)
    look("structures/han/" + name, "han/" + name)
for name, make, actor, args in (("tower", tower, "tower_large", (False,)), ("tower_great", tower, "tower_great", (True,)), ("sentry", sentry, "tower_small", ()), ("centre", centre, "civil_centre", (False,)), ("court", centre, "imperial_court", (True,)), ("ministry", ministry, "imperial_ministry", ()), ("fortress_old", fortress, "fortress_old", (True,)), ("wall_long", wall_piece, "wall_long", (37.0, 3)), ("wall_medium", wall_piece, "wall_medium", (25.0, 2)), ("wall_short", wall_piece, "wall_short", (13.0, 1))):
    work("han/" + name, HAN, *args)(make)
    look("structures/han/" + actor, "han/" + name)
for name, long in (("long", 15.0), ("medium", 10.0), ("short", 5.0)):
    work("han/bamboo_" + name, long)(bamboo_piece)
    look("structures/special/palisade_bamboo_" + name, "han/bamboo_" + name)
for name, make, actor in (("tower", bamboo_tower, "tower"), ("gate", bamboo_gate, "gate"), ("curve", bamboo_curve, "curved_short")):
    work("han/bamboo_" + name, HAN)(make)
    look("structures/special/palisade_bamboo_" + actor, "han/bamboo_" + name)
