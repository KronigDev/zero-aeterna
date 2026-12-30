"""Writes the licences of all Rust libraries that a package of the workspace is built from.

python tools/release/licences_rust.py <package> <target> <file>
"""
import json
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

RUST = Path(__file__).resolve().parents[2] / "rust"

package, target, file = sys.argv[1:]
facts = json.loads(subprocess.run(["cargo", "metadata", "--format-version", "1", "--locked", "--filter-platform", target], cwd=RUST, capture_output=True, check=True, text=True, encoding="utf8").stdout)
packages = {p["id"]: p for p in facts["packages"]}
nodes = {n["id"]: n for n in facts["resolve"]["nodes"]}
start = next(p["id"] for p in facts["packages"] if p["name"] == package and p["source"] is None)
found, todo = set(), [start]
while todo:
    at = todo.pop()
    if at in found:
        continue
    found.add(at)
    todo += [d["pkg"] for d in nodes[at]["deps"] if any(k["kind"] != "dev" for k in d["dep_kinds"])]
libraries = sorted((packages[i] for i in found if packages[i]["source"]), key=lambda p: (p["name"], p["version"]))

texts = OrderedDict()                                     # text -> libraries that have it
for p in libraries:
    folder = Path(p["manifest_path"]).parent
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", "COPYRIGHT", "UNLICENSE")):
            text = "\n".join(line.rstrip() for line in path.read_text("utf8", errors="replace").strip().splitlines())
            texts.setdefault(text, []).append(f"{p['name']} {p['version']}")
out = ["The Rust libraries in this program", ""]
for p in libraries:
    out.append(f"{p['name']} {p['version']}: {p['license'] or 'see below'}" + (f", {p['repository']}" if p["repository"] else ""))
for text, names in texts.items():
    out += ["", "", "==== " + ", ".join(names) + " ====", "", text]
Path(file).write_text("\n".join(out) + "\n", "utf8", newline="\n")
print(len(libraries), "libraries,", len(texts), "texts")
