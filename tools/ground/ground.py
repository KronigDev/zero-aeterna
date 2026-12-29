"""Builds the ground textures from real geometry (blades, leaves, stones, slabs) and renders them from above.

    blender --background --factory-startup --python ground.py -- <output folder> [kind ...]

Every kind covers 16x16 game units and repeats seamlessly. Writes per kind:
<kind>_colour.png (base colour, alpha = height) and <kind>_detail.png (normal x, normal y, roughness, ambient occlusion).
"""
import math
import os
import sys
import time

import bpy
import numpy as np

UNITS = 16.0
MARGIN = 0.75     # geometry beyond the picture, so that the shading fits at the edges
PIXELS = 1024
F = np.float32


# --- noise -------------------------------------------------------------------------------------------------------------

def noise(n, beta, seed, lowest=1.0, stretch=(1, 1)):
    """Tileable 1/f noise with mean 0 and deviation 1."""
    fy, fx = np.fft.fftfreq(n)[:, None] * n * stretch[1], np.fft.rfftfreq(n)[None, :] * n * stretch[0]
    spectrum = np.fft.rfft2(np.random.default_rng(seed).standard_normal((n, n))) / np.maximum(np.hypot(fx, fy), lowest) ** beta
    spectrum[0, 0] = 0
    a = np.fft.irfft2(spectrum, s=(n, n)).astype(F)
    return a / a.std()


def sample(a, xy):
    """Look up a tileable map at positions in game units."""
    n = len(a)
    i = np.floor(xy / UNITS * n).astype(int) % n
    return a[i[:, 1], i[:, 0]]


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return np.asarray(a, F) * (1 - np.asarray(t)[..., None]) + np.asarray(b, F) * np.asarray(t)[..., None]


def cells(n, count, seed, jitter=0.9, warp=None):
    """Tileable cell pattern: distance to the border between cells (in cells) and a random id per cell."""
    rng = np.random.default_rng(seed)
    offset = 0.5 + (rng.random((count, count, 2)) - 0.5) * jitter
    ids = rng.permutation(count * count).reshape(count, count)
    c = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1) + 0.5) / n * count
    if warp is not None:
        c = c + warp
    cell = np.floor(c).astype(int)
    points, distances, numbers = [], [], []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            k = cell + (dx, dy)
            p = k + offset[k[..., 1] % count, k[..., 0] % count]
            points.append(p)
            distances.append(((p - c) ** 2).sum(-1))
            numbers.append(ids[k[..., 1] % count, k[..., 0] % count])
    points, distances, numbers = np.stack(points), np.stack(distances), np.stack(numbers)
    nearest = distances.argmin(0)[None]
    home = np.take_along_axis(points, nearest[..., None], 0)
    border = np.full((n, n), 9.0)
    for p, d in zip(points, distances):
        across = p - home[0]
        length = np.hypot(across[..., 0], across[..., 1])
        valid = length > 1e-6
        edge = np.where(valid, (((home[0] + p) / 2 - c) * across).sum(-1) / np.where(valid, length, 1), 9)
        border = np.minimum(border, edge)
    return border.astype(F), np.take_along_axis(numbers, nearest, 0)[0]


# --- geometry ----------------------------------------------------------------------------------------------------------

class Scene:
    """Collects triangles with a colour and roughness per corner point."""

    def __init__(self):
        self.parts = []

    def add(self, points, faces, colour, rough=0.8, soft=0.0):
        """points (n,3), faces (m,3); soft bends the normals upwards so that thin plants catch the light evenly."""
        n = len(points)
        self.parts.append((points.astype(F), faces.astype(np.int32), np.broadcast_to(np.asarray(colour, F), (n, 3)), np.broadcast_to(np.asarray(rough, F), n), np.full(n, soft, F)))

    def add_wrapped(self, points, faces, colour, rough, soft, per_item):
        """Like add, but items reaching over the edge appear on the opposite side as well."""
        items = points.reshape(-1, per_item, 3)
        tris = faces.reshape(len(items), -1, 3) - (np.arange(len(items)) * per_item)[:, None, None]
        colour, rough = np.broadcast_to(colour, (len(points), 3)).reshape(-1, per_item, 3), np.broadcast_to(rough, len(points)).reshape(-1, per_item)
        low, high = items[..., :2].min(1), items[..., :2].max(1)
        for dx in (-UNITS, 0, UNITS):
            for dy in (-UNITS, 0, UNITS):
                seen = (high[:, 0] + dx > -MARGIN) & (low[:, 0] + dx < UNITS + MARGIN) & (high[:, 1] + dy > -MARGIN) & (low[:, 1] + dy < UNITS + MARGIN)
                if seen.any():
                    p = items[seen] + (dx, dy, 0)
                    f = tris[seen] + (np.arange(len(p)) * per_item)[:, None, None]
                    self.add(p.reshape(-1, 3), f.reshape(-1, 3), colour[seen].reshape(-1, 3), rough[seen].reshape(-1), soft)

    def surface(self, height, colour, rough=0.9):
        """Closed ground from a height map in game units; colour and rough are maps of the same size."""
        n = len(height)
        beyond = math.ceil(MARGIN / UNITS * n)
        i = np.arange(-beyond, n + beyond + 1)
        m = len(i)
        x, y = np.meshgrid(i, i)
        wrap = lambda a: a[y % n, x % n]
        points = np.stack([x * UNITS / n, y * UNITS / n, wrap(height)], -1).reshape(-1, 3)
        a = (np.arange(m - 1)[:, None] * m + np.arange(m - 1)).ravel()
        faces = np.concatenate([np.stack([a, a + 1, a + m + 1], -1), np.stack([a, a + m + 1, a + m], -1)])
        colour = np.broadcast_to(colour, (n, n, 3))
        rough = np.broadcast_to(np.asarray(rough, F), (n, n))
        self.add(points, faces, wrap(colour).reshape(-1, 3), wrap(rough).ravel())

    def build(self):
        offset, points, faces = 0, [], []
        for p, f, *_ in self.parts:
            points.append(p)
            faces.append(f + offset)
            offset += len(p)
        points, faces = np.concatenate(points), np.concatenate(faces)
        mesh = bpy.data.meshes.new("ground")
        mesh.vertices.add(len(points))
        mesh.vertices.foreach_set("co", points.ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set("vertex_index", faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype=np.int32))
        mesh.update(calc_edges=True)
        mesh.shade_smooth()
        colour = np.concatenate([p[2] for p in self.parts])
        mesh.attributes.new("tone", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.clip(colour, 0, 1).ravel())
        rough, soft = (np.concatenate([p[k] for p in self.parts]) for k in (3, 4))
        mesh.attributes.new("look", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([rough, soft, soft], -1).ravel())
        return mesh


