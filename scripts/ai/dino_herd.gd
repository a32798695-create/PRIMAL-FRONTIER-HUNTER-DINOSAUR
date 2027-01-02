## A group of animals that lives somewhere. It exists as a light record wherever it is on the map; only near the player its animals
## become real. The record remembers who they are, how they feel and what they are doing.
class_name DinoHerd
extends RefCounted

var id: int = 0
var data: DinosaurData
var home: Vector3 = Vector3.ZERO
var home_radius: float = 90.0
## Where the herd is now and where it is going.
var anchor: Vector3 = Vector3.ZERO
var goal: Vector3 = Vector3.ZERO
## graze, roam, drink, rest, hunt, march
var activity: StringName = &"graze"
var left: float = 0.0
## {variant, size, health, sedated}
var slots: Array[Dictionary] = []
var members: Array[Dinosaur] = []
var alarm: float = 0.0
var alarm_position: Vector3 = Vector3.INF
var alarm_source: Node3D
var hunger: float = 0.3
## Set by missions: stay near the home and do not leave it.
var fixed: bool = false
## Set by missions: these animals never run away, whatever their wounds are.
var brave: bool = false
## Seconds the group still exists (called allies), or INF.
var lifetime: float = INF
## Animal the group follows and protects (pack of the player).
var ally_of: Dinosaur
var quarry: Node3D
## Pause until somebody of the herd may cry again: one voice at a time.
var voice_rest: float = 0.0

var _spin: float = 0.0
var _thirst: float = 0.2


func _init(p_data: DinosaurData = null, p_home: Vector3 = Vector3.ZERO) -> void:
	data = p_data
	home = p_home
	anchor = p_home
	goal = p_home
	_spin = randf() * TAU
	hunger = randf_range(0.1, 0.8)
	_thirst = randf_range(0.0, 0.8)


func is_real() -> bool:
	return not members.is_empty()


func leader() -> Dinosaur:
	for m: Dinosaur in members:
		if is_instance_valid(m) and m.is_active():
			return m
	return null


func alive() -> int:
	return slots.size()


func awake_members() -> Array[Dinosaur]:
	var out: Array[Dinosaur] = []
	for m: Dinosaur in members:
		if is_instance_valid(m) and m.is_active():
			out.append(m)
	return out


func is_night_rest() -> bool:
	var night := Climate.is_night()
	return (data.activity == &"day" and night) or (data.activity == &"night" and not night)


## Twice a second for every herd of the map.
func tick(delta: float) -> void:
	alarm = maxf(alarm - delta * 0.05, 0.0)
	hunger = minf(hunger + delta / 900.0, 1.0)
	_thirst = minf(_thirst + delta / 600.0, 1.0)
	lifetime -= delta
	left -= delta
	voice_rest -= delta
	var l := leader()
	if l != null:
		anchor = l.global_position if activity != &"graze" and activity != &"rest" else anchor.lerp(l.global_position, 0.1)
	elif activity != &"rest":
		_drift(delta)
	if is_instance_valid(ally_of):
		home = ally_of.global_position
		return
	if left <= 0.0:
		_next_activity()


## A herd nobody sees walks in a straight line over the map.
func _drift(delta: float) -> void:
	var to := goal - anchor
	to.y = 0.0
	if to.length() < 4.0:
		return
	var p := anchor + to.normalized() * minf(data.walk_speed * 0.8 * delta, to.length())
	anchor = Vector3(p.x, WorldInfo.height(p.x, p.z), p.z)


func _next_activity() -> void:
	if is_night_rest():
		_set_activity(&"rest", randf_range(90.0, 180.0), anchor)
		return
	if activity == &"drink":
		_thirst = 0.0
	if activity == &"graze":
		hunger = maxf(hunger - 0.35, 0.0)
	if _thirst > 0.75:
		var poi := WorldInfo.nearest_poi(&"drink", anchor)
		if not poi.is_empty() and (poi["position"] as Vector3).distance_to(home) < home_radius * 3.0 + 120.0:
			_set_activity(&"drink", randf_range(45.0, 90.0) + anchor.distance_to(poi["position"]) / data.walk_speed, poi["position"])
			return
	if data.is_predator():
		if hunger > 0.55 and not fixed:
			_set_activity(&"hunt", randf_range(80.0, 150.0), _spot(home_radius * 1.3))
		elif randf() < 0.45:
			_set_activity(&"rest", randf_range(50.0, 120.0), anchor)
		else:
			_set_activity(&"roam", randf_range(50.0, 110.0), _spot(home_radius))
		return
	var roll := randf()
	if roll < 0.55:
		_set_activity(&"graze", randf_range(60.0, 140.0), anchor)
	elif roll < 0.88:
		_set_activity(&"roam", randf_range(40.0, 90.0), _spot(home_radius))
	else:
		_set_activity(&"rest", randf_range(50.0, 110.0), anchor)


func _set_activity(what: StringName, seconds: float, where: Vector3) -> void:
	activity = what
	left = seconds
	goal = where if where.is_finite() else home


## Sends the group to a place at a trot; it lives there afterwards.
func march(to: Vector3) -> void:
	_set_activity(&"march", 30.0 + anchor.distance_to(to) / maxf(data.walk_speed, 0.5), to)


func _spot(radius: float) -> Vector3:
	return WorldInfo.random_point({"near": home, "max_dist": radius * (0.3 if fixed else 1.0), "radius": data.body_radius, "tries": 10})


## Personal place of an animal inside the herd; changes slowly so that grazing animals wander past each other.
func place(slot: int, tight: bool = false) -> Vector3:
	var room := data.body_radius * (3.0 if tight else 5.5) + 1.2
	var a := _spin + slot * 2.39996 + (0.0 if tight else Time.get_ticks_msec() * 0.000012 * (1 + slot % 3))
	var d := room * sqrt(float(slot) + 0.35)
	var p := anchor + Vector3(cos(a) * d, 0.0, sin(a) * d)
	return Vector3(p.x, WorldInfo.height(p.x, p.z), p.z)


## One animal is frightened; the others learn it a moment later.
func raise_alarm(level: float, position: Vector3, source: Node3D) -> void:
	if level > alarm or alarm_position == Vector3.INF:
		alarm_position = position
		alarm_source = source
	alarm = maxf(alarm, level)


func calm_down() -> void:
	alarm = 0.0
	alarm_position = Vector3.INF
	alarm_source = null
	quarry = null
