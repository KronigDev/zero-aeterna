"""The Germans. Long low halls whose roofs nearly touch the ground, ridges held by crossed poles, walls of staves and logs, banks of turf, carved beasts on the gables."""
import math

import grammar as g
import greek_big as big
import things as t
from celts import (GOLD, GREENS, DARK_GREENS, STONE, beams, birch, boar, carnyx, feast, furnace, horns, menhir, oak_tree, pane, panes, ram, spiral, sun, totem, wagon, war_chariot, wheel)
from grammar import Style, band, colours, door, drape, floor, gate, greenery, mass
from hellenes import shields_on
from kit import X, Y, Z, blend, shade_of, vec
from works import look, work

DARK, TIMBER, PALE = (.36, .27, .19), (.48, .36, .25), (.64, .49, .33)
REED, MOSS, WATTLE, LOAM, EARTH, FUR = (.66, .57, .41), (.40, .48, .28), (.66, .51, .34), (.80, .70, .54), (.60, .49, .36), (.52, .40, .28)
MADDER, CHALK, YELLOW = (.62, .22, .14), (.90, .86, .76), (.86, .62, .24)
IRON = (.44, .44, .46)
TRIBE = Style(wall="daub", wall_tint=LOAM, base="rubble", base_tint=(.58, .57, .53), base_high=.45, stone=(.66, .65, .61), roof="thatch", roof_tint=REED, pitch=1.18, over=1.2, wood=TIMBER, door=("doors", 5), door_paint=(.52, .37, .25), window=("windows", 14), frame="wood", frame_wood=TIMBER, shutters=0, shutter_paint=MADDER,
              order="wood", column=TIMBER, frieze="zigzag", frieze_paint=MADDER, accent=YELLOW, merlon="square", fort="logs", fort_tint=TIMBER, quoins=(), emblem=21, floor=("earth", EARTH), flat=("planks", PALE), greens=GREENS, more={"second": 23})
STAVES = TRIBE.but(wall="planks", wall_tint=(.52, .39, .27))


# Parts --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def dragon(s, p, turn, k=1.0, tint=DARK, gold=True):
    """The carved head of a beast at the end of a ridge."""
    if s.detail == 2:
        return
    with s.here(*p, turn, k):
        n = s.segments(9, 6, 4)
        s.use("fixed", tint), s.sweep([vec(0, .9, -.35), vec(0, -.2, .0), vec(0, -.85, .55), vec(0, -1.0, 1.25), vec(0, -1.25, 1.75), vec(0, -1.75, 1.85), vec(0, -2.35, 1.62)], [.24, .26, .24, .20, .27, .22, .07], "wood", n)
        if s.detail == 0:
            s.sweep([vec(0, -1.45, 1.52), vec(0, -1.85, 1.42), vec(0, -2.15, 1.24)], [.13, .12, .04], "wood", 6)
            s.use("fixed", GOLD if gold else shade_of(tint, 1.3))
            for q in (-1, 1):
                s.ball(vec(q * .19, -1.42, 1.90), .075, "bronze", 0, 6), s.sweep([vec(q * .16, -1.05, 1.92), vec(q * .24, -.70, 2.25), vec(q * .20, -.45, 2.30)], [.09, .06, .01], "wood", 5)
            for i in range(6):                       # mane
                f = i / 5
                c = vec(0, -.62 - .16 * f + .16, .30 + 1.35 * f)
                s.bar(c, c + vec(0, .34, .16), .09, .16, "wood", up=X)
            s.lathe(vec(0, -.92, .82), [(.24, -.07), (.29, 0), (.24, .07)], "bronze", 8, up=vec(0, -.15, 1))


def riders(s, a, b, half, rise, step=1.5, tint=TIMBER, lift=.42):
    """Pairs of poles that ride on the ridge and hold it down in a storm. The ridge runs from a to b."""
    if s.detail == 2:
        return
    a, b = vec(*a), vec(*b)
    long = float(((b - a) ** 2).sum()) ** .5
    d = (b - a) / long
    o = vec(d[1], -d[0], 0)
    m = max(2, round(long / (step if s.detail == 0 else step * 2)))
    k = 1.45 / (1 + (rise / half) ** 2) ** .5
    s.use("fixed", tint)
    for i in range(m + 1):
        c = a + d * (long * i / m) + Z * lift
        for q in (-1, 1):
            s.pole(c + o * q * k - Z * k * rise / half + d * .08 * q, c - o * q * .34 + Z * .34 * rise / half + d * .08 * q, .10, .08, "bark", 5)


def hall(s, st, x0, x1, y0, y1, h=2.5, rise=None, axis="x", z=0.0, S=(), E=(), N=(), W=(), short=None, kind=None, tint=None, over=None, props=True, saddle=True, head="horns", skip="", oak=False, k=1.0, frieze=None, **more):
    """A hall with low walls and a mighty roof. `short`: the ends of the roof slope too. Gives the height of the ridge."""
    style = st.but(roof=kind or st.roof, roof_tint=tint or st.roof_tint)
    wide, long = (y1 - y0, x1 - x0) if axis == "x" else (x1 - x0, y1 - y0)
    half = wide / 2
    rise = rise if rise is not None else half * st.pitch
    mass(s, style, x0, x1, y0, y1, h, z, roof="hip" if short else "gable", axis=axis, rise=rise, short=short, S=S, E=E, N=N, W=W, skip=skip, over=over, **more)
    if oak:
        beams(s, st, x0, x1, y0, y1, h, z, S, E, N, W, skip, 2.4, rails=())
    cx, cy, top = (x0 + x1) / 2, (y0 + y1) / 2, z + h + rise
    cut = short or 0
    if saddle:
        e = cut + .5
        ends = ((x0 + e, cy, top), (x1 - e, cy, top)) if axis == "x" else ((cx, y0 + e, top), (cx, y1 - e, top))
        riders(s, *ends, half, rise)
    if s.detail < 2:
        s.use("fixed", st.wood)
        for x in (x0, x1):                           # round posts at the corners
            for y in (y0, y1):
                s.pole(vec(x, y, z - .5), vec(x, y, z + h), .24, .21, "bark", 7)
        if props:                                    # poles that lean against the wall and carry the roof
            m = max(2, round(long / 2.9))
            taken = lambda side, c: any(abs(c - q["c"]) < q["w"] / 2 + .4 for q in side)
            for i in range(m + 1):
                f = -long / 2 + .3 + (long - .6) * i / m
                for q in (-1, 1):
                    side = ((S if q < 0 else N) if axis == "x" else (W if q < 0 else E))
                    c = f if (axis == "x" and q < 0) or (axis == "y" and q > 0) else -f
                    if taken(side, c):
                        continue
                    p = (lambda u, v, w: vec(cx + u, cy + q * v, w)) if axis == "x" else (lambda u, v, w: vec(cx + q * v, cy + u, w))
                    s.pole(p(f, half + 1.05, z - .4), p(f, half + .06, z + h - .25), .15, .12, "bark", 5)
    if not short and head:
        for x, y, turn in ((x1, cy, 90), (x0, cy, -90)) if axis == "x" else ((cx, y0, 0), (cx, y1, 180)):
            d = math.radians(turn)
            at_ = lambda e, up: (x + math.sin(d) * e, y - math.cos(d) * e, top + up)
            if head == "horns":
                horns(s, at_(.8, .5), turn, k, st.wood)
            else:
                dragon(s, at_(.5, .35), turn, k)
            if frieze and s.detail < 2:              # painted board in the gable
                with s.here(*at_(.0, -rise), turn): s.use("fixed", MADDER), s.quad(vec(-half * .52, -.07, rise * .36), vec(half * .52, -.07, rise * .36), vec(half * .40, -.07, rise * .52), vec(-half * .40, -.07, rise * .52), frieze, 1)
    return top


def logwork(s, x0, x1, y0, y1, z0, z1, tint=TIMBER, r=.30, openings=(), out=.45):
    """Walls of whole logs, notched at the corners. `openings`: (side, from, to, bottom, top)."""
    if s.detail == 2:
        s.use("fixed", tint), s.block(x0, x1, y0, y1, z0, z1, "logs", "NESW")
        return
    s.use("fixed", (.20, .15, .11)), s.block(x0 + .1, x1 - .1, y0 + .1, y1 - .1, z0, z1, "planks" if s.detail else "bark", "NESW")
    m = max(1, round((z1 - z0) / (r * 1.86 if s.detail == 0 else r * 3.4)))
    h = (z1 - z0) / m
    for i in range(m):
        z = z0 + h * (i + .5)
        for side, (a, b) in g.rim(x0, x1, y0, y1).items():
            zz = z + (h * .25 if side in "EW" else -h * .25) * (1 if s.detail == 0 else 0)
            a, b = vec(*a, zz), vec(*b, zz)
            long = float(((b - a) ** 2).sum()) ** .5
            d = (b - a) / long
            cuts = sorted((u + long / 2, v + long / 2) for q, u, v, lo, hi in openings if q == side and lo - .1 < zz < hi + .1)
            at_ = -out
            for u, v in cuts + [(long + out, 0)]:
                if u - at_ > .15:
                    s.use("fixed", shade_of(tint, s.chance(.82, 1.14))), s.pole(a + d * at_, a + d * u, h * .54, h * .54 * s.chance(.92, 1.0), "bark", s.segments(7, 5, 4), (True, True))
                at_ = v


def bank(s, long, y0, y1, high, top=None, tint=(.48, .56, .30), x=0.0, ends=True, strip="turf"):
    """A bank of turf along x; its crown reaches from y0 to y1."""
    slope = high * .62
    a, b = x - long / 2, x + long / 2
    s.use("fixed", tint)
    m = max(1, round(long / (3.2 if s.detail == 0 else 6.5)))
    for i in range(m):
        p, q = a + long * i / m, a + long * (i + 1) / m
        for k, y, yy in ((-1, y0, y0 - slope), (1, y1, y1 + slope)):
            lo, mid, hi = lambda u: vec(u, yy, -.4), lambda u: vec(u, (y * 1.25 + yy) / 2.25, high * .62), lambda u: vec(u, y, high)
            if k < 0:
                s.quad(lo(p), lo(q), mid(q), mid(p), strip), s.quad(mid(p), mid(q), hi(q), hi(p), strip)
            else:
                s.quad(lo(q), lo(p), mid(p), mid(q), strip), s.quad(mid(q), mid(p), hi(p), hi(q), strip)
        s.quad(vec(p, y0, high), vec(q, y0, high), vec(q, y1, high), vec(p, y1, high), top or strip)
    if ends:
        for u, k in ((a, -1), (b, 1)):
            e = [vec(u, y0 - slope, -.4), vec(u, (y0 * 1.25 + y0 - slope) / 2.25, high * .62), vec(u, y0, high), vec(u, y1, high), vec(u, (y1 * 1.25 + y1 + slope) / 2.25, high * .62), vec(u, y1 + slope, -.4)]
            s.poly(e if k < 0 else e[::-1], strip)


def rick(s, x, y, w=2.6, high=3.6, lift=2.7, turn=0.0):
    """Hay under a roof that slides on four poles."""
    with s.here(x, y, 0, turn):
        a = w / 2
        s.use("fixed", TIMBER)
        for px in (-a, a):
            for py in (-a, a):
                s.pole(vec(px, py, -.4), vec(px, py, high + 1.5), .15, .12, "bark", 6)
        s.use("fixed", (.80, .66, .36)), s.lathe(vec(0, 0, 0), [(a * 1.02, -.1), (a * 1.14, lift * .4), (a * 1.0, lift * .8), (a * .4, lift + .3), (.02, lift + .4)], "thatch", s.segments(14, 9, 6))
        s.use("fixed", REED), s.hip_roof(-a - .15, a + .15, -a - .15, a + .15, high, a * 1.1, "thatch", .5, wood=TIMBER, thick=.36)


def pit_house(s, st, x, y, w=4.0, d=3.0, turn=0.0, turf=True):
    """A small house sunk into the ground: only its roof looks out."""
    with s.here(x, y, 0, turn):
        a, b = w / 2, d / 2
        s.use("fixed", MOSS if turf else st.roof_tint), s.gable_roof(-a, a, -b, b, .55, b * 1.45, "x", "turf" if turf else "thatch", .75, .45, "wicker", WATTLE, TIMBER, thick=.42)
        s.use("fixed", WATTLE), s.block(-a + .05, a - .05, -b + .1, b - .1, -.4, .7, "wicker", "NESW")
        s.use("fixed", (.13, .10, .08)), s.poly([vec(a + .10, -.55, .02), vec(a + .10, .55, .02), vec(a + .10, .55, 1.45), vec(a + .10, 0, 1.75), vec(a + .10, -.55, 1.45)], "dark")
        s.use("fixed", TIMBER)
        for k in (-1, 1):
            s.pole(vec(a + .18, k * .66, -.2), vec(a + .18, k * .62, 1.6), .10, .09, "bark", 5)
        for px, turn_ in ((a + .55, 90), (-a - .55, -90)):
            horns(s, (px, 0, .55 + b * 1.45 + .35), turn_, .6, TIMBER, False)


