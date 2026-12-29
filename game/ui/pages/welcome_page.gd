class_name WelcomePage
extends Page
## Greets those who start the game for the first time.


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("welcome.title"), Vector2(760, 0))
	var words := Look.rich(Texts.of("welcome.text"), 19)
	words.custom_minimum_size.x = 716
	body.add_child(words)
	var line := LineEdit.new()
	line.text = MatchSetup.my_name()
	line.max_length = 24
	line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.text_changed.connect(func(text: String) -> void: Settings.put("player_name", text.strip_edges()))
	body.add_child(Look.row([Look.label(Texts.of("options.player_name"), 18, Look.GOLD, Look.bold), line], 14))
	var tutorial := Look.button(Texts.of("welcome.tutorial"), func() -> void: Main.app.start_map("tutorials/introductory_tutorial", {"CheatsEnabled": true}), "tutorial")
	var go := Look.button(Texts.of("welcome.go"), func() -> void: windows.close(), "play")
	body.add_child(Look.row([Look.space(), tutorial, go], 12))
	Settings.put("welcomed", true)
