class_name SetupPage
extends Page
## Everything that is decided before a match: map, players and rules. Several people in a network see the same page.

signal started
signal left

const COUNTDOWN := 5

var setup: MatchSetup
## False for guests of somebody else's match: they only see what the host decides.
var may_change := true
## The network, null for a match against computer players only.
var net: Net
var people: Array[Dictionary]:              # others in the network: {who, name}
	get:
		return net.others() if net else [] as Array[Dictionary]

var _list := VBoxContainer.new()
var _fields: Array[Callable] = []
var _player_fields: Array[Callable] = []
var _preview := TextureRect.new()
var _map_name := Look.title("", 22)
var _map_text := Look.rich("", 16)
var _notice := Look.rich("", 16)
var _start: Button
var _tabs := TabContainer.new()
var _busy := false
## Seconds until the match with others begins, 0 while nobody has pressed start.
var _countdown := 0
var _countdowns := 0


func _init(for_windows: Windows, with: MatchSetup, network: Net = null) -> void:
	super(for_windows, Texts.of("setup.title") if network == null else network.title)
	setup = with
	net = network
	may_change = net == null or net.hosts()
	fill()
	close_button.visible = false
	var columns := Look.row([], 24)
	columns.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(columns)

	var left_side := Look.column([], 10)
	left_side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_side.size_flags_stretch_ratio = 1.9
	columns.add_child(left_side)
	_list.add_theme_constant_override("separation", 5)
	left_side.add_child(_list)
	left_side.add_child(_player_buttons())
	_tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_side.add_child(_tabs)

	var right_side := Look.column([], 10)
	right_side.custom_minimum_size.x = 460
	right_side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	columns.add_child(right_side)
	_build_map(right_side)
	_build_map_tab()
	_build_player_tab()
	_build_rules_tab()

	_start = Look.button(Texts.of("setup.start" if may_change else "net.ready"), _on_start, "play" if may_change else "check")
	Tips.attach(_start, func() -> String: return "" if may_change else Texts.of("net.ready.tip"))
	_start.gui_input.connect(func(event: InputEvent) -> void:
		if not may_change and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
			net.set_ready(Net.NOT_READY))
	_start.custom_minimum_size = Vector2(230, 52)
	_start.add_theme_font_size_override("font_size", 23)
	var back := Look.button(Texts.of("setup.back"), func() -> void: left.emit(), "exit")
	back.custom_minimum_size = Vector2(150, 52)
	_notice.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_notice.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var templates := Look.button(Texts.of("setup.templates"), _open_templates, "save")
	templates.custom_minimum_size.y = 52
	var bottom := Look.row([back, templates], 16)
	for entry: Array in [["civinfo", "menu.civinfo", "info"], ["structree", "top.structree", "tree"]]:
		var slot := Slot.new(52)
		slot.show_sign(entry[2])
		Tips.attach(slot, Describe.command(entry[1], entry[0]))
		slot.pressed.connect(func() -> void: Main.app.menu.look_up(entry[0], _my_civ()))
		bottom.add_child(slot)
	if net and net.match_id != 0:
		var slot := Slot.new(52)
		slot.show_sign("chat")
		Tips.attach(slot, Describe.command("menu.lobby", "lobby"))
		slot.pressed.connect(Main.app.toggle_lobby)
		bottom.add_child(slot)
	bottom.add_child(_notice)
	bottom.add_child(_start)
	body.add_child(bottom)
	templates.visible = may_change and setup.stored.is_empty()
	setup.changed.connect(_sync)
	if net:
		net.changed.connect(_sync)
	_build_players()
	_sync()


func on_key(name: String) -> bool:
	if name == "browse_maps" and may_change and setup.stored.is_empty():
		_browse()
	elif name == "cancel":
		if net:
			windows.ask(Texts.of("net.leave.ask"), left.emit)
		else:
			left.emit()
	else:
		return false
	return true


