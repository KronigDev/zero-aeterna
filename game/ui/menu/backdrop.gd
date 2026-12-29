class_name Backdrop
extends Node3D
## A town behind the menu that lives on by itself while the camera wanders slowly around it.

const PLACES: PackedStringArray = ["skirmishes/gallic_fields_3p", "skirmishes/acropolis_bay_2p", "skirmishes/punjab_2p", "skirmishes/sahel_4p", "skirmishes/magnetic_island_2p", "skirmishes/lorraine_plain_2p"]

var session := Session.new()

var _middle := Vector3.ZERO
var _turn := 0.0
var _age := 0.0


func _init() -> void:
	session.scenery = true
	set_process(false)


func begin(data: String, map := "") -> void:
	if map == "":
		var known := Array(PLACES).filter(func(m: String) -> bool: return not Maps.facts(m).is_empty())
		map = known.pick_random()
	var setup := MatchSetup.new()
	setup.kind = Maps.facts(map).get("Kind", "skirmish")
	setup.use_map(map)
	setup.watch(true)
	var what := {"map": map, "settings": JSON.stringify(setup.settings()), "viewer": -1}
	var preparation: RefCounted = ClassDB.instantiate("Preparation")
	preparation.begin(data, Maps.path_of(map), what.settings, PackedByteArray(), PackedByteArray(), true)
	while not preparation.finished():
		await get_tree().process_frame
	add_child(session)
	if await session.begin(data, preparation, what) != "":
		return
	var towns: Array = Array(session.stage.named("civil_centre"))
	await get_tree().process_frame
	var centre := Vector3(session.world.side / 2, 0, -session.world.side / 2)
	var places: Array = towns.map(func(id: int) -> Vector3: return session.stage.place_of(id))
	# At the edge of the map one would see that the world ends.
	places.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.distance_to(centre) < b.distance_to(centre))
	_middle = places[0] if not places.is_empty() else centre
	_turn = randf() * TAU
	_look()
	set_process(true)


func close() -> void:
	set_process(false)


func _process(delta: float) -> void:
	_age += delta
	_turn += delta * 0.018
	_look()


func _look() -> void:
	# The town stays right of the menu.
	var zoom := 104.0 + 16.0 * sin(_age * 0.05)
	var aside := Vector3(-20.0, 0, 6.0).rotated(Vector3.UP, _turn)
	session.camera.jump(_middle.x + aside.x, _middle.z + aside.z, zoom, deg_to_rad(29.0 + 3.0 * sin(_age * 0.037)), _turn)
