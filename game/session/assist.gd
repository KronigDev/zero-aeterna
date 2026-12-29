class_name Assist
extends RefCounted
## Small jobs that the game does for the player if asked to: riders who explore the map on their own, and buildings that
## train as many as there is money and room for. Everything happens with ordinary orders, so it works in a network too.

## Turns between two looks at what everybody is doing.
const PAUSE := 5
const SOON := 2.5                                       ## Seconds before the end of a batch at which the next one is ordered.

## Who explores: number -> places that turned out to be out of reach.
var scouts := {}
## Which building trains what: number -> kind and size of a batch.
var trainers := {}

var _session: Session
var _own_order := false


func _init(session: Session) -> void:
	_session = session


## What the player orders goes before what they do on their own.
func on_order(command: Variant) -> void:
	if _own_order or not command is Dictionary:
		return
	for name: String in ["Units", "Spread", "Pack", "Delete"]:
		if command.has(name):
			var ids: Array = []
			if command[name] is Dictionary:
				ids = Array(command[name].get("ids", []))
				for pair: Array in command[name].get("places", []):
					ids.append(pair[0])
			else:
				ids = Array(command[name])
			for id: int in ids:
				scouts.erase(id)
	if command.has("Train"):
		for id: int in command.Train.ids:
			if trainers.has(id):
				trainers[id] = {"kind": command.Train.kind, "count": command.Train.count}


func on_turn(number: int) -> void:
	if number % PAUSE != 0 or _session.watching or _session.replaying:
		return
	for id: int in scouts.keys():
		_explore(id)
	for id: int in trainers.keys():
		_train(id)


func _send(command: Dictionary) -> void:
	_own_order = true
	_session.orders.send(command)
	_own_order = false


# Exploring


func explores(ids: PackedInt32Array) -> bool:
	for id in ids:
		if scouts.has(id):
			return true
	return false


func toggle_exploring(ids: PackedInt32Array) -> void:
	var stop := explores(ids)
	for id in ids:
		if stop:
			scouts.erase(id)
		elif _session.facts(id).get("moves", false):
			scouts[id] = PackedVector3Array()
			_explore(id, true)
	if stop:
		_session.orders.stop(ids)


func _explore(id: int, at_once := false) -> void:
	var facts := _session.facts(id)
	if facts.is_empty() or facts.owner != _session.game.viewer():
		scouts.erase(id)
		return
	if not at_once and not facts.get("idle", false):
		return
	var avoid: PackedVector3Array = scouts[id]
	# Two scouts do not ride to the same place, and nobody tries again what could not be reached.
	var taken := avoid.duplicate()
	for other: int in scouts:
		if other != id and not scouts[other].is_empty():
			taken.append(scouts[other][-1])
	var goal: Vector3 = _session.stage.unexplored(facts.place, taken, _session.is_round())
	if not goal.is_finite():
		scouts.erase(id)
		if scouts.is_empty() and _session.hud:
			_session.hud.log.say(Texts.of("news.explored"))
		return
	avoid.append(goal)
	scouts[id] = avoid
	_send({"Units": {"ids": [id], "duty": {"Walk": Orders.spot(goal)}, "queued": false, "front": false, "formation": Orders.LOOSE}})


# Training


func trains(ids: PackedInt32Array) -> bool:
	for id in ids:
		if trainers.has(id):
			return true
	return false


## From now on these buildings go on with what they are training, or with what is ordered next.
func toggle_training(ids: PackedInt32Array) -> void:
	var stop := trains(ids)
	for id in ids:
		if stop:
			trainers.erase(id)
			continue
		var facts := _session.facts(id)
		if facts.get("trains", PackedStringArray()).is_empty() or facts.has("site"):
			continue
		trainers[id] = {}
		for batch: Dictionary in facts.get("queue", []):
			if batch.has("kind"):
				trainers[id] = {"kind": batch.kind, "count": batch.count}


func _train(id: int) -> void:
	var facts := _session.facts(id)
	if facts.is_empty() or facts.owner != _session.game.viewer():
		trainers.erase(id)
		return
	for batch: Dictionary in facts.get("queue", []):
		if batch.has("kind") and trainers[id].is_empty():
			trainers[id] = {"kind": batch.kind, "count": batch.count}
	var plan: Dictionary = trainers[id]
	if plan.is_empty() or not plan.kind in facts.get("trains", PackedStringArray()):
		return
	var queue: Array = facts.get("queue", [])
	if queue.size() > 1 or queue.size() == 1 and (not queue[0].started or queue[0].left > SOON):
		return
	var count := affordable(id, plan.kind, maxi(plan.count, int(Settings.value("batch_size"))))
	if count > 0:
		_send({"Train": {"ids": [id], "kind": plan.kind, "count": count, "front": false}})
		# Several buildings share the same purse within one turn.
		_session.spend(_session.game.training_price(id, plan.kind, count).get("cost", PackedFloat32Array()), count * int(_session.game.kind(plan.kind, _session.game.viewer()).get("population", 1)))


## How many of a kind can be paid without touching the reserve, and find room.
func affordable(id: int, kind: String, most: int) -> int:
	var me := _session.me()
	var reserve := Settings.number("training_reserve")
	var facts: Dictionary = _session.game.kind(kind, _session.game.viewer())
	var room: int = me.limit - me.population
	var heads := maxi(int(facts.get("population", 1)), 0)
	if heads > 0:
		most = mini(most, room / heads)
	for name: String in ["limit", "match_limit"]:
		var limit: Dictionary = facts.get(name, {})
		if not limit.is_empty():
			most = mini(most, limit.most - limit.have)
	while most > 0:
		var cost: PackedFloat32Array = _session.game.training_price(id, kind, most).get("cost", PackedFloat32Array())
		var fits := not cost.is_empty()
		for i in cost.size():
			fits = fits and (cost[i] <= 0.0 or cost[i] <= me.resources[i] - reserve)
		if fits:
			return most
		most -= 1
	return 0


# Saved with a match


func stored() -> Dictionary:
	return {"scouts": scouts.keys(), "trainers": trainers.keys().map(func(id: int) -> Array: return [id, trainers[id]])}


func restore(from: Dictionary) -> void:
	for id: Variant in from.get("scouts", []):
		scouts[int(id)] = PackedVector3Array()
	for pair: Array in from.get("trainers", []):
		trainers[int(pair[0])] = pair[1] if pair[1].is_empty() else {"kind": pair[1].kind, "count": int(pair[1].count)}
