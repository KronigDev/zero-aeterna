"""India under the Mauryas: carved teak on red brick, barrel roofs with horseshoe windows, rails of stone, painted plaster, domes over relics."""
import math

import grammar as g
import greek_big as big
import hellenes as h
import nile as n
import things as t
from grammar import Style, band, colours, disc, door, drape, floor, gate, greenery, ledge, mass, teeth, window
from hellenes import clutter, shields_on
from kit import X, Y, Z, blend, shade_of, vec
from nile import palm
from rig import unit
from works import look, work

TEAK, BRICK, SAND, GOLD, PINK, TURQ, WHITE = (.50, .27, .15), (.68, .37, .25), (.86, .73, .57), (.94, .72, .28), (.90, .64, .48), (.20, .52, .50), (.93, .89, .80)
MAUR = Style(wall="plaster", wall_tint=(.93, .76, .54), base="brick", base_tint=BRICK, base_high=1.1, stone=SAND, roof="thatch", roof_tint=(.76, .60, .36), pitch=.5, over=.8, thick=.3, wood=TEAK, door=("doors", 6), door_paint=(.66, .40, .24), window=("windows", 3), frame="wood", frame_wood=(.42, .22, .12), shutters=.0,
             order="bell", column=(.86, .74, .58), frieze="lotus", frieze_paint=(.62, .22, .15), accent=GOLD, merlon="round", fort="brick", fort_tint=(.74, .43, .30), emblem=40, floor=("paving", (.84, .72, .56)), flat=("daub", (.84, .66, .46)), quoins=(), greens=((.26, .46, .16), (.34, .54, .18), (.46, .60, .22)),
             more={"second": 41, "gate": 6, "capital": SAND})
ROSE = MAUR.but(wall_tint=PINK, frieze_paint=(.18, .44, .44))
LIME = MAUR.but(wall_tint=WHITE, frieze_paint=(.66, .26, .16))
WOODEN = MAUR.but(wall="planks", wall_tint=(.60, .35, .20))
RED_ROOF = ("shingles", (.60, .30, .19))


def pane(st, c, z=2.2, w=1.0, tall=1.4, **more):
    return window(st, c, z, w, tall, **{"shut": 0, **more})


def panes(st, count, span, z=2.2, w=1.0, tall=1.4, c=0.0, **more):
    return [pane(st, c - span / 2 + (span * i / (count - 1) if count > 1 else span / 2), z, w, tall, **more) for i in range(count)]


def shoe(w, high, n_=12):
    """The outline of a horseshoe arch with a small tip, from the right foot over the top to the left foot: (x, z)."""
    r = w / 2
    c = high - r
    pts = [(r * .84, 0)]
    for i in range(n_ + 1):
        a = -.45 + (math.pi + .9) * i / n_
        pts.append((r * math.cos(a), max(c + r * math.sin(a), .02) + .22 * r * max(0, 1 - abs(math.cos(a)) * 3) ** 1.4))
    return pts + [(-r * .84, 0)]


def chaitya(s, st, w, high, x=0.0, y=0.0, z=0.0, turn=0.0, back=(.15, .10, .08), bars=6, rail=True, emblem=None):
    """The great window of an Indian hall: a wooden horseshoe with ribs and lattice before the dark of the room."""
    with s.here(x, y, z, turn):
        k = s.segments(14, 9, 6)
        out, inner = shoe(w, high, k), shoe(w * .70, high * .80, k)
        s.use("fixed", back)
        c = vec(0, -.03, high * .45)
        ring = [vec(a, -.03, b) for a, b in out]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            s.poly([c, p, q], "dark")
        s.use("fixed", st.wood)
        for (a0, b0), (a1, b1) in zip(out, out[1:]):
            s.bar(vec(a0, -.20, b0), vec(a1, -.20, b1), .34 if s.detail < 2 else .5, .24, "wood", up=vec((a0 + a1) / 2, 0, (b0 + b1) / 2 - high * .4 + .01))
        if s.detail == 2:
            return
        s.use("fixed", GOLD)
        for (a0, b0), (a1, b1) in zip(out, out[1:]):
            s.bar(vec(a0 * .90, -.24, b0 * .92 + .06), vec(a1 * .90, -.24, b1 * .92 + .06), .08, .14, "wood", up=vec((a0 + a1) / 2, 0, (b0 + b1) / 2 - high * .4 + .01))
        s.use("fixed", shade_of(st.wood, 1.2))
        for (a0, b0), (a1, b1) in zip(inner, inner[1:]):
            s.bar(vec(a0, -.12, b0), vec(a1, -.12, b1), .16, .16, "wood", up=vec((a0 + a1) / 2, 0, (b0 + b1) / 2 - high * .3 + .01))
        for i in range(bars):
            q = -w * .30 + w * .60 * i / max(bars - 1, 1)
            top = high * .80 - w * .35 + math.sqrt(max((w * .35) ** 2 - q * q, .01))
            s.bar(vec(q, -.10, .05), vec(q, -.10, top), .09, .09, "wood")
        for v in (.30, .52):
            s.bar(vec(-w * .40, -.12, high * v), vec(w * .40, -.12, high * v), .10, .10, "wood")
        if rail:
            vedika(s, [(-w * .52, -.42), (w * .52, -.42)], .95, st.wood, "wood", .6)
        if emblem is not None:
            drape(s, 0, -.30, high * .50, w=w * .26, h=high * .46, emblem=emblem)


def pots(s, a, b, count, size=1.0):
    """Golden pots along a ridge."""
    for i in range(count):
        p = vec(*a) + (vec(*b) - vec(*a)) * (i / max(count - 1, 1))
        s.use("fixed", GOLD), s.lathe(p, [(.16 * size, -.1), (.30 * size, .12 * size), (.20 * size, .34 * size), (.10 * size, .42 * size), (.15 * size, .52 * size), (.01, .95 * size)], "bronze", s.segments(9, 6, 4))


def barrel(s, st, x0, x1, y0, y1, z, rise, axis="y", kind=None, tint=None, fronts=(True, True), over=.7, gable=1.0, tips=True, emblem=None, dormers=0, wall=None):
    """A barrel roof with horseshoe windows in its fronts. `dormers` small windows look out of its sides."""
    kind = kind or st.roof
    s.use("fixed", tint or st.roof_tint)
    s.vault(x0, x1, y0, y1, z, rise, axis, kind, over, gable, .42 if kind in ("thatch", "reed") else .24, rise * .10, True, st.wood, True, wall or "planks", shade_of(st.wood, 1.25))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    wide = (x1 - x0) if axis == "y" else (y1 - y0)
    places = [(cx, y0, 0), (cx, y1, 180)] if axis == "y" else [(x1, cy, 90), (x0, cy, -90)]
    for (x, y, turn), on in zip(places, fronts):
        if on:
            chaitya(s, st, min(wide * .66, rise * 1.10), rise * .86, x, y, z + .02, turn, bars=max(4, round(wide / 1.3)), emblem=emblem)
    if tips and s.detail < 2:
        e = z + rise * 1.10 + .3
        long = ((y1 - y0) if axis == "y" else (x1 - x0)) / 2 + gable - .5
        k = max(3, round(2 * long / 1.8))
        a, b = ((cx, cy - long, e), (cx, cy + long, e)) if axis == "y" else ((cx - long, cy, e), (cx + long, cy, e))
        pots(s, a, b, k)
        s.use("fixed", st.wood), s.bar(vec(*a) - Z * .05, vec(*b) - Z * .05, .34, .24, "wood", up=Z)
    for i in range(dormers):
        long = (y1 - y0) if axis == "y" else (x1 - x0)
        u = -long / 2 + long * (i + .5) / dormers
        for k in (-1, 1):
            half = wide / 2
            place = (cx + k * half * .98, cy + u, 90 * k) if axis == "y" else (cx + u, cy + k * half * .98, 0 if k < 0 else 180)
            small(s, st, place[0], place[1], z + rise * .16, place[2], min(1.9, long / dormers * .62), kind, tint)


def small(s, st, x, y, z, turn, w=1.6, kind=None, tint=None, deep=1.7):
    """A little barrel roof with its own window that looks out of a bigger one."""
    with s.here(x, y, z, turn):
        s.use("fixed", tint or st.roof_tint), s.vault(-w / 2, w / 2, -.2, deep, .3, w * .62, "y", kind or st.roof, .16, .3, .18, w * .08, False, st.wood, False)
        chaitya(s, st, w * .92, w * .98, 0, -.2, -.1, 0, bars=3, rail=False)


def posts(s, st, x0, x1, y, z0, z1, count, r=.2, tint=None, brackets=True, base=True):
    """Turned wooden posts with brackets along a gallery."""
    for i in range(count):
        p = vec(x0 + (x1 - x0) * i / max(count - 1, 1), y, 0)
        if base:
            s.use("fixed", st.stone), s.block(p[0] - r * 1.7, p[0] + r * 1.7, p[1] - r * 1.7, p[1] + r * 1.7, z0 - .1, z0 + .3, "stone", bevel=.04)
        s.use("fixed", tint or st.wood)
        high = z1 - z0
        if s.detail == 2:
            s.pole(p + Z * z0, p + Z * z1, r, r, "wood", 4)
            continue
        s.lathe(p + Z * z0, [(r * 1.25, .3), (r * 1.25, high * .16), (r * .9, high * .19), (r * 1.05, high * .30), (r * .82, high * .60), (r * .82, high - .75), (r * 1.4, high - .62), (r * 1.1, high - .5), (r * 1.1, high)], "wood", s.segments(9, 6, 4))
        s.use("fixed", GOLD), s.lathe(p + Z * (z0 + high * .60), [(r * .9, 0), (r * 1.02, .06), (r * .9, .14)], "bronze", s.segments(9, 6, 4))
        if brackets:
            s.use("fixed", tint or st.wood)
            for k in (-1, 1):
                s.bar(p + Z * (z1 - .75), p + X * k * .75 + Z * (z1 - .08), .15, .20, "wood")


def veranda(s, st, x0, x1, y0, y1, z, high, count, roof=True, kind=None, tint=None, r=.17, rail=True, gap=None):
    """A porch along a front: y0 is outside."""
    posts(s, st, x0 + .2, x1 - .2, y0 + .2, z, z + high, count, r)
    s.use("fixed", st.wood), s.bar(vec(x0 - .1, y0 + .2, z + high + .14), vec(x1 + .1, y0 + .2, z + high + .14), .30, .30, "wood")
    if roof:
        s.use("fixed", tint or st.roof_tint), s.shed_roof(x0, x1, y0, y1, z + high + .2, z + high + .2 + (y1 - y0) * .42, "S", kind or st.roof, .5, st.wood)
    if rail and s.detail < 2:
        steps = [x0 + .2 + (x1 - x0 - .4) * i / (count - 1) for i in range(count)]
        for a, b in zip(steps, steps[1:]):
            if gap and a < gap[1] and b > gap[0]:
                continue
            vedika(s, [(a, y0 + .2), (b, y0 + .2)], .95, st.wood, "wood", .55, z)


def vedika(s, points, high=1.5, tint=SAND, strip="stone", step=1.3, z=0.0, closed=False):
    """A rail: posts, three rounded bars, a heavy coping."""
    pts = [vec(*p[:2], z) for p in points] + ([vec(*points[0][:2], z)] if closed else [])
    q = high / 1.5
    for a, b in zip(pts, pts[1:]):
        long = float(((b - a) ** 2).sum()) ** .5
        m = max(1, round(long / (step * (1 if s.detail == 0 else 2.0 if s.detail == 1 else 4))))
        s.use("fixed", tint)
        d = (b - a) / long
        side = vec(-d[1], d[0], 0)
        for i in range(m + 1):
            p = a + (b - a) * i / m
            s.bar(p - Z * .1, p + Z * high * .86, .26 * q, .26 * q, strip, up=side)
            if s.detail == 0 and high > 1.2 and i % 2 == 0:
                s.use("fixed", shade_of(tint, 1.08)), s.pole(p + Z * high * .46 - side * .17 * q, p + Z * high * .46 + side * .17 * q, .17 * q, .17 * q, strip, 7), s.use("fixed", tint)
        for v in ((.20, .43, .66) if s.detail == 0 else (.30, .60)):
            s.bar(a + Z * high * v, b + Z * high * v, .12 * q, .19 * q, strip, up=Z)
        s.bar(a + Z * high * .93, b + Z * high * .93, .36 * q, .24 * q, strip, up=Z)


