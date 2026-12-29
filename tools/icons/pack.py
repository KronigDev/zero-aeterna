"""Packs pictures for the interface: pack.py <target.pack> <side of reliefs> <folder of reliefs> <folder of signs> [more folders kept as they are]"""
import io, json, os, struct, sys, glob
from PIL import Image
target, side = sys.argv[1], int(sys.argv[2])
table, blob = {}, b""
for number, folder in enumerate(sys.argv[3:]):
    for path in sorted(glob.glob(os.path.join(folder, "*.png"))):
        name = ("tech/" if number == 0 else "") + os.path.basename(path)[:-4]
        picture = Image.open(path)
        out = io.BytesIO()
        if number == 0:
            picture.convert("RGB").resize((side, side), Image.LANCZOS).save(out, "WEBP", quality=92, method=6)
        else:
            picture.convert("RGBA").save(out, "WEBP", lossless=True, method=6)
        table[name] = [len(blob), len(out.getvalue())]
        blob += out.getvalue()
head = json.dumps(table).encode()
with open(target, "wb") as f:
    f.write(b"ZAPICTS1" + struct.pack("<Q", len(head)) + head + blob)
print("PACKED", len(table), "pictures", len(blob) // 1024, "KB")
