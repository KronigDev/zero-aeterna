class_name FlightTool
extends EditorTool
## Changes a way of the camera above the land: its points can be dragged, added and removed. A point has the place
## of the camera and the target that it looks at.

const NEAR := 12.0
const AXES: Array[Vector3] = [Vector3.RIGHT, Vector3.UP, Vector3.FORWARD]
const AXIS_COLOURS: Array[Color] = [Color(0.95, 0.35, 0.30), Color(0.45, 0.85, 0.40), Color(0.40, 0.62, 1.0)]

var way := 0
var at := 0
var part := "place"

## Axis along which the point moves; -1 moves it level with the ground.
var _axis := -1
var _held := false
var _changed := false
var _grip := Vector3.ZERO


func _init(for_editor: MapEditor, new_way: int) -> void:
	super(for_editor)
	hint = "editor.hint.flight"
	way = new_way


func points() -> Array:
	return editor.flights[way].points if way < editor.flights.size() else []


static func to_world(place: Array) -> Vector3:
	return Vector3(place[0], place[1], -place[2])


static func from_world(place: Vector3) -> Array:
	return [snappedf(place.x, 0.01), snappedf(place.y, 0.01), snappedf(-place.z, 0.01)]


## Where the chosen point is, or nothing if it has been removed.
func chosen() -> Variant:
	var all := points()
	return to_world(all[at][part]) if at < all.size() and all[at][part] is Array else null


## All places or targets of a way with their times.
static func track(points_of_way: Array, of: String) -> Array:
	var places: Array[Vector3] = []
	var times: PackedFloat32Array = []
	var time := 0.0
	for point: Dictionary in points_of_way:
		time += float(point.wait)
		if point[of] is Array:
			places.append(to_world(point[of]))
			times.append(time)
	return [places, times]


## Length of the axes in the world, so that they always look alike.
func reach() -> float:
	var place: Variant = chosen()
	return editor.camera.global_position.distance_to(place) * 0.10 if place != null else 0.0


func _on_screen(place: Vector3) -> Vector2:
	return Vector2.INF if editor.camera.is_position_behind(place) else editor.camera.unproject_position(place)


func press(right: bool, _place: Vector3) -> void:
	if right:
		editor.use(EditorTool.Choose.new(editor))
		return
	var mouse := Pointer.at
	var place: Variant = chosen()
	_axis = -1
	if place != null:
		for i in 3:
			var from := _on_screen(place)
			var to := _on_screen(place + AXES[i] * reach())
			if from != Vector2.INF and to != Vector2.INF and from.distance_to(mouse) > NEAR and Geometry2D.get_closest_point_to_segment(mouse, from, to).distance_to(mouse) < NEAR * 0.7:
				_axis = i
	if _axis < 0:
		var best := NEAR
		var found := false
		var all := points()
		for i in all.size():
			for of: String in ["place", "target"]:
				if all[i][of] is Array:
					var away := _on_screen(to_world(all[i][of])).distance_to(mouse)
					if away < best:
						best = away
						found = true
						at = i
						part = of
		if not found:
			return
		editor.told_flight.emit()
	_held = true
	_changed = false
	_grip = _under_mouse() - (chosen() as Vector3)


## Where the mouse points to on the axis, or level with the point.
func _under_mouse() -> Vector3:
	var place: Vector3 = chosen()
	var from := editor.camera.project_ray_origin(Pointer.at)
	var ray := editor.camera.project_ray_normal(Pointer.at)
	if _axis < 0:
		var hit: Variant = Plane(Vector3.UP, place.y).intersects_ray(from, ray)
		# Close to the horizon a point would fly away.
		return hit if hit != null and from.distance_to(hit) < 3000.0 else place + _grip
	var axis := AXES[_axis]
	var across := axis.cross(ray)
	if across.length_squared() < 0.0004:
		return place + _grip
	return place + axis * (from - place).cross(ray).dot(across) / across.length_squared()


func move(_place: Vector3) -> void:
	if not _held:
		return
	var place := _under_mouse() - _grip
	place.x = clampf(place.x, -200.0, editor.world.side + 200.0)
	place.z = clampf(place.z, -editor.world.side - 200.0, 200.0)
	place.y = clampf(place.y, 0.0, 1500.0)
	points()[at][part] = from_world(place)
	_changed = true


func release(_right: bool) -> void:
	if _held and _changed:
		editor.use_flights()
	_held = false


func key(event: InputEventKey) -> bool:
	match event.physical_keycode:
		KEY_INSERT:
			insert()
		KEY_DELETE, KEY_BACKSPACE:
			remove()
		_:
			return false
	return true