def skin_rack(s, x, y, turn=0.0, w=1.5, h=1.9, tint=(.60, .45, .31)):
    """A hide stretched to dry."""
    with s.here(x, y, 0, turn):
        s.use("fixed", TIMBER)
        for k in (-1, 1):
            s.pole(vec(k * w / 2, 0, -.2), vec(k * w / 2, .15, h + .3), .07, .06, "bark", 5)
        s.pole(vec(-w / 2 - .15, .14, h + .1), vec(w / 2 + .15, .14, h + .1), .06, .06, "bark", 5), s.pole(vec(-w / 2 - .15, .02, .35), vec(w / 2 + .15, .02, .35), .06, .06, "bark", 5)
        a = w * .40
        e = [vec(-a, .03, .55), vec(-a * .55, .03, .75), vec(a * .55, .03, .75), vec(a, .03, .55), vec(a * .78, .08, 1.15), vec(a, .12, h - .15), vec(a * .3, .13, h - .25), vec(-a * .3, .13, h - .25), vec(-a, .12, h - .15), vec(-a * .78, .08, 1.15)]
        s.use("fixed", tint), s.poly(e, "fur"), s.poly([p + Y * .04 for p in e[::-1]], "hide")


def eagle(s, x, y, high=6.0, turn=0.0, z=0.0, lean=0.0):
    """A Roman eagle, taken in battle."""
    with s.here(x, y, z, turn):
        tip = vec(lean, 0, high)
        s.use("fixed", PALE), s.pole(vec(0, 0, -.4), tip, .08, .07, "wood", 6)
        s.use("fixed", (.52, .13, .10)), s.block(tip[0] - .62, tip[0] + .62, -.13, -.09, high - 2.0, high - .85, "linen", "TBNESW"), s.use("fixed", GOLD), s.bar(tip + vec(-.72, -.1, -.8), tip + vec(.72, -.1, -.8), .08, .08, "bronze")
        s.lathe(tip, [(.1, -.1), (.3, .0), (.3, .1), (.1, .16)], "bronze", 7)
        c = tip + Z * .52
        s.ball(c, .22, "bronze", 0, 8, 1.5), s.ball(c + vec(0, -.12, .38), .13, "bronze", 0, 6)
        for k in (-1, 1):
            w = [c + vec(k * .12, 0, .14), c + vec(k * .55, .02, .34), c + vec(k * .98, .06, .86), c + vec(k * .84, .08, .22), c + vec(k * .52, .06, -.10), c + vec(k * .14, 0, -.16)]
            s.poly(w, "bronze"), s.poly([p + Y * .03 for p in w[::-1]], "bronze")


def trophy(s, x, y, turn=0.0, high=4.0, z=0.0):
    """Roman arms nailed to a trunk."""
    with s.here(x, y, z, turn):
        s.use("fixed", DARK), s.pole(vec(0, 0, -.5), vec(0, 0, high), .24, .16, "bark", 7), s.pole(vec(-1.2, -.1, high * .70), vec(1.2, -.1, high * .74), .12, .10, "bark", 6)
        if s.detail < 2:
            s.use("fixed", (.60, .60, .62)), s.lathe(vec(0, -.05, high * .40), [(.36, 0), (.46, .30), (.52, .75), (.50, 1.05), (.20, 1.22)], "scales", s.segments(12, 8, 5))
            s.use("fixed", (.80, .60, .30)), s.lathe(vec(0, 0, high - .15), [(.34, -.1), (.33, .15), (.26, .38), (.05, .52)], "bronze", s.segments(10, 7, 5)), s.use("fixed", (.62, .14, .10)), s.bar(vec(0, -.36, high + .3), vec(0, .36, high + .3), .10, .34, "fur")
            for k in (-1, 1):
                with s.at(k * .95, -.26, 0, high * .32, .9): t.oblong(s, 9, main=(.58, .15, .11))


# Homes and stores -------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def yard(s, a, b, tint=EARTH):
    floor(s, -a, a, -b, b, "earth", tint)


def wattle(s, *points, high=1.35):
    for a, b in zip(points, points[1:]):
        t.fence(s, vec(*a, 0), vec(*b, 0), high, WATTLE, wicker=True)


def house(s, st, variant=0):
    yard(s, 9.7, 9.7)
    m = -1 if variant == 1 else 1
    if variant == 0:                                 # one long hall for people and cattle
        hall(s, st, -8.6, 8.6, 1.2, 8.4, 2.5, None, "x", S=[door(st, -1.0, 1.8, 2.3, steps=0), pane(st, -5.2, 1.2, .7, .7), pane(st, 3.0, 1.2, .7, .7), pane(st, 6.2, 1.2, .7, .7)], N=panes(st, 4, 11, 1.2, .7, .7), short=2.3, oak=True)
        pit_house(s, st, 5.4, -4.6, 4.0, 3.0, -160)
        rick(s, -6.0, -5.6)
        with s.at(-.6, -5.0, 0, .1): t.garden(s, 2.2, 1.5, 4)
        wattle(s, (-2.6, -8.6), (1.6, -8.6), (1.6, -2.6))
        skin_rack(s, 8.0, -1.4, -20)
    elif variant == 1:                               # gable to the front, carved porch
        hall(s, st, -7.8, -.4, -4.6, 8.6, 2.6, None, "y", S=[door(st, 0, 2.0, 2.4, steps=0)], E=[door(st, 1.6, 1.7, 2.3, steps=0), pane(st, -3.6, 1.2, .7, .7)], W=panes(st, 3, 8, 1.2, .7, .7), oak=True, frieze="zigzag")
        for k in (-1, 1):
            s.use("fixed", TIMBER), s.pole(vec(-4.1 + k * 1.7, -6.4, -.3), vec(-4.1 + k * 1.7, -6.4, 2.6), .2, .17, "bark", 6)
        s.use("fixed", st.roof_tint), s.gable_roof(-6.0, -2.2, -6.6, -4.4, 2.6, 1.9, "y", "thatch", .6, .5, "wicker", WATTLE, TIMBER, gables=(True, False), thick=.4), horns(s, (-4.1, -7.2, 4.8), 0, .7, TIMBER)
        pit_house(s, st, 5.4, 5.6, 4.4, 3.2, -90), rick(s, 6.6, -1.4)
        with s.at(3.4, -5.0, 0, .1): t.well(s, .9, .8, STONE, None)
        wattle(s, (.8, -8.8), (8.8, -8.8), (8.8, -4.2))
        skin_rack(s, 1.9, 1.6, 60)
    else:                                            # two halls around a yard
        hall(s, st, -8.4, 3.0, 2.6, 8.8, 2.4, None, "x", S=[door(st, 1.6, 1.8, 2.25, steps=0), pane(st, -3.0, 1.2, .7, .7)], N=panes(st, 3, 7, 1.2, .7, .7), short=2.0, oak=True)
        hall(s, STAVES, 4.0, 9.0, -7.4, 1.2, 2.3, None, "y", S=[pane(st, 0, 1.2, .7, .7)], W=[door(st, 0, 1.7, 2.2, steps=0)], kind="turf", tint=MOSS, props=False, k=.8)
        rick(s, 7.0, 5.8, 2.4)
        with s.at(-5.4, -4.6, 0, .1): t.garden(s, 2.4, 1.8, 5)
        wattle(s, (-8.8, -1.6), (-8.8, -8.6), (-1.0, -8.6))
        skin_rack(s, .8, -6.8, 10), skin_rack(s, -.9, -1.0, -30, tint=(.46, .34, .25))
    if s.detail < 2:
        with s.at(1.8 * m, -1.4 if variant else -.6, 0, .1): t.campfire(s, .6, True, True)
        with s.at(-8.2, .0 if variant != 1 else -7.4, 0, .1): t.firewood(s, 1.3, 5)
        with s.at(8.2, 2.0 if variant == 0 else 3.0, 0, .1): t.barrel(s, open_="water")
        with s.at(2.8 * m, -7.4, 0, .1): t.basket(s, content="apples")
        greenery(s, 9.0, 9.0, 1.1, 26, .2, greens=GREENS), greenery(s, -9.2, 9.0 if variant != 1 else -9.0, 1.0, 24, .2, greens=GREENS)
    birch(s, (8.6, 9.0, -8.9)[variant], (-8.4, 8.8, .6)[variant], 6.4)
    colours(s, st, -9.0 * m, 9.2, 0, 9.6, (2.6, 1.6), garrison=(9.2 * m, 9.2 if variant else 9.4, 0, 9.0))
    drape(s, (-1.0 + 2.0, -4.1, -.8)[variant] + (0 if variant != 1 else -2.3), (.9, -4.9, 2.3)[variant], 2.4, w=.9, h=1.5, emblem=st.emblem)


def storehouse(s, st):
    yard(s, 8.8, 8.8)
    holes = [("S", -1.4, 1.4, 1.0, 3.9)]
    logwork(s, -6.4, 3.4, .6, 7.8, .7, 4.6, openings=holes)
    s.use("fixed", STONE)
    for x in (-6.0, -1.5, 3.0):                      # stands on stones
        for y in (1.0, 7.4):
            s.ball(vec(x, y, .3), .62, "rock", .2, 7)
    s.use("fixed", PALE), s.block(-7.0, 4.0, -1.0, .6, .55, .8, "planks", "TBNESW"), g.leaves_of_gate(s, -2.9, -.1, .52, .8, 3.9, "planks", (.50, .36, .24))
    s.use("fixed", MOSS), s.gable_roof(-6.4, 3.4, .6, 7.8, 4.6, 3.4, "x", "turf", 1.5, .9, "planks", PALE, TIMBER)
    for x, turn in ((4.4, 90), (-7.4, -90)):
        horns(s, (x, 4.2, 8.4), turn, 1.0, TIMBER)
    for x in (-6.6, 3.6):
        s.use("fixed", TIMBER), s.pole(vec(x, -.8, .6), vec(x, -.8, 3.7), .18, .16, "bark", 6)
    with s.here(6.6, 2.4):                           # shelter for wood
        for px in (-1.6, 1.6):
            for py in (-4.0, 0, 4.0):
                s.use("fixed", TIMBER), s.pole(vec(px, py, -.4), vec(px, py, 2.8 if px < 0 else 2.2), .16, .14, "bark", 6)
        s.use("fixed", st.roof_tint), s.shed_roof(-1.6, 1.6, -4.0, 4.0, 2.3, 3.2, "E", "thatch", .5, TIMBER)
        for y in (-2.4, .6):
            with s.at(.2, y, 90, .1): t.firewood(s, 1.6, 6)
        with s.at(0, 3.0, 90, .1): t.timber(s, 8, 1.4)
    with s.at(-5.2, -5.4, 90, .1): t.logs(s, 10, 3.6, .32)
    with s.at(1.8, -4.6, 8, .1): t.timber(s, 12, 2.6)
    if s.detail < 2:
        with s.at(5.4, -5.6, 0, .1): t.boulders(s, 8, .42, 1.2, STONE)
        with s.at(-.6, -6.8, 0, .1): t.ingots(s, 7, IRON)
        with s.at(-3.4, -2.2, 0, .1): t.sacks(s, 4)
        with s.at(-7.4, -1.6, 0, .1): t.barrel(s)
        with s.at(4.0, -7.4, 0, .1): t.boulders(s, 6, .30, .8, (.50, .34, .26))
        greenery(s, -8.2, 8.2, 1.1, 26, .2, greens=GREENS), greenery(s, 8.4, -8.0, 1.0, 24, .2, greens=GREENS)
    drape(s, -4.6, .1, 3.9, w=1.1, h=2.0, emblem=st.emblem), drape(s, 1.6, .1, 3.9, w=1.1, h=2.0, emblem=st.emblem)
    colours(s, st, -8.2, 5.6, 0, 10.4, (2.8, 1.7), garrison=(4.6, 8.4, 0, 10.0))


def farmstead(s, st):
    yard(s, 8.3, 6.8)
    hall(s, st, -7.4, 3.0, .2, 6.2, 2.6, None, "x", S=[gate(st, 1.4, 2.8, 2.45, frame="wood", wood=TIMBER), pane(st, -2.4, 1.2, .7, .7)], N=panes(st, 3, 7, 1.2, .7, .7), short=2.0, oak=True)
    rick(s, 6.0, 4.4, 2.8, 3.8, 2.9), rick(s, 6.2, -.6, 2.4, 3.2, 2.3, 8)
    wattle(s, (1.8, -6.4), (7.8, -6.4), (7.8, -2.6))
    with s.here(-5.0, -3.4, .1, 80): wagon(s)
    with s.at(4.6, -4.4, 0, .1): t.trough(s, 1.7, .6, .45, TIMBER, "grain", "wood")
    if s.detail < 2:
        with s.at(-.6, -2.0, 0, .1): t.basket(s, content="grain")
        with s.at(.7, -2.4, 0, .1): t.basket(s, content="apples")
        with s.at(.2, -4.8, 20, .1): t.millstone(s)
        with s.at(-7.6, -.4, 0, .1): t.straw_bundles(s, 4)
        with s.at(-1.6, -5.8, 0, .1): t.beehive(s)
        with s.at(-2.6, -5.9, 0, .1): t.beehive(s)
        greenery(s, -7.8, 6.2, 1.0, 24, .2, greens=GREENS)
    drape(s, -4.6, -.1, 2.5, w=.9, h=1.5, emblem=st.emblem)
    colours(s, st, -7.9, 6.4, 0, 9.4, (2.6, 1.6), garrison=(3.6, 6.4, 0, 9.0))


