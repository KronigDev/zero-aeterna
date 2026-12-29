"""The large and special buildings of the Greek peoples: centres, temples, docks, fortresses, theatres, halls and wonders."""
import math

import grammar as g
import things as t
from grammar import band, colonnade, colours, disc, door, drape, enclosure, floor, gate, greenery, ledge, mass, pediment_roof, portico, teeth, window, windows
from hellenes import HELLAS, MAKEDON, SELEUKID, SPARTA, clutter, posts, shields_on
from kit import X, Y, Z, blend, shade_of, vec
from works import look, work

TREES = [(.42, .52, .30), (.50, .58, .38), (.36, .46, .26), (.56, .62, .44)]


def olive(s, x, y, h=5.0, r=2.0):
    with s.here(x, y, .05): t.tree_of(s, h, r, .3, greens=TREES)


def cypress(s, x, y, h=8.0, r=.9):
    s.use("fixed", (.40, .30, .22))
    s.pole(vec(x, y, -.3), vec(x, y, 1.4), .2, .16, "bark", 6)
    greens = [(.18, .30, .15), (.22, .35, .18), (.15, .26, .14)]
    for i in range(6):
        k = (i + .5) / 6
        s.bush(vec(x, y, 1.0 + (h - 1.0) * k), r * math.sin(math.pi * min(k * .9 + .12, 1)) ** .7, 130, 0, flat=1.5, size=.62, greens=greens)


def monument(s, x, y, what=t.WARRIOR, clip="idle.spear", size=1.6, high=3.0, turn=0.0, tint=t.BRONZE, strip="bronze", base=(.84, .80, .72), w=2.4, **more):
    """A statue larger than life on a pedestal."""
    with s.here(x, y, 0, turn):
        s.use("fixed", base)
        s.block(-w * .75, w * .75, -w * .75, w * .75, -.5, .35, "stone", bevel=.05)
        t.pedestal(s, w, None, high, base)
        with s.here(0, 0, high): t.person(s, what, clip, .1, size, tint, strip, **more)


def ring(s, st, r, n, h, z=0.0, thick=.45, order=None, x=0.0, y=0.0, layers=None, a0=0.0, sweep=None):
    """Columns in a circle with a round beam."""
    full = sweep or 2 * math.pi
    for i in range(n if sweep is None else n + 1):
        a = a0 + full * i / n
        s.column(vec(x + math.cos(a) * r, y + math.sin(a) * r, z), h, thick, order or st.order, st.column, st.column_paint, second=st.more.get("capital"))
    top = z + h
    for high, strip, paint, out in layers or g.beams(st, thick * 2.0):
        s.use("fixed", paint)
        k = s.segments(48, 24, 12)
        s.lathe(vec(x, y, 0), [(r - thick, top), (r + thick + out, top)], "stone", k, sweep=sweep, start=a0, inside=False)
        s.lathe(vec(x, y, 0), [(r + thick + out, top), (r + thick + out, top + high)], strip, k, sweep=sweep, start=a0)
        s.lathe(vec(x, y, 0), [(r + thick + out, top + high), (r - thick, top + high)], "stone", k, sweep=sweep, start=a0)
        s.lathe(vec(x, y, 0), [(r - thick, top + high), (r - thick, top)], "stone", k, sweep=sweep, start=a0)
        top += high
    return top


def tholos(s, st, x, y, r=5.0, h=6.6, walls=True, z=0.0, rise=None, n=14, thick=.38, steps=2, roof=None):
    """A round hall with a cone of tiles."""
    s.use("fixed", st.stone)
    for i in range(steps):
        o = .5 * (steps - i)
        s.lathe(vec(x, y, 0), [(r + .55 + o, z - 1.2 if i == 0 else z + .4 * i - .02), (r + .55 + o, z + .4 * (i + 1)), (.1, z + .4 * (i + 1))], "stone", s.segments(48, 24, 12))
    z += .4 * steps
    top = ring(s, st, r, n, h - .8, z, thick, x=x, y=y)
    if walls:
        s.use("fixed", st.wall_tint)
        s.lathe(vec(x, y, 0), [(r - 1.5, z), (r - 1.5, top - .4)], st.wall, s.segments(36, 18, 10))
        q = r - 1.5
        for a, w in ((-math.pi / 2, 1.9),) + tuple((a_, .9) for a_ in (-.5, .5, -2.6, 2.6, 1.57)):
            d = vec(math.cos(a), math.sin(a), 0)
            u = vec(-d[1], d[0], 0)
            c = vec(x, y, 0) + d * (q + .02)
            wide = w / 2
            lo, hi = (z, z + 3.6) if w > 1 else (z + 1.8, z + 3.6)
            s.use("fixed", st.door_paint if w > 1 else (.44, .30, .19))
            s.picture(c - u * wide + Z * lo, c + u * wide + Z * lo, c + u * wide + Z * hi, c - u * wide + Z * hi, *(st.door if w > 1 else st.window))
            s.use("fixed", st.stone)
            s.bar(c - u * (wide + .25) + d * .1 + Z * (hi + .12), c + u * (wide + .25) + d * .1 + Z * (hi + .12), .4, .26, "stone", up=Z)
    s.use("fixed", roof or st.roof_tint)
    peak = s.cone_roof(vec(x, y, 0), r + .5, top + .1, rise or r * .55, "tiles", .5, sides=s.segments(32, 18, 10))
    s.use("fixed", t.BRONZE)
    s.lathe(vec(x, y, peak - .1), [(.5, 0), (.28, .3), (.42, .7), (.12, 1.1), (.02, 1.8)], "bronze", s.segments(10, 6, 4))
    return peak


def temple(s, st, w=19.0, d=28.0, front=6, side=9, h=8.2, r=.62, steps=3, order=None, statue=None, fire=True, cella=None, figures=5, banners=True, colossus=False, dress=True, back=True, roof=None):
    """A temple with columns all around."""
    order = order or st.order
    x, y = w / 2 - .5 * (steps - 1) - .1, d / 2 - .5 * (steps - 1) - .1
    s.use("fixed", st.stone)
    z = s.crepis(-x, x, -y, y, 0, steps, .45, .5, "stone")
    e = r * 1.45
    a, b = x - e, y - e
    for p, q, n in (((-a, -b), (a, -b), front), ((a, b), (-a, b), front)):
        colonnade(s, st, p, q, n, h, z, r, order, beam=False)
    for i in range(1, side - 1):
        for k in (-1, 1):
            s.column(vec(k * a, -b + 2 * b * i / (side - 1), z), h, r, order, st.column, st.column_paint, second=st.more.get("capital"))
    top = z + h
    layers = g.beams(st, r * 2.2)
    for p, q in (((-a, -b), (a, -b)), ((a, -b), (a, b)), ((a, b), (-a, b)), ((-a, b), (-a, -b))):
        u = vec(q[0] - p[0], q[1] - p[1], 0)
        u = u / float((u ** 2).sum()) ** .5 * r * 1.05
        s.beam_course((p[0] - u[0], p[1] - u[1]), (q[0] + u[0], q[1] + u[1]), top, r * 2.1, layers)
    high = top + sum(v[0] for v in layers)
    # the house of the god
    cx, cy = a - 2.6 * max(r, .55) / .62, b - (2 * b / (side - 1)) * 1.25
    mass(s, st.but(order=order), -cx, cx, -cy, cy, h + .6, z, roof=None, base=False, wall=cella or "stone", tint=blend(st.wall_tint, st.stone, .5), quoins=False, S=[door(st, 0, 2.6, min(h * .74, 6.2), 0.0, steps=0, frame="stone", thick=.36)])
    band(s, -cx, cx, -cy, cy, z + h - .75, .8, "battle" if st.frieze != "glyphs" else st.frieze, st.frieze_paint, .06)
    if s.detail < 2:                                 # the ceiling of the walk around it
        s.use("fixed", (.88, .82, .70))
        s.poly([vec(-a, b, top + .5), vec(a, b, top + .5), vec(a, -b, top + .5), vec(-a, -b, top + .5)], "coffers")
        colonnade(s, st, (-cx + r, -cy - 1.4), (cx - r, -cy - 1.4), 4 if cx > 3.6 else 2, h, z, r * .85, order, beam=False) if side > 7 and cx > 2.4 else None
    peak = pediment_roof(s, st, -x + .35, x - .35, -y + .35, y - .35, high, None, back, figures=figures if s.detail == 0 else 0, over=.6) if roof is None else roof(high)
    if statue:
        for k in (-1, 1):
            monument(s, k * (x - .6), -y - 3.0, statue, "idle.civil", 1.2, 1.8, 0, t.MARBLE, "marble", st.stone, 1.7)
    if dress:
        if s.detail < 2:
            for k in (-1, 1):
                with s.at(k * 2.4, -y + 1.2 * r + 1.0, 0, z, .9): t.brazier(s, 1.4)
        if banners:
            for k in (-1, 1):
                s.flag(vec(k * (w / 2 + .3) if statue is None else k * 3.4, -d / 2 - .4, 0), 10.0, (1.8, 4.4), 0, hang=True, emblem=st.emblem, r=.12)
            for i in range(front - 1):               # long cloths between the columns
                if front % 2 == 0 and i == front // 2 - 1:
                    continue
                c = -a + 2 * a * (i + .5) / (front - 1)
                drape(s, c, -b + r * .2, z + h - .1, w=min(2 * a / (front - 1) - 2 * r, 1.7), h=h * .42, emblem=st.emblem, swallow=True)
    return high, peak


def temple_greek(s, st, w=19.0, d=28.0, **more):
    high, peak = temple(s, st, w, d - 3.4, **more)
    with s.at(0, -d / 2 + .6, 0, .05): t.altar(s, 1.7, 1.0, 1.0, st.stone)
    if s.detail < 2:
        greenery(s, w / 2, d / 2 - 3, 1.4, 30), greenery(s, -w / 2, 2, 1.3, 28), greenery(s, -w / 2 + .3, -d / 2 + 3, 1.0, 24, .4)
    colours(s, st, 0, d / 2 - 3.0, peak - .6, 4.6, (3.2, 1.9), garrison=(0, -d / 2 + 4.6, peak - .6, 4.6))


# Centres ------------------------------------------------------------------------------------------------------------------------------------------

def centre_athens(s, st):
    floor(s, -16, 16, -16, 16, "paving", (.84, .79, .69), .14)
    # council house with a temple front
    mass(s, st, -8.2, 8.2, 4.6, 15.6, 9.2, roof=None, quoins=st.stone, frieze=False, S=[door(st, 0, 2.6, 4.6), window(st, -5.4, 2.2, 1.2, 1.8), window(st, 5.4, 2.2, 1.2, 1.8)], E=windows(st, 3, 6.6, 6.0, 1.1, 1.5), W=windows(st, 3, 6.6, 6.0, 1.1, 1.5), N=windows(st, 5, 12, 5.8, 1.1, 1.5))
    s.use("fixed", st.stone)
    z = s.crepis(-8.4, 8.4, .6, 5.2, 0, 3, .4, .55, "stone")
    colonnade(s, st, (-7.6, 1.5), (7.6, 1.5), 6, 7.4, z, .56, beam=False)
    for k in (-1, 1):
        s.column(vec(k * 7.6, 3.7, z), 7.4, .56, st.order, st.column)
    layers = g.beams(st, 1.12)
    for p, q in (((-8.2, 1.5), (8.2, 1.5)), ((7.6, .9), (7.6, 15.4)), ((8.2, 15.0), (-8.2, 15.0)), ((-7.6, 15.4), (-7.6, .9))):
        s.beam_course(p, q, z + 7.4, 1.2, layers)
    top = z + 7.4 + sum(v[0] for v in layers)
    peak = pediment_roof(s, st, -8.3, 8.3, .8, 15.7, top, 3.2, True, figures=5)
    # round hall on the left, hall of columns on the right
    tholos(s, st, -11.4, -4.2, 4.1, 5.6, n=12, thick=.32, steps=2)
    mass(s, st, 11.8, 15.6, -10.6, 11.6, 5.2, roof=None, quoins=st.stone, S=[window(st, 0, 1.9)], W=[door(st, c, 1.9, 3.5) for c in (-8, -2.5, 3, 8.5)], E=windows(st, 6, 18, 2.6), N=[window(st, 0, 1.9)])
    with s.here(10.2, .5, 0, -90):
        portico(s, st, -11.1, 11.1, -1.5, 1.7, 5.2, 9, r=.32, side=0, roof=None)
    s.use("fixed", st.roof_tint)
    s.gable_roof(8.4, 15.7, -10.8, 11.8, 6.0, 2.0, "y", st.roof, .45, .5, st.wall, st.wall_tint, st.wood)
    # the bronze goddess in the middle of the square
    monument(s, .6, -6.4, t.WARRIOR, "idle.spear", 2.1, 3.4, 0, t.BRONZE, "bronze", st.stone, 2.8)
    if s.detail < 2:
        with s.at(.6, -11.6, 0, .1): t.altar(s, 1.8, 1.1, 1.1, st.stone)
        olive(s, -5.0, -11.4, 5.2, 2.1), cypress(s, -14.4, 3.4, 8.6), cypress(s, -14.0, 7.2, 7.6), cypress(s, -13.8, 11.0, 8.2)
        for x, y in ((5.4, -14.4), (8.6, -14.6), (-8.8, -14.6), (-14.6, -10.6)):
            with s.at(x, y, 0, .12, 1.1): t.pot(s, 1.1)
        with s.at(6.6, -9.4, 90, .12): t.bench(s, 2.0, st.stone, True)
        with s.at(6.6, -4.0, 90, .12): t.bench(s, 2.0, st.stone, True)
        with s.at(-3.8, -.6, 0, .12): t.stele(s, 1.9, .9, st.stone)
        with s.at(4.8, -.6, 0, .12): t.stele(s, 1.9, .9, st.stone)
        with s.at(-10.0, -10.6, 10, .12, 1.1): t.stall(s, 2.6, 1.8, 2.7)
        greenery(s, -9.4, 12.6, 1.5, 34, .3), greenery(s, 16.0, 10, 1.3), greenery(s, -15.8, -13, 1.2, 26, .3)
        shields_on(s, st, [(k * x, .88 + .0, top - .98 + .1, 0) for k in (-1, 1) for x in (1.6, 4.6)], .52)
    for k in (-1, 1):
        s.flag(vec(k * 9.4 + (.4 if k > 0 else 0), -1.2, 0), 10.5, (2.0, 4.6), 0, hang=True, emblem=st.emblem, r=.13)
        drape(s, k * 2.7, 4.5, 8.4, w=1.6, h=4.6, emblem=st.emblem)
    drape(s, 13.7, -10.75, 5.0, w=1.8, h=3.0, emblem=st.emblem)
    colours(s, st, 0, 14.2, peak - .7, 5.4, (3.8, 2.3), garrison=(0, 2.6, peak - .7, 5.4))


