class_name Quick
extends RefCounted
## Keys for those who play fast: place or find every kind of building, take on a formation or stance, pick some out of the
## selection, select everybody of a sort. None of them has a key at first, so the usual keys stay as they are.

## Every kind of building with the class that all its variants have.
const BUILDINGS := {
	"house": "House", "storehouse": "Storehouse", "farmstead": "Farmstead", "field": "Field", "corral": "Corral", "barracks": "Barracks", "stable": "Stable", "range": "Range",
	"elephant_stable": "ElephantStable", "arsenal": "Arsenal", "dock": "Dock", "outpost": "Outpost", "tower": "Tower", "wall": "Wall", "palisade": "Palisade", "fortress": "Fortress",
	"temple": "Temple", "market": "Market", "forge": "Forge", "embassy": "Embassy", "civil_centre": "CivCentre", "wonder": "Wonder",
}
const FILTERS: PackedStringArray = ["wounded", "healthy", "rank1", "rank2", "rank3", "infantry", "cavalry", "melee", "ranged", "siege", "champion", "hero", "healer", "civil", "half", "idle"]
const SORTS: PackedStringArray = ["everyone", "soldiers", "infantry", "cavalry", "siege", "ships", "healers", "traders", "workers", "idle", "wounded", "food", "wood", "stone", "metal", "buildings"]
const FORMATIONS: PackedStringArray = ["null", "scatter", "box", "column_closed", "column_open", "line_closed", "line_open", "flank", "skirmish", "wedge", "battle_line", "testudo", "phalanx", "syntagma", "shield_wall", "anti_cavalry"]
const STANCES: PackedStringArray = ["Violent", "Aggressive", "Defensive", "Passive", "Standground"]
const _CLASS_OF := {"infantry": "Infantry", "cavalry": "Cavalry", "melee": "Melee", "ranged": "Ranged", "siege": "Siege", "champion": "Champion", "hero": "Hero", "healer": "Healer", "healers": "Healer", "traders": "Trader", "ships": "Ship", "workers": "Worker"}

var _session: Session
var _last := ""
var _last_at := 0


func _init(session: Session) -> void:
	_session = session


## Names of all these keys, for the list of keys.
static func actions() -> Dictionary:
	var with := func(start: String, names: Array) -> Array: return names.map(func(name: String) -> String: return start + name)
	return {
		"keys.buildings": with.call("build.", BUILDINGS.keys()) + with.call("find.", BUILDINGS.keys()),
		"keys.filters": with.call("all.", Array(SORTS)) + with.call("filter.", Array(FILTERS)),
		"keys.formations": with.call("formation.to.", Array(FORMATIONS)) + with.call("stance.", Array(STANCES)),
	}


## Words for one of these keys, empty for any other.
static func words(action: String) -> String:
	for start: String in ["build.", "find."]:
		if action.begins_with(start):
			return Texts.of("keys." + start.trim_suffix(".")) % Texts.of("building." + action.trim_prefix(start))
	if action.begins_with("formation.to."):
		return Texts.of("keys.formation") % Texts.of("formation." + action.trim_prefix("formation.to."))
	if action.begins_with("stance."):
		return Texts.of("keys.stance") % Texts.of(action)
	if action.begins_with("all.") or action.begins_with("filter."):
		return Texts.of("keys." + action)
	return ""


func on_key(name: String) -> bool:
	var now := Time.get_ticks_msec()
	var again := name == _last and now - _last_at < Session.DOUBLE_CLICK
	_last = name
	_last_at = now
	if name.begins_with("build."):
		return _build(BUILDINGS.get(name.trim_prefix("build."), ""))
	if name.begins_with("find."):
		_find(BUILDINGS.get(name.trim_prefix("find."), ""), again)
		return true
	if name.begins_with("formation.to."):
		_session.orders.set_formation(_session.selection.packed(), "special/formations/" + name.trim_prefix("formation.to."))
		return true
	if name.begins_with("stance."):
		_session.orders.set_stance(_session.selection.packed(), name.trim_prefix("stance."))
		return true
	if name.begins_with("filter."):
		_filter(name.trim_prefix("filter."))
		return true
	if name.begins_with("all."):
		_session.choose(_everybody(name.trim_prefix("all.")))
		return true
	return false


