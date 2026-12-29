class_name Developer
extends PanelContainer
## Looks behind the scenes: what the simulation works with, where the time goes, and ways to interfere with a match.
## Interfering is only possible where cheats are allowed.

const WIDE := 372.0
const SHADER := preload("res://session/inspect.gdshader")
const USES := ["default", "large", "ship", "ship_small", "land", "shore", "terrain"]
const LAYERS := {"obstructions": [Color("ffb000"), Color("40e0ff")], "ways": [Color("ffffff"), Color("ff50d0")], "ranges": [Color("80ff80"), Color("ff4030")], "boxes": [Color("ffff60"), Color.WHITE]}
const DRAWN := [["normal", Viewport.DEBUG_DRAW_DISABLED], ["unshaded", Viewport.DEBUG_DRAW_UNSHADED], ["light", Viewport.DEBUG_DRAW_LIGHTING], ["overdraw", Viewport.DEBUG_DRAW_OVERDRAW], ["wires", Viewport.DEBUG_DRAW_WIREFRAME], ["corners", Viewport.DEBUG_DRAW_SSAO], ["shadows", Viewport.DEBUG_DRAW_DIRECTIONAL_SHADOW_ATLAS]]
const PICTURES := 120

var _hud: Hud
var _rows := VBoxContainer.new()
var _may_cheat := false
## Names of what is drawn into the world, with their nodes.
var _layers := {}
var _cells: MeshInstance3D
var _usage := OptionButton.new()
var _areas: CheckBox
var _state := RichTextLabel.new()
var _graph := Control.new()
var _figures := Label.new()
var _times: PackedFloat32Array = []
var _pictures := 0
var _wait := 0.0
var _last := 0
var _speed := 0.0
var _hurried_by_key := false
var _warps: CheckBox


func _init(hud: Hud) -> void:
	_hud = hud
	add_theme_stylebox_override("panel", Look.frame("panel", 16, 12.0))
	set_anchors_preset(Control.PRESET_TOP_RIGHT)
	grow_horizontal = Control.GROW_DIRECTION_BEGIN
	offset_top = Hud.TOP + 10
	offset_right = -8
	custom_minimum_size.x = WIDE
	mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_rows)
	_rows.add_theme_constant_override("separation", 1)
	_rows.add_child(Look.label(Texts.of("keys.developer"), 19, Look.GOLD, Look.head))
	var rules: Variant = JSON.parse_string(hud.session.game.rules())
	_may_cheat = rules is Dictionary and rules.get("cheats", false) and not hud.session.watching


func _ready() -> void:
	var session := _hud.session
	var game: Node = session.game
	var who := OptionButton.new()
	who.add_item(Texts.of("developer.everything"))
	for number: int in range(1, game.player_count()):
		who.add_item(Texts.of(game.player(number).name))
	who.select(maxi(game.viewer(), 0))
	who.item_selected.connect(func(at: int) -> void: session.look_as(at if at > 0 else -1, _may_cheat))
	_line("developer.view", who)

	_box("developer.control_all", func(on: bool) -> void: session.orders.send({"Cheat": {"ControlAll": on}}), _may_cheat)
	_action("developer.reveal", func() -> void: session.orders.send({"Cheat": "RevealMap"}), _may_cheat)
	_action("developer.promote", func() -> void: session.orders.send({"Cheat": {"Promote": Array(session.selection.packed())}}), _may_cheat)

	_usage.add_item(Texts.of("options.off"))
	for name: String in USES:
		_usage.add_item(Texts.of("developer.use." + name))
	_usage.item_selected.connect(func(_at: int) -> void: _draw_cells())
	_line("developer.cells", _usage)
	_areas = _box("developer.areas", func(_on: bool) -> void: _draw_cells())
	for name: String in LAYERS:
		_box("developer." + name, _show_layer.bind(name))
	_box("developer.free_camera", func(on: bool) -> void:
		session.camera.closest = 3.0 if on else session.camera.ZOOM_MIN
		session.camera.unbound = on)
	var drawn := OptionButton.new()
	for pair: Array in DRAWN:
		drawn.add_item(Texts.of("developer.drawn." + pair[0]))
	drawn.item_selected.connect(func(at: int) -> void:
		RenderingServer.set_debug_generate_wireframes(at == 4)
		get_viewport().debug_draw = DRAWN[at][1])
	_line("developer.drawn", drawn)

	if not session.online and not session.replaying:
		_warps = _box("developer.warp", func(on: bool) -> void: game.warp(on))
		var back := Look.button(Texts.of("developer.back"), rewind)
		var forward := Look.button(Texts.of("developer.forward"), func() -> void: pass)
		forward.button_down.connect(hurry.bind(true))
		forward.button_up.connect(hurry.bind(false))
		for button: Button in [back, forward]:
			button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			button.add_theme_font_size_override("font_size", 15)
		_rows.add_child(Look.row([back, forward], 6))
		_action("developer.saving", func() -> void:
			var problem: String = game.check_saving()
			_hud.log.say(Texts.of("developer.saving.fine") if problem == "" else problem))

	_box("developer.state", func(on: bool) -> void: _state.visible = on)
	_state.visible = false
	_state.custom_minimum_size.y = 210
	_state.bbcode_enabled = true
	_state.selection_enabled = true
	_state.scroll_active = true
	_state.add_theme_font_size_override("normal_font_size", 13)
	_rows.add_child(_state)

	_graph.custom_minimum_size.y = 64
	_graph.draw.connect(_draw_graph)
	_rows.add_child(_graph)
	var plain := SystemFont.new()
	plain.font_names = PackedStringArray(["Consolas", "DejaVu Sans Mono", "monospace"])
	_figures.add_theme_font_override("font", plain)
	_figures.add_theme_font_size_override("font_size", 12)
	_figures.add_theme_color_override("font_color", Look.CREAM)
	_rows.add_child(_figures)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Spent.begin()
	_last = Time.get_ticks_usec()
	session.turned.connect(_on_turn)


