class_name LobbyPage
extends Page
## The lobby: on the left who is there, in the middle the matches and the chat, on the right the chosen match.
## During a match or while one is prepared it is only for looking and talking.

const REFRESH := 0.2
const SIZES: Array[int] = [128, 192, 256, 320, 384, 448, 512]
const RATINGS: Array[int] = [1500, 1400, 1300, 1200, 1100, 1000]
const STATE_ORDER := {"online": 0, "playing": 1, "away": 2}
const HELP: PackedStringArray = ["away", "back", "me", "msg", "invite", "ignore", "clear", "help"]
const HELP_MODERATOR: PackedStringArray = ["mute", "unmute", "kick", "ban", "unban"]

static var here: LobbyPage

var dialog := false

var _online: Online
var _search := LineEdit.new()
var _people := Tree.new()
var _games := Tree.new()
var _chat := RichTextLabel.new()
var _write := LineEdit.new()
var _profile := VBoxContainer.new()
var _details := VBoxContainer.new()
var _status := Look.rich("", 16)
var _join: Button
var _buddy: Button
var _talk: Button
var _more: Button
var _menu: PersonMenu
var _filters := {}
var _only_open := CheckBox.new()
var _moderation: Button
var _host: Button
var _host_saved: Button

var _person := ""
var _match := 0
var _people_by := "state"
var _people_up := true
var _games_by := "state"
var _games_up := true
var _dirty := {"people": true, "games": true, "details": true, "status": true}
var _to_show: Array[String] = []
var _shown_details := 0
var _no_games := Look.label("", 17, Look.MUTED)
var _wait := 0.0
var _busy := false
var _facts := {}                                 # name in small letters -> profile
var _shown_lines := 0


func _init(for_windows: Windows, online: Online) -> void:
	super(for_windows, Texts.of("lobby.title"))
	_online = online
	dialog = Main.app.net.role != Net.Role.NONE or Main.app.session != null
	fill()
	_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_status.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	heading.size_flags_horizontal = Control.SIZE_FILL
	heading.get_parent().add_child(_status)
	heading.get_parent().move_child(_status, 1)
	for old: Dictionary in close_button.pressed.get_connections():
		close_button.pressed.disconnect(old.callable)
	close_button.pressed.connect(_leave)
	var columns := Look.row([_left_side(), _middle(), _right_side()], 18)
	columns.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(columns)
	body.add_child(_bottom())
	_menu = PersonMenu.new(windows, online)
	add_child(_menu)
	online.changed.connect(_on_changed)
	online.told.connect(_on_told)
	_show_all_lines()
	_sync_me()


func _enter_tree() -> void:
	here = self
	_dirty = {"people": true, "games": true, "details": true, "status": true}
	if is_node_ready():
		_show_all_lines()


func _ready() -> void:
	Look.focus.call_deferred(_write)


func _exit_tree() -> void:
	if here == self:
		here = null


func on_key(name: String) -> bool:
	if name == "cancel":
		if _write.has_focus() and _write.text != "":
			_write.clear()
		else:
			_leave()
		return true
	return false


func _leave() -> void:
	if not dialog:
		_online.close()
	windows.close()


# Building


func _left_side() -> Control:
	_search.placeholder_text = Texts.of("lobby.search")
	_search.clear_button_enabled = true
	_search.text_changed.connect(func(_text: String) -> void: _dirty.people = true)
	Completion.attach(_search, _names)
	_make_tree(_people, [["state", "", 0], ["name", "lobby.name", 5], ["rating", "lobby.rating", 2]], func(name: String) -> void:
		_people_up = not _people_up if _people_by == name else name != "rating"
		_people_by = name
		_dirty.people = true)
	_people.item_selected.connect(func() -> void:
		if not _busy:
			_choose_person(_people.get_selected().get_metadata(0)))
	_people.item_activated.connect(func() -> void: _toggle_buddy())
	_people.item_mouse_selected.connect(func(_at: Vector2, button: int) -> void:
		if button == MOUSE_BUTTON_RIGHT:
			_menu.show_for(_person, _whisper_to))
	_people.allow_rmb_select = true
	_profile.add_theme_constant_override("separation", 3)
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.28), 4, Color(Look.BRONZE, 0.35), 8))
	frame.custom_minimum_size.y = 212
	frame.add_child(_profile)
	_buddy = Look.button("", _toggle_buddy)
	_buddy.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_buddy.clip_text = true
	_talk = Look.button("", func() -> void: _whisper_to(_person), "chat")
	Tips.attach(_talk, Texts.of("lobby.menu.whisper"))
	_more = Look.button("…", func() -> void: _menu.show_for(_person, _whisper_to))
	Tips.attach(_more, Texts.of("lobby.menu.more"))
	var side := Look.column([_search, _people, frame, Look.row([_buddy, _talk, _more], 6)], 8)
	side.custom_minimum_size.x = 330
	return side


