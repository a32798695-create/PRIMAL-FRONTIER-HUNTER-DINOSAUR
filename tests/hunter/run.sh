#!/bin/bash
# Headless tests of hunter, weapons, economy and progression.  Usage: tests/hunter/run.sh [text in the test name]
# Uses its own user:// folder, so the player's save file stays untouched.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export XDG_DATA_HOME="$(mktemp -d)"
LOG="$XDG_DATA_HOME/log.txt"
timeout "${TEST_TIMEOUT:-240}" godot --headless --path "$ROOT" --fixed-fps 60 res://tests/hunter/run_tests.tscn -- --only="${1:-}" >"$LOG" 2>&1
code=$?
grep -vE "^Godot Engine|^$|ALSA" "$LOG" | head -"${TEST_LINES:-120}"
rm -rf "$XDG_DATA_HOME"
exit $code
