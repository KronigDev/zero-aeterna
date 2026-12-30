extends RefCounted
## Plays through the lobby against a server on this computer. Each copy of the game has a part: --do=lobby:<part>, see tools/test_lobby.sh.
## Everything that is not as it should be is printed as WRONG.

const PASSWORD := "a long password"

var main: Main
var online: Online
var name := ""
var code := ""
var _heard := {}                                 # what the server has said: kind -> messages


func run(for_main: Main, part: String) -> void:
	main = for_main
	online = main.online
	online.told.connect(func(message: Dictionary) -> void:
		_heard.get_or_add(message.is, []).append(message)
		if message.is in ["no", "out", "refused"]:
			print("way: said ", message))
	var words := part.split("/")
	name = words[0]
	if main.options.has("detour"):
		Crossing.only_detours = true
	await call(words[1])
	print("%s %s DONE" % [name, words[1]])


func check(right: bool, what: String) -> void:
	print("%s %s: %s" % ["ok   " if right else "WRONG", name, what])


## Wait until something is true.
func until(what: String, condition: Callable, seconds := 20.0) -> bool:
	var begun := Time.get_ticks_msec()
	while not condition.call():
		if Time.get_ticks_msec() - begun > seconds * 1000:
			check(false, what)
			# Nothing that follows would work.
			main.get_tree().quit(1)
			await main.get_tree().create_timer(60.0).timeout
		await main.get_tree().process_frame
	print("ok    %s: %s (%d ms)" % [name, what, Time.get_ticks_msec() - begun])
	return true


func rest(seconds: float) -> void:
	await main.get_tree().create_timer(seconds).timeout


func heard(kind: String) -> bool:
	return _heard.has(kind)


func last(kind: String) -> Dictionary:
	return _heard[kind][-1] if _heard.has(kind) else {}


func page() -> Page:
	return (main.hud.windows if main.hud else main.menu.windows).page


func windows() -> Windows:
	return main.hud.windows if main.hud else main.menu.windows


## Through the door: make an account or log in.
func enter(password := PASSWORD) -> void:
	main.open_lobby()
	await rest(0.3)
	if online.stored_login().has("token"):
		await until("inside by the stored login", online.inside)
		await rest(0.3)
		check(page() is LobbyPage, "the lobby is open")
		return
	var door := page() as EntryPage
	check(door != null, "the door is open")
	door._use("register")
	await until("terms have come", func() -> bool: return not online.terms.is_empty())
	door._name.text = name
	door._password.text = password
	door._again.text = password
	door._accept.button_pressed = true
	door._check()
	check(not door._go.disabled, "may register")
	door._press()
	await until("answer to the registration", func() -> bool: return online.inside() or heard("no"))
	if not online.inside():
		check(last("no").why == "taken", "the name is taken already: %s" % last("no"))
		door._use("login")
		door._password.text = password
		door._check()
		door._press()
		await until("inside", online.inside)
	await rest(0.3)
	if page() is AccountPage.CodePage:
		code = (page().find_children("*", "LineEdit", true, false)[0] as LineEdit).text
		windows().close()
	check(page() is LobbyPage, "the lobby is open")


func entry_of(host: String) -> Dictionary:
	for entry: Dictionary in online.matches.values():
		if entry.host == host:
			return entry
	return {}


func other() -> String:
	return {"Anna": "Ben", "Ben": "Anna", "Cara": "Dan", "Dan": "Cara", "Emil": "Fay", "Fay": "Emil", "Mod": "Troll", "Troll": "Mod", "Liar": "Hera", "Hera": "Liar"}.get(name, "")


# Parts


