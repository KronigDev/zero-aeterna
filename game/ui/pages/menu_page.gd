class_name MenuPage
extends Page
## The menu during a match.


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("menu.title"), Vector2(360, 0))
	var watching: bool = session.watching
	for entry: Array in [["menu.continue", func() -> void: windows.close(), "play"], ["menu.save", func() -> void: windows.open_above("save", SavesPage.new(windows, true), windows.toggle.bind("menu")), "save"], ["menu.load", func() -> void: windows.open_above("load", SavesPage.new(windows, false), windows.toggle.bind("menu")), "load"], ["menu.summary", _above("summary"), "summary"], ["menu.lobby", _lobby, "chat"], ["menu.structree", _above("structree"), "tree"], ["menu.civinfo", _above("civinfo"), "history"], ["menu.manual", _above("manual"), "tutorial"], ["menu.options", _above("options"), "settings"], ["menu.hotkeys", _above("hotkeys"), "hotkeys"], ["menu.pause", func() -> void:
			session.pause(not session.paused_here())
			windows.close(), "pause"], ["menu.resign", _resign, "resign"], ["menu.again", _again, "replay"], ["menu.leave", _leave, "exit"]]:
		if entry[0] == "menu.resign" and (watching or session.me().state != "active") or entry[0] in ["menu.load", "menu.again"] and session.online or entry[0] == "menu.again" and session.replaying or entry[0] == "menu.lobby" and not Main.app.online.inside():
			continue
		var button := Look.button(Texts.of(entry[0]), entry[1], entry[2])
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		body.add_child(button)


func _above(name: String) -> Callable:
	return func() -> void:
		windows._before.append(windows.toggle.bind("menu"))
		var kept := windows._before.duplicate()
		windows.toggle(name)
		windows._before = kept


func _lobby() -> void:
	windows.open_above("lobby", LobbyPage.new(windows, Main.app.online), windows.toggle.bind("menu"))


func _resign() -> void:
	windows.ask(Texts.of("menu.resign.ask"), func() -> void:
		session.orders.send("Resign")
		windows.close_all())


func _again() -> void:
	windows.ask(Texts.of("menu.again.ask"), func() -> void: hud.wants_again.emit())


func _leave() -> void:
	windows.ask(Texts.of("menu.leave.host" if session.net and session.net.hosts() and session.net.people.size() > 1 else "menu.leave.ask"), func() -> void: hud.left_match.emit())
