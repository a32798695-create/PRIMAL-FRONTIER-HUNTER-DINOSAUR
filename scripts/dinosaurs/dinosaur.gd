## One living dinosaur. It owns the body: model, movement over the terrain, animation, hit volumes, health, sedation, attacks, sounds.
## It decides nothing: a DinoBrain (AiBrain for wild animals, PlayerBrain for the player) fills `intent`.
class_name Dinosaur
extends CharacterBody3D

signal damaged(info: DamageInfo)
signal downed(info: DamageInfo)
signal woke_up()
## An attack or ability reached its effective moment.
signal action_landed(action: StringName)
signal action_started(action: StringName)
signal action_ended(action: StringName)

enum Life { ALIVE, SLEEPING, DEAD }

const GRAVITY := 17.0
## Where a stomp comes down, as a share of the distance to the muzzle.
const STOMP_AT := 0.5
const FADE_SECONDS := 1.3
const LYING: Array[StringName] = [&"rest", &"sleep"]

static var _fade_materials: Dictionary = {}

@export var data: DinosaurData
@export var rig: DinoRig

var health: float = 100.0
var max_health: float = 100.0
## 1 rested .. 0 exhausted; running uses it up.
var stamina: float = 1.0
## Sedation units in the blood; asleep at data.tranq_resistance.
var sedation: float = 0.0
## &"", &"alpha" or &"albino"
var variant: StringName = &""
## 0..1 inside the species, see body_scale.
var size_roll: float = 0.5
var body_scale: float = 1.0
var life: Life = Life.ALIVE
var brain: DinoBrain
var intent: DinoIntent = DinoIntent.new()
var status: DinoStatus = DinoStatus.new()
var abilities: DinoAbilities
var animator: DinoAnimator
var poser: DinoPoser
var skeleton: Skeleton3D
var mesh: MeshInstance3D
var model: Node3D
## Ground speed in m/s and turning in deg/s (positive = right).
var move_speed: float = 0.0
var turn_speed: float = 0.0
var swimming: bool = false
var airborne: bool = false
## Distance to the camera, refreshed a few times per second by whoever manages the animal.
var camera_distance: float = 0.0
## 0 full, 1 half, 2 quarter animation rate.
var detail: int = 0
## Multipliers of player animals (needs, growth). agility: how briskly the body answers in turns and starts.
var power: float = 1.0
var pace: float = 1.0
var agility: float = 1.0

var _steps: DinoSteps
var _preview: bool = false
var _preview_action: StringName = &""
var _posture: StringName = &""
var _posture_busy: float = 0.0
var _action: StringName = &""
var _action_clip: StringName = &""
var _action_time: float = 0.0
var _action_hit: float = 0.0
var _action_end: float = 0.0
var _action_target: Node3D
var _action_rooted: bool = true
var _landed: bool = true
var _cooldown: float = 0.0
var _push: Vector3 = Vector3.ZERO
var _fall_speed: float = 0.0
var _debt: float = 0.0
var _frame: int = 0
var _tilt: Vector2 = Vector2.ZERO
var _limp: float = 0.0
var _voice_wait: float = 6.0
var _calm_time: float = 0.0
var _sleep_left: float = 0.0
var _fade: float = 1.0
var _fade_goal: float = 1.0
var _fade_then: Callable = Callable()
var _shape: CollisionShape3D
var _hits: Array[Hitbox] = []
var _trophy: Interactable
var _head: int = -1
var _hips: int = 0
var _dust_at: float = -1.0
var _ground_wait: float = 0.0
var _idle_time: float = 0.0
## Share of the speed that is left while wading.
var _wade: float = 1.0


func _ready() -> void:
	if data == null or rig == null:
		push_error("Dinosaur %s has no data" % name)
		set_process(false)
		return
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_build_model()
	_build_body()
	_steps = DinoSteps.new(self)
	abilities = DinoAbilities.new(self)
	_trophy = get_node_or_null(^"Trophy") as Interactable
	if _trophy != null:
		_trophy.payload = {"species": data.id}
		_trophy.interacted.connect(_on_trophy_claimed)
	reset(variant, size_roll)
	set_preview(_preview)


