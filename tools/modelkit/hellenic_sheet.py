"""Procedural 4096x4096 trim sheet shared by all Hellenic buildings. Run inside Blender (needs numpy):

    blender --background --python hellenic_sheet.py -- <output folder>

Strips repeat horizontally, 200 pixels are 1 game unit. Writes base colour (alpha 0 = player colour),
normal map (alpha = height for parallax) and specular map.
"""
import os
import struct
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

SIZE = 4096
PIXELS = 200.0
# name: (first pixel row from the top, height in pixels)
STRIPS = {"wall": (0, 1280), "socle": (1280, 512), "clay": (1792, 512), "wood": (2304, 384), "stone": (2688, 384),
          "frieze": (3072, 160), "panel": (3232, 512), "leaf": (3744, 128), "player": (3872, 160), "dark": (4032, 64)}
CLAY_PATCHES = 32       # 128 pixels each
LEAF_PATCHES = 64       # 64 pixels each: 0-39 leaves, 40-55 pink blossom, 56-63 yellow and white blossom
PANELS = ("mosaic", "vase_black", "vase_red", "shield_sun", "shield_whirl", "door", "paving", "rug")    # 512 pixels each
F = np.float32


def noise(h, w, beta, seed, stretch=(1.0, 1.0), lowest=2.0):
    """Tileable 1/f noise, 0..1 with mean 0.5. Larger stretch values elongate along that axis."""
    fy = np.fft.fftfreq(h)[:, None] * SIZE * stretch[1]
    fx = np.fft.rfftfreq(w)[None, :] * SIZE * stretch[0]
    spectrum = np.fft.rfft2(np.random.default_rng(seed).standard_normal((h, w), dtype=F)) / np.maximum(np.hypot(fx, fy), lowest) ** beta
    spectrum[0, 0] = 0
    n = np.fft.irfft2(spectrum, s=(h, w)).astype(F)
    return np.clip(0.5 + 0.2 * n / n.std(), 0, 1)


def blur(a, sigma):
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy)), s=(h, w)).astype(F)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return np.asarray(a, dtype=F) * (1 - t) + np.asarray(b, dtype=F) * t


def cavity(colour, height, strength=1.5):
    """Darken recesses and lighten raised edges so that relief stays readable from far away."""
    relief = 0.6 * (height - blur(height, 14)) + 0.9 * (height - blur(height, 3))
    return colour * np.clip(1 + strength * relief, 0.3, 1.5)[..., None]


def masonry(h, w, seed, course, width, radius, split=0.25, wobble=24):
    """Coursed rubble. Returns joint distance 0..1 and three random values that are constant per stone."""
    rng = np.random.default_rng(seed)
    edges = [0]
    while edges[-1] < h - course[1] - course[0]:
        edges.append(edges[-1] + int(rng.integers(*course)))
    edges = np.array(edges + [h])
    y, x = np.mgrid[0:h, 0:w].astype(F)
    y = (y + (noise(h, w, 1.5, seed + 1) - 0.5) * wobble + (noise(h, w, 0.9, seed + 3) - 0.5) * 7) % h
    x = (x + (noise(h, w, 1.5, seed + 2) - 0.5) * wobble + (noise(h, w, 0.9, seed + 4) - 0.5) * 7) % w
    row = np.searchsorted(edges, y, side="right") - 1
    joint, tone, light, tilt = (np.zeros((h, w), F) for _ in range(4))
    for r in range(len(edges) - 1):
        area = row == r
        xs, ys = x[area], y[area]
        cuts = np.concatenate(([0], np.cumsum(rng.uniform(*width, int(2 * w / sum(width)) + 1))))
        cuts *= w / cuts[-1]
        n = len(cuts) - 1
        c = np.clip(np.searchsorted(cuts, xs, side="right") - 1, 0, n - 1)
        y0, y1 = np.full(len(xs), edges[r], F), np.full(len(xs), edges[r + 1], F)
        halves = rng.random(n) < split
        middle = edges[r] + (edges[r + 1] - edges[r]) * rng.uniform(0.38, 0.62, n)
        lower = halves[c] & (ys > middle[c])
        y1 = np.where(halves[c] & ~lower, middle[c], y1)
        y0 = np.where(lower, middle[c], y0)
        k = c + n * lower
        size = rng.uniform(*radius, 2 * n)[k]
        dx, dy = np.minimum(xs - cuts[c], cuts[c + 1] - xs), np.minimum(ys - y0, y1 - ys)
        joint[area] = np.clip((size - np.hypot(np.maximum(size - dx, 0), np.maximum(size - dy, 0))) / size, 0, 1)
        tone[area], light[area] = rng.random(2 * n)[k], rng.random(2 * n)[k]
        tilt[area] = rng.uniform(-1, 1, 2 * n)[k] * ((xs - cuts[c]) / (cuts[c + 1] - cuts[c]) - 0.5) \
            + rng.uniform(-1, 1, 2 * n)[k] * ((ys - y0) / np.maximum(y1 - y0, 1) - 0.5)
    return joint, tone, light, tilt