def torana(s, w=4.0, high=7.4, tint=SAND, strip="stone", turn=0.0, x=0.0, y=0.0, z=0.0, size=1.0, beasts=True):
    """A gate as at Sanchi: two pillars with elephants, three curved beams that end in scrolls, the wheel on top."""
    with s.here(x, y, z, turn, size):
        r = .42
        for k in (-1, 1):
            p = k * (w / 2 + r)
            s.use("fixed", tint), s.block(p - r, p + r, -r, r, -1, high * .56, strip, bevel=.05)
            if s.detail < 2:
                s.use("fixed", shade_of(tint, .94)), s.quad(vec(p - r + .06, -r - .02, .4), vec(p + r - .06, -r - .02, .4), vec(p + r - .06, -r - .02, high * .52), vec(p - r + .06, -r - .02, high * .52), "relief", 1, 3)
                s.quad(vec(p + r - .06, r + .02, .4), vec(p - r + .06, r + .02, .4), vec(p - r + .06, r + .02, high * .52), vec(p + r - .06, r + .02, high * .52), "relief", 1, 3)
            s.use("fixed", tint), s.block(p - r * 1.3, p + r * 1.3, -r * 1.3, r * 1.3, high * .56, high * .56 + .25, strip)
            if beasts and s.detail < 2:
                for q in (0, 180):
                    with s.here(p, 0, high * .56 + .25, q), s.rougher(): t.animal(s, "elephant_asian", .16, tint, strip)
            else:
                s.block(p - r, p + r, -r, r, high * .56 + .25, high * .56 + 1.0, strip)
            s.block(p - r * .8, p + r * .8, -r * .8, r * .8, high * .56 + .9, high * 1.02, strip)
        for i in range(3):
            zz = high * .56 + 1.25 + i * high * .145
            long = (w / 2 + 2 * r) * (1.42 - .06 * i)
            pts = [vec(-long + 2 * long * j / 8, 0, zz + .34 * (1 - ((j - 4) / 4) ** 2)) for j in range(9)]
            for a, b in zip(pts, pts[1:]):
                s.use("fixed", tint), s.bar(a, b, .44, .56, strip, up=Z)
                if s.detail == 0:
                    s.use("fixed", shade_of(tint, .92)), [s.quad(*(e if q < 0 else e[::-1]), "relief") for q in (-1, 1) for e in ([a + vec(0, q * .24, -.22), b + vec(0, q * .24, -.22), b + vec(0, q * .24, .22), a + vec(0, q * .24, .22)],)]
            for k in (-1, 1):
                s.use("fixed", tint), s.pole(vec(k * long, -.27, zz + .05), vec(k * long, .27, zz + .05), .44, .44, strip, s.segments(12, 8, 5))
            if i < 2 and s.detail < 2:
                for j in range(4):
                    q = -w * .36 + w * .72 * j / 3
                    s.bar(vec(q, 0, zz + .3), vec(q, 0, zz + high * .145), .2, .2, strip)
        top = high * .56 + 1.25 + 2 * high * .145 + .6
        s.use("fixed", GOLD), s.pole(vec(0, -.10, top + .62), vec(0, .10, top + .62), .62, .62, "bronze", s.segments(16, 10, 6)), s.use("fixed", tint), s.block(-.3, .3, -.24, .24, top - .1, top + .12, strip)
        if s.detail == 0:
            s.use("fixed", (.52, .24, .14))
            for a in range(4):
                e = vec(math.cos(a * math.pi / 4) * .5, 0, math.sin(a * math.pi / 4) * .5)
                s.bar(vec(0, -.13, top + .62) - e, vec(0, -.13, top + .62) + e, .07, .05, "bronze")
        for k in (-1, 1):
            s.use("fixed", tint), s.lathe(vec(k * w * .42, 0, top - .16), [(.2, 0), (.28, .25), (.1, .5), (.3, .8), (.02, 1.1)], strip, 7)


def lion_pillar(s, high=15.0, r=.62, tint=SAND, beast="lion", base=2.6, z=0.0):
    """A pillar of Ashoka: polished sandstone, a bell of lotus leaves, lions back to back that carry the wheel."""
    k = s.segments(20, 12, 6)
    for i in range(3):
        s.use("fixed", shade_of(tint, .92)), s.lathe(vec(0, 0, z), [(base - .5 * i, .32 * i - (1 if i == 0 else .05)), (base - .5 * i, .32 * (i + 1)), (.1, .32 * (i + 1))], "stone", k)
    s.use("fixed", tint), s.lathe(vec(0, 0, z + .9), [(r * 1.05, 0), (r, .4), (r * .72, high)], "stone", k)
    q = r * .72
    c = vec(0, 0, z + .9 + high)
    s.lathe(c, [(q, -.02), (q * 1.25, .06), (q * 1.1, .16), (q * 1.9, .42), (q * 2.0, .7), (q * 1.45, 1.35), (q * 1.05, 1.55), (q * 1.3, 1.62), (q * 1.3, 1.74)], "stone", k)
    if s.detail == 0:
        for i in range(14):
            a = 2 * math.pi * i / 14
            d = vec(math.cos(a), math.sin(a), 0)
            s.sweep([c + d * q * 1.12 + Z * .2, c + d * q * 2.0 + Z * .5, c + d * q * 1.98 + Z * .8, c + d * q * 1.5 + Z * 1.32], [.06, .14, .13, .05], "stone", 4)
    s.use("fixed", shade_of(tint, 1.04)), s.lathe(c, [(q * 2.1, 1.74), (q * 2.1, 2.3)], "beasts_walking", k), s.lathe(c, [(q * 2.25, 2.3), (q * 2.25, 2.42), (.01, 2.42)], "stone", k), s.lathe(c, [(.01, 1.72), (q * 2.2, 1.74)], "stone", k)
    for a in range(4 if beast == "lion" else 1):
        with s.here(0, 0, z + .9 + high + 2.42, 90 * a):
            with s.here(0, -.42 if beast == "lion" else 0, 0): t.animal(s, beast, .34 if beast == "lion" else .30, tint, "stone")
    if beast == "lion":
        w = c + Z * 4.3
        s.use("fixed", tint), s.lathe(c, [(.34, 2.4), (.3, 3.4), (.2, 3.7)], "stone", 8), s.pole(w - Y * .1, w + Y * .1, .82, .82, "stone", s.segments(18, 10, 6))
        s.use("fixed", GOLD), s.pole(w - Y * .13, w + Y * .13, .24, .24, "bronze", 8)
        if s.detail == 0:
            for i in range(8):
                e = vec(math.cos(i * math.pi / 8) * .74, 0, math.sin(i * math.pi / 8) * .74)
                s.use("fixed", shade_of(tint, .8)), s.bar(w - Y * .12 - e, w - Y * .12 + e, .06, .05, "stone")


def umbrella(s, x, y, z, r=1.4, tiers=3, tint=GOLD):
    s.use("fixed", tint), s.pole(vec(x, y, z), vec(x, y, z + tiers * r * .72 + .5), .13, .09, "bronze", 6)
    for i in range(tiers):
        q = r * (1 - .26 * i)
        s.lathe(vec(x, y, z + (i + .72) * r * .72), [(q, 0), (q * .96, .10), (q * .5, .26), (.08, .34)], "bronze", s.segments(16, 10, 6)), s.lathe(vec(x, y, z + (i + .72) * r * .72), [(.06, .02), (q, 0)], "bronze", s.segments(16, 10, 6))


def stupa(s, x, y, r, z=0.0, tint=WHITE, drum=.35, rise=.86, tiers=3, garland=True):
    """A dome of bricks over relics, a small railing on top and umbrellas."""
    k = s.segments(36, 20, 11) if r > 4 else s.segments(18, 11, 7)
    with s.here(x, y, z):
        s.use("fixed", shade_of(tint, .96)), s.lathe(vec(0, 0, 0), [(r * 1.12, -.6), (r * 1.12, r * drum * .8), (r * 1.17, r * drum * .84), (r * 1.17, r * drum), (r * .98, r * drum + .02)], "ashlar_fine" if r > 4 else "plaster", k)
        dome = [(r * math.cos(a) ** .86, r * drum + r * rise * math.sin(a) ** .96) for a in (0, .22, .45, .68, .9, 1.1, 1.28)]
        s.use("fixed", tint), s.lathe(vec(0, 0, 0), dome + [(.01, dome[-1][1] + .02 * r)], "plaster", k)
        if garland and s.detail < 2:
            s.use("fixed", (.74, .34, .18))
            for a, b in ((.0, .10), (.42, .06)):
                q = r * math.cos(a) ** .86
                s.lathe(vec(0, 0, r * drum + r * rise * math.sin(a) ** .96), [(q * 1.012, 0), (q * 1.012, r * b)], "lotus", k)
        top = dome[-1][1]
        w = r * .26
        s.use("fixed", SAND), s.block(-w * .55, w * .55, -w * .55, w * .55, top - .3, top + w * .5, "stone")
        vedika(s, [(-w, -w), (w, -w), (w, w), (-w, w)], w * .95 if w > .6 else .6, SAND, "stone", 1.0, top - .1, True) if r > 2.4 else s.block(-w, w, -w, w, top - .1, top + w * .6, "stone")
        umbrella(s, 0, 0, top + w * .5, r * .22 if r > 4 else r * .34, tiers)


def round_hut(s, st, r, high, rise, x=0.0, y=0.0, turn=0.0, kind=None, tint=None, door_=True):
    """A round shrine with a dome of thatch on posts."""
    k = s.segments(20, 12, 7)
    with s.here(x, y, 0, turn):
        s.use("fixed", st.base_tint), s.lathe(vec(0, 0, 0), [(r + .25, -1), (r + .25, .7), (r, .75)], st.base, k)
        s.use("fixed", st.wall_tint), s.lathe(vec(0, 0, 0), [(r, .7), (r, high)], st.wall if st.wall == "plaster" else "planks", k)
        s.use("fixed", st.frieze_paint), s.lathe(vec(0, 0, 0), [(r + .03, high - .8), (r + .03, high - .2)], st.frieze, k)
        s.use("fixed", tint or st.roof_tint), s.cone_roof(vec(0, 0, 0), r, high, rise, kind or st.roof, .8, k, .5, .52, .0, st.wood)
        s.use("fixed", GOLD), s.lathe(vec(0, 0, high + rise + .3), [(.4, -.3), (.5, .1), (.3, .45), (.14, .6), (.24, .8), (.02, 1.5)], "bronze", 9)
        if door_:
            chaitya(s, st, 2.0, 3.3, 0, -r - .02, .1, 0, bars=0, rail=False)
        if s.detail < 2:
            for i in range(8):
                a = 2 * math.pi * (i + .5) / 8
                p = vec(math.sin(a) * (r + .1), -math.cos(a) * (r + .1), 0)
                s.use("fixed", st.wood), s.pole(p + Z * .7, p + Z * high, .13, .12, "wood", 6)


def hall(s, st, x0, x1, y0, y1, high, rise, z=0.0, axis="y", kind=None, tint=None, S=(), E=(), N=(), W=(), over=.7, gable=1.0, timber=True, base=None, fronts=(True, True), dormers=0, skip="", emblem=None, frieze=True, tips=True):
    """Walls with posts of teak under a barrel roof. Gives the height of the eaves."""
    mass(s, st, x0, x1, y0, y1, high, z, roof=None, S=S, E=E, N=N, W=W, skip=skip, base=base)
    keep = "".join(q for q in "SENW" if q not in skip)
    e = z + high
    if timber and s.detail < 2:
        holes = {k: [(o["c"], o["w"] / 2 + .35) for o in v] for k, v in (("S", S), ("E", E), ("N", N), ("W", W))}
        for side, (a, b) in g.rim(x0, x1, y0, y1).items():
            if side in skip:
                continue
            a, b = vec(*a, 0), vec(*b, 0)
            long = float(((b - a) ** 2).sum()) ** .5
            d = (b - a) / long
            o = vec(d[1], -d[0], 0) * .10
            m = max(1, round(long / 2.4))
            s.use("fixed", st.wood)
            for i in range(m + 1):
                c = min(max(long * i / m, .16), long - .16)
                if any(abs(c - (long / 2 + (q if side in "SE" else -q))) < w for q, w in holes[side]):
                    continue
                s.bar(a + d * c + o + Z * (z + (st.base_high if z == 0 and base is not False else .02)), a + d * c + o + Z * e, .30, .16, "wood", up=o)
    if frieze:
        band(s, x0, x1, y0, y1, e - .85, .62, st.frieze, st.frieze_paint, .12, keep)
    s.use("fixed", st.wood)
    for side, (a, b) in g.rim(x0 - .12, x1 + .12, y0 - .12, y1 + .12).items():
        if side in keep:
            s.bar(vec(*a, e - .08), vec(*b, e - .08), .30, .26, "wood", up=Z)
    barrel(s, st, x0, x1, y0, y1, e, rise, axis, kind, tint, fronts, over, gable, tips, emblem, dormers)
    return e


def terrace(s, st, x0, x1, y0, y1, z, rail=True, cloth=True):
    """A flat roof with a rail and an awning."""
    if rail:
        vedika(s, [(x0 + .2, y0 + .2), (x1 - .2, y0 + .2), (x1 - .2, y1 - .2), (x0 + .2, y1 - .2)], 1.05, st.wood, "wood", .7, z, True)
    if cloth:
        n.shade_roof(s, x0 + .8, x1 - .8, y0 + .8, y1 - .8, z, 2.6, cloth=cloth if cloth is not True else "player")


def tank(s, x, y, w, d, tint=SAND, z=0.0):
    """A pond with steps and lotus."""
    with s.here(x, y, z):
        s.use("fixed", shade_of(tint, .96))
        for i in range(3):
            q = .45 * i
            for a0, a1, b0, b1 in ((-w / 2 + q, w / 2 - q, -d / 2 + q, -d / 2 + q + .5), (-w / 2 + q, w / 2 - q, d / 2 - q - .5, d / 2 - q), (-w / 2 + q, -w / 2 + q + .5, -d / 2 + q, d / 2 - q), (w / 2 - q - .5, w / 2 - q, -d / 2 + q, d / 2 - q)):
                s.block(a0, a1, b0, b1, -.6, .50 - .13 * i, "stone")
        with s.here(0, 0, .05): t.pool(s, w - 2.6, d - 2.6, tint, (.16, .40, .36), .1, .12)


def banyan(s, x, y, high=9.0, r=4.0, z=0.0):
    """A sacred fig: a trunk of many stems with a rail around it."""
    with s.here(x, y, z):
        s.use("fixed", (.52, .44, .35))
        for i in range(7 if s.detail == 0 else 4 if s.detail == 1 else 2):
            a = s.chance(0, 6.3)
            q = s.chance(.1, .5)
            d = vec(math.cos(a), math.sin(a), 0)
            s.sweep([d * q * 1.8 - Z * .3, d * q + Z * high * .28, d * q * 2.4 + Z * high * .5, d * r * .55 + Z * high * .72], [.46, .30, .24, .10], "bark", s.segments(7, 5, 4))
        for i in range(13 if s.detail == 0 else 8 if s.detail == 1 else 4):
            a, q = i * 2.4, r * .78 * math.sqrt((i + .5) / (13 if s.detail == 0 else 8 if s.detail == 1 else 4))
            s.use("fixed", (.30, .46, .16)), s.bush(vec(math.cos(a) * q, math.sin(a) * q, high * .80 - q * .30 + s.chance(-.4, .6)), vec(r * .36, r * .36, r * .24), 64 if s.detail == 0 else 26 if s.detail == 1 else 12, .0, size=.34 if s.detail == 0 else .55 if s.detail == 1 else .8, greens=((.24, .42, .14), (.30, .50, .17), (.40, .56, .20)))


# Houses: eleven units wide only ------------------------------------------------------------------------------------------------------------------------------------------------------------

