extends Node
## Takes a picture of every kind of object from its own model and packs them for the interface:
## godot --path game res://tools/portraits.tscn -- --into=<pack> [--only=<expression>] [--folder=<also save pictures here>]
##
## The alpha of a picture says how much of the colour of the player goes there, so that everybody sees units in the own colour.

const SIDE := 160
const TWICE := 640
const AT_ONCE := 6
const ROOTS: PackedStringArray = ["units", "structures", "gaia", "campaigns", "skirmish"]

var figures := Figures.new()
var skins := {}
var clips := {}
var booths: Array[Dictionary] = []


func _ready() -> void:
	var options := {"into": "res://art/ui/portraits.pack", "only": ".", "folder": ""}
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=", true, 1)
		options[parts[0]] = parts[1]
	RenderingServer.global_shader_parameter_set("map_side", 4096.0)
	var white := Image.create(4, 4, false, Image.FORMAT_L8)
	white.fill(Color.WHITE)
	var seen := ImageTexture.create_from_image(white)
	for name: String in ["sight_now", "sight_before"]:
		RenderingServer.global_shader_parameter_set(name, seen)
	RenderingServer.global_shader_parameter_set("sight_mix", 1.0)
	skins = Content.open_all(figures, ShaderMaterial.new())
	for skeleton: String in skins:
		for clip: Dictionary in figures.clips(skeleton):
			clips[Content.clip_name(skeleton, clip.name)] = clip
	for i in AT_ONCE:
		booths.append(_booth())

	var data := ProjectSettings.globalize_path("res://").path_join("../data")
	var wanted := RegEx.create_from_string(options.only)
	var jobs := {}
	for root in ROOTS:
		for name in _templates(data.path_join("simulation/templates"), root):
			if wanted.search(name) == null:
				continue
			var facts: Dictionary = Lexicon.kind(name, "athen")
			var actor: String = facts.get("actor", "")
			# People of both sexes get a picture each, and one as a couple for the kind.
			for one: String in [actor, actor.replace("{phenotype}", "female"), actor.replace("{phenotype}", "male")]:
				if one != "" and figures.knows(one.replace("{phenotype}", "female")) and not jobs.has(one):
					jobs[one] = facts.get("classes", PackedStringArray())
	print("PORTRAITS ", jobs.size())
	var table := {}
	var blob := PackedByteArray()
	if options.has("add"):
		# Keep the pictures that are not taken again.
		var old := FileAccess.open(options.into, FileAccess.READ)
		old.seek(8)
		var length := old.get_64()
		table = JSON.parse_string(old.get_buffer(length).get_string_from_utf8())
		blob = old.get_buffer(old.get_length() - old.get_position())
		old.close()
	var names := jobs.keys()
	for first in range(0, names.size(), AT_ONCE):
		var list := names.slice(first, first + AT_ONCE)
		for i in list.size():
			_place(booths[i], list[i], jobs[list[i]])
		await _fit(list.size())
		var rounds: Array = []
		for colour: Color in [Color.BLACK, Color.WHITE]:
			for i in list.size():
				_dye(booths[i], colour)
			# The first pictures of a new model may still lack something.
			for wait in 3:
				await RenderingServer.frame_post_draw
			var taken: Array[Image] = []
			for i in list.size():
				taken.append(booths[i].view.get_texture().get_image())
			rounds.append(taken)
		for i in list.size():
			var picture := _merge(rounds[0][i], rounds[1][i])
			var bytes := picture.save_webp_to_buffer(true, 0.9)
			table[list[i]] = [blob.size(), bytes.size()]
			blob.append_array(bytes)
			if options.folder != "":
				picture.save_png(options.folder.path_join(str(list[i]).replace("/", "_") + ".png"))
	var file := FileAccess.open(options.into, FileAccess.WRITE)
	var head := JSON.stringify(table).to_utf8_buffer()
	file.store_buffer("ZAPICTS1".to_ascii_buffer())
	file.store_64(head.size())
	file.store_buffer(head)
	file.store_buffer(blob)
	file.close()
	print("DONE ", table.size(), " pictures, ", blob.size() / 1024, " KB")
	get_tree().quit()


