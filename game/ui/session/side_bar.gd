class_name SideBar
extends Control
## Heroes and relics, running research and the ten groups along the left edge.

var _hud: Hud
var _heroes := HBoxContainer.new()
var _research := VBoxContainer.new()
var _groups := VBoxContainer.new()
var _hero_slots: Array[Slot] = []
var _hero_ids: PackedInt32Array = []
var _hero_health := {}
var _research_slots: Array[Slot] = []
var _running: Array[Dictionary] = []
var _group_slots: Array[Slot] = []
## Buildings with nothing to do.
var _idle := Slot.new(44)
var _free: PackedInt32Array = []
var _last_free := 0


func _init(hud: Hud) -> void:
	_hud = hud
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	make_room()
	_heroes.add_theme_constant_override("separation", 3)
	_research.add_theme_constant_override("separation", 3)
	_groups.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	_groups.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_groups.grow_vertical = Control.GROW_DIRECTION_BOTH
	_groups.offset_right = -6
	_groups.offset_left = -6
	_groups.add_theme_constant_override("separation", 3)
	for box: Control in [_heroes, _research, _groups]:
		box.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(box)
	for i in 6:
		var slot := Slot.new(60)
		slot.visible = false
		slot.pressed.connect(_pick_hero.bind(i))
		Tips.attach(slot, _explain_hero.bind(i))
		_heroes.add_child(slot)
		_hero_slots.append(slot)
	make_room()
	_idle.visible = false
	_idle.show_sign("buildings")
	_idle.pressed.connect(func() -> void:
		if not _free.is_empty():
			_last_free = _free[(_free.find(_last_free) + 1) % _free.size()]
			_hud.session.selection.replace([_last_free])
			_hud.session.look_at_object(_last_free))
	_idle.pressed_right.connect(func() -> void: _hud.session.selection.replace(_free))
	Tips.attach(_idle, func() -> String: return Describe.command("idle_buildings"))
	_research.add_child(_idle)
	for i in 10:
		var slot := Slot.new(44)
		slot.visible = false
		slot.pressed.connect(func() -> void:
			_hud.session.selection.replace([_running[i].id])
			_hud.session.look_at_object(_running[i].id))
		Tips.attach(slot, _explain_research.bind(i))
		_research.add_child(slot)
		_research_slots.append(slot)
	for i in 10:
		var slot := Slot.new(44)
		slot.visible = false
		slot.key = str((i + 1) % 10)
		slot.pressed.connect(_pick_group.bind(i))
		slot.pressed_right.connect(func() -> void: _hud.session.selection.break_group(i))
		Tips.attach(slot, func() -> String: return Describe.command("group") % str((i + 1) % 10))
		_groups.add_child(slot)
		_group_slots.append(slot)


## Whoever only watches has the table of all players at the top left.
func make_room() -> void:
	var from: float = Hud.TOP + (50.0 + 24.0 * _hud.session.game.player_count() if _hud.table else 8.0)
	var large := 60.0 * Settings.number("hero_size")
	for slot in _hero_slots:
		slot.custom_minimum_size = Vector2(large, large)
	_heroes.position = Vector2(8, from)
	_heroes.reset_size()
	_research.position = Vector2(8, from + large + 8)


func refresh() -> void:
	_refresh_heroes()
	_refresh_research()
	_refresh_idle()
	refresh_groups()


func _refresh_heroes() -> void:
	var game: Node = _hud.session.game
	_hero_ids = game.own("Hero", false)
	_hero_ids.append_array(game.own("Relic", false))
	for i in _hero_slots.size():
		var slot := _hero_slots[i]
		var facts: Dictionary = _hud.session.facts(_hero_ids[i]) if i < _hero_ids.size() else {}
		slot.visible = not facts.is_empty()
		if not slot.visible:
			continue
		slot.show_portrait(facts.actor, _hud.colour_of(facts.owner))
		var share: float = facts.health / maxf(facts.get("max_health", 1.0), 1.0)
		slot.health = share if facts.has("max_health") else -1.0
		var points: PackedFloat32Array = facts.get("capture", PackedFloat32Array())
		var held: Array = []
		if not points.is_empty() and facts.get("capture_points", 0.0) > 0.0 and facts.owner < points.size():
			held.append([points[facts.owner] / facts.capture_points, _hud.colour_of(facts.owner)])
			for player in points.size():
				if player != facts.owner and points[player] > 0.0:
					held.append([points[player] / facts.capture_points, _hud.colour_of(player)])
			share += held[0][0]
		slot.held = held
		slot.chosen = _hud.session.selection.has(_hero_ids[i])
		# The picture flashes when the hero is wounded or somebody takes the relic away.
		var before: float = _hero_health.get(_hero_ids[i], share)
		if share < before - 0.001:
			var tween := slot.create_tween()
			slot.modulate = Color(1.9, 0.6, 0.5)
			tween.tween_property(slot, "modulate", Color.WHITE, 0.5)
		_hero_health[_hero_ids[i]] = share


