class_name CampaignsPage
extends Page
## Choose a campaign to begin, or go on with one that was begun.

var _going_on: bool
var _list := VBoxContainer.new()
var _facts := Look.rich("", 17)
var _name := LineEdit.new()
var _act: Button
var _remove: Button
var _entries: Array = []
var _marked := -1


func _init(for_windows: Windows, going_on: bool) -> void:
	super(for_windows, Texts.of("menu.load_campaign" if going_on else "menu.new_campaign"), Vector2(900, 0))
	_going_on = going_on
	_list.custom_minimum_size.x = 420
	_list.add_theme_constant_override("separation", 4)
	_facts.custom_minimum_size = Vector2(420, 260)
	body.add_child(Look.row([Page.scroll(_list, 380), _facts], 20))
	_act = Look.button(Texts.of("menu.continue_campaign" if going_on else "campaign.begin"), _go, "play")
	_remove = Look.button(Texts.of("saves.delete"), _ask_remove, "trash")
	_remove.visible = going_on
	_name.placeholder_text = Texts.of("campaign.name")
	_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name.visible = not going_on
	_name.text_submitted.connect(func(_text: String) -> void: _go())
	body.add_child(Look.row([_name if not going_on else Look.space(), _remove, _act], 12))
	_fill()


func _fill() -> void:
	Look.clear(_list)
	_entries = Array(Campaigns.runs()) if _going_on else Campaigns.all().keys()
	if _entries.is_empty():
		_list.add_child(Look.label(Texts.of("campaign.no_run" if _going_on else "campaign.none"), 17, Look.MUTED))
	for i in _entries.size():
		var title: String = "%s\n%s" % [_entries[i].name, SavesPage.when(_entries[i].played)] if _going_on else Texts.of(Campaigns.all()[_entries[i]].Name)
		var button := Look.button(title, func() -> void:
			if _marked == i:
				_go()
			else:
				_mark(i))
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.toggle_mode = true
		_list.add_child(button)
	_mark(0 if not _entries.is_empty() else -1)


func _mark(at: int) -> void:
	_marked = at
	for i in _list.get_child_count():
		if _list.get_child(i) is Button:
			(_list.get_child(i) as Button).set_pressed_no_signal(i == at)
	_act.disabled = at < 0
	_remove.disabled = at < 0
	if at < 0:
		_facts.text = ""
		return
	var campaign: Dictionary = Campaigns.all()[_entries[at].campaign if _going_on else _entries[at]]
	var text := "[font_size=21]%s[/font_size]\n\n%s" % [Describe._tint(Texts.of(campaign.Name), Look.GOLD), Texts.of(campaign.get("Description", ""))]
	if _going_on:
		text += "\n\n" + Texts.of("campaign.progress") % [_entries[at].completed.size(), campaign.Levels.size()]
	_facts.text = text


func _go() -> void:
	if _marked < 0:
		return
	var run: Dictionary = _entries[_marked] if _going_on else Campaigns.begin(_entries[_marked], _name.text.strip_edges())
	Campaigns.show_run.call_deferred(windows, run.file)


func _ask_remove() -> void:
	var run: Dictionary = _entries[_marked]
	windows.ask(Texts.of("campaign.delete.ask"), func() -> void:
		Campaigns.remove(run)
		_fill())
