class_name Net
extends Node
## Several people play together. One of them is the host: that computer collects the orders of everybody and hands out turn after turn.
## Whoever loses the connection can come back to the running match, and whoever comes late may watch.

signal changed                                   # people or setup
signal said(from: String, text: String, to: int)
signal ended(reason: String, id: int)            # the connection is gone; `id` is the number of the match in the lobby
signal beginning(what: Dictionary)               # the match has to be loaded
signal noticed(text: String)                     # something about the others that everybody should know
signal forged                                    # the host has given orders in the name of the player who sits here

const PORT := 20595
const SEARCH_PORT := 20596
const PROTOCOL := 4
const MOST_KNOCKS := 30
const CHANNELS := 2
## Eight players, 32 who watch, and one more who can be told that there is no room.
const MOST_PEOPLE := 41
## Computers that have not said yet who they are, and how many milliseconds they have to do so.
const MOST_SHY := 16
const MOST_SHY_FROM_ONE := 4
const SHYNESS := 6000
const QUESTION := "zero-aeterna?"
## Turns that the host may be ahead of the slowest guest.
const LEASH := 15
## Turns between two reports of a guest about how far it is.
const REPORT := 5
const LONGEST_NAME := 24
const LONGEST_TEXT := 300
## Often enough for a computer that calculates differently: then something else is wrong.
const MOST_REPAIRS := 3
## Whom a message is for: all, or some of them, or one player by the number, or anybody by TO_PERSON and the number of the short name.
const TO_ALL := 0
const TO_ALLIES := 100
const TO_ENEMIES := 101
const TO_WATCHERS := 102
const TO_PERSON := 1000
## What the others say about beginning the match. Whoever stays ready agrees with every change.
const NOT_READY := 0
const READY := 1
const STAYS_READY := 2
## As fast as a match with players in it may run; without them it may be much faster.
const FASTEST_PLAYED := 2.0
const FASTEST := 20.0
## The host tells the guests with this number that the match is over for everybody.
const FAREWELL := 1
## Nothing that arrives may be larger than this: before somebody has said who they are, from guests, and a world unpacked.
const LARGEST_HELLO := 2048
const LARGEST_WORDS := 1 << 16
const LARGEST_STATE := 1 << 28
const MOST_EARLY := 1 << 16
## What a guest may send: [how much at once, how much of it comes back every second]. Whoever sends far too much has to go,
## and of the rest only as much is heard as people can do.
const LIMITS := {"messages": [3000.0, 600.0], "bytes": [2097152.0, 262144.0], "say": [8.0, 1.0], "flare": [6.0, 1.0], "pause": [6.0, 0.5], "ready": [10.0, 2.0], "wish": [20.0, 5.0], "come": [6.0, 0.2]}
## Longer than this, in microseconds, the picture does not wait for messages.
const MOST_LISTENING := 12000

enum Role { NONE, HOST, GUEST }

var role := Role.NONE
## What the match is called in the list of the others, and what is needed to join.
var title := ""
var password := ""
var port := PORT
var address := ""
## Everybody by a short name such as "p3": {who, name, key, ready, number (player or -1), loaded, done, ping (milliseconds), silent (milliseconds), here}
var people := {}
var my_id := ""
var setup: MatchSetup
var session: Session
## The match is being loaded or played.
var running := false
## Number of the match in the lobby: 0 for a match without it, -1 as long as the server has not said it.
var match_id := 0
## The way through routers, only for matches of the lobby.
var crossing: Crossing
## Names of those who have stopped the match. It goes on when all of them want it to.
var pausing: PackedStringArray = []

var _connection: ENetConnection
var _host_peer: ENetPacketPeer
var _peers := {}                                 # peer -> id
var _search: PacketPeerUDP
var _next_id := 1
var _what := {}                                  # what the running match began with
var _history: Array[PackedByteArray] = []        # orders of all turns
var _first_turn := 0
var _early: Array = []                           # turns that came before the match was loaded
var _checks := {}                                # number of the turn -> checksum of the host
var _repairs := {}
var _reported := 0
var _tried := 0.0
var _waits_for := ""
var _router: Thread
var _finishing: Array[Thread] = []               # threads of earlier matches that still talk to the router
var _router_unit: UPNP                           # the router that lets others in
var _router_address := ""
var _server: Array = []                          # addresses and port of the lobby
var _server_port := 0
var _tickets := {}                               # for the host: ticket -> {name, rating, role} of people whom the lobby has announced
var _ticket := ""                                # for a guest: the own one
var _knocks := 0                                 # how often it has asked again because the host was loading
var _inner_port := 0                             # where the host seems to be when the way leads through `crossing`
## The host has already given the sign to begin.
var _may_go := false
var _known_maps := {}                           # peer -> own map of the host that it knows
var _last_places := {}                          # name -> place in the setup, for those who come back
var _banned: PackedStringArray = []              # names, keys and addresses
var _heard := {}                                 # peer -> when something came from there
var _shy := {}                                   # peer that has not said yet who it is -> since when
var _left := {}                                  # what somebody may still send: name of the limit and who -> [amount, when]
var _nonce := ""                                 # of this match, so that no host learns how guests show themselves to others
var _sent: Array = []                            # marks of the own orders that have not come back in a turn yet
var _sent_before: Array = []                     # the same from before the world was loaded anew
var _sent_in := 0                                # number of the match in the lobby that they belong to
var _settles := 0                                # turns in which orders from before may still come, and whether they are known
var _remembers := true
var _since_measured := 0.0


func _exit_tree() -> void:
	close()
	for thread in _finishing:
		thread.wait_to_finish()


# Connection


## Wait for others. In a match of the lobby everybody comes through `crossing`. Returns what went wrong.
func open(name: String, for_port: int, secret: String, in_lobby := false) -> String:
	close()
	_connection = ENetConnection.new()
	if in_lobby:
		crossing = Crossing.new()
		crossing.use_server(_server, _server_port)
		if not crossing.open(for_port):
			close()
			return "net.problem.port"
		for_port = crossing.port
		match_id = -1
	if _connection.create_host_bound("127.0.0.1" if in_lobby else "*", 0 if in_lobby else for_port, MOST_PEOPLE + MOST_SHY, CHANNELS) != OK:
		_connection = null
		close()
		return "net.problem.port"
	_connection.compress(ENetConnection.COMPRESS_RANGE_CODER)
	role = Role.HOST
	title = name
	password = secret
	port = for_port
	my_id = "p1"
	_next_id = 2
	_nonce = Crypto.new().generate_random_bytes(12).hex_encode()
	people = {my_id: _person(my_id, MatchSetup.my_name(), "")}
	people[my_id].ready = STAYS_READY
	if in_lobby:
		people[my_id].merge({"name": _online().my_name(), "rating": _online().me.rating}, true)
		if not Main.app.testing():
			open_router(func(outer: String) -> void:
				if outer != "" and hosts() and match_id > 0:
					_online().show_match_again())
	else:
		_search = PacketPeerUDP.new()
		_search.bind(SEARCH_PORT)
	return ""


