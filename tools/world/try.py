"""Draws pieces without shading them and tells their size and problems: python try.py [parts of names]"""
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from works import WORKS, load_all

load_all()
words = sys.argv[1:]
for name, w in WORKS.items():
    if words and not any(x in name for x in words):
        continue
    began, counts = time.time(), []
    try:
        for level in range(3):
            p = w.make(level)
            counts.append(len(p.faces) if isinstance(p.faces, np.ndarray) else sum(len(f) - 2 for f in p.faces))
            if isinstance(p.faces, np.ndarray):
                p.arrays()
            for what in ("uvs", "bones", "weights", "tints"):
                try:
                    np.array(getattr(p, what), dtype=float)
                except Exception:
                    bad = [i for i, q in enumerate(getattr(p, what)) if not hasattr(q, '__len__') or len(q) != 3 or any(hasattr(v, '__len__') for v in q)] if what in ("uvs", "tints") else []
                    raise ValueError(f"{what} {bad[:2]} {getattr(p, what)[bad[0]] if bad else ''} at {p.points[bad[0]] if bad else ''}")
            if level == 0:
                a = np.array([tuple(q) for q in p.points])
                lo, hi = a.min(0), a.max(0)
        print(f"{name:28s} {str(counts):24s} x {lo[0]:6.1f} {hi[0]:6.1f}  y {lo[1]:6.1f} {hi[1]:6.1f}  top {hi[2]:5.1f}  {time.time() - began:.1f}s", flush=True)
    except Exception:
        print("ERROR", name, traceback.format_exc().strip().splitlines()[-1], "|", "; ".join(x.strip() for x in traceback.format_exc().splitlines() if "line " in x)[-330:], flush=True)
