class_name MatchSetup
extends RefCounted
## Everything that can be chosen before a match, and the rules of what goes together.

signal changed

const MOST_PLAYERS := 8
const SIZES := {128: "tiny", 192: "small", 256: "normal", 320: "medium", 384: "large", 448: "very_large", 512: "giant"}
const RESOURCES := {100: "very_low", 300: "low", 500: "medium", 1000: "high", 3000: "very_high", 50000: "deathmatch"}
const POPULATION := {"player": [50, 100, 150, 200, 250, 300, 10000], "team": [100, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 700, 800, 1000, 10000], "world": [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1600, 2000, 2400, 10000]}
const USUAL_POPULATION := {"player": 300, "team": 400, "world": 600}
const SPEEDS := [0.1, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
## Only for matches that nobody plays, because no player could follow them.
const FAST_SPEEDS := [5.0, 10.0, 20.0]
## With more people than this on the map most computers become slow.
const MANY_PEOPLE := 1200
## Colours that can be chosen, those of the original first.
const COLOURS := ["153795", "961414", "56b41f", "e7c805", "32aaaa", "a050c8", "dc7310", "404040", "e6e6e6", "f08cb4", "7a4a20", "1e6e46", "8cc8ff", "c8a0ff", "b4c832", "5a1432"]

## Others may take part through the network.
var online := false
var kind := "random"
var filter := "default"
var map := "random/mainland"
var size := 256
## who: "me", "computer", "closed", "open" (nobody plays there, but the town stands on the map) or the short name of somebody else; civ, colour, team, level, behaviour, name
var players: Array[Dictionary] = []
var conditions: PackedStringArray = ["conquest"]
var relic_count := 1
var relic_minutes := 0
var wonder_minutes := 0
var regicide_garrison := false
var ceasefire := 0
var speed := 1.0
var teams_locked := false
var last_man := false
var resources := 300
var population_kind := "player"
var population := 300
var spies := true
var cheats := false
var treasures := true
var nomad := false
var explored := false
var revealed := false
var allied_view := false
var biome := ""
var placement := ""
var landscape := ""
var daytime := ""
var water_level := ""
var sea_rise := -1
var difficulty := 3
var seed := -1
var stance := ""
var survivors := false
## The match counts for the rating of both players in the lobby.
var rated := false
## The host wants it to count if that is possible.
var wants_rating := true
## The name of the host in a match with others.
var own_name := ""
## The match is on the list of the lobby.
var may_rate := false
## Names of the people in a network by the short name they have as `who`.
var nicks := {}
## A stored match that goes on: only who plays which place is still open.
var stored := {}


func _init(with_others := false) -> void:
	online = with_others
	set_count(2)
	use_map(map)
	teams_locked = online
	# Alone it is one's own business whether one cheats.
	cheats = not online


func facts() -> Dictionary:
	return Maps.facts(map)


## A scenario decides nearly everything itself.
func fixed() -> bool:
	return kind == "scenario" or not stored.is_empty()


func most_players() -> int:
	return MOST_PLAYERS if kind == "random" else Maps.players(map)


func fresh_player(number: int) -> Dictionary:
	return {"who": "me" if number == 0 else "computer", "civ": "random", "colour": COLOURS[number], "team": -1, "level": int(Settings.value("computer_level")), "behaviour": str(Settings.value("computer_behaviour")), "name": "", "limit": 0}


func set_count(count: int) -> void:
	count = clampi(count, 1, maxi(most_players(), 1))
	while players.size() > count:
		players.pop_back()
	while players.size() < count:
		var new := fresh_player(players.size())
		new.colour = free_colour()
		players.append(new)
	if players.all(func(p: Dictionary) -> bool: return p.who != "me") and not _watches:
		players[0].who = "me"
	_slow_down()
	changed.emit()


## Speeds that can be chosen now.
func speeds() -> Array:
	return SPEEDS + (FAST_SPEEDS if players.all(func(p: Dictionary) -> bool: return p.who in ["computer", "closed", "open"]) else [])


## Once somebody plays, the match may not be too fast any more.
func _slow_down() -> void:
	if speed not in speeds() and speed > SPEEDS[-1]:
		speed = 1.0


var _watches := false


## Watch the others instead of playing.
func watch(on: bool) -> void:
	_watches = on
	for player in players:
		if player.who == "me":
			player.who = "computer"
	if not on:
		players[0].who = "me"
	_slow_down()
	changed.emit()


func watching() -> bool:
	return _watches


func free_colour() -> String:
	for colour: String in COLOURS:
		if players.all(func(p: Dictionary) -> bool: return p.colour != colour):
			return colour
	return COLOURS[0]


## Give a player a colour; who had it before takes the old one.
func set_colour(number: int, colour: String) -> void:
	for player in players:
		if player.colour == colour:
			player.colour = players[number].colour
	players[number].colour = colour
	changed.emit()


## Decide who plays at a place. Everybody has only one place.
func set_who(number: int, who: String) -> void:
	var before: String = players[number].who
	if who not in ["computer", "closed", "open"]:
		for i in players.size():
			if players[i].who == who and i != number:
				players[i].who = before
				_swap(i, number)
		if who == "me":
			_watches = false
	elif before == "me":
		_watches = true
	players[number].who = who
	_slow_down()
	changed.emit()


## Whoever moves to another place takes civilization and colour along, unless the map decides about them.
func _swap(one: int, other: int) -> void:
	if fixed():
		return
	for part: String in ["civ", "colour", "level", "behaviour"]:
		if part == "civ" and (players[one].get("civ_fixed", false) or players[other].get("civ_fixed", false)):
			continue
		var kept: Variant = players[one][part]
		players[one][part] = players[other][part]
		players[other][part] = kept


func set_kind(new: String) -> void:
	if kind == new:
		return
	kind = new
	if not Maps.filters(kind).has(filter):
		filter = "default" if Maps.filters(kind).has("default") else "all"
	var maps := Maps.list(kind, filter)
	use_map("random/mainland" if kind == "random" and maps.has("random/mainland") else maps[0] if not maps.is_empty() else "")


func set_filter(new: String) -> void:
	filter = new
	var maps := Maps.list(kind, filter)
	if map != "random" and not maps.has(map) and not maps.is_empty():
		use_map(maps[0])
	else:
		changed.emit()


## Take a map with what it demands. "random" is any map of the filter.
func use_map(new: String) -> void:
	map = new
	var settings := facts()
	if kind != "random":
		var wanted: Array = settings.get("PlayerData", [])
		set_count(wanted.size())
		for i in players.size():
			var given: Dictionary = wanted[i] if wanted[i] is Dictionary else {}
			var fixed_civ: String = given.get("Civ", "")
			players[i].civ_fixed = fixed_civ != ""
			if fixed_civ != "":
				players[i].civ = fixed_civ
			players[i].name = Texts.of(given.get("Name", "")) if fixed() else ""
			players[i].limit = int(given.get("PopulationLimit", 0)) if fixed() else 0
			if fixed():
				players[i].team = int(given.get("Team", -1))
				if given.get("Color") is Dictionary:
					players[i].colour = Color8(int(given.Color.r), int(given.Color.g), int(given.Color.b)).to_html(false)
				if given.has("AI") and players[i].who == "computer" and str(given.AI) == "":
					players[i].who = "closed"
			elif given.get("Team", -1) >= 0:
				players[i].team = int(given.Team)
	else:
		for player in players:
			player.civ_fixed = false
			player.name = ""
			player.limit = 0
	teams_locked = settings.get("LockTeams", online and not fixed()) or population_kind == "team"
	last_man = last_man and not teams_locked
	if fixed():
		ceasefire = int(settings.get("Ceasefire", 0))
		if settings.has("VictoryConditions"):
			conditions = PackedStringArray(settings.VictoryConditions)
		explored = settings.get("ExploreMap", false) or settings.get("RevealMap", false)
		revealed = settings.get("RevealMap", false)
		allied_view = settings.get("AllyView", false)
		last_man = settings.get("LastManStanding", false) and not teams_locked
		resources = int(settings.get("StartingResources", 300))
		population_kind = settings.get("PopulationCapType", "player")
		population = int(settings.get("PopulationCap", USUAL_POPULATION[population_kind]))
		nomad = settings.get("Nomad", false)
		spies = not settings.get("DisableSpies", false)
		treasures = not settings.get("DisableTreasures", false)
		regicide_garrison = settings.get("RegicideGarrison", false)
		relic_count = maxi(int(settings.get("RelicCount", 1)), 1)
		relic_minutes = int(settings.get("RelicDuration", 0))
		wonder_minutes = int(settings.get("WonderDuration", 0))
	# Only random maps can be without towns at the beginning.
	nomad = nomad and (kind == "random" or fixed())
	speed = float(settings.get("gameSpeed", speed))
	biome = "random" if settings.has("SupportedBiomes") else ""
	placement = "random" if settings.has("PlayerPlacements") else ""
	landscape = "random" if settings.has("Landscapes") else ""
	daytime = "random" if settings.has("Daytime") else ""
	water_level = ""
	for level: Dictionary in settings.get("WaterLevels", []):
		if level.get("Default", false):
			water_level = level.Name
	sea_rise = int(settings.SeaLevelRise.Default) if settings.has("SeaLevelRise") else -1
	changed.emit()


func biomes() -> PackedStringArray:
	var wanted: Variant = facts().get("SupportedBiomes", [])
	var found: Array = wanted if wanted is Array else Maps.biomes().keys().filter(func(b: String) -> bool: return b.begins_with(wanted))
	found.sort_custom(func(a: String, b: String) -> bool: return Texts.of(Maps.biomes()[a].Title).naturalnocasecmp_to(Texts.of(Maps.biomes()[b].Title)) < 0)
	return PackedStringArray(found)


func has_condition(name: String) -> bool:
	return conditions.has(name)


## Some ways to win contain others.
func excluded(name: String) -> bool:
	for other in conditions:
		if name in MatchWords.condition(other).get("DisabledWhenChecked", []):
			return true
	return false


func set_condition(name: String, on: bool) -> void:
	var list := Array(conditions)
	list.erase(name)
	if on:
		list.append(name)
		list = list.filter(func(n: String) -> bool: return n not in MatchWords.condition(name).get("DisabledWhenChecked", []))
	conditions = PackedStringArray(list)
	changed.emit()


func set_population_kind(new: String) -> void:
	population_kind = new
	population = USUAL_POPULATION[new]
	if new == "team":
		teams_locked = true
		last_man = false
	changed.emit()


## Change a simple value and what depends on it.
func put(name: String, value: Variant) -> void:
	set(name, value)
	match name:
		"teams_locked":
			last_man = last_man and not value
		"revealed":
			explored = explored or value
		"explored":
			revealed = revealed and value
		"cheats":
			rated = rated and not value
	changed.emit()


## Only a match between two people who are not allied can count.
func can_be_rated() -> bool:
	var active := players.filter(func(p: Dictionary) -> bool: return p.who != "closed")
	return may_rate and stored.is_empty() and active.size() == 2 and active.all(func(p: Dictionary) -> bool: return p.who != "computer") and (active[0].team < 0 or active[0].team != active[1].team)


## Decide whether the match counts, and what follows from it: fixed teams and no cheats.
func settle_rating() -> void:
	rated = wants_rating and can_be_rated()
	if rated:
		teams_locked = true
		last_man = false
		cheats = false


## What keeps the match from starting, or an empty text.
func problem() -> String:
	if map == "":
		return "setup.problem.map"
	var active := players.filter(func(p: Dictionary) -> bool: return p.who != "closed")
	if active.is_empty():
		return "setup.problem.players"
	return ""


## Things that are allowed but surely not meant.
func warning() -> String:
	var active := players.filter(func(p: Dictionary) -> bool: return p.who != "closed")
	var teams := {}
	for player: Dictionary in active:
		teams[player.team if player.team >= 0 else -10 - teams.size()] = true
	if active.size() > 1 and teams.size() < 2 and teams_locked:
		return "setup.warning.teams"
	if facts().get("Keywords", []).has("naval") and active.any(func(p: Dictionary) -> bool: return p.who == "computer" and p.level < 2):
		return "setup.warning.naval"
	if kind == "random" and active.size() > 4 and size < 192:
		return "setup.warning.small"
	if most_people() > MANY_PEOPLE:
		return "setup.warning.population"
	if online and cheats:
		return "setup.warning.cheats"
	return ""


## How many people there can be in the whole match, without those of unlimited matches.
func most_people() -> int:
	if population >= 10000:
		return 0
	var active := players.filter(func(p: Dictionary) -> bool: return p.who != "closed")
	match population_kind:
		"world":
			return population
		"team":
			var teams := {}
			for i in active.size():
				teams[active[i].team if active[i].team >= 0 else -1 - i] = true
			return population * teams.size()
	return population * active.size()


## The settings as the simulation and the random maps read them. Everything that is left open is decided now.
func settings() -> Dictionary:
	var random := RandomNumberGenerator.new()
	random.randomize()
	var number := seed if seed >= 0 else random.randi()
	random.seed = number
	var pick := func(list: Array) -> Variant: return list[random.randi() % list.size()]
	var made := {} if kind == "random" else facts().duplicate(true)
	for word: String in ["Kind", "Own", "Size"]:
		made.erase(word)
	var civs := Array(Civs.playable())
	var data := []
	var taken := {}
	for i in players.size():
		var player := players[i]
		var given: Dictionary = (made.get("PlayerData", [])[i] if i < made.get("PlayerData", []).size() and made.PlayerData[i] is Dictionary else {}).duplicate(true)
		var colour := Color(player.colour as String)
		var civ: String = pick.call(civs) if player.civ == "random" else player.civ
		var name := name_for(i)
		if player.who == "computer" and player.name == "":
			# Computer players bear the names of great people of their civilization.
			var known: Array = (Civs.all()[civ].get("AINames", []) as Array).filter(func(n: String) -> bool: return not taken.has(n))
			if not known.is_empty():
				name = pick.call(known)
				taken[name] = true
		given.merge({"Civ": civ, "Color": {"r": colour.r8, "g": colour.g8, "b": colour.b8}, "Team": player.team, "Name": name, "AI": "petra" if player.who == "computer" else "", "AIDiff": player.level, "AIBehavior": player.behaviour, "Removed": player.who == "closed"}, true)
		if player.limit > 0:
			given.PopulationLimit = player.limit
		data.append(given)
	made.merge({
		"PlayerData": data, "VictoryConditions": Array(conditions), "RelicCount": relic_count, "RelicDuration": relic_minutes, "WonderDuration": wonder_minutes, "RegicideGarrison": regicide_garrison,
		"Ceasefire": ceasefire, "LockTeams": teams_locked, "LastManStanding": last_man, "StartingResources": resources, "PopulationCapType": population_kind, "PopulationCap": population,
		"DisableSpies": not spies, "CheatsEnabled": cheats or not online, "DisableTreasures": not treasures, "Nomad": nomad, "ExploreMap": explored, "RevealMap": revealed, "AllyView": allied_view, "Seed": number, "TriggerDifficulty": difficulty,
		"Survivors": survivors, "RatingEnabled": rated,
	}, true)
	if stance != "":
		made.DefaultStance = stance
	if kind == "random":
		made.Size = size
		for pair: Array in [["Biome", biome], ["PlayerPlacement", placement], ["Landscape", landscape], ["Daytime", daytime], ["waterLevel", water_level]]:
			if pair[1] != "":
				made[pair[0]] = pair[1]
		if sea_rise >= 0:
			made.SeaLevelRiseTime = sea_rise
	return made


## The map that will be played; "random" is decided here.
func chosen_map() -> String:
	if map != "random":
		return map
	var maps := Array(Maps.list(kind, filter)).filter(func(m: String) -> bool: return kind == "random" or Maps.players(m) == players.size())
	return maps.pick_random() if not maps.is_empty() else "random/mainland"


func name_for(number: int) -> String:
	var player := players[number]
	if player.who == "me":
		return own_name if own_name != "" else my_name()
	if nicks.has(player.who):
		return nicks[player.who]
	return player.name if player.name != "" else "Player %d" % (number + 1)


static func my_name() -> String:
	var name := str(Settings.value("player_name")).strip_edges()
	if name == "":
		name = OS.get_environment("USERNAME") if OS.has_environment("USERNAME") else OS.get_environment("USER")
	return name if name != "" else "Player 1"


## Number of the player who sits here, or -1 for somebody who only watches.
func my_number() -> int:
	for i in players.size():
		if players[i].who == "me":
			return i + 1
	return -1


# In a network


func store_for_net(my_id: String) -> Dictionary:
	var kept := store()
	for player: Dictionary in kept.players:
		if player.who == "me":
			player.who = my_id
	kept.nicks = nicks
	kept.stored = {"title": stored.get("title", "")} if not stored.is_empty() else {}
	return kept


## Show what the host has decided. Whatever makes no sense stays as it was.
func take_from_net(kept: Dictionary, my_id: String) -> void:
	for name in KEPT:
		var new: Variant = kept.get(name)
		if get(name) is PackedStringArray:
			if new is Array and new.size() < 20 and new.all(func(w: Variant) -> bool: return w is String):
				set(name, PackedStringArray(new))
		elif typeof(new) == typeof(get(name)):
			set(name, new)
	if map != "random" and not Maps.sounds_right(map):
		map = "random"
	nicks.clear()
	for who: Variant in kept.nicks if kept.get("nicks") is Dictionary else {}:
		if who is String and nicks.size() < 100:
			nicks[who] = Net._plain(kept.nicks[who])
	stored = {}
	if kept.get("stored") is Dictionary and kept.stored.has("title"):
		stored.title = Net._plain(kept.stored.title, 80)
	players.clear()
	for told: Variant in kept.players if kept.get("players") is Array else []:
		if not told is Dictionary or players.size() >= MOST_PLAYERS:
			continue
		var player := fresh_player(players.size())
		for part: String in told:
			if part == "civ_fixed" and told[part] is bool or player.has(part) and typeof(told[part]) == typeof(player[part]):
				player[part] = told[part]
		player.name = Net._plain(player.name)
		player.colour = player.colour if player.colour.is_valid_html_color() else COLOURS[players.size()]
		if player.who == my_id:
			player.who = "me"
		players.append(player)
	_watches = my_number() < 0
	changed.emit()


## Take everything from a stored match.
func use_stored(head: Dictionary) -> void:
	var settings: Dictionary = JSON.parse_string(head.settings)
	stored = head
	kind = Maps.facts(head.map).get("Kind", "random")
	map = head.map
	players.clear()
	var data: Array = settings.get("PlayerData", [])
	for i in data.size():
		var given: Dictionary = data[i] if data[i] is Dictionary else {}
		var player := fresh_player(i)
		var colour: Variant = given.get("Color")
		var computer: bool = str(given.get("AI", "")) != ""
		player.merge({
			"who": "computer" if computer else "closed" if given.get("Removed", false) else "me" if i + 1 == int(head.viewer) else "open", "civ": given.get("Civ", "athen"), "civ_fixed": true, "team": int(given.get("Team", -1)),
			"colour": Color8(int(colour.r), int(colour.g), int(colour.b)).to_html(false) if colour is Dictionary else COLOURS[i], "level": int(given.get("AIDiff", 3)), "behaviour": given.get("AIBehavior", "random"),
			"name": str(given.get("Name", "")), "limit": int(given.get("PopulationLimit", 0))}, true)
		players.append(player)
	conditions = PackedStringArray(settings.get("VictoryConditions", []))
	for pair: Array in [["RelicCount", "relic_count"], ["RelicDuration", "relic_minutes"], ["WonderDuration", "wonder_minutes"], ["RegicideGarrison", "regicide_garrison"], ["Ceasefire", "ceasefire"], ["LockTeams", "teams_locked"], ["LastManStanding", "last_man"], ["StartingResources", "resources"], ["PopulationCapType", "population_kind"], ["PopulationCap", "population"], ["CheatsEnabled", "cheats"], ["Nomad", "nomad"], ["ExploreMap", "explored"], ["RevealMap", "revealed"], ["AllyView", "allied_view"], ["Size", "size"]]:
		if settings.get(pair[0]) != null:
			set(pair[1], int(settings[pair[0]]) if get(pair[1]) is int else settings[pair[0]])
	_watches = my_number() < 0
	changed.emit()


# Keeping what was chosen


const KEPT: PackedStringArray = ["kind", "filter", "map", "size", "conditions", "relic_count", "relic_minutes", "wonder_minutes", "regicide_garrison", "ceasefire", "speed", "teams_locked", "last_man", "resources", "population_kind", "population", "spies", "cheats", "treasures", "nomad", "explored", "revealed", "allied_view", "biome", "placement", "landscape", "daytime", "water_level", "sea_rise", "difficulty", "seed", "stance", "survivors", "rated", "wants_rating"]


func store() -> Dictionary:
	var kept := {"players": players.duplicate(true)}
	for name in KEPT:
		kept[name] = Array(get(name)) if get(name) is PackedStringArray else get(name)
	# Alone cheats are always allowed, which means nothing for matches with others.
	if not online:
		kept.erase("cheats")
	return kept


func recall(kept: Dictionary) -> void:
	if not kept.has("map") or kept.map != "random" and Maps.facts(kept.map).is_empty():
		return
	kind = kept.get("kind", kind)
	filter = kept.get("filter", filter) if FILTERS_KNOWN.call(kept.get("filter", "")) else "all"
	map = kept.map
	set_count((kept.get("players", []) as Array).size())
	use_map(map)
	for name in KEPT:
		if not kept.has(name) or name in ["kind", "filter", "map"]:
			continue
		var old: Variant = get(name)
		var new: Variant = kept[name]
		set(name, PackedStringArray(new) if old is PackedStringArray else int(new) if old is int else new)
	for i in mini(players.size(), kept.players.size()):
		var former: Dictionary = kept.players[i]
		for key: String in ["who", "civ", "colour", "team", "level", "behaviour"]:
			if former.has(key) and not (key == "civ" and players[i].get("civ_fixed", false)) and not (fixed() and key in ["colour", "team"]):
				players[i][key] = int(former[key]) if key in ["team", "level"] else former[key]
		if players[i].who not in ["me", "computer", "closed", "open"]:
			players[i].who = "open" if online else "computer"
	cheats = cheats or not online
	_slow_down()
	_watches = my_number() < 0
	changed.emit()


## Begin with what was chosen the last time. Whether teams are locked depends only on whether others take part, as in the original.
func take_last() -> void:
	if Settings.on("keep_setup"):
		recall(Settings.table("setup_online" if online else "setup"))
	if not fixed() and population_kind != "team":
		teams_locked = online
		last_man = last_man and not teams_locked
	# Whoever opens a match for others plays, too.
	if online and my_number() < 0:
		watch(false)
	changed.emit()


static var FILTERS_KNOWN := func(name: String) -> bool: return Maps.FILTERS.has(name)
