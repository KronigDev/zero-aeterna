extends Node
## Pictures of single pieces without a background: godot --path game res://tools/pieces.tscn -- --into=<folder> --pieces=<name>:<piece or actor>[:turn[:tilt]],...


func _ready() -> void:
	var options := {"into": "", "pieces": "", "side": "96"}
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=", true, 1)
		options[parts[0]] = parts[1]
	RenderingServer.global_shader_parameter_set("map_side", 4096.0)
	var white := Image.create(4, 4, false, Image.FORMAT_L8)
	white.fill(Color.WHITE)
	var seen := ImageTexture.create_from_image(white)
	for name: String in ["sight_now", "sight_before"]:
		RenderingServer.global_shader_parameter_set(name, seen)
	var figures := Figures.new()
	var thing := ShaderMaterial.new()
	Content.open_all(figures, thing)
	var view := SubViewport.new()
	view.size = Vector2i(512, 512)
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	for light: Array in [[Vector3(-0.6, -0.75, -0.6), 2.1, Color(1, 0.95, 0.86)], [Vector3(0.8, -0.2, 0.5), 1.0, Color(0.75, 0.86, 1.0)]]:
		var lamp := DirectionalLight3D.new()
		view.add_child(lamp)
		lamp.look_at_from_position(Vector3.ZERO, light[0])
		lamp.light_energy = light[1]
		lamp.light_color = light[2]
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0, 0, 0, 0)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.95, 0.92, 0.9)
	environment.ambient_light_energy = 0.8
	var world := WorldEnvironment.new()
	world.environment = environment
	view.add_child(world)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	view.add_child(camera)
	camera.make_current()
	var part := MultiMeshInstance3D.new()
	part.custom_aabb = AABB(Vector3(-200, -50, -200), Vector3(400, 200, 400))
	view.add_child(part)
	for entry: String in options.pieces.split(",", false):
		var words := entry.split(":")
		var mesh: Mesh
		if figures.knows(words[1]):
			mesh = figures.compose(words[1], 0)[0]
			part.material_override = null
		else:
			mesh = figures.single(words[1], 0)
			part.material_override = thing
		if mesh == null:
			print("MISSING ", words[1])
			continue
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.use_colors = true
		many.use_custom_data = true
		many.mesh = mesh
		many.instance_count = 1
		many.set_instance_transform(0, Transform3D.IDENTITY)
		many.set_instance_color(0, Color(0.02, 0.12, 0.5))
		many.set_instance_custom_data(0, Color(0.3, 1, 0, 0))
		part.multimesh = many
		var box := mesh.get_aabb()
		var middle := box.get_center()
		var yaw := deg_to_rad(float(words[2]) if words.size() > 2 else 35.0)
		var tilt := deg_to_rad(float(words[3]) if words.size() > 3 else 28.0)
		var size := box.size.length() * 1.5
		var used := Rect2i()
		for attempt in 2:
			camera.size = size
			camera.position = middle + Vector3(sin(yaw) * cos(tilt), sin(tilt), cos(yaw) * cos(tilt)) * 60.0
			camera.look_at(middle)
			for wait in 3:
				await RenderingServer.frame_post_draw
			var picture := view.get_texture().get_image()
			used = picture.get_used_rect()
			if attempt == 0 and used.size.x > 0:
				var off := (Vector2(used.get_center()) - Vector2(256, 256)) / 512.0 * size
				middle += camera.global_basis.x * off.x - camera.global_basis.y * off.y
				size *= maxi(used.size.x, used.size.y) / 512.0 * 1.04
			elif attempt == 1:
				picture.convert(Image.FORMAT_RGBA8)
				picture.resize(int(options.side), int(options.side), Image.INTERPOLATE_LANCZOS)
				picture.save_png(options.into.path_join(words[0] + ".png"))
	get_tree().quit()
