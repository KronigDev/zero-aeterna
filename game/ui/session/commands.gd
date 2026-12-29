class_name Commands
extends HBoxContainer
## The row of small buttons for what the selection can be told: unload, delete, stop, guard and so on.

const MOST := 11

var _hud: Hud
var _slots: Array[Slot] = []
var _found: Array[Dictionary] = []


func _init(hud: Hud) -> void:
	_hud = hud
	add_theme_constant_override("separation", 1)
	custom_minimum_size.y = 28
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	for i in MOST:
		var slot := Slot.new(27)
		slot.visible = false
		slot.pressed.connect(func() -> void: _found[i].run.call())
		Tips.attach(slot, func() -> String: return _explain(_found[i]) if i < _found.size() else "")
		add_child(slot)
		_slots.append(slot)


func _explain(command: Dictionary) -> String:
	var text := Describe.command("command." + command.name, command.get("key", ""))
	if command.get("problem", "") != "":
		text += "\n" + Describe.bad(Texts.of(command.problem))
	return text


func refresh(ids: PackedInt32Array) -> void:
	_found = _list(ids)
	for i in MOST:
		var slot := _slots[i]
		slot.visible = i < _found.size()
		if not slot.visible:
			continue
		var command := _found[i]
		var usable: bool = command.get("problem", "") == ""
		slot.show_sign(command.get("sign", command.name), Slot.State.NORMAL if usable else Slot.State.LOCKED)
		slot.usable = usable
		slot.count = str(command.count) if command.get("count", 0) > 0 else ""
		slot.chosen = command.get("on", false) or command.has("choose") and _hud.session.orders.chosen == command.choose


## Soldiers, ships of war, siege engines and heroes come when somebody calls them to arms.
func _fights_on_call(facts: Dictionary) -> bool:
	return facts.moves and ["Soldier", "Warship", "Siege", "Healer"].any(func(name: String) -> bool: return name in facts.classes)