## Open a rated match, play and win.
func hosts() -> void:
	await enter()
	await until("the other is there", func() -> bool: return not online.person(other()).is_empty(), 40)
	online.say({"do": "say", "text": "Hello %s!" % other()})
	await until("answer in the chat", func() -> bool: return online.lines.any(func(l: Dictionary) -> bool: return l.kind == "said" and l.from == other()))
	online.say({"do": "relate", "name": other(), "on": true})
	await until("a buddy", func() -> bool: return online.is_buddy(other()))
	var problem := main.host("Test match", 0, "secret", {}, true)
	check(problem == "", "opened: " + problem)
	var setup := main.net.setup
	setup.kind = "random"
	setup.use_map("random/mainland")
	setup.set_count(2)
	setup.size = 128
	setup.put("size", 128)
	for player: Dictionary in setup.players:
		if player.who == "computer":
			player.who = "open"
	setup.changed.emit()
	await until("on the list", func() -> bool: return main.net.match_id > 0 and not entry_of(name).is_empty())
	await until("somebody has joined", func() -> bool: return main.net.people.size() == 2, 60)
	check(main.net.people.values().any(func(p: Dictionary) -> bool: return p.name == other() and p.key == "lobby:" + other().to_lower()), "known by the account")
	await until("both have places", func() -> bool: return setup.players.all(func(p: Dictionary) -> bool: return p.who not in ["open", "computer"]))
	check(setup.rated and not setup.cheats and setup.teams_locked, "the match counts")
	await until("everybody is ready", func() -> bool: return main.net.everybody_ready())
	await until("the list shows both", func() -> bool: return Listing.people(entry_of(name)).size() == 2)
	main._begin_with_others()
	await until("playing", func() -> bool: return main.session != null and main.hud != null and main.session.online, 60)
	await until("the server counts", func() -> bool: return heard("counts"))
	await until("the list says so", func() -> bool: return entry_of(name).facts.running and online.person(name).state == "playing")
	print("way: ", "through the server" if main.net.crossing._sides.values().any(func(s: Crossing.Partner) -> bool: return s.best == Crossing.RELAY) else "direct")
	await play(12.0)
	main.toggle_lobby()
	await rest(0.5)
	check(page() is LobbyPage and (page() as LobbyPage).dialog, "the lobby above the match")
	main.toggle_lobby()
	await until("the other has given up", func() -> bool: return heard("rated"), 40)
	var rated := last("rated")
	check(rated.winner.name == name and rated.loser.name == other() and int(rated.winner.change) > 0, "rated: %s" % rated)
	await rest(1.0)
	await main.to_menu()
	await rest(1.0)
	check(page() is LobbyPage and not (page() as LobbyPage).dialog, "back in the lobby")
	await until("off the list", func() -> bool: return entry_of(name).is_empty())
	check(int(online.me.rating) == int(rated.winner.before) + int(rated.winner.change), "own rating %s" % online.me.rating)
	online.say({"do": "board"})
	await until("the board", func() -> bool: return heard("board") and last("board").list.size() >= 2)


func play(seconds: float) -> void:
	var begun: float = main.session.game.seconds()
	await until("%d s played" % seconds, func() -> bool: return main.session == null or main.session.game.seconds() - begun >= seconds, seconds * 4 + 20)


## Join the match of the other, play, and give up.
func joins() -> void:
	await enter()
	await until("greeted", func() -> bool: return online.lines.any(func(l: Dictionary) -> bool: return l.kind == "said" and l.from == other()), 60)
	online.say({"do": "say", "text": "Hi!"})
	await until("a match is open", func() -> bool: return not entry_of(other()).is_empty() and entry_of(other()).facts.places.size() == 2 and entry_of(other()).facts.size == 128, 40)
	var entry := entry_of(other())
	check(entry.facts.password, "it has a password")
	main.join_in_lobby(int(entry.id), entry.facts.title, "wrong")
	await until("refused", func() -> bool: return heard("refused"))
	check(last("refused").why == "net.problem.password", "because of the password: %s" % last("refused"))
	await rest(0.5)
	windows().close()
	main.join_in_lobby(int(entry.id), entry.facts.title, "secret")
	await until("in the setup", func() -> bool: return main.net.setup != null and page() is SetupPage, 30)
	check(main.net.setup.rated, "the match counts")
	await until("has a place", func() -> bool: return main.net.setup.my_number() > 0)
	main.net.set_ready(1)
	await until("playing", func() -> bool: return main.session != null and main.hud != null and main.session.online, 60)
	await until("the server counts", func() -> bool: return heard("counts"))
	check(main.session.game.player(1).name.begins_with(other()), "names: %s, %s" % [main.session.game.player(1).name, main.session.game.player(2).name])
	await play(14.0)
	main.session.orders.send("Resign")
	await until("rated", func() -> bool: return heard("rated"), 40)
	check(last("rated").loser.name == name, "lost: %s" % last("rated"))
	await rest(1.0)
	await main.to_menu()
	await rest(1.0)
	check(page() is LobbyPage, "back in the lobby, not at %s" % (page().get_script().resource_path if page() else "the menu"))
	check(online.person(name).get("rating") != null, "now with a rating")