def corral(s, st):
    yard(s, 10.3, 10.3, (.62, .50, .35))
    hall(s, st, -8.6, 8.6, 4.4, 9.4, 2.4, None, "x", S=[gate(st, c, 2.6, 2.2, frame="wood", wood=TIMBER, look=("dark", 0)) for c in (-5.0, 0, 5.0)], short=1.7)
    pts = [(-9.6, 5.0), (-10.0, -2.0), (-8.4, -7.4), (-2.0, -9.8)], [(2.0, -9.8), (8.4, -7.4), (10.0, -2.0), (9.6, 5.0)]
    for run in pts:
        for a, b in zip(run, run[1:]):
            t.fence(s, vec(*a, 0), vec(*b, 0), 1.9, TIMBER, 3, 2.0, "bark")
    for q in (-2.0, 2.0):
        s.use("fixed", TIMBER), s.pole(vec(q, -9.8, -.4), vec(q, -9.8, 4.0), .26, .22, "bark", 7)
    s.pole(vec(-2.7, -9.8, 3.7), vec(2.7, -9.8, 3.7), .18, .18, "bark", 6), drape(s, 0, -9.96, 3.6, w=1.3, h=1.4, emblem=st.emblem)
    with s.at(-5.6, -2.4, 70, .1): t.trough(s, 2.6, .8, .55, TIMBER, "water", "wood")
    rick(s, 5.6, -2.6, 2.6)
    if s.detail < 2:
        with s.at(-2.6, 1.6, 0, .1): t.hay(s, 1.6, 1.0, .7)
        with s.at(2.6, 2.0, 0, .1): t.trough(s, 1.6, .6, .45, TIMBER, "grain", "wood")
        with s.at(7.8, 1.4, 0, .1): t.straw_bundles(s, 4)
        greenery(s, -9.4, 9.4, 1.1, 26, .2, greens=GREENS), greenery(s, 9.2, -8.8, 1.0, 24, .2, greens=GREENS)
    birch(s, -9.0, -8.8, 6.2)
    colours(s, st, 9.4, 9.8, 0, 9.4, (2.6, 1.6), garrison=(-9.6, 7.2, 0, 9.0))


# Crafts and trade ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def charcoal(s, x, y, r=1.7):
    """A smouldering pile that turns wood into charcoal."""
    with s.here(x, y):
        s.use("fixed", (.26, .22, .19)), s.lathe(vec(0, 0, 0), [(r, -.2), (r * .92, r * .42), (r * .62, r * .86), (r * .2, r * 1.05), (.02, r * 1.05)], "earth", s.segments(16, 10, 6))
        t.embers(s, r * .2, r * 1.06)


def smithy(s, st):
    """Small smithy, fifteen by fourteen."""
    yard(s, 7.3, 6.8, (.46, .39, .32))
    hall(s, STAVES, -6.4, 2.8, .8, 6.2, 2.7, None, "x", S=[gate(st, .2, 3.6, 2.5, frame="wood", wood=TIMBER, look=("dark", 0)), pane(st, -3.2, 1.3, .7, .7)], N=panes(st, 2, 4, 1.3, .7, .7), kind="turf", tint=MOSS, k=.8)
    s.use("fixed", (.58, .55, .51)), s.block(-4.6, -2.8, 4.2, 6.0, 0, 7.4, "rubble", taper=.14)
    furnace(s, 5.0, 3.6, 2.8, 1.05), furnace(s, 5.6, .4, 2.5, .9)
    with s.at(-1.4, -1.8, 10, .1): t.anvil(s)
    with s.at(-4.0, -2.4, 0, .1): t.spear_rack(s, 2.2, 7, 2, (21, 23, 20), TIMBER, True)
    if s.detail < 2:
        with s.at(1.4, -2.4, 0, .1): t.barrel(s, open_="water")
        with s.at(4.6, -3.4, 0, .1): t.firewood(s, 1.6, 5)
        with s.at(.4, -5.0, 0, .1): t.ingots(s, 7, IRON)
        with s.at(-5.8, -5.0, 0, .1): t.boulders(s, 6, .30, .7, (.50, .34, .26))
        with s.at(-2.6, -5.0, 0, .1): t.grindstone(s)
    shields_on(s, st, [(-5.2, .6, 1.7, 0), (2.4, .6, 1.7, 0)], .7)
    colours(s, st, 6.8, 6.2, 0, 9.0, (2.4, 1.5), garrison=(-7.0, 6.4, 0, 8.6))


def forge(s, st):
    yard(s, 10.8, 10.8, (.46, .39, .32))
    hall(s, STAVES, -9.6, 3.6, 2.4, 9.2, 2.8, None, "x", S=[gate(st, -3.4, 3.6, 2.6, frame="wood", wood=TIMBER, look=("dark", 0)), gate(st, 2.4, 3.6, 2.6, frame="wood", wood=TIMBER, look=("dark", 0))], N=panes(st, 4, 9, 1.3, .7, .7), kind="turf", tint=MOSS, frieze="zigzag")
    s.use("fixed", (.58, .55, .51)), s.block(-8.2, -6.2, 6.4, 8.4, 0, 9.0, "rubble", taper=.14)
    with s.here(7.2, 4.0):                           # hearth under a roof of its own
        for a in (-2.6, 2.6):
            for b in (-3.4, 3.4):
                s.use("fixed", TIMBER), s.pole(vec(a, b, -.4), vec(a, b, 3.2), .22, .19, "bark", 7)
        s.use("fixed", st.roof_tint), s.hip_roof(-2.6, 2.6, -3.4, 3.4, 3.2, 2.7, "thatch", .9, wood=TIMBER, thick=.45)
        with s.at(0, 1.2, 0, .1): t.hearth(s, chimney=0)
        with s.at(-.4, -1.6, 15, .1): t.anvil(s)
    furnace(s, 4.4, -4.0, 3.0, 1.1), furnace(s, 7.2, -4.8, 3.0, 1.1), furnace(s, 9.4, -3.4, 2.6, .95), charcoal(s, 7.0, -8.4)
    with s.at(-6.4, -2.6, 0, .1): t.spear_rack(s, 2.6, 8, 3, (21, 23, 20), TIMBER, True)
    with s.at(-1.6, -1.6, -10, .1): t.anvil(s)
    if s.detail < 2:
        with s.at(-2.6, -4.2, 0, .1): t.armour_stand(s, (.50, .50, .53))
        with s.at(1.4, -2.2, 0, .1): t.barrel(s, open_="water")
        with s.at(-8.2, -7.6, 0, .1): t.firewood(s, 2.4, 5)
        with s.at(-3.6, -8.0, 0, .1): t.ingots(s, 9, IRON)
        with s.at(.4, -7.0, 0, .1): t.grindstone(s)
        with s.at(2.6, -9.0, 0, .1): t.boulders(s, 8, .34, .9, (.50, .34, .26))
        greenery(s, -10.0, -.4, 1.1, 26, .2, greens=GREENS)
    shields_on(s, st, [(-9.0, 2.1, 1.8, 0), (-3.4, 2.1, 1.8, 0), (2.9, 2.1, 1.8, 0)], .75)
    drape(s, -.6 - 2.4, 2.1, 2.7, w=.8, h=.7, emblem=st.emblem, swallow=False)
    colours(s, st, 10.2, 10.0, 0, 10.0, (2.8, 1.7), garrison=(-10.2, 10.0, 0, 9.6))


def booth(s, st, x, y, turn, goods=("fur",), reed=False):
    """A market booth of poles and wattle."""
    with s.here(x, y, 0, turn):
        for a in (-1.9, 1.9):
            s.use("fixed", TIMBER), s.pole(vec(a, -1.5, -.3), vec(a, -1.5, 3.1), .15, .13, "bark", 6), s.pole(vec(a, 1.5, -.3), vec(a, 1.5, 2.3), .15, .13, "bark", 6)
        s.use("fixed", WATTLE), s.wall((1.9, 1.5), (-1.9, 1.5), -.1, 2.3, "wicker"), s.wall((-1.9, 1.44), (1.9, 1.44), -.1, 2.3, "wicker")
        if reed:
            s.use("fixed", st.roof_tint), s.shed_roof(-1.9, 1.9, -1.5, 1.5, 2.4, 3.1, "N", "thatch", .5, TIMBER)
        else:
            s.use("fixed", MOSS), s.shed_roof(-1.9, 1.9, -1.5, 1.5, 2.4, 3.1, "N", "turf", .5, TIMBER)
        s.use("fixed", PALE), s.block(-1.7, 1.7, -1.5, -.6, .1, 1.15, "planks", "TSENW"), s.use("player"), s.cloth(vec(-1.7, -1.54, 1.18), X, 3.4, .75, 6)
        if s.detail < 2:
            for i, what in enumerate(goods):
                q = -1.2 + 2.4 * i / max(1, len(goods) - 1)
                if what == "fur":
                    s.use("fixed", shade_of(FUR, s.chance(.7, 1.3))), s.block(q - .5, q + .5, -1.4, -.7, 1.15, 1.15 + s.chance(.15, .4), "fur")
                elif what == "amber":
                    s.use("fixed", (.96, .60, .14))
                    for _ in range(5):
                        s.ball(vec(q + s.chance(-.3, .3), -1.05 + s.chance(-.25, .25), 1.2), s.chance(.07, .14), "ceramic", .1, 5)
                else:
                    with s.at(q, -1.05, 0, 1.15, .6): t.basket(s, content=what)


def market(s, st):
    yard(s, 14.8, 14.8)
    hall(s, st, -8.0, 8.0, 7.0, 13.6, 2.8, None, "x", S=[door(st, 0, 2.2, 2.6, steps=0)] + [pane(st, x, 1.3, .8, .8) for x in (-5.6, -3.0, 3.0, 5.6)], N=panes(st, 5, 12, 1.3, .7, .7), oak=True, frieze="zigzag", head="dragon")
    for i, (x, y, turn, goods) in enumerate(((-11.8, 3.8, -72, ("fur", "fur", "amber")), (11.8, 3.8, 72, ("fish", "apples", "grain")), (-11.8, -3.0, -90, ("apples", "fur", "grain")), (11.8, -3.0, 90, ("amber", "fur", "fur")), (-9.6, -9.8, -126, ("fish", "grain", "fish")), (9.6, -9.8, 126, ("fur", "amber", "apples")))):
        booth(s, st, x, y, turn, goods, i % 2 == 0)
    totem(s, 0, -.6, 7.4, 0, (YELLOW, MADDER, CHALK))
    for i in range(9 if s.detail < 2 else 5):         # the ring of law stones
        a = 2 * math.pi * i / (9 if s.detail < 2 else 5)
        menhir(s, math.cos(a) * 3.6, -.6 + math.sin(a) * 3.6, 1.2 + .3 * (i % 2), .8, math.degrees(a) - 90)
    with s.here(-3.8, -9.6, .1, 74): wagon(s, True)
    with s.here(4.4, -8.4, .1, -66): wagon(s)
    if s.detail < 2:
        with s.at(-6.4, 3.2, 0, .1): t.bale(s, tint=FUR, strip="fur")
        with s.at(-5.4, 4.2, 10, .1): t.bale(s, tint=(.38, .30, .24), strip="fur")
        with s.at(6.2, 4.4, 0, .1): t.barrel(s)
        with s.at(7.2, 3.6, 0, .1): t.barrel(s, lying=True)
        with s.at(0, -12.6, 0, .1): t.sacks(s, 5)
        with s.at(-1.8, 4.6, 0, .1): t.ingots(s, 7, (.80, .80, .78))
        with s.at(5.4, -1.2, 0, .1): t.vases(s, 4, 1.4, .5, forms=("jar", "pithos"), tints=((.40, .32, .26), (.54, .42, .32)), painted=0)
        greenery(s, -14.0, 13.6, 1.1, 26, .2, greens=GREENS), greenery(s, 14.0, 13.6, 1.1, 26, .2, greens=GREENS), greenery(s, 13.6, -13.6, 1.1, 26, .2, greens=GREENS)
    skin_rack(s, -2.6, 3.6, 10), skin_rack(s, 3.0, 4.0, -14, tint=(.44, .34, .27))
    for q in (-1, 1):
        drape(s, q * 1.9, 6.7, 2.7, w=1.0, h=1.7, emblem=st.emblem)
    colours(s, st, -9.6, 13.4, 0, 11.6, (3.2, 1.9), garrison=(9.6, 13.4, 0, 11.2))


# Warriors ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def stockade(s, *runs, high=3.2, r=.24):
    for run in runs:
        for a, b in zip(run, run[1:]):
            t.palisade(s, a, b, high, r, TIMBER)


def gate_posts(s, st, y, w=2.6, high=5.4, shields=2):
    for q in (-1, 1):
        s.use("fixed", TIMBER), s.pole(vec(q * w, y, -.6), vec(q * w, y, high), .36, .31, "bark", s.segments(9, 6, 4)), dragon(s, (q * w, y - .1, high - .1), q * 40, .75)
    s.use("fixed", TIMBER), s.pole(vec(-w - .9, y, high - .7), vec(w + .9, y, high - .7), .25, .25, "bark", 7)
    shields_on(s, st, [((i - (shields - 1) / 2) * 1.8, y - .32, high - .7, 0) for i in range(shields)], .8)


