class_name TopBar
extends Control
## Resources and people at the left, the own civilisation in the middle, time and windows at the right.

const RESOURCES: PackedStringArray = ["food", "wood", "stone", "metal"]

var _hud: Hud
var _amounts: Array[Label] = []
var _workers: Array[Label] = []
var _population := Look.label("", 21, Look.CREAM, Look.bold)
var _time := Look.label("", 20, Look.CREAM, Look.bold)
var _emblem := TextureRect.new()
var _emblem_paint := TextureRect.new()
var _pips: Array[Panel] = []
var _speed := Button.new()
var _speeds := PopupMenu.new()
var _all_workers := Look.label("", 15, Look.GOLD, Look.bold)
var _views := OptionButton.new()
var _follow := CheckBox.new()
var _own: Array[Control] = []
var _buttons := {}
var _blink := 0.0

const SPEEDS := [0.1, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 5.0, 10.0, 20.0]
## Whoever still plays cannot go faster.
const FASTEST_WHILE_PLAYING := 2.0
const SORTINGS: PackedStringArray = ["top.sort.ascending", "top.sort.none", "top.sort.descending"]


func _init(hud: Hud) -> void:
	_hud = hud
	set_anchors_preset(Control.PRESET_TOP_WIDE)
	custom_minimum_size.y = Hud.TOP
	mouse_filter = Control.MOUSE_FILTER_STOP


func _ready() -> void:
	offset_bottom = Hud.TOP
	var back := Panel.new()
	back.add_theme_stylebox_override("panel", Look.frame("panel", 16, 0.0))
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	back.offset_left = -12
	back.offset_right = 12
	back.offset_top = -14
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(back)

	var left := HBoxContainer.new()
	left.add_theme_constant_override("separation", 22)
	left.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	left.offset_left = 14
	left.offset_bottom = -5
	add_child(left)
	for name in RESOURCES:
		var amount := Look.label("0", 21, Look.CREAM, Look.bold)
		var workers := Look.label("0", 15, Look.MUTED, Look.bold)
		workers.custom_minimum_size.x = 20
		amount.custom_minimum_size.x = 50
		_amounts.append(amount)
		_workers.append(workers)
		var group := _group(Look.FRAMES + "res_%s.png" % name, [amount, workers])
		left.add_child(group)
		_own.append(group)
		Tips.attach(group, _explain_resource.bind(_amounts.size() - 1))
	_population.custom_minimum_size.x = 76
	_all_workers.custom_minimum_size.x = 20
	var people := _group(Look.FRAMES + "res_population.png", [_population, _all_workers])
	left.add_child(people)
	_own.append(people)
	Tips.attach(people, _explain_population)
	for part in _own:
		part.gui_input.connect(_change_order)
	_views.focus_mode = Control.FOCUS_NONE
	_views.visible = false
	_views.item_selected.connect(func(at: int) -> void: _hud.session.look_as(_views.get_item_id(at) - 1))
	_follow.focus_mode = Control.FOCUS_NONE
	_follow.visible = false
	_follow.text = Texts.of("view.follow")
	_follow.toggled.connect(func(on: bool) -> void: _hud.session.follow_orders = on)
	Tips.attach(_follow, func() -> String: return Describe.command("view.follow"))
	left.add_child(_views)
	left.add_child(_follow)
	left.move_child(_follow, 0)
	left.move_child(_views, 0)

	var right := HBoxContainer.new()
	right.alignment = BoxContainer.ALIGNMENT_END
	right.add_theme_constant_override("separation", 4)
	right.set_anchors_preset(Control.PRESET_RIGHT_WIDE)
	right.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	right.offset_right = -10
	right.offset_bottom = -5
	add_child(right)
	var clock := HBoxContainer.new()
	clock.add_child(_picture(Pictures.sign_of("time"), 24))
	clock.add_child(_time)
	clock.mouse_filter = Control.MOUSE_FILTER_STOP
	right.add_child(clock)
	Tips.attach(clock, _explain_time)
	_speed.focus_mode = Control.FOCUS_NONE
	_speed.flat = true
	_speed.add_theme_color_override("font_color", Look.MUTED)
	_speed.pressed.connect(func() -> void:
		if _hud.session.net and not _hud.session.net.hosts():
			return
		_offer_speeds()
		_speeds.position = Vector2i(_speed.get_screen_position() + Vector2(0, _speed.size.y))
		_speeds.popup())
	right.add_child(_speed)
	Tips.attach(_speed, func() -> String: return Describe.command("speed.button"))
	add_child(_speeds)
	_speeds.id_pressed.connect(func(at: int) -> void: _hud.session.set_speed(SPEEDS[at]))
	for entry: Array in [["pause", "pause", "pause"], ["objectives", "objectives", "match_settings"], ["diplomacy", "diplomacy", "diplomacy"], ["trade", "barter", "barter"], ["overview", "buildings", "overview"], ["chat", "chat", "chat"], ["summary", "summary", "summary"], ["menu", "menu", "menu"]]:
		var button := Slot.new(36)
		button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		button.show_sign(entry[1])
		button.pressed.connect(_press.bind(entry[0]))
		Tips.attach(button, func() -> String: return Describe.command("top." + entry[0], entry[2]))
		right.add_child(button)
		_buttons[entry[0]] = button
	_build_medallion()