## Join the match of somebody else. Whether it works is told by `changed` or `ended`.
func join(at: String, for_port: int, secret: String) -> String:
	close()
	_connection = ENetConnection.new()
	if _connection.create_host(1, CHANNELS) != OK:
		_connection = null
		return "net.problem.port"
	_connection.compress(ENetConnection.COMPRESS_RANGE_CODER)
	_host_peer = _connection.connect_to_host(at, for_port, CHANNELS)
	if _host_peer == null:
		close()
		return "net.problem.address"
	role = Role.GUEST
	address = at
	port = for_port
	password = secret
	_tried = 0.0
	return ""


## Join a match of the lobby. The server tells both sides how they reach each other.
func join_in_lobby(id: int, name: String, secret: String) -> String:
	close()
	_connection = ENetConnection.new()
	crossing = Crossing.new()
	crossing.use_server(_server, _server_port)
	if not crossing.open(0) or _connection.create_host_bound("127.0.0.1", 0, 1, CHANNELS) != OK:
		_connection = null
		close()
		return "net.problem.port"
	_connection.compress(ENetConnection.COMPRESS_RANGE_CODER)
	role = Role.GUEST
	match_id = id
	title = name
	password = secret
	_tried = 0.0
	_knocks = 0
	_knock()
	return ""


## Ask the host of a match in the lobby to be let in.
func _knock() -> void:
	_online().say({"do": "join", "id": match_id, "proof": proof_of(match_id, password), "locals": Array(outside_addresses()), "port": crossing.port})


static func _online() -> Online:
	return Main.app.online


## Shows that somebody knows the password of a match without telling it.
static func proof_of(id: int, secret: String) -> String:
	return ("%d:%s" % [id, secret]).sha256_text() if secret != "" else ""


## The same for a match without the lobby. Whoever overhears it cannot use it for another match.
static func word_of(nonce: String, secret: String) -> String:
	return ("%s:%s" % [nonce, secret]).sha256_text() if secret != "" else ""


func use_server(addresses: Array, at: int) -> void:
	_server = addresses
	_server_port = at
	if crossing:
		crossing.use_server(addresses, at)


## The lobby has put the own match on its list.
func on_hosting(message: Dictionary) -> void:
	if role != Role.HOST or crossing == null:
		_online().say({"do": "unhost"})
		return
	match_id = int(message.id)
	title = message.title
	crossing.show_itself(message.token)
	changed.emit()


## The server has seen from which address this computer speaks.
func on_outside() -> void:
	if crossing:
		crossing.was_seen()


## Somebody in the lobby wants to join. Returns why that is not possible, or an empty text.
func answer_knock(knock: Dictionary) -> String:
	if role != Role.HOST or crossing == null:
		return "net.problem.host_left"
	var key := _account_key(knock.name)
	# Whoever has been here before does not need the password again.
	var may_enter: bool = password == "" or knock.proof == proof_of(match_id, password) or running and _known(key) != ""
	var problem := _refusal(knock.name, key, "", may_enter, knock.proof == "")
	if problem == "":
		_tickets[knock.ticket] = {"name": knock.name, "rating": knock.rating, "role": knock.role}
	return problem


func on_joining(message: Dictionary) -> void:
	if role == Role.GUEST and crossing and match_id == int(message.id):
		_ticket = message.ticket
		crossing.show_itself(message.token)


func on_way(way: Dictionary) -> void:
	if crossing == null or match_id != int(way.id):
		return
	if role == Role.HOST:
		if _tickets.has(way.ticket):
			crossing.connect_side(way, _connection.get_local_port())
	elif way.ticket == _ticket and _inner_port == 0:
		_inner_port = crossing.connect_side(way)


func on_refused(message: Dictionary) -> void:
	if role != Role.GUEST or match_id != int(message.id) or _tried < 0.0:
		return
	if message.why == "net.problem.loading" and _knocks < MOST_KNOCKS:
		# The host will be ready in a moment.
		_knocks += 1
		var mine := _connection
		await get_tree().create_timer(2.0).timeout
		if _connection == mine and _connection != null:
			_tried = 0.0
			_knock()
	else:
		_end({"no_answer": "net.problem.nobody", "no_match": "net.problem.host_left"}.get(str(message.why), _reason(str(message.why))))


## In the lobby everybody is known by the name of the account.
static func _account_key(name: String) -> String:
	return "lobby:" + name.to_lower()


## Addresses that the server cannot see: those inside the house, the lasting ones of IPv6, and the one that the router has told.
func outside_addresses() -> PackedStringArray:
	var found := own_addresses().slice(0, 4)
	var lasting := Array(IP.get_local_addresses()).filter(func(a: String) -> bool: return a.contains(":") and a.left(1) in ["2", "3"] and not a.begins_with("2001:0:"))
	found.append_array(PackedStringArray(lasting.slice(0, 2)))
	if _router_address != "":
		found.append(_router_address)
	return found


func outside_port() -> int:
	return crossing.port if crossing else port


## The map of the running match, which may have been chosen by chance.
func played_map() -> String:
	return _what.get("map", setup.map if setup else "")


## The name as it stands in the match, with the rating of the lobby behind it.
func shown_name(who: String) -> String:
	var rating: Variant = people[who].get("rating")
	return "%s (%d)" % [people[who].name, rating] if rating != null else people[who].name


static func without_rating(name: String) -> String:
	var at := name.rfind(" (")
	return name.left(at) if at > 0 and name.ends_with(")") and name.substr(at + 2).trim_suffix(")").is_valid_int() else name


