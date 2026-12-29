#!/bin/sh
# Several copies of the game without pictures, each with its own steps (see tests/pictures.gd):
# tools/together.sh <folder for the reports> <name> <steps> [<name> <steps> ...]
folder=$1; shift
mkdir -p "$folder"
names=""
while [ $# -gt 1 ]; do
    names="$names $1"
    timeout "${LIMIT:-90}" "${GODOT:-/e/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}" --headless --path "$(dirname "$0")/../game" -- --pictures="$folder" "--do=$2" > "$folder/$1.txt" 2>&1 &
    shift 2
done
wait
for name in $names; do
    echo "== $name"
    grep -vE '^$|WASAPI|BUG: Unreferenced|string_name.cpp|leaked|Pages in use|paged_allocator|godot-rust|Godot Engine v|PDB|at: (cleanup|_free_rids|unref)|MUSIC|ObjectDB|resources still' "$folder/$name.txt" | head -"${LINES_MAX:-60}"
done