## The civilization that somebody who looks something up is probably interested in.
func _my_civ() -> String:
	var number := setup.my_number()
	return setup.players[number - 1].civ if number > 0 and setup.players[number - 1].civ != "random" else "athen"


## With several people the match starts after a few seconds, and until then one can still call it off.
func _count_down() -> void:
	if _countdown > 0:
		_stop_countdown()
		return
	_countdown = COUNTDOWN
	_countdowns += 1
	var mine := _countdowns
	net.announce("net.starts_in", str(COUNTDOWN))
	while _countdown > 0:
		_start.text = Texts.of("setup.start_stop") % _countdown
		# The time runs on while another page lies above this one.
		await (Engine.get_main_loop() as SceneTree).create_timer(1.0).timeout
		if _countdown == 0 or _countdowns != mine:
			return
		if _start.disabled:
			_stop_countdown()
			return
		_countdown -= 1
	_start.text = Texts.of("setup.start")
	started.emit()


func _stop_countdown() -> void:
	_countdown = 0
	_start.text = Texts.of("setup.start")
	net.announce("net.start_stopped", "")


func _on_start() -> void:
	if may_change and net and net.people.size() > 1:
		_count_down()
	elif may_change:
		started.emit()
	else:
		net.set_ready((int(net.me().get("ready", Net.NOT_READY)) + 1) % 3)


# Players


func _player_buttons() -> Control:
	var count := _choice(func() -> Array: return range(1, setup.most_players() + 1), func() -> int: return setup.players.size(), func(n: int) -> String: return str(n), func(n: int) -> void: setup.set_count(n), 80)
	_fields.append(func() -> void: (count.get_meta("box") as OptionButton).disabled = not may_change or setup.kind != "random" or setup.fixed())
	var watch := CheckBox.new()
	watch.text = Texts.of("setup.watch")
	watch.disabled = not may_change
	watch.focus_mode = Control.FOCUS_NONE
	watch.toggled.connect(func(on: bool) -> void:
		if not _busy:
			setup.watch(on))
	Tips.attach(watch, Texts.of("setup.watch.tip"))
	_fields.append(func() -> void: watch.button_pressed = setup.watching())
	var random := Look.button(Texts.of("setup.reset_civs"), func() -> void: _for_all(func(p: Dictionary) -> void:
		if not p.get("civ_fixed", false):
			p.civ = "random"), "random")
	var apart := Look.button(Texts.of("setup.reset_teams"), func() -> void: _for_all(func(p: Dictionary) -> void: p.team = -1))
	var two := Look.button(Texts.of("setup.two_teams"), func() -> void:
		var half := ceili(setup.players.size() / 2.0)
		for i in setup.players.size():
			setup.players[i].team = 0 if i < half else 1
		setup.changed.emit())
	_fields.append(func() -> void:
		random.disabled = not may_change or setup.fixed()
		apart.disabled = random.disabled
		two.disabled = random.disabled)
	Tips.attach(count, Texts.of("setup.count.tip"))
	Tips.attach(random, Texts.of("setup.reset_civs.tip"))
	Tips.attach(apart, Texts.of("setup.reset_teams.tip"))
	Tips.attach(two, Texts.of("setup.two_teams.tip"))
	return Look.row([Look.label(Texts.of("setup.count"), 16, Look.MUTED), count, Look.space(), watch, random, apart, two], 10)


func _for_all(change: Callable) -> void:
	setup.players.map(change)
	setup.changed.emit()


func _build_players() -> void:
	Look.clear(_list)
	# The lines of the players come and go with their number, so their fields are kept apart.
	var others := _fields
	_fields = []
	for i in setup.players.size():
		_list.add_child(_player_row(i))
	_player_fields = _fields
	_fields = others