func _middle() -> Control:
	var filters := Look.row([], 8)
	for entry: Array in [["kind", ["random", "skirmish", "scenario"], func(k: String) -> String: return Texts.of("setup.kind." + k)], ["size", SIZES, func(n: int) -> String: return Texts.of("setup.size." + MatchSetup.SIZES[n])], ["players", range(1, 9), func(n: int) -> String: return Texts.of("lobby.filter.players_n") % n], ["rating", RATINGS, func(n: int) -> String: return Texts.of("lobby.filter.over") % n]]:
		var box := OptionButton.new()
		box.focus_mode = Control.FOCUS_NONE
		box.fit_to_longest_item = false
		box.clip_text = true
		box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		box.add_item(Texts.of("lobby.filter." + entry[0]))
		for value: Variant in entry[1]:
			box.add_item((entry[2] as Callable).call(value))
			box.set_item_metadata(box.item_count - 1, value)
		box.item_selected.connect(func(_at: int) -> void: _dirty.games = true)
		_filters[entry[0]] = box
		filters.add_child(box)
	_only_open.text = Texts.of("lobby.filter.open")
	_only_open.focus_mode = Control.FOCUS_NONE
	_only_open.toggled.connect(func(_on: bool) -> void: _dirty.games = true)
	filters.add_child(_only_open)
	var titles: Array[Array] = [["buddy", "", 0], ["title", "lobby.match", 5], ["map", "setup.map", 5], ["size", "setup.size", 3], ["kind", "setup.kind", 3], ["players", "lobby.players", 2]]
	if Settings.on("lobby_rating"):
		titles.append(["rating", "lobby.average", 2])
	_make_tree(_games, titles, func(name: String) -> void:
		_games_up = not _games_up if _games_by == name else true
		_games_by = name
		_dirty.games = true)
	_games.size_flags_stretch_ratio = 1.0
	_no_games.position = Vector2(48, 44)
	_no_games.visible = false
	_games.add_child(_no_games)
	_games.item_selected.connect(func() -> void:
		if not _busy:
			_match = int(_games.get_selected().get_metadata(0))
			_dirty.details = true)
	_games.item_activated.connect(func() -> void:
		if not _join.disabled and _join.visible:
			_press_join())
	_chat.bbcode_enabled = true
	_chat.scroll_following = true
	_chat.selection_enabled = true
	_chat.context_menu_enabled = true
	_chat.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_chat.focus_mode = Control.FOCUS_CLICK
	_chat.meta_underlined = false
	_chat.meta_clicked.connect(func(meta: Variant) -> void:
		var name := str(meta).get_slice(":", 0)
		_choose_person(name)
		_menu.show_for(name, _whisper_to, int(str(meta).get_slice(":", 1)) if ":" in str(meta) else -1))
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.35), 4, Color(Look.BRONZE, 0.45), 10))
	frame.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame.size_flags_stretch_ratio = 1.25
	frame.add_child(_chat)
	_write.max_length = 400
	_write.keep_editing_on_text_submit = true
	_write.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_write.text_submitted.connect(func(_text: String) -> void: _send())
	Completion.attach(_write, _names)
	Tips.attach(_write, Texts.of("net.complete"))
	var side := Look.column([filters, _games, frame, Look.row([_write, Look.button(Texts.of("lobby.send"), _send, "chat")], 8)], 8)
	side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return side


func _right_side() -> Control:
	_details.add_theme_constant_override("separation", 8)
	var scroll := Page.scroll(_details)
	scroll.custom_minimum_size.x = 420
	scroll.size_flags_horizontal = Control.SIZE_FILL
	return scroll


