"""Round houses under thatch, granaries of clay and basketwork: from the Nile to the northern isles."""
import math

import things as t
from grammar import door, drape, window
from kit import Z, shade_of, vec
from rig import unit


def hut(s, st, r=3.4, h=2.9, rise=None, turn=0.0, doors=(0,), panes=(), door_w=1.7, door_h=2.8, wall=None, tint=None, band=None, roof=None, roof_tint=None, over=1.0, sides=None, power=.92, porch=0.0, posts=False, base=True, knot=True, x=0.0, y=0.0, z=0.0, look=None, top=0.0, lean=0.0):
    """A round house at (x, y); `doors` and `panes` are directions in degrees, 0 looks to the front. `band`: (strip, tint, from, to) painted around. Gives the height of the tip."""
    wall, tint = wall or st.wall, tint or st.wall_tint
    rise = rise if rise is not None else r * 1.15
    with s.here(x, y, z, turn):
        n = sides or s.segments(16, 10, 7)
        half = math.asin(min((door_w / 2 + .32) / r, .9))                # half the angle a door takes
        marks = sorted((math.radians(a - 90) % (2 * math.pi), i) for i, a in enumerate(doors))
        corners, kinds = [], []
        if not marks:
            corners = [2 * math.pi * i / n for i in range(n)]
            kinds = [None] * n
        for k, (a, i) in enumerate(marks):
            b = marks[(k + 1) % len(marks)][0] + (2 * math.pi if k == len(marks) - 1 else 0)
            corners.append(a - half), kinds.append(i)
            m = max(2, round(n * (b - a - 2 * half) / (2 * math.pi)))
            for j in range(m):
                corners.append(a + half + (b - a - 2 * half) * j / m), kinds.append(None)
        point = lambda a: (r * math.cos(a), r * math.sin(a))
        want = {}
        for a in panes:
            q = math.radians(a - 90) % (2 * math.pi)
            best = min((abs(((corners[j] + (corners[(j + 1) % len(corners)] - corners[j]) % (2 * math.pi) / 2) - q + math.pi) % (2 * math.pi) - math.pi), j) for j in range(len(corners)) if kinds[j] is None)
            want[best[1]] = True
        for j, a in enumerate(corners):
            b = corners[(j + 1) % len(corners)]
            p, q = point(a), point(b)
            long = math.dist(p, q)
            holes = []
            if kinds[j] is not None:
                holes = [dict(door(st, 0, door_w, door_h, look=look or st.door), s=long / 2)]
                if long < door_w + .1:
                    holes[0]["w"] = long - .1
            elif want.get(j) and s.detail < 2:
                holes = [dict(window(st, 0, h * .45, min(.7, long * .6), .8), s=long / 2)]
            s.use("fixed", tint), s.wall(p, q, -.8, h, wall, holes, batter=lean)
            if base and st.base:
                a_, b_ = (p[0] * (1 + .10 / r), p[1] * (1 + .10 / r)), (q[0] * (1 + .10 / r), q[1] * (1 + .10 / r))
                if kinds[j] is None:
                    s.use("fixed", st.base_tint), s.wall(a_, b_, -1.0, .5, st.base)
            if band and kinds[j] is None and s.detail < 2:
                for strip, colour, z0, z1 in (band if isinstance(band[0], tuple) else (band,)):
                    o = 1 + .025 / r
                    s.use("fixed", colour)
                    s.quad(vec(p[0] * o, p[1] * o, z0), vec(q[0] * o, q[1] * o, z0), vec(q[0] * o, q[1] * o, z1), vec(p[0] * o, p[1] * o, z1), strip, 1, 1)
        if posts:
            m = s.segments(12, 7, 4)
            s.use("fixed", st.wood)
            for i in range(m):
                a = 2 * math.pi * (i + .5) / m
                c = vec(math.cos(a), math.sin(a), 0) * (r + over * .72)
                s.pole(c - Z * .3, c + Z * (h - over * .72 * rise / r + .1), .11, .09, "bark", 5)
        s.use("fixed", roof_tint or st.roof_tint)
        tip = s.cone_roof(vec(0, 0, 0), r, h, rise, roof or "thatch", over, thick=.5, power=power, top=top, wood=st.wood)
        if knot:                                     # the tuft that closes the roof
            s.use("fixed", shade_of(roof_tint or st.roof_tint, .86)), s.lathe(vec(0, 0, h + rise - .5), [(.46, 0), (.30, .45), (.34, .62), (.20, .74), (.30, 1.15), (.02, 1.3)], "thatch", s.segments(9, 6, 4))
            s.use("fixed", (.52, .38, .24)), s.lathe(vec(0, 0, h + rise - .5), [(.33, .46), (.36, .56), (.33, .66)], "rope", s.segments(9, 6, 4))
        if porch:
            with s.here(0, 0, 0, doors[0] if doors else 0):
                w = door_w / 2 + .7
                s.use("fixed", st.wood)
                for k in (-1, 1):
                    s.pole(vec(k * w, -r - porch, -.3), vec(k * w, -r - porch, h * .86), .14, .12, "bark", 6)
                s.pole(vec(-w - .3, -r - porch, h * .88), vec(w + .3, -r - porch, h * .88), .13, .13, "bark", 6)
                s.use("fixed", roof_tint or st.roof_tint), s.gable_roof(-w, w, -r - porch - .2, -r + .8, h * .9, .9, "y", roof or "thatch", .4, .3, "wicker", (.72, .56, .36), st.wood, gables=(True, False))
    return z + h + rise


