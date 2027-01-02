## Flying venom of the dilophosaurus: an arc of droplets that blinds and slows whoever it meets.
class_name DinoVenom
extends Node3D

const SPEED := 21.0

var _from: Vector3
var _to: Vector3
var _time: float = 0.0
var _total: float = 1.0
var _owner: Dinosaur
var _damage: float = 0.0
var _seconds: float = 4.0
var _trail: float = 0.0


func launch(source: Dinosaur, from: Vector3, to: Vector3, damage: float, seconds: float) -> void:
	_owner = source
	_from = from
	_to = to
	_damage = damage
	_seconds = seconds
	_total = maxf(from.distance_to(to) / SPEED, 0.12)
	global_position = from


func _process(delta: float) -> void:
	_time += delta
	var t := _time / _total
	var p := _from.lerp(_to, t)
	p.y += sin(minf(t, 1.0) * PI) * _from.distance_to(_to) * 0.05 - maxf(t - 1.0, 0.0) * 6.0
	var dir := (p - global_position).normalized() if p.distance_squared_to(global_position) > 0.0001 else Vector3.FORWARD
	global_position = p
	_trail -= delta
	if _trail <= 0.0:
		_trail = 0.035
		Fx.spawn(&"dino_venom", p, dir, 0.6)
	if is_instance_valid(_owner):
		for h: Dictionary in DinoMelee.sweep(get_tree(), _owner, p, p, 0.35):
			var a := h["actor"] as Node3D
			if p.y > a.global_position.y + (2.0 if not a is Dinosaur else (a as Dinosaur).rig.height):
				continue
			DinoMelee.hit(_owner, a, _damage, DamageInfo.Kind.BITE, p, 1.0, 0.6)
			DinoMelee.afflict(a, &"blind", _seconds, 1.0, _owner)
			DinoMelee.afflict(a, &"slow", _seconds, 0.45, _owner)
			_burst(dir)
			return
	if _time > 2.0 or p.y < WorldInfo.height(p.x, p.z) + 0.05:
		_burst(Vector3.UP)


func _burst(dir: Vector3) -> void:
	Fx.spawn(&"dino_venom", global_position, dir, 1.6)
	queue_free()
