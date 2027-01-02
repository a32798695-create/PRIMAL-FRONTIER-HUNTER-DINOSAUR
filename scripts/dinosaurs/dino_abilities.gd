## The 24 special abilities. TABLE holds the numbers, start() begins one, land() is its effective moment (taken from the clip), tick()
## carries charges, leaps and combos. Wild animals and the player use the same code.
class_name DinoAbilities
extends RefCounted

## cooldown, range (min, max metres to the target for the AI), clip fallback, rooted, and the numbers of the effect.
const TABLE: Dictionary = {
	&"pounce": {"cooldown": 6.0, "range": Vector2(3.5, 10.0), "clip": &"attack", "damage": 1.7, "distance": 9.0},
	&"pack_call": {"cooldown": 45.0, "range": Vector2(0.0, 60.0), "clip": &"roar", "seconds": 25.0, "count": 2},
	&"venom_spit": {"cooldown": 7.0, "range": Vector2(4.0, 18.0), "clip": &"attack", "damage": 0.6, "seconds": 4.0},
	&"frill_display": {"cooldown": 16.0, "range": Vector2(0.0, 9.0), "clip": &"roar", "radius": 16.0, "seconds": 5.0, "mass": 3000.0},
	&"headbutt": {"cooldown": 7.0, "range": Vector2(3.0, 11.0), "clip": &"attack", "damage": 1.9, "speed": 1.15, "time": 1.1, "impulse": 12.0, "stun": 1.2},
	&"adrenaline": {"cooldown": 22.0, "range": Vector2(0.0, 40.0), "clip": &"alert", "haste": 0.45, "seconds": 6.0},
	&"resonant_call": {"cooldown": 24.0, "range": Vector2(0.0, 30.0), "clip": &"roar", "radius": 42.0, "heal": 0.18, "seconds": 10.0},
	&"fleet_foot": {"cooldown": 30.0, "range": Vector2(0.0, 40.0), "clip": &"alert", "haste": 0.18, "seconds": 14.0},
	&"tail_sweep": {"cooldown": 7.0, "range": Vector2(0.0, 6.5), "clip": &"attack", "damage": 1.35, "arc": 200.0, "impulse": 9.0},
	&"plate_flush": {"cooldown": 26.0, "range": Vector2(0.0, 14.0), "clip": &"alert", "radius": 15.0, "seconds": 7.0, "heal": 0.16, "mass": 2500.0},
	&"horn_charge": {"cooldown": 10.0, "range": Vector2(6.0, 24.0), "clip": &"alert", "damage": 2.1, "speed": 1.35, "time": 2.4, "impulse": 14.0, "stun": 1.6, "through": true},
	&"shield_stance": {"cooldown": 18.0, "range": Vector2(0.0, 12.0), "clip": &"alert", "guard": 0.8, "seconds": 5.0},
	&"ambush_sprint": {"cooldown": 20.0, "range": Vector2(14.0, 60.0), "clip": &"alert", "haste": 0.30, "seconds": 5.0},
	&"ram": {"cooldown": 9.0, "range": Vector2(4.0, 14.0), "clip": &"attack", "damage": 1.6, "speed": 1.1, "time": 1.2, "impulse": 12.0, "stun": 1.8},
	&"hatchet_bite": {"cooldown": 6.0, "range": Vector2(0.0, 5.5), "clip": &"attack", "damage": 1.25, "weak": 0.14, "seconds": 9.0},
	&"hunting_fury": {"cooldown": 26.0, "range": Vector2(0.0, 20.0), "clip": &"roar", "seconds": 8.0},
	&"tail_club": {"cooldown": 9.0, "range": Vector2(0.0, 5.5), "clip": &"attack", "damage": 2.0, "arc": 130.0, "impulse": 13.0, "stun": 2.4},
	&"fortify": {"cooldown": 24.0, "range": Vector2(0.0, 12.0), "clip": &"alert", "guard": 0.65, "seconds": 6.0},
	&"river_surge": {"cooldown": 9.0, "range": Vector2(5.0, 16.0), "clip": &"attack", "damage": 1.5, "speed": 1.5, "time": 0.9, "impulse": 10.0, "stun": 0.8},
	&"claw_combo": {"cooldown": 10.0, "range": Vector2(0.0, 6.5), "clip": &"attack", "damage": 0.7, "arc": 150.0, "impulse": 6.0, "blows": 3},
	&"crushing_bite": {"cooldown": 9.0, "range": Vector2(0.0, 7.0), "clip": &"attack", "damage": 1.9, "impulse": 8.0},
	&"terror_roar": {"cooldown": 28.0, "range": Vector2(0.0, 30.0), "clip": &"roar", "radius": 45.0, "seconds": 7.0},
	&"ground_stomp": {"cooldown": 10.0, "range": Vector2(0.0, 10.0), "clip": &"attack", "damage": 1.1, "radius": 14.0, "impulse": 10.0, "stun": 1.5},
	&"canopy_feast": {"cooldown": 30.0, "range": Vector2(0.0, 40.0), "clip": &"eat", "radius": 24.0, "heal": 0.25, "seconds": 3.5},
}

