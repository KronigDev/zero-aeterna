class_name Listing
extends RefCounted
## What the lobby shows about a match: made by the host, read by everybody else.

const SHOWN: PackedStringArray = ["resources", "population", "population_kind", "ceasefire", "speed", "nomad", "treasures", "explored", "revealed", "allied_view", "teams_locked", "last_man", "cheats", "spies", "biome", "relic_count", "relic_minutes", "wonder_minutes", "regicide_garrison", "survivors", "daytime"]


static func facts(net: Net) -> Dictionary:
	var setup := net.setup
	var map: String = net.played_map() if net.running else setup.map
	var made := {
		"title": net.title, "version": Net._version(), "kind": setup.kind, "map": map, "map_title": Maps.name_of(map), "size": int(setup.size), "conditions": Array(setup.conditions), "password": net.password != "", "running": net.running,
		"rated": setup.rated, "stored": not setup.stored.is_empty(), "places": [], "watchers": [], "settings": {},
	}
	for name in SHOWN:
		made.settings[name] = setup.get(name)
	var session := net.session
	for i in setup.players.size():
		var player := setup.players[i]
		var place := {"who": player.who if player.who in ["computer", "open", "closed"] else "person", "name": "", "civ": player.civ, "team": int(player.team), "colour": player.colour, "level": int(player.level), "behaviour": player.behaviour, "here": true, "state": ""}
		if place.who == "person":
			var who: String = net.my_id if player.who == "me" else player.who
			place.name = net.people[who].name if net.people.has(who) else ""
			place.here = net.people.has(who) and net.people[who].here
		if session and session.game and i + 1 < session.game.player_count():
			var seen: Dictionary = session.game.player(i + 1)
			place.civ = seen.civ
			place.team = int(seen.team)
			place.state = seen.state if seen.state != "active" else ""
			if place.who == "computer":
				place.name = seen.name
		made.places.append(place)
	for who: String in net.people:
		var person: Dictionary = net.people[who]
		if person.here and net.place_of(who) < 0:
			made.watchers.append(person.name)
	return made


static func people(entry: Dictionary) -> Array:
	return entry.facts.places.filter(func(p: Dictionary) -> bool: return p.who == "person").map(func(p: Dictionary) -> String: return p.name)


static func everybody(entry: Dictionary) -> Array:
	return people(entry) + entry.facts.watchers


static func has(entry: Dictionary, name: String) -> bool:
	return everybody(entry).any(func(n: String) -> bool: return n.to_lower() == name.to_lower())


## running, waiting (somebody is missing) or open
static func state(entry: Dictionary) -> String:
	if not entry.facts.running:
		return "open"
	return "waiting" if entry.facts.places.any(func(p: Dictionary) -> bool: return p.who == "person" and not p.here and p.state == "") else "running"


static func fits(entry: Dictionary) -> bool:
	return entry.facts.version == Net._version()


static func free_places(entry: Dictionary) -> int:
	return entry.facts.places.filter(func(p: Dictionary) -> bool: return p.who == "open").size()


## Average rating of the people who play, those without one count as beginners.
static func rating(entry: Dictionary, online: Online) -> int:
	var all := people(entry)
	if all.is_empty():
		return 0
	var sum := 0.0
	for name: String in all:
		var known: Variant = online.person(name).get("rating")
		sum += float(known) if known != null else 1200.0
	return roundi(sum / all.size())


static func map_name(entry: Dictionary) -> String:
	var map := str(entry.facts.map)
	# Only the host has the own maps, and their names.
	return Maps.name_of(map) if map == "random" or not map.begins_with("own/") and not Maps.facts(map).is_empty() else str(entry.facts.map_title)


static func players_text(entry: Dictionary) -> String:
	var places: Array = entry.facts.places
	var taken := places.filter(func(p: Dictionary) -> bool: return p.who in ["person", "computer"]).size()
	var most := places.filter(func(p: Dictionary) -> bool: return p.who != "closed").size()
	var text := "%d/%d" % [taken, most]
	return text + " +%d" % entry.facts.watchers.size() if not entry.facts.watchers.is_empty() else text
