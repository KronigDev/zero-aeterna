class_name KeyPage
extends Page
## The keys of one action: up to four combinations, also with buttons of the mouse.

var _action := ""
var _keys: Array = []
## Which combination waits for a key, -1 if none.
var _waiting := -1
var _lines := VBoxContainer.new()
var _shared := Look.rich("", 16)


func _init(for_windows: Windows, action: String) -> void:
	super(for_windows, HotkeysPage.name_of(action), Vector2(600, 0))
	_action = action
	_keys = Hotkeys.combinations[action].duplicate()
	var about := HotkeysPage.tip_of(action)
	if about != "":
		body.add_child(Look.rich(Describe.faint(about), 17))
	_lines.add_theme_constant_override("separation", 6)
	body.add_child(_lines)
	body.add_child(_shared)
	body.add_child(HSeparator.new())
	var usual := Look.button(Texts.of("keys.usual"), func() -> void:
		_keys = Hotkeys.default_of(_action)
		_write(), "history")
	body.add_child(Look.row([usual, Look.space(), Look.button(Texts.of("keys.take"), func() -> void:
		Hotkeys.change(_action, _keys)
		windows.close()), Look.button(Texts.of("ask.cancel"), func() -> void: windows.close())]))
	_write()


func _write() -> void:
	_waiting = -1
	Look.clear(_lines)
	for i in mini(_keys.size() + 1, Hotkeys.MOST):
		var there := i < _keys.size()
		var button := Look.button(_words(i), _listen.bind(i), "" if there else "plus")
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var remove := Slot.new(38)
		remove.show_sign("trash")
		remove.visible = there
		remove.pressed.connect(func() -> void:
			_keys.remove_at(i)
			_write())
		Tips.attach(remove, Texts.of("keys.remove"))
		_lines.add_child(Look.row([button, remove]))
	var notes: PackedStringArray = []
	for text: String in _keys:
		var others := Array(Hotkeys.users(text, _action)).map(HotkeysPage.name_of)
		if not others.is_empty():
			notes.append(Texts.of("keys.shared.tip") % ["[b]%s[/b]" % Hotkeys.words(text).replace("[", "[lb]"), ", ".join(others)])
	_shared.text = Describe.faint("\n".join(notes))
	_shared.visible = not notes.is_empty()


func _words(at: int) -> String:
	return Hotkeys.words(_keys[at]) if at < _keys.size() else Texts.of("keys.add")


func _listen(at: int) -> void:
	_waiting = at
	_button(at).text = Texts.of("keys.press")


func _stop() -> void:
	_button(_waiting).text = _words(_waiting)
	_waiting = -1


func _button(at: int) -> Button:
	return _lines.get_child(at).get_child(0) as Button


func _input(event: InputEvent) -> void:
	if _waiting < 0:
		return
	if event is InputEventMouseButton:
		if event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT] and not (event.shift_pressed or event.ctrl_pressed or event.alt_pressed):
			# These two alone belong to the interface; a click elsewhere ends the waiting.
			if event.pressed:
				_stop()
			return
		get_viewport().set_input_as_handled()
		if event.pressed:
			_take(Hotkeys.combination(event))
	elif event is InputEventKey:
		get_viewport().set_input_as_handled()
		# A key like Shift alone counts when it is let go without another one.
		if event.echo or event.pressed == (event.keycode in Hotkeys.MODIFIERS.values()):
			return
		if event.keycode == KEY_ESCAPE and not _action.ends_with("cancel"):
			_stop()
		else:
			_take(Hotkeys.combination(event))


func _take(text: String) -> void:
	var before := _keys
	_keys = []
	for i in maxi(before.size(), _waiting + 1):
		var key: String = text if i == _waiting else before[i]
		if not key in _keys:
			_keys.append(key)
	_write()
