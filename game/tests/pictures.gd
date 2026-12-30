extends Node
## Takes pictures of a running match and plays with mouse and keyboard, for tests.
## --do=<steps separated by ;>: key:Ctrl+B, type:text, move:x,y, click:x,y[,right][,Shift], drag:x1,y1,x2,y2[,right], wheel:x,y,steps, wait:seconds, shot:name,
## select:classes, open:window, send:order as JSON, look:x,z,zoom,tilt,turn, at:classes (mouse over the first own one), print:expression. The mouse uses pixels of the window.

var session: Session:
	get:
		return main.session
var main: Main
var folder := ""
var _mouse := Vector2.ZERO


func run(for_main: Main) -> void:
	main = for_main
	folder = main.options.get("pictures", "")
	var options: Dictionary = main.options
	if session:
		session.camera.edge_scrolling = false
		_switch_off(options.get("off", "").split(",", false))
	if main.hud and not options.has("do") and not options.has("hud"):
		main.hud.visible = false
	if options.has("speed"):
		session.game.set_speed(float(options.speed))
	if options.has("wait"):
		await get_tree().create_timer(float(options.wait)).timeout
	if options.has("do"):
		await _do(options["do"].split(";", false))
	if options.has("view"):
		await _take_pictures(options.view)
	get_tree().quit()


## Turn off single effects to measure what they cost.
func _switch_off(effects: PackedStringArray) -> void:
	var environment: Environment = (session.world.find_children("*", "WorldEnvironment", true, false)[0] as WorldEnvironment).environment
	if "fog" in effects:
		session.lift_fog()
	if "glow" in effects:
		environment.glow_enabled = false
	if "adjust" in effects:
		environment.adjustment_enabled = false
	if "shadow" in effects:
		(session.world.get_node("Sun") as DirectionalLight3D).shadow_enabled = false
	if "ground" in effects:
		for piece: MeshInstance3D in session.world.find_children("*", "MeshInstance3D", false, false):
			if piece.mesh is ArrayMesh:
				piece.material_override = StandardMaterial3D.new()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(folder.path_join(name + ".png"))


