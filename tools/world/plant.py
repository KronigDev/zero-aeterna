"""How plants grow: trunks and boughs as tubes, crowns of small pictures of twigs, fronds, needles, tufts of grass.

A `Plant` can be baked like a `Work`, but it brings its own light and its own normals: a crown is lit like a round body, not like
a heap of cards. Lengths are units of the game, z points up.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.join(HERE, "..", "figures")]
from kit import LAYERS, LONG, UNITS  # noqa: E402
from leaves import CELL, CELLS, GRID  # noqa: E402
from mesh import tangents  # noqa: E402

SHEET = 200                         # number of the picture of leaves; smaller numbers are the layers of `surfaces.py`
UP = np.array((0.0, 0, 1))
SWAYS = 5                           # kind of motion in the shader
TAU = 2 * math.pi


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def bezier(a, b, c, n):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c = (np.asarray(q, float) for q in (a, b, c))
    return a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t


def fibonacci(n, turn=0.0):
    i = np.arange(n) + .5
    z = 1 - 2 * i / n
    r, a = np.sqrt(1 - z * z), i * 2.399963 + turn
    return np.column_stack((r * np.cos(a), r * np.sin(a), z))


class Plant:
    def __init__(self, detail=0, seed=1):
        self.detail, self.rng = detail, np.random.default_rng(seed)
        self.blocks, self.count = [], 0
        self.high, self.snow, self.stiff = 10.0, 0.0, 1.0
        self.cling = 0.0                                 # 1: every point follows the ground below it

    def chance(self, a=0.0, b=1.0):
        return float(self.rng.uniform(a, b))

    def pick(self, fine, middle, coarse):
        return (fine, middle, coarse)[self.detail]

    def block(self, points, normals, uvs, faces, tint, light, flutter=0.0, phase=0.0, bend=None, snow=None):
        n = len(points)
        points = np.asarray(points, float)
        bend = np.clip(points[:, 2] / self.high, 0, 1) ** 1.6 * .8 * self.stiff if bend is None else np.broadcast_to(bend, n)
        sway = np.column_stack((np.full(n, SWAYS / 255), np.clip(bend, 0, 1), np.broadcast_to(phase, n), np.broadcast_to(flutter, n)))
        self.blocks.append((points, unit(normals), np.asarray(uvs, float), np.broadcast_to(np.asarray(tint, float), (n, 3)), np.broadcast_to(np.asarray(light, float), n), sway, np.asarray(faces, np.int64) + self.count, np.broadcast_to(self.snow if snow is None else snow, n)))
        self.count += n

    # Wood ---------------------------------------------------------------------------------------------------------------------------

    def tube(self, path, radii, layer="bark", tint=(.5, .42, .34), sides=7, light=(1, 1), flare=None, rough=0.0, cap=False, bend=None, thick=1.0):
        """A bough along a path. `flare`: (extra radius at the foot, height, ribs) spreads the roots."""
        p = np.asarray(path, float)
        k = len(p)
        r = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(radii)), radii) if len(radii) != k else np.asarray(radii, float)
        d = unit(np.gradient(p, axis=0))
        x = np.empty_like(d)
        x[0] = unit(np.cross(d[0], (.03, 1.0, .02) if abs(d[0][2]) > .7 else UP))
        for i in range(1, k):
            x[i] = unit(x[i - 1] - d[i] * (x[i - 1] @ d[i]))
        y = np.cross(d, x)
        a = np.arange(sides + 1) / sides * TAU
        far = r[:, None] * np.ones(sides + 1)
        if rough:
            wild = 1 + rough * self.rng.uniform(-1, 1, (k, sides))
            far = far * np.column_stack((wild, wild[:, :1]))
        if flare:
            more, high, ribs = flare
            fall = np.exp(-np.maximum(p[:, 2] - p[0, 2], 0) / high)[:, None]
            far = far + more * fall * (.55 + .45 * np.cos(a * ribs + 1.0) ** 2)
        rings = p[:, None] + (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]) * far[..., None]
        normals = x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]
        run = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)))) / UNITS + self.chance()
        around = np.abs(np.arange(sides + 1) / sides * 2 - 1) * math.pi * max(float(r.max()), .12) / UNITS + self.chance()
        u, v = np.broadcast_to(run[:, None] / thick, (k, sides + 1)), np.broadcast_to(around[None] / thick, (k, sides + 1))
        if layer not in LONG:
            u, v = v, -u
        uvs = np.stack((u, v, np.full((k, sides + 1), LAYERS.index(layer))), -1).reshape(-1, 3)
        i = (np.arange(k - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel()
        faces = np.concatenate([np.stack([i, i + 1, i + sides + 2], -1), np.stack([i, i + sides + 2, i + sides + 1], -1)])
        if cap:
            top = (k - 1) * (sides + 1)
            faces = np.concatenate([faces, [(top, top + j, top + j + 1) for j in range(1, sides - 1)]])
        shade = np.repeat(np.linspace(light[0], light[1], k), sides + 1)
        if flare:
            shade = shade * np.repeat(np.clip(.62 + .38 * (p[:, 2] - p[0, 2]) / 1.6, .62, 1), sides + 1)
        self.block(rings.reshape(-1, 3), normals.reshape(-1, 3), uvs, faces, tint, shade, bend=bend)

    def ball(self, centre, size, layer="fruit", tint=(.6, .2, .1), long=1.0, light=1.0, sides=None, bend=None):
        n = sides or self.pick(8, 6, 4)
        m = max(3, n // 2 + 1)
        lat, lon = np.linspace(0, math.pi, m), np.arange(n + 1) / n * TAU
        v = np.stack([np.sin(lat)[:, None] * np.cos(lon), np.sin(lat)[:, None] * np.sin(lon), np.broadcast_to(np.cos(lat)[:, None], (m, n + 1))], -1).reshape(-1, 3)
        i = (np.arange(m - 1)[:, None] * (n + 1) + np.arange(n)).ravel()
        faces = np.concatenate([np.stack([i, i + n + 1, i + n + 2], -1), np.stack([i, i + n + 2, i + 1], -1)])
        uvs = np.column_stack((np.tile(lon, m) * size / UNITS, np.repeat(lat, n + 1) * size / UNITS, np.full(len(v), LAYERS.index(layer))))
        self.block(np.asarray(centre, float) + v * size * (1, 1, long), v, uvs, faces, tint, light * (.72 + .28 * (v[:, 2] * .5 + .5)), bend=bend)

    # Pictures -------------------------------------------------------------------------------------------------------------------------

    def cards(self, base, way, face, length, width, cells, tint, light, normal, flutter=.6, parts=1, hang=0.0, flat=False, fold=0.0, wave=None):
        """Pictures that start at `base` and reach along `way`. `cells` is one name or one per card, `light` the light at foot and tip,
        `normal` how they are lit. A card of several `parts` bends down by `hang`. Fronds lie along their picture: `flat`."""
        base, way = np.asarray(base, float).reshape(-1, 3), unit(np.asarray(way, float).reshape(-1, 3))
        n = max(len(base), len(way)) if len(base) and len(way) else 0
        if n == 0:
            return
        base, way = np.broadcast_to(base, (n, 3)), np.broadcast_to(way, (n, 3))
        face = np.broadcast_to(np.asarray(face, float), (n, 3))
        side = unit(np.cross(face, way))
        up = np.cross(way, side)
        length, width, hang = (np.broadcast_to(np.asarray(v, float), n) for v in (length, width, hang))
        if isinstance(cells, str):
            cells = [cells] * n
        box = np.array([CELLS[c] for c in cells], float) * CELL
        lo, hi = (box[:, :2] + 3) / (GRID * CELL), (box[:, :2] + box[:, 2:] - 3) / (GRID * CELL)
        across = (-1.0, 0.0, 1.0) if fold else (-1.0, 1.0)
        flip = np.where(self.rng.random(n) < .5, -1.0, 1.0)
        P, N, U, L, W = [], [], [], [], []
        light = np.broadcast_to(np.asarray(light, float), (n, 2))
        smooth = callable(normal)                        # light that runs over a whole crown instead of card by card
        normal = normal if smooth else unit(np.broadcast_to(np.asarray(normal, float), (n, 3)))
        for i in range(parts + 1):
            t = i / parts
            for c in across:
                lift = -hang * t ** 2 + fold * abs(c) * width * .5
                P.append(base + way * (length * t)[:, None] + side * (c * width * .5 * (1 - .12 * abs(fold)))[:, None] + up * lift[:, None] * .35 - UP * (np.maximum(hang, 0) * t ** 2 * .65)[:, None])
                N.append(normal(P[-1]) if smooth else unit(normal + side * (c * .18)))
                q = c * flip * .5 + .5
                U.append(np.column_stack((lo[:, 0] + (hi[:, 0] - lo[:, 0]) * t, lo[:, 1] + (hi[:, 1] - lo[:, 1]) * q)) if flat else np.column_stack((lo[:, 0] + (hi[:, 0] - lo[:, 0]) * q, hi[:, 1] + (lo[:, 1] - hi[:, 1]) * t)))
                L.append(light[:, 0] + (light[:, 1] - light[:, 0]) * t), W.append(np.full(n, t))
        per = len(P)
        m = len(across)
        f = [t for i in range(parts) for j in range(m - 1) for t in ((i * m + j, i * m + j + 1, i * m + m + j + 1), (i * m + j, i * m + m + j + 1, i * m + m + j))]
        stack = lambda v: np.stack(v, 1).reshape(n * per, -1)
        uv = np.column_stack((stack(U), np.full(n * per, SHEET)))
        faces = (np.array(f)[None] + (np.arange(n) * per)[:, None, None]).reshape(-1, 3)
        tint = np.repeat(np.broadcast_to(np.asarray(tint, float), (n, 3)), per, 0)
        phase = np.repeat(self.rng.random(n), per)
        self.block(stack(P), stack(N), uv, faces, tint, stack(L)[:, 0], flutter * stack(W)[:, 0], phase)

    def shades(self, tints, n, spread=.10):
        tints = np.asarray(tints, float)
        r = self.rng
        a, b, t = tints[r.integers(len(tints), size=n)], tints[r.integers(len(tints), size=n)], r.random((n, 1))
        return np.clip((a * (1 - t) + b * t) * r.normal(1, spread, (n, 1)).clip(.7, 1.35), .02, 1)

    def names(self, cells, n, share=None):
        """Which picture every card shows: `cells` is a list of names, or of (name, share)."""
        cells = [c if isinstance(c, tuple) else (c, 1.0) for c in cells]
        w = np.array([c[1] for c in cells], float)
        return [cells[i][0] for i in self.rng.choice(len(cells), n, p=w / w.sum())]

    # Crowns -----------------------------------------------------------------------------------------------------------------------------

    def crown(self, blobs, per, card, cells, tints, low=None, high=None, inner=.22, open_=.15, wide=1.0, below=-.45, coarse=(.30, .085), grow=(1.72, 2.9), snowy=None, rise=.15, hang=0.0):
        """Leaves on a heap of round blobs [(centre, (rx, ry, rz))]. `per` cards of size `card` on each of them."""
        blobs = [(np.asarray(c, float), np.asarray(r if np.ndim(r) else (r, r, r), float)) for c, r in blobs]
        low = low if low is not None else min(c[2] - r[2] for c, r in blobs)
        high = high if high is not None else max(c[2] + r[2] for c, r in blobs)
        k, size = (1.0, 1.0) if self.detail == 0 else (coarse[self.detail - 1], grow[self.detail - 1])
        r = self.rng
        weight = np.array([(q[0] * q[1] + q[0] * q[2] + q[1] * q[2]) for _, q in blobs])
        weight = weight / weight.mean()
        middle = sum(c for c, _ in blobs) / len(blobs)
        for (centre, radius), w in zip(blobs, weight):
            n = max(self.pick(8, 5, 1), round(per * w * k * self.pick(1.9, 1.35, 1)))
            d = fibonacci(round(n * 1.25) + 1, self.chance(0, TAU))
            d = unit(d + r.normal(0, .16, d.shape))
            d = d[d[:, 2] > below]
            keep = np.ones(len(d), bool)
            for other, far in blobs:
                if other is not centre:
                    keep &= (((centre + d * radius - other) / (far * .86)) ** 2).sum(1) > 1
            d = d[keep]
            if self.detail < 2 and inner:
                d = np.vstack((d, d[r.random(len(d)) < inner]))
                deep = np.concatenate((np.ones(int(keep.sum())), np.full(len(d) - int(keep.sum()), .62)))
            else:
                deep = np.ones(len(d))
            if len(d) == 0:
                continue
            n = len(d)
            out = unit(d / radius)
            spin = unit(np.cross(out, unit(r.normal(size=(n, 3)))))
            way = unit(out * .42 + spin * .80 + UP * rise)
            face = unit(out + r.normal(0, open_ + .12, (n, 3)))
            length = card * size * r.uniform(.72, 1.16, n) * self.pick(.76, .88, 1)
            p = centre + d * radius * (deep * r.uniform(.90, 1.04, n))[:, None] - way * (length * .52)[:, None]
            rel = np.clip((centre[2] + d[:, 2] * radius[2] - low) / max(high - low, .1), 0, 1)
            sky = np.clip(.60 + .40 * out[:, 2], .30, 1)
            light = (.50 + .50 * sky) * (.72 + .28 * rel) * np.where(deep < 1, .58, 1)
            main = self.shades(tints, 1, .05)            # one colour for a bough, a few leaves differ
            tint = (main * .62 + self.shades(tints, n, .06) * .38) * (self.chance(.94, 1.06) * (.88 + .20 * rel))[:, None]
            normal = lambda q, c=centre, f=radius: unit(unit((q - c) / f) * .62 + unit(q - middle) * .55 + UP * .30)
            self.cards(p, way, face, length, length * wide, self.names(cells, n), tint, np.column_stack((light * .80, light * 1.03)), normal, .55, self.pick(1, 1, 1), hang * length)

    def boughs(self, start, blobs, r0, layer, tint, sides=(6, 4, 3), twigs=4, rise=.35, gnarl=.10, joint=None, dark=.75, thick=1.0):
        """From the trunk to the middle of every blob and from there towards its surface. `start(i)` says where bough i leaves the trunk."""
        r = self.rng
        n = self.pick(sides[0], sides[1], sides[2])
        for i, (c, radius) in enumerate(blobs):
            if self.detail == 2 and i % 3:
                continue
            c = np.asarray(c, float)
            a, fat = start(i, c)
            far = np.linalg.norm(c - a)
            mid = (a + c) / 2 + np.array((c[0] - a[0], c[1] - a[1], 0)) * .12 + r.normal(0, gnarl, 3) * far - UP * far * (rise - .30) * .3
            path = bezier(a, mid, c, self.pick(7, 4, 2))
            self.tube(path, (fat, fat * .72, fat * .38), layer, tint, n, (.80, dark), thick=thick)
            if self.detail == 0:
                q = radius if np.ndim(radius) else (radius,) * 3
                for j in range(twigs):
                    t = r.uniform(.45, .95)
                    s = path[int(t * (len(path) - 1))]
                    d = unit(r.normal(size=3) + (0, 0, .5))
                    e = c + d * np.asarray(q) * .86
                    self.tube(bezier(s, (s + e) / 2 + r.normal(0, .08, 3) * far, e, 4), (fat * .34, fat * .12), layer, tint, 4, (dark, dark), thick=thick)

    # Results ----------------------------------------------------------------------------------------------------------------------------------

    @property
    def points(self):
        return np.concatenate([b[0] for b in self.blocks]) if self.blocks else np.zeros((0, 3))

    @property
    def faces(self):
        return np.concatenate([b[6] for b in self.blocks]) if self.blocks else np.zeros((0, 3), int)

    uvs = bones = weights = tints = ()

    def arrays(self, crease=0):
        cat = lambda i: np.concatenate([b[i] for b in self.blocks])
        points, index = cat(0), cat(6)
        a, b, c = points[index[:, 0]], points[index[:, 1]], points[index[:, 2]]
        index = index[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-7]
        n, snow = len(points), np.clip(cat(7), 0, 1)
        m = {"points": points, "normals": cat(1), "uvs": cat(2), "bones": np.round(cat(5) * 255), "weights": np.column_stack((1 - snow, snow, np.full(n, self.cling), np.zeros(n))), "tints": cat(3), "slots": np.zeros(n, int), "cells": np.zeros(n, int), "index": index}
        m["tangents"] = tangents(m)
        self.light = np.clip(cat(4), .1, 1)
        return m
