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
	arms.setup(54.0)


## Puts the weapon at its carrying position (aim = false) or at the eye (aim = true).
func hold_weapon(id: String, action: String = "idle", time: float = 0.0, aim: bool = false) -> void:
	if weapon == null or str(weapon.weapon_id) != id:
		if weapon != null:
			weapon.free()
		weapon = (load("res://scenes/weapons/%s.tscn" % id) as PackedScene).instantiate() as WeaponModel
		_rig.add_child(weapon)
		weapon.enter_view()
		arms.follow(weapon.hand_right, weapon.hand_left)
	weapon.pose_at(StringName(action), time)
	var base := Transform3D(Basis.from_euler(weapon.hip_rotation * (PI / 180.0)), weapon.hip_position)
	if aim:
		base = weapon.sight.transform.affine_inverse()
	weapon.transform = base * weapon.view_pose.transform
	# the eye sees the weapon through its own lens; from outside everything is drawn plainly
	var fov := weapon.aim_view_fov if aim else weapon.view_fov
	weapon.set_view_fov(fov)
	arms.set_view_fov(fov)
	arms.update(0.0)
	for a in arms.solver.arms:
		a.ready = false


## For pictures from outside: no lens tricks.
func plain_view() -> void:
	for n: Node in _rig.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		for i in mi.get_surface_override_material_count():
			var m := mi.get_surface_override_material(i) as BaseMaterial3D
			if m != null:
				m.use_fov_override = false
				m.use_z_clip_scale = false


func eye_view(fov: float = HunterCamera.BASE_FOV) -> void:
	_eye.fov = fov
	_eye.make_current()
