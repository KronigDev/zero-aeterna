#!/bin/sh
# Builds chariots, carts, siege engines and ships: sh tools/figures/machines.sh
# "moves": only the movements; "join": only pack; "missing": only pieces that were never built; names or parts of names: only these pieces.
here=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)
blender="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
python="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"
work=$here/../../.build/figures
mkdir -p "$work"
work=$(cd "$work" && pwd -W)
run() { "$blender" -b --factory-startup --python "$@" 2>&1 | grep -E "Error|line [0-9]|MADE|PACK" ; }
pieces() { for i in 0 1 2 3; do run "$here/machine_build.py" -- share $i 4 "$work" "$@" & done; wait ; }
moves() {
  names=$(cd "$here" && "$python" -c "import engine_teams, ship_teams; print(' '.join(t.name for t in [*engine_teams.TEAMS, *ship_teams.TEAMS]))" | tr -d '\r')
  for i in 0 1 2 3; do run "$here/beast_build.py" -- moves "$work" $(echo $names | tr ' ' '\n' | awk "NR % 4 == $i") & done; wait
}
case "$1" in
  join) ;;
  moves) moves ;;
  "") pieces; moves ;;
  missing) pieces $(cd "$here" && "$python" -c "import os, machines, engines, ships; print(' '.join(n for n in machines.MACHINES if not os.path.exists('$work/machine_' + n + '.npz')))" | tr -d '\r') ;;
  *) pieces "$@" ;;
esac
run "$here/machine_build.py" -- join 4 "$work" "$here/../../game/art/figures/machines.pack"
