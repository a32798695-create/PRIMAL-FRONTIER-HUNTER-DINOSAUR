## First-person camera: everything the head does. Reads the motor and the weapon, never moves the body (except its yaw).
##
## The node is top level. Physics moves the body in ticks; here the position is interpolated between the last two ticks and then
## smoothed vertically, so steps, stairs and slopes never jolt the picture. All extra motion is an offset of the child Camera3D.
class_name HunterCamera
extends Node3D

const BASE_FOV := 62.0
const SPRINT_FOV := 5.5
const MAX_PITCH := 84.0
const EYE_STAND := 1.66
const EYE_CROUCH := 1.02
const EYE_SWIM := 1.46
const LEAN_DEG := 1.1

## Look angles in degrees.
var pitch: float = 0.0
## Rotation of the last frame in degrees, used by the view model for inertia.
var look_delta := Vector2.ZERO
## Smoothed values the view model shares.
var bob_amount: float = 0.0
var stride_phase: float = 0.0

## Written by WeaponController and Binoculars every frame.
var aim_blend: float = 0.0
var target_fov: float = BASE_FOV
var fov_speed: float = 10.0
## Amplitude in degrees of the slow drift while aiming.
var sway_deg: float = 0.0
var sensitivity_scale: float = 1.0

@onready var camera: Camera3D = $Camera3D

var _body: CharacterBody3D
var _motor: HunterMotor
var _vitals: HunterVitals
var _from := Vector3.ZERO
var _to := Vector3.ZERO
var _eye: float = EYE_STAND
var _lift: float = 0.0
var _smooth_y: float = 0.0
var _lean: float = 0.0
var _time: float = 0.0
var _bob_phase_speed: float = 0.0
var _trauma: float = 0.0
var _noise := FastNoiseLite.new()
## x pitch, y yaw, z roll in degrees.
var _recoil := Spring3.new(3.4, 0.62)
var _landing := Spring3.new(2.6, 0.55)
var _death: float = 0.0
var _dead: bool = false


func _ready() -> void:
	top_level = true
	_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise.frequency = 1.0
	Events.camera_shake.connect(_on_camera_shake)


func setup(body: CharacterBody3D, motor: HunterMotor, vitals: HunterVitals) -> void:
	_body = body
	_motor = motor
	_vitals = vitals
	motor.landed.connect(_on_landed)
	snap()


## Forget the past after a teleport.
func snap() -> void:
	_from = _body.global_position
	_to = _from
	_smooth_y = _to.y
	_lift = 0.0
	_motor.step_lift = 0.0
	_eye = EYE_CROUCH if _motor.crouched else EYE_STAND
	_place(0.0)


## Called after every physics tick.
func remember_tick() -> void:
	_from = _to
	_to = _body.global_position
	_lift = minf(_lift + _motor.step_lift, 0.6)
	# the step-up already moved the body; start the interpolation from the raised point and let _lift bring the eye up softly
	_from.y += _motor.step_lift
	_motor.step_lift = 0.0


func set_dead(on: bool) -> void:
	_dead = on
	if not on:
		_death = 0.0


## Weapon recoil: degrees up, degrees sideways. Most of it springs back, a part stays and has to be corrected by hand.
func kick(up: float, side: float) -> void:
	pitch = clampf(pitch + up * 0.22, -MAX_PITCH, MAX_PITCH)
	_body.rotation.y -= deg_to_rad(side * 0.22)
	var k := 21.0
	_recoil.kick(Vector3(up * k, side * k * 0.8, side * k * 0.45))
	add_trauma(clampf(up * 0.045, 0.0, 0.4))


func add_trauma(amount: float) -> void:
	_trauma = clampf(_trauma + amount, 0.0, 1.0)


## Direction a shot leaves the eye, without weapon spread.
func forward() -> Vector3:
	return -camera.global_transform.basis.z


func update(delta: float) -> void:
	_time += delta
	_look(delta)
	_place(delta)
	_offsets(delta)
	_zoom(delta)


func _look(delta: float) -> void:
	var look := PlayerInput.consume_look(delta)
	if _dead:
		look = Vector2.ZERO
	# the same finger movement covers the same distance on screen, whatever the zoom
	var zoom := tan(deg_to_rad(camera.fov * 0.5)) / tan(deg_to_rad(BASE_FOV * 0.5))
	look *= sensitivity_scale * minf(zoom, 1.0) * lerpf(1.0, float(Settings.get_value(&"controls/aim_sensitivity")) / 0.6, aim_blend)
	look_delta = look
	_body.rotation.y = wrapf(_body.rotation.y - deg_to_rad(look.x), -PI, PI)
	pitch = clampf(pitch + look.y, -MAX_PITCH, MAX_PITCH)


func _place(delta: float) -> void:
	var p := _from.lerp(_to, Engine.get_physics_interpolation_fraction())
	if delta > 0.0:
		_lift = lerpf(_lift, 0.0, 1.0 - exp(-11.0 * delta))
		# on the ground follow height changes softly, in the air exactly
		_smooth_y = lerpf(_smooth_y, p.y, 1.0 - exp(-(28.0 if _motor.on_floor else 90.0) * delta))
		_smooth_y = clampf(_smooth_y, p.y - 0.25, p.y + 0.25)
		var want := EYE_SWIM if _motor.swimming else (EYE_CROUCH if _motor.crouched else EYE_STAND)
		_eye = lerpf(_eye, want, 1.0 - exp(-9.0 * delta))
	else:
		_smooth_y = p.y
	p.y = _smooth_y + _eye - _lift
	global_position = p
	global_rotation = Vector3(deg_to_rad(pitch), _body.rotation.y, 0.0)


