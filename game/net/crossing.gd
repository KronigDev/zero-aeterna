class_name Crossing
extends RefCounted
## Brings the datagrams of a match through routers. One socket speaks to the outside, and behind it the connection of the match
## only sees this computer. All ways to somebody are tried at the same time: directly, inside the house, or through the server of
## the lobby. The best one is used, and if it breaks another one takes over without anybody noticing.
##
## Every datagram begins with `Z`, a number for its kind and a secret of 16 bytes, see rust/lobby/src/udp.rs.

const MARK := 0x5A
const HERE := 1          # to the server: show from which address this computer speaks
const DATA := 2          # to the server: pass this on to the other side
const MATCH := 3         # between two computers: a datagram of the match
const PROBE := 4         # between two computers: can you hear me? Yes, I can.
const CHECK := 5         # from the server: is somebody who wants this at your address? The same back means yes.
const HEAD := 18
const RELAY := "relay"
const BUFFER := 1 << 21
const MOST_WAYS := 24

## Milliseconds between two tries as long as no way is known, and later for the way in use and for the others.
const HURRY := 150
const STEADY := 400
const SPARE := 4000
## After so much silence everything also goes through the server, in case the way is broken. Whatever arrives twice does no harm.
const DOUBT := 1000
## A way that has not answered for so long is not used any more.
const DEAF := 3500
## The way through the server is used if the direct one is slower by more than this.
const RELAY_COST := 60
## In the beginning better ways may still turn up.
const LOOK_AROUND := 4000
const FORGET := 90000

## Somebody on the other side.
class Partner:
	var pair := PackedByteArray()
	var relay := PackedByteArray()
	var inner := PacketPeerUDP.new()             # speaks to the connection of the match on this computer
	var port := 0                                # where that connection listens
	var ways := {}                               # name -> {address, port, delay, heard, asked}
	var best := ""
	var begun := Time.get_ticks_msec()
	var heard := Time.get_ticks_msec()

## For tests: as if no direct way worked.
static var only_detours := false

var port := 0
var _socket: Variant = PacketPeerUDP.new()           # or something that behaves like one, for tests
var _server: Array = []                          # addresses of the server
var _server_port := 0
var _token := PackedByteArray()
var _token_seen := false
var _next_show := 0
var _sides := {}                                 # secret of the pair as text -> Partner


## Listen at a port, or at any other one if it is in use.
func open(wanted: int) -> bool:
	if wanted > 0 and _socket.bind(wanted, "*", BUFFER) == OK or _socket.bind(0, "*", BUFFER) == OK:
		port = _socket.get_local_port()
	return port > 0


func close() -> void:
	pump()
	for side: Partner in _sides.values():
		side.inner.close()
	_sides.clear()
	_socket.close()
	port = 0


func use_server(addresses: Array, at: int) -> void:
	_server = addresses
	_server_port = at


## Show the server from which address this computer speaks, and keep that address open.
func show_itself(token: String) -> void:
	_token = token.hex_decode()
	_token_seen = false
	_next_show = 0


func was_seen() -> void:
	_token_seen = true


## Try to reach somebody. `to` is the port at which the connection of the match listens here, or 0 if it will speak first.
## Returns the port at which the other side seems to be.
func connect_side(way: Dictionary, to := 0) -> int:
	var side := Partner.new()
	side.pair = str(way.get("pair", "")).hex_decode()
	side.relay = str(way.get("relay", "")).hex_decode()
	side.port = to
	if side.pair.size() != 16 or side.inner.bind(0, "127.0.0.1", BUFFER) != OK:
		return 0
	for pair: Variant in way.get("addresses", []):
		if pair is Array and pair.size() == 2 and str(pair[0]).is_valid_ip_address() and int(pair[1]) in range(1, 65536):
			_add_way(side, str(pair[0]), int(pair[1]))
	if side.relay.size() == 16 and not _server.is_empty():
		side.ways[RELAY] = {"address": "", "port": 0, "delay": 0, "heard": -1, "asked": 0}
	_sides[side.pair.hex_encode()] = side
	return side.inner.get_local_port()


## Whether there is a way to the side with this port.
func reaches(inner: int) -> bool:
	var side := _side_at(inner)
	return side != null and side.best != ""


## Whether the match goes through the server.
func detours(inner: int) -> bool:
	var side := _side_at(inner)
	return side != null and side.best == RELAY


func _side_at(inner: int) -> Partner:
	for side: Partner in _sides.values():
		if side.inner.get_local_port() == inner:
			return side
	return null


