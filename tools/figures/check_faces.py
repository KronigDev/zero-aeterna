"""Finds surfaces that look the wrong way.

    blender -b --factory-startup -P check_faces.py -- <share> <shares> [names of pieces to look at closely]
"""
import os
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library

share, shares = (int(a) for a in sys.argv[sys.argv.index("--") + 1:][:2])
SAMPLES = 48


def islands(points, faces):
    """Faces that hang together, joined by the place of their corners."""
    keys = {}
    ids = [keys.setdefault(tuple(np.round(p, 4)), len(keys)) for p in points]
    up = list(range(len(keys)))
    def find(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for f in faces:
        for a in f[1:]:
            up[find(ids[f[0]])] = find(ids[a])
    out = {}
    for k, f in enumerate(faces):
        out.setdefault(find(ids[f[0]]), []).append(k)
    return out.values()


rng = np.random.default_rng(1)
only = sys.argv[sys.argv.index("--") + 3:]
for name in only or sorted(library.PIECES)[share::shares]:
    made = library.PIECES[name][0](0)
    points = [Vector(p) for p in made.points]
    faces = [f for f in made.faces if len(set(f)) > 2]
    keys = {}
    place = [keys.setdefault(tuple(np.round(p, 4)), len(keys)) for p in made.points]
    bad = total = 0
    whole = BVHTree.FromPolygons(points, faces)
    parts = list(islands(made.points, faces))
    size_of = {k: len(part) for part in parts for k in part}
    for part in parts:
        # A closed body tells by its volume.
        middle, edges, volume = made.points[faces[part[0]][0]], {}, 0.0
        for k in part:
            f = [place[i] for i in faces[k]]
            for i, j in zip(f, f[1:] + f[:1]):
                if i != j:
                    edges[(i, j)] = edges.get((i, j), 0) + 1
            corners = [np.asarray(made.points[i]) - middle for i in faces[k]]
            for i in range(1, len(corners) - 1):
                volume += float(np.dot(corners[0], np.cross(corners[i], corners[i + 1])))
        closed = all((j, i) in edges for i, j in edges)
        wrong = seen = SAMPLES if closed and volume < -1e-9 else 0
        # Both sides of a thin sheet must not look at each other.
        for k in [] if closed else rng.permutation(part)[:SAMPLES]:
            f = faces[k]
            a, b, c = points[f[0]], points[f[1]], points[f[2]]
            normal = (b - a).cross(c - a)
            if normal.length < 1e-9:
                continue
            normal.normalize()
            hit = whole.ray_cast((a + b + c) / 3 + normal * 2e-4, normal, 0.07)
            seen += 1
            wrong += hit[0] is not None and hit[1].dot(normal) < -0.7 and size_of[hit[2]] == len(part)
        # Most of an island has to agree, open ends of tubes make single rays unreliable.
        if seen and wrong > seen * 0.6:
            bad += len(part)
            middle = np.mean([made.points[i] for k in part for i in faces[k]], axis=0)
            if len(sys.argv) > sys.argv.index("--") + 3:
                print(f"  {name}: {len(part)} faces around {np.round(middle, 2)}, {wrong} of {seen}")
        total += len(part)
    if bad:
        print(f"WRONG {name} {bad} of {total} faces", flush=True)
print("CHECKED", share, flush=True)
