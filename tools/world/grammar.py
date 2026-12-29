"""How a people builds: a `Style` with its materials and colours, and the parts of buildings that are drawn with it.

Coordinates as in the kit: the front looks to -y. Openings of a wall are given with `c`, the distance of their middle from the
middle of the wall along x or y, so that nobody has to think about the direction in which a wall runs.
"""
import math
from dataclasses import dataclass, field, replace

import numpy as np

import things as t
from kit import Work, X, Y, Z, blend, shade_of, vec
from rig import unit

BIG = 1.6                                            # what stands around is drawn for hands, not for the size of figures


@dataclass
class Style:
    wall: str = "plaster"
    wall_tint: tuple = (.93, .87, .75)
    base: str = "rubble"
    base_tint: tuple = (.76, .70, .60)
    base_high: float = 1.0
    stone: tuple = (.84, .78, .67)
    roof: str = "tiles"
    roof_tint: tuple = (.80, .46, .31)
    pitch: float = .40
    over: float = .7
    thick: float = None
    wood: tuple = (.46, .31, .19)
    door: tuple = ("doors", 1)
    door_paint: tuple = (.38, .52, .62)
    window: tuple = ("windows", 1)
    frame: str = "wood"
    frame_wood: tuple = (.44, .30, .19)
    shutters: float = .6
    shutter_paint: tuple = (.30, .46, .60)
    order: str = "doric"
    column: tuple = (.90, .86, .77)
    column_paint: dict = None
    frieze: str = "meander"
    frieze_paint: tuple = (.24, .42, .62)
    accent: tuple = (.70, .24, .16)
    merlon: str = "square"
    fort: str = "ashlar"
    fort_tint: tuple = (.84, .78, .66)
    quoins: tuple = None
    emblem: int = 2
    floor: tuple = ("paving", (.80, .74, .63))
    flat: tuple = ("clay", (.80, .68, .52))
    cloth: tuple = (.88, .82, .70)
    greens: list = None
    more: dict = field(default_factory=dict)

    def but(self, **changes):
        return replace(self, **changes)


def at(self, x=0.0, y=0.0, turn=0.0, z=0.0, size=1.0):
    """Like `here`, for the things of `things.py`, which are drawn too small."""
    return self.here(x, y, z, turn, size * BIG)


Work.at = at

# Openings ------------------------------------------------------------------------------------------------------------------------


def door(st, c=0.0, w=1.9, h=3.5, z=None, **more):
    o = dict(c=c, z=.12 if z is None else z, w=w, h=h, look=st.door, frame=st.frame, wood=st.frame_wood, stone=st.stone, thick=.22, deep=.5)
    if st.door_paint:
        o["paint"] = ("fixed", st.door_paint)
    if z is None:
        o["steps"] = 1
    return {**o, **more}


def gate(st, c=0.0, w=4.4, h=5.0, z=0.0, **more):
    return {**dict(c=c, z=z, w=w, h=h, look=("dark", 0), frame="stone", stone=st.stone, thick=.4, deep=1.2), **more}


def window(st, c=0.0, z=2.0, w=1.1, h=1.5, **more):
    return {**dict(c=c, z=z, w=w, h=h, look=st.window, frame=st.frame, wood=st.frame_wood, stone=st.stone, thick=.15, shut=st.shutters, shutter_paint=("fixed", st.shutter_paint)), **more}


def windows(st, count, span, z=2.0, w=1.1, h=1.5, c=0.0, skip=(), **more):
    """`count` windows, the outer ones `span` apart."""
    return [window(st, c - span / 2 + (span * i / (count - 1) if count > 1 else span / 2), z, w, h, **more) for i in range(count) if i not in skip]


# Bodies of buildings ------------------------------------------------------------------------------------------------------------------

def rim(x0, x1, y0, y1):
    return {"S": ((x0, y0), (x1, y0)), "E": ((x1, y0), (x1, y1)), "N": ((x1, y1), (x0, y1)), "W": ((x0, y1), (x0, y0))}


def socle(s, x0, x1, y0, y1, z, high, strip, tint, gaps, sides="SENW", out=.14, deep=2.5):
    """The rough foot of the walls; it leaves room for the doors (`gaps`: side -> places along the wall)."""
    for side, (a, b) in rim(x0 - out, x1 + out, y0 - out, y1 + out).items():
        if side not in sides:
            continue
        a, b = vec(*a, 0), vec(*b, 0)
        d = unit(b - a)
        n = np.cross(d, Z)
        length = float(np.linalg.norm(b - a))
        cuts, at_ = [], 0.0
        if s.detail < 2:
            for g0, g1 in sorted(gaps.get(side, ())):
                cuts.append((at_, g0 + out))
                at_ = g1 + out
        cuts.append((at_, length))
        for c0, c1 in cuts:
            if c1 - c0 < .15:
                continue
            s.use("fixed", tint)
            p, q = a + d * c0, a + d * c1
            s.wall(p, q, z - (deep if s.detail < 2 else 1.0), z + high, strip, step=3.0)
            for e, k in ((p, -1), (q, 1)):
                if s.detail < 2 and 0 < (c0 if k < 0 else c1) < length:
                    w = [e - n * .3 - Z * .5 + Z * z, e - Z * .5 + Z * z, e + Z * (z + high), e - n * .3 + Z * (z + high)]
                    s.poly(w if k < 0 else w[::-1], strip)
            g = c0
            while g < c1 - .02:                      # a ledge of single stones
                w = min(s.chance(.8, 1.8), c1 - g) if s.detail == 0 else c1 - g
                w = c1 - g if c1 - g - w < .4 else w
                h, k = s.chance(.12, .18), s.chance(.03, .09)
                s.use("fixed", shade_of(tint, s.chance(.96, 1.12)))
                e = a + d * g - n * .2 + Z * (z + high)
                c = [e + n * (.2 + k), e + n * (.2 + k) + d * (w - .02), e + d * (w - .02), e]
                s.hexa(c, [p_ + Z * h for p_ in c], "stone", "TSEW")
                g += w


