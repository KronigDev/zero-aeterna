class_name Flight
extends CanvasLayer
## The camera flies along a way of the map while everything else steps back, with dark bars as in a film.

signal ended

const BAR := 0.11

var length := 0.0

var _camera: Camera3D
var _air: Environment
var _places: Array[Vector3] = []
var _place_times: PackedFloat32Array = []
var _targets: Array[Vector3] = []
var _target_times: PackedFloat32Array = []
var _speed := 1.0
var _mode := ""
var _style := ""
var _time := 0.0
var _bars: Array[ColorRect] = []


## `what` is a way as `WorldMap.flights` gives it.
func _init(what: Dictionary, camera: Camera3D) -> void:
	layer = 5
	_camera = camera
	_speed = maxf(what.speed, 0.01)
	_mode = what.mode
	_style = what.style
	var time := 0.0
	for point: Dictionary in what.points:
		time += float(point.wait)
		if point.place is Array:
			_places.append(Vector3(point.place[0], point.place[1], -point.place[2]))
			_place_times.append(time)
		if point.target is Array:
			_targets.append(Vector3(point.target[0], point.target[1], -point.target[2]))
			_target_times.append(time)
	length = time
	for i in 2:
		var bar := ColorRect.new()
		bar.color = Color.BLACK
		bar.set_anchors_preset(Control.PRESET_TOP_WIDE if i == 0 else Control.PRESET_BOTTOM_WIDE)
		_bars.append(bar)
		add_child(bar)
	var note := Look.label(Texts.of("flight.skip"), 16, Look.MUTED)
	note.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 24)
	add_child(note)


func is_possible() -> bool:
	return not _places.is_empty() and length > 0.0


func _ready() -> void:
	_camera.set_process(false)
	_camera.set_process_unhandled_input(false)
	# Close to the ground the sky can be seen.
	_air = _camera.get_world_3d().environment if _camera.get_world_3d() else null
	if _air:
		_air.background_mode = Environment.BG_SKY
	# Before everything else, so that nobody hears a click or a key.
	set_process_input(true)
	_process(0.0)


func _exit_tree() -> void:
	if is_instance_valid(_camera):
		_camera.set_process(true)
		_camera.set_process_unhandled_input(true)
	if _air:
		_air.background_mode = Environment.BG_COLOR


func _process(delta: float) -> void:
	_time += delta * _speed
	var height := get_viewport().get_visible_rect().size.y * BAR * smoothstep(0.0, 0.6, _time)
	_bars[0].offset_bottom = height
	_bars[1].offset_top = -height
	if _time >= length:
		stop()
		return
	var from := _along(_places, _place_times, _eased(_time / length) * length)
	var to := _along(_targets, _target_times, _time) if not _targets.is_empty() else from + Vector3(0, -1, -1)
	if from.distance_squared_to(to) > 0.01 and absf((to - from).normalized().y) < 0.999:
		_camera.look_at_from_position(from, to)


func stop() -> void:
	if is_queued_for_deletion():
		return
	ended.emit()
	queue_free()


func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		return
	get_viewport().set_input_as_handled()
	if event is InputEventKey and event.pressed and event.keycode in [KEY_ESCAPE, KEY_SPACE, KEY_ENTER]:
		stop()


## A smooth way through all points, each at its own time.
static func _along(points: Array[Vector3], times: PackedFloat32Array, time: float) -> Vector3:
	var last := points.size() - 1
	if time <= times[0] or last == 0:
		return points[0]
	if time >= times[last]:
		return points[last]
	var i := 0
	while time > times[i + 1]:
		i += 1
	var span := maxf(times[i + 1] - times[i], 0.001)
	var slope := func(n: int) -> Vector3:
		var a := maxi(n - 1, 0)
		var b := mini(n + 1, last)
		return (points[b] - points[a]) / maxf(times[b] - times[a], 0.001)
	var t := (time - times[i]) / span
	return _hermite(points[i], slope.call(i) * span, points[i + 1], slope.call(i + 1) * span, t)


static func _hermite(a: Vector3, leaving: Vector3, b: Vector3, arriving: Vector3, t: float) -> Vector3:
	var t2 := t * t
	var t3 := t2 * t
	return a * (2.0 * t3 - 3.0 * t2 + 1.0) + leaving * (t3 - 2.0 * t2 + t) + b * (3.0 * t2 - 2.0 * t3) + arriving * (t3 - t2)


func _eased(t: float) -> float:
	match _mode:
		"ease_in":
			return _bend(t)
		"ease_out":
			return 1.0 - _bend(1.0 - t)
		"ease_inout":
			return _bend(t * 2.0) / 2.0 if t < 0.5 else 1.0 - _bend(2.0 - t * 2.0) / 2.0
		"ease_outin":
			return (1.0 - _bend(1.0 - t * 2.0)) / 2.0 if t < 0.5 else 0.5 + _bend(t * 2.0 - 1.0) / 2.0
	return t


func _bend(t: float) -> float:
	match _style:
		"growth":
			return t * t
		"expo":
			return 0.0 if t == 0.0 else pow(2.0, 10.0 * (t - 1.0))
		"circle":
			return 1.0 - sqrt(maxf(1.0 - t * t, 0.0))
		"sine":
			return 1.0 - cos(t * PI / 2.0)
	return t
