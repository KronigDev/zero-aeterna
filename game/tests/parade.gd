extends Node3D
## Shows units side by side: godot --path game res://tests/parade.tscn -- --units=<expression> --pictures=<folder>
## [--level=0] [--clip=<name>] [--at=<share>] [--wide=<how many in a row>] [--close=1] [--from=<angle>] [--gap=2.9] [--row=5] [--high=1.9]


func _ready() -> void:
	var options := {"units": "athenians/infantry", "level": "0", "clip": "", "at": "0", "wide": "12", "close": "1", "from": "0", "looks": "1", "gap": "2.9", "row": "5.0", "high": "1.9", "pictures": ""}
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=", true, 1)
		options[parts[0]] = parts[1]
	RenderingServer.global_shader_parameter_set("map_side", 4096.0)
	var white := Image.create(4, 4, false, Image.FORMAT_L8)
	white.fill(Color.WHITE)
	var seen := ImageTexture.create_from_image(white)
	RenderingServer.global_shader_parameter_set("sight_now", seen)
	RenderingServer.global_shader_parameter_set("sight_before", seen)
	RenderingServer.global_shader_parameter_set("sight_mix", 1.0)
	World.add_light(self, Vector3(-0.55, -0.75, -0.6), Color(1.0, 0.95, 0.86))
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(400, 400)
	ground.mesh = plane
	var soil := StandardMaterial3D.new()
	soil.albedo_color = Color(0.36, 0.35, 0.24)
	ground.material_override = soil
	add_child(ground)
	var figures := Figures.new()
	var skins := Content.open_all(figures, ShaderMaterial.new())
	var clips := {}
	for skeleton: String in skins:
		for clip: Dictionary in figures.clips(skeleton):
			clips[Content.clip_name(skeleton, clip.name)] = clip
	var wanted := RegEx.create_from_string(options.units)
	var number := 0
	var wide := int(options.wide)
	var names: PackedStringArray = []
	var colours: Array[Color] = [Color(0.18, 0.18, 0.78), Color(0.72, 0.1, 0.08), Color(0.2, 0.5, 0.12), Color(0.9, 0.72, 0.1)]
	for actor in figures.actors():
		if wanted.search(actor) == null:
			continue
		var recipe: Dictionary = figures.recipe(actor)
		var works: bool = recipe.skeleton == ""
		var stance: Dictionary = {"clips": {"idle": [""]}, "parts": 0} if works else figures.stance(recipe.stance)
		for look in mini(int(recipe.count), int(options.looks)):
			var levels: Array[Mesh] = figures.compose(actor, look)
			if levels.is_empty():
				print("EMPTY ", actor)
				continue
			var act: String = options.clip if options.clip != "" else "idle"
			var clip: Dictionary = {} if works else clips[act] if clips.has(act) else clips[stance.clips.get(act, stance.clips.idle)[0]]
			var parts: int = int(options.get("flags", "0")) if works else int(stance.parts) | int(stance.get("act_parts", {}).get(act, 3))
			var many := MultiMesh.new()
			many.transform_format = MultiMesh.TRANSFORM_3D
			many.use_colors = true
			many.use_custom_data = true
			many.mesh = levels[int(options.level)]
			many.instance_count = 1
			var place := Vector3((number % wide - (wide - 1) * 0.5) * float(options.gap), 0, (number / wide) * float(options.row))
			many.set_instance_transform(0, Transform3D(Basis(Vector3.UP, deg_to_rad(float(options.from))).scaled(Vector3.ONE * float(recipe.scale)), place))
			many.set_instance_color(0, colours[(number / wide) % 4].srgb_to_linear() if look == 0 else colours[look % 4].srgb_to_linear())
			many.set_instance_custom_data(0, Color(0.5, float(options.get("health", "1")), float(options.at), parts) if works else Color(clip.row + float(options.at) * clip.frames, 0, 0, parts))
			var node := MultiMeshInstance3D.new()
			node.multimesh = many
			if not works:
				node.material_override = skins[recipe.skeleton]
			node.custom_aabb = AABB(Vector3(-200, -5, -200), Vector3(400, 20, 400))
			add_child(node)
			number += 1
		names.append(actor.trim_prefix("units/"))
	print("PARADE ", number, " ", ", ".join(names))
	for problem in figures.problems:
		print("PROBLEM ", problem)
	var camera := Camera3D.new()
	camera.fov = 28.0
	add_child(camera)
	var rows := ceili(number / float(wide))
	var middle := Vector3(0, float(options.high), (rows - 1) * float(options.row) * 0.5)
	var away := maxf(wide * float(options.gap) * 1.25, rows * float(options.row) * 1.3) / float(options.close)
	camera.position = middle + Vector3(0, 0.45, 1.0).normalized() * away
	camera.look_at(middle)
	camera.make_current()
	await get_tree().create_timer(1.2).timeout
	if options.pictures != "":
		get_viewport().get_texture().get_image().save_png(options.pictures)
	get_tree().quit()