def barracks(s, st):
    yard(s, 12.3, 11.8)
    hall(s, STAVES, -11.2, 5.4, 2.8, 10.6, 2.9, None, "x", S=[door(st, 0, 2.4, 2.7, steps=0), pane(st, -5.6, 1.4, .8, .8), pane(st, -3.0, 1.4, .8, .8), pane(st, 3.0, 1.4, .8, .8), pane(st, 5.6, 1.4, .8, .8)], N=panes(st, 5, 12, 1.4, .7, .7), W=[pane(st, 0, 1.4)], head="dragon", k=1.1, frieze="zigzag")
    hall(s, st, 7.2, 11.8, -1.6, 9.6, 2.5, None, "y", S=[pane(st, 0, 1.2, .7, .7)], W=[door(st, 1.6, 1.8, 2.35, steps=0), pane(st, -2.4, 1.2, .7, .7)], kind="turf", tint=MOSS, k=.8, props=False, oak=True)
    stockade(s, ((-12.0, 2.6), (-12.0, -11.4), (-2.6, -11.4)), ((2.6, -11.4), (12.0, -11.4), (12.0, -2.4)))
    gate_posts(s, st, -11.4)
    for q in (-1, 1):
        drape(s, q * 6.6, -11.75, 3.1, w=1.4, h=2.3, emblem=st.emblem), boar(s, q * 4.4, -9.8, .1, 4.4, 20 * q)
    with s.at(-10.2, -3.4, 90, .1): t.spear_rack(s, 2.8, 9, 3, (21, 23, 20), TIMBER, True)
    with s.at(9.8, -5.6, -90, .1): t.spear_rack(s, 2.6, 8, 3, (23, 21, 20), TIMBER, True)
    feast(s, 3.4, -5.6)
    if s.detail < 2:
        for x, y, turn in ((-6.4, -4.6, 10), (-3.0, -5.2, -8), (-6.0, -8.0, 4)):
            with s.at(x, y, turn, .1): t.dummy(s)
        with s.at(5.4, -.6, 0, .1): t.barrel(s)
        with s.at(-10.8, 1.2, 0, .1): t.firewood(s, 1.4, 5)
        greenery(s, -11.2, -10.4, 1.0, 24, .2, greens=GREENS)
    skin_rack(s, 4.9, .8, 0)
    shields_on(s, st, [(-9.8, 2.5, 1.9, 0), (-7.2, 2.5, 1.9, 0), (-1.0 + .4 + 2.4, 2.5, 1.9, 0)], .8)
    colours(s, st, -11.8, 11.2, 0, 11.4, (3.0, 1.8), garrison=(6.6, 11.2, 0, 11.0))


def archery(s, st):
    floor(s, -12.3, 12.3, -12.3, 12.3, "turf", (.48, .56, .32))
    hall(s, st, -11.4, -3.0, 5.0, 11.4, 2.6, None, "x", S=[door(st, 0, 1.9, 2.4, steps=0), pane(st, -2.6, 1.2, .7, .7), pane(st, 2.6, 1.2, .7, .7)], N=panes(st, 2, 4, 1.2, .7, .7), short=2.1, oak=True)
    with s.here(4.8, 9.0):
        for x in (-6.4, -2.1, 2.1, 6.4):
            s.use("fixed", TIMBER), s.pole(vec(x, -1.8, -.4), vec(x, -1.8, 3.2), .19, .16, "bark", 6), s.pole(vec(x, 1.8, -.4), vec(x, 1.8, 2.3), .19, .16, "bark", 6)
        s.use("fixed", MOSS), s.shed_roof(-6.4, 6.4, -1.8, 1.8, 2.4, 3.3, "N", "turf", .7, TIMBER)
        t.fence(s, vec(-6.4, 1.8, 0), vec(6.4, 1.8, 0), 2.2, WATTLE, wicker=True)
        for x in (-4.2, 0, 4.2):
            with s.at(x, .8, 0, .1): t.spear_rack(s, 2.2, 8, 2 if x else 0, (21, 23, 20), TIMBER, True)
    for i, x in enumerate((-8.0, -2.7, 2.7, 8.0)):
        with s.at(x, -9.2 + (i % 2) * .8, 180, .1): t.butt(s, .8)
    with s.here(0, -11.3): bank(s, 23.6, -.4, .4, 1.8, tint=(.45, .54, .29))
    t.palisade(s, (-12.0, 4.0), (-12.0, -9.6), 2.2, .2, TIMBER), t.palisade(s, (12.0, -9.6), (12.0, 7.0), 2.2, .2, TIMBER)
    oak_tree(s, 10.0, 2.2, 7.6, 2.6), birch(s, -10.4, -5.0, 6.4)
    if s.detail < 2:
        with s.at(-1.2, 3.6, 0, .1): t.dummy(s)
        with s.at(-11.0, 2.8, 0, .1): t.firewood(s, 1.4, 5)
        with s.at(1.4, 4.2, 0, .1): t.crate(s)
    skin_rack(s, -1.4, 8.6, 20)
    drape(s, -5.2, 4.7, 2.5, w=.9, h=1.5, emblem=st.emblem), drape(s, -9.2, 4.7, 2.5, w=.9, h=1.5, emblem=st.emblem)
    colours(s, st, -11.8, 11.9, 0, 10.8, (2.8, 1.7), garrison=(-2.2, 11.8, 0, 10.4))


def stable(s, st):
    yard(s, 12.3, 12.3, (.62, .50, .35))
    hall(s, st, -11.0, 11.0, 4.0, 11.4, 2.9, None, "x", S=[gate(st, 0, 3.4, 2.75, frame="wood", wood=TIMBER)] + [gate(st, x, 2.4, 2.5, frame="wood", wood=TIMBER, look=("dark", 0)) for x in (-8.0, -4.4, 4.4, 8.0)], N=panes(st, 6, 17, 1.3, .7, .7), short=2.4, oak=True)
    hall(s, STAVES, -11.6, -7.2, -8.6, .6, 2.4, None, "y", S=[pane(st, 0, 1.2, .7, .7)], E=[gate(st, 0, 2.6, 2.2, frame="wood", wood=TIMBER, look=("dark", 0))], kind="turf", tint=MOSS, k=.8, props=False)
    for a, b in (((-6.6, -11.6), (-2.4, -11.6)), ((2.4, -11.6), (11.8, -11.6)), ((11.8, -11.6), (11.8, 3.0)), ((-11.8, -11.6), (-6.6, -11.6))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.9, TIMBER, 3, 2.0, "bark")
    gate_posts(s, st, -11.6, 2.4, 4.8)
    rick(s, 8.6, -1.0, 2.8, 3.8, 2.9)
    with s.at(3.4, -5.0, 0, .1): t.trough(s, 2.8, .8, .6, TIMBER, "water", "wood")
    with s.at(8.6, -6.6, 90, .1): t.trough(s, 2.2, .7, .5, TIMBER, "grain", "wood")
    if s.detail < 2:
        with s.at(-3.4, .8, 0, .1): t.hay(s, 1.6, 1.1, .8)
        with s.at(-4.6, -8.4, 0, .1): t.straw_bundles(s, 5)
        with s.at(4.0, 1.4, 0, .1): t.barrel(s, open_="water")
        with s.at(9.8, -9.8, 0, .1): t.firewood(s, 1.6, 5)
        greenery(s, -11.6, 2.4, 1.0, 24, .2, greens=GREENS)
    for q in (-1, 1):
        drape(s, q * 2.3, 3.7, 2.6, w=.8, h=1.5, emblem=st.emblem)
    colours(s, st, -11.8, 11.9, 0, 11.2, (3.0, 1.8), garrison=(11.8, 11.9, 0, 10.8))


def workshop(s, st):
    yard(s, 14.8, 14.8)
    with s.here(-4.6, 7.0):
        a, b = 9.2, 5.6
        for x in (-a, -a / 3, a / 3, a):
            for y in (-b, b):
                s.use("fixed", TIMBER), s.pole(vec(x, y, -.5), vec(x, y, 4.3), .34, .29, "bark", s.segments(8, 6, 4))
                if s.detail < 2:
                    s.pole(vec(x, y * 1.32, -.4), vec(x, y, 4.1), .17, .14, "bark", 5)
        for y in (-b, b):
            s.pole(vec(-a - .6, y, 4.4), vec(a + .6, y, 4.4), .26, .26, "bark", 7)
        for x in (-a, -a / 3, a / 3, a):
            s.pole(vec(x, -b, 4.45), vec(x, b, 4.45), .22, .22, "bark", 6)
        s.use("fixed", st.roof_tint), s.gable_roof(-a, a, -b, b, 4.6, 6.2, "x", "thatch", 1.3, 1.0, "planks", PALE, TIMBER)
        riders(s, (-a + .5, 0, 10.8), (a - .5, 0, 10.8), b, 6.2)
        for x, turn in ((a + .7, 90), (-a - .7, -90)):
            dragon(s, (x, 0, 11.1), turn, 1.1)
        with s.here(-2.8, 0, .1, 90): ram(s)
        with s.here(5.6, .6, .1): wagon(s)
    hall(s, STAVES, 7.8, 13.8, 1.6, 12.8, 2.8, None, "y", S=[door(st, 0, 2.0, 2.6, steps=0)], W=panes(st, 3, 7, 1.3, .7, .7), E=panes(st, 3, 7, 1.3, .7, .7), kind="turf", tint=MOSS, props=False)
    stockade(s, ((-14.3, 1.0), (-14.3, -14.3), (-3.2, -14.3)), ((3.2, -14.3), (14.3, -14.3), (14.3, .8)), high=2.9)
    gate_posts(s, st, -14.3, 3.2, 5.8, 3)
    for q in (-1, 1):
        drape(s, q * 7.4, -14.65, 2.8, w=1.4, h=2.1, emblem=st.emblem)
    with s.at(-9.6, -5.6, 90, .1): t.logs(s, 10, 4.2, .36)
    with s.at(-3.0, -8.0, 80, .1): t.logs(s, 6, 4.0, .32, peeled=True)
    with s.at(4.6, -6.0, 10, .1): t.timber(s, 14, 3.2)
    with s.at(10.4, -8.6, 180, .1, 1.05): t.crane(s, 6.0, 3.4, TIMBER, load="blocks")
    if s.detail < 2:
        with s.here(3.2, -10.6, .1, 70): wheel(s, 1.4)
        with s.here(1.2, -11.0, .1, 60): wheel(s, 1.4)
        with s.at(5.6, -1.4, 0, .1): t.firewood(s, 2.2, 5)
        with s.at(-12.4, -10.6, 0, .1): t.barrel(s, open_="water")
        greenery(s, -13.6, 13.8, 1.1, 26, .2, greens=GREENS)
    colours(s, st, 14.0, 14.0, 0, 11.4, (3.2, 1.9), garrison=(5.8, 14.0, 0, 11.0))


def log_tower(s, st, w=3.6, high=9.4, room=3.2, roof="thatch", foot=1.6, rise=None, fire=True, over=1.1, out=.9):
    """A tower of logs with a fighting room that stands out over it. Gives the height of its tip."""
    slot = [("S", -.45, .45, high * .52, high * .52 + 1.1), ("E", -.45, .45, high * .60, high * .60 + 1.1), ("W", -.45, .45, high * .60, high * .60 + 1.1), ("N", -.45, .45, high * .52, high * .52 + 1.1)]
    s.use("fixed", STONE), s.block(-w - .3, w + .3, -w - .3, w + .3, -1.2, foot, "drywall", "TNESW", taper=.05)
    logwork(s, -w, w, -w, w, foot, high, openings=slot + [("S", -.95, .95, foot, foot + 2.6)], r=.34)
    s.use("fixed", (.46, .33, .22)), s.block(-.95, .95, -w - .08, -w + .1, foot, foot + 2.6, "planks", "TSEW")
    a = w + out
    s.use("fixed", PALE), s.block(-a, a, -a, a, high - .02, high + .2, "planks", "TBNESW")
    if s.detail < 2:
        s.use("fixed", TIMBER)
        for x in (-w * .75, 0, w * .75):
            for k in (-1, 1):
                s.bar(vec(x, k * (w + .1), high - 1.5), vec(x, k * a, high), .24, .24), s.bar(vec(k * (w + .1), x, high - 1.5), vec(k * a, x, high), .24, .24)
    t_ = high + .2
    for p, q in g.rim(-a + .12, a - .12, -a + .12, a - .12).values():
        t.palisade(s, p, q, 1.5, .19, TIMBER, sharp=False, rails=False, z=t_, wild=.03)
    for x in (-a + .3, a - .3):
        for y in (-a + .3, a - .3):
            s.use("fixed", TIMBER), s.pole(vec(x, y, t_), vec(x, y, t_ + room + .1), .22, .19, "bark", 6)
    rise = rise if rise is not None else a * 1.15
    s.use("fixed", MOSS if roof == "turf" else st.roof_tint), s.gable_roof(-a + .3, a - .3, -a + .3, a - .3, t_ + room, rise, "y", roof, over, .9, "planks", PALE, TIMBER)
    if roof == "thatch":
        riders(s, (0, -a + .8, t_ + room + rise), (0, a - .8, t_ + room + rise), a - .3, rise)
    for y, turn in ((-a - .3, 0), (a + .3, 180)):
        dragon(s, (0, y, t_ + room + rise + .3), turn, .9)
    return t_ + room + rise


