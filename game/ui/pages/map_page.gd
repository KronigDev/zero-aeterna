class_name MapPage
extends Page
## All maps with pictures. In the match setup one of them can be taken from here.

signal taken(map: String, filter: String)

const CARD := Vector2(218, 196)

var _chooses := false
var _kind := "random"
var _filter := "default"
var _map := ""
var _grid := HFlowContainer.new()
var _kinds := {}
var _filters := OptionButton.new()
var _filter_names: PackedStringArray = []
var _search := LineEdit.new()
var _picture := TextureRect.new()
var _name := Look.title("", 24)
var _facts := Look.rich("", 16)
var _about := Look.rich("", 17)
var _take: Button


func _init(for_windows: Windows, kind := "random", filter := "default", map := "") -> void:
	super(for_windows, Texts.of("maps.title"))
	_chooses = map != ""
	_kind = kind
	_filter = filter
	_map = map
	fill()
	var top := Look.row([], 8)
	for name: String in Maps.TYPES:
		var button := Look.button(Texts.of("setup.kind." + name), func() -> void: _show_kind(name))
		button.toggle_mode = true
		_kinds[name] = button
		top.add_child(button)
	_filters.focus_mode = Control.FOCUS_NONE
	_filters.custom_minimum_size.x = 230
	_filters.item_selected.connect(func(at: int) -> void:
		_filter = _filter_names[at]
		_list_maps())
	top.add_child(Look.space())
	top.add_child(_filters)
	_search.placeholder_text = Texts.of("maps.search")
	_search.custom_minimum_size.x = 240
	_search.clear_button_enabled = true
	_search.text_changed.connect(func(_text: String) -> void: _list_maps())
	top.add_child(_search)
	body.add_child(top)

	_grid.add_theme_constant_override("h_separation", 8)
	_grid.add_theme_constant_override("v_separation", 8)
	var left_side := Page.scroll(_grid)
	left_side.size_flags_stretch_ratio = 2.6
	var right_side := Look.column([], 8)
	right_side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_side.custom_minimum_size.x = 430
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.frame("slot", 12, 7.0))
	_picture.custom_minimum_size = Vector2(410, 308)
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	frame.add_child(_picture)
	_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_take = Look.button(Texts.of("maps.take" if _chooses else "maps.play"), _done, "play")
	_take.custom_minimum_size.y = 48
	for part: Control in [frame, _name, _facts, Page.scroll(_about), _take]:
		right_side.add_child(part)
	var columns := Look.row([left_side, right_side], 20)
	columns.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(columns)
	_show_kind(kind)


func _show_kind(name: String) -> void:
	_kind = name
	for other: String in _kinds:
		(_kinds[other] as Button).set_pressed_no_signal(other == name)
	_filter_names = Maps.filters(name)
	if not _filter_names.has(_filter):
		_filter = "default" if _filter_names.has("default") else "all"
	_filters.clear()
	for filter in _filter_names:
		_filters.add_item(Texts.of("setup.filter." + filter))
	_filters.select(_filter_names.find(_filter))
	_list_maps()


func _list_maps() -> void:
	Look.clear(_grid)
	var wanted := _search.text.strip_edges().to_lower()
	var maps: PackedStringArray = []
	for map in Maps.list(_kind, _filter):
		if wanted == "" or wanted in Maps.name_of(map).to_lower() or wanted in Maps.about(map).to_lower():
			maps.append(map)
	for map in maps:
		_grid.add_child(_card(map))
	if maps.is_empty():
		_grid.add_child(Look.label(Texts.of("maps.none"), 18, Look.MUTED))
	_mark(_map if maps.has(_map) else maps[0] if not maps.is_empty() else "")


func _card(map: String) -> Button:
	var card := Button.new()
	card.custom_minimum_size = CARD
	card.focus_mode = Control.FOCUS_NONE
	card.toggle_mode = true
	card.set_meta("map", map)
	card.clip_contents = true
	card.pressed.connect(func() -> void: _mark(map))
	card.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.double_click and event.button_index == MOUSE_BUTTON_LEFT:
			_map = map
			_done())
	var picture := TextureRect.new()
	picture.texture = Maps.preview(map)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	picture.offset_left = 8
	picture.offset_top = 8
	picture.offset_right = -8
	picture.offset_bottom = -38
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(picture)
	var words := Look.label(Maps.name_of(map), 16, Look.CREAM, Look.bold)
	words.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	words.offset_top = -35
	words.offset_left = 8
	words.offset_right = -8
	words.offset_bottom = -6
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	words.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	card.add_child(words)
	return card


func _mark(map: String) -> void:
	_map = map
	for card in _grid.get_children():
		if card is Button:
			(card as Button).set_pressed_no_signal(card.get_meta("map") == map)
	_take.disabled = map == ""
	_picture.texture = Maps.preview(map) if map != "" else null
	_name.text = Maps.name_of(map) if map != "" else ""
	_about.text = Maps.about(map) if map != "" else ""
	var lines: PackedStringArray = []
	if map != "":
		lines.append(Texts.of("maps.any") if _kind == "random" else Texts.of("maps.players") % Maps.players(map))
		if Maps.facts(map).has("Size"):
			lines.append(Texts.of("maps.tiles") % int(Maps.facts(map).Size))
	_facts.text = Describe.faint(" · ".join(lines))


func _done() -> void:
	if _map == "":
		return
	if _chooses:
		var map := _map
		var filter := _filter
		windows.close()
		taken.emit(map, filter)
	else:
		Main.app.set_up(_map, _filter)
