class_name Sounds
extends Node3D
## Plays all sounds and voices. Knows how many of a kind may be heard at once, so that a battle does not become noise.

const FOLDER := "res://audio/sounds/"
const VOICES := "res://audio/voices/"
## Players for places on the map and for the interface.
const PLACES := 30
const FLAT := 8
## Distance at which a sound of usual strength is half as loud.
const REACH := 55.0
const FARTHEST := 260.0
## The same sound does not begin twice within so many seconds.
const GAP := 0.045

## People who have their own language, by civilisation.
const LANGUAGES := {
	"athen": "greek", "mace": "greek", "spart": "greek", "sele": "greek", "ptol": "greek", "rome": "latin", "cart": "punic", "gaul": "gaulish", "brit": "brythonic",
	"iber": "iberian", "pers": "persian", "maur": "sanskrit", "kush": "egyptian", "germ": "germanic", "han": "chinese",
}
## Sound that belongs to what somebody does.
const ACTS := {
	"walk": "walk", "run": "run", "melee": "attack_melee", "ranged": "attack_ranged", "slaughter": "attack_slaughter", "wood": "gather_tree", "grain": "gather_grain",
	"fruit": "gather_fruit", "meat": "gather_meat", "mine": "gather_rock", "ore": "gather_ore", "ruins": "gather_ruins", "build": "build",
}
## Occasions of the original for which several lines are spoken.
const LINES := {"collect_treasure": "treasure"}

static var _list := {}
static var _streams := {}
static var _spoken := {}

## The one of the running program.
static var here: Sounds

## Where the player listens.
var ear := Vector3.ZERO

var _places: Array[AudioStreamPlayer3D] = []
var _flat: Array[AudioStreamPlayer] = []
var _voice := AudioStreamPlayer.new()
## For every sound: when it was last heard, which file it was and who plays it.
var _heard := {}
## Sounds of every sort of objects.
var _sorts := {}
var _listener := AudioListener3D.new()
var _last_words := ""


static func list() -> Dictionary:
	if _list.is_empty():
		_list = JSON.parse_string(FileAccess.get_file_as_string("res://audio/sounds.json"))
		_spoken = JSON.parse_string(FileAccess.get_file_as_string(VOICES + "voices.json")) if FileAccess.file_exists(VOICES + "voices.json") else {}
	return _list


func _init() -> void:
	name = "Sounds"
	process_mode = Node.PROCESS_MODE_ALWAYS
	list()
	for i in PLACES:
		var player := AudioStreamPlayer3D.new()
		player.bus = &"Sounds"
		player.unit_size = REACH
		player.max_distance = FARTHEST
		player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		player.attenuation_filter_cutoff_hz = 9000.0
		player.attenuation_filter_db = -14.0
		player.panning_strength = 0.75
		player.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
		_places.append(player)
		add_child(player)
	for i in FLAT:
		var player := AudioStreamPlayer.new()
		player.bus = &"Interface"
		_flat.append(player)
		add_child(player)
	_voice.bus = &"Voices"
	add_child(_voice)
	add_child(_listener)
	here = self


## Every button of the program can be heard.
func _enter_tree() -> void:
	get_tree().node_added.connect(_on_node)


func _on_node(node: Node) -> void:
	# Pages that come back after another one lay above them are known already.
	if (node is BaseButton or node is Slot) and not node.is_connected("pressed", own.bind("click")):
		node.connect("pressed", own.bind("click"))


## The player listens a little above the ground in the middle of the picture; from high up everything becomes quieter.
func listen(camera: Camera3D, focus: Vector3, zoom: float) -> void:
	ear = focus
	_listener.global_transform = Transform3D(camera.global_basis, focus + (camera.global_position - focus).normalized() * zoom * 0.45)
	if not _listener.is_current():
		_listener.make_current()


## Play a sound by its own name, at a place or everywhere.
func play(what: String, place := Vector3.INF, strength := 1.0) -> void:
	var facts: Dictionary = _list.groups.get(what, {})
	if facts.is_empty():
		return
	var now := Time.get_ticks_usec() / 1e6
	var heard: Dictionary = _heard.get_or_add(what, {"at": -1.0, "file": -1, "players": []})
	if now - heard.at < GAP:
		return
	var flat: bool = facts.get("flat", false) or not place.is_finite()
	var far: float = facts.get("far", 1.0)
	if not flat and place.distance_to(ear) > FARTHEST * far:
		return
	heard.players = heard.players.filter(func(player: Node) -> bool: return player.playing and player.get_meta("what") == what)
	if heard.players.size() >= int(facts.get("most", 3)):
		return
	var files: Array = facts.files
	# Never the same one twice in a row.
	var number := randi() % files.size()
	if number == heard.file and files.size() > 1:
		number = (number + 1 + randi() % (files.size() - 1)) % files.size()
	var stream := _stream(FOLDER + files[number])
	if stream == null:
		return
	var player: Node = _free(_flat) if flat else _free(_places)
	if player == null:
		return
	heard.at = now
	heard.file = number
	heard.players.append(player)
	var spread: float = facts.get("pitch", 0.0)
	player.stream = stream
	player.pitch_scale = 1.0 + randf_range(-spread, spread)
	player.volume_linear = float(facts.loud) * strength * randf_range(0.85, 1.0)
	player.set_meta("what", what)
	if not flat:
		player.max_distance = FARTHEST * far
		player.unit_size = REACH * far
		player.global_position = place
	player.play()


