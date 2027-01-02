## Third-person camera of the player's animal. It orbits a point above the shoulders that follows the body with inertia, so a giant
## feels heavy and a raptor quick. Distance and height come from the size of the species. The camera stays out of trunks, rocks, the
## ground and the water, widens its view with speed and trembles with everything heavy around it.
class_name DinoCamera
extends Node3D

const BASE_FOV := 57.0
const RUN_FOV := 8.0
const PITCH_DOWN := -58.0
const PITCH_UP := 30.0
## World and camera blockers (trunks).
const MASK := 1 | (1 << 9)
const LENS := 0.28
## Seconds something thin may pass between the lens and the animal before the camera moves in.
const PATIENCE := 0.28

var yaw: float = 0.0
var pitch: float = -11.0
var camera: Camera3D
## Current distance between the lens and the pivot.
var arm: float = 6.0

var _body: PlayerDinosaur
var _pivot: Vector3 = Vector3.ZERO
var _length: float = 6.0
var _height: float = 1.5
var _lag: float = 9.0
var _hands_off: float = 0.0
var _blocked: float = 0.0
var _trauma: float = 0.0
var _time: float = 0.0
var _dead: bool = false
var _sway: float = 0.0
var _noise := FastNoiseLite.new()
var _probe := PhysicsShapeQueryParameters3D.new()
var _ball := SphereShape3D.new()


func _ready() -> void:
	top_level = true
	camera = Camera3D.new()
	camera.name = "Camera3D"
	camera.fov = BASE_FOV
	camera.near = 0.08
	camera.far = 4000.0
	add_child(camera)
	_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise.frequency = 1.0
	_ball.radius = LENS
	_probe.shape = _ball
	_probe.collision_mask = MASK
	Events.camera_shake.connect(_on_camera_shake)


func setup(body: PlayerDinosaur) -> void:
	_body = body
	_probe.exclude = [body.get_rid()]
	fit()
	snap()
	camera.make_current()


## Takes the measures of the animal; called again when it has grown.
func fit() -> void:
	var s := _body.body_scale
	var long := _body.rig.length * s
	_length = 1.25 + long * 0.74
	_height = minf(_body.rig.hip_height * 1.30, _body.rig.height * 0.80) * s + 0.12
	_lag = lerpf(13.0, 5.5, clampf(pow(_body.data.mass_kg / 9000.0, 0.35), 0.0, 1.0))


## Forget the past after a teleport: the camera stands behind the animal.
func snap() -> void:
	yaw = rad_to_deg(_body.rotation.y)
	pitch = -11.0
	_pivot = _body.global_position + Vector3.UP * _height
	arm = _length
	_place(0.0)


## Flat direction of the view.
func heading() -> Vector3:
	return Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(yaw))


func direction() -> Vector3:
	return Basis.from_euler(Vector3(deg_to_rad(pitch), deg_to_rad(yaw), 0.0)) * Vector3.FORWARD


func set_dead(on: bool) -> void:
	_dead = on


func add_trauma(amount: float) -> void:
	_trauma = clampf(_trauma + amount, 0.0, 1.0)


func update(delta: float) -> void:
	_time += delta
	_look(delta)
	var goal := _body.global_position + Vector3.UP * _height
	var k := 1.0 - exp(-_lag * delta)
	_pivot.x = lerpf(_pivot.x, goal.x, k)
	_pivot.z = lerpf(_pivot.z, goal.z, k)
	_pivot.y = lerpf(_pivot.y, goal.y, 1.0 - exp(-(16.0 if _body.airborne else 6.5) * delta))
	_place(delta)
	_lens(delta)
	_body.camera_distance = camera.global_position.distance_to(_body.global_position)


func _look(delta: float) -> void:
	var look := PlayerInput.consume_look(delta)
	if _dead:
		yaw += 7.0 * delta
		pitch = lerpf(pitch, -24.0, 1.0 - exp(-0.8 * delta))
		return
	yaw = wrapf(yaw - look.x, -180.0, 180.0)
	pitch = clampf(pitch + look.y, PITCH_DOWN, PITCH_UP)
	_hands_off = 0.0 if look.length() > 0.02 else _hands_off + delta
	# Without a hand on the view it drifts behind the running animal; sideways movement does not drag it along.
	if _hands_off > 1.2 and _body.move_speed > _body.data.walk_speed * 0.7:
		var err := wrapf(rad_to_deg(_body.rotation.y) - yaw, -180.0, 180.0)
		var pull := maxf(cos(deg_to_rad(err)), 0.0) * clampf((_hands_off - 1.2) * 0.8, 0.0, 1.0)
		yaw = wrapf(yaw + err * (1.0 - exp(-1.1 * pull * delta)), -180.0, 180.0)


