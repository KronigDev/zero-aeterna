class_name Look
extends RefCounted
## How the interface looks: colours, fonts, frames and the theme made of them.

const INK := Color("17110d")
const CREAM := Color("f3e8d2")
const MUTED := Color("bfae90")
const DIM := Color("8a7b64")
const GOLD := Color("f0c777")
const BRONZE := Color("a9743b")
const GOOD := Color("a5d273")
const BAD := Color("ff7d63")
const WARN := Color("f5bd55")
const RESOURCE := {"food": Color("e9a35b"), "wood": Color("c98f57"), "stone": Color("d8d2c4"), "metal": Color("e8c05c")}

const FRAMES := "res://art/ui/frames/"
const FONTS := "res://art/ui/fonts/"

static var body: Font = _modern(FONTS + "AlegreyaSans-Medium.ttf")
static var bold: Font = _modern(FONTS + "AlegreyaSans-Bold.ttf")
static var italic: Font = _modern(FONTS + "AlegreyaSans-Italic.ttf")
static var head: Font = _weighted(FONTS + "Cinzel.ttf", 640)
static var prose: Font = _weighted(FONTS + "Alegreya.ttf", 430)
static var _boxes := {}
static var _theme: Theme


## Numbers as high as capitals and all of the same width, so that they do not jump while they change.
static func _modern(path: String) -> FontVariation:
	var font := FontVariation.new()
	font.base_font = load(path)
	var server := TextServerManager.get_primary_interface()
	font.opentype_features = {server.name_to_tag("lnum"): 1, server.name_to_tag("tnum"): 1}
	return font


static func _weighted(path: String, weight: int) -> Font:
	var font := _modern(path)
	font.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
	return font


## A rendered frame that keeps its corners whatever size it gets. `room` is the space between frame and content.
static func frame(name: String, corner: int, room: float, draw_middle := true, scale := 1.0) -> StyleBoxTexture:
	var key := "%s %d %.1f %s" % [name, corner, room, draw_middle]
	if _boxes.has(key):
		return _boxes[key]
	var box := StyleBoxTexture.new()
	box.texture = load(FRAMES + name + ".png")
	box.set_texture_margin_all(corner * scale)
	box.set_content_margin_all(room)
	box.draw_center = draw_middle
	box.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	box.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	_boxes[key] = box
	return box


static func flat(colour: Color, radius := 4, border := Color.TRANSPARENT, room := 6.0) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.set_corner_radius_all(radius)
	box.set_content_margin_all(room)
	if border.a > 0.0:
		box.border_color = border
		box.set_border_width_all(1)
	return box


static func panel_box(room := 18.0) -> StyleBox:
	return frame("panel", 16, room)


