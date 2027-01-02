## Turns neck and head towards something interesting and tilts the upper body while aiming, on top of the running clip.
class_name HumanLook
extends SkeletonModifier3D

const MAX_YAW := 1.15
const MAX_PITCH := 0.55

var target: Vector3 = Vector3.ZERO
## Wanted strength 0..1, reached smoothly.
var attention: float = 0.0
## Aiming elevation in radians, up is positive; only used with a raised rifle.
var aim_pitch: float = 0.0
var aim_yaw: float = 0.0

var _weight: float = 0.0
var _yaw: float = 0.0
var _pitch: float = 0.0
var _aim: Vector2 = Vector2.ZERO
var _neck: int = -1
var _head: int = -1
var _spine: PackedInt32Array = []


func setup(skeleton: Skeleton3D) -> void:
	name = "HumanLook"
	skeleton.add_child(self)
	_neck = skeleton.find_bone("neck")
	_head = skeleton.find_bone("head")
	_spine = [skeleton.find_bone("spine_02"), skeleton.find_bone("spine_03")]


func _process_modification_with_delta(delta: float) -> void:
	var s := get_skeleton()
	if s == null or _head < 0:
		return
	var k := 1.0 - exp(-7.0 * delta)
	_aim = _aim.lerp(Vector2(aim_yaw, aim_pitch), k)
	if _aim.length_squared() > 0.00001:
		for b in _spine:
			_turn(s, b, _aim.x * 0.5, _aim.y * 0.5)
	_weight = move_toward(_weight, attention, delta * 2.5)
	if _weight < 0.01:
		return
	var head := s.get_bone_global_pose(_head)
	var d := s.global_transform.affine_inverse() * target - head.origin
	var yaw := atan2(-d.x, -d.z)
	# somebody behind the back is not followed with the head
	var reach := clampf((2.3 - absf(yaw)) / 0.6, 0.0, 1.0)
	_yaw = lerpf(_yaw, clampf(yaw, -MAX_YAW, MAX_YAW) * reach, k)
	_pitch = lerpf(_pitch, clampf(atan2(d.y, Vector2(d.x, d.z).length()), -MAX_PITCH, MAX_PITCH) * reach, k)
	_turn(s, _neck, _yaw * 0.4 * _weight, _pitch * 0.35 * _weight)
	_turn(s, _head, _yaw * 0.6 * _weight, _pitch * 0.65 * _weight)


## Rotates a bone in the space of the skeleton, children follow.
func _turn(s: Skeleton3D, bone: int, yaw: float, pitch: float) -> void:
	var g := s.get_bone_global_pose(bone)
	g.basis = Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch) * g.basis
	s.set_bone_global_pose(bone, g)
