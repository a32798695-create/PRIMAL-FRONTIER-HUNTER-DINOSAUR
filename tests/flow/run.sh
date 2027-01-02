#!/bin/bash
# Plays the whole loop headless with its own save folder, restarts the game and checks that everything was kept.
#   tests/flow/run.sh [flow_hunt]
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
NAME="${1:-flow_hunt}"
export XDG_DATA_HOME="$(mktemp -d)"
run() { timeout "${FLOW_TIMEOUT:-100}" godot --headless --fixed-fps 30 --path "$ROOT" "res://tests/flow/$NAME.tscn" -- "$@" 2>&1 \
  | grep -vE "^Godot|^$|^   at: cleanup|ObjectDB|RID alloc|resources still in use|^        shot" \
  | awk '/ERROR: Not supported by this display server/ {skip=6} skip>0 {skip--; next} {print}'; }
run
run verify
rm -rf "$XDG_DATA_HOME"