def shade(rng, palette, n, spread=0.12):
    """Random colours between the given ones, with varying brightness."""
    palette = np.asarray(palette, F)
    a, b, t = palette[rng.integers(len(palette), size=n)], palette[rng.integers(len(palette), size=n)], rng.random((n, 1))
    return (a * (1 - t) + b * t) * rng.normal(1, spread, (n, 1)).clip(0.6, 1.5)


def scatter(rng, n, density=None):
    """Random places, more of them where the density map (0..1) is high."""
    if density is None:
        return rng.random((n, 2)) * UNITS
    found = np.empty((0, 2))
    while len(found) < n:
        p = rng.random((n * 2, 2)) * UNITS
        found = np.concatenate([found, p[rng.random(n * 2) < sample(density, p)]])
    return found[:n]


def blades(scene, rng, n, length, width, palette, lean=0.7, density=None, base=None, tip=1.35, soft=0.55):
    """Curved blades of grass."""
    root = scatter(rng, n, density)
    angle, size = rng.random(n) * math.tau, length * rng.lognormal(0, 0.28, n)
    # Neighbouring blades lean in similar directions, which gives the lawn its soft waves.
    flow = noise(256, 2.2, int(rng.integers(1 << 30)))
    angle = np.where(rng.random(n) < 0.55, sample(flow, root) * 2.2 + rng.normal(0, 0.5, n), angle)
    bend = lean * rng.uniform(0.35, 1.25, n)
    along, across = np.stack([np.cos(angle), np.sin(angle)], -1), np.stack([-np.sin(angle), np.cos(angle)], -1)
    ground = sample(base, root) if base is not None else np.zeros(n)
    points = np.empty((n, 7, 3), F)
    for k, (t, w) in enumerate([(0, 0.8), (0.4, 1.0), (0.75, 0.65), (1, 0)]):
        reach, rise = size * bend * t ** 1.6, size * (t - 0.35 * bend * t * t)
        centre = root + along * reach[:, None]
        for side in ((-1, 1) if k < 3 else (0,)):
            i = k * 2 + (side > 0)
            points[:, i, :2] = centre + across * (side * w * width / 2 * (size / length) ** 0.5)[:, None]
            points[:, i, 2] = ground + rise + (0.12 * width if side == 0 else 0)
    faces = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4], [4, 5, 6]]) + (np.arange(n) * 7)[:, None, None]
    fade = np.array([0.5, 0.5, 0.85, 0.85, 1.1, 1.1, tip], F)
    colour = shade(rng, palette, n)[:, None, :] * fade[None, :, None]
    scene.add_wrapped(points.reshape(-1, 3), faces.reshape(-1, 3), colour.reshape(-1, 3), 0.62, soft, 7)


def leaves(scene, rng, n, size, palette, height=0.03, density=None, base=None, slim=0.5, tilt=0.35, soft=0.3, rough=0.7):
    """Small folded leaves lying on or growing over the ground."""
    root, angle, s = scatter(rng, n, density), rng.random(n) * math.tau, size * rng.lognormal(0, 0.3, n)
    shape = np.array([[-1, 0, 0], [-0.35, -0.8, 0.12], [0.45, -0.65, 0.12], [1, 0, -0.05], [0.45, 0.65, 0.12], [-0.35, 0.8, 0.12], [0, 0, 0]], F) * (0.5, slim / 2, 0.5)
    c, d = np.cos(angle), np.sin(angle)
    tx, ty = rng.normal(0, tilt, (2, n))
    p = shape[None] * s[:, None, None]
    points = np.empty_like(p)
    points[..., 0] = p[..., 0] * c[:, None] - p[..., 1] * d[:, None] + root[:, :1]
    points[..., 1] = p[..., 0] * d[:, None] + p[..., 1] * c[:, None] + root[:, 1:]
    ground = sample(base, root) if base is not None else np.zeros(n)
    points[..., 2] = p[..., 2] + p[..., 0] * tx[:, None] + p[..., 1] * ty[:, None] + (ground + height * rng.random(n) ** 0.7)[:, None] + 0.01
    faces = np.array([[6, k, (k + 1) % 6] for k in range(6)]) + (np.arange(n) * 7)[:, None, None]
    colour = shade(rng, palette, n)[:, None, :] * np.array([0.8, 1, 1, 1.1, 1, 1, 0.75], F)[None, :, None]
    scene.add_wrapped(points.reshape(-1, 3), faces.reshape(-1, 3), colour.reshape(-1, 3), rough, soft, 7)