func _bottom() -> Control:
	var row := Look.row([], 10)
	row.add_child(Look.button(Texts.of("lobby.close" if dialog else "lobby.leave"), _leave, "exit"))
	for entry: Array in [["account", "player", func() -> Page: return AccountPage.new(windows, _online)], ["board", "summary", func() -> Page: return ProfilePage.BoardPage.new(windows, _online)], ["profile", "eye", func() -> Page: return ProfilePage.new(windows, _online)]]:
		row.add_child(Look.button(Texts.of("lobby." + entry[0]), func() -> void: windows.cover(entry[2].call()), entry[1]))
	_moderation = Look.button(Texts.of("lobby.moderation"), func() -> void: windows.cover(ModerationPage.new(windows, _online)), "locked")
	row.add_child(_moderation)
	row.add_child(Look.space())
	_host_saved = Look.button(Texts.of("menu.host_saved"), _press_host_saved, "load")
	_host = Look.button(Texts.of("menu.host"), func() -> void: windows.cover(LanPage.HostPage.new(windows, {}, true)), "plus")
	_join = Look.button(Texts.of("net.join"), _press_join, "play")
	_join.custom_minimum_size = Vector2(230, 48)
	_join.add_theme_font_size_override("font_size", 21)
	for button: Button in [_host_saved, _host, _join]:
		button.visible = not dialog
		row.add_child(button)
	return row


func _make_tree(tree: Tree, titles: Array, sort: Callable) -> void:
	tree.columns = titles.size()
	tree.hide_root = true
	tree.select_mode = Tree.SELECT_ROW
	tree.column_titles_visible = true
	tree.size_flags_vertical = Control.SIZE_EXPAND_FILL
	tree.focus_mode = Control.FOCUS_CLICK
	tree.set_meta("titles", titles)
	for i in titles.size():
		tree.set_column_title_alignment(i, HORIZONTAL_ALIGNMENT_LEFT)
		tree.set_column_clip_content(i, true)
		if titles[i][2] == 0:
			tree.set_column_expand(i, false)
			tree.set_column_custom_minimum_width(i, 44)
		else:
			tree.set_column_expand_ratio(i, titles[i][2])
	tree.column_title_clicked.connect(func(column: int, button: int) -> void:
		if button == MOUSE_BUTTON_LEFT:
			sort.call(titles[column][0]))


static func _mark(tree: Tree, by: String, up: bool) -> void:
	var titles: Array = tree.get_meta("titles")
	for i in titles.size():
		tree.set_column_title(i, (Texts.of(titles[i][1]) if titles[i][1] != "" else "") + ((" ▲" if up else " ▼") if titles[i][0] == by else ""))


# What happens


func _process(delta: float) -> void:
	_wait += delta
	if _wait >= REFRESH and _to_show.is_empty():
		_wait = 0.0
		if _dirty.people or _dirty.games:
			_dirty.details = true
			_dirty.status = true
		_to_show.assign(_dirty.keys().filter(func(part: String) -> bool: return _dirty[part]))
		for part in _to_show:
			_dirty[part] = false
	# One part in every frame, so that a full lobby does not make the picture stutter.
	match "" if _to_show.is_empty() else _to_show.pop_front():
		"people":
			_show_people()
		"games":
			_show_games()
		"details":
			_show_details()
		"status":
			_show_status()


func _on_changed(part: String) -> void:
	match part:
		"people":
			_dirty.people = true
		"matches":
			_dirty.games = true
		"lists":
			_dirty.people = true
			_dirty.games = true
			_show_all_lines()
		"lines":
			_show_all_lines()
		"line":
			_add_line(_online.lines[-1])
		"subject":
			_dirty.details = true
		"me":
			_sync_me()
		"state":
			_dirty.status = true
			_sync_me()
			if _online.state in [Online.State.OFF, Online.State.CONNECTED] and not _online.trying_again and is_inside_tree():
				_put_out.call_deferred()


## The connection is gone for good: back to the door, which says why.
func _put_out() -> void:
	if not is_inside_tree() or _online.inside():
		return
	if dialog:
		windows.close()
	elif not _online.farewell.is_empty() or _online.state == Online.State.CONNECTED:
		Main.app.open_lobby()


func _on_told(message: Dictionary) -> void:
	match message.is:
		"profile":
			_facts[(message.name as String).to_lower()] = message
			_dirty.details = true
			_show_profile()
		"rated":
			for side: Dictionary in [message.winner, message.loser]:
				_facts.erase((side.name as String).to_lower())
			_ask_profile()
		"no" when message.to in ["say", "whisper", "relate", "invite", "complain", "mute", "unmute", "kick", "ban", "unban", "role", "join", "host", "remove", "unlist"]:
			_note(Describe.bad(Texts.of("lobby.no." + message.why)))
		"done":
			_note(Describe.good(Texts.of("lobby.done." + message.what) % LobbyWords.safe(message.name)))
		"said":
			if not _online.is_me(message.from) and not _online.is_ignored(message.from) and Settings.on("nick_sound") and LobbyWords.mentions(message.text, _online.my_name()):
				Sounds.here.own("called")
		"whisper":
			if not _online.is_me(message.from):
				Sounds.here.own("chat")