def defense_tower(s, st):
    yard(s, 4.9, 4.9)
    top = log_tower(s, st, 3.2, 9.6, 3.0, out=.8)
    drape(s, -2.0, -3.75, 8.6, w=1.2, h=3.2, emblem=st.emblem), drape(s, 2.0, -3.75, 8.6, w=1.2, h=3.2, emblem=st.emblem)
    shields_on(s, st, [(-1.9, -4.2, 10.7, 0), (0, -4.2, 10.7, 0), (1.9, -4.2, 10.7, 0)], .8)
    if s.detail < 2:
        with s.at(-4.2, -4.0, 0, .1): t.firewood(s, 1.0, 4)
        with s.at(4.2, -3.8, 0, .1): t.barrel(s)
        greenery(s, 4.4, 2.4, 1.0, 24, .2, greens=GREENS)
    with s.at(0, -4.2, 0, .1, .9): t.bench(s, 1.4, TIMBER)
    colours(s, st, 0, 1.0, top - .4, 4.6, (3.0, 1.8), garrison=(3.4, 3.4, 9.8, 8.4))


def sentry(s, st):
    yard(s, 4.6, 4.1)
    g.framework(s, -2.7, 2.7, -2.5, 2.5, 0, 8.0, TIMBER, .28, .07, True, 2)
    a, b = 2.7, 2.5
    s.use("fixed", PALE), s.block(-a - .3, a + .3, -b - .3, b + .3, 7.9, 8.12, "planks", "TBNESW")
    for p, q in g.rim(-a - .15, a + .15, -b - .15, b + .15).values():
        t.palisade(s, p, q, 1.35, .17, TIMBER, sharp=False, rails=False, z=8.1, wild=.03)
    for x in (-a, a):
        for y in (-b, b):
            s.use("fixed", TIMBER), s.pole(vec(x, y, 8.1), vec(x, y, 11.6), .16, .14, "bark", 6)
    s.use("fixed", MOSS), s.gable_roof(-a, a, -b, b, 11.6, 2.8, "x", "turf", .9, .7, "planks", PALE, TIMBER)
    for x, turn in ((a + .9, 90), (-a - .9, -90)):
        horns(s, (x, 0, 14.8), turn, .8, TIMBER)
    with s.here(1.3, -3.0, 0, 0, 1.5): t.ladder(s, 5.4, .7)
    drape(s, -1.0, -b - .5, 7.9, w=1.4, h=2.8, emblem=st.emblem), shields_on(s, st, [(-1.2, -b - .42, 8.9, 0), (1.2, -b - .42, 8.9, 0)], .7)
    if s.detail < 2:
        with s.at(-3.6, -2.8, 0, .1): t.firewood(s, 1.0, 4)
        greenery(s, 3.9, 2.4, .9, 22, .2, greens=GREENS)
    colours(s, st, 0, 0, 14.2, 4.2, (2.6, 1.6), garrison=(-a, b, 8, 7.4))


# At the water ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def longboat(s, length=11.0, wide=1.9, tint=(.46, .34, .24), oars=True):
    """A boat with double stems at both ends, as it was found in the moor of Hjortspring."""
    t.boat(s, length, wide, tint, "player", oars=oars, swim=False)
    s.use("fixed", shade_of(tint, .85))
    for k in (-1, 1):
        s.sweep([vec(0, k * length * .36, .10), vec(0, k * length * .50, .15), vec(0, k * length * .60, .75), vec(0, k * length * .61, 1.7)], [.12, .11, .09, .05], "wood", s.segments(6, 5, 4))


def dock(s, st):
    z = 1.5
    s.use("fixed", (.50, .43, .34)), s.block(-10.6, 10.6, 1.0, 10.8, -5.0, z, "earth", cap_strip="gravel", bevel=.2)
    s.use("fixed", TIMBER)
    n = 26 if s.detail == 0 else 14 if s.detail == 1 else 8
    for i in range(n):
        x = -10.5 + 21 * i / (n - 1)
        if not -4.4 < x < 3.0:
            s.pole(vec(x, .8, -5), vec(x, .8, z + s.chance(0, .4)), .34, .31, "bark", s.segments(6, 5, 4))
    s.use("fixed", (.56, .49, .39)), s.poly([vec(-4.4, -3.4, -1.0), vec(3.0, -3.4, -1.0), vec(3.0, 1.2, z + .03), vec(-4.4, 1.2, z + .03)], "gravel")
    with s.here(0, 0, z):
        with s.here(-.7, 6.0):                       # ship shed open to the water
            a, b = 4.0, 4.8
            for y in (-b, -b / 3, b / 3, b):
                for x in (-a, a):
                    s.use("fixed", TIMBER), s.pole(vec(x, y, -.4), vec(x, y, 2.4), .26, .22, "bark", 7)
                    if s.detail < 2:
                        s.pole(vec(x * 1.28, y, -.3), vec(x, y, 2.2), .15, .12, "bark", 5)
            s.use("fixed", WATTLE), s.wall((-a, b), (-a, -b), -.1, 2.4, "wicker"), s.wall((a, -b), (a, b), -.1, 2.4, "wicker"), s.wall((a, b), (-a, b), -.1, 2.4, "wicker"), s.wall((-a + .08, -b), (-a + .08, b), -.1, 2.4, "wicker"), s.wall((a - .08, b), (a - .08, -b), -.1, 2.4, "wicker")
            s.use("fixed", st.roof_tint), s.gable_roof(-a, a, -b, b, 2.4, 4.9, "y", "thatch", 1.2, .9, "planks", PALE, TIMBER)
            riders(s, (0, -b + .5, 7.3), (0, b - .5, 7.3), a, 4.9), dragon(s, (0, -b - .5, 7.6), 0, 1.1), dragon(s, (0, b + .5, 7.6), 180, 1.1)
            with s.here(0, -1.8, .12): longboat(s, 8.6, 1.9, oars=False)
        hall(s, STAVES, 5.4, 10.0, 3.6, 10.0, 2.4, None, "y", S=[door(st, 0, 1.7, 2.2, steps=0)], W=[pane(st, 0, 1.2, .7, .7)], kind="turf", tint=MOSS, props=False, k=.8, base=False)
    big.pier(s, 4.2, 7.4, -10.6, 1.0, z, PALE), big.pier(s, 7.4, 10.2, -10.4, -7.8, z, PALE)
    with s.here(2.0, -6.2, .12, 3, 1.1): longboat(s, 7.6, 1.7, (.42, .31, .22))
    with s.here(-7.0, -4.2, .12, -6, 1.25): t.boat(s, 4.8, 1.5, (.50, .37, .25), YELLOW)
    if s.detail < 2:
        with s.at(-8.4, 3.4, 0, z): t.fish_rack(s, 2.4, 1.7)
        with s.at(-8.4, 6.4, 0, z): t.fish_rack(s, 2.4, 1.7)
        with s.at(5.4, -3.4, 0, z): t.crate(s, content="fish")
        with s.at(6.6, -6.0, 0, z): t.basket(s, content="fish")
        with s.at(9.4, -9.0, 0, z): t.net(s, 1.6, 1.1)
        with s.at(4.6, -10.0, 0, z): t.bollard(s)
        with s.at(9.6, 1.8, 0, z): t.barrel(s)
        with s.at(-6.8, 9.6, 0, z): t.firewood(s, 1.8, 5)
    s.flag(vec(4.6, -10.2, z), 7.4, (1.6, 3.2), 0, hang=True, emblem=st.emblem, r=.11)
    colours(s, st, -10.0, 10.0, z, 9.6, (2.8, 1.7), garrison=(10.2, 10.4, z, 9.2))


# Camps on wheels ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def hide_tent(s, x, y, turn=0.0, r=2.2, h=3.6, tint=(.66, .50, .35)):
    """A cone of poles with hides sewn over it."""
    with s.here(x, y, 0, turn):
        n = s.segments(14, 9, 6)
        s.use("fixed", tint), s.lathe(vec(0, 0, 0), [(r, -.1), (r * .56, h * .46), (r * .12, h * .92)], "hide", n)
        s.use("fixed", TIMBER)
        for i in range(7 if s.detail == 0 else 4 if s.detail == 1 else 0):
            a = i * 2 * math.pi / (7 if s.detail == 0 else 4)
            s.pole(vec(math.cos(a) * r * .14, math.sin(a) * r * .14, h * .86), vec(-math.cos(a) * r * .20, -math.sin(a) * r * .20, h * 1.18), .06, .05, "bark", 4)
        s.use("fixed", (.13, .10, .08)), s.poly([vec(-.55, -r * .97, .0), vec(.55, -r * .97, .0), vec(.10, -r * .56, h * .46), vec(-.10, -r * .56, h * .46)], "dark")
        s.use("player"), s.lathe(vec(0, 0, 0), [(r * .585 + .02, h * .44), (r * .50 + .02, h * .52)], "linen", n)


def wagon_camp(s, st, strong=False):
    """The wagons of a wandering people, drawn into a ring."""
    n = s.segments(34, 20, 12)
    s.use("fixed", (.58, .49, .36)), s.lathe(vec(0, 0, 0), [(19.6, -.8), (19.2, .08), (.02, .14)], "earth", n)
    m = 12
    r = 14.8 if strong else 16.0
    for i in range(m):
        a = math.radians(-90 + 26 + 308 * i / (m - 1))
        with s.here(math.cos(a) * r, math.sin(a) * r, .08, math.degrees(a)): wagon(s, ("player" if i % 3 == 1 else True) if i % 4 != 3 else False)
        if not strong and i < m - 1 and s.detail < 2:  # shields and chains between them
            b = a + math.radians(154 / (m - 1))
            t.fence(s, vec(math.cos(b - .10) * r, math.sin(b - .10) * r, 0), vec(math.cos(b + .10) * r, math.sin(b + .10) * r, 0), 1.9, WATTLE, wicker=True)
    if strong:
        k = 26 if s.detail == 0 else 18 if s.detail == 1 else 12
        ring = [math.radians(-90 + 11 + 338 * i / k) for i in range(k + 1)]
        for a, b in zip(ring, ring[1:]):
            t.palisade(s, (math.cos(a) * 18.6, math.sin(a) * 18.6), (math.cos(b) * 18.6, math.sin(b) * 18.6), 4.0, .26, TIMBER)
            p, q = [vec(math.cos(u) * 19.8, math.sin(u) * 19.8, -.3) for u in (a, b)], [vec(math.cos(u) * 18.8, math.sin(u) * 18.8, 1.5) for u in (a, b)]
            s.use("fixed", (.47, .55, .30)), s.quad(p[0], p[1], q[1], q[0], "turf")
        for k in (-1, 1):                            # towers beside the gate
            with s.here(k * 5.0, -17.4):
                g.framework(s, -1.5, 1.5, -1.5, 1.5, 0, 6.4, TIMBER, .22, .05, True, 2)
                s.use("fixed", PALE), s.block(-1.7, 1.7, -1.7, 1.7, 6.3, 6.5, "planks", "TBNESW")
                for p, q in g.rim(-1.6, 1.6, -1.6, 1.6).values():
                    t.palisade(s, p, q, 1.3, .16, TIMBER, sharp=False, rails=False, z=6.5, wild=.03)
                for x in (-1.5, 1.5):
                    for y in (-1.5, 1.5):
                        s.use("fixed", TIMBER), s.pole(vec(x, y, 6.5), vec(x, y, 9.4), .13, .12, "bark", 5)
                s.use("fixed", REED), s.hip_roof(-1.5, 1.5, -1.5, 1.5, 9.4, 1.9, "thatch", .7, wood=TIMBER, thick=.36), drape(s, 0, -1.85, 6.3, w=1.4, h=2.6, emblem=st.emblem)
    with s.here(0, -18.4 if strong else -17.4): gate_posts(s, st, 0, 3.0, 6.0, 3)
    hall(s, st, -4.6, 4.6, 3.6, 9.4, 2.6, None, "x", S=[door(st, 0, 2.0, 2.4, steps=0), pane(st, -3.0, 1.2, .7, .7), pane(st, 3.0, 1.2, .7, .7)], N=panes(st, 2, 4, 1.2, .7, .7), short=1.9, oak=True)
    for x, y, turn in ((-9.0, 4.2, 50), (9.0, 4.2, -50), (-9.4, -2.6, 90), (9.4, -2.6, -90), (-5.6, 10.8 if not strong else 11.2, 160), (6.0, 11.0, 200)):
        hide_tent(s, x, y, turn, 2.0 + .1 * (x > 0), 3.6, shade_of((.66, .50, .35), .85 + .05 * (abs(x) % 5)))
    feast(s, 0, -4.0), totem(s, -3.6, -.4, 6.6, 0, (YELLOW, MADDER, CHALK)), boar(s, 3.6, -.4, .1, 5.0, -20)
    with s.at(-5.4, -8.6, 30, .1): t.spear_rack(s, 2.6, 8, 3, (21, 23, 20), TIMBER, True)
    with s.at(5.4, -8.4, 0, .1): t.anvil(s)
    if s.detail < 2:
        with s.at(7.0, -8.0, 0, .1): t.barrel(s, open_="water")
        with s.at(-2.4, -10.2, 0, .1): t.dummy(s)
        with s.at(8.0, -10.2, 0, .1): t.firewood(s, 1.8, 5)
        with s.at(-8.0, .8, 0, .1): t.sacks(s, 4)
        with s.at(7.4, .8, 0, .1): t.hay(s, 1.5, 1.0, .7)
    skin_rack(s, -6.2, 1.4, 30), skin_rack(s, 5.8, 1.6, -26, tint=(.44, .34, .27))
    colours(s, st, -6.0, 8.0, 0, 12.0, (3.4, 2.0), garrison=(6.0, 8.0, 0, 11.6))


