## Bench for judging how the arms hold a weapon: any weapon, any moment of any action, from outside or through the eye.
extends "res://tests/hunter/studio.gd"

var weapon: WeaponModel
var arms: FpArms
var _rig := Node3D.new()
var _eye := Camera3D.new()


func _ready() -> void:
	super()
	add_child(_rig)
	_eye.fov = HunterCamera.BASE_FOV
	_eye.near = 0.03
	add_child(_eye)
	arms = FpArms.new()
	_rig.add_child(arms)
	arms.setup(0.0)


## Puts the weapon at its carrying position (aim = false) or at the eye (aim = true).
func hold_weapon(id: String, action: String = "idle", time: float = 0.0, aim: bool = false) -> void:
	if weapon == null or str(weapon.weapon_id) != id:
		if weapon != null:
			weapon.free()
		weapon = (load("res://scenes/weapons/%s.tscn" % id) as PackedScene).instantiate() as WeaponModel
		_rig.add_child(weapon)
		arms.follow(weapon.hand_right, weapon.hand_left)
	weapon.pose_at(StringName(action), time)
	var base := Transform3D(Basis.from_euler(weapon.hip_rotation * (PI / 180.0)), weapon.hip_position)
	if aim:
		base = weapon.sight.transform.affine_inverse()
	weapon.transform = base * weapon.view_pose.transform
	arms.update(0.0)
	for a in arms.solver.arms:
		a.ready = false


func eye_view() -> void:
	_eye.make_current()
