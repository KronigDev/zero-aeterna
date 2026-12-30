class_name Session
extends Node3D
## A match on the screen: brings simulation, landscape, camera, selection and orders together.

signal turned(number: int, news: Array)
signal ended(won: bool, reason: String)     # for the player of this computer

const DOUBLE_CLICK := 500

enum Mouse { IDLE, SELECTING, BOX, ORDERING, DRAWING, FLARE }

var game: Node
var stage: Node3D
var world: World
var camera := RtsCamera.new()
var content: Content
var selection: Selection
var orders: Orders
var assist: Assist
var quick: Quick
var placement := Placement.new()
var marks := Marks.new()
var lines: Lines
var hud: Control
var controls_all := false
## True for somebody who only looks on, or whose match is over.
var watching := false
## The place of the player of this computer, also after a defeat; -1 for those who only watch.
var mine := -1
## The player who gets the orders of this computer. Differs from `mine` only while somebody tries things out as another player.
var acts_as := -1
## Name of the map, players controlled by the computer, and whether other people take part.
var map_id := ""
var settings_text := ""
var computers: Array = []
var online := false
## The network of the match, null if nobody else takes part.
var net: Net
## Text while everybody waits for somebody, otherwise empty.
var waits_for := ""
## Only the background of the menu: nobody plays and nothing is kept.
var scenery := false
## A recording is shown.
var replaying := false
## Folder of the recording that is being made.
var record := ""
## Number with which this computer has started, also if it only watches a recording.
var _seat := 1
## Run and level of the campaign that this match belongs to.
var campaign := {}
## True while the match waits only because another window is in front.
var asleep := false
var mouse := Mouse.IDLE
## What a right click would do at the moment.
var action := {}
## Which relatives of the selection shine as long as a key is held: "guarding" for its guards, "guarded" for those it guards.
var _shown_guards := ""
## Whoever watches a player also looks at whatever that player commands.
var follow_orders := false
var _flared_at := -10.0

var ambience: Ambience
var _settings := {}
## Sounds of every kind that was asked for.
var _voices := {}
var _facts := {}
var _kinds := {}
var _me := {}
var _press := Vector2.ZERO
var _clicks := 0
var _clicked := 0
var _clicked_at := 0
var _hovered := 0
var _line: PackedVector3Array = []
var _box := Panel.new()
var _last_key := ""
var _last_key_at := 0
var _sights: Array[ImageTexture] = []
var _lifted := false
var _sight_age := 1.0


## Show a match that has been prepared; `what` as in `Main.play`. Returns what went wrong, or an empty text. `tell` hears how far it is.
func begin(data: String, preparation: RefCounted, what: Dictionary, tell := Callable()) -> String:
	var step := func(share: float, text: String) -> void:
		if tell.is_valid():
			tell.call(share, text)
		await get_tree().process_frame
	map_id = what.map
	settings_text = what.get("settings", "")
	online = what.get("online", false)
	replaying = what.has("orders")
	watching = what.viewer < 0 or replaying
	mine = -1 if watching else what.viewer
	acts_as = mine
	_seat = what.viewer
	set_process(false)
	set_process_input(false)
	set_process_unhandled_input(false)
	game = ClassDB.instantiate("Game")
	add_child(game)
	if online:
		game.connect_as(not what.get("guest", false))
	if replaying:
		game.replay(what.orders)
	elif not scenery:
		record = "" if Main.app.testing() and not Main.app.options.has("record") else Replays.begin(what)
		if record != "":
			game.record(record.path_join("orders.bin"))
	# Whoever watches a recording sees everything first and may choose a player then.
	var problem: String = game.start(preparation, -1 if replaying else what.viewer)
	if problem != "":
		return problem
	# From here on everybody uses what the map script has decided.
	settings_text = game.settings()
	what.settings = settings_text
	_settings = JSON.parse_string(settings_text) if settings_text != "" else {}
	for text: String in game.problems:
		push_warning(text)
	if record != "":
		Replays.describe(record, self, what)
	await step.call(0.1, "load.step.land")
	world = World.new()
	add_child(world)
	world.use_map(game)
	await step.call(0.4, "load.step.people")
	stage = ClassDB.instantiate("Stage")
	_apply_settings()
	stage.hearing = Sounds.FARTHEST
	add_child(stage)
	content = Content.new(stage)
	Effects.light(world)
	stage.set_grounds(world.dust())
	ambience = Ambience.new()
	add_child(ambience)
	Sounds.here.forget_sorts()
	add_child(marks)
	marks.setup(stage, world.height_texture, world.side)
	selection = Selection.new(self)
	selection.chosen.connect(func(id: int) -> void: Sounds.here.of_object(stage, id, "select"))
	orders = Orders.new(self)
	assist = Assist.new(self)
	quick = Quick.new(self)
	orders.given.connect(_on_given)
	add_child(placement)
	placement.setup(self)
	if not scenery:
		lines = Lines.new()
		add_child(lines)
		lines.setup(self, world.height_texture, world.side)
	stage.set_colours(colours())
	RenderingServer.global_shader_parameter_set("map_side", world.side)
	RenderingServer.global_shader_parameter_set("land", world.height_texture)
	game.prepare(stage)
	game.turn.connect(_on_turn)
	_refresh_sight()
	while not content.provide(60.0):
		await step.call(0.4 + 0.35 * content.share(), "load.step.people")
	await step.call(0.75, "load.step.people")
	await content.decorate(world.map.objects(), func(share: float) -> void: await step.call(0.75 + 0.15 * share, "load.step.people"))
	ambience.learn(world.map.objects())
	await step.call(0.9, "load.step.people")
	camera.ground = world.surface_at
	camera.side = world.side
	camera.is_round = is_round()
	camera.place_of = stage.place_of
	add_child(camera)
	camera.make_current()
	_go_home()
	# What stands near the first view comes in its finest shape from the beginning.
	for i in 60:
		stage.draw(camera)
		if content.provide(60.0) and i > 0:
			break
		await step.call(0.95, "load.step.people")
	_box.visible = false
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = Color(1, 1, 1, 0.06)
	style.border_color = Color(1, 0.95, 0.8, 0.9)
	style.set_border_width_all(1)
	_box.add_theme_stylebox_override("panel", style)
	var layer := CanvasLayer.new()
	layer.layer = 5
	layer.add_child(_box)
	add_child(layer)
	set_process(true)
	if scenery:
		camera.set_process(false)
		camera.set_process_unhandled_input(false)
	else:
		set_process_input(true)
		set_process_unhandled_input(true)
	return ""


