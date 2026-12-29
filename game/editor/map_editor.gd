class_name MapEditor
extends Node3D
## The map editor: shows a map without a match and lets the mouse change it. The map itself lives in the `Workshop`.

signal chosen_changed
## Something can be taken back now, or not any more.
signal stepped
## The map has another size or is another one.
signal opened
signal told_player
signal told_texture
signal told_tool
## Another point of a flight is chosen.
signal told_flight
signal left

const EMPTY := {"Name": "", "Description": "", "Keywords": [], "VictoryConditions": ["conquest"], "CircularMap": true, "RevealMap": false, "LockTeams": false}

var workshop: RefCounted = ClassDB.instantiate("Workshop")
var world: World
var stage: Node3D
var content: Content
var camera: RtsCamera
var marks: Marks
var panel: EditorPanel
var tool: EditorTool
var chosen: PackedInt32Array = []
## Settings of the map as the match reads them; the list of players has no entry for gaia.
var settings := {}
## Ways for the camera as in `WorldMap.flights`, and whether all of them are drawn.
var flights: Array = []
var all_flights := false
## Picture of the map for the lists, or nothing if it is the map from above.
var own_picture: Image
## Name of the map, `own/<name>` once it has been saved, and what it is.
var map_id := ""
var kind := "scenario"

# What the tools use.
var radius := 16.0
var square := false
var strength := 12.0
var texture := ""
var player := 1
var random_turn := false
## Which of its looks a new object gets, or -1 for any.
var look := -1

var _scene: Node3D
var _overlay := ShaderMaterial.new()
var _box := Panel.new()
var _clock := 0.0
var _stale := true
var _place := Vector3.ZERO
var _layer := ""
var _net := false
var _copied := ""


func _init() -> void:
	_overlay.shader = preload("res://editor/overlay.gdshader")
	_overlay.render_priority = 5
	set_process(false)


## Open the editor with a map: {map} by name, {bytes} or nothing for an empty one. Returns what went wrong.
func begin(data: String, what: Dictionary) -> String:
	var problem: String = workshop.load(data)
	if problem != "":
		return problem
	var style := StyleBoxFlat.new()
	style.bg_color = Color(1, 1, 1, 0.06)
	style.border_color = Color(1, 0.95, 0.8, 0.9)
	style.set_border_width_all(1)
	_box.add_theme_stylebox_override("panel", style)
	_box.visible = false
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var layer := CanvasLayer.new()
	layer.layer = 5
	layer.add_child(_box)
	layer.add_child(FlightTool.Ways.new(self))
	add_child(layer)
	if what.has("bytes"):
		problem = workshop.open_bytes(what.bytes)
		map_id = what.get("map", "")
		kind = what.get("kind", "scenario")
	elif what.get("map", "") != "":
		problem = workshop.open(Maps.path_of(what.map))
		map_id = what.map
		kind = Maps.facts(what.map).get("Kind", "scenario")
	else:
		start_blank(192, "temperate_grass_01", 24.0, 2)
	if problem != "":
		return problem
	settings = _read_settings()
	if settings.get("OwnPicture", false):
		var file := Maps.OWN.path_join(map_id.trim_prefix("own/") + ".png")
		own_picture = what.picture if what.get("picture") else Image.load_from_file(file) if FileAccess.file_exists(file) else null
	_show_map()
	if what.has("view"):
		camera.recall_view(what.view)
	if what.get("changed", false):
		workshop.set_changed(true)
	use(EditorTool.Choose.new(self))
	set_process(true)
	return ""


func start_blank(size: int, ground: String, height: float, players: int) -> void:
	settings = EMPTY.duplicate(true)
	settings.Name = Texts.of("editor.unnamed")
	settings.PlayerData = []
	for number in players:
		settings.PlayerData.append(fresh_player(number))
	map_id = ""
	kind = "scenario"
	own_picture = null
	workshop.blank(size, ground, height, _written_settings())


static func fresh_player(number: int) -> Dictionary:
	var colour := Color(MatchSetup.COLOURS[number % MatchSetup.COLOURS.size()])
	return {"Name": Texts.of("editor.player") % (number + 1), "Civ": "athen", "Color": {"r": colour.r8, "g": colour.g8, "b": colour.b8}, "Team": -1}


# Showing the map


