class_name Slot
extends Control
## A square button with a picture in a bronze frame: units, buildings, technologies and commands.

signal pressed
signal pressed_right
signal wheeled(steps: int)

enum State { NORMAL, POOR, LOCKED }

var count := "":
	set(value):
		if count != value:
			count = value
			_cover.queue_redraw()
var key := "":
	set(value):
		if key != value:
			key = value
			_cover.queue_redraw()
## Small sign in the upper right corner.
var badge: Texture2D:
	set(value):
		if badge != value:
			badge = value
			_cover.queue_redraw()
var chosen := false:
	set(value):
		if chosen != value:
			chosen = value
			_cover.queue_redraw()
var crossed := false:
	set(value):
		if crossed != value:
			crossed = value
			_cover.queue_redraw()
## Show the picture the other way round.
var mirrored := false:
	set(value):
		mirrored = value
		_picture.flip_h = value
var usable := true:
	set(value):
		usable = value
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if value else Control.CURSOR_ARROW
		_cover.queue_redraw()
## Health or something similar as a thin bar at the bottom; below zero there is none.
var health := -1.0:
	set(value):
		if not is_equal_approx(health, value):
			health = value
			_cover.queue_redraw()

## Shares with a colour each as a second thin bar above it, for whatever can be captured.
var held: Array = []:
	set(value):
		if held != value:
			held = value
			_cover.queue_redraw()

var _picture := TextureRect.new()
var _cover := Control.new()
var _paint := ShaderMaterial.new()
var _hot := false
var _down := false
var _shown := ""
var _looks := []


func _init(side := 46.0) -> void:
	custom_minimum_size = Vector2(side, side)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_STOP
	_picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_SCALE
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_paint.shader = Pictures.PORTRAIT
	_picture.material = _paint
	_cover.set_anchors_preset(Control.PRESET_FULL_RECT)
	_cover.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cover.draw.connect(_draw_cover)
	add_child(_picture)
	add_child(_cover)
	mouse_entered.connect(_set_hot.bind(true))
	mouse_exited.connect(_set_hot.bind(false))
	visibility_changed.connect(func() -> void:
		if not is_visible_in_tree():
			_down = false
			_hot = false)


## Show a portrait in the colour of a player.
func show_portrait(name: String, colour: Color, state := State.NORMAL, done := 1.0) -> void:
	_show(name, true, colour, state, done)


func show_picture(name: String, state := State.NORMAL, done := 1.0) -> void:
	_show(name, false, Color.WHITE, state, done)


func _show(name: String, portrait: bool, colour: Color, state: State, done: float) -> void:
	if name != _shown:
		_shown = name
		_picture.texture = Pictures.picture(name)
	var looks := [portrait, colour, state, snappedf(done, 0.004)]
	if looks == _looks:
		return
	_looks = looks
	_paint.set_shader_parameter("portrait", portrait)
	_paint.set_shader_parameter("player", colour)
	_paint.set_shader_parameter("grey", 0.92 if state == State.LOCKED else 0.0)
	_paint.set_shader_parameter("veil", Color(0.62, 0.05, 0.02, 0.42) if state == State.POOR else Color(0.03, 0.02, 0.01, 0.45) if state == State.LOCKED else Color(0, 0, 0, 0))
	_paint.set_shader_parameter("done", done)


## One of the rendered pictures next to the frames, on dark leather.
func show_file(name: String, state := State.NORMAL) -> void:
	if name != _shown:
		_picture.texture = load(Look.FRAMES + name + ".png")
	_shown = name
	_inset(state)


## A golden sign on dark leather instead of a picture.
func show_sign(name: String, state := State.NORMAL) -> void:
	if name != _shown:
		_picture.texture = Pictures.picture(name)
	_shown = name
	_inset(state)


func _inset(state: State) -> void:
	_show(_shown, false, Color.WHITE, state, 1.0)
	var inset := size.x * 0.13
	_picture.set_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, int(inset))
	if not _is_sign:
		_is_sign = true
		queue_redraw()


var _is_sign := false


