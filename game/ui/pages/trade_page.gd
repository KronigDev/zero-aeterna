class_name TradePage
extends Page
## Barter at the market and what the own traders bring home.

var _sell: Array[Slot] = []
var _buy: Array[Slot] = []
var _shares: Array[Label] = []
var _more: Array[Button] = []
var _less: Array[Button] = []
var _goods: Array[Slot] = []
var _chosen := 0
var _barter := VBoxContainer.new()
var _no_market := Look.label(Texts.of("barter.none"), 17, Look.MUTED)
var _traders := Look.rich("", 16)


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("trade.title"), Vector2(620, 0))
	body.add_child(Look.label(Texts.of("barter.title"), 20, Look.GOLD, Look.bold))
	body.add_child(_no_market)
	body.add_child(_barter)
	for side: Array in [["barter.sell", _sell], ["barter.buy", _buy]]:
		var row := Look.row([], 10)
		var name := Look.label(Texts.of(side[0]), 17)
		name.custom_minimum_size.x = 150
		row.add_child(name)
		for i in 4:
			var slot := Slot.new(62)
			slot.show_file("res_" + Describe.RESOURCES[i])
			slot.pressed.connect(_press.bind(side[1] == _buy, i))
			row.add_child(slot)
			(side[1] as Array).append(slot)
		_barter.add_child(row)
	var help := Look.rich(Describe.faint(Texts.of("barter.tip")), 15)
	help.custom_minimum_size.x = 560
	_barter.add_child(help)
	body.add_child(HSeparator.new())
	body.add_child(Look.label(Texts.of("trade.goods"), 20, Look.GOLD, Look.bold))
	var row := Look.row([], 26)
	for i in 4:
		var less := Look.button("−", _shift.bind(i, -5))
		var more := Look.button("+", _shift.bind(i, 5))
		var share := Look.label("", 18, Look.CREAM, Look.bold)
		share.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var good := Slot.new(62)
		good.show_file("res_" + Describe.RESOURCES[i])
		good.pressed.connect(_choose.bind(i))
		var column := Look.column([good, share, Look.row([less, more], 2)], 2)
		good.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		row.add_child(column)
		_goods.append(good)
		_shares.append(share)
		_less.append(less)
		_more.append(more)
	body.add_child(row)
	var words := Look.rich(Describe.faint(Texts.of("trade.goods.tip")), 15)
	words.custom_minimum_size.x = 560
	body.add_child(words)
	body.add_child(HSeparator.new())
	_traders.custom_minimum_size.x = 560
	body.add_child(_traders)


func _amount() -> int:
	return 500 if Hotkeys.pressed("mass_barter") else 100


func _press(buys: bool, at: int) -> void:
	if not buys:
		Supplement.selling = at
	elif at != Supplement.selling:
		session.orders.send({"Barter": {"sell": Supplement.selling, "buy": at, "amount": _amount()}})
	refresh()


func _choose(at: int) -> void:
	if Hotkeys.pressed("whole_trade"):
		var goods := [0, 0, 0, 0]
		goods[at] = 100
		session.orders.send({"TradingGoods": goods})
	_chosen = at
	refresh()


## Take from the chosen good or give to it.
func _shift(at: int, by: int) -> void:
	var goods: Array = Array(session.me().trading_goods)
	by = mini(by, goods[_chosen]) if by > 0 else -mini(-by, goods[at])
	goods[at] += by
	goods[_chosen] -= by
	session.orders.send({"TradingGoods": goods})


func refresh() -> void:
	if session.game.viewer() <= 0:
		return
	var me: Dictionary = session.me()
	var prices: Dictionary = session.game.prices()
	_no_market.visible = not me.can_barter
	_barter.visible = me.can_barter
	var amount := _amount()
	var sold := Supplement.selling
	for i in 4:
		_sell[i].chosen = i == sold
		_sell[i].count = "-%d" % amount
		_sell[i].show_file("res_" + Describe.RESOURCES[i], Slot.State.NORMAL if me.resources[i] >= amount else Slot.State.POOR)
		_buy[i].usable = i != sold and me.resources[sold] >= amount
		_buy[i].count = "+%d" % Supplement.gain_of(prices, sold, i, amount) if i != sold else ""
		_buy[i].show_file("res_" + Describe.RESOURCES[i], Slot.State.LOCKED if i == sold else Slot.State.NORMAL if me.resources[sold] >= amount else Slot.State.POOR)
		_shares[i].text = "%d %%" % me.trading_goods[i]
		_goods[i].chosen = i == _chosen
		_more[i].disabled = i == _chosen or me.trading_goods[_chosen] == 0
		_less[i].disabled = i == _chosen or me.trading_goods[i] == 0
	var counts := {"land": [0, 0], "ship": [0, 0]}
	for id: int in session.game.own("Trader", false):
		var facts: Dictionary = session.facts(id)
		var sort: Array = counts["ship" if "Ship" in facts.get("classes", PackedStringArray()) else "land"]
		sort[0] += 1
		sort[1] += int(facts.get("markets", PackedInt32Array()).size() < 2)
	var lines: PackedStringArray = []
	for name: String in counts:
		var text: String = Texts.of("trade.%s" % name) % (counts[name][0] - counts[name][1])
		if counts[name][1] > 0:
			text += "  " + Describe._tint(Texts.of("trade.idle") % counts[name][1], Look.WARN)
		lines.append(text)
	_traders.text = "\n".join(lines)