## Build everything anew, for another map or another size.
func _show_map() -> void:
	var view := camera.view() if camera else {}
	var side := world.side if world else 0.0
	if _scene:
		remove_child(_scene)
		_scene.queue_free()
	_scene = Node3D.new()
	add_child(_scene)
	world = World.new()
	_scene.add_child(world)
	world.use_workshop(workshop)
	for piece in world.pieces:
		piece.material_overlay = _overlay
	_overlay.set_shader_parameter("side", world.side)
	stage = ClassDB.instantiate("Stage")
	stage.bar_mode = 0
	stage.detail = Settings.number("detail")
	_scene.add_child(stage)
	stage.particles = 1.0
	content = Content.new(stage)
	Effects.light(world)
	stage.set_grounds(world.dust())
	marks = Marks.new()
	_scene.add_child(marks)
	marks.setup(stage, world.height_texture, world.side)
	RenderingServer.global_shader_parameter_set("map_side", world.side)
	RenderingServer.global_shader_parameter_set("land", world.height_texture)
	var white := Image.create_empty(4, 4, false, Image.FORMAT_R8)
	white.fill(Color.WHITE)
	for name: String in ["sight_now", "sight_before"]:
		RenderingServer.global_shader_parameter_set(name, ImageTexture.create_from_image(white))
	camera = RtsCamera.new()
	camera.turns_with_ctrl = false
	camera.farthest = 620.0
	camera.far = 6000.0
	camera.ground = world.surface_at
	camera.side = world.side
	camera.place_of = stage.place_of
	camera.edge_scrolling = false
	_scene.add_child(camera)
	camera.make_current()
	if view.is_empty() or side != world.side:
		camera.jump(world.side / 2, -world.side / 2, 200.0, deg_to_rad(45))
	else:
		camera.recall_view(view)
	show_colours()
	chosen = []
	flights = JSON.parse_string(workshop.flights())
	show_objects()
	show_layer(_layer)
	opened.emit()
	chosen_changed.emit()
	stepped.emit()


func show_colours() -> void:
	var colours := PackedColorArray([Color(0.92, 0.9, 0.86)])
	for entry: Dictionary in settings.PlayerData:
		colours.append(colour_of(entry))
	while colours.size() < 9:
		colours.append(Color(MatchSetup.COLOURS[colours.size() - 1]))
	stage.set_colours(colours)


static func colour_of(entry: Dictionary) -> Color:
	var given: Variant = entry.get("Color")
	return Color8(int(given.r), int(given.g), int(given.b)) if given is Dictionary else Color.WHITE


## Objects have moved, come or gone.
func show_objects() -> void:
	_stale = true


## The ground has changed where the workshop says.
func show_ground(heights: bool) -> void:
	world.map.take(workshop)
	world.change_ground(workshop.take_changed(), heights)
	if heights:
		show_objects()


## A veil over the ground: "" for none, "priorities", or who cannot go there: "walk", "large", "ship", "build", "shore".
func show_layer(name: String) -> void:
	_layer = name
	const BITS := {"walk": 1, "large": 2, "ship": 4, "build": 8, "shore": 16}
	var picture: Image = null
	if name == "priorities":
		picture = workshop.priorities()
	elif name != "":
		picture = workshop.blocked(settings.get("CircularMap", false))
	_overlay.set_shader_parameter("layer_kind", 0 if name == "" else 2 if name == "priorities" else 1)
	_overlay.set_shader_parameter("bits", BITS.get(name, 0))
	if picture:
		_overlay.set_shader_parameter("layer", ImageTexture.create_from_image(picture))


func show_net(on: bool) -> void:
	_net = on
	_overlay.set_shader_parameter("net", on)


func show_box(area: Rect2) -> void:
	_box.visible = area.size.length() > 4.0
	_box.position = area.position
	_box.size = area.size


## Bring the stage up to date with the map.
func present() -> void:
	workshop.present(stage, _clock)
	var strangers: PackedStringArray = workshop.strangers()
	for actor in strangers:
		workshop.set_extent(actor, content.figures.extent(actor, 0) if content.figures.knows(actor) else Vector2(1.0, 1.0))
	_stale = not strangers.is_empty()


func _process(delta: float) -> void:
	var viewer := tool as ObjectViewer
	_clock += delta * (viewer.pace if viewer else 1.0)
	if tool:
		tool.tick(delta)
	if _stale:
		present()
	else:
		workshop.pass_time(stage, _clock)
	content.provide()
	stage.draw(viewer.camera if viewer else camera)
	var brush := Vector4(_place.x, _place.z, radius, (1.0 if square else 0.0) if tool and tool.has_brush else -1.0)
	_overlay.set_shader_parameter("brush", brush)


# Mouse and keys


func use(new_tool: EditorTool) -> void:
	if tool:
		var old := tool
		tool = null
		old.stop()
	tool = new_tool
	if not tool is EditorTool.Choose and not tool is EditorTool.Paste:
		choose([])
	told_tool.emit()


