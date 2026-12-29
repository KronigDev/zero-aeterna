"""Lets animals grow inside Blender: the clay of shapes.py becomes one skin, which is unwrapped and painted.

    blender -b --python beast_build.py -- grow <folder> <name> ...      makes <folder>/<name>.npz
    blender -b --python beast_build.py -- join <folder> <pack> <sheet without ending>
    blender -b --python beast_build.py -- show <picture.png> <folder> <name> [<clip> <share> ...]
    blender -b --python beast_build.py -- look <picture.png> <folder> <actor or kind> ...      finished animals with their gear from near
"""
import math
import os
import sys

import bpy
import numpy as np
import openvdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beasts  # noqa: E402
import coats  # noqa: E402
from beasts import BONE, BONES, KINDS, UNITS  # noqa: E402
from mesh import tangents  # noqa: E402
from sculpt import Field  # noqa: E402
import shapes  # noqa: E402

SECOND = 254        # corners with this number have their place on the sheet of the animals
BALLS = 253         # these on the picture of all eyes, which gets its place on the same sheet
FACES = {"horse": (6000, 1600, 420), "elephant_african": (6400, 1700, 440), "elephant_asian": (6400, 1700, 440), "giraffe": (5600, 1500, 400), "camel": (5600, 1500, 400), "whale": (3200, 1000, 260), "walrus": (4200, 1200, 320), "fox": (3400, 950, 260), "rabbit": (2200, 700, 200),
         "chicken": (1900, 620, 180), "gull": (1100, 400, 120), "tuna": (900, 340, 110), "shark": (2000, 640, 180), "goat": (4200, 1200, 320), "sheep": (4200, 1200, 320), "gazelle": (4200, 1200, 320), "pig": (4200, 1200, 320), "boar": (4200, 1200, 320), "mastiff": (4400, 1200, 320), "wolfhound": (4400, 1200, 320), "wolf": (4400, 1200, 320)}
FINE = (5400, 1450, 380)
TURNED = np.array((1.0, -1.0, 1.0))     # clay is formed looking to +y, figures look to -y


