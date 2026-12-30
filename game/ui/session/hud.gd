class_name Hud
extends Control
## The interface during a match: a bar at the top, the panel with map, selection and orders at the bottom,
## messages at the left and all windows.

const BOTTOM := 218.0
const TOP := 46.0
const SLOT := 46.0

signal left_match
signal wants_again                                # the same match from its beginning

var session: Session
var top: TopBar
var minimap: Minimap
var details: Details
var supplement: Supplement
var choices: Choices
var queue: QueueBar
## Only while its window is open.
var developer: Developer
var side: SideBar
var log: ChatLog
var windows: Windows
var table: ObserverTable
var tutorial: TutorialPanel
var colours: PackedColorArray = []
## Colours by diplomacy instead of the ones of the players.
var by_diplomacy := false

var _bottom := HBoxContainer.new()
var _middle := PanelContainer.new()
var _left := PanelContainer.new()
var _right := PanelContainer.new()
var _countdowns := Look.rich("", 18)
var _pause := VBoxContainer.new()
var _go_on := Look.button(Texts.of("pause.end"), func() -> void: session.pause(false), "play")
## Tells whom everybody waits for in a network.
var _waiting := Look.label("", 30, Look.CREAM, Look.bold)
var _pointer_tip := PanelContainer.new()
var _pointer_text := Look.rich("", 16)
var _stale := true
var _age := 0.0
var _flight: Flight
## The match stands still as long as the window about its end is open.
var _holds := false
## The match stands still because of a window.
var _rests := false


func _init(for_session: Session) -> void:
	session = for_session
	session.hud = self
	name = "Hud"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Look.theme()


func _ready() -> void:
	_mix_colours()
	top = TopBar.new(self)
	minimap = Minimap.new(self)
	details = Details.new(self)
	supplement = Supplement.new(self)
	choices = Choices.new(self)
	queue = QueueBar.new(self)
	side = SideBar.new(self)
	log = ChatLog.new(self)
	windows = Windows.new(self)
	add_child(log)
	add_child(side)
	add_child(top)

	_countdowns.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_countdowns.offset_top = 128
	_countdowns.offset_bottom = 260
	_countdowns.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_countdowns)

	_place_panels()
	_bottom.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_bottom.add_theme_constant_override("separation", -3)
	_bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bottom.alignment = BoxContainer.ALIGNMENT_CENTER
	add_child(_bottom)
	minimap.size_flags_vertical = Control.SIZE_SHRINK_END
	_bottom.add_child(minimap.corner())
	for pair: Array in [[_left, supplement, 232.0], [_middle, details, 326.0], [_right, choices, 10 * SLOT + 9 * 2 + 30]]:
		var panel: PanelContainer = pair[0]
		panel.add_theme_stylebox_override("panel", Look.frame("panel", 16, 13.0))
		panel.custom_minimum_size = Vector2(pair[2], BOTTOM)
		panel.size_flags_vertical = Control.SIZE_SHRINK_END
		panel.mouse_filter = Control.MOUSE_FILTER_STOP
		panel.add_child(pair[1])
		_bottom.add_child(panel)
	add_child(queue)
	Tips.uncovered = [queue]
	if session.watching or Settings.on("player_table"):
		_show_table()
	if session.replaying:
		add_child(ReplayBar.new(self))
		_countdowns.offset_top = 190
	if session.game.tutorial_version() >= 0:
		tutorial = TutorialPanel.new(self)
		add_child(tutorial)
	add_child(windows)

	_pointer_tip.add_theme_stylebox_override("panel", Look.frame("panel_light", 14, 10.0))
	_pointer_tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pointer_text.autowrap_mode = TextServer.AUTOWRAP_OFF
	_pointer_tip.add_child(_pointer_text)
	_pointer_tip.visible = false
	add_child(_pointer_tip)

	# Only at the upper edge, because during a pause everybody wants to look around and give orders.
	_pause.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_pause.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_pause.offset_top = 118
	_pause.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pause.visible = false
	var word := Look.label(Texts.of("paused"), 38, Look.CREAM, Look.head)
	word.add_theme_constant_override("outline_size", 14)
	word.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	word.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_pause.add_child(word)
	_go_on.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_pause.add_child(_go_on)
	add_child(_pause)
	_waiting.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_waiting.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_waiting.offset_top = 230
	_waiting.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_waiting.add_theme_constant_override("outline_size", 10)
	_waiting.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	add_child(_waiting)

	session.turned.connect(func(_number: int, news: Array) -> void:
		_stale = true
		log.hear(news)
		minimap.hear(news)
		for item: Dictionary in news:
			if item.what == "flight":
				_fly(item.text)
			elif item.what == "told" and item.amount < 0:
				windows.question(Maps.name_of(session.map_id), Texts.of(item.text), [["Sure", Callable()], ["Rather not", Callable()]]))
	session.ended.connect(_on_end)
	windows.changed.connect(func() -> void:
		if _holds and not windows.is_open():
			_holds = false
			session.game.paused = false
		_rest_for_window())
	session.selection.changed.connect(_on_selection)
	session.selection.groups_changed.connect(func() -> void: side.refresh_groups())
	_on_selection()


