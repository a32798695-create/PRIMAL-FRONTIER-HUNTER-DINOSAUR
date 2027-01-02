## How much the camps know about the player's dinosaur. Beaten people and roars near camps raise the heat; then parties with better rifles
## follow the trail. Without trouble a small patrol comes now and then, and missions against hunters always get their hunters.
class_name HuntPressure
extends Node

const COOL_PER_S := 0.16
const PAUSE := 130.0
const ROUTINE := Vector2(340.0, 560.0)

var heat: float = 0.0
var party: PatrolGroup

var _pause: float = 60.0
var _routine: float = 300.0
var _tick: float = 0.0


func _ready() -> void:
	name = "HuntPressure"
	_routine = randf_range(ROUTINE.x, ROUTINE.y)
	Events.npc_defeated.connect(_on_defeated)
	Events.noise_emitted.connect(_on_noise)


func _process(delta: float) -> void:
	_tick -= delta
	if _tick > 0.0 or not Game.has_player() or not Game.npcs is NpcPopulation:
		return
	_tick = 1.0
	heat = maxf(heat - COOL_PER_S, 0.0)
	_pause -= 1.0
	_routine -= 1.0
	_watch_party()
	if party != null or _pause > 0.0:
		return
	if _mission_wants_hunters():
		_send(2 if Profile.level < 8 else 3)
	elif heat >= 30.0:
		_send(2 + int(heat >= 55.0) + int(heat >= 80.0))
		heat -= 22.0
	elif _routine <= 0.0:
		_routine = randf_range(ROUTINE.x, ROUTINE.y)
		_send(2)


func _send(count: int) -> void:
	var at := _start_place()
	if at == Vector3.INF:
		_pause = 8.0
		return
	var strong := heat >= 55.0
	party = (Game.npcs as NpcPopulation).spawn_party(at, count, {"accuracy": 0.42 + 0.0035 * heat, "bite": 0.022 + 0.00012 * heat,
		"weapons": [&"heavy_hunting_rifle", &"classic_rifle"] if strong else [&"basic_hunting_rifle", &"classic_rifle"]})
	party.track(Game.player, 260.0)
	Events.toast.emit("A hunting party has found your trail", &"warning", &"danger")
	Audio.play_2d(&"amb.branch")


func _watch_party() -> void:
	if party == null:
		return
	if party.standing() == 0 or party.state == PatrolGroup.State.RETREAT:
		party = null
		_pause = PAUSE
		Game.clear_marker(&"hunting_party")
		return
	Game.set_marker(&"hunting_party", {"position": party.position, "icon": &"danger", "label": "Hunters", "kind": &"danger", "color": Color("#C8553D"), "radius": 25.0})


func _mission_wants_hunters() -> bool:
	for m: MissionInstance in Missions.active:
		if m.data.mode == Game.MODE_DINOSAUR and m.type() == &"repel_hunters":
			return true
	return false


## Far enough to come walking, out of the player's sight.
func _start_place() -> Vector3:
	var here := Game.player.global_position
	var cam := get_viewport().get_camera_3d()
	for i in 24:
		var a := randf() * TAU
		var at := here + Vector3(cos(a), 0, sin(a)) * randf_range(105.0, 150.0)
		if not WorldInfo.is_walkable(at.x, at.z, 1.5):
			continue
		if cam != null and i < 16 and cam.is_position_in_frustum(at + Vector3.UP):
			continue
		return WorldInfo.ground(at)
	return Vector3.INF


func _on_defeated(_npc: Node3D, by: Node) -> void:
	if is_instance_valid(by) and by == Game.player:
		heat = minf(heat + 15.0, 100.0)


func _on_noise(at: Vector3, _radius: float, source: Node, kind: StringName) -> void:
	if kind != &"roar" or source != Game.player:
		return
	var c := WorldInfo.nearest_poi(&"camp", at)
	if not c.is_empty() and (c["position"] as Vector3).distance_to(at) < 130.0:
		heat = minf(heat + 7.0, 100.0)
