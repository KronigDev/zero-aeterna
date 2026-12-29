"""Fire: tongues of flame that lick upwards, 32 pictures that repeat without a seam.

python flames.py <target.png>

Red and green hold heat and density of a torch, blue and alpha those of a camp fire.
"""
import sys

import numpy as np
from PIL import Image

W, H, MORE = 128, 256, 2
FRAMES, ACROSS = 32, 8
rng = np.random.default_rng(11)


def noise(across, up, rounds):
    """Soft noise that repeats upwards after `up` cells and turns once through `rounds` layers in time."""
    grid = rng.random((rounds, up, across + 2)).astype(np.float32)

    def read(x, y, t):
        a, b, c = np.clip(x, 0, .999) * across, np.mod(y, 1) * up, np.mod(t, 1) * rounds
        i, j, k = a.astype(int), b.astype(int), int(c)
        f, g, h = a - i, b - j, c - k
        f, g, h = f * f * (3 - 2 * f), g * g * (3 - 2 * g), h * h * (3 - 2 * h)
        out = 0
        for layer, share in ((k % rounds, 1 - h), ((k + 1) % rounds, h)):
            q = grid[layer]
            out = out + share * ((q[j % up, i] * (1 - f) + q[j % up, i + 1] * f) * (1 - g) + (q[(j + 1) % up, i] * (1 - f) + q[(j + 1) % up, i + 1] * f) * g)
        return out
    return read


def fire(tongues):
    """`tongues`: place across, half width, height and restlessness of every flame."""
    y, x = np.mgrid[0:H * MORE, 0:W * MORE].astype(np.float32)
    x, y = (x + .5) / (W * MORE) * 2 - 1, 1 - (y + .5) / (H * MORE)
    y = (y - .04) / .96
    large, middle, small, bend = noise(4, 4, 4), noise(7, 8, 4), noise(14, 16, 4), noise(2, 3, 4)
    pictures = []
    for k in range(FRAMES):
        t = k / FRAMES
        # The pattern rises once through its height per round, small whirls twice.
        n = .46 * large(x * .5 + .5, y * .8 - t, t) + .34 * middle(x * .5 + .5, y * .8 - t, t * 1) + .20 * small(x * .5 + .5, y * .9 - 2 * t, t)
        heat, dense = np.zeros_like(x), np.zeros_like(x)
        for i, (at, wide, high, lick) in enumerate(tongues):
            pulse = 1 + .16 * np.sin(2 * np.pi * (t + i * .37)) + .09 * np.sin(2 * np.pi * (2 * t + i * .61))
            v = np.clip(y / (high * pulse), 0, 1.3)
            sway = (bend(np.full_like(x, .2 + .15 * (i % 4)), v * .42 - t, t + i * .2) - .5) * lick * v ** 1.2
            u = np.abs(x - at * (1 - .45 * v) - sway) / wide
            # Round at the foot, pointed at the top.
            body = np.clip(np.sin(np.clip(v * .82 + .18, 0, 1) * np.pi) ** .55 * (1 - .35 * v), 0.02, 1)
            f = 1 - u / body
            f = f - (n - .30) * (1.9 * v + .25) - np.clip(v - .82, 0, 1) * 4
            f = np.where(y < 0, -1, f)
            d = np.clip(f * 3.2, 0, 1)
            h = np.clip(f * 1.25 * (1.12 - .75 * np.clip(v, 0, 1)) + .30 * d * (1 - v), 0, 1)
            dense = np.maximum(dense, d)
            heat = np.maximum(heat, h)
        # Bits that tear off and go out.
        bits = np.clip((middle(x * .5 + .5, y * .8 - t, t) - .72) * 7, 0, 1) * np.clip(1 - np.abs(x) / (.55 * (1 - y * .5)), 0, 1) * np.clip((y - .35) * 4, 0, 1) * np.clip((.92 - y) * 3, 0, 1) * .5
        dense, heat = np.maximum(dense, bits), np.maximum(heat, bits * .45)
        edge = np.clip((1 - np.abs(x)) * 6, 0, 1) * np.clip((1 - y) * 10, 0, 1)
        # The foot is round and thinner, one sees through it.
        foot = np.clip((y - .10 * x * x) * 9 + .12, 0, 1)
        both = np.stack([heat * (.55 + .45 * np.clip(y * 6, 0, 1)), dense * edge * foot * (.45 + .55 * np.clip(y * 7, 0, 1))])
        pictures.append(both.reshape(2, H, MORE, W, MORE).mean((2, 4)))
    return pictures


def sheet(pictures):
    out = np.zeros((2, H * FRAMES // ACROSS, W * ACROSS), np.float32)
    for k, picture in enumerate(pictures):
        row, column = divmod(k, ACROSS)
        out[:, row * H:(row + 1) * H, column * W:(column + 1) * W] = picture
    return out


if __name__ == "__main__":
    torch = sheet(fire([(0, .50, .86, .9), (-.16, .34, .55, .7), (.18, .32, .50, .7)]))
    camp = sheet(fire([(0, .46, .84, .8), (-.36, .36, .58, .7), (.36, .36, .62, .7), (-.62, .24, .34, .5), (.62, .24, .36, .5)]))
    both = np.concatenate([torch, camp]).transpose(1, 2, 0)
    Image.fromarray((np.clip(both, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(sys.argv[1])
    print("flames", both.shape)