## Makes the animal fresh again, also for reuse from a pool.
func reset(p_variant: StringName = &"", p_size_roll: float = 0.5) -> void:
	variant = p_variant
	size_roll = clampf(p_size_roll, 0.0, 1.0)
	body_scale = lerpf(0.90, 1.10, size_roll) * (1.06 if variant == &"alpha" else 1.0)
	model.scale = Vector3.ONE * body_scale
	max_health = data.max_health * lerpf(0.9, 1.1, size_roll) * (1.35 if variant == &"alpha" else 1.0)
	health = max_health
	stamina = 1.0
	sedation = 0.0
	life = Life.ALIVE
	status.clear()
	intent = DinoIntent.new()
	abilities.reset()
	animator.stop(0.01)
	poser.ground_on = false
	move_speed = 0.0
	turn_speed = 0.0
	_push = Vector3.ZERO
	_action = &""
	_posture = &""
	_posture_busy = 0.0
	_limp = 0.0
	_landed = true
	_dust_at = -1.0
	_wade = 1.0
	_idle_time = randf_range(0.0, 6.0)
	_voice_wait = randf_range(3.0, 14.0)
	airborne = false
	swimming = false
	mesh.set_instance_shader_parameter(&"alpha_mix", 1.0 if variant == &"alpha" else 0.0)
	mesh.set_instance_shader_parameter(&"albino_mix", 1.0 if variant == &"albino" else 0.0)
	mesh.set_instance_shader_parameter(&"tone", randf_range(-1.0, 1.0))
	set_glow(Color(0, 0, 0, 0))
	_lay_shape(false)
	if _trophy != null:
		_trophy.enabled = false
	_sync_presence()


# ---------------------------------------------------------------- building

func _build_model() -> void:
	model = rig.model.instantiate() as Node3D
	model.name = "Model"
	add_child(model)
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	mesh = model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	for i: int in rig.materials.size():
		mesh.set_surface_override_material(i, rig.materials[i])
	_head = skeleton.find_bone("head")
	_hips = maxi(skeleton.find_bone("pelvis"), 0)
	poser = DinoPoser.new()
	poser.name = "Poser"
	skeleton.add_child(poser)
	poser.setup(skeleton, rig)
	animator = DinoAnimator.new(rig, model)
	animator.action_finished.connect(_on_clip_finished)


func _build_body() -> void:
	collision_layer = 1 << 2
	collision_mask = 1
	_shape = CollisionShape3D.new()
	_shape.name = "Shape"
	_shape.shape = CapsuleShape3D.new()
	add_child(_shape)
	var holders: Dictionary = {}
	for z: Dictionary in rig.zones:
		var bone: StringName = z["bone"]
		if not holders.has(bone):
			var at := BoneAttachment3D.new()
			at.bone_name = bone
			skeleton.add_child(at)
			holders[bone] = at
		var h := Hitbox.new()
		h.zone = z["zone"]
		h.actor = self
		h.position = z["centre"]
		var cs := CollisionShape3D.new()
		if z.has(&"box"):
			var box := BoxShape3D.new()
			box.size = z["box"]
			cs.shape = box
		else:
			var cap := CapsuleShape3D.new()
			cap.radius = z["radius"]
			cap.height = maxf(float(z["height"]), cap.radius * 2.0)
			cs.shape = cap
		h.add_child(cs)
		(holders[bone] as Node3D).add_child(h)
		_hits.append(h)


## The body that stops people: upright while alive, a long low log when lying.
func _lay_shape(lying: bool) -> void:
	var cap := _shape.shape as CapsuleShape3D
	var r := data.body_radius * body_scale
	if lying:
		cap.radius = r * 0.8
		cap.height = maxf((rig.front * 0.55 + rig.back * 0.3) * body_scale, r * 2.0)
		_shape.rotation = Vector3(PI * 0.5, 0.0, 0.0)
		_shape.position = Vector3(0.0, r * 0.7, (rig.back * 0.3 - rig.front * 0.55) * body_scale * 0.5)
	else:
		cap.radius = r
		cap.height = maxf(rig.hip_height * 1.5 * body_scale, r * 2.05)
		_shape.rotation = Vector3.ZERO
		_shape.position = Vector3(0.0, cap.height * 0.5 + 0.05, 0.0)


func _sync_presence() -> void:
	var real := not _preview and is_inside_tree()
	_shape.disabled = _preview
	for h: Hitbox in _hits:
		h.collision_layer = (1 << 3) if real else 0
	if real and life != Life.DEAD:
		add_to_group(&"dinosaurs")
		add_to_group(&"grass_benders")
	elif is_in_group(&"dinosaurs"):
		remove_from_group(&"dinosaurs")
		remove_from_group(&"grass_benders")


# ---------------------------------------------------------------- public API

