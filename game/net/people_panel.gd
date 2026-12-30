class_name PeoplePanel
extends VBoxContainer
## Beside the setup of a match in a network: who is there and ready, and what they write.

var _net: Net
var _people := VBoxContainer.new()
var _text := Look.rich("", 16)
var _scroll: ScrollContainer
var _input := LineEdit.new()
## So many lines stay.
const MOST := 200

var _shown := 0
var _addresses := Look.rich("", 15)
## Who was there when the list was written the last time.
var _seen: Array = []


func _init(net: Net) -> void:
	_net = net
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_theme_constant_override("separation", 6)
	_people.add_theme_constant_override("separation", 3)
	add_child(_people)
	if net.hosts() and net.match_id == 0:
		var row := Look.row([_addresses], 8)
		_addresses.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_addresses.text = Describe.faint(Texts.of("net.your_address") % ("%s : %d" % [", ".join(Net.own_addresses()), net.port]))
		_addresses.selection_enabled = true
		_addresses.mouse_filter = Control.MOUSE_FILTER_STOP
		var router := Look.button(Texts.of("net.router"), func() -> void: pass, "unlocked")
		Tips.attach(router, Texts.of("net.router.tip"))
		router.pressed.connect(func() -> void:
			router.disabled = true
			write(Describe.faint(Texts.of("net.router.asking")))
			net.open_router(func(address: String) -> void:
				if is_instance_valid(self):
					write(Describe.good(Texts.of("net.router.open") % ("%s : %d" % [address, net.port])) if address != "" else Describe.bad(Texts.of("net.router.closed")))))
		row.add_child(router)
		add_child(row)
	_scroll = Page.scroll(_text, 120)
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.28), 4, Color(Look.BRONZE, 0.35), 8))
	frame.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame.add_child(_scroll)
	add_child(frame)
	_input.placeholder_text = Texts.of("chat.write")
	_input.max_length = 240
	_input.keep_editing_on_text_submit = true
	_input.text_submitted.connect(func(text: String) -> void:
		text = text.strip_edges()
		if text != "" and not _command(text):
			net.say(text)
		_input.clear())
	Completion.attach(_input, func() -> Array: return Array(net.names()) + ["setup.map", "setup.size", "rules.resources", "rules.population", "rules.ceasefire", "rules.teams", "rules.cheats", "setup.speed", "setup.victory"].map(Texts.of))
	Tips.attach(_input, Texts.of("net.complete"))
	add_child(_input)
	# Nothing of it is missed while another page lies above.
	_net.changed.connect(show_people)
	_net.said.connect(_on_said)
	_net.noticed.connect(_on_notice)
	show_people()


func _on_said(from: String, text: String, _to: int) -> void:
	var words := Describe.safe(text)
	var name := Describe.safe(_net.name_of(from))
	write("* [b]%s[/b] %s" % [name, words.trim_prefix("/me ")] if text.begins_with("/me ") else "[b]%s[/b]: %s" % [name, words])
	if from != _net.my_id and Settings.on("nick_sound") and _net.name_of(_net.my_id).to_lower() in text.to_lower():
		Sounds.here.own("called")


func _on_notice(text: String) -> void:
	write(Describe.faint(Describe.safe(text)))


## Carry out what begins with a slash, as during a match. Returns false for everything else.
func _command(text: String) -> bool:
	var command := text.get_slice(" ", 0)
	match command:
		"/list":
			write(Describe.faint(Texts.of("chat.here") % Describe.safe(", ".join(_net.names()))))
		"/clear":
			_shown = 0
			_text.text = ""
		"/kick", "/ban", "/kickspecs", "/banspecs":
			if not _net.hosts():
				write(Describe.bad(Texts.of("chat.only_host")))
				return true
			var aims: Array = _net.people.keys().filter(func(who: String) -> bool: return who != _net.my_id and _net.place_of(who) < 0) if command.ends_with("specs") else [text.substr(command.length()).strip_edges()]
			for who: String in aims:
				if command.begins_with("/kick"):
					_net.kick(who)
				else:
					_net.ban(who)
		_:
			return false
	return true


func write(text: String) -> void:
	if _shown > 0:
		_text.newline()
	_text.append_text("%s %s" % [Describe.faint("[lb]%s[rb]" % Time.get_time_string_from_system().left(5)), text] if Settings.on("chat_times") else text)
	_shown += 1
	if _shown > MOST:
		_text.remove_paragraph(0, true)
		_shown -= 1
	await get_tree().process_frame
	if is_inside_tree():
		_scroll.scroll_vertical = 1 << 24


func show_people() -> void:
	Look.clear(_people)
	if not _seen.is_empty() and Settings.on("join_sound") and _net.people.keys().any(func(who: String) -> bool: return who not in _seen):
		Sounds.here.own("chat")
	_seen = _net.people.keys()
	for who: String in _net.people:
		var person: Dictionary = _net.people[who]
		var place := _net.place_of(who)
		var state: String = "chat.observer" if place < 0 else ["net.state.waits", "net.state.ready", "net.state.stays"][person.ready]
		var sign := TextureRect.new()
		sign.texture = Pictures.sign_of("eye" if place < 0 else ["time", "check", "auto_queue"][person.ready])
		Tips.attach(sign, Texts.of(state))
		sign.custom_minimum_size = Vector2(20, 20)
		sign.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		sign.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		var name := Look.label(_net.shown_name(who), 17, Look.CREAM if place >= 0 else Look.MUTED)
		name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var row := Look.row([sign, name], 8)
		if place < 0:
			row.add_child(Look.label(Texts.of("chat.observer"), 15, Look.MUTED))
		if _net.hosts() and who != _net.my_id:
			for entry: Array in [["cancel", "net.kick", _net.kick], ["locked", "net.ban", _net.ban]]:
				var button := Slot.new(24)
				button.show_sign(entry[0])
				Tips.attach(button, Texts.of(entry[1]))
				button.pressed.connect((entry[2] as Callable).bind(who))
				row.add_child(button)
		_people.add_child(row)
