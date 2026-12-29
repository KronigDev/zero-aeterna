class_name EditorPanel
extends Control
## The interface of the map editor: files and steps at the top, tools at the left, what is chosen at the right.

const TOP := 50.0
const WIDE := 384.0
const TABS: PackedStringArray = ["map", "players", "ground", "objects", "environment"]
const SHAPES: PackedStringArray = ["raise", "ridge", "smooth", "flatten"]
const PAINTS: PackedStringArray = ["paint", "replace", "fill"]
const LAYERS: PackedStringArray = ["", "walk", "large", "ship", "build", "shore", "priorities"]
const GOODS: PackedStringArray = ["food", "wood", "stone", "metal"]
const KEYWORDS: PackedStringArray = ["naval", "multiplayer", "demo", "new", "trigger"]
const FLIGHT_MODES: PackedStringArray = ["ease_in", "ease_out", "ease_inout", "ease_outin"]
const FLIGHT_STYLES: PackedStringArray = ["default", "growth", "expo", "circle", "sine"]
const WATERS: PackedStringArray = ["ocean", "lake", "clap"]
const EFFECTS: PackedStringArray = ["default", "hdr", "DOF"]
## Folders of templates and the word they are listed under.
const SHELVES := {"units": ["units"], "structures": ["structures"], "nature": ["gaia"], "stand_ins": ["skirmish"], "other": ["special", "campaigns", "rubble", "birds", "territory_pulls", "trigger", "obstructors", "vision_revealers"], "decoration": []}
## So many entries are shown at once; whoever looks for more can search.
const MOST := 90

var editor: MapEditor
var windows := Windows.new()

var _tabs := TabContainer.new()
var _title := Look.label("", 19, Look.CREAM, Look.bold)
var _status := Look.label("", 16, Look.MUTED)
var _hint := Look.rich("", 16)
var _buttons := {}
var _tools := {}
var _busy := false
var _player := 0
var _player_box := VBoxContainer.new()
var _map_box := VBoxContainer.new()
var _flight_box := VBoxContainer.new()
var _environment_box := VBoxContainer.new()
var _swatches := HFlowContainer.new()
var _group := "temperate"
var _texture_name := Look.label("", 16, Look.GOLD)
var _shelf := "nature"
var _folder := ""
var _search := LineEdit.new()
var _folders := OptionButton.new()
var _entries := VBoxContainer.new()
var _owner := OptionButton.new()
var _template_name := Look.label("", 16, Look.GOLD)
## What can be decided about the template that is being placed.
var _template_box := VBoxContainer.new()
var _chosen := PanelContainer.new()
var _chosen_box := VBoxContainer.new()
var _overview := TextureRect.new()
var _overview_age := 0.0
var _overview_stale := true

static var _sheets: Array[Texture2D] = []


func _init(for_editor: MapEditor) -> void:
	editor = for_editor
	editor.panel = self
	name = "EditorPanel"
	theme = Look.theme()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _ready() -> void:
	_build_top()
	_build_side()
	_build_chosen()
	_build_overview()
	add_child(windows)
	editor.chosen_changed.connect(_show_chosen)
	editor.stepped.connect(_show_steps)
	editor.opened.connect(_show_all)
	editor.told_player.connect(func() -> void: _owner.select(editor.player))
	editor.told_texture.connect(_show_texture)
	editor.told_tool.connect(_show_tool)
	editor.told_flight.connect(func() -> void: _fill_flights.call_deferred())
	_show_all()
	_show_tool()
	_show_chosen()


# Frame


func _build_top() -> void:
	var bar := PanelContainer.new()
	bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	bar.offset_bottom = TOP
	bar.add_theme_stylebox_override("panel", Look.frame("panel", 16, 5.0))
	add_child(bar)
	var row := Look.row([], 4)
	bar.add_child(row)
	for entry: Array in [["new", "map", new_map], ["open", "load", open_map], ["save", "save", save.bind(false)], ["save_as", "resign", save.bind(true)], [],
			["undo", "back", editor.undo], ["redo", "back", editor.redo], [], ["copy", "layers", editor.copy], ["paste", "unpack", editor.paste], ["remove", "trash", editor.remove_chosen], [],
			["resize", "random", _ask_size], ["heights", "crush", _ask_picture], [], ["test", "play", test]]:
		if entry.is_empty():
			var gap := Control.new()
			gap.custom_minimum_size.x = 14
			row.add_child(gap)
			continue
		var button := Slot.new(38)
		button.show_sign(entry[1])
		button.mirrored = entry[0] == "redo"
		button.pressed.connect(entry[2])
		Tips.attach(button, Texts.of("editor." + entry[0] + ".tip"))
		row.add_child(button)
		_buttons[entry[0]] = button
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(_title)
	var layers := OptionButton.new()
	layers.focus_mode = Control.FOCUS_NONE
	layers.custom_minimum_size.x = 250
	for layer in LAYERS:
		layers.add_item(Texts.of("editor.layer." + (layer if layer != "" else "none")))
	layers.item_selected.connect(func(at: int) -> void: editor.show_layer(LAYERS[at]))
	Tips.attach(layers, Texts.of("editor.layer.tip"))
	row.add_child(layers)
	var net := CheckBox.new()
	net.text = Texts.of("editor.net")
	net.focus_mode = Control.FOCUS_NONE
	net.toggled.connect(editor.show_net)
	row.add_child(net)
	var leave := Slot.new(38)
	leave.show_sign("menu")
	leave.pressed.connect(show_menu)
	Tips.attach(leave, Texts.of("editor.menu.tip"))
	row.add_child(leave)


func _build_side() -> void:
	var side := PanelContainer.new()
	side.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	side.offset_top = TOP + 4
	side.offset_right = WIDE
	side.offset_bottom = -4
	side.add_theme_stylebox_override("panel", Look.frame("panel", 16, 10.0))
	add_child(side)
	_tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_tabs.clip_tabs = false
	_tabs.add_theme_font_size_override("font_size", 15)
	_tabs.get_tab_bar().focus_mode = Control.FOCUS_NONE
	_tabs.tab_changed.connect(func(_tab: int) -> void:
		if editor.tool and not editor.tool is EditorTool.Choose:
			editor.use(EditorTool.Choose.new(editor)))
	_hint.custom_minimum_size.y = 66
	_status.custom_minimum_size.y = 24
	_status.clip_text = true
	side.add_child(Look.column([_tabs, _hint, _status], 6))
	for tab in TABS:
		var page: Control = {"map": _map_tab, "players": _players_tab, "ground": _ground_tab, "objects": _objects_tab, "environment": _environment_tab}[tab].call()
		page.name = tab
		_tabs.add_child(page)
		_tabs.set_tab_title(_tabs.get_tab_count() - 1, Texts.of("editor.tab." + tab))


func _build_chosen() -> void:
	_chosen.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_chosen.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_chosen.offset_top = TOP + 6
	_chosen.offset_right = -6
	_chosen.offset_left = -306
	_chosen.offset_bottom = _chosen.offset_top
	_chosen.add_theme_stylebox_override("panel", Look.frame("panel", 16, 14.0))
	_chosen.add_child(_chosen_box)
	add_child(_chosen)


