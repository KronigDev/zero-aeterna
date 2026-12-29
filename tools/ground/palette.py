"""Measures the average colour of every ground texture of the original game. Run inside Blender:

    blender --background --factory-startup --python palette.py -- <original art/terrains> <original art/textures/terrain> <output.json>
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

import bpy
import numpy as np

terrains, textures, output = sys.argv[sys.argv.index("--") + 1:]
result, measured, missing = {}, {}, []
for folder, _, files in sorted(os.walk(terrains)):
    for file in sorted(files):
        if not file.endswith(".xml"):
            continue
        root = ET.parse(os.path.join(folder, file)).getroot()
        base = next((t.get("file") for t in root.iter("texture") if t.get("name") == "baseTex"), None)
        if root.tag != "terrain" or not base:
            continue
        if base not in measured:
            try:
                image = bpy.data.images.load(os.path.join(textures, base))
                image.scale(32, 32)
                pixels = np.empty(32 * 32 * 4, np.float32)
                image.pixels.foreach_get(pixels)
                measured[base] = [round(float(v), 4) for v in pixels.reshape(-1, 4)[:, :3].mean(0)]
                bpy.data.images.remove(image)
            except Exception as error:
                measured[base] = None
                missing.append(f"{base}: {error}")
        material = root.findtext("material") or ""
        result[file[:-4]] = {"folder": os.path.relpath(folder, terrains).replace("\\", "/"), "colour": measured[base], "steep": "triplanar" in material}
with open(output, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=0, sort_keys=True)
print("PALETTE", len(result), "grounds,", len(measured), "textures, missing:", len(missing), missing[:5])
