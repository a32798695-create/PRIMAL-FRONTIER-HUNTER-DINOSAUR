## Mind of a wild dinosaur: grazes, drinks, rests and travels with its herd, notices the player, flees, threatens, defends or hunts
## according to its temperament. Thinks a few times per second and leaves wishes in body.intent; the body does the rest.
class_name AiBrain
extends DinoBrain

enum State { IDLE, WALKING, RUNNING, EATING, DRINKING, RESTING, SEARCHING, INVESTIGATING, DETECTING, ESCAPING, ATTACKING, DEFENDING, RETURNING }

const NAMES: Array[StringName] = [&"idle", &"walking", &"running", &"eating", &"drinking", &"resting", &"searching", &"investigating",
	&"detecting", &"escaping", &"attacking", &"defending", &"returning"]
## At most this many of a pack bite at the same time, the others circle.
const ATTACKERS := 2

var herd: DinoHerd
var slot: int = 0
var state: State = State.IDLE
var senses: DinoSenses
## Who the animal fights, hunts or runs from.
var target: Node3D

var _rest: float = 0.0
var _time: float = 0.0
## Time since the last decision.
var _since: float = 0.0
var _goal: Vector3 = Vector3.INF
var _wait: float = 0.0
var _flee_from: Vector3 = Vector3.ZERO
var _flee_heading: Vector3 = Vector3.ZERO
var _scan_wait: float = 0.0
var _alert: int = 0
var _spoken: bool = false
var _roared: bool = false
var _fight_start: Vector3 = Vector3.ZERO
var _strike_wait: float = 0.0
var _side: float = 1.0
var _stuck: float = 0.0
var _last_pos: Vector3 = Vector3.ZERO
var _nerves: float = 0.0
var _hurt_by_player: bool = false
var _panic_left: float = 0.0


func _init(p_herd: DinoHerd = null, p_slot: int = 0) -> void:
	herd = p_herd
	slot = p_slot


func setup(p_body: Dinosaur) -> void:
	super(p_body)
	senses = DinoSenses.new(p_body)
	_side = 1.0 if randf() < 0.5 else -1.0
	_rest = randf() * 0.2
	_scan_wait = randf()
	_last_pos = p_body.global_position
	_wait = randf_range(0.5, 4.0)
	if herd == null:
		herd = DinoHerd.new(p_body.data, p_body.global_position)
		herd.members.append(p_body)
		herd.slots.append({"variant": p_body.variant, "size": p_body.size_roll, "health": 1.0})


func state_name() -> StringName:
	return NAMES[state]


func alert_level() -> int:
	return _alert


func think(delta: float) -> void:
	_rest -= delta
	_time += delta
	_since += delta
	if _rest > 0.0:
		return
	_rest = [0.1, 0.22, 0.45][body.detail] * (0.7 if state == State.ATTACKING or state == State.ESCAPING else 1.0)
	# The pauses below count real time, whatever the frame rate is.
	var step := minf(_since, 1.0)
	_since = 0.0
	_wait -= step
	_strike_wait -= step
	_panic_left -= step
	_nerves = maxf(_nerves - step * 0.02, 0.0)
	_perceive(step)
	_scan_wait -= step
	if _scan_wait <= 0.0:
		_scan_wait = randf_range(0.5, 0.9)
		_scan_others()
	match state:
		State.ESCAPING:
			_escape(step)
		State.ATTACKING:
			_fight(step)
		State.DEFENDING:
			_defend(step)
		State.DETECTING:
			_watch()
		State.INVESTIGATING:
			_investigate()
		State.SEARCHING:
			_search()
		State.RETURNING:
			_travel_to(herd.home, body.data.walk_speed, State.RETURNING)
			if body.global_position.distance_to(herd.home) < herd.home_radius * 0.6:
				_relax()
		_:
			_daily_life()
	_notice_stuck(step)


# ---------------------------------------------------------------- perception of the player

func _perceive(step: float) -> void:
	var player := Game.player if Game.has_player() else null
	if player != null and not player.has_method(&"is_alive"):
		player = null
	if herd.ally_of != null or player == body:
		player = null
	senses.update(step, player, _drowsy())
	var a := senses.awareness
	# A frightened herd mate is as good as an own look.
	if herd.alarm > a + 0.15 and herd.alarm_position.is_finite():
		senses.awareness = minf(a + step * 0.55, herd.alarm)
		if senses.quiet > 4.0:
			senses.last_known = herd.alarm_position
	var level := 0
	if senses.awareness >= 1.0:
		level = 3
	elif senses.awareness >= DinoSenses.ALARMED:
		level = 2
	elif senses.awareness >= DinoSenses.CURIOUS:
		level = 1
	if player is Dinosaur and _attitude(player as Dinosaur) == &"ignore":
		level = 0
	_react(level, player)


