class_name Minimap
extends Control
## The round map at the bottom. The left button moves the camera, the right one gives orders.

const SIDE := 262.0
const INSIDE := 0.80      ## Share of the frame that the map fills.
const PING := 3.2
const LARGE := 2.2        ## Size while the key for it is held.

var _hud: Hud
var _corner := Control.new()
var _scale := 0.0
var _map := ColorRect.new()
var _paint := ShaderMaterial.new()
var _over := Control.new()
var _marks := MultiMeshInstance2D.new()
var _marks_paint := ShaderMaterial.new()
var _land: ImageTexture
var _land_version := -1
var _width := 1.0
var _pings: Array[Dictionary] = []
var _held := false
var _buttons := {}
var _shown := 7


func _init(hud: Hud) -> void:
	_hud = hud
	custom_minimum_size = Vector2(SIDE, SIDE)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## The place of the map in the row of panels. The map itself may be larger or grow for a moment.
func corner() -> Control:
	_corner.size_flags_vertical = Control.SIZE_SHRINK_END
	_corner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_corner.add_child(self)
	return _corner


func _fit(delta: float) -> void:
	var usual := Settings.number("map_size")
	var goal := maxf(usual, LARGE) if Hotkeys.pressed("map.enlarge") else usual
	_scale = move_toward(_scale, goal, delta * 7.0) if _scale > 0.0 else goal
	_corner.custom_minimum_size = Vector2(SIDE, SIDE) * usual
	scale = Vector2(_scale, _scale)
	# It grows upwards, and to the side where there is room.
	var room := SIDE * (usual - _scale)
	var left := clampf(_corner.global_position.x + room / 2.0, 0.0, maxf(get_viewport_rect().size.x - SIDE * _scale, 0.0))
	position = Vector2(left - _corner.global_position.x if _scale > usual + 0.001 else 0.0, room)
	z_index = 5 if _scale > usual + 0.001 else 0


func _ready() -> void:
	var back := Panel.new()
	back.add_theme_stylebox_override("panel", Look.frame("panel", 16, 0.0))
	back.position = Vector2(10, SIDE - Hud.BOTTOM)
	back.size = Vector2(SIDE - 14, Hud.BOTTOM)
	back.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(back)
	var inner := SIDE * INSIDE + 4
	_map.position = Vector2((SIDE - inner) / 2, (SIDE - inner) / 2)
	_map.size = Vector2(inner, inner)
	_map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_paint.shader = preload("res://ui/session/minimap.gdshader")
	_map.material = _paint
	add_child(_map)
	var square := QuadMesh.new()
	square.size = Vector2(2, 2)
	var marks := MultiMesh.new()
	marks.transform_format = MultiMesh.TRANSFORM_2D
	marks.use_colors = true
	marks.use_custom_data = true
	marks.mesh = square
	_marks_paint.shader = preload("res://ui/session/map_marks.gdshader")
	_marks_paint.set_shader_parameter("signs", preload("res://art/ui/map_signs.png"))
	_marks.multimesh = marks
	_marks.material = _marks_paint
	add_child(_marks)
	_over.set_anchors_preset(Control.PRESET_FULL_RECT)
	_over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.draw.connect(_draw_over)
	add_child(_over)
	var bezel := TextureRect.new()
	bezel.texture = load(Look.FRAMES + "bezel.png")
	bezel.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bezel.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	bezel.set_anchors_preset(Control.PRESET_FULL_RECT)
	bezel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bezel)
	var touch := Control.new()
	touch.set_anchors_preset(Control.PRESET_FULL_RECT)
	touch.mouse_filter = Control.MOUSE_FILTER_STOP
	touch.gui_input.connect(_on_touch)
	add_child(touch)
	for entry: Array in [["flare", Vector2(8, 44), "flare"], ["colours", Vector2(8, SIDE - 46), "diplomacy_colours"], ["idle", Vector2(SIDE - 44, SIDE - 46), "selection.idle_worker"], ["layers", Vector2(SIDE - 44, 44), ""]]:
		var button := Slot.new(38)
		button.position = entry[1]
		button.show_sign(entry[0])
		button.pressed.connect(_press.bind(entry[0]))
		Tips.attach(button, _explain.bind("map." + entry[0], entry[2]))
		add_child(button)
		_buttons[entry[0]] = button
	_buttons.idle.pressed_right.connect(func() -> void: _hud.session.find_all_idle())
	_draw_land()


