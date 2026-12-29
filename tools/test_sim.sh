#!/bin/sh
# Builds all tests of the simulation once and then runs the parts side by side.
cd "$(dirname "$0")/../rust" || exit 1
cargo test --release -p sim --no-run 2>&1 | grep -E '^error' -A9 && exit 1
out=$(mktemp -d)
parts="--lib"
for file in sim/tests/*.rs; do parts="$parts --test=$(basename "$file" .rs)"; done
for part in ${*:-$parts}; do
    cargo test --release -p sim "$part" >"$out/$part.txt" 2>&1 &
done
wait
grep -hE 'panicked|FAILED|^error' -A4 "$out"/*.txt
grep -HE '^test result' "$out"/*.txt | sed 's/.*\/-*//; s/\.txt:/: /; s/; 0 ignored.*finished/, finished/'
rm -r "$out"
