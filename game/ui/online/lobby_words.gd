class_name LobbyWords
extends RefCounted
## How names, times and lines of the lobby look.

const STATES := {"online": Color("a5d273"), "away": Color("f5bd55"), "playing": Color("ff7d63"), "offline": Color("8a7b64")}
## Colours of matches: open, somebody is missing, running, made with another version.
const MATCHES := {"open": Color("a5d273"), "waiting": Color("f5bd55"), "running": Color("ff9b83"), "strange": Color("8a7b64")}


static var _signs := {}
static var _name_rule: RegEx


## A round spot or a star in a colour.
static func sign(colour: Color, star := false) -> Texture2D:
	var name := "%s%s" % [colour.to_html(false), star]
	if not _signs.has(name):
		var size := 48
		var image := Image.create_empty(size, size, true, Image.FORMAT_RGBA8)
		for y in size:
			for x in size:
				var at := Vector2(x + 0.5, y + 0.5) - Vector2(size, size) / 2.0
				var room := size * 0.46
				if star:
					# Distance between the tips and the notches of a star with five points.
					var turn := fposmod(at.angle() + PI / 2, TAU / 5) / (TAU / 5)
					var share := absf(turn - 0.5) * 2.0
					room = size * 0.49 * 0.42 / (0.42 + (1.0 - 0.42) * (1.0 - share)) if share < 1.0 else room
				image.set_pixel(x, y, Color(colour.lightened(0.15 - at.y / size * 0.4), clampf(room - at.length() + 0.5, 0.0, 1.0)))
		image.generate_mipmaps()
		_signs[name] = ImageTexture.create_from_image(image)
	return _signs[name]


## Every name has its own colour, and all of them can be read on a dark ground.
static func colour_of(name: String) -> Color:
	var number := name.to_lower().hash()
	return Color.from_ok_hsl(float(number % 360) / 360.0, 0.55 + float(number / 360 % 40) / 100.0, 0.74 + float(number / 14400 % 10) / 100.0)


static func safe(text: String) -> String:
	return Describe.safe(text)


## A name that can be clicked. `line` is the number of the line that somebody wrote.
static func name_tag(name: String, role := 0, line := -1) -> String:
	# A match shows names as its host tells them, and only those of accounts can be clicked.
	if not is_name(name):
		return "[b]%s[/b]" % safe(name)
	return "[url=%s][color=#%s][b]%s%s[/b][/color][/url]" % [name if line < 0 else "%s:%d" % [name, line], colour_of(name).to_html(false), "@" if role > 0 else "", safe(name)]


## Whether the server would take this as the name of an account.
static func is_name(name: String) -> bool:
	if _name_rule == null:
		_name_rule = RegEx.create_from_string("^[A-Za-z0-9._-]{3,20}$")
	return _name_rule.search(name) != null


static func rating(value: Variant) -> String:
	return str(int(value)) if value != null else "–"


## Day and time of a moment, in the time of this computer.
static func moment(seconds: int, only_day := false) -> String:
	var here := Time.get_datetime_dict_from_unix_time(seconds + int(Time.get_time_zone_from_system().bias) * 60)
	var day: String = ("%02d.%02d.%d" if Texts.german() else "%04d-%02d-%02d") % ([here.day, here.month, here.year] if Texts.german() else [here.year, here.month, here.day])
	return day if only_day else "%s %02d:%02d" % [day, here.hour, here.minute]


static func clock(seconds: int) -> String:
	var here := Time.get_datetime_dict_from_unix_time(seconds + int(Time.get_time_zone_from_system().bias) * 60)
	return "%02d:%02d" % [here.hour, here.minute]


static func reason(text: String) -> String:
	return "" if text == "" else " " + Texts.of("lobby.reason") % safe(Texts.of("lobby.reason.words") if text == "words" else text)


## The few signs that the papers of the server use.
static func from_markdown(text: String) -> String:
	var made := safe(text)
	made = RegEx.create_from_string("(?m)^# (.*)$").sub(made, "[font_size=26][color=#%s]$1[/color][/font_size]" % Look.GOLD.to_html(false), true)
	return RegEx.create_from_string("\\*\\*(.+?)\\*\\*").sub(made, "[b]$1[/b]", true)


## A line of the chat as rich text, or "" for one that is not shown.
static func line(online: Online, line: Dictionary) -> String:
	var name := str(line.get("from", line.get("name", "")))
	var tag := name_tag(name, int(online.person(name).get("role", 0)), int(line.get("line", -1))) if name != "" else ""
	var by: String = str(line.get("by", ""))
	var text := ""
	match line.kind:
		"said":
			if online.is_ignored(name):
				return ""
			var words := safe(line.text)
			if not online.is_me(name) and online.my_name() != "" and mentions(line.text, online.my_name()):
				words = "[bgcolor=#5a3510]%s[/bgcolor]" % words
			text = "* %s %s" % [tag, words] if line.get("me", false) else "%s: %s" % [tag, words]
		"announce":
			text = "[color=#%s][b]%s[/b] %s[/color]" % [Look.GOLD.to_html(false), Texts.of("lobby.announcement"), safe(line.text)]
		"whisper":
			var out := online.is_me(name)
			text = "[i][color=#d7b6ff]%s[/color] %s[/i]" % [Texts.of("lobby.whisper.to" if out else "lobby.whisper.from") % name_tag(line.to if out else name), safe(line.text)]
		"came", "left":
			if not Settings.on("lobby_joins") and not online.is_buddy(name):
				return ""
			text = Describe.faint(Texts.of("lobby." + line.kind) % tag)
		"back":
			text = Describe.faint(Texts.of("lobby.back_again"))
		"subject":
			text = Describe.faint(Texts.of("lobby.new_subject") % safe(line.text))
		"note":
			text = line.text
		"event":
			text = "[color=#%s]%s[/color]" % [Look.WARN.to_html(false), safe(Texts.of("lobby.event." + str(line.what))).replace("%s", safe(name)) + reason(line.text)]
		"complaint":
			text = "[color=#%s]%s[/color]" % [Look.BAD.to_html(false), Texts.of("lobby.complaint") % [safe(by), safe(name), safe(line.text)]]
		"void":
			text = Describe.faint(safe(Texts.of("lobby.void." + str(line.why))))
		"rated":
			var side := func(s: Dictionary) -> String: return "%s (%d → %d)" % [name_tag(s.name), s.before, int(s.before) + int(s.change)]
			text = "[color=#%s]%s[/color]" % [Look.GOLD.to_html(false), Texts.of("lobby.rated") % [side.call(line.winner), side.call(line.loser)]]
	if text != "" and Settings.on("chat_times"):
		text = Describe.faint("[lb]%s[rb] " % clock(line.at)) + text
	return text


static func mentions(text: String, name: String) -> bool:
	return RegEx.create_from_string("(?i)(^|[^\\w.-])%s($|[^\\w-])" % name.replace(".", "\\.").replace("-", "\\-")).search(text) != null
