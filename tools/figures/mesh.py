"""Builds meshes of people, animals and equipment out of rings, strips and lathes.

A Part collects corners with their place on the sheet, colour slot and bones. Everything is given in the rest pose.
"""
import math

import numpy as np

from rig import frame, place, turn, unit, vec

# Rows of the sheet: name -> (first pixel, height). They repeat sideways.
SHEET = 4096
STRIPS = {}
_at = 0
for _name, _height in (("skin", 160), ("linen", 224), ("wool", 224), ("leather", 160), ("quilt", 96), ("bronze", 128), ("iron", 128), ("mail", 128),
                       ("scales", 128), ("lamellar", 96), ("fur", 128), ("wood", 96), ("hair", 128), ("wicker", 96), ("hide", 96), ("feather", 64)):
    STRIPS[_name] = (_at, _height)
    _at += _height
BORDERS = ("meander", "waves", "zigzag", "stripes", "dots", "triangles", "diamonds", "laurel", "greek_key_fine", "chevrons", "clouds", "lotus")
for _name in BORDERS:
    STRIPS["border_" + _name] = (_at, 32)
    _at += 32
PATTERNS = ("check", "tartan", "stripe", "squares", "persian", "wave_cloth")
for _name in PATTERNS:
    STRIPS[_name] = (_at, 96)
    _at += 96
assert _at <= 3072, _at
NUMBER = {name: i for i, name in enumerate(STRIPS)}
CELL = 256          # square pictures below: faces, emblems of shields and other single motifs
CELLS_FROM = 3072   # four rows of 16, plus what is in the second sheet
PIXELS = 460.0      # per unit of length

SLOTS = ("fixed", "main", "second", "third", "skin", "hair", "metal", "player")
SLOT = {name: i for i, name in enumerate(SLOTS)}


