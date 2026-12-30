class_name Main
extends Node
## Start of the game: shows the menu or a match. For tests: godot --path game -- --map=<folder/name> --view=x,z,zoom,tilt,turn[;...] --pictures=<folder>
## Views use the coordinates of the original game, angles are degrees. --wait=<seconds> lets the match run before. See `tests/pictures.gd`.

static var app: Main

const LARGE_PICTURE := Vector2i(3840, 2160)

var data := Civs.folder()
var session: Session
var hud: Hud
var menu: MainMenu
var options := {}
var music := MusicPlayer.new()
var sounds := Sounds.new()
var net := Net.new()
var online := Online.new(net)
var notices: Notices
## What the running match was started with, to be able to repeat it.
var played := {}
var editor: MapEditor
var editor_panel: EditorPanel
## The map in the editor while it is being tried.
var _workbench := {}

var _layer := CanvasLayer.new()
var _loading: Loading
var _backdrop: Backdrop
## The page on which everybody prepares a match together, also while another page lies above it.
var _lobby: SetupPage
var _since_save := 0.0
## Steps while a match is loaded: anything that begins later makes older ones stop.
var _start := 0


func _init() -> void:
	app = self


func _ready() -> void:
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=", true, 1)
		options[parts[0]] = parts[1] if parts.size() > 1 else ""
	Texts.load_all()
	if options.has("language"):
		Texts.use_language(options.language)
	Display.apply(self)
	Pointer.follow(get_window())
	add_child(Tips.new())
	add_child(Sharpness.new())
	_layer.layer = 10
	add_child(_layer)
	add_child(music)
	add_child(sounds)
	add_child(net)
	add_child(online)
	notices = Notices.new(online)
	add_child(notices)
	net.changed.connect(_on_net_changed)
	net.ended.connect(_on_net_ended)
	net.beginning.connect(_on_net_beginning)
	net.said.connect(_on_said)
	net.noticed.connect(_on_noticed)
	net.forged.connect(_dispute)
	online.told.connect(func(message: Dictionary) -> void:
		if message.is == "claim":
			_on_claim(int(message.id))
		elif message.is == "no" and message.to == "begin":
			_rated = 0)
	_layer.add_child(NetWarnings.new(net))
	if options.has("map"):
		var what := {"map": options.map, "settings": options.get("settings", ""), "viewer": int(options.get("player", "1"))}
		if options.has("random"):
			what.settings = JSON.stringify(_quick_settings(options.map))
		var problem := await play(what)
		if problem != "":
			printerr("PROBLEM ", problem)
			get_tree().quit(1)
			return
	elif options.has("edit"):
		await edit({"map": options.edit})
	else:
		var splash := Splash.new()
		add_child(splash)
		splash.fade()
		await show_menu()
	if testing():
		var tests: Node = load("res://tests/pictures.gd").new()
		add_child(tests)
		tests.run(self)


## Nobody sits in front of the screen: windows that wait for somebody would wait forever.
func testing() -> bool:
	return options.has("view") or options.has("do")


## Settings of a match against computer players for tests: --random=<players>[,<size>[,<seed>]]
func _quick_settings(map: String) -> Dictionary:
	var numbers: PackedStringArray = (options.random as String).split(",", false)
	var setup := MatchSetup.new()
	setup.kind = Maps.facts(map).get("Kind", "random")
	setup.use_map(map)
	if setup.kind == "random":
		setup.set_count(int(numbers[0]) if not numbers.is_empty() else 2)
		setup.size = int(numbers[1]) if numbers.size() > 1 else 256
	setup.seed = int(numbers[2]) if numbers.size() > 2 else 1
	if options.has("biome"):
		setup.biome = options.biome
	setup.watch(options.get("player", "1") == "-1")
	if options.has("teams"):
		for i in setup.players.size():
			setup.players[i].team = i % 2
		setup.teams_locked = true
	return setup.settings()


# Matches