def mats(s, r=2.6, h=2.9, tint=(.80, .66, .44), turn=0.0, x=0.0, y=0.0, long=1.0, door_w=1.3):
    """A dome of bent sticks covered with mats, as herdsmen carry it on their camels."""
    with s.here(x, y, 0, turn):
        n = s.segments(20, 12, 7)
        first = len(s.points)
        s.use("fixed", tint)
        s.lathe(vec(0, 0, 0), [(r, -.2), (r * 1.02, h * .18), (r * .97, h * .42), (r * .82, h * .68), (r * .54, h * .89), (r * .22, h * .985), (.02, h)], "wicker", n)
        if s.detail < 2:
            s.use("fixed", shade_of(tint, .80))
            for i, f in enumerate((.22, .50, .76)):  # rims of the overlapping mats
                q = lambda f_: r * math.sqrt(max(1 - (f_ * .99) ** 2.3, 0)) * 1.03
                s.lathe(vec(0, 0, 0), [(q(f) - .02, h * f - .10), (q(f) + .05, h * f), (q(f + .02) - .02, h * f + .10)], "rope", n)
            s.use("fixed", (.56, .42, .28))
            for i in range(6 if s.detail == 0 else 3):          # ropes over the top
                a = math.pi * (i + .5) / (6 if s.detail == 0 else 3)
                path = [vec(math.cos(a) * r * 1.05 * math.cos(b), math.sin(a) * r * 1.05 * math.cos(b), h * 1.03 * max(math.sin(b), 0) ** .86) for b in (0, .5, 1.0, 1.57, 2.14, 2.64, 3.14)]
                s.sweep(path, [.045] * 7, "rope", 4)
        s.points[first:] = [p * vec(1, long, 1) for p in s.points[first:]]
        s.use("fixed", (.13, .10, .08))
        w = door_w / 2
        y0 = -r * long * 1.0
        s.poly([vec(-w, y0 - .05, 0), vec(w, y0 - .05, 0), vec(w, y0 * .96 - .05, 1.5), vec(w * .6, y0 * .90 - .06, 1.95), vec(-w * .6, y0 * .90 - .06, 1.95), vec(-w, y0 * .96 - .05, 1.5)], "dark")
        if s.detail < 2:
            s.use("player"), s.cloth(vec(-w - .1, y0 * .90 - .14, 2.0), vec(1, 0, 0), w * .9, 1.8, 3)
            s.use("fixed", (.50, .36, .22))
            for k in (-1, 1):
                s.pole(vec(k * (w + .1), y0 - .10, -.2), vec(k * (w * .8), y0 * .90 - .12, 2.05), .07, .06, "wood", 5)