## The match is over for this computer.
func close() -> void:
	if record != "" and game:
		Replays.finish(record, self)
		record = ""


## Take over what the player has changed in the settings.
func use_settings() -> void:
	_apply_settings()
	if hud:
		hud.use_settings()


func _apply_settings() -> void:
	stage.bar_mode = 0 if scenery else int(Settings.value("health_bars"))
	stage.bar_rank = Settings.on("show_rank")
	stage.bar_experience = Settings.on("show_experience")
	stage.silhouettes = Settings.on("silhouettes") and not scenery
	stage.most_corpses = int(Settings.value("most_corpses"))
	stage.detail = Settings.number("detail")
	stage.particles = Settings.number("particles")
	stage.bare = not Settings.on("decorations")
	camera.farthest = maxf(Settings.number("view_distance"), RtsCamera.ZOOM_MAX)


## Colours of all players, or those for friend and enemy.
func colours() -> PackedColorArray:
	if hud and not hud.colours.is_empty():
		return hud.colours
	var found: PackedColorArray = []
	for number: int in game.player_count():
		found.append(game.player(number).colour)
	return found


func match_settings() -> Dictionary:
	if _settings.is_empty():
		var read: Variant = JSON.parse_string(world.map.settings())
		_settings = read if read is Dictionary else {}
	return _settings


func pause(on: bool) -> void:
	if net:
		net.pause(on)
	else:
		game.paused = on
	sound("pause")


## In a match with others everybody who has stopped it has to go on, so only one's own pause can be ended here.
func paused_here() -> bool:
	return net.people.has(net.my_id) and net.people[net.my_id].name in net.pausing if net else game.paused


func set_speed(speed: float) -> void:
	if net:
		net.set_speed(speed)
	else:
		game.set_speed(speed)


## Go where the player whose view this is gives orders, and select those who get them.
func _follow_order(item: Dictionary) -> void:
	var ids: PackedInt32Array = item.get("ids", PackedInt32Array())
	if item.text in ["repair", "delete"]:
		if item.has("place"):
			camera.follow(0)
			camera.go_to(item.place.x, item.place.z)
	elif item.text != "train" and stage.glance(item.id).get("moves", false):
		camera.follow(item.id)
	elif item.text != "train" and item.has("place"):
		camera.follow(0)
		camera.go_to(item.place.x, item.place.z)
	if item.other > 0:
		ids.append(item.other)
	selection.show(ids)


## Draw the attention of all allies to a place, but not more often than every three seconds.
func flare(place: Vector3) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if replaying or now < _flared_at + 3.0:
		return
	_flared_at = now
	if net:
		net.flare(place)
	else:
		show_flare(mine, place)


func show_flare(from: int, place: Vector3) -> void:
	hud.minimap.ping(place, from)
	marks.flare(place, hud.colour_of(from))
	sound("flare")
	var wanted: String = Settings.value("notify_flare")
	if from != mine and (wanted == "always" or wanted == "observer" and watching):
		hud.log.say(Texts.of("news.flare") % (hud.player_tag(from) if from > 0 else Texts.of("chat.observer")), place)


## Go to another moment of a recording.
func jump(seconds: float) -> void:
	selection.clear()
	game.jump(clampf(seconds, 0.0, game.length()))


