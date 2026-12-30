extends SceneTree
## Tries out whether two computers find each other through all kinds of routers, in an imagined network:
## godot --headless --path game --script tests/crossing.gd

const SERVER := "9.9.9.9"
const DOOR := 20597

## What a router lets in: open (there is none), cone (everything that comes to the outer port), address (only from computers that were
## spoken to), port (only from the very port that was spoken to), pairs (another outer port for everybody), shut (only the server).
class Router:
	var kind := "open"
	var outer := ""
	var doors := {}                              # inner address and aim -> outer port
	var inner := {}                              # outer port -> inner address
	var known := {}                              # outer port -> who was spoken to
	var next := 40000


class Network:
	var sockets := {}                            # "address:port" -> socket
	var routers := {}                            # inner address -> router
	var on_way: Array = []
	var loss := 0.0
	var delays := {}                             # address -> milliseconds that it takes from there
	var token_of := {}
	var relays := {}                             # key -> {place, other}
	var asked := {}                              # what has to come back -> {key, place, at}
	var chance := RandomNumberGenerator.new()
	var broken := {}                             # "from>to" outer addresses between which nothing gets through

	func send(from: FakeSocket, to: String, port: int, bytes: PackedByteArray) -> void:
		var router: Router = routers.get(from.address)
		var place := "%s:%d" % [from.address, from.port]
		var aim := "%s:%d" % [to, port]
		var from_place := place
		var same_house: bool = router and routers.get(to) == router
		if router and router.kind != "open" and not same_house:
			if router.kind == "shut" and to != SERVER or to.begins_with("192.168."):
				return
			var key := place + (">" + aim if router.kind == "pairs" else "")
			if not router.doors.has(key):
				router.next += 1 + chance.randi() % 7
				router.doors[key] = router.next
				router.inner[router.next] = place
				router.known[router.next] = {}
			var door: int = router.doors[key]
			router.known[door][aim] = true
			router.known[door][to] = true
			from_place = "%s:%d" % [router.outer, door]
		if chance.randf() < loss or broken.has(from_place.get_slice(":", 0) + ">" + to):
			return
		on_way.append([Time.get_ticks_msec() + delays.get(from.address, 5) + chance.randi() % 4, from_place, to, port, bytes])

	func deliver() -> void:
		var now := Time.get_ticks_msec()
		var later := []
		var ready := on_way
		on_way = []
		for one: Array in ready:
			if one[0] > now:
				later.append(one)
			elif one[2] == SERVER:
				_serve(one[1], one[4])
			else:
				_arrive(one[1], one[2], one[3], one[4])
		on_way.append_array(later)

	func _arrive(from: String, to: String, port: int, bytes: PackedByteArray) -> void:
		var aim := "%s:%d" % [to, port]
		for router: Router in routers.values():
			if router.outer == to and router.kind != "open":
				if not router.inner.has(port):
					return
				var known: Dictionary = router.known[port]
				if router.kind == "address" and not known.has(from.get_slice(":", 0)) or router.kind in ["port", "pairs", "shut"] and not known.has(from):
					return
				aim = router.inner[port]
				break
		if sockets.has(aim):
			sockets[aim].arrived.append([from.get_slice(":", 0), int(from.get_slice(":", 1)), bytes])

	## As in rust/lobby/src/udp.rs.
	func _serve(from: String, bytes: PackedByteArray) -> void:
		var key := bytes.slice(2, 18).hex_encode()
		if bytes[1] == Crossing.HERE:
			token_of[key] = from
		elif bytes[1] == Crossing.DATA and relays.has(key):
			var now := Time.get_ticks_msec()
			if relays[key].place != from and now - relays[key].get("asked", -1000) >= 200:
				relays[key].asked = now
				var secret := PackedByteArray()
				for i in 16:
					secret.append(chance.randi() % 256)
				asked[secret.hex_encode()] = {"key": key, "place": from}
				_answer(from, PackedByteArray([Crossing.MARK, Crossing.CHECK]) + secret)
			var other: Dictionary = relays[relays[key].other]
			if bytes.size() > 18 and other.place != "":
				_answer(other.place, bytes.slice(18))
		elif bytes[1] == Crossing.CHECK and asked.has(key) and asked[key].place == from:
			relays[asked[key].key].place = from
			asked.erase(key)

	func _answer(place: String, bytes: PackedByteArray) -> void:
		var to: PackedStringArray = place.split(":")
		if chance.randf() >= loss:
			on_way.append([Time.get_ticks_msec() + 5, "%s:%d" % [SERVER, DOOR], to[0], int(to[1]), bytes])


class FakeSocket:
	var address := ""
	var port := 0
	var net: Network
	var arrived := []
	var _aim := ["", 0]
	var _last := ["", 0]

	func bind(at: int, _where := "*", _room := 0) -> int:
		port = at if at > 0 else 50000 + net.sockets.size()
		net.sockets["%s:%d" % [address, port]] = self
		return OK

	func get_local_port() -> int:
		return port

	func close() -> void:
		net.sockets.erase("%s:%d" % [address, port])

	func set_dest_address(to: String, at: int) -> void:
		_aim = [to, at]

	func put_packet(bytes: PackedByteArray) -> void:
		net.send(self, _aim[0], _aim[1], bytes)

	func get_available_packet_count() -> int:
		return arrived.size()

	func get_packet() -> PackedByteArray:
		var one: Array = arrived.pop_front()
		_last = [one[0], one[1]]
		return one[2]

	func get_packet_ip() -> String:
		return _last[0]

	func get_packet_port() -> int:
		return _last[1]


