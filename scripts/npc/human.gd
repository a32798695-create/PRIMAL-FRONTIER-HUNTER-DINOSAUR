## One person of the world: body, movement over the terrain, animation, perception of hits. What the person wants is decided
## by its HumanBrain. Moves without the physics solver: heights and obstacles come from WorldInfo, so a camp costs little.
class_name Human
extends AnimatableBody3D

signal arrived()
signal went_down(info: DamageInfo)

const MODEL_DIR := "res://assets/models/humans/"
const WALK := 1.25
const RUN := 3.7
const TURN_SPEED := 4.2
const BODY_RADIUS := 0.32
## Distance to the camera -> seconds between two animation updates.
const NEAR := 28.0
const MIDDLE := 65.0

## &"worker", &"researcher", &"trader", &"hunter", &"ranger"
var role: StringName = &"worker"
var model_id: StringName = &"worker"
var display_name: String = ""
var brain: HumanBrain
var animator: HumanAnimator
var look: HumanLook
var skeleton: Skeleton3D
var gun: HandGun
var health: float = 80.0
var max_health: float = 80.0
## Hidden in a tent or asleep: not drawn, not hittable.
var indoors: bool = false
var defeated: bool = false
var velocity: Vector3 = Vector3.ZERO
var model: Node3D

var _goal: Vector3 = Vector3.INF
var _goal_speed: float = 0.0
var _stop_at: float = 0.3
var _want_yaw: float = NAN
var _speed: float = 0.0
var _push: Vector3 = Vector3.ZERO
var _steer: Vector3 = Vector3.ZERO
var _steer_wait: float = 0.0
var _stuck_time: float = 0.0
var _best_left: float = INF
var _anim_wait: float = 0.0
var _think_wait: float = 0.0
var _think_total: float = 0.0
var _camera_distance: float = 0.0
var _on_screen: bool = true
var _last_phase: float = 0.0
var _hitbox: Hitbox
var _helpless: float = 0.0
var _slow: float = 0.0
var _shift_to: Vector3 = Vector3.ZERO
var _shift_left: float = 0.0
var _lift: float = 0.0


static func create(p_model: StringName, p_role: StringName) -> Human:
	var h := Human.new()
	h.model_id = p_model
	h.role = p_role
	h.name = str(p_model).to_pascal_case()
	return h


func _ready() -> void:
	sync_to_physics = false
	collision_layer = 1 << 4
	collision_mask = 0
	add_to_group(&"npcs")
	model = (load(MODEL_DIR + str(model_id) + ".tscn") as PackedScene).instantiate() as Node3D
	add_child(model)
	skeleton = model.get_node("Rig/Skeleton3D") as Skeleton3D
	animator = HumanAnimator.new(model.get_node("AnimationPlayer") as AnimationPlayer, skeleton.motion_scale)
	animator.finished.connect(_on_clip_finished)
	look = HumanLook.new()
	look.setup(skeleton)
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = BODY_RADIUS
	capsule.height = 1.8
	shape.shape = capsule
	shape.position.y = 0.9
	add_child(shape)
	_hitbox = Hitbox.new()
	_hitbox.actor = self
	_hitbox.add_child(shape.duplicate())
	add_child(_hitbox)
	var seen := VisibleOnScreenNotifier3D.new()
	seen.aabb = AABB(Vector3(-0.8, 0, -0.8), Vector3(1.6, 2.1, 1.6))
	seen.screen_entered.connect(func() -> void: _on_screen = true)
	seen.screen_exited.connect(func() -> void: _on_screen = false)
	add_child(seen)
	if has_meta(&"size"):
		model.scale = Vector3.ONE * float(get_meta(&"size"))
	if has_meta(&"tint"):
		_tint(get_meta(&"tint"))
	animator.move(0.0)
	animator.advance(randf() * 3.0)
	if brain != null:
		brain.start()


# --- Orders -------------------------------------------------------------------------------------------------------

func go(to: Vector3, speed: float = WALK, stop_at: float = 0.3) -> void:
	_goal = to
	_goal_speed = speed
	_stop_at = stop_at
	_want_yaw = NAN
	_stuck_time = 0.0
	_best_left = INF
	_steer_wait = 0.0


func stop() -> void:
	_goal = Vector3.INF


## Carries the person over a short way without steps: clips like sitting down start and end beside their origin.
func shift(to: Vector3, seconds: float) -> void:
	_shift_to = to
	_shift_left = seconds


func face(yaw: float) -> void:
	_want_yaw = yaw


func face_point(p: Vector3) -> void:
	var d := p - global_position
	if Vector2(d.x, d.z).length_squared() > 0.01:
		_want_yaw = atan2(-d.x, -d.z)


