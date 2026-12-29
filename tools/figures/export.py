"""Builds all pieces inside Blender, shades their corners and writes them for the game.

    blender -b --python export.py -- piece <number> <of> <folder>      one share of the work
    blender -b --python export.py -- join <of> <folder> <pack> <blend> puts the shares together

The pack holds a header in JSON and then the raw numbers; `figures.rs` in the bridge reads it.
"""
import json
import math
import os
import struct
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body  # noqa: E402
import moves  # noqa: E402
import rig  # noqa: E402
from library import PIECES  # noqa: E402
from mesh import CELL, CELLS_FROM, SHEET, SLOTS, STRIPS  # noqa: E402

RAYS, REACH = 22, 0.55
VERTEX = np.dtype([("point", "<f4", 3), ("normal", "<i2", 3), ("tangent", "<i2", 4), ("pad", "<i2"), ("uv", "<f4", 2), ("bones", "u1", 4), ("weights", "u1", 4), ("tint", "u1", 4), ("slot", "u1"), ("cell", "u1"), ("strip", "u1"), ("free", "u1")])


def directions(count):
    """Evenly spread over a half ball, more of them near its top."""
    out = []
    for i in range(count):
        z = math.sqrt((i + 0.5) / count)
        a = i * 2.399963
        r = math.sqrt(1 - z * z)
        out.append((r * math.cos(a), r * math.sin(a), z))
    return np.array(out)


def shade(mesh, others, pictures=True):
    """Light that reaches every corner, from 0 to 1. Without `pictures`, those painted on something else throw no shadow."""
    index = mesh["index"]
    points, faces, start = [mesh["points"]], [index if pictures else index[mesh["cells"][index[:, 0]] != body.EMBLEM]], len(mesh["points"])
    for m in others:
        points.append(m["points"])
        faces.append(m["index"] + start)
        start += len(m["points"])
    tree = BVHTree.FromPolygons(np.vstack(points).tolist(), np.vstack(faces).tolist(), all_triangles=True)
    n = mesh["normals"]
    helper = np.where(np.abs(n[:, 2:3]) < 0.9, np.array((0.0, 0, 1)), np.array((1.0, 0, 0)))
    x = np.cross(helper, n)
    x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
    y = np.cross(n, x)
    keys = np.column_stack((np.round(mesh["points"] * 500), np.round(n * 6))).astype(np.int64)
    _, seen, back = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    from_ = (mesh["points"][seen] + n[seen] * 0.012).tolist()
    ways = np.einsum("rk,nkj->nrj", directions(RAYS), np.stack((x[seen], y[seen], n[seen]), axis=1)).tolist()
    light, cast, reach = np.empty(len(seen)), tree.ray_cast, REACH
    for i, start in enumerate(from_):
        total = 0.0
        for d in ways[i]:
            far = cast(start, d, reach)[3]
            total += 1.0 if far is None else (far / reach) ** 0.8
        light[i] = total / RAYS
    out = light[back.reshape(-1)]
    return np.clip(0.22 + 0.78 * out ** 0.85, 0, 1)


def pack(m, light):
    v = np.zeros(len(m["points"]), VERTEX)
    v["point"] = m["points"]
    v["normal"] = np.round(m["normals"] * 32767)
    v["tangent"] = np.round(m["tangents"] * 32767)
    v["uv"] = m["uvs"][:, :2]
    v["bones"] = m["bones"]
    w = np.round(m["weights"] * 255).astype(int)
    w[:, 0] += 255 - w.sum(axis=1)
    v["weights"] = w
    v["tint"][:, :3] = np.round(np.clip(m["tints"], 0, 1) * 255)
    v["tint"][:, 3] = np.round(light * 255)
    v["slot"], v["cell"], v["strip"] = m["slots"], m["cells"], m["uvs"][:, 2]
    return v


def share(number, of, folder):
    names = list(PIECES)[number::of]
    made = {}
    def get(name, detail):
        if (name, detail) not in made:
            made[name, detail] = PIECES[name][0](detail).arrays()
        return made[name, detail]
    out = {}
    for name in names:
        for detail in range(3):
            m = get(name, detail)
            # What lies around it is only needed roughly.
            around = [get(o, 1) for o in PIECES[name][1] if o != name]
            out[f"{name}|{detail}|v"] = pack(m, shade(m, around))
            out[f"{name}|{detail}|i"] = m["index"].astype("<u2").ravel()
            assert len(m["points"]) < 65536
    np.savez(os.path.join(folder, f"share{number}.npz"), **out)
    print("SHARE", number, len(names))


