class_name Effects
extends RefCounted
## Knows which fires, smoke and weather belong to which things.

const FOLDER := "res://art/effects/"
const SAND := {"box": Vector3(104, 12, 104), "speed": Vector3(17, 0, 6), "sway": 0.3, "size": Vector2(0.035, 0.07), "stretch": 0.14, "colour": Color(1.0, 0.95, 0.80, 0.5), "bright": 1.15, "smallest": 0.8, "streak": 1.0, "low": 7.0, "gusts": 1.0, "near": Vector2(8, 24)}
const RED_SAND := {"box": Vector3(104, 12, 104), "speed": Vector3(17, 0, 6), "sway": 0.3, "size": Vector2(0.035, 0.07), "stretch": 0.14, "colour": Color(1.0, 0.80, 0.62, 0.5), "bright": 1.1, "smallest": 0.8, "streak": 1.0, "low": 7.0, "gusts": 1.0, "near": Vector2(8, 24)}
## Everything that falls, flies or glows in thousands: how many, reach upwards, and values for the shader.
const WEATHER := {
	"particle/rain_shower": [3200, 80.0, {"box": Vector3(100, 80, 100), "speed": Vector3(-5, -46, 2), "size": Vector2(0.05, 0.08), "stretch": 0.036, "cell": 3.0, "colour": Color(0.80, 0.87, 0.95, 0.40), "bright": 1.1, "rings": 0.22, "smallest": 0.8, "streak": 1.0, "near": Vector2(14, 40)}],
	"particle/snow_mist": [2400, 80.0, {"box": Vector3(100, 80, 100), "speed": Vector3(1.6, -4.2, 0.8), "sway": 1.6, "size": Vector2(0.14, 0.26), "cell": 4.0, "colour": Color(0.84, 0.90, 0.98, 0.95), "bright": 1.0, "smallest": 1.6, "near": Vector2(6, 20)}],
	"particle/snow_storm": [2800, 80.0, {"box": Vector3(100, 80, 100), "speed": Vector3(-15, -9, -7), "sway": 1.2, "size": Vector2(0.14, 0.28), "stretch": 0.02, "cell": 4.0, "colour": Color(0.84, 0.90, 0.98, 0.9), "bright": 1.0, "smallest": 1.6, "near": Vector2(6, 20)}],
	"particle/dust_storm": [3000, 14.0, SAND],
	"particle/dust_storm_red": [3000, 14.0, RED_SAND],
	"particle/dust_storm_reddish": [3000, 14.0, RED_SAND],
	"particle/fireflies": [70, 8.0, {"box": Vector3(40, 6, 40), "speed": Vector3(0.25, 0.05, -0.2), "sway": 1.4, "size": Vector2(0.12, 0.22), "colour": Color(0.95, 1.0, 0.45, 1), "bright": 4.0, "glow": 1.0, "blink": 1.0, "smallest": 1.6}],
	"particle/fireflies_02": [150, 14.0, {"box": Vector3(40, 13, 40), "speed": Vector3(0.2, 0.1, -0.25), "sway": 1.8, "size": Vector2(0.10, 0.20), "colour": Color(1.0, 0.72, 0.28, 1), "bright": 4.0, "glow": 1.0, "blink": 0.7, "smallest": 1.6}],
}

static var _carriers := {}
static var _material: ShaderMaterial
static var _weather := {}
static var _quads := {}
static var _wake: ShaderMaterial


## Teach a stage all effects.
static func prepare(stage: Node3D) -> void:
	if _carriers.is_empty():
		_carriers = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + "carriers.json"))
		_material = ShaderMaterial.new()
		_material.shader = preload("res://world/effects.gdshader")
		for sheet: String in ["puffs", "flames", "specks"]:
			_material.set_shader_parameter(sheet, load(FOLDER + sheet + ".png"))
	var problem: String = stage.set_effects(FileAccess.get_file_as_string(FOLDER + "effects.json"), quads(1), _material)
	if problem != "":
		push_error("Effects: " + problem)
	if _wake == null:
		_wake = ShaderMaterial.new()
		_wake.shader = preload("res://world/wake.gdshader")
		_wake.render_priority = -10
	var strip := PlaneMesh.new()
	strip.size = Vector2(2, 2)
	strip.subdivide_width = 1
	stage.set_wakes(strip, _wake)


