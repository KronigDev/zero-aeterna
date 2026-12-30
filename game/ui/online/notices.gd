class_name Notices
extends CanvasLayer
## Small messages at the edge of the screen: somebody invites, a buddy has come, a private message while the lobby is not open.

const WIDE := 420.0
const SECONDS := 9.0

var _online: Online
var _list := VBoxContainer.new()


func _init(online: Online) -> void:
	_online = online
	layer = 20
	_list.theme = Look.theme()
	_list.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_list.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_list.offset_right = -20
	_list.offset_top = 104
	_list.add_theme_constant_override("separation", 8)
	_list.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_list)
	online.told.connect(_on_told)


func say(text: String, answers := [], seconds := SECONDS) -> void:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Look.flat(Color("1d120b", 0.97), 5, Look.BRONZE, 14))
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	var words := Look.rich(text, 16)
	words.custom_minimum_size.x = WIDE
	var column := Look.column([words], 8)
	var gone := func() -> void:
		if is_instance_valid(panel) and not panel.is_queued_for_deletion():
			panel.queue_free()
	if not answers.is_empty():
		var row := Look.row([Look.space()], 8)
		for answer: Array in answers:
			row.add_child(Look.button(Texts.of(answer[0]), func() -> void:
				gone.call()
				if (answer[1] as Callable).is_valid():
					answer[1].call()))
		column.add_child(row)
	else:
		panel.gui_input.connect(func(event: InputEvent) -> void:
			if event is InputEventMouseButton and event.pressed:
				gone.call())
	panel.add_child(column)
	_list.add_child(panel)
	while _list.get_child_count() > 5:
		var oldest := _list.get_child(0)
		_list.remove_child(oldest)
		oldest.queue_free()
	panel.modulate.a = 0.0
	var fade := panel.create_tween()
	fade.tween_property(panel, "modulate:a", 1.0, 0.15)
	fade.tween_interval(seconds)
	fade.tween_property(panel, "modulate:a", 0.0, 0.6)
	fade.tween_callback(gone)


func _on_told(message: Dictionary) -> void:
	var open := LobbyPage.here != null
	match message.is:
		"invited":
			var entry: Dictionary = _online.matches.get(int(message.id), {})
			if entry.is_empty() or _online.is_ignored(message.by):
				return
			Sounds.here.own("called")
			var text := Texts.of("lobby.invited") % [LobbyWords.name_tag(message.by), LobbyWords.safe(entry.facts.title), LobbyWords.safe(Listing.map_name(entry))]
			var free: bool = Main.app.session == null and Main.app.net.role == Net.Role.NONE and Listing.fits(entry)
			say(text, [["net.join", func() -> void: Main.app.accept_invitation(int(message.id))], ["lobby.no_thanks", Callable()]] if free else [], 40.0)
		"whisper" when not open and not _online.is_me(message.from):
			Sounds.here.own("chat")
			say(LobbyWords.line(_online, message))
		"said" when message.get("announce", false) and not open:
			say(LobbyWords.line(_online, message), [], 20.0)
		"person" when message.get("new", false) and _online.is_buddy(message.person.name) and Settings.on("lobby_buddy_notice"):
			say(Texts.of("lobby.came") % LobbyWords.name_tag(message.person.name), [], 5.0)
		"rated":
			for side: Dictionary in [message.winner, message.loser]:
				if _online.is_me(side.name):
					say(Texts.of("lobby.new_rating") % [int(side.before) + int(side.change), "%+d" % int(side.change)], [], 15.0)
		"void" when not open:
			say(Texts.of("lobby.void." + message.why))
		"counts":
			say(Texts.of("lobby.counts"))
		"muted":
			say(Describe.bad(Texts.of("lobby.you_are_muted") + LobbyWords.reason(message.reason)), [], 20.0)
		"unmuted":
			say(Describe.good(Texts.of("lobby.not_muted")))
		"unlisted":
			say(Describe.bad(Texts.of("lobby.unlisted") + LobbyWords.reason(message.text)), [], 30.0)
		"complaint" when not open:
			say(LobbyWords.line(_online, message), [], 20.0)
		"no" when message.to in ["host", "update", "begin"]:
			say(Describe.bad(Texts.of("lobby.no." + message.why)), [], 15.0)