func _player_row(number: int) -> Control:
	var emblem := TextureRect.new()
	emblem.custom_minimum_size = Vector2(38, 38)
	emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	emblem.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	var paint := ColourButton.new()
	paint.picked.connect(func(colour: String) -> void:
		if may_change:
			setup.set_colour(number, colour)
		else:
			_put_player(number, "colour", colour))
	Tips.attach(paint, Texts.of("setup.colour"))
	var name := Look.label("", 18, Look.CREAM, Look.bold)
	name.custom_minimum_size.x = 130
	name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var who := _choice(_who_can_play, func() -> String: return setup.players[number].who, _who_name, func(w: String) -> void: setup.set_who(number, w), 150)
	var level := _choice(func() -> Array: return range(0, 6), func() -> int: return setup.players[number].level, func(n: int) -> String: return Texts.of("computer.%d" % n), func(n: int) -> void: _put_player(number, "level", n), 136)
	var behaviour := _choice(func() -> Array: return ["random", "balanced", "aggressive", "defensive"], func() -> String: return setup.players[number].behaviour, func(b: String) -> String: return Texts.of("behaviour." + b), func(b: String) -> void: _put_player(number, "behaviour", b), 220)
	var civ := _choice(func() -> Array: return ["random"] + Array(Civs.playable()), func() -> String: return setup.players[number].civ, func(c: String) -> String: return Texts.of("setup.civ.random") if c == "random" else Civs.name_of(c), func(c: String) -> void: _put_player(number, "civ", c), 190)
	var team := _choice(func() -> Array: return range(-1, 4), func() -> int: return setup.players[number].team, func(t: int) -> String: return Texts.of("setup.team.none") if t < 0 else Texts.of("team.number") % (t + 1), func(t: int) -> void: _put_player(number, "team", t), 136)
	Tips.attach(who, func() -> String: return Texts.of("setup.who.%s.tip" % setup.players[number].who if setup.players[number].who in ["open", "closed"] else "setup.who"))
	Tips.attach(team, Texts.of("setup.team"))
	Tips.attach(level, Texts.of("setup.level"))
	Tips.attach(behaviour, Texts.of("setup.behaviour"))
	Tips.attach(civ, func() -> String: return Texts.of("setup.civ") if setup.players[number].civ == "random" else Describe.faint(Texts.of(Civs.about(setup.players[number].civ).get("history", ""))))
	var row := Look.row([emblem, paint, name, who, level, behaviour, civ, team], 8)
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.22), 4, Color(Look.BRONZE, 0.35), 5))
	panel.add_child(row)
	_fields.append(func() -> void:
		var player := setup.players[number]
		var computer: bool = player.who == "computer"
		emblem.texture = Pictures.emblem(player.civ)
		paint.colour = player.colour
		paint.taken = setup.players.map(func(p: Dictionary) -> String: return p.colour)
		var mine: bool = player.who == "me"
		paint.disabled = not may_change and not mine or setup.fixed()
		var said := setup.name_for(number)
		name.text = Texts.of("computer.name") % (number + 1) if computer and said.begins_with("Player ") else Texts.of(said)
		level.modulate.a = 1.0 if computer else 0.0
		behaviour.modulate.a = 1.0 if computer and player.level > 0 else 0.0
		# In a stored match the computer keeps its places.
		(who.get_meta("box") as OptionButton).disabled = not may_change or not setup.stored.is_empty() and player.who in ["computer", "closed"]
		(level.get_meta("box") as OptionButton).disabled = not may_change or not computer
		(behaviour.get_meta("box") as OptionButton).disabled = not may_change or not computer or player.level == 0
		(civ.get_meta("box") as OptionButton).disabled = not may_change and not mine or player.get("civ_fixed", false) or setup.fixed()
		(team.get_meta("box") as OptionButton).disabled = not may_change and not mine or setup.fixed()
		panel.modulate = Color(1, 1, 1, 0.45) if player.who == "closed" else Color.WHITE)
	return panel


func _put_player(number: int, key: String, value: Variant) -> void:
	setup.players[number][key] = value
	_wish_or_tell(number)


## A guest may only ask for changes.
func _wish_or_tell(number: int) -> void:
	if may_change:
		setup.changed.emit()
	else:
		var player := setup.players[number]
		net.wish(player.civ, player.colour, player.team)


