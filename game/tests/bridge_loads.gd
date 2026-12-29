extends SceneTree
## Checks that Godot finds the Rust simulation: godot --headless --path game --script tests/bridge_loads.gd

func _init() -> void:
	for name in ["Game", "Stage", "WorldMap"]:
		if not ClassDB.class_exists(name):
			push_error("The Rust simulation is not loaded: %s is missing" % name)
			quit(1)
			return
	print("SIMULATION on Godot ", Engine.get_version_info().string)
	quit(0)
