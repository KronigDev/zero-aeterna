class_name Online
extends Node
## The connection to the server of the game lobby: who is there, which matches are open, and what everybody writes.
## The server decides everything; here is only what it has said. See rust/lobby/src/protocol.rs.

signal changed(part: String)                     # state, people, matches, me, subject, lists or lines
signal told(message: Dictionary)                 # everything that the server says, after it was understood
signal doubted(fingerprint: String, other: bool) # the certificate is unknown, or another one than before

enum State { OFF, CONNECTING, CONNECTED, INSIDE }

const PROTOCOL := 1
const PORT := 20597
## Where the server of this version is, and its certificate if it has made it itself.
const HOME := "res://net/lobby.json"
const OWN_NAME := "zero-aeterna-lobby"
## Stands in place of a certificate for servers whose own is confirmed by a public authority.
const CONFIRMED := "confirmed"
const PLAYER := 0
const MODERATOR := 1
const ADMINISTRATOR := 2
const PATIENCE := 12000
const MOST_LINES := 500
## Seconds before the next try after the connection broke.
const PAUSES: Array[int] = [1, 2, 4, 8, 15, 30]
const LIST_EVERY := 500

var state := State.OFF
## Why there is no connection any more: {why, text, by, until}
var farewell := {}
var server := ""
## What the server says about itself.
var hello := {}
## name, role, rating, muted
var me := {}
var people := {}                                 # name in small letters -> {name, role, rating, state, muted}
var matches := {}                                # number -> {id, host, started, facts}
var buddies: PackedStringArray = []
var ignored: PackedStringArray = []
var subject := ""
## What stands in the chat: {kind, at, from, text, ...}
var lines: Array[Dictionary] = []
var terms := {}
## The code to write down, as long as nobody has seen it.
var recovery := ""
## Rated matches that the server knows and that are not decided yet.
var counting: Array = []
## The server is not reached, but the game keeps trying.
var trying_again := false
## Somebody has chosen to be away.
var away := false

var _socket: WebSocketPeer
var _greeted := false
var _begun := 0
var _tries := 0
var _next_try := 0
var _token := ""
var _remember := false
var _login := {}                                 # what to say after the greeting
var _seen_certificate := ""
var _net: Net
var _addresses := []
var _told_state := ""
var _told_facts := ""
var _next_list := 0
var _knocks := {}
## What has been sent and is waiting for an answer: name of the message -> what to do.
var _running_match := {}


func _init(net: Net) -> void:
	_net = net


static func home() -> Dictionary:
	var file: Variant = JSON.parse_string(FileAccess.get_file_as_string(HOME)) if FileAccess.file_exists(HOME) else null
	return file if file is Dictionary else {}


## The server that is used: the one the player has chosen, or the one of this version.
static func chosen_server() -> String:
	if Main.app and Main.app.options.get("lobby", "") != "":
		return Main.app.options.lobby
	var own := str(Settings.value("lobby_server")).strip_edges()
	return own if own != "" else str(home().get("server", ""))


func inside() -> bool:
	return state == State.INSIDE


func my_name() -> String:
	return me.get("name", "")


func is_moderator() -> bool:
	return int(me.get("role", PLAYER)) >= MODERATOR


func is_me(name: String) -> bool:
	return name.to_lower() == my_name().to_lower()


func person(name: String) -> Dictionary:
	return people.get(name.to_lower(), {})


func is_buddy(name: String) -> bool:
	return _has(buddies, name)


func is_ignored(name: String) -> bool:
	return _has(ignored, name)


static func _has(list: PackedStringArray, name: String) -> bool:
	for other in list:
		if other.to_lower() == name.to_lower():
			return true
	return false


## The stored login for the server that is used now: {name, token} or nothing.
func stored_login() -> Dictionary:
	return Settings.table("lobby_logins").get(chosen_server(), {})


func _store_login(token: String) -> void:
	var all := Settings.table("lobby_logins")
	if token == "":
		all.erase(server)
	else:
		all[server] = {"name": my_name(), "token": token}
	Settings.put("lobby_logins", all)


# Connection


