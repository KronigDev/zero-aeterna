class_name Hotkeys
extends RefCounted
## Keys and mouse buttons of all actions, with the defaults of the original game. Letters mean places on the keyboard,
## not what is printed there, so that the rows for training and moving work with every layout.

## What windows want for themselves stands before the actions of the match that have the same key.
const DEFAULTS := {
	"cancel": ["Escape"], "confirm": ["Enter", "Kp Enter"], "tab.next": ["Tab", "Alt+S"], "tab.previous": ["Shift+Tab", "Alt+W"], "item.next": ["Right"], "item.previous": ["Left"],
	"saves.delete": ["Delete", "Backspace"], "saves.no_confirmation": ["Shift"], "browse_maps": ["M"],
	"pause": ["Pause", "Shift+Space"], "screenshot": ["F2"], "big_screenshot": ["Shift+F2"], "fullscreen": ["Alt+Enter"], "grab_mouse": ["F3"], "exit": [],
	"summary": ["Ctrl+Tab"], "structree": ["Alt+Shift+T"], "civinfo": ["Alt+Shift+H"], "fps": ["Alt+F"], "clock": ["Alt+T"], "match_time": ["F12"], "ceasefire": [],
	"chat": ["Enter", "Kp Enter"], "team_chat": ["T"], "private_chat": ["L"], "lobby": ["Alt+L"], "quicksave": ["Shift+F5"], "quickload": ["Shift+F8"],
	"camera.left": ["A", "Left"], "camera.right": ["D", "Right"], "camera.up": ["W", "Up"], "camera.down": ["S", "Down"],
	"camera.turn_left": ["E", "Ctrl+D", "Ctrl+Right"], "camera.turn_right": ["Q", "Ctrl+A", "Ctrl+Left"], "camera.tilt_up": ["Ctrl+W", "Ctrl+Up"], "camera.tilt_down": ["Ctrl+S", "Ctrl+Down"],
	"camera.zoom_in": ["Equal", "Kp Add"], "camera.zoom_out": ["Minus", "Kp Subtract"], "camera.wheel_in": ["WheelUp"], "camera.wheel_out": ["WheelDown"],
	"camera.wheel_turn_left": ["Shift+WheelDown", "MouseX2"], "camera.wheel_turn_right": ["Shift+WheelUp", "MouseX1"], "camera.drag": ["MouseMiddle"],
	"camera.scroll_faster": ["Ctrl+Shift+S"], "camera.scroll_slower": ["Ctrl+Alt+S"], "camera.turn_faster": ["Ctrl+Shift+R"], "camera.turn_slower": ["Ctrl+Alt+R"],
	"camera.zoom_faster": ["Ctrl+Shift+Z"], "camera.zoom_slower": ["Ctrl+Alt+Z"],
	"camera.reset": ["R"], "camera.follow": [], "camera.rally": [], "camera.attack": ["Space"], "camera.birdseye": ["Shift+Tab"],
	"camera.jump.1": ["F5"], "camera.jump.2": ["F6"], "camera.jump.3": ["F7"], "camera.jump.4": ["F8"],
	"camera.jump.set.1": ["Ctrl+F5"], "camera.jump.set.2": ["Ctrl+F6"], "camera.jump.set.3": ["Ctrl+F7"], "camera.jump.set.4": ["Ctrl+F8"],
	"selection.cancel": ["Escape"], "selection.add": ["Shift"], "selection.military": ["Alt"], "selection.civil": ["Alt+Y"], "selection.idle": ["I"], "selection.wounded": ["O"],
	"selection.remove": ["Ctrl"], "selection.idle_builder": ["Semicolon"], "selection.idle_worker": ["Period", "Kp Period"], "selection.idle_warrior": ["Slash", "Kp Divide"],
	"selection.idle_unit": ["BackSlash"], "selection.offscreen": ["Alt"], "selection.single": [],
	"kill": ["Delete", "Backspace"], "stop": ["H"], "back_to_work": ["Y"], "unload": ["U"], "unload_turrets": ["U"], "leave_turret": ["U"], "move": [], "capture": ["C"], "attack": ["F"],
	"attack_move": ["Ctrl"], "attack_move_units": ["Ctrl+Q"], "garrison": ["Ctrl"], "occupy": ["Ctrl"], "auto_rally": ["Ctrl"], "guard": ["G"],
	"patrol": ["P"], "repair": ["J"], "queue": ["Shift"], "front": [], "order_one": ["Alt"], "batch": ["Shift"], "no_confirmation": ["Shift"],
	"mass_barter": ["Shift"], "mass_tribute": ["Shift"], "whole_trade": ["Shift"],
	"deselect_group": ["Ctrl"], "unload_kind": ["Shift"], "turn.right": ["BracketRight"], "turn.left": ["BracketLeft"], "snap": ["Ctrl"],
	"formation.toggle": [], "flare": ["K"], "flare.start": [], "call_to_arms": [], "focus_fire": ["F"], "bars": [], "silhouettes": ["Alt+Shift+S"], "developer": ["Alt+D"],
	"warp.forward": ["Ctrl+Space"], "warp.back": ["Shift+Backspace"], "guarding": ["PageDown"],
	"guarded": ["PageUp"], "diplomacy_colours": ["Alt+X"], "range.attack": ["Alt+C"], "range.aura": ["Alt+V"], "range.heal": ["Alt+B"],
	"hud": ["Alt+G"], "menu": ["F10"], "diplomacy": ["Ctrl+H"], "barter": ["Ctrl+B"], "match_settings": ["Ctrl+O"], "tutorial": ["Ctrl+P"],
	"train.1": ["Z"], "train.2": ["X"], "train.3": ["C"], "train.4": ["V"], "train.5": ["B"], "train.6": ["N"], "train.7": ["M"], "train.8": ["Comma"],
	"auto_queue": [], "auto_queue.on": [], "auto_queue.off": [], "select_all_military": [], "select_buildings": [], "explore": [], "overview": ["Alt+P"], "map.enlarge": ["Alt+M"], "player_table": [],
	"text.copy": ["Ctrl+C"], "text.paste": ["Ctrl+V"], "text.cut": ["Ctrl+X"], "text.delete_left": ["Ctrl+Backspace"], "text.delete_right": ["Ctrl+Delete"], "text.word_left": ["Ctrl+Left"], "text.word_right": ["Ctrl+Right"],
}
const MODIFIERS := {"Shift": KEY_SHIFT, "Ctrl": KEY_CTRL, "Alt": KEY_ALT}
## The buttons of the mouse can be used like keys. Their numbers are negative among the codes of keys.
const MOUSE := {
	"MouseLeft": MOUSE_BUTTON_LEFT, "MouseRight": MOUSE_BUTTON_RIGHT, "MouseMiddle": MOUSE_BUTTON_MIDDLE, "WheelUp": MOUSE_BUTTON_WHEEL_UP, "WheelDown": MOUSE_BUTTON_WHEEL_DOWN,
	"MouseX1": MOUSE_BUTTON_XBUTTON1, "MouseX2": MOUSE_BUTTON_XBUTTON2,
}
## What the engine does itself in text fields.
const IN_TEXTS := {
	"text.copy": "ui_copy", "text.paste": "ui_paste", "text.cut": "ui_cut", "text.delete_left": "ui_text_backspace_word", "text.delete_right": "ui_text_delete_word",
	"text.word_left": "ui_text_caret_word_left", "text.word_right": "ui_text_caret_word_right",
}
## So many combinations can one action have.
const MOST := 4

