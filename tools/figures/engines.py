"""Rams, siege towers, stone throwers, bolt throwers, wagons and carts.

Every engine is modelled where it stands, the front towards -y. Its bones have no place of their own: the matrix of a
bone moves the points of the model directly, see `engine_teams.py`.
"""
import math

import numpy as np

import gear
from body import REST
from machines import DARK, EYE, IRON, MACHINES, OLD, PALE, ROPE, WOOD, beam, machine, ring, wall, wheel
from mesh import Part
from rig import frame, place, turn, unit, vec

BONES = ("base", "axle_a", "axle_b", "axle_c", "axle_d", "head", "arm_r", "arm_l", "slider", "string_r", "string_l", "crank", "ammo", "log", "rope", "flag")
E = {n: i for i, n in enumerate(BONES)}
STONE, STRAW, TAR = (.62, .60, .56), (.86, .70, .40), (.20, .16, .14)


# Small things ---------------------------------------------------------------------------------------------------------


def keeping(draw):
    """The colour in use stays the same after `draw`."""
    def small(s, *a, **more):
        slot, tint, bind = s.slot, s.tint, s.bind
        draw(s, *a, **more)
        s.slot, s.tint, s.bind = slot, tint, bind
    return small


def moved(s, first, m):
    """Moves everything drawn since corner number `first`."""
    for i in range(first, len(s.points)):
        s.points[i] = (m @ np.append(s.points[i], 1.0))[:3]


def add(s, other, m, bone=0):
    """Takes over a finished piece; all of it hangs on one bone."""
    first, groups = len(s.points), s.group + 1
    s.points += [(m @ np.append(p, 1.0))[:3] for p in other.points]
    s.uvs += other.uvs
    s.tints += other.tints
    s.slots += other.slots
    s.cells += other.cells
    s.bones += [[bone, 0, 0, 0]] * len(other.points)
    s.weights += [[1.0, 0.0, 0.0, 0.0]] * len(other.points)
    s.smooth += [g + groups for g in other.smooth]
    s.faces += [tuple(c + first for c in f) for f in other.faces]
    s.group = groups + other.group + 1


def shield_at(s, kind, at, out, up=vec(0, 0, 1), size=1.0, bone=0):
    """A shield that hangs on a wall whose outside looks towards `out`."""
    y = -unit(out)
    x = unit(np.cross(y, up))
    m = place(np.column_stack((x, y, np.cross(x, y))) * size, at)
    add(s, gear.shield(min(s.detail + (1 if s.detail else 0), 2), kind), m @ np.linalg.inv(REST["shield"]), bone)


@keeping
def nails(s, points, out, size=.035, slot="fixed", tint=IRON):
    if s.detail:
        return
    s.use(slot, tint)
    m = frame(out, vec(.1, .2, 1) if abs(out[2]) < .9 else vec(0, 1, 0))
    for p in points:
        s.tube(place(m, p), [(0, size, size), (size * .8, .001, .001)], "iron", 5)


@keeping
def sleeve(s, a, b, at, wide, thick=None, long=.14, strip="iron", slot="fixed", tint=IRON):
    """A band of metal around a timber from a to b; `at` is a share of its length."""
    if s.detail == 2:
        return
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    s.use(slot, tint)
    c = a + (b - a) * at - d * long / 2
    beam(s, c, c + d * long, wide * 1.10, (thick or wide) * 1.10, strip, .0)


@keeping
def rope(s, a, b, r=.03, sag=0.0, bone=None, tint=ROPE, steps=6):
    a, b = np.asarray(a, float), np.asarray(b, float)
    s.use("fixed", tint, bone)
    n = steps if sag and s.detail < 2 else 1
    s.sweep([a + (b - a) * i / n - vec(0, 0, sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)], r, "wicker", s.segments(5, 4, 3), up=vec(.2, 1, .1), caps=False)


@keeping
def coil(s, centre, axis, r, wide, turns, thick=.035, tint=ROPE):
    """Rope wound around something."""
    axis = unit(axis)
    s.use("fixed", tint)
    if s.detail:
        s.tube(place(frame(axis, vec(.3, .2, 1)), centre - axis * wide / 2), [(0, r, r), (.01, r + thick, r + thick), (wide - .01, r + thick, r + thick), (wide, r, r)], "wicker", s.segments(8, 6, 5))
        return
    m = frame(axis, vec(.3, .2, 1))
    n = turns * 10
    s.sweep([centre + axis * (i / n - .5) * wide + m @ vec(math.cos(2 * math.pi * i / 10), math.sin(2 * math.pi * i / 10), 0) * (r + thick * .6) for i in range(n + 1)], thick, "wicker", 5, up=axis)


