class_name Campaigns
extends RefCounted
## Campaigns are lists of levels in `data/campaigns`. The player goes through each of them in as many runs as they like.

const FOLDER := "user://campaigns"
const LAST := "campaign"


## All campaigns: name of the file and its content.
static func all() -> Dictionary:
	var found := {}
	var folder := Civs.folder().path_join("campaigns")
	for file in DirAccess.get_files_at(folder):
		var read: Variant = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join(file))) if file.ends_with(".json") else null
		if read is Dictionary:
			found[file.get_basename()] = read
	return found


## All runs that were begun, the latest first: {file, campaign, name, completed, played}
static func runs() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for file in DirAccess.get_files_at(FOLDER) if DirAccess.dir_exists_absolute(FOLDER) else PackedStringArray():
		var run := run_of(file.get_basename())
		if not run.is_empty():
			found.append(run)
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.played > b.played)
	return found


static func run_of(file: String) -> Dictionary:
	var path := FOLDER.path_join(file + ".json")
	var read: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if file != "" and FileAccess.file_exists(path) else null
	if not read is Dictionary or not all().has(read.get("campaign", "")):
		return {}
	read.file = file
	return read


static func store(run: Dictionary) -> void:
	DirAccess.make_dir_recursive_absolute(FOLDER)
	run.played = Time.get_unix_time_from_system()
	var kept := run.duplicate()
	kept.erase("file")
	var file := FileAccess.open(FOLDER.path_join(run.file + ".json"), FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(kept, "\t"))


static func begin(campaign: String, name: String) -> Dictionary:
	var file := name.validate_filename().strip_edges().left(40)
	if file == "":
		file = campaign
	var free := file
	var number := 2
	while FileAccess.file_exists(FOLDER.path_join(free + ".json")):
		free = "%s %d" % [file, number]
		number += 1
	var run := {"file": free, "campaign": campaign, "name": name if name != "" else Texts.of(all()[campaign].Name), "completed": []}
	store(run)
	Settings.put(LAST, free)
	return run


static func remove(run: Dictionary) -> void:
	DirAccess.remove_absolute(FOLDER.path_join(run.file + ".json"))


## A level is open when those before it that it needs have been won.
static func is_open(run: Dictionary, level: Dictionary) -> bool:
	for needed: String in str(level.get("Requires", "")).split("+", false):
		if needed.strip_edges() not in run.completed:
			return false
	return true


## The player has won a level.
static func complete(campaign: Dictionary) -> void:
	var run := run_of(campaign.get("run", ""))
	if not run.is_empty() and campaign.level not in run.completed:
		run.completed.append(campaign.level)
		store(run)


static func has_current() -> bool:
	return not run_of(str(Settings.value(LAST))).is_empty()


static func continue_current(windows: Windows) -> void:
	show_run(windows, str(Settings.value(LAST)))


static func show_run(windows: Windows, file: String) -> void:
	var run := run_of(file)
	if run.is_empty():
		return
	Settings.put(LAST, file)
	windows.open("campaign", CampaignPage.new(windows, run), true)


static func choose(windows: Windows) -> void:
	windows.open("campaigns", CampaignsPage.new(windows, false), true)


static func load_run(windows: Windows) -> void:
	windows.open("campaigns", CampaignsPage.new(windows, true), true)