def centre_sparta(s, st):
    floor(s, -16, 16, -16, 16, "cobble", (.74, .68, .57), .14)
    # one heavy hall with a doric porch, two towers beside it
    mass(s, st, -9.0, 9.0, 3.2, 15.4, 8.4, roof="gable", axis="x", quoins=st.stone, frieze=False, S=[door(st, 0, 2.8, 4.8)] + [window(st, c, 5.6, 1.1, 1.3) for c in (-7, -3.6, 3.6, 7)], N=windows(st, 6, 14, 5.4), E=windows(st, 3, 8, 5.2), W=windows(st, 3, 8, 5.2), rise=3.6)
    s.use("fixed", st.stone)
    z = s.crepis(-6.2, 6.2, -2.4, 3.2, 0, 2, .42, .6, "stone")
    colonnade(s, st, (-5.3, -1.6), (5.3, -1.6), 4, 6.2, z, .66, beam=False)
    for k in (-1, 1):
        s.column(vec(k * 5.3, 1.2, z), 6.2, .66, st.order, st.column, st.column_paint)
    layers = g.beams(st, 1.3)
    for p, q in (((-6.0, -1.6), (6.0, -1.6)), ((5.3, -2.3), (5.3, 3.4)), ((-5.3, 3.4), (-5.3, -2.3))):
        s.beam_course(p, q, z + 6.2, 1.36, layers)
    pediment_roof(s, st, -6.1, 6.1, -2.4, 6.4, z + 6.2 + sum(v[0] for v in layers), 2.5, False, figures=0)
    for k in (-1, 1):
        a, b = sorted((k * 15.4, k * 9.6))
        mass(s, st, a, b, 8.6, 14.8, 12.0, roof="hip", wall=st.fort, tint=st.fort_tint, quoins=st.stone, base=(st.base, st.base_tint, 2.4), S=[window(st, 0, 4.0), window(st, 0, 9.0, 1.2, 1.4)], E=[window(st, 0, 9.0, 1.2, 1.4)], W=[window(st, 0, 9.0, 1.2, 1.4)], N=[window(st, 0, 9.0, 1.2, 1.4)])
        drape(s, (a + b) / 2, 8.45, 8.4, w=1.9, h=4.0, emblem=st.emblem)
        mass(s, st, a + (0 if k < 0 else 1.2), b - (1.2 if k < 0 else 0), -11.4, 8.6, 4.8, roof="shed" + ("E" if k < 0 else "W"), rise=1.7, skip="N", quoins=st.stone, S=[window(st, 0, 2.0)], **{("E" if k < 0 else "W"): [door(st, c, 1.9, 3.5) for c in (-7.6, -1.6, 4.4)] + [window(st, c, 2.0) for c in (-4.6, 1.4, 7.4)]}, **{("W" if k < 0 else "E"): windows(st, 5, 15, 2.8, .9, 1.0)})
        enclosure(s, st, [(a, -14.6), (b - .2, -14.6)] if k < 0 else [(a + .2, -14.6), (b, -14.6)], 2.2, .8, st.fort, st.fort_tint, "stone")
        with s.here(k * 5.6, -12.6): t.pedestal(s, 2.4, 3.4, 1.7, st.stone)
        with s.here(k * 5.6, -12.4, 1.7): t.animal(s, "lion", 1.25, st.stone, "stone")
    monument(s, 0, -8.0, t.WARRIOR, "idle.spear", 1.9, 2.6, 0, t.BRONZE, "bronze", st.stone, 2.8)
    if s.detail < 2:
        with s.at(-6.4, -6.0, 90, .12): t.spear_rack(s, 2.8, 9, 3, (1, 1, 1))
        with s.at(6.4, -6.0, -90, .12): t.spear_rack(s, 2.8, 9, 3, (1, 1, 1))
        with s.at(3.4, -4.6, 0, .12): t.armour_stand(s)
        with s.at(-3.4, -4.6, 0, .12): t.armour_stand(s)
        with s.at(-8.6, -10.6, 0, .12): t.brazier(s, 1.4)
        with s.at(8.6, -10.6, 0, .12): t.brazier(s, 1.4)
        with s.at(-8.4, 1.4, 0, .12): t.firewood(s, 2.0, 5)
        with s.at(8.2, 1.2, 0, .12): t.vases(s, 5, 1.8, .6)
        greenery(s, -15.9, 6, 1.4), greenery(s, 15.9, -8, 1.3), greenery(s, 0, 15.9, 1.4)
    shields_on(s, st, [(k * x, 3.02, 7.4, 0) for k in (-1, 1) for x in (7.8,)] + [(k * 13.0, -11.6, 4.0, 0) for k in (-1, 1)], 1.0)
    for k in (-1, 1):
        s.flag(vec(k * 8.4, -14.8, 0), 9.6, (1.9, 4.2), 0, hang=True, emblem=st.emblem, r=.13)
        drape(s, k * 2.0, 3.05, 7.6, w=1.5, h=3.8, emblem=st.emblem)
    colours(s, st, -12.5, 11.7, 14.6, 5.0, (3.8, 2.3), garrison=(12.5, 11.7, 14.6, 5.0))


def centre_macedon(s, st):
    floor(s, -16, 16, -16, 16, "paving", (.88, .82, .71), .14)
    s.use("fixed", (1, 1, 1))
    s.quad(vec(-5.4, -9.4, .17), vec(5.4, -9.4, .17), vec(5.4, 1.4, .17), vec(-5.4, 1.4, .17), "mosaic", 3, 3)
    # palace: a two storey front with a portico of two orders
    mass(s, st, -13.4, 13.4, 6.4, 15.4, 9.6, roof="gable", axis="x", rise=2.9, quoins=st.stone, frieze=True, floors=(), S=[door(st, 0, 2.8, 4.6)] + [door(st, c, 2.0, 3.6) for c in (-9.6, -5, 5, 9.6)] + windows(st, 7, 22, 6.2, 1.1, 1.7, skip=(3,)), N=windows(st, 8, 22, 6.0), E=windows(st, 3, 6, 6.0) + windows(st, 3, 6, 2.0), W=windows(st, 3, 6, 6.0) + windows(st, 3, 6, 2.0))
    portico(s, st, -12.8, 12.8, 2.6, 6.4, 5.4, 9, r=.36, side=0, roof="shed", rise=1.1)
    s.use("fixed", st.stone)
    z = .45
    s.block(-3.9, 3.9, .4, 2.8, -1, z, "stone", bevel=.05)
    colonnade(s, st, (-3.2, 1.2), (3.2, 1.2), 4, 6.8, z, .46)
    for k in (-1, 1):
        s.beam_course((k * 3.2, 6.4 if k < 0 else .7), (k * 3.2, .7 if k < 0 else 6.4), z + 6.8, .97, g.beams(st, .97))
    pediment_roof(s, st, -3.9, 3.9, .4, 7.6, z + 6.8 + 1.28, 1.7, False, figures=3)
    # low halls at both sides with open fronts
    for k in (-1, 1):
        a, b = sorted((k * 15.4, k * 11.6))
        mass(s, st, a, b, -13.6, 2.8, 4.6, roof=None, skip="", quoins=st.stone, S=[window(st, 0, 1.8)], **{("E" if k < 0 else "W"): [door(st, c, 1.9, 3.4) for c in (-5, 0, 5)]}, **{("W" if k < 0 else "E"): windows(st, 4, 12, 2.4)})
        with s.here(k * 10.4, -5.4, 0, 90 if k < 0 else -90):
            portico(s, st, -8.2, 8.2, -1.3, 1.2, 4.6, 7, r=.28, side=None, roof=None)
        s.use("fixed", st.roof_tint)
        a, b = sorted((k * 15.6, k * 9.0))
        s.gable_roof(a, b, -13.8, 3.0, 5.4, 1.7, "y", st.roof, .4, .5, st.wall, st.wall_tint, st.wood)
        with s.here(k * 4.4, -13.4): t.pedestal(s, 2.2, 3.6, 1.5, st.stone)
        with s.here(k * 4.4, -13.2, 1.5): t.animal(s, "lion", 1.25, (.86, .64, .30), "bronze")
        drape(s, (a + b) / 2 - .1 * k, -13.75, 4.8, w=1.7, h=2.9, emblem=st.emblem)
    with s.here(0, -5.0, .1): t.rider(s, 1.75, 2.8, t.BRONZE, "bronze", st.stone)
    if s.detail < 2:
        cypress(s, -7.4, -11.0, 7.6), cypress(s, 7.4, -11.0, 7.8)
        for x, y in ((-6.6, 1.2), (6.6, 1.2), (-7.6, -4.6), (7.6, -4.6)):
            with s.at(x, y, 0, .12, 1.1): t.pot(s, 1.1)
        with s.at(-2.6, -10.8, 0, .12): t.brazier(s, 1.3)
        with s.at(2.6, -10.8, 0, .12): t.brazier(s, 1.3)
        greenery(s, -15.8, 9, 1.4), greenery(s, 15.9, 6, 1.4), greenery(s, 6, 15.8, 1.3)
    for k in (-1, 1):
        s.flag(vec(k * 7.8, -14.4, 0), 10.0, (2.0, 4.4), 0, hang=True, emblem=st.emblem, r=.13)
        drape(s, k * 5.6, 6.28, 9.0, w=1.5, h=2.8, emblem=st.emblem), drape(s, k * 11.6, 6.28, 9.0, w=1.5, h=2.8, emblem=st.emblem)
    colours(s, st, -11.8, 11.0, 12.4, 5.2, (3.8, 2.3), garrison=(11.8, 11.0, 12.4, 5.2))


def centre_seleucid(s, st):
    floor(s, -16, 16, -16, 16, "brick", (.80, .66, .52), .14)
    # stepped base with the hall of the king, brick towers with blue bands
    s.use("fixed", (.84, .66, .48))
    s.block(-13.6, 13.6, 2.0, 15.6, -1.5, 1.8, "brick", cap_strip="paving")
    s.use("fixed", st.stone), s.steps(-3.6, 3.6, -1.4, 2.0, 0, 1.8, "S", "stone", .6)
    mass(s, st, -8.6, 8.6, 5.6, 15.0, 8.6, 1.8, roof="flat", base=False, parapet=1.1, coping=st.stone, merlon="steps", S=[door(st, 0, 2.8, 5.0, 0, steps=0)] + windows(st, 4, 13, 5.6, 1.1, 1.6, skip=()), N=windows(st, 6, 14, 5.4), E=windows(st, 3, 7, 5.4), W=windows(st, 3, 7, 5.4))
    band(s, -8.6, 8.6, 5.6, 15.0, 9.2, 1.0, "rosettes", st.frieze_paint, .07)
    colonnade(s, st, (-6.0, 3.2), (6.0, 3.2), 6, 6.4, 1.8, .46)
    for k in (-1, 1):
        s.beam_course((k * 6.0, 5.8 if k < 0 else 2.7), (k * 6.0, 2.7 if k < 0 else 5.8), 8.2, .97, g.beams(st, .97))
    pediment_roof(s, st, -6.7, 6.7, 2.5, 6.4, 9.5, 2.4, False, figures=3)
    for k in (-1, 1):
        a, b = sorted((k * 13.4, k * 8.8))
        mass(s, st, a, b, 3.4, 9.6, 12.4, 0, roof="flat", wall="brick", tint=st.fort_tint, base=(st.base, st.base_tint, 2.2), parapet=1.2, batter=.25, merlon="steps", coping=st.stone, S=[window(st, 0, 5.0, 1.1, 1.8), window(st, 0, 9.0, 1.1, 1.6)], E=[window(st, 0, 9.0)], W=[window(st, 0, 9.0)], N=[window(st, 0, 9.0)])
        for z in (7.4, 11.8):
            band(s, a + .2, b - .2, 3.6, 9.4, z, .9, "beasts_walking" if z < 9 else "rosettes", st.frieze_paint, .08)
        drape(s, (a + b) / 2, 3.45, 7.2, w=1.9, h=4.4, emblem=st.emblem)
        a, b = sorted((k * 15.6, k * 10.6))
        mass(s, st, a, b, -13.8, 3.4, 4.8, roof="gable", axis="y", gables=(True, False), S=[window(st, 0, 2.0)], **{("E" if k < 0 else "W"): [door(st, c, 1.9, 3.5) for c in (-5.6, 0, 5.6)] + [window(st, c, 2.0) for c in (-2.8, 2.8)]}, **{("W" if k < 0 else "E"): windows(st, 4, 12, 2.6)})
        with s.here(k * 5.0, -2.2): t.pedestal(s, 2.2, 3.6, 1.3, st.stone)
        with s.here(k * 5.0, -2.0, 1.3): t.animal(s, "bull" if k < 0 else "lion", 1.2, (.86, .64, .30), "bronze")
    with s.at(0, -9.0, 0, .1): t.fountain(s, 1.9, st.stone)
    if s.detail < 2:
        for x, y in ((-7.6, -12.6), (7.6, -12.6), (-7.8, -6.0), (7.8, -6.0)):
            with s.here(x, y, .1): t.palm_of(s, 7.6)
        with s.at(-4.4, -13.4, 20, .12, 1.1): t.stall(s, 2.6, 1.8, 2.7)
        with s.at(4.6, -13.6, -15, .12): t.cart(s, st.wood)
        with s.at(9.4, -9.2, 0, .12): t.vases(s, 5, 1.6, .6)
        greenery(s, 15.8, -4, 1.4), greenery(s, -15.9, 8, 1.4), greenery(s, -2.8, 1.4, 1.0), greenery(s, 2.8 + 2, 1.2, 1.0)
    for k in (-1, 1):
        s.flag(vec(k * 9.4, -14.6, 0), 9.6, (1.9, 4.2), 0, hang=True, emblem=st.emblem, r=.13)
    colours(s, st, -11.1, 6.5, 12.4, 6.0, (3.8, 2.3), garrison=(11.1, 6.5, 12.4, 6.0))