## Abilities that strike on the spot: the other one has to be within reach.
const BITES: Array[StringName] = [&"crushing_bite", &"hatchet_bite", &"claw_combo"]
## Abilities that are a cry; nobody cries twice in a row.
const VOICES: Array[StringName] = [&"pack_call", &"frill_display", &"resonant_call", &"hunting_fury", &"terror_roar"]
const CHARGES: Array[StringName] = [&"headbutt", &"horn_charge", &"ram", &"river_surge"]

var _body: Dinosaur
var _wait: Dictionary = {}
var _charge: Dictionary = {}
var _leap_target: Node3D
var _leaping: bool = false
var _blows: PackedFloat32Array = []
var _blow_time: float = 0.0


func _init(body: Dinosaur) -> void:
	_body = body


func reset() -> void:
	_wait.clear()
	_charge.clear()
	_blows.clear()
	_leaping = false


func cooldown_left(id: StringName) -> float:
	return float(_wait.get(id, 0.0))


func cooldown_total(id: StringName) -> float:
	return float(TABLE[id]["cooldown"]) if TABLE.has(id) else 1.0


func ready(id: StringName) -> bool:
	return TABLE.has(id) and not _wait.has(id)


func is_charging() -> bool:
	return not _charge.is_empty()


## Ability a wild animal would use on a target at this distance, or &"".
func choose(distance: float) -> StringName:
	for id: StringName in [_body.data.ability_1, _body.data.ability_2]:
		if ready(id):
			var r: Vector2 = TABLE[id]["range"]
			if distance >= r.x and distance <= r.y and not _pointless(id):
				return id
	return &""


func _pointless(id: StringName) -> bool:
	var hurt := _body.health / _body.max_health
	match id:
		&"pack_call":
			# Calling makes sense while somebody of the pack is not in the fight yet.
			for a: Dinosaur in _pack(70.0):
				if a.brain.state_name() != &"attacking":
					return false
			return not _body.is_in_group(&"player")
		&"fortify", &"shield_stance", &"plate_flush":
			return hurt > 0.85
		&"canopy_feast", &"resonant_call":
			return hurt > 0.6
		&"fleet_foot", &"adrenaline":
			return _body.move_speed < _body.data.walk_speed
	return false


func start(slot: StringName, target: Node3D) -> bool:
	var id := slot
	if slot == &"ability_1":
		id = _body.data.ability_1
	elif slot == &"ability_2":
		id = _body.data.ability_2
	if not ready(id):
		return false
	var spec: Dictionary = TABLE[id]
	_wait[id] = float(spec["cooldown"])
	var clip: StringName = &"ability_1" if id == _body.data.ability_1 else &"ability_2"
	if not _body.rig.has_clip(clip):
		clip = spec["clip"]
	if CHARGES.has(id):
		_begin_charge(id, spec, target, clip)
		return true
	var buff := spec.has("haste")
	_body.start_action(id, clip, target, 1.0, not buff)
	if id == &"claw_combo":
		_blows = PackedFloat32Array(_body.rig.clips[clip].get("events", [0.5, 1.0, 1.5]))
		_blow_time = 0.0
	return true


# ---------------------------------------------------------------- effective moment

