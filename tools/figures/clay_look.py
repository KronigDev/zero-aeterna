"""Quick pictures of the unpainted clay: python clay_look.py <picture.png> <kind> ...      (python of Blender, no window needed)"""
import math
import os
import struct
import subprocess
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shapes  # noqa: E402
from sculpt import Field, unit  # noqa: E402


def png(path, pixels):
    h, w = pixels.shape[:2]
    raw = np.concatenate((np.zeros((h, 1), np.uint8), pixels.reshape(h, -1)), axis=1).tobytes()
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 4)) + chunk(b"IEND", b""))


def view(grids, eyes, centre, turn, tilt, width, size):
    """Straight view; `turn` 90 looks at the left side, 0 into the face."""
    a, b = math.radians(turn), math.radians(tilt)
    away = np.array((-math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), -math.sin(b)))
    right = np.array((-math.cos(a), math.sin(a), 0.0))
    up = np.cross(right, away)
    w, h = size
    u, v = np.meshgrid((np.arange(w) + .5) / w - .5, .5 * h / w - (np.arange(h) + .5) / w)
    start = centre + (u[..., None] * right + v[..., None] * up).reshape(-1, 3) * width - away * width * 1.6
    def field(p):
        d = np.full(len(p), 9.0)
        g = grids[0]
        lo, hi = g.low + g.v, g.high - g.v
        out = np.maximum(np.maximum(lo - p, p - hi).max(axis=1), 0)
        inside = out <= 0
        d[inside] = g.sample(p[inside])
        d[~inside] = out[~inside] + g.v
        for f in grids[1:]:
            i = f.inside(p)
            if i.any():
                d[i] = f.sample(p[i])
        return np.minimum(d, g.v * 5)
    t, live = np.zeros(len(start)), np.ones(len(start), bool)
    done = np.zeros(len(start), bool)
    for _ in range(220):
        i = np.nonzero(live)[0]
        if not len(i):
            break
        d = field(start[i] + away * t[i][:, None])
        t[i] += np.clip(d * .85, grids[-1].v * .15, None)
        hit = d < grids[-1].v * .12
        done[i[hit]] = True
        live[i[hit | (t[i] > width * 3.4)]] = False
    p = start + away * t[:, None]
    n = np.zeros_like(p)
    q = p[done]
    e = grids[-1].v * 1.2 if len(grids) > 1 else grids[0].v * 1.2
    n[done] = np.column_stack([field(q + o) - field(q - o) for o in np.eye(3) * e])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    light = unit(-away * .55 + up * .75 - right * .45)
    shade = np.clip(n @ light, 0, 1) * .78 + np.clip(n @ up * .5 + .5, 0, 1) * .26
    r = grids[0].v * 3
    hollow = np.ones(len(p))
    hollow[done] = np.clip(field(q + n[done] * r) / r, .25, 1)
    colour = np.full((len(p), 3), .36)
    colour[done] = (np.array((.86, .74, .62)) * (shade * hollow)[:, None])[done]
    for c, r, look, along, _ in eyes:
        for s in (1, -1):
            ball = np.linalg.norm(p - c * (s, 1, 1), axis=1) < r * 1.10
            colour[ball & done] = colour[ball & done] * .3
    return np.clip(colour, 0, 1).reshape(h, w, 3) ** .8


def row(name, size=(330, 280)):
    c = shapes.clay_of(name)
    solid = [o for o in c.ops if o[4] != "plane"]
    low, high = np.min([o[1] for o in solid], axis=0), np.max([o[2] for o in solid], axis=0)
    v = float(np.prod(high - low) / 3.2e6) ** (1 / 3)
    reach = 6 * v
    grids = [Field(c, v, low - reach, high + reach, reach)]
    for lo, hi, times in c.boxes[-1:]:
        grids.append(Field(c, v / times * .8, np.maximum(lo, low - reach), np.minimum(hi, high + reach), reach))
    span, middle = high - low, (low + high) / 2
    h = c.line
    head = np.array((0, *(h(.42, -.22)[1:])))
    wide = max(span[1], span[2] * 1.2) * 1.05
    front = max(span[2] * 1.2, span[0]) * 1.08
    g = grids[0]
    inside = g.values[g.values.shape[0] // 2] < 0
    ys = np.linspace(low[1], high[1], 13)[1:-1]
    text = []
    for y in ys:
        k = int((y - g.low[1]) / g.v)
        z = np.nonzero(inside[k])[0]
        if len(z):
            text.append(f"{y:.2f}:{g.low[2] + z.max() * g.v:.2f}")
    print(name, " ".join(text), flush=True)
    views = [view(grids[:1], c.eyes, middle, 90, 4, wide, size), view(grids[:1], c.eyes, middle, 32, 16, max(front, wide * .72), size), view(grids[:1], c.eyes, middle, 180, 10, front, (size[0] * 2 // 3, size[1])), view(grids, c.eyes, head, 90, 4, h.L * 1.75, size), view(grids, c.eyes, head, 38, 8, h.L * 1.6, size), view(grids, c.eyes, head, 0, 6, h.L * 1.6, (size[0] * 2 // 3, size[1]))]
    return np.concatenate(views, axis=1)


if __name__ == "__main__":
    path, names = sys.argv[1], sys.argv[2:]
    if path.endswith(".npy"):
        np.save(path, np.concatenate([row(n) for n in names], axis=0))
    else:
        parts = [names[i::4] for i in range(4) if names[i::4]]
        jobs = [subprocess.Popen([sys.executable, __file__, f"{path}.{i}.npy", *part]) for i, part in enumerate(parts)]
        for j in jobs:
            j.wait()
        rows = {}
        for i, part in enumerate(parts):
            data = np.load(f"{path}.{i}.npy")
            os.remove(f"{path}.{i}.npy")
            for n, r in zip(part, np.split(data, len(part))):
                rows[n] = r
        png(path, np.round(np.concatenate([rows[n] for n in names]) * 255).astype(np.uint8))
