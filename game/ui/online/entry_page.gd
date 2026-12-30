class_name EntryPage
extends Page
## The door of the lobby: log in, make an account, or choose a new password with the code that belongs to it.

const WAYS: PackedStringArray = ["login", "register", "recover"]

var _online: Online
var _way := "login"
var _tabs := HBoxContainer.new()
var _name := LineEdit.new()
var _code := LineEdit.new()
var _password := LineEdit.new()
var _again := LineEdit.new()
var _remember := CheckBox.new()
var _accept := CheckBox.new()
var _papers := HBoxContainer.new()
var _said := Look.rich("", 17)
var _go: Button
var _server := Look.label("", 15, Look.MUTED)
var _rows := {}
var _waits := false


func _init(for_windows: Windows, online: Online) -> void:
	super(for_windows, Texts.of("lobby.title"), Vector2(660, 0))
	_online = online
	_tabs.add_theme_constant_override("separation", 8)
	for way in WAYS:
		var button := Look.button(Texts.of("lobby.way." + way), _use.bind(way))
		button.toggle_mode = true
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_tabs.add_child(button)
	body.add_child(_tabs)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 8)
	for entry: Array in [["name", _name, 20], ["code", _code, 40], ["password", _password, 128], ["again", _again, 128]]:
		var words := Look.label(Texts.of("lobby.field." + entry[0]), 17, Look.MUTED)
		var line: LineEdit = entry[1]
		line.max_length = entry[2]
		line.secret = entry[0] in ["password", "again"]
		line.custom_minimum_size.x = 400
		line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.text_changed.connect(func(_text: String) -> void: _check())
		line.text_submitted.connect(func(_text: String) -> void: _press())
		grid.add_child(words)
		grid.add_child(line)
		_rows[entry[0]] = [words, line]
	body.add_child(grid)
	Tips.attach(_code, Texts.of("lobby.code.tip"))
	_remember.text = Texts.of("lobby.remember")
	_remember.button_pressed = Settings.on("lobby_remember")
	_remember.toggled.connect(func(on: bool) -> void: Settings.put("lobby_remember", on))
	Tips.attach(_remember, Texts.of("lobby.remember.tip"))
	body.add_child(_remember)
	_papers.add_theme_constant_override("separation", 10)
	for part: String in ["service", "rules", "privacy"]:
		_papers.add_child(Look.button(Texts.of("lobby.paper." + part), func() -> void: windows.cover(PaperPage.new(windows, _online, part)), "history"))
	body.add_child(_papers)
	_accept.text = Texts.of("lobby.accept")
	_accept.toggled.connect(func(_on: bool) -> void: _check())
	body.add_child(_accept)
	_said.custom_minimum_size = Vector2(600, 52)
	body.add_child(_said)
	_go = Look.button("", _press, "play")
	_go.custom_minimum_size = Vector2(230, 48)
	var change := Look.button(Texts.of("lobby.server.change"), _ask_server, "settings")
	Tips.attach(change, Texts.of("lobby.server.tip"))
	_server.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_server.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	body.add_child(Look.row([change, _server, _go], 12))
	_name.text = _online.stored_login().get("name", str(Settings.value("lobby_name")))
	_online.changed.connect(_on_changed)
	_online.told.connect(_on_told)
	_online.doubted.connect(_on_doubted)
	_use("login")


func _ready() -> void:
	_show_server()
	if Online.chosen_server() == "":
		_say(Texts.of("lobby.no_server"))
	elif not _online.farewell.is_empty():
		_say_farewell()
	elif _online.stored_login().has("token") and _online.state == Online.State.OFF:
		_wait(Texts.of("lobby.logging_in"))
		_online.login_again()
	Look.focus.call_deferred(_password if _name.text != "" else _name)


func _exit_tree() -> void:
	# Whoever closes the page before being inside does not want to be connected.
	if is_queued_for_deletion() and not _online.inside():
		_online.close()


func _use(way: String) -> void:
	_way = way
	for i in WAYS.size():
		(_tabs.get_child(i) as Button).set_pressed_no_signal(WAYS[i] == way)
	for part: Control in _rows.code:
		part.visible = way == "recover"
	for part: Control in _rows.again:
		part.visible = way != "login"
	(_rows.password[0] as Label).text = Texts.of("lobby.field.password" if way == "login" else "lobby.field.new_password")
	_accept.visible = way == "register"
	_papers.visible = way == "register"
	_go.text = Texts.of("lobby.go." + way)
	_waits = false
	_say(_no_server())
	if way == "register" and is_inside_tree() and _online.terms.is_empty() and Online.chosen_server() != "":
		_online.ask_terms()
	_check()


func _ask_server() -> void:
	windows.ask_text(Texts.of("lobby.server"), str(Settings.value("lobby_server")) if str(Settings.value("lobby_server")) != "" else Online.chosen_server(), func(text: String) -> void:
		_online.close()
		_online.terms = {}
		Settings.put("lobby_server", "" if text == Online.home().get("server", "") else text)
		_show_server()
		_say("" if text != "" else Texts.of("lobby.no_server"))
		_waits = false
		_check()
		if _way == "register" and text != "":
			_online.ask_terms(), Callable(), Describe.faint(Texts.of("lobby.server.about")), false, 200)


