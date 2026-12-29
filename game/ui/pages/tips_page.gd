class_name TipsPage
extends Page
## Tips to leaf through.

var _card := TipCard.new(true)


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("menu.tips"), Vector2(860, 0))
	body.add_child(_card)


func on_key(name: String) -> bool:
	if name in ["item.next", "tab.next", "item.previous", "tab.previous"]:
		_card.turn(1 if name.ends_with("next") else -1)
		return true
	return false
