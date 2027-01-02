#!/bin/bash
# tools/dinosaurs/film.sh <job.json> [WxH]  - runs tests/dinosaurs/film.tscn and writes one contact sheet. --headless as third argument: no pictures.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SIZE="${2:-480x270}"
export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json SANDBOX_GODOT_CPU_NOTE=
"$ROOT/tools/common/heavy.sh" timeout "${SHOT_TIMEOUT:-110}" xvfb-run -a -s "-screen 0 1920x1080x24" \
  godot --path "$ROOT" --rendering-method mobile --audio-driver Dummy --fixed-fps 30 --resolution "$SIZE" \
  res://tests/dinosaurs/film.tscn -- --film="$(realpath "$1")" 2>&1 | grep -vE "ALSA|^$|Godot Engine v|snd_|status < 0|init_output_device|audio drivers|Vulkan"