func _drowsy() -> bool:
	return body.intent.posture == &"sleep"


func _react(level: int, player: Node3D) -> void:
	var fighting := state == State.ATTACKING or state == State.ESCAPING or state == State.DEFENDING
	if not fighting:
		if level == 1 and state != State.DETECTING and state != State.INVESTIGATING and _nerves <= 0.5:
			_enter(State.DETECTING, randf_range(2.5, 5.0))
		elif level == 2 and player != null:
			_alarmed(player)
		elif level == 3 and player != null:
			_certain(player)
	var shown := level
	if state == State.ATTACKING or state == State.ESCAPING:
		shown = 3 if target == player or level >= 2 else mini(level, 1)
	elif state == State.DEFENDING and target == player:
		shown = maxi(level, 2)
	if shown != _alert:
		_alert = shown
		Events.dinosaur_alert_changed.emit(body, shown)
	if level >= 2 and player != null:
		herd.raise_alarm(senses.awareness, senses.last_known, player)


func _alarmed(player: Node3D) -> void:
	if player is Dinosaur:
		var view := _attitude(player as Dinosaur)
		if view == &"flee" and _gap(player) < 30.0:
			_flee(player)
		elif view == &"hunt" and state != State.INVESTIGATING and state != State.DETECTING:
			_enter(State.INVESTIGATING, 12.0)
		elif state != State.DETECTING and state != State.INVESTIGATING:
			_enter(State.DETECTING, 4.0)
		return
	match body.data.temperament:
		DinosaurData.Temperament.SKITTISH:
			if _gap(player) < 35.0:
				_flee(player)
			elif state != State.DETECTING:
				_enter(State.DETECTING, 4.0)
		DinosaurData.Temperament.AGGRESSIVE, DinosaurData.Temperament.TERRITORIAL:
			if state != State.INVESTIGATING and state != State.DETECTING:
				_enter(State.INVESTIGATING, 12.0)
		_:
			if state != State.DETECTING:
				_enter(State.DETECTING, 5.0)


## The animal knows that somebody is there and has to decide.
func _certain(player: Node3D) -> void:
	var gap := _gap(player)
	if player is Dinosaur:
		_meet(player as Dinosaur, gap)
		return
	var size := _foe_size(player)
	match body.data.temperament:
		DinosaurData.Temperament.SKITTISH:
			_flee(player)
		DinosaurData.Temperament.NEUTRAL:
			if gap < 9.0 and body.data.mass_kg > 2000.0:
				_begin_defence(player)
			elif size > 0.35 and gap < 60.0:
				_flee(player)
			elif state != State.DETECTING:
				_enter(State.DETECTING, 5.0)
		DinosaurData.Temperament.DEFENSIVE:
			if gap < 42.0:
				_begin_defence(player)
			elif state != State.DETECTING:
				_enter(State.DETECTING, 5.0)
		DinosaurData.Temperament.TERRITORIAL:
			if size > 1.3:
				_flee(player)
			elif gap < 55.0 or _hurt_by_player:
				_attack(player)
			elif state != State.INVESTIGATING:
				_enter(State.INVESTIGATING, 10.0)
		DinosaurData.Temperament.AGGRESSIVE:
			if size > 1.3 and herd.awake_members().size() < 3:
				_flee(player)
			else:
				_attack(player)


## The player is an animal too: size, diet, temper and company decide who runs.
func _meet(who: Dinosaur, gap: float) -> void:
	match _attitude(who):
		&"flee":
			if gap < 52.0:
				_flee(who)
				return
		&"defend":
			if gap < 40.0:
				_begin_defence(who)
				return
		&"hunt":
			if gap < 60.0 or _hurt_by_player:
				_attack(who)
			elif state != State.INVESTIGATING:
				_enter(State.INVESTIGATING, 10.0)
			return
	if state != State.DETECTING:
		_enter(State.DETECTING, 5.0)


