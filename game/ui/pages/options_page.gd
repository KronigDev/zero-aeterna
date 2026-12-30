class_name OptionsPage
extends Page
## All settings in groups. Everything takes effect at once.

## Kind of field: on, share (0 to 1 in percent), number (from, to, step), choice (values and names), colour, text.
const GROUPS := [
	["options.general", [
		["language", "choice", ["", "de", "en"], ["options.language.system", "Deutsch", "English"]],
		["player_name", "text"], ["pause_in_background", "on"], ["autosave", "choice", [0, 2, 5, 10, 15], ["options.never", "2 min", "5 min", "10 min", "15 min"]], ["tips", "on"]]],
	["options.picture", [
		["fullscreen", "on"], ["vsync", "on"], ["fps_limit", "choice", [0, 30, 60, 90, 120, 144], ["options.unlimited", "30", "60", "90", "120", "144"]],
		["scale", "number", 0.7, 2.5, 0.05], ["resolution", "choice", [0.0, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5], ["options.automatic", "100 %", "90 %", "80 %", "70 %", "60 %", "50 %"]],
		["antialiasing", "choice", [0, 1, 2, 3], ["options.off", "SMAA", "MSAA 2×", "MSAA 4×"]],
		["shadows", "choice", [0, 1, 2, 3], ["options.off", "options.low", "options.middle", "options.high"]],
		["detail", "number", 0.5, 2.0, 0.1], ["glow", "on"], ["particles", "choice", [0.0, 0.4, 1.0], ["options.off", "options.low", "options.high"]], ["decorations", "on"], ["silhouettes", "on"], ["brightness", "number", 0.7, 1.4, 0.05], ["most_corpses", "choice", [0, 50, 200, 600], ["0", "50", "200", "600"]]]],
	["options.sound", [
		["volume", "share"], ["music", "share"], ["ambience", "share"], ["sounds", "share"], ["voices", "share"], ["interface_sounds", "share"], ["nick_sound", "on"], ["join_sound", "on"]]],
	["options.camera", [
		["edge_scrolling", "on"], ["keep_mouse", "on"], ["scroll_speed", "number", 0.3, 3.0, 0.1], ["turn_speed", "number", 0.3, 3.0, 0.1], ["zoom_speed", "number", 0.3, 3.0, 0.1], ["drag_speed", "number", 0.3, 3.0, 0.1], ["drag_inverted", "on"], ["zoom_to_mouse", "on"], ["view_distance", "choice", [200.0, 260.0, 320.0, 400.0], ["options.view.usual", "options.view.far", "options.view.farther", "options.view.farthest"]], ["smooth_camera", "on"]]],
	["options.messages", [
		["notify_attack", "on"], ["notify_tribute", "on"], ["notify_barter", "on"], ["notify_research", "on"],
		["notify_phase", "choice", ["none", "completed", "all"], ["options.off", "options.phase.completed", "options.phase.all"]],
		["notify_flare", "choice", ["never", "observer", "always"], ["options.never", "options.flare.observer", "options.always"]],
		["flare_seconds", "number", 1, 60, 1], ["chat_times", "on"]]],
	["options.view", [
		["names", "choice", [0, 1, 2, 3], ["options.names.0", "options.names.1", "options.names.2", "options.names.3"]], ["tooltips_detailed", "on"], ["tooltip_order", "choice", [0, -1, 1], ["options.order.none", "options.order.up", "options.order.down"]], ["map_size", "number", 0.8, 1.8, 0.05], ["hero_size", "number", 0.8, 1.8, 0.05], ["panel_place", "choice", ["left", "middle", "right"], ["options.left", "options.centre", "options.right"]], ["player_table", "on"], ["idle_buildings", "choice", [0, 1, 2], ["options.off", "options.idle.military", "options.idle.all"]], ["health_bars", "choice", [0, 1, 2], ["options.bars.selected", "options.bars.hurt", "options.bars.all"]], ["show_rank", "on"], ["show_experience", "on"], ["map_turns", "on"], ["map_signs", "on"], ["show_time", "on"], ["show_clock", "on"], ["show_ceasefire", "on"], ["show_fps", "on"], ["attack_range", "on"], ["aura_range", "on"], ["heal_range", "on"],
		["colour_self", "colour"], ["colour_ally", "colour"], ["colour_neutral", "colour"], ["colour_enemy", "colour"]]],
	["options.network", [
		["net_assign", "choice", ["everyone", "buddies", "nobody"], ["options.everyone", "options.buddies", "options.nobody"]], ["net_late", "choice", ["everyone", "nobody"], ["options.everyone", "options.nobody"]], ["net_watchers", "number", 0, 32, 1],
		["net_lag", "choice", [-1, 5, 25, 50, 150, 300], ["options.unlimited", "1 s", "5 s", "10 s", "30 s", "60 s"]], ["net_warnings", "on"],
		["lobby_history", "choice", [0, 20, 50, 100], ["options.off", "20", "50", "100"]], ["lobby_rating", "on"], ["lobby_joins", "on"], ["lobby_buddy_notice", "on"], ["lobby_auto_away", "choice", [0, 5, 10, 30], ["options.never", "5 min", "10 min", "30 min"]]]],
	["options.game", [
		["batch_size", "number", 1, 50, 1], ["batch_scroll", "number", 0.1, 30.0, 0.1], ["snap", "on"], ["smart_training", "on"], ["training_reserve", "number", 0, 3000, 50], ["formation_only_for_walking", "on"], ["whole_formations", "on"], ["one_group", "on"], ["wounded_below", "number", 0.0, 1.0, 0.01], ["drag_distance", "number", 1, 40, 1], ["confirm_delete", "on"], ["computer_level", "choice", [0, 1, 2, 3, 4, 5], ["computer.0", "computer.1", "computer.2", "computer.3", "computer.4", "computer.5"]], ["computer_behaviour", "choice", ["random", "balanced", "aggressive", "defensive"], ["behaviour.random", "behaviour.balanced", "behaviour.aggressive", "behaviour.defensive"]], ["keep_setup", "on"]]],
]


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("menu.options"), Vector2(860, 0))
	_build(0)


