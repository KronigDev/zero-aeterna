class_name NewMapPage
extends Page
## Begin a new map in the editor: empty, or made by a script for random maps.

const SIZES: PackedInt32Array = [128, 192, 256, 320, 384, 448, 512]

var editor: MapEditor

var _script := ""
var _size := OptionButton.new()
var _count := OptionButton.new()
var _ground := OptionButton.new()
var _height := LineEdit.new()
var _seed := LineEdit.new()
## Choices that only some scripts offer; the first entry of each leaves it to chance.
var _biome := OptionButton.new()
var _placement := OptionButton.new()
var _nomad := CheckBox.new()
var _name := Look.label("", 18, Look.GOLD, Look.bold)
var _empty: Array[Control] = []
var _made: Array[Control] = []
var _start: Button
var _progress := ProgressBar.new()
var _preparation: RefCounted


func _init(for_windows: Windows, for_editor: MapEditor, script_name := "") -> void:
	super(for_windows, Texts.of("editor.new"), Vector2(600, 0))
	editor = for_editor
	_script = script_name
	var kinds := Look.row([], 8)
	var group := ButtonGroup.new()
	for entry: Array in [["editor.new.empty", ""], ["editor.new.random", script_name if script_name != "" else "random/mainland"]]:
		var button := Look.button(Texts.of(entry[0]), func() -> void:
			_script = entry[1]
			_show())
		button.toggle_mode = true
		button.button_group = group
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.button_pressed = (entry[1] == "") == (_script == "")
		kinds.add_child(button)
	body.add_child(kinds)
	for size in SIZES:
		_size.add_item(Texts.of("maps.tiles") % size)
	_size.select(2)
	for n in range(1, 9):
		_count.add_item(str(n))
	_count.select(1)
	for ground: String in ["temperate_grass_01", "medit_grass_field", "desert_dirt_rough", "savanna_grass_a", "snow_01", "medit_sand_wet"]:
		if _grounds().has(ground):
			_ground.add_item(ground.replace("_", " "))
			_ground.set_item_metadata(-1, ground)
	_height.text = "24"
	_seed.text = str(randi() % 100000)
	for box: Button in [_size, _count, _ground, _biome, _placement, _nomad]:
		box.focus_mode = Control.FOCUS_NONE
	for box: OptionButton in [_biome, _placement]:
		box.fit_to_longest_item = false
		box.get_popup().max_size.y = 620
	_nomad.text = Texts.of("rules.nomad")
	Tips.attach(_nomad, Texts.of("rules.nomad.tip"))
	_line("editor.new.size", _size)
	_line("editor.players.count", _count)
	_empty = [_line("editor.new.ground", _ground), _line("editor.new.height", _height)]
	var choose := Look.button(Texts.of("editor.new.choose"), func() -> void:
		var page := MapPage.new(windows, "random", "all", _script)
		page.taken.connect(func(map: String, _filter: String) -> void: windows.open("new", NewMapPage.new(windows, editor, map if map.begins_with("random/") else _script), true))
		windows.open("maps", page, true))
	var again := Look.button(Texts.of("editor.new.reseed"), func() -> void: _seed.text = str(randi() % 100000))
	_seed.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_made = [_line("editor.new.script", Look.row([_name, choose], 10)), _line("setup.biome", _biome), _line("setup.placement", _placement), _line("editor.new.seed", Look.row([_seed, again], 10)), _nomad]
	body.add_child(_nomad)
	_progress.custom_minimum_size.y = 22
	_progress.visible = false
	body.add_child(_progress)
	_start = Look.button(Texts.of("editor.new.start"), _begin, "play")
	_start.custom_minimum_size.y = 48
	body.add_child(_start)
	_show()


static func _grounds() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://world/ground/grounds.json"))


func _line(title: String, control: Control) -> Control:
	var words := Look.label(Texts.of(title), 17)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	control.custom_minimum_size.x = 260
	var row := Look.row([words, control], 10)
	body.add_child(row)
	return row


func _show() -> void:
	for row in _empty:
		row.visible = _script == ""
	for row in _made:
		row.visible = _script != ""
	_name.text = Maps.name_of(_script) if _script != "" else ""
	if _script == "":
		return
	var setup := _setup()
	_offer(_biome, setup.biomes(), func(biome: String) -> String: return Maps.biomes()[biome].Title)
	_offer(_placement, PackedStringArray(setup.facts().get("PlayerPlacements", [])), func(id: String) -> String: return SetupPage._placement(id).Name)


## Show what a script offers, or nothing if it leaves no choice.
func _offer(box: OptionButton, ids: PackedStringArray, name_of: Callable) -> void:
	box.clear()
	box.add_item(Texts.of("setup.civ.random"))
	box.set_item_metadata(0, "random")
	for id in ids:
		box.add_item(Texts.of(name_of.call(id)))
		box.set_item_metadata(-1, id)
	(box.get_parent() as Control).visible = not ids.is_empty()


func _setup() -> MatchSetup:
	var setup := MatchSetup.new()
	setup.kind = "random"
	setup.use_map(_script)
	return setup


func _begin() -> void:
	var size := SIZES[_size.selected]
	var players := _count.selected + 1
	if _script == "":
		windows.close()
		editor.start_blank(size, _ground.get_item_metadata(_ground.selected), clampf(float(_height.text), 0.0, 600.0), players)
		editor._show_map()
		return
	var setup := _setup()
	setup.set_count(players)
	setup.size = size
	setup.nomad = _nomad.button_pressed
	if setup.biome != "":
		setup.biome = _biome.get_selected_metadata()
	if setup.placement != "":
		setup.placement = _placement.get_selected_metadata()
	setup.seed = maxi(int(_seed.text), 1)
	var settings := setup.settings()
	for entry: Variant in settings.PlayerData:
		if entry is Dictionary:
			entry.erase("AI")
	_start.disabled = true
	_progress.visible = true
	_preparation = ClassDB.instantiate("Preparation")
	_preparation.begin(Civs.folder(), _script, JSON.stringify(settings), PackedByteArray(), PackedByteArray(), false)
	set_process(true)


func _process(_delta: float) -> void:
	if _preparation == null:
		return
	_progress.value = _preparation.share() * 100.0
	if not _preparation.finished():
		return
	var problem: String = editor.workshop.take(_preparation)
	_preparation = null
	windows.close()
	if problem != "":
		windows.tell(Texts.of("editor.new"), Texts.of(problem))
		return
	editor.map_id = ""
	editor.kind = "scenario"
	editor.own_picture = null
	editor.settings = editor._read_settings()
	editor._show_map()