func close() -> void:
	if _connection:
		for peer: ENetPacketPeer in _connection.get_peers():
			if peer.is_active():
				peer.peer_disconnect_now(FAREWELL if role == Role.HOST else 0)
		if crossing:
			crossing.pump()
		_connection.destroy()
	_close_router()
	if crossing:
		crossing.close()
		crossing = null
	if match_id != 0 and role == Role.HOST:
		_online().say({"do": "unhost"})
	match_id = 0
	_tickets.clear()
	_ticket = ""
	_inner_port = 0
	if _search:
		_search.close()
	_connection = null
	_search = null
	_host_peer = null
	_peers.clear()
	people.clear()
	_history.clear()
	_early.clear()
	_checks.clear()
	_repairs.clear()
	pausing.clear()
	_waits_for = ""
	_known_maps.clear()
	_last_places.clear()
	_banned.clear()
	_heard.clear()
	_shy.clear()
	_left.clear()
	_nonce = ""
	my_id = ""
	if role == Role.GUEST:
		Maps.reload()
	role = Role.NONE
	running = false
	session = null
	setup = null


## By this a host recognises somebody who comes back. It is made of a number that only this computer knows, and different in every
## match, so that no host can pretend to be a guest somewhere else.
static func _key(nonce: String) -> String:
	var key := str(Settings.value("net_key"))
	if key == "":
		key = Crypto.new().generate_random_bytes(12).hex_encode()
		Settings.put("net_key", key)
	# Several copies of the game on one computer are different people.
	return (key + (str(OS.get_process_id()) if OS.has_feature("editor") else "") + ":" + nonce).sha256_text()


func _person(who: String, name: String, key: String) -> Dictionary:
	return {"who": who, "name": name, "rating": null, "key": key, "ready": NOT_READY, "number": -1, "loaded": false, "done": 0, "ping": 0, "silent": 0, "here": true}


func hosts() -> bool:
	return role == Role.HOST


func me() -> Dictionary:
	return people.get(my_id, {})


func name_of(who: String) -> String:
	return people[who].name if people.has(who) else "?"


## Everybody but the one who sits here, as the setup page lists them.
func others() -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	for who: String in people:
		if who != my_id:
			list.append(people[who])
	return list


## The names of everybody who is here: first the players in their order, then those who watch.
func names() -> PackedStringArray:
	var list := people.values().filter(func(p: Dictionary) -> bool: return p.here)
	var order := func(p: Dictionary) -> int: return place_of(p.who) if place_of(p.who) >= 0 else MOST_PEOPLE
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return order.call(a) < order.call(b))
	return PackedStringArray(list.map(func(p: Dictionary) -> String: return p.name))


## Where somebody plays, counted from 0, or -1.
func place_of(who: String) -> int:
	if running:
		return people[who].number - 1 if people.has(who) and people[who].number > 0 else -1
	for i in setup.players.size() if setup else 0:
		if setup.players[i].who == ("me" if who == my_id else who):
			return i
	return -1


## Whether somebody only watches, from the beginning or because the own player is defeated.
func watches(who: String) -> bool:
	var number: int = people[who].number if people.has(who) else -1
	return number <= 0 or session != null and session.game.player(number).state != "active"


func _process(delta: float) -> void:
	for thread in _finishing.duplicate():
		if not thread.is_alive():
			thread.wait_to_finish()
			_finishing.erase(thread)
	if _connection == null:
		return
	if crossing:
		crossing.pump()
		if role == Role.GUEST and _host_peer == null and _inner_port > 0 and crossing.reaches(_inner_port):
			_host_peer = _connection.connect_to_host("127.0.0.1", _inner_port, CHANNELS)
	var begun := Time.get_ticks_usec()
	while _connection and Time.get_ticks_usec() - begun < MOST_LISTENING:
		var event := _connection.service()
		match event[0]:
			ENetConnection.EVENT_CONNECT:
				if role == Role.HOST:
					_on_stranger(event[1])
				elif event[1] == _host_peer:
					_tried = -1.0
					_host_peer.set_timeout(0, 8000, 20000)
					_begin_to_speak()
				else:
					(event[1] as ENetPacketPeer).reset()
			ENetConnection.EVENT_DISCONNECT:
				if role == Role.HOST or event[1] == _host_peer:
					_on_gone(event[1], event[2])
			ENetConnection.EVENT_RECEIVE:
				var packet: PackedByteArray = (event[1] as ENetPacketPeer).get_packet()
				if role == Role.HOST or event[1] == _host_peer:
					_heard[event[1]] = Time.get_ticks_msec()
					_on_packet(event[1], packet)
			_:
				break
	if crossing:
		crossing.pump()
	if role == Role.GUEST and _tried >= 0.0:
		_tried += delta
		# The host may be loading something, and the best way has to be found first.
		if _tried > (25.0 if crossing else 8.0):
			_end("net.problem.no_way" if crossing else "net.problem.nobody")
			return
	_answer_searchers()
	_since_measured += delta
	if _since_measured >= 1.0:
		_since_measured = 0.0
		_measure()
	if role == Role.HOST:
		_look_after()
		for peer: ENetPacketPeer in _shy.keys():
			if Time.get_ticks_msec() - int(_shy[peer]) > SHYNESS:
				_shy.erase(peer)
				peer.peer_disconnect_now()
	elif role == Role.GUEST and session and session.game:
		var orders: PackedByteArray = session.game.take_orders()
		if not orders.is_empty():
			_sent.append_array(Array(session.game.marks_of(orders, 0)))
			_send(_host_peer, ["orders", orders])


static func _version() -> String:
	return str(ProjectSettings.get_setting("application/config/version", ""))


func _send(peer: ENetPacketPeer, message: Array) -> void:
	if peer and peer.get_state() == ENetPacketPeer.STATE_CONNECTED:
		peer.send(0, var_to_bytes(message), ENetPacketPeer.FLAG_RELIABLE)


## Tell all guests who are in the match, or all if it has not begun.
func _tell(message: Array, except := "") -> void:
	var bytes := var_to_bytes(message)
	for peer: ENetPacketPeer in _peers:
		if _peers[peer] != except and peer.get_state() == ENetPacketPeer.STATE_CONNECTED:
			peer.send(0, bytes, ENetPacketPeer.FLAG_RELIABLE)


func _peer_of(who: String) -> ENetPacketPeer:
	return _peers.find_key(who)


func _end(reason: String) -> void:
	var id := match_id
	close()
	ended.emit(reason, id)


# Messages


## Somebody has connected and should say now who it is.
func _on_stranger(peer: ENetPacketPeer) -> void:
	var from := peer.get_remote_address()
	var same: Array = _shy.keys().filter(func(p: ENetPacketPeer) -> bool: return p.get_remote_address() == from)
	# In a match of the lobby everybody seems to be on this computer.
	if crossing == null and same.size() >= MOST_SHY_FROM_ONE or _shy.size() >= MOST_SHY:
		peer.peer_disconnect_now()
		return
	_shy[peer] = Time.get_ticks_msec()
	_send(peer, ["match", _nonce])


