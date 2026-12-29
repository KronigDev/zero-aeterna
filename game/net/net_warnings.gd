class_name NetWarnings
extends Label
## Tells during a match with others whose connection is bad or about to be lost.

const SLOW := 400
const SILENT := 2000

var _net: Net


func _init(net: Net) -> void:
	_net = net
	theme = Look.theme()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_theme_color_override("font_color", Look.WARN)
	add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	add_theme_constant_override("outline_size", 8)
	set_anchors_preset(Control.PRESET_TOP_RIGHT)
	grow_horizontal = Control.GROW_DIRECTION_BEGIN
	offset_right = -16
	offset_top = 64


func _process(_delta: float) -> void:
	var lines: PackedStringArray = []
	if _net.session and Settings.on("net_warnings"):
		_warn(lines, _net.silence(), int(_net.me().get("ping", 0)), Texts.of("net.the_host"))
		for person in _net.others():
			if person.here:
				_warn(lines, person.silent, person.ping, person.name)
	text = "\n".join(lines)


static func _warn(lines: PackedStringArray, silent: int, ping: int, name: String) -> void:
	if silent > SILENT:
		lines.append(Texts.of("net.breaking") % [name, ceili(silent / 1000.0)])
	elif ping > SLOW:
		lines.append(Texts.of("net.slow") % [name, ping])