func _build(open_tab: int) -> void:
	Look.clear(body)
	heading.text = Texts.of("menu.options")
	var tabs := TabContainer.new()
	tabs.custom_minimum_size = Vector2(820, 560)
	body.add_child(tabs)
	for group: Array in GROUPS:
		var column := VBoxContainer.new()
		column.add_theme_constant_override("separation", 7)
		for field: Array in group[1]:
			column.add_child(_field(field))
		tabs.add_child(Page.scroll(column))
		tabs.set_tab_title(tabs.get_tab_count() - 1, Texts.of(group[0]))
	tabs.current_tab = open_tab
	var reset := Look.button(Texts.of("options.reset"), func() -> void:
		for field: Array in GROUPS[tabs.current_tab][1]:
			Settings.put(field[0], Settings.DEFAULTS[field[0]])
		_applied("")
		_build(tabs.current_tab), "history")
	reset.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	body.add_child(reset)


func _field(field: Array) -> Control:
	var name: String = field[0]
	var label := Look.label(Texts.of("options." + name), 17)
	label.custom_minimum_size.x = 370
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var tip := Texts.of("options.%s.tip" % name)
	if tip != "options.%s.tip" % name:
		Tips.attach(label, tip)
	var row := Look.row([label], 14)
	match field[1]:
		"on":
			var box := CheckBox.new()
			box.button_pressed = Settings.on(name)
			box.focus_mode = Control.FOCUS_NONE
			box.custom_minimum_size.x = 330
			box.toggled.connect(func(now: bool) -> void: _put(name, now))
			row.add_child(box)
		"share", "number":
			var slider := HSlider.new()
			slider.min_value = field[2] if field.size() > 2 else 0.0
			slider.max_value = field[3] if field.size() > 3 else 1.0
			slider.step = field[4] if field.size() > 4 else 0.01
			slider.value = Settings.number(name)
			slider.focus_mode = Control.FOCUS_NONE
			slider.custom_minimum_size = Vector2(250, 26)
			slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			var number := Look.label("", 16, Look.GOLD, Look.bold)
			number.custom_minimum_size.x = 66
			number.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			var write := func(value: float) -> void: number.text = str(int(value)) if slider.step >= 1.0 else Texts.number(value, 1) + "×" if slider.max_value > 5.0 else "%d %%" % roundi(value * 100)
			write.call(slider.value)
			slider.value_changed.connect(func(value: float) -> void:
				write.call(value)
				if name != "scale":
					_put(name, value))
			# The size of the interface changes only when the slider is let go, or it would run away from the mouse.
			slider.drag_ended.connect(func(_changed: bool) -> void:
				if name == "scale":
					_put(name, slider.value))
			row.add_child(slider)
			row.add_child(number)
		"choice":
			var box := OptionButton.new()
			box.focus_mode = Control.FOCUS_NONE
			box.custom_minimum_size.x = 330
			for i in field[2].size():
				box.add_item(Texts.of(field[3][i]))
				if str(Settings.value(name)) == str(field[2][i]) or field[2][i] is float and is_equal_approx(float(field[2][i]), Settings.number(name)):
					box.select(i)
			box.item_selected.connect(func(at: int) -> void: _put(name, field[2][at]))
			row.add_child(box)
		"colour":
			var picker := ColorPickerButton.new()
			picker.color = Color(str(Settings.value(name)))
			picker.edit_alpha = false
			picker.focus_mode = Control.FOCUS_NONE
			picker.custom_minimum_size = Vector2(120, 28)
			picker.popup_closed.connect(func() -> void: _put(name, picker.color.to_html(false)))
			row.add_child(picker)
		"text":
			var line := LineEdit.new()
			line.text = str(Settings.value(name))
			line.custom_minimum_size.x = 330
			line.max_length = 24
			line.text_changed.connect(func(text: String) -> void: _put(name, text.strip_edges()))
			row.add_child(line)
	return row


func _put(name: String, value: Variant) -> void:
	Settings.put(name, value)
	_applied(name)


func _applied(name: String) -> void:
	Display.apply(self)
	if session:
		session.use_settings()
	if name == "language":
		Texts.use_language(Settings.value("language"))
		_build.call_deferred(0)
		windows.changed.emit()