## Menus and cards: no thinking, no physics, no sound, only a breathing animal.
func set_preview(on: bool) -> void:
	_preview = on
	if animator == null:
		return
	_sync_presence()
	if on:
		brain = null
		play_action(&"idle")


## Plays one behaviour by name: idle, walk, run, eat, drink, rest, alert, roar, attack, hurt, death, sleep, or any clip of the species.
func play_action(action: StringName) -> void:
	if animator == null:
		return
	_preview_action = action
	match action:
		&"idle", &"walk", &"run":
			animator.stop(0.4)
		&"eat", &"drink", &"rest", &"sleep", &"death":
			animator.play(action, 0.6, 0.6, 1.0, true)
		_:
			animator.play(action, 0.25, 0.4)


func set_brain(b: DinoBrain) -> void:
	brain = b
	if b != null:
		b.setup(self)


func state_name() -> StringName:
	match life:
		Life.DEAD:
			return &"dead"
		Life.SLEEPING:
			return &"sedated"
	return brain.state_name() if brain != null else &"idle"


func is_alive() -> bool:
	return life != Life.DEAD


## Awake and able to act.
func is_active() -> bool:
	return life == Life.ALIVE


func is_predator() -> bool:
	return data.is_predator()


func get_faction() -> StringName:
	return &"carnivore" if data.is_predator() else &"herbivore"


func get_visibility_factor() -> float:
	var f := clampf(0.75 + rig.height * body_scale * 0.06, 0.8, 1.4)
	return f * (1.15 if move_speed > data.walk_speed * 1.4 else 0.95)


func get_body_radius() -> float:
	return data.body_radius * body_scale


func get_aabb_size() -> Vector3:
	return Vector3(rig.width, rig.height, rig.length) * body_scale


func forward() -> Vector3:
	return -global_basis.z.normalized()


func head_position() -> Vector3:
	return skeleton.global_transform * skeleton.get_bone_global_pose(_head).origin


func mouth_position() -> Vector3:
	return skeleton.global_transform * (skeleton.get_bone_global_pose(_head) * rig.mouth)


## Largest gap between two bodies at which the usual strike still lands: jaws and horns reach to the muzzle, a stomp to the forefeet.
func reach() -> float:
	return maxf((rig.front * (STOMP_AT if rig.attack_kind == &"stomp" else 0.95) + rig.attack_radius) * body_scale - get_body_radius(), 0.6)


func busy() -> bool:
	return _action != &"" or _posture_busy > 0.0


## True when a requested attack would begin at once.
func can_strike() -> bool:
	return not busy() and _cooldown <= 0.0 and not LYING.has(_posture) and not status.has(&"stun")


func current_action() -> StringName:
	return _action


func sedation_ratio() -> float:
	return clampf(sedation / maxf(data.tranq_resistance, 1.0), 0.0, 1.0)


func fade_in() -> void:
	_fade = 0.0
	_fade_goal = 1.0
	_use_fade(true)


func fade_out(then: Callable = Callable()) -> void:
	_fade_goal = 0.0
	_fade_then = then
	_use_fade(true)


## Light of the hide itself (scent vision, flushed plates); alpha is the strength.
func set_glow(color: Color) -> void:
	mesh.set_instance_shader_parameter(&"glow", color)


func afflict(id: StringName, seconds: float, strength: float, source: Node3D) -> void:
	if life != Life.ALIVE or _preview:
		return
	status.add(id, seconds, strength)
	if id == &"stun" and _action != &"":
		_end_action()
	if id == &"stun":
		animator.play(&"hurt", 0.1, 0.4, 0.7)
	if brain != null:
		brain.on_afflicted(id, source)


## Throws the animal along the ground (m/s); heavy bodies barely move.
func shove(velocity_xz: Vector3) -> void:
	_push += Vector3(velocity_xz.x, 0.0, velocity_xz.z)


func leap(velocity_xz: Vector3, up: float) -> void:
	_push = Vector3(velocity_xz.x, 0.0, velocity_xz.z)
	_fall_speed = up
	airborne = true


# ---------------------------------------------------------------- damage

