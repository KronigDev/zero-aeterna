class_name Chart
extends Control
## Curves of several players over the time of a match. The mouse shows the values of a moment.

## Turns a number into words.
var format := func(number: float) -> String: return Texts.number(number, 0)

var _lines: Array = []
var _most := Vector2.ONE
var _step := 1.0
var _mouse := -1.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_exited.connect(func() -> void:
		_mouse = -1.0
		queue_redraw())


func show_lines(lines: Array) -> void:
	_lines = lines
	_most = Vector2(1, 1)
	for line: Dictionary in lines:
		for point: Vector2 in line.points:
			_most = _most.max(point)
	var power := pow(10.0, floorf(log(_most.y) / log(10.0)))
	_step = power
	for factor: float in [0.2, 0.25, 0.5, 1.0, 2.0]:
		if _most.y / (power * factor) <= 6.0:
			_step = power * factor
			break
	_most.y = ceilf(_most.y / _step) * _step
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_mouse = (event as InputEventMouseMotion).position.x
		queue_redraw()


func _area() -> Rect2:
	return Rect2(64, 12, size.x - 200, size.y - 46)


func _spot(point: Vector2) -> Vector2:
	var area := _area()
	return Vector2(area.position.x + point.x / _most.x * area.size.x, area.end.y - point.y / _most.y * area.size.y)


func _draw() -> void:
	var area := _area()
	var y := 0.0
	while y <= _most.y + 0.001:
		var at := _spot(Vector2(0, y))
		draw_line(at, Vector2(area.end.x, at.y), Color(Look.CREAM, 0.10 if y > 0.0 else 0.4), 1.0)
		var text := Texts.number(y, 2 if _step < 1.0 else 0)
		draw_string(Look.body, at + Vector2(-56, 5), text, HORIZONTAL_ALIGNMENT_RIGHT, 48, 14, Look.MUTED)
		y += _step
	var minutes := maxf(1.0, ceilf(_most.x / 60.0 / 8.0))
	var m := 0.0
	while m * 60.0 <= _most.x:
		var at := _spot(Vector2(m * 60.0, 0))
		draw_string(Look.body, at + Vector2(-24, 20), Texts.clock(m * 60.0), HORIZONTAL_ALIGNMENT_CENTER, 48, 14, Look.MUTED)
		m += minutes
	var taken: Array[float] = []
	for line: Dictionary in _lines:
		var points: PackedVector2Array = []
		for point: Vector2 in line.points:
			points.append(_spot(point))
		if points.size() > 1:
			draw_polyline(points, line.colour, 2.4, true)
		if points.is_empty():
			continue
		# The name stands at the end of the curve and moves away from other names.
		var name_y := points[-1].y + 5
		for other in taken:
			if absf(other - name_y) < 17.0:
				name_y = other + 17.0
		taken.append(name_y)
		draw_circle(points[-1], 3.5, line.colour)
		draw_string(Look.bold, Vector2(area.end.x + 12, name_y), line.name, HORIZONTAL_ALIGNMENT_LEFT, 124, 15, line.colour)
	if _mouse < area.position.x or _mouse > area.end.x:
		return
	var seconds := (_mouse - area.position.x) / area.size.x * _most.x
	draw_line(Vector2(_mouse, area.position.y), Vector2(_mouse, area.end.y), Color(Look.GOLD, 0.5), 1.0)
	var texts: Array = [[Texts.clock(seconds), Look.CREAM]]
	for line: Dictionary in _lines:
		var value := 0.0
		for i in range(1, line.points.size()):
			if line.points[i].x >= seconds:
				value = lerpf(line.points[i - 1].y, line.points[i].y, clampf(inverse_lerp(line.points[i - 1].x, line.points[i].x, seconds), 0, 1))
				break
			value = line.points[i].y
		texts.append(["%s: %s" % [line.name, format.call(value)], line.colour])
		draw_circle(_spot(Vector2(seconds, value)), 4.0, line.colour)
	var wide := 0.0
	for text: Array in texts:
		wide = maxf(wide, Look.bold.get_string_size(text[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x)
	var box := Rect2(_mouse + 14, area.position.y + 8, wide + 20, texts.size() * 19 + 12)
	if box.end.x > area.end.x:
		box.position.x = _mouse - 14 - box.size.x
	draw_style_box(Look.flat(Color(0.06, 0.045, 0.034, 0.96), 4, Look.BRONZE), box)
	for i in texts.size():
		draw_string(Look.bold, box.position + Vector2(10, 21 + i * 19), texts[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 15, texts[i][1])
