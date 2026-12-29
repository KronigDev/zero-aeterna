class_name Splash
extends CanvasLayer
## The picture that the system shows while the program starts, for as long as the menu needs to appear. Then it fades away.

const LASTS := 0.8

var _picture := TextureRect.new()


func _init() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	_picture.texture = load("res://art/ui/splash.png")
	_picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_picture)


func fade() -> void:
	# The first pictures of the menu take long; the fading would jump over them.
	for i in 3:
		await get_tree().process_frame
	var course := create_tween()
	course.tween_property(_picture, "modulate:a", 0.0, LASTS).set_trans(Tween.TRANS_SINE)
	course.tween_callback(queue_free)