## Connect and then say something, such as a login.
func open(then := {}, remember := false) -> void:
	_login = then
	_remember = remember
	if state == State.CONNECTED and server == chosen_server():
		_say_login()
		return
	_drop()
	server = chosen_server()
	farewell = {}
	_tries = 0
	_connect()


func login(name: String, password: String, remember: bool) -> void:
	open({"do": "login", "name": name, "password": password, "remember": true}, remember)


func login_again() -> void:
	open({"do": "return", "token": stored_login().get("token", "")}, true)


func register(name: String, password: String, remember: bool) -> void:
	open({"do": "register", "name": name, "password": password, "terms": terms.get("version", ""), "remember": true}, remember)


func recover(name: String, code: String, password: String) -> void:
	open({"do": "recover", "name": name, "code": code, "password": password}, false)


func ask_terms() -> void:
	open({"do": "terms"})


## Leave the lobby. The login stays stored if the player wanted that.
func close() -> void:
	if state == State.INSIDE and _token != "" and not _remember:
		say({"do": "logout", "token": _token})
	_token = ""
	_drop()
	_forget()
	farewell = {}
	_set_state(State.OFF)


## Leave the lobby and forget the stored login.
func logout() -> void:
	if state == State.INSIDE:
		say({"do": "logout", "token": _token})
	_store_login("")
	_remember = false
	_token = ""
	close()


func _forget() -> void:
	people.clear()
	matches.clear()
	lines.clear()
	me = {}
	buddies.clear()
	ignored.clear()
	subject = ""
	away = false
	counting.clear()
	recovery = ""


func _drop() -> void:
	trying_again = false
	_next_try = 0
	if _socket:
		_socket.close()
		# The farewell has to leave the computer before the connection is forgotten.
		_socket.poll()
		_socket = null


func _set_state(new: State) -> void:
	state = new
	changed.emit("state")


## host[:port], with ws:// in front for a server on this computer that does not encrypt.
static func _parts(address: String) -> Dictionary:
	var plain := address.begins_with("ws://")
	var rest := address.trim_prefix("ws://").trim_prefix("wss://").trim_suffix("/")
	var port := PORT
	var cut := rest.rfind(":")
	if cut > 0 and rest.count(":") == 1 or rest.contains("]:"):
		port = int(rest.substr(cut + 1))
		rest = rest.left(cut)
	var name := rest.trim_prefix("[").trim_suffix("]")
	return {"host": name, "url": ("[%s]" % name if name.contains(":") else name), "port": port, "plain": plain and name in ["localhost", "127.0.0.1", "::1"]}


static func _certificate_for(address: String) -> String:
	var own: String = Settings.table("lobby_certificates").get(address, "")
	if own == CONFIRMED:
		return ""
	var built := home()
	return own if own != "" else str(built.get("certificate", "")) if address == built.get("server", "") else ""


func _connect() -> void:
	var parts := _parts(server)
	if parts.host == "":
		_fail("no_server")
		return
	_greeted = false
	_begun = Time.get_ticks_msec()
	_socket = WebSocketPeer.new()
	_socket.inbound_buffer_size = 1 << 22
	_socket.outbound_buffer_size = 1 << 18
	_socket.max_queued_packets = 8192
	_socket.heartbeat_interval = 20.0
	var tls: TLSOptions = null
	if not parts.plain:
		var known := _certificate_for(server)
		var certificate := X509Certificate.new()
		if known != "" and certificate.load_from_string(known) == OK:
			tls = TLSOptions.client(certificate, OWN_NAME)
		else:
			tls = TLSOptions.client()
	var error := _socket.connect_to_url("%s://%s:%d/" % ["ws" if parts.plain else "wss", parts.url, parts.port], tls)
	if error != OK:
		_fail("nobody")
		return
	if state != State.INSIDE:
		_set_state(State.CONNECTING)


func _fail(why: String, more := {}) -> void:
	_drop()
	farewell = more.duplicate()
	farewell.why = why
	_set_state(State.OFF)