def house_barrel(s, st, variant=0, kind=None, tint=None):
    """One storey and a loft under a barrel roof, a porch in front."""
    floor(s, -5.3, 5.3, -5.3, 5.3, "earth", (.80, .64, .45))
    m = -1 if variant % 2 else 1
    first = mass(s, st, -4.0, 4.0, -1.8, 4.8, 4.2, roof=None, S=[door(st, 0, 1.9, 3.3), pane(st, -2.6), pane(st, 2.6)], N=panes(st, 2, 4), E=panes(st, 2, 3), W=panes(st, 2, 3))
    band(s, -4.0, 4.0, -1.8, 4.8, 3.5, .6, "elephants", st.frieze_paint, .06)
    s.use("fixed", st.wood), s.block(-4.4, 4.4, -2.2, 5.2, 4.1, 4.36, "planks", "TBNESW")
    hall(s, st.but(wall="planks", wall_tint=shade_of(st.wood, 1.35)), -3.7, 3.7, -1.5, 4.5, 1.7, 3.5, 4.36, "y", kind, tint, base=False, frieze=False, emblem=st.emblem, dormers=1, W=[pane(st, 0, .3, .9, 1.0)], E=[pane(st, 0, .3, .9, 1.0)])
    veranda(s, st, -4.2, 4.2, -4.0, -1.8, .3, 2.8, 5, kind=kind, tint=tint, gap=(-1.0, 1.0))
    s.use("fixed", st.base_tint), s.block(-4.3, 4.3, -4.1, -1.7, -.6, .3, st.base, cap_strip="paving"), s.use("fixed", st.stone), s.steps(-1.0, 1.0, -4.8, -4.1, 0, .3, "S", "stone")
    if s.detail < 2:
        with s.at(3.2 * m, -2.8, 0, .3, .9): t.vases(s, 3, .9, .4, tints=(t.TERRA, (.72, .40, .24), t.OCHRE))
        with s.at(-3.2 * m, -2.7, 0, .3, .9): t.basket(s, content="fruit")
        with s.at(4.6 * m, -4.4, 0, .1): t.pot(s, .9, blossom=.7)
        greenery(s, -4.8 * m, -3.8, 1.2, 26, .5), greenery(s, 4.8 * m, 2.0, 1.2, 26, .4), greenery(s, -4.5 * m, 4.6, 1.3, 26, .3)
    colours(s, st, 3.7 * m, 4.2, 6.4, 5.6, (2.4, 1.5), garrison=(-3.7 * m, 4.2, 6.4, 5.4))


def house_storeys(s, st, variant=0):
    """A town house of three storeys, each a bit smaller, with galleries of carved wood."""
    floor(s, -5.3, 5.3, -5.3, 5.3, *st.floor)
    m = -1 if variant % 2 else 1
    one = mass(s, st, -4.4, 4.4, -2.6, 4.8, 4.1, roof=None, S=[door(st, 0, 2.0, 3.3), pane(st, -2.9), pane(st, 2.9)], N=panes(st, 3, 6), E=panes(st, 2, 4), W=panes(st, 2, 4))
    band(s, -4.4, 4.4, -2.6, 4.8, 3.4, .6, "lotus", st.frieze_paint, .06)
    s.use("fixed", st.wood), s.block(-4.9, 4.9, -3.9, 5.1, 4.05, 4.3, "planks", "TBNESW")
    posts(s, st, -4.6, 4.6, -3.6, .1, 4.05, 4, .18)
    up = st.but(wall="planks", wall_tint=(.62, .38, .23))
    mass(s, up, -3.8, 3.8, -2.0, 4.4, 3.7, 4.3, roof=None, base=False, S=[door(st, 0, 1.6, 2.9, .05, steps=0), pane(st, -2.3, 1.0), pane(st, 2.3, 1.0)], N=panes(st, 3, 5, 1.0), E=panes(st, 2, 3.4, 1.0), W=panes(st, 2, 3.4, 1.0))
    vedika(s, [(-4.7, 4.9), (-4.7, -3.6), (4.7, -3.6), (4.7, 4.9)], 1.1, st.wood, "wood", .6, 4.3)
    posts(s, st, -4.6, 4.6, -3.6, 4.3, 7.7, 4, .15, base=False)
    s.use("fixed", RED_ROOF[1]), s.shed_roof(-4.7, 4.7, -3.8, -1.9, 7.7, 8.5, "S", "shingles", .4, st.wood)
    s.use("fixed", st.wood), s.block(-4.0, 4.0, -2.1, 4.6, 7.95, 8.15, "planks", "TBNESW")
    hall(s, st, -2.8, 2.8, -1.2, 3.9, 2.4, 2.9, 8.1, "y", "shingles", RED_ROOF[1], base=False, frieze=False, S=[], W=[pane(st, 0, .8, 1.0, 1.1)], E=[pane(st, 0, .8, 1.0, 1.1)], emblem=st.emblem, dormers=1)
    if s.detail < 2:
        with s.at(-3.4 * m, -3.6, 0, .1): t.rug(s, 1.0, 1.1, (.64, .20, .15))
        with s.at(3.6 * m, -4.4, 0, .1): t.vases(s, 4, 1.2, .4)
        with s.at(-4.4 * m, -4.6, 0, .1): t.pot(s, .9, blossom=.7)
        greenery(s, 4.9 * m, 1.0, 1.2, 26, .5), greenery(s, -4.9 * m, 2.6, 1.3, 26, .4)
    drape(s, -2.3, -3.75, 4.0, w=1.0, h=2.0, emblem=st.emblem), drape(s, 2.3, -3.75, 4.0, w=1.0, h=2.0, emblem=st.more["second"])
    colours(s, st, 4.4 * m, 4.6, 5.0, 7.6, (2.4, 1.5), garrison=(-4.4 * m, 4.6, 5.0, 7.0))


def house_round(s, st, variant=0):
    """A round hut with a domed roof beside a small barrel hall, a yard with a fence."""
    floor(s, -5.3, 5.3, -5.3, 5.3, "earth", (.80, .62, .42), ragged=.8)
    m = -1 if variant % 2 else 1
    round_hut(s, st, 2.6, 3.7, 3.6, -2.2 * m, 1.9, 0)
    a, b = sorted((.7 * m, 5.0 * m))
    hall(s, st, a, b, .2, 4.9, 3.8, 2.6, S=[door(st, 0, 1.7, 3.1)], N=[pane(st, 0)], **{"E" if m > 0 else "W": [pane(st, 0)]}, emblem=None)
    with s.here(): t.fence(s, vec(-5.0, -4.9, 0), vec(-1.2, -4.9, 0), 1.2, st.wood, 2, wicker=True), t.fence(s, vec(1.4, -4.9, 0), vec(5.0, -4.9, 0), 1.2, st.wood, 2, wicker=True), t.fence(s, vec(5.0, -4.9, 0), vec(5.0, .2, 0), 1.2, st.wood, 2, wicker=True), t.fence(s, vec(-5.0, .4, 0), vec(-5.0, -4.9, 0), 1.2, st.wood, 2, wicker=True)
    if s.detail < 2:
        with s.at(3.2 * m, -3.4, 0, .1): t.garden(s, 1.4, .9, 3, blossom=.4)
        with s.at(-3.4 * m, -3.4, 0, .1, .9): t.oven(s, .7, (.78, .52, .34))
        with s.at(.2 * m, -1.0, 0, .1): t.vases(s, 3, 1.0, .4)
        with s.at(2.0 * m, -1.2, 0, .1): t.basket(s, content="apples")
        greenery(s, 4.8 * m, -1.0, 1.3, 26, .5), greenery(s, -4.8 * m, -.6, 1.2, 26, .5)
    palm(s, 4.4 * m, -4.2, 7.4)
    colours(s, st, .2 * m, 4.6, .1, 9.4, (2.4, 1.5), garrison=(-4.8 * m, 4.6, .1, 8.6))


def house_court(s, st, variant=0):
    """A house in the shape of an angle around a little court, with a flat roof under a cloth."""
    floor(s, -5.3, 5.3, -5.3, 5.3, *st.floor)
    m = -1 if variant % 2 else 1
    flat = mass(s, st, -5.0, 5.0, .4, 4.9, 4.4, roof="flat", parapet=.25, merlon=False, S=[door(st, 1.6 * m, 1.8, 3.2)], N=panes(st, 3, 7), E=[pane(st, 0)], W=[pane(st, 0)])
    band(s, -5.0, 5.0, .4, 4.9, 3.5, .65, st.frieze, st.frieze_paint, .06)
    a, b = sorted((-5.0 * m, -1.2 * m))
    hall(s, st, a, b, -4.9, 1.6, 4.4, 2.5, S=[pane(st, 0)], **{"E" if m > 0 else "W": [door(st, -1.4, 1.6, 3.0)], "W" if m > 0 else "E": panes(st, 2, 3)}, skip="N", fronts=(True, True), emblem=st.emblem)
    c, d = sorted((-.6 * m, 4.9 * m))
    terrace(s, st, c, d, .5, 4.8, flat, cloth="player")
    if s.detail < 2:
        with s.at(2.0 * m, 3.4, 0, flat, .8): t.rug(s, 1.4, 1.8, (.62, .20, .15))
        with s.at(3.6 * m, 1.6, 0, flat, .8): t.vases(s, 3, 1.0, .3)
    with s.at(2.2 * m, -2.4, 0, .05): t.pool(s, 1.3, .9, st.stone, rim=.18, high=.35)
    vedika(s, [(2.9 * m, -5.0), (5.0 * m, -5.0), (5.0 * m, .3)], 1.3, st.wood, "wood", .8)
    if s.detail < 2:
        with s.at(4.2 * m, -1.2, 0, .1): t.pot(s, 1.0, blossom=.8)
        with s.at(.0, -4.4, 0, .1): t.pot(s, .9, blossom=.7)
        with s.at(4.0 * m, -4.0, 0, .1): t.garden(s, .9, .8, 2, blossom=.6)
        greenery(s, 5.0 * m, 3.0, 1.3, 26, .5), greenery(s, -5.1 * m, -1, 1.2, 26, .4)
    colours(s, st, 4.6 * m, 4.5, flat, 6.2, (2.4, 1.5), garrison=(-.2 * m, 4.5, flat, 6.0))


# Work -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def storehouse(s, st):
    """A granary on pillars and an open shed."""
    floor(s, -7.4, 7.4, -7.4, 7.4, "earth", (.80, .64, .45))
    for x in (-6.0, -3.4, -.8):
        for y in (-1.2, 2.4, 6.0):
            s.use("fixed", st.stone), s.lathe(vec(x, y, 0), [(.42, -.5), (.32, .7), (.62, .9), (.62, 1.1), (.3, 1.15)], "stone", s.segments(8, 6, 4))
    s.use("fixed", st.wood), s.block(-7.0, .2, -2.0, 6.8, 1.15, 1.5, "wood", "TBNESW")
    hall(s, WOODEN, -6.7, -.1, -1.7, 6.5, 3.6, 3.5, 1.5, "y", S=[door(st, 0, 2.0, 3.0, .02, steps=0)], N=[pane(st, 0, 1.2)], W=panes(st, 3, 5, 1.4), E=panes(st, 3, 5, 1.4), base=False, emblem=st.emblem)
    s.use("fixed", st.wood), s.steps(-4.6, -2.2, -3.9, -2.0, 0, 1.5, "S", "planks")
    posts(s, st, 1.6, 6.8, -5.8, .1, 3.6, 3, .2), posts(s, st, 1.6, 6.8, 5.8, .1, 3.6, 3, .2), posts(s, st, 1.6, 6.8, 0, .1, 3.6, 3, .2)
    barrel(s, st, 1.4, 7.0, -6.0, 6.0, 3.7, 2.6, "y", fronts=(False, False), wall="wicker")
    if s.detail < 2:
        with s.at(4.2, 4.0, 0, .1): t.logs(s, 9, 2.4, .26)
        with s.at(4.2, 1.6, 0, .1): t.timber(s, 14, 2.4)
        with s.at(3.0, -2.4, 0, .1): t.blocks(s, 8, .8, st.stone)
        with s.at(5.4, -2.6, 10, .1): t.ingots(s, 14)
        with s.at(4.6, -5.0, 0, .1): t.sacks(s, 6)
        with s.at(-5.8, -4.4, 0, .1): t.vases(s, 6, 1.8, .7)
        with s.at(-.4, -4.6, 20, .1): t.crate(s, content="fruit")
        with s.at(.8, -6.4, 60, .1): t.cart(s, st.wood, load="sacks")
        greenery(s, -7.2, 1, 1.3, 26, .4), greenery(s, 7.2, 3, 1.2, 26, .4)
    colours(s, st, .8, 6.4, .1, 11.0, (2.6, 1.6), garrison=(-7.1, 6.6, .1, 10.4))


def farmstead(s, st):
    """A barn with a barrel roof, a hayloft and a cow's place; narrow and deep."""
    floor(s, -5.9, 5.9, -7.9, 7.9, "earth", (.76, .60, .40), ragged=.7)
    hall(s, st, -5.4, 1.4, -1.0, 7.4, 4.2, 3.7, S=[dict(gate(st, 0, 2.8, 3.5), frame="wood"), pane(st, -2.6)], N=[pane(st, 0)], W=panes(st, 3, 6), E=[door(st, 1.6, 1.7, 3.1), pane(st, -1.6)], emblem=st.emblem, dormers=2)
    posts(s, st, 2.6, 5.5, 1.0, .1, 3.0, 2, .17), posts(s, st, 2.6, 5.5, 6.8, .1, 3.0, 2, .17)
    s.use("fixed", st.roof_tint), s.shed_roof(1.5, 5.7, .8, 7.0, 3.1, 4.2, "E", "thatch", .4, st.wood)
    if s.detail < 2:
        with s.at(4.2, 4.6, 90, .1): t.hay(s, 1.6, 1.0, .8)
        with s.at(4.4, 2.2, 90, .1): t.trough(s, 1.7, .7, .5, st.stone)
        with s.at(-4.0, -3.2, 0, .1): t.haystack(s, 1.1, 2.3)
        with s.at(3.4, -3.2, 0, .1): t.garden(s, 2.4, 1.9, 5, blossom=.08)
        with s.at(-.6, -4.4, 50, .1): t.cart(s, st.wood, load="grain")
        with s.at(2.0, -.4, 0, .1): t.vases(s, 4, 1.0, .5)
        with s.at(-2.6, -6.2, 0, .1): t.basket(s, content="fruit")
        with s.at(4.4, -6.4, 0, .1): t.sacks(s, 4)
        greenery(s, -5.6, -5.6, 1.3, 28, .5), greenery(s, 5.6, -.4, 1.2, 26, .4)
    with s.here(): t.fence(s, vec(-5.6, -7.6, 0), vec(-1.2, -7.6, 0), 1.3, st.wood, 2), t.fence(s, vec(1.4, -7.6, 0), vec(5.6, -7.6, 0), 1.3, st.wood, 2)
    palm(s, -5.0, -6.4, 7.8)
    colours(s, st, 5.4, 7.2, .1, 10.2, (2.6, 1.6), garrison=(1.8, 7.4, .1, 9.8))