# Fortress and dock ------------------------------------------------------------------------------------------------------------------------------------------

def fortress(s, st, roofs=True, keep_roof="hip"):
    floor(s, -12.8, 12.8, -13.8, 13.8, st.floor[0], st.floor[1])
    slit = lambda c, z, a=.6, b=1.7: dict(c=c, z=z, w=a, h=b, look=("windows", 12), frame="none", deep=.6, sill=False)
    f, ft = st.fort, st.fort_tint
    base = (st.base, st.base_tint, 2.6)
    stones = st.stone if st.fort != "brick" else ()
    # curtain walls
    walk = 9.2
    for x0, x1, y0, y1, out in ((-9, 9, -12.2, -10.0, "S"), (-9, 9, 11.0, 13.2, "N"), (-12.2, -10.0, -10, 11, "W"), (10.0, 12.2, -10, 11, "E")):
        mass(s, st, x0, x1, y0, y1, walk, roof="flat", wall=f, tint=ft, base=base, parapet=.9, quoins=False, merlon=False, floor=("paving", st.floor[1]), skip="", **{out: [slit(c, 4.6) for c in ((-6.4, 6.4) if out == "S" else (-6, 0, 6))]})
        side = g.rim(x0, x1, y0, y1)[out]
        s.merlons(*side, walk + .9, st.merlon, 1.1, 1.4, .8, .45, f, ft)
    # corner towers
    for i, (x, y) in enumerate(((-10.4, -11.4), (10.4, -11.4), (10.4, 11.4), (-10.4, 11.4))):
        w = 2.5
        h = 13.6 if y < 0 else 14.6
        with s.here(x, y):
            mass(s, st, -w, w, -w, w, h, roof="flat", wall=f, tint=ft, base=(st.base, st.base_tint, 3.0), batter=.25, parapet=1.0, quoins=stones, merlon=False if roofs else st.merlon, S=[slit(0, 5.0), slit(0, 10.0)], E=[slit(0, 5.0), slit(0, 10.0)], N=[slit(0, 5.0), slit(0, 10.0)], W=[slit(0, 5.0), slit(0, 10.0)])
            ledge(s, -w + .25, w - .25, -w + .25, w - .25, h - .7, .4, .3, st.stone)
            if roofs:
                for a in (-1, 1):
                    for b in (-1, 1):
                        s.use("fixed", st.wood), s.bar(vec(a * (w - .5), b * (w - .5), h), vec(a * (w - .5), b * (w - .5), h + 2.6), .32, .32)
                s.use("fixed", st.roof_tint)
                s.hip_roof(-w + .4, w - .4, -w + .4, w - .4, h + 2.6, 1.9, st.roof, .8, wood=st.wood)
            if i < 2:
                drape(s, 0, -w - .02, h - 1.0, w=1.7, h=4.0, emblem=st.emblem)
            else:
                drape(s, 0, w + .02, h - 1.0, 180, 1.7, 4.0, st.emblem)
        if i < 2:
            colours(s, st, x, y, h + (4.4 if roofs else 0), 4.4 if roofs else 6.4, (3.0, 1.8))
    # gatehouse
    for k in (-1, 1):
        a, b = sorted((k * 5.2, k * 2.2))
        mass(s, st, a, b, -13.6, -9.4, 11.4, roof="flat", wall=f, tint=ft, base=base, batter=.15, parapet=1.0, quoins=stones, merlon=st.merlon, S=[slit(0, 6.4)])
        shields_on(s, st, [(k * 3.7, -13.62, 5.0, 0)], .95)
        drape(s, k * 3.7, -13.5, 11.0, w=1.5, h=3.0, emblem=st.emblem)
    s.use("fixed", ft)
    s.wall((-2.3, -12.9), (2.3, -12.9), 6.4, 11.0, f), s.wall((2.3, -9.8), (-2.3, -9.8), 6.4, 11.0, f)
    s.poly([vec(-2.3, -12.9, 11), vec(2.3, -12.9, 11), vec(2.3, -9.8, 11), vec(-2.3, -9.8, 11)], "paving")
    s.merlons((-2.2, -12.9), (2.2, -12.9), 11.0, st.merlon, 1.1, 1.4, .7, .45, f, ft)
    s.use("fixed", st.stone), s.bar(vec(-2.6, -12.95, 6.5), vec(2.6, -12.95, 6.5), .5, .7, "stone", up=Z)
    band(s, -2.3, 2.3, -12.9, -10, 7.6, .8, st.frieze, st.frieze_paint, .06, "S")
    g.leaves_of_gate(s, -2.25, 2.25, -12.3, .1, 6.2, "planks", st.wood)
    # the great house inside
    mass(s, st, -6.6, 6.6, -1.4, 9.6, 11.6, roof=keep_roof, quoins=st.stone, floors=(4.8, 8.4), frieze=False, parapet=1.2, S=[door(st, 0, 2.4, 4.0)] + windows(st, 4, 9.6, 5.8, 1.1, 1.6) + windows(st, 4, 9.6, 9.2, 1.0, 1.4), N=windows(st, 4, 9.6, 5.8) + windows(st, 4, 9.6, 9.2), E=windows(st, 3, 7, 5.8) + windows(st, 3, 7, 9.2), W=windows(st, 3, 7, 5.8) + windows(st, 3, 7, 9.2))
    band(s, -6.6, 6.6, -1.4, 9.6, 10.75, .75, st.frieze, st.frieze_paint, .05)
    portico(s, st, -4.2, 4.2, -3.8, -1.4, 4.4, 4, r=.32, side=None, rise=.8)
    if s.detail < 2:
        with s.at(-7.8, -6.4, 90): t.spear_rack(s, 2.8, 9, 3, (st.emblem, 5, st.emblem))
        with s.at(7.6, -6.4, -90): t.spear_rack(s, 2.8, 9, 3, (st.emblem, 8, st.emblem))
        with s.at(-3.6, -6.8): t.dummy(s)
        with s.at(3.8, -6.8): t.dummy(s)
        with s.at(8.2, 2.0): t.barrel(s)
        with s.at(8.4, 4.6): t.sacks(s, 4)
        with s.at(-8.2, 2.0, 90): t.firewood(s, 2.4, 5)
        with s.at(-8.4, 7.4): t.well(s, .7, .7)
        greenery(s, -5.8, -14.2, 1.1), greenery(s, 13.0, 3, 1.2), greenery(s, -13.0, -4, 1.2)
        for k in (-1, 1):
            with s.at(k * 2.5, -13.9, 0, 2.6, .9): t.torch(s, 1.6)
    drape(s, -2.5, -1.52, 9.0, w=1.5, h=3.2, emblem=st.emblem), drape(s, 2.5, -1.52, 9.0, w=1.5, h=3.2, emblem=st.emblem)
    top = {"hip": 14.0, "gable": 14.0}.get(keep_roof, 11.8)
    colours(s, st, -1.0 if keep_roof != "flat" else -5.8, 4.1, top, 5.6, (4.0, 2.4), garrison=(1.2 if keep_roof != "flat" else 5.8, 4.1, top, 5.4))


