extends SceneTree
## Turns silhouettes into pictures: godot --headless --script raster.gd -- <folder with .svg> <folder for .png> <side>


func _init() -> void:
	var given := OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(given[1])
	for name in DirAccess.get_files_at(given[0]):
		if name.ends_with(".svg"):
			var picture := Image.new()
			picture.load_svg_from_string(FileAccess.get_file_as_string(given[0].path_join(name)), given[2].to_float() / 512.0)
			picture.save_png(given[1].path_join(name.replace(".svg", ".png")))
	quit()