def band(s, x0, x1, y0, y1, z, high, strip, paint, out=.05, sides="SENW", thick=True):
    """A painted or carved stripe around a building."""
    s.use(*(paint if isinstance(paint, tuple) and isinstance(paint[0], str) else ("fixed", paint)))
    x0, x1, y0, y1 = x0 - out, x1 + out, y0 - out, y1 + out
    for side, (a, b) in rim(x0, x1, y0, y1).items():
        if side not in sides:
            continue
        a, b = vec(*a, z), vec(*b, z)
        n = max(1, round(float(np.linalg.norm(b - a)) / 3))
        s.quad(a, b, b + Z * high, a + Z * high, strip, n)
        if thick and out > .02 and s.detail < 2:
            i = np.cross(unit(b - a), Z) * -out
            s.poly([a + Z * high, b + Z * high, b + i + Z * high, a + i + Z * high], "stone")
            s.poly([b, a, a + i, b + i], "stone")


def ledge(s, x0, x1, y0, y1, z, high=.25, out=.16, tint=(.84, .78, .67), strip="stone", sides="SENW"):
    s.use("fixed", tint)
    if s.detail == 2:
        return
    for side, (a, b) in rim(x0, x1, y0, y1).items():
        if side in sides:
            a, b = vec(*a, z + high / 2), vec(*b, z + high / 2)
            d = unit(b - a)
            n = np.cross(d, Z)
            s.bar(a - d * out + n * (out / 2 - .1), b + d * out + n * (out / 2 - .1), out + .2, high, strip, up=Z)


def mass(s, st, x0, x1, y0, y1, h, z=0.0, roof="gable", S=(), E=(), N=(), W=(), axis=None, base=None, wall=None, tint=None, rise=None, parapet=.9, merlon=None,
         over=None, skip="", inside=0.0, floors=(), frieze=False, quoins=None, batter=0.0, sag=0.0, lift=0.0, gables=(True, True), holes=(None, None), slot=None, coping=None, short=None, crown=None, floor=None):
    """A body with walls, socle, openings and roof: gable, hip, flat, none. Gives the height of the ridge or of the flat roof."""
    wall, tint = wall or st.wall, tint or st.wall_tint
    base = (z == 0) if base is None else base
    flat = roof == "flat"
    top = z + h + (parapet if flat else 0)
    openings = {"S": S, "E": E, "N": N, "W": W}
    kind = (st.base, st.base_tint, st.base_high) if base is True else base
    if kind:
        gaps = {}
        for side, (a, b) in rim(x0, x1, y0, y1).items():
            half = math.hypot(b[0] - a[0], b[1] - a[1]) / 2
            gaps[side] = [(half + (o["c"] if side in "SE" else -o["c"]) - o["w"] / 2 - .26, half + (o["c"] if side in "SE" else -o["c"]) + o["w"] / 2 + .26) for o in openings[side] if o["z"] < kind[2]]
        socle(s, x0, x1, y0, y1, z, kind[2], kind[0], kind[1], gaps, "".join(k for k in "SENW" if k not in skip))
    for side, (a, b) in rim(x0, x1, y0, y1).items():
        if side in skip:
            continue
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        made = []
        for o in openings[side]:
            o = dict(o)
            c = o.pop("c")
            o["s"] = long / 2 + (c if side in "SE" else -c)
            o["z"] += z
            if "shut" in o and s.detail < 2:
                o["shutters"] = s.chance() < o.pop("shut")
            made.append(o)
        s.use(slot or "fixed", tint)
        s.wall(a, b, z - (.6 if z == 0 else 0), top, wall, made, batter=batter, back=inside)
    corner = quoins if quoins is not None else st.quoins
    if corner:
        s.use("fixed", corner)
        for x, dx in ((x0, 1), (x1, -1)):
            for y, dy in ((y0, 1), (y1, -1)):
                s.quoins(x, y, dx, dy, z + (kind[2] if kind else 0), top)
    if wall == st.fort and st.more.get("bands"):
        belts(s, st, x0, x1, y0, y1, z, top, batter, "".join(k for k in "SENW" if k not in skip))
    for f in floors:                                 # the ends of beams or a ledge between two storeys
        if st.more.get("floor") == "stone":
            ledge(s, x0, x1, y0, y1, z + f, .26, .14, st.stone)
        else:
            s.use("fixed", st.wood)
            if s.detail < 2:
                for side, (a, b) in rim(x0, x1, y0, y1).items():
                    if side not in skip:
                        a, b = vec(*a, z + f), vec(*b, z + f)
                        d = unit(b - a)
                        n = np.cross(d, Z)
                        s.bar(a + n * .03, b + n * .03, .18, .26, "wood", up=Z)
                        if s.detail == 0:
                            for i in range(max(2, round(float(np.linalg.norm(b - a)) / 1.4))):
                                p = a + (b - a) * (i + .5) / max(2, round(float(np.linalg.norm(b - a)) / 1.4)) + Z * .18
                                s.bar(p - n * .1, p + n * .28, .20, .22, "wood", up=Z)
    if frieze and st.frieze:
        high = .62
        band(s, x0, x1, y0, y1, z + h - high - .12, high, st.frieze, st.frieze_paint, .045, "".join(k for k in "SENW" if k not in skip))
    if flat:
        s.use("fixed", (floor or st.flat)[1])
        in_ = .38
        s.quad(vec(x0 + in_, y0 + in_, z + h), vec(x1 - in_, y0 + in_, z + h), vec(x1 - in_, y1 - in_, z + h), vec(x0 + in_, y1 - in_, z + h), (floor or st.flat)[0], max(1, round((x1 - x0) / 3)), max(1, round((y1 - y0) / 3)))
        s.use("fixed", tint)
        if s.detail < 2 and parapet > .05:
            a = rim(x0 + in_ - batter, x1 - in_ + batter, y0 + in_ - batter, y1 - in_ + batter)
            for side, (p, q) in a.items():
                s.poly([vec(*q, z + h), vec(*p, z + h), vec(*p, top), vec(*q, top)], wall)
        s.use("fixed", coping or tint)
        g = (.07 if coping else .02) - batter
        outer = [vec(x0 - g, y0 - g, top), vec(x1 + g, y0 - g, top), vec(x1 + g, y1 + g, top), vec(x0 - g, y1 + g, top)]
        inner = [vec(x0 + in_ + g, y0 + in_ + g, top), vec(x1 - in_ - g, y0 + in_ + g, top), vec(x1 - in_ - g, y1 - in_ - g, top), vec(x0 + in_ + g, y1 - in_ - g, top)]
        up = Z * (.16 if coping else .02)
        for i in range(4):
            j = (i + 1) % 4
            s.poly([outer[i] + up, outer[j] + up, inner[j] + up, inner[i] + up], "stone" if coping else wall)
            if coping:
                s.poly([outer[i], outer[j], outer[j] + up, outer[i] + up], "stone")
                s.poly([inner[j], inner[i], inner[i] + up, inner[j] + up], "stone")
        if merlon or merlon is None and st.more.get("merlons"):
            teeth(s, st, x0 + batter, x1 - batter, y0 + batter, y1 - batter, top, merlon or st.merlon, tint=tint, strip=wall, sides="".join(k for k in "SENW" if k not in skip))
        return z + h
    s.use("fixed", st.roof_tint)
    over = st.over if over is None else over
    if roof == "gable":
        axis = axis or ("x" if x1 - x0 >= y1 - y0 else "y")
        half = ((x1 - x0) if axis == "y" else (y1 - y0)) / 2
        return s.gable_roof(x0, x1, y0, y1, z + h, rise or half * st.pitch, axis, st.roof, over, .6, wall, tint, st.wood, sag=sag, thick=st.thick, gables=gables, holes=holes)
    if roof == "hip":
        half = min(x1 - x0, y1 - y0) / 2
        return s.hip_roof(x0, x1, y0, y1, z + h, rise or half * st.pitch * 1.1, st.roof, over, sag, lift, st.wood, thick=st.thick, short=short, crown=crown)
    if roof and roof.startswith("shed"):
        side = roof[-1]
        deep = (y1 - y0) if side in "SN" else (x1 - x0)
        high = rise or deep * st.pitch * .8
        s.shed_roof(x0, x1, y0, y1, z + h, z + h + high, side, st.roof, over, st.wood, thick=st.thick)
        s.use("fixed", tint)                         # the walls below the slope
        c = rim(x0, x1, y0, y1)
        for k in "SENW":
            if k == side or k in skip:
                continue
            a, b = vec(*c[k][0], z + h), vec(*c[k][1], z + h)
            opposite = {"S": "N", "N": "S", "E": "W", "W": "E"}[side]
            if k == opposite:
                s.poly([a, b, b + Z * high, a + Z * high], wall)
            else:
                rising = {("S", "E"): 1, ("S", "W"): 0, ("N", "E"): 0, ("N", "W"): 1, ("E", "S"): 0, ("E", "N"): 1, ("W", "S"): 1, ("W", "N"): 0}[(side, k)]
                s.poly([a, b, b + Z * high] if rising else [a, b, a + Z * high], wall)
        return z + h + high
    return z + h


