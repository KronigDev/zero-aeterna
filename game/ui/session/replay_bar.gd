class_name ReplayBar
extends PanelContainer
## The time of a recording: where it is, and a slider to go to any other moment.

var _hud: Hud
var _slider := HSlider.new()
var _time := Look.label("", 17, Look.CREAM, Look.bold)
var _play := Slot.new(38)
var _dragging := false


func _init(hud: Hud) -> void:
	_hud = hud
	add_theme_stylebox_override("panel", Look.frame("panel", 16, 10.0))
	set_anchors_preset(Control.PRESET_CENTER_TOP)
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	offset_top = 124
	mouse_filter = Control.MOUSE_FILTER_STOP
	_play.pressed.connect(func() -> void: _hud.session.pause(not _hud.session.game.paused))
	_slider.custom_minimum_size = Vector2(400, 24)
	_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_slider.max_value = maxf(_hud.session.game.length(), 1.0)
	_slider.step = 1.0
	_slider.focus_mode = Control.FOCUS_NONE
	_slider.drag_started.connect(func() -> void: _dragging = true)
	_slider.drag_ended.connect(func(_changed: bool) -> void:
		_dragging = false
		_hud.session.jump(_slider.value))
	_time.custom_minimum_size.x = 128
	_time.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var back := Slot.new(38)
	back.show_sign("back")
	back.pressed.connect(func() -> void: _hud.session.jump(_hud.session.game.shown_seconds() - 30.0))
	Tips.attach(back, Texts.of("replay.back"))
	add_child(Look.row([_play, back, _slider, _time], 10))


func _process(_delta: float) -> void:
	var game: Node = _hud.session.game
	var now: float = _slider.value if _dragging else game.shown_seconds()
	if not _dragging:
		_slider.set_value_no_signal(now)
	_time.text = "%s / %s" % [Texts.clock(now), Texts.clock(game.length())]
	_time.modulate = Look.GOLD if game.jumping() else Color.WHITE
	_play.show_sign("play" if game.paused else "pause")
