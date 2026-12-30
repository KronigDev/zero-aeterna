class_name ReplaysPage
extends Page
## All recordings, with filters like those of the original.

const LENGTHS := [[0, 15], [15, 30], [30, 45], [45, 60], [60, 90], [90, 120], [120, 100000]]

## What the list is sorted by; stays until the game ends.
static var _order := ["date", false]

var _all: Array[Dictionary] = []
var _shown: Array[Dictionary] = []
var _marked: Dictionary = {}
var _list := VBoxContainer.new()
var _facts := Look.rich("", 17)
var _preview := TextureRect.new()
var _people := LineEdit.new()
var _choices := {}
var _play: Button
var _summary: Button
var _remove: Button


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("replays.title"), Vector2(1220, 0))
	_all = Replays.all()
	var filters := HFlowContainer.new()
	filters.add_theme_constant_override("h_separation", 10)
	filters.add_theme_constant_override("v_separation", 8)
	_people.placeholder_text = Texts.of("replays.people")
	_people.custom_minimum_size.x = 160
	_people.clear_button_enabled = true
	_people.text_changed.connect(func(_text: String) -> void: _fill())
	filters.add_child(_people)
	_filter(filters, "month", "replays.any_time", _all.map(func(r: Dictionary) -> String: return _month(r.began)))
	_filter(filters, "map", "replays.any_map", _all.map(func(r: Dictionary) -> String: return Texts.of(r.title)))
	_filter(filters, "size", "replays.any_size", MatchSetup.SIZES.keys().map(func(tiles: int) -> String: return _size_name(tiles)), false)
	_filter(filters, "population", "replays.any_population", _populations().map(_population_name), false)
	_filter(filters, "length", "replays.any_length", range(LENGTHS.size()).map(func(i: int) -> String: return _length_name(i)), false)
	_filter(filters, "kind", "replays.any_kind", [Texts.of("menu.play"), Texts.of("menu.multiplayer"), Texts.of("campaign.title")], false)
	_filter(filters, "condition", "replays.any_condition", MatchWords.conditions().values().map(func(c: Dictionary) -> String: return Texts.of(c.Title)), false)
	_filter(filters, "rated", "replays.any_rating", [Texts.of("replays.rated"), Texts.of("replays.unrated")], false)
	body.add_child(filters)
	body.add_child(sorter([["date", "saves.date"], ["people", "replays.people"], ["map", "saves.map"], ["size", "setup.size"], ["population", "resource.population"], ["length", "replays.length"]], _order[0], _order[1], func(name: String, up: bool) -> void:
		_order = [name, up]
		_fill()))
	_list.add_theme_constant_override("separation", 3)
	_list.custom_minimum_size.x = 730
	_facts.custom_minimum_size = Vector2(420, 250)
	_preview.custom_minimum_size = Vector2(420, 236)
	_preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	body.add_child(Look.row([Page.scroll(_list, 490), Look.column([_preview, _facts], 12)], 20))
	_play = Look.button(Texts.of("replays.play"), func() -> void: Replays.play(_marked), "play")
	_summary = Look.button(Texts.of("menu.summary"), func() -> void: windows.open_above("summary", SummaryPage.new(windows, _marked.outcome), Replays.open.bind(windows)), "summary")
	_remove = Look.button(Texts.of("saves.delete"), _ask_remove, "trash")
	body.add_child(Look.row([Look.space(), _remove, _summary, _play], 12))
	_fill()


func _filter(parent: Control, name: String, all: String, entries: Array, sorts := true) -> void:
	var button := OptionButton.new()
	button.add_item(Texts.of(all))
	var unique := []
	for entry: String in entries:
		if entry not in unique:
			unique.append(entry)
	if sorts:
		unique.sort_custom(func(a: String, b: String) -> bool: return a.naturalnocasecmp_to(b) < 0)
	for entry: String in unique:
		button.add_item(entry)
	button.item_selected.connect(func(_at: int) -> void: _fill())
	button.fit_to_longest_item = false
	button.custom_minimum_size.x = 160
	_choices[name] = button
	parent.add_child(button)


static func _month(unix: float) -> String:
	return Time.get_date_string_from_unix_time(int(unix)).left(7)


static func _settings_of(replay: Dictionary) -> Dictionary:
	if not replay.has("known_settings"):
		var settings: Variant = JSON.parse_string(replay.settings)
		replay.known_settings = settings if settings is Dictionary else {}
	return replay.known_settings


static func _names_of(replay: Dictionary) -> String:
	return ", ".join(PackedStringArray(replay.players.slice(1).map(func(p: Dictionary) -> String: return Texts.of(p.name))))


static func _size_name(tiles: int) -> String:
	return Texts.of("setup.size." + MatchSetup.SIZES[tiles]) if MatchSetup.SIZES.has(tiles) else ""


## All limits that appear in the recordings.
func _populations() -> Array:
	var found := []
	for replay in _all:
		var most := int(_settings_of(replay).get("PopulationCap", 0))
		if most > 0 and most not in found:
			found.append(most)
	found.sort()
	return found


static func _population_name(most: int) -> String:
	return Texts.of("setup.population.unlimited") if most >= 10000 else str(most)


