class_name DiplomacyPage
extends Page
## Who is with whom, tributes, requests to allies and bribes.

var _rows: Array[Dictionary] = []
var _gifts := {}        # amounts that are being put together with the key for bundles


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("diplomacy.title"), Vector2(1080, 0))
	var grid := GridContainer.new()
	grid.columns = 8
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 6)
	body.add_child(grid)
	for name: String in ["", "diplomacy.name", "diplomacy.civ", "team.head", "diplomacy.theirs", "diplomacy.own", "diplomacy.tribute", "diplomacy.requests"]:
		grid.add_child(Look.label(Texts.of(name), 16, Look.GOLD, Look.bold))
	for number: int in range(1, session.game.player_count()):
		var facts: Dictionary = session.game.player(number)
		var row := {"number": number, "asked": false}
		var state := Look.label("", 18)
		state.custom_minimum_size.x = 20
		row.state = state
		grid.add_child(state)
		var name := Look.rich("", 18)
		name.custom_minimum_size.x = 190
		name.autowrap_mode = TextServer.AUTOWRAP_OFF
		name.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.name = name
		grid.add_child(name)
		var civ := Look.label(Civs.name_of(facts.civ), 17)
		grid.add_child(civ)
		row.team = Look.label("", 17)
		grid.add_child(row.team)
		row.theirs = Look.label("", 17)
		grid.add_child(row.theirs)
		var stances := Look.row([], 2)
		row.stances = []
		for entry: Array in [["ally", 1], ["neutral", 0], ["enemy", -1]]:
			var slot := Slot.new(38)
			slot.show_sign(entry[0])
			slot.pressed.connect(func() -> void: session.orders.send({"Diplomacy": {"to": number, "stance": entry[1]}}))
			Tips.attach(slot, func() -> String: return Texts.of("diplomacy.make." + entry[0]))
			stances.add_child(slot)
			row.stances.append(slot)
		row.stance_box = stances
		grid.add_child(stances)
		var gifts := Look.row([], 2)
		row.gifts = []
		for i in 4:
			var slot := Slot.new(38)
			slot.show_file("res_" + Describe.RESOURCES[i])
			slot.pressed.connect(_give.bind(number, i))
			Tips.attach(slot, func() -> String: return Texts.of("diplomacy.give") % [_gifts.get([number, i], 100), Texts.of("resource." + Describe.RESOURCES[i]), hud.player_tag(number)] + "\n" + Describe.faint(Texts.of("diplomacy.give.more") % Hotkeys.label("batch")))
			gifts.add_child(slot)
			row.gifts.append(slot)
		row.gift_box = gifts
		grid.add_child(gifts)
		var requests := Look.row([], 2)
		row.attack = Slot.new(38)
		row.attack.show_sign("attack")
		row.attack.pressed.connect(func() -> void:
			session.orders.send({"AskAttack": number})
			row.asked = true
			hud.log.say(Texts.of("news.asked_attack") % hud.player_tag(number)))
		Tips.attach(row.attack, Texts.of("diplomacy.ask_attack"))
		requests.add_child(row.attack)
		row.spy = Slot.new(38)
		row.spy.show_sign("spy")
		row.spy.pressed.connect(func() -> void: session.orders.send({"Spy": number}))
		Tips.attach(row.spy, func() -> String:
			var spy: Dictionary = session.game.kind("special/spy", session.game.viewer())
			return Describe.tidy([Texts.of("diplomacy.spy"), Describe.price(spy.get("cost", PackedFloat32Array()), session.me().resources), Describe.requirements(spy.get("requirements", []))]))
		requests.add_child(row.spy)
		row.requests = requests
		grid.add_child(requests)
		_rows.append(row)
	var colours := Look.button(Texts.of("map.colours"), func() -> void: hud.toggle_diplomacy_colours(), "colours")
	colours.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(colours)


func _process(_delta: float) -> void:
	if not _gifts.is_empty() and not Hotkeys.pressed("mass_tribute"):
		for key: Array in _gifts:
			_send(key[0], key[1], _gifts[key])
		_gifts.clear()


func _give(to: int, resource: int) -> void:
	if Hotkeys.pressed("mass_tribute"):
		_gifts[[to, resource]] = 500 * (int(_gifts.get([to, resource], 100)) / 500 + 1)
		Tips.refresh()
		refresh()
	else:
		_send(to, resource, 100)


func _send(to: int, resource: int, amount: int) -> void:
	var amounts := [0, 0, 0, 0]
	amounts[resource] = amount
	session.orders.send({"Tribute": {"to": to, "amounts": amounts}})


func refresh() -> void:
	var viewer: int = session.game.viewer()
	var me: Dictionary = session.me()
	var peace := false
	for countdown: Dictionary in session.game.countdowns():
		peace = peace or countdown.what == "ceasefire"
	var friends := session.has_allies()
	var spy: Dictionary = session.game.kind("special/spy", viewer) if viewer > 0 else {}
	for row in _rows:
		var number: int = row.number
		var facts: Dictionary = session.game.player(number)
		var active: bool = facts.state == "active"
		row.state.text = "" if active else "★" if facts.state == "won" else "✝"
		row.name.text = hud.player_tag(number)
		Tips.attach(row.name, Texts.of("player.computer") if facts.is_computer else "")
		row.team.text = str(facts.team + 1) if facts.team >= 0 else "–"
		var other := viewer > 0 and number != viewer
		var theirs: int = facts.stances[viewer] if other else 0
		row.theirs.text = Texts.of("stance_to." + ("ally" if theirs > 0 else "enemy" if theirs < 0 else "neutral")) if other else ""
		row.theirs.add_theme_color_override("font_color", Look.GOOD if theirs > 0 else Look.BAD if theirs < 0 else Look.CREAM)
		var may: bool = other and active and me.state == "active"
		row.stance_box.modulate.a = 1.0 if may and not me.team_locked and not peace else 0.0
		row.gift_box.modulate.a = 1.0 if may else 0.0
		var mine: int = me.stances[number] if other else 0
		for i in 3:
			row.stances[i].chosen = [1, 0, -1][i] == signi(mine)
			row.stances[i].usable = may and not me.team_locked and not peace
		for i in 4:
			row.gifts[i].usable = may
			row.gifts[i].count = str(_gifts[[number, i]]) if _gifts.has([number, i]) else ""
		row.attack.visible = may and mine < 0 and friends and not peace
		row.spy.visible = may and not spy.is_empty() and not (mine > 0 and theirs > 0)
		row.spy.usable = spy.get("met", false)