func apply_damage(info: DamageInfo) -> void:
	if _preview or life == Life.DEAD or animator == null:
		return
	var amount := info.amount * _zone_factor(info) * status.damage_taken() * abilities.damage_factor(info)
	if info.tranq_power > 0.0:
		var dose: float = {&"heart": 1.25, &"head": 1.15, &"limb": 0.75, &"armor": 0.3}.get(info.zone, 1.0)
		sedation += info.tranq_power * dose
	health -= amount
	_calm_time = 0.0
	var share := amount / maxf(max_health, 1.0)
	var local := global_basis.inverse() * info.direction
	poser.flinch(local, clampf(0.25 + share * 3.0, 0.2, 1.0))
	if info.impulse > 0.0:
		shove(info.direction * info.impulse * clampf(120.0 / data.mass_kg, 0.02, 0.8))
	if info.zone == &"limb" and share > 0.04:
		_limp = minf(_limp + share * 2.5, 1.0)
	damaged.emit(info)
	if health <= 0.0:
		_go_down(info, true)
		return
	if sedation >= data.tranq_resistance and life == Life.ALIVE:
		_go_down(info, false)
		return
	if life == Life.SLEEPING:
		if amount > 1.0:
			_wake()
		return
	if _action == &"" and share > 0.07:
		_say(&"hurt")
		if move_speed < data.walk_speed * 1.5 and _posture_busy <= 0.0:
			animator.play(&"hurt", 0.08, 0.35, 1.15)
	elif randf() < 0.4:
		_say(&"hurt")
	if brain != null:
		brain.on_damaged(info)


func _zone_factor(info: DamageInfo) -> float:
	var through := clampf(info.penetration, 0.0, 1.0)
	match info.zone:
		&"head":
			return data.head_multiplier
		&"heart":
			return data.heart_multiplier
		&"limb":
			return data.limb_multiplier * (1.0 - data.armor * 0.5 * (1.0 - through))
		&"armor":
			return 1.0 - clampf(data.armor + 0.35, 0.0, 0.94) * (1.0 - through)
	return 1.0 - data.armor * (1.0 - through)


func _go_down(info: DamageInfo, dead: bool) -> void:
	if _action != &"":
		_end_action()
	status.clear()
	intent.stop()
	var lying := LYING.has(_posture)
	_posture = &""
	_posture_busy = 0.0
	swimming = false
	if dead:
		life = Life.DEAD
		health = 0.0
		_say(&"death")
		if lying:
			animator.play(&"sleep", 0.7, 0.3, 0.0, true)
		else:
			animator.play(&"death", 0.14, 0.3, 1.0, true)
			_dust_at = float(rig.clips[&"death"].get("fall", 1.0))
	else:
		life = Life.SLEEPING
		_sleep_left = randf_range(110.0, 160.0)
		sedation = data.tranq_resistance
		if not lying:
			animator.play(&"rest_down", 0.5, 0.3, 0.85, true)
			_posture_busy = rig.clip_length(&"rest_down") / 0.85
		else:
			animator.play(&"sleep", 1.0, 0.5, 1.0, true)
	_lay_shape(true)
	if dead:
		_sync_presence()
	if _trophy != null and not is_in_group(&"player"):
		_trophy.prompt = "Claim trophy" if dead else "Tag specimen"
		_trophy.enabled = true
	if brain != null:
		brain.on_downed()
	downed.emit(info)
	if not is_in_group(&"player"):
		Events.dinosaur_downed.emit(self, info)


func _wake() -> void:
	life = Life.ALIVE
	sedation = 0.0
	_lay_shape(false)
	if _trophy != null:
		_trophy.enabled = false
	animator.play(&"rest_up", 0.4, 0.4)
	_posture_busy = rig.clip_length(&"rest_up") - 0.3
	woke_up.emit()
	if brain != null:
		brain.on_woken()


func _on_trophy_claimed(_by: Node3D) -> void:
	_trophy.enabled = false
	if life == Life.SLEEPING:
		_sleep_left = minf(_sleep_left, 22.0)


# ---------------------------------------------------------------- every frame

func _process(delta: float) -> void:
	delta = minf(delta, 0.1)
	_frame += 1
	if _preview:
		_preview_step(delta)
		return
	status.tick(delta)
	abilities.tick(delta)
	_cooldown = maxf(_cooldown - delta, 0.0)
	if life == Life.ALIVE:
		if brain != null:
			brain.think(delta)
		_begin_requested()
		_keep_posture(delta)
	_run_action(delta)
	_move(delta)
	_live(delta)
	_animate(delta)
	if _fade != _fade_goal:
		_fading(delta)


func _preview_step(delta: float) -> void:
	var v := 0.0
	if _preview_action == &"walk":
		v = rig.clip_speed(&"walk")
	elif _preview_action == &"run":
		v = rig.clip_speed(&"run")
	animator.set_motion(v, 0.0, delta)
	animator.advance(delta)
	skeleton.advance(delta)


