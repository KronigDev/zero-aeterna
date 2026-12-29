class_name TipCard
extends VBoxContainer
## A tip with a picture, while a match loads or in the menu.

const FOLDER := "res://art/ui/tips/"

static var _tips: Array = []
static var _next := -1

var _picture := TextureRect.new()
var _frame := PanelContainer.new()
var _title := Look.title("", 24)
var _text := Look.rich("", 18)
var _place := Look.label("", 15, Look.DIM)
var _at := 0


func _init(with_buttons := false) -> void:
	if _tips.is_empty():
		_tips = JSON.parse_string(FileAccess.get_file_as_string("res://texts/tips.json"))
		# Whoever starts sees the simple ones first, afterwards they come in any order.
		_next = randi() % _tips.size()
	add_theme_constant_override("separation", 10)
	_frame.add_theme_stylebox_override("panel", Look.frame("slot", 12, 7.0))
	_picture.custom_minimum_size = Vector2(800, 400)
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_frame.add_child(_picture)
	add_child(_frame)
	_text.custom_minimum_size = Vector2(800, 132)
	_text.fit_content = false
	if with_buttons:
		var back := Slot.new(40)
		back.show_sign("play")
		back.mirrored = true
		back.pressed.connect(turn.bind(-1))
		var onward := Slot.new(40)
		onward.show_sign("play")
		onward.pressed.connect(turn.bind(1))
		_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_place.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		add_child(Look.row([_title, _place, back, onward], 8))
	else:
		add_child(_title)
	add_child(_text)
	_at = _next
	turn(0)


func turn(by: int) -> void:
	_at = posmod(_at + by, _tips.size())
	_next = (_at + 1) % _tips.size()
	var tip: Dictionary = _tips[_at]
	var words: Dictionary = tip.de if Texts.german() else tip.en
	_title.text = words.title
	var lines: PackedStringArray = []
	for line: String in words.text:
		lines.append("[color=#%s]◆[/color] %s" % [Look.BRONZE.to_html(false), line])
	_text.text = "\n".join(lines)
	_place.text = "%d / %d" % [_at + 1, _tips.size()]
	var pictures: Array = (tip.image as Array).filter(func(file: String) -> bool: return ResourceLoader.exists(FOLDER + file.get_basename() + ".webp"))
	_frame.visible = not pictures.is_empty()
	if not pictures.is_empty():
		_picture.texture = load(FOLDER + (pictures.pick_random() as String).get_basename() + ".webp")