func _build_overview() -> void:
	var frame := PanelContainer.new()
	frame.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	frame.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	frame.grow_vertical = Control.GROW_DIRECTION_BEGIN
	frame.offset_right = -6
	frame.offset_bottom = -6
	frame.offset_left = frame.offset_right
	frame.offset_top = frame.offset_bottom
	frame.add_theme_stylebox_override("panel", Look.frame("panel", 16, 9.0))
	add_child(frame)
	_overview.custom_minimum_size = Vector2(250, 250)
	_overview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_overview.mouse_filter = Control.MOUSE_FILTER_STOP
	_overview.gui_input.connect(func(event: InputEvent) -> void:
		var held: bool = event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT or event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT
		if held:
			var at: Vector2 = (event.position / _overview.size).clamp(Vector2.ZERO, Vector2.ONE) * editor.world.side
			editor.camera.go_to(at.x, at.y - editor.world.side))
	var view := Control.new()
	view.set_anchors_preset(Control.PRESET_FULL_RECT)
	view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	view.draw.connect(_draw_view.bind(view))
	_overview.add_child(view)
	frame.add_child(_overview)


## What the camera sees, on the small map.
func _draw_view(view: Control) -> void:
	var points: PackedVector2Array = []
	var screen := get_viewport_rect().size
	for corner: Vector2 in [Vector2.ZERO, Vector2(screen.x, 0), screen, Vector2(0, screen.y), Vector2.ZERO]:
		var from := editor.camera.project_ray_origin(corner)
		var ray := editor.camera.project_ray_normal(corner)
		var at := from + ray * ((from.y - 20.0) / maxf(-ray.y, 0.05))
		points.append(Vector2(at.x, at.z + editor.world.side) / editor.world.side * view.size)
	var clipped := PackedVector2Array()
	for point in points:
		clipped.append(point.clamp(Vector2.ZERO, view.size))
	view.draw_polyline(clipped, Look.CREAM, 1.5, true)


func _process(delta: float) -> void:
	var place := editor.place()
	_status.text = "%d, %d · %s %.1f · %s" % [place.x, -place.z, Texts.of("editor.height"), editor.workshop.height_at(place.x, place.z), editor.workshop.texture_at(place.x, place.z)]
	(_overview.get_child(0) as Control).queue_redraw()
	_overview_age += delta
	if _overview_stale and _overview_age > 0.4:
		_overview_age = 0.0
		_overview_stale = false
		_overview.texture = ImageTexture.create_from_image(editor.portrait())


func _show_steps() -> void:
	_overview_stale = true
	(_buttons.undo as Slot).usable = editor.workshop.can_undo()
	(_buttons.redo as Slot).usable = editor.workshop.can_redo()
	var name: String = Texts.of(editor.settings.get("Name", ""))
	_title.text = name + (" •" if editor.workshop.is_changed() else "")


func _show_all() -> void:
	_busy = true
	_player = clampi(_player, 0, maxi(editor.settings.PlayerData.size() - 1, 0))
	_fill_map()
	_fill_players()
	_fill_environment()
	_fill_owners()
	_busy = false
	_show_steps()


func _show_tool() -> void:
	_hint.text = Describe.faint(Texts.of(editor.tool.hint)) if editor.tool else ""
	var what := ""
	if editor.tool is EditorTool.Shape or editor.tool is EditorTool.Paint:
		what = editor.tool.what
	for name: String in _tools:
		(_tools[name] as Button).set_pressed_no_signal(name == what)
	if editor.tool is EditorTool.Place or editor.tool is ObjectViewer:
		_show_template()
	else:
		_template_name.text = ""
		_mark_entries("")
		_template_box.visible = false
	_fill_flights.call_deferred()
	_show_chosen()


# Building blocks


func _box() -> VBoxContainer:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	return box


func _line(title: String, control: Control, tip := "") -> HBoxContainer:
	var words := Look.label(Texts.of(title), 16)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.custom_minimum_size.x = 110
	var row := Look.row([words, control], 8)
	if tip != "":
		row.mouse_filter = Control.MOUSE_FILTER_PASS
		Tips.attach(row, Texts.of(tip))
	return row


func _heading(title: String) -> Label:
	return Look.label(Texts.of(title), 18, Look.GOLD, Look.bold)


func _check(title: String, on: bool, changed: Callable, tip := "") -> CheckBox:
	var box := CheckBox.new()
	box.text = Texts.of(title)
	box.button_pressed = on
	box.focus_mode = Control.FOCUS_NONE
	box.toggled.connect(changed)
	if tip != "":
		Tips.attach(box, Texts.of(tip))
	return box


func _writing(text: String, changed: Callable, wide := 200.0) -> LineEdit:
	var line := LineEdit.new()
	line.text = text
	line.custom_minimum_size.x = wide
	var take := func() -> void:
		if line.text != line.get_meta("known", text):
			line.set_meta("known", line.text)
			changed.call(line.text)
	line.text_submitted.connect(func(_text: String) -> void: line.release_focus())
	line.focus_exited.connect(take)
	return line


func _choice(names: Array, at: int, changed: Callable, wide := 200.0) -> OptionButton:
	var box := OptionButton.new()
	box.focus_mode = Control.FOCUS_NONE
	box.custom_minimum_size.x = wide
	box.clip_text = true
	box.fit_to_longest_item = false
	box.get_popup().max_size.y = 620
	for entry: String in names:
		box.add_item(entry)
	box.select(at)
	box.item_selected.connect(changed)
	return box


## `changed` hears every value, `done` when the mouse lets go.
func _slider(low: float, high: float, step: float, value: float, changed: Callable, done := Callable(), wide := 150.0) -> HBoxContainer:
	var slider := HSlider.new()
	slider.min_value = low
	slider.max_value = high
	slider.step = step
	slider.value = value
	slider.focus_mode = Control.FOCUS_NONE
	slider.custom_minimum_size = Vector2(wide, 24)
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var number := Look.label("", 16, Look.GOLD)
	number.custom_minimum_size.x = 46
	number.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var digits := 0 if step >= 1.0 else 1 if step >= 0.1 else 2
	number.text = String.num(value, digits)
	slider.value_changed.connect(func(now: float) -> void:
		number.text = String.num(now, digits)
		changed.call(now))
	if done.is_valid():
		slider.drag_ended.connect(func(_changed: bool) -> void: done.call())
	var row := Look.row([slider, number], 6)
	row.set_meta("slider", slider)
	return row


func _colour_box(colour: Color, changed: Callable, done: Callable) -> ColorPickerButton:
	var button := ColorPickerButton.new()
	button.color = colour
	button.edit_alpha = false
	button.focus_mode = Control.FOCUS_NONE
	button.custom_minimum_size = Vector2(90, 32)
	button.color_changed.connect(changed)
	button.popup_closed.connect(done)
	return button


# Map


func _map_tab() -> Control:
	_map_box.add_theme_constant_override("separation", 8)
	_flight_box.add_theme_constant_override("separation", 8)
	return Page.scroll(_map_box)


