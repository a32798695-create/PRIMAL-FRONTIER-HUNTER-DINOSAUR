## Carries the weapon and the arms in front of the camera. Every kind of motion is one layer; all of them are added up each frame.
##
## hip or aiming position -> crouch, sprint, wall, lowered poses -> look inertia, body inertia, bob, breathing -> animation (ViewPose) -> recoil
class_name ViewModel
extends Node3D

const AIM_STEADY := 0.16
const SWAY_LIMIT := 5.0
## Rotation centre of the recoil: the shoulder end of the stock, in gun space.
const SHOULDER := Vector3(0.0, -0.05, 0.34)
const SPRINT_POS := Vector3(-0.035, -0.040, 0.050)
const SPRINT_ROT := Vector3(-11.0, 40.0, 10.0)
const WALL_POS := Vector3(-0.02, -0.03, 0.13)
const WALL_ROT := Vector3(34.0, 14.0, 6.0)
const LOWERED_POS := Vector3(0.02, -0.30, 0.05)
const LOWERED_ROT := Vector3(-28.0, 16.0, -8.0)
const CROUCH_POS := Vector3(-0.012, 0.010, 0.012)
const CROUCH_ROT := Vector3(0.0, 1.0, 5.0)

var weapon: WeaponModel
var data: WeaponData
var arms: FpArms

## Written by WeaponController: 0 hip .. 1 sights at the eye, linear in time.
var aim: float = 0.0
## Something else needs the hands (binoculars, swimming): the weapon sinks out of the picture.
var lowered: bool = false
var busy: bool = false

var _head: HunterCamera
var _motor: HunterMotor
var _vitals: HunterVitals
var _cache: Dictionary = {}
var _time: float = 0.0
var _sprint: float = 0.0
var _wall: float = 0.0
var _wall_target: float = 0.0
var _low: float = 0.0
var _crouch: float = 0.0
var _look := Spring3.new(3.1, 0.62)
var _inertia := Spring3.new(2.4, 0.55)
var _kick_pos := Spring3.new(6.0, 0.50)
var _kick_rot := Spring3.new(4.6, 0.46)
var _rng := RandomNumberGenerator.new()
var _flash: Node3D
var _flash_left: float = 0.0


func setup(head: HunterCamera, motor: HunterMotor, vitals: HunterVitals) -> void:
	_head = head
	_motor = motor
	_vitals = vitals
	motor.landed.connect(func(speed: float) -> void: _inertia.kick(Vector3(0.0, -minf(speed, 12.0) * 0.055, 0.0)))
	motor.stepped.connect(func(_l: bool, _s: StringName, speed: float) -> void: _inertia.kick(Vector3(0.0, -speed * 0.006, 0.0)))


## Puts another weapon into the hands. The caller plays "raise" afterwards.
func equip(new_data: WeaponData) -> void:
	data = new_data
	if weapon != null:
		weapon.visible = false
		weapon.process_mode = Node.PROCESS_MODE_DISABLED
	weapon = null
	if data == null or not ResourceLoader.exists(data.scene_path):
		return
	if not _cache.has(data.id):
		var w := (load(data.scene_path) as PackedScene).instantiate() as WeaponModel
		add_child(w)
		w.enter_view()
		_cache[data.id] = w
	weapon = _cache[data.id]
	weapon.visible = true
	weapon.process_mode = Node.PROCESS_MODE_INHERIT
	if arms == null:
		arms = FpArms.new()
		add_child(arms)
		arms.setup(weapon.view_fov)
	arms.follow(weapon.hand_right, weapon.hand_left)
	_kick_pos.reset()
	_kick_rot.reset()


## Frees models that are no longer carried.
func keep_only(ids: Array[StringName]) -> void:
	for id: StringName in _cache.keys():
		if id not in ids and _cache[id] != weapon:
			(_cache[id] as Node).queue_free()
			_cache.erase(id)