## What this animal thinks of another one: &"ignore", &"watch", &"flee", &"defend" (threatens, strikes when approached) or &"hunt".
func _attitude(who: Dinosaur) -> StringName:
	var temper := body.data.temperament
	if who.data.id == body.data.id:
		# Only a leader sees a rival in its own kind.
		return &"defend" if body.variant == &"alpha" and body.is_predator() else &"ignore"
	var pack := maxi(herd.awake_members().size(), 1)
	var mine := might(body) * (1.0 + 0.3 * (mini(pack, 6) - 1))
	var other := might(who)
	if body.is_predator():
		if who.is_predator():
			if other > mine * 1.25:
				return &"flee"
			if temper == DinosaurData.Temperament.AGGRESSIVE or temper == DinosaurData.Temperament.TERRITORIAL:
				return &"hunt" if mine > other * 1.1 else &"defend"
			return &"watch"
		var prey := who.data.mass_kg < body.data.mass_kg * (7.0 if pack > 2 else 1.8)
		if prey and (temper == DinosaurData.Temperament.AGGRESSIVE or herd.activity == &"hunt"):
			return &"hunt"
		return &"watch" if prey else &"ignore"
	if not who.is_predator():
		return &"ignore"
	if who.data.mass_kg < body.data.mass_kg * 0.025:
		return &"watch"
	if temper == DinosaurData.Temperament.SKITTISH:
		return &"flee"
	if temper == DinosaurData.Temperament.DEFENSIVE or body.data.mass_kg > who.data.mass_kg * 1.2:
		return &"defend"
	return &"flee"


static func might(d: Dinosaur) -> float:
	return sqrt(d.data.mass_kg) * (1.25 if d.is_predator() else 0.85) * (1.2 if d.variant == &"alpha" else 1.0) * (0.5 + 0.5 * d.health / maxf(d.max_health, 1.0))


## Threat of somebody compared with this animal: 0 no matter, about 0.5 worth running from, above 1.3 a superior enemy.
func _foe_size(who: Node3D) -> float:
	var d := who as Dinosaur
	if d == null:
		return {DinosaurData.Tier.SMALL: 0.95, DinosaurData.Tier.MEDIUM: 0.7, DinosaurData.Tier.DANGEROUS: 0.5, DinosaurData.Tier.APEX: 0.4}[body.data.tier]
	if d.data.id == body.data.id:
		return 0.0
	if not d.is_predator():
		return 0.0 if not body.is_predator() else 0.3
	return clampf(pow(d.data.mass_kg / body.data.mass_kg, 0.4) * (1.0 if not body.is_predator() else 0.8), 0.0, 3.0)


func _gap(who: Node3D) -> float:
	var to := who.global_position - body.global_position
	to.y = 0.0
	return maxf(to.length() - DinoMelee.radius_of(who), 0.0)


# ---------------------------------------------------------------- other animals

func _scan_others() -> void:
	if state == State.ATTACKING or state == State.ESCAPING:
		return
	var prey: Dinosaur = null
	var prey_d := 75.0
	var hungry := body.is_predator() and herd.activity == &"hunt" and herd.ally_of == null
	for n: Node in body.get_tree().get_nodes_in_group(&"dinosaurs"):
		var d := n as Dinosaur
		if d == null or d == body or d.data.id == body.data.id or not d.is_active():
			continue
		var gap := _gap(d)
		if d.is_predator():
			var danger := _foe_size(d)
			var hunting := d.brain != null and d.brain.state_name() == &"attacking"
			var near := (26.0 if hunting or d.move_speed > d.data.walk_speed * 1.6 else 13.0) * clampf(danger, 0.4, 1.6)
			if danger > 0.55 and gap < near:
				if body.data.temperament == DinosaurData.Temperament.DEFENSIVE or (not body.is_predator() and body.data.mass_kg > d.data.mass_kg * 1.3):
					_begin_defence(d)
				else:
					_flee(d)
				return
		elif hungry and gap < prey_d and d.data.mass_kg < body.data.mass_kg * (3.0 if herd.awake_members().size() > 2 else 1.4):
			prey_d = gap
			prey = d
	if prey != null:
		_attack(prey)
	elif herd.ally_of != null and is_instance_valid(herd.quarry) and bool(herd.quarry.call(&"is_alive")):
		_attack(herd.quarry)


# ---------------------------------------------------------------- calm life

func _daily_life() -> void:
	var w := body.intent
	w.look_at = Vector3.INF
	if herd.ally_of != null:
		_follow_ally()
		return
	match herd.activity:
		&"roam", &"hunt", &"drink", &"march":
			_travel_with_herd()
		&"rest":
			_rest_a_while()
		_:
			_graze()