def boards(s, corner, along, across, count, thick=.06, tint=WOOD, slot="fixed", strip="wood", gap=.025, uneven=.03, seed=1):
    """A surface of boards that lie side by side; `along` and `across` span it. The outside is where along x across points."""
    rng = np.random.default_rng(seed)
    corner, along, across = (np.asarray(v, float) for v in (corner, along, across))
    if s.detail == 2:
        count = max(1, count // 3)
    length, wide = float(np.linalg.norm(along)), float(np.linalg.norm(across)) / count
    d, w = unit(along), unit(across)
    n = np.cross(d, w)
    m = np.column_stack((w, n, d))
    if np.linalg.det(m) < 0:
        m[:, 1] *= -1
    for i in range(count):
        k = .86 + .22 * rng.random()
        s.use(slot, tuple(min(v * k, 1.0) for v in tint) if slot == "fixed" else (k, k, k))
        a = corner + w * wide * (i + .5) + n * thick / 2 - d * uneven * rng.random()
        s.box(place(m, a), (wide - (gap if s.detail == 0 else 0), thick, length + uneven * 2 * rng.random()), strip)


def ragged(s, grid, strip, slot="fixed", tint=None, thick=.03, seed=2, torn=.12, v=(0, 1)):
    """A hide or cloth whose lowest row is torn."""
    rng = np.random.default_rng(seed)
    grid = [[np.asarray(p, float) for p in row] for row in grid]
    down = [b - a for a, b in zip(grid[-2], grid[-1])]
    grid[-1] = [p + unit(d) * torn * (rng.random() - .6) for p, d in zip(grid[-1], down)]
    s.use(slot, tint)
    s.sheet(grid, strip, None, thickness=thick, v=v)


def ball(s, c, r, strip="skin", tint=STONE, slot="fixed", bone=None, rough=0.0):
    s.use(slot, tint, bone)
    n = s.segments(6, 4, 3)
    rings = [(-r * math.cos(math.pi * i / n), max(r * math.sin(math.pi * i / n), .002), max(r * math.sin(math.pi * i / n), .002)) for i in range(n + 1)]
    s.tube(place(turn(17 * c[0], 23 * c[1], 0), c), rings, strip, s.segments(10, 7, 5), shape=(lambda k, a: 1 + rough * math.sin(3 * a + k * 2)) if rough else None)


def pile(s, c, r, rows=3, tint=STONE):
    """Round stones as a pyramid."""
    for level in range(rows):
        n = rows - level
        for i in range(n):
            for j in range(n):
                ball(s, c + vec((i - (n - 1) / 2) * 2 * r, (j - (n - 1) / 2) * 2 * r, r + level * r * 1.42), r, tint=tuple(v * (.88 + .05 * ((i * 3 + j * 5 + level) % 5)) for v in tint))


def barrel(s, c, r=.42, h=1.05, lying=None):
    m = place(EYE if lying is None else frame(lying, vec(0, 0, 1)), c)
    s.use("fixed", WOOD)
    curve = [(h * i / 6, r * (.82 + .18 * math.sin(math.pi * i / 6)), r * (.82 + .18 * math.sin(math.pi * i / 6))) for i in range(7)] if s.detail == 0 else [(0, r * .82, r * .82), (h / 2, r, r), (h, r * .82, r * .82)]
    s.tube(m, curve, "wood", s.segments(14, 9, 6), cap=(True, True))
    if s.detail < 2:
        s.use("fixed", IRON)
        for z, k in ((.10, .885), (.28, .965), (.72, .965), (.90, .885)):
            s.tube(m, [(h * z - .03, r * k * 1.015, r * k * 1.015), (h * z + .03, r * k * 1.015, r * k * 1.015)], "iron", s.segments(14, 9))


def crate(s, c, size, spin=0.0, tint=PALE, lid=True):
    x, y, z = size
    m = place(turn(z=spin), c)
    s.use("fixed", tint)
    s.box(m, size, "wood", bevel=.02)
    if s.detail < 2:
        s.use("fixed", tuple(v * .8 for v in tint))
        for i in (-1, 1):
            for j in (-1, 1):
                s.box(m @ place(EYE, vec(i * x / 2, j * y / 2, -.01)), (.10, .10, z + .04), "wood")
            for h in (.0, z - .09):
                s.box(m @ place(EYE, vec(0, i * (y / 2 + .012), h)), (x, .03, .10), "wood")
                s.box(m @ place(EYE, vec(i * (x / 2 + .012), 0, h)), (.03, y, .10), "wood")


def amphora(s, c, h=1.15, lean=(0, 0), tint=(.76, .46, .30)):
    m = place(turn(lean[0], lean[1], 0), c)
    s.use("fixed", tint)
    s.tube(m, [(0, .03, .03), (.10 * h, .07, .07), (.35 * h, .20 * h, .20 * h), (.62 * h, .235 * h, .235 * h), (.76 * h, .16 * h, .16 * h), (.82 * h, .065 * h, .065 * h), (.96 * h, .06 * h, .06 * h), (h, .085 * h, .085 * h)], "skin", s.segments(12, 8, 5), cap=(False, True))
    if s.detail < 2:
        for x in (-1, 1):
            s.sweep([(m @ np.append(vec(x * a * h, 0, b * h), 1))[:3] for a, b in ((.06, .95), (.16, .93), (.18, .82), (.15, .74))], .022 * h, "skin", 4, up=vec(0, 1, 0))


def sack(s, c, r=.42, h=.75, tint=(.80, .70, .52), lean=0.0):
    s.use("fixed", tint)
    m = place(turn(lean, lean * .5, 40 * c[0]), c)
    s.tube(m, [(0, r * .8, r * .7), (.10 * h, r, r * .85), (.45 * h, r * .98, r * .82), (.75 * h, r * .60, r * .55), (.86 * h, r * .22, r * .22), (h, r * .36, r * .34)], "wool", s.segments(12, 8, 5), cap=(True, True), shape=lambda k, a: 1 + (.05 * math.sin(5 * a + k) if s.detail == 0 else 0))
    if s.detail < 2:
        coil(s, (m @ vec(0, 0, .86 * h, 1))[:3], m[:3, 2], r * .20, .06, 2, .02)


def bale(s, c, size, slot="player", tint=None, spin=0.0, strip="wool"):
    m = place(turn(z=spin), c)
    s.use(slot, tint)
    s.box(m, size, strip, bevel=.10)
    if s.detail < 2:
        s.use("fixed", ROPE)
        for t in (-.28, .28):
            s.box(m @ place(EYE, vec(0, t * size[1], -.015)), (size[0] + .04, .05, size[2] + .03), "wicker")


def grip(s, a, b, r=.045, bone=None):
    s.use("fixed", DARK, bone)
    s.rod(a, b, r, None, "wood", s.segments(6, 5, 3))


def windlass(s, c, wide, bone=E["crank"], r=.13, spokes=4, reach=.55, tint=WOOD):
    """A drum along the x axis with handspikes on both ends, and rope on it."""
    s.use("fixed", tint, bone)
    s.rod(c - vec(wide / 2, 0, 0), c + vec(wide / 2, 0, 0), r, None, "wood", s.segments(10, 7, 5))
    for x in (-1, 1):
        e = c + vec(x * (wide / 2 - .10), 0, 0)
        for i in range(spokes // 2):
            a = math.pi * i / (spokes // 2) + .4
            d = vec(0, math.cos(a), math.sin(a)) * reach
            grip(s, e - d, e + d, .038, bone)
    s.use(None, None, bone)
    if s.detail < 2:
        coil(s, c, vec(1, 0, 0), r, wide * .22, 4)
    s.use(bone=0)


# Rams -----------------------------------------------------------------------------------------------------------------

RAM = dict(wheel=.95, axles=(-3.3, 3.3), hang=2.45, ridge=5.35)     # what the movements have to know


def ram_head(s, kind, y, z, r):
    """The front end of the beam, at bone "log"."""
    b = E["log"]
    front = place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, y, z))
    if kind == "ram":                   # head of a ram, bronze or iron
        s.use("metal", None, b)
        n = s.segments(16, 10, 7)
        s.tube(front, [(-.50, r * 1.12, r * 1.12), (0, r * 1.15, r * 1.15), (.10, r * 1.18, r * 1.25, 0, .02), (.35, r * 1.05, r * 1.25, 0, .06), (.60, r * .85, r * .98, 0, -.02), (.90, r * .66, r * .70, 0, -.13), (1.12, r * .58, r * .56, 0, -.20), (1.22, r * .34, r * .32, 0, -.21), (1.25, .01, .01, 0, -.21)], "bronze", n)
        for x in (-1, 1):
            spiral = []
            for i in range(s.segments(17, 10, 6)):
                t = i / (s.segments(17, 10, 6) - 1)
                a, q = 1.2 + 6.6 * t, r * (1.02 - .66 * t)
                spiral.append(vec(x * (r * .80 + .34 * t), y - .34 - q * math.cos(a) * .9 + .10, z + .12 + q * math.sin(a) * .9))
            s.sweep(spiral, [r * (.40 - .30 * i / (len(spiral) - 1)) for i in range(len(spiral))], "bronze", s.segments(8, 6, 4), up=vec(1, 0, 0))
            if s.detail < 2:
                s.use("fixed", (.12, .10, .10), b)
                s.tube(place(frame(vec(x, -.5, .1), vec(0, 0, 1)), vec(x * r * .88, y - .62, z + .12)), [(-.03, .07, .055), (.02, .05, .04), (.03, .002, .002)], "iron", 7)
                s.use("metal", None, b)
    elif kind == "cap":                 # blunt iron cap with bands
        s.use("metal", None, b)
        s.tube(front, [(-.75, r * 1.06, r * 1.06), (-.70, r * 1.16, r * 1.16), (0, r * 1.18, r * 1.18), (.22, r * 1.02, r * 1.02), (.38, r * .62, r * .62), (.42, .01, .01)], "iron", s.segments(16, 10, 7))
        s.use("fixed", IRON, b)
        for q in (-.55, -.25):
            s.tube(front, [(q - .06, r * 1.24, r * 1.24), (q + .06, r * 1.24, r * 1.24)], "iron", s.segments(16, 10, 7))
    elif kind == "spike":               # a long bronze point like that of a spear
        s.use("metal", None, b)
        s.tube(front, [(-.60, r * 1.08, r * 1.08), (0, r * 1.20, r * 1.20), (.12, r * .95, r * .95), (.30, r * 1.00, r * .62), (.85, r * .72, r * .40), (1.55, .02, .02)], "bronze", s.segments(16, 8, 6))
    elif kind == "elephant":            # carved head of an elephant with trunk and tusks
        s.use("metal", None, b)
        s.tube(front, [(-.55, r * 1.05, r * 1.05), (-.1, r * 1.35, r * 1.40, 0, .10), (.30, r * 1.30, r * 1.42, 0, .14), (.60, r * .95, r * 1.05, 0, .02), (.80, r * .60, r * .62, 0, -.16)], "bronze", s.segments(16, 10, 7), cap=(False, True))
        s.sweep([vec(0, y - .62, z - .10), vec(0, y - .95, z - .32), vec(0, y - 1.12, z - .72), vec(0, y - 1.30, z - 1.02), vec(0, y - 1.58, z - 1.02), vec(0, y - 1.66, z - .82)], [r * .52, r * .42, r * .34, r * .27, r * .22, r * .16], "bronze", s.segments(9, 6, 4), up=vec(1, 0, 0))
        for x in (-1, 1):
            s.use("fixed", (.92, .88, .78), b)
            s.sweep([vec(x * r * .62, y - .66, z - .20), vec(x * r * .85, y - 1.0, z - .36), vec(x * r * .80, y - 1.35, z - .22)], [r * .20, r * .15, .01], "skin", s.segments(7, 5, 4), up=vec(1, 0, 0))
            s.use("metal", None, b)
            ear = [[vec(x * (r * 1.20 + .05 + .30 * j / 3), y - .10 + .32 * i / 3 - .12 * j / 3, z + .46 - (.95 - .25 * j / 3) * i / 3 - .05 * j) for j in range(4)] for i in range(4)]
            s.sheet(ear, "bronze", None, thickness=.03 * x)
    elif kind == "lion":
        s.use("metal", None, b)
        s.tube(front, [(-.60, r * 1.08, r * 1.08), (-.10, r * 1.18, r * 1.18), (0, r * 1.55, r * 1.55), (.18, r * 1.42, r * 1.42), (.24, r * 1.0, r * 1.05), (.50, r * .92, r * .95), (.72, r * .62, r * .55, 0, -.10), (.86, r * .50, r * .40, 0, -.12)], "bronze", s.segments(18, 10, 7), cap=(False, True), shape=lambda k, a: 1 + (.10 * math.cos(9 * a) if k in (2, 3) and s.detail == 0 else 0))


def log(s, y0, y1, z, r, bark=False, bands=(), carved=False):
    s.use("fixed", (.50, .38, .27) if bark else (.60, .42, .26), E["log"])
    n = s.segments(14, 9, 6)
    k = 7 if s.detail == 0 else 3
    s.tube(place(frame(vec(0, 1, 0), vec(0, 0, 1)), vec(0, y0, z)), [((y1 - y0) * i / (k - 1), r * (1 - .10 * i / (k - 1)) * (1 + (.03 * math.sin(i * 2.4) if bark else 0)), r * (1 - .10 * i / (k - 1))) for i in range(k)], "wood", n, cap=(True, True), shape=(lambda i, a: 1 + .05 * math.sin(4 * a + i)) if bark and s.detail == 0 else None)
    s.use("fixed", IRON, E["log"])
    for y in bands:
        s.tube(place(frame(vec(0, 1, 0), vec(0, 0, 1)), vec(0, y - .07, z)), [(0, r * 1.05, r * 1.05), (.14, r * 1.05, r * 1.05)], "iron", n)


def slings(s, ys, z, top, r, tint=ROPE, chain=False):
    """Ropes on which the beam hangs. They lean with the bone "rope"."""
    for y in ys:
        for x in (-1, 1):
            rope(s, vec(x * .10, y, top), vec(x * r * 1.02, y, z), .05, bone=E["rope"], tint=IRON if chain else tint)
        s.use("fixed", IRON if chain else tint, E["log"])
        s.tube(place(frame(vec(0, 1, 0), vec(0, 0, 1)), vec(0, y - .12, z)), [(0, r * 1.03, r * 1.03), (.03, r * 1.14, r * 1.14), (.21, r * 1.14, r * 1.14), (.24, r * 1.03, r * 1.03)], "wicker", s.segments(12, 8, 6))
    s.use(bone=0)


def chassis(s, wide=2.45, long=(-4.7, 4.7), z=1.15, tint=WOOD, spokes=0, wheel_x=3.0, wheel_tint=None, radius=None, axles=None, thick=.34):
    """The lower frame with its axles and wheels."""
    radius, axles = radius or RAM["wheel"], axles or RAM["axles"]
    s.use("fixed", tint, 0)
    for x in (-1, 1):
        beam(s, vec(x * wide, long[0], z), vec(x * wide, long[1], z), thick, thick * 1.1)
        for t in (.06, .5, .94):
            sleeve(s, vec(x * wide, long[0], z), vec(x * wide, long[1], z), t, thick, thick * 1.1)
    s.use("fixed", tuple(v * .9 for v in tint), 0)
    for y in (long[0] + .25, long[1] - .25, 0):
        beam(s, vec(-wide - .2, y, z), vec(wide + .2, y, z), thick * .8, thick * .9)
    for i, y in enumerate(axles):
        s.use("fixed", DARK, 0)
        beam(s, vec(-wheel_x, y, radius), vec(wheel_x, y, radius), .20)
        for x in (-1, 1):
            wheel(s, x * wheel_x, y, radius, radius, spokes or 6, .24, 1 + i, wheel_tint or tint, solid=not spokes, hub=.24, cap="iron")
    s.use(bone=0)


def profile_roof(s, profile, y0, y1, kind, tint=None, seed=3, lap=.05, inside=True):
    """A roof along y over `profile` (points x, z from the eave at -x over the ridge to +x)."""
    pts = [vec(x, 0, z) for x, z in profile]
    s.use(bone=0)
    outs = []
    for a, b in zip(pts, pts[1:]):
        d = b - a
        outs.append(unit(vec(-d[2], 0, d[0])))
    if inside:                          # the boards below the cover
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            n = max(1, round(float(np.linalg.norm(b - a)) / .42))
            boards(s, a + vec(0, y0, 0) - outs[i] * .08, vec(0, y1 - y0, 0), b - a, n, .07, tint=(.55, .40, .27) if tint is None else tuple(v * .8 for v in tint), seed=seed + i)
    if kind == "planks":
        return
    if kind in ("hides", "wicker", "quilt", "felt"):
        rng = np.random.default_rng(seed)
        strip = {"hides": "leather", "wicker": "wicker", "quilt": "quilt", "felt": "wool"}[kind]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            left = a[2] < b[2]          # hides overlap downwards: begin at the upper edge
            high, low = (b, a) if left else (a, b)
            columns = {"hides": 4, "wicker": 1, "quilt": 3, "felt": 2}[kind]
            for c in range(columns):
                ya, yb = y0 - .12 + (y1 - y0 + .24) * c / columns, y0 - .12 + (y1 - y0 + .24) * (c + 1) / columns + (.16 if c < columns - 1 else 0)
                k = .80 + .3 * rng.random()
                n, m = (6, 5) if s.detail == 0 else (3, 3) if s.detail == 1 else (2, 2)
                lift = .05 + .025 * (c % 2)
                grid = [[high + (low - high) * (q / (n - 1)) * 1.06 + vec(0, ya + (yb - ya) * j / (m - 1), 0) + outs[i] * (lift + (.03 * math.sin(j * 2.1 + q * 1.7 + c) if s.detail == 0 else 0)) for j in range(m)] for q in range(n)]
                ragged(s, grid, strip, "fixed" if tint else "third", tuple(v * k for v in tint) if tint else None, .04 if left else -.04, seed + 7 * c + i, .16 if kind == "hides" else .03)
                if kind == "hides" and s.detail == 0:
                    nails(s, [high + (low - high) * .04 + vec(0, ya + (yb - ya) * q, 0) + outs[i] * (lift + .03) for q in (.12, .5, .88)], outs[i], .045)
    elif kind in ("plates", "tiles", "scales"):
        strip = {"plates": "iron", "tiles": "skin", "scales": "scales"}[kind]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            left = a[2] < b[2]
            high, low = (b, a) if left else (a, b)
            size = float(np.linalg.norm(b - a))
            rows, columns = max(1, round(size / .62)), max(2, round((y1 - y0) / .78))
            if s.detail == 2:
                rows, columns = 1, 2
            for r in range(rows):
                for c in range(columns):
                    p, q = high + (low - high) * r / rows, high + (low - high) * min((r + 1.12) / rows, 1.03)
                    ya, yb = y0 + (y1 - y0) * c / columns, y0 + (y1 - y0) * (c + 1) / columns
                    k = .80 + .3 * ((r * 7 + c * 5) % 6) / 5
                    s.use("metal" if tint is None else "fixed", (k, k, k) if tint is None else tuple(v * k for v in tint))
                    grid = [[p + outs[i] * .035 + vec(0, ya + .015, 0), p + outs[i] * .035 + vec(0, yb - .015, 0)], [q + outs[i] * .075 + vec(0, ya + .015, 0), q + outs[i] * .075 + vec(0, yb - .015, 0)]]
                    s.sheet(grid, strip, None, both=s.detail < 2, thickness=.03 if left else -.03)
                    if s.detail == 0 and kind == "plates":
                        nails(s, [p + (q - p) * e + outs[i] * .07 + vec(0, ya + (yb - ya) * f, 0) for e in (.16, .84) for f in (.10, .90)], outs[i], .035)
    elif kind == "thatch":
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            left = a[2] < b[2]
            high, low = (b, a) if left else (a, b)
            layers = 3 if s.detail < 2 else 1
            rng = np.random.default_rng(seed + i)
            for r in reversed(range(layers)):
                p, q = high + (low - high) * r / layers, high + (low - high) * ((r + 1.35) / layers)
                m = s.segments(22, 9, 3)
                grid = [[p + (q - p) * e + outs[i] * (.10 + .16 * e + .05 * (layers - r)) + vec(0, y0 - .15 + (y1 - y0 + .3) * j / (m - 1), 0) + unit(low - high) * (.16 * rng.random() if e == 1 else 0) for j in range(m)] for e in (0, .5, 1)]
                s.use("fixed", tuple(v * (.86 + .07 * r) for v in (tint or STRAW)))
                s.sheet(grid, "hair", None, thickness=.10 if left else -.10)


def gable(s, profile, y, out, tint=WOOD, seed=1, low=None, hole=None):
    """Closes the end of a roof with upright boards; `hole` is (half width, height) of an opening in the middle."""
    xs = [p[0] for p in profile]
    top = lambda x: float(np.interp(x, xs, [p[1] for p in profile]))
    n = max(3, round((xs[-1] - xs[0]) / (.40 if s.detail < 2 else 1.1)))
    rng = np.random.default_rng(seed)
    for i in range(n):
        x = xs[0] + (xs[-1] - xs[0]) * (i + .5) / n
        base = low if low is not None else min(profile[0][1], profile[-1][1])
        if hole and abs(x) < hole[0]:
            base = hole[1]
        height = top(x) - .10 - base
        if height > .1:
            k = .85 + .2 * rng.random()
            s.use("fixed", tuple(v * k for v in tint), 0)
            s.box(place(EYE, vec(x, y + out * .03, base)), ((xs[-1] - xs[0]) / n - .02, .07, height), "wood")


def ram(name, profile, cover, cover_tint=None, wood=WOOD, head="ram", r=.40, sides=None, shields=None, spokes=0, wheel_tint=None, front="open", log_from=-6.6, log_to=4.3, more=None, posts=(-4.35, 0, 4.35), bark=False, bands=(-5.6, -1.6, 1.6), roof=(-4.9, 4.9), chain=False):
    @machine(name)
    def make(detail):
        s = Part(detail)
        chassis(s, tint=wood, spokes=spokes, wheel_tint=wheel_tint)
        eave_x, eave_z = abs(profile[0][0]), profile[0][1]
        ridge = RAM["ridge"]
        for y in posts:                 # frames that carry the roof
            for x in (-1, 1):
                s.use("fixed", wood, 0)
                top = float(np.interp(-2.45, [p[0] for p in profile], [p[1] for p in profile])) - .18
                beam(s, vec(x * 2.45, y, 1.3), vec(x * 2.45, y, top), .28)
                sleeve(s, vec(x * 2.45, y, 1.3), vec(x * 2.45, y, top), .10, .28)
                beam(s, vec(x * 2.45, y, top - .10), vec(x * .10, y, ridge - .02), .22)
                if s.detail < 2:        # braces
                    beam(s, vec(x * 2.45, y, top - 1.0), vec(x * 1.5, y, float(np.interp(-1.5, [p[0] for p in profile], [p[1] for p in profile])) - .35), .15)
            s.use("fixed", wood, 0)
            if y != 0 or s.detail < 2:
                beam(s, vec(-2.5, y, 3.75), vec(2.5, y, 3.75), .18) if y == 0 else None
        s.use("fixed", DARK, 0)
        beam(s, vec(0, roof[0] - .1, ridge), vec(0, roof[1] + .1, ridge), .30)
        for y in (-2.6, 2.6):
            coil(s, vec(0, y, ridge), vec(0, 1, 0), .20, .34, 4)
        profile_roof(s, profile, roof[0], roof[1], cover, cover_tint)
        if sides:                       # walls below the eaves
            kind, low, tint = sides
            for x in (-1, 1):
                if kind == "boards":
                    boards(s, vec(x * 2.62, -4.6 * x, low), vec(0, 9.2 * x, 0), vec(0, 0, eave_z - low - .05), max(2, round((eave_z - low) / .40)), .07, tint or wood, seed=4 + x)
                else:
                    n, m = (5, 12) if s.detail == 0 else (3, 5) if s.detail == 1 else (2, 2)
                    grid = [[vec(x * (2.66 + (.03 * math.sin(j * 1.3 + i) if s.detail == 0 else 0)), -4.6 + 9.2 * j / (m - 1), eave_z - .05 - (eave_z - low) * i / (n - 1)) for j in range(m)] for i in range(n)]
                    ragged(s, grid, {"wicker": "wicker", "hides": "leather", "cloth": "wool", "quilt": "quilt"}[kind], "main" if tint == "main" else "fixed", None if tint == "main" else tint, -.04 * x, 5, .10 if kind == "hides" else .02)
        if front == "boards":
            gable(s, profile, roof[0] + .25, -1, wood, low=max(2.9, eave_z - .3), hole=(.65, 3.3))
            gable(s, profile, roof[1] - .25, 1, wood, 3, low=max(3.2, eave_z), hole=None)
        if shields:
            kind, ys, high, out, size = shields
            for x in (-1, 1):
                for y in ys:
                    shield_at(s, kind, vec(x * (2.86 + out[0]), y, high), unit(vec(x, 0, out[1])), size=size)
        slings(s, (-2.6, 2.6), RAM["hang"], ridge - .1, r, chain=chain)
        log(s, log_from, log_to, RAM["hang"], r, bark, bands)
        ram_head(s, head, log_from, RAM["hang"], r)
        s.use(bone=0)
        if more:
            more(s)
        return s
    return make


GABLE = [(-3.45, 3.30), (0, 5.65), (3.45, 3.30)]
STEEP = [(-3.30, 2.55), (0, 5.85), (3.30, 2.55)]
ROUND = [(-3.15, 3.05), (-2.85, 4.10), (-2.05, 4.98), (-1.05, 5.50), (0, 5.66), (1.05, 5.50), (2.05, 4.98), (2.85, 4.10), (3.15, 3.05)]
LOW = [(-3.60, 2.60), (-1.6, 4.65), (0, 5.60), (1.6, 4.65), (3.60, 2.60)]
BOX = [(-3.0, 4.45), (-2.8, 5.20), (-1.4, 5.62), (0, 5.70), (1.4, 5.62), (2.8, 5.20), (3.0, 4.45)]


def pennant(s, at, high=1.8, size=(1.1, .62), slot="player", swallow=True):
    """A small flag on a pole; it flutters with the bone "flag"."""
    s.use("fixed", DARK, 0)
    s.rod(at, at + vec(0, 0, high), .045, .03, "wood", s.segments(6, 4, 3))
    s.use("metal", None, 0)
    s.tube(place(EYE, at + vec(0, 0, high)), [(0, .05, .05), (.06, .07, .07), (.18, .004, .004)], "bronze", s.segments(7, 5, 3))
    n = s.segments(7, 5, 3)
    top = at + vec(0, 0, high - .08)
    grid = [[top + vec(.05 * math.sin(3.4 * j / (n - 1)) * (1 if s.detail < 2 else 0), .04 + size[0] * j / (n - 1), -size[1] * i / 2 * (1 - (.0 if swallow else .9) * j / (n - 1)) - .04 * j / (n - 1)) for j in range(n)] for i in range(3)]
    if swallow:
        grid[1][-1] = grid[1][-1] - vec(0, .24 * size[0], 0)
    s.use(slot, None, E["flag"])
    s.sheet(grid, "linen", None, thickness=.012)
    s.use(bone=0)


def steps_front(s):
    pennant(s, vec(0, 4.6, 5.7), 1.5)


ram("ram.athenian", GABLE, "hides", (.62, .47, .33), head="ram", shields=("aspis", (-3.1, -1.0, 1.1, 3.2), 2.75, (.02, .15), .98), front="boards", more=steps_front)
ram("ram.spartan", LOW, "planks", wood=(.56, .40, .26), head="ram", sides=("hides", 1.5, (.50, .16, .12)), shields=("aspis", (-3.1, 0, 3.1), 2.35, (.06, .25), 1.05), front="boards", more=steps_front)


def mantlet(s):
    """An upright front wall with player cloth, for the Macedonian ram."""
    s.use("fixed", DARK, 0)
    for x in (-1, 1):
        beam(s, vec(x * 2.9, -5.15, 1.5), vec(x * 2.6, -5.0, 5.0), .22)
        boards(s, vec(x * .75, -5.22, 1.6), vec(0, 0, 3.0), vec(x * 2.05, 0, 0), 5, .08, (.60, .44, .29), seed=6)
    boards(s, vec(-.75, -5.22, 3.35), vec(0, 0, 1.25), vec(1.5, 0, 0), 3, .08, (.60, .44, .29), seed=7)
    n = s.segments(9, 5, 3)
    for x in (-1, 1):
        ragged(s, [[vec(x * (.85 + 1.75 * j / (n - 1)), -5.33 - (.03 * math.sin(j * 1.9) if s.detail == 0 else 0), 4.5 - 1.25 * i / 2) for j in range(n)] for i in range(3)], "linen", "player", None, .02 * x, 3, .04)
    pennant(s, vec(0, 4.6, 5.7), 1.6)


ram("ram.macedonian", GABLE, "plates", head="ram", r=.42, shields=("aspis", (-3.6, -1.2, 1.2, 3.6), 2.55, (.02, .1), .86), more=mantlet, sides=("boards", 1.55, None))


def roman_extras(s):
    for x in (-1, 1):
        for y in (-3.3, -1.1, 1.1, 3.3):
            shield_at(s, "scutum", vec(x * 2.95, y, 2.42), vec(x, 0, .02), size=.98)
    s.use("metal", None, 0)
    if s.detail < 2:                    # iron ridge and an eagle's perch
        for y in np.linspace(-4.6, 4.6, 9):
            s.box(place(EYE, vec(0, y, 5.70)), (.40, .12, .12), "iron")
    pennant(s, vec(0, 4.7, 5.7), 1.9, (.9, .9), swallow=False)


ram("ram.roman", ROUND, "plates", head="ram", r=.42, spokes=8, more=roman_extras, front="boards", chain=True)


def celtic_extras(s):
    for x in (-1, 1):
        for y in (-3.4, -1.15, 1.15, 3.4):
            shield_at(s, "long" if (y > 0) == (x > 0) else "oval", vec(x * 2.78, y, 3.62), unit(vec(x, 0, .95)), size=.95)
    for y in (-4.95, 4.95):             # carved ends of the ridge
        s.use("fixed", (.50, .36, .24), 0)
        for x in (-1, 1):
            beam(s, vec(-x * .55, y, 5.35), vec(x * .62, y, 6.75), .17, .12)
    if s.detail < 2:
        s.use("fixed", (.90, .86, .76), 0)
        s.tube(place(frame(vec(0, -1, .1), vec(0, 0, 1)), vec(0, -5.05, 5.55)), [(0, .16, .20), (.18, .15, .18), (.34, .09, .10), (.42, .05, .05)], "skin", 9, cap=(True, True))
        for x in (-1, 1):               # a cattle skull
            s.sweep([vec(x * .12, -5.12, 5.70), vec(x * .42, -5.14, 5.76), vec(x * .56, -5.18, 6.05)], [.05, .04, .008], "hide", 6, up=vec(0, 1, 0))


ram("ram.celtic", STEEP, "thatch", (.74, .60, .36), wood=(.52, .38, .26), head="cap", r=.46, sides=("wicker", 1.4, (.66, .52, .34)), more=celtic_extras, bark=True)
ram("ram.germanic", STEEP, "hides", (.48, .38, .30), wood=(.50, .37, .26), head="cap", r=.48, sides=("hides", 1.35, (.42, .33, .27)), bark=True, more=lambda s: [shield_at(s, "hexagon", vec(x * 2.68, y, 3.60), unit(vec(x, 0, .95)), size=1.0) for x in (-1, 1) for y in (-2.2, 2.2)])


def iberian_extras(s):
    for x in (-1, 1):
        for y in (-3.4, -1.7, 0, 1.7, 3.4):
            shield_at(s, "small", vec(x * (2.85 - .3 * (int(abs(y) * 10) % 4 > 1)), y, 3.62 + .3 * (int(abs(y) * 10) % 4 > 1)), unit(vec(x, 0, .98)), size=1.2)
    pennant(s, vec(0, 4.6, 5.65), 1.4)


ram("ram.iberian", LOW, "wicker", (.76, .62, .40), wood=(.58, .42, .28), head="cap", r=.40, sides=("hides", 1.6, (.55, .40, .28)), more=iberian_extras)


def persian_extras(s):
    """A turret with battlements over the front, after the Assyrian reliefs, and a fringe of quilted cloth."""
    s.use("fixed", (.60, .44, .30), 0)
    for x in (-1, 1):
        for y in (-4.6, -1.9):
            beam(s, vec(x * 1.7, y, 5.0), vec(x * 1.55, y, 7.6), .22)
    outline = [(-1.75, -1.75), (-1.75, -4.75), (1.75, -4.75), (1.75, -1.75), (-1.75, -1.75)]
    s.use(bone=0)
    wall(s, outline, 5.2, 7.5, "main", "fixed", "quilt", border="border_triangles", rail=.07, rail_slot=("fixed", DARK), band=.26)
    boards(s, vec(-1.7, -4.7, 6.55), vec(3.4, 0, 0), vec(0, 2.9, 0), 6, .06)
    s.use("second", None, 0)
    for x, y in [(a, -4.75) for a in (-1.45, -.5, .5, 1.45)] + [(a, -1.75) for a in (-1.45, -.5, .5, 1.45)] + [(b, y) for b in (-1.75, 1.75) for y in (-3.8, -2.7)]:
        s.box(place(EYE, vec(x, y, 7.5)), (.46 if abs(y) > 4 or y == -1.75 else .16, .16 if abs(y) > 4 or y == -1.75 else .46, .26), "quilt")
        s.box(place(EYE, vec(x, y, 7.74)), (.22 if abs(y) > 4 or y == -1.75 else .16, .16 if abs(y) > 4 or y == -1.75 else .22, .22), "quilt")
    for x in (-1, 1):
        shield_at(s, "violin", vec(x * 1.92, -3.25, 6.25), vec(x, 0, 0), size=.80)
        for y in (-3.4, 0, 3.4):
            shield_at(s, "spara", vec(x * 2.86, y, 2.75), vec(x, 0, 0), size=.92)
    if s.detail < 2:
        s.use("fixed", (.08, .07, .07), 0)
        s.box(place(EYE, vec(0, -4.79, 6.5)), (.55, .05, .55), "wood")
    pennant(s, vec(0, 4.6, 5.6), 1.6)


ram("ram.persian", BOX, "quilt", (.62, .42, .30), wood=(.62, .45, .30), head="spike", r=.38, sides=("quilt", 1.35, "main"), more=persian_extras, spokes=8, wheel_tint=(.55, .38, .24), front="boards")


def maurya_extras(s):
    for x in (-1, 1):
        for y in (-3.3, -1.1, 1.1, 3.3):
            shield_at(s, "maurya", vec(x * 2.92, y, 2.55), vec(x, 0, .05), size=.95)
    s.use("metal", None, 0)
    for y in (-4.95, -2.5, 0, 2.5, 4.95):
        s.tube(place(EYE, vec(0, y, 5.68)), [(0, .16, .16), (.10, .22, .22), (.26, .12, .12), (.38, .14, .14), (.62, .005, .005)], "bronze", s.segments(10, 6, 4))
    n = s.segments(12, 7, 4)            # an arched front like that of a hall
    s.use("second", None, 0)
    s.sweep([vec(3.15 * math.cos(math.pi * i / n), -5.0, 3.05 + 2.75 * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)], .15, "wood", s.segments(8, 5, 4), up=vec(0, 1, 0))
    pennant(s, vec(0, 4.7, 6.2), 1.7)


ram("ram.maurya", ROUND, "felt", (.80, .52, .26), wood=(.60, .38, .24), head="elephant", r=.40, spokes=12, wheel_tint=(.66, .38, .20), sides=("cloth", 1.9, "main"), more=maurya_extras)


@machine("ram.carried")
def carried_ram(detail):
    """A tree trunk that six men carry on cross bars."""
    s = Part(detail)
    log(s, -5.6, 5.2, 1.95, .38, True, (-4.7, -2.4, 2.6))
    ram_head(s, "cap", -5.6, 1.95, .38)
    for y in (-3.0, .2, 3.4):
        grip(s, vec(-1.35, y, 1.92), vec(1.35, y, 1.92), .065, E["log"])
        s.use(bone=E["log"])
        coil(s, vec(0, y, 1.95), vec(0, 1, 0), .38, .28, 3)
        s.use(bone=E["log"])
    if s.detail == 0:
        s.use("fixed", (.50, .38, .27), E["log"])
        for i, (y, a) in enumerate(((-1.4, 40), (1.6, 200), (4.4, 95), (-3.9, 300))):   # stumps of branches
            d = vec(math.cos(math.radians(a)), .35, math.sin(math.radians(a)))
            s.rod(vec(0, y, 1.95) + d * .30, vec(0, y, 1.95) + d * .58, .09, .06, "wood", 7)
    return s


# Siege towers ---------------------------------------------------------------------------------------------------------

TOWER = dict(wheel=1.15, axles=(-3.9, -1.3, 1.3, 3.9), high=24.0)


def tower(name, wood=WOOD, front="plates", crown="battlements", side="boards", cover=(.58, .43, .31), low=4.7, high_=3.35, floors=6, rail_slot="second", plates="iron"):
    @machine(name)
    def make(detail):
        s = Part(detail)
        base, top = 1.7, TOWER["high"]
        half = lambda z: low + (high_ - low) * (z - base) / (top - base)
        chassis(s, wide=low - .15, long=(-low - .2, low + .2), z=1.5, tint=wood, wheel_x=low + .28, radius=TOWER["wheel"], axles=TOWER["axles"], thick=.46)
        floor = [base + (top - base) * i / floors for i in range(floors + 1)]
        for x in (-1, 1):               # corner posts
            for y in (-1, 1):
                s.use("fixed", wood, 0)
                a, b = vec(x * half(base), y * half(base), base), vec(x * half(top), y * half(top), top + .3)
                beam(s, a, b, .42)
                for t in np.arange(1, floors) / floors:
                    sleeve(s, a, b, t, .42, long=.20)
        for z in floor:                 # beams around every storey, their ends stick out
            h = half(z)
            s.use("fixed", tuple(v * .85 for v in wood), 0)
            for q in (-1, 1):
                beam(s, vec(-h - .45, q * h, z), vec(h + .45, q * h, z), .30)
                beam(s, vec(q * h, -h - .45, z + .02), vec(q * h, h + .45, z + .02), .30)
        for k, (z0, z1) in enumerate(zip(floor, floor[1:])):
            for face in range(4):       # 0 front, 1 right, 2 back, 3 left
                rot = turn(z=90 * face)
                q = lambda u, z, out=.0: rot @ vec(u * half(z), -half(z) - out, z)
                hatch = (k % 2 == 1 or face == 0) and 0 < k < floors - 1 and face != 2
                kind = front if face == 0 else side
                columns = 10 if s.detail == 0 else 6 if s.detail == 1 else 2
                gap = .24 if hatch else 0
                for i in range(columns):        # upright boards, with a loophole in the middle
                    u0, u1 = -1 + 2 * i / columns, -1 + 2 * (i + 1) / columns
                    middle = (u0 + u1) / 2
                    parts = [(z0 + .10, z1 - .10)]
                    if hatch and abs(middle) < gap:
                        parts = [(z0 + .10, z0 + (z1 - z0) * .34), (z0 + (z1 - z0) * .80, z1 - .10)]
                    for a, b in parts:
                        c = .84 + .24 * ((i * 5 + k * 3 + face * 7) % 7) / 6
                        s.use("fixed", tuple(v * c for v in wood), 0)
                        low_, up_ = q(middle, a, -.02), q(middle, b, -.02)
                        beam(s, low_, up_, (u1 - u0) * half((a + b) / 2) - .02, .09, "wood", 0, up=rot @ vec(0, 1, 0))
                if hatch and s.detail < 2:      # dark inside, a frame and a lifted shutter
                    mid0, mid1 = z0 + (z1 - z0) * .34, z0 + (z1 - z0) * .80
                    s.use("fixed", (.07, .06, .06), 0)
                    s.box(place(rot, q(0, mid0, -.35)), (gap * 2.3 * half(z0), .05, mid1 - mid0), "wood")
                    s.use("fixed", DARK, 0)
                    w = gap * half(z0) * 1.05
                    for u in (-1, 1):
                        beam(s, rot @ vec(u * w, -half(mid0) - .05, mid0 - .1), rot @ vec(u * w, -half(mid1) - .05, mid1 + .1), .14)
                    beam(s, rot @ vec(-w - .1, -half(mid0) - .05, mid0), rot @ vec(w + .1, -half(mid0) - .05, mid0), .14)
                    s.use("third", None, 0)
                    a, b = rot @ vec(0, -half(mid1) - .10, mid1 + .05), rot @ vec(0, -half(mid1) - 1.0, mid1 - .45)
                    beam(s, a, b, w * 2.0, .10, "leather", up=rot @ vec(0, 0, 1))
                if kind in ("plates", "hides") and s.detail < 2 and not (hatch and kind == "hides"):
                    rows, cols = (3, 5) if s.detail == 0 else (2, 3)
                    for r in range(rows):
                        for c in range(cols):
                            u0, u1 = -.98 + 1.96 * c / cols, -.98 + 1.96 * (c + 1) / cols
                            za, zb = z1 - .15 - (z1 - z0 - .3) * r / rows, z1 - .15 - (z1 - z0 - .3) * (r + 1.05) / rows
                            if hatch and abs((u0 + u1) / 2) < gap + .1:
                                continue
                            w = .82 + .3 * ((r * 7 + c * 5 + k * 3) % 6) / 5
                            if kind == "plates":
                                s.use("metal", (w, w, w), 0)
                                s.sheet([[q(u0 + .01, za, .06), q(u1 - .01, za, .06)], [q(u0 + .01, zb, .10), q(u1 - .01, zb, .10)]], plates, None, thickness=.02)
                                nails(s, [q(u, z_, .10) for u in (u0 + .05, u1 - .05) for z_ in (za - .12, zb + .12)], rot @ vec(0, -1, 0), .05)
                            elif r == 0:
                                n = 4 if s.detail == 0 else 2
                                ragged(s, [[q(u0 + (u1 - u0) * j / (n - 1), z1 - .12 - (z1 - z0) * .88 * i / 3, .08 + (.04 * math.sin(j * 2 + i) if s.detail == 0 else 0)) for j in range(n)] for i in range(4)], "leather", "fixed", tuple(v * w for v in cover), .03, r * 10 + c + k, .22)
                if face in (1, 3) and k in (1, 3) and s.detail < 2:     # crossed braces on the sides
                    s.use("fixed", tuple(v * .8 for v in wood), 0)
                    beam(s, q(-.95, z0 + .2, .08), q(.95, z1 - .2, .08), .18, .12)
        # Cloth in the colour of the player below the platform, and the platform itself.
        z = floor[-2] + .2
        for face in range(4):
            rot = turn(z=90 * face)
            n = s.segments(9, 5, 3)
            w = .55
            grid = [[rot @ vec((-w + 2 * w * j / (n - 1)) * half(top), -half(top - i * 1.1) - .20 - (.05 * math.sin(j * 1.8 + i) if s.detail == 0 else 0), top - .25 - i * 1.15) for j in range(n)] for i in range(4)]
            ragged(s, grid, "linen", "player", None, .02, face, .05)
        h = half(top) + .55
        s.use(bone=0)
        boards(s, vec(-h, -h, top + .18), vec(2 * h, 0, 0), vec(0, 2 * h, 0), 12, .10, wood)
        if crown == "battlements":
            for face in range(4):
                rot = turn(z=90 * face)
                boards(s, rot @ vec(-h, -h, top + .3), rot @ vec(2 * h, 0, 0), vec(0, 0, 1.15), 3, .10, wood, seed=face)
                s.use(rail_slot, None, 0)
                n = 5
                for i in range(n):
                    s.box(place(rot, rot @ vec(-h + 2 * h * (i + .5) / n, -h, top + 1.42)), (2 * h / n * .56, .12, .72), "wood")
        elif crown == "roof":           # an open storey below a hipped roof with lifted corners
            for face in range(4):
                rot = turn(z=90 * face)
                boards(s, rot @ vec(-h, -h, top + .3), rot @ vec(2 * h, 0, 0), vec(0, 0, .95), 3, .08, (.52, .16, .10), seed=face)
                s.use("fixed", (.50, .15, .10), 0)
                for x in (-1, 0):
                    beam(s, rot @ vec(x * (h - .1), -h + .1, top + .3), rot @ vec(x * (h - .1), -h + .1, top + 3.2), .24)
                e, r0, z0 = h + 1.0, 1.0, top + 3.15
                n, m = (13, 5) if s.detail == 0 else (7, 3) if s.detail == 1 else (3, 2)
                def tile(u, v):
                    x = u * (e + (r0 - e) * v)
                    return rot @ vec(x, -(e + (.35 - e) * v), z0 + 2.0 * v ** 1.25 + .50 * abs(u) ** 3 * (1 - v) ** 2)
                grid = [[tile(-1 + 2 * j / (n - 1), 1 - i / (m - 1)) for j in range(n)] for i in range(m)]
                s.use("fixed", (.40, .42, .44), 0)
                s.sheet(grid, "lamellar", None, thickness=.09)
                if s.detail < 2:
                    s.use("fixed", (.34, .35, .37), 0)
                    s.sweep([tile(-1, v) + vec(0, 0, .08) for v in np.linspace(0, 1, 6)], .11, "skin", 6)
            s.use("fixed", (.34, .35, .37), 0)
            beam(s, vec(-1.2, 0, top + 5.2), vec(1.2, 0, top + 5.2), .30, .34)
        if crown == "battlements":
            pennant(s, vec(h - .3, h - .3, top + .3), 4.6, (2.0, 1.2))
        else:
            for x in (-1, 1):
                pennant(s, vec(x * (h - .1), -h + .1, top + .4), 2.6, (1.3, 1.6), swallow=False)
        # A ladder up the back.
        if s.detail < 2:
            s.use("fixed", PALE, 0)
            for x in (-.45, .45):
                beam(s, vec(x, half(base) + .9, .6), vec(x, half(top) + .2, top + .6), .11)
            count = 44 if s.detail == 0 else 16
            for i in range(count):
                t = (i + .5) / count
                p = vec(0, half(base) + .9 + (half(top) + .2 - half(base) - .9) * t, .6 + (top) * t)
                s.rod(p - vec(.45, 0, 0), p + vec(.45, 0, 0), .035, None, "wood", 4, caps=False)
        return s
    return make


tower("tower.hellenic")
tower("tower.ptolemaic", wood=(.72, .56, .36), front="plates", side="boards", rail_slot="second", plates="bronze")
tower("tower.seleucid", wood=(.60, .42, .27), front="plates", side="hides", cover=(.62, .30, .20))
tower("tower.han", wood=(.50, .33, .22), front="hides", side="hides", cover=(.44, .35, .29), crown="roof", floors=5)


# Stone and bolt throwers ----------------------------------------------------------------------------------------------


class Torsion:
    """A catapult with two arms in bundles of rope. Everything is drawn level and then tilted around `pivot`."""

    def __init__(self, arm, gap, front, back, high, tilt, slack=20.0, drawn=-42.0, low=0.0):
        self.arm, self.gap, self.front, self.back, self.tilt, self.slack, self.drawn, self.low = arm, gap, front, back, tilt, slack, drawn, low
        self.pivot = vec(0, front, high)
        self.m = place(EYE, self.pivot) @ place(turn(x=tilt), vec(0, 0, 0))
        self.half = gap + arm * math.cos(math.radians(slack))

    def tip(self, x, pull):
        a = math.radians(self.slack + (self.drawn - self.slack) * pull)
        return vec(x * (self.gap + self.arm * math.cos(a)), -self.arm * math.sin(a), 0)

    def nock(self, pull):
        t = self.tip(1, pull)
        return vec(0, t[1] + math.sqrt(max((self.half * 1.002) ** 2 - t[0] ** 2, 0)), 0)

    def reach(self):
        return self.nock(1)[1] - self.nock(0)[1]


THROWERS = {
    "stone.hellenic": Torsion(2.0, 1.25, -3.6, 5.6, 3.15, -9), "stone.roman": Torsion(1.9, 1.35, -3.4, 5.2, 3.25, -13), "stone.punic": Torsion(2.0, 1.25, -3.6, 5.6, 3.15, -10), "stone.egyptian": Torsion(2.05, 1.20, -3.6, 5.6, 3.20, -9),
    "bolt.hellenic": Torsion(1.25, .62, -1.5, 3.6, 2.65, -5), "bolt.egyptian": Torsion(1.20, .60, -1.5, 3.6, 2.65, -5), "bolt.punic": Torsion(1.25, .62, -1.5, 3.6, 2.65, -5), "bolt.roman": Torsion(1.05, .66, -1.2, 3.1, 2.60, -4, 14, -48),
}


def torsion_head(s, k, wood, stone, frame_strip="wood", plated=True, bow_shield=False, second=False):
    """Stock, slider, springs, arms and string in the level space of the catapult."""
    tall, box = (1.10, .62) if stone else (.62, .36)
    trough = .30 if stone else .17
    # Stock with side rails.
    s.use("fixed", wood, 0)
    beam(s, vec(0, -.6 * (1 if stone else .6), -.26 * (1 if stone else .6)), vec(0, k.back - k.front, -.26 * (1 if stone else .6)), trough * 1.5, trough * 1.1)
    for x in (-1, 1):
        beam(s, vec(x * trough * .72, -.45, -.10), vec(x * trough * .72, k.back - k.front - .3, -.10), .10 if stone else .06, .20 if stone else .12)
    for t in (.12, .45, .80):
        sleeve(s, vec(0, 0, -.26 * (1 if stone else .6)), vec(0, k.back - k.front, -.26 * (1 if stone else .6)), t, trough * 1.55, trough * 1.15, .12, slot="metal", tint=None, strip="bronze")
    # Frame: upper and lower hole carriers with the springs between.
    for z in (-tall / 2 - .12 * (1.6 if stone else 1), tall / 2 + .12 * (1.6 if stone else 1)):
        s.use("fixed", wood, 0)
        beam(s, vec(-k.gap - box * .9, 0, z), vec(k.gap + box * .9, 0, z), box * 1.15, .24 if stone else .15, up=vec(0, 0, 1))
        if plated and s.detail < 2:
            s.use("metal", None, 0)
            for q in (-1, 1):
                beam(s, vec(-k.gap - box * .92, q * box * .59, z), vec(k.gap + box * .92, q * box * .59, z), .03, .20 if stone else .12, "bronze", 0, up=vec(0, 1, 0))
    for x in (-1, 1):
        s.use("fixed", wood, 0)
        for q in (-1, 1):
            beam(s, vec(x * (k.gap + q * box * .72), 0, -tall / 2 - .1), vec(x * (k.gap + q * box * .72), 0, tall / 2 + .1), .14 if stone else .09, box * .95)
            if s.detail == 0:
                nails(s, [vec(x * (k.gap + q * box * .72), -box * .49, z) for z in (-tall * .38, 0, tall * .38)], vec(0, -1, 0), .04 if stone else .022, "metal", None)
        r = box * .34
        s.use("fixed", (.86, .76, .56), 0)
        n = s.segments(12, 8, 5)
        s.tube(place(EYE, vec(x * k.gap, 0, -tall / 2 - .3)), [(0, r, r), (tall / 2 + .2, r * .86, r * .86), (tall / 2 + .4, r * .86, r * .86), (tall + .6, r, r)], "wicker", n, shape=lambda i, a: 1 + (.07 * math.cos(6 * a) if s.detail == 0 else 0))
        s.use("metal", None, 0)
        for z, q in ((tall / 2 + (.32 if stone else .20), 1), (-tall / 2 - (.32 if stone else .20), -1)):   # bronze washers with their levers
            m = place(EYE if q > 0 else turn(x=180), vec(x * k.gap, 0, z - q * .02))
            s.tube(m, [(0, r * 1.42, r * 1.42), (.07 if stone else .05, r * 1.42, r * 1.42), (.09 if stone else .06, r * 1.15, r * 1.15), (.20 if stone else .13, r * 1.10, r * 1.10)], "bronze", n, cap=(False, True))
            s.use("fixed", IRON, 0)
            s.box(m @ place(turn(z=35), vec(0, 0, .18 if stone else .11)), (r * 2.4, .07, .06), "iron")
            s.use("metal", None, 0)
        # Arm at rest.
        bone = E["arm_l" if x > 0 else "arm_r"]
        tip = k.tip(x, 0)
        root = vec(x * k.gap, 0, 0)
        d = unit(tip - root)
        s.use("fixed", tuple(v * .85 for v in wood), bone)
        s.sweep([root - d * r * 1.1, root + d * k.arm * .35, tip + d * .08], [r * .42, r * .46, r * .26], "wood", s.segments(8, 6, 4), up=vec(0, 0, 1))
        s.use("metal", None, bone)
        s.tube(place(frame(d, vec(0, 0, 1)), tip - d * .10), [(0, r * .33, r * .33), (.16, r * .33, r * .33), (.20, r * .16, r * .16)], "bronze", s.segments(8, 6, 4), cap=(False, True))
        rope(s, tip, k.nock(0), .035 if stone else .020, bone=E["string_l" if x > 0 else "string_r"], tint=(.88, .80, .62))
    # Slider with claw, trigger and what it throws. It is modelled at the front; the bone pulls it back.
    n = k.nock(0)
    s.use("fixed", tuple(min(v * 1.15, 1) for v in wood), E["slider"])
    beam(s, vec(0, n[1] - (1.6 if stone else 1.0), -.06 if stone else -.03), vec(0, n[1] + .5, -.06 if stone else -.03), trough * 1.05, .10 if stone else .07)
    s.use("metal", None, E["slider"])
    s.box(place(EYE, vec(0, n[1] + .24, -.02)), (trough * .9, .42, .17 if stone else .11), "bronze")
    if s.detail < 2:
        s.box(place(turn(x=-35), vec(0, n[1] + .08, .06 if stone else .04)), (trough * .30, .30, .07), "bronze")
        s.rod(vec(-trough * .9, n[1] + .40, .05), vec(trough * .9, n[1] + .40, .05), .022, None, "bronze", 5)
    s.use(bone=E["ammo"])
    if stone:
        ball(s, n + vec(0, -.38, .30), .32, bone=E["ammo"], rough=.02)
    else:
        bolt(s, n + vec(0, -.02, .07), 2.05, E["ammo"])
    windlass(s, vec(0, k.back - k.front - .45, -.16), 1.55 if stone else .85, r=.13 if stone else .07, reach=.62 if stone else .34, tint=wood)
    if s.detail < 2:
        rope(s, vec(0, k.back - k.front - .5, -.02), n + vec(0, .45, .0), .028 if stone else .018, bone=E["rope"])
        s.use("metal", None, 0)
        for x in (-1, 1):               # ratchet beside the drum
            ring(s, vec(x * (.60 if stone else .34), k.back - k.front - .45, -.16), .05, .24 if stone else .14, .05, s.segments(16, 9), "bronze", inner=False)
    if bow_shield:
        n_ = s.segments(9, 5, 3)
        for x in (-1, 1):
            ragged(s, [[vec(x * (trough + .1 + (k.gap + box - trough) * j / (n_ - 1)), -box * .72 - .02 * math.sin(j), tall / 2 + .25 - (tall + .5) * i / 2) for j in range(n_)] for i in range(3)], "leather", "player", None, .03 * x, 3, .02)
    s.use(bone=0)


def bolt(s, tail, length, bone=0, thick=.045):
    """A bolt for catapults that points towards -y, with its tail at `tail`."""
    s.use("fixed", PALE, bone)
    s.rod(tail, tail - vec(0, length * .84, 0), thick, thick * .8, "wood", s.segments(7, 5, 3))
    s.use("fixed", (.66, .68, .70), bone)
    s.tube(place(frame(vec(0, -1, 0), vec(0, 0, 1)), tail - vec(0, length * .80, 0)), [(0, thick * 1.2, thick * 1.2), (length * .06, thick * 1.7, thick * 1.7), (length * .20, .003, .003)], "iron", 4 if s.detail else 6)
    s.use("player", None, bone)
    for a in (0, 120, 240):
        d = vec(math.cos(math.radians(a + 90)), 0, math.sin(math.radians(a + 90)))
        s.sheet([[tail - vec(0, .04, 0) + d * thick, tail - vec(0, length * .24, 0) + d * thick], [tail + vec(0, .02, 0) + d * thick * 3.6, tail - vec(0, length * .19, 0) + d * thick * 3.4]], "feather", None, thickness=.008)


def stand_of(s, k, kind, wood):
    """What the catapult rests on."""
    back = k.back
    if kind == "trestle":               # heavy frame with four legs for stone throwers
        for x in (-1, 1):
            s.use("fixed", wood, 0)
            beam(s, vec(x * 1.35, k.front - .9, .22), vec(x * 1.35, back - .8, .22), .36, .34)
            for y, z in ((k.front - .35, 2.55), (k.front + .45, 2.55), (back * .45, 2.75)):
                beam(s, vec(x * 1.35, y, .35), vec(x * .62, y * .97, z - (.45 if y < 0 else .35)), .26)
                sleeve(s, vec(x * 1.35, y, .35), vec(x * .62, y * .97, z - .40), .12, .26)
            beam(s, vec(x * 1.32, k.front + .9, .4), vec(x * .70, back * .40, 2.05), .18)
            beam(s, vec(x * 1.32, back - 1.3, .4), vec(x * .45, back - .9, 2.9 + (back - k.front) * math.sin(math.radians(k.tilt)) * -.0 - .2), .20)
        for y in (k.front - .6, k.front + .6, back * .45, back - 1.1):
            s.use("fixed", tuple(v * .88 for v in wood), 0)
            beam(s, vec(-1.65, y, .28), vec(1.65, y, .28), .28)
        s.use("fixed", wood, 0)
        beam(s, vec(-.95, k.front, 2.35), vec(.95, k.front, 2.35), .30)
    elif kind == "column":              # a post on three or four feet for bolt throwers
        s.use("fixed", wood, 0)
        foot = vec(0, k.front + .55, 0)
        head = k.pivot + vec(0, .55, -.30)
        beam(s, foot + vec(0, 0, .25), head, .26)
        for a in ((-150, -30, 90) if back > 3.3 else (-135, -45, 45, 135)):
            d = vec(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
            beam(s, foot + vec(0, 0, .16), foot + d * 1.55 + vec(0, 0, .12), .20)
            beam(s, foot + d * 1.25 + vec(0, 0, .22), foot + vec(0, 0, 1.45), .14)
        sleeve(s, foot, head, .5, .26, long=.18, slot="metal", tint=None, strip="bronze")
        sleeve(s, foot, head, .93, .30, long=.22, slot="metal", tint=None, strip="bronze")
        s.use("fixed", tuple(v * .9 for v in wood), 0)       # the prop at the back
        end = (k.m @ vec(0, (back - k.front) * .62, -.18, 1))[:3]
        beam(s, end, vec(0, end[1] + .55, .08), .14)


def bolt_box(s, at, spin=0.0, count=7, length=2.0):
    """An open chest with spare bolts."""
    first = len(s.points)
    s.use("fixed", PALE, 0)
    s.box(place(EYE, vec(0, 0, 0)), (.62, length + .15, .06), "wood")
    for x in (-1, 1):
        s.box(place(EYE, vec(x * .31, 0, 0)), (.05, length + .15, .40), "wood")
        s.box(place(EYE, vec(0, x * (length / 2 + .06), 0)), (.62, .05, .40), "wood")
    for i in range(count if s.detail < 2 else 3):
        bolt(s, vec(-.22 + .11 * (i % 5), length * .48 - .05 * (i % 3), .12 + .10 * (i // 5) + .03 * (i % 2)), length * .96)
    moved(s, first, place(turn(z=spin), at))


def thrower(name, wood, kind, stone, **more):
    k = THROWERS[name]
    @machine(name)
    def make(detail):
        s = Part(detail)
        torsion_head(s, k, wood, stone, **more)
        moved(s, 0, k.m)
        s.use(bone=0)
        stand_of(s, k, kind, wood)
        if stone:
            pile(s, vec(2.55, 2.2, 0), .32, 3)
        else:
            bolt_box(s, vec(1.75, 2.1, 0), 12)
        return s
    return make


thrower("stone.hellenic", (.64, .46, .30), "trestle", True)
thrower("stone.roman", (.55, .38, .25), "trestle", True, bow_shield=True)
thrower("stone.punic", (.68, .47, .28), "trestle", True)
thrower("stone.egyptian", (.76, .58, .36), "trestle", True)
thrower("bolt.hellenic", (.64, .46, .30), "column", False)
thrower("bolt.punic", (.68, .47, .28), "column", False)
thrower("bolt.roman", (.55, .38, .25), "column", False, bow_shield=True)


@machine("bolt.egyptian")
def polybolos(detail):
    """The repeating catapult of Dionysios of Alexandria: a magazine above the stock and a chain along its sides."""
    k = THROWERS["bolt.egyptian"]
    s = Part(detail)
    wood = (.74, .56, .35)
    torsion_head(s, k, wood, False)
    s.use("fixed", PALE, 0)
    y = k.nock(.55)[1]
    for x in (-1, 1):
        s.box(place(turn(y=x * 14), vec(x * .14, y - .15, .10)), (.05, 1.5, .85), "wood")
    for q in (-1, 1):
        s.box(place(EYE, vec(0, y - .15 + q * .74, .16)), (.40, .05, .70), "wood", taper=1.0)
    for i in range(5 if s.detail < 2 else 1):
        s.use("fixed", PALE, 0)
        a = vec(-.10 + .10 * (i % 3), y + .52, .55 + .14 * (i // 2))
        s.rod(a, a - vec(0, 1.3, 0), .04, None, "wood", 5)
    s.use("metal", None, 0)
    if s.detail < 2:                    # flat links of the chain
        n = 26 if s.detail == 0 else 10
        for x in (-1, 1):
            for i in range(n):
                s.box(place(EYE, vec(x * .20, .5 + (k.back - k.front - 1.0) * i / n, -.10)), (.03, .09, .08), "bronze")
            for q in (.45, k.back - k.front - .45):
                ring(s, vec(x * .22, q, -.08), .03, .17, .05, 10, "bronze", inner=False)
    moved(s, 0, k.m)
    s.use(bone=0)
    stand_of(s, k, "column", wood)
    bolt_box(s, vec(1.75, 2.1, 0), 12)
    return s


ONAGER = dict(pivot=vec(0, -.9, 1.05), arm=3.7, rest=8.0, drawn=78.0)      # degrees from upright, backwards


@machine("onager")
def onager(detail):
    s = Part(detail)
    wood = (.55, .38, .25)
    p = ONAGER["pivot"]
    for x in (-1, 1):
        s.use("fixed", wood, 0)
        beam(s, vec(x * 1.25, -3.4, .55), vec(x * 1.25, 4.2, .55), .46, .62)
        for t in (.06, .33, .60, .94):
            sleeve(s, vec(x * 1.25, -3.4, .55), vec(x * 1.25, 4.2, .55), t, .46, .62, .16)
        s.use("fixed", tuple(v * .9 for v in wood), 0)
        beam(s, vec(x * 1.25, -1.9, .8), vec(x * 1.05, -1.55, 4.0), .34)          # uprights that stop the arm
        beam(s, vec(x * 1.25, -3.2, .8), vec(x * 1.08, -1.75, 3.5), .24)
        beam(s, vec(x * 1.25, 1.0, .8), vec(x * 1.10, -1.35, 3.1), .22)
        sleeve(s, vec(x * 1.25, -1.9, .8), vec(x * 1.05, -1.55, 4.0), .85, .34)
        # Bronze washers of the rope bundle on the outside.
        out = vec(x, 0, 0)
        m = place(frame(out, vec(0, 0, 1)), vec(x * 1.48, p[1], p[2]))
        s.use("metal", None, 0)
        s.tube(m, [(0, .52, .52), (.10, .52, .52), (.13, .40, .40), (.30, .38, .38)], "bronze", s.segments(18, 10, 6), cap=(False, True), shape=lambda k, a: 1 + (.05 * math.cos(12 * a) if k < 2 and s.detail == 0 else 0))
        s.use("fixed", IRON, 0)
        s.box(m @ place(turn(z=30), vec(0, 0, .28)), (.95, .12, .10), "iron")
    s.use("fixed", tuple(v * .85 for v in wood), 0)
    for y in (-3.1, .6, 2.4, 3.9):
        beam(s, vec(-1.75, y, .42), vec(1.75, y, .42), .34, .40)
    beam(s, vec(-1.4, -1.5, 3.85), vec(1.4, -1.5, 3.85), .36)
    s.use("third", None, 0)             # sack of chaff that softens the blow
    s.tube(place(frame(vec(1, 0, 0), vec(0, 0, 1)), vec(-.85, -1.18, 3.85)), [(0, .10, .10), (.08, .26, .30), (.85, .30, .36), (1.62, .26, .30), (1.70, .10, .10)], "leather", s.segments(12, 8, 5), cap=(True, True))
    rope_tint = (.84, .74, .54)
    s.use("fixed", rope_tint, 0)
    s.tube(place(frame(vec(1, 0, 0), vec(0, 0, 1)), vec(-1.3, p[1], p[2])), [(0, .30, .30), (1.0, .26, .26), (1.6, .26, .26), (2.6, .30, .30)], "wicker", s.segments(14, 9, 6), shape=lambda k, a: 1 + (.07 * math.cos(7 * a) if s.detail == 0 else 0))
    # The arm stands upright in the model; the bone "log" turns it.
    b = E["log"]
    s.use("fixed", (.62, .43, .27), b)
    top = p + vec(0, 0, ONAGER["arm"])
    beam(s, p - vec(0, 0, .15), top, .30, .34)
    for t in (.30, .55, .80):
        s.use(bone=b)
        coil(s, p + (top - p) * t, vec(0, 0, 1), .19, .22, 3)
    s.use("fixed", IRON, b)
    n = s.segments(12, 8, 5)
    cup = place(turn(x=-90), top + vec(0, .10, .22))
    s.tube(cup, [(-.02, .10, .10), (.0, .30, .30), (.18, .44, .44), (.34, .48, .48)], "iron", n, inside=False)
    s.tube(cup, [(.03, .02, .02), (.05, .28, .28), (.20, .41, .41), (.34, .47, .47)], "iron", n, inside=True)
    ball(s, top + vec(0, .10, .22) + cup[:3, 2] * .32, .36, bone=E["ammo"], rough=.03)
    s.use(bone=0)
    windlass(s, vec(0, 3.35, 1.05), 2.9, r=.15, reach=.75, tint=wood)
    for x in (-1, 1):
        s.use("fixed", wood, 0)
        beam(s, vec(x * 1.25, 3.35, .8), vec(x * 1.25, 3.35, 1.32), .30, .34)
    rope(s, vec(0, 3.2, 1.1), p + vec(0, 0, ONAGER["arm"] * .72), .045, bone=E["rope"])
    pile(s, vec(2.7, 1.6, 0), .36, 3)
    return s


MANGONEL = dict(pivot=vec(0, 0, 6.2), short=2.9, long=6.6, rest=-62.0, thrown=48.0)       # degrees of the long end above level


@machine("mangonel")
def mangonel(detail):
    """A traction trebuchet: a long pole on a frame that men pull down with ropes."""
    s = Part(detail)
    red, wood = (.52, .17, .11), (.60, .43, .28)
    p = MANGONEL["pivot"]
    for x in (-1, 1):
        s.use("fixed", wood, 0)
        beam(s, vec(x * 2.0, -3.0, .22), vec(x * 2.0, 3.0, .22), .34)
        for y in (-1, 1):
            beam(s, vec(x * 2.0, y * 2.6, .3), vec(x * .95, y * .20, p[2] - .12), .30)
            sleeve(s, vec(x * 2.0, y * 2.6, .3), vec(x * .95, y * .20, p[2] - .12), .08, .30)
            sleeve(s, vec(x * 2.0, y * 2.6, .3), vec(x * .95, y * .20, p[2] - .12), .93, .30)
        beam(s, vec(x * 1.62, -1.75, 2.2), vec(x * 1.62, 1.75, 2.2), .20)
        beam(s, vec(x * 1.28, -.95, 4.2), vec(x * 1.28, .95, 4.2), .18)
        s.use("metal", None, 0)
        s.tube(place(frame(vec(x, 0, 0), vec(0, 0, 1)), vec(x * .80, 0, p[2])), [(0, .30, .30), (.34, .30, .30), (.40, .18, .18)], "bronze", s.segments(12, 8, 5), cap=(False, True))
    s.use("fixed", tuple(v * .88 for v in wood), 0)
    for y in (-2.6, 2.6):
        beam(s, vec(-2.4, y, .30), vec(2.4, y, .30), .30)
    for y in (-1.55, 1.55):
        beam(s, vec(-1.62, y, 2.2), vec(1.62, y, 2.2), .18)
    # Level pole in the model, the long end at +y; the bone "log" turns it around the x axis.
    b = E["log"]
    s.use("fixed", red, b)
    s.rod(p - vec(.95, 0, 0), p + vec(.95, 0, 0), .15, None, "wood", s.segments(10, 7, 5))
    for x, r in ((-.09, .10), (.09, .10), (0, .11)):    # several poles bound together
        s.sweep([p + vec(x * 1.6, -MANGONEL["short"], .04 * abs(x) * 10), p + vec(x * 1.4, 0, 0), p + vec(x * .5, MANGONEL["long"], 0)], [r * 1.15, r * 1.1, r * .55], "wood", s.segments(8, 5, 4), up=vec(0, 0, 1))
    for y in (-2.4, -1.2, .8, 2.0, 3.4, 4.8, 6.0):
        s.use(bone=b)
        coil(s, p + vec(0, y, 0), vec(0, 1, 0), .24 - .02 * max(y, 0), .22, 3)
    s.use("fixed", red, b)
    s.rod(p + vec(-1.5, -MANGONEL["short"], 0), p + vec(1.5, -MANGONEL["short"], 0), .09, None, "wood", 7)
    # Pulling ropes hang from the short end (bone "rope"), the sling from the long one (bone "slider").
    e = p + vec(0, -MANGONEL["short"], 0)
    for x in (-1.35, -.45, .45, 1.35):
        rope(s, e + vec(x, 0, 0), e + vec(x, 0, -4.2), .040, bone=E["rope"])
        s.use("fixed", ROPE, E["rope"])
        s.tube(place(EYE, e + vec(x, 0, -4.3)), [(0, .03, .03), (.05, .08, .08), (.12, .08, .08), (.17, .03, .03)], "wicker", s.segments(7, 5, 3))
    t = p + vec(0, MANGONEL["long"], 0)
    for x in (-1, 1):
        rope(s, t, t + vec(x * .22, 0, -1.7), .030, bone=E["slider"])
    s.use("third", None, E["slider"])
    n = s.segments(7, 5, 3)
    s.sheet([[t + vec((j / (n - 1) - .5) * .7, (i / 2 - .5) * .7, -1.72 - .22 * (1 - (2 * j / (n - 1) - 1) ** 2)) for j in range(n)] for i in range(3)], "leather", None, thickness=.03)
    ball(s, t + vec(0, 0, -1.62), .36, bone=E["ammo"], rough=.04)
    s.use(bone=0)
    pile(s, vec(3.3, 2.4, 0), .36, 3)
    pile(s, vec(3.2, .2, 0), .36, 2)
    pennant(s, vec(-2.0, 2.6, .3), 5.2, (1.2, 1.5), swallow=False)
    return s


@machine("shoushe")
def shoushe(detail):
    """A crossbow for several bolts on a cart with two wheels."""
    s = Part(detail)
    black, red = (.20, .14, .12), (.55, .15, .10)
    for x in (-1, 1):
        wheel(s, x * 1.45, .9, 1.1, 1.1, 16, .17, 1, red, hub=.20)
        s.use("fixed", black, 0)
        beam(s, vec(x * .85, -1.9, 1.25), vec(x * .80, 4.6, 1.55), .17)
        s.use("fixed", red, 0)
        beam(s, vec(x * .80, -1.0, 1.35), vec(x * .45, -1.3, 2.4), .15)
        beam(s, vec(x * .80, 1.6, 1.4), vec(x * .45, 1.2, 2.45), .15)
    s.use("fixed", DARK, 0)
    beam(s, vec(-1.5, .9, 1.1), vec(1.5, .9, 1.1), .17)
    s.use("fixed", black, 0)
    beam(s, vec(-.9, 4.45, 1.55), vec(.9, 4.45, 1.55), .12)
    boards(s, vec(-.8, -1.7, 1.38), vec(0, 4.2, 0), vec(1.6, 0, 0), 5, .06, red)
    for i in range(2):                  # props for standing still
        x = -1 if i else 1
        beam(s, vec(x * .75, -1.8, 1.25), vec(x * .95, -2.1, .06), .12)
    # The bow: stock, thick limbs, a box of bolts.
    s.use("fixed", black, 0)
    beam(s, vec(0, -2.4, 2.70), vec(0, 2.9, 2.55), .46, .34)
    s.use("fixed", red, 0)
    for x in (-.17, .17):
        beam(s, vec(x, -2.4, 2.90), vec(x, 2.2, 2.77), .06, .10)
    k = SHOUSHE
    for x in (-1, 1):
        bone = E["arm_l" if x > 0 else "arm_r"]
        root, tip = vec(x * .22, k["y"], k["z"]), k["tip"](x, 0)
        mid = (root + tip) / 2 + vec(0, -.24, 0)
        s.use("fixed", (.50, .30, .18), bone)
        s.sweep([root, root + (mid - root) * .6 + vec(0, -.08, 0), mid, tip + (mid - tip) * .3 + vec(0, -.04, 0), tip], [.16, .15, .13, .09, .06], "hide", s.segments(8, 6, 4), up=vec(0, 0, 1), flat=.6)
        for t in (.25, .5, .75):
            s.use(bone=bone)
            if s.detail < 2:
                coil(s, root + (tip - root) * t + vec(0, -.20 * math.sin(math.pi * t), 0), tip - root, .13 - .05 * t, .12, 3, .02, (.60, .12, .08))
        rope(s, tip, k["nock"](0), .024, bone=E["string_l" if x > 0 else "string_r"], tint=(.88, .80, .62))
    s.use("metal", None, 0)
    s.box(place(EYE, vec(0, 1.75, 2.72)), (.34, .50, .24), "bronze", bevel=.03)
    s.box(place(turn(x=-20), vec(0, 1.95, 2.38)), (.10, .10, .34), "bronze")
    for x in (-.13, 0, .13):
        bolt(s, k["nock"](0) + vec(x, -.05, .16), 2.6, E["ammo"], .034)
    windlass(s, vec(0, 2.65, 2.62), 1.2, r=.08, reach=.42, tint=black)
    if s.detail < 2:
        s.use("player", None, 0)
        n = s.segments(8, 5)
        for x in (-1, 1):
            s.sheet([[vec(x * .88, -1.7 + 4.0 * j / (n - 1), 1.30 - .62 * i / 2 - .05 * math.sin(j * 2)) for j in range(n)] for i in range(3)], "linen", None, thickness=-.012 * x)
    s.use("fixed", PALE, 0)
    bolt_box(s, vec(0, 3.3, 1.42), 0, 8, 1.6)
    pennant(s, vec(-.8, 2.3, 1.4), 3.6, (.9, 1.1), swallow=False)
    return s


def _tip(x, pull):
    a = math.radians(6 - 32 * pull)
    return vec(x * (.22 + 2.15 * math.cos(a)), -1.75 - 2.15 * math.sin(a), 2.92)


def _nock(pull):
    t = _tip(1, pull)
    return vec(0, t[1] + math.sqrt(max(2.365 ** 2 - t[0] ** 2, 0)), 2.92)


SHOUSHE = dict(y=-1.75, z=2.92, tip=_tip, nock=_nock)


@machine("fireraiser")
def fireraiser(detail):
    """The flame thrower of Delion: a hollow trunk with an iron pipe, a cauldron at the front, bellows at the back."""
    s = Part(detail)
    wood = (.58, .42, .28)
    for y, b in ((-3.6, 1), (3.4, 2)):
        for x in (-1, 1):
            wheel(s, x * 1.6, y, .95, .95, 6, .22, b, wood, hub=.22, solid=True)
        s.use("fixed", DARK, 0)
        beam(s, vec(-1.7, y, .95), vec(1.7, y, .95), .20)
        for x in (-1, 1):
            s.use("fixed", wood, 0)
            beam(s, vec(x * .95, y - .5, 1.1), vec(x * .40, y, 2.35), .20)
            beam(s, vec(x * .95, y + .5, 1.1), vec(x * .40, y, 2.35), .20)
    for x in (-1, 1):
        s.use("fixed", wood, 0)
        beam(s, vec(x * .98, -5.0, 1.12), vec(x * .98, 5.4, 1.12), .26)
    n = s.segments(16, 10, 6)
    m = place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, 5.2, 2.62))
    s.use("fixed", (.52, .37, .25), 0)
    s.tube(m, [(0, .42, .42), (6.0, .40, .40), (11.6, .36, .36)], "wood", n, cap=(True, True))
    s.use("fixed", IRON, 0)
    for z in (.3, 1.9, 3.5, 5.1, 6.7, 8.3, 9.9):
        s.tube(m, [(z, .45, .45), (z + .20, .45, .45)], "iron", n)
    s.tube(m, [(10.4, .40, .40), (11.8, .38, .38)], "iron", n)
    s.sweep([vec(0, -6.5, 2.62), vec(0, -7.2, 2.60), vec(0, -7.65, 2.30), vec(0, -7.80, 1.95)], [.22, .20, .17, .15], "iron", s.segments(10, 7, 5), up=vec(1, 0, 0))
    # Cauldron on chains with glowing coal, sulphur and pitch.
    c = vec(0, -7.8, .95)
    s.tube(place(EYE, c), [(0, .20, .20), (.12, .52, .52), (.45, .74, .74), (.78, .70, .70), (.84, .78, .78)], "iron", n)
    s.tube(place(EYE, c), [(.10, .10, .10), (.45, .68, .68), (.84, .74, .74)], "iron", n, inside=True)
    s.use("fixed", (1.0, .42, .10), 0)
    s.tube(place(EYE, c + vec(0, 0, .62)), [(0, .70, .70), (.06, .45, .45), (.10, .01, .01)], "skin", n)
    for a in (40, 140, 270):
        d = vec(math.cos(math.radians(a)), math.sin(math.radians(a)), 0) * .72
        rope(s, c + d + vec(0, 0, .8), vec(d[0] * .3, -6.9 + d[1] * .2, 2.75), .035, tint=IRON)
    # Bellows of leather between boards; the upper board moves with the bone "log".
    for x in (-1, 1):
        s.use("fixed", PALE, 0)
        s.box(place(EYE, vec(x * .62, 6.0, 2.05)), (.95, 1.9, .10), "wood", bevel=.02)
        s.use("third", None, [(0, .5), (E["log"], .5)])
        s.tube(place(EYE, vec(x * .62, 6.0, 2.12)), [(0, .44, .90), (.25, .52, 1.0), (.5, .44, .90)], "leather", s.segments(16, 10, 6), power=5.0)
        s.use("fixed", PALE, E["log"])
        s.box(place(EYE, vec(x * .62, 6.0, 2.62)), (.95, 1.9, .10), "wood", bevel=.02)
        grip(s, vec(x * .62, 6.8, 2.74), vec(x * .62, 7.5, 2.80), .055, E["log"])
    s.use("player", None, 0)
    for x in (-1, 1):
        k = s.segments(10, 6, 3)
        s.sheet([[vec(x * 1.14, -4.6 + 9.6 * j / (k - 1), 1.22 - .55 * i / 2 - (.08 * math.sin(j * 2.2) if i == 2 else 0)) for j in range(k)] for i in range(3)], "wool", None, thickness=-.015 * x)
    return s


# Carts and wagons -----------------------------------------------------------------------------------------------------

CART = dict(axle=2.6, radius=1.02)           # one axle, shafts towards the horse
WAGON = dict(axles=(1.4, 5.3), radius=.92)


def shafts(s, front=-3.9, wide=.62, z=1.5, start=1.3, tint=WOOD):
    s.use("fixed", tint, 0)
    for x in (-1, 1):
        s.sweep([vec(x * .95, start + 2.4, z - .10), vec(x * .92, start, z), vec(x * wide * 1.1, start - 1.4, z + .30), vec(x * wide, front + 1.2, z + .75), vec(x * wide * .95, front, z + .82)], [.085, .085, .078, .070, .050], "wood", s.segments(8, 6, 4))
    if s.detail < 2:
        s.use("third", None, 0)
        for y in (-3.05, -.55):
            s.sweep([vec(x, y, z + .72 + .95 * math.cos(x * 1.55 / wide * .95)) for x in np.linspace(-wide, wide, 7)], .035, "leather", 4)
        for x in (-1, 1):               # traces
            rope(s, vec(x * wide, -2.9, z + .9), vec(x * .9, start, z + .05), .02, tint=(.42, .30, .20))


def pole(s, front, wide, z=1.35, start=.6, tint=WOOD, yoke=True, high=2.6):
    """Pole and yoke for two animals."""
    s.use("fixed", tint, 0)
    s.sweep([vec(0, start + 1.4, z - .10), vec(0, start, z), vec(0, front + 2.0, z + (high - z) * .55), vec(0, front, high)], [.10, .10, .085, .06], "wood", s.segments(8, 6, 4))
    if yoke:
        s.sweep([vec(x * wide * 1.45, front + .25, high + .12 + .10 * math.cos(x * 2 * math.pi)) for x in np.linspace(-1, 1, s.segments(15, 9, 5))], .065, "wood", s.segments(8, 5, 4))
        s.use("third", None, 0)
        for x in (-1, 1):
            if s.detail < 2:
                rope(s, vec(x * (wide + .55), front + .4, high - .3), vec(x * .75, start, z), .025, tint=(.42, .30, .20))
                rope(s, vec(x * (wide - .55), front + .4, high - .3), vec(x * .35, start, z), .025, tint=(.42, .30, .20))


def tray(s, wide, y0, y1, z, side=.55, wood=WOOD, rails="boards", open_back=False):
    """The bed of a cart with its sides."""
    boards(s, vec(-wide, y0, z), vec(0, y1 - y0, 0), vec(2 * wide, 0, 0), max(4, round(wide * 2 / .38)), .08, wood)
    s.use("fixed", tuple(v * .82 for v in wood), 0)
    for x in (-1, 1):
        beam(s, vec(x * wide * .8, y0 - .05, z - .14), vec(x * wide * .8, y1 + .05, z - .14), .16, .18)
        for y in np.linspace(y0 + .1, y1 - .1, 4):
            s.use("fixed", tuple(v * .82 for v in wood), 0)
            beam(s, vec(x * (wide + .04), y, z - .10), vec(x * (wide + .04 + .10 * (rails != "boards")), y, z + side + .12), .10)
        if rails == "boards":
            boards(s, vec(x * wide, y0 if x < 0 else y1, z + .10), vec(0, (y1 - y0) * (1 if x < 0 else -1), 0), vec(0, 0, side), 2, .05, wood, seed=8 + x)
        elif rails == "lattice":
            s.use("fixed", wood, 0)
            for h in (.35, .68, 1.0):
                s.rod(vec(x * (wide + .10), y0, z + side * h), vec(x * (wide + .10), y1, z + side * h), .035, None, "wood", 5)
        else:
            n = s.segments(9, 5, 2)
            s.use("fixed", ROPE, 0)
            s.sheet([[vec(x * (wide + .02 + .10 * (1 - i)), y0 + (y1 - y0) * j / (n - 1), z + side * (1 - i)) for j in range(n)] for i in range(2)], "wicker", None, thickness=-.04 * x)
    for y, on in ((y0, True), (y1, not open_back)):
        if on:
            boards(s, vec(-wide if y == y1 else wide, y, z + .10), vec((2 if y == y1 else -2) * wide, 0, 0), vec(0, 0, side * .9), 2, .05, wood, seed=11)


def two_wheels(s, spokes=10, wood=WOOD, solid=False, x=1.42, second=None):
    y, r = CART["axle"], CART["radius"]
    s.use("fixed", DARK, 0)
    beam(s, vec(-x, y, r), vec(x, y, r), .17)
    for q in (-1, 1):
        beam(s, vec(q * .7, y, r), vec(q * .7, y, 1.4), .18, .24)
        wheel(s, q * x, y, r, r, spokes, .17, 1, wood, hub=.19, solid=solid, second=second)


@machine("cart.trader")
def trader_cart(detail):
    s = Part(detail)
    two_wheels(s)
    tray(s, 1.08, .75, 4.5, 1.45, .62)
    shafts(s)
    z = 1.53
    barrel(s, vec(-.55, 1.35, z))
    barrel(s, vec(.45, 1.30, z), .38, .95)
    crate(s, vec(.45, 2.45, z), (.95, .95, .80), 6)
    crate(s, vec(.40, 2.42, z + .80), (.70, .70, .52), -14, WOOD)
    amphora(s, vec(-.70, 2.25, z), 1.15, (6, 6))
    amphora(s, vec(-.30, 2.45, z), 1.10, (-5, 4))
    amphora(s, vec(-.68, 2.85, z), 1.18, (4, -4))
    sack(s, vec(-.55, 3.65, z), .42, .80)
    sack(s, vec(.30, 3.75, z), .40, .72, (.72, .60, .42), 8)
    bale(s, vec(-.05, 3.70, z + .55), (1.35, .70, .42), "player", spin=8)
    return s


@machine("cart.maurya")
def ox_cart(detail):
    s = Part(detail)
    wood = (.62, .40, .25)
    two_wheels(s, 14, (.68, .40, .22), x=1.50, second=(.82, .60, .30))
    tray(s, 1.15, .2, 4.7, 1.45, .70, wood, "wicker")
    pole(s, -3.6, 1.05, 1.45, .6, wood, high=2.75)
    # An arched cover of woven mats with a cloth in the colour of the player.
    n = s.segments(14, 8, 5)
    for q, (y0, y1) in enumerate(((1.7, 4.9),)):
        arch = lambda r, a: vec(1.18 * r * math.cos(a), 0, 2.05 + 1.75 * r * math.sin(a) ** .85)
        rows = [[arch(1, math.pi * j / n) + vec(0, y, 0) for j in range(n + 1)] for y in np.linspace(y0, y1, 4)]
        s.use("fixed", (.80, .66, .42), 0)
        s.sheet(rows, "wicker", None, thickness=.05)
        s.use("player", None, 0)
        s.sheet([[arch(1.04, math.pi * j / n) + vec(0, y, 0) for j in range(n + 1)] for y in (y0 + .9, y0 + 2.2)], "wave_cloth", None, thickness=.02)
        s.use("fixed", wood, 0)
        for y in (y0, y1):
            s.sweep([arch(1.02, math.pi * j / n) + vec(0, y, 0) for j in range(n + 1)], .055, "wood", s.segments(7, 5, 4), up=vec(0, 1, 0))
    z = 1.53
    barrel(s, vec(-.5, 4.0, z))
    sack(s, vec(.45, 4.1, z), .42, .85)
    crate(s, vec(.1, 2.9, z), (1.2, .9, .8), 4)
    s.use("fixed", wood, 0)
    s.box(place(EYE, vec(0, .85, 1.5)), (1.9, .55, .42), "wood", bevel=.02)
    return s


def four_wheels(s, wood=WOOD, spokes=8, solid=False, wide=1.12, x=1.5):
    r = WAGON["radius"]
    for i, y in enumerate(WAGON["axles"]):
        s.use("fixed", DARK, 0)
        beam(s, vec(-x, y, r), vec(x, y, r), .19)
        beam(s, vec(-.9, y, 1.12), vec(.9, y, 1.12), .22, .26)
        for q in (-1, 1):
            wheel(s, q * x, y, r, r, spokes, .19, 1 + i, wood, hub=.21, solid=solid)
    s.use("fixed", wood, 0)
    beam(s, vec(0, WAGON["axles"][0], 1.02), vec(0, WAGON["axles"][1], 1.02), .20)


def lashed(s, y0, y1, wide, z, high, count=2):
    """Ropes over a load."""
    for i in range(count):
        y = y0 + (y1 - y0) * (i + 1) / (count + 1)
        s.use("fixed", ROPE, 0)
        s.sweep([vec(-wide, y, z), vec(-wide * .8, y + .02, z + high * .8), vec(0, y, z + high), vec(wide * .8, y - .02, z + high * .8), vec(wide, y, z)], .035, "wicker", 4)


def cargo_stone(s, z, y0=1.0, wood=(.64, .46, .30)):
    """The parts of a stone thrower: frame, arms, beams, stones."""
    s.use("fixed", wood, 0)
    for i, x in enumerate((-.75, -.38, 0, .38, .75)):
        beam(s, vec(x, y0 + .1 * (i % 2), z + .16), vec(x * .9, y0 + 5.0 - .2 * (i % 3), z + .16), .28)
    for i, x in enumerate((-.55, .05, .55)):
        beam(s, vec(x, y0 + 1.9, z + .46), vec(x, y0 + 5.0 - .3 * i, z + .46), .26)
    c = vec(0, y0 + .95, z + .34)
    s.box(place(EYE, c), (2.0, .62, .22), "wood", bevel=.02)
    s.box(place(EYE, c + vec(0, 0, 1.15)), (2.0, .62, .22), "wood", bevel=.02)
    for x in (-1, 1):
        s.use("fixed", (.86, .76, .56), 0)
        s.tube(place(EYE, c + vec(x * .62, 0, .1)), [(0, .22, .22), (.6, .19, .19), (1.2, .22, .22)], "wicker", s.segments(10, 7, 5))
        s.use("metal", None, 0)
        s.tube(place(EYE, c + vec(x * .62, 0, 1.36)), [(0, .30, .30), (.08, .30, .30), (.10, .22, .22), (.20, .21, .21)], "bronze", s.segments(12, 8, 5), cap=(False, True))
        s.use("fixed", wood, 0)
        for q in (-.38, .38):
            beam(s, c + vec(x * .62 + q, 0, .1), c + vec(x * .62 + q, 0, 1.2), .12, .5)
    for i in range(6 if s.detail < 2 else 3):
        ball(s, vec(-.60 + .60 * (i % 3), y0 + 2.4 + .64 * (i // 3), z + .90), .30, rough=.02)
    lashed(s, y0 + 1.8, y0 + 5.0, 1.12, z, 1.05, 3)


def cargo_bolts(s, z, y0=.7, wood=(.64, .46, .30), roman=False):
    s.use("fixed", wood, 0)
    for i, x in enumerate((-.62, -.25, .15, .58)):
        beam(s, vec(x, y0, z + .13), vec(x * .9, y0 + 3.9 - .3 * (i % 2), z + .13), .20)
    c = vec(-.05, y0 + .8, z + .24)
    s.box(place(EYE, c), (1.55, .38, .16), "wood", bevel=.02)
    s.box(place(EYE, c + vec(0, 0, .74)), (1.55, .38, .16), "wood", bevel=.02)
    for x in (-1, 1):
        s.use("fixed", (.86, .76, .56), 0)
        s.tube(place(EYE, c + vec(x * .48, 0, .1)), [(0, .14, .14), (.35, .12, .12), (.75, .14, .14)], "wicker", s.segments(9, 6, 4))
        s.use("metal", None, 0)
        s.tube(place(EYE, c + vec(x * .48, 0, .90)), [(0, .19, .19), (.05, .19, .19), (.13, .13, .13)], "bronze", s.segments(10, 7, 5), cap=(False, True))
    bolt_box(s, vec(.32, y0 + 2.7, z + .24), 5, 8, 1.9)
    sack(s, vec(-.62, y0 + 2.6, z + .24), .34, .62)
    lashed(s, y0 + 1.2, y0 + 3.9, 1.1, z, .85, 2)
    if roman:
        shield_at(s, "scutum", vec(-1.32, y0 + 2.0, z + .30), vec(-1, 0, 0), size=.8)


def wagon(name, cargo, wood=WOOD, four=True, cover=None):
    @machine(name)
    def make(detail):
        s = Part(detail)
        if four:
            four_wheels(s, wood)
            tray(s, 1.15, .3, 6.5, 1.32, .55, wood)
            pole(s, -4.0, 1.02, 1.25, .3, wood)
            cargo(s, 1.40)
        else:
            two_wheels(s, 10, wood)
            tray(s, 1.08, .6, 4.7, 1.45, .50, wood)
            shafts(s, tint=wood)
            cargo(s, 1.53)
        s.use("player", None, 0)
        n = s.segments(10, 6, 3)
        y0, y1, z = (.5, 6.3, 1.45) if four else (.8, 4.5, 1.6)
        for x in (-1, 1):               # cloth along the sides in the colour of the player
            s.sheet([[vec(x * 1.30, y0 + (y1 - y0) * j / (n - 1), z + .42 - .52 * i / 2 - (.07 * math.sin(j * 2.1) if i == 2 else 0)) for j in range(n)] for i in range(3)], "wool", None, thickness=-.015 * x)
        return s
    return make


wagon("wagon.stone", cargo_stone)
wagon("wagon.stone.roman", lambda s, z: (cargo_stone(s, z, wood=(.55, .38, .25)), shield_at(s, "scutum", vec(-1.42, 3.4, z + .35), vec(-1, 0, 0), size=.85)), (.55, .38, .25))
wagon("wagon.bolt", cargo_bolts, four=False)
wagon("wagon.bolt.roman", lambda s, z: cargo_bolts(s, z, wood=(.55, .38, .25), roman=True), (.55, .38, .25), four=False)


def cargo_onager(s, z):
    wood = (.55, .38, .25)
    for x in (-.8, .8):
        s.use("fixed", wood, 0)
        beam(s, vec(x, .6, z + .28), vec(x, 6.2, z + .28), .36, .48)
        for t in (.1, .5, .9):
            sleeve(s, vec(x, .6, z + .28), vec(x, 6.2, z + .28), t, .36, .48)
    s.use("fixed", (.84, .74, .54), 0)
    s.tube(place(frame(vec(1, 0, 0), vec(0, 0, 1)), vec(-1.0, 2.0, z + .50)), [(0, .30, .30), (1.0, .26, .26), (2.0, .30, .30)], "wicker", s.segments(12, 8, 5), cap=(True, True))
    s.use("fixed", (.62, .43, .27), 0)
    beam(s, vec(0, 2.0, z + .55), vec(0, 5.8, z + .85), .28, .32)
    s.use("fixed", IRON, 0)
    s.tube(place(EYE, vec(0, 5.9, z + .95)), [(0, .10, .10), (.03, .30, .30), (.20, .42, .42), (.30, .44, .44)], "iron", s.segments(12, 8, 5))
    for i in range(5 if s.detail < 2 else 2):
        ball(s, vec(-.36 + .36 * (i % 3), 3.0 + .7 * (i // 3) + .4 * (i % 2), z + .30), .32, rough=.03)
    lashed(s, .8, 6.2, 1.12, z, 1.05, 3)


wagon("wagon.onager", cargo_onager, (.55, .38, .25))


def cargo_mangonel(s, z):
    red, wood = (.52, .17, .11), (.60, .43, .28)
    for i, x in enumerate((-.80, -.45, -.10, .30, .70)):
        s.use("fixed", wood if i % 2 else red, 0)
        beam(s, vec(x, .1 - .2 * (i % 2), z + .16), vec(x * .9, 6.7 + .25 * (i % 3), z + .16), .26)
    s.use("fixed", red, 0)
    for x in (-.2, 0, .2):
        s.rod(vec(x, -.3, z + .46), vec(x * .5, 7.4, z + .55), .12, .07, "wood", s.segments(8, 6, 4))
    for y in (.8, 2.4, 4.0, 5.6):
        s.use(bone=0)
        coil(s, vec(0, y, z + .48), vec(0, 1, 0), .30, .20, 3)
    for x in (-.62, .66):
        sack(s, vec(x, 1.4, z + .30), .34, .62)
        s.use("fixed", ROPE, 0)
        for k in range(3):
            ring(s, vec(x, 3.0, z + .62), .28, .42, .09 + .02 * k, s.segments(16, 9, 6), "wicker")
    for i in range(4 if s.detail < 2 else 2):
        ball(s, vec(-.62 + 1.24 * (i % 2), 4.4 + .72 * (i // 2), z + .62), .33, rough=.04)
    lashed(s, .5, 6.3, 1.12, z, .95, 3)


wagon("wagon.mangonel", cargo_mangonel, (.50, .33, .22))


def germanic(name, house):
    @machine(name)
    def make(detail):
        s = Part(detail)
        wood = (.55, .40, .27)
        four_wheels(s, wood, solid=True, x=1.62)
        pole(s, -4.2, 1.15, 1.25, .3, wood, high=2.85)
        tray(s, 1.30, .2, 6.7, 1.32, .85 if not house else 1.15, wood, "wicker" if not house else "boards")
        z = 1.40
        if not house:                   # household goods below a tilt of hides
            n = s.segments(12, 7, 5)
            arch = lambda r, a: vec(1.36 * r * math.cos(a), 0, 2.15 + 1.45 * r * math.sin(a) ** .8)
            for k, (y0, y1) in enumerate(((2.4, 4.7), (4.5, 6.9))):
                rows = [[arch(1 + .02 * k, math.pi * j / n) + vec(0, y + (.05 * math.sin(j * 2) if s.detail == 0 else 0), 0) for j in range(n + 1)] for y in np.linspace(y0, y1, 3)]
                s.use("fixed", (.62, .50, .38) if k else (.70, .58, .44), 0)
                s.sheet(rows, "leather", None, thickness=.05)
            s.use("fixed", wood, 0)
            for y in (2.4, 6.85):
                s.sweep([arch(1.0, math.pi * j / n) + vec(0, y, 0) for j in range(n + 1)], .06, "wood", s.segments(7, 5, 4), up=vec(0, 1, 0))
            crate(s, vec(-.55, 1.0, z), (1.0, .9, .7), 5)
            barrel(s, vec(.55, 1.0, z), .42, 1.05)
            sack(s, vec(.1, 1.9, z), .44, .85)
            bale(s, vec(0, 1.9, z + .75), (1.7, .7, .40), "player", spin=5)
        else:                           # a small house with a thatched roof
            for x in (-1, 1):
                boards(s, vec(x * 1.34, .5 if x < 0 else 6.5, 2.45), vec(0, 6.0 * -x, 0), vec(0, 0, 1.25), 4, .07, wood, seed=x + 5)
                for y in (.5, 2.5, 4.5, 6.5):
                    s.use("fixed", tuple(v * .8 for v in wood), 0)
                    beam(s, vec(x * 1.36, y, 1.4), vec(x * 1.36, y, 3.75), .18)
                if s.detail < 2:
                    s.use("fixed", (.09, .07, .06), 0)
                    s.box(place(EYE, vec(x * 1.42, 3.5, 2.75)), (.04, .62, .55), "wood")
                    s.use("player", None, 0)
                    s.box(place(EYE, vec(x * 1.44, 2.98, 2.72)), (.05, .36, .62), "wood")
                    s.box(place(EYE, vec(x * 1.44, 4.02, 2.72)), (.05, .36, .62), "wood")
            prof = [(-1.95, 3.45), (0, 5.55), (1.95, 3.45)]
            profile_roof(s, prof, .05, 6.95, "thatch", (.76, .62, .38))
            gable(s, prof, .5, -1, wood, low=1.4, hole=(.48, 3.35))
            gable(s, prof, 6.5, 1, wood, low=1.4)
            s.use("fixed", (.09, .07, .06), 0)
            s.box(place(EYE, vec(0, .58, 1.45)), (.95, .05, 1.9), "wood")
            s.use("player", None, 0)
            n = s.segments(6, 4, 3)
            s.sheet([[vec(-.46 + .55 * j / (n - 1), .42 - .05 * math.sin(j * 2), 3.35 - 1.85 * i / 3) for j in range(n)] for i in range(4)], "wool", None, thickness=.015)
            for y in (-.05, 7.05):
                s.use("fixed", (.48, .34, .23), 0)
                for x in (-1, 1):
                    beam(s, vec(-x * .45, y, 5.25), vec(x * .55, y, 6.45), .15, .10)
        for x in (-1, 1):
            shield_at(s, "hexagon", vec(x * 1.52, 5.3, 1.95), vec(x, 0, 0), size=.62)
        return s
    return make


germanic("wagon.germanic", False)
germanic("wagon.house", True)


@machine("catafalque")
def catafalque(detail):
    """A two-wheeled hearse with a bier of gold and purple below a canopy."""
    s = Part(detail)
    two_wheels(s, 8, (.58, .40, .26), x=1.55)
    boards(s, vec(-1.2, .5, 1.45), vec(0, 4.4, 0), vec(2.4, 0, 0), 7, .10, (.58, .40, .26))
    shafts(s)
    z = 1.56
    s.use("second", None, 0)
    s.box(place(EYE, vec(0, 2.7, z)), (1.9, 3.6, .28), "bronze", bevel=.05)
    s.use("main", None, 0)
    s.box(place(EYE, vec(0, 2.7, z + .28)), (1.55, 3.3, .32), "persian", bevel=.08)
    n = s.segments(12, 8, 5)
    s.use("main", (.85, .85, .85), 0)   # the shrouded body
    s.tube(place(frame(vec(0, -1, 0), vec(0, 0, 1)), vec(0, 4.0, z + .62)), [(0, .20, .30, 0, .06), (.3, .26, .24, 0, 0), (1.0, .38, .22), (1.9, .46, .28), (2.35, .28, .22), (2.65, .24, .26), (2.85, .10, .12)], "linen", n, cap=(True, True))
    s.use("metal", None, 0)
    for x in (-1, 1):
        for y in (.75, 4.65):
            s.tube(place(EYE, vec(x * 1.05, y, z)), [(0, .13, .13), (.10, .13, .13), (.14, .075, .075), (2.2, .062, .062), (2.24, .12, .12), (2.36, .14, .14)], "bronze", s.segments(10, 7, 4))
    top = z + 2.36
    s.use("main", None, 0)
    k = s.segments(9, 5, 3)
    s.sheet([[vec(-1.25 + 2.5 * j / (k - 1), .55 + 4.3 * i / 4, top + .42 * math.sin(math.pi * j / (k - 1)) + .02) for j in range(k)] for i in reversed(range(5))], "persian", None, thickness=.03)
    s.use("second", None, 0)
    for x in (-1, 1):
        s.sheet([[vec(x * 1.25, .55 + 4.3 * j / (k * 2 - 1), top + .05 - .36 * i - (.08 * (j % 2) if i else 0)) for j in range(k * 2)] for i in range(2)], "border_meander", None, thickness=-.02 * x)
    for y in (.55, 4.85):
        s.sheet([[vec(-1.25 + 2.5 * j / (k - 1), y, top + .42 * math.sin(math.pi * j / (k - 1)) - .34 * i) for j in range(k)] for i in range(2)], "border_meander", None, thickness=.02 if y < 1 else -.02)
    s.use("metal", None, 0)
    for x in (-1, 1):
        for y in (.6, 4.8):
            s.tube(place(EYE, vec(x * 1.2, y, top + .05)), [(0, .08, .08), (.10, .15, .15), (.24, .08, .08), (.40, .005, .005)], "bronze", s.segments(9, 6, 4))
    s.use("fixed", (.40, .55, .28), 0)
    s.tube(place(EYE, vec(0, 2.0, z + .92)), [(0, .30, .30), (.05, .36, .36), (.10, .30, .30)], "feather", n)
    return s


LEAD = (vec(0, -1.0, 2.0), vec(0, 1.0, 2.0))        # where the rope between hand and halter lies in the model


@machine("lead")
def lead(detail):
    s = Part(detail)
    if detail < 2:
        n = 6 if detail == 0 else 3
        s.use("third", None, E["rope"])
        s.sweep([LEAD[0] + (LEAD[1] - LEAD[0]) * i / n - vec(0, 0, 1.2 * (i / n) * (1 - i / n)) for i in range(n + 1)], .022, "leather", 4)
    return s
