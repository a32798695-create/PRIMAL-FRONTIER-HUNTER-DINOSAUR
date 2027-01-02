## What one animal knows about the player: a meter from 0 (nothing) to 1 (certain), fed by eyes, ears and nose.
class_name DinoSenses
extends RefCounted

const CURIOUS := 0.35
const ALARMED := 0.7

var awareness: float = 0.0
## The player is in view right now.
var sees: bool = false
var last_known: Vector3 = Vector3.INF
## Seconds since the last sign of the player.
var quiet: float = 999.0

var _body: Dinosaur
var _ray_wait: float = 0.0
var _clear: bool = true


func _init(body: Dinosaur) -> void:
	_body = body


func update(delta: float, player: Node3D, drowsy: bool) -> void:
	quiet += delta
	sees = false
	if player == null or not bool(player.call(&"is_alive")):
		awareness = maxf(awareness - 0.12 * delta, 0.0)
		return
	var gain := look(player, delta) * (0.25 if drowsy else 1.0)
	if gain > 0.0:
		sees = true
		quiet = 0.0
		last_known = player.global_position
	gain += _smell(player)
	if gain > 0.0:
		awareness = minf(awareness + gain * delta, 1.0)
	elif quiet > 3.0:
		awareness = maxf(awareness - 0.045 * delta, 0.0)


## Gain per second from seeing `target`; 0 when it is out of range, behind, or hidden.
func look(target: Node3D, delta: float = 0.2) -> float:
	var d := _body.data
	var eye := _body.global_position + Vector3.UP * _body.rig.height * _body.body_scale * 0.9
	var to := target.global_position + Vector3.UP * 1.2 - eye
	var dist := to.length()
	var range_m := sight_range() * (float(target.call(&"get_visibility_factor")) if target.has_method(&"get_visibility_factor") else 1.0)
	if _body.status.has(&"blind"):
		range_m = 4.0
	if dist > range_m:
		return 0.0
	var off := rad_to_deg(Vector2(-_body.global_basis.z.x, -_body.global_basis.z.z).angle_to(Vector2(to.x, to.z)))
	var half := d.sight_fov_deg * 0.5
	var wide := 1.0 if absf(off) < half else (0.3 if absf(off) < half + 28.0 else 0.0)
	if dist < 5.0 + _body.get_body_radius():
		wide = maxf(wide, 0.5)
	if wide == 0.0:
		return 0.0
	_ray_wait -= delta
	if _ray_wait <= 0.0:
		_ray_wait = 0.3
		_clear = _line_of_sight(eye, target.global_position + Vector3.UP * 1.3)
	if not _clear:
		return 0.0
	return wide * (0.10 + 1.15 * pow(1.0 - dist / range_m, 1.25))


func sight_range() -> float:
	var d := _body.data
	var night := Climate.night_factor()
	var dark := 0.95 if d.activity == &"night" else (0.72 if d.activity == &"any" else 0.52)
	return d.sight_range * lerpf(1.0, dark, night) * (1.0 - 0.3 * Climate.rain) * (1.0 - 0.5 * Climate.fog)


func _line_of_sight(from: Vector3, to: Vector3) -> bool:
	for i: int in 5:
		var p := from.lerp(to, 0.15 + 0.16 * i)
		if WorldInfo.height(p.x, p.z) > p.y:
			return false
	if from.distance_squared_to(to) > 130.0 * 130.0:
		return true
	var space := _body.get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(from, to, 1)
	return space == null or space.intersect_ray(q).is_empty()


func _smell(player: Node3D) -> float:
	var to := Vector2(_body.global_position.x - player.global_position.x, _body.global_position.z - player.global_position.z)
	var dist := to.length()
	var reach := _body.data.smell_range * (0.5 + Climate.wind_strength) * (1.0 - 0.5 * Climate.rain)
	if dist > reach or dist < 0.1 or awareness > 0.55 or (to / dist).dot(Climate.wind_dir.normalized()) < 0.55:
		return 0.0
	if quiet > 2.0:
		last_known = player.global_position
	quiet = minf(quiet, 1.0)
	return 0.09 * (1.2 - dist / reach)


## Returns how clearly the noise was heard, 0..1.
func hear(position: Vector3, radius: float, by_player: bool, kind: StringName, drowsy: bool) -> float:
	var reach := radius * _body.data.hearing * (1.0 - 0.4 * Climate.rain) * (0.6 if drowsy else 1.0)
	var dist := position.distance_to(_body.global_position)
	if dist > reach or reach <= 0.0:
		return 0.0
	var clear := 1.0 - dist / reach
	if by_player or kind == &"gunshot":
		quiet = 0.0
		last_known = position
		match kind:
			&"gunshot":
				awareness = maxf(awareness, 0.72 + 0.28 * clear)
			&"bush":
				awareness = minf(awareness + 0.10 + 0.25 * clear, 1.0)
			_:
				awareness = minf(awareness + 0.06 + 0.22 * clear, 1.0)
	return clear
