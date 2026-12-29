class_name Content
extends RefCounted
## Knows how everything in the game looks and hands it to the stage when it is needed.

const PLACEHOLDER := preload("res://world/placeholder.gdshader")
const FIGURE := preload("res://world/figure.gdshader")
const FIGURE_BEHIND := preload("res://world/figure_behind.gdshader")
const THING := preload("res://world/thing.gdshader")
const WORKS := preload("res://world/works.gdshader")
const PLANTS := preload("res://world/plants.gdshader")
const GROWING := preload("res://world/works_growing.gdshader")
const NOTHING := preload("res://world/nothing.gdshader")
## Pieces of building sites, which the stage asks for by these names.
const SITES: PackedStringArray = ["site/bay", "site/pile", "site/stake", "site/rope", "site/crane"]
const BEING_BUILT := "growing "
## So much video memory the finest shapes may take together before those that nobody has seen for some time have to go.
const FINE_BYTES := 380 << 20
const FIGURES := "res://art/figures/"
const LABELS := "campaigns/labels/"
const WORLD := "res://art/world/"
## Up to these distances the two finer levels of a figure are drawn.
const FIGURE_LEVELS: PackedFloat32Array = [48.0, 120.0]
## The same for everything that stands, times its size.
const WORK_LEVELS: PackedFloat32Array = [5.0, 13.0]
## Things that fly, by a word in the name of their actor.
const FLYING := {"bolt": "flying.bolt", "jav": "flying.javelin", "arrow_front_flame": "flying.arrow_fire", "arrow": "flying.arrow", "axe": "flying.axe", "slingrock": "flying.stone", "rock": "flying.boulder", "stone": "flying.boulder", "artillery": "flying.boulder", "flame": "flying.arrow_fire"}

var stage: Node3D
## Actors that only have a placeholder.
var unfinished := {}
## What everybody shoots with.
static var _projectiles := {}
var _wishes: Array = []
var _fulfilled := 0
## Previews that wait for a finer shape, by the name of the model.
var _previews := {}
var _tidied := 0

var figures := Figures.new()

var _placeholder := ShaderMaterial.new()
var _thing := ShaderMaterial.new()
## What is needed to show a model that is still being built.
var _options := {}
## Material of every skeleton, with its poses.
var _skins := {}
## The coarser shapes of everything, for previews.
var _meshes := {}
var _looks := {}


func _init(on_stage: Node3D) -> void:
	stage = on_stage
	_placeholder.shader = PLACEHOLDER
	Effects.prepare(stage)
	_load_figures()


func _load_figures() -> void:
	_skins = open_all(figures, _thing)
	for skeleton: String in _skins:
		var outline := ShaderMaterial.new()
		outline.shader = FIGURE_BEHIND
		outline.set_shader_parameter("bones", (_skins[skeleton] as ShaderMaterial).get_shader_parameter("bones"))
		stage.set_outline(_skins[skeleton], outline)
		for clip: Dictionary in figures.clips(skeleton):
			stage.add_clip(clip_name(skeleton, clip.name), clip.row, clip.frames, clip.fps, clip.loops, clip.hit, clip.stride)
	var works: ShaderMaterial = figures.get_material("works")
	var growing := ShaderMaterial.new()
	growing.shader = GROWING
	for key: String in ["sheet_colour", "sheet_normal", "works_colour", "works_detail"]:
		growing.set_shader_parameter(key, works.get_shader_parameter(key) if works else null)
	figures.set_growing_material("works", growing)
	var nothing := ShaderMaterial.new()
	nothing.shader = NOTHING
	figures.set_growing_material("plants", nothing)
	for actor in SITES:
		_add_figure(actor)
	for problem in figures.problems:
		push_warning(problem)


## Movements of people have plain names, all others that of their skeleton in front.
static func clip_name(skeleton: String, clip: String) -> String:
	return clip if skeleton == "human" else "%s:%s" % [skeleton, clip]


