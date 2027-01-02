## Creates people around the player and takes them away again: camp crews, walking patrols, hunting parties.
## Everybody further away exists only as data. Also the eyes of all people: tells brains about dangers once in a while.
class_name NpcPopulation
extends Node3D

const SPAWN_AT := 150.0
const REMOVE_AT := 190.0
const PATROL_SPAWN_AT := 125.0
const TICK := 0.5
const COMEBACK := 420.0
const PATROL_CREWS: Array = [
	[["ranger", "basic_hunting_rifle"], ["hunter", "classic_rifle"], ["ranger", "classic_rifle"]],
	[["hunter", "heavy_hunting_rifle"], ["ranger", "basic_hunting_rifle"]],
	[["ranger", "classic_rifle"], ["researcher", "basic_hunting_rifle"], ["ranger", "basic_hunting_rifle"]],
]

var camps: Array[Camp] = []
var groups: Array[PatrolGroup] = []

var _tick: float = 0.0
var _queue: Array[Callable] = []
var _leaving: Array[Human] = []
var _eye: int = 0
var _alarm: Dictionary = {}


func _ready() -> void:
	name = "NpcPopulation"
	_read_world()
	Events.noise_emitted.connect(_on_noise)
	Events.dinosaur_downed.connect(func(d: Node3D, _i: DamageInfo) -> void: _alarm.erase(d))
	for id: StringName in [&"hunter", &"researcher", &"researcher_f", &"worker", &"trader", &"ranger"]:
		ResourceLoader.load_threaded_request(Human.MODEL_DIR + str(id) + ".tscn")


func _process(delta: float) -> void:
	for g in groups:
		if g.is_out():
			g.think(delta)
	if not _queue.is_empty():
		(_queue.pop_front() as Callable).call()
	_tick -= delta
	if _tick > 0.0:
		return
	_tick = TICK
	if not Game.has_player():
		return
	var focus := Game.player.global_position
	_update_camps(focus)
	_update_groups(focus)
	_update_leaving(focus)
	_watch()


## All people that are really there.
func active() -> Array[Human]:
	var out: Array[Human] = []
	for c in camps:
		for h in c.people:
			if is_instance_valid(h):
				out.append(h)
	for g in groups:
		for h in g.members:
			if is_instance_valid(h):
				out.append(h)
	return out


## Sends armed people after a target. options: weapon ids "weapons", "accuracy", "bite", "title".
func spawn_party(at: Vector3, count: int, options: Dictionary = {}) -> PatrolGroup:
	var weapons: Array = options.get("weapons", [&"basic_hunting_rifle", &"classic_rifle"])
	var crew: Array[Dictionary] = []
	for i in count:
		crew.append({"model": &"hunter" if i % 3 == 0 else &"ranger", "weapon": weapons[i % weapons.size()]})
	var g := PatrolGroup.new([] as Array[Vector3], crew)
	g.position = at
	g.hunting = true
	g.accuracy = float(options.get("accuracy", 0.55))
	g.bite = float(options.get("bite", 0.03))
	groups.append(g)
	_send_out(g)
	return g


# --- Coming and going -------------------------------------------------------------------------------------------------

func _read_world() -> void:
	var list := WorldInfo.pois(&"camp")
	for i in list.size():
		var main: bool = list[i].get("data", {}).has("trader_point") or (i == 0)
		camps.append(Camp.new(list[i], main))
	var k := 0
	for r in WorldInfo.pois(&"patrol_route"):
		var points: Array[Vector3] = []
		for p: Variant in r.get("data", {}).get("points", []):
			points.append(p if p is Vector3 else (p as Dictionary)["position"])
		if points.size() > 1:
			groups.append(PatrolGroup.new(points, _crew(k)))
			k += 1
	for c in camps:
		if c.round_walk.size() > 3:
			groups.append(PatrolGroup.new(c.round_walk, _crew(k).slice(0, 2)))
			k += 1