func _who_can_play() -> Array:
	var list := ["me"] + people.map(func(p: Dictionary) -> String: return p.who)
	return list + ["computer", "open", "closed"]


func _who_name(who: String) -> String:
	if setup.nicks.has(who):
		return setup.nicks[who]
	for person in people:
		if person.who == who:
			return person.name
	return Texts.of("setup.who." + who)


# Map


func _build_map(parent: Control) -> void:
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.frame("slot", 12, 7.0))
	_preview.custom_minimum_size = Vector2(440, 330)
	_preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_preview.clip_contents = true
	_preview.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_preview.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and may_change:
			_browse())
	frame.add_child(_preview)
	parent.add_child(frame)
	_map_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_map_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	parent.add_child(_map_name)
	if net:
		Tips.attach(_preview, func() -> String: return _map_text.text)
		parent.add_child(PeoplePanel.new(net))
	else:
		parent.add_child(Page.scroll(_map_text))
	var browse := Look.button(Texts.of("setup.browse"), _browse, "map")
	browse.visible = may_change and setup.stored.is_empty()
	parent.add_child(browse)


func _browse() -> void:
	var page := MapPage.new(windows, setup.kind, setup.filter, setup.map)
	page.taken.connect(func(map: String, filter: String) -> void:
		setup.kind = Maps.facts(map).Kind
		setup.filter = filter
		setup.use_map(map))
	windows.cover(page)