## With several players only where cheats are allowed, and everybody gets to know it.
func toggle_developer() -> void:
	if developer:
		developer.queue_free()
		developer = null
		return
	var rules: Variant = JSON.parse_string(session.game.rules())
	if session.online and not (rules is Dictionary and rules.get("cheats", false)):
		log.say(Texts.of("developer.no_cheats"))
		return
	if session.online:
		session.say(Texts.of("developer.opened"), 0)
	developer = Developer.new(self)
	add_child(developer)
	move_child(developer, windows.get_index())


func _show_table() -> void:
	table = ObserverTable.new(self)
	add_child(table)
	side.make_room()


## Follow the settings that the player has just changed.
func use_settings() -> void:
	_place_panels()
	if by_diplomacy:
		_mix_colours()
	side.make_room()
	var wanted := session.watching or Settings.on("player_table")
	if wanted and table == null:
		_show_table()
		move_child(table, windows.get_index())
	elif not wanted and table:
		table.queue_free()
		table = null
		side.make_room()


## The panels at the bottom lie in the middle or at one side.
func _place_panels() -> void:
	var where: String = Settings.value("panel_place")
	_bottom.set_anchors_preset({"left": Control.PRESET_BOTTOM_LEFT, "right": Control.PRESET_BOTTOM_RIGHT}.get(where, Control.PRESET_CENTER_BOTTOM))
	_bottom.grow_horizontal = {"left": Control.GROW_DIRECTION_END, "right": Control.GROW_DIRECTION_BEGIN}.get(where, Control.GROW_DIRECTION_BOTH)
	for side_of_it: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		_bottom.set_offset(side_of_it, 0.0)
	log.lift(maxf(BOTTOM + 70.0, Minimap.SIDE * Settings.number("map_size") + 18.0))


func _on_end(won: bool, reason: String) -> void:
	if table == null:
		_show_table()
		move_child(table, windows.get_index())
	windows.close_all()
	if not session.online:
		_holds = true
		session.game.paused = true
	windows.show_end(won, reason)


## Whoever plays alone may read in peace: the match stands still behind the big windows.
func _rest_for_window() -> void:
	var rests := windows.stops_match and not session.online
	if rests and not session.game.paused:
		_rests = true
		session.game.paused = true
	elif not rests and _rests:
		_rests = false
		session.game.paused = false


## Show a flight of the camera over the map; until it ends nothing else is seen.
func _fly(name: String) -> void:
	if _flight:
		return
	for way: Dictionary in JSON.parse_string(session.world.map.flights()):
		if way.name == name:
			var flight := Flight.new(way, session.camera)
			if flight.is_possible():
				_flight = flight
				for part: Variant in [self, session.lines, session.marks]:
					part.visible = false
				flight.ended.connect(func() -> void:
					_flight = null
					for part: Variant in [self, session.lines, session.marks]:
						part.visible = true)
				get_parent().add_child(flight)
			else:
				flight.free()
			return


func _process(delta: float) -> void:
	_age += delta
	_pause.visible = session.game.paused and not windows.is_open()
	_go_on.visible = session.paused_here()
	Pointer.show(session.pointer())
	_waiting.text = session.waits_for
	if _stale and _age > 0.09:
		_stale = false
		_age = 0.0
		refresh()
	_follow_pointer()


func refresh() -> void:
	var spent := Spent.now()
	top.refresh()
	spent = Spent.on("panel: top", spent)
	minimap.refresh()
	spent = Spent.on("panel: small map", spent)
	side.refresh()
	spent = Spent.on("panel: side", spent)
	if table:
		table.refresh()
	spent = Spent.on("panel: table", spent)
	_refresh_selection()
	spent = Spent.on("panel: selection", spent)
	if tutorial:
		tutorial.refresh()
	windows.refresh()
	_show_countdowns()
	Spent.on("panel: windows", spent)


func _on_selection() -> void:
	choices.flush()
	_refresh_selection()


func _refresh_selection() -> void:
	var ids := session.selection.packed()
	var shown := not ids.is_empty()
	details.refresh(ids)
	supplement.refresh(ids)
	choices.refresh(ids)
	queue.refresh(ids)
	# The panels keep their room, so that the map always stays in its place.
	for panel: PanelContainer in [_left, _middle, _right]:
		panel.modulate.a = 1.0 if shown else 0.0
		panel.mouse_filter = Control.MOUSE_FILTER_STOP if shown else Control.MOUSE_FILTER_IGNORE
		(panel.get_child(0) as Control).visible = shown


## True if the mouse at this point belongs to the interface and not to the world.
func covers(_point: Vector2) -> bool:
	return get_viewport().gui_get_hovered_control() != null


func colour_of(player: int) -> Color:
	return colours[player] if player >= 0 and player < colours.size() else Color.GRAY