def corral(s, st):
    x, y = 7.8, 8.3
    floor(s, -x, x, -y, y, "earth", (.72, .56, .37), ragged=.6)
    pts = [(1.8, -y + .4), (x - .3, -y + .4), (x - .3, y - .3), (-x + .3, y - .3), (-x + .3, -y + .4), (-1.8, -y + .4)]
    for a, b in zip(pts, pts[1:]):
        t.fence(s, vec(*a, 0), vec(*b, 0), 1.8, st.wood, 3, 1.6)
    for k in (-1.8, 1.8):
        s.use("fixed", st.wood), s.pole(vec(k, -y + .4, -.5), vec(k, -y + .4, 4.0), .24, .20, "bark", 7)
    s.use("fixed", st.wood), s.bar(vec(-2.8, -y + .4, 3.9), vec(2.8, -y + .4, 3.9), .3, .3)
    small(s, st, 0, -y + .1, 4.0, 0, 1.8, deep=1.0)
    posts(s, st, -7.0, 1.6, 1.8, .1, 2.8, 4, .17), posts(s, st, -7.0, 1.6, 7.4, .1, 2.8, 4, .17)
    barrel(s, st, -7.2, 1.8, 1.6, 7.6, 2.9, 2.6, "x", fronts=(False, False), wall="wicker")
    hall(s, st, 2.8, 7.2, 2.6, 7.6, 3.6, 2.5, S=[door(st, 0, 1.7, 3.0)], E=[pane(st, 0)], emblem=st.emblem)
    if s.detail < 2:
        for a in (-5.8, -3.0, -.2):
            with s.at(a, 6.0, 0, .1): t.hay(s, 1.3, .8, .7)
        with s.at(-2.6, -.8, 0, .1): t.trough(s, 2.4, .7, .5, st.stone)
        with s.at(5.4, -2.4, 0, .1): t.haystack(s, 1.1, 2.3)
        with s.at(-5.6, -5.0, 0, .1): t.hay(s, 1.2, .9, .6)
        with s.at(3.4, 1.4, 0, .1): t.vases(s, 3, .9, .3)
        greenery(s, x - .2, 0, 1.2), greenery(s, -x + .2, -3, 1.2, 26, .4)
    drape(s, 0, -y + .22, 3.7, w=1.2, h=1.7, emblem=st.emblem)
    colours(s, st, -2.8, -y + .4, 3.9, 3.8, (2.4, 1.5), garrison=(2.8, -y + .4, 3.9, 3.8))


def forge(s, st):
    floor(s, -10.6, 10.6, -10.6, 10.6, *st.floor)
    hall(s, st, -10.2, .4, 3.0, 10.2, 4.8, 3.6, axis="x", S=[door(st, 2.6, 1.9, 3.4), pane(st, -.4), pane(st, -3.4)], N=panes(st, 4, 8), W=[pane(st, 0)], emblem=st.emblem, dormers=3, kind="shingles", tint=RED_ROOF[1])
    posts(s, st, -9.6, .0, -6.2, .1, 4.4, 4, .24), posts(s, st, -9.6, .0, -1.4, .1, 4.4, 4, .24)
    barrel(s, st, -9.9, .3, -6.5, 2.4, 4.5, 3.0, "x", "shingles", RED_ROOF[1], (True, True), wall="planks")
    for x in (-7.2, -2.4):
        with s.at(x, .8, 0, .1): t.hearth(s, 2.0, 1.6, .9, BRICK, 8.6, "brick")
    for i, (x, y) in enumerate(((3.6, 4.4), (6.6, 6.0), (8.6, 2.6))):       # the towers where iron grows out of ore
        with s.here(x, y, .1):
            s.use("fixed", (.74, .46, .30)), s.lathe(vec(0, 0, 0), [(1.3, -.4), (1.15, 1.4), (.72, 3.0), (.5, 3.4), (.38, 3.3)], "daub", s.segments(14, 8, 5))
            with s.here(0, 0, 2.9): t.embers(s, .5)
            s.use("fixed", (.12, .08, .06)), s.block(-.36, .36, -1.34, -1.0, .1, .9, "dark")
            with s.here(0, -1.36, .12): t.embers(s, .3)
    if s.detail < 2:
        for x, y, a in ((-6.6, -3.0, 20), (-2.4, -3.2, -15), (2.6, -3.4, 60)):
            with s.at(x, y, a, .1): t.anvil(s)
        with s.at(-9.0, -.4, 90, .1): t.bellows(s)
        with s.at(4.0, -.2, 0, .1): t.grindstone(s)
        with s.at(9.2, -4.4, -90, .1): t.spear_rack(s, 2.8, 9, 3, (40, 41, 36))
        for y in (-7.4, -8.8):
            with s.at(5.6 + (y + 8) * .6, y, -40, .1): t.armour_stand(s)
        with s.at(1.6, -8.6, 10, .1): t.ingots(s, 16)
        with s.at(-8.4, -8.8, 0, .1): t.trough(s, 1.9, .7, .6, st.stone)
        with s.at(-3.6, -8.8, 12, .1): t.firewood(s, 2.4, 6)
        with s.at(6.4, .8, 0, .1): t.boulders(s, 7, .4, 1.0, (.50, .34, .26))
        with s.at(8.8, 9.0, 0, .1): t.vases(s, 5, 1.4, .6)
        greenery(s, 10.4, 6, 1.4, 28, .5), greenery(s, -10.5, -2, 1.3, 28, .4)
    palm(s, 9.4, -9.2, 8.6)
    drape(s, -9.4, 2.7, 4.4, w=1.1, h=2.8, emblem=st.emblem)
    colours(s, st, 1.2, 9.6, .1, 11.6, (3.0, 1.8), garrison=(-10.2, 2.4, .1, 11.0))


def market(s, st):
    """A bazaar around a tank: shops under galleries, a drum pavilion, heaps of spice."""
    x = 15.8
    floor(s, -x, x, -x, x, *st.floor)
    shop = lambda c: dict(door(st, c, 2.5, 3.2), look=("dark", 0), steps=0, frame="wood")
    hall(s, st, -9.0, 9.0, 8.6, x - .5, 4.8, 3.7, axis="x", S=[shop(c) for c in (-7.2, -3.6, 0, 3.6, 7.2)], N=panes(st, 6, 15), E=[], W=[], kind="shingles", tint=RED_ROOF[1], dormers=5, emblem=st.emblem)
    veranda(s, st, -9.2, 9.2, 5.8, 8.6, .05, 3.2, 7, kind="shingles", tint=RED_ROOF[1], rail=False)
    for k in (-1, 1):
        a, b = sorted((k * (x - .5), k * 9.8))
        side = "E" if k < 0 else "W"
        hall(s, (ROSE, LIME)[k > 0], a, b, -8.6, 12.2, 4.4, 3.3, S=[pane(st, 0)], **{side: [shop(c) for c in (-7.4, -3.7, 0, 3.7, 7.4)], "W" if k < 0 else "E": panes(st, 6, 17)}, emblem=st.emblem, dormers=4)
        for i, c in enumerate((-7.4, -3.7, 0, 3.7, 7.4)):
            yy = 1.8 + (c if k < 0 else -c)
            tint = "player" if i % 2 == 0 else (.90, .62, .22)
            with s.here(k * 9.8, yy, 0, 90 if k < 0 else -90):
                s.use("fixed", st.wood)
                for q in (-1.5, 1.5):
                    s.pole(vec(q, -2.0, .1), vec(q, -2.0, 2.7), .08, .07, "wood", 5)
                n.shade_roof(s, -1.6, 1.6, -2.1, -.1, 0, 2.9, cloth=tint, lean=.5)
                if s.detail < 2:
                    with s.at(-.7, -1.2, 0, .1, .9): (t.sacks, t.vases, t.sacks, t.vases, t.sacks)[i](s, 4)
                    with s.at(.9, -1.3, 0, .1, .9): t.basket(s, content=("fruit", "apples", "grain", "olives", "figs")[i])
        s.flag(vec(k * 8.4, -x + 1.2, 0), 10.4, (1.9, 4.6), 0, hang=True, emblem=st.emblem, r=.12)
        palm(s, k * 7.2, -9.4, 9.4), banyan(s, k * 12.6, -12.4, 8.6, 3.0)
        vedika(s, [(k * 9.8, -14.8), (k * 15.4, -14.8), (k * 15.4, -10.2)] if k > 0 else [(-15.4, -10.2), (-15.4, -14.8), (-9.8, -14.8)], 1.4, SAND)
    tank(s, 0, -1.0, 7.6, 5.6)
    torana(s, 4.0, 6.4, WOODEN.wall_tint, "wood", 0, 0, -14.4)
    goods = [("fruit", "figs", "grain", "oranges"), ("grain", "olives", "oranges", "figs"), ("grain", "fruit", "figs", "apples")]
    for i, (a, b, r, cloth) in enumerate(((-4.4, -9.6, 6, "player"), (4.6, -9.4, -8, (.90, .62, .22)), (0, 4.0, 0, "player"))):
        with s.at(a, b, r, .1, 1.05): t.stall(s, 3.0, 2.0, 2.7, cloth, goods=goods[i], wood=st.wood)
    if s.detail < 2:
        for i, (a, b, c) in enumerate(((-2.4, -6.0, (.86, .48, .12)), (-1.0, -6.4, (.74, .16, .10)), (.4, -6.2, (.92, .72, .20)), (1.8, -6.0, (.42, .30, .16)))):
            s.use("fixed", (.58, .42, .26)), s.lathe(vec(a, b, .1), [(.72, 0), (.80, .28), (.74, .3)], "wicker", 10), s.use("fixed", c), s.lathe(vec(a, b, .3), [(.72, 0), (.3, .55), (.02, .72)], "grain", 10)
        for a, b, c in ((-5.8, -4.6, (.64, .18, .15)), (5.8, -4.8, (.16, .36, .44))):
            with s.at(a, b, 80, .1): t.rug(s, 1.3, 2.0, c)
        with s.at(5.8, 3.4, 0, .1): t.vases(s, 6, 1.8, .7)
        with s.at(-5.8, 3.4, 0, .1): t.bale(s, tint=(.80, .42, .18)), t.bale(s, 1.0, .7, 1.2, "player")
        with s.at(-6.4, -12.6, 40, .1): t.cart(s, st.wood, load="sacks")
        greenery(s, x, 13, 1.5, 30, .5), greenery(s, -x, 13.4, 1.5, 30, .5)
    colours(s, st, -9.2, 14.8, .1, 12.6, (3.2, 1.9), garrison=(9.2, 14.8, .1, 12.0))


# Soldiers -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def gatehouse(s, st, y, w=3.4, high=6.4, wide=2.8, kind="shingles", tint=RED_ROOF[1]):
    """Two brick piers with a barrel roof over the passage; it looks to the front."""
    for k in (-1, 1):
        a, b = sorted((k * w / 2, k * (w / 2 + wide)))
        mass(s, st.but(wall="brick", wall_tint=st.fort_tint), a, b, y, y + 2.8, high, roof=None, S=[dict(c=0, z=3.2, w=.8, h=1.2, look=("windows", 3), frame="wood", sill=False)])
        band(s, a, b, y, y + 2.8, high - .9, .7, "elephants", st.frieze_paint, .06)
        with s.here((a + b) / 2, y - 1.1, .1): t.pedestal(s, 1.5, 1.9, .9, SAND)
        with s.here((a + b) / 2, y - 1.1, 1.0), s.rougher(): t.animal(s, "elephant_asian", .24, SAND, "stone")
    s.use("fixed", st.wood), s.block(-w / 2 - wide - .3, w / 2 + wide + .3, y - .3, y + 3.1, high, high + .3, "planks", "TBNESW")
    hall(s, WOODEN, -w / 2 - wide + .3, w / 2 + wide - .3, y + .1, y + 2.7, 1.5, 2.2, high + .3, "x", kind, tint, base=False, frieze=False, S=[pane(st, c, .25, .9, .95) for c in (-2.6, 0, 2.6)], N=[pane(st, c, .25, .9, .95) for c in (-2.6, 0, 2.6)], gable=.6, over=.5)
    drape(s, 0, y - .32, high + .1, w=1.8, h=2.0, emblem=st.emblem)


def barracks(s, st):
    """Quarters around a yard for drill."""
    x, y = 11.8, 12.8
    floor(s, -x, x, -y, y, "earth", (.80, .64, .45))
    hall(s, st, -11.4, 11.4, 5.4, 12.4, 5.0, 3.7, axis="x", S=[door(st, 0, 2.2, 3.6)] + [door(st, c, 1.7, 3.2) for c in (-8, 8)] + [pane(st, c) for c in (-5.4, -2.8, 2.8, 5.4)], N=panes(st, 7, 19), kind="shingles", tint=RED_ROOF[1], dormers=5, emblem=st.emblem)
    veranda(s, st, -7.0, 7.0, 2.8, 5.4, .1, 3.0, 7, kind="shingles", tint=RED_ROOF[1], gap=(-1.6, 1.6))
    for k in (-1, 1):
        a, b = sorted((k * 11.4, k * 6.6))
        hall(s, WOODEN, a, b, -9.0, 5.0, 4.0, 2.9, S=[pane(st, 0)], **{"E" if k < 0 else "W": [door(st, c, 1.7, 3.1) for c in (-4.4, 0, 4.4)], "W" if k < 0 else "E": panes(st, 5, 11)}, emblem=st.emblem, dormers=2)
        t.palisade(s, vec(*((-11.4, -12.0) if k < 0 else (4.6, -12.0)), 0), vec(*((-4.6, -12.0) if k < 0 else (11.4, -12.0)), 0), 3.4, .22, st.wood)
        t.palisade(s, vec(k * 11.4, -12.0, 0), vec(k * 11.4, -9.0, 0), 3.4, .22, st.wood)
    gatehouse(s, st, -y + .5)
    if s.detail < 2:
        for a, b in ((-3.6, -4.4), (3.6, -4.4), (-3.6, -.8), (3.6, -.8)):
            with s.at(a, b, 0, .1): t.dummy(s)
        with s.at(-5.6, -7.6, 90, .1): t.spear_rack(s, 2.4, 9, 3, (40, 36, 41))
        with s.at(5.6, -7.6, -90, .1): t.spear_rack(s, 2.4, 9, 3, (36, 40, 41))
        with s.at(0, -2.4, 0, .1): t.brazier(s, 1.4)
        with s.at(-9.4, -10.6, 0, .1): t.vases(s, 4, 1.4, .5)
        with s.at(9.4, -10.6, 0, .1): t.firewood(s, 2.0, 5)
        greenery(s, x, 0, 1.4, 28, .5), greenery(s, -x, 3, 1.4, 28, .5)
    colours(s, st, -11.0, -11.4, 3.2, 7.0, (3.2, 1.9), garrison=(11.0, -11.4, 3.2, 6.6))


