class_name TemplatesPage
extends Page
## Match setups that the player wants to use again.

signal taken

var _setup: MatchSetup
var _list := VBoxContainer.new()


func _init(for_windows: Windows, setup: MatchSetup) -> void:
	super(for_windows, Texts.of("setup.templates"), Vector2(620, 0))
	_setup = setup
	body.add_child(Page.scroll(_list, 380))
	body.add_child(Look.row([Look.space(), Look.button(Texts.of("setup.templates.save"), _store, "save")]))
	_fill()


func _fill() -> void:
	Look.clear(_list)
	_list.add_child(_line(Texts.of("setup.templates.usual"), func() -> void: _take(MatchSetup.new(_setup.online).store()), Callable()))
	var stored := Settings.table("templates")
	if stored.is_empty():
		_list.add_child(Look.label(Texts.of("setup.templates.none"), 17, Look.MUTED))
	for name: String in stored:
		_list.add_child(_line(name, func() -> void: _take(stored[name]), func() -> void:
			windows.ask(Texts.of("setup.templates.delete") % name, func() -> void:
				stored.erase(name)
				Settings.put("templates", stored)
				_fill())))


func _line(name: String, take: Callable, remove: Callable) -> Control:
	var button := Look.button(name, take)
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var row := Look.row([button], 6)
	if remove.is_valid():
		var slot := Slot.new(40)
		slot.show_sign("trash")
		slot.pressed.connect(remove)
		row.add_child(slot)
	return row


func _take(kept: Dictionary) -> void:
	_setup.recall(kept)
	taken.emit()
	windows.close()


func _store() -> void:
	windows.ask_text(Texts.of("setup.templates.name"), Maps.name_of(_setup.map), func(name: String) -> void:
		if name == "":
			return
		var stored := Settings.table("templates")
		stored[name] = _setup.store()
		Settings.put("templates", stored)
		_fill())