func _templates(folder: String, under: String) -> PackedStringArray:
	var found: PackedStringArray = []
	for name in DirAccess.get_files_at(folder.path_join(under)):
		if name.ends_with(".xml"):
			found.append(under.path_join(name.trim_suffix(".xml")))
	for name in DirAccess.get_directories_at(folder.path_join(under)):
		found.append_array(_templates(folder, under.path_join(name)))
	return found


## A little studio with its own light and background.
func _booth() -> Dictionary:
	var view := SubViewport.new()
	view.size = Vector2i(TWICE, TWICE)
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	var sun := DirectionalLight3D.new()
	view.add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, Vector3(-0.62, -0.62, -0.55))
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.shadow_blur = 1.0
	var rim := DirectionalLight3D.new()
	view.add_child(rim)
	rim.look_at_from_position(Vector3.ZERO, Vector3(0.75, -0.3, 0.6))
	rim.light_color = Color(0.75, 0.86, 1.0)
	rim.light_energy = 0.8
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.5, 0.45, 0.38, 0.0)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.82, 0.86, 0.95)
	environment.ambient_light_energy = 0.62
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var world := WorldEnvironment.new()
	world.environment = environment
	view.add_child(world)
	var camera := Camera3D.new()
	view.add_child(camera)
	camera.make_current()
	var back := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	back.mesh = quad
	back.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = "shader_type spatial;\nrender_mode unshaded;\nuniform vec3 inner : source_color;\nuniform vec3 outer : source_color;\nvoid fragment() {\n\tfloat d = length((UV - vec2(0.42, 0.36)) * vec2(1.0, 1.05));\n\tALBEDO = mix(inner, outer, smoothstep(0.05, 0.82, d));\n}\n"
	back.material_override = paint
	camera.add_child(back)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(4000, 4000)
	ground.mesh = plane
	var soil := ShaderMaterial.new()
	soil.shader = Shader.new()
	soil.shader.code = """shader_type spatial;
uniform vec3 soil : source_color;
uniform float far = 20.0;
varying vec3 place;
float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float cloud(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y);
}
void vertex() { place = VERTEX; }
void fragment() {
	float n = cloud(place.xz * 0.35) * 0.6 + cloud(place.xz * 1.3) * 0.4;
	ALBEDO = soil * (0.75 + 0.5 * n);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = 1.0 - smoothstep(0.55, 1.0, length(place.xz) / far);
}
"""
	ground.material_override = soil
	view.add_child(ground)
	var part := MultiMeshInstance3D.new()
	part.custom_aabb = AABB(Vector3(-200, -50, -200), Vector3(400, 200, 400))
	view.add_child(part)
	var second := MultiMeshInstance3D.new()
	second.custom_aabb = part.custom_aabb
	view.add_child(second)
	return {"second": second, "view": view, "camera": camera, "back": back, "paint": paint, "ground": ground, "soil": soil, "part": part, "sun": sun, "loose": false, "land": true}


func _place(booth: Dictionary, both: String, classes: PackedStringArray) -> void:
	# Who can be a man or a woman is shown as a couple.
	var couple := "{phenotype}" in both
	booth.second.multimesh = null
	if couple:
		_put(booth.second, both.format({"phenotype": "male"}), Vector3(0.62, 0, -0.75))
	var actor := both.format({"phenotype": "female"})
	_put(booth.part, actor, Vector3(-0.72, 0, 0.35) if couple else Vector3.ZERO)
	var recipe: Dictionary = figures.recipe(actor)
	var levels: Array[Mesh] = figures.compose(actor, 0)
	_frame_for(booth, actor, recipe, levels, classes, couple)


