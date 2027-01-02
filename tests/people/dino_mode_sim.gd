## Headless check of the activities of the dinosaur mode with a stand-in for the player's animal: nest, scent posts, water, carcasses,
## hunting parties that follow the trail, fear, and a raid on the nest.
## Run: godot --headless --fixed-fps 30 --path . res://tests/people/dino_mode_sim.tscn
extends Node

var failures: int = 0
var beast: Beast
var done: Array[StringName] = []


func _ready() -> void:
	Settings.apply_preset(3)
	var world := (load("res://tests/people/camp_world.tscn") as PackedScene).instantiate() as WorldBase
	add_child(world)
	WorldInfo.register_world(world)
	world.build(Vector3.ZERO)
	Climate.set_time(10.0)
	Game.begin(&"dinosaur")
	beast = Beast.new()
	beast.data = Db.dinosaur(&"tyrannosaurus_rex")
	add_child(beast)
	beast.global_position = Vector3(-150, 0, 150)
	Game.register_player(beast)
	var pop := (load("res://scenes/npc/npc_population.tscn") as PackedScene).instantiate() as NpcPopulation
	Game.npcs = pop
	add_child(pop)
	var act := (load("res://scenes/npc/dino_activities.tscn") as PackedScene).instantiate() as DinoActivities
	add_child(act)
	Events.dino_activity_done.connect(func(k: StringName, _p: Vector3) -> void: done.append(k))
	await _live(1.0)
	check(act.posts.size() >= 3, "scent posts stand in the world: %d" % act.posts.size())
	check(Game.markers.has(&"home_nest"), "the nest is on the map")
	# rest at the nest
	var rest := act._fixed[0]
	check(not rest.can_interact(beast) or rest.global_position.distance_to(beast.global_position) < 12.0, "the nest is used from close by")
	beast.global_position = rest.global_position + Vector3(0, 0, 4)
	check(rest.try_interact(beast), "resting at the nest works")
	check(beast.performed == [&"rest"], "the animal lies down: %s" % [beast.performed])
	check(not rest.can_interact(beast), "and the nest needs a pause")
	beast.global_position = act.posts[0].global_position + Vector3(0, 0, 3)
	await _live(0.5)
	check(act.posts[0].try_interact(beast), "a scent post can be marked")
	# a party follows the trail
	beast.global_position = Vector3(-150, 0, 150)
	act.pressure.heat = 70.0
	act.pressure._pause = 0.0
	act.pressure._process(1.0)
	check(act.pressure.party != null, "hunters are sent")
	if act.pressure.party != null:
		var party := act.pressure.party
		var far := party.position.distance_to(beast.global_position)
		var shots := [0]
		var count := func(_p: Vector3, _r: float, _who: Node, kind: StringName) -> void: shots[0] += int(kind == &"gunshot")
		Events.noise_emitted.connect(count)
		# the walk takes a minute, and a shot over 50 metres often misses
		for i in 200:
			await _live(1.0)
			if beast.hits > 1:
				break
		Events.noise_emitted.disconnect(count)
		print("        party from %.0f m, now %.0f m, state %d, %d shots, %d hits" % [far, party.position.distance_to(beast.global_position), party.state, shots[0], beast.hits])
		check(beast.hits > 0, "they come and shoot: %d hits" % beast.hits)
		for m in party.members:
			if is_instance_valid(m):
				m.apply_status(&"blind", 3.0, 1.0, beast)
				m.apply_status(&"panic", 5.0, 1.0, beast)
		await _live(4.0)
		for round in 12:
			for m in party.members:
				if is_instance_valid(m) and not m.defeated:
					m.apply_status(&"panic", 5.0, 1.0, beast)
			await _live(0.5)
		check(party.state == PatrolGroup.State.RETREAT, "roars drive them out")
		await _live(2.0)
		check(act.pressure.party == null, "the camp waits before it sends new people")
	# a raid by people
	act.guard.nest["position"] = Vector3(-150, 0, 120)
	beast.global_position = Vector3(-150, 0, -40)
	for i in 30:
		if act.guard.state != NestGuard.State.QUIET:
			break
		act.guard.start()
	check(act.guard.party != null, "raiders come to the nest")
	if act.guard.party != null:
		# they sneak the last forty metres
		for i in 130:
			await _live(1.0)
			if act.guard.state == NestGuard.State.AT_NEST:
				break
		var gang := act.guard.party
		var nest: Vector3 = act.guard.nest["position"]
		print("        raiders: state %d, %.0f m from the nest, %.0f m from the animal" % [gang.state, gang.position.distance_to(nest), gang.position.distance_to(beast.global_position)])
		check(act.guard.state == NestGuard.State.AT_NEST, "they reach the nest")
		beast.global_position = nest + Vector3(0, 0, 9)
		await _live(1.0)
		for m in act.guard.party.members:
			if is_instance_valid(m):
				m.apply_damage(DamageInfo.make(500.0, DamageInfo.Kind.BITE, beast, m.global_position, Vector3.FORWARD))
		await _live(2.0)
		check(&"nest_defended" in done, "the nest is defended: %s" % [done])
	print("dino_mode_sim: %s" % ("PASS" if failures == 0 else "%d failures" % failures))
	get_tree().quit(failures)


func check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	failures += int(not ok)


func _live(seconds: float) -> void:
	for i in int(seconds * 30.0):
		await get_tree().process_frame


class Beast extends Node3D:
	var data: DinosaurData
	var hits: int = 0
	var max_health: float = 900.0
	var performed: Array = []

	func perform(kind: StringName, _at: Vector3, _seconds: float, _amount: float) -> bool:
		performed.append(kind)
		return true

	func is_alive() -> bool:
		return true

	func get_faction() -> StringName:
		return &"carnivore"

	func get_body_radius() -> float:
		return 1.6

	func get_visibility_factor() -> float:
		return 1.0

	func apply_damage(_info: DamageInfo) -> void:
		hits += 1