def shooting(s, st):
    """The bamboo longbow is drawn with the foot against the ground."""
    floor(s, -12.3, 12.3, -12.3, 12.3, "earth", (.76, .64, .40), ragged=.7)
    for a, b in (((12.0, -7.0), (12.0, 12.0)), ((12.0, 12.0), (-12.0, 12.0)), ((-12.0, 12.0), (-12.0, -7.0))):
        t.palisade(s, vec(*a, 0), vec(*b, 0), 2.6, .16, (.78, .66, .36), False, strip="bamboo")
    hall(s, st, -12.0, -4.6, -12.0, -6.0, 4.6, 3.4, S=[door(st, 1.4, 1.8, 3.3), pane(st, -1.8)], N=[door(st, 0, 1.8, 3.3)], E=[pane(st, 0)], W=[pane(st, 0)], emblem=st.emblem, dormers=1)
    posts(s, st, -3.6, 11.6, -11.4, .1, 3.8, 6, .2), posts(s, st, -3.6, 11.6, -6.8, .1, 3.8, 6, .2)
    barrel(s, st, -3.9, 11.9, -11.7, -6.5, 3.9, 2.9, "x", fronts=(True, False), wall="wicker", dormers=4)
    for x in (-8.4, -2.8, 2.8, 8.4):
        with s.at(x, 9.4, s.chance(-4, 4), .1, 1.1): t.butt(s, .85)
        s.use("fixed", shade_of((.60, .48, .26), 1.0)), s.block(x - 1.9, x + 1.9, 10.4, 11.4, -.5, 2.4, "earth", taper=.3)
    if s.detail < 2:
        for x in (-5.6, 5.6):
            with s.at(x, 6.0, 0, .1): t.dummy(s)
        for x in (-1.6, 3.8, 9.0):
            with s.at(x, -5.2, 0, .1): t.barrel(s, .32, .8, st.wood)
            for i in range(9):
                a, q = s.chance(0, 6.3), s.chance(0, .32)
                s.use("fixed", (.86, .76, .54)), s.bar(vec(x + math.cos(a) * q, -5.2 + math.sin(a) * q, .6), vec(x + math.cos(a) * q * 2, -5.2 + math.sin(a) * q * 2, 2.9), .05, .05)
        with s.at(0, -9.2, 0, .1): t.table(s, 1.8, .9, .8)
        with s.at(5.8, -9.4, 0, .1): t.rug(s, 1.4, 2.2, (.62, .20, .15))
        with s.at(10.6, 1.0, -90, .1): t.bench(s, 2.2)
        with s.at(-10.6, 0, 90, .1): t.spear_rack(s, 2.4, 6, 2, (40, 41))
        greenery(s, 12.2, 8, 1.3, 28, .4), greenery(s, -12.2, 4, 1.3, 28, .4)
    palm(s, -10.6, 8.6, 9.4), palm(s, 11.0, -3.6, 8.6), banyan(s, -9.6, -2.6, 7.2, 2.4)
    colours(s, st, -4.2, -6.4, .1, 11.0, (3.0, 1.8), garrison=(11.6, 11.6, 2.4, 6.4))


def stable(s, st, elephants=False):
    x, y = (15.4, 14.4) if elephants else (12.2, 12.2)
    floor(s, -x, x, -y, y, "earth", (.76, .60, .40))
    wide, tall, storey = (4.2, 6.2, 7.4) if elephants else (2.2, 3.3, 4.4)
    box = lambda c: dict(gate(st, c, wide, tall), frame="wood", deep=.9)
    deep = 7.6 if elephants else 6.0
    count = 4 if elephants else 6
    hall(s, st, -x + .4, x - .4, y - .4 - deep, y - .4, storey, 4.2 if elephants else 3.4, axis="x", S=[box((-1 + 2 * (i + .5) / count) * (x - (6.4 if elephants else 5.2))) for i in range(count)], N=panes(st, 6, 2 * x - 5, storey * .55), kind="shingles", tint=RED_ROOF[1], dormers=4 if elephants else 5, emblem=36 if elephants else 5)
    side, long = (6.6 if elephants else 4.8), 2 * y - .8 - deep - 1.0
    g0 = x - .4 - side
    for k in (-1, 1):
        a, b = sorted((k * (x - .4), k * g0))
        m = 3 if not elephants else 2
        hall(s, WOODEN, a, b, -y + .4, -y + .4 + long, storey - .7, 3.8 if elephants else 2.9, S=[pane(st, 0)], **{"E" if k < 0 else "W": [dict(box((-1 + 2 * (i + .5) / m) * (long / 2 - .3)), h=tall - (.5 if elephants else .2)) for i in range(m)], "W" if k < 0 else "E": panes(st, 4, long - 3, storey * .5)}, emblem=36 if elephants else 5, dormers=2)
        vedika(s, [(k * 3.2, -y + .8), (k * g0, -y + .8)][::k], 1.9, st.wood, "wood", 1.0)
        s.use("fixed", SAND), s.block(k * 3.2 - .8, k * 3.2 + .8, -y + .1, -y + 1.7, -1, 3.2, "ashlar_fine", bevel=.06), band(s, k * 3.2 - .8, k * 3.2 + .8, -y + .1, -y + 1.7, 2.4, .6, "elephants" if elephants else "horses", st.frieze_paint, .04)
        with s.here(k * 3.2, -y + .9, 3.2), s.rougher(): t.animal(s, "elephant_asian" if elephants else "horse", .28 if elephants else .34, SAND, "stone")
    if s.detail < 2:
        with s.at(0, -1.0, 0, .1): t.pool(s, 3.4 if elephants else 2.0, 2.0 if elephants else 1.0, st.stone, rim=.22, high=.4, lilies=False)
        with s.at(-g0 + 2.2, -y + 4.6, 0, .1): t.haystack(s, 1.3, 2.7)
        with s.at(g0 - 2.2, -y + 4.2, 10, .1): t.hay(s, 1.5, 1.0, .9)
        with s.at(2.6, y - deep - 2.0, 0, .1): t.sacks(s, 5)
        with s.at(-2.6, y - deep - 2.0, 0, .1): t.vases(s, 4, 1.2, .4)
        if elephants:
            with s.at(g0 - 2.0, 1.6, 0, .1): t.logs(s, 7, 3.0, .24)
            for i in range(4):
                s.use("fixed", (.40, .60, .22)), s.bush(vec(-g0 + 2.0 + s.chance(-.8, .8), 1.6 + s.chance(-.8, .8), .5), .8, 22, .0)
        greenery(s, x, y * .5, 1.5, 28, .4), greenery(s, -x, 0, 1.5, 28, .5)
    palm(s, g0 - 1.2, y - deep - 2.2, 9.6), palm(s, -g0 + 1.2, y - deep - 2.0, 8.8)
    colours(s, st, -g0 + .8, y - deep - .8, .1, 14.4 if elephants else 11.0, (3.2, 1.9), garrison=(g0 - .8, y - deep - .8, .1, 14.0 if elephants else 10.6))


def arsenal(s, st):
    floor(s, -14.8, 14.8, -14.8, 14.8, "earth", (.78, .63, .44))
    big_gate = lambda c, w=5.0, t_=6.2: dict(gate(st, c, w, t_), frame="wood", deep=.8)
    hall(s, WOODEN, -14.2, -2.6, -3.4, 14.2, 7.4, 6.0, S=[big_gate(0)], W=panes(st, 6, 14, 4.6), N=panes(st, 3, 7, 4.6), E=[door(st, -5.6, 2.0, 3.5), pane(st, -1, 4.6), pane(st, 2.4, 4.6)], kind="shingles", tint=RED_ROOF[1], dormers=4, emblem=st.emblem)
    hall(s, st, -2.0, 14.2, 7.0, 14.2, 4.8, 3.7, axis="x", S=[door(st, -5, 2.0, 3.4), dict(gate(st, 0, 3.2, 3.7), frame="wood"), dict(gate(st, 5, 3.2, 3.7), frame="wood")], N=panes(st, 5, 12), E=[pane(st, 0)], dormers=4)
    posts(s, st, 3.6, 13.6, -.6, .1, 4.2, 4, .23), posts(s, st, 3.6, 13.6, 4.6, .1, 4.2, 4, .23)
    barrel(s, st, 3.3, 13.9, -.9, 4.9, 4.3, 2.9, "x", fronts=(True, True), wall="planks")
    with s.here(-8.4, -9.4, .1, 8): h.engine_frame(s, st)
    with s.at(3.4, -9.4, -90, .1, 1.1): t.crane(s, 6.0, 3.6, st.wood)
    if s.detail < 2:
        with s.at(11.0, -11.6, 4, .1): t.timber(s, 18, 3.6)
        with s.at(11.4, -7.4, -4, .1): t.logs(s, 9, 3.6, .28, peeled=True)
        for i in range(3):
            with s.at(13.4, -3.4 + .8 * i, 72, .1): t.wheel(s, .9)
        with s.at(5.8, 2.6, 0, .1): t.table(s, 2.4, 1.0, .9)
        with s.at(9.6, 2.4, 10, .1): t.anvil(s)
        with s.at(12.4, 3.8, 0, .1): t.spear_rack(s, 2.0, 7, 0)
        with s.at(-2.4, -6.0, 0, .1): t.boulders(s, 7, .3, .7)
        with s.at(7.4, -13.4, 20, .1): t.crate(s)
        with s.at(-13.4, -6.0, 0, .1): t.vases(s, 4, 1.4, .4)
        with s.at(.8, 4.4, 0, .1): t.sacks(s, 6)
        greenery(s, 14.8, 8, 1.6, 30, .5), greenery(s, -14.8, 2, 1.6, 30, .5)
    palm(s, 13.6, -13.6, 9.4), banyan(s, -12.8, -13.0, 7.4, 2.3)
    drape(s, -12.6, -3.6, 6.8, w=1.4, h=3.8, emblem=st.emblem), drape(s, -4.2, -3.6, 6.8, w=1.4, h=3.8, emblem=st.emblem)
    colours(s, st, -1.6, 6.0, .1, 14.0, (3.6, 2.1), garrison=(14.2, 6.0, .1, 12.6))


def tower(s, st, kind="scout"):
    """A brick tower with galleries of wood; the double one has room for soldiers on two decks."""
    floor(s, -4.9, 4.9, -4.9, 4.9, *st.floor)
    slit = lambda c, z, w=.55, a=1.5: dict(c=c, z=z, w=w, h=a, look=("windows", 12), frame="none", deep=.6, sill=False)
    b = st.but(wall="brick", wall_tint=st.fort_tint, base="ashlar", base_tint=SAND)
    if kind == "scout":
        w, high = 3.7, 11.4
        mass(s, b, -w, w, -w, w, high, roof=None, batter=.35, base=("ashlar", SAND, 1.8), S=[door(st, 0, 1.8, 3.3), slit(0, 7.0)], E=[slit(0, 4), slit(0, 7.6)], N=[slit(0, 4), slit(0, 7.6)], W=[slit(0, 4), slit(0, 7.6)])
        e = w - .33
        for z in (5.4, high - .9):
            band(s, -w + .33 * z / high, w - .33 * z / high, -w + .33 * z / high, w - .33 * z / high, z, .7, "elephants", st.frieze_paint, .08)
        s.use("fixed", st.wood), s.block(-4.6, 4.6, -4.6, 4.6, high, high + .3, "planks", "TBNESW")
        if s.detail < 2:
            for a in range(4):
                with s.here(0, 0, 0, 90 * a):
                    for q in (-3.2, -1.1, 1.1, 3.2):
                        s.use("fixed", st.wood), s.bar(vec(q, -e, high - 1.3), vec(q, -4.5, high - .02), .18, .22, "wood")
        vedika(s, [(-4.4, -4.4), (4.4, -4.4), (4.4, 4.4), (-4.4, 4.4)], 1.3, st.wood, "wood", .7, high + .3, True)
        for q in (-4.3, 4.3):
            posts(s, st, -4.3, 4.3, q, high + .3, high + 3.9, 3, .16, base=False)
        mass(s, WOODEN, -2.6, 2.6, -2.6, 2.6, 3.5, high + .3, roof=None, base=False, S=[door(st, 0, 1.5, 2.8, .05, steps=0)], N=[pane(st, 0, 1.0)], E=[pane(st, 0, 1.0)], W=[pane(st, 0, 1.0)])
        barrel(s, st, -4.2, 4.2, -4.2, 4.2, high + 3.9, 3.5, "y", "shingles", RED_ROOF[1], over=.5, gable=.5, emblem=st.emblem, dormers=1)
        colours(s, st, 4.2, 4.2, high + .3, 8.6, (3.0, 1.8), garrison=(-4.2, 4.2, high + .3, 8.2))
        for a in (0, 90, 180, 270):
            with s.here(0, 0, 0, a): drape(s, 0, -4.62, high + .2, w=1.6, h=3.2, emblem=st.emblem)
    else:
        w = 4.2                                      # soldiers stand 12.5 and 18.0 high
        mass(s, b, -w, w, -w, w, 12.3, roof=None, batter=.3, base=("ashlar", SAND, 2.2), S=[door(st, 0, 1.9, 3.4), slit(-2.2, 7.4), slit(2.2, 7.4)], E=[slit(-2, 5), slit(2, 5), slit(0, 8.6)], N=[slit(-2, 5), slit(2, 5), slit(0, 8.6)], W=[slit(-2, 5), slit(2, 5), slit(0, 8.6)])
        for z in (6.2, 11.2):
            band(s, -w + .3 * z / 12.3, w - .3 * z / 12.3, -w + .3 * z / 12.3, w - .3 * z / 12.3, z, .8, "elephants", st.frieze_paint, .08)
        s.use("fixed", st.wood), s.block(-4.7, 4.7, -4.7, 4.7, 12.2, 12.5, "planks", "TBNESW")
        vedika(s, [(-4.5, -4.5), (4.5, -4.5), (4.5, 4.5), (-4.5, 4.5)], 1.4, st.wood, "wood", .7, 12.5, True)
        for x in (-3.6, 3.6):
            for y in (-3.6, 3.6):
                s.use("fixed", st.wood), s.pole(vec(x, y, 12.4), vec(x, y, 22.4), .26, .20, "wood", s.segments(8, 6, 4))
        s.block(-4.1, 4.1, -4.1, 4.1, 17.7, 18.0, "planks", "TBNESW")
        if s.detail < 2:
            for a in range(4):
                with s.here(0, 0, 0, 90 * a):
                    s.use("fixed", st.wood), s.bar(vec(-3.6, -3.6, 15.4), vec(-1.6, -3.6, 17.6), .16, .2), s.bar(vec(3.6, -3.6, 15.4), vec(1.6, -3.6, 17.6), .16, .2), s.bar(vec(-3.6, -3.6, 20.4), vec(-1.8, -3.6, 22.2), .14, .18), s.bar(vec(3.6, -3.6, 20.4), vec(1.8, -3.6, 22.2), .14, .18)
        vedika(s, [(-3.95, -3.95), (3.95, -3.95), (3.95, 3.95), (-3.95, 3.95)], 1.3, st.wood, "wood", .7, 18.0, True)
        s.use("fixed", st.wood), [s.bar(vec(-3.9, q, 22.4), vec(3.9, q, 22.4), .3, .3) for q in (-3.6, 3.6)]
        barrel(s, st, -3.9, 3.9, -3.9, 3.9, 22.5, 3.2, "y", "shingles", RED_ROOF[1], over=.6, gable=.7, emblem=st.emblem, dormers=1)
        with s.here(2.4, 1.4, 12.5): t.ladder(s, 5.6, 1.0, .7)
        for a in (0, 90, 180, 270):
            with s.here(0, 0, 0, a): drape(s, 0, -4.72, 12.4, w=1.8, h=3.8, emblem=st.emblem)
        colours(s, st, 4.3, 4.3, 12.5, 14.6, (3.2, 1.9), garrison=(-4.3, 4.3, 12.5, 13.6))
    if s.detail < 2:
        with s.at(3.2, -4.6, 20, .1): t.vases(s, 3, 1.0, .3)
        greenery(s, 4.8, 2.6, 1.3, 26, .4), greenery(s, -4.8, -1.0, 1.3, 26, .4)


