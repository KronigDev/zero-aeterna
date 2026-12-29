class_name Supplement
extends VBoxContainer
## The panel left of the details: stances and formations of soldiers, guests of a building, prices of a market.

const STANCES: PackedStringArray = ["Violent", "Aggressive", "Defensive", "Passive", "Standground"]
const RESOURCES: PackedStringArray = ["food", "wood", "stone", "metal"]

var _hud: Hud
var _title := Look.label("", 15, Look.GOLD, Look.bold)
var _formation_grid := _new_grid(5)
var _stance_grid := _new_grid(5)
var _guests := _new_grid(4)
var _market := VBoxContainer.new()
var _formations: Array[Slot] = []
var _stances: Array[Slot] = []
var _visitors: Array[Slot] = []
var _formation_facts: Array = []
var _guest_groups: Array[Dictionary] = []
var _sell: Array[Slot] = []
var _buy: Array[Slot] = []
var _prices: Array[Label] = []
var _guest_health := Gauge.new(9)
var _ids: PackedInt32Array = []
var _known: PackedInt32Array = []
var _age := 0

static var selling := 0


func _init(hud: Hud) -> void:
	_hud = hud
	add_theme_constant_override("separation", 3)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _new_grid(columns: int) -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = columns
	grid.add_theme_constant_override("h_separation", 2)
	grid.add_theme_constant_override("v_separation", 2)
	grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return grid


func _ready() -> void:
	add_child(_title)
	add_child(_formation_grid)
	add_child(_guest_health)
	add_child(_guests)
	add_child(_market)
	add_child(Look.space(false))
	add_child(_stance_grid)
	for i in 15:
		var slot := Slot.new(38)
		slot.pressed.connect(func() -> void: _hud.session.orders.set_formation(_ids, _formation_facts[i].name))
		slot.pressed_right.connect(func() -> void:
			Settings.put("default_formation", _formation_facts[i].name)
			_age = 0
			refresh(_ids))
		Tips.attach(slot, _explain_formation.bind(i))
		_formation_grid.add_child(slot)
		_formations.append(slot)
	for i in STANCES.size():
		var slot := Slot.new(38)
		slot.show_sign("stance_" + STANCES[i].to_lower())
		slot.pressed.connect(func() -> void: _hud.session.orders.set_stance(_ids, STANCES[i]))
		Tips.attach(slot, func() -> String: return Describe.command("stance." + STANCES[i]))
		_stance_grid.add_child(slot)
		_stances.append(slot)
	for i in 12:
		var slot := Slot.new(46)
		slot.pressed.connect(_let_out.bind(i))
		Tips.attach(slot, _explain_guest.bind(i))
		_guests.add_child(slot)
		_visitors.append(slot)
	_market.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side: Array in [["barter.sell", _sell], ["barter.buy", _buy]]:
		_market.add_child(Look.label(Texts.of(side[0]), 15, Look.MUTED))
		var row := Look.row([], 4)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		for i in 4:
			var slot := Slot.new(46)
			slot.show_file("res_" + RESOURCES[i])
			slot.pressed.connect(_pick_good.bind(side[1] == _buy, i))
			Tips.attach(slot, _explain_good.bind(side[1] == _buy, i))
			(side[1] as Array).append(slot)
			row.add_child(slot)
		_market.add_child(row)


func refresh(ids: PackedInt32Array) -> void:
	_ids = ids
	var facts: Dictionary = _hud.session.facts(ids[0]) if not ids.is_empty() else {}
	var mine := not ids.is_empty() and _hud.session.controls(ids)
	var seen: bool = _hud.session.sees_work_of(ids)
	_find_guests(ids)
	var guests := not _guest_groups.is_empty()
	var market: bool = mine and not guests and ids.size() == 1 and facts.get("market", false) and not facts.has("site") and _hud.session.me().can_barter
	_show_stances(ids, seen)
	_show_formations(ids, seen and not guests and not market)
	_show_guests(guests)
	for slot in _stances + _visitors:
		slot.usable = mine or slot in _visitors and _hud.session.may_order()
	if not mine:
		for slot in _formations:
			slot.usable = false
	_market.visible = market
	if market:
		_show_market()
	_title.text = Texts.of("panel.guests" if guests else "barter.title" if market else "panel.formations" if _formation_grid.visible else "")
	_title.visible = _title.text != ""


func _show_stances(ids: PackedInt32Array, seen: bool) -> void:
	var having: PackedInt32Array = []
	var shown := {}
	if seen:
		for id in ids:
			var facts := _hud.session.facts(id)
			if facts.get("has_stance", false) and not "Domestic" in facts.classes:
				having.append(id)
				shown[facts.stance] = true
	_stance_grid.visible = not having.is_empty()
	for i in STANCES.size():
		_stances[i].chosen = shown.has(STANCES[i])