def flowers(scene, rng, n, size, palette, height, density=None, heart=(0.75, 0.5, 0.05)):
    root, s, turn = scatter(rng, n, density), size * rng.uniform(0.7, 1.3, n), rng.random(n) * math.tau
    ring = np.arange(10) / 10 * math.tau
    radius = np.where(np.arange(10) % 2 == 0, 1.0, 0.45)
    points = np.zeros((n, 11, 3), F)
    points[:, :10, 0] = root[:, :1] + np.cos(ring + turn[:, None]) * radius * s[:, None]
    points[:, :10, 1] = root[:, 1:] + np.sin(ring + turn[:, None]) * radius * s[:, None]
    points[:, 10, :2] = root
    points[..., 2] = (height * rng.uniform(0.75, 1.1, n))[:, None] + np.append(np.where(np.arange(10) % 2 == 0, 0.25, 0.1), 0)[None] * s[:, None]
    faces = np.array([[10, k, (k + 1) % 10] for k in range(10)]) + (np.arange(n) * 11)[:, None, None]
    colour = np.repeat(shade(rng, palette, n, 0.06)[:, None, :], 11, 1)
    colour[:, 10] = heart
    scene.add_wrapped(points.reshape(-1, 3), faces.reshape(-1, 3), colour.reshape(-1, 3), 0.6, 0.6, 11)


def ball():
    """Unit sphere made from a subdivided octahedron: 66 points, 128 triangles."""
    points = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    for _ in range(2):
        known, new = {}, []
        def middle(a, b):
            key = (min(a, b), max(a, b))
            if key not in known:
                m = np.add(points[a], points[b])
                known[key] = len(points)
                points.append(tuple(m / np.linalg.norm(m)))
            return known[key]
        for a, b, c in faces:
            ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
            new += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        faces = new
    return np.array(points, F), np.array(faces)


def stones(scene, rng, n, size, palette, flat=0.6, sink=0.35, power=2.2, facets=9, density=None, base=None, largest=6.0, rough=0.8, shape_xy=(1.0, 0.85), turn=None):
    """Broken stones: spheres cut flat by random planes. Many small ones, few large ones."""
    shape, tri = ball()
    m = len(shape)
    p = np.repeat(shape[None], n, 0)
    for _ in range(facets):
        normal = rng.standard_normal((n, 3))
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        over = np.einsum("nmk,nk->nm", p, normal) - rng.uniform(0.5, 0.92, n)[:, None]
        p -= normal[:, None, :] * np.maximum(over, 0)[..., None]
    s = size * np.minimum((1 - rng.random(n)) ** (-1 / power), largest)
    p *= (s[:, None] * np.stack([shape_xy[0] * rng.uniform(0.8, 1.3, n), shape_xy[1] * rng.uniform(0.8, 1.25, n), np.full(n, flat) * rng.uniform(0.7, 1.2, n)], -1))[:, None, :]
    a, root = rng.random(n) * math.tau if turn is None else rng.normal(0, turn, n), scatter(rng, n, density)
    c, d = np.cos(a)[:, None], np.sin(a)[:, None]
    x, y = p[..., 0] * c - p[..., 1] * d, p[..., 0] * d + p[..., 1] * c
    ground = sample(base, root) if base is not None else np.zeros(n)
    points = np.stack([x + root[:, :1], y + root[:, 1:], p[..., 2] + (ground + s * flat * (1 - 2 * sink) * 0.5)[:, None]], -1)
    colour = shade(rng, palette, n, 0.16)[:, None, :] * rng.normal(1, 0.05, (n, m, 1))
    faces = tri + (np.arange(n) * m)[:, None, None]
    scene.add_wrapped(points.reshape(-1, 3), faces.reshape(-1, 3), colour.reshape(-1, 3), rough, 0, m)


# --- kinds of ground ----------------------------------------------------------------------------------------------------

EARTH = [(0.17, 0.105, 0.055), (0.24, 0.155, 0.085), (0.12, 0.075, 0.04)]
CLODS = [(0.22, 0.175, 0.125), (0.27, 0.22, 0.165), (0.18, 0.135, 0.09), (0.24, 0.21, 0.175)]
PEBBLES = [(0.36, 0.33, 0.28), (0.27, 0.25, 0.22), (0.44, 0.39, 0.32), (0.3, 0.24, 0.18)]
GREEN = [(0.085, 0.2, 0.025), (0.14, 0.27, 0.035), (0.055, 0.145, 0.02), (0.2, 0.3, 0.05)]
STRAW = [(0.5, 0.4, 0.16), (0.42, 0.31, 0.12), (0.58, 0.48, 0.23), (0.34, 0.3, 0.11)]