func _sync_me() -> void:
	var punishment: Dictionary = _online.me.get("punishment", {})
	_write.editable = punishment.is_empty() and not _online.trying_again
	_write.placeholder_text = Texts.of("lobby.lost_for_now") if _online.trying_again else Texts.of("chat.write") if punishment.is_empty() else Texts.of("lobby.you_are_muted") if punishment.get("until") == null else Texts.of("lobby.you_are_muted_until") % LobbyWords.moment(int(punishment.until))
	_moderation.visible = _online.is_moderator()
	_dirty.details = true


func _show_status() -> void:
	if _online.trying_again:
		_status.text = "[color=#%s]%s[/color]" % [Look.WARN.to_html(false), Texts.of("lobby.lost_for_now")]
		return
	var rating: Variant = _online.me.get("rating")
	_status.text = "     [b]%s[/b]%s     %s" % [LobbyWords.safe(_online.my_name()), "  (%d)" % int(rating) if rating != null else "", Describe.faint(Texts.of("lobby.status") % [_online.people.size(), _online.matches.size()])]


# People


func _names() -> Array:
	return _online.people.values().map(func(p: Dictionary) -> String: return p.name)


func _show_people() -> void:
	_mark(_people, _people_by, _people_up)
	var wanted := _search.text.strip_edges().to_lower()
	var list: Array[Dictionary] = []
	for person: Dictionary in _online.people.values():
		if wanted == "" or (person.name as String).to_lower().contains(wanted):
			list.append(person)
	# Buddies who are not there can still be found.
	for name in _online.buddies:
		if _online.person(name).is_empty() and (wanted == "" or name.to_lower().contains(wanted)):
			list.append({"name": name, "state": "offline", "role": 0, "rating": null, "muted": false})
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var order := 0
		match _people_by:
			"state":
				order = _rank_of(a) - _rank_of(b)
			"rating":
				order = (int(a.rating) if a.rating != null else -1) - (int(b.rating) if b.rating != null else -1)
			"name":
				order = (a.name as String).naturalnocasecmp_to(b.name)
		if order == 0:
			return (a.name as String).naturalnocasecmp_to(b.name) < 0
		return order < 0 if _people_up else order > 0)
	_busy = true
	var rows := []
	for person in list:
		rows.append([person.name, person.state, person.role, person.rating, _online.is_buddy(person.name), _online.is_ignored(person.name), (person.name as String).to_lower() == _person.to_lower()])
	for at: int in _other_rows(_people, rows):
		var item := _people.get_root().get_child(at)
		var person := list[at]
		var colour: Color = LobbyWords.STATES[person.state]
		item.set_metadata(0, person.name)
		item.set_icon(0, LobbyWords.sign(colour, _online.is_buddy(person.name)))
		item.set_icon_max_width(0, 20 if _online.is_buddy(person.name) else 13)
		item.set_tooltip_text(0, Texts.of("lobby.state." + person.state))
		item.set_text(1, ("@" if person.role > 0 else "") + person.name)
		item.set_custom_color(1, Look.DIM if person.state == "offline" or _online.is_ignored(person.name) else LobbyWords.colour_of(person.name))
		item.set_custom_font(1, Look.bold)
		item.set_tooltip_text(1, person.name + "\n" + Texts.of("lobby.state." + person.state))
		item.set_text(2, LobbyWords.rating(person.rating) if person.rating != null else "")
		item.set_custom_color(2, Look.MUTED)
		if rows[at][-1]:
			item.select(1)
		else:
			item.deselect(1)
	_busy = false
	_show_profile()


## Give the list as many lines as there are rows, and tell which of them no longer show what they should.
static func _other_rows(tree: Tree, rows: Array) -> Array:
	var root := tree.get_root() if tree.get_root() else tree.create_item()
	while root.get_child_count() > rows.size():
		root.get_child(-1).free()
	while root.get_child_count() < rows.size():
		tree.create_item(root)
	var before: Array = tree.get_meta("rows", [])
	tree.set_meta("rows", rows)
	return range(rows.size()).filter(func(at: int) -> bool: return at >= before.size() or before[at] != rows[at])


## Buddies first, then whoever has time.
func _rank_of(person: Dictionary) -> int:
	return STATE_ORDER.get(person.state, 3) + (0 if _online.is_buddy(person.name) and person.state != "offline" else 10)


