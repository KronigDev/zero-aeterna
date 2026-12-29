"""Turns the machines into a pack: blender -b --python machine_build.py -- share <number> <of> <folder>   or   -- join <of> <folder> <pack>"""
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export  # noqa: E402
from export import pack, shade  # noqa: E402
import engines  # noqa: E402,F401
import ships  # noqa: E402,F401
from machines import MACHINES  # noqa: E402

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "share":
        number, of, folder = int(a[1]), int(a[2]), a[3]
        names = [n for n in MACHINES if len(a) < 5 or any(w in n for w in a[4:])][number::of]
        export.RAYS, export.REACH = 14, 1.3          # machines are larger than people, so light is blocked over a longer way
        for name in names:
            out = {}
            for level in range(3):
                part = MACHINES[name](level)
                if not part.faces:
                    out[f"{name}|{level}|v"], out[f"{name}|{level}|i"] = np.zeros(0, export.VERTEX), np.zeros(0, "<u2")
                    continue
                m = part.arrays()
                out[f"{name}|{level}|v"], out[f"{name}|{level}|i"] = pack(m, shade(m, [], pictures=False)), m["index"].astype("<u2").ravel()
                assert len(m["points"]) < 65536, name
            print("MADE", name, [len(out[f"{name}|{l}|i"]) // 3 for l in range(3)], flush=True)
            np.savez(os.path.join(folder, f"machine_{name}.npz"), **out)
    else:
        from mesh import CELL, CELLS_FROM, SHEET, SLOTS, STRIPS
        of, folder, target = int(a[1]), a[2], a[3]
        data = {}
        for name in MACHINES:
            data.update(np.load(os.path.join(folder, f"machine_{name}.npz")))
        blob, listed, total = [], [], 0
        def add(raw):
            global total
            blob.append(raw)
            total += len(raw)
            return total - len(raw)
        for name in MACHINES:
            levels = []
            for level in range(3):
                v, i = data[f"{name}|{level}|v"], data[f"{name}|{level}|i"]
                levels.append({"vertices": len(v), "at": add(v.tobytes()), "indices": len(i), "index_at": add(i.tobytes() + b"\0" * (len(i) % 2 * 2))})
            listed.append({"name": name, "levels": levels})
        import engine_teams
        import ship_teams
        skeletons = []
        for team in [*engine_teams.TEAMS, *ship_teams.TEAMS]:
            moves = np.load(os.path.join(folder, f"moves_{team.name}.npz"))
            raw = moves["rows"].tobytes()
            skeletons.append({**json.loads(str(moves["about"])), "at": add(raw + b"\0" * (-len(raw) % 4)), "half": True})
        header = json.dumps({"sheet": SHEET, "cells_from": CELLS_FROM, "cell": CELL, "slots": SLOTS, "strips": [{"name": n, "first": f, "height": h} for n, (f, h) in STRIPS.items()], "pieces": listed, "skeletons": skeletons}).encode()
        header += b" " * (-len(header) % 8)
        with open(target, "wb") as f:
            f.write(b"ZAFIGUR1" + struct.pack("<Q", len(header)) + header + b"".join(blob))
        print("PACK", len(listed), "machines", len(skeletons), "skeletons", total // 1024, "KB", flush=True)
