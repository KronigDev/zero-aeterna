"""Copies the silhouettes in use from a copy of github.com/game-icons/icons: gather.py <folder of the collection>"""
import os, sys, glob, re
import tables
source = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(sys.argv[1], "*", "*.svg"))}
target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../art/icons")
wanted = {layer.split()[0] for r in tables.RELIEFS.values() for layer in r[2:]} | set(tables.GLYPHS.values()) | {layer.split()[0] for r in list(tables.LOOSE.values()) + list(tables.EMBLEMS.values()) for layer in r if isinstance(layer, str) and layer[0] != '('}
missing = sorted(wanted - set(source))
people = {}
for name in sorted(wanted & set(source)):
    text = open(source[name], encoding="utf8").read()
    text = re.sub(r'<path d="M0 0h512v512H0z"\s*/>', "", text)
    open(os.path.join(target, name + ".svg"), "w", encoding="utf8", newline="\n").write(text)
    people.setdefault(os.path.basename(os.path.dirname(source[name])), []).append(name)
with open(os.path.join(target, "LICENCE.txt"), "w", encoding="utf8", newline="\n") as f:
    f.write("Silhouettes from https://game-icons.net, Creative Commons Attribution 3.0 (https://creativecommons.org/licenses/by/3.0/).\nThe game shows them as reliefs or with a golden gradient.\n\n")
    for who in sorted(people):
        f.write(f"{who}: {', '.join(people[who])}\n")
print(len(wanted), "wanted, missing:", missing, "by", {k: len(v) for k, v in people.items()})