func _put(part: MultiMeshInstance3D, actor: String, at: Vector3) -> void:
	var recipe: Dictionary = figures.recipe(actor)
	var works: bool = recipe.skeleton == ""
	var levels: Array[Mesh] = figures.compose(actor, 0)
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.use_custom_data = true
	many.mesh = levels[0]
	many.instance_count = 1
	many.set_instance_transform(0, Transform3D(Basis().scaled(Vector3.ONE * float(recipe.scale)), at))
	var stance: Dictionary = {} if works else figures.stance(recipe.stance)
	if works:
		many.set_instance_custom_data(0, Color(0.3, 1.0, 0.0, 0.0))
	else:
		var clip: Dictionary = clips[stance.clips.idle[0]]
		many.set_instance_custom_data(0, Color(clip.row + 2.0, 0, 0, int(stance.parts) | int(stance.get("act_parts", {}).get("idle", 3))))
	part.multimesh = many
	part.material_override = null if works else skins[recipe.skeleton]


func _frame_for(booth: Dictionary, actor: String, recipe: Dictionary, levels: Array[Mesh], classes: PackedStringArray, couple: bool) -> void:
	var works: bool = recipe.skeleton == ""
	var points := _points(levels[0], float(recipe.scale))
	var box := _bounds(points)
	var middle := box.get_center()
	booth.land = true
	booth.ground.visible = true
	var yaw := 0.6
	var pitch := 0.42
	var room := 0.0
	var back := [Color(0.80, 0.70, 0.54), Color(0.30, 0.22, 0.16)]
	var soil := Color(0.34, 0.27, 0.17)
	var human: bool = recipe.skeleton == "human"
	if human and not "Cavalry" in classes and not "Chariot" in classes and box.size.y < 7.0:
		middle = Vector3(0, 2.92 * float(recipe.scale), 0)
		yaw = 0.42
		pitch = 0.06
		room = (3.05 if couple else 2.4) * float(recipe.scale)
		if couple:
			middle += Vector3(-0.05, -0.12, 0)
	elif "Cavalry" in classes and not "Chariot" in classes and not "Elephant" in classes and box.size.y < 9.5:
		middle = Vector3(0.1, 3.35 if recipe.skeleton == "horse" else 4.2, 0.75)
		yaw = 0.7
		pitch = 0.08
		room = 3.7
	elif "Ship" in classes or "FishingBoat" in classes:
		back = [Color(0.80, 0.84, 0.82), Color(0.30, 0.42, 0.50)]
		soil = Color(0.09, 0.27, 0.34)
		yaw = 0.95
		pitch = 0.32
	elif actor.contains("whale") or actor.contains("shark") or actor.contains("fish") or actor.contains("dolphin"):
		back = [Color(0.30, 0.58, 0.64), Color(0.05, 0.18, 0.27)]
		yaw = 1.0
		pitch = 0.3
		booth.land = false
	elif "Structure" in classes or actor.begins_with("structures") and not "Siege" in classes:
		back = [Color(0.80, 0.84, 0.82), Color(0.36, 0.45, 0.50)]
		soil = Color(0.36, 0.37, 0.18)
		pitch = 0.52
		if actor.contains("dock") or actor.contains("shipyard") or actor.contains("lighthouse"):
			soil = Color(0.09, 0.27, 0.34)
	elif "Animal" in classes or actor.begins_with("fauna"):
		back = [Color(0.78, 0.80, 0.62), Color(0.26, 0.31, 0.19)]
		soil = Color(0.32, 0.35, 0.16)
		yaw = 0.8
		pitch = 0.16
	elif works:
		back = [Color(0.78, 0.80, 0.66), Color(0.28, 0.32, 0.22)]
		soil = Color(0.33, 0.34, 0.17)
	if room == 0.0:
		var frame := _frame(points, yaw, pitch)
		middle = frame.middle
		room = frame.room * 1.8
		booth.loose = true
	booth.paint.set_shader_parameter("inner", back[0])
	booth.paint.set_shader_parameter("outer", back[1])
	booth.soil.set_shader_parameter("soil", soil)
	_aim(booth, middle, yaw, pitch, room)