func _build_map_tab() -> void:
	var grid := _tab("setup.tab.map")
	_add(grid, "setup.kind", _choice(func() -> Array: return Array(Maps.TYPES), func() -> String: return setup.kind, func(k: String) -> String: return Texts.of("setup.kind." + k), setup.set_kind, 260), "", func() -> String: return Texts.of("setup.kind.%s.tip" % setup.kind))
	_add(grid, "setup.filter", _choice(func() -> Array: return Array(Maps.filters(setup.kind)), func() -> String: return setup.filter, func(f: String) -> String: return Texts.of("setup.filter." + f), setup.set_filter, 260))
	_add(grid, "setup.map", _choice(func() -> Array: return ["random"] + Array(Maps.list(setup.kind, setup.filter)), func() -> String: return setup.map, Maps.name_of, setup.use_map, 260), "", func() -> String: return Texts.of("setup.random_map.tip") if setup.map == "random" else Maps.about(setup.map))
	_add(grid, "setup.size", _choice(func() -> Array: return _with(MatchSetup.SIZES.keys(), setup.size), func() -> int: return setup.size, func(n: int) -> String: return Texts.of("setup.size." + MatchSetup.SIZES[n]) + "  (%d)" % n if MatchSetup.SIZES.has(n) else str(n), func(n: int) -> void: setup.put("size", n if MatchSetup.SIZES.has(n) else clampi(snappedi(n, 16), 64, 512)), 260, true), "random", func() -> String: return Texts.of("setup.size.%s.tip" % MatchSetup.SIZES[setup.size]) if MatchSetup.SIZES.has(setup.size) else "")
	_add(grid, "setup.biome", _choice(func() -> Array: return ["random"] + Array(setup.biomes()), func() -> String: return setup.biome, func(b: String) -> String: return Texts.of("setup.civ.random") if b == "random" else Texts.of(Maps.biomes()[b].Title), func(b: String) -> void: setup.put("biome", b), 260), "biome", func() -> String: return Texts.of(Maps.biomes()[setup.biome].Description) if Maps.biomes().has(setup.biome) else "")
	_add(grid, "setup.placement", _choice(func() -> Array: return ["random"] + setup.facts().get("PlayerPlacements", []), func() -> String: return setup.placement, func(p: String) -> String: return Texts.of("setup.civ.random") if p == "random" else Texts.of(_placement(p).Name), func(p: String) -> void: setup.put("placement", p), 260), "placement", func() -> String: return "" if setup.placement in ["", "random"] else Texts.of(_placement(setup.placement).Description))
	_add(grid, "setup.landscape", _choice(_landscapes, func() -> String: return setup.landscape, func(l: String) -> String: return Texts.of("setup.civ.random") if l == "random" else Texts.of(_landscape(l).get("Name", l)), func(l: String) -> void: setup.put("landscape", l), 260), "landscape", func() -> String: return Texts.of(_landscape(setup.landscape).get("Description", "")))
	_add(grid, "setup.daytime", _choice(func() -> Array: return ["random"] + (setup.facts().get("Daytime", []) as Array).map(func(d: Dictionary) -> String: return d.Id), func() -> String: return setup.daytime, func(d: String) -> String: return Texts.of("setup.civ.random") if d == "random" else Texts.of(_named("Daytime", "Id", d).get("Name", d)), func(d: String) -> void: setup.put("daytime", d), 260), "daytime", func() -> String: return Texts.of(_named("Daytime", "Id", setup.daytime).get("Description", "")))
	_add(grid, "setup.water", _choice(func() -> Array: return (setup.facts().get("WaterLevels", []) as Array).map(func(d: Dictionary) -> String: return d.Name), func() -> String: return setup.water_level, Texts.of, func(w: String) -> void: setup.put("water_level", w), 260), "water_level", func() -> String: return Texts.of(_named("WaterLevels", "Name", setup.water_level).get("Description", "")))
	_add(grid, "setup.sea_rise", _slider("sea_rise", 0, 60, func(n: int) -> String: return Texts.of("minutes") % n), "sea_rise")
	_add(grid, "setup.difficulty", _choice(func() -> Array: return range(1, 6), func() -> int: return setup.difficulty, func(n: int) -> String: return Texts.of("computer.%d" % n), func(n: int) -> void: setup.put("difficulty", n), 260), "difficulty")
	var seed := LineEdit.new()
	seed.custom_minimum_size.x = 260
	seed.max_length = 10
	seed.placeholder_text = Texts.of("setup.civ.random")
	seed.text_changed.connect(func(text: String) -> void: setup.seed = int(text) if text.is_valid_int() else -1)
	_fields.append(func() -> void:
		seed.editable = may_change
		if not seed.has_focus():
			seed.text = str(setup.seed) if setup.seed >= 0 else "")
	_add(grid, "setup.seed", seed, "random", Texts.of("setup.seed.tip"))
	for field: Array in [["treasures", "setup.treasures"], ["nomad", "rules.nomad"], ["explored", "rules.explored"], ["revealed", "rules.revealed"], ["allied_view", "rules.ally_view"]]:
		_add(grid, field[1], _box(field[0], true), "random" if field[0] == "nomad" else "")


static func _placement(id: String) -> Dictionary:
	for entry: Dictionary in _file("player_placements"):
		if entry.Id == id:
			return entry
	return {"Name": id, "Description": ""}


static var _files := {}


static func _file(name: String) -> Array:
	if not _files.has(name):
		_files[name] = JSON.parse_string(FileAccess.get_file_as_string(Civs.folder().path_join("simulation/data/settings/%s.json" % name))).Data
	return _files[name]


func _named(list: String, key: String, wanted: String) -> Dictionary:
	for entry: Dictionary in setup.facts().get(list, []):
		if entry[key] == wanted:
			return entry
	return {}


func _landscapes() -> Array:
	var list := ["random"]
	for group: Dictionary in setup.facts().get("Landscapes", []):
		list.append(group.Id)
		for item: Dictionary in group.Items:
			list.append(item.Id)
	return list


func _landscape(id: String) -> Dictionary:
	for group: Dictionary in setup.facts().get("Landscapes", []):
		if group.Id == id:
			return group
		for item: Dictionary in group.Items:
			if item.Id == id:
				return item
	return {}


# Players and rules