def pier(s, x0, x1, y0, y1, z=1.5, tint=(.60, .46, .32), step=3.2, rail=False):
    """A landing stage on posts; it runs along the longer side."""
    s.use("fixed", shade_of(tint, .72))
    along = y1 - y0 >= x1 - x0
    n = max(2, round(((y1 - y0) if along else (x1 - x0)) / step))
    for i in range(n + 1):
        for k in (0, 1):
            x, y = ((x0 + .25, x1 - .25)[k], y0 + .3 + (y1 - y0 - .6) * i / n) if along else (x0 + .3 + (x1 - x0 - .6) * i / n, (y0 + .25, y1 - .25)[k])
            s.pole(vec(x, y, -5.0), vec(x, y, z + (.9 if i in (0, n // 2) and s.detail < 2 else -.05)), .24, .22, "bark", s.segments(7, 5, 4))
    s.use("fixed", tint)
    if s.detail:
        s.block(x0, x1, y0, y1, z - .22, z, "planks", "TBNESW")
        return
    for a in ((x0 + .35, x1 - .35) if along else (y0 + .35, y1 - .35)):
        s.bar(vec(a, y0, z - .26) if along else vec(x0, a, z - .26), vec(a, y1, z - .26) if along else vec(x1, a, z - .26), .22, .28)
    m = round(((y1 - y0) if along else (x1 - x0)) / .52)
    for i in range(m):
        c = (y0 if along else x0) + ((y1 - y0) if along else (x1 - x0)) * (i + .5) / m
        o, e = s.chance(-.1, .1), s.chance(-.12, .12)
        s.use("fixed", shade_of(tint, s.chance(.80, 1.14)))
        s.bar(vec(x0 - .12 + o, c, z - .06) if along else vec(c, y0 - .12 + o, z - .06), vec(x1 + .12 + e, c, z - .06) if along else vec(c, y1 + .12 + e, z - .06), .47, .12, "wood", up=Z)


def dock(s, st, w=26.0, d=30.0):
    """Ship sheds and a warehouse on a quay, piers into the water; the water lies in front."""
    x, y = w / 2, d / 2
    z = 1.6
    s.use("fixed", st.base_tint)
    s.block(-x + .6, x - .6, -1.4, y - .4, -5.0, z, st.base, cap_strip="paving", bevel=.08)
    s.use("fixed", st.stone)
    s.block(-x + .3, x - .3, -1.9, -.9, -5.0, z + .12, "stone", bevel=.06, split=4)
    pier(s, -x + 1.4, -x + 5.0, -y + .6, -1.6, z), pier(s, 3.6, 7.0, -y + 1.6, -1.6, z), pier(s, 7.0, x - .8, -y + 1.8, -y + 4.8, z)
    # the warehouse and the open ship shed
    mass(s, st, -x + 1.4, .4, 5.0, y - 1.2, 5.4, z, roof="gable", axis="x", base=(st.base, st.base_tint, 1.0), quoins=st.stone, frieze=bool(st.frieze), S=[gate(st, -2.6, 3.0, 4.2, frame="wood", wood=st.wood), window(st, 1.6, 2.2), window(st, 4.4, 2.2)], W=[window(st, 0, 2.4), ], N=windows(st, 4, 9, 2.8), E=[door(st, 1.6, 1.8, 3.3, .1, steps=0)])
    for k in range(3):
        x0 = 1.4 + k * 5.0
        if k == 2:
            break
        for yy in (2.2, 6.0, 9.8, 13.2):
            for q in (x0, x0 + 5.0):
                if q == x0 and k:
                    continue
                s.column(vec(q, yy, z), 4.6, .34, "tuscan" if st.order != "wood" else "wood", st.column, st.column_paint)
        s.use("fixed", st.wood)
        for q in (x0, x0 + 5.0):
            s.bar(vec(q, 1.6, z + 4.8), vec(q, y - 1.2, z + 4.8), .36, .4)
        s.use("fixed", st.roof_tint)
        s.gable_roof(x0 - .1, x0 + 5.1, 1.6, y - 1.2, z + 5.0, 1.7, "y", st.roof, .35, .5, st.wall, st.wall_tint, st.wood)
        with s.here(x0 + 2.5, 7.2, z + .1, 0, 1.5):
            t.boat(s, 6.4, 1.9, (.62, .44, .28), "player", oars=False, swim=False)
    with s.here(-3.6, -8.2, .15, 6, 1.5): t.boat(s, 5.6, 1.7)
    with s.here(.6, -10.6, .15, -8, 1.35): t.boat(s, 4.6, 1.5, (.40, .30, .22), (.86, .80, .66))
    with s.at(-x + 7.6, 1.0, 180, z, .95): t.crane(s, 6.0, 3.0, st.wood)
    if s.detail < 2:
        with s.at(-x + 2.6, 1.4, 90, z): t.fish_rack(s, 2.4, 1.7)
        with s.at(-2.0, 2.8, 5, z): t.vases(s, 6, 2.0, .7, forms=("amphora", "amphora", "jar"))
        with s.at(-5.4, 3.6, 0, z): t.sacks(s, 5)
        with s.at(9.6, -y + 3.4, 0, z): t.crate(s, content="fish")
        with s.at(10.8, -y + 3.2, 10, z): t.barrel(s)
        with s.at(x - 1.8, 1.4, 90, z): t.net(s)
        with s.at(5.4, -4.6, 0, z): t.barrel(s)
        with s.at(5.6, -7.4, 8, z): t.crate(s, content="figs")
        with s.at(-x + 2.6, -6.6, 0, z): t.basket(s, content="fish")
        with s.at(-x + 3.0, -9.6, 0, z): t.net(s, 1.8, 1.2)
        for xx in (-9.6, -4.2, .4, 9.6):
            with s.at(xx, -1.3, 0, z): t.bollard(s)
        with s.at(-6.8, -.2, 0, z): t.anchor_(s)
    drape(s, -x + 2.6, 4.88, z + 4.8, w=1.4, h=2.7, emblem=st.emblem), drape(s, -.6, 4.88, z + 4.8, w=1.4, h=2.7, emblem=st.emblem)
    s.flag(vec(-x + 1.8, -y + 1.2, z), 7.6, (1.7, 3.4), 0, hang=True, emblem=st.emblem, r=.12), s.flag(vec(6.6, -y + 2.2, z), 7.6, (1.7, 3.4), 0, hang=True, emblem=st.emblem, r=.12)
    colours(s, st, -6, 9.2, z + 7.0, 5.0, (3.4, 2.0), garrison=(-10, 9.2, z + 7.0, 5.0))


# Theatre, gymnasium and halls --------------------------------------------------------------------------------------------------------------------------------------

def theatre(s, st, marble=None):
    """Rows of seats in a half circle, the round dancing floor and the stage house in front."""
    seat = marble or st.stone
    floor(s, -21, 21, -17, 3, "earth", (.82, .72, .56))
    r0, tiers, high, deep = 8.6, 11, .82, 1.28
    n = s.segments(56, 28, 14)
    a0, full = math.radians(-8), math.radians(196)
    if s.detail == 2:
        tiers, high, deep = 4, .82 * 11 / 4, 1.28 * 11 / 4
    profile = [(r0, 0)]
    for i in range(tiers):
        profile += [(r0 + deep * i, high * (i + 1)), (r0 + deep * (i + 1), high * (i + 1))]
    top, r1 = high * tiers, r0 + deep * tiers
    y0 = -2.6
    s.use("fixed", seat)
    s.lathe(vec(0, y0, 0), profile, "stone", n, sweep=full, start=a0, inside=True, tints=lambda k, a: shade_of(seat, .90 + .10 * ((k // 2) % 2) + .05 * math.sin(a * 17 + k)))
    s.use("fixed", st.fort_tint)                     # the wall behind
    s.lathe(vec(0, y0, 0), [(r1 + 1.0, -3), (r1 + .9, top + 1.6)], st.fort, n, sweep=full, start=a0)
    s.lathe(vec(0, y0, 0), [(r1 + .9, top + 1.6), (r1 + .3, top + 1.6), (r1 + .3, top)], st.fort, n, sweep=full, start=a0)
    s.lathe(vec(0, y0, 0), [(r1 + .4, top), (r1 - .2, top)], "paving", n, sweep=full, start=a0) if False else None
    for a in (a0, a0 + full):                        # the ends of the seats
        d = vec(math.cos(a), math.sin(a), 0)
        o = vec(0, y0, 0)
        for i in range(tiers):
            q = [o + d * (r0 + deep * i) - Z, o + d * (r0 + deep * (i + 1)) - Z, o + d * (r0 + deep * (i + 1)) + Z * high * (i + 1), o + d * (r0 + deep * i) + Z * high * (i + 1)]
            s.poly(q if a == a0 else q[::-1], st.fort)
        k = 1 if a == a0 else -1
        side = vec(-d[1], d[0], 0) * -k
        s.use("fixed", st.stone)
        for i in range(tiers if s.detail < 2 else 0):
            p = o + d * (r0 + deep * (i + .5)) + side * .22
            s.bar(p - Z * .8 - d * deep / 2 + Z * (high * (i + 1) + .1 - .2 + .8), p + d * deep / 2 - Z * .8 + Z * (high * (i + 1) - .1 + .8), .6, .5, "stone", up=Z)
        s.use("fixed", st.fort_tint)
        e = o + d * (r1 + .5)
        s.block(e[0] - 1.3, e[0] + 1.3, e[1] - 1.3, e[1] + 1.3, -2, top + 2.4, st.fort, bevel=.1)
        s.use("fixed", st.stone), s.block(e[0] - 1.5, e[0] + 1.5, e[1] - 1.5, e[1] + 1.5, top + 2.4, top + 2.8, "stone", bevel=.08)
    if s.detail < 2:                                 # stairs between the blocks
        s.use("fixed", shade_of(seat, 1.08))
        for j in range(6):
            a = a0 + full * (j + .5) / 6 if j < 6 else 0
            d = vec(math.cos(a), math.sin(a), 0)
            for i in range(tiers):
                for m in (0, 1) if s.detail == 0 else (0,):
                    p = vec(0, y0, 0) + d * (r0 + deep * i - deep * (.5 - .5 * m) + .02)
                    s.bar(p + Z * (high * (i + .25 + .5 * m) - .04), p + d * deep * .52 + Z * (high * (i + .25 + .5 * m) - .04), 1.0, high * .5, "stone", up=Z)
        for j in range(9):                           # seats of honour
            a = math.radians(20 + 140 * j / 8)
            with s.here(math.cos(a) * (r0 - 1.0), y0 + math.sin(a) * (r0 - 1.0), .1, math.degrees(a) - 90):
                s.use("fixed", (.92, .88, .80)), s.block(-.55, .55, -.5, .4, 0, .95, "marble"), s.block(-.55, .55, .2, .45, .95, 2.0, "marble"), s.block(-.6, -.42, -.5, .3, .95, 1.4, "marble"), s.block(.42, .6, -.5, .3, .95, 1.4, "marble")
    disc(s, r0 - 2.0, "paving", (.90, .84, .72), .16, 0, y0)
    s.use("fixed", (1, 1, 1))
    s.cap([vec(2.4 * math.cos(2 * math.pi * i / 24), y0 + 2.4 * math.sin(2 * math.pi * i / 24), .19) for i in range(24)], "mosaic", None, True)
    # the stage house
    mass(s, st, -12.2, 12.2, -20.6, -16.4, 5.6, roof="gable", axis="x", quoins=st.stone, frieze=False, S=[door(st, c, 2.0, 3.6) for c in (-7.6, 0, 7.6)] + [window(st, c, 2.2) for c in (-4, 4)], N=[door(st, c, 2.0, 3.8, 1.5, steps=0) for c in (-6, 0, 6)], E=[window(st, 0, 2.2)], W=[window(st, 0, 2.2)])
    s.use("fixed", (.66, .48, .32))
    s.block(-10.6, 10.6, -16.4, -12.9, -.5, 1.55, "stone", cap_strip="planks", tint=st.stone)
    with s.here(0, -12.6, 0, 180):
        colonnade(s, st, (-10.2, 0), (10.2, 0), 9, 1.7, .05, .2, plain=True)
    for k in (-1, 1):
        a, b = sorted((k * 12.6, k * 10.2))
        mass(s, st, a, b, -17.4, -12.8, 5.2, roof="gable", axis="y", quoins=st.stone, N=[door(st, 0, 1.6, 3.2)], **{("E" if k < 0 else "W"): [window(st, 0, 2.6)]})
        drape(s, k * 11.4, -12.68, 5.0, 180, 1.4, 2.2, st.emblem) if False else None
        monument(s, k * 13.8, -9.0, t.ORATOR if k < 0 else t.GODDESS, "idle.civil", 1.3, 1.8, 180, t.MARBLE, "marble", st.stone, 1.6)
        drape(s, k * 10.2, -20.72, 5.4, w=1.7, h=3.2, emblem=st.emblem)
    if s.detail < 2:
        with s.here(0, y0 - 1.8, .15): t.altar(s, 1.6, 1.6, 1.3, st.stone, fire=True)
        for x in (-15.5, 15.5):
            olive(s, x, -15.0, 4.8, 1.9)
        for x, y in ((-18, -4.0), (18.2, -4.2), (-19.6, 6.5), (19.4, 7.5)):
            greenery(s, x * 1.12, y - 1, 1.3, 30, .2)
    for a in (28, 90, 152):                          # cloths and flags on the upper rim
        d = vec(math.cos(math.radians(a)), math.sin(math.radians(a)), 0) * (r1 + .6)
        s.flag(vec(d[0], y0 + d[1], top + 1.6), 5.4, (3.0, 1.8), 15, r=.1)
        drape(s, d[0] * 1.02, y0 + d[1] * 1.02, top + 1.2, a + 90, 2.2, 5.0, st.emblem)
    s.flag(vec(0, -18.5, 7.0), 4.6, (2.6, 2.6), 20, cloth=(.93, .90, .82), part=1, r=.09)


def gymnasium(s, st):
    """A square of sand with columns on all sides, rooms behind, a pool."""
    floor(s, -14.8, 14.8, -14.8, 14.8, "paving", (.86, .80, .69), .12)
    s.use("fixed", (.88, .76, .54))
    s.poly([vec(-8.6, -8.0, .16), vec(8.6, -8.0, .16), vec(8.6, 5.6, .16), vec(-8.6, 5.6, .16)], "earth")
    mass(s, st, -14.4, 14.4, 9.6, 14.4, 5.8, roof=None, quoins=st.stone, S=[door(st, c, 2.0, 3.6) for c in (-10, -5, 0, 5, 10)], N=windows(st, 7, 24, 3.0), E=[window(st, 0, 3)], W=[window(st, 0, 3)])
    portico(s, st, -14.4, 14.4, 6.0, 9.6, 5.4, 11, r=.36, side=0, roof=None)
    s.use("fixed", st.roof_tint)
    s.gable_roof(-14.6, 14.6, 5.8, 14.5, 6.6, 2.4, "x", st.roof, .5, .5, st.wall, st.wall_tint, st.wood)
    for k in (-1, 1):
        a, b = sorted((k * 14.4, k * 11.8))
        inner, outer = ("E", "W") if k < 0 else ("W", "E")
        mass(s, st, a, b, -13.6, 6.0, 4.6, roof=None, skip="N", quoins=st.stone, S=[window(st, 0, 1.9, .9)], **{inner: [door(st, c, 1.8, 3.3) for c in (-7, -1, 5)]}, **{outer: windows(st, 5, 15, 2.4)})
        with s.here(k * 10.6, -3.8, 0, 90 if k < 0 else -90):
            portico(s, st, -9.8, 9.8, -1.3, 1.3, 4.6, 8, r=.3, side=None, roof=None)
        s.use("fixed", st.roof_tint)
        a, b = sorted((k * 14.6, k * 9.2))
        s.gable_roof(a, b, -13.8, 6.4, 5.4, 1.5, "y", st.roof, .4, .5, st.wall, st.wall_tint, st.wood, gables=(True, False))
        drape(s, k * 13.1, -13.75, 4.6, w=1.4, h=2.8, emblem=st.emblem)
    # the entrance
    colonnade(s, st, (-8.8, -13.0), (-3.0, -13.0), 4, 3.8, .12, .3), colonnade(s, st, (3.0, -13.0), (8.8, -13.0), 4, 3.8, .12, .3)
    portico(s, st, -3.2, 3.2, -14.4, -11.2, 5.6, 4, r=.36, side=1, roof=None)
    colonnade(s, st, (2.8, -11.6), (-2.8, -11.6), 4, 5.2, .35, .36)
    pediment_roof(s, st, -3.4, 3.4, -14.5, -11.1, 6.6, 1.4, True, figures=3)
    with s.at(0, 2.6, 0, .1): t.pool(s, 5.2, 2.0, st.stone, rim=.25, high=.3, lilies=False)
    for i, (x, y, a, clip) in enumerate(((-6.4, -5.8, 20, "idle.spear"), (6.4, -5.8, -20, "idle.civil"))):
        monument(s, x, y, t.NAKED, clip, 1.25, 1.6, a, t.BRONZE if i == 0 else t.MARBLE, "bronze" if i == 0 else "marble", st.stone, 1.5)
    if s.detail < 2:
        with s.at(-2.6, -3.6, 0, .15): t.dummy(s)
        with s.at(2.8, -4.0, 20, .15): t.bench(s, 1.8, st.stone, True)
        with s.at(7.6, 1.4, 90, .15): t.bench(s, 1.8, st.stone, True)
        with s.at(-7.6, 1.4, 90, .15): t.bench(s, 1.8, st.stone, True)
        with s.at(5.6, -9.6, 0, .15): t.vases(s, 5, 1.6, .5)
        with s.at(-5.4, -9.6, 0, .15): t.spear_rack(s, 2.0, 6, 2, (st.emblem, 13))
        s.use("fixed", (.62, .56, .48))
        for x, y in ((-1, -7), (0, -6.6), (.6, -7.2)):
            s.lathe(vec(x, y, .16), [(.34, 0), (.36, .08), (.05, .13)], "bronze", 10)
        olive(s, 0, -9.4 + 1.0, 4.4, 1.6) if False else None
        greenery(s, 14.9, 11, 1.4), greenery(s, -14.9, 4, 1.4), greenery(s, 6, -14.2, 1.2, 28, .3), greenery(s, -6, -14.2, 1.2, 28, .3)
    colours(s, st, 12.8, 10.2, 8.4, 5.0, (3.4, 2.0), garrison=(-12.8, 10.2, 8.4, 5.0))


def prytaneion(s, st):
    disc(s, 15.2, "paving", (.86, .80, .70), .12)
    peak = tholos(s, st, 0, -4.4, 6.6, 7.0, n=16, thick=.42, steps=3, rise=4.0)
    mass(s, st, -10.8, 10.8, 6.4, 13.0, 6.6, roof="gable", axis="x", quoins=st.stone, frieze=True, S=[door(st, 0, 2.2, 3.8), window(st, -5, 2.2), window(st, 5, 2.2), door(st, -8.6, 1.8, 3.4), door(st, 8.6, 1.8, 3.4)], N=windows(st, 6, 17, 3.2), E=[window(st, 0, 3)], W=[window(st, 0, 3)])
    portico(s, st, -7.4, 7.4, 3.8, 6.4, 4.4, 6, r=.32, side=None, rise=.8)
    for k in (-1, 1):
        monument(s, k * 9.0, -7.4, t.SAGE if k < 0 else t.GODDESS, "idle.civil", 1.3, 1.9, 0, t.MARBLE, "marble", st.stone, 1.7)
        s.flag(vec(k * 5.2, -13.2, 0), 9.4, (1.8, 4.2), 0, hang=True, emblem=st.emblem, r=.12)
        drape(s, k * 2.8, 6.28, 6.4, w=1.3, h=2.0, emblem=st.emblem) if False else None
    if s.detail < 2:
        cypress(s, -12.4, 0.6, 7.8), cypress(s, 12.4, .6, 8.2), olive(s, -11.0, -4.0 + 9, 4.6, 1.7) if False else None
        with s.at(0, -13.2, 0, .1): t.altar(s, 1.6, 1.0, 1.0, st.stone)
        for a in (200, 230, 310, 340):
            with s.at(13.2 * math.cos(math.radians(a)), 13.2 * math.sin(math.radians(a)), 0, .12, 1.05): t.pot(s, 1.1)
        with s.at(9.6, 1.6, 90, .12): t.bench(s, 2.0, st.stone, True)
        with s.at(-9.6, 1.6, 90, .12): t.bench(s, 2.0, st.stone, True)
        greenery(s, 11.2, 11.4, 1.4), greenery(s, -11.4, 10, 1.4)
    drape(s, -9.9, 6.28, 6.2, w=1.2, h=2.4, emblem=st.emblem), drape(s, 6.8, 6.28, 6.2, w=1.2, h=2.4, emblem=st.emblem)
    colours(s, st, 9.4, 9.7, 8.0, 5.0, (3.4, 2.0), garrison=(-9.4, 9.7, 8.0, 5.0))


def stoa(s, st, w=28.0, d=12.0, storeys=1, n=10, persians=False, people=True):
    """A long hall of columns; with `storeys` = 2 like the one of Attalos."""
    x, y = w / 2 - .8, d / 2 - .7
    front = -y
    floor(s, -w / 2, w / 2, -d / 2, d / 2, *st.floor)
    s.use("fixed", st.stone)
    z = s.crepis(-x, x, front, y, 0, 3 if storeys > 1 else 2, .38, .5, "stone")
    h = 5.4 if storeys == 1 else 5.2
    back = y - 4.0 if d > 13 else y - .7
    walls = [door(st, c, 1.9, 3.5, 0, steps=0) for c in [(-x + 2.6) + (2 * x - 5.2) * i / 4 for i in range(5)]]
    total = h + 1.1 if storeys == 1 else 2 * h + 2.2
    mass(s, st, -x, x, back, y, total, z, roof=None, base=False, quoins=st.stone, S=walls + ([window(st, o["c"], h + 2.4, 1.2, 1.7) for o in walls] if storeys > 1 else []), N=windows(st, 7, 2 * x - 5, 3.0))
    for k in (-1, 1):
        s.use("fixed", st.wall_tint)
        a, b = ((-x, back), (-x, front + 1.6)) if k < 0 else ((x, front + 1.6), (x, back))
        s.wall(a, b, z, z + total, st.wall, back=.4)
    deck = z
    for level in range(storeys):
        order = st.order if level == 0 else "ionic"
        r = .46 if level == 0 else .36
        if persians and level == 0:                  # figures of beaten Persians carry the beams
            for i in range(n):
                p = -x + .7 + (2 * x - 1.4) * i / (n - 1)
                s.use("fixed", st.stone), s.block(p - .75, p + .75, front + .1, front + 1.6, deck, deck + .9, "stone", bevel=.05)
                with s.here(p, front + .85, deck + .9), s.rougher(): t.person(s, PERSIAN, "idle.civil", i * .1, 1.02, shade_of(st.stone, 1.05), "stone")
                s.use("fixed", st.stone), s.block(p - .8, p + .8, front + .05, front + 1.65, deck + 4.9, deck + h, "stone")
            s.beam_course((-x, front + .85), (x, front + .85), deck + h, 1.2, g.beams(st, 1.05))
        else:
            colonnade(s, st, (-x + .7, front + .85), (x - .7, front + .85), n, h, deck, r, order, size=1.0)
        if d > 13 and s.detail < 2:                  # a second row inside
            colonnade(s, st, (-x + 2.4, (front + back) / 2 + .6), (x - 2.4, (front + back) / 2 + .6), n // 2, h, deck, r * .85, "ionic", beam=False)
        top = deck + h + 1.32
        if level < storeys - 1:
            s.use("fixed", (.66, .50, .34))
            s.block(-x + .1, x - .1, front + .4, back, top - .5, top, "planks", "TB")
            s.use("fixed", st.stone)
            for i in range(n - 1):                   # a balustrade of lattice
                a, b = -x + .7 + (2 * x - 1.4) * i / (n - 1) + .45, -x + .7 + (2 * x - 1.4) * (i + 1) / (n - 1) - .45
                s.quad(vec(a, front + .8, top), vec(b, front + .8, top), vec(b, front + .8, top + 1.5), vec(a, front + .8, top + 1.5), "diamonds"), s.quad(vec(b, front + .9, top), vec(a, front + .9, top), vec(a, front + .9, top + 1.5), vec(b, front + .9, top + 1.5), "diamonds")
                s.bar(vec(a - .1, front + .85, top + 1.55), vec(b + .1, front + .85, top + 1.55), .3, .16, "stone", up=Z)
        else:
            s.use("fixed", st.wood)
            if s.detail < 2:
                s.poly([vec(-x, y, top - .6), vec(x, y, top - .6), vec(x, front + .5, top - .6), vec(-x, front + .5, top - .6)], "planks")
        deck = top
    s.use("fixed", st.roof_tint)
    peak = s.gable_roof(-x - .1, x + .1, front + .2, y, deck, (y - front) / 2 * st.pitch, "x", st.roof, .5, .5, st.wall, st.wall_tint, st.wood)
    if s.detail < 2:
        s.use("fixed", (.86, .66, .34))
        for k in (-1, 1):
            b = vec(k * (x + .5), (front + y) / 2, peak + .1)
            for lean, long in ((0, 1.2), (-.6, .9), (.6, .9)):
                s.leaf(b, vec(0, math.sin(lean), math.cos(lean)), X * k, long, s.tint)
    m = 4 if w > 20 else 2
    for i in range(m):
        p = -x + .7 + (2 * x - 1.4) * (round((i + .5) * (n - 1) / m - .5) + .5) / (n - 1)
        drape(s, p, front + .8, z + h - .05, w=1.5, h=2.4, emblem=st.emblem)
    if people and d > 13 or w > 26 and s.detail < 2:
        q = front - .9 if d < 13 else front - 1.6
    if d > 13:
        for k in (-1, 1):
            monument(s, k * (x - 2.0), -d / 2 - .2 + .9, t.ORATOR if k < 0 else t.SAGE, "idle.civil", 1.2, 1.5, 0, t.MARBLE if k < 0 else t.BRONZE, "marble" if k < 0 else "bronze", st.stone, 1.4) if not persians else None
    if s.detail < 2:
        with s.at(x * .3, back - 1.0, 0, z): t.vases(s, 4, 1.6, .5)
        with s.at(-x * .45, back - 1.0, 0, z): t.bench(s, 1.9, st.stone, True)
        greenery(s, w / 2, y - 2, 1.3), greenery(s, -w / 2, 0, 1.3)
    colours(s, st, x - 1.4, (front + y) / 2, peak - .4, 4.8, (3.2, 1.9), garrison=(-x + 1.4, (front + y) / 2, peak - .4, 4.8))


PERSIAN = ("head.m", "neck.m", "arms.m", "tunic.long", "mantle.m", "shins.m", "feet.sandals", "hair.curly", "beard.full")


def library(s, st):
    floor(s, -14.4, 14.4, -16.8, 16.8, *st.floor)
    s.use("fixed", st.stone)
    z = s.crepis(-13.2, 13.2, -8.8, 15.8, 0, 3, .42, .55, "stone")
    mass(s, st, -12.6, 12.6, -4.6, 15.4, 8.8, z, roof=None, base=(st.base, st.base_tint, .9), quoins=st.stone, frieze=True, S=[door(st, 0, 2.6, 4.6, 0, steps=0, frame="stone", thick=.34)] + [dict(window(st, c, 1.4, 1.6, 2.8), blind=False) for c in (-9, -5, 5, 9)], N=windows(st, 6, 20, 5.2, 1.2, 1.8), E=windows(st, 5, 16, 5.2, 1.2, 1.8), W=windows(st, 5, 16, 5.2, 1.2, 1.8))
    colonnade(s, st, (-12.0, -7.9), (12.0, -7.9), 10, 7.4, z, .5)
    for k in (-1, 1):
        s.beam_course((k * 12.0, -4.6 if k < 0 else -8.4), (k * 12.0, -8.4 if k < 0 else -4.6), z + 7.4, 1.05, g.beams(st, 1.05))
    top = z + 8.8
    s.use("fixed", st.roof_tint)
    s.hip_roof(-12.8, 12.8, -8.6, 15.6, top, 4.6, st.roof, .5, wood=st.wood, crown=.62)
    q = 12.1 * .40                                   # an upper hall that brings light into the reading room
    mass(s, st, -5.2, 5.2, -1.4, 8.6, 3.4, top + 2.6, roof="hip", base=False, quoins=st.stone, S=windows(st, 4, 7.4, .9, 1.1, 1.7), N=windows(st, 4, 7.4, .9, 1.1, 1.7), E=windows(st, 4, 7, .9, 1.1, 1.7), W=windows(st, 4, 7, .9, 1.1, 1.7))
    for k in (-1, 1):
        monument(s, k * 5.6, -12.6, t.SAGE if k < 0 else t.ORATOR, "idle.civil", 1.5, 2.0, 0, t.BRONZE if k > 0 else t.MARBLE, "bronze" if k > 0 else "marble", st.stone, 2.0)
        drape(s, k * 2.7, -4.75, z + 8.0, w=1.5, h=4.4, emblem=st.emblem)
        s.flag(vec(k * 12.6, -14.4, 0), 9.6, (1.8, 4.2), 0, hang=True, emblem=st.emblem, r=.12)
    if s.detail < 2:
        with s.at(-9.6, -12.4, 0, .12): t.bench(s, 2.2, st.stone, True)
        with s.at(9.4, -12.4, 0, .12): t.bench(s, 2.2, st.stone, True)
        s.use("fixed", (.88, .80, .62))              # scrolls on a table in front of the door
        with s.at(-1.0, -6.0, 0, z): t.table(s, 1.8, .8, .8)
        for i in range(8):
            s.pole(vec(-2.0 + i * .28, -6.4, z + 1.45), vec(-2.0 + i * .28, -5.6, z + 1.45), .1, .1, "linen", 6, (True, True))
        cypress(s, -13.4, -10.2, 7.4), cypress(s, 13.4, -10.2, 7.6)
        with s.at(0, -14.4, 0, .1): t.pool(s, 2.4, 1.4, st.stone, rim=.2, high=.3)
        greenery(s, 14.4, 4, 1.4), greenery(s, -14.4, 8, 1.4), greenery(s, 4, 16.6, 1.3)
    colours(s, st, 0, 3.6, top + 7.6, 5.0, (3.6, 2.2), garrison=(-11.0, -7.4, top + 1.1, 5.4))


def gerousia(s, st):
    """The council of the old: a ring of stone seats and a small hall."""
    disc(s, 11.4, "cobble", (.74, .68, .57), .12)
    n = s.segments(40, 20, 12)
    for r, z in ((6.4, .9), (7.6, 1.7), (8.8, 2.5)):
        s.use("fixed", shade_of(st.stone, s.chance(.92, 1.05)))
        s.lathe(vec(0, -2.2, 0), [(r, 0), (r, z), (r + 1.22, z)], "stone", n, sweep=math.radians(230), start=math.radians(-115 - 180 + 90 + 90 + 0), inside=True) if False else None
        s.lathe(vec(0, -1.6, 0), [(r, .1), (r, z), (r + 1.22, z)], "stone", n, sweep=math.radians(250), start=math.radians(-35), inside=True)
    s.use("fixed", st.fort_tint)
    s.lathe(vec(0, -1.6, 0), [(10.05, -2), (10.0, 3.4), (9.5, 3.4), (9.5, 2.4)], st.fort, n, sweep=math.radians(250), start=math.radians(-35))
    for a in (-35, 215):
        d = vec(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        p = vec(0, -1.6, 0) + d * 8.2
        s.bar(vec(0, -1.6, .8) + d * 6.3, vec(0, -1.6, .8) + d * 10.05, .7, 3.6, st.fort, up=Z)
        c = vec(0, -1.6, 0) + d * 10.3
        s.block(c[0] - .8, c[0] + .8, c[1] - .8, c[1] + .8, -1, 4.0, st.fort, bevel=.08)
        with s.here(c[0], c[1], 4.0): t.vase(s, "urn", 1.4, st.stone, "stone")
    mass(s, st, -4.6, 4.6, 6.0, 11.0, 6.2, roof=None, quoins=st.stone, S=[door(st, 0, 2.2, 3.8)], N=windows(st, 2, 5, 2.6), E=[window(st, 0, 2.6)], W=[window(st, 0, 2.6)])
    portico(s, st, -4.6, 4.6, 3.4, 6.0, 5.4, 4, r=.44, side=0, roof=None)
    pediment_roof(s, st, -4.8, 4.8, 3.2, 11.1, 6.45, 1.9, True)
    monument(s, 0, -1.8, t.ORATOR, "idle.civil", 1.6, 2.2, 0, t.BRONZE, "bronze", st.stone, 2.2)
    if s.detail < 2:
        for x in (-3.4, 3.4):
            with s.at(x, -7.6, 0, .12): t.brazier(s, 1.4)
        greenery(s, 10.6, 5.4, 1.3), greenery(s, -10.8, 4.4, 1.3), greenery(s, 6.2, 10, 1.3)
    for k in (-1, 1):
        s.flag(vec(k * 5.4, -9.4, 0), 8.8, (1.7, 3.8), 0, hang=True, emblem=st.emblem, r=.12)
        drape(s, k * 1.5, 3.8, 5.2, w=1.3, h=2.2, emblem=st.emblem)
    colours(s, st, 0, 9.8, 8.0, 4.8, (3.2, 1.9), garrison=(0, 4.6, 8.0, 4.8))


def syssiton(s, st):
    """The mess of the Spartans: one long hall, tables in the open."""
    floor(s, -8.8, 8.8, -13.8, 13.8, "cobble", (.74, .68, .57), .12)
    mass(s, st, -6.6, 6.6, -5.0, 13.2, 6.4, roof="gable", axis="y", quoins=st.stone, frieze=False, S=[door(st, 0, 2.6, 4.4), window(st, -4.2, 2.2), window(st, 4.2, 2.2)], E=windows(st, 5, 14, 2.8, 1.1, 1.4), W=windows(st, 5, 14, 2.8, 1.1, 1.4), N=[door(st, 0, 2.0, 3.6)], holes=(dict(z=.6, w=1.5, h=1.2, look=("windows", 6)), None))
    portico(s, st, -6.6, 6.6, -8.0, -5.0, 4.6, 6, r=.36, side=None, rise=1.0)
    for y in (2.0, 8.0):                             # vents for the smoke of the hearths
        mass(s, st, -1.4, 1.4, y - 1.2, y + 1.2, 2.2, 7.9, roof="gable", axis="y", base=False, quoins=False, over=.4, E=[dict(c=0, z=.9, w=1.4, h=.9, look=("dark", 0), frame="none")], W=[dict(c=0, z=.9, w=1.4, h=.9, look=("dark", 0), frame="none")])
    if s.detail < 2:
        for x in (-4.8, 4.6):
            with s.at(x, -11.0, 90, .12, 1.05): t.table(s, 2.6, 1.0, .9, content=("bread",) if False else ())
            for q in (-1.5, 1.5):
                with s.at(x + q, -11.0, 90, .12, 1.0): t.bench(s, 2.4)
            with s.at(x, -11.6, 0, .12 + 1.5, .7): t.vases(s, 2, .8, .2, forms=("jar", "bowl"))
            with s.at(x, -10.2, 0, .12 + 1.5, .7): t.basket(s)
        with s.at(0, -11.4, 0, .1): t.campfire(s, .8, kettle=True)
        with s.at(7.6, -4.4, 0, .1): t.barrel(s)
        with s.at(7.6, -2.4, 0, .1): t.barrel(s)
        with s.at(-7.7, -3.0, 90, .1): t.firewood(s, 2.4, 5)
        with s.at(-2.6, -5.8, 0, .4): t.vases(s, 4, 1.4, .4)
        greenery(s, 7.4, 9, 1.3), greenery(s, -7.4, 4, 1.3)
    shields_on(s, st, [(k * 3.0, -5.1, 6.6 - 1.0, 0) for k in (-1, 1)] + [(k * 1.1, -5.68, 7.4, 0) for k in ()], .9)
    drape(s, -5.6, -5.1, 5.9 + .1, w=1.2, h=2.2, emblem=st.emblem) if False else None
    for k in (-1, 1):
        s.flag(vec(k * 7.6, -12.8, 0), 8.8, (1.7, 3.8), 0, hang=True, emblem=st.emblem, r=.12)
        drape(s, k * 6.72, -2.0, 5.8, 90 * k, 1.4, 3.0, st.emblem)
    colours(s, st, 0, 11.6, 8.4, 5.0, (3.4, 2.0), garrison=(0, -4.0, 8.4, 5.0))


# Shrines, gate of honour and wonders --------------------------------------------------------------------------------------------------------------------------------------

def shrine_round(s, st):
    disc(s, 11.4, "paving", (.86, .80, .70), .12)
    s.use("fixed", st.stone)
    for i in range(3):
        s.lathe(vec(0, 1.0, 0), [(6.4 - .6 * i, -1 if i == 0 else .4 * i - .02), (6.4 - .6 * i, .4 * (i + 1)), (.1, .4 * (i + 1))], "stone", s.segments(44, 22, 12))
    top = ring(s, st.but(order="corinthian"), 4.4, 9, 6.6, 1.2, .4, y=1.0)
    s.use("fixed", st.roof_tint)
    peak = s.cone_roof(vec(0, 1.0, 0), 4.9, top + .1, 2.6, "tiles", .5, sides=s.segments(32, 18, 10))
    s.use("fixed", t.GOLD), s.lathe(vec(0, 1.0, peak - .1), [(.5, 0), (.28, .3), (.42, .7), (.12, 1.1), (.02, 1.8)], "bronze", s.segments(10, 6, 4))
    monument(s, 0, 1.0, t.GODDESS, "idle.civil", 1.25, 1.2, 0, t.MARBLE, "marble", st.stone, 1.6) if False else None
    with s.here(0, 1.0, 1.2):
        t.pedestal(s, 1.7, None, .9, st.stone)
        with s.here(0, 0, .9): t.person(s, t.GODDESS, "idle.civil", .1, 1.15, t.MARBLE, "marble")
    if s.detail < 2:
        with s.at(0, -7.4, 0, .1): t.altar(s, 1.6, 1.0, 1.0, st.stone)
        for x in (-4.6, 4.6):
            with s.at(x, -6.2, 0, .1): t.tripod(s, 1.0)
        cypress(s, -8.6, 3.0, 7.6), cypress(s, 8.6, 3.0, 7.8), olive(s, 6.0, 8.0, 4.6, 1.8), olive(s, -6.4, 7.8, 4.4, 1.7)
        greenery(s, -9.6, -4, 1.2, 30, .4), greenery(s, 9.6, -4.6, 1.2, 30, .4)
    s.flag(vec(-2.6, -9.0, 0), 8.0, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.11), s.flag(vec(2.6, -9.0, 0), 8.0, (1.6, 3.4), 0, hang=True, emblem=st.emblem, r=.11)


def shrine_small(s, st):
    disc(s, 8.4, "gravel", (.82, .76, .66), .10)
    s.use("fixed", st.stone)
    z = s.crepis(-3.6, 3.6, -1.6, 5.4, 0, 2, .4, .5, "stone")
    mass(s, st, -3.0, 3.0, .8, 5.0, 4.6, z, roof=None, base=False, wall="stone", tint=st.stone, S=[door(st, 0, 2.0, 3.6, 0, steps=0, frame="stone")])
    colonnade(s, st, (-2.6, -1.0), (2.6, -1.0), 2, 4.6, z, .4)
    for k in (-1, 1):
        s.beam_course((k * 2.6, 5.0 if k < 0 else -1.5), (k * 2.6, -1.5 if k < 0 else 5.0), z + 4.6, .84, g.beams(st, .84))
    pediment_roof(s, st, -3.3, 3.3, -1.6, 5.2, z + 5.7, 1.4, True)
    if s.detail < 2:
        with s.at(0, -5.2, 0, .1): t.altar(s, 1.5, .9, 1.0, st.stone)
        with s.at(-4.8, -2.6, 20, .1): t.stele(s, 1.8, .8, st.stone)
        with s.at(4.6, -3.0, -20, .1): t.pot(s, 1.1)
        olive(s, 5.8, 2.8, 5.0, 2.0), greenery(s, -5.6, 2.8, 1.3, 32, .4), greenery(s, -4.4, 5.6, 1.2)
    s.flag(vec(-3.6, -5.6, 0), 7.4, (1.5, 3.2), 0, hang=True, emblem=st.emblem, r=.11)


def propylaea(s, st):
    s.use("fixed", st.stone)
    s.steps(-6.6, 6.6, -15.6, -10.6, 0, 2.0, "S", "stone", 1.0)
    z = 2.0
    s.block(-13.6, 13.6, -10.6, 15.6, -2, z, st.fort, cap_strip="paving", bevel=.08)
    for y in (-9.6, 14.4):
        with s.here(0, y, 0, 0 if y < 0 else 180):
            colonnade(s, st, (-6.0, 0), (6.0, 0), 6, 8.4, z, .66)
    for k in (-1, 1):
        s.use("fixed", st.wall_tint)
        a, b = ((-6.7, 12.6), (-6.7, -7.4)) if k < 0 else ((6.7, -7.4), (6.7, 12.6))
        s.wall(a, b, z, z + 8.5, "stone", back=.8)
        s.beam_course((k * 6.0, 14.8 if k < 0 else -10.0), (k * 6.0, -10.0 if k < 0 else 14.8), z + 8.4, 1.4, g.beams(st, 1.4))
        with s.here(0, 0): colonnade(s, st, (k * 2.4, -6.6), (k * 2.4, 1.6), 3, 8.6, z, .5, "ionic", beam=False)
        # the wings
        a, b = sorted((k * 13.2, k * 7.0))
        mass(s, st, a, b, -4.6, 6.4, 6.6, z, roof=None, base=False, wall="stone", tint=st.wall_tint, quoins=st.stone, S=[door(st, -k * .6, 1.9, 3.5, 0, steps=0), window(st, k * 1.6, 1.6)], N=[window(st, 0, 2.6)], **{("W" if k < 0 else "E"): windows(st, 3, 7, 2.6)})
        with s.here((a + b) / 2, 0, z):
            portico(s, st, -3.1, 3.1, -8.2, -4.6, 5.8, 3, r=.42, side=0, roof=None, floor_high=.2)
        s.use("fixed", st.roof_tint)
        s.gable_roof(a - (0 if k > 0 else .3), b + (0 if k < 0 else .3), -8.4, 6.6, z + 6.9, 1.7, "y", st.roof, .4, .5, "stone", st.wall_tint, st.wood, cornice=st.stone)
        drape(s, k * 4.6, 1.8, z + 7.4, w=1.8, h=4.4, emblem=st.emblem)
        with s.here(k * 8.6, -13.2): t.pedestal(s, 2.0, 3.4, 2.6, st.stone)
        with s.here(k * 8.6, -13.0, 2.6): t.animal(s, "horse", 1.15, t.BRONZE, "bronze")
    s.use("fixed", st.wall_tint)                     # the inner wall with its doors
    s.wall((-6.7, 2.4), (6.7, 2.4), z, z + 8.5, "stone", [dict(s=6.7 + c, z=z, w=w, h=h, look=("doors", 4), frame="stone", thick=.3, paint=("fixed", (.92, .70, .40))) for c, w, h in ((0, 3.0, 6.2), (-4.4, 1.9, 4.4), (4.4, 1.9, 4.4))], back=.6)
    pediment_roof(s, st, -6.9, 6.9, -10.4, 15.2, z + 8.4 + 1.85, 2.8, True, figures=5)
    colours(s, st, 0, -8.0, z + 13.0, 4.6, (3.4, 2.0))
    if s.detail < 2:
        greenery(s, 13.8, -9, 1.4), greenery(s, -13.8, -8, 1.4), greenery(s, -13.8, 9, 1.4)


def wonder_athens(s, st):
    """The temple of the maiden on its rock."""
    s.use("fixed", st.fort_tint)
    s.block(-13.6, 13.6, -21.0, 28.6, -3, 1.4, "polygonal", cap_strip="paving", bevel=.1, split=4)
    s.use("fixed", st.stone), s.steps(-5.4, 5.4, -25.6, -21.0, 0, 1.4, "S", "stone", .9)
    with s.here(0, 4.2, 1.4):
        temple(s, st, 26.0, 47.6, 8, 15, 11.4, .84, 3, figures=7, dress=False)
        for k in (-1, 1):
            for i in range(7):
                if i in (3,):
                    continue
                c = (-3 + i) * 3.25
                if k < 0:
                    drape(s, c, -21.4, 12.4, w=1.6, h=4.6, emblem=st.emblem)
    monument(s, -8.6, -22.8, t.WARRIOR, "idle.spear", 2.6, 3.6, 0, t.BRONZE, "bronze", st.stone, 3.4)
    monument(s, 8.6, -22.8, t.GODDESS, "idle.civil", 2.2, 3.6, 0, t.MARBLE, "marble", st.stone, 3.2)
    if s.detail < 2:
        with s.here(0, -26.6, .1, 0, 1.8): t.altar(s, 1.8, 1.1, 1.0, st.stone)
        cypress(s, -13.0, -25.6, 8.4), cypress(s, 13.0, -25.6, 8.6), olive(s, -11.6, -18.6 - 8, 4.4, 1.6)
        for k in (-1, 1):
            for y in (-8, 4, 16):
                greenery(s, k * 13.9, y, 1.5, 32, .2)
    for k in (-1, 1):
        s.flag(vec(k * 6.6, -20.2, 1.4), 12.0, (2.2, 5.2), 0, hang=True, emblem=st.emblem, r=.14)
    colours(s, st, 0, -16.6, 21.6, 5.4, (4.4, 2.6), garrison=(0, 24, 21.6, 5.4))


def wonder_sparta(s, st):
    """The colossus of Apollo on his throne in a walled precinct, a doric temple behind it."""
    floor(s, -17, 17, -31.4, 31.4, "cobble", (.76, .70, .59), .14)
    enclosure(s, st, [(-4.4, -30.4), (-16.6, -30.4), (-16.6, 30.8), (16.6, 30.8), (16.6, -30.4), (4.4, -30.4)][::-1], 3.6, .9, st.fort, st.fort_tint)
    for k in (-1, 1):
        mass(s, st, *sorted((k * 7.0, k * 3.4)), -31.4, -28.4, 7.4, roof="gable", axis="y", wall=st.fort, tint=st.fort_tint, quoins=st.stone, base=(st.base, st.base_tint, 2.2), S=[window(st, 0, 3.6, .8, 1.4)])
        drape(s, k * 5.2, -31.55, 7.0, w=1.8, h=4.2, emblem=st.emblem)
        with s.here(k * 14.4, 0, 0, 90 if k < 0 else -90):
            portico(s, st, -26.0, 4.0 + 22, -1.6, 1.8, 5.0, 13, r=.38, side=None, rise=1.3) if False else None
    with s.here(0, 15.4): temple(s, st, 24.0, 29.0, 6, 9, 9.6, .82, 3, figures=5, dress=False)
    # the throne and the pillar shaped god, twenty times as tall as a man looks
    s.use("fixed", st.stone)
    s.block(-7.2, 7.2, -14.6, -3.4, -1, 1.2, "stone", bevel=.08), s.block(-6.4, 6.4, -13.8, -4.0, 1.2, 2.4, "stone", bevel=.08)
    band(s, -6.0, 6.0, -13.2, -4.4, 2.4, 1.9, "battle", (.86, .66, .36), .0)
    s.use("fixed", shade_of(st.stone, 1.04)), s.block(-6.0, 6.0, -13.2, -4.4, 2.4, 4.3, "relief", "NEW", bevel=0), s.block(-6.2, 6.2, -13.4, -4.2, 4.3, 4.7, "stone", bevel=.06)
    for k in (-1, 1):
        s.use("fixed", (.86, .64, .30)), s.block(k * 4.9 - .5, k * 4.9 + .5, -12.4, -5.0, 4.7, 8.6, "bronze", bevel=.08)
        with s.here(k * 4.9, -12.0, 8.6, 0, .8): t.animal(s, "lion", 1.0, t.GOLD, "bronze")
    s.use("fixed", (.80, .58, .26)), s.block(-5.4, 5.4, -5.6, -4.8, 4.7, 14.0, "relief", bevel=.08)
    s.use("fixed", t.GOLD), s.lathe(vec(0, -5.2, 14.0), [(5.4, 0), (4.6, 1.6), (2.6, 2.8), (.1, 3.2)], "bronze", s.segments(18, 10, 6), shape=lambda k, a: .16 + .84 * abs(math.cos(a)))
    with s.here(0, -9.4, 4.7, 0, 4.0): t.person(s, COLOSSUS, "idle.spear", .1, 1.0, t.BRONZE, "bronze")
    if s.detail < 2:
        with s.here(0, -20.0, .1, 0, 2.0): t.altar(s, 2.0, 1.2, 1.0, st.stone)
        for x in (-5.6, 5.6):
            with s.here(x, -19.0, .1, 0, 1.9): t.tripod(s, 1.0)
        for k in (-1, 1):
            for y in (-25.4, -19.8, -14.2):
                monument(s, k * 12.4, y, t.WARRIOR if y != -19.8 else t.NAKED, "idle.spear", 1.3, 1.8, -90 * k, t.BRONZE if y != -19.8 else t.MARBLE, "bronze" if y != -19.8 else "marble", st.stone, 1.6)
            cypress(s, k * 14.6, -5, 9.0, 1.0), cypress(s, k * 14.4, 1.0, 8.0, 1.0), olive(s, k * 14.0, 28.6, 4.6, 1.8)
            greenery(s, k * 15.8, -10, 1.4), greenery(s, k * 9.0, -29.4, 1.2)
    for k in (-1, 1):
        s.flag(vec(k * 8.6, -16.2, 0), 13.0, (2.4, 5.6), 0, hang=True, emblem=st.emblem, r=.15)
    colours(s, st, 0, 3.4, 17.0, 5.4, (4.4, 2.6), garrison=(0, 27.6, 17.0, 5.4))


COLOSSUS = ("head.m", "neck.m", "arms.m", "gown.peplos", "feet.sandals", "helmet.attic", "crest.low", "weapon.spear")


def wonder_macedon(s, st):
    """The great altar: a base with the battle of gods and giants, stairs as wide as a street, halls of ionic columns."""
    marble = (.90, .87, .80)
    floor(s, -23.6, 23.6, -28.6, 28.6, "paving", (.86, .81, .71), .14)
    s.use("fixed", marble)
    for i in range(3):
        o = 1.2 - .6 * i
        s.block(-20.4 - o, 20.4 + o, -14.0 - o * .2, 25.4 + o, -1 if i == 0 else .45 * i, .45 * (i + 1), "stone", bevel=.05)
    z0, z1, z2 = 1.35, 2.6, 7.4
    s.block(-20.0, 20.0, -13.6, 25.0, z0, z1, "stone", bevel=.06)
    blue = (.30, .42, .60)
    wings = ((-19.6, -9.2, -13.2, 24.6), (9.2, 19.6, -13.2, 24.6), (-9.2, 9.2, 3.0, 24.6))
    for x0, x1, y0, y1 in wings:                     # the high base with its frieze of figures
        s.use("fixed", shade_of(marble, .98))
        s.block(x0, x1, y0, y1, z1, z2, "stone", "TNESW", cap_strip="paving")
    s.use("fixed", marble)
    fields = [((-19.65, -13.25), (-9.15, -13.25)), ((9.15, -13.25), (19.65, -13.25)), ((19.65, -13.25), (19.65, 24.65)), ((19.65, 24.65), (-19.65, 24.65)), ((-19.65, 24.65), (-19.65, -13.25)), ((-9.15, -13.25), (-9.15, 3.0)), ((9.15, 3.0), (9.15, -13.25))]
    for a, b in fields:
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        s.use("fixed", blue)
        s.quad(vec(*a, z1 + .5), vec(*b, z1 + .5), vec(*b, z2 - .7), vec(*a, z2 - .7), "battle", max(1, round(long / 4)))
        s.use("fixed", marble)
        out = vec(b[1] - a[1], -(b[0] - a[0]), 0) / long
        for z, h in ((z1 + .25, .5), (z2 - .45, .5), (z2 - .05, .35)):
            s.bar(vec(*a, z) + out * .1, vec(*b, z) + out * .1, .5 + (.3 if z > z2 - .2 else 0), h, "stone", up=Z)
        if s.detail == 0 and long > 9:               # some figures stand out of it
            n = round(long / 3.4)
            for i in range(n):
                q = (i + .5) / n
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                with s.here(a[0] + (b[0] - a[0]) * q + out[0] * .16, a[1] + (b[1] - a[1]) * q + out[1] * .16, z1 + .5, ang + s.chance(-30, 30), .90), s.rougher(2):
                    t.person(s, (t.NAKED, t.WARRIOR, t.GODDESS, t.HERO)[i % 4], ("idle.spear", "idle.civil")[i % 2], s.chance(), 1.0, (.93, .90, .84), "marble")
    s.use("fixed", marble)
    s.steps(-9.1, 9.1, -13.4, 3.0, z1, z2, "S", "stone", n=14 if s.detail == 0 else 7)
    s.steps(-9.1, 9.1, -16.4, -13.4, 0, z1, "S", "stone")
    # the halls of columns on top
    h, r = 5.4, .36
    layers = g.beams(st, .85)
    lines = [((-18.9, -12.5), (-9.9, -12.5), 6), ((9.9, -12.5), (18.9, -12.5), 6), ((18.9, -12.5), (18.9, 23.9), 20), ((18.9, 23.9), (-18.9, 23.9), 20), ((-18.9, 23.9), (-18.9, -12.5), 20), ((-9.9, -12.5), (-9.9, 3.8), 9), ((9.9, 3.8), (9.9, -12.5), 9), ((-9.9, 3.8), (9.9, 3.8), 11)]
    for a, b, n in lines:
        with s.rougher(): colonnade(s, st, a, b, n if s.detail < 2 else max(3, n // 2), h, z2 + .05, r, "ionic", size=.85)
    for x0, x1, y0, y1 in ((-16.6, -12.2, -10.0, 21.6), (12.2, 16.6, -10.0, 21.6), (-12.2, 12.2, 7.0, 21.6)):
        s.use("fixed", st.wall_tint)
        for side, (a, b) in g.rim(x0, x1, y0, y1).items():
            if (x0 == -12.2 and side in "EW"):
                continue
            s.wall(a, b, z2, z2 + h + .6, "stone")
    band(s, -12.2, 12.2, 7.0, 21.6, z2 + h - .6, .8, "palmettes", st.frieze_paint, .05, "S")
    top = z2 + h + 1.12 + .05
    s.use("fixed", st.roof_tint)
    s.gable_roof(-19.4, -9.4, -13.0, 24.4, top, 1.9, "y", st.roof, .4, .3, "stone", blue, st.wood, rafters=False, cornice=marble)
    s.gable_roof(9.4, 19.4, -13.0, 24.4, top, 1.9, "y", st.roof, .4, .3, "stone", blue, st.wood, rafters=False, cornice=marble)
    s.gable_roof(-12.4, 12.4, 3.2, 24.4, top, 3.2, "x", st.roof, .4, .1, "stone", blue, st.wood, rafters=False, gables=(False, False))
    s.use("fixed", (1, 1, 1))
    s.poly([vec(-7.4, -25.4, .17), vec(7.4, -25.4, .17), vec(7.4, -18.0, .17), vec(-7.4, -18.0, .17)], "mosaic")
    for k in (-1, 1):
        with s.here(k * 14.4, -21.4, .1, 0): t.rider(s, 2.1, 3.4, t.BRONZE, "bronze", marble)
        s.flag(vec(k * 9.6, -17.6, 0), 14.0, (2.6, 6.0), 0, hang=True, emblem=st.emblem, r=.16)
        drape(s, k * 14.4, -13.45, z2 - .8, w=2.0, h=3.6, emblem=st.emblem)
        for x in (4.4, 7.6):
            drape(s, k * x, 3.55, z2 + h, w=1.4, h=3.2, emblem=st.emblem)
        with s.here(k * 14.4, -12.4, top + 1.9, 0, .8): t.animal(s, "horse", 1.0, t.GOLD, "bronze")
    if s.detail < 2:
        with s.here(0, -21.6, .1, 0, 2.2): t.altar(s, 2.2, 1.3, 1.1, marble)
        for k in (-1, 1):
            for y in (-9, 0, 9, 18):
                cypress(s, k * 22.6, y, 7.6 + s.chance(-.6, .9), .9)
    colours(s, st, 0, 14, top + 3.0, 6.0, (4.6, 2.8), garrison=(-14.4, 20, top + 1.8, 5.4))


def house_spartan(s, st, variant=0):
    """Low houses of rough stone behind a wall; nothing that shines."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.6, 7.6, -7.4, 7.4, "earth", (.76, .65, .50))
    a, b = xs(-7, 3.4)
    mass(s, st, a, b, 1.6, 7.2, 5.0, roof="gable", axis="x", quoins=st.stone, S=[door(st, 1.0 * m, 1.9, 3.5), window(st, -2.6 * m, 2.1)], N=windows(st, 3, 7, 2.4, .9, 1.0), E=[window(st, 0, 2.4)], W=[window(st, 0, 2.4)])
    a, b = xs(3.4, 7.2)
    if variant < 2:
        mass(s, st, a, b, -5.4, 7.2, 4.0, roof="shed" + ("W" if m > 0 else "E"), rise=1.6, quoins=st.stone, S=[window(st, 0, 1.9, .9, 1.1)], **{("W" if m > 0 else "E"): [door(st, -3.6, 1.8, 3.2), window(st, -1.0, 1.9)]}, **{("E" if m > 0 else "W"): windows(st, 2, 6, 2.2, .8, .9)})
    else:
        mass(s, st, a, b, 2.0, 6.8, 9.0, roof="hip", wall=st.fort, tint=st.fort_tint, quoins=st.stone, S=[window(st, 0, 6.2)], N=[window(st, 0, 6.2)], E=[window(st, 0, 6.2)], W=[window(st, 0, 7.0, .9, 1.1)])
        posts(s, st, *xs(3.6, 7.0), -2.4, 3.2, 2)
        s.use("fixed", st.roof_tint), s.shed_roof(*xs(3.4, 7.2), -2.4, 2.0, 3.5, 4.7, "S", st.roof, .4, st.wood)
    c, d = xs(-7.2, 3.4 if variant < 2 else 7.2)
    enclosure(s, st, [(c, 1.8), (c, -7.0), (-2.4 * m - 1.4, -7.0)] if m > 0 else [(2.4 + 1.4, -7.0), (d, -7.0), (d, 1.8)], 2.3, .7, st.base, st.base_tint, "stone", base=False)
    e = (3.4 if variant < 2 else 7.0) * m
    enclosure(s, st, [(-2.4 * m + 1.4, -7.0), (e, -7.0)] + ([(e, -5.4)] if variant < 2 else [(e, 2.0)]) if m > 0 else ([(e, -5.4)] if variant < 2 else [(e, 2.0)]) + [(e, -7.0), (2.4 - 1.4, -7.0)], 2.3, .7, st.base, st.base_tint, "stone", base=False)
    clutter(s, st, [("firewood", -5.4 * m, .4, 0), ("vases", -1.6 * m, .6, 0), ("millstone", -5.0 * m, -4.6, 0), ("bench", 1.8 * m, .7, 0), ("trough", .6 * m, -5.6, 0), ("barrel", 2.4 * m, -3.8, 0), ("olives", -.6 * m, -3.4, 0)])
    if s.detail < 2:
        with s.at(-3.2 * m, .9, 0, .1): t.spear_rack(s, 1.3, 4, 1, (1,))
        greenery(s, -7.6 * m, -2.0, 1.1, 24, .06), greenery(s, 4.6 * m, -7.6, 1.0, 22, .06), olive(s, -4.8 * m, -2.4, 4.6, 1.7) if variant == 2 else None
    shields_on(s, st, [(-1.4 * m, 1.48, 4.2, 0)], .75)
    drape(s, 2.8 * m, 1.48, 4.8, w=1.0, h=2.4, emblem=st.emblem)
    colours(s, st, -6.2 * m, 4.4, 6.4, 4.2, (2.4, 1.5), garrison=(1.8 * m, 4.4, 6.4, 4.0))


def house_babylon(s, st, variant=0):
    """Houses of the Seleucid towns: mud brick, flat roofs to sleep on, a tiled upper room."""
    m = -1 if variant % 2 else 1
    xs = lambda a, b: tuple(sorted((a * m, b * m)))
    floor(s, -7.4, 7.4, -7.6, 7.6, "earth", (.84, .72, .54))
    merlon = "steps" if variant == 2 else False
    a, b = xs(-7, 7)
    mass(s, st, a, b, .6, 7.4, 4.6, roof="flat", merlon=merlon, coping=st.stone if not merlon else None, S=[door(st, .4 * m, 2.0, 3.6), window(st, -4.6 * m, 2.0), window(st, 4.4 * m, 2.0, awning=(2.5, 1.6, .6))], N=windows(st, 4, 10, 2.4, .9, 1.1), E=[window(st, 0, 2.2)], W=[window(st, 0, 2.2)])
    a, b = xs(-7, -1.4)
    if variant == 0:
        mass(s, st, a, b, 1.4, 7.2, 3.6, 4.6, roof="gable", axis="y", base=False, S=[window(st, 0, 1.2)], E=[door(st, -.6, 1.6, 3.0, 0, steps=0)] if m > 0 else [window(st, 0, 1.2)], W=[window(st, 0, 1.2)] if m > 0 else [door(st, -.6, 1.6, 3.0, 0, steps=0)], N=[window(st, 0, 1.2)])
    elif variant == 1:
        mass(s, st, a, b, 2.4, 7.4, 3.8, 4.6, roof="flat", base=False, coping=st.stone, S=[window(st, 0, 1.2)], E=[window(st, 0, 1.2)] if m > 0 else [door(st, -1, 1.6, 3.0, 0, steps=0)], W=[door(st, -1, 1.6, 3.0, 0, steps=0)] if m > 0 else [window(st, 0, 1.2)], N=[window(st, 0, 1.2)])
        band(s, a, b, 2.4, 7.4, 8.2, .7, st.frieze, st.frieze_paint, .05)
    else:
        with s.at(-3.4 * m, 4.4, 0, 4.6): t.pergola(s, 3.2, 2.4, 1.9, st.wood, False)
        s.use("player"), s.awning(vec(-6.0, 5.8, 8.0) if m > 0 else vec(.8, 5.8, 8.0), X, 5.2, 4.2, .5, posts=False, fringe=.4)
    band(s, *xs(-7, 7), .6, 7.4, 4.1, .55, st.frieze, st.frieze_paint, .05, "SEW")
    a, b = xs(3.0, 7)
    mass(s, st, a, b, -6.8, .6, 3.8, roof="flat", merlon=False, coping=st.stone, skip="N", S=[window(st, 0, 1.9, .9, 1.1)], **{("W" if m > 0 else "E"): [door(st, -.6, 1.7, 3.2)]}, **{("E" if m > 0 else "W"): windows(st, 2, 3.6, 2.0, .8, .9)})
    enclosure(s, st, [(-6.8, .6), (-6.8, -6.6), (-3.2, -6.6)] if m > 0 else [(3.2, -6.6), (6.8, -6.6), (6.8, .6)], 2.6, .6, coping="stone"), enclosure(s, st, [(-.6, -6.6), (3.0, -6.6)] if m > 0 else [(-3.0, -6.6), (.6, -6.6)], 2.6, .6, coping="stone")
    s.use("fixed", st.wood)
    s.bar(vec(-3.6 * m, -6.6, 3.0), vec(-.2 * m, -6.6, 3.0), .5, .3), s.block(-3.3 * m - .25, -3.3 * m + .25, -6.9, -6.3, 0, 2.9, "wood"), s.block(-.5 * m - .25, -.5 * m + .25, -6.9, -6.3, 0, 2.9, "wood")
    with s.at(1.7 * m, .0, 0, .1): t.ladder(s, 3.6, .3)
    clutter(s, st, [("vases", -2.2 * m, -.3, 0), ("oven", -5.2 * m, -4.8, 0), ("bench", -4.6 * m, -.1, 0), ("sacks", 1.4 * m, -4.6, 0), ("flowers", -6.0 * m, -2.4, 0)])
    if s.detail < 2:
        with s.here(-1.4 * m, -3.6, .1): t.palm_of(s, 7.2) if variant != 1 else None
        with s.at(5.0 * m, -3.4, 0, 3.9): t.rug(s, 1.3, 1.9)
        with s.at(4.4 * m, 4.4, 0, 4.6): t.vases(s, 3, 1.2, .4, forms=("jar", "amphora"))
        with s.at(5.8 * m, 5.8, 0, 4.6): t.laundry(s, 1.8, 1.5)
        greenery(s, 7.4 * m, -7.0, 1.1, 24, .3), greenery(s, -7.4 * m, -3.0, 1.1, 24, .3)
    drape(s, 5.0 * m, -6.92, 4.4, w=1.4, h=2.4, emblem=st.emblem)
    colours(s, st, 6.4 * m, 6.6, 4.6, 6.2, (2.4, 1.5), garrison=(-6.2 * m, 6.6, 8.2 if variant != 2 else 4.6, 4.6))


# What belongs to whom -------------------------------------------------------------------------------------------------------------------------------------------------

work("athenians/centre", HELLAS)(centre_athens), look("structures/athenians/civil_centre", "athenians/centre")
work("athenians/temple", HELLAS)(temple_greek), look("structures/athenians/temple", "athenians/temple")
work("athenians/fortress", HELLAS)(fortress), look("structures/athenians/fortress", "athenians/fortress")
work("athenians/dock", HELLAS)(dock), look("structures/athenians/dock", "athenians/dock")
work("athenians/theatre", HELLAS)(theatre), look("structures/athenians/theater", "athenians/theatre")
work("athenians/gymnasium", HELLAS)(gymnasium), look("structures/athenians/gymnasium", "athenians/gymnasium")
work("athenians/prytaneion", HELLAS)(prytaneion), look("structures/athenians/prytaneion", "athenians/prytaneion")
work("hellenes/stoa", HELLAS)(stoa), look("special/greek_stoa", "hellenes/stoa")
work("hellenes/stoa_great", HELLAS, 29.0, 17.0, 2)(stoa), look("special/greek_stoa_great", "hellenes/stoa_great")
work("hellenes/wonder", HELLAS)(wonder_athens), look("structures/hellenes/temple_epic", "hellenes/wonder")
work("hellenes/propylaea", HELLAS)(propylaea), look("structures/hellenes/propylaea", "hellenes/propylaea")
work("hellenes/shrine_01", HELLAS)(shrine_round), look("structures/hellenes/shrine_01", "hellenes/shrine_01")
work("hellenes/shrine_02", HELLAS)(shrine_small), look("structures/hellenes/shrine_02", "hellenes/shrine_02")

SHARED = [("storehouse", "storehouse", "storehouse"), ("farmstead", "farmstead", "farmstead"), ("corral", "corral", "corral"), ("forge", "blacksmith", "forge"), ("market", "market", "market"), ("barracks", "barracks", "barracks"), ("range", "range", "range"), ("stable", "stable", "stable"), ("arsenal", "workshop", "arsenal")]
import hellenes as h  # noqa: E402

MAKERS = {"storehouse": h.storehouse, "farmstead": h.farmstead, "corral": h.corral, "forge": h.forge, "market": h.market, "barracks": h.barracks, "range": h.archery, "stable": h.stable, "arsenal": h.arsenal, "sentry": h.sentry, "tower": h.tower}


def simple(folder, st, **changes):
    for name, actor, maker in SHARED:
        work(f"{folder}/{name}", changes.get(name + "_style", st), **changes.get(name, {}))(MAKERS[maker]), look(f"structures/{folder}/{actor}", f"{folder}/{name}")


simple("spartans", SPARTA, corral=dict(wall=True), barracks=dict(storeys=1))
for i in range(3):
    work(f"spartans/house_{i}", SPARTA, i)(house_spartan)
look("structures/spartans/house", *[[f"spartans/house_{i}"] for i in range(3)])
work("spartans/centre", SPARTA)(centre_sparta), look("structures/spartans/civic_center", "spartans/centre")
work("spartans/tower", SPARTA)(h.tower), look("structures/spartans/defense_tower", "spartans/tower")
work("spartans/tower_bolt", SPARTA, "bolt")(h.tower), look("structures/spartans/tower_bolt", "spartans/tower_bolt")
work("spartans/sentry", SPARTA)(h.sentry), look("structures/spartans/sentry_tower", "spartans/sentry")
work("spartans/dock", SPARTA, 24.0, 30.0)(dock), look("structures/spartans/dock", "spartans/dock")
work("spartans/fortress", SPARTA, keep_roof="gable")(fortress), look("structures/spartans/fortress", "spartans/fortress")
work("spartans/gerousia", SPARTA)(gerousia), look("structures/spartans/gerousia", "spartans/gerousia")
work("spartans/stoa_b", SPARTA, 28.0, 14.0, 1, 9, True)(stoa), look("structures/spartans/stoa_b", "spartans/stoa_b")
work("spartans/stoa", SPARTA, 27.0, 23.0, 1, 9)(stoa), look("structures/spartans/stoa", "spartans/stoa")
work("spartans/syssiton", SPARTA)(syssiton), look("structures/spartans/syssiton", "spartans/syssiton")
work("spartans/temple", SPARTA, 19.0, 37.0, front=6, side=11, h=8.4, r=.72, figures=0)(temple_greek), look("structures/spartans/temple", "spartans/temple")
work("spartans/theatre", SPARTA)(theatre), look("structures/spartans/theater", "spartans/theatre")
work("spartans/wonder", SPARTA)(wonder_sparta), look("structures/spartans/wonder", "spartans/wonder")

work("macedonians/barracks", MAKEDON)(h.barracks), look("structures/macedonians/barracks", "macedonians/barracks")
work("macedonians/centre", MAKEDON)(centre_macedon), look("structures/macedonians/civic_centre", "macedonians/centre")
work("macedonians/dock", MAKEDON)(dock), look("structures/macedonians/dock", "macedonians/dock")
work("macedonians/fortress", MAKEDON.but(merlon="capped"), keep_roof="gable")(fortress), look("structures/macedonians/fortress", "macedonians/fortress")
work("macedonians/library", MAKEDON)(library), look("structures/macedonians/library", "macedonians/library")
work("macedonians/temple", MAKEDON, 19.0, 31.5, front=6, side=10, h=8.8, r=.52)(temple_greek), look("structures/macedonians/temple", "macedonians/temple")
work("macedonians/theatre", MAKEDON)(theatre), look("structures/macedonians/theater", "macedonians/theatre")
work("macedonians/wonder", MAKEDON)(wonder_macedon), look("structures/macedonians/wonder", "macedonians/wonder")

simple("seleucids", SELEUKID)
for i in range(3):
    work(f"seleucids/house_{i}", SELEUKID, i)(house_babylon)
look("structures/seleucids/house", *[[f"seleucids/house_{i}"] for i in range(3)])
work("seleucids/centre", SELEUKID)(centre_seleucid), look("structures/seleucids/civic_center", "seleucids/centre")
work("seleucids/tower", SELEUKID)(h.tower), look("structures/seleucids/scout_tower", "seleucids/tower")
work("seleucids/tower_artillery", SELEUKID, "artillery")(h.tower), look("structures/seleucids/tower_artillery", "seleucids/tower_artillery")
work("seleucids/sentry", SELEUKID)(h.sentry), look("structures/seleucids/wooden_tower", "seleucids/sentry")
work("seleucids/outpost", SELEUKID)(h.outpost), look("structures/seleucids/outpost", "seleucids/outpost")
work("seleucids/dock", SELEUKID)(dock), look("structures/seleucids/dock", "seleucids/dock")
work("seleucids/fortress", SELEUKID, roofs=False, keep_roof="flat")(fortress), look("structures/seleucids/fortress", "seleucids/fortress")
work("seleucids/library", SELEUKID.but(emblem=35))(library), look("structures/seleucids/library", "seleucids/library", scale=.88)
work("seleucids/temple", SELEUKID, 19.0, 31.5, front=6, side=10, h=8.8, r=.52)(temple_greek), look("structures/seleucids/temple", "seleucids/temple")
for kind, long, flags in (("long", 35, 2), ("medium", 22, 1), ("short", 12, 1)):
    work(f"seleucids/wall_{kind}", SELEUKID.but(more={"wall_band": "rosettes"}), long, 10.4, flags=flags)(h.wall_piece), look(f"structures/seleucids/wall_{kind}", f"seleucids/wall_{kind}")
work("seleucids/wall_tower", SELEUKID, walk=10.4, h=15.6)(h.wall_tower), look("structures/seleucids/wall_tower", "seleucids/wall_tower")
work("seleucids/wall_gate", SELEUKID, 35.0, 10.6, h=8.0, w=3.8)(h.wall_gate), look("structures/seleucids/wall_gate", "seleucids/wall_gate")
