class_name MainMenu
extends Control
## The first thing one sees: the menu in front of a living town.

var windows := Windows.new()

var _buttons := VBoxContainer.new()
var _more := PanelContainer.new()
var _more_list := VBoxContainer.new()
var _open := ""
var _entries := {}
## The evening before the battle, until the living town is ready.
var _curtain := TextureRect.new()


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Look.theme()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_curtain.texture = load("res://art/ui/splash_back.webp")
	_curtain.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_curtain.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_curtain.set_anchors_preset(Control.PRESET_FULL_RECT)
	_curtain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_curtain)
	var shade := TextureRect.new()
	var gradient := Gradient.new()
	gradient.set_color(0, Color(0.05, 0.03, 0.02, 0.82))
	gradient.set_color(1, Color(0.05, 0.03, 0.02, 0.0))
	var paint := GradientTexture2D.new()
	paint.gradient = gradient
	paint.fill_to = Vector2(1, 0)
	shade.texture = paint
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	shade.offset_right = 760
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)

	var logo := Look.column([_shining(Look.label("Zero", 76, Look.GOLD, Look.head)), _shining(Look.label("Aeterna", 76, Look.GOLD, Look.head))], -34)
	logo.position = Vector2(56, 28)
	add_child(logo)

	var panel := PanelContainer.new()
	panel.position = Vector2(56, 252)
	panel.custom_minimum_size.x = 340
	_buttons.add_theme_constant_override("separation", 7)
	panel.add_child(_buttons)
	add_child(panel)
	_more.position = Vector2(404, 252)
	_more.custom_minimum_size.x = 310
	_more.visible = false
	_more_list.add_theme_constant_override("separation", 7)
	_more.add_child(_more_list)
	add_child(_more)

	var version := Look.label("Zero Aeterna %s" % ProjectSettings.get_setting("application/config/version", ""), 15, Color(Look.CREAM, 0.7))
	version.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	version.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	version.grow_vertical = Control.GROW_DIRECTION_BEGIN
	version.offset_right = -18
	version.offset_bottom = -12
	add_child(version)
	add_child(windows)
	build()


static func _shining(label: Label) -> Label:
	label.add_theme_color_override("font_outline_color", Color("2a1408"))
	label.add_theme_constant_override("outline_size", 10)
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.75))
	label.add_theme_constant_override("shadow_offset_x", 3)
	label.add_theme_constant_override("shadow_offset_y", 5)
	label.add_theme_constant_override("shadow_outline_size", 12)
	return label


## Entries of the menu: text, sign, what happens or the entries below it.
func _menu() -> Array:
	var running := Campaigns.has_current()
	var learn := [
		["menu.tutorial", "tutorial", func() -> void: Main.app.start_map("tutorials/introductory_tutorial", {"CheatsEnabled": true})],
		["menu.manual", "objectives", windows.toggle.bind("manual")], ["menu.tips", "info", windows.toggle.bind("tips")], ["menu.structree", "tree", windows.toggle.bind("structree")],
		["menu.civinfo", "history", windows.toggle.bind("civinfo")], ["menu.catafalques", "relic", windows.toggle.bind("catafalques")], ["menu.maps", "map", windows.toggle.bind("maps")]]
	var play := [
		["menu.match", "play", func() -> void: Main.app.set_up()], ["menu.load", "load", func() -> void: windows.open("load", SavesPage.new(windows, false), true)],
		["menu.continue_campaign", "history", Campaigns.continue_current.bind(windows), running], ["menu.new_campaign", "campaign", Campaigns.choose.bind(windows)], ["menu.load_campaign", "load", Campaigns.load_run.bind(windows)],
		["menu.replays", "replay", Replays.open.bind(windows)]]
	var others := [
		["menu.lobby", "chat", Main.app.open_lobby],
		["menu.lan", "multiplayer", Main.app.network.bind("lan")], ["menu.join", "player", Main.app.network.bind("join")], ["menu.host", "plus", Main.app.network.bind("host")],
		["menu.host_saved", "load", Main.app.network.bind("host_saved")], ["menu.replays", "replay", Replays.open.bind(windows)]]
	var settings := [
		["menu.options", "settings", windows.toggle.bind("options")], ["menu.hotkeys", "hotkeys", windows.toggle.bind("hotkeys")], ["menu.language", "chat", windows.toggle.bind("language")], ["menu.welcome", "info", windows.toggle.bind("welcome")]]
	var list := [["menu.learn", "tutorial", learn], ["menu.play", "play", play], ["menu.multiplayer", "multiplayer", others], ["menu.settings", "settings", settings],
		["menu.editor", "editor", Main.app.edit], ["menu.credits", "credits", windows.toggle.bind("credits")], ["menu.quit", "exit", ask_to_quit]]
	if running:
		list.insert(1, ["menu.continue_campaign", "history", Campaigns.continue_current.bind(windows)])
	return list


