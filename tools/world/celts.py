"""The Celts. Britons: round houses, daub painted with swirls, ramparts of timber and stone. Gauls: long houses with beams in their walls, steep thatch and shingles,
walls of stone with beams laid through them. What both share stands here once."""
import math

import grammar as g
import greek_big as big
import things as t
from grammar import Style, band, colours, door, drape, floor, gate, greenery, mass, window
from hellenes import shields_on
from huts import basket_store, hut
from kit import X, Y, Z, blend, shade_of, vec
from rig import unit
from works import look, work

OAK, PALE, STRAW, OLD_STRAW, LIME, CLAY = (.44, .32, .21), (.66, .50, .33), (.75, .62, .39), (.62, .55, .42), (.91, .85, .72), (.82, .66, .46)
STONE, WOAD, OCHRE, MADDER, GOLD, SHINGLE = (.68, .67, .62), (.22, .35, .58), (.84, .54, .22), (.62, .24, .16), (.90, .68, .28), (.52, .43, .34)
GREENS = ((.24, .42, .15), (.32, .52, .19), (.42, .60, .24))
DARK_GREENS = ((.15, .30, .15), (.20, .36, .18), (.25, .42, .20))
BRIT = Style(wall="daub", wall_tint=LIME, base="rubble", base_tint=STONE, base_high=.7, stone=(.74, .72, .66), roof="thatch", roof_tint=STRAW, pitch=1.0, over=1.0, wood=OAK, door=("doors", 0), door_paint=(.60, .42, .28), window=("windows", 0), frame="wood", frame_wood=OAK, shutters=.4, shutter_paint=WOAD,
             order="wood", column=OAK, frieze="scrolls", frieze_paint=WOAD, accent=OCHRE, merlon="square", fort="drywall", fort_tint=(.70, .68, .62), quoins=(), emblem=14, floor=("earth", (.68, .56, .40)), flat=("planks", PALE), greens=GREENS, more={"second": 20})
GAUL = BRIT.but(wall_tint=(.93, .84, .64), frieze="triangles", frieze_paint=MADDER, shutter_paint=(.34, .46, .28), roof_tint=(.78, .62, .38), emblem=15, door=("doors", 5), door_paint=(.62, .40, .25), more={"second": 13})


# Parts --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def pane(st, c, z=1.9, w=.9, tall=1.0, **more):
    return window(st, c, z, w, tall, **more)


def panes(st, count, span, z=1.9, w=.9, tall=1.0, c=0.0, **more):
    return [pane(st, c - span / 2 + (span * i / (count - 1) if count > 1 else span / 2), z, w, tall, **more) for i in range(count)]


def beams(s, st, x0, x1, y0, y1, h, z=0.0, S=(), E=(), N=(), W=(), skip="", step=2.3, foot=None, rails=(.52,), braces=True, r=.26):
    """Oak in the walls: posts, rails and braces. The openings are those of the walls."""
    if s.detail == 2:
        return
    foot = foot if foot is not None else (st.base_high if z == 0 else 0)
    for (side, (a, b)), holes in zip(g.rim(x0, x1, y0, y1).items(), (S, E, N, W)):
        if side in skip:
            continue
        a, b = vec(*a, 0), vec(*b, 0)
        long = float(((b - a) ** 2).sum()) ** .5
        d = (b - a) / long
        o = vec(d[1], -d[0], 0)
        cuts = [(long / 2 + (q["c"] if side in "SE" else -q["c"]), q["w"] / 2 + .14, z + q["z"], z + q["z"] + q["h"]) for q in holes]
        put = lambda p, q, w=r, k=.16, **m: s.bar(a + d * p[0] + o * .05 + Z * p[1], a + d * q[0] + o * .05 + Z * q[1], w, k, "wood", up=o, tint=shade_of(st.wood, s.chance(.86, 1.12)), **m)
        s.use("fixed", st.wood)
        lo, hi = z + foot, z + h
        put((-.05, hi - .13), (long + .05, hi - .13), .28, .24)
        m = max(1, round(long / step))
        free = []
        for i in range(m + 1):
            c = min(max(long * i / m, .13), long - .13)
            if any(abs(c - q) < w for q, w, _, _ in cuts):
                free.append(False)
                continue
            free.append(True)
            put((c, lo), (c, hi - .1))
        for v in (0.02,) + tuple(rails):
            level = lo + (h - foot) * v + .1
            at_ = 0.0
            for q, w, z0, z1 in sorted(cuts) + [(long + 9, 9, -9, 99)]:
                if z0 - .1 < level < z1 + .1:
                    end = min(q - w, long)
                    if end - at_ > .2:
                        put((at_, level), (end, level), .22, .14)
                    at_ = q + w
        if braces and s.detail == 0:
            mid = lo + (h - foot) * (rails[0] if rails else .5)
            for i in range(m):
                c0, c1 = long * i / m, long * (i + 1) / m
                if any(c0 < q + w and c1 > q - w for q, w, _, _ in cuts) or i % 2 and m > 3 and 0 < i < m - 1:
                    continue
                left = i < m / 2
                put((c0 + .1, lo + .1) if left else (c1 - .1, lo + .1), (c1 - .1, mid) if left else (c0 + .1, mid), .18, .12)


def gable_beams(s, st, x, y, z, turn, w, rise):
    """Beams in a gable that looks to `turn`."""
    if s.detail == 2:
        return
    with s.here(x, y, z, turn):
        a = w / 2
        k = lambda v: a * (1 - v / rise)
        put = lambda p, q, c=.22, e=.14: s.bar(vec(p[0], -.05, p[1]), vec(q[0], -.05, q[1]), c, e, "wood", up=-Y, tint=shade_of(st.wood, s.chance(.86, 1.12)))
        s.use("fixed", st.wood)
        put((-a, .02), (0, rise)), put((a, .02), (0, rise)), put((-k(rise * .42), rise * .42), (k(rise * .42), rise * .42)), put((0, 0), (0, rise * .95), .26)
        if s.detail == 0 and w > 4:
            for q in (-1, 1):
                put((q * a * .5, 0), (q * a * .5, rise * .42)), put((q * a * .08, .1), (q * a * .5, rise * .40), .16)


def horns(s, p, turn, k=1.0, tint=OAK, heads=True):
    """The boards of the gable cross above the ridge and end in heads of horses or birds."""
    if s.detail == 2:
        return
    with s.here(*p, turn):
        s.use("fixed", shade_of(tint, 1.15))
        for q in (-1, 1):
            e = vec(q * .85 * k, 0, 1.15 * k)
            s.bar(vec(-q * .55 * k, .06 * q, -.75 * k), e + Y * .06 * q, .24 * k, .10, "wood", up=-Y)
            if heads:
                s.sweep([e - vec(q * .12, 0, .16) * k + Y * .06 * q, e + vec(q * .10, 0, .16) * k + Y * .06 * q, e + vec(q * .44, 0, .10) * k + Y * .06 * q], [.15 * k, .19 * k, .08 * k], "wood", s.segments(6, 5, 4))


def house(s, st, x0, x1, y0, y1, h, rise=None, axis="x", z=0.0, roof="gable", S=(), E=(), N=(), W=(), skip="", oak=True, horns_=True, kind=None, tint=None, short=None, over=None, step=2.3, rails=(.52,), base=None, **more):
    """Walls with beams under a steep roof. Gives the height of the ridge."""
    style = st.but(roof=kind or st.roof, roof_tint=tint or st.roof_tint)
    half = ((y1 - y0) if axis == "x" else (x1 - x0)) / 2
    rise = rise if rise is not None else half * st.pitch
    top = mass(s, style, x0, x1, y0, y1, h, z, roof=roof, axis=axis, rise=rise, S=S, E=E, N=N, W=W, skip=skip, short=short, over=over, base=base, **more)
    if oak:
        beams(s, st, x0, x1, y0, y1, h, z, S, E, N, W, skip, step, rails=rails, foot=0 if base is False else None)
        if roof == "gable":
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for x, y, turn in ((x1, cy, 90), (x0, cy, -90)) if axis == "x" else ((cx, y0, 0), (cx, y1, 180)):
                gable_beams(s, st, x, y, z + h, turn, 2 * half, rise)
                if horns_:
                    d = math.radians(turn)
                    horns(s, (x + math.sin(d) * .8, y - math.cos(d) * .8, z + h + rise + .5), turn, .9 if half < 4 else 1.2, st.wood)
    return top


def oak_tree(s, x, y, high=8.0, r=3.2, z=0.0, greens=GREENS, tint=(.40, .32, .24)):
    """A broad old oak."""
    with s.here(x, y, z):
        s.use("fixed", tint)
        k = high / 8
        s.sweep([vec(0, 0, -.5), vec(.1, 0, .5), vec(.22, .1, high * .24), vec(0, .1, high * .42)], [.85 * k, .52 * k, .42 * k, .34 * k], "bark", s.segments(9, 6, 4))
        m = 9 if s.detail == 0 else 6 if s.detail == 1 else 4
        for i in range(m):
            a, q = i * 2.4, r * .70 * math.sqrt((i + .4) / m)
            c = vec(math.cos(a) * q, math.sin(a) * q, high * .80 - q * .34 + s.chance(-.3, .4))
            if s.detail < 2:
                s.use("fixed", tint), s.sweep([vec(0, .1, high * .36), c * .55 + Z * high * .26, c], [.24 * k, .15 * k, .05 * k], "bark", 5)
            s.bush(c, vec(r * .42, r * .42, r * .30), 58 if s.detail == 0 else 40 if s.detail == 1 else 16, .0, size=.42 if s.detail == 0 else .6, greens=greens)


def birch(s, x, y, high=6.0, z=0.0):
    with s.here(x, y, z):
        s.use("fixed", (.90, .88, .82)), s.sweep([vec(0, 0, -.4), vec(.1, .05, high * .4), vec(-.05, 0, high * .9)], [.17, .12, .04], "bark", s.segments(7, 5, 4))
        for i in range(6 if s.detail < 2 else 3):
            a = i * 2.2
            s.bush(vec(math.cos(a) * .7, math.sin(a) * .7, high * (.46 + .09 * i)), vec(.75, .75, .6), 26 if s.detail == 0 else 30, .0, size=.30, greens=((.46, .60, .24), (.54, .66, .28), (.40, .54, .20)))


def granary(s, st, x, y, w=3.0, d=3.0, turn=0.0, legs=1.3, high=2.2, door_=True, kind=None):
    """A store on four posts with a steep roof, out of reach of the mice."""
    with s.here(x, y, 0, turn):
        a, b = w / 2, d / 2
        s.use("fixed", st.wood)
        for px in (-a * .82, a * .82):
            for py in (-b * .82, b * .82):
                s.pole(vec(px, py, -.4), vec(px, py, legs), .20, .17, "bark", s.segments(7, 5, 4))
                if s.detail == 0:
                    s.use("fixed", STONE), s.lathe(vec(px, py, legs - .2), [(.38, 0), (.34, .12), (.1, .14)], "stone", 8), s.use("fixed", st.wood)
        s.use("fixed", PALE), s.block(-a - .15, a + .15, -b - .15, b + .15, legs - .06, legs + .12, "planks", "TBNESW")
        style = st.but(wall="wicker", wall_tint=(.72, .56, .36))
        house(s, style, -a, a, -b, b, high, a * 1.15, "y", legs + .12, S=[door(st, 0, 1.0, 1.6, .15, steps=0)] if door_ else (), horns_=False, kind=kind, base=False, rails=(), over=.7)
        if s.detail < 2 and door_:
            with s.here(0, -b - .1, 0, 0, 1.4): t.ladder(s, legs / 1.4 + .25, .7)


def totem(s, x, y, high=5.0, turn=0.0, paint=(OCHRE, WOAD, MADDER), z=0.0):
    """A post with a carved head and painted rings."""
    with s.here(x, y, z, turn):
        n = s.segments(10, 7, 4)
        s.use("fixed", OAK), s.pole(vec(0, 0, -.6), vec(0, 0, high * .78), .36, .32, "bark", n)
        for i, c in enumerate(paint):
            v = high * (.22 + .17 * i)
            s.use("fixed", c), s.lathe(vec(0, 0, v), [(.36, 0), (.40, .05), (.40, .30), (.36, .35)], "wood", n)
        s.use("fixed", PALE), s.lathe(vec(0, 0, high * .74), [(.33, 0), (.46, .15), (.50, .55), (.46, 1.0), (.30, 1.28), (.02, 1.36)], "wood", n)
        if s.detail < 2:
            f = high * .74
            s.use("fixed", (.22, .15, .11))
            for q in (-1, 1):
                s.ball(vec(q * .17, -.44, f + .72), .085, "wood", 0, 6)
            s.bar(vec(-.18, -.47, f + .28), vec(.18, -.47, f + .28), .06, .08)
            s.use("fixed", PALE), s.bar(vec(0, -.50, f + .72), vec(0, -.56, f + .42), .13, .12), s.use("fixed", OCHRE), s.bar(vec(-.34, -.44, f + .90), vec(.34, -.44, f + .90), .10, .10)
            s.use("fixed", GOLD), s.lathe(vec(0, 0, f - .04), [(.40, 0), (.47, .07), (.40, .14)], "bronze", n)


def menhir(s, x, y, high=3.6, w=1.1, turn=0.0, tint=(.62, .62, .59), sign=None, z=0.0, lean=.06):
    """A standing stone; with `sign` a spiral is cut into it."""
    with s.here(x, y, z, turn):
        m = 5 if s.detail == 0 else 3 if s.detail == 1 else 2
        s.use("fixed", shade_of(tint, s.chance(.88, 1.08)))
        n = s.segments(9, 7, 5)
        ring = [s.chance(.86, 1.08) for _ in range(n)]
        prof = [(1.0, -.8), (1.02, .3), (.94, high * .45), (.80, high * .78), (.52, high * .97), (.02, high)][:m + 1] if s.detail == 0 else [(1.0, -.6), (.92, high * .5), (.55, high * .95), (.02, high)]
        s.lathe(vec(0, 0, 0), [(r * w / 2, zz) for r, zz in prof], "rock_layer", n, shape=lambda i, a: ring[int(round(a / (2 * math.pi) * n)) % n] * (1 - .34 * abs(math.sin(a)) ** 2))
        if sign is not None and s.detail < 2:
            spiral(s, vec(0, -w * .40, high * .52), w * .30, (.90, .88, .82))


def spiral(s, c, r, tint, turns=2.6, wide=.055, way=-Y):
    """A painted or carved spiral on a surface that looks to -y."""
    if s.detail == 2:
        return
    m = 26 if s.detail == 0 else 12
    s.use("fixed", tint)
    pts = []
    for i in range(m + 1):
        f = i / m
        a = 2 * math.pi * turns * f
        pts.append(c + vec(math.cos(a), 0, math.sin(a)) * r * (.08 + .92 * f))
    for a, b in zip(pts, pts[1:]):
        s.bar(a, b, wide * 2, .06, "stone", up=way, ends=False)


def boar(s, x, y, z=0.0, high=3.6, turn=0.0, tint=GOLD):
    """The standard of the boar."""
    with s.here(x, y, z, turn):
        s.use("fixed", OAK), s.pole(vec(0, 0, -.5), vec(0, 0, high), .10, .08, "wood", s.segments(7, 5, 4))
        s.use("fixed", tint), s.lathe(vec(0, 0, high - .15), [(.10, 0), (.24, .06), (.24, .14), (.06, .2)], "bronze", 8)
        with s.here(0, 0, high, 90), s.rougher(): t.animal(s, "boar", .52, tint, "bronze")


def carnyx(s, x, y, z=0.0, turn=0.0, high=4.6):
    """The war trumpet with the head of a boar."""
    with s.here(x, y, z, turn):
        s.use("fixed", (.84, .62, .28)), s.sweep([vec(0, .35, .7), vec(0, .15, .9), vec(0, 0, 1.3), vec(0, 0, high * .8), vec(0, -.12, high * .94), vec(0, -.45, high), vec(0, -.95, high - .12)], [.05, .055, .06, .08, .12, .20, .13], "bronze", s.segments(8, 6, 4))
        if s.detail == 0:
            s.sweep([vec(0, -.25, high + .1), vec(0, .05, high + .45), vec(0, -.05, high + .75)], [.05, .07, .02], "bronze", 5)
            for q in (-1, 1):
                s.sweep([vec(q * .12, -.30, high + .12), vec(q * .32, -.22, high + .34)], [.09, .01], "bronze", 5)
        s.use("fixed", OAK), s.bar(vec(-.5, 0, .04), vec(.5, 0, .04), .14, .14), s.bar(vec(0, -.5, .04), vec(0, .5, .04), .14, .14), s.pole(vec(0, 0, 0), vec(0, 0, 1.4), .06, .06, "wood", 5)


def war_chariot(s, x, y, turn=0.0, z=0.05):
    """Two wheels, a floor of straps, arches of wicker at the sides."""
    with s.here(x, y, z, turn):
        s.use("fixed", PALE), s.block(-1.0, 1.0, -1.1, 1.0, 1.12, 1.26, "planks", "TBNESW")
        for q in (-1, 1):
            with s.here(q * 1.35, 0, 1.2, 90): wheel(s, 1.2)
            for y0 in (-.55, .5):
                pts = [vec(q * 1.0, y0 + .5 * math.cos(a), 1.25 + 1.05 * math.sin(a)) for a in (0, .6, 1.2, 1.94, 2.54, 3.14)]
                s.use("fixed", OAK), s.sweep(pts, [.05] * 6, "wood", 5)
                s.use("fixed", (.74, .56, .36)), s.poly(pts if q > 0 else pts[::-1], "wicker"), s.poly([p - X * q * .03 for p in (pts[::-1] if q > 0 else pts)], "wicker")
        s.use("fixed", OAK), s.pole(vec(-1.55, 0, 1.2), vec(1.55, 0, 1.2), .09, .09, "wood", 6), s.sweep([vec(0, -.9, 1.15), vec(0, -2.6, 1.25), vec(0, -4.4, 1.75)], [.09, .08, .06], "wood", 6), s.bar(vec(-1.1, -4.2, 1.8), vec(1.1, -4.2, 1.8), .12, .12)


def wheel(s, r=1.2, spokes=10, tint=(.52, .36, .23)):
    n = s.segments(18, 11, 7)
    ring = [vec(math.cos(2 * math.pi * i / n) * r, 0, math.sin(2 * math.pi * i / n) * r) for i in range(n)]
    s.use("fixed", tint)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        s.bar(a, b, .14, .14, "wood", up=a + b)
    k = spokes if s.detail == 0 else 6 if s.detail == 1 else 3
    for i in range(k):
        a = 2 * math.pi * i / k
        s.bar(vec(0, 0, 0), vec(math.cos(a) * r, 0, math.sin(a) * r), .07, .07, "wood", up=Y)
    s.pole(vec(0, -.2, 0), vec(0, .2, 0), .2, .18, "wood", 8)
    if s.detail == 0:
        s.use("fixed", (.40, .40, .42))
        for a, b in zip(ring, ring[1:] + ring[:1]):
            s.bar(a * 1.065, b * 1.065, .16, .03, "iron", up=a + b, ends=False)


def ring_fence(s, r, gap, high=3.2, kind="palisade", a0=None, steps=None, x=0.0, y=0.0, tint=OAK):
    """A fence in a circle with an opening of `gap` degrees in front."""
    m = steps or (18 if s.detail == 0 else 12 if s.detail == 1 else 9)
    start = math.radians(-90 + gap / 2)
    sweep = math.radians(360 - gap)
    pts = [(x + math.cos(start + sweep * i / m) * r, y + math.sin(start + sweep * i / m) * r) for i in range(m + 1)]
    for a, b in zip(pts, pts[1:]):
        t.palisade(s, a, b, high, .20, tint) if kind == "palisade" else t.fence(s, a, b, high, tint, wicker=True)
    return pts


def big_round(s, st, r, h, rise, x=0.0, y=0.0, z=0.0, turn=0.0, porch=1.8, door_w=2.6, door_h=3.6, painted=True, sides=None, panes_=(), roof_tint=None, tier=None, power=.92):
    """A great round house; with `tier` (radius, height, rise) a drum with windows and a second roof stand on the first."""
    n = sides or s.segments(26, 15, 9)
    with s.here(x, y, z, turn):
        bands = ((st.frieze, st.frieze_paint, h * .56, h * .56 + .62), ("rope", st.accent, h * .56 - .16, h * .56), ("rope", st.accent, h * .56 + .62, h * .56 + .78)) if painted else None
        top = hut(s, st, r, h, rise, 0, (0,), panes_, door_w, door_h, band=bands, sides=n, over=1.3, power=power, porch=porch, posts=True, knot=not tier, roof_tint=roof_tint)
        if tier:
            r2, h2, rise2 = tier
            base = h + rise * (1 - r2 / r) - .1
            s.use("fixed", st.wall_tint), s.lathe(vec(0, 0, base), [(r2, -.6), (r2, h2 + .6)], st.wall, n)
            s.use("fixed", st.frieze_paint), s.lathe(vec(0, 0, base), [(r2 + .03, h2 - .45), (r2 + .03, h2 + .15)], st.frieze, n)
            m = 12 if s.detail == 0 else 8 if s.detail == 1 else 0
            for i in range(m):
                with s.here(0, 0, base, 360 * (i + .5) / m):
                    s.use("fixed", OAK), s.pole(vec(0, -r2 - .06, 0), vec(0, -r2 - .06, h2 + .5), .13, .12, "bark", 5)
                    if i % 2 == 0:
                        with s.here(0, 0, 0, 180 / m): s.picture(vec(-.45, -r2 - .04, .55), vec(.45, -r2 - .04, .55), vec(.45, -r2 - .04, 1.45), vec(-.45, -r2 - .04, 1.45), "windows", 0)
            s.use("fixed", roof_tint or st.roof_tint)
            top = s.cone_roof(vec(0, 0, 0), r2, base + h2 + .5, rise2, "thatch", 1.1, n, .5, .9, 0, st.wood)
        return z + top


