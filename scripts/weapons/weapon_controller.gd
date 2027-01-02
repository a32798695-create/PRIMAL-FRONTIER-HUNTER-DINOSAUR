## Loadout, firing, cycling, reloading and aiming of the hunter. Knows the rules; ViewModel shows them, Projectiles carries them out.
class_name WeaponController
extends Node

enum State { EMPTY, RAISE, READY, FIRE, CYCLE, RELOAD, LOWER }

const FIRE_BUFFER := 0.20
const BURST_SHOTS := 3
const CHARGE_TIME := 0.32
const RECOIL_TO_CAMERA := 0.62
const SCOPE_FROM := 0.86

var state: State = State.EMPTY
var slot: int = 0
var carried: Array[WeaponState] = [null, null, null]
var aiming: bool = false
var scoped: bool = false
## 0..1, time based.
var aim: float = 0.0
var spread: float = 1.0
## Another system (binoculars, swimming) needs the hands.
var suspended: bool = false
## Extra unrest of the hands from HunterStatus (fear, venom in the eyes).
var shock: float = 0.0
var charge: float = 0.0

var _hunter: Hunter
var _head: HunterCamera
var _motor: HunterMotor
var _vitals: HunterVitals
var _view: ViewModel
var _projectiles: Projectiles
var _left: float = 0.0
var _next_slot: int = -1
var _buffer: float = 0.0
var _burst_left: int = 0
var _bloom: float = 0.0
var _sent_spread: float = -1.0
var _round_phase: int = 0
var _stop_reload: bool = false
var _loaded: bool = false
var _exclude: Array[RID] = []
var _rng := RandomNumberGenerator.new()
var _assist := AimAssist.new()


func setup(hunter: Hunter, view: ViewModel, projectiles: Projectiles) -> void:
	_hunter = hunter
	_head = hunter.head
	_motor = hunter.motor
	_vitals = hunter.vitals
	_view = view
	_projectiles = projectiles
	_rng.randomize()
	_exclude = [hunter.get_rid()]
	for h: Node in hunter.find_children("*", "Hitbox", true, false):
		_exclude.append((h as Hitbox).get_rid())
	projectiles.target_hit.connect(func(_actor: Node, zone: StringName, downed: bool) -> void: Events.hit_confirmed.emit(zone, downed))
	Events.weapon_selected.connect(_on_loadout_changed)
	_read_loadout()
	_take(maxi(_first_filled(), 0))


func current() -> WeaponState:
	return carried[slot]


func data() -> WeaponData:
	return carried[slot].data if carried[slot] != null else null


# --- input (called from Hunter) -------------------------------------------------------------------

func handle_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"reload"):
		start_reload()
	elif event.is_action_pressed(&"weapon_next"):
		switch_by(1)
	elif event.is_action_pressed(&"weapon_prev"):
		switch_by(-1)
	else:
		for i in 3:
			if event.is_action_pressed(StringName("weapon_%d" % (i + 1))):
				switch_to(i)


func switch_by(step: int) -> void:
	var from := _next_slot if _next_slot >= 0 else slot
	for i in range(1, 3):
		var s := posmod(from + step * i, 3)
		if carried[s] != null:
			switch_to(s)
			return


func switch_to(new_slot: int) -> void:
	if new_slot < 0 or new_slot > 2 or carried[new_slot] == null or (new_slot == slot and _next_slot < 0):
		return
	_next_slot = new_slot if new_slot != slot else -1
	if state == State.EMPTY:
		_take(new_slot)
	elif state != State.LOWER:
		_enter(State.LOWER, _view.weapon.action_length(&"lower") if _view.weapon != null else 0.0)
		_play(&"lower")


func start_reload() -> void:
	var s := current()
	if s == null or state not in [State.READY, State.FIRE] or not s.can_reload() or suspended:
		return
	_stop_reload = false
	_loaded = false
	Audio.play_2d(StringName(s.data.sound_prefix + ".reload"))
	if s.data.reload_per_round:
		_round_phase = 0
		_enter(State.RELOAD, _play_timed(&"reload_start", 0.0))
		Events.reload_started.emit(s.data.reload_time * mini(s.missing(), s.reserve))
	else:
		_enter(State.RELOAD, _play_timed(&"reload", s.data.reload_time))
		Events.reload_started.emit(s.data.reload_time)