# The server is started anew during the match, and it is over while there is no connection


func opens(secret := "", places := 2) -> void:
	var problem := main.host("Match of " + name, 0, secret, {}, true)
	check(problem == "", "opened: " + problem)
	var setup := main.net.setup
	setup.kind = "random"
	setup.use_map("random/mainland")
	setup.set_count(places)
	setup.put("size", 128)
	for player: Dictionary in setup.players:
		if player.who == "computer":
			player.who = "open"
	setup.changed.emit()
	await until("on the list", func() -> bool: return main.net.match_id > 0 and not entry_of(name).is_empty())


func takes_part() -> void:
	await until("a match is open", func() -> bool: return not entry_of(other()).is_empty() and entry_of(other()).facts.size == 128, 40)
	main.join_in_lobby(int(entry_of(other()).id), "", "")
	await until("in the setup", func() -> bool: return main.net.setup != null and page() is SetupPage and main.net.setup.my_number() > 0, 30)
	main.net.set_ready(1)
	await until("playing", func() -> bool: return main.session != null and main.hud != null and main.session.online, 60)


func begins(seconds: float) -> void:
	await until("somebody has joined", func() -> bool: return main.net.people.size() >= 2, 60)
	await until("everybody is ready", func() -> bool: return main.net.everybody_ready())
	main._begin_with_others()
	await until("playing", func() -> bool: return main.session != null and main.hud != null and main.session.online, 60)
	await play(seconds)


func restart() -> void:
	FileAccess.open(main.options.pictures.path_join("restart"), FileAccess.WRITE).store_string("now")


func hosts_restart() -> void:
	await enter()
	await opens()
	await begins(4.0)
	await until("the server counts", func() -> bool: return heard("counts"))
	var id: int = main.net.match_id
	restart()
	await until("connection lost", func() -> bool: return online.trying_again)
	var before: float = main.session.game.seconds()
	await until("connected again", func() -> bool: return online.inside() and not online.trying_again, 30)
	check(main.session.game.seconds() > before, "the match went on")
	await until("on the list again", func() -> bool: return not entry_of(name).is_empty() and entry_of(name).facts.running)
	print("way: the match was number %d and is number %d" % [id, main.net.match_id])
	await until("rated", func() -> bool: return heard("rated"), 40)
	check(last("rated").winner.name == name, "won")


func joins_restart() -> void:
	await enter()
	await takes_part()
	await until("connection lost", func() -> bool: return online.trying_again, 30)
	# The match ends before the server is there again.
	main.session.orders.send("Resign")
	await until("connected again", func() -> bool: return online.inside() and not online.trying_again, 30)
	await until("rated", func() -> bool: return heard("rated"), 40)
	check(last("rated").loser.name == name, "lost")


# The guest crashes during a rated match and comes back


func hosts_crash() -> void:
	await enter()
	await opens()
	await begins(3.0)
	await until("the guest is gone", func() -> bool: return main.net.people.values().any(func(p: Dictionary) -> bool: return not p.here), 40)
	await until("the list shows that", func() -> bool: return Listing.state(entry_of(name)) == "waiting", 5)
	await until("the guest is back", func() -> bool: return main.net.people.values().all(func(p: Dictionary) -> bool: return p.here), 60)
	check(not heard("rated"), "nothing is decided yet")
	await until("rated", func() -> bool: return heard("rated"), 40)
	check(last("rated").winner.name == name, "won")


func crashes() -> void:
	await enter()
	await takes_part()
	await play(5.0)
	print("%s crashes DONE" % name)
	OS.kill(OS.get_process_id())


