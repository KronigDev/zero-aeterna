"""What stands around a building while people work on it: scaffolds out of single bays, stakes with ropes, stacks of material.

The game puts these together for every site, see rust/bridge/src/sites.rs. A bay is 4.6 wide, 2.2 deep and 3.9 high, -y looks away from the wall.
"""
import math

import numpy as np

import things as t
from kit import X, Y, Z, shade_of, vec
from works import look, work

WOOD, PALE, DARK, OAK = (.50, .36, .24), (.72, .56, .38), (.34, .25, .18), (.52, .39, .27)
ROPE, STONE, BRICK, LIME, SAND = (.80, .68, .46), (.74, .71, .64), (.72, .42, .28), (.90, .88, .82), (.84, .72, .50)
WIDE, DEEP, HIGH = 4.6, 2.2, 3.9


def tie(s, at, r=.17, turns=3):
    """Rope around a joint."""
    if s.detail:
        return
    s.use("fixed", ROPE)
    for i in range(turns):
        z = at + Z * (i - (turns - 1) / 2) * .055
        s.lathe(z - Z * .03, [(r, 0), (r + .025, .03), (r, .06)], "rope", 7)


def bay(s, kind=0):
    """One storey of a scaffold between two pairs of poles."""
    for x in (-WIDE / 2, WIDE / 2):
        for y in (-DEEP / 2, DEEP / 2):
            s.use("fixed", shade_of(OAK, s.chance(.86, 1.14)))
            lean = vec(s.chance(-.05, .05), s.chance(-.05, .05), 0)
            s.pole(vec(x, y, -.35) - lean, vec(x, y, HIGH + .45) + lean, .125, .10, "bark", s.segments(7, 5, 3))
            tie(s, vec(x, y, HIGH - .22))
    top = HIGH - .24
    for y in (-DEEP / 2 - .15, DEEP / 2 + .15):
        s.use("fixed", shade_of(OAK, s.chance(.84, 1.1)))
        s.pole(vec(-WIDE / 2 - .45, y, top + s.chance(-.05, .05)), vec(WIDE / 2 + .45, y, top + s.chance(-.05, .05)), .095, .08, "bark", s.segments(6, 4, 3))
    for x in (-WIDE / 2 + .16, 0, WIDE / 2 - .16)[:: 1 if s.detail == 0 else 2]:
        s.use("fixed", shade_of(OAK, s.chance(.84, 1.1)))
        s.pole(vec(x, -DEEP / 2 - .5, top + .14), vec(x, DEEP / 2 + .4, top + .14), .075, .07, "bark", s.segments(6, 4, 3))
    if s.detail < 2:                                 # boards that never lie quite the same
        n = 4
        for k in range(n):
            y = -DEEP / 2 + .1 + (k + .5) * (DEEP - .2) / n
            a, b = s.chance(.05, .55), s.chance(.05, .55)
            s.use("fixed", shade_of(PALE, s.chance(.74, 1.08)))
            s.block(-WIDE / 2 - a, WIDE / 2 + b, y - .235, y + .235, top + .22 + .01 * k, top + .30 + .01 * k, "planks", "TBNESW")
    else:
        s.use("fixed", shade_of(PALE, .92)), s.block(-WIDE / 2, WIDE / 2, -DEEP / 2, DEEP / 2, top + .2, top + .3, "planks", "TBNESW")
    q = -1 if kind == 1 else 1
    s.use("fixed", shade_of(OAK, .92))
    s.pole(vec(-WIDE / 2 * q, -DEEP / 2 - .14, .15), vec(WIDE / 2 * q, -DEEP / 2 - .14, top - .1), .08, .07, "bark", s.segments(6, 4, 3))
    if s.detail < 2:                                 # a rail against falling down
        s.use("fixed", shade_of(OAK, 1.06)), s.pole(vec(-WIDE / 2 - .2, -DEEP / 2 - .12, .98), vec(WIDE / 2 + .2, -DEEP / 2 - .12, 1.04), .055, .05, "bark", 4)
    if kind == 1 and s.detail < 2:
        with s.here(-.3, -.15, .02): t.ladder(s, HIGH + .75, 1.0, .72)
    if kind == 2 and s.detail < 2:
        with s.here(-1.2, .1, top + .33, 12, .8): t.blocks(s, 4, .62, BRICK, "stone")
        with s.here(.9, -.2, top + .33, 0, 1.0): t.barrel(s, .30, .46, WOOD, "water")
    if kind == 3 and s.detail < 2:                   # a rope with a bucket over the edge
        s.use("fixed", ROPE), s.pole(vec(1.2, -DEEP / 2 - .5, top + .1), vec(1.2, -DEEP / 2 - .5, 1.5), .025, .025, "rope", 4)
        with s.here(1.2, -DEEP / 2 - .5, 1.0): t.barrel(s, .24, .40, WOOD, "water")
        with s.here(-.9, .1, top + .33, 80, .7): t.timber(s, 6, 1.7)


for i in range(4):
    work(f"site/bay.{'abcd'[i]}", i)(bay)
look("site/bay", *[[f"site/bay.{c}"] for c in "abcd"], far=[70.0, 170.0])


