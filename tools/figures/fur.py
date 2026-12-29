"""Tufts of hair that stand out from the skin, so that the outline of an animal looks soft. They take their colour from the painted skin below."""
import math

import numpy as np

from beasts import BONE, UNITS
from coats import cloudy, smooth
from mesh import tangents

# kind -> function of what `Fur` knows about places, giving (how many, how long in metres, how much they stand up) for each
COATS = {}


class Fur:
    """Corners that are finished already: their colour comes from the picture of the skin."""

    def __init__(self):
        self.faces, self.parts = [], None

    def ready(self):
        return self.parts


def tufts(b, flesh, out, level):
    f = Fur()
    if b.name not in COATS or level == 2:
        return f
    k = UNITS * b.size
    p, n, uv, index = (out[f"{level}|{x}"] for x in ("points", "normals", "uv", "index"))
    p = p / k
    wish, total = COATS[b.name][0], COATS[b.name][1] * (1.0 if level == 0 else .34)
    rng = np.random.default_rng(12)
    a, c, d = p[index[:, 0]], p[index[:, 1]], p[index[:, 2]]
    area = np.linalg.norm(np.cross(c - a, d - a), axis=1)
    pick = rng.choice(len(index), int(total * 6), p=area / area.sum())
    s, t = rng.random(len(pick)), rng.random(len(pick))
    over = s + t > 1
    s[over], t[over] = 1 - s[over], 1 - t[over]
    w = np.column_stack((1 - s - t, s, t))
    of = lambda values: np.einsum("nk,nki->ni", w, values[index[pick]])
    at, normal, place = of(p), of(n), of(uv)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
    from coats import Skin
    near = flesh.weights(at, .8)
    skin = Skin(b, at, normal, lambda bone: near[:, BONE[bone]])
    skin.line = flesh.clay.line
    many, long, stand = (np.broadcast_to(np.asarray(v, float), (len(at),)) for v in wish(skin))
    keep = np.nonzero(rng.random(len(at)) < many)[0]
    keep = keep[: int(total)]
    if not len(keep):
        return f
    at, normal, place, long, stand = at[keep], normal[keep], place[keep], long[keep] * (1 if level == 0 else 1.25), stand[keep]
    way = skin.flow()[keep] * (1, -1, 1)
    m = len(keep)
    turn = rng.normal(0, .28, m)[:, None]
    b_hang = np.clip(long / .10, 0, 1.5)
    side = np.cross(normal, way)
    way = way * np.cos(turn) + side * np.sin(turn)
    way[:, 2] -= .50 * b_hang                       # long hair hangs down
    way -= normal * (way * normal).sum(axis=1)[:, None]
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    side = np.cross(normal, way)
    long = long * (.75 + .5 * rng.random(m))
    # Every tuft is a fan of three pointed strands.
    wide = long * (.105 if level == 0 else .22) * (.8 + .4 * rng.random(m))
    lift = stand[:, None]
    parts = []
    for i, (shift, fan) in enumerate(((-1.0, -.20), (1.0, .20), (0.0, 0.0))):
        go = way * math.cos(fan) + side * (math.sin(fan) + rng.normal(0, .07, m))[:, None]
        reach = long * (1.0 if i == 2 else .74 + .22 * rng.random(m))
        root = at + side * (shift * wide * .8)[:, None] - normal * (long * .06)[:, None] + way * (long * (.10 if i == 2 else 0))[:, None]
        tip = root + go * reach[:, None] + normal * (reach * (.40 + (.06 if i == 2 else 0)))[:, None] * lift - np.array((0, 0, 1.0)) * (reach * .08)[:, None]
        parts += [root - side * (wide * .85)[:, None], root + side * (wide * .85)[:, None], tip]
    points = np.stack(parts, axis=1)
    order = np.array(((0, 1, 2), (3, 4, 5), (6, 7, 8)))
    faces = (np.arange(m)[:, None, None] * 9 + order[None]).reshape(-1, 3)
    points = points.reshape(-1, 3)
    # The faces look outwards.
    a, c, d = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    away = (np.cross(c - a, d - a) * np.repeat(normal, 3, axis=0)).sum(axis=1) < 0
    faces[away] = faces[away][:, ::-1]
    five = np.repeat(np.arange(m), 9)
    lean = np.tile(np.array((-.30, .10, -.10, -.10, .30, .10, -.20, .20, 0.0)), m)[:, None]
    normals = normal[five] + side[five] * lean + way[five] * .12
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    weights = flesh.weights(at)
    best = np.argsort(-weights, axis=1)[:, :4]
    share = np.take_along_axis(weights, best, axis=1)
    share /= share.sum(axis=1, keepdims=True)
    tone = np.tile(np.array((.66, .66, 1.0, .66, .66, 1.0, .74, .74, 1.10)), m) * np.repeat(.92 + .16 * rng.random(m), 9)
    # A tuft looks at a small place of the picture, so that single hairs can be seen on it.
    step = .010 if b.cell > 512 else .016
    spread = np.tile(np.array(((-1, 0), (0, 0), (-.5, 2.0), (0, 0), (1, 0), (.5, 2.0), (-.5, 0), (.5, 0), (0, 2.4))), (m, 1)) * step * .35
    u = place[five] + spread
    f.parts = {"points": points * k, "normals": normals, "uvs": np.column_stack((np.clip(u[:, 0], 0, 1), 1 - np.clip(u[:, 1], 0, 1), np.full(len(u), 254))), "bones": best[five], "weights": share[five], "tints": np.clip(np.repeat(tone[:, None], 3, axis=1), 0, 1), "slots": np.ones(len(u), int), "cells": np.zeros(len(u), int), "index": faces}
    f.parts["tangents"] = tangents(f.parts)
    f.faces = [1]
    return f


