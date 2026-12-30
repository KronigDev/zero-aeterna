class_name ChatLog
extends Control
## Messages about the match and what players say. They fade after a while and stay in the history of the chat window.

const STAYS := 24.0
const MOST := 12
## So many lines the chat window can still show later.
const REMEMBERED := 1000
## An alarm stands for everything that happens so close to it, and that long after the last blow close by.
const SAME_FIGHT := 160.0
const SAME_PLACE := 80.0
const QUIET := 60.0

signal added(entry: Dictionary)

var history: Array[Dictionary] = []
## With whom the last private words were exchanged.
var last_partner := -1

var _hud: Hud
var _column := VBoxContainer.new()
var _last_attack := {}
## Fights that the player has already heard of.
var _fights: Array[Dictionary] = []


func _init(hud: Hud) -> void:
	_hud = hud
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_column.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_column.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_column.offset_left = 12
	_column.offset_right = 640
	lift(Hud.BOTTOM + 70)
	_column.add_theme_constant_override("separation", 1)
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_column)


func clear() -> void:
	history.clear()
	for line in _column.get_children():
		line.queue_free()


## Add a line. `place` lets a click move the camera there. `player` and `to` tell who has said it to whom.
func say(text: String, place: Variant = null, sort := "news", player := -1, to := 0) -> void:
	var entry := {"text": text, "sort": sort, "player": player, "to": to, "clock": Time.get_time_string_from_system().left(5)}
	history.append(entry)
	if history.size() > REMEMBERED + 200:
		history = history.slice(-REMEMBERED)
	added.emit(entry)
	var time := Describe.faint("[lb]%s[rb] " % entry.clock) if Settings.on("chat_times") else ""
	var line := Look.rich("[outline_size=6][outline_color=#000000b8]%s[/outline_color][/outline_size]" % (time + text), 17)
	line.custom_minimum_size.x = 620
	if place != null:
		line.mouse_filter = Control.MOUSE_FILTER_STOP
		line.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		line.gui_input.connect(func(event: InputEvent) -> void:
			if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
				line.accept_event()
				_hud.session.camera.follow(0)
				_hud.session.camera.go_to(place.x, place.z))
	_column.add_child(line)
	while _column.get_child_count() > MOST:
		var oldest := _column.get_child(0)
		_column.remove_child(oldest)
		oldest.queue_free()
	var tween := line.create_tween()
	line.modulate.a = 0.0
	tween.tween_property(line, "modulate:a", 1.0, 0.18)
	tween.tween_interval(STAYS)
	tween.tween_property(line, "modulate:a", 0.0, 1.2)
	tween.tween_callback(line.queue_free)


func look_at_last_attack() -> void:
	if _last_attack.is_empty():
		return
	var id: int = _last_attack.id
	if _hud.session.stage.place_of(id) != Vector3.ZERO:
		_hud.session.look_at_object(id)
	else:
		_hud.session.camera.go_to(_last_attack.place.x, _last_attack.place.z)


func _amounts(amounts: PackedFloat32Array) -> String:
	var parts: PackedStringArray = []
	for i in amounts.size():
		if amounts[i] > 0.0:
			parts.append("%s %d" % [Pictures.tag(Describe.RESOURCES[i], 20), int(amounts[i])])
	return "  ".join(parts)


func hear(news: Array) -> void:
	var session: Session = _hud.session
	var viewer: int = session.game.viewer()
	for item: Dictionary in news:
		match item.what:
			"message":
				if (item.player == viewer or item.player == 0) and item.amount >= 0:
					say(Describe._tint(Texts.of(item.text), Look.WARN))
			"told":
				if item.player == viewer or item.player == 0:
					say(Describe._tint(Texts.of(item.text).replace("%(remainingTreasures)s", str(int(item.amount))), Look.WARN))
			"attacked":
				if item.player == viewer:
					_on_attack(item)
			"phase_started", "phase_aborted":
				if Settings.value("notify_phase") == "all" and _shares_news_with(item.player, viewer):
					say(Texts.of("news." + item.what) % [_hud.player_tag(item.player), Texts.of("phase." + _phase(item.text))])
			"researched":
				if (item.text as String).begins_with("phase_"):
					if Settings.value("notify_phase") == "none" or not _shares_news_with(item.player, viewer):
						pass
					elif item.player == viewer and not session.watching:
						say(Describe.good(Texts.of("news.phase.own") % Texts.of("phase." + _phase(item.text))))
					else:
						say(Texts.of("news.phase") % [_hud.player_tag(item.player), Texts.of("phase." + _phase(item.text))])
				elif item.player == viewer and Settings.on("notify_research"):
					say(Texts.of("news.researched") % Texts.of(session.game.technology(item.text, item.player, 0).get("generic", item.text)), null, "small")
			"tribute":
				if item.player == viewer:
					say(Texts.of("news.tribute.sent") % [_hud.player_tag(item.to), _amounts(item.amounts)])
				elif item.to == viewer:
					say(Texts.of("news.tribute.got") % [_hud.player_tag(item.player), _amounts(item.amounts)])
				elif Settings.on("notify_tribute") and (session.watching or session.me().team_locked and session.me().stances[item.player] > 0 and session.me().stances[item.to] > 0):
					say(Texts.of("news.tribute") % [_hud.player_tag(item.player), _hud.player_tag(item.to), _amounts(item.amounts)])
			"diplomacy":
				_on_diplomacy(item, viewer)
			"bartered":
				if session.watching and Settings.on("notify_barter"):
					say(Texts.of("news.bartered") % [_hud.player_tag(item.player), _amounts(item.get("amounts", PackedFloat32Array()))], null, "small")
			"defeated":
				say(Texts.of("news.defeated.own") if item.player == viewer else _verdict(item))
			"won":
				for player: int in range(1, session.game.player_count()):
					if int(item.other) & (1 << player):
						say(Describe.good(Texts.of("news.won.own")) if player == viewer else _praise(item, player))
			"captured":
				if item.player == viewer:
					say(Describe.bad(Texts.of("news.lost_to") % [_title_of(item.id), _hud.player_tag(item.to)]), item.get("place"))
				elif item.to == viewer:
					say(Describe.good(Texts.of("news.captured") % _title_of(item.id)), item.get("place"))
			"said":
				_on_said(item)
			"spied":
				_hud.windows.close()
				session.look_at_object(item.id)


