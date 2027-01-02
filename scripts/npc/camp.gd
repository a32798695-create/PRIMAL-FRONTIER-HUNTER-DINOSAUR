## A camp as its people see it: places to work, sit, talk and hide, and who belongs here. People exist as plain entries while the
## player is far away and are built by NpcPopulation when the player comes near.
class_name Camp
extends RefCounted

const MAIN_CREW: Array = [
	["trader", "trader"], ["worker", "worker"], ["researcher", "researcher"], ["hunter", "hunter"], ["worker", "worker"],
	["researcher_f", "researcher"], ["ranger", "ranger"], ["hunter", "hunter"], ["worker", "worker"], ["researcher_f", "researcher"],
]
const SMALL_CREW: Array = [
	["ranger", "ranger"], ["researcher_f", "researcher"], ["worker", "worker"], ["researcher", "researcher"], ["hunter", "hunter"],
]

var id: StringName
var title: String
var center: Vector3
var radius: float
var is_main: bool = false
var spots: Array[Dictionary] = []
var shelters: Array[Vector3] = []
var round_walk: Array[Vector3] = []
## {model, role, name, seed, out: seconds until this person comes back after being driven off}
var crew: Array[Dictionary] = []
var people: Array[Human] = []


func _init(poi: Dictionary, main: bool) -> void:
	id = poi["id"]
	title = str(poi.get("name", "Camp"))
	center = poi["position"]
	radius = float(poi.get("radius", 30.0))
	is_main = main
	var data: Dictionary = poi.get("data", {})
	for p: Variant in data.get("work_points", []):
		_add_spot(p, &"idle")
	for p: Variant in data.get("sit_points", []):
		_add_spot(p, &"sit")
	if data.has("trader_point"):
		_add_spot(data["trader_point"], &"trade")
	for p: Variant in data.get("shelter_points", []):
		shelters.append(_position_of(p))
	for p: Variant in data.get("patrol_points", []):
		round_walk.append(_position_of(p))
	_complete()
	for e: Array in (MAIN_CREW if main else SMALL_CREW):
		if e[1] == "trader" and not data.has("trader_point"):
			continue
		crew.append({"model": StringName(e[0]), "role": StringName(e[1]), "name": SmallTalk.pick_name(StringName(e[0]), crew.size() + hash(id)),
			"out": 0.0, "human": null})


## Free place of one of the kinds, the nearer ones more likely. Empty when everything is taken.
func take(kinds: Array, who: Human) -> Dictionary:
	var options: Array[Dictionary] = []
	for s in spots:
		if s["kind"] in kinds and s["user"] == null:
			options.append(s)
	if options.is_empty():
		return {}
	var spot: Dictionary = options.pick_random()
	spot["user"] = who
	return spot


func give_back(spot: Dictionary) -> void:
	if not spot.is_empty():
		spot["user"] = null


## The other half of a pair of talking places.
func partner_spot(spot: Dictionary) -> Dictionary:
	if not spot.has("pair"):
		return {}
	for s in spots:
		if s != spot and s.get("pair", -1) == spot["pair"]:
			return s
	return {}


func shelter_from(where: Vector3, danger: Vector3) -> Vector3:
	var best := center
	var best_cost := INF
	for s in shelters:
		var cost := s.distance_to(where) - 0.8 * s.distance_to(danger) + randf() * 4.0
		if cost < best_cost:
			best_cost = cost
			best = s
	return best


func _add_spot(p: Variant, default_kind: StringName) -> void:
	var s: Dictionary = (p as Dictionary).duplicate() if p is Dictionary else {"position": _position_of(p), "yaw": randf() * TAU}
	s["position"] = WorldInfo.ground(s["position"]) if not s.has("height") else s["position"]
	s["kind"] = default_kind if default_kind != &"idle" else StringName(str(s.get("kind", "idle")))
	s["yaw"] = float(s.get("yaw", 0.0))
	s["user"] = null
	spots.append(s)


func _position_of(p: Variant) -> Vector3:
	return p if p is Vector3 else (p as Dictionary)["position"]


## Camps without detailed data still get a few places to stand and hide.
func _complete() -> void:
	if spots.size() < 4:
		for i in 6:
			var a := i * TAU / 6.0
			var at := WorldInfo.ground(center + Vector3(cos(a), 0, sin(a)) * minf(radius * 0.35, 8.0))
			spots.append({"position": at, "yaw": -a + PI * 0.5, "kind": &"idle", "user": null})
	if shelters.is_empty():
		for i in 4:
			var b := i * TAU / 4.0 + 0.4
			shelters.append(WorldInfo.ground(center + Vector3(cos(b), 0, sin(b)) * minf(radius * 0.6, 14.0)))
