extends SceneTree
## Checks that every people has its pieces and that all files can be played:
## godot --headless --path game --script tests/music.gd

func _init() -> void:
	var data := ProjectSettings.globalize_path("res://").path_join("../data")
	var problems := 0
	var used := {}
	var peoples := 0
	for file in DirAccess.get_files_at(data.path_join("simulation/data/civs")):
		var player := MusicPlayer.new()
		player.use_civilisation(data, file.get_basename())
		peoples += 1
		for state: MusicPlayer.State in [MusicPlayer.State.MENU, MusicPlayer.State.PEACE, MusicPlayer.State.BATTLE, MusicPlayer.State.VICTORY, MusicPlayer.State.DEFEAT]:
			if player.pieces(state).is_empty():
				problems += 1
				printerr("%s has no music for %s" % [file, MusicPlayer.State.find_key(state)])
			for piece: String in player.pieces(state):
				used[piece] = true
		player.free()
	for piece: String in used:
		var stream := load(MusicPlayer.FOLDER + piece) as AudioStream
		if stream == null or stream.get_length() < 5.0:
			problems += 1
			printerr("Cannot play ", piece)
	print("MUSIC %d peoples, %d pieces in use, %d problems" % [peoples, used.size(), problems])
	quit(1 if problems else 0)