func _mix_colours() -> void:
	colours.clear()
	var viewer: int = session.game.viewer()
	for number: int in session.game.player_count():
		var facts: Dictionary = session.game.player(number)
		var colour: Color = facts.colour
		if by_diplomacy and number > 0 and viewer > 0:
			var stance: int = facts.stances[viewer] if number != viewer else 2
			colour = Color(str(Settings.value("colour_" + ("self" if number == viewer else "ally" if stance > 0 else "enemy" if stance < 0 else "neutral"))))
		colours.append(colour)
	session.stage.set_colours(colours)
	if session.lines:
		session.lines.recolour(colours)


func toggle_diplomacy_colours() -> void:
	by_diplomacy = not by_diplomacy
	_mix_colours()
	refresh()


## Name of a player in the colour of the player.
func player_tag(number: int) -> String:
	var facts: Dictionary = session.game.player(number)
	var colour := colour_of(number)
	if colour.get_luminance() < 0.35:
		colour = colour.lightened(0.45)
	return "[b][color=#%s]%s[/color][/b]" % [colour.to_html(false), Describe.safe(Texts.of(facts.get("name", "")))]


func confirm(text: String, action: Callable) -> void:
	windows.ask(text, action)


func _show_countdowns() -> void:
	var lines: PackedStringArray = []
	for item: Dictionary in session.game.countdowns():
		var time := Texts.clock(item.seconds)
		if item.what == "ceasefire":
			if Settings.on("show_ceasefire") or item.seconds <= 10.0:
				lines.append(Texts.of("countdown.ceasefire") % time)
			continue
		if item.what == "notice":
			if not item.secret or session.watching:
				lines.append(Texts.of(item.text).replace("%(time)s", time))
			continue
		var names: PackedStringArray = []
		var own := false
		for number: int in item.players:
			names.append(player_tag(number))
			own = own or number == session.game.viewer()
		var text: String = Texts.of("countdown.%s%s" % [item.what, ".own" if own else ""])
		lines.append(text % time if own else text % [", ".join(names), time])
	var all := "\n".join(lines)
	_countdowns.text = "[center][outline_size=8][outline_color=#000000c0]%s[/outline_color][/outline_size][/center]" % all if all != "" else ""


## Price and problems of a building that is being placed, right beside the mouse.
func _follow_pointer() -> void:
	var text := ""
	if session.placement.active():
		text = session.placement.tip
		if text != "" and not session.placement.valid:
			text = Describe.bad(text)
	elif not covers(Vector2.ZERO):
		text = session.action.get("tip", "") if session.action.get("tip", "") is String else ""
	_pointer_tip.visible = text != ""
	if text != "":
		if _pointer_text.text != text:
			_pointer_text.text = text
			_pointer_tip.reset_size()
		var room := _pointer_tip.get_combined_minimum_size()
		var at := Pointer.at + Vector2(22, 26)
		_pointer_tip.position = at.clamp(Vector2(4, 4), size - room - Vector2(4, 4))


## Keys that belong to the interface. Returns true if one was used.
func on_key(name: String) -> bool:
	match name:
		"menu":
			windows.toggle("menu")
		"tutorial":
			if tutorial:
				tutorial.visible = not tutorial.visible
		"player_table":
			Settings.put("player_table", not Settings.on("player_table"))
			use_settings()
		"diplomacy", "barter", "overview", "summary", "chat", "team_chat", "private_chat", "structree", "civinfo", "match_settings":
			windows.toggle({"barter": "trade", "match_settings": "objectives"}.get(name, name))
		"diplomacy_colours":
			toggle_diplomacy_colours()
		"hud":
			visible = not visible
		"bars":
			session.stage.bar_mode = (session.stage.bar_mode + 1) % 3
			Settings.put("health_bars", session.stage.bar_mode)
		"developer":
			toggle_developer()
		"warp.forward":
			if developer:
				developer.hurry_by_key()
		"warp.back":
			if developer:
				developer.rewind()
		"clock":
			Settings.put("show_clock", not Settings.on("show_clock"))
		"ceasefire":
			Settings.put("show_ceasefire", not Settings.on("show_ceasefire"))
		"silhouettes":
			Settings.put("silhouettes", not Settings.on("silhouettes"))
			session.use_settings()
		"match_time":
			Settings.put("show_time", not Settings.on("show_time"))
		"range.attack", "range.aura", "range.heal":
			var setting: String = name.trim_prefix("range.") + "_range"
			Settings.put(setting, not Settings.on(setting))
		"quicksave":
			if not session.watching:
				var problem := Saves.write(session, Saves.QUICK)
				log.say(Texts.of("news.saved" if problem == "" else problem))
		"quickload":
			var head := Saves.head_of(Saves.path_of(Saves.QUICK))
			if not head.is_empty() and not session.online:
				Main.app.resume.call_deferred(head)
		"camera.attack":
			log.look_at_last_attack()
		"flare":
			# As long as the key is held, the next click sends one.
			pass
		"patrol", "guard", "repair", "garrison", "occupy", "call_to_arms":
			return false
		_:
			return choices.on_key(name)
	return true