def soil(scene, seed, colours=EARTH, bumps=0.05, n=512):
    h = (noise(n, 1.7, seed, 2) * 0.75 + noise(n, 0.9, seed + 1, 30) * 0.35) * bumps
    tone = step(-1.6, 1.6, noise(n, 1.6, seed + 2, 2) + 0.5 * noise(n, 0.7, seed + 3, 20))
    scene.surface(h, mix(mix(colours[2], colours[0], np.minimum(tone * 2, 1)), colours[1], np.maximum(tone * 2 - 1, 0)), 0.95)
    return h


def grass(s, rng):
    base = soil(s, 11)
    clumps = 0.45 + 0.55 * step(-2.2, 0.6, noise(256, 1.5, 12, 3))
    blades(s, rng, 68000, 0.42, 0.05, GREEN, 0.9, clumps, base)
    blades(s, rng, 26000, 0.62, 0.045, [GREEN[1], GREEN[3], (0.27, 0.34, 0.07)], 0.8, clumps, base)
    leaves(s, rng, 5000, 0.17, [(0.085, 0.2, 0.025), (0.12, 0.25, 0.035)], 0.3, step(-0.5, 1.5, noise(256, 1.3, 13, 5)), base, 0.8)
    blades(s, rng, 2500, 0.5, 0.04, STRAW, 0.9, None, base)


def meadow(s, rng):
    base = soil(s, 21)
    clumps = step(-2.4, 0.4, noise(256, 1.4, 22, 3))
    blades(s, rng, 48000, 0.6, 0.055, GREEN, 0.9, clumps, base)
    blades(s, rng, 24000, 0.95, 0.05, [GREEN[1], GREEN[3], (0.33, 0.36, 0.1)], 0.75, clumps, base)
    leaves(s, rng, 9000, 0.24, [(0.06, 0.2, 0.04), (0.12, 0.28, 0.05)], 0.45, step(0, 1.2, noise(256, 1.6, 23, 3)), base, 0.75)
    patches = step(0.5, 1.6, noise(256, 1.5, 24, 3))
    flowers(s, rng, 420, 0.085, [(0.85, 0.84, 0.78)], 0.62, patches)
    flowers(s, rng, 230, 0.095, [(0.62, 0.05, 0.03), (0.75, 0.12, 0.05)], 0.66, np.roll(patches, 90, 1), (0.05, 0.03, 0.03))
    flowers(s, rng, 300, 0.07, [(0.8, 0.6, 0.06)], 0.6, np.roll(patches, 60, 0))


def dry(s, rng):
    base = soil(s, 31, [(0.36, 0.25, 0.14), (0.46, 0.34, 0.2), (0.26, 0.17, 0.09)])
    clumps = step(-1.1, 0.9, noise(256, 1.3, 32, 4))
    blades(s, rng, 40000, 0.46, 0.045, STRAW, 1.0, clumps, base)
    blades(s, rng, 9000, 0.42, 0.045, [GREEN[3], (0.3, 0.3, 0.1)], 0.9, clumps ** 2, base)
    stones(s, rng, 900, 0.05, PEBBLES, base=base)


def dirt(s, rng):
    base = soil(s, 41, bumps=0.085, n=768)
    stones(s, rng, 4200, 0.026, CLODS + EARTH, base=base, density=step(-1.5, 1.4, noise(256, 1.4, 42, 3)))
    stones(s, rng, 110, 0.075, CLODS, 0.5, 0.5, base=base, largest=2.2)
    blades(s, rng, 2600, 0.24, 0.032, STRAW, 0.7, step(0.4, 2.0, noise(256, 1.4, 44, 3)), base)
    blades(s, rng, 1900, 0.3, 0.04, STRAW + GREEN, 1.0, step(0.9, 2.0, noise(256, 1.4, 43, 4)), base)


def sand(s, rng):
    n = 1024
    y = np.arange(n)[:, None] / n
    x = np.arange(n)[None, :] / n
    bend = noise(n, 2.4, 51, 2) * 0.55 + noise(n, 2.0, 52, 6) * 0.18
    phase = (26 * y + 3 * x) * math.tau + bend * 2.4
    ripple = (np.sin(phase) + 0.28 * np.sin(2 * phase + 0.9)) * step(-1.7, 0.8, noise(n, 2.0, 53, 2))
    h = ripple * 0.032 + noise(n, 1.9, 54, 2) * 0.05 + noise(n, 0.2, 55) * 0.0018
    tone = np.clip(0.5 + ripple * 0.2 + noise(n, 1.5, 56, 2) * 0.13 + noise(n, 0.1, 57) * 0.06, 0, 1)
    s.surface(h, mix((0.52, 0.38, 0.22), (0.75, 0.6, 0.39), tone), 0.9)
    stones(s, rng, 420, 0.022, PEBBLES + [(0.75, 0.68, 0.58)], base=h, largest=4)