## The prompt belongs to the whole body: it sits where the hunter looks, as far as he can reach from where he stands, and above the
## ground, where nothing hides it.
func _place_trophy() -> void:
	if _trophy == null or not _trophy.enabled or not Game.has_player():
		return
	var from := Game.player.global_position
	if from.distance_squared_to(global_position) > 1200.0:
		return
	var hips := skeleton.global_transform * skeleton.get_bone_global_pose(_hips).origin
	var head := head_position()
	var p := Geometry3D.get_closest_point_to_segment(from + Vector3.UP * 0.8, hips, head)
	var cam := get_viewport().get_camera_3d()
	if cam != null:
		var eye := cam.global_position
		var seen := Geometry3D.get_closest_points_between_segments(eye, eye - cam.global_basis.z * 14.0, hips, head)[1]
		for i: int in 5:
			var q := seen.lerp(p, i * 0.25)
			if q.distance_to(from) < _trophy.max_distance * 0.9:
				p = q
				break
	p.y = maxf(p.y, WorldInfo.height(p.x, p.z) + 0.5)
	_trophy.global_position = p


func _live(delta: float) -> void:
	_calm_time += delta
	if life != Life.ALIVE:
		_place_trophy()
	sedation = maxf(sedation - data.tranq_resistance * 0.006 * delta, 0.0) if life == Life.ALIVE else sedation
	_limp = maxf(_limp - delta * 0.008, 0.0)
	_breathe(delta)
	if _dust_at >= 0.0 and animator.current_time() >= _dust_at:
		_dust_at = -1.0
		_thud()
	match life:
		Life.SLEEPING:
			_sleep_left -= delta
			if _posture_busy > 0.0:
				_posture_busy -= delta
				if _posture_busy <= 0.0:
					animator.play(&"sleep", 0.9, 0.5, 1.0, true)
			elif _sleep_left <= 0.0:
				_wake()
		Life.ALIVE:
			if _calm_time > 25.0 and health < max_health:
				health = minf(health + max_health * 0.004 * delta, max_health)
			_fidget(delta)
			_voice_wait -= delta
			if _voice_wait <= 0.0:
				_voice_wait = randf_range(9.0, 26.0)
				if camera_distance < 90.0 and _posture != &"sleep" and not is_in_group(&"player"):
					_say(&"idle")


## Running costs breath, everything slower gives it back.
func _breathe(delta: float) -> void:
	var running := move_speed > data.walk_speed * 1.6
	if running and not status.has(&"tireless"):
		stamina = maxf(stamina - delta / maxf(data.stamina_seconds, 1.0), 0.0)
	else:
		stamina = minf(stamina + delta / maxf(data.stamina_seconds * 1.4, 1.0), 1.0)


## Nobody stands like a statue: now and then a resting body looks around.
func _fidget(delta: float) -> void:
	if move_speed > 0.1 or busy() or _posture != &"" or absf(turn_speed) > 4.0 or detail > 1:
		_idle_time = 0.0
		return
	_idle_time += delta
	if _idle_time > 9.0 + 7.0 * size_roll:
		_idle_time = randf_range(-6.0, 2.0)
		animator.play(&"idle_look", 0.5, 0.6)


func _thud() -> void:
	var c := global_position + forward() * rig.front * body_scale * 0.15
	var heavy := clampf(pow(data.mass_kg / 9000.0, 0.4), 0.15, 2.0)
	Fx.spawn(&"dino_shockwave" if heavy > 0.9 else &"dino_step_dust", WorldInfo.ground(c), Vector3.UP, heavy * 1.6)
	Audio.play_3d(&"dino.common.stomp", c, linear_to_db(clampf(heavy, 0.1, 1.4)))
	Events.camera_shake.emit(0.5 * heavy, 0.5, c)


## How well the body can run right now.
func condition() -> float:
	var h := health / maxf(max_health, 1.0)
	var f := status.speed_factor() * pace * _wade * (1.0 - 0.42 * _limp)
	if h < 0.35:
		f *= lerpf(0.72, 1.0, h / 0.35)
	return f * (1.0 - 0.65 * smoothstep(0.35, 1.0, sedation_ratio()))