## The scene behind the menu is ready.
func reveal() -> void:
	var fade := create_tween()
	fade.tween_property(_curtain, "modulate:a", 0.0, 0.9)
	fade.tween_callback(_curtain.hide)


func build() -> void:
	_close_more()
	Look.clear(_buttons)
	_entries.clear()
	for entry: Array in _menu():
		var button := _entry(entry, 21, 50)
		_entries[entry[0]] = button
		_buttons.add_child(button)


func _entry(entry: Array, letters: int, height: float) -> Button:
	var button := Look.button(Texts.of(entry[0]), func() -> void:
		if entry[2] is Array:
			_toggle_more(entry[0], entry[2])
		else:
			_close_more()
			(entry[2] as Callable).call(), entry[1])
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.custom_minimum_size.y = height
	button.add_theme_font_size_override("font_size", letters)
	button.disabled = entry.size() > 3 and not entry[3]
	return button


func _toggle_more(name: String, entries: Array) -> void:
	var same := _open == name
	_close_more()
	if same:
		return
	_open = name
	Look.clear(_more_list)
	for entry: Array in entries:
		_more_list.add_child(_entry(entry, 19, 44))
	_more.visible = true
	_more.reset_size()
	_more.position.y = 252 + (_entries[name] as Button).position.y
	_more.modulate.a = 0.0
	_more.position.x = 384
	var slide := create_tween().set_parallel().set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	slide.tween_property(_more, "modulate:a", 1.0, 0.14)
	slide.tween_property(_more, "position:x", 404.0, 0.14)
	(_entries[name] as Button).add_theme_color_override("font_color", Look.GOLD)


func _close_more() -> void:
	if _open != "" and _entries.has(_open):
		(_entries[_open] as Button).remove_theme_color_override("font_color")
	_open = ""
	_more.visible = false


func ask_to_quit() -> void:
	windows.ask(Texts.of("menu.quit.ask"), func() -> void: get_tree().quit())


func _process(_delta: float) -> void:
	# While a large window is open nothing else has to be seen.
	var covered := windows.page is SetupPage or windows.page is MapPage or windows.page is TreePage or windows.page is LobbyPage
	for child: Control in get_children():
		if child != windows and child != _curtain:
			child.modulate.a = move_toward(child.modulate.a, 0.0 if covered else 1.0, _delta * 6.0) if child != _more or not covered else 0.0


## The page about all buildings or about the civilizations, above whatever is open.
func look_up(name: String, civ := "athen") -> void:
	var again := windows.page_name == name
	if windows.page_name in ["structree", "civinfo"]:
		windows.close()
	if not again:
		windows.cover(TreePage.new(windows, civ) if name == "structree" else CivPage.new(windows, civ), name)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		_close_more()
	if (event is InputEventKey or event is InputEventMouseButton) and event.is_pressed() and not event.is_echo():
		for name in Hotkeys.actions(event):
			if windows.on_key(name):
				get_viewport().set_input_as_handled()
				return
			if name in ["structree", "civinfo"]:
				look_up(name)
			elif name == "cancel" or name == "menu":
				if _open != "":
					_close_more()
				else:
					ask_to_quit()
			else:
				continue
			get_viewport().set_input_as_handled()
			return
