class_name Orders
extends RefCounted
## Finds out what a click means and tells the simulation. The order in which actions are tried is that of the original.

const LOOSE := "special/formations/null"
const EVERYBODY := "Unit Structure"
const DEFAULT_ACTIONS: PackedStringArray = ["trade", "gather", "collect", "return", "heal", "attack", "capture", "build", "repair"]

signal given(kind: String, ids: PackedInt32Array, place: Vector3)

var _session: Session
## Action that the next left click carries out: garrison, repair, guard, patrol, occupy, call_to_arms.
var chosen := ""
var _former_formation := "special/formations/box"


func _init(session: Session) -> void:
	_session = session


static func spot(place: Vector3) -> Dictionary:
	return {"x": place.x, "z": -place.z}


func send(command: Variant) -> void:
	if not _session.may_order():
		return
	_session.assist.on_order(command)
	_session.game.order(JSON.stringify(command))


func _hunt(capture := false) -> Dictionary:
	return {"capture": capture, "only": "Unit" if Hotkeys.pressed("attack_move_units") else EVERYBODY, "except": null}


func _attack_moves() -> bool:
	return Hotkeys.pressed("attack_move") or Hotkeys.pressed("attack_move_units")


## What the selection would do here: {type, cursor, target, ...}, or nothing if it does not listen.
func determine(ids: PackedInt32Array, target: int) -> Dictionary:
	if ids.is_empty() or not _session.controls(ids):
		return {}
	var nothing := {"type": "none", "cursor": "", "target": target}
	var first: Dictionary = _session.facts(ids[0])
	if first.is_empty() or not first.controllable:
		return {"type": "none", "cursor": "no", "tip": tr_text("hint.not_controllable")}
	var movable := false
	for id in ids:
		movable = movable or _session.stage.glance(id).get("moves", false)
	if not movable:
		return _rally(ids, first, target)
	var possible: PackedStringArray = _session.game.choices(ids, target) if target > 0 else PackedStringArray()
	if chosen != "":
		match chosen:
			"patrol", "call_to_arms":
				return {"type": chosen, "cursor": chosen, "target": target}
			"repair":
				if "build" in possible or "repair" in possible:
					return {"type": "repair", "cursor": "build", "target": target}
			_:
				if chosen in possible:
					return {"type": chosen, "cursor": chosen, "target": target, "tip": _room(chosen, target)}
		return {"type": "none", "cursor": ("build" if chosen == "repair" else chosen) + "_disabled", "target": 0}
	# Keys that ask for a certain action.
	if Hotkeys.pressed("attack") and "attack" in possible:
		return {"type": "attack", "cursor": "attack", "target": target}
	if Hotkeys.pressed("capture") and "capture" in possible:
		return {"type": "capture", "cursor": "capture", "target": target}
	if Hotkeys.pressed("repair") and ("repair" in possible or "build" in possible):
		return {"type": "repair", "cursor": "build", "target": target}
	if Hotkeys.pressed("move"):
		return {"type": "move", "cursor": "", "target": target}
	if Hotkeys.pressed("garrison") and "garrison" in possible:
		return {"type": "garrison", "cursor": "garrison", "target": target, "tip": _room("garrison", target)}
	if Hotkeys.pressed("occupy") and "occupy" in possible:
		return {"type": "occupy", "cursor": "occupy", "target": target, "tip": _room("occupy", target)}
	if _attack_moves():
		return {"type": "attack_move", "cursor": "attack_move", "target": target}
	if Hotkeys.pressed("patrol") and first.get("patrols", false):
		return {"type": "patrol", "cursor": "patrol", "target": target}
	if Hotkeys.pressed("guard"):
		if "guard" in possible:
			return {"type": "guard", "cursor": "guard", "target": target}
		if first.get("guards", 0) > 0:
			return {"type": "remove_guard", "cursor": "remove_guard", "target": target}
	if Hotkeys.pressed("call_to_arms"):
		return {"type": "call_to_arms", "cursor": "call_to_arms", "target": target}
	for action in DEFAULT_ACTIONS:
		if action in possible:
			if action == "trade":
				var trade := _trade(ids, target)
				if trade.is_empty():
					continue
				return trade
			var cursor := "build" if action == "repair" else action
			if action == "gather":
				cursor = str(_session.facts(target).get("supply", {}).get("detail", "tree"))
			elif action == "return":
				cursor = str(first.get("carrying", {}).get("resource", "food"))
			return {"type": action, "cursor": cursor, "target": target}
	nothing.type = "move"
	return nothing