## The visible shove of a shot. The camera gets its own part from HunterCamera.kick().
func kick() -> void:
	var steady := lerpf(1.0, 0.62, aim)
	var back := data.recoil_kick_back * steady
	var up := data.recoil_pitch_deg * lerpf(1.35, 0.75, aim)
	var side := _rng.randf_range(-1.0, 1.0) * data.recoil_yaw_deg
	_kick_pos.kick(Vector3(side * 0.02, back * 2.2, back * 72.0))
	_kick_rot.kick(Vector3(up * 52.0, side * 34.0, _rng.randf_range(-1.0, 1.0) * up * 20.0))


## Keeps the muzzle flash at the muzzle while it is visible; smoke that has left it stays behind in the world.
func show_flash(effect: Node3D) -> void:
	_flash = effect
	_flash_left = 0.08


## Where the muzzle appears in the world. The weapon is drawn with its own field of view, so effects must be moved to match the picture.
func muzzle_point() -> Vector3:
	return _apparent(weapon.muzzle.global_position) if weapon != null else _head.camera.global_position


func eject_point() -> Transform3D:
	var t := weapon.eject.global_transform
	t.origin = _apparent(t.origin)
	return t


func _apparent(world: Vector3) -> Vector3:
	var cam := _head.camera
	var p := cam.global_transform.affine_inverse() * world
	var k := tan(deg_to_rad(cam.fov * 0.5)) / tan(deg_to_rad(weapon.current_fov * 0.5))
	return cam.global_transform * Vector3(p.x * k, p.y * k, p.z)


func update(delta: float) -> void:
	_time += delta
	if weapon == null:
		return
	weapon.advance(delta)
	_update_states(delta)
	var a := smoothstep(0.0, 1.0, aim)
	var pose := _base_pose(a)
	pose = _offset(pose, _motion(delta, a))
	var anim := weapon.view_pose.transform
	# while aiming, working the action must not throw the sights off the target completely
	var calm := 1.0 if weapon.current_action.begins_with("reload") else lerpf(1.0, 0.45, a)
	pose = pose * Transform3D.IDENTITY.interpolate_with(anim, calm)
	weapon.transform = pose * _recoil(delta)
	var fov := lerpf(weapon.view_fov, weapon.aim_view_fov, a)
	weapon.set_view_fov(fov)
	arms.set_view_fov(fov)
	arms.visible = weapon.visible
	arms.update(delta)
	_flash_left -= delta
	if _flash_left > 0.0 and is_instance_valid(_flash):
		_flash.global_position = muzzle_point()


func _update_states(delta: float) -> void:
	var sprint_wish := 1.0 if _motor.sprinting and not busy and _motor.ground_speed > 4.2 else 0.0
	_sprint = lerpf(_sprint, sprint_wish, 1.0 - exp(-(7.5 if sprint_wish > 0.0 else 11.0) * delta))
	_crouch = lerpf(_crouch, 1.0 if _motor.crouched else 0.0, 1.0 - exp(-6.0 * delta))
	_low = lerpf(_low, 1.0 if lowered else 0.0, 1.0 - exp(-9.0 * delta))
	_wall = lerpf(_wall, _wall_target, 1.0 - exp(-8.0 * delta))


## Called from the physics tick: is there something solid right in front of the muzzle?
func probe_wall(space: PhysicsDirectSpaceState3D, exclude: Array[RID]) -> void:
	if weapon == null:
		return
	var from := _head.camera.global_position
	var reach := absf(weapon.muzzle.position.z + weapon.hip_position.z) + 0.12
	var q := PhysicsRayQueryParameters3D.create(from, from + _head.forward() * reach, 1, exclude)
	var hit := space.intersect_ray(q)
	_wall_target = 0.0 if hit.is_empty() else clampf((reach - from.distance_to(hit["position"])) / (reach * 0.55), 0.0, 1.0)


## True when the muzzle is so close to a wall that a shot makes no sense.
func blocked() -> bool:
	return _wall > 0.6


