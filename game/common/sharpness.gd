class_name Sharpness
extends Node
## Keeps the picture fluent on every graphics card: if the world takes too long to draw, it is drawn a little smaller and scaled up again.
## The interface always stays sharp. It only changes now and then, so that nobody notices it.

const STEPS: PackedFloat32Array = [1.0, 0.9, 0.8, 0.7, 0.6]
## So many lines at least are drawn. Only screens with very many of them get a still smaller step.
const FEWEST_LINES := 850.0
const LOOK := 1.5                                       ## Seconds between two looks.
const TOO_LONG := 15.4                                  ## Milliseconds: more than that and 60 pictures per second are lost.
const TO_SPARE := 11.5                                  ## What the next larger step may take at most.

static var now := 1.0
## Even the smallest step is too much: what costs a lot and is seen little is left out too.
static var frugal := false

var _spent := 0.0
var _frames := 0
var _since := 0.0
## So long it stays small after a larger step has turned out to be too much.
var _patience := 0.0
var _raised := 1000.0


## Only the automatic leaves something out, never a size that somebody has chosen.
static func saves() -> bool:
	return frugal and Settings.number("resolution") <= 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _process(delta: float) -> void:
	if Settings.number("resolution") > 0.0 or DisplayServer.get_name() == "headless":
		return
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	_since += delta
	_raised += delta
	_patience = maxf(_patience - delta, 0.0)
	# After a change the first pictures tell nothing.
	if _since < 0.3:
		return
	_spent += RenderingServer.viewport_get_measured_render_time_gpu(view)
	_frames += 1
	if _since < LOOK or _frames < 20:
		return
	var average := _spent / _frames
	var smallest := get_window().size.y * 0.5 >= FEWEST_LINES
	var last := STEPS.size() + int(smallest)
	var at := STEPS.find(now) + int(frugal) if now >= STEPS[-1] else last
	if average > TOO_LONG and at < last:
		if _raised < 20.0:
			_patience = 90.0
		# Two steps at once if it is far too slow.
		_use(at + (2 if average > TOO_LONG * 1.45 and at < last - 1 else 1))
	elif at > 0 and _patience <= 0.0 and average * pow(_scale(at - 1) / now, 2.0) < TO_SPARE:
		_raised = 0.0
		_use(at - 1)
	_spent = 0.0
	_frames = 0
	_since = 0.3


## The steps, then the last one without what can be left out, then half the size.
func _scale(step: int) -> float:
	return STEPS[mini(step, STEPS.size() - 1)] if step <= STEPS.size() else 0.5


func _use(step: int) -> void:
	now = _scale(step)
	var was := frugal
	frugal = step >= STEPS.size()
	if frugal != was:
		Display.apply(self)
	get_window().scaling_3d_scale = now
	_since = 0.0