func _exit_tree() -> void:
	Spent.measures = false
	hurry(false)
	get_viewport().debug_draw = Viewport.DEBUG_DRAW_DISABLED
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), false)
	for node: Node in _layers.values():
		node.queue_free()
	if _cells:
		_cells.queue_free()
	_hud.session.camera.unbound = false
	_hud.session.camera.closest = _hud.session.camera.ZOOM_MIN
	if _warps and _warps.button_pressed:
		_hud.session.game.warp(false)


func _box(text: String, action: Callable, possible := true) -> CheckBox:
	var box := CheckBox.new()
	box.text = Texts.of(text)
	box.add_theme_font_size_override("font_size", 15)
	box.disabled = not possible
	box.focus_mode = Control.FOCUS_NONE
	box.toggled.connect(action)
	if not possible:
		Tips.attach(box, Texts.of("developer.no_cheats"))
	_rows.add_child(box)
	return box


func _action(text: String, action: Callable, possible := true) -> void:
	var button := Look.button(Texts.of(text), action)
	button.add_theme_font_size_override("font_size", 15)
	button.disabled = not possible
	if not possible:
		Tips.attach(button, Texts.of("developer.no_cheats"))
	_rows.add_child(button)


func _line(text: String, choice: OptionButton) -> void:
	var label := Look.label(Texts.of(text), 15)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	choice.add_theme_font_size_override("font_size", 15)
	choice.focus_mode = Control.FOCUS_NONE
	choice.custom_minimum_size.x = 170
	_rows.add_child(Look.row([label, choice], 6))


# Time


func rewind() -> void:
	if _warps and _warps.button_pressed:
		_hud.session.game.rewind()


func hurry_by_key() -> void:
	if _warps and _warps.button_pressed:
		_hurried_by_key = true
		hurry(true)


## Time passes quickly as long as the button is held.
func hurry(on: bool) -> void:
	var game: Node = _hud.session.game
	if on and _speed == 0.0:
		_speed = game.get_speed()
		_hud.session.set_speed(20.0)
	elif not on and _speed > 0.0:
		_hud.session.set_speed(_speed)
		_speed = 0.0


# Drawings in the world


func _paint(colour: Color, picture := false) -> ShaderMaterial:
	var world: Node = _hud.session.world
	var paint := Marks.material(SHADER, world.height_texture, world.side, 20)
	paint.set_shader_parameter("colour", colour)
	paint.set_shader_parameter("picture", picture)
	return paint


func _add(paint: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-1e4, -1e3, -1e4), Vector3(2e4, 2e3, 2e4))
	_hud.session.add_child(node)
	return node


func _show_layer(on: bool, name: String) -> void:
	if on:
		var node := _add(null)
		node.mesh = ArrayMesh.new()
		_layers[name] = node
		_draw_layer(name)
	elif _layers.has(name):
		_layers[name].queue_free()
		_layers.erase(name)


func _draw_layer(name: String) -> void:
	var session := _hud.session
	var mesh: ArrayMesh = _layers[name].mesh
	mesh.clear_surfaces()
	var parts: Array = [session.stage.boxes()] if name == "boxes" else session.game.inspect(name, session.selection.packed())
	for i in parts.size():
		var points: PackedVector3Array = parts[i]
		if points.is_empty():
			continue
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arrays)
		var paint := _paint(LAYERS[name][i])
		paint.set_shader_parameter("lies", name != "boxes")
		mesh.surface_set_material(mesh.get_surface_count() - 1, paint)


