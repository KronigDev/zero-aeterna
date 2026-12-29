"""Things that stand on, in and around houses. Each draws itself around the origin with its front to -y;
`with s.here(x, y, z, turn, size):` puts it somewhere."""
import functools
import math
import os
from contextlib import contextmanager

import numpy as np

import engines
import gear
import ships
from kit import HERE, NUMBER, UNITS, Work, X, Y, Z, blend, shade_of
from mesh import SLOT
from rig import turn as turned
from rig import unit, vec

WOOD, DARK, PALE, GREY = (.56, .39, .24), (.36, .24, .15), (.72, .56, .37), (.56, .51, .44)
CLAY, TERRA, OCHRE, BLACK = (.74, .44, .28), (.80, .50, .33), (.84, .66, .40), (.16, .13, .12)
IRON, BRONZE, GOLD = (.42, .43, .45), (.78, .56, .28), (.92, .70, .30)
STRAW, LINEN, STONE, MARBLE = (.84, .70, .40), (.88, .82, .70), (.74, .69, .60), (.85, .82, .76)
FOLDER = os.path.join(HERE, "..", "..", ".build", "figures")


@contextmanager
def here(self, x=0.0, y=0.0, z=0.0, turn=0.0, size=1.0):
    """Everything drawn inside is moved to x, y, z, turned to the left by `turn` degrees and scaled."""
    first = len(self.points)
    keep = (self.slot, self.tint)
    yield self
    m = turned(z=turn) * size
    o = vec(x, y, z)
    for i in range(first, len(self.points)):
        self.points[i] = m @ self.points[i] + o
        b = self.bones[i]
        if b[0] == 1 and turn:
            self.bones[i] = (1, b[1], b[2], int(b[3] + turn / 360 * 255) % 256)
    self.slot, self.tint = keep


Work.here = here


@contextmanager
def rougher(self, by=1):
    """Small things among many are drawn one level coarser."""
    keep = self.detail
    self.detail = min(2, keep + by)
    yield self
    self.detail = keep


Work.rougher = rougher


def paint(s, tint, slot="fixed"):
    if isinstance(tint, str):
        s.use(tint)
    else:
        s.use(slot, tint)


# Pots and barrels ----------------------------------------------------------------------------------------------------------------

FORMS = {
    "amphora": [(.10, 0), (.14, .06), (.12, .12), (.30, .45), (.42, .85), (.38, 1.12), (.17, 1.32), (.14, 1.50), (.21, 1.58), (.13, 1.54)],
    "jar": [(.20, 0), (.40, .35), (.46, .70), (.36, .98), (.24, 1.08), (.30, 1.18), (.20, 1.14)],
    "pithos": [(.24, 0), (.52, .55), (.62, 1.05), (.50, 1.50), (.36, 1.64), (.46, 1.78), (.34, 1.72)],
    "krater": [(.24, 0), (.22, .10), (.10, .20), (.34, .48), (.46, .85), (.54, 1.05), (.50, 1.04), (.40, .86)],
    "bowl": [(.14, 0), (.30, .12), (.42, .34), (.38, .32), (.02, .14)],
    "urn": [(.20, 0), (.16, .10), (.36, .40), (.40, .72), (.22, .92), (.28, 1.02), (.05, 1.16), (.08, 1.24), (.01, 1.30)],
    "bottle": [(.16, 0), (.34, .30), (.36, .55), (.12, .85), (.09, 1.20), (.14, 1.26), (.08, 1.24)],
}


@contextmanager
def falling(s, speed=.30, foam=.55):
    """The water that is drawn in between falls."""
    s.sway = lambda p: (5, int(speed * 255), int(foam * 255), 0)
    yield
    s.sway = None


def vase(s, form="amphora", size=1.0, tint=TERRA, strip=None):
    if s.detail == 2 and size < 1.6:
        return
    paint(s, tint)
    s.lathe(vec(0, 0, 0), [(r * size, h * size) for r, h in (FORMS[form] if s.detail == 0 else FORMS[form][::2] + FORMS[form][-1:])], strip or "clay", s.segments(12, 6, 4))
    if form in ("amphora", "krater") and s.detail == 0:
        for q in (1, -1):
            a = [(.14, 1.44), (.34, 1.42), (.38, 1.10)] if form == "amphora" else [(.40, .70), (.62, .72), (.58, 1.00)]
            s.sweep([vec(q * r * size, 0, h * size) for r, h in a], .035 * size, "clay", 4, up=Y)


def vases(s, count=5, wide=2.0, deep=.8, tints=(TERRA, CLAY, OCHRE, BLACK), forms=("amphora", "jar", "pithos", "krater"), painted=.4):
    """A group of different pots."""
    spots = []
    for _ in range(count * 6):
        p = (s.chance(-wide / 2, wide / 2), s.chance(-deep / 2, deep / 2))
        if len(spots) < count and all(math.hypot(p[0] - q[0], p[1] - q[1]) > .62 for q in spots):
            spots.append(p)
    for x, y in spots:
        with s.here(x, y, 0, s.chance(0, 360)):
            form = forms[int(s.chance(0, len(forms)))]
            decorated = s.chance() < painted and form in ("amphora", "krater")
            vase(s, form, s.chance(.75, 1.05), tints[int(s.chance(0, len(tints)))] if not decorated else TERRA, "ceramic" if decorated else None)


def pot(s, size=1.0, plant=True, blossom=.35, tint=TERRA, count=44, high=1.0):
    paint(s, tint)
    s.lathe(vec(0, 0, 0), [(r * size, h * size) for r, h in ((.22, 0), (.32, .42), (.40, .44), (.40, .56), (.32, .54), (.02, .48))], "clay", s.segments(10, 6, 4))
    if plant:
        s.bush(vec(0, 0, .55 * size + .32 * size * high), .46 * size, count, blossom, flat=high)


def barrel(s, r=.42, h=1.1, tint=WOOD, open_=None, lying=False):
    if s.detail == 2 and h < 1.4:
        return
    first = len(s.points)
    paint(s, tint)
    n = s.segments(14, 8, 5)
    s.lathe(vec(0, 0, 0), [(r * .86, 0), (r, h * .3), (r * 1.03, h * .5), (r, h * .7), (r * .86, h)] + ([(r * .78, h), (r * .78, h * .86)] if open_ else []), "planks", n)
    if open_:
        s.use("fixed", (.20, .40, .42) if open_ == "water" else open_)
        s.lathe(vec(0, 0, h * .86), [(r * .80, 0), (.01, .05)], "water" if open_ == "water" else "grain", n)
    else:
        s.lathe(vec(0, 0, h), [(r * .86, 0), (r * .80, .0), (r * .80, -.05), (.01, -.05)], "planks", n)
    if s.detail == 0:
        s.use("fixed", IRON)
        for t in (.12, .34, .66, .88):
            q = r * (.86 + .17 * math.sin(math.pi * t)) + .012
            s.lathe(vec(0, 0, h * t - .035), [(q, 0), (q + .008, .035), (q, .07)], "iron", n)
    if lying:
        for i in range(first, len(s.points)):
            x, y, z = s.points[i]
            s.points[i] = vec(z - h / 2, y, r - x)


def crate(s, w=1.0, d=.9, h=.8, tint=PALE, content=None):
    if s.detail == 2 and max(w, d, h) < 1.3:
        return
    paint(s, tint)
    s.block(-w / 2, w / 2, -d / 2, d / 2, 0, h, "planks", "NESW" + ("" if content else "T"), split=1)
    if s.detail == 0:
        s.use("fixed", shade_of(tint, .82))
        for x in (-1, 1):
            for y in (-1, 1):
                s.bar(vec(x * (w / 2), y * (d / 2), 0), vec(x * (w / 2), y * (d / 2), h + .02), .09, .09)
        for z in (.05, h - .05):
            for x in (-1, 1):
                s.bar(vec(x * w / 2, -d / 2, z), vec(x * w / 2, d / 2, z), .07, .10)
                s.bar(vec(-w / 2, x * d / 2, z), vec(w / 2, x * d / 2, z), .07, .10)
    if content:
        heap(s, w * .94, d * .94, h * .86, content)


GOODS = {"grain": ("grain", (.88, .72, .36)), "fruit": ("fruit", (.80, .24, .16)), "apples": ("fruit", (.56, .62, .20)), "olives": ("fruit", (.34, .36, .18)), "figs": ("fruit", (.42, .22, .34)), "oranges": ("fruit", (.92, .56, .18)), "fish": ("fruit", (.62, .68, .72)),
         "wool": ("fur", (.90, .87, .80)), "meal": ("snow", (.94, .90, .82)), "spice": ("snow", (.86, .52, .16)), "salt": ("snow", (.96, .96, .94)), "coal": ("rock_sharp", (.16, .15, .15)), "ore": ("rock", (.60, .42, .30)), "gold": ("ore", GOLD), "stones": ("rock", (.72, .68, .60)), "herbs": ("turf", (.40, .56, .22))}


def heap(s, w, d, z, kind, high=.22):
    strip, tint = GOODS[kind]
    s.use("fixed", tint)
    n = 5 if s.detail == 0 else 3
    grid, uvs = [], []
    for j in range(n):
        v = j / (n - 1)
        grid.append([vec((i / (n - 1) - .5) * w, (v - .5) * d, z + high * math.sin(math.pi * i / (n - 1)) * math.sin(math.pi * v) * s.chance(.75, 1.15)) for i in range(n)])
        uvs.append([s.spot(strip, p[0], -p[1]) for p in grid[-1]])
    s.rows(grid, uvs)


def basket(s, r=.42, h=.45, content="fruit", tint=(.70, .52, .30)):
    if s.detail == 2:
        return
    paint(s, tint)
    n = s.segments(12, 7, 5)
    s.lathe(vec(0, 0, 0), [(r * .72, 0), (r, h), (r * 1.04, h * 1.03), (r * .92, h), (r * .88, h * .8)], "wicker", n)
    if content:
        strip, tint = GOODS[content]
        s.use("fixed", tint)
        s.lathe(vec(0, 0, h * .82), [(r * .92, 0), (r * .60, h * .30), (.01, h * .42)], strip, n)