## See the match with the eyes of another player, or everything with -1.
func look_as(player: int, act := false) -> void:
	selection.clear()
	game.view_as(player)
	acts_as = player if act and not watching else mine
	_me = {}
	_refresh_sight()
	if hud:
		hud._mix_colours()
		hud.refresh()


func has_allies() -> bool:
	var viewer: int = game.viewer()
	for number: int in range(1, game.player_count()):
		if number != viewer and viewer > 0 and me().stances[number] > 0 and game.player(number).stances[viewer] > 0 and game.player(number).state == "active":
			return true
	return false


## Say something to other players, `to` as in `Net.say`. Codes and commands do not reach anybody.
func say(text: String, to: int) -> void:
	if Cheats.run(text, self) or ChatCommands.run(text, self):
		return
	if net:
		net.say(text, to)
	else:
		hear(game.viewer(), "", text, to)


## Somebody has said something. `name` is only needed for those who watch.
func hear(from: int, name: String, text: String, to: int) -> void:
	var who: String = hud.player_tag(from) if from > 0 and from < game.player_count() else "[b]%s[/b]" % Describe.safe(name if name != "" else Texts.of("chat.observer"))
	var aim := ""
	if to >= 100:
		aim = Describe.faint(" " + Texts.of({100: "chat.to.allies", 101: "chat.to.enemies"}.get(to, "chat.to.observers")))
	elif to > 0 and to < game.player_count():
		aim = Describe.faint(" " + (Texts.of("chat.to_you") if to == mine else "> " + Describe.safe(Texts.of(game.player(to).name))))
	var words := Describe.safe(text)
	var line := "%s%s: %s" % [who, aim, words]
	if text.begins_with("/me "):
		line = "* %s%s %s" % [who, aim, words.trim_prefix("/me ")]
	hud.log.say(line, null, "chat", from, to)
	if to > 0 and to < 100:
		hud.log.last_partner = from if to == mine else to
	if from != mine:
		sound("chat")
		var own: String = Settings.value("player_name")
		if own != "" and own.to_lower() in text.to_lower() and Settings.on("nick_sound"):
			sound("called")


func _go_home() -> void:
	# Whoever watches begins with the first player, or with the one who made the recording.
	var viewer := maxi(_seat, 1)
	var home := Vector3(world.side / 2, 0, -world.side / 2)
	if viewer > 0:
		var players: Array = _settings.get("PlayerData", [])
		var at := viewer if not players.is_empty() and (not players[0] is Dictionary or players[0].get("Civ", "") == "gaia") else viewer - 1
		if at < players.size() and players[at] is Dictionary and players[at].get("StartingCamera") is Dictionary:
			camera.recall_view(start_view(players[at].StartingCamera, world))
			return
		var all: PackedInt32Array = stage.find("", viewer, false)
		for id in all:
			if "civil_centre" in stage.glance(id).kind:
				all = [id]
				break
		if not all.is_empty():
			home = stage.place_of(all[0])
	camera.jump(home.x, home.z)


## A view as maps store it: the place in the middle of it, in the coordinates of the original. Only maps from our own editor also know
## how far away and how turned the camera is.
static func start_view(stored: Dictionary, on: World) -> Dictionary:
	var from := Vector2(clampf(stored.Position.x, 0.0, on.side), clampf(-stored.Position.z, -on.side, 0.0))
	if float(stored.get("Zoom", 0.0)) > 0.0:
		return {"x": from.x, "z": from.y, "zoom": float(stored.Zoom), "tilt": float(stored.Rotation.x), "turn": -float(stored.Rotation.y)}
	return {"x": from.x, "z": from.y, "zoom": RtsCamera.ZOOM_DEFAULT, "tilt": deg_to_rad(RtsCamera.TILT_DEFAULT), "turn": 0.0}


func _process(delta: float) -> void:
	var spent := Spent.now()
	game.advance(minf(delta, 0.25), stage)
	spent = Spent.on("advance", spent)
	# Whoever appears for the first time may come a moment later, but nobody has to wait for it.
	content.provide(6.0)
	spent = Spent.on("new models", spent)
	stage.draw(camera)
	spent = Spent.on("stage", spent)
	var focus := camera.focus()
	Sounds.here.listen(camera, focus, camera.zoom())
	stage.ear = focus
	Sounds.here.hear(stage)
	ambience.follow(delta, world, stage, focus, camera.zoom())
	Spent.on("sounds", spent)
	if _sight_age < 1.0:
		_sight_age = minf(_sight_age + delta * 5.0, 1.0)
		RenderingServer.global_shader_parameter_set("sight_mix", _sight_age)


