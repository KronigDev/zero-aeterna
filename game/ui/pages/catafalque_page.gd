class_name CatafalquePage
extends Page
## The carts with the remains of heroes that every people has, and what they give to those who hold them.


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("menu.catafalques"), Vector2(1080, 0))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 26)
	grid.add_theme_constant_override("v_separation", 14)
	body.add_child(Page.scroll(grid, 620))
	for civ in Civs.playable():
		var name := "units/%s/catafalque" % civ
		var facts := Lexicon.kind(name, civ)
		if facts.is_empty():
			continue
		var emblem := TextureRect.new()
		emblem.texture = Pictures.emblem(civ)
		emblem.custom_minimum_size = Vector2(52, 52)
		emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		emblem.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		emblem.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		var words := Look.rich("[font_size=19][color=#%s]%s[/color][/font_size]\n%s" % [Look.GOLD.to_html(false), Describe.names(facts)[0], "\n".join(Describe.auras(facts))], 16)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var slot := ViewerPage.make_slot(windows, name, civ, false, Color("2f62c0"), 64)
		slot.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		var row := Look.row([emblem, slot, words], 12)
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.custom_minimum_size.x = 490
		grid.add_child(row)