def teeth(s, st, x0, x1, y0, y1, z, kind=None, tint=None, strip=None, sides="SENW", wide=1.1, high=1.2, gap=.8, thick=.45):
    for side, (a, b) in rim(x0, x1, y0, y1).items():
        if side in sides:
            s.merlons(a, b, z, kind or st.merlon, wide, high, gap, thick, strip or st.fort, tint or st.fort_tint)


def floor(s, x0, x1, y0, y1, strip="paving", tint=(.80, .74, .63), high=.10, ragged=.5, step=2.4, deep=1.5):
    """A paved or trodden place with a rough edge."""
    s.use("fixed", tint)
    if s.detail == 2:
        s.block(x0, x1, y0, y1, -deep, high, strip)
        return
    pts = []
    for a, b in rim(x0, x1, y0, y1).values():
        a, b = vec(*a, high), vec(*b, high)
        n = max(1, round(float(np.linalg.norm(b - a)) / (step if s.detail == 0 else step * 2)))
        out = np.cross(unit(b - a), Z)
        for i in range(n):
            pts.append(a + (b - a) * i / n + out * s.chance(-ragged, 0) + unit(b - a) * (s.chance(0, ragged) if i == 0 else 0))
    middle = vec((x0 + x1) / 2, (y0 + y1) / 2, high)
    ids = [s.corner(p, s.spot(strip, p[0], -p[1])) for p in pts]
    c = s.corner(middle, s.spot(strip, middle[0], -middle[1]))
    for i in range(len(ids)):
        s.face(c, ids[i], ids[(i + 1) % len(ids)])
    s.group += 1
    s.tint = shade_of(tint, .8)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        s.poly([p - Z * (deep + high), q - Z * (deep + high), q, p], strip)


def disc(s, r, strip="paving", tint=(.80, .74, .63), high=.12, x=0.0, y=0.0, deep=1.5, sides=None):
    s.use("fixed", tint)
    n = sides or s.segments(36, 20, 12)
    ring = [vec(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), high) for i in range(n)]
    s.cap(ring, strip, None, True)
    s.lathe(vec(x, y, 0), [(r, -deep), (r, high)], strip, n)