func _fill_map() -> void:
	if _flight_box.get_parent():
		_map_box.remove_child(_flight_box)
	Look.clear(_map_box)
	var settings := editor.settings
	var set_text := func(text: String, key: String) -> void:
		settings[key] = text
		editor.use_settings()
	_map_box.add_child(_heading("editor.map.name"))
	var name_line := _writing(settings.Name, set_text.bind("Name"))
	_map_box.add_child(name_line)
	_map_box.add_child(_heading("editor.map.about"))
	var about := TextEdit.new()
	about.text = settings.Description
	about.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	about.custom_minimum_size.y = 130
	about.focus_exited.connect(func() -> void:
		if about.text != settings.Description:
			set_text.call(about.text, "Description"))
	_map_box.add_child(about)
	_fill_picture()
	var kinds: PackedStringArray = ["scenario", "skirmish"]
	_map_box.add_child(_line("editor.map.kind", _choice([Texts.of("setup.kind.scenario"), Texts.of("setup.kind.skirmish")], maxi(kinds.find(editor.kind), 0), func(at: int) -> void:
		editor.kind = kinds[at]
		editor.workshop.set_changed(true)
		_show_steps()), "editor.map.kind.tip"))
	_map_box.add_child(_heading("setup.victory"))
	for condition: String in MatchWords.conditions():
		var facts := MatchWords.condition(condition)
		var box := _check(facts.Title, settings.VictoryConditions.has(condition), func(on: bool) -> void:
			# Some ways to win contain others.
			settings.VictoryConditions = settings.VictoryConditions.filter(func(c: String) -> bool: return c != condition and not (on and facts.get("DisabledWhenChecked", []).has(c)))
			if on:
				settings.VictoryConditions.append(condition)
			editor.use_settings()
			_fill_map.call_deferred(), facts.get("Description", ""))
		box.disabled = settings.VictoryConditions.any(func(c: String) -> bool: return MatchWords.condition(c).get("DisabledWhenChecked", []).has(condition))
		_map_box.add_child(box)
	_map_box.add_child(_heading("editor.map.rules"))
	for entry: Array in [["CircularMap", "editor.map.round"], ["RevealMap", "editor.map.revealed"], ["ExploreMap", "editor.map.explored"], ["AllyView", "rules.ally_view"], ["LockTeams", "editor.map.teams"], ["DisableTreasures", "editor.map.no_treasures"]]:
		_map_box.add_child(_check(entry[1], bool(settings.get(entry[0], false)), func(on: bool) -> void:
			settings[entry[0]] = on
			editor.use_settings()
			if entry[0] == "CircularMap":
				editor.show_layer(editor._layer)))
	_map_box.add_child(_heading("editor.map.keywords"))
	for word in KEYWORDS:
		_map_box.add_child(_check("setup.filter." + word, settings.Keywords.has(word), func(on: bool) -> void:
			settings.Keywords = settings.Keywords.filter(func(w: String) -> bool: return w != word)
			if on:
				settings.Keywords.append(word)
			editor.use_settings()))
	_map_box.add_child(_flight_box)
	_fill_flights()
	_map_box.add_child(HSeparator.new())
	_map_box.add_child(Look.label(Texts.of("editor.map.size") % [editor.workshop.size(), editor.workshop.count()], 16, Look.MUTED))


## Pictures of a map are shown in the lists and before the match.
func _fill_picture() -> void:
	_map_box.add_child(_heading("editor.map.picture"))
	var frame := TextureRect.new()
	frame.custom_minimum_size = Vector2(300, 225)
	frame.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	frame.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	frame.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	frame.clip_contents = true
	frame.texture = ImageTexture.create_from_image(editor.own_picture if editor.own_picture and editor.settings.get("OwnPicture", false) else editor.portrait())
	_map_box.add_child(frame)
	var row := HFlowContainer.new()
	row.add_child(Look.button(Texts.of("editor.map.picture.view"), func() -> void:
		await editor.take_picture()
		_fill_map()))
	row.add_child(Look.button(Texts.of("editor.map.picture.file"), func() -> void: _ask_file(Texts.of("editor.map.picture"), func(picture: Image) -> void:
		editor.use_picture(picture)
		_fill_map())))
	if editor.settings.get("OwnPicture", false):
		row.add_child(Look.button(Texts.of("editor.map.picture.above"), func() -> void:
			editor.use_picture(null)
			_fill_map()))
	_map_box.add_child(row)


## Ways for the camera: scenes at the beginning of a match, or for scripts. Only the one that is being changed shows its details.
func _fill_flights() -> void:
	Look.clear(_flight_box)
	var flights := editor.flights
	var tool := editor.tool as FlightTool
	_flight_box.add_child(_heading("editor.flights"))
	for i in flights.size():
		var way: Dictionary = flights[i]
		var name_line := _writing(way.name, func(text: String) -> void:
			if editor.settings.get("Opening", "") == way.name:
				editor.settings.Opening = text
				editor.use_settings()
			way.name = text
			editor.use_flights()
			_fill_flights.call_deferred())
		name_line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var open := tool != null and tool.way == i
		var change := Look.button("", func() -> void: editor.use(EditorTool.Choose.new(editor) if open else FlightTool.new(editor, i)), "build")
		change.toggle_mode = true
		change.button_pressed = open
		Tips.attach(change, Texts.of("editor.flights.change"))
		var play := Look.button("", func() -> void: editor.show_flight(way), "play")
		Tips.attach(play, Texts.of("editor.flights.show"))
		var drop := Look.button("", func() -> void:
			flights.remove_at(i)
			editor.use(EditorTool.Choose.new(editor))
			editor.use_flights()
			_fill_flights.call_deferred(), "trash")
		Tips.attach(drop, Texts.of("editor.flights.remove"))
		_flight_box.add_child(Look.row([name_line, change, play, drop], 6))
		if open:
			_flight_box.add_child(_details_of_flight(way, tool))
	if not flights.is_empty():
		_flight_box.add_child(_check("editor.flights.all", editor.all_flights, func(on: bool) -> void: editor.all_flights = on))
		var names := flights.map(func(way: Dictionary) -> String: return way.name)
		var at := names.find(editor.settings.get("Opening", "")) + 1
		_flight_box.add_child(_line("editor.flights.opening", _choice([Texts.of("editor.flights.none")] + names, at, func(chosen: int) -> void:
			if chosen == 0:
				editor.settings.erase("Opening")
			else:
				editor.settings.Opening = names[chosen - 1]
			editor.use_settings())))
	_flight_box.add_child(Look.button(Texts.of("editor.flights.new"), func() -> void:
		flights.append({"name": Texts.of("editor.flights.name") % (flights.size() + 1), "speed": 1.0, "mode": "ease_inout", "style": "default", "points": [editor.point_of_view(0.0)]})
		editor.use_flights()
		editor.use(FlightTool.new(editor, flights.size() - 1))))


