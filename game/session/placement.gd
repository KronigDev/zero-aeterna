class_name Placement
extends Node3D
## Shows where a new building or wall would stand until the player has found a place for it.

const GHOST := preload("res://session/ghost.gdshader")
const STEP := PI / 12

enum State { NONE, MOVING, PRESSED, TURNING, WALL_START, WALL }

signal finished

var state := State.NONE
var kind := ""
## Text next to the mouse: what is wrong, or ranges and prices.
var tip := ""
var valid := false
## Facts and place of the building that is being placed, for its ranges.
var planned_at := {}

var _session: Session
var _facts := {}
var _angle := 0.0
var _place := Vector3.ZERO
var _start := Vector3.ZERO
var _pressed_at := Vector2.ZERO
var _result := {}
var _ghosts: Array[Node3D] = []
var _materials: Array[ShaderMaterial] = []


func setup(session: Session) -> void:
	_session = session
	for error in 2:
		var material := ShaderMaterial.new()
		material.shader = GHOST
		material.set_shader_parameter("tint", Color(1.0, 0.13, 0.06, 0.62) if error else Color(0.62, 0.9, 1.0, 0.24))
		_materials.append(material)


func active() -> bool:
	return state != State.NONE


func begin(new_kind: String) -> void:
	cancel()
	var facts: Dictionary = _session.game.kind(new_kind, _session.game.viewer())
	var limit: Dictionary = facts.get("limit", {})
	if not limit.is_empty() and limit.have >= limit.most:
		return
	kind = new_kind
	_facts = facts
	_angle = -PI * 3 / 4
	state = State.WALL_START if not _session.game.wall_set(kind).is_empty() else State.MOVING
	follow(_session.pointed_at())


func cancel() -> void:
	state = State.NONE
	planned_at = {}
	tip = ""
	_show([])
	finished.emit()


func turn(by: float) -> void:
	_angle += by * STEP
	_refresh()


## The mouse points at another place.
func follow(place: Vector3) -> void:
	match state:
		State.MOVING, State.WALL_START, State.WALL:
			_place = place
		State.PRESSED:
			if Pointer.at.distance_to(_pressed_at) >= Settings.number("drag_distance"):
				state = State.TURNING
		State.TURNING:
			_angle = atan2(place.x - _place.x, -(place.z - _place.z))
	_refresh()


## Repeat the check, because money, people and buildings change all the time.
func _refresh() -> void:
	if state == State.NONE:
		return
	if state == State.WALL_START or state == State.WALL:
		_plan_wall()
		return
	if _session.lacking_text(_facts.get("cost", PackedFloat32Array())) != "":
		# Somebody or something else has used up the money.
		cancel()
		return
	var snaps := Settings.on("snap") != Hotkeys.pressed("snap")
	_result = _session.game.suggest(kind, _place, _angle, snaps and state != State.TURNING)
	if _result.is_empty():
		return
	valid = _result.problem == ""
	tip = _session.words(_result.problem)
	if valid:
		for attack: Dictionary in _facts.attacks:
			if attack.form == "ranged":
				tip = tr("placement.range") % roundi(attack.max)
	planned_at = {"facts": _facts, "place": _result.place}
	_show([{"kind": kind, "place": _result.place, "angle": _result.angle, "fits": valid}])


func _plan_wall() -> void:
	_result = _session.game.plan_wall(kind, _start if state == State.WALL else _place, _place, _angle)
	var pieces: Array = _result.get("pieces", [])
	valid = not pieces.is_empty()
	for piece: Dictionary in pieces:
		valid = valid and piece.fits
	tip = ""
	if state == State.WALL and pieces.size() > 1:
		tip = _session.price_text(_result.cost)
		var lacking := _session.lacking_text(_result.cost)
		if lacking != "":
			tip += "\n" + lacking
	_show(pieces)


## Left button. Returns true if the click was used.
func press() -> void:
	match state:
		State.MOVING:
			_pressed_at = Pointer.at
			state = State.PRESSED
			if not _result.is_empty():
				# Keep what it has snapped to.
				_place = _result.place
				_angle = _result.angle
		State.WALL_START:
			_start = _place
			state = State.WALL
		State.WALL:
			_place_wall()


func release() -> void:
	if state != State.PRESSED and state != State.TURNING:
		return
	state = State.MOVING
	_refresh()
	if not valid:
		_session.sound("invalid_building_placement")
		return
	var queued := Hotkeys.pressed("queue")
	var one := Hotkeys.pressed("order_one")
	var ids := _builders(one)
	_session.orders.send({"Construct": {"ids": ids, "kind": kind, "place": {"x": _result.x, "z": _result.z}, "angle": _result.angle, "go_on": true, "queued": queued, "front": Hotkeys.pressed("front"), "formation": Orders.LOOSE}})
	_session.orders.given.emit("build", ids, _result.place)
	if not queued and not one or _session.selection.ids.is_empty():
		cancel()


## Who builds: everybody, or with the key for single orders only one who can, and who then leaves the selection.
func _builders(one: bool) -> PackedInt32Array:
	if one:
		for id in _session.selection.ids:
			if kind in _session.facts(id).get("builds", PackedStringArray()):
				return _session.orders.take_one(id)
	return _session.selection.packed()


func _place_wall() -> void:
	var pieces: Array = _result.get("pieces", [])
	if not valid or pieces.size() < 2:
		tip = tr("placement.no_wall")
		_session.sound("invalid_building_placement")
		return
	var queued := Hotkeys.pressed("queue")
	if _session.lacking_text(_result.cost) != "":
		_session.sound("invalid_building_placement")
		return
	var list := []
	for piece: Dictionary in pieces:
		list.append({"kind": piece.kind, "place": {"x": piece.x, "z": piece.z}, "angle": piece.angle, "is_tower": piece.tower})
	var ids := _builders(Hotkeys.pressed("order_one"))
	_session.orders.send({"Wall": {"ids": ids, "pieces": list, "start": _result.start if _result.start > 0 else null, "end": _result.end if _result.end > 0 else null, "go_on": true, "queued": queued}})
	_session.orders.given.emit("build", ids, _place)
	if queued:
		_start = _place
	else:
		cancel()


func _show(pieces: Array) -> void:
	while _ghosts.size() > pieces.size():
		_ghosts.pop_back().queue_free()
	for i in pieces.size():
		var piece: Dictionary = pieces[i]
		if i >= _ghosts.size() or _ghosts[i].get_meta("kind") != piece.kind:
			var actor: String = _session.game.kind(piece.kind, _session.game.viewer()).get("actor", "")
			var node: Node3D = _session.content.figure(actor, _session.game.player(maxi(_session.game.viewer(), 0)).colour)
			node.set_meta("kind", piece.kind)
			add_child(node)
			if i < _ghosts.size():
				_ghosts[i].queue_free()
				_ghosts[i] = node
			else:
				_ghosts.append(node)
		_ghosts[i].position = piece.place
		_ghosts[i].rotation.y = -(piece.angle + PI)
		(_ghosts[i] as MultiMeshInstance3D).material_overlay = _materials[0 if piece.fits else 1]
