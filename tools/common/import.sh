#!/bin/bash
# Imports all resources of the project this script belongs to (needed after adding textures, models or sounds and after a
# fresh checkout). Prints only problems. Usage: tools/common/import.sh [timeout_s]
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
"$ROOT/tools/common/heavy.sh" timeout "${1:-540}" godot --headless --path "$ROOT" --import 2>&1 \
  | grep -E "ERROR|WARNING|error|Parse|at:|GDScript" | grep -vE "ALSA|first_scan|update_scripts" | sort | uniq -c | sort -rn | head -60
echo "import finished"
