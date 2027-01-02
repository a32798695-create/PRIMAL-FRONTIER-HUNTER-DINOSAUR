## Adjusts the mixed pose to the moment: the spine bends into turns, the tail swings after them, head and neck follow what the animal
## watches, hits make it flinch, and close to the camera the feet find uneven ground. One modifier per animal keeps it cheap.
class_name DinoPoser
extends SkeletonModifier3D

## Smoothed turn rate in degrees per second (positive = right) set by the body.
var turn: float = 0.0
## Direction to look at in model space; Vector3.ZERO lets the head rest.
var look: Vector3 = Vector3.ZERO
var look_strength: float = 1.0
## Height differences of the ground below each foot (metres, model space), same order as `feet`.
var ground: PackedFloat32Array = PackedFloat32Array()
var ground_on: bool = false
var limits: Vector3 = Vector3(62.0, 34.0, 30.0)

var _neck: PackedInt32Array = []
var _spine: PackedInt32Array = []
var _tail: PackedInt32Array = []
var _head: int = -1
var _up: Dictionary = {}
var _side: Dictionary = {}
var _yaw: float = 0.0
var _pitch: float = 0.0
var _tail_yaw: PackedFloat32Array = []
var _tail_speed: PackedFloat32Array = []
var _bend: float = 0.0
var _flinch: Vector2 = Vector2.ZERO
var _flinch_v: Vector2 = Vector2.ZERO
var _legs: Array[PackedInt32Array] = []
var _leg_offset: PackedFloat32Array = []


func setup(skeleton: Skeleton3D, rig: DinoRig) -> void:
	for i: int in skeleton.get_bone_count():
		var n := skeleton.get_bone_name(i)
		if n.begins_with("neck_"):
			_neck.append(i)
		elif n.begins_with("spine_"):
			_spine.append(i)
		elif n.begins_with("tail_"):
			_tail.append(i)
	_head = skeleton.find_bone("head")
	for i: int in Array(_neck) + Array(_spine) + Array(_tail) + [_head]:
		# Axes of the parent at rest: turning a bone about them is turning it in the space of the body.
		var p := skeleton.get_bone_parent(i)
		var b := skeleton.get_bone_global_rest(p).basis.inverse() if p >= 0 else Basis.IDENTITY
		_up[i] = (b * Vector3.UP).normalized()
		_side[i] = (b * Vector3.RIGHT).normalized()
	_tail_yaw.resize(_tail.size())
	_tail_speed.resize(_tail.size())
	limits = Vector3(float(rig.look_limits.get(&"yaw", 62.0)), float(rig.look_limits.get(&"up", 34.0)), float(rig.look_limits.get(&"down", 30.0)))
	var chains: Array = [["thigh.R", "shin.R", "metatarsal.R"], ["thigh.L", "shin.L", "metatarsal.L"]]
	if rig.quadruped:
		chains += [["upperarm.R", "forearm.R", "hand.R"], ["upperarm.L", "forearm.L", "hand.L"]]
	for c: Array in chains:
		_legs.append(PackedInt32Array([skeleton.find_bone(c[0]), skeleton.find_bone(c[1]), skeleton.find_bone(c[2])]))
	_leg_offset.resize(_legs.size())
	ground.resize(_legs.size())


## A blow from `direction` (model space) pushes the front of the body away; strength 0..1.
func flinch(direction: Vector3, strength: float) -> void:
	_flinch_v += Vector2(signf(direction.x) * strength * 5.0, -strength * 3.0)


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or _head < 0:
		return
	delta = minf(delta, 0.1)
	_turning(sk, delta)
	_looking(sk, delta)
	_flinching(sk, delta)
	if ground_on:
		_standing(sk, delta)


func _turning(sk: Skeleton3D, delta: float) -> void:
	_bend = lerpf(_bend, clampf(turn, -80.0, 80.0), 1.0 - exp(-4.0 * delta))
	if absf(_bend) > 0.3:
		var k := deg_to_rad(_bend)
		for i: int in _spine:
			sk.set_bone_pose_rotation(i, Quaternion(_up[i], -k * 0.13 / _spine.size()) * sk.get_bone_pose_rotation(i))
	# The tail is a chain of soft joints that is dragged around by the hips.
	var drive := deg_to_rad(_bend) * 0.20
	for j: int in _tail.size():
		var stiff := lerpf(70.0, 26.0, float(j) / _tail.size())
		_tail_speed[j] += ((drive - _tail_yaw[j]) * stiff - _tail_speed[j] * 7.0) * delta
		_tail_yaw[j] += _tail_speed[j] * delta
		drive = _tail_yaw[j] * 1.10
		if absf(_tail_yaw[j]) > 0.002:
			var i := _tail[j]
			sk.set_bone_pose_rotation(i, Quaternion(_up[i], -_tail_yaw[j] * 0.8) * sk.get_bone_pose_rotation(i))