func _move(delta: float) -> void:
	var dir := intent.direction
	var want := intent.speed * minf(dir.length(), 1.0)
	var free := life == Life.ALIVE and _posture_busy <= 0.0 and not LYING.has(_posture)
	if not free or (_action != &"" and _action_rooted):
		want = 0.0
	want = minf(want, data.run_speed * 1.6) * condition()
	if stamina < 0.05 and want > data.run_speed * 0.55:
		want = data.run_speed * 0.55
	var override := abilities.charge_velocity()
	if override != Vector3.ZERO:
		dir = override.normalized()
		want = override.length()
	var facing := dir if want > 0.01 else intent.face
	if _action != &"" and is_instance_valid(_action_target) and not _landed and override == Vector3.ZERO:
		facing = _action_target.global_position - global_position
	var err := 0.0
	if free and facing.length_squared() > 0.0001:
		err = rad_to_deg(wrapf(atan2(-facing.x, -facing.z) - rotation.y, -PI, PI))
	var limit := data.turn_rate_deg * agility * (1.0 - 0.42 * clampf(move_speed / data.run_speed, 0.0, 1.0)) * minf(condition() + 0.25, 1.1)
	if move_speed < data.walk_speed * 0.5:
		limit = minf(limit, 120.0 * agility)
	# Light bodies answer quickly, heavy ones swing round slowly.
	var goal_turn := clampf(-err * clampf(6.2 - 0.9 * log(data.mass_kg / 30.0) / log(10.0) * 1.4, 2.8, 5.2), -limit, limit)
	turn_speed = move_toward(turn_speed, goal_turn, limit * 4.0 * delta)
	rotation.y = wrapf(rotation.y - deg_to_rad(turn_speed) * delta, -PI, PI)
	if absf(err) > 80.0 and move_speed < data.walk_speed * 0.6:
		want = 0.0
	else:
		want *= clampf(1.3 - absf(err) / 110.0, 0.3, 1.0)
	var acc := data.acceleration * agility * (1.0 if want > move_speed else 1.7)
	move_speed = move_toward(move_speed, want, acc * delta)
	_push = _push.lerp(Vector3.ZERO, 1.0 - exp(-(0.4 if airborne else 5.0) * delta))
	_travel(forward() * move_speed + _push, delta)


## Wild animals glide over the height field without physics. The player's animal overrides this with real collisions.
func _travel(v: Vector3, delta: float) -> void:
	_settle(global_position + v * delta, delta)


## Height of whatever carries the feet.
func _floor_at(x: float, z: float) -> float:
	return WorldInfo.height(x, z)


## Puts the body on the ground, lets it float in deep water or fall.
func _settle(p: Vector3, delta: float) -> void:
	var ground := _floor_at(p.x, p.z)
	swimming = false
	var water := WorldInfo.water_height(p.x, p.z)
	var draught := rig.swim_depth * body_scale
	_wade = 1.0
	if life == Life.ALIVE and water > ground:
		var depth := clampf((water - ground) / draught, 0.0, 1.0)
		_wade = 1.0 - (0.22 if data.can_swim else 0.5) * smoothstep(0.15, 1.0, depth)
		if depth >= 1.0:
			swimming = true
			ground = water - draught
	if airborne:
		_fall_speed -= GRAVITY * delta
		p.y += _fall_speed * delta
		if p.y <= ground and _fall_speed < 0.0:
			p.y = ground
			airborne = false
			_steps.land(&"HR", 1.0)
			_steps.land(&"HL", 1.0)
	else:
		p.y = lerpf(global_position.y, ground, 1.0 - exp(-22.0 * delta)) if absf(global_position.y - ground) < 1.5 else ground
	global_position = p


func _animate(delta: float) -> void:
	_debt += delta
	_ground_wait -= delta
	if life != Life.DEAD:
		animator.set_motion(move_speed / body_scale, turn_speed, delta)
		if move_speed > 0.15:
			_steps.update(animator.phase, move_speed > data.walk_speed * 1.6)
			if animator.current() == &"idle_look":
				animator.stop(0.25)
	var every := 1 << detail
	if (_frame + get_instance_id()) % every != 0:
		return
	_lean(_debt)
	poser.turn = turn_speed * clampf(move_speed / maxf(data.walk_speed, 0.1), 0.35, 1.0)
	var watch := intent.look_at
	if life == Life.ALIVE and watch.is_finite() and not LYING.has(_posture) and _posture != &"eat" and _posture != &"drink":
		poser.look = (model.global_basis.inverse() * (watch - head_position())).normalized()
	else:
		poser.look = Vector3.ZERO
	poser.look_strength = 0.35 if _action != &"" else 1.0
	_feel_ground()
	animator.advance(_debt)
	skeleton.advance(_debt)
	_debt = 0.0