## Nothing works without a server, and the game brings none.
func _no_server() -> String:
	return Texts.of("lobby.no_server") if Online.chosen_server() == "" else ""


func _show_server() -> void:
	var address := Online.chosen_server()
	_server.text = Texts.of("lobby.server.now") % address if address != "" else ""


## What is wrong with what stands in the fields, or an empty text.
func _objection() -> String:
	if _name.text == "" or _password.text == "":
		return "-"
	if _way == "login":
		return ""
	if RegEx.create_from_string("^(?=.*[A-Za-z])[A-Za-z0-9._-]{3,20}$").search(_name.text) == null:
		return "lobby.no.name"
	if _password.text.length() < 8 or _password.text.to_lower() == _name.text.to_lower():
		return "lobby.no.weak"
	if _again.text != _password.text:
		return "lobby.no.different" if _again.text != "" else "-"
	if _way == "recover":
		return "" if _code.text.strip_edges() != "" else "-"
	return "" if _accept.button_pressed and not _online.terms.is_empty() else "-"


func _check() -> void:
	var problem := _objection()
	_go.disabled = problem != "" or _waits or Online.chosen_server() == ""
	if not _waits and problem not in ["", "-"]:
		_say(Describe.bad(Texts.of(problem)))
	elif not _waits and is_inside_tree():
		_say(_no_server())


func _press() -> void:
	if _go.disabled:
		return
	var name := _name.text.strip_edges()
	Settings.put("lobby_name", name)
	_wait(Texts.of("lobby.logging_in"))
	match _way:
		"login":
			_online.login(name, _password.text, _remember.button_pressed)
		"register":
			_online.register(name, _password.text, _remember.button_pressed)
		"recover":
			_online.recover(name, _code.text, _password.text)


func _wait(text: String) -> void:
	_waits = true
	_go.disabled = true
	_say(Describe.faint(text))


func _say(text: String) -> void:
	_said.text = text


func _say_farewell() -> void:
	_waits = false
	_say(Describe.bad(reason(_online.farewell)))


## Why the connection has ended, in words.
static func reason(farewell: Dictionary) -> String:
	var text := Texts.of("lobby.out." + str(farewell.get("why", "lost")))
	if farewell.get("why", "") == "banned" and farewell.get("until") != null:
		text = Texts.of("lobby.out.banned_until") % LobbyWords.moment(int(farewell.until))
	if str(farewell.get("text", "")) != "":
		text += "\n" + Texts.of("lobby.reason") % str(farewell.text).replace("[", "[lb]")
	return text


func _on_changed(part: String) -> void:
	if part != "state" or not is_inside_tree():
		return
	if _online.inside():
		Main.app.open_lobby()
	elif _online.state == Online.State.OFF and not _online.farewell.is_empty():
		_say_farewell()
		_check.call_deferred()
		_say_farewell.call_deferred()


func _on_told(message: Dictionary) -> void:
	if not is_inside_tree():
		return
	match message.is:
		"no" when message.to in ["login", "register", "recover", "return", "accept", ""]:
			_waits = false
			_check()
			_say(Describe.bad(Texts.of("lobby.no." + message.why)))
		"terms":
			_check()
		"terms_needed":
			_wait(Texts.of("lobby.terms.new"))
			windows.cover(PaperPage.new(windows, _online, "service", true))


func _on_doubted(print: String, other: bool) -> void:
	windows.question(Texts.of("lobby.trust.title"), Texts.of("lobby.trust.other" if other else "lobby.trust") % ["[b]%s[/b]" % _online.server, "\n[code]%s[/code]\n" % print], [["lobby.trust.yes", _online.trust], ["ask.cancel", _online.distrust]])


## Terms of service, rules and privacy policy in the language of the player.
class PaperPage extends Page:
	var _online: Online
	var _tabs := TabContainer.new()
	var _first: String

	func _init(for_windows: Windows, online: Online, first: String, decide := false) -> void:
		super(for_windows, Texts.of("lobby.papers"), Vector2(980, 0))
		_online = online
		_first = first
		_tabs.custom_minimum_size.y = 560
		body.add_child(_tabs)
		if decide:
			close_button.visible = false
			var yes := Look.button(Texts.of("lobby.terms.accept"), func() -> void:
				online.say({"do": "accept", "terms": online.terms.get("version", "")})
				windows.close(), "check")
			var no := Look.button(Texts.of("lobby.terms.refuse"), func() -> void:
				windows.close()
				online.logout()
				windows.close(), "cancel")
			body.add_child(Look.row([Look.space(), no, yes], 12))
		online.told.connect(func(message: Dictionary) -> void:
			if message.is == "terms":
				_show())
		if online.terms.is_empty() or decide:
			if online.state == Online.State.CONNECTED:
				online.say({"do": "terms"})
			else:
				online.ask_terms()
		_show()

	func _show() -> void:
		Look.clear(_tabs)
		var texts: Dictionary = _online.terms.get("texts", {})
		var own: Dictionary = texts.get("de" if Texts.german() else "en", {})
		for part: String in ["service", "rules", "privacy"]:
			var words := Look.rich(LobbyWords.from_markdown(own.get(part, "")), 17)
			var scroll := Page.scroll(words)
			scroll.name = Texts.of("lobby.paper." + part)
			_tabs.add_child(scroll)
			if part == _first:
				_tabs.current_tab = _tabs.get_tab_count() - 1