## Place such a building with the selected people. The same key again takes the next variant.
func _build(sort: String) -> bool:
	var fitting: PackedStringArray = []
	for id in _session.selection.ids:
		for kind: String in _session.facts(id).get("builds", PackedStringArray()):
			if sort in _classes(kind) and not kind in fitting:
				fitting.append(kind)
	if fitting.is_empty():
		return false
	var at := fitting.find(_session.placement.kind) + 1 if _session.placement.active() else 0
	_session.placement.begin(fitting[at % fitting.size()])
	return true


func _classes(kind: String) -> PackedStringArray:
	var facts: Dictionary = _session.game.kind(kind, _session.game.viewer())
	var all: PackedStringArray = facts.get("classes", PackedStringArray())
	# Sentry towers and walls carry their own names, but belong together.
	if "Palisade" in all:
		return ["Palisade"]
	return all


## Select the next own building of a sort, all of them with the key for things out of sight.
func _find(sort: String, again: bool) -> void:
	var all: PackedInt32Array = _session.game.own(sort, false)
	if all.is_empty():
		return
	if Hotkeys.pressed("selection.offscreen"):
		_session.choose(all)
		return
	var next := all[0]
	for id in all:
		if id > _session.selection.first() and _session.selection.has(_session.selection.first()) and _session.selection.first() in all:
			next = id
			break
	_session.selection.replace([next])
	_session.stage.select(_session.selection.packed())
	if again or all.size() == 1 or not next in _session.stage.find("", _session.game.viewer(), true):
		_session.look_at_object(next)


## Keep only some of the selection.
func _filter(what: String) -> void:
	var kept: PackedInt32Array = []
	var ids := _session.selection.packed()
	if what == "half":
		# Every second one, so that both halves are equally good.
		for i in range(0, ids.size(), 2):
			kept.append(ids[i])
	else:
		for id in ids:
			if _fits(id, what):
				kept.append(id)
	if kept.is_empty():
		_session.sound("no_idle_unit")
		return
	_session.selection.ids.assign(Array(kept))
	_session.selection.changed.emit()
	_session.stage.select(kept)


func _fits(id: int, what: String) -> bool:
	var seen: Dictionary = _session.stage.glance(id)
	if seen.is_empty():
		return false
	match what:
		"wounded":
			return seen.health <= Settings.number("wounded_below")
		"healthy":
			return seen.health > Settings.number("wounded_below")
		"rank1", "rank2", "rank3":
			return seen.rank == what.trim_prefix("rank").to_int() - 1
		"idle":
			return _session.facts(id).get("idle", false)
		"civil":
			return _session._passes(id, "civil")
	return _CLASS_OF[what] in _session.kind_classes(seen.kind)


func _everybody(what: String) -> PackedInt32Array:
	var game: Node = _session.game
	match what:
		"everyone":
			return _of("Unit", func(id: int) -> bool: return not "Domestic" in _session.kind_classes(_session.stage.glance(id).kind))
		"soldiers":
			return _of("Unit", func(id: int) -> bool: return _session._passes(id, "military"))
		"idle":
			return game.own("Worker", true)
		"wounded":
			return _of("Unit", func(id: int) -> bool: return _session._passes(id, "wounded"))
		"buildings":
			return game.own("Barracks Stable Range ElephantStable Arsenal Fortress CivCentre Embassy Dock Temple", false)
		"food", "wood", "stone", "metal":
			return game.gatherers_of(what)
	return _of(_CLASS_OF[what], func(_id: int) -> bool: return true)


## Own units that stand on the map, not inside of something.
func _of(classes: String, test: Callable) -> PackedInt32Array:
	var found: PackedInt32Array = []
	for id: int in _session.game.own(classes, false):
		if not _session.stage.glance(id).is_empty() and test.call(id):
			found.append(id)
	return found
