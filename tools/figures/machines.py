"""Chariots, carts and siege engines, built from beams, planks, wheels and ropes.

Lengths are units of the game; the front looks towards -y. The bones of a machine are numbered from 0, recipes move them
behind those of the people and animals with the option `bone`.
"""
import math

import numpy as np

from mesh import Part
from rig import frame, place, turn, unit, vec

MACHINES = {}
WOOD, DARK, PALE, OLD = (.66, .48, .30), (.42, .28, .17), (.82, .66, .45), (.56, .46, .35)
IRON, ROPE = (.45, .46, .48), (.80, .66, .44)
EYE = np.eye(3)


def machine(name):
    def keep(make):
        MACHINES[name] = make
        return make
    return keep


def beam(s, a, b, wide, thick=None, strip="wood", bevel=.02, up=None):
    """A squared timber between two points."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    way = b - a
    length = float(np.linalg.norm(way))
    helper = up if up is not None else (vec(0, 0, 1) if abs(way[2]) < .9 * length else vec(0, 1, 0))
    x = unit(np.cross(helper, way))
    m = np.column_stack((x, np.cross(unit(way), x), unit(way)))
    s.box(place(m, a), (wide, thick or wide, length), strip, bevel=min(bevel, wide * .2))


def ring(s, centre, r_in, r_out, width, segments, strip="wood", inner=True):
    """A flat ring that turns around the x axis: the rim of a wheel."""
    n = segments
    circle = lambda r, x: [vec(centre[0] + x, centre[1] + r * math.cos(2 * math.pi * j / n), centre[2] + r * math.sin(2 * math.pi * j / n)) for j in range(n + 1)]
    w = width / 2
    along = lambda r: [2 * math.pi * r * j / n for j in range(n + 1)]
    def band(a, b, flip, r):
        s.rows([a, b], [[s.strip(strip, u, v) for u in along(r)] for v in (.1, .6)], flip=flip)
    band(circle(r_out, -w), circle(r_out, w), False, r_out)
    band(circle(r_out, w), circle(r_in, w), False, r_out)
    band(circle(r_in, -w), circle(r_out, -w), False, r_out)
    if inner:
        band(circle(r_in, w), circle(r_in, -w), False, r_in)


def wheel(s, x, y, z, radius, spokes, width=.14, bone=0, tint=WOOD, tire=IRON, hub=.16, studs=0, cap="bronze", solid=False, scythe=0.0, second=None):
    """A wheel at x, standing on the ground if z equals its radius. What is drawn afterwards belongs to the body again."""
    side = 1 if x > 0 else -1
    c = vec(x, y, z)
    n = s.segments(28, 16, 10)
    s.use("fixed", tint, bone)
    if solid:                       # three planks held by two battens
        ring(s, c, .02, radius * .97, width, n)
        s.use("fixed", tuple(v * .75 for v in tint), bone)
        if s.detail < 2:
            for dy in (-.42, .42):
                beam(s, c + vec(side * width * .55, dy * radius, -radius * .82), c + vec(side * width * .55, dy * radius, radius * .82), .12 * radius, .05)
    else:
        ring(s, c, radius * .82, radius * .965, width, n)
        count = spokes if s.detail == 0 else max(4, spokes // (2 if spokes > 8 else 1)) if s.detail == 1 else min(spokes, 6)
        thick = min(.055, 1.0 / spokes) * (1.0 if s.detail == 0 else spokes / count) * radius / .98
        for i in range(count):
            a = 2 * math.pi * (i + .5) / count
            d = vec(0, math.cos(a), math.sin(a))
            if second:
                s.use("fixed", tint if i % 2 else second, bone)
            s.rod(c + d * hub * .8, c + d * radius * .84, thick * 1.15, thick * .8, "wood", s.segments(6, 4, 3), caps=False)
    s.use("fixed", tire, bone)
    ring(s, c, radius * .955, radius, width * 1.08, n, "iron", inner=False)
    if studs and s.detail == 0:
        for i in range(studs):
            a = 2 * math.pi * i / studs
            d = vec(0, math.cos(a), math.sin(a))
            s.box(place(frame(d, vec(1, 0, 0)), c + d * radius * .99), (.05, .05, .035), "iron")
    s.use("fixed", tuple(v * .8 for v in tint), bone)
    out = vec(side, 0, 0)
    m = place(frame(out, vec(0, 0, 1)), c - out * width * .9)
    s.tube(m, [(0, hub * .7, hub * .7), (width * .5, hub, hub), (width * 1.3, hub, hub), (width * 2.0, hub * .62, hub * .62)], "wood", s.segments(12, 8, 5), cap=(True, True))
    s.use("metal", None, bone)
    s.tube(place(m[:3, :3], c + out * width * 1.05), [(0, hub * .74, hub * .74), (.05, hub * .7, hub * .7), (.10, hub * .3, hub * .3), (.11, .004, .004)], cap, s.segments(12, 8, 5))
    if scythe:
        a = c + out * width * 1.2
        s.use("fixed", (.62, .64, .66), bone)
        blade = [a, a + out * scythe * .5 + vec(0, -.05, .02), a + out * scythe + vec(0, -.22, .06)]
        s.rows([[p + vec(0, -w, 0) for p, w in zip(blade, (.03, .08, .0))], [p + vec(0, w, .01) for p, w in zip(blade, (.03, .05, .0))]], [[s.strip("iron", i * .4, v) for i in range(3)] for v in (.1, .6)], flip=side > 0)
        s.rows([[p + vec(0, -w, -.004) for p, w in zip(blade, (.03, .08, .0))], [p + vec(0, w, .006) for p, w in zip(blade, (.03, .05, .0))]], [[s.strip("iron", i * .4, v) for i in range(3)] for v in (.1, .6)], flip=side < 0)
    s.use(bone=0)


def wall(s, path, low, high, outside="main", inside="fixed", strip="wool", inner_strip="wood", thick=.06, rail=.05, border=None, inner_tint=WOOD, rail_slot=("fixed", DARK), band=.18):
    """An upright wall along `path` (points x, y; going around counterclockwise when seen from above has the outside right)."""
    pts = [vec(p[0], p[1], 0) for p in path]
    n = len(pts)
    normals = []
    for i in range(n):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        d = unit(b - a)
        normals.append(vec(d[1], -d[0], 0))
    tops = [high(i / (n - 1)) if callable(high) else high for i in range(n)]
    walked = np.cumsum([0] + [float(np.linalg.norm(b - a)) for a, b in zip(pts, pts[1:])])
    out_low, out_high = [p + vec(0, 0, low) for p in pts], [p + vec(0, 0, t) for p, t in zip(pts, tops)]
    in_low, in_high = [p - q * thick for p, q in zip(out_low, normals)], [p - q * thick for p, q in zip(out_high, normals)]
    s.use(*outside if isinstance(outside, tuple) else (outside,))
    s.rows([out_high, out_low], [[s.strip(strip, u, v) for u in walked] for v in (0, .98)], flip=True)
    s.use(*inside if isinstance(inside, tuple) else (inside, inner_tint))
    s.rows([in_high, in_low], [[s.strip(inner_strip, u, v) for u in walked] for v in (0, .98)])
    if border and s.detail < 2:
        s.use("second")
        lift = [q * .012 for q in normals]
        for a, down in ((out_high, -band), (out_low, band)):
            one = [p + l for p, l in zip(a, lift)]
            two = [p + vec(0, 0, down) for p in one]
            pair = (one, two) if down < 0 else (two, one)
            s.rows(list(pair), [[s.strip(border, u, v) for u in walked] for v in (0, 1)], flip=True)
    if rail:
        s.use(*rail_slot)
        s.sweep([(a + b) / 2 for a, b in zip(out_high, in_high)], rail, "wood", s.segments(8, 5, 4), up=vec(.01, 0, 1))
    return out_low, out_high


def bow_front(wide, back, front, steps, round_=.55):
    """The outline of a car open at the back: from the back left around the front to the back right."""
    pts = [(-wide, back)]
    for i in range(steps + 1):
        a = math.pi * i / steps
        c, d = math.cos(a), math.sin(a)
        pts.append((-wide * (abs(c) ** round_) * (1 if c > 0 else -1), front + (1 - d ** .8) * (back - front) * .55))
    pts.append((wide, back))
    return pts


AXLE, HEIGHT, SPAN = 1.95, .98, {2: 1.05, 4: .92}


def draught(s, count, front=.95, start=1.05, bone=3, reins=True, gold=True, tint=WOOD):
    """Pole, yoke, traces and reins."""
    span = SPAN[count]
    s.use("fixed", tint, 0)
    y = -2.72
    path = [vec(0, front + .9, start - .05), vec(0, front, start), vec(0, .1, start + .20), vec(0, -1.0, 2.05), vec(0, -2.0, 2.95), vec(0, y - .25, 3.32)]
    s.sweep(path, [.075, .080, .072, .064, .056, .045], "wood", s.segments(8, 6, 4))
    half = span * (1.45 if count == 2 else 3.35)
    s.sweep([vec(x * half, y, 3.42 + .10 * math.cos(x * math.pi * (2 if count == 2 else 4)) - .05) for x in np.linspace(-1, 1, s.segments(17, 11, 7))], .052, "wood", s.segments(8, 5, 4))
    if s.detail < 2:
        s.use("metal", None, 0)
        for x in (-1, 1):
            s.tube(place(turn(y=90 * x), vec(x * half, y, 3.37)), [(-.03, .07, .07), (.05, .085, .085), (.11, .05, .05), (.13, .005, .005)], "bronze", s.segments(9, 6))
        s.tube(place(EYE, vec(0, y - .25, 3.30)), [(0, .05, .05), (.08, .08, .08), (.16, .06, .06), (.20, .005, .005)], "bronze", s.segments(9, 6))
    s.use("third", None, 0)
    for i in range(count):
        x = (i - (count - 1) / 2) * 2 * span
        near = max(-.95, min(.95, x))
        for side in (-.62, .62):       # traces from the yoke to the car
            if s.detail < 2:
                s.sweep([vec(x + side * .9, y + .15, 2.75), vec(x + side, -1.6, 2.30), vec(x + side * .8, .1, 2.0), vec(near * .9 + side * .2, front, start + .15)], .022, "leather", s.segments(4, 3, 3))
        if reins:
            s.sweep([vec(x * .98, y - .1, 3.62), vec(x * .85, -1.2, 3.55), vec(.42 + (.12 if i % 2 else -.12), 1.20, 3.68)], .014, "leather", 3)


def chariot(name, count):
    def make(draw):
        def whole(detail):
            s = Part(detail)
            draw(s, count)
            return s
        MACHINES[f"{name}.{count}"] = whole
        return draw
    return make


def floor(s, wide, back, front, z=1.22, strip="wood", tint=WOOD, slot="fixed"):
    s.use(slot, tint, 0)
    s.box(place(EYE, vec(0, (back + front) / 2, z)), (wide * 2, abs(back - front), .10), strip, bevel=.02)
    s.use("fixed", DARK, 0)
    beam(s, vec(-1.22, AXLE, HEIGHT), vec(1.22, AXLE, HEIGHT), .15, .15)
    for x in (-.62, .62):
        beam(s, vec(x * wide, back, z - .09), vec(x * wide, front, z - .09), .10, .14)
        beam(s, vec(x * wide, AXLE, HEIGHT), vec(x * wide, AXLE, z), .14, .16)


@chariot("chariot.celtic", 2)
@chariot("chariot.celtic", 4)
def celtic(s, count):
    y0, y1 = AXLE + 1.05, AXLE - 1.05
    floor(s, .98, y0, y1, strip="wicker", tint=ROPE)
    for x in (-1, 1):               # two bent bows on every side, filled with wickerwork and painted leather
        for k, (a, b) in enumerate(((y0 - .05, AXLE + .02), (AXLE - .02, y1 + .05))):
            n = s.segments(14, 8, 5)
            arc = [vec(x * 1.02, a + (b - a) * (1 - math.cos(math.pi * i / n)) / 2, 1.30 + (.98 + .16 * k) * math.sin(math.pi * i / n) ** .75) for i in range(n + 1)]
            low = [vec(p[0], p[1], 1.30) for p in arc]
            walked = [abs(p[1] - a) for p in arc]
            for flip, shift, slot, tint, strip in ((x > 0, .012 * x, "main", None, "check"), (x < 0, -.012 * x, "fixed", ROPE, "wicker")):
                s.use(slot, tint, 0)
                s.rows([[p + vec(shift, 0, 0) for p in arc], [p + vec(shift, 0, 0) for p in low]], [[s.strip(strip, u, v) for u in walked] for v in (.0, .98)], flip=flip != (b < a))
            s.use("fixed", DARK, 0)
            s.sweep(arc, .052, "wood", s.segments(8, 5, 4), up=vec(1, 0, 0))
            if s.detail < 2:
                s.use("metal", None, 0)
                s.tube(place(frame(vec(x, 0, 0), vec(0, 0, 1)), vec(x * 1.03, (a + b) / 2, 1.76)), [(0, .23, .23), (.03, .22, .22), (.05, .10, .10), (.11, .07, .07), (.13, .005, .005)], "bronze", s.segments(16, 9))
    s.use("fixed", ROPE, 0)
    for x in (-1, 1):               # ropes that carry the floor
        s.rod(vec(x * .85, y0, 1.25), vec(x * .85, y0 + .02, 1.95), .03, None, "wicker", 5)
        wheel(s, x * 1.36, AXLE, HEIGHT, HEIGHT, 12, .15, 1 if x < 0 else 2, WOOD, hub=.18, cap="bronze", second=PALE)
    draught(s, count, y1)
    if s.detail < 2:                # spears stick in a case at the side
        s.use("third", None, 0)
        s.tube(place(turn(x=-14), vec(.90, y1 + .30, 1.25)), [(0, .10, .10), (1.05, .13, .13)], "leather", s.segments(9, 6), cap=(True, False), inside=False)
        for i in range(3):
            s.use("fixed", WOOD, 0)
            a = vec(.86 + .04 * i, y1 + .30 + .03 * (i % 2), 1.3)
            s.rod(a, a + vec(.02 * i, .45, 2.05), .022, None, "wood", 5)


@chariot("chariot.persian", 2)
@chariot("chariot.persian", 4)
def persian(s, count):
    y0, y1 = AXLE + 1.0, AXLE - 1.10
    floor(s, 1.0, y0, y1)
    n = s.segments(12, 8, 6)
    path = [(-1.02, y0), (-1.02, AXLE), (-1.02, y1 + .28), (-.74, y1), (0, y1 - .06), (.74, y1), (1.02, y1 + .28), (1.02, AXLE), (1.02, y0)]
    high = lambda u: 1.95 + .92 * math.sin(math.pi * min(max((u - .04) / .92, 0), 1)) ** .7
    s.use(bone=0)
    low, top = wall(s, path, 1.22, high, "main", strip="persian", border="border_triangles", rail=.06, rail_slot=("metal",), band=.16)
    if s.detail < 2:                # stepped battlements along the front and round plates on the panels
        s.use("metal", None, 0)
        for a, b in list(zip(top, top[1:]))[2:6]:
            for t in (.28, .74):
                p = a + (b - a) * t
                d = unit((b - a) * (1, 1, 0))
                m = np.column_stack((d, np.cross(vec(0, 0, 1), d), vec(0, 0, 1)))
                s.box(place(m, p), (.24, .07, .10), "bronze")
                s.box(place(m, p + vec(0, 0, .10)), (.11, .07, .10), "bronze")
        for i in (0, 1, 3, 4, 6, 7):
            c = (low[i] + low[i + 1] + top[i] + top[i + 1]) / 4
            d = unit((low[i + 1] - low[i]) * (1, 1, 0))
            out = vec(d[1], -d[0], 0)
            s.tube(place(frame(out, vec(0, 0, 1)), c + out * .01), [(0, .26, .26), (.03, .25, .25), (.045, .17, .17), (.03, .15, .15), (.07, .06, .06), (.08, .005, .005)], "bronze", s.segments(16, 9), shape=lambda k, a: 1 + (.10 * math.cos(8 * a) if k in (0, 1) and s.detail == 0 else 0))
    for x in (-1, 1):
        wheel(s, x * 1.36, AXLE, HEIGHT, HEIGHT, 8, .17, 1 if x < 0 else 2, DARK, hub=.20, studs=24, scythe=1.05)
    draught(s, count, y1)
    if s.detail < 2:                # bow case
        s.use("second", None, 0)
        s.box(place(turn(x=18) @ turn(z=0), vec(-1.12, y0 - .15, 1.35)), (.14, .42, 1.15), "leather", bevel=.03)


@chariot("chariot.han", 2)
@chariot("chariot.han", 4)
def han(s, count):
    y0, y1 = AXLE + 1.05, AXLE - .95
    red, black = (.56, .13, .08), (.16, .11, .10)
    floor(s, 1.05, y0, y1, tint=black)
    s.use(bone=0)
    path = [(-1.06, y0), (-1.06, y1), (1.06, y1), (1.06, y0)]
    corner = [(-1.06, y0), (-1.06, AXLE), (-1.06, y1 + .01), (-1.05, y1), (0, y1), (1.05, y1), (1.06, y1 + .01), (1.06, AXLE), (1.06, y0)]
    wall(s, corner, 1.24, lambda u: 2.02 if .3 < u < .7 else 1.86, ("fixed", red), strip="wood", border="border_clouds", inner_tint=black, rail=.05, rail_slot=("fixed", black), band=.15)
    if s.detail < 2:
        s.use("fixed", black, 0)
        for x in (-1.09, 1.09):
            for y in (y0 - .1, AXLE, y1 + .1):
                beam(s, vec(x, y, 1.2), vec(x, y, 1.95), .06)
        for x in (-.7, 0, .7):
            beam(s, vec(x, y1 - .03, 1.2), vec(x, y1 - .03, 2.08), .06)
        beam(s, vec(-1.06, y1 + .22, 2.35), vec(1.06, y1 + .22, 2.35), .07)
        for x in (-1.0, 1.0):
            beam(s, vec(x, y1 + .08, 1.95), vec(x, y1 + .22, 2.35), .06)
    # The umbrella.
    s.use("fixed", black, 0)
    s.rod(vec(0, AXLE - .35, 1.3), vec(0, AXLE - .35, 6.15), .055, .040, "wood", s.segments(8, 5, 4))
    m = place(EYE, vec(0, AXLE - .35, 5.62))
    n = s.segments(24, 14, 9)
    rib = lambda k, a: 1 + (.022 * math.cos(n / 2 * 2 * a / 2) if s.detail == 0 else 0)
    s.use("main", None, 0)
    s.tube(m, [(0, 1.72, 1.72), (.17, 1.45, 1.45), (.34, .95, .95), (.45, .40, .40), (.49, .06, .06)], "linen", n, shape=rib, v=(1, 0))
    s.use("main", (.55, .55, .55), 0)
    s.tube(m, [(-.01, 1.70, 1.70), (.15, 1.43, 1.43), (.32, .93, .93), (.43, .38, .38), (.47, .04, .04)], "linen", n, v=(1, 0), inside=True)
    s.use("second", None, 0)
    s.tube(place(EYE, vec(0, AXLE - .35, 5.42)), [(0, 1.73, 1.73), (.22, 1.735, 1.735)], "border_clouds", n, v=(1, 0))
    s.tube(place(EYE, vec(0, AXLE - .35, 5.42)), [(0, 1.72, 1.72), (.22, 1.725, 1.725)], "border_clouds", n, v=(1, 0), inside=True)
    s.use("metal", None, 0)
    s.tube(place(EYE, vec(0, AXLE - .35, 6.08)), [(0, .08, .08), (.06, .11, .11), (.14, .05, .05), (.24, .06, .06), (.32, .005, .005)], "bronze", s.segments(9, 6, 4))
    for x in (-1, 1):
        wheel(s, x * 1.42, AXLE, HEIGHT, HEIGHT, 22, .14, 1 if x < 0 else 2, red, hub=.17)
    draught(s, count, y1, tint=black)
    if s.detail < 2:                # two dagger-axes and a banner stand at the back
        for x, lean in ((-.94, -5), (.94, 5)):
            s.use("fixed", DARK, 0)
            a = vec(x, y0 - .06, 1.3)
            b = a + turn(y=lean) @ vec(0, .25, 3.3)
            s.rod(a, b, .030, None, "wood", 6)
            s.use("metal", None, 0)
            s.box(place(EYE, b - vec(0, .22, .22)), (.02, .46, .12), "bronze")
            s.box(place(EYE, b - vec(0, 0, .02)), (.02, .10, .34), "bronze", taper=.3)
        s.use("player", None, 0)
        g = [[vec(-1.05, y0 + .20 + .55 * j / 5 , 4.3 - .75 * i / 3) + vec(.06 * math.sin(j * 1.5), 0, -.10 * j / 5) for j in range(6)] for i in range(4)]
        s.sheet(g, "linen", None, thickness=.01)


@chariot("chariot.indian", 2)
@chariot("chariot.indian", 4)
def indian(s, count):
    y0, y1 = AXLE + 1.10, AXLE - 1.05
    floor(s, 1.0, y0, y1, tint=(.60, .34, .20))
    s.use(bone=0)
    path = bow_front(1.02, y0, y1, s.segments(14, 8, 6), .6)
    wall(s, path, 1.22, lambda u: 1.72 + .85 * math.sin(math.pi * u) ** 1.5, "main", strip="wave_cloth", border="border_lotus", rail=.055, rail_slot=("metal",), inner_tint=(.60, .34, .20), band=.17)
    if s.detail < 2:                # lotus knobs on the rail and a sun on the front
        s.use("metal", None, 0)
        for u in (.0, 1.0):
            x, y = path[0] if u == 0 else path[-1]
            s.tube(place(EYE, vec(x, y - .03, 1.70)), [(0, .05, .05), (.07, .10, .10), (.15, .12, .12), (.24, .06, .06), (.30, .005, .005)], "bronze", s.segments(10, 6), shape=lambda k, a: 1 + (.12 * math.cos(6 * a) if k in (1, 2) else 0))
        s.tube(place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, y1 - .02, 1.86)), [(0, .34, .34), (.03, .33, .33), (.05, .20, .20), (.09, .12, .12), (.10, .005, .005)], "bronze", s.segments(24, 12), shape=lambda k, a: 1 + (.13 * math.cos(12 * a) if k < 2 and s.detail == 0 else 0))
    for x in (-1, 1):
        wheel(s, x * 1.36, AXLE, HEIGHT, HEIGHT, 16, .15, 1 if x < 0 else 2, (.70, .40, .20), hub=.20, second=(.82, .62, .28))
    draught(s, count, y1)
    if count == 4:                  # the white parasol of a king and yak tails
        s.use("metal", None, 0)
        base = vec(-.70, y0 - .25, 1.3)
        s.rod(base, base + vec(0, 0, 4.7), .040, .030, "bronze", s.segments(7, 5, 4))
        n = s.segments(20, 12, 8)
        for z, r, slot in ((4.45, 1.25, "fixed"), (4.95, .55, "player")):
            m = place(EYE, base + vec(0, 0, z - .35))
            s.use(slot, (.94, .91, .84) if slot == "fixed" else None, 0)
            s.tube(m, [(-.12, r * 1.01, r * 1.01), (0, r, r), (.18, r * .72, r * .72), (.30, r * .32, r * .32), (.34, .03, .03)], "linen", n, v=(1, 0))
            s.tube(m, [(-.12, r, r), (0, r * .99, r * .99), (.17, r * .71, r * .71), (.32, .03, .03)], "linen", n, v=(1, 0), inside=True)
        s.use("metal", None, 0)
        s.tube(place(EYE, base + vec(0, 0, 4.9)), [(0, .05, .05), (.08, .09, .09), (.2, .04, .04), (.30, .005, .005)], "bronze", s.segments(8, 5, 4))
    if s.detail < 2:
        for x in (-.98, .98):
            a = vec(x, y0 - .55, 1.3)
            s.use("fixed", DARK, 0)
            s.rod(a, a + vec(x * .15, .1, 1.9), .025, None, "wood", 5)
            s.use("fixed", (.95, .93, .88), 0)
            s.sweep([a + vec(x * .15, .1, 1.9), a + vec(x * .24, .16, 2.05), a + vec(x * .40, .24, 1.75), a + vec(x * .44, .27, 1.35)], [.03, .09, .11, .02], "hair", s.segments(7, 5))


@chariot("chariot.kush", 2)
@chariot("chariot.kush", 4)
def kush(s, count):
    y0, y1 = AXLE + .85, AXLE - 1.05
    floor(s, .98, y0, y1, strip="wicker", tint=ROPE)
    s.use(bone=0)
    path = bow_front(1.0, y0, y1, s.segments(16, 9, 7), .75)
    wall(s, path, 1.24, lambda u: 1.50 + 1.12 * math.sin(math.pi * u) ** 1.1, "main", strip="stripe", border="border_chevrons", rail=.050, rail_slot=("metal",), band=.16, inner_tint=(.80, .62, .40), inner_strip="hide")
    if s.detail < 2:
        for x in (-1, 1):           # crossed cases for bow and arrows
            for lean, slot, h in ((24, "second", 1.35), (-22, "third", 1.15)):
                s.use(slot, None, 0)
                s.box(place(turn(x=lean), vec(x * (1.09 + (.05 if lean > 0 else 0)), AXLE - .25 + (.35 if lean > 0 else -.10), 1.15)), (.12, .34, h), "leather", bevel=.03)
                s.use("metal", None, 0)
                s.box(place(turn(x=lean), vec(x * (1.09 + (.05 if lean > 0 else 0)), AXLE - .25 + (.35 if lean > 0 else -.10), 1.15)) @ place(EYE, vec(0, 0, h - .16)), (.14, .36, .14), "bronze")
        s.use("metal", None, 0)     # winged sun on the front
        c = vec(0, y1 - .02, 2.02)
        s.tube(place(frame(vec(0, -1, 0), vec(0, 0, 1)), c), [(0, .15, .15), (.05, .13, .13), (.08, .005, .005)], "bronze", s.segments(14, 8))
        for x in (-1, 1):
            g = [[c + vec(x * (.12 + .60 * j / 5), -.02 + .20 * (j / 5) ** 2, .08 - .22 * i / 2 * (1 - .5 * j / 5) + .02 * j / 5) for j in range(6)] for i in range(3)]
            s.sheet(g, "feather", None, thickness=.012 * x)
    for x in (-1, 1):
        wheel(s, x * 1.34, AXLE, HEIGHT, HEIGHT, 6, .12, 1 if x < 0 else 2, (.80, .56, .26), hub=.15)
    draught(s, count, y1)
    if s.detail < 2:                # two fans of ostrich feathers
        for x in (-.80, .80):
            a = vec(x, y0 - .12, 1.3)
            s.use("metal", None, 0)
            s.rod(a, a + vec(x * .2, .30, 2.9), .025, None, "bronze", 5)
            top = a + vec(x * .2, .30, 2.9)
            for i in range(s.segments(7, 4)):
                b = (i / (s.segments(7, 4) - 1) - .5) * 2.2
                s.use("fixed" if i % 2 else "player", (.95, .92, .85) if i % 2 else None, 0)
                d = vec(math.sin(b), .1, math.cos(b))
                side = np.cross(d, vec(0, 1, 0))
                g = [[top + d * (.05 + .75 * k / 3) + side * w * (.05 + .13 * math.sin(math.pi * min(k / 3 * .8 + .2, 1))) - vec(0, .02 * k * k * .3, 0) for w in (-1, 0, 1)] for k in range(4)]
                s.sheet(g, "feather", None, thickness=.008)