## The object under a point of the screen, or 0.
func object_at(point: Vector2) -> int:
	return stage.object_at(camera.project_ray_origin(point), camera.project_ray_normal(point))


## Where the mouse is on the map.
func place() -> Vector3:
	return _place


func _find_place() -> void:
	_place = world.under(camera, Pointer.at, tool != null and tool.dives)


func _unhandled_input(event: InputEvent) -> void:
	if world == null or tool == null:
		return
	if event is InputEventMouseMotion:
		_find_place()
		tool.move(_place)
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		var steps: float = event.factor if event.factor > 0.0 else 1.0
		if tool.wheel(steps if event.button_index == MOUSE_BUTTON_WHEEL_UP else -steps):
			get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		_find_place()
		var right: bool = event.button_index == MOUSE_BUTTON_RIGHT
		if event.pressed:
			var focus := get_viewport().gui_get_focus_owner()
			if focus:
				focus.release_focus()
			tool.press(right, _place)
		else:
			tool.release(right)
	elif event is InputEventKey and event.pressed and not Hotkeys.typing and panel:
		if panel.windows.is_open():
			for name in Hotkeys.actions(event):
				if panel.windows.on_key(name):
					get_viewport().set_input_as_handled()
					return
		elif _key(event):
			get_viewport().set_input_as_handled()


func _key(event: InputEventKey) -> bool:
	if tool.key(event):
		return true
	var letter: Key = event.keycode
	if event.ctrl_pressed:
		match letter:
			KEY_Z when event.shift_pressed:
				redo()
			KEY_Z:
				undo()
			KEY_Y:
				redo()
			KEY_S:
				panel.save(event.shift_pressed)
			KEY_O:
				panel.open_map()
			KEY_N:
				panel.new_map()
			KEY_C:
				copy()
			KEY_X:
				copy()
				remove_chosen()
			KEY_V:
				paste()
			KEY_D:
				copy()
				paste()
			KEY_A:
				choose(workshop.like("", -1))
			_:
				return false
		return true
	if letter == KEY_ESCAPE:
		if not tool is EditorTool.Choose:
			use(EditorTool.Choose.new(self))
		elif not chosen.is_empty():
			choose([])
		else:
			panel.show_menu()
		return true
	return false


# Steps


## The end of a change: from here it can be taken back.
func commit() -> void:
	if workshop.commit():
		stepped.emit()
		if _layer != "":
			show_layer(_layer)
	if not chosen.is_empty():
		chosen_changed.emit()


func undo() -> void:
	leave_view()
	_show_changes(workshop.undo())


func redo() -> void:
	leave_view()
	_show_changes(workshop.redo())


## Back to the map from looking at a single object.
func leave_view() -> void:
	if tool is ObjectViewer:
		use(EditorTool.Choose.new(self))


func _show_changes(what: PackedStringArray) -> void:
	if what.is_empty():
		return
	settings = _read_settings()
	flights = JSON.parse_string(workshop.flights())
	if what.has("size"):
		_show_map()
		return
	world.map.take(workshop)
	if what.has("heights") or what.has("tiles"):
		var all := Rect2i(0, 0, workshop.size(), workshop.size())
		if what.has("tiles"):
			world.change_ground(all, false)
		if what.has("heights"):
			world.change_ground(all, true)
	if what.has("environment"):
		world.change_environment()
	if what.has("settings"):
		show_colours()
	if what.has("objects"):
		world.change_covers()
		var left_over: PackedInt32Array = []
		var there: PackedInt32Array = workshop.like("", -1)
		for id in chosen:
			if there.has(id):
				left_over.append(id)
		choose(left_over)
	if _layer != "":
		show_layer(_layer)
	show_objects()
	opened.emit()
	stepped.emit()


# Choosing and changing objects


func choose(ids: Variant) -> void:
	chosen = PackedInt32Array(ids)
	stage.select(chosen)
	chosen_changed.emit()


## Everything of the same kind, for one player or all of them.
func choose_alike(id: int, only_one_player := true) -> void:
	var facts: Dictionary = workshop.object(id)
	if not facts.is_empty():
		choose(workshop.like(facts.template, facts.player if only_one_player else -1))


func remove_chosen() -> void:
	workshop.remove(chosen)
	choose([])
	_after_change()


func turn_chosen(by: float) -> void:
	workshop.turn_by(chosen, by, chosen.size() > 1)
	_after_change()


## How many looks something has, for every kind of body it may have.
func looks_of(template: String, owner: int) -> PackedInt32Array:
	var found: PackedInt32Array = []
	for actor: String in workshop.bodies(template, owner):
		found.append(maxi(int(content.figures.recipe(actor).get("count", 1)), 1))
	return found if not found.is_empty() else PackedInt32Array([1])


