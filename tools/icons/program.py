"""The icon of the program for Windows and the window: program.py <picture made by frames.py and cut.py> <game folder>
Small sizes show only the helmet, because the ornament around it could not be recognised."""
import os, sys
import numpy as np
from PIL import Image

whole = Image.open(sys.argv[1]).convert("RGBA")
side = whole.width
cut = round(side * .12)
inner = np.asarray(whole.crop((cut, cut, side - cut, side - cut))).copy()
n = inner.shape[0]
y, x = np.mgrid[0:n, 0:n] - (n - 1) / 2
inner[..., 3] = (np.clip(n / 2 - np.hypot(x, y), 0, 1) * 255).astype(np.uint8)
inner = Image.fromarray(inner, "RGBA")
sizes = [256, 128, 96, 64, 48, 40, 32, 24, 20, 16]
pictures = [(whole if s > 40 else inner).resize((s, s), Image.LANCZOS) for s in sizes]
target = os.path.join(sys.argv[2], "art/ui")
pictures[0].save(os.path.join(target, "program.ico"), sizes=[(s, s) for s in sizes], append_images=pictures[1:])
whole.save(os.path.join(target, "program.png"))
# The window takes the biggest picture of its file and shrinks it badly: give it only the sizes that Windows shows.
small = [inner.resize((s, s), Image.LANCZOS) for s in (32, 16)]
small[0].save(os.path.join(target, "window.ico"), sizes=[(32, 32), (16, 16)], append_images=small[1:])
inner.resize((256, 256), Image.LANCZOS).save(os.path.join(target, "program_small.png"))