## The chosen point of a way and how the camera moves along it.
func _details_of_flight(way: Dictionary, tool: FlightTool) -> Control:
	var box := _box()
	var points: Array = way.points
	var changed := func() -> void:
		editor.use_flights()
		_fill_flights.call_deferred()
	var length := 0.0
	for point: Dictionary in points:
		length += float(point.wait)
	box.add_child(Look.label(Texts.of("editor.flights.length") % [points.size(), length], 15, Look.MUTED))
	var point: Dictionary = points[tool.at] if tool.at < points.size() else {}
	if not point.is_empty():
		var title := Look.label(Texts.of("editor.flights.point.target" if tool.part == "target" else "editor.flights.point") % [tool.at + 1, points.size()], 16, Look.GOLD)
		title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var step := func(by: int) -> void:
			tool.at = posmod(tool.at + by, points.size())
			tool.part = "place" if points[tool.at].place is Array else "target"
			var there: Vector3 = tool.chosen()
			editor.camera.go_to(there.x, there.z)
			_fill_flights.call_deferred()
		box.add_child(Look.row([Look.button("‹", step.bind(-1)), title, Look.button("›", step.bind(1))], 6))
		if tool.at > 0:
			box.add_child(_line("editor.flights.pause", _slider(0.2, 30.0, 0.1, point.wait, func(value: float) -> void: point.wait = value, changed, 120)))
		var row := HFlowContainer.new()
		row.add_child(Look.button(Texts.of("editor.flights.insert"), tool.insert))
		var drop := Look.button(Texts.of("editor.flights.drop"), tool.remove)
		drop.disabled = points.size() < 2
		row.add_child(drop)
		var take := Look.button(Texts.of("editor.flights.take"), func() -> void:
			points[tool.at] = editor.point_of_view(point.wait)
			tool.part = "place"
			changed.call())
		Tips.attach(take, Texts.of("editor.flights.take.tip"))
		row.add_child(take)
		box.add_child(row)
	box.add_child(_line("editor.flights.speed", _slider(0.1, 4.0, 0.1, way.speed, func(value: float) -> void: way.speed = value, editor.use_flights, 120)))
	for entry: Array in [["mode", FLIGHT_MODES], ["style", FLIGHT_STYLES]]:
		var names: PackedStringArray = entry[1]
		box.add_child(_line("editor.flights." + entry[0], _choice(Array(names).map(func(n: String) -> String: return Texts.of("editor.flights.%s.%s" % [entry[0], n])), maxi(names.find(way[entry[0]]), 0), func(at: int) -> void:
			way[entry[0]] = names[at]
			editor.use_flights(), 196)))
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.light_box(10.0))
	frame.add_child(box)
	return frame


# Players


func _players_tab() -> Control:
	_player_box.add_theme_constant_override("separation", 8)
	return Page.scroll(_player_box)


func _fill_players() -> void:
	Look.clear(_player_box)
	var players: Array = editor.settings.PlayerData
	var count := _choice(range(1, 9).map(func(n: int) -> String: return str(n)), clampi(players.size(), 1, 8) - 1, func(at: int) -> void:
		var put := func() -> void:
			editor.set_players(at + 1)
			_show_all()
		if editor.orphans_of(at + 1).is_empty():
			put.call()
		else:
			windows.question(Texts.of("ask.title"), Texts.of("editor.players.orphans") % editor.orphans_of(at + 1).size(), [["editor.players.orphans.yes", put], ["ask.cancel", _fill_players]]), 80)
	_player_box.add_child(_line("editor.players.count", count))
	var list := HFlowContainer.new()
	for i in players.size():
		var button := Look.button(str(i + 1), func() -> void:
			_player = i
			_fill_players())
		button.toggle_mode = true
		button.button_pressed = i == _player
		button.custom_minimum_size.x = 38
		var paint := StyleBoxFlat.new()
		paint.bg_color = MapEditor.colour_of(players[i]).darkened(0.25)
		paint.border_color = Look.GOLD if i == _player else Color(0, 0, 0, 0.6)
		paint.set_border_width_all(2)
		paint.set_corner_radius_all(4)
		for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
			button.add_theme_stylebox_override(state, paint)
		button.add_theme_color_override("font_color", Color.WHITE)
		list.add_child(button)
	_player_box.add_child(list)
	if players.is_empty():
		return
	var player: Dictionary = players[_player]
	var put := func(value: Variant, key: String) -> void:
		player[key] = value
		editor.use_settings()
	_player_box.add_child(_line("editor.players.name", _writing(Texts.of(player.get("Name", "")), put.bind("Name"))))
	var civs := Civs.playable()
	_player_box.add_child(_line("editor.players.civ", _choice(Array(civs).map(Civs.name_of), civs.find(player.get("Civ", "athen")), func(at: int) -> void: put.call(civs[at], "Civ")), "editor.players.civ.tip"))
	var colour := _colour_box(MapEditor.colour_of(player), func(now: Color) -> void:
		player.Color = {"r": now.r8, "g": now.g8, "b": now.b8}
		editor.show_colours(), func() -> void:
		editor.use_settings()
		_fill_players()
		_fill_owners())
	_player_box.add_child(_line("editor.players.colour", colour))
	var teams: Array = [Texts.of("setup.team.none")]
	for i in 4:
		teams.append(Texts.of("team.number") % (i + 1))
	_player_box.add_child(_line("editor.players.team", _choice(teams, clampi(int(player.get("Team", -1)) + 1, 0, 4), func(at: int) -> void: put.call(at - 1, "Team"))))
	var brains: Array = [Texts.of("editor.players.free"), Texts.of("editor.players.person"), Texts.of("editor.players.computer")]
	var brain := 0 if not player.has("AI") else 1 if str(player.AI) == "" else 2
	_player_box.add_child(_line("editor.players.who", _choice(brains, brain, func(at: int) -> void:
		if at == 0:
			player.erase("AI")
		else:
			player.AI = "" if at == 1 else "petra"
			if at == 2 and not player.has("AIDiff"):
				player.AIDiff = 3
		editor.use_settings()), "editor.players.who.tip"))
	_player_box.add_child(_heading("editor.players.goods"))
	var note := Look.label(Texts.of("editor.players.goods.tip"), 15, Look.MUTED)
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_player_box.add_child(note)
	var goods: Dictionary = player.get("Resources", {})
	for good in GOODS:
		var line := _writing(str(int(goods[good])) if goods.has(good) else "", func(text: String) -> void:
			var all: Dictionary = player.get_or_add("Resources", {})
			if text.is_valid_int():
				all[good] = clampi(int(text), 0, 1000000)
			else:
				all.erase(good)
			if all.is_empty():
				player.erase("Resources")
			editor.use_settings(), 110)
		var picture := TextureRect.new()
		picture.texture = Pictures.resource(good)
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.custom_minimum_size = Vector2(28, 28)
		_player_box.add_child(Look.row([picture, _line("resource." + good, line)], 8))
		(_player_box.get_child(-1).get_child(1) as Control).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var limit := _writing(str(int(player.PopulationLimit)) if player.has("PopulationLimit") else "", func(text: String) -> void:
		if text.is_valid_int() and int(text) > 0:
			player.PopulationLimit = int(text)
		else:
			player.erase("PopulationLimit")
		editor.use_settings(), 110)
	_player_box.add_child(_line("editor.players.limit", limit))
	_player_box.add_child(_heading("editor.players.view"))
	var row := Look.row([], 6)
	row.add_child(Look.button(Texts.of("editor.players.view.set"), func() -> void:
		editor.keep_view(_player)
		_fill_players()))
	if player.has("StartingCamera"):
		row.add_child(Look.button(Texts.of("editor.players.view.look"), func() -> void: editor.camera.recall_view(Session.start_view(player.StartingCamera, editor.world))))
		row.add_child(Look.button(Texts.of("editor.players.view.clear"), func() -> void:
			player.erase("StartingCamera")
			editor.use_settings()
			_fill_players()))
	_player_box.add_child(row)


# Ground