## A new point after the chosen one: halfway to the next, or beyond the last.
func insert() -> void:
	var all := points()
	if at >= all.size():
		return
	var fresh := {"wait": 3.0, "place": null, "target": null}
	var begin := 0.0
	for i in at + 1:
		begin += float(all[i].wait)
	var last := at == all.size() - 1
	if not last:
		fresh.wait = float(all[at + 1].wait) / 2.0
	for of: String in ["place", "target"]:
		if not all[at][of] is Array:
			continue
		var here := to_world(all[at][of])
		if last:
			var way_on := Vector3(20.0, 0.0, 0.0)
			if at > 0 and all[at - 1][of] is Array:
				way_on = (here - to_world(all[at - 1][of])).limit_length(60.0)
			fresh[of] = from_world(here + way_on)
		else:
			var line := track(all, of)
			fresh[of] = from_world(Flight._along(line[0], line[1], begin + fresh.wait))
	if not last:
		all[at + 1].wait = fresh.wait
	all.insert(at + 1, fresh)
	at += 1
	editor.use_flights()
	editor.told_flight.emit()


## The last point of a way stays.
func remove() -> void:
	var all := points()
	if all.size() < 2 or at >= all.size():
		return
	if at + 1 < all.size():
		all[at + 1].wait = float(all[at].wait) + (float(all[at + 1].wait) if at > 0 else 0.0)
	all.remove_at(at)
	at = mini(at, all.size() - 1)
	if not all[at][part] is Array:
		part = "target" if part == "place" else "place"
	editor.use_flights()
	editor.told_flight.emit()


## Draws the ways on top of the picture.
class Ways extends Control:
	const COLOURS: Array[Color] = [Color(0.98, 0.80, 0.36), Color(0.50, 0.82, 0.98), Color(0.72, 0.92, 0.50), Color(0.98, 0.58, 0.48), Color(0.85, 0.66, 0.98)]
	var editor: MapEditor

	func _init(for_editor: MapEditor) -> void:
		editor = for_editor
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		set_anchors_preset(Control.PRESET_FULL_RECT)

	func _process(_delta: float) -> void:
		var wanted := editor.all_flights or editor.tool is FlightTool
		if visible != wanted:
			visible = wanted
		if visible:
			queue_redraw()

	func _draw() -> void:
		if editor.camera == null or editor.tool is ObjectViewer:
			return
		var tool := editor.tool as FlightTool
		for i in editor.flights.size():
			if editor.all_flights or tool and tool.way == i:
				_draw_way(editor.flights[i].points, COLOURS[i % COLOURS.size()], tool if tool and tool.way == i else null)

	func _line(from: Vector3, to: Vector3, colour: Color, wide := 1.5, dashed := false) -> void:
		if editor.camera.is_position_behind(from) or editor.camera.is_position_behind(to):
			return
		var a := editor.camera.unproject_position(from)
		var b := editor.camera.unproject_position(to)
		if dashed:
			draw_dashed_line(a, b, colour, wide, 6.0, true, true)
		else:
			draw_line(a, b, colour, wide, true)

	func _draw_way(points: Array, colour: Color, tool: FlightTool) -> void:
		var strong := tool != null
		for of: String in ["place", "target"]:
			var line := FlightTool.track(points, of)
			var places: Array[Vector3] = line[0]
			var times: PackedFloat32Array = line[1]
			var paint := colour if of == "place" else Color(colour.lerp(Color.WHITE, 0.35), 0.55)
			for i in places.size() - 1:
				var before := places[i]
				for step in 16:
					var now := Flight._along(places, times, lerpf(times[i], times[i + 1], (step + 1) / 16.0))
					_line(before, now, Color(paint, paint.a * (1.0 if strong else 0.6)), 2.5 if of == "place" else 1.5)
					before = now
		for i in points.size():
			for of: String in ["place", "target"]:
				if not points[i][of] is Array:
					continue
				var place := FlightTool.to_world(points[i][of])
				if editor.camera.is_position_behind(place):
					continue
				var here := editor.camera.unproject_position(place)
				var taken := strong and tool.at == i and tool.part == of
				# How high it is can be seen by the line down to the ground.
				_line(place, Vector3(place.x, editor.world.surface_at(place.x, place.z), place.z), Color(colour, 0.35), 1.0)
				if taken and points[i].place is Array and points[i].target is Array:
					_line(FlightTool.to_world(points[i].place), FlightTool.to_world(points[i].target), Color(1, 1, 1, 0.5), 1.0, true)
				if taken:
					for axis in 3:
						_line(place, place + FlightTool.AXES[axis] * tool.reach(), FlightTool.AXIS_COLOURS[axis], 3.5)
				var size := 8.0 if taken else 6.0
				if of == "place":
					draw_circle(here, size + 2.0, Color(0, 0, 0, 0.7), true, -1.0, true)
					draw_circle(here, size, Color.WHITE if taken else colour, true, -1.0, true)
				else:
					var turned := func(by: float) -> PackedVector2Array: return PackedVector2Array([here + Vector2(0, -by), here + Vector2(by, 0), here + Vector2(0, by), here + Vector2(-by, 0)])
					draw_colored_polygon(turned.call(size + 3.0), Color(0, 0, 0, 0.7))
					draw_colored_polygon(turned.call(size), Color.WHITE if taken else colour.lerp(Color.WHITE, 0.35))
				if strong:
					draw_string_outline(Look.bold, here + Vector2(12, -8), str(i + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, 5, Color(0, 0, 0, 0.8))
					draw_string(Look.bold, here + Vector2(12, -8), str(i + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Look.CREAM)