func _choose_person(name: String) -> void:
	_person = name
	# Show where that person plays.
	for entry: Dictionary in _online.matches.values():
		if Listing.has(entry, name):
			_match = int(entry.id)
			_dirty.games = true
	_dirty.people = true
	_dirty.details = true
	_ask_profile()
	_show_profile()


func _ask_profile() -> void:
	if _person != "" and not _facts.has(_person.to_lower()):
		_online.say({"do": "profile", "name": _person})


func _show_profile() -> void:
	Look.clear(_profile)
	var chosen := _person != ""
	var own := _online.is_me(_person)
	_buddy.disabled = not chosen or own
	_talk.disabled = not chosen or own or _online.person(_person).is_empty()
	_more.disabled = not chosen
	_buddy.text = Texts.of("lobby.menu.no_buddy" if chosen and _online.is_buddy(_person) else "lobby.menu.buddy")
	if not chosen:
		var hint := Look.label(Texts.of("lobby.choose_person"), 16, Look.MUTED)
		hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_profile.add_child(hint)
		return
	var facts: Dictionary = _facts.get(_person.to_lower(), {})
	var person := _online.person(_person)
	var name := Look.label(_person, 21, LobbyWords.colour_of(_person), Look.bold)
	name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_profile.add_child(name)
	_profile.add_child(Look.label("%s  ·  %s" % [ProfilePage.role_of(person if not person.is_empty() else facts), Texts.of("lobby.state." + person.get("state", "offline"))], 15, Look.MUTED))
	if facts.is_empty():
		return
	for pair: Array in ProfilePage.numbers(facts).slice(0, 7):
		var words := Look.label(Texts.of(pair[0]), 15, Look.MUTED)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_profile.add_child(Look.row([words, Look.label(pair[1], 15, Look.CREAM, Look.bold)], 8))


func _toggle_buddy() -> void:
	if _person != "" and not _online.is_me(_person):
		_online.say({"do": "relate", "name": _person, "on": not _online.is_buddy(_person)})


func _whisper_to(name: String) -> void:
	_write.text = "/msg %s " % name
	_write.grab_focus()
	_write.caret_column = _write.text.length()


# Matches


func _wanted(entry: Dictionary) -> bool:
	var facts: Dictionary = entry.facts
	var chosen := func(name: String) -> Variant: return (_filters[name] as OptionButton).get_selected_metadata() if (_filters[name] as OptionButton).selected > 0 else null
	var kind: Variant = chosen.call("kind")
	var size: Variant = chosen.call("size")
	var players: Variant = chosen.call("players")
	var rating: Variant = chosen.call("rating")
	var places: int = facts.places.filter(func(p: Dictionary) -> bool: return p.who != "closed").size()
	return (kind == null or facts.kind == kind) and (size == null or facts.kind == "random" and int(facts.size) == size) and (players == null or places == players) and (rating == null or Listing.rating(entry, _online) >= rating) \
		and (not _only_open.button_pressed or Listing.state(entry) == "open" and Listing.free_places(entry) > 0 and Listing.fits(entry))


func _show_games() -> void:
	_mark(_games, _games_by, _games_up)
	var list: Array = _online.matches.values().filter(_wanted)
	var fact := func(entry: Dictionary) -> Variant:
		match _games_by:
			"title":
				return entry.facts.title
			"map":
				return Listing.map_name(entry)
			"size":
				return int(entry.facts.size) if entry.facts.kind == "random" else 0
			"kind":
				return entry.facts.kind
			"players":
				return entry.facts.places.size()
			"rating":
				return Listing.rating(entry, _online)
			"buddy":
				return 0 if Listing.everybody(entry).any(_online.is_buddy) else 1
		return (0 if Listing.fits(entry) else 10) + ["open", "waiting", "running"].find(Listing.state(entry))
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var one: Variant = fact.call(a)
		var other: Variant = fact.call(b)
		if one is String and one.nocasecmp_to(other) != 0:
			return (one.naturalnocasecmp_to(other) < 0) == _games_up
		if not one is String and one != other:
			return (one < other) == _games_up
		return int(a.id) > int(b.id))
	_busy = true
	var rows := []
	for entry: Dictionary in list:
		var facts: Dictionary = entry.facts
		var state := Listing.state(entry) if Listing.fits(entry) else "strange"
		var cells := ["", facts.title, Listing.map_name(entry), Texts.of("setup.size." + MatchSetup.SIZES[int(facts.size)]) if facts.kind == "random" and MatchSetup.SIZES.has(int(facts.size)) else str(int(facts.size)) if facts.kind == "random" else "", Texts.of("setup.kind." + facts.kind) if facts.kind in Maps.TYPES else "", Listing.players_text(entry)]
		if _games.columns > 6:
			cells.append(str(Listing.rating(entry, _online)))
		rows.append([int(entry.id), state, cells, "locked" if facts.password else "buddy" if Listing.everybody(entry).any(_online.is_buddy) else "", int(entry.id) == _match])
	for at: int in _other_rows(_games, rows):
		var item := _games.get_root().get_child(at)
		var row: Array = rows[at]
		for i in _games.columns:
			item.set_text(i, row[2][i])
			item.set_custom_color(i, LobbyWords.MATCHES[row[1]])
			item.set_tooltip_text(i, Texts.of("lobby.match." + row[1]))
		item.set_metadata(0, row[0])
		item.set_icon(0, Pictures.sign_of("locked") if row[3] == "locked" else LobbyWords.sign(Look.GOLD, true) if row[3] == "buddy" else null)
		item.set_icon_max_width(0, 20)
		item.set_custom_font(1, Look.bold)
		if row[4]:
			item.select(1)
		else:
			item.deselect(1)
	_no_games.visible = list.is_empty()
	_no_games.text = Texts.of("lobby.no_matches" if _online.matches.is_empty() else "lobby.no_such_matches")
	_busy = false


