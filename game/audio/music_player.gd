class_name MusicPlayer
extends AudioStreamPlayer
## Plays the music that fits the people and the situation, with the rules of the original:
## every people has its own peaceful pieces in random order, everything else falls back to common ones.

enum State { OFF, MENU, PEACE, BATTLE, VICTORY, DEFEAT }

const FOLDER := "res://audio/music/"
const COMMON := {
	State.MENU: ["Honor_Bound.ogg", "An_old_Warhorse_goes_to_Pasture.ogg", "Calm_Before_the_Storm.ogg", "Juno_Protect_You.ogg"],
	State.PEACE: ["Tale_of_Warriors.ogg", "Tavern_in_the_Mist.ogg", "The_Road_Ahead.ogg"],
	State.BATTLE: ["Taiko_1.ogg", "Taiko_2.ogg"],
	State.VICTORY: ["You_are_Victorious!.ogg"],
	State.DEFEAT: ["Dried_Tears.ogg"],
}
const FADE := 1.5
const LOUDNESS := 0.3

var state := State.OFF:
	set(value):
		if value != state:
			state = value
			_start()

var _pieces := COMMON.duplicate(true)
var _queue: Array = []
## A single piece that goes on whatever happens.
var _only := ""


func _ready() -> void:
	bus = &"Music"
	volume_linear = LOUDNESS
	finished.connect(_play_next)


## Use the pieces of a people; `data` is the folder with the game values.
func use_civilisation(data: String, code: String) -> void:
	_pieces = COMMON.duplicate(true)
	var path := data.path_join("simulation/data/civs/%s.json" % code)
	var civilisation: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	if civilisation is not Dictionary:
		return
	var own := {}
	for piece: Dictionary in civilisation.get("Music", []):
		own.get_or_add(State.get(String(piece.Type).to_upper()), []).append(piece.File)
	_pieces.merge(own, true)


func pieces(situation: State) -> Array:
	return _pieces.get(situation, [])


## Play nothing but this piece from now on; without a name everything is as usual again.
func keep_to(piece: String) -> void:
	if piece == _only or piece != "" and not ResourceLoader.exists(FOLDER + piece):
		return
	_only = piece
	_start()


func _start() -> void:
	if _only != "" and playing and stream.resource_path == FOLDER + _only and state != State.MENU:
		return
	_queue = pieces(state).duplicate() if _only == "" or state == State.MENU else [_only]
	if state == State.MENU:
		# The main theme always comes first.
		var others := _queue.slice(1)
		others.shuffle()
		_queue = [_queue[0]] + others
	else:
		_queue.shuffle()
	if playing:
		var fade := create_tween()
		fade.tween_property(self, "volume_linear", 0.0, FADE)
		await fade.finished
	_play_next()


func _play_next() -> void:
	if _queue.is_empty():
		stop()
		return
	var piece: String = _queue.pop_front()
	_queue.append(piece)
	stream = load(FOLDER + piece)
	volume_linear = LOUDNESS
	play()
	print("MUSIC ", piece)
