#!/bin/sh
# Lets all animals grow and packs them: sh tools/figures/beasts.sh
# Names of animals: only these grow and move again; "moves": only the movements of all; "teams": those of riders and teams; "join": only pack.
here=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)
blender="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
work=$here/../../.build/figures
mkdir -p "$work"
work=$(cd "$work" && pwd -W)
grow() { "$blender" -b --factory-startup --python "$here/beast_build.py" -- grow "$work" "$@" 2>&1 | grep -E "Error|line [0-9]|GROWN" | grep -v "GROWN" ; }
moves() { "$blender" -b --factory-startup --python "$here/beast_build.py" -- moves "$work" "$@" 2>&1 | grep -E "Error|line [0-9]" ; }
one="horse elephant_african cow bull zebu sanga deer gazelle goat sheep tuna wolf"
two="camel elephant_asian giraffe muskox wildebeest lion lioness tiger bear shark fox crocodile"
three="whale hippo rhino donkey zebra pig boar mastiff wolfhound walrus rabbit chicken gull"
teams() { moves rider.horse & moves rider.camel crew.elephant_african crew.elephant_asian & moves chariot.two chariot.four shoal & wait ; }
case "$1" in
  join) ;;
  "") grow $one & grow $two & grow $three & wait; moves $one & moves $two & moves $three & wait; teams ;;
  moves) moves $one & moves $two & moves $three & wait; teams ;;
  teams) teams ;;
  *) grow "$@"; moves "$@" ;;
esac
"$blender" -b --factory-startup --python "$here/beast_build.py" -- join "$work" "$here/../../game/art/figures/beasts.pack" "$here/../../game/art/figures/beasts" 2>&1 | grep -E "Error|PACK|line [0-9]"
