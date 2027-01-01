#!/bin/bash
# Runs a CPU/RAM heavy command (Blender bake, Godot render, Godot import) in one of a few machine-wide slots, so that
# several workers do not overload the 4-core / 15 GB machine. Usage: tools/common/heavy.sh command args...
SLOTS=${HEAVY_SLOTS:-3}
mkdir -p /tmp/pf_heavy
while true; do
  for i in $(seq 1 "$SLOTS"); do
    exec 9>"/tmp/pf_heavy/slot$i"
    if flock -n 9; then
      nice -n 5 "$@"
      exit $?
    fi
  done
  sleep 1
done
