class_name Choices
extends Control
## The big panel at the right: whatever the selection can train, build, research or turn into.

const COLUMNS := 10
const ROWS := 4
const STEP := Hud.SLOT + 2.0

var _hud: Hud
var _slots: Array[Slot] = []
var _items: Array = []       # one dictionary per slot, or null
var _pairs := Control.new()
var _bundle := {}            # units that are ordered as soon as the key for bundles is let go
var _step := 0.0             # how many one click adds; the wheel changes it until the options are changed
var _usual_step := 0
var _ids: PackedInt32Array = []
var _player := -1            # whose prices and requirements count
var _mine := false           # whether the buttons may be used
var _was_batch := false


func _init(hud: Hud) -> void:
	_hud = hud
	custom_minimum_size = Vector2(COLUMNS * STEP - 2, ROWS * STEP - 2)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_pairs.set_anchors_preset(Control.PRESET_FULL_RECT)
	_pairs.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pairs.draw.connect(_draw_pairs)
	add_child(_pairs)
	for i in COLUMNS * ROWS:
		var slot := Slot.new(Hud.SLOT)
		slot.position = Vector2(i % COLUMNS, i / COLUMNS) * STEP
		slot.visible = false
		slot.pressed.connect(_press.bind(i))
		slot.pressed_right.connect(_look_up.bind(i))
		slot.wheeled.connect(_wheel)
		slot.mouse_entered.connect(_cross_other.bind(i, true))
		slot.mouse_exited.connect(_cross_other.bind(i, false))
		Tips.attach(slot, _explain.bind(i))
		add_child(slot)
		_slots.append(slot)
		_items.append(null)


func _process(_delta: float) -> void:
	var batch := Hotkeys.pressed("batch")
	if batch != _was_batch:
		_was_batch = batch
		flush()
		# The numbers on the buttons tell what a click would do now.
		refresh(_ids)
		Tips.refresh()


func refresh(ids: PackedInt32Array) -> void:
	_ids = ids
	_items.fill(null)
	_player = _hud.session.master_of(ids)
	_mine = _hud.session.controls(ids)
	if _hud.session.sees_work_of(ids):
		_collect(ids)
	for i in _slots.size():
		_show(_slots[i], _items[i])
	_pairs.queue_redraw()


func _collect(ids: PackedInt32Array) -> void:
	var session: Session = _hud.session
	var first: Array[Dictionary] = []
	var trained: Array[String] = []
	var built: Array[String] = []
	var offers := {}
	var gates := {"open": false, "locked": false}
	var packs := {}
	var upgrades := {}
	var upgrading: PackedInt32Array = []
	var kinds := {}
	for id in ids:
		var facts := session.facts(id)
		if facts.is_empty():
			continue
		if facts.has("gate"):
			gates["locked" if facts.gate.locked else "open"] = true
		if facts.has("pack"):
			packs["running" if facts.pack.running else "packed" if facts.pack.packed else "unpacked"] = true
		elif facts.has("rebuilding"):
			upgrading.append(id)
		if not facts.has("rebuilding"):
			for upgrade: Dictionary in facts.get("upgrades", []):
				var known: Dictionary = upgrades.get_or_add(upgrade.kind, {"what": "upgrade", "facts": upgrade, "ids": PackedInt32Array()})
				known.ids.append(id)
		if facts.has("site"):
			continue
		for kind: String in facts.get("trains", PackedStringArray()):
			if not kind in trained:
				trained.append(kind)
		for kind: String in facts.get("builds", PackedStringArray()):
			if not kind in built:
				built.append(kind)
		# Equal buildings offer the same; the first one that is free does it.
		var queue: int = facts.get("queue", []).size()
		var research: Array = facts.get("research", [])
		if not kinds.has(facts.kind) or queue < kinds[facts.kind].queue:
			kinds[facts.kind] = {"queue": queue, "id": id, "research": research}
	if gates.open:
		first.append({"what": "gate", "lock": true})
	if gates.locked:
		first.append({"what": "gate", "lock": false})
	for state: String in ["unpacked", "packed", "running"]:
		if packs.has(state):
			first.append({"what": "pack", "state": state})
	for kind: String in upgrades:
		first.append(upgrades[kind])
	if not upgrading.is_empty():
		first.append({"what": "stop_upgrade", "ids": upgrading})
	for kind in trained:
		first.append({"what": "train", "kind": kind, "key": first.size(), "busy": upgrading.size() == ids.size()})
	for kind in built:
		first.append({"what": "build", "kind": kind})
	var techs: Array = []
	for kind: String in kinds:
		for offer: PackedStringArray in kinds[kind].research:
			if offer.is_empty():
				continue
			var key := "/".join(offer)
			if not offers.has(key):
				offers[key] = true
				techs.append({"offer": offer, "id": kinds[kind].id})
	for i in mini(first.size(), _items.size()):
		_items[i] = first[i]
	_place_research(techs, ceili(first.size() / float(COLUMNS)))


