extends SceneTree
## Writes the licences of everything the program is built from: godot --headless --script licences.gd -- <file> <folder of the fonts>


func _init() -> void:
	var words := OS.get_cmdline_user_args()
	var file := FileAccess.open(words[0], FileAccess.WRITE)
	file.store_string(FileAccess.get_file_as_string((get_script() as Script).resource_path.get_base_dir().path_join("licences_head.txt")))
	file.store_string("\n\n==== Godot Engine ====\n\n" + Engine.get_license_text() + "\n\n==== Parts of the Godot Engine ====\n")
	for part: Dictionary in Engine.get_copyright_info():
		file.store_string("\n" + part.name + "\n")
		for piece: Dictionary in part.parts:
			for who: String in piece.copyright:
				file.store_string("   (c) " + who + "\n")
			file.store_string("   Licence: " + piece.license + "\n")
	var texts := Engine.get_license_info()
	for name: String in texts:
		file.store_string("\n\n==== " + name + " ====\n\n" + texts[name])
	for font: String in ["Alegreya", "AlegreyaSans", "Cinzel"]:
		file.store_string("\n\n==== Font " + font + " ====\n\n" + FileAccess.get_file_as_string(words[1].path_join("OFL-%s.txt" % font)))
	quit()