func _draw_cells() -> void:
	var usage := _usage.selected - 1
	if usage < 0:
		if _cells:
			_cells.queue_free()
			_cells = null
		return
	if _cells == null:
		var side: float = _hud.session.world.side
		var plate := PlaneMesh.new()
		plate.size = Vector2(side, side)
		plate.subdivide_width = int(side / 4) - 1
		plate.subdivide_depth = int(side / 4) - 1
		plate.center_offset = Vector3(side / 2, 0, -side / 2)
		_cells = _add(_paint(Color.WHITE, true))
		_cells.mesh = plate
	var image: Image = _hud.session.game.passability(usage, _areas.button_pressed)
	if image:
		(_cells.material_override as ShaderMaterial).set_shader_parameter("cells", ImageTexture.create_from_image(image))


func _on_turn(number: int, _news: Array) -> void:
	for name: String in _layers:
		_draw_layer(name)
	if number % 10 == 0:
		_draw_cells()
	if _state.visible:
		var id := _hud.session.selection.first()
		var place := _state.get_v_scroll_bar().value
		_state.text = _written(_hud.session.game.object(id)) if id > 0 else Texts.of("developer.nothing")
		_state.get_v_scroll_bar().set_value.call_deferred(place)


## Values with everything that is inside of them, one per line.
func _written(value: Variant, deep := 0) -> String:
	var lines: PackedStringArray = []
	var gap := "   ".repeat(deep)
	if value is Dictionary:
		for key: Variant in value:
			var inner: Variant = value[key]
			var large: bool = (inner is Dictionary or inner is Array) and not inner.is_empty()
			lines.append("%s[color=#f0c777]%s[/color] %s" % [gap, key, "" if large else str(inner).replace("[", "[lb]")])
			if large:
				lines.append(_written(inner, deep + 1))
	elif value is Array:
		for i: int in value.size():
			var inner: Variant = value[i]
			if inner is Dictionary or inner is Array:
				lines.append("%s%d" % [gap, i])
				lines.append(_written(inner, deep + 1))
			else:
				lines.append(gap + str(inner).replace("[", "[lb]"))
	return "\n".join(lines)


# Where the time goes


func _process(delta: float) -> void:
	if _hurried_by_key and not Hotkeys.pressed("warp.forward"):
		_hurried_by_key = false
		hurry(false)
	var now := Time.get_ticks_usec()
	_times.append((now - _last) / 1000.0)
	_last = now
	_pictures += 1
	if _times.size() > PICTURES:
		_times.remove_at(0)
	_graph.queue_redraw()
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = 1.0
	var view := get_viewport().get_viewport_rid()
	var timing: Dictionary = _hud.session.game.timing()
	var sorted := _times.duplicate()
	sorted.sort()
	var lines: PackedStringArray = [
		"%d fps, 1%% %.1f ms, scale %d%%" % [Engine.get_frames_per_second(), sorted[sorted.size() * 99 / 100], roundi(get_viewport().scaling_3d_scale * 100)],
		"scripts up to %.1f  drawing %.1f  card %.1f ms" % [Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, RenderingServer.viewport_get_measured_render_time_cpu(view) + RenderingServer.get_frame_setup_time_cpu(), RenderingServer.viewport_get_measured_render_time_gpu(view)],
		"turn %.1f ms, worst %.1f, late %d, computer %.1f" % [timing.median, timing.worst, timing.late_frames, timing.thinking],
		"%d draw calls, %.1f M corners, %d objects" % [Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) * 3 / 1e6, _hud.session.stage.frame_size()],
		"%d MB video, %d MB pictures, %d MB shapes" % [Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576, Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576],
		"%-22s %6s      %6s      %5s" % ["", "mean", "worst", "n"]]
	lines.append_array(Spent.report(_pictures).slice(0, 4 if _state.visible else 9))
	_figures.text = "\n".join(lines)
	_pictures = 0
	Spent.begin()


func _draw_graph() -> void:
	var size := _graph.size
	_graph.draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.45))
	var step := size.x / PICTURES
	for i in _times.size():
		var high := minf(_times[i] * 1.5, size.y)
		_graph.draw_rect(Rect2(i * step, size.y - high, step, high), Look.GOOD if _times[i] < 17.5 else Look.WARN if _times[i] < 34.0 else Look.BAD)
	_graph.draw_line(Vector2(0, size.y - 25), Vector2(size.x, size.y - 25), Color(1, 1, 1, 0.35))