## Begin a match, or go on with a stored one. Returns what went wrong. `what` contains:
## map (name of a map), settings (JSON text, empty for those of the map), viewer (own number or -1); for stored matches also state and map_bytes,
## view and groups; for recordings orders; speed; campaign; online (people in a network take part) and guest (somebody else is the host).
func play(what: Dictionary) -> String:
	var begun := Time.get_ticks_msec()
	_start += 1
	var mine := _start
	leave_menu()
	leave_editor()
	leave()
	played = what
	var settings: Variant = JSON.parse_string(what.settings) if what.get("settings", "") != "" else null
	# The player's own maps go with the match, because nobody else has them.
	if (what.map as String).begins_with("own/") and not what.has("map_bytes"):
		what.map_bytes = FileAccess.get_file_as_bytes(Maps.path_of(what.map) + ".map")
	var title: String = what.get("title", Maps.name_of(what.map))
	_loading = Loading.new(what.map, title)
	_layer.add_child(_loading)
	music.state = MusicPlayer.State.OFF
	await get_tree().process_frame
	await get_tree().process_frame
	# Whoever is sent away while the match is loaded does not need it any more.
	if mine != _start:
		return ""
	var watches: bool = what.has("orders")
	var preparation: RefCounted = ClassDB.instantiate("Preparation")
	var random: bool = (what.map as String).begins_with("random/")
	preparation.begin(data, what.map if random else Maps.path_of(what.map), what.get("settings", ""), what.get("state", PackedByteArray()), what.get("map_bytes", PackedByteArray()), not watches and not what.get("guest", false))
	while not preparation.finished():
		_loading.show_step(preparation.share() * 70.0, preparation.step())
		await get_tree().process_frame
		if mine != _start:
			return ""
	session = Session.new()
	session.computers = _computers(settings if settings is Dictionary else {})
	session.campaign = what.get("campaign", {})
	add_child(session)
	var problem := await session.begin(data, preparation, what, func(share: float, text: String) -> void: _loading.show_step(70.0 + share * 30.0, text))
	if problem != "":
		session.queue_free()
		session = null
		_loading.queue_free()
		_loading = null
		return problem
	if session.online and net.hosts():
		net.share_match(session.game.made_map(), what.get("state", PackedByteArray()))
	hud = Hud.new(session)
	hud.left_match.connect(to_menu)
	hud.wants_again.connect(again)
	_layer.add_child(hud)
	_layer.move_child(hud, 0)
	if what.has("view"):
		session.camera.recall_view(what.view)
	if what.has("groups"):
		session.selection.restore_groups(what.groups)
	session.assist.restore(what.get("assist", {}))
	session.camera.edge_scrolling = not testing()
	print("LOADED in %d ms" % (Time.get_ticks_msec() - begun))
	music.use_civilisation(data, session.game.player(maxi(what.viewer, 1)).civ)
	music.state = MusicPlayer.State.PEACE
	session.turned.connect(_on_turned)
	session.game.stopped.connect(_on_stopped)
	session.ended.connect(func(won: bool, _reason: String) -> void:
		music.state = MusicPlayer.State.VICTORY if won else MusicPlayer.State.DEFEAT
		_report("won" if won else "lost"))
	Display.apply(self)
	_since_save = 0.0
	# The first pictures take longer because everything goes to the graphics card.
	session.game.paused = true
	for i in 1 if testing() else 4:
		await get_tree().process_frame
		if mine != _start:
			return ""
	session.game.paused = false
	# Not earlier: at high speed turns are prepared ahead, and the others have to get all of them.
	session.game.set_speed(what.get("speed", 1.0))
	if session.online:
		net.attach(session)
		_begin_rated()
	_loading.finish()
	_loading = null
	return ""


## The world cannot be calculated any further. That should never happen, but if it does the player has to know.
func _on_stopped() -> void:
	_report("disputed")
	await get_tree().process_frame
	if session == null:
		return
	leave()
	net.close()
	show_menu()
	menu.windows.tell(Texts.of("load.failed"), Texts.of("load.stopped"))


## The music follows what happens.
func _on_turned(_number: int, _news: Array) -> void:
	if session and not session.watching and music.state in [MusicPlayer.State.PEACE, MusicPlayer.State.BATTLE]:
		music.state = MusicPlayer.State.BATTLE if session.stage.battle() else MusicPlayer.State.PEACE


static func _computers(settings: Dictionary) -> Array:
	var found := []
	var players: Array = settings.get("PlayerData", [])
	var shift := 1 if players.is_empty() or players[0] is Dictionary and players[0].get("Civ", "") != "gaia" else 0
	for i in players.size():
		if players[i] is Dictionary and str(players[i].get("AI", "")) != "":
			found.append(i + shift)
	return found