## Technologies fill the panel from below; two that exclude each other stand one above the other.
func _place_research(techs: Array, used: int) -> void:
	var row := ROWS - 1
	var column := 0
	while not techs.is_empty() and row >= used:
		var line := techs.slice(0, COLUMNS)
		techs = techs.slice(COLUMNS)
		var tall := false
		for tech: Dictionary in line:
			tall = tall or tech.offer.size() > 1
		column = 0
		for tech: Dictionary in line:
			var single := {"what": "research", "name": tech.offer[-1], "id": tech.id}
			_items[row * COLUMNS + column] = single
			if tech.offer.size() > 1 and row > 0:
				single.pair = true
				_items[(row - 1) * COLUMNS + column] = {"what": "research", "name": tech.offer[0], "id": tech.id}
			column += 1
		row -= 2 if tall else 1


func _draw_pairs() -> void:
	for i in _items.size():
		if _items[i] is Dictionary and _items[i].get("pair", false):
			var middle := _slots[i].position + Vector2(Hud.SLOT / 2, -1)
			_pairs.draw_line(middle - Vector2(0, 8), middle + Vector2(0, 8), Look.GOLD, 6)


## Of two technologies that exclude each other the one that would be lost is crossed out.
func _cross_other(at: int, on: bool) -> void:
	if _items[at] is not Dictionary or _items[at].what != "research":
		return
	var other := at - COLUMNS if _items[at].get("pair", false) else at + COLUMNS
	if other >= 0 and other < _items.size() and _items[other] is Dictionary and _items[other].what == "research" and (_items[at].get("pair", false) or _items[other].get("pair", false)):
		_slots[other].crossed = on


func _money() -> PackedFloat32Array:
	return _hud.session.game.player(maxi(_player, 0)).resources


func _affordable(cost: PackedFloat32Array) -> bool:
	var money := _money()
	for i in cost.size():
		if cost[i] > money[i]:
			return false
	return true


## How many more of these are allowed.
static func _room(facts: Dictionary) -> int:
	var room := 1 << 20
	for name: String in ["limit", "match_limit"]:
		var limit: Dictionary = facts.get(name, {})
		if not limit.is_empty():
			room = mini(room, maxi(limit.most - limit.have, 0))
	return room


func _show(slot: Slot, item: Variant) -> void:
	slot.visible = item is Dictionary
	if item == null:
		return
	var game: Node = _hud.session.game
	var player := _player
	var colour := _hud.colour_of(player)
	slot.count = ""
	slot.key = ""
	slot.badge = null
	slot.chosen = false
	slot.crossed = false
	slot.usable = true
	match item.what:
		"train", "build":
			var facts: Dictionary = game.kind(item.kind, player)
			item.facts = facts
			var cost: PackedFloat32Array = facts.get("cost", PackedFloat32Array())
			var locked: bool = not facts.get("met", false) or _room(facts) == 0 or item.get("busy", false)
			if item.what == "train":
				item.plan = _plan(item.kind, facts)
				cost = _times(cost, item.plan.all)
			item.poor = not _affordable(cost)
			slot.show_portrait(facts.get("actor", ""), colour, Slot.State.LOCKED if locked else Slot.State.POOR if item.poor else Slot.State.NORMAL)
			slot.usable = not locked and _mine
			if item.what == "train":
				if item.plan.all > 1:
					slot.count = str(item.plan.all)
				slot.chosen = _bundle.get("kind", "") == item.kind
				if item.key < 8:
					slot.key = Hotkeys.label("train.%d" % (item.key + 1))
			else:
				slot.chosen = _hud.session.placement.kind == item.kind and _hud.session.placement.active()
				slot.count = str(facts.limit.most - facts.limit.have) if facts.has("limit") and facts.limit.most < 100 and not locked else ""
		"research":
			var facts: Dictionary = game.technology(item.name, player, item.id)
			item.facts = facts
			slot.show_picture(Pictures.technology(facts.icon), Slot.State.LOCKED if not facts.met else Slot.State.NORMAL if _affordable(facts.cost) else Slot.State.POOR)
			slot.usable = facts.met and not facts.running and _mine
			slot.chosen = facts.running
		"upgrade":
			var target: Dictionary = game.kind(item.facts.kind, player)
			item.target = target
			slot.show_portrait(target.get("actor", ""), colour, Slot.State.LOCKED if not item.facts.met else Slot.State.NORMAL if _affordable(item.facts.cost) else Slot.State.POOR)
			slot.badge = Pictures.sign_of("upgrade")
			slot.usable = item.facts.met and _mine
			slot.count = str(item.ids.size()) if item.ids.size() > 1 else ""
		"stop_upgrade":
			slot.show_sign("cancel")
			slot.usable = _mine
		"gate":
			slot.show_sign("locked" if item.lock else "unlocked")
			slot.usable = _mine
		"pack":
			slot.show_sign({"unpacked": "pack", "packed": "unpack", "running": "cancel"}[item.state])
			slot.usable = _mine


