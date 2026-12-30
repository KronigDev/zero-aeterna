# Changelog

All notable changes to this project are written down in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.0] - 2026-12-30

An online lobby like that of the original, and the server for it.

### Added

- **Online lobby**: accounts without an e-mail address, chat with commands and private messages, a list of all matches with filters and details, buddies and people to ignore, invitations, profiles, a leaderboard, and ratings for matches of two. It stays within reach while a match is being set up or played, tells you about messages and buddies, and brings you back into a running match after a lost connection. The game comes without a server: enter the address of one under *Multiplayer* → *Lobby* → *Server*.
- **Matches over the internet without opening a port**: the lobby connects the computers directly, and passes the match on if both routers forbid that, even in the middle of it when a connection breaks.
- **Moderation**: mute, kick and ban with a time and a reason, remove lines and matches, reports from players, announcements, a subject for the lobby and a log.
- **Server of the lobby** for everybody who wants to run one: a small program for Linux, ARM and Windows with everything in it. See [docs/lobby-server.md](docs/lobby-server.md).
- The five tips of the original about playing online, and the lobby in the manual.
- The texts of the licences of all Rust libraries.

### Security

- Everything that other computers send is checked for its form, its size and how often it comes, before and after they are let in, and their texts cannot change the look of a page.
- The game notices when a host leaves out or invents orders of its player. Then a rated match does not count.
- The password of a match is not sent over the network any more, only a proof that somebody knows it, which is worth nothing for any other match.

### Changed

- Whoever wants to come back while the match is still being loaded gets in by itself as soon as it has begun.
- Matches between version 1.0 and 1.1 are not possible.

### Fixed

- Closing the game while a map or the scene behind the menu is being loaded does not end in a crash any more.
- The menu is there at once after a match over the network, and its scene does not stay away any more when two things end at the same moment.

## [1.0.0] - 2026-12-29

First public release: a complete new game that plays like 0 A.D. Release 28.

### Added

- **Simulation** written in Rust: fixed-point numbers, the same result on every computer, several cores at once and in its own thread, so that the picture never waits for the rules. It has all rules of the original: gathering, building, training, research, three phases, territory, capturing, garrisons, turrets, formations, stances, guards, patrols, healing, auras, trade, barter, tributes, diplomacy, ceasefire, spies, treasures, relics, wonders and all victory conditions.
- **All 15 civilisations** with their units, heroes, buildings and technologies.
- **New models for everything**, made in Blender 5.3: every civilisation has its own way of building, people with their own clothes and equipment, animals, ships, siege engines, plants and ground.
- **All maps of the original**: 84 random maps, all skirmishes, scenarios, tutorials and the campaign, plus the two new random maps *Fair Mainland* and *Alpine Passes*.
- **Computer opponents** that build up, attack, defend, trade and talk to their allies, with all levels and behaviours of the original.
- **Multiplayer** for up to eight people and their watchers, over the local network or an address, with password, chat, pause, coming back after a lost connection and automatic repair when a computer calculates something else.
- **Map editor** for terrain, textures, objects, players, light, weather and camera flights, with undo and a button to try the map.
- **Replays, saved matches, automatic saving, summary** with tables, team totals and curves.
- **Sound**: the original soundtrack and one new piece, 400 new sounds, 560 spoken sentences in eleven languages and sounds of the landscape.
- **Interface** in English and German with structure tree, encyclopaedia, manual, tips and keys that can all be changed.
- **Comfort** that players of the original know from mods, such as a production overview, a table of all players, a larger minimap, selection filters, automatic training that watches the stores, automatic scouting and templates for the match setup. Everything that changes the rules is off by default. See [docs/comfort-features.md](docs/comfort-features.md).
- **Outlines** of units behind buildings and trees, bars for health, capture, experience and supply, signs for ranks and auras.
- **Installer** for Windows.

### Fixed

- Mistakes of the original that are not repeated here, such as bonuses of heroes that never worked and people who get stuck at each other. See [docs/original-fixes.md](docs/original-fixes.md).

[Unreleased]: https://github.com/KronigDev/zero-aeterna/compare/v1.1.0...dev
[1.1.0]: https://github.com/KronigDev/zero-aeterna/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/KronigDev/zero-aeterna/releases/tag/v1.0.0
