class_name EditorTool
extends RefCounted
## What the mouse does in the map editor. All tools are kept in this file.

var editor: MapEditor
## Key of the text that explains the tool.
var hint := ""
## Shows the brush on the ground.
var has_brush := false
## The ground below the water counts, not its surface.
var dives := false


func _init(for_editor: MapEditor) -> void:
	editor = for_editor


func press(_right: bool, _place: Vector3) -> void:
	pass


func move(_place: Vector3) -> void:
	pass


func release(_right: bool) -> void:
	pass


## The wheel was turned, upwards if it is more than 0. Returns true if that was meant for the tool.
func wheel(_steps: float) -> bool:
	return false


## Called for every picture.
func tick(_delta: float) -> void:
	pass


## Returns true if the key was used.
func key(_event: InputEventKey) -> bool:
	return false


## Another tool takes over.
func stop() -> void:
	pass


static func flat(place: Vector3) -> Vector2:
	return Vector2(place.x, place.z)


## Chooses, moves and turns what stands on the map.
class Choose extends EditorTool:
	enum Hold { NONE, OBJECT, MOVING, BOX, TURNING }

	var _hold := Hold.NONE
	var _pressed := Vector2.ZERO
	var _last := Vector3.ZERO
	var _clicked := 0
	var _clicked_at := 0
	var _adds := false
	var _turned := 0.0

	func _init(for_editor: MapEditor) -> void:
		super(for_editor)
		hint = "editor.hint.choose"

	func press(right: bool, place: Vector3) -> void:
		var mouse := Pointer.at
		_pressed = mouse
		_last = place
		if right:
			if not editor.chosen.is_empty():
				_hold = Hold.TURNING
			return
		var id: int = editor.object_at(mouse)
		_adds = Input.is_key_pressed(KEY_SHIFT)
		if id == 0:
			_hold = Hold.BOX
			return
		var again := id == _clicked and Time.get_ticks_msec() - _clicked_at < Session.DOUBLE_CLICK
		_clicked = id
		_clicked_at = Time.get_ticks_msec()
		_hold = Hold.OBJECT
		if again:
			editor.choose_alike(id, not Input.is_key_pressed(KEY_CTRL))
		elif _adds:
			var now := editor.chosen.duplicate()
			if now.has(id):
				now.remove_at(now.find(id))
			else:
				now.append(id)
			editor.choose(now)
		elif not editor.chosen.has(id):
			editor.choose([id])

	func move(place: Vector3) -> void:
		var mouse := Pointer.at
		if _hold == Hold.OBJECT:
			if mouse.distance_to(_pressed) < 6.0:
				return
			_hold = Hold.MOVING
		match _hold:
			Hold.NONE:
				editor.stage.hover(PackedInt32Array([editor.object_at(mouse)]))
			Hold.MOVING:
				editor.workshop.move_by(editor.chosen, flat(place - _last))
				editor.show_objects()
			Hold.BOX:
				editor.show_box(Rect2(_pressed, mouse - _pressed).abs())
			Hold.TURNING:
				if editor.chosen.size() == 1:
					editor.workshop.turn_to(editor.chosen, place.x, place.z)
				else:
					var turn := (mouse.x - _pressed.x) * 0.01
					editor.workshop.turn_by(editor.chosen, turn - _turned, true)
					_turned = turn
				editor.show_objects()
		_last = place

	func release(_right: bool) -> void:
		var hold := _hold
		_hold = Hold.NONE
		_turned = 0.0
		match hold:
			Hold.MOVING, Hold.TURNING:
				editor.commit()
			Hold.BOX:
				editor.show_box(Rect2())
				var mouse := Pointer.at
				var area := Rect2(_pressed, mouse - _pressed).abs()
				var found: PackedInt32Array = editor.stage.objects_in(editor.camera, area) if area.size.length() > 6.0 else PackedInt32Array()
				if _adds:
					for id in editor.chosen:
						if not found.has(id):
							found.append(id)
				editor.choose(found)

	func key(event: InputEventKey) -> bool:
		if editor.chosen.is_empty():
			return false
		match event.physical_keycode:
			KEY_DELETE, KEY_BACKSPACE:
				editor.remove_chosen()
			KEY_BRACKETLEFT:
				editor.turn_chosen(-Placement.STEP)
			KEY_BRACKETRIGHT:
				editor.turn_chosen(Placement.STEP)
			_:
				var digit := event.physical_keycode - KEY_0
				if digit < 0 or digit > 8 or event.ctrl_pressed:
					return false
				editor.give_chosen(digit)
		return true

	func stop() -> void:
		editor.stage.hover(PackedInt32Array())
		editor.show_box(Rect2())