func is_moving() -> bool:
	return _goal != Vector3.INF


func yaw_error() -> float:
	return 0.0 if is_nan(_want_yaw) else absf(angle_difference(global_rotation.y, _want_yaw))


## Raises the person onto a seat or platform relative to the ground.
func set_lift(metres: float) -> void:
	_lift = metres


func take_gun(weapon_id: StringName) -> void:
	var data := Db.weapon(weapon_id)
	if data == null or not ResourceLoader.exists(data.scene_path):
		return
	gun = HandGun.give(model, load(data.scene_path) as PackedScene)
	animator.gait = &"rifle"


func _tint(color: Color) -> void:
	for m: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", false):
		var mat := m.get_surface_override_material(0) as BaseMaterial3D
		if mat != null:
			mat = mat.duplicate() as BaseMaterial3D
			mat.albedo_color = color
			m.set_surface_override_material(0, mat)


func set_indoors(on: bool) -> void:
	indoors = on
	visible = not on
	collision_layer = 0 if on else 1 << 4
	_hitbox.process_mode = Node.PROCESS_MODE_DISABLED if on else Node.PROCESS_MODE_INHERIT


func is_on_screen() -> bool:
	return _on_screen


## A beaten person gets up and runs away from a point; NpcPopulation removes it later.
func get_up_and_leave(from: Vector3) -> void:
	var rise := animator.act(&"get_up", 0.3)
	await get_tree().create_timer(rise).timeout
	if not is_inside_tree():
		return
	animator.gait = &"plain"
	if gun != null:
		gun.visible = false
	var out := global_position - from
	out.y = 0.0
	go(WorldInfo.ground(global_position + out.normalized().rotated(Vector3.UP, randf_range(-0.5, 0.5)) * 60.0), RUN * 1.1, 2.0)


# --- Actor contract -------------------------------------------------------------------------------------------------

func is_alive() -> bool:
	return not defeated


func get_faction() -> StringName:
	return &"human"


func get_visibility_factor() -> float:
	return 0.0 if indoors else (0.55 if animator.current in [&"cower", &"rifle_sneak"] else 1.0)


func get_body_radius() -> float:
	return BODY_RADIUS


func eye_position() -> Vector3:
	return global_position + Vector3.UP * (0.9 if animator.current == &"cower" else 1.6)


func apply_damage(info: DamageInfo) -> void:
	if defeated or indoors:
		return
	if brain != null and not brain.accepts_damage(info):
		return
	health -= info.amount
	_push += info.direction * Vector3(1, 0, 1) * clampf(info.impulse, 0.0, 9.0)
	if health <= 0.0:
		_go_down(info)
		return
	Audio.play_3d(&"npc.hurt", eye_position())
	if brain != null:
		brain.on_hurt(info)


## Effects of dinosaur abilities: stun, pin, slow, panic, blind.
func apply_status(id: StringName, seconds: float, _strength: float = 1.0, source: Node = null) -> void:
	if defeated or indoors:
		return
	match id:
		&"stun", &"pin":
			_helpless = maxf(_helpless, seconds)
			stop()
			animator.hold(&"down" if id == &"pin" else &"cower", 0.2, false)
		&"slow":
			_slow = maxf(_slow, seconds)
		_:
			if brain != null:
				brain.on_status(id, seconds, source as Node3D)


func _go_down(info: DamageInfo) -> void:
	defeated = true
	stop()
	look.attention = 0.0
	look.aim_pitch = 0.0
	Audio.play_3d(&"npc.hurt", eye_position(), 3.0)
	if _push.length() < 2.0:
		_push += info.direction * Vector3(1, 0, 1) * 2.5
	# falls in the direction of the blow
	if _push.length() > 0.5:
		global_rotation.y = atan2(-_push.x, -_push.z)
	_want_yaw = NAN
	animator.act(&"fall", 0.12, 1.25)
	collision_layer = 0
	went_down.emit(info)
	Events.npc_defeated.emit(self, info.source)


# --- Every frame ----------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	_camera_distance = cam.global_position.distance_to(global_position) if cam != null else 0.0
	_think_wait -= delta
	_think_total += delta
	_slow = maxf(_slow - delta, 0.0)
	if _helpless > 0.0:
		_helpless -= delta
		_think_wait = 0.1
		if _helpless <= 0.0 and not defeated:
			animator.release()
	elif _think_wait <= 0.0 and brain != null and not defeated:
		_think_wait = 0.2 if _camera_distance < 90.0 else 0.5
		brain.think(_think_total)
		_think_total = 0.0
	if indoors:
		return
	_move(delta)
	_animate(delta)


