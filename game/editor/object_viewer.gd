class_name ObjectViewer
extends EditorTool
## Looks at one thing from all sides, with everything that it can do. As long as that the map is out of sight.

const NEAREST := 1.5

var template := ""
var look := 0
var act := "idle"
## 1 is the usual speed, 0 stands still.
var pace := 1.0
var ground := true
var camera := Camera3D.new()

var _disc := MeshInstance3D.new()
var _middle := Vector3.ZERO
var _turn := 0.6
var _tilt := 0.35
var _distance := 10.0
var _farthest := 40.0
var _held := false
var _last := Vector2.ZERO


func _init(for_editor: MapEditor, new_template: String, new_look := 0) -> void:
	super(for_editor)
	hint = "editor.hint.view"
	camera.fov = 45.0
	camera.near = 0.2
	camera.far = 2000.0
	editor.world.add_child(camera)
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color(0.40, 0.37, 0.31)
	stone.roughness = 1.0
	_disc.material_override = stone
	editor.world.add_child(_disc)
	editor.world.show_land(false)
	# Plants and flags ask for the ground, and there is none here.
	var flat := Image.create_empty(2, 2, false, Image.FORMAT_RF)
	RenderingServer.global_shader_parameter_set("land", ImageTexture.create_from_image(flat))
	RenderingServer.global_shader_parameter_set("water_level", -100.0)
	editor.camera.set_process(false)
	editor.camera.set_process_unhandled_input(false)
	camera.make_current()
	take(new_template, new_look)


## Look at something else.
func take(new_template: String, new_look := 0) -> void:
	template = new_template
	look = new_look
	act = "idle"
	var figures: Figures = editor.content.figures
	var actor := _actor()
	var size: Vector2 = figures.extent(actor[0], actor[1]) * float(figures.recipe(actor[0]).get("scale", 1.0)) if figures.knows(actor[0]) else Vector2.ZERO
	# Creatures are put together from pieces whose own sizes say little.
	size = size.max(editor.workshop.size_of(template, editor.player)).max(Vector2(0.4, 0.4))
	_middle = Vector3(editor.world.side / 2, size.y * 0.5, -editor.world.side / 2)
	var reach := maxf(size.x, size.y * 0.6)
	_distance = reach * 3.4 + 1.0
	_farthest = reach * 12.0 + 10.0
	var disc := CylinderMesh.new()
	disc.top_radius = size.x * 1.5 + 0.8
	disc.bottom_radius = disc.top_radius
	disc.height = 0.12 + reach * 0.02
	disc.radial_segments = 96
	_disc.mesh = disc
	_disc.position = Vector3(_middle.x, -disc.height / 2, _middle.z)
	_place_camera()
	show()


func show() -> void:
	_disc.visible = ground
	var number := editor.numbers_for(template, editor.player, look)[0]
	var carries := act.begins_with("carry.")
	editor.workshop.show_alone(template, editor.player, number, "walk" if carries else act, act.trim_prefix("carry.") if carries else "")
	editor.show_objects()


## The actor that is shown and which of its looks.
func _actor() -> Array:
	var bodies: PackedStringArray = editor.workshop.bodies(template, editor.player)
	var looks := editor.looks_of(template, editor.player)
	var left := look
	for i in bodies.size():
		if left < looks[i]:
			return [bodies[i], left]
		left -= looks[i]
	return ["", 0]


## Everything that it can do: acts, `carry.` with a load, and `death`. What looks the same is there only once.
func movements() -> PackedStringArray:
	var figures: Figures = editor.content.figures
	var stance: Dictionary = figures.stance(figures.recipe(_actor()[0]).get("stance", ""))
	var clips: Dictionary = stance.get("clips", {})
	var parts: Dictionary = stance.get("act_parts", {})
	var found: PackedStringArray = ["idle"]
	var known := [[clips.get("idle"), parts.get("idle")]]
	for name: String in clips:
		var sight := [clips[name], parts.get(name)]
		if not known.has(sight):
			known.append(sight)
			found.append(name)
	for good: String in stance.get("carrying", {}):
		found.append("carry." + good)
	if not stance.get("death", []).is_empty():
		found.append("death")
	return found


func _place_camera() -> void:
	camera.basis = Basis(Vector3.UP, _turn) * Basis(Vector3.RIGHT, -_tilt)
	camera.position = _middle + camera.basis.z * _distance


func press(_right: bool, _place: Vector3) -> void:
	_held = true
	_last = Pointer.at


func move(_place: Vector3) -> void:
	if not _held:
		return
	var by := Pointer.at - _last
	_last = Pointer.at
	_turn -= by.x * 0.008
	_tilt = clampf(_tilt + by.y * 0.006, 0.03, 1.5)
	_place_camera()


func release(_right: bool) -> void:
	_held = false


func wheel(steps: float) -> bool:
	_distance = clampf(_distance * pow(0.88, steps), NEAREST, _farthest)
	_place_camera()
	return true


func stop() -> void:
	editor.workshop.show_map()
	editor.world.show_land(true)
	editor.camera.set_process(true)
	editor.camera.set_process_unhandled_input(true)
	editor.camera.make_current()
	camera.queue_free()
	_disc.queue_free()
	RenderingServer.global_shader_parameter_set("land", editor.world.height_texture)
	RenderingServer.global_shader_parameter_set("water_level", editor.world.water_height)
	editor.present()
