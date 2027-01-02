## Facts about the model of one species, written by tools/dinosaurs/build.py next to the GLB. Lengths in metres for the normal size.
class_name DinoRig
extends Resource

@export var id: StringName
@export var model: PackedScene
## One material per surface of the mesh.
@export var materials: Array[Material] = []
@export var hip_height: float = 1.0
@export var quadruped: bool = false
@export var length: float = 3.0
## Top of the head in the relaxed stance.
@export var height: float = 1.5
@export var width: float = 0.6
## Distance from the origin (below the hips or the middle of the body) to the snout and to the tip of the tail.
@export var front: float = 1.5
@export var back: float = 1.5
## clip name -> {length, loop, speed, stride (walk, run), turn (deg/s), steps {leg: seconds}, hit, fall}
@export var clips: Dictionary = {}
## {zone, bone, centre, box} or {zone, bone, centre, radius, height}; centre in the space of the bone.
@export var zones: Array = []
## Points in the space of the head bone.
@export var mouth: Vector3
@export var eye: Vector3
## Leg id (HR HL FR FL) -> bone that touches the ground, and its resting place under the body.
@export var foot_bones: Dictionary = {}
@export var stance: Dictionary = {}
## Water depth at which the animal starts to swim.
@export var swim_depth: float = 1.0
## bite, gore, ram, tail, claw or stomp; radius of the blow around the mouth, tail or foot.
@export var attack_kind: StringName = &"bite"
@export var attack_radius: float = 0.5
@export var tail_bone: StringName = &"tail_06"
## Degrees the head can turn away from the body axis.
@export var look_limits: Dictionary = {}


func has_clip(clip: StringName) -> bool:
	return clips.has(clip)


func clip_length(clip: StringName) -> float:
	return float(clips[clip]["length"]) if clips.has(clip) else 0.0


## Natural ground speed of the walk or run clip at playback speed 1.
func clip_speed(clip: StringName) -> float:
	return float(clips[clip].get("speed", 0.0)) if clips.has(clip) else 0.0


## Moment (seconds) at which an attack clip lands.
func hit_time(clip: StringName) -> float:
	if not clips.has(clip):
		return 0.3
	return float(clips[clip].get("hit", float(clips[clip]["length"]) * 0.45))
