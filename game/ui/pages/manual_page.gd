class_name ManualPage
extends Page
## The handbook: how everything works.

static var _found := RegEx.create_from_string("%hotkey:([a-zA-Z0-9_.]+)%")
## Names of keys in the original and here.
const KEYS := {
	"togglefullscreen": "fullscreen", "bigscreenshot": "big_screenshot", "fps.toggle": "fps", "timeelapsedcounter.toggle": "match_time", "privatechat": "private_chat", "teamchat": "team_chat", "exit": "menu",
	"camera.zoom.in": "camera.zoom_in", "camera.zoom.out": "camera.zoom_out", "camera.rotate.ccw": "camera.turn_left", "camera.rotate.cw": "camera.turn_right",
	"selection.idleworker": "selection.idle_worker", "selection.idlebuilder": "selection.idle_builder", "selection.idlewarrior": "selection.idle_warrior", "selection.idleunit": "selection.idle_unit", "selection.idleonly": "selection.idle",
	"selection.militaryonly": "selection.military", "selection.nonmilitaryonly": "selection.civil", "selection.woundedonly": "selection.wounded", "selection.singleselection": "selection.single", "selection.cancel": "cancel",
	"selection.group.select.1": "group.select.0", "selection.group.add.1": "group.add.0", "selection.group.save.1": "group.save.0",
	"session.attackmove": "attack_move", "session.attackmoveUnit": "attack_move_units", "session.backtowork": "back_to_work", "session.batchtrain": "batch", "session.devcommands.toggle": "developer", "session.diplomacycolors": "diplomacy_colours",
	"session.gui.barter.toggle": "barter", "session.gui.diplomacy.toggle": "diplomacy", "session.gui.matchsettings.toggle": "match_settings", "session.gui.menu.toggle": "menu", "session.gui.toggle": "hud", "session.gui.tutorial.toggle": "tutorial",
	"session.highlightguarded": "guarded", "session.highlightguarding": "guarding", "session.noconfirmation": "no_confirmation", "session.orderone": "order_one", "session.pushorderfront": "front", "session.rotate.ccw": "turn.left", "session.rotate.cw": "turn.right",
	"session.showstatusbars": "bars", "session.snaptoedges": "snap", "session.toggleattackrange": "range.attack", "session.toggleaurasrange": "range.aura", "session.togglehealrange": "range.heal",
	"session.queueunit.1": "train.1", "session.queueunit.2": "train.2", "session.queueunit.3": "train.3", "session.queueunit.4": "train.4", "session.queueunit.5": "train.5", "session.queueunit.6": "train.6", "session.queueunit.7": "train.7", "session.queueunit.8": "train.8",
}


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("menu.manual"), Vector2(980, 0))
	var sections: Array = JSON.parse_string(FileAccess.get_file_as_string("res://texts/manual.json")).get("de" if Texts.german() else "en", [])
	var words := Look.rich("", 17)
	words.add_theme_font_override("normal_font", Look.prose)
	var scroller := Page.scroll(words, 620)
	var list := VBoxContainer.new()
	list.custom_minimum_size.x = 230
	for section: Dictionary in sections:
		var button := Look.button(section.title, func() -> void:
			words.text = _write(section)
			scroller.scroll_vertical = 0)
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		list.add_child(button)
	body.add_child(Look.row([list, scroller], 20))
	if not sections.is_empty():
		words.text = _write(sections[0])


func _write(section: Dictionary) -> String:
	var text := "[font_size=26]%s[/font_size]\n\n" % Describe._tint(section.title, Look.GOLD)
	for block: Dictionary in section.blocks:
		match block.type:
			"heading":
				text += "\n[font_size=20][b]%s[/b][/font_size]\n" % Describe._tint(block.text, Look.GOLD)
			"text":
				text += block.text + "\n\n"
			"list":
				for item: String in block.items:
					text += "  •  %s\n" % item
				text += "\n"
			"terms":
				for item: Dictionary in block.items:
					text += "[b]%s[/b]\n%s\n\n" % [Describe._tint(item.term, Look.GOLD), item.text]
			"keys":
				for item: Dictionary in block.items:
					text += "[b]%s[/b]  %s\n" % [Describe._tint(item.keys, Look.WARN), item.text]
				text += "\n"
	return with_keys(text)


## Replace names of actions by the keys in use.
static func with_keys(text: String) -> String:
	for found in _found.search_all(text):
		var name := found.get_string(1)
		var label := Hotkeys.labels(KEYS.get(name, name.trim_prefix("session.")))
		text = text.replace(found.get_string(0), label if label != "" else "–")
	return text
