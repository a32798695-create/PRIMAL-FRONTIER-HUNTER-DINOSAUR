## Notices where the player is: entering territories, finding camps, ruins, caves and nests. Pays the exploration bonuses once.
class_name Places
extends Node

const INTERVAL := 0.5
const POI_COINS := {&"camp": 10, &"ruin": 15, &"cave": 15, &"waterfall": 15, &"viewpoint": 10, &"bones": 10, &"nest": 0, &"lair": 20, &"lake": 10}
const POI_XP := 15
const MIN_RADIUS := 12.0

var current: StringName = &""

var _wait: float = 0.0
var _last := Vector3.INF


func _ready() -> void:
	Events.game_started.connect(func(_mode: StringName) -> void: _forget())
	Events.player_respawned.connect(func(_p: Node3D) -> void: _last = Vector3.INF)


func _process(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0 or not Game.has_player() or not WorldInfo.has_world():
		return
	_wait = INTERVAL
	update(Game.player_position())


func update(at: Vector3) -> void:
	if _last != Vector3.INF:
		var moved := Vector2(at.x - _last.x, at.z - _last.z).length()
		if moved > 0.2 and moved < 40.0:
			Profile.add_stat(&"distance_m" if Game.mode != Game.MODE_DINOSAUR else &"dino_distance_m", moved)
	_last = at
	var t := WorldInfo.territory(at.x, at.z)
	if t != current and t != &"":
		current = t
		_enter(t)
	for p: Dictionary in WorldInfo.pois():
		if p["id"] not in Profile.discovered_pois and _inside(at, p):
			_discover(p)


func _inside(at: Vector3, p: Dictionary) -> bool:
	var c: Vector3 = p["position"]
	return Vector2(at.x - c.x, at.z - c.z).length() <= maxf(float(p.get("radius", 0.0)), MIN_RADIUS)


func _enter(id: StringName) -> void:
	var data := Db.territory(id)
	var first := data != null and Profile.discover_territory(id)
	if first:
		Profile.add_coins(data.discovery_coins, &"exploration")
		Profile.add_xp(data.discovery_xp)
	Events.territory_entered.emit(id)


func _discover(p: Dictionary) -> void:
	var kind: StringName = p["kind"]
	if not Profile.discover_poi(p["id"]):
		return
	Profile.add_stat(StringName("found_" + str(kind)))
	if POI_COINS.has(kind):
		Profile.add_coins(POI_COINS[kind], &"exploration")
		Profile.add_xp(POI_XP)
	Events.poi_discovered.emit(p["id"], kind)


func _forget() -> void:
	current = &""
	_last = Vector3.INF
