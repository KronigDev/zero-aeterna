class_name TreePage
extends Page
## The buildings of a people by phase, each with what it trains and researches, and the units that build them.

const PHASES: PackedStringArray = ["phase_village", "phase_town", "phase_city"]

var _content := VBoxContainer.new()
var _civs := OptionButton.new()
var _history := Look.rich("", 15)
var _emblem := TextureRect.new()


func _init(for_windows: Windows, civ: String) -> void:
	super(for_windows, Texts.of("top.structree"), Vector2(1560, 0))
	_civs.focus_mode = Control.FOCUS_NONE
	for code in Civs.playable():
		_civs.add_item(Civs.name_of(code))
		_civs.set_item_metadata(-1, code)
		if code == civ:
			_civs.select(_civs.item_count - 1)
	_civs.item_selected.connect(func(_at: int) -> void: _draw_tree())
	_emblem.custom_minimum_size = Vector2(92, 92)
	_emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_emblem.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_history.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var head := Look.column([Look.row([_civs, Look.button(Texts.of("menu.civinfo"), func() -> void: windows.open("civinfo", CivPage.new(windows, _civ()), true, true), "history")]), _history])
	head.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(Look.row([_emblem, head], 16))
	_content.add_theme_constant_override("separation", 10)
	body.add_child(Page.scroll(_content, 700))
	_draw_tree()


func _civ() -> String:
	return _civs.get_item_metadata(_civs.selected)


func _draw_tree() -> void:
	Look.clear(_content)
	var civ := _civ()
	_emblem.texture = Pictures.emblem(civ)
	_history.text = Describe.faint(Texts.of(Civs.facts(civ).get("History", "")).replace("\\n", "\n"))
	var tree := Lexicon.tree(civ)
	var colour := Color("2f62c0")
	var by_phase: Array[Array] = [[], [], []]
	for name: String in tree.buildings:
		var facts := Lexicon.kind(name, civ)
		if facts.is_empty():
			continue
		by_phase[facts.phase].append(facts)
	for phase in 3:
		if by_phase[phase].is_empty():
			continue
		_content.add_child(Look.label(Texts.of("phase." + PHASES[phase]), 21, Look.GOLD, Look.head))
		var flow := HFlowContainer.new()
		flow.add_theme_constant_override("h_separation", 8)
		flow.add_theme_constant_override("v_separation", 8)
		for facts: Dictionary in by_phase[phase]:
			flow.add_child(_box(facts, civ, colour))
		_content.add_child(flow)
	_content.add_child(Look.label(Texts.of("tree.builders"), 21, Look.GOLD, Look.head))
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 8)
	flow.add_theme_constant_override("v_separation", 8)
	for name: String in tree.units:
		var facts := Lexicon.kind(name, civ)
		if not facts.get("builds", PackedStringArray()).is_empty() or not facts.get("trains", PackedStringArray()).is_empty():
			flow.add_child(_box(facts, civ, colour))
	_content.add_child(flow)


func _box(facts: Dictionary, civ: String, colour: Color) -> PanelContainer:
	var box := PanelContainer.new()
	box.add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.28), 5, Color(Look.BRONZE, 0.55), 8))
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var head := Look.row([ViewerPage.make_slot(windows, facts.kind, civ, false, colour, 58)], 8)
	var name := Look.label(Describe.names(facts)[0], 16, Look.CREAM, Look.bold)
	var price := Look.rich(Describe.price(facts.get("cost", PackedFloat32Array())), 14)
	price.autowrap_mode = TextServer.AUTOWRAP_OFF
	head.add_child(Look.column([name, price], 0))
	var column := Look.column([head], 5)
	box.add_child(column)
	# Units first, then technologies, a row for every phase in which they become available.
	var rows := {}
	for entry: Array in [["trains", false], ["research", true]]:
		for joined: String in facts.get(entry[0], PackedStringArray()):
			for made in joined.split("|") if entry[1] else PackedStringArray([joined]):
				var about := Lexicon.technology(made, civ) if entry[1] else Lexicon.kind(made, civ)
				if about.is_empty():
					continue
				var phase: int = maxi(about.get("phase", 0), facts.phase)
				(rows.get_or_add(phase, []) as Array).append([made, entry[1]])
	var phases := rows.keys()
	phases.sort()
	for phase: int in phases:
		var flow := GridContainer.new()
		flow.columns = 9
		flow.add_theme_constant_override("h_separation", 2)
		flow.add_theme_constant_override("v_separation", 2)
		for made: Array in rows[phase]:
			flow.add_child(ViewerPage.make_slot(windows, made[0], civ, made[1], colour, 38))
		var label := Look.label("I".repeat(phase + 1), 14, Look.GOLD, Look.head)
		label.custom_minimum_size.x = 22
		column.add_child(Look.row([label, flow], 2))
	return box
