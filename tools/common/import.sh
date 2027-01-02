#!/bin/bash
# Imports all resources of the project this script belongs to (needed after adding textures, models or sounds and after a
# fresh checkout or a merge). Takes finished results from the other checkouts on this machine first: that saves minutes, because every
# big texture is compressed only once. Prints only problems. Usage: tools/common/import.sh [timeout_s]
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# one import per project at a time: a second one waits and then finds everything done
mkdir -p "$ROOT/.godot"
exec 9>"$ROOT/.godot/import.lock"
flock 9
# Godot does not notice a change in a file that .glsl sources include: forget their old results
find "$ROOT/assets" -name "*.glslinc" | while read -r inc; do
  for src in "$(dirname "$inc")"/*.glsl; do
    res="$ROOT/$(sed -n 's/^path="res:\/\/\(.*\)"$/\1/p' "$src.import" 2>/dev/null)"
    if [ -f "$res" ] && [ "$inc" -nt "$res" ]; then rm -f "$res" "${res%.res}.md5"; fi
  done
done
SHARED=$(python3 "$ROOT/tools/common/share_imports.py")
echo "$SHARED"
# a handful of files needs no slot in the queue of heavy jobs
LEFT=$(echo "$SHARED" | sed -n 's/.* \([0-9]*\) left to import.*/\1/p')
QUEUE="$ROOT/tools/common/heavy.sh"
if [ "${LEFT:-99}" -le 6 ]; then QUEUE="nice -n 5"; fi
$QUEUE timeout "${1:-540}" godot --headless --path "$ROOT" --import 2>&1 9>&- \
  | grep -E "ERROR|WARNING|error|Parse|at:|GDScript" | grep -vE "ALSA|first_scan|update_scripts" | sort | uniq -c | sort -rn | head -60
echo "import finished"
