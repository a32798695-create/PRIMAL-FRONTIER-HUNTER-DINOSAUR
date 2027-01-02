## Headless check of the people: lets the test camp live for some minutes, then brings a dangerous animal and a night.
## Run: godot --headless --fixed-fps 30 --path . res://tests/people/camp_sim.tscn
extends Node

var pop: NpcPopulation
var failures: int = 0


func _ready() -> void:
	Engine.time_scale = 1.0
	Settings.apply_preset(3)
	var world := (load("res://tests/people/camp_world.tscn") as PackedScene).instantiate() as WorldBase
	add_child(world)
	WorldInfo.register_world(world)
	world.build(Vector3.ZERO)
	Climate.set_time(9.0)
	Game.mode = &"hunter"
	var player := Node3D.new()
	add_child(player)
	player.global_position = Vector3(0, 0, 30)
	Game.register_player(player)
	pop = (load("res://scenes/npc/npc_population.tscn") as PackedScene).instantiate() as NpcPopulation
	if pop == null:
		print("FAIL  the population script does not work")
		get_tree().quit(1)
		return
	Game.npcs = pop
	add_child(pop)
	await _live(6.0)
	check(pop.active().size() >= 12, "people appear: %d" % pop.active().size())
	if failures > 0:
		get_tree().quit(1)
		return
	var kinds: Dictionary = {}
	var clips: Dictionary = {}
	var walked: Dictionary = {}
	for i in 90:
		var before: Dictionary = {}
		for h in pop.active():
			before[h] = h.global_position
		await _live(2.0)
		for h in pop.active():
			clips[h.animator.current] = int(clips.get(h.animator.current, 0)) + 1
			if h.brain is CampBrain and not (h.brain as CampBrain).spot.is_empty():
				kinds[(h.brain as CampBrain).spot["kind"]] = true
			if before.has(h):
				walked[h] = float(walked.get(h, 0.0)) + (before[h] as Vector3).distance_to(h.global_position)
	print("clips ", clips)
	print("places ", kinds.keys())
	check(kinds.size() >= 9, "many kinds of places used: %d" % kinds.size())
	check(clips.size() >= 14, "many clips shown: %d" % clips.size())
	var lazy := 0
	for h: Human in walked:
		if is_instance_valid(h) and h.role != &"trader" and float(walked[h]) < 4.0:
			lazy += 1
	check(lazy <= 2, "nobody is stuck: %d did not move" % lazy)
	# a predator walks into the camp
	var beast := Beast.new()
	add_child(beast)
	beast.global_position = Vector3(20, 0, -2)
	Game.population = Herd.new()
	(Game.population as Herd).list = [beast]
	add_child(Game.population)
	await _live(12.0)
	var hiding := 0
	var shooting := 0
	for h in pop.active():
		if h.brain is CampBrain:
			hiding += int((h.brain as CampBrain).mode == CampBrain.Mode.SHELTER)
		if h.gun != null and h.animator.current in [&"rifle_aim", &"rifle_fire", &"rifle_reload", &"rifle_run"]:
			shooting += 1
	check(hiding >= 3, "workers hide: %d" % hiding)
	check(shooting >= 2, "armed people fight: %d" % shooting)
	check(beast.hits > 0, "the animal is hit: %d" % beast.hits)
	# it knocks somebody down
	var victim: Human = null
	for h in pop.active():
		if h.gun != null and h.brain is PatrolBrain or victim == null:
			victim = h
	var blow := DamageInfo.make(500.0, DamageInfo.Kind.BITE, beast, victim.global_position, Vector3(1, 0, 0))
	blow.impulse = 6.0
	victim.apply_damage(blow)
	await _live(2.5)
	check(victim.defeated and victim.animator.current in [&"fall", &"down"], "a beaten person falls: %s" % victim.animator.current)
	await _live(14.0)
	check(not is_instance_valid(victim) or not victim.animator.current in [&"fall", &"down"], "and runs away later")
	(Game.population as Herd).list.clear()
	beast.queue_free()
	await _live(30.0)
	var calm := 0
	for h in pop.active():
		if h.brain is CampBrain and (h.brain as CampBrain).mode in [CampBrain.Mode.DOING, CampBrain.Mode.GOING, CampBrain.Mode.SITTING, CampBrain.Mode.CRATE]:
			calm += 1
	check(calm >= 5, "life goes on: %d" % calm)
	Climate.set_time(23.0)
	await _live(90.0)
	var asleep := 0
	for h in pop.active():
		asleep += int(h.indoors)
	check(asleep >= 5, "people sleep at night: %d" % asleep)
	print("camp_sim: %s" % ("PASS" if failures == 0 else "%d failures" % failures))
	get_tree().quit(failures)


func check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	failures += int(not ok)


func _live(seconds: float) -> void:
	for i in int(seconds * 30.0):
		await get_tree().process_frame


class Herd extends Node:
	var list: Array = []

	func active() -> Array:
		return list


class Beast extends Node3D:
	var hits: int = 0
	var max_health: float = 900.0

	func is_alive() -> bool:
		return true

	func get_faction() -> StringName:
		return &"carnivore"

	func get_body_radius() -> float:
		return 1.4

	func get_visibility_factor() -> float:
		return 1.0

	func apply_damage(_info: DamageInfo) -> void:
		hits += 1
