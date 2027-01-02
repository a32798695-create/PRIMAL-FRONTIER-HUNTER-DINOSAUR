## The player's own animal: the same body, clips, attacks and abilities as the wild ones, steered by PlayerBrain and seen through
## DinoCamera. Adds real collisions, needs, growth, activities at places, scent vision, death and waking up in the nest.
class_name PlayerDinosaur
extends Dinosaur

const RIG := "res://assets/models/dinosaurs/%s_rig.tres"
const RESPAWN_DELAY := 4.0
const DEATH_FEE := 0.05
const ROAR_PAUSE := 5.0
## Seconds of sleep after too many darts; people use the time to get away or to come closer.
const SEDATED := 6.5
## Heavier animals do not jump.
const JUMP_MASS := 1300.0
const JUMP_SPEED := 5.8
const MAX_GRADE := 1.15

var camera: DinoCamera
var needs: DinoNeeds = DinoNeeds.new()
var interaction: DinoInteraction
var scent: DinoScent
var deed: DinoDeed
## Cutscenes and menus may take the reins.
var controls_enabled: bool = true

var _mind: PlayerBrain
var _respawn_in: float = 0.0
var _protected: float = 0.0
var _roar_wait: float = 0.0
var _growth: float = 1.0
var _snout: CollisionShape3D
var _ray := PhysicsRayQueryParameters3D.new()
var _sent_health: float = -1.0
var _sent_stamina: float = -1.0
var _heart_wait: float = 0.0
var _sink: float = 0.0
var _jump_in: float = -1.0


## Chooses the species. Call before the node enters the tree.
func setup(species_id: StringName) -> void:
	var id := species_id
	if Db.dinosaur(id) == null or not ResourceLoader.exists(RIG % id):
		push_warning("PlayerDinosaur: no model for %s" % id)
		id = Profile.STARTER_DINOSAUR
	data = Db.dinosaur(id)
	rig = load(RIG % id) as DinoRig


func _ready() -> void:
	if data == null or rig == null:
		setup(Profile.selected_dinosaur if Profile.selected_dinosaur != &"" else Profile.STARTER_DINOSAUR)
	add_to_group(&"player")
	_growth = Profile.growth_factor(data.id)
	# Every bought growth stage is visible: a young animal is a tenth smaller than a full-grown one.
	size_roll = clampf(0.30 + 0.14 * Profile.growth_stage(data.id), 0.0, 1.0)
	super()
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	wall_min_slide_angle = 0.0
	agility = 1.3
	_ray.collision_mask = 1
	_mind = PlayerBrain.new()
	set_brain(_mind)
	camera = DinoCamera.new()
	camera.name = "View"
	add_child(camera)
	camera.setup(self)
	interaction = DinoInteraction.new(self)
	scent = DinoScent.new()
	scent.name = "Scent"
	scent.setup(self)
	add_child(scent)
	action_started.connect(_on_action_started)
	Events.game_started.connect(func(_mode: StringName) -> void: _publish(true))
	_publish.call_deferred(true)


func reset(p_variant: StringName = &"", p_size_roll: float = 0.5) -> void:
	super(p_variant, p_size_roll)
	max_health = data.max_health * data.player_health_multiplier * _growth
	health = max_health
	_sink = 0.0


# ---------------------------------------------------------------- presence and collisions

func _sync_presence() -> void:
	var real := not _preview and is_inside_tree()
	_shape.disabled = _preview
	collision_layer = 1 << 1
	collision_mask = 1
	for h: Hitbox in _hits:
		h.collision_layer = (1 << 3) if real else 0
	if real:
		add_to_group(&"grass_benders")


## The collider floats above the ground: knee-high things are stepped over, trunks and rocks stop the chest and the head.
func _lay_shape(lying: bool) -> void:
	super(lying)
	if lying:
		return
	var hip := rig.hip_height * body_scale
	var cap := _shape.shape as CapsuleShape3D
	var low := hip * 0.42
	cap.height = maxf(hip * 1.35 - low, cap.radius * 2.0)
	_shape.position.y = low + cap.height * 0.5
	if _snout == null:
		_snout = CollisionShape3D.new()
		_snout.name = "Snout"
		_snout.shape = SphereShape3D.new()
		add_child(_snout)
	var ball := _snout.shape as SphereShape3D
	ball.radius = cap.radius * 0.5
	_snout.position = Vector3(0.0, maxf(hip * 1.15, low + ball.radius), -rig.front * body_scale * 0.58)