def fortress(s, st):
    """Pataliputra in small: brick ramparts with timber galleries, a keep under two barrel roofs, elephants at the gate."""
    floor(s, -14.8, 14.8, -14.8, 14.8, *st.floor)
    f = st.but(base="ashlar", base_tint=SAND, frieze="elephants")
    g.fort_ring(s, f, 13.4, 12.8, walk=9.0, tower=2.9, high=13.4, gate_w=2.6, gate_h=6.8, gate_top=11.6, base=2.4, arch=False, batter=.35, roofs=None)
    for x in (-1, 1):
        for y in (-1, 1):
            with s.here(x * (13.4 - 2.1), y * (12.8 - 1.8), 13.2):
                posts(s, st, -2.0, 2.0, -2.0, .1, 3.0, 2, .16, base=False), posts(s, st, -2.0, 2.0, 2.0, .1, 3.0, 2, .16, base=False)
                barrel(s, st, -2.2, 2.2, -2.2, 2.2, 3.1, 2.3, "y", "shingles", RED_ROOF[1], over=.5, gable=.6)
        with s.here(x * 4.4, -15.4, .1), s.rougher(): t.pedestal(s, 1.8, 2.4, .9, SAND)
        with s.here(x * 4.4, -15.4, 1.0), s.rougher(): t.animal(s, "elephant_asian", .34, SAND, "stone")
    s.use("fixed", SAND), s.block(-7.6, 7.6, -2.0, 9.6, -1, 1.2, "ashlar_fine", cap_strip="paving", bevel=.08), s.steps(-2.2, 2.2, -4.0, -2.0, 0, 1.2, "S", "stone", .5)
    with s.here(0, 0, 1.2):
        mass(s, st, -6.8, 6.8, .6, 9.0, 5.4, roof=None, base=False, S=[door(st, 0, 2.4, 4.0, .05, steps=0)] + [pane(st, c, 2.0, 1.1, 1.7) for c in (-5, -2.9, 2.9, 5)], N=panes(st, 5, 11), E=panes(st, 3, 5.6), W=panes(st, 3, 5.6))
        band(s, -6.8, 6.8, .6, 9.0, 4.5, .8, "elephants", st.frieze_paint, .08)
        posts(s, st, -6.8, 6.8, -1.4, 0, 5.3, 6, .24)
        s.use("fixed", st.wood), s.block(-7.4, 7.4, -1.9, 9.5, 5.3, 5.6, "planks", "TBNESW")
        vedika(s, [(-7.2, -1.7), (7.2, -1.7), (7.2, 9.3), (-7.2, 9.3)], 1.2, st.wood, "wood", .7, 5.6, True)
        hall(s, WOODEN, -5.6, 5.6, 1.4, 8.2, 4.2, 3.7, 5.6, "x", "shingles", RED_ROOF[1], S=[door(st, 0, 1.8, 3.1, .05, steps=0)] + [pane(st, c, 1.2, 1.1, 1.5) for c in (-3.8, 3.8)], N=panes(st, 4, 8, 1.2), E=[pane(st, 0, 1.2)], W=[pane(st, 0, 1.2)], base=False, dormers=3, emblem=st.emblem)
        for k in (-1, 1):
            drape(s, k * 3.4, -1.66, 5.2, w=1.4, h=3.2, emblem=st.emblem)
    for k in (-1, 1):
        a, b = sorted((k * 11.0, k * 8.4))
        hall(s, WOODEN, a, b, 1.6, 10.4, 3.4, 2.0, **{"W" if k > 0 else "E": [door(st, 0, 1.6, 2.9), pane(st, -2.8, 1.6), pane(st, 2.8, 1.6)]}, fronts=(True, False), frieze=False, tips=False)
        palm(s, k * 9.4, -3.8, 9.0)
        if s.detail < 2:
            with s.at(k * 9.4, -7.6, -90 * k, .1): t.spear_rack(s, 2.6, 8, 3, (40, 36, 41))
            with s.at(k * 4.6, -7.6, 0, .1): t.dummy(s)
            greenery(s, k * 14.0, 3, 1.4, 28, .4)
    colours(s, st, 0, 5.0, 15.6, 6.6, (4.2, 2.4), garrison=(7.0, 9.0, 6.8, 11.0))


# Harbour, palace, sanctuaries --------------------------------------------------------------------------------------------------------------------------------------------------------------

def dock(s, st):
    x, y, z = 14.6, 12.2, 1.6
    s.use("fixed", shade_of(BRICK, 1.04)), s.block(-x + .4, x - .4, 1.0, y - .3, -5, z, "brick", cap_strip="paving", bevel=.08)
    s.use("fixed", SAND), s.block(-x + .1, x - .1, .5, 1.5, -5, z + .12, "stone", bevel=.06, split=4)
    big.pier(s, -10.4, -6.6, -y + .4, .8, z), big.pier(s, 5.4, 9.0, -y + .8, .8, z)
    s.use("fixed", SAND), s.steps(-2.6, 2.2, -1.6, .6, -.6, z, "S", "stone", .4)              # a ghat
    with s.here(0, 0, z):
        hall(s, st, -13.6, -4.4, 4.6, y - 1.0, 4.6, 3.6, axis="x", S=[dict(gate(st, -2.2, 2.6, 3.5), frame="wood"), door(st, 2.4, 1.8, 3.2)], N=panes(st, 3, 7), W=[pane(st, 0)], E=[pane(st, 0)], kind="shingles", tint=RED_ROOF[1], dormers=3, emblem=st.emblem)
        posts(s, st, -2.0, 13.4, 3.4, .0, 4.2, 5, .22), posts(s, st, -2.0, 13.4, y - 1.4, .0, 4.2, 5, .22)
        barrel(s, st, -2.4, 13.8, 3.0, y - 1.0, 4.3, 3.6, "x", fronts=(True, False), wall="wicker", dormers=4)
        with s.here(1.6, 6.6, .1, 90, 1.25): t.boat(s, 6.4, 1.8, (.58, .36, .22), "player", oars=False, swim=False)
        with s.here(9.6, 6.6, .1, 90, 1.25): t.boat(s, 6.4, 1.8, (.52, .34, .22), (.90, .62, .22), oars=False, swim=False)
    with s.here(-2.6, -6.6, .15, 6, 1.4): t.boat(s, 5.6, 1.8)
    with s.here(12.4, -5.4, .15, -4, 1.25): t.boat(s, 5.0, 1.6, (.42, .28, .20), (.90, .62, .22))
    with s.at(3.6, 2.0, 180, z, .85): t.crane(s, 5.6, 3.0, st.wood)
    if s.detail < 2:
        with s.at(-x + 1.8, 2.8, 90, z): t.fish_rack(s, 2.0, 1.6)
        with s.at(-3.0, 2.6, 5, z): t.vases(s, 6, 1.8, .7)
        with s.at(8.4, 2.2, 0, z): t.sacks(s, 6)
        with s.at(-7.4, -7.0, 0, z): t.crate(s, content="fish")
        with s.at(8.0, -7.4, 0, z): t.basket(s, content="fish")
        with s.at(x - 1.4, 2.4, 90, z): t.net(s, 2.0, 1.4)
        for q in (-12.6, -4.2, 4.2, 12.6):
            with s.at(q, 1.0, 0, z): t.bollard(s)
    palm(s, x - 1.4, y - .8, 9.4), palm(s, -3.2, y - .8, 8.8)
    s.flag(vec(-10.0, -y + 1.0, z), 7.8, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12), s.flag(vec(8.6, -y + 1.4, z), 7.8, (1.7, 3.6), 0, hang=True, emblem=st.emblem, r=.12)
    colours(s, st, -14.0, 3.6, z, 11.6, (3.2, 1.9), garrison=(-3.6, 3.6, z, 11.0))


def centre(s, st):
    """The council of the city: a pillared hall with an upper storey under a great barrel roof, wings, a torana, two pillars of Ashoka."""
    x, y = 19.8, 16.8
    floor(s, -x, x, -y, y, *st.floor)
    z = 1.8
    s.use("fixed", SAND), s.block(-13.4, 13.4, -4.6, y - .4, -1, z, "ashlar_fine", cap_strip="paving", bevel=.10), band(s, -13.4, 13.4, -4.6, y - .4, .5, .9, "elephants", shade_of(SAND, .95), .06)
    s.use("fixed", SAND), s.steps(-4.4, 4.4, -7.4, -4.6, 0, z, "S", "stone", .7)
    for k in (-1, 1):
        with s.here(k * 4.9, -6.2, 1.0), s.rougher(): t.animal(s, "elephant_asian", .30, SAND, "stone")
        s.use("fixed", SAND), s.block(k * 4.9 - .9, k * 4.9 + .9, -7.4, -4.9, -1, 1.0, "ashlar_fine", bevel=.06)
    with s.here(0, 0, z):
        mass(s, st, -8.4, 8.4, 2.4, 15.6, 6.2, roof=None, base=False, S=[door(st, 0, 2.8, 4.6, .05, steps=0)] + [door(st, c, 1.9, 3.6, .05, steps=0) for c in (-5.4, 5.4)], N=panes(st, 6, 14, 2.6), E=panes(st, 2, 3, 2.6, c=-4.6), W=panes(st, 2, 3, 2.6, c=4.6))
        band(s, -8.4, 8.4, 2.4, 15.6, 5.2, .8, "elephants", st.frieze_paint, .08)
        for yy, cnt in ((-3.6, 8), (-.6, 8)):        # the hall of pillars in front
            for i in range(cnt):
                if s.detail == 2 and yy > -1:
                    continue
                s.column(vec(-8.4 + 16.8 * i / (cnt - 1), yy, 0), 6.0, .36, "bell", SAND, None, second=SAND)
        s.use("fixed", st.wood), s.block(-9.2, 9.2, -4.4, 16.2, 6.1, 6.5, "wood", "TBNESW")
        if s.detail < 2:
            s.use("fixed", (.64, .32, .20)), s.quad(vec(-9.0, 2.4, 6.08), vec(9.0, 2.4, 6.08), vec(9.0, -4.2, 6.08), vec(-9.0, -4.2, 6.08), "coffers", 5, 2)
        vedika(s, [(-9.0, -4.2), (9.0, -4.2), (9.0, 16.0), (-9.0, 16.0)], 1.35, st.wood, "wood", .75, 6.5, True)
        hall(s, WOODEN, -6.8, 6.8, -1.6, 14.4, 5.2, 6.4, 6.5, "y", "shingles", RED_ROOF[1], S=[door(st, 0, 2.2, 3.6, .05, steps=0)] + [pane(st, c, 1.4, 1.2, 1.8) for c in (-4.8, -2.7, 2.7, 4.8)], N=panes(st, 5, 10, 1.4), E=panes(st, 6, 13, 1.4), W=panes(st, 6, 13, 1.4), base=False, dormers=4, emblem=st.emblem, over=1.0, gable=1.4)
        for k in (-1, 1):
            a, b = sorted((k * 13.0, k * 9.2))
            hall(s, ROSE, a, b, -3.4, 15.2, 4.6, 3.0, S=[door(st, 0, 1.8, 3.3, .05, steps=0)], **{"W" if k < 0 else "E": panes(st, 6, 15)}, base=False, dormers=4, emblem=st.more["second"])
            drape(s, k * 7.0, -4.42, 6.0, w=1.7, h=4.2, emblem=st.emblem)
    for k in (-1, 1):
        a, b = sorted((k * 19.4, k * 14.4))
        hall(s, LIME, a, b, 6.6, y - .4, 4.4, 3.0, S=[door(st, 0, 1.8, 3.2)], N=[pane(st, 0)], **{"W" if k < 0 else "E": panes(st, 3, 7)}, emblem=st.emblem, dormers=2)
        with s.here(k * 10.4, -12.6): lion_pillar(s, 13.0, .60, beast="lion" if k < 0 else "elephant_asian", base=2.0)
        banyan(s, k * 16.6, 1.8, 10.0, 3.2), vedika(s, [(k * 16.6 + q[0], 1.8 + q[1]) for q in ((-1.9, -1.9), (1.9, -1.9), (1.9, 1.9), (-1.9, 1.9))], 1.1, SAND, step=1.0, closed=True)
        vedika(s, [(k * 3.4, -y + .8), (k * 19.4, -y + .8), (k * 19.4, 6.4)] if k > 0 else [(-19.4, 6.4), (-19.4, -y + .8), (-3.4, -y + .8)], 1.7, SAND, step=1.5)
        tank(s, k * 15.8, -7.4, 5.4, 8.0)
        with s.at(k * 5.8, -11.6, 14 * -k, .1, 1.05): t.stall(s, 2.8, 1.8, 2.7, "player" if k < 0 else (.90, .62, .22), goods=("figs", "grain", "fruit", "olives"), wood=st.wood)
        s.flag(vec(k * 13.6, -14.4, 0), 11.4, (2.0, 5.0), 0, hang=True, emblem=st.emblem, r=.13)
        if s.detail < 2:
            with s.at(k * 7.6, -8.4, 0, .1): t.garden(s, 1.6, 1.0, 3, blossom=.8)
            with s.at(k * 13.0, -8.0, 0, .1): t.pot(s, 1.2, blossom=.8)
            greenery(s, k * 19.6, -12, 1.4, 30, .5)
    torana(s, 4.6, 8.2, SAND, "stone", 0, 0, -y + .9)
    if s.detail < 2:
        with s.at(-1.8, -10.6, 0, .1): t.rug(s, 1.3, 1.9, (.62, .20, .15))
        with s.at(2.2, -10.2, 0, .1): t.brazier(s, 1.4)
    colours(s, st, -9.0, 16.0, z + 6.4, 13.8, (4.2, 2.4), garrison=(9.0, 16.0, z + 6.4, 13.0))


