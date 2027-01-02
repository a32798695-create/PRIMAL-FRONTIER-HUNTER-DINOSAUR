## Where a hand of the hunter should be and how its fingers are posed. Animated by the weapon, read by FpArms.
## Origin: middle of the gripped bar. -Z: from the wrist to the knuckles, +Y: thumb side; the palm faces -X (right) or +X (left hand).
class_name HandTarget
extends Node3D

## Finger pose from fp_arms.tscn: pose_relaxed, pose_grip, pose_trigger, pose_forend, pose_pinch, pose_flat
@export var pose: StringName = &"pose_grip"
## 0..1 opens the fingers towards pose_flat, for thick grips.
@export_range(0.0, 1.0) var spread: float = 0.0
## 0..1 bends the index finger from the resting trigger pose to a pulled trigger.
@export_range(0.0, 1.0) var squeeze: float = 0.0