func _ground_tab() -> Control:
	var box := _box()
	box.add_child(_heading("editor.ground.shape"))
	var shapes := Look.row([], 5)
	for what in SHAPES:
		shapes.add_child(_tool_button(what, func() -> void: editor.use(EditorTool.Shape.new(editor, what))))
	box.add_child(shapes)
	box.add_child(_heading("editor.ground.brush"))
	box.add_child(_line("editor.ground.radius", _slider(2, 160, 1, editor.radius, func(now: float) -> void: editor.radius = now)))
	box.add_child(_line("editor.ground.strength", _slider(1, 60, 1, editor.strength, func(now: float) -> void: editor.strength = now)))
	box.add_child(_check("editor.ground.square", editor.square, func(on: bool) -> void: editor.square = on))
	box.add_child(_heading("editor.ground.look"))
	var paints := Look.row([], 5)
	for what in PAINTS:
		paints.add_child(_tool_button(what, func() -> void:
			if editor.texture == "":
				_choose_texture((_groups()[_group] as Array)[0])
			editor.use(EditorTool.Paint.new(editor, what))))
	box.add_child(paints)
	var names: Array = ["used"] + _groups().keys()
	var choice := _choice(names.map(func(g: String) -> String: return Texts.of("editor.group." + g)), names.find(_group), func(at: int) -> void:
		_group = names[at]
		_list_textures(), 230)
	box.add_child(choice)
	box.add_child(_texture_name)
	_texture_name.clip_text = true
	_swatches.add_theme_constant_override("h_separation", 4)
	_swatches.add_theme_constant_override("v_separation", 4)
	box.add_child(_swatches)
	_list_textures()
	return Page.scroll(box)


func _tool_button(what: String, action: Callable) -> Button:
	var button := Look.button(Texts.of("editor.tool." + what), action)
	button.toggle_mode = true
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.add_theme_font_size_override("font_size", 16)
	Tips.attach(button, Texts.of("editor.hint." + what))
	_tools[what] = button
	return button


static func _groups() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://world/ground/groups.json"))


func _list_textures() -> void:
	Look.clear(_swatches)
	var known: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://world/ground/grounds.json"))
	var names: Array = Array(editor.world.map.textures()) if _group == "used" else _groups()[_group]
	names.sort()
	for name: String in names:
		if not known.has(name):
			continue
		var entry: Array = known[name]
		var button := TextureButton.new()
		button.texture_normal = _sheet(int(entry[0]))
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_COVERED
		button.custom_minimum_size = Vector2(62, 62)
		button.focus_mode = Control.FOCUS_NONE
		# The table holds factors for linear light.
		button.self_modulate = Color(pow(entry[1], 0.4545), pow(entry[2], 0.4545), pow(entry[3], 0.4545))
		button.set_meta("texture", name)
		button.pressed.connect(func() -> void:
			_choose_texture(name)
			if not editor.tool is EditorTool.Paint:
				editor.use(EditorTool.Paint.new(editor, "paint")))
		button.draw.connect(func() -> void:
			if editor.texture == name:
				button.draw_rect(Rect2(Vector2.ONE, button.size - Vector2(2, 2)), Look.GOLD, false, 3.0))
		Tips.attach(button, name.replace("_", " "))
		_swatches.add_child(button)


## Small pictures of the sheets that all grounds are made from.
static func _sheet(number: int) -> Texture2D:
	if _sheets.is_empty():
		var all: TextureLayered = load("res://world/ground/ground_colour.png")
		for i in all.get_layers():
			var picture := all.get_layer_data(i)
			# Without a screen there are no pictures.
			if picture == null:
				return PlaceholderTexture2D.new()
			picture.clear_mipmaps()
			if picture.is_compressed():
				picture.decompress()
			picture.convert(Image.FORMAT_RGB8)
			picture.crop(512, 512)
			picture.resize(128, 128, Image.INTERPOLATE_LANCZOS)
			_sheets.append(ImageTexture.create_from_image(picture))
	return _sheets[clampi(number, 0, _sheets.size() - 1)]


func _choose_texture(name: String) -> void:
	editor.texture = name
	_show_texture()


func _show_texture() -> void:
	_texture_name.text = editor.texture.replace("_", " ")
	for button: Control in _swatches.get_children():
		button.queue_redraw()


# Objects


func _objects_tab() -> Control:
	var box := _box()
	var shelves := SHELVES.keys()
	box.add_child(_choice(shelves.map(func(s: String) -> String: return Texts.of("editor.shelf." + s)), shelves.find(_shelf), func(at: int) -> void:
		_shelf = shelves[at]
		_folder = ""
		_list_folders(), 330))
	_folders.focus_mode = Control.FOCUS_NONE
	_folders.clip_text = true
	_folders.fit_to_longest_item = false
	_folders.get_popup().max_size.y = 620
	_folders.item_selected.connect(func(at: int) -> void:
		_folder = _folders.get_item_metadata(at)
		_list_entries())
	box.add_child(_folders)
	_search.placeholder_text = Texts.of("maps.search")
	_search.clear_button_enabled = true
	_search.text_changed.connect(func(_text: String) -> void: _list_entries())
	box.add_child(_search)
	_owner.focus_mode = Control.FOCUS_NONE
	_owner.item_selected.connect(func(at: int) -> void:
		editor.player = at
		if editor.tool is ObjectViewer:
			editor.tool.show()
		elif editor.tool is EditorTool.Place:
			editor.tool.dress()
		_show_template())
	box.add_child(_line("editor.objects.owner", _owner, "editor.objects.owner.tip"))
	_owner.custom_minimum_size.x = 200
	box.add_child(_check("editor.objects.random_turn", editor.random_turn, func(on: bool) -> void: editor.random_turn = on))
	_template_name.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	box.add_child(_template_name)
	_template_box.add_theme_constant_override("separation", 8)
	_template_box.visible = false
	box.add_child(_template_box)
	_entries.add_theme_constant_override("separation", 3)
	var list := Page.scroll(_entries)
	box.add_child(list)
	_list_folders()
	return box


func _fill_owners() -> void:
	_owner.clear()
	_owner.add_item(Texts.of("Gaia"))
	for i in 8:
		var players: Array = editor.settings.PlayerData
		_owner.add_item("%d  %s" % [i + 1, Texts.of(players[i].Name)] if i < players.size() else str(i + 1))
		_owner.set_item_disabled(i + 1, i >= players.size())
	editor.player = mini(editor.player, editor.settings.PlayerData.size())
	_owner.select(editor.player)


## All folders below the ones of a shelf that have something in them.
func _folders_of(shelf: String) -> PackedStringArray:
	var found: PackedStringArray = []
	if shelf == "decoration":
		for actor: String in editor.content.figures.actors():
			var folder := "/".join(actor.split("/").slice(0, 3 if actor.count("/") > 2 else 2)) if actor.count("/") > 1 else actor.get_base_dir()
			if not found.has(folder):
				found.append(folder)
		found.sort()
		return found
	var open: Array = SHELVES[shelf].duplicate()
	while not open.is_empty():
		var folder: String = open.pop_front()
		var has_some := false
		var inner := []
		for name: String in editor.workshop.templates(folder):
			if name.ends_with("/"):
				inner.append(name.trim_suffix("/"))
			else:
				has_some = true
		if has_some:
			found.append(folder)
		open = inner + open
	return found