## The connection did not come about, or it broke.
func _on_closed() -> void:
	var opened := _greeted
	_socket = null
	if opened or trying_again:
		if state == State.INSIDE or trying_again:
			_try_later()
		else:
			_fail("lost")
		return
	if _parts(server).plain:
		_fail("nobody")
		return
	# Perhaps the server has made its certificate itself. Then the player decides whether to trust it.
	var found := await _fetch_certificate()
	if state != State.CONNECTING or _socket:
		return
	var known := _certificate_for(server)
	if found == "" or found == known:
		_fail("nobody")
	else:
		_seen_certificate = found
		if Main.app.testing() and not Main.app.options.has("doubt"):
			trust()
		else:
			doubted.emit(fingerprint(found), known != "" or Settings.table("lobby_certificates").has(server))


func _try_later() -> void:
	trying_again = true
	_next_try = Time.get_ticks_msec() + PAUSES[mini(_tries, PAUSES.size() - 1)] * 1000
	_tries += 1
	_login = {"do": "return", "token": _token}
	changed.emit("state")


## The player trusts the certificate that the server has shown.
func trust() -> void:
	_remember_certificate(_seen_certificate)
	_connect()


func _remember_certificate(certificate: String) -> void:
	var all := Settings.table("lobby_certificates")
	if all.get(server) != certificate:
		all[server] = certificate
		Settings.put("lobby_certificates", all)


func distrust() -> void:
	_fail("distrusted")


## The certificate that the server has made itself, or an empty text.
func _fetch_certificate() -> String:
	var parts := _parts(server)
	var stream := StreamPeerTCP.new()
	var begun := Time.get_ticks_msec()
	if stream.connect_to_host(parts.host, parts.port) != OK:
		return ""
	while stream.get_status() == StreamPeerTCP.STATUS_CONNECTING and Time.get_ticks_msec() - begun < 5000:
		stream.poll()
		await get_tree().process_frame
	if stream.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		return ""
	stream.put_data("GET /certificate HTTP/1.1\r\nHost: lobby\r\n\r\n".to_utf8_buffer())
	var bytes := PackedByteArray()
	while stream.get_status() == StreamPeerTCP.STATUS_CONNECTED and bytes.size() < 20000 and Time.get_ticks_msec() - begun < 8000:
		stream.poll()
		if stream.get_status() == StreamPeerTCP.STATUS_CONNECTED and stream.get_available_bytes() > 0:
			bytes.append_array(stream.get_data(stream.get_available_bytes())[1])
		await get_tree().process_frame
	var text := bytes.get_string_from_utf8()
	var from := text.find("-----BEGIN CERTIFICATE-----")
	var to := text.find("-----END CERTIFICATE-----")
	if from < 0 or to < from:
		return ""
	text = text.substr(from, to - from) + "-----END CERTIFICATE-----\n"
	return text if X509Certificate.new().load_from_string(text) == OK else ""


## What people compare to be sure that nobody has put another certificate in its place.
static func fingerprint(pem: String) -> String:
	var inner := ""
	for line in pem.split("\n"):
		if not line.begins_with("-----"):
			inner += line.strip_edges()
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(Marshalls.base64_to_raw(inner))
	var text := hash.finish().hex_encode().to_upper()
	var parts: PackedStringArray = []
	for i in 16:
		parts.append(text.substr(i * 4, 4))
	return " ".join(parts)


func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()
	if trying_again and _socket == null and now >= _next_try:
		_connect()
	if _socket == null:
		return
	_socket.poll()
	while _socket and _socket.get_available_packet_count() > 0:
		var message: Variant = JSON.parse_string(_socket.get_packet().get_string_from_utf8())
		if message is Dictionary and message.get("is") is String:
			_on_message(message)
	if _socket == null:
		return
	if _socket.get_ready_state() == WebSocketPeer.STATE_CLOSED or not _greeted and now - _begun > PATIENCE:
		_on_closed()
		return
	if state == State.INSIDE and not trying_again:
		_show_state()
		if now >= _next_list:
			_next_list = now + LIST_EVERY
			_show_match()


func say(message: Dictionary) -> void:
	if _socket and _socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_socket.send_text(JSON.stringify(message))


func _say_login() -> void:
	if not _login.is_empty():
		say(_login)
		if _login.do != "return":
			_login = {}


# What the server says


