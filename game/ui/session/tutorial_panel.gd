class_name TutorialPanel
extends PanelContainer
## What a tutorial tells, at the right below the top bar. The newest lesson is bright, the older ones can be read again.

const WIDTH := 470.0

var _hud: Hud
var _version := -1
var _text := Look.rich("", 18)
var _warning := Look.rich("", 17)
var _scroll := ScrollContainer.new()
var _ready_button: Button
var _leave: Button


func _init(hud: Hud) -> void:
	_hud = hud
	add_theme_stylebox_override("panel", Look.panel_box(16.0))
	set_anchors_preset(Control.PRESET_TOP_RIGHT)
	offset_left = -WIDTH - 10
	offset_right = -10
	offset_top = Hud.TOP + 12
	_text.fit_content = true
	_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_warning.fit_content = true
	_warning.visible = false
	_scroll.custom_minimum_size = Vector2(0, 40)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.add_child(_text)
	_ready_button = Look.button(Texts.of("tutorial.ready"), func() -> void: _hud.session.game.order(JSON.stringify("Ready")), "check")
	_leave = Look.button(Texts.of("tutorial.leave"), func() -> void: _hud.left_match.emit(), "exit")
	var hide_button := Slot.new(30)
	hide_button.show_sign("cancel")
	hide_button.pressed.connect(func() -> void: visible = false)
	Tips.attach(hide_button, func() -> String: return Texts.of("tutorial.hide") % Hotkeys.label("tutorial"))
	var title := Look.title(Texts.of("menu.tutorial"), 24)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_ready_button.size_flags_horizontal = Control.SIZE_SHRINK_END
	_leave.size_flags_horizontal = Control.SIZE_SHRINK_END
	add_child(Look.column([Look.row([title, hide_button]), _scroll, _warning, _ready_button, _leave], 8))


func refresh() -> void:
	var game: Game = _hud.session.game
	var version: int = game.tutorial_version()
	if version == _version:
		return
	_version = version
	var facts: Dictionary = game.tutorial()
	var lessons: Array = facts.lessons
	var parts: PackedStringArray = []
	for number: int in lessons.size():
		var words := ""
		for line: Dictionary in lessons[number]:
			var text := Texts.of(line.text)
			if line.key != "":
				text = text.replace("%(hotkey)s", "[color=#%s][b]%s[/b][/color]" % [Look.GOLD.to_html(false), Hotkeys.label(line.key)]).replace("%(hotkey)", Hotkeys.label(line.key))
			words += text
		words = words.strip_edges()
		parts.append(words if number == lessons.size() - 1 else "[color=#%s]%s[/color]" % [Look.DIM.to_html(false), words])
	_text.text = "\n\n".join(parts)
	_warning.visible = facts.warning != ""
	_warning.text = Describe.bad(Texts.of(facts.warning))
	_ready_button.visible = facts.asks and not _hud.session.watching
	_leave.visible = facts.last
	var newest := RegEx.create_from_string("\\[/?(b|color)[^\\]]*\\]").sub(parts[-1] if not parts.is_empty() else "", "", true)
	_to_the_newest.call_deferred(newest.length())


## The beginning of the newest lesson at the upper edge.
func _to_the_newest(letters: int) -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	if is_inside_tree():
		_scroll.custom_minimum_size.y = clampf(_text.get_content_height(), 40, 280)
		offset_bottom = offset_top
		await get_tree().process_frame
		_scroll.scroll_vertical = int(_text.get_line_offset(_text.get_character_line(maxi(_text.get_parsed_text().length() - letters, 0))))