STONES = np.array([(0.74, 0.66, 0.51), (0.68, 0.59, 0.45), (0.71, 0.59, 0.42), (0.64, 0.58, 0.48), (0.77, 0.71, 0.58),
                   (0.66, 0.51, 0.36), (0.61, 0.57, 0.50), (0.70, 0.63, 0.52)], F)


def stonework(h, w, seed, **layout):
    joint, tone, light, tilt = masonry(h, w, seed, **layout)
    rough, fine, grain = noise(h, w, 1.3, seed + 5), noise(h, w, 0.8, seed + 6), noise(h, w, 0.35, seed + 7)
    face = smooth(0.12, 0.75, joint)
    height = face * (0.52 + 0.22 * light + 0.30 * tilt) + (rough - 0.5) * 0.30 * face + (fine - 0.5) * 0.12 + (grain - 0.5) * 0.03
    colour = STONES[(tone * len(STONES)).astype(int) % len(STONES)] * (0.80 + 0.32 * light)[..., None]
    colour = colour * (0.72 + 0.56 * rough[..., None]) * (0.88 + 0.24 * fine[..., None])
    colour = mix(colour, (0.50, 0.32, 0.18), smooth(0.66, 0.90, fine) * 0.45)
    colour = mix(colour, (0.80, 0.78, 0.70), smooth(0.70, 0.88, noise(h, w, 1.0, seed + 8)) * 0.40)
    mortar = np.array((0.74, 0.66, 0.52), F) * (0.70 + 0.4 * fine[..., None])
    return mix(mortar, colour, face), height, joint


def moss(colour, height, where, seed):
    h, w = height.shape
    tuft = smooth(0.0, 0.10, where + (noise(h, w, 0.9, seed) - 0.5) * 0.9 - 0.62) * smooth(0.60, 0.78, noise(h, w, 1.4, seed + 1))
    green = mix((0.27, 0.29, 0.14), (0.46, 0.46, 0.24), noise(h, w, 0.6, seed + 2))
    return mix(colour, green, tuft * 0.7), height + tuft * 0.18


def strip_wall(h, w):
    stone, relief, joint = stonework(h, w, 100, course=(24, 58), width=(34, 118), radius=(12, 26), split=0.14, wobble=46)
    down = np.linspace(0, 1, h, dtype=F)[:, None]
    broad, medium, fine, grain = noise(h, w, 1.7, 1), noise(h, w, 1.1, 2), noise(h, w, 0.7, 3), noise(h, w, 0.3, 4)
    wanted = 0.66 - 0.52 * smooth(0.48, 1.0, down) - 0.10 * smooth(0.10, 0.0, down)
    cover = smooth(0.0, 0.13, wanted - (0.6 * broad + 0.4 * medium) - 0.20 * (relief - 0.45))
    plaster = mix((0.90, 0.82, 0.66), (0.81, 0.67, 0.45), smooth(0.30, 0.80, medium))
    plaster = mix(plaster, (0.86, 0.76, 0.64), smooth(0.5, 0.9, noise(h, w, 1.6, 5)) * 0.7)
    plaster = plaster * (0.86 + 0.28 * fine[..., None]) * (0.96 + 0.08 * grain[..., None])
    plaster = mix(plaster, (0.60, 0.43, 0.27), smooth(0.68, 0.86, noise(h, w, 0.85, 6)) * 0.55)
    crack = smooth(0.006, 0.001, np.abs(noise(h, w, 2.1, 7) - 0.5)) * smooth(0.55, 0.70, noise(h, w, 1.8, 8))
    coat = 0.60 + 0.30 * relief + (medium - 0.5) * 0.14 + (fine - 0.5) * 0.10 - 0.30 * crack
    colour, height = mix(stone, plaster, cover), relief * (1 - cover) + coat * cover
    rim = smooth(0.02, 0.35, cover) * smooth(0.95, 0.45, cover)
    colour = mix(colour, (0.93, 0.89, 0.79), rim * 0.45)
    drips = noise(h, w, 1.2, 9, stretch=(1.0, 16.0))
    colour = mix(colour, (0.36, 0.30, 0.22), smooth(0.56, 0.92, drips) * 0.55 * smooth(0.75, 0.0, down))
    colour = mix(colour, (0.42, 0.34, 0.23), smooth(0.70, 1.0, down + (medium - 0.5) * 0.4) * 0.45)
    colour = colour * (1 - 0.5 * crack[..., None] * cover[..., None])
    colour, height = moss(colour, height, smooth(0.62, 1.0, down) * 0.8 + 0.25 * (1 - joint), 10)
    return cavity(colour, height), height


