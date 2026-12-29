"""Render parts for checking: blender -b --python preview.py -- <picture.png> <python expression giving [(part, colours)]> [pose]"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body  # noqa: E402
import rig  # noqa: E402
from mesh import SLOTS  # noqa: E402

COLOURS = {"fixed": (.8, .8, .8), "main": (.85, .8, .7), "second": (.55, .2, .15), "third": (.35, .22, .13), "skin": (.80, .56, .42), "hair": (.16, .10, .06), "metal": (.78, .60, .32), "player": (.10, .22, .62)}


def skinned(arrays, bones, rest):
    names = rig.HUMAN if set(rest) == set(rig.HUMAN) else list(rest)
    m = np.array([bones[n] @ np.linalg.inv(rest[n]) for n in names])
    p = np.column_stack((arrays["points"], np.ones(len(arrays["points"]))))
    out = np.zeros_like(p)
    for k in range(4):
        out += np.einsum("nij,nj->ni", m[arrays["bones"][:, k]], p) * arrays["weights"][:, k:k + 1]
    return out[:, :3]


def show(arrays, name, offset=(0, 0, 0), pose=None, rest=None, colours=None):
    points = skinned(arrays, pose, rest) if pose else arrays["points"]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((points + np.array(offset)).tolist(), [], arrays["index"].tolist())
    layer = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    palette = {**COLOURS, **(colours or {})}
    c = np.array([palette[SLOTS[s]] for s in arrays["slots"]]) * arrays["tints"]
    layer.data.foreach_set("color", np.column_stack((c, np.ones(len(c)))).astype(np.float32).ravel())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if not pose:
        mesh.normals_split_custom_set_from_vertices(arrays["normals"].tolist())
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mat = bpy.data.materials.get("vc") or bpy.data.materials.new("vc")
    mat.use_nodes = True
    if "attr" not in mat.node_tree.nodes:
        node = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        node.name = "attr"
        node.layer_name = "Col"
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        mat.node_tree.links.new(node.outputs[0], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = .7
    mesh.materials.append(mat)
    return obj


def render(path, centre=(0, 0, 1.9), size=4.6, turn=25, tilt=12, pixels=(900, 900), width=None):
    scene = bpy.context.scene
    engines = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = pixels
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    cam.ortho_scale = width or size
    obj = bpy.data.objects.new("c", cam)
    scene.collection.objects.link(obj)
    a, b = math.radians(turn), math.radians(tilt)
    obj.location = (centre[0] - 30 * math.sin(a) * math.cos(b), centre[1] - 30 * math.cos(a) * math.cos(b), centre[2] + 30 * math.sin(b))
    obj.rotation_euler = (math.pi / 2 - b, 0, -a)
    scene.camera = obj
    if "sun" not in bpy.data.objects:
        for name, energy, rot in (("sun", 3.2, (math.radians(50), 0, math.radians(-35))), ("fill", 0.9, (math.radians(60), 0, math.radians(140)))):
            light = bpy.data.lights.new(name, "SUN")
            light.energy = energy
            o = bpy.data.objects.new(name, light)
            o.rotation_euler = rot
            scene.collection.objects.link(o)
        scene.world = bpy.data.worlds.new("w")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.55, .6, .68, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
