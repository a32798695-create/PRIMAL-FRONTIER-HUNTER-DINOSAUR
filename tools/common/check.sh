#!/bin/bash
# Loads every script, shader, scene and data file of the project headless and instantiates every scene once.
# Exit code 0 only when there is not a single error. Usage: tools/common/check.sh [path filter, e.g. scripts/ui]
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
LOG="$(mktemp)"
timeout 300 godot --headless --path "$ROOT" res://tests/check_project.tscn -- --filter="${1:-}" >"$LOG" 2>&1
code=$?
grep -E "ERROR|WARNING|Parse Error|at:|check:" "$LOG" | grep -vE "ALSA" | head -80
rm -f "$LOG"
exit $code
