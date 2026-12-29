class_name ViewerPage
extends Page
## Everything about a single unit, building or technology.

var _civ := ""


func _init(for_windows: Windows, name: String, civ: String, is_technology: bool) -> void:
	super(for_windows, "", Vector2(820, 0))
	_civ = civ if civ != "" and civ != "gaia" else "athen"
	_show(name, is_technology)


func _show(name: String, is_technology: bool) -> void:
	Look.clear(body)
	var facts := Lexicon.technology(name, _civ) if is_technology else Lexicon.kind(name, _civ)
	if facts.is_empty():
		heading.text = name
		return
	if not is_technology and Civs.all().has(facts.civ):
		_civ = facts.civ
	var both := Describe.names(facts)
	heading.text = both[0]
	var picture := Slot.new(150)
	picture.usable = false
	if is_technology:
		picture.show_picture(Pictures.technology(facts.icon))
	else:
		picture.show_portrait(facts.actor, _colour())
	picture.usable = false
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	var lines: PackedStringArray = []
	if both[1] != "":
		lines.append("[i]%s[/i]" % Describe.faint(both[1]))
	if is_technology:
		lines.append(Describe.price(facts.cost, PackedFloat32Array(), 0, facts.time))
		if facts.requirement_text != "":
			lines.append(Describe._tint(Texts.of(facts.requirement_text), Look.WARN))
		lines.append("[i]%s[/i]" % Texts.of(facts.description) if facts.description != "" else "")
		lines.append(Texts.of(facts.tooltip))
	else:
		lines.append(Describe.classes(facts))
		lines.append(Describe.price(facts.get("cost", PackedFloat32Array()), PackedFloat32Array(), facts.get("population", 0), facts.get("time", 0.0)))
		lines.append_array(Describe.values(facts))
	var words := Look.rich(Describe.tidy(lines), 16)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var content := Look.column([Look.row([picture, words], 18)], 12)
	if not is_technology:
		var more: PackedStringArray = [Texts.of(facts.tooltip)]
		if facts.get("history", "") != "":
			more.append("[i]%s[/i]" % Describe.faint(Texts.of(facts.history)))
		more.append_array(Describe.auras(facts))
		var text := Describe.tidy(more)
		if text != "":
			content.add_child(Look.rich(text, 16))
	var tree := Lexicon.tree(_civ)
	if is_technology:
		_row(content, "viewer.researched_by", tree.technologies.get(name, PackedStringArray()), false)
	else:
		_row(content, "viewer.built_by", tree.buildings.get(name, PackedStringArray()), false)
		_row(content, "viewer.trained_by", tree.units.get(name, PackedStringArray()), false)
		_row(content, "viewer.trains", facts.get("trains", PackedStringArray()), false)
		_row(content, "viewer.builds", facts.get("builds", PackedStringArray()), false)
		_row(content, "viewer.changes_to", facts.get("changes_to", PackedStringArray()), false)
		_row(content, "viewer.researches", facts.get("research", PackedStringArray()), true)
	body.add_child(Page.scroll(content, 620))


func _colour() -> Color:
	return hud.colour_of(hud.session.game.viewer()) if hud and hud.session.game.viewer() > 0 else Color("2f62c0")


func _row(content: Control, title: String, names: PackedStringArray, technologies: bool) -> void:
	if names.is_empty():
		return
	content.add_child(Look.label(Texts.of(title), 17, Look.GOLD, Look.bold))
	var row := HFlowContainer.new()
	row.add_theme_constant_override("h_separation", 3)
	row.add_theme_constant_override("v_separation", 3)
	for entry in names:
		for name in entry.split("|") if technologies else PackedStringArray([entry]):
			row.add_child(make_slot(windows, name, _civ, technologies, _colour(), 54, func() -> void: _show(name, technologies)))
	content.add_child(row)


## A picture with explanation that leads to the page of what it shows.
static func make_slot(for_windows: Windows, name: String, civ: String, technology: bool, colour: Color, side := 54, action := Callable()) -> Slot:
	var slot := Slot.new(side)
	var facts := Lexicon.technology(name, civ) if technology else Lexicon.kind(name, civ)
	if technology:
		slot.show_picture(Pictures.technology(facts.get("icon", "")))
	else:
		slot.show_portrait(facts.get("actor", ""), colour)
	if action.is_valid():
		slot.pressed.connect(action)
	else:
		slot.pressed.connect(func() -> void: for_windows.show_technology(name, civ) if technology else for_windows.show_kind(name, civ))
	Tips.attach(slot, func() -> String: return Describe.technology(facts, PackedFloat32Array()) if technology else Describe.kind(facts, facts.get("cost", PackedFloat32Array()), facts.get("time", 0.0), PackedFloat32Array()))
	return slot
