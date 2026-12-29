"""Smoke and dust: small clouds that swell and dissolve, 64 pictures each, with their light.

python puffs.py <target.png>

Every cloud is a real volume of noise. For each picture the light is followed through it from four sides, so that the game
can light smoke from wherever the sun stands:
  red   light from the right minus light from the left
  green light from above minus light from below
  blue  mean light
  alpha how dense it is
"""
import sys

import numpy as np
from PIL import Image

SIZE, FRAMES, ACROSS = 64, 64, 8
CELL = 128
rng = np.random.default_rng(12)


def lattice(n):
    return rng.random((n + 3, n + 3, n + 3), dtype=np.float32)


def sample(grid, n, p):
    """Smoothly read a lattice at places from 0 to 1."""
    q = np.clip(p, 0, .9999) * n
    i = q.astype(np.int32)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
                out = out + grid[i[0] + a, i[1] + b, i[2] + c] * w
    return out


def puff(billow, thick, wisps):
    """64 pictures of one cloud. `billow` makes it round like a cauliflower, `wisps` tears it apart at the end."""
    axis = (np.arange(SIZE, dtype=np.float32) + .5) / SIZE
    z, y, x = np.meshgrid(axis, axis, axis, indexing="ij")
    d = np.stack([x - .5, y - .5, z - .5])
    r = np.sqrt((d ** 2).sum(0)) + 1e-5
    grids = [(n, lattice(n), lattice(n), a) for n, a in ((3, .46), (6, .28), (12, .17), (24, .09))]
    pictures = []
    for k in range(FRAMES):
        t = k / (FRAMES - 1)
        out = .20 + .24 * t ** .55                            # radius
        # The noise swells with the cloud and turns inside out a little, like rising smoke.
        roll = .22 * t
        p = np.stack([.5 + d[0] / (out * 2.3), .5 + (d[1] + roll * (.10 - r) * .6) / (out * 2.3), .5 + d[2] / (out * 2.3)])
        n = 0
        for i, (count, first, second, share) in enumerate(grids):
            f = np.clip(t * (1 + .5 * i) % 2, 0, 2)
            f = f if f < 1 else 2 - f
            v = sample(first, count, p) * (1 - f) + sample(second, count, p) * f
            v = (v - .5) / np.sqrt((1 - f) ** 2 + f ** 2) + .5       # keep the contrast in the middle of the change
            n = n + share * ((1 - np.abs(2 * v - 1)) * billow + v * (1 - billow))
        # Large lumps push the edge in and out, small ones tear it; towards the end holes open everywhere.
        shape = np.clip(1.25 - (r / out) ** 1.5, -1, 1)
        dense = np.clip(shape * .95 + (n - .5) * (2.6 + 1.8 * wisps * t) - .42 - .30 * t * wisps, 0, 1) ** 1.15
        dense *= np.clip((.5 - r) / .10, 0, 1)
        dense *= thick * (1 - .72 * t)
        step = 1.0 / SIZE
        optical = dense * 17 * step
        through = np.exp(-np.cumsum(optical, 0) + optical * .5)      # from the front
        weight = through * (1 - np.exp(-optical))
        alpha = weight.sum(0)
        lights = []
        for ax, back in ((2, True), (2, False), (1, False), (1, True)):   # from right, left, top, bottom
            o = np.flip(optical, ax) if back else optical
            s = np.cumsum(o, ax)
            s = np.flip(s, ax) if back else s
            single = np.exp(-s * .85)
            many = np.exp(-s * .22)                                  # light that has been scattered about
            lights.append(((single * .62 + many * .38) * weight).sum(0) / np.maximum(alpha, 1e-3))
        right, left, top, bottom = lights
        mean = (right + left + top + bottom) / 4
        picture = np.stack([(right - left) / 2 + .5, (top - bottom) / 2 + .5, mean, alpha], -1)
        pictures.append(np.clip(picture, 0, 1))
    return pictures


def sheet(pictures):
    out = np.zeros((CELL * ACROSS, CELL * ACROSS, 4), np.float32)
    out[..., :3] = (.5, .5, .6)
    for k, picture in enumerate(pictures):
        big = np.stack([np.asarray(Image.fromarray(picture[..., c]).resize((CELL, CELL), Image.BICUBIC)) for c in range(4)], -1)
        # Where there is nothing the light of the neighbours must not end suddenly.
        a = np.clip(big[..., 3:] * 12, 0, 1)
        big[..., :3] = big[..., :3] * a + np.array([.5, .5, .75]) * (1 - a)
        row, column = divmod(k, ACROSS)
        out[row * CELL:(row + 1) * CELL, column * CELL:(column + 1) * CELL] = big
    return out


if __name__ == "__main__":
    smoke = sheet(puff(.35, 1.0, 1.0))
    dust = sheet(puff(.75, 1.2, .8))
    both = np.concatenate([smoke, dust], 1)
    Image.fromarray((np.clip(both, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(sys.argv[1])
    print("puffs", both.shape)
