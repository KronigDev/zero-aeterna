class_name Pictures
extends RefCounted
## Portraits, reliefs of technologies and golden signs, read from their packs when they are needed.

const PORTRAIT := preload("res://ui/portrait.gdshader")
const PACKS: PackedStringArray = ["res://art/ui/portraits.pack", "res://art/ui/icons.pack"]

static var _places := {}
static var _files: Array[FileAccess] = []
static var _loaded := {}
static var _empty: ImageTexture


static func _static_init() -> void:
	for path in PACKS:
		var file := FileAccess.open(path, FileAccess.READ)
		if file == null or file.get_buffer(8).get_string_from_ascii() != "ZAPICTS1":
			push_error("Pictures missing: " + path)
			continue
		var size := file.get_64()
		var table: Dictionary = JSON.parse_string(file.get_buffer(size).get_string_from_utf8())
		for name: String in table:
			_places[name] = [_files.size(), 16 + size + int(table[name][0]), int(table[name][1])]
		_files.append(file)


static func has(name: String) -> bool:
	return _places.has(name)


static func picture(name: String) -> Texture2D:
	if _loaded.has(name):
		return _loaded[name]
	if not _places.has(name):
		if _empty == null:
			_empty = ImageTexture.create_from_image(Image.create_empty(4, 4, false, Image.FORMAT_RGBA8))
		return _empty
	var place: Array = _places[name]
	var file := _files[place[0]]
	file.seek(place[1])
	var image := Image.new()
	image.load_webp_from_buffer(file.get_buffer(place[2]))
	image.generate_mipmaps()
	_loaded[name] = ImageTexture.create_from_image(image)
	return _loaded[name]


## Golden sign for a command or a value.
static func sign_of(name: String) -> Texture2D:
	return picture(name)


static func emblem(civ: String) -> Texture2D:
	var path := "res://art/ui/frames/emblem_%s.png" % civ
	return load(path if ResourceLoader.exists(path) else "res://art/ui/frames/emblem_random.png")


static func resource(name: String) -> Texture2D:
	return load("res://art/ui/frames/res_%s.png" % name)


## Technologies are named after the picture in their data.
static func technology(icon: String) -> String:
	return "tech/" + icon.get_file().get_basename()


static func formation(name: String) -> String:
	return "formation_" + name.get_file()


## Material that puts the colour of a player into a portrait.
static func portrait_paint(colour: Color) -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = PORTRAIT
	paint.set_shader_parameter("player", colour)
	return paint


## Tag for a sign inside of rich text.
static func tag(name: String, size := 20) -> String:
	var texture := resource(name) if name in ["food", "wood", "stone", "metal", "population"] else picture(name)
	if texture.resource_path == "":
		texture.take_over_path("res://signs/%s" % name)
	return "[img=%dx%d,center,center]%s[/img]" % [size, size, texture.resource_path]
