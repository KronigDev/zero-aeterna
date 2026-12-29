"""Paints the sheet that all people share: cloth, leather, metal, borders, faces and pictures of shields.

    python people_sheet.py <output folder>        (the Python inside Blender has everything that is needed)

people_colour.png: colour; alpha is the share that takes the colour of the slot (0: exactly as painted).
people_normal.png: normal in red and green, roughness in blue, metal in alpha.
"""
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.join(HERE, "..", "modelkit")]
from hellenic_sheet import blur, mix, noise, smooth, write_png  # noqa: E402
from mesh import BORDERS, CELL, CELLS_FROM, PATTERNS, SHEET, STRIPS  # noqa: E402

F = np.float32
W = SHEET
TAU = 2 * math.pi


def grid(h, w=W):
    return np.meshgrid(np.arange(w, dtype=F), np.arange(h, dtype=F))


def grey(value, h, w=W):
    return np.repeat(value[..., None], 3, axis=2) if np.ndim(value) else np.full((h, w, 3), value, F)


class Layer:
    """Colour, share of tint, height, roughness and metal of a piece of the sheet."""

    def __init__(self, h, w=W, colour=1.0, tint=1.0, rough=0.85, metal=0.0):
        self.c = np.full((h, w, 3), colour, F) if np.ndim(colour) != 3 else colour
        self.t, self.h = np.full((h, w), tint, F), np.zeros((h, w), F)
        self.r, self.m = np.full((h, w), rough, F), np.full((h, w), metal, F)
        self.relief = 1.0

    def times(self, value):
        self.c = self.c * (value[..., None] if np.ndim(value) == 2 else value)
        return self


# Cloth and skin --------------------------------------------------------------------------------------------------------


def skin(h):
    s = Layer(h, rough=0.62)
    s.c = mix((1.0, 0.97, 0.95), (1.0, 0.86, 0.80), noise(h, W, 1.6, 1) * 0.55)
    s.times(0.94 + 0.12 * noise(h, W, 0.8, 2))
    s.h = noise(h, W, 0.5, 3) * 0.25 + noise(h, W, 1.8, 4) * 0.4
    s.relief = 0.7
    return s