def wet(s, rng):
    n = 768
    h = noise(n, 1.9, 61, 2) * 0.09 + noise(n, 0.8, 62, 20) * 0.012
    low = 1 - step(-0.13, -0.02, h)
    h = np.maximum(h, -0.115)
    s.surface(h, mix(mix((0.27, 0.2, 0.125), (0.36, 0.28, 0.18), step(-1.5, 1.5, noise(n, 1.4, 63, 2))), (0.15, 0.115, 0.075), low * 0.8), 0.75 - 0.6 * low)
    stones(s, rng, 2600, 0.03, PEBBLES, base=h, rough=0.4)
    stones(s, rng, 160, 0.1, PEBBLES, 0.5, 0.4, base=h, largest=2.5, rough=0.4)
    leaves(s, rng, 260, 0.3, [(0.05, 0.09, 0.025), (0.1, 0.1, 0.03)], 0.02, base=h, slim=0.22, rough=0.35)


def rock(s, rng):
    """A broken cliff face: ledges of angular blocks, seen from the front, with the lower edge at the bottom."""
    n = 512
    ledge = noise(n, 2.2, 71, 2, (0.6, 1.6))
    s.surface(ledge * 0.28 - 0.5, (0.1, 0.085, 0.07), 0.95)
    warm, cold = [(0.43, 0.375, 0.3), (0.39, 0.33, 0.26), (0.48, 0.42, 0.34)], [(0.38, 0.35, 0.31), (0.43, 0.4, 0.355), (0.34, 0.315, 0.28)]
    for size, count, depth, colours in ((1.35, 230, -0.75, cold), (0.85, 620, -0.45, warm + cold), (0.42, 1500, -0.1, warm + cold), (0.16, 2600, 0.05, warm)):
        stones(s, rng, count, size, colours, 0.75, 0.5, 5.0, 16, step(-1.8, 1.0, ledge + 0.4) + 0.02, ledge * 0.28 + depth, 1.9, 0.86, (1.75, 0.8), 0.22)
    leaves(s, rng, 2600, 0.12, [(0.17, 0.2, 0.06), (0.24, 0.25, 0.1), (0.12, 0.15, 0.05)], 0.05, step(1.0, 2.0, noise(256, 1.4, 72, 4)), ledge * 0.28 + 0.12)
    blades(s, rng, 900, 0.34, 0.045, GREEN + STRAW, 1.0, step(1.1, 2.1, noise(256, 1.3, 73, 5)) + 1e-4, ledge * 0.28 + 0.1)


def gravel(s, rng):
    base = soil(s, 91, [(0.27, 0.23, 0.18), (0.34, 0.3, 0.24), (0.18, 0.15, 0.115)])
    stones(s, rng, 9000, 0.055, PEBBLES, 0.6, 0.3, 2.6, base=base, largest=5)
    stones(s, rng, 5000, 0.03, PEBBLES, base=base)
    blades(s, rng, 700, 0.34, 0.045, GREEN + STRAW, 1.0, step(1.0, 2.0, noise(256, 1.4, 92, 4)), base)


def slabs(s, rng, rows, seed, colours, joint, wear, columns=(3, 6), n=1024, bump=0.02):
    """Paving in rows of slabs with different lengths; joints filled with earth."""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] / n
    x = (x + noise(n, 2.2, seed + 1, 2) * 0.0022) % 1
    y = (y + noise(n, 2.2, seed + 2, 2) * 0.0022) % 1
    row = np.minimum((y * rows).astype(int), rows - 1)
    border, ident = np.empty((n, n)), np.empty((n, n), int)
    for k in range(rows):
        cuts = np.cumsum(r.uniform(0.7, 1.4, r.integers(*columns)))
        cuts = cuts / cuts[-1]
        here = row == k
        u = (x[here] + r.random() ) % 1
        i = np.minimum(np.searchsorted(cuts, u, "right"), len(cuts) - 1)
        left = np.concatenate([[0], cuts])[i]
        across = np.minimum(u - left, cuts[i] - u)
        down = np.minimum(y[here] * rows - k, k + 1 - y[here] * rows) / rows
        border[here] = np.minimum(across, down) * UNITS
        ident[here] = i + k * 40
    level, tint = r.random((2, rows * 40 + 40))
    chipped = border - np.maximum(noise(n, 1.2, seed + 3, 8), 0) * wear
    inside = step(joint * 0.4, joint * 0.4 + 0.07, chipped)
    h = inside * (0.12 + level[ident] * 0.045) + noise(n, 1.6, seed + 4, 3) * bump * inside + noise(n, 1.0, seed + 5, 10) * 0.012
    tone = np.clip(0.2 + 0.6 * tint[ident] + noise(n, 1.1, seed + 6, 3) * 0.13, 0, 1)
    s.surface(h, mix(mix(EARTH[0], EARTH[1], step(-1, 1, noise(n, 1.2, seed + 7, 6))), mix(colours[0], colours[1], tone), inside), 0.78)
    gaps = (1 - inside)[::4, ::4] + 1e-4
    blades(s, rng, 1500, 0.2, 0.035, GREEN, 0.9, gaps * step(-0.2, 1.2, noise(256, 1.5, seed + 8, 3)) + 1e-4, h)
    stones(s, rng, 1200, 0.02, PEBBLES, base=h, density=gaps)


def paving(s, rng):
    slabs(s, rng, 6, 101, [(0.42, 0.37, 0.3), (0.66, 0.6, 0.5)], 0.09, 0.03)