func _follow_ally() -> void:
	if not is_instance_valid(herd.ally_of):
		return
	herd.anchor = herd.ally_of.global_position
	var place := herd.ally_of.global_position + herd.ally_of.global_basis.x * (2.6 if slot % 2 == 0 else -2.6) * body.body_scale + herd.ally_of.global_basis.z * 2.0
	var gap := body.global_position.distance_to(place)
	if gap > 1.6:
		_travel_to(place, minf(body.data.run_speed, maxf(herd.ally_of.move_speed * 1.15, body.data.walk_speed)) if gap > 3.0 else body.data.walk_speed, State.WALKING)
	else:
		_stand()


func _graze() -> void:
	var w := body.intent
	if state == State.EATING:
		if _wait > 0.0:
			w.posture = &"eat"
			return
		w.posture = &""
		_enter(State.IDLE, randf_range(2.0, 6.0))
		return
	if state == State.WALKING:
		if _travel_to(_goal, body.data.walk_speed * 0.85, State.WALKING, body.get_body_radius() + 0.8) or _wait < 0.0:
			if body.is_predator():
				_enter(State.IDLE, randf_range(3.0, 8.0))
			else:
				_enter(State.EATING, randf_range(7.0, 18.0))
				w.stop()
				w.posture = &"eat"
		return
	_stand()
	if _wait <= 0.0:
		_goal = herd.place(slot)
		if body.global_position.distance_to(_goal) < body.data.body_radius * 2.5 + 1.0:
			_enter(State.EATING if not body.is_predator() else State.IDLE, randf_range(6.0, 15.0))
		else:
			_enter(State.WALKING, 25.0)


func _travel_with_herd() -> void:
	var first := herd.leader()
	if first == body or first == null:
		if herd.goal.distance_to(body.global_position) > body.get_body_radius() * 2.0 + 3.0:
			var trot := herd.activity == &"march"
			_travel_to(herd.goal, body.data.run_speed * 0.5 if trot else body.data.walk_speed, State.RUNNING if trot else State.WALKING)
			return
	else:
		var back := first.forward() * -(first.get_body_radius() * 2.0 + 1.0) * ceilf(slot * 0.5 + 0.2) * 1.4
		var side := first.global_basis.x.normalized() * first.get_body_radius() * 2.6 * (1.0 if slot % 2 == 0 else -1.0)
		var place := first.global_position + back + side
		var gap := body.global_position.distance_to(place)
		if gap > body.get_body_radius() + 1.5:
			var hurry := clampf((gap - 9.0) / 20.0, 0.0, 1.0)
			_travel_to(place, lerpf(body.data.walk_speed * 1.05, body.data.run_speed * 0.62, hurry), State.RUNNING if hurry > 0.25 else State.WALKING)
			return
	if herd.activity == &"drink":
		_drink()
	else:
		_stand()
		if state != State.IDLE:
			_enter(State.IDLE, 5.0)


func _drink() -> void:
	var w := body.intent
	if state != State.DRINKING:
		_enter(State.DRINKING, randf_range(9.0, 20.0))
		_goal = _shore()
	if _goal.is_finite() and body.global_position.distance_to(_goal) > body.get_body_radius() + 1.0 and _wait > 0.0:
		_travel_to(_goal, body.data.walk_speed * 0.8, State.DRINKING)
		return
	w.stop()
	w.posture = &"drink" if _wait > 0.0 and _goal.is_finite() else &""
	if _wait < -4.0:
		_enter(State.IDLE, 3.0)


## Nearest place where the muzzle reaches water but the feet stay dry.
func _shore() -> Vector3:
	var p := body.global_position
	for ring: float in [3.0, 7.0, 12.0, 18.0, 26.0]:
		for i: int in 10:
			var a := i * TAU / 10.0 + slot
			var q := Vector3(p.x + cos(a) * ring, 0.0, p.z + sin(a) * ring)
			if WorldInfo.water_depth(q.x, q.z) > 0.15:
				var dir := (q - p).normalized()
				q -= dir * body.rig.front * 0.7
				return Vector3(q.x, WorldInfo.height(q.x, q.z), q.z)
	return Vector3.INF


func _rest_a_while() -> void:
	# One animal of a larger herd keeps watch.
	var guard := herd.members.size() > 2 and slot == int(Time.get_ticks_msec() / 60000.0) % herd.members.size()
	var place := herd.place(slot, true)
	if state != State.RESTING and body.global_position.distance_to(place) > body.data.body_radius * 4.0 + 3.0:
		_travel_to(place, body.data.walk_speed * 0.8, State.WALKING)
		return
	_stand()
	if state != State.RESTING:
		_enter(State.RESTING, randf_range(20.0, 60.0))
	if not guard:
		body.intent.posture = &"sleep" if herd.is_night_rest() else &"rest"
	else:
		body.intent.posture = &""


