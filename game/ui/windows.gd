class_name Windows
extends Control
## Opens and closes the windows of the game. Only one is open at a time, questions lie above it.

signal changed

## Behind these a match without others stands still.
const STOPPING: PackedStringArray = ["save", "load", "saves", "summary", "options", "hotkeys", "manual", "credits", "tips", "structree", "civinfo", "viewer", "language"]

var hud: Hud
var page: Page
var page_name := ""
## Whether the match should stand still as long as this is open.
var stops_match := false

var _shade := ColorRect.new()
var _question: Page
var _before: Array[Callable] = []
## Pages that wait below another one.
var _covered: Array[Page] = []


func _init(for_hud: Hud = null) -> void:
	hud = for_hud
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shade.color = Color(0, 0, 0, 0.35)
	_shade.visible = false
	_shade.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_shade)


func is_open() -> bool:
	return page != null or _question != null


## Windows that show one's own match leave the view of the battlefield free.
func toggle(name: String) -> void:
	if page_name == name:
		close()
		return
	match name:
		"menu":
			open(name, MenuPage.new(self), true)
		"objectives":
			open(name, ObjectivesPage.new(self))
		"diplomacy":
			open(name, DiplomacyPage.new(self))
		"trade":
			if hud.session.game.viewer() > 0:
				open(name, TradePage.new(self))
		"chat", "team_chat", "private_chat":
			open(name, ChatPage.new(self, name))
		"overview":
			if hud.session.game.viewer() > 0:
				open(name, OverviewPage.new(self))
		"summary":
			open(name, SummaryPage.new(self), true)
		"structree":
			open(name, TreePage.new(self, hud.session.me().civ if hud and hud.session.game.viewer() > 0 else "athen"), true)
		"civinfo":
			open(name, CivPage.new(self, hud.session.me().civ if hud and hud.session.game.viewer() > 0 else "athen"), true)
		"options":
			open(name, OptionsPage.new(self), true)
		"hotkeys":
			open(name, HotkeysPage.new(self), true)
		"manual":
			open(name, ManualPage.new(self), true)
		"credits":
			open(name, CreditsPage.new(self), true)
		"tips":
			open(name, TipsPage.new(self), true)
		"catafalques":
			open(name, CatafalquePage.new(self), true)
		"maps":
			open(name, MapPage.new(self), true)
		"language":
			open(name, LanguagePage.new(self), true)
		"welcome":
			open(name, WelcomePage.new(self), true)
		_:
			push_warning("No window " + name)


func open(name: String, new_page: Page, shade := false, keep := false) -> void:
	if not keep:
		_forget()
	_drop()
	Tips.close()
	Sounds.here.own("open")
	page = new_page
	page_name = name
	if name != "above":
		stops_match = name in STOPPING
	_shade.visible = shade
	add_child(page)
	page.pivot_offset = page.size / 2
	page.modulate.a = 0.0
	var tween := page.create_tween()
	tween.tween_property(page, "modulate:a", 1.0, 0.10)
	page.refresh()
	changed.emit()


## Open a page from another one; closing it goes back.
func open_above(name: String, new_page: Page, back: Callable) -> void:
	_before.append(back)
	open(name, new_page, true, true)


## Tell how the match has ended and ask what to do now.
func show_end(won: bool, reason: String) -> void:
	open("end", EndPage.new(self, won, reason), true)


func _drop() -> void:
	if page:
		remove_child(page)
		page.queue_free()
	page = null
	page_name = ""


func close() -> void:
	if _question:
		_end_question()
		return
	if page == null:
		return
	Sounds.here.own("close")
	_drop()
	_shade.visible = false
	stops_match = false
	if not _before.is_empty():
		var back: Callable = _before.pop_back()
		var rest := _before.duplicate()
		var covered := _covered.duplicate()
		_covered.clear()
		back.call()
		_before = rest
		_covered = covered.filter(func(p: Page) -> bool: return p != page)
	changed.emit()


func close_all() -> void:
	_forget()
	_end_question()
	close()


