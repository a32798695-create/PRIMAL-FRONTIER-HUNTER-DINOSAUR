## Rifle fighting of one armed person against a dinosaur: take a position, aim visibly, shoot, reload, back off.
## The pause while aiming is the player's chance to move on; nobody hits a running target reliably.
class_name HumanFight
extends RefCounted

enum Step { TAKE_POSITION, AIM, SHOOT, RELOAD, RETREAT }

const LOSE_AFTER := 9.0
const LOSE_DISTANCE := 95.0
const WORLD_MASK := 1

var me: Human
var target: Node3D
## Chance to hit a standing target at close range.
var accuracy: float = 0.6
## Share of the target's full health taken by one hit.
var bite: float = 0.03
var magazine: int = 5
## Distance this person likes to shoot from.
var comfort: float = 30.0
var over: bool = true

var _step: Step = Step.TAKE_POSITION
var _time: float = 0.0
var _rounds: int = 5
var _unseen: float = 0.0
var _clear: bool = false
var _look_wait: float = 0.0


func _init(owner: Human) -> void:
	me = owner
	comfort = randf_range(22.0, 38.0)


func engage(t: Node3D) -> void:
	if target == t and not over:
		return
	target = t
	over = false
	_unseen = 0.0
	_rounds = magazine
	_enter(Step.AIM if randf() < 0.5 else Step.TAKE_POSITION)


func finish() -> void:
	if over:
		return
	over = true
	target = null
	me.look.aim_pitch = 0.0
	me.look.attention = 0.0
	me.animator.release()


func think(delta: float) -> void:
	if over:
		return
	if not is_instance_valid(target) or (target.has_method(&"is_alive") and not target.call(&"is_alive")):
		finish()
		return
	_time += delta
	var away := me.global_position.distance_to(target.global_position)
	_look_wait -= delta
	if _look_wait <= 0.0:
		_look_wait = 0.4
		_clear = can_see(me, target)
	_unseen = 0.0 if _clear and away < LOSE_DISTANCE else _unseen + delta
	if _unseen > LOSE_AFTER:
		finish()
		return
	me.look.target = centre_of(target)
	me.look.attention = 0.0 if _step in [Step.AIM, Step.SHOOT] else 1.0
	if away < 8.0 + _radius() and _step != Step.RETREAT and _step != Step.SHOOT:
		_enter(Step.RETREAT)
		return
	match _step:
		Step.TAKE_POSITION:
			if not me.is_moving() or _time > 6.0:
				_enter(Step.AIM if _clear else Step.TAKE_POSITION)
		Step.AIM:
			me.face_point(target.global_position)
			_point_rifle()
			if not _clear and _time > 1.2:
				_enter(Step.TAKE_POSITION)
			elif _time > 1.35 + away * 0.012 and me.yaw_error() < 0.12:
				_enter(Step.SHOOT)
		Step.RETREAT:
			if not me.is_moving() or _time > 5.0:
				_enter(Step.AIM)


func on_clip_finished(clip: StringName) -> void:
	if over:
		return
	if not is_instance_valid(target):
		finish()
		return
	if clip == &"rifle_fire":
		if _rounds <= 0:
			_enter(Step.RELOAD)
		else:
			_enter(Step.TAKE_POSITION if randf() < 0.35 else Step.AIM)
	elif clip == &"rifle_reload":
		_rounds = magazine
		_enter(Step.AIM)


func _enter(step: Step) -> void:
	_step = step
	_time = 0.0
	match step:
		Step.TAKE_POSITION:
			_lower_rifle()
			me.go(_position_near_target(), Human.RUN if me.global_position.distance_to(target.global_position) > comfort * 1.6 else 2.6, 0.8)
		Step.AIM:
			me.stop()
			me.animator.hold(&"rifle_aim", 0.3, false)
			me.face_point(target.global_position)
		Step.SHOOT:
			me.animator.act(&"rifle_fire", 0.03)
			_shoot()
		Step.RELOAD:
			_lower_rifle()
			me.animator.act(&"rifle_reload")
		Step.RETREAT:
			_lower_rifle()
			var out := me.global_position - target.global_position
			out.y = 0.0
			out = out.normalized().rotated(Vector3.UP, randf_range(-0.7, 0.7))
			me.go(_walkable(me.global_position + out * randf_range(14.0, 22.0)), Human.RUN * 1.12, 1.0)
			Audio.play_3d(&"npc.shout", me.eye_position())