static func _length_name(at: int) -> String:
	var pair: Array = LENGTHS[at]
	return "> %d min" % pair[0] if at == LENGTHS.size() - 1 else "%d – %d min" % pair


func _passes(replay: Dictionary) -> bool:
	var chosen := func(name: String) -> String: return _choices[name].get_item_text(_choices[name].selected) if _choices[name].selected > 0 else ""
	if chosen.call("month") != "" and chosen.call("month") != _month(replay.began) or chosen.call("map") != "" and chosen.call("map") != Texts.of(replay.title):
		return false
	if chosen.call("size") != "" and chosen.call("size") != _size_name(int(_settings_of(replay).get("Size", 0))) or chosen.call("population") != "" and chosen.call("population") != _population_name(int(_settings_of(replay).get("PopulationCap", 0))):
		return false
	var length: int = _choices.length.selected - 1
	if length >= 0 and (replay.length < LENGTHS[length][0] * 60 or replay.length >= LENGTHS[length][1] * 60):
		return false
	match _choices.kind.selected:
		1 when replay.online or not replay.campaign.is_empty():
			return false
		2 when not replay.online:
			return false
		3 when replay.campaign.is_empty():
			return false
	if _choices.rated.selected > 0 and bool(_settings_of(replay).get("RatingEnabled", false)) != (_choices.rated.selected == 1):
		return false
	if _choices.condition.selected > 0:
		if MatchWords.conditions().keys()[_choices.condition.selected - 1] not in _settings_of(replay).get("VictoryConditions", []):
			return false
	for word in _people.text.to_lower().split(" ", false):
		if not replay.players.any(func(p: Dictionary) -> bool: return Texts.of(p.name).to_lower().contains(word)):
			return false
	return true


func _fill() -> void:
	Look.clear(_list)
	_shown = _all.filter(_passes)
	sort_by(_shown, {
		"date": func(r: Dictionary) -> float: return r.began, "people": _names_of, "map": func(r: Dictionary) -> String: return Texts.of(r.title), "length": func(r: Dictionary) -> float: return r.length,
		"size": func(r: Dictionary) -> int: return int(_settings_of(r).get("Size", 0)), "population": func(r: Dictionary) -> int: return int(_settings_of(r).get("PopulationCap", 0)),
	}[_order[0]], _order[1])
	if _shown.is_empty():
		_list.add_child(Look.label(Texts.of("replays.none"), 17, Look.MUTED))
	for replay in _shown:
		var button := Look.button("%s   %s\n%s   %s" % [SavesPage.when(replay.began), Texts.of(replay.title), Texts.clock(replay.length) if replay.length > 0 else "–", _names_of(replay)], func() -> void:
			if _marked == replay:
				Replays.play(replay)
			else:
				_mark(replay))
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		button.toggle_mode = true
		button.set_meta("replay", replay)
		_list.add_child(button)
	_mark(_shown[0] if not _shown.is_empty() else {})


func on_key(name: String) -> bool:
	if name == "saves.delete" and not _marked.is_empty():
		_ask_remove()
		return true
	return false


func _mark(replay: Dictionary) -> void:
	_marked = replay
	for child in _list.get_children():
		if child is Button:
			(child as Button).set_pressed_no_signal(child.get_meta("replay") == replay)
	_play.disabled = replay.is_empty()
	_remove.disabled = replay.is_empty()
	_summary.disabled = replay.is_empty() or not replay.outcome is Dictionary
	_preview.texture = Maps.preview(replay.map) if not replay.is_empty() else null
	if replay.is_empty():
		_facts.text = ""
		return
	var text := "[font_size=21]%s[/font_size]\n%s\n\n" % [Describe._tint(Describe.safe(Texts.of(replay.title)), Look.GOLD), Texts.of("summary.time") % Texts.clock(replay.length)]
	var settings := _settings_of(replay)
	var facts: PackedStringArray = []
	if _size_name(int(settings.get("Size", 0))) != "":
		facts.append("%s: %s" % [Texts.of("setup.size"), _size_name(int(settings.Size))])
	if settings.has("PopulationCap"):
		facts.append("%s: %s" % [Texts.of("resource.population"), _population_name(int(settings.PopulationCap))])
	for condition: String in settings.get("VictoryConditions", []):
		facts.append(Texts.of(MatchWords.condition(condition).get("Title", condition)))
	if settings.get("RatingEnabled", false):
		facts.append(Texts.of("replays.rated"))
	text += Describe.faint(" · ".join(facts)) + "\n\n"
	for number in range(1, replay.players.size()):
		var player: Dictionary = replay.players[number]
		var colour := Color(player.colour)
		text += "[color=#%s]■[/color] %s  %s\n" % [(colour.lightened(0.3) if colour.get_luminance() < 0.2 else colour).to_html(false), ("[b]%s[/b]" if number == int(replay.viewer) else "%s") % Describe.safe(Texts.of(player.name)), Describe.faint(Civs.name_of(player.civ))]
	_facts.text = text


func _ask_remove() -> void:
	var folder: String = _marked.folder
	var remove := func() -> void:
		Replays.remove(folder)
		_all = _all.filter(func(r: Dictionary) -> bool: return r.folder != folder)
		_fill()
	if Hotkeys.pressed("saves.no_confirmation"):
		remove.call()
	else:
		windows.ask(Texts.of("replays.delete.ask"), remove)
