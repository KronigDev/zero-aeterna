class_name Saves
extends RefCounted
## Stored matches. A file starts with one line about the match, then follows its whole state.

const FOLDER := "user://saves"
const ENDING := ".aeterna"
const QUICK := "quicksave"
const AUTO := "autosave"
const AUTOS := 3
## Changes when older files cannot be read any more.
const FORMAT := 3.0


static func all() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for file in DirAccess.get_files_at(FOLDER) if DirAccess.dir_exists_absolute(FOLDER) else PackedStringArray():
		if not file.ends_with(ENDING):
			continue
		var head := head_of(FOLDER.path_join(file))
		if not head.is_empty():
			found.append(head)
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.saved > b.saved)
	return found


static func head_of(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var head: Variant = JSON.parse_string(file.get_line())
	if not head is Dictionary or head.get("format", 1) != FORMAT:
		return {}
	head.path = path
	return head


## Store the running match. Returns what went wrong.
static func write(session: Session, name: String) -> String:
	DirAccess.make_dir_recursive_absolute(FOLDER)
	var state: PackedByteArray = session.game.save()
	if state.is_empty():
		return "saves.failed"
	var players: Array = []
	for number: int in session.game.player_count():
		var facts: Dictionary = session.game.player(number)
		players.append({"name": facts.name, "civ": facts.civ, "colour": (facts.colour as Color).to_html(false), "state": facts.state, "team": facts.team})
	var settings := session.match_settings()
	var head := {
		"format": FORMAT, "name": name, "map": session.map_id, "title": Maps.facts(session.map_id).get("Name", settings.get("Name", "")), "settings": session.settings_text, "viewer": session.game.viewer(),
		"seconds": session.game.seconds(), "saved": Time.get_unix_time_from_system(), "players": players, "version": ProjectSettings.get_setting("application/config/version", "1"),
		"view": session.camera.view(), "groups": session.selection.stored_groups(), "assist": session.assist.stored(), "campaign": session.campaign,
	}
	# A stop of the computer in the middle must not destroy an older file.
	var path := FOLDER.path_join(file_name(name) + ENDING)
	var file := FileAccess.open(path + ".new", FileAccess.WRITE)
	if file == null:
		return "saves.failed"
	file.store_line(JSON.stringify(head))
	var map: PackedByteArray = session.game.made_map()
	for part: PackedByteArray in [state, map]:
		file.store_64(part.size())
		file.store_var(part.compress(FileAccess.COMPRESSION_ZSTD))
	file.close()
	return "" if DirAccess.rename_absolute(path + ".new", path) == OK else "saves.failed"


## Keep the last automatic states and overwrite the oldest one.
static func write_automatic(session: Session) -> void:
	var oldest := "%s 1" % AUTO
	var age := INF
	for i in range(1, AUTOS + 1):
		var name := "%s %d" % [AUTO, i]
		var head := head_of(FOLDER.path_join(file_name(name) + ENDING))
		var saved: float = head.get("saved", 0.0)
		if saved < age:
			age = saved
			oldest = name
	write(session, oldest)


## State of the match, and the map if it exists nowhere else.
static func content_of(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	file.get_line()
	var parts: Array[PackedByteArray] = []
	for i in 2:
		var size := file.get_64()
		var packed: PackedByteArray = file.get_var()
		parts.append(packed.decompress(size, FileAccess.COMPRESSION_ZSTD) if size > 0 else PackedByteArray())
	return {"state": parts[0], "map": parts[1]}


static func remove(path: String) -> void:
	DirAccess.remove_absolute(path)


static func path_of(name: String) -> String:
	return FOLDER.path_join(file_name(name) + ENDING)


static func file_name(name: String) -> String:
	return name.validate_filename().strip_edges().left(60)


static func title_of(head: Dictionary) -> String:
	var name: String = head.name
	if name == QUICK:
		return Texts.of("saves.quick")
	if name.begins_with(AUTO):
		return Texts.of("saves.auto")
	return name