static func light_box(room := 12.0) -> StyleBox:
	return frame("panel_light", 14, room)


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	_theme = t
	t.default_font = body
	t.default_font_size = 17
	t.set_stylebox("panel", "PanelContainer", panel_box())
	t.set_stylebox("panel", "Panel", panel_box())
	t.set_stylebox("panel", "TooltipPanel", light_box(10.0))
	t.set_color("font_color", "Label", CREAM)
	t.set_color("font_shadow_color", "Label", Color(0, 0, 0, 0.7))
	t.set_constant("shadow_offset_x", "Label", 1)
	t.set_constant("shadow_offset_y", "Label", 1)
	for kind: String in ["normal_font", "bold_font", "italics_font", "bold_italics_font", "mono_font"]:
		t.set_font(kind, "RichTextLabel", {"bold_font": bold, "italics_font": italic}.get(kind, body))
		t.set_font_size(kind + "_size", "RichTextLabel", 17)
	t.set_color("default_color", "RichTextLabel", CREAM)
	t.set_color("font_shadow_color", "RichTextLabel", Color(0, 0, 0, 0.6))
	t.set_constant("line_separation", "RichTextLabel", 1)

	for kind: String in ["Button", "OptionButton", "MenuButton"]:
		t.set_stylebox("normal", kind, _button("button"))
		t.set_stylebox("hover", kind, _button("button_hot"))
		t.set_stylebox("pressed", kind, _button("button_down"))
		t.set_stylebox("hover_pressed", kind, _button("button_hot"))
		t.set_stylebox("disabled", kind, _button("button_off"))
		t.set_stylebox("focus", kind, StyleBoxEmpty.new())
		t.set_font("font", kind, bold)
		t.set_font_size("font_size", kind, 18)
		t.set_color("font_color", kind, CREAM)
		t.set_color("font_hover_color", kind, Color.WHITE)
		t.set_color("font_pressed_color", kind, GOLD)
		t.set_color("font_hover_pressed_color", kind, GOLD)
		t.set_color("font_focus_color", kind, CREAM)
		t.set_color("font_disabled_color", kind, DIM)
		t.set_constant("h_separation", kind, 8)
	t.set_constant("arrow_margin", "OptionButton", 12)

	for kind: String in ["CheckBox", "CheckButton"]:
		for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
			t.set_stylebox(state, kind, StyleBoxEmpty.new())
		t.set_color("font_color", kind, CREAM)
		t.set_color("font_hover_color", kind, Color.WHITE)
		t.set_color("font_pressed_color", kind, CREAM)
		t.set_color("font_hover_pressed_color", kind, Color.WHITE)
		t.set_color("font_disabled_color", kind, DIM)
		t.set_constant("h_separation", kind, 8)
	t.set_icon("checked", "CheckBox", _tick(true, 1.0))
	t.set_icon("unchecked", "CheckBox", _tick(false, 1.0))
	t.set_icon("checked_disabled", "CheckBox", _tick(true, 0.45))
	t.set_icon("unchecked_disabled", "CheckBox", _tick(false, 0.45))

	for kind: String in ["LineEdit", "TextEdit"]:
		t.set_stylebox("normal", kind, flat(Color(0.03, 0.022, 0.016, 0.9), 4, Color(BRONZE, 0.7), 8))
		t.set_stylebox("focus", kind, flat(Color(0, 0, 0, 0), 4, GOLD, 8))
		t.set_stylebox("read_only", kind, flat(Color(0.05, 0.04, 0.03, 0.7), 4, Color(DIM, 0.4), 8))
		t.set_color("font_color", kind, CREAM)
		t.set_color("font_placeholder_color", kind, DIM)
		t.set_color("caret_color", kind, GOLD)
		t.set_color("selection_color", kind, Color(BRONZE, 0.6))

	t.set_stylebox("panel", "PopupMenu", flat(Color(0.07, 0.05, 0.037, 0.98), 5, BRONZE, 6))
	t.set_stylebox("hover", "PopupMenu", flat(Color(0.32, 0.14, 0.06, 0.95), 3, Color.TRANSPARENT, 4))
	t.set_color("font_color", "PopupMenu", CREAM)
	t.set_color("font_hover_color", "PopupMenu", Color.WHITE)
	t.set_color("font_disabled_color", "PopupMenu", DIM)
	t.set_constant("v_separation", "PopupMenu", 7)
	t.set_stylebox("panel", "PopupPanel", panel_box())

	for kind: String in ["VScrollBar", "HScrollBar"]:
		t.set_stylebox("scroll", kind, flat(Color(0, 0, 0, 0.35), 5, Color.TRANSPARENT, 5))
		t.set_stylebox("grabber", kind, flat(Color(BRONZE, 0.75), 5))
		t.set_stylebox("grabber_highlight", kind, flat(Color(GOLD, 0.85), 5))
		t.set_stylebox("grabber_pressed", kind, flat(GOLD, 5))
	for kind: String in ["HSlider", "VSlider"]:
		t.set_stylebox("slider", kind, flat(Color(0, 0, 0, 0.55), 4, Color(BRONZE, 0.5), 4))
		t.set_stylebox("grabber_area", kind, flat(Color(BRONZE, 0.9), 4, Color.TRANSPARENT, 4))
		t.set_stylebox("grabber_area_highlight", kind, flat(Color(GOLD, 0.9), 4, Color.TRANSPARENT, 4))
		for state: String in ["grabber", "grabber_highlight", "grabber_disabled"]:
			t.set_icon(state, kind, small("knob", 22))
	t.set_stylebox("background", "ProgressBar", flat(Color(0, 0, 0, 0.6), 3, Color(BRONZE, 0.6), 0))
	t.set_stylebox("fill", "ProgressBar", flat(GOLD, 3, Color.TRANSPARENT, 0))

	t.set_stylebox("panel", "TabContainer", flat(Color(0, 0, 0, 0.18), 4, Color(BRONZE, 0.5), 14))
	for kind: String in ["TabContainer", "TabBar"]:
		t.set_stylebox("tab_selected", kind, _tab(Color(0.30, 0.13, 0.06, 0.95), GOLD))
		t.set_stylebox("tab_hovered", kind, _tab(Color(0.20, 0.10, 0.05, 0.9), BRONZE))
		t.set_stylebox("tab_unselected", kind, _tab(Color(0.10, 0.07, 0.05, 0.85), Color(BRONZE, 0.5)))
		t.set_stylebox("tab_disabled", kind, _tab(Color(0.08, 0.07, 0.06, 0.6), Color(DIM, 0.3)))
		t.set_stylebox("tab_focus", kind, StyleBoxEmpty.new())
		t.set_font("font", kind, bold)
		t.set_color("font_selected_color", kind, GOLD)
		t.set_color("font_hovered_color", kind, CREAM)
		t.set_color("font_unselected_color", kind, MUTED)
	for kind: String in ["ItemList", "Tree"]:
		t.set_stylebox("panel", kind, flat(Color(0, 0, 0, 0.35), 4, Color(BRONZE, 0.45), 6))
		t.set_stylebox("focus", kind, StyleBoxEmpty.new())
		for state: String in ["selected", "selected_focus", "hovered_selected", "hovered_selected_focus"]:
			t.set_stylebox(state, kind, flat(Color(0.36, 0.16, 0.07, 0.95), 3))
		t.set_stylebox("hovered", kind, flat(Color(1, 0.9, 0.7, 0.07), 3))
		t.set_stylebox("cursor", kind, StyleBoxEmpty.new())
		t.set_stylebox("cursor_unfocused", kind, StyleBoxEmpty.new())
		t.set_color("font_color", kind, CREAM)
		t.set_color("font_selected_color", kind, Color.WHITE)
		t.set_color("font_hovered_color", kind, Color.WHITE)
		t.set_color("guide_color", kind, Color(BRONZE, 0.15))
	t.set_constant("separation", "HBoxContainer", 8)
	t.set_constant("separation", "VBoxContainer", 6)
	t.set_stylebox("separator", "HSeparator", _line())
	return t


