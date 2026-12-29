class_name Texts
extends RefCounted
## Loads all texts in German and English. Texts of the game data are looked up by their English words,
## texts of the interface by short names.

const INTERFACE := "res://texts/interface.json"
const DATA := "res://texts/data_de.json"

static var _ready := false


static func load_all() -> void:
	if _ready:
		return
	_ready = true
	var german := Translation.new()
	german.locale = "de"
	var english := Translation.new()
	english.locale = "en"
	var both: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(INTERFACE))
	for key: String in both:
		english.add_message(key, both[key][0])
		german.add_message(key, both[key][1])
	for path: String in [DATA, "res://texts/options_de.json"]:
		if not FileAccess.file_exists(path):
			continue
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		if data is Dictionary:
			for text: String in data:
				german.add_message(text, data[text])
	var tutorials: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://texts/tutorials.json"))
	for course: String in tutorials:
		for text: String in tutorials[course]:
			german.add_message(text, tutorials[course][text])
	english.add_message("Welcome to the 0\u00a0A.D. tutorial.", "Welcome to the Zero Aeterna tutorial.")
	TranslationServer.add_translation(german)
	TranslationServer.add_translation(english)
	use_language(Settings.value("language"))


static func use_language(wanted: String) -> void:
	if wanted == "":
		wanted = "de" if OS.get_locale_language() == "de" else "en"
	TranslationServer.set_locale(wanted)


static func german() -> bool:
	return TranslationServer.get_locale().begins_with("de")


## Text of the interface or the game data in the language of the player.
static func of(text: String) -> String:
	return TranslationServer.translate(text) if text != "" else ""


## The original writes places for values as %(name)s.
static func fill(text: String, values: Dictionary) -> String:
	for name: String in values:
		text = text.replace("%%(%s)s" % name, str(values[name]))
	return text


static func clock(seconds: float) -> String:
	var whole := maxi(int(seconds), 0)
	return "%d:%02d:%02d" % [whole / 3600, whole / 60 % 60, whole % 60] if whole >= 3600 else "%d:%02d" % [whole / 60, whole % 60]


## A number without needless decimals, with the decimal sign of the language.
static func number(value: float, decimals := 1) -> String:
	var text := String.num(value, decimals)
	return text.replace(".", ",") if german() else text
