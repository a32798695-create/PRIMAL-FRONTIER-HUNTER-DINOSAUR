## A few armed people on a long walk between camps, or a party that is after the player's dinosaur. Far from the player the group is
## only a point that moves along its route.
class_name PatrolGroup
extends RefCounted

enum State { MARCH, HALT, FIGHT, SEARCH, RETREAT }

const PACE := 1.3

var route: Array[Vector3] = []
var members: Array[Human] = []
var crew: Array[Dictionary] = []
var state: State = State.MARCH
var target: Node3D
## Where the group is, real or simulated.
var position: Vector3
## After the player instead of walking a route.
var hunting: bool = false
var last_seen: Vector3 = Vector3.INF
var lost: int = 0
## Seconds until a beaten or expired group is replaced by a new one.
var out: float = 0.0
var accuracy: float = 0.55
var bite: float = 0.03

## The animal a party follows, or the place it wants to reach.
var prey: Node3D
var place: Vector3 = Vector3.INF
## Seconds until a party gives up.
var patience: float = 0.0

var _leg: int = 0
var _step: int = 1
var _rest: float = 0.0
var _walked: float = 0.0


func _init(points: Array[Vector3], p_crew: Array[Dictionary]) -> void:
	route = points
	crew = p_crew
	if not route.is_empty():
		_leg = randi() % route.size()
		position = route[_leg]


## Party that follows an animal. It knows the trail, not the exact place.
func track(animal: Node3D, seconds: float) -> void:
	hunting = true
	prey = animal
	patience = seconds
	_pick_up_trail()


## Party that walks to a place and stays there.
func raid(at: Vector3, seconds: float) -> void:
	hunting = true
	place = at
	patience = seconds
	_pick_up_trail()


## On the way to a place, however far away the player is.
func on_raid() -> bool:
	return place != Vector3.INF and patience > 0.0 and state != State.RETREAT


func is_out() -> bool:
	return not members.is_empty()


func leader() -> Human:
	for m in members:
		if is_instance_valid(m) and not m.defeated:
			return m
	return null


func standing() -> int:
	var n := 0
	for m in members:
		if is_instance_valid(m) and not m.defeated:
			n += 1
	return n


## Movement of a group nobody sees.
func simulate(delta: float) -> void:
	if route.size() < 2:
		return
	_rest -= delta
	if _rest > 0.0:
		return
	var to := route[_leg] - position
	to.y = 0.0
	var step := PACE * delta
	if to.length() <= step:
		position = route[_leg]
		_next_leg()
	else:
		position = WorldInfo.ground(position + to.normalized() * step)


func think(delta: float) -> void:
	var boss := leader()
	if boss == null:
		return
	position = boss.global_position
	if hunting:
		patience -= delta
		if patience <= 0.0 and state != State.FIGHT:
			retreat()
	match state:
		State.MARCH:
			if hunting:
				_pick_up_trail()
			else:
				_march(boss, delta)
		State.HALT:
			_rest -= delta
			if _rest < 0.0:
				state = State.MARCH
		State.FIGHT:
			_fight()
		State.SEARCH:
			_rest -= delta
			if boss.global_position.distance_to(last_seen) < 6.0 or _rest < 0.0:
				state = State.HALT
				_rest = 3.5 if hunting else 8.0


func engage(t: Node3D) -> void:
	if state == State.RETREAT or standing() == 0:
		return
	if state == State.FIGHT and target == t:
		last_seen = t.global_position
		return
	state = State.FIGHT
	target = t
	last_seen = t.global_position
	for m in members:
		if is_instance_valid(m) and not m.defeated:
			(m.brain as PatrolBrain).engage(t)
	Events.npc_alarm.emit(position, 2)


func member_down() -> void:
	lost += 1
	if standing() > 0 and float(lost) >= float(crew.size()) * 0.6:
		retreat()


## A roar close by or too many losses.
func retreat() -> void:
	if state == State.RETREAT:
		return
	state = State.RETREAT
	for m in members:
		if is_instance_valid(m) and not m.defeated:
			(m.brain as PatrolBrain).run_away(target)


func goal_of(member: Human) -> Vector3:
	var boss := leader()
	if boss == null or member == boss:
		if state == State.SEARCH:
			return last_seen
		return route[_leg] if route.size() > 0 else position
	var i := members.find(member)
	if state == State.SEARCH and boss.global_position.distance_to(last_seen) < 26.0:
		# side by side for the last part
		return last_seen + boss.global_transform.basis.x * (3.2 * (1.0 if i % 2 == 0 else -1.0) * ceilf(i * 0.5))
	var back := boss.global_transform.basis.z
	var side := boss.global_transform.basis.x
	return boss.global_position + back * (1.7 * i) + side * (1.1 if i % 2 == 0 else -1.1)


## A party hurries while it is far away and sneaks for the last part.
func is_close() -> bool:
	return hunting and position.distance_to(last_seen) < 42.0


func pace() -> float:
	if not hunting:
		return 1.27
	return 1.1 if is_close() else 2.9


func _pick_up_trail() -> void:
	if place != Vector3.INF:
		last_seen = place + Vector3(randf_range(-3, 3), 0, randf_range(-3, 3))
	elif is_instance_valid(prey):
		var blur := clampf(position.distance_to(prey.global_position) * 0.22, 3.0, 28.0)
		last_seen = WorldInfo.ground(prey.global_position + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * blur)
	else:
		retreat()
		return
	state = State.SEARCH
	_rest = 18.0


func _march(boss: Human, delta: float) -> void:
	_walked += delta
	if route.is_empty():
		return
	if boss.global_position.distance_to(route[_leg]) < 2.5:
		_next_leg()
		if _walked > 25.0 and randf() < 0.45:
			_walked = 0.0
			_rest = randf_range(7.0, 15.0)
			state = State.HALT


func _next_leg() -> void:
	if route.size() < 2:
		return
	if _leg + _step < 0 or _leg + _step >= route.size():
		# a closed walk goes on, an open road is walked back
		if route[0].distance_to(route[-1]) < 60.0 and route.size() > 3:
			_leg = 0 if _step > 0 else route.size() - 1
			return
		_step = -_step
	_leg = clampi(_leg + _step, 0, route.size() - 1)


func _fight() -> void:
	var fighting := false
	for m in members:
		if is_instance_valid(m) and not m.defeated and not (m.brain as PatrolBrain).fight.over:
			fighting = true
	if fighting:
		if is_instance_valid(target):
			for m in members:
				if is_instance_valid(m) and not m.defeated and HumanFight.can_see(m, target):
					last_seen = target.global_position
					break
		return
	state = State.SEARCH
	_rest = 25.0