class Flesh:
    """The balls of an animal and the space around them. All lengths are metres."""

    def __init__(self, b):
        self.b = b
        self.balls = b.balls()
        self.melt = b.melt

    def distance(self, p, ball):
        """Distance to one ball chain and how far along it the nearest place lies."""
        a, c, ra, rc = ball[:4]
        t = np.clip(((p - a) @ (c - a)) / max((c - a) @ (c - a), 1e-12), 0, 1)
        h, w = ra[0] + (rc[0] - ra[0]) * t, ra[1] + (rc[1] - ra[1]) * t
        d = p - (a + t[..., None] * (c - a))
        k = h / w
        # Flattened sideways; the length is put right roughly, so that melting works alike on all sides.
        long = np.sqrt((d[..., 0] * k) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)
        true = np.sqrt((d ** 2).sum(axis=-1))
        return (long - h) * np.where(long > 1e-9, np.minimum(true / np.maximum(long, 1e-9), 1.0), 1.0), t

    def field(self):
        """The clay on grids: one for everything, finer ones around the head and the feet."""
        c = self.clay = shapes.clay_of(self.b.name)
        solid = [o for o in c.ops if o[4] != "plane"]
        low, high = np.min([o[1] for o in solid], axis=0), np.max([o[2] for o in solid], axis=0)
        v = float(np.prod(high - low) / 8.5e6) ** (1 / 3)
        self.b.voxel = v
        reach = self.reach = 7 * v
        low, high = low - reach, high + reach
        if self.b.legs and self.b.legs[0] in ("fr", "hr") and self.b.name not in ("walrus",):
            foot = max(self.b.hoof[1] * 2.1, .02)
            c.boxes.append((np.array((low[0], low[1], -2 * v)), np.array((high[0], high[1], foot)), 1.7))
        self.grids = [Field(c, v, low, high, reach)]
        for lo, hi, times in c.boxes:
            self.grids.append(Field(c, v / times, np.maximum(lo, low), np.minimum(hi, high), reach))
        if self.b.lump:             # wool
            for g in self.grids:
                near = np.argwhere(np.abs(g.values) < 5 * v)
                q = g.low + near * g.v
                curls = coats.noise(q, self.b.lump_size, 11) * .60 + coats.noise(q, self.b.lump_size * .5, 12) * .40
                g.values[tuple(near.T)] -= ((curls - .30) * self.b.lump * 2 * self.woolly(q)).astype(np.float32)
        self.low = self.grids[0].low
        return self.grids[0].values

    def woolly(self, q):
        b = self.b
        return coats.smooth(.40, .54, q[:, 2] / b.joints["body"][2]) * (1 - coats.smooth(b.neck[-1][0] - .035, b.neck[-1][0] + .035, q[:, 1] - .35 * (b.neck[-1][1] - q[:, 2])))

    def _each(self, p, what):
        """Asks the finest grid around every place."""
        out, left = None, np.ones(len(p), bool)
        for g in [*self.grids[:0:-1], self.grids[0]]:
            own = left & (g.inside(p) if g is not self.grids[0] else True)
            if own.any():
                value = what(g, p[own])
                if out is None:
                    out = np.zeros((len(p), *value.shape[1:]))
                out[own] = value
                left &= ~own
        return out

    def sample(self, p):
        return self._each(np.asarray(p, float) * TURNED, lambda g, q: g.sample(q))

    def normal(self, p, wide=1.3):
        """`wide`: how far around a place the slope is measured, in cells."""
        def slope(g, q):
            e = g.v * wide
            return np.column_stack([g.sample(q + d) - g.sample(q - d) for d in np.eye(3) * e])
        n = self._each(np.asarray(p, float) * TURNED, slope) * TURNED
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]

    def onto(self, p, times=3):
        for _ in range(times):
            p = p - self.normal(p) * self.sample(p)[:, None]
        return p

    def weights(self, p, soft=1.0):
        """Share of every bone at these places."""
        out = np.zeros((len(p), len(BONES)))
        k = self.melt * soft
        nearest = np.min([self.distance(p, ball)[0] for ball in self.balls], axis=0)
        for ball in self.balls:
            d, t = self.distance(p, ball)
            w = np.exp(np.clip(-(d - nearest) / k, -30, 0))
            t = t * t * (3 - 2 * t)
            for bones, share in ((ball[4], 1 - t), (ball[5], t)):
                for name, part in bones:
                    out[:, BONE[name]] += w * share * part
        return out / out.sum(axis=1, keepdims=True)


