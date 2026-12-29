class_name Maps
extends RefCounted
## All maps with their settings, read from one list that `tools/maps/index.py` makes, and those that the player has made.

const OWN := "user://maps"
const TYPES: PackedStringArray = ["random", "skirmish", "scenario"]
## Name of the filter and the words that a map must or must not have.
const FILTERS := {"default": ["!naval", "!demo", "!hidden"], "naval": ["naval"], "demo": ["demo"], "new": ["new"], "multiplayer": ["multiplayer"], "trigger": ["trigger"], "own": [], "all": []}

static var _all := {}
static var _biomes := {}
static var _previews := {}


static func all() -> Dictionary:
	if _all.is_empty():
		var read: Variant = JSON.parse_string(FileAccess.get_file_as_string(Civs.folder().path_join("maps/index.json")))
		if read is Dictionary:
			_all = read.maps
			_biomes = read.biomes
		_add_own()
	return _all


static func biomes() -> Dictionary:
	all()
	return _biomes


## Look again for maps from the editor.
static func reload() -> void:
	_all = {}
	_previews = {}


## A map of somebody else, only for a match with them.
static func add_guest(map: String, facts: Dictionary, picture: PackedByteArray) -> void:
	all()[map] = facts
	var image := Image.new()
	_previews[map] = ImageTexture.create_from_image(image) if not picture.is_empty() and image.load_webp_from_buffer(picture) == OK else null


static func _add_own() -> void:
	for file in DirAccess.get_files_at(OWN) if DirAccess.dir_exists_absolute(OWN) else PackedStringArray():
		if not file.ends_with(".json"):
			continue
		var facts: Variant = JSON.parse_string(FileAccess.get_file_as_string(OWN.path_join(file)))
		if facts is Dictionary:
			facts.Kind = facts.get("Kind", "scenario")
			facts.Own = true
			_all["own/" + file.get_basename()] = facts


static func facts(map: String) -> Dictionary:
	return all().get(map, {})


static func name_of(map: String) -> String:
	return Texts.of("setup.random_map") if map == "random" else Texts.of(facts(map).get("Name", map.get_file()))


## The file without its ending, as the simulation wants it.
static func path_of(map: String) -> String:
	return ProjectSettings.globalize_path(OWN).path_join(map.trim_prefix("own/")) if map.begins_with("own/") else Civs.folder().path_join("maps").path_join(map)


## Text for the player: colours of the original are written as [color="red"].
static func about(map: String) -> String:
	return Texts.of(facts(map).get("Description", "")).replace("[color=\"", "[color=").replace("\"]", "]")


static func fits(map: String, filter: String) -> bool:
	var words: Array = facts(map).get("Keywords", [])
	if filter == "own":
		return facts(map).get("Own", false)
	for word: String in FILTERS[filter]:
		if words.has(word.trim_prefix("!")) == word.begins_with("!"):
			return false
	return true


## Names of all maps of a kind that pass a filter, sorted as the player reads them.
static func list(kind: String, filter := "all") -> PackedStringArray:
	var found: Array = all().keys().filter(func(map: String) -> bool: return all()[map].Kind == kind and fits(map, filter))
	found.sort_custom(func(a: String, b: String) -> bool: return name_of(a).naturalnocasecmp_to(name_of(b)) < 0)
	return PackedStringArray(found)


static func filters(kind: String) -> PackedStringArray:
	return PackedStringArray(FILTERS.keys().filter(func(f: String) -> bool: return not list(kind, f).is_empty()))


## Number of players that a map is made for; random maps take any number.
static func players(map: String) -> int:
	return (facts(map).get("PlayerData", []) as Array).size()


static func preview(map: String, variant := "") -> Texture2D:
	var name := map if variant == "" else map.get_base_dir().path_join(variant.get_basename())
	if not _previews.has(name):
		var path := "res://art/ui/maps/%s.png" % name
		if ResourceLoader.exists(path):
			_previews[name] = load(path)
		elif map.begins_with("own/") and FileAccess.file_exists(OWN.path_join(map.trim_prefix("own/") + ".png")):
			_previews[name] = ImageTexture.create_from_image(Image.load_from_file(OWN.path_join(map.trim_prefix("own/") + ".png")))
		elif variant != "":
			return preview(map)
		else:
			_previews[name] = null
	return _previews[name]