## The host says first which match this is. One of an earlier version does not, and will tell that it is a different one.
func _begin_to_speak() -> void:
	var mine := _connection
	await get_tree().create_timer(5.0).timeout
	if _connection == mine and _connection != null and _nonce == "":
		_say_hello("")


func _say_hello(nonce: String) -> void:
	# In a match of the lobby the ticket says everything, and the password has been proved before.
	_send(_host_peer, ["hello", PROTOCOL, _version(), "", "", "", _ticket] if crossing else ["hello", PROTOCOL, _version(), MatchSetup.my_name(), _key(nonce), word_of(nonce, password), ""])


func _on_packet(peer: ENetPacketPeer, bytes: PackedByteArray) -> void:
	if role == Role.HOST:
		if not _peers.has(peer):
			var hello: Variant = bytes_to_var(bytes) if bytes.size() <= LARGEST_HELLO else null
			if hello is Array and not hello.is_empty() and hello[0] is String and hello[0] == "hello" and _fits(hello, [TYPE_STRING, TYPE_INT, TYPE_STRING, TYPE_STRING, TYPE_STRING, TYPE_STRING, TYPE_STRING]) and _shy.erase(peer):
				_welcome(peer, hello)
			return
		var who: String = _peers[peer]
		if people[who].get("sent_away", false):
			return
		if bytes.size() > LARGEST_WORDS or not _may("messages", who) or not _may("bytes", who, bytes.size()):
			_send_away(who, "net.problem.flood", "net.was_flooding")
			return
	# Texts and numbers only; whatever else somebody sends is thrown away.
	var message: Variant = bytes_to_var(bytes)
	if not message is Array or message.is_empty() or not message[0] is String:
		return
	if role == Role.HOST:
		_from_guest(peer, _peers[peer], message)
	else:
		_from_host(message)


## Whether somebody may still do something, see LIMITS.
func _may(what: String, who: String, amount := 1.0) -> bool:
	var limit: Array = LIMITS[what]
	var now := Time.get_ticks_msec() / 1000.0
	var name := what + " " + who
	var left: Array = _left.get(name, [limit[0], now])
	var have := minf(left[0] + (now - left[1]) * limit[1], limit[0])
	_left[name] = [have - amount if have >= amount else have, now]
	return have >= amount


## A reason that this version knows. Whatever else the other side writes is not shown.
static func _reason(key: String) -> String:
	return key if key.begins_with("net.problem.") and Texts.of(key) != key else "net.problem.host_left"


## What somebody else has written, in one line and without signs that would change its look.
static func _plain(text: Variant, longest := 60) -> String:
	return str(text).replace("[", "(").replace("]", ")").strip_escapes().left(longest)


static func _fits(message: Array, types: Array) -> bool:
	if message.size() != types.size():
		return false
	for i in types.size():
		if typeof(message[i]) != types[i]:
			return false
	return true


func _welcome(peer: ENetPacketPeer, hello: Array) -> void:
	var problem := _objection(peer, hello)
	if problem != "":
		_send(peer, ["no", problem])
		peer.peer_disconnect_later()
		return
	var rating: Variant = null
	if crossing:
		# Who somebody is has been checked by the lobby.
		var ticket: Dictionary = _tickets[hello[6]]
		hello[3] = ticket.name
		hello[4] = _account_key(ticket.name)
		rating = ticket.rating
	var who := _known(hello[4])
	if who != "" and people[who].here:
		# Back again before the end of the old connection was noticed.
		var old := _peer_of(who)
		_on_gone(old)
		old.reset()
		who = _known(hello[4])
	if who == "":
		who = "p%d" % _next_id
		_next_id += 1
		people[who] = _person(who, _free_name(hello[3]), hello[4])
	people[who].rating = rating if rating == null else int(rating)
	people[who].here = true
	people[who].ready = NOT_READY
	_peers[peer] = who
	peer.set_timeout(0, 8000, 20000)
	_send(peer, ["welcome", who, title])
	announce("net.came", people[who].name, who)
	var place := _place_for(people[who].name) if setup and not running else -1
	if place >= 0:
		setup.set_who(place, who)
	tell_lobby()
	if running:
		if session.game.get_speed() > fastest():
			set_speed(1.0)
		_bring_in(who)


## Why somebody may not join, or an empty text.
func _objection(peer: ENetPacketPeer, hello: Array) -> String:
	if hello[1] != PROTOCOL or hello[2] != _version():
		return "net.problem.version"
	# Everybody who comes gets the whole world, which takes this computer some time.
	if running and not _may("come", _account_key(_tickets[hello[6]].name) if crossing and _tickets.has(hello[6]) else peer.get_remote_address()):
		return "net.problem.often"
	if crossing:
		if not _tickets.has(hello[6]):
			return "net.problem.lobby_only"
		var name: String = _tickets[hello[6]].name
		return _refusal(name, _account_key(name), "", true, false)
	return _refusal(hello[3], hello[4], peer.get_remote_address(), password == "" or hello[5] == word_of(_nonce, password), hello[5] == "")


func _refusal(name: String, key: String, from: String, may_enter: bool, said_nothing: bool) -> String:
	if key in _banned or from in _banned or name.to_lower() in _banned:
		return "net.problem.banned"
	if not may_enter:
		return "net.problem.needs_password" if said_nothing else "net.problem.password"
	if _peers.size() >= MOST_PEOPLE - 1:
		return "net.problem.full"
	if not running:
		return ""
	if session == null or not _may_go:
		return "net.problem.loading"
	var who := _known(key)
	if who == "" and str(Settings.value("net_late")) == "nobody":
		return "net.problem.late"
	# There is always room for those who play.
	var watching := people.values().filter(func(p: Dictionary) -> bool: return p.here and p.number <= 0 and p.who != who).size()
	if (who == "" or people[who].number <= 0) and watching >= int(Settings.number("net_watchers")):
		return "net.problem.full"
	return ""


## The short name of somebody who has been here before.
func _known(key: String) -> String:
	for who: String in people:
		if key != "" and people[who].key == key and who != my_id:
			return who
	return ""


## The place for somebody who comes: the one from before, the one with this name in a stored match, or the first without a person.
func _place_for(name: String) -> int:
	var wanted := str(Settings.value("net_assign"))
	if wanted == "nobody" or wanted == "buddies" and crossing and not _online().is_buddy(name):
		return -1
	var free := range(setup.players.size()).filter(_is_free)
	if _last_places.get(name, -1) in free:
		return _last_places[name]
	if not setup.stored.is_empty():
		for i: int in free:
			if without_rating(setup.players[i].name) == name:
				return i
	return free[0] if not free.is_empty() else -1


