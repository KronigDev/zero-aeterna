extends SceneTree
## Finds out where all buildings burn and smoke: Godot --headless --path game --script tools/marks.gd


func _init() -> void:
	var figures := Figures.new()
	for pack: String in ["figures/people", "figures/beasts", "figures/machines", "world/works", "world/plants"]:
		figures.open("res://art/%s.pack" % pack)
	figures.open_recipes("res://art/world/recipes_works.json")
	figures.add_aliases()
	print("MARKS ", figures.write_marks("res://art/world/marks.json"))
	quit()
