class_name MatchWords
extends RefCounted
## Describes the settings of a match in words, as the original does before and during a match.


## `players` are the facts of those who take part in a running match.
static func describe(settings: Dictionary, state := "active", players: Array[Dictionary] = []) -> String:
	var lines: PackedStringArray = []
	var add := func(label: String, value: String) -> void:
		if value != "":
			lines.append("[b]%s[/b]  %s" % [Describe._tint(Texts.of(label) if label.contains(".") else label, Look.GOLD), value])
	if state != "active":
		lines.append("[font_size=24]%s[/font_size]" % (Describe.good(Texts.of("news.won.own")) if state == "won" else Describe.bad(Texts.of("news.defeated.own"))))
	var conditions: Array = settings.get("VictoryConditions", [])
	if conditions.is_empty():
		add.call("rules.endless", Texts.of("rules.endless.tip"))
	for name: String in conditions:
		var facts := condition(name)
		var title := Texts.of(facts.get("Title", name))
		if name == "wonder":
			title += " (%s)" % (Texts.of("minutes") % int(settings.get("WonderDuration", 20)))
		elif name == "capture_the_relic":
			title += " (%s)" % (Texts.of("minutes") % int(settings.get("RelicDuration", 20)))
		add.call(title, Texts.of(facts.get("Description", "")))
		if name == "capture_the_relic":
			add.call("rules.relics", str(int(settings.get("RelicCount", 2))))
		elif name == "regicide":
			add.call("rules.heroes", Texts.of("rules.heroes.hide" if settings.get("RegicideGarrison", false) else "rules.heroes.exposed"))
	add.call("rules.teams" if settings.get("LockTeams", false) else "rules.diplomacy", Texts.of("rules.teams.tip" if settings.get("LockTeams", false) else "rules.diplomacy.tip"))
	add.call("rules.last" if settings.get("LastManStanding", false) else "rules.allied", Texts.of("rules.last.tip" if settings.get("LastManStanding", false) else "rules.allied.tip"))
	var peace := int(settings.get("Ceasefire", 0))
	add.call("rules.ceasefire", Texts.of("rules.ceasefire.none") if peace == 0 else Texts.of("rules.ceasefire.tip") % peace)
	add.call("rules.map", Describe.safe(Texts.of(str(settings.get("Name", "")))))
	add.call("rules.about", Texts.of(settings.get("Description", "")))
	if settings.has("StartingResources"):
		add.call("rules.resources", str(int(settings.StartingResources)))
	if settings.has("PopulationCap"):
		add.call("rules.population", "%d (%s)" % [settings.PopulationCap, Texts.of("rules.population." + str(settings.get("PopulationCapType", "player")))])
	for flag: Array in [["Nomad", "rules.nomad"], ["RevealMap", "rules.revealed"], ["ExploreMap", "rules.explored"], ["AllyView", "rules.ally_view"], ["DisableTreasures", "rules.no_treasures"], ["DisableSpies", "rules.no_spies"], ["CheatsEnabled", "rules.cheats"]]:
		if settings.get(flag[0], false):
			add.call(flag[1], Texts.of(flag[1] + ".tip"))
	lines.append("")
	var first: Variant = (settings.get("PlayerData", []) + [null])[0]
	var number := -1 if not first is Dictionary or first.get("Civ", "") == "gaia" else 0          # nature comes first in some lists
	for player: Variant in settings.get("PlayerData", []):
		number += 1
		if not player is Dictionary or player.get("Removed", false):
			continue
		var colour: Dictionary = player.get("Color", {"r": 200, "g": 200, "b": 200})
		var tint := Color8(int(colour.r), int(colour.g), int(colour.b))
		if tint.get_luminance() < 0.35:
			tint = tint.lightened(0.45)
		# Maps leave out what every player has anyway, so ask the match.
		var facts: Dictionary = players[number] if number < players.size() else {"name": player.get("Name", ""), "civ": player.get("Civ", "random")}
		var line := "[b][color=#%s]%s[/color][/b] — %s" % [tint.to_html(false), Describe.safe(Texts.of(facts.name)), Civs.name_of(facts.civ)]
		if player.get("Team", -1) >= 0:
			line += ", " + Texts.of("team.number") % (int(player.Team) + 1)
		if str(player.get("AI", "")) != "":
			line += ", " + Describe.faint("%s, %s" % [Texts.of("computer.%d" % int(player.get("AIDiff", 3))), Texts.of("behaviour." + str(player.get("AIBehavior", "random")))])
		lines.append(line)
	return "\n".join(lines)


static var _conditions := {}


static func condition(name: String) -> Dictionary:
	return conditions().get(name, {})


## All ways to win, in the order of the original.
static func conditions() -> Dictionary:
	if _conditions.is_empty():
		var folder := Civs.folder().path_join("simulation/data/settings/victory_conditions")
		var found: Array = []
		for file in DirAccess.get_files_at(folder):
			var facts: Variant = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join(file)))
			if facts is Dictionary and facts.has("Data"):
				facts.Data.Name = file.get_basename()
				found.append(facts.Data)
		found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.get("GUIOrder", 0) < b.get("GUIOrder", 0))
		for facts: Dictionary in found:
			_conditions[facts.Name] = facts
	return _conditions