## Somebody who comes may take a place from the computer, but not in a stored match.
func _is_free(place: int) -> bool:
	return setup.players[place].who == "open" or setup.stored.is_empty() and setup.players[place].who in ["computer", "closed"]


## Names may not pretend to be somebody else's or contain formatting.
func _free_name(wanted: String) -> String:
	var name := _plain(wanted, LONGEST_NAME).strip_edges()
	if name == "":
		name = "?"
	var free := name
	var number := 2
	while people.values().any(func(p: Dictionary) -> bool: return p.name == free):
		free = "%s (%d)" % [name, number]
		number += 1
	return free


func _from_guest(peer: ENetPacketPeer, who: String, message: Array) -> void:
	var person: Dictionary = people[who]
	if LIMITS.has(message[0]) and not _may(message[0], who):
		return
	match message[0]:
		"say" when _fits(message, [TYPE_STRING, TYPE_STRING, TYPE_INT]):
			_pass_on(who, (message[1] as String).strip_escapes().left(LONGEST_TEXT), message[2])
		"ready" when _fits(message, [TYPE_STRING, TYPE_INT]) and not running and place_of(who) >= 0:
			if (person.ready == NOT_READY) != (message[1] == NOT_READY):
				announce("net.is_not_ready" if message[1] == NOT_READY else "net.is_ready", person.name)
			person.ready = clampi(message[1], NOT_READY, STAYS_READY)
			tell_lobby()
		"wish" when _fits(message, [TYPE_STRING, TYPE_STRING, TYPE_STRING, TYPE_INT]) and not running and setup:
			_grant(who, message[1], message[2], message[3])
		"loaded":
			person.loaded = true
			_begin_when_all_are_here()
		"orders" when _fits(message, [TYPE_STRING, TYPE_PACKED_BYTE_ARRAY]) and session and person.number > 0:
			if not session.game.add_orders(person.number, message[1]):
				peer.peer_disconnect_later()
		"done" when _fits(message, [TYPE_STRING, TYPE_INT]):
			person.done = message[1]
		"check" when _fits(message, [TYPE_STRING, TYPE_INT, TYPE_INT]):
			_compare(who, message[1], message[2])
		"pause" when _fits(message, [TYPE_STRING, TYPE_BOOL]) and _may_go and not watches(who):
			_pause(who, message[1])
		"flare" when _fits(message, [TYPE_STRING, TYPE_VECTOR3]) and session:
			_flare(who, message[1])


## What the host may say, and of which types it consists.
const WORDS_OF_HOST := {
	"match": [TYPE_STRING, TYPE_STRING], "no": [TYPE_STRING, TYPE_STRING], "welcome": [TYPE_STRING, TYPE_STRING, TYPE_STRING], "map": [TYPE_STRING, TYPE_STRING, TYPE_DICTIONARY, TYPE_PACKED_BYTE_ARRAY],
	"lobby": [TYPE_STRING, TYPE_DICTIONARY, TYPE_DICTIONARY], "said": [TYPE_STRING, TYPE_STRING, TYPE_STRING, TYPE_INT], "notice": [TYPE_STRING, TYPE_STRING, TYPE_STRING], "prepare": [TYPE_STRING, TYPE_DICTIONARY],
	"turn": [TYPE_STRING, TYPE_INT, TYPE_PACKED_BYTE_ARRAY], "go": [TYPE_STRING], "wait": [TYPE_STRING, TYPE_STRING], "pause": [TYPE_STRING, TYPE_STRING, TYPE_BOOL, TYPE_PACKED_STRING_ARRAY],
	"speed": [TYPE_STRING, TYPE_FLOAT], "flare": [TYPE_STRING, TYPE_INT, TYPE_VECTOR3], "links": [TYPE_STRING, TYPE_DICTIONARY]}


func _from_host(message: Array) -> void:
	if not _fits(message, WORDS_OF_HOST.get(message[0], [])):
		return
	match message[0]:
		"match" when my_id == "" and _nonce == "":
			_nonce = message[1].left(64) if message[1] != "" else "?"
			_say_hello(message[1].left(64))
		"no":
			_end(_reason(message[1]))
		"welcome" when my_id == "":
			my_id = message[1]
			title = _plain(message[2])
		"map":
			Maps.add_guest(message[1], message[2], message[3])
		"lobby" when my_id != "":
			var list := _sound_people(message[1])
			if not list.has(my_id):
				return
			people = list
			if not running:
				if setup == null:
					setup = MatchSetup.new(true)
				setup.take_from_net(message[2], my_id)
			changed.emit()
		"said":
			said.emit(message[1], message[2].strip_escapes().left(LONGEST_TEXT), message[3])
		"notice":
			if message[1].begins_with("net."):
				noticed.emit(Texts.of(message[1]).replace("%s", _plain(message[2])))
		"prepare" when my_id != "":
			var what := _sound_match(message[1])
			if what.is_empty():
				_end("net.problem.nonsense")
				return
			running = true
			session = null
			_may_go = false
			_waits_for = ""
			_early.clear()
			_reported = 0
			_what = what
			pausing = _what.pausing
			_expect_orders()
			beginning.emit(_what)
		"turn":
			_check_orders(message[2])
			if session and session.game:
				session.game.feed(message[1], message[2])
			elif _early.size() < MOST_EARLY:
				_early.append([message[1], message[2]])
		"go":
			_may_go = true
			_settles = 1
			_show_state()
		"wait":
			_waits_for = _plain(message[1])
			_show_state()
		"pause":
			pausing = _plain_names(message[3])
			noticed.emit(Texts.of("net.paused" if message[2] else "net.unpaused") % _plain(message[1]))
			_show_state()
		"speed":
			if session:
				session.game.set_speed(clampf(message[1], 0.0, FASTEST))
		"flare":
			if session and message[1] < session.game.player_count():
				session.show_flare(message[1], message[2])
		"links":
			for who: Variant in message[1]:
				var link: Variant = message[1][who]
				if people.has(who) and link is Array and _fits(link, [TYPE_INT, TYPE_INT]):
					people[who].merge({"ping": link[0], "silent": link[1]}, true)


static func _plain_names(list: PackedStringArray) -> PackedStringArray:
	return PackedStringArray(Array(list.slice(0, MOST_PEOPLE)).map(func(n: String) -> String: return _plain(n)))