func _travel(v: Vector3, delta: float) -> void:
	var from := global_position
	var flat := Vector3(v.x, 0.0, v.z)
	if not airborne and life == Life.ALIVE:
		flat = _climb(from, flat)
	velocity = flat
	if flat.length_squared() > 0.0001:
		move_and_slide()
	var p := global_position
	var area := WorldInfo.world_rect()
	p.x = clampf(p.x, area.position.x + 6.0, area.end.x - 6.0)
	p.z = clampf(p.z, area.position.y + 6.0, area.end.y - 6.0)
	if delta > 0.0 and move_speed > 0.3 and not airborne:
		# Legs never run on the spot: whoever is held up by a trunk slows down.
		var real := maxf((p - from).dot(forward()) / delta, 0.0)
		if real < move_speed * 0.85:
			move_speed = lerpf(move_speed, real, 1.0 - exp(-9.0 * delta))
	p.y = from.y
	_settle(p, delta)


## Uphill costs speed, walls of earth turn the movement aside.
func _climb(at: Vector3, v: Vector3) -> Vector3:
	var speed := v.length()
	if speed < 0.05 or swimming:
		return v
	var dir := v / speed
	var r := maxf(get_body_radius(), 0.6)
	var grade := (WorldInfo.height(at.x + dir.x * r, at.z + dir.z * r) - WorldInfo.height(at.x, at.z)) / r
	if grade <= 0.25:
		return v
	if grade > MAX_GRADE:
		var n := WorldInfo.normal(at.x + dir.x * r, at.z + dir.z * r)
		n.y = 0.0
		if n.length_squared() > 0.001 and v.dot(n) < 0.0:
			return v.slide(n.normalized()) * 0.6
	return v * clampf(1.2 - grade * 0.8, 0.25, 1.0)


func _floor_at(x: float, z: float) -> float:
	var h := WorldInfo.height(x, z)
	var hip := rig.hip_height * body_scale
	_ray.from = Vector3(x, maxf(global_position.y, h) + hip * 0.75, z)
	_ray.to = Vector3(x, h - 0.05, z)
	var hit := get_world_3d().direct_space_state.intersect_ray(_ray)
	return maxf(h, (hit["position"] as Vector3).y) if not hit.is_empty() else h


# ---------------------------------------------------------------- every frame

func _process(delta: float) -> void:
	delta = minf(delta, 0.1)
	_protected = maxf(_protected - delta, 0.0)
	_roar_wait = maxf(_roar_wait - delta, 0.0)
	var awake := is_active() and controls_enabled and not status.has(&"stun")
	_mind.allowed = awake
	if deed != null:
		_carry_out(delta)
	if awake:
		if Input.is_action_just_pressed(&"dino_sense"):
			scent.toggle()
		if Input.is_action_just_pressed(&"jump"):
			_jump()
	if _jump_in >= 0.0:
		_jump_in -= delta
		if _jump_in < 0.0 and is_active() and not busy():
			leap(forward() * move_speed * 0.2, JUMP_SPEED)
	interaction.update(delta, awake and deed == null and not busy() and not airborne)
	if life == Life.ALIVE:
		_body_state(delta)
	super(delta)
	scent.update(delta)
	camera.update(delta)
	_publish()
	if _respawn_in > 0.0:
		_respawn_in -= delta
		if _respawn_in <= 0.0:
			respawn()


## Needs, growth and damage decide how strong the animal is right now.
func _body_state(delta: float) -> void:
	var resting := _posture == &"sleep" or _posture == &"rest"
	var strain := 0.0 if resting else clampf(0.6 + 2.4 * move_speed / data.run_speed, 0.6, 3.0)
	needs.tick(delta, strain)
	needs.publish()
	power = data.player_damage_multiplier * _growth * needs.damage_factor()
	pace = needs.speed_factor()
	if _calm_time > 7.0 and health < max_health:
		health = minf(health + max_health * needs.healing() * delta, max_health)
	if swimming and not data.can_swim:
		stamina = maxf(stamina - delta / 45.0, 0.0)
		if stamina <= 0.0:
			_sink += delta
			if _sink > 1.0:
				_sink = 0.0
				apply_damage(DamageInfo.make(max_health * 0.05, DamageInfo.Kind.DROWN, null, global_position, Vector3.DOWN))
	_heart_wait -= delta
	if health < max_health * 0.28 and _heart_wait <= 0.0:
		_heart_wait = lerpf(0.55, 1.0, health / (max_health * 0.28))
		Audio.play_2d(&"player.heartbeat", -4.0)


