class_name OverviewPage
extends Page
## All own buildings that train or research, what they are working on and which of them have nothing to do.

const CHIPS := 9

var _rows := {}
var _list := VBoxContainer.new()
var _empty := Look.label("", 17, Look.MUTED)


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("overview.title"), Vector2(840, 0))
	_list.add_theme_constant_override("separation", 6)
	body.add_child(Page.scroll(_list, 430))
	_empty.text = Texts.of("overview.empty")
	_list.add_child(_empty)
	var smart := CheckBox.new()
	smart.text = Texts.of("options.smart_training")
	smart.focus_mode = Control.FOCUS_NONE
	smart.button_pressed = Settings.on("smart_training")
	smart.toggled.connect(func(on: bool) -> void: Settings.put("smart_training", on))
	Tips.attach(smart, Texts.of("options.smart_training.tip"))
	var reserve := SpinBox.new()
	reserve.max_value = 5000
	reserve.step = 50
	reserve.value = Settings.number("training_reserve")
	reserve.value_changed.connect(func(value: float) -> void: Settings.put("training_reserve", value))
	var words := Look.label(Texts.of("options.training_reserve"), 17)
	Tips.attach(words, Texts.of("options.training_reserve.tip"))
	body.add_child(Look.row([smart, Look.space(), words, reserve], 14))
	body.add_child(Look.rich(Describe.faint(Texts.of("overview.tip")), 15))


func refresh() -> void:
	var groups := {}
	var order: PackedStringArray = []
	for id: int in session.game.own("Structure", false):
		var facts := session.facts(id)
		if facts.is_empty() or facts.has("site") or facts.get("trains", PackedStringArray()).is_empty() and facts.get("research", []).is_empty():
			continue
		if not groups.has(facts.kind):
			groups[facts.kind] = []
			order.append(facts.kind)
		groups[facts.kind].append(facts)
	_empty.visible = groups.is_empty()
	for kind: String in _rows.keys():
		if not groups.has(kind):
			_rows[kind].box.queue_free()
			_rows.erase(kind)
	# Soldiers come first, buildings that only research last. The order never changes while one looks at it.
	var sorted := Array(order)
	sorted.sort_custom(func(a: String, b: String) -> bool: return _weight(groups[a][0]) > _weight(groups[b][0]) or _weight(groups[a][0]) == _weight(groups[b][0]) and a < b)
	for kind: String in sorted:
		if not _rows.has(kind):
			_rows[kind] = _row(kind)
		_show(_rows[kind], groups[kind])
	for i in sorted.size():
		_list.move_child(_rows[sorted[i]].box, i)


func _weight(facts: Dictionary) -> int:
	if "CivCentre" in facts.classes:
		return 4
	if facts.get("trains", PackedStringArray()).is_empty():
		return 0
	for sort: String in ["Barracks", "Stable", "Range", "ElephantStable", "Arsenal", "Fortress", "Dock"]:
		if sort in facts.classes:
			return 3
	return 1


func _row(kind: String) -> Dictionary:
	var row := {"kind": kind, "ids": PackedInt32Array(), "idle": PackedInt32Array(), "items": [], "chips": []}
	var portrait := Slot.new(52)
	portrait.pressed.connect(func() -> void: _pick(row.ids))
	portrait.pressed_right.connect(func() -> void: _pick(row.idle))
	Tips.attach(portrait, func() -> String: return Texts.of("overview.pick"))
	row.portrait = portrait
	var name := Look.label("", 18, Look.CREAM, Look.bold)
	var idle := Look.label("", 15, Look.MUTED)
	row.name = name
	row.idle_label = idle
	var words := Look.column([name, idle], 0)
	words.custom_minimum_size.x = 215
	words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var chips := Look.row([], 3)
	chips.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for i in CHIPS:
		var chip := Slot.new(42)
		chip.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		chip.pressed.connect(func() -> void:
			if i < row.items.size():
				_pick(PackedInt32Array([row.items[i].id])))
		chip.pressed_right.connect(func() -> void:
			if i < row.items.size():
				session.orders.send({"StopProduction": {"id": row.items[i].id, "number": row.items[i].batch.number}}))
		Tips.attach(chip, func() -> String: return _explain(row.items[i].batch) if i < row.items.size() else "")
		chips.add_child(chip)
		row.chips.append(chip)
	var again := Slot.new(36)
	again.show_sign("auto_queue")
	again.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	again.pressed.connect(func() -> void: session.toggle_auto_queue(row.ids))
	Tips.attach(again, func() -> String: return Describe.command("command.auto_queue"))
	row.again = again
	row.box = Look.row([portrait, words, chips, again], 12)
	_list.add_child(row.box)
	return row


func _show(row: Dictionary, all: Array) -> void:
	row.ids = PackedInt32Array()
	row.idle = PackedInt32Array()
	row.items = []
	var trains := false
	for facts: Dictionary in all:
		row.ids.append(facts.id)
		trains = trains or not facts.get("trains", PackedStringArray()).is_empty()
		if facts.get("queue", []).is_empty():
			row.idle.append(facts.id)
		for batch: Dictionary in facts.get("queue", []):
			row.items.append({"id": facts.id, "batch": batch})
	# What runs comes first, what is done soonest before the rest.
	row.items.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.batch.started and not b.batch.started or a.batch.started == b.batch.started and a.batch.left < b.batch.left)
	var colour := hud.colour_of(session.game.viewer())
	(row.portrait as Slot).show_portrait(all[0].actor, colour)
	(row.portrait as Slot).count = str(all.size()) if all.size() > 1 else ""
	row.name.text = Texts.of(all[0].generic)
	row.idle_label.text = Texts.of("overview.busy") if row.idle.is_empty() else Texts.of("overview.idle") % row.idle.size()
	(row.idle_label as Label).add_theme_color_override("font_color", Look.MUTED if row.idle.is_empty() else Look.GOLD)
	row.again.visible = trains
	row.again.chosen = session.repeats(row.ids)
	for i in CHIPS:
		var chip: Slot = row.chips[i]
		chip.visible = i < row.items.size()
		if not chip.visible:
			continue
		var batch: Dictionary = row.items[i].batch
		var done: float = 1.0 - batch.left / maxf(batch.total, 0.001) if batch.started else 0.0
		if batch.has("technology"):
			chip.show_picture(Pictures.technology(batch.icon), Slot.State.NORMAL, done)
			chip.count = ""
		else:
			chip.show_portrait(session.game.kind(batch.kind, session.game.viewer()).get("actor", ""), colour, Slot.State.POOR if batch.blocked else Slot.State.NORMAL, done)
			chip.count = str(batch.count) if batch.count > 1 else ""


func _explain(batch: Dictionary) -> String:
	return "[b]%s[/b]\n%s\n%s" % [Describe._tint(Texts.of(batch.title), Look.GOLD), Texts.of("queue.left") % Texts.clock(batch.left), Describe.faint(Texts.of("overview.chip"))]


func _pick(ids: PackedInt32Array) -> void:
	if ids.is_empty():
		return
	session.selection.replace(ids)
	session.stage.select(ids)
	if ids.size() == 1:
		session.look_at_object(ids[0])
