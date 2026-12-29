#!/bin/sh
# All pictures of the interface: tools/icons/build.sh [names of single reliefs]
# PYTHONPATH must lead to numpy, scipy and Pillow; PYTHON to a Python that has them.
here=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd); root="$here/../.."; work="$root/.build/icons"
godot=${GODOT:-/e/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}; blender=${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}
mkdir -p "$work"
"$godot" --headless --script "$here/raster.gd" -- "$root/art/icons" "$work/shapes" 512 >/dev/null 2>&1
"${PYTHON:-python}" "$here/heights.py" "$work/shapes" "$work/heights" "$@" || exit 1
[ "$1" = glyphs ] || "$blender" -b --factory-startup --python "$here/relief.py" -- "$work/heights" "$work/reliefs" "$@" 2>&1 | grep -E "RELIEFS|rror:"
"${PYTHON:-python}" "$here/pack.py" "$root/game/art/ui/icons.pack" 128 "$work/reliefs" "$work/heights/glyph" "$work/resources"
# Frames of panels and buttons
"${PYTHON:-python}" "$here/frames.py" "$work/frame_heights" "$work/shapes" && "$blender" -b --factory-startup --python "$here/relief.py" -- "$work/frame_heights" "$work/frame_renders" --frames 2>&1 | grep -E "RELIEFS|rror:"
"${PYTHON:-python}" "$here/cut.py" "$work/frame_renders" "$root/game/art/ui/frames"
"${PYTHON:-python}" "$here/program.py" "$root/game/art/ui/frames/program.png" "$root/game" && rm "$root/game/art/ui/frames/program.png"
# The mouse pointers and the small signs above units
"${PYTHON:-python}" "$here/pointers.py" "$work/shapes" "$root/game/art/ui/pointers.png"
"${PYTHON:-python}" "$here/bar_signs.py" "$work/shapes" "$root/game/art/ui/bar_signs.png"