func _on_turn(number: int, news: Array) -> void:
	var spent := Spent.now()
	_facts.clear()
	_me = game.player(maxi(game.viewer(), 0))
	controls_all = mine > 0 and game.player(mine).get("controls_all", false)
	if selection.ids.is_empty():
		orders.chosen = ""
	selection.refresh()
	_show_guards()
	spent = Spent.on("turn: player", spent)
	_refresh_sight()
	spent = Spent.on("turn: sight", spent)
	var water: float = game.water()
	if not is_equal_approx(water, world.water_height):
		world.let_water_rise(water)
		stage.set_water(water)
	var trodden: Image = stage.take_wear()
	if trodden:
		world.tread(trodden)
	spent = Spent.on("turn: ground", spent)
	if placement.active():
		placement._refresh()
	elif mouse == Mouse.IDLE:
		_hover()
	if lines:
		lines.refresh()
	spent = Spent.on("turn: lines", spent)
	assist.on_turn(number)
	turned.emit(number, news)
	spent = Spent.on("turn: interface", spent)
	for item: Dictionary in news:
		Sounds.here.tell(stage, _sounds_of, item, game.viewer())
		if watching:
			if item.what == "ordered" and follow_orders and item.player == game.viewer():
				_follow_order(item)
			continue
		if item.what == "won" and int(item.other) & (1 << mine):
			_finish(true, item.text)
		elif item.what == "defeated" and item.player == mine:
			_finish(false, item.text)
	Spent.on("turn: news", spent)


## The match is over for this player, who may go on watching. Whoever is defeated sees everything from now on.
func _finish(won: bool, reason: String) -> void:
	watching = true
	if won and not campaign.is_empty():
		Campaigns.complete(campaign)
	if not won:
		look_as(-1)
	ended.emit(won, reason)


## Show the whole landscape, for pictures of it.
func lift_fog() -> void:
	_lifted = true
	var white := Image.create_empty(4, 4, false, Image.FORMAT_R8)
	white.fill(Color.WHITE)
	for name: String in ["sight_now", "sight_before"]:
		RenderingServer.global_shader_parameter_set(name, ImageTexture.create_from_image(white))


func _refresh_sight() -> void:
	if _lifted:
		return
	var image: Image = game.sight(stage)
	if image == null:
		image = Image.create_empty(1, 1, false, Image.FORMAT_R8)
		image.fill(Color.WHITE)
	if _sights.is_empty() or _sights[0].get_size() != Vector2(image.get_size()):
		_sights = [ImageTexture.create_from_image(image), ImageTexture.create_from_image(image)]
	else:
		_sights.reverse()
		_sights[1].update(image)
	RenderingServer.global_shader_parameter_set("sight_before", _sights[0])
	RenderingServer.global_shader_parameter_set("sight_now", _sights[1])
	RenderingServer.global_shader_parameter_set("sight_mix", 0.0)
	_sight_age = 0.0


# Questions


## Facts about an object, asked for at most once per turn.
func facts(id: int) -> Dictionary:
	if id <= 0:
		return {}
	if not _facts.has(id):
		_facts[id] = game.object(id)
	return _facts[id]


func me() -> Dictionary:
	if _me.is_empty():
		_me = game.player(maxi(game.viewer(), 0))
	return _me


## Money that is promised already counts as gone until the next turn.
func spend(cost: PackedFloat32Array, people: int) -> void:
	var purse: PackedFloat32Array = me().resources
	for i in mini(cost.size(), purse.size()):
		purse[i] -= cost[i]
	_me.resources = purse
	_me.population += people


func is_round() -> bool:
	return bool(JSON.parse_string(world.map.settings()).get("CircularMap", false))


func controls(ids: PackedInt32Array) -> bool:
	if not may_order():
		return false
	var viewer: int = game.viewer()
	for id in ids:
		if stage.glance(id).get("owner", -1) != viewer and not controls_all:
			return false
	return true


## Only one's own people listen, and only until a defeat. Whoever looks over the shoulder of somebody else cannot interfere.
func may_order() -> bool:
	return controls_all or acts_as > 0 and game.viewer() == acts_as and me().get("state", "") != "defeated"


## Whether the panels tell what these are busy with: to those who command them, and to everybody who only watches.
func sees_work_of(ids: PackedInt32Array) -> bool:
	return controls(ids) or watching and not ids.is_empty() and stage.glance(ids[0]).get("owner", 0) > 0


## The player whose prices, technologies and colour count for these objects.
func master_of(ids: PackedInt32Array) -> int:
	return stage.glance(ids[0]).get("owner", game.viewer()) if (watching or controls_all) and not ids.is_empty() else game.viewer()


func is_friend(owner: int) -> bool:
	return owner == game.viewer() or owner > 0 and me().stances[owner] > 0


func is_enemy(owner: int) -> bool:
	return owner != game.viewer() and (owner == 0 or me().stances[owner] < 0)


## Text of the simulation in the language of the player.
func words(text: String) -> String:
	return tr(text) if text != "" else ""


func price_text(cost: PackedFloat32Array) -> String:
	var parts: PackedStringArray = []
	var names: PackedStringArray = game.resources()
	for i in cost.size():
		if cost[i] > 0.0:
			parts.append("%d %s" % [ceili(cost[i]), tr("resource." + names[i])])
	return "  ".join(parts)