func returns() -> void:
	# The host has to notice first that somebody is missing.
	await rest(14.0)
	await enter()
	await until("the match is there", func() -> bool: return not entry_of(other()).is_empty())
	var lobby := page() as LobbyPage
	lobby._match = int(entry_of(other()).id)
	lobby._show_details()
	check(lobby._join.text == Texts.of("lobby.rejoin"), "may rejoin")
	lobby._press_join()
	await until("playing again", func() -> bool: return main.session != null and main.hud != null and main.session.online, 60)
	check(main.session.game.viewer() == 2, "as player %d" % main.session.game.viewer())
	await until("it still counts", func() -> bool: return main._rated > 0)
	await play(4.0)
	main.session.orders.send("Resign")
	await until("rated", func() -> bool: return heard("rated"), 40)
	check(last("rated").loser.name == name, "lost")


# The host says in the middle of a rated match that it has won


func lies() -> void:
	await enter()
	await opens()
	await begins(3.0)
	await until("the server counts", func() -> bool: return heard("counts"))
	online.say({"do": "report", "id": main.net.match_id, "outcome": "won", "seconds": 600})
	await until("nobody believes it", func() -> bool: return heard("void"), 40)
	check(last("void").why == "disputed" and not heard("rated"), "why: %s" % last("void"))


func is_robbed() -> void:
	Main.claim_wait = 3.0
	await enter()
	await takes_part()
	await until("asked about it", func() -> bool: return heard("claim"), 40)
	await until("the match does not count", func() -> bool: return heard("void"), 40)
	check(main._rated == 0 and main.session != null, "but it goes on")
	await play(3.0)


# Somebody is invited, somebody else comes when the match is running and watches


func hosts_public() -> void:
	await enter()
	await until("Gus is there", func() -> bool: return not online.person("Gus").is_empty(), 40)
	await opens("", 2)
	online.say({"do": "invite", "name": "Gus"})
	await begins(6.0)
	await until("Hal watches", func() -> bool: return "Hal" in entry_of(name).facts.watchers, 60)
	main.net.say("Nice to have you here")
	online.say({"do": "whisper", "to": "Gus", "text": "psst"})
	await play(4.0)
	await main.to_menu()
	await rest(1.0)


func invited() -> void:
	await enter()
	await until("invited", func() -> bool: return heard("invited"), 60)
	main.accept_invitation(int(last("invited").id))
	await until("in the setup", func() -> bool: return main.net.setup != null and page() is SetupPage and main.net.setup.my_number() > 0, 30)
	main.net.set_ready(1)
	await until("playing", func() -> bool: return main.session != null and main.hud != null and main.session.online, 60)
	await until("a private message", func() -> bool: return heard("whisper"), 60)
	await until("the host has left", func() -> bool: return main.net.role == Net.Role.NONE and main.session == null, 40)
	await rest(1.5)
	check(page() is LobbyPage, "back in the lobby")


func watches() -> void:
	await enter()
	await until("a match runs", func() -> bool: return not entry_of("Greta").is_empty() and entry_of("Greta").facts.running, 60)
	main.join_in_lobby(int(entry_of("Greta").id), "", "")
	await until("watching", func() -> bool: return main.session != null and main.hud != null and main.session.online, 60)
	check(main.session.watching, "as observer")
	await play(3.0)
	await until("the host has left", func() -> bool: return main.net.role == Net.Role.NONE and main.session == null, 40)


# Moderation


func server(words: Array) -> void:
	var said := []
	OS.execute(main.options.server, PackedStringArray(["--data", main.options.pictures.path_join("data")] + words), said, true)
	print("way: ", " ".join(said).strip_edges())


