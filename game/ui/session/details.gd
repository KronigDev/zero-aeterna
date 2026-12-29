class_name Details
extends VBoxContainer
## What is known about the selection: a single one with portrait and values, or many as groups.

const GROUPS := 18

var _hud: Hud
var _single := VBoxContainer.new()
var _many := VBoxContainer.new()
var _owner := Look.rich("", 15)
var _portrait := Slot.new(98)
var _name := Look.label("", 19, Look.GOLD, Look.bold)
var _other := Look.label("", 15, Look.MUTED, Look.italic)
var _rank := Look.label("", 15, Look.WARN, Look.bold)
var _health := Gauge.new(17)
var _capture := Gauge.new(17)
var _stock := Gauge.new(17)
var _rise := Gauge.new(9)
var _facts_row := HBoxContainer.new()
var _values := {}
var _headline := Look.label("", 19, Look.GOLD, Look.bold)
var _sum := Gauge.new(15)
var _sum_capture := Gauge.new(15)
var _grid := GridContainer.new()
var _groups: Array[Slot] = []
var _members: Array[Array] = []
var _commands: Commands
var _shown := {}
## Everything the selected ones carry and are worth.
var _sums := {}


func _init(hud: Hud) -> void:
	_hud = hud
	add_theme_constant_override("separation", 3)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_single.add_theme_constant_override("separation", 3)
	_single.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_single.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_single)
	var row := Look.row([_portrait], 10)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_single.add_child(row)
	var texts := Look.column([_owner, _name, _other, _rank], -2)
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for one: Label in [_name, _other]:
		one.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		one.clip_text = true
	_owner.autowrap_mode = TextServer.AUTOWRAP_OFF
	row.add_child(texts)
	_rise.custom_minimum_size = Vector2(60, 9)
	texts.add_child(Look.space(false))
	texts.add_child(_facts_row)
	_facts_row.add_theme_constant_override("separation", 5)
	for name: String in ["values", "carrying", "workers", "arrows", "inside", "orders"]:
		var part := HBoxContainer.new()
		part.add_theme_constant_override("separation", 2)
		part.mouse_filter = Control.MOUSE_FILTER_STOP
		var picture := TextureRect.new()
		picture.custom_minimum_size = Vector2(23, 23)
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		picture.texture = Pictures.sign_of({"values": "attack", "carrying": "back_to_work", "workers": "worker", "arrows": "arrow", "inside": "garrison", "orders": "info"}[name])
		var text := Look.label("", 15, Look.CREAM, Look.bold)
		part.add_child(picture)
		part.add_child(text)
		_facts_row.add_child(part)
		_values[name] = {"box": part, "picture": picture, "text": text}
	Tips.attach(_values.values.box, func() -> String: return Describe.tidy(Describe.values(_shown)))
	Tips.attach(_values.carrying.box, func() -> String: return Texts.of("details.carrying"))
	Tips.attach(_values.workers.box, _explain_workers)
	Tips.attach(_values.arrows.box, func() -> String: return Texts.of("details.arrows"))
	Tips.attach(_values.inside.box, func() -> String: return Texts.of("details.inside"))
	for gauge: Gauge in [_health, _capture, _stock, _rise]:
		_single.add_child(gauge)
	Tips.attach(_health, func() -> String: return Texts.of("details.health") + ((" (+%s/s)" % Texts.number(_shown.get("regeneration", 0.0))) if _shown.get("regeneration", 0.0) > 0.0 else ""))
	Tips.attach(_capture, _explain_capture)
	Tips.attach(_stock, func() -> String: return Texts.of("details.stock"))
	Tips.attach(_rise, func() -> String: return Texts.of("details.rise") % [int(_shown.get("rank_experience", 0.0)), int(_shown.get("promotion", {}).get("experience", 0))])
	Tips.attach(_portrait, _explain)
	_portrait.pressed.connect(func() -> void:
		var id: int = _shown.get("id", 0)
		if _shown.get("moves", false):
			_hud.session.camera.follow(id)
		_hud.session.look_at_object(id))
	_portrait.pressed_right.connect(func() -> void: _hud.windows.show_kind(_shown.kind, _shown.civ))

	_many.add_theme_constant_override("separation", 4)
	_many.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_many.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_many)
	_many.add_child(_headline)
	_headline.mouse_filter = Control.MOUSE_FILTER_STOP
	Tips.attach(_headline, _explain_many)
	_many.add_child(_sum)
	_many.add_child(_sum_capture)
	_grid.columns = 6
	_grid.add_theme_constant_override("h_separation", 3)
	_grid.add_theme_constant_override("v_separation", 3)
	_grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_many.add_child(_grid)
	for i in GROUPS:
		var slot := Slot.new(46)
		slot.visible = false
		slot.pressed.connect(_pick.bind(i, false))
		slot.pressed_right.connect(_pick.bind(i, true))
		Tips.attach(slot, _explain_group.bind(i))
		_grid.add_child(slot)
		_groups.append(slot)
	_commands = Commands.new(_hud)
	add_child(_commands)


