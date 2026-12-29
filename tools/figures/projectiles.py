"""Finds out what every unit and building shoots with: python projectiles.py <art folder of the original> <target.json>

The original names it as a part of the figure that is fastened to the point "projectile".
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

art, target = sys.argv[1:]
known, reading = {}, set()


def variant(node, depth=0):
    """What this variant shoots with, itself or the file it builds on; otherwise what is fastened to it."""
    for prop in node.iter("prop"):
        if prop.get("attachpoint") == "projectile" and prop.get("actor"):
            return prop.get("actor")
    file = node.get("file")
    if file and depth < 8:
        try:
            found = variant(ET.parse(os.path.join(art, "variants", file)).getroot(), depth + 1)
        except (OSError, ET.ParseError):
            found = None
        if found:
            return found
    for prop in node.iter("prop"):
        if prop.get("actor"):
            found = actor(prop.get("actor"))
            if found:
                return found
    return None


def actor(name):
    if name in known:
        return known[name]
    if name in reading:
        return None
    reading.add(name)
    found = None
    try:
        root = ET.parse(os.path.join(art, "actors", name)).getroot()
        for part in root.iter("variant"):
            found = found or variant(part)
    except (OSError, ET.ParseError):
        pass
    reading.discard(name)
    known[name] = found
    return found


for top in ("units", "structures", "fauna"):
    for folder, _, files in os.walk(os.path.join(art, "actors", top)):
        for file in files:
            if file.endswith(".xml"):
                actor(os.path.relpath(os.path.join(folder, file), os.path.join(art, "actors")).replace(os.sep, "/"))
found = {name[:-4]: os.path.basename(what)[:-4] for name, what in sorted(known.items()) if what and name.split("/")[0] in ("units", "structures", "fauna")}
json.dump(found, open(target, "w", encoding="utf8", newline="\n"), indent=0)
print(len(found), "shoot with", sorted(set(found.values())))
