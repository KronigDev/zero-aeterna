"""Pictures of finished animals for checking: from the side, half from the front and the head from near."""
import json
import math
import os

import bpy
import numpy as np

from beasts import KINDS, UNITS

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..", "game", "art", "figures")
SLOT_NAMES = ("fixed", "main", "second", "third", "skin", "hair", "metal", "player")


def linear(text):
    if text == "player":
        text = "#2b5fd0"
    c = np.array([int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return c ** 2.2


def material(name, colour, normal, flip=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    new = t.nodes.new
    bsdf = t.nodes["Principled BSDF"]
    a, b = new("ShaderNodeTexImage"), new("ShaderNodeTexImage")
    a.image, b.image = colour, normal
    tint = new("ShaderNodeVertexColor")
    tint.layer_name = "Tint"
    dyed = new("ShaderNodeMix")
    dyed.data_type, dyed.blend_type = "RGBA", "MULTIPLY"
    dyed.inputs[0].default_value = 1.0
    t.links.new(a.outputs[0], dyed.inputs[6])
    t.links.new(tint.outputs[0], dyed.inputs[7])
    mix = new("ShaderNodeMix")
    mix.data_type = "RGBA"
    t.links.new(a.outputs[1], mix.inputs[0])
    t.links.new(a.outputs[0], mix.inputs[6])
    t.links.new(dyed.outputs[2], mix.inputs[7])
    lit = new("ShaderNodeMix")
    lit.data_type, lit.blend_type = "RGBA", "MULTIPLY"
    lit.inputs[0].default_value = 1.0
    light = new("ShaderNodeMapRange")
    light.inputs[3].default_value = .42
    t.links.new(tint.outputs[1], light.inputs[0])
    t.links.new(mix.outputs[2], lit.inputs[6])
    t.links.new(light.outputs[0], lit.inputs[7])
    t.links.new(lit.outputs[2], bsdf.inputs["Base Color"])
    split = new("ShaderNodeSeparateColor")
    t.links.new(b.outputs[0], split.inputs[0])
    t.links.new(split.outputs[2], bsdf.inputs["Roughness"])
    join = new("ShaderNodeCombineColor")
    t.links.new(split.outputs[0], join.inputs[0])
    t.links.new(split.outputs[1], join.inputs[1])
    join.inputs[2].default_value = 1.0
    bump = new("ShaderNodeNormalMap")
    bump.uv_map = "uv"
    t.links.new(join.outputs[0], bump.inputs["Color"])
    t.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def picture(name, data, plain=False):
    h, w = data.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=True)
    if plain:
        image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set((data[::-1].astype(np.float32) / 255).ravel())
    return image


def look(path, folder, names, level=0):
    import coats
    import shapes
    units = json.load(open(os.path.join(ART, "recipes_beasts.json"), encoding="utf-8"))["units"]
    rows = []
    for name in names:
        name, _, number = name.partition(":")
        actor = next((a for a in ("fauna/" + name, name) if a in units), None) or min((a for a, u in units.items() if u["skeleton"] == name), key=lambda a: (not a.startswith("fauna/"), len(a)))
        rows.append(tiles(folder, units[actor]["skeleton"], units[actor]["looks"][int(number or 0)], level, path, coats, shapes))
    wide = max(r.shape[1] for r in rows)
    whole = np.concatenate([np.pad(r, ((0, 0), (0, wide - r.shape[1]), (0, 0))) for r in rows], axis=0)
    image = bpy.data.images.new("all", whole.shape[1], whole.shape[0], alpha=True)
    image.pixels.foreach_set(whole[::-1].astype(np.float32).ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()


def tiles(folder, kind, recipe, level, path, coats, shapes):
    from preview import render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b, data = KINDS[kind], np.load(os.path.join(folder, kind + ".npz"))
    eyes = coats.eye_pictures(shapes.EYES, 512)
    mats = {254: material("skin", picture("c", data["colour"]), picture("n", data["normal"], True)), 253: material("eyes", picture("ec", eyes[0]), picture("en", eyes[1], True))}
    people = [bpy.data.images.load(os.path.join(ART, f"people_{x}.png")) for x in ("colour", "normal")]
    people[1].colorspace_settings.name = "Non-Color"
    for i in people:
        i.alpha_mode = "CHANNEL_PACKED"
    mats[0] = material("gear", *people)
    dye = {"fixed": np.ones(3)} | {s: linear(recipe.get(s, "#8a8a8a")) for s in SLOT_NAMES[1:]}
    low, high = np.full(3, 9e9), np.full(3, -9e9)
    for piece in recipe["pieces"]:
        own = dict(dye)
        if isinstance(piece, list):
            piece, more = piece
            own |= {k: linear(v) for k, v in more.items() if k in SLOT_NAMES}
        v, index = data[f"p|{piece}|{level}|v"], data[f"p|{piece}|{level}|i"].reshape(-1, 3)
        if not len(index):
            continue
        if piece == kind:
            low, high = v["point"].min(axis=0), v["point"].max(axis=0)
        strip = np.where(v["strip"] >= 253, v["strip"], 0)[index[:, 0]]
        tint = np.array([own[SLOT_NAMES[s]] for s in v["slot"]]) * (v["tint"][:, :3] / 255.0) ** 1.0 * np.where(v["slot"] == 0, 1.0, 1.0)[:, None]
        for number in np.unique(strip):
            tri = index[strip == number]
            used, back = np.unique(tri, return_inverse=True)
            mesh = bpy.data.meshes.new(piece)
            mesh.from_pydata(v["point"][used].tolist(), [], back.reshape(-1, 3).tolist())
            layer = mesh.uv_layers.new(name="uv")
            uv = v["uv"][used][back.reshape(-1)].copy()
            uv[:, 1] = 1 - uv[:, 1]
            layer.data.foreach_set("uv", uv.astype(np.float32).ravel())
            colour = mesh.color_attributes.new("Tint", "FLOAT_COLOR", "POINT")
            pow_ = tint[used] if number else (v["tint"][used][:, :3] / 255.0) ** 2.2 * np.array([own[SLOT_NAMES[s]] for s in v["slot"][used]])
            pow_ = (v["tint"][used][:, :3] / 255.0) ** 2.2 * np.array([own[SLOT_NAMES[s]] for s in v["slot"][used]])
            colour.data.foreach_set("color", np.column_stack((pow_ * 1.42, v["tint"][used][:, 3] / 255.0)).astype(np.float32).ravel())
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
            mesh.normals_split_custom_set_from_vertices((v["normal"][used] / 32767.0).tolist())
            mesh.materials.append(mats[int(number)])
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(piece, mesh))
    k = UNITS * b.size
    middle = (low + high) / 2
    span = high - low
    head = KINDS[kind].head
    at = np.array((0, -(head[0][0] + head[-1][0]) / 2, (head[0][1] + head[-1][1]) / 2)) * k
    long = math.dist(head[0][:2], head[-1][:2]) * k
    out = []
    size = max(span[1], span[2] * 1.28) * 1.12
    views = [(middle, 90, 8, size), (middle, 38, 22, size * .92), (at, 58, 6, long * 2.5), (at, 12, 10, long * 2.3)]
    if os.environ.get("CLOSE"):         # an eye and a front foot instead of the whole animal
        eye = shapes.clay_of(kind).eyes[0]
        views[0] = (np.array(eye[0]) * (-1, -1, 1) * k, 75, 5, eye[1] * k * 9)
        foot = b.joints.get("fr_hoof", b.joints["body"])
        views[1] = (np.array((-abs(foot[0]), foot[1], foot[2] * 1.2)) * k, 55, 8, b.joints["body"][2] * k * .7)
    for centre, turn, tilt, width in views:
        temp = path + ".tile.png"
        for o in [o for o in bpy.data.objects if o.type == "CAMERA"]:
            bpy.data.objects.remove(o)
        # The animal looks towards -y, so the camera goes around to its front.
        render(temp, centre=tuple(centre), turn=turn, tilt=tilt, width=width, pixels=(500, 400))
        i = bpy.data.images.load(temp)
        data_ = np.empty(500 * 400 * 4, np.float32)
        i.pixels.foreach_get(data_)
        out.append(data_.reshape(400, 500, 4)[::-1])
        bpy.data.images.remove(i)
        os.remove(temp)
    return np.concatenate(out, axis=1)
