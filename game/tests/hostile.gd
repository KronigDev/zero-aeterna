extends SceneTree
## Tries out what dishonest people could do in a match in a network, as a guest and as the host:
## godot --headless --path game --script tests/hostile.gd

const DOOR := 21210
const NOISE := "[font_size=90][img=2000x2000]res://art/ui/splash.png[/img]"

class FakeGame extends Node:
	func seconds() -> float:
		return 321.0


var main: Main
var net: Net
var _wrong := 0


func _initialize() -> void:
	main = Main.new()
	Main.app = main
	main.options = {"do": "nothing"}
	Texts.load_all()
	root.add_child(main._layer)
	root.add_child(main.sounds)
	net = main.net
	root.add_child(net)
	await strangers()
	await floods()
	host_of_nonsense()
	maps()
	forged_orders()
	repair_in_a_rated_match()
	print("HOSTILE %s" % ("all fine" if _wrong == 0 else "%d things are wrong" % _wrong))
	quit(_wrong)


func expect(what: String, right: bool) -> void:
	print("%s  %s" % ["fine " if right else "WRONG", what])
	_wrong += 0 if right else 1


func _open() -> void:
	expect("a match is open", net.open("Test", DOOR, "") == "")
	net.setup = MatchSetup.new(true)
	net.setup.set_count(8)


func _visitor() -> ENetConnection:
	var one := ENetConnection.new()
	one.create_host_bound("127.0.0.1", 0, 1, Net.CHANNELS)
	one.compress(ENetConnection.COMPRESS_RANGE_CODER)
	return one


## Let everybody talk for a while. `on_packet` gets what arrives.
func _talk(visitors: Array, milliseconds: int, on_event: Callable) -> void:
	var until := Time.get_ticks_msec() + milliseconds
	while Time.get_ticks_msec() < until:
		for one: ENetConnection in visitors:
			var event := one.service()
			while event[0] > ENetConnection.EVENT_NONE:
				on_event.call(one, event)
				event = one.service()
		await process_frame


# As a guest


## Computers that connect and say nothing may not take the places of others.
func strangers() -> void:
	_open()
	var silent := []
	for i in 60:
		silent.append(_visitor())
		silent[i].connect_to_host("127.0.0.1", DOOR, Net.CHANNELS)
	var here := [0]
	await _talk(silent, 1500, func(_one: ENetConnection, event: Array) -> void: here[0] += 1 if event[0] == ENetConnection.EVENT_CONNECT else -1 if event[0] == ENetConnection.EVENT_DISCONNECT else 0)
	expect("only a few of 60 silent ones may stay: %d" % net._shy.size(), net._shy.size() <= Net.MOST_SHY_FROM_ONE)
	await _talk(silent, Net.SHYNESS + 500, func(_one: ENetConnection, _event: Array) -> void: pass)
	expect("after a while none of them is left: %d" % net._shy.size(), net._shy.is_empty())
	var friend := _visitor()
	var peer := friend.connect_to_host("127.0.0.1", DOOR, Net.CHANNELS)
	await _talk([friend], 1200, func(_one: ENetConnection, event: Array) -> void:
		if event[0] == ENetConnection.EVENT_RECEIVE:
			var words: Array = bytes_to_var(peer.get_packet())
			if words[0] == "match":
				peer.send(0, var_to_bytes(["hello", Net.PROTOCOL, Net._version(), NOISE, "key", "", ""]), ENetPacketPeer.FLAG_RELIABLE))
	expect("a friend gets in: %s" % ", ".join(net.names()), net.people.size() == 2)
	expect("without signs in the name", not "[" in net.names()[1])
	net.close()


## Somebody who sends without a break may neither stop the host nor fill the memory.
func floods() -> void:
	_open()
	var panel := PeoplePanel.new(net)
	root.add_child(panel)
	var bad := _visitor()
	var peer := bad.connect_to_host("127.0.0.1", DOOR, Net.CHANNELS)
	var state := {"in": false, "why": ""}
	var listen := func(_one: ENetConnection, event: Array) -> void:
		if event[0] == ENetConnection.EVENT_RECEIVE:
			var words: Array = bytes_to_var(peer.get_packet())
			match words[0]:
				"match":
					peer.send(0, var_to_bytes(["hello", Net.PROTOCOL, Net._version(), "Bad", "key", "", ""]), ENetPacketPeer.FLAG_RELIABLE)
				"welcome":
					state.in = true
				"no":
					state.why = words[1]
	await _talk([bad], 500, listen)
	expect("the bad one is in", state.in)
	var heard := [0]
	net.said.connect(func(_from: String, _text: String, _to: int) -> void: heard[0] += 1)
	for i in 1000:
		peer.send(0, var_to_bytes(["say", NOISE.repeat(4), 0]), ENetPacketPeer.FLAG_RELIABLE)
	await _talk([bad], 1000, listen)
	expect("of 1000 lines only some are heard: %d" % heard[0], heard[0] in range(5, 14))
	expect("they cannot change how the chat looks", "[img" in panel._text.get_parsed_text())
	expect("whoever only writes a lot may stay", net.people.size() == 2)
	var longest := 0
	for i in 60:
		for n in 400 if peer.get_state() == ENetPacketPeer.STATE_CONNECTED else 0:
			peer.send(0, var_to_bytes(["flare", Vector3.ZERO]), ENetPacketPeer.FLAG_RELIABLE)
		listen.call(bad, bad.service())
		var begun := Time.get_ticks_msec()
		await process_frame
		longest = maxi(longest, Time.get_ticks_msec() - begun)
	await _talk([bad], 1500, listen)
	expect("the host always had time for pictures: %d ms" % longest, longest < 80)
	expect("whoever floods has to go: %s" % state.why, net.people.size() == 1 and state.why == "net.problem.flood")
	for i in 700:
		panel.write("line %d" % i)
	expect("the chat only keeps some lines: %d" % panel._text.get_paragraph_count(), panel._text.get_paragraph_count() <= PeoplePanel.MOST + 1)
	panel.queue_free()
	net.close()


