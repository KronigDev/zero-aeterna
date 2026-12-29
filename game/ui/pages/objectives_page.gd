class_name ObjectivesPage
extends Page
## Rules of this match.


func _init(for_windows: Windows) -> void:
	super(for_windows, Texts.of("objectives.title"), Vector2(720, 0))
	var words := Look.rich("", 17)
	body.add_child(Page.scroll(words, 520))
	var players: Array[Dictionary] = []
	for number: int in session.game.player_count():
		players.append(session.game.player(number))
	words.text = MatchWords.describe(session.match_settings(), session.me().state, players)