## Begin a match and tell the player if that is not possible.
func try_to_play(what: Dictionary) -> void:
	var problem := await play(what)
	if problem != "":
		printerr("PROBLEM ", problem)
		if not _workbench.is_empty():
			await to_menu()
			editor_panel.windows.tell(Texts.of("load.failed"), Texts.of(problem))
			return
		show_menu()
		menu.windows.tell(Texts.of("load.failed"), Texts.of(problem))


## A match with everything that was decided in the setup.
func begin_match(setup: MatchSetup, campaign := {}) -> void:
	var map := setup.chosen_map()
	var wished := setup.map
	setup.map = map
	var settings := setup.settings()
	setup.map = wished
	try_to_play({"map": map, "settings": JSON.stringify(settings), "viewer": setup.my_number(), "speed": setup.speed, "campaign": campaign})


## Play a scenario as it was meant, for the tutorial and campaigns.
func start_map(map: String, extra := {}, campaign := {}) -> void:
	var setup := MatchSetup.new()
	setup.kind = Maps.facts(map).get("Kind", "scenario")
	setup.use_map(map)
	var settings := setup.settings()
	settings.merge(extra, true)
	try_to_play({"map": map, "settings": JSON.stringify(settings), "viewer": 1, "campaign": campaign})


## The same match from its beginning.
func again() -> void:
	var what := played.duplicate()
	for part: String in ["state", "view", "groups"]:
		what.erase(part)
	try_to_play(what)


func resume(head: Dictionary) -> void:
	var stored := Saves.content_of(head.path)
	try_to_play({"map": head.map, "settings": head.settings, "viewer": int(head.viewer), "state": stored.get("state", PackedByteArray()), "map_bytes": stored.get("map", PackedByteArray()), "view": head.view, "groups": head.groups, "campaign": head.get("campaign", {}), "title": Texts.of(head.title)})


## End the match without showing anything else.
func leave() -> void:
	if session:
		_report("left")
	if hud:
		hud.queue_free()
		hud = null
	if session:
		session.close()
		session.queue_free()
		session = null


# Menu


func to_menu() -> void:
	var campaign: Dictionary = session.campaign if session else {}
	var from_lobby := net.match_id != 0
	leave()
	leave_editor()
	net.close()
	if not _workbench.is_empty():
		var map := _workbench
		_workbench = {}
		await edit(map)
		return
	show_menu()
	if not campaign.is_empty():
		Campaigns.show_run(menu.windows, campaign.run)
	elif from_lobby and online.state != Online.State.OFF:
		open_lobby()


## The menu is there at once, only the scene behind it takes a moment. Whoever waits for this function waits for the scene too.
func show_menu() -> void:
	_start += 1
	if menu == null:
		menu = MainMenu.new()
		_layer.add_child(menu)
	music.use_civilisation(data, "")
	music.state = MusicPlayer.State.MENU
	Display.apply(self)
	if not Settings.on("welcomed") and not testing():
		menu.windows.toggle("welcome")
	if not Settings.on("menu_scene") or _backdrop != null:
		return
	var scene := Backdrop.new()
	_backdrop = scene
	add_child(scene)
	await scene.begin(data, options.get("scene", ""))
	if menu and is_instance_valid(scene) and _backdrop == scene:
		menu.reveal()


func leave_menu() -> void:
	if menu:
		menu.queue_free()
		menu = null
	if _backdrop:
		_backdrop.close()
		_backdrop.queue_free()
		_backdrop = null


## Open the setup for a new match, with a certain map if wanted.
func set_up(map := "", filter := "", campaign := {}) -> void:
	var setup := MatchSetup.new()
	setup.take_last()
	if map != "":
		setup.kind = Maps.facts(map).get("Kind", "random")
		if setup.kind not in Maps.TYPES:
			setup.kind = "scenario"
		setup.filter = filter if filter != "" else "all"
		setup.use_map(map)
	var page := SetupPage.new(menu.windows, setup)
	page.started.connect(func() -> void:
		Settings.put("setup", setup.store())
		begin_match(setup, campaign))
	page.left.connect(menu.windows.close)
	menu.windows.open("setup", page)


# Playing with others


func network(way: String) -> void:
	match way:
		"host":
			menu.windows.open("network", LanPage.HostPage.new(menu.windows), true)
		"host_saved":
			var saves := SavesPage.new(menu.windows, false)
			saves.only_choose = true
			saves.chosen.connect(func(head: Dictionary) -> void: menu.windows.cover(LanPage.HostPage.new(menu.windows, head)))
			menu.windows.open("load", saves, true)
		_:
			menu.windows.open("network", LanPage.new(menu.windows, way), true)