# As the host


## Whatever a host sends: nothing breaks, and nothing of it is shown as anything but words.
func host_of_nonsense() -> void:
	net.role = Net.Role.GUEST
	var heard: Array[String] = []
	net.noticed.connect(func(text: String) -> void: heard.append(text))
	var things: Array = [null, true, -1, 1 << 40, 1.5, INF, "", NOISE, "../../x", Vector3.ONE, [], [1, "2", null], {}, {"p2": 5, 3: {}}, {"p2": {"name": NOISE, "number": 99, "here": "x"}}, PackedByteArray([1, 2, 3]), PackedStringArray([NOISE])]
	var chance := RandomNumberGenerator.new()
	chance.seed = 5
	net._from_host(["welcome", "p2", NOISE])
	expect("the title is only words", not "[" in net.title)
	var refused := [0]
	net.ended.connect(func(_why: String, _id: int) -> void: refused[0] += 1)
	for kind: String in Net.WORDS_OF_HOST:
		if kind in ["no", "prepare"]:
			continue
		for i in 300:
			var words: Array = [kind]
			for type: int in Net.WORDS_OF_HOST[kind].slice(1):
				var fitting := things.filter(func(t: Variant) -> bool: return typeof(t) == type)
				words.append(things[chance.randi() % things.size()] if chance.randf() < 0.1 or fitting.is_empty() else fitting[chance.randi() % fitting.size()])
			net._from_host(words)
	# A list of people that fits, with a setup in which every value is nonsense.
	var honest := MatchSetup.new(true)
	honest.set_count(4)
	for i in 1500:
		var kept := honest.store_for_net("p1")
		for n in 3:
			var name: String = kept.keys()[chance.randi() % kept.size()]
			kept[name] = things[chance.randi() % things.size()]
		if kept.players is Array and not kept.players.is_empty() and chance.randf() < 0.5:
			var player: Variant = kept.players[0]
			if player is Dictionary:
				player[player.keys()[chance.randi() % player.size()]] = things[chance.randi() % things.size()]
		net._from_host(["lobby", {"p1": net._person("p1", NOISE, ""), "p2": net._person("p2", "Me", "")}, kept])
		var sound := net.setup.players.size() <= MatchSetup.MOST_PLAYERS and net.setup.players.all(func(p: Dictionary) -> bool: return p.name is String and not "[" in p.name and p.team is int and p.colour.is_valid_html_color())
		if not sound:
			expect("the setup stays sound: %s" % kept, false)
			break
	expect("names are only words", net.people.values().all(func(p: Dictionary) -> bool: return not "[" in p.name))
	expect("news are only words: %d of them" % heard.size(), not heard.is_empty() and heard.all(func(t: String) -> bool: return not "[" in t))
	expect("the match goes on", refused[0] == 0 and net.my_id == "p2")
	var begun := [0]
	net.beginning.connect(func(_what: Dictionary) -> void: begun[0] += 1, CONNECT_ONE_SHOT)
	for map: String in ["../../../secret", "own/../../x", "C:/x/y", "", "random/..", "/etc/x"]:
		expect("no match at “%s”" % map, Net._sound_match(_match_at(map)).is_empty())
	expect("a match at a real map", not Net._sound_match(_match_at("random/mainland")).is_empty())
	var bomb := _match_at("random/mainland")
	bomb.state = [1 << 40, PackedByteArray([1])]
	expect("no world that is larger than all worlds", Net._sound_match(bomb).is_empty())
	expect("reasons that nobody knows are not shown", Net._reason(NOISE) == "net.problem.host_left" and Net._reason("net.problem.full") == "net.problem.full")
	net.close()


static func _match_at(map: String) -> Dictionary:
	return {"map": map, "settings": "", "map_bytes": [0, PackedByteArray()], "state": [0, PackedByteArray()], "title": "", "speed": 1.0, "viewer": 2, "pausing": PackedStringArray()}