## The sun of this landscape shines on smoke and dust too.
static func light(world: World) -> void:
	var sun: DirectionalLight3D = world.get_node_or_null("Sun")
	if sun == null or _material == null:
		return
	var colour := sun.light_color.srgb_to_linear() * sun.light_energy
	_material.set_shader_parameter("sunlight", Vector3(colour.r, colour.g, colour.b))
	_material.set_shader_parameter("to_sun", sun.global_basis.z.normalized())
	_wake.set_shader_parameter("daylight", Vector3(colour.r, colour.g, colour.b) * 0.6)
	_wake.set_shader_parameter("foam_pattern", world.water_material().get_shader_parameter("foam_pattern"))


## So many squares in one mesh; the shader puts them where they belong.
static func quads(count: int) -> ArrayMesh:
	if _quads.has(count):
		return _quads[count]
	var points: PackedVector3Array = []
	var corners: PackedInt32Array = []
	for i in count:
		points.append_array([Vector3(-1, 1, 0), Vector3(1, 1, 0), Vector3(-1, -1, 0), Vector3(1, -1, 0)])
		corners.append_array([i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_INDEX] = corners
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_quads[count] = mesh
	return mesh


## Effects for one look of an actor. `marks` tells where it burns and where its smoke comes out.
static func of(actor: String, marks: Dictionary) -> Array:
	var found := []
	var fires: PackedVector4Array = marks.get("fires", PackedVector4Array())
	var outlets: PackedVector3Array = marks.get("outlets", PackedVector3Array())
	for fire in fires:
		var place := Vector3(fire.x, fire.y - 0.05, fire.z)
		if fire.w < 0.24:
			found.append({"effect": "fire.torch", "place": place, "size": fire.w / 0.16})
		elif fire.w < 0.8:
			found.append({"effect": "fire.small", "place": place, "size": fire.w / 0.36})
		elif fire.w < 1.5:
			found.append({"effect": "fire.camp", "place": place, "size": fire.w / 0.8})
		else:
			found.append({"effect": "fire.large", "place": place, "size": fire.w / 1.8})
	for pattern: String in _carriers:
		if not actor.match(pattern):
			continue
		for entry: Array in _carriers[pattern]:
			var places: PackedVector3Array = [Vector3.ZERO]
			if entry[1] is Array:
				places = [Vector3(entry[1][0], entry[1][1], entry[1][2])]
			elif entry[1] == "outlets":
				# Only what has a chimney or a roof; an open fire smokes anyway.
				places = []
				for i in outlets.size():
					if outlets[i].y > fires[i].y + 0.5 and fires[i].w > 0.24:
						places.append(outlets[i])
			elif entry[1] == "summit":
				places = [marks.get("summit", Vector3.ZERO) - Vector3(0, 0.3, 0)]
			for place in places:
				found.append({"effect": entry[0], "place": place, "size": 1.0})
		break
	return found


## Give the stage something that only consists of an effect. False if there is none for it.
static func add_air(stage: Node3D, actor: String) -> bool:
	if WEATHER.has(actor):
		var entry: Array = WEATHER[actor]
		if not _weather.has(actor):
			var material := ShaderMaterial.new()
			material.shader = preload("res://world/weather.gdshader")
			material.set_shader_parameter("specks", load(FOLDER + "specks.png"))
			for key: String in entry[2]:
				material.set_shader_parameter(key, entry[2][key])
			_weather[actor] = material
		stage.add_model(actor, [quads(entry[0])] as Array[Mesh], _weather[actor], {"distances": PackedFloat32Array([420.0]), "radius": 72.0, "height": entry[1], "shadow": -1, "effects": of(actor, {})})
	else:
		var found := of(actor, {})
		if found.is_empty():
			return false
		var wide: float = {"cloud": 150.0, "smoke.volcano": 180.0}.get(found[0].effect, 45.0)
		stage.add_model(actor, [] as Array[Mesh], null, {"radius": wide, "height": 4.0, "shadow": -1, "effects": found})
	stage.add_look(actor, {"models": [actor]})
	return true