func _build_player_tab() -> void:
	var grid := _tab("setup.tab.players")
	_add(grid, "rules.resources", _choice(func() -> Array: return _with(MatchSetup.RESOURCES.keys(), setup.resources), func() -> int: return setup.resources, func(n: int) -> String: return (Texts.of("setup.resources." + MatchSetup.RESOURCES[n]) + "  (%d)" % n) if MatchSetup.RESOURCES.has(n) else str(n), func(n: int) -> void: setup.put("resources", n), 260, true), "rules")
	_add(grid, "setup.population_kind", _choice(func() -> Array: return ["player", "team", "world"], func() -> String: return setup.population_kind, func(k: String) -> String: return Texts.of("rules.population." + k), setup.set_population_kind, 260), "rules")
	_add(grid, "rules.population", _choice(func() -> Array: return _with(MatchSetup.POPULATION[setup.population_kind], setup.population), func() -> int: return setup.population, func(n: int) -> String: return Texts.of("setup.population.unlimited") if n >= 10000 else str(n), func(n: int) -> void: setup.put("population", n), 260, true), "rules")
	_add(grid, "setup.spies", _box("spies", true))
	var cheats := _box("cheats")
	_fields.append(func() -> void: cheats.disabled = not may_change or not setup.online or not setup.stored.is_empty() or setup.rated)
	_add(grid, "rules.cheats", cheats, "", func() -> String: return "" if setup.online else Texts.of("rules.cheats.alone"))
	_add(grid, "setup.survivors", _box("survivors"))


## A list with one's own value put in its place.
static func _with(list: Array, value: int) -> Array:
	var all := list.duplicate()
	if value not in all:
		all.append(value)
		all.sort()
	return all


func _build_rules_tab() -> void:
	var grid := _tab("setup.tab.rules")
	for name: String in MatchWords.conditions():
		var facts := MatchWords.condition(name)
		var box := CheckBox.new()
		box.focus_mode = Control.FOCUS_NONE
		box.toggled.connect(func(on: bool) -> void:
			if not _busy:
				setup.set_condition(name, on))
		_fields.append(func() -> void:
			box.button_pressed = setup.has_condition(name)
			box.disabled = not may_change or setup.fixed() or setup.excluded(name))
		_add(grid, facts.Title, box, "", Texts.of(facts.Description))
	_add(grid, "rules.relics", _slider("relic_count", 1, 15, func(n: int) -> String: return str(n)), "relic")
	_add(grid, "setup.relic_minutes", _slider("relic_minutes", 0, 60, _minutes), "relic")
	_add(grid, "setup.wonder_minutes", _slider("wonder_minutes", 0, 60, _minutes), "wonder")
	_add(grid, "setup.regicide_garrison", _box("regicide_garrison", true), "regicide")
	_add(grid, "rules.ceasefire", _slider("ceasefire", 0, 45, func(n: int) -> String: return Texts.of("rules.ceasefire.none") if n == 0 else Texts.of("minutes") % n), "")
	_add(grid, "setup.speed", _choice(setup.speeds, func() -> float: return setup.speed, func(s: float) -> String: return Texts.number(s, 2) + "×", func(s: float) -> void: setup.put("speed", s), 260), "")
	var teams := _box("teams_locked", true)
	_fields.append(func() -> void: (teams as CheckBox).disabled = not may_change or setup.fixed() or setup.population_kind == "team")
	_add(grid, "rules.teams", teams)
	var last := _box("last_man", true)
	_fields.append(func() -> void: (last as CheckBox).disabled = not may_change or setup.fixed() or setup.teams_locked)
	_add(grid, "rules.last", last)
	if net and net.match_id != 0:
		var rating := _box("wants_rating")
		_fields.append(func() -> void:
			(rating as CheckBox).button_pressed = setup.rated
			(rating as CheckBox).disabled = not may_change or not setup.can_be_rated())
		_add(grid, "rules.rated", rating, "", Texts.of("rules.rated.tip"))
		_fields.append(func() -> void:
			(teams as CheckBox).disabled = (teams as CheckBox).disabled or setup.rated
			(last as CheckBox).disabled = (last as CheckBox).disabled or setup.rated)


