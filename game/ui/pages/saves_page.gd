class_name SavesPage
extends Page
## Stored matches: write one, or go on with one.

signal chosen(head: Dictionary)

var _saving: bool
var _list := VBoxContainer.new()
var _facts := Look.rich("", 17)
var _name := LineEdit.new()
var _act: Button
var _remove: Button
var _heads: Array[Dictionary] = []
var _marked := -1
var _campaign := ""
## Somebody else decides what happens with the match that is chosen.
var only_choose := false


## What the list is sorted by; stays until the game ends.
static var _order := ["date", false]


## `campaign` shows only matches of this run. All others are never shown together with those of a campaign.
func _init(for_windows: Windows, saving: bool, campaign := "") -> void:
	super(for_windows, Texts.of("saves.title.save" if saving else "saves.title.load"), Vector2(980, 0))
	_saving = saving
	_campaign = str(session.campaign.get("run", "")) if campaign == "" and session else campaign
	body.add_child(sorter([["date", "saves.date"], ["name", "saves.sort.name"], ["map", "saves.map"], ["kind", "saves.map_kind"]], _order[0], _order[1], func(name: String, up: bool) -> void:
		_order = [name, up]
		_fill()))
	_list.add_theme_constant_override("separation", 3)
	_list.custom_minimum_size.x = 520
	_facts.custom_minimum_size = Vector2(390, 300)
	body.add_child(Look.row([Page.scroll(_list, 470), _facts], 20))
	_act = Look.button(Texts.of("menu.save" if saving else "menu.load"), _go, "save" if saving else "load")
	_remove = Look.button(Texts.of("saves.delete"), _ask_remove, "trash")
	var row := Look.row([], 12)
	if saving:
		_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_name.max_length = 60
		_name.placeholder_text = Texts.of("saves.name")
		_name.text = "%s – %s" % [Maps.name_of(session.map_id), Texts.clock(session.game.seconds())]
		_name.text_submitted.connect(func(_text: String) -> void: _go())
		_name.text_changed.connect(func(_text: String) -> void: _mark(-1))
		row.add_child(_name)
	else:
		var space := Control.new()
		space.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(space)
	row.add_child(_remove)
	row.add_child(_act)
	body.add_child(row)
	_fill()


func _fill() -> void:
	Look.clear(_list)
	var before: String = _heads[_marked].path if _marked >= 0 and _marked < _heads.size() else ""
	var place := _marked
	_heads = Saves.all().filter(func(h: Dictionary) -> bool: return str(h.get("campaign", {}).get("run", "")) == _campaign)
	match _order[0]:
		"date":
			sort_by(_heads, func(h: Dictionary) -> float: return h.saved, _order[1])
		"name":
			sort_by(_heads, func(h: Dictionary) -> String: return Saves.title_of(h), _order[1])
		"map":
			sort_by(_heads, func(h: Dictionary) -> String: return Texts.of(h.title), _order[1])
		"kind":
			sort_by(_heads, func(h: Dictionary) -> String: return _kind_of(h.map), _order[1])
	if _heads.is_empty():
		_list.add_child(Look.label(Texts.of("saves.none"), 17, Look.MUTED))
	for i in _heads.size():
		var head := _heads[i]
		var button := Look.button("%s\n%s" % [Saves.title_of(head), when(head.saved)], func() -> void:
			if _marked == i and not _saving:
				_go()
			_mark(i))
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		button.toggle_mode = true
		_list.add_child(button)
	# The one that was marked stays marked; after a deletion the next one is.
	var now := _heads.find_custom(func(h: Dictionary) -> bool: return h.path == before)
	if now < 0 and place >= 0:
		now = mini(place, _heads.size() - 1)
	_mark(now if now >= 0 else 0 if not _heads.is_empty() and not _saving else -1)


static func _kind_of(map: String) -> String:
	var kind: String = {"random": "random", "skirmishes": "skirmish", "scenarios": "scenario"}.get(map.get_slice("/", 0), "")
	return Texts.of("setup.kind." + kind) if kind != "" else ""


func on_key(name: String) -> bool:
	if name == "saves.delete" and _marked >= 0:
		_ask_remove()
		return true
	return false


static func when(unix: float) -> String:
	var bias: int = Time.get_time_zone_from_system().bias
	var date := Time.get_datetime_dict_from_unix_time(int(unix) + bias * 60)
	return ("%02d.%02d.%d, %02d:%02d" if Texts.german() else "%02d/%02d/%d, %02d:%02d") % ([date.day, date.month, date.year, date.hour, date.minute] if Texts.german() else [date.month, date.day, date.year, date.hour, date.minute])


func _mark(at: int) -> void:
	_marked = at
	for i in _list.get_child_count():
		if _list.get_child(i) is Button:
			(_list.get_child(i) as Button).set_pressed_no_signal(i == at)
	_remove.disabled = at < 0
	_act.disabled = at < 0 and not _saving
	if at < 0:
		_facts.text = ""
		return
	var head := _heads[at]
	if _saving:
		_name.text = Saves.title_of(head)
	var text := "[font_size=21]%s[/font_size]\n%s\n%s\n\n" % [Describe._tint(Describe.safe(Texts.of(head.title)), Look.GOLD), Describe.faint(_kind_of(head.map)), Texts.of("summary.time") % Texts.clock(head.seconds)]
	for number in range(1, head.players.size()):
		var player: Dictionary = head.players[number]
		var colour := Color(player.colour)
		text += "[color=#%s]■[/color] %s%s  %s\n" % [(colour.lightened(0.3) if colour.get_luminance() < 0.2 else colour).to_html(false), ("[b]%s[/b]" if number == int(head.viewer) else "%s") % Describe.safe(Texts.of(player.name)), " ✝" if player.state == "defeated" else "", Describe.faint(Civs.name_of(player.civ))]
	_facts.text = text


func _go() -> void:
	if not _saving:
		if _marked >= 0:
			if only_choose:
				chosen.emit(_heads[_marked])
			else:
				Main.app.resume(_heads[_marked])
		return
	var name := _name.text.strip_edges()
	if Saves.file_name(name) == "":
		return
	var write := func() -> void:
		var problem := Saves.write(session, name)
		windows.close()
		if problem == "":
			windows.hud.log.say(Texts.of("news.saved"))
		else:
			windows.tell(Texts.of("saves.title.save"), Texts.of(problem))
	if FileAccess.file_exists(Saves.path_of(name)):
		windows.ask(Texts.of("saves.overwrite.ask"), write)
	else:
		write.call()


func _ask_remove() -> void:
	var path: String = _heads[_marked].path
	var remove := func() -> void:
		Saves.remove(path)
		_fill()
	if Hotkeys.pressed("saves.no_confirmation"):
		remove.call()
	else:
		windows.ask(Texts.of("saves.delete.ask"), remove)
