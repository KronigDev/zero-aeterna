extends SceneTree
## Compiles every script and shader of the game: godot --headless --path game --script tests/all_scripts.gd

func _init() -> void:
	var failed := 0
	var todo: PackedStringArray = ["res://"]
	while not todo.is_empty():
		var folder := todo[-1]
		todo.remove_at(todo.size() - 1)
		for name in DirAccess.get_directories_at(folder):
			if not name.begins_with("."):
				todo.append(folder.path_join(name))
		for name in DirAccess.get_files_at(folder):
			if name.ends_with(".gd"):
				var script: GDScript = load(folder.path_join(name))
				if script == null or not script.can_instantiate():
					failed += 1
					print("BROKEN ", folder.path_join(name))
			elif name.ends_with(".gdshader"):
				# A shader with a mistake has no parameters; the engine itself says what is wrong ("SHADER ERROR").
				var shader: Shader = load(folder.path_join(name))
				var code := shader.code if shader != null else ""
				if code.replace("instance uniform", "").replace("global uniform", "").contains("uniform") and shader.get_shader_uniform_list().is_empty():
					failed += 1
					print("BROKEN ", folder.path_join(name))
	print("SCRIPTS ", "all fine" if failed == 0 else "%d broken" % failed)
	quit(failed)
