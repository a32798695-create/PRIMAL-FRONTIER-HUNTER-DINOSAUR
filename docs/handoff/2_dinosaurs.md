# Dinosaurs - handoff

## Status
* In work: asset pipeline `tools/dinosaurs/` (sculpt as distance field -> mesh -> atlas -> bake -> rig -> clips -> GLB), first species `tyrannosaurus_rex`.
* Works: sculpting library with clay previews, simplifier, atlas packer, hard parts, skeleton and weights, scale cells.
* Next: texture bake, animation, GLB writer, Godot scene, `Dinosaur` runtime.

## Rebuild assets
* `python3 tools/dinosaurs/sketch.py <species> --head --body` draws clay pictures into `tools/dinosaurs/out/` (ignored by git).