def sack(s, r=.36, h=.75, tint=(.80, .71, .53), open_=None, lying=False):
    if s.detail == 2:
        return
    first = len(s.points)
    paint(s, tint)
    lean = s.chance(-.05, .05)
    n = s.segments(10, 6, 4)
    prof = [(r * .85, 0), (r * 1.06, h * .22), (r * .98, h * .55), (r * .62, h * .84)] + ([(r * .74, h * .92), (r * .60, h * .86)] if open_ else [(r * .22, h * .95), (r * .34, h * 1.10), (r * .05, h * 1.05)])
    s.lathe(vec(lean, 0, 0), prof, "linen", n, shape=(lambda k, a: 1 + .05 * math.sin(a * 3 + k)) if s.detail == 0 else None)
    if open_:
        strip, tint = GOODS[open_]
        s.use("fixed", tint)
        s.lathe(vec(lean, 0, h * .84), [(r * .66, 0), (.01, h * .14)], strip, n)
    if lying:
        for i in range(first, len(s.points)):
            x, y, z = s.points[i]
            s.points[i] = vec(z - h / 2, y, r * .8 - x * .8)


def sacks(s, count=5, tint=(.80, .71, .53)):
    for i in range(count):
        with s.here((i % 3 - 1) * .74 + s.chance(-.06, .06), (i // 3) * .62 + s.chance(-.06, .06), 0, s.chance(0, 360), s.chance(.9, 1.15)):
            sack(s, tint=shade_of(tint, s.chance(.85, 1.1)), open_="grain" if i == 1 else None)
    if count > 4:
        with s.here(-.3, .3, .62, s.chance(-30, 30)):
            sack(s, lying=True, tint=tint)


def bale(s, w=1.3, d=.8, h=.7, tint="player", strip="linen", bands=2):
    paint(s, tint)
    s.block(-w / 2, w / 2, -d / 2, d / 2, 0, h, strip, taper=.03, bevel=.08)
    if s.detail == 0:
        s.use("fixed", (.72, .58, .36))
        for k in range(bands):
            x = (k + .5) / bands * w - w / 2
            s.block(x - .025, x + .025, -d / 2 - .015, d / 2 + .015, 0, h + .02, "rope")


def firewood(s, width=2.2, rows=5, tint=(.60, .44, .28), length=.62):
    if s.detail:
        paint(s, tint)
        return s.block(0, width, -length - .05, -.02, 0, rows * .185, "bark")
    for r in range(rows):
        n = int(width / .22) - r % 2
        for i in range(n):
            q = s.chance(.085, .112)
            c = vec(.11 + .11 * (r % 2) + i * .22, -length / 2 - .06 + s.chance(-.06, .06), .11 + r * .188)
            s.use("fixed", shade_of(tint, s.chance(.62, .86)))
            s.pole(c - Y * length / 2, c + Y * length / 2, q, q, "bark", 6, (False, False))
            s.use("fixed", shade_of((.82, .66, .44), s.chance(.8, 1.08)))
            s.cap([c - Y * length / 2 + vec(math.cos(2 * math.pi * j / 6), 0, math.sin(2 * math.pi * j / 6)) * q for j in range(6)], "wood", None, True)


def logs(s, count=6, length=5.0, r=.30, tint=(.50, .38, .27), peeled=False):
    """Trunks on top of each other, along x."""
    row, left, z = 0, count, r
    while left > 0:
        n = max(1, min(left, int(math.ceil((math.sqrt(8 * count + 1) - 1) / 2)) - row))
        for i in range(n):
            q = r * s.chance(.82, 1.08)
            c = vec(s.chance(-.25, .25), (i - (n - 1) / 2) * r * 2.02, z)
            s.use("fixed", shade_of(tint, s.chance(.82, 1.12)))
            s.pole(c - X * length / 2, c + X * length / 2, q, q * .92, "wood" if peeled else "bark", s.segments(9, 6, 4), (False, False))
            s.use("fixed", (.84, .68, .46))
            for k in (-1, 1):
                m = s.segments(9, 6, 4)
                ring = [c + X * k * length / 2 + vec(0, math.cos(2 * math.pi * j / m), math.sin(2 * math.pi * j / m)) * q * (.92 if k > 0 else 1) for j in range(m)]
                s.cap(ring, "wood", None, True) if k > 0 else s.cap(ring[::-1], "wood", None, True)
        left -= n
        row, z = row + 1, z + r * 1.74


def timber(s, count=12, length=4.2, w=.34, h=.16, tint=PALE):
    """Sawn planks in a neat stack, along x."""
    across = 4
    for i in range(count):
        r, c = divmod(i, across)
        s.use("fixed", shade_of(tint, s.chance(.80, 1.12)))
        o = s.chance(-.12, .12)
        if s.detail < 2:
            s.bar(vec(-length / 2 + o, (c - 1.5) * (w + .05), .16 + r * (h + .02)), vec(length / 2 + o, (c - 1.5) * (w + .05), .16 + r * (h + .02)), w, h)
    if s.detail == 2:
        s.block(-length / 2, length / 2, -.8, .8, 0, .2 + count / across * h, "wood")
    else:
        s.use("fixed", DARK)
        for x in (-length * .32, length * .32):
            s.bar(vec(x, -.85, .04), vec(x, .85, .04), .14, .10)


def blocks(s, count=8, size=1.0, tint=STONE, strip="stone", wild=.12):
    """Dressed stones in a stack."""
    spots = [(x, y, 0) for y in (-.5, .5) for x in (-1.1, 0, 1.1)] + [(x, y, 1) for y in (-.5, .5) for x in (-.55, .55)] + [(0, 0, 2)]
    for x, y, z in spots[:count]:
        with s.here(x * 1.02 * size, y * .82 * size, z * .56 * size, s.chance(-6, 6)):
            s.use("fixed", shade_of(tint, s.chance(.84, 1.12)))
            w, d, h = (size * s.chance(1 - wild, 1.0) * k for k in (1.0, .76, .55))
            s.block(-w / 2, w / 2, -d / 2, d / 2, 0, h, strip, bevel=.05 * size)


def boulders(s, count=6, r=.5, spread=1.4, tint=STONE, strip="rock"):
    for i in range(count):
        a, q = s.chance(0, 6.28), spread * math.sqrt(s.chance()) if i else 0
        k = r * s.chance(.55, 1.1)
        s.use("fixed", shade_of(tint, s.chance(.82, 1.12)))
        s.ball(vec(q * math.cos(a), q * math.sin(a), k * .45), k, strip, .16, s.segments(9, 6, 4), flat=.75)


def ingots(s, count=9, tint=BRONZE):
    if s.detail == 2:
        return
    for i in range(count):
        r = i // 4
        s.use("fixed", shade_of(tint, s.chance(.85, 1.1)))
        k = i % 4
        x, y = ((k - 1.5) * .26, 0) if r % 2 == 0 else (0, (k - 1.5) * .26)
        a, b = ((.11, .42), (.42, .11))[r % 2]
        s.block(x - a, x + a, y - b, y + b, r * .15, r * .15 + .14, "bronze", taper=.03)


# Furniture ----------------------------------------------------------------------------------------------------------------------------


def ladder(s, high=4.0, lean=1.0, width=.6, tint=PALE):
    """Leans backwards from the origin."""
    if s.detail == 2:
        return
    paint(s, tint)
    foot, top = vec(0, 0, 0), vec(0, lean, high)
    for x in (-1, 1):
        s.bar(foot + X * x * width / 2, top + X * x * width / 2, .08, .10, up=Y)
    if s.detail == 0:
        n = int(high / .46)
        for i in range(1, n):
            p = foot + (top - foot) * i / n
            s.bar(p - X * (width / 2 + .05), p + X * (width / 2 + .05), .06, .06)


def bench(s, w=2.0, tint=WOOD, stone=False):
    if s.detail == 2:
        return
    paint(s, tint)
    layer = "stone" if stone else "wood"
    s.block(-w / 2, w / 2, -.26, .26, .52, .64, layer, "TBNESW")
    for x in (-w / 2 + .18, w / 2 - .18):
        s.block(x - .07, x + .07, -.22, .22, 0, .53, layer, "NESW")


def table(s, w=2.0, d=1.0, h=.95, tint=WOOD, content=()):
    if s.detail == 2:
        return
    paint(s, tint)
    s.block(-w / 2, w / 2, -d / 2, d / 2, h - .10, h, "wood", "TBNESW")
    for x in (-1, 1):
        for y in (-1, 1):
            s.bar(vec(x * (w / 2 - .12), y * (d / 2 - .12), 0), vec(x * (w / 2 - .12), y * (d / 2 - .12), h - .1), .10, .10)
    for i, what in enumerate(content):
        with s.here((i + .5) / len(content) * w - w / 2, s.chance(-.1, .1), h, s.chance(0, 360), .62):
            basket(s, content=what) if what in GOODS else vase(s, what, .7, TERRA)


def trough(s, w=2.2, d=.8, h=.7, tint=STONE, content="water", strip="stone"):
    paint(s, tint)
    t = .13
    s.block(-w / 2, w / 2, -d / 2, d / 2, 0, h, strip, "NESW")
    for x0, x1, y0, y1 in ((-w / 2, w / 2, -d / 2, -d / 2 + t), (-w / 2, w / 2, d / 2 - t, d / 2), (-w / 2, -w / 2 + t, -d / 2 + t, d / 2 - t), (w / 2 - t, w / 2, -d / 2 + t, d / 2 - t)):
        s.poly([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)], strip)
    if content == "water":
        s.use("fixed", (.26, .42, .44))
        s.poly([(-w / 2 + t, -d / 2 + t, h - .12), (w / 2 - t, -d / 2 + t, h - .12), (w / 2 - t, d / 2 - t, h - .12), (-w / 2 + t, d / 2 - t, h - .12)], "water")
    elif content == "hay":
        with s.here(0, 0, h - .1):
            hay(s, w - .3, d - .2, .4)


def hay(s, w=1.6, d=1.2, h=.9, tint=STRAW, tufts=30):
    s.use("fixed", tint)
    n = s.segments(12, 7, 5)
    s.lathe(vec(0, 0, 0), [(1.0, 0), (.98, h * .3), (.78, h * .7), (.40, h * .95), (.01, h)], "thatch", n, shape=(lambda k, a: 1 + .10 * math.sin(a * 5 + k * 2)) if s.detail == 0 else None)
    first = len(s.points) - (n + 1) * 5
    for i in range(first, len(s.points)):
        p = s.points[i]
        s.points[i] = vec(p[0] * w / 2, p[1] * d / 2, p[2])
    if s.detail == 0:
        for _ in range(tufts):
            a, t = s.chance(0, 6.28), s.chance(0, .9)
            q = math.sqrt(max(1 - t * t, 0))
            p = vec(math.cos(a) * w / 2 * q, math.sin(a) * d / 2 * q, h * t)
            e = p + vec(math.cos(a) * .3 + s.chance(-.2, .2), math.sin(a) * .3 + s.chance(-.2, .2), s.chance(-.05, .22))
            side = unit(np.cross(e - p, Z)) * .03
            s.use("fixed", shade_of(tint, s.chance(.8, 1.2)))
            s.poly([p - side, p + side, e], "thatch")


def haystack(s, r=1.5, h=3.0, tint=STRAW):
    """A tall rick around a pole."""
    s.use("fixed", DARK)
    s.pole(vec(0, 0, 0), vec(0, 0, h + .6), .09, .06, "wood")
    s.use("fixed", tint)
    s.lathe(vec(0, 0, 0), [(r * .92, 0), (r, h * .30), (r * .86, h * .58), (r * .46, h * .86), (.10, h)], "thatch", s.segments(16, 9, 6), shape=(lambda k, a: 1 + .05 * math.sin(a * 7 + k * 1.7)) if s.detail == 0 else None)
    with s.here(r * .75, -r * .7, 0):
        hay(s, r * 1.0, r * .8, h * .18, tint, 14)


def straw_bundles(s, count=6, tint=STRAW):
    """Sheaves that lean against each other."""
    if s.detail == 2:
        return
    for i in range(count):
        a = 2 * math.pi * i / count
        s.use("fixed", shade_of(tint, s.chance(.85, 1.12)))
        foot, top = vec(math.cos(a) * .55, math.sin(a) * .55, 0), vec(math.cos(a) * .12, math.sin(a) * .12, 1.35)
        d = top - foot
        s.pole(foot, foot + d * .55, .24, .11, "thatch", s.segments(7, 5, 4), (False, False))
        s.pole(foot + d * .55, top, .11, .26, "thatch", s.segments(7, 5, 4), (False, True))


def well(s, r=.95, h=.95, tint=STONE, roof=None, strip="rubble", wood=WOOD, roof_tint=TERRA):
    paint(s, tint)
    n = s.segments(16, 9, 6)
    s.lathe(vec(0, 0, 0), [(r * 1.04, -.4), (r, h * .86)], strip, n)
    s.lathe(vec(0, 0, h * .86), [(r * 1.10, 0), (r * 1.12, h * .18), (r * .70, h * .18), (r * .68, -h * .3)], "stone", n)
    s.use("fixed", (.10, .20, .22))
    s.lathe(vec(0, 0, h * .5), [(r * .70, 0), (.01, 0)], "water", n)
    s.use("fixed", wood)
    top = 2.9
    for x in (-1, 1):
        s.bar(vec(x * r * .98, 0, 0), vec(x * r * .98, 0, top), .16, .16, up=Y)
    s.bar(vec(-r * 1.25, 0, top - .5), vec(r * 1.25, 0, top - .5), .14, .14)
    if s.detail < 2:
        s.pole(vec(-r * .7, 0, top - .5), vec(r * .7, 0, top - .5), .13, .13, "wood")
        s.use("fixed", (.78, .64, .42))
        s.pole(vec(.1, 0, 1.25), vec(.1, 0, top - .55), .025, .025, "rope", 4)
        s.use("fixed", wood)
        s.lathe(vec(.1, 0, .92), [(.16, 0), (.21, .34), (.17, .32), (.01, .10)], "planks", s.segments(9, 6))
    if roof:
        s.use("fixed", roof_tint)
        s.gable_roof(-r * 1.05, r * 1.05, -r * .8, r * .8, top, .62, "x", roof, .25, .3, rafters=False, gables=(True, True), wall="planks", wall_tint=wood, thick=.3 if roof in ("thatch", "reed") else None)


def brazier(s, h=1.3, tint=BRONZE, lit=True):
    paint(s, tint)
    n = s.segments(12, 7, 5)
    s.lathe(vec(0, 0, h), [(.10, -.12), (.34, 0), (.46, .20), (.42, .20), (.02, .08)], "bronze", n)
    if s.detail < 2:
        for i in range(3):
            a = 2 * math.pi * i / 3
            s.sweep([vec(math.cos(a) * .30, math.sin(a) * .30, h), vec(math.cos(a) * .20, math.sin(a) * .20, h * .5), vec(math.cos(a) * .42, math.sin(a) * .42, 0)], .035, "bronze", 4)
    if lit:
        embers(s, .36, h + .10)


def embers(s, r, z=0.0):
    s.use("fixed", (1.0, .52, .20))
    s.lathe(vec(0, 0, z), [(r, 0), (r * .7, .10 + r * .1), (.01, .14 + r * .2)], "embers", s.segments(9, 6, 4))


def torch(s, h=2.6, tint=DARK):
    paint(s, tint)
    s.pole(vec(0, 0, 0), vec(0, 0, h), .06, .08, "wood", s.segments(6, 4, 3))
    s.use("fixed", IRON)
    s.lathe(vec(0, 0, h - .1), [(.08, 0), (.20, .22), (.16, .22), (.01, .16)], "iron", s.segments(8, 5, 4))
    embers(s, .16, h + .10)


# Trades --------------------------------------------------------------------------------------------------------------------------------


def stall(s, w=3.4, d=2.2, h=2.7, cloth="player", stripes=LINEN, goods=("fruit", "apples", "grain", "olives"), wood=WOOD, back=True, seed_tables=1):
    """A market stall with a cloth above and full baskets on the counter."""
    s.use("fixed", wood)
    for x in (-w / 2, w / 2):
        s.pole(vec(x, -d / 2, 0), vec(x, -d / 2, h - .1), .075, .065, "wood", s.segments(7, 5, 3))
        s.pole(vec(x, d / 2, 0), vec(x, d / 2, h + .55), .075, .065, "wood", s.segments(7, 5, 3))
    s.bar(vec(-w / 2 - .1, -d / 2, h - .14), vec(w / 2 + .1, -d / 2, h - .14), .09, .09)
    s.bar(vec(-w / 2 - .1, d / 2, h + .55), vec(w / 2 + .1, d / 2, h + .55), .09, .09)
    paint(s, cloth)
    s.awning(vec(-w / 2 - .15, d / 2 + .05, h + .66), X, w + .3, d + .45, .58, posts=False, stripes=stripes)
    s.use("fixed", shade_of(wood, 1.12))
    t = -d / 2 + .55
    s.block(-w / 2 + .05, w / 2 - .05, t - .45, t + .45, .82, .94, "planks", "TBNESW")
    s.block(-w / 2 + .1, w / 2 - .1, t - .40, t - .34, 0, .84, "planks", "SN")
    n = len(goods)
    for i, what in enumerate(goods):
        x = (i + .5) / n * (w - .2) - (w - .2) / 2
        if s.detail == 0:
            with s.here(x, t, .94, 0, (w / n) / 1.05):
                if what in FORMS:
                    vase(s, what, .75, (TERRA, OCHRE, BLACK)[i % 3])
                elif what == "cloth":
                    for k in range(4):
                        s.use("fixed", [(.62, .20, .22), (.20, .32, .50), (.86, .70, .34), (.40, .50, .28)][(k + i) % 4])
                        s.pole(vec(-.4, -.24 + .16 * k, .09), vec(.4, -.24 + .16 * k, .09), .085, .085, "linen", 7, (True, True))
                elif i % 2:
                    crate(s, .85, .7, .26, wood, what)
                else:
                    basket(s, .38, .30, what)
        elif s.detail == 1 and what in GOODS:
            with s.here(x, t, .94):
                heap(s, w / n * .8, .7, .08, what, .2)
    if back and s.detail < 2:
        for i in range(3):
            with s.here((i - 1) * w * .3, d / 2 - .5, 0, s.chance(0, 360)):
                [crate, barrel, sack][i](s)


def cart(s, tint=WOOD, wheels=True, load="hay", w=1.7, length=3.0, r=.85):
    """A two-wheeled cart that rests on its shafts."""
    s.use("fixed", tint)
    z = r + .08
    s.block(-w / 2, w / 2, -length / 2, length / 2, z, z + .10, "planks", "TBNESW")
    for x in (-1, 1):
        s.bar(vec(x * w * .36, -length / 2 - 2.3, .35), vec(x * w * .36, length / 2, z - .05), .12, .13)
        s.block(x * w / 2 - .05, x * w / 2 + .05, -length / 2, length / 2, z + .08, z + .62, "planks", "TBNESW")
    s.block(-w / 2, w / 2, length / 2 - .06, length / 2, z + .08, z + .62, "planks", "TBNESW")
    for x in (-1, 1):
        with s.here(x * (w / 2 + .17), .1, r):
            wheel(s, r, tint=shade_of(tint, .9))
    s.use("fixed", DARK)
    s.pole(vec(-w / 2 - .3, .1, r), vec(w / 2 + .3, .1, r), .07, .07, "wood", s.segments(6, 4, 3))
    if load == "hay":
        with s.here(0, 0, z + .1):
            hay(s, w - .1, length - .2, 1.0)
    elif load == "sacks":
        for i in range(5):
            with s.here((i % 2 - .5) * .7, -length / 2 + .6 + (i // 2) * .8, z + .1, s.chance(0, 90)):
                sack(s)
    elif load == "stones":
        with s.here(0, 0, z + .1, 90):
            blocks(s, 6, .72)
    elif load == "barrels":
        for i in range(4):
            with s.here((i % 2 - .5) * .84, -length / 2 + .7 + (i // 2) * 1.0, z + .1):
                barrel(s, .38, .95)
    elif load == "logs":
        with s.here(0, -.2, z + .1, 90):
            logs(s, 6, length + .8, .24)


def wheel(s, r=.85, spokes=8, tint=WOOD, solid=False, wide=.13):
    """An upright wheel whose axle runs along x."""
    n = s.segments(20, 12, 8)
    s.use("fixed", tint)
    c = lambda q, x: [vec(x, math.cos(2 * math.pi * j / n) * q, math.sin(2 * math.pi * j / n) * q) for j in range(n + 1)]
    u = lambda q, v: [s.spot("wood", 2 * math.pi * q * j / n, v) for j in range(n + 1)]
    h = wide / 2
    inner = r * .80 if not solid else .02
    s.rows([c(r, -h), c(r, h)], [u(r, 0), u(r, wide)])
    s.rows([c(r, h), c(inner, h)], [u(r, 0), u(r, .3)])
    s.rows([c(inner, -h), c(r, -h)], [u(r, 0), u(r, .3)])
    if not solid:
        s.rows([c(inner, h), c(inner, -h)], [u(r, 0), u(r, wide)])
        for i in range(spokes if s.detail < 2 else 4):
            a = 2 * math.pi * i / (spokes if s.detail < 2 else 4)
            s.bar(vec(0, 0, 0), vec(0, math.cos(a) * r * .84, math.sin(a) * r * .84), .07, .09, up=X, ends=False)
    s.pole(vec(-wide, 0, 0), vec(wide, 0, 0), r * .17, r * .17, "wood", s.segments(8, 6, 4), (True, True))
    if s.detail == 0:
        s.use("fixed", IRON)
        s.rows([c(r + .015, -h * .8), c(r + .015, h * .8)], [[s.spot("iron", 2 * math.pi * r * j / n, v) for j in range(n + 1)] for v in (0, wide)])


def anvil(s):
    if s.detail == 2:
        return
    s.use("fixed", DARK)
    s.lathe(vec(0, 0, 0), [(.42, 0), (.40, .62), (.38, .64), (.01, .64)], "bark", s.segments(10, 6))
    s.use("fixed", IRON)
    s.block(-.22, .22, -.14, .14, .62, .74, "iron", taper=.03)
    s.block(-.12, .12, -.09, .09, .73, .88, "iron")
    s.block(-.34, .30, -.14, .14, .87, 1.02, "iron", "TBNESW")
    s.lathe(vec(.30, 0, .95), [(.07, 0), (.05, .18), (.005, .36)], "iron", 6, up=X)


def hearth(s, w=2.4, d=1.8, h=1.1, tint=STONE, chimney=4.5, strip="rubble"):
    """The fire of a smith under a hood."""
    paint(s, tint)
    s.block(-w / 2, w / 2, -d / 2, d / 2, 0, h, strip, "TNESW", cap_strip="stone")
    with s.here(0, -d * .08, h):
        embers(s, min(w, d) * .36, .02)
    s.use("fixed", tint)
    if chimney:
        for x in (-1, 1):
            s.block(x * (w / 2 - .18) - .18, x * (w / 2 - .18) + .18, d / 2 - .8, d / 2, h, h + 1.3, strip, "NESW")
        q = h + 1.3
        s.hexa([(-w / 2, -d / 2 + .2, q), (w / 2, -d / 2 + .2, q), (w / 2, d / 2, q), (-w / 2, d / 2, q)], [(-.45, d / 2 - .9, q + 1.2), (.45, d / 2 - .9, q + 1.2), (.45, d / 2, q + 1.2), (-.45, d / 2, q + 1.2)], strip, "BNESW")
        if chimney > q + 1.2:
            s.block(-.45, .45, d / 2 - .9, d / 2, q + 1.2, chimney, strip, "NESW")
            s.use("fixed", (.06, .05, .05))
            s.poly([(-.45, d / 2 - .9, chimney - .05), (.45, d / 2 - .9, chimney - .05), (.45, d / 2, chimney - .05), (-.45, d / 2, chimney - .05)], "dark")
            s.use("fixed", shade_of(tint, .9))
            s.block(-.55, .55, d / 2 - 1.0, d / 2 + .1, chimney - .25, chimney, "stone", "BNESW")


def bellows(s):
    if s.detail == 2:
        return
    s.use("fixed", (.52, .34, .22))
    s.hexa([(-.35, -.7, .5), (.35, -.7, .5), (.45, .6, .5), (-.45, .6, .5)], [(-.30, -.7, .75), (.30, -.7, .75), (.42, .6, 1.1), (-.42, .6, 1.1)], "leather", "TBNESW")
    s.use("fixed", WOOD)
    for x in (-.4, .4):
        s.bar(vec(x, .4, 0), vec(x, .4, 1.2), .10, .10)


def grindstone(s):
    if s.detail == 2:
        return
    s.use("fixed", WOOD)
    for x in (-.28, .28):
        s.bar(vec(x, -.5, 0), vec(x, 0, .85), .09, .09), s.bar(vec(x, .5, 0), vec(x, 0, .85), .09, .09)
    s.use("fixed", STONE)
    s.lathe(vec(-.10, 0, .85), [(.01, 0), (.46, 0), (.46, .20), (.01, .20)], "stone", s.segments(16, 9), up=X)


SHIELD_KINDS = ["aspis", "round", "thureos", "scutum", "oval", "wicker", "celtic", "hide", "tower", "small"]


def shield(s, kind="round", emblem=0, main="player", second=(.86, .80, .68), r=.62, tint=None):
    """A round shield that hangs on a wall at the origin and looks to -y."""
    n = s.segments(20, 12, 7)
    rings = [(1.0, .0), (.97, .07), (.82, .09), (.45, .17), (.0, .20)] if s.detail == 0 else [(1, .02), (.6, .13), (0, .19)]
    paint(s, tint or main)
    s.emblem = emblem
    at = lambda q, d: [vec(math.cos(2 * math.pi * j / n) * r * q, -d * r * 1.6 - .02, math.sin(2 * math.pi * j / n) * r * q) for j in range(n + 1)]
    s.rows([at(*q) for q in rings], [[(.5 + .485 * q * math.cos(2 * math.pi * j / n), .5 - .485 * q * math.sin(2 * math.pi * j / n)) for j in range(n + 1)] for q, _ in rings], flip=False)
    if s.detail == 0:
        s.use("fixed", BRONZE)
        s.sweep(at(1.0, .03)[:-1], .035, "bronze", 4, up=Y, closed=True)


def oblong(s, emblem=0, w=.72, h=1.25, main="player", power=2.6):
    """A long shield on a wall."""
    paint(s, main)
    s.emblem = emblem
    n = s.segments(20, 12, 8)
    def at(q, d):
        row = []
        for j in range(n + 1):
            a = 2 * math.pi * j / n
            c, z = math.cos(a), math.sin(a)
            m = (abs(c) ** power + abs(z) ** power) ** (-1 / power)
            row.append(vec(c * m * w / 2 * q, -d - .02 - .10 * (1 - (c * m * q) ** 2), z * m * h / 2 * q))
        return row
    rings = [(1.0, 0), (.96, .03), (.5, .04), (0, .05)] if s.detail == 0 else [(1, .01), (0, .05)]
    s.rows([at(*q) for q in rings], [[(.5 + .48 * float(p[0]) / (max(w, h) / 2), .5 - .48 * float(p[2]) / (max(w, h) / 2)) for p in at(*q)] for q in rings])
    if s.detail == 0:
        s.use("fixed", IRON)
        s.lathe(vec(0, -.15, 0), [(.14, 0), (.10, .08), (.01, .11)], "iron", 9, up=-Y)


def spear(s, a, b, tint=PALE, head=IRON, r=.028):
    if s.detail == 2:
        return
    a, b = np.asarray(a, float), np.asarray(b, float)
    s.use("fixed", tint)
    s.pole(a, b, r, r, "wood", 5 if s.detail == 0 else 3, (False, False))
    s.use("fixed", head)
    d = unit(b - a)
    s.lathe(b, [(r * 1.2, 0), (r * 2.4, .12), (.004, .42)], "iron", 4, up=d)


def spear_rack(s, w=2.6, count=8, shields=3, emblems=(0, 5, 8), wood=WOOD, oval=False):
    """Spears that stand in a frame, shields lean against it."""
    s.use("fixed", wood)
    for x in (-w / 2, w / 2):
        s.bar(vec(x, 0, 0), vec(x, 0, 1.9), .12, .12)
        s.bar(vec(x, -.45, .05), vec(x, .45, .05), .10, .10)
    for z in (.45, 1.65):
        s.bar(vec(-w / 2, 0, z), vec(w / 2, 0, z), .09, .11)
    for i in range(count if s.detail == 0 else count // 2):
        x = (i + .5) / (count if s.detail == 0 else count // 2) * w - w / 2
        spear(s, vec(x, -.10, .02), vec(x + s.chance(-.06, .06), .06, s.chance(3.0, 3.6)))
    for i in range(shields if s.detail < 2 else 0):
        with s.here((i + .5) / shields * w - w / 2, -.24, .60, 0, 1.0):
            first = len(s.points)
            oblong(s, emblems[i % len(emblems)]) if oval else shield(s, "round", emblems[i % len(emblems)])
            for k in range(first, len(s.points)):    # leans back
                p = s.points[k]
                s.points[k] = vec(p[0], p[1] + p[2] * .22, p[2])


def armour_stand(s, tint=BRONZE):
    """A post with cuirass and helmet."""
    if s.detail == 2:
        return
    s.use("fixed", WOOD)
    s.bar(vec(0, 0, 0), vec(0, 0, 2.3), .12, .12)
    s.bar(vec(-.5, 0, 1.95), vec(.5, 0, 1.95), .09, .09)
    s.bar(vec(-.35, 0, .05), vec(.35, 0, .05), .12, .10), s.bar(vec(0, -.35, .05), vec(0, .35, .05), .12, .10)
    s.use("fixed", tint)
    s.lathe(vec(0, 0, 1.15), [(.30, 0), (.27, .22), (.37, .62), (.30, .84), (.12, .92)], "bronze", s.segments(12, 7), shape=lambda k, a: 1 - .25 * abs(math.sin(a)))
    s.lathe(vec(0, 0, 2.12), [(.20, 0), (.21, .18), (.15, .36), (.01, .42)], "bronze", s.segments(10, 6))
    s.use("player")
    if s.detail == 0:
        s.sweep([vec(0, -.12, 2.52), vec(0, 0, 2.72), vec(0, .16, 2.66), vec(0, .28, 2.36)], [.05, .09, .09, .04], "fur", 6, up=X)


def butt(s, r=.8, legs=True):
    """An archery target of straw."""
    n = s.segments(18, 10, 7)
    c = vec(0, 0, 1.35)
    lean = unit(vec(0, 1, .18))
    s.use("fixed", STRAW)
    s.lathe(c, [(r * .96, 0), (r, .12), (r * .96, .30), (.01, .32)], "thatch", n, up=lean)
    x, y = X, np.cross(lean, X)
    for k, (q, tint) in enumerate(((1.0, (.90, .84, .70)), (.72, (.70, .20, .14)), (.44, (.90, .84, .70)), (.2, (.16, .24, .42)))):
        s.use("fixed", tint)
        s.poly([c - lean * (.012 + .008 * k) + (x * math.cos(2 * math.pi * j / n) + y * math.sin(2 * math.pi * j / n)) * r * q * .95 for j in range(n)][::-1], "linen") if s.detail < 2 or k == 1 else None
    if legs:
        s.use("fixed", WOOD)
        for q in (-1, 1):
            s.bar(vec(q * r * .7, -.05, 0), vec(q * r * .35, .12, 2.3), .10, .10)
        s.bar(vec(0, 1.1, 0), vec(0, .3, 2.2), .10, .10)
    if s.detail == 0:
        for _ in range(4):
            a, q = s.chance(0, 6.28), s.chance(0, .6) * r
            p = c + x * math.cos(a) * q + y * math.sin(a) * q
            d = unit(-lean + vec(s.chance(-.1, .1), 0, s.chance(.0, .2)))
            s.use("fixed", PALE)
            s.pole(p, p + d * .8, .016, .016, "wood", 3)
            s.use("fixed", (.86, .30, .22))
            s.poly([p + d * .62 + Z * .06, p + d * .8 + Z * .06, p + d * .8 - Z * .06, p + d * .62 - Z * .06], "linen"), s.poly([p + d * .8 + Z * .06, p + d * .62 + Z * .06, p + d * .62 - Z * .06, p + d * .8 - Z * .06], "linen")


def dummy(s, tint=(.80, .68, .44)):
    """A straw man for sword practice."""
    s.use("fixed", WOOD)
    s.bar(vec(0, 0, 0), vec(0, 0, 2.6), .14, .14)
    s.bar(vec(-.85, 0, 1.85), vec(.85, 0, 1.85), .10, .10)
    s.use("fixed", tint)
    n = s.segments(10, 6, 4)
    s.lathe(vec(0, 0, 1.0), [(.18, 0), (.32, .15), (.34, .7), (.26, 1.0), (.10, 1.12)], "thatch", n)
    s.lathe(vec(0, 0, 2.2), [(.08, 0), (.20, .12), (.21, .32), (.10, .48), (.01, .52)], "linen", n)
    for x in (-1, 1):
        s.pole(vec(x * .25, 0, 1.85), vec(x * .82, 0, 1.85), .11, .08, "thatch", s.segments(7, 5, 3))
    with s.here(.78, -.12, 1.6, 0, .75):
        shield(s, "round", 7, tint=(.70, .30, .20))


# Stone and gods ---------------------------------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def _share():
    out = {}
    for i in range(4):
        d = np.load(os.path.join(FOLDER, f"share{i}.npz"))
        out.update({k: d[k] for k in d.files})
    return out


@functools.lru_cache(maxsize=None)
def _beast(name):
    d = np.load(os.path.join(FOLDER, name + ".npz"))
    return {k: d[k] for k in d.files if k[1] == "|"}


NAKED = ("head.m", "neck.m", "torso.m", "arms.m", "legs.m", "feet.bare", "hair.curly")
HERO = NAKED + ("cape.short",)
GODDESS = ("head.f", "neck.f", "arms.f", "gown.peplos", "feet.sandals", "hair.bun_high")
LADY = ("head.f", "neck.f", "arms.f", "gown.sleeved", "mantle.f", "feet.sandals", "hair.bun")
ORATOR = ("head.m", "neck.m", "arms.m", "tunic.long", "mantle.m", "shins.m", "feet.sandals", "hair.short")
SAGE = ORATOR[:-1] + ("hair.curly", "beard.full")
WARRIOR = ("head.m", "neck.m", "arms.m", "legs.m.short", "tunic.short", "cuirass.muscle", "feet.boots", "helmet.attic", "crest.low", "shield.aspis", "weapon.spear")


def person(s, pieces=NAKED, clip="idle.civil", t=.1, size=1.0, tint=MARBLE, strip="marble", metal=None):
    """A figure of stone or bronze in the pose of a movement."""
    detail = {0: 0, 1: 2, 2: 2}[s.detail]
    paint(s, tint)
    for p in ships.figure(tuple(pieces), clip, t, detail):
        pts = np.array(p.points) * size
        first = len(s.points)
        around = np.array(p.uvs)[:, 0]
        s.points += list(pts)
        s.uvs += [(float((q[0] + q[1]) / UNITS), float(-q[2] / UNITS), NUMBER[strip]) for q in pts]
        s.tints += [s.tint] * len(pts)
        s.slots += [SLOT[s.slot]] * len(pts)
        s.bones += [(0, 0, 0, 0)] * len(pts)
        s.weights += [(1.0, 0.0, 0.0, 0.0)] * len(pts)
        s.cells += [s.part] * len(pts)
        base = s.group + 1
        s.smooth += [g + base for g in p.smooth]
        s.faces += [tuple(c + first for c in f) for f in p.faces]
        s.group = base + p.group + 1
        del around


def animal(s, name="lion", size=1.0, tint=MARBLE, strip="marble", lying=False):
    """A beast of stone or metal; its head looks to -y."""
    paint(s, tint)
    d = _beast(name)
    level = s.detail
    pts, idx = d[f"{level}|points"] * size, d[f"{level}|index"]
    if lying:                                    # the legs are folded: everything below the belly is pressed together
        belly = np.percentile(pts[:, 2], 42)
        pts = pts.copy()
        low = pts[:, 2] < belly
        pts[low, 2] = belly * .52 + (pts[low, 2] - belly) * .50 + belly * .0
        pts[:, 2] -= pts[:, 2].min()
    first = len(s.points)
    s.points += list(pts)
    s.uvs += [(float((q[0] + q[1]) / UNITS), float(-q[2] / UNITS), NUMBER[strip]) for q in pts]
    s.tints += [s.tint] * len(pts)
    s.slots += [SLOT[s.slot]] * len(pts)
    s.bones += [(0, 0, 0, 0)] * len(pts)
    s.weights += [(1.0, 0.0, 0.0, 0.0)] * len(pts)
    s.cells += [s.part] * len(pts)
    s.group += 1
    s.smooth += [s.group] * len(pts)
    s.faces += [tuple(int(c) + first for c in f) for f in idx]
    s.group += 1


def pedestal(s, w=1.6, d=None, h=1.2, tint=STONE, strip="stone", inscription=None):
    d = d or w
    paint(s, tint)
    s.block(-w / 2 - .18, w / 2 + .18, -d / 2 - .18, d / 2 + .18, -.3, .26, strip, bevel=.04)
    s.block(-w / 2, w / 2, -d / 2, d / 2, .24, h - .18, strip, "NESW")
    s.block(-w / 2 - .12, w / 2 + .12, -d / 2 - .12, d / 2 + .12, h - .2, h, strip, bevel=.04)
    if inscription and s.detail < 2:
        s.use("fixed", (1, 1, 1))
        s.quad(vec(-w * .42, -d / 2 - .012, h * .40), vec(w * .42, -d / 2 - .012, h * .40), vec(w * .42, -d / 2 - .012, h * .74), vec(-w * .42, -d / 2 - .012, h * .74), inscription)
    return h


def statue(s, pieces=NAKED, clip="idle.spear", t=.1, size=1.15, high=1.3, tint=MARBLE, strip="marble", base=STONE, wide=1.7, **more):
    h = pedestal(s, wide, None, high, base, **more)
    with s.here(0, 0, h):
        person(s, pieces, clip, t, size, tint, strip)


def rider(s, size=1.1, high=1.6, tint=BRONZE, strip="bronze", base=STONE):
    h = pedestal(s, 1.6 * size, 4.6 * size, high, base)
    with s.here(0, 0, h, 0, 1):
        animal(s, "horse", size, tint, strip)
        with s.here(0, .15 * size, 2.05 * size, 0, 1):
            person(s, HERO, "idle.spear", .1, size * .92, tint, strip)


def altar(s, w=2.0, d=1.3, h=1.35, tint=MARBLE, band="palmettes", fire=True):
    paint(s, tint)
    s.block(-w / 2 - .3, w / 2 + .3, -d / 2 - .3, d / 2 + .3, -.3, .22, "stone", bevel=.03)
    s.block(-w / 2, w / 2, -d / 2, d / 2, .2, h - .2, "marble", "NESW")
    s.block(-w / 2 - .12, w / 2 + .12, -d / 2 - .12, d / 2 + .12, h - .22, h, "marble", bevel=.03)
    if band and s.detail < 2:
        s.use("fixed", tint)
        for y in (-1, 1):
            a, b = (vec(-w / 2, y * (d / 2 + .012), h - .55), vec(w / 2, y * (d / 2 + .012), h - .55))
            a, b = (a, b) if y < 0 else (b, a)
            s.quad(a, b, b + Z * .32, a + Z * .32, band)
    if fire:
        with s.here(0, 0, h):
            embers(s, min(w, d) * .34)


def stele(s, h=2.4, w=1.0, tint=STONE, band="glyphs", top="round"):
    paint(s, tint)
    n = 7 if s.detail == 0 else 3
    outline = [(-w / 2, 0), (w / 2, 0)] + ([(w / 2 * math.cos(math.pi * i / n), h - w / 2 + w / 2 * math.sin(math.pi * i / n)) for i in range(n + 1)] if top == "round" else [(w / 2, h * .85), (0, h), (-w / 2, h * .85)])
    f, b = [vec(x, -.14, z) for x, z in outline], [vec(x, .14, z) for x, z in outline]
    s.poly(f, "stone"), s.poly(b[::-1], "stone")
    for i in range(1, len(f)):
        j = (i + 1) % len(f)
        s.poly([f[i], b[i], b[j], f[j]], "stone")
    if s.detail < 2 and band:
        k = max(1, int((h - w * .6) / .5))
        for i in range(k):
            z = .3 + i * .5
            s.quad(vec(-w * .42, -.155, z), vec(w * .42, -.155, z), vec(w * .42, -.155, z + .44), vec(-w * .42, -.155, z + .44), band)


def obelisk(s, h=9.0, w=1.2, tint=(.78, .56, .44), tip=GOLD, band="glyphs"):
    paint(s, STONE)
    s.block(-w * .9, w * .9, -w * .9, w * .9, -.3, .8, "stone", bevel=.05)
    s.use("fixed", tint)
    q = w * .36
    body = h * .92
    s.hexa([(-w / 2, -w / 2, .8), (w / 2, -w / 2, .8), (w / 2, w / 2, .8), (-w / 2, w / 2, .8)], [(-q, -q, body), (q, -q, body), (q, q, body), (-q, q, body)], "stone", "NESW")
    s.use("fixed", tip)
    top = [vec(-q, -q, body), vec(q, -q, body), vec(q, q, body), vec(-q, q, body)]
    for i in range(4):
        s.poly([top[i], top[(i + 1) % 4], vec(0, 0, h)], "bronze")
    if s.detail < 2 and band:
        s.use("fixed", tint)
        count = int((body - 1.4) / .9)
        for k in range(count):
            z0 = 1.1 + k * .9
            for i in range(4):
                a = turned(z=90 * i)
                r = lambda z: w / 2 + (q - w / 2) * (z - .8) / (body - .8) + .012
                e = r(z0) * .62
                s.signs(a @ vec(-e, -r(z0), z0), a @ vec(e, -r(z0), z0), a @ vec(e, -r(z0 + .8), z0 + .8), a @ vec(-e, -r(z0 + .8), z0 + .8), band)


def pool(s, w=4.0, d=3.0, tint=STONE, water=(.18, .42, .44), rim=.35, high=.45, lilies=True, strip="stone"):
    paint(s, tint)
    for x0, x1, y0, y1 in ((-w / 2 - rim, w / 2 + rim, -d / 2 - rim, -d / 2), (-w / 2 - rim, w / 2 + rim, d / 2, d / 2 + rim), (-w / 2 - rim, -w / 2, -d / 2, d / 2), (w / 2, w / 2 + rim, -d / 2, d / 2)):
        s.block(x0, x1, y0, y1, -.2, high, strip, bevel=.04)
    s.use("fixed", water)
    s.quad(vec(-w / 2, -d / 2, high - .15), vec(w / 2, -d / 2, high - .15), vec(w / 2, d / 2, high - .15), vec(-w / 2, d / 2, high - .15), "water", 3, 3)
    if lilies and s.detail == 0:
        for _ in range(int(w * d * .9)):
            x, y, r = s.chance(-w / 2 + .3, w / 2 - .3), s.chance(-d / 2 + .3, d / 2 - .3), s.chance(.14, .26)
            s.use("fixed", shade_of((.32, .52, .24), s.chance(.8, 1.2)))
            a0 = s.chance(0, 6.28)
            s.poly([vec(x, y, high - .13)] + [vec(x + r * math.cos(a0 + .35 + 5.6 * i / 7), y + r * math.sin(a0 + .35 + 5.6 * i / 7), high - .13) for i in range(8)], "leaf")
            if s.chance() < .3:
                s.use("fixed", (.94, .66, .74))
                for k in range(5):
                    a = 1.257 * k
                    s.poly([vec(x, y, high - .11), vec(x + .12 * math.cos(a), y + .12 * math.sin(a), high - .02), vec(x + .12 * math.cos(a + .7), y + .12 * math.sin(a + .7), high - .02)], "leaf")


def fountain(s, r=1.8, tint=MARBLE, water=(.22, .46, .48)):
    paint(s, tint)
    n = s.segments(20, 12, 8)
    s.lathe(vec(0, 0, 0), [(r * 1.05, -.2), (r * 1.05, .12), (r, .16), (r, .56), (r * 1.06, .62), (r * 1.06, .70), (r * .88, .70), (r * .86, .4)], "marble", n)
    s.lathe(vec(0, 0, .3), [(.34, 0), (.22, .3), (.26, .9), (.22, 1.0), (r * .52, 1.25), (r * .55, 1.38), (r * .48, 1.36), (.05, 1.18)], "marble", n)
    s.lathe(vec(0, 0, 1.4), [(.14, 0), (.10, .3), (.20, .5), (.01, .75)], "marble", s.segments(10, 6, 4))
    s.use("fixed", water)
    s.lathe(vec(0, 0, .55), [(r * .9, 0), (.2, .01)], "water", n)
    s.lathe(vec(0, 0, 1.60), [(r * .49, 0), (.1, .01)], "water", n)


def tripod(s, size=1.0, tint=BRONZE):
    paint(s, tint)
    s.lathe(vec(0, 0, 1.5 * size), [(.10 * size, -.1 * size), (.46 * size, .10 * size), (.56 * size, .42 * size), (.50 * size, .42 * size), (.05 * size, .1 * size)], "bronze", s.segments(14, 8, 5))
    for i in range(3):
        a = 2 * math.pi * i / 3 + .3
        d = vec(math.cos(a), math.sin(a), 0)
        s.bar(d * .56 * size, d * .48 * size + Z * 1.9 * size, .08 * size, .08 * size, "bronze")
        if s.detail == 0:
            c = d * .48 * size + Z * 2.08 * size
            side = np.cross(Z, d)
            s.sweep([c + (side * math.cos(q) + Z * math.sin(q)) * .20 * size for q in np.linspace(0, 6.28, 10)[:-1]], .025 * size, "bronze", 4, up=d, closed=True)


# Harbour -----------------------------------------------------------------------------------------------------------------------------------


def crane(s, h=7.0, reach=4.5, wood=WOOD, wheel_=True, load="blocks", turn=0):
    """A lifting beam with a tread wheel; reaches out to -y."""
    s.use("fixed", wood)
    foot = 1.4
    for x in (-1, 1):
        s.bar(vec(x * foot, foot * .9, 0), vec(x * .16, 0, h * .62), .24, .24)
        s.bar(vec(x * foot, -foot * .7, 0), vec(x * .16, 0, h * .62), .24, .24)
        s.bar(vec(x * foot, -foot * .8, .12), vec(x * foot, foot * 1.0, .12), .22, .22)
    s.bar(vec(-foot, foot * .9, .3), vec(foot, foot * .9, .3), .2, .2)
    tip = vec(0, -reach, h)
    s.bar(vec(0, reach * .35, h * .48), tip, .30, .34)
    s.use("fixed", (.78, .64, .42))
    s.pole(vec(0, reach * .35, h * .5), vec(0, foot * .8, 1.4), .04, .04, "rope", 4)
    low = h * .38
    s.pole(tip, vec(0, -reach, low + 1.0), .035, .035, "rope", 4)
    s.use("fixed", IRON)
    s.lathe(tip + vec(-.12, 0, -.1), [(.01, 0), (.26, 0), (.20, .12), (.26, .24), (.01, .24)], "wood", s.segments(12, 7, 5), up=X)
    if wheel_:
        with s.here(0, foot * .95, 1.35):
            wheel(s, 1.25, 10, shade_of(wood, .92), wide=.7)
    if load == "blocks":
        with s.here(0, -reach, low):
            s.use("fixed", STONE)
            s.block(-.55, .55, -.4, .4, 0, .7, "stone", "TBNESW")
    elif load == "bale":
        with s.here(0, -reach, low):
            bale(s)
    s.use("fixed", (.78, .64, .42))
    if s.detail < 2 and load:
        for x in (-.5, .5):
            s.pole(vec(x, -reach, low + .68), vec(0, -reach, low + 1.1), .03, .03, "rope", 4)


def boat(s, length=5.0, wide=1.7, tint=(.52, .36, .22), stripe="player", oars=True, swim=True):
    """A small open boat with its bow to -y."""
    if swim:
        phase = int(s.chance(0, 255))
        s.sway = lambda p: (4, 0, phase, 0)
    m, k = (9, 6) if s.detail == 0 else ((6, 4) if s.detail == 1 else (4, 2))
    def rib(t, grow=0.0):
        y = (t - .5) * length
        b = wide / 2 * (1 - abs(2 * t - 1) ** 2.4) ** .8 + .02
        keel = -.30 + .55 * abs(2 * t - 1) ** 3
        top = .48 + .42 * abs(2 * t - 1) ** 2.2
        return [vec(-(b + grow) * math.cos(math.pi * i / (2 * k)), y, top - (top - keel + grow) * math.sin(math.pi * i / (2 * k)) ** .8) if i <= k else vec((b + grow) * math.cos(math.pi * (2 * k - i) / (2 * k)), y, top - (top - keel + grow) * math.sin(math.pi * (2 * k - i) / (2 * k)) ** .8) for i in range(2 * k + 1)]
    out_ = [rib(j / m, .05) for j in range(m + 1)]
    in_ = [rib(j / m) for j in range(m + 1)]
    s.use("fixed", tint)
    uv = [[s.spot("wood", p[1], i * .22) for i, p in enumerate(r)] for r in out_]
    s.rows(out_, uv, flip=False)
    s.use("fixed", shade_of(tint, 1.12))
    s.rows(in_, uv, flip=True)
    if stripe:
        paint(s, stripe)
        for side in (0, -1):
            top = [r[side] + Z * .02 for r in out_]
            low = [r[side] - Z * .14 + vec((-.03 if side == 0 else .03), 0, 0) for r in out_]
            s.rows([top, low], [[s.spot("wood", p[1], v) for p in top] for v in (0, .15)], flip=side == 0)
    s.use("fixed", shade_of(tint, .85))
    for side in (0, -1):
        s.sweep([(a[side] + b[side]) / 2 + Z * .03 for a, b in zip(out_, in_)], .06, "wood", 4, up=Z)
    for t in (.3, .5, .7):
        r = rib(t)
        z = .22
        s.bar(vec(r[0][0] * .96, r[0][1], z), vec(r[-1][0] * .96, r[0][1], z), .34, .06)
    if oars and s.detail < 2:
        s.use("fixed", PALE)
        for x in (-1, 1):
            s.pole(vec(x * .25, -length * .28, .34), vec(x * .32, length * .32, .50), .035, .03, "wood", 5)
            s.block(x * .32 - .09, x * .32 + .09, length * .32, length * .32 + .55, .49, .52, "wood", "TBNESW")
    s.sway = None


def fish_rack(s, w=3.0, h=2.0, rows=2):
    """Fish that dry on lines."""
    s.use("fixed", GREY)
    for x in (-w / 2, w / 2):
        for y in (-.5, .5):
            s.bar(vec(x, y, 0), vec(x, y * .1, h + .15), .09, .09)
    for r in range(rows):
        z = h - r * .8
        s.use("fixed", GREY)
        s.bar(vec(-w / 2 - .1, 0, z), vec(w / 2 + .1, 0, z), .06, .06)
        if s.detail == 0:
            for i in range(int(w / .24)):
                x = -w / 2 + .15 + i * .24
                s.use("fixed", shade_of((.70, .72, .74), s.chance(.75, 1.1)))
                l = s.chance(.42, .58)
                s.lathe(vec(x, 0, z - .05 - l), [(.10, -.10), (.02, 0), (.07, l * .4), (.06, l * .7), (.01, l)], "skin", 5, shape=lambda k, a: 1 if abs(math.cos(a)) > .5 else .45)


def net(s, w=2.4, h=1.6, tint=(.66, .58, .42)):
    """A net that dries over a bar."""
    s.use("fixed", GREY)
    for x in (-w / 2, w / 2):
        s.bar(vec(x, 0, 0), vec(x, 0, h + .1), .09, .09)
    s.bar(vec(-w / 2 - .1, 0, h), vec(w / 2 + .1, 0, h), .07, .07)
    s.use("fixed", tint)
    if s.detail == 0:
        for side in (-1, 1):
            at = lambda u, v: vec((u - .5) * w * .92, side * (.05 + .55 * v), h - v * h * .92 - .12 * math.sin(u * 9) * v)
            for k in range(10):
                u = k / 9
                s.sweep([at(u, v) for v in (0, .35, .7, 1)], .014, "rope", 3, caps=False)
            for k in range(1, 7):
                s.sweep([at(u, k / 6) for u in (0, .25, .5, .75, 1)], .014, "rope", 3, caps=False)
    elif s.detail == 1:
        s.quad(vec(-w * .46, -.6, .1), vec(w * .46, -.6, .1), vec(w * .46, -.05, h), vec(-w * .46, -.05, h), "wicker")


def bollard(s, tint=DARK, h=.9):
    s.use("fixed", tint)
    s.pole(vec(0, 0, -.5), vec(0, 0, h), .20, .22, "bark", s.segments(8, 5, 4))
    if s.detail == 0:
        s.use("fixed", (.78, .64, .42))
        for k in range(3):
            s.lathe(vec(0, 0, h * .45 + k * .09), [(.22, 0), (.27, .045), (.22, .09)], "rope", 9)


def anchor_(s, tint=IRON):
    if s.detail == 2:
        return
    s.use("fixed", tint)
    s.bar(vec(0, 0, .1), vec(0, .5, 1.7), .10, .10, "iron")
    s.sweep([vec(-.7, .1, .55), vec(-.4, -.02, .12), vec(0, -.05, .02), vec(.4, -.02, .12), vec(.7, .1, .55)], [.03, .07, .08, .07, .03], "iron", 5, up=Y)
    s.use("fixed", WOOD)
    s.bar(vec(-.6, .45, 1.5), vec(.6, .45, 1.5), .12, .12)


# Camp ---------------------------------------------------------------------------------------------------------------------------------------


def tent(s, w=3.4, d=4.4, h=2.8, cloth=LINEN, trim="player", open_=True, side=.7, wood=WOOD):
    """A ridge tent with low sides, its entrance to -y."""
    paint(s, cloth)
    k = 5 if s.detail == 0 else 1
    for q in (-1, 1):
        rows, uvs = [], []
        for t in ((0, .4, .75, 1.0) if s.detail < 2 else (0, 1)):
            x = q * w / 2 * t
            z = h + (side - h) * t - (.12 * math.sin(math.pi * t) if s.detail < 2 else 0)
            rows.append([vec(x, -d / 2 + d * i / k, z + (.05 * (i % 2) * math.sin(math.pi * t))) for i in range(k + 1)])
            uvs.append([s.spot("linen", d * i / k, t * w / 2 * 1.4) for i in range(k + 1)])
        rows.append([p * (1, 1, 0) + vec(q * .12, 0, .02) for p in rows[-1]])
        uvs.append([s.spot("linen", d * i / k, w * .7 + side) for i in range(k + 1)])
        s.rows(rows, uvs, flip=q > 0)
        if s.detail < 2:
            s.rows([[p - vec(q * .03, 0, .03) for p in r] for r in rows], uvs, flip=q < 0)
    for y, o in ((-d / 2, 1), (d / 2, -1)):
        half = [vec(-w / 2, y, 0), vec(0, y, 0), vec(0, y, h), vec(-w / 2, y, side)], [vec(0, y, 0), vec(w / 2, y, 0), vec(w / 2, y, side), vec(0, y, h)]
        for i, piece_ in enumerate(half):
            if y < 0 and open_:
                piece_ = [vec(-w / 2, y, 0), vec(-w * .20, y - .1, 0), vec(0, y, h), vec(-w / 2, y, side)] if i == 0 else [vec(w * .20, y - .1, 0), vec(w / 2, y, 0), vec(w / 2, y, side), vec(0, y, h)]
            s.poly(piece_[::o], "linen")
    if open_:
        s.use("fixed", (.16, .12, .10))
        s.poly([vec(-w * .3, -d / 2 + .15, 0), vec(w * .3, -d / 2 + .15, 0), vec(0, -d / 2 + .15, h * .97)], "dark")
    s.use("fixed", wood)
    for y in (-d / 2 - .02, d / 2 + .02):
        s.pole(vec(0, y, 0), vec(0, y, h + .35), .06, .05, "wood", s.segments(6, 4, 3))
    if s.detail == 0:
        for q in (-1, 1):
            for i in range(4):
                y = -d / 2 + d * i / 3
                a, b = vec(q * w / 2, y, side), vec(q * (w / 2 + .9), y + (i - 1.5) * .1, .02)
                s.use("fixed", (.78, .68, .48))
                s.pole(a, b, .018, .018, "rope", 3, (False, False))
                s.use("fixed", wood)
                s.bar(b - Z * .1, b + vec(q * .05, 0, .22), .05, .05)
    if trim:
        paint(s, trim)
        for q in (-1, 1):
            a, b = vec(q * w / 2, -d / 2, side), vec(q * w / 2, d / 2, side)
            a, b = (a, b) if q > 0 else (b, a)
            s.cloth(a + Z * .03, b - a, d, .24, folds=6)


def pavilion(s, w=5.0, d=5.0, h=4.4, eave=2.5, cloth="player", second=LINEN, wood=WOOD):
    """A large tent on poles with hanging sides."""
    c = [vec(-w / 2, -d / 2, eave), vec(w / 2, -d / 2, eave), vec(w / 2, d / 2, eave), vec(-w / 2, d / 2, eave)]
    top = vec(0, 0, h)
    k = 6 if s.detail == 0 else 2
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        rows, uvs = [], []
        for t in (0, .35, .7, .97):
            rows.append([a + (b - a) * j / k + (top - (a + (b - a) * j / k)) * t - Z * (.35 * math.sin(math.pi * t) - .06 * (j % 2) * (1 - t)) for j in range(k + 1)])
            uvs.append([s.spot("linen", j / k * w, -t * w * .6) for j in range(k + 1)])
        paint(s, cloth)
        s.rows(rows, uvs)
        s.rows([[p - Z * .03 for p in r] for r in rows], uvs, flip=True)
        paint(s, second)
        s.cloth(a + Z * .03, b - a, float(np.linalg.norm(b - a)), .5, folds=8)
        if i:
            s.cloth(a - (b - a) * .0 + Z * .0, b - a, float(np.linalg.norm(b - a)), eave - .04, folds=10, deep=.12)
    s.use("fixed", wood)
    for p in c:
        s.pole(p * (1, 1, 0), p + Z * .1, .08, .07, "wood", s.segments(6, 4, 3))
    s.pole(vec(0, 0, 0), vec(0, 0, h + .5), .09, .07, "wood", s.segments(6, 4, 3))
    s.use("fixed", GOLD)
    s.ball(vec(0, 0, h + .55), .16, "bronze")


def campfire(s, r=.8, lit=True, kettle=False):
    s.use("fixed", STONE)
    n = 9 if s.detail == 0 else 5
    for i in range(n):
        a = 2 * math.pi * i / n
        s.use("fixed", shade_of(STONE, s.chance(.7, 1.05)))
        s.ball(vec(math.cos(a) * r, math.sin(a) * r, .12), r * .24, "rock", .15, 6 if s.detail == 0 else 4)
    s.use("fixed", (.20, .15, .12))
    for i in range(5 if s.detail < 2 else 0):
        a = 2 * math.pi * i / 5 + .3
        s.pole(vec(math.cos(a) * r * .7, math.sin(a) * r * .7, .08), vec(0, 0, r * .75), .07, .05, "bark", 5)
    if lit:
        embers(s, r * .55, .04)
    if kettle:
        s.use("fixed", WOOD)
        for i in range(3):
            a = 2 * math.pi * i / 3
            s.pole(vec(math.cos(a) * r * 1.4, math.sin(a) * r * 1.4, 0), vec(0, 0, 2.4), .05, .04, "wood", 5)
        s.use("fixed", (.20, .20, .21))
        s.pole(vec(0, 0, 1.3), vec(0, 0, 2.35), .015, .015, "iron", 3)
        s.lathe(vec(0, 0, .75), [(.10, 0), (.36, .18), (.40, .42), (.34, .56), (.36, .60), (.30, .58)], "iron", s.segments(12, 7, 5))


def palisade(s, a, b, high=3.4, r=.24, tint=(.50, .37, .26), sharp=True, rails=True, wild=.10, z=0.0, strip="bark"):
    """A row of pointed trunks from a to b (x, y)."""
    a, b = vec(*a[:2], z), vec(*b[:2], z)
    length = float(np.linalg.norm(b - a))
    d = (b - a) / length
    n = max(1, round(length / (r * (1.96 if s.detail == 0 else 2.4 if s.detail == 1 else 4.5))))
    for i in range(n):
        q = r * (length / n / (r * 2)) * s.chance(.92, 1.10)
        p = a + d * (i + .5) * length / n + np.cross(d, Z) * s.chance(-.05, .05)
        h = high * s.chance(1 - wild, 1.0)
        s.use("fixed", shade_of(tint, s.chance(.78, 1.16)))
        k = s.segments(7, 5, 4)
        s.pole(p - Z * .8, p + Z * (h - r * 2.2 if sharp else h), q, q * .94, strip, k, (False, not sharp))
        if sharp:
            s.use("fixed", shade_of((.82, .66, .44), s.chance(.8, 1.05)))
            s.pole(p + Z * (h - r * 2.2), p + Z * h, q * .94, .03, "wood", k, (False, False))
    if rails and s.detail < 2:
        out = np.cross(d, Z)
        s.use("fixed", shade_of(tint, .85))
        for t in (.30, .72):
            s.pole(a - out * r * 1.2 + Z * high * t, b - out * r * 1.2 + Z * high * t, r * .42, r * .42, strip, 5)


def fence(s, a, b, high=1.3, tint=GREY, rails=2, step=2.0, strip="wood", wicker=False):
    """A light fence from a to b (x, y)."""
    a, b = vec(*a[:2], 0), vec(*b[:2], 0)
    length = float(np.linalg.norm(b - a))
    d = (b - a) / length
    n = max(1, round(length / step))
    for i in range(n + 1):
        p = a + d * length * i / n
        s.use("fixed", shade_of(tint, s.chance(.82, 1.12)))
        s.pole(p - Z * .3, p + Z * high * s.chance(1.0, 1.12) + d * s.chance(-.06, .06), .09, .08, strip, s.segments(6, 4, 3))
    if wicker:
        s.use("fixed", shade_of(tint, 1.05))
        s.quad(a + np.cross(d, Z) * .04, b + np.cross(d, Z) * .04, b + np.cross(d, Z) * .04 + Z * high * .92, a + np.cross(d, Z) * .04 + Z * high * .92, "wicker", max(1, n), 1)
        s.quad(b - np.cross(d, Z) * .04, a - np.cross(d, Z) * .04, a - np.cross(d, Z) * .04 + Z * high * .92, b - np.cross(d, Z) * .04 + Z * high * .92, "wicker", max(1, n), 1)
        return
    for i in range(n):
        for k in range(rails):
            z = high * (k + .7) / rails
            s.use("fixed", shade_of(tint, s.chance(.82, 1.12)))
            s.pole(a + d * (length * i / n - .15) + Z * (z + s.chance(-.06, .06)), a + d * (length * (i + 1) / n + .15) + Z * (z + s.chance(-.06, .06)), .055, .05, strip, s.segments(5, 4, 3))


def laundry(s, w=3.4, h=2.3, colours=("player", LINEN, (.72, .44, .30), LINEN)):
    s.use("fixed", GREY)
    for x in (-w / 2, w / 2):
        s.pole(vec(x, 0, 0), vec(x, 0, h), .06, .05, "wood", s.segments(6, 4, 3))
    s.use("fixed", (.78, .68, .48))
    s.pole(vec(-w / 2, 0, h - .05), vec(w / 2, 0, h - .05), .015, .015, "rope", 3)
    x = -w / 2 + .15
    for c in colours:
        k = s.chance(.55, .85)
        if x + k > w / 2:
            break
        paint(s, c)
        s.cloth(vec(x, 0, h - .06), X, k, s.chance(.7, 1.2), folds=4)
        x += k + .1


def beehive(s, tint=STRAW):
    if s.detail == 2:
        return
    s.use("fixed", WOOD)
    s.block(-.45, .45, -.4, .4, .35, .45, "wood", "TBNESW")
    for x in (-.35, .35):
        s.bar(vec(x, 0, 0), vec(x, 0, .36), .10, .10)
    s.use("fixed", tint)
    s.lathe(vec(0, 0, .45), [(.36, 0), (.40, .2), (.36, .45), (.22, .66), (.01, .76)], "rope", s.segments(12, 7))
    s.use("fixed", (.05, .04, .03))
    s.poly([vec(-.08, -.405, .5), vec(.08, -.405, .5), vec(.08, -.40, .62), vec(-.08, -.40, .62)], "dark")


def oven(s, r=1.0, tint=(.80, .66, .48)):
    """A dome of clay for bread."""
    paint(s, tint)
    s.lathe(vec(0, 0, 0), [(r * 1.15, 0), (r * 1.15, .35), (r, .38), (r * .96, .8), (r * .72, 1.25), (r * .3, 1.5), (.01, 1.55)], "daub", s.segments(16, 9, 6))
    s.use("fixed", (.06, .04, .03))
    s.poly([vec(-.28, -r * 1.01, .42), vec(.28, -r * 1.01, .42), vec(.24, -r * .97, .80), vec(0, -r * .93, .92), vec(-.24, -r * .97, .80)], "dark")
    s.use("fixed", shade_of(tint, .8))
    for x in (-.36, .36):
        s.bar(vec(x, -r * 1.02, .38), vec(x * .9, -r * .98, .9), .14, .2, "stone")


def millstone(s, tint=STONE):
    paint(s, tint)
    n = s.segments(14, 8, 6)
    s.lathe(vec(0, 0, 0), [(.95, 0), (.95, .4), (.80, .44), (.01, .5)], "stone", n)
    s.lathe(vec(0, 0, .45), [(.40, 0), (.62, .5), (.60, .56), (.38, .5), (.05, .2)], "rock", n)
    s.use("fixed", WOOD)
    s.bar(vec(-1.5, 0, .8), vec(1.5, 0, .8), .10, .10)


def rug(s, w=1.4, d=2.2, tint=(.62, .20, .14)):
    s.use("fixed", tint)
    s.block(-w / 2, w / 2, -d / 2, d / 2, 0, .04, "carpet")


def garden(s, w=3.0, d=2.0, rows=4, kinds=((.40, .58, .24), (.52, .62, .26)), blossom=.1, soil=(.44, .31, .21)):
    """A bed with rows of vegetables."""
    s.use("fixed", soil)
    s.quad(vec(-w / 2, -d / 2, .07), vec(w / 2, -d / 2, .07), vec(w / 2, d / 2, .07), vec(-w / 2, d / 2, .07), "soil")
    s.use("fixed", STONE)
    if s.detail == 0:
        for a, b in ((vec(-w / 2, -d / 2, .06), vec(w / 2, -d / 2, .06)), (vec(w / 2, -d / 2, .06), vec(w / 2, d / 2, .06)), (vec(w / 2, d / 2, .06), vec(-w / 2, d / 2, .06)), (vec(-w / 2, d / 2, .06), vec(-w / 2, -d / 2, .06))):
            s.bar(a, b, .14, .22, "stone")
    for r in range(rows):
        y = (r + .5) / rows * d - d / 2
        n = int(w / .5)
        for i in range(n if s.detail == 0 else max(1, n // 3)):
            s.bush(vec((i + .5) / n * w - w / 2 if s.detail == 0 else (i + .5) / max(1, n // 3) * w - w / 2, y, .20), .20 if s.detail == 0 else .30, 16, blossom, greens=[kinds[r % len(kinds)]], size=.22)


def pergola(s, w=3.0, d=3.0, h=2.9, wood=WOOD, vine=True, blossom=.10):
    s.use("fixed", wood)
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2):
            s.bar(vec(x, y, 0), vec(x, y, h), .14, .14)
        s.bar(vec(x, -d / 2 - .3, h + .06), vec(x, d / 2 + .3, h + .06), .13, .13)
    n = int(d / .6) + 1
    for i in range(n if s.detail < 2 else 2):
        y = -d / 2 + d * i / max((n if s.detail < 2 else 2) - 1, 1)
        s.bar(vec(-w / 2 - .3, y, h + .16), vec(w / 2 + .3, y, h + .16), .08, .08)
    if vine:
        for _ in range(int(w * d * .9)):
            s.bush(vec(s.chance(-w / 2, w / 2), s.chance(-d / 2, d / 2), h + .22), .48, 16, blossom, flat=.45, size=.34)


def tree_of(s, h=5.0, r=1.7, trunk=.22, tint=(.44, .33, .24), greens=None, blossom=0.0, kind="round"):
    """A small tree of single leaves for courtyards."""
    s.use("fixed", tint)
    s.sweep([vec(0, 0, -.2), vec(.1, .05, h * .3), vec(-.08, .1, h * .62)], [trunk * 1.2, trunk, trunk * .6], "bark", s.segments(8, 5, 4), up=X)
    if kind == "cypress":
        for i in range(9):
            t = i / 8
            s.bush(vec(0, 0, h * (.16 + .80 * t)), r * .5 * (1 - .82 * t) + .12, 46, blossom, flat=1.6, size=.42, greens=greens or [(.18, .32, .16), (.22, .36, .18), (.15, .27, .14)])
        return
    for i in range(7):
        a = 2 * math.pi * i / 6
        q = r * .55 if i < 6 else 0
        c = vec(math.cos(a) * q, math.sin(a) * q, h * .74 + s.chance(-.25, .25) + (r * .35 if i == 6 else 0))
        s.use("fixed", tint)
        s.pole(vec(-.05, .08, h * .52), c, trunk * .4, trunk * .15, "bark", 4, (False, False)) if s.detail < 2 else None
        s.bush(c, r * .62, 60, blossom, flat=.8, size=.52, greens=greens)


def palm_of(s, h=6.5, tint=(.52, .40, .28), leaves=11, green=(.36, .50, .20), dates=True):
    """A palm tree with bent fronds."""
    s.use("fixed", tint)
    s.sweep([vec(0, 0, -.2), vec(.12, 0, h * .35), vec(.30, .05, h * .7), vec(.38, .08, h)], [.34, .25, .22, .26], "shingles", s.segments(9, 6, 4), up=Y)
    top = vec(.38, .08, h)
    n = leaves if s.detail == 0 else leaves * 2 // 3
    phase = int(s.chance(0, 255))
    for i in range(n):
        a = 2 * math.pi * i / n + s.chance(-.15, .15)
        d = vec(math.cos(a), math.sin(a), 0)
        up = s.chance(.15, .95)
        length = s.chance(2.5, 3.2)
        side = np.cross(Z, d)
        k = 9 if s.detail == 0 else 4
        path = [top + d * length * t * (1 - .12 * up * t) + Z * (up * 1.5 * t - (1.4 + up * .5) * t * t) for t in np.linspace(0, 1, k + 1)]
        s.sway = lambda p: (2, int(min(np.linalg.norm(p - top) / 3, 1) * 110), phase, 0)
        s.use("fixed", shade_of(green, s.chance(.8, 1.15)))
        if s.detail == 0:
            for j in range(1, k + 1):
                p = path[j]
                along = unit(path[j] - path[j - 1])
                for q in (-1, 1):
                    for f in (0, .5):
                        b = p - (path[j] - path[j - 1]) * f
                        l = .85 * math.sin(math.pi * (.15 + .8 * (j - f) / k)) + .12
                        e = b + unit(side * q + along * .75 - Z * .38) * l
                        s.poly([b - along * .055, e, b + along * .055] if q > 0 else [b + along * .055, e, b - along * .055], "leaf")
                        s.poly([b + along * .055, e, b - along * .055] if q > 0 else [b - along * .055, e, b + along * .055], "leaf")
        else:
            for q in (-1, 1):
                w = [.10, .62, .70, .55, .05][:k + 1]
                r0, r1 = path, [p + (side * q - Z * .35) * w[min(j, 4)] for j, p in enumerate(path)]
                uv = [[s.spot("leaf", j * .5, v) for j in range(k + 1)] for v in (0, .6)]
                s.rows([r0, r1], uv), s.rows([r0, r1], uv, flip=True)
        s.sway = None
    if dates and s.detail < 2:
        s.use("fixed", (.62, .34, .14))
        for i in range(4):
            a = 1.57 * i + .6
            s.ball(top + vec(math.cos(a) * .35, math.sin(a) * .35, -.45), .24, "fruit", 0, 6, 1.5)