func _draw() -> void:
	if _is_sign:
		draw_style_box(Look.frame("button", 12, 0.0), Rect2(Vector2.ZERO, size))


func _set_hot(now: bool) -> void:
	_hot = now and usable
	if not now:
		_down = false
	_cover.queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var click := event as InputEventMouseButton
		match click.button_index:
			MOUSE_BUTTON_LEFT:
				accept_event()
				if click.pressed:
					_down = usable
				elif _down:
					_down = false
					if Rect2(Vector2.ZERO, size).has_point(click.position):
						pressed.emit()
				_cover.queue_redraw()
			MOUSE_BUTTON_RIGHT:
				accept_event()
				if click.pressed:
					pressed_right.emit()
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				if click.pressed and wheeled.has_connections():
					accept_event()
					wheeled.emit(1 if click.button_index == MOUSE_BUTTON_WHEEL_UP else -1)


func _draw_cover() -> void:
	var area := Rect2(Vector2.ZERO, size)
	if _hot and not _down:
		_cover.draw_rect(area.grow(-3), Color(1, 0.93, 0.75, 0.10))
	elif _down:
		_cover.draw_rect(area.grow(-3), Color(0, 0, 0, 0.30))
	if crossed:
		for ends: Array in [[Vector2(0.2, 0.2), Vector2(0.8, 0.8)], [Vector2(0.8, 0.2), Vector2(0.2, 0.8)]]:
			_cover.draw_line(ends[0] * size, ends[1] * size, Color(0, 0, 0, 0.6), size.x * 0.13, true)
			_cover.draw_line(ends[0] * size, ends[1] * size, Look.BAD, size.x * 0.08, true)
	if health >= 0.0:
		var bar := Rect2(4, size.y - 8, size.x - 8, 4)
		_cover.draw_rect(bar.grow(1), Color(0, 0, 0, 0.75))
		_cover.draw_rect(Rect2(bar.position, Vector2(bar.size.x * clampf(health, 0, 1), bar.size.y)), health_colour(health))
	if not held.is_empty():
		var bar := Rect2(4, size.y - (15 if health >= 0.0 else 8), size.x - 8, 4)
		_cover.draw_rect(bar.grow(1), Color(0, 0, 0, 0.75))
		var from := 0.0
		for part: Array in held:
			_cover.draw_rect(Rect2(bar.position + Vector2(bar.size.x * from, 0), Vector2(bar.size.x * clampf(part[0], 0, 1 - from), bar.size.y)), part[1])
			from += part[0]
	if not _is_sign or chosen or _hot:
		var name := "slot_hot" if chosen or _hot else "slot" if usable else "slot_off"
		_cover.draw_style_box(Look.frame(name, 12, 0.0, false), area)
	if chosen:
		_cover.draw_rect(area.grow(-2), Color(Look.GOLD, 0.9), false, 2.0)
	if badge:
		var side := size.x * 0.36
		_cover.draw_texture_rect(badge, Rect2(size.x - side - 2, 2, side, side), false)
	if key != "":
		_text(key, Vector2(5, 5 + 12), 13, Color(1, 0.97, 0.9, 0.92) if usable else Color(1, 1, 1, 0.4), false)
	if count != "":
		_text(count, Vector2(size.x - 5, size.y - (11 if health >= 0.0 else 6)), int(clampf(size.x * 0.36, 14, 26)), Color.WHITE, true)


func _text(text: String, at: Vector2, height: int, colour: Color, to_left: bool) -> void:
	if to_left:
		at.x -= Look.bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, height).x
	_cover.draw_string_outline(Look.bold, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, height, 5, Color(0.05, 0.03, 0.02, 0.95))
	_cover.draw_string(Look.bold, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, height, colour)


static func health_colour(share: float) -> Color:
	return Color(0.86, 0.16, 0.10).lerp(Color(0.93, 0.74, 0.18), clampf(share * 2.0, 0, 1)).lerp(Color(0.40, 0.78, 0.24), clampf(share * 2.0 - 1.0, 0, 1))