## Play a sound of the display that belongs to no object.
func own(name: String, place := Vector3.INF) -> void:
	if _list.own.has(name):
		play(_list.own[name], place)


## Play what the data names for an occasion of something visible.
func of_object(stage: Node3D, id: int, occasion: String, place := Vector3.INF) -> void:
	var sort: int = stage.sort_number(id)
	if sort >= 0:
		of_sort(_sort(stage, sort), id, occasion, place)


## `kind` as `Stage.sounds` describes it.
func of_sort(kind: Dictionary, id: int, occasion: String, place := Vector3.INF, strength := 1.0) -> void:
	var file: String = kind.sounds.get(occasion, "")
	if file.begins_with("voice/{lang}"):
		speak(kind.civ, kind.female, id, occasion.trim_prefix("order_"))
	elif file != "":
		play(_fitting(kind.kind, file), place, strength)


## The sound for a name of the original data; some kinds have a better one.
func _fitting(kind: String, file: String) -> String:
	var what: String = _list.names.get(file, "")
	for entry: Array in _list.kinds:
		if entry[1] == what and kind.contains(entry[0]):
			return entry[2]
	return what


## Somebody says a line in the language of the people. Every person keeps their voice.
func speak(civ: String, female: bool, id: int, occasion: String) -> void:
	var people: Dictionary = _spoken.get(LANGUAGES.get(civ, ""), {})
	var persons: Array = people.get("female" if female else "male", [])
	if persons.is_empty():
		return
	occasion = LINES.get(occasion, occasion)
	if occasion == "attack_move":
		occasion = "attack"
	var lines: Array = persons[id % persons.size()].get(occasion, [])
	if occasion == "attack" and people.get("cries", {}).has(civ) and randf() < 0.3:
		lines = people.cries[civ]
	if lines.is_empty() or _voice.playing and _voice.get_playback_position() < 0.35:
		return
	var line: String = lines.pick_random()
	if line == _last_words and lines.size() > 1:
		line = lines[(lines.find(line) + 1) % lines.size()]
	_last_words = line
	_voice.stream = _stream(VOICES + line)
	_voice.pitch_scale = 1.0 + (float(id * 7919 % 100) / 100.0 - 0.5) * 0.08
	_voice.play()


## Blows, chops and steps that the stage has seen since the last frame.
func hear(stage: Node3D) -> void:
	for place: Vector3 in stage.take_creaks():
		play("tree_falls", place)
	var strokes: Dictionary = stage.take_strokes()
	for i in strokes.sorts.size():
		var act: String = strokes.acts[i]
		var place: Vector3 = strokes.places[i]
		var kind := _sort(stage, strokes.sorts[i])
		if act == "fish":
			play("fishing", place)
		elif act == "heal":
			play("heal", place)
		elif act == "run" and "cavalry" in kind.kind:
			play("gallop", place)
		else:
			of_sort(kind, strokes.ids[i], ACTS.get(act, act), place)


## News of a turn that can be heard at a place.
func tell(stage: Node3D, library: Callable, item: Dictionary, viewer: int) -> void:
	var place: Vector3 = item.get("place", Vector3.INF)
	match item.what:
		"landed":
			var facts: Dictionary = library.call(item.text) if item.text != "" else {}
			var file: String = facts.get("sounds", {}).get("attack_impact_ranged", "attack/impact/arrow_impact")
			play(_fitting(item.text, file), place)
		"struck":
			# Buildings have no arms that could be watched.
			if not stage.glance(item.id).get("moves", true):
				of_object(stage, item.id, "attack_" + item.text, place)
		"died":
			var facts: Dictionary = library.call(item.text)
			var file: String = (facts.get("sounds", {}).get("death", "") as String).replace("{phenotype}", "female" if "female" in item.text or "civilian" in item.text and item.id % 2 else "male")
			play(_fitting(item.text, file), place)
		"finished":
			of_object(stage, item.id, "constructed")
		"trained":
			of_object(stage, item.id, "trained")
		"upgraded":
			of_object(stage, item.id, "upgraded")
		"gate":
			of_object(stage, item.id, "gate_opening" if item.amount > 0 else "gate_closing", place)
		"alarm":
			of_object(stage, item.id, "alert_raise" if item.amount > 0 else "alert_end", place)
		"panics":
			of_object(stage, item.id, "panic", place)
		"packed":
			own("packed" if item.amount > 0 else "unpacked", place)
		"treasure":
			own("treasure", place)
		"researched":
			own("new_age" if (item.text as String).begins_with("phase_") else "researched")
		"defeated":
			play("ally_defeated" if item.player == viewer else "enemy_defeated")


func forget_sorts() -> void:
	_sorts.clear()


func _sort(stage: Node3D, number: int) -> Dictionary:
	if not _sorts.has(number):
		_sorts[number] = stage.sounds(number)
	return _sorts[number]


func _stream(path: String) -> AudioStream:
	if not _streams.has(path):
		_streams[path] = load(path) if ResourceLoader.exists(path) else null
	return _streams[path]


## Somebody who is not playing, otherwise the one who is nearly finished.
func _free(players: Array) -> Node:
	var best: Node = null
	var least := 0.4
	for player: Node in players:
		if not player.playing:
			return player
		var rest: float = player.stream.get_length() - player.get_playback_position()
		if rest < least:
			best = player
			least = rest
	return best
