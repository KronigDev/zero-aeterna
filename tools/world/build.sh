#!/bin/sh
# Builds everything that stands on the map: sh tools/world/build.sh [parts of names | join | missing | surfaces]
here=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)
blender="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
python="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"
mkdir -p "$here/../../.build/works" "$here/../../game/art/world"
work=$(cd "$here/../../.build/works" && pwd -W)
run() { "$blender" -b --factory-startup --python "$here/build.py" -- "$@" 2>&1 | grep -E "Error|line [0-9]|MADE|PACK|PROBLEM|MISSING|RECIPES" ; }
case "$1" in
  surfaces) shift; "$python" "$here/surfaces.py" "$here/../../game/art/world" "$@"; exit ;;
  join) ;;
  *) for i in 0 1 2 3; do run share $i 4 "$work" "$@" & done; wait ;;
esac
run join "$work" "$here/../../game/art/world"
timeout 300 "${GODOT:-E:/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}" --headless --path "$here/../../game" --script tools/marks.gd 2>&1 | grep -E "MARKS|ERROR"