func _press(at: int) -> void:
	var item: Variant = _items[at]
	if item == null or not _mine:
		return
	var orders: Orders = _hud.session.orders
	var ids := _hud.session.selection.packed()
	if item.get("poor", false) and not (item.what == "train" and Hotkeys.pressed("selection.remove")):
		_hud.session.sound("denied")
		return
	match item.what:
		"train":
			_train(item.kind, item.facts)
		"build":
			_hud.session.placement.begin(item.kind)
		"research":
			orders.send({"Research": {"id": item.id, "name": item.name, "front": Hotkeys.pressed("front")}})
		"upgrade":
			orders.send({"Upgrade": {"ids": item.ids, "kind": item.facts.kind}})
		"stop_upgrade":
			orders.send({"CancelUpgrade": item.ids})
		"gate":
			orders.send({"LockGate": {"ids": ids, "lock": item.lock}})
		"pack":
			if item.state == "running":
				orders.send({"CancelPack": ids})
			else:
				orders.send({"Pack": {"ids": ids, "pack": item.state == "unpacked", "queued": Hotkeys.pressed("queue"), "front": Hotkeys.pressed("front")}})


## One more, or with the key for bundles so many more as soon as it is let go. Together with the key that takes away it becomes fewer again.
func _train(kind: String, facts: Dictionary) -> void:
	var room := _room(facts)
	if not Hotkeys.pressed("batch") or room < 2:
		var ids := _trainers(kind)
		_send(kind, 1, ids.slice(0, mini(room, ids.size())))
		return
	var fewer := Hotkeys.pressed("selection.remove")
	var goes_on: bool = _bundle.get("kind", "") == kind and _bundle.ids == _trainers(kind)
	if goes_on and fewer:
		_bundle.batches -= 1
		if _bundle.batches <= 0:
			_bundle = {}
	elif not fewer:
		if not goes_on:
			flush()
			_bundle = {"kind": kind, "batches": 0, "ids": _trainers(kind)}
		if room > _bundle.batches * _step_size() * _bundle.ids.size() and _affordable(_times(facts.get("cost", PackedFloat32Array()), (_bundle.batches + 1) * _step_size())):
			_bundle.batches += 1
		if _bundle.batches == 0:
			_bundle = {}
	Tips.refresh()
	refresh(_ids)


## How many a click adds in every building.
func _step_size() -> int:
	var usual := int(Settings.value("batch_size"))
	if usual != _usual_step:
		_usual_step = usual
		_step = usual
	return maxi(roundi(_step), 1)


static func _times(cost: PackedFloat32Array, count: int) -> PackedFloat32Array:
	var sum := cost.duplicate()
	for i in sum.size():
		sum[i] *= count
	return sum


## What a click on this button would lead to: so many buildings train so many each, one more the rest, all together.
func _plan(kind: String, facts: Dictionary) -> Dictionary:
	var buildings := _trainers(kind).size()
	var room := _room(facts)
	var each: int = _bundle.batches * _step_size() if _bundle.get("kind", "") == kind else 0
	if Hotkeys.pressed("batch") and room > each * buildings:
		each += _step_size()
	return _shared(maxi(each, 1), buildings, room)