func _show_details() -> void:
	var entry: Dictionary = _online.matches.get(_match, {})
	# Only build it anew when there is something new to see.
	var shows := [entry, _online.subject, _online.trying_again, _online.is_moderator(), Listing.people(entry).map(func(n: String) -> Variant: return _online.person(n).get("rating")) if not entry.is_empty() else []].hash()
	if shows == _shown_details:
		return
	_shown_details = shows
	Look.clear(_details)
	_join.disabled = entry.is_empty() or _online.trying_again
	_host.disabled = _online.trying_again
	_host_saved.disabled = _online.trying_again
	if entry.is_empty():
		_show_subject()
		return
	var facts: Dictionary = entry.facts
	var state := Listing.state(entry)
	var mine: bool = _is_player(entry)
	_join.text = Texts.of("lobby.rejoin" if mine else "net.join" if state == "open" else "lobby.watch")
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.frame("slot", 12, 7.0))
	var picture := TextureRect.new()
	picture.texture = Maps.preview(facts.map) if not Maps.facts(facts.map).is_empty() and not (facts.map as String).begins_with("own/") else null
	picture.custom_minimum_size = Vector2(390, 260)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	picture.clip_contents = true
	frame.add_child(picture)
	_details.add_child(frame)
	var title := Look.title(facts.title, 21)
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_details.add_child(title)
	var words: PackedStringArray = []
	if not Listing.fits(entry):
		words.append(Describe.bad(Texts.of("lobby.strange_version") % [LobbyWords.safe(facts.version), Net._version()]))
	if facts.rated:
		words.append("[color=#%s]%s[/color]" % [Look.GOLD.to_html(false), Texts.of("lobby.is_rated")])
	if facts.stored:
		words.append(Texts.of("lobby.is_stored"))
	words.append(_pair("lobby.host", LobbyWords.name_tag(entry.host)))
	words.append(_pair("setup.map", LobbyWords.safe(Listing.map_name(entry))))
	if facts.kind in Maps.TYPES:
		words.append(_pair("setup.kind", Texts.of("setup.kind." + facts.kind) + (", " + Texts.of("setup.size." + MatchSetup.SIZES[int(facts.size)]) if facts.kind == "random" and MatchSetup.SIZES.has(int(facts.size)) else "")))
	words.append(_pair("setup.victory", ", ".join(PackedStringArray(facts.conditions.filter(func(c: String) -> bool: return c in MatchWords.conditions()).map(func(c: String) -> String: return Texts.of(MatchWords.condition(c).Title))))))
	for line in _rules(facts.settings):
		words.append(line)
	if int(entry.started) > 0:
		words.append(_pair("lobby.since_when", LobbyWords.clock(int(entry.started))))
	var about := Look.rich("\n".join(words), 16)
	about.mouse_filter = Control.MOUSE_FILTER_PASS
	about.meta_underlined = false
	about.meta_clicked.connect(func(meta: Variant) -> void: _choose_person(str(meta)))
	_details.add_child(about)
	var description := Maps.about(facts.map) if not Maps.facts(facts.map).is_empty() else ""
	if description != "":
		_details.add_child(Look.rich(Describe.faint(description), 15))
	_details.add_child(Look.title(Texts.of("lobby.players"), 19))
	var teams := {}
	for place: Dictionary in facts.places:
		if place.who != "closed":
			teams.get_or_add(int(place.team), []).append(place)
	var order := teams.keys()
	order.sort()
	for team: int in order:
		if team >= 0:
			_details.add_child(Look.label(Texts.of("team.number") % (team + 1), 15, Look.MUTED))
		for place: Dictionary in teams[team]:
			_details.add_child(_place_row(place))
	if not facts.watchers.is_empty():
		var watchers := Look.rich(_pair("lobby.watchers", ", ".join(PackedStringArray(facts.watchers.map(func(n: String) -> String: return LobbyWords.name_tag(n))))), 16)
		watchers.meta_underlined = false
		watchers.mouse_filter = Control.MOUSE_FILTER_PASS
		watchers.meta_clicked.connect(func(meta: Variant) -> void: _choose_person(str(meta)))
		_details.add_child(watchers)
	if _online.is_moderator() and not _online.is_me(entry.host):
		_details.add_child(Look.button(Texts.of("lobby.unlist"), func() -> void: windows.ask_text(Texts.of("lobby.unlist"), "", func(reason: String) -> void: _online.say({"do": "unlist", "id": int(entry.id), "reason": reason}), Callable(), Texts.of("lobby.unlist.ask"), false, 200), "cancel"))


