class_name PersonMenu
extends PopupMenu
## Everything that one can do with somebody in the lobby.

var _online: Online
var _windows: Windows
var _name := ""
var _actions: Array[Callable] = []


func _init(windows: Windows, online: Online) -> void:
	_windows = windows
	_online = online
	index_pressed.connect(func(at: int) -> void: _actions[at].call())


## `line` is the number of the line in the chat that was clicked, if it was one.
func show_for(name: String, whisper: Callable, line := -1) -> void:
	_name = name
	clear()
	_actions.clear()
	var person := _online.person(name)
	_put("lobby.menu.profile", func() -> void: _windows.cover(ProfilePage.new(_windows, _online, name)))
	if not _online.is_me(name):
		if not person.is_empty():
			_put("lobby.menu.whisper", whisper.bind(name))
			if Main.app.net.match_id > 0 and not Main.app.net.running:
				_put("lobby.menu.invite", func() -> void: _online.say({"do": "invite", "name": name}))
		var buddy := _online.is_buddy(name)
		var ignored := _online.is_ignored(name)
		_put("lobby.menu.no_buddy" if buddy else "lobby.menu.buddy", func() -> void: _online.say({"do": "relate", "name": name, "on": not buddy}))
		_put("lobby.menu.no_ignore" if ignored else "lobby.menu.ignore", func() -> void: _online.say({"do": "relate", "name": name, "ignored": true, "on": not ignored}))
		_put("lobby.menu.complain", func() -> void: _windows.ask_text(Texts.of("lobby.menu.complain"), _quote(line), func(text: String) -> void:
			if text != "":
				_online.say({"do": "complain", "name": name, "text": text}), Callable(), Texts.of("lobby.complain.about") % LobbyWords.safe(name), false, 300))
		if _online.is_moderator() and int(_online.me.role) > int(person.get("role", 0)):
			add_separator(Texts.of("lobby.menu.moderation"))
			_actions.append(Callable())
			if person.get("muted", false):
				_put("lobby.menu.unmute", func() -> void: _online.say({"do": "unmute", "name": name}))
			else:
				_put("lobby.menu.mute", _punish.bind("mute"))
			if not person.is_empty():
				_put("lobby.menu.kick", _punish.bind("kick"))
			_put("lobby.menu.ban", _punish.bind("ban"))
			if int(_online.me.role) >= Online.ADMINISTRATOR:
				var up: bool = int(person.get("role", 0)) == Online.PLAYER
				_put("lobby.menu.promote" if up else "lobby.menu.demote", func() -> void: _online.say({"do": "role", "name": name, "role": Online.MODERATOR if up else Online.PLAYER}))
	if line >= 0 and _online.is_moderator() and (_online.is_me(name) or int(_online.me.role) > int(person.get("role", 0))):
		_put("lobby.menu.remove", func() -> void: _online.say({"do": "remove", "line": line}))
	reset_size()
	position = Vector2i(get_tree().root.get_mouse_position() * get_tree().root.content_scale_factor)
	popup()


## What was written in a line, to begin a report about it with.
func _quote(line: int) -> String:
	for known in _online.lines:
		if line >= 0 and int(known.get("line", -1)) == line:
			return "\"%s\" " % str(known.text).left(150)
	return ""


func _put(text: String, action: Callable) -> void:
	add_item(Texts.of(text))
	_actions.append(action)


func _punish(kind: String) -> void:
	_windows.cover(PunishPage.new(_windows, _online, kind, _name))


## How long and why somebody is muted, sent away or banned.
class PunishPage extends Page:
	const TIMES: Array[int] = [10, 60, 1440, 10080, 43200, 0]

	func _init(for_windows: Windows, online: Online, kind: String, name: String) -> void:
		super(for_windows, "%s: %s" % [Texts.of("lobby.menu." + kind), name], Vector2(560, 0))
		var time := OptionButton.new()
		time.focus_mode = Control.FOCUS_NONE
		for minutes in TIMES:
			time.add_item(Texts.of("lobby.time.%d" % minutes))
		time.select(1)
		var why := LineEdit.new()
		why.max_length = 200
		why.placeholder_text = Texts.of("lobby.punish.why")
		why.custom_minimum_size.x = 500
		var address := CheckBox.new()
		address.text = Texts.of("lobby.punish.address")
		Tips.attach(address, Texts.of("lobby.punish.address.tip"))
		if kind != "kick":
			body.add_child(Look.row([Look.label(Texts.of("lobby.punish.time"), 17, Look.MUTED), time], 12))
		body.add_child(why)
		if kind == "ban":
			body.add_child(address)
		var act := func(_text := "") -> void:
			var message := {"do": kind, "name": name, "reason": why.text.strip_edges()}
			if kind != "kick" and TIMES[time.selected] > 0:
				message.minutes = TIMES[time.selected]
			if kind == "ban":
				message.address = address.button_pressed
			online.say(message)
			windows.close()
		why.text_submitted.connect(act)
		body.add_child(Look.row([Look.space(), Look.button(Texts.of("ask.cancel"), func() -> void: windows.close()), Look.button(Texts.of("lobby.menu." + kind), act, "locked")], 12))
		Look.focus.call_deferred(why)