def feast(s, x, y, turn=0.0):
    """Fire with a kettle, benches around it."""
    with s.at(x, y, turn, .1): t.campfire(s, .8, True, True)
    if s.detail < 2:
        for a in (40, 140, 220, 320):
            q = math.radians(a)
            with s.at(x + math.sin(q) * 2.5, y - math.cos(q) * 2.5, a, .1): t.bench(s, 1.3, OAK)


def peat(s, x, y, turn=0.0):
    """Cut turves, piled to dry."""
    with s.here(x, y, 0, turn):
        for i in range(4 if s.detail < 2 else 1):
            for j in range(4 - i):
                s.use("fixed", shade_of((.36, .27, .20), s.chance(.85, 1.15))), s.block(-1.3 + i * .3 + j * .62, -.75 + i * .3 + j * .62, -.4, .4, i * .34, i * .34 + .32, "soil")


# Houses of the Britons ------------------------------------------------------------------------------------------------------------------------------------------------------------------

def yard(s, r=5.8, tint=(.68, .56, .40)):
    g.disc(s, r, "earth", tint, .10)


def brit_house(s, st, variant=0):
    yard(s)
    m = -1 if variant % 2 else 1
    bands = (("scrolls", (WOAD, MADDER, OCHRE, (.30, .42, .26))[variant % 4], 1.35, 2.05), ("rope", OCHRE, 1.22, 1.35), ("rope", OCHRE, 2.05, 2.18))
    if variant in (0, 1):                            # one large house
        top = hut(s, st, 4.1, 2.9, 4.9, 12 * m, (0,), (120, 240), 1.9, 2.8, band=bands, over=1.1, porch=1.5, posts=True, x=-.3 * m, y=.8, sides=s.segments(18, 11, 7))
        with s.at(4.4 * m, -3.0, 30 * m, .1): t.firewood(s, 1.3, 4)
        if s.detail < 2:
            with s.at(-3.6 * m, -3.6, 0, .1): t.campfire(s, .6, True, True)
            with s.at(-4.8 * m, -1.4, 0, .1): t.vases(s, 3, 1.0, .4, forms=("jar", "pithos"), tints=((.44, .32, .24), (.60, .44, .32)), painted=0)
            with s.at(1.4 * m, -4.9, 0, .1): t.basket(s, content="apples")
            greenery(s, 4.9 * m, 1.6, 1.0, 24, .3, greens=GREENS)
    elif variant == 2:                               # two houses grown together
        top = hut(s, st, 3.3, 2.8, 4.0, 10, (0,), (110,), 1.7, 2.7, band=bands, posts=True, porch=1.2, x=-1.8, y=1.0)
        hut(s, st, 2.5, 2.4, 3.0, -20, (0,), (), 1.4, 2.3, wall="wicker", tint=(.74, .58, .38), x=2.9, y=1.4, roof_tint=shade_of(STRAW, .9))
        t.fence(s, vec(1.2, -4.8, 0), vec(5.0, -2.6, 0), 1.2, (.56, .43, .30), wicker=True), t.fence(s, vec(5.0, -2.6, 0), vec(5.4, .6, 0), 1.2, (.56, .43, .30), wicker=True)
        with s.at(3.2, -2.2, 0, .1): t.garden(s, 1.7, 1.2, 4)
        if s.detail < 2:
            with s.at(-4.6, -3.2, 0, .1): t.firewood(s, 1.2, 4)
            with s.at(-1.6, -4.6, 0, .1): t.millstone(s)
            peat(s, -4.4, 4.0, 40)
    else:                                            # a house of field stones in the hills
        stone = st.but(wall="drywall", wall_tint=(.74, .72, .66))
        top = hut(s, stone, 3.9, 2.5, 4.3, -8, (0,), (), 1.8, 2.4, over=.9, roof_tint=OLD_STRAW, x=.2, y=.8, sides=s.segments(18, 11, 7), lean=.2)
        s.use("fixed", (.62, .50, .34))
        if s.detail < 2:                             # ropes with stones hold the thatch
            for i in range(9 if s.detail == 0 else 5):
                a = 2 * math.pi * (i + .5) / (9 if s.detail == 0 else 5)
                d = vec(math.cos(a), math.sin(a), 0)
                s.use("fixed", (.66, .54, .36)), s.sweep([vec(.2, .8, 7.0) + d * .3, vec(.2, .8, 5.1) + d * 2.4, vec(.2, .8, 3.2) + d * 4.55, vec(.2, .8, 2.1) + d * 4.75], [.05, .05, .05, .05], "rope", 4), s.use("fixed", STONE), s.ball(vec(.2, .8, 1.95) + d * 4.75, .22, "rock", .2, 6)
        g.enclosure(s, stone, [(-5.4, .6), (-4.2, -3.8), (-1.6, -5.2)], 1.3, .7, "drywall", (.72, .70, .64), coping=None)
        peat(s, 4.6, -2.2, -30)
        if s.detail < 2:
            with s.at(2.6, -4.6, 0, .1): t.basket(s, content="fish")
            with s.at(-3.0, -2.4, 0, .1): t.pot(s, .7, plant=False)
            greenery(s, -4.8, 2.8, .9, 22, .4, greens=GREENS)
    colours(s, st, -4.6 * m, 3.0, 0, 9.4, (2.4, 1.5), garrison=(4.4 * m, 3.6, 0, 8.6))
    drape(s, 1.9 * m, -3.4 if variant in (0, 1) else -3.2, 2.6, w=.95, h=1.6, emblem=st.emblem) if variant not in (2,) else None


def brit_storehouse(s, st):
    floor(s, -8.6, 8.6, -8.6, 8.6, *st.floor)
    hut(s, st, 4.2, 3.0, 4.8, 0, (0,), (), 2.6, 2.9, wall="wicker", tint=(.74, .57, .37), over=1.0, porch=1.4, x=-2.8, y=3.2, sides=s.segments(18, 11, 7))
    granary(s, st, 5.2, 5.2, 3.4, 3.2, -8), granary(s, st, 5.6, -.2, 3.0, 3.0, 6, kind="thatch")
    with s.at(-5.6, -5.0, 90, .1): t.logs(s, 9, 3.4, .30)
    with s.at(1.4, -6.2, 0, .1): t.timber(s, 10, 2.6)
    if s.detail < 2:
        with s.at(5.6, -5.2, 0, .1): t.boulders(s, 7, .42, 1.1, STONE)
        with s.at(-1.4, -3.6, 0, .1): t.ingots(s, 7, (.78, .52, .30))
        with s.at(1.4, -2.4, 0, .1): t.sacks(s, 4)
        with s.at(-7.6, .0, 0, .1): t.barrel(s)
        with s.at(-7.4, 1.4, 0, .1): t.barrel(s, open_="water")
        with s.at(3.4, -7.4, 20, .1): t.basket(s, content="grain")
        greenery(s, 8.2, 3.0, 1.0, 24, .2, greens=GREENS), greenery(s, -7.8, 7.0, 1.0, 24, .2, greens=GREENS)
    t.fence(s, vec(-8.3, -8.2, 0), vec(-8.3, -2.4, 0), 1.4, (.56, .43, .30), wicker=True), t.fence(s, vec(8.3, -2.6, 0), vec(8.3, -8.2, 0), 1.4, (.56, .43, .30), wicker=True)
    drape(s, -.2, -.2, 2.8, 26, 1.1, 1.9, st.emblem)
    colours(s, st, -7.2, 5.6, 0, 10.4, (2.8, 1.7), garrison=(1.6, 7.6, 0, 9.4))


def brit_farmstead(s, st):
    yard(s, 6.2)
    hut(s, st, 3.5, 2.8, 4.2, 14, (0,), (110,), 2.0, 2.7, band=(("scrolls", OCHRE, 1.3, 2.0),), posts=True, x=-1.7, y=1.7)
    with s.here(3.7, 3.0): basket_store(s, 1.4, 2.6)
    with s.at(3.9, -.9, 0, .1): t.haystack(s, 1.05, 2.2)
    for a, b in (((-5.6, -1.6), (-4.6, -4.4)), ((-4.6, -4.4), (-1.6, -5.4)), ((-1.6, -5.4), (-1.4, -2.6))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.3, (.56, .43, .30), wicker=True)
    if s.detail < 2:
        with s.at(-3.2, -3.4, 60, .1): t.trough(s, 1.5, .5, .45, OAK, "grain", "wood")
        with s.at(1.2, -4.6, 0, .1): t.basket(s, content="grain")
        with s.at(2.4, -4.0, 0, .1): t.basket(s, content="apples")
        with s.at(.6, -2.8, 0, .1): t.millstone(s)
        with s.at(4.6, -3.6, 10, .1): t.straw_bundles(s, 4)
        greenery(s, 5.4, 1.4, 1.0, 24, .3, greens=GREENS)
    colours(s, st, -5.0, 3.6, 0, 9.0, (2.4, 1.5), garrison=(1.2, 5.4, 0, 8.4))


def pen(s, st, gaul=False):
    """Twelve wide, twenty-one deep: a shelter at the back, wicker around."""
    floor(s, -5.8, 5.8, -10.2, 10.2, "earth", (.66, .52, .36))
    tint = (.56, .43, .30)
    for a, b in (((-5.6, 4.0), (-5.6, -9.8)), ((-5.6, -9.8), (-1.8, -9.8)), ((1.8, -9.8), (5.6, -9.8)), ((5.6, -9.8), (5.6, 4.0))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.7, tint, wicker=not gaul, rails=3)
    if gaul:
        house(s, st, -5.3, 5.3, 4.4, 9.4, 3.0, 3.0, "x", N=panes(st, 2, 5, 1.6), S=[gate(st, 0, 3.0, 2.7, frame="wood", wood=st.wood), pane(st, -3.6, 1.5), pane(st, 3.6, 1.5)])
    else:
        hut(s, st, 3.6, 2.6, 4.0, 0, (0,), (), 2.4, 2.5, wall="wicker", tint=(.74, .57, .37), x=0, y=6.0, posts=True)
    for q in (-1.8, 1.8):
        s.use("fixed", OAK), s.pole(vec(q, -9.8, -.4), vec(q, -9.8, 3.4), .20, .17, "bark", 7)
    s.use("fixed", OAK), s.pole(vec(-2.3, -9.8, 3.2), vec(2.3, -9.8, 3.2), .15, .15, "bark", 6), drape(s, 0, -9.92, 3.1, w=1.1, h=1.3, emblem=st.emblem)
    with s.at(-3.4, -1.0, 90, .1): t.trough(s, 2.2, .7, .55, OAK, "water", "wood")
    with s.at(3.6, 1.0, 0, .1): t.haystack(s, 1.0, 1.9)
    if s.detail < 2:
        with s.at(3.8, -5.0, 90, .1): t.trough(s, 1.8, .6, .5, OAK, "grain", "wood")
        with s.at(-3.6, 2.8, 0, .1): t.straw_bundles(s, 4)
        with s.at(-3.8, -7.4, 0, .1): t.basket(s, content="grain")
        greenery(s, 5.2, -8.8, 1.0, 24, .2, greens=GREENS), greenery(s, -5.2, 8.6, 1.0, 24, .2, greens=GREENS)
    birch(s, 4.6, 3.6 if not gaul else -2.6, 5.4)
    colours(s, st, -5.0, 9.2 if gaul else 4.6, 0, 8.8, (2.4, 1.5), garrison=(5.0, 9.4, 0, 8.4))


def kennel(s, st):
    floor(s, -3.8, 3.8, -3.3, 3.3, "earth", (.66, .52, .36))
    house(s, st, -3.2, 3.2, .2, 2.9, 1.7, 1.7, "x", S=[door(st, c, 1.0, 1.35, .02, steps=0, look=("dark", 0)) for c in (-2.0, 0, 2.0)], horns_=False, over=.6, rails=())
    for a, b in (((-3.4, .2), (-3.4, -3.0)), ((-3.4, -3.0), (-.8, -3.0)), ((.8, -3.0), (3.4, -3.0)), ((3.4, -3.0), (3.4, .2))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.3, (.56, .43, .30), wicker=True)
    if s.detail < 2:
        with s.at(-2.2, -1.4, 0, .1): t.trough(s, .9, .4, .3, OAK, "water", "wood")
        with s.at(2.0, -1.8, 0, .1): t.basket(s, content="apples")
        with s.at(.2, -.9, 0, .1, .8): t.bench(s, 1.0, OAK)
    colours(s, st, 3.2, 2.6, 0, 6.0, (2.0, 1.3), garrison=(-3.2, 2.6, 0, 5.6))


def furnace(s, x, y, high=2.6, r=.9):
    """A small shaft of clay in which ore is smelted."""
    with s.here(x, y):
        n = s.segments(12, 8, 5)
        s.use("fixed", (.66, .44, .32)), s.lathe(vec(0, 0, 0), [(r, -.3), (r * .95, high * .4), (r * .62, high), (r * .44, high), (r * .4, high - .3), (.02, high - .35)], "daub", n)
        t.embers(s, r * .4, high - .3)
        s.use("fixed", (.12, .08, .07)), s.poly([vec(-.3, -r - .02, 0), vec(.3, -r - .02, 0), vec(.24, -r * .97 - .02, .7), vec(-.24, -r * .97 - .02, .7)], "dark")
        with s.here(0, -r - .3, .02): t.embers(s, .3)


def brit_forge(s, st):
    floor(s, -10.6, 10.6, -10.6, 10.6, "earth", (.54, .45, .36))
    with s.here(-3.4, 2.0):                          # open workshop: posts under a great cone
        s.use("fixed", OAK)
        for i in range(12 if s.detail < 2 else 6):
            a = 2 * math.pi * (i + .5) / (12 if s.detail < 2 else 6)
            s.pole(vec(math.cos(a) * 5.4, math.sin(a) * 5.4, -.4), vec(math.cos(a) * 5.4, math.sin(a) * 5.4, 3.5), .24, .20, "bark", s.segments(7, 5, 4))
        for i in range(12):
            a, b = 2 * math.pi * (i + .5) / 12, 2 * math.pi * (i + 1.5) / 12
            s.bar(vec(math.cos(a) * 5.4, math.sin(a) * 5.4, 3.5), vec(math.cos(b) * 5.4, math.sin(b) * 5.4, 3.5), .26, .26)
        s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 0, 0), 5.4, 3.5, 5.6, "thatch", 1.2, s.segments(22, 13, 8), .55, .92, .55, st.wood)
        for a0, a1 in ((10, 60), (60, 110), (110, 160)):
            p, q = [(math.cos(math.radians(a)) * 5.3, math.sin(math.radians(a)) * 5.3) for a in (a0, a1)]
            t.fence(s, vec(*p, 0), vec(*q, 0), 2.4, (.60, .46, .32), wicker=True)
        with s.at(.6, 1.4, 0, .1): t.hearth(s, chimney=0)
        with s.at(-1.2, -1.6, 20, .1): t.anvil(s)
        with s.at(2.6, -1.8, -20, .1): t.anvil(s)
        with s.at(-3.0, 1.2, 90, .1): t.bellows(s)
    hut(s, st, 3.0, 2.7, 3.7, -24, (0,), (), 1.7, 2.6, band=(("scrolls", MADDER, 1.3, 1.95),), x=6.4, y=5.8, posts=True)
    for x, y in ((6.0, -1.6), (8.4, -.4)):
        furnace(s, x, y, 2.8, 1.0)
    with s.at(5.4, -7.0, 0, .1): t.spear_rack(s, 2.4, 7, 2, (14, 18, 20), OAK, True)
    if s.detail < 2:
        with s.at(-7.6, -6.8, 0, .1): t.firewood(s, 2.4, 5)
        with s.at(-3.4, -7.0, 0, .1): t.ingots(s, 9, (.46, .46, .48))
        with s.at(.6, -6.4, 0, .1): t.grindstone(s)
        with s.at(8.6, -4.4, 0, .1): t.boulders(s, 7, .36, .9, (.52, .36, .28))
        with s.at(2.6, -8.6, 0, .1): t.barrel(s, open_="water")
        with s.here(-8.8, -3.4, .1, 80): wheel(s, 1.2)
        greenery(s, -9.8, 7.4, 1.1, 26, .2, greens=GREENS), greenery(s, 10.0, -9.0, 1.0, 24, .2, greens=GREENS)
    shields_on(s, st, [(-6.0, -3.2, 2.4, 28), (-.8, -3.2, 2.4, -28)], .8)
    colours(s, st, 9.0, 8.8, 0, 10.0, (2.8, 1.7), garrison=(-9.2, 8.4, 0, 9.4))


def brit_market(s, st):
    floor(s, -12.6, 12.6, -11.6, 11.6, *st.floor)
    big_round(s, st, 5.2, 3.2, 5.8, 0, 5.2, sides=s.segments(22, 13, 8), panes_=(100, 260))
    for i, (x, y, c, goods) in enumerate(((-8.8, 3.8, "player", ("grain", "apples")), (8.8, 3.8, (.86, .74, .50), ("fish", "olives")), (-8.6, -3.6, (.52, .60, .66), ("fruit", "apples")), (8.6, -3.6, "player", ("figs", "grain")))):
        with s.here(x, y, 0, -30 if x < 0 else 30):  # stalls: a cone on four posts
            s.use("fixed", OAK)
            for a in range(6 if s.detail < 2 else 4):
                q = 2 * math.pi * a / (6 if s.detail < 2 else 4)
                s.pole(vec(math.cos(q) * 2.4, math.sin(q) * 2.4, -.3), vec(math.cos(q) * 2.4, math.sin(q) * 2.4, 2.9), .14, .12, "bark", 5)
            s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 0, 0), 2.4, 2.9, 2.6, "thatch", .7, s.segments(14, 9, 6), .4, .95, 0, st.wood)
            s.use("fixed", PALE), s.block(-1.7, 1.7, -2.1, -1.2, .1, 1.2, "planks", "TSENW")
            s.use("player" if c == "player" else "fixed", None if c == "player" else c), s.cloth(vec(-1.7, -2.14, 1.24), X, 3.4, .8, 5)
            if s.detail < 2:
                for k, what in enumerate(goods * 2):
                    with s.at(-1.25 + k * .84, -1.65, 0, 1.2, .62): t.basket(s, content=what)
    totem(s, 0, -4.6, 6.4), menhir(s, -3.4, -8.6, 3.4, 1.2, sign=0), menhir(s, 3.4, -8.6, 3.0, 1.1, sign=0)
    if s.detail < 2:
        with s.at(-5.0, -7.6, -10, .1): t.cart(s, OAK, w=1.4, length=2.2, r=.75)
        with s.at(5.4, -7.4, 0, .1): t.barrel(s)
        with s.at(6.4, -8.0, 0, .1): t.barrel(s)
        with s.at(5.8, -9.2, 30, .1): t.barrel(s, lying=True)
        with s.at(-1.8, -1.6, 0, .1): t.bale(s, tint=(.62, .52, .40))
        with s.at(-10.8, -8.8, 0, .1): t.ingots(s, 7, (.80, .80, .78))
        with s.at(10.6, -8.6, 0, .1): t.sacks(s, 4)
        with s.at(5.4, -.6, 0, .1): t.vases(s, 4, 1.4, .5, forms=("jar", "pithos", "amphora"), painted=0)
        greenery(s, -12.0, 9.6, 1.1, 26, .3, greens=GREENS), greenery(s, 12.0, 9.6, 1.1, 26, .3, greens=GREENS)
    colours(s, st, -6.0, 9.6, 0, 11.4, (3.0, 1.8), garrison=(6.0, 9.6, 0, 11.0))


def brit_barracks(s, st):
    floor(s, -10.8, 10.8, -10.8, 10.8, "earth", (.66, .54, .39))
    big_round(s, st, 5.6, 3.3, 6.2, -3.6, 4.4, sides=s.segments(22, 13, 8), panes_=(110, 250))
    hut(s, st, 3.4, 2.9, 4.1, -20, (0,), (), 1.8, 2.7, band=(("scrolls", MADDER, 1.35, 2.05),), posts=True, x=6.4, y=5.6)
    for a, b in (((-10.4, 10.4), (-10.4, -10.2)), ((-10.4, -10.2), (-2.6, -10.2)), ((2.6, -10.2), (10.4, -10.2)), ((10.4, -10.2), (10.4, 10.4))):
        t.palisade(s, a, b, 3.2, .22, OAK)
    for q in (-1, 1):
        s.use("fixed", OAK), s.pole(vec(q * 2.4, -10.2, -.6), vec(q * 2.4, -10.2, 5.4), .32, .28, "bark", s.segments(8, 6, 4))
        totem(s, q * 4.0, -11.0 + .4, 4.4, 0)
        drape(s, q * 6.6, -10.5, 3.1, w=1.3, h=2.2, emblem=st.emblem)
    s.use("fixed", OAK), s.pole(vec(-3.0, -10.2, 5.0), vec(3.0, -10.2, 5.0), .22, .22, "bark", 7), shields_on(s, st, [(-1.2, -10.48, 5.0, 0), (1.2, -10.48, 5.0, 0)], .75)
    war_chariot(s, 6.2, -2.6, 24)
    with s.at(-8.8, -3.0, 90, .1): t.spear_rack(s, 2.4, 8, 3, (14, 18, 20), OAK, True)
    if s.detail < 2:
        for x, y, turn in ((-4.8, -5.2, 10), (-1.4, -4.6, -8)):
            with s.at(x, y, turn, .1): t.dummy(s)
        with s.at(9.2, .8, -90, .1): t.armour_stand(s, (.46, .46, .48))
        with s.at(3.0, -7.6, 0, .1): t.firewood(s, 1.6, 4)
        with s.at(-8.4, 9.2, 0, .1): t.barrel(s, open_="water")
        greenery(s, 9.6, 9.4, 1.0, 24, .2, greens=GREENS)
    carnyx(s, 2.6, -1.4, .1, 30)
    colours(s, st, 9.4, 2.6, 0, 11.0, (3.0, 1.8), garrison=(-9.4, 9.6, 0, 10.4))