## The look of the object with this number, counted through all bodies.
func look_of(template: String, owner: int, number: int) -> int:
	var looks := looks_of(template, owner)
	var body := number % looks.size()
	var before := 0
	for i in body:
		before += looks[i]
	return before + workshop.look_of(number, looks[body])


## Free numbers for so many objects with one look, or with any if it is -1.
func numbers_for(template: String, owner: int, wanted: int, count := 1) -> PackedInt32Array:
	var looks := looks_of(template, owner)
	if wanted < 0:
		var all := 0
		for some in looks:
			all += some
		wanted = randi() % all
	var body := 0
	while body < looks.size() - 1 and wanted >= looks[body]:
		wanted -= looks[body]
		body += 1
	return workshop.numbers_for(count, looks.size(), body, looks[body], mini(wanted, looks[body] - 1))


## Everything that is chosen, all of one kind, gets this look.
func dress_chosen(wanted: int) -> void:
	var first: Dictionary = workshop.object(chosen[0])
	var numbers := numbers_for(first.template, first.player, wanted, chosen.size())
	workshop.renumber(chosen, numbers)
	choose(numbers)
	_after_change()


## Copies look like what they were made from. Returns their numbers.
func keep_looks(copies: PackedInt32Array, from: Array) -> PackedInt32Array:
	var groups := {}
	for i in copies.size():
		var key := [from[i].template, int(from[i].player), look_of(from[i].template, from[i].player, from[i].id)]
		groups.get_or_add(key, PackedInt32Array()).append(copies[i])
	var all: PackedInt32Array = []
	for key: Array in groups:
		var numbers := numbers_for(key[0], key[1], key[2], groups[key].size())
		workshop.renumber(groups[key], numbers)
		all.append_array(numbers)
	return all


func give_chosen(number: int) -> void:
	workshop.give_to(chosen, number)
	_after_change()


func _after_change() -> void:
	commit()
	world.map.take(workshop)
	world.change_covers()
	show_objects()


func copy() -> void:
	if not chosen.is_empty():
		_copied = workshop.copy(chosen)


func paste() -> void:
	if _copied != "":
		use(EditorTool.Paste.new(self, _copied, _place))


## Those who are chosen move into the only building among them.
func garrison_chosen() -> void:
	var holder := 0
	for id in chosen:
		if (workshop.object(id).template as String).contains("structures/"):
			holder = id
	if holder > 0:
		workshop.garrison(chosen, holder)
		choose([holder])
		_after_change()


func empty_chosen() -> void:
	for id in chosen:
		workshop.empty(id)
	_after_change()


# Settings


func take_texture(name: String) -> void:
	if name != "":
		texture = name
		told_texture.emit()


## `value` is a number, a colour or a name.
func set_environment(path: String, value: Variant) -> void:
	if value is String:
		workshop.set_environment(path, value)
	elif value is Color:
		for channel: String in ["r", "g", "b"]:
			workshop.set_environment("%s/@%s" % [path, channel], str(snappedf(value[channel], 0.0001)))
	else:
		workshop.set_environment(path, str(snappedf(value, 0.0001)))
	world.map.take(workshop)
	world.change_environment()
	show_objects()


func resize(size: int, east: int, north: int) -> void:
	workshop.resize(size, east, north)
	workshop.commit()
	_show_map()


func heights_from(from: Image, most: float) -> void:
	workshop.heights_from(from, most)
	show_ground(true)
	commit()


func _read_settings() -> Dictionary:
	var read: Variant = JSON.parse_string(workshop.settings())
	var found: Dictionary = EMPTY.duplicate(true)
	if read is Dictionary:
		found.merge(read, true)
	var players: Array = found.get("PlayerData", [])
	if not players.is_empty() and (not players[0] is Dictionary or players[0].get("Civ", "") == "gaia"):
		players = players.slice(1)
	for i in players.size():
		var full := fresh_player(i)
		if players[i] is Dictionary:
			full.merge(players[i], true)
		players[i] = full
	found.PlayerData = players
	return found


func _written_settings() -> String:
	return JSON.stringify(settings)


## Take over what was changed in `settings`.
func use_settings() -> void:
	workshop.set_settings(_written_settings())
	show_colours()
	show_objects()
	commit()


## So many players and no more. What belonged to the others goes with them.
func set_players(count: int) -> void:
	var players: Array = settings.PlayerData
	players.resize(mini(count, players.size()))
	while players.size() < count:
		players.append(fresh_player(players.size()))
	var orphans := orphans_of(count)
	workshop.remove(orphans)
	if not orphans.is_empty():
		choose([])
		world.map.take(workshop)
		world.change_covers()
	use_settings()


