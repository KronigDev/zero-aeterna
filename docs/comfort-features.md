# Comfort features built into the game

Ideas collected on 2026-12-28 from the mods at https://mod.io/g/0ad and the README of AutoCiv.
Only the ideas are used, all code is written new. New civilisations and total conversions are left out.
Everything that changes the rules is an option in the match setup and is off by default, so the standard match stays 1:1.

## Interface
- [x] Large, scalable minimap, can be enlarged for a moment with a key (Bigger Minimap, Better UI, AutoCiv): Setting "map_size", hold Alt+M
- [x] Larger hero and relic portraits (Bigger Minimap, Better UI)
- [x] Statistics overlay for all visible players (AutoCiv, ModernGUI): For players only their own values and those of allies, off by default
- [x] Production overview: manage all training and research in one panel (ModernGUI): Alt+P
- [x] List of idle buildings, which kinds appear is adjustable (ModernGUI and a request in its comments)
- [x] Gather rates in tooltips include researched technologies (request at ModernGUI)
- [x] Current and maximum gatherers shown at fields (AutoCiv)
- [x] Pause message only covers the top edge (AutoCiv)
- [x] Interface can be arranged and scaled in the game (ModernGUI)
- [x] One click from the main menu to the multiplayer lobby (Quick Lobby): The lobby, LAN, join and host are entries of the main menu, and the game stays logged in

## Controls
- [x] Keys to select, place and cycle every kind of building (AutoCiv)
- [x] Keys for unit kinds, formations, stances and automatic training (AutoCiv): All without a key at first, see the pages Buildings, Choosing and Formations of the key settings
- [x] Selection filters: health, rank, class, group, on screen (AutoCiv)
- [x] Select all: everyone, soldiers, workers, idle, wounded, buildings, gatherers per resource, a chosen number (Select all)
- [x] No limit of 200 selected units: There is none
- [x] Automatic training adapts batch size to resources and housing, with a reserve that is never spent (ResizeQueue)
- [x] Automatic scouting (request at ModernGUI): Command and key "explore" for riders, ships and dogs

## Match setup
- [x] Save and load match settings as templates (Game Templates)
- [x] Free values for population, starting resources and map size, countdown to the start (AutoCiv): The countdown runs when several people start a match together
- [x] Balanced mainland map and alpine mountains map as own scripts (Feldmap): `fair_mainland`, `alpine_passes`
- [x] Option: soldiers of a defeated player join an ally (Survivors Mod)

## Settings
- [x] Number of visible corpses, decoration on or off, more camera settings (AutoCiv)

## Computer opponents
Their way of playing stays that of the original. Of the ideas in the mods they already do these:
- [x] Farmsteads and storehouses near what is gathered, workers spread by the wished rates
- [x] The badly wounded retreat into buildings that heal, civilians flee
- [x] Trade routes do not cross enemy land
- Left out on purpose: ranged units that keep running away from attackers, because it changes the balance of the standard match

## Bug fixes
- [x] Rome can train civilians from the start (Bug_Fixes_0-28): not present in our data, checked against the computed values