func _offsets(delta: float) -> void:
	var bob_setting := float(Settings.get_value(&"game/head_bob"))
	var shake_setting := float(Settings.get_value(&"game/camera_shake"))
	var moving := _motor.on_floor and not _motor.swimming and _motor.ground_speed > 0.3
	var want := clampf(_motor.ground_speed / HunterMotor.SPRINT_SPEED, 0.0, 1.05) if moving else 0.0
	bob_amount = lerpf(bob_amount, want, 1.0 - exp(-7.0 * delta))
	_advance_phase(delta, moving)
	var a := stride_phase * TAU
	var bob := bob_amount * bob_setting * lerpf(1.0, 0.25, aim_blend)
	var pos := Vector3(sin(a) * 0.022, -absf(cos(a)) * 0.046 + 0.029, 0.0) * bob
	var rot := Vector3(-absf(cos(a)) * 0.42 + 0.27, sin(a) * 0.28, -sin(a) * 0.38) * bob

	# breathing, heavier when tired; waves when swimming
	var tired := _vitals.fatigue()
	var breath := sin(_time * lerpf(1.35, 3.4, tired))
	pos.y += breath * lerpf(0.0035, 0.011, tired) * lerpf(1.0, 0.4, aim_blend)
	rot.x += breath * lerpf(0.05, 0.32, tired) * lerpf(1.0, 0.25, aim_blend)
	if _motor.swimming:
		pos.y += sin(_time * 1.7) * 0.05
		rot.z += sin(_time * 0.9) * 1.1

	rot += _aim_drift()

	var local_side := _body.velocity.dot(_body.global_transform.basis.x) / HunterMotor.WALK_SPEED
	_lean = lerpf(_lean, clampf(local_side, -1.3, 1.3), 1.0 - exp(-6.0 * delta))
	rot.z -= _lean * LEAN_DEG * bob_setting * lerpf(1.0, 0.3, aim_blend)

	var land := _landing.update(delta)
	pos.y += land.y * lerpf(0.4, 1.0, bob_setting)
	rot.x += land.x * shake_setting

	rot += _recoil.update(delta)

	_trauma = maxf(_trauma - delta * 1.3, 0.0)
	var t2 := _trauma * _trauma * shake_setting
	if t2 > 0.0001:
		var n := _time * 17.0
		rot += Vector3(_noise.get_noise_2d(n, 3.1), _noise.get_noise_2d(n, 47.7), _noise.get_noise_2d(n, 91.3)) * Vector3(3.2, 2.6, 4.2) * t2
		pos += Vector3(_noise.get_noise_2d(n, 133.0), _noise.get_noise_2d(n, 171.0), 0.0) * 0.06 * t2

	if _dead:
		_death = minf(_death + delta / 1.1, 1.0)
		var d := ease(_death, -2.2)
		pos.y -= d * (_eye - 0.24)
		rot.z += d * 62.0
		rot.x += sin(d * PI) * -9.0
	camera.position = pos
	camera.rotation_degrees = rot


## Steps of the motor are irregular (surface, slopes); the camera follows their phase with a little inertia.
func _advance_phase(delta: float, moving: bool) -> void:
	var want := _motor.ground_speed / (_motor.stride_length() * 2.0) if moving else 0.0
	_bob_phase_speed = lerpf(_bob_phase_speed, want, 1.0 - exp(-8.0 * delta))
	stride_phase += _bob_phase_speed * delta
	if moving:
		var error := wrapf(_motor.stride_phase - stride_phase, -0.5, 0.5)
		stride_phase += error * (1.0 - exp(-4.0 * delta))


## Slow figure of eight of a human holding a rifle; holding the breath almost stops it.
func _aim_drift() -> Vector3:
	if sway_deg <= 0.0001:
		return Vector3.ZERO
	var t := _time * 0.62
	return Vector3(sin(t * 2.0) * 0.55 + sin(t * 5.3 + 1.0) * 0.16, sin(t + 0.6) * 0.85 + sin(t * 3.7) * 0.13, 0.0) * sway_deg


func _zoom(delta: float) -> void:
	var want := target_fov
	if _motor.sprinting and aim_blend < 0.1:
		want += SPRINT_FOV * clampf(_motor.ground_speed / HunterMotor.SPRINT_SPEED, 0.0, 1.0)
	camera.fov = lerpf(camera.fov, want, 1.0 - exp(-fov_speed * delta))


func _on_landed(speed: float) -> void:
	var s := clampf(speed, 0.0, 16.0)
	_landing.kick(Vector3(-s * 1.6, -s * 0.16, 0.0))
	if speed > 7.0:
		add_trauma((speed - 7.0) * 0.06)


func _on_camera_shake(strength: float, duration: float, origin: Vector3) -> void:
	var d := global_position.distance_to(origin)
	# a giant shakes the ground around it, far away only a tremble is left
	var reach := 12.0 + strength * 45.0
	var k := clampf(1.0 - d / reach, 0.0, 1.0)
	add_trauma(strength * k * k * clampf(duration * 2.0, 0.5, 1.2))