func _on_message(message: Dictionary) -> void:
	match message.is:
		"hello":
			hello = message
			_greeted = true
			if not _parts(server).plain and _certificate_for(server) == "":
				# From now on another kind of certificate would be suspicious.
				_remember_certificate(CONFIRMED)
			say({"do": "hello", "protocol": PROTOCOL, "version": Net._version()})
			_find_server()
			if state != State.INSIDE:
				_set_state(State.CONNECTED)
			_say_login()
		"terms":
			terms = message
		"in":
			_come_in(message)
		"no":
			if message.why == "token" and message.to == "return":
				# The stored login is not valid any more.
				_store_login("")
				if state == State.INSIDE:
					_forget()
					trying_again = false
					_set_state(State.CONNECTED)
		"out":
			_on_out(message)
			return
		"person":
			var known := people.has((message.person.name as String).to_lower())
			people[(message.person.name as String).to_lower()] = message.person
			if is_me(message.person.name):
				me.merge(message.person, true)
				changed.emit("me")
			elif not known:
				_add_line({"kind": "came", "from": message.person.name})
			changed.emit("people")
		"gone":
			people.erase((message.name as String).to_lower())
			_add_line({"kind": "left", "from": message.name})
			changed.emit("people")
		"match":
			matches[int(message.match.id)] = message.match
			changed.emit("matches")
		"match_gone":
			matches.erase(int(message.id))
			changed.emit("matches")
		"said":
			message.kind = "announce" if message.get("announce", false) else "said"
			_add_line(message)
		"whisper":
			message.kind = "whisper"
			_add_line(message)
		"unsaid":
			var gone: Array = message.lines.map(func(n: float) -> int: return int(n))
			lines = lines.filter(func(l: Dictionary) -> bool: return int(l.get("line", -1)) not in gone)
			changed.emit("lines")
		"event", "rated", "complaint", "void":
			message.kind = message.is
			if message.is != "complaint" or is_moderator():
				_add_line(message)
			if message.is in ["rated", "void"]:
				counting.erase(int(message.id))
		"subject":
			subject = message.text
			_add_line({"kind": "subject", "from": message.by, "text": message.text})
			changed.emit("subject")
		"related":
			buddies = PackedStringArray(message.buddies)
			ignored = PackedStringArray(message.ignored)
			changed.emit("lists")
		"muted", "unmuted":
			me.punishment = message if message.is == "muted" else {}
			changed.emit("me")
		"account":
			if message.what == "password":
				_token = message.token
				if _remember:
					_store_login(_token)
			else:
				recovery = message.code
		"counts":
			counting.append(int(message.id))
		"hosting":
			_net.on_hosting(message)
			_told_facts = ""
		"outside":
			_net.on_outside()
		"knock":
			say({"do": "answer", "ticket": message.ticket, "problem": _net.answer_knock(message)})
		"joining":
			_net.on_joining(message)
		"way":
			_net.on_way(message)
		"refused":
			_net.on_refused(message)
	told.emit(message)


func _come_in(message: Dictionary) -> void:
	if not message.name is String or not LobbyWords.is_name(message.name):
		_fail("nonsense")
		return
	var again := trying_again
	trying_again = false
	_tries = 0
	_login = {}
	me = {"name": message.name, "role": int(message.role), "rating": message.rating, "punishment": message.muted if message.muted is Dictionary else {}}
	if message.get("token") is String:
		_token = message.token
	elif _token == "":
		_token = stored_login().get("token", "")
	if _remember and _token != "":
		_store_login(_token)
	if message.get("code") is String:
		recovery = message.code
	subject = message.subject
	buddies = PackedStringArray(message.buddies)
	ignored = PackedStringArray(message.ignored)
	counting = (message.open as Array).map(func(n: float) -> int: return int(n))
	people.clear()
	for one: Dictionary in message.people:
		people[(one.name as String).to_lower()] = one
	matches.clear()
	for one: Dictionary in message.matches:
		matches[int(one.id)] = one
	if again:
		_add_line({"kind": "back"})
	else:
		lines.clear()
		var most := int(Settings.number("lobby_history"))
		for one: Dictionary in (message.history as Array).slice(-most) if most > 0 else []:
			one.kind = "announce" if one.get("announce", false) else "said"
			one.old = true
			_add_line(one)
	_told_state = ""
	_told_facts = ""
	_send_reports()
	# The match that is open here has disappeared from the list with the old connection.
	if again and _net.match_id > 0:
		if _net.hosts():
			show_match_again()
		if _net.running and _net.match_id in counting:
			say({"do": "resume", "id": _net.match_id})
	_set_state(State.INSIDE)
	for part: String in ["me", "people", "matches", "lists", "subject", "lines"]:
		changed.emit(part)