def brit_range(s, st):
    floor(s, -12.2, 12.2, -12.2, 12.2, "turf", (.50, .58, .32))
    hut(s, st, 3.8, 2.9, 4.6, 10, (0,), (110,), 1.9, 2.8, band=(("scrolls", (.34, .46, .28), 1.35, 2.05),), posts=True, porch=1.4, x=-7.0, y=7.0)
    with s.here(3.4, 8.6):                           # a long shelter for slingers and their stones
        for x in (-7.0, -3.5, 0, 3.5, 7.0):
            for y in (-1.8, 1.8):
                s.use("fixed", OAK), s.pole(vec(x, y, -.4), vec(x, y, 2.9), .18, .15, "bark", 6)
        s.use("fixed", OAK), s.bar(vec(-7.4, -1.8, 2.9), vec(7.4, -1.8, 2.9), .22, .22), s.bar(vec(-7.4, 1.8, 2.9), vec(7.4, 1.8, 2.9), .22, .22)
        s.use("fixed", st.roof_tint), s.gable_roof(-7.0, 7.0, -1.8, 1.8, 3.0, 2.2, "x", "thatch", .8, .6, "wicker", (.72, .56, .36), OAK, thick=.45)
        t.fence(s, vec(-7.0, 1.9, 0), vec(7.0, 1.9, 0), 2.6, (.60, .46, .32), wicker=True)
        with s.at(-4.8, .6, 0, .1): t.boulders(s, 10, .24, 1.0, STONE)
        with s.at(0, .8, 0, .1): t.spear_rack(s, 2.4, 8, 0, wood=OAK)
        with s.at(5.0, .8, 0, .1): t.spear_rack(s, 2.4, 6, 2, (14, 18, 20), OAK, True)
    for i, x in enumerate((-7.6, -2.6, 2.6, 7.6)):
        with s.at(x, -9.4 + (i % 2) * .8, 180, .1): t.butt(s, .8)
    for i in range(7 if s.detail < 2 else 3):
        x = -10.2 + 20.4 * i / (6 if s.detail < 2 else 2)
        s.use("fixed", (.46, .56, .30)), s.ball(vec(x, -11.8, -.4), 2.0 if s.detail < 2 else 4.0, "turf", .12, s.segments(10, 7, 5), .8 if s.detail < 2 else .5)
    for a, b in (((-11.8, 3.0), (-11.8, -9.0)), ((11.8, -9.0), (11.8, 6.0))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.5, (.56, .43, .30), wicker=True)
    if s.detail < 2:
        with s.at(9.4, 2.2, 0, .1): t.dummy(s)
        with s.at(-2.4, 3.4, 0, .1): t.basket(s, content="grain")
        with s.at(-10.6, 1.6, 0, .1): t.firewood(s, 1.4, 4)
    oak_tree(s, -10.4, -4.6, 7.6, 2.8)
    colours(s, st, -11.0, 10.6, 0, 11.0, (2.8, 1.7), garrison=(11.0, 11.0, 0, 10.4))


def brit_stable(s, st):
    floor(s, -12.2, 12.2, -12.2, 12.2, "earth", (.68, .55, .38))
    big_round(s, st, 7.0, 3.5, 7.2, -3.6, 4.0, door_w=3.6, door_h=3.5, porch=2.2, panes_=(90, 140, 220, 270))
    hut(s, st, 3.0, 2.7, 3.6, -30, (0,), (), 1.7, 2.6, x=8.4, y=7.6, posts=True, band=(("scrolls", MADDER, 1.3, 1.95),))
    for a, b in (((-11.8, 4.0), (-11.8, -11.6)), ((-11.8, -11.6), (-2.4, -11.6)), ((2.4, -11.6), (11.8, -11.6)), ((11.8, -11.6), (11.8, 6.0))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.8, OAK, 3, 2.2, "bark")
    for q in (-2.4, 2.4):
        s.use("fixed", OAK), s.pole(vec(q, -11.6, -.4), vec(q, -11.6, 4.0), .24, .20, "bark", 7)
    s.pole(vec(-3.0, -11.6, 3.8), vec(3.0, -11.6, 3.8), .18, .18, "bark", 6)
    drape(s, 0, -11.75, 3.7, w=1.4, h=1.5, emblem=st.emblem)
    war_chariot(s, 7.0, -1.0, -28), war_chariot(s, 8.4, -6.6, 8)
    with s.at(-8.0, -6.0, 90, .1): t.trough(s, 2.8, .8, .6, OAK, "water", "wood")
    with s.at(-2.8, -7.2, 0, .1): t.hay(s, 1.6, 1.1, .8)
    with s.at(3.4, 9.4, 0, .1): t.haystack(s, 1.2, 2.3)
    if s.detail < 2:
        with s.at(-10.0, 9.4, 0, .1): t.straw_bundles(s, 5)
        with s.at(1.8, -6.4, 0, .1): t.barrel(s, open_="water")
        with s.at(10.6, 3.4, 90, .1): t.firewood(s, 1.5, 4)
        greenery(s, -11.0, 7.2, 1.1, 26, .2, greens=GREENS), greenery(s, 11.2, -10.4, 1.0, 24, .3, greens=GREENS)
    colours(s, st, -11.2, 11.2, 0, 11.4, (3.0, 1.8), garrison=(11.2, 11.2, 0, 10.8))


def workshop(s, st, gaul=False):
    """Rams and wagons are built here."""
    floor(s, -14.6, 14.6, -14.6, 14.6, "earth", (.64, .53, .40))
    with s.here(-4.6, 7.4):                          # a long open shed
        a, b = 9.2, 5.4
        for x in (-a, -a / 3, a / 3, a):
            for y in (-b, b):
                s.use("fixed", OAK), s.pole(vec(x, y, -.5), vec(x, y, 4.6), .32, .27, "bark", s.segments(8, 6, 4))
                for k in (-1, 1):
                    if s.detail < 2 and abs(x + k * 1.3) <= a + .2:
                        s.bar(vec(x, y, 3.3), vec(x + k * 1.3, y, 4.5), .16, .16)
        for y in (-b, b):
            s.bar(vec(-a - .5, y, 4.7), vec(a + .5, y, 4.7), .34, .34)
        for x in (-a, -a / 3, a / 3, a):
            s.bar(vec(x, -b, 4.75), vec(x, b, 4.75), .28, .28)
        s.use("fixed", SHINGLE if gaul else st.roof_tint), s.gable_roof(-a, a, -b, b, 4.9, 5.0, "x", "shingles" if gaul else "thatch", 1.1, .9, "planks", PALE, OAK)
        for x, turn in ((a + .9, 90), (-a - .9, -90)):
            horns(s, (x, 0, 10.4), turn, 1.2)
        with s.here(-2.8, 0, .1, 90): ram(s)
        with s.here(5.6, .6, .1): wagon(s)
    if gaul:
        house(s, st, 7.2, 14.0, 2.0, 12.4, 3.8, 3.8, "y", S=[door(st, 0, 2.0, 3.0), pane(st, -2.2), pane(st, 2.2)], W=panes(st, 3, 6.6), E=panes(st, 3, 6.6), N=panes(st, 2, 3))
    else:
        big_round(s, st, 4.4, 3.1, 5.2, 9.4, 7.6, turn=-24, sides=s.segments(20, 12, 7))
    for p, q in (((-14.2, 1.6), (-14.2, -14.0)), ((-14.2, -14.0), (-3.4, -14.0)), ((3.4, -14.0), (14.2, -14.0)), ((14.2, -14.0), (14.2, 1.6))):
        t.palisade(s, p, q, 2.8, .22, OAK)
    for q in (-1, 1):
        s.use("fixed", OAK), s.pole(vec(q * 3.2, -14.0, -.6), vec(q * 3.2, -14.0, 5.0), .32, .28, "bark", 8), drape(s, q * 5.4, -14.3, 2.9, w=1.3, h=2.1, emblem=st.emblem)
    s.pole(vec(-3.9, -14.0, 4.7), vec(3.9, -14.0, 4.7), .24, .24, "bark", 7), shields_on(s, st, [(0, -14.3, 4.7, 0)], .9)
    with s.at(-9.4, -5.4, 90, .1): t.logs(s, 10, 4.2, .34)
    with s.at(-3.0, -7.6, 80, .1): t.logs(s, 6, 4.0, .30, peeled=True)
    with s.at(4.6, -5.6, 10, .1): t.timber(s, 14, 3.2)
    with s.at(10.6, -8.4, 180, .1, 1.05): t.crane(s, 6.4, 3.4, OAK, load="blocks")
    if s.detail < 2:
        with s.here(3.2, -10.4, .1, 70): wheel(s, 1.4)
        with s.here(1.0, -10.8, .1, 60): wheel(s, 1.4)
        with s.at(9.4, -.6, 0, .1): t.firewood(s, 2.2, 5)
        with s.at(12.4, -3.4, 0, .1): t.barrel(s)
        with s.at(-12.4, -10.6, 0, .1): t.barrel(s, open_="water")
        greenery(s, 13.4, 13.2, 1.1, 26, .2, greens=GREENS)
    colours(s, st, 13.4, 1.0, 0, 11.4, (3.2, 1.9), garrison=(-13.8, 13.8, 0, 11.0))


def ram(s):
    """A ram under a roof of hides on four wheels."""
    s.use("fixed", OAK)
    for x in (-1.6, 1.6):
        s.bar(vec(x, -3.6, 1.0), vec(x, 3.6, 1.0), .3, .3)
        for y in (-3.2, 0, 3.2):
            s.bar(vec(x, y, 1.0), vec(0, y, 4.3), .22, .22)
        for y in (-2.4, 2.4):
            with s.here(x * 1.18, y, .85, 90): wheel(s, .85, 8)
    s.use("fixed", (.40, .30, .22)), s.pole(vec(0, -5.6, 2.1), vec(0, 4.0, 2.1), .42, .36, "bark", s.segments(9, 6, 4))
    s.use("fixed", (.46, .46, .48)), s.lathe(vec(0, -5.4, 2.1), [(.46, -.3), (.48, .3), (.40, .8), (.02, .95)], "iron", s.segments(9, 6, 4), up=-Y)
    s.use("fixed", (.62, .46, .32))
    for k in (-1, 1):
        e = [vec(k * 1.75, -3.7, 1.7), vec(k * 1.75, 1.4, 1.7), vec(0, 1.4, 4.5), vec(0, -3.7, 4.5)]
        s.poly(e if k > 0 else e[::-1], "hide"), s.poly([p - Z * .05 for p in (e[::-1] if k > 0 else e)], "hide")


def wagon(s, cover=False, tint=PALE):
    """A wagon with four wheels; with a cover of cloth it is a home."""
    s.use("fixed", tint), s.block(-1.25, 1.25, -2.7, 2.7, 1.15, 1.35, "planks", "TBNESW")
    for x in (-1.3, 1.3):
        s.block(x - .07, x + .07, -2.7, 2.7, 1.35, 2.2, "planks", "TBNESW")
        for y in (-1.8, 1.8):
            with s.here(x * 1.22, y, 1.05, 90): wheel(s, 1.05, 8)
    for y in (-2.7, 2.7):
        s.use("fixed", tint), s.block(-1.25, 1.25, y - .07, y + .07, 1.35, 2.2, "planks", "TBNESW")
    s.use("fixed", OAK), s.sweep([vec(0, -2.6, 1.1), vec(0, -4.8, 1.0)], [.10, .08], "wood", 6)
    if cover:
        k = 6 if s.detail < 2 else 4
        arc = [(1.35 * math.cos(math.pi * i / k), 2.2 + 1.75 * math.sin(math.pi * i / k)) for i in range(k + 1)]
        s.use("fixed", (.86, .78, .62) if cover is True else None) if cover != "player" else s.use("player")
        for (a0, b0), (a1, b1) in zip(arc, arc[1:]):
            s.quad(vec(a0, -2.8, b0), vec(a0, 2.8, b0), vec(a1, 2.8, b1), vec(a1, -2.8, b1), "linen", 2, 1), s.quad(vec(a1, -2.8, b1 - .04), vec(a1, 2.8, b1 - .04), vec(a0, 2.8, b0 - .04), vec(a0, -2.8, b0 - .04), "linen", 2, 1)
        s.use("fixed", (.12, .10, .08)), s.poly([vec(a, 2.7, b) for a, b in arc], "dark"), s.poly([vec(a, -2.1, b) for a, b in arc[::-1]], "dark")
        if s.detail == 0:
            s.use("fixed", OAK)
            for y in (-2.75, -.9, .9, 2.75):
                s.sweep([vec(a * 1.01, y, b + .02) for a, b in arc], [.05] * (k + 1), "wood", 4)
    elif s.detail < 2:
        with s.at(0, .3, 0, 1.35, .8): t.hay(s, 1.4, 2.4, .7)


# Towers ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def broch(s, st):
    """A round tower of dry stones, as they stand by the northern sea."""
    yard(s, 5.9)
    n = s.segments(24, 14, 8)
    prof = [(5.0, -1.2), (4.8, 1.0), (4.2, 4.0), (3.75, 7.0), (3.55, 9.6), (3.6, 10.8)]
    s.use("fixed", (.70, .68, .62)), s.lathe(vec(0, 0, 0), prof, "drywall", n)
    s.use("fixed", (.76, .74, .68)), s.lathe(vec(0, 0, 0), [(3.72, 10.7), (3.72, 11.0), (2.6, 11.0)], "stone", n)
    with s.here(0, 0, 0):
        s.use("fixed", (.12, .10, .09)), s.poly([vec(-.85, -5.0, .1), vec(.85, -5.0, .1), vec(.65, -4.62, 3.0), vec(-.65, -4.62, 3.0)], "dark")
        s.use("fixed", (.80, .78, .72))
        for q in (-1, 1):
            s.bar(vec(q * 1.1, -4.96, 0), vec(q * .85, -4.56, 3.1), .5, .6, "stone")
        s.bar(vec(-1.5, -4.52, 3.35), vec(1.5, -4.52, 3.35), .7, .55, "stone", up=Z)
    for a, z, q in ((40, 4.6, 4.08), (140, 6.4, 3.84), (230, 5.2, 4.0), (320, 7.4, 3.72), (0, 6.6, 3.82)):
        with s.here(0, 0, 0, a): s.use("fixed", (.10, .09, .08)), s.poly([vec(-.24, -q - .02, z), vec(.24, -q - .02, z), vec(.24, -q + .06, z + 1.2), vec(-.24, -q + .06, z + 1.2)], "dark")
    m = 12 if s.detail == 0 else 8 if s.detail == 1 else 4
    for i in range(m):
        a = 2 * math.pi * (i + .5) / m
        s.use("fixed", OAK), s.pole(vec(math.cos(a) * 3.3, math.sin(a) * 3.3, 10.8), vec(math.cos(a) * 3.3, math.sin(a) * 3.3, 14.3), .15, .13, "bark", 5)
    for i in range(m):                               # breastwork of wicker
        a, b = 2 * math.pi * (i + .5) / m, 2 * math.pi * (i + 1.5) / m
        with s.here(0, 0, 11.0): t.fence(s, vec(math.cos(a) * 3.45, math.sin(a) * 3.45, 0), vec(math.cos(b) * 3.45, math.sin(b) * 3.45, 0), 1.5, (.62, .48, .32), wicker=True, step=9)
    s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 0, 0), 3.4, 14.3, 4.2, "thatch", 1.1, n, .5, .92, 0, st.wood)
    drape(s, 0, -3.72, 10.6, w=1.6, h=3.4, emblem=st.emblem)
    if s.detail < 2:
        shields_on(s, st, [(-2.2, -2.85, 11.8, -38), (2.2, -2.85, 11.8, 38)], .8)
        with s.at(-4.6, -2.8, 0, .1): t.firewood(s, 1.0, 4)
        with s.at(4.4, -2.8, 0, .1): t.barrel(s)
        greenery(s, 5.0, 1.4, 1.0, 24, .3, greens=GREENS)
    colours(s, st, 0, 0, 18.6, 4.2, (3.0, 1.8), garrison=(3.0, 1.6, 11, 6.4))


def timber_tower(s, st, high=8.0, w=2.7, roof="thatch"):
    """A watch tower of trunks."""
    floor(s, -4.4, 4.4, -3.9, 3.9, "earth", (.66, .54, .39))
    g.framework(s, -w, w, -w + .2, w - .2, 0, high, OAK, .27, .06, True, 2)
    a, b = w - .1, w - .3
    s.use("fixed", PALE), s.block(-a - .5, a + .5, -b - .5, b + .5, high - .12, high + .12, "planks", "TBNESW")
    with s.here(0, 0, high + .12):
        for p, q in (((-a - .4, -b - .4), (a + .4, -b - .4)), ((a + .4, -b - .4), (a + .4, b + .4)), ((a + .4, b + .4), (-a - .4, b + .4)), ((-a - .4, b + .4), (-a - .4, -b - .4))):
            t.fence(s, vec(*p, 0), vec(*q, 0), 1.5, (.60, .46, .32), wicker=True, step=2.6)
        for x in (-a, a):
            for y in (-b, b):
                s.use("fixed", OAK), s.pole(vec(x, y, 0), vec(x, y, 3.6), .15, .13, "bark", 6)
        s.use("fixed", SHINGLE if roof == "shingles" else st.roof_tint), s.hip_roof(-a, a, -b, b, 3.6, 2.7, roof, .9, wood=OAK, thick=.45 if roof == "thatch" else None)
        shields_on(s, st, [(-1.2, -b - .5, .8, 0), (1.2, -b - .5, .8, 0)], .75)
    with s.here(1.2, -w - .4, 0, 0, 1.5): t.ladder(s, high / 1.5, .7)
    drape(s, -.9, -b - .56, high, w=1.4, h=2.8, emblem=st.emblem)
    if s.detail < 2:
        with s.at(-3.4, -2.6, 0, .1): t.firewood(s, 1.0, 3)
        with s.at(3.6, 1.2, 0, .1): t.barrel(s)
        greenery(s, -3.8, 2.4, .9, 22, .2, greens=GREENS)
    colours(s, st, 0, 0, high + 6.2, 4.2, (2.6, 1.6), garrison=(-a, b, high, 7.0))


def outpost(s, st):
    """One guard stands on a platform between four trunks."""
    g.framework(s, -1.9, 1.9, -1.9, 1.9, 0, 7.8, OAK, .22, .10, True, 2)
    s.use("fixed", PALE), s.block(-1.6, 1.6, -1.6, 1.6, 7.76, 8.0, "planks", "TBNESW")
    with s.here(0, 0, 8.0):
        for p, q in (((-1.5, -1.5), (1.5, -1.5)), ((1.5, -1.5), (1.5, 1.5)), ((1.5, 1.5), (-1.5, 1.5)), ((-1.5, 1.5), (-1.5, -1.5))):
            t.fence(s, vec(*p, 0), vec(*q, 0), 1.25, (.60, .46, .32), wicker=True, step=1.6)
        for x in (-1.45, 1.45):
            for y in (-1.45, 1.45):
                s.use("fixed", OAK), s.pole(vec(x, y, 0), vec(x, y, 4.4), .11, .10, "bark", 5)
        s.use("fixed", st.roof_tint), s.hip_roof(-1.45, 1.45, -1.45, 1.45, 4.4, 1.9, "thatch", .7, wood=OAK, thick=.35)
    with s.here(0, -2.2, 0, 0, 1.5): t.ladder(s, 5.3, .4)
    drape(s, 0, -1.66, 7.8, w=1.2, h=2.4, emblem=18)
    if s.detail < 2:
        with s.at(-2.4, -2.0, 0, 0): t.firewood(s, .9, 3)
        greenery(s, 2.5, 2.0, .8, 20, .2, greens=GREENS)
    colours(s, st, 1.3, 1.3, 13.4, 3.4, (2.4, 1.5))


# Water ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def landing(s, st, gaul=False):
    """A pier with a boat house; the water lies in front."""
    z = 1.5
    s.use("fixed", (.52, .45, .36)), s.block(-5.8, 5.8, 1.6, 11.8, -5.0, z, "earth", cap_strip="planks" if gaul else "gravel", bevel=.2)
    s.use("fixed", OAK)
    for i in range(14 if s.detail == 0 else 8 if s.detail == 1 else 5):
        x = -5.6 + 11.2 * i / (13 if s.detail == 0 else 7 if s.detail == 1 else 4)
        s.pole(vec(x, 1.4, -5), vec(x, 1.4, z + s.chance(.0, .35)), .30, .28, "bark", s.segments(6, 5, 4))
    big.pier(s, -4.8, -1.6, -11.6, 1.6, z, PALE), big.pier(s, -1.6, 4.0, -11.2, -8.4, z, PALE)
    with s.here(0, 0, z):
        if gaul:
            house(s, st, -5.2, 1.6, 5.2, 11.2, 3.4, 3.4, "y", S=[door(st, 0, 2.2, 3.0, .02, steps=0), pane(st, -2.3), pane(st, 2.3)], W=panes(st, 2, 3), E=panes(st, 1, 0), N=panes(st, 2, 3), base=False)
        else:
            hut(s, st, 3.1, 2.7, 3.8, 0, (0,), (), 1.8, 2.7, band=(("scrolls", WOAD, 1.3, 1.95),), posts=True, x=-2.4, y=7.8)
        for x in (2.6, 5.4):
            for y in (3.0, 7.0, 11.0):
                s.use("fixed", OAK), s.pole(vec(x, y, -.2), vec(x, y, 3.0), .18, .15, "bark", 6)
        s.use("fixed", st.roof_tint), s.gable_roof(2.6, 5.4, 3.0, 11.0, 3.0, 2.0, "y", "thatch", .7, .6, "wicker", (.72, .56, .36), OAK, thick=.42)
        with s.here(4.0, 7.0, .1, 0, 1.2): t.boat(s, 5.6, 1.5, (.44, .33, .24), "player", oars=False, swim=False)
    with s.here(1.2, -5.0, .15, 8, 1.35): t.boat(s, 5.0, 1.6, (.50, .36, .24))
    with s.here(4.8, -3.4, .15, 0, 1.0):              # a boat of hides
        s.use("fixed", (.52, .38, .27)), s.lathe(vec(0, 0, 0), [(.5, -.3), (1.2, -.05), (1.45, .5), (1.38, .52), (1.1, .05), (.02, -.05)], "hide", s.segments(14, 9, 6)), s.use("fixed", PALE), s.bar(vec(-1.3, 0, .42), vec(1.3, 0, .42), .3, .08)
    if s.detail < 2:
        with s.at(-3.8, 2.8, 0, z): t.fish_rack(s, 1.9, 1.5)
        with s.at(.8, 3.0, 0, z): t.basket(s, content="fish")
        with s.at(-4.2, -4.0, 0, z): t.crate(s, content="fish")
        with s.at(-2.4, -8.6, 0, z): t.barrel(s)
        with s.at(2.6, -9.6, 0, z): t.net(s, 1.6, 1.1)
        with s.at(-4.4, -10.8, 0, z): t.bollard(s)
        with s.at(3.6, -10.8, 0, z): t.bollard(s)
    s.flag(vec(-4.4, -11.0, z), 7.4, (1.6, 3.2), 0, hang=True, emblem=st.emblem, r=.11)
    colours(s, st, -5.2, 11.0, z, 9.6, (2.8, 1.7), garrison=(2.2, 11.4, z, 8.8))


