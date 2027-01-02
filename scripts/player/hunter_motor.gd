## Moves the hunter's body: walking, sprinting, crouching, jumping, steps, slopes, wading and swimming.
## Runs inside the physics tick; the camera reads the results and smooths them.
class_name HunterMotor
extends Node

signal stepped(left_foot: bool, surface: StringName, speed: float)
signal landed(fall_speed: float)
signal jumped()
signal stance_toggled(crouched: bool)
signal swimming_changed(swimming: bool)

const WALK_SPEED := 3.5
const SPRINT_SPEED := 6.8
const CROUCH_SPEED := 1.75
const SWIM_SPEED := 1.9
const SWIM_SPRINT_SPEED := 2.8
const AIM_FACTOR := 0.55
const ACCEL_GROUND := 17.0
const ACCEL_SPRINT := 9.5
const DECEL_GROUND := 21.0
const ACCEL_AIR := 3.2
const ACCEL_WATER := 4.5
const GRAVITY := 14.5
const JUMP_SPEED := 4.5
const COYOTE_TIME := 0.10
const JUMP_BUFFER := 0.12
const STEP_HEIGHT := 0.42
const EDGE_REACH := 0.12
const STAND_HEIGHT := 1.80
const CROUCH_HEIGHT := 1.18
const RADIUS := 0.34
const WADE_FROM := 0.25
const SWIM_DEPTH := 1.38
const FLOAT_DEPTH := 1.34
## Falls faster than this (about 4.2 m) hurt.
const SAFE_FALL_SPEED := 11.0

## Set by Hunter every tick.
var move_input := Vector2.ZERO
var wants_sprint: bool = false
var aiming: bool = false
var speed_multiplier: float = 1.0
## Written by HunterStatus: 0 = held down, 1 = free.
var status_factor: float = 1.0
var can_sprint: bool = true

var crouched: bool = false
var sprinting: bool = false
var swimming: bool = false
## Metres of water above the feet.
var submersion: float = 0.0
var on_floor: bool = true
var surface: StringName = &"grass"
## Horizontal speed in m/s and the phase of the walk cycle: one unit = two steps.
var ground_speed: float = 0.0
var stride_phase: float = 0.0
## Height added by step-ups that the camera still has to smooth away.
var step_lift: float = 0.0

var _body: CharacterBody3D
var _shape: CapsuleShape3D
var _collider: CollisionShape3D
var _air_time: float = 0.0
var _jump_wish: float = 0.0
var _fall_speed: float = 0.0
var _half_step: int = 0
var _motion := PhysicsTestMotionParameters3D.new()
var _motion_result := PhysicsTestMotionResult3D.new()


func setup(body: CharacterBody3D, collider: CollisionShape3D) -> void:
	_body = body
	_collider = collider
	_shape = collider.shape as CapsuleShape3D
	_apply_height(STAND_HEIGHT)
	body.floor_max_angle = deg_to_rad(47.0)
	body.floor_snap_length = 0.35
	body.floor_constant_speed = true
	body.platform_on_leave = CharacterBody3D.PLATFORM_ON_LEAVE_DO_NOTHING


func request_jump() -> void:
	if status_factor > 0.3:
		_jump_wish = JUMP_BUFFER


func toggle_crouch() -> void:
	set_crouched(not crouched)


## Returns false when there is no room to stand up.
func set_crouched(on: bool) -> bool:
	if on == crouched:
		return true
	if on and swimming:
		return false
	if not on and not _has_headroom():
		return false
	crouched = on
	_apply_height(CROUCH_HEIGHT if on else STAND_HEIGHT)
	stance_toggled.emit(on)
	return true


func teleport(position: Vector3) -> void:
	_body.global_position = position
	_body.velocity = Vector3.ZERO
	_fall_speed = 0.0
	step_lift = 0.0