func _crew(k: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for e: Array in PATROL_CREWS[k % PATROL_CREWS.size()]:
		out.append({"model": StringName(e[0]), "weapon": StringName(e[1])})
	return out


func _budget_left() -> int:
	return int(Settings.graphics(&"max_npcs")) - active().size() - _queue.size()


func _update_camps(focus: Vector3) -> void:
	for c in camps:
		var away := c.center.distance_to(focus)
		if away < SPAWN_AT + c.radius:
			for e in c.crew:
				e["out"] = float(e["out"]) - TICK
				if e["human"] == null and float(e["out"]) <= 0.0 and _budget_left() > 0:
					e["human"] = self
					_queue.append(_build_resident.bind(c, e))
		elif away > REMOVE_AT + c.radius and not c.people.is_empty():
			for h in c.people:
				if is_instance_valid(h):
					h.queue_free()
			c.people.clear()
			for s in c.spots:
				s["user"] = null
			for e in c.crew:
				e["human"] = null


func _build_resident(c: Camp, e: Dictionary) -> void:
	var h := Human.create(e["model"], e["role"])
	h.display_name = e["name"]
	h.max_health = 110.0 if e["role"] in [&"hunter", &"ranger"] else 70.0
	h.health = h.max_health
	h.position = WorldInfo.ground(c.center + Vector3(randf_range(-6, 6), 0, randf_range(-6, 6)))
	CampBrain.new(h, c)
	h.went_down.connect(func(_i: DamageInfo) -> void:
		e["out"] = COMEBACK
		c.people.erase(h)
		_carry_off(h)
		e["human"] = null)
	_vary(h, hash(e["name"]))
	add_child(h)
	TalkPoint.attach(h)
	c.people.append(h)
	e["human"] = h


## People of the same model differ a little in size and in the colour of their clothes.
func _vary(h: Human, number: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = number
	h.set_meta(&"tint", Color.from_hsv(rng.randf(), rng.randf() * 0.10, rng.randf_range(0.86, 1.0)))
	h.set_meta(&"size", rng.randf_range(0.965, 1.035))


func _update_groups(focus: Vector3) -> void:
	for i in range(groups.size() - 1, -1, -1):
		var g := groups[i]
		if g.is_out():
			if g.standing() == 0 and g.members.all(func(m: Variant) -> bool: return not is_instance_valid(m)):
				g.members.clear()
				g.out = COMEBACK
			elif g.position.distance_to(focus) > REMOVE_AT + (60.0 if g.hunting else 0.0) and not g.on_raid():
				for m in g.members:
					if is_instance_valid(m):
						m.queue_free()
				g.members.clear()
				g.state = PatrolGroup.State.MARCH
				if g.hunting:
					groups.remove_at(i)
			continue
		if g.hunting:
			groups.remove_at(i)
			continue
		g.out -= TICK
		if g.out > 0.0:
			continue
		g.simulate(TICK)
		if g.position.distance_to(focus) < PATROL_SPAWN_AT and _budget_left() >= 2:
			_send_out(g)


func _send_out(g: PatrolGroup) -> void:
	g.state = PatrolGroup.State.MARCH
	g.lost = 0
	for i in g.crew.size():
		if _budget_left() <= 0 and not g.hunting:
			break
		var e := g.crew[i]
		var h := Human.create(e["model"], &"ranger")
		h.max_health = 110.0
		h.health = h.max_health
		h.set_meta(&"weapon", str(e["weapon"]))
		h.position = WorldInfo.ground(g.position + Vector3(randf_range(-2, 2), 0, i * 1.6))
		h.display_name = SmallTalk.pick_name(e["model"], randi())
		PatrolBrain.new(h, g)
		h.went_down.connect(func(_i: DamageInfo) -> void: _carry_off(h))
		_vary(h, randi())
		add_child(h)
		TalkPoint.attach(h)
		g.members.append(h)


## Beaten people lie still, then get up and run; they vanish once nobody looks.
func _carry_off(h: Human) -> void:
	_leaving.append(h)
	h.set_meta(&"down_for", randf_range(7.0, 12.0))


func _update_leaving(focus: Vector3) -> void:
	for i in range(_leaving.size() - 1, -1, -1):
		var h := _leaving[i]
		if not is_instance_valid(h):
			_leaving.remove_at(i)
			continue
		var left: float = float(h.get_meta(&"down_for")) - TICK
		h.set_meta(&"down_for", left)
		var away := h.global_position.distance_to(focus)
		if left < -25.0 or away > 110.0 or (away > 45.0 and not h.is_on_screen()):
			h.queue_free()
			_leaving.remove_at(i)
		elif left < 0.0 and left + TICK >= 0.0:
			h.get_up_and_leave(focus)


# --- Danger ------------------------------------------------------------------------------------------------------------

## Looks at a few people per tick: does anybody see a dangerous animal?
func _watch() -> void:
	var all := active()
	if all.is_empty():
		return
	for n in mini(4, all.size()):
		_eye = (_eye + 1) % all.size()
		var h := all[_eye]
		if h.indoors or h.defeated or h.brain == null:
			continue
		var t := _danger_for(h)
		if t != null:
			_raise_alarm(h, t)


func _danger_for(h: Human) -> Node3D:
	var best: Node3D = null
	var best_d := INF
	for d in _dangerous():
		var away := h.global_position.distance_to(d.global_position)
		var reach := _sight(d)
		if away < reach and away < best_d and (away < 12.0 or HumanFight.can_see(h, d)):
			best_d = away
			best = d
	return best


func _dangerous() -> Array[Node3D]:
	var out: Array[Node3D] = []
	if Game.mode == Game.MODE_DINOSAUR and Game.has_player() and bool(Game.player.call(&"is_alive")):
		out.append(Game.player)
	if Game.population != null and Game.population.has_method(&"active"):
		for d: Node3D in Game.population.call(&"active"):
			if d.has_method(&"get_faction") and d.call(&"get_faction") == &"carnivore" and bool(d.call(&"is_alive")):
				out.append(d)
	return out


func _sight(d: Node3D) -> float:
	var base := 42.0
	if d == Game.player:
		base = 62.0 * clampf(float(d.call(&"get_visibility_factor")) if d.has_method(&"get_visibility_factor") else 1.0, 0.15, 1.5)
		base *= 1.0 - 0.55 * WorldInfo.cover(d.global_position.x, d.global_position.z)
	return base * lerpf(1.0, 0.6, Climate.night_factor())


func _raise_alarm(seer: Human, danger: Node3D) -> void:
	var away := seer.global_position.distance_to(danger.global_position)
	var level := 2 if away < 34.0 or danger == Game.player else 1
	var last: int = _alarm.get(danger, 0)
	if Time.get_ticks_msec() - last > 9000:
		_alarm[danger] = Time.get_ticks_msec()
		Events.npc_alarm.emit(seer.global_position, level)
	for h in active():
		if h.global_position.distance_to(seer.global_position) < 38.0 and h.brain != null and not h.defeated:
			h.brain.on_threat(danger, level)


func _on_noise(at: Vector3, loud: float, source: Node, kind: StringName) -> void:
	if kind != &"roar" or source is Human or not (source is Node3D):
		return
	for h in active():
		if h.brain == null or h.defeated:
			continue
		var away := h.global_position.distance_to(at)
		if away > loud * 0.75:
			continue
		if source == Game.player and h.brain is PatrolBrain and away < 26.0 and randf() < 0.45:
			(h.brain as PatrolBrain).run_away(source as Node3D)
		else:
			h.brain.on_threat(source as Node3D, 2 if away < 45.0 else 1)