## The lobby, or its door for whoever is not logged in yet.
func open_lobby() -> void:
	var windows := hud.windows if hud else menu.windows if menu else null
	if windows == null:
		return
	if not online.inside():
		windows.open("lobby", EntryPage.new(windows, online), true)
		return
	windows.open("lobby", LobbyPage.new(windows, online), true)
	if online.recovery != "":
		windows.cover(AccountPage.CodePage.new(windows, online))


## Show the lobby above what is open, for example while a match is prepared.
func toggle_lobby() -> void:
	var windows := hud.windows if hud else menu.windows if menu else null
	if windows == null:
		return
	if windows.page is LobbyPage or windows.page is EntryPage:
		if not windows.on_key("cancel"):
			windows.close()
	elif net.match_id != 0 or online.inside():
		windows.cover(LobbyPage.new(windows, online), "lobby")
	elif session == null and net.role == Net.Role.NONE and windows.page == null:
		open_lobby()


func join_in_lobby(id: int, title: String, secret: String) -> void:
	var problem := net.join_in_lobby(id, title, secret)
	if problem != "":
		menu.windows.tell(Texts.of("net.title"), Texts.of(problem))
		return
	menu.windows.question(title, Texts.of("net.connecting"), [["ask.cancel", net.close]])


func accept_invitation(id: int) -> void:
	var entry: Dictionary = online.matches.get(id, {})
	if entry.is_empty() or menu == null or net.role != Net.Role.NONE:
		return
	if entry.facts.password:
		menu.windows.ask_text(Texts.of("net.password"), "", func(secret: String) -> void: join_in_lobby(id, entry.facts.title, secret), Callable(), "", true)
	else:
		join_in_lobby(id, entry.facts.title, "")


# Rated matches


## Number of the match in the lobby that counts for the rating of this player and is not over yet.
var _rated := 0
## Number of one that does not count any more because the two games do not agree about it.
var _disputed := 0
## Seconds that a slow computer may be behind the other one.
static var claim_wait := 60.0


func _begin_rated() -> void:
	_rated = 0
	var number: int = net.me().get("number", -1)
	if net.match_id <= 0 or number <= 0 or not session.match_settings().get("RatingEnabled", false):
		return
	for person: Dictionary in net.people.values():
		if person.number > 0 and person.number != number:
			_rated = net.match_id
			online.say({"do": "resume" if _rated in online.counting else "begin", "id": _rated, "against": person.name})
	if _disputed == net.match_id:
		_dispute()


## Tell the lobby how a rated match has ended, once.
func _report(outcome: String) -> void:
	if _rated > 0 and session and not session.replaying:
		online.report(_rated, outcome, session.game.seconds() if session.game else 0.0)
	_rated = 0


## The host has done something that cannot be right, by mistake or on purpose. Then the match goes on, but nobody wins or loses points.
func _dispute() -> void:
	_disputed = net.match_id
	if _rated > 0:
		_report("disputed")
		_on_noticed(Texts.of("lobby.void.disputed"))


## The other game says that it has won. If the match is not over here after a while, one of the two is wrong.
func _on_claim(id: int) -> void:
	if session == null or _rated != id:
		online.say({"do": "report", "id": id, "outcome": "cut", "seconds": 0})
		return
	var mine := session
	await get_tree().create_timer(claim_wait).timeout
	if session == mine and _rated == id:
		_dispute()


## Open a match for others. Returns what went wrong.
func host(title: String, port: int, secret: String, stored := {}, in_lobby := false) -> String:
	var problem := net.open(title if title != "" else MatchSetup.my_name(), port, secret, in_lobby)
	if problem != "":
		return problem
	var setup := MatchSetup.new(true)
	setup.may_rate = in_lobby
	if not stored.is_empty():
		setup.use_stored(stored)
	else:
		setup.take_last()
	net.setup = setup
	setup.changed.connect(func() -> void:
		setup.settle_rating()
		setup.own_name = net.shown_name(net.my_id)
		setup.nicks.clear()
		for who: String in net.people:
			setup.nicks[who] = net.shown_name(who)
		net.unready()
		net.tell_lobby())
	_show_lobby()
	setup.changed.emit()
	if in_lobby:
		online.show_match_again()
	return ""