func land(id: StringName, target: Node3D) -> void:
	if not TABLE.has(id):
		return
	var s: Dictionary = TABLE[id]
	var b := _body
	match id:
		&"pounce":
			_take_off(s, target)
		&"pack_call":
			b.bellow(0.7)
			_call_pack(s, target)
		&"venom_spit":
			_spit(s, target)
		&"frill_display":
			b.bellow(0.8)
			_scare(float(s["radius"]), float(s["seconds"]), float(s["mass"]))
		&"terror_roar":
			b.bellow(1.35)
			_scare(float(s["radius"]), float(s["seconds"]), b.data.mass_kg * 1.1)
		&"adrenaline", &"fleet_foot", &"ambush_sprint":
			b.status.add(&"haste", float(s["seconds"]), float(s["haste"]))
			b.status.add(&"tireless", float(s["seconds"]))
			b.stamina = maxf(b.stamina, 0.6)
			Fx.spawn(&"dino_step_dust", b.global_position, Vector3.UP, b.rig.hip_height)
		&"resonant_call":
			b.bellow(1.1)
			_soothe(s)
		&"plate_flush":
			b.status.add(&"mend", float(s["seconds"]), float(s["heal"]) / float(s["seconds"]))
			_scare(float(s["radius"]), 3.0, float(s["mass"]))
			b.set_glow(Color(0.9, 0.25, 0.08, 0.25))
		&"shield_stance", &"fortify":
			b.status.add(&"guard" if id == &"fortify" else &"shield", float(s["seconds"]), float(s["guard"]))
			if id == &"fortify":
				b.status.add(&"rooted", float(s["seconds"]))
			Fx.spawn(&"dino_dig", b.global_position, Vector3.UP, b.rig.hip_height)
		&"hunting_fury":
			b.bellow(0.9)
			b.status.add(&"fury", float(s["seconds"]), 1.0)
		&"tail_sweep", &"tail_club":
			_arc(s, 180.0, DamageInfo.Kind.TAIL)
		&"hatchet_bite", &"crushing_bite":
			_heavy_bite(id, s, target)
		&"ground_stomp":
			_stomp(s)
		&"canopy_feast":
			_mend(b, float(s["heal"]))
			for a: Dinosaur in _friends(float(s["radius"])):
				_mend(a, float(s["heal"]) * 0.7)


func _heavy_bite(id: StringName, s: Dictionary, target: Node3D) -> void:
	var b := _body
	var hits := DinoMelee.sweep(b.get_tree(), b, b.global_position, b.mouth_position(), b.rig.attack_radius * b.body_scale * 1.25)
	if hits.is_empty():
		return
	var h := hits[0]
	for x: Dictionary in hits:
		if x["actor"] == target:
			h = x
	var a := h["actor"] as Node3D
	DinoMelee.hit(b, a, b.attack_power() * float(s["damage"]), DamageInfo.Kind.BITE, h["point"], float(s.get("impulse", 5.0)), 1.0 if id == &"crushing_bite" else 0.3)
	if id == &"hatchet_bite":
		var stack := float(s["weak"])
		if a is Dinosaur:
			stack += (a as Dinosaur).status.strength(&"weak")
		DinoMelee.afflict(a, &"weak", float(s["seconds"]), minf(stack, 0.56), b)
	else:
		DinoMelee.afflict(a, &"slow", 3.0, 0.5, b)
	Audio.play_3d(&"dino.common.bite", h["point"], 3.0, 0.8)
	Events.camera_shake.emit(0.4, 0.3, h["point"])


## Everything in an arc around the body; `centre_deg` 0 is ahead, 180 behind.
func _arc(s: Dictionary, centre_deg: float, kind: DamageInfo.Kind) -> void:
	var b := _body
	var reach := (b.rig.back if centre_deg > 90.0 else b.rig.front) * b.body_scale * 1.05
	var ahead := b.forward().rotated(Vector3.UP, deg_to_rad(centre_deg))
	var any := false
	for h: Dictionary in DinoMelee.sweep(b.get_tree(), b, b.global_position, b.global_position, reach):
		var to := (h["point"] as Vector3) - b.global_position
		to.y = 0.0
		if rad_to_deg(ahead.angle_to(to)) > float(s["arc"]) * 0.5 and to.length() > b.get_body_radius():
			continue
		any = true
		DinoMelee.hit(b, h["actor"], b.attack_power() * float(s["damage"]), kind, h["point"], float(s["impulse"]), 0.35)
		if s.has("stun"):
			DinoMelee.afflict(h["actor"], &"stun", float(s["stun"]), 1.0, b)
	Fx.spawn(&"dino_step_dust", b.global_position + ahead * reach * 0.7, Vector3.UP, b.rig.hip_height * 1.4)
	if any:
		Audio.play_3d(&"dino.common.tail_hit", b.global_position + ahead * reach * 0.6, 3.0)
		Events.camera_shake.emit(0.4, 0.3, b.global_position)


func _stomp(s: Dictionary) -> void:
	var b := _body
	var c := b.global_position + b.forward() * b.rig.front * b.body_scale * 0.35
	var r := float(s["radius"])
	for h: Dictionary in DinoMelee.sweep(b.get_tree(), b, c, c, r):
		var near := 1.0 - 0.6 * clampf(float(h["distance"]) / r, 0.0, 1.0)
		DinoMelee.hit(b, h["actor"], b.attack_power() * float(s["damage"]) * near, DamageInfo.Kind.STOMP, h["point"], float(s["impulse"]) * near, 0.5)
		DinoMelee.afflict(h["actor"], &"stun", float(s["stun"]) * near, 1.0, b)
	Fx.spawn(&"dino_shockwave", WorldInfo.ground(c), Vector3.UP, r / 7.0)
	Audio.play_3d(&"dino.common.stomp", c, 6.0, 0.8)
	Events.camera_shake.emit(1.0, 0.8, c)
	Events.noise_emitted.emit(c, 120.0, b, &"impact")


