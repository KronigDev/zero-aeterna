class_name SummaryPage
extends Page
## What everybody and every team has achieved, as tables and as curves over time.

const UNITS: PackedStringArray = ["Cavalry", "Champion", "Civilian", "Domestic", "Hero", "Infantry", "Ship", "Siege", "Trader", "Unit", "Worker"]
const BUILDINGS: PackedStringArray = ["Economic", "CivCentre", "Fortress", "House", "Military", "Outpost", "Structure", "Wonder"]
const RESOURCES: PackedStringArray = ["food", "wood", "stone", "metal"]
## Colours for several numbers in one field: made, destroyed or killed, captured, lost.
const TINTS := {"made": Color("e9dcc2"), "beaten": Color("9ccf6a"), "taken": Color("f2c14e"), "lost": Color("ff8a70")}


enum { WHOLE, PERCENT, RATIO }

var _players: Array[Dictionary] = []
var _histories: Array[Array] = []
## Numbers in the list of players of each team, the others stand alone. Empty if nobody fights together.
var _teams: Array[PackedInt32Array] = []
var _alone: PackedInt32Array = []
var _tabs := TabContainer.new()
var _tables: Array[Dictionary] = []
var _by_team := CheckBox.new()

## What the player has looked at last.
static var _last_tab := 0
static var _last_charts := [[0, 0, 0], [0, 1, 0]]
static var _last_by_team := false


## Without data the running match is shown, as far as the player may know it.
func _init(for_windows: Windows, data := {}) -> void:
	super(for_windows, Texts.of("summary.title"), Vector2(1240, 0))
	var known := func(_number: int) -> bool: return true
	if data.is_empty():
		data = collect(session)
		var me: Dictionary = session.me()
		var viewer: int = session.game.viewer()
		if not session.watching and viewer > 0:
			known = func(number: int) -> bool: return number == viewer or me.shares_sight and me.stances[number] > 0 and session.game.player(number).stances[viewer] > 0
	for number in range(1, data.players.size()):
		if known.call(number):
			_players.append(data.players[number])
			_histories.append(data.history[number])
	_find_teams(data.get("teams_locked", false))
	var words: String = Texts.of("summary.time") % Texts.clock(data.seconds)
	if data.get("map", "") != "":
		words = "%s — %s" % [Texts.of(data.map), words]
	body.add_child(Look.label(words, 17, Look.MUTED))
	_tabs.custom_minimum_size = Vector2(1190, 560)
	body.add_child(_tabs)
	_describe_tables()
	for table in _tables:
		_show_table(table)
	_show_charts()
	_tabs.current_tab = mini(_last_tab, _tabs.get_tab_count() - 1)
	_tabs.tab_changed.connect(func(tab: int) -> void: _last_tab = tab)


static func collect(from: Session) -> Dictionary:
	var players: Array = []
	for number: int in from.game.player_count():
		var facts: Dictionary = from.game.player(number)
		players.append({"name": facts.name, "civ": facts.civ, "colour": (facts.colour as Color).to_html(false), "state": facts.state, "team": facts.team})
	return {"history": JSON.parse_string(from.game.summary()), "players": players, "seconds": from.game.seconds(), "map": from.match_settings().get("Name", ""), "teams_locked": from.game.player(1).get("team_locked", false)}


## Teams count only if they last for the whole match, and if somebody has a partner.
func _find_teams(locked: bool) -> void:
	var teams := {}
	for i in _players.size():
		if locked and int(_players[i].team) >= 0:
			(teams.get_or_add(int(_players[i].team), []) as Array).append(i)
		else:
			_alone.append(i)
	if teams.values().all(func(team: Array) -> bool: return team.size() < 2):
		_alone = PackedInt32Array(range(_players.size()))
		return
	var numbers := teams.keys()
	numbers.sort()
	for number: int in numbers:
		_teams.append(PackedInt32Array(teams[number]))


static func count(entry: Dictionary, sort: String, name: String) -> int:
	var tally: Dictionary = entry.totals[sort]
	var list: Array = tally.by_class
	var at := (BUILDINGS if "buil" in sort or sort == "destroyed" else UNITS).find(name)
	return int(list[at]) if at < list.size() else 0


static func _sum(list: Array) -> float:
	return list.reduce(func(a: float, b: float) -> float: return a + b, 0.0)


static func score(e: Dictionary) -> Array:
	var t: Dictionary = e.totals
	var economy := roundi((_sum(t.gathered) + t.trade_income) / 10.0)
	var military := roundi((t.killed.value + t.captured_units.value + t.destroyed.value + t.captured_buildings.value) / 10.0)
	var exploration := int(e.explored) * 10
	return [economy + military + exploration, economy, military, exploration]