# What is holy ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def irminsul(s, high=6.0, base=True, gold=True):
    """The pillar that carries the world, with two curved arms."""
    k = high / 6
    n = s.segments(14, 9, 6)
    if base:
        s.use("fixed", STONE), s.lathe(vec(0, 0, 0), [(1.7 * k, -.4), (1.6 * k, .35 * k), (1.1 * k, .5 * k), (1.0 * k, .9 * k), (.5 * k, .95 * k)], "drywall", n)
    s.use("fixed", DARK), s.lathe(vec(0, 0, .5 * k), [(.62 * k, 0), (.52 * k, .5 * k), (.42 * k, 2.4 * k), (.38 * k, 4.2 * k), (.55 * k, 4.7 * k), (.62 * k, 5.0 * k), (.30 * k, 5.2 * k), (.02, 5.25 * k)], "wood", n)
    for i, c in enumerate((MADDER, YELLOW, CHALK, MADDER)):
        s.use("fixed", c), s.lathe(vec(0, 0, (1.3 + .85 * i) * k), [((.50 - .03 * i) * k, 0), ((.55 - .03 * i) * k, .05 * k), ((.55 - .03 * i) * k, .38 * k), ((.50 - .03 * i) * k, .43 * k)], ("zigzag", "knots", "triangles", "zigzag")[i] if s.detail < 2 else "wood", n)
    s.use("fixed", GOLD if gold else PALE)
    for q in (-1, 1):                                # arms like the wings of a palm
        s.sweep([vec(0, 0, 4.7 * k), vec(q * .8 * k, 0, 5.35 * k), vec(q * 1.7 * k, 0, 5.6 * k), vec(q * 2.4 * k, 0, 5.2 * k), vec(q * 2.5 * k, 0, 4.6 * k), vec(q * 2.1 * k, 0, 4.45 * k), vec(q * 2.0 * k, 0, 4.8 * k)], [.30 * k, .30 * k, .25 * k, .20 * k, .15 * k, .11 * k, .05 * k], "bronze" if gold else "wood", s.segments(8, 6, 4))
    if s.detail < 2:
        with s.here(0, -.6 * k, 5.35 * k): sun(s, .62 * k)


def cult_statue(s, st, variant=0):
    g.disc(s, 2.9, "turf", (.48, .56, .31), .10)
    if variant:
        irminsul(s, 6.0)
    else:
        totem(s, 0, 0, 7.0, 0, (YELLOW, MADDER, CHALK))
        for q in (-1, 1):
            s.use("fixed", DARK), s.sweep([vec(q * .3, 0, 4.4), vec(q * .9, -.1, 4.0), vec(q * .75, -.55, 3.3)], [.16, .15, .12], "wood", 6)
        s.use("fixed", IRON), s.pole(vec(.8, -.6, 1.2), vec(.8, -.6, 5.4), .06, .06, "wood", 5), s.lathe(vec(.8, -.6, 5.3), [(.05, 0), (.17, .15), (.02, .8)], "iron", 5)
    for i in range(7 if s.detail < 2 else 4):
        a = 2 * math.pi * (i + .5) / (7 if s.detail < 2 else 4)
        s.use("fixed", STONE), s.ball(vec(math.cos(a) * 2.4, math.sin(a) * 2.4, .1), .42, "rock", .2, 7)
    if s.detail < 2:
        s.use("fixed", CHALK), s.ball(vec(-.5, -1.7, .28), .20, "stone", 0, 7), s.ball(vec(.6, -1.8, .28), .20, "stone", 0, 7)
        with s.at(0, -2.2, 0, .1, .7): t.vases(s, 2, .8, .2, forms=("jar",), painted=0)
        greenery(s, 2.0, 1.6, .8, 20, .3, greens=GREENS)
    shields_on(s, st, [(-.0, -.62, 1.4, 0)], .55)


def two_tier(s, st, x0, x1, y0, y1, h=2.8, high=3.2, axis="y", aisle=2.0, z=0.0, S=(), E=(), N=(), W=(), k=1.2, tint=None, skirt=.62):
    """A hall whose middle rises above a low aisle: two roofs, one over the other. Gives the height of the ridge."""
    tint = tint or st.roof_tint
    mass(s, st, x0, x1, y0, y1, h, z, roof=None, S=S, E=E, N=N, W=W)
    if s.detail < 2:
        s.use("fixed", st.wood)
        for (a, b) in g.rim(x0, x1, y0, y1).values():
            m = max(1, round(math.dist(a, b) / 3.0))
            for i in range(m):
                p = vec(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m, z)
                s.pole(p - Z * .5, p + Z * h, .24, .21, "bark", 6)
    half = min(x1 - x0, y1 - y0) / 2
    up = half * 1.05
    s.use("fixed", tint), s.hip_roof(x0, x1, y0, y1, z + h, up, "shingles" if tint != st.roof_tint else "thatch", 1.1, wood=TIMBER, crown=(aisle + 1.1) / (half + 1.1))
    a0, a1, b0, b1 = x0 + aisle, x1 - aisle, y0 + aisle, y1 - aisle
    base = z + h
    mass(s, st, a0, a1, b0, b1, high, base, roof=None, base=False, S=panes(st, 2, (a1 - a0) * .5, high - 1.1, .7, .7), N=panes(st, 2, (a1 - a0) * .5, high - 1.1, .7, .7), E=panes(st, max(2, round((b1 - b0) / 3)), (b1 - b0) * .7, high - 1.1, .7, .7), W=panes(st, max(2, round((b1 - b0) / 3)), (b1 - b0) * .7, high - 1.1, .7, .7))
    inner = min(a1 - a0, b1 - b0) / 2
    rise = inner * 1.3
    s.use("fixed", tint), s.gable_roof(a0, a1, b0, b1, base + high, rise, axis, "shingles" if tint != st.roof_tint else "thatch", 1.0, 1.0, "planks", (.58, .43, .29), TIMBER)
    top = base + high + rise
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for x, y, turn in ((cx, b0 - .6, 0), (cx, b1 + .6, 180)) if axis == "y" else ((a1 + .6, cy, 90), (a0 - .6, cy, -90)):
        dragon(s, (x, y, top + .3), turn, k)
        d = math.radians(turn)
        if s.detail < 2:
            with s.here(x - math.sin(d) * .72, y + math.cos(d) * .72, base + high + rise * .36, turn): sun(s, inner * .24)
    return top


def temple(s, st):
    """The holy grove: a hall with two roofs, a moor pond for offerings, the pillar of the world."""
    floor(s, -14.8, 14.8, -11.8, 11.8, "turf", (.45, .54, .31))
    s.use("fixed", (.52, .43, .32)), s.poly([vec(-3.6, -11.6, .14), vec(3.0, -11.6, .14), vec(2.0, -1.0, .14), vec(-7.6, -1.0, .14)], "earth")
    shingle = STAVES.but(emblem=st.emblem)
    two_tier(s, shingle, -10.4, -.8, .2, 10.8, 2.9, 2.6, "y", 2.1, S=[door(st, 0, 2.2, 2.6, steps=0), pane(st, -3.2, 1.4, .7, .7), pane(st, 3.2, 1.4, .7, .7)], E=panes(st, 3, 6, 1.4, .7, .7), W=panes(st, 3, 6, 1.4, .7, .7), N=panes(st, 2, 4, 1.4, .7, .7), tint=(.44, .36, .28))
    with s.here(-5.6, -1.4):                         # porch
        for k in (-1, 1):
            s.use("fixed", TIMBER), s.pole(vec(k * 1.8, -1.0, -.4), vec(k * 1.8, -1.0, 2.9), .26, .23, "bark", 7), s.use("fixed", MADDER), s.lathe(vec(k * 1.8, -1.0, 1.4), [(.27, 0), (.31, .05), (.31, .4), (.27, .45)], "wood", 8)
        s.use("fixed", (.44, .36, .28)), s.gable_roof(-2.0, 2.0, -1.4, 1.8, 2.9, 2.3, "y", "shingles", .6, .6, "planks", PALE, TIMBER, gables=(True, False)), dragon(s, (0, -1.9, 5.4), 0, .85)
    with s.here(7.6, 3.4):                           # pond with a foot bridge and offerings
        n = s.segments(22, 14, 8)
        wob = [s.chance(.88, 1.1) for _ in range(n)]
        shape = lambda i, a: wob[int(round(a / (2 * math.pi) * n)) % n]
        s.use("fixed", (.36, .33, .24)), s.lathe(vec(0, 0, 0), [(5.6, .06), (5.2, .30), (4.7, .22)], "moss", n, shape=shape), s.use("fixed", (.10, .20, .18)), s.lathe(vec(0, 0, 0), [(4.9, .16), (.02, .17)], "water", n, shape=shape)
        s.use("fixed", PALE), s.block(-.7, .7, -6.2, -.6, .5, .7, "planks", "TBNESW")
        for y in (-4.6, -2.8, -.9):
            for x in (-.75, .75):
                s.use("fixed", TIMBER), s.pole(vec(x, y, -.4), vec(x, y, 1.3 if y > -1 else .8), .12, .10, "bark", 5)
        if s.detail < 2:
            for x, y, turn in ((-2.2, -1.4, 20), (2.4, .6, -40), (-.6, 2.4, 70)):
                with s.here(x, y, .22, turn), s.here(0, 0, 0, 0, 1.3): s.use("fixed", (.62, .60, .56)), s.bar(vec(-.7, 0, .02), vec(.7, 0, .02), .10, .04, "iron")
            for i in range(9):                       # reeds
                a = i * .7 + .4
                greenery(s, math.cos(a) * 4.9, math.sin(a) * 4.9, 1.0, 14, 0, .3, greens=((.42, .54, .24), (.52, .62, .28), (.36, .46, .20)))
    with s.here(2.6, -5.6): irminsul(s, 7.4)
    for i, (x, y) in enumerate(((-9.8, -4.2), (-12.6, -2.6), (-8.6, -8.4), (8.4, -7.6), (11.8, -5.8))):
        menhir(s, x, y, 3.0 + (i % 3) * .5, 1.2, (i * 37) % 60 - 30, sign=0 if i % 2 == 0 else None)
    oak_tree(s, -12.8, 7.8, 9.4, 3.2, greens=DARK_GREENS), oak_tree(s, 12.4, 9.2, 9.0, 2.9), oak_tree(s, 12.6, -9.6, 8.0, 2.6, greens=DARK_GREENS), birch(s, 1.4, 10.4, 6.8), birch(s, -13.2, -8.6, 6.2)
    with s.here(-1.6, -6.8, .1):                      # altar with skulls of horses
        s.use("fixed", (.60, .60, .56)), s.block(-1.3, 1.3, -.7, .7, -.2, 1.0, "rock_layer", bevel=.08), s.use("fixed", CHALK)
        if s.detail < 2:
            for q in (-.7, .1):
                s.sweep([vec(q, .2, 1.18), vec(q, -.25, 1.22), vec(q, -.62, 1.10)], [.18, .15, .08], "stone", 6)
    for q in (-1, 1):
        totem(s, -5.6 + q * 3.6, -4.0, 5.2, 0, (YELLOW, MADDER, CHALK))
        with s.at(-1.6 + q * 2.2, -8.6, 0, .1): t.brazier(s, tint=(.36, .34, .33))
        drape(s, -5.6 + q * 3.2, -.1, 2.8, w=1.0, h=1.8, emblem=st.emblem)
    if s.detail < 2:
        for x, y in ((-13.8, 2.0), (13.8, -1.4), (5.0, -10.6), (-4.8, -10.8)):
            greenery(s, x, y, 1.1, 26, .3, greens=GREENS)
    colours(s, st, -11.6, 11.2, 0, 11.8, (3.0, 1.8), garrison=(.4, 11.2, 0, 11.4))


# The seats of power --------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def great_hall(s, st):
    """The hall where the king drinks with his followers."""
    yard(s, 8.3, 11.8)
    style = STAVES.but(emblem=st.emblem)
    two_tier(s, style, -7.0, 7.0, -6.6, 11.0, 3.0, 2.8, "y", 2.4, S=[door(st, 0, 2.6, 2.8, steps=0), pane(st, -4.6, 1.4, .8, .8), pane(st, 4.6, 1.4, .8, .8)], E=panes(st, 5, 13, 1.4, .8, .8), W=panes(st, 5, 13, 1.4, .8, .8), N=panes(st, 3, 8, 1.4, .8, .8), k=1.5)
    with s.here(0, -7.6):
        for k in (-1, 1):
            s.use("fixed", TIMBER), s.pole(vec(k * 2.4, -1.6, -.4), vec(k * 2.4, -1.6, 3.2), .34, .30, "bark", 8)
            for i, c in enumerate((MADDER, YELLOW)):
                s.use("fixed", c), s.lathe(vec(k * 2.4, -1.6, .9 + i * 1.0), [(.35, 0), (.40, .06), (.40, .5), (.35, .56)], "zigzag" if s.detail < 2 else "wood", 9)
        s.use("fixed", st.roof_tint), s.gable_roof(-2.8, 2.8, -2.2, 2.4, 3.2, 3.2, "y", "thatch", .8, .8, "planks", PALE, TIMBER, gables=(True, False)), dragon(s, (0, -2.8, 6.8), 0, 1.2)
        with s.here(0, -2.26, 4.4): sun(s, .7)
    for q in (-1, 1):
        shields_on(s, st, [(q * 3.4, -6.9, 1.7, 0), (q * 6.0, -6.9, 1.7, 0)], .8)
        totem(s, q * 5.2, -10.2, 5.6, 0, (YELLOW, MADDER, CHALK))
        with s.at(q * 3.6, -10.8, 0, .1): t.brazier(s, tint=(.36, .34, .33))
    if s.detail < 2:
        with s.at(-7.4, -8.4, 90, .1): t.barrel(s)
        with s.at(7.4, -8.6, 0, .1): t.barrel(s, lying=True)
        with s.at(7.6, -7.2, 0, .1): t.barrel(s)
        greenery(s, -7.8, 11.2, 1.0, 24, .2, greens=GREENS)
    drape(s, -1.95, -6.95, 2.9, w=.8, h=1.7, emblem=st.emblem), drape(s, 1.95, -6.95, 2.9, w=.8, h=1.7, emblem=st.emblem)
    colours(s, st, -7.8, 7.0, 0, 13.6, (3.4, 2.0), garrison=(7.8, 7.0, 0, 13.2))


