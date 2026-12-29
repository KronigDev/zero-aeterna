class_name CivPage
extends Page
## History and peculiarities of a people: bonuses, heroes, special buildings and technologies.

var _civs := OptionButton.new()
var _content := VBoxContainer.new()


func _init(for_windows: Windows, civ: String) -> void:
	super(for_windows, Texts.of("menu.civinfo"), Vector2(1100, 0))
	_civs.focus_mode = Control.FOCUS_NONE
	for code in Civs.playable():
		_civs.add_item(Civs.name_of(code))
		_civs.set_item_metadata(-1, code)
		if code == civ:
			_civs.select(_civs.item_count - 1)
	_civs.item_selected.connect(func(_at: int) -> void: _write())
	body.add_child(Look.row([_civs, Look.button(Texts.of("top.structree"), func() -> void: windows.open("structree", TreePage.new(windows, _civs.get_item_metadata(_civs.selected)), true, true), "tree")]))
	_content.add_theme_constant_override("separation", 12)
	body.add_child(Page.scroll(_content, 640))
	_write()


func _write() -> void:
	Look.clear(_content)
	var civ: String = _civs.get_item_metadata(_civs.selected)
	var facts := Civs.facts(civ)
	var emblem := TextureRect.new()
	emblem.texture = Pictures.emblem(civ)
	emblem.custom_minimum_size = Vector2(150, 150)
	emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	emblem.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	emblem.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	var history := Look.rich("[font_size=28][b]%s[/b][/font_size]\n%s" % [Describe._tint(Civs.name_of(civ), Look.GOLD), Texts.of(Civs.about(civ).get("history", "")).replace("\\n", "\n")], 17)
	history.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	history.add_theme_font_override("normal_font", Look.prose)
	_content.add_child(Look.row([emblem, history], 18))
	for section: Array in [["civ.bonuses", "CivBonuses"], ["civ.team_bonuses", ""]]:
		var lines: PackedStringArray = []
		if section[1] == "":
			for aura: Dictionary in Civs.about(civ).get("auras", []):
				lines.append(Describe.aura_name(aura) + Texts.of(aura.description))
		for bonus: Dictionary in facts.get(section[1], []):
			lines.append("[b]%s[/b]  %s\n[i]%s[/i]" % [Describe._tint(Texts.of(bonus.Name), Look.GOLD), Texts.of(bonus.get("Description", "")), Describe.faint(Texts.of(bonus.get("History", "")))])
		if not lines.is_empty():
			_content.add_child(Look.label(Texts.of(section[0]), 21, Look.GOLD, Look.head))
			_content.add_child(Look.rich("\n".join(lines), 16))
	var tree := Lexicon.tree(civ)
	var heroes: Array[String] = []
	var special: Array[String] = []
	var techs: Array[String] = []
	for name: String in tree.units:
		if "Hero" in Lexicon.kind(name, civ).get("classes", PackedStringArray()):
			heroes.append(name)
	# Special is what only this people has.
	for list: Array in [[tree.buildings, special, "buildings"], [tree.technologies, techs, "technologies"]]:
		for name: String in list[0]:
			var shared := false
			for other in Civs.playable():
				if other != civ and not _related(Civs.facts(other), facts):
					shared = shared or Lexicon.tree(other)[list[2]].has(name.replace("/" + civ + "/", "/" + other + "/"))
			if not shared:
				(list[1] as Array).append(name)
	_section("civ.heroes", heroes, false, civ)
	_section("civ.buildings", special, false, civ)
	_section("civ.technologies", techs, true, civ)


## Peoples of the same culture share most of what they have.
func _related(one: Dictionary, other: Dictionary) -> bool:
	var cultures := func(facts: Dictionary) -> Array:
		var culture: Variant = facts.get("Culture", [])
		return culture if culture is Array else [culture]
	var others: Array = cultures.call(other)
	return (cultures.call(one) as Array).any(func(c: Variant) -> bool: return c in others)


func _section(title: String, names: Array[String], technologies: bool, civ: String) -> void:
	if names.is_empty():
		return
	_content.add_child(Look.label(Texts.of(title), 21, Look.GOLD, Look.head))
	for name in names:
		var facts := Lexicon.technology(name, civ) if technologies else Lexicon.kind(name, civ)
		var slot := ViewerPage.make_slot(windows, name, civ, technologies, Color("2f62c0"), 72)
		slot.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		var both := Describe.names(facts)
		var lines: PackedStringArray = ["[b]%s[/b]  [i]%s[/i]" % [Describe._tint(both[0], Look.GOLD), Describe.faint(both[1])]]
		if facts.get("history", facts.get("description", "")) != "":
			lines.append("[i]%s[/i]" % Describe.faint(Texts.of(facts.get("history", facts.get("description", "")))))
		if facts.tooltip != "":
			lines.append(Texts.of(facts.tooltip))
		if not technologies:
			lines.append_array(Describe.auras(facts))
		var words := Look.rich(Describe.tidy(lines), 16)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_content.add_child(Look.row([slot, words], 14))