func _minutes(n: int) -> String:
	return Texts.of("setup.minutes.none") if n == 0 else Texts.of("minutes") % n


# Building blocks


func _tab(title: String) -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 40)
	grid.add_theme_constant_override("v_separation", 7)
	var scroll := Page.scroll(grid)
	scroll.name = Texts.of(title)
	_tabs.add_child(scroll)
	return grid


## Put a line into a tab. `needs` names what a map or the rules must have for it to be shown. Where `tip` has nothing
## to say, the general text about this line is shown.
func _add(grid: GridContainer, title: String, control: Control, needs := "", tip: Variant = "") -> void:
	var usual := Texts.of(title + ".tip")
	if usual != title + ".tip":
		var special: Variant = tip
		tip = func() -> String:
			var said: String = special.call() if special is Callable else special
			return said if said != "" else usual
	var words := Look.label(Texts.of(title), 17)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.mouse_filter = Control.MOUSE_FILTER_PASS
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.custom_minimum_size.x = 170
	control.size_flags_horizontal = Control.SIZE_SHRINK_END
	var row := Look.row([words, control], 10)
	row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.custom_minimum_size.y = 38
	if tip is Callable or tip != "":
		row.mouse_filter = Control.MOUSE_FILTER_PASS
		Tips.attach(row, tip)
		Tips.attach(control, tip)
	grid.add_child(row)
	if needs != "":
		_fields.append(func() -> void: row.visible = _has(needs))


func _has(what: String) -> bool:
	match what:
		"random":
			return setup.kind == "random"
		"biome", "placement", "landscape", "daytime", "water_level":
			return setup.get(what) != "" and setup.kind == "random"
		"sea_rise":
			return setup.sea_rise >= 0
		"difficulty":
			return setup.facts().has("SupportedTriggerDifficulties")
		"relic":
			return setup.has_condition("capture_the_relic")
		"wonder":
			return setup.has_condition("wonder")
		"regicide":
			return setup.has_condition("regicide") and setup.kind != "scenario"
	return true


## A choice whose entries are asked for whenever something changed. With `free` one can write a number of one's own.
func _choice(entries: Callable, current: Callable, named: Callable, choose: Callable, wide: float, free := false) -> Control:
	var box := OptionButton.new()
	box.focus_mode = Control.FOCUS_NONE
	box.custom_minimum_size.x = wide
	box.clip_text = true
	box.fit_to_longest_item = false
	box.get_popup().max_size.y = 620
	var shown := []
	box.item_selected.connect(func(at: int) -> void:
		if at < shown.size():
			choose.call(shown[at])
		else:
			_ask_number(current.call(), choose))
	var sync := func() -> void:
		var list: Array = entries.call()
		if list != shown or box.get_item_count() == 0:
			shown.assign(list)
			box.clear()
			for entry: Variant in list:
				box.add_item(named.call(entry))
			if free:
				box.add_item(Texts.of("setup.own_number"))
		box.select(shown.find(current.call()))
		box.disabled = not may_change or free and setup.fixed()
	_fields.append(sync)
	box.set_meta("box", box)
	return box


func _ask_number(now: int, choose: Callable) -> void:
	windows.ask_text(Texts.of("setup.own_number"), str(now), func(text: String) -> void:
		if text.is_valid_int() and int(text) > 0:
			choose.call(clampi(int(text), 1, 100000))
		else:
			_sync(), _sync)


func _box(name: String, scenario_decides := false) -> CheckBox:
	var box := CheckBox.new()
	box.focus_mode = Control.FOCUS_NONE
	box.toggled.connect(func(on: bool) -> void:
		if not _busy:
			setup.put(name, on))
	_fields.append(func() -> void:
		box.button_pressed = setup.get(name)
		box.disabled = not may_change or scenario_decides and setup.fixed())
	return box