def centre(s, st):
    """The hall of the king on a low mound, smaller halls beside it, the ring of the assembly in front."""
    floor(s, -16.3, 16.3, -14.3, 14.3, "earth", (.60, .50, .37))
    style = STAVES.but(emblem=st.emblem)
    s.use("fixed", (.47, .55, .31)), s.block(-11.2, 11.2, 1.6, 14.0, -.6, 1.1, "turf", "TNESW", taper=.05), s.use("fixed", (.66, .63, .57)), s.steps(-2.4, 2.4, -.2, 1.6, 0, 1.1, "S", "rubble", cheeks=.5, n=4)
    top = two_tier(s, style, -9.6, 9.6, 3.0, 13.2, 3.2, 3.0, "x", 2.5, 1.1, S=[door(st, 0, 2.6, 2.9, steps=0)] + [pane(st, x, 1.5, .8, .8) for x in (-7.6, -5.2, 5.2, 7.6)], N=panes(st, 6, 15, 1.5, .8, .8), E=panes(st, 3, 6, 1.5, .8, .8), W=panes(st, 3, 6, 1.5, .8, .8), k=1.6)
    with s.here(0, 2.4, 1.1):
        for k in (-1, 1):
            s.use("fixed", TIMBER), s.pole(vec(k * 2.6, -.4, -.4), vec(k * 2.6, -.4, 3.8), .34, .30, "bark", 8)
            for i, c in enumerate((MADDER, YELLOW)):
                s.use("fixed", c), s.lathe(vec(k * 2.6, -.4, 1.0 + i * 1.1), [(.35, 0), (.40, .06), (.40, .5), (.35, .56)], "zigzag" if s.detail < 2 else "wood", 9)
        s.use("fixed", st.roof_tint), s.gable_roof(-3.0, 3.0, -.9, 4.4, 3.8, 3.7, "y", "thatch", .8, .8, "planks", PALE, TIMBER, gables=(True, False)), dragon(s, (0, -1.5, 7.9), 0, 1.3)
        with s.here(0, -.98, 5.2): sun(s, .8)
    hall(s, st, -15.4, -10.2, -11.6, .0, 2.5, None, "y", S=[pane(st, 0, 1.2, .7, .7)], E=[door(st, 0, 1.8, 2.3, steps=0), pane(st, -3.4, 1.2, .7, .7), pane(st, 3.4, 1.2, .7, .7)], W=panes(st, 3, 7, 1.2, .7, .7), oak=True, props=False)
    hall(s, STAVES, 10.2, 15.4, -11.6, .0, 2.5, None, "y", S=[pane(st, 0, 1.2, .7, .7)], W=[door(st, 0, 1.8, 2.3, steps=0), pane(st, -3.4, 1.2, .7, .7), pane(st, 3.4, 1.2, .7, .7)], E=panes(st, 3, 7, 1.2, .7, .7), kind="turf", tint=MOSS, props=False)
    for i in range(11 if s.detail < 2 else 6):        # the assembly
        a = math.radians(-90 + 34 + 292 * i / (10 if s.detail < 2 else 5))
        menhir(s, math.cos(a) * 5.8, -7.0 + math.sin(a) * 4.8, 1.7 + .4 * (i % 2), 1.0, math.degrees(a) - 90, sign=0 if i % 3 == 0 else None)
    feast(s, 0, -7.0)
    for q in (-1, 1):
        totem(s, q * 4.0, -.8, 6.4, 0, (YELLOW, MADDER, CHALK)), boar(s, q * 7.4, -.8, .1, 5.0, 24 * q)
        shields_on(s, st, [(q * 3.6, 2.7, 2.9, 0), (q * 6.4, 2.7, 2.9, 0), (q * 9.0, 2.7, 2.9, 0)], .85)
        with s.at(q * 3.4, -12.8, 0, .1): t.brazier(s, tint=(.36, .34, .33))
        drape(s, q * 1.95, 2.72, 4.1, w=.9, h=1.9, emblem=st.emblem)
        carnyx(s, q * 5.6, .6, .1, 16 * q)
        s.flag(vec(q * 6.0, -13.6, 0), 8.6, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12)
        greenery(s, q * 15.6, 13.6, 1.2, 28, .2, greens=GREENS)
    oak_tree(s, -13.8, 9.2, 8.8, 2.4), oak_tree(s, 13.8, 9.2, 8.6, 2.4, greens=DARK_GREENS)
    if s.detail < 2:
        with s.at(-9.0, -11.6, 0, .1): t.firewood(s, 1.8, 5)
        with s.at(8.8, -11.6, 0, .1): t.barrel(s)
        with s.at(8.8, -10.0, 0, .1): t.barrel(s, open_="water")
        with s.at(-8.8, -3.0, 90, .1): t.spear_rack(s, 2.2, 7, 3, (21, 23, 20), TIMBER, True)
        with s.at(8.6, -4.0, -90, .1): t.sacks(s, 5)
    skin_rack(s, 9.0, -7.0, 70), skin_rack(s, -8.8, -7.4, -80, tint=(.44, .34, .27))
    colours(s, st, 0, 8.1, top - .4, 5.0, (4.0, 2.4), garrison=(11.0, 13.6, 0, 13.4))


def fortress(s, st):
    """A bank of turf with a palisade, towers of logs, the hall of the war leader."""
    yard(s, 14.9, 14.9)
    walk = 5.4
    for turn in (90, 180, 270):
        with s.here(0, 0, 0, turn), s.here(0, -11.4): palisaded(s, st, 22.0, walk, 0, deep=1.6, high=2.2, bank_=2.6)
    for q in (-1, 1):
        with s.here(q * 7.0, -11.4): palisaded(s, st, 7.4, walk, 1, deep=1.6, high=2.2, bank_=2.6)
    for i, (x, y) in enumerate(((-11.6, -11.6), (11.6, -11.6), (11.6, 11.6), (-11.6, 11.6))):
        with s.here(x, y): top = log_tower(s, st, 2.3, 7.4, 2.5, foot=1.2, out=.6, over=.8)
        with s.here(x, y):
            if i < 2:
                drape(s, 0, -2.85, 6.8, w=1.5, h=3.2, emblem=st.emblem), colours(s, st, 0, 0, top - .3, 3.6, (3.0, 1.8))
    for q in (-1, 1):                                # gate
        s.use("fixed", TIMBER)
        for y in (-13.4, -9.6):
            s.pole(vec(q * 3.0, y, -.8), vec(q * 3.0, y, 9.6), .40, .34, "bark", s.segments(9, 6, 4))
    s.use("fixed", PALE), s.block(-3.4, 3.4, -13.8, -9.2, walk + .5, walk + .75, "planks", "TBNESW"), t.palisade(s, (-3.2, -13.7), (3.2, -13.7), 1.9, .20, TIMBER, z=walk + .7, rails=False)
    s.use("fixed", st.roof_tint), s.gable_roof(-3.2, 3.2, -13.4, -9.6, 9.6, 3.4, "y", "thatch", .9, .9, "planks", PALE, TIMBER), dragon(s, (0, -14.2, 13.3), 0, 1.2), dragon(s, (0, -8.8, 13.3), 180, 1.2)
    g.leaves_of_gate(s, -2.7, 2.7, -12.4, .1, walk + .4, "planks", (.50, .36, .24)), shields_on(s, st, [(x, -14.0, walk + 1.5, 0) for x in (-2, 0, 2)], .85)
    style = STAVES.but(emblem=st.emblem)
    top = two_tier(s, style, -6.6, 6.6, -.4, 8.4, 3.0, 2.6, "x", 2.2, S=[door(st, 0, 2.4, 2.7, steps=0), pane(st, -4.4, 1.4, .8, .8), pane(st, 4.4, 1.4, .8, .8)], N=panes(st, 4, 9, 1.4, .8, .8), k=1.4)
    pit_house(s, st, -6.6, -5.2, 4.0, 3.0, 20), pit_house(s, st, 6.6, -5.2, 4.0, 3.0, 160)
    feast(s, 0, -4.6)
    for q in (-1, 1):
        totem(s, q * 2.8, -2.2, 5.4, 0, (YELLOW, MADDER, CHALK)), shields_on(s, st, [(q * 2.4, -.7, 1.8, 0)], .8)
        drape(s, q * 5.6, -.7, 2.9, w=.9, h=1.7, emblem=st.emblem)
    if s.detail < 2:
        with s.at(-8.2, .6, 90, .1): t.spear_rack(s, 2.2, 7, 3, (21, 23, 20), TIMBER, True)
        with s.at(8.2, .8, -90, .1): t.spear_rack(s, 2.2, 7, 3, (23, 21, 20), TIMBER, True)
        with s.at(8.4, 6.0, 0, .1): t.firewood(s, 1.4, 5)
        with s.at(-8.4, 5.8, 0, .1): t.barrel(s)
    colours(s, st, 0, 4.0, top - .4, 5.0, (4.0, 2.4), garrison=(8.4, 8.4, 0, 12.6))


# Walls ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def palisaded(s, st, long, walk=9.5, flags=1, deep=2.4, high=2.4, bank_=4.4, x=0.0, ends=True, foot=True):
    """A palisade of trunks on a bank of turf, behind it a walk of planks on posts."""
    with s.here(x):
        a, b = -long / 2, long / 2
        if foot:
            bank(s, long, -deep - .2, deep - .4, bank_, ends=ends)
        t.palisade(s, (a, -deep), (b, -deep), walk + high - bank_ + .8, .30, TIMBER, z=bank_ - .8, rails=False, wild=.30)
        s.use("fixed", shade_of(TIMBER, .9))
        for v in (bank_ + (walk - bank_) * .35, walk - .6):
            s.pole(vec(a, -deep - .30, v), vec(b, -deep - .30, v), .17, .17, "bark", s.segments(6, 5, 4), (True, True))
        s.use("fixed", PALE), s.block(a, b, -deep + .2, deep, walk - .22, walk, "planks", "TBNESW", split=max(1, round(long / 6)))
        m = max(1, round(long / 3.2))
        if s.detail < 2:
            for i in range(m + 1):
                px = min(max(a + long * i / m, a + .28), b - .28)
                s.use("fixed", TIMBER), s.pole(vec(px, deep - .3, bank_ - 1.2), vec(px, deep - .3, walk + 1.15), .22, .17, "bark", s.segments(7, 5, 4))
                s.pole(vec(px, -deep + .4, walk - .42), vec(px, deep + .25, walk - .42), .16, .16, "bark", 5, (True, True))
                if s.detail == 0:
                    s.pole(vec(px, deep - .35, walk - 2.2), vec(px, -deep * .2, walk - .5), .12, .12, "bark", 5)
            s.pole(vec(a, deep - .3, walk + 1.0), vec(b, deep - .3, walk + 1.0), .10, .10, "bark", 5)
            if bank_ > 3.5:                          # stakes on the slope
                k = round(long / 1.7)
                for i in range(k):
                    px = a + long * (i + .5) / k
                    s.use("fixed", shade_of(TIMBER, s.chance(.8, 1.15))), s.pole(vec(px, -deep - 1.3, bank_ * .55), vec(px + s.chance(-.15, .15), -deep - 2.5, bank_ * .60 + 1.7), .15, .03, "bark", 5)
        for i in range(flags):
            px = a + long * (i + .5) / flags
            drape(s, px, -deep - .52, walk + .2, w=1.7, h=3.9, emblem=st.emblem)
            if s.detail < 2:
                shields_on(s, st, [(px - 2.5, -deep - .44, walk - .5, 0), (px + 2.5, -deep - .44, walk - .5, 0)], .85)
        if s.detail < 2 and ends and bank_ > 3:
            for i in range(max(1, round(long / 9))):
                greenery(s, s.chance(a + 1, b - 1), -deep - 3.0, s.chance(.6, 1.0), 20, .15, greens=GREENS)


def wall_tower(s, st):
    with s.here(): bank(s, 11.2, -3.6, 3.6, 2.4)
    with s.here(0, 0, 2.0):
        top = log_tower(s, st, 3.5, 9.6, 3.0, foot=.6, out=.8)
    drape(s, 0, -4.1, 11.0, w=1.8, h=4.2, emblem=st.emblem)
    shields_on(s, st, [(-2.4, -4.0, 9.4, 0), (2.4, -4.0, 9.4, 0), (-1.8, -4.45, 12.8, 0), (1.8, -4.45, 12.8, 0)], .85)
    if s.detail < 2:
        for x, y in ((-4.6, -4.8), (4.4, -5.0)):
            greenery(s, x, y, 1.0, 24, .2, greens=GREENS)
    colours(s, st, 0, 1.0, top + 1.6, 4.8, (3.0, 1.8))