## Full ammunition for everything carried. True when something was missing.
func refill() -> bool:
	var changed := false
	for s in carried:
		if s != null and s.refill():
			changed = true
	_publish_ammo()
	return changed


# --- frame ----------------------------------------------------------------------------------------

func update(delta: float, can_act: bool) -> void:
	_left -= delta
	_buffer = maxf(_buffer - delta, 0.0)
	_bloom = lerpf(_bloom, 0.0, 1.0 - exp(-5.5 * delta))
	if can_act and not suspended and Input.is_action_just_pressed(&"fire"):
		_buffer = FIRE_BUFFER
	_update_aim(delta, can_act)
	_run_state(delta, can_act)
	_update_spread()
	_view.aim = aim
	_view.lowered = suspended
	_view.busy = state in [State.RELOAD, State.FIRE, State.CYCLE, State.RAISE]
	_view.update(delta)


func physics_update(delta: float) -> void:
	var space := _hunter.get_world_3d().direct_space_state
	_view.probe_wall(space, _exclude)
	_head.sensitivity_scale = _assist.friction(delta, space, _head, _exclude, aim)


func _run_state(delta: float, can_act: bool) -> void:
	var s := current()
	match state:
		State.RAISE:
			if _left <= 0.0:
				_enter(State.READY, 0.0)
		State.READY:
			_wants_fire(delta, s, can_act)
		State.FIRE:
			if _burst_left > 0 and _left <= 0.0:
				_burst_left -= 1
				_shoot(s)
			elif _left <= 0.0:
				_after_shot(s)
		State.CYCLE:
			if _left <= 0.0:
				_enter(State.READY, 0.0)
		State.RELOAD:
			_run_reload(s)
		State.LOWER:
			if _left <= 0.0:
				_take(_next_slot)


func _wants_fire(delta: float, s: WeaponState, can_act: bool) -> void:
	if s == null or suspended or not can_act or _motor.swimming:
		return
	if s.data.fire_mode == WeaponData.FireMode.CHARGE:
		_run_charge(delta, s)
		return
	if _buffer <= 0.0 or _view.blocked():
		return
	_buffer = 0.0
	if s.magazine <= 0:
		_dry(s)
		return
	if s.data.fire_mode == WeaponData.FireMode.BURST:
		_burst_left = mini(BURST_SHOTS, s.magazine) - 1
	_shoot(s)


## The coil rifle needs the button held for a moment; the longer, the stronger.
func _run_charge(delta: float, s: WeaponState) -> void:
	if Input.is_action_pressed(&"fire") and (charge > 0.0 or _buffer > 0.0) and s.magazine > 0:
		if charge <= 0.0:
			Audio.play_2d(StringName(s.data.sound_prefix + ".action"))
		charge = minf(charge + delta / CHARGE_TIME, 1.0)
	elif charge > 0.0:
		if charge >= 0.35 and not _view.blocked():
			_shoot(s, lerpf(0.45, 1.0, charge))
		charge = 0.0
	elif _buffer > 0.0 and s.magazine <= 0:
		_buffer = 0.0
		_dry(s)


func _dry(s: WeaponState) -> void:
	Audio.play_2d(StringName(s.data.sound_prefix + ".empty"))
	if s.can_reload():
		start_reload()
	else:
		_play(&"empty")
		_enter(State.CYCLE, 0.3)


func _shoot(s: WeaponState, power: float = 1.0) -> void:
	var d := s.data
	s.magazine -= 1
	_publish_ammo()
	var cam := _head.camera
	var from := cam.global_position
	var muzzle := _view.muzzle_point()
	var forward := _assist.bend(_hunter.get_world_3d().direct_space_state, from, _head.forward(), _exclude)
	for i in d.pellets:
		_projectiles.launch(d, from, _scatter(forward, cam.global_transform.basis), _hunter, muzzle, power, _exclude)
	var calm := 0.82 if _motor.crouched else 1.0
	_head.kick(d.recoil_pitch_deg * RECOIL_TO_CAMERA * calm * power, _rng.randf_range(-1.0, 1.0) * d.recoil_yaw_deg * RECOIL_TO_CAMERA * calm)
	_view.kick()
	_bloom = minf(_bloom + 0.35 + d.recoil_pitch_deg * 0.16, 4.0)
	_play(&"fire")
	Haptics.shot(d)
	Audio.play_2d(StringName(d.sound_prefix + ".shot"), 0.0, _rng.randf_range(0.97, 1.03))
	_view.show_flash(Fx.spawn(_muzzle_effect(d), muzzle, _head.forward(), clampf(0.7 + d.recoil_pitch_deg * 0.09, 0.7, 1.5)))
	Events.weapon_fired.emit(d, muzzle)
	# rain and thunder swallow part of a shot
	Events.noise_emitted.emit(from, d.noise_radius * (1.0 - 0.3 * Climate.rain), _hunter, &"gunshot")
	_enter(State.FIRE, _fire_phase(d))