func _slider(name: String, least: int, most: int, named: Callable) -> Control:
	var slider := HSlider.new()
	slider.min_value = least
	slider.max_value = most
	slider.focus_mode = Control.FOCUS_NONE
	slider.custom_minimum_size = Vector2(170, 26)
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var words := Look.label("", 16, Look.GOLD, Look.bold)
	words.custom_minimum_size.x = 82
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	slider.value_changed.connect(func(value: float) -> void:
		words.text = named.call(int(value))
		if not _busy:
			setup.put(name, int(value)))
	_fields.append(func() -> void:
		slider.value = setup.get(name)
		words.text = named.call(int(slider.value))
		slider.editable = may_change and not setup.fixed())
	return Look.row([slider, words], 8)


## Show what is chosen now.
func _sync() -> void:
	if _busy:
		return
	_busy = true
	if _list.get_child_count() != setup.players.size():
		_build_players()
	for field in _fields:
		field.call()
	for field in _player_fields:
		field.call()
	_show_map()
	var problem := setup.problem()
	var warning := setup.warning()
	if net and not may_change:
		_start.text = Texts.of(["net.ready", "net.stay_ready", "net.not_ready"][int(net.me().get("ready", Net.NOT_READY))])
		_start.visible = setup.my_number() > 0
		problem = ""
		warning = ""
	elif net and problem == "" and not net.everybody_ready():
		problem = "net.not_all_ready"
	_start.disabled = problem != ""
	_notice.text = Describe.bad(Texts.of(problem)) if problem != "" else "[color=#%s]%s[/color]" % [Look.WARN.to_html(false), Texts.of(warning)] if warning != "" else "[color=#%s]%s[/color]" % [Look.GOLD.to_html(false), Texts.of("lobby.is_rated")] if setup.rated and net else ""
	_busy = false


func _show_map() -> void:
	var variant := ""
	if setup.landscape not in ["", "random"]:
		variant = _landscape(setup.landscape).get("Preview", "")
	elif setup.daytime not in ["", "random"]:
		variant = _named("Daytime", "Id", setup.daytime).get("Preview", "")
	_preview.texture = Maps.preview(setup.map, variant) if setup.map != "random" else null
	_map_name.text = Maps.name_of(setup.map)
	_map_text.text = Texts.of("setup.random_map.tip") if setup.map == "random" else Maps.about(setup.map)


# Templates


func _open_templates() -> void:
	var page := TemplatesPage.new(windows, setup)
	page.taken.connect(func() -> void:
		_build_players()
		_sync())
	windows.cover(page)


## A button in the colour of a player that opens a small palette.
class ColourButton extends Control:
	signal picked(colour: String)

	var colour := "ffffff":
		set(value):
			colour = value
			queue_redraw()
	var taken: Array = []
	var disabled := false

	func _init() -> void:
		custom_minimum_size = Vector2(34, 34)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	func _draw() -> void:
		draw_style_box(Look.flat(Color(colour), 5, Look.BRONZE.lightened(0.2), 0), Rect2(Vector2.ZERO, size).grow(-2))

	func _gui_input(event: InputEvent) -> void:
		if disabled or not (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
			return
		accept_event()
		var popup := PopupPanel.new()
		var grid := GridContainer.new()
		grid.columns = 4
		for choice: String in MatchSetup.COLOURS:
			var field := ColourButton.new()
			field.colour = choice
			field.disabled = true
			field.modulate.a = 0.5 if choice in taken and choice != colour else 1.0
			field.gui_input.connect(func(e: InputEvent) -> void:
				if e is InputEventMouseButton and e.pressed:
					picked.emit(choice)
					popup.hide())
			grid.add_child(field)
		popup.add_child(grid)
		popup.popup_hide.connect(popup.queue_free)
		add_child(popup)
		popup.popup(Rect2i(Vector2i(get_screen_position()) + Vector2i(0, int(size.y) + 4), Vector2i(10, 10)))