func _press(name: String) -> void:
	if name == "pause":
		_hud.session.pause(not _hud.session.paused_here())
	else:
		_hud.windows.toggle(name)


func _picture(texture: Texture2D, side: float) -> TextureRect:
	var made := TextureRect.new()
	made.texture = texture
	made.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	made.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	made.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	made.custom_minimum_size = Vector2(side, side)
	made.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return made


func _group(picture: String, parts: Array) -> HBoxContainer:
	var made := HBoxContainer.new()
	made.add_theme_constant_override("separation", 6)
	made.mouse_filter = Control.MOUSE_FILTER_STOP
	made.add_child(_picture(load(picture), 32))
	for part: Control in parts:
		part.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		made.add_child(part)
	return made


func _build_medallion() -> void:
	var holder := Control.new()
	holder.set_anchors_preset(Control.PRESET_CENTER_TOP)
	holder.offset_left = -52
	holder.offset_right = 52
	holder.offset_bottom = 122
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(holder)
	var button := TextureButton.new()
	button.size = Vector2(104, 104)
	button.position = Vector2(0, -4)
	button.focus_mode = Control.FOCUS_NONE
	button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	button.pressed.connect(func() -> void: _hud.windows.toggle("structree"))
	holder.add_child(button)
	for part: TextureRect in [_emblem_paint, _emblem]:
		part.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		part.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		part.set_anchors_preset(Control.PRESET_FULL_RECT)
		part.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(part)
	button.mouse_entered.connect(func() -> void: _emblem.modulate = Color(1.18, 1.14, 1.05))
	button.mouse_exited.connect(func() -> void: _emblem.modulate = Color.WHITE)
	Tips.attach(button, _explain_civ)
	for i in 3:
		var pip := Panel.new()
		pip.size = Vector2(12, 12)
		pip.position = Vector2(52 + (i - 1) * 20 - 6, 102 - absi(i - 1) * 7)
		pip.mouse_filter = Control.MOUSE_FILTER_IGNORE
		holder.add_child(pip)
		_pips.append(pip)


func refresh() -> void:
	var me: Dictionary = _hud.session.me()
	var game: Node = _hud.session.game
	var watching: bool = _hud.session.watching
	# Nobody's resources can be shown while one sees everything.
	for part: Control in _own:
		part.visible = game.viewer() > 0
	if _views.visible != watching:
		_views.visible = watching
		_views.clear()
		_views.add_item(Texts.of("view.all"), 0)
		for number in range(1, game.player_count()):
			_views.add_item(Texts.of(game.player(number).name), number + 1)
	if watching and _views.get_selected_id() != game.viewer() + 1:
		_views.select(_views.get_item_index(game.viewer() + 1))
	_follow.visible = watching and game.viewer() >= 0
	var gathering := 0
	for count: int in me.gatherers:
		gathering += count
	_all_workers.text = str(gathering)
	_all_workers.add_theme_color_override("font_color", Look.GOLD if gathering > 0 else Look.MUTED)
	for i in RESOURCES.size():
		_amounts[i].text = str(int(me.resources[i])) if game.viewer() > 0 else "–"
		_workers[i].text = str(me.gatherers[i])
		_workers[i].add_theme_color_override("font_color", Look.BAD if me.gatherers[i] == 0 else Look.MUTED)
	_population.text = "%d/%d (%d)" % [me.population, me.limit, me.most]
	var full: bool = me.training_blocked and game.viewer() > 0
	_blink = fmod(_blink + 0.5, 2.0) if full else 0.0
	_population.add_theme_color_override("font_color", Look.BAD if full and _blink < 1.0 else Look.WARN if me.limit - me.population <= 3 and me.limit < me.most else Look.CREAM)
	var clocks: PackedStringArray = []
	if Settings.on("show_time"):
		clocks.append(Texts.clock(game.seconds()))
	if Settings.on("show_clock"):
		var now := Time.get_time_dict_from_system()
		clocks.append("%02d:%02d" % [now.hour, now.minute])
	if Settings.on("show_fps"):
		clocks.append("%d fps" % Engine.get_frames_per_second())
	_time.text = "  ·  ".join(clocks)
	_speed.text = "%s×" % Texts.number(game.get_speed(), 2)
	if game.get_speed() > FASTEST_WHILE_PLAYING and _plays():
		# A saved match of somebody who watched, or an old one.
		_hud.session.set_speed(FASTEST_WHILE_PLAYING)
	(_buttons.pause as Slot).show_sign("play" if _hud.session.paused_here() else "pause")
	var civ: String = me.civ if game.viewer() > 0 else "random"
	_emblem.texture = Pictures.emblem(civ)
	var phase: int = ["phase_village", "phase_town", "phase_city"].find(me.phase)
	for i in 3:
		var on: bool = i <= phase and game.viewer() > 0
		_pips[i].add_theme_stylebox_override("panel", Look.flat(Look.GOLD if on else Color(0.08, 0.06, 0.04, 0.95), 6, Color("3a2410") if on else Look.BRONZE, 0))