def crannog(s, st):
    """An island of trunks and stones in a lake with the hall of a prince on it."""
    z = 1.7
    n = s.segments(36, 22, 12)
    s.use("fixed", (.52, .48, .40)), s.lathe(vec(0, 1.0, 0), [(16.4, -5.0), (15.6, -.6), (14.6, .5), (13.2, .9), (.02, 1.0)], "gravel", n)
    m = 60 if s.detail == 0 else 30 if s.detail == 1 else 14
    for i in range(m):
        a = 2 * math.pi * i / m
        q = 13.4 + s.chance(-.25, .25)
        s.use("fixed", shade_of(OAK, s.chance(.75, 1.15))), s.pole(vec(math.cos(a) * q, 1 + math.sin(a) * q, -4), vec(math.cos(a) * q, 1 + math.sin(a) * q, z + s.chance(-.3, .5)), .30, .27, "bark", s.segments(6, 5, 4))
    s.use("fixed", PALE), s.lathe(vec(0, 1.0, 0), [(13.2, z - .5), (13.2, z), (.02, z + .05)], "planks", n)
    big_round(s, st, 7.4, 3.6, 7.4, 0, 3.4, z, sides=s.segments(26, 15, 9), porch=2.2, panes_=(80, 130, 230, 280), tier=(3.4, 1.7, 3.8))
    ring = [(math.cos(a) * 12.6, 1 + math.sin(a) * 12.6) for a in (2 * math.pi * i / 24 for i in range(25))]
    with s.here(0, 0, z):
        for i, (a, b) in enumerate(zip(ring, ring[1:])):
            if i in (17, 18):                        # the way to the pier
                continue
            t.fence(s, vec(*a, 0), vec(*b, 0), 1.6, (.58, .44, .30), wicker=True)
        hut(s, st, 2.4, 2.4, 2.9, 50, (0,), (), 1.4, 2.3, wall="wicker", tint=(.74, .57, .37), x=-9.0, y=-1.4)
        hut(s, st, 2.4, 2.4, 2.9, -50, (0,), (), 1.4, 2.3, wall="wicker", tint=(.74, .57, .37), x=9.0, y=-1.4)
        granary(s, st, 9.0, 7.6, 2.8, 2.8, -30), totem(s, -4.4, -7.6, 5.6), totem(s, 4.4, -7.6, 5.6)
        if s.detail < 2:
            with s.at(-8.6, 7.4, 0, .1): t.fish_rack(s, 2.4, 1.8)
            with s.at(6.6, -6.6, 0, .1): t.campfire(s, .7, True, True)
            with s.at(-7.4, -6.0, 0, .1): t.net(s, 1.8, 1.2)
            with s.at(-6.4, 10.2, 0, .1): t.firewood(s, 1.6, 4)
            with s.at(3.2, -10.2, 0, .1): t.barrel(s)
            with s.at(-3.0, -10.4, 0, .1): t.basket(s, content="fish")
        shields_on(s, st, [(-2.6, -4.2, 2.6, 18), (2.6, -4.2, 2.6, -18)], .85)
    big.pier(s, -2.0, 2.0, -19.4, -12.0, z, PALE)
    for q in (-1, 1):
        s.use("fixed", OAK), s.pole(vec(q * 2.4, -12.2, -1), vec(q * 2.4, -12.2, z + 4.6), .30, .26, "bark", 7)
    s.pole(vec(-3.0, -12.2, z + 4.3), vec(3.0, -12.2, z + 4.3), .22, .22, "bark", 6), drape(s, 0, -12.36, z + 4.2, w=1.5, h=1.7, emblem=st.emblem)
    with s.here(4.4, -15.6, .15, 6, 1.4): t.boat(s, 5.0, 1.6, (.50, .36, .24))
    with s.here(-4.6, -16.4, .15, -8, 1.3): t.boat(s, 4.6, 1.5, (.42, .31, .22), (.86, .74, .50))
    colours(s, st, -6.4, 12.0, z, 12.0, (3.2, 1.9), garrison=(6.4, 12.0, z, 11.6))


# What is holy --------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def nemeton(s, st):
    """A clearing under oaks: a ring of stones, carved posts, a small round temple."""
    floor(s, -12.0, 12.0, -12.0, 12.0, "turf", (.46, .56, .30))
    s.use("fixed", (.40, .33, .25)), s.lathe(vec(0, 0, 0), [(8.4, .10), (8.3, .13), (.02, .16)], "earth", s.segments(30, 18, 10))
    hut(s, st, 3.2, 3.0, 4.2, 0, (0,), (), 1.8, 2.8, band=(("scrolls", WOAD, 1.4, 2.1), ("rope", OCHRE, 1.27, 1.4), ("rope", OCHRE, 2.1, 2.23)), posts=True, y=5.2, porch=1.3)
    for i in range(9):
        a = math.radians(-90 + 32 + 296 * i / 8)
        if abs(math.sin(a) - 1) < .18:
            continue
        menhir(s, math.cos(a) * 8.0, math.sin(a) * 8.0, 3.2 + (i % 3) * .5, 1.3, math.degrees(a) - 90, sign=0 if i % 2 == 0 else None)
    for q in (-1, 1):
        totem(s, q * 2.6, -9.6, 6.2), oak_tree(s, q * 9.6, 8.2, 9.4, 3.6)
    oak_tree(s, -10.2, -3.0, 8.0, 2.8, greens=DARK_GREENS), birch(s, 10.4, -4.4, 6.6), birch(s, 9.4, -8.6, 5.8)
    with s.here(0, -1.8, .1):                          # altar
        s.use("fixed", (.66, .66, .62)), s.block(-1.5, 1.5, -.8, .8, .75, 1.15, "rock_layer", bevel=.08), s.block(-1.1, -.6, -.6, .6, -.3, .75, "rock", bevel=.05), s.block(.6, 1.1, -.6, .6, -.3, .75, "rock", bevel=.05)
        s.use("fixed", (.78, .70, .50)), s.lathe(vec(0, 0, 1.15), [(.2, 0), (.5, .15), (.55, .4), (.48, .42), (.1, .2)], "bronze", 10)
    for q in (-1, 1):
        with s.at(q * 3.2, -3.6, 0, .1): t.brazier(s)
    if s.detail < 2:
        with s.at(-4.6, 2.2, 0, .1): t.pool(s, 2.0, 1.6, STONE, (.14, .30, .30), .2, .2)
        boar(s, 4.8, 1.8, .1, 3.2, -30)
        for x, y in ((-6.2, -6.0), (6.0, -6.2), (-11.0, 3.6), (11.0, 2.2)):
            greenery(s, x, y, 1.0, 24, .4, greens=GREENS)
    colours(s, st, -5.4, 10.4, 0, 11.4, (2.8, 1.7), garrison=(5.4, 10.4, 0, 10.8))


def mill(s, st, gaul=False):
    """A round shelter over a great mill that two people turn."""
    yard(s, 4.6)
    for i in range(8 if s.detail < 2 else 4):
        a = 2 * math.pi * (i + .5) / (8 if s.detail < 2 else 4)
        s.use("fixed", OAK), s.pole(vec(math.cos(a) * 3.3, math.sin(a) * 3.3, -.4), vec(math.cos(a) * 3.3, math.sin(a) * 3.3, 3.2), .2, .17, "bark", 6)
    s.use("fixed", st.roof_tint), s.cone_roof(vec(0, 0, 0), 3.3, 3.2, 3.6 if not gaul else 2.6, "thatch" if not gaul else "shingles", .9, s.segments(18, 11, 7), .48 if not gaul else .2, .94, 0, st.wood) if not gaul else (s.use("fixed", SHINGLE), s.cone_roof(vec(0, 0, 0), 3.3, 3.2, 3.0, "shingles", .9, s.segments(18, 11, 7), .2, 1.0, 0, st.wood))
    n = s.segments(16, 10, 6)
    s.use("fixed", (.62, .60, .56)), s.lathe(vec(0, 0, 0), [(1.5, -.2), (1.45, .8), (1.0, .85)], "rubble", n), s.lathe(vec(0, 0, .85), [(1.1, 0), (1.12, .3), (1.05, .34)], "stone", n), s.lathe(vec(0, 0, 1.2), [(1.0, 0), (1.02, .34), (.9, .42), (.25, .30), (.02, .1)], "stone", n)
    s.use("fixed", OAK), s.bar(vec(-2.3, 0, 1.45), vec(2.3, 0, 1.45), .16, .16), s.pole(vec(0, 0, 1.4), vec(0, 0, 3.6), .10, .10, "wood", 6)
    if s.detail < 2:
        with s.at(-2.6, -3.2, 0, .1): t.sacks(s, 4)
        with s.at(2.6, -3.0, 0, .1): t.basket(s, content="grain")
        with s.at(3.4, -1.6, 0, .1): t.basket(s, content="grain")
    drape(s, 0, -3.4, 3.2, w=1.0, h=1.0, emblem=st.emblem)
    colours(s, st, -3.6, 2.6, 0, 8.0, (2.2, 1.4), garrison=(3.6, 2.6, 0, 7.6))


# The seats of power -------------------------------------------------------------------------------------------------------------------------------------------------------------------

def brit_centre(s, st):
    """The hall of the chieftain: a double roof, painted walls, gate with carved posts."""
    yard(s, 15.2)
    big_round(s, st, 8.6, 4.0, 8.2, 0, 3.0, sides=s.segments(30, 17, 10), porch=2.6, door_w=3.0, door_h=3.9, panes_=(60, 100, 140, 220, 260, 300), tier=(4.2, 2.0, 4.6))
    hut(s, st, 2.9, 2.7, 3.6, 46, (0,), (), 1.6, 2.6, band=(("scrolls", MADDER, 1.3, 1.95),), posts=True, x=-11.2, y=-1.6), hut(s, st, 2.9, 2.7, 3.6, -46, (0,), (), 1.6, 2.6, band=(("scrolls", OCHRE, 1.3, 1.95),), posts=True, x=11.2, y=-1.6)
    ring_fence(s, 14.6, 46, 2.2, "wicker", steps=20 if s.detail < 2 else 12, tint=(.58, .44, .30))
    for q in (-1, 1):
        totem(s, q * 5.4, -12.6, 6.6), totem(s, q * 3.8, -9.0, 5.2)
        menhir(s, q * 8.6, -9.4, 3.8, 1.4, 20 * q, sign=0)
        with s.at(q * 3.2, -6.6, 0, .1): t.brazier(s, tint=(.40, .38, .36))
    feast(s, -7.2, -5.6), war_chariot(s, 7.6, -5.4, 30)
    shields_on(s, st, [(-3.0, -5.6, 2.9, 20), (3.0, -5.6, 2.9, -20), (-5.0, -4.6, 2.9, 34), (5.0, -4.6, 2.9, -34)], .95)
    carnyx(s, -2.2, -8.6, .1, -20), boar(s, 2.2, -8.8, .1, 3.8, 20)
    if s.detail < 2:
        with s.at(-11.6, 5.6, 0, .1): t.firewood(s, 2.0, 5)
        with s.at(11.4, 5.6, 0, .1): t.haystack(s, 1.1, 2.2)
        with s.at(9.6, 8.8, 0, .1): t.barrel(s)
        with s.at(-9.8, 8.6, 0, .1): t.barrel(s, open_="water")
        with s.at(-4.0, -11.2, 0, .1): t.basket(s, content="apples")
        for a in (60, 120, 240, 300):
            q = math.radians(a)
            greenery(s, math.sin(q) * 13.6, -math.cos(q) * 13.6, 1.1, 26, .3, greens=GREENS)
    oak_tree(s, -10.4, 11.0, 8.6, 3.0)
    colours(s, st, 0, 3.0, 17.6, 5.4, (4.0, 2.4), garrison=(9.4, 11.2, 0, 14.0))
    for q in (-1, 1):
        s.flag(vec(q * 6.8, -13.4, 0), 8.4, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12)


def hill_wall(s, st, r, gate_deg, walk, high, x=0.0, y=0.0, thick=2.6, steps=None):
    """A round rampart of stone and timber with a palisade on it."""
    m = steps or (22 if s.detail == 0 else 16 if s.detail == 1 else 11)
    start, sweep = math.radians(-90 + gate_deg / 2), math.radians(360 - gate_deg)
    at_ = lambda q, i: vec(x + math.cos(start + sweep * i / m) * q, y + math.sin(start + sweep * i / m) * q, 0)
    for i in range(m):
        a, b, c, d = at_(r, i), at_(r, i + 1), at_(r - thick, i), at_(r - thick, i + 1)
        s.use("fixed", st.fort_tint), s.wall(a[:2], b[:2], -1.6, walk, st.fort, batter=.35)
        s.use("fixed", shade_of(st.fort_tint, .94)), s.wall(d[:2], c[:2], -1.6, walk, st.fort)
        s.use("fixed", PALE), s.poly([a + Z * walk, b + Z * walk, d + Z * walk, c + Z * walk], "planks")
        if s.detail < 2:
            s.use("fixed", OAK), s.pole(at_(r + .16, i) - Z, at_(r - .14, i) + Z * (walk + .3), .24, .20, "bark", 6)
            for v in (.36, .72):
                s.bar(at_(r + .06 - .2 * v, i) + Z * walk * v, at_(r + .06 - .2 * v, i + 1) + Z * walk * v, .22, .20, "wood", up=Z)
        t.palisade(s, (at_(r - .5, i))[:2], (at_(r - .5, i + 1))[:2], high, .20, OAK, z=walk, rails=False)
    return start, sweep


def brit_fortress(s, st):
    """A dun: a ring of stone and timber on a hill, a gate between two towers, the great hall inside."""
    n = s.segments(34, 20, 12)
    s.use("fixed", (.46, .55, .30)), s.lathe(vec(0, 0, 0), [(17.6, -1.5), (17.0, .15), (15.9, .35), (.02, .4)], "turf", n)
    with s.here(0, 0, .35):
        s.use("fixed", (.66, .54, .39)), s.lathe(vec(0, 0, 0), [(13.4, .02), (.02, .06)], "earth", n)
        hill_wall(s, st, 16.0, 34, 4.8, 2.4)
        big_round(s, st, 6.4, 3.8, 6.8, 0, 3.6, sides=s.segments(26, 15, 9), porch=2.2, panes_=(90, 270), tier=(3.0, 1.8, 3.6))
        hut(s, st, 2.6, 2.6, 3.3, 60, (0,), (), 1.5, 2.4, x=-9.8, y=-1.8, posts=True), hut(s, st, 2.6, 2.6, 3.3, -60, (0,), (), 1.5, 2.4, x=9.8, y=-1.8, posts=True)
        for q in (-1, 1):                            # towers beside the gate
            with s.here(q * 5.0, -14.8):
                mass(s, st, -2.3, 2.3, -2.3, 2.3, 7.0, roof=None, wall=st.fort, tint=st.fort_tint, base=False, batter=.3, S=[dict(c=0, z=3.6, w=.5, h=1.3, look=("windows", 12), frame="none", deep=.5, sill=False)])
                for x in (-2.2, 2.2):
                    for y in (-2.2, 2.2):
                        s.use("fixed", OAK), s.pole(vec(x * 1.02, y * 1.02, -1), vec(x * .9, y * .9, 11.0), .26, .20, "bark", 7)
                s.use("fixed", PALE), s.block(-2.5, 2.5, -2.5, 2.5, 6.9, 7.15, "planks", "TBNESW")
                with s.here(0, 0, 7.15):
                    for a, b in (((-2.4, -2.4), (2.4, -2.4)), ((2.4, -2.4), (2.4, 2.4)), ((2.4, 2.4), (-2.4, 2.4)), ((-2.4, 2.4), (-2.4, -2.4))):
                        t.fence(s, vec(*a, 0), vec(*b, 0), 1.6, (.60, .46, .32), wicker=True, step=2.4)
                s.use("fixed", st.roof_tint), s.hip_roof(-2.0, 2.0, -2.0, 2.0, 10.9, 2.7, "thatch", 1.0, wood=OAK, thick=.5)
                drape(s, 0, -2.6, 6.8, w=1.6, h=3.6, emblem=st.emblem)
                shields_on(s, st, [(0, -2.56, 7.9, 0)], .9)
        s.use("fixed", PALE), s.block(-2.8, 2.8, -15.9, -13.4, 5.6, 5.85, "planks", "TBNESW")
        t.palisade(s, (-2.8, -15.8), (2.8, -15.8), 1.8, .18, OAK, z=5.8, rails=False)
        g.leaves_of_gate(s, -2.6, 2.6, -15.0, .1, 5.4, "planks", (.50, .35, .23))
        war_chariot(s, 5.4, -6.6, 24), feast(s, -5.8, -6.8), totem(s, -3.0, -9.4, 5.2), totem(s, 3.0, -9.4, 5.2)
        if s.detail < 2:
            with s.at(-10.6, 4.6, 90, .1): t.spear_rack(s, 2.2, 7, 3, (14, 18, 20), OAK, True)
            with s.at(10.4, 4.8, -90, .1): t.spear_rack(s, 2.2, 7, 3, (18, 14, 20), OAK, True)
            with s.at(8.8, 8.4, 0, .1): t.firewood(s, 1.8, 5)
            with s.at(-8.8, 8.6, 0, .1): t.barrel(s, open_="water")
        colours(s, st, 0, 3.6, 14.4, 5.6, (4.0, 2.4), garrison=(8.6, 10.2, 0, 13.0))
        for q in (-1, 1):
            s.flag(vec(q * 7.8, -16.6, -.3), 7.6, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.12)
            greenery(s, q * 12.6, -11.8, 1.2, 28, .2, greens=GREENS)


