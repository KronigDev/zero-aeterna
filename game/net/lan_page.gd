class_name LanPage
extends Page
## Matches of other people in the same network, and a way to somebody whose address one knows.

const ASK_EVERY := 1.5
const FORGET_AFTER := 5.0

var _list := VBoxContainer.new()
var _empty := Look.rich("", 17)
var _name := LineEdit.new()
var _address := LineEdit.new()
var _port := LineEdit.new()
var _socket := PacketPeerUDP.new()
var _found := {}                 # address and port -> facts with "seen"
var _age := ASK_EVERY
var _shown := ""


func _init(for_windows: Windows, way := "lan") -> void:
	super(for_windows, Texts.of("net.title"), Vector2(860, 0))
	_name.text = MatchSetup.my_name()
	_name.max_length = Net.LONGEST_NAME
	_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name.text_changed.connect(func(text: String) -> void: Settings.put("player_name", text.strip_edges()))
	body.add_child(Look.row([Look.label(Texts.of("welcome.name"), 17, Look.MUTED), _name], 12))
	body.add_child(Look.title(Texts.of("net.found"), 20))
	_list.add_theme_constant_override("separation", 5)
	var both := VBoxContainer.new()
	both.add_child(_empty)
	both.add_child(_list)
	_empty.text = Describe.faint(Texts.of("net.searching"))
	body.add_child(Page.scroll(both, 260))
	body.add_child(Look.title(Texts.of("net.direct"), 20))
	_address.placeholder_text = Texts.of("net.address")
	_address.text = str(Settings.value("net_address"))
	_address.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_address.max_length = 200
	_port.text = str(int(Settings.number("net_join_port")))
	_port.max_length = 5
	_port.custom_minimum_size.x = 90
	var go := func(_text := "") -> void: _join(_address.text.strip_edges(), int(_port.text), false)
	_address.text_submitted.connect(go)
	_port.text_submitted.connect(go)
	body.add_child(Look.row([_address, Look.label(Texts.of("net.port"), 17, Look.MUTED), _port, Look.button(Texts.of("net.join"), go, "play")], 10))
	var host := Look.button(Texts.of("menu.host"), func() -> void: windows.cover(HostPage.new(windows)), "plus")
	body.add_child(host)
	_socket.set_broadcast_enabled(true)
	_socket.bind(0)
	if way == "join":
		_address.grab_focus.call_deferred()


func _exit_tree() -> void:
	_found.clear()
	_shown = ""


func _process(delta: float) -> void:
	_age += delta
	if _age >= ASK_EVERY:
		_age = 0.0
		var question := Net.QUESTION.to_utf8_buffer()
		var aims: PackedStringArray = ["255.255.255.255", "127.0.0.1"]
		for own in Net.own_addresses():
			aims.append(own.get_slice(".", 0) + "." + own.get_slice(".", 1) + "." + own.get_slice(".", 2) + ".255")
		for aim in aims:
			_socket.set_dest_address(aim, Net.SEARCH_PORT)
			_socket.put_packet(question)
	var now := Time.get_ticks_msec() / 1000.0
	while _socket.get_available_packet_count() > 0:
		var facts: Variant = JSON.parse_string(_socket.get_packet().get_string_from_utf8())
		if facts is Dictionary and facts.get("title") is String and facts.get("port") is float:
			facts.seen = now
			facts.address = _socket.get_packet_ip()
			# The same match may answer under several addresses.
			_found["%s:%d" % [facts.title, int(facts.port)]] = facts
	for key: String in _found.keys():
		if now - _found[key].seen > FORGET_AFTER:
			_found.erase(key)
	var state := str(_found.values().map(func(f: Dictionary) -> Array: return [f.title, f.people, f.open, f.running, f.map]))
	if state != _shown:
		_shown = state
		_show()


