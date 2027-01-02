## All shots in flight. Each one travels in short ray segments per physics tick, so travel time, drop and moving targets are real.
##
## Hits on a Hitbox are collected per tick and delivered as one DamageInfo per hitbox: a shotgun blast is one blow, not nine.
class_name Projectiles
extends Node3D

## Once per target and tick when shots reach a living target. downed = it fell or was put to sleep by this hit.
signal target_hit(actor: Node, zone: StringName, downed: bool)

const MASK := (1 << 0) | (1 << 3)
const GRAVITY := 9.81
const MAX_SHOTS := 64
const MAX_IMPACTS_PER_TICK := 4
const IMPACT_NOISE := 28.0

class Shot:
	var position: Vector3
	var velocity: Vector3
	var data: WeaponData
	var power: float = 1.0
	var travelled: float = 0.0
	var fired_at: int = 0
	var source: Node3D
	var exclude: Array[RID] = []
	var tracer: Tracer

## Pool of visible trails, managed by Tracer.take().
var tracers: Array[Tracer] = []

var _shots: Array[Shot] = []
var _darts := StuckDarts.new()
var _impacts: int = 0
var _sound_done: bool = false
var _downed: Node3D = null
var _fired_at: int = 0


func _ready() -> void:
	top_level = true
	add_child(_darts)
	Events.dinosaur_downed.connect(func(d: Node3D, _i: DamageInfo) -> void: _downed = d)


## from is the eye (the shot lands where the crosshair points), muzzle only matters for the visible trail.
func launch(data: WeaponData, from: Vector3, direction: Vector3, source: Node3D, muzzle: Vector3, power: float = 1.0,
		exclude: Array[RID] = []) -> void:
	if _shots.size() >= MAX_SHOTS:
		return
	var s := Shot.new()
	s.position = from
	s.velocity = direction.normalized() * data.muzzle_velocity
	s.data = data
	s.power = power
	s.source = source
	s.fired_at = Engine.get_physics_frames()
	s.exclude = exclude
	s.tracer = Tracer.take(self, data, muzzle, from, direction)
	_shots.append(s)


func count() -> int:
	return _shots.size()


func _physics_process(delta: float) -> void:
	if _shots.is_empty():
		return
	_impacts = 0
	_sound_done = false
	var blows: Dictionary = {}
	for i in range(_shots.size() - 1, -1, -1):
		if not _step(_shots[i], delta, blows):
			if _shots[i].tracer != null:
				_shots[i].tracer.finish()
			_shots.remove_at(i)
	_deliver(blows)


## Moves one shot by one tick. False when it is over.
func _step(s: Shot, delta: float, blows: Dictionary) -> bool:
	var v0 := s.velocity
	s.velocity.y -= GRAVITY * delta
	var from := s.position
	var to := from + (v0 + s.velocity) * 0.5 * delta
	var q := PhysicsRayQueryParameters3D.create(from, to, MASK, s.exclude)
	q.collide_with_areas = true
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	var ground := _analytic_hit(from, to)
	if not ground.is_empty() and (hit.is_empty() or from.distance_squared_to(ground["position"]) < from.distance_squared_to(hit["position"])):
		hit = ground
	if hit.is_empty():
		s.position = to
		s.travelled += from.distance_to(to)
		if s.tracer != null:
			s.tracer.move_to(to)
		return s.travelled < s.data.max_range * 1.25 and absf(to.y) < 2000.0
	s.position = hit["position"]
	s.travelled += from.distance_to(s.position)
	if s.tracer != null:
		s.tracer.move_to(s.position)
	var box := hit.get("collider") as Hitbox
	if box != null:
		_collect(s, box, hit, blows)
	else:
		_hit_world(s, hit)
	return false


## Terrain collision only exists near the player; far away the height function stops the bullet. Water always does.
func _analytic_hit(from: Vector3, to: Vector3) -> Dictionary:
	var w := WorldInfo.water_height(to.x, to.z)
	if w != -INF and to.y < w and from.y >= w:
		return {"position": from.lerp(to, (from.y - w) / maxf(from.y - to.y, 0.0001)), "normal": Vector3.UP, "surface": &"water"}
	if to.y > WorldInfo.height(to.x, to.z) - 0.4 or from.y < WorldInfo.height(from.x, from.z):
		return {}
	var a := 0.0
	var b := 1.0
	for i in 8:
		var m := (a + b) * 0.5
		var p := from.lerp(to, m)
		if p.y < WorldInfo.height(p.x, p.z):
			b = m
		else:
			a = m
	var at := from.lerp(to, a)
	return {"position": at, "normal": WorldInfo.normal(at.x, at.z), "surface": WorldInfo.surface(at.x, at.z)}


