class_name Ambience
extends Node
## What the landscape under the camera sounds like: birds, wind, the sea, the bustle of a town, rain, waterfalls and fires.

## How quickly one place gives way to the next.
const SPEED := 0.55
## Beginning of the name of a ground, and what one hears there.
const GROUNDS := [
	["alpine_snow", "winter"], ["alpine_ice", "winter"], ["polar", "winter"], ["ice", "winter"], ["snow", "winter"], ["tundra", "winter"],
	["desert", "desert"], ["sahara", "desert"], ["nubia", "desert"], ["persia", "desert"], ["sandstone", "desert"],
	["savanna", "savanna"], ["african", "savanna"], ["sudd", "savanna"], ["india", "jungle"], ["tropic", "jungle"],
	["medit", "mediterranean"], ["aegean", "mediterranean"], ["italy", "mediterranean"],
]

## Decorations that can be heard: beginning of the name, sound, and how far it reaches.
const PLACES := [["particle/rain_shower", "rain", 95.0], ["geology/geo_waterfall", "waterfall", 130.0], ["temp/waterfall", "waterfall", 130.0]]

var _players := {}
## Where those are: sound -> places.
var _places := {}
var _wanted := {}
var _age := 1.0


func _init() -> void:
	name = "Ambience"
	for air: String in ["meadow", "mediterranean", "desert", "savanna", "jungle", "winter", "mountain", "shore", "town", "rain", "waterfall", "fire"]:
		var facts: Dictionary = Sounds.list().groups.get("fire" if air == "fire" else "air_" + air, {})
		if facts.is_empty():
			continue
		var player := AudioStreamPlayer.new()
		player.stream = load(Sounds.FOLDER + facts.files[0])
		if player.stream is AudioStreamOggVorbis:
			player.stream.loop = true
		player.bus = &"Ambience"
		player.volume_linear = 0.0
		player.set_meta("loud", float(facts.loud))
		_players[air] = player
		_wanted[air] = 0.0
		add_child(player)


## Remember what can be heard of the decorations of a map.
func learn(objects: Dictionary) -> void:
	_places.clear()
	for i in objects.template.size():
		var actor: String = objects.template[i].trim_prefix("actor|")
		for entry: Array in PLACES:
			if actor.begins_with(entry[0]):
				_places.get_or_add(entry[1], []).append([objects.position[i], entry[2]])


static func air_of(ground: String) -> String:
	if ground.contains("snow") or ground.contains("_ice"):
		return "winter"
	for entry: Array in GROUNDS:
		if ground.begins_with(entry[0]):
			return entry[1]
	return "meadow"


## Look around the middle of the picture, now and then.
func follow(delta: float, world: World, stage: Node3D, focus: Vector3, zoom: float) -> void:
	_age += delta
	if _age > 0.5:
		_age = 0.0
		_look_around(world, stage, focus, zoom)
	for air: String in _players:
		var player: AudioStreamPlayer = _players[air]
		var goal: float = _wanted[air] * player.get_meta("loud")
		player.volume_linear = move_toward(player.volume_linear, goal, delta * SPEED * maxf(player.get_meta("loud"), 0.1))
		if goal > 0.0 and not player.playing:
			player.play(randf() * player.stream.get_length())
		elif player.volume_linear <= 0.001 and goal <= 0.0 and player.playing:
			player.stop()


func _look_around(world: World, stage: Node3D, focus: Vector3, zoom: float) -> void:
	for air: String in _wanted:
		_wanted[air] = 0.0
	# From high up one hears the wind more than the birds.
	var height := clampf((zoom - 90.0) / 160.0, 0.0, 0.8)
	var spots := 0
	var wet := 0
	for ring: float in [0.0, 25.0, 55.0]:
		for i in (1 if ring == 0.0 else 6):
			var at := focus + Vector3(ring, 0, 0).rotated(Vector3.UP, i * TAU / 6.0)
			if at.x < 0.0 or at.z > 0.0 or at.x > world.side or -at.z > world.side:
				continue
			spots += 1
			if world.map.height_at(at.x, at.z) < world.water_height:
				wet += 1
			else:
				var air := air_of(world.map.ground_name(at.x, at.z))
				if _wanted.has(air):
					_wanted[air] += 1.0
	if spots == 0:
		return
	for air: String in _wanted:
		_wanted[air] = _wanted[air] / spots * (1.0 - height)
	if _wanted.has("shore"):
		# The sea is loudest where it meets the land.
		var share := float(wet) / spots
		_wanted.shore = minf(share * 2.5, 1.0) * (1.0 - 0.45 * maxf(share - 0.6, 0.0) / 0.4) * (1.0 - height * 0.6)
	if _wanted.has("mountain"):
		_wanted.mountain = height
	if _wanted.has("town"):
		var crowd: Vector2i = stage.crowd()
		_wanted.town = clampf((crowd.x - 4) / 14.0, 0.0, 1.0) * clampf(crowd.y / 25.0, 0.0, 1.0) * (1.0 - height * 0.5)
	for air: String in _places:
		if not _wanted.has(air):
			continue
		var loudest := 0.0
		for entry: Array in _places[air]:
			var far := Vector2(entry[0].x - focus.x, entry[0].z - focus.z).length()
			loudest = maxf(loudest, smoothstep(entry[1], entry[1] * 0.25, far))
		_wanted[air] = loudest * (1.0 - height * 0.6)
	if _wanted.has("fire"):
		# The stage knows how many flames there are around the ear.
		_wanted.fire = clampf(stage.fire_heard().w, 0.0, 1.0) * (1.0 - height * 0.7)
	if _wanted.has("rain"):
		# In a downpour no bird sings.
		for air: String in ["meadow", "mediterranean", "savanna", "jungle"]:
			if _wanted.has(air):
				_wanted[air] *= 1.0 - 0.7 * _wanted.rain
