"""Fields: furrowed earth that follows the ground, grain, millet, rice, vegetables, low borders."""
import math

import numpy as np

import trees
from kit import NUMBER
from plant import TAU, UP, Plant, unit
from works import look, work

EARTH, DARK_EARTH, LOESS, MUD = (.44, .32, .22), (.36, .27, .19), (.66, .52, .34), (.34, .27, .20)
RIPE, GREEN, PALE = [(.78, .64, .32), (.84, .70, .36), (.72, .58, .28), (.80, .68, .40)], [(.46, .56, .24), (.52, .60, .27), (.42, .52, .22)], [(.80, .72, .46), (.74, .66, .42), (.84, .76, .50)]
MILLET = [(.64, .58, .26), (.70, .60, .30), (.58, .52, .24), (.68, .50, .26)]


def soil(s, w, d, tint, furrow=1.4, deep=.16, z=.13, layer="soil", along=True, rim=.55):
    """Earth with ridges; its border dips below the ground, a little ragged."""
    x = np.linspace(-w / 2, w / 2, s.pick(round(w / furrow) * 4 + 1, 15, 8))
    y = np.linspace(-d / 2, d / 2, s.pick(17, 9, 8))
    xx, yy = np.meshgrid(x, y)
    edge = np.minimum(np.minimum(xx + w / 2, w / 2 - xx), np.minimum(yy + d / 2, d / 2 - yy))
    ridge = .5 + .5 * np.cos(xx / furrow * TAU) if s.detail == 0 else np.full_like(xx, .55)
    zz = z + deep * ridge * np.clip(edge / rim, 0, 1) + (s.rng.normal(0, .03, xx.shape) if s.detail == 0 else 0)
    zz = np.where(edge < 1e-6, -.45, zz)
    wild = np.where(edge < 1e-6, s.rng.uniform(-.35, .30, xx.shape), 0)
    px, py = xx + wild * np.sign(xx) * (np.abs(np.abs(xx) - w / 2) < 1e-6), yy + wild * np.sign(yy) * (np.abs(np.abs(yy) - d / 2) < 1e-6)
    p = np.column_stack((px.ravel(), py.ravel(), zz.ravel()))
    n = len(x)
    slope = np.gradient(zz, x, axis=1), np.gradient(zz, y, axis=0)
    normal = unit(np.column_stack((-np.clip(slope[0], -.9, .9).ravel(), -np.clip(slope[1], -.9, .9).ravel(), np.ones(xx.size))))
    i = (np.arange(len(y) - 1)[:, None] * n + np.arange(n - 1)).ravel()
    faces = np.concatenate((np.column_stack((i, i + 1, i + n + 1)), np.column_stack((i, i + n + 1, i + n))))
    uv = np.column_stack((p[:, 0] / 12, p[:, 1] / 12, np.full(len(p), NUMBER[layer])))
    light = (.66 + .34 * ridge).ravel()
    s.block(p, normal, uv, faces, tint, light, bend=0)


def rows(s, x0, x1, y0, y1, cells, tints, high, step=1.4, gap=1.35, wide=1.15, z=.22, lean=.10, dense=1.0, foot=.42):
    """Plants in rows along y on the ridges: crossing pictures, fewer and larger ones far away."""
    step, gap = s.pick((step, gap), (step * 1.5, gap * 1.7), (step * 2.6, gap * 2.6))
    big = s.pick(1, 1.35, 1.9)
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / gap))
    gx, gy = np.meshgrid((np.arange(nx) + .5) / nx * (x1 - x0) + x0, (np.arange(ny) + .5) / ny * (y1 - y0) + y0)
    spot = np.column_stack((gx.ravel(), gy.ravel(), np.full(gx.size, z)))
    spot = spot[s.rng.random(len(spot)) < dense]
    n = len(spot)
    if n == 0:
        return
    spot[:, :2] += s.rng.normal(0, .14, (n, 2))
    m = s.pick(2, 1, 1)
    names, colour = s.names(cells, n), s.shades(tints, n, .07)
    # Large soft waves of lighter and darker grain
    colour = colour * (1 + .07 * np.sin(spot[:, 0] * .37 + spot[:, 1] * .21) + .05 * np.sin(spot[:, 1] * .55 - spot[:, 0] * .16))[:, None]
    turn = s.rng.uniform(-.5, .5, n)
    tall = high * s.rng.uniform(.88, 1.10, n)
    for k in range(m):
        a = turn + k * math.pi / 2 + (.8 if s.detail else .4)
        face = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
        way = unit(UP + s.rng.normal(0, lean, (n, 3)) * (1, 1, 0))
        s.cards(spot, way, face, tall, high * wide * big, names, colour, (foot, 1.0), UP + face * .10, 1.0)