func _list_folders() -> void:
	_folders.clear()
	_folders.add_item(Texts.of("editor.objects.all"))
	_folders.set_item_metadata(0, "")
	var kinds := {}
	for folder in _folders_of(_shelf):
		# The animals of the original lie together with everything else in one folder.
		var title: String = folder.get_slice("/", folder.get_slice_count("/") - 1) if _shelf != "decoration" else folder
		if _shelf in ["units", "structures"] and Civs.all().has(title):
			title = Civs.name_of(title)
		else:
			title = Texts.of("editor.folder." + title) if Texts.of("editor.folder." + title) != "editor.folder." + title else title.replace("_", " ")
		kinds[folder] = title
	for folder: String in kinds:
		_folders.add_item(kinds[folder])
		_folders.set_item_metadata(-1, folder)
	if _shelf != "decoration" and _shelf != "nature" and _folders.item_count > 1:
		_folders.select(1)
		_folder = _folders.get_item_metadata(1)
	_list_entries()


func _names() -> PackedStringArray:
	var found: PackedStringArray = []
	if _shelf == "decoration":
		for actor: String in editor.content.figures.actors():
			if _folder == "" or actor.begins_with(_folder + "/"):
				found.append("actor|" + actor + ".xml")
		return found
	for folder in [_folder] if _folder != "" else Array(_folders_of(_shelf)):
		for name: String in editor.workshop.templates(folder):
			if not name.ends_with("/"):
				found.append(name)
	return found


func _list_entries() -> void:
	Look.clear(_entries)
	var wanted := _search.text.strip_edges().to_lower()
	var shown := 0
	var more := 0
	for name in _names():
		var facts := {} if name.begins_with("actor|") else Lexicon.kind(name, "athen") if shown < MOST or wanted != "" else {}
		var title: String = Texts.of(facts.get("generic", "")) if facts.get("generic", "") != "" else name.trim_prefix("actor|").trim_suffix(".xml").get_file().replace("_", " ")
		if wanted != "" and not (wanted in name.to_lower() or wanted in title.to_lower() or wanted in str(facts.get("specific", "")).to_lower()):
			continue
		if shown >= MOST:
			more += 1
			continue
		shown += 1
		_entries.add_child(_entry(name, title, facts))
	if more > 0:
		_entries.add_child(Look.label(Texts.of("editor.objects.more") % more, 16, Look.MUTED))


func _entry(name: String, title: String, facts: Dictionary) -> Button:
	var button := Button.new()
	button.toggle_mode = true
	button.focus_mode = Control.FOCUS_NONE
	button.custom_minimum_size.y = 50
	button.clip_contents = true
	button.set_meta("template", name)
	button.button_pressed = (editor.tool is EditorTool.Place or editor.tool is ObjectViewer) and editor.tool.template == name
	var row := Look.row([], 8)
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 5
	row.offset_top = 3
	row.offset_bottom = -3
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var icon: String = facts.get("actor", "")
	if icon != "" and Pictures.has(icon):
		var slot := Slot.new(40)
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.show_portrait(icon, _colour_of_owner())
		row.add_child(slot)
	var words := Look.label(title, 16)
	var file := Look.label(name.trim_prefix("actor|").trim_suffix(".xml").get_file(), 13, Look.MUTED)
	for line: Label in [words, file]:
		line.clip_text = true
	var both := Look.column([words, file], -2)
	both.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	both.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	both.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(both)
	button.add_child(row)
	button.pressed.connect(func() -> void:
		# What belongs to nature belongs to nobody.
		if _shelf in ["nature", "decoration"]:
			editor.player = 0
		elif editor.player == 0:
			editor.player = 1
		_owner.select(editor.player)
		editor.look = -1
		if editor.tool is ObjectViewer:
			editor.tool.take(name)
			_show_tool()
		else:
			editor.use(EditorTool.Place.new(editor, name)))
	return button


## The look of what is being placed or looked at.
func _show_template() -> void:
	Look.clear(_template_box)
	var viewer := editor.tool as ObjectViewer
	var place := editor.tool as EditorTool.Place
	if viewer == null and place == null:
		return
	var template: String = viewer.template if viewer else place.template
	_template_name.text = template
	_mark_entries(template)
	_template_box.visible = true
	if place:
		var looks := _count_looks(template, editor.player)
		if looks > 1:
			_template_box.add_child(_line("editor.look", _stepper(looks, editor.look, true, func(now: int) -> void:
				editor.look = now
				place.dress())))
		_template_box.add_child(Look.button(Texts.of("editor.view.begin"), func() -> void: editor.use(ObjectViewer.new(editor, template, maxi(editor.look, 0)))))


func _count_looks(template: String, owner: int) -> int:
	var all := 0
	for some in editor.looks_of(template, owner):
		all += some
	return all


## Goes through a number of looks; with `any` there is also none in particular, which is -1.
func _stepper(count: int, now: int, any: bool, changed: Callable) -> Control:
	var words := Look.label("", 16, Look.GOLD)
	words.custom_minimum_size.x = 92
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var at := [now]
	var write := func() -> void: words.text = Texts.of("editor.look.any") if at[0] < 0 else "%d / %d" % [at[0] + 1, count]
	var step := func(by: int) -> void:
		var lowest := -1 if any else 0
		at[0] = posmod(at[0] - lowest + by, count - lowest) + lowest
		write.call()
		changed.call(at[0])
	write.call()
	return Look.row([Look.button("‹", step.bind(-1)), words, Look.button("›", step.bind(1))], 6)


func _colour_of_owner() -> Color:
	var players: Array = editor.settings.PlayerData
	return MapEditor.colour_of(players[maxi(editor.player, 1) - 1]) if players.size() >= maxi(editor.player, 1) else Color.WHITE


func _mark_entries(template: String) -> void:
	for button in _entries.get_children():
		if button is Button:
			button.set_pressed_no_signal(button.get_meta("template") == template)


## What the thing that is looked at can do.
func _show_viewer(viewer: ObjectViewer) -> void:
	_chosen.visible = true
	_chosen_box.add_child(_heading("editor.view"))
	var file := Look.label(viewer.template.trim_prefix("actor|").trim_suffix(".xml"), 13, Look.DIM)
	file.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	file.custom_minimum_size.x = 260
	_chosen_box.add_child(file)
	var looks := _count_looks(viewer.template, editor.player)
	if looks > 1:
		_chosen_box.add_child(_line("editor.look", _stepper(looks, viewer.look, false, func(now: int) -> void:
			viewer.look = now
			viewer.show())))
	var acts := viewer.movements()
	if acts.size() > 1:
		var name_of := func(act: String) -> String: return Texts.of("editor.view.carry") % Texts.of("editor.load." + act.trim_prefix("carry.")) if act.begins_with("carry.") else Texts.of("editor.act." + act)
		_chosen_box.add_child(_line("editor.view.act", _choice(Array(acts).map(name_of), maxi(acts.find(viewer.act), 0), func(at: int) -> void:
			viewer.act = acts[at]
			viewer.show(), 170)))
		_chosen_box.add_child(_line("editor.view.pace", _slider(0.0, 2.0, 0.05, viewer.pace, func(value: float) -> void: viewer.pace = value, Callable(), 110)))
		_chosen_box.add_child(Look.button(Texts.of("editor.view.again"), viewer.show))
	_chosen_box.add_child(_check("editor.view.ground", viewer.ground, func(on: bool) -> void:
		viewer.ground = on
		viewer.show()))
	_chosen_box.add_child(Look.button(Texts.of("editor.view.place"), func() -> void:
		editor.look = viewer.look
		editor.use(EditorTool.Place.new(editor, viewer.template))))
	_chosen_box.add_child(Look.button(Texts.of("editor.view.end"), editor.leave_view))
	_chosen.offset_bottom = _chosen.offset_top


