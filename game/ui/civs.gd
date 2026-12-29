class_name Civs
extends RefCounted
## What the data tells about the fifteen civilisations.

static var _all := {}


## The data lies beside the project, and beside the program once that has been installed.
static func folder() -> String:
	return ProjectSettings.globalize_path("res://").path_join("../data") if OS.has_feature("editor") else OS.get_executable_path().get_base_dir().path_join("data")


static func all() -> Dictionary:
	if _all.is_empty():
		var path := folder().path_join("simulation/data/civs")
		for file in DirAccess.get_files_at(path):
			if file.ends_with(".json"):
				var facts: Variant = JSON.parse_string(FileAccess.get_file_as_string(path.path_join(file)))
				if facts is Dictionary:
					_all[facts.get("Code", file.get_basename())] = facts
	return _all


static func facts(code: String) -> Dictionary:
	return all().get(code, {})


## Name, history and bonuses that the data keeps with the players.
static func about(code: String) -> Dictionary:
	return Lexicon.kind("special/players/" + code, code) if code != "random" else {"generic": "Random"}


static func name_of(code: String) -> String:
	return Texts.of(about(code).get("generic", code))


## Codes of the civilisations that can be chosen, sorted by their names.
static func playable() -> PackedStringArray:
	var codes: Array = all().keys().filter(func(code: String) -> bool: return all()[code].get("SelectableInGameSetup", true))
	codes.sort_custom(func(a: String, b: String) -> bool: return name_of(a).naturalnocasecmp_to(name_of(b)) < 0)
	return PackedStringArray(codes)
