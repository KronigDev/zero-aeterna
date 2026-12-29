"""Mushrooms of the woods, all kinds of the original in their real size."""
import math

from eyecandy import prop
from kit import shade_of, vec

F = "fungi/"
RED, ORANGE, YELLOW, BEIGE, GREY, BROWN = (.74, .10, .07), (.86, .34, .09), (.90, .60, .14), (.76, .56, .42), (.58, .60, .62), (.52, .40, .27)
STEM, GILLS = (.88, .85, .77), (.90, .84, .70)


def mushroom(s, r, h, cap=RED, form="dome", dots=0, x=0.0, y=0.0, lean=0.0, ring=False, stem=None):
    """One mushroom: `r` radius of the cap, `h` whole height. Forms: dome, wide, bell, cup, egg."""
    way = s.chance(0, 2 * math.pi)
    top = vec(x + lean * h * math.cos(way), y + lean * h * math.sin(way), 0)
    thick = stem or max(r * .22, h * .055)
    deep = {"dome": .62, "wide": .34, "bell": 1.25, "cup": .55, "egg": 1.35}[form] * r
    under = h - deep
    s.use("fixed", STEM)
    s.pole(vec(x, y, -.03), vec(top[0], top[1], under + deep * .25), thick * 1.35, thick, "linen", s.segments(8, 6, 4))
    if ring:
        s.lathe(vec((x + top[0]) / 2, (y + top[1]) / 2, under * .62), [(thick * 1.1, .012), (thick * 2.3, -.012), (thick * 2.1, -.02)], "linen", s.segments(10, 7, 5), tint=GILLS)
    base = vec(top[0], top[1], under)
    n = s.segments(16, 10, 6)
    if form == "cup":                              # the rim has turned up like a funnel
        s.lathe(base, [(thick, 0), (r * .55, deep * .35), (r * .92, deep * .85), (r, deep)], "linen", n, tint=shade_of(cap, .8))
        s.lathe(base, [(r, deep), (r * .8, deep * .82), (r * .4, deep * .5), (.002, deep * .4)], "skin", n, tint=cap)
        return
    s.lathe(base, [(thick * .9, deep * .22), (r * .7, deep * .10), (r * .98, 0)], "linen", n, tint=GILLS)
    curve = [(r * .98, 0)] + [(r * math.cos(a) ** (.75 if form != "bell" else 1.1), deep * math.sin(a)) for a in (.18, .45, .8, 1.15, 1.4)] + [(.002, deep)]
    s.lathe(base, curve, "skin", n, tints=lambda k, a: shade_of(cap, 1.12 - .05 * k if k < 4 else .92))
    if dots and s.detail < 2:                      # white flakes on the cap
        s.use("fixed", (.96, .93, .84))
        for i in range(dots):
            a, up = i * 2.4 + s.chance(-.2, .2), .25 + 1.15 * ((i + .5) / dots)
            p = base + vec(r * math.cos(up) ** .75 * math.cos(a), r * math.cos(up) ** .75 * math.sin(a), deep * math.sin(up))
            s.ball(p, r * s.chance(.055, .10), "linen", sides=s.segments(6, 4, 3), flat=.6)


def group(s, spots):
    """Several beside each other: (x, y, radius, height, options)."""
    for x, y, r, h, more in spots:
        mushroom(s, r, h, x=x, y=y, **more)


def one(actor, *variants):
    prop(F + actor, *[(lambda s, r=r, h=h, more=more: mushroom(s, r, h, **more),) for r, h, more in variants], spread=.2, folder="fungi")


def some(actor, *variants):
    prop(F + actor, *[(lambda s, spots=spots: group(s, spots),) for spots in variants], spread=.2, folder="fungi")


AGARIC = {"cap": RED, "dots": 22, "ring": True}
one("medium_agaric", (.17, .31, AGARIC), (.17, .34, {**AGARIC, "lean": .12}), (.14, .28, {**AGARIC, "dots": 16}))
one("medium_agaric_reversed", (.12, .22, {"cap": shade_of(RED, .95), "form": "cup"}))
one("medium_beige", (.11, .23, {"cap": BEIGE}))
one("medium_beige_reversed", (.11, .15, {"cap": BEIGE, "form": "cup"}))
THIN = {"cap": GREY, "form": "bell", "stem": .008}
some("medium_grey", [(0, 0, .048, .24, THIN)], [(0, 0, .046, .26, THIN), (.02, -.10, .04, .21, {**THIN, "lean": .15})], [(0, 0, .048, .27, THIN), (.05, -.12, .04, .22, {**THIN, "lean": .1}), (-.06, -.05, .036, .17, {**THIN, "lean": .2})])
one("medium_grey_curved", (.048, .24, {**THIN, "lean": .35}))
one("medium_lepiota", (.17, .19, {"cap": BROWN, "form": "wide", "dots": 26, "ring": True}))
one("medium_mycena", (.05, .23, {"cap": (.66, .58, .52), "form": "bell", "stem": .009, "lean": .3}))
one("medium_orange", (.17, .31, {"cap": ORANGE}))
one("medium_orange_reversed", (.17, .24, {"cap": ORANGE, "form": "cup"}))
one("medium_spiky_agaric", (.14, .27, {**AGARIC, "dots": 34, "form": "egg"}), (.17, .32, {**AGARIC, "dots": 40}))
one("medium_wide_agaric", (.17, .16, {**AGARIC, "form": "wide"}), (.22, .24, {**AGARIC, "form": "wide", "dots": 30}))
one("small_beige", (.055, .16, {"cap": BEIGE}), (.055, .14, {"cap": shade_of(BEIGE, 1.12), "lean": .2}))
one("small_beige_reversed", (.055, .10, {"cap": BEIGE, "form": "cup"}), (.06, .09, {"cap": shade_of(BEIGE, .9), "form": "cup", "lean": .2}))
EGG = {"cap": YELLOW, "form": "cup"}
some("small_chanterelle", [(0, 0, .055, .10, EGG), (.06, .05, .04, .07, EGG), (-.05, .05, .035, .06, EGG), (.02, -.07, .045, .08, EGG)], [(0, 0, .07, .12, EGG), (.05, -.04, .04, .07, EGG)], [(0, 0, .065, .14, EGG), (-.07, .02, .05, .10, EGG), (.02, .06, .045, .09, EGG), (-.03, -.07, .04, .08, EGG)])
one("small_grey", (.055, .16, {"cap": GREY, "form": "bell"}))
one("small_red", (.055, .17, {"cap": RED}))
one("tall_agaric", (.17, .49, AGARIC), (.17, .49, {**AGARIC, "cap": ORANGE, "lean": .1}))