func _muzzle_effect(d: WeaponData) -> StringName:
	match d.category:
		WeaponData.Category.SHOTGUN:
			return &"muzzle_shotgun"
		WeaponData.Category.TRANQUILIZER:
			return &"muzzle_dart"
		WeaponData.Category.EXPERIMENTAL:
			return &"muzzle_energy"
	return &"muzzle_rifle"


func _has_cycle(d: WeaponData) -> bool:
	return d.fire_mode in [WeaponData.FireMode.BOLT, WeaponData.FireMode.LEVER, WeaponData.FireMode.PUMP]


## Time between the shot and the moment the hand starts to work the action.
func _fire_phase(d: WeaponData) -> float:
	return minf(0.19, 0.24 / d.fire_rate) if _has_cycle(d) else 1.0 / d.fire_rate


func _after_shot(s: WeaponState) -> void:
	# an empty bolt action stays shut: the reload opens it anyway
	if _has_cycle(s.data) and (s.magazine > 0 or s.data.reload_per_round):
		var t := 1.0 / s.data.fire_rate - _fire_phase(s.data)
		_enter(State.CYCLE, _play_timed(&"action", t))
	else:
		_enter(State.READY, 0.0)


func _run_reload(s: WeaponState) -> void:
	if not s.data.reload_per_round:
		if not _loaded and _left <= s.data.reload_time * 0.28:
			_loaded = true
			s.load_rounds(s.missing())
			_publish_ammo()
		if _left <= 0.0:
			_finish_reload()
		return
	if _buffer > 0.0 and s.magazine > 0:
		_stop_reload = true
	if _left > 0.0:
		return
	if _round_phase == 2:
		_finish_reload()
	elif _round_phase == 1 and (_stop_reload or not s.can_reload()):
		_round_phase = 2
		_left = _play_timed(&"reload_end", 0.0)
	else:
		_round_phase = 1
		_loaded = false
		_left = _play_timed(&"reload_round", s.data.reload_time)
		s.load_rounds(1)
		Audio.play_2d(StringName(s.data.sound_prefix + ".insert"), 0.0, _rng.randf_range(0.96, 1.04))
		_publish_ammo.call_deferred()


func _finish_reload() -> void:
	if _stop_reload:
		_buffer = FIRE_BUFFER
	_stop_reload = false
	_enter(State.READY, 0.0)
	_play(&"idle")
	Events.reload_finished.emit()


# --- aiming and spread ----------------------------------------------------------------------------

func _update_aim(delta: float, can_act: bool) -> void:
	var d := data()
	var want := d != null and can_act and not suspended and not _motor.swimming and Input.is_action_pressed(&"aim") \
			and state not in [State.RELOAD, State.RAISE, State.LOWER, State.EMPTY] and not _view.blocked()
	if d == null:
		aim = 0.0
		return
	aim = move_toward(aim, 1.0 if want else 0.0, delta / (d.aim_time if want else d.aim_time * 0.75))
	var see := d.has_scope and aim >= SCOPE_FROM
	if want != aiming or see != scoped:
		aiming = want
		scoped = see
		Events.aim_changed.emit(aiming, scoped)
	var a := smoothstep(0.0, 1.0, aim)
	_head.aim_blend = a
	if scoped:
		_head.target_fov = d.aim_fov
		_head.fov_speed = 60.0
	else:
		_head.target_fov = lerpf(HunterCamera.BASE_FOV, maxf(d.aim_fov, 42.0), a)
		_head.fov_speed = 18.0
	_motor.aiming = aim > 0.3
	_motor.speed_multiplier = d.move_multiplier
	var hold := scoped and Input.is_action_pressed(&"sprint") and _vitals.stamina > 1.0
	if hold != _vitals.holding_breath:
		_vitals.holding_breath = hold
		Audio.play_2d(&"player.breath_hold", -4.0, 1.0 if hold else 0.9)
	_head.sway_deg = a * d.sway_deg * _unrest() * (0.1 if _vitals.holding_breath else 1.0)


