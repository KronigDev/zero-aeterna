#!/bin/sh
# Start the game, take pictures and quit: tools/shot.sh <folder> [arguments of main.gd]
# Everything the engine complains about is printed, except its known noise at the end.
folder=$1; shift
mkdir -p "$folder"
timeout "${LIMIT:-60}" "${GODOT:-/e/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}" --audio-driver Dummy --path "$(dirname "$0")/../game" -- --pictures="$folder" "$@" 2>&1 |
    grep -vE '^$|WASAPI|audio_driver|BUG: Unreferenced|string_name.cpp|leaked at exit|Pages in use|paged_allocator|ERR_CANT_OPEN|Initialize godot-rust|Godot Engine v|Vulkan 1|audio drivers failed|Thread object is being|wait_to_finish|core/os/thread|PDB|windows_utils|os_windows' | head -"${LINES_MAX:-50}"
