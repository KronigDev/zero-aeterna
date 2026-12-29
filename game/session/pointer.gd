class_name Pointer
extends RefCounted
## Where the mouse is, as the last event told, and what it looks like. Unlike the real mouse it also follows events from tests.

const PICTURES := preload("res://art/ui/pointers.png")
## The pictures from left to right, see tools/icons/pointers.py.
const NAMES: PackedStringArray = ["", "attack", "attack_move", "capture", "build", "garrison", "occupy", "guard", "remove_guard", "patrol", "call_to_arms", "heal", "collect", "trade",
	"target", "unset_rally", "flare", "tree", "rock", "ore", "fruit", "grain", "fish", "meat", "ruins", "food", "wood", "stone", "metal", "no",
	"garrison_disabled", "occupy_disabled", "guard_disabled", "heal_disabled", "build_disabled", "trade_disabled", "attack_disabled", "capture_disabled"]
const SIDE := 46.0                      ## Of a picture, on a screen that is 1080 points high.
const TIP := Vector2(8, 6) / 128.0      ## The point of the arrow in the picture.

static var at := Vector2.ZERO
## The sign that is shown at the moment.
static var sign := "-"

static var _made := {}
static var _side := 0


## Listen to everything that arrives in a window.
static func follow(window: Window) -> void:
	window.window_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouse:
			at = window.get_final_transform().affine_inverse() * (event as InputEventMouse).position)


## Keep the size in step with the interface.
static func fit(window: Window) -> void:
	var side := clampi(roundi(SIDE * window.content_scale_factor), 32, 128)
	if side != _side:
		_side = side
		_made.clear()
		var now := sign if sign != "-" else ""
		sign = "-"
		show(now)


## Show beside the arrow what a click would do; without a name only the arrow.
static func show(name: String) -> void:
	if name == sign or DisplayServer.get_name() == "headless":
		return
	sign = name
	if not _made.has(name):
		var number := maxi(NAMES.find(name), 0)
		var picture := PICTURES.get_image().get_region(Rect2i(number * 128, 0, 128, 128))
		picture.resize(_side, _side, Image.INTERPOLATE_LANCZOS)
		_made[name] = ImageTexture.create_from_image(picture)
	for shape: Input.CursorShape in [Input.CURSOR_ARROW, Input.CURSOR_POINTING_HAND]:
		Input.set_custom_mouse_cursor(_made[name], shape, TIP * _side)


static func forget() -> void:
	_made.clear()