func refresh(ids: PackedInt32Array) -> void:
	_single.visible = ids.size() == 1
	_many.visible = ids.size() > 1
	if ids.size() == 1:
		_show_single(_hud.session.facts(ids[0]))
	elif ids.size() > 1:
		_show_many(ids)
	_commands.refresh(ids)


func _show_single(facts: Dictionary) -> void:
	_shown = facts
	if facts.is_empty():
		return
	var colour := _hud.colour_of(facts.owner)
	_portrait.show_portrait(facts.actor, colour)
	_owner.text = _hud.player_tag(facts.owner) if facts.owner > 0 else Describe.faint(Texts.of("Gaia"))
	var effects: PackedStringArray = facts.get("effects", PackedStringArray())
	for effect in effects:
		_owner.text += "  " + Pictures.tag({"Burning": "fire", "Poisoned": "poison"}.get(effect, "warning"), 20) + " " + Describe.bad(Texts.of(effect))
	var names := Describe.names(facts)
	_name.text = names[0]
	_other.text = names[1]
	if facts.get("pack", {}).get("packed", false):
		_other.text = "%s — %s" % [names[1], Texts.of("details.packed")]
	_other.visible = _other.text != ""
	var rank: String = ""
	for one: String in ["Elite", "Advanced"]:
		if one in facts.classes:
			rank = one
			break
	_rank.text = "%s %s" % ["★★" if rank == "Elite" else "★", Texts.of("rank." + rank)] if rank != "" else ""
	_rank.visible = rank != ""

	var most: float = facts.get("max_health", 0.0)
	_health.visible = most > 0.0 and facts.health > 0.0
	if _health.visible:
		var share: float = facts.health / most
		_health.show_parts([[share, Slot.health_colour(share)]], "%d / %d" % [ceili(facts.health), ceili(most)])
	var points: PackedFloat32Array = facts.get("capture", PackedFloat32Array())
	var all: float = facts.get("capture_points", 0.0)
	_capture.visible = not points.is_empty() and all > 0.0
	if _capture.visible:
		_capture.show_parts(_shares(points, all, facts.owner), "%d / %d" % [ceili(points[facts.owner]), ceili(all)])
	var stock: Dictionary = facts.get("stock", {})
	_stock.visible = not stock.is_empty()
	if _stock.visible:
		var resource: String = facts.supply.resource
		var endless := is_inf(stock.amount)
		_stock.show_parts([[1.0 if endless else stock.amount / facts.supply.max, Look.RESOURCE.get(resource, Look.GOLD)]], "%s: %s" % [Texts.of("resource." + resource), "∞" if endless else "%d / %d" % [ceili(stock.amount), ceili(facts.supply.max)]])
	_rise.visible = facts.has("rank_progress") and facts.has("promotion")
	if _rise.visible:
		_rise.show_parts([[facts.rank_progress, Color(0.55, 0.62, 0.95)]])

	_values.values.box.visible = true
	var carrying: Dictionary = facts.get("carrying", facts.get("goods", {}))
	_fact("carrying", carrying.get("amount", 0.0) > 0.0, str(int(carrying.get("amount", 0.0))) if not facts.has("capacities") or facts.has("goods") else "%d/%d" % [carrying.get("amount", 0.0), facts.capacities.get(carrying.get("resource", ""), 0)] if not carrying.is_empty() else "", Pictures.resource(carrying.resource) if not carrying.is_empty() else null)
	var site: Dictionary = facts.get("site", facts.get("repairs", {}))
	if not site.is_empty():
		_fact("workers", true, "%d  %s" % [site.builders, Texts.clock(site.left) if site.left >= 0.0 else ""], Pictures.sign_of("repair"))
	else:
		_fact("workers", not stock.is_empty() and (facts.health <= 0.0 or not facts.supply.kill_first), "%d/%d" % [stock.get("gatherers", 0), stock.get("most", 0)], Pictures.sign_of("worker"))
	_fact("arrows", facts.get("arrow_count", 0) > 0 and facts.has("arrows"), str(facts.get("arrow_count", 0)))
	_fact("inside", facts.has("garrison") and facts.has("occupied"), "%d/%d" % [facts.get("occupied", 0), facts.get("garrison", {}).get("max", 0)])
	_fact("orders", facts.get("orders", 0) > 1, "+%d" % (facts.get("orders", 1) - 1))