func _scare(radius: float, seconds: float, mass: float) -> void:
	for a: Node3D in DinoMelee.actors(_body.get_tree(), _body):
		var d := a as Dinosaur
		if a.global_position.distance_to(_body.global_position) > radius or (d != null and (d.data.mass_kg > mass or _friendly(d))):
			continue
		DinoMelee.afflict(a, &"panic", seconds, 1.0, _body)


func _soothe(s: Dictionary) -> void:
	_mend(_body, float(s["heal"]))
	for a: Dinosaur in _friends(float(s["radius"])):
		_mend(a, float(s["heal"]))
	for n: Node in _body.get_tree().get_nodes_in_group(&"dinosaurs"):
		var d := n as Dinosaur
		if d == null or d == _body or d.global_position.distance_to(_body.global_position) > float(s["radius"]) * 2.0:
			continue
		if d.brain != null and not d.is_predator():
			d.brain.on_afflicted(&"calm", _body)
		if _body.is_in_group(&"player"):
			d.status.add(&"revealed", float(s["seconds"]))


func _call_pack(s: Dictionary, target: Node3D) -> void:
	for a: Dinosaur in _pack(70.0):
		if a.brain != null and target != null:
			a.brain.on_afflicted(&"rally", target)
	if _body.is_in_group(&"player") and is_instance_valid(Game.population) and Game.population.has_method(&"spawn_group"):
		var side := _body.global_basis.x.normalized()
		var at := _body.global_position - _body.forward() * 9.0 + side * 3.0
		Game.population.call(&"spawn_group", _body.data.id, at, int(s["count"]), {"ally_of": _body, "seconds": float(s["seconds"])})


func _spit(s: Dictionary, target: Node3D) -> void:
	var b := _body
	var from := b.mouth_position()
	var aim := b.forward() * 15.0 + from
	if is_instance_valid(target):
		aim = target.global_position + Vector3.UP * (1.3 if not target is Dinosaur else (target as Dinosaur).rig.hip_height)
	var v := DinoVenom.new()
	b.get_parent().add_child(v)
	v.launch(b, from, aim, b.attack_power() * float(s["damage"]), float(s["seconds"]))
	Audio.play_3d(&"dino.common.venom", from)


## Who answers a call: the own herd of a wild animal, the companions of the player. Strange packs stay out of it.
func _pack(radius: float) -> Array[Dinosaur]:
	var out: Array[Dinosaur] = []
	var mine := (_body.brain as AiBrain).herd if _body.brain is AiBrain else null
	for a: Dinosaur in _friends(radius):
		var other := (a.brain as AiBrain).herd if a.brain is AiBrain else null
		if other != null and (other == mine or other.ally_of == _body):
			out.append(a)
	return out


func _friends(radius: float) -> Array[Dinosaur]:
	var out: Array[Dinosaur] = []
	for n: Node in _body.get_tree().get_nodes_in_group(&"dinosaurs"):
		var d := n as Dinosaur
		if d != null and d != _body and _friendly(d) and d.global_position.distance_to(_body.global_position) < radius:
			out.append(d)
	return out


func _friendly(d: Dinosaur) -> bool:
	return d.data.id == _body.data.id


func _mend(d: Dinosaur, share: float) -> void:
	d.health = minf(d.health + d.max_health * share, d.max_health)


# ---------------------------------------------------------------- charges and leaps

func _begin_charge(id: StringName, s: Dictionary, target: Node3D, clip: StringName) -> void:
	var speed := _body.data.run_speed * float(s["speed"])
	var time := float(s["time"])
	if id == &"river_surge" and (_body.swimming or WorldInfo.water_depth(_body.global_position.x, _body.global_position.z) > 0.4):
		time *= 2.0
	_charge = {"id": id, "left": time, "speed": speed, "target": target, "done": [], "spec": s, "wind_up": 0.35}
	_body.start_action(id, clip, null, 1.0, false)
	_body._say(&"attack")


