class_name Completion
extends RefCounted
## The Tab key completes words in a text field, and pressed once more it takes the next one that fits.

var _line: LineEdit
var _words: Callable
## What was typed before the word was completed, and what was put in.
var _typed := ""
var _put := ""


## `words` returns everything that can be put in.
static func attach(line: LineEdit, words: Callable) -> void:
	var made := Completion.new()
	made._line = line
	made._words = words
	line.gui_input.connect(made._on_input)
	line.set_meta("completion", made)


func _on_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.keycode != KEY_TAB:
		return
	_line.accept_event()
	if _put == "" or not _line.text.ends_with(_put):
		_typed = _line.text
		_put = ""
	var begun := _typed.get_slice(" ", _typed.get_slice_count(" ") - 1)
	var fitting: PackedStringArray = []
	for word: String in _words.call():
		if begun != "" and word.to_lower().begins_with(begun.to_lower()):
			fitting.append(word)
	if fitting.is_empty():
		return
	_put = fitting[(fitting.find(_put) + 1) % fitting.size()]
	_line.text = _typed.left(_typed.length() - begun.length()) + _put
	_line.caret_column = _line.text.length()