func _pick_hero(at: int) -> void:
	var id := _hero_ids[at]
	if Hotkeys.pressed("selection.add"):
		_hud.session.selection.add([id])
		return
	if _hud.session.selection.has(id) and _hud.session.selection.ids.size() == 1:
		_hud.session.look_at_object(id)
	_hud.session.selection.replace([id])


func _explain_hero(at: int) -> String:
	if at >= _hero_ids.size():
		return ""
	var facts: Dictionary = _hud.session.facts(_hero_ids[at])
	if facts.is_empty():
		return ""
	var lines: PackedStringArray = [Describe.heading(facts)]
	if facts.has("max_health"):
		lines.append("%s%d / %d" % [Describe.label("health"), ceili(facts.health), ceili(facts.max_health)])
	var points: PackedFloat32Array = facts.get("capture", PackedFloat32Array())
	if facts.has("capture_points") and facts.owner < points.size():
		lines.append("%s%d / %d" % [Describe.label("sum.capture"), ceili(points[facts.owner]), ceili(facts.capture_points)])
	lines.append_array([Describe.attacks(facts), Describe.resistance(facts)])
	if facts.get("tooltip", "") != "":
		lines.append(Texts.of(facts.tooltip))
	lines.append_array(Describe.auras(facts))
	return Describe.tidy(lines)


func _refresh_research() -> void:
	_running.clear()
	if _hud.session.game.viewer() > 0 and not _hud.session.me().running.is_empty():
		for id: int in _hud.session.game.own("Structure", false):
			for batch: Dictionary in _hud.session.facts(id).get("queue", []):
				if batch.has("technology") and (batch.started or batch.paused):
					_running.append({"id": id, "batch": batch})
	for i in _research_slots.size():
		var slot := _research_slots[i]
		slot.visible = i < _running.size()
		if slot.visible:
			var batch: Dictionary = _running[i].batch
			slot.show_picture(Pictures.technology(batch.icon), Slot.State.LOCKED if batch.paused else Slot.State.NORMAL, 1.0 - batch.left / maxf(batch.total, 0.001))
			slot.badge = Pictures.sign_of("pause") if batch.paused else null
			slot.count = Texts.clock(batch.left)


func _refresh_idle() -> void:
	var which := int(Settings.number("idle_buildings"))
	_free.clear()
	if which > 0 and not _hud.session.watching:
		for id: int in _hud.session.game.own("Barracks Stable Range ElephantStable Arsenal Fortress Dock Embassy" if which == 1 else "Structure", false):
			var facts := _hud.session.facts(id)
			if not facts.has("site") and facts.get("queue", []).is_empty() and not facts.get("trains", PackedStringArray()).is_empty():
				_free.append(id)
	_idle.visible = not _free.is_empty()
	_idle.count = str(_free.size())


func _explain_research(at: int) -> String:
	if at >= _running.size():
		return ""
	var batch: Dictionary = _running[at].batch
	return "[b]%s[/b]\n%s" % [Describe._tint(Texts.of(batch.title), Look.GOLD), Texts.of("queue.left") % Texts.clock(batch.left)] + ("\n" + Texts.of("queue.paused") if batch.paused else "")


func refresh_groups() -> void:
	var selection: Selection = _hud.session.selection
	for i in _group_slots.size():
		var slot := _group_slots[i]
		slot.visible = not selection.groups[i].is_empty()
		if not slot.visible:
			continue
		var members := selection.group_members(i)
		slot.visible = not members.is_empty()
		if not slot.visible:
			continue
		# The most frequent kind stands for the group.
		var counts := {}
		var best := {}
		var health := 0.0
		for id in members:
			var facts: Dictionary = _hud.session.stage.glance(id)
			if facts.is_empty():
				facts = _hud.session.facts(id)
			var number: int = counts.get(facts.get("actor", ""), 0) + 1
			counts[facts.get("actor", "")] = number
			if best.is_empty() or number > counts.get(best.actor, 0):
				best = facts
			health += facts.get("health", 1.0) if facts.has("act") else 1.0
		slot.show_portrait(best.get("actor", ""), _hud.colour_of(_hud.session.game.viewer()))
		slot.count = str(members.size())
		slot.health = health / members.size()


func _pick_group(at: int) -> void:
	var selection: Selection = _hud.session.selection
	if Hotkeys.pressed("selection.add"):
		selection.add_group(at)
		return
	var members := selection.group_members(at)
	if PackedInt32Array(selection.ids) == members and not members.is_empty():
		_hud.session.look_at_object(members[0])
	selection.select_group(at)