func lacking_text(cost: PackedFloat32Array) -> String:
	var parts: PackedStringArray = []
	var names: PackedStringArray = game.resources()
	for i in cost.size():
		var lack := ceili(cost[i] - me().resources[i])
		if lack > 0:
			parts.append("%d %s" % [lack, tr("resource." + names[i])])
	return tr("price.lacking") % ", ".join(parts) if not parts.is_empty() else ""


func sound(name: String) -> void:
	Sounds.here.own(name)


## What a kind of objects sounds like.
func _sounds_of(kind: String) -> Dictionary:
	if not _voices.has(kind):
		_voices[kind] = {"sounds": game.kind(kind, 0).get("sounds", {})}
	return _voices[kind]


## Whoever gets an order answers.
func _on_given(what: String, ids: PackedInt32Array, _place: Vector3) -> void:
	const ANSWERS := {
		"move": "walk", "attack_move": "attack_move", "patrol": "walk", "call_to_arms": "attack_move", "attack": "attack", "capture": "attack", "build": "build", "repair": "repair",
		"trade": "trade", "heal": "heal", "gather": "gather", "return": "gather", "garrison": "garrison", "occupy": "garrison", "guard": "walk", "collect": "collect_treasure",
	}
	if what == "build":
		sound("placed")
	if ANSWERS.has(what) and not ids.is_empty():
		Sounds.here.of_object(stage, ids[0], "order_" + ANSWERS[what])


# Mouse


func pointed_at() -> Vector3:
	return ground_at(Pointer.at)


## Place on the ground or water under a point of the screen.
func ground_at(point: Vector2) -> Vector3:
	return world.under(camera, point)


## Like `ground_at`, but on a plane at the height of the middle and beyond the edges of the map.
func flat_ground_at(point: Vector2) -> Vector3:
	var from := camera.project_ray_origin(point)
	var ray := camera.project_ray_normal(point)
	return from + ray * ((from.y - camera.focus().y) / maxf(-ray.y, 0.05))


func object_under(point: Vector2) -> int:
	return stage.object_at(camera.project_ray_origin(point), camera.project_ray_normal(point))


## The next click with the left button carries out this order.
func choose_order(what: String) -> void:
	orders.chosen = "" if orders.chosen == what else what
	_hover()


## Give an order at a place that was not clicked on the ground, but on the minimap.
func order_at(place: Vector3) -> void:
	var ids := selection.packed()
	var found := orders.determine(ids, 0)
	if not Hotkeys.pressed("queue"):
		orders.chosen = ""
	if not found.is_empty():
		orders.execute(found, place, ids)


func _hover() -> void:
	if scenery:
		return
	var over_hud: bool = hud != null and hud.covers(Pointer.at)
	_hovered = 0 if over_hud else object_under(Pointer.at)
	_highlight()
	action = {} if over_hud else orders.determine(selection.packed(), _hovered)


## Whatever is under the mouse shines, and with the keys for it also the guards of the selection or whom it guards.
func _highlight() -> void:
	var shown: PackedInt32Array = []
	if _hovered > 0:
		shown.append(_hovered)
	if _shown_guards != "":
		for id in selection.ids:
			var others: Array = Array(facts(id).get("guarded_by", PackedInt32Array())) if _shown_guards == "guarding" else [facts(id).get("guards", 0)]
			for other: int in others:
				if other > 0 and not other in shown:
					shown.append(other)
	stage.hover(shown)


func _show_guards() -> void:
	var wanted := "guarding" if Hotkeys.pressed("guarding") else "guarded" if Hotkeys.pressed("guarded") else ""
	if wanted != "" or _shown_guards != "":
		_shown_guards = wanted
		_highlight()


## The sign beside the mouse: what a click would do here.
func pointer() -> String:
	if scenery or hud == null or hud.covers(Pointer.at):
		return "flare" if mouse == Mouse.FLARE and not scenery else ""
	if mouse == Mouse.FLARE or mouse == Mouse.IDLE and Hotkeys.pressed("flare") and not replaying:
		return "flare"
	return "" if placement.active() or mouse == Mouse.BOX else action.get("cursor", "")


## While a button is held in the world, the interface does not get in the way.
func _input(event: InputEvent) -> void:
	if event is InputEventMouse and mouse in [Mouse.SELECTING, Mouse.BOX, Mouse.ORDERING, Mouse.DRAWING] and (event is InputEventMouseMotion or not event.is_pressed()):
		_unhandled_input(event)
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_on_motion(event)
	elif event is InputEventMouseButton:
		if not event.pressed or not _use_keys(event):
			_on_button(event)
	elif event is InputEventKey and event.pressed and not event.echo:
		_use_keys(event)
	elif event is InputEventKey and not event.pressed and mouse == Mouse.IDLE:
		_show_guards()
		_hover()


