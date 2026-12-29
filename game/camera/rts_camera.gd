class_name RtsCamera
extends Camera3D
## Camera with the controls and limits of the original game.
## Keys, screen edges and the middle mouse button move, the wheel zooms, with Shift it turns.

const SCROLL_SPEED := 120.0
const EDGE := 3
const TILT_SPEED := 1.2
const TILT_MIN := 28.0
const TILT_MAX := 60.0
const TILT_DEFAULT := 35.0
const TILT_HIGH := 90.0
const TURN_SPEED := 2.0
const TURN_WHEEL := 0.45
const DRAG_SPEED := 0.5
const ZOOM_SPEED := 256.0
const ZOOM_WHEEL := 32.0
const ZOOM_MIN := 35.0
const ZOOM_MAX := 200.0
const ZOOM_DEFAULT := 120.0

## Share of the distance to the target that is left after a tenth of a second.
const SMOOTH_MOVE := 0.1
const SMOOTH_ZOOM := 0.4
const SMOOTH_TILT := 0.5
const SMOOTH_TURN := 0.3
const SMOOTH_HEIGHT := 0.5
## The middle of the picture stays this far away from the edge of the map.
const MARGIN := 8.0
## So close to a stored place the same key goes back to where one came from.
const NEAR := 40.0

## Called with x and z, returns the height of the ground or water surface.
var ground := Callable()
var side := 1024.0
var is_round := false
## Whether the camera may go lower and farther than players need it.
var unbound := false
## False while something else controls the camera or the mouse is outside the window.
var edge_scrolling := true
## Together with Ctrl the keys for moving turn the camera.
var turns_with_ctrl := true
## How far away the camera can go.
var farthest := ZOOM_MAX
var closest := ZOOM_MIN

var _focus := Vector3.ZERO
var _focus_target := Vector3.ZERO
var _zoom := ZOOM_DEFAULT
var _zoom_target := ZOOM_DEFAULT
var _tilt := deg_to_rad(TILT_DEFAULT)
var _tilt_target := deg_to_rad(TILT_DEFAULT)
var _turn := 0.0
var _turn_target := 0.0
var _dragging := false
## Object that the camera stays with, and the function that knows its place.
var _followed := 0
var place_of := Callable()
## Places the player has stored, and the one before the last jump.
var _stored := {}
var _before_jump := Vector2.INF
var _before_birdseye := -1.0


func _init() -> void:
	fov = 45.0
	near = 2.0
	far = 4096.0


## Look at a place at once, without gliding there.
func jump(x: float, z: float, zoom := ZOOM_DEFAULT, tilt := deg_to_rad(TILT_DEFAULT), turn := 0.0) -> void:
	_focus_target = Vector3(x, _ground_at(x, z), z)
	_focus = _focus_target
	_zoom = zoom
	_zoom_target = zoom
	_tilt = tilt
	_tilt_target = tilt
	_turn = turn
	_turn_target = turn
	_place()


## Glide to another place.
func go_to(x: float, z: float) -> void:
	_focus_target = Vector3(x, _ground_at(x, z), z)
	if _focus.distance_to(_focus_target) > 260.0:
		# Far away nobody wants to watch the whole journey.
		_focus = _focus_target + (_focus - _focus_target).limit_length(60.0)


## Go to another place quickly, for the minimap.
func move_to(x: float, z: float) -> void:
	_focus_target = Vector3(x, _ground_at(x, z), z)
	_focus.x = lerpf(_focus.x, x, 0.6)
	_focus.z = lerpf(_focus.z, z, 0.6)


func turn_angle() -> float:
	return _turn


func focus() -> Vector3:
	return _focus


func zoom() -> float:
	return _zoom


## Stay with an object until the player moves the camera; 0 ends that.
func follow(id: int) -> void:
	_followed = id


func followed() -> int:
	return _followed


func reset() -> void:
	_tilt_target = deg_to_rad(TILT_DEFAULT)
	_turn_target = roundf(_turn_target / TAU) * TAU
	_zoom_target = ZOOM_DEFAULT


func store(number: int) -> void:
	_stored[number] = Vector2(_focus_target.x, _focus_target.z)


## Go to a stored place. Whoever is there already goes back.
func recall(number: int) -> void:
	if not _stored.has(number):
		return
	_followed = 0
	var place: Vector2 = _stored[number]
	var here := Vector2(_focus_target.x, _focus_target.z)
	if _before_jump != Vector2.INF and absf(here.x - place.x) < NEAR and absf(here.y - place.y) < NEAR:
		place = _before_jump
	else:
		_before_jump = here
	go_to(place.x, place.y)


func view() -> Dictionary:
	return {"x": _focus_target.x, "z": _focus_target.z, "zoom": _zoom_target, "tilt": _tilt_target, "turn": _turn_target}


## Begin with a stored view.
func recall_view(other: Dictionary) -> void:
	jump(other.x, other.z, other.zoom, other.tilt, other.turn)


## Look straight down, or as before.
func toggle_birdseye() -> void:
	if _before_birdseye < 0.0:
		_before_birdseye = _tilt_target
		_tilt_target = deg_to_rad(TILT_HIGH)
	else:
		_tilt_target = _before_birdseye
		_before_birdseye = -1.0


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		if _dragging:
			_move((event as InputEventMouseMotion).relative * DRAG_SPEED * Settings.number("drag_speed") * (-1.0 if Settings.on("drag_inverted") else 1.0))
		return
	if not event.is_pressed() or event.is_echo():
		return
	var button := event as InputEventMouseButton
	var steps := button.factor if button and button.factor > 0.0 else 1.0
	for action in Hotkeys.actions(event):
		match action:
			"camera.drag":
				_dragging = true
			"camera.wheel_in", "camera.wheel_out":
				_zoom_by(ZOOM_WHEEL * steps * Settings.number("zoom_speed") * (-1.0 if action == "camera.wheel_in" else 1.0), button.position if button else get_viewport().get_mouse_position())
			"camera.wheel_turn_left":
				_turn_target -= TURN_WHEEL * steps
			"camera.wheel_turn_right":
				_turn_target += TURN_WHEEL * steps