func tick(delta: float) -> void:
	_read_water()
	var v := _body.velocity
	var wish := _wish_direction()
	var target := wish * _target_speed(wish)
	var flat := Vector3(v.x, 0.0, v.z)
	flat = flat.move_toward(target, _acceleration(flat, target) * delta)
	v.x = flat.x
	v.z = flat.z
	if swimming:
		v.y = _swim_vertical(v.y, delta)
	else:
		v.y = _fall_vertical(v.y, delta)
	_body.velocity = v
	_fall_speed = maxf(-v.y, 0.0)
	var was_on_floor := on_floor
	if on_floor and not swimming and flat.length_squared() > 0.04:
		_step_up(flat * delta)
	_body.move_and_slide()
	on_floor = _body.is_on_floor() or swimming
	_keep_above_ground()
	_after_move(delta, was_on_floor)


# --- horizontal -----------------------------------------------------------------------------------

func _wish_direction() -> Vector3:
	var b := _body.global_transform.basis
	var d := b.x * move_input.x - b.z * move_input.y
	d.y = 0.0
	return d.limit_length(1.0)


func _target_speed(wish: Vector3) -> float:
	return _free_speed(wish) * status_factor


func _free_speed(wish: Vector3) -> float:
	var forward := move_input.y > 0.35 and absf(move_input.x) <= move_input.y * 1.35
	sprinting = wants_sprint and can_sprint and forward and not aiming and not crouched and wish.length_squared() > 0.25
	if swimming:
		return SWIM_SPRINT_SPEED if sprinting else SWIM_SPEED
	var s := CROUCH_SPEED if crouched else (SPRINT_SPEED if sprinting else WALK_SPEED)
	if aiming:
		s *= AIM_FACTOR if not crouched else 0.75
	if move_input.y < -0.2:
		s *= 0.78
	s *= speed_multiplier
	if on_floor and wish.length_squared() > 0.01:
		# uphill costs speed, downhill gives a little
		var climb := -_body.get_floor_normal().dot(wish.normalized())
		s *= clampf(1.0 - climb * 0.7, 0.5, 1.08)
	if submersion > WADE_FROM:
		s *= lerpf(1.0, 0.42, clampf((submersion - WADE_FROM) / (SWIM_DEPTH - WADE_FROM), 0.0, 1.0))
	return s


func _acceleration(flat: Vector3, target: Vector3) -> float:
	if swimming:
		return ACCEL_WATER
	if not on_floor:
		return ACCEL_AIR
	if target.length_squared() < flat.length_squared() * 0.8:
		return DECEL_GROUND
	return ACCEL_SPRINT if sprinting and flat.length() > WALK_SPEED else ACCEL_GROUND


# --- vertical -------------------------------------------------------------------------------------

func _fall_vertical(vy: float, delta: float) -> float:
	_jump_wish = maxf(_jump_wish - delta, 0.0)
	_air_time = 0.0 if on_floor else _air_time + delta
	if _jump_wish > 0.0 and _air_time <= COYOTE_TIME:
		_jump_wish = 0.0
		if crouched:
			set_crouched(false)
			return vy
		_air_time = COYOTE_TIME + 1.0
		on_floor = false
		jumped.emit()
		return JUMP_SPEED * (0.75 if submersion > 0.5 else 1.0)
	if on_floor and vy <= 0.0:
		return -0.5
	return maxf(vy - GRAVITY * delta, -45.0)


func _swim_vertical(vy: float, delta: float) -> float:
	_air_time = 0.0
	var pull := (submersion - FLOAT_DEPTH) * 7.0
	if _jump_wish > 0.0:
		_jump_wish = 0.0
		pull += 9.0
	return lerpf(vy, clampf(pull, -2.0, 2.6), 1.0 - exp(-5.0 * delta))


func _read_water() -> void:
	var p := _body.global_position
	var w := WorldInfo.water_height(p.x, p.z)
	submersion = 0.0 if w == -INF else maxf(w - p.y, 0.0)
	# the lower exit threshold keeps the state from flickering on waves and shallow slopes
	var deep := submersion > (SWIM_DEPTH if not swimming else SWIM_DEPTH - 0.28)
	if deep != swimming:
		swimming = deep
		if swimming:
			set_crouched(false)
		swimming_changed.emit(swimming)