static func _pair(name: String, value: String) -> String:
	return "%s  %s" % [Describe.faint(Texts.of(name) + ":"), value]


func _place_row(place: Dictionary) -> Control:
	var paint := ColorRect.new()
	paint.color = Color.from_string("#" + str(place.colour), Look.MUTED)
	paint.custom_minimum_size = Vector2(6, 24)
	var emblem := TextureRect.new()
	emblem.texture = Pictures.emblem(place.civ if place.civ in Civs.all() else "random")
	emblem.custom_minimum_size = Vector2(26, 26)
	emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	emblem.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	var text := ""
	match place.who:
		"person":
			var rating: Variant = _online.person(place.name).get("rating")
			text = LobbyWords.name_tag(place.name) + (" (%d)" % int(rating) if rating != null else "")
		"computer":
			text = "%s %s" % [LobbyWords.safe(Texts.of(place.name) if place.name != "" else Texts.of("setup.who.computer")), Describe.faint(Texts.of("computer.%d" % clampi(int(place.level), 0, 5)))]
		_:
			text = Describe.faint(Texts.of("setup.who.open"))
	if place.state != "":
		text += "  " + Describe.faint(Texts.of("lobby.place." + place.state) if place.state in ["won", "defeated"] else "")
	elif place.who == "person" and not place.here:
		text += "  [color=#%s]%s[/color]" % [Look.WARN.to_html(false), Texts.of("lobby.place.gone")]
	var words := Look.rich(text, 16)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	words.meta_underlined = false
	words.mouse_filter = Control.MOUSE_FILTER_PASS
	words.meta_clicked.connect(func(meta: Variant) -> void: _choose_person(str(meta)))
	var civ := Look.label(Texts.of("setup.civ.random") if place.civ == "random" else Civs.name_of(place.civ) if place.civ in Civs.all() else "", 15, Look.MUTED)
	return Look.row([paint, emblem, words, civ], 8)


## Rules that differ from what one would expect.
func _rules(settings: Dictionary) -> PackedStringArray:
	var found: PackedStringArray = []
	settings = settings.duplicate()
	for name: String in ["population", "resources", "ceasefire", "speed"]:
		if settings.has(name) and not settings[name] is float and not settings[name] is int:
			settings.erase(name)
	if settings.has("population"):
		found.append(_pair("rules.population", (Texts.of("setup.population.unlimited") if int(settings.population) >= 10000 else str(int(settings.population))) + (" · " + Texts.of("rules.population." + settings.population_kind) if settings.get("population_kind", "player") in ["team", "world"] else "")))
	if settings.has("resources"):
		found.append(_pair("rules.resources", str(int(settings.resources))))
	if int(settings.get("ceasefire", 0)) > 0:
		found.append(_pair("rules.ceasefire", Texts.of("minutes") % int(settings.ceasefire)))
	if float(settings.get("speed", 1.0)) != 1.0:
		found.append(_pair("setup.speed", Texts.number(float(settings.speed), 2) + "×"))
	var special: PackedStringArray = []
	for rule: Array in [["nomad", "rules.nomad", true], ["revealed", "rules.revealed", true], ["explored", "rules.explored", true], ["allied_view", "rules.ally_view", true], ["cheats", "rules.cheats", true], ["last_man", "rules.last", true], ["survivors", "setup.survivors", true]]:
		if settings.get(rule[0], not rule[2]) == rule[2]:
			special.append(Texts.of(rule[1]))
	if not special.is_empty():
		found.append(_pair("lobby.special", ", ".join(special)))
	return found