def strip_socle(h, w):
    colour, height, joint = stonework(h, w, 200, course=(50, 104), width=(70, 220), radius=(20, 44), split=0.16, wobble=60)
    colour = mix(colour, colour.mean(axis=2, keepdims=True) * np.array((0.98, 0.97, 0.90), F), 0.35) * 0.92
    colour, height = moss(colour, height, 0.45 + 0.35 * (1 - joint), 210)
    return cavity(colour, height), height


def strip_clay(h, w):
    rng = np.random.default_rng(5)
    palette = np.array([(0.74, 0.45, 0.27), (0.80, 0.58, 0.35), (0.62, 0.33, 0.20), (0.78, 0.59, 0.40), (0.46, 0.26, 0.18),
                        (0.70, 0.38, 0.23), (0.76, 0.52, 0.33), (0.38, 0.25, 0.19)], F)
    order = np.concatenate([rng.permutation(len(palette)) for _ in range(CLAY_PATCHES // len(palette))])
    tint = palette[order] * rng.uniform(0.88, 1.10, (CLAY_PATCHES, 1))
    each = w // CLAY_PATCHES
    colour = np.repeat(tint, each, axis=0)[None].astype(F) * np.ones((h, 1, 1), F)
    broad, medium, fine, grain = noise(h, w, 1.5, 6), noise(h, w, 1.0, 7), noise(h, w, 0.6, 8), noise(h, w, 0.2, 9)
    colour = colour * (0.66 + 0.68 * broad[..., None]) * (0.90 + 0.2 * fine[..., None]) * (0.97 + 0.06 * grain[..., None])
    colour = mix(colour, (0.88, 0.70, 0.46), smooth(0.60, 0.85, medium) * 0.45)
    colour = mix(colour, (0.20, 0.14, 0.11), smooth(0.62, 0.90, noise(h, w, 1.3, 11)) * 0.60)
    colour = mix(colour, (0.66, 0.66, 0.50), smooth(0.68, 0.76, noise(h, w, 1.05, 12)) * 0.65)
    colour = mix(colour, (0.80, 0.62, 0.20), smooth(0.80, 0.85, noise(h, w, 0.95, 13)) * 0.6)
    return cavity(colour, fine * 0.6 + medium * 0.4, 0.9), 0.5 + (medium - 0.5) * 0.3 + (fine - 0.5) * 0.35


def strip_wood(h, w, planks=6):
    rng = np.random.default_rng(14)
    y, x = np.mgrid[0:h, 0:w].astype(F)
    each = h // planks
    ring = np.zeros((h, w), F)
    for p in range(planks):
        for _ in range(9):
            kx, ky, size = int(rng.integers(80, w - 80)), p * each + rng.uniform(14, each - 14), rng.uniform(5, 11)
            area = (slice(p * each, (p + 1) * each), slice(kx - 80, kx + 80))
            d = np.hypot((x[area] - kx) / 2.6, y[area] - ky) / size
            ring[area] += np.exp(-d * d * 0.9) * 1.1 + 0.35 * np.cos(d * 7) * np.exp(-d * 0.9)
    grain, fibre = noise(h, w, 1.1, 15, stretch=(26, 1)), noise(h, w, 0.6, 16, stretch=(60, 1))
    split = smooth(0.020, 0.004, np.abs(noise(h, w, 1.9, 17, stretch=(50, 1)) - 0.5)) * smooth(0.5, 0.7, noise(h, w, 1.5, 18))
    tone = rng.uniform(0.80, 1.16, planks)[(y // each).astype(int)][..., None]
    gap = smooth(0, 5, np.minimum(y % each, each - y % each))
    colour = mix((0.30, 0.20, 0.12), (0.64, 0.47, 0.30), np.clip(grain * 1.1 - 0.4 * ring, 0, 1)) * tone * (0.76 + 0.48 * fibre[..., None])
    colour = mix(colour, (0.58, 0.55, 0.47), smooth(0.50, 0.85, noise(h, w, 1.5, 19)) * 0.50)
    colour = colour * (1 - 0.65 * split[..., None]) * (0.3 + 0.7 * gap[..., None])
    height = gap * (0.45 + 0.30 * grain + 0.25 * fibre - 0.45 * split - 0.1 * ring)
    return cavity(colour, height, 1.0), height


def strip_stone(h, w, rows=2, width=512):
    """Dressed, slightly worn limestone blocks."""
    y, x = np.mgrid[0:h, 0:w].astype(F)
    warp = (noise(h, w, 1.0, 20) - 0.5) * 9
    row = (y * rows // h).astype(int)
    shifted = x + row * width // 2
    bx, by = shifted % width, y % (h // rows)
    joint = smooth(2, 13, np.minimum(np.minimum(bx, width - bx), np.minimum(by, h // rows - by)) + warp)
    block = np.random.default_rng(21).random((rows, w // width))[row, (shifted // width).astype(int) % (w // width)]
    broad, medium, fine = noise(h, w, 1.5, 22), noise(h, w, 1.0, 23), noise(h, w, 0.6, 24)
    pits = smooth(0.70, 0.80, noise(h, w, 0.8, 25))
    colour = mix((0.74, 0.65, 0.50), (0.84, 0.77, 0.63), block) * (0.76 + 0.48 * medium[..., None]) * (0.86 + 0.28 * fine[..., None])
    colour = mix(colour, (0.66, 0.50, 0.32), smooth(0.55, 0.90, broad) * 0.45)
    colour = mix(colour, (0.42, 0.40, 0.34), smooth(0.62, 0.95, noise(h, w, 1.3, 26, stretch=(1, 5))) * 0.45)
    height = joint * 0.6 + (medium - 0.5) * 0.2 + (fine - 0.5) * 0.16 - 0.16 * pits
    return cavity(mix(colour * 0.55, colour, joint), height, 1.3), height


KEY = np.array([[int(c) for c in row] for row in ("11111110", "10000010", "10111010", "10100010", "10111110", "10000000", "11111111")])


def meander(along, across):
    """Greek key; along counts repeats, across runs 0..1 from top to bottom."""
    inside = (across >= 0) & (across < 1)
    return KEY[np.clip((across * 7).astype(int), 0, 6), (np.floor(along * 8) % 8).astype(int)] * inside


def strip_frieze(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(F)
    worn, fine = noise(h, w, 1.2, 30), noise(h, w, 0.7, 31)
    petal = np.abs((x / 32) % 1 - 0.5) * 2
    colour = mix((0.88, 0.80, 0.64), (0.10, 0.20, 0.38), meander(x / 128, (y - 34) / 84))
    colour = mix(colour, (0.62, 0.17, 0.10), (((y > 14) & (y < 24)) | ((y > 126) & (y < 134))).astype(F))
    colour = mix(colour, (0.10, 0.20, 0.38), ((y > 138) & ((y - 138) / 18 < 1 - petal ** 2)).astype(F))
    colour = colour * (0.74 + 0.52 * fine[..., None])
    colour = mix(colour, np.array((0.84, 0.76, 0.61), F) * (0.8 + 0.4 * fine[..., None]), smooth(0.68, 0.80, worn + 0.25 * (fine - 0.5)) * 0.8)
    height = 0.6 + (fine - 0.5) * 0.25 - 0.12 * smooth(0.60, 0.70, worn)
    return cavity(colour, height, 1.0), height


def figures(u, v):
    """Marching warriors as a silhouette mask; u repeats every 1, v is 0 at the feet and 1 at the top."""
    u = u % 1 - 0.5

    def limb(ax, ay, bx, by, r):
        t = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        return np.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay)) < r
    return (limb(-0.18, 0.02, -0.03, 0.42, 0.045) | limb(0.17, 0.02, 0.0, 0.42, 0.045) | limb(0, 0.42, 0.03, 0.70, 0.075)
            | (np.hypot(u - 0.05, v - 0.84) < 0.065) | limb(-0.06, 0.80, 0.0, 0.95, 0.028) | limb(0.0, 0.95, 0.10, 0.94, 0.024)
            | ((np.hypot(u - 0.14, v - 0.55) < 0.17) & ~(np.abs(np.hypot(u - 0.14, v - 0.55) - 0.12) < 0.012))
            | limb(-0.38, 0.52, 0.45, 0.80, 0.012))


def strip_panel(h, w):
    n = h
    colour, height, alpha = np.zeros((h, w, 3), F), np.full((h, w), 0.5, F), np.ones((h, w), F)
    py, px = np.mgrid[0:n, 0:n].astype(F)
    x, y = px / n * 2 - 1, 1 - py / n * 2
    fine, medium = noise(n, n, 0.6, 40), noise(n, n, 1.2, 41)
    radius, angle = np.hypot(x, y), np.arctan2(y, x)
    turn = angle / (2 * np.pi)
    black, orange, cream = np.array((0.07, 0.06, 0.055), F), np.array((0.74, 0.40, 0.20), F), np.array((0.86, 0.78, 0.62), F)

    def put(name, c, b, a=None):
        area = slice(PANELS.index(name) * n, (PANELS.index(name) + 1) * n)
        colour[:, area], height[:, area] = c, b
        if a is not None:
            alpha[:, area] = a

    # mosaic of small stones: Greek key border around a sun
    q = 7
    mx, my = (np.floor(px / q) * q + q / 2) / n * 2 - 1, 1 - (np.floor(py / q) * q + q / 2) / n * 2
    edge, mr, ma = np.maximum(np.abs(mx), np.abs(my)), np.hypot(mx, my), np.arctan2(my, mx) / (2 * np.pi)
    side = np.where(np.abs(mx) > np.abs(my), my, mx)
    c = cream * np.ones((n, n, 1), F)
    c = mix(c, (0.12, 0.17, 0.26), (edge > 0.94) | (meander((side + 1) * 4, (0.92 - edge) / 0.20) > 0))
    c = mix(c, (0.56, 0.16, 0.10), (edge < 0.70) & (edge > 0.65))
    ray = np.abs((ma * 16) % 1 - 0.5) * 2
    c = mix(c, (0.12, 0.17, 0.26), edge < 0.62)
    c = mix(c, (0.84, 0.62, 0.24), (mr > 0.20) & (mr < 0.24 + 0.34 * ray))
    c = mix(c, (0.62, 0.20, 0.12), mr < 0.17)
    c = mix(c, cream, (mr < 0.13) & (np.abs((ma * 8) % 1 - 0.5) < 0.32))
    stone = np.random.default_rng(42).uniform(0.74, 1.18, (n // q + 2, n // q + 2))[(py // q).astype(int), (px // q).astype(int)]
    grout = ((px % q) < 1) | ((py % q) < 1)
    put("mosaic", c * stone[..., None] * np.where(grout, 0.62, 1)[..., None], np.where(grout, 0.2, 0.6) + 0.1 * (stone - 1))

    # painted pottery, wrapped around lathe shapes; v runs from foot to lip
    u, v = px / n, 1 - py / n
    for name, ground, paint in (("vase_black", orange, black), ("vase_red", black, orange)):
        figure = figures(u * 5, (v - 0.27) / 0.34) & (v > 0.27) & (v < 0.61)
        mask = figure | ((v > 0.08) & (v < 0.20) & ((v - 0.08) / 0.12 < 1 - np.abs((u * 18) % 1 - 0.5) * 2)) \
            | (meander(u * 14, (0.73 - v) / 0.09) > 0) | (np.abs(v - 0.24) < 0.012) | (np.abs(v - 0.625) < 0.008) | (np.abs(v - 0.745) < 0.008) \
            | ((v > 0.78) & (v < 0.90) & (np.abs((u * 22) % 1 - 0.5) < 0.30 * np.sqrt(np.clip((v - 0.78) / 0.12, 0, 1))))
        if name == "vase_black":
            mask |= (v < 0.06) | (v > 0.92)
        put(name, mix(ground, paint, mask.astype(F)) * (0.80 + 0.40 * medium[..., None]) * (0.92 + 0.16 * fine[..., None]), 0.5 + 0.1 * medium)

    # round shields: bronze rim, player-coloured face, painted emblem
    sun = (radius < 0.16) | ((radius > 0.21) & (radius < 0.25 + 0.38 * np.abs((turn * 12) % 1 - 0.5) * 2))
    whirl = (radius > 0.12) & (radius < 0.64) & (np.cos(3 * angle + 7.5 * radius) > 0.25) | (radius < 0.09)
    for name, emblem in (("shield_sun", sun), ("shield_whirl", whirl)):
        rim = radius > 0.80
        bronze = np.array((0.62, 0.44, 0.20), F) * (0.72 + 0.5 * medium + 0.22 * np.cos(turn * 2 * np.pi * 64 + radius * 60))[..., None]
        face = np.ones((n, n, 3), F) * (0.70 + 0.22 * medium + 0.12 * (1 - radius) + 0.12 * (fine - 0.5))[..., None]
        painted = np.array((0.92, 0.84, 0.64), F) * (0.80 + 0.35 * medium[..., None])
        c = np.where(rim[..., None], bronze, np.where(emblem[..., None], painted, face))
        scratch = smooth(0.02, 0.006, np.abs(noise(n, n, 1.1, 43, stretch=(5, 1)) - 0.5)) * 0.35
        put(name, c * (1 - scratch[..., None]), np.where(rim, 0.75, 0.5) + 0.1 * emblem + 0.05 * np.cos(turn * 400) * rim - 0.1 * scratch, np.where(rim | emblem, 1.0, 0.0))

    # double door: boards, bronze bands with studs, ring handles
    board = np.abs((px / 64) % 1 - 0.5) * 2
    grain = noise(n, n, 1.0, 44, stretch=(1, 24))
    c = mix((0.24, 0.14, 0.08), (0.54, 0.34, 0.19), grain) * (0.75 + 0.5 * noise(n, n, 0.6, 45, stretch=(1, 40))[..., None])
    c = c * np.random.default_rng(46).uniform(0.82, 1.12, 9)[(px // 64).astype(int)][..., None] * np.where(board > 0.94, 0.35, 1)[..., None]
    b = 0.45 + 0.2 * grain - 0.35 * (board > 0.94)
    band = np.min([np.abs(v - k) for k in (0.12, 0.40, 0.66, 0.90)], axis=0) < 0.035
    c, b = np.where(band[..., None], np.array((0.36, 0.27, 0.15), F) * (0.7 + 0.6 * medium[..., None]), c), np.where(band, 0.75, b)
    for k in (0.12, 0.40, 0.66, 0.90):
        d = np.hypot(((px / 42) % 1 - 0.5) * 42, (v - k) * n)
        c, b = mix(c, np.array((0.74, 0.58, 0.32), F), smooth(9, 6, d)), np.maximum(b, 0.98 * smooth(11, 4, d))
    for cx in (-0.14, 0.14):
        ring = np.abs(np.hypot(x - cx, y - 0.06) - 0.07) < 0.018
        c, b = np.where(ring[..., None], np.array((0.78, 0.62, 0.34), F), c), np.where(ring, 1.0, b)
    c = np.where((np.abs(x) < 0.012)[..., None], c * 0.15, c)
    put("door", mix(c, np.array((0.50, 0.44, 0.34), F), smooth(0.16, 0.0, v + (medium - 0.5) * 0.12) * 0.6), b)

    c, b, _ = stonework(n, n, 300, course=(54, 100), width=(60, 130), radius=(16, 30), split=0.1, wobble=40)
    put("paving", cavity(c, b), b)

    stripe = (v * 26).astype(int)
    colours = np.array([(0.58, 0.14, 0.10), (0.86, 0.76, 0.56), (0.14, 0.22, 0.38), (0.80, 0.56, 0.20), (0.50, 0.12, 0.10)], F)
    zig = ((np.abs((u * 14) % 1 - 0.5) * 2 + v * 26) % 1) < 0.5
    c = np.where((stripe % 3 == 1)[..., None] & zig[..., None], colours[(stripe + 2) % 5], colours[stripe % 5])
    weave = 0.5 + 0.25 * np.sin(px * 1.6) + 0.25 * np.sin(py * 1.6)
    put("rug", c * (0.78 + 0.3 * weave + 0.2 * (medium - 0.5))[..., None], 0.4 + 0.2 * weave)
    return colour, height, alpha


def strip_leaf(h, w):
    rng = np.random.default_rng(50)
    each = w // LEAF_PATCHES
    greens = mix((0.17, 0.27, 0.07), (0.46, 0.55, 0.18), rng.random(40)[:, None, None])[:, 0] * rng.uniform(0.85, 1.15, (40, 3))
    pinks = mix((0.70, 0.10, 0.36), (0.92, 0.42, 0.62), rng.random(16)[:, None, None])[:, 0]
    others = np.array([(0.94, 0.76, 0.16), (0.95, 0.92, 0.84)] * 4)
    tint = np.concatenate((greens, pinks, others)).astype(F)
    x = ((np.arange(w) % each) / each - 0.5)[None, :] * 2
    v = np.linspace(1, 0, h)[:, None]
    fine, medium = noise(h, w, 0.6, 51), noise(h, w, 1.1, 52)
    rib = np.exp(-(x / 0.09) ** 2) + 0.35 * (np.sin((v * 9 - np.abs(x) * 2.2) * 2 * np.pi) > 0.75)
    colour = np.repeat(tint, each, axis=0)[None] * (0.68 + 0.4 * fine + 0.35 * medium * v + 0.25 * rib)[..., None]
    return colour, 0.5 + 0.2 * fine - 0.2 * rib


def strip_player(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(F)
    fine, medium = noise(h, w, 0.6, 60), noise(h, w, 1.3, 61)
    weave = 0.25 * np.sin(x * 1.3) + 0.25 * np.sin(y * 1.3)
    folds = noise(h, w, 1.6, 62, stretch=(1, 10))
    colour = np.repeat((0.62 + 0.34 * folds + 0.10 * weave + 0.18 * (fine - 0.5) + 0.12 * (medium - 0.5))[..., None], 3, axis=2)
    trim = ((y > 118) & (y < 124)) | ((y > 144) & (y < 150)) | ((y > 126) & (y < 142) & (np.abs((x / 32) % 1 - 0.5) * 2 > np.abs(y - 134) / 8))
    colour = np.where(trim[..., None], np.array((0.90, 0.80, 0.56), F) * (colour + 0.12), colour)
    return colour, 0.4 + 0.2 * weave + 0.3 * folds, np.where(trim, 1.0, 0.0)


def strip_dark(h, w):
    return np.ones((h, w, 3), F) * np.array((0.050, 0.042, 0.036), F), np.zeros((h, w), F)


SHINE = {"wall": 0.05, "socle": 0.07, "clay": 0.10, "wood": 0.07, "stone": 0.14, "frieze": 0.09, "panel": 0.22, "leaf": 0.12, "player": 0.08, "dark": 0.0}
RELIEF = {"wall": 9, "socle": 11, "clay": 6, "wood": 6, "stone": 8, "frieze": 4, "panel": 4, "leaf": 3, "player": 2.5, "dark": 0}


def make(name):
    colour, bump, *alpha = globals()["strip_" + name](STRIPS[name][1], SIZE)
    dx = (np.roll(bump, -1, 1) - np.roll(bump, 1, 1)) * RELIEF[name]
    dy = (np.roll(bump, -1, 0) - np.roll(bump, 1, 0)) * RELIEF[name]
    normal = np.dstack((-dx, dy, np.ones_like(dx)))      # +Y up, as in OpenGL
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return (np.dstack((colour, alpha[0] if alpha else np.ones_like(bump))), np.dstack((normal * 0.5 + 0.5, bump)),
            np.repeat((SHINE[name] * (0.4 + bump))[..., None], 3, axis=2))


def write_png(path, image):
    data = (np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, channels = data.shape
    raw = np.hstack((np.zeros((h, 1), np.uint8), data.reshape(h, -1))).tobytes()

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[channels], 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 4)) + chunk(b"IEND", b""))


def main(out):
    assert sum(h for _, h in STRIPS.values()) == SIZE
    os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        maps = [np.concatenate(parts) for parts in zip(*pool.map(make, STRIPS))]
        list(pool.map(lambda job: write_png(os.path.join(out, f"hellenic_{job[0]}.png"), job[1]), zip(("colour", "normal", "gloss"), maps)))
    return maps


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
    print("SHEET written")