## The people as the host tells them, without anything that does not belong there.
func _sound_people(list: Dictionary) -> Dictionary:
	var sound := {}
	for who: Variant in list:
		var told: Variant = list[who]
		if not who is String or not told is Dictionary or sound.size() >= MOST_PEOPLE:
			continue
		var person := _person(who.left(12), "?", "")
		for part: String in person:
			if told.has(part) and (typeof(told[part]) == typeof(person[part]) or part == "rating" and told[part] is int):
				person[part] = told[part]
		person.who = who
		person.name = _plain(person.name, 40)
		person.ready = clampi(person.ready, NOT_READY, STAYS_READY)
		person.number = clampi(person.number, -1, MatchSetup.MOST_PLAYERS)
		sound[who] = person
	return sound


## The match that the host wants to begin, or nothing if it makes no sense.
static func _sound_match(told: Dictionary) -> Dictionary:
	var sound := {"map": "", "settings": "", "title": "", "speed": 1.0, "viewer": -1, "pausing": PackedStringArray()}
	for part: String in sound:
		if typeof(told.get(part)) != typeof(sound[part]):
			return {}
		sound[part] = told[part]
	if not Maps.sounds_right(sound.map) or sound.settings != "" and not JSON.parse_string(sound.settings) is Dictionary:
		return {}
	sound.title = _plain(sound.title, 80)
	sound.speed = clampf(sound.speed, 0.0, FASTEST)
	sound.viewer = clampi(sound.viewer, -1, MatchSetup.MOST_PLAYERS)
	sound.pausing = _plain_names(sound.pausing)
	for part: String in ["map_bytes", "state"]:
		var packed: Variant = told.get(part)
		if not packed is Array or not _fits(packed, [TYPE_INT, TYPE_PACKED_BYTE_ARRAY]) or packed[0] >= LARGEST_STATE:
			return {}
		sound[part] = _unpack(packed)
	return sound


# Whether the host is honest


## The world is loaded anew. Orders from before may already be part of it, may still come, or are lost.
func _expect_orders() -> void:
	_remembers = _sent_in == match_id
	_sent_before = _sent_before + _sent if _remembers else []
	_sent = []
	_sent_in = match_id
	_settles = MOST_EARLY


## The orders of the player who sits here have to come back from the host just as they were sent, and none besides.
func _check_orders(orders: PackedByteArray) -> void:
	var number: int = me().get("number", -1)
	if number > 0 and match_id > 0:
		for mark: int in ClassDB.class_call_static("Game", "marks_of", orders, number):
			if not _sent.is_empty() and _sent[0] == mark:
				_sent.remove_at(0)
			elif _settles > 0 and mark in _sent_before:
				_sent_before = _sent_before.slice(_sent_before.find(mark) + 1)
			elif _settles <= 0 or _remembers:
				forged.emit()
				return
	if _settles > 0:
		_settles -= 1
		if _settles == 0:
			_sent_before.clear()


func _on_gone(peer: ENetPacketPeer, farewell := 0) -> void:
	if role == Role.GUEST:
		_end(("net.problem.no_way" if crossing else "net.problem.nobody") if _tried >= 0.0 else "net.problem.host_left" if farewell == FAREWELL else "net.problem.lost")
		return
	_heard.erase(peer)
	_shy.erase(peer)
	if not _peers.has(peer):
		return
	var who: String = _peers[peer]
	_peers.erase(peer)
	if not people[who].get("sent_away", false):
		announce("net.left", people[who].name)
	people[who].here = false
	people[who].erase("sent_away")
	if people[who].name in pausing:
		_pause(who, false)
	if not running:
		people.erase(who)
		if setup:
			for i in setup.players.size():
				if setup.players[i].who == who:
					setup.set_who(i, "open")
	else:
		_begin_when_all_are_here()
	tell_lobby()


## A line for everybody, each in the own language. `name` takes the place of %s in it.
func announce(key: String, name: String, except := "") -> void:
	noticed.emit(Texts.of(key).replace("%s", name))
	_tell(["notice", key, name], except)


# Before the match


## The host has changed something, or somebody has come or gone.
func tell_lobby() -> void:
	if setup:
		for who: String in people if not running else {}:
			_last_places[people[who].name] = place_of(who)
		_introduce_map()
		_tell(["lobby", _public_people(), setup.store_for_net(my_id)])
	changed.emit()


## A map that the host has made is unknown to the guests, so they need its description and its picture.
func _introduce_map() -> void:
	var map := setup.map
	if role != Role.HOST or not map.begins_with("own/"):
		return
	var file := Maps.OWN.path_join(map.trim_prefix("own/"))
	var version := map + str(FileAccess.get_modified_time(file + ".json"))
	var message: Array = []
	for peer: ENetPacketPeer in _peers:
		if _known_maps.get(peer, "") == version or not peer.is_active():
			continue
		if message.is_empty():
			var picture := Maps.preview(map)
			message = ["map", map, Maps.facts(map), picture.get_image().save_webp_to_buffer(true, 0.8) if picture else PackedByteArray()]
		_known_maps[peer] = version
		_send(peer, message)


## Nobody has to know the keys of the others.
func _public_people() -> Dictionary:
	var list := people.duplicate(true)
	for who: String in list:
		list[who].erase("key")
	return list


func set_ready(state: int) -> void:
	_send(_host_peer, ["ready", state])


## The match has become a different one than the others have agreed to.
func unready() -> void:
	for person: Dictionary in people.values():
		if person.ready == READY:
			person.ready = NOT_READY
			_send(_peer_of(person.who), ["notice", "net.different_now", ""])


## A guest wants another civilization, colour or team.
func wish(civ: String, colour: String, team: int) -> void:
	_send(_host_peer, ["wish", civ, colour, team])


func _grant(who: String, civ: String, colour: String, team: int) -> void:
	for i in setup.players.size():
		var player := setup.players[i]
		if player.who != who or setup.fixed():
			continue
		if not player.get("civ_fixed", false) and (civ == "random" or civ in Civs.playable()):
			player.civ = civ
		if colour in MatchSetup.COLOURS and setup.players.all(func(p: Dictionary) -> bool: return p == player or p.colour != colour):
			player.colour = colour
		if not setup.teams_locked or team >= -1 and team < 4:
			player.team = clampi(team, -1, 3)
	setup.changed.emit()


## Send somebody away, by name or short name. They may come back.
func kick(who: String) -> void:
	_send_away(who, "net.problem.kicked", "net.was_kicked")