func _fact(name: String, shown: bool, text: String, picture: Texture2D = null) -> void:
	var part: Dictionary = _values[name]
	part.box.visible = shown
	if shown:
		part.text.text = text
		if picture:
			part.picture.texture = picture


## Parts of a bar for everybody who holds points; the owner comes first.
func _shares(points: PackedFloat32Array, all: float, owner: int) -> Array:
	var parts := [[points[owner] / all, _hud.colour_of(owner)]]
	for player in points.size():
		if player != owner and points[player] > 0.0:
			parts.append([points[player] / all, _hud.colour_of(player)])
	return parts


func _show_many(ids: PackedInt32Array) -> void:
	var stage: Node3D = _hud.session.stage
	var kinds := {}
	var order: Array[String] = []
	var health := 0.0
	var most := 0.0
	var points: PackedFloat32Array = []
	var all := 0.0
	var owner := 0
	_sums = {"carrying": {}, "loot": [0.0, 0.0, 0.0, 0.0], "experience": 0.0}
	for id in ids:
		var seen: Dictionary = stage.glance(id)
		if seen.is_empty():
			continue
		owner = seen.owner
		var facts: Dictionary = _hud.session.facts(id)
		# Soldiers of every rank stand together, those of every player apart.
		var sort := "%s %d" % [facts.get("group", seen.kind), seen.owner]
		var group: Array = kinds.get_or_add(sort, [])
		if group.is_empty():
			order.append(sort)
		group.append(id)
		_add_up(facts)
		health += facts.get("health", 0.0)
		most += facts.get("max_health", 0.0)
		var own: PackedFloat32Array = facts.get("capture", PackedFloat32Array())
		if not own.is_empty():
			all += facts.capture_points
			points.resize(maxi(points.size(), own.size()))
			for i in own.size():
				points[i] += own[i]
	_headline.text = Texts.of("details.many") % ids.size()
	_sum.visible = most > 0.0
	if _sum.visible:
		_sum.show_parts([[health / most, Slot.health_colour(health / most)]], "%d / %d" % [ceili(health), ceili(most)])
	_sum_capture.visible = all > 0.0
	if _sum_capture.visible:
		_sum_capture.show_parts(_shares(points, all, owner), "%d / %d" % [ceili(points[owner]), ceili(all)])
	_members.clear()
	for i in GROUPS:
		var slot := _groups[i]
		slot.visible = i < order.size()
		if not slot.visible:
			continue
		var members: Array = kinds[order[i]]
		_members.append(members)
		var first: Dictionary = stage.glance(members[0])
		slot.show_portrait(first.actor, _hud.colour_of(first.owner))
		slot.count = str(members.size()) if members.size() > 1 else ""
		var share := 0.0
		for id: int in members:
			share += stage.glance(id).get("health", 1.0)
		slot.health = share / members.size()


