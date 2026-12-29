class_name Replays
extends RefCounted
## Recordings of all matches. Each has a folder with what the match was started with, the orders of every turn and the outcome.

const FOLDER := "user://replays"
const ABOUT := "match.json"
const ORDERS := "orders.bin"
const OUTCOME := "outcome.json"
const FORMAT := 2.0


## Make the folder for a new recording, "" if that is not possible.
static func begin(what: Dictionary) -> String:
	var folder := ProjectSettings.globalize_path(FOLDER).path_join(Time.get_datetime_string_from_system().replace(":", "-"))
	while DirAccess.dir_exists_absolute(folder):
		folder += "-2"
	if DirAccess.make_dir_recursive_absolute(folder) != OK:
		return ""
	if not what.get("state", PackedByteArray()).is_empty():
		_store(folder.path_join("state.bin"), what.state)
	return folder


## Write down what the match is, as soon as it has begun.
static func describe(folder: String, session: Session, what: Dictionary) -> void:
	var players: Array = []
	for number: int in session.game.player_count():
		var facts: Dictionary = session.game.player(number)
		players.append({"name": facts.name, "civ": facts.civ, "colour": (facts.colour as Color).to_html(false), "team": facts.team, "computer": number in session.computers})
	var settings := session.match_settings()
	var about := {
		"format": FORMAT, "map": what.map, "title": Maps.facts(what.map).get("Name", settings.get("Name", "")), "settings": session.settings_text, "viewer": what.viewer, "began": Time.get_unix_time_from_system(),
		"players": players, "online": session.online, "campaign": session.campaign, "seconds": session.game.seconds(), "version": ProjectSettings.get_setting("application/config/version", "1"),
	}
	_write(folder.path_join(ABOUT), about)
	var map: PackedByteArray = session.game.made_map()
	if not map.is_empty():
		_store(folder.path_join("map.bin"), map)


static func finish(folder: String, session: Session) -> void:
	session.game.finish()
	var outcome := SummaryPage.collect(session)
	# Whoever only had a short look does not want to keep that.
	if outcome.seconds < 10.0:
		remove(folder)
	else:
		_write(folder.path_join(OUTCOME), outcome)


static func all() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for name in DirAccess.get_directories_at(FOLDER) if DirAccess.dir_exists_absolute(FOLDER) else PackedStringArray():
		var folder := ProjectSettings.globalize_path(FOLDER).path_join(name)
		var about: Variant = _read(folder.path_join(ABOUT))
		if not about is Dictionary or about.get("format", 0) != FORMAT or not FileAccess.file_exists(folder.path_join(ORDERS)):
			continue
		about.folder = folder
		about.outcome = _read(folder.path_join(OUTCOME))
		about.length = about.outcome.seconds if about.outcome is Dictionary else 0.0
		found.append(about)
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.began > b.began)
	return found


static func play(about: Dictionary) -> void:
	var folder: String = about.folder
	var part := func(name: String) -> PackedByteArray:
		var bytes := FileAccess.get_file_as_bytes(folder.path_join(name)) if FileAccess.file_exists(folder.path_join(name)) else PackedByteArray()
		return bytes.slice(8).decompress(bytes.decode_u64(0), FileAccess.COMPRESSION_ZSTD) if not bytes.is_empty() else bytes
	Main.app.try_to_play({"map": about.map, "settings": about.settings, "viewer": int(about.viewer), "state": part.call("state.bin"), "map_bytes": part.call("map.bin"), "orders": FileAccess.get_file_as_bytes(folder.path_join(ORDERS)), "title": Texts.of(about.title)})


static func remove(folder: String) -> void:
	for file in DirAccess.get_files_at(folder):
		DirAccess.remove_absolute(folder.path_join(file))
	DirAccess.remove_absolute(folder)


static func open(windows: Windows) -> void:
	windows.open("replays", ReplaysPage.new(windows), true)


static func _store(path: String, bytes: PackedByteArray) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file:
		file.store_64(bytes.size())
		file.store_buffer(bytes.compress(FileAccess.COMPRESSION_ZSTD))


static func _write(path: String, facts: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(facts))


static func _read(path: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
