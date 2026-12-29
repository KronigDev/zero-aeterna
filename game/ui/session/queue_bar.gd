class_name QueueBar
extends Control
## What the selected buildings are working on, above the right panel. A click takes an order back.

const MOST := 16
const SIDE := 42.0

var _hud: Hud
var _back := PanelContainer.new()
var _row := HBoxContainer.new()
var _slots: Array[Slot] = []
var _times: Array[Label] = []
var _items: Array[Dictionary] = []
var _player := -1


func _init(hud: Hud) -> void:
	_hud = hud
	set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_back.add_theme_stylebox_override("panel", Look.frame("panel", 16, 9.0))
	_back.mouse_filter = Control.MOUSE_FILTER_STOP
	_back.visible = false
	add_child(_back)
	_row.add_theme_constant_override("separation", 2)
	_back.add_child(_row)
	for i in MOST:
		var slot := Slot.new(SIDE)
		slot.pressed.connect(_take_back.bind(i))
		slot.pressed_right.connect(_look_up.bind(i))
		Tips.attach(slot, _explain.bind(i))
		var time := Look.label("", 13, Look.CREAM, Look.bold)
		time.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var column := Look.column([slot, time], -1)
		column.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_row.add_child(column)
		_slots.append(slot)
		_times.append(time)


func refresh(ids: PackedInt32Array) -> void:
	_items.clear()
	_player = _hud.session.master_of(ids)
	if _hud.session.sees_work_of(ids):
		_collect(ids)
	_back.visible = not _items.is_empty()
	if not _back.visible:
		return
	var game: Node = _hud.session.game
	var colour := _hud.colour_of(_player)
	var mine: bool = _hud.session.controls(ids)
	for i in MOST:
		var slot := _slots[i]
		var holder: Control = slot.get_parent()
		holder.visible = i < _items.size()
		if not holder.visible:
			continue
		var item := _items[i]
		slot.crossed = false
		slot.count = ""
		slot.badge = null
		slot.usable = mine and not item.has("ghost")
		if item.has("change"):
			slot.show_portrait(game.kind(item.change.kind, _player).get("actor", ""), colour, Slot.State.NORMAL, item.change.progress)
			_times[i].text = Texts.clock(item.change.left)
			continue
		var batch: Dictionary = item.batch
		var ghost: bool = item.has("ghost")
		var done: float = 1.0 - batch.left / maxf(batch.total, 0.001) if batch.started and not ghost else 0.0
		var state := Slot.State.LOCKED if ghost or batch.paused else Slot.State.NORMAL
		if batch.has("technology"):
			slot.show_picture(Pictures.technology(batch.icon), state, done)
		else:
			slot.show_portrait(game.kind(batch.kind, _player).get("actor", ""), colour, Slot.State.POOR if batch.blocked and not ghost else state, done)
			slot.count = str(batch.count) if batch.count > 1 else ""
		if ghost:
			slot.badge = Pictures.sign_of("auto_queue")
		elif batch.paused:
			slot.badge = Pictures.sign_of("pause")
		_times[i].text = "·" if ghost else "!" if batch.get("blocked", false) else Texts.clock(batch.left) if batch.started else "·"
		_times[i].add_theme_color_override("font_color", Look.BAD if batch.get("blocked", false) else Look.CREAM)
	_back.reset_size()
	var panel: Control = _hud.choices.get_parent()
	var area := panel.get_global_rect()
	_back.global_position = Vector2(area.position.x, area.position.y - _back.size.y + 3)


## First whatever every building does now, then what they do next, and so on. Behind it what repeats by itself.
func _collect(ids: PackedInt32Array) -> void:
	var queues := []
	for id in ids:
		var facts := _hud.session.facts(id)
		queues.append({"id": id, "queue": facts.get("queue", []), "repeats": facts.get("repeats", false)})
		var change: Dictionary = facts.get("rebuilding", {})
		if not change.is_empty() and not facts.has("pack"):
			_items.append({"id": id, "change": change})
	var repeated: Array[Dictionary] = []
	var place := 0
	var found := true
	while found and _items.size() < MOST:
		found = false
		for one: Dictionary in queues:
			if place < one.queue.size():
				found = true
				var item := {"id": one.id, "batch": one.queue[place]}
				_items.append(item)
				if one.repeats and not item.batch.has("technology"):
					repeated.append(item.merged({"ghost": true}))
		place += 1
	for i in MOST - _items.size() if not repeated.is_empty() else 0:
		_items.append(repeated[i % repeated.size()])


func _look_up(at: int) -> void:
	if at >= _items.size():
		return
	var item := _items[at]
	var civ: String = _hud.session.game.player(maxi(_player, 0)).civ
	if item.has("change"):
		_hud.windows.show_kind(item.change.kind, civ)
	elif item.batch.has("technology"):
		_hud.windows.show_technology(item.batch.technology, civ)
	else:
		_hud.windows.show_kind(item.batch.kind, civ)


func _take_back(at: int) -> void:
	if at >= _items.size() or not _hud.session.controls([_items[at].id]):
		return
	var item := _items[at]
	if item.has("change"):
		_hud.session.orders.send({"CancelUpgrade": [item.id]})
	else:
		_hud.session.orders.send({"StopProduction": {"id": item.id, "number": item.batch.number}})


func _explain(at: int) -> String:
	if at >= _items.size():
		return ""
	var item := _items[at]
	if item.has("change"):
		return "%s\n%s" % [Describe.command("queue.change"), Texts.of("queue.left") % Texts.clock(item.change.left)]
	var batch: Dictionary = item.batch
	var text := "[b]%s[/b]" % Describe._tint(Texts.of(batch.title), Look.GOLD)
	if batch.get("count", 1) > 1:
		text = "[b]%d×[/b] " % batch.count + text
	if item.has("ghost"):
		return text + "\n" + Texts.of("queue.repeated")
	text += "\n" + Texts.of("queue.left") % Texts.clock(batch.left)
	if batch.paused:
		text += "\n" + Texts.of("queue.paused")
	if batch.get("blocked", false):
		text += "\n" + Describe.bad(Texts.of("population.full"))
		var needed: int = _hud.session.game.kind(batch.kind, _player).get("population", 0) * batch.count
		var owner: Dictionary = _hud.session.game.player(maxi(_player, 0))
		text += "\n" + Describe.bad(Texts.of("queue.room") % maxi(needed - (owner.limit - owner.population), 1))
	return text + "\n" + Describe.faint(Texts.of("queue.cancel"))
