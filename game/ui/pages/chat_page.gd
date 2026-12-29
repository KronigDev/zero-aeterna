class_name ChatPage
extends Page
## Talk to others; the history of all messages is above the input.

const FILTERS: PackedStringArray = ["all", "chat", "players", "allies", "enemies", "observers", "private", "news", "network"]

var _input := LineEdit.new()
var _to := OptionButton.new()
var _history := Look.rich("", 16)
var _filter := OptionButton.new()
var _scroll: ScrollContainer
## What was typed before Tab completed it, and the name that was put in.
var _typed := ""
var _completed := ""


func _init(for_windows: Windows, name: String) -> void:
	super(for_windows, Texts.of("chat.title"), Vector2(780, 0))
	_filter.focus_mode = Control.FOCUS_NONE
	for entry in FILTERS:
		if entry != "network" or session.online:
			_filter.add_item(Texts.of("chat." + entry))
	_filter.item_selected.connect(func(_at: int) -> void: _write())
	_filter.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	body.add_child(_filter)
	_scroll = Page.scroll(_history, 340)
	body.add_child(_scroll)
	_to.focus_mode = Control.FOCUS_NONE
	_to.add_item(Texts.of("chat.to.all"), 0)
	if not session.watching:
		_to.add_item(Texts.of("chat.to.allies"), 100)
		_to.add_item(Texts.of("chat.to.enemies"), 101)
	_to.add_item(Texts.of("chat.to.observers"), 102)
	for number: int in range(1, session.game.player_count()):
		if number != session.mine:
			_to.add_item(Texts.of(session.game.player(number).name), number)
	if name == "team_chat":
		_to.select(1)
	elif name == "private_chat":
		var partner := _to.get_item_index(hud.log.last_partner)
		if partner >= 0:
			_to.select(partner)
	_input.placeholder_text = Texts.of("chat.write")
	_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_input.max_length = 240
	_input.text_submitted.connect(_send)
	_input.gui_input.connect(_on_typing)
	body.add_child(Look.row([_to, _input, Look.button(Texts.of("chat.send"), func() -> void: _send(_input.text))]))
	_write()


func _ready() -> void:
	_input.grab_focus.call_deferred()
	hud.log.added.connect(_on_added)


## Tab completes the name of a player, and once more takes the next one that fits.
func _on_typing(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and event.keycode == KEY_TAB):
		return
	_input.accept_event()
	if _completed == "" or not _input.text.ends_with(_completed):
		_typed = _input.text
		_completed = ""
	var word := _typed.get_slice(" ", _typed.get_slice_count(" ") - 1)
	var fitting: PackedStringArray = []
	for name in ChatCommands.names(session):
		if word != "" and name.to_lower().begins_with(word.to_lower()):
			fitting.append(name)
	if fitting.is_empty():
		return
	_completed = fitting[(fitting.find(_completed) + 1) % fitting.size()]
	_input.text = _typed.left(_typed.length() - word.length()) + _completed
	_input.caret_column = _input.text.length()


func _on_added(_entry: Dictionary) -> void:
	_write()


func _passes(entry: Dictionary) -> bool:
	var chat: bool = entry.sort == "chat"
	match FILTERS[_filter.selected]:
		"chat":
			return chat
		"players":
			return chat and entry.player > 0
		"allies":
			return chat and entry.to == 100
		"enemies":
			return chat and entry.to == 101
		"observers":
			return chat and entry.to == 102
		"private":
			return chat and entry.to > 0 and entry.to < 100
		"news":
			return not chat and entry.sort != "network"
		"network":
			return entry.sort == "network"
	return true


func _write() -> void:
	var lines: PackedStringArray = []
	for entry in hud.log.history:
		if _passes(entry):
			lines.append("%s %s" % [Describe.faint("[lb]%s[rb]" % entry.clock), entry.text] if Settings.on("chat_times") else entry.text)
	_history.text = "\n".join(lines)
	await get_tree().process_frame if is_inside_tree() else null
	_scroll.scroll_vertical = 1 << 24


func _send(text: String) -> void:
	text = text.strip_edges()
	if text != "":
		session.say(text, _to.get_selected_id())
	windows.close()