func _list(ids: PackedInt32Array) -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	var session: Session = _hud.session
	if ids.is_empty():
		return list
	var all: Array[Dictionary] = []
	for id in ids:
		var facts := session.facts(id)
		if not facts.is_empty():
			all.append(facts)
	if all.is_empty():
		return list
	if not session.may_order():
		return list
	if not session.controls(ids):
		# Allies let each other use their storehouses and take back their own guests.
		var guests := 0
		for id: int in all[0].get("garrisoned", PackedInt32Array()):
			guests += int(session.facts(id).get("owner", -1) == session.game.viewer())
		if guests > 0:
			list.append({"name": "unload", "count": guests, "key": "unload", "run": func() -> void: session.orders.send({"UnloadOwn": ids})})
		if all[0].get("sharable", false) and all[0].get("shares", false):
			list.append({"name": "shared", "sign": "ally", "run": func() -> void: pass})
		return list
	var number := func(test: Callable) -> int: return all.reduce(func(sum: int, facts: Dictionary) -> int: return sum + int(test.call(facts)), 0)
	var some := func(test: Callable) -> bool: return all.any(test)
	var choose := func(what: String) -> Callable: return func() -> void: session.choose_order(what)

	var inside: int = number.call(func(f: Dictionary) -> int: return f.get("garrisoned", PackedInt32Array()).size())
	if inside > 0:
		list.append({"name": "unload", "count": inside, "key": "unload", "run": func() -> void: session.orders.send({"UnloadAll": ids})})
	var above: int = number.call(func(f: Dictionary) -> int: return Array(f.get("on_turrets", PackedInt32Array())).count(0) * -1 + f.get("on_turrets", PackedInt32Array()).size())
	if above > 0:
		list.append({"name": "unload_turrets", "sign": "leave_turret", "count": above, "key": "unload_turrets", "run": func() -> void: session.orders.send({"UnloadTurrets": ids})})
	var removable: bool = some.call(func(f: Dictionary) -> bool: return not f.undeletable)
	var held: bool = some.call(func(f: Dictionary) -> bool: return not f.undeletable and (f.get("capture", PackedFloat32Array()).is_empty() or f.capture[f.owner] >= f.capture_points / 2.0))
	list.append({"name": "delete", "key": "kill", "run": session.ask_to_delete, "problem": "" if held else "delete.captured" if removable else "delete.never"})
	var movable: bool = some.call(func(f: Dictionary) -> bool: return f.moves)
	if movable:
		if all.any(func(f: Dictionary) -> bool: return not f.get("idle", true) and f.get("guards", 0) == 0):
			list.append({"name": "stop", "key": "stop", "run": func() -> void: session.orders.stop(ids)})
	if some.call(func(f: Dictionary) -> bool: return f.has("garrison_size") and f.moves and f.get("turret_of", 0) == 0):
		list.append({"name": "garrison", "key": "garrison", "choose": "garrison", "run": choose.call("garrison")})
	if some.call(func(f: Dictionary) -> bool: return f.get("can_stand_on_turrets", false) and f.moves and f.get("turret_of", 0) == 0):
		list.append({"name": "occupy", "key": "occupy", "choose": "occupy", "run": choose.call("occupy")})
	if some.call(func(f: Dictionary) -> bool: return f.get("turret_of", 0) > 0):
		list.append({"name": "leave_turret", "key": "leave_turret", "run": func() -> void: session.orders.leave_turret(ids)})
	if some.call(func(f: Dictionary) -> bool: return f.get("build_rate", 0.0) > 0.0):
		list.append({"name": "repair", "key": "repair", "choose": "repair", "run": choose.call("repair")})
	if some.call(func(f: Dictionary) -> bool: return not f.get("rally", []).is_empty()):
		list.append({"name": "rally", "key": "camera.rally", "run": session.look_at_rally})
	if some.call(func(f: Dictionary) -> bool: return f.get("former_work", false)):
		list.append({"name": "back_to_work", "key": "back_to_work", "run": func() -> void: session.orders.back_to_work(ids)})
	if some.call(func(f: Dictionary) -> bool: return f.get("can_guard", false) and f.get("guards", 0) == 0):
		list.append({"name": "guard", "key": "guard", "choose": "guard", "run": choose.call("guard")})
	if some.call(func(f: Dictionary) -> bool: return f.get("guards", 0) > 0):
		list.append({"name": "remove_guard", "run": func() -> void: session.orders.send({"RemoveGuard": ids})})
	if some.call(func(f: Dictionary) -> bool: return f.get("market", false)):
		list.append({"name": "barter", "key": "barter", "run": func() -> void: _hud.windows.toggle("trade")})
	if some.call(func(f: Dictionary) -> bool: return f.get("patrols", false)):
		list.append({"name": "patrol", "key": "patrol", "choose": "patrol", "run": choose.call("patrol")})
	if movable and all.any(_fights_on_call):
		list.append({"name": "call_to_arms", "key": "call_to_arms", "choose": "call_to_arms", "run": choose.call("call_to_arms")})
	if session.has_allies() and some.call(func(f: Dictionary) -> bool: return f.get("sharable", false)):
		var shares: bool = some.call(func(f: Dictionary) -> bool: return f.get("shares", false))
		list.append({"name": "unshare" if shares else "share", "sign": "unlocked" if shares else "locked", "run": func() -> void: session.orders.send({"ShareDropsites": {"ids": ids, "shared": not shares}})})
	if some.call(func(f: Dictionary) -> bool: return not f.get("trains", PackedStringArray()).is_empty() and not f.has("site")):
		var repeats: bool = session.repeats(ids)
		list.append({"name": "auto_queue_off" if repeats else "auto_queue", "sign": "auto_queue", "key": "auto_queue", "on": repeats, "run": session.toggle_auto_queue.bind(ids)})
	if movable and some.call(func(f: Dictionary) -> bool: return "Cavalry" in f.classes or "Ship" in f.classes or "Dog" in f.classes):
		list.append({"name": "explore", "sign": "vision", "key": "explore", "on": session.assist.explores(ids), "run": session.assist.toggle_exploring.bind(ids)})
	if some.call(func(f: Dictionary) -> bool: return f.get("alarm", false)):
		list.append({"name": "alarm", "sign": "warning", "run": func() -> void: session.orders.send({"Alarm": {"ids": ids, "raise": true}})})
		list.append({"name": "alarm_end", "sign": "check", "run": func() -> void: session.orders.send({"Alarm": {"ids": ids, "raise": false}})})
	return list.slice(0, MOST)