static var combinations := {}
## True while the player writes something.
static var typing: bool:
	get:
		var focus := (Engine.get_main_loop() as SceneTree).root.gui_get_focus_owner()
		return focus is LineEdit or focus is TextEdit
## For each action its combinations as codes: the last key and those that have to be held with it.
static var _codes := {}
## For each last key the actions that it can start, with what has to be held.
static var _by_key := {}


static func _static_init() -> void:
	_fill()


static func reset() -> void:
	Settings.put("hotkeys", {})
	_fill()


static func _fill() -> void:
	combinations = _defaults()
	var changed := Settings.table("hotkeys")
	for action: String in changed:
		if combinations.has(action):
			combinations[action] = changed[action] if changed[action] is Array else [str(changed[action])]
	_index()


static func _defaults() -> Dictionary:
	var all := {}
	for n in 10:
		var key := str((n + 1) % 10)
		all["group.select.%d" % n] = [key, "Kp " + key]
		all["group.add.%d" % n] = ["Shift+" + key, "Shift+Kp " + key]
		all["group.save.%d" % n] = ["Ctrl+" + key, "Ctrl+Kp " + key]
	all.merge(DEFAULTS.duplicate(true))
	var quick := Quick.actions()
	for group: String in quick:
		for action: String in quick[group]:
			all[action] = []
	return all


static func _index() -> void:
	_codes.clear()
	_by_key.clear()
	for action: String in combinations:
		_codes[action] = []
		for text: String in combinations[action]:
			var codes := Array(text.split("+")).map(_code_of)
			var key: int = codes.pop_back()
			_codes[action].append([key, codes])
			_by_key.get_or_add(key, []).append([action, codes])
	for action: String in IN_TEXTS:
		InputMap.action_erase_events(IN_TEXTS[action])
		for entry: Array in _codes[action]:
			if entry[0] > 0:
				InputMap.action_add_event(IN_TEXTS[action], _event_of(entry))