def wall_gate(s, st):
    """Two towers of logs and a bridge between them; beasts look down from the gable."""
    long, half, walk = 39.0, 9.8, 9.5
    for k in (-1, 1):
        palisaded(s, st, long / 2 - half, walk, 0, x=k * (long / 2 + half) / 2)
        with s.here(k * 6.7):
            slot = [("S", -.45, .45, 5.4, 6.5), ("N", -.45, .45, 5.4, 6.5)]
            s.use("fixed", STONE), s.block(-3.2, 3.2, -3.9, 3.9, -1.2, 1.4, "drywall", "TNESW", taper=.04), logwork(s, -2.9, 2.9, -3.6, 3.6, 1.4, walk - .2, r=.34, openings=slot)
        s.use("fixed", TIMBER)
        for x in (3.6, 9.8):
            for y in (-3.9, 3.9):
                s.pole(vec(k * x, y, -1.4), vec(k * x, y, walk + 4.0), .40, .33, "bark", s.segments(9, 6, 4))
        drape(s, k * 6.7, -4.15, walk - .6, w=2.0, h=4.6, emblem=st.emblem)
        totem(s, k * 5.0, -5.6, 5.4, 0, (YELLOW, MADDER, CHALK))
    s.use("fixed", PALE), s.block(-9.9, 9.9, -4.1, 4.1, walk - .24, walk, "planks", "TBNESW", split=3)
    s.use("fixed", TIMBER)
    for y in (-3.6, 0, 3.6):
        s.pole(vec(-4.4, y, walk - .6), vec(4.4, y, walk - .6), .34, .34, "bark", 7)
    t.palisade(s, (-9.7, -3.9), (9.7, -3.9), 2.1, .24, TIMBER, z=walk - .1, rails=False, wild=.16)
    s.use("fixed", TIMBER), s.pole(vec(-9.8, 3.8, walk + 1.0), vec(9.8, 3.8, walk + 1.0), .11, .11, "bark", 5)
    for y in (-3.9, 3.9):
        s.pole(vec(-10.4, y, walk + 4.0), vec(10.4, y, walk + 4.0), .28, .28, "bark", 7, (True, True))
    s.use("fixed", st.roof_tint), s.gable_roof(-9.8, 9.8, -3.9, 3.9, walk + 4.2, 4.6, "x", "thatch", 1.1, .9, "planks", PALE, TIMBER)
    riders(s, (-9.2, 0, walk + 8.8), (9.2, 0, walk + 8.8), 3.9, 4.6)
    for x, turn in ((10.5, 90), (-10.5, -90)):
        dragon(s, (x, 0, walk + 9.1), turn, 1.4)
    g.leaves_of_gate(s, -3.2, 3.2, -1.2, .1, walk - 1.0, "planks", (.50, .36, .24))
    shields_on(s, st, [(x, -4.3, walk + .9, 0) for x in (-8.2, -5.6, -2.6, 0, 2.6, 5.6, 8.2)], .95)
    s.use("fixed", (.50, .42, .31)), s.block(-3.2, 3.2, -6.0, 6.0, -.5, .06, "earth", "TSN")
    colours(s, st, -8.4, 0, walk + 7.4, 5.8, (3.2, 1.9), garrison=(8.4, 0, walk + 7.4, 5.8))


# The wonder ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def triumph(s, st):
    """Three legions fell in the forest. Their camp burns, their eagles stand around the pillar of the world."""
    n = s.segments(44, 26, 14)
    s.use("fixed", (.44, .50, .30)), s.lathe(vec(0, 0, 0), [(19.8, -.8), (19.4, .12), (.02, .16)], "turf", n)
    s.use("fixed", (.40, .33, .26)), s.lathe(vec(0, 0, 0), [(13.0, .17), (.02, .20)], "earth", n)
    # the mound
    s.use("fixed", (.46, .54, .30)), s.lathe(vec(0, 2.0, 0), [(8.8, .1), (7.8, 1.4), (6.8, 2.1), (.02, 2.2)], "turf", s.segments(32, 20, 12))
    s.use("fixed", (.60, .58, .53)), s.lathe(vec(0, 2.0, 2.0), [(5.4, 0), (5.2, 1.3), (4.4, 1.45), (.02, 1.5)], "drywall", s.segments(28, 17, 10)), s.steps(-1.8, 1.8, -8.4, -3.0, .1, 3.45, "S", "rubble", cheeks=.5, n=9)
    with s.here(0, 2.0, 3.4): irminsul(s, 15.0)
    m = 9
    for i in range(m):                               # the eagles and trophies on the mound
        a = math.radians(-90 + 40 + 280 * i / (m - 1))
        x, y = math.cos(a) * 6.2, 2.0 + math.sin(a) * 6.2
        eagle(s, x, y, 6.0 + .4 * (i % 2), math.degrees(a) + 90, 2.1) if i % 3 else trophy(s, x, y, math.degrees(a) + 90, 4.2, 2.1)
    for i in range(12):                              # shields of the fallen lean on the foot of the pillar
        a = math.radians(-90 + 32 + 296 * i / 11)
        with s.here(math.cos(a) * 5.35, 2.0 + math.sin(a) * 5.35, 2.05, math.degrees(a) + 90):
            with s.at(0, -.12, 0, .1, .95): t.oblong(s, 9 if i % 2 else 10, main=(.58, .15, .11) if i % 3 else (.70, .56, .28))
    # what is left of the camp: rampart, gate and towers, broken and burnt
    char = (.17, .13, .11)
    ruin = [(-16.6, 5.6), (-14.0, 10.8), (-9.4, 15.0), (-4.0, 17.2)], [(4.4, 17.0), (9.8, 14.8), (14.2, 10.6), (16.8, 5.0)]
    for run in ruin:
        for j, (a, b) in enumerate(zip(run, run[1:])):
            a_, b_ = vec(*a, 0), vec(*b, 0)
            c, long = (a_ + b_) / 2, math.dist(a, b)
            turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            with s.here(c[0], c[1], 0, turn): bank(s, long, -.7, .7, 1.7, tint=(.44, .37, .29), strip="soil")
            d = (b_ - a_) / long
            k = round(long / (.72 if s.detail == 0 else 1.5))
            for i in range(k):                        # stakes, some gone, some burnt down
                if s.chance() < .28:
                    continue
                p = a_ + d * long * (i + .5) / k
                h = s.chance(.7, 3.1)
                s.use("fixed", blend(char, TIMBER, s.chance(0, .75))), s.pole(p + Z * 1.3, p + vec(s.chance(-.35, .35), s.chance(-.35, .35), 1.5 + h), .22, .16 if h > 2 else .09, "bark", s.segments(6, 5, 4))
    for x, y, turn, tall in ((-12.6, -8.4, 24, 1.0), (13.0, -7.4, -30, .8)):   # towers that fell
        with s.here(x, y, 0, turn):
            for px in (-1.8, 1.8):
                for py in (-1.8, 1.8):
                    s.use("fixed", blend(char, TIMBER, s.chance(.1, .5))), s.pole(vec(px, py, -.4), vec(px * .8 + .9, py * .8, 5.4 * tall * s.chance(.6, 1.1)), .28, .2, "bark", 6)
            s.pole(vec(-2.6, -2.2, .4), vec(2.8, 1.6, 3.2), .24, .2, "bark", 6), s.pole(vec(2.4, -2.6, .3), vec(-1.9, .6, 3.8 * tall), .22, .18, "bark", 6), s.pole(vec(-2.8, 1.0, 2.0), vec(2.4, 1.9, 2.6), .2, .2, "bark", 6)
            s.use("fixed", char), s.lathe(vec(0, 0, 0), [(2.6, 0), (1.9, .5), (.8, .9), (.02, 1.0)], "earth", s.segments(12, 8, 6)), t.embers(s, 1.0, .92)
            if s.detail < 2:
                for i in range(6):
                    a = i * 1.05
                    s.use("fixed", blend(char, PALE, s.chance(0, .5))), s.bar(vec(math.cos(a) * .6, math.sin(a) * .6, .8), vec(math.cos(a) * 2.6, math.sin(a) * 2.6, .15), .3, .12, "planks", up=Z)
    # burning heaps
    for x, y, k in ((-8.2, -11.6, 1.2), (8.6, -11.8, 1.2), (-15.0, 1.0, 1.0), (15.2, .4, 1.0)):
        with s.at(x, y, 0, .1, 1.5 * k): t.campfire(s, 1.0, True, False)
    for x, y, turn in ((-10.2, 2.4, -70), (10.4, 3.4, 70), (-7.6, -6.6, -30), (7.8, -6.4, 30)):
        trophy(s, x, y, turn, 4.6)
    for q in (-1, 1):
        totem(s, q * 3.6, -9.4, 7.4, 0, (YELLOW, MADDER, CHALK)), carnyx(s, q * 2.6, -6.4, .1, 18 * q, 5.4)
        s.flag(vec(q * 5.4, -15.6, 0), 9.6, (1.9, 4.0), 0, hang=True, emblem=st.emblem, r=.13)
        with s.at(q * 3.0, -12.4, 0, .1, 1.2): t.brazier(s, tint=(.36, .34, .33))
        for i in range(3 if s.detail < 2 else 1):    # heaps of captured arms
            with s.at(q * (10.6 + i * 1.2), -3.2 + i * 1.5, 40 * i, .1): t.oblong(s, 9, main=(.58, .15, .11))
        with s.at(q * 11.6, -1.0, 0, .1): t.ingots(s, 8, (.80, .62, .30) if q > 0 else (.60, .60, .62))
    with s.here(0, -16.8): gate_posts(s, st, 0, 3.0, 7.0, 3)
    with s.here(-3.4, 13.4, .1, 30):                  # a tent of the legions, half fallen
        s.use("fixed", (.62, .52, .40)), s.poly([vec(-2.4, -2, 0), vec(-.3, -2, 2.1), vec(.2, 2, 1.5), vec(-2.4, 2, 0)][::-1], "leather"), s.poly([vec(-2.4, -2, 0), vec(-.3, -2, 2.1), vec(.2, 2, 1.5), vec(-2.4, 2, 0)], "leather"), s.poly([vec(-.3, -2, 2.1), vec(2.2, -1.6, .1), vec(2.0, 2, .2), vec(.2, 2, 1.5)], "leather"), s.poly([vec(-.3, -2, 2.1), vec(2.2, -1.6, .1), vec(2.0, 2, .2), vec(.2, 2, 1.5)][::-1], "leather")
    oak_tree(s, -14.4, -12.6 + .4, 10.0, 3.4, greens=DARK_GREENS), oak_tree(s, 14.6, -12.4, 9.6, 3.2), oak_tree(s, 0, 14.6, 10.6, 3.4, greens=DARK_GREENS), birch(s, 17.4, 9.0, 7.0), birch(s, -17.6, 9.4, 7.0)
    if s.detail < 2:
        for i in range(10):
            a = i * 2.4 + .5
            greenery(s, math.cos(a) * 17.6, math.sin(a) * 17.6, 1.0, 22, .2, greens=GREENS)
    colours(s, st, -5.6, 7.6, 2.0, 13.0, (4.2, 2.5), garrison=(5.6, 7.6, 2.0, 13.0))


# Registration ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

for i, key in enumerate("abc"):
    work("germans/house_" + key, TRIBE, i)(house)
look("structures/germans/house", *[["germans/house_" + k] for k in "abc"])
for i, key in enumerate("ab"):
    work("germans/idol_" + key, TRIBE, i)(cult_statue)
look("structures/germans/cult_statue", ["germans/idol_a"], ["germans/idol_b"])
for name, make, actor, args in (("storehouse", storehouse, "storehouse", ()), ("farmstead", farmstead, "farmstead", ()), ("corral", corral, "corral", ()), ("smithy", smithy, "blacksmith", ()), ("forge", forge, "forge", ()), ("market", market, "market", ()), ("barracks", barracks, "barracks", ()), ("range", archery, "range", ()), ("stable", stable, "stable", ()), ("arsenal", workshop, "workshop", ()),
                                ("tower", defense_tower, "defense_tower", ()), ("sentry", sentry, "sentry_tower", ()), ("dock", dock, "dock", ()), ("camp", wagon_camp, "encampment", ()), ("camp_strong", wagon_camp, "encampment_fortified", (True,)), ("temple", temple, "temple", ()), ("great_hall", great_hall, "great_hall", ()), ("centre", centre, "civic_centre", ()), ("fortress", fortress, "fortress", ()), ("wonder", triumph, "wonder", ()),
                                ("wall_long", palisaded, "wooden_wall_long", (39.0, 9.5, 3)), ("wall_medium", palisaded, "wooden_wall_medium", (26.0, 9.5, 2)), ("wall_short", palisaded, "wooden_wall_short", (14.0, 9.5, 1)), ("wall_tower", wall_tower, "wooden_wall_tower", ()), ("wall_gate", wall_gate, "wooden_wall_gate", ())):
    work("germans/" + name, TRIBE, *args)(make)
    look("structures/germans/" + actor, "germans/" + name)
