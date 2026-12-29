"""Sorts the grounds of the original into groups for the map editor: tools/ground/groups.py <folder of the original's terrains>"""
import json
import pathlib
import sys

here = pathlib.Path(__file__).resolve().parents[2]
known = json.loads((here / "game/world/ground/grounds.json").read_text(encoding="utf8"))
source = pathlib.Path(sys.argv[1])
groups = {}
for file in sorted(source.rglob("*.xml")):
    folder = file.relative_to(source).parts[0]
    if file.stem in known and len(file.relative_to(source).parts) > 1:
        groups.setdefault(folder.removeprefix("biome-"), []).append(file.stem)
missing = sorted(set(known) - {name for names in groups.values() for name in names})
if missing:
    groups["special"] = sorted(set(groups.get("special", [])) | set(missing))
(here / "game/world/ground/groups.json").write_text(json.dumps(dict(sorted(groups.items())), indent="\t"), encoding="utf8", newline="\n")
print({name: len(names) for name, names in groups.items()}, "without a folder:", len(missing))
