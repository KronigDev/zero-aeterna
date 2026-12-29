class_name Tips
extends CanvasLayer
## Explanations next to whatever the mouse points at. There is one layer for the whole game.

const WIDE := 460.0
const DELAY := 0.12

static var shared: Tips
## What always has to stay visible, like the queue of a building while one adds to it.
static var uncovered: Array[Control] = []

var _panel := PanelContainer.new()
var _text := Look.rich("", 16)
var _owner: Control
var _words := Callable()
var _wait := 0.0
var _again := 0.0


func _init() -> void:
	shared = self
	name = "Tips"
	layer = 100


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_panel.theme = Look.theme()
	_panel.add_theme_stylebox_override("panel", Look.frame("panel_light", 14, 13.0))
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.visible = false
	_panel.add_child(_text)
	add_child(_panel)


## Explain a control. `words` is a text or a function that returns one.
static func attach(control: Control, words: Variant) -> void:
	control.mouse_filter = Control.MOUSE_FILTER_STOP if control.mouse_filter == Control.MOUSE_FILTER_IGNORE else control.mouse_filter
	var known := control.has_meta("tip")
	control.set_meta("tip", words)
	if known:
		return
	control.mouse_entered.connect(func() -> void:
		if shared:
			shared._open(control))
	control.mouse_exited.connect(func() -> void:
		if shared:
			shared._close(control))
	control.tree_exiting.connect(func() -> void:
		if shared:
			shared._close(control))


## A window opens: what lay under the mouse before does not count any more.
static func close() -> void:
	if shared and shared._owner:
		shared._close(shared._owner)


static func refresh() -> void:
	if shared:
		shared._again = 0.0


func _open(control: Control) -> void:
	_owner = control
	_wait = DELAY if not _panel.visible else 0.0
	_again = 0.0


func _close(control: Control) -> void:
	if _owner == control:
		_owner = null
		_panel.visible = false


func _process(delta: float) -> void:
	if _owner == null:
		return
	if not is_instance_valid(_owner) or not _owner.is_visible_in_tree():
		_owner = null
		_panel.visible = false
		return
	_wait -= delta
	_again -= delta
	if _wait > 0.0 or _again > 0.0:
		return
	_again = 0.25
	var words: Variant = _owner.get_meta("tip")
	var text: String = words.call() if words is Callable else words
	if text == "":
		_panel.visible = false
		return
	if _text.text != text or not _panel.visible:
		_text.text = text
		var plain := _text.get_parsed_text()
		var widest := 0.0
		for line in plain.split("\n"):
			widest = maxf(widest, Look.bold.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x + 60.0 * line.count("￼"))
		_text.custom_minimum_size.x = clampf(widest + 14.0, 60.0, WIDE)
		_panel.reset_size()
	_panel.visible = true
	_place()


func _place() -> void:
	var area := _owner.get_global_rect()
	var screen := _panel.get_viewport_rect().size
	var room := _panel.get_combined_minimum_size()
	_panel.size = room
	var at := Vector2(area.get_center().x - room.x / 2, area.position.y - room.y - 8)
	if at.y < 6:
		at.y = area.end.y + 8
	if at.y + room.y > screen.y - 6:                     # neither above nor below: beside it
		at.y = clampf(area.get_center().y - room.y / 2, 6, screen.y - room.y - 6)
		at.x = area.end.x + 8 if area.end.x + 8 + room.x < screen.x else area.position.x - room.x - 8
	at.x = clampf(at.x, 6, maxf(6, screen.x - room.x - 6))
	for control: Variant in uncovered:
		if not is_instance_valid(control) or not (control as Control).is_visible_in_tree() or (control as Control).is_ancestor_of(_owner):
			continue
		var other: Rect2 = (control as Control).get_global_rect()
		if not other.intersects(Rect2(at, room)) or other.size.y < 1.0:
			continue
		if other.position.y - room.y - 8 >= 6:
			at.y = other.position.y - room.y - 8
		elif other.end.x + 8 + room.x < screen.x:
			at.x = other.end.x + 8
	_panel.position = at.round()
