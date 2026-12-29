class_name LanguagePage
extends Page
## Choice of the language.


func _init(for_windows: Windows) -> void:
	super(for_windows, "Sprache · Language", Vector2(420, 0))
	for entry: Array in [["", "options.language.system"], ["de", "Deutsch"], ["en", "English"]]:
		var button := Look.button(Texts.of(entry[1]), func() -> void:
			Settings.put("language", entry[0])
			Texts.use_language(entry[0])
			windows.close_all()
			Main.app.language_changed())
		button.toggle_mode = true
		button.button_pressed = str(Settings.value("language")) == entry[0]
		body.add_child(button)
