class_name Describe
extends RefCounted
## Puts what the simulation knows about units, buildings and technologies into words.

const RESOURCES: PackedStringArray = ["food", "wood", "stone", "metal"]
const DAMAGES: PackedStringArray = ["Hack", "Pierce", "Crush", "Fire", "Poison"]
const RANKS: PackedStringArray = ["Basic", "Advanced", "Elite", "Hero"]


## Words that somebody has written, so that they cannot change how the text looks.
static func safe(text: String) -> String:
	return text.replace("[", "[lb]")


static func _tint(text: String, colour: Color) -> String:
	return "[color=#%s]%s[/color]" % [colour.to_html(false), text]


static func good(text: String) -> String:
	return _tint(text, Look.GOOD)


static func bad(text: String) -> String:
	return _tint(text, Look.BAD)


static func faint(text: String) -> String:
	return _tint(text, Look.MUTED)


static func label(key: String) -> String:
	return "[b]%s[/b] " % _tint(Texts.of(key), Look.GOLD)


## Some auras have no name of their own, only that of their file.
static func aura_name(aura: Dictionary) -> String:
	return "" if aura.name == "" or "/" in aura.name else label(aura.name)


## The name that is shown first and the other one, or none; which is which is up to the player.
static func names(facts: Dictionary) -> PackedStringArray:
	var generic := Texts.of(facts.get("generic", ""))
	var specific: String = facts.get("specific", "")
	if specific == "" or specific == facts.get("generic", ""):
		return [generic, ""]
	if generic == "":
		return [specific, ""]
	return PackedStringArray([[specific, generic], [generic, specific], [specific, ""], [generic, ""]][int(Settings.number("names"))])


static func heading(facts: Dictionary, key := "") -> String:
	var both := names(facts)
	var text := "[font_size=20][b]%s[/b][/font_size]" % _tint(both[0], Look.GOLD)
	if both[1] != "":
		text += "  [i]%s[/i]" % faint(both[1])
	if key != "":
		text += "   " + key_text(key)
	return text


## The key of an action in brackets, or nothing if it has none.
static func key_text(action: String) -> String:
	var shown := Hotkeys.label(action)
	return _tint("[lb]%s[rb]" % shown, Look.WARN) if shown != "" else ""


## Title, explanation and key of a button.
static func command(key: String, action := "") -> String:
	var text := "[b]%s[/b]" % _tint(Texts.of(key), Look.GOLD)
	if action != "":
		text += "   " + key_text(action)
	var more := Texts.of(key + ".tip")
	return text + "\n" + more if more != key + ".tip" else text


static func classes(facts: Dictionary) -> String:
	var shown: PackedStringArray = []
	for name: String in facts.get("visible_classes", PackedStringArray()):
		shown.append(Texts.of(name))
	return "[i]%s[/i]" % faint(", ".join(shown)) if not shown.is_empty() else ""


static func amount(value: float) -> String:
	return Texts.number(value, 0 if absf(value - roundf(value)) < 0.05 else 1)


## Price with signs; what is lacking is red.
static func price(cost: PackedFloat32Array, have := PackedFloat32Array(), population := 0, seconds := 0.0) -> String:
	var parts: PackedStringArray = []
	for i in cost.size():
		if cost[i] > 0.0:
			var text := str(ceili(cost[i]))
			if i < have.size() and have[i] < cost[i]:
				text = bad(text)
			parts.append("%s %s" % [Pictures.tag(RESOURCES[i], 22), text])
	if population > 0:
		parts.append("%s %d" % [Pictures.tag("population", 22), population])
	if seconds > 0.0:
		parts.append("%s %s" % [Pictures.tag("time", 20), Texts.of("seconds") % Texts.number(seconds)])
	return "   ".join(parts)


static func lacking(cost: PackedFloat32Array, have: PackedFloat32Array) -> String:
	var parts: PackedStringArray = []
	for i in cost.size():
		if have[i] < cost[i]:
			parts.append("%s %d" % [Pictures.tag(RESOURCES[i], 20), ceili(cost[i] - have[i])])
	return bad(Texts.of("price.lacking")) + " " + "  ".join(parts) if not parts.is_empty() else ""


static func requirements(list: Array) -> String:
	var parts: PackedStringArray = []
	for wanted: Dictionary in list:
		if wanted.met:
			continue
		if wanted.what == "technology":
			parts.append(Texts.of("needs.technology") % Texts.of(wanted.title))
		else:
			parts.append(Texts.of("needs." + wanted.what) % [wanted.have, wanted.need, Texts.of(wanted.name)])
	return bad("\n".join(parts)) if not parts.is_empty() else ""