def matrices(clips, bones, rest, solve):
    """All poses of a skeleton: three numbers per row and bone, relative to the rest pose; one more row closes each clip."""
    back = [np.linalg.inv(rest[b]) for b in bones]
    rows, table = [], []
    for c in clips:
        first = len(rows)
        for t in c.times():
            pose = solve(c.pose(t), c.seat)
            rows.append(np.array([(pose[b] @ m)[:3] for b, m in zip(bones, back)]))
        rows.append(rows[first] if c.loops else rows[-1])
        table.append({"name": c.name, "row": first, "frames": c.frames, "fps": c.frames / c.seconds, "loops": c.loops, "hit": c.hit, "stride": c.stride})
    return np.array(rows, dtype="<f4"), table


def join(of, folder, target, blend):
    data = {}
    for i in range(of):
        data.update(np.load(os.path.join(folder, f"share{i}.npz")))
    blob, pieces = [], []
    size = 0
    def add(raw):
        nonlocal size
        blob.append(raw)
        at, size = size, size + len(raw)
        return at
    for name in PIECES:
        levels = []
        for d in range(3):
            v, i = data[f"{name}|{d}|v"], data[f"{name}|{d}|i"]
            levels.append({"vertices": len(v), "at": add(v.tobytes()), "indices": len(i), "index_at": add(i.tobytes() + b"\0" * (len(i) % 2 * 2))})
        pieces.append({"name": name, "levels": levels})
    rows, clips = matrices(moves.CLIPS, rig.HUMAN, body.REST, rig.solve)
    skeleton = {"name": "human", "bones": list(rig.HUMAN), "rows": len(rows), "at": add(rows.tobytes()), "clips": clips}
    header = json.dumps({"sheet": SHEET, "cells_from": CELLS_FROM, "cell": CELL, "slots": SLOTS, "strips": [{"name": n, "first": f, "height": h} for n, (f, h) in STRIPS.items()], "pieces": pieces, "skeletons": [skeleton]}).encode()
    header += b" " * (-len(header) % 8)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as f:
        f.write(b"ZAFIGUR1" + struct.pack("<Q", len(header)) + header + b"".join(blob))
    print("PACK", len(pieces), "pieces", size // 1024, "KB", len(rows), "poses")
    count = {n: [data[f"{n}|{d}|i"].size // 3 for d in range(3)] for n in PIECES}
    for n in ("head.m", "arms.m", "legs.m.short", "feet.sandals", "hair.short", "tunic.short", "cuirass.linothorax", "helmet.attic", "crest.low", "shield.aspis", "weapon.spear", "cape.long", "gown.peplos", "load.stone", "tool.axe"):
        print("COUNT", n, count[n])
    # The same pieces as objects in a file of Blender.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for k, name in enumerate(PIECES):
        v, i = data[f"{name}|0|v"], data[f"{name}|0|i"]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(v["point"].tolist(), [], i.reshape(-1, 3).tolist())
        layer = mesh.uv_layers.new(name="sheet")
        uv = v["uv"][i]
        layer.data.foreach_set("uv", np.column_stack((uv[:, 0], 1 - uv[:, 1])).astype(np.float32).ravel())
        colour = mesh.color_attributes.new("tint_and_light", "BYTE_COLOR", "POINT")
        colour.data.foreach_set("color", (v["tint"] / 255).astype(np.float32).ravel())
        obj = bpy.data.objects.new(name, mesh)
        obj.location = ((k % 16) * 2.6, (k // 16) * 3.2, 0)
        bpy.context.scene.collection.objects.link(obj)
        for b, bone in enumerate(rig.HUMAN):
            use = v["bones"] == b
            weight = (v["weights"] * use).sum(axis=1) / 255
            if weight.any():
                group = obj.vertex_groups.new(name=bone)
                for level in np.unique(weight[weight > 0]):
                    group.add(np.nonzero(weight == level)[0].tolist(), float(level), "REPLACE")
    os.makedirs(os.path.dirname(blend), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "piece":
        share(int(a[1]), int(a[2]), a[3])
    else:
        join(int(a[1]), *a[2:])