func moderates() -> void:
	await enter()
	server(["role", name, "administrator"])
	online.close()
	await enter()
	check(online.is_moderator() and int(online.me.role) == 2, "administrator")
	online.say({"do": "subject", "text": "Tournament on Saturday"})
	await until("subject", func() -> bool: return online.subject == "Tournament on Saturday")
	await until("the other is there", func() -> bool: return not online.person("Troll").is_empty(), 40)
	online.say({"do": "announce", "text": "Hello everybody"})
	await until("bad line", func() -> bool: return online.lines.any(func(l: Dictionary) -> bool: return l.kind == "said" and l.from == "Troll"))
	var line: Dictionary = online.lines.filter(func(l: Dictionary) -> bool: return l.kind == "said" and l.from == "Troll")[0]
	var lobby := page() as LobbyPage
	lobby._menu.show_for("Troll", lobby._whisper_to, int(line.line))
	var words: Array = range(lobby._menu.item_count).map(func(i: int) -> String: return lobby._menu.get_item_text(i))
	check(Texts.of("lobby.menu.remove") in words, "the menu can remove the line")
	lobby._menu.index_pressed.emit(words.find(Texts.of("lobby.menu.remove")))
	lobby._menu.hide()
	await until("line is gone", func() -> bool: return line not in online.lines)
	lobby._command("/mute Troll 10 loud")
	await until("muted", func() -> bool: return online.person("Troll").muted)
	await rest(1.5)
	lobby._command("/unmute Troll")
	await until("not muted", func() -> bool: return not online.person("Troll").muted)
	await rest(0.5)
	lobby._command("/kick Troll out")
	await until("away", func() -> bool: return online.person("Troll").is_empty())
	await until("back", func() -> bool: return not online.person("Troll").is_empty())
	await rest(3.0)
	lobby._command("/ban Troll 60 enough")
	await until("banned", func() -> bool: return online.person("Troll").is_empty())
	windows().cover(ModerationPage.new(windows(), online))
	await until("list and log", func() -> bool: return heard("sanctions") and heard("log"))
	check(last("sanctions").banned.size() == 1 and last("log").lines.size() >= 6, "%d banned, %d lines" % [last("sanctions").banned.size(), last("log").lines.size()])
	await rest(3.0)
	online.say({"do": "unban", "name": "Troll"})
	await until("may come back", func() -> bool: return not online.person("Troll").is_empty())


func is_moderated() -> void:
	await enter()
	await until("announcement", func() -> bool: return online.lines.any(func(l: Dictionary) -> bool: return l.kind == "announce"), 40)
	check(online.subject == "Tournament on Saturday", "subject")
	online.say({"do": "say", "text": "something rude"})
	await until("muted", func() -> bool: return heard("muted"))
	check(not (page() as LobbyPage)._write.editable, "cannot write")
	online.say({"do": "say", "text": "but"})
	await until("no answer", func() -> bool: return heard("no") and last("no").why == "muted")
	await until("not muted", func() -> bool: return heard("unmuted"))
	await until("kicked", func() -> bool: return heard("out") and last("out").why == "kicked")
	await rest(0.5)
	check(page() is EntryPage and (page() as EntryPage)._said.get_parsed_text().contains("out"), "the door tells why")
	online.farewell = {}
	windows().close()
	await enter()
	await until("banned", func() -> bool: return last("out").why == "banned")
	await rest(1.0)
	online.farewell = {}
	windows().close()
	online.login(name, PASSWORD, false)
	await until("kept out", func() -> bool: return online.state == Online.State.OFF or last("no").why == "banned")
	for i in 20:
		await rest(1.0)
		online.login(name, PASSWORD, false)
		await rest(0.5)
		if online.inside():
			break
	check(online.inside(), "in again")


# The account


func account() -> void:
	await enter()
	check(code.length() == 23, "recovery code " + code)
	windows().close_all()
	online.say({"do": "password", "old": "wrong password", "new": "another password"})
	await until("wrong password", func() -> bool: return heard("no") and last("no").why == "wrong")
	online.say({"do": "password", "old": PASSWORD, "new": "another password"})
	await until("changed", func() -> bool: return heard("account"))
	online.say({"do": "data"})
	await until("own data", func() -> bool: return heard("data"))
	check(str(last("data")).contains(name), "with the name")
	online.close()
	online.login(name, PASSWORD, true)
	await until("the old one is refused", func() -> bool: return last("no").to == "login" and last("no").why == "wrong")
	online.login(name, "another password", true)
	await until("the new one works", online.inside)
	var token: String = online.stored_login().get("token", "")
	check(token != "", "login is stored")
	online.close()
	online.login_again()
	await until("again without a password", online.inside)
	online.close()
	_heard.erase("no")
	online.recover(name, code, "third password")
	await until("recovered", online.inside)
	check(online.recovery.length() == 23 and online.recovery != code, "with a new code")
	online.close()
	online.login_again()
	await until("the old login is over", func() -> bool: return heard("no") and last("no").why == "token")
	online.login(name, "third password", false)
	await until("inside", online.inside)
	online.say({"do": "delete", "password": "third password"})
	await until("deleted", func() -> bool: return heard("out") and last("out").why == "deleted")
	_heard.erase("no")
	online.login(name, "third password", false)
	await until("nobody of that name", func() -> bool: return heard("no") and last("no").why == "wrong")