func _show_chosen() -> void:
	Look.clear(_chosen_box)
	if editor.tool is ObjectViewer:
		_show_viewer(editor.tool)
		return
	var ids := editor.chosen
	_chosen.visible = not ids.is_empty() and not editor.tool is EditorTool.Paste
	if not _chosen.visible:
		return
	var first: Dictionary = editor.workshop.object(ids[0])
	if first.is_empty():
		_chosen.visible = false
		return
	var facts := {} if (first.template as String).begins_with("actor|") else Lexicon.kind(first.template, "athen")
	var title: String = Texts.of(facts.get("generic", "")) if facts.get("generic", "") != "" else (first.template as String).trim_prefix("actor|").trim_suffix(".xml").get_file().replace("_", " ")
	if ids.size() > 1:
		title = Texts.of("editor.chosen.count") % ids.size()
	var heading := Look.label(title, 19, Look.GOLD, Look.bold)
	heading.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	heading.custom_minimum_size.x = 260
	_chosen_box.add_child(heading)
	if ids.size() == 1:
		var file := Look.label(first.template, 13, Look.DIM)
		file.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
		_chosen_box.add_child(file)
		_chosen_box.add_child(Look.label("%.1f, %.1f · %d°" % [first.x, -first.z, roundi(rad_to_deg(first.angle))], 15, Look.MUTED))
	var names: Array = [Texts.of("Gaia")]
	for entry: Dictionary in editor.settings.PlayerData:
		names.append("%d  %s" % [names.size(), Texts.of(entry.Name)])
	_chosen_box.add_child(_line("editor.objects.owner", _choice(names, mini(first.player, names.size() - 1), editor.give_chosen, 170)))
	var looks := _count_looks(first.template, first.player)
	var alike := Array(ids).all(func(id: int) -> bool: return editor.workshop.object(id).template == first.template)
	if looks > 1 and alike:
		_chosen_box.add_child(_line("editor.look", _stepper(looks, editor.look_of(first.template, first.player, ids[0]), false, editor.dress_chosen)))
	var row := HFlowContainer.new()
	var actions := [["left", func() -> void: editor.turn_chosen(-Placement.STEP)], ["right", func() -> void: editor.turn_chosen(Placement.STEP)], ["alike", func() -> void: editor.choose_alike(ids[0], false)], ["remove", editor.remove_chosen]]
	var buildings := 0
	for id in ids:
		var other: Dictionary = editor.workshop.object(id)
		if (other.template as String).contains("structures/"):
			buildings += 1
	if buildings == 1 and ids.size() > 1:
		actions.append(["enter", editor.garrison_chosen])
	if alike:
		actions.append(["view", func() -> void: editor.use(ObjectViewer.new(editor, first.template, editor.look_of(first.template, first.player, ids[0])))])
	if ids.size() == 1 and first.inside > 0:
		_chosen_box.add_child(Look.label(Texts.of("editor.chosen.inside") % first.inside, 16))
		actions.append(["empty", editor.empty_chosen])
	for action: Array in actions:
		var button := Look.button(Texts.of("editor.chosen." + action[0]), action[1])
		button.add_theme_font_size_override("font_size", 15)
		row.add_child(button)
	_chosen_box.add_child(row)
	_chosen.offset_bottom = _chosen.offset_top


# Environment


func _environment_tab() -> Control:
	_environment_box.add_theme_constant_override("separation", 8)
	return Page.scroll(_environment_box)


func _fill_environment() -> void:
	Look.clear(_environment_box)
	var map: RefCounted = editor.world.map
	var add := _environment_box.add_child
	var put := func(value: Variant, path: String) -> void: editor.set_environment(path, value)
	# `shown` and `kept` turn the number of the map into the one of the slider and back.
	var number := func(title: String, path: String, low: float, high: float, step: float, usual: float, shown := Callable(), kept := Callable()) -> void:
		var now: float = map.environment(path, usual)
		var changed := func(value: float) -> void: put.call(kept.call(value) if kept.is_valid() else value, path)
		add.call(_line(title, _slider(low, high, step, shown.call(now) if shown.is_valid() else now, changed, editor.commit, 122)))
	var share := func(title: String, path: String, low: float, high: float, usual: float) -> void: number.call(title, path, low, high, 1.0, usual, func(v: float) -> float: return v * 100.0, func(v: float) -> float: return v / 100.0)
	var colour := func(title: String, path: String, usual: Color) -> void: add.call(_line(title, _colour_box(editor.world._colour(path, usual), put.bind(path), editor.commit)))
	var name_from := func(title: String, path: String, names: PackedStringArray, words: String, usual: String) -> void:
		add.call(_line(title, _choice(Array(names).map(func(n: String) -> String: return Texts.of(words + n.replace(" ", "_"))), maxi(names.find(map.environment_text(path, usual)), 0), func(at: int) -> void:
			put.call(names[at], path)
			editor.commit()
			if path.ends_with("PostEffect"):
				_fill_environment.call_deferred(), 184)))

	add.call(_heading("editor.environment.water"))
	name_from.call("editor.environment.kind", "Water/WaterBody/Type", WATERS, "editor.water.", "ocean")
	number.call("editor.environment.height", "Water/WaterBody/Height", 0.0, 120.0, 0.1, 5.0)
	add.call(Look.button(Texts.of("editor.environment.pick"), func() -> void: editor.use(EditorTool.Water.new(editor))))
	number.call("editor.environment.waves", "Water/WaterBody/Waviness", 0.0, 10.0, 0.1, 4.0)
	number.call("editor.environment.wind", "Water/WaterBody/WindAngle", -180.0, 180.0, 1.0, 0.0, rad_to_deg, deg_to_rad)
	number.call("editor.environment.murky", "Water/WaterBody/Murkiness", 0.0, 1.0, 0.01, 0.5)
	colour.call("editor.environment.tint", "Water/WaterBody/Tint", Color(0.1, 0.4, 0.5))
	colour.call("editor.environment.depth", "Water/WaterBody/Color", Color(0.1, 0.25, 0.4))

	add.call(_heading("editor.environment.sun"))
	number.call("editor.environment.direction", "SunRotation/@angle", -180.0, 180.0, 1.0, -0.785, rad_to_deg, deg_to_rad)
	number.call("editor.environment.elevation", "SunElevation/@angle", 0.0, 90.0, 1.0, 0.785, rad_to_deg, deg_to_rad)
	# The map keeps colour and strength of the sun as one value that may be brighter than white.
	var light: Color = editor.world._colour("SunColor", Color(1, 1, 1))
	var sun := {"strength": maxf(light.r, maxf(light.g, light.b)), "colour": light / maxf(light.r, maxf(light.g, maxf(light.b, 0.01)))}
	var shine := func(value: Variant, what: String) -> void:
		sun[what] = value
		put.call(sun.colour * sun.strength, "SunColor")
	add.call(_line("editor.environment.strength", _slider(0.3, 3.0, 0.05, sun.strength, shine.bind("strength"), editor.commit, 122)))
	add.call(_line("editor.environment.light", _colour_box(sun.colour, shine.bind("colour"), editor.commit)))
	colour.call("editor.environment.shade", "AmbientColor", Color(0.4, 0.4, 0.4))

	add.call(_heading("editor.environment.air"))
	name_from.call("editor.environment.sky", "SkySet", PackedStringArray(World.SKIES.keys()), "editor.sky.", "default")
	number.call("editor.environment.haze", "Fog/FogFactor", 0.0, 100.0, 1.0, 0.0, func(v: float) -> float: return v * 10000.0, func(v: float) -> float: return v / 10000.0)
	number.call("editor.environment.haze.most", "Fog/FogThickness", 0.0, 100.0, 1.0, 0.5, func(v: float) -> float: return 100.0 - v * 200.0, func(v: float) -> float: return (100.0 - v) / 200.0)
	colour.call("editor.environment.haze.colour", "Fog/FogColor", Color(0.8, 0.8, 0.9))

	add.call(_heading("editor.environment.picture"))
	name_from.call("editor.environment.effect", "Postproc/PostEffect", EFFECTS, "editor.effect.", "default")
	if map.environment_text("Postproc/PostEffect", "default") != "default":
		share.call("editor.environment.brightness", "Postproc/Brightness", -50.0, 50.0, 0.0)
		share.call("editor.environment.contrast", "Postproc/Contrast", 50.0, 150.0, 1.0)
		share.call("editor.environment.saturation", "Postproc/Saturation", 0.0, 200.0, 1.0)
		number.call("editor.environment.glow", "Postproc/Bloom", 0.0, 100.0, 1.0, 0.2, func(v: float) -> float: return 100.0 - v * 500.0, func(v: float) -> float: return (100.0 - v) / 500.0)