func _aim(booth: Dictionary, middle: Vector3, yaw: float, pitch: float, room: float) -> void:
	booth.merge({"middle": middle, "yaw": yaw, "pitch": pitch, "room": room}, true)
	var camera: Camera3D = booth.camera
	camera.fov = 24.0
	var away := room * 0.5 / tan(deg_to_rad(12.0))
	camera.position = middle + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * away
	camera.look_at(middle)
	camera.near = away * 0.1
	camera.far = away * 40.0
	booth.back.position = Vector3(0, 0, -away * 30.0)
	booth.back.scale = Vector3.ONE * away * 30.0 * tan(deg_to_rad(12.0)) * 2.05
	booth.soil.set_shader_parameter("far", room * 0.95)
	booth.sun.directional_shadow_max_distance = away * 2.0


## Look once from far away without a background, then come so close that everything just fits.
func _fit(count: int) -> void:
	for i in count:
		if booths[i].loose:
			booths[i].back.visible = false
			booths[i].ground.visible = false
			booths[i].view.transparent_bg = true
			booths[i].view.size = Vector2i(160, 160)
	for wait in 3:
		await RenderingServer.frame_post_draw
	for i in count:
		var booth: Dictionary = booths[i]
		if not booth.loose:
			continue
		var used: Rect2i = booth.view.get_texture().get_image().get_used_rect()
		booth.back.visible = true
		booth.ground.visible = booth.land
		booth.view.transparent_bg = false
		booth.view.size = Vector2i(TWICE, TWICE)
		booth.loose = false
		if used.size.x == 0:
			continue
		var basis: Basis = booth.camera.global_basis
		var off := (Vector2(used.get_center()) - Vector2(80, 80)) / 160.0 * float(booth.room)
		_aim(booth, booth.middle + basis.x * off.x - basis.y * off.y, booth.yaw, booth.pitch, booth.room * maxi(used.size.x, used.size.y) / 160.0 * 1.1)


func _points(mesh: Mesh, scale: float) -> PackedVector3Array:
	var some := PackedVector3Array()
	for i in mesh.get_surface_count():
		var points: PackedVector3Array = mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
		for j in range(0, points.size(), maxi(1, points.size() / 6000)):
			# What is below the ground does not count.
			some.append(Vector3(points[j].x, maxf(points[j].y, 0.0), points[j].z) * scale)
	return some


func _bounds(points: PackedVector3Array) -> AABB:
	var box := AABB(points[0], Vector3.ZERO)
	for point in points:
		box = box.expand(point)
	return box


## Middle and size of what is seen from this direction.
func _frame(points: PackedVector3Array, yaw: float, pitch: float) -> Dictionary:
	var turn := Basis.from_euler(Vector3(-pitch, yaw, 0))
	var back := turn.inverse()
	var low := Vector3.INF
	var high := -Vector3.INF
	for point in points:
		var seen := back * point
		low = low.min(seen)
		high = high.max(seen)
	return {"middle": turn * ((low + high) * 0.5), "room": maxf(high.x - low.x, high.y - low.y)}


func _dye(booth: Dictionary, colour: Color) -> void:
	booth.part.multimesh.set_instance_color(0, colour)
	if booth.second.multimesh:
		booth.second.multimesh.set_instance_color(0, colour)


## Picture without the colour of the player; how much of it belongs where goes into alpha.
func _merge(dark: Image, bright: Image) -> Image:
	for picture: Image in [dark, bright]:
		picture.convert(Image.FORMAT_RGBA8)
		picture.resize(SIDE, SIDE, Image.INTERPOLATE_LANCZOS)
	var a := dark.get_data()
	var b := bright.get_data()
	for i in range(0, a.size(), 4):
		var share := maxi(b[i] - a[i], maxi(b[i + 1] - a[i + 1], b[i + 2] - a[i + 2]))
		a[i + 3] = 255 - clampi(share, 0, 247)
	return Image.create_from_data(SIDE, SIDE, false, Image.FORMAT_RGBA8, a)
