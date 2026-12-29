"""Blender: renders the reliefs. blender -b --factory-startup --python relief.py -- <folder of heights.py> <folder for .png> [names]"""
import bpy, os, sys, glob, time
import numpy as np

source, target, *only = sys.argv[sys.argv.index("--") + 1:]
os.makedirs(target, exist_ok=True)
for thing in list(bpy.data.objects):
    bpy.data.objects.remove(thing)
SIDE = 512
mesh = bpy.data.meshes.new("relief")
n = SIDE
grid = np.arange(n * n).reshape(n, n)
quads = np.stack([grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]], -1).reshape(-1, 4)
mesh.vertices.add(n * n)
mesh.loops.add(len(quads) * 4)
mesh.polygons.add(len(quads))
mesh.loops.foreach_set("vertex_index", quads.ravel())
mesh.polygons.foreach_set("loop_start", np.arange(0, len(quads) * 4, 4))
mesh.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
places = np.zeros((n * n, 3), np.float32)
yy, xx = np.mgrid[0:n, 0:n]
places[:, 0] = xx.ravel() / (n - 1) * 2 - 1
places[:, 1] = 1 - yy.ravel() / (n - 1) * 2
mesh.vertices.foreach_set("co", places.ravel())
mesh.update(calc_edges=True)
paint = mesh.attributes.new("paint", "FLOAT_COLOR", "POINT")
trait = mesh.attributes.new("trait", "FLOAT_COLOR", "POINT")
thing = bpy.data.objects.new("relief", mesh)
bpy.context.scene.collection.objects.link(thing)

material = bpy.data.materials.new("relief")
material.use_nodes = True
nodes, links = material.node_tree.nodes, material.node_tree.links
surface = next(x for x in nodes if x.type == "BSDF_PRINCIPLED")
a = nodes.new("ShaderNodeAttribute"); a.attribute_name = "paint"
b = nodes.new("ShaderNodeAttribute"); b.attribute_name = "trait"
s = nodes.new("ShaderNodeSeparateColor")
links.new(a.outputs["Color"], surface.inputs["Base Color"])
links.new(b.outputs["Color"], s.inputs["Color"])
links.new(s.outputs["Red"], surface.inputs["Metallic"])
links.new(s.outputs["Green"], surface.inputs["Roughness"])
mesh.materials.append(material)

scene = bpy.context.scene
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 1.98
camera.location = (0, 0, 5)
scene.collection.objects.link(camera)
scene.camera = camera


def lamp(place, power, size, colour):
    light = bpy.data.lights.new("lamp", "AREA")
    light.energy, light.size, light.color = power, size, colour
    o = bpy.data.objects.new("lamp", light)
    o.location = place
    from mathutils import Vector
    o.rotation_euler = (-Vector(place)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)


FRAMES = "--frames" in only
only = [o for o in only if o != "--frames"]
if FRAMES:                                               # the same light everywhere, so that frames can be stretched
    camera.data.ortho_scale = 2.0
    for turn, power, colour in (((.75, 0.0, .75), 3.2, (1.0, .93, .82)), ((-.6, .9, 0), .9, (.72, .84, 1.0))):
        light = bpy.data.lights.new("sun", "SUN"); light.energy, light.angle, light.color = power, .2, colour
        o = bpy.data.objects.new("sun", light); o.rotation_euler = turn; scene.collection.objects.link(o)
else:
    lamp((-2.6, 2.8, 3.0), 190, 1.6, (1.0, .93, .82))
    lamp((3.2, .6, 2.0), 45, 2.5, (.72, .84, 1.0))
    lamp((.2, -3.2, 1.3), 30, 2.0, (1.0, .74, .5))
world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
w = world.node_tree
g = w.nodes.new("ShaderNodeTexGradient"); c = w.nodes.new("ShaderNodeTexCoord"); m = w.nodes.new("ShaderNodeMapping"); r = w.nodes.new("ShaderNodeValToRGB")
m.inputs["Rotation"].default_value = (0.0, 1.2, .8)
w.links.new(c.outputs["Generated"], m.inputs["Vector"]); w.links.new(m.outputs["Vector"], g.inputs["Vector"]); w.links.new(g.outputs["Fac"], r.inputs["Fac"])
e = r.color_ramp.elements
e[0].color = (.05, .035, .03, 1); e[1].color = (1.0, .93, .82, 1); e[1].position = .75
x = e.new(.38); x.color = (.24, .19, .17, 1)
w.links.new(r.outputs["Color"], next(k for k in w.nodes if k.type == "BACKGROUND").inputs["Color"])
next(k for k in w.nodes if k.type == "BACKGROUND").inputs["Strength"].default_value = .75

scene.render.engine = "CYCLES"
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
scene.render.resolution_x = scene.render.resolution_y = 320
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast" if "Medium High Contrast" in [l.name for l in scene.view_settings.bl_rna.properties["look"].enum_items] else "None"
try:
    choice = bpy.context.preferences.addons["cycles"].preferences
    choice.compute_device_type = "CUDA"
    choice.get_devices()
    for d in choice.devices:
        d.use = d.type == "CUDA"
    scene.cycles.device = "GPU"
except Exception as problem:
    print("no graphics card:", problem)
start = time.time()
count = 0
for path in sorted(glob.glob(os.path.join(source, "*.npz"))):
    name = os.path.basename(path)[:-4]
    if only and name not in only:
        continue
    d = np.load(path)
    places[:, 2] = d["height"].ravel() / SIDE * 2 * 1.5
    mesh.vertices.foreach_set("co", places.ravel())
    paint.data.foreach_set("color", np.concatenate([d["colour"].reshape(-1, 3), np.ones((n * n, 1), np.float32)], 1).ravel())
    trait.data.foreach_set("color", np.stack([d["metal"].ravel(), d["rough"].ravel(), np.zeros(n * n, np.float32), np.ones(n * n, np.float32)], 1).ravel())
    mesh.update()
    scene.render.filepath = os.path.join(target, name + ".png")
    if FRAMES:
        side = max(int(d["size"]) * 2, 128) if int(d["size"]) < 512 else 512
        scene.render.resolution_x = scene.render.resolution_y = side
        np.savez_compressed(os.path.join(target, name + ".alpha.npz"), alpha=d["alpha"], dark=d["dark"], size=d["size"], box=d["box"])
    bpy.ops.render.render(write_still=True)
    count += 1
print("RELIEFS", count, round(time.time() - start, 1), "s")
