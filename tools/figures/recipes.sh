#!/bin/sh
# Writes which pieces every unit has: sh tools/figures/recipes.sh [<expression of actors to print>]
here=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)
python="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"
for r in recipes recipes_beasts recipes_machines; do
  [ -f "$here/$r.py" ] && "$python" "$here/$r.py" "${ORIGINAL:-E:/0ad-modern/binaries/data/mods/public/art}" "$here/../../data/simulation/templates" "$here/../../game/art/figures/$r.json" "$@"
done