# What the tables show. Every number is worked out for a list of players at a moment, so that a team is counted like a single player.


## The sum of something over all members.
static func _all(value: Callable) -> Callable:
	return func(list: Array) -> float: return list.reduce(func(sum: float, e: Dictionary) -> float: return sum + float(value.call(e)), 0.0)


static func _share(part: Callable, whole: Callable) -> Callable:
	return func(list: Array) -> float:
		var all: float = whole.call(list)
		return 100.0 * part.call(list) / all if all > 0.0 else 0.0


## The members of a team all know the number of the whole team; a single player has another one.
static func _common(own: Callable, of_team: Callable) -> Callable:
	return func(list: Array) -> float: return float(own.call(list[0]) if list.size() == 1 else of_team.call(list[0]))


func _column(title: String, parts: Array, format := WHOLE, only_chart := false) -> Dictionary:
	return {"title": title, "parts": parts, "format": format, "only_chart": only_chart}


## Several counts of the same sort of units or buildings.
func _tally(title: String, name: String, sorts: Array) -> Dictionary:
	return _column(title, sorts.map(func(sort: Array) -> Array: return [sort[1], sort[2], _all(func(e: Dictionary) -> int: return count(e, sort[0], name))]))


func _describe_tables() -> void:
	var points: Array = []
	for i in 4:
		points.append(_column(["summary.total", "summary.economy", "summary.military", "summary.exploration"][i], [["", "", _all(func(e: Dictionary) -> int: return score(e)[i])]]))
	_tables.append({"title": "summary.score", "note": "", "columns": points})
	var fates := [["built", "made", "part.built"], ["destroyed", "beaten", "part.destroyed"], ["captured_buildings", "taken", "part.captured"], ["lost_buildings", "lost", "part.lost"]]
	_tables.append({"title": "summary.buildings", "note": "summary.buildings.tip", "columns": [["summary.total", "Structure"], ["summary.houses", "House"], ["Economic", "Economic"], ["summary.outposts", "Outpost"], ["Military", "Military"], ["summary.fortresses", "Fortress"], ["summary.centres", "CivCentre"], ["summary.wonders", "Wonder"]].map(func(c: Array) -> Dictionary: return _tally(c[0], c[1], fates))})
	fates = [["trained", "made", "part.trained"], ["killed", "beaten", "part.killed"], ["lost_units", "lost", "part.lost"]]
	_tables.append({"title": "summary.units", "note": "summary.units.tip", "columns": ["Unit", "Infantry", "Worker", "Cavalry", "Champion", "Hero", "Siege", "Ship", "Trader"].map(func(c: String) -> Dictionary: return _tally("summary.total" if c == "Unit" else c, c, fates))})

	var goods: Array = [_column("summary.total", [["beaten", "part.gathered", _all(func(e: Dictionary) -> float: return _sum(e.totals.gathered))], ["lost", "part.used", _all(func(e: Dictionary) -> float: return _sum(e.totals.used) - _sum(e.totals.sold))], ["stock", "part.stock", _all(func(e: Dictionary) -> float: return _sum(e.resources))]])]
	for i in 4:
		goods.append(_column("resource." + RESOURCES[i], [["beaten", "part.gathered", _all(func(e: Dictionary) -> float: return e.totals.gathered[i])], ["lost", "part.used", _all(func(e: Dictionary) -> float: return e.totals.used[i] - e.totals.sold[i])], ["stock", "part.stock", _all(func(e: Dictionary) -> float: return e.resources[i])]]))
	goods.append(_column("summary.tributes", [["lost", "part.sent", _all(func(e: Dictionary) -> float: return e.totals.tributes_sent)], ["beaten", "part.received", _all(func(e: Dictionary) -> float: return e.totals.tributes_received)]]))
	goods.append(_column("summary.treasures", [["", "", _all(func(e: Dictionary) -> float: return e.totals.treasures)]]))
	goods.append(_column("summary.loot", [["", "", _all(func(e: Dictionary) -> float: return e.totals.loot)]]))
	goods.append(_column("summary.livestock", [["", "", _all(func(e: Dictionary) -> int: return count(e, "trained", "Domestic"))]]))
	_tables.append({"title": "summary.resources", "note": "summary.resources.tip", "columns": goods})

	var bought := _all(func(e: Dictionary) -> float: return _sum(e.totals.bought))
	var sold := _all(func(e: Dictionary) -> float: return _sum(e.totals.sold))
	var trade: Array = [_column("summary.trade", [["", "", _all(func(e: Dictionary) -> float: return e.totals.trade_income)]]), _column("summary.barter", [["", "", _share(bought, sold)]], PERCENT)]
	for i in 4:
		trade.append(_column("resource." + RESOURCES[i], [["beaten", "part.bought", _all(func(e: Dictionary) -> float: return e.totals.bought[i])], ["lost", "part.sold", _all(func(e: Dictionary) -> float: return e.totals.sold[i])]]))
	_tables.append({"title": "summary.market", "note": "summary.market.tip", "columns": trade})

	var kills := _all(func(e: Dictionary) -> int: return count(e, "killed", "Unit"))
	var losses := _all(func(e: Dictionary) -> int: return count(e, "lost_units", "Unit"))
	var ratio := func(list: Array) -> float:
		var killed: float = kills.call(list)
		var lost: float = losses.call(list)
		return killed / lost if lost > 0.0 else INF if killed > 0.0 else 0.0
	_tables.append({"title": "summary.other", "note": "summary.other.tip", "columns": [
		_column("summary.kill_ratio", [["", "", ratio]], RATIO),
		_column("resource.population", [["", "", _all(func(e: Dictionary) -> float: return e.population)]], WHOLE, true),
		_column("summary.land_most", [["", "", _common(func(e: Dictionary) -> float: return e.totals.most_land, func(e: Dictionary) -> float: return e.totals.get("most_team_land", e.totals.most_land))]], PERCENT),
		_column("summary.land", [["", "", _common(func(e: Dictionary) -> float: return e.land, func(e: Dictionary) -> float: return e.get("team_land", e.land))]], PERCENT),
		_column("summary.explored", [["", "", _common(func(e: Dictionary) -> float: return e.explored, func(e: Dictionary) -> float: return e.get("team_explored", e.explored))]], PERCENT),
		_column("summary.vegetarian", [["", "", _share(_all(func(e: Dictionary) -> float: return e.totals.vegetarian), _all(func(e: Dictionary) -> float: return e.totals.gathered[0]))]], PERCENT),
		_column("summary.civilians", [["", "", _share(_all(func(e: Dictionary) -> int: return count(e, "trained", "Civilian")), _all(func(e: Dictionary) -> int: return count(e, "trained", "Worker")))]], PERCENT),
		_column("summary.bribes", [["beaten", "part.succeeded", _all(func(e: Dictionary) -> float: return e.totals.bribes)], ["lost", "part.failed", _all(func(e: Dictionary) -> float: return e.totals.failed_bribes)]])]})