func _show_formations(ids: PackedInt32Array, wanted: bool) -> void:
	# What is possible depends on how many are there, so it is asked for again when the selection changes, and once a second.
	_age -= 1
	if wanted and (ids != _known or _age <= 0):
		_known = ids
		_age = 5
		_formation_facts = _hud.session.game.formations(ids)
	elif not wanted:
		_formation_facts = []
		_known = []
	_formation_grid.visible = not _formation_facts.is_empty()
	var usual: String = Settings.value("default_formation")
	for i in _formations.size():
		var slot := _formations[i]
		slot.visible = i < _formation_facts.size()
		if slot.visible:
			var facts: Dictionary = _formation_facts[i]
			slot.show_sign(Pictures.formation(facts.name), Slot.State.NORMAL if facts.possible else Slot.State.LOCKED)
			slot.usable = facts.possible
			slot.chosen = facts.chosen
			slot.badge = Pictures.sign_of("check") if facts.name == usual else null


func _explain_formation(at: int) -> String:
	if at >= _formation_facts.size():
		return ""
	var facts: Dictionary = _formation_facts[at]
	var name: String = Texts.of("formation.none") if facts.name == Orders.LOOSE else Texts.of(facts.title)
	var text := "[b]%s[/b]" % Describe._tint(name, Look.GOLD)
	if facts.tooltip != "":
		text += "\n" + Texts.of(facts.tooltip)
	if not facts.possible and facts.problem != "":
		text += "\n" + Describe.bad(Texts.of(facts.problem))
	text += "\n" + Describe.faint(Texts.of("formation.usual" if facts.name == Settings.value("default_formation") else "formation.make_usual"))
	return text


## Guests of all selected buildings and ships, by kind and owner.
func _find_guests(ids: PackedInt32Array) -> void:
	_guest_groups.clear()
	var places := {}
	for id in ids:
		for guest: int in _hud.session.facts(id).get("garrisoned", PackedInt32Array()):
			var facts: Dictionary = _hud.session.facts(guest)
			if facts.is_empty():
				continue
			var key := "%s %d" % [facts.kind, facts.owner]
			if not places.has(key):
				places[key] = _guest_groups.size()
				_guest_groups.append({"facts": facts, "count": 0, "health": 0.0, "most": 0.0})
			var group := _guest_groups[places[key]]
			group.count += 1
			group.health += facts.health
			group.most += facts.get("max_health", 0.0)


func _show_guests(shown: bool) -> void:
	_guests.visible = shown
	_guest_health.visible = shown
	if not shown:
		return
	var health := 0.0
	var most := 0.0
	for i in _visitors.size():
		var slot := _visitors[i]
		slot.visible = i < _guest_groups.size()
		if slot.visible:
			var group := _guest_groups[i]
			slot.show_portrait(group.facts.actor, _hud.colour_of(group.facts.owner))
			slot.count = str(group.count) if group.count > 1 else ""
			slot.health = group.health / maxf(group.most, 1.0)
			health += group.health
			most += group.most
	_guest_health.show_parts([[health / maxf(most, 1.0), Slot.health_colour(health / maxf(most, 1.0))]])


func _let_out(at: int) -> void:
	var group := _guest_groups[at]
	_hud.session.orders.send({"UnloadKind": {"holders": _ids, "group": group.facts.group, "owner": group.facts.owner, "all": Hotkeys.pressed("unload_kind")}})


func _explain_guest(at: int) -> String:
	if at >= _guest_groups.size():
		return ""
	var facts: Dictionary = _guest_groups[at].facts
	var text := Describe.heading(facts) + "\n" + Describe.faint(Texts.of("guest.tip"))
	if facts.owner != _hud.session.game.viewer():
		text += "\n" + _hud.player_tag(facts.owner)
	return text


# Market


func _amount() -> int:
	return 500 if Hotkeys.pressed("mass_barter") else 100


func _show_market() -> void:
	var prices: Dictionary = _hud.session.game.prices()
	var me: Dictionary = _hud.session.me()
	var amount := _amount()
	for i in 4:
		_sell[i].chosen = i == selling
		_sell[i].count = "-%d" % amount if i == selling else ""
		_sell[i].usable = true
		_sell[i].show_file("res_" + RESOURCES[i], Slot.State.NORMAL if me.resources[i] >= amount else Slot.State.POOR)
		var gain := gain_of(prices, selling, i, amount)
		_buy[i].count = "+%d" % gain if i != selling else ""
		_buy[i].usable = i != selling and me.resources[selling] >= amount
		_buy[i].show_file("res_" + RESOURCES[i], Slot.State.LOCKED if i == selling else Slot.State.POOR if me.resources[selling] < amount else Slot.State.NORMAL)


static func gain_of(prices: Dictionary, sell: int, buy: int, amount: int) -> int:
	return int(prices.sell[sell] / prices.buy[buy] * amount) if not prices.is_empty() else 0


func _pick_good(buys: bool, at: int) -> void:
	if not buys:
		selling = at
	elif at != selling:
		_hud.session.orders.send({"Barter": {"sell": selling, "buy": at, "amount": _amount()}})
	_show_market()


func _explain_good(buys: bool, at: int) -> String:
	var name := Texts.of("resource." + RESOURCES[at])
	return "[b]%s[/b]\n%s" % [Describe._tint(Texts.of("barter.buy.what" if buys else "barter.sell.what") % name, Look.GOLD), Texts.of("barter.tip")]