## Trotting is free, only the sprint costs breath. Growth gives longer breath.
func _breathe(delta: float) -> void:
	if _mind.sprinting and move_speed > PlayerBrain.trot_speed(data) * 1.08 and not status.has(&"tireless"):
		stamina = maxf(stamina - delta / maxf(data.stamina_seconds * _growth, 1.0), 0.0)
	elif not swimming or data.can_swim:
		var rest := lerpf(0.6, 1.25, needs.energy) * (1.5 if move_speed < 0.3 else 1.0)
		stamina = minf(stamina + delta * rest / maxf(data.stamina_seconds * 0.8, 1.0), 1.0)


func _jump() -> void:
	if status.has(&"pinned"):
		status.add(&"pinned", maxf(status.left(&"pinned") - 0.45, 0.01), 1.0)
		return
	if data.mass_kg > JUMP_MASS or airborne or _jump_in >= 0.0 or swimming or busy() or deed != null or stamina < 0.08:
		return
	stamina = maxf(stamina - 0.07, 0.0)
	animator.play(&"jump" if rig.has_clip(&"jump") else &"ability_1", 0.06, 0.18)
	# The clip crouches first; the body leaves the ground when the legs push.
	_jump_in = rig.hit_time(&"jump") if rig.has_clip(&"jump") else 0.12


# ---------------------------------------------------------------- activities

## Called by places (DinoPlace): &"eat", &"drink", &"rest" or &"mark". Fills the need by `amount` over `seconds`.
func perform(kind: StringName, position_: Vector3, seconds: float, amount: float) -> bool:
	if not is_active() or deed != null or busy() or airborne or status.has(&"stun") or not [&"eat", &"drink", &"rest", &"mark"].has(kind):
		return false
	if swimming and kind != &"drink" and kind != &"eat":
		return false
	deed = DinoDeed.new(self, kind, position_, seconds, amount)
	interaction.clear()
	return true


## The body is carrying out an activity; the sticks do not steer then, they end it.
func occupied() -> bool:
	return deed != null


## Lies and sleeps, not on the way down any more.
func is_settled() -> bool:
	return _posture_busy <= 0.0 and animator.current() == _posture


func _carry_out(delta: float) -> void:
	if not is_active() or status.has(&"stun") or (controls_enabled and deed.age > 0.35 and (_mind.effort > 0.35 or _wants_to_fight())):
		_drop_deed()
		return
	deed.update(delta)
	if not deed.is_over():
		return
	var d := deed
	deed = null
	if d.step == DinoDeed.Step.DONE:
		Events.dino_activity_done.emit(d.kind, d.place)


func _wants_to_fight() -> bool:
	return Input.is_action_just_pressed(&"dino_attack") or Input.is_action_just_pressed(&"dino_ability_1") or Input.is_action_just_pressed(&"dino_ability_2")


func _drop_deed() -> void:
	if deed != null:
		deed.cancel()
		deed = null


## One step of an activity: `amount` of the need and the share of the whole activity.
func take(kind: StringName, amount: float, share: float) -> void:
	needs.add(kind, amount)
	match kind:
		&"rest":
			health = minf(health + max_health * 0.7 * share, max_health)
			stamina = 1.0
		&"eat":
			health = minf(health + max_health * 0.12 * share, max_health)


func roar() -> void:
	intent.action = &"roar"


## What the animal is doing, for state displays.
func activity() -> StringName:
	if deed != null:
		return deed.kind
	if _action != &"":
		return _action
	return &"running" if move_speed > data.walk_speed * 1.6 else (&"walking" if move_speed > 0.2 else &"idle")


# ---------------------------------------------------------------- attacks

func _begin_requested() -> void:
	if intent.action == &"roar" and _roar_wait > 0.0:
		intent.action = &""
	super()


func _on_action_started(action: StringName) -> void:
	scent.set_on(false)
	match action:
		&"attack":
			Events.ability_cooldown.emit(0, _cooldown, _cooldown)
		&"roar":
			_roar_wait = ROAR_PAUSE
			Events.ability_cooldown.emit(3, _roar_wait, _roar_wait)
		data.ability_1:
			Events.ability_cooldown.emit(1, abilities.cooldown_left(action), abilities.cooldown_total(action))
		data.ability_2:
			Events.ability_cooldown.emit(2, abilities.cooldown_left(action), abilities.cooldown_total(action))


