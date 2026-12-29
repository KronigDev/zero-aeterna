"""Collects the settings of all maps in one file, so that the menus need not open every map: python index.py <data folder>"""
import json
import os
import re
import struct
import sys

root = os.path.join(sys.argv[1], "maps")
found = {}
for folder, kind in (("skirmishes", "skirmish"), ("scenarios", "scenario"), ("tutorials", "tutorial"), ("random", "random")):
    for name in sorted(os.listdir(os.path.join(root, folder))):
        stem, end = os.path.splitext(name)
        path = os.path.join(root, folder, name)
        if stem.startswith("_"):
            continue
        if kind == "random":
            if end != ".json":
                continue
            entry = json.load(open(path, encoding="utf8"))["settings"]
        else:
            if end != ".xml":
                continue
            text = open(path, encoding="utf8").read()
            entry = re.search(r"<ScriptSettings>\s*<!\[CDATA\[(.*?)\]\]>", text, re.S)
            entry = json.loads(entry.group(1)) if entry else {}
            if os.path.exists(path[:-4] + ".pmp"):
                with open(path[:-4] + ".pmp", "rb") as f:
                    magic, version, size, patches = struct.unpack("<4sIII", f.read(16))
                entry["Size"] = patches * 16
                assert magic == b"PSMP" and 0 < patches < 65, path
            else:                                        # flat land, described in one line
                entry["Size"] = int(re.search(r'<Terrain[^>]* patches="(\d+)"', text).group(1)) * 16
        entry.setdefault("Name", stem)
        entry["Kind"] = kind
        found[f"{folder}/{stem}"] = entry
biomes = {}
top = os.path.join(root, "random", "biomes")
for folder, _, names in os.walk(top):
    for name in names:
        if name.endswith(".json"):
            told = json.load(open(os.path.join(folder, name), encoding="utf8")).get("Description")
            if told:
                biomes[os.path.relpath(os.path.join(folder, name), top).replace(os.sep, "/")[:-5]] = told
json.dump({"maps": found, "biomes": biomes}, open(os.path.join(root, "index.json"), "w", encoding="utf8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
print(len(found), "maps", len(biomes), "biomes")