func _animate(delta: float) -> void:
	if not animator.busy:
		animator.move(_speed)
	_anim_wait += delta
	var pause := 0.0
	if not _on_screen:
		pause = 0.4
	elif _camera_distance > MIDDLE:
		pause = 0.1
	elif _camera_distance > NEAR:
		pause = 0.045
	look.active = _on_screen and _camera_distance < MIDDLE
	if _anim_wait < pause:
		return
	animator.advance(_anim_wait)
	_anim_wait = 0.0
	if _speed > 0.3 and _camera_distance < 24.0:
		var p := animator.phase()
		if (_last_phase < 0.25 and p >= 0.25) or (_last_phase < 0.75 and p >= 0.75):
			Audio.play_3d(&"npc.step", global_position, -4.0 if _speed < 2.0 else 0.0, randf_range(0.94, 1.06))
		_last_phase = p


func _move(delta: float) -> void:
	if _shift_left > 0.0:
		var part := minf(delta / _shift_left, 1.0)
		global_position = global_position.lerp(_shift_to, part)
		_shift_left -= delta
		velocity = Vector3.ZERO
		_speed = 0.0
		return
	var wish := Vector3.ZERO
	if _goal != Vector3.INF:
		var d := _goal - global_position
		d.y = 0.0
		var left := d.length()
		if left <= _stop_at:
			_goal = Vector3.INF
			arrived.emit()
			if brain != null and not defeated:
				brain.on_arrived()
		else:
			_watch_progress(left, delta)
			_steer_wait -= delta
			if _steer_wait <= 0.0:
				_steer_wait = 0.16
				_steer = _avoid(d / left, minf(left, 3.5))
			# slows down for the last metre instead of stopping dead
			wish = _steer * minf(_goal_speed, maxf(0.45, left * 1.9))
	elif _speed < 0.05 and _push == Vector3.ZERO and is_nan(_want_yaw):
		return
	if animator.busy:
		wish = Vector3.ZERO
	elif _slow > 0.0:
		wish *= 0.45
	velocity = velocity.move_toward(wish, (5.5 if wish.length() > velocity.length() else 7.0) * delta)
	_speed = velocity.length()
	_push = _push.move_toward(Vector3.ZERO, 11.0 * delta)
	var p := global_position + (velocity + _push) * delta
	p.y = WorldInfo.height(p.x, p.z) + _lift
	global_position = p
	_turn(delta)


func _turn(delta: float) -> void:
	var yaw := global_rotation.y
	if _speed > 0.25:
		yaw = atan2(-velocity.x, -velocity.z)
	elif not is_nan(_want_yaw):
		yaw = _want_yaw
		if absf(angle_difference(global_rotation.y, yaw)) < 0.01:
			_want_yaw = NAN
	else:
		return
	global_rotation.y = rotate_toward(global_rotation.y, yaw, TURN_SPEED * (1.5 if _speed > 2.5 else 1.0) * delta)


## Walking direction that passes trunks, tents and boulders on the nearer side.
func _avoid(dir: Vector3, reach: float) -> Vector3:
	var here := Vector2(global_position.x, global_position.z)
	var d := Vector2(dir.x, dir.z)
	var best := reach
	var hit := Vector3.ZERO
	var end := Vector2(_goal.x, _goal.z)
	for o: Vector3 in WorldInfo.obstacles_near(here.x, here.y, reach + 0.6):
		var to := Vector2(o.x, o.y) - here
		var along := to.dot(d)
		# a bench is no obstacle on the way to the place in front of it
		var room := minf(o.z + BODY_RADIUS + 0.12, end.distance_to(Vector2(o.x, o.y)) - 0.06)
		if along < 0.0 or along > best + room or absf(to.cross(d)) > room:
			continue
		best = along
		hit = Vector3(o.x, o.y, room)
	if hit == Vector3.ZERO:
		return dir
	var away := Vector2(hit.x, hit.y) - here
	var side := 1.0 if away.cross(d) > 0.0 else -1.0
	var gap := away.length()
	var angle := asin(clampf((hit.z + 0.13) / maxf(gap, 0.01), 0.0, 1.0))
	var out := away.normalized().rotated(angle * side)
	return Vector3(out.x, 0, out.y)


func _watch_progress(left: float, delta: float) -> void:
	if left < _best_left - 0.25:
		_best_left = left
		_stuck_time = 0.0
		return
	_stuck_time += delta
	if _stuck_time > 3.0:
		_goal = Vector3.INF
		if brain != null:
			brain.on_stuck()


func _on_clip_finished(clip: StringName) -> void:
	if clip == &"fall":
		animator.hold(&"down", 0.3, false)
	elif brain != null and not defeated:
		brain.on_clip_finished(clip)
