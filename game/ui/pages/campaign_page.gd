class_name CampaignPage
extends Page
## The levels of a campaign and how far the player has come.

var _run: Dictionary
var _campaign: Dictionary
var _names: Array = []
var _list := VBoxContainer.new()
var _title := Look.title("", 22)
var _facts := Look.rich("", 17)
var _preview := TextureRect.new()
var _start: Button
var _marked := ""


func _init(for_windows: Windows, run: Dictionary) -> void:
	_run = run
	_campaign = Campaigns.all()[run.campaign]
	super(for_windows, Texts.of(_campaign.Name), Vector2(1080, 0))
	var levels: Dictionary = _campaign.Levels
	_names = levels.keys().filter(func(l: String) -> bool: return _campaign.get("ShowUnavailable", false) or Campaigns.is_open(run, levels[l]))
	var order: Array = _campaign.get("Order", [])
	_names.sort_custom(func(a: String, b: String) -> bool: return order.find(a) < order.find(b))
	_list.custom_minimum_size.x = 500
	_list.add_theme_constant_override("separation", 4)
	_preview.custom_minimum_size = Vector2(500, 281)
	_preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_facts.custom_minimum_size = Vector2(500, 170)
	body.add_child(Look.row([Page.scroll(_list, 520), Look.column([_preview, _title, _facts], 10)], 22))
	for name: String in _names:
		var level: Dictionary = levels[name]
		var open := Campaigns.is_open(run, level)
		var done: bool = name in run.completed
		var button := Look.button(_level_name(level), func() -> void:
			if _marked == name:
				_go()
			else:
				_mark(name), "check" if done else "play" if open else "locked")
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.custom_minimum_size.y = 46
		button.toggle_mode = true
		button.modulate.a = 1.0 if open else 0.6
		button.tooltip_text = Texts.of("campaign.completed" if done else "campaign.available" if open else "campaign.locked")
		button.set_meta("level", name)
		_list.add_child(button)
	var load_button := Look.button(Texts.of("menu.load"), func() -> void: windows.open_above("load", SavesPage.new(windows, false, run.file), Campaigns.show_run.bind(windows, run.file)), "load")
	_start = Look.button(Texts.of("setup.start"), _go, "play")
	_start.custom_minimum_size.x = 200
	body.add_child(Look.row([Look.space(), load_button, _start], 12))
	var next: Array = _names.filter(func(l: String) -> bool: return l not in run.completed and Campaigns.is_open(run, levels[l]))
	_mark(next[0] if not next.is_empty() else _names[0] if not _names.is_empty() else "")


static func _level_name(level: Dictionary) -> String:
	return Texts.of(level.Name) if level.has("Name") else Maps.name_of(level.Map)


func _mark(name: String) -> void:
	_marked = name
	for child in _list.get_children():
		(child as Button).set_pressed_no_signal(child.get_meta("level") == name)
	_start.disabled = name == "" or not Campaigns.is_open(_run, _campaign.Levels[name])
	if name == "":
		return
	var level: Dictionary = _campaign.Levels[name]
	_title.text = _level_name(level)
	_facts.text = Texts.of(level.Description) if level.has("Description") else Maps.about(level.Map)
	_preview.texture = Maps.preview(level.Map)


func _go() -> void:
	if _start.disabled:
		return
	var level: Dictionary = _campaign.Levels[_marked]
	var campaign := {"run": _run.file, "level": _marked}
	if level.get("UseGameSetup", false):
		Main.app.set_up(level.Map, "", campaign)
	else:
		Main.app.start_map(level.Map, {"CheatsEnabled": true}, campaign)