func _lower_rifle() -> void:
	me.look.aim_pitch = 0.0
	me.animator.release()


func _point_rifle() -> void:
	var d := centre_of(target) - me.eye_position()
	me.look.aim_pitch = clampf(atan2(d.y, Vector2(d.x, d.z).length()), -0.6, 0.6)


func _position_near_target() -> Vector3:
	var out := me.global_position - target.global_position
	out.y = 0.0
	out = out.normalized().rotated(Vector3.UP, randf_range(-0.55, 0.55))
	return _walkable(target.global_position + out * (comfort + _radius()) * randf_range(0.85, 1.15))


func _walkable(p: Vector3) -> Vector3:
	for i in 6:
		if WorldInfo.is_walkable(p.x, p.z, 0.5):
			break
		p += Vector3(randf_range(-5, 5), 0, randf_range(-5, 5))
	return WorldInfo.ground(p)


func _radius() -> float:
	return float(target.call(&"get_body_radius")) if target.has_method(&"get_body_radius") else 1.0


func _shoot() -> void:
	_rounds -= 1
	var from := me.gun.muzzle.global_position if me.gun != null else me.eye_position()
	var to := centre_of(target)
	var away := from.distance_to(to)
	var moving: float = (target.get(&"velocity") as Vector3).length() if target.get(&"velocity") is Vector3 else 0.0
	var chance := accuracy * clampf(1.2 - away / 85.0, 0.2, 1.0) * clampf(1.1 - moving / 20.0, 0.35, 1.0)
	var hits := _clear and randf() < chance
	if not hits:
		to += Vector3(randf_range(-1, 1), randf_range(-0.6, 0.8), randf_range(-1, 1)).normalized() * (_radius() + randf_range(0.5, 2.5))
	var dir := (to - from).normalized()
	Fx.spawn(&"muzzle_rifle", from, dir)
	Audio.play_3d(&"npc.shot", from)
	Events.noise_emitted.emit(from, 170.0, me, &"gunshot")
	if hits:
		var info := DamageInfo.make(maxf(_full_health() * bite, 4.0), DamageInfo.Kind.BULLET, me, to, dir)
		info.distance = away
		target.call(&"apply_damage", info)
		Fx.spawn(&"hit_hide", to, -dir)
		return
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * 140.0, WORLD_MASK)
	var hit := me.get_world_3d().direct_space_state.intersect_ray(q)
	if not hit.is_empty():
		Fx.spawn(&"hit_dirt", hit["position"], hit["normal"])


func _full_health() -> float:
	for key: StringName in [&"max_health", &"health_max"]:
		var v: Variant = target.get(key)
		if v is float or v is int:
			return float(v)
	var data: Variant = target.get(&"data")
	return (data as DinosaurData).max_health if data is DinosaurData else 400.0


## Middle of the visible body.
static func centre_of(t: Node3D) -> Vector3:
	if t.has_method(&"get_aabb_size"):
		return t.global_position + Vector3.UP * (t.call(&"get_aabb_size") as Vector3).y * 0.55
	return t.global_position + Vector3.UP * (1.2 if not t.has_method(&"get_body_radius") else maxf(0.8, float(t.call(&"get_body_radius")) * 1.1))


static func can_see(who: Human, what: Node3D) -> bool:
	var q := PhysicsRayQueryParameters3D.create(who.eye_position(), centre_of(what), WORLD_MASK)
	var hit := who.get_world_3d().direct_space_state.intersect_ray(q)
	return hit.is_empty() or (hit["position"] as Vector3).distance_to(centre_of(what)) < 2.5