def cobble(s, rng):
    n = 1024
    border, ident = cells(n, 21, 111, 0.55, np.stack([noise(n, 2.0, 112, 3), noise(n, 2.0, 113, 3)], -1) * 0.12)
    level, tint = np.random.default_rng(114).random((2, 21 * 21))
    dome = np.sqrt(step(0.03, 0.36, border))
    h = dome * (0.17 + 0.05 * level[ident]) + noise(n, 1.8, 115, 2) * 0.03 + noise(n, 1.0, 116, 12) * 0.006
    colour = mix((0.3, 0.27, 0.22), (0.55, 0.5, 0.42), np.clip(0.15 + 0.7 * tint[ident] + noise(n, 1.0, 117, 6) * 0.1, 0, 1))
    s.surface(h, mix(mix(EARTH[0], EARTH[1], step(-1, 1, noise(n, 1.0, 118, 8))), colour, step(0.03, 0.13, border)), 0.75)
    gaps = (1 - step(0.02, 0.14, border))[::4, ::4]
    stones(s, rng, 2600, 0.018, PEBBLES, base=h, density=gaps + 1e-3)
    blades(s, rng, 1100, 0.2, 0.035, GREEN, 0.9, gaps * step(0, 1.4, noise(256, 1.4, 119, 3)) + 1e-4, h)


def farmland(s, rng):
    n = 768
    y = np.arange(n)[:, None] / n
    wave = np.sin((10 * y) * math.tau + noise(n, 2.2, 121, 2) * 0.28)
    h = wave * 0.17 + noise(n, 1.0, 122, 14) * 0.035 + noise(n, 1.8, 123, 2) * 0.03
    s.surface(h, mix((0.13, 0.08, 0.042), (0.29, 0.19, 0.105), np.clip(0.5 + wave * 0.3 + noise(n, 0.9, 124, 8) * 0.16, 0, 1)), 0.95)
    stones(s, rng, 5200, 0.035, EARTH + [(0.33, 0.22, 0.13)], 0.8, 0.3, base=h, facets=6)
    ridge = np.broadcast_to(step(0.55, 0.95, wave), (n, n))[::3, ::3] + 1e-4
    blades(s, rng, 9000, 0.44, 0.05, [GREEN[1], GREEN[3], (0.26, 0.36, 0.08)], 0.8, ridge, h)
    blades(s, rng, 1500, 0.4, 0.04, STRAW, 1.1, None, h)


def forest(s, rng):
    base = soil(s, 131, [(0.12, 0.075, 0.04), (0.19, 0.12, 0.065), (0.07, 0.045, 0.025)], 0.07)
    leaves(s, rng, 26000, 0.2, [(0.3, 0.17, 0.06), (0.22, 0.12, 0.05), (0.38, 0.24, 0.09), (0.16, 0.1, 0.05), (0.36, 0.14, 0.04)], 0.1, None, base, 0.55, 0.3)
    leaves(s, rng, 14000, 0.42, [(0.24, 0.15, 0.07), (0.17, 0.1, 0.05), (0.32, 0.2, 0.1)], 0.1, None, base, 0.07, 0.15)
    moss = step(0.3, 1.4, noise(256, 1.5, 132, 3))
    blades(s, rng, 15000, 0.13, 0.04, [(0.09, 0.17, 0.025), (0.14, 0.22, 0.04)], 0.8, moss, base)
    blades(s, rng, 3500, 0.5, 0.05, GREEN, 0.9, np.roll(moss, 100, 1) + 0.02, base)
    stones(s, rng, 160, 0.1, PEBBLES, 0.6, 0.4, base=base, largest=3)


def shrub(s, rng):
    base = soil(s, 141, [(0.3, 0.215, 0.125), (0.38, 0.28, 0.17), (0.2, 0.135, 0.075)])
    bushes = step(-0.3, 1.0, noise(256, 1.5, 142, 4))
    hill = np.repeat(np.repeat(bushes, 2, 0), 2, 1) * 0.5
    leaves(s, rng, 46000, 0.16, [(0.09, 0.14, 0.035), (0.14, 0.19, 0.06), (0.2, 0.23, 0.09), (0.06, 0.1, 0.03)], 0.45, bushes ** 2 + 1e-4, base + hill, 0.5, 0.6)
    blades(s, rng, 12000, 0.42, 0.045, STRAW + [GREEN[3]], 0.9, 1 - bushes * 0.8, base)
    stones(s, rng, 1700, 0.05, PEBBLES, base=base, density=1.02 - bushes)
    flowers(s, rng, 260, 0.06, [(0.5, 0.26, 0.62), (0.62, 0.4, 0.7)], 0.9, bushes ** 3 + 1e-4)


def snow(s, rng):
    n = 768
    drift = noise(n, 2.4, 151, 2, (1, 1.8))
    h = drift * 0.13 + noise(n, 1.7, 152, 10) * 0.012
    s.surface(h, mix((0.68, 0.76, 0.88), (0.9, 0.92, 0.95), step(-1.6, 1.0, drift + 0.3 * noise(n, 1.0, 153, 10))), 0.55)
    blades(s, rng, 700, 0.3, 0.035, STRAW, 0.9, step(0.8, 1.8, -np.asarray(drift[::3, ::3])) + 1e-4, h)
    stones(s, rng, 130, 0.07, PEBBLES, 0.6, 0.5, base=h, largest=3)