static func limit(facts: Dictionary) -> String:
	var lines: PackedStringArray = []
	var sort: Dictionary = facts.get("limit", {})
	if not sort.is_empty():
		var text: String = Texts.of("limit.now") % [sort.have, sort.most]
		lines.append(bad(text) if sort.have >= sort.most else faint(text))
	var match_limit: Dictionary = facts.get("match_limit", {})
	if not match_limit.is_empty():
		var text: String = Texts.of("limit.match") % [match_limit.have, match_limit.most]
		lines.append(bad(text) if match_limit.have >= match_limit.most else faint(text))
	return "\n".join(lines)


static func _damage(damage: Dictionary) -> PackedStringArray:
	var parts: PackedStringArray = []
	for name in DAMAGES:
		if damage.has(name):
			parts.append("%s %s" % [amount(damage[name]), faint(Texts.of(name))])
	return parts


static func effect(facts: Dictionary) -> String:
	var parts := _damage(facts.get("damage", {}))
	if facts.get("capture", 0.0) > 0.0:
		parts.append("%s %s" % [amount(facts.capture), faint(Texts.of("Capture"))])
	for status: Dictionary in facts.get("statuses", []):
		parts.append("%s (%s, %s)" % [Texts.of(status.name), " + ".join(_damage(status.damage)), Texts.of("seconds") % amount(status.seconds)])
	return " + ".join(parts)


static func attack(facts: Dictionary) -> String:
	var title: String = Texts.of(facts.name) if facts.get("name", "") != "" else Texts.of("attack." + facts.form)
	var text := "%s%s" % [label(title), effect(facts)]
	if facts.form != "slaughter":
		text += " " + faint(Texts.of("attack.every") % Texts.number(facts.repeat, 2))
	if facts.form == "ranged":
		text += ", " + (Texts.of("attack.range") % ("%s–%s" % [amount(facts.min), amount(facts.max)] if facts.min > 0.0 else amount(facts.max)))
		if facts.has("spread"):
			text += ", " + (Texts.of("attack.spread") % amount(facts.spread))
	if facts.has("splash"):
		text += "\n    " + faint(Texts.of("attack.splash") % amount(facts.splash.range)) + " " + effect(facts.splash)
	var bonuses: PackedStringArray = []
	for bonus: Dictionary in facts.get("bonuses", []):
		bonuses.append("%s× %s" % [amount(bonus.factor), class_words(bonus.classes)])
	if not bonuses.is_empty():
		text += "\n    " + good(", ".join(bonuses))
	return text


## "Infantry+Melee !Hero" as words.
static func class_words(list: String) -> String:
	var parts: PackedStringArray = []
	for group in list.split(" ", false):
		var words: PackedStringArray = []
		for name in group.split("+", false):
			words.append(Texts.of("not") % Texts.of(name.trim_prefix("!")) if name.begins_with("!") else Texts.of(name))
		parts.append(" ".join(words))
	return ", ".join(parts)


static func attacks(facts: Dictionary) -> String:
	var lines: PackedStringArray = []
	for one: Dictionary in facts.get("attacks", []):
		if one.form != "slaughter":
			lines.append(attack(one))
	return "\n".join(lines)


## Every level of armour lets through nine tenths of what the level before did.
static func resistance(facts: Dictionary) -> String:
	var shield: Dictionary = facts.get("resistance", {})
	var parts: PackedStringArray = []
	for name in DAMAGES:
		if shield.get("damage", {}).has(name):
			var level: float = shield.damage[name]
			parts.append("%s %s %s" % [amount(level), faint(Texts.of(name)), faint("(%d %%)" % roundi((1.0 - pow(0.9, level)) * 100))])
	if shield.get("capture", 0.0) > 0.0:
		parts.append("%s %s" % [amount(shield.capture), faint(Texts.of("Capture"))])
	return label("resistance") + ", ".join(parts) if not parts.is_empty() else ""


static func gathering(facts: Dictionary) -> String:
	var rates: Dictionary = facts.get("gather_rates", {})
	var parts: PackedStringArray = []
	for name: String in rates:
		if rates[name] > 0.0:
			var both := name.split(".")
			parts.append("%s %s %s" % [Pictures.tag(both[0], 18), Texts.number(rates[name], 2), faint(Texts.of("detail." + both[1]))])
	return label("gathering") + ", ".join(parts) if not parts.is_empty() else ""


