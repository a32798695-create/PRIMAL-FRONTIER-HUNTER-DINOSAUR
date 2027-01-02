#!/bin/bash
# Photographs the trees for the far impostors: bake_impostors.sh [plant,plant...], then run pack_impostors.py
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json SANDBOX_GODOT_CPU_NOTE= PLANTS="$1"
"$ROOT/tools/common/heavy.sh" timeout 1500 xvfb-run -a -s "-screen 0 640x480x24" godot --path "$ROOT" --rendering-method mobile --audio-driver Dummy --resolution 320x200 \
  res://tools/world/bake_impostors.tscn 2>&1 | grep -vE "ALSA|^$|Godot Engine v|snd_|status < 0|init_output_device|audio drivers"