def enclosure(s, st, points, h=2.6, thick=.5, strip=None, tint=None, coping="tiles", closed=False, base=True):
    """A low wall along a line of points; the outside is on the right when one walks along it."""
    strip, tint = strip or st.wall, tint or st.wall_tint
    points = [vec(*p[:2], 0) for p in points]
    for a, b in zip(points, points[1:] + (points[:1] if closed else [])):
        d = unit(b - a)
        n = np.cross(d, Z)
        a, b = a - d * thick * .5, b + d * thick * .5
        s.use("fixed", tint)
        for p, q in ((a + n * thick / 2, b + n * thick / 2), (b - n * thick / 2, a - n * thick / 2)):
            s.wall(p, q, -1.2, h, strip, step=3.2)
        for p, k in ((a, -1), (b, 1)):
            e = p + n * thick / 2 * k, p - n * thick / 2 * k
            s.poly([e[1] - Z, e[0] - Z, e[0] + Z * h, e[1] + Z * h] if k > 0 else [e[1] - Z, e[0] - Z, e[0] + Z * h, e[1] + Z * h], strip)
        if base and st.base and s.detail < 2:
            s.use("fixed", st.base_tint)
            for k in (1, -1):
                s.bar(a + n * k * (thick / 2 + .02) + Z * .1, b + n * k * (thick / 2 + .02) + Z * .1, .14, 1.1, st.base, up=Z)
        if coping == "tiles" and st.roof in ("tiles", "grey", "shingles"):
            s.use("fixed", st.roof_tint)
            if s.detail < 2:
                for k in (1, -1):
                    p, q = (a, b) if k > 0 else (b, a)
                    s.roof(p + n * k * (thick / 2 + .28) + Z * (h - .02), q + n * k * (thick / 2 + .28) + Z * (h - .02), q + Z * (h + .32), p + Z * (h + .32), st.roof, wood=st.wood)
                s.ridge([a + Z * (h + .42), b + Z * (h + .42)], st.roof, .22)
            else:
                s.bar(a + Z * (h + .12), b + Z * (h + .12), thick + .5, .3, "clay", up=Z)
        elif coping == "thatch":
            s.use("fixed", (.80, .66, .40))
            s.bar(a + Z * (h + .15), b + Z * (h + .15), thick + .45, .36, "thatch", up=Z)
        elif coping:
            s.use("fixed", st.stone if coping == "stone" else coping)
            s.bar(a + Z * (h + .10), b + Z * (h + .10), thick + .24, .22, "stone", up=Z)
        else:
            s.use("fixed", tint)
            s.poly([a + n * thick / 2 + Z * h, b + n * thick / 2 + Z * h, b - n * thick / 2 + Z * h, a - n * thick / 2 + Z * h], strip)


def belts(s, st, x0, x1, y0, y1, z0, z1, batter=0.0, sides="SENW", step=2.6):
    """Courses of brick that run through walls of small stones."""
    strip, tint = st.more["bands"]
    z = z0 + step
    while z < z1 - .5:
        o = batter * (z - z0) / max(z1 - z0, .01)
        band(s, x0 + o, x1 - o, y0 + o, y1 - o, z, .5, strip, tint, .035, sides, thick=False)
        z += step


