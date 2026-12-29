#!/bin/sh
# Makes the program that can be installed: tools/release/build.sh [version] [folder | setup]
# "folder" leaves out the installer, "setup" packs the folder that is already there.
# Programs: GODOT and INNO; TEMPLATE is the export template of Godot, without it the installed ones of Godot are used.
# Result: .build/release/Zero Aeterna (runs from any folder) and .build/release/Zero Aeterna <version> Setup.exe
set -e
root=$(cd "$(dirname "$0")/../.." && pwd -W 2>/dev/null || pwd); version=${1:-1.0.0}
godot=${GODOT:-/e/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}; inno=${INNO:-/e/tools/inno-7.1.1/ISCC.exe}
template=${TEMPLATE:-/e/tools/godot-4.8/templates/windows_release_x86_64.exe}
target="$root/.build/release/Zero Aeterna"
if [ "$2" != setup ]; then
# No folders of this computer end up in the program. The result is target/dist/bridge.dll.
win() { cygpath -w "$1" 2>/dev/null || echo "$1"; }
export CARGO_ENCODED_RUSTFLAGS="$(printf '%s\037%s' "--remap-path-prefix=$(win "${CARGO_HOME:-$HOME/.cargo}")=cargo" "--remap-path-prefix=$(win "$root")=.")"
(cd "$root/rust" && cargo build --profile dist -p bridge)
unset CARGO_ENCODED_RUSTFLAGS
[ -f "$root/rust/target/release/bridge.dll" ] || { mkdir -p "$root/rust/target/release"; cp "$root/rust/target/dist/bridge.dll" "$root/rust/target/release/"; }
rm -rf "$target"; mkdir -p "$target"
# The very first import of a project may crash at its end.
"$godot" --headless --path "$root/game" --import >/dev/null 2>&1 || "$godot" --headless --path "$root/game" --import >/dev/null 2>&1
# The place of the template is only written into the settings for the export.
settings="$root/game/export_presets.cfg"; cp "$settings" "$root/.build/export_presets.keep"
trap 'cp "$root/.build/export_presets.keep" "$settings"' EXIT INT TERM
[ -f "$template" ] && sed -i "s#^custom_template/release=.*#custom_template/release=\"$(cygpath -m "$template" 2>/dev/null || echo "$template")\"#" "$settings"
"$godot" --headless --path "$root/game" --export-release Windows "$target/Zero Aeterna.exe" 2>&1 | grep -iE "error|warn" | head -20 || true
[ -f "$target/Zero Aeterna.pck" ] && [ -f "$target/bridge.dll" ] || { echo "The export has failed"; exit 1; }
cp "$root/rust/target/dist/bridge.dll" "$target/bridge.dll"
# The models are read by several threads directly from the disk.
for pack in art/figures/beasts art/figures/machines art/figures/people art/world/plants art/world/works; do
	mkdir -p "$target/$(dirname $pack)"; cp "$root/game/$pack.pack" "$target/$pack.pack"
done
cp -r "$root/data" "$target/data"
cp "$root/tools/release/licences"/* "$target/"
fi
[ "$2" = folder ] && exit 0
setup="$root/.build/release/Zero Aeterna $version Setup.exe"; rm -f "$setup"
# Git Bash would take the options for paths and change them.
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' "$inno" /Qp "/DVersion=$version" "/DSource=$(cygpath -w "$target")" "/DTarget=$(cygpath -w "$root/.build/release")" "$(cygpath -w "$root/tools/release/setup.iss")"
[ -f "$setup" ] || { echo "The installer has not been made"; exit 1; }
ls -la "$root/.build/release"
