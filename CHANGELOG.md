# Changelog

All notable changes to this project are written down in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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

[Unreleased]: https://github.com/niklask52t/zero-aeterna/compare/v1.0.0...dev
[1.0.0]: https://github.com/niklask52t/zero-aeterna/releases/tag/v1.0.0