func _do(steps: PackedStringArray) -> void:
	for step in steps:
		var parts := step.split(":", true, 1)
		var words := parts[1] if parts.size() > 1 else ""
		var list := words.split(",", false)
		match parts[0]:
			"wait":
				await get_tree().create_timer(float(words)).timeout
			"lobby":                                         # lobby:<name>/<part>, see lobby.gd
				await load("res://tests/lobby.gd").new().run(main, words)
			"shot":
				await _shot(words)
			"key":
				await _key(words)
			"hold", "release":
				for name in words.split("+"):
					var held := InputEventKey.new()
					held.keycode = {"Alt": KEY_ALT, "Shift": KEY_SHIFT, "Ctrl": KEY_CTRL}.get(name, OS.find_keycode_from_string(name))
					held.physical_keycode = held.keycode
					held.pressed = parts[0] == "hold"
					Input.parse_input_event(held)
			"type":
				for letter in words:
					for down: bool in [true, false]:
						var event := InputEventKey.new()
						event.unicode = letter.unicode_at(0)
						event.pressed = down
						Input.parse_input_event(event)
			"move":
				_move(Vector2(float(list[0]), float(list[1])))
			"at":
				_move(session.camera.unproject_position(session.stage.place_of(session.game.own(words, false)[0])) * get_window().content_scale_factor)
			"click":
				await _click(Vector2(float(list[0]), float(list[1])), MOUSE_BUTTON_RIGHT if "right" in list else MOUSE_BUTTON_LEFT, "Shift" in list, "Ctrl" in list)
			"here":
				await _click(_mouse, MOUSE_BUTTON_RIGHT if "right" in list else MOUSE_BUTTON_LEFT, "Shift" in list, "Ctrl" in list)
			"drag":
				var button := MOUSE_BUTTON_RIGHT if "right" in list else MOUSE_BUTTON_LEFT
				var from := Vector2(float(list[0]), float(list[1]))
				var to := Vector2(float(list[2]), float(list[3]))
				_move(from)
				_button(from, button, true)
				for i in 10:
					await get_tree().process_frame
					_move(from.lerp(to, (i + 1) / 10.0))
				_button(to, button, false)
			"wheel":
				_move(Vector2(float(list[0]), float(list[1])))
				for i in absi(int(list[2])):
					_button(_mouse, MOUSE_BUTTON_WHEEL_UP if int(list[2]) > 0 else MOUSE_BUTTON_WHEEL_DOWN, true)
					await get_tree().process_frame
			"select":
				session._select(session.game.own(words, false))
			"first":
				session._select(session.game.own(words, false).slice(0, 1))
			"open":
				(main.hud.windows if main.hud else main.menu.windows).toggle(words)
			"hear":                                          # hear:<name>,<seconds>: record what is played
				var told := words.split(",")
				var recorder := AudioEffectRecord.new()
				AudioServer.add_bus_effect(0, recorder)
				recorder.set_recording_active(true)
				await get_tree().create_timer(float(told[1])).timeout
				recorder.get_recording().save_to_wav(main.options.pictures.path_join(told[0] + ".wav"))
				AudioServer.remove_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1)
			"fps":                                           # fps:<seconds>: how many pictures per second there are, and the slowest
				DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
				for i in 10:
					await get_tree().process_frame
				var begun := Time.get_ticks_usec()
				var last := begun
				var times: PackedFloat32Array = []
				var view := get_viewport().get_viewport_rid()
				RenderingServer.viewport_set_measure_render_time(view, true)
				Spent.begin()
				var shares := {"scripts": 0.0, "drawing": 0.0, "graphics card": 0.0}
				while Time.get_ticks_usec() - begun < float(words) * 1e6:
					await get_tree().process_frame
					times.append((Time.get_ticks_usec() - last) / 1000.0)
					last = Time.get_ticks_usec()
					shares["scripts"] += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
					shares["drawing"] += RenderingServer.viewport_get_measured_render_time_cpu(view) + RenderingServer.get_frame_setup_time_cpu()
					shares["graphics card"] += RenderingServer.viewport_get_measured_render_time_gpu(view)
				print("COURSE ", " ".join(Array(times.slice(0, 60)).map(func(t: float) -> String: return "%.0f" % t)))
				for part: String in shares:
					print("PART %s %.1f ms" % [part, shares[part] / times.size()])
				for line in Spent.report(times.size()):
					print("SPENT ", line)
				print("LOAD %d draw calls, %.1f million corners, %d MB of video memory, %d MB of them pictures, %d MB shapes" % [Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) * 3 / 1e6, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576, Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576])
				times.sort()
				print("FPS %.0f, slowest hundredth %.1f ms, slowest %.1f ms" % [times.size() * 1e6 / (last - begun), times[times.size() * 99 / 100], times[-1]])
			"set":
				# A setting, only for this run: set:map_size,1.3
				var pair := words.split(",", true, 1)
				Settings.put(pair[0], JSON.parse_string(pair[1]))
				Display.apply(main)
				if session:
					session.use_settings()
			"send":
				session.game.order(words)
			"look":
				var v := words.split_floats(",")
				(main.editor.camera if main.editor else session.camera).jump(v[0], -v[1], v[2], deg_to_rad(v[3]), deg_to_rad(v[4]))
			"see":                                           # see:<kind>,<distance>,<tilt>,<turn>[,<east>,<north>[,<which>]]: look at the first object of a kind
				var those: PackedInt32Array = session.stage.find(list[0], -1, false)
				var which := int(list[6]) if list.size() > 6 else 0
				if those.size() <= which:
					printerr("NOTHING TO SEE: ", list[0])
				else:
					var there: Vector3 = session.stage.place_of(those[which])
					var aside := Vector2(float(list[4]), float(list[5])) if list.size() > 5 else Vector2.ZERO
					session.camera.jump(there.x + aside.x, there.z - aside.y, float(list[1]), deg_to_rad(float(list[2])), deg_to_rad(float(list[3])))
			"order":                                         # order:<kind>,<duty>,<kind of the target>: all own ones of a kind do something with the nearest target
				var workers: PackedInt32Array = session.stage.find(list[0], int(main.options.get("player", "1")), false)
				var goals := Array(session.stage.find(list[2], -1, false))
				if workers.is_empty() or goals.is_empty():
					printerr("NOTHING TO SEE: ", words)
				for worker in workers:
					var from: Vector3 = session.stage.place_of(worker)
					goals.sort_custom(func(a: int, b: int) -> bool: return from.distance_to(session.stage.place_of(a)) < from.distance_to(session.stage.place_of(b)))
					var duty := {list[1]: {"target": goals[0], "capture": false} if list[1] == "Attack" else goals[0]}
					session.game.order(JSON.stringify({"Units": {"ids": [worker], "duty": duty, "queued": false, "front": false, "formation": null}}))
			"march":                                         # march:<kind>,<east>,<north>[,<formation>]: all own ones of a kind walk that far
				var walkers: PackedInt32Array = session.stage.find(list[0], int(main.options.get("player", "1")), false)
				if walkers.is_empty():
					printerr("Nobody is called ", list[0])
				var middle := Vector3.ZERO
				for walker in walkers:
					middle += session.stage.place_of(walker) / walkers.size()
				session.game.order(JSON.stringify({"Units": {"ids": Array(walkers), "duty": {"Walk": [middle.x + float(list[1]), -middle.z + float(list[2])]}, "queued": false, "front": false, "formation": "special/formations/" + list[3] if list.size() > 3 else "special/formations/null"}}))
			"bare":                                          # bare: nothing but the world
				main.hud.visible = words == "0"
				_move(Vector2(3, 400))
				session.lines.visible = words == "0"
				session.marks.visible = words == "0"
				session.camera.closest = 50.0 if words == "0" else 8.0
				session.camera.unbound = words == "1"
				session.stage.bar_mode = 1 if words == "0" else 0
			"print":
				var expression := Expression.new()
				expression.parse(words, ["session", "hud", "main", "camera", "editor"])
				print("PRINT ", words, " = ", expression.execute([session, main.hud, main, session.camera if session else null, main.editor], self))
			_:
				printerr("Unknown step ", step)
		await get_tree().process_frame
		await get_tree().process_frame