def arch_bay(s, w, h, open_, spring, thick=.7, strip="ashlar", tint=(.84, .78, .66), ring=(.88, .82, .70), rise=1.0, back=True, sides=False, x=0.0, y=0.0, z=0.0, fill=None, low=0.0):
    """One arch of an arcade: its front lies at y, the middle at x. `open_` is the width of the opening, `spring` the height where the arch begins."""
    n = (10, 5, 3)[s.detail]
    r = open_ / 2
    pts = [(x - r * math.cos(math.pi * i / n), z + spring + r * rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    s.use("fixed", tint)
    top = z + h
    for side in ((0, 1),) + (((thick, -1),) if back else ()):
        yy, k = y + side[0], side[1]
        f = lambda *q: s.poly(q if k > 0 else q[::-1], strip)
        P = lambda a, b: vec(a, yy, b)
        f(P(x - w / 2, z + low), P(x - r, z + low), P(x - r, top), P(x - w / 2, top)) if w > open_ else None
        f(P(x + r, z + low), P(x + w / 2, z + low), P(x + w / 2, top), P(x + r, top)) if w > open_ else None
        for a, b in zip(pts, pts[1:]):
            f(P(*a), P(*b), P(b[0], top), P(a[0], top))
    s.use("fixed", shade_of(tint, .9))
    for a, b in zip(pts, pts[1:]):
        s.poly([vec(a[0], y, a[1]), vec(a[0], y + thick, a[1]), vec(b[0], y + thick, b[1]), vec(b[0], y, b[1])], "stone")
    for k in (-1, 1):
        q = [vec(x + k * r, y, z + low), vec(x + k * r, y + thick, z + low), vec(x + k * r, y + thick, z + spring), vec(x + k * r, y, z + spring)]
        s.poly(q if k < 0 else q[::-1], strip)
        if sides:
            q = [vec(x + k * w / 2, y, z + low), vec(x + k * w / 2, y + thick, z + low), vec(x + k * w / 2, y + thick, top), vec(x + k * w / 2, y, top)]
            s.poly(q[::-1] if k < 0 else q, strip)
    if ring and s.detail < 2:
        for a, b in zip(pts, pts[1:]):
            m = vec((a[0] + b[0]) / 2 - x, 0, ((a[1] + b[1]) / 2 - z - spring) / max(rise, .01))
            s.use("fixed", shade_of(ring, s.chance(.90, 1.06)))
            up = unit(m)
            s.bar(vec(a[0], y - .02, a[1]) + up * .2, vec(b[0], y - .02, b[1]) + up * .2, .24, .44, "stone", up=up)
        s.use("fixed", ring)
        for k in (-1, 1):
            s.bar(vec(x + k * (r - .08), y + thick / 2, z + spring - .1), vec(x + k * (w / 2 if w - open_ < 1.6 else r + .5), y + thick / 2, z + spring - .1), thick + .22, .24, "stone", up=Z)
    if fill:
        s.use("fixed", fill if isinstance(fill, tuple) else (1, 1, 1))
        yy = y + thick * .8
        s.poly([vec(x - r, yy, z + low), vec(x + r, yy, z + low)] + [vec(a, yy, b) for a, b in pts[::-1]], "dark")


def arcade(s, x0, x1, y, h, n, **more):
    """A row of arches along x whose front looks to -y."""
    w = (x1 - x0) / n
    more = {**dict(open_=w * .68, spring=h * .55), **more}
    for i in range(n):
        arch_bay(s, w, h, x=x0 + w * (i + .5), y=y, sides=False, **more)


def fort_ring(s, st, hx, hy, walk=9.2, tower=2.5, high=14.0, gate_w=2.3, gate_h=6.2, gate_top=11.4, merlon=None, roofs=None, base=2.6, flags=(0, 1), back_gate=False, towers=True, thick=2.2, batter=.25, arch=False, sides_slits=True, banner=True):
    """Curtain walls around a rectangle, towers at the corners and a gate in front."""
    slit = lambda c, z, a=.6, b=1.7: dict(c=c, z=z, w=a, h=b, look=("windows", 12), frame="none", deep=.6, sill=False)
    f, ft, m = st.fort, st.fort_tint, merlon or st.merlon
    foot = (st.base, st.base_tint, base)
    stones = st.quoins if st.quoins is not None else (st.stone if st.fort not in ("brick", "mudbrick", "plaster", "daub") else ())
    a, b = hx - thick, hy - thick
    for x0, x1, y0, y1, out in ((-hx, hx, -hy, -b, "S"), (-hx, hx, b, hy, "N"), (-hx, -a, -b, b, "W"), (a, hx, -b, b, "E")):
        long = (x1 - x0) if out in "SN" else (y1 - y0)
        spots = [c for c in [(-long / 2 + long * (i + .5) / max(2, round(long / 5.5))) for i in range(max(2, round(long / 5.5)))] if out != "S" or abs(c) > gate_w + 3.4] if sides_slits else []
        mass(s, st, x0, x1, y0, y1, walk, roof="flat", wall=f, tint=ft, base=foot, parapet=.9, quoins=(), merlon=False, floor=("paving", st.floor[1]), **{out: [slit(c, walk * .5) for c in spots]})
        s.merlons(*rim(x0, x1, y0, y1)[out], walk + .9, m, 1.1, 1.4, .8, .45, f, ft)
    if towers:
        for i, (x, y) in enumerate(((-hx + tower * .72, -hy + tower * .6), (hx - tower * .72, -hy + tower * .6), (hx - tower * .72, hy - tower * .6), (-hx + tower * .72, hy - tower * .6))):
            w = tower
            with s.here(x, y):
                mass(s, st, -w, w, -w, w, high, roof="flat", wall=f, tint=ft, base=(st.base, st.base_tint, base + .4), batter=batter, parapet=1.0, quoins=stones, merlon=False if roofs else m, S=[slit(0, 5.0), slit(0, high - 3.6)], E=[slit(0, 5.0), slit(0, high - 3.6)], N=[slit(0, 5.0), slit(0, high - 3.6)], W=[slit(0, 5.0), slit(0, high - 3.6)])
                ledge(s, -w + batter, w - batter, -w + batter, w - batter, high - .7, .4, .3, st.stone)
                if roofs:
                    roofs(w, high)
                if banner:
                    drape(s, 0, (-w - .02 + batter * .2) if i < 2 else (w + .02 - batter * .2), high - 1.0, 0 if i < 2 else 180, 1.7, 4.0, st.emblem)
            if i in flags:
                colours(s, st, x, y, high + (4.4 if roofs else 0), 4.4 if roofs else 6.4, (3.0, 1.8))
    # gatehouse
    y0, y1 = -hy - 1.4, -b + 1.2
    for k in (-1, 1):
        p, q = sorted((k * (gate_w + 3.0), k * gate_w))
        mass(s, st, p, q, y0, y1, gate_top, roof="flat", wall=f, tint=ft, base=foot, batter=.12, parapet=1.0, quoins=stones, merlon=m, S=[slit(0, gate_top * .56)])
        drape(s, k * (gate_w + 1.5), y0 + .02, gate_top - .5, w=1.5, h=3.2, emblem=st.emblem)
    top = gate_top - .4
    s.use("fixed", ft)
    if arch:
        with s.here(0, y0 + .5): arch_bay(s, gate_w * 2 + .2, top, gate_w * 2 - .3, gate_h - gate_w + .15, y1 - y0 - 1.0, f, ft, st.stone)
    else:
        s.wall((-gate_w - .1, y0 + .7), (gate_w + .1, y0 + .7), gate_h, top, f), s.wall((gate_w + .1, y1 - .4), (-gate_w - .1, y1 - .4), gate_h, top, f)
        s.poly([vec(gate_w, y0 + .7, gate_h), vec(-gate_w, y0 + .7, gate_h), vec(-gate_w, y1 - .4, gate_h), vec(gate_w, y1 - .4, gate_h)], "stone")
        s.use("fixed", st.stone), s.bar(vec(-gate_w - .3, y0 + .65, gate_h + .3), vec(gate_w + .3, y0 + .65, gate_h + .3), .5, .7, "stone", up=Z)
    s.use("fixed", st.floor[1])
    s.poly([vec(-gate_w - .1, y0 + .7, top), vec(gate_w + .1, y0 + .7, top), vec(gate_w + .1, y1 - .4, top), vec(-gate_w - .1, y1 - .4, top)], "paving")
    s.merlons((-gate_w, y0 + .7), (gate_w, y0 + .7), top, m, 1.1, 1.4, .7, .45, f, ft)
    if st.frieze:
        band(s, -gate_w - .1, gate_w + .1, y0 + .7, y0 + 2, gate_h + .9 + (.2 if arch else 0), .8, st.frieze, st.frieze_paint, .06, "S")
    leaves_of_gate(s, -gate_w + .05, gate_w - .05, y0 + 1.6, .1, gate_h - .15, "planks", st.wood, picture=st.more.get("gate"))


# Columns ------------------------------------------------------------------------------------------------------------------------------------

def beams(st, size=1.0, plain=False):
    """Architrave, frieze and cornice."""
    k = size
    paint = st.frieze_paint
    if plain or not st.frieze:
        return [(.42 * k, "stone", st.stone, 0.0), (.18 * k, "stone", st.stone, .14 * k)]
    return [(.44 * k, "stone", st.stone, 0.0), (.56 * k, st.frieze, paint, .02), (.20 * k, "stone", st.stone, .20 * k), (.12 * k, "stone", shade_of(st.accent, 1.0), .26 * k)]


def colonnade(s, st, a, b, n, h, z=0.0, r=.42, order=None, plain=False, ends=(True, True), size=None, beam=True, tint=None):
    """Columns from a to b (x, y) with what lies on them; left to right from outside. Gives the height above."""
    order = order or st.order
    a, b = vec(*a[:2], 0), vec(*b[:2], 0)
    for i in range(n):
        if (i == 0 and not ends[0]) or (i == n - 1 and not ends[1]):
            continue
        p = a + (b - a) * (i / (n - 1) if n > 1 else .5)
        s.column(p + Z * z, h, r, order, tint or st.column, st.column_paint, second=st.more.get("capital"))
    if not beam:
        return z + h
    k = size or r * 2.1
    d = unit(b - a)
    if order == "wood":
        s.use("fixed", st.wood)
        s.bar(a - d * r * 2 + Z * (z + h + .2), b + d * r * 2 + Z * (z + h + .2), r * 1.8, .42, "wood", up=Z)
        return z + h + .41
    return s.beam_course(a - d * r * 1.05, b + d * r * 1.05, z + h, r * 2.1, beams(st, k, plain))


def portico(s, st, x0, x1, y0, y1, h, n, z=0.0, r=.42, order=None, roof="shed", rise=None, floor_high=.35, side=0, plain=False, over=.45, back=None, floor_strip="stone"):
    """A hall of columns whose open side is y0. `side` is the number of columns between the front and the wall behind."""
    if floor_high:
        s.use("fixed", st.stone)
        s.block(x0 - .3, x1 + .3, y0 - .3, y1, z - 1.2, z + floor_high, floor_strip, bevel=.04)
        if s.detail < 2:
            s.block(x0 - .75, x1 + .75, y0 - .75, y1, z - 1.2, z + floor_high * .5, floor_strip, bevel=.04)
    e = r * 1.1
    top = colonnade(s, st, (x0 + e, y0 + e), (x1 - e, y0 + e), n, h - (floor_high or 0), z + (floor_high or 0), r, order, plain)
    lay = st.order if order is None else order
    for x, a, b in ((x0 + e, y1, y0 + e), (x1 - e, y0 + e, y1)):
        if side is None:
            continue
        for i in range(side):
            y = y0 + e + (y1 - y0 - e) * (i + 1) / (side + 1)
            s.column(vec(x, y, z + (floor_high or 0)), h - (floor_high or 0), r, lay, st.column, st.column_paint, second=st.more.get("capital"))
        if lay == "wood":
            s.use("fixed", st.wood)
            s.bar(vec(x, a, z + h + .2), vec(x, b, z + h + .2), r * 1.8, .42, "wood", up=Z)
        else:
            s.beam_course((x, a), (x, b), z + h, r * 2.1, beams(st, r * 2.1, plain))
    s.use("fixed", st.wood)
    if s.detail < 2:                                 # the ceiling
        s.poly([vec(x0 + .3, y1, z + h + .3), vec(x1 - .3, y1, z + h + .3), vec(x1 - .3, y0 + .5, z + h + .3), vec(x0 + .3, y0 + .5, z + h + .3)], "planks")
    s.use("fixed", st.roof_tint)
    if roof == "shed":
        high = rise or (y1 - y0) * st.pitch * .9
        s.shed_roof(x0, x1, y0, y1, top, top + high, "S", st.roof, over, st.wood, rafters=False, thick=st.thick)
        s.use("fixed", back or st.wall_tint)
        s.poly([vec(x1, y0, top), vec(x1, y1, top), vec(x1, y1, top + high)], st.wall), s.poly([vec(x0, y1, top), vec(x0, y0, top), vec(x0, y1, top + high)], st.wall)
        return top + high
    if roof == "gable":
        return pediment_roof(s, st, x0, x1, y0, y1, top, rise)
    if roof == "flat":
        s.use("fixed", st.flat[1])
        s.poly([vec(x0, y0, top + .02), vec(x1, y0, top + .02), vec(x1, y1, top + .02), vec(x0, y1, top + .02)], st.flat[0])
    return top


def pediment_roof(s, st, x0, x1, y0, y1, z, rise=None, back=False, paint=None, figures=0, over=.55, akroteria=True):
    """The roof of a temple: ridge along y, a gable with cornice and coloured field in front."""
    s.use("fixed", st.roof_tint)
    rise = rise or (x1 - x0) / 2 * .36
    top = s.gable_roof(x0, x1, y0, y1, z, rise, "y", st.roof, over, .35, "stone", paint or shade_of(st.frieze_paint, 1.0), st.wood, rafters=False, gables=(True, back), cornice=st.stone)
    if akroteria and s.detail < 2:
        s.use("fixed", st.more.get("akroterion", (.86, .66, .34)))
        for x, h in ((x0 - over * .6, 0), ((x0 + x1) / 2, rise + .3), (x1 + over * .6, 0)):
            for y in ((y0 - .2,) + ((y1 + .2,) if back else ())):
                b = vec(x, y, z + h + .1)
                s.block(x - .22, x + .22, y - .18, y + .18, z + h - .1, z + h + .28, "stone")
                for k, (lean, long) in enumerate(((0, 1.15), (-.55, .85), (.55, .85), (-1.05, .55), (1.05, .55))):
                    d = unit(vec(math.sin(lean), 0, math.cos(lean)))
                    s.leaf(b + Z * .15, d, -Y, long, s.tint), s.leaf(b + Z * .15, d, Y, long, s.tint)
    if figures and s.detail == 0:                    # carved figures in the field
        cx = (x0 + x1) / 2
        for i in range(figures):
            k = (i - (figures - 1) / 2) / (figures / 2)
            room = rise * (1 - abs(k)) - .15
            if room < .5:
                continue
            with s.here(cx + k * (x1 - x0) / 2, y0 + .02, z + .12, 0, min(room / 3.7, .75)):
                t.person(s, t.GODDESS if i % 2 else t.NAKED, "idle.civil", i * .13, 1.0, (.92, .88, .80))
    return top


def medal(s, c, r, x, y):
    """The round picture of a shield."""
    n = 16 if s.detail == 0 else 8
    ids = [s.corner(c + (x * math.cos(2 * math.pi * i / n) + y * math.sin(2 * math.pi * i / n)) * r, (.5 + .49 * math.cos(2 * math.pi * i / n), .5 - .49 * math.sin(2 * math.pi * i / n))) for i in range(n)]
    s.face(*ids)
    s.group += 1


# Colours of the player and life ------------------------------------------------------------------------------------------------------------

def drape(s, x, y, z, turn=0.0, w=1.5, h=3.2, emblem=None, rod=True, cloth="player", swallow=True, trim=(.86, .66, .30)):
    """A long cloth in the colours of the player on a wall; hangs from z."""
    with s.here(x, y, z, turn):
        if rod:
            s.use("fixed", (.50, .35, .21))
            s.bar(vec(-w / 2 - .2, -.16, 0), vec(w / 2 + .2, -.16, 0), .10, .10, "wood")
        phase = int(s.chance(0, 255))
        s.use(cloth if isinstance(cloth, str) else "fixed", None if isinstance(cloth, str) else cloth)
        s.sway = lambda p: (1, int(min(max(-p[2] / h, 0), 1) ** 1.3 * 60), phase, 0)
        n, k = (4, 5) if s.detail == 0 else (2, 2) if s.detail == 1 else (1, 1)
        point = lambda i, j: vec(-w / 2 + w * i / n, -.18 - .05 * math.sin(i * 2 + j) * (s.detail == 0), -h * j / k * (1 - (.12 * (1 - abs(2 * i / n - 1)) if swallow and j == k and n > 1 else 0)))
        rows = [[point(i, j) for i in range(n + 1)] for j in range(k + 1)]
        uvs = [[s.spot("linen", w * i / n, h * j / k) for i in range(n + 1)] for j in range(k + 1)]
        s.rows(rows, uvs, flip=True)
        s.rows([[p + Y * .02 for p in r] for r in rows], uvs)
        if s.detail < 2 and trim:
            s.use("fixed", trim)
            for q in (.03, .90):
                s.rows([[p - Y * .015 - Z * h * (q + o) for p in rows[0]] for o in (0, .035)], [[s.spot("linen", w * i / n, o) for i in range(n + 1)] for o in (0, .1)], flip=True)
        if emblem is not None and s.detail < 2:
            s.emblem = emblem
            s.use(cloth if isinstance(cloth, str) else "player")
            q = w * .40
            medal(s, vec(0, -.27, -h * .42), q, X, Z)
        s.sway = None


def colours(s, st, x, y, z=0.0, high=9.0, size=(3.0, 1.8), turn=20.0, garrison=None, tip="ball"):
    """The flag of the owner, and one that flies only when somebody is inside (`garrison`: x, y, z, height)."""
    s.flag(vec(x, y, z), high, size, turn, tip=tip, r=.10)
    if garrison:
        gx, gy, gz, gh = garrison
        s.flag(vec(gx, gy, gz), gh, (2.6, 2.6), turn + 8, cloth=(.93, .90, .82), part=1, emblem=None, r=.09)


def balcony(s, st, x0, x1, y0, y1, z, rail=1.4, posts=None, roof=None, wood=None, supports=True, ends="WE"):
    """A gallery of wood whose open side is y0; `posts` are carried down to that height, `roof` is the height of its roof."""
    wood = wood or st.wood
    s.use("fixed", wood)
    n = max(2, round((x1 - x0) / 1.3))
    if s.detail < 2:
        for i in range(n + 1):
            x = x0 + .1 + (x1 - x0 - .2) * i / n
            s.bar(vec(x, y1 + .1, z - .20), vec(x, y0 - .25, z - .20), .18, .24, "wood", ends=True)
    s.block(x0, x1, y0, y1, z - .08, z + .06, "planks", "TBNESW")
    m = max(1, round((x1 - x0) / 3.2))
    for i in range(m + 1):
        x = x0 + .14 + (x1 - x0 - .28) * i / m
        s.bar(vec(x, y0 + .12, z), vec(x, y0 + .12, (roof if roof else z + rail)), .20, .20)
        if posts is not None:
            s.bar(vec(x, y0 + .12, posts), vec(x, y0 + .12, z), .24, .24)
        elif supports and s.detail < 2:
            s.bar(vec(x, y1, z - 1.3), vec(x, y0 + .25, z - .25), .14, .16)
    s.bar(vec(x0, y0 + .12, z + rail), vec(x1, y0 + .12, z + rail), .16, .14)
    for x, e in ((x0 + .1, "W"), (x1 - .1, "E")):
        if e in ends:
            s.bar(vec(x, y0 + .1, z + rail), vec(x, y1, z + rail), .14, .12)
    if s.detail == 0:
        k = max(3, round((x1 - x0) / .42))
        for i in range(1, k):
            x = x0 + (x1 - x0) * i / k
            s.bar(vec(x, y0 + .12, z), vec(x, y0 + .12, z + rail), .07, .07, ends=False)
        for x, e in ((x0 + .1, "W"), (x1 - .1, "E")):
            if e in ends:
                k = max(2, round((y1 - y0) / .45))
                for i in range(1, k):
                    y = y0 + (y1 - y0) * i / k
                    s.bar(vec(x, y, z), vec(x, y, z + rail), .07, .07, ends=False)
    elif s.detail == 1:
        s.quad(vec(x0, y0 + .12, z), vec(x1, y0 + .12, z), vec(x1, y0 + .12, z + rail * .5), vec(x0, y0 + .12, z + rail * .5), "planks", tint=shade_of(wood, .8))


def stair(s, x, y0, y1, z0, z1, w=1.5, wood=(.50, .35, .22), rail=True):
    """Open wooden stairs that climb from y0 to y1."""
    s.use("fixed", wood)
    a, b = vec(x, y0, z0), vec(x, y1, z1)
    for k in (-1, 1):
        s.bar(a + X * k * w / 2, b + X * k * w / 2, .12, .30, "wood", up=Z)
        if rail and s.detail < 2:
            s.bar(a + X * k * w / 2 + Z * 1.4, b + X * k * w / 2 + Z * 1.4, .09, .09)
            for q in (0, .5, 1):
                s.bar(a + (b - a) * q + X * k * w / 2, a + (b - a) * q + X * k * w / 2 + Z * 1.4, .09, .09)
    n = max(3, round((z1 - z0) / .45))
    if s.detail == 0:
        for i in range(n):
            p = a + (b - a) * (i + .5) / n
            s.bar(p - X * w / 2, p + X * w / 2, .42, .08, "wood", up=Z)
    else:
        s.quad(a - X * w / 2 + Z * .1, a + X * w / 2 + Z * .1, b + X * w / 2 + Z * .1, b - X * w / 2 + Z * .1, "planks")


def framework(s, x0, x1, y0, y1, z0, z1, tint=(.52, .37, .23), r=.18, lean=0.0, cross=True, rows=1, tie=True):
    """Four posts with braces."""
    s.use("fixed", tint)
    corners = lambda z: [vec(x, y, z) for x, y in ((x0 + lean * (z - z0), y0 + lean * (z - z0)), (x1 - lean * (z - z0), y0 + lean * (z - z0)), (x1 - lean * (z - z0), y1 - lean * (z - z0)), (x0 + lean * (z - z0), y1 - lean * (z - z0)))]
    low, high = corners(z0), corners(z1)
    for p, q in zip(low, high):
        s.pole(p - Z * .6, q, r, r * .92, "bark" if s.detail == 0 else "wood", s.segments(8, 5, 4))
    if s.detail == 2:
        return
    for k in range(rows):
        a, b = corners(z0 + (z1 - z0) * k / rows), corners(z0 + (z1 - z0) * (k + 1) / rows)
        for i in range(4):
            j = (i + 1) % 4
            if cross:
                s.bar(a[i] + Z * .3, b[j] - Z * .2, .14, .16), s.bar(a[j] + Z * .3, b[i] - Z * .2, .14, .16)
            if tie:
                s.bar(b[i] - Z * .1, b[j] - Z * .1, .20, .22)


def leaves_of_gate(s, x0, x1, y, z0, z1, strip="planks", tint=(.46, .31, .20), iron=(.34, .34, .36), picture=None, thick=.35):
    """Two leaves that open with the gate."""
    middle = (x0 + x1) / 2
    for hinge, end, way in ((x0, middle, 0), (x1, middle, 255)):
        code = lambda v: int(min(max(round((v + 32) * 4), 0), 255))
        mark = (3, code(hinge), code(-y), way)
        s.sway = lambda p: mark
        a, b = sorted((hinge, end))
        s.use("fixed", tint)
        s.block(a + .02, b - .02, y - thick / 2, y + thick / 2, z0, z1, strip, "TBNESW")
        if picture is not None:
            s.use("fixed", (1, 1, 1))
            for k, o in ((-1, a), (1, b)):
                f = y + k * (thick / 2 + .02)
                e0, e1 = (a, b) if k < 0 else (b, a)
                s.picture(vec(e0, f, z0), vec(e1, f, z0), vec(e1, f, z1), vec(e0, f, z1), "doors", picture)
        elif s.detail < 2:
            s.use("fixed", iron)
            for q in (.14, .5, .86):
                z = z0 + (z1 - z0) * q
                s.bar(vec(a + .1, y - thick / 2 - .05, z), vec(b - .1, y - thick / 2 - .05, z), .10, .30, "iron", up=Z)
                if s.detail == 0:
                    for i in range(6):
                        x = a + .3 + (b - a - .6) * i / 5
                        s.ball(vec(x, y - thick / 2 - .12, z), .09, "iron", sides=5)
            s.use("fixed", tint)
            s.bar(vec(a, y + thick / 2 + .06, z0 + .5), vec(b, y + thick / 2 + .06, z1 - .5), .3, .14, "wood")
        s.sway = None


def rows_of(s, count, a, b, draw, wild=0.0):
    """Repeats something between two places."""
    a, b = vec(*a[:2], 0), vec(*b[:2], 0)
    for i in range(count):
        p = a + (b - a) * (i / max(count - 1, 1))
        with s.here(p[0] + s.chance(-wild, wild), p[1] + s.chance(-wild, wild), 0, s.chance(-6, 6) if wild else 0):
            draw(i)


def greenery(s, x, y, high=1.0, count=26, blossom=.12, r=.8, greens=None):
    """A bush at the foot of a wall."""
    s.bush(vec(x, y, high * .5), r, int(count * 2.6), blossom, flat=.8, size=.42, greens=greens)
