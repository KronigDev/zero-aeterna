class_name AccountPage
extends Page
## The own account: password, recovery code, what is stored, and its end.

var _online: Online
var _said := Look.rich("", 17)


func _init(for_windows: Windows, online: Online) -> void:
	super(for_windows, Texts.of("lobby.account"), Vector2(680, 0))
	_online = online
	body.add_child(Look.label(Texts.of("lobby.account.name") % online.my_name(), 19, Look.GOLD, Look.bold))
	var fields: Array[LineEdit] = []
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 8)
	for part: String in ["old_password", "new_password", "again"]:
		var line := LineEdit.new()
		line.secret = true
		line.max_length = 128
		line.custom_minimum_size.x = 380
		line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(Look.label(Texts.of("lobby.field." + part), 17, Look.MUTED))
		grid.add_child(line)
		fields.append(line)
	body.add_child(grid)
	body.add_child(Look.row([Look.space(), Look.button(Texts.of("lobby.account.change"), func() -> void:
		if fields[1].text.length() < 8 or fields[1].text.to_lower() == online.my_name().to_lower():
			_said.text = Describe.bad(Texts.of("lobby.no.weak"))
		elif fields[1].text != fields[2].text:
			_said.text = Describe.bad(Texts.of("lobby.no.different"))
		else:
			online.say({"do": "password", "old": fields[0].text, "new": fields[1].text})
			for line in fields:
				line.clear(), "locked")]))
	_said.custom_minimum_size = Vector2(620, 26)
	body.add_child(_said)
	body.add_child(HSeparator.new())
	for entry: Array in [["code", "history", _new_code], ["papers", "info", func() -> void: windows.cover(EntryPage.PaperPage.new(windows, online, "service"))], ["data", "save", func() -> void: online.say({"do": "data"})], ["logout", "exit", _log_out], ["delete", "cancel", _delete]]:
		var button := Look.button(Texts.of("lobby.account." + entry[0]), entry[2], entry[1])
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		Tips.attach(button, Texts.of("lobby.account.%s.tip" % entry[0]))
		body.add_child(button)
	online.told.connect(_on_told)


func _on_told(message: Dictionary) -> void:
	match message.is:
		"account" when message.what == "password":
			_said.text = Describe.good(Texts.of("lobby.account.changed"))
		"account":
			windows.cover(CodePage.new(windows, _online))
		"no" when message.to in ["account", "password", "new_code", "delete", "data"]:
			_said.text = Describe.bad(Texts.of("lobby.no." + message.why))
		"data":
			var folder := OS.get_system_dir(OS.SYSTEM_DIR_DOCUMENTS)
			var path := folder.path_join(("zero-aeterna-%s.json" % _online.my_name()).validate_filename())
			var file := FileAccess.open(path, FileAccess.WRITE)
			if file:
				file.store_string(JSON.stringify(message.data, "\t"))
				_said.text = Describe.good(Texts.of("lobby.account.data.saved") % path)
			else:
				_said.text = Describe.bad(Texts.of("lobby.account.data.failed") % path)


func _new_code() -> void:
	windows.ask_text(Texts.of("lobby.account.code"), "", func(password: String) -> void: _online.say({"do": "new_code", "password": password}), Callable(), Texts.of("lobby.account.code.ask"), true, 128)


func _delete() -> void:
	windows.ask_text(Texts.of("lobby.account.delete"), "", func(password: String) -> void: _online.say({"do": "delete", "password": password}), Callable(), Describe.bad(Texts.of("lobby.account.delete.ask")), true, 128)


func _log_out() -> void:
	windows.close_all()
	_online.logout()
	Main.app.open_lobby()


## Shows the code with which one gets back into the account.
class CodePage extends Page:
	func _init(for_windows: Windows, online: Online) -> void:
		super(for_windows, Texts.of("lobby.code"), Vector2(640, 0))
		var code := online.recovery
		online.recovery = ""
		close_button.visible = false
		var words := Look.rich(Texts.of("lobby.code.about") % ("[b]%s[/b]" % online.my_name()), 18)
		words.custom_minimum_size.x = 580
		body.add_child(words)
		var shown := LineEdit.new()
		shown.text = code
		shown.editable = false
		shown.selecting_enabled = true
		shown.alignment = HORIZONTAL_ALIGNMENT_CENTER
		shown.add_theme_font_size_override("font_size", 26)
		shown.add_theme_color_override("font_uneditable_color", Look.GOLD)
		body.add_child(shown)
		var said := Look.rich("", 16)
		body.add_child(said)
		body.add_child(Look.row([
			Look.button(Texts.of("lobby.code.copy"), func() -> void:
				DisplayServer.clipboard_set(code)
				said.text = Describe.good(Texts.of("lobby.code.copied")), "history"),
			Look.space(), Look.button(Texts.of("lobby.code.done"), func() -> void: windows.close(), "check")], 12))