## The trunk follows the slope: fully on four legs and when lying, a little on two.
func _lean(delta: float) -> void:
	var flat := airborne or swimming
	var want := Vector2.ZERO
	if not flat:
		var n := WorldInfo.normal(global_position.x, global_position.z)
		var l := global_basis.inverse() * n
		want = Vector2(atan2(l.z, maxf(l.y, 0.2)), -atan2(l.x, maxf(l.y, 0.2)))
		var share := 0.85 if rig.quadruped else 0.35
		if life == Life.DEAD or LYING.has(_posture) or life == Life.SLEEPING:
			share = 1.0
		want = want.limit_length(0.6) * share
	_tilt = _tilt.lerp(want, 1.0 - exp(-4.0 * delta))
	model.rotation = Vector3(_tilt.x, 0.0, _tilt.y)


func _feel_ground() -> void:
	var on := detail == 0 and camera_distance < 40.0 and not airborne and not swimming and life == Life.ALIVE and not LYING.has(_posture)
	poser.ground_on = on
	if not on or _ground_wait > 0.0:
		return
	_ground_wait = 0.05
	var i := 0
	var inv := model.global_transform.affine_inverse()
	for leg: StringName in [&"HR", &"HL", &"FR", &"FL"]:
		if not rig.stance.has(leg):
			continue
		var bone := skeleton.find_bone(rig.foot_bones[leg])
		var p := skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin
		var h := _floor_at(p.x, p.z)
		poser.ground[i] = clampf((inv * Vector3(p.x, h, p.z)).y, -0.22 * rig.hip_height, 0.22 * rig.hip_height)
		i += 1


# ---------------------------------------------------------------- postures and actions

func _keep_posture(delta: float) -> void:
	if _posture_busy > 0.0:
		_posture_busy -= delta
		if _posture_busy <= 0.0 and LYING.has(_posture):
			animator.play(_posture, 0.5, 0.5, 1.0, true)
		return
	var want := intent.posture if _action == &"" and not status.has(&"stun") else &""
	if want == _posture:
		return
	var was_lying := LYING.has(_posture)
	var lying := LYING.has(want)
	if was_lying and not lying:
		_posture = &""
		_lay_shape(false)
		animator.play(&"rest_up", 0.35, 0.4, _hurry())
		_posture_busy = rig.clip_length(&"rest_up") / _hurry() - 0.35
		return
	_posture = want
	if lying and not was_lying:
		_lay_shape(true)
		animator.play(&"rest_down", 0.4, 0.3, 1.0, true)
		_posture_busy = rig.clip_length(&"rest_down") - 0.1
	elif want == &"":
		animator.stop(0.55)
	else:
		animator.play(want, 0.7, 0.6, 1.0, true)


## Frightened animals get up faster.
func _hurry() -> float:
	return 1.7 if intent.speed > data.walk_speed * 1.5 or _action != &"" else 1.0


func _begin_requested() -> void:
	var a := intent.action
	if a == &"":
		return
	intent.action = &""
	if _action != &"" or _posture_busy > 0.0 or LYING.has(_posture) or status.has(&"stun"):
		return
	if a == &"attack":
		if _cooldown <= 0.0:
			var clip: StringName = &"attack"
			if rig.has_clip(&"attack_2") and abilities.prefers_second_attack(intent.target):
				clip = &"attack_2"
			_cooldown = data.attack_cooldown / (1.0 + status.strength(&"fury") * 0.6)
			start_action(a, clip, intent.target, 1.0 + status.strength(&"fury") * 0.25, move_speed < data.walk_speed * 1.3)
			if randf() < 0.55:
				_say(&"attack")
	elif a == &"roar":
		start_action(a, &"roar", intent.target)
	else:
		abilities.start(a, intent.target)


## rooted: the legs stop; otherwise only the front of the body plays the clip while the animal keeps running.
func start_action(action: StringName, clip: StringName, target: Node3D, rate: float = 1.0, rooted: bool = true) -> void:
	_action = action
	_action_clip = clip
	_action_target = target
	_action_rooted = rooted
	_action_time = 0.0
	_landed = false
	_action_hit = rig.hit_time(clip) / rate
	_action_end = animator.play(clip, 0.14, 0.3, rate, false, not rooted) - 0.15
	_posture = &""
	action_started.emit(action)


func _run_action(delta: float) -> void:
	if _action == &"":
		return
	_action_time += delta
	if not _landed and _action_time >= _action_hit:
		_landed = true
		_land_action()
	if _action_time >= _action_end:
		_end_action()