func _forget() -> void:
	_before.clear()
	for former in _covered:
		former.queue_free()
	_covered.clear()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		for former in _covered:
			former.free()


func refresh() -> void:
	if page:
		page.refresh()


func on_key(name: String) -> bool:
	if name == "cancel" and is_open():
		# Some pages have something to put in order before they close.
		if _question or not page.on_key(name):
			close()
		return true
	if _question and name == "confirm":
		_question.get_meta("action").call()
		return true
	return page != null and (page.on_key(name) or name.begins_with("tab.") and _turn_tab(1 if name == "tab.next" else -1))


## The keys for the next and the previous tab come before those of the interface library, which would move the focus.
func _input(event: InputEvent) -> void:
	if page == null or _question or Hotkeys.typing or not (event is InputEventKey and event.pressed and not event.echo):
		return
	for name in Hotkeys.actions(event):
		if (name.begins_with("tab.") or name.begins_with("item.")) and on_key(name):
			get_viewport().set_input_as_handled()
			return


func _turn_tab(by: int) -> bool:
	for tabs: TabContainer in page.find_children("*", "TabContainer", true, false):
		if tabs.is_visible_in_tree():
			tabs.current_tab = posmod(tabs.current_tab + by, tabs.get_tab_count())
			return true
	return false


# Questions


## A question with buttons. Each answer is a pair of text and function.
func question(title: String, text: String, answers: Array) -> void:
	_end_question()
	_question = Page.new(self, title, Vector2(480, 0))
	_question.close_button.visible = false
	var words := Look.rich(text, 18)
	words.custom_minimum_size.x = 440
	_question.body.add_child(words)
	var row := Look.row([], 12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	for answer: Array in answers:
		var action := func() -> void:
			_end_question()
			if (answer[1] as Callable).is_valid():
				answer[1].call()
		var button := Look.button(Texts.of(answer[0]), action)
		button.custom_minimum_size.x = 130
		row.add_child(button)
		if not _question.has_meta("action"):
			_question.set_meta("action", action)
	_question.body.add_child(row)
	add_child(_question)


func ask(text: String, action: Callable) -> void:
	question(Texts.of("ask.title"), text, [["ask.yes", action], ["ask.no", Callable()]])


## Ask for a word or a number, or for something `secret` that nobody else should see on the screen.
func ask_text(title: String, start: String, action: Callable, otherwise := Callable(), text := "", secret := false, longest := 60) -> void:
	var line := LineEdit.new()
	line.text = start
	line.secret = secret
	line.max_length = longest
	line.custom_minimum_size.x = 440
	var done := func() -> void: action.call(line.text.strip_edges())
	question(title, text, [["ask.ok", done], ["ask.cancel", otherwise]])
	_question.body.add_child(line)
	_question.body.move_child(line, 0 if text == "" else 1)
	line.text_submitted.connect(func(_text: String) -> void: _question.get_meta("action").call())
	line.grab_focus()
	line.select_all()


func tell(title: String, text: String) -> void:
	question(title, text, [["ask.ok", Callable()]])


func _end_question() -> void:
	if _question:
		remove_child(_question)
		_question.queue_free()
		_question = null


# Encyclopaedia


func show_kind(kind: String, civ: String) -> void:
	_look_up(ViewerPage.new(self, kind, civ, false))


func show_technology(name: String, civ: String) -> void:
	_look_up(ViewerPage.new(self, name, civ, true))


func _look_up(viewer: Page) -> void:
	if page == null:
		open("viewer", viewer, true)
	else:
		cover(viewer)


## Lay a page over the one that is open. That one stays as it is and comes back afterwards.
func cover(new_page: Page, name := "above") -> void:
	var former := page
	var former_name := page_name
	if former == null:
		open(name, new_page, true)
		return
	remove_child(former)
	page = null
	_covered.append(former)
	open_above(name, new_page, func() -> void:
		page = former
		page_name = former_name
		stops_match = former_name in STOPPING
		_shade.visible = true
		add_child(former))