def coat(*names, count):
    def keep(function):
        for n in names:
            COATS[n] = (function, count)
        return function
    return keep


@coat("bear", count=900)
def _(s):
    trunk = 1 - np.clip(s.head + s.low, 0, 1)
    return np.clip(trunk * .9 + s.head * .30 * (s.head_at()[0] < .45), 0, 1), .075 + .045 * smooth(.75, .45, s.z) + .020 * s.neck, .55


@coat("wolf", count=1050)
def _(s):
    t, u = s.head_at()
    collar = np.clip(s.neck, 0, 1)
    return np.clip((1 - np.clip(s.legs + s.head, 0, 1)) * .55 + collar * .9 + (s.head > .4) * (t < .34) * (u < -.1) * .9 + np.clip(s.tail, 0, 1) * .9, 0, 1), .045 + .035 * collar + .030 * np.clip(s.tail, 0, 1), .50 + .25 * collar


@coat("fox", count=760)
def _(s):
    t, u = s.head_at()
    collar = np.clip(s.neck, 0, 1)
    return np.clip((1 - np.clip(s.legs + s.head, 0, 1)) * .45 + collar * .8 + (s.head > .4) * (t < .34) * (u < -.1) * .9 + np.clip(s.tail, 0, 1) * 1.0, 0, 1), .026 + .016 * collar + .030 * np.clip(s.tail, 0, 1), .5


@coat("wolfhound", count=760)
def _(s):
    t, u = s.head_at()
    return np.clip(.7 - s.low * .4 + (s.head > .4) * (u < -.2) * (t > .5) * .3 - (s.head > .4) * (t > .8) * .8, 0, 1), .042 + .014 * np.clip(s.neck, 0, 1), .75


@coat("goat", count=680)
def _(s):
    return np.clip((1 - np.clip(s.legs + s.head, 0, 1)) * smooth(.80, .55, s.z / s.b.neck[0][1]) + np.clip(s.legs - s.low, 0, 1) * .5 + np.clip(s.neck, 0, 1) * .5, 0, 1), .058, .35


@coat("camel", count=620)
def _(s):
    hump = smooth(1.80, 1.92, s.z) * (np.abs(s.y + .06) < .42)
    throat = np.clip(s.neck, 0, 1) * smooth(.1, -.4, s.n[:, 2])
    top = (s.head > .5) * (s.head_at()[0] < .14) * (s.head_at()[1] > -.1)
    return np.clip(hump * .9 + throat * 1.0 + top * 1.0 + np.clip(s.legs - s.low, 0, 1) * smooth(1.05, 1.25, s.z) * .5, 0, 1), .085 + .05 * throat, .5 + .25 * hump


@coat("boar", count=620)
def _(s):
    return np.clip((1 - np.clip(s.low + s.head * .7, 0, 1)) * (.35 + .65 * s.back), 0, 1), .046 + .022 * s.back, .75


@coat("lion", count=1250)
def _(s):
    from coats import mane_share
    hair = mane_share(s)
    t, u = s.head_at()
    long = .11 + .10 * smooth(.10, -.60, t) + .05 * smooth(0, -.6, s.n[:, 2])
    return np.clip(smooth(.35, .75, hair), 0, 1), long, .34 + .34 * smooth(-.10, .25, t)


@coat("lioness", "tiger", count=260)
def _(s):
    t, u = s.head_at()
    cheek = (s.head > .35) * (t < .40) * (u < -.18) * (t > .02)
    chin = (s.head > .35) * (t > .72) * (u < -.44)
    belly = s.belly * .5
    return np.clip(cheek * 1.0 + chin * .7 + belly + np.clip(s.neck, 0, 1) * smooth(0, -.5, s.n[:, 2]) * .5, 0, 1), .040 + .014 * cheek, .45


@coat("rabbit", count=300)
def _(s):
    return np.clip(.8 - s.head * .5 - s.low * .8, 0, 1), .013 + .006 * np.clip(s.tail, 0, 1), .6


@coat("donkey", count=140)
def _(s):
    t, u = s.head_at()
    return np.clip((s.head > .4) * (t < .20) * (u > -.12) + s.belly * .6, 0, 1), .045, .5


@coat("zebu", "sanga", "cow", "bull", count=130)
def _(s):
    t, u = s.head_at()
    return (s.head > .4) * (t < .16) * (u > -.14) * 1.0, .055, .6


@coat("muskox", count=900)
def _(s):
    return np.clip(1 - s.low - s.head * .8, 0, 1), .13, .35


@coat("deer", count=150)
def _(s):
    return np.clip(np.clip(s.neck, 0, 1) * smooth(.2, -.4, s.n[:, 2]) + (s.y < -.50) * .8, 0, 1), .040, .45


@coat("horse", "zebra", count=90)
def _(s):
    behind = (s.b.joints["fr_hoof"][2] * 1.45 > s.z) * (s.z > s.b.hoof[1] * 1.05) * (s.n[:, 1] < -.1)
    return behind * 1.0, .050, .35
