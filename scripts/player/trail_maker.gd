## Lays the trails of animals that walked by before the player came. They start near the player and lead to a herd that really exists.
##
## Work is spread over frames: a trail of a hundred steps grows with a few steps per frame, out of sight.
class_name TrailMaker
extends Node3D

const WANTED := 3
const CHECK_INTERVAL := 3.0
const START_NEAR := 26.0
const START_FAR := 85.0
const FORGET := 190.0
const LENGTH := 170.0
const STEPS_PER_FRAME := 5
const MAX_CLUES := 10


class Walk:
	var species: DinosaurData
	var at: Vector3
	var goal: Vector3
	var heading: float
	var trail: int
	var left: float = LENGTH
	var age: float = 0.0
	var side: float = 1.0
	var bend: float = 0.0
	var first: bool = true


@export var clue_scene: PackedScene

var _system: TrackSystem
var _walks: Array[Walk] = []
## Start points of finished trails.
var _done: Array[Vector3] = []
var _clues: Array[TrackClue] = []
var _wait: float = 2.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_system = get_parent() as TrackSystem
	_rng.randomize()


func _process(delta: float) -> void:
	if not Game.has_player() or not WorldInfo.has_world():
		return
	for i in STEPS_PER_FRAME:
		if _walks.is_empty():
			break
		if not _step(_walks[0]):
			_walks.pop_front()
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = CHECK_INTERVAL
	var from := Game.player_position()
	_done = _done.filter(func(p: Vector3) -> bool: return p.distance_to(from) < FORGET)
	_recycle_clues(from)
	if _walks.is_empty() and _done.size() < WANTED:
		_begin(from)


## Trails for a tracking mission come first, then whatever lives here.
func _begin(from: Vector3) -> void:
	var species: StringName = &""
	var center := from
	for m in Missions.list_active(Game.MODE_HUNTER):
		if m.type() == &"track" and m.location != Vector3.INF and m.location.distance_to(from) < 240.0 and Db.dinosaur(m.target()) != null:
			species = m.target()
			center = m.location if m.location.distance_to(from) > START_FAR else from
	if species == &"":
		species = _resident(from)
	if species == &"":
		return
	var d := Db.dinosaur(species)
	var start := WorldInfo.random_point({"near": center, "min_dist": START_NEAR, "max_dist": START_FAR, "radius": d.body_radius}, _rng)
	if start == Vector3.INF:
		return
	_done.append(start)
	var goal := _whereabouts(species, start)
	var herd := clampi(_rng.randi_range(d.group_min, d.group_max), 1, 3)
	var age := _rng.randf_range(20.0, 160.0)
	for i in herd:
		var w := Walk.new()
		w.species = d
		w.trail = _system.new_trail()
		w.goal = goal
		w.heading = atan2(-(goal.x - start.x), -(goal.z - start.z))
		var beside := Vector3(cos(w.heading), 0, -sin(w.heading)) * (i - (herd - 1) * 0.5) * (d.body_radius * 2.0 + _rng.randf_range(1.0, 2.6))
		w.at = start + beside
		w.left = LENGTH * _rng.randf_range(0.75, 1.0)
		# the further back on the trail, the longer ago
		w.age = age + w.left / maxf(d.walk_speed, 0.6) + _rng.randf_range(0.0, 15.0)
		_walks.append(w)


func _resident(at: Vector3) -> StringName:
	var t := WorldInfo.territory(at.x, at.z)
	var total := 0.0
	var options: Array[DinosaurData] = []
	for d: DinosaurData in Db.dinosaurs:
		if t in d.habitats:
			options.append(d)
			total += d.abundance
	var roll := _rng.randf() * total
	for d in options:
		roll -= d.abundance
		if roll <= 0.0:
			return d.id
	return &""


func _whereabouts(species: StringName, from: Vector3) -> Vector3:
	if Game.population != null and Game.population.has_method(&"nearest"):
		var found: Dictionary = Game.population.call(&"nearest", species, from)
		var at: Vector3 = found.get("position", Vector3.INF)
		if at != Vector3.INF and at.distance_to(from) < 900.0:
			return at
	var a := _rng.randf() * TAU
	return from + Vector3(cos(a), 0, sin(a)) * 400.0


## One footfall. Returns false when the trail is finished.
func _step(w: Walk) -> bool:
	var d := w.species
	# legs are about a quarter of the body length apart; a slow walk puts the feet closer
	var stride := clampf(d.length_m * 0.125, 0.42, 1.7)
	w.bend = clampf(w.bend + _rng.randf_range(-0.10, 0.10), -0.35, 0.35)
	var want := atan2(-(w.goal.x - w.at.x), -(w.goal.z - w.at.z)) + w.bend
	w.heading += clampf(wrapf(want - w.heading, -PI, PI), -0.16, 0.16)
	var ahead := Vector3(-sin(w.heading), 0, -cos(w.heading))
	var next := w.at + ahead * stride
	var turn := 0
	while not WorldInfo.is_walkable(next.x, next.z, d.body_radius * 0.6, 36.0, 0.4) and turn < 7:
		turn += 1
		w.heading += 0.35 * (1 if turn % 2 == 0 else -1) * turn
		next = w.at + Vector3(-sin(w.heading), 0, -cos(w.heading)) * stride
	if turn >= 7:
		return false
	w.at = next
	w.left -= stride
	w.age -= stride / maxf(d.walk_speed, 0.6)
	w.side = -w.side
	var out := Vector3(cos(w.heading), 0, -sin(w.heading)) * w.side * maxf(d.footprint_size * 0.55, d.body_radius * 0.34)
	_system.add_print(next + out, w.heading + _rng.randf_range(-0.09, 0.09), d.id, d.footprint_size * _rng.randf_range(0.95, 1.05), w.trail, w.age)
	if w.first:
		w.first = false
	elif _rng.randf() < 0.011 * stride:
		_leave_clue(w)
	return w.left > 0.0 and w.at.distance_to(w.goal) > 25.0


func _leave_clue(w: Walk) -> void:
	if clue_scene == null or _clues.size() >= MAX_CLUES:
		return
	var kinds: Array[StringName] = [&"dung", &"rest"]
	if w.species.mass_kg > 1500.0:
		kinds.append(&"sapling")
	var kind: StringName = kinds[_rng.randi_range(0, kinds.size() - 1)]
	var beside := Vector3(cos(w.heading), 0, -sin(w.heading)) * w.species.body_radius * (1.6 if _rng.randf() < 0.5 else -1.6)
	var at := WorldInfo.ground(w.at + beside)
	if kind == &"rest":
		_system.add_print(at, w.heading + _rng.randf_range(-1.0, 1.0), w.species.id, w.species.length_m * 0.42, w.trail, w.age, false, TrackSystem.PER_TRAIL, TrackSystem.CELL_REST)
	var clue := clue_scene.instantiate() as TrackClue
	add_child(clue)
	clue.place(kind, w.species, at, w.heading, _system.clock - w.age, w.trail, _system)
	_clues.append(clue)


func _recycle_clues(from: Vector3) -> void:
	for c in _clues.duplicate():
		if not is_instance_valid(c):
			_clues.erase(c)
		elif c.global_position.distance_to(from) > FORGET:
			_clues.erase(c)
			c.queue_free()
