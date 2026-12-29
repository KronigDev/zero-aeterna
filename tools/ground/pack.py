"""Combines the ground kinds into two texture atlases and assigns every ground name of the original to a kind. Run inside Blender:

    blender --background --factory-startup --python pack.py -- <folder with rendered kinds> <palette.json> <game/world/ground>
"""
import json
import os
import re
import sys

import bpy
import numpy as np

KINDS = ["grass", "meadow", "dry", "dirt", "sand", "wet", "rock", "gravel", "paving", "cobble", "farmland", "forest", "shrub", "snow", "ice", "cracked", "lava"]
COLUMNS, ROWS, SIZE = 4, 5, 1024
# The first rule that matches the name decides.
RULES = [
    ("lava", r"lava"), ("rock", r"cliff"), ("ice", r"ice|icy|glacial"), ("snow", r"snow"),
    ("farmland", r"farmland|furrows"), ("paving", r"paving|tile|city|plaza|bridge|wood"), ("cobble", r"road"),
    ("rock", r"mountain|badlands|canyon|cave|walls|granite|sedimentary|petrified"),
    ("forest", r"forr?estfloor|moss|(?<!al)pine|palms"), ("cracked", r"crack|lakebed|clay|flaky"),
    ("gravel", r"rock|stones|pebbles|gravel|slide|coral|corral"),
    ("shrub", r"shrub|scrub|plants|flora|riparian|overgrown|tundra"),
    ("wet", r"(?<!grass_)wet(?!season)|mud|river|shore|bog|sudd|ocean|sea(?!side|son)|depths|deep|bank|water"),
    ("meadow", r"grass.*(field|long|wild|clover|flower)|(field|long|wild|clover|flower).*grass|wetseason"),
    ("grass", r"grass"), ("sand", r"sand|beach|dunes|desert|sahara"), ("dirt", r"dirt|soil|mars|burned"),
]