def ice(s, rng):
    n = 1024
    warp = np.stack([noise(n, 1.8, 161, 2), noise(n, 1.8, 162, 2)], -1) * 0.2
    border, ident = cells(n, 5, 163, 0.95, warp)
    fine, _ = cells(n, 13, 164, 0.95, warp * 2)
    level = np.random.default_rng(165).random(25)
    crack = 1 - step(0, 0.018, border)
    hair = 1 - step(0, 0.012, fine)
    h = level[ident] * 0.05 + noise(n, 2.2, 166, 2) * 0.03 - crack * 0.12 - hair * 0.02
    colour = mix((0.4, 0.6, 0.72), (0.72, 0.84, 0.9), np.clip(0.4 + 0.3 * level[ident] + noise(n, 1.6, 167, 2) * 0.18, 0, 1))
    s.surface(h, mix(mix(colour, (0.88, 0.93, 0.96), hair * 0.6), (0.14, 0.32, 0.43), crack * 0.8), 0.18 + 0.3 * step(0, 1.5, noise(n, 1.4, 168, 3)))


def cracked(s, rng):
    n = 1024
    warp = np.stack([noise(n, 1.7, 171, 3), noise(n, 1.7, 172, 3)], -1) * 0.13
    border, ident = cells(n, 9, 173, 0.95, warp)
    fine, _ = cells(n, 24, 174, 0.95, warp * 2.4)
    level = np.random.default_rng(175).random(81)
    plate = step(0.012, 0.09, border)
    h = plate * (0.13 + level[ident] * 0.03) + step(0.05, 0.0, border - 0.09) * 0 + (0.5 - border.clip(0, 0.5)) * 0.07 * plate - (1 - step(0, 0.04, fine)) * 0.022 + noise(n, 1.3, 176, 8) * 0.008
    colour = mix((0.42, 0.31, 0.2), (0.62, 0.48, 0.33), np.clip(0.4 + 0.35 * level[ident] + noise(n, 1.3, 177, 3) * 0.15, 0, 1))
    s.surface(h, mix((0.13, 0.085, 0.05), colour, plate), 0.92)
    stones(s, rng, 900, 0.025, PEBBLES + EARTH, base=h)


def lava(s, rng):
    n = 1024
    warp = np.stack([noise(n, 1.9, 181, 2), noise(n, 1.9, 182, 2)], -1) * 0.3
    border, ident = cells(n, 7, 183, 0.95, warp)
    level = np.random.default_rng(184).random(49)
    crust = step(0.03, 0.14, border - np.maximum(noise(n, 1.4, 185, 4), 0) * 0.03)
    h = crust * (0.2 + 0.12 * level[ident]) + noise(n, 1.6, 186, 4) * 0.035 * crust
    glow = mix((0.75, 0.07, 0.005), (1.0, 0.5, 0.05), step(-1, 1.4, noise(n, 1.6, 187, 3)))
    s.surface(h, mix(glow, mix((0.035, 0.03, 0.03), (0.13, 0.115, 0.11), np.clip(0.4 + noise(n, 1.1, 188, 6) * 0.25, 0, 1)), crust), 0.8)


# Fine grain of the surface that is too small for geometry: strength per kind.
GRAIN = {"rock": 1.0, "gravel": 0.6, "cobble": 0.5, "paving": 0.45, "dirt": 0.35, "cracked": 0.35, "lava": 0.6}


def grain(kind, colour, normal, light):
    """Roughen colour and normals with fine noise, speckles and hairline cracks."""
    strength = GRAIN.get(kind, 0.0)
    if not strength:
        return colour, normal
    n = PIXELS
    fine, coarse = noise(n, 0.75, 901, 24), noise(n, 1.25, 902, 6)
    crack = 1 - step(0.0, 0.035, np.abs(noise(n, 1.7, 903, 7)))
    crack *= step(0.2, 1.2, noise(n, 1.6, 904, 4))
    relief = fine * 0.55 + coarse * 0.9 - crack * 1.6
    colour = colour * np.clip(1 + strength * (fine * 0.075 + coarse * 0.085 - crack * 0.3), 0.35, 1.6)[..., None]
    normal = normal.copy()
    normal[..., 0] -= strength * 0.16 * (np.roll(relief, -1, 1) - np.roll(relief, 1, 1))
    normal[..., 1] -= strength * 0.16 * (np.roll(relief, -1, 0) - np.roll(relief, 1, 0))
    return colour, normal


KINDS = [grass, meadow, dry, dirt, sand, wet, rock, gravel, paving, cobble, farmland, forest, shrub, snow, ice, cracked, lava]


# --- rendering ---------------------------------------------------------------------------------------------------------

def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            preferences.compute_device_type = backend
            preferences.get_devices()
            for device in preferences.devices:
                device.use = device.type == backend
            if any(d.use for d in preferences.devices):
                scene.cycles.device = "GPU"
                break
        except TypeError:
            continue
    scene.render.resolution_x = scene.render.resolution_y = PIXELS
    scene.render.film_transparent = False
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_depth = "32"
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = UNITS
    camera.location = (UNITS / 2, UNITS / 2, 20)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    return scene