## Zooming in brings the place under the mouse closer, not only the middle of the screen.
func _zoom_by(by: float, mouse: Vector2) -> void:
	var before := _zoom_target
	_zoom_target = clampf(_zoom_target + by, closest, farthest * (3.0 if unbound else 1.0))
	if by >= 0.0 or before == _zoom_target or _followed > 0 or not Settings.on("zoom_to_mouse"):
		return
	var ray := project_ray_normal(mouse)
	if ray.y > -0.05:
		return
	var from := project_ray_origin(mouse)
	var pointed := from + ray * ((from.y - _focus.y) / -ray.y)
	_focus_target += Vector3(pointed.x - _focus.x, 0, pointed.z - _focus.z).limit_length(_zoom) * (1.0 - _zoom_target / before)


func _process(delta: float) -> void:
	_dragging = _dragging and Hotkeys.held("camera.drag")
	_read_keys(delta)
	if _followed > 0 and place_of.is_valid():
		var place: Vector3 = place_of.call(_followed)
		if place == Vector3.ZERO:
			_followed = 0
		else:
			_focus_target.x = place.x
			_focus_target.z = place.z
	_zoom_target = clampf(_zoom_target, closest, farthest * (3.0 if unbound else 1.0))
	_tilt_target = clampf(_tilt_target, deg_to_rad(4.0 if unbound else TILT_MIN), deg_to_rad(TILT_HIGH if unbound or _before_birdseye >= 0.0 else TILT_MAX))
	_stay_on_map()
	_focus_target.y = _ground_at(_focus_target.x, _focus_target.z)
	# Tenths of a second, as in the original: smoothness ^ (10 * seconds).
	_focus.x = _glide(_focus.x, _focus_target.x, SMOOTH_MOVE, delta)
	_focus.z = _glide(_focus.z, _focus_target.z, SMOOTH_MOVE, delta)
	_focus.y = _glide(_focus.y, _focus_target.y, SMOOTH_HEIGHT, delta)
	var smooth := Settings.on("smooth_camera")
	_zoom = _glide(_zoom, _zoom_target, SMOOTH_ZOOM, delta) if smooth else _zoom_target
	_tilt = _glide(_tilt, _tilt_target, SMOOTH_TILT, delta) if smooth else _tilt_target
	_turn = _glide(_turn, _turn_target, SMOOTH_TURN, delta) if smooth else _turn_target
	_place()


func _stay_on_map() -> void:
	if unbound:
		_focus_target.x = clampf(_focus_target.x, 0.0, side)
		_focus_target.z = clampf(_focus_target.z, -side, 0.0)
	elif is_round:
		var middle := Vector2(side, -side) / 2.0
		var from := Vector2(_focus_target.x, _focus_target.z) - middle
		var kept := middle + from.limit_length(side / 2.0 - MARGIN)
		_focus_target.x = kept.x
		_focus_target.z = kept.y
	else:
		_focus_target.x = clampf(_focus_target.x, MARGIN, side - MARGIN)
		_focus_target.z = clampf(_focus_target.z, MARGIN - side, -MARGIN)


func _read_keys(delta: float) -> void:
	var direction := Vector2(_key("camera.right") - _key("camera.left"), _key("camera.down") - _key("camera.up"))
	var turn := _key("camera.turn_right") - _key("camera.turn_left")
	if Input.is_key_pressed(KEY_CTRL) and not turns_with_ctrl:
		return
	if _before_birdseye < 0.0:
		_tilt_target += (_key("camera.tilt_down") - _key("camera.tilt_up")) * TILT_SPEED * Settings.number("turn_speed") * delta
	if edge_scrolling and Settings.on("edge_scrolling") and not _dragging and get_window().has_focus():
		var mouse := get_viewport().get_mouse_position()
		var size := get_viewport().get_visible_rect().size
		if Rect2(Vector2.ZERO, size).has_point(mouse):
			direction.x += float(mouse.x >= size.x - EDGE) - float(mouse.x < EDGE)
			direction.y += float(mouse.y >= size.y - EDGE) - float(mouse.y < EDGE)
	_turn_target += turn * TURN_SPEED * Settings.number("turn_speed") * delta
	_zoom_target += (_key("camera.zoom_out") - _key("camera.zoom_in")) * ZOOM_SPEED * Settings.number("zoom_speed") * delta
	if direction != Vector2.ZERO:
		_move(direction * SCROLL_SPEED * Settings.number("scroll_speed") * delta)


func _key(action: String) -> float:
	return 1.0 if Hotkeys.pressed(action) else 0.0


## Move by a distance on the screen: x to the right, y towards the viewer.
func _move(by: Vector2) -> void:
	_followed = 0
	var turned := by.rotated(-_turn)
	_focus_target += Vector3(turned.x, 0.0, turned.y)


func _glide(value: float, target: float, smoothness: float, delta: float) -> float:
	return target + (value - target) * pow(smoothness, delta * 10.0)


func _ground_at(x: float, z: float) -> float:
	return ground.call(x, z) if ground.is_valid() else 0.0


func _place() -> void:
	basis = Basis(Vector3.UP, _turn) * Basis(Vector3.RIGHT, -_tilt)
	position = _focus + basis.z * _zoom