func _trade(ids: PackedInt32Array, target: int) -> Dictionary:
	for id in ids:
		var facts: Dictionary = _session.facts(id)
		if not facts.get("trader", false):
			continue
		var markets: PackedInt32Array = facts.get("markets", PackedInt32Array())
		if markets.size() == 1 and markets[0] == target:
			return {"type": "cancel_trade", "cursor": "trade", "target": target, "tip": tr_text("trade.cancel")}
		if markets.size() == 2 and target in markets:
			return {"type": "trade", "cursor": "trade", "target": target, "tip": tr_text("trade.gain") % _session.game.trade_gain(id, markets[0], markets[1])}
		if markets.size() == 1:
			var gain: int = _session.game.trade_gain(id, markets[0], target)
			if gain == 0:
				return {"type": "none", "cursor": "trade_disabled", "target": 0, "tip": tr_text("trade.too_close")}
			return {"type": "trade", "cursor": "trade", "target": target, "tip": tr_text("trade.gain") % gain}
		return {"type": "trade", "cursor": "trade", "target": target, "tip": tr_text("trade.first")}
	return {}


static func tr_text(key: String) -> String:
	return TranslationServer.translate(key)


## How many are inside a building or on its towers already, in a warning colour when it is full.
func _room(what: String, target: int) -> String:
	var facts: Dictionary = _session.facts(target)
	var inside: int = facts.get("occupied", 0)
	var most: int = facts.get("garrison", {}).get("max", 0)
	if what == "occupy":
		var towers := Array(facts.get("on_turrets", PackedInt32Array()))
		most = maxi(towers.size(), facts.get("turrets", 0))
		inside = towers.size() - towers.count(0)
	elif what != "garrison":
		return ""
	var text := tr_text("hint." + what) % [inside, most]
	return Describe._tint(text, Look.WARN) if inside >= most else text