func _collect(s: Shot, box: Hitbox, hit: Dictionary, blows: Dictionary) -> void:
	_fired_at = s.fired_at
	var info: DamageInfo = blows.get(box)
	var amount := s.data.damage_at(s.travelled) * s.power
	if info != null:
		info.amount += amount
		return
	var kind := DamageInfo.Kind.TRANQUILIZER if s.data.is_tranquilizer() else DamageInfo.Kind.BULLET
	info = DamageInfo.make(amount, kind, s.source, hit["position"], s.velocity)
	info.normal = hit["normal"]
	info.distance = s.travelled
	info.weapon = s.data
	info.penetration = s.data.penetration
	info.tranq_power = s.data.tranq_power * s.power
	info.impulse = clampf(amount * 0.01, 0.2, 4.0)
	blows[box] = info


func _deliver(blows: Dictionary) -> void:
	# actor -> [best zone, downed]
	var results: Dictionary = {}
	for box: Hitbox in blows:
		if not is_instance_valid(box):
			continue
		var info: DamageInfo = blows[box]
		var dart := info.kind == DamageInfo.Kind.TRANQUILIZER
		Fx.spawn(&"hit_dart" if dart else &"hit_hide", info.position, info.normal, clampf(0.6 + info.amount / 220.0, 0.7, 1.8))
		Audio.play_3d(&"weapon.dart_hit" if dart else &"weapon.impact.hide", info.position)
		if dart:
			_darts.stick(box, info.position, info.direction)
		var actor := box.actor
		var was_up := _is_up(actor)
		if was_up and actor not in results:
			results[actor] = [&"limb", false]
			Trophies.note_hit(actor, _fired_at)
		_downed = null
		var condition := Trophies.condition(actor) if was_up else 0.0
		box.receive(info)
		if was_up and is_instance_valid(actor):
			Trophies.note_work(actor, condition, info)
		if was_up:
			var r: Array = results[actor]
			r[1] = bool(r[1]) or _downed == actor or not _is_up(actor)
			if _rank(info.zone) > _rank(r[0]):
				r[0] = info.zone
	for actor: Variant in results:
		if is_instance_valid(actor):
			target_hit.emit(actor, results[actor][0], results[actor][1])


func _is_up(actor: Node) -> bool:
	return is_instance_valid(actor) and (not actor.has_method(&"is_alive") or bool(actor.call(&"is_alive")))


func _rank(zone: StringName) -> int:
	return [&"limb", &"armor", &"body", &"heart", &"head"].find(zone)


func _hit_world(s: Shot, hit: Dictionary) -> void:
	var at: Vector3 = hit["position"]
	var surface := _surface_of(hit, at)
	if _impacts < MAX_IMPACTS_PER_TICK:
		_impacts += 1
		var size := 0.55 if s.data.pellets > 1 else clampf(0.7 + s.data.damage / 300.0, 0.7, 1.7)
		if s.data.is_tranquilizer():
			size = 0.4
		Fx.spawn(StringName("hit_" + _effect_of(surface)), at, hit["normal"], size)
	if s.data.is_tranquilizer() and surface != &"water":
		_darts.stick(null, at, s.velocity.normalized())
	if not _sound_done:
		_sound_done = true
		Audio.play_3d(StringName("weapon.impact." + _effect_of(surface)), at)
		Events.noise_emitted.emit(at, IMPACT_NOISE * (0.3 if s.data.is_tranquilizer() else 1.0), s.source, &"impact")


func _surface_of(hit: Dictionary, at: Vector3) -> StringName:
	if hit.has("surface"):
		return hit["surface"]
	var c: Object = hit.get("collider")
	if c != null and c.has_meta(&"surface"):
		return StringName(str(c.get_meta(&"surface")))
	return WorldInfo.surface(at.x, at.z)


static func _effect_of(surface: StringName) -> String:
	match surface:
		&"rock", &"gravel":
			return "rock"
		&"wood":
			return "wood"
		&"water":
			return "water"
		&"leaves":
			return "leaves"
	return "dirt"