static func _button(name: String) -> StyleBox:
	var box: StyleBoxTexture = frame(name, 12, 8.0)
	box.content_margin_left = 16.0
	box.content_margin_right = 16.0
	return box


static func _tab(colour: Color, border: Color) -> StyleBoxFlat:
	var box := flat(colour, 0, border, 7)
	box.corner_radius_top_left = 5
	box.corner_radius_top_right = 5
	box.border_width_bottom = 0
	box.content_margin_left = 16
	box.content_margin_right = 16
	return box


static func _line() -> StyleBoxLine:
	var line := StyleBoxLine.new()
	line.color = Color(BRONZE, 0.55)
	line.grow_begin = 0
	line.grow_end = 0
	return line


## A frame picture in another size, for icons of the theme.
static func small(name: String, side: int) -> ImageTexture:
	var picture: Image = (load(FRAMES + name + ".png") as Texture2D).get_image()
	if picture.is_compressed():
		picture.decompress()
	picture.resize(side, side, Image.INTERPOLATE_LANCZOS)
	return ImageTexture.create_from_image(picture)


static func _tick(on: bool, strength: float) -> ImageTexture:
	var side := 22
	var picture := Image.create_empty(side * 4, side * 4, false, Image.FORMAT_RGBA8)
	for y in side * 4:
		for x in side * 4:
			var p := Vector2(x, y) / 4.0
			var edge := maxf(absf(p.x - side / 2.0), absf(p.y - side / 2.0))
			var colour := Color(0.03, 0.02, 0.015, 0.9) if edge < 9.0 else Color(BRONZE, 1.0) if edge < 10.2 else Color.TRANSPARENT
			if on:
				var a := Geometry2D.get_closest_point_to_segment(p, Vector2(5.5, 11.5), Vector2(9.5, 15.5)).distance_to(p)
				var b := Geometry2D.get_closest_point_to_segment(p, Vector2(9.5, 15.5), Vector2(17, 5.5)).distance_to(p)
				if minf(a, b) < 1.7:
					colour = GOLD
			colour.a *= strength
			picture.set_pixel(x, y, colour)
	picture.resize(side, side, Image.INTERPOLATE_LANCZOS)
	return ImageTexture.create_from_image(picture)


# Small helpers for building pages


static func label(text: String, size := 17, colour := CREAM, font: Font = null) -> Label:
	var made := Label.new()
	made.text = text
	made.add_theme_font_size_override("font_size", size)
	made.add_theme_color_override("font_color", colour)
	if font:
		made.add_theme_font_override("font", font)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return made


static func title(text: String, size := 26) -> Label:
	return label(text, size, GOLD, head)


static func rich(text := "", size := 17) -> RichTextLabel:
	var made := RichTextLabel.new()
	made.bbcode_enabled = true
	made.fit_content = true
	made.scroll_active = false
	made.text = text
	for kind: String in ["normal", "bold", "italics"]:
		made.add_theme_font_size_override(kind + "_font_size", size)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return made


static func button(text: String, action: Callable, icon := "") -> Button:
	var made := Button.new()
	made.text = text
	made.pressed.connect(action)
	made.focus_mode = Control.FOCUS_NONE
	if icon != "":
		made.icon = Pictures.sign_of(icon)
		made.expand_icon = false
		made.add_theme_constant_override("icon_max_width", 24)
	return made


static func row(children: Array, gap := 8) -> HBoxContainer:
	var made := HBoxContainer.new()
	made.add_theme_constant_override("separation", gap)
	for child: Control in children:
		made.add_child(child)
	return made


static func column(children: Array, gap := 6) -> VBoxContainer:
	var made := VBoxContainer.new()
	made.add_theme_constant_override("separation", gap)
	for child: Control in children:
		made.add_child(child)
	return made


static func space(horizontal := true) -> Control:
	var made := Control.new()
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if horizontal:
		made.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	else:
		made.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return made


static func clear(parent: Node) -> void:
	for child in parent.get_children():
		parent.remove_child(child)
		child.queue_free()


## Let the keyboard write here. When this is called later, the page may be gone already.
static func focus(field: Variant) -> void:
	if is_instance_valid(field) and field.is_inside_tree():
		field.grab_focus()