## Buttons of the mouse can have actions too.
func _use_keys(event: InputEvent) -> bool:
	for name in Hotkeys.actions(event):
		if hud and hud.windows.on_key(name) or _on_key(name) or quick.on_key(name) or hud and hud.on_key(name):
			get_viewport().set_input_as_handled()
			return true
	return false


func _on_motion(event: InputEventMouseMotion) -> void:
	if placement.active():
		placement.follow(ground_at(event.position))
		return
	match mouse:
		Mouse.IDLE:
			_hover()
		Mouse.SELECTING when event.position.distance_to(_press) >= Settings.number("drag_distance"):
			mouse = Mouse.BOX
			_draw_box(event.position)
		Mouse.BOX:
			_draw_box(event.position)
		Mouse.ORDERING when event.position.distance_to(_press) >= Settings.number("drag_distance"):
			mouse = Mouse.DRAWING
			_line = [ground_at(_press)]
		Mouse.DRAWING:
			var place := ground_at(event.position)
			if place.distance_to(_line[-1]) >= 1.0:
				_line.append(place)


func _draw_box(to: Vector2) -> void:
	var area := Rect2(_press, Vector2.ZERO).expand(to)
	_box.position = area.position
	_box.size = area.size
	_box.visible = true
	stage.hover(_preferred(stage.objects_in(camera, area)))


## Of everything in a rectangle people come first, then defences, then the rest; keys ask for certain groups.
func _preferred(ids: PackedInt32Array) -> PackedInt32Array:
	var viewer: int = game.viewer()
	var own: PackedInt32Array = []
	for id in ids:
		var seen: Dictionary = stage.glance(id)
		if seen.owner == viewer or viewer < 0 and seen.owner > 0:
			own.append(id)
	var filters: PackedStringArray = ["Unit", "Defensive", ""]
	if Hotkeys.pressed("selection.wounded"):
		filters = ["wounded"]
	elif Hotkeys.pressed("selection.idle"):
		filters = ["idle"]
	elif Hotkeys.pressed("selection.civil"):
		filters = ["civil"]
	elif Hotkeys.pressed("selection.military"):
		filters = ["military"]
	for filter in filters:
		var found: PackedInt32Array = []
		for id in own:
			if _passes(id, filter):
				found.append(id)
		if not found.is_empty():
			return found
	return []


const MILITARY: PackedStringArray = ["Melee", "Ranged"]
## Who is looked for as an idle worker, in this order.
const WORKERS := "Civilian Trader FishingBoat Citizen"


func _passes(id: int, filter: String) -> bool:
	if filter == "":
		return true
	var seen: Dictionary = stage.glance(id)
	var classes := kind_classes(seen.kind)
	match filter:
		"wounded":
			return "Unit" in classes and seen.health <= Settings.number("wounded_below")
		"idle":
			return "Unit" in classes and not "Domestic" in classes and facts(id).get("idle", false)
		"civil", "military":
			var fights := false
			for name in MILITARY:
				fights = fights or name in classes
			return "Unit" in classes and fights == (filter == "military")
	return filter in classes


## Classes of a kind never change, so they are remembered.
func kind_classes(kind: String) -> PackedStringArray:
	if not _kinds.has(kind):
		_kinds[kind] = game.kind(kind, maxi(game.viewer(), 0)).get("classes", PackedStringArray())
	return _kinds[kind]


func _on_button(event: InputEventMouseButton) -> void:
	if event.button_index != MOUSE_BUTTON_LEFT and event.button_index != MOUSE_BUTTON_RIGHT:
		return
	var left := event.button_index == MOUSE_BUTTON_LEFT
	if placement.active():
		if not left and event.pressed:
			placement.cancel()
		elif left and event.pressed:
			placement.follow(ground_at(event.position))
			placement.press()
		elif left:
			placement.release()
		return
	if event.pressed:
		_press = event.position
		if left and (mouse == Mouse.FLARE or Hotkeys.pressed("flare")):
			mouse = Mouse.IDLE
			flare(ground_at(event.position))
		elif left and orders.chosen != "":
			_hover()
			if not Hotkeys.pressed("queue") and not Hotkeys.pressed("order_one"):
				orders.chosen = ""
			_order(event.position)
		elif left:
			mouse = Mouse.SELECTING
			var now := Time.get_ticks_msec()
			_clicks = _clicks + 1 if now - _clicked_at < DOUBLE_CLICK and event.double_click or _clicks == 2 and now - _clicked_at < DOUBLE_CLICK else 1
			_clicked_at = now
			if _clicks == 1 or _clicked == 0:
				_clicked = object_under(event.position)
		elif mouse == Mouse.BOX:
			_box.visible = false
			mouse = Mouse.IDLE
		elif orders.chosen != "" or mouse == Mouse.FLARE:
			orders.chosen = ""
			mouse = Mouse.IDLE
		elif may_order():
			mouse = Mouse.ORDERING
		return
	match mouse:
		Mouse.BOX when left:
			_box.visible = false
			_select(_preferred(stage.objects_in(camera, Rect2(_press, Vector2.ZERO).expand(event.position))))
		Mouse.SELECTING when left:
			_click()
		Mouse.ORDERING when not left:
			_hover()
			_order(event.position)
		Mouse.DRAWING when not left:
			_line.append(ground_at(event.position))
			if not orders.along_line(_line, selection.packed()):
				_hover()
				_order(event.position)
		_:
			return
	mouse = Mouse.IDLE
	_hover()