def stubble(s, x0, x1, y0, y1, tints=PALE):
    rows(s, x0, x1, y0, y1, ["grass_dry"], tints, .62, 1.4, 1.5, 2.0, .2, .1, 1.0, .6)


def sheaves(s, spots, high=2.3, tints=RIPE):
    """Bound sheaves that lean against each other."""
    for x, y in spots:
        m = s.pick(9, 5, 3)
        a = np.arange(m) / m * TAU + s.chance(0, 6)
        out = np.column_stack((np.cos(a), np.sin(a), np.zeros(m)))
        s.cards(np.array((x, y, .12)) + out * .62, unit(UP - out * .22), out, high * s.rng.uniform(.9, 1.05, m), high * .72 * s.pick(1, 1.2, 1.5), "wheat", s.shades(tints, m, .05), (.6, 1.0), out + UP * .6, .5)


def border(s, w, d, kind, tint):
    """Posts and rods, stones or a bank with grass around the field."""
    around = [(-w / 2, -d / 2, w / 2, -d / 2), (w / 2, -d / 2, w / 2, d / 2), (w / 2, d / 2, -w / 2, d / 2), (-w / 2, d / 2, -w / 2, -d / 2)]
    for k, (ax, ay, bx, by) in enumerate(around):
        a, b = np.array((ax, ay, 0.0)), np.array((bx, by, 0.0))
        long = np.linalg.norm(b - a)
        if kind == "rods" and s.detail < 2:
            n = round(long / 2.8)
            for i in range(n):
                if (k, i) in ((0, n // 2), (2, n // 3)):   # a way in
                    continue
                p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                s.tube([p - UP * .4, p + UP * s.chance(.85, 1.1)], (.085, .07), "wood", tint, s.pick(5, 3, 3), (.7, 1), cap=True, bend=0)
                for z in (.38, .72)[:s.pick(2, 1, 1)]:
                    s.tube([p + UP * z, (p + q) / 2 + UP * (z + s.chance(-.06, .04)), q + UP * z], (.045, .04, .045), "wood", tint, s.pick(4, 3, 3), (.9, .9), bend=0)
        n = round(long / s.pick(1.7, 2.6, 5.5))
        t = (np.arange(n) + .5) / n
        p = a + (b - a) * t[:, None] + s.rng.normal(0, .22, (n, 3)) * (1, 1, 0)
        keep = s.rng.random(n) < .85
        p = p[keep]
        m = len(p)
        face = unit(s.rng.normal(size=(m, 3)) * (1, 1, 0) + (.01, 0, 0))
        green = trees.FIELD if kind != "dry" else trees.GOLD
        s.cards(p - UP * .05, unit(UP + s.rng.normal(0, .12, (m, 3))), face, s.rng.uniform(.8, 1.35, m), s.rng.uniform(1.5, 2.2, m) * s.pick(1, 1.4, 2.4), s.names([("grass_dry" if kind == "dry" else "grass", 4), ("grass_bloom", 1), ("poppies", 1)], m), s.shades(green, m, .08), (.55, 1), UP, .9)


def corn(s, w=28.0, d=28.0, tint=EARTH, crop=("wheat",), tints=RIPE, high=2.1, kind=0, edge="rods", rods=(.52, .40, .28)):
    """A field of grain. `kind`: 0 all ripe, 1 a strip of young green, 2 a strip already cut with sheaves, 3 with flowers."""
    s.high, s.stiff, s.cling = high * 1.05, 1.5, 1.0
    soil(s, w, d, tint)
    x0, x1, y0, y1 = -w / 2 + .9, w / 2 - .9, -d / 2 + .9, d / 2 - .9
    cells = list(crop)
    if kind == 1:
        k = x0 + (x1 - x0) * .30
        rows(s, x0, k, y0, y1, ["grass_tall", "grass"], GREEN, high * .72)
        rows(s, k + .9, x1, y0, y1, cells, tints, high)
    elif kind == 2:
        k = x1 - (x1 - x0) * .28
        rows(s, x0, k - .9, y0, y1, cells, tints, high)
        stubble(s, k, x1, y0, y1)
        sheaves(s, [((k + x1) / 2 + (-1) ** i * 1.0, y0 + 2.2 + i * (y1 - y0 - 4.4) / 4) for i in range(5)], high * 1.05, tints)
    else:
        rows(s, x0, x1, y0, y1, cells + (["poppies"] if kind == 3 else []) if kind != 3 else [(cells[0], 9), ("poppies", 1), ("grass_bloom", 1)], tints, high)
    border(s, w, d, edge, rods)


def garden_field(s, w=30.0, d=30.0):
    """The field without a people: grain, cabbages and beans side by side."""
    s.high, s.stiff, s.cling = 2.3, 1.4, 1.0
    soil(s, w, d, EARTH)
    x0, x1, y0, y1 = -w / 2 + .9, w / 2 - .9, -d / 2 + .9, d / 2 - .9
    rows(s, x0, 1.0, y0, y1, ["wheat"], RIPE, 2.1)
    rows(s, 2.2, 8.0, y0, y1, ["jungle_b", "thistle"], [(.44, .60, .34), (.50, .64, .40)], 1.0, 1.9, 1.9, 1.3, .2, .3)
    rows(s, 9.0, x1, y0, y1, ["grass_tall", "beech_a"], GREEN, 1.5)
    border(s, w, d, "rods", (.52, .40, .28))


def paddy(s, w=22.0, d=22.0, kind=0):
    """A flooded field between banks of mud."""
    s.high, s.stiff, s.cling = 1.9, 1.2, 1.0
    m = s.pick(9, 5, 3)
    gx, gy = np.meshgrid(np.linspace(-w / 2 + .5, w / 2 - .5, m), np.linspace(-d / 2 + .5, d / 2 - .5, m))
    p = np.column_stack((gx.ravel(), gy.ravel(), np.full(gx.size, .28)))
    i = (np.arange(m - 1)[:, None] * m + np.arange(m - 1)).ravel()
    s.block(p, np.tile(UP, (len(p), 1)), np.column_stack((p[:, 0] / 12, p[:, 1] / 12, np.full(len(p), NUMBER["water"]))), np.concatenate((np.column_stack((i, i + 1, i + m + 1)), np.column_stack((i, i + m + 1, i + m)))), (.17, .23, .19), .95, bend=0)
    banks = [((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)), ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))]
    banks += [((-w / 2, -1.5), (w / 2, 1.0))] if kind == 0 else [((-2.0, -d / 2), (1.0, d / 2)), ((-w / 2, 2.0), (-.6, 1.0))]
    for a, b in banks:
        n = s.pick(12, 6, 3)
        a, b = np.array((*a, 0.0)), np.array((*b, 0.0))
        side = np.array((-(b - a)[1], (b - a)[0], 0)) / np.linalg.norm(b - a)
        path = [a + (b - a) * t / n + side * s.chance(-.18, .18) * (0 < t < n) for t in range(n + 1)]
        profile = [(-.95, -.35), (-.55, .42), (0, .62), (.55, .42), (.95, -.35)] if s.detail < 2 else [(-.9, -.35), (0, .6), (.9, -.35)]
        k = len(profile)
        pts = np.array([q + side * u + UP * v * s.chance(.9, 1.1) for q in path for u, v in profile])
        nor = np.array([unit(side * u * .9 + UP * .7) for _ in path for u, _ in profile])
        j = (np.arange(n)[:, None] * k + np.arange(k - 1)).ravel()
        f = np.concatenate((np.column_stack((j, j + k, j + k + 1)), np.column_stack((j, j + k + 1, j + 1))))
        if np.dot(np.cross(pts[f[0][1]] - pts[f[0][0]], pts[f[0][2]] - pts[f[0][0]]), nor[0]) < 0:
            f = f[:, ::-1]
        s.block(pts, nor, np.column_stack((pts[:, 0] / 12, (pts[:, 1] + pts[:, 2]) / 12, np.full(len(pts), NUMBER["soil"]))), f, MUD, .92, bend=0)
        m = s.pick(round(np.linalg.norm(b - a) / 1.3), round(np.linalg.norm(b - a) / 2.4), 3)
        q = a + (b - a) * s.rng.random(m)[:, None] + side * s.rng.normal(0, .30, m)[:, None] + UP * .42
        s.cards(q, unit(UP + s.rng.normal(0, .2, (m, 3))), unit(s.rng.normal(size=(m, 3)) * (1, 1, 0) + (.01, 0, 0)), s.rng.uniform(.6, 1.1, m), s.rng.uniform(1.2, 1.9, m) * s.pick(1, 1.4, 2.4), s.names(["grass", "grass_tall"], m), s.shades(trees.FRESH, m, .08), (.55, 1), UP, .9)
    rows(s, -w / 2 + 1.3, w / 2 - 1.3, -d / 2 + 1.3, d / 2 - 1.3, ["rice"], [(.50, .62, .24), (.56, .66, .28), (.60, .62, .28)] if kind == 0 else [(.68, .64, .30), (.62, .62, .28), (.74, .66, .34)], 1.75, 1.25, 1.05, 1.0, .2, .1, .96)