func join(address: String, port: int, secret: String) -> void:
	var problem := net.join(address, port, secret)
	if problem != "":
		menu.windows.tell(Texts.of("net.title"), Texts.of(problem))
		return
	menu.windows.question(Texts.of("net.title"), Texts.of("net.connecting"), [["ask.cancel", net.close]])


func _show_lobby() -> void:
	menu.windows.close_all()
	var page := SetupPage.new(menu.windows, net.setup, net)
	_lobby = page
	page.started.connect(_begin_with_others)
	page.left.connect(func() -> void:
		var from_lobby := net.match_id != 0
		menu.windows.close()
		net.close()
		if from_lobby and online.state != Online.State.OFF:
			open_lobby())
	menu.windows.open("setup", page)


func _begin_with_others() -> void:
	var setup := net.setup
	if setup.stored.is_empty():
		Settings.put("setup_online", setup.store())
	var what := {"map": setup.map, "viewer": setup.my_number(), "speed": setup.speed, "online": true}
	if not setup.stored.is_empty():
		var head := setup.stored
		var content := Saves.content_of(head.path)
		var settings: Dictionary = JSON.parse_string(head.settings)
		settings.RatingEnabled = false
		what.merge({"settings": JSON.stringify(settings), "state": content.get("state", PackedByteArray()), "map_bytes": content.get("map", PackedByteArray()), "title": Texts.of(head.title)}, true)
	else:
		what.map = setup.chosen_map()
		var wished := setup.map
		setup.map = what.map
		what.settings = JSON.stringify(setup.settings())
		setup.map = wished
	net.start(what)
	try_to_play(what)


func _on_net_changed() -> void:
	if net.role == Net.Role.GUEST and not net.running and net.setup and session == null and menu and (not is_instance_valid(_lobby) or _lobby.is_queued_for_deletion()):
		_show_lobby()


func _on_net_beginning(what: Dictionary) -> void:
	# In the middle of a match the host only sends its world if this computer has calculated something else.
	if session and _rated == net.match_id:
		_dispute()
	what.merge({"online": true, "guest": true}, true)
	try_to_play(what)


func _on_net_ended(reason: String, id := 0) -> void:
	var played_on := session != null and not session.watching
	if session:
		_report("cut")
	if session or _loading:
		_start += 1
		if _loading:
			_loading.queue_free()
			_loading = null
		leave()
		show_menu()
	elif not menu.windows.page is LanPage and not (id > 0 and menu.windows.page is LobbyPage):
		menu.windows.close_all()
	if id > 0:
		if online.state != Online.State.OFF and not menu.windows.page is LobbyPage:
			open_lobby()
		var entry: Dictionary = online.matches.get(id, {})
		if reason in ["net.problem.needs_password", "net.problem.password"]:
			menu.windows.ask_text(Texts.of("net.password"), "", func(secret: String) -> void: join_in_lobby(id, entry.get("facts", {}).get("title", ""), secret), Callable(), Texts.of(reason), true)
		elif reason == "net.problem.lost" and played_on and not entry.is_empty():
			# The match goes on without this player, who can come back.
			menu.windows.question(Texts.of("net.over"), Texts.of(reason) + "\n\n" + Texts.of("lobby.rejoin.ask"), [["lobby.rejoin", join_in_lobby.bind(id, entry.facts.title, "")], ["ask.no", Callable()]])
		else:
			menu.windows.tell(Texts.of("net.over"), Texts.of(reason))
		return
	if reason in ["net.problem.needs_password", "net.problem.password"]:
		menu.windows.ask_text(Texts.of("net.password"), "", func(secret: String) -> void: join(net.address, net.port, secret), Callable(), Texts.of(reason), true)
	else:
		menu.windows.tell(Texts.of("net.over"), Texts.of(reason))


func _on_said(from: String, text: String, to: int) -> void:
	if session and hud:
		session.hear(net.people[from].number if net.people.has(from) else -1, net.name_of(from), text, to)


func _on_noticed(text: String) -> void:
	if hud:
		hud.log.say(Describe.faint(Describe.safe(text)))


# Map editor