func _stand() -> void:
	body.intent.stop()
	body.intent.posture = &""
	body.intent.face = Vector3.ZERO


# ---------------------------------------------------------------- suspicion

func _watch() -> void:
	_stand()
	var w := body.intent
	w.look_at = senses.last_known + Vector3.UP * 1.3 if senses.last_known.is_finite() else Vector3.INF
	var to := senses.last_known - body.global_position
	if senses.last_known.is_finite() and absf(body.forward().angle_to(Vector3(to.x, 0.0, to.z))) > 0.9:
		w.face = to
	elif senses.awareness > 0.55:
		w.posture = &"alert"
	if senses.awareness > 0.6 and not _spoken:
		_spoken = true
		body._say(&"alert")
	if _wait > 0.0:
		return
	if senses.awareness < DinoSenses.CURIOUS:
		_nerves = 1.0
		_relax()
	elif body.is_predator() and senses.awareness < 1.0:
		_enter(State.INVESTIGATING, 14.0)
	else:
		_wait = 2.0


func _investigate() -> void:
	body.intent.posture = &""
	var p := senses.last_known
	if not p.is_finite() or _wait < 0.0:
		_relax()
		return
	body.intent.look_at = p + Vector3.UP
	if _travel_to(p, body.data.walk_speed * 1.1, State.INVESTIGATING, 9.0 + body.get_body_radius()):
		if senses.awareness < 0.5:
			_enter(State.SEARCHING, 14.0)
			_goal = Vector3.INF
		else:
			_stand()
			body.intent.face = p - body.global_position


func _search() -> void:
	body.intent.posture = &""
	if _wait < 0.0:
		_enter(State.RETURNING, 60.0)
		return
	if not _goal.is_finite() or _travel_to(_goal, body.data.walk_speed * 1.25, State.SEARCHING, 3.0):
		var base := senses.last_known if senses.last_known.is_finite() else body.global_position
		_goal = WorldInfo.random_point({"near": base, "max_dist": 24.0, "min_dist": 6.0, "radius": body.get_body_radius(), "tries": 6})


# ---------------------------------------------------------------- flight

func _flee(from: Node3D) -> void:
	if herd.brave and _panic_left <= 0.0:
		if from != null and state != State.ATTACKING:
			_attack(from)
		return
	if state == State.ATTACKING and body.data.tier >= DinosaurData.Tier.DANGEROUS and body.health > body.max_health * 0.3:
		return
	target = from
	_flee_from = from.global_position if from != null else senses.last_known
	if state != State.ESCAPING:
		_flee_heading = Vector3.ZERO
		body._say(&"alert")
		_enter(State.ESCAPING, randf_range(7.0, 11.0))
	herd.raise_alarm(1.0, _flee_from, from)


func _escape(_step: float) -> void:
	var w := body.intent
	w.posture = &""
	w.look_at = Vector3.INF
	if is_instance_valid(target) and target.global_position.distance_to(body.global_position) < 90.0:
		_flee_from = target.global_position
	var away := body.global_position - _flee_from
	away.y = 0.0
	var far := away.length()
	away = away.normalized() if far > 0.1 else body.forward()
	# The herd runs together: everybody leans towards the direction of the others.
	var common := Vector3.ZERO
	for m: Dinosaur in herd.members:
		if is_instance_valid(m) and m != body and m.move_speed > m.data.walk_speed:
			common += m.forward()
	var wish := away + common.limit_length(1.0) * 0.55 + DinoSteering.spacing(body, herd.members) * 1.1
	if _flee_heading != Vector3.ZERO:
		wish = wish.normalized() + _flee_heading * 0.5
	_flee_heading = DinoSteering.steer(body, wish, body.data.run_speed)
	w.go(_flee_heading, body.data.run_speed * (1.0 if far < 55.0 or _panic_left > 0.0 else 0.7))
	var a := body.abilities.choose(far)
	if a == &"fleet_foot" or a == &"adrenaline":
		_use(a, null)
	var safe := 70.0 + body.data.sight_range * 0.35
	if (far > safe or _wait < -14.0) and _panic_left <= 0.0:
		senses.awareness = minf(senses.awareness, 0.3)
		herd.home = herd.home.lerp(body.global_position, 0.25) if not herd.fixed else herd.home
		_nerves = 1.0
		target = null
		_enter(State.RETURNING if body.global_position.distance_to(herd.home) > herd.home_radius else State.IDLE, 5.0)


