class_name Lexicon
extends RefCounted
## The library of the simulation for menus: facts about units, buildings and technologies without a match.

static var _library: RefCounted
static var _trees := {}


static func library() -> RefCounted:
	if _library == null:
		_library = ClassDB.instantiate("Library")
		var problem: String = _library.load(Civs.folder())
		if problem != "":
			push_error(problem)
	return _library


static func kind(name: String, civ: String) -> Dictionary:
	return library().kind(name, civ)


static func technology(name: String, civ: String) -> Dictionary:
	return library().technology(name, civ)


## Everything a people can build, train and research, with the names of who does it.
static func tree(civ: String) -> Dictionary:
	if not _trees.has(civ):
		var start: PackedStringArray = []
		for entry: Dictionary in Civs.facts(civ).get("StartEntities", []):
			if not entry.Template in start:
				start.append(entry.Template)
		_trees[civ] = library().tree(civ, start)
	return _trees[civ]