## Buildings: where new units go, or whom the arrows hit.
func _rally(ids: PackedInt32Array, first: Dictionary, target: int) -> Dictionary:
	var seen: Dictionary = _session.stage.glance(target) if target > 0 else {}
	var facts: Dictionary = _session.facts(target) if target > 0 else {}
	var viewer: int = _session.game.viewer()
	var friend: bool = target > 0 and _session.is_friend(seen.get("owner", 0))
	var enemy: bool = target > 0 and _session.is_enemy(seen.get("owner", 0))
	if Hotkeys.pressed("focus_fire") and not (first.attacks as Array).is_empty():
		return {"type": "focus_fire", "cursor": "target", "target": target if enemy and not facts.has("supply") else 0}
	if (first.get("trains", PackedStringArray()) as PackedStringArray).is_empty() and (first.get("rally_marker", "") as String).is_empty():
		return {}
	if target in ids and not (Hotkeys.pressed("auto_rally") and not (facts.get("trains", PackedStringArray()) as PackedStringArray).is_empty()):
		return {"type": "unset_rally", "cursor": "unset_rally", "target": target} if not (first.get("rally", []) as Array).is_empty() else {"type": "none", "cursor": ""}
	var action := {"type": "rally", "cursor": "", "target": 0, "errand": "Walk"}
	if _attack_moves() and facts.is_empty():
		action.errand = {"AttackWalk": _hunt()}
		action.cursor = "attack_move"
		return action
	if facts.is_empty():
		return action
	var hurt: bool = facts.has("site") or facts.has("max_health") and facts.get("health", 0.0) < facts.max_health - 0.5 and facts.has("size")
	var set_target := func(errand: Variant, cursor: String) -> void:
		action.errand = errand
		action.cursor = cursor
		action.target = target
	if Hotkeys.pressed("repair") and hurt and friend:
		set_target.call("Repair", "build")
	elif facts.has("garrison") and friend and not facts.has("site"):
		set_target.call("Garrison", "garrison")
		action.tip = _room("garrison", target)
	elif facts.has("turrets") and friend and not facts.has("site"):
		set_target.call("Occupy", "occupy")
		action.tip = _room("occupy", target)
	elif facts.has("supply"):
		if facts.moves:
			action.errand = {"GatherNear": {"resource": "%s.%s" % [facts.supply.resource, facts.supply.detail], "kind": facts.kind}}
			action.cursor = facts.supply.detail
		else:
			set_target.call("Gather", facts.supply.detail)
	elif facts.has("treasure"):
		set_target.call("Treasure", "collect")
	elif first.get("market", false) and facts.get("market", false) and not enemy:
		var gain: int = _session.game.trade_gain(0, first.id, target)
		if gain == 0:
			return {"type": "none", "cursor": "trade_disabled", "target": 0, "tip": tr_text("trade.too_close")}
		set_target.call({"Trade": {"source": first.id}}, "trade")
		action.tip = tr_text("trade.gain") % gain
	elif hurt and friend and seen.owner != viewer or facts.has("site") and friend:
		set_target.call("Repair", "build")
	elif enemy:
		set_target.call({"Attack": {"capture": false}}, "attack")
	return action


## Carry out what `determine` has found.
func execute(action: Dictionary, place: Vector3, ids: PackedInt32Array) -> void:
	var queued := Hotkeys.pressed("queue")
	var front := Hotkeys.pressed("front")
	var target: int = action.get("target", 0)
	if Hotkeys.pressed("order_one") and action.type not in ["rally", "none"]:
		ids = _pop_one(ids, action)
	var duty: Variant = null
	var formation := LOOSE if Settings.on("formation_only_for_walking") else ""
	match action.type:
		"move":
			duty = {"Walk": spot(place)}
			formation = usual_formation()
		"attack_move":
			duty = {"AttackWalk": [spot(place), _hunt()]}
		"patrol":
			duty = {"Patrol": [spot(place), {"capture": Hotkeys.pressed("capture"), "only": "Unit", "except": null}]}
			formation = usual_formation()
		"call_to_arms":
			duty = {"CallToArms": [spot(place), _hunt(Hotkeys.pressed("capture"))]}
		"attack", "capture":
			duty = {"Attack": {"target": target, "capture": action.type == "capture"}}
		"build", "repair":
			duty = {"Repair": {"target": target, "go_on": true}}
		"trade":
			duty = {"Trade": {"target": target, "source": null, "route": []}}
		"heal", "gather", "return", "garrison", "occupy", "guard":
			duty = {(action.type as String).capitalize(): target}
		"collect":
			duty = {"Treasure": target}
		"cancel_trade":
			duty = {"CancelTrade": target}
		"remove_guard":
			send({"RemoveGuard": ids})
		"focus_fire":
			send({"FocusFire": {"ids": ids, "target": target, "queued": queued, "front": front}})
		"rally":
			send({"Rally": {"ids": ids, "points": [{"place": spot(place), "target": target if target > 0 else null, "errand": action.errand}], "queued": queued}})
		"unset_rally":
			send({"Rally": {"ids": ids, "points": [], "queued": false}})
		_:
			return
	if duty != null:
		send({"Units": {"ids": ids, "duty": duty, "queued": queued, "front": front, "formation": formation if formation != "" else null}})
	given.emit(action.type, ids, _session.stage.place_of(target) if target > 0 else place)