class Part:
    def __init__(self, detail=0):
        self.detail = detail
        self.points, self.uvs, self.tints, self.slots, self.bones, self.weights, self.cells = [], [], [], [], [], [], []
        self.faces = []
        self.smooth = []        # group of a corner; equal places with equal groups share their normal
        self.group = 0
        self.slot = "fixed"
        self.tint = (1.0, 1.0, 1.0)
        self.bind = [(0, 1.0)]
        self.flutter = 0.0

    # State ---------------------------------------------------------------------------------------------------------

    def use(self, slot=None, tint=None, bone=None):
        if slot is not None:
            self.slot = slot
            self.tint = (1.0, 1.0, 1.0)
        if tint is not None:
            self.tint = tint
        if bone is not None:
            self.bind = bone if isinstance(bone, list) else [(bone, 1.0)]
        return self

    def segments(self, fine, middle=None, coarse=None):
        return (fine, middle or max(3, fine * 3 // 5), coarse or max(3, fine * 3 // 10))[self.detail]

    # Corners -------------------------------------------------------------------------------------------------------

    def corner(self, p, uv, bind=None, tint=None, cell=0):
        self.points.append(np.asarray(p, float))
        self.uvs.append(uv if len(uv) == 3 else (*uv, 255))         # the third number is the strip, 255 for pictures
        t = tint if tint is not None else self.tint
        self.tints.append(t)
        self.slots.append(SLOT[self.slot])
        bind = bind or self.bind
        total = sum(w for _, w in bind) or 1.0
        best = sorted(bind, key=lambda b: -b[1])[:4]
        best = [(b, w / total) for b, w in best] + [(0, 0.0)] * (4 - len(best))
        self.bones.append([b for b, _ in best])
        self.weights.append([w for _, w in best])
        self.cells.append(cell)
        self.smooth.append(self.group)
        return len(self.points) - 1

    def face(self, *corners):
        self.faces.append(corners)

    @staticmethod
    def strip(name, u, v):
        """Place on the sheet: u in units of length, v from 0 to 1 across the strip."""
        first, height = STRIPS[name]
        inset = 3.0
        return (u * PIXELS / SHEET, (first + inset + (height - 2 * inset) * min(max(v, 0.0), 1.0)) / SHEET, NUMBER[name])

    # Shapes --------------------------------------------------------------------------------------------------------

    def rows(self, rows, uvs, binds=None, tints=None, closed=False, flip=False, cell=0):
        """A grid of corners; `closed` joins the last column with the first (which then has to be given twice)."""
        ids = []
        for i, row in enumerate(rows):
            ids.append([self.corner(p, uvs[i][j], binds[i][j] if binds else None, tints[i][j] if tints else None, cell) for j, p in enumerate(row)])
        for a, b in zip(ids, ids[1:]):
            for j in range(len(a) - 1):
                quad = (a[j], a[j + 1], b[j + 1], b[j])
                self.face(*(quad[::-1] if flip else quad))
        self.group += 1
        return ids

    def tube(self, matrix, rings, strip, segments=12, bind=None, v=(0.0, 1.0), around=None, power=2.0, start=0.0, sweep=2 * math.pi, shape=None, cap=(False, False), tints=None, u0=0.0, inside=False):
        """Rings along the z axis of `matrix`: (z, rx, ry[, dx, dy]). `bind(z, angle, point)` gives the bones.
        `shape(k, angle)` multiplies the radius: k is the number of the ring."""
        full = abs(sweep - 2 * math.pi) < 1e-6
        n = segments
        lengths = [0.0]
        for a, b in zip(rings, rings[1:]):
            lengths.append(lengths[-1] + math.hypot(b[0] - a[0], (b[1] - a[1]) * 0.7))
        whole = lengths[-1] or 1.0
        girth = 2 * math.pi * max((r[1] + r[2]) / 2 for r in rings) * sweep / (2 * math.pi)
        if around is not None:
            girth = around
        elif full:
            girth = max(1, round(girth * PIXELS / 512)) * 512 / PIXELS
        rows, uvs, binds, colours = [], [], [], []
        for k, ring in enumerate(rings):
            z, rx, ry = ring[:3]
            dx, dy = ring[3:5] if len(ring) > 4 else (0.0, 0.0)
            row, uv, bd, tn = [], [], [], []
            for j in range(n + 1):
                a = start + sweep * j / n
                c, s = math.cos(a), math.sin(a)
                m = 1.0 if power == 2.0 else (abs(c) ** power + abs(s) ** power) ** (-1.0 / power)
                if shape:
                    m *= shape(k, a)
                local = np.array((dx + rx * m * c, dy + ry * m * s, z, 1.0))
                p = (matrix @ local)[:3]
                row.append(p)
                uv.append(self.strip(strip, u0 + girth * j / n, v[0] + (v[1] - v[0]) * lengths[k] / whole))
                bd.append(bind(z, a, p) if bind else self.bind)
                tn.append(tints(k, a) if tints else self.tint)
            rows.append(row)
            uvs.append(uv)
            binds.append(bd)
            colours.append(tn)
        ids = self.rows(rows, uvs, binds, colours, flip=inside)
        for end, on in enumerate(cap):
            if on:
                k = -1 if end else 0
                self.cap([rows[k][j] for j in range(n)], strip, [binds[k][j] for j in range(n)], bool(end) != inside)
        return ids

    def chain(self, pieces, strip, segments=12, v=(0.0, 1.0), power=2.0, shape=None, tints=None, cap=(False, False), inside=False):
        """One tube through several bones: `pieces` are (matrix, rings, bind); every ring is (z, rx, ry[, dx, dy])."""
        rows, binds, walked, number = [], [], [0.0], 0
        rings = [(m, r, b) for m, group, b in pieces for r in group]
        for k, (m, ring, bind) in enumerate(rings):
            z, rx, ry = ring[:3]
            dx, dy = ring[3:5] if len(ring) > 4 else (0.0, 0.0)
            row, bd = [], []
            for j in range(segments + 1):
                a = 2 * math.pi * j / segments
                c, s = math.cos(a), math.sin(a)
                f = 1.0 if power == 2.0 else (abs(c) ** power + abs(s) ** power) ** (-1.0 / power)
                f *= shape(k / (len(rings) - 1), a) if shape else 1.0
                p = (m @ np.array((dx + rx * f * c, dy + ry * f * s, z, 1.0)))[:3]
                row.append(p)
                bd.append(bind(z, a, p) if callable(bind) else bind)
            if rows:
                middle = lambda r: sum(r[:-1]) / segments
                walked.append(walked[-1] + max(float(np.linalg.norm(middle(row) - middle(rows[-1]))), abs(rx - rings[k - 1][1][1]) * 0.8))
            rows.append(row)
            binds.append(bd)
        girth = max(1, round(2 * math.pi * max(r[1][1] for r in rings) * PIXELS / 512)) * 512 / PIXELS
        uvs = [[self.strip(strip, girth * j / segments, v[0] + (v[1] - v[0]) * w / walked[-1]) for j in range(segments + 1)] for w in walked]
        self.rows(rows, uvs, binds, tints, flip=inside)
        for end, on in enumerate(cap):
            if on:
                self.cap(rows[-end][:-1], strip, binds[-end][:-1], bool(end) != inside)

    def cap(self, outline, strip, binds, up, tint=None, bulge=0.0):
        """Close an outline with a fan."""
        centre = sum(outline) / len(outline)
        if bulge:
            normal = unit(np.cross(outline[1] - outline[0], outline[len(outline) // 2] - outline[0]))
            centre = centre + normal * bulge * (1 if up else -1)
        middle = self.corner(centre, self.strip(strip, 0.1, 0.5), binds[0], tint)
        ids = []
        for i, p in enumerate(outline):
            a = 2 * math.pi * i / len(outline)
            r = float(np.linalg.norm(p - centre))
            ids.append(self.corner(p, self.strip(strip, 0.1 + r * math.cos(a), 0.5 + 0.45 * math.sin(a) * min(r * PIXELS / STRIPS[strip][1], 1.0)), binds[i], tint))
        for a, b in zip(ids, ids[1:] + ids[:1]):
            self.face(*((middle, a, b) if up else (middle, b, a)))
        self.group += 1

    def box(self, matrix, size, strip, bind=None, bevel=0.0, taper=1.0):
        """A box around the origin of `matrix`, the z extent starting at 0. Edges are bevelled for close views."""
        x, y, z = size[0] / 2, size[1] / 2, size[2]
        b = min(bevel, x * 0.9, y * 0.9) if self.detail == 0 else 0.0
        if b:
            ring = [(x - b, -y), (x, -y + b), (x, y - b), (x - b, y), (-x + b, y), (-x, y - b), (-x, -y + b), (-x + b, -y)]
        else:
            ring = [(x, -y), (x, y), (-x, y), (-x, -y)]
        levels = [(0.0, 1.0), (z, taper)] if not b else [(0.0, 1 - b / max(x, y)), (b, 1.0), (z - b, taper), (z, taper * (1 - b / max(x, y)))]
        loops = [[(matrix @ np.array((px * s, py * s, h, 1.0)))[:3] for px, py in ring] for h, s in levels]
        for low, high in zip(loops, loops[1:]):
            for i in range(len(ring)):
                j = (i + 1) % len(ring)
                w = float(np.linalg.norm(low[j] - low[i]))
                h = float(np.linalg.norm(high[i] - low[i]))
                share = min(h * PIXELS / STRIPS[strip][1], 1.0)
                ids = [self.corner(p, self.strip(strip, u, v), bind) for p, u, v in ((low[i], 0, share), (low[j], w, share), (high[j], w, 0), (high[i], 0, 0))]
                self.face(*ids)
                self.group += 1
        for loop, up in ((loops[0], False), (loops[-1], True)):
            self.cap(loop, strip, [bind or self.bind] * len(loop), up)

    def rod(self, a, b, r0, r1=None, strip="wood", segments=8, bind=None, caps=True, v=(0.0, 1.0)):
        """A straight round stick between two points."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        length = float(np.linalg.norm(b - a))
        r1 = r0 if r1 is None else r1
        m = place(frame(b - a, vec(0, 1, 0.01)), a)
        self.tube(m, [(0, r0, r0), (length, r1, r1)], strip, segments, (lambda *_: bind) if bind else None, v, cap=(caps, caps))

    def sweep(self, path, radius, strip="wood", segments=6, bind=None, up=vec(0, 1, 0.01), flat=1.0, v=(0.0, 1.0), closed=False, caps=True):
        """A bent rod: `radius` is a number or one per point; `flat` squeezes it along its second axis."""
        path = [np.asarray(p, float) for p in path]
        n = len(path)
        radii = radius if hasattr(radius, "__len__") else [radius] * n
        rows, uvs, binds, walked = [], [], [], 0.0
        for i, p in enumerate(path):
            before, after = path[(i - 1) % n if closed else max(i - 1, 0)], path[(i + 1) % n if closed else min(i + 1, n - 1)]
            axis = frame(after - before, up)
            if i:
                walked += float(np.linalg.norm(p - path[i - 1]))
            row, uv = [], []
            for j in range(segments + 1):
                a = 2 * math.pi * j / segments
                row.append(p + axis[:, 0] * math.cos(a) * radii[i] + axis[:, 1] * math.sin(a) * radii[i] * flat)
                uv.append(self.strip(strip, walked, v[0] + (v[1] - v[0]) * j / segments))
            rows.append(row)
            uvs.append(uv)
            binds.append([bind(i / max(n - 1, 1)) if callable(bind) else (bind or self.bind)] * (segments + 1))
        self.rows(rows, uvs, binds)
        if caps and not closed:
            self.cap(rows[0][:-1], strip, binds[0][:-1], False)
            self.cap(rows[-1][:-1], strip, binds[-1][:-1], True)

    def sheet(self, grid, strip, binds, both=True, thickness=0.0, v=(0.0, 1.0), tints=None, u0=0.0):
        """Cloth as a grid of points, rows from top to bottom. Both sides are visible."""
        uvs = []
        rows, columns = len(grid), len(grid[0])
        widths = [0.0]
        middle = grid[rows // 2]
        for a, b in zip(middle, middle[1:]):
            widths.append(widths[-1] + float(np.linalg.norm(np.asarray(b) - np.asarray(a))))
        for i in range(rows):
            uvs.append([self.strip(strip, u0 + widths[j], v[0] + (v[1] - v[0]) * i / (rows - 1)) for j in range(columns)])
        self.rows(grid, uvs, binds, tints, flip=thickness < 0)
        if both:
            back = [[np.asarray(p, float) for p in row] for row in grid]
            if thickness:
                for i in range(rows):
                    for j in range(columns):
                        a = grid[min(i + 1, rows - 1)][j] - grid[max(i - 1, 0)][j]
                        b = grid[i][min(j + 1, columns - 1)] - grid[i][max(j - 1, 0)]
                        back[i][j] = back[i][j] + unit(np.cross(a, b)) * thickness
            self.rows(back, uvs, binds, tints, flip=thickness >= 0)

    def disc(self, matrix, outline, cell, bulge, back_strip="wood", bind=None, rim=0.0, rim_strip="bronze", thickness=0.05, rings=4, flat_centre=0.0, rim_slot=None):
        """A shield: `outline(angle)` gives the half sizes (x, z); the front (-y) shows a picture of the sheet.
        `bulge(r)` is how far the front stands out, with r from 0 in the middle to 1."""
        n = self.segments(28, 16, 8)
        levels = [i / rings for i in range(rings + 1)] if self.detail == 0 else ([0, 0.55, 1.0] if self.detail == 1 else [0, 1.0])
        points = lambda r, side: [(matrix @ np.append(np.array((outline(2 * math.pi * j / n)[0] * r, -bulge(r) + side, outline(2 * math.pi * j / n)[1] * r)), 1))[:3] for j in range(n + 1)]
        most = max(max(abs(outline(2 * math.pi * j / n)[0]), abs(outline(2 * math.pi * j / n)[1])) for j in range(n))
        slot, tint = self.slot, self.tint
        front = [points(r, 0.0) for r in levels]
        pic = [[(0.5 + 0.48 * outline(2 * math.pi * j / n)[0] * r / most, 0.5 - 0.48 * outline(2 * math.pi * j / n)[1] * r / most) for j in range(n + 1)] for r in levels]
        self.rows(front, pic, flip=True, cell=cell)
        self.use("fixed", (0.75, 0.7, 0.62))
        back = [points(r, thickness) for r in levels]
        size = most * 2
        backs = [[self.strip(back_strip, size * (0.5 + 0.5 * outline(2 * math.pi * j / n)[0] * r / most), 0.5 - 0.5 * outline(2 * math.pi * j / n)[1] * r / most) for j in range(n + 1)] for r in levels]
        self.rows(back, backs)
        if rim:
            self.use(rim_slot or "metal")
            edge = [(points(1.0, thickness / 2)[j]) for j in range(n)]
            self.sweep(edge + [edge[0]], rim, rim_strip, self.segments(6, 4, 3), up=matrix[:3, 1], caps=False)
        self.use(slot, tint)

    # Result --------------------------------------------------------------------------------------------------------

    def arrays(self, crease=48.0):
        """Triangles with smooth normals; corners are welded where the surface goes on smoothly."""
        points = np.array(self.points)
        tris = np.array([(f[0], f[i], f[i + 1]) for f in self.faces for i in range(1, len(f) - 1)], dtype=np.int64)
        a, b, c = points[tris[:, 0]], points[tris[:, 1]], points[tris[:, 2]]
        cross = np.cross(b - a, c - a)
        area = np.linalg.norm(cross, axis=1)
        keep = area > 1e-9
        tris, cross, area = tris[keep], cross[keep], area[keep]
        flat = cross / area[:, None]
        # Everything at the same place belongs together if the angle between the faces is small.
        place_of = np.unique(np.round(points * 2000).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
        at, of = place_of[tris].ravel(), np.repeat(np.arange(len(tris)), 3)
        order = np.argsort(at, kind="stable")
        count = np.bincount(at)
        first = np.cumsum(count) - count
        size = count[at]
        one = np.repeat(np.arange(len(at)), size)
        other = of[order[first[at[one]] + np.arange(len(one)) - np.repeat(np.cumsum(size) - size, size)]]
        near = (np.einsum("ij,ij->i", flat[of[one]], flat[other]) > math.cos(math.radians(crease))) | (of[one] == other)
        one, other = one[near], other[near]
        n = np.column_stack([np.bincount(one, cross[other, k], len(at)) for k in range(3)])
        long = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.where(long > 1e-9, n / np.maximum(long, 1e-9), np.array((0.0, 0.0, 1.0)))
        _, seen, back = np.unique(np.column_stack((tris.ravel(), np.round(n * 40).astype(np.int64))), axis=0, return_index=True, return_inverse=True)
        rank = np.empty(len(seen), dtype=np.int64)          # in the order in which the triangles need them
        rank[np.argsort(seen)] = np.arange(len(seen))
        index, seen = rank[back.reshape(-1)], np.sort(seen)
        source, normals = tris.ravel()[seen], n[seen]
        result = {
            "points": points[source], "normals": normals, "uvs": np.array(self.uvs, dtype=float)[source],
            "bones": np.array(self.bones)[source], "weights": np.array(self.weights)[source], "tints": np.array(self.tints, dtype=float)[source],
            "slots": np.array(self.slots)[source], "cells": np.array(self.cells)[source], "index": np.array(index, dtype=np.int64).reshape(-1, 3),
        }
        result["tangents"] = tangents(result)
        return result


def tangents(m):
    p, uv, tri = m["points"], m["uvs"], m["index"]
    a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
    ua, ub, uc = uv[tri[:, 0]], uv[tri[:, 1]], uv[tri[:, 2]]
    e1, e2, d1, d2 = b - a, c - a, ub - ua, uc - ua
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    t = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]
    s = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
    weight = np.linalg.norm(np.cross(e1, e2), axis=1)[:, None]
    unit_rows = lambda v: v / np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None]
    t, s = unit_rows(t) * weight, unit_rows(s) * weight
    tan, bit = np.zeros_like(p), np.zeros_like(p)
    for i in range(3):
        np.add.at(tan, tri[:, i], t)
        np.add.at(bit, tri[:, i], s)
    n = m["normals"]
    tan = tan - n * (tan * n).sum(axis=1)[:, None]
    bad = np.linalg.norm(tan, axis=1) < 1e-9
    tan[bad] = np.cross(n[bad], np.array((0.3, 0.5, 0.8)))
    tan = unit_rows(tan)
    side = np.where((np.cross(n, tan) * bit).sum(axis=1) < 0, -1.0, 1.0)
    return np.column_stack((tan, side))
