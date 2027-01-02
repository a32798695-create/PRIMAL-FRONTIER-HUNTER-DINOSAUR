## Two-bone IK for both first-person arms plus finger poses. Must come before ForearmTwist in the skeleton's children.
##
## The shoulders are not visible, so they may slide: when a hand is out of reach the whole arm follows instead of stretching.
class_name ArmSolver
extends SkeletonModifier3D

const SIDES: Array[String] = ["R", "L"]
const FINGERS: Array[String] = ["thumb", "index", "middle", "ring", "pinky"]
## Centre of a gripped bar in the space of the hand bone (+Y along the hand, +Z back of the hand) for the nominal bar radius of 18 mm.
const GRIP_IN_HAND := Vector3(0.0, 0.088, -0.034)
const REACH := 0.985
const FINGER_SPEED := 16.0

class Arm:
	var upper: int
	var lower: int
	var hand: int
	var upper_len: float
	var lower_len: float
	var shoulder: Vector3
	## Basis that turns a HandTarget frame into the frame of the hand bone.
	var to_bone: Basis
	var target: HandTarget
	var elbow_hint: Vector3
	var bones: PackedInt32Array = []
	var is_index: Array[bool] = []
	var fingers: Array[Quaternion] = []
	var squeeze: float = 0.0
	var ready: bool = false

var arms: Array[Arm] = []
## pose name -> bone index -> rotation
var poses: Dictionary = {}


func setup(pose_source: AnimationPlayer) -> void:
	var sk := get_skeleton()
	_read_poses(pose_source, sk)
	for side in SIDES:
		var a := Arm.new()
		a.upper = sk.find_bone("upperarm." + side)
		a.lower = sk.find_bone("forearm." + side)
		a.hand = sk.find_bone("hand." + side)
		var ru := sk.get_bone_global_rest(a.upper).origin
		var rl := sk.get_bone_global_rest(a.lower).origin
		var rh := sk.get_bone_global_rest(a.hand).origin
		a.shoulder = ru
		a.upper_len = ru.distance_to(rl)
		a.lower_len = rl.distance_to(rh)
		# columns: bone X, Y, Z expressed in the target frame (X right, Y thumb side, -Z knuckles)
		if side == "R":
			a.to_bone = Basis(Vector3(0, -1, 0), Vector3(0, 0, -1), Vector3(1, 0, 0))
			a.elbow_hint = Vector3(0.80, -0.60, 0.25)
			# the trigger hand works close to the chest: with the shoulder further back the forearm comes in straight behind the hand
			a.shoulder += Vector3(0.04, -0.05, 0.17)
		else:
			a.to_bone = Basis(Vector3(0, 1, 0), Vector3(0, 0, -1), Vector3(-1, 0, 0))
			a.elbow_hint = Vector3(-0.62, -0.78, 0.10)
		for f in FINGERS:
			for j in 3:
				var b := sk.find_bone("%s_0%d.%s" % [f, j + 1, side])
				a.bones.append(b)
				a.is_index.append(f == "index")
				a.fingers.append(sk.get_bone_rest(b).basis.get_rotation_quaternion())
		arms.append(a)


func set_targets(right: HandTarget, left: HandTarget) -> void:
	arms[0].target = right
	arms[1].target = left


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	var inv := sk.global_transform.affine_inverse()
	for a in arms:
		if is_instance_valid(a.target):
			_solve(sk, a, inv * a.target.global_transform)
			_pose_fingers(sk, a, delta)


func _solve(sk: Skeleton3D, a: Arm, goal: Transform3D) -> void:
	var hand_basis := goal.basis.orthonormalized() * a.to_bone
	var wrist := goal.origin - hand_basis * GRIP_IN_HAND
	var total := (a.upper_len + a.lower_len) * REACH
	var root := a.shoulder
	var d := wrist - root
	var dist := d.length()
	if dist > total:
		root += d * ((dist - total) / dist)
		d = wrist - root
		dist = total
	dist = maxf(dist, 0.08)
	var dir := d.normalized()
	# elbow position from the two known lengths; the hint says to which side it points
	var along := (a.upper_len * a.upper_len - a.lower_len * a.lower_len + dist * dist) / (2.0 * dist)
	var out := sqrt(maxf(a.upper_len * a.upper_len - along * along, 0.0))
	var side := (a.elbow_hint - dir * a.elbow_hint.dot(dir)).normalized()
	var elbow := root + dir * along + side * out
	var hinge := (elbow - root).cross(wrist - elbow)
	if hinge.length_squared() < 1e-8:
		hinge = dir.cross(side)
	var x := -hinge.normalized()
	sk.set_bone_global_pose(a.upper, Transform3D(_bone_basis(x, elbow - root), root))
	sk.set_bone_global_pose(a.lower, Transform3D(_bone_basis(x, wrist - elbow), elbow))
	sk.set_bone_global_pose(a.hand, Transform3D(hand_basis, wrist))


func _bone_basis(x: Vector3, along: Vector3) -> Basis:
	var y := along.normalized()
	return Basis(x, y, x.cross(y)).orthonormalized()


func _pose_fingers(sk: Skeleton3D, a: Arm, delta: float) -> void:
	var t := a.target
	var want: Dictionary = poses.get(t.pose, poses[&"pose_relaxed"])
	var flat: Dictionary = poses[&"pose_flat"]
	var grip: Dictionary = poses[&"pose_grip"]
	var k := 1.0 - exp(-FINGER_SPEED * delta) if a.ready else 1.0
	a.squeeze = lerpf(a.squeeze, t.squeeze, 1.0 - exp(-40.0 * delta)) if a.ready else t.squeeze
	a.ready = true
	for i in a.bones.size():
		var b := a.bones[i]
		var q: Quaternion = want[b]
		if t.spread > 0.0:
			q = q.slerp(flat[b], t.spread)
		a.fingers[i] = a.fingers[i].slerp(q, k)
		var shown := a.fingers[i]
		if a.is_index[i] and a.squeeze > 0.001:
			shown = shown.slerp(grip[b], a.squeeze * 0.34)
		sk.set_bone_pose_rotation(b, shown)


func _read_poses(source: AnimationPlayer, sk: Skeleton3D) -> void:
	for anim_name in source.get_animation_list():
		var anim := source.get_animation(anim_name)
		var table: Dictionary = {}
		for b in sk.get_bone_count():
			table[b] = sk.get_bone_rest(b).basis.get_rotation_quaternion()
		for i in anim.get_track_count():
			if anim.track_get_type(i) == Animation.TYPE_ROTATION_3D:
				var b := sk.find_bone(anim.track_get_path(i).get_concatenated_subnames())
				if b >= 0:
					table[b] = anim.rotation_track_interpolate(i, 0.0)
		poses[StringName(anim_name)] = table