func _show() -> void:
	Look.clear(_list)
	_empty.visible = _found.is_empty()
	for key: String in _found:
		var facts: Dictionary = _found[key]
		var map := str(facts.get("map", ""))
		var picture := TextureRect.new()
		picture.texture = Maps.preview(map) if Maps.facts(map).size() > 0 else null
		picture.custom_minimum_size = Vector2(84, 60)
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		var name := Look.label(str(facts.title).left(60), 19, Look.GOLD, Look.bold)
		var state := Texts.of("net.running" if facts.get("late", true) else "net.running_closed") if facts.get("running", false) else Texts.of("net.open") % int(facts.get("open", 0))
		var about := Look.label("%s   ·   %s   ·   %s" % [Texts.of("net.by") % str(facts.get("host", "?")).left(30), Maps.name_of(map), state], 15, Look.MUTED)
		var words := Look.column([name, about], 0)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var join := Look.button(Texts.of("net.join"), _join.bind(facts.address, int(facts.port), facts.get("locked", false)), "locked" if facts.get("locked", false) else "play")
		join.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		if facts.get("version", "") != Net._version():
			join.disabled = true
			Tips.attach(join, Texts.of("net.problem.version"))
		var panel := PanelContainer.new()
		panel.add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.22), 4, Color(Look.BRONZE, 0.35), 6))
		panel.add_child(Look.row([picture, words, join], 14))
		_list.add_child(panel)


func _join(address: String, port: int, locked: bool) -> void:
	if address == "":
		return
	Settings.put("net_address", address)
	Settings.put("net_join_port", port)
	if locked:
		windows.ask_text(Texts.of("net.password"), "", func(secret: String) -> void: Main.app.join(address, port, secret), Callable(), "", true)
	else:
		Main.app.join(address, port, "")


## Name, port and password of an own match.
class HostPage extends Page:
	var _title := LineEdit.new()
	var _door := LineEdit.new()
	var _secret := LineEdit.new()
	var _trouble := Look.rich("", 17)

	func _init(for_windows: Windows, stored := {}, in_lobby := false) -> void:
		super(for_windows, Texts.of("menu.host_saved" if not stored.is_empty() else "menu.host"), Vector2(620, 0))
		_title.text = Texts.of("net.match_of") % (Main.app.online.my_name() if in_lobby else MatchSetup.my_name())
		_title.max_length = 50
		_door.text = str(int(Settings.number("net_port")))
		_door.max_length = 5
		_secret.placeholder_text = Texts.of("net.no_password")
		_secret.max_length = 40
		_secret.secret = true
		var grid := GridContainer.new()
		grid.columns = 2
		grid.add_theme_constant_override("h_separation", 16)
		grid.add_theme_constant_override("v_separation", 8)
		for pair: Array in [["net.match_name", _title], ["net.port", _door], ["net.password", _secret]]:
			grid.add_child(Look.label(Texts.of(pair[0]), 17, Look.MUTED))
			(pair[1] as LineEdit).size_flags_horizontal = Control.SIZE_EXPAND_FILL
			grid.add_child(pair[1])
		body.add_child(grid)
		if in_lobby:
			# The lobby finds the way to this computer, whatever the port is.
			_door.visible = false
			grid.get_child(_door.get_index() - 1).visible = false
		var hint := Look.rich(Describe.faint(Texts.of("lobby.host.tip" if in_lobby else "net.host.tip")), 16)
		hint.custom_minimum_size.x = 560
		body.add_child(hint)
		body.add_child(_trouble)
		var open := Look.button(Texts.of("net.host"), func() -> void:
			var port := int(_door.text)
			if port < 1024 or port > 65535:
				_trouble.text = Describe.bad(Texts.of("net.problem.port_number"))
				return
			Settings.put("net_port", port)
			var problem := Main.app.host(_title.text.strip_edges(), port, _secret.text, stored, in_lobby)
			if problem != "":
				_trouble.text = Describe.bad(Texts.of(problem)), "play")
		open.size_flags_horizontal = Control.SIZE_SHRINK_END
		open.custom_minimum_size.x = 200
		body.add_child(open)