## Velocity that replaces the wish of the brain while a charge runs.
func charge_velocity() -> Vector3:
	if _charge.is_empty():
		return Vector3.ZERO
	var f := _body.forward()
	var t := _charge["target"] as Node3D if is_instance_valid(_charge["target"]) else null
	if t != null:
		var to := t.global_position - _body.global_position
		to.y = 0.0
		if to.length_squared() > 1.0 and f.angle_to(to) < 1.4:
			f = f.slerp(to.normalized(), 0.5)
	elif _body.intent.face.length_squared() > 0.1 and f.angle_to(_body.intent.face) < 1.4:
		f = f.slerp(_body.intent.face.normalized(), 0.4)
	return f * (float(_charge["speed"]) if float(_charge["wind_up"]) <= 0.0 else _body.data.walk_speed * 0.5)


func tick(delta: float) -> void:
	for id: StringName in _wait.keys():
		_wait[id] = float(_wait[id]) - delta
		if float(_wait[id]) <= 0.0:
			_wait.erase(id)
	if _body.status.has(&"mend"):
		_mend(_body, _body.status.strength(&"mend") * delta)
	if not _charge.is_empty():
		_run_charge(delta)
	if _leaping:
		_fly()
	if not _blows.is_empty():
		_blow_time += delta
		if _blow_time >= _blows[0]:
			_blows.remove_at(0)
			_arc(TABLE[&"claw_combo"], 0.0, DamageInfo.Kind.CLAW)


func _run_charge(delta: float) -> void:
	_charge["wind_up"] = float(_charge["wind_up"]) - delta
	if float(_charge["wind_up"]) > 0.0:
		return
	_charge["left"] = float(_charge["left"]) - delta
	var b := _body
	var s: Dictionary = _charge["spec"]
	var nose := b.global_position + b.forward() * b.rig.front * b.body_scale * 0.8
	var stop := float(_charge["left"]) <= 0.0 or not b.is_active()
	for h: Dictionary in DinoMelee.sweep(b.get_tree(), b, b.global_position, nose, b.get_body_radius() * 0.7):
		var a := h["actor"] as Node3D
		if (_charge["done"] as Array).has(a) or (a is Dinosaur and _friendly(a as Dinosaur) and not b.is_in_group(&"player")):
			continue
		(_charge["done"] as Array).append(a)
		DinoMelee.hit(b, a, b.attack_power() * float(s["damage"]), DamageInfo.Kind.CHARGE, h["point"], float(s["impulse"]), 0.5)
		DinoMelee.afflict(a, &"stun", float(s["stun"]), 1.0, b)
		Audio.play_3d(&"dino.common.charge_hit", h["point"], 3.0)
		Events.camera_shake.emit(0.6, 0.35, h["point"])
		stop = stop or not s.has("through")
	if stop:
		_charge.clear()


func _take_off(s: Dictionary, target: Node3D) -> void:
	var b := _body
	var to := b.forward() * float(s["distance"])
	if is_instance_valid(target):
		to = target.global_position - b.global_position
		to.y = 0.0
		to = to.limit_length(float(s["distance"]) * 1.1)
	var t := clampf(to.length() / 13.0, 0.35, 0.75)
	b.leap(to / t * 1.1, Dinosaur.GRAVITY * t * 0.5)
	_leap_target = target
	_leaping = true
	Audio.play_3d(&"dino.common.leap", b.global_position)


func _fly() -> void:
	var b := _body
	for h: Dictionary in DinoMelee.sweep(b.get_tree(), b, b.global_position, b.global_position + b.forward() * b.rig.front * 0.7, 0.5):
		var a := h["actor"] as Node3D
		if a is Dinosaur and _friendly(a as Dinosaur) and a != _leap_target:
			continue
		_leaping = false
		b.shove(-b._push * 0.7)
		DinoMelee.hit(b, a, b.attack_power() * float(TABLE[&"pounce"]["damage"]), DamageInfo.Kind.CLAW, h["point"], 5.0, 0.3)
		var light := not a is Dinosaur or (a as Dinosaur).data.mass_kg < b.data.mass_kg * 6.0
		DinoMelee.afflict(a, &"pinned" if light else &"slow", 2.2, 0.5, b)
		Audio.play_3d(&"dino.common.bite", h["point"])
		return
	if not b.airborne:
		_leaping = false


# ---------------------------------------------------------------- questions from the body

func damage_factor(info: DamageInfo) -> float:
	if _body.status.has(&"shield") and (-info.direction).dot(_body.forward()) > 0.35:
		return 1.0 - _body.status.strength(&"shield")
	return 1.0


## Long tails answer whoever stands behind.
func prefers_second_attack(target: Node3D) -> bool:
	if not is_instance_valid(target):
		return false
	var to := _body.global_basis.inverse() * (target.global_position - _body.global_position)
	return to.z > absf(to.x) * 0.3
