class_name ProfilePage
extends Page
## What the lobby knows about somebody: rating, rank and the latest rated matches.

var _online: Online
var _name := ""
var _content := VBoxContainer.new()


## Without a name one can write whom to look for.
func _init(for_windows: Windows, online: Online, name := "") -> void:
	super(for_windows, Texts.of("lobby.profile"), Vector2(860, 0))
	_online = online
	_name = name
	var line := LineEdit.new()
	line.text = name
	line.max_length = 20
	line.placeholder_text = Texts.of("lobby.profile.whose")
	line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var look := func(_text := "") -> void: _ask(line.text.strip_edges())
	line.text_submitted.connect(look)
	Completion.attach(line, func() -> Array: return online.people.values().map(func(p: Dictionary) -> String: return p.name))
	body.add_child(Look.row([line, Look.button(Texts.of("lobby.profile.look"), look, "eye")], 10))
	_content.add_theme_constant_override("separation", 10)
	_content.custom_minimum_size.y = 420
	body.add_child(_content)
	online.told.connect(_on_told)
	if name != "":
		_ask(name)
	else:
		Look.focus.call_deferred(line)


func _ask(name: String) -> void:
	if name != "":
		_name = name
		_online.say({"do": "profile", "name": name})


func _on_told(message: Dictionary) -> void:
	if message.is == "no" and message.to == "profile":
		Look.clear(_content)
		_content.add_child(Look.rich(Describe.bad(Texts.of("lobby.no." + message.why)), 17))
	elif message.is == "profile" and (message.name as String).to_lower() == _name.to_lower():
		_show(message)


func _show(p: Dictionary) -> void:
	Look.clear(_content)
	var name := Look.label(p.name, 28, LobbyWords.colour_of(p.name), Look.bold)
	name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content.add_child(Look.row([name, Look.label(role_of(p), 17, Look.MUTED)], 12))
	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 26)
	grid.add_theme_constant_override("v_separation", 6)
	for pair: Array in numbers(p) + [["lobby.since", LobbyWords.moment(int(p.since), true)], ["lobby.seen", LobbyWords.moment(int(p.seen), true)]]:
		var words := Look.label(Texts.of(pair[0]), 16, Look.MUTED)
		var value := Look.label(pair[1], 19, Look.CREAM, Look.bold)
		value.custom_minimum_size.x = 150
		grid.add_child(words)
		grid.add_child(value)
	_content.add_child(grid)
	_content.add_child(Look.title(Texts.of("lobby.profile.matches"), 20))
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 4)
	for m: Dictionary in p.matches:
		var won: bool = m.winner != null and (m.winner as String).to_lower() == (p.name as String).to_lower()
		var other: Variant = m.loser if won else m.winner
		var change := int(m.winner_change if won else m.loser_change)
		var map: String = Maps.name_of(m.map) if not Maps.facts(m.map).is_empty() else str(m.facts.get("map_title", ""))
		var result := Look.label(Texts.of("lobby.won" if won else "lobby.lost"), 17, Look.GOOD if won else Look.BAD, Look.bold)
		result.custom_minimum_size.x = 100
		var about := Look.label(Texts.of("lobby.against") % [other if other != null else Texts.of("lobby.deleted_person"), map, Texts.clock(m.seconds)], 16)
		about.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		about.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		var points := Look.label("%+d" % change, 17, Look.GOLD, Look.bold)
		list.add_child(Look.row([result, about, points, Look.label(LobbyWords.moment(int(m.at)), 15, Look.MUTED)], 12))
	if p.matches.is_empty():
		list.add_child(Look.label(Texts.of("lobby.profile.none"), 16, Look.MUTED))
	_content.add_child(Page.scroll(list, 230))


static func role_of(p: Dictionary) -> String:
	return Texts.of("lobby.role.muted" if p.get("muted", false) else "lobby.role.%d" % int(p.get("role", 0)))


## Rating, rank and so on as pairs of name and value.
static func numbers(p: Dictionary) -> Array:
	var played := int(p.played)
	var won := int(p.won)
	return [
		["lobby.rating", LobbyWords.rating(p.rating)], ["lobby.rank", LobbyWords.rating(p.rank)], ["lobby.highest", LobbyWords.rating(p.highest)], ["lobby.played", str(played)],
		["lobby.wins", str(won)], ["lobby.losses", str(played - won)], ["lobby.ratio", Texts.number(100.0 * won / played, 1) + " %" if played > 0 else "–"],
	]


## The hundred best players.
class BoardPage extends Page:
	var _online: Online
	var _tree := Tree.new()
	var _none := Look.label(Texts.of("lobby.board.none"), 17, Look.MUTED)

	func _init(for_windows: Windows, online: Online) -> void:
		super(for_windows, Texts.of("lobby.board"), Vector2(860, 0))
		_online = online
		_tree.columns = 6
		_tree.column_titles_visible = true
		_tree.hide_root = true
		_tree.select_mode = Tree.SELECT_ROW
		_tree.custom_minimum_size.y = 560
		for i in 6:
			_tree.set_column_title(i, Texts.of(["lobby.rank", "lobby.name", "lobby.rating", "lobby.highest", "lobby.wins", "lobby.losses"][i]))
			_tree.set_column_title_alignment(i, HORIZONTAL_ALIGNMENT_LEFT)
			_tree.set_column_expand_ratio(i, [1, 4, 2, 2, 2, 2][i])
		_tree.item_activated.connect(func() -> void: windows.cover(ProfilePage.new(windows, online, _tree.get_selected().get_metadata(0))))
		body.add_child(_tree)
		_none.visible = false
		_none.position = Vector2(16, 48)
		_tree.add_child(_none)
		body.add_child(Look.row([Look.space(), Look.button(Texts.of("lobby.board.again"), func() -> void: online.say({"do": "board"}), "replay")]))
		online.told.connect(func(message: Dictionary) -> void:
			if message.is == "board":
				_show(message.list))
		online.say({"do": "board"})

	func _show(list: Array) -> void:
		_tree.clear()
		var root := _tree.create_item()
		for p: Dictionary in list:
			var item := _tree.create_item(root)
			var cells := [str(int(p.rank)), p.name, str(int(p.rating)), str(int(p.highest)), str(int(p.won)), str(int(p.played) - int(p.won))]
			for i in cells.size():
				item.set_text(i, cells[i])
			item.set_metadata(0, p.name)
			item.set_custom_color(1, Look.GOLD if _online.is_me(p.name) else LobbyWords.colour_of(p.name))
		_none.visible = list.is_empty()