static func _shared(each: int, buildings: int, room: int) -> Dictionary:
	var rest := 0
	if room < each * buildings:
		buildings = room / each
		rest = room % each
	return {"buildings": buildings, "each": each, "rest": rest, "all": buildings * each + rest}


func flush() -> void:
	if _bundle.is_empty():
		return
	var bundle := _bundle
	_bundle = {}
	var ids: PackedInt32Array = bundle.ids
	var plan := _shared(bundle.batches * _step_size(), ids.size(), _room(_hud.session.game.kind(bundle.kind, _player)))
	_send(bundle.kind, plan.each, ids.slice(0, plan.buildings))
	if plan.rest > 0:
		_send(bundle.kind, plan.rest, ids.slice(plan.buildings, plan.buildings + 1))


func _trainers(kind: String) -> PackedInt32Array:
	var found: PackedInt32Array = []
	for id in _ids:
		var facts := _hud.session.facts(id)
		if kind in facts.get("trains", PackedStringArray()) and not facts.has("site"):
			found.append(id)
	return found


## Every one of these buildings trains so many.
func _send(kind: String, count: int, ids: PackedInt32Array) -> void:
	if not ids.is_empty() and count > 0:
		_hud.session.orders.send({"Train": {"ids": ids, "kind": kind, "count": count, "front": Hotkeys.pressed("front")}})


func _wheel(steps: int) -> void:
	if not Hotkeys.pressed("batch"):
		return
	_step_size()
	_step = clampf(_step + steps / Settings.number("batch_scroll"), 1.0, 200.0)
	refresh(_ids)
	Tips.refresh()


func _look_up(at: int) -> void:
	var item: Variant = _items[at]
	if item == null:
		return
	var civ: String = _hud.session.game.player(maxi(_player, 0)).civ
	match item.what:
		"train", "build":
			_hud.windows.show_kind(item.kind, civ)
		"upgrade":
			_hud.windows.show_kind(item.facts.kind, civ)
		"research":
			_hud.windows.show_technology(item.name, civ)


func _explain(at: int) -> String:
	var item: Variant = _items[at]
	if item == null:
		return ""
	var money := _money()
	match item.what:
		"train":
			var plan: Dictionary = item.plan
			var price: Dictionary = _hud.session.game.training_price(_trainers(item.kind)[0], item.kind, maxi(plan.each if plan.buildings > 0 else plan.rest, 1))
			var text := Describe.kind(item.facts, _times(item.facts.get("cost", PackedFloat32Array()), maxi(plan.all, 1)), price.get("time", 0.0), money, "train.%d" % (item.key + 1) if item.key < 8 else "", maxi(plan.all, 1))
			if item.busy:
				text += "\n" + Describe.bad(Texts.of("train.upgrading"))
			if plan.all > 1:
				var parts: PackedStringArray = []
				if plan.buildings > 0:
					parts.append(str(plan.each) if plan.buildings == 1 else "%d × %d" % [plan.buildings, plan.each])
				if plan.rest > 0:
					parts.append(str(plan.rest))
				text += "\n" + Texts.of("train.together") % " + ".join(parts)
			return text + "\n" + Describe.faint(Texts.of("train.bundle") % [Hotkeys.label("batch"), _step_size()])
		"build":
			var text := Describe.kind(item.facts, item.facts.get("cost", PackedFloat32Array()), item.facts.get("time", 0.0), money)
			return text + "\n" + Describe.faint(Texts.of("look_up.tip"))
		"research":
			return Describe.technology(item.facts, money)
		"upgrade":
			var lines: PackedStringArray = [Describe.heading(item.target)]
			lines.append(Texts.of(item.facts.tooltip) if item.facts.tooltip != "" else Texts.of("upgrade.tip"))
			lines.append(Describe.price(item.facts.cost, money, 0, item.facts.time))
			lines.append(Describe.requirements(item.facts.requirements))
			lines.append(Describe.lacking(item.facts.cost, money))
			return Describe.tidy(lines)
		"gate":
			return Describe.command("gate.lock" if item.lock else "gate.unlock")
		"pack":
			return Describe.command("pack." + item.state)
		"stop_upgrade":
			return Describe.command("upgrade.stop")
	return ""


func on_key(name: String) -> bool:
	if not name.begins_with("train."):
		return false
	var number := name.trim_prefix("train.").to_int() - 1
	for i in _items.size():
		if _items[i] is Dictionary and _items[i].what == "train" and _items[i].key == number:
			if _slots[i].usable:
				_press(i)
			return true
	return false
