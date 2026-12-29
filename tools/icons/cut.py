"""Gives rendered frames their transparency and size: cut.py <folder of renders> <folder of the game>"""
import glob, os, sys
import numpy as np
from PIL import Image
os.makedirs(sys.argv[2], exist_ok=True)
for path in glob.glob(os.path.join(sys.argv[1], "*.alpha.npz")):
    d = np.load(path); name = os.path.basename(path)[:-10]
    alpha = Image.fromarray((np.clip(d["alpha"], 0, 1) * 255).astype(np.uint8))
    box, size = [int(v) for v in d["box"]], int(d["size"])
    picture = Image.open(os.path.join(sys.argv[1], name + ".png")).convert("RGB").resize(alpha.size, Image.LANCZOS)
    # Leather and stone take on the warm dark of the interface, metal keeps its shine.
    dark = np.asarray(Image.fromarray(d["dark"]).resize(alpha.size, Image.LANCZOS), np.float32)[..., None]
    tone = np.array((.52, .40, .33), np.float32) if name.startswith("panel") else np.ones(3, np.float32) if name.startswith("res_") else np.array((.80, .60, .50), np.float32)
    picture = Image.fromarray(np.clip(np.asarray(picture, np.float32) * (1 - dark + dark * tone), 0, 255).astype(np.uint8))
    picture.putalpha(alpha)
    picture = picture.crop(box)
    high = round(size * (box[3] - box[1]) / (box[2] - box[0]))
    # Colours count as much as they are visible, or dark seams would appear.
    a = np.asarray(picture, np.float32) / 255
    a[..., :3] *= a[..., 3:]
    parts = [np.asarray(Image.fromarray(a[..., i]).resize((size, high), Image.LANCZOS)) for i in range(4)]
    out = np.stack(parts, -1); out[..., :3] /= np.maximum(out[..., 3:], 1e-3)
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(os.path.join(sys.argv[2], name + ".png"))
    print(name, size, high)