static func _words(value: float, format: int) -> String:
	if is_inf(value):
		return "∞"
	return "%d %%" % int(value) if format == PERCENT else Texts.number(value, 2) if format == RATIO else str(roundi(value))


# Tables


func _show_table(table: Dictionary) -> void:
	var columns: Array = table.columns.filter(func(c: Dictionary) -> bool: return not c.only_chart)
	var grid := GridContainer.new()
	grid.columns = columns.size() + 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 9)
	for head: String in ["", "summary.player"] + columns.map(func(c: Dictionary) -> String: return c.title):
		var label := Look.label(Texts.of(head) if head != "" else "", 15, Look.GOLD, Look.bold)
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if head in ["", "summary.player"] else HORIZONTAL_ALIGNMENT_CENTER
		if head != "":
			label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(label)
	var best: Array = columns.map(func(c: Dictionary) -> float: return range(_players.size()).reduce(func(most: float, i: int) -> float: return maxf(most, c.parts[0][2].call([_histories[i][-1]])), 0.0))
	for i in _alone:
		_player_row(grid, columns, i, best)
	for number in _teams.size():
		for i in _teams[number]:
			_player_row(grid, columns, i, best)
		grid.add_child(Look.label("", 18))
		grid.add_child(Look.label(Texts.of("summary.team"), 18, Look.GOLD, Look.bold))
		_cells(grid, columns, Array(_teams[number]).map(func(i: int) -> Dictionary: return _histories[i][-1]), [])
		for i in grid.columns:
			# A line of air below every team.
			var gap := Control.new()
			gap.custom_minimum_size.y = 8
			grid.add_child(gap)
	var column := Look.column([grid], 14)
	if table.note != "":
		var words: String = Texts.of(table.note)
		for name: String in TINTS:
			words = words.replace("{%s}" % name, "[color=#%s]" % (TINTS[name] as Color).to_html(false)).replace("{/}", "[/color]")
		column.add_child(Look.rich(words, 15))
	var page := Page.scroll(column)
	page.name = Texts.of(table.title)
	_tabs.add_child(page)
	_tabs.set_tab_title(_tabs.get_tab_count() - 1, Texts.of(table.title))