## Read all packs and recipes; returns the material of every skeleton.
static func open_all(into: Figures, thing: ShaderMaterial) -> Dictionary:
	for pack: String in ["people", "beasts", "machines"]:
		into.open(FIGURES + pack + ".pack")
	for recipes: String in ["recipes", "recipes_beasts", "recipes_machines"]:
		if FileAccess.file_exists(FIGURES + recipes + ".json"):
			into.open_recipes(FIGURES + recipes + ".json")
	var sheets := {"sheet_colour": "people_colour", "sheet_normal": "people_normal", "beast_colour": "beasts_colour", "beast_normal": "beasts_normal"}
	for key: String in sheets:
		sheets[key] = load(FIGURES + sheets[key] + ".png")
	thing.shader = THING
	thing.set_shader_parameter("sheet_colour", sheets.sheet_colour)
	thing.set_shader_parameter("sheet_normal", sheets.sheet_normal)
	if FileAccess.file_exists(WORLD + "recipes_works.json"):
		var works := ShaderMaterial.new()
		works.shader = WORKS
		for key: String in ["sheet_colour", "sheet_normal"]:
			works.set_shader_parameter(key, sheets[key])
		for key: String in ["works_colour", "works_detail"]:
			works.set_shader_parameter(key, load(WORLD + key + ".png"))
		into.set_material("works", works)
		into.open(WORLD + "works.pack")
		if FileAccess.file_exists(WORLD + "plants.pack"):
			var plants := ShaderMaterial.new()
			plants.shader = PLANTS
			for key: String in ["works_colour", "works_detail"]:
				plants.set_shader_parameter(key, works.get_shader_parameter(key))
			plants.set_shader_parameter("leaves_colour", load(WORLD + "plants_colour.png"))
			plants.set_shader_parameter("leaves_detail", load(WORLD + "plants_detail.png"))
			into.set_material("plants", plants)
			into.open(WORLD + "plants.pack")
		into.open_recipes(WORLD + "recipes_works.json")
	into.add_aliases()
	into.open_marks(WORLD + "marks.json")
	var skins := {}
	for skeleton in into.skeletons():
		var skin := ShaderMaterial.new()
		skin.shader = FIGURE
		for key: String in sheets:
			skin.set_shader_parameter(key, sheets[key])
		skin.set_shader_parameter("bones", into.bones(skeleton))
		skins[skeleton] = skin
	return skins


## Give the stage the looks it has asked for, for at most so many milliseconds. False as long as something is missing.
func provide(most := INF) -> bool:
	for wanted: String in stage.take_wanted():
		var at := wanted.rfind("|")
		_order(wanted.left(at), int(wanted.substr(at + 1)))
	_wishes.append_array(stage.take_missing())
	_fulfilled = 0 if _wishes.is_empty() else _fulfilled
	var begun := Time.get_ticks_usec()
	while _fulfilled < _wishes.size():
		var wish: Dictionary = _wishes[_fulfilled]
		_fulfilled += 1
		var actor: String = wish.actor
		if not (figures.knows(actor) and _add_figure(actor, str(wish.get("kind", "")))) and not (actor.begins_with("particle/") and Effects.add_air(stage, actor)) and not ((actor.contains("weapons/") or actor.contains("projectile") or actor.begins_with("shot|")) and _add_flying(actor)):
			_add_placeholder(wish)
		if Time.get_ticks_usec() - begun > most * 1000.0:
			break
	if _fulfilled == _wishes.size():
		_wishes.clear()
		_fulfilled = 0
	for name in stage.take_growing():
		_add_growing(name)
	while figures.open_orders() > 0 and Time.get_ticks_usec() - begun < most * 1000.0:
		var ready: Dictionary = figures.take_ready()
		if ready.is_empty():
			break
		if ready.has("mesh"):
			_take(ready.model, ready.level, ready.mesh, ready.bytes)
	if Time.get_ticks_msec() - _tidied > 2000:
		_tidied = Time.get_ticks_msec()
		stage.tidy(FINE_BYTES)
	return _wishes.is_empty() and figures.open_orders() == 0


## Have a level of a model made. The name of a model is that of its actor with the number of the look.
func _order(model: String, level: int) -> void:
	var growing := model.begins_with(BEING_BUILT)
	var name := model.trim_prefix(BEING_BUILT)
	var at := name.rfind("#")
	if at > 0:
		figures.order(model, name.left(at), int(name.substr(at + 1)), level, growing)


func _take(model: String, level: int, mesh: Mesh, bytes: int) -> void:
	stage.fill(model, level, mesh, bytes)
	if level == 1 or level > 1 and not _meshes.has(model):
		_meshes[model] = mesh
	for many: WeakRef in _previews.get(model, []):
		if many.get_ref() and (level == 0 or many.get_ref().mesh == null):
			many.get_ref().mesh = mesh
	if level == 0:
		_previews.erase(model)


## A new model on the stage. Its coarser levels are made at once, the finest one when somebody comes close.
func _add_model(name: String, actor: String, look: int, material: Material, options: Dictionary) -> bool:
	var levels: int = figures.levels(actor, look)
	if levels == 0:
		return false
	stage.add_empty_model(name, levels, material, options)
	for level in range(mini(1, levels - 1), levels):
		stage.expect(name, level)
		_order(name, level)
	return true


## How many of the looks that were asked for are there, from 0 to 1.
func share() -> float:
	return float(_fulfilled) / _wishes.size() if not _wishes.is_empty() else 1.0


## The same building with walls that can be cut off, for its building site.
func _add_growing(name: String) -> void:
	if not _options.has(name):
		return
	var at := name.rfind("#")
	if _add_model(BEING_BUILT + name, name.left(at), int(name.substr(at + 1)), null, _options[name]):
		stage.set_growing(name, BEING_BUILT + name)