## What all of them carry together, and what whoever kills them gets.
func _add_up(facts: Dictionary) -> void:
	var carrying: Dictionary = facts.get("carrying", facts.get("goods", {}))
	if not carrying.is_empty():
		_sums.carrying[carrying.resource] = _sums.carrying.get(carrying.resource, 0.0) + carrying.amount
	var loot: PackedFloat32Array = facts.get("loot", PackedFloat32Array())
	for i in loot.size():
		_sums.loot[i] += loot[i]
	_sums.experience += facts.get("experience", 0.0)


func _explain_many() -> String:
	var lines: PackedStringArray = []
	var carried := PackedFloat32Array([0, 0, 0, 0])
	for name: String in _sums.get("carrying", {}):
		carried[Describe.RESOURCES.find(name)] = _sums.carrying[name]
	var words := Describe.price(carried)
	if words != "":
		lines.append(Describe.label("sum.carrying") + words)
	words = Describe.price(PackedFloat32Array(_sums.get("loot", [])))
	if _sums.get("experience", 0.0) > 0.0:
		words += "   %s %s" % [Pictures.tag("experience", 18), Describe.amount(_sums.experience)]
	if words != "":
		lines.append(Describe.label("loot") + words)
	return Describe.tidy(lines)


func _pick(at: int, right: bool) -> void:
	var members := PackedInt32Array(_members[at])
	var selection: Selection = _hud.session.selection
	if right or Hotkeys.pressed("deselect_group"):
		selection.remove(members)
	elif Hotkeys.pressed("order_one"):
		selection.replace([members[0]])
	else:
		selection.replace(members)


func _explain_group(at: int) -> String:
	if at >= _members.size():
		return ""
	var facts: Dictionary = _hud.session.facts(_members[at][0])
	return Describe.heading(facts) + "\n" + Describe.faint(Texts.of("details.group.tip"))


func _explain() -> String:
	var lines: PackedStringArray = [Describe.heading(_shown), Describe.classes(_shown)]
	var owner: int = _shown.get("owner", 0)
	if owner > 0 and owner != _hud.session.mine:
		# Which people it is and how far they are.
		var facts: Dictionary = _hud.session.game.player(owner)
		lines.append("%s, %s" % [Texts.of(Civs.facts(facts.civ).get("Name", facts.civ)), Texts.of("phase." + facts.phase)])
	if _shown.get("tooltip", "") != "":
		lines.append(Texts.of(_shown.tooltip))
	lines.append_array(Describe.auras(_shown))
	lines.append(Describe.faint(Texts.of("details.follow" if _shown.get("moves", false) else "details.focus")))
	return Describe.tidy(lines)


func _explain_capture() -> String:
	var text := Texts.of("details.capture")
	var points: PackedFloat32Array = _shown.get("capture", PackedFloat32Array())
	for player in points.size():
		if points[player] > 0.0:
			text += "\n%s: %d" % [_hud.player_tag(player), ceili(points[player])]
	if _shown.get("cut_off", false):
		text += "\n" + Describe.bad(Texts.of("details.cut_off"))
	return text


func _explain_workers() -> String:
	var work: Dictionary = _shown.get("site", _shown.get("repairs", {}))
	if work.is_empty():
		return Texts.of("details.gatherers")
	var name := "build" if _shown.has("site") else "repair"
	if work.builders == 0:
		return "%s\n%s" % [Texts.of("details.builders"), Texts.of("details.%s.first" % name) % roundi(work.with_another)]
	return "%s\n%s\n%s" % [Texts.of("details.builders"), Texts.of("details.%s.left" % name) % Texts.clock(work.left), Texts.of("details.%s.another" % name) % roundi(work.left - work.with_another)]
