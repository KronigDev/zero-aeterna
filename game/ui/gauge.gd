class_name Gauge
extends Control
## Bar with several coloured parts and a text in the middle.

var parts: Array = []        # pairs of share and colour
var text := ""


func _init(height := 16.0) -> void:
	custom_minimum_size = Vector2(60, height)
	mouse_filter = Control.MOUSE_FILTER_PASS


func show_parts(new_parts: Array, new_text := "") -> void:
	if new_parts != parts or new_text != text:
		parts = new_parts
		text = new_text
		queue_redraw()


func _draw() -> void:
	var area := Rect2(Vector2.ZERO, size)
	draw_style_box(Look.flat(Color(0.02, 0.015, 0.01, 0.9), 3, Color(Look.BRONZE, 0.8), 0), area)
	var inside := area.grow(-2)
	var at := inside.position.x
	for part: Array in parts:
		var width: float = inside.size.x * clampf(part[0], 0.0, 1.0)
		if width < 0.5:
			continue
		var colour: Color = part[1]
		draw_rect(Rect2(at, inside.position.y, width, inside.size.y), colour)
		draw_rect(Rect2(at, inside.position.y, width, inside.size.y * 0.42), Color(1, 1, 1, 0.20))
		draw_rect(Rect2(at, inside.end.y - inside.size.y * 0.25, width, inside.size.y * 0.25), Color(0, 0, 0, 0.22))
		at += width
	if text != "":
		var height := int(minf(size.y * 0.92, 15))
		var wide := Look.bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, height).x
		var place := Vector2((size.x - wide) / 2, size.y / 2 + height * 0.34)
		draw_string_outline(Look.bold, place, text, HORIZONTAL_ALIGNMENT_LEFT, -1, height, 4, Color(0.04, 0.02, 0.01, 0.9))
		draw_string(Look.bold, place, text, HORIZONTAL_ALIGNMENT_LEFT, -1, height, Look.CREAM)
