#!/bin/sh
# Makes the packages of the lobby server: tools/release/lobby.sh [windows | linux-x86_64 | linux-arm64 ...]     without names all of them
# For Linux it needs Zig and cargo-zigbuild; ZIG and ZIGBUILD are the folders with the programs, if they are not in the path.
# Result: .build/release/lobby/Zero.Aeterna.Lobby.<version>.<system>.tar.gz or .zip
set -e
root=$(cd "$(dirname "$0")/../.." && pwd -W 2>/dev/null || pwd)
version=$(sed -n 's/^version = "\(.*\)"/\1/p' "$root/rust/Cargo.toml" | head -1)
PATH="${ZIG:-/e/tools/zig-0.17.1/zig-x86_64-windows-0.17.1}:${ZIGBUILD:-/e/tools/cargo-zigbuild/bin}:$PATH"; export PATH
out="$root/.build/release/lobby"; mkdir -p "$out"
win() { cygpath -w "$1" 2>/dev/null || echo "$1"; }
# No folders of this computer end up in the program.
CARGO_ENCODED_RUSTFLAGS="$(printf '%s\037%s' "--remap-path-prefix=$(win "${CARGO_HOME:-$HOME/.cargo}")=cargo" "--remap-path-prefix=$(win "$root")=.")"; export CARGO_ENCODED_RUSTFLAGS
for system in ${*:-windows linux-x86_64 linux-arm64}; do
    case $system in
        windows) target=x86_64-pc-windows-msvc; build=build; program=zero-aeterna-lobby.exe ;;
        linux-x86_64) target=x86_64-unknown-linux-musl; build=zigbuild; program=zero-aeterna-lobby ;;
        linux-arm64) target=aarch64-unknown-linux-musl; build=zigbuild; program=zero-aeterna-lobby ;;
        *) echo "unknown system $system"; exit 1 ;;
    esac
    (cd "$root/rust" && cargo $build --profile dist -p lobby --target $target)
    name="Zero.Aeterna.Lobby.$version.$system"
    folder="$out/$name"; mkdir -p "$folder"
    cp "$root/rust/target/$target/dist/$program" "$folder/"
    cp "$root/rust/lobby/lobby.toml" "$folder/"
    cp "$root/docs/lobby-server.md" "$folder/README.md"
    cp "$root/LICENSE" "$folder/LICENSE.txt"
    python "$root/tools/release/licences_rust.py" lobby $target "$folder/LICENCES of the libraries.txt"
    python "$root/tools/release/pack.py" "$folder" "$root/rust/lobby/install" "$out" "$system"
done
ls -la "$out" | grep -E "zip|gz"