# Files


## Do something that would lose changes; ask before if there are any.
func _careful(action: Callable) -> void:
	if editor.workshop.is_changed():
		windows.question(Texts.of("ask.title"), Texts.of("editor.lose"), [["editor.lose.yes", action], ["ask.cancel", Callable()]])
	else:
		action.call()


func new_map() -> void:
	_careful(func() -> void: windows.open("new", NewMapPage.new(windows, editor), true))


func open_map() -> void:
	_careful(func() -> void:
		var page := MapPage.new(windows, "scenario", "all", editor.map_id if editor.map_id != "" else "none")
		page.taken.connect(func(map: String, _filter: String) -> void:
			if map.begins_with("random/"):
				windows.open("new", NewMapPage.new(windows, editor, map), true)
			else:
				Main.app.edit({"map": map}))
		windows.open("maps", page, true))


func save(anew := false) -> void:
	if editor.map_id.begins_with("own/") and not anew:
		_save_as(editor.map_id.trim_prefix("own/"))
		return
	var start: String = editor.settings.get("Name", "")
	windows.ask_text(Texts.of("editor.save.name"), start, func(name: String) -> void:
		var file := name.validate_filename().strip_edges()
		if file != "" and FileAccess.file_exists(Maps.OWN.path_join(file + ".json")) and editor.map_id != "own/" + file:
			windows.ask.call_deferred(Texts.of("editor.save.replace") % file, _save_as.bind(name))
		else:
			_save_as(name))


func _save_as(name: String) -> void:
	var problem := editor.save(name)
	if problem != "":
		windows.tell.call_deferred(Texts.of("editor.save"), Texts.of(problem))
	else:
		_show_steps()
		_hint.text = Describe.faint(Texts.of("editor.saved") % name)


func _ask_size() -> void:
	windows.open("size", SizePage.new(windows, editor), true)


func _ask_picture() -> void:
	_ask_file(Texts.of("editor.heights.tip"), func(picture: Image) -> void:
		windows.ask_text(Texts.of("editor.heights.most"), "80", func(text: String) -> void:
			if text.is_valid_float():
				editor.heights_from(picture, clampf(float(text), 1.0, 700.0))))


## Let somebody choose a picture from the disk; `action` gets it.
func _ask_file(title: String, action: Callable) -> void:
	var dialog := FileDialog.new()
	dialog.access = FileDialog.ACCESS_FILESYSTEM
	dialog.use_native_dialog = true
	dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	dialog.filters = PackedStringArray(["*.png,*.jpg,*.jpeg,*.webp,*.bmp,*.tga,*.exr;" + Texts.of("editor.heights.files")])
	dialog.title = title
	dialog.file_selected.connect(func(path: String) -> void:
		dialog.queue_free()
		var picture := Image.load_from_file(path)
		if picture == null or picture.is_empty():
			windows.tell(title, Texts.of("editor.heights.bad"))
			return
		action.call(picture))
	dialog.canceled.connect(dialog.queue_free)
	add_child(dialog)
	dialog.popup_centered(Vector2i(900, 600))


## Play the map as it is now and come back afterwards.
func test() -> void:
	if editor.settings.PlayerData.is_empty():
		windows.tell(Texts.of("editor.test"), Texts.of("editor.test.nobody"))
		return
	Main.app.try_map(editor)


func show_menu() -> void:
	windows.question(Texts.of("editor.title"), "", [["editor.save", save.bind(false)], ["editor.leave", func() -> void: _careful.call_deferred(func() -> void: editor.left.emit())], ["editor.stay", Callable()]])


## Asks for a new size and where the old map goes.
class SizePage extends Page:
	func _init(for_windows: Windows, editor: MapEditor) -> void:
		super(for_windows, Texts.of("editor.resize"), Vector2(520, 0))
		var now: int = editor.workshop.size()
		var sizes: Array = [128, 192, 256, 320, 384, 448, 512]
		if not sizes.has(now):
			sizes.append(now)
			sizes.sort()
		var size := OptionButton.new()
		size.focus_mode = Control.FOCUS_NONE
		for entry: int in sizes:
			size.add_item(Texts.of("maps.tiles") % entry)
		size.select(sizes.find(now))
		body.add_child(size)
		body.add_child(Look.label(Texts.of("editor.resize.where"), 17))
		var grid := GridContainer.new()
		grid.columns = 3
		var group := ButtonGroup.new()
		for north in [1, 0, -1]:
			for east in [-1, 0, 1]:
				var button := Button.new()
				button.toggle_mode = true
				button.button_group = group
				button.focus_mode = Control.FOCUS_NONE
				button.custom_minimum_size = Vector2(52, 52)
				button.set_meta("side", Vector2i(east, north))
				button.button_pressed = east == 0 and north == 0
				grid.add_child(button)
		var middle := CenterContainer.new()
		middle.add_child(grid)
		body.add_child(middle)
		var done := Look.button(Texts.of("ask.ok"), func() -> void:
			var new_size: int = sizes[size.selected]
			var side: Vector2i = group.get_pressed_button().get_meta("side")
			var shift := func(where: int) -> int: return [0, (new_size - now) / 2, new_size - now][where + 1]
			windows.close()
			editor.resize(new_size, shift.call(side.x), shift.call(side.y)))
		done.custom_minimum_size.y = 46
		body.add_child(done)