## The formation in which everybody walks who has none yet. Without a usual one nothing is said about it, or every walk would
## break up a formation that was chosen with its button.
func usual_formation() -> String:
	var usual: String = Settings.value("default_formation")
	return "" if usual == LOOSE else usual


## With the key for single orders only one able unit goes, and leaves the selection.
func _pop_one(ids: PackedInt32Array, action: Dictionary) -> PackedInt32Array:
	for id in ids:
		if action.get("target", 0) == 0 or action.type == "move" or action.type in _session.game.choices([id], action.target):
			return take_one(id)
	return ids


func take_one(id: int) -> PackedInt32Array:
	_session.selection.ids.erase(id)
	_session.selection.changed.emit()
	return [id]


## Spread the units along a line that was drawn with the right mouse button.
func along_line(line: PackedVector3Array, ids: PackedInt32Array) -> bool:
	var length := 0.0
	for i in range(1, line.size()):
		length += line[i].distance_to(line[i - 1])
	var walkers: Array[int] = []
	for id in ids:
		if _session.stage.glance(id).get("moves", false):
			walkers.append(id)
	walkers.sort()
	if length < 8.0 or walkers.size() < 2:
		return false
	var gap := length / (walkers.size() - 1)
	var places: Array[Vector3] = [line[0]]
	var walked := 0.0
	for i in range(1, line.size()):
		var part := line[i].distance_to(line[i - 1])
		while places.size() * gap <= walked + part + 0.001 and places.size() < walkers.size():
			places.append(line[i - 1].lerp(line[i], clampf((places.size() * gap - walked) / maxf(part, 0.001), 0.0, 1.0)))
		walked += part
	while places.size() < walkers.size():
		places.append(line[-1])
	var start: Vector3 = _session.stage.place_of(walkers[0])
	var end: Vector3 = _session.stage.place_of(walkers[-1])
	if start.distance_to(places[0]) + end.distance_to(places[-1]) > start.distance_to(places[-1]) + end.distance_to(places[0]):
		places.reverse()
	var pairs := []
	for i in walkers.size():
		pairs.append([walkers[i], spot(places[i])])
	send({"Spread": {"places": pairs, "hunt": _hunt() if _attack_moves() else null, "queued": Hotkeys.pressed("queue"), "front": Hotkeys.pressed("front")}})
	for i in range(0, places.size(), maxi(1, ceili(5.0 / gap))):
		given.emit("move" if i == 0 else "marker", walkers, places[i])
	return true


# Orders without a target


func stop(ids: PackedInt32Array) -> void:
	send({"Units": {"ids": ids, "duty": "Stop", "queued": false, "front": false, "formation": null}})


func back_to_work(ids: PackedInt32Array) -> void:
	send({"BackToWork": ids})


func delete(ids: PackedInt32Array) -> void:
	send({"Delete": ids})


func unload(ids: PackedInt32Array) -> void:
	send({"UnloadAll": ids})


func unload_turrets(ids: PackedInt32Array) -> void:
	send({"UnloadTurrets": ids})


func leave_turret(ids: PackedInt32Array) -> void:
	send({"LeaveTurret": ids})


func set_stance(ids: PackedInt32Array, stance: String) -> void:
	send({"Stance": {"ids": ids, "stance": stance}})


func set_formation(ids: PackedInt32Array, formation: String) -> void:
	send({"Formation": {"ids": ids, "name": formation}})


## Switch between loose groups and the formation used last for all future walks.
func toggle_default_formation() -> String:
	var now: String = Settings.value("default_formation")
	if now == LOOSE:
		Settings.put("default_formation", _former_formation)
	else:
		_former_formation = now
		Settings.put("default_formation", LOOSE)
	return Settings.value("default_formation")
