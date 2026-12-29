#!/bin/sh
# Builds all people for the game: sh tools/figures/build.sh  (add "sheet" to paint the sheet again as well)
here=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)
blender="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
work=${WORK:-$here/../../.build/figures}
mkdir -p "$work"
work=$(cd "$work" && pwd -W)
if [ "$1" = sheet ]; then "/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" "$here/people_sheet.py" "$here/../../game/art/figures"; fi
for i in 0 1 2 3; do
  "$blender" -b --python "$here/export.py" -- piece $i 4 "$work" 2>&1 | grep -E "Error|SHARE|line [0-9]|assert" &
done
wait
"$blender" -b --python "$here/export.py" -- join 4 "$work" "$here/../../game/art/figures/people.pack" "$here/../../art/people.blend" 2>&1 | grep -E "Error|PACK|COUNT|line [0-9]"