## Puts new objects on the map.
class Place extends EditorTool:
	var template := ""
	var _angle := PI * 3 / 4
	var _place := Vector3.ZERO
	var _held := false
	var _pressed := Vector2.ZERO
	## The next object gets this one, because it decides how it looks.
	var _number := 0

	func _init(for_editor: MapEditor, new_template: String) -> void:
		super(for_editor)
		hint = "editor.hint.place"
		template = new_template
		_vary()

	func _vary() -> void:
		if editor.random_turn:
			_angle = randf() * TAU
		dress()

	## Take the look that is wanted, or any.
	func dress() -> void:
		_number = editor.numbers_for(template, editor.player, editor.look)[0]

	func _show() -> void:
		editor.workshop.hold(template, editor.player, _place.x, _place.z, _angle, _number)
		editor.show_objects()

	func press(right: bool, place: Vector3) -> void:
		if right:
			editor.use(Choose.new(editor))
			return
		_held = true
		_place = place
		_pressed = Pointer.at
		_show()

	func move(place: Vector3) -> void:
		if not _held:
			_place = place
		elif Pointer.at.distance_to(_pressed) > 12.0:
			_angle = atan2(place.x - _place.x, -(place.z - _place.z))
		_show()

	func release(right: bool) -> void:
		if right or not _held:
			return
		_held = false
		editor.workshop.place(template, editor.player, _place.x, _place.z, _angle, _number)
		editor.commit()
		_vary()
		_show()

	func key(event: InputEventKey) -> bool:
		match event.physical_keycode:
			KEY_BRACKETLEFT:
				_angle -= Placement.STEP
			KEY_BRACKETRIGHT:
				_angle += Placement.STEP
			_:
				var digit := event.physical_keycode - KEY_0
				if digit < 0 or digit > 8 or event.ctrl_pressed:
					return false
				editor.player = digit
				dress()
				editor.told_player.emit()
		_show()
		return true

	func stop() -> void:
		editor.workshop.hold("", 0, 0.0, 0.0, 0.0, 0)
		editor.show_objects()


## Raises, lowers, smooths and flattens the ground.
class Shape extends EditorTool:
	var what := "raise"
	var _held := false
	var _right := false
	var _place := Vector3.ZERO
	var _level := 0.0

	func _init(for_editor: MapEditor, new_what: String) -> void:
		super(for_editor)
		what = new_what
		hint = "editor.hint." + what
		has_brush = true
		dives = true

	func press(right: bool, place: Vector3) -> void:
		if _held:
			return
		_held = true
		_right = right
		_place = place
		_level = place.y

	func move(place: Vector3) -> void:
		_place = place

	func tick(delta: float) -> void:
		if not _held:
			return
		var amount := editor.strength * minf(delta, 0.1)
		var how := what
		if what == "smooth" and _right:
			how = "roughen"
			amount *= 0.4
		elif what in ["raise", "ridge"] and _right:
			amount = -amount
		elif what in ["smooth", "flatten"]:
			amount *= 2.0
		if editor.workshop.shape(how, flat(_place), editor.radius, editor.square, amount, _level):
			editor.show_ground(true)

	func release(right: bool) -> void:
		if _held and right == _right:
			_held = false
			editor.commit()


## Paints the ground, or changes everything that looks alike.
class Paint extends EditorTool:
	var what := "paint"
	var _held := false
	var _right := false

	func _init(for_editor: MapEditor, new_what: String) -> void:
		super(for_editor)
		what = new_what
		hint = "editor.hint." + what
		has_brush = what == "paint"
		dives = true

	func press(right: bool, place: Vector3) -> void:
		if Input.is_key_pressed(KEY_SHIFT) or right and what != "paint":
			editor.take_texture(editor.workshop.texture_at(place.x, place.z))
			return
		_held = true
		_right = right
		_stroke(place)

	func move(place: Vector3) -> void:
		if _held and what == "paint":
			_stroke(place)

	func _stroke(place: Vector3) -> void:
		var done := false
		match what:
			"paint":
				done = editor.workshop.paint(flat(place), editor.radius, editor.square, editor.texture, not _right)
			"replace":
				done = editor.workshop.replace(flat(place), editor.texture)
			"fill":
				done = editor.workshop.fill(flat(place), editor.texture)
		if done:
			editor.show_ground(false)

	func release(_was_right: bool) -> void:
		if _held:
			_held = false
			editor.commit()


## Takes the height of a place for the water.
class Water extends EditorTool:
	func _init(for_editor: MapEditor) -> void:
		super(for_editor)
		hint = "editor.hint.water"
		dives = true

	func press(right: bool, place: Vector3) -> void:
		if not right:
			editor.set_environment("Water/WaterBody/Height", place.y)
			editor.commit()
		editor.use(Choose.new(editor))


## Puts copied things down.
class Paste extends EditorTool:
	var _text := ""
	var _ids: PackedInt32Array = []
	var _last := Vector3.ZERO

	func _init(for_editor: MapEditor, text: String, place: Vector3) -> void:
		super(for_editor)
		hint = "editor.hint.paste"
		_text = text
		_put(place)

	func _put(place: Vector3) -> void:
		_last = place
		_ids = editor.keep_looks(editor.workshop.paste(_text, place.x, place.z), JSON.parse_string(_text))
		editor.choose(_ids)
		editor.show_objects()

	func move(place: Vector3) -> void:
		editor.workshop.move_by(_ids, flat(place - _last))
		_last = place
		editor.show_objects()

	func press(right: bool, _place: Vector3) -> void:
		if right:
			editor.use(Choose.new(editor))
			return
		var ids := _ids
		_ids = []
		editor.commit()
		if Input.is_key_pressed(KEY_SHIFT):
			_put(_last)
		else:
			editor.use(Choose.new(editor))
			editor.choose(ids)

	func key(event: InputEventKey) -> bool:
		match event.physical_keycode:
			KEY_BRACKETLEFT:
				editor.workshop.turn_by(_ids, -Placement.STEP, true)
			KEY_BRACKETRIGHT:
				editor.workshop.turn_by(_ids, Placement.STEP, true)
			_:
				return false
		editor.show_objects()
		return true

	func stop() -> void:
		if not _ids.is_empty():
			editor.workshop.remove(_ids)
			editor.choose([])
			editor.show_objects()
