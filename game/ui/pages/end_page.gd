class_name EndPage
extends Page
## The match is over for the player: how it ended and what to do now.

const NUMBERS: Array[Array] = [["end.time", "time"], ["summary.score", "experience"], ["end.killed", "attack"], ["end.lost", "resign"], ["end.razed", "crush"], ["end.gathered", "loot"]]


func _init(for_windows: Windows, won: bool, reason: String) -> void:
	super(for_windows, Texts.of("end.won" if won else "end.lost_match"), Vector2(640, 0))
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	heading.add_theme_font_size_override("font_size", 52)
	heading.add_theme_color_override("font_color", Look.GOLD if won else Color("d9644a"))
	close_button.visible = false
	body.add_theme_constant_override("separation", 20)
	var words := Look.label(_why(won, reason), 20)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.custom_minimum_size.x = 580
	body.add_child(words)
	body.add_child(_numbers())
	var others := _others_play()
	if others:
		var hint := Look.label(Texts.of("end.others"), 17, Look.MUTED)
		hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		body.add_child(hint)
	var row := Look.row([], 12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(Look.button(Texts.of("end.stay"), func() -> void: windows.close(), "eye"))
	row.add_child(Look.button(Texts.of("end.summary"), func() -> void: windows.open_above("summary", SummaryPage.new(windows), windows.show_end.bind(won, reason)), "summary"))
	if not session.online:
		row.add_child(Look.button(Texts.of("menu.again"), func() -> void: hud.wants_again.emit(), "replay"))
	if not others:
		row.add_child(Look.button(Texts.of("end.leave"), func() -> void: hud.left_match.emit(), "exit"))
	body.add_child(row)


## The host must not go as long as other people play, because their match would be over too.
func _others_play() -> bool:
	if session.net == null or not session.net.hosts():
		return false
	return session.net.people.values().any(func(p: Dictionary) -> bool: return p.who != session.net.my_id and p.here and p.number > 0 and session.game.player(p.number).state == "active")


func _why(won: bool, reason: String) -> String:
	var key := "reason.%s%s" % ["won." if won else "", reason]
	var words := Texts.of(key)
	return words if words != key else Texts.of("news.won.own" if won else "news.defeated.own")


func _numbers() -> Control:
	var data := SummaryPage.collect(session)
	var entry: Dictionary = data.history[maxi(session.mine, 1)][-1]
	var totals: Dictionary = entry.totals
	var gathered: float = totals.gathered.reduce(func(a: float, b: float) -> float: return a + b, 0.0)
	var values := [Texts.clock(data.seconds), str(SummaryPage.score(entry)[0]), str(SummaryPage.count(entry, "killed", "Unit")), str(SummaryPage.count(entry, "lost_units", "Unit")), str(SummaryPage.count(entry, "destroyed", "Structure") + SummaryPage.count(entry, "captured_buildings", "Structure")), str(int(gathered))]
	var grid := GridContainer.new()
	grid.columns = 6
	grid.add_theme_constant_override("h_separation", 6)
	for i in NUMBERS.size():
		var box := VBoxContainer.new()
		box.custom_minimum_size.x = 112
		box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		box.add_theme_constant_override("separation", 2)
		var sign := TextureRect.new()
		sign.texture = Pictures.sign_of(NUMBERS[i][1])
		sign.custom_minimum_size = Vector2(34, 34)
		sign.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		sign.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		sign.modulate = Look.GOLD
		box.add_child(sign)
		for part: Label in [Look.label(values[i], 22, Look.CREAM, Look.bold), Look.label(Texts.of(NUMBERS[i][0]), 14, Look.MUTED)]:
			part.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			part.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			box.add_child(part)
		grid.add_child(box)
	return grid