def palace(s, st):
    """The palace: three terraces of polished pillars and gilded roofs, corner pavilions, a garden with peacocks."""
    x = 14.8
    floor(s, -x, x, -x, x, *st.floor)
    z = 1.6
    s.use("fixed", SAND), s.block(-13.6, 13.6, -6.4, x - .4, -1, z, "ashlar_fine", cap_strip="paving", bevel=.10), band(s, -13.6, 13.6, -6.4, x - .4, .4, .9, "lotus", (.70, .36, .22), .06)
    s.use("fixed", SAND), s.steps(-3.6, 3.6, -9.0, -6.4, 0, z, "S", "stone", .7)
    gilt = ("scales", (.86, .60, .22))
    with s.here(0, 0, z):
        mass(s, LIME, -9.4, 9.4, -2.4, 13.4, 5.6, roof=None, base=False, S=[door(st, 0, 2.6, 4.4, .05, steps=0)] + [pane(st, c, 1.8, 1.3, 2.0) for c in (-7.6, -5.0, 5.0, 7.6)], N=panes(st, 7, 16), E=panes(st, 5, 12), W=panes(st, 5, 12))
        band(s, -9.4, 9.4, -2.4, 13.4, 4.6, .8, "lotus", (.66, .24, .15), .08)
        for i in range(9):
            q = -9.6 + 19.2 * i / 8
            s.column(vec(q, -5.0, 0), 5.5, .30, "bell", (.78, .40, .24), None, second=GOLD)
        s.use("fixed", st.wood), s.block(-10.4, 10.4, -5.8, 14.0, 5.5, 5.9, "wood", "TBNESW")
        vedika(s, [(-10.2, -5.6), (10.2, -5.6), (10.2, 13.8), (-10.2, 13.8)], 1.3, SAND, "stone", 1.0, 5.9, True)
        mass(s, ROSE, -7.0, 7.0, .6, 12.4, 4.8, 5.9, roof=None, base=False, S=[door(st, 0, 2.0, 3.5, .05, steps=0)] + [pane(st, c, 1.2, 1.2, 1.8) for c in (-5.2, -2.8, 2.8, 5.2)], N=panes(st, 5, 11, 1.2), E=panes(st, 4, 9, 1.2), W=panes(st, 4, 9, 1.2))
        band(s, -7.0, 7.0, .6, 12.4, 9.8, .7, "elephants", TURQ, .08)
        posts(s, st, -7.2, 7.2, -1.2, 5.9, 10.6, 6, .2)
        s.use("fixed", st.wood), s.block(-7.8, 7.8, -1.8, 13.0, 10.6, 10.95, "wood", "TBNESW")
        vedika(s, [(-7.6, -1.6), (7.6, -1.6), (7.6, 12.8), (-7.6, 12.8)], 1.2, st.wood, "wood", .7, 10.95, True)
        hall(s, WOODEN, -5.0, 5.0, 1.8, 11.4, 4.0, 4.7, 10.95, "y", *gilt, S=[door(st, 0, 1.8, 3.1, .05, steps=0), pane(st, -3.2, 1.0), pane(st, 3.2, 1.0)], N=panes(st, 3, 6, 1.0), E=panes(st, 4, 7.6, 1.0), W=panes(st, 4, 7.6, 1.0), base=False, dormers=3, emblem=st.more["second"], gable=1.2)
        for kx in (-1, 1):
            for yy, tall in ((-4.4, 8.6), (11.8, 8.6)):   # pavilions at the corners
                with s.here(kx * 11.8, yy):
                    mass(s, LIME, -1.8, 1.8, -1.8, 1.8, tall, roof=None, base=False, S=[pane(st, 0, 2.0), pane(st, 0, 5.6)], E=[pane(st, 0, 5.6)], W=[pane(st, 0, 5.6)], N=[pane(st, 0, 5.6)])
                    band(s, -1.8, 1.8, -1.8, 1.8, tall - .9, .7, "lotus", (.66, .24, .15), .08), s.use("fixed", st.wood), s.block(-2.3, 2.3, -2.3, 2.3, tall, tall + .3, "planks", "TBNESW")
                    vedika(s, [(-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)], 1.0, st.wood, "wood", .7, tall + .3, True)
                    for a in (-1.7, 1.7):
                        posts(s, st, -1.7, 1.7, a, tall + .3, tall + 3.0, 2, .14, base=False)
                    s.use("fixed", gilt[1]), s.cone_roof(vec(0, 0, 0), 2.2, tall + 3.0, 2.7, "scales", .5, s.segments(16, 10, 7), .2, .55, .0, st.wood)
                    s.use("fixed", GOLD), s.lathe(vec(0, 0, tall + 5.8), [(.3, -.2), (.4, .1), (.2, .4), (.02, 1.3)], "bronze", 8)
            drape(s, kx * 6.0, -5.82, 5.4, w=1.6, h=4.0, emblem=st.emblem), drape(s, kx * 3.9, -1.82, 10.5, w=1.4, h=3.2, emblem=st.more["second"])
        colours(s, st, -7.4, 12.6, 10.9, 11.0, (4.0, 2.3), garrison=(7.4, 12.6, 10.9, 10.4))
    for k in (-1, 1):
        tank(s, k * 8.6, -11.2, 6.6, 4.8)
        palm(s, k * 13.4, -13.4, 9.6), palm(s, k * 4.4, -13.6, 8.6), palm(s, k * 13.6, -8.0, 8.6)
        if s.detail < 2:
            with s.at(k * 12.8, -10.8, 0, .1): t.garden(s, .9, 1.8, 2, blossom=.9)
            with s.at(k * 4.2, -9.8, 0, .1): t.pot(s, 1.2, blossom=.8)
            greenery(s, k * 14.6, 2, 1.5, 30, .6)
        vedika(s, [(k * 2.4, -x + .4), (k * 14.4, -x + .4), (k * 14.4, -6.6)] if k > 0 else [(-14.4, -6.6), (-14.4, -x + .4), (-2.4, -x + .4)], 1.4, SAND, step=1.4)
        s.flag(vec(k * 2.8, -x + .8, 0), 10.0, (1.8, 4.4), 0, hang=True, emblem=st.emblem, r=.12)


def temple(s, st):
    """A chaitya hall: long nave under a barrel roof with a round end, a huge horseshoe window over the porch."""
    x, y = 7.9, 15.1
    floor(s, -x, x, -y, y, *st.floor)
    z = 1.2
    s.use("fixed", SAND), s.block(-6.8, 6.8, -9.6, 8.6, -1, z, "ashlar_fine", cap_strip="paving", bevel=.08), s.steps(-2.4, 2.4, -11.4, -9.6, 0, z, "S", "stone", .5)
    k = s.segments(26, 14, 8)
    s.lathe(vec(0, 8.4, 0), [(6.8, -1), (6.8, z), (.01, z)], "ashlar_fine", k, sweep=math.pi)
    with s.here(0, 0, z):
        for kx in (-1, 1):                           # aisles with a lower roof
            a, b = sorted((kx * 6.0, kx * 3.4))
            mass(s, ROSE, a, b, -6.4, 8.4, 4.0, roof=None, base=False, skip="NE" if kx < 0 else "NW", S=[pane(st, 0, 1.6)], **{"W" if kx < 0 else "E": panes(st, 5, 12, 1.6)})
            band(s, a, b, -6.4, 8.4, 3.2, .6, "lotus", st.frieze_paint, .08, "SW" if kx < 0 else "SE")
            s.use("fixed", RED_ROOF[1]), s.shed_roof(a, b, -6.4, 8.4, 4.0, 5.6, "W" if kx < 0 else "E", "shingles", .5, st.wood)
        s.use("fixed", ROSE.wall_tint), s.lathe(vec(0, 8.4, 0), [(6.0, 0), (6.0, 4.0)], "plaster", k, sweep=math.pi), s.use("fixed", st.frieze_paint), s.lathe(vec(0, 8.4, 0), [(6.08, 3.2), (6.08, 3.8)], "lotus", k, sweep=math.pi)
        s.use("fixed", RED_ROOF[1]), s.lathe(vec(0, 8.4, 0), [(6.5, 3.75), (6.5, 4.0), (3.5, 5.7)], "shingles", k, sweep=math.pi)
        hall(s, WOODEN, -3.8, 3.8, -6.6, 8.4, 7.4, 4.2, 0, "y", "shingles", RED_ROOF[1], S=[door(st, 0, 2.6, 4.4, .05, steps=0)], base=False, skip="N", fronts=(True, False), dormers=4, over=.8, gable=1.4, emblem=st.emblem)
        s.use("fixed", WOODEN.wall_tint), s.lathe(vec(0, 8.4, 0), [(3.8, 4), (3.8, 7.4)], "planks", k, sweep=math.pi)
        s.use("fixed", RED_ROOF[1]), s.lathe(vec(0, 8.4, 7.3), [(4.75, -.2), (4.75, .06)] + [((3.8 + .9 * math.cos(a) ** 3) * math.cos(a), 4.45 * math.sin(a) ** .85) for a in (.12, .4, .7, 1.0, 1.25, 1.45)] + [(.02, 4.75)], "shingles", k, sweep=math.pi)
        for i in range(6):
            q = -5.6 + 11.2 * i / 5
            s.column(vec(q, -8.6, 0), 4.2, .28, "bell", SAND, None, second=SAND)
        s.use("fixed", st.wood), s.block(-6.2, 6.2, -9.1, -6.4, 4.2, 4.5, "wood", "TBNESW"), vedika(s, [(-6.0, -6.6), (-6.0, -8.9), (6.0, -8.9), (6.0, -6.6)], 1.1, st.wood, "wood", .7, 4.5)
        for kx in (-1, 1):
            drape(s, kx * 3.4, -9.12, 4.1, w=1.3, h=2.8, emblem=st.emblem)
    for kx in (-1, 1):
        stupa(s, kx * 5.6, -12.6, 1.5)
        vedika(s, [(kx * 2.2, -y + .4), (kx * 7.6, -y + .4), (kx * 7.6, 9)] if kx > 0 else [(-7.6, 9), (-7.6, -y + .4), (-2.2, -y + .4)], 1.3, SAND, step=1.3)
        greenery(s, kx * 7.2, 12, 1.5, 28, .5) if s.detail < 2 else None
    torana(s, 3.4, 6.0, SAND, "stone", 0, 0, -y + .5)
    if s.detail < 2:
        with s.at(-2.9, -11.0, 0, .1): t.brazier(s, 1.3)
        with s.at(2.9, -11.0, 0, .1): t.brazier(s, 1.3)
    palm(s, 6.9, 13.6, 9.0), palm(s, -6.9, 13.6, 8.4)
    colours(s, st, -5.4, -8.6, z + 5.4, 9.4, (3.0, 1.8), garrison=(5.4, -8.6, z + 5.4, 9.0))


def pillar(s, st):
    floor(s, -3.4, 3.4, -3.4, 3.4, *st.floor)
    vedika(s, [(1.0, -3.0), (3.0, -3.0), (3.0, 3.0), (-3.0, 3.0), (-3.0, -3.0), (-1.0, -3.0)], 1.3, SAND, step=1.2)
    lion_pillar(s, 16.0, .70, base=2.2)
    s.use("fixed", (.72, .58, .44)), s.quad(vec(-.40, -.74, 2.6), vec(.40, -.74, 2.6), vec(.40, -.72, 4.6), vec(-.40, -.72, 4.6), "glyphs", 1, 3) if s.detail < 2 else None
    if s.detail < 2:
        for q in (-2.4, 2.4):
            with s.at(q, -2.3, 0, .1, .9): t.pot(s, .8, blossom=.9)
        s.use("fixed", (.96, .62, .14))
        for i in range(14):
            a = 2 * math.pi * i / 14
            s.leaf(vec(math.cos(a) * 1.9, math.sin(a) * 1.9, .7), vec(math.cos(a), math.sin(a), .3), Z, .3, (.96, .62, .14))
    colours(s, st, 2.6, 2.6, .1, 7.6, (2.2, 1.4), garrison=(-2.6, 2.6, .1, 7.4))