## Somebody in front of this computer still plays and does not only watch.
func _plays() -> bool:
	return not _hud.session.watching and _hud.session.game.player(maxi(_hud.session.mine, 0)).get("state", "") == "active"


func _offer_speeds() -> void:
	_speeds.clear()
	for i in SPEEDS.size():
		if SPEEDS[i] <= FASTEST_WHILE_PLAYING or not _plays():
			_speeds.add_radio_check_item("%s×" % Texts.number(SPEEDS[i], 2), i)
			_speeds.set_item_checked(-1, is_equal_approx(SPEEDS[i], _hud.session.game.get_speed()))


## A click on a counter changes the order in which its hint names the others.
func _change_order(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		Settings.put("tooltip_order", (int(Settings.number("tooltip_order")) + 2) % 3 - 1)
		Tips.refresh()


func _explain_resource(index: int) -> String:
	var name := RESOURCES[index]
	var me: Dictionary = _hud.session.me()
	var text := "[b]%s[/b]\n%s\n%s" % [Describe._tint(Texts.of("resource." + name), Look.GOLD), Texts.of("resource.%s.tip" % name), Texts.of("resource.workers") % me.gatherers[index]]
	return text + _others(func(facts: Dictionary) -> Array: return [str(int(facts.resources[index])), facts.resources[index]])


func _explain_population() -> String:
	var me: Dictionary = _hud.session.me()
	var text := "[b]%s[/b]\n%s\n%s" % [Describe._tint(Texts.of("resource.population"), Look.GOLD), Texts.of("population.now") % [me.population, me.limit], Texts.of("population.most") % me.most]
	if me.training_blocked:
		text += "\n" + Describe.bad(Texts.of("population.full"))
	return text + _others(func(facts: Dictionary) -> Array: return ["%d/%d (%d)" % [facts.population, facts.limit, facts.most], facts.population])


## What the others have: for those who watch, and for allies who share their sight.
func _others(words: Callable) -> String:
	var viewer: int = _hud.session.game.viewer()
	var me: Dictionary = _hud.session.me()
	var known := []
	for number: int in range(1, _hud.session.game.player_count()):
		var facts: Dictionary = _hud.session.game.player(number)
		if number != viewer and facts.state != "defeated" and (_hud.session.watching or viewer > 0 and me.shares_sight and me.stances[number] > 0 and facts.stances[viewer] > 0):
			known.append([number] + words.call(facts))
	if known.is_empty():
		return ""
	var order := int(Settings.number("tooltip_order"))
	if order != 0:
		known.sort_custom(func(a: Array, b: Array) -> bool: return a[2] > b[2] if order > 0 else a[2] < b[2])
	var lines := "\n" + Describe.faint(Texts.of(SORTINGS[order + 1]))
	for one: Array in known:
		lines += "\n%s: %s" % [_hud.player_tag(one[0]), one[1]]
	return lines


func _explain_time() -> String:
	var text := "[b]%s[/b] %s" % [Describe._tint(Texts.of("time.match"), Look.GOLD), _time.text]
	var now := Time.get_time_dict_from_system()
	return text + "\n%s %02d:%02d" % [Texts.of("time.now"), now.hour, now.minute]


func _explain_civ() -> String:
	var me: Dictionary = _hud.session.me()
	if _hud.session.game.viewer() <= 0:
		return Describe.command("top.structree", "structree")
	var civ: Dictionary = Civs.facts(me.civ)
	return "[font_size=20][b]%s[/b][/font_size]\n%s\n%s  %s" % [Describe._tint(Texts.of(civ.get("Name", me.civ)), Look.GOLD), Texts.of("phase." + me.phase), Texts.of("top.structree.tip"), Describe.key_text("structree")]