def emain_macha(s, st):
    """The great hall on the mound of Emain Macha: rings of posts under one gigantic roof, an alley of stones, fires for the gods."""
    n = s.segments(56, 32, 18)
    s.use("fixed", (.46, .56, .30)), s.lathe(vec(0, 0, 0), [(29.0, -1.0), (28.4, .3), (25.4, .7), (24.4, .1), (22.4, .1), (21.2, 1.9), (20.6, 2.1), (.02, 2.2)], "turf", n)
    z = 2.1
    k = 13.6
    with s.here(0, 1.6, z):
        s.use("fixed", (.68, .56, .40)), s.lathe(vec(0, 0, 0), [(18.0, .04), (.02, .10)], "earth", n)
        r1, r2, r3 = 15.6, 10.4, 5.4
        bands = (("scrolls", WOAD, 1.9, 2.7), ("rope", OCHRE, 1.72, 1.9), ("rope", OCHRE, 2.7, 2.88), ("zigzag", MADDER, .6, 1.0))
        # ring walls and roofs from outside to inside
        lower = 4.4
        m = 36 if s.detail == 0 else 20 if s.detail == 1 else 12
        for i in range(m):
            a, b = 2 * math.pi * i / m - math.pi / 2 + math.pi / m, 2 * math.pi * (i + 1) / m - math.pi / 2 + math.pi / m
            p, q = (math.cos(a) * r1, math.sin(a) * r1), (math.cos(b) * r1, math.sin(b) * r1)
            if i in (m - 1,):
                holes = [dict(door(st, 0, min(2.6, math.dist(p, q) - .1), 3.9, .02, steps=0), s=math.dist(p, q) / 2)]
            elif i % 3 == 0 and s.detail < 2:
                holes = [dict(pane(st, 0, 3.0, .8, .9), s=math.dist(p, q) / 2)]
            else:
                holes = []
            s.use("fixed", st.wall_tint), s.wall(p, q, -.6, lower, "daub", holes)
            if i != m - 1 and s.detail < 2:
                f = 1.002
                for strip, c, z0, z1 in bands[:3]:
                    if holes:
                        continue
                    s.use("fixed", c), s.quad(vec(p[0] * f, p[1] * f, z0), vec(q[0] * f, q[1] * f, z0), vec(q[0] * f, q[1] * f, z1), vec(p[0] * f, p[1] * f, z1), strip, 1)
            s.use("fixed", OAK), s.pole(vec(math.cos(a) * (r1 + 1.5), math.sin(a) * (r1 + 1.5), -.4), vec(math.cos(a) * (r1 + 1.5), math.sin(a) * (r1 + 1.5), 3.7), .30, .26, "bark", s.segments(7, 5, 4))
            if s.detail == 0 and i % 2 == 0:
                s.use("fixed", (OCHRE, WOAD, MADDER)[i // 2 % 3]), s.lathe(vec(math.cos(a) * (r1 + 1.5), math.sin(a) * (r1 + 1.5), 2.0), [(.30, 0), (.34, .05), (.34, .5), (.30, .55)], "wood", 7)
        straw = st.roof_tint
        s.use("fixed", straw), s.cone_roof(vec(0, 0, 0), r1, lower, 8.8, "thatch", 2.2, n, .62, 1.0, r2 - .6, st.wood)
        z2 = lower + 8.8 * (1 - r2 / r1)
        for r, h2, zz in ((r2, 2.6, z2), ):
            s.use("fixed", st.wall_tint), s.lathe(vec(0, 0, zz), [(r - .1, -1.0), (r - .1, h2)], "daub", n)
            s.use("fixed", MADDER), s.lathe(vec(0, 0, zz), [(r - .06, h2 - 1.05), (r - .06, h2 - .3)], "scrolls", n)
            for i in range(24 if s.detail == 0 else 12 if s.detail == 1 else 0):
                with s.here(0, 0, zz, 360 / (24 if s.detail == 0 else 12) * i): s.use("fixed", OAK), s.pole(vec(0, -r, -.6), vec(0, -r, h2), .20, .18, "bark", 6)
        e2 = z2 + 2.6
        s.use("fixed", shade_of(straw, 1.04)), s.cone_roof(vec(0, 0, 0), r2, e2, 7.4, "thatch", 1.7, n, .6, 1.0, r3 - .5, st.wood)
        z3 = e2 + 7.4 * (1 - r3 / r2)
        s.use("fixed", st.wall_tint), s.lathe(vec(0, 0, z3), [(r3 - .1, -.8), (r3 - .1, 2.2)], "daub", s.segments(30, 18, 10)), s.use("fixed", WOAD), s.lathe(vec(0, 0, z3), [(r3 - .06, 1.1), (r3 - .06, 1.8)], "scrolls", s.segments(30, 18, 10))
        for i in range(12 if s.detail < 2 else 0):
            with s.here(0, 0, z3, 30 * i): s.use("fixed", OAK), s.pole(vec(0, -r3, -.4), vec(0, -r3, 2.2), .18, .16, "bark", 6), s.picture(vec(.9, -r3 * .985, .2), vec(1.8, -r3 * .955, .2), vec(1.8, -r3 * .955, 1.0), vec(.9, -r3 * .985, 1.0), "windows", 14) if i % 2 else None
        s.use("fixed", straw), s.cone_roof(vec(0, 0, 0), r3, z3 + 2.2, 5.6, "thatch", 1.4, s.segments(30, 18, 10), .6, .95, 0, st.wood)
        tip = z3 + 2.2 + 5.6
        s.use("fixed", OAK), s.pole(vec(0, 0, tip - 1), vec(0, 0, tip + 3.4), .26, .16, "bark", 7)
        s.use("fixed", GOLD), s.lathe(vec(0, 0, tip + .6), [(.4, 0), (.5, .15), (.4, .3)], "bronze", 10)
        with s.here(0, 0, tip + 2.6): sun(s, 1.5)
        # the porch
        with s.here(0, -r1 - 1.2):
            for q in (-1, 1):
                s.use("fixed", OAK), s.pole(vec(q * 2.6, -2.4, -.4), vec(q * 2.6, -2.4, 6.2), .42, .36, "bark", 8)
                shields_on(s, st, [(q * 5.4, .7, 2.5, 12 * -q), (q * 8.4, 2.5, 2.5, 22 * -q)], 1.1)
            s.pole(vec(-3.4, -2.4, 6.0), vec(3.4, -2.4, 6.0), .30, .30, "bark", 7)
            s.use("fixed", straw), s.gable_roof(-2.8, 2.8, -2.8, 3.0, 5.6, 3.0, "y", "thatch", .8, .7, "daub", st.wall_tint, OAK, gables=(True, False))
            horns(s, (0, -3.6, 9.3), 0, 1.4)
            spiral(s, vec(0, -2.86, 6.9), .8, WOAD, 2.4, .08)
    # stairs, alley, stones, fires
    s.use("fixed", (.72, .70, .64)), s.steps(-2.6, 2.6, -24.6, -20.4, 0, z, "S", "stone", cheeks=.5, n=7)
    s.use("fixed", (.68, .56, .40)), s.block(-2.4, 2.4, -28.6, -24.4, -.4, .75, "earth", "TSEW")
    for q in (-1, 1):
        for i in range(3):
            menhir(s, q * (4.2 + i * .9), -26.4 + i * 1.2 + (.6 if i == 2 else 0), 4.6 - .5 * i, 1.5, -8 * q, sign=0 if i != 1 else None, z=.4)
        totem(s, q * 4.0, -18.2, 7.0, z=z), boar(s, q * 6.4, -17.4, z, 5.0, 20 * q) if s.detail < 2 else None
        with s.at(q * 8.8, -16.6, 0, z, 1.3): t.brazier(s, tint=(.40, .38, .36))
        carnyx(s, q * 2.4, -19.2, z, 14 * q, 5.4)
    for i in range(11):
        a = math.radians(-90 + 40 + 280 * i / 10)
        menhir(s, math.cos(a) * 26.4, math.sin(a) * 26.4, 3.6 + (i % 3) * .7, 1.5, math.degrees(a) - 90, sign=0 if i % 3 == 0 else None, z=.5)
    for a in (35, 80, 145):
        for q in (-1, 1):
            b = math.radians(a)
            oak_tree(s, q * math.sin(b) * 19.8, -math.cos(b) * 19.8, 7.0, 2.3, z - .1) if a != 35 else birch(s, q * math.sin(b) * 20.0, -math.cos(b) * 20.0, 6.4, z - .1)
    colours(s, st, -11.8, -14.2, z, 12.6, (4.2, 2.5), garrison=(11.8, -14.2, z, 12.6))


def sun(s, r=1.2, tint=GOLD):
    """The wheel of the sun, of bronze."""
    n = s.segments(16, 10, 7)
    s.use("fixed", tint)
    ring = [vec(math.cos(2 * math.pi * i / n) * r, 0, math.sin(2 * math.pi * i / n) * r) for i in range(n)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        s.bar(a, b, .18, .16, "bronze", up=a + b)
    for i in range(4 if s.detail < 2 else 2):
        a = math.pi * i / (4 if s.detail < 2 else 2)
        d = vec(math.cos(a), 0, math.sin(a)) * r
        s.bar(-d, d, .12, .12, "bronze", up=Y)
    s.pole(vec(0, -.16, 0), vec(0, .16, 0), .28, .28, "bronze", 8)


# Walls ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def rampart(s, st, long, walk=9.3, deep=2.8, gaul=False, flags=1, x=0.0, ends=True, breast=True):
    """Stone with timber, planks on top, a breastwork of wicker (Britons) or trunks (Gauls)."""
    with s.here(x):
        a, b = -long / 2, long / 2
        s.use("fixed", st.fort_tint)
        s.wall((a, -deep), (b, -deep), -3.0, walk - .2, st.fort, batter=.35, step=3.4), s.wall((b, deep), (a, deep), -3.0, walk - .2, st.fort, batter=.35, step=3.4)
        if ends:
            for px, k in ((a, -1), (b, 1)):
                d = deep - .35
                e = [vec(px, deep, -3), vec(px, -deep, -3), vec(px, -d, walk - .2), vec(px, d, walk - .2)]
                s.poly(e if k < 0 else [e[1], e[0], e[3], e[2]], st.fort)
        d = deep - .3
        s.use("fixed", PALE), s.block(a, b, -d - .1, d + .1, walk - .22, walk, "planks", "TBNESW", split=max(1, round(long / 6)))
        if s.detail < 2:
            if gaul:                                 # heads of the beams that lie through the wall
                for row, v in enumerate((1.6, 3.6, 5.6, 7.6)):
                    m = round(long / 2.1)
                    for i in range(m):
                        px = a + long * (i + (.25 if row % 2 else .75)) / m
                        y = deep - .35 * (v + 3) / (walk + 2.8)
                        s.use("fixed", shade_of((.56, .42, .28), s.chance(.8, 1.15))), s.block(px - .24, px + .24, -y - .24, -y + .1, v - .24, v + .24, "wood", "TBSEW"), s.block(px - .24, px + .24, y - .1, y + .24, v - .24, v + .24, "wood", "TBNEW") if s.detail == 0 else None
            else:
                m = max(1, round(long / 3.1))
                for i in range(m + 1):
                    px = min(max(a + long * i / m, a + .26), b - .26)
                    for k in (-1, 1):
                        s.use("fixed", shade_of(OAK, s.chance(.85, 1.15))), s.pole(vec(px, k * (deep + .14), -1.5), vec(px, k * (deep - .22), walk + .1), .27, .22, "bark", s.segments(7, 5, 4))
                for v in (3.0, 6.2):
                    y = deep - .35 * (v + 3) / (walk + 2.8) + .08
                    s.use("fixed", OAK), s.bar(vec(a, -y, v), vec(b, -y, v), .26, .22, "wood", up=Z), s.bar(vec(a, y, v), vec(b, y, v), .26, .22, "wood", up=Z)
        if breast:
            if gaul:
                t.palisade(s, (a, -d), (b, -d), 1.95, .19, (.54, .40, .27), z=walk - .1, rails=False, wild=.22)
                s.use("fixed", OAK), s.bar(vec(a, -d + .24, walk + .9), vec(b, -d + .24, walk + .9), .16, .16, "wood", up=Z)
            else:
                m = max(1, round(long / 2.6))
                with s.here(0, 0, walk):
                    t.fence(s, vec(a, -d, 0), vec(b, -d, 0), 1.35, (.60, .46, .32), wicker=True, step=1.4)
                    for i in range(m):
                        if i % 2 == 0:
                            px = a + long * (i + .5) / m
                            s.use("fixed", (.62, .47, .32)), s.block(px - .62, px + .62, -d - .1, -d + .06, 1.2, 2.15, "wicker", "TBNESW")
            s.use("fixed", OAK)
            m = max(1, round(long / 4))
            for i in range(m + 1):
                px = min(max(a + long * i / m, a + .15), b - .15)
                s.pole(vec(px, d, walk - .1), vec(px, d, walk + 1.0), .11, .10, "bark", 5)
            s.bar(vec(a, d, walk + .95), vec(b, d, walk + .95), .14, .14, "wood", up=Z)
        for i in range(flags):
            px = a + long * (i + .5) / flags
            drape(s, px, -deep + .1, walk - .5, w=1.7, h=3.8, emblem=st.emblem)
            if s.detail < 2:
                shields_on(s, st, [(px - 2.6, -deep + .02, walk - 1.6, 0), (px + 2.6, -deep + .02, walk - 1.6, 0)], .85)
        if s.detail < 2 and ends:
            for i in range(max(1, round(long / 9))):
                greenery(s, s.chance(a + 1, b - 1), -deep - .6, s.chance(.7, 1.2), 22, .15, greens=GREENS)
                s.use("fixed", STONE), s.ball(vec(s.chance(a + 1, b - 1), -deep - .5, .1), s.chance(.3, .6), "rock", .25, 7)


def wall_tower(s, st, gaul=False, w=3.9):
    """A square foot of stone, a fighting room of timber above it."""
    walk, high = 9.3, 11.2
    slit = lambda c, z: dict(c=c, z=z, w=.5, h=1.3, look=("windows", 12), frame="none", deep=.6, sill=False)
    mass(s, st, -w, w, -w, w, high, roof=None, wall=st.fort, tint=st.fort_tint, base=False, batter=.35, S=[slit(0, 5.4)], N=[door(st, 0, 1.7, 3.0)])
    if s.detail < 2:
        for x in (-1, 1):
            for y in (-1, 1):
                s.use("fixed", OAK), s.pole(vec(x * (w + .1), y * (w + .1), -1.5), vec(x * (w - .26), y * (w - .26), high + .2), .32, .27, "bark", 8)
        for v in (2.6, 5.2, 7.8):
            q = w - .35 * v / high + .04
            for a, b in g.rim(-q, q, -q, q).values():
                s.use("fixed", OAK), s.bar(vec(*a, v), vec(*b, v), .26, .24, "wood", up=Z)
    a = w + .35
    s.use("fixed", PALE), s.block(-a, a, -a, a, high - .05, high + .2, "planks", "TBNESW")
    if s.detail < 2:
        s.use("fixed", OAK)
        for x in (-2.6, 0, 2.6):
            for k in (-1, 1):
                s.bar(vec(x, k * (w - .3), high - 1.4), vec(x, k * a, high - .1), .2, .2), s.bar(vec(k * (w - .3), x, high - 1.4), vec(k * a, x, high - .1), .2, .2)
    style = st.but(wall="planks", wall_tint=(.64, .48, .32)) if gaul else st.but(wall="wicker", wall_tint=(.66, .51, .34))
    top = house(s, style, -a + .3, a - .3, -a + .3, a - .3, 3.4, 4.2 if not gaul else 3.6, "x", high + .2, roof="hip", S=panes(st, 3, 4.8, 1.3, .9, 1.0), E=panes(st, 2, 3, 1.3, .9, 1.0), N=panes(st, 3, 4.8, 1.3, .9, 1.0), W=panes(st, 2, 3, 1.3, .9, 1.0), base=False, kind="shingles" if gaul else "thatch", tint=SHINGLE if gaul else None, rails=(.32,), over=.9)
    drape(s, 0, -w + .04, high - .5, w=1.8, h=4.0, emblem=st.emblem)
    if s.detail < 2:
        shields_on(s, st, [(-2.4, -w + .02, high - 2.2, 0), (2.4, -w + .02, high - 2.2, 0)], .95)
        greenery(s, 3.2, -w - .7, 1.0, 24, .2, greens=GREENS), greenery(s, -w - .6, -w, .9, 24, .2, greens=GREENS)
    colours(s, st, 0, 0, top, 5.2, (3.0, 1.8))


def wall_gate(s, st, gaul=False, walk=11.4):
    """The gate between two towers of trunks; the guards stand above it."""
    long, half = 37.0, 9.0
    for k in (-1, 1):
        rampart(s, st, long / 2 - half, 9.3, 2.8, gaul, 0, k * (long / 2 + half) / 2)
    for k in (-1, 1):
        a, b = sorted((k * half, k * 3.4))
        with s.here((a + b) / 2): rampart(s, st, b - a, walk, 3.5, gaul, 1)
        for y in (-3.9, 3.9):
            s.use("fixed", OAK), s.pole(vec(k * 3.6, y, -1.5), vec(k * 3.6, y, walk + 4.4), .44, .36, "bark", s.segments(9, 6, 4)), s.pole(vec(k * 8.8, y * .92, -1.5), vec(k * 8.8, y * .92, walk + 4.4), .38, .32, "bark", s.segments(9, 6, 4))
    d = 3.2
    s.use("fixed", PALE), s.block(-3.5, 3.5, -d - .3, d + .3, walk - .5, walk, "planks", "TBNESW", split=2)
    s.use("fixed", OAK)
    for y in (-3.6, 0, 3.6):
        s.pole(vec(-4.4, y, walk - .8), vec(4.4, y, walk - .8), .38, .38, "bark", 8)
    if s.detail < 2:
        for y in (-3.7, 3.7):
            for k in (-1, 1):
                s.bar(vec(k * 3.4, y, walk - 3.6), vec(k * 1.3, y, walk - 1.1), .3, .3)
    if gaul:
        t.palisade(s, (-3.4, -d), (3.4, -d), 1.95, .19, (.54, .40, .27), z=walk - .1, rails=False, wild=.22)
    else:
        with s.here(0, 0, walk): t.fence(s, vec(-3.4, -d, 0), vec(3.4, -d, 0), 1.4, (.60, .46, .32), wicker=True, step=1.4)
    s.use("fixed", OAK)
    for y in (-3.8, 3.6):
        s.bar(vec(-9.2, y * .96, walk + 4.4), vec(9.2, y * .96, walk + 4.4), .36, .36, "wood", up=Z)
    s.use("fixed", SHINGLE if gaul else st.roof_tint), s.gable_roof(-8.9, 8.9, -3.7, 3.5, walk + 4.6, 3.6, "x", "shingles" if gaul else "thatch", 1.0, .8, "planks" if gaul else "wicker", PALE, OAK)
    for x, turn in ((9.7, 90), (-9.7, -90)):
        horns(s, (x, -.1, walk + 8.8), turn, 1.3)
    g.leaves_of_gate(s, -3.2, 3.2, -1.2, .1, walk - 1.3, "planks", (.52, .37, .24))
    for k in (-1, 1):
        totem(s, k * 5.6, -5.4, 6.0), greenery(s, k * 12, -3.6, 1.1, 26, .2, greens=GREENS)
    shields_on(s, st, [(x, -d - .55, walk - .3, 0) for x in (-2.2, 0, 2.2)], 1.0)
    colours(s, st, -8.6, 0, walk + 7.6, 6.0, (3.2, 1.9), garrison=(8.6, 0, walk + 7.6, 6.0))


# Houses of the Gauls -----------------------------------------------------------------------------------------------------------------------------------------------------------------------

def gaul_house(s, st, variant=0):
    floor(s, -6.4, 6.4, -6.4, 6.4, "earth", (.68, .56, .40))
    m = -1 if variant in (1, 3) else 1
    if variant in (0, 1):                            # long house with a lower wing
        house(s, st, -5.4, 5.4, .2, 5.4, 3.4, 3.3, "x", S=[door(st, -1.4 * m, 1.8, 2.8), pane(st, 1.4 * m), pane(st, 3.8 * m), pane(st, -4.0 * m)], N=panes(st, 3, 7), E=[pane(st, 0)], W=[pane(st, 0)])
        x0, x1 = sorted((m * 1.8, m * 5.4))
        house(s, st, x0, x1, -4.8, .1, 2.6, 2.0, "y", S=[pane(st, 0, 1.2)], **{"W" if m > 0 else "E": [door(st, 0, 1.6, 2.3)], "E" if m > 0 else "W": [pane(st, 0, 1.2)]}, skip="N", tint=shade_of(st.roof_tint, .9))
        with s.at(-4.6 * m, -3.0, 0, .1): t.firewood(s, 1.6, 5)
        if s.detail < 2:
            with s.at(-1.0 * m, -3.6, 0, .1): t.garden(s, 1.9, 1.3, 4)
            with s.at(-5.4 * m, -.8, 0, .1): t.barrel(s, open_="water")
            with s.at(.6 * m, -.6, 0, .1): t.basket(s, content="apples")
    elif variant == 2:                               # high house with a room under the roof and a porch
        house(s, st, -4.0, 4.0, -1.4, 5.4, 3.6, None, "y", S=[door(st, 0, 1.8, 2.9), pane(st, -2.6), pane(st, 2.6)], E=panes(st, 2, 3.6), W=panes(st, 2, 3.6), N=panes(st, 2, 3), holes=(None, None))
        if s.detail < 2:
            s.picture(vec(-.5, -1.52, 4.3), vec(.5, -1.52, 4.3), vec(.5, -1.52, 5.5), vec(-.5, -1.52, 5.5), "windows", 0)
        for x in (-3.6, -1.3, 1.3, 3.6):
            s.use("fixed", OAK), s.pole(vec(x, -3.6, -.3), vec(x, -3.6, 2.7), .18, .15, "bark", 6)
        s.bar(vec(-4.0, -3.6, 2.7), vec(4.0, -3.6, 2.7), .22, .22)
        s.use("fixed", SHINGLE), s.shed_roof(-4.0, 4.0, -3.7, -1.4, 2.8, 3.6, "S", "shingles", .4, OAK)
        with s.at(-5.2, -4.2, 0, .1): t.campfire(s, .6, True, True)
        if s.detail < 2:
            with s.at(2.6, -2.6, 0, .1): t.barrel(s)
            with s.at(-2.6, -2.8, 0, .1): t.bench(s, 1.3, OAK)
            with s.at(5.2, .6, 90, .1): t.firewood(s, 1.6, 5)
            with s.at(4.6, -4.6, 0, .1): t.garden(s, 1.4, 1.3, 4)
    else:                                            # rounded ends, house and store
        house(s, st, -5.6, 2.2, -.4, 4.8, 3.2, 3.6, "x", roof="hip", short=1.9, S=[door(st, .8, 1.8, 2.7), pane(st, -2.4)], N=panes(st, 2, 4), E=[pane(st, 0)], W=[pane(st, 0)], horns_=False)
        granary(s, st, 4.6, 2.2, 2.6, 2.6, 6), t.fence(s, vec(-6.0, -5.6, 0), vec(.4, -5.6, 0), 1.2, (.56, .43, .30), wicker=True), t.fence(s, vec(-6.0, -1.0, 0), vec(-6.0, -5.6, 0), 1.2, (.56, .43, .30), wicker=True)
        with s.at(-3.8, -3.4, 0, .1): t.garden(s, 1.9, 1.4, 4)
        if s.detail < 2:
            with s.at(2.2, -3.4, 20, .1): t.millstone(s)
            with s.at(4.6, -3.0, 0, .1): t.beehive(s)
            with s.at(5.4, -4.4, 0, .1): t.beehive(s)
            greenery(s, 1.4, -5.6, 1.0, 22, .4, greens=GREENS)
    greenery(s, 5.8 * m, 5.8 if variant == 2 else -5.8, 1.0, 24, .3, greens=GREENS)
    colours(s, st, -5.8 * m, 5.6, 0, 9.6, (2.4, 1.5), garrison=(5.9 * m, 5.8, 0, 9.0))


def gaul_storehouse(s, st):
    floor(s, -7.2, 7.2, -8.2, 8.2, "earth", (.66, .54, .39))
    with s.here(0, 3.2):                             # the store stands on nine posts
        s.use("fixed", OAK)
        for x in (-4.6, 0, 4.6):
            for y in (-3.4, 0, 3.4):
                s.pole(vec(x, y, -.5), vec(x, y, 1.6), .34, .30, "bark", s.segments(8, 6, 4))
                if s.detail == 0:
                    s.use("fixed", STONE), s.lathe(vec(x, y, 1.35), [(.6, 0), (.55, .16), (.2, .18)], "stone", 9), s.use("fixed", OAK)
        s.use("fixed", PALE), s.block(-5.2, 5.2, -5.0, 4.0, 1.55, 1.85, "planks", "TBNESW")
        plank = st.but(wall="planks", wall_tint=(.64, .47, .31))
        house(s, plank, -4.8, 4.8, -3.6, 3.7, 3.4, 4.2, "x", 1.85, S=[gate(st, 0, 2.6, 2.8, .02, frame="wood", wood=OAK), pane(st, -3.2, 1.5), pane(st, 3.2, 1.5)], N=panes(st, 3, 6, 1.5), E=[pane(st, 0, 1.5)], W=[pane(st, 0, 1.5)], base=False, kind="shingles", tint=SHINGLE)
        s.use("fixed", PALE), s.poly([vec(-1.4, -8.4, .1), vec(1.4, -8.4, .1), vec(1.4, -4.9, 1.8), vec(-1.4, -4.9, 1.8)], "planks"), s.poly([vec(1.4, -8.4, .1), vec(1.4, -4.9, 0), vec(1.4, -4.9, 1.8)], "planks"), s.poly([vec(-1.4, -4.9, 1.8), vec(-1.4, -4.9, 0), vec(-1.4, -8.4, .1)], "planks")
    with s.at(-5.0, -4.6, 90, .1): t.logs(s, 9, 3.0, .30)
    with s.at(4.6, -3.4, 0, .1): t.barrel(s), 
    if s.detail < 2:
        for x, y, lying in ((5.8, -3.6, False), (5.2, -2.2, False), (4.2, -5.0, True), (5.6, -5.4, True)):
            with s.at(x, y, 0, .1): t.barrel(s, lying=lying)
        with s.at(3.4, -7.2, 0, .1): t.boulders(s, 6, .38, .9, STONE)
        with s.at(-1.0, -7.2, 0, .1): t.ingots(s, 7, (.50, .50, .52))
        with s.at(6.0, -7.4, 0, .1): t.basket(s, content="grain")
        greenery(s, -6.8, 7.4, 1.0, 24, .2, greens=GREENS), greenery(s, 6.9, .4, 1.0, 24, .2, greens=GREENS)
    drape(s, -2.3, -.5, 4.6, w=1.1, h=1.9, emblem=st.emblem), drape(s, 2.3, -.5, 4.6, w=1.1, h=1.9, emblem=st.emblem)
    colours(s, st, -5.8, 6.8, 0, 11.0, (2.8, 1.7), garrison=(5.8, 6.8, 0, 10.6))


def gaul_farmstead(s, st):
    floor(s, -9.2, 9.2, -8.6, 8.6, "earth", (.68, .56, .40))
    house(s, st, -8.4, 3.0, 1.8, 7.6, 3.6, 3.9, "x", roof="hip", short=2.0, S=[gate(st, -2.4, 3.2, 3.2, frame="wood", wood=OAK), door(st, 2.2, 1.7, 2.7), pane(st, -6.0), pane(st, 4.4)], N=panes(st, 4, 8), E=[pane(st, 0)], W=[pane(st, 0)], horns_=False)
    granary(s, st, 6.2, 5.4, 3.2, 3.2, -4), granary(s, st, 6.6, .6, 2.6, 2.6, 8)
    with s.here(-5.6, -4.8, .1, 70): wagon(s)
    with s.at(-1.0, -5.6, 0, .1): t.haystack(s, 1.2, 2.4)
    for a, b in (((2.2, -8.2), (8.8, -8.2)), ((8.8, -8.2), (8.8, -2.6)), ((2.2, -8.2), (2.2, -4.4))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.3, (.56, .43, .30), wicker=True)
    with s.at(6.8, -5.4, 90, .1): t.trough(s, 1.6, .55, .45, OAK, "grain", "wood")
    if s.detail < 2:
        with s.at(3.2, -1.6, 0, .1): t.basket(s, content="grain")
        with s.at(1.6, -1.2, 0, .1): t.basket(s, content="apples")
        with s.at(-8.0, .2, 0, .1): t.barrel(s, open_="water")
        with s.at(-2.4, -1.0, 0, .1): t.straw_bundles(s, 4)
        with s.at(-8.0, -8.0, 0, .1): t.beehive(s)
        with s.at(-6.8, -8.0, 0, .1): t.beehive(s)
        greenery(s, 8.6, 8.0, 1.0, 24, .3, greens=GREENS), greenery(s, -8.8, 8.0, 1.0, 24, .3, greens=GREENS)
    drape(s, -5.0, 1.6, 3.2, w=1.1, h=1.8, emblem=st.emblem)
    colours(s, st, -8.6, 7.8, 0, 10.0, (2.6, 1.6), garrison=(3.6, 8.0, 0, 9.4))


def gaul_forge(s, st):
    floor(s, -10.6, 10.6, -10.6, 10.6, "earth", (.54, .45, .36))
    house(s, st, -9.6, 1.6, 2.2, 9.6, 3.6, None, "x", S=(), skip="S", N=panes(st, 3, 7), E=[door(st, 0, 1.8, 2.8)], W=[pane(st, 0)], kind="shingles", tint=SHINGLE)
    for x in (-9.5, -5.8, -2.1, 1.5):
        s.use("fixed", OAK), s.pole(vec(x, 2.3, -.4), vec(x, 2.3, 3.6), .26, .22, "bark", 7)
    s.use("fixed", OAK), s.bar(vec(-9.9, 2.3, 3.4), vec(1.9, 2.3, 3.4), .30, .34)
    s.use("fixed", (.62, .58, .54)), s.block(-6.8, -4.8, 6.8, 8.8, 0, 11.0, "rubble", taper=.12)
    with s.at(-5.8, 5.8, 0, .1): t.hearth(s, chimney=0)
    with s.at(-3.0, 4.2, 20, .1): t.anvil(s)
    with s.at(-7.8, 3.8, -20, .1): t.anvil(s)
    house(s, st, 4.4, 9.8, .6, 9.4, 3.2, 3.1, "y", S=[door(st, 0, 1.7, 2.6), pane(st, -1.8), pane(st, 1.8)], E=panes(st, 3, 6), W=panes(st, 2, 4), N=[pane(st, 0)])
    furnace(s, 4.8, -4.4, 3.0, 1.1), furnace(s, 7.6, -3.6, 3.0, 1.1), furnace(s, 7.0, -7.0, 2.6, .9)
    with s.at(-7.2, -3.6, 0, .1): t.spear_rack(s, 2.6, 8, 3, (15, 13, 18), OAK, True)
    if s.detail < 2:
        with s.at(-2.6, -4.6, 0, .1): t.armour_stand(s, (.50, .50, .53))
        with s.at(-.8, -4.6, 0, .1): t.armour_stand(s, (.74, .56, .30))
        with s.at(-8.0, -7.8, 0, .1): t.firewood(s, 2.4, 5)
        with s.at(-3.6, -8.0, 0, .1): t.ingots(s, 9, (.46, .46, .48))
        with s.at(1.4, -8.2, 10, .1): t.cart(s, OAK, w=1.4, length=2.2, r=.75)
        with s.at(1.6, -.6, 0, .1): t.grindstone(s)
        with s.at(9.4, -9.2, 0, .1): t.boulders(s, 6, .36, .8, (.52, .36, .28))
        with s.at(-9.4, .2, 0, .1): t.barrel(s, open_="water")
        greenery(s, 10.0, -.8, 1.0, 24, .2, greens=GREENS)
    shields_on(s, st, [(-7.6, 2.0, 3.4, 0), (-3.9, 2.0, 3.4, 0), (-.3, 2.0, 3.4, 0)], .8)
    colours(s, st, 9.8, 10.2, 0, 10.6, (2.8, 1.7), garrison=(-9.8, 10.2, 0, 10.0))


def gaul_market(s, st):
    floor(s, -12.6, 12.6, -11.6, 11.6, "cobble", (.72, .68, .60))
    with s.here(0, 4.6):                             # an open hall with two roofs
        a, b = 8.0, 5.0
        for x in (-a, -a / 2, 0, a / 2, a):
            for y in (-b, b):
                s.use("fixed", OAK), s.pole(vec(x, y, -.4), vec(x, y, 3.6), .28, .24, "bark", s.segments(8, 6, 4))
                if s.detail < 2 and y < 0:
                    s.use("fixed", MADDER), s.lathe(vec(x, y, 1.9), [(.28, 0), (.32, .05), (.32, .4), (.28, .45)], "wood", 8), s.use("fixed", OAK)
                    for k in (-1, 1):
                        if abs(x + k) <= a:
                            s.bar(vec(x, y, 2.6), vec(x + k * 1.0, y, 3.5), .14, .14)
        s.use("fixed", OAK), s.bar(vec(-a - .3, -b, 3.7), vec(a + .3, -b, 3.7), .32, .34), s.bar(vec(-a - .3, b, 3.7), vec(a + .3, b, 3.7), .32, .34), s.bar(vec(-a, -b, 3.7), vec(-a, b, 3.7), .3, .3), s.bar(vec(a, -b, 3.7), vec(a, b, 3.7), .3, .3)
        s.use("fixed", SHINGLE), s.hip_roof(-a, a, -b, b, 3.9, 4.2, "shingles", 1.1, wood=OAK, crown=.52)
        zz = 3.9 + 4.2 * .52 - 1.1 * .84 * .48 + .3
        house(s, st, -5.4, 5.4, -2.5, 2.5, 1.7, 2.6, "x", 5.4, S=panes(st, 4, 8, .5, 1.0, .9), N=panes(st, 4, 8, .5, 1.0, .9), E=[pane(st, 0, .5)], W=[pane(st, 0, .5)], base=False, kind="shingles", tint=SHINGLE, rails=())
        for i, goods in enumerate((("grain", "apples"), ("fish", "olives"), ("figs", "fruit"), ("apples", "grain"))):
            x = -6.0 + 4.0 * i
            s.use("fixed", PALE), s.block(x - 1.3, x + 1.3, -4.6, -3.6, .1, 1.25, "planks", "TSENW")
            if s.detail < 2:
                for k in range(3):
                    with s.at(x - .85 + k * .85, -4.1, 0, 1.25, .62): t.basket(s, content=goods[k % 2])
    for x, c, turn, goods in ((-8.6, "player", 14, ("fruit", "apples", "grain", "olives")), (8.4, (.86, .72, .46), -12, ("fish", "fish", "figs", "apples"))):
        with s.at(x, -5.2, turn, .1, .92): t.stall(s, cloth=c, stripes=(.90, .84, .68), goods=goods, wood=OAK)
    totem(s, 0, -5.6, 6.0)
    for i in range(7 if s.detail < 2 else 3):         # barrels: a Gallic invention
        with s.at(9.8 + (i % 2) * 1.3, 1.0 + (i // 2) * 1.5, 0, .1, 1.15): t.barrel(s, lying=i in (2, 5))
    if s.detail < 2:
        with s.here(-2.6, -8.6, .1, 80): wagon(s)
        with s.at(4.0, -9.2, 0, .1): t.vases(s, 6, 1.8, .7, forms=("amphora", "amphora", "jar"), painted=0)
        with s.at(-10.6, 1.0, 0, .1): t.sacks(s, 5)
        with s.at(-10.8, 4.4, 90, .1): t.bale(s, tint=(.52, .60, .66))
        with s.at(-10.6, 6.6, 90, .1): t.bale(s, tint="player")
        with s.at(10.8, -10.0, 0, .1): t.ingots(s, 7, (.80, .80, .78))
        greenery(s, -12.0, 10.6, 1.1, 26, .3, greens=GREENS), greenery(s, 12.0, 10.6, 1.1, 26, .3, greens=GREENS)
    for x in (-4.0, 4.0):
        drape(s, x, -.7, 3.5, w=1.2, h=1.9, emblem=st.emblem)
    colours(s, st, -9.6, 10.6, 0, 11.6, (3.0, 1.8), garrison=(9.6, 10.6, 0, 11.0))


def gaul_barracks(s, st):
    floor(s, -10.8, 10.8, -10.8, 10.8, "earth", (.66, .54, .39))
    house(s, st, -10.0, 10.0, 3.2, 9.8, 4.0, 4.2, "x", S=[door(st, 0, 2.4, 3.2)] + [pane(st, x) for x in (-8.0, -5.4, -2.9, 2.9, 5.4, 8.0)], N=panes(st, 6, 16), E=panes(st, 2, 2.6), W=panes(st, 2, 2.6))
    for q in (-1, 1):
        for x in (q * 2.2,):
            s.use("fixed", OAK), s.pole(vec(x, 1.0, -.4), vec(x, 1.0, 4.0), .28, .24, "bark", 7), shields_on(s, st, [(x, .72, 2.4, 0)], .8)
    s.use("fixed", st.roof_tint), s.gable_roof(-2.3, 2.3, .9, 4.4, 4.0, 2.4, "y", "thatch", .7, .6, "daub", st.wall_tint, OAK, gables=(True, False)), gable_beams(s, st, 0, .9, 4.0, 0, 4.6, 2.4), horns(s, (0, .3, 7.0), 0, 1.0)
    for a, b in (((-10.4, 3.0), (-10.4, -10.2)), ((-10.4, -10.2), (-2.8, -10.2)), ((2.8, -10.2), (10.4, -10.2)), ((10.4, -10.2), (10.4, 3.0))):
        t.palisade(s, a, b, 3.2, .22, (.52, .39, .27))
    for q in (-1, 1):
        s.use("fixed", OAK), s.pole(vec(q * 2.6, -10.2, -.6), vec(q * 2.6, -10.2, 5.6), .34, .30, "bark", 8), drape(s, q * 6.4, -10.5, 3.1, w=1.3, h=2.3, emblem=st.emblem)
        boar(s, q * 4.2, -8.8, .1, 4.0, 20 * q)
    s.use("fixed", OAK), s.pole(vec(-3.3, -10.2, 5.2), vec(3.3, -10.2, 5.2), .26, .26, "bark", 7), shields_on(s, st, [(-1.2, -10.5, 5.2, 0), (1.2, -10.5, 5.2, 0)], .78)
    with s.at(-8.8, -2.0, 90, .1): t.spear_rack(s, 2.6, 8, 3, (15, 13, 18), OAK, True)
    with s.at(8.8, -2.0, -90, .1): t.spear_rack(s, 2.6, 8, 3, (13, 15, 18), OAK, True)
    if s.detail < 2:
        for x, y, turn in ((-4.0, -4.6, 10), (0, -4.0, -6), (4.0, -4.8, 4)):
            with s.at(x, y, turn, .1): t.dummy(s)
        with s.at(-8.4, 1.4, 0, .1): t.barrel(s, open_="water")
        with s.at(8.0, 1.6, 0, .1): t.armour_stand(s, (.50, .50, .53))
        with s.at(6.2, 1.6, 0, .1): t.armour_stand(s, (.74, .56, .30))
        greenery(s, -9.6, -9.2, 1.0, 24, .2, greens=GREENS)
    carnyx(s, 5.8, -6.6, .1, 30)
    colours(s, st, 9.8, 10.2, 0, 11.4, (3.0, 1.8), garrison=(-9.8, 10.2, 0, 11.0))


def gaul_range(s, st):
    floor(s, -13.2, 13.2, -12.2, 12.2, "turf", (.50, .58, .32))
    house(s, st, -12.4, -4.6, 4.6, 11.0, 3.6, 3.6, "x", S=[door(st, 0, 1.9, 2.8), pane(st, -2.4), pane(st, 2.4)], N=panes(st, 3, 5), E=[pane(st, 0)], W=[pane(st, 0)])
    with s.here(4.2, 8.6):
        for x in (-7.8, -3.9, 0, 3.9, 7.8):
            for y in (-2.0, 2.0):
                s.use("fixed", OAK), s.pole(vec(x, y, -.4), vec(x, y, 3.1), .2, .17, "bark", 6)
        s.use("fixed", OAK), s.bar(vec(-8.2, -2.0, 3.1), vec(8.2, -2.0, 3.1), .24, .24), s.bar(vec(-8.2, 2.0, 3.1), vec(8.2, 2.0, 3.1), .24, .24)
        s.use("fixed", SHINGLE), s.gable_roof(-7.8, 7.8, -2.0, 2.0, 3.2, 2.2, "x", "shingles", .8, .6, "planks", PALE, OAK)
        t.fence(s, vec(-7.8, 2.0, 0), vec(7.8, 2.0, 0), 2.8, (.60, .46, .32), wicker=True)
        for x in (-5.8, 0, 5.8):
            with s.at(x, .9, 0, .1): t.spear_rack(s, 2.2, 7, 2 if x else 0, (15, 13, 18), OAK, True)
    for i, x in enumerate((-8.4, -2.8, 2.8, 8.4)):
        with s.at(x, -9.2 + (i % 2) * .8, 180, .1): t.butt(s, .8)
    for i in range(7 if s.detail < 2 else 3):
        x = -11.0 + 22 * i / (6 if s.detail < 2 else 2)
        s.use("fixed", (.46, .56, .30)), s.ball(vec(x, -11.7, -.4), 2.0 if s.detail < 2 else 4.0, "turf", .12, s.segments(10, 7, 5), .8 if s.detail < 2 else .5)
    for a, b in (((-12.8, 4.0), (-12.8, -9.4)), ((12.8, -9.4), (12.8, 11.0))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.6, OAK, 3, 2.2, "bark")
    if s.detail < 2:
        with s.at(10.4, 1.6, 0, .1): t.dummy(s)
        with s.at(-3.0, 3.0, 0, .1): t.crate(s)
        with s.at(-11.4, 2.8, 0, .1): t.firewood(s, 1.6, 4)
    oak_tree(s, -11.0, -4.8, 8.0, 3.0), birch(s, 11.4, -5.6, 6.2)
    colours(s, st, -12.6, 11.4, 0, 10.8, (2.8, 1.7), garrison=(-3.6, 11.4, 0, 10.4))


def gaul_stable(s, st):
    floor(s, -12.2, 12.2, -12.2, 12.2, "earth", (.68, .55, .38))
    house(s, st, -11.4, 11.4, 4.2, 11.6, 4.0, 4.5, "x", S=[gate(st, 0, 3.6, 3.6, frame="wood", wood=OAK), gate(st, -7.0, 2.6, 3.0, frame="wood", wood=OAK), gate(st, 7.0, 2.6, 3.0, frame="wood", wood=OAK), pane(st, -3.8), pane(st, 3.8), pane(st, -10.0), pane(st, 10.0)], N=panes(st, 7, 19), E=panes(st, 2, 3), W=panes(st, 2, 3))
    for q in (-1, 1):                                # shelters at the sides
        x0, x1 = sorted((q * 11.6, q * 7.6))
        for y in (-7.4, -3.6, .2, 4.0):
            for x in (x0, x1):
                s.use("fixed", OAK), s.pole(vec(x, y, -.4), vec(x, y, 3.0), .2, .17, "bark", 6)
        for x in (x0, x1):
            s.bar(vec(x, -7.8, 3.0), vec(x, 4.0, 3.0), .24, .24)
        s.use("fixed", st.roof_tint), s.gable_roof(x0, x1, -7.4, 4.0, 3.1, 2.3, "y", "thatch", .8, .7, "wicker", (.72, .56, .36), OAK, thick=.5)
        t.fence(s, vec(q * 11.6, -7.4, 0), vec(q * 11.6, 4.0, 0), 2.6, (.60, .46, .32), wicker=True)
        for y in (-5.4, -1.6, 2.2):
            with s.at(q * 10.6, y, 90, .1): t.trough(s, 1.6, .55, .5, OAK, "grain", "wood")
    for a, b in (((-11.8, -8.0), (-11.8, -11.8)), ((-11.8, -11.8), (-2.4, -11.8)), ((2.4, -11.8), (11.8, -11.8)), ((11.8, -11.8), (11.8, -8.0))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.8, OAK, 3, 2.2, "bark")
    for q in (-2.4, 2.4):
        s.use("fixed", OAK), s.pole(vec(q, -11.8, -.4), vec(q, -11.8, 4.2), .26, .22, "bark", 7)
    s.pole(vec(-3.0, -11.8, 4.0), vec(3.0, -11.8, 4.0), .2, .2, "bark", 6), drape(s, 0, -11.96, 3.9, w=1.4, h=1.6, emblem=st.emblem)
    war_chariot(s, 2.8, -4.4, 26)
    with s.at(-3.2, -4.6, 90, .1): t.trough(s, 2.6, .8, .65, STONE)
    with s.at(-4.4, 1.4, 0, .1): t.haystack(s, 1.1, 2.1)
    if s.detail < 2:
        with s.at(4.4, 1.8, 0, .1): t.straw_bundles(s, 5)
        with s.at(6.0, -9.8, 0, .1): t.barrel(s, open_="water")
        with s.at(-6.6, -9.6, 0, .1): t.hay(s, 1.5, 1.0, .7)
    shields_on(s, st, [(-2.4, 4.0, 3.2, 0), (2.4, 4.0, 3.2, 0)], .85)
    colours(s, st, -11.6, 12.0, 0, 11.6, (3.0, 1.8), garrison=(11.6, 12.0, 0, 11.0))


def gaul_tower(s, st):
    """Stone with beams below, a fighting room of planks above."""
    floor(s, -4.9, 4.9, -4.9, 4.9, "earth", (.66, .54, .39))
    w, high = 3.6, 9.4
    slit = lambda c, z: dict(c=c, z=z, w=.5, h=1.4, look=("windows", 12), frame="none", deep=.6, sill=False)
    mass(s, st, -w, w, -w, w, high, roof=None, wall=st.fort, tint=st.fort_tint, base=False, batter=.4, S=[door(st, 0, 1.9, 3.1), slit(0, 5.8)], N=[slit(0, 5.0)], E=[slit(0, 5.4)], W=[slit(0, 5.4)])
    if s.detail < 2:
        for row, v in enumerate((2.0, 4.0, 6.0, 8.0)):
            q = w - .4 * v / high
            for i in range(4):
                c = -2.7 + 1.8 * i + (.45 if row % 2 else -.45) * .6
                for turn in (0, 90, 180, 270):
                    if turn == 0 and v < 4.5 and abs(c) < 1.5:
                        continue
                    with s.here(0, 0, 0, turn): s.use("fixed", shade_of((.56, .42, .28), s.chance(.8, 1.15))), s.block(c - .23, c + .23, -q - .22, -q + .1, v - .23, v + .23, "wood", "TBSEW")
    a = w + .7
    s.use("fixed", PALE), s.block(-a, a, -a, a, high - .1, high + .15, "planks", "TBNESW")
    s.use("fixed", OAK)
    if s.detail < 2:
        for x in (-2.8, 0, 2.8):
            for k in (-1, 1):
                s.bar(vec(x, k * (w - .4), high - 1.6), vec(x, k * a, high - .1), .22, .22), s.bar(vec(k * (w - .4), x, high - 1.6), vec(k * a, x, high - .1), .22, .22)
    plank = st.but(wall="planks", wall_tint=(.64, .47, .31))
    top = house(s, plank, -a + .15, a - .15, -a + .15, a - .15, 3.8, 4.4, "x", high + .15, S=panes(st, 3, 5.6, 1.5, .9, 1.0), N=panes(st, 3, 5.6, 1.5, .9, 1.0), E=panes(st, 3, 5.6, 1.5, .9, 1.0), W=panes(st, 3, 5.6, 1.5, .9, 1.0), base=False, kind="shingles", tint=SHINGLE, rails=(.36,), roof="gable")
    drape(s, -1.9, -w + .16, high - .8, w=1.3, h=3.2, emblem=st.emblem), drape(s, 1.9, -w + .16, high - .8, w=1.3, h=3.2, emblem=st.emblem)
    shields_on(s, st, [(-1.4, -a, high + .9, 0), (1.4, -a, high + .9, 0)], .8)
    if s.detail < 2:
        with s.at(-4.0, -3.8, 0, .1): t.firewood(s, 1.0, 4)
        with s.at(4.1, -3.4, 0, .1): t.barrel(s)
        greenery(s, 4.4, 2.0, 1.0, 24, .2, greens=GREENS)
    colours(s, st, 0, 0, top, 4.8, (3.0, 1.8), garrison=(a - .3, a - .3, high, 8.4))


def assembly(s, st):
    """The princes sit on benches of oak around the fire; standards of all tribes stand behind them."""
    yard(s, 14.8, (.60, .58, .38))
    n = s.segments(36, 22, 12)
    s.use("fixed", (.66, .54, .39)), s.lathe(vec(0, 0, 0), [(6.6, .11), (.02, .16)], "earth", n)
    for row in range(4):
        r, z = 7.0 + row * 1.7, .5 + row * .75
        m = 22 if s.detail == 0 else 14 if s.detail == 1 else 9
        for i in range(m):
            a0, a1 = math.radians(-90 + 24 + 312 * i / m), math.radians(-90 + 24 + 312 * (i + 1) / m)
            if s.detail < 2 and i in (m // 3, 2 * m // 3):   # stairs between the blocks
                continue
            p, q = vec(math.cos(a0) * r, math.sin(a0) * r, z), vec(math.cos(a1) * r, math.sin(a1) * r, z)
            s.use("fixed", shade_of((.60, .44, .29), s.chance(.85, 1.15))), s.bar(p, q, .8, .22, "planks", up=Z)
            if s.detail < 2:
                s.use("fixed", OAK), s.pole(p - Z * (z + .3), p, .16, .16, "bark", 5)
    for i in range(12):
        a = math.radians(-90 + 30 + 300 * i / 11)
        x, y = math.cos(a) * 13.6, math.sin(a) * 13.6
        if i % 3 == 0:
            totem(s, x, y, 6.2, math.degrees(a) - 90)
        elif i % 3 == 1:
            boar(s, x, y, 0, 5.2, math.degrees(a))
        else:
            s.flag(vec(x, y, 0), 8.0, (1.6, 3.2), math.degrees(a) - 90, hang=True, emblem=st.emblem if i % 2 else 13, r=.11)
    with s.here(0, 7.6, 0):                            # the seat of the first among them
        s.use("fixed", OAK), s.block(-2.2, 2.2, -1.0, 1.6, 0, 1.0, "planks"), s.block(-.9, .9, -.2, .9, 1.0, 1.7, "planks"), s.block(-.9, .9, .8, 1.0, 1.7, 4.2, "planks"), s.use("fixed", GOLD), s.bar(vec(-1.0, .9, 4.3), vec(1.0, .9, 4.3), .3, .2, "bronze")
        s.use("player"), s.cloth(vec(-.7, .74, 4.0), X, 1.4, 2.2, 4), shields_on(s, st, [(-1.6, -1.1, .55, 0), (1.6, -1.1, .55, 0)], .6)
        for q in (-1, 1):
            s.use("fixed", OAK), s.pole(vec(q * 2.4, 1.6, -.3), vec(q * 2.4, 1.6, 5.0), .22, .2, "bark", 7), s.pole(vec(q * 2.4, -1.2, -.3), vec(q * 2.4, -1.2, 4.4), .22, .2, "bark", 7)
        s.use("fixed", SHINGLE), s.shed_roof(-2.6, 2.6, -1.4, 1.8, 4.4, 5.4, "S", "shingles", .5, OAK)
    with s.at(0, 0, 0, .15, 1.6): t.campfire(s, .9, True, True)
    for q in (-1, 1):
        carnyx(s, q * 4.0, -5.4, .1, 160 * q)
    with s.here(0, -13.4):
        for q in (-1, 1):
            s.use("fixed", OAK), s.pole(vec(q * 3.0, 0, -.5), vec(q * 3.0, 0, 6.2), .36, .30, "bark", 8), shields_on(s, st, [(q * 3.0, -.36, 3.4, 0)], .9)
        s.pole(vec(-3.8, 0, 5.8), vec(3.8, 0, 5.8), .28, .28, "bark", 7), drape(s, 0, -.3, 5.6, w=1.8, h=1.8, emblem=st.emblem)
    if s.detail < 2:
        with s.at(2.6, 3.4, 0, .1): t.barrel(s)
        with s.at(-2.8, 3.6, 0, .1): t.vases(s, 3, 1.0, .4, forms=("amphora", "krater"), painted=0)
    oak_tree(s, -13.0, 7.6, 8.4, 2.8), oak_tree(s, 13.0, 7.6, 8.0, 2.8)
    colours(s, st, -4.4, 12.6, 0, 12.4, (3.4, 2.0), garrison=(4.4, 12.6, 0, 12.0))


def fanum(s, st):
    """A square cella with a gallery around it, as the Gauls built for their gods; holy oaks and a pit for gifts."""
    floor(s, -12.0, 12.0, -12.0, 12.0, "turf", (.48, .57, .31))
    s.use("fixed", (.74, .72, .66)), s.block(-7.4, 7.4, -4.0, 9.6, -.8, .9, "ashlar", cap_strip="paving", bevel=.06, split=3), s.steps(-2.4, 2.4, -5.6, -4.0, 0, .9, "S", "stone", cheeks=.4, n=3)
    with s.here(0, 2.8, .9):
        for i in range(6):
            q = -6.6 + 13.2 * i / 5
            for x, y in ((q, -6.2), (q, 6.2), (-6.6, q * .94), (6.6, q * .94)):
                s.use("fixed", OAK), s.pole(vec(x, y, 0), vec(x, y, 3.2), .26, .22, "wood", s.segments(8, 6, 4))
                if s.detail == 0:
                    s.use("fixed", (MADDER, OCHRE)[i % 2]), s.lathe(vec(x, y, .7), [(.26, 0), (.31, .05), (.31, .5), (.26, .55)], "wood", 8)
        s.use("fixed", OAK)
        for a, b in g.rim(-6.7, 6.7, -6.3, 6.3).values():
            s.bar(vec(*a, 3.3), vec(*b, 3.3), .32, .34, "wood", up=Z)
        band(s, -6.7, 6.7, -6.3, 6.3, 3.05, .5, "scrolls", MADDER, .18, thick=False)
        s.use("fixed", SHINGLE), s.hip_roof(-6.7, 6.7, -6.3, 6.3, 3.5, 4.4, "shingles", .9, wood=OAK, crown=.50)
        style = st.but(wall_tint=(.94, .88, .74), window=("windows", 11))
        mass(s, style, -3.6, 3.6, -3.4, 3.4, 9.0, roof=None, base=False, S=[door(st, 0, 2.2, 3.4, .02, steps=0)] + panes(st, 3, 4.8, 6.7, .9, 1.1, shut=0), E=panes(st, 3, 4.6, 6.7, .9, 1.1, shut=0), W=panes(st, 3, 4.6, 6.7, .9, 1.1, shut=0), N=panes(st, 3, 4.8, 6.7, .9, 1.1, shut=0))
        beams(s, st, -3.6, 3.6, -3.4, 3.4, 3.4, 5.6, S=panes(st, 3, 4.8, 1.1, .9, 1.1), E=panes(st, 3, 4.6, 1.1, .9, 1.1), N=panes(st, 3, 4.8, 1.1, .9, 1.1), W=panes(st, 3, 4.6, 1.1, .9, 1.1), rails=(), braces=False)
        band(s, -3.6, 3.6, -3.4, 3.4, 8.1, .6, "scrolls", WOAD, .14, thick=False)
        s.use("fixed", SHINGLE), s.hip_roof(-3.6, 3.6, -3.4, 3.4, 9.0, 4.4, "shingles", 1.0, wood=OAK)
        s.use("fixed", GOLD), s.lathe(vec(0, 0, 13.4), [(.4, -.3), (.5, .1), (.2, .4), (.02, 1.0)], "bronze", 9)
        with s.here(0, 0, 14.9): sun(s, .9)
        drape(s, -2.2, -6.6, 3.0, w=1.2, h=2.2, emblem=st.emblem), drape(s, 2.2, -6.6, 3.0, w=1.2, h=2.2, emblem=st.emblem)
    for q in (-1, 1):
        totem(s, q * 3.6, -8.4, 6.0), menhir(s, q * 8.8, -8.0, 3.6, 1.3, 14 * q, sign=0), oak_tree(s, q * 10.0, -1.6, 8.6, 2.9, greens=DARK_GREENS if q > 0 else GREENS)
        boar(s, q * 5.8, -6.2, 0, 3.6, 14 * q)
    with s.at(0, -9.4, 0, .1): t.brazier(s, tint=(.40, .38, .36))
    for a, b in (((-11.6, 11.4), (-11.6, -11.4)), ((-11.6, -11.4), (-2.6, -11.4)), ((2.6, -11.4), (11.6, -11.4)), ((11.6, -11.4), (11.6, 11.4)), ((11.6, 11.4), (-11.6, 11.4))):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.3, (.56, .43, .30), wicker=True)
    if s.detail < 2:
        for x, y in ((-6.6, -10.4), (6.6, -10.4), (-10.6, 10.4), (10.6, 10.4)):
            greenery(s, x, y, 1.1, 26, .4, greens=GREENS)
    colours(s, st, -9.6, 10.4, 0, 12.4, (2.8, 1.7), garrison=(9.6, 10.4, 0, 12.0))


def tavern(s, st):
    """Beer, mead and wine from the south under one roof, tables outside."""
    floor(s, -9.8, 9.8, -9.8, 9.8, "cobble", (.72, .67, .58))
    house(s, st, -8.6, 8.6, 1.2, 8.8, 3.8, None, "x", S=[door(st, 0, 2.2, 3.1), pane(st, -2.8, 1.6, 1.3, 1.3), pane(st, 2.8, 1.6, 1.3, 1.3), pane(st, -6.0, 1.6, 1.3, 1.3), pane(st, 6.0, 1.6, 1.3, 1.3)], N=panes(st, 5, 13), E=panes(st, 2, 3), W=panes(st, 2, 3))
    s.use("fixed", (.62, .58, .54)), s.block(5.6, 7.2, 6.4, 8.0, 0, 11.2, "rubble", taper=.1)
    for x in (-8.4, -4.2, 0, 4.2, 8.4):
        if x:
            s.use("fixed", OAK), s.pole(vec(x, -1.4, -.3), vec(x, -1.4, 3.0), .22, .19, "bark", 7)
    s.use("fixed", OAK), s.bar(vec(-8.8, -1.4, 3.0), vec(8.8, -1.4, 3.0), .26, .26), s.use("fixed", SHINGLE), s.shed_roof(-8.6, 8.6, -1.6, 1.2, 3.1, 3.9, "S", "shingles", .5, OAK)
    for x, y in ((-5.8, -4.4), (0, -5.0), (5.6, -4.2), (-3.0, -7.8), (3.4, -7.8)):
        with s.at(x, y, s.chance(-14, 14), .1): t.table(s, 1.8, .8, .8, PALE)
        for k in (-1, 1):
            with s.at(x, y + k * 1.4, 0, .1): t.bench(s, 1.6, OAK)
    for i in range(6 if s.detail < 2 else 2):
        with s.at(-8.4 + (i % 3) * 1.4, -.3 + (0 if i < 3 else 0), 0, .1 + (0 if i < 3 else 1.25), 1.15): t.barrel(s, lying=True)
    if s.detail < 2:
        with s.at(6.6, -.2, 0, .1): t.vases(s, 5, 1.8, .5, forms=("amphora", "amphora", "krater"), painted=0)
        with s.at(8.6, -7.6, 0, .1): t.barrel(s)
        with s.at(8.4, -6.2, 0, .1): t.barrel(s, open_=(.80, .60, .26))
        with s.at(-8.6, -7.8, 0, .1): t.firewood(s, 1.2, 5)
        greenery(s, -9.4, -4.4, 1.0, 24, .4, greens=GREENS), greenery(s, 9.4, 4, 1.0, 24, .4, greens=GREENS)
    s.use("fixed", OAK), s.bar(vec(0, -1.6, 4.6), vec(0, -4.0, 4.6), .18, .18), s.pole(vec(0, 1.0, 4.6), vec(0, -1.6, 4.6), .1, .1, "wood", 5)
    with s.here(0, -3.4, 3.2): s.use("fixed", (.62, .44, .28)), s.block(-.9, .9, -.06, .06, 0, 1.2, "planks", "TBNESW"), s.use("player"), s.block(-.75, .75, -.09, .09, .14, 1.06, "planks", "NS")
    drape(s, -4.2, -1.7, 2.9, w=1.0, h=1.7, emblem=st.emblem), drape(s, 4.2, -1.7, 2.9, w=1.0, h=1.7, emblem=st.emblem)
    colours(s, st, -8.0, 9.4, 0, 11.0, (2.8, 1.7), garrison=(8.0, 9.4, 0, 10.6))


def gaul_centre(s, st):
    """The hall of the vergobret: two storeys of oak, a gallery, wings, a gate with a tower."""
    floor(s, -13.8, 13.8, -13.8, 13.8, "cobble", (.72, .67, .58))
    house(s, st, -9.6, 9.6, 2.2, 11.6, 4.4, None, "x", roof=None, S=[door(st, 0, 2.6, 3.5)] + [pane(st, x, 1.9, 1.1, 1.3) for x in (-7.8, -5.4, -3.0, 3.0, 5.4, 7.8)], N=panes(st, 6, 15), E=panes(st, 3, 6), W=panes(st, 3, 6))
    s.use("fixed", PALE), s.block(-10.4, 10.4, .2, 12.2, 4.3, 4.6, "planks", "TBNESW")
    for x in (-10.0, -6.0, -2.4, 2.4, 6.0, 10.0):
        s.use("fixed", OAK), s.pole(vec(x, .5, -.3), vec(x, .5, 4.4), .30, .26, "bark", s.segments(8, 6, 4)), s.pole(vec(x, .5, 4.6), vec(x, .5, 8.0), .2, .18, "bark", 6)
        if s.detail < 2:
            s.use("fixed", MADDER), s.lathe(vec(x, .5, 2.3), [(.30, 0), (.35, .06), (.35, .5), (.30, .56)], "wood", 8)
    with s.here(0, 0, 4.6):
        for a, b in (((-10.0, .5), (10.0, .5)), ((-10.0, 2.2), (-10.0, .5)), ((10.0, .5), (10.0, 2.2))):
            t.fence(s, vec(*a, 0), vec(*b, 0), 1.1, (.60, .46, .32), wicker=True, step=2.0)
    top = house(s, st, -9.8, 9.8, 1.8, 11.8, 3.8, 5.6, "x", 4.6, S=[door(st, 0, 1.8, 2.8, .02, steps=0)] + [pane(st, x, 1.3, 1.0, 1.2) for x in (-7.8, -5.2, -2.8, 2.8, 5.2, 7.8)], N=panes(st, 6, 15, 1.3), E=panes(st, 3, 6, 1.3), W=panes(st, 3, 6, 1.3), base=False, over=1.4)
    for q in (-1, 1):                                # wings
        x0, x1 = sorted((q * 13.2, q * 8.2))
        house(s, st, x0, x1, -9.6, -.6, 3.4, 2.9, "y", S=[pane(st, 0)], **{"W" if q > 0 else "E": [door(st, 0, 1.8, 2.8), pane(st, -2.8), pane(st, 2.8)], "E" if q > 0 else "W": panes(st, 3, 6)}, N=[pane(st, 0)], kind="shingles", tint=SHINGLE)
        totem(s, q * 3.4, -5.4, 6.2), boar(s, q * 2.0, -10.6, .1, 4.2, 20 * q)
        with s.at(q * 3.6, -1.6, 0, .1): t.brazier(s, tint=(.40, .38, .36))
        t.palisade(s, (-13.4, -13.0), (-3.4, -13.0), 3.0, .22, OAK) if q < 0 else t.palisade(s, (3.4, -13.0), (13.4, -13.0), 3.0, .22, OAK)
        t.palisade(s, (q * 13.4, -13.0), (q * 13.4, -9.8), 3.0, .22, OAK) if q > 0 else t.palisade(s, (-13.4, -9.8), (-13.4, -13.0), 3.0, .22, OAK)
        drape(s, q * 6.4, -13.3, 2.9, w=1.4, h=2.2, emblem=st.emblem), drape(s, q * 4.2, .3, 4.2, w=1.4, h=2.6, emblem=st.emblem)
    with s.here(0, -13.0):                           # tower on the gate
        for x in (-3.2, 3.2):
            for y in (-1.6, 1.6):
                s.use("fixed", OAK), s.pole(vec(x, y, -.5), vec(x, y, 5.6), .34, .30, "bark", 8)
        s.use("fixed", PALE), s.block(-3.9, 3.9, -2.2, 2.2, 5.5, 5.75, "planks", "TBNESW")
        plank = st.but(wall="planks", wall_tint=(.64, .47, .31))
        house(s, plank, -3.6, 3.6, -1.9, 1.9, 2.6, 2.6, "x", 5.75, S=panes(st, 3, 4.6, .9, .9, 1.0), N=panes(st, 3, 4.6, .9, .9, 1.0), E=[pane(st, 0, .9)], W=[pane(st, 0, .9)], base=False, kind="shingles", tint=SHINGLE, rails=())
        shields_on(s, st, [(-1.6, -2.3, 5.4, 0), (1.6, -2.3, 5.4, 0)], .95)
    war_chariot(s, 5.2, -7.6, 30), feast(s, -5.0, -7.8)
    if s.detail < 2:
        with s.at(12.4, 3.6, 0, .1): t.barrel(s)
        with s.at(12.2, 5.4, 0, .1): t.barrel(s, lying=True)
        with s.at(-12.0, 4.2, 90, .1): t.firewood(s, 2.0, 5)
        greenery(s, -12.8, 12.8, 1.1, 26, .3, greens=GREENS), greenery(s, 12.8, 12.8, 1.1, 26, .3, greens=GREENS), greenery(s, 7.2, -11.8, 1.0, 24, .3, greens=GREENS)
    carnyx(s, -1.8, -.8, .1, -20), carnyx(s, 1.8, -.8, .1, 20)
    colours(s, st, 0, 6.8, top, 5.6, (4.0, 2.4), garrison=(11.8, 12.6, 0, 13.4))


def gaul_fortress(s, st):
    """An oppidum: a wall of stone with beams laid through it, towers under shingles, the hall of the war lord."""
    floor(s, -14.8, 14.8, -14.8, 14.8, "earth", (.66, .54, .39))
    walk = 6.4
    for turn, long in ((90, 23.0), (180, 23.0), (270, 23.0)):
        with s.here(0, 0, 0, turn), s.here(0, -12.4): rampart(s, st, long, walk, 1.9, True, 0)
    for q in (-1, 1):
        with s.here(q * 7.8, -12.4): rampart(s, st, 7.6, walk, 1.9, True, 1)
    plank = st.but(wall="planks", wall_tint=(.64, .47, .31))
    spots = [(-12.4, -12.4), (12.4, -12.4), (12.4, 12.4), (-12.4, 12.4)]
    for i, (x, y) in enumerate(spots + [(-4.4, -13.0), (4.4, -13.0)]):
        w, high = (2.5, 8.6) if i < 4 else (1.9, 7.6)
        with s.here(x, y):
            mass(s, st, -w, w, -w, w, high, roof=None, wall=st.fort, tint=st.fort_tint, base=False, batter=.3, S=[dict(c=0, z=4.6, w=.5, h=1.3, look=("windows", 12), frame="none", deep=.5, sill=False)])
            s.use("fixed", OAK)
            for px in (-1, 1):
                for py in (-1, 1):
                    s.pole(vec(px * (w + .08), py * (w + .08), -1), vec(px * (w - .2), py * (w - .2), high), .26, .22, "bark", 7)
            s.use("fixed", PALE), s.block(-w - .5, w + .5, -w - .5, w + .5, high - .1, high + .12, "planks", "TBNESW")
            top = house(s, plank, -w - .3, w + .3, -w - .3, w + .3, 2.9, 3.0, "x", high + .12, roof="hip", S=panes(st, 2, 2.4, 1.1, .8, .9), E=panes(st, 2, 2.4, 1.1, .8, .9), N=panes(st, 2, 2.4, 1.1, .8, .9), W=panes(st, 2, 2.4, 1.1, .8, .9), base=False, kind="shingles", tint=SHINGLE, rails=())
            if i in (0, 1, 4, 5):
                drape(s, 0, -w - .0, high - .4, w=1.5, h=3.2, emblem=st.emblem)
            if i in (0, 1):
                colours(s, st, 0, 0, top, 3.6, (3.0, 1.8))
    s.use("fixed", PALE), s.block(-2.8, 2.8, -14.2, -11.4, walk - .5, walk, "planks", "TBNESW"), t.palisade(s, (-2.6, -14.0), (2.6, -14.0), 1.9, .19, (.54, .40, .27), z=walk - .1, rails=False)
    g.leaves_of_gate(s, -2.5, 2.5, -13.0, .1, walk - .6, "planks", (.52, .37, .24))
    top = house(s, st, -7.4, 7.4, .6, 8.8, 4.4, 4.8, "x", S=[door(st, 0, 2.4, 3.4)] + [pane(st, x, 2.0) for x in (-5.8, -3.4, 3.4, 5.8)], N=panes(st, 5, 11), E=panes(st, 2, 3.6), W=panes(st, 2, 3.6))
    for q in (-1, 1):
        x0, x1 = sorted((q * 10.2, q * 7.0))
        house(s, st, x0, x1, -8.8, -2.0, 2.8, 2.0, "y", S=[pane(st, 0, 1.4)], **{"W" if q > 0 else "E": [door(st, 0, 1.6, 2.4)]}, kind="shingles", tint=SHINGLE, horns_=False)
        totem(s, q * 3.2, -2.4, 5.6), boar(s, q * 1.6, -8.4, .1, 4.0, 20 * q)
        shields_on(s, st, [(q * 1.9, .5, 3.0, 0)], .95)
    feast(s, 0, -5.4)
    if s.detail < 2:
        with s.at(-4.6, -7.4, 0, .1): t.spear_rack(s, 2.0, 7, 3, (15, 13, 18), OAK, True)
        with s.at(4.6, -7.4, 0, .1): t.barrel(s)
        with s.at(9.4, 9.0, 0, .1): t.firewood(s, 1.8, 5)
        with s.at(-9.4, 9.0, 0, .1): t.haystack(s, .9, 1.8)
    colours(s, st, 0, 4.7, top, 5.6, (4.0, 2.4), garrison=(8.8, 9.6, 0, 13.4))


def corent(s, st):
    """The sanctuary of Corent: a square of galleries on painted posts around a court, two temples, heaps of wine jars, a bronze boar."""
    floor(s, -20.0, 20.0, -20.6, 20.6, "gravel", (.80, .74, .62))
    tile = st.but(roof="tiles", roof_tint=(.76, .44, .30), wall_tint=(.94, .88, .74))
    x, y, deep, h_ = 19.4, 20.0, 5.0, 4.6
    rows = (((-x, y - deep), (x, y), "S"), ((-x, -y), (-x + deep, y - deep), "E"), ((x - deep, -y), (x, y - deep), "W"))
    for (x0, y0), (x1, y1), open_ in rows:            # galleries
        mass(s, tile, x0, x1, y0, y1, h_, roof=None, skip=open_ + ("" if open_ == "S" else ("N")), base=True)
        long = (x1 - x0) if open_ == "S" else (y1 - y0)
        n = round(long / 3.4)
        for i in range(n + 1):
            p = (x0 + long * i / n, y0) if open_ == "S" else ((x1 if open_ == "E" else x0), y0 + long * i / n)
            s.use("fixed", (.70, .34, .22) if i % 2 else (.86, .62, .28)), s.pole(vec(*p, -.3), vec(*p, h_), .30, .26, "wood", s.segments(9, 6, 4))
            if s.detail < 2:
                s.use("fixed", STONE), s.lathe(vec(*p, 0), [(.52, -.2), (.52, .18), (.36, .3)], "stone", 8), s.use("fixed", WOAD), s.lathe(vec(*p, h_ - .7), [(.27, 0), (.40, .14), (.40, .40), (.27, .5)], "wood", 8)
        s.use("fixed", OAK)
        a, b = ((x0, y0), (x1, y0)) if open_ == "S" else ((x1 if open_ == "E" else x0, y0), (x1 if open_ == "E" else x0, y1))
        s.bar(vec(*a, h_ + .05), vec(*b, h_ + .05), .36, .40, "wood", up=Z)
        s.use("fixed", tile.roof_tint), s.gable_roof(x0, x1, y0, y1, h_ + .2, deep * .30, "x" if open_ == "S" else "y", "tiles", .6, .5, "plaster", tile.wall_tint, OAK)
    for q in (-1, 1):                                # front wall with the gate
        a, b = sorted((q * (x - deep), q * 4.6))
        mass(s, tile, a, b, -y, -y + .8, 3.4, roof=None)
        s.use("fixed", tile.roof_tint), s.gable_roof(a, b, -y, -y + .8, 3.4, .5, "x", "tiles", .3, .1, "plaster", tile.wall_tint, OAK, rafters=False)
        drape(s, q * 9.4, -y - .06, 3.2, w=1.6, h=2.4, emblem=st.emblem)
    with s.here(0, -y + .8):
        for q in (-1, 1):
            mass(s, tile, *sorted((q * 4.8, q * 2.4)), -2.0, 2.0, 7.0, roof=None, S=[pane(st, 0, 4.6, .9, 1.2)])
            shields_on(s, st, [(q * 3.6, -2.1, 3.4, 0)], 1.1)
        s.use("fixed", tile.wall_tint), s.wall((-2.5, -1.8), (2.5, -1.8), 5.0, 7.0, "plaster"), s.wall((2.5, 1.8), (-2.5, 1.8), 5.0, 7.0, "plaster"), s.poly([vec(2.4, -1.8, 5.0), vec(-2.4, -1.8, 5.0), vec(-2.4, 1.8, 5.0), vec(2.4, 1.8, 5.0)], "planks")
        band(s, -4.8, 4.8, -2.0, 2.0, 6.0, .7, "scrolls", MADDER, .05, "SN")
        s.use("fixed", tile.roof_tint), s.gable_roof(-4.8, 4.8, -2.0, 2.0, 7.0, 2.0, "x", "tiles", .8, .6, "plaster", tile.wall_tint, OAK), g.leaves_of_gate(s, -2.35, 2.35, -.6, .1, 4.8, "planks", (.60, .40, .26))
    # the great temple and a smaller one
    for cx, cy, a, b, high, rise in ((0, 7.4, 4.4, 4.4, 9.6, 4.6), (-8.6, -1.4, 2.4, 2.4, 6.0, 2.8)):
        with s.here(cx, cy):
            ax, bx = a + 2.6 * (a / 4.4), b + 2.6 * (b / 4.4)
            s.use("fixed", STONE), s.block(-ax - .3, ax + .3, -bx - .3, bx + .3, -.6, .8, "ashlar", cap_strip="paving", bevel=.05), s.steps(-1.8, 1.8, -bx - 1.4, -bx - .3, 0, .8, "S", "stone", n=3)
            low = high * .40
            m = 5 if a > 3 else 4
            for i in range(m):
                q = -1 + 2 * i / (m - 1)
                for px, py in ((q * ax, -bx), (q * ax, bx), (-ax, q * bx), (ax, q * bx)):
                    s.use("fixed", (.70, .34, .22)), s.pole(vec(px, py, .8), vec(px, py, .8 + low), .28, .24, "wood", s.segments(8, 6, 4))
            s.use("fixed", OAK)
            for p, q in g.rim(-ax, ax, -bx, bx).values():
                s.bar(vec(*p, .9 + low), vec(*q, .9 + low), .32, .34, "wood", up=Z)
            half = min(ax, bx)
            s.use("fixed", tile.roof_tint), s.hip_roof(-ax, ax, -bx, bx, 1.05 + low, half * .55, "tiles", .8, wood=OAK, crown=(ax - a + .8) / (half + .8))
            mass(s, tile, -a, a, -b, b, high, .8, roof=None, base=False, S=[door(st, 0, 2.0, 3.3 if a > 3 else 2.6, .02, steps=0)] + panes(st, 3 if a > 3 else 2, a * 1.3, high * .74, .9, 1.1, shut=0), N=panes(st, 3 if a > 3 else 2, a * 1.3, high * .74, .9, 1.1, shut=0), E=panes(st, 3 if a > 3 else 2, a * 1.3, high * .74, .9, 1.1, shut=0), W=panes(st, 3 if a > 3 else 2, a * 1.3, high * .74, .9, 1.1, shut=0))
            band(s, -a, a, -b, b, .8 + high - .85, .7, "scrolls", WOAD, .06), band(s, -a, a, -b, b, .8 + high * .62, .5, "triangles", MADDER, .04)
            s.use("fixed", tile.roof_tint), s.hip_roof(-a, a, -b, b, .8 + high, rise * .72, "tiles", .9, wood=OAK)
            with s.here(0, 0, .8 + high + rise * .72 + 1.5): sun(s, 1.0 if a > 3 else .6)
            drape(s, -a * .6, -bx - .3, .8 + low, w=1.2, h=2.2, emblem=st.emblem), drape(s, a * .6, -bx - .3, .8 + low, w=1.2, h=2.2, emblem=st.emblem)
    with s.here(8.8, -2.4):                          # the boar on its base
        s.use("fixed", STONE), s.block(-1.5, 1.5, -2.6, 2.6, -.4, 2.0, "ashlar", bevel=.06), s.block(-1.8, 1.8, -2.9, 2.9, 2.0, 2.3, "stone"), s.use("fixed", MADDER), s.quad(vec(-1.52, -2.62, .5), vec(1.52, -2.62, .5), vec(1.52, -2.62, 1.6), vec(-1.52, -2.62, 1.6), "scrolls", 1)
        with s.here(0, 0, 2.3): t.animal(s, "boar", 1.7, (.86, .62, .26), "bronze")
    with s.here(0, -6.0):                            # round pool for offerings, fire
        cauldron(s, 1.7)
    for q in (-1, 1):
        for i in range(3 if s.detail == 0 else 2 if s.detail == 1 else 1):
            with s.at(q * 11.6, -14.6 + i * 2.6, 0, .1): t.vases(s, 9, 2.0, 1.2, forms=("amphora",), painted=0)
        totem(s, q * 5.4, -14.4, 6.8), boar(s, q * 4.0, -10.2, 0, 4.8, 24 * q), carnyx(s, q * 3.2, -3.0, 0, 20 * q)
        with s.at(q * 4.6, -6.0, 0, .1, 1.1): t.brazier(s, tint=(.40, .38, .36))
        oak_tree(s, q * 11.2, 9.8, 8.6, 2.8)
        s.flag(vec(q * 6.2, -20.8, 0), 9.4, (1.8, 3.8), 0, hang=True, emblem=st.emblem, r=.13)
        with s.at(q * 16.6, 8.0, 90, .1): t.table(s, 2.6, .9, .9, PALE)
        with s.at(q * 16.6, 1.0, 90, .1): t.table(s, 2.6, .9, .9, PALE)
        with s.at(q * 16.8, -8.0, 90, .1): t.spear_rack(s, 2.6, 8, 3, (15, 13, 18), OAK, True)
        if s.detail < 2:
            with s.at(q * 17.0, 13.0, 0, .1, 1.1): t.barrel(s, lying=True)
            greenery(s, q * 13.0, 3.6, 1.1, 26, .4, greens=GREENS)
    colours(s, st, -18.4, -18.6, 5.6, 7.0, (4.0, 2.4), garrison=(18.4, -18.6, 5.6, 7.0))


def cauldron(s, k=1.0):
    """A silver cauldron with gods and beasts around it, on a base of stone."""
    n = s.segments(20, 12, 7)
    s.use("fixed", STONE), s.lathe(vec(0, 0, 0), [(1.3 * k, -.3), (1.3 * k, .35), (.8 * k, .45), (.7 * k, .8)], "stone", n)
    s.use("fixed", (.80, .80, .78)), s.lathe(vec(0, 0, .75), [(.3 * k, 0), (.85 * k, .25 * k), (1.05 * k, .65 * k), (1.08 * k, 1.15 * k), (1.14 * k, 1.2 * k), (1.0 * k, 1.2 * k), (.95 * k, .8 * k), (.02, .7 * k)], "bronze", n)
    s.use("fixed", (.88, .87, .84)), s.lathe(vec(0, 0, .75), [(1.09 * k, .66 * k), (1.10 * k, 1.12 * k)], "beasts_walking", n)
    s.use("fixed", (.40, .12, .10)), s.lathe(vec(0, 0, .75 + .95 * k), [(.98 * k, 0), (.02, .02)], "water", n)


# What stands in the world without an owner ------------------------------------------------------------------------------------------------------------------------------------------------------

def lone_hut(s, st):
    yard(s, 4.4)
    hut(s, st, 3.1, 2.6, 3.7, 8, (0,), (), 1.6, 2.5, y=.4, posts=True, roof_tint=OLD_STRAW)
    if s.detail < 2:
        with s.at(-2.8, -3.0, 0, .1): t.firewood(s, 1.0, 4)
        with s.at(3.2, -2.4, 0, .1): t.pot(s, .7, plant=False)
        greenery(s, 3.6, 1.4, .9, 22, .3, greens=GREENS)


def longhouse(s, st):
    floor(s, -5.8, 5.8, -7.8, 7.8, "earth", (.68, .56, .40))
    house(s, st, -4.6, 4.6, -6.0, 7.0, 3.4, None, "y", S=[door(st, 0, 1.9, 2.8), pane(st, -2.8), pane(st, 2.8)], E=panes(st, 4, 9), W=panes(st, 4, 9), N=panes(st, 2, 4))
    if s.detail < 2:
        with s.at(-4.4, -7.0, 0, .1): t.firewood(s, 1.2, 4)
        with s.at(4.0, -7.0, 0, .1): t.barrel(s)


def stone_ring(s, st, r=7.4, n=9):
    """A small ring of standing stones."""
    g.disc(s, r + .4, "turf", (.48, .57, .31), .08)
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2 + .2
        menhir(s, math.cos(a) * (r - .8), math.sin(a) * (r - .8), 2.8 + (i * 7 % 4) * .4, 1.2, math.degrees(a) - 90, sign=0 if i % 3 == 0 else None)
    menhir(s, 0, 0, 4.6, 1.5, sign=0)
    if s.detail < 2:
        for i in range(5):
            greenery(s, s.chance(-6, 6), s.chance(-6, 6), .8, 20, .4, greens=GREENS)


def stonehenge(s, st):
    """The hanging stones: a ring with lintels, five great gates in a horseshoe inside it."""
    n = s.segments(40, 24, 14)
    s.use("fixed", (.50, .58, .32)), s.lathe(vec(0, 0, 0), [(29.6, -.8), (28.8, .9), (27.6, 1.0), (26.2, -.15), (25.0, .05), (.02, .10)], "turf", n)
    grey = (.64, .64, .61)
    r, m = 13.4, 24
    top = 5.6
    def slab(a, q, w, d, high, sink=.8):
        with s.here(math.cos(a) * q, math.sin(a) * q, 0, math.degrees(a) + 90):
            s.use("fixed", shade_of(grey, s.chance(.86, 1.08)))
            b = .10
            lo = [vec(-w / 2 + s.chance(-b, b), -d / 2, -sink), vec(w / 2 + s.chance(-b, b), -d / 2, -sink), vec(w / 2, d / 2, -sink), vec(-w / 2, d / 2, -sink)]
            mid = [p * vec(s.chance(.94, 1.04), s.chance(.9, 1.06), 0) + Z * high * .5 for p in lo]
            hi = [p * vec(.88, .84, 0) + Z * high for p in lo]
            if s.detail < 2:
                s.hexa(lo, mid, "rock_layer", "NESW"), s.hexa(mid, hi, "rock_layer", "TNESW")
            else:
                s.hexa(lo, hi, "rock_layer", "TNESW")
    def lintel(a0, a1, q, z, w=1.5, high=1.0):
        s.use("fixed", shade_of(grey, s.chance(.88, 1.06))), s.bar(vec(math.cos(a0) * q, math.sin(a0) * q, z + high / 2), vec(math.cos(a1) * q, math.sin(a1) * q, z + high / 2), w, high, "rock_layer", up=Z)
    gone, no_lintel = {7, 12, 13, 18}, {6, 7, 8, 11, 12, 13, 14, 17, 18, 21}
    for i in range(m):
        a = 2 * math.pi * i / m - math.pi / 2 + math.pi / m
        if i not in gone:
            slab(a, r, 2.1, 1.2, top)
        if i not in no_lintel and (i + 1) % m not in gone:
            b = a + 2 * math.pi / m
            lintel(a - .02, b + .02, r, top)
    for i, high in enumerate((6.4, 7.2, 8.0, 7.2, 6.4)):
        a = math.pi / 2 + (i - 2) * .92
        for k in (-1, 1):
            slab(a + k * .155, 8.4, 2.2, 1.4, high)
        if i != 3:
            lintel(a - .29, a + .29, 8.4, high, 1.6, 1.1)
    for x, y, turn, long in ((3.0, -9.0, 24, 4.6), (-5.2, 14.6, 80, 5.0), (15.6, -4.0, 130, 4.4), (0, 3.4, 90, 4.8)):    # fallen ones
        with s.here(x, y, 0, turn): s.use("fixed", shade_of(grey, .92)), s.block(-long / 2, long / 2, -1.0, 1.0, -.3, .85, "rock_layer", bevel=.12)
    for i in range(14 if s.detail < 2 else 7):
        a = 2 * math.pi * (i + .3) / (14 if s.detail < 2 else 7)
        menhir(s, math.cos(a) * 11.0, math.sin(a) * 11.0, 1.7 + (i % 3) * .3, .9, math.degrees(a), tint=(.50, .54, .58))
    menhir(s, 0, -25.6, 4.6, 2.0), menhir(s, -3.4, -22.4, 2.0, 1.4)
    if s.detail < 2:
        for i in range(12):
            a = i * 2.4
            greenery(s, math.cos(a) * (4 + i * 1.6), math.sin(a) * (4 + i * 1.6), .7, 18, .3, greens=GREENS)


# Registration ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------

for i, key in enumerate("abcd"):
    work("britons/house_" + key, BRIT, i)(brit_house)
    work("gauls/house_" + key, GAUL, i)(gaul_house)
look("structures/britons/house", *[["britons/house_" + k] for k in "abcd"])
look("structures/gauls/house", *[["gauls/house_" + k] for k in "abcd"])
look("structures/celts/house", *[[people + "/house_" + k] for k in "abcd" for people in ("gauls", "britons")])
for name, make, actor, args in (("storehouse", brit_storehouse, "storehouse", ()), ("farmstead", brit_farmstead, "farmstead", ()), ("corral", pen, "plot_corral", ()), ("kennel", kennel, "kennel", ()), ("forge", brit_forge, "blacksmith", ()), ("market", brit_market, "market", ()), ("barracks", brit_barracks, "barracks", ()), ("range", brit_range, "range", ()), ("stable", brit_stable, "stable", ()),
                                ("arsenal", workshop, "workshop", ()), ("tower", broch, "scout_tower", ()), ("sentry", timber_tower, "wooden_tower", ()), ("dock", landing, "dock", ()), ("crannog", crannog, "crannog", ()), ("temple", nemeton, "temple", ()), ("mill", mill, "special", ()), ("centre", brit_centre, "civic_centre", ()), ("fortress", brit_fortress, "fortress", ()), ("wonder", emain_macha, "wonder", ()),
                                ("wall_long", rampart, "wall_long", (37.0, 9.3, 2.8, False, 3)), ("wall_medium", rampart, "wall_medium", (25.0, 9.3, 2.8, False, 2)), ("wall_short", rampart, "wall_short", (13.0, 9.3, 2.8, False, 1)), ("wall_tower", wall_tower, "wall_tower", ()), ("wall_gate", wall_gate, "wall_gate", ())):
    work("britons/" + name, BRIT, *args)(make)
    look("structures/britons/" + actor, "britons/" + name)
for name, make, actor, args in (("storehouse", gaul_storehouse, "gauls/storehouse", ()), ("farmstead", gaul_farmstead, "gauls/farmstead", ()), ("corral", pen, "celts/plot_corral", (True,)), ("forge", gaul_forge, "gauls/blacksmith", ()), ("market", gaul_market, "gauls/market", ()), ("barracks", gaul_barracks, "celts/barracks", ()), ("range", gaul_range, "gauls/range", ()), ("stable", gaul_stable, "gauls/stable", ()),
                                ("arsenal", workshop, "gauls/workshop", (True,)), ("tower", gaul_tower, "gauls/scout_tower", ()), ("sentry", timber_tower, "gauls/wooden_tower", (8.4, 2.8, "shingles")), ("outpost", outpost, "celts/outpost", ()), ("dock", landing, "celts/dock", (True,)), ("temple", fanum, "celts/temple", ()), ("mill", mill, "celts/special", (True,)), ("tavern", tavern, "celts/tavern", ()),
                                ("assembly", assembly, "gauls/theater", ()), ("centre", gaul_centre, "gauls/civic_centre", ()), ("fortress", gaul_fortress, "gauls/fortress", ()), ("wonder", corent, "gauls/wonder", ()),
                                ("wall_long", rampart, "gauls/wall_long", (37.0, 9.3, 2.8, True, 3)), ("wall_medium", rampart, "gauls/wall_medium", (25.0, 9.3, 2.8, True, 2)), ("wall_short", rampart, "gauls/wall_short", (13.0, 9.3, 2.8, True, 1)), ("wall_tower", wall_tower, "gauls/wall_tower", (True, 3.7)), ("wall_gate", wall_gate, "celts/wall_gate", (True, 11.5))):
    work("gauls/" + name, GAUL, *args)(make)
    look("structures/" + actor, "gauls/" + name)
for name, make, actor in (("hut", lone_hut, "hut"), ("longhouse", longhouse, "longhouse"), ("ring", stone_ring, "small_stone_monument"), ("stonehenge", stonehenge, "stone_monument")):
    work("celts/" + name, BRIT if name != "longhouse" else GAUL)(make)
    look("structures/celts/" + actor, "celts/" + name)
from works import LOOKS  # noqa: E402
LOOKS["structures/celts/homestead"] = LOOKS["structures/gauls/civic_centre"]