## Everything about how good somebody is at something.
static func values(facts: Dictionary) -> PackedStringArray:
	var lines: PackedStringArray = []
	if facts.has("max_health"):
		var text := label("health") + amount(facts.max_health)
		if facts.get("regeneration", 0.0) > 0.0:
			text += faint("  (+%s/s)" % Texts.number(facts.regeneration))
		lines.append(text)
	for text: String in [attacks(facts), resistance(facts)]:
		if text != "":
			lines.append(text)
	if facts.has("heal"):
		lines.append(label("heal") + Texts.of("heal.how") % [amount(facts.heal.health), Texts.number(facts.heal.interval), amount(facts.heal.range)])
	if facts.has("arrows"):
		lines.append(label("arrows") + Texts.of("arrows.how") % [facts.arrows.default, class_words(facts.arrows.soldiers)])
	if facts.has("walk_speed"):
		lines.append(label("speed") + Texts.of("speed.how") % [amount(facts.walk_speed), amount(facts.run_speed)])
	if facts.has("vision"):
		lines.append(label("vision") + "%s m" % amount(facts.vision))
	if facts.has("garrison"):
		lines.append(label("garrison") + Texts.of("garrison.how") % [amount(facts.garrison.max), class_words(facts.garrison.accepts)])
		if facts.garrison.heal > 0.0:
			lines[-1] += ", " + Texts.of("garrison.heal") % amount(facts.garrison.heal)
	if facts.get("turrets", 0) > 0:
		lines.append(label("turrets") + str(facts.turrets))
	if facts.get("population_bonus", 0) > 0:
		lines.append(label("population.bonus") + "+%d" % facts.population_bonus)
	if facts.has("territory"):
		lines.append(label("territory") + "%s m" % amount(facts.territory.radius))
	var gathers := gathering(facts)
	if gathers != "":
		lines.append(gathers)
	if facts.has("accepts"):
		var signs: PackedStringArray = []
		for name: String in facts.accepts:
			signs.append(Pictures.tag(name, 20))
		lines.append(label("dropsite") + " ".join(signs))
	if facts.has("trickle"):
		lines.append(label("trickle") + Texts.of("trickle.how") % [price(facts.trickle.rates), Texts.number(facts.trickle.interval)])
	var loot: PackedFloat32Array = facts.get("loot", PackedFloat32Array())
	var worth := price(loot)
	if worth != "" or facts.get("experience", 0.0) > 0.0:
		lines.append(label("loot") + worth + (("   %s " % Pictures.tag("experience", 18)) + amount(facts.experience) if facts.get("experience", 0.0) > 0.0 else ""))
	return lines


static func auras(facts: Dictionary) -> PackedStringArray:
	var lines: PackedStringArray = []
	for aura: Dictionary in facts.get("auras", []):
		var text := aura_name(aura) + Texts.of(aura.description)
		if aura.radius > 0:
			text += " " + faint(Texts.of("aura.radius") % aura.radius)
		lines.append(text)
	return lines


## Text for a button that trains or builds something. `money` is what the player has.
static func kind(facts: Dictionary, cost: PackedFloat32Array, seconds: float, money: PackedFloat32Array, key := "", many := 1) -> String:
	var lines: PackedStringArray = [heading(facts, key)]
	if many > 1:
		lines[0] = "[font_size=20][b]%d×[/b][/font_size] " % many + lines[0]
	lines.append(classes(facts))
	if facts.get("tooltip", "") != "":
		lines.append(Texts.of(facts.tooltip))
	lines.append_array(auras(facts))
	lines.append(price(cost, money, facts.get("population", 0) * many, seconds))
	lines.append(requirements(facts.get("requirements", [])))
	lines.append(limit(facts))
	lines.append(lacking(cost, money))
	if Settings.on("tooltips_detailed"):
		lines.append_array(values(facts))
	return tidy(lines)


static func technology(facts: Dictionary, money: PackedFloat32Array) -> String:
	var lines: PackedStringArray = [heading(facts)]
	if facts.description != "":
		lines.append("[i]%s[/i]" % faint(Texts.of(facts.description)))
	if facts.tooltip != "":
		lines.append(Texts.of(facts.tooltip))
	lines.append(price(facts.cost, money, 0, facts.time))
	if not facts.met and not facts.researched:
		if facts.requirement_text != "":
			lines.append(bad(Texts.of(facts.requirement_text)))
		lines.append(requirements(facts.requirements))
	lines.append(lacking(facts.cost, money))
	return tidy(lines)


static func tidy(lines: PackedStringArray) -> String:
	var kept: PackedStringArray = []
	for line in lines:
		if line.strip_edges() != "":
			kept.append(line)
	return "\n".join(kept)