func _move(to: Vector2) -> void:
	var event := InputEventMouseMotion.new()
	event.position = to
	event.global_position = to
	event.relative = to - _mouse
	_mouse = to
	Input.warp_mouse(to / get_window().content_scale_factor)
	Input.parse_input_event(event)


func _button(at: Vector2, button: MouseButton, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.position = at
	event.global_position = at
	event.button_index = button
	event.pressed = down
	event.shift_pressed = Input.is_key_pressed(KEY_SHIFT)
	event.ctrl_pressed = Input.is_key_pressed(KEY_CTRL)
	Input.parse_input_event(event)


func _click(at: Vector2, button: MouseButton, shift: bool, ctrl: bool) -> void:
	_move(at)
	for pair: Array in [[shift, KEY_SHIFT], [ctrl, KEY_CTRL]]:
		if pair[0]:
			_press(pair[1], true)
	await get_tree().process_frame
	_button(at, button, true)
	await get_tree().process_frame
	await get_tree().process_frame
	_button(at, button, false)
	await get_tree().process_frame
	for pair: Array in [[shift, KEY_SHIFT], [ctrl, KEY_CTRL]]:
		if pair[0]:
			_press(pair[1], false)


func _press(key: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = down
	event.shift_pressed = Input.is_key_pressed(KEY_SHIFT)
	event.ctrl_pressed = Input.is_key_pressed(KEY_CTRL)
	event.alt_pressed = Input.is_key_pressed(KEY_ALT)
	Input.parse_input_event(event)


func _key(words: String) -> void:
	var codes: Array[Key] = []
	for name in words.split("+"):
		codes.append(OS.find_keycode_from_string(name))
	for code in codes:
		_press(code, true)
		await get_tree().process_frame
	codes.reverse()
	for code in codes:
		_press(code, false)
	await get_tree().process_frame


func _take_pictures(views: String) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var camera := session.camera
	camera.set_process(false)
	camera.set_process_unhandled_input(false)
	var number := 0
	for view in views.split(";", false):
		if view == "home":
			await get_tree().create_timer(1.0).timeout
			print("TIMING ", session.game.timing())
			print("PLAYER ", session.game.viewer(), " own ", session.game.own("", false).size(), " drawn ", session.stage.draw(camera))
			print("UNFINISHED ", session.content.unfinished.size())
			await _shot("view_%d" % number)
			number += 1
			continue
		var v := view.split_floats(",")
		camera.jump(v[0], -v[1], v[2], deg_to_rad(v[3]), deg_to_rad(v[4]))
		await get_tree().create_timer(1.5).timeout
		var frames: Array[float] = []
		var last := Time.get_ticks_usec()
		var end := last + 2_500_000
		while last < end:
			await get_tree().process_frame
			var now := Time.get_ticks_usec()
			frames.append((now - last) / 1000.0)
			last = now
		frames.sort()
		var total: float = frames.reduce(func(a: float, b: float) -> float: return a + b, 0.0)
		print("VIEW %d: %.0f fps, mean %.2f ms, worst 1%% %.2f ms, %d draw calls, %d MB video memory" % [number, frames.size() * 1000.0 / total, total / frames.size(), frames[int(frames.size() * 0.99)], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576])
		if folder != "":
			await _shot("view_%d" % number)
		number += 1


## For expressions of the step "print", which cannot reach classes of the engine.
func image(path: String) -> Image:
	return Image.load_from_file(path)
