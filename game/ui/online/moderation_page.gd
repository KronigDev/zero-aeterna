class_name ModerationPage
extends Page
## For moderators: who is muted or banned, what has happened, the subject of the lobby and messages to everybody.

var _online: Online
var _muted := VBoxContainer.new()
var _banned := VBoxContainer.new()
var _log := Look.rich("", 16)
var _said := Look.rich("", 16)


func _init(for_windows: Windows, online: Online) -> void:
	super(for_windows, Texts.of("lobby.moderation"), Vector2(980, 0))
	_online = online
	var tabs := TabContainer.new()
	tabs.custom_minimum_size.y = 520
	var first := Look.column([], 10)
	first.name = Texts.of("lobby.moderation.lobby")
	var subject := TextEdit.new()
	subject.text = online.subject
	subject.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	subject.custom_minimum_size.y = 110
	var news := TextEdit.new()
	news.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	news.custom_minimum_size.y = 110
	for entry: Array in [["subject", subject], ["announce", news]]:
		first.add_child(Look.title(Texts.of("lobby.moderation." + entry[0]), 20))
		first.add_child(entry[1])
		var send := Look.button(Texts.of("lobby.moderation.%s.send" % entry[0]), func() -> void:
			online.say({"do": entry[0], "text": (entry[1] as TextEdit).text.strip_edges().replace("\n", " ")})
			if entry[0] == "announce":
				news.clear(), "chat")
		send.size_flags_horizontal = Control.SIZE_SHRINK_END
		first.add_child(send)
	tabs.add_child(first)
	for entry: Array in [["muted", _muted], ["banned", _banned], ["log", _log]]:
		var scroll := Page.scroll(entry[1])
		scroll.name = Texts.of("lobby.moderation." + entry[0])
		tabs.add_child(scroll)
	body.add_child(tabs)
	body.add_child(_said)
	_log.selection_enabled = true
	_log.mouse_filter = Control.MOUSE_FILTER_PASS
	online.told.connect(_on_told)
	_ask()


func _ask() -> void:
	_online.say({"do": "sanctions"})
	_online.say({"do": "log"})


func _on_told(message: Dictionary) -> void:
	match message.is:
		"sanctions":
			_show(_muted, message.muted, "unmute")
			_show(_banned, message.banned, "unban")
		"log":
			var text: PackedStringArray = []
			for l: Dictionary in message.lines:
				text.append("%s  [b]%s[/b]  %s  [b]%s[/b]  %s" % [Describe.faint(LobbyWords.moment(int(l.at))), LobbyWords.safe(l.who if l.who != "" else Texts.of("lobby.the_server")), Texts.of("lobby.log." + l.what), LobbyWords.safe(l.whom), LobbyWords.safe(l.text)])
			_log.text = "\n".join(text)
		"event", "complaint":
			_ask.call_deferred()
		"done" when message.what == "unban":
			_said.text = Describe.good(Texts.of("lobby.event.unbanned") % message.name)
			_ask()
		"no" when message.to in ["unmute", "unban", "subject", "announce"]:
			_said.text = Describe.bad(Texts.of("lobby.no." + message.why))


func _show(list: VBoxContainer, entries: Array, undo: String) -> void:
	Look.clear(list)
	for entry: Dictionary in entries:
		var words := Look.rich("[b]%s[/b]  %s  %s%s" % [LobbyWords.safe(entry.name), Describe.faint(Texts.of("lobby.until") % LobbyWords.moment(int(entry.until)) if entry.until != null else Texts.of("lobby.for_good")), Describe.faint(Texts.of("lobby.by") % LobbyWords.safe(entry.by if entry.by != "" else Texts.of("lobby.the_server"))), LobbyWords.reason(entry.reason)], 17)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		list.add_child(Look.row([words, Look.button(Texts.of("lobby.menu." + undo), func() -> void: _online.say({"do": undo, "name": entry.name}), "unlocked")], 12))
	if entries.is_empty():
		list.add_child(Look.label(Texts.of("lobby.nobody"), 17, Look.MUTED))