## Send somebody away for good.
func ban(who: String) -> void:
	_send_away(who, "net.problem.banned", "net.was_banned")


func _send_away(who: String, reason: String, news: String) -> void:
	for other: String in people:
		if not people.has(who) and people[other].name.to_lower() == who.to_lower():
			who = other
	var peer := _peer_of(who)
	if role != Role.HOST or peer == null:
		return
	if news == "net.was_banned":
		_banned.append_array([people[who].key, people[who].name.to_lower()])
		if crossing == null:
			_banned.append(peer.get_remote_address())
	announce(news, people[who].name, who)
	people[who].sent_away = true
	_send(peer, ["no", reason])
	peer.peer_disconnect_later()


func everybody_ready() -> bool:
	return people.values().all(func(p: Dictionary) -> bool: return p.ready != NOT_READY or place_of(p.who) < 0)


## Write something. `to` is one of the TO_ numbers or the number of a player.
func say(text: String, to := TO_ALL) -> void:
	if role == Role.HOST:
		_pass_on(my_id, text.left(LONGEST_TEXT), to)
	else:
		_send(_host_peer, ["say", text, to])


## The number that reaches one person, whether playing or watching.
func address_of(who: String) -> int:
	return people[who].number if not watches(who) else TO_PERSON + who.to_int()


func _pass_on(from: String, text: String, to: int) -> void:
	for who: String in people:
		if not people[who].here or not _may_read(from, who, to) and who != from:
			continue
		if who == my_id:
			said.emit(from, text, to)
		else:
			_send(_peer_of(who), ["said", from, text, to])


func _may_read(from: String, reader: String, to: int) -> bool:
	if to == TO_ALL or session == null:
		return true
	var number: int = people[reader].number
	match to:
		TO_WATCHERS:
			return watches(reader)
		TO_ALLIES, TO_ENEMIES:
			return _friends(people[from].number, number) if to == TO_ALLIES else _foes(people[from].number, number)
	# Whoever watches has nothing to tell those who play.
	return (to == number or to == TO_PERSON + reader.to_int()) and (watches(reader) or not watches(from))


func _friends(one: int, other: int) -> bool:
	return one > 0 and other > 0 and session.game.player(one).stances[other] > 0 and session.game.player(other).stances[one] > 0


func _foes(one: int, other: int) -> bool:
	return one > 0 and other > 0 and session.game.player(one).stances[other] < 0


# The match


## The host begins: everybody loads the same match.
func start(what: Dictionary) -> void:
	running = true
	_may_go = false
	_first_turn = 0
	_history.clear()
	_checks.clear()
	_repairs.clear()
	pausing.clear()
	_waits_for = ""
	for i in setup.players.size():
		if people.has(setup.players[i].who) or setup.players[i].who == "me":
			people[my_id if setup.players[i].who == "me" else setup.players[i].who].number = i + 1
	for who: String in people:
		people[who].loaded = false
		people[who].done = 0
	_what = what
	tell_lobby()


## The host has prepared the match, so the guests may begin with the same map.
func share_match(map_bytes: PackedByteArray, state: PackedByteArray) -> void:
	_what.map_bytes = map_bytes
	_what.state = state
	for who: String in people:
		if who != my_id:
			_prepare(who, _what)


static func _pack(bytes: PackedByteArray) -> Array:
	return [bytes.size(), bytes.compress(FileAccess.COMPRESSION_ZSTD) if not bytes.is_empty() else bytes]


static func _unpack(packed: Array) -> PackedByteArray:
	return (packed[1] as PackedByteArray).decompress(packed[0], FileAccess.COMPRESSION_ZSTD) if packed[0] > 0 and packed[0] < LARGEST_STATE else PackedByteArray()


func _prepare(who: String, what: Dictionary) -> void:
	var own := {"map": what.map, "settings": what.settings, "map_bytes": _pack(what.get("map_bytes", PackedByteArray())), "state": _pack(what.get("state", PackedByteArray())), "title": what.get("title", ""), "speed": what.get("speed", 1.0), "viewer": people[who].number, "pausing": pausing}
	people[who].loaded = false
	_send(_peer_of(who), ["prepare", own])


## The match is on the screen of this computer.
func attach(to: Session) -> void:
	session = to
	session.net = self
	_show_state()
	session.game.checked.connect(_on_checked)
	if role == Role.HOST:
		_first_turn = session.game.turn_number()
		session.game.handed_out.connect(_on_handed_out)
		people[my_id].loaded = true
		_begin_when_all_are_here()
	else:
		for pair: Array in _early:
			session.game.feed(pair[0], pair[1])
		_early.clear()
		session.turned.connect(_report)
		_send(_host_peer, ["loaded"])


func _begin_when_all_are_here() -> void:
	if session == null or _may_go or people.values().any(func(p: Dictionary) -> bool: return p.here and not p.loaded):
		return
	_may_go = true
	_show_state()
	_tell(["go"])


## Whether time stands still, and because of whom.
func _show_state() -> void:
	if session == null:
		return
	session.game.held = not _may_go or role == Role.HOST and _waits_for != ""
	session.game.paused = not pausing.is_empty()
	if not _may_go:
		session.waits_for = Texts.of("net.waiting")
	elif not pausing.is_empty():
		session.waits_for = Texts.of("net.paused_by") % ", ".join(pausing)
	else:
		session.waits_for = Texts.of("net.waiting_for") % _waits_for if _waits_for != "" else ""


func _on_handed_out(number: int, orders: PackedByteArray) -> void:
	if number == _first_turn + _history.size():
		_history.append(orders)
	_tell(["turn", number, orders])


func _report(number: int, _news: Array) -> void:
	if number - _reported >= REPORT:
		_reported = number
		_send(_host_peer, ["done", number])


## Bring somebody into the running match, or back into it.
func _bring_in(who: String) -> void:
	if session == null:
		return
	var kept: Dictionary = session.game.save_for_guest()
	if kept.is_empty():
		return
	var what := _what.duplicate()
	what.state = kept.state
	what.map_bytes = session.game.made_map()
	what.speed = session.game.get_speed()
	people[who].done = kept.turn
	_prepare(who, what)
	var peer := _peer_of(who)
	for i in range(kept.turn - _first_turn, _history.size()):
		_send(peer, ["turn", _first_turn + i, _history[i]])
	_send(peer, ["wait", _waits_for])
	_send(peer, ["go"])


