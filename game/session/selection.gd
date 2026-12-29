class_name Selection
extends RefCounted
## What the player has selected, and the ten groups.

signal changed
signal groups_changed
## The player has chosen somebody new.
signal chosen(id: int)

var ids: Array[int] = []
var groups: Array[Array] = []

var _session: Session


func _init(session: Session) -> void:
	_session = session
	for i in 10:
		groups.append([])


func packed() -> PackedInt32Array:
	return PackedInt32Array(ids)


func first() -> int:
	return ids[0] if not ids.is_empty() else 0


func has(id: int) -> bool:
	return id in ids


func clear() -> void:
	if not ids.is_empty():
		ids.clear()
		changed.emit()


func replace(new_ids: PackedInt32Array) -> void:
	ids.clear()
	add(new_ids)
	if new_ids.is_empty():
		changed.emit()


## Own things can be selected together, everything else only alone.
func add(new_ids: PackedInt32Array, whole_formations := true) -> void:
	if ids.size() == 1 and _foreign(ids[0]) and not _session.controls_all:
		return
	var known := {}
	var newest := 0
	for id in ids:
		known[id] = true
	var list: PackedInt32Array = new_ids
	if whole_formations and _with_companions():
		list = _session.game.with_companions(new_ids)
	for id in list:
		if known.has(id) or _session.stage.glance(id).is_empty() or _foreign(id) and (list.size() > 1 or not ids.is_empty()):
			continue
		ids.append(id)
		known[id] = true
		newest = id if newest == 0 else newest
	changed.emit()
	if newest > 0:
		chosen.emit(newest)


## Select exactly these, whoever they belong to.
func show(new_ids: PackedInt32Array) -> void:
	ids.clear()
	for id in new_ids:
		if not id in ids and not _session.stage.glance(id).is_empty():
			ids.append(id)
	changed.emit()


func remove(old_ids: PackedInt32Array) -> void:
	var list: PackedInt32Array = _session.game.with_companions(old_ids) if _with_companions() else old_ids
	ids = ids.filter(func(id: int) -> bool: return not list.has(id))
	changed.emit()


func _with_companions() -> bool:
	return Settings.on("whole_formations") and not Hotkeys.pressed("selection.single")


func _foreign(id: int) -> bool:
	var viewer: int = _session.game.viewer()
	var owner: int = _session.stage.glance(id).get("owner", 0)
	return owner == 0 if viewer < 0 else owner != viewer and not _session.controls_all


## Forget everybody who is no longer there or out of sight, and of several those who have gone over to somebody else.
func refresh() -> void:
	var before := ids.size()
	var strict := before > 1 and not _session.watching and not _session.controls_all
	ids = ids.filter(func(id: int) -> bool: return not _session.stage.glance(id).is_empty() and not (strict and _foreign(id)))
	if ids.size() != before:
		changed.emit()


# Groups


func save_group(number: int) -> void:
	if Settings.on("one_group"):
		for i in groups.size():
			groups[i] = groups[i].filter(func(id: int) -> bool: return not id in ids)
	groups[number] = ids.duplicate()
	groups_changed.emit()


func group_members(number: int) -> PackedInt32Array:
	groups[number] = groups[number].filter(func(id: int) -> bool: return _session.game.owner_of(id) == _session.game.viewer())
	return PackedInt32Array(groups[number])


func select_group(number: int) -> void:
	replace(group_members(number))


func add_group(number: int) -> void:
	add(group_members(number))


func remove_group(number: int) -> void:
	remove(group_members(number))


func stored_groups() -> Array:
	return groups.map(func(group: Array) -> Array: return group.duplicate())


func restore_groups(stored: Array) -> void:
	for i in mini(stored.size(), groups.size()):
		groups[i] = stored[i].map(func(id: Variant) -> int: return int(id))
	groups_changed.emit()


func break_group(number: int) -> void:
	groups[number] = []
	groups_changed.emit()
