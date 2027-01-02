#!/bin/bash
# Pictures of a finished animal in Godot: tools/dinosaurs/shoot.sh <species> [turn|head|far|strip:<clip>|pose:<clip>:<t>...] [WIDTHxHEIGHT]
# Writes .scratch/<species>_<view>.png. Needs the imported GLB, textures and material (build.py, tex_import.py, import.sh).
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$ROOT/.scratch"
python3 "$ROOT/tools/dinosaurs/shoot.py" "$ROOT" "$@"
