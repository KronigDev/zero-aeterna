class_name ChatCommands
extends RefCounted
## What begins with a slash in the chat: whom a message is for, who takes part, and what only the host may do.

const AIMS := {"/all": 0, "/allies": 100, "/enemies": 101, "/observers": 102}


## Carry out a command. Returns false if the text has to be said like everything else.
static func run(text: String, session: Session) -> bool:
	if not text.begins_with("/") or text.begins_with("/me "):
		return false
	var command := text.get_slice(" ", 0)
	var rest := text.substr(command.length()).strip_edges()
	var log: ChatLog = session.hud.log
	if AIMS.has(command):
		if rest != "":
			session.say(rest, AIMS[command])
		return true
	match command:
		"/msg":
			for number: int in range(1, session.game.player_count()):
				var name: String = Texts.of(session.game.player(number).name)
				if rest.to_lower().begins_with(name.to_lower() + " "):
					session.say(rest.substr(name.length()).strip_edges(), number)
			return true
		"/clear":
			log.clear()
			return true
		"/list":
			log.say(Texts.of("chat.here") % Describe.safe(", ".join(names(session))), null, "network")
			return true
		"/kick", "/ban", "/kickspecs", "/banspecs":
			if session.net == null or session.net.role != Net.Role.HOST:
				log.say(Describe.bad(Texts.of("chat.only_host")), null, "network")
				return true
			var everybody_watching := command.ends_with("specs")
			var ban := command.begins_with("/ban")
			for who: String in session.net.people.keys():
				var person: Dictionary = session.net.people[who]
				if who != session.net.my_id and (person.number <= 0 if everybody_watching else str(person.name).to_lower() == rest.to_lower()):
					if ban:
						session.net.ban(who)
					else:
						session.net.kick(who)
			return true
	return false


## Everybody who takes part or watches.
static func names(session: Session) -> PackedStringArray:
	var found: PackedStringArray = []
	if session.net:
		for person: Dictionary in session.net.people.values():
			if person.get("here", true):
				found.append(str(person.name))
	else:
		for number: int in range(1, session.game.player_count()):
			found.append(Texts.of(session.game.player(number).name))
	return found
