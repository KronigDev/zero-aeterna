class_name Loading
extends Control
## What one sees while a match is prepared: the map, a tip and how far it is.

var _bar := ProgressBar.new()
var _step := Look.label("", 17, Look.MUTED)
var _wanted := 0.0


func _init(map: String, title: String) -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Look.theme()
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dark := ColorRect.new()
	dark.set_anchors_preset(Control.PRESET_FULL_RECT)
	dark.color = Color("120d09")
	add_child(dark)
	var view := TextureRect.new()
	view.set_anchors_preset(Control.PRESET_FULL_RECT)
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	view.texture = Maps.preview(map) if map != "" else null
	view.modulate = Color(0.55, 0.5, 0.45, 0.35)
	add_child(view)
	var middle := CenterContainer.new()
	middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(middle)
	var panel := PanelContainer.new()
	middle.add_child(panel)
	var heading := Look.title(title, 32)
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_bar.show_percentage = false
	_bar.custom_minimum_size.y = 14
	_bar.max_value = 100
	_step.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var parts: Array = [heading]
	if Settings.on("tips"):
		parts.append(TipCard.new())
	parts.append_array([_step, _bar])
	panel.add_child(Look.column(parts, 14))


func show_step(share: float, text: String) -> void:
	_wanted = share
	_step.text = Texts.of(text)


func _process(delta: float) -> void:
	_bar.value = lerpf(_bar.value, _wanted, minf(delta * 9.0, 1.0))


## Fade out and disappear.
func finish() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fade := create_tween()
	fade.tween_property(self, "modulate:a", 0.0, 0.45)
	fade.tween_callback(queue_free)