## Somebody has won, and how.
func _praise(item: Dictionary, player: int) -> String:
	var tag := _hud.player_tag(player)
	var key := "%%(lastPlayer)s has won (%s)." % item.text
	return Texts.of("news.won") % tag if Texts.of(key) == key and Texts.german() else Texts.fill(Texts.of(key), {"lastPlayer": tag})


## Somebody has lost, and why.
func _verdict(item: Dictionary) -> String:
	var tag := _hud.player_tag(item.player)
	if item.text == "has resigned":
		return Texts.fill(Texts.of("%(player)s has resigned."), {"player": tag})
	var key := "reason." + str(item.text)
	if Texts.of(key) == key:
		return Texts.of("news.defeated") % tag
	var who := "lastPlayer" if item.text in ["wonder victory", "Capture the Relic", "last player alive"] else "player"
	return Texts.fill(Texts.of("%%(%s)s has been defeated (%s)." % [who, item.text]), {who: tag})


## A computer player has written something. Names of players and resources stand in the text like %(name)s.
func _on_said(item: Dictionary) -> void:
	var said: Dictionary = JSON.parse_string(item.text)
	var text := Texts.of(said.text)
	for name: String in said.parameters:
		var what: Variant = said.parameters[name]
		var word := str(what)
		if what is Dictionary:
			word = _hud.player_tag(int(what.player)) if what.has("player") else Texts.of("resource." + what.resource)
		elif what is float:
			word = str(int(what))
		text = text.replace("%%(%s)s" % name, word)
	var to: String = {255: "", 254: " " + Describe.faint(Texts.of("chat.to_allies"))}.get(int(item.to), " " + Describe.faint(Texts.of("chat.to_you")))
	say("%s%s: %s" % [_hud.player_tag(item.player), to, text], null, "chat", item.player)


func _phase(name: String) -> String:
	for phase: String in ["phase_village", "phase_town", "phase_city"]:
		if name.begins_with(phase):
			return phase
	return "phase_village"


func _title_of(id: int) -> String:
	var facts: Dictionary = _hud.session.facts(id)
	return "[b]%s[/b]" % Describe.names(facts)[0] if not facts.is_empty() else "?"


func _on_attack(item: Dictionary) -> void:
	# Whoever slaughters their own animals needs no warning.
	if item.to == item.player or not item.has("place"):
		return
	var animal: bool = "Domestic" in _hud.session.kind_classes(_hud.session.stage.glance(item.id).get("kind", ""))
	if not _is_new_fight(item.place, animal):
		return
	_last_attack = {"id": item.id, "place": item.place}
	if _hud.session.follow_orders:
		_hud.session.camera.follow(item.id)
		_hud.session.selection.show([item.id])
	if not Settings.on("notify_attack"):
		return
	say(Describe.bad(Texts.of("news.attack.animals" if animal else "news.attack") % _hud.player_tag(item.to)) + "  " + Describe.key_text("camera.attack"), item.place)
	_hud.session.sound("attacked_gaia" if item.to == 0 else "attacked")


## One alarm per fight, not one per blow. Only when people are hit after animals it is worth another one.
func _is_new_fight(place: Vector3, animal: bool) -> bool:
	var now: float = _hud.session.game.seconds()
	_fights = _fights.filter(func(f: Dictionary) -> bool: return absf(now - f.time) < QUIET)
	for fight in _fights:
		var distance := Vector2(place.x - fight.place.x, place.z - fight.place.z).length()
		if distance >= SAME_FIGHT:
			continue
		var is_worse: bool = fight.animal and not animal
		# The fight moves on with the blows that fall close to it.
		if is_worse or animal == fight.animal and distance < SAME_PLACE:
			fight.merge({"place": place, "time": now, "animal": animal}, true)
		return is_worse
	_fights.append({"place": place, "time": now, "animal": animal})
	return true


func _on_diplomacy(item: Dictionary, viewer: int) -> void:
	var stance := "ally" if item.amount > 0 else "enemy" if item.amount < 0 else "neutral"
	if item.player == viewer:
		say(Texts.of("news.diplomacy.own." + stance) % _hud.player_tag(item.to))
	elif item.to == viewer:
		say(Texts.of("news.diplomacy.to." + stance) % _hud.player_tag(item.player))
	elif _hud.session.watching:
		say(Texts.of("news.diplomacy." + stance) % [_hud.player_tag(item.player), _hud.player_tag(item.to)])


## Those who watch hear about everybody, everybody else about themselves and their allies.
func _shares_news_with(player: int, viewer: int) -> bool:
	return _hud.session.watching or player == viewer or viewer > 0 and _hud.session.me().stances[player] > 0


## The messages begin this high above the lower edge.
func lift(height: float) -> void:
	_column.offset_bottom = -height
	_column.offset_top = -height