def to_object(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def reduced(obj, triangles, name, keep=None):
    """A copy with fewer triangles; where `keep` is high, more of them stay."""
    count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = name
    bpy.context.scene.collection.objects.link(copy)
    m = copy.modifiers.new("less", "DECIMATE")
    m.ratio = min(triangles / count, 1.0)
    m.use_collapse_triangulate = True
    if keep is not None:
        group = copy.vertex_groups.new(name="keep")
        for level in np.unique(keep):
            group.add(np.nonzero(keep == level)[0].tolist(), 1.0 - .72 * float(level), "REPLACE")
        m.vertex_group = "keep"
        m.vertex_group_factor = 1.0
    bpy.context.view_layer.objects.active = copy
    bpy.ops.object.modifier_apply(modifier=m.name)
    return copy


def read(obj):
    """Corners (place and place on the picture) and triangles."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    loops = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get("loops", loops)
    vertex = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", vertex)
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    points = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", points)
    points, uv = points.reshape(-1, 3).astype(float), uv.reshape(-1, 2).astype(float)
    keys, corner, index = {}, [], []
    for l in loops:
        key = (int(vertex[l]), round(uv[l, 0] * 16384), round(uv[l, 1] * 16384))
        if key not in keys:
            keys[key] = len(corner)
            corner.append((vertex[l], uv[l, 0], uv[l, 1]))
        index.append(keys[key])
    corner = np.array(corner)
    return points[corner[:, 0].astype(int)], corner[:, 1:3], np.array(index).reshape(-1, 3)


def texels(points, normals, uv, index, size):
    """For every pixel of the picture the place on the skin; -1 where there is none."""
    owner = np.full((size, size), -1, np.int32)
    place = np.zeros((size, size, 3), np.float32)
    way = np.zeros((size, size, 3), np.float32)
    q = np.column_stack((uv[:, 0], 1 - uv[:, 1])) * size - 0.5
    for pass_ in (1, 0):                    # first a little over the edges, then exactly
        for t, tri in enumerate(index):
            a, b, c = q[tri]
            low, high = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - pass_ * 2, np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1 + pass_ * 2
            low, high = np.maximum(low, 0), np.minimum(high, size)
            if (high <= low).any():
                continue
            x, y = np.meshgrid(np.arange(low[0], high[0]), np.arange(low[1], high[1]))
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-9:
                continue
            u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det
            v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
            edge = -0.001
            if pass_:
                reach = 2.0 / max(math.sqrt(abs(det)), 1e-6)
                inside = (u > -reach) & (v > -reach) & (u + v < 1 + reach)
                u, v = np.clip(u, 0, 1), np.clip(v, 0, 1)
                more = np.maximum(u + v, 1)
                u, v = u / more, v / more
                inside &= owner[low[1]:high[1], low[0]:high[0]] < 0
            else:
                inside = (u >= edge) & (v >= edge) & (u + v <= 1 - edge)
            if not inside.any():
                continue
            yy, xx = y[inside], x[inside]
            w = np.column_stack((1 - u[inside] - v[inside], u[inside], v[inside]))
            place[yy, xx] = w @ points[tri]
            way[yy, xx] = w @ normals[tri]
            owner[yy, xx] = t
    return owner, place, way


def islands(obj, times):
    """Makes the pieces of the unwrapped skin larger where `times` of their corners is higher."""
    mesh = obj.data
    n = len(mesh.loops)
    vertex = np.empty(n, np.int32)
    mesh.loops.foreach_get("vertex_index", vertex)
    uv = np.empty(n * 2, np.float32)
    layer = mesh.uv_layers.active.data
    layer.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    start, total = np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_start", start)
    mesh.polygons.foreach_get("loop_total", total)
    key = np.unique(np.column_stack((vertex, np.round(uv * 8192).astype(np.int64))), axis=0, return_inverse=True)[1].reshape(-1)
    parent = np.arange(key.max() + 1)
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for s, k in zip(start, total):
        a = root(key[s])
        for i in range(1, k):
            parent[root(key[s + i])] = a
    of = np.array([root(i) for i in range(len(parent))])[key]
    for i in np.unique(of):
        own = of == i
        middle = uv[own].mean(axis=0)
        uv[own] = middle + (uv[own] - middle) * float(np.mean(times[vertex[own]]))
    layer.foreach_set("uv", uv.ravel())


def grow(name, folder):
    b = KINDS[name]
    f = Flesh(b)
    grid = openvdb.FloatGrid(f.reach if hasattr(f, "reach") else 1.0)
    grid.copyFromArray(np.clip(f.field(), -f.reach, f.reach))
    points, quads = grid.convertToQuads(0.0)[:2]
    points = f.onto((f.low + np.asarray(points, float) * b.voxel) * TURNED)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dense = to_object(name, points, np.asarray(quads))
    faces = FACES.get(name, FINE)
    w = f.weights(points)
    near = lambda *names: np.clip(sum(w[:, BONE[n]] for n in names), 0, 1)
    head = near("head", "jaw")
    feet = near(*(f"{leg}_hoof" for leg in b.legs)) if b.legs else head * 0
    keep = np.round(np.maximum(head, feet * .55) * 10) / 10
    fine = reduced(dense, faces[0], name + "_0", keep)
    bpy.ops.object.select_all(action="DESELECT")
    fine.select_set(True)
    bpy.context.view_layer.objects.active = fine
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004, area_weight=0.4, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    places = np.empty(len(fine.data.vertices) * 3, np.float32)
    fine.data.vertices.foreach_get("co", places)
    w = f.weights(places.reshape(-1, 3).astype(float))
    islands(fine, 1 + .85 * (w[:, BONE["head"]] + w[:, BONE["jaw"]]))
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    out = {}
    for level, obj in enumerate((fine, *(reduced(fine, n, f"{name}_{i + 1}") for i, n in enumerate(faces[1:])))):
        p, uv, index = read(obj)
        n = f.normal(p, 2.6)
        # The triangles have to look outwards.
        a, c, d = (p[index[:, i]] for i in range(3))
        if (np.cross(c - a, d - a) * n[index[:, 0]]).sum(axis=1).mean() < 0:
            index = index[:, ::-1]
        w = f.weights(p)
        best = np.argsort(-w, axis=1)[:, :4]
        share = np.take_along_axis(w, best, axis=1)
        out[f"{level}|points"], out[f"{level}|normals"], out[f"{level}|uv"], out[f"{level}|index"] = p * UNITS * b.size, n, uv, index
        out[f"{level}|bones"], out[f"{level}|weights"] = best, share / share.sum(axis=1, keepdims=True)
    # The picture.
    size = b.cell
    p, n, uv = out["0|points"] / (UNITS * b.size), out["0|normals"], out["0|uv"]
    index = out["0|index"]
    owner, place, way = texels(p, n, uv, index, size)
    used = owner >= 0
    # Pull the places onto the round skin, the triangles are flat.
    q = f.onto(place[used].astype(float), 2)
    true = f.normal(q)
    near = f.weights(q, 0.6)
    skin = coats.Skin(b, q, true, lambda bone: near[:, BONE[bone]])
    skin.line = f.clay.line
    skin.eyes_at, skin.marks = f.clay.eyes, f.clay.marks
    area = np.linalg.norm(np.cross(p[index[:, 1]] - p[index[:, 0]], p[index[:, 2]] - p[index[:, 0]]), axis=1).sum() / 2
    skin.texel = math.sqrt(area / used.sum())
    skin.hollow = np.clip(sum(k * np.clip(f.sample(q + true * r) / r, 0, 1) for r, k in ((f.reach * .28, .45), (f.reach * .75, .55))), 0, 1)
    coats.COATS[b.coat](skin)
    skin.colour *= (.50 + .50 * coats.smooth(.30, .98, skin.hollow))[:, None]
    colour = np.zeros((size, size, 4), np.float32)
    # Around the painted parts lies their average, for the coarse levels and distant views.
    colour[..., :3] = np.clip(skin.colour, 0, 1).mean(axis=0)
    colour[..., 3] = skin.tinted.mean()
    colour[used, :3], colour[used, 3] = np.clip(skin.colour, 0, 1), np.clip(skin.tinted, 0, 1)
    height, rough = np.zeros((size, size), np.float32), np.full((size, size), .8, np.float32)
    height[used], rough[used] = skin.height, skin.rough
    same = lambda axis: (np.roll(used, 1, axis) & np.roll(used, -1, axis) & (np.abs(np.roll(height, -1, axis) - np.roll(height, 1, axis)) < 3))
    dx = np.where(same(1), np.roll(height, -1, 1) - np.roll(height, 1, 1), 0)[used]
    dy = np.where(same(0), np.roll(height, -1, 0) - np.roll(height, 1, 0), 0)[used]
    # What the clay shows and the triangles do not, seen from their surface.
    m = {"points": p, "normals": n, "uvs": np.column_stack((uv[:, 0], 1 - uv[:, 1], np.zeros(len(uv)))), "index": index}
    tan = tangents(m)
    of = owner[used]
    tri = index[of]
    a, c, d = uv_of(uv, size)[tri[:, 0]], uv_of(uv, size)[tri[:, 1]], uv_of(uv, size)[tri[:, 2]]
    yy, xx = np.nonzero(used)
    det = (c[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (d[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
    det = np.where(np.abs(det) < 1e-9, 1e-9, det)
    u = np.clip(((xx - a[:, 0]) * (d[:, 1] - a[:, 1]) - (d[:, 0] - a[:, 0]) * (yy - a[:, 1])) / det, 0, 1)
    v = np.clip(((c[:, 0] - a[:, 0]) * (yy - a[:, 1]) - (xx - a[:, 0]) * (c[:, 1] - a[:, 1])) / det, 0, 1)
    more = np.maximum(u + v, 1)
    share = np.column_stack((1 - (u + v) / more, u / more, v / more))
    line = lambda values: np.einsum("nk,nki->ni", share, values[tri])
    unit_rows = lambda v_: v_ / np.maximum(np.linalg.norm(v_, axis=1), 1e-9)[:, None]
    up, along = unit_rows(line(n)), line(tan[:, :3])
    along = unit_rows(along - up * (along * up).sum(axis=1)[:, None])
    across = -np.cross(up, along) * np.sign(tan[tri[:, 0], 3])[:, None]
    deep = np.maximum((true * up).sum(axis=1), .30)
    strength = 1.10
    tilt = np.column_stack(((true * along).sum(axis=1) / deep - dx * strength, (true * across).sum(axis=1) / deep + dy * strength, np.ones(len(deep))))
    tilt = unit_rows(tilt)
    normal = np.zeros((size, size, 4), np.float32)
    normal[..., :2], normal[..., 2] = .5, rough
    normal[used, 0], normal[used, 1] = np.clip(tilt[:, 0] * .5 + .5, 0, 1), np.clip(tilt[:, 1] * .5 + .5, 0, 1)
    out["colour"], out["normal"] = np.round(colour * 255).astype(np.uint8), np.round(normal * 255).astype(np.uint8)
    f.place, f.flow_at = np.full((size, size, 3), np.nan, np.float32), np.zeros((size, size, 3), np.float32)
    f.place[used], f.flow_at[used] = q, skin.flow() * TURNED
    f.colours = out["colour"]
    pieces(b, f, out)
    np.savez(os.path.join(folder, name + ".npz"), **out)
    print("GROWN", name, [len(out[f"p|{name}|{i}|i"]) // 3 for i in range(3)], f"{used.mean():.0%} of the picture used, {skin.texel * 1000:.1f} mm", flush=True)


def uv_of(uv, size):
    return np.column_stack((uv[:, 0], 1 - uv[:, 1])) * size - 0.5


def eyeballs(b, f, level, out):
    """Shining almonds between the lids. They lie on the skin as it was simplified, so that it never covers them."""
    from mesh import Part
    s = Part(level).use("fixed", (1, 1, 1), BONE["head"])
    if level == 2:
        return s
    around, rings = (14, 3) if level == 0 else (8, 1)
    k = UNITS * b.size
    p, index = out[f"{level}|points"] / k, out[f"{level}|index"]
    for centre, r, look, along, picture in f.clay.eyes:
        number = shapes.EYES.index(picture)
        for sign in (-1, 1):
            flip = np.array((sign, -1, 1.0))
            c, n, a = centre * flip, look * flip, along * flip
            up = np.cross(n, a)
            if up[2] < 0:
                up = -up
            near = index[np.linalg.norm(p[index].mean(axis=1) - c, axis=1) < r * 9]
            q = np.stack(((p[near] - c) @ a, (p[near] - c) @ up, (p[near] - c) @ n), axis=2) / r        # the skin around, seen from the front
            def high(x, y):
                d1, d2 = q[:, 1, :2] - q[:, 0, :2], q[:, 2, :2] - q[:, 0, :2]
                det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
                det = np.where(np.abs(det) < 1e-9, 1e-9, det)
                o = np.array((x, y)) - q[:, 0, :2]
                u, v = (o[:, 0] * d2[:, 1] - o[:, 1] * d2[:, 0]) / det, (d1[:, 0] * o[:, 1] - d1[:, 1] * o[:, 0]) / det
                hit = (u > -.02) & (v > -.02) & (u + v < 1.02)
                z = (q[:, 0, 2] + u * (q[:, 1, 2] - q[:, 0, 2]) + v * (q[:, 2, 2] - q[:, 0, 2]))[hit]
                z = z[(z > -2) & (z < 2.2)]
                return float(z.max()) if len(z) else 0.0
            turn_, wide = math.radians(shapes.SLANTS.get(picture, 8)), 1.22
            rows, uvs, flat = [], [], []
            for i in range(rings + 1):
                g = i / rings
                row, uv, low = [], [], []
                for w in np.linspace(0, 2 * math.pi, around + 1):
                    x = math.cos(w) * wide * g
                    y = math.sin(w) * (.60 if math.sin(w) > 0 else .56) * g * (1 - .30 * abs(math.cos(w)) ** 3)
                    row.append((x, y))
                    low.append(high(x, y))
                    uv.append(((number % 4 + .5 + .40 * x) / 4, (number // 4 + .5 - .40 * y) / 4, BALLS))
                rows.append(row), uvs.append(uv), flat.append(low)
            top = max(max(v) for v in flat)
            for i, row in enumerate(rows):
                g = i / rings
                for j, (x, y) in enumerate(row):
                    z = max(flat[i][j] + .05, top + .10 - .42 * g * g)
                    row[j] = (c + (a * x + up * y + n * z) * r) * k
            s.rows(rows, uvs, flip=bool(np.dot(np.cross(a, up), n) > 0))
    return s


def merged(a, b):
    """Two sets of corners and triangles in one."""
    out = {k: np.concatenate((a[k], b[k])) for k in a if k != "index"}
    out["index"] = np.concatenate((a["index"], b["index"] + len(a["points"])))
    return out


def pieces(b, flesh, out):
    """Everything that grows out of the skin or lies on it, shaded and ready for the pack."""
    from beast_extras import EXTRAS, Tools
    from export import pack, shade
    import fur
    skin = {}
    for level in range(3):
        n = len(out[f"{level}|points"])
        m = {"points": out[f"{level}|points"], "normals": out[f"{level}|normals"], "uvs": np.column_stack((out[f"{level}|uv"][:, 0], 1 - out[f"{level}|uv"][:, 1], np.full(n, SECOND))), "bones": out[f"{level}|bones"], "weights": out[f"{level}|weights"],
             "tints": np.ones((n, 3)), "slots": np.ones(n, int), "cells": np.zeros(n, int), "index": out[f"{level}|index"]}
        m["tangents"] = tangents(m)
        for more in (eyeballs(b, flesh, level, out), fur.tufts(b, flesh, out, level)):
            if more.faces:
                m = merged(m, more.arrays() if not hasattr(more, "ready") else more.ready())
        skin[level] = m
    done = {}
    tools = Tools(b, flesh)
    for name, make in EXTRAS.get(b.name, {}).items():
        for level in range(3):
            part = make(tools, level)
            if part.faces:          # small things vanish from afar
                done[name, level] = part.arrays()
    empty = pack({**skin[2], **{k: v[:0] for k, v in skin[2].items() if k != "index"}}, np.zeros(0)), np.zeros(0, "<u2")
    worn = [k for k in EXTRAS.get(b.name, {}) if k.split(".")[0] in ("ears", "mane", "tail", "tusks", "horns", "wings")]
    for level, m in skin.items():
        out[f"p|{b.name}|{level}|v"], out[f"p|{b.name}|{level}|i"] = pack(m, shade(m, [done[w, 1] for w in worn if (w, 1) in done])), m["index"].astype("<u2").ravel()
    for name in EXTRAS.get(b.name, {}):
        for level in range(3):
            out[f"p|{b.name}.{name}|{level}|v"], out[f"p|{b.name}.{name}|{level}|i"] = empty
    for (name, level), m in done.items():
        out[f"p|{b.name}.{name}|{level}|v"], out[f"p|{b.name}.{name}|{level}|i"] = pack(m, shade(m, [skin[1]])), m["index"].astype("<u2").ravel()


def moves_of(folder, names):
    """All poses of these animals or teams as numbers of half size."""
    import json
    import beast_moves
    import body
    import rig
    import teams
    from export import matrices
    for name in names:
        if name in KINDS:
            b = KINDS[name]
            rows, table = matrices(beast_moves.CLIPS[name], BONES, b.rest, lambda pose, seat, b=b: b.solve(pose))
            about = {"name": name, "bones": list(BONES)}
        else:
            import engine_teams
            import ship_teams
            team = next(t for t in [*teams.TEAMS, *engine_teams.TEAMS, *ship_teams.TEAMS] if t.name == name)
            of = lambda m: rig.HUMAN if m == "human" else BONES if isinstance(m, str) else m
            rest, starts = [], []
            for m in team.members:
                back = body.REST if m == "human" else KINDS[m].rest if isinstance(m, str) else team.rest_cart
                starts.append(len(rest))
                rest += [np.linalg.inv(back[n]) for n in of(m)]
            rest, rows, table = np.array(rest), [], []
            for clip in team.clips:
                first = len(rows)
                for t in clip.times():
                    flat = [bones[n] for m, bones in zip(team.members, clip.parts(t)) for n in of(m)]
                    rows.append((np.array(flat) @ rest)[:, :3])
                rows.append(rows[first] if clip.loops else rows[-1])
                table.append({"name": clip.name, "row": first, "frames": clip.frames, "fps": clip.frames / clip.seconds, "loops": clip.loops, "hit": clip.hit, "stride": clip.stride})
            about = {"name": name, "bones": team.bones(), "starts": starts}
        rows = np.array(rows).astype("<f2")
        np.savez(os.path.join(folder, f"moves_{name}.npz"), rows=rows, about=json.dumps({**about, "rows": len(rows), "clips": table}))
        print("MOVES", name, rows.shape, flush=True)


def join(folder, target, sheet):
    """All animals in one pack, with their pictures on one sheet and with the movements of riders and teams."""
    import json
    import struct
    import teams
    from people_sheet import write_png
    size, tall = 4096, 8192
    colour, normal = np.zeros((tall, size, 4), np.uint8), np.zeros((tall, size, 4), np.uint8)
    colour[..., :3], normal[..., :3] = 128, (128, 128, 200)
    order = sorted(KINDS, key=lambda n: (-KINDS[n].cell, n))
    taken = np.zeros((tall // 512, size // 512), bool)
    taken[-1, -1] = True
    eyes_at = (size - 512, tall - 512)
    colour[-512:, -512:], normal[-512:, -512:] = coats.eye_pictures(shapes.EYES, 512)
    blob, listed, skeletons, total = [], [], [], 0
    def add(raw):
        nonlocal total
        blob.append(raw)
        total += len(raw)
        return total - len(raw)
    for name in order:
        b, data = KINDS[name], np.load(os.path.join(folder, name + ".npz"))
        c = b.cell
        k = c // 512
        row, column = next((r, q) for r in range(0, len(taken), k) for q in range(0, taken.shape[1], k) if not taken[r:r + k, q:q + k].any())
        taken[row:row + k, column:column + k] = True
        x, y = column * 512, row * 512
        colour[y:y + c, x:x + c], normal[y:y + c, x:x + c] = data["colour"], data["normal"]
        for piece in dict.fromkeys(k.split("|")[1] for k in data.files if k.startswith("p|")):
            levels = []
            for level in range(3):
                v, i = data[f"p|{piece}|{level}|v"].copy(), data[f"p|{piece}|{level}|i"]
                own = v["strip"] == SECOND
                v["uv"][own] = (v["uv"][own] * c + (x, y)) / (size, tall)
                own = v["strip"] == BALLS
                v["uv"][own] = (v["uv"][own] * 512 + eyes_at) / (size, tall)
                v["strip"][own] = SECOND
                levels.append({"vertices": len(v), "at": add(v.tobytes()), "indices": len(i), "index_at": add(i.tobytes() + b"\0" * (len(i) % 2 * 2))})
            listed.append({"name": piece, "levels": levels})
    for name in [*order, *(t.name for t in teams.TEAMS)]:
        data = np.load(os.path.join(folder, f"moves_{name}.npz"))
        about = json.loads(str(data["about"]))
        skeletons.append({**about, "at": add(data["rows"].tobytes() + b"\0" * (data["rows"].nbytes % 4)), "half": True})
    from mesh import CELL, CELLS_FROM, SHEET, SLOTS, STRIPS
    header = json.dumps({"sheet": SHEET, "cells_from": CELLS_FROM, "cell": CELL, "slots": SLOTS, "strips": [{"name": n, "first": f, "height": h} for n, (f, h) in STRIPS.items()], "pieces": listed, "skeletons": skeletons}).encode()
    header += b" " * (-len(header) % 8)
    with open(target, "wb") as f:
        f.write(b"ZAFIGUR1" + struct.pack("<Q", len(header)) + header + b"".join(blob))
    write_png(sheet + "_colour.png", colour.astype(np.float32) / 255)
    write_png(sheet + "_normal.png", normal.astype(np.float32) / 255)
    print("PACK", len(listed), "pieces", total // 1024, "KB", [(s["name"], s["rows"], len(s["bones"])) for s in skeletons[-6:]], flush=True)


def skinned(points, bones, weights, pose, rest):
    m = np.array([pose[n] @ np.linalg.inv(rest[n]) for n in BONES])
    p = np.column_stack((points, np.ones(len(points))))
    out = sum(np.einsum("nij,nj->ni", m[bones[:, k]], p) * weights[:, k:k + 1] for k in range(4))
    return out[:, :3]


def show(path, folder, name, poses):
    from preview import render
    b = KINDS[name]
    data = np.load(os.path.join(folder, name + ".npz"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    size = b.cell
    image = bpy.data.images.new("coat", size, size, alpha=True)
    colour = data["colour"][::-1].astype(np.float32) / 255
    colour[..., 3] = 1
    image.pixels.foreach_set(colour.ravel())
    mat = bpy.data.materials.new("coat")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    mat.node_tree.links.new(tex.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
    length = np.ptp(data["0|points"][:, 1]) * 1.12
    high = data["0|points"][:, 2].max()
    wide = 4
    for i, (pose, level, turn_) in enumerate(poses):
        points = skinned(data[f"{level}|points"], data[f"{level}|bones"], data[f"{level}|weights"], pose, b.rest)
        c, s = math.cos(math.radians(turn_)), math.sin(math.radians(turn_))
        points = np.column_stack((points[:, 0] * c - points[:, 1] * s, points[:, 0] * s + points[:, 1] * c, points[:, 2]))
        obj = to_object(f"o{i}", points + (0, (i % wide) * length, -(i // wide) * high * 1.25), data[f"{level}|index"])
        layer = obj.data.uv_layers.new(name="uv")
        layer.data.foreach_set("uv", data[f"{level}|uv"][data[f"{level}|index"].ravel()].astype(np.float32).ravel())
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.materials.append(mat)
    rows = (len(poses) - 1) // wide + 1
    across = min(len(poses), wide)
    width = max(length * across * 1.02, high * 1.25 * rows * 1.7)
    render(path, centre=(0, (across - 1) * length / 2, high * .55 - (rows - 1) * high * .625), turn=-72, tilt=8, size=width, pixels=(1800, 1050))


def zoo(path, folder, names, turn_=-25.0, wide=5):
    """Many kinds in one picture, all of them about equally large."""
    from preview import render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i, name in enumerate(names):
        b = KINDS[name]
        data = np.load(os.path.join(folder, name + ".npz"))
        size = b.cell
        image = bpy.data.images.new(name, size, size, alpha=True)
        colour = data["colour"][::-1].astype(np.float32) / 255
        colour[..., 3] = 1
        image.pixels.foreach_set(colour.ravel())
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        mat.node_tree.links.new(tex.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
        p = data["0|points"]
        low, high = p.min(axis=0), p.max(axis=0)
        k = 1.0 / max(high[1] - low[1], (high[2] - low[2]) * 1.15)
        p = (p - (low + high) / 2 * (1, 1, 0) - (0, 0, low[2])) * k
        c, s = math.cos(math.radians(turn_)), math.sin(math.radians(turn_))
        p = np.column_stack((p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]))
        obj = to_object(name + "o", p + (0, (i % wide) * 1.08, -(i // wide) * 1.02), data["0|index"])
        obj.data.uv_layers.new(name="uv").data.foreach_set("uv", data["0|uv"][data["0|index"].ravel()].astype(np.float32).ravel())
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.materials.append(mat)
    rows = (len(names) - 1) // wide + 1
    render(path, centre=(0, (wide - 1) * .54, .42 - (rows - 1) * .51), turn=-90, tilt=8, size=max(wide * 1.10, rows * 1.02 * 1.7), pixels=(1900, 1120))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "grow":
        for name in a[2:]:
            grow(name, a[1])
    elif a[0] == "moves":
        moves_of(a[1], a[2:])
    elif a[0] == "join":
        join(*a[1:4])
    elif a[0] == "zoo":
        zoo(a[1], a[2], a[3:])
    elif a[0] == "look":
        from beast_look import look
        look(a[1], a[2], a[3:])
    else:
        path, folder, name = a[1:4]
        b = KINDS[name]
        import beast_moves
        clips = {c.name: c for c in beast_moves.CLIPS[name]}
        poses = [(b.rest, 0, 0), (b.rest, 0, 50), (b.rest, 1, 0), (b.rest, 2, 0)] if len(a) < 5 else []
        for clip, shares in zip(a[4::2], a[5::2]):
            for t in shares.split(","):
                poses.append((b.solve(clips[clip].pose(float(t))), 0, 0))
        show(path, folder, name, poses)