def jar(s, r=1.1, h=2.8, tint=(.74, .50, .34), legs=.6, hat=True, roof_tint=(.74, .60, .36), band=None):
    """A granary of clay like a huge jar on stones, with a hat of straw."""
    n = s.segments(16, 9, 6)
    s.use("fixed", (.56, .46, .38))
    if legs:
        for i in range(5 if s.detail < 2 else 3):
            a = 2 * math.pi * i / (5 if s.detail < 2 else 3)
            s.block(math.cos(a) * r * .62 - .2, math.cos(a) * r * .62 + .2, math.sin(a) * r * .62 - .2, math.sin(a) * r * .62 + .2, -.3, legs, "rock")
    s.use("fixed", tint)
    s.lathe(vec(0, 0, legs), [(.02, 0), (r * .66, 0), (r * .94, h * .22), (r, h * .46), (r * .90, h * .72), (r * .62, h * .92), (r * .60, h)], "daub", n)
    if s.detail < 2:
        s.use("fixed", shade_of(tint, .72)), s.lathe(vec(0, 0, legs), [(r * .99, h * .40), (r * 1.05, h * .46), (r * .99, h * .52)], "rope", n)
        if band:
            s.use("fixed", band), s.lathe(vec(0, 0, legs), [(r * .945, h * .66), (r * .885, h * .76)], "zigzag", n)
        s.use("fixed", (.44, .30, .19)), s.block(-.28, .28, -r * .92, -r * .72, legs + h * .70, legs + h * .70 + .55, "planks", bevel=.03)
    if hat:
        s.use("fixed", roof_tint), s.cone_roof(vec(0, 0, legs), r * .66, h * .98, r * .95, "thatch", r * .55, thick=.28)
    else:
        s.use("fixed", shade_of(tint, .8)), s.lathe(vec(0, 0, legs + h), [(r * .66, 0), (r * .60, .14), (.1, .3)], "daub", n)


def basket_store(s, r=1.2, h=2.6, tint=(.70, .54, .34), legs=1.0, wood=(.50, .37, .24), roof_tint=(.74, .60, .36)):
    """A store of basketwork on posts, safe from mice."""
    n = s.segments(16, 9, 6)
    s.use("fixed", wood)
    for i in range(6 if s.detail < 2 else 3):
        a = 2 * math.pi * (i + .5) / (6 if s.detail < 2 else 3)
        s.pole(vec(math.cos(a) * r * .75, math.sin(a) * r * .75, -.3), vec(math.cos(a) * r * .75, math.sin(a) * r * .75, legs), .13, .11, "bark", 5)
        if s.detail == 0:
            s.use("fixed", (.62, .58, .52)), s.lathe(vec(math.cos(a) * r * .75, math.sin(a) * r * .75, legs - .16), [(.30, 0), (.26, .10), (.10, .12)], "stone", 7), s.use("fixed", wood)
    s.lathe(vec(0, 0, legs), [(.02, 0), (r * 1.1, 0), (r * 1.1, .14), (r * .9, .16)], "planks", n)
    s.use("fixed", tint), s.lathe(vec(0, 0, legs + .1), [(r * .84, 0), (r, h * .5), (r * .98, h)], "wicker", n)
    if s.detail < 2:
        s.use("fixed", (.44, .30, .19)), s.block(-.34, .34, -r * 1.02, -r * .8, legs + h * .42, legs + h * .42 + .8, "planks", bevel=.03)
    s.use("fixed", roof_tint), s.cone_roof(vec(0, 0, legs + .1), r, h, r * 1.05, "thatch", r * .42, thick=.34)


def thorn_fence(s, points, high=1.7, tint=(.56, .44, .31), gap=1.5):
    """A fence of branches stuck into the ground and woven."""
    for a, b in zip(points, points[1:]):
        a, b = vec(*a, 0), vec(*b, 0)
        long = float(((b - a) ** 2).sum()) ** .5
        d = (b - a) / long
        n = max(1, round(long / (gap if s.detail == 0 else gap * 2.4)))
        o = vec(d[1], -d[0], 0) * .07
        s.use("fixed", tint)
        for i in range(n):
            p, q = a + d * long * i / n, a + d * long * (i + 1) / n
            z0, z1 = high * s.chance(.86, .98), high * s.chance(.86, .98)
            s.quad(p + o, q + o, q + o + Z * z1, p + o + Z * z0, "wicker"), s.quad(q - o, p - o, p - o + Z * z0, q - o + Z * z1, "wicker"), s.quad(p + o + Z * z0, q + o + Z * z1, q - o + Z * z1, p - o + Z * z0, "wicker")
        if s.detail < 2:
            s.use("fixed", shade_of(tint, .84))
            for i in range(n + 1):
                p = a + d * long * i / n
                s.pole(p - Z * .3, p + Z * high * s.chance(1.02, 1.3) + d * s.chance(-.1, .1), .09, .05, "bark", 5)