func _looking(sk: Skeleton3D, delta: float) -> void:
	var want_yaw := 0.0
	var want_pitch := 0.0
	if look != Vector3.ZERO:
		# Offsets are measured against the animated head, so the clip keeps living underneath.
		var face := sk.get_bone_global_pose(_head).basis.y
		var yaw := rad_to_deg(wrapf(atan2(look.x, -look.z) - atan2(face.x, -face.z), -PI, PI))
		var pitch := rad_to_deg(asin(clampf(look.y, -1.0, 1.0)) - asin(clampf(face.y, -1.0, 1.0)))
		if absf(yaw) < 150.0:
			want_yaw = clampf(yaw, -limits.x, limits.x) * look_strength
			want_pitch = clampf(pitch, -limits.z, limits.y) * look_strength
	var k := 1.0 - exp(-3.2 * delta)
	_yaw = lerpf(_yaw, want_yaw, k)
	_pitch = lerpf(_pitch, want_pitch, k)
	if absf(_yaw) + absf(_pitch) < 0.2:
		return
	var n := _neck.size()
	for j: int in n:
		var i := _neck[j]
		var w := 0.72 / n
		_turn_bone(sk, i, deg_to_rad(_yaw) * w, deg_to_rad(_pitch) * w * 0.8)
	_turn_bone(sk, _head, deg_to_rad(_yaw) * 0.28, deg_to_rad(_pitch) * 0.42)


func _turn_bone(sk: Skeleton3D, i: int, yaw: float, pitch: float) -> void:
	sk.set_bone_pose_rotation(i, Quaternion(_up[i], -yaw) * Quaternion(_side[i], pitch) * sk.get_bone_pose_rotation(i))


func _flinching(sk: Skeleton3D, delta: float) -> void:
	if _flinch.length_squared() + _flinch_v.length_squared() < 0.00001:
		return
	_flinch_v += (-_flinch * 90.0 - _flinch_v * 11.0) * delta
	_flinch += _flinch_v * delta
	for i: int in _spine:
		_turn_bone(sk, i, _flinch.x * 0.18, _flinch.y * 0.10)
	for i: int in _neck:
		_turn_bone(sk, i, _flinch.x * 0.22, _flinch.y * 0.25)


## Bends or stretches each leg by the height difference below its foot. Hip and ankle stay a plain two bone problem.
func _standing(sk: Skeleton3D, delta: float) -> void:
	for l: int in _legs.size():
		var want := ground[l]
		_leg_offset[l] = lerpf(_leg_offset[l], want, 1.0 - exp(-10.0 * delta))
		var h := _leg_offset[l]
		if absf(h) < 0.008:
			continue
		var b := _legs[l]
		var hip := sk.get_bone_global_pose(b[0])
		var knee := sk.get_bone_global_pose(b[1])
		var foot := sk.get_bone_global_pose(b[2])
		var l1 := hip.origin.distance_to(knee.origin)
		var l2 := knee.origin.distance_to(foot.origin)
		var goal := foot.origin + Vector3(0.0, h, 0.0)
		var line := goal - hip.origin
		var d := clampf(line.length(), absf(l1 - l2) + 0.01, (l1 + l2) * 0.998)
		var u := line.normalized()
		var old := (foot.origin - hip.origin).normalized()
		var axis := old.cross(knee.origin - hip.origin)
		if axis.length_squared() < 1e-8:
			continue
		axis = axis.normalized()
		var a := acos(clampf((l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d), -1.0, 1.0))
		var knee_new := hip.origin + u.rotated(axis, a) * l1
		var goal_new := hip.origin + u * d
		var q1 := Quaternion((knee.origin - hip.origin).normalized(), (knee_new - hip.origin).normalized())
		var q2 := Quaternion((foot.origin - knee.origin).normalized(), (goal_new - knee_new).normalized())
		sk.set_bone_global_pose(b[0], Transform3D(Basis(q1) * hip.basis, hip.origin))
		sk.set_bone_global_pose(b[1], Transform3D(Basis(q2) * knee.basis, knee_new))
		sk.set_bone_global_pose(b[2], Transform3D(foot.basis, goal_new))