func _player_row(grid: GridContainer, columns: Array, i: int, best: Array) -> void:
	var facts := _players[i]
	grid.add_child(Look.label("★" if facts.state == "won" else "✝" if facts.state == "defeated" else "", 18, Look.GOLD if facts.state == "won" else Look.BAD))
	var name := Look.label(Texts.of(facts.name), 18, _tint(i), Look.bold)
	name.custom_minimum_size.x = 170
	grid.add_child(name)
	_cells(grid, columns, [_histories[i][-1]], best)


## The numbers of a player or a team; the best one of all players is bold.
func _cells(grid: GridContainer, columns: Array, list: Array, best: Array) -> void:
	for i in columns.size():
		var column: Dictionary = columns[i]
		var words: PackedStringArray = []
		for part: Array in column.parts:
			if part[0] != "stock":
				var text := _words(part[2].call(list), column.format)
				words.append(Describe._tint(text, TINTS[part[0]]) if part[0] != "" else text)
		var value: float = column.parts[0][2].call(list)
		var is_best: bool = best.is_empty() or _players.size() > 1 and value > 0.0 and value >= best[i]
		var cell := Look.rich("[center]%s[/center]" % ("[b]%s[/b]" % " / ".join(words) if is_best else " / ".join(words)), 17)
		cell.autowrap_mode = TextServer.AUTOWRAP_OFF
		cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(cell)


func _tint(i: int) -> Color:
	var colour := Color(_players[i].colour)
	return colour.lightened(0.45) if colour.get_luminance() < 0.3 else colour


# Curves


## Two pictures side by side, each for any number of the tables.
func _show_charts() -> void:
	var charts: Array[Callable] = []
	var row := Look.row([], 18)
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	for number in 2:
		var chart := Chart.new()
		chart.size_flags_vertical = Control.SIZE_EXPAND_FILL
		chart.custom_minimum_size = Vector2(580, 420)
		var choices: Array[OptionButton] = []
		for i in 3:
			var choice := OptionButton.new()
			choice.focus_mode = Control.FOCUS_NONE
			choices.append(choice)
		for table in _tables:
			choices[0].add_item(Texts.of(table.title))
		var show := func() -> void: _draw_curves(chart, choices, _last_charts[number])
		charts.append(show)
		for i in 3:
			choices[i].item_selected.connect(func(at: int) -> void:
				_last_charts[number][i] = at
				for later in range(i + 1, 3):
					_last_charts[number][later] = 0
				show.call())
		var column := Look.column([Look.row(choices, 8), chart], 8)
		column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(column)
	_by_team.text = Texts.of("summary.by_team")
	_by_team.visible = not _teams.is_empty()
	_by_team.button_pressed = _last_by_team
	_by_team.focus_mode = Control.FOCUS_NONE
	_by_team.toggled.connect(func(on: bool) -> void:
		_last_by_team = on
		for show in charts:
			show.call())
	_tabs.add_child(Look.column([_by_team, row], 8))
	_tabs.set_tab_title(_tabs.get_tab_count() - 1, Texts.of("summary.charts"))
	for show in charts:
		show.call()


func _draw_curves(chart: Chart, choices: Array[OptionButton], at: Array) -> void:
	var table := _tables[at[0]]
	var column: Dictionary = table.columns[at[1]]
	choices[0].select(at[0])
	choices[1].clear()
	for other: Dictionary in table.columns:
		choices[1].add_item(Texts.of(other.title))
	choices[1].select(at[1])
	choices[2].clear()
	for part: Array in column.parts:
		choices[2].add_item(Texts.of(part[1]) if part[1] != "" else "")
	choices[2].select(at[2])
	choices[2].visible = column.parts.size() > 1
	var value: Callable = column.parts[at[2]][2]
	var groups: Array = []
	if _by_team.button_pressed and not _teams.is_empty():
		groups.assign(_teams)
		for i in _alone:
			groups.append([i])
	else:
		groups = range(_players.size()).map(func(i: int) -> Array: return [i])
	var lines: Array = []
	for group: Variant in groups:
		var members := Array(group)
		var points: PackedVector2Array = []
		for moment in _histories[members[0]].size():
			var list: Array = members.map(func(i: int) -> Dictionary: return _histories[i][mini(moment, _histories[i].size() - 1)])
			var height: float = value.call(list)
			points.append(Vector2(list[0].seconds, height if is_finite(height) else 0.0))
		lines.append({"name": ", ".join(members.map(func(i: int) -> String: return Texts.of(_players[i].name))), "colour": _tint(members[0]), "points": points})
	chart.format = func(number: float) -> String: return _words(number, column.format)
	chart.show_lines(lines)