func _on_out(message: Dictionary) -> void:
	if message.why == "restart" and state == State.INSIDE:
		_socket = null
		_try_later()
		return
	var was_inside := state == State.INSIDE
	if message.why == "deleted":
		_store_login("")
	if message.why in ["logout"]:
		return
	_token = ""
	_fail(message.why, message)
	if was_inside:
		_forget()
	told.emit(message)


func _add_line(line: Dictionary) -> void:
	line.at = int(line.get("at", Time.get_unix_time_from_system()))
	lines.append(line)
	if lines.size() > MOST_LINES:
		lines = lines.slice(-MOST_LINES)
	changed.emit("line")


## Find out where to send datagrams.
func _find_server() -> void:
	var told: Dictionary = hello.get("udp", {})
	var name := str(told.get("host", ""))
	if name == "":
		name = _parts(server).host
	var port := int(told.get("port", PORT))
	_addresses.clear()
	if name.is_valid_ip_address():
		_addresses.append(name)
	else:
		for kind: IP.Type in [IP.TYPE_IPV4, IP.TYPE_IPV6]:
			var number := IP.resolve_hostname_queue_item(name, kind)
			while number >= 0 and IP.get_resolve_item_status(number) == IP.RESOLVER_STATUS_WAITING:
				await get_tree().process_frame
			var found := IP.get_resolve_item_address(number) if number >= 0 else ""
			if number >= 0:
				IP.erase_resolve_item(number)
			if found != "" and found not in _addresses:
				_addresses.append(found)
	_net.use_server(_addresses, port)


# What the others see of this player


func _show_state() -> void:
	var now := "playing" if _net.role != Net.Role.NONE or Main.app.session else "away" if away or _idle() else "online"
	if now != _told_state:
		_told_state = now
		say({"do": "state", "state": now})


## Nobody has touched the computer for a while.
func _idle() -> bool:
	var minutes := Settings.number("lobby_auto_away")
	return minutes > 0.0 and Time.get_ticks_msec() - _last_touch > minutes * 60000.0


var _last_touch := 0


func _input(_event: InputEvent) -> void:
	_last_touch = Time.get_ticks_msec()


## Put the own match on the list. Works again when the connection was interrupted.
func show_match_again() -> void:
	var message := {"do": "host", "facts": Listing.facts(_net), "locals": Array(_net.outside_addresses()), "port": _net.outside_port()}
	if _net.match_id > 0:
		message.again = _net.match_id
	say(message)


## Tell the lobby what has changed in the own match.
func _show_match() -> void:
	if not _net.hosts() or _net.match_id <= 0:
		return
	var facts := Listing.facts(_net)
	var text := JSON.stringify(facts)
	if text != _told_facts:
		_told_facts = text
		say({"do": "update", "facts": facts})


# Rated matches


## Tell how a rated match has ended for this player. Without a connection it is told later.
func report(id: int, outcome: String, seconds: float) -> void:
	var waiting: Array = Settings.value("lobby_reports").duplicate(true)
	waiting = waiting.filter(func(r: Dictionary) -> bool: return Time.get_unix_time_from_system() - r.at < 86400.0)
	waiting.append({"server": server, "name": my_name(), "id": id, "outcome": outcome, "seconds": int(seconds), "at": Time.get_unix_time_from_system()})
	Settings.put("lobby_reports", waiting)
	if state == State.INSIDE and not trying_again:
		_send_reports()


func _send_reports() -> void:
	var waiting: Array = Settings.value("lobby_reports")
	if waiting.is_empty():
		return
	var later := []
	for one: Dictionary in waiting:
		if one.server == server and (one.name as String).to_lower() == my_name().to_lower():
			say({"do": "report", "id": int(one.id), "outcome": one.outcome, "seconds": int(one.seconds)})
		else:
			later.append(one)
	Settings.put("lobby_reports", later)