func _explain(key: String, action: String) -> String:
	var text := Describe.command(key, action)
	if key == "map.idle":
		text += "\n" + Texts.of("map.idle.count") % _idle_count()
	return text


func _press(name: String) -> void:
	match name:
		"flare":
			_hud.session.mouse = Session.Mouse.FLARE
		"colours":
			_hud.toggle_diplomacy_colours()
		"idle":
			_hud.session.find_idle(Session.WORKERS)
		"layers":
			# Everything, without resources, only borders and buildings.
			_shown = {7: 3, 3: 2, 2: 7}[_shown]
			refresh()


func _idle_count() -> int:
	return _hud.session.game.own(Session.WORKERS, true).size()


func _draw_land() -> void:
	var world: World = _hud.session.world
	_draw_terrain()
	world.water_changed.connect(_draw_terrain)
	var settings: Variant = JSON.parse_string(world.map.settings())
	var is_round: bool = settings is Dictionary and settings.get("CircularMap", false)
	_width = 1.0 if is_round else 1.38
	_paint.set_shader_parameter("round_map", is_round)
	_paint.set_shader_parameter("width", _width)


func _draw_terrain() -> void:
	var picture: Image = _hud.session.world.overview(768)
	picture.generate_mipmaps()
	_paint.set_shader_parameter("terrain", ImageTexture.create_from_image(picture))


## Lay the marks onto the map: they are given in shares of the map to the east and to the north.
func _fit_marks() -> void:
	var angle := _angle()
	var east := Vector2.RIGHT.rotated(-angle) * _map.size.x / _width
	var north := Vector2.UP.rotated(-angle) * _map.size.x / _width
	_marks.transform = Transform2D(east, north, size / 2 - (east + north) / 2)
	_marks_paint.set_shader_parameter("middle", get_global_transform() * (size / 2))
	_marks_paint.set_shader_parameter("radius", (_map.size.x / 2 - 1.0) * _scale)
	_marks_paint.set_shader_parameter("zoom", _scale)


func refresh() -> void:
	var stage: Node3D = _hud.session.stage
	stage.draw_map(_marks.multimesh, _shown, Settings.on("map_signs"))
	var version: int = _hud.session.game.land_version(stage)
	if version != _land_version:
		_land_version = version
		var owners: PackedByteArray = _hud.session.game.land()
		var side := roundi(sqrt(owners.size()))
		if side > 0:
			var picture := Image.create_from_data(side, side, false, Image.FORMAT_R8, owners)
			if _land == null:
				_land = ImageTexture.create_from_image(picture)
				_paint.set_shader_parameter("land_owner", _land)
			else:
				_land.update(picture)
	var colours: PackedColorArray = _hud.colours.duplicate()
	colours.resize(16)
	_paint.set_shader_parameter("colours", colours)
	var idle := _idle_count()
	var button: Slot = _buttons.idle
	button.count = str(idle) if idle > 0 else ""
	button.usable = idle > 0
	(_buttons.colours as Slot).chosen = _hud.by_diplomacy


func _process(delta: float) -> void:
	_fit(delta)
	_paint.set_shader_parameter("turn", _angle())
	_paint.set_shader_parameter("line", 1.5 * sqrt(_scale))
	_fit_marks()
	for ping in _pings:
		ping.age += delta
	_pings = _pings.filter(func(p: Dictionary) -> bool: return p.age < p.lasts)
	_over.queue_redraw()


func _angle() -> float:
	return -_hud.session.camera.turn_angle() if Settings.on("map_turns") else 0.0


## Point on this control for a place in the world.
func _point(place: Vector3) -> Vector2:
	var side: float = _hud.session.world.side
	var at := Vector2(place.x / side - 0.5, 0.5 + place.z / side - 1.0 + 0.0) * Vector2(1, 1)
	at.y = place.z / side + 0.5
	return size / 2 + at.rotated(-_angle()) / _width * _map.size.x