## Everything of the players beyond this number.
func orphans_of(count: int) -> PackedInt32Array:
	var found: PackedInt32Array = []
	for number in range(count + 1, 9):
		found.append_array(workshop.like("", number))
	return found


## The view from here is what a player sees at the beginning.
func keep_view(number: int) -> void:
	var view := camera.view()
	settings.PlayerData[number].StartingCamera = {"Position": {"x": view.x, "y": world.surface_at(view.x, view.z), "z": -view.z}, "Rotation": {"x": view.tilt, "y": -view.turn, "z": 0}, "Zoom": view.zoom}
	use_settings()


## Take over what was changed in `flights`.
func use_flights() -> void:
	workshop.set_flights(JSON.stringify(flights))
	commit()


## A picture for the lists: a part of what the camera sees, a file, or nothing for the map from above.
func use_picture(new: Image) -> void:
	own_picture = new
	if new:
		# As wide as the lists show it.
		var size := new.get_size()
		var part := Vector2i(mini(size.x, size.y * 4 / 3), mini(size.y, size.x * 3 / 4))
		own_picture = new.get_region(Rect2i((size - part) / 2, part))
		own_picture.resize(800, 600, Image.INTERPOLATE_LANCZOS)
		settings.OwnPicture = true
	else:
		settings.erase("OwnPicture")
	use_settings()


## What the camera sees, without everything that belongs to the editor.
func take_picture() -> void:
	choose([])
	use(EditorTool.Choose.new(self))
	panel.visible = false
	var drawn := all_flights
	all_flights = false
	var veil := _layer
	show_layer("")
	for i in 3:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var seen := get_viewport().get_texture().get_image()
	panel.visible = true
	all_flights = drawn
	show_layer(veil)
	use_picture(seen)


## The camera as it is now, as a point of a flight `wait` seconds after the last one.
func point_of_view(wait: float) -> Dictionary:
	var at := camera.global_position
	var to := camera.focus()
	return {"wait": wait, "place": [at.x, at.y, -at.z], "target": [to.x, to.y, -to.z]}


## Show a flight as in a match.
func show_flight(way: Dictionary) -> void:
	var flight := Flight.new(way, camera)
	if not flight.is_possible():
		flight.free()
		return
	panel.visible = false
	set_process_unhandled_input(false)
	flight.ended.connect(func() -> void:
		panel.visible = true
		set_process_unhandled_input(true))
	add_child(flight)


# Files


## Store the map under a name of the player's own maps. Returns what went wrong.
func save(name: String) -> String:
	DirAccess.make_dir_recursive_absolute(Maps.OWN)
	var file := name.validate_filename().strip_edges()
	if file == "":
		return "editor.no_name"
	leave_view()
	settings.Name = name if settings.get("Name", "") in ["", Texts.of("editor.unnamed")] else settings.Name
	workshop.set_settings(_written_settings())
	var problem: String = workshop.save(ProjectSettings.globalize_path(Maps.OWN).path_join(file))
	if problem != "":
		return problem
	map_id = "own/" + file
	var facts := settings.duplicate(true)
	facts.erase("AISeed")
	facts.Kind = kind
	facts.Size = workshop.size()
	var note := FileAccess.open(Maps.OWN.path_join(file + ".json"), FileAccess.WRITE)
	if note == null:
		return error_string(FileAccess.get_open_error())
	note.store_string(JSON.stringify(facts, "\t"))
	note.close()
	world.map.take(workshop)
	(own_picture if own_picture and settings.get("OwnPicture", false) else portrait()).save_png(Maps.OWN.path_join(file + ".png"))
	Maps.reload()
	stepped.emit()
	return ""


## The map from above, with everybody on it.
func portrait() -> Image:
	var picture := world.overview(512)
	picture.flip_y()
	picture.convert(Image.FORMAT_RGBA8)
	var dots: Image = stage.dots(1024, 7)
	if dots:
		dots.flip_y()
		dots.convert(Image.FORMAT_RGBA8)
		dots.resize(512, 512, Image.INTERPOLATE_BILINEAR)
		picture.blend_rect(dots, Rect2i(0, 0, 512, 512), Vector2i.ZERO)
	return picture


## Everything that is needed to go on later, for example after trying the map.
func state() -> Dictionary:
	leave_view()
	return {"picture": own_picture, "map": map_id, "bytes": workshop.bytes(), "kind": kind, "view": camera.view(), "changed": workshop.is_changed()}