func _base_pose(a: float) -> Transform3D:
	var hip := _pose(weapon.hip_position, weapon.hip_rotation)
	hip = _offset(hip, _pose(CROUCH_POS * _crouch, CROUCH_ROT * _crouch))
	hip = _offset(hip, _pose(SPRINT_POS * _sprint, SPRINT_ROT * _sprint))
	var wall := smoothstep(0.0, 1.0, _wall) * (1.0 - 0.6 * a)
	var t := hip
	if a > 0.0:
		t = hip.interpolate_with(weapon.sight.transform.affine_inverse(), a)
		# the gun swings up in an arc instead of sliding along a straight line
		t = _offset(t, _pose(Vector3(0.0, -0.016, 0.010) * sin(a * PI), Vector3(1.2, 0.0, 4.5) * sin(a * PI)))
	t = _offset(t, _pose(WALL_POS * wall, WALL_ROT * wall))
	return _offset(t, _pose(LOWERED_POS * _low, LOWERED_ROT * _low))


## Inertia, bob and breathing as one small transform.
func _motion(delta: float, a: float) -> Transform3D:
	var steady := lerpf(1.0, AIM_STEADY, a)
	var rate := _head.look_delta / maxf(delta, 0.001)
	_look.target = Vector3(clampf(-rate.y * 0.016, -SWAY_LIMIT, SWAY_LIMIT), clampf(rate.x * 0.016, -SWAY_LIMIT, SWAY_LIMIT),
			clampf(rate.x * 0.010, -SWAY_LIMIT, SWAY_LIMIT))
	var lag := _look.update(delta) * steady
	var body_velocity := (_motor.get_parent() as CharacterBody3D).velocity
	var local := _head.global_transform.basis.inverse() * body_velocity
	_inertia.target = Vector3(-local.x * 0.0035, clampf(-body_velocity.y, -6.0, 6.0) * 0.0045, -local.z * 0.0022)
	var drag := _inertia.update(delta) * steady

	var amount := _head.bob_amount * steady * lerpf(0.55, 1.0, float(Settings.get_value(&"game/head_bob")))
	# the hands follow the head a little late
	var p := (_head.stride_phase - 0.07) * TAU
	var run := _sprint
	var pos := Vector3(sin(p) * lerpf(0.013, 0.034, run), -absf(cos(p)) * lerpf(0.015, 0.026, run) + 0.009, sin(p * 2.0) * 0.006 * run) * amount
	var rot := Vector3(-absf(cos(p)) * lerpf(0.9, 2.6, run), sin(p) * lerpf(0.8, 4.2, run), -sin(p) * lerpf(1.1, 3.6, run)) * amount

	var tired := _vitals.fatigue()
	var breath := sin(_time * lerpf(1.35, 3.4, tired) - 0.5)
	pos.y += breath * lerpf(0.0022, 0.0065, tired) * steady
	rot.x += breath * lerpf(0.16, 0.5, tired) * steady
	rot.z += sin(_time * 0.53) * 0.35 * steady
	pos += drag + Vector3(-lag.y * 0.0011, lag.x * 0.0009, 0.0)
	rot += lag
	return _pose(pos, rot)


func _recoil(delta: float) -> Transform3D:
	var p := _kick_pos.update(delta)
	var r := _kick_rot.update(delta)
	var turn := Transform3D(Basis.from_euler(r * (PI / 180.0)), Vector3.ZERO)
	var about := Transform3D(Basis.IDENTITY, SHOULDER) * turn * Transform3D(Basis.IDENTITY, -SHOULDER)
	return Transform3D(Basis.IDENTITY, p) * about


func _pose(pos: Vector3, rot_deg: Vector3) -> Transform3D:
	return Transform3D(Basis.from_euler(rot_deg * (PI / 180.0)), pos)


## Moves in camera axes but turns the gun around its own origin, so that layers do not swing it around the eye.
func _offset(t: Transform3D, by: Transform3D) -> Transform3D:
	return Transform3D(by.basis * t.basis, t.origin + by.origin)
