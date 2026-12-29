class_name CreditsPage
extends Page
## Who made this and what it is based on.


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("menu.credits"), Vector2(900, 0))
	var words := Look.rich(FileAccess.get_file_as_string("res://texts/credits_%s.txt" % ("de" if Texts.german() else "en")), 17)
	words.add_theme_font_override("normal_font", Look.prose)
	words.mouse_filter = Control.MOUSE_FILTER_PASS
	words.meta_clicked.connect(func(link: Variant) -> void: OS.shell_open(str(link)))
	body.add_child(Page.scroll(words, 600))
