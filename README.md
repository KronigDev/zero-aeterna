<h1 align="center">Zero Aeterna</h1>

<p align="center">
  <b>Real-time strategy in the ancient world.</b><br>
  A completely new game that plays like <a href="https://play0ad.com">0 A.D.</a> Release 28 – new engine, new models, no lag.
</p>

<p align="center">
  <a href="https://github.com/KronigDev/zero-aeterna/releases/latest">Download for Windows</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="docs/licences.md">Licences</a>
</p>

![A town of the Athenians](docs/pictures/town.jpg)

You lead one of fifteen ancient civilisations. Send people out for food, wood, stone and metal, let a village grow into a
city, research, trade, make alliances, and conquer – with single soldiers, control groups and formations, just as you
know it from 0 A.D. The rules, values, maps and technologies are the same. Everything around them is written from scratch.

## What is in it

- **15 civilisations**, each with its own architecture, soldiers, heroes, ships and technologies
- **84 random maps** and all skirmishes, scenarios, tutorials and the campaign of the original, plus two new random maps
- **Computer opponents** with all levels and behaviours of the original
- **Multiplayer** for up to eight people and watchers, with coming back after a lost connection
- **Online lobby** with accounts, chat, buddies, a list of matches, ratings and moderation, on a server that you or a friend
  runs. Players do not have to change anything in their routers
- **Map editor**, replays, saved matches, a summary with curves, a structure tree and an encyclopaedia
- **The original soundtrack**, new sounds, and spoken answers in eleven languages
- **English and German**
- **Fast**: the rules run in a thread of their own, thousands of units are drawn with a few calls

| | |
|---|---|
| ![A battle in the desert](docs/pictures/battle.jpg) | ![A town of the Han](docs/pictures/han.jpg) |
| ![Winter in the Alps](docs/pictures/winter.jpg) | ![The interface](docs/pictures/interface.jpg) |

What works differently on purpose, because it is more comfortable, stands in
[docs/comfort-features.md](docs/comfort-features.md). Mistakes of the original that are fixed here stand in
[docs/original-fixes.md](docs/original-fixes.md).

## Play

1. Download the installer, `Zero.Aeterna.….Setup.exe`, from the [latest release](https://github.com/KronigDev/zero-aeterna/releases/latest).
2. Start it. Windows warns about unknown programs, because the installer is not signed: *More info* → *Run anyway*.
3. Choose *Learn to play* → *Tutorial* in the menu, or start a match right away.

You need Windows 10 or 11 (64 bit) and a graphics card with Vulkan 1.2. A GeForce GTX 1050 with 2 GB is enough for
60 pictures per second at 1920 × 1200. Matches, replays and settings are kept in `%APPDATA%\Zero Aeterna`.

For a match over the internet choose *Multiplayer* → *Lobby* and enter the address of a lobby server under *Server*. The
players find each other there, and the lobby connects them. The game comes without a server of its own, so somebody among you
has to [run one](#run-a-lobby-of-your-own). Without a lobby the host has to open UDP port
20595 in the router and tell the others the address.

## Run a lobby of your own

The server of the lobby is a small program for Linux, Docker or Windows that needs nothing else, and any computer that is
always on will do. How to set it up: [docs/lobby-server.md](docs/lobby-server.md). The players enter its address in the
game.

## Build it yourself

You need [Git LFS](https://git-lfs.com), [Rust](https://rustup.rs) 1.100 and [Godot](https://godotengine.org) 4.8
(the standard version, not .NET).

```sh
git lfs install
git clone https://github.com/KronigDev/zero-aeterna.git
cd zero-aeterna/rust && cargo build --release && cd ..
godot --headless --path game --import      # the first time twice, because Godot 4.8 crashes at the end of the very first import
godot --path game
```

The finished program and its installer (with [Inno Setup](https://jrsoftware.org/isinfo.php) 7), in Git Bash:

```sh
GODOT=/path/to/godot TEMPLATE=/path/to/windows_release_x86_64.exe INNO=/path/to/ISCC.exe sh tools/release/build.sh 1.1.0
```

### Tests

```sh
sh tools/test_sim.sh                 # the rules
cd rust && cargo test --release      # data, maps, computer opponents, bridge, lobby server
sh tools/test_lobby.sh .build/lobby  # two copies of the game play a rated match through a lobby on this computer
sh tools/check_scripts.sh            # all scripts of the interface
godot --headless --path game --script tests/crossing.gd  # two computers behind all kinds of routers
godot --headless --path game --script tests/hostile.gd   # players and hosts who do not keep to the rules
python tools/texts/check.py          # translations (ORIGINAL=folder with the source of 0 A.D.)
```

### Where things are

| Folder | Content |
|---|---|
| `rust/sim` | The rules: deterministic, fixed point, the same result on every computer |
| `rust/data` | Loads units, buildings, technologies and civilisations |
| `rust/maps` | Random maps |
| `rust/ai` | Computer opponents |
| `rust/bridge` | Connects all of it to Godot and draws the crowds |
| `rust/lobby` | Server of the online lobby |
| `game` | Godot project: graphics, sound, menus, network, editor |
| `data` | Values, maps and campaigns |
| `tools/world`, `tools/figures`, `tools/modelkit` | Build all models with Blender 5.3 (the results are already in `game/art`) |
| `tools/audio`, `tools/icons`, `tools/ground`, `tools/effects` | Make sounds, signs, ground and effects |
| `tools/release` | Program, installer and packages of the lobby server |

Development happens on `dev`; `main` holds the last released state.

## Origin and licences

The code is free software under the GPL 2.0 or later. Values, maps and texts come from 0 A.D. by Wildfire Games (GPL 2.0
or later), the soundtrack too (CC BY-SA 3.0). All parts and their licences: [docs/licences.md](docs/licences.md).

Zero Aeterna is a fan project. It is not made, endorsed or supported by Wildfire Games. If you like it, have a look at the
original and support it: [play0ad.com](https://play0ad.com).