static func _code_of(name: String) -> int:
	return -int(MOUSE[name]) if MOUSE.has(name) else int(MODIFIERS.get(name, OS.find_keycode_from_string(name)))


static func _event_of(entry: Array) -> InputEventKey:
	var event := InputEventKey.new()
	if entry[0] >= KEY_SPECIAL:
		event.keycode = entry[0]
	else:
		event.physical_keycode = entry[0]
	event.shift_pressed = KEY_SHIFT in entry[1]
	event.ctrl_pressed = KEY_CTRL in entry[1]
	event.alt_pressed = KEY_ALT in entry[1]
	return event


static func change(action: String, keys: Array) -> void:
	combinations[action] = keys
	var changed := Settings.table("hotkeys")
	if keys == default_of(action):
		changed.erase(action)
	else:
		changed[action] = keys
	Settings.put("hotkeys", changed)
	_index()


static func default_of(action: String) -> Array:
	return _defaults().get(action, [])


## Actions that a key or a button of the mouse starts. Combinations with more keys hide shorter ones with the same key.
static func actions(event: InputEvent) -> PackedStringArray:
	var found: PackedStringArray = []
	var most := 0
	for entry: Array in _by_key.get(_code(event), []):
		var count: int = entry[1].size()
		if count < most or not entry[1].all(_held):
			continue
		if count > most:
			found.clear()
			most = count
		found.append(entry[0])
	return found


static func _code(event: InputEvent) -> int:
	if event is InputEventMouseButton:
		# Tilting the wheel to the side counts as the buttons for back and forward.
		return -int({MOUSE_BUTTON_WHEEL_LEFT: MOUSE_BUTTON_XBUTTON1, MOUSE_BUTTON_WHEEL_RIGHT: MOUSE_BUTTON_XBUTTON2}.get(event.button_index, event.button_index))
	if not event is InputEventKey:
		return 0
	var named: int = event.keycode & KEY_CODE_MASK
	return named if named >= KEY_SPECIAL else event.physical_keycode


static func _held(code: int) -> bool:
	if code < 0:
		return Input.is_mouse_button_pressed(-code as MouseButton)
	return Input.is_key_pressed(code as Key) if code >= KEY_SPECIAL else Input.is_physical_key_pressed(code as Key)


## Whether an action's keys are held down. The wheel of the mouse cannot be held.
static func pressed(action: String) -> bool:
	return not typing and held(action)


## The same while somebody writes, for buttons of the mouse that were pressed before.
static func held(action: String) -> bool:
	for entry: Array in _codes.get(action, []):
		if _held(entry[0]) and entry[1].all(_held):
			var count: int = entry[1].size()
			if not _by_key[entry[0]].any(func(other: Array) -> bool: return other[1].size() > count and other[1].all(_held)):
				return true
	return false


## The first combination in the words of the keyboard in use.
static func label(action: String) -> String:
	var all: Array = combinations.get(action, [])
	return words(all[0]) if not all.is_empty() else ""


static func words(text: String) -> String:
	var parts: PackedStringArray = []
	for name: String in text.split("+"):
		var key := OS.find_keycode_from_string(name)
		if key > KEY_SPACE and key < KEY_SPECIAL:
			var printed := DisplayServer.keyboard_get_label_from_physical(key)
			name = String.chr(printed) if printed > KEY_SPACE and printed < KEY_SPECIAL else OS.get_keycode_string(printed)
		var word := str(TranslationServer.translate("key." + name))
		parts.append(word if word != "key." + name else name.replace("Kp ", "Num "))
	return "+".join(parts)


## All combinations of an action, separated by commas.
static func labels(action: String) -> String:
	return ", ".join(combinations.get(action, []).map(words))


## What is held down right now, as it is stored.
static func combination(event: InputEvent) -> String:
	var key := _code(event)
	var parts: PackedStringArray = []
	for name: String in MODIFIERS:
		if Input.is_key_pressed(MODIFIERS[name]) and MODIFIERS[name] != key:
			parts.append(name)
	parts.append(str(MOUSE.find_key(-key)) if key < 0 else OS.get_keycode_string(key as Key))
	return "+".join(parts)


## Other actions with the same combination.
static func users(text: String, except: String) -> PackedStringArray:
	var found: PackedStringArray = []
	for action: String in combinations:
		if action != except and text in combinations[action]:
			found.append(action)
	return found
