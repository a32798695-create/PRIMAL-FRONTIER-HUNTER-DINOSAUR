## Gives active missions a place in the world: picks it, marks it on the map, makes sure that the animals are really there, notices the arrival.
class_name MissionPlaces
extends Node

const INTERVAL := 0.5
const SEARCH_RADIUS := 130.0
## Targets are placed when the player is this close, but never in plain sight.
const SPAWN_NEAR := 260.0
const SPAWN_FAR := 90.0
const COLOR := Color("e0a24a")
const ANIMAL_TYPES: Array[StringName] = [&"hunt", &"tranquilize", &"track", &"spot", &"prey", &"duel"]
const PLACE_TYPES: Array[StringName] = [&"visit", &"reach", &"inspect_nest"]

var source: Callable
var tracker: MissionTracker

var _wait: float = 0.0
var _marked: Array[StringName] = []
var _rng := RandomNumberGenerator.new()


func _process(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0 or not Game.has_player() or not WorldInfo.has_world():
		return
	_wait = INTERVAL
	update()


func update() -> void:
	var wanted: Array[StringName] = []
	for m: MissionInstance in source.call():
		if m.location == Vector3.INF:
			choose(m, Game.player_position())
		if m.location == Vector3.INF:
			continue
		_ensure_targets(m)
		var id := StringName("mission_%d" % m.uid)
		wanted.append(id)
		if Game.markers.get(id, {}).get("position", Vector3.INF) != m.location:
			Game.set_marker(id, {"position": m.location, "radius": m.location_radius, "icon": &"objective", "label": m.data.title, "color": COLOR, "kind": &"mission"})
		if _flat(Game.player_position()).distance_to(_flat(m.location)) <= maxf(m.location_radius, 14.0):
			tracker.arrived(m)
	for id in _marked:
		if id not in wanted:
			Game.clear_marker(id)
	_marked = wanted


## Called when a stage ends or a visited place was counted, so that the next one is looked up.
func forget(m: MissionInstance) -> void:
	m.location = Vector3.INF
	m.extra.erase("poi")
	m.extra.erase("spawned")


func choose(m: MissionInstance, from: Vector3) -> void:
	_rng.seed = hash(str(m.data.id) + str(m.uid) + str(m.stage()) + str(m.progress))
	if m.type() in PLACE_TYPES:
		_choose_place(m, from)
	elif m.type() in ANIMAL_TYPES:
		_choose_hunting_ground(m, from)
	elif m.territory() != &"":
		_center_of_territory(m, m.territory())


func _choose_place(m: MissionInstance, from: Vector3) -> void:
	var kind: StringName = &"nest" if m.type() == &"inspect_nest" else m.target()
	var best: Dictionary = {}
	var best_score := INF
	for p: Dictionary in WorldInfo.pois():
		if (p["kind"] != kind and p["id"] != kind) or str(p["id"]) in m.extra["seen"]:
			continue
		if m.territory() != &"" and p["territory"] != m.territory():
			continue
		# near, but not the one the player already stands on; unknown places first
		var score := from.distance_to(p["position"]) + (600.0 if p["id"] in Profile.discovered_pois else 0.0)
		if score < best_score:
			best_score = score
			best = p
	if not best.is_empty():
		m.location = best["position"]
		m.location_radius = maxf(float(best.get("radius", 0.0)) * 0.6, 12.0)
		m.extra["poi"] = str(best["id"])
	elif Db.territory(kind) != null:
		_center_of_territory(m, kind)
	else:
		var p := WorldInfo.random_point({"territory": m.territory(), "near": from, "min_dist": 180.0, "max_dist": 700.0} if m.territory() == &"" else {"territory": m.territory()}, _rng)
		if p != Vector3.INF:
			m.location = p
			m.location_radius = 20.0


func _center_of_territory(m: MissionInstance, id: StringName) -> void:
	var t := Db.territory(id)
	if t == null:
		return
	m.location = WorldInfo.ground(Vector3(t.center.x, 0.0, t.center.y))
	m.location_radius = t.radius * 0.45


func _choose_hunting_ground(m: MissionInstance, from: Vector3) -> void:
	var species := _species_for(m)
	if species == &"":
		if m.territory() != &"":
			_center_of_territory(m, m.territory())
		return
	var d := Db.dinosaur(species)
	var found: Dictionary = {}
	if Game.population != null and Game.population.has_method(&"nearest") and not _wants_alpha(m):
		found = Game.population.call(&"nearest", species, from)
	var at: Vector3 = found.get("position", Vector3.INF)
	if at != Vector3.INF and (m.territory() == &"" or WorldInfo.territory(at.x, at.z) == m.territory()) and from.distance_to(at) < 900.0:
		# the circle tells where to search, not where the animal stands
		var off := Vector3(_rng.randf_range(-0.5, 0.5), 0.0, _rng.randf_range(-0.5, 0.5)) * SEARCH_RADIUS
		m.location = WorldInfo.ground(at + off)
	else:
		var homes: Array[StringName] = d.habitats.duplicate()
		if m.territory() != &"":
			homes.assign([m.territory()])
		var best := INF
		for h in homes:
			var p := WorldInfo.random_point({"territory": h, "near": from, "min_dist": 200.0, "max_dist": 1400.0, "radius": d.body_radius}, _rng)
			if p != Vector3.INF and from.distance_to(p) < best:
				best = from.distance_to(p)
				m.location = p
	m.location_radius = SEARCH_RADIUS


## Species of this step; for a size class the most fitting one of the territory.
func _species_for(m: MissionInstance) -> StringName:
	if Db.dinosaur(m.target()) != null:
		return m.target()
	if m.target() == &"" and m.territory() == &"":
		return &""
	var options: Array[StringName] = []
	for d: DinosaurData in Db.dinosaurs:
		if MissionTracker.fits_species(m, d.id) and (m.territory() == &"" or m.territory() in d.habitats):
			options.append(d.id)
	return options[_rng.randi_range(0, options.size() - 1)] if not options.is_empty() else &""


## The promise of the contract: when the hunter arrives there is something to find.
func _ensure_targets(m: MissionInstance) -> void:
	if m.type() not in ANIMAL_TYPES or bool(m.extra.get("spawned", false)) or Game.population == null or not Game.population.has_method(&"spawn_group"):
		return
	var away := Game.player_position().distance_to(m.location)
	if away > SPAWN_NEAR or away < SPAWN_FAR:
		return
	var species := _species_for(m)
	if species == &"":
		return
	m.extra["spawned"] = true
	var near: Dictionary = Game.population.call(&"nearest", species, m.location)
	if not _wants_alpha(m) and near.get("position", Vector3.INF) != Vector3.INF and m.location.distance_to(near["position"]) < SEARCH_RADIUS * 1.3:
		return
	var d := Db.dinosaur(species)
	var options := {"mission": m.uid}
	if _wants_alpha(m):
		options["variant"] = &"alpha"
	Game.population.call(&"spawn_group", species, m.location, 1 if _wants_alpha(m) else maxi(d.group_min, mini(m.goal - m.progress, d.group_max)), options)


static func _wants_alpha(m: MissionInstance) -> bool:
	return m.type() == &"duel" or str(m.condition("variant", "")) == "alpha"


static func _flat(v: Vector3) -> Vector2:
	return Vector2(v.x, v.z)
