"""Turns everything of `WORKS` into a pack:
    blender -b --factory-startup --python build.py -- share <number> <of> <folder> [parts of names]
    blender -b --factory-startup --python build.py -- join <folder> <folder of the game>
A piece is made by a function of the detail and knows its material: `works` or `plants`."""
import json
import os
import struct
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402,F401
import export  # noqa: E402
from works import WORKS, load_all  # noqa: E402

VERTEX = export.VERTEX
GROUND = {"points": np.array([(-90.0, -90, -.02), (90, -90, -.02), (90, 90, -.02), (-90, 90, -.02)]), "index": np.array([(0, 1, 2), (0, 2, 3)])}


def squeeze(rows):
    """All first bytes, then all second ones and so on: that packs far better."""
    raw = rows.view(np.uint8).reshape(len(rows), -1) if len(rows) else np.zeros((0, 1), np.uint8)
    return zlib.compress(raw.T.tobytes(), 7)


def share(number, of, folder, words):
    names = [n for n in WORKS if not words or any(n == w or w.endswith("*") and n.startswith(w[:-1]) or w in n for w in words)]
    names = names[number::of]
    for name in names:
        try:
            bake(name, folder)
        except Exception as e:
            print("PROBLEM", name, type(e).__name__, str(e)[:300], flush=True)


def bake(name, folder):
    if True:
        began = time.time()
        work = WORKS[name]
        out, size = {}, [0.0, 0.0]
        counts = []
        export.RAYS, export.REACH = work.rays, work.reach
        for level in range(3):
            part = work.make(level)
            if not len(part.faces):
                v, i = np.zeros(0, VERTEX), np.zeros(0, "<u2")
            else:
                m = part.arrays(work.crease)
                own = getattr(part, "light", 1.0)              # crowns know their light, rocks and buildings have it measured
                light = own if hasattr(part, "light") and not getattr(part, "traced", False) else own * export.shade(m, [GROUND] if work.ground else [], pictures=False)
                v = export.pack(m, light)
                i = m["index"].ravel().astype("<u2" if len(v) < 65536 else "<u4")
                if level == 0:
                    size = [float(np.hypot(v["point"][:, 0], v["point"][:, 1]).max()), float(v["point"][:, 2].max())]
            counts.append(len(i) // 3)
            out[f"{level}|v"], out[f"{level}|i"] = np.frombuffer(squeeze(v), np.uint8), np.frombuffer(squeeze(i), np.uint8)
            out[f"{level}|n"] = np.array([len(v), len(i), i.itemsize])
        out["size"], out["counts"] = np.array(size), np.array(counts)
        np.savez(os.path.join(folder, name.replace("/", "+") + ".npz"), **out)
        print(f"MADE {name} {counts} {time.time() - began:.1f}s", flush=True)


def join(folder, target):
    for material in ("works", "plants"):
        blob, listed, total = [], [], 0
        for name, work in WORKS.items():
            path = os.path.join(folder, name.replace("/", "+") + ".npz")
            if work.material != material:
                continue
            if not os.path.exists(path):
                print("MISSING", name)
                continue
            d = np.load(path)
            levels = []
            for level in range(3):
                n, k, item = (int(x) for x in d[f"{level}|n"])
                v, i = d[f"{level}|v"].tobytes(), d[f"{level}|i"].tobytes()
                levels.append({"vertices": n, "at": total, "squeezed": len(v), "indices": k, "index_at": total + len(v), "index_squeezed": len(i), "wide": item == 4})
                blob += [v, i]
                total += len(v) + len(i)
            listed.append({"name": name, "levels": levels, "radius": round(float(d["size"][0]), 2), "height": round(float(d["size"][1]), 2)})
        if not listed:
            continue
        header = json.dumps({"material": material, "pieces": listed}).encode()
        header += b" " * (-len(header) % 8)
        with open(os.path.join(target, material + ".pack"), "wb") as f:
            f.write(b"ZAFIGUR1" + struct.pack("<Q", len(header)) + header + b"".join(blob))
        print("PACK", material, len(listed), "pieces", total // 1024, "KB", flush=True)
    import tables
    tables.write(target)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    load_all()
    if a[0] == "share":
        share(int(a[1]), int(a[2]), a[3], a[4:])
    else:
        join(a[1], a[2])
