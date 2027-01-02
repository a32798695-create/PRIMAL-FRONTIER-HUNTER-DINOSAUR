## Raids on the player's nest: egg thieves or hunters come, the player has to reach the nest and drive them off.
class_name NestGuard
extends Node

enum State { QUIET, COMING, AT_NEST }

const PAUSE := Vector2(420.0, 700.0)
const TIME_LIMIT := 150.0
## Seconds thieves need beside the eggs.
const THEFT := 24.0
const CALL_RANGE := 420.0
## Thieves by the weight class of the player's animal: [species, count]
const THIEVES: Array = [
	[["dilophosaurus", 1], ["velociraptor", 2]],
	[["velociraptor", 3], ["dilophosaurus", 2]],
	[["velociraptor", 4], ["carnotaurus", 1], ["dilophosaurus", 3]],
	[["carnotaurus", 2], ["allosaurus", 1], ["velociraptor", 5]],
]

var nest: Dictionary = {}
var state: State = State.QUIET
var raiders: Array = []
var party: PatrolGroup
var theft: float = 0.0

var _next: float = 0.0
var _left: float = 0.0
var _tick: float = 0.0
## True once the first raider stands in the world: animals and people arrive a few frames after they were asked for.
var _met: bool = false
## The player came to the nest or to the raiders. Without that the end of a raid is nobody's merit.
var _took_part: bool = false


func _ready() -> void:
	name = "NestGuard"
	_next = randf_range(PAUSE.x, PAUSE.y)


func _process(delta: float) -> void:
	_tick -= delta
	if _tick > 0.0 or nest.is_empty() or not Game.has_player():
		return
	_tick = 0.5
	match state:
		State.QUIET:
			_next -= 0.5
			if _mission_wants_raid():
				_next = minf(_next, 20.0)
			if _next <= 0.0 and _may_start():
				start()
		_:
			_run()


func start() -> void:
	raiders.clear()
	party = null
	theft = 0.0
	_met = false
	_took_part = false
	_left = TIME_LIMIT
	var at: Vector3 = nest["position"]
	if randf() < 0.3 and Game.npcs is NpcPopulation:
		var from := _edge(at, 95.0)
		party = (Game.npcs as NpcPopulation).spawn_party(from, 2, {"accuracy": 0.45, "bite": 0.022})
		party.raid(at, TIME_LIMIT)
	elif Game.population != null and Game.population.has_method(&"spawn_group"):
		var me := Db.dinosaur(Profile.selected_dinosaur)
		var options: Array = (THIEVES[me.tier if me != null else 0] as Array).filter(func(o: Array) -> bool: return Db.dinosaur(StringName(o[0])) != null)
		options.shuffle()
		for o: Array in options:
			raiders = Game.population.call(&"spawn_group", StringName(o[0]), at, int(o[1]),
				{"fixed": true, "radius": 9.0, "seconds": TIME_LIMIT + 30.0, "from": _edge(at, 80.0)})
			if not raiders.is_empty():
				break
	if raiders.is_empty() and party == null:
		_next = 60.0
		return
	state = State.COMING
	Events.toast.emit("Your nest is in danger", &"warning", &"nest")
	Audio.play_ui(&"ui.error")
	Game.set_marker(&"nest_raid", {"position": at, "icon": &"alert", "label": "Defend the nest", "kind": &"danger", "color": Color("#C8553D"), "radius": 20.0})


func _run() -> void:
	_left -= 0.5
	var at: Vector3 = nest["position"]
	var near := 0
	var around := 0
	var foes := _hostile()
	if not _met:
		_met = not foes.is_empty()
		if not _met:
			if _left < TIME_LIMIT - 20.0:
				_call_off()
			return
	for h in foes:
		var d := h.global_position.distance_to(at)
		near += int(d < 13.0)
		around += int(d < 85.0)
		_took_part = _took_part or h.global_position.distance_to(Game.player.global_position) < 45.0
	if near > 0:
		state = State.AT_NEST
		if Game.player.global_position.distance_to(at) > 16.0:
			theft += 0.5
	_took_part = _took_part or Game.player.global_position.distance_to(at) < 45.0
	if around == 0 and state == State.AT_NEST or foes.is_empty():
		if _took_part:
			_finish(true)
		else:
			_call_off()
	elif theft >= THEFT or _left <= 0.0:
		_finish(_left <= 0.0 and theft < THEFT * 0.5)


func _hostile() -> Array[Node3D]:
	var out: Array[Node3D] = []
	for r: Variant in raiders:
		if is_instance_valid(r) and bool((r as Node3D).call(&"is_alive")):
			out.append(r)
	if party != null and party.state != PatrolGroup.State.RETREAT:
		for m in party.members:
			if is_instance_valid(m) and not m.defeated:
				out.append(m)
	return out


## Nobody came after all: no fight, no reward.
func _call_off() -> void:
	state = State.QUIET
	_next = 90.0
	Game.clear_marker(&"nest_raid")
	party = null


func _finish(won: bool) -> void:
	state = State.QUIET
	_next = randf_range(PAUSE.x, PAUSE.y)
	Game.clear_marker(&"nest_raid")
	if party != null:
		party.retreat()
	raiders.clear()
	if won:
		Events.toast.emit("The nest is safe", &"success", &"nest")
		Events.dino_activity_done.emit(&"nest_defended", nest["position"])
	else:
		Events.toast.emit("The thieves got away with an egg", &"danger", &"nest")


func _may_start() -> bool:
	return bool(Game.player.call(&"is_alive")) and Game.player.global_position.distance_to(nest["position"]) < CALL_RANGE


func _mission_wants_raid() -> bool:
	for m: MissionInstance in Missions.active:
		if m.data.mode == Game.MODE_DINOSAUR and m.type() == &"defend_nest":
			return true
	return false


func _edge(at: Vector3, radius: float) -> Vector3:
	for i in 16:
		var a := randf() * TAU
		var p := at + Vector3(cos(a), 0, sin(a)) * radius
		if WorldInfo.is_walkable(p.x, p.z, 1.5):
			return WorldInfo.ground(p)
	return at
