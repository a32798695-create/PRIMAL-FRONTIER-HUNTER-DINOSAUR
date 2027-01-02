#!/bin/bash
# Compiles all environment shaders with software Vulkan and prints errors only.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json SANDBOX_GODOT_CPU_NOTE=
"$ROOT/tools/common/heavy.sh" timeout 120 xvfb-run -a -s "-screen 0 640x480x24" godot --path "$ROOT" --rendering-method mobile --audio-driver Dummy --resolution 160x90 \
  res://tools/world/shader_check.tscn 2>&1 | grep -E "^E |SHADER ERROR|at: \(null\)|shaders compiled|SCRIPT ERROR" | cut -c1-200
