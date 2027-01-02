## Listens to the game and decides what counts for which active mission. Knows nothing about offers, rewards or places.
class_name MissionTracker
extends Node

## `amount` new steps were made in this mission.
signal advanced(mission: MissionInstance, amount: int)

## Seconds after an injury in which "unharmed" conditions are not met.
const HURT_MEMORY := 90.0
const ROAR_SPACING := 60.0

## Set by Missions: active missions of the running mode.
var source: Callable

var _hurt_left: float = 0.0
var _last_roar := Vector3.INF


func _ready() -> void:
	Events.trophy_claimed.connect(_on_trophy)
	Events.track_inspected.connect(_on_track)
	Events.dinosaur_spotted.connect(_on_spotted)
	Events.nest_inspected.connect(_on_nest)
	Events.poi_discovered.connect(_on_place)
	Events.dinosaur_downed.connect(_on_downed)
	Events.npc_defeated.connect(_on_npc_defeated)
	Events.dino_activity_done.connect(_on_activity)
	Events.noise_emitted.connect(_on_noise)
	Events.player_damaged.connect(func(_a: float, _d: Vector3) -> void: _hurt_left = HURT_MEMORY)


func _process(delta: float) -> void:
	_hurt_left = maxf(_hurt_left - delta, 0.0)


func _missions(types: Array[StringName]) -> Array[MissionInstance]:
	var out: Array[MissionInstance] = []
	for m: MissionInstance in source.call():
		if m.type() in types:
			out.append(m)
	return out


# --- hunter ---------------------------------------------------------------------------------------

func _on_trophy(species: StringName, summary: Dictionary) -> void:
	var asleep := bool(summary.get("tranquilized", false))
	for m in _missions([&"hunt", &"tranquilize"]):
		if (m.type() == &"tranquilize") == asleep and fits_species(m, species) and _fits_territory(m, Game.player_position()) and fits_hunt(m, summary, _hurt_left > 0.0):
			advanced.emit(m, 1)


func _on_track(species: StringName, at: Vector3) -> void:
	for m in _missions([&"track"]):
		if fits_species(m, species) and _fits_territory(m, at) and m.count_once("%d_%d" % [roundi(at.x / 6.0), roundi(at.z / 6.0)]):
			advanced.emit(m, 1)


func _on_spotted(species: StringName, dinosaur: Node3D) -> void:
	for m in _missions([&"spot"]):
		if fits_species(m, species) and _fits_territory(m, dinosaur.global_position) and _fits_time(m) and m.count_once(dinosaur.get_instance_id()):
			advanced.emit(m, 1)


func _on_nest(poi: StringName) -> void:
	for m in _missions([&"inspect_nest"]):
		if m.count_once(poi):
			advanced.emit(m, 1)


## Discoveries count even when the place is not the one the marker points at.
func _on_place(poi: StringName, kind: StringName) -> void:
	for m in _missions([&"visit"]):
		if m.target() in [kind, poi] and m.count_once(poi):
			advanced.emit(m, 1)


## Called by MissionPlaces when the player stands inside the mission's area.
func arrived(m: MissionInstance) -> void:
	if m.type() in [&"visit", &"reach"] and _fits_time(m) and m.count_once(m.extra.get("poi", str(m.location))):
		advanced.emit(m, 1)


# --- dinosaur mode --------------------------------------------------------------------------------

func _on_downed(dinosaur: Node3D, info: DamageInfo) -> void:
	if Game.mode != Game.MODE_DINOSAUR or info == null or not info.is_from_player():
		return
	var d := dinosaur.get(&"data") as DinosaurData
	if d == null:
		return
	var alpha := str(dinosaur.get(&"variant")) == "alpha"
	for m in _missions([&"prey", &"duel"]):
		if fits_species(m, d.id) and _fits_time(m) and (m.type() == &"prey" or alpha):
			advanced.emit(m, 1)


func _on_npc_defeated(npc: Node3D, by: Node) -> void:
	if not is_instance_valid(by) or not by.is_in_group(&"player"):
		return
	for m in _missions([&"repel_hunters"]):
		if m.count_once(npc.get_instance_id()):
			advanced.emit(m, 1)


func _on_activity(kind: StringName, at: Vector3) -> void:
	var type: StringName = {&"nest_defended": &"defend_nest"}.get(kind, kind)
	for m in _missions([type]):
		if _fits_territory(m, at) and _fits_time(m):
			advanced.emit(m, 1)


func _on_noise(at: Vector3, _radius: float, from: Node, kind: StringName) -> void:
	if kind != &"roar" or not is_instance_valid(from) or not from.is_in_group(&"player"):
		return
	if _last_roar != Vector3.INF and at.distance_to(_last_roar) < ROAR_SPACING:
		return
	var used := false
	for m in _missions([&"roar"]):
		if _fits_territory(m, at) and _fits_time(m):
			used = true
			advanced.emit(m, 1)
	if used:
		_last_roar = at


# --- conditions -----------------------------------------------------------------------------------

## target may be a species, a size class ("small", "medium", "dangerous", "apex"), a diet or empty.
static func fits_species(m: MissionInstance, species: StringName) -> bool:
	var t := m.target()
	if t == &"" or t == species:
		return true
	var d := Db.dinosaur(species)
	if d == null:
		return false
	match t:
		&"small", &"medium", &"dangerous", &"apex":
			return d.tier == [&"small", &"medium", &"dangerous", &"apex"].find(t)
		&"herbivore":
			return d.diet == DinosaurData.Diet.HERBIVORE
		&"carnivore":
			return d.diet != DinosaurData.Diet.HERBIVORE
	return false


static func fits_hunt(m: MissionInstance, s: Dictionary, hurt: bool) -> bool:
	if not _fits_time(m) or (bool(m.condition("no_damage", false)) and hurt):
		return false
	var w := Db.weapon(StringName(str(s.get("weapon", ""))))
	var category: Variant = m.condition("weapon_category")
	if category != null and (w == null or w.category != int(category)):
		return false
	if m.condition("weapon") != null and StringName(str(m.condition("weapon"))) != s.get("weapon", &""):
		return false
	if m.condition("zone") != null and str(m.condition("zone")) != str(s.get("zone", "")):
		return false
	if m.condition("variant") != null and str(m.condition("variant")) != str(s.get("variant", "")):
		return false
	if bool(m.condition("one_shot", false)) and int(s.get("hits", 1)) > 1:
		return false
	if bool(m.condition("unseen", false)) and not bool(s.get("unseen", false)):
		return false
	return float(s.get("distance_m", 0.0)) >= float(m.condition("min_distance", 0.0))


static func _fits_time(m: MissionInstance) -> bool:
	var period := str(m.condition("period", ""))
	if period != "" and (period == "night") != Climate.is_night():
		return false
	return not bool(m.condition("rain", false)) or Climate.rain > 0.15


func _fits_territory(m: MissionInstance, at: Vector3) -> bool:
	return m.territory() == &"" or WorldInfo.territory(at.x, at.z) == m.territory()