# ---------------------------------------------------------------- defence

func _begin_defence(from: Node3D) -> void:
	target = from
	if state != State.DEFENDING:
		_roared = false
		_enter(State.DEFENDING, 10.0)
		herd.raise_alarm(0.9, from.global_position, from)


func _defend(_step: float) -> void:
	if not is_instance_valid(target) or not bool(target.call(&"is_alive")):
		_relax()
		return
	var w := body.intent
	var gap := _gap(target)
	_stand()
	w.look_at = target.global_position + Vector3.UP * 1.2
	w.face = target.global_position - body.global_position
	if gap > 48.0 or _wait < -6.0:
		_enter(State.RETURNING, 8.0)
		senses.awareness = minf(senses.awareness, 0.5)
		return
	if gap < 34.0:
		_wait = maxf(_wait, 0.0)
	if not _roared and not body.busy():
		_roared = true
		w.action = &"roar"
		return
	w.posture = &"alert" if gap > 16.0 and not body.busy() else &""
	if gap < 15.0 or body.health < body.max_health * 0.75:
		_attack(target)


# ---------------------------------------------------------------- fight and hunt

func _attack(who: Node3D) -> void:
	if who == null or not bool(who.call(&"is_alive")):
		return
	target = who
	if state != State.ATTACKING:
		_fight_start = body.global_position
		_roared = body.data.tier < DinosaurData.Tier.DANGEROUS or not who.is_in_group(&"player")
		_strike_wait = randf_range(0.0, 0.5)
		_enter(State.ATTACKING, 38.0)
		if who.is_in_group(&"player"):
			herd.raise_alarm(1.0, who.global_position, who)


func _fight(_step: float) -> void:
	var w := body.intent
	w.posture = &""
	if not is_instance_valid(target) or not bool(target.call(&"is_alive")) or (target is Dinosaur and not (target as Dinosaur).is_active()):
		_after_kill()
		return
	var gap := _gap(target)
	var hurt := body.health / body.max_health
	var brave := 0.12 if body.data.tier >= DinosaurData.Tier.DANGEROUS else 0.3
	if hurt < brave and not herd.brave and body.data.temperament != DinosaurData.Temperament.TERRITORIAL:
		_flee(target)
		return
	var tired := body.stamina < 0.06 and gap > 14.0
	var leash := 190.0 if _hurt_by_player else 130.0
	if tired or _wait < 0.0 or body.global_position.distance_to(_fight_start) > leash:
		target = null
		senses.awareness = minf(senses.awareness, 0.6)
		_goal = Vector3.INF
		_enter(State.SEARCHING if body.is_predator() else State.RETURNING, 12.0)
		return
	w.look_at = target.global_position + Vector3.UP * (1.2 if not target is Dinosaur else (target as Dinosaur).rig.hip_height)
	w.target = target
	var to := target.global_position - body.global_position
	to.y = 0.0
	var reach := body.reach()
	var leaving := maxf(_drift(target).dot(to.normalized()), 0.0)
	if body.busy():
		if body.current_action() != &"" and not body.abilities.is_charging():
			w.face = to
			if body.current_action() == &"attack":
				_keep_up(to, gap, reach, leaving)
		return
	# Big animals warn first: the player gets a chance to back away.
	if not _roared:
		_roared = true
		_stand()
		w.face = to
		w.action = &"roar"
		herd.voice_rest = 11.0
		_strike_wait = 1.5
		return
	# Where the other one will be when the jaws close.
	var then := gap + leaving * 0.45
	var off := absf(rad_to_deg(body.forward().angle_to(to)))
	var ready := _strike_wait <= 0.0 and body.can_strike()
	if _strike_wait <= 0.0:
		var ability := body.abilities.choose(then)
		if ability in DinoAbilities.VOICES:
			ability = ability if herd.voice_rest <= 0.0 else &""
		elif ability in DinoAbilities.BITES and then > reach:
			ability = &""
		if ability != &"" and (off < 30.0 or body.rig.attack_kind == &"tail") and randf() < 0.5:
			_use(ability, target)
			if ability in DinoAbilities.VOICES:
				herd.voice_rest = 11.0
			_strike_wait = randf_range(1.0, 2.4)
			return
	var tail := body.rig.attack_kind == &"tail"
	if (gap if tail else gap + leaving * 0.2) < (body.rig.back * body.body_scale * 0.8 if tail else reach) and ready:
		if tail and off < 110.0:
			# Tail fighters turn their back on the enemy before they strike.
			_stand()
			w.face = -to
			return
		if not tail and off >= (62.0 if body.data.mass_kg < 500.0 else 42.0):
			# Close enough, but the mouth points elsewhere: turn on the spot instead of running circles.
			_stand()
			w.face = to
			return
		if tail or off < 62.0:
			if tail:
				_stand()
			else:
				_keep_up(to, gap, reach, leaving)
			w.action = &"attack"
			_strike_wait = body.data.attack_cooldown * randf_range(0.9, 1.6)
			_wait = maxf(_wait, 14.0)
			_side = -_side
			return
	_approach(to, gap, reach)


