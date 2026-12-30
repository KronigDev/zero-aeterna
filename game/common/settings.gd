class_name Settings
extends RefCounted
## What the player has chosen, kept between games.

const PATH := "user://settings.json"
const DEFAULTS := {
	"language": "", "player_name": "", "music": 0.6, "sounds": 0.8, "voices": 0.8, "ambience": 0.5, "interface_sounds": 0.7, "volume": 1.0,
	"fullscreen": true, "vsync": true, "shadows": 2, "detail": 1.0, "antialiasing": 1, "fps_limit": 0, "scale": 1.0, "resolution": 0.0, "glow": true, "water": true, "particles": 1.0,
	"brightness": 1.0, "menu_fps": 60,
	"scroll_speed": 1.0, "turn_speed": 1.0, "zoom_speed": 1.0, "drag_speed": 1.0, "drag_inverted": false, "edge_scrolling": true, "zoom_to_mouse": true, "smooth_camera": true, "keep_mouse": true,
	"batch_size": 5, "batch_scroll": 1.0, "health_bars": 0, "drag_distance": 4, "snap": false, "default_formation": "special/formations/box", "formation_only_for_walking": true, "whole_formations": true,
	"attack_range": true, "aura_range": true, "heal_range": true, "wounded_below": 0.33, "respect_population": true, "confirm_delete": true,
	"notify_attack": true, "notify_tribute": true, "notify_barter": true, "notify_research": true, "notify_flare": "always", "notify_phase": "completed", "chat_times": true, "nick_sound": true, "join_sound": true, "flare_seconds": 6.0,
	"show_rank": true, "show_experience": true, "silhouettes": true, "tooltips_detailed": true, "names": 0, "tooltip_order": 0, "show_ceasefire": true,
	"colour_self": "153795", "colour_ally": "56b41f", "colour_neutral": "e7c805", "colour_enemy": "961414", "map_turns": true, "map_signs": true, "show_time": true, "show_clock": false, "show_fps": false, "most_corpses": 200, "hotkeys": {},
	"pause_in_background": true, "autosave": 5, "computer_level": 3, "computer_behaviour": "random", "keep_setup": true, "setup": {}, "templates": {}, "campaign": "", "welcomed": false, "menu_scene": true, "tips": true, "one_group": true,
	"map_size": 1.0, "hero_size": 1.0, "panel_place": "middle", "player_table": false, "idle_buildings": 0, "smart_training": false, "training_reserve": 0.0, "decorations": true, "view_distance": 200.0,
	"net_key": "", "net_port": 20595, "net_join_port": 20595, "net_address": "", "net_assign": "everyone", "net_late": "everyone", "net_watchers": 8, "net_lag": -1, "net_warnings": true, "setup_online": {},
	"lobby_server": "", "lobby_name": "", "lobby_remember": true, "lobby_logins": {}, "lobby_certificates": {}, "lobby_reports": [], "lobby_history": 50, "lobby_joins": false, "lobby_rating": false, "lobby_buddy_notice": true, "lobby_auto_away": 10,
}

static var _values := {}
static var _loaded := false


static func _load() -> void:
	_loaded = true
	_values = DEFAULTS.duplicate(true)
	var stored: Variant = JSON.parse_string(FileAccess.get_file_as_string(PATH)) if FileAccess.file_exists(PATH) else null
	if stored is Dictionary:
		if not stored.has("format"):                     # written before the resolution could be automatic
			stored.erase("resolution")
		stored.erase("format")
		_values.merge(stored, true)


static func value(name: String) -> Variant:
	if not _loaded:
		_load()
	return _values.get(name)


static func number(name: String) -> float:
	return float(value(name))


static func on(name: String) -> bool:
	return bool(value(name))


static func table(name: String) -> Dictionary:
	var found: Variant = value(name)
	return (found as Dictionary).duplicate(true) if found is Dictionary else {}


static func put(name: String, new_value: Variant) -> void:
	if not _loaded:
		_load()
	_values[name] = new_value
	# A test run never changes what the player has chosen.
	if Main.app and Main.app.testing():
		return
	var file := FileAccess.open(PATH, FileAccess.WRITE)
	if file:
		# Only what differs, so that better defaults of a new version reach everybody.
		var own := {"format": 2}
		for key: String in _values:
			if not DEFAULTS.has(key) or str(_values[key]) != str(DEFAULTS[key]):
				own[key] = _values[key]
		file.store_string(JSON.stringify(own, "\t"))