func _end_action() -> void:
	var a := _action
	_action = &""
	_action_target = null
	_landed = true
	action_ended.emit(a)


func _land_action() -> void:
	match _action:
		&"attack":
			_land_attack()
		&"roar":
			bellow(1.0)
		_:
			abilities.land(_action, _action_target)
	action_landed.emit(_action)


func _land_attack() -> void:
	var tail := rig.attack_kind == &"tail" or _action_clip == &"attack_2"
	var from := global_position
	var to := mouth_position()
	if tail:
		var tip := skeleton.find_bone(rig.tail_bone)
		to = skeleton.global_transform * skeleton.get_bone_global_pose(tip).origin
	elif rig.attack_kind == &"stomp":
		to = global_position + forward() * rig.front * body_scale * STOMP_AT
	var radius := rig.attack_radius * body_scale
	var kind: DamageInfo.Kind = {&"bite": DamageInfo.Kind.BITE, &"gore": DamageInfo.Kind.CHARGE, &"ram": DamageInfo.Kind.CHARGE, &"tail": DamageInfo.Kind.TAIL,
		&"claw": DamageInfo.Kind.CLAW, &"stomp": DamageInfo.Kind.STOMP}.get(rig.attack_kind, DamageInfo.Kind.BITE)
	if tail:
		kind = DamageInfo.Kind.TAIL
	var hits := DinoMelee.sweep(get_tree(), self, from, to, radius)
	var wide := tail or rig.attack_kind == &"stomp"
	var impulse := clampf(2.0 + pow(data.mass_kg, 0.3) * 0.5, 2.0, 11.0)
	for h: Dictionary in hits:
		var a := h["actor"] as Node3D
		if not wide and a != _action_target and hits.size() > 1 and is_instance_valid(_action_target) and _has(hits, _action_target):
			continue
		DinoMelee.hit(self, a, attack_power(), kind, h["point"], impulse)
		if not wide:
			break
	if not hits.is_empty():
		Audio.play_3d(&"dino.common.tail_hit" if tail else &"dino.common.bite", to, 0.0, clampf(1.5 - body_scale * rig.hip_height * 0.2, 0.7, 1.4))


func _has(hits: Array[Dictionary], who: Node3D) -> bool:
	return hits.any(func(h: Dictionary) -> bool: return h["actor"] == who)


func attack_power() -> float:
	return data.attack_damage * power * status.damage_dealt() * (1.25 if variant == &"alpha" else 1.0) * lerpf(0.92, 1.08, size_roll)


## The voice as a force: air, ground and everybody near feel it.
func bellow(strength: float) -> void:
	_say(&"roar")
	var big := clampf(pow(data.mass_kg / 9000.0, 0.35), 0.12, 1.6)
	var at := mouth_position()
	Fx.spawn(&"dino_roar", at, forward(), big * 1.4 * strength)
	Events.noise_emitted.emit(at, (60.0 + 130.0 * big) * strength, self, &"roar")
	Events.camera_shake.emit(0.75 * big * strength, 1.1, at)


func _say(what: StringName) -> void:
	if _preview:
		return
	Audio.play_3d(StringName("dino.%s.%s" % [data.id, what]), head_position() if is_inside_tree() else global_position, 0.0, data.voice_pitch * lerpf(1.06, 0.94, size_roll))


func _on_clip_finished(_clip: StringName) -> void:
	pass


# ---------------------------------------------------------------- appearing and leaving

func _fading(delta: float) -> void:
	_fade = move_toward(_fade, _fade_goal, delta / FADE_SECONDS)
	mesh.set_instance_shader_parameter(&"fade", _fade)
	if _fade == _fade_goal:
		if _fade >= 1.0:
			_use_fade(false)
		var then := _fade_then
		_fade_then = Callable()
		if then.is_valid():
			then.call()


func _use_fade(on: bool) -> void:
	for i: int in rig.materials.size():
		var m := rig.materials[i]
		mesh.set_surface_override_material(i, _faded(m) if on else m)
	if on:
		mesh.set_instance_shader_parameter(&"fade", _fade)


static func _faded(m: Material) -> Material:
	var s := m as ShaderMaterial
	if s == null:
		return m
	if not _fade_materials.has(s):
		var path := s.shader.resource_path.replace(".gdshader", "_fade.gdshader")
		var f := s.duplicate() as ShaderMaterial
		if ResourceLoader.exists(path):
			f.shader = load(path) as Shader
		_fade_materials[s] = f
	return _fade_materials[s]