## Two computers that send numbered datagrams to each other.
class Case:
	var title := ""
	var wanted := ""
	var net := Network.new()
	var ends: Array[Crossing] = []
	var games: Array[PacketPeerUDP] = []
	var inner := [0, 0]
	var got := [0, 0]
	var sent := 0
	var connected := 0
	var begun := Time.get_ticks_msec()
	var tokens := ["11".repeat(16), "22".repeat(16)]
	var keys := ["33".repeat(16), "44".repeat(16)]
	var met := false
	var change := Callable()                     # happens after a while
	var changed_at := 0
	var longest_gap := 0
	var last_got := [0, 0]

	func _init(for_title: String, kinds: Array, way: String, more := {}) -> void:
		title = for_title
		wanted = way
		net.chance.seed = title.hash()
		net.loss = more.get("loss", 0.0)
		var shared: bool = more.get("same_house", false)
		var first: Router = null
		for i in 2:
			var router := first if shared and first else Router.new()
			first = router
			router.kind = kinds[i]
			var address := "192.168.%d.%d" % [0 if shared else i, 10 + i]
			if router.kind == "open":
				address = "80.0.%d.1" % i
			router.outer = "80.0.%d.1" % (0 if shared else i)
			net.routers[address] = router
			net.delays[address] = more.get("delay", 15)
			var socket := FakeSocket.new()
			socket.address = address
			socket.net = net
			var end := Crossing.new()
			end._socket = socket
			end.use_server([SERVER], DOOR)
			end.open(20595 if i == 0 else 0)
			end.show_itself(tokens[i])
			ends.append(end)
			var game := PacketPeerUDP.new()
			game.bind(0, "127.0.0.1")
			games.append(game)
		net.relays = {keys[0]: {"place": "", "other": keys[1]}, keys[1]: {"place": "", "other": keys[0]}}
		change = more.get("change", Callable())

	func step() -> void:
		net.deliver()
		var now := Time.get_ticks_msec()
		if not met and net.token_of.size() == 2:
			met = true
			for i in 2:
				var place: PackedStringArray = net.token_of[tokens[1 - i]].split(":")
				var other: FakeSocket = ends[1 - i]._socket
				ends[i].was_seen()
				inner[i] = ends[i].connect_side({"pair": "55".repeat(16), "relay": keys[i], "addresses": [[place[0], int(place[1])], [other.address, other.port]]}, games[i].get_local_port())
		if met:
			sent += 1
			for i in 2:
				games[i].set_dest_address("127.0.0.1", inner[i])
				games[i].put_packet(PackedByteArray([i]))
		for end in ends:
			end.pump()
		for i in 2:
			while games[i].get_available_packet_count() > 0:
				if games[i].get_packet()[0] == 1 - i:
					got[i] += 1
					if last_got[i] > 0 and changed_at > 0:
						longest_gap = maxi(longest_gap, now - last_got[i])
					last_got[i] = now
		if connected == 0 and got[0] > 0 and got[1] > 0:
			connected = now - begun
		if change.is_valid() and now - begun > 4500 and changed_at == 0:
			changed_at = now
			change.call(net)

	func way() -> String:
		var found: Array = [0, 1].map(func(i: int) -> String: return "relay" if ends[i].detours(inner[i]) else "direct" if ends[i].reaches(inner[i]) else "none")
		return found[0] if found[0] == found[1] else "%s/%s" % found


func _init() -> void:
	var cases: Array[Case] = []
	var direct := {"open": ["open", "cone", "address", "port", "pairs"], "cone": ["cone", "address", "port", "pairs"], "address": ["address", "port", "pairs"], "port": ["port"], "pairs": [], "shut": []}
	var kinds := direct.keys()
	for a: String in kinds:
		for b: String in kinds:
			cases.append(Case.new("%s - %s" % [a, b], [a, b], "direct" if b in direct[a] or a in direct[b] else "relay"))
	cases.append(Case.new("the same house", ["port", "port"], "direct", {"same_house": true}))
	cases.append(Case.new("a third of everything lost", ["port", "port"], "direct", {"loss": 0.33}))
	cases.append(Case.new("a third lost, through the server", ["pairs", "pairs"], "relay", {"loss": 0.33}))
	cases.append(Case.new("far away", ["port", "address"], "direct", {"delay": 180}))
	cases.append(Case.new("the direct way breaks", ["port", "port"], "relay", {"change": func(net: Network) -> void: net.broken = {"80.0.0.1>80.0.1.1": true, "80.0.1.1>80.0.0.1": true}}))
	cases.append(Case.new("one direction breaks", ["port", "port"], "relay", {"change": func(net: Network) -> void: net.broken = {"80.0.0.1>80.0.1.1": true}}))
	cases.append(Case.new("the router gives another port", ["port", "port"], "relay", {"change": func(net: Network) -> void:
		var router: Router = net.routers["192.168.1.11"]
		router.doors.clear()
		router.inner.clear()
		router.known.clear()}))
	var begun := Time.get_ticks_msec()
	while Time.get_ticks_msec() - begun < 16000:
		for one in cases:
			one.step()
		await process_frame
		OS.delay_msec(4)
	var wrong := 0
	for one in cases:
		var share: float = (one.got[0] + one.got[1]) / 2.0 / maxi(one.sent, 1)
		var right: bool = one.way() == one.wanted and one.connected > 0 and one.connected < (1500 if one.net.loss == 0.0 else 5000) and one.longest_gap < 1600 and share > (0.6 if one.net.loss == 0.0 else 0.35)
		wrong += 0 if right else 1
		print("%s %-36s %-12s after %4d ms, %3d %% have arrived%s" % ["ok   " if right else "WRONG", one.title, one.way(), one.connected, share * 100, ", longest gap %d ms" % one.longest_gap if one.changed_at > 0 else ""])
	print("CROSSING ", "all fine" if wrong == 0 else "%d wrong" % wrong)
	quit(1 if wrong else 0)
