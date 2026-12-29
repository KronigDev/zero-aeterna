class_name Lines
extends Node3D
## Everything that is drawn onto the ground during a match: borders of the land, ways to rally points with their flags,
## ranges of whatever is selected, and a short sign where an order leads.

const LINE := preload("res://session/line.gdshader")
const TARGET := preload("res://session/target.gdshader")
const FLAG := "props/special/common/waypoint_flag_factions"
const CIRCLE := 160
const MOST_RANGES := 60
const RALLY_EVERY := 0.4
const TARGET_LASTS := 0.75
const ATTACK := Color("ff4a2e")
const AURA := Color("f2c84b")
const HEAL := Color("5fe07a")
## Colours of the sign for the sorts of orders.
const SIGNS := {"attack": ATTACK, "capture": ATTACK, "attack_move": ATTACK, "focus_fire": ATTACK, "heal": HEAL, "move": Color("fff3d0"), "marker": Color("fff3d0"), "patrol": Color("fff3d0"), "rally": Color("8fd0ff")}

var _session: Session
var _borders := MeshInstance3D.new()
var _ways := MeshInstance3D.new()
var _border_paint: ShaderMaterial
var _way_paint: ShaderMaterial
var _target_paint: ShaderMaterial
var _version := -1
var _rally_age := 0.0
var _flags: Array[Node3D] = []
var _circles: MultiMesh
## What has a range: [id or 0, place if there is no id, radius, colour]
var _ranges: Array[Array] = []
var _targets: Array[MeshInstance3D] = []


func setup(session: Session, heights: Texture2D, side: float) -> void:
	_session = session
	_border_paint = Marks.material(LINE, heights, side, 1)
	_way_paint = Marks.material(LINE, heights, side, 2)
	_way_paint.set_shader_parameter("way", true)
	_target_paint = Marks.material(TARGET, heights, side, 3)
	for pair: Array in [[_borders, _border_paint], [_ways, _way_paint]]:
		pair[0].material_override = pair[1]
		pair[0].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# The points lie at height 0, the shader raises them.
		pair[0].custom_aabb = AABB(Vector3(0, -500, -side), Vector3(side, 1500, side))
		add_child(pair[0])
	var round_paint := Marks.material(Marks.RING, heights, side, 1)
	round_paint.set_shader_parameter("width", 5.0)
	round_paint.set_shader_parameter("glows", true)
	_circles = session.marks.circles(CIRCLE, round_paint)
	session.selection.changed.connect(refresh)
	session.orders.given.connect(_on_given)
	recolour(session.colours())


func recolour(colours: PackedColorArray) -> void:
	var list := colours.duplicate()
	list.resize(16)
	_border_paint.set_shader_parameter("colours", list)
	_way_paint.set_shader_parameter("colours", list)


## A turn is over.
func refresh() -> void:
	var version: int = _session.game.land_version(_session.stage)
	if version != _version:
		_version = version
		_borders.mesh = _mesh(_session.game.borders())
	_find_ranges()
	_rally_age = 0.0


static func _mesh(from: Dictionary) -> ArrayMesh:
	if not from.has("points"):
		return null
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = from.points
	arrays[Mesh.ARRAY_NORMAL] = from.normals
	arrays[Mesh.ARRAY_TEX_UV] = from.uvs
	arrays[Mesh.ARRAY_TEX_UV2] = from.marks
	arrays[Mesh.ARRAY_INDEX] = from.indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _process(delta: float) -> void:
	_rally_age -= delta
	if _rally_age <= 0.0:
		_rally_age = RALLY_EVERY
		_draw_ways()
	_draw_ranges()
	for target: MeshInstance3D in _targets.duplicate():
		var age: float = target.get_meta("age") + delta / TARGET_LASTS
		target.set_meta("age", age)
		target.set_instance_shader_parameter("age", age)
		if age >= 1.0:
			_targets.erase(target)
			target.queue_free()


# Rally points


func _draw_ways() -> void:
	var ids: PackedInt32Array = []
	var viewer: int = _session.game.viewer()
	for id in _session.selection.ids:
		var facts := _session.facts(id)
		if not (facts.get("rally", []) as Array).is_empty() and (viewer < 0 or facts.get("owner", -1) == viewer):
			ids.append(id)
	var drawn: Dictionary = _session.game.rally_lines(ids) if not ids.is_empty() else {}
	_ways.mesh = _mesh(drawn)
	var ends: PackedVector3Array = drawn.get("ends", PackedVector3Array())
	while _flags.size() > ends.size():
		_flags.pop_back().queue_free()
	for i in ends.size():
		if i >= _flags.size():
			var owner: int = _session.facts(ids[i]).owner
			var flag := _session.content.figure(FLAG, _session.colours()[owner])
			add_child(flag)
			_flags.append(flag)
		_flags[i].position = ends[i]


# Ranges


func _find_ranges() -> void:
	_ranges.clear()
	for id in _session.selection.ids:
		if _ranges.size() >= MOST_RANGES:
			break
		_add_ranges(_session.facts(id), id, Vector3.ZERO)


func _add_ranges(facts: Dictionary, id: int, place: Vector3) -> void:
	var classes: PackedStringArray = facts.get("classes", PackedStringArray())
	if Settings.on("attack_range") and ("Structure" in classes or "Siege" in classes or "Warship" in classes):
		for attack: Dictionary in facts.get("attacks", []):
			if attack.form == "ranged":
				_ranges.append([id, place, attack.max, ATTACK])
	if Settings.on("aura_range"):
		for aura: Dictionary in facts.get("auras", []):
			if aura.radius > 0:
				_ranges.append([id, place, float(aura.radius), AURA])
	if Settings.on("heal_range") and facts.has("heal"):
		_ranges.append([id, place, facts.heal.range, HEAL])


func _draw_ranges() -> void:
	var shown := _ranges
	var planned := _session.placement
	if planned.active() and planned.state < Placement.State.WALL_START and not planned.planned_at.is_empty():
		_ranges = []
		_add_ranges(planned.planned_at.facts, 0, planned.planned_at.place)
		var both := shown + _ranges
		_ranges = shown
		shown = both
	var count := mini(shown.size(), MOST_RANGES)
	if _circles.instance_count < count:
		_circles.instance_count = MOST_RANGES
	for i in count:
		var place: Vector3 = _session.stage.place_of(shown[i][0]) if shown[i][0] > 0 else shown[i][1]
		_circles.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(shown[i][2], 1.0, shown[i][2])), Vector3(place.x, 0, place.z)))
		_circles.set_instance_color(i, Color(shown[i][3], 0.8))
	_circles.visible_instance_count = count


# Targets


func _on_given(kind: String, _ids: PackedInt32Array, place: Vector3) -> void:
	if kind in ["unset_rally", "remove_guard", "cancel_trade"]:
		return
	var plane := PlaneMesh.new()
	plane.size = Vector2(7, 7)
	plane.subdivide_width = 7
	plane.subdivide_depth = 7
	var target := MeshInstance3D.new()
	target.mesh = plane
	target.material_override = _target_paint
	target.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	target.extra_cull_margin = 60.0
	target.set_meta("age", 0.0)
	add_child(target)
	target.position = place
	target.set_instance_shader_parameter("colour", SIGNS.get(kind, AURA))
	target.set_instance_shader_parameter("age", 0.0)
	_targets.append(target)