func _place(delta: float) -> void:
	var back := -direction()
	var speed := clampf(_body.move_speed / maxf(_body.data.run_speed, 1.0), 0.0, 1.2)
	# Looking up brings the lens down to the ground behind the animal, so it comes closer.
	var want := _length * lerpf(1.0, 0.66, smoothstep(0.0, PITCH_UP, pitch)) * (1.0 + 0.10 * speed) * (1.2 if _dead else 1.0)
	var free := _free_length(back, want)
	if delta <= 0.0:
		arm = minf(free, want)
	elif free < want - 0.05:
		# Thin things that only pass by are ignored, unless the lens itself would be inside them.
		_blocked += delta
		if _blocked > PATIENCE or _inside(_pivot + back * arm):
			arm = lerpf(arm, free, 1.0 - exp(-14.0 * delta)) if arm > free else lerpf(arm, free, 1.0 - exp(-2.5 * delta))
	else:
		_blocked = 0.0
		arm = lerpf(arm, want, 1.0 - exp(-2.5 * delta))
	var p := _pivot + back * arm
	var low := WorldInfo.height(p.x, p.z) + 0.45
	var water := WorldInfo.water_height(p.x, p.z)
	if water > low - 0.45:
		low = maxf(low, water + 0.3)
	p.y = maxf(p.y, low)
	global_position = p
	var to := _pivot - p
	if to.length_squared() > 0.01 and absf(to.normalized().y) < 0.998:
		look_at(_pivot, Vector3.UP)


## Distance behind the pivot that is free of trunks, rocks and hillsides.
func _free_length(back: Vector3, want: float) -> float:
	var free := want
	for i: int in range(2, 9):
		var t := want * i / 8.0
		var p := _pivot + back * t
		if WorldInfo.height(p.x, p.z) > p.y + 0.9:
			free = maxf(want * (i - 1) / 8.0, 1.2)
			break
	if not is_inside_tree() or not get_world_3d():
		return free
	_probe.transform = Transform3D(Basis.IDENTITY, _pivot)
	_probe.motion = back * free
	var part := get_world_3d().direct_space_state.cast_motion(_probe)
	return maxf(free * part[0], minf(1.0, want)) if part.size() == 2 else free


func _inside(p: Vector3) -> bool:
	_probe.transform = Transform3D(Basis.IDENTITY, p)
	_probe.motion = Vector3.ZERO
	return not get_world_3d().direct_space_state.intersect_shape(_probe, 1).is_empty()


## Framing, speed and trembling live in the child camera, so that the orbit stays clean.
func _lens(delta: float) -> void:
	var speed := clampf((_body.move_speed - _body.data.walk_speed * 1.5) / maxf(_body.data.run_speed - _body.data.walk_speed * 1.5, 1.0), 0.0, 1.3)
	camera.fov = lerpf(camera.fov, BASE_FOV + RUN_FOV * speed, 1.0 - exp(-3.0 * delta))
	# The animal stands a little below the middle, the country ahead stays visible.
	camera.v_offset = arm * 0.085
	_sway = lerpf(_sway, clampf(_body.turn_speed / 90.0, -1.0, 1.0) * speed, 1.0 - exp(-3.0 * delta))
	var amount := float(Settings.get_value(&"game/camera_shake"))
	_trauma = maxf(_trauma - delta * 1.35, 0.0)
	var t := _trauma * _trauma * amount
	var n := _time * 16.0
	var rot := Vector3(0.0, 0.0, -_sway * 1.3)
	var pos := Vector3.ZERO
	if t > 0.0001:
		rot += Vector3(_noise.get_noise_2d(n, 3.1), _noise.get_noise_2d(n, 47.7), _noise.get_noise_2d(n, 91.3)) * Vector3(2.6, 2.0, 2.8) * t
		pos = Vector3(_noise.get_noise_2d(n, 133.0), _noise.get_noise_2d(n, 171.0), 0.0) * 0.035 * _length * t
	camera.rotation_degrees = rot
	camera.position = pos


func _on_camera_shake(strength: float, duration: float, origin: Vector3) -> void:
	if _body == null:
		return
	var reach := 14.0 + strength * 45.0
	var k := clampf(1.0 - _body.global_position.distance_to(origin) / reach, 0.0, 1.0)
	add_trauma(strength * k * k * clampf(duration * 2.0, 0.5, 1.2))
