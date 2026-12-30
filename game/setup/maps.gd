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


## Larger pictures and more words than this belong to no map.
const LARGEST_PICTURE := 1 << 20
const LONGEST_SIDE := 1024
const LONGEST_WORDS := 4000


## A map of somebody else, only for a match with them. Whatever could do harm is left out.
static func add_guest(map: String, facts: Dictionary, picture: PackedByteArray) -> void:
	if not map.begins_with("own/") or not sounds_right(map):
		return
	var sound: Dictionary = _harmless(facts)
	for part: Array in [["Name", TYPE_STRING], ["Description", TYPE_STRING], ["Kind", TYPE_STRING], ["PlayerData", TYPE_ARRAY], ["Keywords", TYPE_ARRAY]]:
		if sound.has(part[0]) and typeof(sound[part[0]]) != part[1]:
			sound.erase(part[0])
	if (sound.get("PlayerData", []) as Array).size() > MatchSetup.MOST_PLAYERS + 1:
		return
	sound.Kind = "scenario" if sound.get("Kind") != "skirmish" else "skirmish"
	sound.Own = true
	all()[map] = sound
	var image := Image.new()
	var size := _size_of_webp(picture) if picture.size() <= LARGEST_PICTURE else Vector2i.ZERO
	var fits := size.x in range(1, LONGEST_SIDE + 1) and size.y in range(1, LONGEST_SIDE + 1)
	_previews[map] = ImageTexture.create_from_image(image) if fits and image.load_webp_from_buffer(picture) == OK else null


## Whether this can be the name of a map: some folders and a file inside the folder of the maps.
static func sounds_right(map: String) -> bool:
	var parts := map.split("/")
	return map.length() <= 120 and parts.size() in range(2, 5) and Array(parts).all(func(p: String) -> bool: return p != "" and not p.begins_with(".") and p.is_valid_filename())


## Texts without signs that would change their look, in lists and tables that are not deeper than those of a map.
static func _harmless(what: Variant, depth := 0) -> Variant:
	if what is String:
		return what.replace("[", "(").replace("]", ")").left(LONGEST_WORDS)
	if what is Array:
		return what.slice(0, 1000).map(func(w: Variant) -> Variant: return _harmless(w, depth + 1)) if depth < 6 else []
	if what is Dictionary:
		var made := {}
		for name: Variant in what if depth < 6 else {}:
			if name is String and made.size() < 1000:
				made[name] = _harmless(what[name], depth + 1)
		return made
	return what if what is int or what is float or what is bool else null


## Width and height as the head of the picture tells them, before any room is made for it.
static func _size_of_webp(picture: PackedByteArray) -> Vector2i:
	if picture.size() < 30 or picture.slice(0, 4).get_string_from_ascii() != "RIFF" or picture.slice(8, 12).get_string_from_ascii() != "WEBP":
		return Vector2i.ZERO
	match picture.slice(12, 16).get_string_from_ascii():
		"VP8 ":
			return Vector2i(picture.decode_u16(26) & 0x3FFF, picture.decode_u16(28) & 0x3FFF)
		"VP8L":
			var both := picture.decode_u32(21)
			return Vector2i((both & 0x3FFF) + 1, (both >> 14 & 0x3FFF) + 1)
		"VP8X":
			return Vector2i((picture.decode_u32(24) & 0xFFFFFF) + 1, (picture.decode_u32(26) >> 8) + 1)
	return Vector2i.ZERO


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


## Text for the player: colours of the original are written as [color="red"]. In maps from the editor nothing is coloured.
static func about(map: String) -> String:
	var words := Texts.of(str(facts(map).get("Description", "")))
	return Describe.safe(words) if facts(map).get("Own", false) else words.replace("[color=\"", "[color=").replace("\"]", "]")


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