## Open the map editor: with a map by its name {map}, with {bytes}, or with an empty map.
func edit(what := {}) -> void:
	_start += 1
	leave_menu()
	leave_editor()
	leave()
	_loading = Loading.new(what.get("map", ""), Texts.of("editor.title"))
	_layer.add_child(_loading)
	for i in 2:
		await get_tree().process_frame
	music.use_civilisation(data, "")
	music.state = MusicPlayer.State.PEACE
	editor = MapEditor.new()
	add_child(editor)
	var problem := editor.begin(data, what)
	if problem == "":
		editor_panel = EditorPanel.new(editor)
		editor.left.connect(to_menu)
		_layer.add_child(editor_panel)
		_layer.move_child(editor_panel, 0)
	Display.apply(self)
	for i in 3:
		await get_tree().process_frame
	_loading.finish()
	_loading = null
	if problem != "":
		printerr("PROBLEM ", problem)
		leave_editor()
		show_menu()
		menu.windows.tell(Texts.of("editor.title"), Texts.of(problem))


func leave_editor() -> void:
	if editor_panel:
		editor_panel.queue_free()
		editor_panel = null
	if editor:
		editor.queue_free()
		editor = null


## Play the map from the editor against the computer. Afterwards the editor opens again.
func try_map(from: MapEditor) -> void:
	_workbench = from.state()
	var settings := from.settings.duplicate(true)
	settings.merge({"Seed": randi() % 100000 + 1, "AISeed": randi() % 100000 + 1, "CheatsEnabled": true}, true)
	for i: int in settings.PlayerData.size():
		if i == 0:
			settings.PlayerData[i].AI = ""
		elif not settings.PlayerData[i].has("AI"):
			settings.PlayerData[i].merge({"AI": "petra", "AIDiff": 3, "AIBehavior": "random"}, true)
	try_to_play({"map": _workbench.map, "map_bytes": _workbench.bytes, "settings": JSON.stringify(settings), "viewer": 1, "title": Texts.of(settings.Name)})


func language_changed() -> void:
	if menu:
		menu.build()
	if hud:
		hud.refresh()


# Always


func _process(delta: float) -> void:
	var minutes := Settings.number("autosave")
	if session == null or hud == null or minutes <= 0.0 or session.game.paused or session.watching or testing():
		return
	_since_save += delta
	if _since_save >= minutes * 60.0:
		_since_save = 0.0
		Saves.write_automatic(session)


## Keys that work everywhere.
func _unhandled_key_input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo():
		return
	for name in Hotkeys.actions(event):
		match name:
			"screenshot":
				_picture(false)
			"big_screenshot":
				_picture(true)
			"grab_mouse":
				Settings.put("keep_mouse", not Settings.on("keep_mouse"))
				Display.apply(self)
			"exit":
				leave()
				get_tree().quit()
			"fullscreen":
				Settings.put("fullscreen", not Settings.on("fullscreen"))
				Display.apply(self)
			"lobby":
				toggle_lobby()
			"fps":
				Settings.put("show_fps", not Settings.on("show_fps"))
			_:
				continue
		get_viewport().set_input_as_handled()


## The buttons of the mouse can be used like keys.
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		_unhandled_key_input(event)


## Keep what is on the screen, or a large picture of the battlefield without the interface.
func _picture(large: bool) -> void:
	var view: Viewport = get_viewport()
	large = large and session != null
	if large:
		view = _large_view()
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var folder := OS.get_system_dir(OS.SYSTEM_DIR_PICTURES).path_join("Zero Aeterna")
	DirAccess.make_dir_recursive_absolute(folder)
	var path := folder.path_join(Time.get_datetime_string_from_system().replace(":", "-") + ".png")
	view.get_texture().get_image().save_png(path)
	if large:
		view.queue_free()
	if hud:
		hud.log.say(Texts.of("news.picture") % path)


## A second look at the same world, larger than the screen.
func _large_view() -> SubViewport:
	var view := SubViewport.new()
	view.size = LARGE_PICTURE
	view.world_3d = get_viewport().find_world_3d()
	view.msaa_3d = Viewport.MSAA_2X
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	var eye := Camera3D.new()
	for part: String in ["fov", "near", "far", "cull_mask", "attributes", "environment"]:
		eye.set(part, session.camera.get(part))
	view.add_child(eye)
	add_child(view)
	eye.global_transform = session.camera.global_transform
	return view


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and session:
		session.close()
	if session == null or hud == null or testing() or not Settings.on("pause_in_background"):
		return
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not session.game.paused and not session.online:
		session.game.paused = true
		session.asleep = true
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		if session.asleep:
			session.game.paused = false
		session.asleep = false
		Display.apply(self)