func _place(point: Vector2) -> Vector3:
	var side: float = _hud.session.world.side
	var at := ((point - size / 2) / _map.size.x * _width).rotated(_angle())
	var place := Vector3((at.x + 0.5) * side, 0, (at.y - 0.5) * side)
	place.x = clampf(place.x, 0, side)
	place.z = clampf(place.z, -side, 0)
	place.y = _hud.session.world.surface_at(place.x, place.z)
	return place


func _has_point_on_map(point: Vector2) -> bool:
	return point.distance_to(size / 2) < SIDE * INSIDE / 2


func _on_touch(event: InputEvent) -> void:
	var session: Session = _hud.session
	if event is InputEventMouseButton:
		var click := event as InputEventMouseButton
		if click.button_index == MOUSE_BUTTON_LEFT:
			_held = click.pressed and _has_point_on_map(click.position)
			if _held:
				if session.mouse == Session.Mouse.FLARE or Hotkeys.pressed("flare"):
					session.mouse = Session.Mouse.IDLE
					_held = false
					session.flare(_place(click.position))
				elif session.orders.chosen != "":
					_held = false
					session.order_at(_place(click.position))
				else:
					_look(click.position)
			accept_event()
		elif click.button_index == MOUSE_BUTTON_RIGHT and click.pressed:
			accept_event()
			if session.mouse == Session.Mouse.FLARE or session.orders.chosen != "":
				session.mouse = Session.Mouse.IDLE
				session.orders.chosen = ""
			elif _has_point_on_map(click.position):
				session.order_at(_place(click.position))
	elif event is InputEventMouseMotion and _held:
		_look((event as InputEventMouseMotion).position)


func _look(point: Vector2) -> void:
	var place := _place(point)
	_hud.session.camera.follow(0)
	_hud.session.camera.move_to(place.x, place.z)


## Circles that draw attention to a place.
func ping(place: Vector3, player: int, quiet := false) -> void:
	for other in _pings:
		if quiet and other.place.distance_to(place) < 40.0 and other.age < 1.5:
			return
	_pings.append({"place": place, "colour": Color(1, 0.2, 0.1) if quiet else _hud.colour_of(player) if player > 0 else Color.WHITE, "age": 0.0, "size": 9.0 if quiet else 22.0, "lasts": PING if quiet else Settings.number("flare_seconds")})


func hear(news: Array) -> void:
	for item: Dictionary in news:
		if item.what == "attacked" and item.player == _hud.session.game.viewer() and item.has("place"):
			ping(item.place, item.player, true)


func _draw_over() -> void:
	var middle := size / 2
	var limit := SIDE * INSIDE / 2
	for one in _pings:
		var at := _point(one.place)
		var t: float = fmod(one.age, 0.8) / 0.8
		var strength: float = (1.0 - t) * clampf(one.lasts - one.age, 0, 1)
		if at.distance_to(middle) < limit:
			_over.draw_arc(at, 2.0 + t * float(one.size), 0, TAU, 28, Color(1, 1, 1, strength * 0.7), 3.6, true)
			_over.draw_arc(at, 2.0 + t * float(one.size), 0, TAU, 28, Color(one.colour, strength), 2.2, true)
			_over.draw_circle(at, 2.4, Color(one.colour, clampf(one.lasts - one.age, 0, 1)))
	# What the camera sees, cut off at the edge of the circle.
	var screen := get_viewport().get_visible_rect().size
	var session: Session = _hud.session
	var corners: PackedVector2Array = []
	for corner: Vector2 in [Vector2(0, 0), Vector2(screen.x, 0), screen, Vector2(0, screen.y)]:
		corners.append(_point(session.flat_ground_at(corner)))
	var circle: PackedVector2Array = []
	for i in 48:
		circle.append(middle + Vector2.from_angle(i * TAU / 48) * (limit - 1))
	for part in Geometry2D.intersect_polygons(corners, circle):
		part.append(part[0])
		_over.draw_polyline(part, Color(0, 0, 0, 0.55), 3.4, true)
		_over.draw_polyline(part, Color(1, 0.96, 0.84, 0.95), 1.6, true)