# Pictures of all pages, with invented people and matches


func shot(title: String) -> void:
	await rest(0.6)
	await RenderingServer.frame_post_draw
	main.get_viewport().get_texture().get_image().save_png(main.options.pictures.path_join(title + ".png"))


## How smooth the page stays while many people talk, come and go.
func crowded() -> void:
	await enter()
	await until("a crowd", func() -> bool: return online.people.size() > 250, 60)
	await rest(3.0)
	var longest := 0
	var frames := 0
	var before := Time.get_ticks_usec()
	var began := before
	while Time.get_ticks_usec() - began < 15000000:
		await main.get_tree().process_frame
		var now := Time.get_ticks_usec()
		longest = maxi(longest, now - before)
		before = now
		frames += 1
	print("way: %d people, %d matches, %d lines: %.0f frames a second, the longest %.0f ms" % [online.people.size(), online.matches.size(), online.lines.size(), frames / 15.0, longest / 1000.0])
	await shot("17 crowded")


func shows() -> void:
	main.open_lobby()
	await rest(0.5)
	await shot("1 door")
	(page() as EntryPage)._use("register")
	await rest(0.5)
	await shot("2 register")
	windows().cover(EntryPage.PaperPage.new(windows(), online, "rules"))
	await shot("3 rules")
	windows().close()
	(page() as EntryPage)._name.text = name
	for line: LineEdit in [(page() as EntryPage)._password, (page() as EntryPage)._again]:
		line.text = PASSWORD
	(page() as EntryPage)._accept.button_pressed = true
	(page() as EntryPage)._check()
	(page() as EntryPage)._press()
	await until("inside", online.inside)
	await shot("4 code")
	windows().close()
	server(["role", name, "administrator"])
	online.close()
	online.login(name, PASSWORD, true)
	await until("administrator", func() -> bool: return online.inside() and online.is_moderator())
	main.open_lobby()
	online.say({"do": "subject", "text": "Tournament on Saturday at eight o'clock. Everybody is welcome, beginners too!"})
	await until("many people", func() -> bool: return online.people.size() >= 10, 40)
	await rest(3.0)
	online.say({"do": "say", "text": "Good evening, who wants to play a round on Mainland?"})
	await shot("5 lobby")
	var lobby := page() as LobbyPage
	for wanted: int in [0, 1, 2]:
		if online.matches.size() > wanted:
			lobby._match = online.matches.keys()[wanted]
			lobby._choose_person(online.matches[lobby._match].host)
			await shot("6 match %d" % wanted)
	lobby._menu.show_for(lobby._person, lobby._whisper_to)
	await shot("7 menu")
	lobby._menu.hide()
	for one: Array in [["8 profile", ProfilePage.new(windows(), online, "Leonidas")], ["9 board", ProfilePage.BoardPage.new(windows(), online)], ["10 account", AccountPage.new(windows(), online)], ["11 moderation", ModerationPage.new(windows(), online)], ["12 punish", PersonMenu.PunishPage.new(windows(), online, "ban", "Leonidas")], ["13 host", LanPage.HostPage.new(windows(), {}, true)]]:
		windows().cover(one[1])
		await shot(one[0])
		windows().close()
	main.notices.say(Texts.of("lobby.invited") % [LobbyWords.name_tag("Leonidas"), "Thermopylae", "Mainland"], [["net.join", Callable()], ["lobby.no_thanks", Callable()]])
	main.notices.say(Texts.of("lobby.new_rating") % [1278, "+78"])
	await shot("14 notices")
	await opens()
	await shot("15 setup")
	main.toggle_lobby()
	await shot("16 above the setup")
