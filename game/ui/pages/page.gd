class_name Page
extends PanelContainer
## A window with a title. Pages know their windows and, during a match, the interface of the match.

var windows: Windows
var hud: Hud:
	get:
		return windows.hud
var session: Session:
	get:
		return windows.hud.session if windows.hud else null
var body := VBoxContainer.new()
var heading: Label
var close_button := Slot.new(34)


func _init(for_windows: Windows, title: String, room := Vector2(560, 0)) -> void:
	windows = for_windows
	custom_minimum_size = room
	add_theme_stylebox_override("panel", Look.frame("panel", 16, 22.0))
	mouse_filter = Control.MOUSE_FILTER_STOP
	set_anchors_preset(Control.PRESET_CENTER)
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	grow_vertical = Control.GROW_DIRECTION_BOTH
	var frame := VBoxContainer.new()
	frame.add_theme_constant_override("separation", 10)
	add_child(frame)
	heading = Look.title(title, 26)
	heading.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	close_button.show_sign("cancel")
	close_button.pressed.connect(func() -> void: windows.close())
	var top := Look.row([heading, close_button])
	frame.add_child(top)
	var line := TextureRect.new()
	line.texture = load(Look.FRAMES + "meander.png")
	line.stretch_mode = TextureRect.STRETCH_TILE
	line.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	line.custom_minimum_size.y = 16
	line.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	line.modulate = Color(1, 1, 1, 0.8)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(line)
	body.add_theme_constant_override("separation", 8)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame.add_child(body)


## Take the whole screen apart from a small margin.
func fill(margin := 28.0) -> void:
	custom_minimum_size = Vector2.ZERO
	set_anchors_preset(Control.PRESET_FULL_RECT)
	offset_left = margin
	offset_top = margin
	offset_right = -margin
	offset_bottom = -margin


## Called when the match moved on.
func refresh() -> void:
	pass


## A key that the page wants for itself. Returns true if it was used.
func on_key(_name: String) -> bool:
	return false


## Buttons that sort a list. `columns` has a name and a text for each; `chosen` gets the name and whether the order goes up.
static func sorter(columns: Array, name: String, up: bool, chosen: Callable) -> HBoxContainer:
	var now := {"name": name, "up": up}
	var row := Look.row([Look.label(Texts.of("sort.by"), 15, Look.MUTED)], 8)
	var buttons := {}
	var mark := func() -> void:
		for other: Array in columns:
			var button: Button = buttons[other[0]]
			button.text = Texts.of(other[1]) + (("  ▲" if now.up else "  ▼") if other[0] == now.name else "")
			button.set_pressed_no_signal(other[0] == now.name)
	for column: Array in columns:
		var button := Look.button("", func() -> void:
			now.up = not now.up if now.name == column[0] else true
			now.name = column[0]
			mark.call()
			chosen.call(now.name, now.up))
		button.toggle_mode = true
		button.add_theme_font_size_override("font_size", 15)
		buttons[column[0]] = button
		row.add_child(button)
	mark.call()
	return row


## Sort by one fact of each entry, words as a human would do it.
static func sort_by(list: Array[Dictionary], fact: Callable, up: bool) -> void:
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var first: Variant = fact.call(a)
		var second: Variant = fact.call(b)
		if first is String:
			var order := (first as String).naturalnocasecmp_to(second)
			return order < 0 if up else order > 0
		return first < second if up else first > second)


static func scroll(content: Control, height := 0.0) -> ScrollContainer:
	var made := ScrollContainer.new()
	made.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	made.size_flags_vertical = Control.SIZE_EXPAND_FILL
	made.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	made.custom_minimum_size.y = height
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	made.add_child(content)
	return made