@work("site/stake")
def stake(s):
    """A post with a knot of rope and a ribbon in the colour of the owner."""
    s.use("fixed", shade_of(PALE, .94))
    s.pole(vec(0, 0, -.5), vec(.03, .02, 1.75), .10, .085, "wood", s.segments(7, 5, 3))
    if s.detail < 2:
        s.use("fixed", ROPE), s.lathe(vec(0, 0, 1.22), [(.10, 0), (.145, .05), (.14, .14), (.10, .18)], "rope", 7)
        s.use("player")
        s.poly([vec(.08, 0, 1.70), vec(.62, .05, 1.56), vec(.50, .06, 1.44), vec(.60, .02, 1.28), vec(.08, 0, 1.42)], "linen")
        s.poly([vec(.08, .01, 1.42), vec(.60, .03, 1.28), vec(.50, .07, 1.44), vec(.62, .06, 1.56), vec(.08, .01, 1.70)], "linen")


look("site/stake", ["site/stake"], far=[45.0, 130.0])


@work("site/rope")
def rope(s):
    """A rope of length one along x that hangs through; the game stretches it."""
    if s.detail == 2:
        return
    s.use("fixed", ROPE)
    n = 8 if s.detail == 0 else 4
    line = [vec(-.5 + i / n, 0, 1.31 - .22 * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]
    for a, b in zip(line, line[1:]): s.pole(a, b, .034, .034, "rope", 4, (False, False))


look("site/rope", ["site/rope"], far=[45.0, 110.0])


def tub(s):
    """Lime, sand and water for the mortar, with a shovel."""
    s.use("fixed", PALE), s.block(-1.0, 1.0, -.6, .6, 0, .36, "planks", "NESW")
    s.use("fixed", LIME), s.block(-.92, .92, -.52, .52, .1, .27, "plaster", "T")
    with s.here(1.9, .3): s.use("fixed", SAND), s.lathe(vec(0, 0, 0), [(1.0, 0), (.62, .38), (.22, .66), (.01, .72)], "soil", s.segments(11, 8, 5))
    if s.detail < 2:
        with s.here(-1.5, .5, 0, 20): t.barrel(s, .38, .95, WOOD, "water")
        s.use("fixed", PALE), s.pole(vec(1.6, -.2, .45), vec(1.15, -1.0, 1.75), .04, .035, "wood", 5)
        s.use("fixed", t.IRON), s.bar(vec(1.62, -.16, .5), vec(1.80, .14, .12), .26, .03, "iron")


def bricks(s):
    for i, (x, y, a, n) in enumerate(((-.8, 0, 4, 3), (.9, .2, -7, 2))):
        with s.here(x, y, 0, a):
            for layer in range(n if s.detail < 2 else 1):
                for k in range(4 if s.detail < 2 else 1):
                    w = 1.3 if layer % 2 == 0 else 1.2
                    s.use("fixed", shade_of(BRICK, s.chance(.82, 1.14)))
                    if s.detail < 2: s.block(-w / 2 + k * w / 4 + .01, -w / 2 + (k + 1) * w / 4 - .01, -.45, .45, layer * .26, layer * .26 + .24, "stone", bevel=.02)
                    else: s.block(-.65, .65, -.45, .45, 0, n * .26, "stone")
    if s.detail < 2:
        for x, y, a in ((.2, -.9, 20), (.7, -1.0, 65), (-.4, .95, 130)):
            with s.here(x, y, 0, a): s.use("fixed", shade_of(BRICK, s.chance(.8, 1.1))), s.block(-.3, .3, -.15, .15, 0, .22, "stone")


def beams(s):
    """Hewn beams, one still on the trestle with the axe in it."""
    for i in range(5):
        r, c = divmod(i, 3)
        s.use("fixed", shade_of(PALE, s.chance(.80, 1.06)))
        o = s.chance(-.3, .3)
        s.bar(vec(-2.3 + o, .3 + (c - 1 + .5 * r) * .42, .2 + r * .37), vec(2.3 + o, .3 + (c - 1 + .5 * r) * .42, .2 + r * .37), .36, .35)
    s.use("fixed", WOOD)
    if s.detail < 2:
        for x in (-1.2, 1.2):
            for q in (-1, 1): s.bar(vec(x, -1.5 + q * .4, 0), vec(x, -1.5 - q * .12, .95), .10, .10)
        s.use("fixed", shade_of(PALE, 1.02)), s.bar(vec(-1.9, -1.5, .98), vec(1.8, -1.5, .98), .30, .28)
        s.use("fixed", WOOD), s.pole(vec(.5, -1.45, 1.18), vec(1.0, -1.6, 1.72), .035, .03, "wood", 5)
        s.use("fixed", t.IRON), s.bar(vec(.36, -1.42, 1.08), vec(.60, -1.42, 1.26), .05, .22, "iron")


def barrow(s):
    """A cart with stones and a basket next to it."""
    with s.here(0, 0, 0, 0, .95): t.cart(s, PALE, True, "stones", 1.5, 2.2, .72)
    if s.detail < 2:
        with s.here(1.7, -.6): t.basket(s, .42, .5, "grain", (.70, .52, .30))


for name, draw in (("a", lambda s: t.timber(s, 12, 4.0)), ("b", lambda s: t.blocks(s, 11, .95, STONE)), ("c", lambda s: t.logs(s, 6, 4.4, .27)), ("d", tub), ("e", bricks), ("f", beams), ("g", barrow), ("h", lambda s: t.blocks(s, 6, 1.1, LIME))):
    work("site/pile." + name)(draw)
look("site/pile", *[["site/pile." + c] for c in "abcdefgh"], far=[60.0, 150.0], spread=.08)

work("site/crane", 10.5, 6.5)(t.crane)
look("site/crane", ["site/crane"], far=[80.0, 200.0])