func _order(at: Vector2) -> void:
	if not action.is_empty():
		var place := ground_at(at)
		orders.execute(action, place, selection.packed())


func _click() -> void:
	if _clicked == 0:
		_clicked = object_under(_press)
	if _clicked == 0:
		if not Hotkeys.pressed("selection.add") and not Hotkeys.pressed("selection.remove"):
			selection.clear()
			_last_idle = 0
		return
	if camera.followed() != _clicked:
		camera.follow(0)
	var ids: PackedInt32Array = [_clicked]
	if _clicks > 1:
		var seen: Dictionary = stage.glance(_clicked)
		if not seen.is_empty():
			ids = similar(seen, _clicks == 2, Hotkeys.pressed("selection.offscreen"))
	_select(ids)


## Select these like a click would do, with the keys for adding and removing.
func choose(ids: PackedInt32Array) -> void:
	_select(ids)


## Everything of the same kind and owner; `ranks` counts all ranks as one kind.
func similar(seen: Dictionary, ranks: bool, everywhere: bool) -> PackedInt32Array:
	if not ranks:
		return stage.find(seen.kind, seen.owner, not everywhere)
	var group: String = game.kind(seen.kind, seen.owner).get("group", seen.kind)
	var found: PackedInt32Array = []
	for id: int in stage.find("", seen.owner, not everywhere):
		var kind: String = stage.glance(id).kind
		if kind == seen.kind or game.kind(kind, seen.owner).get("group", kind) == group:
			found.append(id)
	return found


func _select(ids: PackedInt32Array) -> void:
	if Hotkeys.pressed("selection.add"):
		selection.add(ids)
	elif Hotkeys.pressed("selection.remove"):
		selection.remove(ids)
	else:
		selection.replace(ids)
	stage.select(selection.packed())


# Keys


func _on_key(name: String) -> bool:
	var ids := selection.packed()
	var parts := name.split(".")
	if name.begins_with("group."):
		var number := parts[2].to_int()
		var now := Time.get_ticks_msec()
		var again := name == _last_key and now - _last_key_at < DOUBLE_CLICK
		_last_key = name
		_last_key_at = now
		match parts[1]:
			"save":
				selection.save_group(number)
			"add":
				selection.add_group(number)
			"select":
				selection.select_group(number)
				if again and not selection.ids.is_empty():
					look_at_object(selection.ids[0])
		stage.select(selection.packed())
		return true
	if name.begins_with("camera.jump."):
		if parts[2] == "set":
			camera.store(parts[3].to_int())
		else:
			camera.recall(parts[2].to_int())
		return true
	match name:
		"cancel":
			if not _let_go() and hud:
				hud.windows.toggle("menu")
			return true
		"selection.cancel":
			return _let_go()
		"camera.reset":
			camera.reset()
			return true
		"camera.birdseye":
			camera.toggle_birdseye()
			return true
		"camera.follow":
			camera.follow(selection.first())
			return true
		"camera.scroll_faster", "camera.scroll_slower":
			_change_speed("scroll_speed", name.ends_with("faster"))
			return true
		"camera.turn_faster", "camera.turn_slower":
			_change_speed("turn_speed", name.ends_with("faster"))
			return true
		"camera.zoom_faster", "camera.zoom_slower":
			_change_speed("zoom_speed", name.ends_with("faster"))
			return true
		"guarding", "guarded":
			_show_guards()
			return true
		"camera.rally":
			look_at_rally()
			return true
		"patrol", "guard", "repair", "call_to_arms":
			if ids.is_empty():
				return false
			choose_order(name)
			return true
		"auto_queue":
			toggle_auto_queue(ids)
			return true
		"auto_queue.on", "auto_queue.off":
			if repeats(ids) != (name == "auto_queue.on"):
				toggle_auto_queue(ids)
			return true
		"explore":
			assist.toggle_exploring(ids)
			return true
		"select_all_military":
			_select(_of_classes("Unit", "military"))
			return true
		"select_buildings":
			_select(game.own("Barracks Stable Archery Range Fortress CivCentre", false))
			return true
		"turn.right", "turn.left":
			if not placement.active():
				return false
			placement.turn(1.0 if name == "turn.right" else -1.0)
			return true
		"stop":
			orders.stop(ids)
			return true
		"back_to_work":
			orders.back_to_work(ids)
			return true
		"unload":
			# The same key may stand for all three.
			orders.unload(ids)
			return false
		"unload_turrets":
			orders.unload_turrets(ids)
			return false
		"leave_turret":
			orders.leave_turret(ids)
			return false
		"kill":
			ask_to_delete()
			return true
		"flare":
			return false
		"flare.start":
			if replaying:
				return false
			mouse = Mouse.IDLE if mouse == Mouse.FLARE else Mouse.FLARE
			return true
		"selection.idle_worker":
			find_idle(WORKERS)
			return true
		"selection.idle_builder":
			find_idle("Builder")
			return true
		"selection.idle_warrior":
			find_idle("Melee Ranged")
			return true
		"selection.idle_unit":
			find_idle("Unit")
			return true
		"formation.toggle":
			orders.toggle_default_formation()
			return true
		"pause":
			pause(not paused_here())
			return true
	return false