## Stays at biting distance during a strike, also when the other one walks on.
func _keep_up(to: Vector3, gap: float, reach: float, leaving: float) -> void:
	var speed := minf(leaving * 1.1 + maxf(gap - reach * 0.45, 0.0) * 2.5, body.data.run_speed * 0.85)
	if speed > 0.3:
		body.intent.go(to.normalized(), speed)
	else:
		_stand()


## Velocity of somebody over the ground.
func _drift(who: Node3D) -> Vector3:
	var v := Vector3.ZERO
	if who is Dinosaur:
		v = (who as Dinosaur).forward() * (who as Dinosaur).move_speed
	elif who is CharacterBody3D:
		v = (who as CharacterBody3D).velocity
	v.y = 0.0
	return v


func _approach(to: Vector3, gap: float, reach: float) -> void:
	var w := body.intent
	var dir := to.normalized()
	var speed := body.data.run_speed
	var small := body.data.mass_kg < 500.0
	var crowd := 0
	for m: Dinosaur in herd.members:
		if is_instance_valid(m) and m != body and m.is_active() and m.get_instance_id() < body.get_instance_id():
			var b := m.brain as AiBrain
			if b != null and b.state == State.ATTACKING and b.target == target:
				crowd += 1
	var v := _drift(target)
	var circle := small and (_strike_wait > 0.35 or crowd >= ATTACKERS) and gap < 11.0
	if circle:
		# Packs dance around the prey and dart in one after the other.
		var ring := 5.5 + crowd * 1.2
		var around := dir.cross(Vector3.UP) * _side
		var wish := v + (around + dir * clampf((gap - ring) / 3.0, -1.0, 1.0)).normalized() * speed * 0.5
		speed = minf(wish.length(), speed)
		dir = wish.normalized()
	elif gap < reach * 0.8 and _strike_wait > 0.0:
		_stand()
		w.face = to
		return
	else:
		# Aim at where the target will be.
		dir = (to + v * clampf(gap / maxf(speed, 1.0), 0.0, 1.2) * 0.7).normalized()
		# Nobody can bite what lies inside the own turning circle, and a heavy body needs room to brake.
		var off := body.forward().angle_to(dir)
		var turn := deg_to_rad(body.data.turn_rate_deg) * 0.65
		var fits := turn * to.length() / (2.0 * maxf(sin(minf(off, PI * 0.5)), 0.05))
		var brake := sqrt(2.6 * body.data.acceleration * maxf(gap - reach * 0.45, 0.0)) + maxf(v.dot(dir), 0.0) * 1.15
		speed = minf(speed, minf(fits, brake))
	dir += DinoSteering.spacing(body, herd.members) * 0.8
	w.go(DinoSteering.steer(body, dir, speed), speed)


func _use(ability: StringName, who: Node3D) -> void:
	body.intent.target = who
	body.intent.action = &"ability_1" if ability == body.data.ability_1 else &"ability_2"


func _after_kill() -> void:
	var fed := is_instance_valid(target) and target is Dinosaur and not (target as Dinosaur).is_alive() and body.is_predator()
	if fed:
		herd.hunger = 0.0
		herd.anchor = target.global_position
		herd.activity = &"graze"
		herd.left = 40.0
		body.intent.stop()
		body.intent.posture = &"eat"
		target = null
		_enter(State.EATING, randf_range(14.0, 26.0))
	else:
		target = null
		_relax()


# ---------------------------------------------------------------- moving

