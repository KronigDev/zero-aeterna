class_name HotkeysPage
extends Page
## All keys in groups. A click on one opens the page where it can be changed.

const GROUPS := [
	["keys.camera", ["camera.left", "camera.right", "camera.up", "camera.down", "camera.drag", "camera.turn_left", "camera.turn_right", "camera.wheel_turn_left", "camera.wheel_turn_right", "camera.tilt_up", "camera.tilt_down", "camera.zoom_in", "camera.zoom_out", "camera.wheel_in", "camera.wheel_out", "camera.reset", "camera.birdseye", "camera.follow", "camera.rally", "camera.attack", "camera.scroll_faster", "camera.scroll_slower", "camera.turn_faster", "camera.turn_slower", "camera.zoom_faster", "camera.zoom_slower", "camera.jump.1", "camera.jump.2", "camera.jump.3", "camera.jump.4", "camera.jump.set.1", "camera.jump.set.2", "camera.jump.set.3", "camera.jump.set.4"]],
	["keys.general", ["cancel", "confirm", "pause", "tab.next", "tab.previous", "item.next", "item.previous", "screenshot", "big_screenshot", "fullscreen", "grab_mouse", "exit", "text.copy", "text.paste", "text.cut", "text.delete_left", "text.delete_right", "text.word_left", "text.word_right"]],
	["keys.setup", ["browse_maps"]],
	["keys.orders", ["kill", "no_confirmation", "stop", "back_to_work", "unload", "unload_kind", "unload_turrets", "leave_turret", "move", "attack", "attack_move", "attack_move_units", "capture", "garrison", "occupy", "guard", "patrol", "repair", "call_to_arms", "focus_fire", "queue", "front", "order_one", "formation.toggle", "auto_rally", "explore", "flare", "flare.start", "mass_barter", "mass_tribute", "whole_trade"]],
	["keys.production", ["train.1", "train.2", "train.3", "train.4", "train.5", "train.6", "train.7", "train.8", "batch", "auto_queue", "auto_queue.on", "auto_queue.off", "turn.left", "turn.right", "snap"]],
	["keys.interface", ["menu", "chat", "team_chat", "private_chat", "lobby", "diplomacy", "barter", "match_settings", "summary", "overview", "structree", "civinfo", "tutorial", "quicksave", "quickload", "saves.delete", "saves.no_confirmation", "hud", "map.enlarge", "player_table", "fps", "clock", "match_time", "ceasefire", "diplomacy_colours", "silhouettes", "bars", "guarding", "guarded", "range.attack", "range.aura", "range.heal", "developer", "warp.forward", "warp.back"]],
	["keys.selection", ["selection.cancel", "selection.add", "selection.remove", "selection.military", "selection.civil", "selection.idle", "selection.wounded", "selection.idle_worker", "selection.idle_builder", "selection.idle_warrior", "selection.idle_unit", "selection.offscreen", "selection.single", "deselect_group", "select_all_military", "select_buildings"]],
	["keys.groups", ["group.select.0", "group.select.1", "group.select.2", "group.select.3", "group.select.4", "group.select.5", "group.select.6", "group.select.7", "group.select.8", "group.select.9", "group.save.0", "group.save.1", "group.save.2", "group.save.3", "group.save.4", "group.save.5", "group.save.6", "group.save.7", "group.save.8", "group.save.9", "group.add.0", "group.add.1", "group.add.2", "group.add.3", "group.add.4", "group.add.5", "group.add.6", "group.add.7", "group.add.8", "group.add.9"]],
]
## Actions that are the same with different numbers share their words.
const NUMBERED: PackedStringArray = ["group.select.", "group.save.", "group.add.", "camera.jump.set.", "camera.jump.", "train."]

var _groups := GROUPS.duplicate()
var _which := OptionButton.new()
var _search := LineEdit.new()
var _list := Tree.new()


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("menu.hotkeys"), Vector2(900, 0))
	var quick := Quick.actions()
	for name: String in quick:
		_groups.append([name, quick[name]])
	_which.focus_mode = Control.FOCUS_NONE
	_which.custom_minimum_size.x = 260
	_which.add_item(Texts.of("keys.everything"))
	for group: Array in _groups:
		_which.add_item(Texts.of(group[0]))
	_which.item_selected.connect(func(_at: int) -> void: _write())
	_search.placeholder_text = Texts.of("keys.search")
	_search.clear_button_enabled = true
	_search.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_search.text_changed.connect(func(_text: String) -> void: _write())
	body.add_child(Look.row([_which, _search]))
	_list.columns = 2
	_list.hide_root = true
	_list.hide_folding = true
	_list.focus_mode = Control.FOCUS_NONE
	_list.auto_tooltip = false
	_list.add_theme_constant_override("v_separation", 7)
	_list.custom_minimum_size = Vector2(860, 560)
	_list.set_column_expand_ratio(0, 3)
	_list.set_column_expand_ratio(1, 2)
	_list.item_mouse_selected.connect(func(_at: Vector2, button: int) -> void:
		var action: String = _list.get_selected().get_metadata(0)
		if button == MOUSE_BUTTON_LEFT and action != "":
			windows.cover(KeyPage.new(windows, action)))
	body.add_child(_list)
	body.add_child(Look.row([Look.button(Texts.of("keys.reset"), func() -> void:
		windows.ask(Texts.of("keys.reset.ask"), func() -> void:
			Hotkeys.reset()
			_write()), "history"), Look.label(Texts.of("keys.tip"), 15, Look.MUTED)], 14))
	# Also when one comes back from changing a key.
	_list.tree_entered.connect(_write)


func _write() -> void:
	var seen := _list.get_scroll()
	_list.clear()
	var root := _list.create_item()
	for i in _groups.size():
		if _which.selected > 0 and _which.selected != i + 1:
			continue
		var head: TreeItem
		for action: String in _groups[i][1]:
			var name := name_of(action)
			var keys := Hotkeys.labels(action)
			if not _fits(name, keys):
				continue
			if head == null:
				head = _list.create_item(root)
				head.set_text(0, Texts.of(_groups[i][0]))
				head.set_custom_font(0, Look.bold)
				head.set_custom_color(0, Look.GOLD)
				head.set_metadata(0, "")
				for column in 2:
					head.set_selectable(column, false)
			var line := _list.create_item(head)
			line.set_text(0, name)
			line.set_text(1, keys if keys != "" else "–")
			line.set_metadata(0, action)
			line.set_tooltip_text(0, tip_of(action))
			if Hotkeys.combinations[action] != Hotkeys.default_of(action):
				line.set_custom_color(1, Look.GOLD)
	_list.set_deferred("scroll_vertical", seen.y)


func _fits(name: String, keys: String) -> bool:
	return _search.text == "" or name.containsn(_search.text) or keys.containsn(_search.text)


static func name_of(action: String) -> String:
	var words := Quick.words(action)
	return words if words != "" else _text_of(action, "")


## What an action does in a full sentence, if its name does not say everything already.
static func tip_of(action: String) -> String:
	var words := _text_of(action, ".tip")
	return words if not words.begins_with("keys.") else ""


static func _text_of(action: String, end: String) -> String:
	for start in NUMBERED:
		if action.begins_with(start):
			var number := action.trim_prefix(start).to_int()
			var words := Texts.of("keys." + start.trim_suffix(".") + end)
			return words.replace("%d", str((number + 1) % 10 if start.begins_with("group") else number))
	return Texts.of("keys." + action + end)