# --- stairs, roots and ledges ---------------------------------------------------------------------

## Lifts the body over low obstacles before the slide would stop it. Sweeps: forward to the wall, up, over the edge, down.
func _step_up(motion: Vector3) -> void:
	var from := _body.global_transform
	if not _sweep(from, motion):
		return
	var n := _motion_result.get_collision_normal(0)
	if n.angle_to(Vector3.UP) < _body.floor_max_angle:
		return
	var wall := Vector3(n.x, 0.0, n.z).normalized()
	if wall.dot(motion.normalized()) > -0.2:
		return
	# The round bottom of the capsule only rests on an edge when its axis is well past it, otherwise it would slide back down.
	var over := _motion_result.get_travel() - wall * EDGE_REACH
	var up := Vector3.UP * STEP_HEIGHT
	if _sweep(from, up):
		up = _motion_result.get_travel()
	var raised := from.translated(up)
	if up.y < 0.06 or _sweep(raised, over):
		return
	if not _sweep(raised.translated(over), -up):
		return
	if _motion_result.get_collision_normal(0).angle_to(Vector3.UP) > _body.floor_max_angle:
		return
	var gain := up.y + _motion_result.get_travel().y
	if gain < 0.03:
		return
	_body.global_position += over + Vector3.UP * (gain + 0.005)
	step_lift += gain


func _sweep(from: Transform3D, motion: Vector3) -> bool:
	_motion.from = from
	_motion.motion = motion
	_motion.margin = 0.002
	return PhysicsServer3D.body_test_motion(_body.get_rid(), _motion, _motion_result)


## Terrain collision streams in around the player; until it exists the analytic height carries the body.
func _keep_above_ground() -> void:
	var p := _body.global_position
	var g := WorldInfo.height(p.x, p.z)
	if p.y < g - 0.6 and p.y > g - 40.0 and not _has_floor_below(p):
		_body.global_position.y = g + 0.02
		_body.velocity.y = 0.0
		on_floor = true


## Under the terrain surface but with something solid below the feet: a cave or tunnel, not a fall through the world.
func _has_floor_below(p: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.5, p + Vector3.DOWN * 6.0, 1)
	return not _body.get_world_3d().direct_space_state.intersect_ray(q).is_empty()


# --- results --------------------------------------------------------------------------------------

func _after_move(delta: float, was_on_floor: bool) -> void:
	var real := _body.get_real_velocity()
	ground_speed = Vector2(real.x, real.z).length() if on_floor else ground_speed
	if on_floor and not was_on_floor and not swimming:
		landed.emit(_fall_speed)
		_half_step = int(floor(stride_phase * 2.0))
	if not on_floor or ground_speed < 0.25:
		return
	surface = _find_surface()
	stride_phase += ground_speed * delta / (stride_length() * 2.0)
	var half := int(floor(stride_phase * 2.0))
	if half != _half_step:
		_half_step = half
		stepped.emit(half % 2 == 0, surface, ground_speed)


## Metres per step; longer when faster.
func stride_length() -> float:
	if swimming:
		return 1.3
	return clampf(0.50 + ground_speed * 0.105, 0.58, 1.20)


func _find_surface() -> StringName:
	if submersion > 0.08:
		return &"water"
	for i in _body.get_slide_collision_count():
		var c := _body.get_slide_collision(i)
		var other := c.get_collider()
		if c.get_normal().y > 0.6 and other != null and other.has_meta(&"surface"):
			return StringName(str(other.get_meta(&"surface")))
	var p := _body.global_position
	return WorldInfo.surface(p.x, p.z)


func _apply_height(h: float) -> void:
	_shape.radius = RADIUS
	_shape.height = h
	_collider.position.y = h * 0.5


func _has_headroom() -> bool:
	return not _sweep(_body.global_transform, Vector3.UP * (STAND_HEIGHT - CROUCH_HEIGHT))