def material():
    """One emission material whose colour is switched between the passes."""
    m = bpy.data.materials.new("ground")
    m.use_nodes = True  # needed until Blender 6
    t = m.node_tree
    t.nodes.clear()
    new = t.nodes.new
    out, emit = new("ShaderNodeOutputMaterial"), new("ShaderNodeEmission")
    t.links.new(emit.outputs[0], out.inputs[0])
    tone, look, geometry = new("ShaderNodeAttribute"), new("ShaderNodeAttribute"), new("ShaderNodeNewGeometry")
    tone.attribute_name, look.attribute_name = "tone", "look"
    split = new("ShaderNodeSeparateXYZ")
    t.links.new(look.outputs["Vector"], split.inputs[0])

    def maths(kind, a, b=None):
        node = new("ShaderNodeVectorMath")
        node.operation = kind
        for socket, value in ((0, a), (1, b)):
            if isinstance(value, tuple):
                node.inputs[socket].default_value = value
            elif value is not None:
                t.links.new(value, node.inputs[socket])
        return node.outputs[0]
    # Thin plants are seen from both sides: turn every normal upwards, then bend it towards the sky.
    flip = new("ShaderNodeVectorMath")
    flip.operation = "MULTIPLY_ADD"
    flip.inputs[1].default_value, flip.inputs[2].default_value = (0.5, 0.5, 0.5), (0.5, 0.5, 0.5)
    up = new("ShaderNodeCombineXYZ")
    t.links.new(split.outputs[1], up.inputs[2])
    # Broken stone has sharp edges: use the flat normal of each face for the most part.
    edged = new("ShaderNodeVectorMath")
    edged.operation, edged.inputs["Scale"].default_value = "SCALE", 2.0
    t.links.new(geometry.outputs["True Normal"], edged.inputs[0])
    body = maths("ADD", geometry.outputs["Normal"], edged.outputs[0])
    lift = new("ShaderNodeVectorMath")
    lift.operation, lift.inputs["Scale"].default_value = "SCALE", 3.0
    t.links.new(up.outputs[0], lift.inputs[0])
    t.links.new(maths("NORMALIZE", maths("ADD", body, lift.outputs[0])), flip.inputs[0])
    height = new("ShaderNodeSeparateXYZ")
    t.links.new(geometry.outputs["Position"], height.inputs[0])
    data = new("ShaderNodeCombineXYZ")
    t.links.new(height.outputs[2], data.inputs[0])
    t.links.new(split.outputs[0], data.inputs[1])
    passes = {"tone": tone.outputs["Vector"], "normal": flip.outputs[0], "data": data.outputs[0]}
    white = new("ShaderNodeBsdfDiffuse")
    white.inputs[0].default_value = (1, 1, 1, 1)

    def show(name):
        """The light pass is a white model under an even sky, which is exactly ambient occlusion."""
        t.links.new(white.outputs[0] if name == "light" else emit.outputs[0], out.inputs[0])
        if name != "light":
            t.links.new(passes[name], emit.inputs[0])
    return m, show


def render(scene, folder, name):
    scene.render.filepath = os.path.join(folder, name + ".exr")
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(scene.render.filepath)
    image.colorspace_settings.name = "Non-Color"
    pixels = np.empty(PIXELS * PIXELS * 4, F)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    os.remove(scene.render.filepath)
    return pixels.reshape(PIXELS, PIXELS, 4)[..., :3].copy()


def save(path, rgba):
    image = bpy.data.images.new("out", PIXELS, PIXELS, alpha=True, is_data=True)
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(rgba, 0, 1).astype(F).ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)


def main():
    folder, *wanted = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(folder, exist_ok=True)
    for index, kind in enumerate(KINDS):
        name = kind.__name__
        if wanted and name not in wanted:
            continue
        start = time.time()
        scene = prepare()
        parts = Scene()
        kind(parts, np.random.default_rng(1000 + index))
        mesh = parts.build()
        surface, show = material()
        mesh.materials.append(surface)
        scene.collection.objects.link(bpy.data.objects.new("ground", mesh))
        passes = {}
        for p in ("tone", "normal", "data", "light"):
            show(p)
            scene.cycles.samples = 48 if p == "light" else 12
            passes[p] = render(scene, folder, name + "_" + p)
        height, rough = passes["data"][..., 0], passes["data"][..., 1]
        light = np.clip(passes["light"].mean(-1), 0, 1)
        low, high = np.percentile(height, (1, 99.5))
        height = np.clip((height - low) / max(high - low, 1e-3), 0, 1)
        normal = passes["normal"] * 2 - 1
        tone, normal = grain(name, passes["tone"], normal, light)
        normal[..., 2] = np.maximum(normal[..., 2], 0.15)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        colour = tone * (0.45 + 0.55 * light[..., None] ** (1.7 if name == "rock" else 1.0))
        srgb = np.where(colour <= 0.0031308, colour * 12.92, 1.055 * np.clip(colour, 0.0031308, None) ** (1 / 2.4) - 0.055)
        save(os.path.join(folder, name + "_colour.png"), np.dstack([srgb, height]))
        save(os.path.join(folder, name + "_detail.png"), np.dstack([normal[..., 0] * 0.5 + 0.5, normal[..., 1] * 0.5 + 0.5, rough, light]))
        print(f"GROUND {name}: {len(mesh.polygons)} triangles, average {np.round(srgb.reshape(-1, 3).mean(0), 3).tolist()}, {time.time() - start:.1f} s, {scene.cycles.device}", flush=True)


main()
