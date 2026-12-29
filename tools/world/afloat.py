"""Writes into game/art/aliases.json which decorations float on water instead of lying on the ground below: python tools/world/afloat.py <actors of 0 A.D.>"""
import json
import os
import sys

actors = sys.argv[1] if len(sys.argv) > 1 else "E:/0ad-modern/binaries/data/mods/public/art/actors"
target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../game/art/aliases.json")
with open(target, encoding="utf8") as file:
    table = json.load(file)
afloat = []
for folder, _, names in os.walk(actors):
    for name in names:
        path = os.path.join(folder, name)
        with open(path, encoding="utf8", errors="replace") as file:
            if name.endswith(".xml") and "<float" in file.read():
                afloat.append(os.path.relpath(path, actors).replace("\\", "/")[:-4])
table = {"same": table.get("same", table), "floats": sorted(afloat)}
with open(target, "w", encoding="utf8", newline="\n") as file:
    json.dump(table, file, indent="\t", ensure_ascii=False)
print("AFLOAT", len(afloat))
