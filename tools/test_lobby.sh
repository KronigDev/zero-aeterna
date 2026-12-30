#!/bin/sh
# Plays through the lobby with a server of its own on this computer: tools/test_lobby.sh <folder for the reports> [<option for the game>]
# PARTS says who does what, see game/tests/lobby.gd; what is joined by + happens one after the other.
# --detour sends everything through the server, as if both routers let nothing in. TLS=own encrypts as a real server does.
port=${PORT:-20697}
folder="$1/$(date +%H%M%S)-$port"; more=$2                # every run has a new folder of its own
here=$(cd "$(dirname "$0")/.." && pwd)
parts=${PARTS:-Anna/hosts Ben/joins}
program="$here/rust/target/release/zero-aeterna-lobby"
mkdir -p "$folder/data"
printf 'name = "Test"\nlisten = "127.0.0.1:%s"\ntls = "%s"\nregistrations_per_hour = 1000\nlogins_per_minute = 1000\nconnections_per_address = 1000\nshortest_rated_minutes = 0\n' "$port" "${TLS:-off}" > "$folder/data/lobby.toml"
serve() { "$program" --data "$folder/data" run >> "$folder/server.txt" 2>&1 & server=$!; }
serve
trap 'kill $server 2>/dev/null' EXIT INT TERM
sleep 1
game="${GODOT:-/e/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}"
address="ws://127.0.0.1:$port"; [ "${TLS:-off}" = off ] || address="127.0.0.1:$port"
# CROWD="24 6 60" adds invented people: how many, how many matches, seconds
[ -z "$CROWD" ] || "$here/rust/target/release/examples/crowd" "127.0.0.1:$port" $CROWD > "$folder/crowd.txt" 2>&1 &
# PICTURES=1 shows the game in a window, for a single part that takes pictures
screen="--headless"; [ -z "$PICTURES" ] || screen="--position 40,40"
report() { echo "$folder/$(echo "$1" | tr /+ __).txt"; }
players=""
for part in $parts; do
    ( for one in $(echo "$part" | tr + ' '); do
        timeout "${LIMIT:-100}" "$game" $screen --audio-driver Dummy --path "$here/game" -- --pictures="$folder" --server="$program" --lobby="$address" $more "--do=lobby:$one"
        code=$?; [ $code = 0 ] || [ "${one#*/}" = crashes ] || echo "WRONG $one has ended with $code"
    done ) > "$(report "$part")" 2>&1 &
    players="$players $!"
done
alive() { for p in $players; do kill -0 "$p" 2>/dev/null && return 0; done; return 1; }
while alive; do
    if [ -f "$folder/restart" ]; then mv "$folder/restart" "$folder/restarted"; kill $server; sleep 6; serve; fi
    sleep 0.5
done
for part in $parts; do
    [ "$(grep -c DONE "$(report "$part")")" = "$(echo "$part" | tr + '\n' | wc -l)" ] || echo "WRONG $part did not come to its end"
    grep -E "${SHOW:-^WRONG|^way|DONE|SCRIPT ERROR|PROBLEM|   at: [^c]*gd}" "$(report "$part")" | head -"${LINES_MAX:-40}"
done
[ -z "$CROWD" ] || cat "$folder/crowd.txt"
grep -iE "error|panic" "$folder/server.txt"
true