def linear(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# Kinds with a regular pattern of large parts keep their differences in brightness.
KEEP = {"paving", "ice", "lava", "farmland"}


def blurred(a, radius):
    f = np.fft.fftfreq(SIZE)
    weight = np.exp(-2 * (np.pi * radius) ** 2 * (f[:, None] ** 2 + np.fft.rfftfreq(SIZE)[None, :] ** 2))[..., None]
    return np.fft.irfft2(np.fft.rfft2(a, axes=(0, 1)) * weight, s=(SIZE, SIZE), axes=(0, 1))


def even(srgb):
    """Remove large light and dark patches: from high above they would show as a repeating pattern."""
    colour = linear(srgb)
    soft = blurred(colour, 38)
    colour = colour * (colour.mean((0, 1)) / np.maximum(soft, 1e-3)) ** 0.9
    return np.where(colour <= 0.0031308, colour * 12.92, 1.055 * np.clip(colour, 0.0031308, None) ** (1 / 2.4) - 0.055)


def load(path):
    image = bpy.data.images.load(path)
    image.colorspace_settings.name, image.alpha_mode = "Non-Color", "CHANNEL_PACKED"
    pixels = np.empty(SIZE * SIZE * 4, np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(SIZE, SIZE, 4)


def kind_of(name, entry):
    r, g, b = entry["colour"]
    found = next((kind for kind, pattern in RULES if re.search(pattern, name.lower())), None)
    if found is None:
        found = "rock" if entry["steep"] else "grass" if g > r else "dirt"
    if found in ("grass", "meadow") and r > g * 1.1:
        found = "dry"
    if found == "sand" and r + g + b < 0.9:
        found = "dirt"
    return found


def even_out(kind, sheet, pixels):
    if kind not in KEEP:
        if sheet == "colour":
            pixels[..., :3] = np.clip(even(pixels[..., :3]), 0, 1)
        else:                       # the same for the direction of the surface and its shading, which react to the light
            pixels = np.clip(pixels - 0.9 * (blurred(pixels, 30) - pixels.mean((0, 1))), 0, 1)
    return pixels


def renew(source, target, kinds):
    """Exchange single kinds in finished atlases; the tints follow, so that no landscape changes its mood."""
    path = os.path.join(target, "grounds.json")
    grounds = json.load(open(path, encoding="utf-8"))
    for sheet in ("colour", "detail"):
        image = bpy.data.images.load(os.path.join(target, f"ground_{sheet}.png"))
        image.colorspace_settings.name, image.alpha_mode = "Non-Color", "CHANNEL_PACKED"
        atlas = np.empty(ROWS * COLUMNS * SIZE * SIZE * 4, np.float32)
        image.pixels.foreach_get(atlas)
        atlas = atlas.reshape(ROWS * SIZE, COLUMNS * SIZE, 4)
        for kind in kinds:
            i = KINDS.index(kind)
            row, column = ROWS - 1 - i // COLUMNS, i % COLUMNS
            place = np.s_[row * SIZE:(row + 1) * SIZE, column * SIZE:(column + 1) * SIZE]
            fresh = even_out(kind, sheet, load(os.path.join(source, f"{kind}_{sheet}.png")))
            if sheet == "colour":
                change = (linear(atlas[place][..., :3]).reshape(-1, 3).mean(0) / linear(fresh[..., :3]).reshape(-1, 3).mean(0)) ** 0.8
                for entry in grounds.values():
                    if entry[0] == i:
                        entry[1:] = [round(float(v * c), 3) for v, c in zip(entry[1:], change)]
            atlas[place] = fresh
        image.pixels.foreach_set(atlas.ravel())
        image.save()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(grounds, f, separators=(",", ":"), sort_keys=True)
    print("PACK renewed", kinds)


def main():
    source, palette, target, *only = sys.argv[sys.argv.index("--") + 1:]
    if only:
        return renew(source, target, only)
    os.makedirs(target, exist_ok=True)
    average = {}
    for sheet in ("colour", "detail"):
        atlas = np.zeros((ROWS * SIZE, COLUMNS * SIZE, 4), np.float32)
        for i, kind in enumerate(KINDS):
            path = os.path.join(source, f"{kind}_{sheet}.png")
            if not os.path.exists(path):
                print("PACK missing", path)
                continue
            pixels = load(path)
            if sheet == "colour" and kind not in KEEP:
                pixels[..., :3] = np.clip(even(pixels[..., :3]), 0, 1)
            if sheet == "detail" and kind not in KEEP:
                # The same for the direction of the surface and its shading, which react to the light.
                pixels = np.clip(pixels - 0.9 * (blurred(pixels, 30) - pixels.mean((0, 1))), 0, 1)
            # Blender counts rows from the bottom, the layers count from the top.
            row, column = ROWS - 1 - i // COLUMNS, i % COLUMNS
            atlas[row * SIZE:(row + 1) * SIZE, column * SIZE:(column + 1) * SIZE] = pixels
            if sheet == "colour":
                average[kind] = linear(pixels[..., :3]).reshape(-1, 3).mean(0)
        image = bpy.data.images.new(sheet, COLUMNS * SIZE, ROWS * SIZE, alpha=True, is_data=True)
        image.alpha_mode = "CHANNEL_PACKED"
        image.pixels.foreach_set(atlas.ravel())
        image.filepath_raw, image.file_format = os.path.join(target, f"ground_{sheet}.png"), "PNG"
        image.save()
    grounds = {}
    for name, entry in json.load(open(palette, encoding="utf-8")).items():
        kind = kind_of(name, entry)
        # Move the new texture towards the colour of the original so that every landscape keeps its mood.
        tint = np.clip(linear(entry["colour"]) / average.get(kind, np.ones(3)), 0.3, 2.2) ** 0.8
        grounds[name] = [KINDS.index(kind)] + [round(float(v), 3) for v in tint]
    # Napata paints its ditches with the plain blue of the test pictures; damp sand is what belongs there.
    grounds["blue"] = grounds["desert_sand_wet"]
    with open(os.path.join(target, "grounds.json"), "w", encoding="utf-8") as f:
        json.dump(grounds, f, separators=(",", ":"), sort_keys=True)
    print("PACK", len(grounds), "grounds,", {k: sum(v[0] == i for v in grounds.values()) for i, k in enumerate(KINDS)})


main()