## How restless the body is: 1 = standing still and rested.
func _unrest() -> float:
	var v := 0.55 if _motor.crouched else 1.0
	v *= 1.0 + clampf(_motor.ground_speed / HunterMotor.WALK_SPEED, 0.0, 1.5) * 0.9
	return v * (1.0 + _vitals.fatigue() * 1.3 + shock)


func _update_spread() -> void:
	var d := data()
	if d == null:
		return
	var a := smoothstep(0.0, 1.0, aim)
	var move := clampf(_motor.ground_speed / HunterMotor.WALK_SPEED, 0.0, 2.0)
	var hip := d.spread_hip_deg * (0.72 if _motor.crouched else 1.0) + move * 1.1 + (2.5 if not _motor.on_floor else 0.0)
	var aimed := d.spread_aim_deg * (0.8 if _motor.crouched else 1.0) + move * 0.22 + (1.5 if not _motor.on_floor else 0.0)
	spread = lerpf(hip, aimed, a) + _bloom * lerpf(1.0, 0.16, a)
	if absf(spread - _sent_spread) > 0.05:
		_sent_spread = spread
		Events.crosshair_spread_changed.emit(spread)


## Random direction inside the spread cone, denser towards the middle.
func _scatter(forward: Vector3, basis: Basis) -> Vector3:
	var r := tan(deg_to_rad(spread)) * pow(_rng.randf(), 0.6)
	var a := _rng.randf() * TAU
	return (forward + basis.x * cos(a) * r + basis.y * sin(a) * r).normalized()


# --- loadout --------------------------------------------------------------------------------------

func _read_loadout() -> void:
	var old: Dictionary = {}
	for s in carried:
		if s != null:
			old[s.data.id] = s
	for i in 3:
		var id: StringName = Profile.equipped_weapons[i] if i < Profile.equipped_weapons.size() else &""
		var d := Db.weapon(id)
		carried[i] = null if d == null else old.get(id, WeaponState.full(d))


func _first_filled() -> int:
	for i in 3:
		if carried[i] != null:
			return i
	return -1


func _on_loadout_changed(_slot: int, _id: StringName) -> void:
	var held := data()
	_read_loadout()
	if carried[slot] == null or carried[slot].data != held:
		_take(slot if carried[slot] != null else _first_filled())


func _take(new_slot: int) -> void:
	_next_slot = -1
	if new_slot < 0 or carried[new_slot] == null:
		state = State.EMPTY
		_view.equip(null)
		return
	slot = new_slot
	var d := data()
	_burst_left = 0
	charge = 0.0
	_view.equip(d)
	var ids: Array[StringName] = []
	for s in carried:
		if s != null:
			ids.append(s.data.id)
	_view.keep_only(ids)
	if _view.weapon != null and not _view.weapon.cue.is_connected(_on_cue):
		_view.weapon.cue.connect(_on_cue)
	_enter(State.RAISE, _play_timed(&"raise", d.raise_time))
	Events.weapon_equipped.emit(d, slot)
	_publish_ammo()


func _publish_ammo() -> void:
	var s := current()
	if s != null:
		Events.ammo_changed.emit(s.magazine, s.reserve)


func _enter(new_state: State, duration: float) -> void:
	state = new_state
	_left = duration


func _play(action: StringName, speed: float = 1.0) -> void:
	if _view.weapon != null:
		_view.weapon.play(action, speed)


## Plays an action so that it lasts `duration` seconds (0 = its own length) and returns the time it takes.
func _play_timed(action: StringName, duration: float) -> float:
	var length := _view.weapon.action_length(action) if _view.weapon != null else 0.0
	if length <= 0.0:
		return duration
	if duration <= 0.0:
		duration = length
	_play(action, length / duration)
	return duration


func _on_cue(id: StringName) -> void:
	var d := data()
	if d == null:
		return
	match id:
		&"action", &"close":
			Audio.play_2d(StringName(d.sound_prefix + ".action"), 0.0, 1.0 if id == &"action" else 0.94)
			Haptics.tick()
		&"insert":
			Audio.play_2d(StringName(d.sound_prefix + ".insert"))
			Haptics.tick()
		&"raise":
			Audio.play_2d(StringName(d.sound_prefix + ".raise"), -4.0)
		&"eject":
			_hunter.shells.eject(_view.eject_point(), d, _hunter.velocity)
