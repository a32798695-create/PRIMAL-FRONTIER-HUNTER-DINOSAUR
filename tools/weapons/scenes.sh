#!/bin/bash
# Creates the Godot scenes and animation libraries of the weapons after build.py and import.sh.  Usage: tools/weapons/scenes.sh [id...]
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
timeout 120 godot --headless --path "$ROOT" --script tools/weapons/build_scenes.gd -- "$@" 2>&1 \
  | grep -vE "^Godot Engine|^$|leaked|PagedAllocator|paged_allocator|RID allocations|resources still in use|core/object|core/io/resource|utilities.cpp|Leaked instance"
