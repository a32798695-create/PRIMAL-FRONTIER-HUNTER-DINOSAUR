#!/bin/bash
# Renders pictures of any scene with software Vulkan (Mobile renderer) in an invisible window.
#   tools/common/shot.sh shots.json [WIDTHxHEIGHT]
# shots.json:
# { "scene": "res://scenes/world/world.tscn",
#   "preset": 3,                       optional graphics preset 0..3
#   "settings": {"graphics/bloom": true},  optional
#   "mode": "hunter",                  optional, for res://scenes/main/game.tscn
#   "focus": [0,0,0],                  optional, where a world is built
#   "script": "res://tests/setups/x.gd", optional, func setup(subject, bench) is awaited before the shots
#   "shots": [ {"out": "/abs/a.png", "cam": [0,2,8], "look": [0,1,0], "fov": 65, "ground": true,
#               "time": 9.0, "weather": "rain", "wait": 1.5, "frames": 3,
#               "calls": [[".", "method_name", [1, 2]]] } ] }
# Without "cam" the scene's own camera is used. Keep pictures at 960x540 while iterating: a drawn frame costs 0.5-5 s.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SIZE="${2:-960x540}"
export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json SANDBOX_GODOT_CPU_NOTE=
"$ROOT/tools/common/heavy.sh" timeout "${SHOT_TIMEOUT:-280}" xvfb-run -a -s "-screen 0 1920x1080x24" \
  godot --path "$ROOT" --rendering-method "${SHOT_METHOD:-mobile}" --audio-driver Dummy --fixed-fps 60 --resolution "$SIZE" \
  res://tests/capture.tscn -- --shots="$(realpath "$1")" 2>&1 | grep -vE "ALSA|^$|Godot Engine v|snd_|status < 0|init_output_device|audio drivers"