func _add_figure(actor: String, kind := "") -> bool:
	var recipe: Dictionary = figures.recipe(actor)
	if recipe.skeleton == "":
		return _add_work(actor, recipe, kind)
	var names: Array[String] = []
	for i in int(recipe.count):
		names.append("%s#%d" % [actor, i])
		if not _add_model(names[-1], actor, i, _skins[recipe.skeleton], {"distances": FIGURE_LEVELS, "radius": recipe.get("radius", 4.5), "height": recipe.get("height", 4.0), "effects": Effects.of(actor, {})}):
			return false
	var look: Dictionary = figures.stance(recipe.stance)
	look.merge({"models": names, "scale": recipe.scale, "spread": recipe.spread, "dust": _dust(actor, kind, recipe.skeleton)})
	stage.add_look(actor, look)
	_looks[actor] = names[0]
	return true


## Something without bones. Its surfaces bring their own materials.
func _add_work(actor: String, recipe: Dictionary, kind := "") -> bool:
	var names: Array[String] = []
	for i in int(recipe.count):
		var levels: int = figures.levels(actor, i)
		if levels == 0:
			return false
		var size: Vector2 = figures.extent(actor, i)
		names.append("%s#%d" % [actor, i])
		var far: PackedFloat32Array = recipe.far if not recipe.far.is_empty() else PackedFloat32Array([clampf(size.x * WORK_LEVELS[0], 30.0, 90.0), clampf(size.x * WORK_LEVELS[1], 90.0, 260.0)])
		if levels < 3:                                       # too small to be seen from far away
			far = far.slice(0, levels - 1)
			far.append(110.0 + size.x * 90.0)
		_options[names[-1]] = {"distances": far, "radius": maxf(size.x, size.y * 0.6), "height": size.y, "shadow": mini(1, levels - 1)}
		var marks: Dictionary = figures.marks(actor, i)
		var own: Dictionary = _options[names[-1]].duplicate()
		own.effects = Effects.of(actor, marks)
		if actor.begins_with("structures/") and not actor.contains("field") and not actor.contains("destruct"):
			own.spots = marks.get("spots", PackedVector3Array())
		_add_model(names[-1], actor, i, null, own)
	stage.add_look(actor, {"models": names, "scale": recipe.scale, "spread": recipe.spread, "free_turn": recipe.free_turn, "dust": _dust(actor, kind, "")})
	_looks[actor] = names[0]
	return true


## Ships throw up foam (-1), whatever has hooves or wheels dust.
static func _dust(actor: String, kind: String, skeleton: String) -> float:
	if kind.contains("ship") or kind.contains("/support_fisher") or actor.contains("warship") or actor.contains("trireme"):
		return -1.0
	if skeleton == "" or skeleton == "human":
		return 0.0
	return 1.7 if skeleton.contains("elephant") else 1.0


func _add_flying(actor: String) -> bool:
	var what := actor.get_file()
	if actor.begins_with("shot|"):
		if _projectiles.is_empty():
			_projectiles = JSON.parse_string(FileAccess.get_file_as_string("res://art/projectiles.json"))
		what = _projectiles.get(actor.trim_prefix("shot|"), "arrow")
	for word: String in FLYING:
		if what.contains(word):
			var piece: String = FLYING[word]
			if not stage.has_model(piece):
				var levels: Array[Mesh] = [figures.single(piece, 0), figures.single(piece, 1)]
				stage.add_model(piece, levels, _thing, {"distances": PackedFloat32Array([60.0]), "radius": 2.0, "height": 1.0})
				_meshes[piece] = levels[0]
			var heavy := piece.ends_with("boulder") or piece.ends_with("stone")
			stage.add_look(actor, {"models": [piece], "scale": 1.4, "spread": 1.0 if heavy else 2.0})
			if not stage.has_model("flying.trail"):
				_add_trail()
			return true
	return false