## As long as no match is chosen: what the lobby is about.
func _show_subject() -> void:
	var logo := Look.label("Zero\nAeterna", 60, Look.GOLD, Look.head)
	logo.add_theme_constant_override("line_spacing", -26)
	_details.add_child(logo)
	var words := Look.rich("%s\n\n%s" % [Describe.faint(Texts.of("lobby.server.now") % _online.server), LobbyWords.safe(_online.subject) if _online.subject != "" else Texts.of("lobby.welcome")], 17)
	_details.add_child(words)
	_join.text = Texts.of("net.join")


func _is_player(entry: Dictionary) -> bool:
	return entry.facts.running and Listing.people(entry).any(_online.is_me)


func _press_join() -> void:
	var entry: Dictionary = _online.matches.get(_match, {})
	if entry.is_empty():
		return
	if not Listing.fits(entry):
		windows.tell(Texts.of("net.join"), Texts.of("lobby.strange_version") % [LobbyWords.safe(entry.facts.version), Net._version()])
		return
	var mine := _is_player(entry)
	var go := func(secret := "") -> void: Main.app.join_in_lobby(int(entry.id), entry.facts.title, secret)
	var enter := func() -> void:
		if entry.facts.password and not mine:
			windows.ask_text(Texts.of("net.password"), "", go, Callable(), "", true)
		else:
			go.call()
	if entry.facts.running and not mine:
		windows.ask(Texts.of("lobby.watch.ask"), enter)
	else:
		enter.call()


func _press_host_saved() -> void:
	var saves := SavesPage.new(windows, false)
	saves.only_choose = true
	saves.chosen.connect(func(head: Dictionary) -> void: windows.cover(LanPage.HostPage.new(windows, head, true)))
	windows.cover(saves)


# Chat


func _show_all_lines() -> void:
	_chat.clear()
	_shown_lines = 0
	for line in _online.lines:
		_add_line(line)


func _add_line(line: Dictionary) -> void:
	var text := LobbyWords.line(_online, line)
	if text == "":
		return
	if _shown_lines > 0:
		_chat.newline()
	_chat.append_text(text)
	_shown_lines += 1
	while _shown_lines > Online.MOST_LINES:
		_chat.remove_paragraph(0, true)
		_shown_lines -= 1


## Something that only this player sees.
func _note(text: String) -> void:
	_online._add_line({"kind": "note", "text": text})


func _send() -> void:
	var text := _write.text.strip_edges()
	if text == "" or _online.trying_again:
		return
	if not text.begins_with("/"):
		_online.say({"do": "say", "text": text})
	elif not _command(text):
		_note(Describe.bad(Texts.of("lobby.unknown_command") % LobbyWords.safe(text.get_slice(" ", 0))))
	_write.clear()


## Carry out what begins with a slash.
func _command(text: String) -> bool:
	var word := text.get_slice(" ", 0).trim_prefix("/")
	var rest := text.substr(word.length() + 1).strip_edges()
	var name := rest.get_slice(" ", 0)
	var more := rest.substr(name.length()).strip_edges()
	match word:
		"away", "back":
			_online.away = word == "away"
		"me":
			if rest != "":
				_online.say({"do": "say", "text": rest, "me": true})
		"say":
			_online.say({"do": "say", "text": rest})
		"msg", "w":
			_online.say({"do": "whisper", "to": name, "text": more})
		"invite":
			_online.say({"do": "invite", "name": name})
		"ignore":
			_online.say({"do": "relate", "name": name, "ignored": true, "on": not _online.is_ignored(name)})
		"clear":
			_online.lines.clear()
			_show_all_lines()
		"help":
			for command in HELP + (HELP_MODERATOR if _online.is_moderator() else PackedStringArray()):
				_note(Describe.faint("/%s  %s" % [command, Texts.of("lobby.command." + command)]))
		"kick", "unmute", "unban":
			if not _online.is_moderator():
				return false
			_online.say({"do": word, "name": name, "reason": more})
		"mute", "ban":
			if not _online.is_moderator():
				return false
			var message := {"do": word, "name": name, "reason": more}
			# The first word after the name may be a number of minutes.
			if more.get_slice(" ", 0).is_valid_int():
				message.minutes = int(more.get_slice(" ", 0))
				message.reason = more.substr(more.get_slice(" ", 0).length()).strip_edges()
			_online.say(message)
		_:
			return false
	return true
