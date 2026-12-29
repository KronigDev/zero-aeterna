#!/bin/sh
# Compile all scripts and shaders of the game and print what is wrong with them.
"${GODOT:-/e/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}" --headless --path "$(dirname "$0")/../game" --script tests/all_scripts.gd 2>&1 | grep -E "Parse Error|Compile Error: [^F]|SHADER ERROR|BROKEN|SCRIPTS" -A1 | grep -v "^--" | sort -u