func maps() -> void:
	var strange := Maps.all().keys().filter(func(m: String) -> bool: return not Maps.sounds_right(m))
	expect("all %d maps have names that are allowed %s" % [Maps.all().size(), strange], strange.is_empty())
	Maps.add_guest("random/mainland", {"Name": "Hacked"}, PackedByteArray())
	expect("a host cannot replace a map", Maps.facts("random/mainland").Name != "Hacked")
	var picture := Image.create_empty(300, 200, false, Image.FORMAT_RGBA8)
	for lossy: bool in [true, false]:
		expect("the size of a picture is known before it is read", Maps._size_of_webp(picture.save_webp_to_buffer(lossy, 0.8)) == Vector2i(300, 200))
	Maps.add_guest("own/test", {"Name": NOISE, "Description": NOISE, "PlayerData": 5, "Kind": {}}, picture.save_webp_to_buffer(true, 0.8))
	expect("its map has a picture and harmless words", Maps.preview("own/test") != null and not "[img" in Maps.name_of("own/test") and Maps.players("own/test") == 0)
	var large := Image.create_empty(5000, 10, false, Image.FORMAT_RGBA8)
	Maps.add_guest("own/test", {}, large.save_webp_to_buffer(true, 0.8))
	expect("no pictures of any size", Maps.preview("own/test") == null)
	Maps.reload()


## The own orders come back from the host in the same order, and no others.
func forged_orders() -> void:
	var game: Object = ClassDB.instantiate("Game")
	var order := func(text: String) -> PackedByteArray:
		game.order_as(2, text)
		return game.take_orders()
	var turn := func(player: int, orders: Array) -> PackedByteArray:
		var bytes := PackedByteArray([orders.size()])
		for one: PackedByteArray in orders:
			bytes.append(player)
			bytes.append_array(one.slice(1))
		return bytes
	var stop: PackedByteArray = order.call('{"StopProduction":{"id":5,"number":1}}')
	var other: PackedByteArray = order.call('{"StopProduction":{"id":6,"number":1}}')
	var resign: PackedByteArray = order.call('"Resign"')
	expect("orders for the test make sense", stop.size() > 1 and other.size() > 1 and resign.size() > 1)
	var alarms := [0]
	net.forged.connect(func() -> void: alarms[0] += 1)
	var send := func(orders: PackedByteArray) -> void: net._sent.append_array(Array(ClassDB.class_call_static("Game", "marks_of", orders, 0)))
	var again := func() -> void:
		net.role = Net.Role.GUEST
		net.match_id = 7
		net.my_id = "p2"
		net.people = {"p2": net._person("p2", "Me", "")}
		net.people.p2.number = 2
		net._expect_orders()
		net._from_host(["go"])
		net._check_orders(turn.call(1, []))
		alarms[0] = 0
	again.call()
	send.call(stop)
	send.call(other)
	net._check_orders(turn.call(1, [resign]))
	net._check_orders(turn.call(2, [stop, other]))
	expect("honest turns raise no alarm", alarms[0] == 0 and net._sent.is_empty())
	net._check_orders(turn.call(2, [resign]))
	expect("an order that nobody gave does", alarms[0] == 1)
	again.call()
	send.call(stop)
	send.call(other)
	net._check_orders(turn.call(2, [other]))
	expect("so does one that was left out", alarms[0] == 1)
	# The connection breaks: one order is part of the new world, one comes late, one is lost.
	again.call()
	for one: PackedByteArray in [stop, other, resign]:
		send.call(one)
	net._expect_orders()
	net._check_orders(turn.call(2, [other]))
	net._from_host(["go"])
	net._check_orders(turn.call(2, []))
	send.call(stop)
	net._check_orders(turn.call(2, [stop]))
	expect("coming back raises no alarm", alarms[0] == 0)
	net._check_orders(turn.call(2, [resign]))
	expect("but orders from before do not come any more", alarms[0] == 1)
	net.close()
	net._sent_in = 0
	game.free()


## The host sends its world in the middle of a rated match, because the two do not agree or because it wants to cheat.
func repair_in_a_rated_match() -> void:
	var reports: Variant = Settings.value("lobby_reports")
	net.beginning.connect(main._on_net_beginning)
	net.role = Net.Role.GUEST
	net.my_id = "p2"
	net.match_id = 7
	main.online.server = "test"
	main.online.me = {"name": "Victim"}
	var session := Session.new()
	session.online = true
	session.game = FakeGame.new()
	main.session = session
	main._rated = 7
	Settings.put("lobby_reports", [])
	net._from_host(["prepare", _match_at("random/mainland")])
	var told: Array = Settings.value("lobby_reports")
	expect("a world in the middle of a match is a dispute and no defeat: %s" % [told], told.size() == 1 and told[0].outcome == "disputed")
	Settings.put("lobby_reports", reports)
	main._start += 1