def great_stupa(s, st):
    """Sanchi: a dome of white plaster on a terrace, a high rail around the path, four gates, shrines and pillars."""
    R = 30.4
    disc(s, R, "paving", (.86, .74, .58), .14, sides=s.segments(56, 32, 18))
    k = s.segments(64, 34, 18)
    r0, r1, h0 = 19.0, 16.4, 4.4
    s.use("fixed", shade_of(SAND, .98)), s.lathe(vec(0, 0, 0), [(r0 + .5, -1), (r0 + .5, .7), (r0, .8), (r0, h0 - .5), (r0 + .4, h0 - .35), (r0 + .4, h0), (r1 - 1, h0)], "ashlar_fine", k)
    s.use("fixed", (.72, .34, .20)), s.lathe(vec(0, 0, 0), [(r0 + .05, 2.6), (r0 + .05, 3.7)], "elephants", k)
    dome = [(r1 * math.cos(a) ** .84, h0 + 15.0 * math.sin(a) ** .98) for a in [i * 1.33 / 13 for i in range(14)]]
    s.use("fixed", WHITE), s.lathe(vec(0, 0, 0), dome + [(.02, dome[-1][1] + .3)], "plaster", k)
    for a, high, name, tint in ((.02, .9, "lotus", (.70, .30, .18)), (.34, .8, "rosettes", GOLD), (.36, .0, None, None)):
        if name:
            q = r1 * math.cos(a) ** .84
            s.use("fixed", tint), s.lathe(vec(0, 0, h0 + 15.0 * math.sin(a) ** .98), [(q * 1.012, 0), (q * 1.006, high)], name, k)
    if s.detail < 2:                                 # garlands
        m = 24
        for i in range(m):
            a0, a1 = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m
            pts = []
            for j in range(7 if s.detail == 0 else 4):
                f = j / (6 if s.detail == 0 else 3)
                a = a0 + (a1 - a0) * f
                e = .34 - .20 * (1 - (2 * f - 1) ** 2)
                q = r1 * math.cos(e) ** .84 + .12
                pts.append(vec(math.cos(a) * q, math.sin(a) * q, h0 + 15.0 * math.sin(e) ** .98))
            s.use("fixed", (.94, .60, .14) if i % 2 else (.90, .36, .14)), s.sweep(pts, .20, "rope", 5)
    top = dome[-1][1]
    vedika(s, [(-3.0, -3.0), (3.0, -3.0), (3.0, 3.0), (-3.0, 3.0)], 2.2, SAND, "stone", 1.2, top - .3, True)
    s.use("fixed", SAND), s.block(-1.5, 1.5, -1.5, 1.5, top - 1, top + 1.6, "ashlar_fine", bevel=.06), umbrella(s, 0, 0, top + 1.5, 2.9, 3)
    # the rail on the terrace and the big one on the ground
    ring = lambda r, m: [(r * math.sin(2 * math.pi * (i + .5) / m), -r * math.cos(2 * math.pi * (i + .5) / m)) for i in range(m)]
    pts = ring(r0 - .1, 40 if s.detail == 0 else 24 if s.detail == 1 else 12)
    m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        if a[1] < 0 and b[1] < 0 and abs((a[0] + b[0]) / 2) < 2.4:
            continue
        vedika(s, [a, b], 1.7, SAND, "stone", 1.5, h0)
    pts = ring(24.6, 48 if s.detail == 0 else 28 if s.detail == 1 else 16)
    m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if min(abs(c[0]), abs(c[1])) < 2.7:
            continue
        vedika(s, [a, b], 3.4, SAND, "stone", 1.7)
    # the double stair at the front
    for q in (-1, 1):
        n_ = 9 if s.detail == 0 else 5
        for i in range(n_):
            f = (i + .5) / n_
            c = q * (11.0 - 8.6 * f)
            s.use("fixed", SAND), s.block(c - 8.6 / n_ / 2 - .02, c + 8.6 / n_ / 2 + .02, -r0 - 2.6, -r0 + 1.6 + abs(c) * .22, -1, h0 * (i + 1) / n_, "stone")
        a, b = vec(q * 11.2, -r0 - 2.6, 1.2), vec(q * 2.4, -r0 - 2.6, h0 + 1.3)
        s.bar(a, b, .34, .3, "stone", up=Z)
        for i in range(7):
            p = a + (b - a) * i / 6
            s.bar(p - Z * 1.2, p, .24, .24, "stone")
    s.use("fixed", SAND), s.block(-2.5, 2.5, -r0 - 2.6, -r0 + 1.0, -1, h0, "ashlar_fine", cap_strip="paving"), vedika(s, [(-2.4, -r0 - 2.5), (2.4, -r0 - 2.5)], 1.6, SAND, "stone", 1.2, h0)
    for a in range(4):
        with s.here(0, 0, 0, 90 * a):
            torana(s, 4.6, 10.4, SAND, "stone", 0, 0, -25.2)
            for q in (-1, 1):
                drape(s, q * 5.3, -25.0, 3.3, w=1.6, h=2.9, emblem=st.emblem)
                stupa(s, q * 21.4, -20.6 if a % 2 == 0 else -21.0, 2.5)
                s.flag(vec(q * 8.2, -27.6, 0), 11.0, (2.0, 5.0), 0, hang=True, emblem=st.emblem if q < 0 else st.more["second"], r=.13)
                if s.detail < 2:
                    with s.at(q * 4.4, -28.2, 0, .1): t.pot(s, 1.2, blossom=.9)
                    with s.at(q * 11.6, -27.0, 14 * q, .1): t.garden(s, 1.9, .8, 2, blossom=.9)
                palm(s, q * 13.6, -26.6, 9.6)
    for q in (-1, 1):
        with s.here(q * 5.4, -28.4): lion_pillar(s, 13.0, .56, beast="lion", base=1.7)
        colours(s, st, q * 2.9, 2.9, top + 1.4, 7.0, (4.0, 2.4), garrison=(q * 2.4, -r0 - 2.4, h0 + 1.4, 7.0) if q > 0 else None)


# Walls: the soldiers stand 9.5 high, over the gate 14 -------------------------------------------------------------------------------------------------------------------------------------------

def wall_piece(s, st, long, flags=1):
    """Brick below, a breastwork of teak planks with round teeth above."""
    f = st.but(base="ashlar", base_tint=SAND)
    x0, x1, walk, d = -long / 2, long / 2, 9.5, 1.95
    s.use("fixed", f.fort_tint), s.wall((x0, -d), (x1, -d), -3, walk, "brick", batter=.15, step=3.4), s.wall((x1, d), (x0, d), -3, walk, "brick", batter=.15, step=3.4)
    for y, k in ((-d - .2, -1), (d + .2, 1)):
        a, b = ((x0, y), (x1, y)) if k < 0 else ((x1, y), (x0, y))
        s.use("fixed", SAND), s.wall(a, b, -3, 2.0, "ashlar", step=3.6), s.bar(vec(x0, y - k * .1, 2.08), vec(x1, y - k * .1, 2.08), .34, .22, "stone", up=Z)
    for x, k in ((x0, -1), (x1, 1)):
        s.use("fixed", f.fort_tint), s.poly([vec(x, (d if k < 0 else -d), -3), vec(x, (-d if k < 0 else d), -3), vec(x, (-d + .15 if k < 0 else d - .15), walk), vec(x, (d - .15 if k < 0 else -d + .15), walk)], "brick")
    s.use("fixed", shade_of(st.wood, 1.3)), s.block(x0, x1, -d - .35, d + .35, walk - .25, walk, "planks", "TBNSEW")
    if s.detail < 2:
        s.use("fixed", st.frieze_paint), s.quad(vec(x0, -d - .02, 6.6), vec(x1, -d - .02, 6.6), vec(x1, -d + .0, 7.5), vec(x0, -d + .0, 7.5), "elephants", max(1, round(long / 6)))
        for i in range(max(2, round(long / 1.7))):
            x = x0 + long * (i + .5) / max(2, round(long / 1.7))
            s.use("fixed", st.wood), s.bar(vec(x, -d + .1, walk - 1.1), vec(x, -d - .33, walk - .2), .18, .20, "wood")
    s.use("fixed", shade_of(st.wood, 1.15)), s.block(x0, x1, -d - .35, -d - .12, walk, walk + 1.0, "planks", "TBNSEW"), s.merlons((x0, -d - .35), (x1, -d - .35), walk + 1.0, "round", 1.15, 1.0, .55, .23, "planks", shade_of(st.wood, 1.15))
    s.use("fixed", st.wood), s.bar(vec(x0, -d - .36, walk + .95), vec(x1, -d - .36, walk + .95), .12, .22, "wood", up=Z)
    vedika(s, [(x0, d + .22), (x1, d + .22)], 1.1, st.wood, "wood", 1.0, walk)
    for i in range(flags):
        drape(s, x0 + long * (i + .5) / flags, -d - .38, walk + .6, w=1.8, h=4.4, emblem=st.emblem)
    if s.detail < 2:
        for i in range(max(1, round(long / 9))):
            greenery(s, s.chance(x0 + 1, x1 - 1), -d - .8, s.chance(.8, 1.2), 22, .3)


def wall_tower(s, st):
    w, high = 3.8, 13.0
    slit = lambda c, z: dict(c=c, z=z, w=.55, h=1.5, look=("windows", 12), frame="none", deep=.6, sill=False)
    b = st.but(wall="brick", wall_tint=st.fort_tint, base="ashlar", base_tint=SAND)
    mass(s, b, -w, w, -w, w, high, roof=None, batter=.3, base=("ashlar", SAND, 2.2), S=[slit(-1.8, 5.0), slit(1.8, 5.0), slit(0, 10.0)], N=[door(st, 0, 1.7, 3.3), slit(0, 8)], E=[door(st, 0, 1.6, 3.0, 9.5, steps=0)], W=[door(st, 0, 1.6, 3.0, 9.5, steps=0)])
    for z in (7.4, high - .8):
        band(s, -w + .3 * z / high, w - .3 * z / high, -w + .3 * z / high, w - .3 * z / high, z, .7, "elephants", st.frieze_paint, .08)
    s.use("fixed", st.wood), s.block(-4.1, 4.1, -4.1, 4.1, high, high + .3, "planks", "TBNESW")
    vedika(s, [(-3.95, -3.95), (3.95, -3.95), (3.95, 3.95), (-3.95, 3.95)], 1.2, st.wood, "wood", .7, high + .3, True)
    for q in (-3.6, 3.6):
        posts(s, st, -3.6, 3.6, q, high + .3, high + 3.3, 2, .17, base=False)
    barrel(s, st, -3.7, 3.7, -3.7, 3.7, high + 3.3, 3.0, "y", "shingles", RED_ROOF[1], over=.5, gable=.5, emblem=st.emblem)
    drape(s, 0, -4.12, high + .1, w=1.8, h=3.4, emblem=st.emblem)
    if s.detail < 2:
        greenery(s, 3.0, -w - .5, 1.2, 24, .4), greenery(s, -w - .4, -w, 1.0, 22, .4)
    colours(s, st, 3.6, 3.6, high + .3, 7.6, (3.0, 1.8))


def wall_gate(s, st):
    f = st.but(base="ashlar", base_tint=SAND, frieze="elephants")
    h.wall_gate(s, f, 37.0, 14.0, 2.4, 3.6, 8.4, arch=False)
    for k in (-1, 1):
        with s.here(k * 6.4, -5.6, 1.0), s.rougher(): t.animal(s, "elephant_asian", .40, SAND, "stone")
        s.use("fixed", SAND), s.block(k * 6.4 - 1.2, k * 6.4 + 1.2, -7.4, -3.9, -1, 1.0, "ashlar_fine", bevel=.06)
        with s.here(k * 6.4, -.9, 14.0):
            for q in (-1.9, 1.9):
                posts(s, st, -1.9, 1.9, q, 0, 3.6, 2, .16, base=False)
            barrel(s, st, -2.1, 2.1, -2.1, 2.1, 3.6, 2.2, "y", "shingles", RED_ROOF[1], over=.4, gable=.5)


# --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

P, A = "mauryas/", "structures/mauryas/"
work(P + "house_a", MAUR)(house_barrel)
work(P + "house_b", ROSE)(house_storeys)
work(P + "house_c", MAUR)(house_round)
work(P + "house_d", LIME, 1)(house_court)
work(P + "house_e", LIME, 1, "shingles", RED_ROOF[1])(house_barrel)
look(A + "house", *[[P + "house_" + k] for k in "abcde"])
for name, actor, maker, args, more in (("storehouse", A + "storehouse", storehouse, (), {}), ("farmstead", A + "farmstead", farmstead, (), {}), ("corral", A + "corral", corral, (), {}), ("forge", A + "blacksmith", forge, (), {}), ("market", A + "market", market, (), {}), ("barracks", A + "barracks", barracks, (), {}),
                                       ("range", A + "range", shooting, (), {}), ("stable", A + "stable", stable, (), {}), ("elephants", A + "stable_elephant", stable, (True,), {}), ("arsenal", A + "workshop", arsenal, (), {}), ("tower", A + "scout_tower", tower, (), {}), ("tower_double", A + "tower_double", tower, ("double",), {}),
                                       ("sentry", A + "wooden_tower", h.sentry, (), {}), ("outpost", A + "outpost", h.outpost, (), {}), ("dock", A + "dock", dock, (), {}), ("fortress", A + "fortress", fortress, (), {}), ("centre", A + "civil_centre", centre, (), {}), ("palace", A + "palace", palace, (), {}), ("temple", A + "temple", temple, (), {}),
                                       ("pillar", "props/structures/mauryas/ashoka_pillar", pillar, (), {}), ("stupa", A + "big_stupa", great_stupa, (), {}), ("wall_tower", A + "wall_tower", wall_tower, (), {}), ("wall_gate", A + "wall_gate", wall_gate, (), {})):
    work(P + name, MAUR, *args, **more)(maker), look(actor, P + name)
for kind, long, flags in (("long", 37, 2), ("medium", 25, 1), ("short", 13, 1)):
    work(P + "wall_" + kind, MAUR, long, flags)(wall_piece), look(A + "wall_" + kind, P + "wall_" + kind)