def weave(h, size, seed, strength, streaks):
    x, y = grid(h)
    thread = 0.5 + 0.25 * np.sin(x * TAU / size) * np.where((y // size) % 2 > 0, 1, -1) + 0.25 * np.sin(y * TAU / size)
    fall = noise(h, W, 1.4, seed, (1.0, 14.0), 24.0)    # long soft folds that hang down
    s = Layer(h, rough=0.92)
    s.times(0.93 + 0.10 * noise(h, W, 1.2, seed + 1) + strength * (thread - 0.5) * 0.35)
    s.times(0.86 + 0.24 * smooth(0.2, 0.8, fall))
    s.h = thread * strength + fall * streaks
    s.relief = 1.4
    return s


def linen(h):
    return weave(h, 4, 10, 0.30, 5.0)


def wool(h):
    s = weave(h, 6, 20, 0.42, 4.4)
    fuzz = noise(h, W, 0.3, 22)
    s.times(0.92 + 0.16 * fuzz)
    s.h += fuzz * 0.35
    return s


def leather(h):
    s = Layer(h, rough=0.62)
    grain = noise(h, W, 0.9, 30)
    cracks = smooth(0.46, 0.50, noise(h, W, 1.3, 31)) * (1 - smooth(0.50, 0.54, noise(h, W, 1.3, 31)))
    s.times((0.82 + 0.36 * noise(h, W, 1.7, 32)) * (0.90 + 0.2 * grain) * (1 - 0.25 * cracks))
    s.h = grain * 0.7 - cracks * 0.5
    s.r = 0.48 + 0.3 * noise(h, W, 1.5, 33)
    return s


def quilt(h):
    x, y = grid(h)
    p = 32.0
    a, b = np.abs(((x + y) / p) % 1 - 0.5) * 2, np.abs(((x - y) / p) % 1 - 0.5) * 2
    puff = np.minimum(1 - a ** 3, 1 - b ** 3)
    s = Layer(h, rough=0.95)
    s.times((0.62 + 0.42 * smooth(0.0, 0.5, puff)) * (0.9 + 0.2 * noise(h, W, 1.0, 40)))
    s.h = puff * 3.0
    return s


# Metal -----------------------------------------------------------------------------------------------------------------


def bronze(h):
    s = Layer(h, rough=0.34, metal=1.0)
    old = smooth(0.60, 0.82, noise(h, W, 1.7, 50))
    dents = noise(h, W, 1.9, 51)
    scratch = smooth(0.70, 0.80, noise(h, W, 0.9, 52, (12.0, 1.0)))
    s.c = mix((1.0, 1.0, 1.0), (0.58, 0.72, 0.62), old * 0.45)
    s.times((0.82 + 0.30 * noise(h, W, 1.3, 53)) * (1 - 0.18 * scratch))
    s.h = dents * 2.2 - scratch * 0.25
    s.r = 0.26 + 0.26 * noise(h, W, 1.2, 54) + 0.35 * old
    s.m = 1 - 0.5 * old
    return s


def iron(h):
    s = Layer(h, rough=0.36, metal=1.0)
    rust = smooth(0.66, 0.86, noise(h, W, 1.4, 60))
    s.c = mix((1.0, 1.0, 1.0), (0.62, 0.42, 0.30), rust * 0.55)
    scratch = smooth(0.66, 0.80, noise(h, W, 0.8, 61, (1.0, 12.0)))
    s.times((0.80 + 0.34 * noise(h, W, 1.2, 62)) * (1 - 0.15 * scratch))
    s.h = noise(h, W, 1.8, 63) * 1.4 - scratch * 0.3
    s.r = 0.28 + 0.24 * noise(h, W, 1.1, 64) + 0.35 * rust
    s.m = 1 - 0.6 * rust
    return s


def mail(h):
    x, y = grid(h)
    p, q = 16.0, 8.0
    row = np.floor(y / q)
    u = ((x / p + 0.5 * (row % 2)) % 1 - 0.5) * p
    best = np.zeros((h, W), F)
    for shift in (-1, 0, 1):
        v = (y - (row + shift + 0.5) * q)
        uu = ((x / p + 0.5 * ((row + shift) % 2)) % 1 - 0.5) * p
        ring = 1 - np.clip(np.abs(np.hypot(uu, v * 1.05) - 5.8) / 1.9, 0, 1)
        best = np.maximum(best, ring * (0.8 + 0.2 * np.sin(np.arctan2(v, uu) + shift)))
    del u
    s = Layer(h, metal=0.9)
    s.times((0.16 + 0.95 * best) * (0.85 + 0.3 * noise(h, W, 1.2, 70)))
    s.h, s.r = best * 3.0, 0.62 - 0.26 * best
    return s


def plates(h, wide, high, seed, point=0.5, lace=False):
    x, y = grid(h)
    row = np.floor(y / high)
    best, tone = np.zeros((h, W), F), np.ones((h, W), F)
    rng = np.random.default_rng(seed)
    table = 0.78 + 0.30 * rng.random((64, W // wide + 2)).astype(F)
    for shift in (1, 0, -1):             # lower rows lie below the ones above them
        r = row + shift
        off = 0.0 if lace else 0.5 * (r % 2)
        cell = np.floor(x / wide + off)
        u = (x / wide + off) % 1 - 0.5
        v = (y - r * high) / high
        edge = (1.32 - point * (2 * np.abs(u)) ** 2.2) if not lace else np.full_like(u, 1.10)
        inside = (v >= -0.02) & (v < edge) & (np.abs(u) < 0.47)
        height = 0.45 + 0.55 * np.clip(v / 1.2, 0, 1) - 0.8 * smooth(0.36, 0.48, np.abs(u)) * 0.6 - 0.5 * smooth(0.0, 0.10, v - edge + 0.10)
        t = table[(r.astype(int)) % 64, cell.astype(int) % (W // wide)]
        best, tone = np.where(inside, height, best), np.where(inside, t, tone)
        if lace:
            for a, b in ((-0.22, 0.24), (0.22, 0.24), (0.0, 0.80)):
                hole = np.exp(-(((u - a) * wide / 2.3) ** 2 + ((v - b) * high / 3.4) ** 2))
                best = best + np.where(inside, hole * 0.5, 0)
                tone = np.where(inside, tone * (1 - 0.65 * hole), tone)
    s = Layer(h, metal=0.95)
    s.times((0.16 + 0.95 * np.clip(best, 0, 1)) * tone * (0.88 + 0.24 * noise(h, W, 1.2, seed)))
    s.h, s.r = best * 4.5, 0.55 - 0.22 * np.clip(best, 0, 1)
    return s


def scales(h):
    return plates(h, 32, 32, 80)


def lamellar(h):
    return plates(h, 32, 48, 81, lace=True)


# Hair, fur, wood and so on ---------------------------------------------------------------------------------------------


def strands(h, seed, along, clump, contrast):
    fine = noise(h, W, 0.55, seed, (1.0, along))
    thick = noise(h, W, 1.3, seed + 1, (1.0, clump))
    s = Layer(h, rough=0.72)
    s.times((1 - contrast) + 2 * contrast * (0.5 * smooth(0.2, 0.8, fine) + 0.5 * smooth(0.25, 0.75, thick)))
    s.h = fine * 1.6 + thick * 3.2
    return s


def hair(h):
    return strands(h, 90, 14.0, 8.0, 0.42)


def fur(h):
    s = strands(h, 95, 5.0, 2.0, 0.46)
    s.c = mix(s.c, s.c * np.array((1.12, 1.0, 0.82), F), noise(h, W, 1.6, 97, lowest=30.0))
    s.r[:] = 0.95
    return s


def wood(h):
    grain, broad = noise(h, W, 0.8, 100, (14.0, 1.0)), noise(h, W, 1.4, 101, (10.0, 1.0))
    s = Layer(h, rough=0.76)
    s.times(0.70 + 0.34 * grain + 0.26 * broad)
    s.h = grain * 1.8
    return s


def wicker(h):
    x, y = grid(h)
    p, q = 24.0, 12.0
    row = np.floor(y / q)
    u, v = (x / p + 0.5 * (row % 2)) % 1, (y / q) % 1
    bulge = np.sin(np.pi * u) ** 0.7 * np.sin(np.pi * v) ** 0.8
    s = Layer(h, rough=0.88)
    s.times((0.36 + 0.74 * bulge) * (0.84 + 0.32 * noise(h, W, 0.9, 110, (6.0, 1.0))))
    s.h = bulge * 3.5
    return s


def hide(h):
    hairy = noise(h, W, 0.6, 121, (1.0, 5.0))
    spots = smooth(0.50, 0.545, noise(h, W, 2.1, 120, lowest=14.0) + 0.04 * (hairy - 0.5))
    s = Layer(h, rough=0.9, tint=0.0)
    s.c = mix((0.86, 0.80, 0.70), (0.36, 0.20, 0.12), spots) * (0.82 + 0.34 * hairy)[..., None]
    s.h = hairy * 0.9
    return s


def feather(h):
    x, y = grid(h)
    s = Layer(h, rough=0.8)
    barbs = 0.5 + 0.5 * np.sin(x * TAU / 8 + np.abs(y - h / 2) * 0.35)
    shaft = np.exp(-((y - h / 2) / 2.2) ** 2)
    s.times(0.78 + 0.22 * barbs + 0.2 * shaft - 0.25 * smooth(h * 0.36, h * 0.5, np.abs(y - h / 2)))
    s.h = barbs * 0.8 + shaft * 2
    return s


# Borders and patterns of cloth -----------------------------------------------------------------------------------------


def border(name, h):
    x, y = grid(h)
    p = 64.0
    u, v = (x / p) % 1, (y + 0.5) / h
    au, av = u * 8, (v - 0.14) / 0.72 * 5          # a raster for the meanders
    on = np.zeros((h, W), bool)
    c, r = np.floor(au).astype(int), np.floor(av).astype(int)
    if name == "meander":
        plan = ["11111110", "10000010", "10111010", "10100010", "10111111"]
        on = np.array([[ch == "1" for ch in row] for row in plan])[np.clip(r, 0, 4), c % 8]
    elif name == "greek_key_fine":
        plan = ["1111", "1001", "1011", "1010", "1011"]
        on = np.array([[ch == "1" for ch in row] for row in plan])[np.clip(r, 0, 4), c % 4]
    elif name == "waves":
        a, b = (u * 2) % 1 - 0.5, v - 0.55
        d, w = np.hypot(a * 1.15, b), np.arctan2(b, a)
        on = (np.abs(d - 0.05 - 0.045 * ((w + np.pi) % TAU)) < 0.055) & (d < 0.36) | (v > 0.76) & (v < 0.86)
    elif name == "zigzag":
        k = np.abs((u * 4) % 1 - 0.5) * 2
        on = np.abs(v - 0.24 - 0.52 * k) < 0.11
    elif name == "stripes":
        on = (np.abs(v - 0.5) < 0.12) | (np.abs(v - 0.22) < 0.05) | (np.abs(v - 0.78) < 0.05)
    elif name == "dots":
        on = np.hypot(((u * 4) % 1 - 0.5) / 4 * p, (v - 0.5) * h) < 5.2
    elif name == "triangles":
        k = np.abs((u * 4) % 1 - 0.5) * 2
        on = (v > 0.16) & (v < 0.84) & (k < (v - 0.16) / 0.68)
    elif name == "diamonds":
        k = np.abs((u * 3) % 1 - 0.5) * 2 + np.abs(v - 0.5) * 2.6
        on = (k < 0.95) & (k > 0.55) | (k < 0.25)
    elif name == "laurel":
        for side in (-1, 1):
            a = ((u * 4) % 1 - 0.5) * 16
            b = (v - 0.5) * h - side * (4 + a * 0.4)
            on |= (a / 6.5) ** 2 + (b / 2.6) ** 2 < 1
        on |= np.abs(v - 0.5) < 0.03
    elif name == "chevrons":
        on = ((u * 4 + np.abs(v - 0.5) * 1.6) % 1 < 0.42) & (v > 0.14) & (v < 0.86)
    elif name == "clouds":
        a, b = (u * 2) % 1 - 0.36, v - 0.58
        d, w = np.hypot(a, b * 0.95), np.arctan2(b, a)
        on = (np.abs(d - 0.02 - 0.050 * ((w * -1 + 2.5) % TAU)) < 0.05) & (d < 0.36) | (np.abs(v - 0.30 - 0.06 * np.sin(u * 2 * TAU)) < 0.05) & ((u * 2) % 1 > 0.55)
    elif name == "lotus":
        a = ((u * 3) % 1 - 0.5) * 2
        on = (v > 0.2) & (v < 0.82) & (np.abs(a) < 0.85 * np.sqrt(np.maximum(1 - ((v - 0.82) / 0.62) ** 2, 0)) * 0.9) & (np.abs(np.abs(a) - 0.30 * (0.82 - v) / 0.62 - 0.02) > 0.07) | (v > 0.84) & (v < 0.92)
    mask = blur(on.astype(F), 0.6)
    edge = (np.abs(v - 0.045) < 0.05) | (np.abs(v - 0.955) < 0.05)
    mask = np.maximum(mask, edge.astype(F) * 0.9)
    s = Layer(h, rough=0.88)
    s.c = mix((1.0, 1.0, 1.0), (0.96, 0.88, 0.70), mask)
    s.t = 1 - mask
    s.times(0.88 + 0.2 * noise(h, W, 1.0, 130))
    s.h = mask * 1.2
    return s


def pattern(name, h):
    x, y = grid(h)
    s = weave(h, 4, 140 + PATTERNS.index(name), 0.3, 3.0)
    base = s.c.copy()
    cream = np.array((0.95, 0.88, 0.72), F)
    if name == "check":
        a, b = (x // 24) % 2, (y // 24) % 2
        s.c = base * (0.62 + 0.24 * (a + b))[..., None]
    elif name == "tartan":
        dark = lambda q: ((q % 48) < 14) * 0.5 + (np.abs((q % 48) - 31) < 3) * 0.45
        light = np.maximum(np.abs((x % 48) - 24) < 1.6, np.abs((y % 48) - 24) < 1.6)
        s.c = base * (1.08 - 0.62 * np.clip(dark(x) + dark(y), 0, 1.0) * 0.8)[..., None]
        s.c, s.t = mix(s.c, base * cream, light * 0.8), 1 - light * 0.8
    elif name == "stripe":              # runs down on hanging cloth
        on = ((x % 32) < 13).astype(F)
        s.c, s.t = mix(base, base * cream, on), 1 - on
    elif name == "squares":
        a, b = np.abs((x % 32) - 16), np.abs((y % 32) - 16)
        on = ((np.maximum(a, b) < 8) & (np.maximum(a, b) > 4)).astype(F) + (np.maximum(a, b) < 2)
        s.c, s.t = mix(base, base * cream, np.clip(on, 0, 1)), 1 - np.clip(on, 0, 1)
    elif name == "persian":             # rosettes in a raster
        a, b = (x % 48) - 24, (y % 48) - 24
        d, w = np.hypot(a, b), np.arctan2(b, a)
        flower = (d < 11 + 3.4 * np.cos(8 * w)) & (d > 4) | (d < 2.6)
        lines = (np.abs(np.abs(a) + np.abs(b) - 24) < 1.7)
        on = np.clip(flower * 1.0 + lines * 0.8, 0, 1)
        s.c, s.t = mix(base, base * cream, on), 1 - on
    elif name == "wave_cloth":
        on = (np.sin((y + 5 * np.sin(x * TAU / 64)) * TAU / 24) > 0.45).astype(F)
        s.c, s.t = mix(base, base * cream, on), 1 - on
    return s


# Pictures --------------------------------------------------------------------------------------------------------------

N = CELL * 4
_x, _y = np.meshgrid((np.arange(N, dtype=F) + 0.5) / N * 2 - 1, 1 - (np.arange(N, dtype=F) + 0.5) / N * 2)      # -1..1, y up


def disc(x=0.0, y=0.0, r=0.5, rx=None):
    return np.hypot((_x - x) / (rx or r), (_y - y) / r) < 1


def ring(r, w, x=0.0, y=0.0):
    return np.abs(np.hypot(_x - x, _y - y) - r) < w


def poly(points):
    inside = np.zeros((N, N), bool)
    n = len(points)
    for i in range(n):
        (x0, y0), (x1, y1) = points[i], points[(i + 1) % n]
        if y0 == y1:
            continue
        inside ^= ((_y >= min(y0, y1)) & (_y < max(y0, y1))) & (_x < x0 + (_y - y0) * (x1 - x0) / (y1 - y0))
    return inside


def curve(points, steps=14):
    """Smooth line through points."""
    p = np.array(points, float)
    q = np.vstack((2 * p[0] - p[1], p, 2 * p[-1] - p[-2]))
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [q[-2]]


def line(points, w, w1=None, smooth_=True):
    """A stroke; it can get thinner towards its end."""
    p = curve(points) if smooth_ else [np.array(q, float) for q in points]
    w1 = w if w1 is None else w1
    out = np.zeros((N, N), bool)
    for i, (a, b) in enumerate(zip(p, p[1:])):
        wide = w + (w1 - w) * i / max(len(p) - 1, 1)
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        c0, c1 = max(int((x0 - wide + 1) / 2 * N) - 1, 0), min(int((x1 + wide + 1) / 2 * N) + 2, N)
        r0, r1 = max(int((1 - y1 - wide) / 2 * N) - 1, 0), min(int((1 - y0 + wide) / 2 * N) + 2, N)
        if c0 >= c1 or r0 >= r1:
            continue
        xx, yy = _x[r0:r1, c0:c1], _y[r0:r1, c0:c1]
        d = b - a
        t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
        out[r0:r1, c0:c1] |= np.hypot(xx - a[0] - d[0] * t, yy - a[1] - d[1] * t) < wide
    return out


def shape(points):
    return poly([tuple(p) for p in curve(points + points[:1])[:-1]])


def turned(function, degrees):
    """The same drawing turned around the middle."""
    a = math.radians(degrees)
    x, y = _x * math.cos(a) + _y * math.sin(a), -_x * math.sin(a) + _y * math.cos(a)
    column, row = np.floor((x + 1) / 2 * N).astype(int), np.floor((1 - y) / 2 * N).astype(int)
    good = (column >= 0) & (column < N) & (row >= 0) & (row < N)
    return function()[np.clip(row, 0, N - 1), np.clip(column, 0, N - 1)] & good


def mirrored(function):
    first = function()
    return first | first[:, ::-1]


def spokes(n, inner, outer, width, phase=0.0):
    d, w = np.hypot(_x, _y), np.arctan2(_y, _x) + phase
    k = np.abs(((w * n / TAU) % 1) - 0.5) * 2         # 0 in the middle of a ray
    t = (d - inner) / (outer - inner)
    return (d > inner) & (d < outer) & (k < width * (1 - t))


def spiral(x, y, r, turns, w, start=0.0, hand=1):
    t = np.linspace(0, 1, 40)
    return line([(x + r * s ** 0.85 * math.cos(start + hand * TAU * turns * s), y + r * s ** 0.85 * math.sin(start + hand * TAU * turns * s)) for s in t], w * 0.6, w, False)


BLACK, CREAM, RED, GOLD, WHITE, BLUE, GREEN, BROWN = (.07, .06, .06), (.93, .86, .70), (.60, .12, .08), (.86, .64, .26), (.95, .93, .88), (.10, .20, .42), (.16, .32, .18), (.34, .20, .11)


def emblem(*layers, rim=None, boards=False, tint=True):
    """Layers of (mask, colour); the ground takes the colour that the recipe gives."""
    big = np.ones((N, N, 3), F)
    share = np.full((N, N), 1.0 if tint else 0.0, F)
    height, metal = np.zeros((N, N), F), np.zeros((N, N), F)
    if rim:
        layers = layers + ((np.hypot(_x, _y) > 0.885, rim),)
    for mask, colour in layers:
        big[mask] = colour
        share[mask] = 0.0
        height[mask] += 1.0
        metal[mask] = 0.75 if colour == GOLD else 0.0
    down = lambda a: a.reshape(CELL, 4, CELL, 4, *a.shape[2:]).mean(axis=(1, 3))
    s = Layer(CELL, CELL, rough=0.60)
    s.c, s.t, s.h, s.m = down(big), down(share), down(height), down(metal)
    return s


def wing(x, y, k):
    """Feathers of a wing that opens to the right."""
    out = shape([(x, y - .05 * k), (x + .10 * k, y + .10 * k), (x + .34 * k, y + .16 * k), (x + .52 * k, y + .08 * k), (x + .30 * k, y - .02 * k), (x + .12 * k, y - .12 * k)])
    for i in range(5):
        a = x + (.12 + .10 * i) * k
        out |= line([(a, y + (.06 - .01 * i) * k), (a + .05 * k, y - (.14 - .012 * i) * k)], .040 * k, .018 * k)
    return out


def lion():
    return (shape([(-.62, -.05), (-.50, .16), (-.20, .16), (.12, .20), (.30, .40), (.52, .38), (.62, .22), (.52, .10), (.42, .02), (.34, -.12), (.12, -.10), (-.20, -.08), (-.44, -.10)])
            | line([(.30, -.05), (.40, -.28), (.36, -.46), (.46, -.48)], .060, .040) | line([(.14, -.08), (.10, -.30), (.14, -.46), (.24, -.48)], .060, .040)
            | line([(-.36, -.04), (-.28, -.26), (-.40, -.46), (-.30, -.48)], .070, .040) | line([(-.52, -.02), (-.50, -.26), (-.60, -.46), (-.50, -.48)], .070, .040)
            | line([(-.60, .04), (-.78, .16), (-.72, .38), (-.58, .42)], .028, .040))


def horse():
    return (shape([(-.52, .02), (-.36, .14), (.0, .10), (.20, .16), (.34, .44), (.44, .52), (.50, .42), (.66, .30), (.62, .20), (.46, .24), (.40, .06), (.30, -.12), (.0, -.10), (-.34, -.12), (-.50, -.10)])
            | line([(.28, -.05), (.52, -.12), (.56, -.30), (.68, -.32)], .056, .034) | line([(.18, -.06), (.36, -.24), (.30, -.44)], .056, .034)
            | line([(-.40, -.02), (-.44, -.24), (-.60, -.36), (-.62, -.50)], .072, .034) | line([(-.32, -.04), (-.24, -.26), (-.38, -.44), (-.34, -.54)], .072, .034)
            | line([(-.52, .02), (-.70, .06), (-.80, -.12)], .050, .020))


def elephant():
    return (shape([(-.58, -.10), (-.56, .18), (-.30, .32), (.0, .30), (.20, .36), (.42, .30), (.50, .10), (.38, -.04), (.20, -.12), (-.20, -.12)])
            | line([(.46, .12), (.60, -.08), (.58, -.34), (.68, -.40)], .075, .035) | poly([(.44, -.02), (.72, .04), (.46, .06)])
            | line([(.22, -.05), (.24, -.48)], .080, .085) | line([(.04, -.05), (.06, -.48)], .080, .085) | line([(-.32, -.05), (-.30, -.48)], .080, .085) | line([(-.50, -.05), (-.50, -.48)], .080, .085)
            | line([(-.58, .08), (-.68, -.16)], .022, .016))


def boar():
    return (shape([(-.66, .0), (-.50, .22), (-.10, .30), (.24, .26), (.46, .10), (.70, .02), (.68, -.10), (.44, -.12), (.24, -.14), (-.10, -.08), (-.44, -.12)])
            | line([(.26, -.06), (.34, -.40)], .054, .034) | line([(.12, -.06), (.14, -.42)], .054, .034) | line([(-.34, -.04), (-.30, -.40)], .064, .034) | line([(-.52, -.04), (-.54, -.42)], .060, .034)
            | line([(.56, -.06), (.62, .12)], .024, .012) | line([(-.64, .04), (-.80, .18), (-.74, .28)], .024, .016)
            | np.logical_or.reduce([line([(x, .22 + .06 * (1 - abs(x) * 1.6)), (x - .07, .44 - .22 * abs(x + .1))], .024, .010) for x in np.linspace(-.48, .30, 11)]))


def snake():
    return line([(-.60, -.46), (-.20, -.56), (.24, -.44), (.10, -.18), (-.34, -.12), (-.40, .16), (.0, .26), (.36, .20), (.42, .46), (.16, .56)], .030, .085) | disc(.10, .56, .085, .13) | line([(.02, .56), (-.12, .60)], .016)


def owl():
    body = shape([(-.30, .28), (-.36, -.06), (-.22, -.44), (.0, -.54), (.22, -.44), (.36, -.06), (.30, .28)]) | shape([(-.36, .58), (-.20, .52), (.0, .54), (.20, .52), (.36, .58), (.36, .30), (.22, .12), (.0, .08), (-.22, .12), (-.36, .30)])
    return body | line([(-.12, -.50), (-.14, -.66)], .034) | line([(.12, -.50), (.14, -.66)], .034)


def eagle():
    left = lambda: shape([(.04, .10), (.24, .34), (.46, .52), (.74, .60), (.70, .36), (.62, .10), (.50, -.10), (.34, -.20), (.14, -.18)])
    feathers = lambda: np.logical_or.reduce([line([(.26 + .10 * i, .24 + .05 * i), (.24 + .13 * i, -.18 + .10 * i)], .012) for i in range(4)])
    return mirrored(left) & ~mirrored(feathers) | shape([(-.12, .20), (.12, .20), (.16, -.10), (.08, -.34), (-.08, -.34), (-.16, -.10)]) | disc(0, .32, .13) | poly([(.08, .36), (.30, .28), (.08, .24)]) | poly([(-.06, -.30), (.06, -.30), (.22, -.62), (-.22, -.62)])


def triskele(r=.62, w=.075):
    return np.logical_or.reduce([turned(lambda: spiral(0, .36, .30, 1.35, w, -math.pi / 2 + .2) | line([(0, 0), (.10, .06), (.06, .12)], w), a) for a in (0, 120, 240)])


def running_legs():
    one = lambda: line([(0, 0), (.04, .34), (.30, .46)], .11, .085) | line([(.30, .46), (.30, .70), (.40, .74)], .070, .045) | line([(.28, .72), (.46, .74)], .045, .035)
    return np.logical_or.reduce([turned(one, a) for a in (0, 120, 240)]) | disc(0, 0, .15)


def gorgon():
    face = disc(0, -.02, .44, .42)
    snakes = np.logical_or.reduce([turned(lambda: line([(0, .40), (.10, .54), (-.04, .64), (.06, .76)], .055, .032) | disc(.06, .78, .055), a) for a in range(-150, 180, 30)])
    eyes = mirrored(lambda: disc(.17, .10, .085, .11))
    pupils = mirrored(lambda: disc(.17, .10, .045))
    brow = mirrored(lambda: line([(.05, .20), (.20, .26), (.32, .18)], .026))
    mouth = disc(0, -.24, .10, .24)
    tongue = disc(0, -.32, .13, .08)
    nose = shape([(-.07, -.06), (0, .12), (.07, -.06), (0, -.10)])
    return ((snakes, GREEN), (face, (.86, .66, .46)), (eyes, WHITE), (pupils, BLACK), (brow, BLACK), (mouth, BLACK), (tongue, RED), (nose, (.66, .44, .30)), (np.abs(_y + .19) < .03, WHITE) if False else (mouth & (np.abs(_y + .18) < .035) & ((np.abs(_x) * 14) % 1 < .75), WHITE))


def lion_face():
    mane = np.hypot(_x, _y) < .70 + .07 * np.cos(np.arctan2(_y, _x) * 14)
    lines = spokes(28, .40, .80, .35)
    return ((mane, (.58, .32, .10)), (lines & mane, (.34, .17, .06)), (disc(0, .0, .44, .40), GOLD), (mirrored(lambda: disc(.34, .40, .12)), GOLD), (mirrored(lambda: disc(.16, .10, .055, .075)), BLACK),
            (shape([(-.12, -.08), (.12, -.08), (0, -.20)]), BLACK), (line([(0, -.18), (0, -.28)], .018) | mirrored(lambda: line([(0, -.28), (.12, -.32), (.20, -.24)], .020)), BLACK), (mirrored(lambda: line([(.06, .22), (.20, .24)], .022)), (.34, .17, .06)))


def bolt():
    one = lambda: shape([(0, .10), (.055, .55), (0, .92), (-.055, .55)]) | line([(.10, .16), (.16, .36), (.08, .48), (.16, .64), (.11, .78)], .022, .012) | line([(-.10, .16), (-.16, .36), (-.08, .48), (-.16, .64), (-.11, .78)], .022, .012)
    return one() | turned(one, 180)


def rosette(n, r, core=.12):
    d, w = np.hypot(_x, _y), np.arctan2(_y, _x)
    k = np.abs(np.cos(w * n / 2))
    return (d < r * (0.62 + 0.38 * k)) & (d > core * 1.3) & (k > .22) | (d < core)


def wheel(n, r, w=.045):
    k = np.abs((np.arctan2(_y, _x) * n / TAU) % 1 - .5) * 2
    d = np.hypot(_x, _y)
    return ring(r, w * 1.4) | (d < r) & (np.abs(np.sin(np.arctan2(_y, _x) * n / 2)) * d < w * .8) & (k > .0) | disc(0, 0, .13)


def winged_disc():
    side = lambda: np.logical_or.reduce([shape([(.10, .12 - .10 * i), (.40, .16 - .085 * i), (.82 - .13 * i, .10 - .08 * i), (.40, .07 - .09 * i), (.10, .04 - .10 * i)]) for i in range(4)])
    return mirrored(side) | ring(.13, .04, 0, .04) | poly([(-.10, -.18), (.10, -.18), (.24, -.56), (-.24, -.56)]) & (((_y * 9) % 1) > .22) | disc(0, .30, .10) | poly([(-.05, .12), (.05, .12), (.05, .30), (-.05, .30)])


def tanit():
    return poly([(0, .16), (.42, -.56), (-.42, -.56)]) | line([(-.44, .16), (.44, .16)], .045, None, False) | mirrored(lambda: line([(.44, .16), (.44, .30)], .045, None, False)) | disc(0, .42, .19)


def palm():
    crown = np.logical_or.reduce([line([(0, .20), (.24 * math.cos(a) * 1.1, .20 + .34 * math.sin(a) + .06), (.62 * math.cos(a), .16 + .46 * math.sin(a) - .10)], .050, .016) for a in np.linspace(-.35, math.pi + .35, 9)])
    return crown | line([(0, .20), (.02, -.20), (-.02, -.66)], .055, .080) | mirrored(lambda: disc(.12, .06, .07))


def anchor():
    return line([(0, .42), (0, -.58)], .055, None, False) | ring(.13, .045, 0, .56) | line([(-.28, .28), (.28, .28)], .045, None, False) | mirrored(lambda: line([(0, -.60), (.32, -.48), (.50, -.14)], .060, .050) | poly([(.36, -.16), (.64, -.16), (.54, .06)]))


def horus():
    return (line([(-.60, .10), (-.24, .30), (.20, .28), (.58, .06)], .035) | line([(-.60, .10), (-.20, -.10), (.24, -.08), (.58, .06), (.80, .04)], .035) | disc(0, .11, .15) | line([(-.62, .30), (-.20, .52), (.30, .46), (.64, .28)], .050, .035)
            | line([(-.10, -.10), (-.14, -.44)], .040, .028) | line([(.12, -.10), (.02, -.36), (.30, -.56), (.50, -.44), (.42, -.34)], .036, .024))


def cloud_scroll():
    one = lambda: spiral(.28, .28, .24, 1.3, .050, 2.4) | line([(.28, .52), (.0, .56), (-.30, .40), (-.62, .46)], .050, .022) | line([(.04, .54), (-.10, .72), (-.30, .70)], .036, .016)
    return one() | turned(one, 180) | turned(one, 90) | turned(one, 270)


def dragon_face():
    parts = lambda: (spiral(.44, .46, .20, 1.2, .045, -1.6) | line([(.06, .20), (.24, .32), (.50, .20)], .055, .030) | line([(.10, -.18), (.30, -.10), (.52, -.24), (.50, -.44)], .050, .024) | line([(.14, -.30), (.16, -.52)], .045, .010) | line([(.32, -.30), (.34, -.46)], .035, .010) | line([(.60, .10), (.76, -.06), (.66, -.24)], .040, .020))
    return mirrored(parts) | shape([(-.08, .10), (0, .34), (.08, .10), (.12, -.10), (0, -.18), (-.12, -.10)])


def peacock():
    return disc(0, .06, .56, .42), disc(0, .0, .42, .32), disc(0, -.06, .26, .22), disc(0, -.10, .13, .12)


def emblems():
    d, w = np.hypot(_x, _y), np.arctan2(_y, _x)
    chequer = ((np.floor(_x * 5) + np.floor(_y * 5)) % 2) > 0
    boards = np.abs((_x * 4) % 1 - .5) > .46
    out = [
        emblem(*gorgon(), rim=GOLD),                                                                                                    # 0
        emblem((line([(-.46, -.62), (0, .62), (.46, -.62)], .105, None, False), WHITE), rim=GOLD),
        emblem((owl(), WHITE), (mirrored(lambda: disc(.16, .34, .115)), BLACK), (mirrored(lambda: disc(.16, .34, .060)), GOLD), (poly([(-.05, .26), (.05, .26), (0, .12)]), GOLD), (np.logical_or.reduce([line([(x, y), (x + .04, y - .05), (x + .08, y)], .012) for x in (-.22, -.06, .10) for y in (-.04, -.18, -.32)]), BLACK), rim=GOLD),
        emblem((spokes(16, .16, .80, .62), GOLD), (disc(0, 0, .20), GOLD), rim=GOLD),
        emblem((running_legs(), CREAM), rim=GOLD),
        emblem((horse(), WHITE), rim=GOLD),                                                                                             # 5
        emblem((snake(), GREEN), rim=GOLD),
        emblem((ring(.72, .035) | ring(.50, .030), CREAM), ((d > .54) & (d < .68) & (((w * 12 / TAU) % 1 - .5) * 2 * .14 + .61 > d), CREAM), (rosette(8, .42), CREAM), rim=GOLD),
        emblem(*lion_face(), rim=GOLD),
        emblem((bolt(), GOLD), (mirrored(lambda: wing(.16, .10, 1.15)), GOLD), (turned(lambda: mirrored(lambda: wing(.16, .10, 1.15)), 180), GOLD)),
        emblem((eagle(), GOLD), (mirrored(lambda: np.logical_or.reduce([disc(.72 * math.cos(a), .72 * math.sin(a) - .05, .055, .09) for a in np.linspace(-1.3, .7, 9)])), GREEN)),   # 10
        emblem((disc(0, 0, .56) & ~disc(.0, .22, .50), GOLD), (turned(lambda: spokes(8, .0, .26, .8), 0) & (d < .30), GOLD), rim=GOLD),
        emblem((mirrored(lambda: wing(.10, .06, 1.35)), WHITE), (disc(0, 0, .12), WHITE)),
        emblem((triskele(), CREAM), rim=BROWN),
        emblem((spiral(0, .36, .32, 1.6, .055, -math.pi / 2) | turned(lambda: spiral(0, .36, .32, 1.6, .055, -math.pi / 2), 180), CREAM), (mirrored(lambda: spiral(.50, .0, .20, 1.3, .036, math.pi)), CREAM)),
        emblem((boar(), CREAM), rim=BROWN),                                                                                             # 15
        emblem((np.abs(np.sin(w * 2)) < np.abs(np.sin(w * 2 + 3 * d)) * .55, CREAM), (disc(0, 0, .16), CREAM), rim=BROWN),
        emblem((np.logical_or.reduce([turned(lambda: ring(.30, .045, 0, .32), a) for a in (0, 90, 180, 270)]), CREAM), (ring(.74, .035), CREAM)),
        emblem((mirrored(lambda: line([(.08, .0), (.30, .30), (.20, .62), (.50, .72)], .080, .020) | line([(.08, .0), (.36, -.10), (.44, -.42), (.24, -.62)], .080, .020) | disc(.52, .30, .09)), CREAM)),
        emblem(((w > 0) & (w < math.pi / 2) | (w < -math.pi / 2), CREAM), (ring(.80, .03), BLACK)),
        emblem((np.sin(w * 6 + 5 * d) > .15, CREAM), (disc(0, 0, .20), BLACK), rim=BROWN),                                              # 20
        emblem((ring(.62, .055) | line([(-.62, 0), (.62, 0)], .050, None, False) | line([(0, -.62), (0, .62)], .050, None, False), BLACK), (np.logical_or.reduce([disc(.32 * a, .32 * b, .08) for a in (-1, 1) for b in (-1, 1)]), BLACK)),
        emblem((_x + _y * .0 > 0, BLACK), rim=BROWN),
        emblem((np.abs(np.abs(_x) - np.abs(_y)) < .10, WHITE), (ring(.40, .045), WHITE)),
        emblem((tanit(), GOLD), rim=GOLD),
        emblem((palm(), GREEN), rim=GOLD),                                                                                              # 25
        emblem((disc(0, .02, .52) & ~disc(0, .22, .46), WHITE), (disc(0, .30, .17), GOLD), rim=GOLD),
        emblem((shape([(-.36, -.60), (-.30, -.10), (-.16, .24), (-.04, .52), (.06, .62), (.12, .46), (.30, .26), (.48, .0), (.40, -.12), (.22, -.06), (.10, -.04), (.16, -.30), (.24, -.60)]), WHITE), (line([(-.36, -.40), (-.34, .05), (-.16, .40)], .050, .035), GOLD), (disc(.12, .22, .035), BLACK), rim=GOLD),
        emblem((winged_disc(), GOLD)),
        emblem((rosette(12, .62), WHITE), (disc(0, 0, .17), GOLD), (ring(.76, .035), GOLD)),
        emblem(((np.abs((_x * 3.2) % 1 - .5) + np.abs((_y * 3.2) % 1 - .5)) < .34, CREAM), ((np.abs((_x * 3.2) % 1 - .5) + np.abs((_y * 3.2) % 1 - .5)) < .16, RED), (np.maximum(np.abs(_x) * 1.75, np.abs(_y)) > .93, BROWN)),    # 30
        emblem((spokes(12, .26, .72, .55), GOLD), (ring(.26, .045), GOLD), (disc(0, 0, .14), GOLD)),
        emblem((eagle(), GOLD), rim=GOLD),
        emblem((horus(), BLACK), rim=GOLD),
        emblem((np.logical_or.reduce([line([(0, -.40), (.30 * k, -.05), (.52 * k, .40)], .105 - .02 * abs(k), .010) for k in (-1, -.5, 0, .5, 1)]), WHITE), (line([(-.30, -.44), (.30, -.44)], .06), BLUE), (line([(0, -.46), (0, -.78)], .045), GREEN)),
        emblem((anchor(), GOLD), rim=GOLD),                                                                                             # 35
        emblem((elephant(), WHITE), rim=GOLD),
        emblem((noise(N, N, 2.2, 5, lowest=8.0) > .53, (.26, .14, .08)), (line([(0, -.90), (0, .90)], .035, None, False), BROWN)),
        emblem((lion(), GOLD), rim=BROWN),
        emblem((np.abs((_y * 2.2 + np.abs(_x) * 1.4) % 1 - .5) < .20, CREAM), (np.abs(_x) < .05, BLACK)),
        emblem((wheel(16, .62, .030), GOLD), (ring(.76, .02), GOLD)),                                                                   # 40
        emblem(*zip(peacock(), (GREEN, GOLD, (.10, .45, .52), BLUE))),
        emblem((ring(.24, .045, -.30, -.20) & (_y > -.20) | ring(.24, .045, .30, -.20) & (_y > -.20) | ring(.24, .045, 0, .10) & (_y > .10) | line([(-.60, -.22), (.60, -.22)], .040, None, False) | line([(-.24, .10), (.24, .10)], .040, None, False), CREAM), (disc(0, .52, .18) & ~disc(0, .60, .16), CREAM), (line([(-.5, -.44), (-.25, -.52), (0, -.44), (.25, -.52), (.5, -.44)], .030), CREAM)),
        emblem((cloud_scroll(), CREAM), (ring(.88, .03), CREAM)),
        emblem((dragon_face(), GOLD)),
        emblem((np.minimum(np.abs((_x * 3 + _y * 3) % 1 - .5), np.abs((_x * 3 - _y * 3) % 1 - .5)) < .06, BLACK), (np.hypot((_x * 3 + _y * 3) % 1 - .0 if False else ((_x * 3) % 1 - .5), (_y * 3) % 1 - .5) < .10, GOLD)),   # 45
        emblem((np.logical_or.reduce([turned(lambda: shape([(0, .06), (.20, .34), (0, .74), (-.20, .34)]), a) for a in (0, 90, 180, 270)]), CREAM), (disc(0, 0, .16), CREAM), rim=BROWN),
        emblem((np.logical_or.reduce([ring(r, .030) for r in (.28, .42, .56, .70)]) & (np.abs(np.sin(w * 2)) > .30), CREAM), rim=BROWN),
        emblem((np.logical_or.reduce([turned(lambda: spiral(0, .54, .20, 1.3, .036, -math.pi / 2), a) for a in range(0, 360, 60)]), RED), (ring(.24, .035), RED), rim=BROWN),
        emblem((ring(.74, .030) | ring(.62, .015), CREAM), rim=GOLD),
        emblem((boards, (.20, .13, .08)), rim=BROWN),                                                                                   # 50
        emblem((np.abs(np.abs(d - .80)) < .012, BLACK), (np.logical_or.reduce([disc(.80 * math.cos(a), .80 * math.sin(a), .035) for a in np.linspace(0, TAU, 25)]), GOLD), (disc(0, 0, .22) & ~disc(0, 0, .17), GOLD)),
    ]
    for i, s in enumerate(out):
        worn = noise(CELL, CELL, 1.4, 500 + i, lowest=16.0)
        scratch = smooth(.70, .80, noise(CELL, CELL, .8, 600 + i, (3.0, 1.0) if i % 2 else (1.0, 3.0), lowest=16.0))
        s.c = mix(s.c, np.array((.52, .40, .28), F), scratch * .40)
        s.times(.80 + .34 * worn)
        s.h = s.h * .9 + worn * .6 - scratch * .5
        s.r = .46 + .30 * worn
    return out


# Faces -----------------------------------------------------------------------------------------------------------------


def face(kind):
    """The whole head unrolled: x 0 is the face, the ears lie at -0.5 and 0.5; y is the height."""
    female = kind in (4, 5, 6, 9)
    old = {1: .8, 2: .5, 6: .9, 10: .4}.get(kind, 0.12)
    layers = Layer(N, N, rough=.6)
    c = layers.c
    def tone(mask, colour, share=1.0):
        nonlocal c
        c = mix(c, np.array(colour, F), np.clip(mask, 0, 1) * share)
    soft = lambda x, y, rx, ry: np.exp(-(((_x - x) / rx) ** 2 + ((_y - y) / ry) ** 2))
    both = lambda x, y, rx, ry: soft(x, y, rx, ry) + soft(-x, y, rx, ry)
    b = lambda m, s=2.0: blur(m.astype(F), s)
    asian, kohl = kind in (8, 9), kind in (5, 7)
    EX, EY = .115, .02          # eyes
    # Warm cheeks, nose and ears, shaded sockets.
    tone(both(.20, -.20, .10, .12), (1.0, .72, .64), .50 if female else .38)
    tone(soft(0, -.16, .055, .07), (1.0, .76, .68), .45)
    tone(both(.50, -.05, .07, .16), (1.0, .72, .64), .45)
    tone(both(EX, EY + .02, .085, .075), (.70, .52, .46), .55)
    tone(soft(0, -.29, .06, .025), (.70, .50, .44), .40)
    if not female and kind not in (4,):
        tone(smooth(-.12, -.50, _y) * smooth(.58, .40, np.abs(_x)) * (1 - soft(0, -.36, .10, .05)), (.72, .68, .68), .34)      # shaved
    # Eyes: white, iris, pupil, lid and lashes.
    high = .036 if asian else (.052 if female else .044)
    wide = .070
    slant = .012 if asian else .004
    eye = mirrored(lambda: ((_x - EX) / wide) ** 2 + ((_y - EY - slant * (_x - EX) / wide) / high) ** 2 < 1)
    iris = mirrored(lambda: disc(EX, EY - .002, .036, .028)) & eye
    tone(b(eye), (.95, .92, .88))
    tone(b(iris), {0: (.30, .20, .12), 3: (.28, .42, .52), 4: (.26, .32, .20), 6: (.32, .36, .34), 11: (.30, .42, .50)}.get(kind, (.22, .13, .08)))
    tone(b(mirrored(lambda: disc(EX, EY - .002, .017, .013)) & eye), (.04, .03, .03))
    tone(b(mirrored(lambda: disc(EX - .010, EY + .012, .008, .006)), 1.0), (1, 1, 1), .9)
    lid = mirrored(lambda: line([(EX - wide * 1.02, EY - slant), (EX - .03, EY + high * .86), (EX + .03, EY + high * .92), (EX + wide * 1.10, EY + slant + .004)], .011 if not kohl else .017, .009 if not kohl else .014))
    tone(b(lid), (.10, .07, .06), .95 if female or kohl else .78)
    low = mirrored(lambda: line([(EX - wide, EY - slant), (EX, EY - high * 1.0), (EX + wide, EY + slant)], .005 if not kohl else .011))
    tone(b(low), (.30, .18, .14) if not kohl else (.08, .06, .06), .55 if not kohl else .9)
    if kohl:
        tone(b(mirrored(lambda: line([(EX + wide, EY), (EX + wide + .055, EY + .012)], .010, .004))), (.08, .06, .06), .9)
    # Brows.
    angry = .020 if kind in (2, 3, 10) else 0.0
    brow = mirrored(lambda: line([(EX - .070, EY + .086 - angry), (EX + .005, EY + .112), (EX + .080, EY + .084)], .012 if female else .021, .005 if female else .009))
    tone(b(brow, 2.5), (.16, .11, .08) if kind != 11 else (.45, .32, .18), .85)
    # Nose: sides and nostrils.
    tone(b(mirrored(lambda: line([(.030, .04), (.030, -.10), (.046, -.17)], .012)), 6), (.72, .52, .45), .45)
    tone(b(mirrored(lambda: disc(.026, -.196, .010, .014))), (.32, .18, .14), .85)
    # Mouth.
    my = -.345
    lips = shape([(-.095, my), (-.035, my + .032), (0, my + .022), (.035, my + .032), (.095, my), (.04, my - .036), (-.04, my - .036)])
    tone(b(lips, 3), (.80, .34, .30) if female else (.80, .50, .44), .85 if female else .62)
    smile = .012 if kind in (0, 4, 11) else -.004
    tone(b(line([(-.098, my + smile), (-.04, my), (.04, my), (.098, my + smile)], .007)), (.30, .13, .11), .9)
    # Age.
    if old > .1:
        for y in (.27, .33, .39):
            tone(b(line([(-.20, y - .01), (0, y + .008), (.20, y - .01)], .006), 3), (.62, .44, .38), old * .8)
        tone(b(mirrored(lambda: line([(.062, -.17), (.115, -.26), (.120, -.35)], .008)), 4), (.60, .42, .36), old)
        tone(b(mirrored(lambda: line([(EX + .085, EY + .02), (EX + .135, EY + .04)], .005) | line([(EX + .085, EY - .01), (EX + .135, EY - .02)], .005)), 2), (.60, .42, .36), old)
        tone(both(EX, EY - .075, .06, .022), (.66, .48, .44), old * .7)
    if kind == 3:                       # blue paint of the Britons
        paint = np.logical_or.reduce([mirrored(lambda: spiral(.27, -.17, .075, 1.3, .011, 1.0)), mirrored(lambda: line([(.10, -.06), (.22, -.03), (.36, .06)], .013, .007)), line([(0, .20), (0, .46)], .014), mirrored(lambda: line([(.05, .22), (.12, .34), (.10, .46)], .012, .006))])
        tone(b(paint, 2.5), (.10, .22, .55), .85)
    if kind == 10:                      # scar and dirt
        tone(b(line([(-.20, .10), (-.17, -.02), (-.21, -.20)], .008), 2), (.92, .55, .50), .9)
        tone(smooth(.55, .75, noise(N, N, 1.6, 77, lowest=8.0)), (.60, .48, .38), .5)
    if kind == 9:
        tone(both(.20, -.18, .085, .08), (1.0, .55, .52), .45)
    layers.c = c * (0.94 + 0.10 * noise(N, N, 1.2, 700 + kind, lowest=8.0))[..., None]
    layers.t[b(eye) > .5] = 0.25
    layers.h = -b(lid, 3) * 1.2 + b(brow, 3) * 1.0 + b(lips, 5) * 1.2 - b(line([(-.098, my + smile), (-.04, my), (.04, my), (.098, my + smile)], .007), 3) * 2
    layers.r = np.where(b(eye) > .5, .22, .60).astype(F) - .15 * b(lips, 3)
    down = lambda a: a.reshape(CELL, 4, CELL, 4, *a.shape[2:]).mean(axis=(1, 3))
    small = Layer(CELL, CELL)
    small.c, small.t, small.h, small.r, small.m = down(layers.c), down(layers.t), down(layers.h), down(layers.r), down(layers.m)
    small.relief = .8
    return small


FACES = 12
EMBLEMS = 52


def bake(s, wrap):
    """Colour and tint; normal, roughness and metal. Recesses get darker."""
    height = s.h
    pad = lambda a, n, axis: np.roll(a, n, axis)
    dx = (pad(height, -1, 1) - pad(height, 1, 1)) * .5 * s.relief
    dy = (pad(height, -1, 0) - pad(height, 1, 0)) * .5 * s.relief
    if not wrap:
        dx[:, (0, -1)] = 0
    dy[(0, -1), :] = 0
    n = np.dstack((-dx, dy, np.ones_like(dx)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.dstack((np.clip(s.c, 0, 1), np.clip(s.t, 0, 1))), np.dstack((n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.clip(s.r, .05, 1), np.clip(s.m, 0, 1)))


def strip(name):
    h = STRIPS[name][1]
    if name.startswith("border_"):
        s = border(name[7:], h)
    elif name in PATTERNS:
        s = pattern(name, h)
    else:
        s = globals()[name](h)
    # The same brightness everywhere, so that no garment is blotchy and the colours of the recipes stay true.
    if name == "hide":
        return bake(s, True)
    light = s.c.mean(axis=2)
    around = np.tile(light, (3, 1)) if h < 100 else np.vstack((light[::-1], light, light[::-1]))
    s.c = s.c * (0.80 / np.maximum(blur(around, 60)[h:2 * h], .05))[..., None]
    return bake(s, True)


def main(out):
    os.makedirs(out, exist_ok=True)
    colour, normal = np.ones((SHEET, SHEET, 4), F), np.full((SHEET, SHEET, 4), .5, F)
    with ThreadPoolExecutor(4) as pool:
        for name, (a, b) in zip(STRIPS, pool.map(strip, STRIPS)):
            first, h = STRIPS[name]
            colour[first:first + h], normal[first:first + h] = a, b
    with ThreadPoolExecutor(4) as pool:
        faces = pool.map(face, range(FACES))
        shields = pool.submit(emblems)
        pictures = list(faces) + shields.result()
    assert len(pictures) == FACES + EMBLEMS == 64, len(pictures)
    for i, s in enumerate(pictures):
        a, b = bake(s, False)
        y, x = CELLS_FROM + (i // 16) * CELL, (i % 16) * CELL
        colour[y:y + CELL, x:x + CELL], normal[y:y + CELL, x:x + CELL] = a, b
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda job: write_png(os.path.join(out, job[0]), job[1]), (("people_colour.png", colour), ("people_normal.png", normal))))
    return colour, normal


if __name__ == "__main__":
    colour, normal = main(sys.argv[1])
    if len(sys.argv) > 2:
        write_png(sys.argv[2] + "_cells.png", colour[CELLS_FROM:, :, :3][::2, ::2])
        write_png(sys.argv[2] + "_strips.png", colour[:CELLS_FROM, :1400, :3][::2, ::1])
        write_png(sys.argv[2] + "_normal.png", normal[:CELLS_FROM, :1400, :3][::2, ::1])
    print("SHEET written")