## Nobody may fall too far behind. For those who only watch the match goes on, unless the host wants it otherwise.
func _look_after() -> void:
	if session == null or not _may_go:
		return
	var patience := int(Settings.number("net_lag"))
	var slow := ""
	for who: String in people:
		var person: Dictionary = people[who]
		if who == my_id or not person.here or not person.loaded or person.done == 0 or person.number <= 0 and patience < 0:
			continue
		if session.game.turn_number() - person.done > LEASH + (patience if person.number <= 0 else 0):
			slow = person.name
	if slow != _waits_for:
		_waits_for = slow
		_show_state()
		_tell(["wait", slow])


func _on_checked(number: int, checksum: int) -> void:
	if role == Role.HOST:
		_checks[number] = checksum
		_checks.erase(number - 1500)
	else:
		_send(_host_peer, ["check", number, checksum])


## Everybody has to see the same match. Whoever does not gets the state of the host once more.
func _compare(who: String, number: int, checksum: int) -> void:
	if not _checks.has(number) or _checks[number] == checksum:
		return
	printerr("NET %s sees another match in turn %d" % [people[who].name, number])
	_repairs[who] = _repairs.get(who, 0) + 1
	if _repairs[who] > MOST_REPAIRS:
		_send(_peer_of(who), ["no", "net.problem.different"])
		_peer_of(who).peer_disconnect_later()
		return
	announce("net.repaired", people[who].name)
	_bring_in(who)


## Stop the match, or say that one oneself wants to go on.
func pause(on: bool) -> void:
	if role == Role.HOST:
		_pause(my_id, on)
	else:
		_send(_host_peer, ["pause", on])


func _pause(who: String, on: bool) -> void:
	var name: String = people[who].name
	if session == null or not _may_go or on == (name in pausing):
		return
	if on:
		pausing.append(name)
	else:
		pausing.remove_at(pausing.find(name))
	noticed.emit(Texts.of("net.paused" if on else "net.unpaused") % name)
	_show_state()
	_tell(["pause", name, on, pausing])


## As long as somebody plays the match must not run away from them.
func fastest() -> float:
	return FASTEST_PLAYED if people.keys().any(func(who: String) -> bool: return people[who].here and not watches(who)) else FASTEST


func set_speed(speed: float) -> void:
	if role == Role.HOST:
		speed = minf(speed, fastest())
		session.game.set_speed(speed)
		_tell(["speed", speed])


## Show a place to all allies. Whoever watches shows it to the others who watch.
func flare(place: Vector3) -> void:
	if role == Role.HOST:
		_flare(my_id, place)
	else:
		_send(_host_peer, ["flare", place])


func _flare(from: String, place: Vector3) -> void:
	var number: int = people[from].number
	for who: String in people:
		if people[who].here and (who == from or watches(who) or not watches(from) and _friends(number, people[who].number)):
			if who == my_id:
				session.show_flare(number, place)
			else:
				_send(_peer_of(who), ["flare", number, place])


# Quality of the connections


## The host measures how long everybody takes to answer and tells the others. Both sides send something every second,
## so that silence means that the connection is bad.
func _measure() -> void:
	if role == Role.GUEST:
		if _tried < 0.0:
			_send(_host_peer, ["alive"])
		return
	var links := {}
	for peer: ENetPacketPeer in _peers:
		var person: Dictionary = people[_peers[peer]]
		person.ping = int(peer.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME))
		# Whoever still loads the match has no time to say anything.
		person.silent = Time.get_ticks_msec() - int(_heard.get(peer, Time.get_ticks_msec())) if person.loaded else 0
		links[_peers[peer]] = [person.ping, person.silent]
	_tell(["links", links])


## How long nothing came from the host, in milliseconds.
func silence() -> int:
	return Time.get_ticks_msec() - int(_heard.get(_host_peer, Time.get_ticks_msec())) if role == Role.GUEST else 0


# Finding each other


## Answer everybody in the same network who looks for a match.
func _answer_searchers() -> void:
	if _search == null or role != Role.HOST:
		return
	while _search.get_available_packet_count() > 0:
		var question := _search.get_packet().get_string_from_utf8()
		if question != QUESTION:
			continue
		var places := range(setup.players.size()).filter(_is_free).size() if setup and not running else 0
		var facts := {"title": title, "host": people[my_id].name, "port": port, "version": _version(), "map": setup.map if setup else "", "people": people.size(), "open": places, "locked": password != "", "running": running, "late": str(Settings.value("net_late")) != "nobody"}
		_search.set_dest_address(_search.get_packet_ip(), _search.get_packet_port())
		_search.put_packet(JSON.stringify(facts).to_utf8_buffer())


## Addresses under which others in the same network reach this computer.
static func own_addresses() -> PackedStringArray:
	var found: PackedStringArray = []
	for address in IP.get_local_addresses():
		if address.count(".") == 3 and not address.begins_with("127.") and not address.begins_with("169.254."):
			found.append(address)
	return found


## Ask the router to let people from the internet in. Takes a few seconds; `answer` gets the outer address or "".
func open_router(answer: Callable) -> void:
	if _router:
		return
	_router = Thread.new()
	var wanted := outside_port()
	_router.start(func() -> void:
		var router := UPNP.new()
		var outer := ""
		if router.discover(2000, 2, "InternetGatewayDevice") == UPNP.UPNP_RESULT_SUCCESS and router.get_gateway() and router.get_gateway().is_valid_gateway():
			if router.add_port_mapping(wanted, wanted, "Zero Aeterna", "UDP", 6 * 3600) == UPNP.UPNP_RESULT_SUCCESS or router.add_port_mapping(wanted, wanted, "Zero Aeterna", "UDP") == UPNP.UPNP_RESULT_SUCCESS:
				outer = router.query_external_address()
		_on_router.call_deferred(router, wanted, outer, answer))


func _on_router(router: UPNP, wanted: int, outer: String, answer: Callable) -> void:
	if role == Role.HOST and outside_port() == wanted:
		_router_unit = router if outer != "" else null
		_router_address = outer
		answer.call(outer)
	elif outer != "":
		# The match is over already.
		_shut(router, wanted)


## The router closes the way in again when the match is over.
func _close_router() -> void:
	if _router:
		_finishing.append(_router)
		_router = null
	if _router_unit:
		_shut(_router_unit, outside_port())
	_router_unit = null
	_router_address = ""


func _shut(router: UPNP, at: int) -> void:
	var thread := Thread.new()
	thread.start(func() -> void: router.delete_port_mapping(at, "UDP"))
	_finishing.append(thread)
