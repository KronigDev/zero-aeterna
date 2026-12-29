class_name ObserverTable
extends PanelContainer
## What all players have, for those who only watch. Players may have it as well, but learn only about their allies.

var _hud: Hud
var _grid := GridContainer.new()
var _cells: Array[Array] = []


func _init(hud: Hud) -> void:
	_hud = hud
	add_theme_stylebox_override("panel", Look.frame("panel", 16, 12.0))
	position = Vector2(8, Hud.TOP + 10)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_grid.columns = 8
	_grid.add_theme_constant_override("h_separation", 12)
	_grid.add_theme_constant_override("v_separation", 3)
	add_child(_grid)
	_grid.add_child(Control.new())
	_grid.add_child(Control.new())
	for name: String in ["population", "food", "wood", "stone", "metal", ""]:
		var sign := TextureRect.new()
		sign.texture = Pictures.sign_of("attack") if name == "" else load(Look.FRAMES + "res_%s.png" % name)
		sign.custom_minimum_size = Vector2(24, 24)
		sign.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		sign.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		_grid.add_child(sign)
	for number: int in range(1, hud.session.game.player_count()):
		var name := Look.button("", func() -> void: _look_at(number))
		name.flat = true
		name.alignment = HORIZONTAL_ALIGNMENT_LEFT
		name.add_theme_font_size_override("font_size", 16)
		for state: String in ["normal", "hover", "pressed", "focus"]:
			name.add_theme_stylebox_override(state, StyleBoxEmpty.new())
		var phase := Look.label("", 15, Look.GOLD)
		var cells: Array = [name, phase]
		_grid.add_child(name)
		_grid.add_child(phase)
		for i in 6:
			var cell := Look.label("", 16)
			cell.custom_minimum_size.x = 58 if i == 0 or i == 5 else 44
			cells.append(cell)
			_grid.add_child(cell)
		_cells.append(cells)
	refresh()


func _look_at(number: int) -> void:
	var session := _hud.session
	for id: int in session.stage.named("civil_centre"):
		if session.game.owner_of(id) == number:
			var place: Vector3 = session.stage.place_of(id)
			session.camera.go_to(place.x, place.z)
			return


func refresh() -> void:
	var game: Node = _hud.session.game
	for i in _cells.size():
		var facts: Dictionary = game.player(i + 1)
		var cells := _cells[i]
		var known: bool = _hud.session.watching or _hud.session.is_friend(i + 1)
		var colour: Color = facts.colour
		(cells[0] as Button).text = Texts.of(facts.name) + (" ★" if facts.state == "won" else " ✝" if facts.state == "defeated" else "")
		(cells[0] as Button).add_theme_color_override("font_color", colour.lightened(0.45) if colour.get_luminance() < 0.35 else colour)
		cells[1].text = {"phase_village": "I", "phase_town": "II", "phase_city": "III"}.get(facts.phase, "")
		cells[2].text = "%d/%d" % [facts.population, facts.limit] if known else "?"
		for r in 4:
			cells[3 + r].text = str(int(facts.resources[r])) if known else "?"
		cells[7].text = "%d : %d" % [facts.kills, facts.losses] if known else "?"
		for cell: Control in cells:
			cell.modulate.a = 0.45 if facts.state == "defeated" else 1.0
