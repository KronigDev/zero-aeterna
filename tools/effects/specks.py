"""Small things that fly: sparks, leaves, drops, flakes, chips of stone, and veils of sand and snow.

python specks.py <target.png>

Eight cells of 128 points in each of the four upper rows, below them four veils of 256 points twice.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CELL, MORE = 128, 4
rng = np.random.default_rng(3)
y, x = np.mgrid[0:CELL, 0:CELL].astype(np.float32)
x, y = (x + .5) / CELL * 2 - 1, (y + .5) / CELL * 2 - 1
r = np.sqrt(x * x + y * y)
cells = {}


def plain(alpha, colour=(1, 1, 1)):
    out = np.zeros((CELL, CELL, 4), np.float32)
    out[..., :3] = colour
    out[..., 3] = np.clip(alpha, 0, 1)
    return out


def drawn(paint):
    """`paint` draws on a large picture with coordinates from -1 to 1."""
    n = CELL * MORE
    image = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    paint(pen, lambda *p: [((a + 1) / 2 * n, (b + 1) / 2 * n) for a, b in p])
    a = np.asarray(image).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    a = a.reshape(CELL, MORE, CELL, MORE, 4).mean((1, 3))
    a[..., :3] /= np.maximum(a[..., 3:], 1e-3)
    # Colour reaches a little beyond the edge, so that smaller versions get no dark rim.
    solid = a[..., 3] > .02
    mean = a[solid][:, :3].mean(0)
    a[~solid, :3] = mean
    return a


cells[0] = plain(np.exp(-(r / .16) ** 2) + .35 * np.exp(-(r / .42) ** 2) * np.clip(1 - r, 0, 1))
cells[1] = plain(np.exp(-(x / .07) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** 1.4)
star = np.exp(-(r / .10) ** 2) + .9 * np.exp(-np.abs(x) / .035) * np.clip(1 - np.abs(y), 0, 1) ** 2.4 + .9 * np.exp(-np.abs(y) / .035) * np.clip(1 - np.abs(x), 0, 1) ** 2.4
cells[2] = plain(star + .15 * np.exp(-(r / .3) ** 2))
cells[3] = plain(np.exp(-(x / .055) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** .6 * (.45 + .55 * (y + 1) / 2) * .9)
flake = np.clip(1.15 - r * 1.5, 0, 1) ** 1.2
for k in range(3):
    a = math.pi * k / 3
    flake = np.maximum(flake * .8, np.exp(-np.abs(x * math.sin(a) - y * math.cos(a)) / .05) * np.clip(1 - r, 0, 1))
cells[4] = plain(flake)


def leaf(body, vein, long=.92, wide=.42, lobes=0.0):
    def paint(pen, at):
        rim = []
        for side in (1, -1):
            span = np.linspace(0, 1, 40)
            for t in (span if side == 1 else span[::-1]):
                w = wide * math.sin(math.pi * t ** .8) ** .9 * (1 + lobes * math.sin(t * 24))
                rim.append((side * w + .10 * math.sin(t * 3), -long + 2 * long * t * .86))
        pen.polygon(at(*rim), fill=body)
        middle = [(.10 * math.sin(t * 3), -long + 2 * long * t) for t in np.linspace(0, 1, 20)]
        pen.line(at(*middle), fill=vein, width=10)
        for t in np.linspace(.15, .75, 6):
            for side in (1, -1):
                p = (.10 * math.sin(t * 3), -long + 2 * long * t * .86)
                w = wide * math.sin(math.pi * t ** .8) * .8
                pen.line(at(p, (p[0] + side * w, p[1] - .16)), fill=vein, width=5)
    return drawn(paint)


cells[6] = leaf((176, 104, 40, 255), (120, 64, 24, 255), lobes=.12)
cells[7] = leaf((104, 142, 52, 255), (150, 178, 88, 255), wide=.34)
cells[8] = drawn(lambda pen, at: (pen.polygon(at(*[(.62 * math.sin(math.pi * t) * s, -.8 + 1.5 * t + (.16 if t > .97 else 0)) for s, ts in ((1, np.linspace(0, 1, 30)), (-1, np.linspace(1, 0, 30))) for t in ts]), fill=(250, 205, 216, 255)),
                                pen.line(at((0, -.75), (0, .3)), fill=(236, 160, 182, 255), width=8)))


def chip(tone, seed):
    g = np.random.default_rng(seed)

    def paint(pen, at):
        n = 7
        ring = [(math.cos(2 * math.pi * i / n + .3) * (.55 + .3 * g.random()), math.sin(2 * math.pi * i / n + .3) * (.55 + .3 * g.random())) for i in range(n)]
        peak = (g.uniform(-.2, .2), g.uniform(-.25, .1))
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            light = .72 + .45 * max(0, -((a[1] + b[1]) / 2)) + .1 * g.random()
            pen.polygon(at(peak, a, b), fill=tuple(int(min(255, c * light)) for c in tone) + (255,))
    return drawn(paint)


cells[9], cells[10] = chip((176, 168, 154), 1), chip((158, 146, 128), 2)
cells[20], cells[21] = chip((112, 82, 56), 3), chip((94, 66, 44), 4)
splash = np.zeros_like(r)
for k in range(46):
    a, far, big = rng.uniform(-1.15, 1.15), rng.uniform(.25, 1.55), rng.uniform(.02, .07)
    px, py = math.sin(a) * far * .72, .85 - math.cos(a) * far
    splash = np.maximum(splash, np.exp(-((x - px) ** 2 + (y - py) ** 2) / big ** 2) * .9)
splash += np.exp(-((x / .5) ** 2 + ((y - .75) / .25) ** 2)) * .8
cells[11] = plain(splash * np.clip((1 - r) * 5, 0, 1))
cells[12] = plain(np.exp(-((r - .78) / .07) ** 2) * .9 + np.exp(-((r - .5) / .06) ** 2) * .4)
cells[13] = drawn(lambda pen, at: (pen.ellipse(at((-.8, -.8), (.8, .8)), fill=(214, 160, 52, 255)), pen.ellipse(at((-.66, -.66), (.66, .66)), fill=(244, 200, 92, 255)),
                                 pen.polygon(at((-.2, .4), (-.3, -.1), (0, -.45), (.3, -.1), (.2, .4)), fill=(196, 140, 44, 255))))
cells[14] = plain(np.exp(-(x / .45) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** .7 * .5)
cells[15] = plain(np.clip(1.4 - r * 2.2, 0, 1), (1, .8, .5))
cells[22] = plain(np.exp(-(r / .10) ** 2) + sum(np.exp(-np.abs(x * math.sin(a) - y * math.cos(a)) / .02) * np.clip(.8 - r, 0, 1) * (y < .05) for a in np.linspace(0, math.pi, 9)) * .6)
splinter = lambda pen, at: pen.polygon(at((-.14, -.85), (.05, -.95), (.16, -.2), (.10, .9), (-.05, .7), (-.12, .1)), fill=(150, 112, 70, 255))
cells[23] = drawn(splinter)


def smooth(n, nx, ny):
    """Noise that repeats, stretched as the numbers of cells say."""
    g = rng.random((ny, nx))
    v, u = np.mgrid[0:n, 0:n] / n
    a, b = u * nx, v * ny
    i, j = a.astype(int), b.astype(int)
    f, h = a - i, b - j
    f, h = f * f * (3 - 2 * f), h * h * (3 - 2 * h)
    at = lambda q, p: g[q % ny, p % nx]
    return (at(j, i) * (1 - f) + at(j, i + 1) * f) * (1 - h) + (at(j + 1, i) * (1 - f) + at(j + 1, i + 1) * f) * h


def veil(streaks, soft):
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1
    d = .45 * smooth(n, 2, 3) + .27 * smooth(n, 4, 4 + 5 * streaks) + .17 * smooth(n, 7, 8 + 14 * streaks) + .11 * smooth(n, 14, 16 + 30 * streaks)
    d = np.clip((d - .36) * 2.4, 0, 1)
    mask = np.clip(1 - (u * u + (v * 1.25) ** 2) ** .8, 0, 1) ** soft
    out = np.ones((n, n, 4), np.float32)
    out[..., 3] = d * mask
    return out


sheet = np.zeros((1024, 1024, 4), np.float32)
for k, cell in cells.items():
    row, column = divmod(k, 8)
    sheet[row * CELL:(row + 1) * CELL, column * CELL:(column + 1) * CELL] = cell
for k in range(8):
    row, column = divmod(k, 4)
    sheet[512 + row * 256:768 + row * 256, column * 256:(column + 1) * 256] = veil(2 if row == 0 else 0, 1.0)
Image.fromarray((np.clip(sheet, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(sys.argv[1])
print("specks", sheet.shape)