def field(actor, *variants, **options):
    looks = []
    for i, (maker, arguments, more) in enumerate(variants):
        name = "plants/" + actor.split("/")[-1] + "_" + "abcdefgh"[i]
        work(name, *arguments, material="plants", cls=Plant, **more)(maker)
        looks.append([name])
    look(actor, *looks, **options)


V = lambda maker, *a, **k: (maker, a, k)
P = "structures/"
field(P + "plot_field_medit", V(corn, 28, 28, LOESS, kind=0, edge="dry"), V(corn, 28, 28, LOESS, ("wheat",), PALE + RIPE, 2.0, 2, "dry"), V(corn, 28, 28, LOESS, kind=3, edge="dry"), V(corn, 28, 28, LOESS, kind=1, edge="dry"))
field(P + "plot_field_temp", V(corn, 28, 28, DARK_EARTH, kind=0), V(corn, 28, 28, DARK_EARTH, kind=2), V(corn, 28, 28, DARK_EARTH, kind=3), V(corn, 28, 28, DARK_EARTH, kind=1))
field(P + "plot_field_desert", V(corn, 28, 28, LOESS, tints=PALE, edge="dry"))
field(P + "plot_field_chin", V(corn, 28, 28, LOESS, ("reeds", "wheat"), MILLET, 2.5, 0, "rods", (.66, .58, .34)), V(corn, 28, 28, LOESS, ("reeds", "wheat"), MILLET, 2.5, 1, "rods", (.66, .58, .34)), V(corn, 28, 28, LOESS, ("reeds", "wheat"), MILLET, 2.4, 2, "rods", (.66, .58, .34)))
field(P + "plot_field_new", V(garden_field))
field(P + "rice_paddy", V(paddy, 22, 22, 0), V(paddy, 22, 22, 1))
