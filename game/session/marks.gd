class_name Marks
extends Node3D
## Rings around the selection and health bars above it.

const RING := preload("res://session/ring.gdshader")
const BAR := preload("res://session/bar.gdshader")

var _ground := ShaderMaterial.new()


func setup(stage: Node3D, heights: Texture2D, side: float) -> void:
	_ground.shader = RING
	_ground.set_shader_parameter("heights", heights)
	_ground.set_shader_parameter("side", side)
	_ground.render_priority = 2
	var circle: PackedVector2Array = []
	for i in 40:
		circle.append(Vector2.from_angle(i * TAU / 40.0))
	var bar := ShaderMaterial.new()
	bar.shader = BAR
	bar.set_shader_parameter("signs", preload("res://art/ui/bar_signs.png"))
	bar.render_priority = 10
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	stage.set_marks(_layer(_band(circle), _ground), _layer(_band(_rounded_square()), _ground), _layer(quad, bar))


static func material(from: Shader, heights: Texture2D, side: float, order: int) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.shader = from
	made.set_shader_parameter("heights", heights)
	made.set_shader_parameter("side", side)
	made.render_priority = order
	return made


## Circles with radius 1 for ranges.
func circles(corners: int, paint: ShaderMaterial) -> MultiMesh:
	var circle: PackedVector2Array = []
	for i in corners:
		circle.append(Vector2.from_angle(i * TAU / corners))
	return _layer(_band(circle), paint)


func _rounded_square() -> PackedVector2Array:
	var points: PackedVector2Array = []
	const ROUND := 0.12
	for corner in 4:
		var middle := Vector2(1 - ROUND, 1 - ROUND).rotated(corner * PI / 2)
		for i in 5:
			points.append(middle + Vector2.from_angle(corner * PI / 2 + i * PI / 8) * ROUND)
		# Points along the straight sides, so that long buildings follow the ground.
		var next := Vector2(1 - ROUND, 1 - ROUND).rotated((corner + 1) * PI / 2) + Vector2.from_angle((corner + 1) * PI / 2) * ROUND
		var last := points[-1]
		for i in range(1, 8):
			points.append(last.lerp(next, i / 8.0))
	return points


## A closed band along an outline. The shader moves both edges apart along the normal.
func _band(outline: PackedVector2Array) -> ArrayMesh:
	var points: PackedVector3Array = []
	var normals: PackedVector3Array = []
	var uvs: PackedVector2Array = []
	var indices: PackedInt32Array = []
	var count := outline.size()
	for i in count + 1:
		var at := outline[i % count]
		var along := (outline[(i + 1) % count] - outline[(i - 1 + count) % count]).normalized()
		for edge in 2:
			points.append(Vector3(at.x, 0, at.y))
			normals.append(Vector3(along.y, 0, -along.x))
			uvs.append(Vector2(i / float(count), edge))
		if i < count:
			indices.append_array([i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 2, i * 2 + 1, i * 2 + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _layer(mesh: Mesh, material: Material) -> MultiMesh:
	var layer := MultiMesh.new()
	layer.transform_format = MultiMesh.TRANSFORM_3D
	layer.use_colors = true
	layer.use_custom_data = true
	layer.mesh = mesh
	layer.visible_instance_count = 0
	var node := MultiMeshInstance3D.new()
	node.multimesh = layer
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-1e4, -1e3, -1e4), Vector3(2e4, 2e3, 2e4))
	add_child(node)
	return layer


## A glowing pillar over a place that somebody points at. It fades after a few seconds.
func flare(place: Vector3, colour: Color) -> void:
	var beam := MeshInstance3D.new()
	var card := QuadMesh.new()
	card.size = Vector2.ONE
	beam.mesh = card
	var light := ShaderMaterial.new()
	light.shader = preload("res://session/flare.gdshader")
	light.render_priority = 12
	beam.material_override = light
	var lasts := maxf(Settings.number("flare_seconds"), 1.0)
	_add_signal(beam, place, colour, lasts, 5.0)
	# Rings that close in on the place, one after the other.
	for i in maxi(int(lasts / 1.1), 1):
		var ring := MeshInstance3D.new()
		var plate := PlaneMesh.new()
		plate.size = Vector2(26, 26)
		plate.subdivide_width = 8
		plate.subdivide_depth = 8
		ring.mesh = plate
		ring.material_override = material(Lines.TARGET, _ground.get_shader_parameter("heights"), _ground.get_shader_parameter("side"), 3)
		get_tree().create_timer(i * 1.1).timeout.connect(_add_signal.bind(ring, place, colour, 1.1, 1.0))


func _add_signal(what: MeshInstance3D, place: Vector3, colour: Color, lasts: float, oldest: float) -> void:
	what.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	what.extra_cull_margin = 80.0
	add_child(what)
	what.global_position = place
	what.set_instance_shader_parameter("colour", colour.lightened(0.15))
	var course := what.create_tween()
	course.tween_method(func(age: float) -> void: what.set_instance_shader_parameter("age", age), 0.0, oldest, lasts)
	course.tween_callback(what.queue_free)