## Walks towards a point; true when it has arrived.
func _travel_to(point: Vector3, speed: float, as_state: State, near: float = 2.0) -> bool:
	var w := body.intent
	if state != as_state:
		_enter(as_state, maxf(_wait, 20.0))
	if not point.is_finite():
		return true
	var to := point - body.global_position
	to.y = 0.0
	var d := to.length()
	if d < near:
		_stand()
		return true
	var wish := to / d + DinoSteering.spacing(body, herd.members) * 0.9
	w.posture = &""
	w.go(DinoSteering.steer(body, wish, speed), speed * clampf(d / (near * 1.5), 0.55, 1.0))
	return false


func _enter(s: State, seconds: float) -> void:
	state = s
	_wait = seconds
	_stuck = 0.0
	if s != State.DETECTING:
		_spoken = false
	if s != State.EATING and s != State.DRINKING and s != State.RESTING:
		body.intent.posture = &""
	if s == State.IDLE or s == State.DETECTING:
		body.intent.stop()


func _relax() -> void:
	target = null
	_hurt_by_player = false
	_stand()
	body.intent.look_at = Vector3.INF
	_enter(State.IDLE, randf_range(2.0, 5.0))


## Animals that push against something for a while choose another way.
func _notice_stuck(step: float) -> void:
	var want := body.intent.speed
	if want > 0.3 and not body.busy():
		var moved := body.global_position.distance_to(_last_pos)
		_stuck = _stuck + step if moved < want * step * 0.15 else maxf(_stuck - step, 0.0)
		if _stuck > 2.5:
			_stuck = 0.0
			if state == State.WALKING or state == State.RETURNING or state == State.SEARCHING:
				herd.goal = herd.home
				_enter(State.IDLE, 2.0)
	_last_pos = body.global_position


# ---------------------------------------------------------------- events

func on_noise(position: Vector3, radius: float, source: Node, kind: StringName) -> void:
	if source == body or state == State.ATTACKING:
		return
	var d := source as Dinosaur
	if d != null and d.data.id == body.data.id and not d.is_in_group(&"player"):
		return
	var by_player := is_instance_valid(source) and source.is_in_group(&"player")
	var clear := senses.hear(position, radius, by_player, kind, _drowsy())
	if clear <= 0.0:
		return
	if kind == &"gunshot" and body.data.tier < DinosaurData.Tier.DANGEROUS and source is Node3D:
		herd.raise_alarm(0.95, position, source as Node3D)
	elif kind == &"roar" and d != null and clear > 0.25 and _foe_size(d) > 0.7 and not body.is_predator():
		_flee(d)


func on_damaged(info: DamageInfo) -> void:
	var who := info.source as Node3D if is_instance_valid(info.source) else null
	senses.awareness = 1.0
	senses.quiet = 0.0
	if who == null:
		_flee_from = body.global_position + info.direction * -10.0
		senses.last_known = _flee_from
		return
	_hurt_by_player = _hurt_by_player or who.is_in_group(&"player")
	senses.last_known = who.global_position
	herd.raise_alarm(1.0, who.global_position, who)
	if state == State.ATTACKING and target == who:
		_wait = maxf(_wait, 20.0)
		return
	var coward := body.data.temperament == DinosaurData.Temperament.SKITTISH or body.health < body.max_health * 0.2
	if who is Dinosaur and might(who as Dinosaur) > might(body) * (1.0 + 0.3 * (herd.awake_members().size() - 1)) * 1.6:
		coward = true
	if body.data.temperament == DinosaurData.Temperament.NEUTRAL:
		coward = _gap(who) > 14.0
	if coward:
		_flee(who)
	elif _gap(who) < 140.0:
		_roared = true
		_attack(who)
	else:
		_flee(who)


func on_afflicted(id: StringName, source: Node3D) -> void:
	match id:
		&"panic":
			if body.data.tier < DinosaurData.Tier.APEX and source != null:
				_panic_left = body.status.left(&"panic")
				state = State.IDLE
				_flee(source)
		&"calm":
			senses.awareness = 0.0
			herd.calm_down()
			if state != State.ATTACKING or not _hurt_by_player:
				_relax()
		&"rally":
			if source != null:
				_attack(source)


func on_downed() -> void:
	herd.raise_alarm(1.0, body.global_position, null)
	if _alert != 0:
		_alert = 0
		Events.dinosaur_alert_changed.emit(body, 0)


func on_woken() -> void:
	senses.awareness = 0.6
	_nerves = 1.0
	if Game.has_player() and Game.player != null and body.global_position.distance_to(Game.player.global_position) < 50.0:
		_flee(Game.player)
	else:
		_relax()