## The streak behind everything that flies.
func _add_trail() -> void:
	var points: PackedVector3Array = []
	var corners: PackedInt32Array = []
	for i in 7:
		points.append_array([Vector3(-1, i / 6.0, 0), Vector3(1, i / 6.0, 0)])
		if i > 0:
			corners.append_array([i * 2 - 2, i * 2 - 1, i * 2, i * 2, i * 2 - 1, i * 2 + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_INDEX] = corners
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.custom_aabb = AABB(Vector3(-1, -1, -1), Vector3(2, 3, 2))
	var material := ShaderMaterial.new()
	material.shader = preload("res://session/trail.gdshader")
	stage.add_model("flying.trail", [mesh] as Array[Mesh], material, {"distances": PackedFloat32Array([400.0]), "radius": 6.0, "height": 1.0})


func _add_placeholder(wish: Dictionary) -> void:
	var actor: String = wish.actor
	unfinished[actor] = wish.get("kind", "")
	var half: Vector2 = wish.get("half", Vector2(0.15, 0.6))
	var height: float = maxf(wish.get("height", 0.3), 0.3)
	var name := "placeholder %s %.1f" % [half, height]
	if not stage.has_model(name):
		var mesh: PrimitiveMesh
		if wish.get("moves", false):
			mesh = CapsuleMesh.new()
			mesh.radius = minf(half.x, 1.0) * 0.8
			mesh.height = maxf(height, mesh.radius * 2.1)
			mesh.radial_segments = 8
			mesh.rings = 2
		else:
			mesh = BoxMesh.new()
			mesh.size = Vector3(half.x * 2, height, half.y * 2)
		var stage_mesh := _raised(mesh, height / 2)
		stage.add_model(name, [stage_mesh] as Array[Mesh], _placeholder, {"radius": half.length() + height, "height": height})
		_meshes[name] = stage_mesh
	_looks[actor] = name
	stage.add_look(actor, {"models": [name]})


## Everything on the map that only decorates it. `step` is awaited now and then, because all of it has to be read first.
func decorate(objects: Dictionary, step := Callable()) -> void:
	var templates: PackedStringArray = objects.template
	var actors: PackedStringArray = []
	for template in templates:
		actors.append(template.trim_prefix("actor|").trim_suffix(".xml") if template.begins_with("actor|") else "")
	var begun := Time.get_ticks_msec()
	var asked := {"": true}
	for actor in actors:
		if asked.has(actor):
			continue
		asked[actor] = true
		if not stage.has_look(actor) and not (figures.knows(actor) and _add_figure(actor)) and actor.begins_with("particle/"):
			Effects.add_air(stage, actor)
		if step.is_valid() and Time.get_ticks_msec() - begun > 60:
			await step.call(asked.size() / float(actors.size() + 1))
			begun = Time.get_ticks_msec()
	for i in actors.size():
		if actors[i].begins_with(LABELS):
			_write_on_ground(actors[i].trim_prefix(LABELS), objects.position[i], objects.turn[i])
		elif actors[i] != "":
			stage.add_ornament(actors[i], objects.position[i], -objects.turn[i] - PI, objects.number[i])


## Names of regions that lie on the ground of campaign maps, 100 units wide as in the original.
func _write_on_ground(name: String, place: Vector3, turn: float) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var paper := SubViewport.new()
	paper.size = Vector2i(1024, 256)
	paper.transparent_bg = true
	paper.render_target_update_mode = SubViewport.UPDATE_ONCE
	var label := Label.new()
	label.text = name.get_slice("_", name.get_slice_count("_") - 1).to_upper()
	label.add_theme_font_override("font", Look.head)
	label.add_theme_font_size_override("font_size", 150)
	label.add_theme_color_override("font_color", Color(0.13, 0.07, 0.03, 0.9))
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.size = paper.size
	paper.add_child(label)
	stage.add_child(paper)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	if not is_instance_valid(paper):
		return
	var picture := paper.get_texture().get_image()
	paper.queue_free()
	picture.generate_mipmaps()
	var decal := Decal.new()
	decal.texture_albedo = ImageTexture.create_from_image(picture)
	decal.size = Vector3(100, 80, 25)
	decal.position = place
	decal.rotation.y = turn - PI / 4
	stage.add_child(decal)


## A copy of a building outside the stage, for previews.
func figure(actor: String, colour: Color) -> MultiMeshInstance3D:
	if not _looks.has(actor) and figures.knows(actor):
		_add_figure(actor)
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.use_custom_data = true
	var name: String = _looks.get(actor, "")
	many.mesh = _meshes.get(name)
	if name.contains("#"):
		# The finest shape follows as soon as it is ready.
		_previews.get_or_add(name, []).append(weakref(many))
		_order(name, 0)
	elif many.mesh == null:
		many.mesh = BoxMesh.new()
		many.mesh.size = Vector3(8, 6, 8)
	many.instance_count = 1
	many.set_instance_transform(0, Transform3D(Basis().scaled(Vector3.ONE * (float(figures.recipe(actor).scale) if figures.knows(actor) else 1.0)), Vector3.ZERO))
	many.set_instance_color(0, colour)
	many.set_instance_custom_data(0, Color(0.3, 1.0, 0.0, 0.0))
	var part := MultiMeshInstance3D.new()
	part.multimesh = many
	return part


func _raised(mesh: PrimitiveMesh, by: float) -> ArrayMesh:
	var arrays := mesh.get_mesh_arrays()
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in points.size():
		points[i].y += by
	arrays[Mesh.ARRAY_VERTEX] = points
	var raised := ArrayMesh.new()
	raised.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return raised