# ---------------------------------------------------------------- damage, death and waking up

func apply_damage(info: DamageInfo) -> void:
	if _protected > 0.0 or life == Life.DEAD:
		return
	var before := health
	super(info)
	var lost := before - health
	if lost <= 0.0 and info.tranq_power <= 0.0:
		return
	_drop_deed()
	Events.player_damaged.emit(lost, _towards(info))
	camera.add_trauma(clampf(lost / max_health * 2.2, 0.12, 0.75))
	Haptics.hurt(lost / max_health * 100.0)


func _towards(info: DamageInfo) -> Vector3:
	if is_instance_valid(info.source) and info.source is Node3D:
		var d := (info.source as Node3D).global_position - global_position
		if d.length_squared() > 0.01:
			return d.normalized()
	return -info.direction


func _go_down(info: DamageInfo, dead: bool) -> void:
	_drop_deed()
	interaction.clear()
	scent.set_on(false)
	super(info, dead)
	if not dead:
		_sleep_left = SEDATED
		Events.toast.emit("The darts make you drowsy", &"warning", &"dart")
		return
	camera.set_dead(true)
	_respawn_in = RESPAWN_DELAY
	# five percent of what this session earned, never the purse (DESIGN.md 3)
	var fee := mini(int(float(Game.session.get("coins", 0)) * DEATH_FEE), Profile.coins)
	if fee > 0:
		Profile.spend_coins(fee, &"death")
	Events.player_died.emit(self, _cause(info))


func _cause(info: DamageInfo) -> StringName:
	match info.kind:
		DamageInfo.Kind.FALL:
			return &"fall"
		DamageInfo.Kind.DROWN:
			return &"drown"
		DamageInfo.Kind.BULLET, DamageInfo.Kind.TRANQUILIZER:
			return &"hunter"
	return &"dinosaur"


func respawn() -> void:
	_respawn_in = 0.0
	var spot := _wake_up_spot()
	restore()
	teleport(spot["position"], float(spot.get("yaw", 0.0)))
	# It wakes up lying in the nest and gets to its feet.
	_posture = &"sleep"
	animator.play(&"sleep", 0.01, 0.4, 1.0, true)
	_posture_busy = 0.9
	_protected = 5.0
	Events.player_respawned.emit(self)


## Full health, satisfied needs, no effects.
func restore() -> void:
	_drop_deed()
	reset(variant, size_roll)
	needs.fill(0.9)
	needs.publish(true)
	camera.set_dead(false)
	for slot: int in 4:
		Events.ability_cooldown.emit(slot, 0.0, 1.0)
	_cooldown = 0.0
	_roar_wait = 0.0
	_publish(true)


func teleport(at: Vector3, yaw: float) -> void:
	global_position = WorldInfo.ground(at)
	rotation.y = yaw
	move_speed = 0.0
	turn_speed = 0.0
	_push = Vector3.ZERO
	_fall_speed = 0.0
	airborne = false
	camera.snap()


## The nearest nest of the own kind, otherwise the nearest place where such an animal wakes up.
func _wake_up_spot() -> Dictionary:
	var best: Dictionary = {}
	var best_score := INF
	for p: Dictionary in WorldInfo.pois(&"nest") + WorldInfo.pois(&"spawn_dinosaur"):
		var score := global_position.distance_to(p["position"])
		if str((p.get("data", {}) as Dictionary).get("species", "")) != str(data.id):
			score += 20000.0
		if score < best_score:
			best_score = score
			best = p
	return best if not best.is_empty() else {"position": global_position, "yaw": rotation.y}


# ---------------------------------------------------------------- news for the HUD

func _publish(force: bool = false) -> void:
	if force or absf(health - _sent_health) > max_health * 0.003 or (health != _sent_health and (health >= max_health or health <= 0.0)):
		_sent_health = health
		Events.player_health_changed.emit(health, max_health)
	var breath := stamina * 100.0
	if force or absf(breath - _sent_stamina) > 0.5 or (breath != _sent_stamina and (breath >= 100.0 or breath <= 0.0)):
		_sent_stamina = breath
		Events.player_stamina_changed.emit(breath, 100.0)
	if force:
		needs.publish(true)
