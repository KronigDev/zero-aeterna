class_name Spent
extends RefCounted
## How long the parts of the game take. Costs next to nothing while nobody looks at it.

static var measures := false
## For every part: the sum, the longest time and how often, in thousandths of a second.
static var parts := {}


static func begin() -> void:
	measures = true
	parts = {}


static func now() -> int:
	return Time.get_ticks_usec() if measures else 0


## A part is over that began at `since`. Returns the time, for the next part.
static func on(part: String, since: int) -> int:
	if not measures:
		return 0
	var time := Time.get_ticks_usec()
	var spent := (time - since) / 1000.0
	var entry: Array = parts.get_or_add(part, [0.0, 0.0, 0])
	entry[0] += spent
	entry[1] = maxf(entry[1], spent)
	entry[2] += 1
	return time


## Lines for `pictures` pictures, the most expensive part first.
static func report(pictures: int) -> PackedStringArray:
	var names := parts.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return parts[a][0] > parts[b][0])
	var lines: PackedStringArray = []
	for name: String in names:
		var entry: Array = parts[name]
		lines.append("%-22s %6.2f ms   %6.1f ms   %5d" % [name, entry[0] / maxi(pictures, 1), entry[1], entry[2]])
	return lines