static func _add_way(side: Partner, address: String, at: int) -> String:
	var name := "%s|%d" % [address, at]
	if not only_detours and not side.ways.has(name) and side.ways.size() < MOST_WAYS:
		side.ways[name] = {"address": address, "port": at, "delay": 0, "heard": -1, "asked": 0}
	return name


## Pass everything on that has arrived. Has to be called before and after the connection of the match works.
func pump() -> void:
	if port == 0:
		return
	var now := Time.get_ticks_msec()
	while _socket.get_available_packet_count() > 0:
		var packet: PackedByteArray = _socket.get_packet()
		_on_packet(packet, _socket.get_packet_ip(), _socket.get_packet_port(), now)
	if not _token.is_empty() and now >= _next_show:
		_next_show = now + (15000 if _token_seen else 200)
		_to_server(HERE, _token, PackedByteArray())
	for name: String in _sides.keys():
		var side: Partner = _sides[name]
		if now - side.heard > FORGET:
			side.inner.close()
			_sides.erase(name)
			continue
		while side.inner.get_available_packet_count() > 0:
			var packet := side.inner.get_packet()
			side.port = side.inner.get_packet_port()
			if side.best != "":
				_send(side, side.best, MATCH, packet)
				if side.best != RELAY and side.ways.has(RELAY) and now - side.ways[side.best].heard > DOUBT + side.ways[side.best].delay:
					_send(side, RELAY, MATCH, packet)
		_probe(side, now)


func _to_server(kind: int, secret: PackedByteArray, rest: PackedByteArray) -> void:
	var packet := PackedByteArray([MARK, kind])
	packet.append_array(secret)
	packet.append_array(rest)
	# The address by which the server is known may be one of IPv4 and one of IPv6.
	for address: String in _server if kind == HERE else _server.slice(0, 1):
		_socket.set_dest_address(address, _server_port)
		_socket.put_packet(packet)


func _send(side: Partner, way: String, kind: int, rest: PackedByteArray) -> void:
	var packet := PackedByteArray([MARK, kind])
	packet.append_array(side.pair)
	packet.append_array(rest)
	if way == RELAY:
		_to_server(DATA, side.relay, packet)
	else:
		_socket.set_dest_address(side.ways[way].address, side.ways[way].port)
		_socket.put_packet(packet)


func _on_packet(packet: PackedByteArray, address: String, from: int, now: int) -> void:
	if packet.size() < HEAD or packet[0] != MARK:
		return
	if packet[1] == CHECK:
		if from == _server_port and address in _server and packet.size() == HEAD:
			_socket.set_dest_address(address, from)
			_socket.put_packet(packet)
		return
	var side: Partner = _sides.get(packet.slice(2, HEAD).hex_encode())
	if side == null:
		return
	var way := RELAY if from == _server_port and address in _server else _add_way(side, address, from)
	if not side.ways.has(way):
		return
	side.heard = now
	match packet[1]:
		MATCH when side.port > 0:
			side.inner.set_dest_address("127.0.0.1", side.port)
			side.inner.put_packet(packet.slice(HEAD))
		PROBE when packet.size() == HEAD + 9:
			if packet[HEAD] == 0:
				packet[HEAD] = 1
				_send(side, way, PROBE, packet.slice(HEAD))
			else:
				var facts: Dictionary = side.ways[way]
				facts.delay = clampi(now - packet.decode_s64(HEAD + 1), 0, 60000)
				facts.heard = now
				_choose(side, now)


func _probe(side: Partner, now: int) -> void:
	var question := PackedByteArray()
	question.resize(9)
	question.encode_s64(1, now)
	for name: String in side.ways:
		var facts: Dictionary = side.ways[name]
		var pause := HURRY if side.best == "" else STEADY if name == side.best or now - side.begun < LOOK_AROUND or not _is_alive(side, side.best, now) else SPARE
		if now - facts.asked >= pause:
			facts.asked = now
			_send(side, name, PROBE, question)
	if side.best != "" and not _is_alive(side, side.best, now):
		_choose(side, now)


static func _is_alive(side: Partner, name: String, now: int) -> bool:
	var facts: Dictionary = side.ways.get(name, {})
	return not facts.is_empty() and facts.heard >= 0 and now - facts.heard < (DEAF if name == side.best else SPARE + DEAF)


## Take the fastest way that works. One that works stays, unless it is the one through the server.
func _choose(side: Partner, now: int) -> void:
	if side.best not in ["", RELAY] and now - side.begun > LOOK_AROUND and _is_alive(side, side.best, now):
		return
	var best := side.best
	var least := INF
	for name: String in side.ways:
		var cost: float = side.ways[name].delay + (RELAY_COST if name == RELAY else 0)
		if _is_alive(side, name, now) and cost < least:
			least = cost
			best = name
	side.best = best