## End what was begun last: placing a building, choosing a target, the selection.
func _let_go() -> bool:
	if placement.active():
		placement.cancel()
	elif orders.chosen != "" or mouse == Mouse.FLARE:
		orders.chosen = ""
		mouse = Mouse.IDLE
	elif not selection.ids.is_empty():
		selection.clear()
	else:
		return false
	return true


## Train without end: as in the original, or as many as there is money and room for.
func toggle_auto_queue(ids: PackedInt32Array) -> void:
	if repeats(ids):
		orders.send({"AutoQueue": {"ids": ids, "on": false}})
		if assist.trains(ids):
			assist.toggle_training(ids)
	elif Settings.on("smart_training"):
		assist.toggle_training(ids)
	else:
		orders.send({"AutoQueue": {"ids": ids, "on": true}})


func repeats(ids: PackedInt32Array) -> bool:
	for id in ids:
		if facts(id).get("repeats", false):
			return true
	return assist.trains(ids)


## The camera keys for more or less speed; the options show the same values.
func _change_speed(what: String, faster: bool) -> void:
	Settings.put(what, clampf(Settings.number(what) * (1.05 if faster else 1.0 / 1.05), 0.3, 3.0))
	hud.log.say("%s: %d %%" % [Texts.of("options." + what), roundi(Settings.number(what) * 100)], null, "small")


var _last_idle := 0
var _last_idle_classes := ""


## Select the next own unit of these classes that has nothing to do, or all of them. The classes are gone through one after the other.
func find_idle(classes: String) -> void:
	if classes != _last_idle_classes:
		_last_idle_classes = classes
		_last_idle = 0
	var idle: PackedInt32Array = []
	for sort in classes.split(" "):
		for id: int in game.own(sort, true):
			if not id in idle and (not Hotkeys.pressed("selection.add") or not selection.has(id)):
				idle.append(id)
	if idle.is_empty():
		sound("no_idle_unit")
		_last_idle = 0
		return
	if Hotkeys.pressed("selection.offscreen"):
		_select(idle)
		return
	_last_idle = _after_last(idle, classes.split(" "))
	_select([_last_idle])
	look_at_object(_last_idle)


## The one that follows the last one. That one has work by now, but its sort and number still tell where it stood in the list.
func _after_last(idle: PackedInt32Array, sorts: PackedStringArray) -> int:
	var at := idle.find(_last_idle)
	if at >= 0:
		return idle[(at + 1) % idle.size()]
	var place := func(id: int) -> int:
		var own := kind_classes(facts(id).get("kind", ""))
		for i in sorts.size():
			if sorts[i] in own:
				return i
		return 0
	if _last_idle > 0 and not facts(_last_idle).is_empty():
		var last: int = place.call(_last_idle)
		for id in idle:
			var sort: int = place.call(id)
			if sort > last or sort == last and id > _last_idle:
				return id
	return idle[0]


func find_all_idle() -> void:
	_select(game.own(WORKERS, true))


func _of_classes(classes: String, filter: String) -> PackedInt32Array:
	var found: PackedInt32Array = []
	for id: int in game.own(classes, false):
		if _passes(id, filter) and not facts(id).get("place", Vector3.ZERO) == Vector3.ZERO:
			found.append(id)
	return found


func look_at_rally() -> void:
	for id in selection.ids:
		var rally: Array = facts(id).get("rally", [])
		if not rally.is_empty():
			camera.follow(0)
			camera.go_to(rally[-1].place.x, rally[-1].place.z)
			return


func look_at_object(id: int) -> void:
	var place: Vector3 = facts(id).get("place", stage.place_of(id))
	if place != Vector3.ZERO:
		if camera.followed() != id:
			camera.follow(0)
		camera.go_to(place.x, place.z)


func ask_to_delete() -> void:
	var ids: PackedInt32Array = []
	for id in selection.ids:
		if not facts(id).get("undeletable", true) and facts(id).get("controls", false):
			ids.append(id)
	if ids.is_empty():
		return
	if hud == null or Hotkeys.pressed("no_confirmation") or not Settings.on("confirm_delete"):
		orders.delete(ids)
	else:
		hud.confirm(tr("delete.question"), func() -> void: orders.delete(ids))
