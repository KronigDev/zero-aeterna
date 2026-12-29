#!/bin/sh
# Picture of units side by side: tools/parade.sh <picture.png> --units=<expression> [arguments of tests/parade.gd]
picture=$1; shift
timeout 50 "${GODOT:-/e/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe}" --audio-driver Dummy --path "$(dirname "$0")/../game" res://tests/parade.tscn -- --pictures="$picture" "$@" 2>&1 |
    grep -vE '^$|WASAPI|audio_driver|BUG: Unreferenced|string_name.cpp|leaked at exit|Pages in use|paged_allocator|Initialize godot-rust|Godot Engine v|Vulkan 1|audio drivers failed|core/os/thread|PDB|windows_utils|os_windows' | head -20
