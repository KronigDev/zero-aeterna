class_name Cheats
extends RefCounted
## The codes of the original that can be typed into the chat, with whatever may follow them.

const RESOURCES := {"i want pizza": 0, "bring me my axe": 1, "i see a mountain here": 2, "your money or your life": 3}
const UNITS := {
	"iwanttopwnthem": [1, ["cart/hero_hamilcar", "cart/hero_hannibal", "cart/hero_maharbal", "pers/hero_cyrus_ii", "pers/hero_darius_i", "pers/hero_xerxes_i", "rome/hero_marcellus", "rome/hero_maximus", "rome/hero_scipio"]],
	"how do you turn this on?": [1, ["plane"]],
	"salad bowl": [13, ["athen/infantry_spearman_b", "brit/infantry_spearman_b", "cart/infantry_spearman_b", "gaul/infantry_spearman_b", "iber/infantry_spearman_b", "kush/infantry_spearman_b", "mace/infantry_pikeman_b", "maur/infantry_spearman_b", "pers/infantry_spearman_b", "ptol/infantry_pikeman_b", "rome/infantry_spearman_b", "sele/infantry_spearman_b", "spart/infantry_spearman_b"]],
}
const SIMPLE := {"TARDIS": "MostPopulation", "back to the future": "NextPhase", "i am too busy": "FastActions", "the hive master": "Housing", "jame jam": "RevealMap"}
const MUSIC := "retro me"
const TRACK := "0_8Bit_Bonus_Track.ogg"


## Carry out a code. Returns false if the text is none and has to be said like everything else.
static func run(text: String, session: Session) -> bool:
	var rules: Variant = JSON.parse_string(session.game.rules())
	if not session.may_order() or not (rules is Dictionary and rules.get("cheats", false)):
		return false
	var ids := Array(session.selection.packed())
	for code: String in SIMPLE:
		if text.begins_with(code):
			return _send(session, SIMPLE[code])
	for code: String in RESOURCES:
		if text.begins_with(code):
			return _with_number(text, code, 1000, session, func(amount: int) -> Variant: return {"Resource": [RESOURCES[code], amount]})
	for code: String in UNITS:
		if text.begins_with(code):
			var kinds: Array = UNITS[code][1].map(func(kind: String) -> String: return "units/" + kind)
			return _with_number(text, code, UNITS[code][0], session, func(count: int) -> Variant: return {"Create": {"building": ids[0] if not ids.is_empty() else null, "kinds": kinds, "count": count}})
	if text.begins_with("wololo"):
		return _with_number(text, "wololo", -1, session, func(player: int) -> Variant: return {"Convert": {"ids": ids, "player": player if player > -1 else null}})
	if text.begins_with("exodia"):
		return _with_number(text, "exodia", 2, session, func(player: int) -> Variant: return {"Defeat": player})
	if text.begins_with("gift from the gods"):
		return _with_number(text, "gift from the gods", 100000, session, func(amount: int) -> Variant: return {"Everything": amount})
	if text.begins_with("black death"):
		return _send(session, {"Kill": ids})
	if text.begins_with("brainiac"):
		var words := text.trim_prefix("brainiac").split(" ", false)
		if words.is_empty():
			return true
		if words[0].is_valid_int() and not ids.is_empty():
			return _send(session, {"ResearchNumber": {"building": ids[0], "number": words[0].to_int(), "upper": words.size() < 2 or words[1] != "bottom"}})
		return _send(session, {"Research": words[0]})
	if text.begins_with(MUSIC):
		var track := text.substr(MUSIC.length() + 1).strip_edges()
		Main.app.music.keep_to("" if track.to_lower() == "off" else track if track != "" else TRACK)
		return true
	return false


static func _send(session: Session, cheat: Variant) -> bool:
	session.orders.send({"Cheat": cheat})
	return true


static func _with_number(text: String, code: String, usual: int, session: Session, made: Callable) -> bool:
	var rest := text.substr(code.length() + 1).strip_edges()
	if rest != "" and not rest.is_valid_float():
		session.hud.log.say(Describe.bad(Texts.of("cheat.number")))
		return false
	return _send(session, made.call(int(rest.to_float()) if rest != "" else usual))
